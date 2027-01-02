"""Beat-wise voice: edge-tts (free, koi API key/quota nahi). Voice: hi-IN-MadhurNeural.

- Text `src/videos/<id>/tts_text.json` se (Devanagari). script.json (captions) Roman hi hai.
- Har beat sentence-wise banta hai: 0.25 s sentence pause, 0.6 s beats ke beech,
  0.15 s edge trim, loudnorm -16 LUFS, rate default +0% (koi speed-up nahi).
- WordBoundary timestamps `edge_words.json` mein jaate hain — align inhi se captions
  aur overlays ka waqt nikalta hai (whisper sirf fallback).
- Cache: (voice, rate, text) ka hash — jo beat na badla ho wo dobara nahi banta.

Chalane ka tarika:  python pipeline/voice/voice.py hubble-telescope
Env: EDGE_VOICE / EDGE_RATE se override.
"""
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_tts_voice as E  # noqa: E402

ROOT = E.ROOT
GAP = E.BEAT_GAP          # 0.6 s beats ke beech
LOUDNORM_LABEL = "-16 LUFS"
SPEED = E.RATE_DEFAULT    # +0% — robotic speed-up nahi


def word_times(text, start, end):
    """Fallback andaaza (edge ke timestamps na mile to)."""
    words = text.split()
    if not words:
        return []
    weights = []
    for w in words:
        wt = len(re.sub(r"\W", "", w)) + 1
        if w[-1] in ",;:":
            wt += 1.5
        elif w[-1] in ".?!।…":
            wt += 2.5
        weights.append(wt)
    total, t, out = sum(weights), start, []
    for w, wt in zip(words, weights):
        d = (end - start) * wt / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def build(items, vdir, timing_path):
    """voice_full.wav (0.6 s gap ke saath) + voice_timing.json."""
    silence = bytes(int(E.RATE_HZ * GAP) * 2)
    t, chunks, timing = 0.0, [], []
    for beat_id, name, text in items:
        with wave.open(str(vdir / f"{name}.wav"), "rb") as w:
            dur = w.getnframes() / w.getframerate()
            frames = w.readframes(w.getnframes())
        start, end = t, t + dur
        timing.append({"beat_id": beat_id, "start": round(start, 3), "end": round(end, 3),
                       "estimated": True, "words": word_times(text, start, end)})
        chunks += [frames, silence]
        t = end + GAP
    with wave.open(str(vdir / "voice_full.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(E.RATE_HZ)
        w.writeframes(b"".join(chunks[:-1]))
    timing_path.write_text(json.dumps(timing, indent=2, ensure_ascii=False), "utf-8")
    return timing[-1]["end"]


def main(video_id):
    vid_dir = ROOT / "src/videos" / video_id
    doc = json.loads((vid_dir / "tts_text.json").read_text("utf-8"))
    voice = (os.environ.get("EDGE_VOICE") or doc.get("voice") or E.VOICE_DEFAULT).strip()
    rate = (os.environ.get("EDGE_RATE") or doc.get("rate") or SPEED).strip()
    script = json.loads((vid_dir / "script.json").read_text("utf-8"))
    vdir = ROOT / "public/videos" / video_id / "voice"
    vdir.mkdir(parents=True, exist_ok=True)

    print(f"{E.version_note()} · voice {voice} · rate {rate} · "
          f"pauses {E.SENTENCE_PAUSE}/{GAP} s · trim {E.TRIM} s · {LOUDNORM_LABEL}")

    items, edge, new, cached = [], {}, 0, 0
    for beat in script["beats"]:
        bid = str(beat["id"]).lstrip("b")
        name = f"beat_{int(bid):02d}" if bid.isdigit() else f"beat_{bid}"
        text = (doc["beats"].get(bid) or {}).get("text")
        if not text:
            raise SystemExit(f"beat {bid}: tts_text.json mein text nahi (tts_text_check.py chalao)")
        t0 = time.time()
        got = E.synth_beat(text, voice, rate)
        E.copy_to(got["wav"], vdir / f"{name}.wav")
        edge[bid] = {"dur": round(got["dur"], 3), "words": got["words"]}
        items.append((beat["id"], name, text))
        new += 0 if got["cached"] else 1
        cached += 1 if got["cached"] else 0
        tag = "cache" if got["cached"] else f"{time.time() - t0:.1f}s"
        print(f"  {name}: {got['dur']:.2f} s ({len(got['words'])} word stamps, {tag})")

    total = build(items, vdir, vid_dir / "voice_timing.json")
    (vid_dir / "edge_words.json").write_text(json.dumps({
        "voice": voice, "rate": rate, "tool": E.version_note(),
        "sentence_pause": E.SENTENCE_PAUSE, "beat_gap": GAP, "trim": E.TRIM,
        "loudnorm": E.LOUDNORM, "beats": edge,
    }, indent=1, ensure_ascii=False), "utf-8")
    print(f"voice_full.wav + voice_timing.json + edge_words.json bane | total {total:.1f} s "
          f"| naye {new}, cache se {cached} | voice {voice} rate {rate}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hubble-telescope")
