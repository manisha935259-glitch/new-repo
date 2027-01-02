// Batch 3 scene JSON ka shape. Koi number, label, timing ya camera point component
// code mein nahi — sab kuch spec ke `shots[].scene` block se aata hai.

export type Vec3 = [number, number, number];

export type CamPose = {pos: Vec3; target: Vec3; fov: number};

// Ek scene mein sirf ek continuous camera move (slow, EASE.inOut, koi cut nahi).
export type CameraMove = {from: CamPose; to: CamPose; ease: 'inOut'};

export type Light = {dir: Vec3; temp: 'warm-white'; intensity: number; kind: 'key' | 'fill' | 'rim'};

export type SceneLabel = {
  id: string;
  text: string;
  anchor: Vec3 | 'marker';
  dx: number;
  dy: number;
  side: 'left' | 'right';
  at: number;
  until: number;
  word: string;
  spoken: number;
  source: 'nasa' | 'schematic';
};

// Narration se na aane wala text (disclosure) — word sync ke bahar.
export type SceneNote = {
  id: string;
  text: string;
  size: number;
  x: number;
  y: number;
  align?: 'left' | 'right';
  at: number;
  until: number;
};

export type SceneEvent = {at: number; what: string};

// Subject framing rule (Batch 3B): 65–75% frame width, bottom y=820 se upar
export type SubjectRule = {
  id: string;
  from: number;
  to: number;
  what: string;
  points: 'model' | 'shell' | 'earth' | 'marker';
  width_frac: [number, number];
  bottom_max: number;
};

export type ModelSpec = {
  url: string;
  fit_size: number;
  position: Vec3;
  rotation_deg: number;
  spin_deg_per_sec?: number;
  tilt_deg: Vec3;
  licence: string;
  author: string;
  source: string;
  credit: string;
};

export type SceneBase = {
  kind: 'lightpath' | 'orbit' | 'model';
  dur: number; // scene screen par kitni der dikhti hai (seconds) — sentence end + 0.3 s
  // Camera move jitni der ke liye likha gaya tha (poora beat). window chhoti ho to
  // camera tez nahi hota — bas beech mein kat jaata hai. Na ho to dur hi maano.
  cam_dur?: number;
  sentence_end: number; // narration ka apna sentence kab khatam hota hai
  background: string;
  toneMapping: 'ACESFilmic';
  exposure: number;
  env_intensity: number;
  lights: Light[];
  camera: CameraMove;
  labels: SceneLabel[];
  label_size: number; // Inter px (Batch 3B: 40)
  leader_max: number; // leader line ki max length (px)
  notes: SceneNote[];
  events: SceneEvent[];
  subject: SubjectRule[];
  credits: string;
  camera_ticks?: number;
};

export type Optics = {
  primary: {dia: number; hole: number; sag: number; z: number; source: string};
  secondary: {dia: number; z: number; source: string};
  tube: {len: number; dia: number; wall: number; cut: number; baffles: number; source: string};
  instruments: {z: number; count: number; size: [number, number, number]; source: string};
  axes: {axisColor: 'line'; radius: number};
};

export type RayStep = {at: number; draw: number; label: string};

export type LightPathScene = SceneBase & {
  kind: 'lightpath';
  units: 'm';
  view_deg: number; // camera optical axis se kitne degree hat kar hai (max 15)
  exterior: {
    from: number;
    fade_from: number;
    fade_to: number;
    cut_in_from: number;
    cut_in_to: number;
  };
  model: ModelSpec;
  optics: Optics;
  rays: {
    radius: number[];
    azimuth_deg: number[];
    steps: RayStep[];
    width: number;
    head: number;
  };
};

export type OrbitScene = SceneBase & {
  kind: 'orbit';
  earth: {
    radius: number;
    day_texture: string;
    night_texture: string;
    rim: number;
    rotation_deg: number;
    rotation_per_sec: number;
    night_gain: number;
    atmosphere: {
      inner: {scale: number; power: number; strength: number};
      outer: {scale: number; power: number; strength: number};
    };
    source: string;
  };
  orbit: {
    altitude: number;
    radius_ratio: number;
    inclination_deg: number;
    width: number;
    opacity: number;
    source: string;
  };
  model: ModelSpec & {position_on?: 'marker'};
  marker: {size: number; deg_per_sec: number; start_deg: number; trail_deg: number; trail_steps: number};
  disclosure: {text: string; size: number};
};

export type ModelScene = SceneBase & {
  kind: 'model';
  model: ModelSpec;
};

export type Scene = LightPathScene | OrbitScene | ModelScene;
