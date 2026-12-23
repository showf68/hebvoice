#!/bin/bash
# Install HebVoice runtime (BlueTTS V3.0.1 + onnxruntime-gpu + BlueV3-onnx bundle + KolAI-Nikud + 12 BlueV3 voice mixes).
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="${HEBVOICE_ROOT:-/opt/hebvoice}"
NIKUD_REPO="${HEBVOICE_NIKUD_REPO:-kolai-he/KolAI-Nikud}"
NIKUD_FILE="${HEBVOICE_NIKUD_FILE:-kolai-nikud-v10c-fp16.onnx}"
mkdir -p "$ROOT/voices" "$ROOT/models"

# 1. Venv + BlueTTS V3.0.1 (MIT) + FastAPI/uvicorn + onnxruntime-gpu
if [ ! -x "$ROOT/venv/bin/python" ]; then
  uv venv -q --python 3.12 "$ROOT/venv" || python3 -m venv "$ROOT/venv"
fi
PIP="VIRTUAL_ENV=$ROOT/venv uv pip install -q"
if ! command -v uv >/dev/null 2>&1; then
  PIP="$ROOT/venv/bin/pip install -q"
fi

if [ ! -d /tmp/bluetts-src ]; then
  git clone -q --depth 1 --branch V3.0.1 https://github.com/maxmelichov/BlueTTS /tmp/bluetts-src
fi
eval "$PIP fastapi uvicorn[standard] pydantic soundfile numpy huggingface_hub onnxruntime-gpu==1.27.0"
eval "$PIP --no-deps /tmp/bluetts-src"
rm -rf /tmp/bluetts-src

# 2. BlueV3-onnx public bundle (MIT: acoustic ONNX + original voices + polyg2p wheel)
if [ ! -d "$ROOT/bluev3_onnx/onnx" ]; then
  "$ROOT/venv/bin/hf" download notmax123/BlueV3-onnx \
    --include "onnx/*" --include "voices/*" --include "frontend/polyg2p*" \
    --local-dir "$ROOT/bluev3_onnx" >/dev/null
  eval "$PIP --no-deps $ROOT/bluev3_onnx/frontend/polyg2p-*manylinux*x86_64.whl"
  rm -rf "$ROOT/bluev3_onnx/.cache" "$ROOT/bluev3_onnx/frontend/"*.whl
fi

# 3. KolAI-Nikud ONNX FP16 model from Hugging Face
if [ ! -s "$ROOT/models/$NIKUD_FILE" ]; then
  "$ROOT/venv/bin/hf" download "$NIKUD_REPO" "$NIKUD_FILE" --local-dir "$ROOT/models" >/dev/null
  rm -rf "$ROOT/models/.cache"
fi

# 4. Copy server code + 12 mixes of the BlueV3 voices + deploy helpers
cp "$SRC/server/hebvoice_server.py" "$SRC/server/nikud_layer.py" "$SRC/server/he_abbrev.py" "$ROOT/"
cp "$SRC"/voices/*.json "$ROOT/voices/"
cp "$SRC"/deploy/run_server.sh "$SRC"/deploy/run_forever.sh "$SRC"/deploy/vram_guard.sh "$ROOT/"
chmod 0755 "$ROOT/run_server.sh" "$ROOT/run_forever.sh" "$ROOT/vram_guard.sh"
echo "HebVoice installed in $ROOT"
