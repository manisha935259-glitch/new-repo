"""Candidates download + check karta hai, media_index.json aur contact sheets banata hai."""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageOps, ImageChops

from scout import ROOT, get_json, session

Image.MAX_IMAGE_PIXELS = 300_000_000
MIN_W, LOW_W, MAX_SIDE = 1600, 800, 3840
MIN_VIDEO_W, LOW_VIDEO_W, MIN_VIDEO_SEC = 1280, 640, 3.0
# GitHub 100 MB se badi file push nahi hone deta, isliye video 60 MB tak
MAX_PHOTO_MB, MAX_VIDEO_MB = 60, 60
# Photo ka w/h: isse zyada lambi ya patli ho to reject (patti jaisi)
REAL_MAX_RATIO, STOCK_MAX_RATIO, MIN_RATIO = 3.5, 3.0, 0.4
DUP_BITS = 8  # 64 mein se itne bits tak ka farak = duplicate
# Pixel is value se neeche = bahut dark; itna hissa dark ho to frame kaala
DARK_PIXEL, DARK_SHARE = 32, 0.98
# Title mein ye shabd ho to logo / card maana jayega
LOGO_WORDS = re.compile(r"\b(logo|insignia|emblem|mission patch|title card|bumper)\b", re.I)


def nasa_urls(c):
    data = get_json(f"https://images-api.nasa.gov/asset/{quote(c['source_id'])}")
    if not data:
        return []
    hrefs = [i["href"].replace("http://", "https://").replace(" ", "%20")
             for i in data.get("collection", {}).get("items", [])]

    def pick(tag, exts):
        return [h for h in hrefs if f"~{tag}." in h and h.lower().endswith(exts)]

    if c["kind"] == "video":
        return sum((pick(t, (".mp4",)) for t in ("large", "medium", "orig", "small", "mobile")), [])
    exts = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
    return pick("orig", exts) + pick("large", exts)


def download(url, max_mb):
    try:
        with session.get(url, stream=True, timeout=90) as r:
            r.raise_for_status()
            buf = bytearray()
            for chunk in r.iter_content(1 << 20):
                buf.extend(chunk)
                if len(buf) > max_mb * 1024 * 1024:
                    print(f"    - bada file (>{max_mb} MB), skip")
                    return None
            return bytes(buf)
    except Exception as e:
        print(f"  ! download fail: {type(e).__name__}")
        return None


def dhash(img):
    g = img.convert("L").resize((9, 8))
    px = list(g.tobytes())
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
    return bits


def is_dup(h, hashes):
    return any(bin(h ^ o).count("1") <= DUP_BITS for o in hashes)


def norm_title(t):
    t = re.sub(r"\.(jpe?g|png|tiff?)$", "", (t or "").lower().strip())
    return re.sub(r"[^a-z0-9]+", "", t)


def open_photo(raw):
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        if img.mode.startswith(("I", "F")):  # 16-bit tif
            return None
        return img.convert("RGB")
    except Exception:
        return None


def probe(path):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
           "stream=width,height:format=duration", "-of", "json", str(path)]
    try:
        d = json.loads(subprocess.check_output(cmd))
        s = d["streams"][0]
        return s["width"], s["height"], float(d["format"]["duration"])
    except Exception:
        return None


def video_thumb(path, ts=1.0):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ts), "-i", str(path),
           "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
    try:
        return Image.open(io.BytesIO(subprocess.check_output(cmd))).convert("RGB")
    except Exception:
        return None


def small_gray(img):
    return img.convert("L").resize((160, 90))


def is_dark(g):
    px = g.tobytes()
    return sum(1 for p in px if p < DARK_PIXEL) / len(px) >= DARK_SHARE


def is_flat_card(g):
    """Ek hi rang ke (non-dark) background wala frame: logo ya text card."""
    hist = g.histogram()
    peak = max(range(256), key=hist.__getitem__)
    share = sum(hist[max(peak - 6, 0):peak + 7]) / sum(hist)
    return peak >= DARK_PIXEL and share > 0.75


