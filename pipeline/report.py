"""reports/<id>.md likhta hai aur STATUS.md ka pipeline section update karta hai.

Report mein: media pass/fail + reason, credits, duration, problems.
"""
import json
import re
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
MAX_SHOT = 7.5
MAX_SCENE = 14.0   # 3D scene (Batch 3C) itni lambi ho sakti hai


def load(path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return default


def clean(text):
    return re.sub(r"[\[\]*]", "", str(text or "")).strip()


def spec_total(shots):
    """Engine layout: transition ka overlap shot ki dur mein shamil hai."""
    cursor, longest = 0, 0.0
    for i, shot in enumerate(shots):
        length = round(float(shot.get("dur", 0)) * FPS)
        t = shot.get("transition")
        tin = 0 if (i == 0 or not t or t.get("type") == "cut") else min(
            round(float(t.get("dur", 0.8)) * FPS), length - 1)
        start = 0 if i == 0 else cursor - tin
        cursor = start + length
        longest = max(longest, float(shot.get("dur", 0)))
    return cursor / FPS, longest


def wav_sec(path):
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / w.getframerate()
    except (OSError, wave.Error):
        return None


def shots_by_beat(shots):
    out = {}
    for s in shots:
        m = re.search(r"/b(\d+)_", s.get("file", ""))
        if m:
            out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


def build(video_id, run_note=""):
    base = ROOT / "src/videos" / video_id
    script = load(base / "script.json", {"beats": []})
    index = load(base / "media_index.json", [])
    rejects = load(base / "media_rejects.json", [])
    spec = load(base / "spec.json", {})
    gate = load(base / "media_gate.json", {})
    timing = load(base / "voice_timing.json", [])
    word_times = load(base / "word_times.json", {})
    voice_full = ROOT / "public/videos" / video_id / "voice/voice_full.wav"

    beats = script.get("beats", [])
    shots = spec.get("shots", [])
    total, longest = spec_total(shots) if shots else (0, 0)
    vsec = wav_sec(voice_full)
    per_beat = shots_by_beat(shots)

    script_words = []
    for b in beats:
        script_words += [w for w in clean(b.get("text")).split() if w]
    cap_words = [w.get("text") for w in (spec.get("captions") or {}).get("words", [])]
    cap_mismatch = sum(1 for a, b in zip(script_words, cap_words) if a != b) + abs(
        len(script_words) - len(cap_words))

    files = [s.get("file") for s in shots]
    dup = sorted({f for f in files if f and files.count(f) > 1})
    long_shots = []
    for sh in shots:
        cap = MAX_SCENE if str(sh.get("file", "")).startswith("scene:") else MAX_SHOT
        if float(sh.get("dur", 0)) > cap:
            long_shots.append(f"{sh.get('id')} ({sh.get('dur')}s)")
    scenes = [sh for sh in shots if str(sh.get("file", "")).startswith("scene:")]
    director_notes = []
    notes_file = base / "director_notes.txt"
    if notes_file.exists():
        director_notes = [ln.strip("- ").strip() for ln in
                          notes_file.read_text("utf-8").splitlines() if ln.strip()]
    no_label = [o for o in (spec.get("overlays") or [])
                if o.get("type") == "bignumber" and not (o.get("props") or {}).get("label")]
    no_media = [str(b.get("id")) for b in beats if str(b.get("id")) not in per_beat]
    cards = [o for o in (spec.get("overlays") or []) if o.get("type") == "chaptercard"]
    pause_sec = len(cards) * 2.5

    lines = [f"# {video_id}", ""]
    lines += ["## Summary", "",
              f"- Date: {__import__('datetime').date.today().isoformat()}",
              f"- Beats in script.json: {len(beats)}",
              f"- Shots in spec.json: {len(shots)}",
              f"- Duration (spec, Engine layout): {total:.2f} sec",
              f"- voice_full.wav: " + (f"{vsec:.2f} sec" if vsec else "MISSING"),
              f"- Media files in index: {len(index)} (PASS {gate.get('pass', '?')}, "
              f"UNCHECKED {gate.get('unchecked', '?')})",
              f"- Rejected files (never used): {len(rejects)}",
              f"- Captions: {len(cap_words)} words, script {len(script_words)} words, "
              f"mismatch {cap_mismatch}",
              f"- Chapter card pauses: {len(cards)} × 2.5 sec = {pause_sec:.1f} sec chuppi "
              f"(no speech, no caption)",
              f"- Word timing: {word_times.get('matched', '?')}/{word_times.get('total', '?')} "
              f"shabd {word_times.get('timing_source') or 'whisper'} se aligned "
              f"(model {word_times.get('model', '—')})",
              ]
    if scenes:
        lines += ["", "## Scenes (3D)", "",
                  "| Shot | Scene | Start (s) | Dur (s) | Sentence | NASA source |",
                  "|---|---|---|---|---|---|"]
        starts = {}
        try:   # Engine ka layout: har shot ke shuru se transition ka overlap hatta hai
            sys.path.insert(0, str(ROOT / "pipeline"))
            import design_lint as DL
            times, _total = DL.shot_times(spec)
            starts = {sh.get("id"): t0 for sh, (t0, _t1, _tin) in zip(shots, times)}
        except Exception:   # noqa: BLE001 — sahi waqt na mile to seedha jod
            t = 0.0
            for sh in shots:
                starts[sh.get("id")] = t
                t += float(sh.get("dur", 0))
        scenes_json = load(base / "scenes.json", {})
        src_by_kind = {e["kind"]: (e.get("sources") or [{}])[0].get("url", "")
                       for e in scenes_json.get("scenes", [])}
        for sh in scenes:
            sc = sh.get("scene") or {}
            lines.append("| {} | {} | {:.2f} | {:.2f} | {} | {} |".format(
                sh.get("id"), sc.get("kind"), starts.get(sh.get("id"), 0), sc.get("dur", 0),
                str(sc.get("narration") or "").replace("|", "/")[:60] or "—",
                src_by_kind.get(sc.get("kind"), "")))
        lines.append("")
    if run_note:
        lines += [run_note, ""]

    lines += ["## Media (gate result)", "",
              "| Beat | File | Gate | Kind | Title | Source | Credit | License |",
              "|---|---|---|---|---|---|---|---|"]
    for e in index:
        title = str(e.get("title") or "").replace("|", "/")[:70]
        cred = str(e.get("credit") or "").replace("|", "/")[:40]
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            e.get("beat_id"), Path(str(e.get("file"))).name, e.get("gate", "UNKNOWN"),
            e.get("kind", ""), title, e.get("source", ""), cred, e.get("license", "")))
    lines += ["", "Source URL har file ke liye `src/videos/{}/media_index.json` mein hai.".format(video_id), ""]

    lines += ["## Rejected (reason)", ""]
    if rejects:
        lines += ["| Source | Title | Reason |", "|---|---|---|"]
        for r in rejects:
            lines.append("| {} | {} | {} |".format(
                r.get("source_id", ""), str(r.get("title") or "").replace("|", "/")[:60],
                str(r.get("reason") or "").replace("|", "/")[:70]))
    else:
        lines.append("Koi reject nahi.")
    lines.append("")

    lines += ["## Problems", ""]
    problems = []
    if long_shots:
        problems.append(f"Shot cap se lamba (media {MAX_SHOT}s / scene {MAX_SCENE}s): "
                        f"{', '.join(long_shots)}")
    if dup:
        problems.append(f"Repeat hui media: {', '.join(dup)}")
    if no_media:
        problems.append(f"Bina approved media wale beats: {', '.join(no_media)}")
    if no_label:
        problems.append("Bina label ka big number overlay mila")
    if cap_mismatch:
        problems.append(f"Caption script se {cap_mismatch} shabd alag")
    if vsec and total and abs(vsec + pause_sec - total) > 0.5:
        problems.append(f"Spec ({total:.2f}s) aur voice_full + card chuppi "
                        f"({vsec + pause_sec:.2f}s) mein farak")
    if gate.get("unchecked"):
        problems.append(f"{gate['unchecked']} files UNCHECKED (relevance PASS nahi hui)")
    short_media = [n for n in director_notes if n.startswith("media kam")]
    problems += short_media
    lines += [f"- {p}" for p in problems] if problems else ["- Koi nahi."]
    lines += ["", f"Word timing: {word_times.get('matched', '?')}/{word_times.get('total', '?')} "
              f"shabd {word_times.get('timing_source') or 'whisper'} se "
              f"(`word_times.json`, model {word_times.get('model', '—')}); "
              f"voice_timing.json ke andaze ab sirf fallback hain.", ""]

    out = ROOT / "reports" / f"{video_id}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), "utf-8")
    return out, problems, total, vsec


