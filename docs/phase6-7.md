# Phases 6–7 — Models, Inference, and Alerts

## Model Order

1. Statistical z-score baseline
2. Isolation Forest
3. Feed-forward reconstruction autoencoder
4. LSTM autoencoder implementation

## Data Separation

Chronological train/validation/test splits are mandatory. Standard scaling is fit only on training rows. Model thresholds are selected only from validation reconstruction errors. Test labels are used only for final evaluation, not threshold selection.

## Synthetic Labels

`scripts/generate_synthetic_metrics.py` records labels in `synthetic_label`. A label is 1 when the generator explicitly injects a CPU/memory/process/network resource spike; 0 otherwise.

## Alert Semantics

An anomaly score is not a probability. Alerts require supporting evidence and human-readable explanations. Every alert is suppresed for a configurable window per host/model pair and has open/acknowledged status.

## Training

```bash
python scripts/generate_synthetic_metrics.py --rows 5000 --output data/synthetic_metrics.jsonl
python scripts/run_training.py --input data/parquet --output models/artifacts
```

## Tests

```bash
python -m pytest tests/unit/test_models.py tests/unit/test_alert_store.py -q
```
