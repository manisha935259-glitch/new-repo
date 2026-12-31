# Design upgrade — Batch 2.1 (approved fixes)

Date: 2026-12-31 · branch `arena/76fae8ec-new-repo` · latest main (`3a8f75d`, PR #9 merged) se.
Sirf woh 4 fixes jo user ne bole — kuch aur nahi. Batch 3 shuru nahi hui.

---

## 1. Kya badla (file-wise)

| Fix | Kahan | Kaise |
|---|---|---|
| 1. `TermCard` / `DateLocation` main object ko na chhue — pehle **right side (mirror)**, dono taraf object ho to **card hi nahi** | `src/styles/text/TextStyles.tsx` (`side` prop), naya `pipeline/design_frame.py`, `pipeline/director/director.py`, `pipeline/design_demo.py`, `pipeline/design_lint.py` | card ke asli text rows ka edge-energy naapa jaata hai; left saaf nahi → right (wahi offsets, mirror); dono par object → card drop. Batch 2 ka "crop shift" hata diya (uski jagah side rule) |
| 2. Card ke waqt caption rahe, accent hata | `src/engine/Engine.tsx` | `termcard` + `datelocation` `ACCENT_OVERLAYS` mein — caption `quiet` (accent band, accent rang, highlight strip nahi; text poora) |
| 3. `lumaFade` ka pura kaala ≤ 0.1 s | `src/styles/transitions/TransitionStyles.tsx` | plateau 0.46 → 0.54 progress = **0.056 s**; `design_lint` isse number se check karta hai |
| 4. `matchDissolve` / `focusPull` ke detector nahi | — | kuch nahi badla; director dono allocate nahi karta (`matchDissolve 0, focusPull 0`) |

CI plumbing (design ka hissa nahi): dono jobs ek hi branch par commit karte hain, isliye push race par
Commit step 3 baar try karta hai (`pipeline.yml`).

---

## 2. Machine results (CI run 52948792022 — dono jobs **success**)

```
design job   Type check, Demo spec, Design lint (demo), Sync check (demo + hubble),
             Design lint (hubble), Render demo, Stills, Publish  ->  sab success
pipeline job Checks -> Voice -> Media -> Director -> Preview, Commit -> success

design-demo  DESIGN PASS (1 warn)   28.50 s · cut 60% | dissolve 10% | special 3
             datelocation @0.00s side left — object saaf
             termcard     @21.36s side right — object saaf
             lumaFade pura kaala 0.056s (limit 0.10s)
hubble       DESIGN PASS (3 warn)   180.53 s (11 highlight strip, 1 group 84 char, 1 row 42 char — legacy)
sync         SYNC CHECK PASS (demo) + SYNC CHECK PASS (hubble)
```

---

## 3. Fix-wise verdict

| # | Fix | Proof | Verdict |
|---|---|---|---|
| 1a | `b1_1.jpg` par DateLocation object ko chhoota tha | `b21-hubble-b1_1-no-datecard.png` — asli video, card **hai hi nahi** | **PASS** |
| 1b | `b9_2.jpg` par TermCard object ko chhoota tha | `b21-termcard-b9_2-right.png` — asli `b9_2` footage, card **right side** (mirror), telescope ko nahi chhoota | **PASS** (demo mein) |
| 1c | Aage ka shot saaf na ho to clip | termcard 80.46 s → 79.98 s (3.12 s, min 3 s se upar) — director note | **PASS** |
| 2 | Card ke waqt caption accent | `b21-datelocation-b5_3-left.png` (caption safed, koi accent dash nahi), `b21-termcard-b9_2-right.png` | **PASS** |
| 3 | `lumaFade` kaala ≤ 0.1 s | 0.056 s (lint number) · `b21-lumafade-dark.png` | **PASS** |
| 4 | matchDissolve / focusPull unused | director output: `matchDissolve 0, focusPull 0` | **PASS** |

---

## 4. Fail / limitation (imandaari se)

1. **Asli video (`hubble-telescope`) mein ab koi card nahi hai.** CI ka media schedule (ffmpeg se
   video probe hota hai, jo sandbox mein nahi tha) cards ko `b8_2` / `b9_1` / `b1_1` par le jaata hai —
   aur un shots mein `b1_1` ki tarah dono side busy hai, isliye naya rule card drop kar deta hai.
   Screen par: `b21-hubble-77s-no-termcard.png` (narration ke waqt card nahi). Ye rule ke hisaab se
   sahi hai, par asli video mein TermCard/DateLocation ab dikhte hi nahi — agar aap chahte hain ki
   card rahe, to director ko card ke waqt "saaf" shot chunne dena padega (naya kaam, is batch mein
   nahi maanga gaya).
2. **Framing check semantic nahi hai**: edge-energy threshold (2.0) se "object" pakda jaata hai.
   Subject sahi pakda gaya (b9_2 left busy/right saaf, b1_1 dono busy), par ye vision/detector nahi.
3. **TermCard ka meaning line `b9_2` par Earth limb (bright band) ko chhoota hai** — object nahi, par
   contrast kam (`b21-termcard-b9_2-right.png`).
4. **`b10_2` par card nahi chalta** (dono side busy) → termcard 3.6 s → 3.12 s.
5. Batch 2 ke purane fails wahi hain (caption bright footage par kamzor, card ke neeche caption wahi
   baat dohraata hai, chapter title safe area ke kinare) — is batch mein unhe chhua nahi gaya.

---

## 5. Files

- Demo (awaaz ke saath): `reports/design/batch2-1-demo.mp4`
- Stills: `reports/design/b21-*.png` — demo: datelocation (`b5_3`, left), termcard (`b9_2`, right),
  sourcetag (dark + bright), focuspull, lumafade, chapter card; asli video: `b1_1` (card nahi),
  77 s (termcard nahi)
- Lint/sync logs: `reports/design/*-lint.txt`, `reports/design/*-sync.txt`

Script / voice / media files nahi chhue (`git diff origin/main -- …` khali). Koi naya style/effect,
emoji, icon, glow, neon, spring, bounce nahi; caption font/colour wahi.
