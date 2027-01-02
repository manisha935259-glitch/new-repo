"""Batch 3 scene spec banata hai: authored scene.json + beat ki auraz se spec.json.

Kya karta hai:
- `src/videos/<scene_id>/scene.json` padhta hai (geometry, camera, labels, notes).
- Har label ka `word` beat ke word_times.json mein dhoondta hai aur `at = spoken - lead`
  likhta hai (label apne shabd se 0.15 s pehle aata hai).
- Captions aur audio (asli beat wav) bhi wahin se banti hain.
- `src/videos/<scene_id>/spec.json` likhta hai — render ke waqt component sirf yahi JSON
  padhta hai (labels, numbers, timings, camera points: sab isi mein).

Usage:
  python pipeline/scene_spec.py scene-lightpath
  python pipeline/scene_spec.py scene-orbit --print
"""
import json
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene_geom as G  # noqa: E402


def norm(word):
    return "".join(ch for ch in str(word).lower() if ch.isalnum())


def wav_sec(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def beat_data(video_id, beat_id):
    base = ROOT / "src/videos" / video_id
    public = ROOT / "public/videos" / video_id
    timing = json.loads((base / "word_times.json").read_text("utf-8"))
    entry = next(e for e in timing["beats"] if str(e["id"]) == str(beat_id))
    wav = public / "voice" / f"beat_{int(beat_id):02d}.wav"
    return entry, wav, wav_sec(wav)


def build(scene_id):
    folder = ROOT / "src/videos" / scene_id
    authored = json.loads((folder / "scene.json").read_text("utf-8"))
    video_id = authored["video_id"]
    beat_id = authored["beat"]
    entry, wav, dur = beat_data(video_id, beat_id)
    scene = dict(authored["scene"])

    words = entry["words"]
    # Batch 3B: scene apne vaakya ke aakhri shabd par khatam hoti hai (+0.3 s),
    # wav ke trailing silence par nahi.
    sentence_end = round(max(float(w["end"]) for w in words), 3)
    pad = float(scene.pop("sentence_pad", 0.3))
    scene["sentence_end"] = sentence_end
    dur = round(sentence_end + pad, 3)
    scene["dur"] = dur
    scene["cam_dur"] = dur   # camera ki raftaar isi lambai ke liye likhi gayi hai
    by_norm = {}
    for w in words:
        by_norm.setdefault(norm(w["text"]), []).append(w)

    labels = []
    for lab in scene["labels"]:
        key = norm(lab["word"])
        hit = by_norm.get(key)
        if not hit:
            sys.exit(f"label '{lab['id']}': word '{lab['word']}' beat {beat_id} mein bola nahi gaya — "
                     f"label hata do (jhooth nahi)")
        spoken = hit[0]["start"]
        at = round(max(0.0, spoken - float(lab.get("lead", 0.15))), 3)
        labels.append({**lab, "at": at, "until": round(dur - 0.1, 3),
                       "spoken": round(spoken, 3),
                       "source": lab.get("source", "nasa")})
    scene["labels"] = labels
    for note in scene.get("notes", []):
        note.setdefault("at", 0.6)
        note["until"] = round(dur - 0.1, 3)

    # Events ledger: har 3 s mein kuch move ya appear hona chahiye (DESIGN.md §3 ka gate)
    events = [{"at": 0.0, "what": "camera move shuru"}]
    for lab in labels:
        events.append({"at": lab["at"], "what": f"label {lab['id']}"})
    for step in (scene.get("rays") or {}).get("steps", []):
        events.append({"at": float(step["at"]), "what": f"ray {step['label']}"})
    for note in scene.get("notes", []):
        events.append({"at": note["at"], "what": f"note {note['id']}"})
    if scene.get("exterior"):
        events.append({"at": float(scene["exterior"].get("fade_from", 1.0)), "what": "model se cutaway par cross-fade"})
    if scene.get("model") and scene["kind"] != "orbit":
        events.append({"at": 0.15, "what": "NASA model bahar se (exterior opening)"})
    if scene["kind"] == "orbit":
        events.append({"at": 0.0, "what": "marker ring par chalta hai (har frame)"})
        events.append({"at": 0.6, "what": "note not-to-scale"})
    tick = float(scene.get("camera_ticks") or 0)
    if tick > 0:
        at = tick
        while at < dur - 0.05:
            events.append({"at": round(at, 2), "what": "camera move jaari (ek hi continuous move)"})
            at += tick
    events.sort(key=lambda e: e["at"])
    scene["events"] = events

    cap_words = []
    for w in words:
        item = {"text": w["text"], "start": round(w["start"], 3), "end": round(w["end"], 3)}
        if w.get("emphasis"):
            item["emphasis"] = w["emphasis"]
        cap_words.append(item)

    spec = {
        "id": scene_id,
        "shots": [
            {
                "id": "s1",
                "dur": round(dur, 3),
                "file": f"scene:{scene['kind']}",
                "motion": {"type": "static"},
                "credit": authored["credit"],
                "scene": scene,
            }
        ],
        "overlays": [],
        "captions": {"style": "clean", "tone": "light", "scrim": 1, "maxWords": 7,
                     "words": cap_words},
        "look": {},
        "audio": {
            "voice": f"videos/{video_id}/voice/{wav.name}",
            "voiceVolume": 1,
            "fadeIn": 0.2,
            "fadeOut": 0.6,
            "voiceParts": [{"at": 0.0, "start": 0.0, "dur": round(dur, 3)}],
        },
    }
    (folder / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return spec


def report(spec):
    sc = spec["shots"][0]["scene"]
    print(f"{spec['id']}: {sc['kind']} · {sc['dur']:.2f} s · labels {len(sc['labels'])} · "
          f"notes {len(sc['notes'])}")
    for lab in sc["labels"]:
        box = G.label_box(lab, lab["at"], sc)
        print(f"  label {lab['id']:<12} '{lab['text']}' at {lab['at']:.2f}s "
              f"(word '{lab['word']}' @ {lab['spoken']:.2f}) box "
              f"({box['x0']:.0f},{box['y0']:.0f})-({box['x1']:.0f},{box['y1']:.0f})")
    for note in sc["notes"]:
        print(f"  note  {note['id']:<12} '{note['text']}' {note['size']} px at "
              f"({note['x']},{note['y']}) from {note['at']:.2f}s")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: scene_spec.py <scene_id> [--print]")
    built = build(sys.argv[1])
    report(built)
