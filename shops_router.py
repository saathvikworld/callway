"""Shop location management and opening/closing timings router."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..database import utc_now_iso
from ..deps import get_current_user_row, get_db
from ..schemas import DayHours, ShopCreate, ShopOut, ShopTimingsUpdate, SpecialHourEntry
from ..services.geo import haversine_distance_m

router = APIRouter(prefix="/api/shops", tags=["shops"])

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _row_to_shop_out(row: sqlite3.Row, ref_lat: Optional[float] = None, ref_lng: Optional[float] = None) -> ShopOut:
    raw_weekly = json.loads(row["weekly_hours_json"])
    weekly = {d: DayHours(**raw_weekly[d]) for d in raw_weekly}
    raw_special = json.loads(row["special_hours_json"])
    special = {k: SpecialHourEntry(**v) for k, v in raw_special.items()}
    dist = None
    if ref_lat is not None and ref_lng is not None:
        dist = round(haversine_distance_m(ref_lat, ref_lng, row["latitude"], row["longitude"]), 1)

    return ShopOut(
        id=row["id"],
        name=row["name"],
        category=row["category"],
        address=row["address"],
        latitude=row["latitude"],
        longitude=row["longitude"],
        timings_known=bool(row["timings_known"]),
        weekly_hours=weekly,
        closed_days=json.loads(row["closed_days_json"]),
        special_hours=special,
        distance_m=dist,
        created_at=row["created_at"],
    )


@router.get("", response_model=List[ShopOut])
def list_shops(
    lat: Optional[float] = Query(default=None),
    lng: Optional[float] = Query(default=None),
    radius_m: Optional[float] = Query(default=None, ge=50),
    q: Optional[str] = Query(default=None),
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute("SELECT * FROM shops ORDER BY created_at DESC").fetchall()
    shops = []
    query_lower = q.strip().lower() if q else None

    for row in rows:
        if query_lower and query_lower not in row["name"].lower() and query_lower not in row["address"].lower() and query_lower not in row["category"].lower():
            continue
        shop = _row_to_shop_out(row, lat, lng)
        if radius_m is not None and shop.distance_m is not None and shop.distance_m > radius_m:
            continue
        shops.append(shop)

    if lat is not None and lng is not None:
        shops.sort(key=lambda s: s.distance_m if s.distance_m is not None else float("inf"))
    return shops


@router.post("", response_model=ShopOut, status_code=status.HTTP_201_CREATED)
def create_shop(
    payload: ShopCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    shop_id = f"shop-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()

    if payload.timings_known and not payload.weekly_hours:
        weekly = {d: DayHours().model_dump() for d in DAYS}
    else:
        weekly = {k.lower(): v.model_dump() for k, v in payload.weekly_hours.items()}

    special = {k: v.model_dump() for k, v in payload.special_hours.items()}
    closed_days = [d.lower() for d in payload.closed_days]

    conn.execute(
        """
        INSERT INTO shops (
            id, name, category, address, latitude, longitude,
            timings_known, weekly_hours_json, closed_days_json, special_hours_json, created_by, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            shop_id,
            payload.name.strip(),
            payload.category.strip(),
            payload.address.strip(),
            payload.latitude,
            payload.longitude,
            1 if payload.timings_known else 0,
            json.dumps(weekly),
            json.dumps(closed_days),
            json.dumps(special),
            user_row["id"],
            now,
        ),
    )
    row = conn.execute("SELECT * FROM shops WHERE id = ?", (shop_id,)).fetchone()
    return _row_to_shop_out(row)


@router.put("/{shop_id}/timings", response_model=ShopOut)
def update_shop_timings(
    shop_id: str,
    payload: ShopTimingsUpdate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    existing = conn.execute("SELECT * FROM shops WHERE id = ?", (shop_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

    weekly = {k.lower(): v.model_dump() for k, v in payload.weekly_hours.items()}
    special = {k: v.model_dump() for k, v in payload.special_hours.items()}
    closed_days = [d.lower() for d in payload.closed_days]

    conn.execute(
        """
        UPDATE shops
        SET timings_known = ?, weekly_hours_json = ?, closed_days_json = ?, special_hours_json = ?
        WHERE id = ?
        """,
        (
            1 if payload.timings_known else 0,
            json.dumps(weekly),
            json.dumps(closed_days),
            json.dumps(special),
            shop_id,
        ),
    )
    row = conn.execute("SELECT * FROM shops WHERE id = ?", (shop_id,)).fetchone()
    return _row_to_shop_out(row)
