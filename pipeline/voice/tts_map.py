"""Devanagari (TTS) shabdon ka Roman (caption) shabdon se naksha.

TTS (edge-tts) Devanagari text se bolta hai, captions Roman hain. Word stamps
Devanagari shabdon ke aate hain, isliye har Devanagari shabd ko uske Roman shabd se
jodna padta hai — bas isi kaam ke liye yeh module.

- `derive()`: dono text se naksha khud nikalta hai (DP + gap pairing).
- `check()`:  naksha theek hai ya nahi (kram, poora cover).
- `apply()`:  Devanagari-level waqt se Roman-level waqt banata hai.

Naksha `tts_text.json` ke beat par `"map"` ke roop mein save ho sakta hai:
map[k] = us Devanagari shabd ka Roman index (map ki lambai = Devanagari shabd).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from lib import text as T  # noqa: E402

MATCH_MIN = 0.5
SKIP = 0.25


def roman_tokens(beat_text):
    return [w for w, _ in T.tokens(beat_text)]


def dev_tokens(tts_text):
    return [w for w, _ in T.tokens(tts_text)]


def _pairs(roman, dev):
    """DP: Roman index -> Devanagari index (jo shabd milte hain)."""
    a = [T.norm_word(w) for w in roman]
    b = [T.norm_word(w) for w in dev]
    n, m = len(a), len(b)
    if not n or not m:
        return {}
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    bt = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0], bt[i][0] = dp[i - 1][0] - SKIP, 2
    for j in range(1, m + 1):
        dp[0][j], bt[0][j] = dp[0][j - 1] - SKIP, 3
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = T.sim(a[i - 1], b[j - 1])
            diag = dp[i - 1][j - 1] + (s - 0.45) if s >= MATCH_MIN else -1e9
            up, left = dp[i - 1][j] - SKIP, dp[i][j - 1] - SKIP
            if diag >= up and diag >= left:
                dp[i][j], bt[i][j] = diag, 1
            elif up >= left:
                dp[i][j], bt[i][j] = up, 2
            else:
                dp[i][j], bt[i][j] = left, 3
    out, i, j = {}, n, m
    while i > 0 and j > 0:
        step = bt[i][j]
        if step == 1:
            out[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif step == 2:
            i -= 1
        else:
            j -= 1
    return out


def derive(beat_text, tts_text):
    """Roman + Devanagari text se map: map[k] = Roman index (k = Devanagari shabd)."""
    roman, dev = roman_tokens(beat_text), dev_tokens(tts_text)
    pairs = _pairs(roman, dev)
    mapping = [None] * len(dev)

    # 1) jo seedha mil gaye
    for r, d in pairs.items():
        mapping[d] = r

    # 2) gap pairing: do milan ke beech jo bache hue shabd hain, unhe kram se jodo.
    #    ("1990" vs "उन्नीस सौ नब्बे" - ek Roman, teen Devanagari)
    anchors = sorted(pairs.items())  # [(roman_idx, dev_idx)] roman kram mein
    gaps = []
    prev_r, prev_d = -1, -1
    for r, d in anchors:
        gaps.append((prev_r, prev_d, r, d))
        prev_r, prev_d = r, d
    gaps.append((prev_r, prev_d, len(roman), len(dev)))

    for r0, d0, r1, d1 in gaps:
        free_r = [i for i in range(r0 + 1, r1) if i not in pairs]
        free_d = [k for k in range(d0 + 1, d1) if mapping[k] is None]
        if not free_r or not free_d:
            continue
        if len(free_d) == len(free_r):
            for i, k in zip(free_r, free_d):
                mapping[k] = i
        elif len(free_d) > len(free_r):
            # Devanagari zyada (number khul gaya): sabse pehle Roman ko baaki de do
            for i in free_r[1:]:
                mapping[free_d.pop(0)] = i
            for k in free_d:
                mapping[k] = free_r[0]
        else:
            for k, i in zip(free_d, free_r):
                mapping[k] = i

    # 3) jo phir bhi bache: pichle Roman se jod do (ya pehle se)
    last = 0
    for k in range(len(dev)):
        if mapping[k] is None:
            nxt = next((m for m in mapping[k:] if m is not None), last)
            mapping[k] = nxt if nxt is not None else last
        last = mapping[k]
    return mapping


def check(beat_text, tts_text, mapping):
    """(ok, problems) — naksha kram mein hai aur poora cover karta hai."""
    roman, dev = roman_tokens(beat_text), dev_tokens(tts_text)
    bad = []
    if len(mapping) != len(dev):
        bad.append(f"map {len(mapping)} par Devanagari shabd {len(dev)}")
    if any(m is None for m in mapping):
        bad.append("kuch Devanagari shabd ka map nahi")
    else:
        if mapping != sorted(mapping):
            bad.append("map kram mein nahi (aage-peeche ho gaya)")
        if roman and (mapping[0] != 0 or mapping[-1] != len(roman) - 1):
            bad.append(f"naksha poora nahi ({mapping[0]}..{mapping[-1]}, chahiye 0..{len(roman) - 1})")
        if set(mapping) != set(range(len(roman))):
            missing = sorted(set(range(len(roman))) - set(mapping))
            bad.append(f"un Roman shabd ka koi Devanagari nahi: {missing[:8]}")
    return (not bad), bad


def apply(roman, mapping, dev_times):
    """Devanagari-level times -> Roman-level times (min start, max end)."""
    out = []
    for r in range(len(roman)):
        ks = [k for k, m in enumerate(mapping) if m == r]
        if not ks:
            out.append(None)
            continue
        out.append({
            "start": min(dev_times[k]["start"] for k in ks),
            "end": max(dev_times[k]["end"] for k in ks),
            "aligned": any(dev_times[k]["aligned"] for k in ks),
        })
    return out


def load_maps(video_id):
    """tts_text.json se {beat_id: (dev_text, map ya None)}."""
    path = ROOT / "src/videos" / video_id / "tts_text.json"
    if not path.exists():
        return {}
    doc = json.loads(path.read_text("utf-8"))
    return {k: (v.get("text", ""), v.get("map")) for k, v in (doc.get("beats") or {}).items()}


def write_maps(video_id):
    """Devanagari/Roman se map nikaal kar tts_text.json mein likh do."""
    path = ROOT / "src/videos" / video_id / "tts_text.json"
    doc = json.loads(path.read_text("utf-8"))
    script = json.loads((ROOT / "src/videos" / video_id / "script.json").read_text("utf-8"))
    for beat in script["beats"]:
        bid = str(beat["id"]).lstrip("b")
        entry = (doc.get("beats") or {}).get(bid)
        if not entry:
            continue
        mapping = derive(beat.get("text", ""), entry["text"])
        ok, bad = check(beat.get("text", ""), entry["text"], mapping)
        print(f"beat {bid}: {len(mapping)} dev -> {len(roman_tokens(beat.get('text','')))} roman"
              + ("" if ok else f"  !! {bad}"))
        if entry.get("map") != mapping and len(set(mapping)) > 1:
            entry["map"] = mapping
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"likha: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: tts_map.py <video_id> [--write]")
    if "--write" in args:
        write_maps(args[0])
    else:
        maps = load_maps(args[0])
        print(json.dumps({k: v[1] for k, v in maps.items()}, ensure_ascii=False)[:600])
