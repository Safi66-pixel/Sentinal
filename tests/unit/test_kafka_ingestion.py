import pytest

from ingestion.config import KafkaConfig
from ingestion.duplicates import DuplicateTracker
from ingestion.retry import RetryableOperationError, retry_operation
from ingestion.validation import EventValidationError, validate_kafka_event
from collector.schema import SCHEMA_VERSION


def test_duplicate_tracker():
    duplicates = DuplicateTracker(capacity=2)
    assert duplicates.is_duplicate("a") is False
    assert duplicates.is_duplicate("a") is True
    assert duplicates.is_duplicate("b") is False
    assert len(duplicates) == 2


def test_duplicate_capacity_eviction():
    duplicates = DuplicateTracker(capacity=2)
    duplicates.is_duplicate("a")
    duplicates.is_duplicate("b")
    duplicates.is_duplicate("c")
    assert duplicates.is_duplicate("a") is False


def test_validate_metric_event():
    event = {
        "event_id": "metric-1", "event_type": "system-metrics", "schema_version": SCHEMA_VERSION,
        "timestamp": "2026-01-01T00:00:00+00:00", "host_id": "host",
        "cpu_percent": 1.0, "memory": {}, "swap": {}, "disk": {}, "network": {},
        "process_count": 100, "uptime_seconds": 10.0,
    }
    assert validate_kafka_event("system-metrics", event_bytes(event))["event_id"] == "metric-1"


def event_bytes(event):
    import json
    return json.dumps(event).encode("utf-8")


def test_invalid_json_dead_letters_by_validation_exception():
    with pytest.raises(EventValidationError):
        validate_kafka_event("system-metrics", b"not-json")


def test_retry_operation_recovers():
    attempts = {"count": 0}
    def operation():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("temporary")
        return "ok"
    assert retry_operation(operation, attempts=3, backoff_seconds=0) == "ok"


def test_retry_operation_exhaustion():
    def operation():
        raise RuntimeError("permanent")
    with pytest.raises(RetryableOperationError):
        retry_operation(operation, attempts=2, backoff_seconds=0)


def test_kafka_config_validation():
    with pytest.raises(ValueError):
        KafkaConfig(delivery_timeout_seconds=0)
    with pytest.raises(ValueError):
        KafkaConfig(retry_count=-1)
