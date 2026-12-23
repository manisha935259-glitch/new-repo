"""Beat-wise media candidates dhundhta hai.
Real NASA sirf 'footage' beats ke liye. Baaki beats ke liye stock
(Pixabay + NASA generic space + Wikimedia Commons)."""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
NASA_SEARCH = "https://images-api.nasa.gov/search"
WIKI_API = "https://commons.wikimedia.org/w/api.php"
MAX_PER_BEAT = 40
MIN_NASA_OK = 2  # real beat mein isse kam NASA mile to stock se bharo
STOCK_TOP = 40   # har source se kitne stock candidates rakhne hain

# Real beats par apne aap lagte hain (title, tags, description mein).
# Jo shabd beat ke apne keywords/title_must mein ho, wo yahan se hat jaata hai.
GLOBAL_AVOID = ["patch", "crew-11", "crew 11", "artemis", "hubble", "logo", "sls",
                "solar sail", "kuiper", "sedna", "transneptunian", "ibex"]
# Real beats: sirf title mein ye aaye to hata do (anya mission ki photo, log ki photo)
REAL_TITLE_AVOID = ["messenger", "apollo", "cassini", "starfield", "kraken", "ligeia",
                    "new horizons", "juno", "n/a", "conference", "pilot", "commander",
                    "portrait", "pose", "poses", "panel", "press"]
# Stock par halka filter (Hubble/Webb ki nebula photo yahan theek hain)
STOCK_AVOID = ["patch", "crew-11", "crew 11", "artemis", "logo", "sls", "astronaut",
               "rocket"]
# Stock mein ye shabd title mein aaye to hata do (chart, map, game, poster, log, model)
STOCK_TITLE_AVOID = ["chart", "diagram", "map", "maps", "comparison", "scale", "montage",
                     "engraving", "plate", "viewed", "eclipse", "official", "infographic",
                     "moons", "poster", "sketch", "drawing", "spectrum", "graph",
                     "untangled", "mixer", "projection", "starfield", "game", "screenshot",
                     "menu", "creator", "hangar", "n/a", "network", "antenna", "antennas",
                     "model", "skylab", "tracing", "history", "legacy", "proxies",
                     "conference", "pilot", "press", "portrait"]
# Title mein ye text aaye to hata do (text card, talk, log, news, anya mission)
GLOBAL_TITLE_SUBSTR = ["?", "segment", "introduction to", "sciencecast", "@nasa",
                       "this week", "interview", "briefing", "anniversary", "museum",
                       "reacts", "test system", "atmospheric", "solar sail", "kuiper",
                       "sedna", "transneptunian"]
# Wikimedia: category mein inme se kuch ho (space wali photo), aur BAD wala na ho
WIKI_SPACE_CAT = ["space", "astronomy", "astronomical", "nasa", "nebula", "nebulae", "galaxy",
                  "galaxies", "planet", "planets", "solar system", "sun", "moon", "stars",
                  "telescope", "spacecraft", "satellite", "cosmos", "earth observation"]
WIKI_BAD_CAT = ["video game", "video games", "screenshot", "screenshots", "games", "game",
                "cartoon", "logo", "posters"]
# Stock queries (beat ke hisaab se ghoomte hain, taaki sab beats mein ek jaisa na aaye)
STOCK_POOL = ["deep space stars", "nebula", "galaxy", "earth from space",
              "solar system planets", "milky way", "sun corona", "starfield",
              "star cluster", "supernova remnant", "jupiter planet", "saturn rings",
              "moon surface", "night sky stars"]

session = requests.Session()
session.headers["User-Agent"] = "new-repo-media/1.0 (video project; GitHub Actions)"


def get_json(url, params=None, tries=3):
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=30)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            if i == tries - 1:
                # URL print nahi karte, usme API key ho sakti hai
                print(f"  ! request fail: {type(e).__name__}")
                return None
            time.sleep(2 * (i + 1))


def as_list(x):
    """List ya text dono chalega. Text ko ',' ';' ya 'or' se todkar list banata hai."""
    if x is None:
        return []
    if isinstance(x, list):
        return [str(i).strip() for i in x if str(i).strip()]
    s = str(x).strip()
    return [p.strip() for p in re.split(r",|;|\bor\b", s) if p.strip()]


