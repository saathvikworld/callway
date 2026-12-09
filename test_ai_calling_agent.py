"""Comprehensive end-to-end tests for AI Calling Agent backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/ is importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path):
    db_file = str(tmp_path / "test_agent.db")
    cfg = Settings(
        app_name="AI Calling Agent Test",
        base_dir=BACKEND_DIR.parent,
        db_path=db_file,
        auth_secret="test-secret-key-123",
        token_ttl_hours=24,
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        firebase_credentials_path="",
        google_maps_api_key="",
    )
    app = create_app(settings=cfg, seed_demo=True)
    with TestClient(app) as tc:
        yield tc


def _login(client: TestClient, email: str, password: str) -> tuple[str, dict]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    return data["access_token"], data["user"]


def test_health_and_demo_auth(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    token, user = _login(client, "student@aicalling.app", "student123")
    assert user["email"] == "student@aicalling.app"
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["family_role"] == "Son"


def test_register_family_create_join_and_assign_task(client: TestClient):
    r1 = client.post(
        "/api/auth/register",
        json={"name": "Dad", "email": "dad@example.com", "password": "password123", "family_role": "Dad"},
    )
    assert r1.status_code == 201
    dad_token = r1.json()["access_token"]

    r2 = client.post(
        "/api/auth/register",
        json={"name": "Maya", "email": "maya@example.com", "password": "password123", "family_role": "Daughter"},
    )
    assert r2.status_code == 201
    maya_token = r2.json()["access_token"]
    maya_id = r2.json()["user"]["id"]

    fam = client.post(
        "/api/family/create",
        json={"name": "Patel Family"},
        headers={"Authorization": f"Bearer {dad_token}"},
    )
    assert fam.status_code == 201
    invite_code = fam.json()["family"]["invite_code"]

    joined = client.post(
        "/api/family/join",
        json={"invite_code": invite_code},
        headers={"Authorization": f"Bearer {maya_token}"},
    )
    assert joined.status_code == 200
    assert len(joined.json()["family"]["members"]) == 2

    # Dad assigns task to Maya at FreshMart Grocery
    task_resp = client.post(
        "/api/tasks",
        json={
            "title": "Buy Fresh Fruit",
            "items": ["Apples", "Bananas"],
            "notes": "Pick ripe ones",
            "shop_id": "shop-grocery-main",
            "assigned_to": maya_id,
            "reminder_distance_m": 300,
        },
        headers={"Authorization": f"Bearer {dad_token}"},
    )
    assert task_resp.status_code == 201
    t = task_resp.json()
    assert t["is_family_shared"] is True
    assert t["assigned_to"] == maya_id

    # Maya disables sharing task status -> Dad sees 'private' status
    perms = r2.json()["user"]["permission_settings"]
    perms["share_task_status_with_family"] = False
    p_upd = client.put(
        "/api/auth/permissions",
        json=perms,
        headers={"Authorization": f"Bearer {maya_token}"},
    )
    assert p_upd.status_code == 200

    dad_tasks = client.get("/api/tasks?scope=family_sent", headers={"Authorization": f"Bearer {dad_token}"})
    assert dad_tasks.status_code == 200
    assert dad_tasks.json()[0]["status"] == "private"


def test_approaching_shop_300m_and_deduplication(client: TestClient):
    token, _ = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    # FreshMart Grocery Store is at (12.9716, 77.6412).
    # Ping ~180m north-west along the College->Home route at 17:30 on Monday (shop open 07:00-21:30).
    ping1 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9729,
            "longitude": 77.6401,
            "speed_mps": 8.0,
            "current_time_iso": "2026-11-30T17:30:00",  # Monday
        },
        headers=headers,
    )
    assert ping1.status_code == 200
    data1 = ping1.json()
    assert data1["tracking_enabled"] is True
    assert data1["is_off_route"] is False
    approaching_alerts = [a for a in data1["alerts"] if a["reminder_type"] == "approaching_shop"]
    assert len(approaching_alerts) == 1
    alert = approaching_alerts[0]
    assert "FreshMart Grocery Store" in alert["spoken_message"]
    assert "Milk" in alert["spoken_message"]
    assert "Mom" in alert["spoken_message"]

    # Immediate second ping near same shop must NOT create a duplicate call
    ping2 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9722,
            "longitude": 77.6407,
            "speed_mps": 8.0,
            "current_time_iso": "2026-11-30T17:30:20",
        },
        headers=headers,
    )
    assert ping2.status_code == 200
    assert len([a for a in ping2.json()["alerts"] if a["reminder_type"] == "approaching_shop"]) == 0


def test_shop_closed_eta_warning_and_no_ordinary_reminder(client: TestClient):
    token, _ = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    # Campus Stationery closes at 19:00 on Monday; located at (12.9758, 77.6380).
    # User is ~200m away at 19:25 -> ETA is ~19:25 (past 19:00 closing time).
    resp = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9768,
            "longitude": 77.6372,
            "speed_mps": 7.5,
            "current_time_iso": "2026-11-30T19:25:00",  # Monday
        },
        headers=headers,
    )
    assert resp.status_code == 200
    alerts = resp.json()["alerts"]
    stationery_alerts = [a for a in alerts if a["shop_id"] == "shop-stationery-early"]
    assert len(stationery_alerts) == 1
    assert stationery_alerts[0]["reminder_type"] == "shop_closed"
    assert "19:00" in stationery_alerts[0]["spoken_message"]
    assert "closed" in stationery_alerts[0]["spoken_message"].lower()


def test_unknown_shop_timings_prompts_user(client: TestClient):
    token, _ = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    # Create a shop with timings_known=False
    shop_resp = client.post(
        "/api/shops",
        json={
            "name": "Corner Baker",
            "category": "Bakery",
            "address": "Main Cross",
            "latitude": 12.9700,
            "longitude": 77.6425,
            "timings_known": False,
        },
        headers=headers,
    )
    assert shop_resp.status_code == 201
    shop_id = shop_resp.json()["id"]

    task_resp = client.post(
        "/api/tasks",
        json={
            "title": "Buy Bread",
            "items": ["Whole Wheat Bread"],
            "shop_id": shop_id,
            "reminder_distance_m": 300,
        },
        headers=headers,
    )
    assert task_resp.status_code == 201

    ping = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9708,
            "longitude": 77.6420,
            "speed_mps": 6.0,
            "current_time_iso": "2026-11-30T17:00:00",
        },
        headers=headers,
    )
    assert ping.status_code == 200
    unknown_alerts = [a for a in ping.json()["alerts"] if a["shop_id"] == shop_id]
    assert len(unknown_alerts) == 1
    assert unknown_alerts[0]["reminder_type"] == "timings_unknown"
    assert "confirm its timings" in unknown_alerts[0]["spoken_message"].lower()


def test_route_change_detection_filters_jitter_and_alerts_on_meaningful_deviation(client: TestClient):
    token, _ = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    # Usual route runs along ~77.6350..77.6500.
    # 1. Single off-route ping (~900m east at 77.6510) -> streak=1, must NOT trigger route-change yet
    p1 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9740,
            "longitude": 77.6510,
            "speed_mps": 9.0,
            "current_time_iso": "2026-11-30T17:15:00",
        },
        headers=headers,
    )
    assert p1.status_code == 200
    assert p1.json()["is_off_route"] is True
    assert p1.json()["off_route_streak"] == 1
    assert len([a for a in p1.json()["alerts"] if a["reminder_type"] == "route_changed"]) == 0

    # 2. Second consecutive off-route ping (~1.1 km east) -> streak=2, triggers route_changed call!
    p2 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9710,
            "longitude": 77.6525,
            "speed_mps": 9.0,
            "current_time_iso": "2026-11-30T17:15:20",
        },
        headers=headers,
    )
    assert p2.status_code == 200
    data2 = p2.json()
    assert data2["off_route_streak"] == 2
    route_alerts = [a for a in data2["alerts"] if a["reminder_type"] == "route_changed"]
    assert len(route_alerts) >= 1
    grocery_alert = next(a for a in route_alerts if a["shop_id"] == "shop-grocery-main")
    assert "changed your usual route" in grocery_alert["spoken_message"].lower()
    assert "FreshMart Grocery Store" in grocery_alert["spoken_message"]
    assert "Milk" in grocery_alert["spoken_message"]

    # 3. Third off-route ping must NOT spam repeated route-change calls
    p3 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9685,
            "longitude": 77.6535,
            "speed_mps": 9.0,
            "current_time_iso": "2026-11-30T17:15:40",
        },
        headers=headers,
    )
    assert p3.status_code == 200
    assert len([a for a in p3.json()["alerts"] if a["reminder_type"] == "route_changed"]) == 0

    # 4. Acknowledge alert & mark task completed via call
    ack = client.post(
        f"/api/journey/reminders/{grocery_alert['reminder_id']}/acknowledge",
        json={"acknowledgement_status": "completed_via_call", "mark_task_completed": True},
        headers=headers,
    )
    assert ack.status_code == 200
    assert ack.json()["acknowledgement_status"] == "completed_via_call"

    hist = client.get("/api/journey/reminders", headers=headers)
    assert hist.status_code == 200
    assert any(r["id"] == grocery_alert["reminder_id"] for r in hist.json())


def test_privacy_disable_location_stops_tracking(client: TestClient):
    token, user = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    perms = user["permission_settings"]
    perms["foreground_location"] = False
    client.put("/api/auth/permissions", json=perms, headers=headers)

    ping = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9716,
            "longitude": 77.6412,
            "speed_mps": 8.0,
            "current_time_iso": "2026-11-30T17:30:00",
        },
        headers=headers,
    )
    assert ping.status_code == 200
    assert ping.json()["tracking_enabled"] is False
    assert ping.json()["alerts"] == []
    assert ping.json()["street_discoveries"] == []


def test_street_specialty_discovery_selection_and_purchase(client: TestClient):
    token, _ = _login(client, "student@aicalling.app", "student123")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. List seeded famous streets
    streets_resp = client.get("/api/streets?lat=12.9682&lng=77.6445", headers=headers)
    assert streets_resp.status_code == 200
    streets = streets_resp.json()
    assert len(streets) >= 3
    assert streets[0]["street_name"] == "CMH Road Wellness Crossing"

    # 2. Ping GPS inside CMH Road Wellness Crossing -> triggers street discovery alert
    ping1 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9682,
            "longitude": 77.6445,
            "speed_mps": 5.0,
            "current_time_iso": "2026-11-30T16:30:00",
        },
        headers=headers,
    )
    assert ping1.status_code == 200
    discoveries = ping1.json()["street_discoveries"]
    assert len(discoveries) == 1
    d = discoveries[0]
    assert d["street_name"] == "CMH Road Wellness Crossing"
    assert d["shop_name"] == "MedPlus Care Pharmacy"
    assert "famous for" in d["spoken_message"].lower()
    assert len(d["recommended_items"]) >= 3

    # 3. Immediate second ping on same street must NOT spam duplicate discovery
    ping2 = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9683,
            "longitude": 77.6446,
            "speed_mps": 5.0,
            "current_time_iso": "2026-11-30T16:31:00",
        },
        headers=headers,
    )
    assert ping2.status_code == 200
    assert ping2.json()["street_discoveries"] == []

    # 4. User selects suggested items and buys them from the recommended shop (plus adds stop task)
    selected = [d["recommended_items"][0]["name"], d["recommended_items"][1]["name"]]
    buy_resp = client.post(
        "/api/streets/purchase",
        json={
            "street_id": d["street_id"],
            "shop_id": d["shop_id"],
            "selected_items": selected,
            "create_task": True,
            "notes": "Pick up herbal tea on the way",
        },
        headers=headers,
    )
    assert buy_resp.status_code == 201
    purchase = buy_resp.json()
    assert purchase["shop_id"] == d["shop_id"]
    assert purchase["selected_items"] == selected
    assert purchase["task_id"] is not None

    # 5. Purchases list includes the new order
    hist_resp = client.get("/api/streets/purchases", headers=headers)
    assert hist_resp.status_code == 200
    assert any(p["id"] == purchase["id"] for p in hist_resp.json())

    # 6. Enter 100 Feet Road, Indiranagar -> discovers street with MULTIPLE shops to pick from
    ping_100ft = client.post(
        "/api/journey/telemetry",
        json={
            "latitude": 12.9739,
            "longitude": 77.6392,
            "speed_mps": 5.5,
            "current_time_iso": "2026-11-30T16:35:00",
        },
        headers=headers,
    )
    assert ping_100ft.status_code == 200
    d100 = ping_100ft.json()["street_discoveries"][0]
    assert d100["street_name"] == "100 Feet Road, Indiranagar"
    assert len(d100["recommended_shops"]) >= 2
    alt_shop_id = d100["recommended_shops"][1]["shop_id"]
    buy_alt = client.post(
        "/api/streets/purchase",
        json={
            "street_id": d100["street_id"],
            "shop_id": alt_shop_id,
            "selected_items": [d100["recommended_items"][0]["name"]],
            "create_task": False,
        },
        headers=headers,
    )
    assert buy_alt.status_code == 201
    assert buy_alt.json()["shop_id"] == alt_shop_id

    # 7. Create a custom street specialty entry via backend knowledge API
    create_resp = client.post(
        "/api/streets",
        json={
            "street_name": "VV Puram Food Street",
            "famous_for": "Hot Masala Dosa & Holige",
            "description": "Evening street food hub",
            "recommended_items": [{"name": "Masala Dosa", "category": "Food", "price_hint": "₹90"}],
            "shop_id": "shop-grocery-main",
            "center_lat": 12.9450,
            "center_lng": 77.5750,
            "radius_m": 250,
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    assert create_resp.json()["street_name"] == "VV Puram Food Street"
