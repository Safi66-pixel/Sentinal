# Phase 1 — Linux Telemetry Collector

## Objective

Collect CPU, memory, swap, disk, network, process, uptime, and collector-overhead data from the local Ubuntu host without changing host state.

## Files

- `collector/config.py`: validated collector configuration.
- `collector/net.py`: successive-network-counter rate calculator.
- `collector/schema.py`: schema version 1.0 validation.
- `collector/telemetry.py`: `psutil` collection, safe process handling, log collection helper, JSON Lines output, signal shutdown.
- `scripts/run_collector.py`: executable entry point.
- `tests/unit/`: deterministic unit tests and a live local `psutil` fixture.

## Run

```bash
source .venv/bin/activate
python scripts/run_collector.py --interval 0.5 --output data/system_metrics.jsonl --log-output data/system_logs.jsonl --process-limit 10
```

Stop with `Ctrl+C`, or send `SIGTERM` to the process.

## Verify

```bash
python -m pytest tests/unit -q
```

## Measured Acceptance Run

A five-event live run at 0.5-second intervals produced:

- 5 JSON Lines events
- 0 schema validation errors
- Host ID: `safiullah-Modern-14-C11M`
- Median collector collection wall time: approximately 145 ms
- CPU measurements: 25%–90% during this short run

These observations are host-specific smoke-test results, not benchmarks or production-performance claims.

## Safe Limitations

- Network rates require a previous observation; the first event reports 0 bytes/second.
- Process names or statistics may disappear between discovery and read; those processes are skipped.
- System-log collection reads a bounded recent journal sample and never changes system configuration.
- The collector does not terminate, modify, or enforce policy on processes.
- The live CPU measurement can vary substantially across short runs.
