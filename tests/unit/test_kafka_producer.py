from ingestion.producer import SentinelProducer


class FakeProducer:
    def __init__(self):
        self.records = []
        self.flush_calls = []

    def produce(self, topic, value, key=None, on_delivery=None):
        self.records.append((topic, value, key))
        class Message:
            pass
        on_delivery(None, Message())

    def poll(self, timeout):
        return 0

    def flush(self, timeout):
        self.flush_calls.append(timeout)
        return 0


def test_synchronous_delivery_callback():
    fake = FakeProducer()
    producer = SentinelProducer(producer=fake)
    producer.produce("system-metrics", {"event_id": "event-1", "cpu_percent": 10})
    assert len(fake.records) == 1
    topic, value, key = fake.records[0]
    assert topic == "system-metrics"
    assert key == b"event-1"
    assert b"event-1" in value


def test_flush_delegation():
    fake = FakeProducer()
    producer = SentinelProducer(producer=fake)
    producer.flush(3.0)
    assert fake.flush_calls == [3.0]