def kw_list(x):
    """Keywords: text ho to poora ek keyword."""
    if isinstance(x, list):
        return [str(i).strip() for i in x if str(i).strip()]
    s = str(x or "").strip()
    return [s] if s else []


def norm_kind(x):
    x = str(x or "any").lower()
    if x in ("video", "footage"):
        return "video"
    if x in ("photo", "image", "picture"):
        return "photo"
    return "any"


def has(term, text):
    """Poore shabd ka match. 'a|b' matlab a ya b."""
    for t in term.lower().split("|"):
        if re.search(r"(?<!\w)" + re.escape(t.strip()) + r"(?!\w)", text):
            return True
    return False


def passes(title, desc, tags, must, avoid, title_must, text_must=(), title_avoid=()):
    title, desc, tags = title.lower(), desc.lower(), tags.lower()
    full = f"{title} {desc} {tags}"
    if title.strip() in ("", "n/a"):
        return False
    if any(s in title for s in GLOBAL_TITLE_SUBSTR):
        return False
    if not all(has(m, full) for m in must):
        return False
    if not all(has(m, full) for m in text_must):
        return False
    # title_must: ab title, description aur tags, teeno mein dekhte hain
    # (servicing mission jaisi photos ke title mein aksar mission ka naam nahi hota)
    if not all(has(m, full) for m in title_must):
        return False
    for a in avoid:
        if a.lower() == "voyager 2":
            # Voyager 2 tabhi chalega jab saath mein Voyager 1 bhi likha ho
            if has(a, title) and not has("voyager 1", title):
                return False
            if (has(a, tags) or has(a, desc)) and not has("voyager 1", full):
                return False
            continue
        if has(a, title) or has(a, tags) or has(a, desc):
            return False
    # title_avoid: sirf title mein dekhte hain
    for a in title_avoid:
        if has(a, title):
            return False
    return True


def score(title, tags, must, keyword):
    title, tags = title.lower(), tags.lower()
    s = sum(3 for m in must if has(m, title))
    words = [w for w in re.findall(r"\w+", keyword.lower()) if len(w) > 2]
    s += sum(1 for w in words if has(w, title))
    s += sum(0.5 for w in words if has(w, tags))
    return s


def nasa_credit(d, kind):
    who = (d.get("secondary_creator") or "").strip()
    if "NASA" not in who.upper():
        center = (d.get("center") or "").strip()
        who = f"NASA/{center}" if center and center != "HQ" else "NASA"
    label = "Video" if kind == "video" else "Image"
    return f"{label}: {who[:60]}"


def search_nasa(keyword, kind, must, avoid, title_must, text_must=(), title_avoid=()):
    media = {"photo": "image", "video": "video", "any": "image,video"}[kind]
    data = get_json(NASA_SEARCH, {"q": keyword, "media_type": media, "page_size": 100})
    if not data:
        return []
    out = []
    for item in data.get("collection", {}).get("items", []):
        if not item.get("data"):
            continue
        d = item["data"][0]
        title = d.get("title") or ""
        desc = d.get("description") or ""
        tags = " ".join(d.get("keywords") or [])
        rights = f"{d.get('secondary_creator', '')} {d.get('photographer', '')} {desc}".lower()
        if "©" in rights or "copyright" in rights:
            continue
        if not passes(title, desc, tags, must, avoid, title_must, text_must, title_avoid):
            continue
        k = "video" if d.get("media_type") == "video" else "photo"
        out.append({
            "source": "nasa", "source_id": d["nasa_id"], "kind": k, "title": title,
            "credit": nasa_credit(d, k), "score": score(title, tags, must, keyword),
        })
    return out


