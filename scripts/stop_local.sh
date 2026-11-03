#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

WITH_KAFKA=0
for arg in "$@"; do
  case "$arg" in
    --with-kafka) WITH_KAFKA=1 ;;
    --help|-h) echo "Usage: scripts/stop_local.sh [--with-kafka]"; exit 0 ;;
    *) echo "Unknown argument: $arg" >&2; exit 2 ;;
  esac
done

for name in collector dashboard api; do
  pid_file="runtime/$name.pid"
  if [[ -f "$pid_file" ]]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 40); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.1
      done
      if kill -0 "$pid" 2>/dev/null; then
        kill -KILL "$pid" 2>/dev/null || true
      fi
    fi
    rm -f "$pid_file"
  fi
done

if [[ "$WITH_KAFKA" -eq 1 ]]; then
  docker compose stop kafka >/dev/null 2>&1 || true
fi

echo "SENTINEL local deployment stopped"
