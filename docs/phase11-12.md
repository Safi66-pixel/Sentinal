# Phases 11–12 — Validation and Release

## Test Suites

```bash
python -m pytest tests/unit -q
python -m pytest tests/integration -q
python scripts/benchmark.py --events 10000 --output reports/benchmark.json
```

`tests/integration` tests real application interfaces where possible and skips unavailable external infrastructure explicitly. Kafka/Spark real integration must be run separately when Java 17, memory headroom, and the stopped broker are available.

## Security and Operations

- Bind Kafka, FastAPI, Streamlit, and Docker infrastructure to localhost by default.
- Never expose Docker control or Kafka listeners publicly.
- Never collect credentials or unnecessary personal telemetry.
- The application is read-only with respect to host process state.
- Alert acknowledgement is the only default administrative mutation.

## Release Gate

A release is complete only when unit tests pass, integrations are labeled mocked/real/skipped accurately, infrastructure resource limits are documented, benchmark hardware/workload/test duration are recorded, and unresolved Java/Kafka blockers are listed rather than hidden.
