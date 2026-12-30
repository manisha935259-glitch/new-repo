"""Har candidate ko quality gate se guzaarta hai, phir media_index.json banata hai.

Gate (gate.py) se: logo/title card/poster/chart/illustration/art concept/
animation/AI image, duplicate, photo < 1600 px, video < 1280 px, burned-in
text (video ke 5 frames par OCR, photo par 1 frame), aur Gemini vision se
beat ke text se relevance.

Jo file pehle se public/videos/<id>/media mein hai, wo bhi dobara check hoti
hai - pass ho to rehti hai, fail ho to badli jaati hai. Fail hui file
src/videos/<id>/media_rejects.json mein likh di jaati hai, taaki aage kabhi
na aaye.

Har file ke saath source URL, credit, license aur gate ka result rehta hai.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageOps, ImageChops

import gate
from scout import ROOT, get_json, session

Image.MAX_IMAGE_PIXELS = 300_000_000
MIN_W = gate.MIN_PHOTO_W
MIN_VIDEO_W = gate.MIN_VIDEO_W
MAX_SIDE = 3840
MIN_VIDEO_SEC = gate.MIN_VIDEO_SEC
MAX_PHOTO_MB, MAX_VIDEO_MB = 60, 60
REAL_MAX_RATIO, STOCK_MAX_RATIO, MIN_RATIO = 3.5, 3.0, 0.4
DUP_BITS = 4  # 64 mein se itne bits tak = duplicate (space photos mein shor kam)
DARK_PIXEL, DARK_SHARE = 32, 0.98
VISION_MAX = int(os.environ.get("VISION_MAX") or 6)    # ek run mein itni vision calls (thoda hi)
VISION_WAIT = float(os.environ.get("VISION_WAIT") or 7)  # free tier ~10 call/min
VISION_RETRY_DAYS = float(os.environ.get("VISION_RETRY_DAYS") or 3)  # UNCHECKED dobara kab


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
        if img.mode.startswith(("I", "F")):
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
    hist = g.histogram()
    peak = max(range(256), key=hist.__getitem__)
    share = sum(hist[max(peak - 6, 0):peak + 7]) / sum(hist)
    return peak >= DARK_PIXEL and share > 0.75


def video_frames(path, dur):
    """5 frames (OCR ke liye) - gate.OCR_FRAMES wale hisson se."""
    out = []
    for frac in gate.OCR_FRAMES:
        f = video_thumb(path, round(dur * frac, 1))
        if f is not None:
            out.append(f)
    return out


def bad_video(frames, first):
    if not frames:
        return "frames nahi mile"
    if is_dark(small_gray(first)) or sum(map(is_dark, [small_gray(f) for f in frames])) >= len(frames) // 2 + 1:
        return "kaali screen"
    px = small_gray(first).tobytes()
    if sum(1 for p in px if p > 235) / len(px) > 0.8:
        return "safed khali screen"
    if sum(map(is_flat_card, [small_gray(f) for f in frames])) >= len(frames) // 2 + 1:
        return "logo ya text card video"
    if len(frames) > 1:
        base = small_gray(frames[0])
        diffs = []
        for f in frames[1:]:
            d = ImageChops.difference(base, small_gray(f)).tobytes()
            diffs.append(sum(d) / len(d))
        if max(diffs) < 1.5:
            return "ruki hui video (text card jaisi)"
    return None


def ocr_gate(frames):
    small = []
    for f in frames:
        s = f
        if s.width > 1600:
            s = s.resize((1600, max(1, int(s.height * 1600 / s.width))))
        small.append(s)
    return gate.burned_text(small)


class Gate:
    """Ek run ke counters + committed verdict cache."""

    def __init__(self, cache_path=None):
        self.cache_path = Path(cache_path) if cache_path else None
        self.persist = {}
        if self.cache_path and self.cache_path.exists():
            try:
                self.persist = json.loads(self.cache_path.read_text("utf-8"))
            except ValueError:
                self.persist = {}
        self.stats = {"calls": 0, "pass": 0, "fail": 0, "unchecked": 0, "cached": 0,
                      "budget": VISION_MAX, "last_error": "", "off_reason": ""}
        self.fails = 0
        self.key = os.environ.get("GEMINI_KEY", "").strip()
        self.model = (os.environ.get("GEMINI_VISION_MODEL")
                      or os.environ.get("GEMINI_MODEL") or "gemini-3.8-flash")
        self.calls = 0
        self.off = not bool(self.key)
        self.cache = {}
        if self.off:
            print("  ! GEMINI_KEY nahi mila: relevance UNCHECKED rahegi (PASS nahi)")

    def status(self):
        if self.off:
            return "UNCHECKED", "GEMINI_KEY nahi mila"
        if self.calls >= VISION_MAX:
            return "UNCHECKED", f"vision budget khatam ({VISION_MAX})"
        return None, None

    def vision(self, img, beat_text, cls, file_md5=""):
        st, why = self.status()
        if st:
            return st, why
        # committed cache: ek hi file par dobara vision call nahi.
        # UNCHECKED bhi cache hoti hai (3 din ke liye), warna har cron run
        # wahi shuru ki files dobara poochta rehta aur aage kabhi na pahunchta.
        if file_md5 and file_md5 in self.persist:
            c = self.persist[file_md5]
            st_c = c.get("status", "UNCHECKED")
            age = time.time() - float(c.get("ts") or 0)
            if st_c in ("PASS", "FAIL") or age < VISION_RETRY_DAYS * 86400:
                self.stats["cached"] = self.stats.get("cached", 0) + 1
                return st_c, (c.get("note") or "cache")[:120] + " [cache]"
        if self.calls:
            time.sleep(VISION_WAIT)
        st, why = gate.vision_check(img, beat_text, cls, self.key, self.model)
        self.calls += 1
        self.stats["calls"] += 1
        self.stats["last_error"] = why[:120]
        if st == "UNCHECKED":
            self.fails += 1
            if self.fails >= 6 and not self.off:
                self.off = True
                self.stats["off_reason"] = "vision service lagataar fail: " + why[:80]
                print("  ! vision service kaam nahi kar rahi, aage sirf deterministic rules")
        else:
            self.fails = 0
        key = {"PASS": "pass", "FAIL": "fail"}.get(st, "unchecked")
        self.stats[key] += 1
        if file_md5:
            self.persist[file_md5] = {"status": st, "note": why[:160], "ts": int(time.time())}
        return st, why

    def save(self):
        if self.cache_path:
            self.cache_path.write_text(json.dumps(self.persist, indent=1), "utf-8")


def judge_photo(img, c, cls, beat_text, g, file_md5=""):
    """(ok, reasons, gate_status, extra)"""
    txt_st, txt_why = ocr_gate([img])
    if txt_st == "FAIL":
        return False, [txt_why], "FAIL", {}
    v_st, v_why = g.vision(img, beat_text, cls, file_md5)
    if v_st == "FAIL":
        return False, [v_why], "FAIL", {}
    status = "PASS" if (txt_st == "PASS" and v_st == "PASS") else "UNCHECKED"
    why_all = "; ".join(x for x in (txt_why if txt_st != "PASS" else "", v_why if v_st != "PASS" else "") if x)
    return True, [why_all] if why_all else [], status, {"ocr": txt_st, "vision": v_st,
                                                        "vision_note": v_why[:120]}


def judge_video(path, dur, cls, beat_text, g, file_md5=""):
    frames = video_frames(path, dur)
    why = bad_video(frames, frames[0] if frames else None)
    if why:
        return False, [why], "FAIL", {}
    txt_st, txt_why = ocr_gate(frames)  # 5 frames
    if txt_st == "FAIL":
        return False, [txt_why], "FAIL", {}
    mid = frames[len(frames) // 2] if frames else None
    if mid is None:
        return False, ["video frames nahi mile"], "FAIL", {}
    v_st, v_why = g.vision(mid, beat_text, cls, file_md5)
    if v_st == "FAIL":
        return False, [v_why], "FAIL", {}
    status = "PASS" if (txt_st == "PASS" and v_st == "PASS") else "UNCHECKED"
    why_all = "; ".join(x for x in (txt_why if txt_st != "PASS" else "", v_why if v_st != "PASS" else "") if x)
    return True, [why_all] if why_all else [], status, {"ocr": txt_st, "vision": v_st,
                                                        "vision_note": v_why[:120]}


def meta_reject(c, cls, must=(), keywords=()):
    """Title/official-source se pakde jaane wale reject."""
    bad = gate.title_bad(c.get("title"))
    if bad:
        return f"title mein '{bad}'"
    if c.get("source") == "pixabay" and gate.pixabay_ai(c.get("title")):
        return "AI generated tag"
    if not gate.official_ok(c, cls):
        return "proof beat par non-official source"
    if cls == gate.PROOF and c.get("source") == "nasa":
        terms = [str(x) for x in (must or [])]
        if terms and not any(m.lower() in str(c.get("title") or "").lower() for m in terms):
            return "title mein subject nahi"
    ok, why = gate.subject_ok(c, keywords)
    if not ok:
        return why
    return None


def check_candidate(c, cls, beat_text, g, seen, seen_titles, stage, num, must=(), keywords=()):
    """Ek candidate ko poora gate se guzaar ke (ok, info) deta hai."""
    why = meta_reject(c, cls, must, keywords)
    if why:
        return False, {"reason": why}
    urls = c.get("urls") or nasa_urls(c)
    if not urls:
        return False, {"reason": "koi download link nahi mila"}
    is_video = c["kind"] == "video"
    for url in urls:
        raw = download(url, MAX_VIDEO_MB if is_video else MAX_PHOTO_MB)
        if not raw:
            continue
        md5 = hashlib.md5(raw).hexdigest()
        if md5 in seen["md5"]:
            return False, {"reason": "duplicate (same file pehle aa chuki)"}
        if is_video:
            tmp = stage / f"_tmp_{num}.mp4"
            tmp.write_bytes(raw)
            info = probe(tmp)
            if not info:
                tmp.unlink(missing_ok=True)
                return False, {"reason": "video padh nahi paye"}
            if info[0] < MIN_VIDEO_W:
                tmp.unlink(missing_ok=True)
                return False, {"reason": f"video {info[0]}px < {MIN_VIDEO_W}px"}
            if info[2] < MIN_VIDEO_SEC:
                tmp.unlink(missing_ok=True)
                return False, {"reason": f"video {info[2]:.1f}s chhoti"}
            ok, reasons, status, extra = judge_video(tmp, info[2], cls, beat_text, g, md5)
            if not ok:
                tmp.unlink(missing_ok=True)
                return False, {"reason": "; ".join(reasons)}
            dest = stage / f"b{num}_candidate.mp4"
            tmp.replace(dest)
            seen["md5"].add(md5)
            thumb = video_thumb(dest)
            return True, {"path": dest, "width": info[0], "height": info[1],
                          "duration": round(info[2], 2), "status": status,
                          "gates": extra, "md5": md5, "thumb": thumb}
        img = open_photo(raw)
        if img is None:
            return False, {"reason": "photo padhi nahi gayi"}
        if img.width < MIN_W:
            return False, {"reason": f"photo {img.width}px < {MIN_W}px"}
        ratio = img.width / max(img.height, 1)
        max_ratio = STOCK_MAX_RATIO if cls == gate.MOOD else REAL_MAX_RATIO
        if ratio > max_ratio or ratio < MIN_RATIO:
            return False, {"reason": f"photo ka shape ajeeb ({img.width}x{img.height})"}
        ph = dhash(img)
        if is_dup(ph, seen["phash"]):
            return False, {"reason": "duplicate (milta julta frame pehle aa chuka)"}
        tkey = norm_title(c.get("title")) if c.get("source") in ("nasa", "wikimedia") else ""
        ok, reasons, status, extra = judge_photo(img, c, cls, beat_text, g, md5)
        if not ok:
            return False, {"reason": "; ".join(reasons)}
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        dest = stage / f"b{num}_candidate.jpg"
        img.save(dest, "JPEG", quality=90)
        seen["md5"].add(md5)
        seen["phash"].append(ph)
        if tkey:
            seen_titles.add(tkey)
        return True, {"path": dest, "width": img.width, "height": img.height,
                      "status": status, "gates": extra, "md5": md5, "thumb": img}
    return False, {"reason": "download fail"}


def recheck_existing(entry, cls, beat_text, g, keywords=()):
    """Pehle se maujood file ko dobara gate se guzaaro."""
    path = ROOT / "public" / entry["file"]
    if not path.exists():
        return False, {"reason": "file gayab hai"}
    why = gate.title_bad(entry.get("title"))
    if why:
        return False, {"reason": f"title mein '{why}'"}
    ok_sub, why_sub = gate.subject_ok(entry, keywords)
    if not ok_sub:
        return False, {"reason": why_sub}
    if not gate.official_ok({"source": entry.get("source"), "credit": entry.get("credit")}, cls):
        return False, {"reason": "proof beat par non-official source"}
    if entry.get("kind") == "video":
        info = probe(path)
        if not info:
            return False, {"reason": "video padh nahi paye"}
        if info[0] < MIN_VIDEO_W:
            return False, {"reason": f"video {info[0]}px < {MIN_VIDEO_W}px"}
        ok, reasons, status, extra = judge_video(path, info[2], cls, beat_text, g, entry.get("md5", ""))
        if not ok:
            return False, {"reason": "; ".join(reasons)}
        return True, {"status": status, "gates": extra, "width": info[0], "height": info[1]}
    try:
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    except Exception:
        return False, {"reason": "photo padhi nahi gayi"}
    if img.width < MIN_W:
        return False, {"reason": f"photo {img.width}px < {MIN_W}px"}
    ok, reasons, status, extra = judge_photo(img, entry, cls, beat_text, g, entry.get("md5", ""))
    if not ok:
        return False, {"reason": "; ".join(reasons)}
    return True, {"status": status, "gates": extra, "width": img.width, "height": img.height}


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
    script = json.loads((ROOT / "src/videos" / video_id / "script.json").read_text("utf-8"))
    texts = {str(b["id"]): str(b.get("text") or "") for b in script["beats"]}
    keywords = {re.sub(r"\D", "", str(b["id"])): (b.get("visual") or {}).get("keywords") or []
                for b in script["beats"]}
    media = ROOT / "public/videos" / video_id / "media"
    index_path = ROOT / "src/videos" / video_id / "media_index.json"
    rejects_path = ROOT / "src/videos" / video_id / "media_rejects.json"

    # beat ke kitne shots hain - usse zyada file us beat ke liye bekaar hai
    slots = {}
    spec_path = ROOT / "src/videos" / video_id / "spec.json"
    if spec_path.exists():
        try:
            for sh in json.loads(spec_path.read_text("utf-8")).get("shots") or []:
                m = re.match(r"videos/[^/]+/media/b(\d+)_", str(sh.get("file") or ""))
                if m:
                    slots[m.group(1)] = slots.get(m.group(1), 0) + 1
        except ValueError:
            slots = {}
    if slots:
        print(f"  shots ke hisaab se slot: {', '.join(f'b{k}={v}' for k, v in sorted(slots.items()))}")

    picks_path = ROOT / "src/videos" / video_id / "media_picks.json"
    picks = json.loads(picks_path.read_text("utf-8")) if picks_path.exists() else {}
    if picks:
        print(f"  media_picks.json mila: beats {', '.join(sorted(picks))}")

    old_index = json.loads(index_path.read_text("utf-8")) if index_path.exists() else []
    old_by_file = {e["file"]: e for e in old_index}
    rejects = json.loads(rejects_path.read_text("utf-8")) if rejects_path.exists() else []

    stage = out / "stage"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)

    g = Gate(ROOT / "src/videos" / video_id / "vision_cache.json")
    seen = {"md5": set(), "phash": []}
    seen_titles = set()  # ab cross-beat title dedupe nahi (sirf exact file dedupe)
    index, cells, missing, changed, kept = [], [], [], [], []
    pick_log = {}
    rejected_ids = {r.get("source_id") for r in rejects}

    def add_reject(c, reason, beat_id):
        entry = {"beat_id": beat_id, "source": c.get("source"), "source_id": c.get("source_id"),
                 "title": (c.get("title") or "")[:160], "reason": reason}
        rejects.append(entry)
        rejected_ids.add(c.get("source_id"))
        print(f"    - {c.get('source_id')}: {reason} -> reject")

    for beat in beats:
        num = str(beat["beat_id"]).lstrip("b")
        cls = beat.get("class") or gate.MOOD
        text = texts.get(str(beat["beat_id"]), "")
        got = 0
        want = min(per_beat, slots.get(num) or per_beat)  # shot se zyada nahi

        # 1) pehle se maujood files dobara check karo
        existing = [e for e in old_index if str(e["beat_id"]).lstrip("b") == num]
        existing.sort(key=lambda e: (bool(e.get("low_res")), e.get("kind") != "video"))
        for e in existing:
            if got >= want:
                break
            if e.get("source_id") in rejected_ids:
                continue
            ok, info = recheck_existing(e, cls, text, g, keywords.get(num, []))
            if not ok:
                add_reject(e, info["reason"], beat["beat_id"])
                changed.append(e["file"])
                continue
            src = ROOT / "public" / e["file"]
            dest = stage / f"b{num}_{got + 1}{src.suffix}"
            shutil.copyfile(src, dest)
            # same file dobara na aaye
            try:
                raw = dest.read_bytes()
                seen["md5"].add(hashlib.md5(raw).hexdigest())
                if e.get("kind") != "video":
                    img_dup = open_photo(raw)
                    if img_dup is not None:
                        seen["phash"].append(dhash(img_dup))
                        tkey_dup = norm_title(e.get("title")) if e.get("source") in ("nasa", "wikimedia") else ""
                        if tkey_dup:
                            seen_titles.add(tkey_dup)
            except OSError:
                pass
            got += 1
            kept.append(e["file"])
            idx_md5 = hashlib.md5(dest.read_bytes()).hexdigest()
            e = {**e, "url": gate.page_url(e), "license": gate.license_for(e)}
            index.append({**e, "file": f"videos/{video_id}/media/{dest.name}", "md5": idx_md5,
                          "width": info["width"], "height": info["height"],
                          "gate": info["status"], "gates": info["gates"]})
            thumb = video_thumb(dest) if e.get("kind") == "video" else open_photo(dest.read_bytes())
            if thumb is not None:
                cells.append((thumb, f"{dest.name}  {info['width']}x{info['height']}",
                              e.get("title") or ""))

        # 2) naye candidates - pehle insaan ke chune hue (media_picks.json)
        chosen = picks.get(num) or []
        chosen_ids = {c.get("source_id") for c in chosen}
        cands = list(chosen) + [c for c in beat["candidates"] if c.get("source_id") not in chosen_ids]
        for c in cands:
            if got >= want:
                break
            if c.get("source_id") in rejected_ids:
                continue
            ok, info = check_candidate(c, cls, text, g, seen, seen_titles, stage, num,
                                       beat.get("title_must") or [], keywords.get(num, []))
            if c.get("source_id") in chosen_ids:
                pick_log.setdefault(num, {"used": [], "failed": []})
                pick_log[num]["used" if ok else "failed"].append(
                    c.get("source_id") or "")
            if not ok:
                add_reject(c, info["reason"], beat["beat_id"])
                continue
            dest = stage / f"b{num}_{got + 1}{info['path'].suffix}"
            info["path"].replace(dest)
            got += 1
            index.append({
                "beat_id": beat["beat_id"],
                "file": f"videos/{video_id}/media/{dest.name}",
                "kind": c["kind"], "title": c["title"], "credit": c["credit"],
                "width": info["width"], "height": info["height"],
                "source": c["source"], "source_id": c["source_id"],
                "url": gate.page_url(c), "license": gate.license_for(c),
                "gate": info["status"], "gates": info["gates"], "md5": info["md5"],
                **({"duration": info["duration"]} if "duration" in info else {}),
            })
            if info.get("thumb") is not None:
                cells.append((info["thumb"], f"{dest.name}  {info['width']}x{info['height']}",
                              c.get("title") or ""))
            kind = "NEW" if c.get("source_id") else ""
            print(f"    + {dest.name} {kind} [{info['status']}] {str(c.get('title'))[:60]}")

        if got == 0:
            missing.append(str(beat["beat_id"]))
        print(f"Beat {beat['beat_id']} ({cls}): {got} files [{g.calls} vision calls]")

    # 3) media folder swap (adhoora state kabhi nahi)
    media.mkdir(parents=True, exist_ok=True)
    for p in media.glob("*"):
        if p.is_file():
            p.unlink()
    for p in stage.glob("b*"):
        if "_candidate" not in p.name:
            shutil.move(str(p), str(media / p.name))
    shutil.rmtree(stage, ignore_errors=True)

    g.save()
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), "utf-8")
    rejects_path.write_text(json.dumps(rejects, indent=2, ensure_ascii=False), "utf-8")
    contact_sheets(cells, out)

    passed = sum(1 for e in index if e.get("gate") == "PASS")
    unchecked = sum(1 for e in index if e.get("gate") == "UNCHECKED")
    sha = hashlib.md5((ROOT / "src/videos" / video_id / "script.json").read_bytes()).hexdigest()
    (ROOT / "src/videos" / video_id / "media_gate.json").write_text(json.dumps({
        "script_md5": sha, "files": len(index), "pass": passed, "unchecked": unchecked,
        "rejects": len(rejects), "missing_beats": missing,
        "vision": g.stats, "vision_cache": len(g.persist),
        "ocr": "available" if gate.ocr_words(Image.new("RGB", (80, 40), (0, 0, 0))) is not None else "missing",
        "vision_model": g.model, "picks": pick_log,
    }, indent=2), "utf-8")

    left = sum(1 for e in index if (e.get("gates") or {}).get("vision") == "UNCHECKED")
    lines = [
        f"Files: {len(index)} (PASS {passed}, UNCHECKED {unchecked}) | vision calls: {g.calls}"
        f" / budget {VISION_MAX} | cache se {g.stats.get('cached', 0)}"
        + (f" | {left} file agle run par (cron resume)" if left and g.calls >= VISION_MAX else ""),
        f"Purani files jo pass hui: {len(kept)} | badli/bahar hui: {len(changed)}",
        f"Reject list mein: {len(rejects)} | khali beats: {', '.join(missing) or 'koi nahi'}",
    ]
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n".join(lines) + "\n")
    if not index:
        sys.exit("Koi media quality gate pass nahi hui")


if __name__ == "__main__":
    main(sys.argv[1])
