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
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import scene_geom as SG  # noqa: E402  (Batch 3 scene geometry, wahi jo render use karta hai)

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
MAX_SCENE = 14.0          # Batch 3: scene 14 s tak, par har 3 s mein kuch move/appear ho
SCENE_EVENT_GAP = 3.0
SCENE_LABEL_MAX = 4
SCENE_LABEL_LEAD = 0.15
SCENE_LABEL_FONT = 40   # Batch 3B: Inter 40 px
SCENE_LEADER = 2
BG_SPACE = "#05070D"
ORBIT_ALTITUDE_KM = 483.0
EARTH_RADIUS_KM = 6371.0
ORBIT_INCLINATION = 28.5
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
    for k, (t0, t1, _tin) in enumerate(times):
        shot = spec["shots"][k]
        cap = MAX_SCENE if str(shot.get("file", "")).startswith("scene:") else MAX_SHOT
        if t1 - t0 > cap:
            fails.append(f"shot {shot['id']}: {t1 - t0:.2f}s > {cap}s")
        # Batch 4: wahi media do shot back-to-back nahi (scene shot beech mein aaye to chalta hai)
        if k:
            prev = str(spec["shots"][k - 1].get("file", ""))
            cur_f = str(shot.get("file", ""))
            if cur_f == prev and not cur_f.startswith(("scene:", "placeholder:")):
                fails.append(f"shot {shot['id']}: wahi media back-to-back do baar ({cur_f.split('/')[-1]})")
    info.append(f"longest shot {longest:.2f}s")
    scenes = [sh for sh in spec["shots"] if str(sh.get("file", "")).startswith("scene:")]
    info.append(f"scene shots {len(scenes)}: " + ", ".join(
        f"{sh['id']} {sh['scene']['kind']} {sh['scene']['dur']:.1f}s" for sh in scenes))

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

    # ---- 6. Batch 3 lines / Batch 3B scenes ----
    for shot in spec["shots"]:
        sc = shot.get("scene")
        if not str(shot.get("file", "")).startswith("scene:"):
            if sc:
                fails.append(f"shot {shot['id']}: scene block hai par file scene: se shuru nahi hoti")
            continue
        if not sc:
            fails.append(f"shot {shot['id']}: scene file par scene JSON block nahi hai")
            continue
        tag = f"scene {sc.get('kind')}"
        dur = float(sc.get("dur") or shot["dur"])
        if dur > MAX_SCENE + 1e-6:
            fails.append(f"{tag}: {dur:.2f}s > {MAX_SCENE}s")
        if sc.get("background", "").upper() != BG_SPACE:
            fails.append(f"{tag}: background {sc.get('background')} != {BG_SPACE}")
        if sc.get("toneMapping") != "ACESFilmic":
            fails.append(f"{tag}: tone mapping ACES nahi")

        # Batch 3B: scene apne vaakya ke aakhir par khatam (+0.3 s)
        se = sc.get("sentence_end")
        if se is None:
            fails.append(f"{tag}: sentence_end JSON mein nahi (scene kahan khatam ho, pata nahi)")
        elif abs(float(se) + 0.3 - dur) > 0.011:
            fails.append(f"{tag}: dur {dur:.2f}s, sentence_end {float(se):.2f}s — +0.3 s hona chahiye")

        # studio environment + soft rim light (metal ko reflect karna hi padta hai)
        if float(sc.get("env_intensity") or 0) <= 0:
            fails.append(f"{tag}: env_intensity 0 (studio environment nahi, metal kaala rahega)")
        lights = sc.get("lights") or []
        keys = [l for l in lights if l.get("kind") == "key"]
        fills = [l for l in lights if l.get("kind") == "fill"]
        rims = [l for l in lights if l.get("kind") == "rim"]
        if len(keys) != 1 or len(fills) != 1:
            fails.append(f"{tag}: ek key + ek fill light chahiye (mile {len(keys)}/{len(fills)})")
        elif keys[0].get("temp") != "warm-white":
            fails.append(f"{tag}: key light warm-white nahi")
        else:
            ratio = float(fills[0]["intensity"]) / max(float(keys[0]["intensity"]), 1e-6)
            if abs(ratio - 0.15) > 0.02:
                fails.append(f"{tag}: fill {ratio * 100:.0f}% of key (15% hona chahiye)")
        if len(rims) != 1:
            fails.append(f"{tag}: ek soft rim light chahiye (mile {len(rims)})")

        cam = sc.get("camera") or {}
        if not (cam.get("from") and cam.get("to")):
            fails.append(f"{tag}: camera move from/to JSON mein nahi")
        elif cam.get("ease") != "inOut":
            fails.append(f"{tag}: camera ease EASE.inOut nahi")

        # events: har 3 s mein kuch move/appear
        events = sorted(float(e["at"]) for e in (sc.get("events") or []))
        if not events:
            fails.append(f"{tag}: events list khaali (3 s rule check nahi ho sakta)")
        else:
            if events[0] > SCENE_EVENT_GAP:
                fails.append(f"{tag}: pehla event {events[0]:.1f}s par (3 s se der)")
            for a, b in zip(events, events[1:]):
                if b - a > SCENE_EVENT_GAP + 1e-6:
                    fails.append(f"{tag}: {a:.1f}s se {b:.1f}s tak kuch move/appear nahi")
            if dur - events[-1] > SCENE_EVENT_GAP:
                fails.append(f"{tag}: aakhri event {events[-1]:.1f}s, scene {dur:.1f}s tak (3 s se zyada khaali)")

        # Batch 3B: subject 65–75% frame width, bottom y=820 se upar
        phases = sc.get("subject") or []
        if not phases:
            fails.append(f"{tag}: subject framing rule JSON mein nahi (Batch 3B)")
        samples = SG.subject_samples(sc)
        for ph in phases:
            got = [(t, bb) for (p2, t, bb) in samples if p2 is ph and bb]
            if not got:
                fails.append(f"{tag}: subject '{ph.get('id')}' ka koi sample nahi (phase dur ke andar?)")
                continue
            band = ph.get("width_frac")            # null = is shot par width rule nahi
            bottom_max = float(ph.get("bottom_max", SG.SUBJECT_BOTTOM))
            ws = [(t, bb["width_frac"]) for t, bb in got]
            worst_b = max(((t, bb["y1"]) for t, bb in got), key=lambda x: x[1])
            if band:
                lo, hi = float(band[0]), float(band[1])
                for t, wf in ws:
                    if wf < lo - 1e-6 or wf > hi + 1e-6:
                        fails.append(f"{tag} subject '{ph.get('id')}' @{t:.1f}s: width {wf * 100:.1f}% "
                                     f"({lo * 100:.0f}–{hi * 100:.0f}% chahiye)")
                info.append(f"subject '{ph.get('id')}': width {min(w for _, w in ws) * 100:.1f}–"
                            f"{max(w for _, w in ws) * 100:.1f}%, bottom max {worst_b[1]:.0f}px")
            else:
                info.append(f"subject '{ph.get('id')}': width {min(w for _, w in ws) * 100:.1f}–"
                            f"{max(w for _, w in ws) * 100:.1f}% (koi band nahi), bottom max {worst_b[1]:.0f}px")
            if worst_b[1] > bottom_max + 0.5:
                fails.append(f"{tag} subject '{ph.get('id')}' @{worst_b[0]:.1f}s: bottom y={worst_b[1]:.0f} "
                             f"(y<={bottom_max:.0f} chahiye)")
            # poora subject frame ke andar? (Batch 3B: exterior shot ka rule)
            for t, bb in (got if ph.get("fit_in_frame") else []):
                if bb["y0"] < SG.SAFE_Y - 0.5:
                    fails.append(f"{tag} subject '{ph.get('id')}' @{t:.1f}s: top y={bb['y0']:.0f} "
                                 f"frame se bahar (poora model dikhna chahiye)")
                    break

        # labels: Inter 40 px, short leaders jo ek doosre ko kaatte nahi
        labels = sc.get("labels") or []
        if int(sc.get("label_size") or 0) != SCENE_LABEL_FONT:
            fails.append(f"{tag}: label_size {sc.get('label_size')} (Batch 3B mein {SCENE_LABEL_FONT} px)")
        leader_max = float(sc.get("leader_max") or 0)
        if leader_max <= 0 or leader_max > 260:
            fails.append(f"{tag}: leader_max {sc.get('leader_max')} (chhoti leader chahiye, <=260 px)")
        if len(labels) > SCENE_LABEL_MAX:
            fails.append(f"{tag}: {len(labels)} labels (max {SCENE_LABEL_MAX})")
        boxes = []
        over = set()
        for lab in labels:
            lead = round(float(lab.get("spoken", 0)) - float(lab.get("at", 0)), 3)
            if abs(lead - SCENE_LABEL_LEAD) > 0.011:
                fails.append(f"{tag} label '{lab['id']}': shabd se {lead:.3f}s pehle (0.15 s hona chahiye)")
            if float(lab.get("at", 0)) > dur:
                fails.append(f"{tag} label '{lab['id']}': scene ke baad aata hai")
            samples_t = [lab["at"] + 0.2, (lab["at"] + dur) / 2, max(lab["at"], dur - 0.5)]
            for t in samples_t:
                box = SG.label_box(lab, t, sc)
                if box["x0"] < SG.SAFE_X or box["x1"] > SG.W - SG.SAFE_X or \
                        box["y0"] < SG.SAFE_Y or box["y1"] > SG.CAPTION_BAND_TOP:
                    fails.append(f"{tag} label '{lab['id']}' @{t:.1f}s: SAFE/caption band se bahar")
                if box["x0"] <= box["anchor"]["x"] <= box["x1"] and \
                        box["y0"] <= box["anchor"]["y"] <= box["y1"]:
                    fails.append(f"{tag} label '{lab['id']}' @{t:.1f}s: box apne anchor par (object ke upar)")
                if leader_max and box["leader_len"] > leader_max:
                    fails.append(f"{tag} label '{lab['id']}' @{t:.1f}s: leader {box['leader_len']:.0f} px "
                                 f"(<= {leader_max:.0f} chahiye — chhoti leader)")
                bb = SG.subject_bbox(sc, t, next((p2 for p2 in phases
                                                  if float(p2.get("from") or 0) <= t <= float(p2.get("to") or dur)), None))
                if bb and SG.box_hits(box["x0"], box["y0"], box["x1"], box["y1"], bb):
                    over.add(lab["id"])
            boxes.append((lab, SG.label_box(lab, lab["at"] + 0.2, sc)))
        for lid in sorted(over):
            warns.append(f"{tag} label '{lid}': subject ke upar (jaan-boojh kar — dark interior / "
                         f"night side, leader se subject par point karta hai)")
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i][0], boxes[j][0]
                lo = max(float(a["at"]), float(b["at"]))
                hi = min(float(a["until"]), float(b["until"]))
                if hi <= lo:
                    continue
                step = max(0.25, (hi - lo) / 6)
                t = lo + 0.2
                while t <= hi + 1e-6:
                    ba = SG.label_box(a, t, sc)
                    bb = SG.label_box(b, t, sc)
                    if SG.boxes_overlap(ba, bb, pad=8):
                        fails.append(f"{tag}: labels '{a['id']}' aur '{b['id']}' {t:.1f}s par "
                                     f"takra rahe hain")
                        break
                    if SG.leaders_cross(ba, bb):
                        fails.append(f"{tag}: leaders '{a['id']}' aur '{b['id']}' {t:.1f}s par "
                                     f"ek doosre ko kaat rahe hain")
                        break
                    t += step

        # notes (disclosure): SAFE ke andar, caption band se alag
        for note in sc.get("notes") or []:
            w = SG.label_width(note["text"], int(note["size"]))
            x0 = note["x"] - w if note.get("align") == "right" else note["x"]
            x1 = note["x"] if note.get("align") == "right" else note["x"] + w
            y1 = note["y"] + int(note["size"])
            if x0 < SG.SAFE_X or x1 > SG.W - SG.SAFE_X:
                fails.append(f"{tag} note '{note['id']}': SAFE se bahar")
            if note["y"] < SG.SAFE_Y or y1 > SG.H - SG.SAFE_Y:
                fails.append(f"{tag} note '{note['id']}': safe area se bahar (neeche)")
            if y1 > SG.CAPTION_BAND_TOP and note["y"] < 975:
                fails.append(f"{tag} note '{note['id']}': captions ke upar/andar aa raha hai")
            if int(note["size"]) > 20 and note["id"] == "not-to-scale":
                fails.append(f"{tag} note '{note['id']}': 20 px hona chahiye")
        if sc.get("kind") == "orbit":
            nts = [n for n in (sc.get("notes") or []) if n.get("id") == "not-to-scale"]
            if not nts:
                fails.append(f"{tag}: 'NOT TO SCALE' disclosure nahi")
            else:
                n = nts[0]
                if n.get("align") != "right" or n["x"] < SG.W - SG.SAFE_X - 40:
                    fails.append(f"{tag}: 'NOT TO SCALE' bottom-right mein nahi")
                if not (950 <= n["y"] <= 985):
                    fails.append(f"{tag}: 'NOT TO SCALE' safe area ke neeche nahi (y {n['y']})")

        # credits on screen: Engine shot ka `credit` field neeche dikhata hai
        credits = str(shot.get("credit") or "")
        if not credits:
            fails.append(f"{tag}: on-screen credit nahi (licence credit dikhana zaroori)")

        # scene-specific facts
        if sc.get("kind") == "lightpath":
            o = sc.get("optics") or {}
            if abs(float(o.get("primary", {}).get("dia", 0)) - 2.4) > 1e-6:
                fails.append(f"{tag}: primary mirror 2.4 m nahi")
            if float(o.get("primary", {}).get("hole", 0)) <= 0:
                fails.append(f"{tag}: primary mein asli central hole nahi")
            if abs(float(o.get("secondary", {}).get("dia", 0)) - 0.3) > 1e-6:
                fails.append(f"{tag}: secondary mirror 0.3 m nahi")
            if float(o.get("instruments", {}).get("z", 0)) >= float(o.get("primary", {}).get("z", 0)):
                fails.append(f"{tag}: instruments primary ke peeche nahi hain")
            if float(o.get("tube", {}).get("wall", 0)) < 0.03:
                fails.append(f"{tag}: half-section mein wall thickness nahi ({o.get('tube', {}).get('wall')})")
            if int(o.get("tube", {}).get("baffles", 0)) < 4:
                fails.append(f"{tag}: andar baffle rings nahi")
            if abs(float(o.get("tube", {}).get("cut", 0)) - 0.5) > 1e-6:
                fails.append(f"{tag}: half-section nahi (cut {o.get('tube', {}).get('cut')})")
            if float(sc.get("view_deg") or 90) > 15:
                fails.append(f"{tag}: camera {sc.get('view_deg')} deg par (near side view max 15)")
            steps = (sc.get("rays") or {}).get("steps") or []
            if len(steps) != 4:
                fails.append(f"{tag}: rays ke {len(steps)} step (4 chahiye: andar, primary, secondary, hole)")
            for step in steps:
                if float(step["at"]) + float(step["draw"]) > dur:
                    fails.append(f"{tag}: ray step scene ke baahar")
                if float(step["draw"]) <= 0:
                    fails.append(f"{tag}: ray step ka draw 0 (leg turant nahi khinchti)")
            rays = sc.get("rays") or {}
            if float(rays.get("width", 0)) != 4:
                fails.append(f"{tag}: rays 4 px nahi")
            radii = rays.get("radius") or []
            az = [float(a) for a in (rays.get("azimuth_deg") or [])]
            if len(radii) != 2 or len(az) != 2:
                fails.append(f"{tag}: 2 symmetric rays chahiye (mile {len(radii)})")
            elif abs(float(radii[0]) - float(radii[1])) > 1e-6 or abs(az[0] + az[1]) > 1e-6:
                fails.append(f"{tag}: rays symmetric nahi (radius {radii}, azimuth {az})")
            if float(rays.get("head", 0)) <= 0:
                fails.append(f"{tag}: ray ka moving head nahi")
            ext = sc.get("exterior") or {}
            if not ext or "fade_from" not in ext or "fade_to" not in ext:
                fails.append(f"{tag}: exterior opening / cross-fade JSON mein nahi")
            info.append(f"scene lightpath: {len(labels)} labels, wall {o.get('tube', {}).get('wall')} m, "
                        f"hole {o.get('primary', {}).get('hole')} m, 2 rays x 4 legs")
        if sc.get("kind") == "orbit":
            orb = sc.get("orbit") or {}
            if abs(float(orb.get("inclination_deg", 0)) - ORBIT_INCLINATION) > 1e-6:
                fails.append(f"{tag}: inclination {orb.get('inclination_deg')} != 28.5")
            earth = float((sc.get("earth") or {}).get("radius", 0))
            alt = float(orb.get("altitude", 0))
            if earth > 0:
                want = (EARTH_RADIUS_KM + alt) / EARTH_RADIUS_KM
                if abs(float(orb.get("radius_ratio", 0)) - want) > 0.001:
                    fails.append(f"{tag}: orbit radius {orb.get('radius_ratio')} != true scale {want:.4f}")
            if sc.get("marker") is None:
                fails.append(f"{tag}: marker JSON mein nahi")
            for key in ("day_texture", "night_texture"):
                tex = (sc.get("earth") or {}).get(key)
                if not tex:
                    fails.append(f"{tag}: {key} nahi (raat ki taraf ke bina Blue Marble adhoora)")
                elif not os.path.exists(os.path.join(ROOT, "public", tex)):
                    fails.append(f"{tag}: {key} file nahi mili: public/{tex}")
            mk = sc.get("marker") or {}
            if int(mk.get("trail_steps", 0)) < 4:
                fails.append(f"{tag}: Hubble ke peeche fading trail nahi")

        # model: licence + manifest (Batch 3B: sirf NASA / CC0 / CC BY)
        model = sc.get("model")
        if model:
            lic = str(model.get("licence") or "")
            if not any(ok.lower() in lic.lower() for ok in ("NASA", "CC0", "CC BY")):
                fails.append(f"{tag}: model licence '{lic}' allowed nahi (NASA / CC0 / CC BY)")
            if not model.get("credit") or not model.get("source"):
                fails.append(f"{tag}: model ka credit/source JSON mein nahi")
            url = str(model.get("url") or "").lstrip("/")
            man = os.path.join(ROOT, "public", os.path.dirname(url), "manifest.json")
            if not os.path.exists(man):
                fails.append(f"{tag}: model manifest nahi mila ({man})")
            if "NASA" not in credits:
                fails.append(f"{tag}: on-screen credit mein NASA nahi")
            info.append(f"model: {os.path.basename(url)} ({lic})")

    # ---- 7. das board ----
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
