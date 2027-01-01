"""Kokoro Hindi ke SAARE voices ka sample — beat 1 (max 20 s) + numbers/English test.

Chalane ka tarika:  python pipeline/voice/sample_voices.py hubble-telescope
Output: reports/voice-samples/ (mp3 + README.md + samples.json)

Yeh sirf sample banata hai. Asli voice files (public/videos/<id>/voice) ko haath
nahi lagata — voice chunne ke baad `voice.py` se sab beats bante hain.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kokoro_tts as K  # noqa: E402

ROOT = K.ROOT
OUT = ROOT / "reports/voice-samples"
TARGET_SEC = 20.0


def to_mp3(wav, mp3):
    if not shutil.which("ffmpeg"):
        return False
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                    "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)], check=True)
    return True


def cut(samples, seconds):
    """Pehle `seconds` tak kaat do (20 s sample ke liye)."""
    n = int(seconds * K.RATE)
    return samples[:n] if len(samples) > n else samples


def run(video_id):
    doc = json.loads((ROOT / "src/videos" / video_id / "tts_text.json").read_text("utf-8"))
    beat1 = doc["beats"]["1"]["text"]
    nums = doc["sample_numbers"]
    checks = doc.get("checks") or []

    OUT.mkdir(parents=True, exist_ok=True)
    wav_dir = OUT / "wav"
    wav_dir.mkdir(exist_ok=True)

    pipe, model, info, paths = K.load()
    print(f"kokoro: {info['package']} | model {info['repo']} | vocab {len(info['vocab'])} symbols")

    rows = []
    for voice, meta in K.VOICES.items():
        vfile = paths[f"voices/{voice}.pt"]
        row = {"voice": voice, **meta, "files": {}}
        for kind, text in (("b01", beat1), ("nums", nums)):
            t0 = time.time()
            samples, phones, _ = K.synth(pipe, text, voice, voice_file=vfile)
            full = len(samples) / K.RATE
            clipped = cut(samples, TARGET_SEC)
            secs = len(clipped) / K.RATE
            wav = wav_dir / f"{voice}-{kind}.wav"
            K.to_wav(clipped, wav)
            mp3 = OUT / f"{voice}-{kind}.mp3"
            made = to_mp3(wav, mp3)
            unknown = K.unknown_phonemes(phones, info["vocab"])
            row["files"][kind] = {
                "mp3": str(mp3.relative_to(ROOT)) if made else None,
                "wav": str(wav.relative_to(ROOT)),
                "sec": round(secs, 2),
                "full_text_sec": round(full, 2),
                "trimmed_to_20s": full > TARGET_SEC,
                "phonemes": phones,
                "unknown_symbols": unknown,
                "gen_sec": round(time.time() - t0, 1),
            }
            print(f"  {voice} {kind}: {secs:.2f} s (poora {full:.2f} s), "
                  f"phonemes {len(phones)}, unknown {len(unknown)}")
        rows.append(row)

    # numbers / English terms: Roman vs Devanagari phonemes
    check_rows = []
    for c in checks:
        ps_roman = K.phonemize(c["roman"])
        ps_tts = K.phonemize(c["tts"])
        check_rows.append({
            "what": c["what"], "roman": c["roman"], "tts": c["tts"],
            "phonemes_roman": ps_roman, "phonemes_tts": ps_tts,
            "unknown_roman": K.unknown_phonemes(ps_roman, info["vocab"]),
            "unknown_tts": K.unknown_phonemes(ps_tts, info["vocab"]),
            "same_phonemes": ps_roman.split() == ps_tts.split(),
        })
        print(f"  check {c['what']}: roman={ps_roman} | tts={ps_tts}")

    data = {
        "video": video_id,
        "kokoro": info["package"],
        "repo": info["repo"],
        "lang": info["lang"],
        "rate_hz": K.RATE,
        "lock_created": info["lock_created"],
        "files_sha256": info["files"],
        "vocab_symbols": len(info["vocab"]),
        "beat1_text": beat1,
        "numbers_text": nums,
        "voices": rows,
        "checks": check_rows,
        "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
    }
    (OUT / "samples.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")
    write_readme(data, rows, check_rows)
    print(f"\nsamples: {OUT.relative_to(ROOT)} ({len(rows)} voices)")


def write_readme(data, rows, checks):
    L = []
    L.append(f"# Kokoro Hindi samples — {data['video']}\n")
    L.append(f"Kokoro `{data['kokoro']}` · model `{data['repo']}` (sha256 pinned) · "
             f"lang `{data['lang']}` (hi) · {data['rate_hz']} Hz · {data['vocab_symbols']} vocab symbols\n")
    L.append(f"Banaya: {data['generated']}\n")
    L.append("## Files (beat 1 = 20 s tak, plus numbers/English test)\n")
    L.append("| voice | gender | grade | beat 1 (s) | poora beat 1 (s) | numbers (s) | mp3 |")
    L.append("| --- | --- | --- | --- | --- | --- | --- |")
    for r in rows:
        b, n = r["files"]["b01"], r["files"]["nums"]
        L.append(f"| `{r['voice']}` | {r['gender']} | {r['grade']} | {b['sec']} | "
                 f"{b['full_text_sec']} | {n['sec']} | `{b['mp3'] or b['wav']}` |")
    L.append("\n`<voice>-b01.mp3` = beat 1 (max 20 s), `<voice>-nums.mp3` = numbers/English test.\n")
    L.append("## Numbers aur English terms ki jaanch (espeak-hi phonemes)\n")
    L.append("| kya | Roman (script) | phonemes | TTS (Devanagari) | phonemes | Roman se alag? |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for c in checks:
        note = "same" if c["same_phonemes"] else "alag"
        L.append(f"| {c['what']} | `{c['roman']}` | `{c['phonemes_roman']}` | "
                 f"`{c['tts']}` | `{c['phonemes_tts']}` | {note} |")
    bad = [(r["voice"], k, v["unknown_symbols"]) for r in rows for k, v in r["files"].items()
           if v["unknown_symbols"]]
    L.append("\n## Problems\n")
    if bad:
        for voice, k, unk in bad:
            L.append(f"- `{voice}` {k}: vocab ke bahar symbols `{' '.join(unk)}`")
    else:
        L.append("- Kokoro ke vocab ke bahar koi symbol nahi mila (saare phonemes model padh sakta hai).")
    L.append("- Hindi path mein Kokoro apne word timestamps nahi deta (wo sirf English ka "
             "token path deta hai) — alignment whisper se hi hoga.")
    L.append("- espeak-hi English shabd Devanagari se padhta hai, isliye English term ki "
             "pronunciation Hindi-accented hai (jaan-boojh kar).")
    (OUT / "README.md").write_text("\n".join(L) + "\n", "utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "hubble-telescope")
