"""scenes.json: 3D scene sirf wahan jahan narration khud usay samjhata hai.

`src/videos/<id>/scenes.json` mein har scene ka:
  - `beat`      : kaun sa beat
  - `sentences` : wahi vaakya (exact text), jo scene ko samjhata hai
  - `min_sec`   : itni chhoti scene na banaye (isse chhoti ho to media shot rehta hai)
  - `sources`   : NASA sources (fact + URL)
  - `scene`     : authored block (camera, lights, labels, optics/earth, subject, notes)

Director isme se:
  - vaakya ka asli waqt word_times.json se nikalta hai (sirf usi vaakya par scene chalti hai),
  - labels ko bole gaye shabd par tikata hai (0.15 s pehle),
  - `cam_dur` = poore beat ki scene-lambai, taaki camera ki raftaar wahi rahe jo demo
    render mein thi (window chhoti ho to camera tez nahi hota, bas beech mein kat jaata hai),
  - `dur` = window + 0.3 s, max 14 s.
"""
import json
import re
from pathlib import Path

MAX_SCENE = 14.0
LEAD = 0.2          # scene apne pehle shabd se itna pehle shuru
PAD = 0.3           # scene apne aakhri shabd ke baad itni der
LABEL_LEAD = 0.15   # label apne shabd se 0.15 s pehle (Batch 3B)
MIN_EVENT_GAP = 3.0


def norm(word):
    return "".join(ch for ch in str(word).lower() if ch.isalnum())


def load(base):
    path = Path(base) / "scenes.json"
    if not path.exists():
        return {"scenes": []}
    return json.loads(path.read_text("utf-8"))


def _sentences(text):
    """beat text -> [[tokens]] (waqt ke hisaab se, wahi tarika jo voice use karti hai)."""
    parts = [s.strip() for s in re.split(r"(?<=[.?!])\s+", str(text).strip()) if s.strip()]
    return [p.split() for p in parts]


def window(beat_text, sentences, words, scene_id):
    """Kaun se shabd scene ke andar hain -> (i0, i1) word index (i1 exclusive)."""
    toks = _sentences(beat_text)
    flat = [w for s in toks for w in s]
    if len(flat) != len(words):
        raise SystemExit(f"scene {scene_id}: beat ke {len(flat)} shabd, word_times mein "
                         f"{len(words)} — align.py dobara chalao")
    want = [norm(" ".join(s.split())) for s in sentences]
    ranges = [norm(" ".join(s)) for s in toks]
    i0 = None
    for k, r in enumerate(ranges):
        if r == want[0]:
            i0 = k
            break
    if i0 is None:
        raise SystemExit(f"scene {scene_id}: vaakya beat {beat_text[:40]!r} mein nahi mila — "
                         f"scenes.json ka text script se bilkul same rakho")
    if len(want) > 1:
        # baaki vaakya saath-saath hone chahiye
        for j, w in enumerate(want[1:], 1):
            if i0 + j >= len(ranges) or ranges[i0 + j] != w:
                raise SystemExit(f"scene {scene_id}: vaakya {j + 1} scene ke pehle ke baad nahi hai")
    start = sum(len(toks[k]) for k in range(i0))
    end = start + sum(len(toks[k]) for k in range(i0, i0 + len(want)))
    return start, end


def plans(cfg, beats, words_by_beat, speech_start, count, notes):
    """scenes.json -> absolute timeline windows (ek hi beat par ek scene)."""
    out = []
    for entry in cfg.get("scenes") or []:
        sid = entry.get("id") or entry["scene"]["kind"]
        bid = str(entry.get("beat")).lstrip("b")
        i = next((k for k, b in enumerate(beats[:count]) if str(b["id"]).lstrip("b") == bid), None)
        if i is None:
            notes.append(f"scene {sid}: beat {bid} is video mein nahi — skip")
            continue
        sentences = entry.get("sentences") or [entry["sentence"]]
        w0, w1 = window(beats[i]["text"], sentences, words_by_beat[i], sid)
        start = max(speech_start[i], speech_start[i] + float(words_by_beat[i][w0]["start"]) - LEAD)
        end = speech_start[i] + float(words_by_beat[i][w1 - 1]["end"]) + PAD
        if end - start > MAX_SCENE:
            end = start + MAX_SCENE
            notes.append(f"scene {sid}: vaakya {end - start:.1f}s ka tha — {MAX_SCENE:.0f}s par "
                         f"kaat diya (max scene)")
        dur = round(end - start, 3)
        if dur < float(entry.get("min_sec") or 0):
            notes.append(f"scene {sid}: {dur:.1f}s < min_sec {entry.get('min_sec')}s — "
                         f"scene nahi, wahan media shot rahega")
            continue
        out.append({"id": sid, "i": i, "start": round(start, 3), "end": round(end, 3),
                    "dur": dur, "w0": w0, "w1": w1, "entry": entry})
    return out


