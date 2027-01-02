"""`tts_text.json` ki jaanch: sab beats hain, sirf Devanagari, word count milta hai.

Chalane ka tarika:  python pipeline/voice/tts_text_check.py hubble-telescope
Exit 1 = kuch galat (voice banane se pehle theek karo), 0 = theek.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts_map as M  # noqa: E402
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
BAD_CHARS = re.compile(r"[A-Za-z0-9\[\]*_/]")
PAUSE_END = (".", "?", "!")


def load(video_id):
    path = ROOT / "src/videos" / video_id / "tts_text.json"
    if not path.exists():
        raise SystemExit(f"FAIL: {path.relative_to(ROOT)} nahi hai (SCRIPT_RULES.md section 8 dekho)")
    return path, json.loads(path.read_text("utf-8"))


def main(video_id):
    path, doc = load(video_id)
    script = json.loads((ROOT / "src/videos" / video_id / "script.json").read_text("utf-8"))
    beats = doc.get("beats") or {}
    fails, warns = [], []
    if doc.get("video") and doc["video"] != video_id:
        fails.append(f"video field '{doc['video']}' hai, folder '{video_id}' hai")

    for beat in script["beats"]:
        bid = str(beat["id"]).lstrip("b")
        entry = beats.get(bid)
        if not entry or not str(entry.get("text", "")).strip():
            fails.append(f"beat {bid}: tts text nahi hai")
            continue
        text = entry["text"]
        roman = re.sub(r"[\[\]*]", "", beat.get("text", ""))
        if not DEVANAGARI.search(text):
            fails.append(f"beat {bid}: Devanagari nahi mila")
        bad = sorted(set(BAD_CHARS.findall(text)))
        if bad:
            fails.append(f"beat {bid}: Latin/digit {''.join(bad)!r} — number shabdon mein, "
                         f"English term Devanagari phonetics mein likho")
        if "  " in text:
            warns.append(f"beat {bid}: double space")
        if not text.rstrip().endswith(PAUSE_END):
            warns.append(f"beat {bid}: akhir mein pause ('.' ya '?') nahi")
        rw, tw = len(roman.split()), len(text.split())
        if abs(tw - rw) > 3:
            fails.append(f"beat {bid}: shabd {tw} vs script {rw} — bahut zyada farak "
                         f"(number khud 2-3 shabd lete hain, isse zyada nahi)")
        elif tw != rw:
            warns.append(f"beat {bid}: shabd {tw} vs script {rw} (+{tw - rw}) — number ki "
                         f"wajah se theek, alignment mein map karna hoga")

    # Devanagari -> Roman naksha (map) sahi hai?
    for beat in script["beats"]:
        bid = str(beat["id"]).lstrip("b")
        entry = beats.get(bid) or {}
        if not str(entry.get("text", "")).strip():
            continue
        if entry.get("map"):
            ok, bad = M.check(beat.get("text", ""), entry["text"], entry["map"])
            if not ok:
                fails.append(f"beat {bid}: map galat — {bad}")
        else:
            derived = M.derive(beat.get("text", ""), entry["text"])
            ok, bad = M.check(beat.get("text", ""), entry["text"], derived)
            if ok:
                warns.append(f"beat {bid}: map file mein nahi (align khud nikaal lega)")

    extra = [k for k in beats if k not in {str(b["id"]).lstrip("b") for b in script["beats"]}]
    if extra:
        warns.append(f"script mein nahi hain par tts mein hain: {', '.join(sorted(extra))}")

    voice = str(doc.get("voice") or "")
    if voice and not voice.lower().endswith("neural") and "-" in voice:
        fails.append(f"voice '{voice}' edge-tts ka naam nahi lagta (jaise hi-IN-MadhurNeural)")
    if voice and voice in ("hf_alpha", "hf_beta", "hm_omega", "hm_psi"):
        fails.append(f"voice '{voice}' Kokoro ka naam hai — ab edge-tts chalta hai")
    rate = str(doc.get("rate") or "")
    if rate and not re.match(r"^[+-]\d+%$", rate):
        warns.append(f"rate '{rate}' ka format +0% / -4% jaisa hona chahiye")

    for f in fails:
        print("FAIL:", f)
    for w in warns:
        print("WARN:", w)
    print(f"{video_id}: {len(beats)} beats, {len(fails)} fail, {len(warns)} warn")
    return 1 if fails else 0


if __name__ == "__main__":
    vid = sys.argv[1] if len(sys.argv) > 1 else "hubble-telescope"
    sys.exit(main(vid))
