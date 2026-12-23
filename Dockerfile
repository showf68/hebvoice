# HebVoice ready-made GPU image: BlueV3 from BlueTTS by Maxim Melichov (MIT) + KolAI-Nikud (ONNX FP16) + 12 mixes of the BlueV3 voices.
# Built for one-click Vast.ai deployment and `docker run --gpus all -p 8000:8000 ghcr.io/showf68/hebvoice`.
FROM nvidia/cuda:13.0.3-cudnn-runtime-ubuntu24.04

ENV DEBIAN_FRONTEND=noninteractive PYTHONUTF8=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-venv python3-pip git ffmpeg curl openssl ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && pip3 install --break-system-packages -q uv

ENV HEBVOICE_ROOT=/opt/hebvoice
WORKDIR /opt/hebvoice
COPY . /opt/hebvoice-src

RUN bash /opt/hebvoice-src/deploy/install.sh \
 && touch /opt/hebvoice/.prebuilt \
 && cp /opt/hebvoice-src/deploy/vast_onstart.sh /opt/hebvoice/vast_onstart.sh \
 && rm -rf /root/.cache

EXPOSE 8000
# Set foreground on CMD only (never image ENV) so Vast /etc/environment does not leak token to onstart.log
CMD ["env", "HEBVOICE_FOREGROUND=1", "bash", "/opt/hebvoice/vast_onstart.sh"]
