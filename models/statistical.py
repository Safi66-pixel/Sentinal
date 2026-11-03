from __future__ import annotations

import numpy as np


class StatisticalBaseline:
    def __init__(self, z_threshold: float = 3.0) -> None:
        if z_threshold <= 0:
            raise ValueError("z_threshold must be positive")
        self.z_threshold = z_threshold
        self.mean_: np.ndarray | None = None
        self.std_: np.ndarray | None = None

    def fit(self, values: np.ndarray) -> "StatisticalBaseline":
        self.mean_ = values.mean(axis=0)
        std = values.std(axis=0)
        self.std_ = np.where(std < 1e-12, 1e-12, std)
        return self

    def score_samples(self, values: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.std_ is None:
            raise RuntimeError("model is not fitted")
        z = np.abs((values - self.mean_) / self.std_)
        return z.max(axis=1)

    def predict(self, values: np.ndarray) -> np.ndarray:
        return (self.score_samples(values) > self.z_threshold).astype(np.int8)
