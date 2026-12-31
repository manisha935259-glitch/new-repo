#!/usr/bin/env python3
"""Card framing naap: TermCard / DateLocation main object ko chhu raha hai ya nahi.

Rule (Batch 2.1): card kabhi main object ko na chhue. Pehle left side try karo, phir
right side (wahi offsets, mirror). Dono jagah object ho to card us shot par dikhao hi nahi.

Yahan koi naya "detector" nahi hai — sirf pixel naap: card ke band mein edge-energy
(detail) zyada ho to samajh lo subject wahin hai, khaali aakaash mein edge-energy kam
hoti hai. Threshold `EDGE_BUSY` demo + hubble ke asli shots par napa gaya hai.
"""
from pathlib import Path
import math

FRAME_W, FRAME_H = 1920, 1080

# Card ke bands (frame px) — sirf woh rows jahan asli text baithta hai
# (TermCard: 127 px ka block frame ke beech, DateLocation: baseline 300 px bottom se).
BANDS = {
    ("termcard", "left"): (120, 470, 780, 610),
    ("termcard", "right"): (1140, 470, 1800, 610),
    ("datelocation", "left"): (120, 725, 720, 805),
    ("datelocation", "right"): (1200, 725, 1800, 805),
}

# Edge-energy ka mean isse zyada = wahan structure (main object) hai.
# Khaali aakaash 0-1, cloud/star texture 1-3, telescope/panels 10+.
EDGE_BUSY = 2.0

MEDIA = Path(__file__).resolve().parents[1] / "public/videos"


def _path(video_id: str, fname: str) -> Path:
    return MEDIA / video_id / "media" / fname


def _load_frame(path: Path, at: float = 0.0):
    """Image seedha padho; video ho to ffmpeg se ek frame (CI mein ffmpeg hota hai)."""
    from PIL import Image
    if path.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        return Image.open(path).convert("RGB")
    import subprocess
    import tempfile
    out = Path(tempfile.mkdtemp()) / "f.png"
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(at), "-i", str(path),
                        "-frames:v", "1", str(out)], check=True, timeout=60)
        return Image.open(out).convert("RGB")
    except Exception:
        return None


def _frame_view(im, crop: float):
    """Engine jaisa cover-crop: 1920x1080, centre-X, objectPosition Y = crop."""
    from PIL import Image
    w, h = im.size
    s = max(FRAME_W / w, FRAME_H / h)
    cw, ch = FRAME_W / s, FRAME_H / s
    x0 = (w - cw) / 2
    y0 = (h - ch) * max(0.0, min(1.0, crop))
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((FRAME_W, FRAME_H), Image.LANCZOS)


def band_edge(video_id: str, fname: str, kind: str, side: str, crop: float = 0.5, at: float = 0.0):
    """Us band ki edge-energy mean. None = naap nahi paye (pata nahi)."""
    try:
        from PIL import ImageFilter, ImageStat
    except ImportError:
        return None
    im = _load_frame(_path(video_id, fname), at)
    if im is None:
        return None
    view = _frame_view(im, crop)
    g = view.convert("L").filter(ImageFilter.FIND_EDGES)
    return ImageStat.Stat(g.crop(BANDS[(kind, side)])).mean[0]


def side_clean(video_id: str, fname: str, kind: str, side: str, crop: float = 0.5, at: float = 0.0) -> bool:
    e = band_edge(video_id, fname, kind, side, crop, at)
    return e is not None and e <= EDGE_BUSY


def pick_side(video_id: str, shots, kind: str) -> tuple:
    """(side, ok) — 'left' ya 'right'; ok=False matlab dono taraf object hai.

    shots = [(fname, crop, at_seconds), ...] card ke neeche aane wale shots.
    Pehle woh side dhoondo jo SAARE shots par saaf ho; warna pehle shot par saaf side
    (baaki shots ke liye caller card ko clip kar dega).
    """
    if not shots:
        return None, False
    for side in ("left", "right"):
        if all(side_clean(video_id, f, kind, side, c, t) for f, c, t in shots):
            return side, True
    for side in ("left", "right"):
        f, c, t = shots[0]
        if side_clean(video_id, f, kind, side, c, t):
            return side, True
    return None, False


def luma_black_seconds(dur: float = 0.7) -> float:
    """lumaFade ka pura-kaala waqt (second).

    TransitionStyles.tsx ka curve yahi hai: 0 -> 1 (p 0.46 tak), plateau (p 0.46-0.54),
    1 -> 0 (p 0.86 tak). Do jagah same constant rakhna pada hai — TS/Python ek doosre ko
    import nahi kar sakte, isliye lint isse naap kar report karta hai.
    """
    return round((0.54 - 0.46) * dur, 3)
