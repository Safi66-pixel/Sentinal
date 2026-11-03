#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models.train_autoencoder import train_autoencoder


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the small SENTINEL feed-forward autoencoder")
    parser.add_argument("--input", required=True, help="directory containing normalized Parquet files")
    parser.add_argument("--output", default="models/artifacts")
    args = parser.parse_args()
    result = train_autoencoder(args.input, args.output)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
