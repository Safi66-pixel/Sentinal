from __future__ import annotations

from typing import Any

SCHEMA_VERSION = "1.0"

REQUIRED_LOG_FIELDS = {
    "event_id",
    "event_type",
    "schema_version",
    "timestamp",
    "host_id",
    "priority",
    "unit",
    "message",
}

REQUIRED_SYSTEM_FIELDS = {
    "event_id",
    "event_type",
    "schema_version",
    "timestamp",
    "host_id",
    "cpu_percent",
    "memory",
    "swap",
    "disk",
    "network",
    "process_count",
    "uptime_seconds",
}


def validate_system_event(event: dict[str, Any]) -> list[str]:
    """Return a list of validation errors; an empty list means valid."""
    errors = sorted(str(field) for field in REQUIRED_SYSTEM_FIELDS if field not in event)
    if event.get("event_type") != "system-metrics":
        errors.append("event_type must be 'system-metrics'")
    if event.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be '{SCHEMA_VERSION}'")
    for section in ("memory", "swap", "disk", "network"):
        if section in event and not isinstance(event[section], dict):
            errors.append(f"{section} must be an object")
    if "timestamp" in event and not isinstance(event["timestamp"], str):
        errors.append("timestamp must be an ISO-8601 string")
    return errors


def validate_system_log_event(event: dict[str, Any]) -> list[str]:
    """Validate a bounded system-log event."""
    errors = sorted(str(field) for field in REQUIRED_LOG_FIELDS if field not in event)
    if event.get("event_type") != "system-log":
        errors.append("event_type must be 'system-log'")
    if event.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be '{SCHEMA_VERSION}'")
    if "timestamp" in event and not isinstance(event["timestamp"], str):
        errors.append("timestamp must be an ISO-8601 string")
    if "message" in event and (not isinstance(event["message"], str) or len(event["message"]) > 2000):
        errors.append("message must be a string no longer than 2000 characters")
    return errors
