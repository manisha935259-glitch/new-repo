"""Director v1: script + voice + media -> spec.json.

Ab teen cheezein asli hain:
- Chapter card se pehle 2.5 sec ki chuppi (screen par card, koi awaaz/caption nahi).
- Word timing word_times.json se (edge-tts stamps, warna faster-whisper), andaza sirf fallback.
- Overlay apne bole gaye shabd se 0-0.2 sec pehle aata hai, 3 sec se kam nahi.
Voice wav ko chhua nahi jaata: render ke waqt hi tukdon mein tooti hai.
"""
import io
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TIMING_SRC = "whisper"   # word_times.json se: "edge" (edge-tts stamps) ya "whisper"
sys.path.insert(0, str(ROOT / "pipeline"))
from lib import text as T  # noqa: E402
import design_frame as FRAME  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenes as SC  # noqa: E402  (scenes.json: narration wali 3D scenes)

FADE = 0.5          # beat badalne par dissolve
MAX_SHOT = 7.5      # isse lamba beat ho to do ya zyada shot
CARD_PAUSE = 2.5    # chapter card ke liye chuppi
TRANS_SEC = 0.5     # DESIGN.md Batch 1: transition ki lambai
SPECIAL_GAP = 30.0  # ek special transition 30 sec mein ek se zyada nahi
SPECIALS = ("push", "zoomThrough", "softWipe")
CAM_AMOUNT = 0.08   # camera 1.00 se 1.08, DESIGN.md
LEAD = 0.15         # overlay apne shabd se itna pehle (0 se 0.2 ke beech)
ONSCREEN = 4.0      # overlay kitni der dikhe
MIN_ONSCREEN = 3.0  # kam se kam itni der
BAD_TITLE = re.compile(r"\b(logo|insignia|emblem|mission patch|title card|bumper)\b", re.I)
NOTES = []


