#!/bin/bash
set -euo pipefail
ROOT="${HEBVOICE_ROOT:-/opt/hebvoice}"
export LD_LIBRARY_PATH="/usr/local/nvidia/lib64:/usr/local/nvidia/lib:/usr/local/cuda/lib64:/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
cd "$ROOT"
exec "$ROOT/venv/bin/python" -m uvicorn hebvoice_server:app \
  --host "${HEBVOICE_HOST:-0.0.0.0}" \
  --port "${HEBVOICE_PORT:-8000}" \
  --workers 1 \
  --log-level info
