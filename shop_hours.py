"""Shop opening/closing timings evaluation and ETA comparison."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any, Dict, List, Optional


@dataclass
class ShopScheduleAssessment:
    status: str  # "open", "shop_closing_soon", "shop_closed", "timings_unknown"
    open_time_str: Optional[str]
    close_time_str: Optional[str]
    eta_time_str: str
    minutes_until_close: Optional[float]
    note: str = ""


def _parse_hhmm(hhmm: str) -> time:
    parts = hhmm.strip().split(":")
    return time(hour=int(parts[0]), minute=int(parts[1]))


def evaluate_shop_timings(
    shop_row: Dict[str, Any],
    now_dt: datetime,
    eta_minutes: float,
    weekly_hours: Dict[str, Any],
    closed_days: List[str],
    special_hours: Dict[str, Any],
) -> ShopScheduleAssessment:
    """Compare user's estimated arrival time with shop's operating schedule."""
    eta_dt = now_dt + timedelta(minutes=eta_minutes)
    eta_time_str = eta_dt.strftime("%H:%M")

    if not bool(shop_row.get("timings_known", 1)):
        return ShopScheduleAssessment(
            status="timings_unknown",
            open_time_str=None,
            close_time_str=None,
            eta_time_str=eta_time_str,
            minutes_until_close=None,
            note="Shop opening and closing timings are not set yet.",
        )

    date_key = eta_dt.strftime("%Y-%m-%d")
    weekday_key = eta_dt.strftime("%A").lower()

    # 1. Special holiday / date override takes priority
    if date_key in special_hours:
        sp = special_hours[date_key]
        if sp.get("closed"):
            return ShopScheduleAssessment(
                status="shop_closed",
                open_time_str=sp.get("open"),
                close_time_str=sp.get("close"),
                eta_time_str=eta_time_str,
                minutes_until_close=None,
                note=sp.get("note") or f"Special holiday closure on {date_key}.",
            )
        open_str = sp.get("open") or "09:00"
        close_str = sp.get("close") or "21:00"
        note = sp.get("note") or ""
    else:
        if weekday_key in [d.lower() for d in closed_days]:
            return ShopScheduleAssessment(
                status="shop_closed",
                open_time_str=None,
                close_time_str=None,
                eta_time_str=eta_time_str,
                minutes_until_close=None,
                note=f"Shop is closed on {weekday_key.title()}s.",
            )

        day_cfg = weekly_hours.get(weekday_key)
        if not day_cfg:
            return ShopScheduleAssessment(
                status="timings_unknown",
                open_time_str=None,
                close_time_str=None,
                eta_time_str=eta_time_str,
                minutes_until_close=None,
                note=f"No schedule saved for {weekday_key.title()}.",
            )
        if day_cfg.get("closed"):
            return ShopScheduleAssessment(
                status="shop_closed",
                open_time_str=day_cfg.get("open"),
                close_time_str=day_cfg.get("close"),
                eta_time_str=eta_time_str,
                minutes_until_close=None,
                note=f"Shop is marked closed on {weekday_key.title()}.",
            )
        open_str = day_cfg["open"]
        close_str = day_cfg["close"]
        note = ""

    open_dt = eta_dt.replace(
        hour=_parse_hhmm(open_str).hour,
        minute=_parse_hhmm(open_str).minute,
        second=0,
        microsecond=0,
    )
    close_dt = eta_dt.replace(
        hour=_parse_hhmm(close_str).hour,
        minute=_parse_hhmm(close_str).minute,
        second=0,
        microsecond=0,
    )

    if eta_dt < open_dt:
        return ShopScheduleAssessment(
            status="shop_closed",
            open_time_str=open_str,
            close_time_str=close_str,
            eta_time_str=eta_time_str,
            minutes_until_close=None,
            note=f"Shop opens at {open_str}; your estimated arrival is {eta_time_str}.",
        )

    mins_left_at_eta = (close_dt - eta_dt).total_seconds() / 60.0
    if mins_left_at_eta <= 0:
        return ShopScheduleAssessment(
            status="shop_closed",
            open_time_str=open_str,
            close_time_str=close_str,
            eta_time_str=eta_time_str,
            minutes_until_close=mins_left_at_eta,
            note=note or f"Shop closes at {close_str}; your estimated arrival is {eta_time_str}.",
        )

    if mins_left_at_eta <= 20.0:
        return ShopScheduleAssessment(
            status="shop_closing_soon",
            open_time_str=open_str,
            close_time_str=close_str,
            eta_time_str=eta_time_str,
            minutes_until_close=mins_left_at_eta,
            note=note or f"Only {int(round(mins_left_at_eta))} minutes remaining before closing at {close_str}.",
        )

    return ShopScheduleAssessment(
        status="open",
        open_time_str=open_str,
        close_time_str=close_str,
        eta_time_str=eta_time_str,
        minutes_until_close=mins_left_at_eta,
        note=note,
    )
