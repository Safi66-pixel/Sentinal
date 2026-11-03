# SENTINEL

SENTINEL is a resource-conscious, local-first Linux monitoring and anomaly-detection platform. It collects host telemetry, ingests events through Kafka when available, provides a bounded batch fallback, extracts features, trains CPU-only models, and exposes alerts through a FastAPI service and Streamlit dashboard.

## Safety and scope

- Read-only telemetry collection; no process termination or host configuration changes.
- Localhost-first services and a single Kafka development broker.
- CPU-only classical and PyTorch model training.
- Synthetic labels are used only for explicitly injected resource spikes.
- Reconstruction scores are thresholds, not probabilities.

## Requirements

- Linux
- Python 3.12
- 4 GB RAM minimum for unit validation; Kafka/Spark require additional memory
- Docker and Compose for Kafka integration
- Java 17 for supported PySpark execution (Java 11 may run some batch workloads but is not a supported Spark baseline)

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
mkdir -p data reports models/artifacts checkpoints logs
```

## Local deployment

```bash
make local-up-reset
make local-status
make local-logs
```

Open the dashboard at http://127.0.0.1:8501 and the API documentation at http://127.0.0.1:8000/docs. Stop the deployment with `make local-down`. See [local deployment instructions](docs/local-deployment.md).

## Validation

```bash
python -m compileall -q collector ingestion processing storage models alerting api dashboard experiments scripts tests
python -m pytest tests -q
```

## Common workflows

Collect telemetry:

```bash
python scripts/run_collector.py --interval 1 --output data/system_metrics.jsonl --process-limit 10
```

Generate deterministic synthetic metrics and train models:

```bash
python scripts/generate_synthetic_metrics.py --rows 300 --output data/synthetic_metrics.jsonl --seed 42
python scripts/train_classical_models.py --input data/synthetic_metrics.jsonl --output models/artifacts
python scripts/run_training.py --input data/synthetic_metrics.jsonl --output models/artifacts
```

Run a lightweight benchmark and bounded experiments:

```bash
python scripts/benchmark.py --events 10000 --output reports/benchmark.json
python scripts/run_cpu_experiment.py --seconds 5 --workers 1
python scripts/run_memory_experiment.py --seconds 5 --mb 64
```

Start the API:

```bash
python scripts/run_api.py --host 127.0.0.1 --port 8000
```

In another terminal, start the dashboard:

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

## Documentation

- [Environment and Phase 0](docs/environment-phase0.md)
- [Telemetry](docs/phase1.md)
- [Kafka ingestion](docs/phase2.md)
- [Batch processing and storage](docs/phase3.md)
- [Spark processing](docs/phase4-5.md)
- [Features and models](docs/phase6-7.md)
- [Alerts and API](docs/phase8-9.md)
- [Dashboard, experiments, and release](docs/phase10.md)
- [API contract](docs/api.md)
- [Model card](docs/model-card.md)
- [Final release notes](docs/phase11-12.md)

## Current integration status

- Kafka unit and Docker configuration validation is available; live broker integration must be rerun with host memory headroom and is currently unverified on this host.
- PySpark execution requires Java 17; Java 17 installation remains blocked without administrator authentication.
- The complete local test suite passes in this environment; infrastructure-specific tests are skipped or mocked where live dependencies are unavailable.

## License

MIT License. See [LICENSE](LICENSE).
