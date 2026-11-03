#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

printf '%-12s %-6s %s\n' SERVICE PID STATUS
for name in api collector dashboard; do
  pid_file="runtime/$name.pid"
  if [[ -f "$pid_file" ]]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      printf '%-12s %-6s running\n' "$name" "$pid"
    else
      printf '%-12s %-6s stopped\n' "$name" "$pid"
    fi
  else
    printf '%-12s %-6s stopped\n' "$name" -
  fi
done

if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
  echo "API health: OK $(curl -fsS http://127.0.0.1:8000/health)"
else
  echo "API health: unavailable"
fi
if curl -fsS http://127.0.0.1:8501/_stcore/health >/dev/null 2>&1; then
  echo "Dashboard health: OK"
else
  echo "Dashboard health: unavailable"
fi

docker compose ps 2>/dev/null || true
