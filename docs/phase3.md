# Phase 3 — Batch Processing and Parquet Storage

## Implementation

The batch path reads JSON Lines incrementally, counts invalid and duplicate records, deduplicates by `event_id`, builds configurable time windows, and writes aggregated datasets to local Parquet files. A PySpark implementation is included for the full JVM deployment, with local mode limited to two threads and 512 MiB driver memory.

## Host Gate

Spark 4 execution requires Java 17 or newer. Java 17 could not be installed in this session because passwordless administrator access was unavailable. Java 11 is present but is not used as the runtime for Spark 4 validation.

## Run the resource-light batch path

```bash
python scripts/run_batch.py --input data/system_metrics.jsonl --output data/parquet/system_metrics --window-seconds 60
```

## Tests

```bash
python -m pytest tests/unit/test_batch_processing.py -q
```

## Limitations

The pandas path proves validation, deduplication, aggregation, throughput accounting, and Parquet round trips. It is not a distributed Spark benchmark. No industrial-scale throughput claim is made.
