"""Beat 1 ke samples — edge-tts par teen rate: -8%, -4%, +0%.

Chalane ka tarika:  python pipeline/voice/samples.py [video_id]
Output: reports/voice-samples/ (mp3 + wav + README.md + samples.json)

Yeh sirf sample banata hai — asli voice files (public/videos/<id>/voice) ko haath
nahi lagata.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_tts_voice as E  # noqa: E402

ROOT = E.ROOT
OUT = ROOT / "reports/voice-samples"
RATES = ["-8%", "-4%", "+0%"]


def to_mp3(wav, mp3):
    if not shutil.which("ffmpeg"):
        return False
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav),
                    "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)], check=True)
    return True


def run(video_id):
    doc = json.loads((ROOT / "src/videos" / video_id / "tts_text.json").read_text("utf-8"))
    voice = doc.get("voice") or E.VOICE_DEFAULT
    beat1 = doc["beats"]["1"]["text"]
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*"):
        if old.is_file():
            old.unlink()
    (OUT / "wav").mkdir(exist_ok=True)
    for old in (OUT / "wav").glob("*"):
        old.unlink()

    rows, problems = [], []
    for rate in RATES:
        t0 = time.time()
        tag = rate.replace("+", "p").replace("-", "m").replace("%", "")
        wav = OUT / "wav" / f"b01-rate{tag}.wav"
        try:
            got = E.synth_beat(beat1, voice, rate, use_cache=True, out_dir=wav.parent)
            E.copy_to(got["wav"], wav)
        except Exception as e:  # noqa: BLE001
            problems.append(f"rate {rate}: {type(e).__name__}: {str(e)[:160]}")
            print(f"  {rate}: FAIL {type(e).__name__}: {str(e)[:160]}")
            continue
        mp3 = OUT / f"b01-rate{tag}.mp3"
        made = to_mp3(wav, mp3)
        rows.append({"rate": rate, "wav": str(wav.relative_to(ROOT)),
                     "mp3": str(mp3.relative_to(ROOT)) if made else None,
                     "sec": round(got["dur"], 2), "raw_sec": round(got["raw_dur"], 2),
                     "words": len(got["words"]), "word_stamps": got["words"],
                     "lufs": got.get("lufs"), "cached": got["cached"],
                     "gen_sec": round(time.time() - t0, 1)})
        first = " ".join(w["text"] for w in got["words"][:3])
        print(f"  {rate}: {got['dur']:.2f} s (bina trim {got['raw_dur']:.2f} s), "
              f"{len(got['words'])} word stamps [{first} …] LUFS {got.get('lufs')}, "
              f"{time.time() - t0:.1f} s")

    data = {"video": video_id, "voice": voice, "tool": E.version_note(),
            "sentence_pause": E.SENTENCE_PAUSE, "trim": E.TRIM, "loudnorm": E.LOUDNORM,
            "rate_hz": E.RATE_HZ, "beat1_text": beat1,
            "samples": rows, "problems": problems,
            "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
    (OUT / "samples.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")

    L = [f"# edge-tts samples — {video_id}", "",
         f"Voice **`{voice}`** · {E.version_note()} · sentence pause {E.SENTENCE_PAUSE} s · "
         f"beat gap {E.BEAT_GAP} s · trim {E.TRIM} s · loudnorm `{E.LOUDNORM}` · {E.RATE_HZ} Hz", "",
         f"Banaya: {data['generated']}", "",
         "| rate | beat 1 (trim ke baad) | bina trim | word stamps | file |",
         "| --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| `{r['rate']}` | {r['sec']} s | {r['raw_sec']} s | {r['words']} | "
                 f"`{r['mp3'] or r['wav']}` |")
    L += ["", "Wav (lossless) bhi `reports/voice-samples/wav/` mein hai.", "", "## Problems", ""]
    L += [f"- {p}" for p in problems] or ["- Koi error nahi."]
    (OUT / "README.md").write_text("\n".join(L) + "\n", "utf-8")

    print(f"voice: {voice} | samples: {OUT.relative_to(ROOT)} | problems: {len(problems)}")
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "hubble-telescope")
