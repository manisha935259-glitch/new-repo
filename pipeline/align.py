"""Asli shabd timing: maujooda beat wav par faster-whisper chalata hai.

- Koi nayi wav nahi banti, koi wav badalti nahi (sirf padhi jaati hai).
- Caption ka TEXT script se aata hai; yahan sirf TIME milta hai.
- Jo shabd theek se align na ho, woh report mein "unaligned" list hota hai.

Do mode:
1. **Devanagari mode** (jab `src/videos/<id>/tts_text.json` ho): audio Hindi hai,
   whisper Devanagari sunta hai. Pehle Devanagari shabdon ka alignment hota hai
   (tts_text ke shabd vs whisper ke shabd), phir `tts_map` se har Devanagari shabd
   apne Roman caption shabd par map hota hai. Isse Roman caption ko sach mein bole
   gaye shabd ka waqt milta hai.
2. **Purana mode** (koi tts_text.json nahi): script ke Roman shabd seedha whisper se.

Output: src/videos/<id>/word_times.json  +  reports/align-<id>.md
"""
import hashlib
import json
import os
import re
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "voice"))
from lib import text as T  # noqa: E402
import tts_map as M  # noqa: E402

MODEL_NAME = os.environ.get("ALIGN_MODEL", "small")
MATCH_MIN = 0.5     # isse kam milan = alag shabd
SKIP = 0.25         # beech ka shabd chhodne ki keemat
RETRY_BELOW = 0.55  # beat ka match isse kam ho to language="en" se dobara
EDGE_MIN = 0.6      # edge ke word stamps isse kam cover karein to whisper se dobara


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def wav_sec(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def load_edge(video_id):
    """edge-tts ke WordBoundary timestamps (voice.py likhta hai)."""
    path = ROOT / "src/videos" / video_id / "edge_words.json"
    if not path.exists():
        return {}, {}
    doc = json.loads(path.read_text("utf-8"))
    return doc, (doc.get("beats") or {})


def beat_paths(video_id, beats):
    vdir = ROOT / "public/videos" / video_id / "voice"
    out = []
    for i, beat in enumerate(beats):
        num = re.sub(r"\D", "", str(beat["id"])) or str(i + 1)
        out.append(vdir / f"beat_{int(num):02d}.wav")
    return out


# ---------- whisper ----------
def read_audio(path, rate=16000):
    """Wav khud padho (av/ffmpeg par depend nahi) aur 16 kHz float32 banao."""
    import numpy as np

    with wave.open(str(path), "rb") as w:
        channels, width, sr, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(frames)
    if width != 2:
        raise ValueError(f"{path}: 16-bit wav chahiye (mila {8 * width}-bit)")
    data = np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    if sr != rate and len(data) > 1:
        n = int(round(len(data) * rate / sr))
        data = np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data)
    return data.astype("float32")


def load_model():
    from faster_whisper import WhisperModel

    return WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")


def transcribe(model, wav_path, prompt, language=None):
    segments, info = model.transcribe(
        read_audio(wav_path),
        language=language,
        beam_size=5,
        word_timestamps=True,
        condition_on_previous_text=False,
        initial_prompt=prompt or None,
        vad_filter=False,
    )
    words = []
    for seg in segments:
        for w in (seg.words or []):
            txt = (w.word or "").strip()
            if txt:
                words.append({"text": txt, "start": float(w.start), "end": float(w.end)})
    lang = getattr(info, "language", None)
    prob = float(getattr(info, "language_probability", 1.0) or 0.0)
    return words, lang, prob


# ---------- alignment ----------
def pair_up(script_toks, asr_words):
    """DP alignment: script ke shabd -> whisper ke shabd (index pairs)."""
    a = [T.norm_word(w) for w, _ in script_toks]
    b = [T.norm_word(w["text"]) for w in asr_words]
    n, m = len(a), len(b)
    if not n or not m:
        return {}
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    bt = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = dp[i - 1][0] - SKIP
        bt[i][0] = 2
    for j in range(1, m + 1):
        dp[0][j] = dp[0][j - 1] - SKIP
        bt[0][j] = 3
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = T.sim(a[i - 1], b[j - 1])
            diag = dp[i - 1][j - 1] + (s - 0.45) if s >= MATCH_MIN else -1e9
            up = dp[i - 1][j] - SKIP
            left = dp[i][j - 1] - SKIP
            if diag >= up and diag >= left:
                dp[i][j], bt[i][j] = diag, 1
            elif up >= left:
                dp[i][j], bt[i][j] = up, 2
            else:
                dp[i][j], bt[i][j] = left, 3
    pairs, i, j = {}, n, m
    while i > 0 and j > 0:
        step = bt[i][j]
        if step == 1:
            pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif step == 2:
            i -= 1
        else:
            j -= 1
    return pairs


