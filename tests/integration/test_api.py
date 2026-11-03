import json
from fastapi.testclient import TestClient

import api.main as api_main


def test_api_health_and_latest_metric(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    metric_path = data_dir / "system_metrics.jsonl"
    metric_path.write_text(json.dumps({
        "event_id": "a", "host_id": "host", "cpu_percent": 20,
        "timestamp": "2026-01-01T00:00:00+00:00", "top_processes": [],
    }) + "\n", encoding="utf-8")
    monkeypatch.setattr(api_main, "DATA_DIR", data_dir)
    monkeypatch.setattr(api_main, "METRICS_PATH", metric_path)

    client = TestClient(api_main.app)
    health = client.get("/health")
    assert health.status_code == 200
    latest = client.get("/metrics/latest")
    assert latest.status_code == 200
    assert latest.json()["host_id"] == "host"


def test_api_pagination_validation():
    client = TestClient(api_main.app)
    response = client.get("/metrics/history?limit=0")
    assert response.status_code == 422
