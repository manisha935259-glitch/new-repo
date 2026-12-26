"""Director v0: script + voice + media -> spec.json (bina Gemini, sirf rules)."""
import io
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FADE = 0.5          # beat badalne par dissolve
MAX_SHOT = 7.5      # isse lamba beat ho to do ya zyada shot
BAD_TITLE = re.compile(r"\b(logo|insignia|emblem|mission patch|title card|bumper)\b", re.I)
NOTES = []


def wav_sec(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def is_dark(img):
    px = img.convert("L").resize((160, 90)).tobytes()
    return sum(p < 32 for p in px) / len(px) >= 0.98


def usable(item, skip):
    path = ROOT / "public" / item["file"]
    if path.name in skip or not path.exists() or BAD_TITLE.search(item.get("title") or ""):
        return False
    try:
        if item["kind"] != "video":
            return not is_dark(Image.open(path))
        dark = 0
        for frac in (0.1, 0.4, 0.7):
            cmd = ["ffmpeg", "-v", "error", "-ss", str(item.get("duration", 3) * frac), "-i", str(path),
                   "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
            dark += is_dark(Image.open(io.BytesIO(subprocess.check_output(cmd))))
        return dark < 2
    except Exception:
        return False


def clean(text):
    return re.sub(r"[\[\]*]", "", text).strip()


def words_for(text, start, dur):
    """Word timing andaaza: lambe shabd ko zyada time."""
    out, mode = [], None
    for raw in text.split():
        if "[" in raw:
            mode = "name"
        elif raw.lstrip("(\"'").startswith("*") and mode is None:
            mode = "key"
        word = clean(raw)
        if word:
            emphasis = mode or ("num" if any(c.isdigit() for c in word) else None)
            weight = len(word) + 2 + (4 if word[-1] in ".?!" else 0)
            out.append((word, emphasis, weight))
        if (mode == "name" and "]" in raw) or (mode == "key" and raw.rstrip(".,?!:;\"')").endswith("*")):
            mode = None
    total = sum(w for _, _, w in out) or 1
    result, t = [], start
    for word, emphasis, weight in out:
        step = dur * weight / total
        item = {"text": word, "start": round(t, 3), "end": round(t + step, 3)}
        if emphasis:
            item["emphasis"] = emphasis
        result.append(item)
        t += step
    return result


def to_number(value):
    m = re.search(r"-?\d[\d,]*(\.\d+)?", str(value))
    if not m:
        return None
    n = float(m.group().replace(",", ""))
    return int(n) if n.is_integer() else n


def decimals(*nums):
    return 0 if all(isinstance(n, int) for n in nums) else 1


def overlay_for(show):
    """show.type ke hisaab se style; data samajh na aaye to None."""
    kind, data = show.get("type"), show.get("data")
    d = data if isinstance(data, dict) else {}
    if kind == "number":
        n = to_number(d.get("value", "" if d else data))
        if n is None:
            return None
        return "bignumber", {"value": n, "decimals": decimals(n), "prefix": d.get("prefix", ""),
                             "unit": d.get("unit", ""), "label": d.get("label", "")}
    if kind == "scale":
        a, b = d.get("a"), d.get("b")
        if not (isinstance(a, dict) and isinstance(b, dict)):
            return None
        na, nb = to_number(a.get("value")), to_number(b.get("value"))
        if na is None or nb is None:
            return None
        return "statcompare", {"a": {"value": na, "label": a.get("label", "")},
                               "b": {"value": nb, "label": b.get("label", "")},
                               "decimals": decimals(na, nb), "unit": d.get("unit", "")}
    if kind == "text":
        if d.get("date"):
            return "datestamp", {"text": str(d["date"])}
        text = d.get("text") or d.get("title") or d.get("label") or (data if isinstance(data, str) else "")
        if text:
            return "kicker", {"text": clean(str(text))}
    return None


def pick(pools, i, chapters, used, need, last):
    """Pehle apne beat ki file, phir paas wale beat ki bachi hui, aakhir mein repeat."""
    order = sorted(range(len(pools)), key=lambda j: (j != i, chapters[j] != chapters[i], abs(j - i)))
    items = [m for j in order for m in pools[j]]
    fits = [m for m in items if m["kind"] != "video" or m.get("duration", 0) >= need + 0.2]
    fresh = [m for m in fits if m["file"] not in used]
    if fresh:
        return fresh[0]
    again = [m for m in fits if m["file"] != last]
    return min(again, key=lambda m: used[m["file"]]) if again else None


def register(video_id):
    name = re.sub(r"-(\w)", lambda m: m.group(1).upper(), video_id)
    path = ROOT / "src/videos/index.ts"
    src = path.read_text("utf-8")
    if f"'./{video_id}'" in src:
        return
    new, count = re.subn(r"(\bVIDEOS\b[^=]*=\s*\[)", lambda m: f"{m.group(1)}{name}, ", src, count=1)
    if not count:
        sys.exit("src/videos/index.ts mein VIDEOS list nahi mili. Wo file chat mein bhejo.")
    path.write_text(f"import {{VIDEO as {name}}} from './{video_id}';\n" + new, "utf-8")


def main(video_id, limit=0):
    base = ROOT / "src/videos" / video_id
    public = ROOT / "public/videos" / video_id
    script = json.loads((base / "script.json").read_text("utf-8"))
    beats = script["beats"]
    index = json.loads((base / "media_index.json").read_text("utf-8"))

    wavs = sorted((public / "voice").glob("beat_*.wav"), key=lambda p: int(re.sub(r"\D", "", p.stem)))
    full = public / "voice/voice_full.wav"
    if len(wavs) != len(beats) or not full.exists():
        sys.exit(f"Voice adhoori: {len(wavs)} wav, {len(beats)} beats, voice_full: {full.exists()}")
    lengths = [wav_sec(p) for p in wavs]
    total = wav_sec(full)
    gap = max(0.0, (total - sum(lengths)) / max(len(beats) - 1, 1))

    skip_file = base / "skip.txt"
    skip = set(skip_file.read_text("utf-8").split()) if skip_file.exists() else set()
    pools = []
    for beat in beats:
        items = [m for m in index if str(m["beat_id"]) == str(beat["id"]).lstrip() and usable(m, skip)]
        if not items:  # script mein "b3" aur index mein 3 jaisa farak
            num = re.sub(r"\D", "", str(beat["id"]))
            items = [m for m in index if re.sub(r"\D", "", str(m["beat_id"])) == num and usable(m, skip)]
        items.sort(key=lambda m: (bool(m.get("low_res")), m["kind"] != "video", -m.get("width", 0)))
        pools.append(items)
    if not any(pools):
        sys.exit("Koi kaam ki media nahi mili")

    count = min(limit, len(beats)) if limit > 0 else len(beats)
    chapters = [b.get("chapter", "") for b in beats]
    starts, t = [], 0.0
    for length in lengths:
        starts.append(t)
        t += length + gap
    end = total if count == len(beats) else starts[count]

    cuts, overlays, words, segments, seen_chapters = [], [], [], [], set()
    for i, beat in enumerate(beats[:count]):
        s, length = starts[i], lengths[i]
        stop = starts[i + 1] if i + 1 < count else end
        n = max(1, math.ceil((stop - s) / MAX_SHOT))
        cuts += [(i, s + (stop - s) * k / n, k == 0) for k in range(n)]
        words += words_for(beat["text"], s, length)
        segments.append([round(s, 2), round(s + length, 2)])

        chapter, offset = chapters[i], 0.3
        m = re.fullmatch(r"c(\d+)", chapter)
        if m and chapter not in seen_chapters:
            seen_chapters.add(chapter)
            num = int(m.group(1))
            roadmap = script.get("roadmap", [])
            if num <= len(roadmap):
                overlays.append({"t_from": round(s + 0.2, 2), "t_to": round(s + min(2.8, length), 2),
                                 "type": "chaptercard", "props": {"number": num, "title": roadmap[num - 1]}})
                offset = 3.0
        show = beat.get("show") or {}
        found = overlay_for(show)
        if found and length > offset + 1.5:
            overlays.append({"t_from": round(s + offset, 2), "t_to": round(s + min(offset + 4, length), 2),
                             "type": found[0], "props": found[1]})
        elif show.get("type") in ("diagram", "model3d"):
            NOTES.append(f"Beat {beat['id']}: {show['type']} baad mein ({show.get('scene', '')})")
        elif show.get("type") in ("number", "scale", "text"):
            NOTES.append(f"Beat {beat['id']}: overlay nahi laga, data = {json.dumps(show.get('data'))[:120]}")

    shots, used, last = [], {}, None
    motions = [{"type": "pushin"}, {"type": "pan", "dir": "left"}, {"type": "pullout"}, {"type": "pan", "dir": "right"}]
    for k, (i, at, new_beat) in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else None
        dur = (nxt[1] - at + (FADE if nxt[2] else 0)) if nxt else end - at
        item = pick(pools, i, chapters, used, dur, last)
        shot = {"id": f"s{k + 1}", "dur": round(dur, 3),
                "file": item["file"] if item else f"placeholder:{k % 4 + 1}"}
        if item:
            last = item["file"]
            used[last] = used.get(last, 0) + 1
            shot["credit"] = item.get("credit", "")
            shot["motion"] = {"type": "static"} if item["kind"] == "video" else motions[k % 4]
        if new_beat and k:
            shot["transition"] = {"type": "dissolve", "dur": FADE}
        shots.append(shot)

    audio = {"voice": f"videos/{video_id}/voice/voice_full.wav", "voiceVolume": 1,
             "fadeIn": 0.3, "fadeOut": 1.5}
    for name in ("music.mp3", "music.wav"):
        if (ROOT / "public/audio" / name).exists():
            audio.update({"music": f"audio/{name}", "musicVolume": 0.25,
                          "duck": {"amount": 0.35, "segments": segments}})
            break

    spec = {"id": video_id, "shots": shots, "overlays": overlays,
            "captions": {"style": "clean", "words": words, "maxWords": 7},
            "look": {"grade": "cold", "strength": 0.35, "grain": 0.08}, "audio": audio}
    (base / "spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), "utf-8")
    (base / "index.ts").write_text(
        "import spec from './spec.json';\nimport type {VideoSpec} from '../../engine/types';\n"
        "export const VIDEO: VideoSpec = spec as unknown as VideoSpec;\n", "utf-8")
    register(video_id)

    repeats = sum(v - 1 for v in used.values())
    empty = sum(s["file"].startswith("placeholder") for s in shots)
    report = [f"Beats {count}/{len(beats)} | {end:.1f} sec | {len(shots)} shots | repeat {repeats} | "
              f"khali {empty} | overlays {len(overlays)} | music {'haan' if 'music' in audio else 'nahi'}"] + NOTES
    print("\n".join(report))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n\n".join(report) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
