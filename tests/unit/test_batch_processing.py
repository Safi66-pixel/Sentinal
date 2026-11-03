import json
import pandas as pd

from processing.batch import aggregate_system_metrics, read_json_lines
from storage.parquet_store import ParquetStore


def metric_event(event_id, timestamp, cpu=10, memory=20, disk=30):
    return {
        "event_id": event_id,
        "timestamp": timestamp,
        "host_id": "host-a",
        "cpu_percent": cpu,
        "memory": {"percent": memory},
        "disk": {"percent": disk},
        "network": {"sent_bytes_per_second": 100.0},
    }


def test_read_json_lines_deduplicates_and_counts_invalid(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_text(json.dumps(metric_event("a", "2026-01-01T00:00:00Z")) + "\nnot-json\n" + json.dumps(metric_event("a", "2026-01-01T00:00:01Z")) + "\n", encoding="utf-8")
    frame = read_json_lines(path)
    assert len(frame) == 1
    assert frame.iloc[0]["event_id"] == "a"


def test_aggregate_correctness():
    frame = pd.json_normalize([
        metric_event("a", "2026-01-01T00:00:10Z", cpu=10, memory=20, disk=30),
        metric_event("b", "2026-01-01T00:00:20Z", cpu=30, memory=40, disk=50),
    ])
    result = aggregate_system_metrics(frame, window_seconds=60)
    assert len(result) == 1
    assert result.iloc[0]["cpu_mean"] == 20
    assert result.iloc[0]["memory_percent_mean"] == 30
    assert result.iloc[0]["events"] == 2


def test_parquet_round_trip(tmp_path):
    store = ParquetStore(str(tmp_path / "parquet"))
    frame = pd.DataFrame({"event_id": ["a"], "cpu_percent": [12.0]})
    path = store.write_dataset("metrics", frame)
    assert path.is_dir()
    restored = store.read_dataset("metrics")
    assert restored.to_dict("records") == frame.to_dict("records")
