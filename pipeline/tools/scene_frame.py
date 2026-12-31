"""Scene ka object-footprint vs label boxes — framing tune karne ke liye (dev tool)."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scene_geom as G  # noqa: E402


object_points = G.object_points


def main(scene_id, step=2):
    spec = json.loads((ROOT / "src/videos" / scene_id / "spec.json").read_text())
    sc = spec["shots"][0]["scene"]
    P = object_points(sc)
    dur = sc["dur"]
    t = 0.0
    while t <= dur + 0.01:
        pose = G.pose_at(sc["camera"], t / dur)
        pr = [G.project(p, pose) for p in P if G.project(p, pose)["inside"]]
        if pr:
            xs = [q["x"] for q in pr]
            ys = [q["y"] for q in pr]
            print(f"t={t:5.1f} object x {min(xs):6.0f}..{max(xs):6.0f}  y {min(ys):6.0f}..{max(ys):6.0f}")
        for lab in sc["labels"]:
            if lab["at"] <= t <= lab["until"]:
                b = G.label_box(lab, t, sc)
                over = (not pr) or not (b["x1"] <= min(xs) or b["x0"] >= max(xs)
                                        or b["y1"] <= min(ys) or b["y0"] >= max(ys))
                print(f"    {lab['id']:<12} anchor ({b['anchor']['x']:6.0f},{b['anchor']['y']:6.0f})"
                      f" box ({b['x0']:6.0f},{b['y0']:6.0f})-({b['x1']:6.0f},{b['y1']:6.0f})"
                      f" {'OBJECT PAR' if over else 'saaf'}")
        t += step


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 2)
