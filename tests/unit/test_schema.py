from collector.schema import SCHEMA_VERSION, validate_system_event, validate_system_log_event


def sample_event():
    return {
        "event_id": "00000000-0000-0000-0000-000000000001",
        "event_type": "system-metrics",
        "schema_version": SCHEMA_VERSION,
        "timestamp": "2026-01-01T00:00:00+00:00",
        "host_id": "test-host",
        "cpu_percent": 12.5,
        "memory": {},
        "swap": {},
        "disk": {},
        "network": {},
        "process_count": 100,
        "uptime_seconds": 123.0,
    }


def test_valid_event():
    assert validate_system_event(sample_event()) == []


def test_missing_and_invalid_fields():
    event = sample_event()
    del event["host_id"]
    event["event_type"] = "invalid"
    errors = validate_system_event(event)
    assert any("host_id" in error for error in errors)
    assert "event_type must be 'system-metrics'" in errors


def test_valid_system_log_event():
    event = {
        "event_id": "00000000-0000-0000-0000-000000000002",
        "event_type": "system-log",
        "schema_version": SCHEMA_VERSION,
        "timestamp": "2026-01-01T00:00:00+00:00",
        "host_id": "test-host",
        "priority": "6",
        "unit": "test.service",
        "message": "bounded test message",
    }
    assert validate_system_log_event(event) == []
