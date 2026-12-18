# HebNikud v8 & HebVoice Benchmarks

Measured on December 17–18, 2026 on NVIDIA RTX 3090 (24 GB) and RTX 3060 (12 GB). Zero benchmark sentences appeared in training; zero private customer data was used in `HebNikud v8`.

## 1. HebNikud v8 (Hebrew G2P / Nikud) vs RenikudPlus

All models evaluated with the exact same decoder, normalization, and official `renikud/MILIM-Bench` (`data/gold.tsv`, 1,653 target words across 11 categories) + `gt.tsv` (250 sentences) + domain holdout sets:

| Model | `MILIM-Bench` (1,653) ↑ | `MILIM slang` ↑ | `gt.tsv` PER ↓ | `gt.tsv` WER ↓ | `gt.tsv` Exact ↑ | Torah / Halakha / IVR (186) WER ↓ | Ear Traps (48) WER ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `thewh1teagle/renikud` (base) | 58.0% | 55.0% | 2.93% | 13.67% | 24.4% | 22.49% | 17.70% |
| `notmax123/RenikudPlus` (official ONNX) | 70.9% | 73.5% | 2.14% | 10.20% | 30.0% | 18.16% | 12.92% |
| **`showf/hebnikud-v8`** (Apache-2.0) | **71.8%** | **74.8%** | **2.13%** | **10.05%** | **31.2%** | **15.48%** | **8.85%** |

### Key improvements
- **Drops in every single benchmark simultaneously**: beats `RenikudPlus` on `MILIM-Bench` (+0.9 pt overall, +1.3 pt on `slang`), beats `RenikudPlus` on all 3 `gt.tsv` metrics (PER, WER, Exact Match +1.2 pt), cuts errors by **-15%** on Torah/Halakha/IVR holdout and **-32%** on hard everyday homograph & ear-trap sentences.
- **Drop-in ONNX compatibility**: keeps the exact 4-input signature (`input_ids`, `attention_mask`, `speaker`, `target_speaker`) of `RenikudPlus`.
- **Two ready-to-use weights**:
  - `hebnikud-v8-fp16.onnx` (~612 MB, CUDA GPU, ~8–11 ms/sentence)
  - `hebnikud-v8-int8.onnx` (~310 MB, lightweight CPU)

## 2. HebVoice TTS (BlueV3 + Jonathan Pro DP + 12 MIT Voices)

| Metric | Measured value |
|---|---|
| Hardware tested | RTX 3060 12 GB (prod) & RTX 3090 24 GB |
| Default settings | `steps=16`, `cfg_scale=3.5`, `pace_blend=0.15`, `voice=jonathan_pro_dp` |
| Inference latency (4.5s sentence) | **106–111 ms** on CUDA (~40× real-time) |
| VRAM footprint (BlueV3 + HebNikud v8 FP16) | **~4.2–4.7 GB** (fits easily on any 8–12 GB GPU) |
| Telephony FLAC 8 kHz bandwidth | **~46 KB/sentence** (8.4×–12.5× smaller than 44.1 kHz WAV, lossless 16-bit PCM after 28-bit SoXR anti-aliasing) |
