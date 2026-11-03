#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import multiprocessing
import signal
import time


def worker(duration: float) -> None:
    end = time.monotonic() + duration
    while time.monotonic() < end:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded CPU-contention experiment")
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.seconds <= 0 or args.workers < 1 or args.workers > 2:
        raise SystemExit("workers must be 1-2 and seconds positive")
    processes = [multiprocessing.Process(target=worker, args=(args.seconds,), daemon=True) for _ in range(args.workers)]
    for process in processes:
        process.start()
    try:
        for process in processes:
            process.join()
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
                process.join(timeout=1)
    print(json.dumps({"experiment": "cpu_contention", "workers": args.workers, "seconds": args.seconds, "status": "completed"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
