from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch

from models.autoencoder import FeedForwardAutoencoder, reconstruction_errors, select_threshold
from models.preprocessing import chronological_split, fit_scaler

FEATURES = (
    "cpu_percent",
    "memory.percent",
    "swap.percent",
    "disk.percent",
    "network.sent_bytes_per_second",
    "network.recv_bytes_per_second",
    "process_count",
)


def train_autoencoder(input_path: str, output_dir: str = "models/artifacts", epochs: int = 100, patience: int = 10) -> dict:
    input_location = Path(input_path)
    if input_location.is_dir():
        files = sorted(input_location.glob("*.parquet"))
        if not files:
            raise ValueError("input has no Parquet files")
        frame = pd.concat([pd.read_parquet(path) for path in files], ignore_index=True)
    elif input_location.suffix.lower() == ".jsonl":
        frame = pd.read_json(input_location, lines=True)
        if not frame.empty and "memory" in frame:
            frame = pd.json_normalize(frame.to_dict("records"))
    else:
        raise ValueError("input must be a directory of Parquet files or a .jsonl file")
    frame = frame.dropna(subset=list(FEATURES)).sort_values("timestamp")
    train, validation, test = chronological_split(frame)

    train_array = train[list(FEATURES)].to_numpy(dtype=np.float64)
    validation_array = validation[list(FEATURES)].to_numpy(dtype=np.float64)
    test_array = test[list(FEATURES)].to_numpy(dtype=np.float64)
    train_scaled, validation_scaled, test_scaled, scaler = fit_scaler(train_array, validation_array, test_array)

    torch.manual_seed(42)
    model = FeedForwardAutoencoder(len(FEATURES))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-5)
    loss_function = torch.nn.MSELoss()

    train_tensor = torch.from_numpy(train_scaled.astype(np.float32))
    validation_tensor = torch.from_numpy(validation_scaled.astype(np.float32))

    best_validation_loss = float("inf")
    epochs_no_improve = 0

    started = time.monotonic()
    model.train()
    for epoch in range(1, epochs + 1):
        optimizer.zero_grad()
        reconstructed = model(train_tensor)
        loss = loss_function(reconstructed, train_tensor)
        loss.backward()
        optimizer.step()

        # Validate every epoch
        model.eval()
        with torch.no_grad():
            val_reconstructed = model(validation_tensor)
            val_loss = loss_function(val_reconstructed, validation_tensor).item()

        model.train()

        if val_loss < best_validation_loss:
            best_validation_loss = val_loss
            epochs_no_improve = 0
            # Save best model
            destination = Path(output_dir)
            destination.mkdir(parents=True, exist_ok=True)
            model_id = str(uuid.uuid4())
            model_path = destination / "autoencoder.pt"
            torch.save(model.state_dict(), model_path)
        else:
            epochs_no_improve += 1
            if epochs_no_improve >= patience:
                print(f"Early stopping at epoch {epoch}")
                break

    training_seconds = time.monotonic() - started

    # Load best model for evaluation
    model.load_state_dict(torch.load(destination / "autoencoder.pt", weights_only=True))
    model.eval()

    validation_errors = reconstruction_errors(model, validation_scaled)
    test_errors = reconstruction_errors(model, test_scaled)
    threshold = select_threshold(validation_errors, percentile=99.0)
    predictions = (test_errors >= threshold).astype(np.int8)

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    model_id = str(uuid.uuid4())
    model_path = destination / "autoencoder.pt"
    torch.save(model.state_dict(), model_path)
    joblib.dump(scaler, destination / "autoencoder_scaler.joblib")

    metadata = {
        "model_id": model_id,
        "model_type": "feed-forward-autoencoder",
        "model_version": "1.0.0",
        "feature_columns": list(FEATURES),
        "threshold": threshold,
        "threshold_source": "validation 99th percentile",
        "training_seconds": training_seconds,
        "train_rows": len(train_scaled),
        "validation_rows": len(validation_scaled),
        "test_rows": len(test_scaled),
        "test_anomaly_fraction": float(predictions.mean()),
        "not_a_probability": True,
    }
    (destination / "autoencoder_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata
