from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest


class SentinelIsolationForest:
    def __init__(self, contamination: float = 0.03, random_state: int = 42) -> None:
        self.contamination = contamination
        self.random_state = random_state
        self.model: IsolationForest | None = None

    def fit(self, values: np.ndarray) -> "SentinelIsolationForest":
        self.model = IsolationForest(
            n_estimators=64,
            max_samples=min(256, len(values)),
            contamination=self.contamination,
            random_state=self.random_state,
            n_jobs=1,
        )
        self.model.fit(values)
        return self

    def score_samples(self, values: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("model is not fitted")
        return -self.model.score_samples(values)

    def predict(self, values: np.ndarray, threshold: float | None = None) -> np.ndarray:
        if threshold is None:
            if self.model is None:
                raise RuntimeError("model is not fitted")
            return (self.model.predict(values) == -1).astype(np.int8)
        return (self.score_samples(values) >= threshold).astype(np.int8)
