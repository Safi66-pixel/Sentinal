from __future__ import annotations

import time
import numpy as np
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix


def evaluate_binary(labels: np.ndarray, predictions: np.ndarray) -> dict[str, float]:
    labels = np.asarray(labels, dtype=np.int8)
    predictions = np.asarray(predictions, dtype=np.int8)
    if labels.shape != predictions.shape:
        raise ValueError("labels and predictions must have matching shapes")
    tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
    return {
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "false_positive_rate": float(fp / (fp + tn)) if fp + tn else 0.0,
        "true_positive_rate": float(tp / (tp + fn)) if tp + fn else 0.0,
    }


class InferenceTimer:
    def __init__(self, repetitions: int = 100) -> None:
        self.repetitions = repetitions

    def measure(self, operation) -> dict[str, float]:
        durations = []
        result = None
        for _ in range(self.repetitions):
            started = time.perf_counter()
            result = operation()
            durations.append((time.perf_counter() - started) * 1000.0)
        values = np.asarray(durations)
        return {"median_ms": float(np.median(values)), "p95_ms": float(np.percentile(values, 95)), "result_count": float(np.size(result))}
