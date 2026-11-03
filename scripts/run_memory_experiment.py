#!/usr/bin/env python3
from __future__ import annotations

import argparse
import gc
import json
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded memory-pressure experiment")
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--mb", type=int, default=64)
    args = parser.parse_args()
    if args.seconds <= 0 or not 1 <= args.mb <= 256:
        raise SystemExit("seconds positive and memory between 1-256 MiB")
    allocation = bytearray(args.mb * 1024 * 1024)
    end = time.monotonic() + args.seconds
    while time.monotonic() < end:
        time.sleep(0.05)
    allocation.clear()
    gc.collect()
    print(json.dumps({"experiment": "memory_pressure", "mb": args.mb, "seconds": args.seconds, "status": "completed"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
