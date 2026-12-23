# Agent prompt — deploy HebVoice (Hebrew TTS + KolAI-Nikud) on Vast.ai

Paste this file into Claude, ChatGPT, or any coding agent with terminal access.

---

You are helping me deploy **HebVoice**, an open-source Hebrew Text-to-Speech + Nikud/G2P GPU server (`https://github.com/showf68/hebvoice`), powered by **BlueV3** from [BlueTTS](https://github.com/maxmelichov/BlueTTS) by Maxim Melichov (MIT) + **KolAI-Nikud** (`kolai-he/KolAI-Nikud`) + **12 mixes of the BlueV3 voices** (including `jonathan_pro_dp`).

## Your mission
1. **Ask me my budget and expected volume** (or default to 1× RTX 3060 12 GB — ~45–65 $/month on Vast.ai, capable of ~40× real-time synthesis, ~110 ms per sentence).
2. **Option A — One-click Docker on any NVIDIA GPU machine**:
   ```bash
   docker run -d --name hebvoice --gpus all --restart unless-stopped \
     -p 8000:8000 \
     -e HEBVOICE_AUTH_TOKEN="$(openssl rand -hex 32)" \
     ghcr.io/showf68/hebvoice:latest
   ```
3. **Option B — Vast.ai GPU instance**:
   - Rent a verified GPU with ≥ 8 GB VRAM (RTX 3060 / A4000 / 3090 / 4060 Ti), CUDA ≥ 12.4, ≥ 25 GB disk, image `ghcr.io/showf68/hebvoice:latest`, expose port `8000/tcp`.
   - Set env `HEBVOICE_AUTH_TOKEN` to a strong 32-byte random hex secret (never print it publicly).
4. **Verify end-to-end before finishing**:
   - `curl -s http://IP:PORT/health` → must show `"status":"ok"`, `g2p: "kolai-nikud-v10c-fp16.onnx"`, and all 5 providers `"CUDAExecutionProvider"`.
   - Verify unauthenticated `POST /tts` returns `HTTP 401`.
   - Verify authenticated `POST /nikud`:
     ```bash
     curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
       -d '{"text":"הלכתי לספר וקראתי ספר חדש ומרתק."}' \
       http://IP:PORT/nikud
     ```
   - Verify authenticated `POST /tts` produces a valid WAV/FLAC file (`> 5 KB`):
     ```bash
     curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
       -d '{"text":"שלום וברוכים הבאים למערכת ההודעות החדשה.","voice":"jonathan_pro_dp","format":"wav"}' \
       http://IP:PORT/tts -o test.wav
     ```
5. **Security note**: Plain HTTP is only for testing or inside a private tunnel/VPC. For public internet traffic, terminate TLS in front of port 8000 (Caddy / Nginx / Cloudflare Tunnel).
