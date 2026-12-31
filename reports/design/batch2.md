# Design upgrade — Batch 2 proof

Date: 2026-12-31 · branch `arena/76fae8ec-new-repo` · Sirf Batch 2 (Batch 3 shuru nahi hua).
Rule book: [`DESIGN.md`](../../DESIGN.md) §2 (approved values, jaise implement hue).

Batch 2 ke 6 items: `SourceTag`, `TermCard`, `DateLocation`, `matchDissolve`, `focusPull`, `lumaFade`
+ caption gradient fix.

---

## 1. Kya bana (file-wise)

| Item | File |
|---|---|
| Caption gradient (`#05070D`, 0 %→70 %, bottom 28 %, box nahi) | `src/design/CaptionGradient.tsx`; chaaron caption styles isi ko use karte hain |
| `SourceTag` / `TermCard` / `DateLocation` | `src/styles/text/TextStyles.tsx` (enter 0.6 s + rise 24 px, exit 0.3 s) |
| `matchDissolve` / `focusPull` / `lumaFade` | `src/styles/transitions/TransitionStyles.tsx` |
| Overlay registration + per-type transition cap | `src/engine/Engine.tsx` (`OVERLAYS`, `TRANS_MAX`) |
| Framing shift (card ke neeche subject hatao) | `src/engine/types.ts` (`Shot.crop`), `Engine.tsx` (`objectPosition`), `director.py` ka crop pass |
| Director: lumaFade slots, card pass, crop shift | `pipeline/director/director.py` (`mean_luma`, `dark_pair`, `add_card`) |
| Lint: naye rules | `pipeline/design_lint.py` (`TRANS_MAX`, `TRANS_SPECIALS`, `CARD_CLASS`, card bands, per-type 60 s) |
| Demo reel (voice ke saath) | `pipeline/design_demo.py` → `src/videos/design-demo/spec.json` |
| Hubble ke termcard ka data | `src/videos/hubble-telescope/design_overlays.json` |

**Demo reel kya hai:** 28.50 s, 11 shots, saare shots Hubble ki asli NASA/ESA footage se
(`public/videos/hubble-telescope/media/`). Awaaz = hubble ki **asli** `voice_full.wav` ke 3 tukde
(0–8 s, 54–62 s, 74–84 s) — file chhui nahi gayi, render ke waqt `voiceParts` se offset hota hai.
Captions bhi usi hisse ke asli whisper word-timing se aate hain, isliye har card apne bole gaye
shabd par hi aata hai. Chapter card ke liye 2.5 s chuppi hai (8.0–10.5 s).

---

## 2. Machine results (CI, `design` job)

```
design-demo   DESIGN PASS (1 warn)   28.50 s, 11 shots, longest 3.70 s
              cut 60% | dissolve 10% | special 3 (focusPull + lumaFade + matchDissolve)
              !! 1 highlight strip (max 2/sentence — warn only)
hubble        DESIGN PASS (3 warn)   180.53 s, 33 shots, cut 69% | dissolve 19% | dipBlack 9% | special 1
              !! 11 highlight strip (Batch 1 se legacy), 1 group 84 char, 1 row 42 char
sync          SYNC CHECK PASS        demo: 4 overlays, sab apne shabd ke saath, card ke waqt chuppi
              SYNC CHECK PASS        hubble: 180.53 s, sab overlays sync par
```

---

## 3. Item-wise report (kya, kahan, kyun, verdict)

