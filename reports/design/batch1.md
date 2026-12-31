# Design upgrade — Batch 1 proof

Date: 2026-12-31 · branch `arena/76fae8ec-new-repo` · Step 0 + Batch 1 only.

Rule book: [`DESIGN.md`](../../DESIGN.md) (Step 0). Batch 2/3/4 abhi **shuru nahi** hue —
`APPROVED` ka intezaar hai.

---

## 1. Kya bana

| Cheez | File |
|---|---|
| Design contract (look, batches, proof protocol, enforcement map) | `DESIGN.md` |
| Transition budget (cut 70 / dissolve 20 / dipBlack sirf chapter par / special 30 s mein ek) | `pipeline/director/director.py` (`plan_transitions`, `card_marks`) |
| Camera clamp 1.08 + linear + alternate | `src/engine/Engine.tsx`, `src/styles/camera/CameraStyles.tsx`, `src/engine/types.ts` |
| Caption: ek vaakya = ek caption, max 2 rows x 42 char, widow balance, max 2 highlight, `quiet` | `src/styles/captions/CaptionStyles.tsx`, `src/engine/Engine.tsx` |
| Machine gate | `pipeline/design_lint.py` (naya) + `pipeline.yml` ka `design` job |
| Demo composition (26 s) | `src/videos/design-demo/spec.json`, registered as `<video-design-demo>` |
| Chapter title rule (script) | `pipeline/script/SCRIPT_RULES.md` §3 + `check_script.py` warning |

Demo = 13 shots, 26.00 s, 960x540 render, do "chapter" (dipBlack + card beech mein),
NASA/ESA footage hi (koi naya media nahi).

---

## 2. Machine results

```
design-demo   DESIGN PASS (0 warn)   cut 67% | dissolve 17% | dipBlack 8% | special 1
              13 shots, longest 2.40 s, 8 caption groups, 0 row > 42 char
hubble        DESIGN PASS (3 warn)   cut 69% | dissolve 19% | dipBlack 9% | special 1
              33 shots, longest 6.90 s, 60 caption groups
              !! 11 highlight strip honge (script 2 se zyada mark karta hai)
              !! 1 caption group 2 rows mein nahi samayi (84 char se lamba)
              !! 1 caption row 42 chars se lambi
sync          SYNC CHECK PASS        video 180.53 s, har overlay apne shabd ke saath
              card ke waqt 3 x 2.5 s chuppi (render ki awaaz se bhi check)
```

`design_lint.py` Engine ke timeline par tolta hai (transition ka overlap bhi count hota hai),
isliye spec aur render ek hi hisaab par chalte hain.

---

## 3. Proof files

- Video: `reports/design/batch1-demo.mp4` (960x540, 26 s)
- Stills (1920x1080): `still-bright-hubble.png`, `still-bright-kicker-quiet-caption.png`,
  `still-dark-earth-limb.png`, `still-dark-necklace.png`, `still-bright-highlight.png`,
  `still-dark-moon-earth.png` + bonus `still-chapter-card-dip.png` (dipBlack + card)
- Real video ke stills: `reports/stills/hubble-telescope-*.png` (chapter 1-3, 4 numbers, kicker,
  frame stills) — 33 shots ke spec par bane.

---

## 4. Har frame khud dekha — kya theek hai

- **Chapter card** (bonus still): "CHAPTER 2" accent letterspaced caps + 2 px accent rule +
  DM Serif title. Koi caption nahi, koi doosra element nahi. Saaf.
- **Kicker** (top-left, 1 line): accent bar + label `SAFE` ke andar, right edge se takraata nahi.
  Pehle roadmap ke teen titles ek hi kicker mein thay (2 line, frame ke kinare tak) — ab
  `short_label()` pehla item leta hai.
- **Caption quiet**: jab kicker ya bignumber screen par hai, caption ka accent band band ho jaata hai
  (`still-bright-kicker-quiet-caption.png`).
- **2 rows + balance**: "Graphics shaant, sirf / zaroori baat screen par." — koi widow nahi,
  koi shabd nahi gira, dono rows 42 char ke andar.
