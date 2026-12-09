"""Geospatial calculations for live GPS tracking, geofencing, ETA, and route distance."""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

EARTH_RADIUS_M = 6_371_000.0


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return great-circle distance between two WGS84 coordinates in metres."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_M * c


def _to_local_xy(lat: float, lng: float, ref_lat: float, ref_lng: float) -> Tuple[float, float]:
    """Equirectangular local tangent-plane projection in metres around (ref_lat, ref_lng)."""
    cos_ref = math.cos(math.radians(ref_lat))
    x = math.radians(lng - ref_lng) * EARTH_RADIUS_M * cos_ref
    y = math.radians(lat - ref_lat) * EARTH_RADIUS_M
    return x, y


def point_to_segment_distance_m(
    p_lat: float,
    p_lng: float,
    a_lat: float,
    a_lng: float,
    b_lat: float,
    b_lng: float,
) -> float:
    """Minimum distance in metres from point P to line segment AB."""
    px, py = _to_local_xy(p_lat, p_lng, a_lat, a_lng)
    ax, ay = 0.0, 0.0
    bx, by = _to_local_xy(b_lat, b_lng, a_lat, a_lng)

    dx = bx - ax
    dy = by - ay
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq <= 1e-9:
        return math.hypot(px - ax, py - ay)

    t = ((px - ax) * dx + (py - ay) * dy) / seg_len_sq
    t = max(0.0, min(1.0, t))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def point_to_polyline_distance_m(
    lat: float,
    lng: float,
    waypoints: List[Dict[str, float]],
) -> Tuple[float, int]:
    """Return (minimum distance in metres to polyline, nearest segment index)."""
    if not waypoints:
        return 0.0, 0
    if len(waypoints) == 1:
        return haversine_distance_m(lat, lng, waypoints[0]["lat"], waypoints[0]["lng"]), 0

    best_dist = float("inf")
    best_idx = 0
    for idx in range(len(waypoints) - 1):
        a = waypoints[idx]
        b = waypoints[idx + 1]
        d = point_to_segment_distance_m(lat, lng, a["lat"], a["lng"], b["lat"], b["lng"])
        if d < best_dist:
            best_dist = d
            best_idx = idx
    return best_dist, best_idx


def estimate_eta_minutes(distance_m: float, speed_mps: float) -> float:
    """Estimate travel time in minutes.

    Uses current speed when moving (>= 2.0 m/s), otherwise assumes conservative urban
    travel speed (~22 km/h = 6.1 m/s) so stationary traffic-light pings don't produce infinite ETA.
    """
    if distance_m <= 10.0:
        return 0.0
    effective_speed = speed_mps if speed_mps >= 2.0 else 6.1
    return (distance_m / effective_speed) / 60.0
