"""script.txt (plain text) ko script.json mein badalta hai.
Script ka text koi AI nahi badalta. Gemini sirf har beat ke media-search fields banata hai."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
HEAD = re.compile(r"^\[(\d+)\]\s*([^|]+)\|([^|]+)\|(.+)$")
META = re.compile(r"^(TITLE|ROADMAP|TARGET|TERMS|VERIFY|SOURCES)\s*:\s*(.*)$", re.I)
DATA_TYPES = {"number", "scale", "text"}

PROMPT = """You prepare media-search fields for a Hinglish space documentary.
For each beat below return ONLY a JSON array, one object per beat, same ids:
{"id": int, "keywords": [...], "must": [], "avoid": [...], "title_must": [...], "kind": "photo", "mood": false}

Rules:
- keywords: list of 2-3 simple English search phrases, each 2-4 words, the kind of words found in real NASA photo titles (e.g. "Voyager 1 launch", "Golden Record", "Jupiter Great Red Spot"). No Hinglish. No abstract words like display, counter, gauge, telemetry.
- Only beats with type "footage" need real keywords. For other types (diagram, model3d, number, scale, text) give 1 generic space keyword such as "nebula" or "solar system" (stock background only) and title_must [].
- must: always [] unless one exact word must appear in the title.
- avoid: 1-4 words that exclude wrong results (e.g. "Voyager 2" when the beat is about Voyager 1, "artist concept", "cartoon").
- title_must: ["Voyager"] only when the beat is about the Voyager spacecraft itself; otherwise [].
- kind: "photo" by default (NASA has few real Voyager videos). "video" only for generic space footage. "any" if unsure.
- mood: false, unless the beat is pure feeling with no real object.
- keywords, must, avoid, title_must are always JSON lists, never text.

Beats:
"""


def parse(txt):
    meta, beats, cur = {}, [], None
    for raw in txt.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line:
            continue
        m = HEAD.match(line)
        if m:
            cur = {"id": int(m.group(1)), "chapter": m.group(2).strip().lower(),
                   "type": m.group(3).strip().lower(), "scene": m.group(4).strip(),
                   "text": ""}
            beats.append(cur)
            continue
        k = META.match(line)
        if k:
            meta[k.group(1).upper()] = k.group(2).strip()
            cur = None
            continue
        if cur is not None:
            cur["text"] = (cur["text"] + " " + line).strip()
        else:
            print(f"  ! ye line samajh nahi aayi, chhod di: {line[:40]}")
    return meta, beats


def pipes(s):
    return [p.strip() for p in (s or "").split("|") if p.strip()]


def as_list(x):
    if isinstance(x, list):
        return [str(i).strip() for i in x if str(i).strip()]
    s = str(x or "").strip()
    return [s] if s else []


def call_gemini(prompt, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    for i in range(5):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=120)
        except requests.RequestException as e:
            print(f"  ! request fail: {type(e).__name__}")
            time.sleep(5 * (i + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            wait = 20 * (i + 1)
            print(f"  ! Gemini {r.status_code}, {wait} sec ruk ke dobara")
            time.sleep(wait)
            continue
        if r.status_code != 200:
            hint = " (model ka naam galat ho sakta hai)" if r.status_code == 404 else ""
            sys.exit(f"Gemini error {r.status_code}{hint}: {r.text[:300]}")
        try:
            parts = r.json()["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
            data = json.loads(text)
            if isinstance(data, list):
                return data
        except (KeyError, IndexError, ValueError, TypeError):
            pass
        print("  ! Gemini ka jawab samajh nahi aaya, dobara")
        time.sleep(5)
    sys.exit("Gemini kaam nahi kar paaya. Thodi der baad dobara chalao.")


def main(video_id):
    base = ROOT / "src/videos" / video_id
    src = base / "script.txt"
    if not src.exists():
        sys.exit(f"{src.relative_to(ROOT)} nahi mili. Pehle script wahan daalo.")
    key = os.environ.get("GEMINI_KEY", "").strip()
    if not key:
        sys.exit("GEMINI_KEY secret nahi mila")

    meta, beats = parse(src.read_text("utf-8"))
    if not beats:
        sys.exit("Koi beat nahi mila. Har beat ki pehli line aisi ho: [1] hook | footage | kya dikhana hai")
    ids = [b["id"] for b in beats]
    if len(set(ids)) != len(ids):
        sys.exit("Beat id dohre hain")

    print(f"{len(beats)} beats mile. Gemini se media fields banwa rahe hain...")
    payload = [{"id": b["id"], "type": b["type"], "scene": b["scene"], "text": b["text"][:240]}
               for b in beats]
    got = {}
    for item in call_gemini(PROMPT + json.dumps(payload, ensure_ascii=False), key):
        if isinstance(item, dict) and isinstance(item.get("id"), int):
            got[item["id"]] = item

    out_beats = []
    for b in beats:
        g = got.get(b["id"], {})
        kw = as_list(g.get("keywords"))
        if not kw:
            print(f"  ! beat {b['id']}: Gemini se keywords nahi mile, scene se bana rahe hain")
            kw = [" ".join(b["scene"].split()[:3])] if b["scene"] else []
        kind = str(g.get("kind", "photo")).lower()
        if kind not in ("photo", "video", "any"):
            kind = "photo"
        out_beats.append({
            "id": b["id"],
            "chapter": b["chapter"],
            "text": b["text"],
            "show": {"type": b["type"], "scene": b["scene"],
                     "data": b["scene"] if b["type"] in DATA_TYPES else ""},
            "visual": {
                "keywords": kw,
                "must": as_list(g.get("must")),
                "avoid": as_list(g.get("avoid")),
                "title_must": as_list(g.get("title_must")),
                "kind": kind,
                "mood": bool(g.get("mood", False)),
            },
        })

    terms = []
    for p in pipes(meta.get("TERMS")):
        m = re.match(r"(.+?)\s*=\s*(?:beat\s*)?(\d+)", p, re.I)
        if m:
            terms.append({"term": m.group(1).strip(), "explained_in": int(m.group(2))})
    tm = re.search(r"\d+", meta.get("TARGET", ""))
    data = {
        "title": meta.get("TITLE") or video_id,
        "roadmap": pipes(meta.get("ROADMAP")),
        "terms": terms,
        "verify": pipes(meta.get("VERIFY")),
        "sources": pipes(meta.get("SOURCES")),
        "target_sec": int(tm.group(0)) if tm else 180,
        "beats": out_beats,
    }

    out = base / "script.json"
    if out.exists():
        shutil.copy(out, base / "script.prev.json")
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")
    print(f"script.json ban gayi ({len(out_beats)} beats). Ab jaanch:")
    check = ROOT / "pipeline/script/check_script.py"
    sys.exit(subprocess.call([sys.executable, str(check), str(out)]))


if __name__ == "__main__":
    main(sys.argv[1])
