"""SQLite database initialization and connection helpers.

Schema implements all core collections/tables requested:
- users (with family_group_id and privacy/permission settings)
- family_groups (family sharing groups and invite codes)
- shops (coordinates, opening/closing hours per day, closed days, special holidays)
- tasks (personal & family-shared tasks linked to shops and configurable reminder distance)
- routes (saved planned/usual routes with polyline waypoints and status)
- reminder_history (triggered reminders, trigger coordinates, acknowledgement status)
- journey_states (tracks consecutive route deviations & active journey cooldowns)
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from .auth import hash_password


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS family_groups (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    invite_code TEXT UNIQUE NOT NULL,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    family_group_id TEXT,
    family_role TEXT NOT NULL DEFAULT 'Member',
    permission_settings_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (family_group_id) REFERENCES family_groups(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS shops (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Grocery',
    address TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    timings_known INTEGER NOT NULL DEFAULT 1,
    weekly_hours_json TEXT NOT NULL,
    closed_days_json TEXT NOT NULL,
    special_hours_json TEXT NOT NULL DEFAULT '{}',
    created_by TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    items_json TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL,
    assigned_to TEXT NOT NULL,
    family_group_id TEXT,
    shop_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    reminder_distance_m INTEGER NOT NULL DEFAULT 300,
    is_family_shared INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS routes (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    start_name TEXT NOT NULL,
    start_lat REAL NOT NULL,
    start_lng REAL NOT NULL,
    end_name TEXT NOT NULL,
    end_lat REAL NOT NULL,
    end_lng REAL NOT NULL,
    waypoints_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reminder_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    shop_id TEXT NOT NULL,
    reminder_type TEXT NOT NULL,
    message TEXT NOT NULL,
    trigger_lat REAL NOT NULL,
    trigger_lng REAL NOT NULL,
    trigger_time TEXT NOT NULL,
    acknowledgement_status TEXT NOT NULL DEFAULT 'unacknowledged',
    acknowledged_at TEXT,
    dedupe_key TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS journey_states (
    user_id TEXT NOT NULL,
    route_id TEXT NOT NULL,
    off_route_streak INTEGER NOT NULL DEFAULT 0,
    last_lat REAL,
    last_lng REAL,
    last_speed_mps REAL DEFAULT 0.0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, route_id)
);

CREATE TABLE IF NOT EXISTS street_specialties (
    id TEXT PRIMARY KEY,
    street_name TEXT NOT NULL,
    famous_for TEXT NOT NULL,
    description TEXT NOT NULL,
    recommended_items_json TEXT NOT NULL,
    shop_id TEXT NOT NULL,
    shop_ids_json TEXT NOT NULL DEFAULT '[]',
    center_lat REAL NOT NULL,
    center_lng REAL NOT NULL,
    radius_m INTEGER NOT NULL DEFAULT 300,
    waypoints_json TEXT NOT NULL DEFAULT '[]',
    created_by TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS street_alert_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    street_id TEXT NOT NULL,
    shop_id TEXT NOT NULL,
    message TEXT NOT NULL,
    trigger_lat REAL NOT NULL,
    trigger_lng REAL NOT NULL,
    trigger_time TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (street_id) REFERENCES street_specialties(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS street_orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    street_id TEXT NOT NULL,
    shop_id TEXT NOT NULL,
    selected_items_json TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'confirmed',
    task_id TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (street_id) REFERENCES street_specialties(id) ON DELETE CASCADE,
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tasks_assigned ON tasks(assigned_to, status);
CREATE INDEX IF NOT EXISTS idx_tasks_shop ON tasks(shop_id);
CREATE INDEX IF NOT EXISTS idx_reminder_dedupe ON reminder_history(user_id, dedupe_key, trigger_time);
CREATE INDEX IF NOT EXISTS idx_street_alert_cooldown ON street_alert_history(user_id, street_id, trigger_time);
"""


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str, seed_demo: bool = True) -> None:
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        # Lightweight migration for existing DBs created before shop_ids_json was added
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(street_specialties)").fetchall()}
        if "shop_ids_json" not in cols:
            conn.execute("ALTER TABLE street_specialties ADD COLUMN shop_ids_json TEXT NOT NULL DEFAULT '[]'")
        if seed_demo:
            _seed_initial_data(conn)
            _seed_street_specialties(conn)


def _default_weekly_hours(open_time: str = "07:00", close_time: str = "21:30", sunday_close: str = "20:00") -> dict:
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    hours = {}
    for d in days:
        if d == "sunday":
            hours[d] = {"open": open_time, "close": sunday_close, "closed": False}
        else:
            hours[d] = {"open": open_time, "close": close_time, "closed": False}
    return hours


