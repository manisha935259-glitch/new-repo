// Batch 3 — scene JSON ka shape. Koi number, label, timing ya camera point
// component code mein nahi hai: sab kuch spec ke `shots[].scene` block se aata hai.

export type Vec3 = [number, number, number];

export type CamPose = {pos: Vec3; target: Vec3; fov: number};

// Ek scene mein sirf ek continuous camera move (DESIGN.md §3: slow camera, koi cut nahi).
export type CameraMove = {from: CamPose; to: CamPose; ease: 'inOut'};

export type Light = {dir: Vec3; temp: 'warm-white'; intensity: number; kind: 'key' | 'fill'};

export type SceneLabel = {
  id: string;
  text: string;
  anchor: Vec3 | 'marker'; // 3D point (ya chalti hui marker) jise leader line chhoota hai
  dx: number; // label box ka offset projected anchor se (px)
  dy: number;
  side: 'left' | 'right'; // leader line label ke kis kinare se aata hai
  at: number; // screen par aane ka waqt (seconds) — word se 0.15 s pehle
  until: number;
  word: string; // jis shabd par ye label aata hai
  spoken: number; // us shabd ka waqt (whisper se)
  source: 'nasa' | 'schematic';
};

// Aisa text jo narration se nahi aata (disclosure) — word sync ke bahar.
// x/y SAFE ke andar, px mein (JSON se).
export type SceneNote = {
  id: string;
  text: string;
  size: number;
  x: number;
  y: number;
  at: number;
  until: number;
};

export type SceneEvent = {at: number; what: string}; // "moves/appears every 3 s" ledger

export type SceneBase = {
  kind: 'lightpath' | 'orbit';
  dur: number; // scene ki lambai (seconds) — camera progress isi par
  background: string; // COLORS.space
  toneMapping: 'ACESFilmic';
  exposure: number;
  lights: Light[];
  camera: CameraMove;
  labels: SceneLabel[];
  notes: SceneNote[];
  events: SceneEvent[];
  credits: string;
};

export type Optics = {
  // NASA: https://science.nasa.gov/mission/hubble/overview/about-hubble/
  primary: {dia: number; hole: number; sag: number; z: number; source: string};
  secondary: {dia: number; z: number; source: string};
  tube: {len: number; dia: number; cut: number; source: string};
  instruments: {z: number; count: number; size: [number, number, number]; source: string};
  axes: {axisColor: 'line'; radius: number};
};

export type RayStep = {at: number; draw: number; label: string};

export type LightPathScene = SceneBase & {
  kind: 'lightpath';
  units: 'm';
  optics: Optics;
  rays: {radius: number[]; azimuth_deg: number[]; steps: RayStep[]; width: number};
};

export type OrbitScene = SceneBase & {
  kind: 'orbit';
  earth: {radius: number; texture: string; rim: number; rotation_deg: number; rotation_per_sec: number};
  orbit: {
    altitude: number;
    radius_ratio: number;
    inclination_deg: number;
    width: number;
    opacity: number;
    source: string;
  };
  marker: {size: number; deg_per_sec: number; start_deg: number};
  disclosure: {text: string; size: number};
};

export type Scene = LightPathScene | OrbitScene;
