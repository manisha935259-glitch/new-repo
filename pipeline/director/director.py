#!/usr/bin/env python3
"""Director v1: script + media_index + voice_timing -> spec.json (VideoSpec)."""
import json
import re
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
VIDEOS = ROOT / "src" / "videos"

DEFAULT_STYLE = {
    "tail": 2.0,
    "target_shot": 5.0,
    "min_shot": 3.0,
    "transition": {"type": "dissolve", "dur": 0.8},
    "look": {"grade": "cold", "strength": 0.4, "grain": 0.08},
    "music": {
        "file": "audio/test-music.wav",
        "volume": 0.2,
        "fadeIn": 2,
        "fadeOut": 3,
    },
    "duck": {"amount": 0.35},
    "caption": {"style": "clean", "maxWords": 6},
}

MOTIONS = [("pushin", None), ("pan", "left"), ("pullout", None), ("pan", "right")]


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def deep_merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def bid(x):
    m = re.search(r"\d+", str(x))
    return int(m.group()) if m else str(x)


def pub_path(f):
    f = str(f).replace("\\", "/").lstrip("/")
    return f[7:] if f.startswith("public/") else f


def resolve_media(vid, f):
    p = pub_path(f)
    if (PUBLIC / p).exists():
        return p
    alt = f"videos/{vid}/media/{Path(p).name}"
    if (PUBLIC / alt).exists():
        return alt
    return None


def load_timing(vt):
    if isinstance(vt, dict):
        if isinstance(vt.get("beats"), list):
            vt = vt["beats"]
        else:
            vt = [
                dict(v, beat_id=v.get("beat_id", k))
                for k, v in vt.items()
                if isinstance(v, dict)
            ]
    out = {}
    for r in vt:
        out[bid(r.get("beat_id", r.get("id")))] = r
    return out


def parse_markup(text):
    """Script text -> [(word, emphasis)]. [Naam]=name, *shabd*=key, digits=num."""
    toks = []
    for m in re.finditer(r"\[([^\]]+)\]|\*([^*]+)\*|(\S+)", text):
        if m.group(1):
            for w in m.group(1).split():
                toks.append((w, "name"))
        elif m.group(2):
            for w in m.group(2).split():
                toks.append((w, "key"))
        else:
            w = m.group(3)
            if not re.search(r"\w", w):
                continue
            toks.append((w, "num" if re.search(r"\d", w) else None))
    return toks


def beat_words(plan, warns):
    rec = plan["rec"]
    words = rec.get("words", [])
    off = 0.0
    if words and float(words[0]["start"]) < float(rec["start"]) - 0.05:
        off = float(rec["start"])  # beat-relative timings
    marks = parse_markup(plan["text"])
    use_marks = len(marks) == len(words)
    if not use_marks:
        warns.append(
            f"beat {plan['k']}: script words={len(marks)} timing words={len(words)}, "
            "markup skip (sirf digits auto)"
        )
    out = []
    for i, w in enumerate(words):
        t = str(w.get("text", w.get("word", ""))).strip("[]*")
        item = {
            "text": t,
            "start": round(float(w["start"]) + off, 3),
            "end": round(float(w["end"]) + off, 3),
        }
        emp = marks[i][1] if use_marks else ("num" if re.search(r"\d", t) else None)
        if emp:
            item["emphasis"] = emp
        out.append(item)
    return out


def patch_videos_index(vid):
    name = "V_" + re.sub(r"[^A-Za-z0-9]", "_", vid)
    imp = f"import {{VIDEO as {name}}} from './{vid}';"
    p = VIDEOS / "index.ts"
    src = p.read_text(encoding="utf-8")
    if imp in src:
        print("src/videos/index.ts: pehle se juda hai")
        return
    m = re.search(r"(export\s+const\s+VIDEOS[^=]*=\s*\[)(.*?)(\])", src, re.S)
    if not m:
        print("WARN: VIDEOS list nahi mili. Haath se jodo:")
        print("  " + imp)
        print(f"  VIDEOS list me {name} add karo")
        return
    inner = m.group(2).rstrip()
    if inner and not inner.endswith(","):
        inner += ","
    new_list = m.group(1) + inner + f"\n  {name},\n" + m.group(3)
    src = src[: m.start()] + new_list + src[m.end():]
    lines = src.split("\n")
    last = max((i for i, l in enumerate(lines) if l.startswith("import ")), default=-1)
    lines.insert(last + 1, imp)
    p.write_text("\n".join(lines), encoding="utf-8")
    print("src/videos/index.ts: update ho gaya")


