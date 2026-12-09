"""Unified live-GPS journey evaluation engine.

Evaluates every telemetry ping against:
1. User privacy & location permission settings
2. Active planned/usual route for route-change detection
3. Pending personal & family-shared tasks and associated shops
4. Shop opening/closing timings & ETA check
5. Configurable 300-metre geofence approach alerts
6. Duplicate call suppression via reminder_history cooldowns
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from ..config import Settings
from ..schemas import TelemetryEvaluationOut, TelemetryPing, TriggeredAlert
from .ai_caller import generate_ai_voice_message
from .geo import estimate_eta_minutes, haversine_distance_m
from .route_detector import evaluate_route_deviation, is_shop_affected_by_route_change
from .shop_hours import evaluate_shop_timings
from .street_discovery import evaluate_street_discoveries


def _parse_now(iso_str: Optional[str]) -> datetime:
    if not iso_str:
        return datetime.now()
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt


def _is_duplicate_alert(
    conn: sqlite3.Connection,
    user_id: str,
    dedupe_key: str,
    now_dt: datetime,
    cooldown_seconds: int,
) -> bool:
    row = conn.execute(
        """
        SELECT trigger_time, acknowledgement_status
        FROM reminder_history
        WHERE user_id = ? AND dedupe_key = ?
        ORDER BY trigger_time DESC
        LIMIT 1
        """,
        (user_id, dedupe_key),
    ).fetchone()
    if not row:
        return False

    try:
        prev_dt = datetime.fromisoformat(row["trigger_time"].replace("Z", "+00:00"))
        # Normalize timezone awareness for comparison
        ref_dt = now_dt if prev_dt.tzinfo is None else (
            now_dt.replace(tzinfo=timezone.utc) if now_dt.tzinfo is None else now_dt
        )
        if prev_dt.tzinfo is None and ref_dt.tzinfo is not None:
            prev_dt = prev_dt.replace(tzinfo=ref_dt.tzinfo)
        elapsed = (ref_dt - prev_dt).total_seconds()
        return elapsed < cooldown_seconds
    except Exception:
        return True


def evaluate_telemetry_ping(
    conn: sqlite3.Connection,
    settings: Settings,
    user_row: sqlite3.Row,
    ping: TelemetryPing,
) -> TelemetryEvaluationOut:
    perms = json.loads(user_row["permission_settings_json"])
    if not perms.get("foreground_location", True):
        return TelemetryEvaluationOut(
            tracking_enabled=False,
            alerts=[],
        )

    now_dt = _parse_now(ping.current_time_iso)
    now_iso = now_dt.isoformat()
    user_id = user_row["id"]

    # Load active planned route (explicit route_id or user's latest active route)
    if ping.route_id:
        route_row = conn.execute(
            "SELECT * FROM routes WHERE id = ? AND user_id = ?",
            (ping.route_id, user_id),
        ).fetchone()
    else:
        route_row = conn.execute(
            "SELECT * FROM routes WHERE user_id = ? AND status = 'active' ORDER BY created_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()

    active_route_id: Optional[str] = None
    route_waypoints: List[dict] = []
    route_deviation_m: Optional[float] = None
    is_off_route = False
    off_route_streak = 0

    if route_row:
        active_route_id = route_row["id"]
        route_waypoints = json.loads(route_row["waypoints_json"])
        dev = evaluate_route_deviation(
            ping.latitude,
            ping.longitude,
            route_waypoints,
            threshold_m=settings.route_deviation_threshold_m,
        )
        route_deviation_m = round(dev.deviation_m, 1)
        is_off_route = dev.is_meaningful_deviation

        state_row = conn.execute(
            "SELECT off_route_streak FROM journey_states WHERE user_id = ? AND route_id = ?",
            (user_id, active_route_id),
        ).fetchone()
        prev_streak = state_row["off_route_streak"] if state_row else 0
        off_route_streak = (prev_streak + 1) if is_off_route else 0

        conn.execute(
            """
            INSERT INTO journey_states (user_id, route_id, off_route_streak, last_lat, last_lng, last_speed_mps, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, route_id) DO UPDATE SET
                off_route_streak = excluded.off_route_streak,
                last_lat = excluded.last_lat,
                last_lng = excluded.last_lng,
                last_speed_mps = excluded.last_speed_mps,
                updated_at = excluded.updated_at
            """,
            (user_id, active_route_id, off_route_streak, ping.latitude, ping.longitude, ping.speed_mps, now_iso),
        )

    # Fetch pending tasks assigned to this user joined with shop & creator info
    task_rows = conn.execute(
        """
        SELECT
            t.*,
            s.name AS shop_name,
            s.address AS shop_address,
            s.latitude AS shop_lat,
            s.longitude AS shop_lng,
            s.timings_known AS shop_timings_known,
            s.weekly_hours_json,
            s.closed_days_json,
            s.special_hours_json,
            c.name AS creator_name,
            c.family_role AS creator_role
        FROM tasks t
        JOIN shops s ON t.shop_id = s.id
        JOIN users c ON t.created_by = c.id
        WHERE t.assigned_to = ? AND t.status = 'pending'
        ORDER BY t.created_at ASC
        """,
        (user_id,),
    ).fetchall()

    alerts: List[TriggeredAlert] = []
    nearest_dist: Optional[float] = None

    for task in task_rows:
        dist_m = haversine_distance_m(ping.latitude, ping.longitude, task["shop_lat"], task["shop_lng"])
        if nearest_dist is None or dist_m < nearest_dist:
            nearest_dist = dist_m

        items = json.loads(task["items_json"])
        weekly_hours = json.loads(task["weekly_hours_json"])
        closed_days = json.loads(task["closed_days_json"])
        special_hours = json.loads(task["special_hours_json"])
        eta_min = estimate_eta_minutes(dist_m, ping.speed_mps)

        schedule = evaluate_shop_timings(
            shop_row={"timings_known": task["shop_timings_known"]},
            now_dt=now_dt,
            eta_minutes=eta_min,
            weekly_hours=weekly_hours,
            closed_days=closed_days,
            special_hours=special_hours,
        )

        triggered_type: Optional[str] = None
        dedupe_key: Optional[str] = None

        # 1. Check route change first (separate feature from 300m reminder)
        if (
            active_route_id
            and route_waypoints
            and route_deviation_m is not None
            and is_shop_affected_by_route_change(
                current_lat=ping.latitude,
                current_lng=ping.longitude,
                shop_lat=task["shop_lat"],
                shop_lng=task["shop_lng"],
                waypoints=route_waypoints,
                off_route_streak=off_route_streak,
                deviation_m=route_deviation_m,
                required_streak=settings.route_deviation_consecutive_pings,
                deviation_threshold_m=settings.route_deviation_threshold_m,
            )
        ):
            triggered_type = "route_changed"
            dedupe_key = f"route_changed:{active_route_id}:{task['id']}"

        # 2. Check shop approach within geofence (or closing/closed check within 3km approach corridor)
        elif dist_m <= float(task["reminder_distance_m"]):
            if schedule.status == "shop_closed":
                triggered_type = "shop_closed"
                dedupe_key = f"shop_closed:{task['id']}"
            elif schedule.status == "timings_unknown":
                triggered_type = "timings_unknown"
                dedupe_key = f"timings_unknown:{task['id']}"
            elif schedule.status == "shop_closing_soon":
                triggered_type = "shop_closing_soon"
                dedupe_key = f"shop_closing_soon:{task['id']}"
            else:
                triggered_type = "approaching_shop"
                dedupe_key = f"approaching_shop:{task['id']}"

        # 3. Proactive shop-closed warning even before 300m (e.g. within 2.5km on route when shop will be closed by ETA)
        elif dist_m <= 2500.0 and schedule.status in ("shop_closed", "shop_closing_soon"):
            triggered_type = schedule.status
            dedupe_key = f"{schedule.status}:{task['id']}"

        if not triggered_type or not dedupe_key:
            continue

        if _is_duplicate_alert(conn, user_id, dedupe_key, now_dt, settings.reminder_cooldown_seconds):
            continue

        headline, spoken_message = generate_ai_voice_message(
            gemini_api_key=settings.gemini_api_key,
            gemini_model=settings.gemini_model,
            reminder_type=triggered_type,
            user_name=user_row["name"],
            shop_name=task["shop_name"],
            items=items,
            task_title=task["title"],
            assigned_by_name=task["creator_role"] if task["is_family_shared"] else None,
            is_family_shared=bool(task["is_family_shared"]),
            distance_m=dist_m,
            close_time_str=schedule.close_time_str,
            eta_time_str=schedule.eta_time_str,
            schedule_note=schedule.note,
        )

        reminder_id = f"rem-{uuid.uuid4().hex[:10]}"
        conn.execute(
            """
            INSERT INTO reminder_history (
                id, user_id, task_id, shop_id, reminder_type, message,
                trigger_lat, trigger_lng, trigger_time, acknowledgement_status, dedupe_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'unacknowledged', ?)
            """,
            (
                reminder_id,
                user_id,
                task["id"],
                task["shop_id"],
                triggered_type,
                spoken_message,
                ping.latitude,
                ping.longitude,
                now_iso,
                dedupe_key,
            ),
        )

        alerts.append(
            TriggeredAlert(
                reminder_id=reminder_id,
                task_id=task["id"],
                shop_id=task["shop_id"],
                shop_name=task["shop_name"],
                reminder_type=triggered_type,  # type: ignore[arg-type]
                headline=headline,
                spoken_message=spoken_message,
                items=items,
                distance_to_shop_m=round(dist_m, 1),
                eta_minutes=round(eta_min, 1),
                shop_closing_time=schedule.close_time_str,
                route_deviation_m=route_deviation_m if triggered_type == "route_changed" else None,
                created_at=now_iso,
            )
        )

    street_discoveries = evaluate_street_discoveries(
        conn=conn,
        settings=settings,
        user_row=user_row,
        lat=ping.latitude,
        lng=ping.longitude,
        speed_mps=ping.speed_mps,
        now_dt=now_dt,
    )

    return TelemetryEvaluationOut(
        tracking_enabled=True,
        active_route_id=active_route_id,
        route_deviation_m=route_deviation_m,
        is_off_route=is_off_route,
        off_route_streak=off_route_streak,
        evaluated_tasks_count=len(task_rows),
        nearest_pending_shop_distance_m=round(nearest_dist, 1) if nearest_dist is not None else None,
        alerts=alerts,
        street_discoveries=street_discoveries,
    )
