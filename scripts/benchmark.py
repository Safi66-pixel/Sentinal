#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import psutil


def percentile(values, percent):
    values = sorted(values)
    if not values:
        return None
    index = max(0, min(len(values) - 1, round((percent / 100) * (len(values) - 1))))
    return values[index]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a small local collector/API benchmark")
    parser.add_argument("--events", type=int, default=10000)
    parser.add_argument("--output", default="reports/benchmark.json")
    args = parser.parse_args()
    if args.events < 1:
        raise SystemExit("--events must be positive")

    iterations = args.events
    latencies = []
    process = psutil.Process()
    cpu_before = process.cpu_times()
    started = time.perf_counter()
    for _ in range(iterations):
        sample_started = time.perf_counter()
        psutil.cpu_percent(interval=None)
        psutil.virtual_memory()
        psutil.net_io_counters()
        latencies.append((time.perf_counter() - sample_started) * 1000)
    elapsed = max(time.perf_counter() - started, 1e-9)
    cpu_after = process.cpu_times()

    report = {
        "hardware": {"platform": platform.platform(), "cpu_count": psutil.cpu_count(), "memory_total_bytes": psutil.virtual_memory().total},
        "workload": {"events": iterations, "duration_seconds": elapsed},
        "observed": {"events_per_second": iterations / elapsed, "median_ms": percentile(latencies, 50), "p95_ms": percentile(latencies, 95), "collector_cpu_seconds": (cpu_after.user - cpu_before.user) + (cpu_after.system - cpu_before.system)},
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
