// Thin (3 px) lines — WebGL ki LineBasicMaterial 1 px se zyada support nahi karti,
// isliye three ki Line2 (fat line) use hoti hai. Koi glow nahi, koi dash nahi.
import React, {useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';
import {Line2} from 'three/examples/jsm/lines/Line2.js';
import {LineGeometry} from 'three/examples/jsm/lines/LineGeometry.js';
import {LineMaterial} from 'three/examples/jsm/lines/LineMaterial.js';
import {VIDEO} from '../design/tokens';
import type {Vec3} from './types';

// Polyline ka pehla `progress` (0..1) hissa — line step by step khinchti hai
export const partialPoints = (points: Vec3[], progress: number): Vec3[] => {
  if (progress <= 0) return [];
  const lens: number[] = [];
  let total = 0;
  for (let i = 1; i < points.length; i += 1) {
    const l = Math.hypot(
      points[i][0] - points[i - 1][0],
      points[i][1] - points[i - 1][1],
      points[i][2] - points[i - 1][2],
    );
    lens.push(l);
    total += l;
  }
  if (progress >= 1 || total === 0) return points;
  let want = total * progress;
  const out: Vec3[] = [points[0]];
  for (let i = 1; i < points.length; i += 1) {
    const l = lens[i - 1];
    if (want >= l) {
      out.push(points[i]);
      want -= l;
    } else {
      const t = l === 0 ? 0 : want / l;
      out.push([
        points[i - 1][0] + (points[i][0] - points[i - 1][0]) * t,
        points[i - 1][1] + (points[i][1] - points[i - 1][1]) * t,
        points[i - 1][2] + (points[i][2] - points[i - 1][2]) * t,
      ]);
      break;
    }
  }
  return out;
};

// Ek hi line object jo har frame par sirf points badalta hai (naya buffer nahi banta
// har frame — CI ke headless GL mein memory saaf rehti hai).
export const FatLine: React.FC<{
  points: Vec3[];
  width: number;
  color: string;
  opacity?: number;
}> = ({points, width, color, opacity = 1}) => {
  const line = useMemo(() => {
    const geometry = new LineGeometry();
    geometry.setPositions([0, 0, 0, 0, 0, 0.001]);
    const material = new LineMaterial({
      color: new THREE.Color(color).getHex(),
      linewidth: width,
      transparent: true,
      opacity,
      worldUnits: false,
    });
    material.resolution.set(VIDEO.width, VIDEO.height);
    const l = new Line2(geometry, material);
    l.computeLineDistances();
    return {l, material};
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [width, color]);

  useLayoutEffect(() => {
    const flat: number[] = [];
    points.forEach((p) => flat.push(p[0], p[1], p[2]));
    if (flat.length < 6) {
      line.l.visible = false;
      return;
    }
    line.l.visible = true;
    line.l.geometry.setPositions(flat);
    line.l.computeLineDistances();
  }, [points, line]);

  useLayoutEffect(() => {
    line.material.opacity = opacity;
    line.material.transparent = opacity < 1;
  }, [line, opacity]);

  return <primitive object={line.l} />;
};
