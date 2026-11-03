from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AlertStore:
    def __init__(self, path: str = "data/alerts.jsonl", suppression_seconds: float = 300.0) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.suppression_seconds = suppression_seconds
        self.lock = threading.Lock()

    def generate(
        self,
        host_id: str,
        anomaly_score: float,
        model_version: str,
        supporting_metrics: dict[str, Any],
        explanation: str,
        severity: str = "medium",
    ) -> dict[str, Any] | None:
        if severity not in {"low", "medium", "high", "critical"}:
            raise ValueError("invalid severity")
        key = (host_id, model_version)
        if self._recent_alert_exists(key):
            return None
        alert = {
            "alert_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "host_id": host_id,
            "severity": severity,
            "anomaly_score": float(anomaly_score),
            "model_version": model_version,
            "supporting_metrics": supporting_metrics,
            "explanation": explanation,
            "status": "open",
        }
        with self.lock, self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(alert, separators=(",", ":")) + "\n")
        return alert

    def _recent_alert_exists(self, key: tuple[str, str]) -> bool:
        host_id, model_version = key
        now = datetime.now(timezone.utc)
        for alert in reversed(self.history(limit=1000)):
            if alert.get("host_id") != host_id or alert.get("model_version") != model_version:
                continue
            try:
                timestamp = datetime.fromisoformat(alert["timestamp"])
                if (now - timestamp).total_seconds() <= self.suppression_seconds:
                    return True
            except (KeyError, ValueError, TypeError):
                continue
        return False

    def history(self, limit: int = 100, status: str | None = None) -> list[dict[str, Any]]:
        if limit < 1:
            raise ValueError("limit must be positive")
        alerts: list[dict[str, Any]] = []
        if not self.path.exists():
            return alerts
        with self.path.open("r", encoding="utf-8") as stream:
            for line in stream:
                try:
                    alert = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if status is None or alert.get("status") == status:
                    alerts.append(alert)
        return list(reversed(alerts))[:limit]

    def acknowledge(self, alert_id: str) -> bool:
        if not self.path.exists():
            return False
        alerts = self.history(limit=1000000)
        found = False
        for alert in alerts:
            if alert.get("alert_id") == alert_id:
                alert["status"] = "acknowledged"
                alert["acknowledged_at"] = datetime.now(timezone.utc).isoformat()
                found = True
        if found:
            with self.lock, self.path.open("w", encoding="utf-8") as stream:
                for alert in reversed(alerts):
                    stream.write(json.dumps(alert, separators=(",", ":")) + "\n")
        return found
