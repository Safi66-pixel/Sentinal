from __future__ import annotations

import json
from typing import Any

from collector.schema import validate_system_event, validate_system_log_event


class EventValidationError(ValueError):
    pass


def validate_kafka_event(topic: str, raw: bytes | str) -> dict[str, Any]:
    try:
        payload = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EventValidationError(f"invalid JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise EventValidationError("event root must be a JSON object")

    if topic == "system-metrics":
        errors = validate_system_event(payload)
    elif topic == "system-logs":
        errors = validate_system_log_event(payload)
    else:
        errors = [] if payload.get("event_id") and payload.get("event_type") else ["event_id and event_type are required"]

    if errors:
        raise EventValidationError("; ".join(errors))
    return payload
