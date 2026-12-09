"""Street Specialties discovery and quick-buy router."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..database import utc_now_iso
from ..deps import get_current_user_row, get_db
from ..schemas import (
    StreetPurchaseCreate,
    StreetPurchaseOut,
    StreetShopOption,
    StreetSpecialtyCreate,
    StreetSpecialtyItem,
    StreetSpecialtyOut,
    Waypoint,
)
from ..services.geo import haversine_distance_m, point_to_polyline_distance_m

router = APIRouter(prefix="/api/streets", tags=["streets"])


def _row_to_street_out(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    ref_lat: Optional[float] = None,
    ref_lng: Optional[float] = None,
) -> StreetSpecialtyOut:
    waypoints = [Waypoint(**w) for w in json.loads(row["waypoints_json"])]
    items = [StreetSpecialtyItem(**i) for i in json.loads(row["recommended_items_json"])]
    dist = None
    if ref_lat is not None and ref_lng is not None:
        if len(waypoints) >= 2:
            dist, _ = point_to_polyline_distance_m(ref_lat, ref_lng, [w.model_dump() for w in waypoints])
        else:
            dist = haversine_distance_m(ref_lat, ref_lng, row["center_lat"], row["center_lng"])
        dist = round(dist, 1)

    raw_shop_ids = json.loads(row["shop_ids_json"]) if row["shop_ids_json"] else []
    ordered_ids = []
    for sid in [row["shop_id"], *raw_shop_ids]:
        if sid and sid not in ordered_ids:
            ordered_ids.append(sid)

    rec_shops: List[StreetShopOption] = []
    for sid in ordered_ids:
        srow = conn.execute("SELECT id, name, address, latitude, longitude FROM shops WHERE id = ?", (sid,)).fetchone()
        if not srow:
            continue
        s_dist = None
        if ref_lat is not None and ref_lng is not None:
            s_dist = round(haversine_distance_m(ref_lat, ref_lng, srow["latitude"], srow["longitude"]), 1)
        rec_shops.append(
            StreetShopOption(
                shop_id=srow["id"],
                shop_name=srow["name"],
                shop_address=srow["address"],
                distance_m=s_dist,
            )
        )

    return StreetSpecialtyOut(
        id=row["id"],
        street_name=row["street_name"],
        famous_for=row["famous_for"],
        description=row["description"],
        recommended_items=items,
        shop_id=row["shop_id"],
        shop_name=row["shop_name"],
        shop_address=row["shop_address"],
        shop_lat=row["shop_lat"],
        shop_lng=row["shop_lng"],
        recommended_shops=rec_shops,
        center_lat=row["center_lat"],
        center_lng=row["center_lng"],
        radius_m=row["radius_m"],
        waypoints=waypoints,
        distance_m=dist,
        created_at=row["created_at"],
    )


@router.get("", response_model=List[StreetSpecialtyOut])
def list_street_specialties(
    lat: Optional[float] = Query(default=None),
    lng: Optional[float] = Query(default=None),
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute(
        """
        SELECT st.*, s.name AS shop_name, s.address AS shop_address, s.latitude AS shop_lat, s.longitude AS shop_lng
        FROM street_specialties st
        JOIN shops s ON st.shop_id = s.id
        ORDER BY st.created_at DESC
        """
    ).fetchall()
    out = [_row_to_street_out(conn, r, lat, lng) for r in rows]
    if lat is not None and lng is not None:
        out.sort(key=lambda x: x.distance_m if x.distance_m is not None else float("inf"))
    return out


@router.post("", response_model=StreetSpecialtyOut, status_code=status.HTTP_201_CREATED)
def create_street_specialty(
    payload: StreetSpecialtyCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    shop = conn.execute("SELECT id FROM shops WHERE id = ?", (payload.shop_id,)).fetchone()
    if not shop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked shop not found")

    shop_ids_all = []
    for sid in [payload.shop_id, *payload.shop_ids]:
        if sid and sid not in shop_ids_all:
            shop_ids_all.append(sid)

    street_id = f"street-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO street_specialties (
            id, street_name, famous_for, description, recommended_items_json,
            shop_id, shop_ids_json, center_lat, center_lng, radius_m, waypoints_json, created_by, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            street_id,
            payload.street_name.strip(),
            payload.famous_for.strip(),
            payload.description.strip(),
            json.dumps([i.model_dump() for i in payload.recommended_items]),
            payload.shop_id,
            json.dumps(shop_ids_all),
            payload.center_lat,
            payload.center_lng,
            payload.radius_m,
            json.dumps([w.model_dump() for w in payload.waypoints]),
            user_row["id"],
            now,
        ),
    )

    row = conn.execute(
        """
        SELECT st.*, s.name AS shop_name, s.address AS shop_address, s.latitude AS shop_lat, s.longitude AS shop_lng
        FROM street_specialties st
        JOIN shops s ON st.shop_id = s.id
        WHERE st.id = ?
        """,
        (street_id,),
    ).fetchone()
    return _row_to_street_out(conn, row)


@router.post("/purchase", response_model=StreetPurchaseOut, status_code=status.HTTP_201_CREATED)
def purchase_street_items(
    payload: StreetPurchaseCreate,
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    street = conn.execute("SELECT * FROM street_specialties WHERE id = ?", (payload.street_id,)).fetchone()
    if not street:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Street specialty not found")

    shop = conn.execute("SELECT * FROM shops WHERE id = ?", (payload.shop_id,)).fetchone()
    if not shop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected shop not found")

    cleaned_items = [i.strip() for i in payload.selected_items if i and i.strip()]
    if not cleaned_items:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Select at least one item")

    now = utc_now_iso()
    task_id: Optional[str] = None
    order_status = "confirmed"

    if payload.create_task:
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        conn.execute(
            """
            INSERT INTO tasks (
                id, title, items_json, notes, created_by, assigned_to, family_group_id,
                shop_id, status, reminder_distance_m, is_family_shared, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, NULL, ?, 'pending', 300, 0, ?)
            """,
            (
                task_id,
                f"Street Pick: {street['street_name']}",
                json.dumps(cleaned_items),
                payload.notes.strip() or f"Famous specialty on {street['street_name']}",
                user_row["id"],
                user_row["id"],
                payload.shop_id,
                now,
            ),
        )
        order_status = "added_to_stop_tasks"

    order_id = f"sord-{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO street_orders (
            id, user_id, street_id, shop_id, selected_items_json, notes, status, task_id, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            user_row["id"],
            payload.street_id,
            payload.shop_id,
            json.dumps(cleaned_items),
            payload.notes.strip(),
            order_status,
            task_id,
            now,
        ),
    )

    return StreetPurchaseOut(
        id=order_id,
        user_id=user_row["id"],
        street_id=payload.street_id,
        street_name=street["street_name"],
        shop_id=payload.shop_id,
        shop_name=shop["name"],
        selected_items=cleaned_items,
        notes=payload.notes.strip(),
        status=order_status,
        task_id=task_id,
        created_at=now,
    )


@router.get("/purchases", response_model=List[StreetPurchaseOut])
def list_street_purchases(
    user_row: sqlite3.Row = Depends(get_current_user_row),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute(
        """
        SELECT o.*, st.street_name, s.name AS shop_name
        FROM street_orders o
        JOIN street_specialties st ON o.street_id = st.id
        JOIN shops s ON o.shop_id = s.id
        WHERE o.user_id = ?
        ORDER BY o.created_at DESC
        LIMIT 50
        """,
        (user_row["id"],),
    ).fetchall()
    return [
        StreetPurchaseOut(
            id=r["id"],
            user_id=r["user_id"],
            street_id=r["street_id"],
            street_name=r["street_name"],
            shop_id=r["shop_id"],
            shop_name=r["shop_name"],
            selected_items=json.loads(r["selected_items_json"]),
            notes=r["notes"],
            status=r["status"],
            task_id=r["task_id"],
            created_at=r["created_at"],
        )
        for r in rows
    ]
