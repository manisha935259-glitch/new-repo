"""Proof frames: har chapter card, har number overlay, aur har 3D scene ka frame.

Usage: python pipeline/proof_frames.py <video_id>
Output: har line "frame<TAB>naam" (bash loop isse stills banata hai).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS = 30


def frame_of(sec):
    return max(0, int(round(float(sec) * FPS)))


def main(video_id):
    spec = json.loads((ROOT / "src/videos" / video_id / "spec.json").read_text("utf-8"))
    out = []
    for o in spec.get("overlays") or []:
        kind = o.get("type")
        start, end = float(o["t_from"]), float(o["t_to"])
        if kind == "chaptercard":
            num = (o.get("props") or {}).get("number", "?")
            at = start + min(1.3, (end - start) / 2)
            out.append((frame_of(at), f"chapter-{num}"))
        elif kind == "bignumber":
            value = (o.get("props") or {}).get("value", "?")
            # ginti 2.6 sec mein poori hoti hai, uske baad ka frame
            at = min(start + 2.9, end - 0.6) if end - start > 3.6 else start + (end - start) * 0.6
            out.append((frame_of(at), f"number-{value}".replace(".", "-")))
        elif kind in ("kicker", "datestamp", "lowerthird", "statcompare"):
            out.append((frame_of(start + (end - start) * 0.6), f"{kind}-{frame_of(start)}"))
    # 3D scene (Batch 3C): scene ke beech ka frame — proof ki scene video mein hai
    try:
        sys.path.insert(0, str(ROOT / "pipeline"))
        import design_lint as DL
        times, _total = DL.shot_times(spec)
        for shot, (t0, t1, _tin) in zip(spec["shots"], times):
            if not str(shot.get("file", "")).startswith("scene:"):
                continue
            kind = (shot.get("scene") or {}).get("kind", "scene")
            at = min(t0 + (t1 - t0) * 0.55, t1 - 0.4)
            out.append((frame_of(at), f"scene-{kind}"))
    except Exception as err:   # noqa: BLE001
        print(f"# scene frames nahi: {err}", file=sys.stderr)

    for f, name in out:
        print(f"{f}\t{name}")
    print(f"# {len(out)} proof frames", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: proof_frames.py <video_id>")
    main(sys.argv[1])
