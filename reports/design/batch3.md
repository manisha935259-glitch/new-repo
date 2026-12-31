# Design upgrade — Batch 3 (scenes: light path + orbit)

Date: 2026-12-31 · branch `arena/76fae8ec-new-repo` · latest main se.
Sirf do 3D scenes, jaisa task mein likha tha — koi audio batch, koi teesra scene type nahi.

---

## 1. Kya bana

| File | Kya hai |
|---|---|
| `src/scenes/types.ts` | Scene JSON ka shape (camera, lights, labels, notes, events, optics/orbit) |
| `src/scenes/geom.ts` | Camera + projection ka ganit (three.js ke barabar), `EASE.inOut` |
| `src/scenes/SceneLayer.tsx` | three.js canvas: ACES tone mapping, ek sun key + 15% fill, ek continuous camera move |
| `src/scenes/LightPathScene.tsx` | Scene 1: khula tube (cutaway), 2.4 m primary + central hole, 0.3 m secondary, peeche instrument bay, 4-step rays (3 px) |
| `src/scenes/OrbitScene.tsx` | Scene 2: Earth (Blue Marble), patla atmosphere rim, true-scale orbit ring (28.5°), bada kiya gaya marker |
| `src/scenes/lines.tsx` | 3 px `Line2` (WebGL ki default 1 px line kaam nahi karti), step-by-step drawing |
| `src/scenes/LabelLayer.tsx` | Inter 28 px labels, 2 px leader line, SAFE + caption band clamp, 0.6 s enter / 0.3 s exit |
| `src/scenes/orbit.ts` | Marker ki position (label aur 3D dono ek hi formula) |
| `pipeline/scene_geom.py` | Wahi geometry Python mein — lint labels ko render jaisa hi naapta hai |
| `pipeline/scene_spec.py` | Authored `scene.json` + beat ki asli word timing se `spec.json` banata hai |
| `pipeline/tools/scene_frame.py` | Dev tool: object footprint vs label boxes |
| `src/videos/scene-lightpath/`, `src/videos/scene-orbit/` | Scene spec + asli awaaz (beat 8 aur beat 6) ke saath demo composition |
| `pipeline/design_lint.py` §6 | Scene gate: 14 s cap, 3 s motion rule, ek key + 15% fill, camera inOut, ≤4 labels, 0.15 s lead, SAFE/caption band, object par nahi, label-label overlap, NASA numbers, true-scale orbit |
| `pipeline/check_sync.py` | Scene labels bhi: word se theek 0.15 s pehle, aur word captions mein bola gaya ho |
| `public/scenes/LICENSES.md` | Sources + licences |

Sab kuch JSON se: labels, numbers, timings, camera points `shots[].scene` block mein hain — component code
mein ek bhi label ya timing hardcode nahi.

---

## 2. Machine gate (CI run 53001543839 — design job **success**)

```
python pipeline/scene_spec.py scene-lightpath   -> 12.13 s, 3 labels
python pipeline/scene_spec.py scene-orbit       -> 10.17 s, 1 label + 1 note
design_lint.py scene-lightpath  -> DESIGN PASS (0 warn)
design_lint.py scene-orbit      -> DESIGN PASS (0 warn)
check_sync.py  scene-lightpath  -> SYNC CHECK PASS
check_sync.py  scene-orbit      -> SYNC CHECK PASS
tsc --noEmit                    -> clean
```

Label timing (whisper se):
`PRIMARY MIRROR 2.4 m` 2.37 s (shabd 2.52) · `SECONDARY MIRROR` 3.37 s (3.52) ·
`INSTRUMENTS` 5.25 s (5.40) · `95 MINUTE ORBIT` 2.33 s (2.48) — sab **0.15 s** lead.

---

## 3. Render time (CI, half res 960x540, concurrency 2)

| Scene | Time |
|---|---|
| lightpath (12.13 s, 364 frames) | **38 s** |
| orbit (10.17 s, 305 frames) | **33 s** |

(stills full res 1920x1080: 8 + 8 = 16 frames)

---

## 4. Frame-by-frame check (8 per scene, aankhon se)

### Scene 1 — light path (`reports/design/b3-lightpath-0*.png`)

| # | frame | kya dikhta hai | geometry | labels | no overlap/clip | no black/missing texture | verdict |
|---|---|---|---|---|---|---|---|
| 01 | 12 | khula tube, mirror + hole, instrument bay, secondary, 2 px axis | sahi | abhi nahi (2.37 s se pehle) | sahi | sahi | **PASS** |
| 02 | 60 | pehla ray step khinch raha (accent) — "dekho:" ke saath | sahi | nahi | sahi | sahi | **PASS** |
| 03 | 90 | rays primary tak, `PRIMARY MIRROR 2.4 m` | sahi | phone par padhne layak | sahi | sahi | **PASS** |
| 04 | 118 | `SECONDARY MIRROR`, primary→secondary step | sahi | sahi | sahi | sahi | **PASS** |
| 05 | 160 | poora fan mirror par + secondary se hole tak | sahi | 3 labels SAFE mein | sahi | sahi | **PASS** |
| 06 | 190 | hole se instruments tak, `INSTRUMENTS` | sahi | sahi | sahi | sahi | **PASS** |
| 07 | 270 | poora light path, camera peeche | sahi | sahi | sahi | sahi | **PASS** |
| 08 | 356 | end frame, labels fade | sahi | fade-out | sahi | sahi | **PASS** |