def bad_video(path, dur, first):
    """Kaali, safed, logo/card ya ruki hui video pehchanta hai."""
    frames = []
    for frac in (0.1, 0.3, 0.5, 0.7, 0.9):
        f = video_thumb(path, round(dur * frac, 1))
        if f is not None:
            frames.append(small_gray(f))
    if not frames:
        frames = [small_gray(first)]
    half = len(frames) // 2 + 1
    # contact sheet wala frame ya zyadatar frames kaale = reject
    if is_dark(small_gray(first)) or sum(map(is_dark, frames)) >= half:
        return "kaali screen"
    px = small_gray(first).tobytes()
    if sum(1 for p in px if p > 235) / len(px) > 0.8:
        return "safed khali screen"
    if sum(map(is_flat_card, frames)) >= half:
        return "logo ya text card video"
    if len(frames) > 1:
        diffs = []
        for f in frames[1:]:
            d = ImageChops.difference(frames[0], f).tobytes()
            diffs.append(sum(d) / len(d))
        if max(diffs) < 1.5:
            return "ruki hui video (text card jaisi)"
    return None


def try_candidate(c, dest_stem, seen, min_w, min_vw, max_ratio):
    if LOGO_WORDS.search(c.get("title") or ""):
        print(f"    - {c['source_id']}: title mein logo/card, reject")
        return None
    urls = c.get("urls") or nasa_urls(c)
    if not urls:
        print(f"    - {c['source_id']}: koi {c['kind']} link nahi mila")
    for url in urls:
        is_video = c["kind"] == "video"
        raw = download(url, MAX_VIDEO_MB if is_video else MAX_PHOTO_MB)
        if not raw:
            continue
        md5 = hashlib.md5(raw).hexdigest()
        if md5 in seen["md5"]:
            return None

        if is_video:
            path = dest_stem.with_suffix(".mp4")
            path.write_bytes(raw)
            info = probe(path)
            thumb = video_thumb(path)
            if not info or thumb is None:
                print(f"    - {c['source_id']}: video padh nahi paye")
                path.unlink()
                continue
            if info[0] < min_vw or info[2] < MIN_VIDEO_SEC:
                print(f"    - {c['source_id']}: video {info[0]}px, {info[2]:.1f}s, reject")
                path.unlink()
                continue
            why = bad_video(path, info[2], thumb)
            if why:
                print(f"    - {c['source_id']}: {why}, reject")
                path.unlink()
                return None
            w, h, dur = info
            seen["md5"].add(md5)
            extra = {"duration": round(dur, 2)}
            if w < MIN_VIDEO_W:
                extra["low_res"] = True
            return path, w, h, thumb, extra

        img = open_photo(raw)
        if img is None or img.width < min_w:
            print(f"    - {c['source_id']}: photo chhoti ya padhi nahi gayi")
            continue
        ratio = img.width / max(img.height, 1)
        if ratio > max_ratio or ratio < MIN_RATIO:
            print(f"    - {c['source_id']}: photo ka shape ajeeb ({img.width}x{img.height}), reject")
            return None
        ph = dhash(img)
        if is_dup(ph, seen["phash"]):
            print(f"    - {c['source_id']}: pehle jaisi photo, skip")
            return None
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        path = dest_stem.with_suffix(".jpg")
        img.save(path, "JPEG", quality=90)
        seen["md5"].add(md5)
        seen["phash"].append(ph)
        extra = {"low_res": True} if img.width < MIN_W else {}
        return path, img.width, img.height, img, extra
    return None


