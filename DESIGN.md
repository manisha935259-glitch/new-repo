# DESIGN.md — new-repo design system rules

Ye file repo ka design contract hai. **Har future task (kisi bhi agent ya insaan ka) isko
follow karega.** Kuch bhi isse takraata ho to task fail hai, chahe wo kitna hi sundar lage.

Owner rule: batches mein kaam hota hai. Ek batch ka proof approve hone ke baad hi agla batch.

---

## 0. Look (non-negotiable)

Calm premium science documentary. **Footage hero hai; graphics quiet aur precise hain.**

- Sirf maujooda tokens use honge: `COLORS`, `FONTS`, `EASE`, `TIMING`, `SAFE` (`src/design/tokens.ts`).
  Naye token, naya color, naya font family banane ki ijazat nahi.
- 1920x1080, 30 fps, `VIDEO` token se.
- Accent `#E8B76A` — **screen par ek hi accent element** (ek 2 px rule, ya ek accent shabd, ya ek accent number — ek se zyada nahi).
- Lines 2 px. Spacing 8 px grid par (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 120, 160, 240).
- Ek screen par zyada se zyada **1 headline + 1 support line**, plus captions. Teen text layers kabhi nahi.
- Text kabhi main subject ya captions par nahi. Text `SAFE` zone (x 120, y 80) ke andar.
- Enter: fade + 24 px rise, **0.6 s, `EASE.out`**. Exit: fade **0.3 s**. Ye fixed hai (`TIMING.base`, `TIMING.fast`).
- Mana hai: spring, bounce, overshoot, glow, neon, emoji, icons, clip art, thick outline, rainbow gradient,
  lens-flare-style sparkle, "AI slop" gradients, 3D bevel, drop shadow ke bina text.

