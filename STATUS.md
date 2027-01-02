# STATUS

Date: 2026-12-30

## What is done

- Stage 1 (media quality gate): `pipeline/media/gate.py` + `scout.py` + `preflight.py`.
  Rejects logo, title card, poster, chart, illustration, art concept, animation, AI image,
  duplicate, photo under 1600 px, video under 1280 px, burned-in text (OCR on 5 frames per
  video, 1 frame per photo), log/control-room/reception photos, and files whose title does not
  match the beat's own keywords. Proof beats (visual.title_must present) accept only
  NASA / ESA / ESA-Hubble official media; mood beats also accept Pixabay. Every file keeps
  source URL, credit and license in `media_index.json`. Rejected files are written to
  `media_rejects.json` and never used again. Gemini vision relevance uses the existing
  GEMINI_KEY; when the key is quota-limited the file is marked UNCHECKED, never PASS.
- Stage 2 (on-screen rules): `director.py` gives every big number a short Hinglish label taken
  from its own script sentence; no label means no number overlay. Shot length is capped at
  7.5 sec including the transition overlap. `Engine.tsx` draws a solid #05070D background
  behind chapter cards and hides captions while a chapter card is on screen.
- Stage 3 (fix hubble): media re-gated and replaced, Director run with beats=15 produced
  31 shots, max shot 6.89 sec, 7 overlays, 45 media files across all 15 beats.
  Full 1080p preview rendered successfully.
- Stage 4 (one automatic pipeline): `.github/workflows/pipeline.yml` runs checks -> media ->
  voice -> director -> preview for all beats when `src/videos/*/script.json` is added, writes
  `reports/<id>.md`, updates this file, renders previews at half size by default and 1080p only
  through the manual `resolution=final1080` input. Voice keeps its cache and resumes on the
  daily cron without ever regenerating a finished beat.

## What is pending

- Gemini vision relevance: every media file is currently UNCHECKED because the GEMINI_KEY free
  quota returns HTTP 429 / ReadTimeout. Files stay UNCHECKED, never PASS. Re-running the
  pipeline after the quota resets fills verdicts into `src/videos/<id>/vision_cache.json`
  without re-downloading media.
- Nothing else is pending: the pipeline has run end to end on main (see Last run IDs).

## Last run IDs

- Media (quality gate): 52726629383 - success, 2026-12-30, 45 files, 0 empty beats
- Director (beats=15): 52729495400 - success, 2026-12-30, 31 shots, 173.03 sec
- Preview (video, 1080p): 52729994567 - success, artifact `preview-video-hubble-telescope`,
  160203182 bytes, 2026-12-30T10:34:43Z
- Pipeline (first on main): 52732313602 - success, 7m40s
- Pipeline (after commit fix): 52733764788 - success, 7m6s, half-size preview artifact
  `pipeline-previews-1` 63699981 bytes, committed reports + STATUS + proof stills

## Known problems

- Media relevance is UNCHECKED for all 45 files (vision quota). Wrong-subject risk remains for
  files whose title matches the beat keywords but whose picture does not, for example beat 2
  (Hubble astrophysics images instead of first-light images) and beat 12 (KENNEDY SPACE CENTER
  ground photos instead of in-orbit servicing).
- Beat 4 and beat 15 videos/images come from NASA only; ESA search is limited to Wikimedia
  Commons files credited ESA/Hubble because ESA has no public JSON API in this pipeline.
- `script.txt` (16 beats) and `script.json` (15 beats) are still different versions. Neither was
  edited (locked).
- Voice timing stays estimated (`voice_timing.json` has estimated=true); captions are timed from
  the script, not measured from the audio.

<!-- pipeline:start -->

## Pipeline status (auto, 2027-01-02)

- Last pipeline run: 53279934413 (github.com/manisha935259-glitch/new-repo/actions/runs/53279934413)

- hubble-telescope: spec 248.30 sec, voice_full 240.79 sec, problems: 13
- Report: reports/hubble-telescope.md
  - Repeat hui media: videos/hubble-telescope/media/b10_2.jpg, videos/hubble-telescope/media/b11_1.jpg, videos/hubble-telescope/media/b11_2.jpg, videos/hubble-telescope/media/b12_1.jpg, videos/hubble-telescope/media/b12_2.jpg, videos/hubble-telescope/media/b12_3.jpg, videos/hubble-telescope/media/b13_1.jpg, videos/hubble-telescope/media/b13_2.jpg, videos/hubble-telescope/media/b14_1.jpg, videos/hubble-telescope/media/b14_2.jpg, videos/hubble-telescope/media/b15_1.jpg, videos/hubble-telescope/media/b15_2.jpg
  - 31 files UNCHECKED (relevance PASS nahi hui)
  - media kam — beat 1: 3 media shot chahiye, sirf 2 distinct file (b1_1.jpg, b1_2.jpg) — repeat hoga
  - media kam — beat 3: 2 media shot chahiye, sirf 1 distinct file (b3_1.jpg) — repeat hoga
  - media kam — beat 4: 3 media shot chahiye, sirf 2 distinct file (b4_1.mp4, b4_2.mp4) — repeat hoga
  - media kam — beat 6: 2 media shot chahiye, sirf 1 distinct file (b6_1.jpg) — repeat hoga
  - media kam — beat 7: 3 media shot chahiye, sirf 2 distinct file (b7_1.jpg, b7_2.jpg) — repeat hoga
  - media kam — beat 9: 4 media shot chahiye, sirf 2 distinct file (b9_1.jpg, b9_2.jpg) — repeat hoga
  - media kam — beat 10: 3 media shot chahiye, sirf 2 distinct file (b10_1.jpg, b10_2.jpg) — repeat hoga
  - media kam — beat 11: 3 media shot chahiye, sirf 2 distinct file (b11_1.jpg, b11_2.jpg) — repeat hoga
  - media kam — beat 13: 3 media shot chahiye, sirf 2 distinct file (b13_1.jpg, b13_2.jpg) — repeat hoga
  - media kam — beat 14: 3 media shot chahiye, sirf 2 distinct file (b14_1.jpg, b14_2.jpg) — repeat hoga
  - media kam — beat 15: 3 media shot chahiye, sirf 2 distinct file (b15_1.jpg, b15_2.jpg) — repeat hoga

<!-- pipeline:end -->
