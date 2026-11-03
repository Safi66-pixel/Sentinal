# Event Schemas

Phase 1 currently uses Python validation functions in `collector/schema.py` rather than a separate schema-registry service. Phase 2 validates before Kafka production and after consumption. The schema version is `1.0`. Kafka producers must use an existing `event_id` for idempotent application-level deduplication.

Generated and log files contain host-specific data and must not be committed.
