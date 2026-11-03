from __future__ import annotations

import json
import time
import logging
from typing import Any

from confluent_kafka import Producer

from ingestion.config import KafkaConfig

LOGGER = logging.getLogger("sentinel.kafka.producer")


class DeliveryTimeoutError(RuntimeError):
    pass


class SentinelProducer:
    def __init__(self, config: KafkaConfig | None = None, producer: Producer | None = None) -> None:
        self.config = config or KafkaConfig()
        self.producer = producer or Producer({
            "bootstrap.servers": self.config.bootstrap_servers,
            "client.id": self.config.client_id,
            "enable.idempotence": True,
            "acks": "all",
            "socket.timeout.ms": 30000,
            "delivery.timeout.ms": max(30000, int(self.config.delivery_timeout_seconds * 1000)),
        })

    def produce(self, topic: str, event: dict[str, Any], key: str | None = None) -> None:
        payload = json.dumps(event, separators=(",", ":")).encode("utf-8")
        event_key = key or str(event.get("event_id", ""))
        last_error: Exception | None = None

        for attempt in range(self.config.retry_count + 1):
            delivered: dict[str, Any] = {}

            def callback(error: Any, message: Any) -> None:
                delivered["error"] = error
                delivered["message"] = message

            try:
                self.producer.produce(topic, value=payload, key=event_key.encode("utf-8"), on_delivery=callback)
                deadline = time.monotonic() + self.config.delivery_timeout_seconds
                while "error" not in delivered:
                    self.producer.poll(0.05)
                    if time.monotonic() >= deadline:
                        raise DeliveryTimeoutError(f"delivery timed out after {self.config.delivery_timeout_seconds}s")
                if delivered["error"] is None:
                    LOGGER.info("event delivered", extra={"topic": topic, "event_id": event.get("event_id")})
                    return
                last_error = delivered["error"]
            except (BufferError, DeliveryTimeoutError) as exc:
                last_error = exc

            if attempt < self.config.retry_count:
                time.sleep(self.config.retry_backoff_seconds)

        raise RuntimeError(f"failed to deliver event to {topic}: {last_error}")

    def flush(self, timeout_seconds: float | None = None) -> None:
        timeout = timeout_seconds or self.config.delivery_timeout_seconds
        self.producer.flush(timeout)
