# Scene assets — sources aur licences (Batch 3)

## `blue-marble.jpg` (SCENE 2 — Earth)

- **Kya hai:** NASA Blue Marble — Earth ka full-disc composite, equirectangular 4096x2048.
- **Asli source:** NASA Earth Observatory / Visible Earth, Blue Marble collection
  (Reto Stöckli, NASA Goddard Space Flight Center) — <https://visibleearth.nasa.gov/collection/1484/blue-marble>
- **Licence:** NASA media usage guidelines — NASA material is generally not protected by
  copyright (public domain style), credit "NASA Earth Observatory" dena chahiye.
  <https://www.nasa.gov/nasa-brand-center/images-and-media/>
- **Yahan kaise aaya:** is sandbox se sirf GitHub/npm reachable hain, `visibleearth.nasa.gov`
  nahi. Isliye wahi file npm package `three-globe@2.44.0` ke example assets se li
  (`example/img/earth-blue-marble.jpg`, MIT-licensed repo, NASA ke credit ke saath).
  File byte-for-byte wahi Blue Marble composite hai — NASA se direct download verify nahi ho paya.

## Hubble ka 3D model — **use nahi hua** (item rok diya)

Task ne kaha tha "Official NASA 3D Hubble model only". Is sandbox mein:

- NASA ka official model host `nasa3d.arc.nasa.gov` reachable nahi hai (sirf GitHub/npm khulte hain).
- GitHub par jo "Hubble" glTF/GLB mile, unki provenance verify nahi hui: jaise
  `LetMeCodex/solaris` ka `public/nasa/models/sc_hubble/Hubble.gltf` — Blender se banaya gaya
  (Khronos glTF Blender I/O), materials `NASA_logo`, `foil_gold`, `tex_01` — ye NASA 3D Resources
  ka original asset nahi, kisi ke banaye PBR model jaisa lagta hai. Uske texture maps bhi
  albedo/normal/PBR/AO webp hain (NASA ke originals aise nahi aate).

Isliye **Scene 2 mein koi 3D Hubble model nahi lagaya gaya** — sirf ek chhota marker (bada kiya hua)
hai, aur screen par "NOT TO SCALE" likha hai. Ye "invent nothing" rule ke hisaab se sahi hai:
galat model ko "official NASA" kehna jhooth hota.
