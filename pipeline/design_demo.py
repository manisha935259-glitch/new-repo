#!/usr/bin/env python3
"""design-demo spec banata hai — DESIGN.md Batch 2 ka proof reel.

Voice hubble-telescope ki asli voice_full.wav se aati hai (file chhui nahi jaati,
render ke waqt offset hota hai — pipeline ke `voiceParts` se). Captions bhi hubble
ke usi hisse ke asli word timing se aate hain, isliye screen text aur awaaz kabhi
alag nahi hote.

Chalana:  python3 pipeline/design_demo.py
Likhta hai: src/videos/design-demo/spec.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import design_frame as FRAME  # noqa: E402
SRC = ROOT / "src/videos/hubble-telescope"
OUT = ROOT / "src/videos/design-demo"

CARD_SEC = 2.5
TOTAL = 28.5

# Voice ke tukde: (src_start, len, demo_at) — har tukde ke saath uska asli waqt
SEGMENTS = [
    (0.00, 8.00, 0.00),    # beat 1: "24 April 1990 ..." -> DateLocation
    (54.00, 8.00, 10.50),  # beat 6: "NASA ke mutabik ... 95 minute" -> SourceTag
    (74.00, 8.50, 18.50),  # beat 7: "... secondary mirror ..." -> TermCard
]

# Shots: (file, start_sec, transition_type, motion, crop)
# Batch 2.1: card ke neeche woh shot chunte hain jahan card main object ko na chhue —
# date ka shot b5_3 (khaali aakaash), termcard ka shot b9_2 (right side saaf).
SHOTS = [
    ("b5_3.jpg", 0.0, None, {"type": "pan", "dir": "left", "amount": 0.08, "ease": "linear"}, None),
    ("b9_1.jpg", 3.6, "focusPull", {"type": "pushin", "amount": 0.08, "ease": "linear"}, None),
    ("b6_1.jpg", 6.2, "dissolve", {"type": "pullout", "amount": 0.08, "ease": "linear"}, None),
    ("b15_2.jpg", 7.5, "cut", {"type": "pan", "dir": "right", "amount": 0.08, "ease": "linear"}, None),
    ("b5_2.jpg", 10.5, "cut", {"type": "pushin", "amount": 0.08, "ease": "linear"}, None),
    ("b15_2.jpg", 13.0, "cut", {"type": "pullout", "amount": 0.08, "ease": "linear"}, None),
    ("b13_1.jpg", 15.5, "cut", {"type": "pan", "dir": "left", "amount": 0.08, "ease": "linear"}, None),
    ("b10_2.jpg", 18.5, "lumaFade", {"type": "pushin", "amount": 0.08, "ease": "linear"}, None),
    ("b9_2.jpg", 21.0, "cut", {"type": "pullout", "amount": 0.08, "ease": "linear"}, None),
    ("b11_2.jpg", 25.0, "cut", {"type": "pan", "dir": "right", "amount": 0.08, "ease": "linear"}, None),
    ("b1_1.jpg", 26.5, "matchDissolve", {"type": "pushin", "amount": 0.08, "ease": "linear"}, None),
]

TRANS_DUR = {"cut": 0.0, "dissolve": 0.5, "dipBlack": 0.5, "matchDissolve": 0.8,
             "focusPull": 0.6, "lumaFade": 0.7}

# Cards: (type, word, demo_time_of_word, props) — card 0.15 s pehle aata hai
CARDS = [
    ("datelocation", "24", 0.00, {"date": "24 April 1990"}),
    ("sourcetag", "NASA", 11.80, {"text": "SOURCE: NASA"}),
    ("termcard", "mirror", 21.51,
     {"term": "Secondary mirror", "meaning": "yaani doosre aaine; roshni takrati hai"}),
]
LEAD = 0.15
CARD_DUR = {"datelocation": 3.6, "sourcetag": 3.6, "termcard": 3.6}


def main():
    hubble = json.loads((SRC / "spec.json").read_text("utf-8"))
    media = {m["file"].split("/")[-1]: m for m in
             json.loads((SRC / "media_index.json").read_text("utf-8"))}

    # 1) Shots: agla shot kab shuru hota hai, usse duration nikalta hai
    #    (transition ka overlap isi duration mein shamil hai)
    starts = [s[1] for s in SHOTS] + [TOTAL]
    shots = []
    for k, (fname, start, tr, motion, crop) in enumerate(SHOTS):
        nxt_tr = SHOTS[k + 1][2] if k + 1 < len(SHOTS) else "cut"
        tin_next = TRANS_DUR.get(nxt_tr or "cut", 0.0)
        dur = starts[k + 1] - start + (tin_next if k + 1 < len(SHOTS) else 0.0)
        shot = {"id": f"s{k + 1}", "dur": round(dur, 3),
                "file": f"videos/hubble-telescope/media/{fname}",
                "credit": media.get(fname, {}).get("credit", ""),
                "motion": motion}
        if crop is not None:
            shot["crop"] = crop
        if tr:
            shot["transition"] = {"type": tr, "dur": TRANS_DUR.get(tr, 0.5)}
        shots.append(shot)

    # 2) Voice ke tukde + captions (asli word timing, sirf aage shift)
    parts, words = [], []
    for src_start, length, at in SEGMENTS:
        parts.append({"at": round(at, 3), "start": round(src_start, 3), "dur": round(length, 3)})
        for w in hubble["captions"]["words"]:
            s, e = float(w["start"]), float(w["end"])
            if s < src_start - 1e-6 or e > src_start + length + 1e-6:
                continue
            item = {"text": w["text"], "start": round(at + (s - src_start), 3),
                    "end": round(at + (e - src_start), 3)}
            if w.get("emphasis"):
                item["emphasis"] = w["emphasis"]
            words.append(item)
    words.sort(key=lambda w: w["start"])

    # 3) Cards + chapter card (2.5 s chuppi ke andar)
    overlays = []
    roadmap = json.loads((SRC / "script.json").read_text("utf-8")).get("roadmap") or []
    overlays.append({"t_from": 8.0, "t_to": 8.0 + CARD_SEC, "type": "chaptercard",
                     "props": {"number": 1, "title": roadmap[0] if roadmap else "Demo"},
                     "sync": {"pause": True, "beat": 1}})
    for kind, word, spoken, props in CARDS:
        at = max(0.0, round(spoken - LEAD, 2))
        overlays.append({"t_from": at, "t_to": round(at + CARD_DUR[kind], 3), "type": kind,
                         "props": props,
                         "sync": {"word": word, "spoken": round(spoken, 3),
                                  "source": "whisper"}})
    # Batch 2.1: TermCard / DateLocation main object ko na chhue.
    # Pehle left, phir right (mirror); dono par object ho to card hi nahi.
    for o in list(overlays):
        if o["type"] not in ("datelocation", "termcard"):
            continue
        starts = [(f, t) for f, t, *_ in SHOTS] + [("", TOTAL)]
        pick_shots = [(f, 0.5, 0.0) for (f, t), (_, t1) in zip(starts, starts[1:])
                      if o["t_to"] > t + 0.25 and o["t_from"] < t1 - 0.25]
        side, ok = FRAME.pick_side("hubble-telescope", pick_shots, o["type"])
        if not ok:
            print(f"  !! {o['type']} {o['t_from']:.2f}s: object dono taraf — card hata diya")
            overlays.remove(o)
            continue
        o["props"]["side"] = side
        print(f"  .. {o['type']} {o['t_from']:.2f}-{o['t_to']:.2f}s: side {side}")

    overlays.sort(key=lambda o: float(o["t_from"]))

    spec = {
        "id": "design-demo",
        "shots": shots,
        "overlays": overlays,
        "captions": {"style": "clean", "tone": "light", "scrim": 1, "maxWords": 7, "words": words},
        "look": {"grade": "cold", "strength": 0.35, "grain": 0.08},
        "audio": {"voice": "videos/hubble-telescope/voice/voice_full.wav", "voiceVolume": 1,
                  "fadeIn": 0.2, "fadeOut": 0.6, "voiceParts": parts},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"design-demo: {len(shots)} shots, {len(words)} words, {len(overlays)} overlays")


if __name__ == "__main__":
    main()
