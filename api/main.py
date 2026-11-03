from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from alerting.store import AlertStore

app = FastAPI(title="SENTINEL API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:8501", "http://localhost:8501"], allow_methods=["GET", "POST"], allow_headers=["*"])

DATA_DIR = Path(os.getenv("SENTINEL_DATA_DIR", "data"))
METRICS_PATH = DATA_DIR / "system_metrics.jsonl"
ALERTS_PATH = DATA_DIR / "alerts.jsonl"
MODEL_METADATA_PATH = Path(os.getenv("SENTINEL_MODEL_METADATA", "models/artifacts/autoencoder_metadata.json"))
alert_store = AlertStore(str(ALERTS_PATH))


class AcknowledgeRequest(BaseModel):
    alert_id: str


def read_jsonl(path: Path, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    records.reverse()
    return records[offset:offset + limit]


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "sentinel-api", "metrics_available": METRICS_PATH.exists(), "alerts_available": ALERTS_PATH.exists()}


@app.get("/metrics/latest")
def latest_metrics() -> dict[str, Any]:
    records = read_jsonl(METRICS_PATH, limit=1)
    if not records:
        raise HTTPException(status_code=404, detail="no metrics available")
    return records[0]


@app.get("/metrics/history")
def metric_history(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    records = read_jsonl(METRICS_PATH, limit=limit, offset=offset)
    return {"count": len(records), "limit": limit, "offset": offset, "items": records}


@app.get("/network/history")
def network_history(limit: int = Query(100, ge=1, le=1000)) -> dict[str, Any]:
    records = read_jsonl(METRICS_PATH, limit=limit)
    items = [
        {
            "timestamp": record.get("timestamp"),
            "host_id": record.get("host_id"),
            "network": record.get("network", {}),
        }
        for record in reversed(records)
    ]
    return {"count": len(items), "limit": limit, "items": items}


@app.get("/processes/top")
def top_processes(limit: int = Query(10, ge=1, le=100)) -> dict[str, Any]:
    latest = read_jsonl(METRICS_PATH, limit=1)
    if not latest:
        raise HTTPException(status_code=404, detail="no metrics available")
    processes = latest[0].get("top_processes", [])[:limit]
    return {"host_id": latest[0].get("host_id"), "items": processes}


@app.get("/alerts")
def alerts(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0), status: str | None = None) -> dict[str, Any]:
    items = alert_store.history(limit=1000000, status=status)
    return {"count": len(items[offset:offset + limit]), "limit": limit, "offset": offset, "items": items[offset:offset + limit]}


@app.post("/alerts/evaluate")
def evaluate_live_alert() -> dict[str, Any]:
    latest = read_jsonl(METRICS_PATH, limit=1)
    if not latest:
        return {"evaluated": False, "reason": "no metrics available", "alert": None}

    event = latest[0]
    network = event.get("network", {})
    reasons: list[str] = []
    cpu = float(event.get("cpu_percent", 0) or 0)
    memory_percent = float(event.get("memory", {}).get("percent", 0) or 0)
    packet_drops = int(network.get("packet_drops_in", 0) or 0)
    packet_errors = int(network.get("packet_errors_in", 0) or 0) + int(network.get("packet_errors_out", 0) or 0)
    sent_bps = float(network.get("sent_bytes_per_second", 0) or 0)
    recv_bps = float(network.get("recv_bytes_per_second", 0) or 0)

    severity = "low"
    score = 0.0
    if cpu >= 85:
        reasons.append("CPU usage above 85 percent")
        severity, score = "high", max(score, cpu / 100)
    elif cpu >= 70:
        reasons.append("Elevated CPU usage above 70 percent")
        severity, score = "medium", max(score, cpu / 100)
    if memory_percent >= 90:
        reasons.append("Memory usage above 90 percent")
        severity, score = "critical", max(score, memory_percent / 100)
    elif memory_percent >= 80:
        reasons.append("Elevated memory usage above 80 percent")
        severity, score = "high", max(score, memory_percent / 100)
    if packet_errors > 100:
        reasons.append("Packet error count is elevated")
        severity, score = "high", max(score, 0.85)
    if packet_drops > 1000:
        reasons.append("Packet drop count is elevated")
        severity, score = "critical", max(score, 0.95)
    if sent_bps >= 50_000_000 or recv_bps >= 100_000_000:
        reasons.append("Network throughput is unusually high")
        severity, score = "high", max(score, 0.90)

    if not reasons:
        return {"evaluated": True, "reason": "no threshold violation", "alert": None}

    alert = alert_store.generate(
        host_id=str(event.get("host_id", "unknown-host")),
        anomaly_score=score,
        model_version="live-resource-rules-1.0",
        supporting_metrics={
            "cpu_percent": cpu,
            "memory_percent": memory_percent,
            "packet_errors_in_out": packet_errors,
            "packet_drops_in": packet_drops,
            "sent_bytes_per_second": sent_bps,
            "recv_bytes_per_second": recv_bps,
        },
        explanation="; ".join(reasons),
        severity=severity,
    )
    return {"evaluated": True, "reason": "threshold violation", "alert": alert}


