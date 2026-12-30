# STATUS

Date: 2026-12-30

## What is done

- Director workflow run on main with video_id=hubble-telescope, beats=15 succeeded. Run ID 52691691645, created 2026-12-30T06:04:50Z, updated 2026-12-30T06:06:08Z, conclusion success. Commit on main: 817caa8 Director: hubble-telescope (spec.json updated).
- Preview workflow run on main with id=video-hubble-telescope, mode=video succeeded. Run ID 52691894822, created 2026-12-30T06:06:18Z, updated 2026-12-30T06:18:53Z, conclusion success. Duration 12m26s. Artifact: preview-video-hubble-telescope, 206618571 bytes, created 2026-12-30T06:18:49Z, expired=false.
- spec.json on main (after Director): 15 beats in script.json, 30 shots in spec.json, 7 overlays, 490 caption words. Total duration by Engine layout: 5191 frames = 173.033 sec. Sum of shot dur values: 180.03 sec (includes 14 x 0.5 sec transition overlaps). voice_full.wav duration: 173.03 sec. Spec total matches voice_full.wav.
- Caption text matches script.json narration for all 15 beats. Script words 490, caption words 490, mismatches 0.
- Shots per beat: beat 1: 2, beat 2: 2, beat 3: 2, beat 4: 1, beat 5: 3, beat 6: 2, beat 7: 2, beat 8: 2, beat 9: 2, beat 10: 2, beat 11: 2, beat 12: 2, beat 13: 2, beat 14: 2, beat 15: 2. No placeholder shots. No reused media files (30 unique files for 30 shots).

## What is pending

- UNKNOWN. No further steps were requested in this task. Status beyond the render above was not verified.

## Last run IDs

- Director: 52691691645 (success, 2026-12-30T06:04:50Z)
- Preview: 52691894822 (success, 2026-12-30T06:06:18Z)
- Artifact: preview-video-hubble-telescope (206618571 bytes, 2026-12-30T06:18:49Z)

## Known problems

- Shot s24 (videos/hubble-telescope/media/b12_3.jpg, beat 12) duration 7.89 sec is longer than 7.5 sec. All other shots are 4.24-7.39 sec.
- Beat 4 has only 1 shot (s7, b4_1.mp4). All other beats have 2 shots except beat 5 with 3 shots. Reason: media_index has only 1 file for beat 4 (b4_1.mp4) and 2 files for beat 15. This is a fact from media_index.json, not changed in this task.
- No gaps found. Solo coverage is continuous from 0.00 to 173.03 sec with 0.5 sec transition windows at each beat change (14 transitions). No reused media files.
- Caption words match script.json exactly (0 mismatches). Caption timings are estimated by director words_for(), not measured from audio. voice_timing.json entries have estimated=true.
- Media titles for some beats do not match beat text (for example beat 5 b5_2.jpg is cotton field photo, beat 10 b10_2.jpg is art concept). This was not changed in this task.
- script.txt (16 beats) and script.json (15 beats) are different versions. This was not changed in this task.
