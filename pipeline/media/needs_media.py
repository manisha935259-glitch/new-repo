"""Media stage chalana hai ya nahi.

Zaroorat jab: media_index.json ya media_gate.json nahi hai, script.json badla
hai, ya pichhle run mein kuch beats khali reh gaye the.
Exit 0 = media chalao, exit 1 = zaroorat nahi.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(video_id):
    base = ROOT / "src/videos" / video_id
    script = base / "script.json"
    if not script.exists():
        sys.exit(f"script.json nahi mila: {script}")
    gate_file = base / "media_gate.json"
    index_file = base / "media_index.json"
    if not gate_file.exists() or not index_file.exists():
        print("media: pehli baar (index/gate nahi)")
        return 0
    try:
        gate = json.loads(gate_file.read_text("utf-8"))
        index = json.loads(index_file.read_text("utf-8"))
    except ValueError:
        print("media: index/gate padha nahi gaya")
        return 0
    sha = hashlib.md5(script.read_bytes()).hexdigest()
    if gate.get("script_md5") != sha:
        print("media: script.json badla hai")
        return 0
    if gate.get("missing_beats"):
        print("media: khali beats the: " + ", ".join(map(str, gate["missing_beats"])))
        return 0
    if not index:
        return 0
    print("media: pehle se taiyaar")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
