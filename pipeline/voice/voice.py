"""Beat-wise voice: Kokoro-82M Hindi (offline, GitHub Actions mein). Koi API key, koi quota nahi.

Har beat ka Devanagari text `src/videos/<id>/tts_text.json` se aata hai (script.json
Roman captions ke liye hai, wahi rehta hai). Voice `tts_text.json` ke `"voice"` field
se aati hai (ya env KOKORO_VOICE se). Voice chuni nahi gayi to ye script kuch nahi
karti — purani wav files jaisi hain waisi rehti hain.

Chalane ka tarika:  python pipeline/voice/voice.py hubble-telescope
"""
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kokoro_tts as K  # noqa: E402

ROOT = K.ROOT
GAP = 0.3      # beats ke beech chuppi (sec)
SPEED = 1.0    # Kokoro ki speed
TRIM = 0.15    # har beat ke dono sire par itni khamoshi chhodo


def word_times(text, start, end):
    """Andaaza: shabd ki lambai aur viraam ke hisaab se time baanto.

    (Asli alignment alag step hai — Devanagari se Roman captions par map hota hai.)
    """
    words = text.split()
    if not words:
        return []
    weights = []
    for w in words:
        wt = len(re.sub(r"\W", "", w)) + 1
        if w[-1] in ",;:":
            wt += 1.5
        elif w[-1] in ".?!…":
            wt += 2.5
        weights.append(wt)
    total, t, out = sum(weights), start, []
    for w, wt in zip(words, weights):
        d = (end - start) * wt / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def build(items, vdir, timing_path):
    """voice_full.wav + voice_timing.json (kisi bhi purani wav par se)."""
    silence = bytes(int(K.RATE * GAP) * K.CHANNELS * K.WIDTH)
    t, chunks, timing = 0.0, [], []
    for beat_id, name, text, dur in items:
        with wave.open(str(vdir / f"{name}.wav"), "rb") as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (K.CHANNELS, K.WIDTH, K.RATE):
                raise SystemExit(f"{name}.wav 24kHz mono 16-bit nahi hai")
            frames, dur = w.readframes(w.getnframes()), w.getnframes() / K.RATE
        start, end = t, t + dur
        timing.append({
            "beat_id": beat_id, "start": round(start, 3), "end": round(end, 3),
            "estimated": True, "words": word_times(text, start, end),
        })
        chunks += [frames, silence]
        t = end + GAP
    with wave.open(str(vdir / "voice_full.wav"), "wb") as w:
        w.setnchannels(K.CHANNELS)
        w.setsampwidth(K.WIDTH)
        w.setframerate(K.RATE)
        w.writeframes(b"".join(chunks[:-1]))
    timing_path.write_text(json.dumps(timing, indent=2, ensure_ascii=False), "utf-8")
    return timing[-1]["end"]


def main(video_id):
    vid_dir = ROOT / "src/videos" / video_id
    doc = json.loads((vid_dir / "tts_text.json").read_text("utf-8"))
    voice = (os.environ.get("KOKORO_VOICE") or doc.get("voice") or "").strip()

    script = json.loads((vid_dir / "script.json").read_text("utf-8"))
    vdir = ROOT / "public/videos" / video_id / "voice"
    vdir.mkdir(parents=True, exist_ok=True)

    if not voice:
        print(f"voice chuni nahi gayi (tts_text.json ka \"voice\" khali hai) — kuch nahi badla.\n"
              f"Samples dekho: reports/voice-samples/README.md")
        return
    if voice not in K.VOICES:
        raise SystemExit(f"'{voice}' Kokoro Hindi voice nahi hai. Ye hain: {', '.join(K.VOICES)}")

    pipe, model, info, paths = K.load()
    vfile = paths[f"voices/{voice}.pt"]
    print(f"kokoro {info['package']} · voice {voice} · {len(script['beats'])} beats")

    items = []
    for beat in script["beats"]:
        bid = str(beat["id"]).lstrip("b")
        name = f"beat_{int(bid):02d}" if bid.isdigit() else f"beat_{bid}"
        text = (doc["beats"].get(bid) or {}).get("text")
        if not text:
            raise SystemExit(f"beat {bid}: tts_text.json mein text nahi (tts_text_check.py chalao)")
        t0 = time.time()
        samples, phones, _ = K.synth(pipe, text, voice, voice_file=vfile, speed=SPEED)
        raw = len(samples) / K.RATE
        samples = K.trim_edges(samples, keep=TRIM)
        dur = K.to_wav(samples, vdir / f"{name}.wav")
        unknown = K.unknown_phonemes(phones, info["vocab"])
        items.append((beat["id"], name, text, dur))
        print(f"  {name}: {dur:.2f} s (bina trim {raw:.2f} s, banane mein {time.time() - t0:.1f} s)"
              + (f" | vocab ke bahar: {' '.join(unknown)}" if unknown else ""))

    total = build(items, vdir, vid_dir / "voice_timing.json")
    print(f"voice_full.wav + voice_timing.json bane | total {total:.1f} sec | "
          f"voice {voice} | speed {SPEED} | trim {TRIM} s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hubble-telescope")
