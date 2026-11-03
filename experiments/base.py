from __future__ import annotations

import json
import platform
import time
import uuid
from pathlib import Path

import psutil


def run_manifest(name: str, duration_seconds: float, workload: dict, report_dir: str = "reports/experiments") -> dict:
    process = psutil.Process()
    started = time.perf_counter()
    initial = {"cpu_percent": psutil.cpu_percent(interval=None), "memory_available_bytes": psutil.virtual_memory().available, "swap_used_bytes": psutil.swap_memory().used}
    return {"experiment_id": str(uuid.uuid4()), "name": name, "platform": platform.platform(), "duration_seconds": duration_seconds, "workload": workload, "initial": initial, "started_wall_seconds": started}


def finalize_manifest(manifest: dict, duration_seconds: float, report_dir: str = "reports/experiments") -> dict:
    manifest["actual_duration_seconds"] = duration_seconds
    manifest["final"] = {"cpu_percent": psutil.cpu_percent(interval=None), "memory_available_bytes": psutil.virtual_memory().available, "swap_used_bytes": psutil.swap_memory().used}
    destination = Path(report_dir)
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{manifest['experiment_id']}.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest["report_path"] = str(path)
    return manifest
