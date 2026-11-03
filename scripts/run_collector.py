#!/usr/bin/env python3
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collector.config import CollectorConfig
from collector.telemetry import LinuxTelemetryCollector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect Linux system telemetry as JSON Lines")
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--output", default="data/system_metrics.jsonl")
    parser.add_argument("--log-output", default="data/system_logs.jsonl")
    parser.add_argument("--process-limit", type=int, default=10)
    parser.add_argument("--top-process-metric", choices=("cpu", "memory"), default="cpu")
    parser.add_argument("--log-file", default="logs/collector.log")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    Path(args.log_file).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='{"timestamp":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}',
        handlers=[logging.StreamHandler(), logging.FileHandler(args.log_file, encoding="utf-8")],
    )
    collector = LinuxTelemetryCollector(CollectorConfig(
        interval_seconds=args.interval,
        output_path=args.output,
        log_output_path=args.log_output,
        process_limit=args.process_limit,
        top_process_metric=args.top_process_metric,
    ))
    collector.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
