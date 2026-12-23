# -*- coding: utf-8 -*-
"""HebVoice — Open-source Hebrew TTS + Nikud/G2P GPU server.

Built on BlueV3 from BlueTTS by Maxim Melichov (MIT) + KolAI-Nikud (ONNX FP16) + 12 mixes of the BlueV3 voices (including Jonathan Pro).
Endpoints:
  - GET  /health  -> status, G2P model, CUDA providers, voices, VRAM
  - GET  /voices  -> list of loaded voice names
  - POST /nikud   -> {"text": "..."} -> {"text": "...", "phonemes": "...", "ms": ...}
  - POST /tts     -> {"text": "...", "voice"?, "speed"?, "seed"?, "sample_rate"?, "format"?} -> WAV/FLAC audio
"""
import hmac
import io
import logging
import os
import re
import shutil
import subprocess
import threading
import time
from collections import deque

import numpy as np
import soundfile as sf
import onnxruntime as ort
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import blue_onnx as B
import he_abbrev
import nikud_layer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger("hebvoice")

ROOT = os.environ.get("HEBVOICE_ROOT", os.environ.get("BLUEV3_ROOT", "/opt/hebvoice"))
BUNDLE = os.environ.get("HEBVOICE_BUNDLE", os.path.join(ROOT, "bluev3_onnx"))
CUSTOM_VOICES_DIR = os.environ.get("HEBVOICE_VOICES_DIR", os.path.join(ROOT, "voices"))
VOICE = os.environ.get("HEBVOICE_VOICE", "jonathan_pro_dp")
TOTAL_STEP = int(os.environ.get("HEBVOICE_STEPS", "16"))
CFG_SCALE = float(os.environ["HEBVOICE_CFG_SCALE"]) if os.environ.get("HEBVOICE_CFG_SCALE", "").strip() else 3.5
PACE_BLEND = float(os.environ["HEBVOICE_PACE_BLEND"]) if os.environ.get("HEBVOICE_PACE_BLEND", "").strip() else 0.15
DEFAULT_SEED = int(os.environ.get("HEBVOICE_SEED", "404"))
GPU_MEM_LIMIT_MIB = int(os.environ.get("HEBVOICE_GPU_MEM_LIMIT_MIB", "4096"))
RENIKUD_PATH = os.environ.get("HEBVOICE_NIKUD_PATH", os.environ.get("BLUEV3_RENIKUD_PATH", "")).strip() or None
AUTH_TOKEN = os.environ.get("HEBVOICE_AUTH_TOKEN", "").strip()
ALLOW_NO_AUTH = os.environ.get("HEBVOICE_ALLOW_NO_AUTH", "0") == "1"


def require_auth(authorization: str | None = Header(default=None)):
    if not AUTH_TOKEN:
        if ALLOW_NO_AUTH:
            return
        raise HTTPException(503, detail="HEBVOICE_AUTH_TOKEN is not configured")
    expected = "Bearer " + AUTH_TOKEN
    if not authorization or not hmac.compare_digest(authorization.strip(), expected):
        raise HTTPException(401, detail="Invalid or missing Bearer token")


def vram_mib():
    try:
        a, b = os.popen("nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader,nounits").read().strip().split(",")
        return int(a), int(b)
    except Exception:
        return None


class FifoLock:
    def __init__(self):
        self._cv = threading.Condition()
        self._queue = deque()
        self._busy = False

    def acquire(self, timeout=None):
        me = object()
        with self._cv:
            self._queue.append(me)
            ok = self._cv.wait_for(lambda: not self._busy and self._queue[0] is me, timeout)
            if not ok:
                self._queue.remove(me)
                self._cv.notify_all()
                return False
            self._queue.popleft()
            self._busy = True
            return True

    def release(self):
        with self._cv:
            self._busy = False
            self._cv.notify_all()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()


