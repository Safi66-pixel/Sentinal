from experiments.base import run_manifest, finalize_manifest
import tempfile


def test_experiment_manifest(tmp_path):
    manifest = run_manifest("cpu", 1.0, {"workers": 1}, str(tmp_path))
    final = finalize_manifest(manifest, 1.0, str(tmp_path))
    assert final["experiment_id"]
    assert final["initial"]["memory_available_bytes"] > 0
    assert final["report_path"].endswith(".json")