### 0.1 Readability gate (har frame)
- Phone par (6" screen) text padhna chahiye: caption >= 46 px @1080p, support line >= 30 px, headline >= 52 px.
- Koi overlap nahi: headline / support / captions / credit / overlay kabhi ek doosre par nahi.
- Kuch clip ya crop nahi: text `SAFE` ke andar, aur line apni max width mein.
- Contrast: bright footage par scrim (`Scrim` style) ya dark plate; dark footage par plain light text.
- Kuch bhi cartoon jaisa nahi (toon shading, hand-drawn arrows, mascots, thick cartoon strokes).

---

## 1. Batch 1 — USE EXISTING APPROVED STYLES (approved)

Sirf maujooda styles (`src/styles/*`) ka istemaal, naye styles nahi.

### 1.1 Transitions (`src/styles/transitions/TransitionStyles.tsx`)
- **cut 70%**, **dissolve 20%** — in dono ka hissa unn boundaries par jahan na chapter badalta hai
  na special lagta hai. Tolerance: cut 60–80%, dissolve 10–30% (chhote videos mein ±1 boundary).
- **dipBlack sirf chapter ke beech** (naya chapter shuru hone wali boundary par). Kabhi shot ke beech nahi.
- **Special (push, zoomThrough, softWipe) 30 s mein ek se zyada nahi**, aur wahi special do baar lagataar nahi.
  Cycle: push -> zoomThrough -> softWipe.
- Mana (pipeline mein): `flash`, `whip`, `blurDissolve`, `lightLeak`. Ye sirf style-preview mein rehte hain.
- Duration: 0.5 s (Batch 1). Lambi durations Batch 2 ke naye transitions ke liye.

### 1.2 Camera (`src/styles/camera/CameraStyles.tsx`)
- Scale **1.00 se 1.08 max**. Koi 1.08 se zyada zoom nahi (engine clamp karta hai).
- **Linear aur slow** — camera move `EASE.smooth` nahi, linear chalega.
- **Alternate**: push-in, pull-out, pan, phir wahi cycle. Kabhi do lagataar same type nahi.
- Video clips `static` rehte hain (footage khud hilta hai).

### 1.3 Masks (`src/styles/masks/MaskStyles.tsx`)
- `Spotlight` **sirf** tab jab narration kisi naam wali cheez ki taraf ishara kare.
- `SplitReveal` **sirf** before/after ke liye.
- Baaki masks (IrisReveal, RoundedReveal, TextMask, LayerPeek) pipeline mein nahi.
- Jab zaroorat nahi, mask nahi. (Batch 1 tak engine mein shot-level mask plumbing nahi hai;
  masks sirf pre-approved style previews mein. Batch 3 scene system ke saath aayega.)

### 1.4 Slides (`src/styles/slides/SlideStyles.tsx`)
- `SplitScreen` sirf comparison ke liye (do cheezein, aamne-saamne).
- `ParallaxSlide` ek chapter mein ek se zyada nahi.
- Baaki slides (Carousel, StackSlide, SlideBehind, SlideIn) pipeline mein nahi.

### 1.5 Sequences (`src/styles/sequences/SequenceStyles.tsx`)
- `TimelineBar` **tareekhon** ke liye.
- `ProgressRing` **percentage** ke liye.
- `VList`/`RouteDraw`/`RoadmapStrip`/`HScroll` sirf jab narration list ya raasta maange.

### 1.6 Kabhi bhi lagao, jab narration maange
Mask, slide ya sequence **sirf tab** jab narration us cheez ko samjha raha ho.
Decorative use = fail. Har use ka ek `need` (narration ki line) hona chahiye.

### 1.7 Captions (`src/styles/captions/CaptionStyles.tsx`)
- Ek caption = **ek poora vaakya** (`. ! ?` par group band; bahut lamba vaakya 80 char / 12 shabd par
  tootta hai). Aadha vaakya ya akela shabd ("par.") apni line par nahi aata.
- Max **2 lines**, **42 characters** per line (`splitRows` wrap karta hai; 2 rows mein na samaye to
  rows barabar baanti jaati hain, shabd girte nahi).
- Highlight sirf teen cheezon par: **naam, number, key term**. Ek sentence mein **max 2 highlight**.
  (`limitHighlights()` engine mein lagta hai.)
- Caption ka accent element tab band (`quiet`): jab screen par koi doosra accent element ho
  (number, accent rule wala overlay). Ek screen = ek accent.

---

## 2. Batch 2 — NEW TEXT AND TRANSITIONS (pending approval)

Sirf ye naye items, aur kuch nahi:

| item | spec |
|---|---|
| `SourceTag` | IBM Plex Mono 24 px, `COLORS.soft`, bottom-left, `SAFE` ke andar |
| `TermCard` | term DM Serif Display 64 px, meaning Inter 30 px, left side, 2 px accent rule |
| `DateLocation` | Space Grotesk date 72 px, Inter place 28 px |
| `matchDissolve` | 0.8 s — do shots ko position match karke milaata hai |
| `focusPull` | blur 0 -> 12 -> 0 px, 0.6 s |
| `lumaFade` | 0.7 s — luminance ke saath fade |

Rules: naye items bhi wahi look/readability gate follow karenge (ek accent, 0.6 s enter, 0.3 s exit).
Batch 2 add karte waqt transition budget wahi rahega (cut 70 / dissolve 20 / dip chapter par / special
30 s mein ek) — `matchDissolve` special ki tarah count hoga, aur `focusPull`/`lumaFade` dissolve ki jagah.

---

## 3. Batch 3 — SCENE SYSTEM (pending approval)

- **Data-driven scene types**: `orbit`, `light path`, `scale comparison`, `object cutaway`, `timeline`, `map`.
  Labels, numbers aur camera path ** JSON se** aayenge; koi topic-specific hardcode nahi.
- 3D: `three.js` via `@remotion/three`. Sirf **official NASA 3D models**, source `media_index.json` jaisi
  file mein record hoga (URL + license). Model low-poly ya toy jaisa lage to **real footage** use hoga.
- Lighting: ek sun key light, soft fill, black space, physically based materials, slow camera. Toon shading mana.
- Scene sirf tab jab narration process, size, raasta ya structure samjha raha ho — aur facts verified hon.
- Ek scene type ek video mein **max 2 baar**.
- Tools allowed: three.js, GSAP (seek-driven), MapLibre, Manim, `ffmpeg loudnorm`. Iske alawa kuch nahi.
- Koi paid service nahi. No API key beyond jo pehle se hain.

### 3C. Scene integration (Batch 4 task)

- Scene `src/videos/<id>/scenes.json` se aati hai: `beat`, `sentences` (wahi vaakya jo use
  samjhata hai), `min_sec`, NASA `sources`, aur authored `scene` block. Koi scene code mein
  hardcode nahi.
- Scene **sirf apne vaakya par** chalti hai: pehle shabd se 0.2 s pehle shuru, aakhri shabd ke
  0.3 s baad khatam (`sentence_end`), **max 14 s**. Baaki beat media shots hi rehta hai.
- `cam_dur` = poore beat ki lambai — camera ki raftaar demo render jaisi rehti hai, window
  chhoti hone par camera tez nahi hota.
- Media shot **7.5 s** se lamba nahi; wahi file back-to-back do baar nahi. Media kam pade to
  director list deta hai ("media kam — beat N: X shot chahiye, Y file").
- Scene ke har label ka waqt asli bole gaye shabd se (0.15 s pehle) aata hai, aur
  `check_sync.py` unhe bhi tolta hai.

---

## 4. Batch 4 — AUDIO (pending approval)

- Music voice ke neeche **ducked** (existing `duck` logic), soft SFX sirf chapter aur diagram events par.
- Sirf **licence-free** music/SFX; license aur source record hoga (`public/audio/LICENSES.md`).
- Loudness: `ffmpeg loudnorm` se -14 LUFS ke aas-paas; voice ke upar music kabhi nahi.

---

## 5. ALWAYS KEEP (kabhi na todo)

1. **Chapter pause**: har chapter card se pehle 2.5 s chuppi — us waqt na awaaz, na caption, na doosra overlay.
   Audio render ke waqt `audio.voiceParts` se partition hota hai; voice file ko chhua nahi jaata.
2. **Word sync**: har overlay apne bole gaye shabd se 0–0.2 s pehle (kabhi pehle nahi), kam se kam 3 s screen par.
3. **`pipeline/check_sync.py` PASS** — sirf tab merge jab table PASS ho aur card ki chuppi ki render-level
   awaaz bhi saaf ho.
4. **Script, voice (`public/videos/*/voice`), media (`public/videos/*/media`) files kabhi badalna nahi.**
   Naya content chahiye to script ka ownership user ke paas hai.
5. SCRIPT_RULES.md: **har chapter ka pehla beat theek chapter title bolta hai** (section 3 dekho).
6. Koi paid service nahi.

---

## 6. Proof protocol (har batch ke liye)

1. **20–30 s demo video** (half res 960x540) + **6 still frames** (full res 1920x1080):
   - 3 dark footage par, 3 bright footage par; +1 bonus still chapter card / dipBlack ka.
   - Batch 1 demo: `src/videos/design-demo/spec.json` (26 s, 13 shots, `<video-design-demo>`),
     stills `reports/design/still-*.png`, video `reports/design/batch1-demo.mp4`.
2. Har frame khud dekho (aankhon se, kisi model se nahi): **phone par readable, koi overlap nahi,
   kuch clip nahi, kuch cartoon jaisa nahi.**
3. `python pipeline/design_lint.py <spec.json>` pass hona chahiye (Batch 1 rules machine-check).
4. `reports/design/<batch>.md` mein: kya banaya, kya pass hua, **kya fail hua (imandaari se)**, aur kya
   agle batch ke liye pending hai.
5. PR mein sab kuch: demo mp4 artifact, stills, report, check output.
6. Fail list khaali na ho to bhi PR ban sakti hai — par fail chhupana mana hai.

---

## 7. Enforcement map (code kahan hai)

| Rule | Kahan enforce hota hai |
|---|---|
| Transition mix, dip sirf chapter par, special window | `pipeline/director/director.py` + `pipeline/design_lint.py` |
| Camera <= 1.08, linear, alternate | `pipeline/director/director.py`, `src/engine/Engine.tsx` (clamp), `src/styles/camera/CameraStyles.tsx` |
| Caption 42 chars, 2 lines, max 2 highlight | `src/styles/captions/CaptionStyles.tsx`, `src/engine/Engine.tsx` |
| Ek accent element per screen | `src/engine/Engine.tsx` (`quiet` captions), overlay styles |
| Chapter pause + word sync | `pipeline/director/director.py`, `pipeline/check_sync.py` |
| Chapter title pehle beat mein | `pipeline/script/SCRIPT_RULES.md`, `pipeline/script/check_script.py` (warning) |
| Poore batch ka machine gate | `pipeline/design_lint.py` — spec ko Engine ke timeline (transition overlap) par toltа hai |
| Demo proof render | `.github/workflows/pipeline.yml` ka `design` job (hard gate + demo + stills + commit) |
| Asli video par lint | wahi pipeline job mein **report-only** (`|| true`, output `reports/design/<id>-lint.txt`); Batch 2 ke baad hard gate |

Note: `design_lint.py` camera/transition/caption checks spec se padhta hai, isliye director ka
output hi asli source hai. Engine bhi wahi clamp lagata hai (`CAM_MAX_SCALE`, `ALLOWED_TRANSITIONS`),
taaki galat spec render hi na ho.

### 3.1 Batch 3 — kya implement hua (2026-12-31)

- Scene system JSON-driven hai: har scene ka poora block `src/videos/<scene>/spec.json` ke
  `shots[].scene` mein rehta hai (geometry numbers, camera points, labels, notes, timings, events).
  Component code mein koi number/label/timing hardcode nahi.
- Do scene types bane: **`lightpath`** (Hubble ka cutaway + light path) aur **`orbit`**
  (Earth + true-scale orbit ring + marker). Baaki 4 types (`scale comparison`, `object cutaway`,
  `timeline`, `map`) is batch mein nahi bane.
- Gates: `pipeline/design_lint.py` (§6 scene checks) aur `pipeline/check_sync.py` (scene labels ka
  0.15 s lead + word captions mein hona) — dono hard gate hain CI mein.
- **Official NASA 3D Hubble model use nahi hua:** `nasa3d.arc.nasa.gov` is sandbox se reachable nahi,
  aur GitHub ke mirrors re-authored PBR models hain (provenance verify nahi hui). Model ki jagah
  `orbit` scene mein ek bada kiya gaya marker hai + "NOT TO SCALE". Details: `public/scenes/LICENSES.md`.
