from __future__ import annotations

import numpy as np
import torch
from torch import nn


class FeedForwardAutoencoder(nn.Module):
    def __init__(self, input_size: int) -> None:
        super().__init__()
        hidden = max(4, min(32, input_size * 2))
        self.net = nn.Sequential(
            nn.Linear(input_size, hidden),
            nn.ReLU(),
            nn.Linear(hidden, max(2, hidden // 2)),
            nn.ReLU(),
            nn.Linear(max(2, hidden // 2), hidden),
            nn.ReLU(),
            nn.Linear(hidden, input_size),
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.net(inputs)


def reconstruction_errors(model: FeedForwardAutoencoder, values: np.ndarray, batch_size: int = 256) -> np.ndarray:
    model.eval()
    tensor = torch.from_numpy(np.asarray(values, dtype=np.float32))
    errors = []
    with torch.no_grad():
        for start in range(0, len(tensor), batch_size):
            batch = tensor[start:start + batch_size]
            reconstructed = model(batch)
            errors.extend(torch.mean((batch - reconstructed) ** 2, dim=1).cpu().numpy().tolist())
    return np.asarray(errors, dtype=np.float64)


def select_threshold(validation_errors: np.ndarray, percentile: float = 99.0) -> float:
    if validation_errors.size == 0:
        raise ValueError("validation errors cannot be empty")
    return float(np.percentile(validation_errors, percentile))
