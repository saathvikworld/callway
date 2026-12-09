"""Personal and family-shared task management router."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..config import Settings
from ..database import utc_now_iso
from ..deps import get_app_settings, get_current_user_row, get_db
from ..schemas import TaskCreate, TaskOut, TaskUpdate
from ..services.firebase_sync import FirebaseSyncAdapter

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

TASK_SELECT_SQL = """
SELECT
    t.*,
    c.name AS creator_name,
    a.name AS assignee_name,
    a.permission_settings_json AS assignee_perms_json,
    s.name AS shop_name,
    s.address AS shop_address,
    s.latitude AS shop_lat,
    s.longitude AS shop_lng,
    s.timings_known AS shop_timings_known
FROM tasks t
JOIN users c ON t.created_by = c.id
JOIN users a ON t.assigned_to = a.id
JOIN shops s ON t.shop_id = s.id
"""


def _row_to_task_out(row: sqlite3.Row, viewer_id: str) -> TaskOut:
    status_val = row["status"]
    completed_at = row["completed_at"]
    # Respect family sharing permission when a family member (not assignee) views task status
    if row["assigned_to"] != viewer_id:
        perms = json.loads(row["assignee_perms_json"])
        if not perms.get("share_task_status_with_family", True):
            status_val = "private"
            completed_at = None

    return TaskOut(
        id=row["id"],
        title=row["title"],
        items=json.loads(row["items_json"]),
        notes=row["notes"],
        created_by=row["created_by"],
        created_by_name=row["creator_name"],
        assigned_to=row["assigned_to"],
        assigned_to_name=row["assignee_name"],
        family_group_id=row["family_group_id"],
        shop_id=row["shop_id"],
        shop_name=row["shop_name"],
        shop_address=row["shop_address"],
        shop_lat=row["shop_lat"],
        shop_lng=row["shop_lng"],
        shop_timings_known=bool(row["shop_timings_known"]),
        status=status_val,
        reminder_distance_m=row["reminder_distance_m"],
        is_family_shared=bool(row["is_family_shared"]),
        created_at=row["created_at"],
        completed_at=completed_at,
    )


@router.get("", response_model=List[TaskOut])
def list_tasks(
    scope: str = Query(default="all", pattern="^(all|personal|family_received|family_sent)$"),
    status_filter: Optional[str] = Query(default=None, pattern="^(pending|completed)$"),
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    uid = user_row["id"]
    fam_id = user_row["family_group_id"]

    clauses = []
    params: list = []
    if scope == "personal":
        clauses.append("t.assigned_to = ? AND t.is_family_shared = 0")
        params.append(uid)
    elif scope == "family_received":
        clauses.append("t.assigned_to = ? AND t.is_family_shared = 1")
        params.append(uid)
    elif scope == "family_sent":
        clauses.append("t.created_by = ? AND t.is_family_shared = 1")
        params.append(uid)
    else:
        if fam_id:
            clauses.append("(t.assigned_to = ? OR t.created_by = ? OR t.family_group_id = ?)")
            params.extend([uid, uid, fam_id])
        else:
            clauses.append("(t.assigned_to = ? OR t.created_by = ?)")
            params.extend([uid, uid])

    if status_filter:
        clauses.append("t.status = ?")
        params.append(status_filter)

    sql = f"{TASK_SELECT_SQL} WHERE {' AND '.join(clauses)} ORDER BY t.status DESC, t.created_at DESC"
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_task_out(r, uid) for r in rows]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    settings: Settings = Depends(get_app_settings),
    conn: sqlite3.Connection = Depends(get_db),
):
    shop = conn.execute("SELECT id FROM shops WHERE id = ?", (payload.shop_id,)).fetchone()
    if not shop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected shop not found")

    assigned_to = payload.assigned_to or user_row["id"]
    is_family_shared = 0
    family_group_id = None

    if assigned_to != user_row["id"]:
        assignee = conn.execute("SELECT * FROM users WHERE id = ?", (assigned_to,)).fetchone()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned family member not found")
        if not user_row["family_group_id"] or assignee["family_group_id"] != user_row["family_group_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only assign tasks to members of your connected family group",
            )
        is_family_shared = 1
        family_group_id = user_row["family_group_id"]

    task_id = f"task-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO tasks (
            id, title, items_json, notes, created_by, assigned_to, family_group_id,
            shop_id, status, reminder_distance_m, is_family_shared, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """,
        (
            task_id,
            payload.title.strip(),
            json.dumps([i.strip() for i in payload.items if i.strip()]),
            payload.notes.strip(),
            user_row["id"],
            assigned_to,
            family_group_id,
            payload.shop_id,
            payload.reminder_distance_m,
            is_family_shared,
            now,
        ),
    )

    row = conn.execute(f"{TASK_SELECT_SQL} WHERE t.id = ?", (task_id,)).fetchone()
    task_out = _row_to_task_out(row, user_row["id"])
    FirebaseSyncAdapter(settings.firebase_credentials_path).sync_task(task_out.model_dump())
    return task_out


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    payload: TaskUpdate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if existing["created_by"] != user_row["id"] and existing["assigned_to"] != user_row["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to edit this task")

    updates = []
    params: list = []
    if payload.title is not None:
        updates.append("title = ?")
        params.append(payload.title.strip())
    if payload.items is not None:
        updates.append("items_json = ?")
        params.append(json.dumps([i.strip() for i in payload.items if i.strip()]))
    if payload.notes is not None:
        updates.append("notes = ?")
        params.append(payload.notes.strip())
    if payload.shop_id is not None:
        shop = conn.execute("SELECT id FROM shops WHERE id = ?", (payload.shop_id,)).fetchone()
        if not shop:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")
        updates.append("shop_id = ?")
        params.append(payload.shop_id)
    if payload.reminder_distance_m is not None:
        updates.append("reminder_distance_m = ?")
        params.append(payload.reminder_distance_m)
    if payload.status is not None:
        updates.append("status = ?")
        params.append(payload.status)
        if payload.status == "completed":
            updates.append("completed_at = ?")
            params.append(utc_now_iso())
        else:
            updates.append("completed_at = NULL")

    if updates:
        params.append(task_id)
        conn.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", params)

    row = conn.execute(f"{TASK_SELECT_SQL} WHERE t.id = ?", (task_id,)).fetchone()
    return _row_to_task_out(row, user_row["id"])


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if existing["created_by"] != user_row["id"] and existing["assigned_to"] != user_row["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this task")
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
