from dataclasses import dataclass, field
import platform


@dataclass(frozen=True)
class CollectorConfig:
    interval_seconds: float = 1.0
    output_path: str = "data/system_metrics.jsonl"
    log_output_path: str = "data/system_logs.jsonl"
    process_limit: int = 10
    top_process_metric: str = "cpu"
    host_id: str = field(default_factory=platform.node)

    def __post_init__(self) -> None:
        if self.interval_seconds <= 0:
            raise ValueError("interval_seconds must be positive")
        if self.process_limit < 0:
            raise ValueError("process_limit cannot be negative")
        if self.top_process_metric not in {"cpu", "memory"}:
            raise ValueError("top_process_metric must be 'cpu' or 'memory'")
