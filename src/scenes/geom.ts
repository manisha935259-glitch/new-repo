// Camera + projection ka ganit — wahi formula jo three.js use karta hai.
// Python side (pipeline/scene_geom.py) bilkul yahi hisaab karta hai, taaki
// labels ka machine check aur render ek hi jagah se aayein.
import {EASE, VIDEO} from '../design/tokens';
import type {CameraMove, CamPose, Vec3} from './types';

export const DEG = Math.PI / 180;

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export const lerp3 = (a: Vec3, b: Vec3, t: number): Vec3 => [
  lerp(a[0], b[0], t),
  lerp(a[1], b[1], t),
  lerp(a[2], b[2], t),
];

// t: 0..1 poore scene ka progress — ek hi move, EASE.inOut (DESIGN.md §3)
export const poseAt = (move: CameraMove, t: number): CamPose => {
  const e = EASE.inOut(Math.min(1, Math.max(0, t)));
  return {
    pos: lerp3(move.from.pos, move.to.pos, e),
    target: lerp3(move.from.target, move.to.target, e),
    fov: lerp(move.from.fov, move.to.fov, e),
  };
};

const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a: Vec3, b: Vec3): Vec3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const norm = (a: Vec3): Vec3 => {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
const dot = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

export type ScreenPoint = {x: number; y: number; depth: number; inside: boolean};

// Perspective project (three.js PerspectiveCamera + lookAt ke barabar)
export const project = (
  p: Vec3,
  pose: CamPose,
  width: number = VIDEO.width,
  height: number = VIDEO.height,
): ScreenPoint => {
  const eye = pose.pos;
  const f = norm(sub(pose.target, eye)); // forward
  const r = norm(cross(f, [0, 1, 0])); // right
  const u = cross(r, f); // up
  const d = sub(p, eye);
  const z = dot(f, d); // camera space +z aage
  if (z <= 0.0001) return {x: -1, y: -1, depth: z, inside: false};
  const x = dot(r, d);
  const y = dot(u, d);
  const fovY = pose.fov * DEG;
  const fh = 2 * z * Math.tan(fovY / 2);
  const fw = fh * (width / height);
  const ndcX = (2 * x) / fw;
  const ndcY = (2 * y) / fh;
  return {
    x: (ndcX * 0.5 + 0.5) * width,
    y: (1 - (ndcY * 0.5 + 0.5)) * height,
    depth: z,
    inside: true,
  };
};
