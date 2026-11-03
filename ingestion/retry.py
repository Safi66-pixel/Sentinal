from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class RetryableOperationError(RuntimeError):
    pass


def retry_operation(operation: Callable[[], T], attempts: int, backoff_seconds: float) -> T:
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if backoff_seconds < 0:
        raise ValueError("backoff_seconds cannot be negative")

    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(backoff_seconds * (attempt + 1))
    raise RetryableOperationError(str(last_error)) from last_error
