"""edge-tts (Microsoft Edge ka free TTS) — koi API key, koi quota, koi signup nahi.

Voice: `hi-IN-MadhurNeural` (wahi jo Remotion project ke `director.py` mein hai).

Delivery (aawaz natural lage, robotic na ho):
- sentence-by-sentence synth (edge har sentence ko alag bolta hai),
- sentence ke beech **0.25 s** chuppi, beats ke beech **0.6 s** (voice.py mein),
- dono sire ki khamoshi **0.15 s** tak trim,
- speed badha kar nahi — `rate` default **+0%**,
- `loudnorm=I=-16:TP=-1.5:LRA=11` (ek hi halka filter, -16 LUFS),
- WordBoundary timestamps (Devanagari) caption/overlay ke liye.

Cache: (voice, rate, text, params) ka sha256 — wahi beat dobara nahi banta.
"""
import asyncio
import hashlib
import json
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EDGE_PIN = "7.4.3"
VOICE_DEFAULT = "hi-IN-MadhurNeural"
RATE_DEFAULT = "+0%"

SENTENCE_PAUSE = 0.25   # sentence ke beech
BEAT_GAP = 0.6          # beats ke beech (voice.py)
TRIM = 0.15             # dono sire par itni khamoshi chhodo
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"   # -16 LUFS, peak -1.5 dBTP
TARGET_I = -16.0
RATE_HZ = 24000
RETRIES = 6
FORMAT = "edge-v2"

CACHE = ROOT / ".cache/edge-tts"


class EdgeError(RuntimeError):
    pass


# ---------- text ----------
def sentences(text):
    """Vaakya todo: '.', '?', '!', '।' ke baad space."""
    parts = re.split(r"(?<=[.?!।])\s+", str(text).strip())
    return [p.strip() for p in parts if p.strip()]


# ---------- audio ----------
def _decode_mp3(data):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-acodec", "pcm_s16le",
         "-ac", "1", "-ar", str(RATE_HZ), "pipe:1"],
        input=data, capture_output=True)
    if r.returncode:
        raise EdgeError("ffmpeg mp3 decode fail: " + r.stderr.decode("utf-8", "ignore")[:200])
    return np.frombuffer(r.stdout, dtype="<i2").copy()


def _silence(seconds):
    return np.zeros(int(round(seconds * RATE_HZ)), dtype="<i2")


def trim_edges(samples, keep=TRIM, rel=0.02, floor=3e-4):
    """Dono sire ki khamoshi kaato, `keep` sec chhod do."""
    if len(samples) == 0:
        return samples, 0.0
    peak = float(np.abs(samples).max()) / 32768.0
    if peak <= floor:
        return samples, 0.0
    thr = max(peak * rel, floor) * 32768.0
    idx = np.where(np.abs(samples) > thr)[0]
    if not len(idx):
        return samples, 0.0
    k = int(keep * RATE_HZ)
    a = max(0, int(idx[0]) - k)
    return samples[a:int(idx[-1]) + 1 + k], a / RATE_HZ


def write_wav(samples, path):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE_HZ)
        w.writeframes(np.asarray(samples, dtype="<i2").tobytes())
    return len(samples) / RATE_HZ


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE_HZ):
            raise EdgeError(f"{path}: 24 kHz mono 16-bit nahi hai")
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").copy()


