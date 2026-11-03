import pytest

from collector.config import CollectorConfig
from collector.net import NetworkRateCalculator


def test_network_rate_calculation():
    calculator = NetworkRateCalculator()
    calculator.update(bytes_sent=1000, bytes_recv=2000)
    sent, received = calculator.update(bytes_sent=1600, bytes_recv=2600, elapsed_seconds=2.0)
    assert sent == pytest.approx(300.0)
    assert received == pytest.approx(300.0)


def test_packet_rate_calculation():
    from collector.net import NetworkRateCalculator

    calculator = NetworkRateCalculator()
    assert calculator.update_packets(packets_sent=100, packets_recv=200, elapsed_seconds=None) == (0.0, 0.0)
    sent, recv = calculator.update_packets(packets_sent=130, packets_recv=260, elapsed_seconds=2.0)
    assert sent == 15.0
    assert recv == 30.0


def test_invalid_network_elapsed_time():
    calculator = NetworkRateCalculator()
    with pytest.raises(ValueError):
        calculator.update(bytes_sent=100, bytes_recv=100, elapsed_seconds=0)


def test_collector_config_validation():
    with pytest.raises(ValueError):
        CollectorConfig(interval_seconds=0)
    with pytest.raises(ValueError):
        CollectorConfig(process_limit=-1)