def _resolve_initial_style():
    for d in (CUSTOM_VOICES_DIR, os.path.join(BUNDLE, "voices")):
        p = os.path.join(d, VOICE + ".json")
        if os.path.isfile(p):
            return p
    return os.path.join(BUNDLE, "voices", "jonathan.json")


CUDA_OPTS = {
    "cudnn_conv_algo_search": "HEURISTIC",
    "arena_extend_strategy": "kSameAsRequested",
    "gpu_mem_limit": GPU_MEM_LIMIT_MIB * 1024 * 1024,
}
PROVIDERS = [("CUDAExecutionProvider", CUDA_OPTS), "CPUExecutionProvider"]

logger.info("Loading HebVoice bundle=%s voice=%s nikud=%s", BUNDLE, VOICE, RENIKUD_PATH or "bundle")
_vram_before = vram_mib()
_t0 = time.time()
tts = B.BlueTTS(
    onnx_dir=os.path.join(BUNDLE, "onnx"),
    style_json=_resolve_initial_style(),
    renikud_path=RENIKUD_PATH,
    providers=PROVIDERS,
)
_ren = tts.tts.g2p._load_renikud()
if RENIKUD_PATH and not getattr(_ren, "supports_exact_map", True):
    _ren._chunk_chars = min(_ren._chunk_chars or 500, 500)

_so = ort.SessionOptions()
_so.intra_op_num_threads = 2
_so.inter_op_num_threads = 1
_ren._session = ort.InferenceSession(_ren.model_path, sess_options=_so, providers=PROVIDERS)
try:
    _ro = ort.RunOptions()
    _ro.add_run_config_entry("memory.enable_memory_arena_shrinkage", "gpu:0")
    ARENA_SHRINKAGE_ACTIVE = True
except Exception:
    _ro = None
    ARENA_SHRINKAGE_ACTIVE = False

SAMPLE_RATE = int(tts.sample_rate)
STYLES = {}
for voices_dir in (os.path.join(BUNDLE, "voices"), CUSTOM_VOICES_DIR):
    if os.path.isdir(voices_dir):
        for fn in sorted(os.listdir(voices_dir)):
            if fn.endswith(".json"):
                vname = fn[:-5]
                try:
                    STYLES[vname] = B.load_voice_style(os.path.join(voices_dir, fn))
                except Exception as exc:
                    logger.warning("Skipping voice %s: %s", vname, exc)
if VOICE not in STYLES:
    VOICE = "jonathan" if "jonathan" in STYLES else sorted(STYLES)[0]

PROVIDERS_STATE = {
    "dp": tts.tts.dp_ort.get_providers()[0],
    "text_enc": tts.tts.text_enc_ort.get_providers()[0],
    "vector_est": tts.tts.vector_est_ort.get_providers()[0],
    "vocoder": tts.tts.vocoder_ort.get_providers()[0],
    "g2p": _ren._session.get_providers()[0],
}
logger.info("HebVoice loaded in %.1fs | voices=%d | providers=%s", time.time() - _t0, len(STYLES), PROVIDERS_STATE)