MARK_A = "<!-- pipeline:start -->"
MARK_B = "<!-- pipeline:end -->"


def update_status(video_id, total, vsec, problems):
    import datetime
    import os
    run = os.environ.get("GITHUB_RUN_ID", "")
    path = ROOT / "STATUS.md"
    text = path.read_text("utf-8") if path.exists() else "# STATUS\n"
    block = [MARK_A, "", f"## Pipeline status (auto, {datetime.date.today().isoformat()})", ""]
    if run:
        block += [f"- Last pipeline run: {run} "
                  f"(github.com/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{run})", ""]
    block += [
             f"- {video_id}: spec {total:.2f} sec, voice_full "
             f"{f'{vsec:.2f}' if vsec else 'MISSING'} sec, problems: "
             f"{len(problems)}",
             f"- Report: reports/{video_id}.md"]
    for p in problems:
        block.append(f"  - {p}")
    block += ["", MARK_B]
    new = "\n".join(block)
    if MARK_A in text and MARK_B in text:
        text = re.sub(re.escape(MARK_A) + r"[\s\S]*?" + re.escape(MARK_B), new, text)
    else:
        text = text.rstrip() + "\n\n" + new + "\n"
    path.write_text(text, "utf-8")


def main():
    video_id = sys.argv[1]
    note = sys.argv[2] if len(sys.argv) > 2 else ""
    out, problems, total, vsec = build(video_id, note)
    update_status(video_id, total, vsec, problems)
    print(f"Report: {out.relative_to(ROOT)} | problems: {len(problems)}")
    for p in problems:
        print(f"  - {p}")


if __name__ == "__main__":
    main()
