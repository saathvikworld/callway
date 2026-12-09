"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str
    base_dir: Path
    db_path: str
    auth_secret: str
    token_ttl_hours: int
    gemini_api_key: str
    gemini_model: str
    firebase_credentials_path: str
    google_maps_api_key: str
    default_reminder_distance_m: int = 300
    route_deviation_threshold_m: float = 250.0
    route_deviation_consecutive_pings: int = 2
    reminder_cooldown_seconds: int = 600


def get_settings() -> Settings:
    base_dir = Path(__file__).resolve().parents[2]
    default_db = str(Path(__file__).resolve().parents[1] / "ai_calling_agent.db")
    return Settings(
        app_name=os.getenv("APP_NAME", "Callway"),
        base_dir=base_dir,
        db_path=os.getenv("DB_PATH", default_db),
        auth_secret=os.getenv("AUTH_SECRET", "dev-ai-calling-agent-secret-key-change-me"),
        token_ttl_hours=int(os.getenv("TOKEN_TTL_HOURS", "168")),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        firebase_credentials_path=os.getenv("FIREBASE_CREDENTIALS_PATH", ""),
        google_maps_api_key=os.getenv("GOOGLE_MAPS_API_KEY", ""),
    )