# General Hebrew text/phoneme normalization improvements
_N = "[\u0591-\u05C7]*"
_Q = '["\u05F4\u201C\u201D]'
TEXT_FIXES = [
    (re.compile(r"(?<![\d,.])(\d{1,9}),(\d{1,9})(?![\d,]|\.\d)"),
     lambda m: m.group(0) if len(m.group(2)) == 3 else m.group(1) + " פסיק " + m.group(2)),
    (re.compile("(?<![\u05B0-\u05EA])כתב(?= (?:השולחן ערוך|הרמב" + _Q + "ם|הרשב" + _Q + "א|הרמ" + _Q + "א|הטור|המשנה ברורה|המחבר|מרן)(?![\u05B0-\u05EA]))"), "כָּתַב"),
    (re.compile("(?<![\u05B0-\u05EA])([בל]?סעיף (?:יוד |כף |למד |מם )?)בית(?![\u05B0-\u05EA])"), r"\1בֵּית"),
    (re.compile("(?<![\u05B0-\u05EA])((?:נאסרה|אסורה|איסור|דין|מדין|משום) )הושטה(?![\u05B0-\u05EA])"), r"\1הוֹשָׁטָה"),
]
PHONEME_FIXES = [
    ("hikˈiʃu", "hakˈiʃu"),
    ("hiklˈidu", "haklˈidu"),
    ("jisʁaχˈaʁt", "jisʁakˈaʁt"),
    ("mijisχˈaʁ", "mijisaχˈaʁ"),
    ("ʔelaʔazˈaʁ", "ʔelazˈaʁ"),
    ("ʔelzˈaʁ", "ʔelazˈaʁ"),
    ("tseʁˈuf", "tsiʁˈuf"),
    ("leχipˈus ʃˈam", "leχipˈus ʃˈem"),
    ("meʔˈaveʁ ʃuʁˈa", "maʔavˈaʁ ʃuʁˈa"),
    ("meʔˈeveʁ ʃuʁˈa", "maʔavˈaʁ ʃuʁˈa"),
]
WORD_PHONEME_FIXES = [
    (re.compile(r"(?<!\w)(?:hamatˈan|hamtˈan)(?!\w)"), "hamtˈen"),
    (re.compile(r"(?<!\w)hakˈ[ae]ʃ(?!\w)"), "hakeʃ"),
    (re.compile(r"(?<!\w)hazˈan(?!\w)"), "hazˈen"),
    (re.compile(r"(?<!\w)(?:hiklˈed|hakˈeled)(?!\w)"), "haklˈed"),
]

import blue_onnx.hebrew_numbers as _hn  # noqa: E402
import blue_onnx.text_norm as _tn  # noqa: E402

_hn_expand_token = _hn.expand_token
_hn_spell_digits = _hn.spell_digits
_hn_grouped_digits = _hn._grouped_digits
_tn_spoken_digits = _tn._spoken_digits
_MARKS = re.compile("[\u0591-\u05C7]")
_KEY_WORDS = {"הקש", "הקישו", "לחץ", "לחצו", "מקש", "ספרה", "הספרה", "שלוחה"}


def _expand_token(token, prev_words=None, next_words=None):
    m = _hn._TOKEN_RE.match(token)
    if m and not m.group("pre") and re.fullmatch(r"\d", m.group("body") or ""):
        prev = _MARKS.sub("", (prev_words or [""])[-1]).strip(_hn._PUNCT_TAIL) if prev_words else ""
        if m.group("post") or not next_words or prev in _KEY_WORDS:
            return _hn.FEM_UNITS[int(m.group("body"))] + m.group("post")
    return _hn_expand_token(token, prev_words, next_words)


def _plain_digit_groups(digits):
    groups = []
    while len(digits) > 4:
        groups.append(digits[:3])
        digits = digits[3:]
    return groups + [digits]


def _digit_groups(digits):
    chunks, plain, i = [], "", 0
    while i < len(digits):
        j = i
        while j < len(digits) and digits[j] == digits[i]:
            j += 1
        run, i = digits[i:j], j
        if len(run) >= 4:
            if plain:
                chunks += _plain_digit_groups(plain)
                plain = ""
            while len(run) > 3:
                chunks.append(run[:2])
                run = run[2:]
            chunks.append(run)
        else:
            plain += run
    if plain:
        chunks += _plain_digit_groups(plain)
    return chunks


def _spell_digits(digits):
    return ", ".join(_hn_spell_digits(g) for g in _digit_groups(digits))


def _grouped_digits(groups):
    if groups and groups[0] in {"1", "*"} and len(groups) > 1 and len(groups[1]) == 3:
        return _hn_grouped_digits(groups)
    return ", ".join(_spell_digits(g) for g in groups)


