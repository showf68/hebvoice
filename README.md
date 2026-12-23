<h1 align="center">HebVoice: a Hebrew speech server built on BlueTTS</h1>

> [!IMPORTANT]
> ## The voice you hear is BlueTTS, by Maxim Melichov
> **HebVoice is not a new speech model. All the speech is produced by [BlueTTS / BlueV3](https://github.com/maxmelichov/BlueTTS), created by [Maxim Melichov](https://github.com/maxmelichov).**
> The speech model, the built-in voices and the original Hebrew G2P (RenikudPlus) are his work. HebVoice only packages them as a ready-to-run server for Hebrew telephony.
> It is an independent project, not an official BlueTTS release.
>
> **[⭐ Star BlueTTS on GitHub](https://github.com/maxmelichov/BlueTTS)** · **[Try it at bluetts.com](https://bluetts.com)** · **[BlueV3 model on Hugging Face](https://huggingface.co/notmax123/BlueV3-onnx)**

| Part | Who made it |
|---|---|
| Speech model (BlueV3) and its runtime | **[BlueTTS](https://github.com/maxmelichov/BlueTTS), Maxim Melichov** (MIT) |
| Built-in voices that ours are mixed from | **BlueTTS**, from LibriTTS-R speakers (CC BY 4.0) |
| Hebrew G2P base model (RenikudPlus) | **[Maxim Melichov](https://huggingface.co/notmax123/RenikudPlus)** (Apache-2.0) |
| KolAI-Nikud | Our fine-tuning of RenikudPlus (Apache-2.0) |
| HTTP server, Docker image, abbreviations, handling of written niqqud, 8 kHz phone audio, 12 voice mixes | HebVoice (MIT) |

<p align="center">
  <img src="assets/banner.jpg" alt="HebVoice + KolAI-Nikud — Hebrew TTS & Nikud on your own GPU" width="100%">
</p>

<p align="center">
About 40× real-time on GPU (~110 ms per sentence), WAV 44.1 kHz and lossless FLAC 8 kHz for telephony, plus a standalone <code>/nikud</code> API.
</p>

<p align="center">
  <a href="https://colab.research.google.com/github/showf68/hebvoice/blob/main/colab/HebVoice_demo.ipynb"><img alt="Try it free in Google Colab" src="https://img.shields.io/badge/Try_it_free-Colab-8a6a24?style=for-the-badge&logo=googlecolab&logoColor=white&labelColor=0b1f3a"></a>
  <a href="README.he.md"><img alt="Full guide in Hebrew" src="https://img.shields.io/badge/Guide-Hebrew-8a6a24?style=for-the-badge&labelColor=0b1f3a"></a>
  <a href="https://huggingface.co/kolai-he/KolAI-Nikud"><img alt="KolAI-Nikud on Hugging Face" src="https://img.shields.io/badge/KolAI--Nikud-HuggingFace-8a6a24?style=for-the-badge&labelColor=0b1f3a"></a>
</p>

<p align="center">
  <a href="https://huggingface.co/kolai-he/KolAI-Nikud">KolAI-Nikud</a> ·
  <a href="https://github.com/maxmelichov/BlueTTS"><b>BlueTTS (the speech model)</b></a> ·
  <a href="https://huggingface.co/showf/hebvoice">12 voice mixes</a> ·
  <a href="BENCHMARKS.md">Benchmarks</a> ·
  <a href="https://showf68.github.io/">Hebrew AI Models Portal</a> ·
  <a href="https://github.com/showf68/hebvoice/pkgs/container/hebvoice">Docker image</a> ·
  <a href="LICENSE">MIT</a>
</p>

## Start here: what do you want to do?

| I want to... | How (cost, time) |
|---|---|
| **Read it in Hebrew**, step by step | [מדריך מלא בעברית](README.he.md) |
| **Try it free right now** (type Hebrew, hear all 12+ voices) | [Free Colab demo](https://colab.research.google.com/github/showf68/hebvoice/blob/main/colab/HebVoice_demo.ipynb) → *Runtime → Run all* (free, ~2 min) |
| **Run it on my own GPU** (NVIDIA ≥ 8 GB VRAM) | One `docker run` command below (~3 min) |
| **Use only KolAI-Nikud (Nikud/G2P)** in Python | `hf download kolai-he/KolAI-Nikud` — drop-in replacement for `RenikudPlus` (FP16 & INT8) |
| **Let an AI agent deploy it for me** | Paste [PROMPT_AGENT.md](PROMPT_AGENT.md) into Claude or ChatGPT |

## Quick start (Docker GPU)

```bash
docker run -d --name hebvoice --gpus all --restart unless-stopped \
  -p 8000:8000 \
  -e HEBVOICE_AUTH_TOKEN="$(openssl rand -hex 32)" \
  ghcr.io/showf68/hebvoice:latest
```

Check health (public, no GPU inference):
```bash
curl -s http://localhost:8000/health
```

Generate Hebrew speech (`POST /tts`):
```bash
curl -s -H "Authorization: Bearer $HEBVOICE_AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"הלכתי לספר וקראתי ספר חדש ומרתק בזמן שחיכיתי.","voice":"jonathan_pro_dp","format":"wav"}' \
  http://localhost:8000/tts -o sample.wav
```

Get exact Hebrew IPA phonemes (`POST /nikud`):
```bash
curl -s -H "Authorization: Bearer $HEBVOICE_AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"מותר לברך שהכל נהיה בדברו על מים בשבת וביום טוב."}' \
  http://localhost:8000/nikud
```

## Benchmarks — KolAI-Nikud v10c (Apache-2.0)

Evaluated on 4 held-out benchmarks (same runtime, same scorer, zero benchmark sentence in training). The model is trained on public Hebrew text **plus private telephony sentences; that data is not released**:

| Model | MILIM-Bench (1,653) ↑ | held-out `gt.tsv` PER / WER ↓ | Telephony + halakha holdout (200) WER ↓ | Ear Traps (48) WER ↓ | Critical phrases ↑ |
|---|---:|---:|---:|---:|---:|
| `RenikudPlus` (official ONNX) | 71.6% | 2.14 / 10.20% | 18.16% | 12.92% | 3 / 10 |
| `hebnikud-v9` (previous default) | 73.4% | 2.09 / 9.97% | 12.45% | 7.43% | 10 / 10 |
| **`KolAI-Nikud` v10c (ours)** | **73.1%** | 2.19 / 10.51% | **9.22%** | **4.42%** | 9 / 10 |

On MILIM-Bench v10c is within 0.3 pt of v9; on telephony-style Hebrew it cuts word errors by about a quarter against v9. The held-out sentence set is slightly worse than v9 (a real trade-off). Full card: [kolai-he/KolAI-Nikud](https://huggingface.co/kolai-he/KolAI-Nikud).

## 12 voice mixes made from the BlueTTS voices

The 12 files in `voices/` (`jonathan_pro_dp`, `jonathan_warm`, `jonathan_radio`, `jonathan_calme`, `daniel_pro`, `david_profond`, `ariel_dynamique`, `michael_narrateur`, `noa_douce`, `maya_studio`, `shira_claire`, `tamar_pro`) are **mixes of the built-in BlueV3 voices** (style vectors) made by Maxim Melichov. We did not record or clone anyone to make them. The built-in voices themselves come from speakers of the [LibriTTS-R](https://www.openslr.org/141/) corpus (Koizumi et al., 2023, CC BY 4.0): keep that attribution if you reuse them.

Default production profile: `voice=jonathan_pro_dp`, `steps=16`, `cfg_scale=3.5`, `pace_blend=0.15`, clarity EQ (`-3 dB @ 300 Hz`, `+5 dB @ 2800 Hz`), RMS normalization, and 28-bit SoXR resampling for lossless 8 kHz FLAC telephony output (~46 KB/sentence).

## Security, credits & licenses
- **Auth required**: `/tts` and `/nikud` require `Authorization: Bearer <HEBVOICE_AUTH_TOKEN>` (HTTP 401 without it). Terminate TLS in front of port 8000 for public internet exposure.
- **Speech model and runtime**: [BlueTTS / BlueV3](https://github.com/maxmelichov/BlueTTS) by Maxim Melichov, **MIT**.
- **Base G2P**: [RenikudPlus](https://huggingface.co/notmax123/RenikudPlus) by Maxim Melichov, **Apache-2.0**. `KolAI-Nikud` is fine-tuned from it, **Apache-2.0**.
- **Voices**: mixes of BlueV3 voices, themselves from LibriTTS-R speakers, **CC BY 4.0**.
- **HebVoice server code**: **MIT** (`LICENSE`). Full third-party notices: [NOTICE.md](NOTICE.md).

*Disclosure: Vast.ai links in our guides may include a referral code (`ref_id=622795`) at no extra cost to you.*