class TestAlertRequest(BaseModel):
    severity: str = "high"


@app.post("/alerts/test")
def create_test_alert(request: TestAlertRequest) -> dict[str, Any]:
    if request.severity not in {"low", "medium", "high", "critical"}:
        raise HTTPException(status_code=400, detail="invalid severity")
    alert = alert_store.generate(
        host_id="localhost-test",
        anomaly_score=0.95 if request.severity == "critical" else 0.75,
        model_version=f"manual-ui-test-1.0-{request.severity}",
        supporting_metrics={"source": "manual local UI test", "packet_errors": 0},
        explanation="Controlled alert generated for dashboard verification; no host anomaly occurred.",
        severity=request.severity,
    )
    if alert is None:
        return {"created": False, "reason": "duplicate suppressed by alert policy"}
    return {"created": True, "alert": alert}


class DemoSpikeRequest(BaseModel):
    severity: str = "critical"
    samples: int = 12


@app.post("/demo/spike")
def create_demo_spike(request: DemoSpikeRequest) -> dict[str, Any]:
    if request.severity not in {"low", "medium", "high", "critical"}:
        raise HTTPException(status_code=400, detail="invalid severity")
    if request.samples < 1 or request.samples > 100:
        raise HTTPException(status_code=400, detail="samples must be between 1 and 100")

    latest = read_jsonl(METRICS_PATH, limit=1)
    host_id = str(latest[0].get("host_id", "synthetic-host")) if latest else "synthetic-host"
    now = datetime.now(timezone.utc)
    severity_values = {
        "low": (25.0, 1_500_000.0, 1.0, 0.55),
        "medium": (55.0, 4_000_000.0, 8.0, 0.70),
        "high": (82.0, 12_000_000.0, 35.0, 0.85),
        "critical": (96.0, 40_000_000.0, 120.0, 0.98),
    }
    cpu_increase, network_bps, process_increase, anomaly_score = severity_values[request.severity]
    base_cpu = float(latest[0].get("cpu_percent", 20) or 20) if latest else 20.0

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with METRICS_PATH.open("a", encoding="utf-8") as stream:
        for index in range(request.samples):
            timestamp = now + timedelta(seconds=index)
            event = {
                "event_id": str(uuid.uuid4()),
                "event_type": "system-metrics",
                "schema_version": "1.0",
                "timestamp": timestamp.isoformat(),
                "host_id": host_id,
                "hostname": "synthetic-demo",
                "cpu_percent": min(100.0, base_cpu + cpu_increase),
                "memory": {"percent": min(100.0, 82.0 if request.severity == "critical" else 72.0)},
                "swap": {"percent": 15.0},
                "disk": {"percent": 45.0},
                "network": {
                    "sent_bytes_per_second": network_bps,
                    "recv_bytes_per_second": network_bps * 1.2,
                    "packets_sent_per_second": process_increase * 10,
                    "packets_recv_per_second": process_increase * 12,
                    "packet_errors_in": 2,
                    "packet_errors_out": 1,
                    "packet_drops_in": 0,
                    "packet_drops_out": 0,
                },
                "process_count": 180 + int(process_increase),
                "uptime_seconds": 10000 + index,
                "synthetic_label": 1,
                "label_source": "controlled dashboard demo spike",
                "top_processes": [],
            }
            stream.write(json.dumps(event, separators=(",", ":")) + "\n")

    alert = alert_store.generate(
        host_id=host_id,
        anomaly_score=anomaly_score,
        model_version="controlled-demo-spike-1.0",
        supporting_metrics={"synthetic_samples": request.samples, "cpu_percent": min(100.0, base_cpu + cpu_increase), "source": "dashboard demo"},
        explanation=f"Controlled {request.severity} synthetic resource spike injected for dashboard verification.",
        severity=request.severity,
    )
    return {"created": True, "samples": request.samples, "severity": request.severity, "alert": alert}


@app.post("/alerts/acknowledge")
def acknowledge(request: AcknowledgeRequest) -> dict[str, Any]:
    acknowledged = alert_store.acknowledge(request.alert_id)
    if not acknowledged:
        raise HTTPException(status_code=404, detail="alert not found")
    return {"alert_id": request.alert_id, "status": "acknowledged"}


@app.get("/model/status")
def model_status() -> dict[str, Any]:
    if not MODEL_METADATA_PATH.exists():
        return {"status": "not_trained", "metadata": None}
    try:
        metadata = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
        return {"status": "trained", "metadata": metadata}
    except json.JSONDecodeError:
        return {"status": "invalid_metadata", "metadata": None}


@app.get("/pipeline/status")
def pipeline_status() -> dict[str, Any]:
    return {
        "collector": METRICS_PATH.exists(),
        "kafka": False,
        "spark": Path("data/parquet").exists(),
        "model": MODEL_METADATA_PATH.exists(),
        "latest_metrics_timestamp": read_jsonl(METRICS_PATH, limit=1)[0].get("timestamp") if METRICS_PATH.exists() and read_jsonl(METRICS_PATH, limit=1) else None,
    }