def _spread(idxs, script_toks, start, end):
    """Beech ke shabd: available waqt ko shabd ki lambai ke hisaab se baanto."""
    out = {}
    if not idxs:
        return out
    span = max(0.04 * len(idxs), end - start)
    weights = [max(1.0, len(script_toks[k][0]) + 2) for k in idxs]
    total = sum(weights) or 1.0
    t = start
    for k, w in zip(idxs, weights):
        step = span * w / total
        out[k] = {"start": t, "end": t + step, "aligned": False}
        t += step
    return out


def build_times(script_toks, asr_words, dur):
    """Script ke har shabd ka (start, end); jo mile woh whisper se, baaki beech mein."""
    pairs = pair_up(script_toks, asr_words)
    res = {}
    for i, j in pairs.items():
        w = asr_words[j]
        res[i] = {"start": float(w["start"]), "end": float(w["end"]), "aligned": True}
    anchors = sorted(pairs.items())
    prev_i, prev_end = -1, 0.0
    for i, j in anchors + [(len(script_toks), None)]:
        if i > prev_i + 1:
            stop = float(asr_words[j]["start"]) if j is not None else float(dur)
            res.update(_spread(list(range(prev_i + 1, i)), script_toks, prev_end, max(prev_end, stop)))
        if j is not None:
            prev_i, prev_end = i, float(asr_words[j]["end"])
        else:
            prev_i = i
    return _tidy_times(script_toks, res, dur)


def _tidy_times(toks, res, dur):
    """Kram mein, 0..dur ke andar, kam se kam 0.06 sec — final word list."""
    out, last = [], 0.0
    for i, (word, _emph) in enumerate(toks):
        item = res.get(i) or {"start": last, "end": last + 0.12, "aligned": False}
        start = min(max(0.0, float(item["start"])), max(0.0, float(dur) - 0.02))
        end = min(float(item["end"]), float(dur))
        if start < last:
            start = last
        if end < start + 0.06:
            end = min(start + 0.06, float(dur))
        out.append({"text": word, "start": round(start, 3), "end": round(end, 3),
                    "aligned": bool(item.get("aligned"))})
        last = start
    return out


def build_times_tts(script_toks, dev_toks, mapping, asr_words, dur):
    """Devanagari alignment -> Roman caption ke waqt.

    Returns (roman_words, dev_words). Devanagari ke teen shabd ("उन्नीस सौ नब्बे")
    ek Roman shabd ("1990") ban jate hain: start = pehla, end = aakhri.
    """
    dev_words = build_times(dev_toks, asr_words, dur)
    mapped = M.apply(dev_toks, mapping, dev_words)
    res = {i: item for i, item in enumerate(mapped) if item}
    return _tidy_times(script_toks, res, dur), dev_words


def estimate_times(script_toks, dur):
    """Aakhri fallback (whisper hi fail ho jaye to): lambai ke hisaab se baanto."""
    return build_times(script_toks, [], dur)


def known_text(raw):
    return T.clean(raw)


