# Scene assets — sources aur licences (Batch 3 / 3B)

## 1. `blue-marble.jpg` (SCENE 2 — Earth, din ki taraf)

- **Kya hai:** NASA Blue Marble — Earth ka full-disc composite, equirectangular **4096x2048**.
- **Asli source:** NASA Earth Observatory / Visible Earth, Blue Marble collection
  (Reto Stöckli, NASA Goddard Space Flight Center) — <https://visibleearth.nasa.gov/collection/1484/blue-marble>
- **Licence:** NASA media usage guidelines — NASA material generally copyright-protected nahi hai,
  credit "NASA Earth Observatory" dena chahiye. <https://www.nasa.gov/nasa-brand-center/images-and-media/>
- **Yahan kaise aaya:** is sandbox se sirf GitHub/npm reachable hain, `visibleearth.nasa.gov`
  nahi. Isliye wahi 4096x2048 file npm package `three-globe@2.44.0` ke example assets se li
  (`example/img/earth-blue-marble.jpg`, MIT-licensed repo, NASA ke credit ke saath).
  File byte-for-byte wahi 4096 Blue Marble composite hai — NASA se direct download verify nahi ho paya.

## 2. `earth-night.jpg` (SCENE 2 — Earth, raat ki taraf / city lights)

- **Kya hai:** NASA Black Marble — raat ki roshni (city lights), equirectangular **4096x2048**.
- **Asli source:** NASA Earth Observatory, Black Marble (suomi NPP / VIIRS night lights).
- **Licence:** NASA media usage guidelines (upar wala link), credit NASA Earth Observatory.
- **Yahan kaise aaya:** `mrdoob/three.js` repo se
  <https://github.com/mrdoob/three.js/blob/dev/examples/textures/planets/earth_night_4096.jpg>
  (three.js MIT, texture NASA-derived). 4096x2048 — isse bada version reachable repos mein nahi mila.

## 3. `public/models/hubble/model.glb` (SCENE 1 exterior + SCENE 2 marker)

- **Kya hai:** NASA ka official Hubble Space Telescope model (A variant), GLB, Draco-compressed,
  10 textures, 5 materials, 7,672 triangles.
- **Asli source:** `nasa/NASA-3D-Resources` repo, commit
  `92650de69923be35861cee9e8f8ae15c546f5731`:
  `3D Models/Hubble Space Telescope (A)/Hubble Space Telescope (A).glb`
  — <https://github.com/nasa/NASA-3D-Resources>
- **Author:** NASA.
- **Licence:** **NASA** media usage guidelines — <https://www.nasa.gov/nasa-brand-center/images-and-media/>
  (repo mein SPDX field nahi hai; NASA 3D Resources ke saare models NASA ke hain).
- **Kaise aaya:** `pipeline/models/fetch.py hubble` — koi manual download nahi. Search order:
  GitHub `nasa/NASA-3D-Resources` → Smithsonian Open Access (sirf agar API key ho) →
  Sketchfab (sirf agar `SKETCHFAB_TOKEN` ho). Usi run mein doosra candidate (B variant) reject hua:
  **0 images / 0 materials = untextured**, isliye use nahi kiya.
- **Screen par credit:** `scene.credits` se har frame par top-left dikhta hai:
  "3D: NASA 3D Resources · Hubble Space Telescope (A).glb · NASA media guidelines".
- **Test-render:** `pipeline/models/preview.mjs` (Node software rasterizer, Chrome ke bina) —
  `reports/design/b3b-model-test-az000/045/090.png`. Model textured + right object hai,
  isliye accept; untextured (B) reject.

## 4. Numbers (NASA se, har scene JSON mein `source` field ke saath)

- Hubble: 13.2 m lamba, primary mirror 2.4 m (61 cm central hole), secondary 0.3 m,
  chaar axial science instruments primary ke peeche — NASA/GSFC optics page aur NASA light-path asset.
- Orbit: altitude ~483 km, inclination 28.5°, period ~95 min — NASA "About Hubble".
- Tube ka vyas (3.2 m), wall (0.12 m) aur baffle rings **schematic** hain (NASA numbers nahi);
  isliye label `source: "schematic"` ke saath alag rakha gaya hai.
