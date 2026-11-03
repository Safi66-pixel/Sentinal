#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from processing.spark_streaming import create_streaming_session, build_stream, start_windowed_query


def main() -> int:
    parser = argparse.ArgumentParser(description="Run SENTINEL Spark Structured Streaming")
    parser.add_argument("--bootstrap", default="localhost:9092")
    parser.add_argument("--topic", default="system-metrics")
    parser.add_argument("--output", default="data/parquet/streaming_metrics")
    parser.add_argument("--checkpoint", default="data/checkpoints/streaming_metrics")
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--trigger-seconds", type=int, default=5)
    args = parser.parse_args()

    spark = create_streaming_session()
    stream = build_stream(spark, args.bootstrap, args.topic)
    query = start_windowed_query(stream, args.output, args.checkpoint, args.window_seconds, args.trigger_seconds)
    try:
        query.awaitTermination()
    finally:
        query.stop()
        spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
