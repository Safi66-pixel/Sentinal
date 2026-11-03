# Phases 8–9 — API and Dashboard

## API

Run only after the collector has produced at least one metrics line:

```bash
python scripts/run_api.py --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for local OpenAPI documentation.

## Dashboard

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

The API and dashboard bind to localhost. No public administrative interface is exposed.

## Tests

```bash
python -m pytest tests/unit/test_api_helpers.py tests/integration/test_api.py -q
```
