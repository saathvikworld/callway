"""Live GPS telemetry evaluation and reminder history router."""

from __future__ import annotations

import sqlite3
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from ..config import Settings
from ..database import utc_now_iso
from ..deps import get_app_settings, get_current_user_row, get_db
from ..schemas import (
    ReminderAcknowledge,
    ReminderHistoryOut,
    TelemetryEvaluationOut,
    TelemetryPing,
)
from ..services.journey_engine import evaluate_telemetry_ping

router = APIRouter(prefix="/api/journey", tags=["journey"])


@router.post("/telemetry", response_model=TelemetryEvaluationOut)
def submit_telemetry(
    ping: TelemetryPing,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    settings: Settings = Depends(get_app_settings),
    conn: sqlite3.Connection = Depends(get_db),
):
    return evaluate_telemetry_ping(conn, settings, user_row, ping)


@router.post("/reset-session", status_code=status.HTTP_204_NO_CONTENT)
def reset_journey_session(
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Reset consecutive off-route streak and street discovery cooldowns for a fresh trip."""
    conn.execute("DELETE FROM journey_states WHERE user_id = ?", (user_row["id"],))
    conn.execute("DELETE FROM street_alert_history WHERE user_id = ?", (user_row["id"],))


@router.get("/reminders", response_model=List[ReminderHistoryOut])
def list_reminders(
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute(
        """
        SELECT r.*, t.title AS task_title, s.name AS shop_name
        FROM reminder_history r
        JOIN tasks t ON r.task_id = t.id
        JOIN shops s ON r.shop_id = s.id
        WHERE r.user_id = ?
        ORDER BY r.trigger_time DESC
        LIMIT 100
        """,
        (user_row["id"],),
    ).fetchall()
    return [
        ReminderHistoryOut(
            id=r["id"],
            user_id=r["user_id"],
            task_id=r["task_id"],
            task_title=r["task_title"],
            shop_id=r["shop_id"],
            shop_name=r["shop_name"],
            reminder_type=r["reminder_type"],
            message=r["message"],
            trigger_lat=r["trigger_lat"],
            trigger_lng=r["trigger_lng"],
            trigger_time=r["trigger_time"],
            acknowledgement_status=r["acknowledgement_status"],
            acknowledged_at=r["acknowledged_at"],
        )
        for r in rows
    ]


@router.post("/reminders/{reminder_id}/acknowledge", response_model=ReminderHistoryOut)
def acknowledge_reminder(
    reminder_id: str,
    payload: ReminderAcknowledge,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rem = conn.execute(
        "SELECT * FROM reminder_history WHERE id = ? AND user_id = ?",
        (reminder_id, user_row["id"]),
    ).fetchone()
    if not rem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")

    now = utc_now_iso()
    conn.execute(
        "UPDATE reminder_history SET acknowledgement_status = ?, acknowledged_at = ? WHERE id = ?",
        (payload.acknowledgement_status, now, reminder_id),
    )

    if payload.mark_task_completed:
        conn.execute(
            "UPDATE tasks SET status = 'completed', completed_at = ? WHERE id = ?",
            (now, rem["task_id"]),
        )

    row = conn.execute(
        """
        SELECT r.*, t.title AS task_title, s.name AS shop_name
        FROM reminder_history r
        JOIN tasks t ON r.task_id = t.id
        JOIN shops s ON r.shop_id = s.id
        WHERE r.id = ?
        """,
        (reminder_id,),
    ).fetchone()
    return ReminderHistoryOut(
        id=row["id"],
        user_id=row["user_id"],
        task_id=row["task_id"],
        task_title=row["task_title"],
        shop_id=row["shop_id"],
        shop_name=row["shop_name"],
        reminder_type=row["reminder_type"],
        message=row["message"],
        trigger_lat=row["trigger_lat"],
        trigger_lng=row["trigger_lng"],
        trigger_time=row["trigger_time"],
        acknowledgement_status=row["acknowledgement_status"],
        acknowledged_at=row["acknowledged_at"],
    )
