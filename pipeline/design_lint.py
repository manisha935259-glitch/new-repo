#!/usr/bin/env python3
"""DESIGN.md Batch 1 ka gate. Spec (JSON) ko design rules par tolta hai.

    python3 pipeline/design_lint.py hubble-telescope
    python3 pipeline/design_lint.py --spec src/videos/design-demo/spec.json

Hard fail: transition type/duration, camera limit, special transition spacing,
accent element overlap, text region caption band par chadhna, caption >2 lines
ya >42 chars, shot 7.5 s se lamba.
Warn: cut/dissolve ka ratio, highlight strip, chapter card par dip missing.
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TRANS_SEC = 0.5
# Batch 2 (DESIGN.md §2): naye transitions ki lambai + wobhi special budget mein
TRANS_MAX = {
    "cut": 0.0, "dissolve": 0.5, "dipBlack": 0.5, "push": 0.5, "zoomThrough": 0.5,
    "softWipe": 0.5, "matchDissolve": 0.8, "focusPull": 0.6, "lumaFade": 0.7,
}
TRANS_SPECIALS = {"push", "zoomThrough", "softWipe", "matchDissolve", "focusPull", "lumaFade"}
CARD_CLASS = {"sourcetag", "termcard", "datelocation"}
CAM_MAX = 1.08
CAP_LINE_CHARS = 42
CAP_MAX_ROWS = 2
CAP_MAX_HIGHLIGHTS = 2
MAX_SHOT = 7.5
SPECIALS = TRANS_SPECIALS
ALLOWED = set(TRANS_MAX)
SPECIAL_GAP = 30.0

# Accent element wale overlays (Engine.tsx ACCENT_OVERLAYS ke barabar)
ACCENT_OVERLAYS = {
    "lowerthird", "sidecallout", "bignumber", "datestamp", "chaptercard", "quote",
    "leaderlabel", "statcompare", "timelinetag", "kicker", "progressring",
    "timelinebar", "vlist", "route",
    # Batch 2: TermCard ke paas 2 px accent rule hai
    "termcard",
    # Batch 2.1: TermCard/DateLocation screen par ho to caption ka accent hatta hai
    "datelocation",
}

# Har overlay ka screen band (1080p px): type -> (y0, y1)
REGION = {
    "lowerthird": (860, 1010),
    "sidecallout": (380, 700),
    "bignumber": (380, 700),
    "datestamp": (60, 260),
    "chaptercard": (300, 780),
    "quote": (340, 740),
    "leaderlabel": (420, 660),
    "statcompare": (380, 700),
    "timelinetag": (860, 1010),
    "kicker": (60, 240),
    "progressring": (380, 700),
    "timelinebar": (900, 1010),
    "vlist": (300, 780),
    "route": (300, 780),
    # Batch 2 cards
    "sourcetag": (60, 260),
    "termcard": (380, 700),
    "datelocation": (690, 800),
}
CAPTION_BAND = (800, 1010)  # SAFE.y 80 + 2 line caption + accent band

overlaps = lambda a0, a1, b0, b1: a0 < b1 and b0 < a1


def load_spec(args):
    if args.spec:
        path = args.spec
    else:
        hits = glob.glob(os.path.join(ROOT, "src", "videos", args.id, "spec.json"))
        if not hits:
            sys.exit(f"spec nahi mila: {args.id}")
        path = hits[0]
    with open(path, encoding="utf-8") as f:
        return path, json.load(f)


FPS = 30  # VIDEO.fps


def shot_times(spec):
    """Engine.layout jaisa hi timeline: transition pichle shot ki tail par overlap karta hai."""
    fr = lambda x: round(float(x) * FPS)
    cursor, out = 0, []
    for i, shot in enumerate(spec["shots"]):
        ln = fr(shot["dur"])
        tr = shot.get("transition") or {}
        tin = 0 if (i == 0 or tr.get("type", "cut") == "cut") else min(fr(tr.get("dur", TRANS_SEC)), ln - 1)
        start = 0 if i == 0 else cursor - tin
        cursor = start + ln
        out.append((start / FPS, cursor / FPS, tin / FPS))
    return out, cursor / FPS


def greedy_rows(words, max_chars=CAP_LINE_CHARS):
    """Basel idea: 42 chars par rows (Engine aur lint dono yahi todte hain)."""
    rows, cur, chars = [], [], 0
    for w in words:
        add = (1 if cur else 0) + len(w["text"])
        if cur and chars + add > max_chars:
            rows.append(cur)
            cur, chars = [w], len(w["text"])
        else:
            cur.append(w)
            chars += add
    if cur:
        rows.append(cur)
    return rows


def row_chars(row):
    return sum(len(w["text"]) + 1 for w in row) - 1


def caption_rows(words, max_chars=CAP_LINE_CHARS):
    """CaptionStyles.splitRows ka hi logic (42 chars, max 2 rows, widow balance)."""
    rows = greedy_rows(words, max_chars)
    two = len(rows) == 2
    widow = two and row_chars(rows[1]) < 0.4 * (row_chars(rows[0]) + row_chars(rows[1]))
    if len(rows) <= CAP_MAX_ROWS and not widow:
        return rows, 0
    best_cut, best_cost = 1, float("inf")
    for cut in range(1, len(words)):
        a, b = row_chars(words[:cut]), row_chars(words[cut:])
        over = max(0, a - max_chars) + max(0, b - max_chars)
        cost = over * 1000 + abs(a - b)
        if cost < best_cost:
            best_cost, best_cut = cost, cut
    return [words[:best_cut], words[best_cut:]], 0


def strip_highlights(words):
    out, used, dropped = [], 0, 0
    for w in words:
        if w.get("emphasis") and used >= CAP_MAX_HIGHLIGHTS:
            dropped += 1
            out.append({**w, "emphasis": None})
        else:
            out.append(dict(w))
            if w.get("emphasis"):
                used += 1
        if w["text"][-1:] in ".!?":
            used = 0
    return out, dropped


CAP_GROUP_CHARS = 80
CAP_GROUP_WORDS = 12


def caption_groups(words, max_words):
    """CaptionStyles.groupLines: group = ek vaakya (max 2 rows), 80 char / 12 shabd cap."""
    groups, cur, chars = [], [], 0
    cap_words = max(CAP_GROUP_WORDS, max_words)
    for w in words:
        cur.append(w)
        chars += len(w["text"]) + 1
        if w["text"][-1:] in ".!?" or chars >= CAP_GROUP_CHARS or len(cur) >= cap_words:
            groups.append(cur)
            cur, chars = [], 0
    if cur:
        groups.append(cur)
    return groups


def check(spec):
    fails, warns, info = [], [], []
    times, total = shot_times(spec)
    info.append(f"video {total:.2f}s, {len(spec['shots'])} shots")

    # ---- 1. shots ----
    longest = max(t1 - t0 for t0, t1, _ in times)
    if longest > MAX_SHOT:
        fails.append(f"shot {longest:.2f}s > {MAX_SHOT}s")
    info.append(f"longest shot {longest:.2f}s")

    # ---- 2. transitions ----
    cards = [float(o["t_from"]) for o in spec.get("overlays", []) if o["type"] == "chaptercard"]
    kinds, special_list = [], []
    for k, shot in enumerate(spec["shots"]):
        tr = shot.get("transition") or {}
        if k == 0:
            continue
        kind = tr.get("type", "cut")
        dur = float(tr.get("dur", TRANS_SEC))
        kinds.append((k, kind, times[k][0] + times[k][2] / 2))
        if kind not in ALLOWED:
            fails.append(f"shot {shot['id']}: transition '{kind}' allowed nahi")
        cap = TRANS_MAX.get(kind)
        if kind != "cut" and cap is not None and dur > cap + 1e-6:
            fails.append(f"shot {shot['id']}: transition {dur:.2f}s > {cap}s")
        if kind in TRANS_SPECIALS:
            special_list.append((k, kind, times[k][0] + times[k][2] / 2))
        if kind == "dipBlack":
            at = times[k][0]
            if not any(abs(at - c) <= 1.0 for c in cards):
                fails.append(f"shot {shot['id']}: dipBlack chapter boundary par nahi ({at:.2f}s)")
    n = len(kinds)
    if n:
        counts = {t: sum(1 for _, k, _ in kinds if k == t) for t in ALLOWED}
        info.append(
            "transitions: "
            + ", ".join(f"{t} {counts[t] / n * 100:.0f}%" for t in ("cut", "dissolve", "dipBlack"))
            + (f", special {len(special_list)}" if special_list else "")
        )
        cut_share = counts["cut"] / n
        diss_share = counts["dissolve"] / n
        if not 0.60 <= cut_share <= 0.80:
            warns.append(f"cut {cut_share * 100:.0f}% (target ~70%)")
        if not 0.10 <= diss_share <= 0.30:
            warns.append(f"dissolve {diss_share * 100:.0f}% (target ~20%)")

        # Batch 1 specials (push/zoomThrough/softWipe): 30 s gap, same type lagataar nahi
        # Batch 2 specials (matchDissolve/focusPull/lumaFade): HAR TYPE 60 s mein ek
        old_specials = [x for x in special_list if x[1] in ("push", "zoomThrough", "softWipe")]
        b2_specials = [x for x in special_list if x[1] not in ("push", "zoomThrough", "softWipe")]
        prev = None
        for k, kind, at in old_specials:
            if prev is not None:
                pk, pkind, pat = prev
                if at - pat < SPECIAL_GAP - 1e-6:
                    fails.append(f"shot {spec['shots'][k]['id']}: special {at - pat:.1f}s gap < {SPECIAL_GAP:.0f}s")
                if k - pk <= 1:
                    fails.append(f"shot {spec['shots'][k]['id']}: special lagataar boundary par")
                if kind == pkind:
                    fails.append(f"shot {spec['shots'][k]['id']}: {kind} do baar lagataar")
            prev = (k, kind, at)
        last_of = {}
        for k, kind, at in b2_specials:
            if kind in last_of and at - last_of[kind] < 60.0 - 1e-6:
                fails.append(f"shot {spec['shots'][k]['id']}: {kind} {at - last_of[kind]:.1f}s gap < 60s")
            last_of[kind] = at

    # ---- 2b. Batch 2.1: card ka side + lumaFade ka kaala waqt ----
    try:
        import design_frame as FRAME
    except ImportError:
        FRAME = None
    for o in spec.get("overlays", []):
        if o.get("type") not in CARD_CLASS:
            continue
        if o["type"] == "sourcetag":
            continue
        side = (o.get("props") or {}).get("side")
        if side not in ("left", "right"):
            fails.append(f"{o['type']} @{float(o['t_from']):.2f}s: side set nahi hai")
            continue
        if FRAME is None:
            continue
        spans = []
        for k, (t0, t1, _) in enumerate(times):
            if float(o["t_to"]) > t0 + 0.25 and float(o["t_from"]) < t1 - 0.25:
                f = spec["shots"][k]["file"]
                vid = f.split("/")[1] if f.startswith("videos/") else spec.get("id", "")
                spans.append((vid, f.split("/")[-1], float(spec["shots"][k].get("crop", 0.5)),
                              max(0.0, float(o["t_from"]) - t0)))
        measured = clean = True
        for vid, fname, crop, at in spans:
            e = FRAME.band_edge(vid, fname, o["type"], side, crop, at)
            if e is None:
                measured = False
                break
            if e > FRAME.EDGE_BUSY:
                clean = False
                fails.append(f"{o['type']} @{float(o['t_from']):.2f}s: {side} side par "
                             f"{fname} ka main object card ko chhoota hai (edge {e:.1f})")
                break
        if not measured:
            warns.append(f"{o['type']} @{float(o['t_from']):.2f}s: framing naap nahi paye "
                         f"(PIL/ffmpeg?) — sirf side check hua")
        elif clean:
            info.append(f"{o['type']} @{float(o['t_from']):.2f}s side {side} — object saaf")
    if FRAME is not None and any((sh.get("transition") or {}).get("type") == "lumaFade"
                                 for sh in spec["shots"]):
        black = FRAME.luma_black_seconds(0.7)
        info.append(f"lumaFade pura kaala {black:.3f}s (limit 0.10s)")
        if black > 0.1 + 1e-9:
            fails.append(f"lumaFade ka pura kaala {black:.3f}s > 0.10s")

    # ---- 3. camera ----
    for k, shot in enumerate(spec["shots"]):
        m = shot.get("motion") or {"type": "static"}
        kind = m.get("type", "static")
        amount = float(m.get("amount", 0.0))
        if kind in ("pushin", "pullout", "pan") and 1 + amount > CAM_MAX + 1e-6:
            fails.append(f"shot {shot['id']}: camera {1 + amount:.2f} > {CAM_MAX}")
        if kind in ("pushin", "pullout", "pan") and m.get("ease", "linear") != "linear":
            fails.append(f"shot {shot['id']}: camera ease '{m.get('ease')}' (linear hona chahiye)")
    cam = [s.get("motion", {}).get("type") for s in spec["shots"]]
    for i in range(2, len(cam)):
        if cam[i] == cam[i - 1] == cam[i - 2] and cam[i] in ("pushin", "pullout"):
            warns.append(f"shot {spec['shots'][i]['id']}: {cam[i]} teen baar lagataar (alternate karo)")

    # ---- 4. overlays: ek screen = ek accent, caption band khaali ----
    ov = sorted(spec.get("overlays", []), key=lambda o: float(o["t_from"]))
    for i, a in enumerate(ov):
        for b in ov[i + 1:]:
            if float(b["t_from"]) >= float(a["t_to"]):
                break
            if a["type"] in ACCENT_OVERLAYS and b["type"] in ACCENT_OVERLAYS:
                if overlaps(float(a["t_from"]), float(a["t_to"]), float(b["t_from"]), float(b["t_to"])):
                    fails.append(
                        f"accent overlap: {a['type']} @{float(a['t_from']):.2f}s + {b['type']} @{float(b['t_from']):.2f}s"
                    )
            ra, rb = REGION.get(a["type"]), REGION.get(b["type"])
            if ra and rb and overlaps(ra[0], ra[1], rb[0], rb[1]):
                fails.append(
                    f"text overlap: {a['type']} + {b['type']} same band @{float(b['t_from']):.2f}s"
                )
    # Batch 2: ek waqt par sirf ek card, aur bignumber / chapter card ke saath kabhi nahi
    cards_b2 = [o for o in ov if o["type"] in CARD_CLASS]
    for i, a in enumerate(cards_b2):
        for b in cards_b2[i + 1:]:
            if overlaps(float(a["t_from"]), float(a["t_to"]), float(b["t_from"]), float(b["t_to"])):
                fails.append(f"do card ek saath: {a['type']} + {b['type']} @{float(b['t_from']):.2f}s")
    for a in cards_b2:
        for b in ov:
            if b["type"] not in ("bignumber", "chaptercard"):
                continue
            if overlaps(float(a["t_from"]), float(a["t_to"]), float(b["t_from"]), float(b["t_to"])):
                fails.append(f"{a['type']} {b['type']} ke saath @{float(b['t_from']):.2f}s (mana hai)")

    for o in ov:
        r = REGION.get(o["type"])
        if not r:
            warns.append(f"overlay '{o['type']}' ka region pata nahi - lint skip")
            continue
        if r[0] < 0 or r[1] > 1080:
            fails.append(f"{o['type']}: screen se bahar ({r[0]}-{r[1]})")
        in_card = any(float(c) - 0.01 <= float(o["t_from"]) < c + 2.51 for c in cards)
        if not in_card and overlaps(r[0], r[1], CAPTION_BAND[0], CAPTION_BAND[1]):
            fails.append(
                f"{o['type']} @{float(o['t_from']):.2f}s caption band ({CAPTION_BAND[0]}-{CAPTION_BAND[1]}px) par chadhta hai"
            )

    # ---- 5. captions ----
    caps = spec.get("captions") or {}
    words = caps.get("words") or []
    if not words:
        warns.append("captions nahi mile")
    else:
        stripped, dropped = strip_highlights(words)
        if dropped:
            warns.append(f"{dropped} highlight strip honge (max {CAP_MAX_HIGHLIGHTS}/sentence)")
        max_words = int(caps.get("maxWords", 6))
        greedy_over, over_chars = 0, 0
        for g in caption_groups(stripped, max_words):
            if len(greedy_rows(g)) > CAP_MAX_ROWS:
                greedy_over += 1
            for r in caption_rows(g)[0]:
                if len(" ".join(w["text"] for w in r)) > CAP_LINE_CHARS:
                    over_chars += 1
        if greedy_over:
            warns.append(f"{greedy_over} caption group 2 rows mein nahi samayi (text 84 char se lamba)")
        if over_chars:
            warns.append(f"{over_chars} caption row 42 chars se lambi")
        info.append(f"captions: {len(caption_groups(stripped, max_words))} groups")

    # ---- 6. das board ----
    return fails, warns, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id", nargs="?", default=None)
    ap.add_argument("--spec", default=None)
    args = ap.parse_args()
    if not args.id and not args.spec:
        sys.exit("video id ya --spec do")
    path, spec = load_spec(args)
    fails, warns, info = check(spec)
    print(f"design_lint: {os.path.relpath(path, ROOT)}")
    for line in info:
        print(f"  .. {line}")
    for w in warns:
        print(f"  !! {w}")
    for f in fails:
        print(f"  FAIL {f}")
    if fails:
        print(f"\n{len(fails)} design fail, {len(warns)} warn")
        return 1
    print(f"\nDESIGN PASS ({len(warns)} warn)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
