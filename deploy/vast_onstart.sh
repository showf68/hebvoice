#!/bin/bash
# HebVoice one-click start on Vast.ai or Docker.
set -uo pipefail
[ "${HEBVOICE_FOREGROUND:-0}" = "1" ] || exec >> /root/hebvoice-onstart.log 2>&1
echo "=== $(date -u +%FT%TZ) HebVoice onstart ==="

_fg="${HEBVOICE_FOREGROUND:-0}"
if [ -f /etc/environment ]; then set -a; . /etc/environment; set +a; fi
HEBVOICE_FOREGROUND="$_fg"

export HEBVOICE_ROOT="${HEBVOICE_ROOT:-/opt/hebvoice}"
export HEBVOICE_NIKUD_PATH="${HEBVOICE_NIKUD_PATH:-$HEBVOICE_ROOT/models/kolai-nikud-v10c-fp16.onnx}"
export HEBVOICE_VOICE="${HEBVOICE_VOICE:-jonathan_pro_dp}"
export HEBVOICE_STEPS="${HEBVOICE_STEPS:-16}"
export HEBVOICE_CFG_SCALE="${HEBVOICE_CFG_SCALE:-3.5}"
export HEBVOICE_PACE_BLEND="${HEBVOICE_PACE_BLEND:-0.15}"
export HEBVOICE_HOST="${HEBVOICE_HOST:-0.0.0.0}"
export HEBVOICE_PORT="${HEBVOICE_PORT:-8000}"

if [ -z "${HEBVOICE_AUTH_TOKEN:-}" ]; then
  if [ -s /root/HEBVOICE_AUTH_TOKEN.txt ]; then
    HEBVOICE_AUTH_TOKEN="$(cat /root/HEBVOICE_AUTH_TOKEN.txt)"
  else
    HEBVOICE_AUTH_TOKEN="$(openssl rand -hex 32)"
    umask 077; printf '%s' "$HEBVOICE_AUTH_TOKEN" > /root/HEBVOICE_AUTH_TOKEN.txt
    echo "new token written to /root/HEBVOICE_AUTH_TOKEN.txt"
    [ "${HEBVOICE_FOREGROUND:-0}" = "1" ] && echo "HEBVOICE_AUTH_TOKEN=${HEBVOICE_AUTH_TOKEN}"
  fi
fi
export HEBVOICE_AUTH_TOKEN

pkill -f "[r]un_forever.sh" 2>/dev/null || true
pkill -f "[h]ebvoice_server:app" 2>/dev/null || true
for _ in $(seq 15); do pgrep -f "[h]ebvoice_server:app" >/dev/null || break; sleep 1; done
sleep 1

if [ "${HEBVOICE_FOREGROUND:-0}" = "1" ]; then
  echo "HebVoice starting on ${HEBVOICE_HOST}:${HEBVOICE_PORT}"
  exec bash "$HEBVOICE_ROOT/run_forever.sh"
fi
nohup bash "$HEBVOICE_ROOT/run_forever.sh" >> /root/hebvoice-server.log 2>&1 &
echo "HebVoice starting on ${HEBVOICE_HOST}:${HEBVOICE_PORT}"
