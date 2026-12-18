"""Beat-wise voice: Gemini 3.8 Flash TTS (Orus), plain. Purani wav dobara nahi banti."""
import base64
import hashlib
import io
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.8-flash-tts"
VOICE = "Orus"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
RATE, CHANNELS, WIDTH = 24000, 1, 2
GAP = 0.3   # beats ke beech chuppi (sec)
WAIT = 13   # free tier: 5 request per minute


def clean(text):
    """Script markup hatao: [Naam] aur *shabd* ke bracket/star."""
    return re.sub(r"\s+", " ", re.sub(r"[\[\]*]", "", text)).strip()


def to_wav(data):
    if data[:4] == b"RIFF":
        return data
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(CHANNELS)
        w.setsampwidth(WIDTH)
        w.setframerate(RATE)
        w.writeframes(data)
    return buf.getvalue()


def synth(text, key):
    """Returns (wav_bytes, status). status: ok | quota | error"""
    body = {
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"voice": VOICE}},
        },
    }
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    for attempt in range(3):
        try:
            r = requests.post(URL, headers=headers, json=body, timeout=180)
        except requests.RequestException as e:
            print(f"  ! network: {type(e).__name__}")
            time.sleep(10)
            continue
        if r.status_code == 200:
            try:
                part = r.json()["candidates"][0]["content"]["parts"][0]
                return to_wav(base64.b64decode(part["inlineData"]["data"])), "ok"
            except (KeyError, IndexError, ValueError, TypeError):
                print("  ! response mein audio nahi mila")
                return None, "error"
        msg = ""
        try:
            msg = str(r.json().get("error", {}).get("message", ""))[:200]
        except ValueError:
            pass
        print(f"  ! HTTP {r.status_code}: {msg}")
        if r.status_code == 429:
            if attempt == 0:
                time.sleep(45)
                continue
            return None, "quota"
        if r.status_code >= 500:
            time.sleep(10)
            continue
        return None, "error"
    return None, "error"


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (CHANNELS, WIDTH, RATE):
            raise ValueError(f"{path.name}: 24kHz mono 16-bit nahi hai")
        return w.readframes(w.getnframes()), w.getnframes() / RATE


def word_times(text, start, end):
    """Andaaza: shabd ki lambai aur viraam ke hisaab se time baanto."""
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
    silence = bytes(int(RATE * GAP) * CHANNELS * WIDTH)
    t, chunks, timing = 0.0, [], []
    for beat_id, name, text in items:
        frames, dur = read_wav(vdir / f"{name}.wav")
        start, end = t, t + dur
        timing.append({
            "beat_id": beat_id, "start": round(start, 3), "end": round(end, 3),
            "estimated": True, "words": word_times(text, start, end),
        })
        chunks += [frames, silence]
        t = end + GAP
    with wave.open(str(vdir / "voice_full.wav"), "wb") as w:
        w.setnchannels(CHANNELS)
        w.setsampwidth(WIDTH)
        w.setframerate(RATE)
        w.writeframes(b"".join(chunks[:-1]))
    timing_path.write_text(json.dumps(timing, indent=2, ensure_ascii=False), "utf-8")
    return timing[-1]["end"]


def main(video_id):
    key = os.environ.get("GEMINI_KEY", "").strip()
    max_calls = int(os.environ.get("MAX_CALLS") or 5)
    vid_dir = ROOT / "src/videos" / video_id
    script = json.loads((vid_dir / "script.json").read_text("utf-8"))
    vdir = ROOT / "public/videos" / video_id / "voice"
    vdir.mkdir(parents=True, exist_ok=True)
    cache_path = vdir / "cache.json"
    cache = json.loads(cache_path.read_text("utf-8")) if cache_path.exists() else {}

    items, pending, changed = [], [], []
    calls, stopped = 0, False

    for beat in script["beats"]:
        num = str(beat["id"]).lstrip("b")
        name = f"beat_{int(num):02d}" if num.isdigit() else f"beat_{num}"
        text = clean(beat.get("text", ""))
        if not text:
            print(f"Beat {beat['id']}: text khali, skip")
            continue
        items.append((beat["id"], name, text))
        h = hashlib.md5(text.encode("utf-8")).hexdigest()[:12]
        path = vdir / f"{name}.wav"

        if path.exists():
            if cache.get(name, h) != h:
                changed.append(name)
            cache.setdefault(name, h)
            continue
        if stopped or calls >= max_calls:
            pending.append(name)
            continue
        if not key:
            sys.exit("GEMINI_KEY secret nahi mila")
        if calls:
            time.sleep(WAIT)
        print(f"Beat {beat['id']}: awaaz bana raha hoon...")
        wav, status = synth(text, key)
        calls += 1
        if wav:
            path.write_bytes(wav)
            cache[name] = h
        else:
            pending.append(name)
            if status == "quota":
                stopped = True
                print("  ! Aaj ki free limit khatam. Kal dobara run karo.")

    cache_path.write_text(json.dumps(cache, indent=2), "utf-8")

    done = len(items) - len(pending)
    lines = [f"Beats ready: {done}/{len(items)}"]
    if pending:
        lines.append("Baaki: " + ", ".join(pending) + " (workflow dobara chalao)")
    elif items:
        try:
            total = build(items, vdir, vid_dir / "voice_timing.json")
            lines.append(f"voice_full.wav + voice_timing.json bane | total {total:.1f} sec")
        except (ValueError, wave.Error) as e:
            lines.append(f"Build fail: {e}")
    if changed:
        lines.append("Text badla par purani wav hai: " + ", ".join(changed)
                     + " (wav delete karke dobara chalao)")
    summary = " | ".join(lines)
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
