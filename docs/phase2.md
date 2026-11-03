# Phase 2 — Kafka Ingestion

## Objective

Move validated JSON Lines telemetry events through a one-broker Apache Kafka deployment, with retry, dead-letter handling, duplicate suppression, manual offset commits, lag visibility, and graceful shutdown.

## Topics

- `system-metrics`
- `system-logs`
- `process-events`
- `anomaly-alerts`
- `dead-letter-events`

## Resource Limits

The development broker is bound to localhost and has a 768 MiB memory limit and one CPU limit. Kafka and Spark are not started simultaneously during development.

## Start and Verify

```bash
cd /home/safiullah/Desktop/cpp/build/sentinel
source .venv/bin/activate
uv pip install --python .venv/bin/python 'confluent-kafka>=2.12,<3'
docker compose up -d kafka
python scripts/kafka_setup.py
python scripts/run_kafka_consumer.py --topics system-metrics system-logs --group-id sentinel-smoke
python scripts/run_kafka_producer.py --input data/system_metrics.jsonl --topic system-metrics
```

Stop the consumer with `Ctrl+C`.

## Tests

```bash
python -m pytest tests/unit/test_kafka_ingestion.py tests/unit/test_kafka_producer.py -q
```

Mocked producer/duplicate/retry tests do not require a running broker. Tests against the real broker are integration tests and must be recorded separately.

## Verification Status

Phase 2 unit tests passed on the host. A real Apache Kafka 4.0.0 KRaft broker was started with Docker, but the live integration attempt did not complete because the broker remained near its 768 MiB limit, reached CPU saturation, and Kafka heartbeat/API requests timed out. The listener was reachable, and the broker log confirmed startup, but topic creation timed out. No real-producer throughput or consumer-lag result is claimed. The container was therefore stopped to preserve host memory. Re-run real integration after closing memory-heavy applications or increasing safe available memory.

## Reliability Limitations

A one-broker, single-replica deployment has no broker or replica high availability. It may lose or become unavailable with broker storage or host failure. `acks=all`, idempotent producers, manual offset commits, and retained Kafka logs improve delivery reliability but do not replace replication. Consumer offsets and Kafka records can require application-level deduplication across restarts because the bounded duplicate cache is not persistent.
