# Model Card

## Purpose

Screen local Linux telemetry for candidate resource anomalies. Models assist operators and do not authorize process termination, configuration changes, or incident confirmation.

## Inputs

CPU percentage, memory percentage, swap percentage, disk percentage, network sent/received rates, and process count.

## Validation

Normal telemetry is split chronologically. Synthetic anomalies are generated separately and explicitly labelled. Preprocessing is fit only on training data.

## Limitations

- Reconstruction error is not calibrated probability.
- Short validation runs do not establish production accuracy.
- Host behavior drift requires retraining.
- Isolation Forest and statistical baselines may produce false positives.
- LSTM sequences require sufficient chronological observations.
