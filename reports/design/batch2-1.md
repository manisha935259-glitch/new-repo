# Design upgrade — Batch 2.1 (approved fixes)

Date: 2026-12-31 · branch `arena/76fae8ec-new-repo` · main se (`3a8f75d`, PR #9 merged).
Sirf 4 fixes jo user ne bole — kuch aur nahi chhua. Batch 3 shuru nahi hui.

---

## 1. Kya badla (file-wise)

| Fix | Kahan | Kaise |
|---|---|---|
| 1. TermCard / DateLocation main object ko na chhue (pehle right side mirror, phir card hi nahi) | `src/styles/text/TextStyles.tsx` (`side`), `pipeline/design_frame.py` (naya), `pipeline/director/director.py`, `pipeline/design_demo.py`, `pipeline/design_lint.py` | band ka edge-energy naapa jaata hai; left saaf nahi to right (wahi offsets, mirror); dono par object ho to card drop. Purana "crop shift" hata diya (uski jagah side rule aaya) |
| 2. Card ke waqt caption rahe, accent hata | `src/engine/Engine.tsx` | `termcard` + `datelocation` `ACCENT_OVERLAYS` mein — caption `quiet` ho jaata hai (accent band, accent rang, highlight strip nahi; text poora rehta hai) |
| 3. lumaFade ka pura kaala ≤ 0.1 s | `src/styles/transitions/TransitionStyles.tsx` | plateau 0.46 → 0.54 progress = **0.056 s** (0.7 s transition mein); lint isse ginta hai |
| 4. matchDissolve / focusPull ke detector nahi | — | kuch nahi badla; director unhe aaj bhi allocate nahi karta (`matchDissolve 0, focusPull 0`) |

Demo reel ka layout bhi isi liye badla: date card ab `b5_3` (khaali aakaash) par, term card `b9_2` par **right side** — taaki dono items asli footage par object ko na chhuein.

---

## 2. Machine results (CI, `design` job — PASS)

```
design-demo   DESIGN PASS (1 warn)   28.50 s, 11 shots, cut 60% | dissolve 10% | special 3
              datelocation @0.00s side left — object saaf
              termcard     @21.36s side right — object saaf
              lumaFade pura kaala 0.056s (limit 0.10s)
hubble        DESIGN PASS (3 warn)   cut 69% | dissolve 19% | dipBlack 9% | special 1
              termcard @76.86s side right — object saaf
              lumaFade pura kaala 0.056s
              !! 11 highlight strip, 1 group 84 char, 1 row 42 char (Batch 1 se legacy)
sync          SYNC CHECK PASS (demo) + SYNC CHECK PASS (hubble)
```

Director ke notes (hubble):

```
Batch2.1 datelocation (0.00s): us shot par object hai (b1_1.jpg) aur right side mein bhi — card nahi dikhega
Batch2.1 termcard: 80.46s -> 79.98s (aage ka shot saaf nahi)
Batch2.1 termcard (76.86s): side right, object ko nahi chhoota
```

---

## 3. Fix-wise verdict

| # | Fix | Proof | Verdict |
|---|---|---|---|
| 1a | DateLocation `b1_1.jpg` par object | `b21-hubble-b1_1-no-datecard.png` — card **hai hi nahi**, sirf caption | **PASS** (card drop hua) |
| 1b | TermCard `b9_2.jpg` par object | `b21-hubble-b9_2-termcard.png`, `b21-termcard-b9_2-right.png` — card **right side**, black sky par, telescope ko nahi chhoota | **PASS** |
| 1c | TermCard ka aage ka shot (`b10_2.jpg`) | card 80.46 s → 79.98 s clip hua (3.12 s, min 3 s se upar) | **PASS** |
| 2 | Card ke waqt caption accent | dono stills mein caption poora hai, accent dash/rang **nahi** (date card ke saath "24 April 1990." safed, termcard ke saath "secondary" bold-safed) | **PASS** |
| 3 | lumaFade kaala ≤ 0.1 s | 0.056 s (num) — `b21-lumafade-dark.png` | **PASS** |
| 4 | matchDissolve/focusPull unused | director notes: `matchDissolve 0, focusPull 0` (demo mein hi hain) | **PASS** (jaisa maanga) |

---

## 4. Fail / limitation (imandaari se)

1. **Framing check pixel-based hai, semantic nahi.** "Main object" ko edge-energy se pehchanta hai
   (threshold 2.0, card ke asli text rows par napa). Isse subject sahi pakda gaya (b9_2 left busy,
   b1_1 dono taraf busy), par ye asli vision/detector nahi hai. Threshold `pipeline/design_frame.py`
   mein ek jagah rakha hai.
2. **TermCard ka meaning line `b9_2` par Earth limb (bright band) ko chhoota hai** — object nahi,
   par contrast kam. `b21-termcard-b9_2-right.png` mein saaf dikhta hai. Rule sirf "main object"
   ke baare mein tha, isliye luminance ki nayi shart nahi daali.
3. **`b10_2` par card nahi chalta** (dono side busy) — isliye termcard 3.12 s ka hua (3.6 s ki jagah).
   Rule ke hisaab se sahi, par screen par thoda kam waqt.
4. **Video/brightness wale shots par framing naap mehnga hai** — har card ke liye 1-2 frame padhna
   padta hai (director + lint dono mein). Video shot ho to ffmpeg se frame nikaalta hai; ffmpeg na ho
   to lint warn deta hai (fail nahi).
5. **Batch 2 ke purane fails wahi hain** (caption bright footage par kamzor, card ke neeche caption
   wahi baat dohraata hai, chapter title safe area ke kinare) — is batch mein unhe chhua nahi gaya.

---

## 5. Files

- Demo (awaaz ke saath): `reports/design/batch2-1-demo.mp4`
- Stills: `reports/design/b21-*.png` (7 demo + 2 asli video: `b9_2` card right, `b1_1` card nahi)
- Lint/sync logs: `reports/design/*-lint.txt`, `reports/design/*-sync.txt`

Script / voice / media files nahi chhue (`git diff origin/main -- …` khali). Koi naya style/effect,
emoji, icon, glow, neon, spring, bounce nahi; caption font/colour nahi badla.
