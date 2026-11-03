from __future__ import annotations

import uuid
from pathlib import Path
from typing import Iterable

import pandas as pd


class ParquetStore:
    def __init__(self, base_path: str = "data/parquet") -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def write_dataset(self, name: str, frame: pd.DataFrame, partition_cols: Iterable[str] = ()) -> Path:
        if frame.empty:
            raise ValueError("cannot write an empty dataset")
        destination = self.base_path / name
        destination.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(destination / f"part-{uuid.uuid4().hex}.parquet", index=False)
        return destination

    def read_dataset(self, name: str) -> pd.DataFrame:
        destination = self.base_path / name
        files = sorted(destination.glob("*.parquet"))
        if not files:
            return pd.DataFrame()
        return pd.concat([pd.read_parquet(file) for file in files], ignore_index=True)
