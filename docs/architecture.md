# SENTINEL: Distributed System Monitoring Platform
## Architecture Document (Resource-Adapted for 8GB RAM)

# Project Overview
SENTINEL is a distributed system monitoring and intelligent anomaly detection platform designed to run as a single-node logical distributed system on a developer laptop with 8 GB RAM. It demonstrates OS-level knowledge through controlled stress experiments while providing actionable monitoring insights through a professional dashboard.

# Logical Distribution vs Physical Distribution

## Key Distinction
- Physical Distribution: Multiple physical machines/VMs running separate services (Kafka broker, Spark workers, API server, Dashboard). Requires network configuration, multiple IPs, cluster coordination.
- Logical Distribution: Modular services running on localhost, each in its own Docker container with resource isolation. Services communicate via localhost networking. This is the academically defensible approach for an FYP conducted on a single laptop.
## SENTINEL's Logical Cluster Topology
- localhost:9092 -> Kafka Broker (1 container, 768m heap)
- localhost:8000 -> FastAPI Backend (1 container, 256m memory)
- localhost:8501 -> Streamlit Dashboard (1 container, 384m memory)
- localhost:8080 -> Spark UI (optional, disabled in dev mode)

All services bind to 127.0.0.1 only. Inter-service communication uses Docker bridge networking on the same host. This provides the appears-like distribution required for the FYP while respecting hardware limits.

# Resource Budgets

## Development Mode (Lightweight)
| Service | CPU Cores | Memory | Docker Config |
|---------|-----------|--------|---------------|
| Kafka Broker | 1.0 | 768 MB | mem_limit: 768m, cpus: 1.0, serial GC |
| FastAPI + API | 0.25 | 256 MB | ulimit for file descriptors |
| Streamlit Dashboard | 0.25 | 384 MB | --memory 384m if using docker |
| Collector Process | 0.1 | 128 MB | Native psutil process |
| **Total** | ~1.85 cores | ~1.55 GB | Within 4-core/8GB limits |

## Full System Mode
| Service | CPU Cores | Memory | Notes |
|---------|-----------|--------|-------|
| Kafka Broker | 1.0 | 768 MB | Same as dev, all topics active |
| FastAPI + API | 0.35 | 384 MB | Rate limiting, pagination |
| Streamlit Dashboard | 0.35 | 512 MB | Real-time updates every 3s |
| Spark Driver | 0.5 | 512 MB | local[1], micro-batching |
| **Total** | ~2.25 cores | ~2.2 GB | Operational peak |

# Communication Protocols

## Kafka Topics (4 topics, not 5 for resource efficiency)
| Topic | Key | Partition Strategy | Retention |
|-------|-----|-------------------|-----------|
| system-metrics | event_id (string) | 1 partition (single node) | 24 hours |
| system-logs | event_id (string) | 1 partition | 24 hours |
| process-events | pid (string) | 1 partition | 24 hours |
| anomaly-alerts | alert_id (string) | 1 partition | 48 hours (manual ack) |

## API Endpoints (FastAPI)
| Endpoint | Method | Description | Pagination |
|----------|--------|-------------|------------|
| /metrics | GET | Current system metrics | limit, offset |
| /metrics/historical | GET | Historical metrics from Parquet | limit, offset, date_range |
| /alerts | GET | Alert history | limit, offset, status |
| /alerts/{alert_id} | GET | Specific alert details | N/A |
| /alerts/acknowledge | POST | Acknowledge alert | alert_id in body |
| /model/status | GET | Model training status | N/A |
| /pipeline/status | GET | Pipeline component status | N/A |
| /health | GET | System health check | N/A |

## Streamlit Dashboard Panels
| Panel | Data Source | Update Frequency |
|-------|-------------|-----------------|
| System Overview | API /pipeline/status | On demand / 3s debounce |
| Live CPU/RAM | Collector JSONL (tail) | 3s |
| Disk I/O | psutil.disk_usage() | 3s |
| Network Activity | psutil.net_io_counters() | 3s |
| Process Monitoring | Collector top_processes | 3s |
| Historical Charts | API /metrics/historical | On demand |
| Anomaly Detection Results | API /alerts | On demand |
| Model Comparison | Models/artifacts | On startup |
| Alert History | API /alerts | On demand |

