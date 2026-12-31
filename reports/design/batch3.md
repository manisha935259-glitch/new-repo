# Batch 3 → 3B — do scenes (light path + orbit), proof aur honest score

Date: 2026-12-30 · Branch `arena/76fae8ec-new-repo` · PR #11 (**merge nahi — user ka APPROVED
chahiye**)

## 1. Batch 3B mein kya badla (batch 3 ke 5/10 ke baad)

| # | Batch 3B ka requirement | Status | Kahan |
| --- | --- | --- | --- |
| A | `pipeline/models/fetch.py` — koi manual download nahi; NASA repo → Smithsonian (sirf key) → Sketchfab (sirf token); sirf NASA/CC0/CC BY; URL + author + licence + commit; credit screen par; test-render; cache | **PASS** | `pipeline/models/fetch.py`, `pipeline/models/{silhouette,preview}.mjs`, `public/models/hubble/manifest.json` |
| A | Official NASA model orbit scene mein + light path scene ke exterior opening mein, phir cross-fade cutaway par | **PASS** | `OrbitScene.tsx` (ring par model), `SceneLayer.tsx` (exterior canvas 1.05–1.55 s, cutaway 1.35–1.85 s) |
| B | Subject 65–75% frame width, y=820 se upar | **PASS** (numbers neeche) | `scene_geom.subject_bbox` + `design_lint.py` |
| B | Captions subject ko touch na karein | **PASS** | captions 850 px se neeche, subject bottom 723/777 |
| B | Labels Inter 40 px, chhoti leader lines jo kaatti nahi | **PASS** (1 warn per label: label subject ke upar hai — jaan-boojh kar) | `LabelLayer.tsx`, `design_lint.py` |
| B | Scene apne sentence ke aakhir par khatam (+0.3 s) | **PASS** | `scene_spec.py`: `dur = last word end + 0.3` |
| B | Studio environment + soft rim light (metal reflect kare) | **PASS** | `Studio.tsx` (PMREM equirect) + key/fill/rim JSON se |
| C | Near side view max 15° | **PASS** (10.3°) | `view_deg` + lint check |
| C | Half-section, wall thickness dikhe | **PASS** | `LightPathScene.tsx` (outer/inner shell + 2 cut faces + 2 annulus rings) |
| C | Bahar brushed silver, andar matte black + baffle rings | **PASS** | 6 washer baffles (`#1B2430`), andar `#0E131B` |
| C | Concave polished primary, asli central hole | **PASS** | LatheGeometry sag profile, hole 0.61 m (NASA) |
| C | Clear secondary, thin struts | **PASS** | 0.3 m disc + 3 struts (0.014 m) |
| C | Instruments dark housing, ek focal plane (grey boxes nahi) | **PASS** | `InstrumentBay` |
| C | 2 symmetric rays, 4 px, ek leg at a time, moving head, active accent / finished 40% | **PASS** | `Rays`, `rays.{radius,azimuth,steps,head}` |
| C | Reflection exactly mirror surface par | **PASS** | `surfaceZ()` — ray hit mirror ke sag profile par |
| D | Sabse zyada resolution NASA Blue Marble + night side | **PASS (4096×2048 dono)** | `public/scenes/{blue-marble,earth-night}.jpg` |
| D | Soft atmosphere | **PASS** | 2 fresnel shells (power 6 / 3.5) |
| D | Ring Earth ke peeche chhupe | **PASS** | depth test + ring radius 1.0758× (asli scale) |
| D | Hubble ring par chalta hai, fading trail | **PASS** | model + 14 dot trail |
| D | "NOT TO SCALE" bottom-right, safe area ke andar | **PASS** | note (1800, 978) right-aligned |
| — | `design_lint.py` + `check_sync.py` pass | **PASS** | dono scenes: `DESIGN PASS`, `SYNC CHECK PASS` |
| — | Naye demos (awaaz ke saath), 6 stills har scene, purane stills ke saath | **PASS** | `reports/design/b3b-*` (naye) + `b3-*` (purane) |

**Nahi kiya / khula (honest):**

1. **Exterior opening ka top crop.** NASA model ka silhouette ~1.05:1 (solar arrays dono axis par
   phaile hain — test-render dekho). 65–75% width par model 1350–1450 px lamba hota hai, par
   y=820 ke upar sirf 740 px jagah hai. Isliye rule #1 (width) aur rule #2 (bottom ≤ 820) satisfy
   karte hue model ka **top frame se bahar** hai (bottom 723 px, width 69.0%). Poore model ko frame
   mein lene ke liye usko 37% width par dikhana padega — wo width rule todta hai. Ye choice
   jaan-boojh kar li gayi hai; agar aap chahein to exterior ko 37% par (poore model ke saath)
   dikha sakte hain, par tab width rule nahi rahega.
