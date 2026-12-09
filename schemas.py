"""Pydantic request and response schemas."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class PermissionSettings(BaseModel):
    foreground_location: bool = True
    background_location: bool = True
    share_task_status_with_family: bool = True
    share_live_location_with_family: bool = False
    voice_calls_enabled: bool = True
    safe_driving_mode: bool = True
    default_reminder_distance_m: int = Field(default=300, ge=50, le=5000)


class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    family_role: str = Field(default="Member", max_length=40)


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    family_group_id: Optional[str] = None
    family_role: str
    permission_settings: PermissionSettings
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class FamilyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class FamilyJoin(BaseModel):
    invite_code: str = Field(min_length=4, max_length=20)


class DayHours(BaseModel):
    open: str = Field(default="08:00", pattern=r"^\d{2}:\d{2}$")
    close: str = Field(default="21:00", pattern=r"^\d{2}:\d{2}$")
    closed: bool = False


class SpecialHourEntry(BaseModel):
    open: Optional[str] = None
    close: Optional[str] = None
    closed: bool = False
    note: str = ""


class ShopCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    category: str = Field(default="Grocery", max_length=50)
    address: str = Field(min_length=2, max_length=200)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timings_known: bool = True
    weekly_hours: Dict[str, DayHours] = Field(default_factory=dict)
    closed_days: List[str] = Field(default_factory=list)
    special_hours: Dict[str, SpecialHourEntry] = Field(default_factory=dict)


class ShopTimingsUpdate(BaseModel):
    timings_known: bool = True
    weekly_hours: Dict[str, DayHours]
    closed_days: List[str] = Field(default_factory=list)
    special_hours: Dict[str, SpecialHourEntry] = Field(default_factory=dict)


class ShopOut(BaseModel):
    id: str
    name: str
    category: str
    address: str
    latitude: float
    longitude: float
    timings_known: bool
    weekly_hours: Dict[str, DayHours]
    closed_days: List[str]
    special_hours: Dict[str, SpecialHourEntry]
    distance_m: Optional[float] = None
    created_at: str


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    items: List[str] = Field(default_factory=list)
    notes: str = Field(default="", max_length=400)
    shop_id: str
    assigned_to: Optional[str] = None
    reminder_distance_m: int = Field(default=300, ge=50, le=5000)


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    items: Optional[List[str]] = None
    notes: Optional[str] = Field(default=None, max_length=400)
    shop_id: Optional[str] = None
    reminder_distance_m: Optional[int] = Field(default=None, ge=50, le=5000)
    status: Optional[Literal["pending", "completed"]] = None


class TaskOut(BaseModel):
    id: str
    title: str
    items: List[str]
    notes: str
    created_by: str
    created_by_name: str
    assigned_to: str
    assigned_to_name: str
    family_group_id: Optional[str] = None
    shop_id: str
    shop_name: str
    shop_address: str
    shop_lat: float
    shop_lng: float
    shop_timings_known: bool
    status: str
    reminder_distance_m: int
    is_family_shared: bool
    created_at: str
    completed_at: Optional[str] = None


class Waypoint(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)


class RouteCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    start_name: str
    start_lat: float
    start_lng: float
    end_name: str
    end_lat: float
    end_lng: float
    waypoints: List[Waypoint] = Field(min_length=2)


class RouteOut(BaseModel):
    id: str
    user_id: str
    name: str
    start_name: str
    start_lat: float
    start_lng: float
    end_name: str
    end_lat: float
    end_lng: float
    waypoints: List[Waypoint]
    status: str
    created_at: str


class TelemetryPing(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    speed_mps: float = Field(default=8.33, ge=0.0, le=80.0)  # ~30 km/h default urban travel speed
    route_id: Optional[str] = None
    current_time_iso: Optional[str] = None  # Optional ISO timestamp for deterministic testing / timezone support
    heading_deg: Optional[float] = None


class TriggeredAlert(BaseModel):
    reminder_id: str
    task_id: str
    shop_id: str
    shop_name: str
    reminder_type: Literal[
        "approaching_shop",
        "route_changed",
        "shop_closing_soon",
        "shop_closed",
        "timings_unknown",
        "task_completed",
    ]
    headline: str
    spoken_message: str
    items: List[str]
    distance_to_shop_m: float
    eta_minutes: Optional[float] = None
    shop_closing_time: Optional[str] = None
    route_deviation_m: Optional[float] = None
    created_at: str


class StreetSpecialtyItem(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="Specialty", max_length=50)
    price_hint: str = Field(default="", max_length=30)


class StreetShopOption(BaseModel):
    shop_id: str
    shop_name: str
    shop_address: str
    distance_m: Optional[float] = None
    shop_status: str = "open"


class StreetSpecialtyCreate(BaseModel):
    street_name: str = Field(min_length=2, max_length=120)
    famous_for: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=400)
    recommended_items: List[StreetSpecialtyItem] = Field(min_length=1)
    shop_id: str
    shop_ids: List[str] = Field(default_factory=list)
    center_lat: float = Field(ge=-90.0, le=90.0)
    center_lng: float = Field(ge=-180.0, le=180.0)
    radius_m: int = Field(default=160, ge=50, le=3000)
    waypoints: List[Waypoint] = Field(default_factory=list)


class StreetSpecialtyOut(BaseModel):
    id: str
    street_name: str
    famous_for: str
    description: str
    recommended_items: List[StreetSpecialtyItem]
    shop_id: str
    shop_name: str
    shop_address: str
    shop_lat: float
    shop_lng: float
    recommended_shops: List[StreetShopOption] = Field(default_factory=list)
    center_lat: float
    center_lng: float
    radius_m: int
    waypoints: List[Waypoint]
    distance_m: Optional[float] = None
    created_at: str


class StreetDiscoveryAlert(BaseModel):
    discovery_id: str
    street_id: str
    street_name: str
    famous_for: str
    description: str
    shop_id: str
    shop_name: str
    shop_address: str
    shop_status: str
    recommended_shops: List[StreetShopOption] = Field(default_factory=list)
    distance_to_street_m: float
    distance_to_shop_m: float
    recommended_items: List[StreetSpecialtyItem]
    spoken_message: str
    created_at: str


class StreetPurchaseCreate(BaseModel):
    street_id: str
    shop_id: str
    selected_items: List[str] = Field(min_length=1)
    create_task: bool = False
    notes: str = Field(default="", max_length=300)


class StreetPurchaseOut(BaseModel):
    id: str
    user_id: str
    street_id: str
    street_name: str
    shop_id: str
    shop_name: str
    selected_items: List[str]
    notes: str
    status: str
    task_id: Optional[str] = None
    created_at: str


class TelemetryEvaluationOut(BaseModel):
    tracking_enabled: bool
    active_route_id: Optional[str] = None
    route_deviation_m: Optional[float] = None
    is_off_route: bool = False
    off_route_streak: int = 0
    evaluated_tasks_count: int = 0
    nearest_pending_shop_distance_m: Optional[float] = None
    alerts: List[TriggeredAlert] = Field(default_factory=list)
    street_discoveries: List[StreetDiscoveryAlert] = Field(default_factory=list)


class ReminderAcknowledge(BaseModel):
    acknowledgement_status: Literal["acknowledged", "snoozed", "completed_via_call"]
    mark_task_completed: bool = False


class ReminderHistoryOut(BaseModel):
    id: str
    user_id: str
    task_id: str
    task_title: str
    shop_id: str
    shop_name: str
    reminder_type: str
    message: str
    trigger_lat: float
    trigger_lng: float
    trigger_time: str
    acknowledgement_status: str
    acknowledged_at: Optional[str] = None
