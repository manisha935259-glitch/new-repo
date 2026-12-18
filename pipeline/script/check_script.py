"""Script checker: hook, roadmap, jargon, AI-jaisi bhasha, beat length."""
import json
import re
import sys
from pathlib import Path

WPS = 2.6  # bolne ki speed (words per second)
BAD = ["aaiye", "chaliye", "jaante hain", "jaanenge", "yaad rakhiye", "dastaan", "gaatha",
       "safar", "anokha", "adbhut", "ajoob", "namaste dosto", "namaste doston", "welcome",
       "swagat", "subscribe", "journey", "tapestry", "delve", "testament", "unveil"]
BAD_RE = [r"\b(ye|yeh) sirf .{0,40} nahi,? balki", r"kya aap jaante hain", r"kya aapko pata hai"]
HARD = ["nuqta", "anant", "aseem", "brahmand", "brahmaand", "khagol", "antariksh", "upgrah",
        "grah", "prakashvarsh", "gurutvakarshan", "sourmandal"]
JARGON = ["interstellar", "heliosphere", "heliopause", "trajectory", "gravity", "pixel",
          "volcano", "instrument", "light-day", "light-year", "orbit", "flyby", "plasma",
          "magnetometer", "probe", "golden record", "great red spot"]
MARK = ["matlab", "yaani", "yani", "kehte hain", "kehlata", "kehlati", "jaise"]


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"[\[\]*]", "", t)).strip()


def has(term, text):
    return re.search(r"(?<![\w-])" + re.escape(term.lower()) + r"(?![\w-])", text.lower()) is not None


def check(s):
    E, W = [], []
    beats = s.get("beats") or []
    if not beats:
        return ["beats khali hain"], W, {}
    texts = [clean(str(b.get("text", ""))) for b in beats]
    ids = [b.get("id") for b in beats]
    if len({str(i) for i in ids}) != len(ids):
        E.append("beat id repeat ho rahe hain")

    road = s.get("roadmap") or []
    n = len(road)
    chap = []
    for b in beats:
        if b.get("chapter") not in chap:
            chap.append(b.get("chapter"))
    exp = ["hook", "roadmap"] + [f"c{i}" for i in range(1, n + 1)] + ["outro"]
    if not 2 <= n <= 5:
        E.append("roadmap mein 2 se 5 cheezein chahiye")
    elif chap != exp:
        E.append(f"chapter order galat: mila {chap}, chahiye {exp}")
    else:
        r = next(k for k, b in enumerate(beats) if b.get("chapter") == "roadmap")
        if str(n) not in texts[r]:
            W.append(f"roadmap beat mein '{n}' (kitni cheezein) likha nahi")

    words, mood = 0, 0
    for b, t in zip(beats, texts):
        bid, low = b.get("id"), t.lower()
        w = len(t.split())
        words += w
        if w > 45:
            E.append(f"beat {bid}: {w} words, bahut lamba (max 45)")
        elif w < 6:
            W.append(f"beat {bid}: sirf {w} words, bahut chhota")
        for sent in re.split(r"(?<=[.?!])\s+", t):
            if len(sent.split()) > 25:
                W.append(f"beat {bid}: ek vakya 25 words se lamba")
        for p in BAD:
            if has(p, low):
                E.append(f"beat {bid}: AI-jaisa shabd '{p}'")
        for p in BAD_RE:
            if re.search(p, low):
                E.append(f"beat {bid}: AI-jaisa pattern '{p}'")
        for p in HARD:
            if has(p, low):
                W.append(f"beat {bid}: mushkil shabd '{p}'")
        raw = str(b.get("text", ""))
        if raw.count("[") != raw.count("]") or raw.count("*") % 2:
            W.append(f"beat {bid}: [ ] ya * jodi mein nahi")
        v = b.get("visual") or {}
        if not v.get("keywords"):
            E.append(f"beat {bid}: visual.keywords khali")
        if v.get("kind") not in ("photo", "video", "any"):
            E.append(f"beat {bid}: visual.kind photo/video/any hona chahiye")
        mood += 1 if v.get("mood") else 0
    if mood > 0.4 * len(beats):
        W.append("40% se zyada mood beats hain")

    pos = {str(i): k for k, i in enumerate(ids)}
    declared = []
    for t in s.get("terms") or []:
        name = str(t.get("term", "")).lower().strip()
        if not name:
            continue
        declared.append(name)
        where = [k for k, x in enumerate(texts) if has(name, x)]
        ex = pos.get(str(t.get("explained_in")))
        if not where:
            W.append(f"term '{name}' kisi beat mein nahi aaya")
        elif ex is None:
            E.append(f"term '{name}': explained_in beat nahi mila")
        elif ex > where[0]:
            E.append(f"'{name}' beat {ids[where[0]]} mein pehle aaya, samjhaya baad mein (beat {ids[ex]})")
        elif not any(m in texts[ex].lower() for m in MARK):
            W.append(f"'{name}' ki explanation beat {ids[ex]} mein saaf nahi (matlab/yaani likho)")
    for j in JARGON:
        if any(has(j, x) for x in texts) and not any(j in d or d in j for d in declared):
            W.append(f"'{j}' aaya par terms mein nahi, samjhaya?")

    sec = round(words / WPS)
    tgt = s.get("target_sec")
    if tgt and abs(sec - tgt) > 0.25 * tgt:
        W.append(f"length ~{sec} sec, target {tgt} sec")
    return E, W, {"beats": len(beats), "words": words, "sec": sec}


def readable(s):
    return "\n".join(f"{b.get('id')}. [{b.get('chapter')}] {clean(str(b.get('text', '')))}"
                     for b in s.get("beats", []))


def report(s, E, W, info):
    L = [f"Beats: {info.get('beats', 0)} | Words: {info.get('words', 0)} | "
         f"~{info.get('sec', 0)} sec (target {s.get('target_sec', '?')})", "", readable(s), ""]
    L += [f"ERROR: {e}" for e in E] + [f"WARN: {w}" for w in W]
    if s.get("verify"):
        L += ["", "VERIFY (ye facts khud jaanch lo):"] + [f"- {v}" for v in s["verify"]]
    if not E:
        L.append("\nOK: koi error nahi")
    return "\n".join(L)


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    errs, warns, inf = check(data)
    print(report(data, errs, warns, inf))
    sys.exit(1 if errs else 0)
