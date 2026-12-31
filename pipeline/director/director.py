"""Director v1: script + voice + media -> spec.json.

Ab teen cheezein asli hain:
- Chapter card se pehle 2.5 sec ki chuppi (screen par card, koi awaaz/caption nahi).
- Word timing word_times.json se (faster-whisper), andaza sirf fallback.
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
sys.path.insert(0, str(ROOT / "pipeline"))
from lib import text as T  # noqa: E402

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
    if data.get("total") and data.get("matched") is not None:
        NOTES.append(f"word timing: {data['matched']}/{data['total']} shabd whisper se aligned")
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


def plan_transitions(boundaries, total):
    """DESIGN.md Batch 1 ka transition budget.

    cut ~70%, dissolve ~20%, bacha hua "flex" budget: dipBlack chapter shuru par,
    phir special (push/zoomThrough/softWipe) - 30 sec mein ek, cycle mein.
    """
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

    # specials flex ke bache hisse se, ek 30 sec window mein ek
    free = flex - len(dips)
    slots = []
    last_at = -1e9
    for i, b in enumerate(boundaries):
        if i in dips or i < 2:  # shuru mein special nahi (pehle 2 boundary)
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

    cuts = []
    for k, run in enumerate(runs):
        fade = FADE if k + 1 < len(runs) else 0.0
        usable_span = max(0.5, MAX_SHOT - fade)   # shot + fade kabhi 7.5 se bada nahi
        marks = [t for t in card_marks if run["s"] + 0.4 < t < run["stop"] - 0.4]
        edges = [run["s"]] + marks
        for e, e0 in enumerate(edges):
            e1 = edges[e + 1] if e + 1 < len(edges) else run["stop"]
            seg = e1 - e0
            if seg <= 0.05:
                continue
            n = max(1, math.ceil(seg / usable_span))
            for j in range(n):
                cuts.append((run["i"], e0 + seg * j / n, j == 0 and e == 0))

    timing = load_word_times(base)
    words_by_beat = []
    for i, beat in enumerate(beats[:count]):
        words_by_beat.append(beat_words(beat, lengths[i], timing.get(str(beat["id"]))))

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
                                          "source": "whisper" if w["aligned"] else "interp"}})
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
                                          "source": "whisper" if w["aligned"] else "interp"}})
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
                                          "source": "whisper" if w["aligned"] else "interp"}})
        elif kind in ("diagram", "model3d"):
            NOTES.append(f"Beat {beat['id']}: {kind} baad mein ({show.get('scene', '')})")
        if not found and kind in ("number", "scale", "text"):
            NOTES.append(f"Beat {beat['id']}: overlay nahi laga, data = "
                         f"{json.dumps(show.get('data'))[:120]}")

    # Boundary = har shot ke aane ka transition (pehla shot chhod kar)
    boundaries = []
    for k in range(1, len(cuts)):
        prev_beat, beat_i = cuts[k - 1][0], cuts[k][0]
        boundaries.append({"at": cuts[k][1],
                           "chapter": any(abs(cuts[k][1] - c) <= 0.2 for c in card_marks)})
    plan = plan_transitions(boundaries, end)

    shots, used, last = [], {}, None
    motors = [{"type": "pushin"}, {"type": "pullout"}, {"type": "pan"}, {"type": "pushin"},
              {"type": "pullout"}, {"type": "pan"}]
    for k, (i, at, new_beat) in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else None
        # agle shot ki transition pichle shot ki tail par overlap karti hai, isliye
        # uska waqt is shot mein jodna padta hai (warna video chhoti reh jaati hai)
        tin = plan[k]["dur"] if nxt else 0.0
        dur = (nxt[1] - at + tin) if nxt else end - at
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
        if k:
            t = plan[k - 1]
            shot["transition"] = {"type": t["type"], "dur": round(t["dur"], 3)}
        shots.append(shot)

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
    report = [f"Beats {count}/{len(beats)} | {end:.1f} sec | {len(shots)} shots | repeat {repeats} | "
              f"khali {empty} | overlays {len(overlays)} | cards {len(cards)} | "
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