def contact_sheets(cells, out):
    cols, rows, cw, ch = 3, 5, 360, 250
    for page in range(0, len(cells), cols * rows):
        sheet = Image.new("RGB", (cols * cw, rows * ch), (16, 18, 24))
        draw = ImageDraw.Draw(sheet)
        for i, (thumb, label, title) in enumerate(cells[page:page + cols * rows]):
            x, y = (i % cols) * cw, (i // cols) * ch
            t = thumb.copy()
            t.thumbnail((cw - 10, ch - 50))
            sheet.paste(t, (x + (cw - t.width) // 2, y + 5))
            draw.text((x + 8, y + ch - 40), label, fill=(232, 183, 106))
            safe = title.encode("ascii", "ignore").decode()[:55]
            draw.text((x + 8, y + ch - 22), safe, fill=(220, 220, 220))
        sheet.save(out / f"sheet_{page // (cols * rows) + 1}.jpg", quality=88)


def main(video_id):
    per_beat = int(os.environ.get("PER_BEAT") or 3)
    out = ROOT / "pipeline/media/out" / video_id
    beats = json.loads((out / "candidates.json").read_text("utf-8"))
    media = ROOT / "public/videos" / video_id / "media"
    shutil.rmtree(media, ignore_errors=True)
    media.mkdir(parents=True)

    index, cells, missing = [], [], []
    seen = {"md5": set(), "phash": [], "id": set(), "title": set()}

    for beat in beats:
        num = str(beat["beat_id"]).lstrip("b")
        got = 0
        max_ratio = STOCK_MAX_RATIO if beat.get("mood") else REAL_MAX_RATIO

        def run(cands, limit, min_w, min_vw=MIN_VIDEO_W):
            nonlocal got
            for c in cands:
                if got >= limit:
                    return
                if c["source_id"] in seen["id"]:
                    continue
                # NASA/Wikimedia ka same title dobara nahi (Pixabay ke title sirf tags hote hain)
                tkey = norm_title(c["title"]) if c["source"] in ("nasa", "wikimedia") else ""
                if tkey and tkey in seen["title"]:
                    continue
                res = try_candidate(c, media / f"b{num}_{got + 1}", seen, min_w, min_vw, max_ratio)
                if not res:
                    continue
                path, w, h, thumb, extra = res
                seen["id"].add(c["source_id"])
                if tkey:
                    seen["title"].add(tkey)
                got += 1
                index.append({
                    "beat_id": beat["beat_id"],
                    "file": path.relative_to(ROOT / "public").as_posix(),
                    "kind": c["kind"], "title": c["title"], "credit": c["credit"],
                    "width": w, "height": h, "source": c["source"],
                    "source_id": c["source_id"], **extra,
                })
                flag = " LOW-RES" if extra.get("low_res") else ""
                cells.append((thumb, f"{path.name}  {w}x{h}{flag}", c["title"]))

        cands = beat["candidates"]
        if beat.get("mood"):
            # stock beat: sab candidates stock hain (Pixabay, NASA generic, Wikimedia)
            run(cands, per_beat, MIN_W)
        else:
            # real beat: pehle NASA, kam pade to stock se bharo
            real = [c for c in cands if c["source"] == "nasa"]
            stock = [c for c in cands if c["source"] != "nasa"]
            run(real, per_beat - 1 if stock and per_beat > 1 else per_beat, MIN_W)
            run(stock, per_beat, MIN_W)
            run(real, per_beat, MIN_W)
        if got == 0:
            # aakhri koshish: chhoti photo (800) ya chhota video (640), LOW-RES tag ke saath
            run(cands, 1, LOW_W, LOW_VIDEO_W)
        if got == 0:
            missing.append(str(beat["beat_id"]))
        print(f"Beat {beat['beat_id']}: {got} files")

    (ROOT / "src/videos" / video_id / "media_index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False), "utf-8")
    contact_sheets(cells, out)

    summary = f"Files: {len(index)} | Khali beats: {', '.join(missing) or 'koi nahi'}"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary + "\n")
    if not index:
        sys.exit("Koi media nahi mila")


if __name__ == "__main__":
    main(sys.argv[1])
