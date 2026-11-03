from __future__ import annotations

import logging
import signal
import threading
from collections.abc import Callable, Iterable
from typing import Any

from confluent_kafka import Consumer, KafkaError, TopicPartition

from ingestion.config import KafkaConfig
from ingestion.duplicates import DuplicateTracker
from ingestion.producer import SentinelProducer
from ingestion.retry import retry_operation
from ingestion.topics import DEAD_LETTER_EVENTS
from ingestion.validation import EventValidationError, validate_kafka_event

LOGGER = logging.getLogger("sentinel.kafka.consumer")


class SentinelConsumer:
    def __init__(
        self,
        topics: Iterable[str],
        config: KafkaConfig | None = None,
        consumer: Consumer | None = None,
        producer: SentinelProducer | None = None,
        handler: Callable[[dict[str, Any], str], None] | None = None,
    ) -> None:
        self.config = config or KafkaConfig()
        self.topics = tuple(topics)
        self.consumer = consumer or Consumer({
            "bootstrap.servers": self.config.bootstrap_servers,
            "group.id": self.config.group_id,
            "client.id": self.config.client_id,
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
            "auto.offset.reset": "earliest",
            "socket.timeout.ms": 30000,
        })
        self.producer = producer or SentinelProducer(self.config)
        self.handler = handler or (lambda event, topic: None)
        self.duplicates = DuplicateTracker(self.config.duplicate_cache_size)
        self.running = False
        self.messages_processed = 0
        self.messages_duplicate = 0
        self.messages_dead_lettered = 0

    def request_stop(self, signum: int | None = None, frame: Any = None) -> None:
        LOGGER.info("consumer shutdown requested", extra={"signal": signum})
        self.running = False

    def close(self) -> None:
        """Close producer and consumer resources exactly once."""
        try:
            self.producer.flush()
        finally:
            self.consumer.close()

    def _dead_letter(self, topic: str, raw: bytes | None, reason: str) -> None:
        event = {
            "event_id": "dlq-" + str(__import__("uuid").uuid4()),
            "event_type": "dead-letter-event",
            "schema_version": "1.0",
            "topic": topic,
            "reason": reason[:2000],
            "raw_preview": (raw.decode("utf-8", errors="replace")[:2000] if raw else ""),
        }
        try:
            self.producer.produce(DEAD_LETTER_EVENTS, event)
        except Exception:
            LOGGER.exception("dead-letter delivery failed", extra={"source_topic": topic, "reason": reason[:200]})
            return
        self.messages_dead_lettered += 1

    def _commit_message(self, message: Any, asynchronous: bool = False) -> None:
        self.consumer.store_offsets(message=message)
        if not hasattr(self.consumer, "commit"):
            return
        self.consumer.commit(asynchronous=asynchronous)

    def process_message(self, message: Any) -> str:
        """Validate and process one Kafka message, then commit it.

        Returns "processed", "duplicate", or "dead-lettered".
        """
        if message.error():
            LOGGER.error("consumer error", extra={"error": str(message.error())})
            return "error"

        topic = message.topic() or "unknown"
        raw = message.value()
        try:
            event = validate_kafka_event(topic, raw or b"")
            event_id = str(event.get("event_id", ""))
            if event_id and self.duplicates.is_duplicate(event_id):
                self.messages_duplicate += 1
                self._commit_message(message, asynchronous=True)
                return "duplicate"

            retry_operation(
                lambda: self.handler(event, topic),
                attempts=self.config.retry_count + 1,
                backoff_seconds=self.config.retry_backoff_seconds,
            )
            self._commit_message(message, asynchronous=False)
            self.messages_processed += 1
            return "processed"
        except EventValidationError as exc:
            self._dead_letter(topic, raw, str(exc))
            self._commit_message(message, asynchronous=False)
            return "dead-lettered"
        except Exception as exc:
            LOGGER.exception("message processing failed after retries", extra={"topic": topic})
            self._dead_letter(topic, raw, f"handler failed after retries: {exc}")
            self._commit_message(message, asynchronous=False)
            return "dead-lettered"

    def run(self, poll_timeout_seconds: float = 1.0) -> None:
        self.running = True
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGINT, self.request_stop)
            signal.signal(signal.SIGTERM, self.request_stop)
        self.consumer.subscribe(list(self.topics))
        LOGGER.info("consumer started", extra={"topics": self.topics, "group_id": self.config.group_id})

        try:
            while self.running:
                message = self.consumer.poll(poll_timeout_seconds)
                if message is None:
                    continue
                if message.error():
                    error = message.error()
                    if error.code() != KafkaError._PARTITION_EOF:
                        LOGGER.error("consumer error", extra={"error": str(error)})
                    continue

                self.process_message(message)
        finally:
            self.close()
            LOGGER.info("consumer stopped", extra={
                "processed": self.messages_processed,
                "duplicates": self.messages_duplicate,
                "dead_lettered": self.messages_dead_lettered,
            })

    def lag(self) -> dict[int, int]:
        result: dict[int, int] = {}
        try:
            assignment = self.consumer.assignment() or []
        except Exception:
            LOGGER.exception("failed to read Kafka partition assignment")
            return result

        for partition in assignment:
            try:
                position = self.consumer.position([partition])
                if not position:
                    continue
                current = position[0].offset
                low, high = self.consumer.get_watermark_offsets(partition, timeout=5.0)
                if current >= 0:
                    result[partition.partition] = max(0, high - current)
                else:
                    result[partition.partition] = max(0, high - low)
            except Exception:
                LOGGER.exception("failed to calculate Kafka lag", extra={"partition": partition.partition})
        return result
