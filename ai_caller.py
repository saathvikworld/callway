"""AI Voice Reminder message generator.

Supports optional Google Gemini API personalization when GEMINI_API_KEY is configured,
with deterministic, natural, context-aware fallback templates so reminders never fail.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import httpx

logger = logging.getLogger(__name__)


def _format_items(items: List[str]) -> str:
    cleaned = [i.strip() for i in items if i and i.strip()]
    if not cleaned:
        return "your planned items"
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]} and {cleaned[1]}"
    return ", ".join(cleaned[:-1]) + f", and {cleaned[-1]}"


def build_deterministic_message(
    reminder_type: str,
    user_name: str,
    shop_name: str,
    items: List[str],
    task_title: str,
    assigned_by_name: Optional[str] = None,
    is_family_shared: bool = False,
    distance_m: Optional[float] = None,
    close_time_str: Optional[str] = None,
    eta_time_str: Optional[str] = None,
    schedule_note: str = "",
) -> tuple[str, str]:
    """Return (headline, spoken_message) tailored to the situation."""
    first_name = user_name.split()[0] if user_name else "there"
    items_text = _format_items(items)
    requester_prefix = (
        f"Your {assigned_by_name} asked you to buy {items_text}."
        if is_family_shared and assigned_by_name
        else f"You have {items_text} pending for '{task_title}'."
    )

    if reminder_type == "approaching_shop":
        dist_phrase = f"{int(round(distance_m))} metres ahead" if distance_m is not None else "just ahead"
        headline = f"Approaching {shop_name}"
        spoken = (
            f"Hello {first_name}! You are approaching {shop_name}. "
            f"{requester_prefix} The shop is {dist_phrase}. "
            f"Please remember to complete your stop before going home."
        )
        return headline, spoken

    if reminder_type == "route_changed":
        headline = f"Route Changed — May Miss {shop_name}"
        spoken = (
            f"Hello {first_name}! You have changed your usual route today. "
            f"{shop_name} is on your previous route. Because you are travelling on a different route, "
            f"you may miss the shop and won't be able to purchase the items you planned. "
            f"You still have {items_text} pending."
        )
        return headline, spoken

    if reminder_type == "shop_closed":
        headline = f"{shop_name} May Be Closed"
        if close_time_str and eta_time_str:
            spoken = (
                f"Hello {first_name}. {shop_name} closes at {close_time_str}. "
                f"Your estimated arrival is {eta_time_str}. "
                f"The shop may be closed when you reach it. Please consider completing '{task_title}' "
                f"earlier or choosing another shop for {items_text}."
            )
        else:
            spoken = (
                f"Hello {first_name}. {shop_name} is currently closed ({schedule_note}). "
                f"Please reschedule or choose another shop for {items_text}."
            )
        return headline, spoken

    if reminder_type == "shop_closing_soon":
        headline = f"{shop_name} Closing Soon ({close_time_str})"
        spoken = (
            f"Heads up {first_name}! {shop_name} closes soon at {close_time_str}, "
            f"and your estimated arrival is {eta_time_str}. "
            f"Please hurry if you still need to pick up {items_text}."
        )
        return headline, spoken

    if reminder_type == "timings_unknown":
        headline = f"Confirm Timings for {shop_name}"
        spoken = (
            f"Hello {first_name}. You are heading near {shop_name} for {items_text}, "
            f"but opening and closing hours for this shop are not saved yet. "
            f"Please confirm its timings so I can warn you before it closes."
        )
        return headline, spoken

    headline = f"Task Completed: {task_title}"
    spoken = f"Great job {first_name}! Your task '{task_title}' at {shop_name} has been marked as completed."
    return headline, spoken


def generate_ai_voice_message(
    gemini_api_key: str,
    gemini_model: str,
    reminder_type: str,
    user_name: str,
    shop_name: str,
    items: List[str],
    task_title: str,
    assigned_by_name: Optional[str] = None,
    is_family_shared: bool = False,
    distance_m: Optional[float] = None,
    close_time_str: Optional[str] = None,
    eta_time_str: Optional[str] = None,
    schedule_note: str = "",
) -> tuple[str, str]:
    """Generate personalized voice message; optionally refines via Gemini API if key is set."""
    headline, fallback_spoken = build_deterministic_message(
        reminder_type=reminder_type,
        user_name=user_name,
        shop_name=shop_name,
        items=items,
        task_title=task_title,
        assigned_by_name=assigned_by_name,
        is_family_shared=is_family_shared,
        distance_m=distance_m,
        close_time_str=close_time_str,
        eta_time_str=eta_time_str,
        schedule_note=schedule_note,
    )

    if not gemini_api_key:
        return headline, fallback_spoken

    prompt = (
        "You are Callway, a warm, concise AI voice assistant calling a commuter while travelling. "
        "Rewrite the alert below into a natural 2-to-3 sentence spoken call without changing any facts, "
        "shop names, times, or item names.\n"
        f"Situation: {reminder_type}\n"
        f"Draft message: {fallback_spoken}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent"
    try:
        resp = httpx.post(
            url,
            params={"key": gemini_api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=4.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
            if text:
                return headline, text
    except Exception as exc:
        logger.warning("Gemini API refinement unavailable, using fallback script: %s", exc)

    return headline, fallback_spoken


def generate_street_discovery_message(
    gemini_api_key: str,
    gemini_model: str,
    user_name: str,
    street_name: str,
    famous_for: str,
    shop_name: str,
    distance_to_shop_m: float,
    recommended_item_names: List[str],
    shop_status: str = "open",
    shop_names: Optional[List[str]] = None,
) -> str:
    """Generate personalized spoken discovery alert for a famous street & its shops."""
    first_name = user_name.split()[0] if user_name else "there"
    items_preview = _format_items(recommended_item_names[:4])
    all_shops = shop_names if shop_names else [shop_name]
    shops_phrase = _format_items(all_shops)
    dist_phrase = f"{int(round(distance_to_shop_m))} metres away"
    availability = (
        f"You can buy them from {shops_phrase} ({dist_phrase}). "
        if shop_status != "shop_closed"
        else f"Note that {shops_phrase} ({dist_phrase}) may currently be closed, so check shop hours before stopping. "
    )

    fallback = (
        f"Hello {first_name}! You are now in {street_name}. "
        f"This street is famous for {famous_for}. "
        f"Famous items here include {items_preview}. "
        f"{availability}"
        f"Open the notification to select the items and shop you want to buy from."
    )

    if not gemini_api_key:
        return fallback

    prompt = (
        "You are Callway. Rewrite this street discovery voice alert into a friendly 2-sentence spoken tip, "
        "preserving the exact street name, specialty, shop name, and distance.\n"
        f"Draft: {fallback}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent"
    try:
        resp = httpx.post(
            url,
            params={"key": gemini_api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=4.0,
        )
        if resp.status_code == 200:
            text = (
                resp.json()
                .get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
            if text:
                return text
    except Exception as exc:
        logger.warning("Gemini street discovery fallback used: %s", exc)

    return fallback
