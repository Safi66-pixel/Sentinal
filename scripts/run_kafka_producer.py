#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.config import KafkaConfig
from ingestion.producer import SentinelProducer
from ingestion.validation import EventValidationError, validate_kafka_event

running = True


def stop(signum: int | None = None, frame: object = None) -> None:
    global running
    running = False


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish a JSON Lines file to Kafka")
    parser.add_argument("--input", required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--follow", action="store_true")
    parser.add_argument("--interval", type=float, default=0.25)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    config = KafkaConfig(bootstrap_servers=args.bootstrap_servers)
    producer = SentinelProducer(config)
    input_path = Path(args.input)

    while running:
        if not input_path.exists():
            if args.follow:
                time.sleep(args.interval)
                continue
            logging.error("input file does not exist: %s", input_path)
            return 1

        with input_path.open("r", encoding="utf-8") as stream:
            stream.seek(0, 2) if args.follow else stream.seek(0)
            while running:
                line = stream.readline()
                if line:
                    try:
                        event = validate_kafka_event(args.topic, line)
                        producer.produce(args.topic, event)
                    except (EventValidationError, RuntimeError) as exc:
                        logging.error("failed to publish record: %s", exc)
                        producer.produce("dead-letter-events", {
                            "event_id": "producer-dlq-" + str(__import__("uuid").uuid4()),
                            "event_type": "dead-letter-event",
                            "schema_version": "1.0",
                            "topic": args.topic,
                            "reason": str(exc)[:2000],
                            "raw_preview": line[:2000],
                        })
                    continue
                if not args.follow:
                    break
                time.sleep(args.interval)
        if not args.follow:
            break

    producer.flush()
    logging.info("producer stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
