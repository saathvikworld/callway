"""Street Specialty & Famous Shop Discovery evaluation service."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import List

from ..config import Settings
from ..schemas import StreetDiscoveryAlert, StreetShopOption, StreetSpecialtyItem
from .ai_caller import generate_street_discovery_message
from .geo import estimate_eta_minutes, haversine_distance_m, point_to_polyline_distance_m
from .shop_hours import evaluate_shop_timings


def _in_street_cooldown(
    conn: sqlite3.Connection,
    user_id: str,
    street_id: str,
    now_dt: datetime,
    cooldown_seconds: int = 900,
) -> bool:
    row = conn.execute(
        """
        SELECT trigger_time FROM street_alert_history
        WHERE user_id = ? AND street_id = ?
        ORDER BY trigger_time DESC LIMIT 1
        """,
        (user_id, street_id),
    ).fetchone()
    if not row:
        return False
    try:
        prev_dt = datetime.fromisoformat(row["trigger_time"].replace("Z", "+00:00"))
        ref_dt = now_dt if prev_dt.tzinfo is None else (
            now_dt.replace(tzinfo=timezone.utc) if now_dt.tzinfo is None else now_dt
        )
        if prev_dt.tzinfo is None and ref_dt.tzinfo is not None:
            prev_dt = prev_dt.replace(tzinfo=ref_dt.tzinfo)
        return (ref_dt - prev_dt).total_seconds() < cooldown_seconds
    except Exception:
        return True


def evaluate_street_discoveries(
    conn: sqlite3.Connection,
    settings: Settings,
    user_row: sqlite3.Row,
    lat: float,
    lng: float,
    speed_mps: float,
    now_dt: datetime,
) -> List[StreetDiscoveryAlert]:
    """Detect if user is currently on a famous street and suggest specialty items & shop."""
    rows = conn.execute(
        """
        SELECT
            st.*,
            s.name AS shop_name,
            s.address AS shop_address,
            s.latitude AS shop_lat,
            s.longitude AS shop_lng,
            s.timings_known AS shop_timings_known,
            s.weekly_hours_json,
            s.closed_days_json,
            s.special_hours_json
        FROM street_specialties st
        JOIN shops s ON st.shop_id = s.id
        """
    ).fetchall()

    discoveries: List[StreetDiscoveryAlert] = []
    now_iso = now_dt.isoformat()
    user_id = user_row["id"]

    for st in rows:
        waypoints = json.loads(st["waypoints_json"])
        if len(waypoints) >= 2:
            dist_to_street_m, _ = point_to_polyline_distance_m(lat, lng, waypoints)
        else:
            dist_to_street_m = haversine_distance_m(lat, lng, st["center_lat"], st["center_lng"])

        if dist_to_street_m > float(st["radius_m"]):
            continue

        if _in_street_cooldown(conn, user_id, st["id"], now_dt):
            continue

        dist_to_shop_m = haversine_distance_m(lat, lng, st["shop_lat"], st["shop_lng"])
        eta_min = estimate_eta_minutes(dist_to_shop_m, speed_mps)
        schedule = evaluate_shop_timings(
            shop_row={"timings_known": st["shop_timings_known"]},
            now_dt=now_dt,
            eta_minutes=eta_min,
            weekly_hours=json.loads(st["weekly_hours_json"]),
            closed_days=json.loads(st["closed_days_json"]),
            special_hours=json.loads(st["special_hours_json"]),
        )

        raw_items = json.loads(st["recommended_items_json"])
        items = [StreetSpecialtyItem(**item) for item in raw_items]
        item_names = [i.name for i in items]

        # Build list of all shops on this street that carry these famous items
        raw_shop_ids = json.loads(st["shop_ids_json"]) if st["shop_ids_json"] else []
        ordered_shop_ids = []
        for sid in [st["shop_id"], *raw_shop_ids]:
            if sid and sid not in ordered_shop_ids:
                ordered_shop_ids.append(sid)

        recommended_shops: List[StreetShopOption] = []
        for sid in ordered_shop_ids:
            srow = conn.execute("SELECT * FROM shops WHERE id = ?", (sid,)).fetchone()
            if not srow:
                continue
            s_dist = haversine_distance_m(lat, lng, srow["latitude"], srow["longitude"])
            s_eta = estimate_eta_minutes(s_dist, speed_mps)
            s_sched = evaluate_shop_timings(
                shop_row={"timings_known": srow["timings_known"]},
                now_dt=now_dt,
                eta_minutes=s_eta,
                weekly_hours=json.loads(srow["weekly_hours_json"]),
                closed_days=json.loads(srow["closed_days_json"]),
                special_hours=json.loads(srow["special_hours_json"]),
            )
            recommended_shops.append(
                StreetShopOption(
                    shop_id=srow["id"],
                    shop_name=srow["name"],
                    shop_address=srow["address"],
                    distance_m=round(s_dist, 1),
                    shop_status=s_sched.status,
                )
            )

        spoken = generate_street_discovery_message(
            gemini_api_key=settings.gemini_api_key,
            gemini_model=settings.gemini_model,
            user_name=user_row["name"],
            street_name=st["street_name"],
            famous_for=st["famous_for"],
            shop_name=st["shop_name"],
            distance_to_shop_m=dist_to_shop_m,
            recommended_item_names=item_names,
            shop_status=schedule.status,
            shop_names=[rs.shop_name for rs in recommended_shops],
        )

        discovery_id = f"sdisc-{uuid.uuid4().hex[:10]}"
        conn.execute(
            """
            INSERT INTO street_alert_history (
                id, user_id, street_id, shop_id, message, trigger_lat, trigger_lng, trigger_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (discovery_id, user_id, st["id"], st["shop_id"], spoken, lat, lng, now_iso),
        )

        discoveries.append(
            StreetDiscoveryAlert(
                discovery_id=discovery_id,
                street_id=st["id"],
                street_name=st["street_name"],
                famous_for=st["famous_for"],
                description=st["description"],
                shop_id=st["shop_id"],
                shop_name=st["shop_name"],
                shop_address=st["shop_address"],
                shop_status=schedule.status,
                recommended_shops=recommended_shops,
                distance_to_street_m=round(dist_to_street_m, 1),
                distance_to_shop_m=round(dist_to_shop_m, 1),
                recommended_items=items,
                spoken_message=spoken,
                created_at=now_iso,
            )
        )

    discoveries.sort(key=lambda d: d.distance_to_street_m)
    return discoveries
