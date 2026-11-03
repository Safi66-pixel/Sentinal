# Phase 0 — Environment Verification

## Verified Environment

- Ubuntu 7.0 kernel on x86-64
- Intel Core i5-1155G7: 4 cores / 8 logical CPUs
- Approximately 7 GiB RAM, with about 1.4 GiB available at verification
- 4 GiB swap, with approximately 2.6 GiB used
- 362 GiB available storage on `/`
- Docker 29.9.2 and Docker Compose v5.5.1 verified with `hello-world`
- Git 2.53.0
- Intel Iris Xe only; no NVIDIA GPU detected
- OpenJDK 11 installed; OpenJDK 17 remains deferred until PySpark integration
- Python runtime pinned to CPython 3.12.16 through a local `uv` environment

## Resource Policy

Only the collector, a small Python environment, and tests run in Phases 0–1. Kafka, Spark, and deep-learning dependencies are deferred until they are required and sufficient memory is available.
