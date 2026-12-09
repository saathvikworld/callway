"""Authentication, user profile, and privacy/permission settings router."""

from __future__ import annotations

import json
import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import create_access_token, hash_password, verify_password
from ..config import Settings
from ..database import utc_now_iso
from ..deps import get_app_settings, get_current_user_row, get_db, row_to_user_out
from ..schemas import AuthResponse, PermissionSettings, UserLogin, UserOut, UserRegister

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegister,
    settings: Settings = Depends(get_app_settings),
    conn: sqlite3.Connection = Depends(get_db),
):
    email = payload.email.strip().lower()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user_id = f"usr-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    perms = PermissionSettings().model_dump()
    conn.execute(
        """
        INSERT INTO users (id, name, email, password_hash, family_group_id, family_role, permission_settings_json, created_at)
        VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
        """,
        (user_id, payload.name.strip(), email, hash_password(payload.password), payload.family_role.strip() or "Member", json.dumps(perms), now),
    )
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    token = create_access_token(user_id, settings.auth_secret, settings.token_ttl_hours)
    return AuthResponse(access_token=token, user=row_to_user_out(row))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: UserLogin,
    settings: Settings = Depends(get_app_settings),
    conn: sqlite3.Connection = Depends(get_db),
):
    email = payload.email.strip().lower()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token(row["id"], settings.auth_secret, settings.token_ttl_hours)
    return AuthResponse(access_token=token, user=row_to_user_out(row))


@router.get("/me", response_model=UserOut)
def get_me(user_row: sqlite3.Row = Depends(get_current_user_row)):
    return row_to_user_out(user_row)


@router.put("/permissions", response_model=UserOut)
def update_permissions(
    payload: PermissionSettings,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    conn.execute(
        "UPDATE users SET permission_settings_json = ? WHERE id = ?",
        (json.dumps(payload.model_dump()), user_row["id"]),
    )
    updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_row["id"],)).fetchone()
    return row_to_user_out(updated)
