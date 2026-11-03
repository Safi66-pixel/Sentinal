# Phase 10 — Controlled Operating-System Experiments

## Safe Bounds

- CPU contention: 1–2 worker processes only.
- Memory pressure: 1–256 MiB only.
- Stop processes by sending `Ctrl+C` or `SIGTERM`.
- No process termination policy is automatic.
- No filesystem exhaustion or kernel setting is permitted.

## Run

```bash
python scripts/run_cpu_experiment.py --seconds 5 --workers 1
python scripts/run_memory_experiment.py --seconds 5 --mb 64
python scripts/benchmark.py --events 10000 --output reports/benchmark.json
```

For every run, record initial and final conditions, duration, CPU, memory, throughput, latency, recovery, integrity, and limitations. Synthetic benchmark output is not a production throughput claim.