def main(video_id, force=False):
    base = ROOT / "src/videos" / video_id
    script = json.loads((base / "script.json").read_text("utf-8"))
    beats = script["beats"]
    wavs = beat_paths(video_id, beats)
    missing = [str(p) for p in wavs if not p.exists()]
    if missing:
        sys.exit(f"Wav nahi mili: {missing[:3]} ({len(missing)} missing)")

    signature = {p.name: md5(p) for p in wavs}
    out_path = base / "word_times.json"
    old = {}
    if out_path.exists():
        try:
            old = json.loads(out_path.read_text("utf-8"))
        except ValueError:
            old = {}
    if (not force and old.get("model") == MODEL_NAME
            and old.get("wav") == signature
            and len(old.get("beats", [])) == len(beats)):
        print(f"word_times.json cache hit ({MODEL_NAME}), ASR dobara nahi chala")
        return

    tts = M.load_maps(video_id)
    edge_doc, edge_beats = load_edge(video_id)
    model = None

    def whisper():
        nonlocal model
        if model is None:
            model = load_model()
        return model

    report, unaligned, matched, total = [], [], 0, 0
    beats_out = []
    dev_matched, dev_total = 0, 0
    sources = []
    for i, beat in enumerate(beats):
        text = known_text(beat.get("text", ""))
        toks = T.tokens(beat.get("text", ""))
        dur = wav_sec(wavs[i])
        bid = str(beat["id"]).lstrip("b")
        dev_text, mapping = tts.get(bid, ("", None))
        dev_toks, dev_hit, src = [], 0, "whisper"
        if dev_text:
            dev_toks = [(w, None) for w in M.dev_tokens(dev_text)]
            if not mapping:
                mapping = M.derive(beat.get("text", ""), dev_text)
            ok, bad = M.check(beat.get("text", ""), dev_text, mapping)
            if not ok:
                sys.exit(f"beat {bid}: tts_map galat — {bad}")
            edge_words = (edge_beats.get(bid) or {}).get("words") or []
            if edge_words:
                # 1) edge-tts ke shabd (Devanagari) — koi ASR nahi
                asr = edge_words
                words, dev_words = build_times_tts(toks, dev_toks, mapping, asr, dur)
                hit = sum(1 for w in words if w["aligned"])
                if toks and hit / len(toks) >= EDGE_MIN:
                    src, lang, prob = "edge", "edge-hi", 1.0
                    dev_hit = sum(1 for w in dev_words if w["aligned"])
                else:
                    edge_words = []          # neeche whisper se dobara
            if not edge_words:
                # 2) fallback: whisper Devanagari audio par
                asr, lang, prob = transcribe(whisper(), wavs[i], dev_text)
                words, dev_words = build_times_tts(toks, dev_toks, mapping, asr, dur)
                hit = sum(1 for w in words if w["aligned"])
                dev_hit = sum(1 for w in dev_words if w["aligned"])
                src = "whisper"
            dev_matched += dev_hit
            dev_total += len(dev_words)
        else:
            asr, lang, prob = transcribe(whisper(), wavs[i], text)
            words, dev_hit = build_times(toks, asr, dur), 0
            hit = sum(1 for w in words if w["aligned"])
            if toks and hit / len(toks) < RETRY_BELOW:
                asr2, lang2, prob2 = transcribe(whisper(), wavs[i], text, language="en")
                if asr2:
                    words2 = build_times(toks, asr2, dur)
                    if sum(1 for w in words2 if w["aligned"]) > hit:
                        asr, words, lang, prob = asr2, words2, lang2 or "en", prob2
                        hit = sum(1 for w in words if w["aligned"])
        sources.append(src)
        total += len(words)
        matched += hit
        beats_out.append({"id": beat["id"], "dur": round(dur, 3), "words": words,
                          "matched": hit, "total": len(words), "source": src,
                          "dev_matched": dev_hit, "dev_total": len(dev_toks),
                          "language": lang or "?", "confidence": round(prob, 2),
                          "asr": [w["text"] for w in asr]})
        for w in words:
            if not w["aligned"]:
                unaligned.append({"beat": beat["id"], "text": w["text"]})
        pct = 100.0 * hit / max(1, len(words))
        print(f"beat {beat['id']}: {hit}/{len(words)} aligned ({pct:.0f}%) via {src}")
        report.append(f"| {beat['id']} | {len(words)} | {hit} | {pct:.0f}% | {src} "
                      f"{round(prob or 0, 2)} | {round(dur, 2)} |")

    pct = 100.0 * matched / max(1, total)
    timing_source = ("edge" if sources and all(s == "edge" for s in sources) else
                     "whisper" if sources and all(s == "whisper" for s in sources) else "mixed")
    data = {"video_id": video_id, "model": MODEL_NAME, "wav": signature,
            "mode": "devanagari" if tts else "script",
            "timing_source": timing_source,
            "edge_tool": edge_doc.get("tool"), "edge_voice": edge_doc.get("voice"),
            "edge_rate": edge_doc.get("rate"),
            "matched": matched, "total": total, "percent": round(pct, 1),
            "dev_matched": dev_matched, "dev_total": dev_total,
            "beats": beats_out, "unaligned": unaligned}
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")

    mode_line = (f"Devanagari → Roman mode · Devanagari shabd **{dev_matched}/{dev_total}** aligned · "
                 f"waqt ka source: **{timing_source}** (edge = edge-tts ke WordBoundary stamps, "
                 f"whisper sirf wahan jahan edge kam pada)"
                 if tts else "Script (Roman) mode.")
    lines = [f"# Word timing (faster-whisper `{MODEL_NAME}`)", "",
             mode_line, "",
             f"Aligned: **{matched}/{total}** shabd ({pct:.1f}%) · "
             f"unaligned: **{len(unaligned)}**", "",
             "| beat | shabd | aligned | % | bhasha | sec |", "| --- | --- | --- | --- | --- | --- |"]
    lines += report
    if unaligned:
        lines += ["", "## Unaligned shabd (time beech mein andaza laga)", ""]
        for u in unaligned[:120]:
            lines.append(f"- beat {u['beat']}: `{u['text']}`")
        if len(unaligned) > 120:
            lines.append(f"- ... {len(unaligned) - 120} aur")
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / f"align-{video_id}.md").write_text("\n".join(lines) + "\n", "utf-8")

    print(f"Aligned {matched}/{total} ({pct:.1f}%), unaligned {len(unaligned)}"
          + (f" | Devanagari {dev_matched}/{dev_total} | source {timing_source}" if tts else ""))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"\n### Word timing ({MODEL_NAME})\nAligned {matched}/{total} "
                    f"({pct:.1f}%), unaligned {len(unaligned)}\n")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit("usage: align.py <video_id> [--force]")
    main(args[0], force="--force" in sys.argv)