# Error Handling Strategy

### Collector Errors
- Signal handling: SIGINT/SIGTERM -> graceful shutdown, flush data
- Missing metrics: psutil raises NoSuchProcess/AccessDenied -> skip, continue
- Output path full: Atomic write with rename, rotate to new file
- Excessive interval: Config validation, min interval = 0.5s

### Kafka Errors
- Producer delivery failure: Retry count (3), backoff (250ms), DLQ topic
- Consumer deserialization failure: Dead-letter with raw preview
- Offset management: Manual commit after successful processing
- Group rebalancing: enable.auto.commit: false, explicit commit

### Spark Errors
- Out-of-memory: Increase spark.sql.shuffle.partitions, reduce parallelism
- Schema parsing: PERMISSIVE mode, log invalid records, continue processing
- Data skew: Coalesce before write, bucket partitioning for hot keys

### Model Errors
- Untrained model: FastAPI /model/status returns not_trained
- Input dimension mismatch: Preprocessing scales to training features
- Inference timeout: Isolation Forest < 5ms, Autoencoder < 300ms (CPU bounds)

# Security Configuration

### Environment Variables (.env.example)
SENTINEL_INTERVAL_SECONDS=1.0
SENTINEL_OUTPUT_PATH=data/system_metrics.jsonl
SENTINEL_LOG_OUTPUT_PATH=data/system_logs.jsonl
SENTINEL_PROCESS_LIMIT=10
SENTINEL_TOP_PROCESS_METRIC=cpu
SENTINEL_KAFKA_BOOTSTRAP_SERVERS=localhost:9092
SENTINEL_KAFKA_GROUP_ID=sentinel-dev
SENTINEL_KAFKA_RETRY_COUNT=3
# No hardcoded secrets - all configuration via environment

### Docker Security
- Kafka: No authentication in development mode (localhost only)
- FastAPI: CORS limited to 127.0.0.1:8501 and localhost:8501
- Streamlit: No external access (bound to 127.0.0.1 only)
- File permissions: data/ directory readable by owner only

# Failure Modes & Recovery

| Failure | Detection | Recovery |
|---------|-----------|----------|
| Collector crash | PID file absence + process check | restart_local.sh respawns collector |
| Kafka broker down | Docker healthcheck + producer timeout | docker compose restart kafka |
| API memory leak | /health endpoint latency > 5s | stop_local.sh -> start_local.sh |
| Docker OOM kill | Container status = exited | Manual restart, reduce loads |
| Model drift | Validation set F1 decline < 0.85 over 100 events | Retrain classical models script |
| Disk full | JSONL write failure | Rotate to new file, alert via AlertStore |

# FYP-Specific Adaptations

### From Prompt Architecture to Reality
| Prompt Element | Adaptation | Justification |
|----------------|------------|---------------|
| local[2+] Spark | local[1] | 8GB RAM limits executor memory |
| 5 Kafka topics | 4 topics | Removed process-events redundancy for dev mode |
| Continuous streaming | Micro-batching + manual triggers | Prevents OOM during shuffle |
| All 3 models simultaneously | ISO Forest real-time, AE/LSTM batch only | Resource-conscious deployment |
| Dashboard real-time updates | 3-second debounce | Prevents UI freeze under load |
| Multiple physical machines | Docker containers on localhost | Logical distribution = academic honesty |
| Unlimited retention | 24-48 hour Kafka retention | Prevents disk fill on storage |

### Academic Integrity Statement
> SENTINEL demonstrates logical distribution through modular service isolation within a single physical host. Each Docker container provides process isolation, resource limits, and independent failure domains. Inter-service communication occurs via localhost networking with Kafka as the message backbone. This approach satisfies the FYP requirement to explore distributed system concepts while respecting the practical constraint of a developer laptop platform. Physical distribution (multiple hosts) is noted as a future enhancement.