def _spoken_digits(digits, lang):
    if lang == "he" and digits.isdigit() and len(digits) > 4:
        return ", ".join(_tn_spoken_digits(g, lang) for g in _digit_groups(digits))
    return _tn_spoken_digits(digits, lang)


_hn.expand_token = _expand_token
_hn.spell_digits = _spell_digits
_hn._grouped_digits = _grouped_digits
_tn._spoken_digits = _spoken_digits
_SPACED_DIGITS = re.compile(r"(?<!\d )(?<!\d)(\d(?: \d){4,})(?! ?\d)")


def _phonemes(text: str) -> str:
    text = _SPACED_DIGITS.sub(lambda m: _spell_digits(m.group(1).replace(" ", "")), text)
    text = he_abbrev.expand(text)
    for rx, rep in TEXT_FIXES:
        text = rx.sub(rep, text)
    norm = B.prepare_text_for_synthesis(text, lang="he", mark_slow=not tts.tts.release)
    if tts.tts.text_processor.release:
        norm = B.tag_latin_runs(norm, "he")
    ph = tts.tts.g2p.phonemize(norm, lang="he")
    for wrong, right in PHONEME_FIXES:
        ph = ph.replace(wrong, right)
    for rx, right in WORD_PHONEME_FIXES:
        ph = rx.sub(right, ph)
    return nikud_layer.apply(norm, ph)


LONG_TEXT_CHARS = int(os.environ.get("HEBVOICE_LONG_TEXT_CHARS", "300"))
PHRASE_MAX_CHARS = int(os.environ.get("HEBVOICE_PHRASE_MAX_CHARS", "120"))
_SENTENCE_SPLIT = re.compile(r"(?<=[.:!?])\s+|\n+")
_COMMA_SPLIT = re.compile(r"(?<=[,;])\s+")


def _split_long_phrase(phrase: str):
    if len(phrase) <= PHRASE_MAX_CHARS:
        return [phrase]
    out, cur = [], ""
    for bit in _COMMA_SPLIT.split(phrase):
        while len(bit) > PHRASE_MAX_CHARS:
            cut = bit.rfind(" ", 0, PHRASE_MAX_CHARS)
            cut = cut if cut > PHRASE_MAX_CHARS // 3 else PHRASE_MAX_CHARS
            if cur:
                out.append(cur)
                cur = ""
            out.append(bit[:cut].strip())
            bit = bit[cut:].strip()
        if cur and len(cur) + 1 + len(bit) > PHRASE_MAX_CHARS:
            out.append(cur)
            cur = bit
        else:
            cur = (cur + " " + bit).strip()
    if cur:
        out.append(cur)
    return [o for o in out if re.search(r"\w", o)]


def _synthesize_one(text: str, seed: int, speed: float, voice: str = VOICE, steps: int = TOTAL_STEP):
    ph = _phonemes(text)
    np.random.seed(seed)
    audio, _sr = tts.synthesize(
        ph,
        lang="he",
        total_step=steps,
        cfg_scale=CFG_SCALE,
        pace_blend=PACE_BLEND,
        speed=speed,
        text_is_phonemes=True,
        style=STYLES.get(voice) or STYLES[VOICE],
    )
    return np.asarray(audio, dtype=np.float32).reshape(-1)


def _synthesize(text: str, seed: int, speed: float, voice: str = VOICE, steps: int = TOTAL_STEP):
    sentences = [text]
    if len(text) > LONG_TEXT_CHARS:
        sentences = [p.strip() for p in _SENTENCE_SPLIT.split(text) if re.search(r"\w", p)] or [text]
    plan = [_split_long_phrase(s_) for s_ in sentences]
    if len(plan) == 1 and len(plan[0]) == 1:
        return _synthesize_one(plan[0][0], seed, speed, voice, steps)
    long_pause = np.zeros(int(SAMPLE_RATE * 0.15), dtype=np.float32)
    short_pause = np.zeros(int(SAMPLE_RATE * 0.08), dtype=np.float32)
    pieces = []
    for chunks in plan:
        for ci, chunk in enumerate(chunks):
            if pieces:
                pieces.append(short_pause if ci else long_pause)
            pieces.append(_synthesize_one(chunk, seed, speed, voice, steps))
    return np.concatenate(pieces)


