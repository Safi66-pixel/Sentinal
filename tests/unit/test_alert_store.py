from alerting.store import AlertStore


def test_alert_generation_history_and_acknowledgement(tmp_path):
    store = AlertStore(str(tmp_path / "alerts.jsonl"), suppression_seconds=0)
    alert = store.generate("host-a", 3.2, "1.0.0", {"cpu_percent": 95}, "high reconstruction error")
    assert alert is not None
    assert alert["status"] == "open"
    assert len(store.history(limit=10)) == 1
    assert store.acknowledge(alert["alert_id"])
    assert store.history(limit=10)[0]["status"] == "acknowledged"


def test_duplicate_suppression(tmp_path):
    store = AlertStore(str(tmp_path / "alerts.jsonl"), suppression_seconds=300)
    first = store.generate("host-a", 3.2, "1.0.0", {}, "error")
    second = store.generate("host-a", 3.3, "1.0.0", {}, "error")
    assert first is not None
    assert second is None
