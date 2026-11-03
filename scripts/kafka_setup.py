#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from confluent_kafka.admin import AdminClient, NewTopic

from ingestion.topics import ALL_TOPICS


def main() -> int:
    parser = argparse.ArgumentParser(description="Create SENTINEL Kafka topics")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    args = parser.parse_args()

    admin = AdminClient({
        "bootstrap.servers": args.bootstrap_servers,
        "client.id": "sentinel-topic-admin",
        "socket.timeout.ms": 30000,
        "api.version.request.timeout.ms": 30000,
    })
    topics = [NewTopic(topic, num_partitions=1, replication_factor=1) for topic in ALL_TOPICS]
    futures = admin.create_topics(topics)

    failed = False
    for topic, future in futures.items():
        try:
            future.result()
            print(f"created topic: {topic}")
        except Exception as exc:
            if "already exists" in str(exc).lower():
                print(f"topic already exists: {topic}")
            else:
                failed = True
                print(f"failed topic {topic}: {exc}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
