#!/usr/bin/env bash
# Starts the API server and the arq worker together.
# Both run in the foreground; Ctrl-C stops both.

set -euo pipefail

cd "$(dirname "$0")"

pids=()
cleanup() {
    echo
    echo "[dev] shutting down..."
    for pid in "${pids[@]}"; do
        kill "$pid" 2>/dev/null || true
    done
    wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "[dev] starting arq worker..."
uv run arq app.ocr.worker.WorkerSettings 2>&1 | sed 's/^/[worker] /' &
pids+=($!)

echo "[dev] starting fastapi..."
uv run fastapi dev main.py 2>&1 | sed 's/^/[api]    /' &
pids+=($!)

wait -n
exit $?
