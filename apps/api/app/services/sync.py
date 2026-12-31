"""Offline sync conflict resolution: Last-Write-Wins (LWW) with per-field merge."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

MERGEABLE_PROFILE_FIELDS = {
    "display_name",
    "preferred_language",
    "current_mode",
    "goal",
    "trade",
    "city",
    "state",
    "pincode",
    "low_data_mode",
    "font_scale",
    "dyslexia_font",
    "high_contrast",
    "store_voice_opt_in",
    "weekly_goal_minutes",
    "quiet_hours_start",
    "quiet_hours_end",
}


def merge_profile_fields(
    current_values: dict[str, Any],
    current_version_map: dict[str, dict[str, Any]],
    incoming_updates: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]], list[str]]:
    """Merge incoming per-field `{value, ts}` entries using LWW per field.

    Returns (applied_field_values, updated_version_map, conflict_fields).
    """
    applied: dict[str, Any] = {}
    new_vmap = dict(current_version_map or {})
    conflicts: list[str] = []

    for field, meta in incoming_updates.items():
        if field not in MERGEABLE_PROFILE_FIELDS or not isinstance(meta, dict):
            continue
        incoming_ts = _parse_ts(meta.get("ts"))
        incoming_val = meta.get("value")
        existing = new_vmap.get(field)
        existing_ts = _parse_ts(existing.get("ts")) if isinstance(existing, dict) else 0.0

        if incoming_ts >= existing_ts:
            applied[field] = incoming_val
            new_vmap[field] = {
                "value": incoming_val,
                "ts": datetime.fromtimestamp(incoming_ts, tz=UTC).isoformat(),
            }
            current_values[field] = incoming_val
        else:
            conflicts.append(field)

    return applied, new_vmap, conflicts


def _parse_ts(raw: Any) -> float:
    if isinstance(raw, (int, float)):
        return float(raw) / 1000.0 if raw > 1e12 else float(raw)
    if isinstance(raw, str) and raw:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt.timestamp()
        except ValueError:
            return 0.0
    return 0.0