- **Highlight**: "13" (accent, numbers font) + "billion" (bold + accent underline) — naam/number/key
  term hi, 2 se zyada nahi.
- **bignumber**: "13" ke neeche label, number repeat nahi, ~40 px.
- **Transitions** (mp4 se decode kiye gaye frames): dissolve = cross-fade (koi double-image
  artifact nahi), push = naya shot right se aata hai, dipBlack + card = screen kaala, card fade-in.
- **Camera**: 1.00–1.08, linear, alternate; video clips static.

---

## 5. Fail list (imandaari se)

1. **Caption bright/busy footage par subject ke upar aata hai.** `still-bright-highlight.png` mein
   caption astronaut ke pair aur telescope ke body par hai; `still-bright-hubble.png` mein bright
   metal par. Scrim 0.5 padhne layak hai par "text kabhi main subject par nahi" rule poora nahi
   hota. Batch 2 mein plate / per-shot caption band chahiye (naya style) ya scrim ki value badalni
   padegi — abhi maine value nahi chhedi.
2. **Credit tag bright busy frame par kam dikhta hai** (`IMAGE: NASA/GSFC` nebula par). Existing
   style hai; Batch 2 ka `SourceTag` isko theek karega.
3. **Ek caption mein accent 3 jagah**: accent rule + 2 highlighted shabd. Technically ek hi element
   (caption) hai, par accent marks 3 hain. Batch 2 mein faisla: rule hataayein ya highlight 1 karein.
4. **Hubble ke 11 highlight strip ho rahe hain** — script ek sentence mein 2 se zyada shabd mark
   karta hai. Engine/machine rule lagata hai, par asli fix script ke markup mein hai (script main
   nahi chhed sakta).
5. **Hubble ka 1 caption group 84 char se lamba** → uski ek row 42 char se lambi hai (43-45).
   Rule ka ek warn-level exception.
6. **Chapter-title rule ka asli script par asar nahi**: `check_script.py` ab WARN deta hai —
   c1 71 %, c2 50 %, c3 0 % overlap (pehla beat chapter title bolta hi nahi). Script user ke paas
   hai, isliye sirf warning hai; render ke liye kuch nahi badla.
7. **Push transition ka hard vertical edge** sabse kam "calm" cheez lagti hai (still se decode kiya
   frame dekh kar). Rule ke andar hai (30 s mein ek), par Batch 2 mein `matchDissolve` aane par push
   aur kam karna chahiye.
8. **Masks / slides / sequences engine se juda nahi hai** — Spotlight, SplitReveal, SplitScreen,
   ParallaxSlide, TimelineBar, ProgressRing abhi sirf style previews hain (shot-level plumbing
   Batch 3 ke scene system ke saath). DESIGN.md §1.3–1.5 mein likha hai; is batch mein inka
   pipeline use zero hai.
9. **Chapter card label thoda off-center** hai title ke muqable (letterspacing ka trailing space) —
   cosmetic, Batch 2 mein 1 line ka fix.

## 6. Jo main check nahi kar paaya

- Sandbox mein ffmpeg/Chrome nahi hai, isliye **video khud play nahi kar paaya**. Proof:
  (a) 7 render stills, (b) mp4 se PyAV/`av` se decode kiye 6 frames (3 transition frames + 3 caption
  frames), (c) `design_lint` + `check_sync` machine gate. Motion ka feel (speed/easing) stills se
  pura judge nahi hota — aap video dekh kar bataayein.

---

## 7. Kuch chhua nahi gaya

```
git diff --stat origin/main -- src/videos/hubble-telescope/script.json public/videos   # khali
```

- Script, voice, media files: **zero change**.
- Chapter pause + `check_sync.py`: PASS (dono, pehle aur render ki asli awaaz par).
- Koi paid service nahi.

---

## 8. Batch 2 ke liye pending (approval ke baad)

`SourceTag`, `TermCard`, `DateLocation`, `matchDissolve` (0.8 s), `focusPull` (0.6 s),
`lumaFade` (0.7 s) + fail list ke item 1–4, 7, 9.
