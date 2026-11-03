from dataclasses import dataclass


@dataclass(frozen=True)
class KafkaConfig:
    bootstrap_servers: str = "localhost:9092"
    group_id: str = "sentinel-dev"
    client_id: str = "sentinel"
    delivery_timeout_seconds: float = 10.0
    retry_count: int = 3
    retry_backoff_seconds: float = 0.25
    duplicate_cache_size: int = 4096

    def __post_init__(self) -> None:
        if self.delivery_timeout_seconds <= 0:
            raise ValueError("delivery_timeout_seconds must be positive")
        if self.retry_count < 0:
            raise ValueError("retry_count cannot be negative")
        if self.retry_backoff_seconds < 0:
            raise ValueError("retry_backoff_seconds cannot be negative")
        if self.duplicate_cache_size < 1:
            raise ValueError("duplicate_cache_size must be positive")
