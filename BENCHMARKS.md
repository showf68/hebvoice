# KolAI-Nikud & HebVoice Benchmarks

Measured on December 17–18, 2026 on NVIDIA RTX 3090 (24 GB) and RTX 3060 (12 GB). Zero benchmark sentences appeared in training. `KolAI-Nikud` v10c is trained on public Hebrew text **plus private telephony sentences (not released)**.

## 1. KolAI-Nikud (Hebrew G2P / Nikud) vs RenikudPlus

All models evaluated with the exact same decoder, normalization, and official `renikud/MILIM-Bench` (`data/gold.tsv`, 1,653 target words across 11 categories) + `gt.tsv` (250 sentences) + domain holdout sets:

| Model | `MILIM-Bench` (1,653) ↑ | `gt.tsv` PER ↓ | `gt.tsv` WER ↓ | `gt.tsv` Exact ↑ | Telephony + halakha holdout (200) WER ↓ | Ear Traps (48) WER ↓ | Critical phrases (10) ↑ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `notmax123/RenikudPlus` (official ONNX) | 71.63% | 2.14% | 10.20% | 30.0% | 18.16% | 12.92% | 3 / 10 |
| `showf/hebnikud-v9` (previous default) | 73.38% | 2.09% | 9.97% | 30.8% | 12.45% | 7.43% | 10 / 10 |
| **`kolai-he/KolAI-Nikud`** v10c FP16 (Apache-2.0) | **73.08%** | 2.19% | 10.51% | 29.6% | **9.22%** | **4.42%** | 9 / 10 |
| `kolai-he/KolAI-Nikud` v10c INT8 (CPU) | 73.08% | 2.25% | 10.63% | 30.4% | 9.10% | 4.60% | 9 / 10 |

(All rows: same runtime, same scorer, same machine, 18-19 Dec 2026. The 200-sentence and 48-sentence sets are private evaluation sets.)

### Key points
- **Telephony-style Hebrew**: word errors on the 200-sentence telephony/halakha holdout drop from 12.45% (v9) to 9.22% (-26%) and from 18.16% (RenikudPlus) to 9.22% (-49%); on hard everyday homograph and ear-trap sentences from 7.43% to 4.42% (-40% vs v9).
- **Honest trade-off**: on the public `MILIM-Bench` v10c is 0.3 pt below v9 in this runtime (73.08% vs 73.38%) and on the held-out `gt.tsv` sentences slightly worse (WER 10.51% vs 9.97%). One deliberately ambiguous critical phrase (`ספר` as barber vs book in the same sentence) is still wrong.
- **Drop-in ONNX compatibility**: keeps the exact 4-input signature (`input_ids`, `attention_mask`, `speaker`, `target_speaker`) of `RenikudPlus`.
- **Two ready-to-use weights**:
  - `kolai-nikud-v10c-fp16.onnx` (~619 MB, CUDA GPU, ~8–11 ms/sentence)
  - `kolai-nikud-v10c-int8.onnx` (~312 MB, lightweight CPU)

## 2. HebVoice TTS (BlueV3 + Jonathan Pro DP + 12 voice mixes)

| Metric | Measured value |
|---|---|
| Hardware tested | RTX 3060 12 GB (prod) & RTX 3090 24 GB |
| Default settings | `steps=16`, `cfg_scale=3.5`, `pace_blend=0.15`, `voice=jonathan_pro_dp` |
| Inference latency (4.5s sentence) | **106–111 ms** on CUDA (~40× real-time) |
| VRAM footprint (BlueV3 + KolAI-Nikud FP16) | **~4.2–4.7 GB** (fits easily on any 8–12 GB GPU) |
| Telephony FLAC 8 kHz bandwidth | **~46 KB/sentence** (8.4×–12.5× smaller than 44.1 kHz WAV, lossless 16-bit PCM after 28-bit SoXR anti-aliasing) |
