#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.config import KafkaConfig
from ingestion.consumer import SentinelConsumer


def main() -> int:
    parser = argparse.ArgumentParser(description="Consume and validate SENTINEL Kafka events")
    parser.add_argument("--topics", nargs="+", default=["system-metrics", "system-logs", "process-events"])
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--group-id", default="sentinel-dev")
    parser.add_argument("--output", default="data/kafka_events.jsonl")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    def handler(event: dict, topic: str) -> None:
        with output_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"topic": topic, "event": event}, separators=(",", ":")) + "\n")
            stream.flush()

    consumer = SentinelConsumer(
        args.topics,
        KafkaConfig(bootstrap_servers=args.bootstrap_servers, group_id=args.group_id),
        handler=handler,
    )
    consumer.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