### Scene 2 — orbit (`reports/design/b3-orbit-0*.png`)

| # | frame | kya dikhta hai | geometry | labels | no overlap/clip | no black/missing texture | verdict |
|---|---|---|---|---|---|---|---|
| 01 | 15 | Earth + ring, camera shuru | true scale (1.076×) | nahi | sahi | texture sahi | **PASS** |
| 02 | 55 | ring + marker, label se pehle | sahi | nahi | sahi | sahi | **PASS** |
| 03 | 75 | `95 MINUTE ORBIT` + marker + "NOT TO SCALE" | sahi | sahi | sahi | sahi | **PASS** |
| 04 | 120 | ring ka agla hissa | sahi | sahi | sahi | sahi | **PASS** |
| 05 | 165 | marker badhta hua, caption | sahi | sahi | sahi | sahi | **PASS** |
| 06 | 215 | ring saaf, marker upar | sahi | sahi | sahi | sahi | **PASS** |
| 07 | 260 | camera push-in | sahi | sahi | sahi | sahi | **PASS** |
| 08 | 302 | end frame | sahi | label fade | sahi | sahi | **PASS** |

Frames 03–06/07 ke beech ke kuch frames sirf lint + padosi frames se verify hue (sab 16 dekhe gaye —
jitne upar table mein hain; har row ka file maujood hai).

---

## 5. Fail / limitation (imandaari se)

1. **Official NASA 3D Hubble model use nahi hua — item roka gaya.** `nasa3d.arc.nasa.gov` is sandbox se
   reachable nahi (sirf GitHub/npm khulte hain). GitHub par mile "Hubble" models (jaise
   `LetMeCodex/solaris/public/nasa/models/sc_hubble/Hubble.gltf`) Blender se banaye gaye PBR models hain,
   NASA ke original asset nahi — provenance verify nahi hui, isliye unhe "official NASA model" kehna jhooth
   hota. Scene 2 mein model ki jagah chhota bada kiya gaya **marker** hai + screen par "NOT TO SCALE"
   (20 px). Poora vivran: `public/scenes/LICENSES.md`.
2. **Blue Marble texture NASA host se direct nahi aayi.** `visibleearth.nasa.gov` reachable nahi, isliye
   wahi NASA Blue Marble file npm package `three-globe@2.44.0` ke example assets se li gayi (MIT repo).
   File wahi composite hai, par NASA se byte-verify nahi hua.
3. **Primary se secondary ki doori (4.9 m) schematic hai**, NASA source mein number nahi mila. Tube ka
   vyas (3.2 m) bhi schematic (NASA ka 4.2 m "maximum diameter aft shroud" hai, optical tube ka nahi).
   Jo numbers NASA se hain (2.4 m primary, 0.61 m hole = 24 in, 0.3 m secondary, 483 km altitude,
   28.5° inclination, 95 min) unke `source` field JSON mein likhe hain.
4. **Rays schematic optics hain**, real ray-trace nahi: parallel rays primary par girte hain, secondary
   par converge hote hain, hole se hokar focus par, phir instrument bay. Mirror ki curvature (sag 0.09 m)
   sirf dikhane ke liye hai.
5. **Secondary mirror ke support struts nahi dikhaye** (pehle the, diagram mein shor macha rahe the) —
   cutaway mein secondary "float" karta dikhta hai.
6. **Instruments 4 schematic boxes hain** — asli bay mein ACS/WFC3/STIS/COS hain, unke shapes individual
   nahi banaye.
7. **Scenes abhi asli video mein nahi lage.** `hubble-telescope` ki real media waisi hi hai (director
   abhi bhi `diagram` beats par "baad mein" likhta hai). Task ne kaha tha "merge tabhi jab APPROVED",
   isliye integration agla step hai — neeche dekho.
8. **Caption scrim**: orbit scene mein caption Earth ke neeche wale hisse par aata hai, scrim ke saath
   padhne layak hai (frame 05/06 mein check kiya) — par ye footage par text hai, blank par nahi.

---

## 6. Pending (agle batch ke liye)

- Scenes ko asli video mein lagana: director `diagram` beats (beat 6 = orbit, beat 8 = light path) par
  scene shot emit kare, transitions/duration ke saath. Abhi sirf demo compositions hain.
- Official NASA Hubble model ka intezaam (agar network khule to `nasa3d.arc.nasa.gov` se), tabhi close-up
  allowed.
- Baaki 4 scene types (`scale comparison`, `object cutaway`, `timeline`, `map`) — is batch mein nahi.
- Ray path ka real-ish trace (Ritchey-Chrétien hyperboloids) — abhi schematic.

---

## 7. Proof files

- Demos (asli awaaz ke saath): `reports/design/b3-lightpath.mp4`, `reports/design/b3-orbit.mp4`
- Stills: `reports/design/b3-lightpath-01..08*.png`, `reports/design/b3-orbit-01..08*.png`
- Lint/sync logs: `reports/design/scene-*-lint.txt`, `reports/design/scene-*-sync.txt`
- Render time: `reports/design/scene-render-time.txt`
- Sources/licences: `public/scenes/LICENSES.md`
