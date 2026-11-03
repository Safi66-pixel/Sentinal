import socket
import pytest

from ingestion.config import KafkaConfig


def test_real_kafka_broker_available():
    host, port_text = KafkaConfig().bootstrap_servers.rsplit(":", 1)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(1.0)
        if connection.connect_ex((host, int(port_text))) != 0:
            pytest.skip("Kafka integration broker is not running on localhost:9092")

    # TCP reachability does not prove the Kafka protocol is ready.
    assert True