def search_pixabay(keyword, kind, avoid, key):
    out = []
    kinds = ["photo", "video"] if kind == "any" else [kind]
    for k in kinds:
        url = "https://pixabay.com/api/videos/" if k == "video" else "https://pixabay.com/api/"
        data = get_json(url, {"key": key, "q": keyword[:100], "per_page": 20, "safesearch": "true"})
        if not data:
            continue
        for h in data.get("hits", []):
            tags = h.get("tags", "")
            if any(has(a, tags.lower()) for a in avoid):
                continue
            c = {
                "source": "pixabay", "source_id": f"{k}-{h['id']}", "kind": k, "title": tags,
                "credit": f"{'Video' if k == 'video' else 'Image'}: Pixabay/{h.get('user', '')}",
                "score": score(tags, tags, [], keyword),
            }
            if k == "video":
                if h.get("duration", 0) < 3:
                    continue
                files = [v for v in h.get("videos", {}).values()
                         if v.get("url") and 1280 <= v.get("width", 0) <= 1920]
                if not files:
                    continue
                c["urls"] = [max(files, key=lambda v: v["width"])["url"]]
            else:
                c["urls"] = [u for u in (h.get("imageURL"), h.get("fullHDURL"),
                                         h.get("largeImageURL")) if u]
            out.append(c)
    return out


def license_ok(lic):
    """Sirf Public Domain, CC0, CC-BY. SA/NC/ND nahi."""
    lic = lic.lower().strip()
    if not lic:
        return False
    if "public domain" in lic or lic.startswith("cc0") or lic == "pd" or lic.startswith("pd-"):
        return True
    tokens = re.split(r"[\s\-]+", lic)
    return tokens[:2] == ["cc", "by"] and not ({"sa", "nc", "nd"} & set(tokens))


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def wiki_space_ok(page, title):
    """Category mein space wali cheez ho aur game/screenshot na ho."""
    cats = " ".join((c.get("title") or "") for c in (page.get("categories") or [])).lower()
    text = f"{cats} {title.lower()}"
    if any(has(b, text) for b in WIKI_BAD_CAT):
        return False
    return any(has(s, cats) for s in WIKI_SPACE_CAT)


def search_wikimedia(keyword, avoid):
    data = get_json(WIKI_API, {
        "action": "query", "format": "json", "generator": "search",
        "gsrnamespace": 6, "gsrsearch": f"{keyword} filetype:bitmap", "gsrlimit": 20,
        "prop": "imageinfo|categories", "cllimit": "max",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2560,
    })
    pages = ((data or {}).get("query") or {}).get("pages") or {}
    out = []
    for p in pages.values():
        ii = (p.get("imageinfo") or [None])[0]
        if not ii or ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if ii.get("width", 0) < 1600:
            continue
        meta = ii.get("extmetadata") or {}
        lic = (meta.get("LicenseShortName") or {}).get("value") or ""
        if not license_ok(lic):
            continue
        title = (p.get("title") or "").replace("File:", "")
        tl = title.lower()
        if any(s in tl for s in GLOBAL_TITLE_SUBSTR) or any(has(a, tl) for a in avoid):
            continue
        if not wiki_space_ok(p, title):
            continue
        artist = strip_html((meta.get("Artist") or {}).get("value"))[:50] or "Unknown"
        url = ii.get("thumburl") or ii.get("url")
        if not url:
            continue
        out.append({
            "source": "wikimedia", "source_id": f"wiki-{p.get('pageid')}", "kind": "photo",
            "title": title, "credit": f"Image: {artist} / Wikimedia Commons ({lic})",
            "score": score(title, "", [], keyword), "urls": [url],
        })
    return out


def interleave(*lists):
    out = []
    for i in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if i < len(x):
                out.append(x[i])
    return out


def stock_candidates(idx, keywords, avoid, key):
    """Stock: Pixabay + NASA generic + Wikimedia, ek-ek karke mix."""
    queries = [k for k in keywords[:1] if "voyager" not in k.lower()]
    n = len(STOCK_POOL)
    queries += [STOCK_POOL[(idx * 3 + j) % n] for j in range(3)]
    av = STOCK_AVOID + avoid
    av_title = av + STOCK_TITLE_AVOID
    pix, nasa, wiki = {}, {}, {}
    for q in queries:
        if key:
            for c in search_pixabay(q, "any", av_title, key):
                pix[c["source_id"]] = max(c, pix.get(c["source_id"], c), key=lambda z: z["score"])
        for c in search_nasa(q, "any", [], av, [], title_avoid=STOCK_TITLE_AVOID):
            nasa[c["source_id"]] = max(c, nasa.get(c["source_id"], c), key=lambda z: z["score"])
        for c in search_wikimedia(q, av_title):
            wiki[c["source_id"]] = max(c, wiki.get(c["source_id"], c), key=lambda z: z["score"])

    def top(d):
        return sorted(d.values(), key=lambda c: -c["score"])[:STOCK_TOP]

    return interleave(top(pix), top(nasa), top(wiki))