MODEL_SPEED_MAX = float(os.environ.get("HEBVOICE_MODEL_SPEED_MAX", "1.10"))
FFMPEG = shutil.which("ffmpeg")
CLARITY = os.environ.get("HEBVOICE_CLARITY", "1") != "0"
CLARITY_FILTER = "equalizer=f=300:t=q:w=1:g=-3,equalizer=f=2800:t=q:w=1.2:g=5"
LEVEL_RMS = float(os.environ.get("HEBVOICE_LEVEL_RMS", "0.125"))


def _postprocess(audio: np.ndarray, tempo: float, clarity: bool, target_sr: int) -> tuple[np.ndarray, int]:
    out_sr = target_sr if target_sr and target_sr != SAMPLE_RATE else SAMPLE_RATE
    chain = ([f"atempo={tempo:.4f}"] if tempo > 1 + 1e-3 else []) + ([CLARITY_FILTER] if clarity else [])
    if out_sr != SAMPLE_RATE:
        chain.append(f"aresample={out_sr}:resampler=soxr:precision=28:dither_method=none")
    if not chain or not FFMPEG:
        return audio, SAMPLE_RATE
    done = subprocess.run(
        [FFMPEG, "-loglevel", "error", "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "1", "-i", "pipe:0",
         "-filter:a", ",".join(chain), "-f", "f32le", "pipe:1"],
        input=audio.astype(np.float32).tobytes(),
        capture_output=True,
        timeout=20,
    )
    if done.returncode != 0 or len(done.stdout) < 4:
        raise RuntimeError(done.stderr.decode("utf-8", "replace")[:200] or f"ffmpeg rc={done.returncode}")
    return np.frombuffer(done.stdout, dtype=np.float32), out_sr


