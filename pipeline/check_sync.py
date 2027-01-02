"""Sync check: screen text wahi waqt dikhe jab uska shabd bola gaya ho.

Rules (task ke hisaab se):
- Overlay apne bole gaye shabd se 0 se 0.2 sec pehle aaye, kabhi usse pehle nahi.
- Screen par kam se kam 3 sec rahe.
- Chapter card ke 2.5 sec chuppi mein na awaaz ho, na caption.
- Big number ka label neeche, number dohra na ho.
- Overlay ka waqt align se aaya ho (edge-tts stamps ya whisper; andaza ho to fail).

Usage:
  python pipeline/check_sync.py <video_id>
  python pipeline/check_sync.py <video_id> --audio out/video-<id>.mp4
  python pipeline/check_sync.py <video_id> --append reports/<id>.md
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import text as T  # noqa: E402

MAX_LEAD = 0.2       # itna pehle tak theek
MIN_ONSCREEN = 3.0
CARD_SEC = 2.5
FPS = 30
TOL = 0.011


def load(path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return default


def spec_end(shots):
    """Engine layout: transition ka overlap shot ki dur mein shamil hai."""
    cursor = 0.0
    for i, shot in enumerate(shots):
        length = round(float(shot.get("dur", 0)) * FPS)
        t = shot.get("transition")
        tin = 0 if (i == 0 or not t or t.get("type") == "cut") else min(
            round(float(t.get("dur", 0.8)) * FPS), length - 1)
        start = 0 if i == 0 else cursor - tin
        cursor = start + length
    return cursor / FPS


def screen_text(o):
    p = o.get("props") or {}
    kind = o.get("type")
    if kind == "bignumber":
        value = p.get("value")
        unit = p.get("unit") or ""
        label = (p.get("label") or "").upper()
        return f"{p.get('prefix', '')}{value}{(' ' + unit) if unit else ''} — {label}"
    if kind == "chaptercard":
        return f"CHAPTER {p.get('number')}: {p.get('title', '')}"
    if kind == "datelocation":
        place = p.get("place")
        return f"{p.get('date', '')}{(' — ' + place) if place else ''}"
    if kind == "termcard":
        return f"{p.get('term', '')} — {p.get('meaning', '')}"
    if kind == "sourcetag":
        return str(p.get("text", ""))
    if kind == "statcompare":
        a, b = p.get("a") or {}, p.get("b") or {}
        return f"{a.get('value')} {a.get('label', '')} / {b.get('value')} {b.get('label', '')}"
    return str(p.get("text", ""))


def fmt(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def check(video_id):
    base = ROOT / "src/videos" / video_id
    spec = load(base / "spec.json", {})
    overlays = spec.get("overlays") or []
    words = (spec.get("captions") or {}).get("words") or []
    parts = ((spec.get("audio") or {}).get("voiceParts") or [])
    end = spec_end(spec.get("shots") or [])
    rows, fails = [], []

    cards = [o for o in overlays if o.get("type") == "chaptercard"]
    scenes = [sh for sh in (spec.get("shots") or [])
              if str(sh.get("file", "")).startswith("scene:") and sh.get("scene")]
    if not cards and not scenes:
        fails.append("koi chapter card nahi mila (spec mein chaptercard overlay nahi)")

    # 0) Batch 3 scene labels: har label apne bole gaye shabd se 0.15 s pehle
    cap_words = (spec.get("captions") or {}).get("words") or []
    cap_norm = {T.norm_word(w["text"]) for w in cap_words}
    for sh in scenes:
        sc = sh["scene"]
        labs = sc.get("labels") or []
        if len(labs) > 4:
            fails.append(f"scene {sc.get('kind')}: {len(labs)} labels (max 4)")
        for lab in labs:
            spoken = lab.get("spoken")
            appear = lab.get("at")
            if spoken is None or appear is None:
                fails.append(f"scene label '{lab.get('id')}': JSON mein at/spoken nahi")
                continue
            diff = float(spoken) - float(appear)
            verdict = "OK"
            if diff < -TOL:
                verdict = f"FAIL: shabd se {-diff:.2f}s PEHLE"
            elif abs(diff - 0.15) > 0.011:
                verdict = f"FAIL: {diff:.3f}s lead (0.15 hona chahiye)"
            if T.norm_word(lab.get("word", "")) not in cap_norm:
                verdict = f"FAIL: word '{lab.get('word')}' captions mein bola nahi gaya"
            if verdict != "OK":
                fails.append(f"scene label '{lab.get('id')}': {verdict}")
            rows.append({"n": len(rows) + 1, "kind": f"scene:{lab.get('id')}",
                         "text": lab.get("text", ""), "appear": float(appear),
                         "spoken": float(spoken), "diff": diff,
                         "onscreen": float(sc.get("dur", 0)) - float(appear),
                         "source": "scene-json", "verdict": verdict})

    # 1) har overlay ka waqt + screen time
    for n, o in enumerate(overlays, 1):
        sync = o.get("sync") or {}
        kind = o.get("type")
        appear, gone = float(o["t_from"]), float(o["t_to"])
        onscreen = gone - appear
        spoken = sync.get("spoken")
        source = "pause" if sync.get("pause") else sync.get("source", "?")
        diff = (float(spoken) - appear) if spoken is not None else None
        verdict = "OK"
        if kind == "chaptercard":
            if abs(onscreen - CARD_SEC) > TOL:
                verdict = f"FAIL: card {onscreen:.2f}s (2.5 hona chahiye)"
            source = "chuppi"
        else:
            if spoken is None:
                verdict = "FAIL: spec mein sync/sh spoken time nahi"
            elif diff < -TOL:
                verdict = f"FAIL: shabd se {abs(diff):.2f}s PEHLE aa gaya"
            elif diff > MAX_LEAD + TOL:
                verdict = f"FAIL: shabd se {diff:.2f}s baad (0.2 se zyada)"
            if onscreen < MIN_ONSCREEN - TOL:
                verdict = f"FAIL: sirf {onscreen:.2f}s screen par (3s se kam)"
            if source == "interp":
                verdict = "FAIL: shabd ka waqt andaza hai (align nahi hua)"
            if gone > end + TOL:
                verdict = f"FAIL: video {end:.2f}s par khatam, overlay {gone:.2f}s tak"
        if verdict != "OK":
            fails.append(f"{kind} #{n}: {verdict}")
        rows.append({"n": n, "kind": kind, "text": screen_text(o), "appear": appear,
                     "spoken": float(spoken) if spoken is not None else None,
                     "diff": diff, "onscreen": onscreen, "source": source, "verdict": verdict})

    # 2) bignumber design: label ho, number dohra na ho
    for o in overlays:
        if o.get("type") != "bignumber":
            continue
        p = o.get("props") or {}
        label = (p.get("label") or "").strip()
        if not label:
            fails.append(f"bignumber {p.get('value')}: label khali")
        elif T.label_has_number(label, p.get("value")):
            fails.append(f"bignumber {p.get('value')}: label number dohra raha hai ({label})")

    # 3) chapter card ke waqt na caption, na awaaz
    for c in cards:
        a, b = float(c["t_from"]), float(c["t_to"])
        for w in words:
            if float(w["end"]) > a + TOL and float(w["start"]) < b - TOL:
                fails.append(f"card {c.get('props', {}).get('number')}: caption '{w['text']}' "
                             f"chuppi ke andar ({w['start']:.2f}-{w['end']:.2f})")
                break
        for p in parts:
            pa, pb = float(p["at"]), float(p["at"]) + float(p["dur"])
            if pb > a + TOL and pa < b - TOL:
                fails.append(f"card {c.get('props', {}).get('number')}: awaaz chuppi ke andar "
                             f"({pa:.2f}-{pb:.2f} vs {a:.2f}-{b:.2f})")
                break
        for o in overlays:
            if o is c or o.get("type") == "chaptercard":
                continue
            if float(o["t_to"]) > a + TOL and float(o["t_from"]) < b - TOL:
                fails.append(f"card {c.get('props', {}).get('number')}: doosra overlay "
                             f"({o.get('type')}) chuppi ke andar")

    # 4) awaaz ke tukde: chuppi par audio band hona chahiye (render se pehle wala check)
    if parts:
        starts = sorted([(float(p["at"]), float(p["at"]) + float(p["dur"])) for p in parts])
        for a, b in starts:
            if a < -TOL or b > end + TOL:
                fails.append(f"voice part {a:.2f}-{b:.2f} video ({end:.2f}s) ke bahar")

    return rows, fails, end



def audio_check(path, cards, words, video_id="video"):
    """Render hui file ki awaaz naapo: chuppi ke andar bolna nahi chahiye."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
           "-f", "s16le", "-"]
    try:
        raw = subprocess.check_output(cmd)
    except (OSError, subprocess.CalledProcessError) as e:
        return [f"audio check nahi ho paya: {e}"], []
    import array
    pcm = array.array("h")
    pcm.frombytes(raw[: len(raw) - (len(raw) % 2)])
    rate, win = 16000, 1600  # 0.1 sec

    def level(a, b):
        i, j = max(0, int(a * rate)), min(len(pcm), int(b * rate))
        if j <= i:
            return 0.0
        total = 0.0
        for k in range(i, j, 8):  # thoda skip, tez rahe
            total += float(pcm[k]) ** 2
        count = len(range(i, j, 8)) or 1
        return (total / count) ** 0.5

    speech = [level(float(w["start"]), float(w["end"])) for w in words
              if float(w["end"]) - float(w["start"]) > 0.25][:400]
    speech = sorted(speech)
    base_level = speech[len(speech) // 2] if speech else 0.0
    rows, fails = [], []
    for c in cards:
        a, b = float(c["t_from"]), float(c["t_to"])
        strip = [level(t, t + 0.1) for t in
                 [a + k * 0.1 for k in range(int((b - a) / 0.1))]]
        loud = max(strip) if strip else 0.0
        limit = max(120.0, 0.12 * base_level)
        rows.append({"card": c.get("props", {}).get("number"), "a": a, "b": b,
                     "level": loud, "limit": limit, "base": base_level,
                     "strip": " ".join(f"{v:.0f}" for v in strip)})
        if loud > limit:
            fails.append(f"card {c.get('props', {}).get('number')}: chuppi ke andar awaaz "
                         f"(level {loud:.0f} > {limit:.0f}, bolne ka level {base_level:.0f})")
    return fails, rows


def markdown(video_id, rows, fails, end, audio_rows):
    out = [f"# Screen text vs awaaz — `{video_id}`", "",
           f"Video {end:.2f} s · overlays {len(rows)} · "
           f"**{'PASS' if not fails else 'FAIL'}**", ""]
    if fails:
        out += ["## Fail", ""] + [f"- {f}" for f in fails] + [""]
    out += ["| # | overlay | screen text | appear (s) | spoken (s) | diff (s) | on screen (s) | source | verdict |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        text = r["text"].replace("|", "/")
        if len(text) > 72:
            text = text[:69] + "..."
        out.append(f"| {r['n']} | {r['kind']} | {text} | {r['appear']:.2f} | "
                   f"{fmt(r['spoken'])} | {fmt(r['diff'])} | {r['onscreen']:.2f} | "
                   f"{r['source']} | {r['verdict']} |")
    if audio_rows:
        out += ["", "## Chapter card ki chuppi (render ki awaaz se naapa)", "",
                "| card | chuppi (s) | awaaz level | limit | bolne ka level | 0.1s profile |",
                "| --- | --- | --- | --- | --- | --- |"]
        for a in audio_rows:
            out.append(f"| {a['card']} | {a['a']:.2f}-{a['b']:.2f} | {a['level']:.0f} | "
                       f"{a['limit']:.0f} | {a['base']:.0f} | {a.get('strip', '')} |")
    return "\n".join(out) + "\n"


def main(video_id):
    audio = None
    append = None
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--audio":
            audio = args[i + 1]
            i += 2
        elif args[i] == "--append":
            append = args[i + 1]
            i += 2
        else:
            i += 1
    rows, fails, end = check(video_id)
    audio_rows = []
    if audio and Path(audio).exists():
        base = ROOT / "src/videos" / video_id
        spec = load(base / "spec.json", {})
        cards = [o for o in (spec.get("overlays") or []) if o.get("type") == "chaptercard"]
        words = (spec.get("captions") or {}).get("words") or []
        a_fails, audio_rows = audio_check(audio, cards, words, video_id)
        fails += a_fails
    md = markdown(video_id, rows, fails, end, audio_rows)
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / f"sync-{video_id}.md").write_text(md, "utf-8")
    if append:
        target = Path(append)
        with open(target, "a", encoding="utf-8") as f:
            f.write("\n\n" + md)
    print(md)
    if fails:
        print(f"SYNC CHECK FAIL ({len(fails)})")
        sys.exit(1)
    print("SYNC CHECK PASS: har screen text apne shabd ke saath, card ke waqt chuppi")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: check_sync.py <video_id> [--audio file] [--append report.md]")
    main(sys.argv[1])
