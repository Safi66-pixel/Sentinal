#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

WITH_KAFKA=0
RESET_DATA=0
for arg in "$@"; do
  case "$arg" in
    --with-kafka) WITH_KAFKA=1 ;;
    --reset-data) RESET_DATA=1 ;;
    --help|-h)
      echo "Usage: scripts/start_local.sh [--with-kafka] [--reset-data]"
      exit 0 ;;
    *) echo "Unknown argument: $arg" >&2; exit 2 ;;
  esac
done

mkdir -p runtime logs data reports models/artifacts checkpoints

is_running() {
  local pid_file="$1"
  [[ -f "$pid_file" ]] || return 1
  local pid
  pid="$(cat "$pid_file")"
  kill -0 "$pid" 2>/dev/null
}

for pid_file in runtime/api.pid runtime/dashboard.pid runtime/collector.pid; do
  if is_running "$pid_file"; then
    echo "SENTINEL appears to be running: $pid_file"
    exit 1
  fi
  rm -f "$pid_file"
done

if [[ "$RESET_DATA" -eq 1 ]]; then
  rm -f data/system_metrics.jsonl data/system_logs.jsonl data/alerts.jsonl data/kafka_events.jsonl
  echo "Reset deployment data files"
fi

if [[ "$WITH_KAFKA" -eq 1 ]]; then
  echo "Starting localhost Kafka (single broker)..."
  docker compose up -d kafka
fi

.venv/bin/python scripts/run_api.py --host 127.0.0.1 --port 8000 >runtime/api.log 2>&1 &
echo $! >runtime/api.pid

for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done
if ! curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
  echo "API failed to start. See runtime/api.log"
  exit 1
fi

.venv/bin/python scripts/run_collector.py \
  --interval 1.0 \
  --output data/system_metrics.jsonl \
  --log-output data/system_logs.jsonl \
  --process-limit 20 \
  --top-process-metric cpu \
  --log-file logs/collector.log >runtime/collector.log 2>&1 &
echo $! >runtime/collector.pid

.venv/bin/streamlit run dashboard/app.py \
  --server.headless true \
  --server.address 127.0.0.1 \
  --server.port 8501 \
  --browser.gatherUsageStats false >runtime/dashboard.log 2>&1 &
echo $! >runtime/dashboard.pid

for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8501/_stcore/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done

cat <<EOF
SENTINEL local deployment started
Dashboard: http://127.0.0.1:8501
API:       http://127.0.0.1:8000
API docs:  http://127.0.0.1:8000/docs
Health:    http://127.0.0.1:8000/health
EOF
