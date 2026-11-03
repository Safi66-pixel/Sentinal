#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from processing.features import add_feature_columns
from storage.parquet_store import ParquetStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Build local model features from Parquet metrics")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="data/parquet/features")
    args = parser.parse_args()

    files = sorted(Path(args.input).glob("*.parquet"))
    if not files:
        raise SystemExit("input dataset has no Parquet files")
    frame = pd.concat([pd.read_parquet(path) for path in files], ignore_index=True)
    features = add_feature_columns(frame)
    destination = ParquetStore(str(Path(args.output).parent)).write_dataset(Path(args.output).name, features)
    print(json.dumps({"output": str(destination), "rows": len(features)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
