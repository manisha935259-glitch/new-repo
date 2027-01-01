"""Kokoro-82M (hexgrad) se awaaz — offline, GitHub Actions ke andar.

Koi API key nahi, koi daily quota nahi. Model ek baar download hota hai (HF se),
phir cache se chalta hai. Sab kuch pinned hai:

- package: kokoro==0.9.4 (KOKORO_PIN)
- model:   hexgrad/Kokoro-82M ke config.json + kokoro-v1_0.pth
- voices:  voices/<naam>.pt (chaaron Hindi voices)

Pin ka tareeka: har file ka sha256 `pipeline/voice/kokoro_lock.json` mein likha
hai. Pehli run lock banati hai (LOCK CREATED) aur workflow usko commit kar deta
hai; uske baad har run hash check karta hai — upstream badla to run red.

Hindi (lang_code 'h') ka G2P espeak-ng se aata hai jo espeakng-loader ke saath
wheel mein hi aata hai (alag apt install ki zaroorat nahi). espeak ko Devanagari
chahiye, isliye har beat ka text `src/videos/<id>/tts_text.json` se aata hai.
"""
import hashlib
import json
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO_ID = "hexgrad/Kokoro-82M"
KOKORO_PIN = "0.9.4"
LANG = "h"                      # Hindi
RATE = 24000                    # Kokoro ka output rate
CHANNELS, WIDTH = 1, 2
MAX_PHONEMES = 510              # model ki limit (per chunk)

MODEL_FILES = ("config.json", "kokoro-v1_0.pth")

# Kokoro-82M v1.0 ke saare Hindi voices (VOICES.md / kokoro.js se)
VOICES = {
    "hf_alpha": {"gender": "female", "grade": "C", "note": "Hindi female, alpha"},
    "hf_beta": {"gender": "female", "grade": "C", "note": "Hindi female, beta"},
    "hm_omega": {"gender": "male", "grade": "C", "note": "Hindi male, omega"},
    "hm_psi": {"gender": "male", "grade": "C", "note": "Hindi male, psi"},
}

LOCK = ROOT / "pipeline/voice/kokoro_lock.json"


class KokoroError(RuntimeError):
    pass


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _download(filename, cache_dir):
    """HF se file (cache ke saath). Network sirf pehli baar lagta hai."""
    try:
        from huggingface_hub import hf_hub_download
    except ImportError as e:  # pragma: no cover
        raise KokoroError("huggingface_hub nahi mila: pip install kokoro==%s" % KOKORO_PIN) from e
    return Path(hf_hub_download(repo_id=REPO_ID, filename=filename, cache_dir=str(cache_dir)))


def pin_files(cache_dir, create_lock=True):
    """Saari zaroori files laao aur sha256 lock se milao.

    Returns (paths: dict, created: bool, changed: list)
    """
    needed = list(MODEL_FILES) + [f"voices/{v}.pt" for v in VOICES]
    lock = json.loads(LOCK.read_text("utf-8")) if LOCK.exists() else None
    paths, hashes, changed = {}, {}, []
    for name in needed:
        p = _download(name, cache_dir)
        digest = _sha256(p)
        paths[name] = p
        hashes[name] = {"sha256": digest, "bytes": p.stat().st_size}
        if lock and lock.get("files", {}).get(name, {}).get("sha256") not in (None, digest):
            changed.append(f"{name}: {lock['files'][name]['sha256'][:12]} → {digest[:12]}")
    created = False
    if lock is None:
        if not create_lock:
            raise KokoroError("kokoro_lock.json nahi hai (pehli run lock banati hai)")
        LOCK.write_text(json.dumps({
            "repo": REPO_ID,
            "package": f"kokoro=={KOKORO_PIN}",
            "note": "sha256 pins — upstream badla to run fail hota hai",
            "files": hashes,
        }, indent=2) + "\n", "utf-8")
        created = True
    if changed:
        raise KokoroError("Kokoro files badal gayi (pin toota): " + "; ".join(changed))
    return paths, created, changed


def load(cache_dir=None, create_lock=True):
    """(pipeline, model, info, paths) — model ek hi baar load hota hai, voices reuse."""
    import kokoro
    from kokoro import KModel, KPipeline

    got = getattr(kokoro, "__version__", None)
    if got and got != KOKORO_PIN:
        raise KokoroError(f"kokoro {got} mila, pin {KOKORO_PIN} hai — requirements.txt dekho")

    cache_dir = Path(cache_dir) if cache_dir else (ROOT / ".cache/kokoro")
    paths, created, _ = pin_files(cache_dir, create_lock=create_lock)
    model = KModel(config=str(paths["config.json"]), model=str(paths["kokoro-v1_0.pth"])).eval()
    pipe = KPipeline(lang_code=LANG, repo_id=REPO_ID, model=model)
    info = {
        "package": f"kokoro=={KOKORO_PIN}",
        "repo": REPO_ID,
        "lang": LANG,
        "lock_created": created,
        "files": {k: v["sha256"] for k, v in json.loads(LOCK.read_text("utf-8"))["files"].items()},
        "vocab": sorted(model.vocab.keys()) if hasattr(model, "vocab") else [],
    }
    return pipe, model, info, paths


def synth(pipe, text, voice, speed=1.0, voice_file=None):
    """Ek text → (float32 samples list, phonemes, unknown symbols)."""
    chunks, phones, unknown = [], [], []
    for result in pipe(text, voice=str(voice_file) if voice_file else voice, speed=speed):
        if not result.phonemes:
            continue
        phones.append(result.phonemes)
        audio = result.audio
        if audio is None:
            continue
        if len(result.phonemes) > MAX_PHONEMES:
            raise KokoroError(f"phonemes {len(result.phonemes)} > {MAX_PHONEMES} (text chhota karo)")
        if hasattr(audio, "detach"):
            audio = audio.detach().cpu().numpy()
        chunks.append(audio)
    if not chunks:
        raise KokoroError(f"Kokoro se audio nahi mila: {text[:40]!r}")
    import numpy as np
    samples = np.concatenate(chunks).astype("float32")
    samples = np.clip(samples, -1.0, 1.0)
    return samples, " ".join(phones), unknown


def to_wav(samples, path):
    """float32 (-1..1) → 24 kHz mono 16-bit PCM wav."""
    import numpy as np
    pcm = (samples * 32767.0).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(CHANNELS)
        w.setsampwidth(WIDTH)
        w.setframerate(RATE)
        w.writeframes(pcm)
    return len(pcm) // (CHANNELS * WIDTH) / RATE


def trim_edges(samples, keep=0.15, rel=0.02, floor=3e-4):
    """Aage-peeche ki khamoshi kaato, `keep` sec chhod do (default 0.15 s)."""
    import numpy as np
    if len(samples) == 0:
        return samples
    peak = float(np.abs(samples).max())
    if peak <= floor:
        return samples
    idx = np.where(np.abs(samples) > max(peak * rel, floor))[0]
    if not len(idx):
        return samples
    k = int(keep * RATE)
    a, b = max(0, int(idx[0]) - k), min(len(samples), int(idx[-1]) + 1 + k)
    return samples[a:b]


def unknown_phonemes(phonemes, vocab):
    """vocab ke bahar ke symbols (warna model unhe drop/KeyError karta hai)."""
    if not vocab:
        return []
    bad = sorted({c for c in phonemes if c.strip() and c not in vocab})
    return bad


def phonemize(text):
    """Sirf G2P (model ke bina) — numbers/English terms ki jaanch ke liye."""
    from misaki import espeak
    g2p = espeak.EspeakG2P(language="hi")
    ps, _ = g2p(text)
    return ps
