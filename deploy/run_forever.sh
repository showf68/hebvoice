#!/bin/bash
set -u
ROOT="${HEBVOICE_ROOT:-/opt/hebvoice}"
while true; do
  bash "$ROOT/run_server.sh"
  rc=$?
  echo "[$(date -u +%FT%TZ)] hebvoice_server exited rc=$rc — restarting in 3s"
  sleep 3
done
