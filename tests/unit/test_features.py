import pandas as pd

from processing.features import add_feature_columns, FEATURE_COLUMNS


def metric_row(event_id, timestamp, cpu=10, memory=20, swap=5, disk=30, sent=100, recv=200, processes=100):
    return {
        "event_id": event_id, "timestamp": timestamp, "host_id": "host-a",
        "cpu_percent": cpu, "memory.percent": memory, "swap.percent": swap, "disk.percent": disk,
        "network.sent_bytes_per_second": sent, "network.recv_bytes_per_second": recv,
        "process_count": processes,
    }


def test_chronological_feature_pipeline():
    frame = pd.DataFrame([
        metric_row("b", "2026-01-01T00:00:02Z", cpu=30),
        metric_row("a", "2026-01-01T00:00:01Z", cpu=10),
        metric_row("a", "2026-01-01T00:00:01Z", cpu=10),
    ])
    result = add_feature_columns(frame)
    assert len(result) == 2
    assert result.iloc[0]["event_id"] == "a"
    assert result.iloc[0]["cpu_rolling_mean_5"] == 10
    assert result.iloc[1]["network_total_bytes_per_second"] == 300


def test_missing_feature_removed():
    frame = pd.DataFrame([dict(metric_row("a", "2026-01-01T00:00:01Z"), **{"memory.percent": None})])
    result = add_feature_columns(frame)
    assert result.empty
