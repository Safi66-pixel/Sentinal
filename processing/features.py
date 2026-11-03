from __future__ import annotations

import pandas as pd

FEATURE_COLUMNS = (
    "cpu_percent",
    "memory.percent",
    "swap.percent",
    "disk.percent",
    "network.sent_bytes_per_second",
    "network.recv_bytes_per_second",
    "process_count",
)


def normalize_metric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    frame = frame.sort_values(["host_id", "timestamp"])
    frame = frame.dropna(subset=["timestamp", *FEATURE_COLUMNS], how="any")

    for column in FEATURE_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=list(FEATURE_COLUMNS))
    frame = frame.drop_duplicates(["event_id"])
    return frame


def add_feature_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame = normalize_metric_frame(frame)
    if frame.empty:
        return frame
    frame["cpu_rolling_mean_5"] = frame.groupby("host_id")["cpu_percent"].transform(lambda s: s.rolling(5, min_periods=1).mean())
    frame["memory_rolling_mean_5"] = frame.groupby("host_id")["memory.percent"].transform(lambda s: s.rolling(5, min_periods=1).mean())
    frame["network_total_bytes_per_second"] = frame["network.sent_bytes_per_second"] + frame["network.recv_bytes_per_second"]
    frame["process_count_change"] = frame.groupby("host_id")["process_count"].diff().fillna(0.0)
    return frame
