from __future__ import annotations

from ingestion.consumer import SentinelConsumer


class FakeMessage:
    def __init__(self, value=None, topic="system-metrics", error=None):
        self._value = value
        self._topic = topic
        self._error = error

    def value(self):
        return self._value

    def topic(self):
        return self._topic

    def error(self):
        return self._error


class FakeConsumer:
    def __init__(self):
        self.stored = []
        self.commits = []
        self.closed = False

    def store_offsets(self, message=None):
        self.stored.append(message)

    def commit(self, asynchronous=False):
        self.commits.append(asynchronous)

    def close(self):
        self.closed = True


class FakeProducer:
    def __init__(self):
        self.events = []
        self.flushed = False

    def produce(self, topic, event, key=None):
        self.events.append((topic, event))

    def flush(self, timeout_seconds=None):
        self.flushed = True


def metric_event(event_id="metric-1"):
    return (
        '{"event_id":"' + event_id + '","event_type":"system-metrics","schema_version":"1.0",'
        '"timestamp":"2026-01-01T00:00:00+00:00","host_id":"host",'
        '"cpu_percent":1.0,"memory":{},"swap":{},"disk":{},"network":{},'
        '"process_count":100,"uptime_seconds":10.0}'
    ).encode()


def make_consumer(handler=None):
    fake_consumer = FakeConsumer()
    fake_producer = FakeProducer()
    consumer = SentinelConsumer(
        ["system-metrics"],
        consumer=fake_consumer,
        producer=fake_producer,
        handler=handler or (lambda event, topic: None),
    )
    return consumer, fake_consumer, fake_producer


def test_process_message_processed_and_committed():
    consumer, fake_consumer, _ = make_consumer()
    status = consumer.process_message(FakeMessage(metric_event()))
    assert status == "processed"
    assert consumer.messages_processed == 1
    assert len(fake_consumer.stored) == 1
    assert fake_consumer.commits == [False]


def test_process_message_duplicate_is_committed():
    consumer, fake_consumer, _ = make_consumer()
    message = FakeMessage(metric_event())
    assert consumer.process_message(message) == "processed"
    assert consumer.process_message(message) == "duplicate"
    assert consumer.messages_duplicate == 1
    assert fake_consumer.commits[-1] is True


def test_invalid_message_is_dead_lettered_and_committed():
    consumer, fake_consumer, fake_producer = make_consumer()
    status = consumer.process_message(FakeMessage(b"not-json"))
    assert status == "dead-lettered"
    assert consumer.messages_dead_lettered == 1
    assert len(fake_producer.events) == 1
    assert fake_consumer.commits == [False]


def test_handler_failure_is_dead_lettered_after_retry():
    def fail(event, topic):
        raise RuntimeError("handler failed")

    consumer, _, fake_producer = make_consumer(fail)
    status = consumer.process_message(FakeMessage(metric_event()))
    assert status == "dead-lettered"
    assert len(fake_producer.events) == 1


def test_close_releases_both_resources():
    consumer, fake_consumer, fake_producer = make_consumer()
    consumer.close()
    assert fake_producer.flushed is True
    assert fake_consumer.closed is True
