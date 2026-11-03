from __future__ import annotations

import numpy as np
import torch
from torch import nn


class LSTMAutoencoder(nn.Module):
    def __init__(self, input_size: int, hidden_size: int = 16) -> None:
        super().__init__()
        hidden_size = min(hidden_size, max(4, input_size * 2))
        self.encoder = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.decoder = nn.LSTM(hidden_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, input_size)

    def forward(self, sequence: torch.Tensor) -> torch.Tensor:
        _, (hidden, cell) = self.encoder(sequence)
        repeated = hidden.repeat(sequence.size(1), 1, 1).permute(1, 0, 2)
        decoded, _ = self.decoder(repeated, (hidden, cell))
        return self.output(decoded)


def sequence_errors(model: LSTMAutoencoder, values: np.ndarray, sequence_length: int = 12, batch_size: int = 64) -> np.ndarray:
    model.eval()
    tensor = torch.from_numpy(np.asarray(values, dtype=np.float32))
    sequences: list[torch.Tensor] = []
    for start in range(len(tensor) - sequence_length + 1):
        sequences.append(tensor[start:start + sequence_length])
    if not sequences:
        return np.asarray([], dtype=np.float64)
    batch = torch.stack(sequences)
    errors = []
    with torch.no_grad():
        for start in range(0, len(batch), batch_size):
            chunk = batch[start:start + batch_size]
            reconstruction = model(chunk)
            errors.extend(torch.mean((chunk - reconstruction) ** 2, dim=(1, 2)).cpu().numpy().tolist())
    return np.asarray(errors, dtype=np.float64)
