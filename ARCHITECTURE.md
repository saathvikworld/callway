# System Architecture & Technical Design

## 1. Database Schema (`backend/app/database.py`)

- **`users`**: `id`, `name`, `email`, `password_hash`, `family_group_id`, `family_role`, `permission_settings_json`, `created_at`
- **`family_groups`**: `id`, `name`, `invite_code`, `created_by`, `created_at`
- **`shops`**: `id`, `name`, `category`, `address`, `latitude`, `longitude`, `timings_known`, `weekly_hours_json`, `closed_days_json`, `special_hours_json`, `created_by`, `created_at`
- **`tasks`**: `id`, `title`, `items_json`, `notes`, `created_by`, `assigned_to`, `family_group_id`, `shop_id`, `status`, `reminder_distance_m`, `is_family_shared`, `created_at`, `completed_at`
- **`routes`**: `id`, `user_id`, `name`, `start_name`, `start_lat`, `start_lng`, `end_name`, `end_lat`, `end_lng`, `waypoints_json`, `status`, `created_at`
- **`reminder_history`**: `id`, `user_id`, `task_id`, `shop_id`, `reminder_type`, `message`, `trigger_lat`, `trigger_lng`, `trigger_time`, `acknowledgement_status`, `acknowledged_at`, `dedupe_key`
- **`journey_states`**: `(user_id, route_id)`, `off_route_streak`, `last_lat`, `last_lng`, `last_speed_mps`, `updated_at`

## 2. Live Journey Evaluation Pipeline (`backend/app/services/journey_engine.py`)

For each GPS ping `(lat, lng, speed_mps, timestamp)`:
1. **Privacy Gate**: If `foreground_location` is disabled in user's `permission_settings`, immediately exit without evaluating or persisting location.
2. **Route Deviation Check**: Project `(lat, lng)` onto every segment of the active `routes.waypoints_json` polyline in local tangent-plane metres. Increment `off_route_streak` if lateral distance >= `250m`, else reset to `0`.
3. **Shop-Affected Route Change**: If `off_route_streak >= 2` and a pending task's shop sits on the usual route corridor (`<= 300m` from polyline) while the user is now `> 320m` away on a different path, trigger `route_changed`.
4. **Shop Timings & ETA Check**: Calculate `eta_minutes = distance_m / max(speed_mps, 6.1) / 60`. Compare `now + eta` against special holiday overrides, `closed_days`, and `weekly_hours[weekday]`.
   - If `timings_known == False`, trigger `timings_unknown` (never fabricate hours).
   - If closed at ETA, trigger `shop_closed` and suppress ordinary "shop is ahead" calls.
   - If closing within 20 minutes at ETA, trigger `shop_closing_soon`.
5. **300m Approach Geofence**: If within `task.reminder_distance_m` and open, trigger `approaching_shop`.
6. **Deduplication**: Check `reminder_history` by `(user_id, dedupe_key)` within `reminder_cooldown_seconds` (600s) so the user is never spammed with repeated calls.
