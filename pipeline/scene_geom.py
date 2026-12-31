"""Scene geometry — wahi ganit jo src/scenes/geom.ts karta hai.

Isliye lint (Python) aur render (three.js) ek hi camera se ek hi label box nikaalte hain:
labels, camera points aur timings sab scene JSON block se aate hain, code se nahi.
"""
import math

SAFE_X = 120
SAFE_Y = 80
W = 1920
H = 1080
MARGIN = 24
CAPTION_BAND_TOP = 740
LABEL_SIZE = 28
LEADER = 2


def _bez(t, p1, p2):
    mt = 1 - t
    return 3 * mt * mt * t * p1 + 3 * mt * t * t * p2 + t ** 3


def ease_in_out(x):
    """cubic-bezier(0.65, 0, 0.35, 1) — EASE.inOut (tokens.ts)."""
    x = min(1.0, max(0.0, x))
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if _bez(mid, 0.65, 0.35) < x:
            lo = mid
        else:
            hi = mid
    return _bez((lo + hi) / 2, 0.0, 1.0)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return [lerp(a[i], b[i], t) for i in range(3)]


def pose_at(move, t):
    e = ease_in_out(min(1.0, max(0.0, t)))
    return {
        "pos": lerp3(move["from"]["pos"], move["to"]["pos"], e),
        "target": lerp3(move["from"]["target"], move["to"]["target"], e),
        "fov": lerp(move["from"]["fov"], move["to"]["fov"], e),
    }


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    l = math.hypot(*a) or 1.0
    return [a[0] / l, a[1] / l, a[2] / l]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def project(p, pose, w=W, h=H):
    eye = pose["pos"]
    f = _norm(_sub(pose["target"], eye))
    r = _norm(_cross(f, [0, 1, 0]))
    u = _cross(r, f)
    d = _sub(p, eye)
    z = _dot(f, d)
    if z <= 0.0001:
        return {"x": -1.0, "y": -1.0, "depth": z, "inside": False}
    x = _dot(r, d)
    y = _dot(u, d)
    fh = 2 * z * math.tan(math.radians(pose["fov"]) / 2)
    fw = fh * (w / h)
    ndc_x = (2 * x) / fw
    ndc_y = (2 * y) / fh
    return {"x": (ndc_x * 0.5 + 0.5) * w, "y": (1 - (ndc_y * 0.5 + 0.5)) * h,
            "depth": z, "inside": True}


def marker_pos(scene, t):
    r = scene["earth"]["radius"] * scene["orbit"]["radius_ratio"]
    a = math.radians(scene["marker"]["start_deg"] + scene["marker"]["deg_per_sec"] * t)
    i = math.radians(scene["orbit"]["inclination_deg"])
    x = math.cos(a) * r
    ys = math.sin(a) * r
    return [x, ys * math.cos(i), ys * math.sin(i)]


def label_width(text, size=LABEL_SIZE):
    """Thoda bada andaza (0.62 em) — label SAFE se bahar kabhi nahi niklega."""
    return math.ceil(len(text) * size * 0.62) + 12


def anchor_at(label, t, scene):
    if label.get("anchor") == "marker" and scene.get("kind") == "orbit":
        return marker_pos(scene, t)
    return label["anchor"]


def label_box(label, t, scene):
    pose = pose_at(scene["camera"], min(1.0, max(0.0, t / max(scene["dur"], 1e-6))))
    p = project(anchor_at(label, t, scene), pose)
    w = label_width(label["text"])
    h = LABEL_SIZE + 12
    x0 = p["x"] + label["dx"]
    if label["side"] == "left":
        x0 -= w
    y0 = p["y"] + label["dy"]
    x0 = min(max(x0, SAFE_X + MARGIN), W - SAFE_X - MARGIN - w)
    y0 = min(max(y0, SAFE_Y + MARGIN), CAPTION_BAND_TOP - h)
    return {"x0": x0, "y0": y0, "x1": x0 + w, "y1": y0 + h, "w": w, "h": h,
            "anchor": p}


def object_points(sc):
    """Scene ke object ke surface points — label box inke upar nahi aani chahiye."""
    o = sc.get("optics")
    if not o:
        r = sc["earth"]["radius"]
        pts = []
        for la in range(-90, 91, 15):
            for lo in range(0, 360, 15):
                pts.append([r * math.cos(math.radians(la)) * math.cos(math.radians(lo)),
                            r * math.sin(math.radians(la)),
                            r * math.cos(math.radians(la)) * math.sin(math.radians(lo))])
        ring = sc.get("orbit")
        if ring:
            rr = r * ring["radius_ratio"]
            inc = math.radians(ring["inclination_deg"])
            for a in range(0, 360, 15):
                pts.append([math.cos(math.radians(a)) * rr,
                            math.sin(math.radians(a)) * rr * math.cos(inc),
                            math.sin(math.radians(a)) * rr * math.sin(inc)])
        return pts
    out = []
    L, R = o["tube"]["len"] / 2, o["tube"]["dia"] / 2
    for z in (-L, L):
        for a in range(0, 360, 20):
            out.append([math.cos(math.radians(a)) * R, math.sin(math.radians(a)) * R, z])
    rp = o["primary"]["dia"] / 2
    for a in range(0, 360, 20):
        out.append([math.cos(math.radians(a)) * rp, math.sin(math.radians(a)) * rp, o["primary"]["z"]])
    out.append([0, 0, o["secondary"]["z"]])
    size = o["instruments"]["size"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for zz in (-size[2] / 2, size[2] / 2):
                out.append([sx * size[0] * 0.7, sy * size[1] * 0.7, o["instruments"]["z"] + zz])
    return out


def object_bbox(sc, t):
    pose = pose_at(sc["camera"], min(1.0, max(0.0, t / max(sc["dur"], 1e-6))))
    pts = [project(p, pose) for p in object_points(sc)]
    pts = [p for p in pts if p["inside"]]
    if not pts:
        return None
    xs = [p["x"] for p in pts]
    ys = [p["y"] for p in pts]
    return {"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys)}


def box_hits(x0, y0, x1, y1, box):
    return not (x1 <= box["x0"] or x0 >= box["x1"] or y1 <= box["y0"] or y0 >= box["y1"])


def boxes_overlap(a, b, pad=12):
    return not (a["x1"] + pad <= b["x0"] or b["x1"] + pad <= a["x0"]
                or a["y1"] + pad <= b["y0"] or b["y1"] + pad <= a["y0"])
