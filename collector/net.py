from __future__ import annotations


class NetworkRateCalculator:
    def __init__(self) -> None:
        self._bytes_sent: int | None = None
        self._bytes_recv: int | None = None
        self._packets_sent: int | None = None
        self._packets_recv: int | None = None

    def update(
        self,
        *,
        bytes_sent: int,
        bytes_recv: int,
        elapsed_seconds: float | None = None,
    ) -> tuple[float, float]:
        if elapsed_seconds is not None and elapsed_seconds <= 0:
            raise ValueError("elapsed_seconds must be positive")

        if self._bytes_sent is None or elapsed_seconds is None:
            self._bytes_sent = bytes_sent
            self._bytes_recv = bytes_recv
            return 0.0, 0.0

        sent_rate = max(0, bytes_sent - self._bytes_sent) / elapsed_seconds
        recv_rate = max(0, bytes_recv - self._bytes_recv) / elapsed_seconds
        self._bytes_sent = bytes_sent
        self._bytes_recv = bytes_recv
        return sent_rate, recv_rate

    def update_packets(
        self,
        *,
        packets_sent: int,
        packets_recv: int,
        elapsed_seconds: float | None = None,
    ) -> tuple[float, float]:
        if elapsed_seconds is not None and elapsed_seconds <= 0:
            raise ValueError("elapsed_seconds must be positive")

        if self._packets_sent is None or elapsed_seconds is None:
            self._packets_sent = packets_sent
            self._packets_recv = packets_recv
            return 0.0, 0.0

        sent_rate = max(0, packets_sent - self._packets_sent) / elapsed_seconds
        recv_rate = max(0, packets_recv - self._packets_recv) / elapsed_seconds
        self._packets_sent = packets_sent
        self._packets_recv = packets_recv
        return sent_rate, recv_rate