def main(vid):
    d = VIDEOS / vid
    script = load(d / "script.json")
    beats = script["beats"] if isinstance(script, dict) else script
    idx = load(d / "media_index.json")
    if isinstance(idx, dict):
        idx = idx.get("items") or idx.get("media") or []
    timing = load_timing(load(d / "voice_timing.json"))
    style = DEFAULT_STYLE
    if (d / "style.json").exists():
        style = deep_merge(style, load(d / "style.json"))

    errors, warns = [], []

    by_beat = {}
    for m in idx:
        by_beat.setdefault(bid(m.get("beat_id", m.get("beat"))), []).append(m)

    voice_rel = f"videos/{vid}/voice/voice_full.wav"
    wav_dur = 0.0
    try:
        with wave.open(str(PUBLIC / voice_rel)) as w:
            wav_dur = w.getnframes() / w.getframerate()
    except Exception as e:
        warns.append(f"voice wav nahi padhi: {e}")

    plans = []
    for b in beats:
        k = bid(b["id"])
        rec = timing.get(k)
        if not rec:
            errors.append(f"beat {k}: voice_timing me nahi hai")
            continue
        plans.append(
            {
                "k": k,
                "start": float(rec["start"]),
                "end": float(rec["end"]),
                "rec": rec,
                "text": b.get("text", ""),
            }
        )
    if errors:
        fail(errors)

    plans[0]["start"] = 0.0
    for a, b in zip(plans, plans[1:]):
        if b["start"] <= a["start"]:
            errors.append(f"beat {b['k']}: start time order galat")
    if errors:
        fail(errors)

    voice_end = max(max(p["end"] for p in plans), wav_dur)
    total = round(voice_end + style["tail"], 2)

    # ---- shots plan
    raw = []
    for i, p in enumerate(plans):
        nxt = plans[i + 1]["start"] if i + 1 < len(plans) else total
        win = nxt - p["start"]
        items = []
        for m in by_beat.get(p["k"], []):
            rp = resolve_media(vid, m.get("file"))
            if rp:
                items.append((rp, m))
            else:
                warns.append(f"beat {p['k']}: file nahi mili {m.get('file')}")
        if items:
            n = max(1, min(len(items), round(win / style["target_shot"])))
            while n > 1 and win / n < style["min_shot"]:
                n -= 1
        else:
            warns.append(f"beat {p['k']}: media nahi, placeholder lagaya")
            n = 1
        for j in range(n):
            raw.append(
                {
                    "beat": p["k"],
                    "j": j,
                    "t": p["start"] + j * win / n,
                    "item": items[j] if items else None,
                }
            )

    for i, s in enumerate(raw):
        s["span"] = (raw[i + 1]["t"] if i + 1 < len(raw) else total) - s["t"]
    T = float(style["transition"]["dur"])
    for i, s in enumerate(raw):
        s["tin"] = (
            0.0 if i == 0 else round(min(T, 0.35 * min(raw[i - 1]["span"], s["span"])), 2)
        )
    for i, s in enumerate(raw):
        nt = raw[i + 1]["tin"] if i + 1 < len(raw) else 0.0
        s["dur"] = round(s["span"] + nt, 2)
        if s["dur"] <= s["tin"] + nt + 0.3:
            errors.append(f"shot {i}: dur {s['dur']} transition ke liye bahut chhoti")

    shots = []
    mi = 0
    for i, s in enumerate(raw):
        shot = {"id": f"b{s['beat']}_{s['j'] + 1}", "dur": s["dur"]}
        if s["item"]:
            rp, m = s["item"]
            shot["file"] = rp
            if m.get("credit"):
                shot["credit"] = m["credit"]
            if m.get("kind") == "video":
                shot["motion"] = {"type": "static"}
                cd = m.get("duration")
                if cd and s["dur"] > float(cd):
                    warns.append(
                        f"{shot['id']}: clip {cd}s, shot {s['dur']}s (end me freeze ho sakta hai)"
                    )
            else:
                t, dr = MOTIONS[mi % len(MOTIONS)]
                mi += 1
                shot["motion"] = {"type": t}
                if dr:
                    shot["motion"]["dir"] = dr
        else:
            shot["file"] = f"placeholder:{s['beat']}"
        if s["tin"] > 0:
            shot["transition"] = {"type": style["transition"]["type"], "dur": s["tin"]}
        shots.append(shot)

    # ---- captions
    cap_words = []
    for p in plans:
        cap_words += beat_words(p, warns)

    # ---- audio
    audio = {}
    if (PUBLIC / voice_rel).exists():
        audio["voice"] = voice_rel
        audio["voiceVolume"] = 1
    mu = style["music"]
    if mu and mu.get("file"):
        audio["music"] = mu["file"]
        audio["musicVolume"] = mu.get("volume", 0.2)
        audio["fadeIn"] = mu.get("fadeIn", 2)
        audio["fadeOut"] = mu.get("fadeOut", 3)
        audio["duck"] = style["duck"]

    spec = {
        "id": vid,
        "shots": shots,
        "captions": {
            "style": style["caption"]["style"],
            "maxWords": style["caption"]["maxWords"],
            "words": cap_words,
        },
        "look": style["look"],
        "audio": audio,
    }

    # ---- verify
    calc = sum(s["dur"] for s in shots) - sum(
        s.get("transition", {}).get("dur", 0) for s in shots
    )
    if abs(calc - total) > 0.15:
        errors.append(f"total mismatch: shots={calc:.2f} voice+tail={total}")
    for s in shots:
        if not s["file"].startswith("placeholder:") and not (PUBLIC / s["file"]).exists():
            errors.append(f"file missing: {s['file']}")
    if errors:
        fail(errors)

    (d / "spec.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (d / "index.ts").write_text(
        "import spec from './spec.json';\n"
        "import type {VideoSpec} from '../../engine/types';\n"
        "export const VIDEO: VideoSpec = spec as unknown as VideoSpec;\n",
        encoding="utf-8",
    )
    patch_videos_index(vid)

    print(f"\nVIDEO {vid}: {total}s, {len(shots)} shots, {len(cap_words)} caption words")
    t = 0.0
    for s in shots:
        tin = s.get("transition", {}).get("dur", 0)
        t = t - tin
        mo = s.get("motion", {})
        print(
            f"  {t:6.2f}s  {s['id']:7s} dur={s['dur']:5.2f}  "
            f"{mo.get('type', '-'):8s} {s['file']}"
        )
        t += s["dur"]
    for w in warns:
        print("WARN:", w)


def fail(errors):
    for e in errors:
        print("ERROR:", e)
    sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: director.py <video_id>")
        sys.exit(1)
    main(sys.argv[1])