def main(video_id):
    script = json.loads((ROOT / "src/videos" / video_id / "script.json").read_text("utf-8"))
    key = os.environ.get("PIXABAY_KEY", "").strip()
    if not key:
        print("  ! PIXABAY_KEY nahi mila, stock mein Pixabay nahi hoga")
    result = []
    for idx, beat in enumerate(script["beats"]):
        v = beat.get("visual") or {}
        show_type = str((beat.get("show") or {}).get("type") or "footage").lower()
        # Real sirf 'footage' beat ke liye. Baaki sab stock.
        stock_beat = bool(v.get("mood")) or show_type != "footage"
        kind = norm_kind(v.get("kind"))
        keywords = kw_list(v.get("keywords"))
        # must: sirf list ho to filter. Lambi text line filter nahi banti.
        must = as_list(v["must"]) if isinstance(v.get("must"), list) else []
        title_must = as_list(v.get("title_must"))
        # Beat ke apne keywords/title_must mein jo naam ho (jaise Hubble), use block mat karo
        own = " ".join(keywords + title_must).lower()
        base_avoid = [a for a in GLOBAL_AVOID if not has(a, own)]
        real_title_avoid = [a for a in REAL_TITLE_AVOID if not has(a, own)]
        avoid = as_list(v.get("avoid")) + base_avoid + ["voyager 2"]
        # Keyword mein Voyager hai to title/description/tags mein Voyager (apne aap)
        text_must = []
        if not title_must and any("voyager" in k.lower() for k in keywords):
            text_must = ["voyager"]
        blocked = set(as_list(v.get("block")))
        found = {}

        def add(items):
            for c in items:
                if c["source_id"] in blocked:
                    continue
                old = found.get(c["source_id"])
                if not old or c["score"] > old["score"]:
                    found[c["source_id"]] = c

        if stock_beat:
            ranked = [c for c in stock_candidates(idx, keywords, as_list(v.get("avoid")), key)
                      if c["source_id"] not in blocked][:MAX_PER_BEAT * 2]
            print(f"Beat {beat['id']}: {len(ranked)} stock ({show_type})")
        else:
            for kw in keywords:
                add(search_nasa(kw, kind, must, avoid, title_must, text_must, real_title_avoid))
            # kuch nahi mila: photo+video dono mein dhundho
            if not found and kind != "any":
                print(f"  beat {beat['id']}: {kind} nahi mila, photo+video try")
                for kw in keywords:
                    add(search_nasa(kw, "any", must, avoid, title_must, text_must, real_title_avoid))
            # phir bhi nahi: chhota keyword (baaki filters ab bhi lagte hain)
            if not found:
                print(f"  beat {beat['id']}: chhota keyword try")
                for kw in keywords:
                    short = " ".join(kw.split()[:2])
                    add(search_nasa(short, "any", [], avoid, title_must, text_must, real_title_avoid))
            ranked = sorted(found.values(), key=lambda c: -c["score"])[:MAX_PER_BEAT]
            # NASA se bahut kam mila: stock se bharo
            if len(ranked) < MIN_NASA_OK:
                print(f"  beat {beat['id']}: NASA kam ({len(ranked)}), stock se bharte hain")
                ranked += [c for c in stock_candidates(idx, keywords, as_list(v.get("avoid")), key)
                           if c["source_id"] not in blocked][:40]
            print(f"Beat {beat['id']}: {len(ranked)} candidates (real)")
        result.append({"beat_id": beat["id"], "mood": stock_beat, "candidates": ranked})

    out = ROOT / "pipeline/media/out" / video_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "candidates.json").write_text(json.dumps(result, indent=2), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
