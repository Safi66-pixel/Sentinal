#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from processing.batch import aggregate_system_metrics, read_json_lines, BatchMetrics
from storage.parquet_store import ParquetStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Process local JSON Lines telemetry into Parquet")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="data/parquet/system_metrics")
    parser.add_argument("--window-seconds", type=int, default=60)
    args = parser.parse_args()

    if args.window_seconds < 1:
        raise SystemExit("--window-seconds must be positive")

    metrics = BatchMetrics()
    frame = read_json_lines(args.input, metrics)
    aggregated = aggregate_system_metrics(frame, args.window_seconds)
    store = ParquetStore(str(Path(args.output).parent))
    destination = store.write_dataset(Path(args.output).name, aggregated)
    report = metrics.as_dict(len(aggregated))
    print(json.dumps({"output": str(destination), **report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