def wav_sec(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def _measure(path):
    """loudnorm ke pehle pass ka naap (LUFS)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                        "-af", LOUDNORM + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    if r.returncode:
        raise EdgeError("ffmpeg loudnorm measure fail: " + r.stderr[-200:])
    blob = r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1]
    return json.loads(blob)


def loudnorm(path):
    """Do pass loudnorm → sach mein -16 LUFS. Lambai na badle, warna error."""
    before = wav_sec(path)
    try:
        m = _measure(path)
    except (EdgeError, ValueError):
        return before, before, None
    if not m.get("input_i") or float(m["input_i"]) < -60:   # khamoshi
        return before, before, float(m["input_i"] or 0)

    af = (f"{LOUDNORM}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
          f":offset={m['target_offset']}:linear=true:print_format=json")
    tmp = path.with_suffix(".norm.wav")
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(path),
                        "-af", af, "-ar", str(RATE_HZ), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
                       capture_output=True, text=True)
    if r.returncode:
        tmp.unlink(missing_ok=True)
        raise EdgeError("ffmpeg loudnorm fail: " + r.stderr[-200:])
    after = wav_sec(tmp)
    if abs(after - before) > 0.05:
        tmp.unlink(missing_ok=True)
        raise EdgeError(f"loudnorm ne lambai badal di ({before:.2f} → {after:.2f} s) — sync toot jata")
    tmp.replace(path)
    try:
        final = float(_measure(path)["input_i"])
    except (EdgeError, ValueError, KeyError):
        final = None
    return before, after, final


# ---------- edge ----------
async def _stream_once(text, voice, rate):
    import edge_tts
    # boundary="WordBoundary" zaroori hai — default SentenceBoundary hota hai
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    except TypeError:  # purane edge-tts: sirf rate
        com = edge_tts.Communicate(text, voice, rate=rate)
    audio, words, sents = bytearray(), [], []
    async for ch in com.stream():
        kind = ch.get("type")
        if kind == "audio":
            audio += ch["data"]
        elif kind in ("WordBoundary", "SentenceBoundary"):
            start = float(ch.get("offset", 0)) / 1e7
            dur = float(ch.get("duration", 0)) / 1e7
            ev = {"text": ch.get("text", ""), "start": start, "end": start + dur}
            (words if kind == "WordBoundary" else sents).append(ev)
    if not audio:
        raise EdgeError("edge-tts ne audio nahi diya")
    if not words and sents:
        print(f"  ! WordBoundary nahi mila, sirf {len(sents)} SentenceBoundary — waqt kamzor rahega")
    return bytes(audio), (words or sents)


def synth_sentence(text, voice, rate):
    """Ek vaakya: (mp3 bytes, word events). Connection error par retry."""
    last = None
    for attempt in range(RETRIES):
        try:
            return asyncio.run(_stream_once(text, voice, rate))
        except Exception as e:  # noqa: BLE001 — network/quota/kuch bhi
            last = e
            wait = 6 * (attempt + 1)
            print(f"  ! edge-tts fail ({type(e).__name__}: {str(e)[:90]}) — {wait}s rukhkar retry")
            time.sleep(wait)
    raise EdgeError(f"edge-tts {RETRIES} baar fail: {type(last).__name__}: {last}")


# ---------- beat ----------
def cache_key(text, voice, rate):
    raw = json.dumps({"f": FORMAT, "voice": voice, "rate": rate, "text": text,
                      "sent": SENTENCE_PAUSE, "trim": TRIM, "norm": LOUDNORM},
                     ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def synth_beat(text, voice, rate=RATE_DEFAULT, use_cache=True, out_dir=None):
    """Poora beat: sentence-wise synth → pauses → loudnorm → trim.

    Returns dict: {"wav": path, "words": [...], "dur": s, "cached": bool, "raw_dur": s}
    """
    key = cache_key(text, voice, rate)
    CACHE.mkdir(parents=True, exist_ok=True)
    wav_cache = CACHE / f"{key}.wav"
    json_cache = CACHE / f"{key}.json"
    if use_cache and wav_cache.exists() and json_cache.exists():
        meta = json.loads(json_cache.read_text("utf-8"))
        return {"wav": wav_cache, "words": meta["words"], "dur": meta["dur"],
                "raw_dur": meta.get("raw_dur", meta["dur"]),
                "lufs": meta.get("lufs"), "cached": True}

    sents = sentences(text) or [str(text).strip()]
    chunks, words, t = [], [], 0.0
    for i, sent in enumerate(sents):
        data, events = synth_sentence(sent, voice, rate)
        pcm = _decode_mp3(data)
        dur = len(pcm) / RATE_HZ
        for ev in events:
            words.append({"text": ev["text"],
                          "start": round(t + ev["start"], 3),
                          "end": round(t + ev["end"], 3)})
        chunks.append(pcm)
        t += dur
        if i < len(sents) - 1:
            chunks.append(_silence(SENTENCE_PAUSE))
            t += SENTENCE_PAUSE

    samples = np.concatenate(chunks)
    raw_dur = len(samples) / RATE_HZ
    tmp = CACHE / f"{key}.raw.wav"
    write_wav(samples, tmp)
    _, _, lufs = loudnorm(tmp)
    samples = read_wav(tmp)
    tmp.unlink(missing_ok=True)

    samples, cut = trim_edges(samples)
    for w in words:  # trim ke baad waqt shift
        w["start"] = round(max(0.0, w["start"] - cut), 3)
        w["end"] = round(max(0.0, w["end"] - cut), 3)
    words = [w for w in words if w["end"] > 0]

    dur = write_wav(samples, wav_cache)
    json_cache.write_text(json.dumps({"words": words, "dur": round(dur, 3),
                                      "raw_dur": round(raw_dur, 3), "lufs": lufs,
                                      "voice": voice, "rate": rate}, ensure_ascii=False),
                          "utf-8")
    return {"wav": wav_cache, "words": words, "dur": dur, "raw_dur": raw_dur,
            "lufs": lufs, "cached": False}


def copy_to(src, dst):
    Path(dst).write_bytes(Path(src).read_bytes())
    return dst


def version_note():
    try:
        import importlib.metadata as md
        return f"edge-tts=={md.version('edge-tts')}"
    except Exception:  # noqa: BLE001
        return f"edge-tts=={EDGE_PIN} (pin)"
