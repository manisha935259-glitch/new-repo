"""Review sheet banata hai: beat ke candidates ki thumbnails ek sheet par.

Maqsad: insaan (ya agent) apni aankhon se dekh ke chune ki kaunsi file sahi hai.
Gemini ki zaroorat nahi. Chuni hui files `src/videos/<id>/media_picks.json`
mein daal do - preflight unhe pehle uthata hai.

Chalane ka tarika:
  python pipeline/media/shortlist.py hubble-telescope 1,2,12
"""
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import gate
import scout

ROOT = scout.ROOT
PER_SHEET = 9
MAX_PER_BEAT = 18


def thumb_urls(c):
    """Chhoti image ka link (thumbnail)."""
    if c.get("urls"):
        return list(c["urls"])[:2]
    if c.get("source") == "nasa":
        data = scout.get_json(f"https://images-api.nasa.gov/asset/{c['source_id']}")
        hrefs = [i["href"].replace("http://", "https://").replace(" ", "%20")
                 for i in (data or {}).get("collection", {}).get("items", [])]
        for tag in ("thumb", "small", "medium"):
            hit = [h for h in hrefs if f"~{tag}." in h and h.lower().endswith((".jpg", ".png", ".jpeg"))]
            if hit:
                return hit[:1]
    return []


def full_urls(c):
    """Asli file ke links (jo preflight download karega)."""
    import preflight
    if c.get("urls"):
        return list(c["urls"])
    if c.get("source") == "nasa":
        return preflight.nasa_urls(c)
    return []


def probe_size(c):
    """Asli file ka pixel size (quality gate se pehle pata hona chahiye)."""
    for url in full_urls(c)[:2]:
        for budget in (400_000, 16 * 1024 * 1024):
            try:
                with scout.session.get(url, timeout=90, stream=True) as r:
                    r.raise_for_status()
                    buf = b""
                    for chunk in r.iter_content(65536):
                        buf += chunk
                        if len(buf) >= budget:
                            break
                im = Image.open(io.BytesIO(buf))
                return im.size, url
            except Exception:
                continue
    return None, ""


def grab(url):
    try:
        raw = scout.session.get(url, timeout=60).content
        if not raw or len(raw) > 8 * 1024 * 1024:
            return None
        import io
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return None


def beat_candidates(beat, limit, override=None):
    """scout ke wahi rules, sirf review ke liye.

    override = naye search shabd (pipe se alag), taaki galat subject wale
    shots ke liye behtar candidates dekh sakein.
    """
    v = beat.get("visual") or {}
    cls = gate.beat_class(beat)
    keywords = scout.kw_list(v.get("keywords"))
    title_must = scout.as_list(v.get("title_must"))
    avoid = scout.as_list(v.get("avoid")) + ["voyager 2"]
    scene = str((beat.get("show") or {}).get("scene") or "")
    text = str(beat.get("text") or "")
    queries = [q.strip() for q in (override or "").split("|") if q.strip()] \
        or scout.alt_queries(keywords, title_must, text + " " + scene)
    found = {}
    for q in queries:
        for c in scout.search_nasa(q, "any", [], avoid, title_must):
            if gate.title_bad(c.get("title")):
                continue
            ok, _ = gate.subject_ok(c, keywords)
            if not ok:
                continue
            old = found.get(c["source_id"])
            if not old or c["score"] > old["score"]:
                found[c["source_id"]] = c
    if cls == gate.PROOF:
        for q in queries[:2]:
            for c in scout.search_wikimedia_official(q, avoid):
                if not gate.title_bad(c.get("title")):
                    found.setdefault(c["source_id"], c)
    out = sorted(found.values(), key=lambda c: -c["score"])[:limit]
    return cls, out


def sheet(img_rows, path, beat_num):
    cols, rows, cw, ch = 3, 3, 640, 460
    canvas = Image.new("RGB", (cols * cw, rows * ch), (10, 12, 18))
    d = ImageDraw.Draw(canvas)
    for i, (im, label, title) in enumerate(img_rows):
        x, y = (i % cols) * cw, (i // cols) * ch
        if im is not None:
            t = im.copy()
            t.thumbnail((cw - 10, ch - 60))
            canvas.paste(t, (x + 5, y + 5))
        d.text((x + 8, y + ch - 52), label, fill=(232, 183, 106))
        d.text((x + 8, y + ch - 36), title.encode("ascii", "ignore").decode()[:80], fill=(210, 210, 210))
    canvas.save(path, quality=88)


def main(video_id, beats_arg, queries_json=""):
    script = json.loads((ROOT / "src/videos" / video_id / "script.json").read_text("utf-8"))
    beats = {re.sub(r"\D", "", str(b["id"])): b for b in script["beats"]}
    out_dir = ROOT / "reports/shortlist"
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = [b.strip() for b in beats_arg.split(",") if b.strip()]
    overrides = json.loads(queries_json) if queries_json.strip() else {}
    for num in wanted:
        beat = beats.get(num)
        if not beat:
            print(f"beat {num} script mein nahi")
            continue
        cls, cands = beat_candidates(beat, MAX_PER_BEAT, overrides.get(num))
        print(f"Beat {num} ({cls}): {len(cands)} candidates")
        rows, meta = [], []
        for i, c in enumerate(cands, 1):
            urls = thumb_urls(c)
            im = grab(urls[0]) if urls else None
            size, full = probe_size(c)
            label = f"b{num}-{i:02d}  {c['source']}  {c['kind']}" + (
                f"  {size[0]}x{size[1]}" if size else "  size?")
            print("   ", label, "|", (c.get("title") or "")[:60])
            rows.append((im, label, c.get("title") or ""))
            meta.append({"label": f"b{num}-{i:02d}", "source": c["source"],
                         "source_id": c["source_id"], "kind": c["kind"],
                         "title": c.get("title") or "", "credit": c.get("credit") or "",
                         "page_url": gate.page_url(c), "license": gate.license_for(c),
                         "urls": c.get("urls") or [], "class": cls,
                         "width": size[0] if size else 0, "height": size[1] if size else 0,
                         "full_url": full})
        for page in range(0, len(rows), PER_SHEET):
            n = page // PER_SHEET + 1
            jpg = out_dir / f"{video_id}-b{num}-{n}.jpg"
            sheet(rows[page:page + PER_SHEET], jpg, num)
            print("  sheet:", jpg.relative_to(ROOT))
        (out_dir / f"{video_id}-b{num}.json").write_text(
            json.dumps(meta, indent=1, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "",
         sys.argv[3] if len(sys.argv) > 3 else "")