def _seed_initial_data(conn: sqlite3.Connection) -> None:
    existing_users = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
    if existing_users > 0:
        return

    now = utc_now_iso()
    family_id = "fam-sharma-001"
    student_id = "usr-student-001"
    mom_id = "usr-mom-001"

    default_perms = json.dumps({
        "foreground_location": True,
        "background_location": True,
        "share_task_status_with_family": True,
        "share_live_location_with_family": False,
        "voice_calls_enabled": True,
        "safe_driving_mode": True,
        "default_reminder_distance_m": 300,
    })

    conn.execute(
        "INSERT INTO family_groups (id, name, invite_code, created_by, created_at) VALUES (?, ?, ?, ?, ?)",
        (family_id, "Home Family Group", "HOME2026", mom_id, now),
    )

    conn.execute(
        """
        INSERT INTO users (id, name, email, password_hash, family_group_id, family_role, permission_settings_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (student_id, "Aarav (Student)", "student@aicalling.app", hash_password("student123"), family_id, "Son", default_perms, now),
    )
    conn.execute(
        """
        INSERT INTO users (id, name, email, password_hash, family_group_id, family_role, permission_settings_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (mom_id, "Mom", "mom@aicalling.app", hash_password("mom12345"), family_id, "Mom", default_perms, now),
    )

    # Seed realistic shops along a sample College -> Home commute corridor (Bengaluru Indiranagar/Koramangala example)
    # Users can also pick/add any custom shop anywhere in the world via the interactive map!
    shops = [
        (
            "shop-grocery-main",
            "FreshMart Grocery Store",
            "Grocery",
            "100 Feet Rd, Main College-Home Corridor",
            12.9716,
            77.6412,
            1,
            json.dumps(_default_weekly_hours("07:00", "21:30", "20:00")),
            json.dumps([]),
            json.dumps({}),
        ),
        (
            "shop-stationery-early",
            "Campus Stationery & Books",
            "Stationery",
            "12th Main Junction, Near College Gate",
            12.9758,
            77.6380,
            1,
            json.dumps(_default_weekly_hours("08:30", "19:00", "14:00")),
            json.dumps(["sunday"]),
            json.dumps({}),
        ),
        (
            "shop-pharmacy-24",
            "MedPlus Care Pharmacy",
            "Pharmacy",
            "CMH Road Crossing",
            12.9682,
            77.6445,
            1,
            json.dumps(_default_weekly_hours("08:00", "22:30", "22:00")),
            json.dumps([]),
            json.dumps({}),
        ),
        (
            "shop-parcel-hub",
            "QuickDrop Parcel Locker",
            "Parcel",
            "80 Feet Road Stop",
            12.9648,
            77.6480,
            1,
            json.dumps(_default_weekly_hours("09:00", "18:30", "13:00")),
            json.dumps(["sunday"]),
            json.dumps({}),
        ),
    ]
    for s in shops:
        conn.execute(
            """
            INSERT INTO shops (id, name, category, address, latitude, longitude, timings_known, weekly_hours_json, closed_days_json, special_hours_json, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*s, student_id, now),
        )

    # Usual College -> Home route passing FreshMart Grocery Store and MedPlus
    usual_waypoints = [
        {"lat": 12.9800, "lng": 77.6350},  # College
        {"lat": 12.9758, "lng": 77.6380},  # Near Campus Stationery
        {"lat": 12.9716, "lng": 77.6412},  # FreshMart Grocery Store
        {"lat": 12.9682, "lng": 77.6445},  # MedPlus Care Pharmacy
        {"lat": 12.9620, "lng": 77.6500},  # Home
    ]
    conn.execute(
        """
        INSERT INTO routes (id, user_id, name, start_name, start_lat, start_lng, end_name, end_lat, end_lng, waypoints_json, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "route-college-home",
            student_id,
            "College to Home (Usual Route)",
            "Engineering College",
            12.9800,
            77.6350,
            "Home",
            12.9620,
            77.6500,
            json.dumps(usual_waypoints),
            "active",
            now,
        ),
    )

    # Initial tasks: 1 family task from Mom, 1 personal task
    conn.execute(
        """
        INSERT INTO tasks (id, title, items_json, notes, created_by, assigned_to, family_group_id, shop_id, status, reminder_distance_m, is_family_shared, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            f"task-{uuid.uuid4().hex[:8]}",
            "Buy Evening Groceries",
            json.dumps(["Milk (2 litres)", "Eggs (1 dozen)", "Fresh Vegetables"]),
            "Pick up on your way back from college before going home.",
            mom_id,
            student_id,
            family_id,
            "shop-grocery-main",
            "pending",
            300,
            1,
            now,
        ),
    )
    conn.execute(
        """
        INSERT INTO tasks (id, title, items_json, notes, created_by, assigned_to, family_group_id, shop_id, status, reminder_distance_m, is_family_shared, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            f"task-{uuid.uuid4().hex[:8]}",
            "Purchase Lab Notebooks",
            json.dumps(["200-page A4 Notebooks (3)", "Blue Gel Pens"]),
            "Closes early at 7 PM!",
            student_id,
            student_id,
            None,
            "shop-stationery-early",
            "pending",
            300,
            0,
            now,
        ),
    )


def _seed_street_specialties(conn: sqlite3.Connection) -> None:
    now = utc_now_iso()
    # Ensure a second specialty shop exists on 100 Feet Road so users can pick between shops on that street
    if not conn.execute("SELECT id FROM shops WHERE id = 'shop-roasters-100ft'").fetchone():
        conn.execute(
            """
            INSERT INTO shops (id, name, category, address, latitude, longitude, timings_known, weekly_hours_json, closed_days_json, special_hours_json, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "shop-roasters-100ft",
                "100ft Artisan Coffee & Bakery",
                "Cafe & Bakery",
                "100 Feet Rd, Opposite FreshMart",
                12.9718,
                77.6410,
                1,
                json.dumps(_default_weekly_hours("07:30", "22:00", "21:30")),
                json.dumps([]),
                json.dumps({}),
                "usr-student-001",
                now,
            ),
        )

    existing = conn.execute("SELECT COUNT(*) AS cnt FROM street_specialties").fetchone()["cnt"]
    if existing > 0:
        conn.execute(
            "UPDATE street_specialties SET shop_ids_json = ? WHERE id = 'street-100ft-indiranagar' AND (shop_ids_json = '[]' OR shop_ids_json = '')",
            (json.dumps(["shop-grocery-main", "shop-roasters-100ft"]),),
        )
        return

    streets = [
        (
            "street-100ft-indiranagar",
            "100 Feet Road, Indiranagar",
            "Fresh Filter Coffee, Organic A2 Farm Dairy & Artisanal Bakery",
            "A lively food & local market stretch famous for freshly roasted filter coffee blends, organic dairy, and warm sourdough loaves.",
            json.dumps([
                {"name": "Fresh Filter Coffee Powder (250g)", "category": "Beverages", "price_hint": "₹280"},
                {"name": "Organic A2 Farm Milk (1L)", "category": "Dairy", "price_hint": "₹95"},
                {"name": "Artisanal Sourdough Loaf", "category": "Bakery", "price_hint": "₹160"},
                {"name": "Homemade Mysore Pak Box", "category": "Sweets", "price_hint": "₹220"},
            ]),
            "shop-grocery-main",
            json.dumps(["shop-grocery-main", "shop-roasters-100ft"]),
            12.9716,
            77.6412,
            160,
            json.dumps([
                {"lat": 12.9735, "lng": 77.6396},
                {"lat": 12.9716, "lng": 77.6412},
                {"lat": 12.9708, "lng": 77.6419},
            ]),
            "usr-student-001",
            now,
        ),
        (
            "street-12th-main-books",
            "12th Main College Junction",
            "Academic Reference Books, Japanese Gel Pens & Sketchbooks",
            "Known among college students for specialty stationery, fine-tip pens, drafting tools, and engineering notebooks.",
            json.dumps([
                {"name": "Japanese 0.5mm Gel Pen Pack", "category": "Stationery", "price_hint": "₹180"},
                {"name": "Hardbound Dotted Sketchbook", "category": "Books", "price_hint": "₹240"},
                {"name": "A4 Engineering Graph Pad", "category": "Stationery", "price_hint": "₹110"},
            ]),
            "shop-stationery-early",
            json.dumps(["shop-stationery-early"]),
            12.9758,
            77.6380,
            160,
            json.dumps([
                {"lat": 12.9768, "lng": 77.6371},
                {"lat": 12.9758, "lng": 77.6380},
            ]),
            "usr-student-001",
            now,
        ),
        (
            "street-cmh-wellness",
            "CMH Road Wellness Crossing",
            "Ayurvedic Herbal Teas, Immunity Tonics & Travel First-Aid Kits",
            "Trusted neighbourhood wellness corner stocked with herbal infusions, natural remedies, and travel care kits.",
            json.dumps([
                {"name": "Tulsi Ginger Herbal Tea", "category": "Wellness", "price_hint": "₹195"},
                {"name": "Compact Travel First-Aid Kit", "category": "Care", "price_hint": "₹320"},
                {"name": "Electrolyte Hydration Pack", "category": "Health", "price_hint": "₹140"},
            ]),
            "shop-pharmacy-24",
            json.dumps(["shop-pharmacy-24"]),
            12.9682,
            77.6445,
            160,
            json.dumps([]),
            "usr-student-001",
            now,
        ),
    ]

    for st in streets:
        conn.execute(
            """
            INSERT INTO street_specialties (
                id, street_name, famous_for, description, recommended_items_json,
                shop_id, shop_ids_json, center_lat, center_lng, radius_m, waypoints_json, created_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            st,
        )
