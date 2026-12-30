"""Round 2 (naye search shabd) chahiye? Exit 0 = haan."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(video_id):
    gate_file = ROOT / "src/videos" / video_id / "media_gate.json"
    if not gate_file.exists():
        return 1
    try:
        gate = json.loads(gate_file.read_text("utf-8"))
    except ValueError:
        return 1
    missing = gate.get("missing_beats") or []
    if missing:
        print("khali beats: " + ", ".join(map(str, missing)))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
