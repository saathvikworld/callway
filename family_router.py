"""Family group management and shared-task member directory."""

from __future__ import annotations

import json
import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from ..database import utc_now_iso
from ..deps import get_current_user_row, get_db
from ..schemas import FamilyCreate, FamilyJoin

router = APIRouter(prefix="/api/family", tags=["family"])


def _build_family_overview(conn: sqlite3.Connection, family_id: str) -> dict:
    group = conn.execute("SELECT * FROM family_groups WHERE id = ?", (family_id,)).fetchone()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family group not found")

    member_rows = conn.execute(
        "SELECT id, name, email, family_role, permission_settings_json, created_at FROM users WHERE family_group_id = ?",
        (family_id,),
    ).fetchall()
    members = []
    for m in member_rows:
        perms = json.loads(m["permission_settings_json"])
        members.append({
            "id": m["id"],
            "name": m["name"],
            "email": m["email"],
            "family_role": m["family_role"],
            "share_task_status_with_family": bool(perms.get("share_task_status_with_family", True)),
            "share_live_location_with_family": bool(perms.get("share_live_location_with_family", False)),
        })

    return {
        "id": group["id"],
        "name": group["name"],
        "invite_code": group["invite_code"],
        "created_by": group["created_by"],
        "created_at": group["created_at"],
        "members": members,
    }


@router.get("")
def get_my_family(
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    if not user_row["family_group_id"]:
        return {"family": None}
    return {"family": _build_family_overview(conn, user_row["family_group_id"])}


@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_family(
    payload: FamilyCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    family_id = f"fam-{uuid.uuid4().hex[:8]}"
    invite_code = uuid.uuid4().hex[:6].upper()
    now = utc_now_iso()
    conn.execute(
        "INSERT INTO family_groups (id, name, invite_code, created_by, created_at) VALUES (?, ?, ?, ?, ?)",
        (family_id, payload.name.strip(), invite_code, user_row["id"], now),
    )
    conn.execute("UPDATE users SET family_group_id = ? WHERE id = ?", (family_id, user_row["id"]))
    return {"family": _build_family_overview(conn, family_id)}


@router.post("/join")
def join_family(
    payload: FamilyJoin,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    code = payload.invite_code.strip().upper()
    group = conn.execute("SELECT * FROM family_groups WHERE invite_code = ?", (code,)).fetchone()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid family invite code")
    conn.execute("UPDATE users SET family_group_id = ? WHERE id = ?", (group["id"], user_row["id"]))
    return {"family": _build_family_overview(conn, group["id"])}
