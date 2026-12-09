"""Planned / usual routes management router."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from ..database import utc_now_iso
from ..deps import get_current_user_row, get_db
from ..schemas import RouteCreate, RouteOut, Waypoint

router = APIRouter(prefix="/api/routes", tags=["routes"])


def _row_to_route_out(row: sqlite3.Row) -> RouteOut:
    pts = [Waypoint(**p) for p in json.loads(row["waypoints_json"])]
    return RouteOut(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        start_name=row["start_name"],
        start_lat=row["start_lat"],
        start_lng=row["start_lng"],
        end_name=row["end_name"],
        end_lat=row["end_lat"],
        end_lng=row["end_lng"],
        waypoints=pts,
        status=row["status"],
        created_at=row["created_at"],
    )


@router.get("", response_model=List[RouteOut])
def list_routes(
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute(
        "SELECT * FROM routes WHERE user_id = ? ORDER BY created_at DESC",
        (user_row["id"],),
    ).fetchall()
    return [_row_to_route_out(r) for r in rows]


@router.post("", response_model=RouteOut, status_code=status.HTTP_201_CREATED)
def create_route(
    payload: RouteCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    # Mark older routes inactive so the newly saved route is the active commute route
    conn.execute("UPDATE routes SET status = 'inactive' WHERE user_id = ?", (user_row["id"],))
    route_id = f"route-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO routes (
            id, user_id, name, start_name, start_lat, start_lng,
            end_name, end_lat, end_lng, waypoints_json, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
        """,
        (
            route_id,
            user_row["id"],
            payload.name.strip(),
            payload.start_name.strip(),
            payload.start_lat,
            payload.start_lng,
            payload.end_name.strip(),
            payload.end_lat,
            payload.end_lng,
            json.dumps([w.model_dump() for w in payload.waypoints]),
            now,
        ),
    )
    row = conn.execute("SELECT * FROM routes WHERE id = ?", (route_id,)).fetchone()
    return _row_to_route_out(row)


@router.post("/{route_id}/activate", response_model=RouteOut)
def activate_route(
    route_id: str,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    row = conn.execute("SELECT * FROM routes WHERE id = ? AND user_id = ?", (route_id, user_row["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")
    conn.execute("UPDATE routes SET status = 'inactive' WHERE user_id = ?", (user_row["id"],))
    conn.execute("UPDATE routes SET status = 'active' WHERE id = ?", (route_id,))
    # Reset off-route streak when switching active route
    conn.execute("DELETE FROM journey_states WHERE user_id = ?", (user_row["id"],))
    updated = conn.execute("SELECT * FROM routes WHERE id = ?", (route_id,)).fetchone()
    return _row_to_route_out(updated)
