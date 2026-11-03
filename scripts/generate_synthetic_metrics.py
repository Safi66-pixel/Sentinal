#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate labelled synthetic normal and anomalous telemetry")
    parser.add_argument("--rows", type=int, default=5000)
    parser.add_argument("--output", default="data/synthetic_metrics.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.rows < 2:
        raise SystemExit("--rows must be at least 2")

    random.seed(args.seed)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    start = datetime.now(timezone.utc) - timedelta(seconds=args.rows)
    with Path(args.output).open("w", encoding="utf-8") as stream:
        for index in range(args.rows):
            anomaly = random.random() < 0.03
            cpu = random.uniform(4, 28) + (55 if anomaly else 0)
            memory_percent = random.uniform(35, 55) + (25 if anomaly else 0)
            network = random.uniform(10_000, 80_000) * (8 if anomaly else 1)
            event = {
                "event_id": str(uuid.UUID(int=index + 1)),
                "event_type": "system-metrics",
                "schema_version": "1.0",
                "timestamp": (start + timedelta(seconds=index)).isoformat(),
                "host_id": "synthetic-host",
                "cpu_percent": cpu,
                "memory": {"percent": memory_percent},
                "swap": {"percent": random.uniform(0, 15)},
                "disk": {"percent": random.uniform(20, 45)},
                "network": {"sent_bytes_per_second": network, "recv_bytes_per_second": network * 1.2},
                "process_count": int(random.uniform(150, 220) + (100 if anomaly else 0)),
                "uptime_seconds": 10000 + index,
                "synthetic_label": 1 if anomaly else 0,
                "label_source": "generator injected controlled resource spike",
            }
            stream.write(json.dumps(event, separators=(",", ":")) + "\n")
    print(json.dumps({"output": args.output, "rows": args.rows, "seed": args.seed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