def _level(audio: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    min_samples = max(400, int(sr * 0.045))
    if LEVEL_RMS <= 0 or audio.size < min_samples:
        return audio
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    peak = float(np.max(np.abs(audio)))
    if rms < 1e-4 or peak < 1e-4:
        return audio
    gain = min(LEVEL_RMS / rms, 0.95 / peak, 2.0)
    return (audio * gain).astype(np.float32)


lock = FifoLock()
_gpu_health = {"consecutive_failures": 0, "last_error": "", "last_ok_at": None}

# Warmup
with lock:
    _warm = _synthesize("שלום, מערכת הדיבור בעברית מוכנה.", DEFAULT_SEED, 1.0, VOICE, TOTAL_STEP)
_vram_after = vram_mib()
logger.info("Warmup OK (%.1fs audio) | VRAM %s -> %s MiB", len(_warm) / SAMPLE_RATE,
            _vram_before[0] if _vram_before else "?", _vram_after[0] if _vram_after else "?")

app = FastAPI(title="HebVoice — Hebrew TTS + Nikud GPU Server")
ALLOWED_SAMPLE_RATES = {8000, 16000, 24000, SAMPLE_RATE}
ALLOWED_FORMATS = {"wav", "flac"}


class TtsRequest(BaseModel):
    text: str
    voice: str | None = None
    speed: float = 1.0
    seed: int | None = None
    steps: int | None = None
    sample_rate: int | None = None
    format: str | None = None


class NikudRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    degraded = _gpu_health["consecutive_failures"] >= 3
    used_free = vram_mib()
    payload = {
        "status": "degraded" if degraded else "ok",
        "model": "hebvoice-bluev3-onnx",
        "g2p": os.path.basename(_ren.model_path) if RENIKUD_PATH else "renikudplus",
        "voice": VOICE,
        "voices_count": len(STYLES),
        "total_step": TOTAL_STEP,
        "cfg_scale": CFG_SCALE,
        "pace_blend": PACE_BLEND,
        "providers": PROVIDERS_STATE,
        "vram_used_mib": used_free[0] if used_free else None,
        "vram_free_mib": used_free[1] if used_free else None,
        "sample_rates": sorted(ALLOWED_SAMPLE_RATES),
        "formats": sorted(ALLOWED_FORMATS),
    }
    return payload if not degraded else JSONResponse(status_code=503, content=payload)


@app.get("/voices")
def list_voices():
    return {"default": VOICE, "voices": sorted(STYLES)}


@app.post("/nikud", dependencies=[Depends(require_auth)])
def nikud(req: NikudRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(400, detail="text is required")
    t0 = time.perf_counter()
    with lock:
        ph = _phonemes(text)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    return {"text": text, "phonemes": ph, "g2p": os.path.basename(_ren.model_path) if RENIKUD_PATH else "renikudplus", "ms": ms}


@app.post("/tts", dependencies=[Depends(require_auth)])
def generate(req: TtsRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(400, detail="text is required")
    seed = DEFAULT_SEED if req.seed is None else int(req.seed)
    speed = max(0.6, min(1.5, float(req.speed or 1.0)))
    voice = req.voice if req.voice in STYLES else VOICE
    steps = max(4, min(32, int(req.steps))) if req.steps is not None else TOTAL_STEP
    started = time.perf_counter()
    try:
        with lock:
            t_gen = time.perf_counter()
            audio = _synthesize(text, seed, min(speed, MODEL_SPEED_MAX), voice, steps)
            gen_seconds = time.perf_counter() - t_gen
    except ValueError as exc:
        raise HTTPException(400, detail=str(exc))
    except Exception as exc:
        _gpu_health["consecutive_failures"] += 1
        _gpu_health["last_error"] = f"{type(exc).__name__}: {exc}"[:300]
        raise HTTPException(500, detail=f"generation failed: {exc}")
    _gpu_health["consecutive_failures"] = 0
    _gpu_health["last_ok_at"] = time.time()
    tempo = speed / MODEL_SPEED_MAX
    req_sr = req.sample_rate if req.sample_rate in ALLOWED_SAMPLE_RATES else SAMPLE_RATE
    req_fmt = (req.format or "wav").strip().lower()
    if req_fmt not in ALLOWED_FORMATS:
        req_fmt = "wav"
    out_sr = SAMPLE_RATE
    if FFMPEG and (tempo > 1 + 1e-3 or CLARITY or req_sr != SAMPLE_RATE):
        try:
            audio, out_sr = _postprocess(audio, tempo, CLARITY, req_sr)
        except Exception as exc:
            logger.warning("ffmpeg postprocess fallback: %s", exc)
            out_sr = SAMPLE_RATE
    audio = _level(audio, out_sr)
    wall_seconds = time.perf_counter() - started
    audio_seconds = len(audio) / out_sr
    buf = io.BytesIO()
    if req_fmt == "flac":
        sf.write(buf, audio, out_sr, format="FLAC", subtype="PCM_16")
        media_type = "audio/flac"
    else:
        sf.write(buf, audio, out_sr, format="WAV", subtype="PCM_16")
        media_type = "audio/wav"
    raw_bytes = buf.getvalue()
    return Response(
        content=raw_bytes,
        media_type=media_type,
        headers={
            "X-Generation-Ms": str(round(gen_seconds * 1000)),
            "X-Wall-Ms": str(round(wall_seconds * 1000)),
            "X-Audio-Seconds": f"{audio_seconds:.3f}",
            "X-Voice": voice,
            "X-Steps": str(steps),
            "X-Sample-Rate": str(out_sr),
            "X-Audio-Format": req_fmt,
        },
    )
