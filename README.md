# Callway — *"Never Miss a Task. Never Miss a Stop."*

An AI-powered, live-GPS personal and family task reminder application built to prevent the frustration of remembering an errand **after** passing the shop.

> **Core Principle:** *REMIND ME BEFORE I MISS IT.*

---

## Project Structure

```text
ai-calling-agent/
├── backend/                  # Python FastAPI REST API + SQLite + GPS/Route/Timings Engine
│   ├── app/
│   │   ├── main.py           # FastAPI app + serves Mobile PWA at /
│   │   ├── config.py         # Environment settings & thresholds
│   │   ├── database.py       # SQLite schema & demo data seeding
│   │   ├── auth.py           # PBKDF2 password hashing & HMAC bearer tokens
│   │   ├── schemas.py        # Pydantic v2 models
│   │   ├── services/
│   │   │   ├── geo.py            # Haversine, point-to-polyline distance, ETA
│   │   │   ├── shop_hours.py     # Per-day schedules, closed days, holiday overrides
│   │   │   ├── route_detector.py # Meaningful route-change detection & jitter filter
│   │   │   ├── ai_caller.py      # Situational AI voice scripts (Gemini + fallback)
│   │   │   ├── journey_engine.py # Unified telemetry evaluator & deduplication
│   │   │   └── firebase_sync.py  # Optional Cloud Firestore mirror
│   │   └── routers/          # auth, family, shops, tasks, routes, journey
│   ├── tests/
│   │   └── test_ai_calling_agent.py
│   └── requirements.txt
├── web_app/                  # Immediately runnable Dark Navy/Cyan Mobile PWA (all 14 screens)
│   ├── index.html
│   ├── manifest.json
│   ├── styles.css
│   └── app.js
├── mobile_flutter/           # Complete Flutter Android application (all 14 screens)
│   ├── pubspec.yaml
│   ├── android/app/src/main/AndroidManifest.xml
│   └── lib/
└── docs/
    └── ARCHITECTURE.md
```

---

## Key Features Implemented

1. **Personal & Family Task Sharing**
   - Create personal tasks or join/create a family group via invite code (`HOME2026` pre-seeded).
   - Mom/Dad can assign tasks with itemized shopping lists and configurable alert distances (default `300m`) to family members.
   - Respects per-user privacy flags (`share_task_status_with_family`).
2. **Shop Location Management & Timings (with ETA Check)**
   - Interactive map selection to create/edit shops with exact GPS coordinates.
   - Per-day opening/closing hours, closed weekdays, and special holiday dates.
   - Compares live **ETA** against shop closing time: if the shop will be closed at arrival, triggers a `shop_closed` warning instead of a misleading "shop is ahead" alert.
   - If `timings_known` is false, asks the user to confirm timings instead of guessing.
3. **300-Metre Live GPS Geofence & Duplicate Suppression**
   - Triggers personalized spoken reminders when approaching a pending stop within its configured radius.
   - Suppresses duplicate calls via `reminder_history` cooldown windows.
4. **Route-Change Detection (Separate from 300m Alert)**
   - Compares live GPS against the user's saved usual/planned commute polyline.
   - Filters out minor GPS jitter/single-ping blips (requires >= 250m lateral deviation across >= 2 consecutive pings).
   - Verifies whether a pending shop on the usual route will be missed and triggers a dedicated `route_changed` AI voice alert naming the shop and pending items.
5. **AI Calling-Style Voice Interface & Telephony Roadmap**
   - Initial phase delivers an interactive incoming-call style screen with ringtone chime and Text-to-Speech (`flutter_tts` on Android, Web Speech API in PWA).
   - Real carrier phone calls are **not** claimed to work automatically on every Android device (Android restricts silent background PSTN calling without telecom/VoIP permissions); Phase 6 production telephony integrates server-side Twilio/VoIP calls with explicit user opt-in.

---

## Quick Start (Backend + Live Mobile PWA)

```powershell
cd C:\Users\Dell\.gemini\antigravity\scratch\ai-calling-agent\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

Then open **http://127.0.0.1:8000/** in Chrome/Edge (or mobile browser).

### Demo Accounts Pre-Seeded
- **Student:** `student@aicalling.app` / `student123`
- **Mom:** `mom@aicalling.app` / `mom12345`
- **Family Invite Code:** `HOME2026`

---

## Running the Flutter Android App (Requires Flutter SDK & Android Studio)

1. Install Flutter SDK and Android SDK, then run `flutter pub get` inside `mobile_flutter/`.
2. Add your Google Maps API key to `mobile_flutter/android/local.properties` (`MAPS_API_KEY=...`) or `AndroidManifest.xml`.
3. Optionally configure `google-services.json` for Firebase Auth / Firestore / FCM.
4. Run on an Android device/emulator:
   ```bash
   flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
   ```
   *(Use your machine's LAN IP instead of `10.0.2.2` when testing on a physical Android phone.)*

---

## Running Automated Tests

```powershell
cd C:\Users\Dell\.gemini\antigravity\scratch\ai-calling-agent\backend
.\.venv\Scripts\pytest.exe -v --rootdir="." -o "cache_dir=.pytest_cache" tests\test_ai_calling_agent.py
```
