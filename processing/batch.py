from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Iterable

import pandas as pd


class BatchMetrics:
    def __init__(self) -> None:
        self.started_monotonic = time.monotonic()
        self.records_read = 0
        self.records_valid = 0
        self.records_invalid = 0
        self.records_duplicate = 0

    def as_dict(self, records_written: int) -> dict[str, float | int]:
        elapsed = max(time.monotonic() - self.started_monotonic, 1e-9)
        return {
            "records_read": self.records_read,
            "records_valid": self.records_valid,
            "records_invalid": self.records_invalid,
            "records_duplicate": self.records_duplicate,
            "records_written": records_written,
            "elapsed_seconds": elapsed,
            "throughput_records_per_second": self.records_valid / elapsed,
        }


def read_json_lines(path: str | Path, metrics: BatchMetrics | None = None) -> pd.DataFrame:
    metrics = metrics or BatchMetrics()
    records: list[dict] = []
    seen: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            metrics.records_read += 1
            try:
                record = json.loads(line)
                if not isinstance(record, dict) or not record.get("event_id"):
                    metrics.records_invalid += 1
                    continue
                event_id = str(record["event_id"])
                if event_id in seen:
                    metrics.records_duplicate += 1
                    continue
                seen.add(event_id)
                records.append(record)
                metrics.records_valid += 1
            except json.JSONDecodeError:
                metrics.records_invalid += 1
    return pd.json_normalize(records)


def aggregate_system_metrics(frame: pd.DataFrame, window_seconds: int = 60) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["window_start", "host_id", "cpu_mean", "memory_percent_mean", "disk_percent_mean", "events"])
    frame = frame.copy()
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    frame = frame.dropna(subset=["timestamp"])
    frame["window_start"] = frame["timestamp"].dt.floor(f"{int(window_seconds)}s")
    return (
        frame.groupby(["window_start", "host_id"], as_index=False)
        .agg(
            cpu_mean=("cpu_percent", "mean"),
            memory_percent_mean=("memory.percent", "mean"),
            disk_percent_mean=("disk.percent", "mean"),
            network_sent_mean=("network.sent_bytes_per_second", "mean") if "network.sent_bytes_per_second" in frame else ("cpu_percent", "mean"),
            events=("event_id", "count"),
        )
        .sort_values(["window_start", "host_id"])
        .reset_index(drop=True)
    )
