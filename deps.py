"""Shared FastAPI dependencies for settings, database, and current user."""

from __future__ import annotations

import json
import sqlite3
from typing import Iterator

from fastapi import Depends, Header, HTTPException, Request, status

from .auth import decode_access_token
from .config import Settings
from .database import get_connection
from .schemas import PermissionSettings, UserOut


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(settings: Settings = Depends(get_app_settings)) -> Iterator[sqlite3.Connection]:
    conn = get_connection(settings.db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def row_to_user_out(row: sqlite3.Row) -> UserOut:
    perms = PermissionSettings(**json.loads(row["permission_settings_json"]))
    return UserOut(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        family_group_id=row["family_group_id"],
        family_role=row["family_role"],
        permission_settings=perms,
        created_at=row["created_at"],
    )


def get_current_user_row(
    authorization: str = Header(default=""),
    settings: Settings = Depends(get_app_settings),
    conn: sqlite3.Connection = Depends(get_db),
) -> sqlite3.Row:
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    token = authorization.removeprefix("Bearer ").strip()
    user_id = decode_access_token(token, settings.auth_secret)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return row
