# Phases 4–5 — Structured Streaming and Feature Storage

## Streaming Implementation

The Spark Structured Streaming module reads `system-metrics`, validates `event_id` and `event_type`, decodes JSON, removes duplicates within the micro-batch, and writes configurable window aggregates to Parquet. Checkpoint output is separate from data output for restart recovery.

## Features

The feature pipeline performs chronological sorting, numeric cleaning, duplicate removal, rolling means, network totals, and process-count change. Preprocessing must fit only on training data when model training begins.

## Acceptance Gate

Streaming execution requires a running Kafka broker and Java 17. The implementation is complete as code but cannot be live-tested until host resources and the Java prerequisite permit it.
