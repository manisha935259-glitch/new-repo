"""Script jaanchta hai. ERROR = rukna zaroori, WARN = dekh lo.
Chalane ka tarika:  python pipeline/script/check_script.py voyager-1
                    (ya seedha json ka path)"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WPS = 2.5  # bolne ki speed, shabd per second
CHAPTER_OK = re.compile(r"^(hook|roadmap|outro|c\d+)$")
SHOW_TYPES = {"footage", "diagram", "model3d", "number", "scale", "text"}
KINDS = {"photo", "video", "any"}
LIST_FIELDS = ("keywords", "must", "avoid", "title_must")

# Inme se koi bhi aaye to ERROR (bachkana ya AI jaisi bhasha)
BANNED = ["doston", "aaj hum dekhenge", "toh chaliye shuru karte hain",
          "jaisa ki aap jaante hain", "ghop andhera", "ghop andhere", "insani dabba",
          "nanha", "akela musafir", "kaali chadar", "brahmand ka sagar",
          "like subscribe", "like aur subscribe", "dekhne ka shukriya"]
# Bhaari kitabi Hindi: WARN
HARD = ["grah", "antariksh", "brahmand", "upgrah", "nakshatra", "vaigyanik"]
# Technical shabd: aaye to terms mein hone chahiye aur samjhaye hone chahiye
TECH = ["flyby", "plasma", "magnetometer", "light-day", "interstellar", "heliopause",
        "heliosphere", "deep space network", "termination shock", "cosmic ray",
        "gravity assist", "trajectory", "telemetry", "grand tour", "bow shock"]
CUES = ["yaani", "yani", "matlab", "jise", "yeh wo", "kehte hain", "kehlata"]
MISSIONS = ("Voyager|Apollo|Pioneer|Mariner|Viking|Galileo|Cassini|Juno|Gemini|Skylab|"
            "Sputnik|Luna|Surveyor|Ranger|Soyuz|Artemis|Explorer|Challenger|Discovery|"
            "Atlantis|Columbia|Endeavour")
MONTHS = {"January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"}

errors, warns = [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warns.append(msg)


def norm(s):
    return re.sub(r"\s+", " ", str(s).lower().replace("-", " ")).strip()


def has(term, text):
    return re.search(r"(?<!\w)" + re.escape(norm(term)) + r"(?!\w)", norm(text)) is not None


def find_script(arg):
    if arg.endswith(".json"):
        return Path(arg) if Path(arg).is_absolute() else ROOT / arg
    base = ROOT / "src/videos" / arg
    for name in ("script.json", "script_draft.json"):
        if (base / name).exists():
            return base / name
    return base / "script.json"


def check(data):
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        err("beats list nahi mili ya khali hai")
        return 0, 0
    if not data.get("title"):
        warn("title nahi hai")
    if not isinstance(data.get("roadmap"), list) or not 2 <= len(data["roadmap"]) <= 5:
        warn("roadmap mein 2 se 5 sawal/chapter hone chahiye")
    if not data.get("verify"):
        warn("verify list khali hai (numbers ki jaanch list)")
    if not data.get("sources"):
        warn("sources khali hain")
    target = data.get("target_sec") or 180

    terms = data.get("terms") or []
    term_map = {}
    for t in terms:
        if isinstance(t, dict) and t.get("term"):
            term_map[norm(t["term"])] = t.get("explained_in")

    ids, total_words, mood_count = [], 0, 0
    by_id = {}
    for i, b in enumerate(beats, 1):
        bid = b.get("id", i)
        tag = f"beat {bid}"
        ids.append(bid)
        by_id[bid] = b
        text = str(b.get("text") or "")
        if not text.strip():
            err(f"{tag}: text khali hai")
            continue
        clean = re.sub(r"[\[\]\*]", "", text)
        words = len(clean.split())
        total_words += words

        # chapter, show, visual
        if not CHAPTER_OK.match(str(b.get("chapter", ""))):
            err(f"{tag}: chapter galat ({b.get('chapter')}). hook, roadmap, c1.., outro hi chalega")
        show = b.get("show") or {}
        st = str(show.get("type", "")).lower()
        if st not in SHOW_TYPES:
            err(f"{tag}: show.type galat ({show.get('type')}). {', '.join(sorted(SHOW_TYPES))} mein se")
        if not str(show.get("scene", "")).strip():
            warn(f"{tag}: show.scene khali hai (kya dikhana hai)")
        v = b.get("visual")
        if not isinstance(v, dict):
            err(f"{tag}: visual block nahi hai")
            v = {}
        for f in LIST_FIELDS:
            if f in v and not isinstance(v[f], list):
                err(f"{tag}: visual.{f} LIST hona chahiye, text nahi (media search toot jaati hai)")
        kw = v.get("keywords")
        if st == "footage" and not (isinstance(kw, list) and kw):
            err(f"{tag}: footage beat mein visual.keywords (list) zaroori hai")
        if isinstance(kw, list):
            for k in kw:
                if len(str(k).split()) > 5:
                    warn(f"{tag}: keyword bahut lamba ('{str(k)[:30]}...'), 2-4 shabd rakho")
        if v.get("kind") and str(v["kind"]).lower() not in KINDS:
            err(f"{tag}: visual.kind galat ({v['kind']}). photo, video ya any")
        if v.get("mood"):
            mood_count += 1

        # lambai
        if words > 45:
            err(f"{tag}: {words} shabd, 45 se zyada (bahut lamba)")
        elif words > 40:
            warn(f"{tag}: {words} shabd, 40 se kam rakho")
        elif words < 8:
            warn(f"{tag}: sirf {words} shabd, bahut chhota")

        # markup
        if text.count("[") != text.count("]"):
            err(f"{tag}: [ ] jodi mein nahi hain")
        if text.count("*") % 2:
            err(f"{tag}: * jodi mein nahi hain")
        if len(re.findall(r"\*[^*]+\*", text)) > 2:
            warn(f"{tag}: *key* shabd 2 se zyada hain")
        if re.search(r"[\u0900-\u097F]", text):
            err(f"{tag}: Devanagari likha hai, sirf Roman Hinglish chalega")
        if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", text):
            err(f"{tag}: emoji hai, hatao")

        low = clean.lower()
        for p in BANNED:
            if p in low:
                err(f"{tag}: mana wala phrase '{p}'")
        for h in HARD:
            if has(h, low):
                warn(f"{tag}: mushkil shabd '{h}'")

        # digit wale naam (voice galat padhti hai)
        for m in re.finditer(rf"\b({MISSIONS})\s*-?\s*(\d+)\b", clean):
            err(f"{tag}: '{m.group(0)}' digit mein hai, shabdon mein likho (jaise 'Voyager One')")
        for m in re.finditer(r"\b([A-Z][a-z]+)\s+(\d{1,2})\b", clean):
            if m.group(1) not in MONTHS and not re.match(MISSIONS, m.group(1)):
                warn(f"{tag}: '{m.group(0)}' digit wala naam, voice galat pad sakti hai")

        # lagbhag rule
        if re.search(r"\d[\d,\.]*\s*(billion|million|km|ghante|light)", low) and "lagbhag" not in low:
            warn(f"{tag}: badalne wala number lagta hai, 'lagbhag' likho?")

        # technical shabd
        for t in TECH:
            if has(t, low):
                if norm(t) not in term_map:
                    warn(f"{tag}: '{t}' aaya par terms mein nahi, samjhaya?")

    # ids
    if len(set(ids)) != len(ids):
        err("beat id dohre hain")

    # terms ki jaanch
    for tname, exp in term_map.items():
        b = by_id.get(exp)
        if b is None:
            warn(f"term '{tname}': explained_in beat {exp} mila nahi")
            continue
        btxt = re.sub(r"[\[\]\*]", "", str(b.get("text") or ""))
        if not has(tname, btxt):
            warn(f"term '{tname}': beat {exp} mein ye shabd nahi hai")
        elif not any(c in btxt.lower() for c in CUES):
            warn(f"term '{tname}': beat {exp} mein samjhane wala shabd nahi (yaani/matlab likho)")

    # structure
    n = len(beats)
    if n < 14 or n > 18:
        warn(f"beats {n} hain, 14 se 18 rakho")
    if str(beats[0].get("chapter")) != "hook":
        warn("pehla beat hook hona chahiye")
    if str(beats[-1].get("chapter")) != "outro":
        warn("aakhri beat outro hona chahiye")
    if not any(str(b.get("chapter")) == "roadmap" for b in beats):
        warn("roadmap beat nahi hai")
    if mood_count / n > 0.3:
        warn(f"{mood_count} beats mood hain (30% se kam rakho)")

    # DESIGN.md rule: har chapter ka pehla beat chapter title (roadmap sawal) bolta hai.
    roadmap = data.get("roadmap") or []
    seen = set()
    for b in beats:
        ch = str(b.get("chapter"))
        if not CHAPTER_OK.match(ch) or ch in seen or not re.fullmatch(r"c(\d+)", ch):
            continue
        seen.add(ch)
        num = int(re.fullmatch(r"c(\d+)", ch).group(1))
        if num > len(roadmap):
            continue
        title_words = [w for w in re.findall(r"[a-z0-9]+", str(roadmap[num - 1]).lower())]
        beat_words = set(re.findall(r"[a-z0-9]+", str(b.get("text", "")).lower()))
        if not title_words:
            continue
        hit = sum(1 for w in title_words if w in beat_words) / len(title_words)
        if hit < 0.8:
            warn(f"chapter {ch}: pehla beat chapter title nahi bolta "
                 f"({hit:.0%} shabd mile) - SCRIPT_RULES.md section 3")

    # kul lambai
    est = round(total_words / WPS)
    if est > target * 1.5:
        err(f"script bahut lambi hai: ~{est} sec, target {target}")
    elif est > target * 1.1:
        warn(f"script lambi hai: ~{est} sec, target {target}")
    elif est < target * 0.8:
        warn(f"script chhoti hai: ~{est} sec, target {target}")
    return n, total_words


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "voyager-1"
    path = find_script(arg)
    if not path.exists():
        sys.exit(f"ERROR: file nahi mili: {path}")
    try:
        data = json.loads(path.read_text("utf-8"))
    except ValueError as e:
        sys.exit(f"ERROR: JSON galat hai: {e}")
    n, words = check(data)
    target = data.get("target_sec") or 180
    lines = [f"Beats: {n} | Words: {words} | ~{round(words / WPS)} sec (target {target})"]
    lines += [f"ERROR: {m}" for m in errors] + [f"WARN: {m}" for m in warns]
    out = "\n".join(lines)
    print(out)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("```\n" + out + "\n```\n")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
