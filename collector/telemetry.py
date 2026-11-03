from __future__ import annotations

import os
import platform
import signal
import time
import uuid
import json
import logging
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil

from collector.config import CollectorConfig
from collector.net import NetworkRateCalculator
from collector.schema import SCHEMA_VERSION

LOGGER = logging.getLogger("sentinel.collector")


class LinuxTelemetryCollector:
    def __init__(self, config: CollectorConfig) -> None:
        self.config = config
        self.running = False
        self.network = NetworkRateCalculator()
        self._process_objects: dict[int, tuple[psutil.Process, float]] = {}
        self.output_path = Path(config.output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def request_stop(self, signum: int | None = None, frame: Any = None) -> None:
        LOGGER.info("shutdown requested", extra={"signal": signum})
        self.running = False

    def _processes(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        active_pids: set[int] = set()

        for process in psutil.process_iter(["pid", "name", "username", "memory_info"]):
            try:
                pid = int(process.info["pid"])
                active_pids.add(pid)
                cached_process_record = self._process_objects.get(pid)
                if cached_process_record is None:
                    cached_process = psutil.Process(pid)
                    cached_create_time = cached_process.create_time()
                    self._process_objects[pid] = (cached_process, cached_create_time)
                else:
                    cached_process, cached_create_time = cached_process_record
                    if cached_process.create_time() != cached_create_time:
                        cached_process = psutil.Process(pid)
                        cached_create_time = cached_process.create_time()
                        self._process_objects[pid] = (cached_process, cached_create_time)

                info = process.info
                memory = info.get("memory_info")
                records.append({
                    "pid": pid,
                    "name": info.get("name"),
                    "username": info.get("username"),
                    "cpu_percent": float(cached_process.cpu_percent(interval=None)),
                    "rss_bytes": int(getattr(memory, "rss", 0) or 0),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        for pid in set(self._process_objects) - active_pids:
            self._process_objects.pop(pid, None)

        key = lambda item: item["cpu_percent"] if self.config.top_process_metric == "cpu" else item["rss_bytes"]
        return sorted(records, key=key, reverse=True)[: self.config.process_limit]

    def collect_once(self) -> dict[str, Any]:
        started_wall = time.monotonic()
        process_before = psutil.Process(os.getpid())
        cpu_before = process_before.cpu_times()

        virtual_memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk = psutil.disk_usage("/")
        network = psutil.net_io_counters()
        uptime_seconds = max(0.0, time.time() - psutil.boot_time())

        cpu_before_snapshot = getattr(self, "_last_collect_wall", None)
        elapsed = None if cpu_before_snapshot is None else max(time.monotonic() - cpu_before_snapshot, 1e-9)
        sent_rate, recv_rate = self.network.update(
            bytes_sent=int(network.bytes_sent),
            bytes_recv=int(network.bytes_recv),
            elapsed_seconds=elapsed,
        )
        packets_sent_rate, packets_recv_rate = self.network.update_packets(
            packets_sent=int(network.packets_sent),
            packets_recv=int(network.packets_recv),
            elapsed_seconds=elapsed,
        )
        self._last_collect_wall = time.monotonic()

        event = {
            "event_id": str(uuid.uuid4()),
            "event_type": "system-metrics",
            "schema_version": SCHEMA_VERSION,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "host_id": self.config.host_id,
            "hostname": platform.node(),
            "cpu_percent": float(psutil.cpu_percent(interval=None)),
            "memory": {
                "total_bytes": int(virtual_memory.total),
                "available_bytes": int(virtual_memory.available),
                "used_bytes": int(virtual_memory.used),
                "percent": float(virtual_memory.percent),
            },
            "swap": {
                "total_bytes": int(swap.total),
                "used_bytes": int(swap.used),
                "free_bytes": int(swap.free),
                "percent": float(swap.percent),
            },
            "disk": {
                "total_bytes": int(disk.total),
                "used_bytes": int(disk.used),
                "free_bytes": int(disk.free),
                "percent": float(disk.percent),
            },
            "network": {
                "bytes_sent_total": int(network.bytes_sent),
                "bytes_recv_total": int(network.bytes_recv),
                "packets_sent_total": int(network.packets_sent),
                "packets_recv_total": int(network.packets_recv),
                "packets_sent_per_second": packets_sent_rate,
                "packets_recv_per_second": packets_recv_rate,
                "packet_errors_in": int(getattr(network, "errin", 0) or 0),
                "packet_errors_out": int(getattr(network, "errout", 0) or 0),
                "packet_drops_in": int(getattr(network, "dropin", 0) or 0),
                "packet_drops_out": int(getattr(network, "dropout", 0) or 0),
                "sent_bytes_per_second": sent_rate,
                "recv_bytes_per_second": recv_rate,
            },
            "process_count": len(psutil.pids()),
            "uptime_seconds": uptime_seconds,
            "top_processes": self._processes(),
        }

        cpu_after = process_before.cpu_times()
        wall_elapsed = time.monotonic() - started_wall
        collector_cpu_seconds = max(0.0, (cpu_after.user - cpu_before.user) + (cpu_after.system - cpu_before.system))
        event["collector_overhead"] = {
            "wall_seconds": wall_elapsed,
            "cpu_seconds": collector_cpu_seconds,
            "rss_bytes": int(process_before.memory_info().rss),
        }
        return event

    def collect_logs(self, max_lines: int = 20) -> list[dict[str, Any]]:
        """Collect limited recent system logs without exposing unrelated personal content."""
        try:
            result = subprocess.run(
                ["journalctl", "--no-pager", "-q", "-n", str(max_lines), "-o", "json"],
                check=False,
                capture_output=True,
                text=True,
                timeout=3,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return []

        events: list[dict[str, Any]] = []
        for line in result.stdout.splitlines():
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            events.append({
                "event_id": str(uuid.uuid4()),
                "event_type": "system-log",
                "schema_version": SCHEMA_VERSION,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "host_id": self.config.host_id,
                "priority": str(record.get("PRIORITY", "6")),
                "unit": record.get("UNIT") or record.get("SYSLOG_IDENTIFIER"),
                "message": str(record.get("MESSAGE", ""))[:2000],
            })
        return events

    def run(self) -> None:
        self.running = True
        signal.signal(signal.SIGINT, self.request_stop)
        signal.signal(signal.SIGTERM, self.request_stop)
        psutil.cpu_percent(interval=None)
        self._processes()
        LOGGER.info("collector started", extra={"interval_seconds": self.config.interval_seconds, "output": str(self.output_path)})

        log_output_path = Path(self.config.log_output_path)
        log_output_path.parent.mkdir(parents=True, exist_ok=True)
        log_events = self.collect_logs()
        if log_events:
            with log_output_path.open("a", encoding="utf-8") as output:
                for log_event in log_events:
                    output.write(json.dumps(log_event, separators=(",", ":")) + "\n")
                output.flush()
            LOGGER.info("system logs collected", extra={"event_count": len(log_events), "output": str(log_output_path)})

        try:
            while self.running:
                event = self.collect_once()
                with self.output_path.open("a", encoding="utf-8") as output:
                    output.write(json.dumps(event, separators=(",", ":")) + "\n")
                    output.flush()
                time.sleep(self.config.interval_seconds)
        finally:
            LOGGER.info("collector stopped")
