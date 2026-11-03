import api.main as api_main


def test_read_jsonl_missing(tmp_path):
    assert api_main.read_jsonl(tmp_path / "missing.jsonl") == []