def wav_sec(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def is_dark(img):
    px = img.convert("L").resize((160, 90)).tobytes()
    return sum(p < 32 for p in px) / len(px) >= 0.98


def usable(item, skip, rejected_ids=(), rejected_titles=()):
    """Sirf quality gate pass (ya UNCHECKED) media. Reject hui file kabhi nahi."""
    path = ROOT / "public" / item["file"]
    if path.name in skip or not path.exists() or BAD_TITLE.search(item.get("title") or ""):
        return False
    if item.get("source_id") in rejected_ids:
        return False
    if (item.get("title") or "").strip().lower() in rejected_titles:
        return False
    if item.get("gate") not in (None, "PASS", "UNCHECKED"):
        return False
    try:
        if item["kind"] != "video":
            return not is_dark(Image.open(path))
        dark = 0
        for frac in (0.1, 0.4, 0.7):
            cmd = ["ffmpeg", "-v", "error", "-ss", str(item.get("duration", 3) * frac), "-i", str(path),
                   "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
            dark += is_dark(Image.open(io.BytesIO(subprocess.check_output(cmd))))
        return dark < 2
    except Exception:
        return False


# ---------- timing ----------
def load_voice_starts(base, lengths, total):
    """voice_full.wav mein har beat kahan se shuru hota hai."""
    path = base / "voice_timing.json"
    if path.exists():
        try:
            data = json.loads(path.read_text("utf-8"))
            if len(data) == len(lengths) and all("start" in d for d in data):
                return [float(d["start"]) for d in data]
        except ValueError:
            pass
    gap = max(0.0, (total - sum(lengths)) / max(len(lengths) - 1, 1))
    out, t = [], 0.0
    for length in lengths:
        out.append(t)
        t += length + gap
    return out


def load_word_times(base):
    path = base / "word_times.json"
    if not path.exists():
        NOTES.append("word_times.json nahi mila: timing andaza hai (align.py chalao)")
        return {}
    try:
        data = json.loads(path.read_text("utf-8"))
    except ValueError:
        NOTES.append("word_times.json kharab hai: timing andaza hai")
        return {}
    global TIMING_SRC
    TIMING_SRC = data.get("timing_source") or "whisper"
    if data.get("total") and data.get("matched") is not None:
        NOTES.append(f"word timing: {data['matched']}/{data['total']} shabd "
                     f"{TIMING_SRC} se aligned")
    return {str(b["id"]): b for b in data.get("beats", [])}


def beat_words(beat, length, aligned):
    """Beat ke shabd: whisper ka waqt, script ka text. Na mile to andaza."""
    toks = T.tokens(beat.get("text", ""))
    words = []
    if aligned and len(aligned.get("words") or []) == len(toks):
        for (word, emph), w in zip(toks, aligned["words"]):
            words.append({"text": word, "emphasis": emph, "start": float(w["start"]),
                          "end": float(w["end"]), "aligned": bool(w.get("aligned"))})
        return words
    for w in T.estimate_times(toks, length):
        words.append({"text": w["text"], "emphasis": w.get("emphasis"),
                      "start": w["start"], "end": w["end"], "aligned": False})
    return words


def spoken_index(words, number):
    for i, w in enumerate(words):
        if T.same(T.word_number(w["text"]), number):
            return i
    return None


def anchor_index(words, screen_text):
    """Screen text ka pehla aisa shabd jo beat mein bola gaya ho."""
    for tok in T.tokens(screen_text):
        key = T.norm_word(tok[0])
        if len(key) < 3:
            continue
        for i, w in enumerate(words):
            if T.norm_word(w["text"]) == key:
                return i
    return None


def sync_window(words, index, out_start, end):
    """Shabd se LEAD pehle se shuru, kam se kam MIN_ONSCREEN der."""
    word = words[index]
    t_from = max(out_start, out_start + word["start"] - LEAD)
    t_to = min(end, t_from + ONSCREEN)
    if t_to - t_from < MIN_ONSCREEN:
        t_to = min(end, t_from + MIN_ONSCREEN)
    if t_to - t_from < MIN_ONSCREEN:
        t_from = max(out_start, t_to - MIN_ONSCREEN)
    return round(t_from, 2), round(t_to, 2)


def short_label(text, limit=48):
    """Kicker ek short label hai (DESIGN.md): list ho to pehla item, lamba ho to
    shabd ki boundary par kaat do - 1 line, SAFE ke andar."""
    if "|" in text:
        text = text.split("|")[0]
    text = text.strip(" -—|")
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[:cut.rfind(" ")]
    return cut.strip(" ,.;:-—")


def number_in_show(show):
    data = show.get("data")
    d = data if isinstance(data, dict) else {}
    raw = d.get("value") if (d and "value" in d) else data
    return raw, T.numbers_in(raw)


def clause_for(raw, number):
    """Data ke jis hisse mein number hai wahi label ka source hai."""
    for clause in re.split(r"[|;]", str(raw)):
        if any(T.same(x, number) for x in T.numbers_in(clause)):
            return clause
    return str(raw)


def find_number(beat_i, number, words_by_beat, chapters, count):
    """Pehle isi beat mein, phir isi chapter ke doosre beat mein bola gaya number."""
    idx = spoken_index(words_by_beat[beat_i], number)
    if idx is not None:
        return beat_i, idx
    if not re.fullmatch(r"c\d+", chapters[beat_i] or ""):
        return None
    for j in range(count):
        if j == beat_i or chapters[j] != chapters[beat_i]:
            continue
        idx = spoken_index(words_by_beat[j], number)
        if idx is not None:
            return j, idx
    return None


DARK_MAX = 50.0  # is se neeche mean brightness = "dark space shot"


def mean_luma(path, cache):
    """Photo ki mean brightness (0-255). Video ko dark nahi maante (naapna mehnga hai)."""
    key = str(path)
    if key in cache:
        return cache[key]
    try:
        with Image.open(ROOT / "public" / path) as im:
            v = sum(im.convert("L").resize((64, 36)).getdata()) / (64 * 36)
    except Exception:
        v = 255.0
    cache[key] = v
    return v


def plan_transitions(boundaries, total, dark_pair=None):
    """DESIGN.md Batch 1 + 2 ka transition budget.

    cut ~70%, dissolve ~20%, bacha hua "flex" budget: dipBlack chapter shuru par,
    phir special (push/zoomThrough/softWipe) - 30 sec mein ek, cycle mein.
    Batch 2: lumaFade sirf tab jab DONO shots dark hon (PIL se naapa), har type
    60 sec mein ek, aur wahi flex budget. Budget na ho to cut.
    """
    dark_pair = dark_pair or [False] * len(boundaries)
    n = len(boundaries)
    if not n:
        return []
    cut_n = round(0.70 * n)
    diss_n = round(0.20 * n)
    flex = max(0, n - cut_n - diss_n)
    dips = [i for i, b in enumerate(boundaries) if b["chapter"]]
    if len(dips) > flex:  # chapter zyada, cut se adjust
        cut_n = max(0, cut_n - (len(dips) - flex))
        flex = len(dips)
    types = ["cut"] * n
    for i in dips:
        types[i] = "dipBlack"

    # Batch 2 specials: eligible boundaries (dono shots dark), 60 s gap, har type ek baar
    b2_slots, last_b2 = [], -1e9
    for i, b in enumerate(boundaries):
        if i in dips or not dark_pair[i] or i < 2:
            continue
        if b["at"] - last_b2 >= 60.0:
            b2_slots.append(i)
            last_b2 = b["at"]
    free = flex - len(dips)
    free_b2 = min(len(b2_slots), max(0, free))
    if free_b2 == 0 and b2_slots and diss_n > round(0.10 * n):
        # flex khatam: ek dissolve ko cut karke lumaFade ko jagah do (10% se neeche nahi)
        free_b2, diss_n = 1, diss_n - 1
    for i in b2_slots[:free_b2]:
        types[i] = "lumaFade"

    # specials flex ke bache hisse se, ek 30 sec window mein ek
    free = free - free_b2
    slots = []
    last_at = -1e9
    for i, b in enumerate(boundaries):
        if i in dips or i < 2 or types[i] != "cut":  # lumaFade wali jagah nahi chhedte
            continue
        if b["at"] - last_at >= SPECIAL_GAP:
            slots.append(i)
            last_at = b["at"]
    specials = slots[:max(0, free)]
    for k, i in enumerate(specials):
        types[i] = SPECIALS[k % len(SPECIALS)]

    # dissolve ko bache hue positions par barabar baanto (Bresenham)
    rest = [i for i in range(n) if types[i] == "cut"]
    if rest and diss_n > 0:
        for k, i in enumerate(rest):
            if ((k + 1) * diss_n) // len(rest) > (k * diss_n) // len(rest):
                types[i] = "dissolve"
    return [{"type": t, "dur": 0.0 if t == "cut" else TRANS_SEC} for t in types]


def pick(pools, i, chapters, used, need, last):
    """Pehle apne beat ki file, phir paas wale beat ki bachi hui, aakhir mein repeat."""
    order = sorted(range(len(pools)), key=lambda j: (j != i, chapters[j] != chapters[i], abs(j - i)))
    items = [m for j in order for m in pools[j]]
    fits = [m for m in items if m["kind"] != "video" or m.get("duration", 0) >= need + 0.2]
    if not fits:  # chhoti video hi hai: photo pehle, warna jo hai
        fits = [m for m in items if m["kind"] != "video"] or items
    fresh = [m for m in fits if m["file"] not in used]
    if fresh:
        return fresh[0]
    again = [m for m in fits if m["file"] != last]
    return min(again, key=lambda m: used[m["file"]]) if again else None


def register(video_id):
    name = re.sub(r"-(\w)", lambda m: m.group(1).upper(), video_id)
    path = ROOT / "src/videos/index.ts"
    src = path.read_text("utf-8")
    if f"'./{video_id}'" in src:
        return
    new, count = re.subn(r"(\bVIDEOS\b[^=]*=\s*\[)", lambda m: f"{m.group(1)}{name}, ", src, count=1)
    if not count:
        sys.exit("src/videos/index.ts mein VIDEOS list nahi mili. Wo file chat mein bhejo.")
    path.write_text(f"import {{VIDEO as {name}}} from './{video_id}';\n" + new, "utf-8")


def main(video_id, limit=0):
    base = ROOT / "src/videos" / video_id
    public = ROOT / "public/videos" / video_id
    script = json.loads((base / "script.json").read_text("utf-8"))
    beats = script["beats"]
    index = json.loads((base / "media_index.json").read_text("utf-8"))

    wavs = sorted((public / "voice").glob("beat_*.wav"), key=lambda p: int(re.sub(r"\D", "", p.stem)))
    full = public / "voice/voice_full.wav"
    if len(wavs) != len(beats) or not full.exists():
        sys.exit(f"Voice adhoori: {len(wavs)} wav, {len(beats)} beats, voice_full: {full.exists()}")
    lengths = [wav_sec(p) for p in wavs]
    total = wav_sec(full)
    gap = max(0.0, (total - sum(lengths)) / max(len(beats) - 1, 1))
    src_starts = load_voice_starts(base, lengths, total)

    skip_file = base / "skip.txt"
    skip = set(skip_file.read_text("utf-8").split()) if skip_file.exists() else set()
    rejects_file = base / "media_rejects.json"
    rejects = json.loads(rejects_file.read_text("utf-8")) if rejects_file.exists() else []
    rejected_ids = {r.get("source_id") for r in rejects}
    rejected_titles = {(r.get("title") or "").strip().lower() for r in rejects}
    pools = []
    for beat in beats:
        items = [m for m in index if str(m["beat_id"]) == str(beat["id"]).lstrip()
                 and usable(m, skip, rejected_ids, rejected_titles)]
        if not items:  # script mein "b3" aur index mein 3 jaisa farak
            num = re.sub(r"\D", "", str(beat["id"]))
            items = [m for m in index if re.sub(r"\D", "", str(m["beat_id"])) == num
                     and usable(m, skip, rejected_ids, rejected_titles)]
        items.sort(key=lambda m: (bool(m.get("low_res")), m["kind"] != "video", -m.get("width", 0)))
        pools.append(items)
    if not any(pools):
        sys.exit("Koi kaam ki media nahi mili")

    count = min(limit, len(beats)) if limit > 0 else len(beats)
    chapters = [b.get("chapter", "") for b in beats]

    # Chapter card ka waqt: card se pehle 2.5 sec chuppi, phir beat ki awaaz.
    cards, seen_chapters = [], set()
    for i in range(count):
        chapter = chapters[i]
        m = re.fullmatch(r"c(\d+)", chapter)
        if m and chapter not in seen_chapters:
            seen_chapters.add(chapter)
            cards.append({"i": i, "num": int(m.group(1))})

    # Shot ka waqt (chuppi kisi ek padosi beat ka hissa banti hai, taaki shot
    # bekaar na badhe - card khud poori screen dhak leta hai).
    spans = [lengths[i] + (gap if i + 1 < len(lengths) else 0.0) for i in range(len(lengths))]

    def shots_for(span, fade=FADE):
        return max(1, math.ceil(span / max(0.5, MAX_SHOT - fade)))

    for card in cards:
        i = card["i"]
        if i == 0:
            card["owner"] = 0
            spans[0] += CARD_PAUSE
            continue
        prev_extra = shots_for(spans[i - 1] + CARD_PAUSE) - shots_for(spans[i - 1])
        next_extra = shots_for(spans[i] + CARD_PAUSE) - shots_for(spans[i])
        card["owner"] = i - 1 if prev_extra <= next_extra else i
        spans[card["owner"]] += CARD_PAUSE

    span_start, t = [], 0.0
    for span in spans:
        span_start.append(t)
        t += span
    end = t

    # Awaaz ka waqt: chuppi ke baad hi beat shuru hota hai
    speech_start = []
    for i in range(len(spans)):
        extra = CARD_PAUSE if any(c["i"] == i and c["owner"] == i for c in cards) else 0.0
        speech_start.append(span_start[i] + extra)

    def stop_at(i):
        return span_start[i + 1] if i + 1 < count else end

    timing = load_word_times(base)
    words_by_beat = []
    for i, beat in enumerate(beats[:count]):
        words_by_beat.append(beat_words(beat, lengths[i], timing.get(str(beat["id"]))))

    # Batch 4: 3D scenes (src/videos/<id>/scenes.json). Scene sirf usi vaakya par chalti
    # hai jo usay samjhata hai — baaki beat media shots hi rehta hai.
    scene_cfg = SC.load(base)
    scene_notes = []
    scene_plans = SC.plans(scene_cfg, beats, words_by_beat, speech_start, count, scene_notes)
    NOTES.extend(scene_notes)
    scene_by_beat = {p["i"]: p for p in scene_plans}
    if scene_cfg.get("scenes"):
        NOTES.append(f"scenes.json: {len(scene_plans)}/{len(scene_cfg['scenes'])} scene video mein")

    # Approved media wale beats ke "runs". Jis beat par koi approved file nahi,
    # uska time padosi approved shot mein chala jaata hai (khali shot nahi banta).
    runs = []
    i = 0
    while i < count:
        if pools[i]:
            runs.append({"i": i, "s": span_start[i], "stop": stop_at(i), "pool": pools[i]})
            i += 1
        elif runs:
            runs[-1]["stop"] = stop_at(i)
            NOTES.append(f"Beat {beats[i]['id']}: approved media nahi, pichla shot aage badha")
            i += 1
        else:
            j = i
            while j < count and not pools[j]:
                j += 1
            if j >= count:
                sys.exit("Koi approved media nahi mila. Pehle Media workflow chalao.")
            runs.append({"i": j, "s": span_start[i], "stop": stop_at(j), "pool": pools[j]})
            NOTES.append(f"Beat {beats[j]['id']}: shuru ke khali beats is shot mein aaye")
            i = j + 1

    # Chapter card se theek pehle ek cut hona chahiye, taaki dipBlack card par pade
    card_marks = sorted(round(speech_start[c["i"]] - CARD_PAUSE, 3)
                        for c in cards if c["i"] < count)

    cuts = []   # (beat_i, at, naya_beat?, scene_id)
    for k, run in enumerate(runs):
        fade = FADE if k + 1 < len(runs) else 0.0
        usable_span = max(0.5, MAX_SHOT - fade)   # shot + fade kabhi 7.5 se bada nahi
        marks = [t for t in card_marks if run["s"] + 0.4 < t < run["stop"] - 0.4]
        plan = scene_by_beat.get(run["i"])
        scene_edges = []
        if plan and run["s"] <= plan["start"] + 0.02 and plan["end"] < run["stop"] - 0.02:
            # beat ke run ke andar hi (0.02 s ka rounding farq sambhal lo)
            s0 = max(plan["start"], run["s"])
            plan = {**plan, "start": round(s0, 3), "dur": round(plan["end"] - s0, 3)}
            scene_by_beat[run["i"]] = plan
            scene_edges = [s0, plan["end"]]
        elif plan:
            NOTES.append(f"scene {plan['id']}: beat {beats[run['i']]['id']} ke run mein poori "
                         f"nahi aa rahi — media shot rahega")
        edges = sorted([run["s"]] + marks + scene_edges)
        for e, e0 in enumerate(edges):
            e1 = edges[e + 1] if e + 1 < len(edges) else run["stop"]
            seg = e1 - e0
            if seg <= 0.05:
                continue
            if scene_edges and abs(e0 - scene_edges[0]) < 1e-6 and abs(e1 - scene_edges[1]) < 1e-6:
                cuts.append((run["i"], e0, e == 0, plan["id"]))
                continue
            n = max(1, math.ceil(seg / usable_span))
            for j in range(n):
                cuts.append((run["i"], e0 + seg * j / n, j == 0 and e == 0, None))

    overlays, words, segments = [], [], []
    # 1) Chapter cards apni chuppi ke andar
    roadmap = script.get("roadmap", [])
    for card in cards:
        if card["i"] >= count or card["num"] > len(roadmap):
            continue
        pause = speech_start[card["i"]] - CARD_PAUSE
        overlays.append({"t_from": round(pause, 2),
                         "t_to": round(pause + CARD_PAUSE, 2),
                         "type": "chaptercard",
                         "props": {"number": card["num"], "title": roadmap[card["num"] - 1]},
                         "sync": {"pause": True, "beat": beats[card["i"]]["id"]}})

    # 2) Captions + overlays
    for i, beat in enumerate(beats[:count]):
        s, length = speech_start[i], lengths[i]
        words += [{"text": w["text"], "start": round(s + w["start"], 3),
                   "end": round(s + w["end"], 3), **({"emphasis": w["emphasis"]} if w["emphasis"] else {})}
                  for w in words_by_beat[i]]
        segments.append([round(s, 2), round(s + length, 2)])

        show = beat.get("show") or {}
        kind = show.get("type")
        found = None
        if kind == "number":
            raw, nums = number_in_show(show)
            for n in nums:
                hit = find_number(i, n, words_by_beat, chapters, count)
                if not hit:
                    NOTES.append(f"Beat {beats[i]['id']}: number {n} beat/ chapter mein "
                                 f"kahin bola nahi gaya, overlay nahi bana")
                    continue
                j, idx = hit
                d = show.get("data") if isinstance(show.get("data"), dict) else {}
                label = ""
                if j == i:
                    label = T.label_from_clause(clause_for(raw, n), n)
                label = label or T.label_from_text(beats[j].get("text", ""), n)
                if not label:
                    NOTES.append(f"Beat {beats[i]['id']}: number {n} ka label nahi mila")
                    continue
                if T.label_has_number(label, n):
                    NOTES.append(f"Beat {beats[i]['id']}: label mein number dohra raha tha: {label}")
                    label = T.label_from_clause(label, n) or label
                t_from, t_to = sync_window(words_by_beat[j], idx, speech_start[j], end)
                w = words_by_beat[j][idx]
                overlays.append({"t_from": t_from, "t_to": t_to, "type": "bignumber",
                                 "props": {"value": n, "decimals": T.decimals(n),
                                           "prefix": (d.get("prefix", "") if j == i else ""),
                                           "unit": (d.get("unit", "") if j == i else ""),
                                           "label": label},
                                 "sync": {"beat": beats[j]["id"], "word": w["text"],
                                          "spoken": round(speech_start[j] + w["start"], 3),
                                          "source": TIMING_SRC if w["aligned"] else "interp"}})
                if j != i:
                    NOTES.append(f"Beat {beats[i]['id']}: number {n} beat {beats[j]['id']} mein bola "
                                 f"gaya, overlay wahin laga")
                found = "bignumber"
        elif kind == "scale" or (kind == "text" and isinstance(show.get("data"), dict)
                                 and show["data"].get("date")):
            f = overlay_simple(show)
            if f:
                idx = anchor_index(words_by_beat[i], str(f[1].get("text", "")))
                if idx is None:
                    idx = 0
                found = f[0]
                t_from, t_to = sync_window(words_by_beat[i], idx, s, end)
                w = words_by_beat[i][idx]
                overlays.append({"t_from": t_from, "t_to": t_to, "type": found, "props": f[1],
                                 "sync": {"beat": beat["id"], "word": w["text"],
                                          "spoken": round(s + w["start"], 3),
                                          "source": TIMING_SRC if w["aligned"] else "interp"}})
        elif kind == "text":
            text = show.get("data") or show.get("title") or ""
            text = short_label(T.clean(str(text)))
            if text:
                idx = anchor_index(words_by_beat[i], text)
                if idx is None:
                    idx = 0
                found = "kicker"
                t_from, t_to = sync_window(words_by_beat[i], idx, s, end)
                w = words_by_beat[i][idx]
                overlays.append({"t_from": t_from, "t_to": t_to, "type": "kicker",
                                 "props": {"text": text},
                                 "sync": {"beat": beat["id"], "word": w["text"],
                                          "spoken": round(s + w["start"], 3),
                                          "source": TIMING_SRC if w["aligned"] else "interp"}})
        elif kind in ("diagram", "model3d"):
            NOTES.append(f"Beat {beat['id']}: {kind} baad mein ({show.get('scene', '')})")
        if not found and kind in ("number", "scale", "text"):
            NOTES.append(f"Beat {beat['id']}: overlay nahi laga, data = "
                         f"{json.dumps(show.get('data'))[:120]}")

    # 3) Batch 2 cards (DESIGN.md §2): sirf jab narration khud wajah de.
    def add_card(kind, props, beat_i, cands, dur, why):
        idx = next((c for c in cands if c is not None and words_by_beat[beat_i][c].get("aligned")), None)
        if idx is None:
            NOTES.append(f"Batch2 {kind} (beat {beats[beat_i]['id']}): whisper-aligned shabd nahi, skip")
            return None
        w = words_by_beat[beat_i][idx]
        spoken = speech_start[beat_i] + w["start"]
        t_from = max(0.0, round(spoken - 0.15, 2))
        t_to = round(t_from + dur, 3)
        for o in overlays:
            if o["type"] in ("chaptercard", "bignumber") and t_to > float(o["t_from"]) and t_from < float(o["t_to"]):
                NOTES.append(f"Batch2 {kind} (beat {beats[beat_i]['id']}): {o['type']} ke saath "
                             f"takraata ({t_from:.2f}-{t_to:.2f}), skip")
                return None
        ov = {"t_from": t_from, "t_to": t_to, "type": kind, "props": props,
              "sync": {"beat": beats[beat_i]["id"], "word": w["text"], "spoken": round(spoken, 3),
                       "source": TIMING_SRC if w.get("aligned") else "interp"}}
        overlays.append(ov)
        NOTES.append(f"Batch2 {kind} (beat {beats[beat_i]['id']}): {t_from:.2f}s — {why}")
        return ov

    def find_words(beat_i, tokens):
        keys = [T.norm_word(t) for t in tokens if t]
        return [idx for idx, w in enumerate(words_by_beat[beat_i]) if T.norm_word(w["text"]) in keys]

    # 3a. DateLocation — sirf jab date bola gaya ho (place sirf tab jab woh bhi bola jaye)
    DATE_RE = re.compile(
        r"\b(\d{1,2}\s+)?(January|February|March|April|May|June|July|August|September|"
        r"October|November|December)\s+(\d{4})\b", re.I)
    seen_dates = set()
    for i, beat in enumerate(beats[:count]):
        m = DATE_RE.search(beat["text"])
        if not m:
            continue
        date = " ".join(" ".join(x for x in m.groups() if x).split())
        if date.lower() in seen_dates:
            continue
        toks = date.split()
        cands = find_words(i, toks)
        if not cands:
            continue
        seen_dates.add(date.lower())
        add_card("datelocation", {"date": date}, i, cands, 3.6, f"date boli gayi: {date}")

    # 3b. TermCard — per video design_overlays.json se (term narration ka, meaning narration ke shabd)
    design_file = base / "design_overlays.json"
    if design_file.exists():
        try:
            design = json.loads(design_file.read_text("utf-8"))
        except ValueError:
            design = {}
        beat_ids = {b["id"]: k for k, b in enumerate(beats[:count])}
        for tc in design.get("termcards", []):
            bi = beat_ids.get(tc.get("beat"))
            if bi is None:
                continue
            cands = find_words(bi, str(tc.get("term", "")).split())
            if not cands:
                NOTES.append(f"Batch2 termcard (beat {tc.get('beat')}): term ka shabd beat mein nahi mila, skip")
                continue
            add_card("termcard", {"term": tc.get("term", ""), "meaning": tc.get("meaning", "")},
                     bi, cands, float(tc.get("dur", 3.6)), f"narration term samjha raha hai: {tc.get('term')}")

    # 3c. SourceTag — factual number + record source, par bignumber ke saath kabhi nahi
    SOURCES = {"nasa": "NASA", "esa": "ESA", "isro": "ISRO"}
    for i, beat in enumerate(beats[:count]):
        txt = beat["text"].lower()
        src = next((v for k, v in SOURCES.items() if f"{k} ke mutabik" in txt or f"{k} ne" in txt), None)
        if not src:
            continue
        nums = [k for k, w in enumerate(words_by_beat[i]) if re.search(r"\d", w["text"])]
        if not nums:
            continue
        add_card("sourcetag", {"text": f"SOURCE: {src}"}, i, nums, 3.6,
                 f"factual number + record source ({src})")

    # 1) Shots (media + camera). Transition ka waqt baad mein lagta hai, kyunki
    #    lumaFade ke liye dono shots ki brightness pehle naapni padti hai.
    shots, used, last = [], {}, None
    motors = [{"type": "pushin"}, {"type": "pullout"}, {"type": "pan"}, {"type": "pushin"},
              {"type": "pullout"}, {"type": "pan"}]
    scene_shots = {}
    for k, (i, at, new_beat, scene_id) in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else None
        dur = (nxt[1] - at) if nxt else end - at
        if scene_id:
            plan = scene_by_beat[i]
            blk = SC.block(plan, words_by_beat[i], speech_start, NOTES)
            shot = {"id": f"s{k + 1}", "dur": round(dur, 3),
                    "file": f"scene:{blk['kind']}", "motion": {"type": "static"},
                    "credit": plan["entry"].get("credit", ""), "scene": blk}
            scene_shots[plan["id"]] = {"id": shot["id"], "at": round(at, 2),
                                       "dur": round(dur, 2), "kind": blk["kind"],
                                       "sentence": " ".join(plan["entry"].get("sentences") or
                                                            [plan["entry"].get("sentence", "")])[:60]}
            shots.append(shot)
            continue
        item = pick(pools, i, chapters, used, dur, last)
        shot = {"id": f"s{k + 1}", "dur": round(dur, 3),
                "file": item["file"] if item else f"placeholder:{k % 4 + 1}"}
        if item:
            last = item["file"]
            used[last] = used.get(last, 0) + 1
            shot["credit"] = item.get("credit", "")
            if item["kind"] == "video":
                shot["motion"] = {"type": "static"}
            else:
                m = motors[k % len(motors)]
                motion = {"type": m["type"], "amount": CAM_AMOUNT, "ease": "linear"}
                if m["type"] == "pan":
                    motion["dir"] = "left" if (k // 3) % 2 == 0 else "right"
                shot["motion"] = motion
        shots.append(shot)

    # 2) Boundary + transition plan (dipBlack chapter par, lumaFade dark-dark par)
    luma_cache = {}
    dark = [True if sh["file"].startswith("scene:") else mean_luma(sh["file"], luma_cache) < DARK_MAX
            for sh in shots if not sh["file"].startswith("placeholder:")]
    if len(dark) < len(shots):
        dark = [False] * len(shots)
    boundaries = []
    for k in range(1, len(cuts)):
        boundaries.append({"at": cuts[k][1],
                           "chapter": any(abs(cuts[k][1] - c) <= 0.2 for c in card_marks)})
    dark_pair = [dark[k - 1] and dark[k] for k in range(1, len(shots))]
    plan = plan_transitions(boundaries, end, dark_pair)

    # 3) Transition + exact duration (agle shot ki transition pichle shot ki tail par
    #    overlap karti hai, isliye uska waqt is shot mein jodna padta hai)
    for k, shot in enumerate(shots):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else None
        tin_next = plan[k]["dur"] if nxt else 0.0
        shot["dur"] = round((nxt[1] - cuts[k][1] + tin_next), 3) if nxt else round(end - cuts[k][1], 3)
        if k:
            t = plan[k - 1]
            shot["transition"] = {"type": t["type"], "dur": round(t["dur"], 3)}
    # Batch 2.1: TermCard/DateLocation kabhi main object ko na chhue.
    # Pahle left side try, phir right (wahi offsets, mirror). Dono taraf object ho to
    # card us shot par dikhta hi nahi (aur us shot ka crop shift wapas hata diya jaata hai).
    CARD_TYPES = ("datelocation", "termcard")
    card_shots, crop_by_card = {}, {}
    for k, shot in enumerate(shots):
        s0 = cuts[k][1]
        s1 = cuts[k + 1][1] if k + 1 < len(cuts) else end
        for o in overlays:
            if o["type"] not in CARD_TYPES:
                continue
            if float(o["t_to"]) > s0 + 0.25 and float(o["t_from"]) < s1 - 0.25:
                card_shots.setdefault(id(o), []).append((k, s0, s1))
                if shot.pop("crop", None) is not None:
                    crop_by_card.setdefault(id(o), []).append(shot["id"])

    for o in list(overlays):  # copy: andar card hataya jaata hai
        if o["type"] not in CARD_TYPES or id(o) not in card_shots:
            continue
        spans = card_shots[id(o)]
        pick_shots = [(shots[k]["file"].split("/")[-1], 0.5, max(0.0, float(o["t_from"]) - s0))
                      for k, s0, s1 in spans]
        side, ok = FRAME.pick_side(video_id, pick_shots, o["type"])
        if not ok:
            NOTES.append(f"Batch2.1 {o['type']} ({o['t_from']:.2f}s): us shot par object hai "
                         f"({', '.join(c[0] for c in pick_shots)}) aur right side mein bhi — "
                         f"card nahi dikhega")
            overlays.remove(o)
            continue
        o.setdefault("props", {})["side"] = side
        # Jo shot us side par saaf nahi, wahan card khatam (min 3 s se kam ho to card hata do)
        cut_at = None
        for (k, s0, s1), (fname, crop, at) in zip(spans, pick_shots):
            if not FRAME.side_clean(video_id, fname, o["type"], side, crop, at):
                cut_at = s0
                break
        if cut_at is not None and float(o["t_to"]) > cut_at:
            new_to = round(cut_at, 3)
            if new_to - float(o["t_from"]) >= 3.0:
                NOTES.append(f"Batch2.1 {o['type']}: {o['t_to']:.2f}s -> {new_to:.2f}s "
                             f"(aage ka shot saaf nahi)")
                o["t_to"] = new_to
            else:
                NOTES.append(f"Batch2.1 {o['type']} ({o['t_from']:.2f}s): 3 s se kam bachta, skip")
                overlays.remove(o)
                continue
        NOTES.append(f"Batch2.1 {o['type']} ({o['t_from']:.2f}s): side {side}, object ko nahi chhoota")

    NOTES.append("transition mix: " + ", ".join(
        f"{t} {sum(1 for p_ in plan if p_['type'] == t)}" for t in
        ("cut", "dissolve", "dipBlack", "push", "zoomThrough", "softWipe", "matchDissolve",
         "focusPull", "lumaFade")) + f" | dark pairs {sum(dark_pair)}")

    # Frame rounding ka farq: video ka total bilkul `end` par hona chahiye, warna
    # aakhri voice part video se bahar nikal jaata hai (check_sync FAIL).
    FPS = 30
    total_fr, cursor = 0, 0
    for k, shot in enumerate(shots):
        ln = round(shot["dur"] * FPS)
        tr = shot.get("transition") or {}
        tin = 0 if (k == 0 or tr.get("type", "cut") == "cut") else min(round(tr.get("dur", TRANS_SEC) * FPS), ln - 1)
        cursor = (0 if k == 0 else cursor - tin) + ln
        total_fr = cursor
    deficit = round(end * FPS) - total_fr
    if deficit:
        last = shots[-1]
        last["dur"] = round((round(last["dur"] * FPS) + deficit) / FPS, 3)
        NOTES.append(f"Total {deficit:+d} frame se adjust hua (aakhri shot {last['dur']}s)")

    audio = {"voice": f"videos/{video_id}/voice/voice_full.wav", "voiceVolume": 1,
             "fadeIn": 0.3, "fadeOut": 1.5,
             "voiceParts": voice_parts(cards, speech_start, src_starts, total, count)}
    for name in ("music.mp3", "music.wav"):
        if (ROOT / "public/audio" / name).exists():
            audio.update({"music": f"audio/{name}", "musicVolume": 0.25,
                          "duck": {"amount": 0.35, "segments": segments}})
            break

    spec = {"id": video_id, "shots": shots, "overlays": overlays,
            "captions": {"style": "clean", "words": words, "maxWords": 7},
            "look": {"grade": "cold", "strength": 0.35, "grain": 0.08}, "audio": audio}
    (base / "spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), "utf-8")
    (base / "index.ts").write_text(
        "import spec from './spec.json';\nimport type {VideoSpec} from '../../engine/types';\n"
        "export const VIDEO: VideoSpec = spec as unknown as VideoSpec;\n", "utf-8")
    register(video_id)

    repeats = sum(v - 1 for v in used.values())
    empty = sum(s["file"].startswith("placeholder") for s in shots)

    # Batch 4: scene kahan chali, aur media kahan kam pad rahi hai
    for sid, info in scene_shots.items():
        NOTES.append(f"scene {sid}: shot {info['id']} {info['at']:.2f}-{info['at'] + info['dur']:.2f}s "
                     f"({info['dur']:.2f}s) — '{info['sentence']}...'")
    media_need = {}
    for (i, at, new_beat, sid) in cuts:
        if not sid:
            media_need[i] = media_need.get(i, 0) + 1
    short = []
    for i, n in sorted(media_need.items()):
        files = [m["file"] for m in pools[i]]
        if len(set(files)) < n:
            short.append((beats[i]["id"], len(set(files)), n, sorted({f.split("/")[-1] for f in files})))
    for beat_id, have, want, files in short:
        NOTES.append(f"media kam — beat {beat_id}: {want} media shot chahiye, sirf {have} distinct "
                     f"file ({', '.join(files)}) — repeat hoga")
    b2b = [shots[k]["id"] for k in range(1, len(shots))
           if shots[k]["file"] == shots[k - 1]["file"] and not shots[k]["file"].startswith("scene:")]
    if b2b:
        NOTES.append(f"WARNING: back-to-back repeat {len(b2b)} ({', '.join(b2b)})")
    longest = max((s["dur"], s["id"], s["file"].split("/")[-1]) for s in shots)
    NOTES.append(f"longest shot: {longest[0]:.2f}s ({longest[1]}, {longest[2]}) — cap "
                 f"{MAX_SHOT}s media, {SC.MAX_SCENE:.0f}s scene")

    (base / "director_notes.txt").write_text("\n".join(NOTES) + "\n", "utf-8")
    report = [f"Beats {count}/{len(beats)} | {end:.1f} sec | {len(shots)} shots | repeat {repeats} | "
              f"khali {empty} | scenes {len(scene_shots)} | media short {len(short)} | "
              f"overlays {len(overlays)} | cards {len(cards)} | "
              f"voice parts {len(audio['voiceParts'])} | music {'haan' if 'music' in audio else 'nahi'}"] + NOTES
    print("\n".join(report))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n\n".join(report) + "\n")


def voice_parts(cards, starts, src_starts, total, count):
    """voice_full.wav ke tukde: har card ki chuppi par audio rukta hai.

    File ko chheda nahi jaata - render ke waqt `start` se `dur` tak bajti hai.
    """
    split_at = {c["i"] for c in cards if c["i"] < count}
    parts, cur = [], None
    for i in range(min(count, len(starts))):
        if cur is None:
            cur = {"at": round(starts[i], 3), "start": round(src_starts[i], 3)}
        elif i in split_at:
            cur["dur"] = round(src_starts[i] - cur["start"], 3)
            parts.append(cur)
            cur = {"at": round(starts[i], 3), "start": round(src_starts[i], 3)}
    cur["dur"] = round(total - cur["start"], 3)
    parts.append(cur)
    return parts


def overlay_simple(show):
    """scale / datestamp jaisa overlay (number wale se alag, label ki zaroorat nahi)."""
    kind, data = show.get("type"), show.get("data")
    d = data if isinstance(data, dict) else {}
    if kind == "scale":
        a, b = d.get("a"), d.get("b")
        if not (isinstance(a, dict) and isinstance(b, dict)):
            return None
        na, nb = T.numeric_core(a.get("value")), T.numeric_core(b.get("value"))
        if na is None or nb is None:
            return None
        return "statcompare", {"a": {"value": na, "label": a.get("label", "")},
                               "b": {"value": nb, "label": b.get("label", "")},
                               "decimals": T.decimals(na, nb), "unit": d.get("unit", "")}
    if kind == "text" and d.get("date"):
        return "datestamp", {"text": str(d["date"])}
    return None


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