def _need(sc):
    """Authored animation ka aakhri absolute waqt (scene itni lambi honi chahiye)."""
    need = 1.5
    ext = sc.get("exterior") or {}
    if ext:
        need = max(need, float(ext.get("fade_to", 0)) + 0.3, float(ext.get("cut_in_to", 0)) + 0.3)
    for step in (sc.get("rays") or {}).get("steps", []):
        need = max(need, float(step["at"]) + 1.3)
    for ph in sc.get("subject") or []:
        if float(ph.get("to", 99)) < 90:
            need = max(need, float(ph["to"]) + 0.9)
    return need


def _squeeze(sc, k, dur):
    """Authored absolute waqt ko k guna chhota karo (window chhoti ho to)."""
    ext = sc.get("exterior") or {}
    for key in ("from", "fade_from", "fade_to", "cut_in_from", "cut_in_to"):
        if key in ext:
            ext[key] = round(float(ext[key]) * k, 3)
    for step in (sc.get("rays") or {}).get("steps", []):
        step["at"] = round(min(float(step["at"]) * k, dur - 1.2), 3)
    for ph in sc.get("subject") or []:
        ph["from"] = round(float(ph.get("from", 0)) * k, 3)
        if float(ph.get("to", 99)) < 90:
            ph["to"] = round(float(ph["to"]) * k, 3)
    for note in sc.get("notes") or []:
        note["at"] = round(min(float(note.get("at", 0.6)) * k, dur - 0.5), 3)


def _events(sc, dur):
    ev = [{"at": 0.0, "what": "camera move shuru"}]
    for lab in sc["labels"]:
        ev.append({"at": round(float(lab["at"]), 3), "what": f"label {lab['id']}"})
    for step in (sc.get("rays") or {}).get("steps", []):
        ev.append({"at": round(float(step["at"]), 3), "what": f"ray {step['label']}"})
    for note in sc.get("notes") or []:
        ev.append({"at": round(float(note["at"]), 3), "what": f"note {note['id']}"})
    ext = sc.get("exterior") or {}
    if ext:
        ev.append({"at": round(float(ext.get("fade_from", 1.0)), 3),
                   "what": "model se cutaway par cross-fade"})
    if sc.get("model") and sc.get("kind") != "orbit":
        ev.append({"at": 0.15, "what": "NASA model bahar se (exterior opening)"})
    if sc.get("kind") == "orbit":
        ev.append({"at": 0.0, "what": "marker ring par chalta hai (har frame)"})
    tick = float(sc.get("camera_ticks") or 0)
    at = tick
    while tick > 0 and at < dur - 0.05:
        ev.append({"at": round(at, 2), "what": "camera move jaari (ek hi continuous move)"})
        at += tick
    ev.sort(key=lambda e: e["at"])
    return ev


def block(plan, words, speech_start, notes):
    """Plan -> spec ka `scene` block (labels bole gaye shabdon par, dur window ke andar)."""
    entry, dur, t0 = plan["entry"], plan["dur"], plan["start"]
    sc = json.loads(json.dumps(entry["scene"]))
    sc.pop("sentence_pad", None)
    sc["dur"] = dur
    sc["sentence_end"] = round(dur - PAD, 3)
    sc["narration"] = " ".join(entry.get("sentences") or [entry.get("sentence", "")])
    sc["sources"] = entry.get("sources") or []
    # camera ki raftaar demo jaisi: poora beat jitni der mein camera move likha gaya tha
    full = max(float(w["end"]) for w in words) + PAD
    sc["cam_dur"] = round(max(full, dur), 3)
    # modes ke liye audio ka source: scene spec mein bhi wahi
    win = words[plan["w0"]:plan["w1"]]
    labels = []
    for lab in sc.get("labels") or []:
        hit = next((w for w in win if norm(w["text"]) == norm(lab["word"])), None)
        if hit is None:
            notes.append(f"scene {plan['id']}: label '{lab['id']}' ka shabd "
                         f"'{lab['word']}' is vaakya mein bola nahi gaya — label hata diya")
            continue
        spoken = round(speech_start[plan["i"]] + float(hit["start"]) - t0, 3)
        labels.append({**lab, "spoken": spoken,
                       "at": round(max(0.0, spoken - LABEL_LEAD), 3),
                       "until": round(dur - 0.1, 3),
                       "source": lab.get("source", "nasa")})
    sc["labels"] = labels
    need = _need(sc)
    if dur < need:
        k = round(dur / need, 3)
        _squeeze(sc, k, dur)
        notes.append(f"scene {plan['id']}: window {dur:.1f}s, authored animation {need:.1f}s — "
                     f"{k:.2f}x mein sikoda")
    for note in sc.get("notes") or []:
        note["at"] = round(min(float(note.get("at", 0.6)), dur - 0.5), 3)
        note["until"] = round(dur - 0.1, 3)
    sc["events"] = _events(sc, dur)
    return sc
