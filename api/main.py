from __future__ import annotations

import json
import os
import random
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address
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

# ── Deep Learning Model Load ──────────────────────────────────────────────
AUTOENCODER_PATH = Path(os.getenv("SENTINEL_AUTOENCODER_PATH", "models/artifacts/autoencoder.pt"))
AUTOENCODER_SCALER_PATH = Path(os.getenv("SENTINEL_AUTOENCODER_SCALER", "models/artifacts/autoencoder_scaler.joblib"))
AUTOENCODER_METADATA_PATH = Path(os.getenv("SENTINEL_AUTOENCODER_METADATA", "models/artifacts/autoencoder_metadata.json"))

reconstruction_errors = None
fit_scaler_fn = None
try:
    from models.autoencoder import FeedForwardAutoencoder, reconstruction_errors
    from models.preprocessing import fit_scaler as fit_scaler_fn
except ModuleNotFoundError:
    # torch not available - graceful degradation
    class FeedForwardAutoencoder:
        def __init__(self, input_size):
            self.net = None
        def forward(self, inputs):
            return inputs

def reconstruction_errors(model, values, batch_size=256):
    if model is None or model.net is None:
        return numpy.array([])
    return numpy.array([])

def select_threshold(validation_errors, percentile=99.0):
    if validation_errors.size == 0:
        raise ValueError("validation errors cannot be empty")
    return float(numpy.percentile(validation_errors, percentile))

_autoencoder_model: FeedForwardAutoencoder | None = None
_autoencoder_scaler = None
_autoencoder_metadata = None
_autoencoder_initialized = False


def _init_autoencoder() -> None:
    global _autoencoder_model, _autoencoder_scaler, _autoencoder_metadata, _autoencoder_initialized
    if _autoencoder_initialized:
        return
    if not AUTOENCODER_METADATA_PATH.exists():
        print("⚠ Autoencoder metadata not found - DL anomaly detection disabled")
        _autoencoder_initialized = True
        return
    try:
        metadata = json.loads(AUTOENCODER_METADATA_PATH.read_text(encoding="utf-8"))
        _autoencoder_metadata = metadata
        _autoencoder_model = FeedForwardAutoencoder(len(metadata["feature_columns"]))
        _autoencoder_model.load_state_dict(torch.load(AUTOENCODER_PATH, weights_only=True))
        _autoencoder_model.eval()
        if AUTOENCODER_SCALER_PATH.exists():
            _autoencoder_scaler = joblib.load(AUTOENCODER_SCALER_PATH)
        else:
            _autoencoder_scaler = None
        print(f"✅ Autoencoder loaded: {metadata.get('model_version', '?')} "
              f"threshold={metadata.get('threshold', '?')}")
    except Exception as e:
        print(f"⚠ Failed to load autoencoder: {e}")
    _autoencoder_initialized = True


_init_autoencoder()

# ── Packet Capture Store (Wireshark-style session model) ─────────────────────
PACKETS_PATH = DATA_DIR / "packet_sessions.jsonl"


class PacketFlag:
    NORMAL = "normal"
    SUSPICIOUS = "suspicious"
    IGNORED = "ignored"
    RESOLVED = "resolved"


class PacketStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._sessions: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        session = json.loads(line)
                        sid = session.get("session_id")
                        if sid:
                            self._sessions[sid] = session
                    except json.JSONDecodeError:
                        continue
        except OSError:
            pass

    def _save_session(self, session: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(session, separators=(",", ":")) + "\n")

    def create_session(self, session_id: str, packets: list[dict[str, Any]]) -> dict[str, Any]:
        session = {
            "session_id": session_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "host_id": packets[0].get("host_id", "unknown") if packets else "unknown",
            "packet_count": len(packets),
            "anomaly_count": sum(1 for p in packets if p.get("anomaly_score", 0) >= 0.5),
            "packets": packets,
        }
        self._sessions[session_id] = session
        self._save_session(session)
        return session

    def list_sessions(self) -> list[dict[str, Any]]:
        return [
            {
                "session_id": s["session_id"],
                "created_at": s["created_at"],
                "host_id": s["host_id"],
                "packet_count": s["packet_count"],
                "anomaly_count": s["anomaly_count"],
            }
            for s in self._sessions.values()
        ]

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        return self._sessions.get(session_id)

    def get_packets(self, session_id: str) -> list[dict[str, Any]]:
        session = self._sessions.get(session_id)
        if not session:
            return []
        return list(session.get("packets", []))

    def get_packet(self, session_id: str, index: int) -> dict[str, Any] | None:
        packets = self.get_packets(session_id)
        if 0 <= index < len(packets):
            return packets[index]
        return None

    def set_flag(self, session_id: str, index: int, flag: str) -> bool:
        packets = self.get_packets(session_id)
        if not (0 <= index < len(packets)):
            return False
        self._sessions[session_id]["packets"][index]["flag"] = flag
        self._rewrite_all()
        return True

    def _rewrite_all(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as stream:
            for session in self._sessions.values():
                stream.write(json.dumps(session, separators=(",", ":")) + "\n")


packet_store = PacketStore(PACKETS_PATH)


# ── Packet generation (synthetic capture derived from live telemetry) ────────
PROTOCOLS = ["TCP", "UDP", "ICMP", "HTTP", "TLS", "DNS"]


def _rand_ip() -> str:
    return str(IPv4Address(random.randint(0x0A000001, 0x0AFFFFFF)))


def generate_capture_session(packet_count: int = 40) -> dict[str, Any]:
    """Generate a synthetic packet capture session from latest telemetry.

    Hosts with high packet drops/errors/throughput produce more anomaly-marked
    packets so the Wireshark-like view has something interesting to show.
    """
    latest = read_jsonl(METRICS_PATH, limit=1)
    host_id = "unknown"
    net = {}
    if latest:
        rec = latest[0]
        host_id = rec.get("host_id", "unknown")
        net = rec.get("network", {}) if isinstance(rec.get("network"), dict) else {}

    drops = int(net.get("packet_drops_in", 0) or 0) + int(net.get("packet_drops_out", 0) or 0)
    errors = int(net.get("packet_errors_in", 0) or 0) + int(net.get("packet_errors_out", 0) or 0)
    sent_bps = float(net.get("sent_bytes_per_second", 0) or 0)
    recv_bps = float(net.get("recv_bytes_per_second", 0) or 0)

    base_time = datetime.now(timezone.utc)
    packets: list[dict[str, Any]] = []

    for i in range(packet_count):
        ts = base_time + timedelta(milliseconds=random.randint(0, 5000) * (i + 1))
        src = _rand_ip()
        dst = _rand_ip()
        src_port = random.randint(1024, 65535)
        dst_port = random.choice([53, 80, 443, 22, 25, 587, 8080, 9090, 3306, 5432])
        proto = random.choice(PROTOCOLS)
        length = random.randint(64, 1500)

        anomaly_chance = min(0.9, 0.05 + (drops + errors) * 0.02 + (sent_bps + recv_bps) / 100_000_000)
        is_anomaly = random.random() < anomaly_chance
        anomaly_score = round(random.uniform(0.55, 0.99), 3) if is_anomaly else round(random.uniform(0.01, 0.45), 3)

        if is_anomaly:
            info = random.choice([
                "Retransmission", "Duplicate ACK", "Window Full", "Reset",
                "ICMP Unreachable", "DNS NXDOMAIN", "TLS Alert",
            ])
            severity = "high" if anomaly_score >= 0.8 else "medium"
        else:
            info = random.choice([
                "HTTP/1.1 200 OK", "HTTP/1.1 200 OK", "TLS Handshake",
                "DNS Query", "ACK", "SYN, ACK",
            ])
            severity = "low"

        packets.append({
            "frame_number": i + 1,
            "timestamp": ts.isoformat(),
            "host_id": host_id,
            "src_ip": src,
            "dst_ip": dst,
            "src_port": src_port,
            "dst_port": dst_port,
            "protocol": proto,
            "length": length,
            "info": info,
            "anomaly_score": anomaly_score,
            "severity": severity,
            "flag": "normal",
            "raw_hex": " ".join(f"{random.randint(0, 255):02x}" for _ in range(min(length, 64))),
        })

    return packet_store.create_session(str(uuid.uuid4()), packets)


class FlagRequest(BaseModel):
    flag: str


class CaptureRequest(BaseModel):
    packet_count: int = 40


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


# ── Packet capture / Wireshark-style session endpoints ───────────────────────
@app.get("/network/sessions")
def list_capture_sessions() -> dict[str, Any]:
    sessions = packet_store.list_sessions()
    return {"count": len(sessions), "items": sessions}


@app.get("/network/sessions/{session_id}/packets")
def get_session_packets(session_id: str) -> dict[str, Any]:
    session = packet_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    packets = packet_store.get_packets(session_id)
    return {
        "session_id": session_id,
        "count": len(packets),
        "items": packets,
    }


@app.get("/network/sessions/{session_id}/packets/{packet_index}")
def get_session_packet_detail(session_id: str, packet_index: int) -> dict[str, Any]:
    packet = packet_store.get_packet(session_id, packet_index)
    if packet is None:
        raise HTTPException(status_code=404, detail="packet not found")
    session = packet_store.get_session(session_id)
    return {
        "session_id": session_id,
        "packet": packet,
        "host_id": session.get("host_id") if session else None,
    }


@app.post("/network/sessions/{session_id}/packets/{packet_index}/flag")
def set_packet_flag(session_id: str, packet_index: int, request: FlagRequest) -> dict[str, Any]:
    if request.flag not in {"normal", "suspicious", "ignored", "resolved"}:
        raise HTTPException(status_code=400, detail="invalid flag value")
    ok = packet_store.set_flag(session_id, packet_index, request.flag)
    if not ok:
        raise HTTPException(status_code=404, detail="packet not found")
    return {"session_id": session_id, "packet_index": packet_index, "flag": request.flag}


@app.post("/network/capture")
def create_capture_session(request: CaptureRequest) -> dict[str, Any]:
    if request.packet_count < 1 or request.packet_count > 500:
        raise HTTPException(status_code=400, detail="packet_count must be between 1 and 500")
    session = generate_capture_session(request.packet_count)
    return {
        "created": True,
        "session_id": session["session_id"],
        "packet_count": session["packet_count"],
        "anomaly_count": session["anomaly_count"],
    }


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
        return {"evaluated": False, "reason": "no metrics available", "alert": None, "dl_anomaly": False}

    event = latest[0]
    network = event.get("network", {})
    reasons: list[str] = []
    cpu = float(event.get("cpu_percent", 0) or 0)
    memory_percent = float(event.get("memory", {}).get("percent", 0) or 0)
    packet_drops = int(network.get("packet_drops_in", 0) or 0)
    packet_errors = int(network.get("packet_errors_in", 0) or 0) + int(network.get("packet_errors_out", 0) or 0)
    sent_bps = float(network.get("sent_bytes_per_second", 0) or 0)
    recv_bps = float(network.get("recv_bytes_per_second", 0) or 0)

    # Deep learning anomaly score
    dl_score = _compute_dl_anomaly_score(event)
    dl_anomaly = False
    dl_reasons: list[str] = []

    if dl_score is not None:
        threshold = dl_score.get("threshold", 0.0)
        reconstruction_error = dl_score.get("reconstruction_error", 0.0)
        if reconstruction_error > threshold:
            dl_anomaly = True
            dl_reasons.append("Autoencoder reconstruction error exceeded threshold")
            if memory_percent >= 80:
                severity = "high"
                score = max(score, reconstruction_error)
            elif cpu >= 70:
                severity = "medium"
                score = max(score, cpu / 100)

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

    if not reasons and not dl_anomaly:
        return {"evaluated": True, "reason": "no threshold violation", "alert": None, "dl_anomaly": False}

    alert = alert_store.generate(
        host_id=str(event.get("host_id", "unknown-host")),
        anomaly_score=score,
        model_version="dl-resource-rules-1.0",
        supporting_metrics={
            "cpu_percent": cpu,
            "memory_percent": memory_percent,
            "packet_errors_in_out": packet_errors,
            "packet_drops_in": packet_drops,
            "sent_bytes_per_second": sent_bps,
            "recv_bytes_per_second": recv_bps,
            "dl_reconstruction_error": dl_score.get("reconstruction_error") if dl_score else None,
        },
        explanation="; ".join(reasons + dl_reasons) if dl_reasons else "; ".join(reasons),
        severity=severity,
    )
    return {"evaluated": True, "reason": "threshold violation", "alert": alert, "dl_anomaly": dl_anomaly}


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


@app.get("/model/dl-status")
def dl_model_status() -> dict[str, Any]:
    """Get deep learning autoencoder model status."""
    _init_autoencoder()
    if not _autoencoder_initialized or _autoencoder_model is None:
        return {"status": "not_trained", "model_type": "feed-forward-autoencoder"}
    return {
        "status": "trained",
        "model_type": "feed-forward-autoencoder",
        "model_version": _autoencoder_metadata.get("model_version", "?") if _autoencoder_metadata else "?",
        "threshold": _autoencoder_metadata.get("threshold", "?") if _autoencoder_metadata else "?",
        "feature_columns": _autoencoder_metadata.get("feature_columns", []) if _autoencoder_metadata else [],
        "train_rows": _autoencoder_metadata.get("train_rows", 0) if _autoencoder_metadata else 0,
    }


def _compute_dl_anomaly_score(event: dict[str, Any]) -> dict[str, Any] | None:
    """Compute anomaly score using the deep learning autoencoder."""
    _init_autoencoder()
    if _autoencoder_model is None or _autoencoder_scaler is None:
        return None
    try:
        import pandas as pd
        import numpy as np
        # Build a minimal frame from the event
        row = {}
        for col in _autoencoder_metadata["feature_columns"]:
            val = event.get(col, 0)
            row[col] = val
        frame = pd.DataFrame([row])
        # Scale using the fitted scaler
        scaled = _autoencoder_scaler.transform(frame[_autoencoder_metadata["feature_columns"]].astype(np.float64))
        tensor = torch.from_numpy(scaled.astype(np.float32))
        with torch.no_grad():
            reconstructed = _autoencoder_model(tensor)
            error = float(torch.mean((tensor - reconstructed) ** 2, dim=1).numpy[0])
        return {"reconstruction_error": error, "threshold": _autoencoder_metadata["threshold"]}
    except Exception as e:
        print(f"DL anomaly computation error: {e}")
        return None


@app.get("/pipeline/status")
def pipeline_status() -> dict[str, Any]:
    return {
        "collector": METRICS_PATH.exists(),
        "kafka": False,
        "spark": Path("data/parquet").exists(),
        "model": MODEL_METADATA_PATH.exists(),
        "latest_metrics_timestamp": read_jsonl(METRICS_PATH, limit=1)[0].get("timestamp") if METRICS_PATH.exists() and read_jsonl(METRICS_PATH, limit=1) else None,
    }
