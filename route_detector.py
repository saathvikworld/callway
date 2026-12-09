"""Route-change detection logic.

Determines whether the user has meaningfully deviated from their planned/usual route
and whether a pending shop on that route is now likely to be missed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .geo import haversine_distance_m, point_to_polyline_distance_m


@dataclass
class RouteDeviationResult:
    deviation_m: float
    nearest_segment_idx: int
    is_meaningful_deviation: bool


def evaluate_route_deviation(
    current_lat: float,
    current_lng: float,
    waypoints: List[Dict[str, float]],
    threshold_m: float = 250.0,
) -> RouteDeviationResult:
    """Measure lateral distance from current GPS position to the planned route polyline."""
    deviation_m, seg_idx = point_to_polyline_distance_m(current_lat, current_lng, waypoints)
    return RouteDeviationResult(
        deviation_m=deviation_m,
        nearest_segment_idx=seg_idx,
        is_meaningful_deviation=deviation_m >= threshold_m,
    )


def is_shop_affected_by_route_change(
    current_lat: float,
    current_lng: float,
    shop_lat: float,
    shop_lng: float,
    waypoints: List[Dict[str, float]],
    off_route_streak: int,
    deviation_m: float,
    required_streak: int = 2,
    deviation_threshold_m: float = 250.0,
) -> bool:
    """Return True when a shop on the planned route is likely to be missed due to a route change.

    Guards against false positives from GPS jitter or tiny temporary detours:
    1. Requires `off_route_streak >= required_streak` consecutive off-route pings.
    2. Requires lateral deviation from planned route >= `deviation_threshold_m` (default 250m).
    3. Confirms the shop actually lies along the planned route corridor (within 300m of planned route)
       and the user is currently further than the shop's immediate approach radius (> 320m away).
    """
    if off_route_streak < required_streak or deviation_m < deviation_threshold_m:
        return False

    shop_dist_to_route_m, _ = point_to_polyline_distance_m(shop_lat, shop_lng, waypoints)
    if shop_dist_to_route_m > 300.0:
        # Shop wasn't on this usual route corridor to begin with.
        return False

    user_dist_to_shop_m = haversine_distance_m(current_lat, current_lng, shop_lat, shop_lng)
    # If the user is already right next to the shop, let the approaching-shop logic handle it.
    return user_dist_to_shop_m > 320.0