| # | Item | Demo mein waqt | Kyun wahan | Verdict |
|---|---|---|---|---|
| 1 | `SourceTag` | 11.65–15.25 s (`SOURCE: NASA`) | narration "NASA ke mutabik … 95 minute" — factual number + repo mein recorded source | **PASS** (dark + bright dono still) |
| 2 | `TermCard` | 21.36–24.96 s (`Secondary mirror`) | narration khud term samjhaata hai: "…secondary mirror, yaani doosre aaine, se takrati hai" | **PASS** (demo) / **PARTIAL** (hubble — neeche fail #2) |
| 3 | `DateLocation` | 0.00–3.60 s (`24 April 1990`) | date bolti hai ("24 April 1990 ko…"), place nahi boli isliye place nahi | **PARTIAL** (text legible, par array ke upar — fail #3) |
| 4 | `matchDissolve` | 26.0–26.8 s | dono shots **ek hi object** (Hubble): `b15_2` → `b1_1` | **PASS** (demo-only) |
| 5 | `focusPull` | 2.6–3.2 s | **wide → detail**: `b1_1` (poora telescope) → `b9_1` (array ka close detail), blur 0→12→0 | **PASS** (demo-only) |
| 6 | `lumaFade` | 18.5–19.2 s | dono shots **dark space** (`b13_1` Andromeda lum 13.9 → `b10_2` galaxy lum 40.0 < `DARK_MAX` 50) | **PASS** (curve approximation — fail #4) |
| 7 | Caption gradient | poore demo mein | captions ke peeche, caption na ho to gradient bhi nahi | **PASS** (numeric check neeche) |

Gradient ka numeric check (bottom band, still se napa): `y=780` luma ≈ 126 → `y=1060` luma ≈ 47
(70 % `#05070D` tak). Matlab gradient asli hai, sirf dikhne mein halka hai.

**Asli video par (hubble):** `datelocation` 0.00 s, `termcard` 76.86 s, `lumaFade` shot 4 par
(21.44 s), aur `sourcetag` director ne **skip** kiya — us waqt (57.63–61.23 s) big number screen par
tha, aur rule kehta hai card + big number kabhi saath nahi.

---

## 4. Fail list (imandaari se)

1. **`matchDissolve` aur `focusPull` asli video mein ek baar bhi nahi aaye** (`matchDissolve 0,
   focusPull 0` director ke output mein). Reason: director ke paas "same object" ya
   "wide → detail" pehchaanne wala koi detector nahi hai (na shot metadata, na vision pass jo is
   run mein chalaya gaya ho). Ye condition DESIGN.md mein likhi nahi hai, isliye maine **invent nahi
   kiya** — dono sirf demo reel mein hain, jahan maine shots haath se chune. Asli fix: media index
   mein object/detail tag chahiye (naya kaam, is batch mein nahi maanga gaya).
2. **Hubble ka `TermCard` card main object ke upar aata hai.** `b9_2.jpg` (1:1 photo) mein telescope
   frame ke left-centre ko bharta hai; `crop` shift (0.2, upar khiska) ne text ko kaafi kaala aakaash
   de diya (`b2-hubble-termcard.png` mein saaf padha jaata hai), par shot ko poora saaf nahi kiya —
   **shot s15 (`b9_2.jpg`) fail hai**, `s16` ke saath bhi. Crop shift ke baad bhi text telescope ke
   body ke kinare ko chhoota hai.
3. **`DateLocation` `b1_1.jpg` par solar array ke upar hai** (`b2-hubble-datelocation.png`,
   `b2-datelocation-bright.png`). Crop shift ka asar sirf ~15 % hai kyunki photo 3:2 hai (cover ke
   liye 16:9 crop ki play chhoti hai). Text legible hai, par "kabhi main object par nahi" poora nahi.
   **Shot s0/s1 list.**
4. **`lumaFade` ek approximation hai.** DESIGN.md mein per-luminance curve nahi likha, isliye maine
   "parde" (veil) wala curve lagaya: 0 → 1 (0.55 tak), swap 0.55 par, wapas 0 (0.82 tak). Iska matlab
   beech mein ~0.3 s screen lagbhag poori kaali hoti hai — "highlights last" ka asli effect nahi,
   sirf us jaisa. Stills (`b2-lumafade-dark-1/2.png`) crossfade jaisa dikhte hain; motion mein
   andhere se guzar kar aata hai.
5. **Naya special budget Batch 1 se alag hai** — Batch 2 ne kaha "har type 60 s mein ek", Batch 1
   kehta tha "30 s mein ek special". Demo reel (28.5 s) mein teen specials hain, isliye maine lint
   mein purane specials ke liye 30 s rakha aur naye teen ke liye per-type 60 s. Cross-type gap
   (naya vs purana) kahin likha nahi tha — maine bandhan nahi lagaya. Ye decision `DESIGN.md` §2 mein
   likha hai.
6. **Card ke neeche caption wahi baat dohraata hai** (date card + "24 April 1990." caption, termcard
   + "secondary mirror…" caption). Design contract mein caption hide karne ka rule nahi hai, isliye
   maine kuch nahi badla — sirf dikha raha hoon.
7. **Caption bright footage par phir bhi kamzor hai** (Batch 1 ka fail #1 bacha hua): gradient band
   bottom 28 % (y 778–1080) hai, caption ki lines y ≈ 867–954 par baithti hain jahan gradient ki
   opacity sirf 20–40 % hai. `b2-sourcetag-bright.png`, `b2-termcard-bright.png` mein padha jaata hai,
   par bright clouds/limb par contrast kam hai.
8. **`SourceTag` ka record-source rule adhoora hai**: `SOURCES` map sirf NASA/ESA/ISRO maanta hai
   (jo repo ke credit strings mein mile). Koi doosra source ho to tag nahi aata (silently skip) —
   is batch mein aisa koi case nahi aaya, par rule sakht hai.
9. **`focusPull` ka blur stills se poora judge nahi hota** — mid-frame (`b2-focuspull-bright.png`)
   blur dikhata hai, par "swap at midpoint" ka feel video mein dekhna padega.
10. **Demo ka chapter title safe area ke bahar**: `b2-chapter-card.png` mein title ka daayan kinara
    x≈1846 px (safe limit 1800). Batch 1 ka element hai, is batch mein nahi chhua.

---

## 5. Kya main check nahi kar paaya

- Sandbox mein Chrome/ffmpeg nahi hai → **video khud play nahi kar paaya**. Proof: 11 render stills
  (1920×1080), `design_lint` + `check_sync` (dono PASS), aur spec/sync JSON ka hisaab. Motion ka
  feel (blur ka ramp, lumaFade ki speed) aap video dekh kar confirm karein:
  `reports/design/batch2-demo.mp4` (960×540, awaaz ke saath).
- "Subject card ke neeche aa raha hai ya nahi" ka faisla maine **aankhon se** kiya (stills par), koi
  automatic detector nahi hai.

---

## 6. Kuch chhua nahi gaya

```
git diff --stat origin/main -- src/videos/hubble-telescope/script.json \
    src/videos/hubble-telescope/voice public/videos   # khali
```

Script, voice aur media files bilkul wahi hain. Koi emoji/icon/glow/neon/spring/bounce nahi, caption
ka font/colour nahi badla, koi naya style/effect add nahi hua.
