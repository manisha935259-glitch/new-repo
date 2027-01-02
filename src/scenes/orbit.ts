// Orbit ka ganit — marker ki position label layer aur 3D dono jagah ek hi rehni chahiye.
import {DEG} from './geom';
import type {OrbitScene as Spec, Vec3} from './types';

export const orbitRadius = (spec: Spec) => spec.earth.radius * spec.orbit.radius_ratio;

// Marker inclined ring par chalta hai (inclination JSON se)
export const markerPos = (spec: Spec, t: number): Vec3 => {
  const r = orbitRadius(spec);
  const a = (spec.marker.start_deg + spec.marker.deg_per_sec * t) * DEG;
  const i = spec.orbit.inclination_deg * DEG;
  const x = Math.cos(a) * r;
  const ySin = Math.sin(a) * r;
  return [x, ySin * Math.cos(i), ySin * Math.sin(i)];
};

// Ring ke saare points (Line2 ke liye)
export const ringPoints = (spec: Spec, segments = 240): Vec3[] => {
  const r = orbitRadius(spec);
  const i = spec.orbit.inclination_deg * DEG;
  const pts: Vec3[] = [];
  for (let k = 0; k <= segments; k += 1) {
    const a = (k / segments) * Math.PI * 2;
    const x = Math.cos(a) * r;
    const y = Math.sin(a) * r;
    pts.push([x, y * Math.cos(i), y * Math.sin(i)]);
  }
  return pts;
};
