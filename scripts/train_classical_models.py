#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib
import pandas as pd
import numpy as np

from models.preprocessing import chronological_split, fit_scaler
from models.statistical import StatisticalBaseline
from models.isolation_forest import SentinelIsolationForest

FEATURES = ("cpu_percent", "memory.percent", "swap.percent", "disk.percent", "network.sent_bytes_per_second", "network.recv_bytes_per_second", "process_count")


def main() -> int:
    parser = argparse.ArgumentParser(description="Train statistical baseline and Isolation Forest")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="models/artifacts")
    args = parser.parse_args()

    frame = pd.json_normalize(pd.read_json(args.input, lines=True).to_dict("records"))
    frame = frame.dropna(subset=list(FEATURES)).sort_values("timestamp")
    train, validation, test = chronological_split(frame)
    train_a, validation_a, test_a, scaler = fit_scaler(
        train[list(FEATURES)].to_numpy(dtype=np.float64),
        validation[list(FEATURES)].to_numpy(dtype=np.float64),
        test[list(FEATURES)].to_numpy(dtype=np.float64),
    )

    destination = Path(args.output)
    destination.mkdir(parents=True, exist_ok=True)
    statistical = StatisticalBaseline().fit(train_a)
    isolation = SentinelIsolationForest().fit(train_a)
    joblib.dump(statistical, destination / "statistical_baseline.joblib")
    joblib.dump(isolation, destination / "isolation_forest.joblib")
    joblib.dump(scaler, destination / "classical_scaler.joblib")
    metadata = {
        "statistical_version": "1.0.0", "isolation_forest_version": "1.0.0",
        "feature_columns": list(FEATURES), "train_rows": len(train_a), "validation_rows": len(validation_a), "test_rows": len(test_a),
        "threshold_source": "separate chronological validation",
    }
    (destination / "classical_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