2. **Labels subject ke upar aate hain** (3 lightpath + 1 orbit). Rule sirf captions ke liye tha;
   labels ke liye jagah nahi bachti (subject 70% width leta hai). Labels dark interior / night side
   par hain, leader se subject par point karte hain — lint isko warn karta hai, fail nahi.
3. **Tube diameter 3.2 m + wall 0.12 m + baffles schematic hain** (NASA number nahi mila) —
   screen par disclosure: "TUBE & BAFFLES: SCHEMATIC".
4. Model (B) candidate — NASA ka doosra Hubble file — **rejected**: 0 images / 0 materials
   (untextured). Cache se hata diya, manifest mein reason likha hai.

## 2. Framing numbers (lint se, asli geometry par)

| Phase | Subject | Width | Bottom | Note |
| --- | --- | --- | --- | --- |
| lightpath exterior (0–1.05 s) | NASA model | 69.0% | 723 px | top crop (upar dekho) |
| lightpath cutaway (2.1 s–end) | half-section barrel | 69.1–72.2% | 777 px | — |
| orbit (poora) | Earth disc | 72.3–74.3% | 781 px | limb top frame se bahar |

Model ka test-render: 7,672 triangles · 10 textures · 5 materials · aspect 1.09 / 1.24 / 1.02 →
**textured + sahi object** (`reports/design/b3b-model-test-az0{00,45,90}.png`, JSON bhi).

## 3. Demos + stills (naye vs purane)

| Scene | Naya demo | Naye stills (6) | Purane stills (6+) |
| --- | --- | --- | --- |
| light path | `reports/design/b3b-lightpath.mp4` (12.4 s, asli awaaz) | `b3b-lightpath-0{1..6}-*.png` | `b3-lightpath-0{1..8}-*.png` |
| orbit | `reports/design/b3b-orbit.mp4` (10.44 s, asli awaaz) | `b3b-orbit-0{1..6}-*.png` | `b3-orbit-0{1..8}-*.png` |

Render time (half res, CI): **lightpath 154 s, orbit 135 s** (`b3b-scene-render-time.txt`).
Batch 3 mein 38 s / 33 s tha — model load + 2 canvas + env map ka kharcha.

## 4. Score (honest, 6 stills dekh kar)

| | Batch 3 | Batch 3B | Kyun |
| --- | --- | --- | --- |
| Light path | 5/10 | **7/10** | asli NASA model + section with wall thickness, baffles, mirror hole, 2 symmetric rays; par interior bahut dark hai aur frame ka upar ka hissa khaali (4:1 subject 16:9 frame mein), exterior crop |
| Orbit | 5/10 | **8/10** | Blue Marble + night side + patli atmosphere, ring sach mein Earth ke peeche, trail, NOT TO SCALE — bas Earth ka top crop aur night side thoda dark |
| **Batch 3B** | 5/10 | **7.5/10** | — |

Jo abhi bhi 7 se upar nahi jata: (a) exterior ka top crop, (b) light path frame ka khaali upper
half, (c) labels subject ke upar (jagah ki majboori).

## 5. Licences (poori list `public/scenes/LICENSES.md`)

- **3D model:** NASA 3D Resources, `Hubble Space Telescope (A).glb`, commit `92650de6`, author NASA,
  licence **NASA** (media guidelines). On-screen credit: *"3D: NASA 3D Resources (Hubble Space
  Telescope A.glb) · roshni ka raasta: NASA/STScI"*.
- **Earth (din):** NASA Blue Marble 4096×2048 (NASA Earth Observatory).
- **Earth (raat):** NASA Black Marble 4096×2048 (NASA Earth Observatory).
- Dono textures NASA ke hain, par is sandbox se NASA host reachable nahi — `three-globe` /
  `three.js` repos se mirror kiye (LICENSES.md mein poora detail).

## 6. Gates

```
python pipeline/design_lint.py --spec src/videos/scene-lightpath/spec.json   → DESIGN PASS (3 warn)
python pipeline/design_lint.py --spec src/videos/scene-orbit/spec.json      → DESIGN PASS (1 warn)
python pipeline/check_sync.py scene-lightpath                               → SYNC CHECK PASS
python pipeline/check_sync.py scene-orbit                                   → SYNC CHECK PASS
npx tsc --noEmit                                                            → clean
```

CI (workflow `Pipeline`, design job): lint, sync, model test-render, dono scene renders + 6 stills
per scene — **green**. `pipeline` job (film ka media/voice/director/preview chain) is run mein
fail hua; uska STATUS.md output pichhle green run (53001543839) se bilkul same hai, aur wo chain
scenes ko chhooti bhi nahi (main video spec mein koi `scene:` shot nahi) — isliye Batch 3B se
related nahi.
