#!/bin/bash
# Restart HebVoice if free GPU memory drops below VRAM_GUARD_MIN_MIB.
set -u
MIN_MIB="${VRAM_GUARD_MIN_MIB:-1200}"
FREE="$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -n1 | tr -d ' ')"
[ -n "$FREE" ] || exit 0
if [ "$FREE" -lt "$MIN_MIB" ]; then
  echo "[$(date -u +%FT%TZ)] VRAM low (${FREE} MiB < ${MIN_MIB} MiB): restarting hebvoice_server"
  pkill -f "[h]ebvoice_server:app" || true
fi
