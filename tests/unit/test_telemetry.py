from collector.config import CollectorConfig
from collector.telemetry import LinuxTelemetryCollector
from collector.schema import validate_system_event


def test_collect_once_produces_valid_event(tmp_path):
    collector = LinuxTelemetryCollector(CollectorConfig(
        interval_seconds=0.1,
        output_path=str(tmp_path / "metrics.jsonl"),
        process_limit=5,
    ))
    psutil_state = collector.collect_once()
    assert validate_system_event(psutil_state) == []
    assert psutil_state["cpu_percent"] >= 0
    assert psutil_state["process_count"] > 0
    assert len(psutil_state["top_processes"]) <= 5


def test_request_stop(tmp_path):
    collector = LinuxTelemetryCollector(CollectorConfig(output_path=str(tmp_path / "metrics.jsonl")))
    collector.running = True
    collector.request_stop()
    assert collector.running is False
