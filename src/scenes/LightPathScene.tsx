// SCENE 1 — Hubble ka clean engineering cutaway + light path.
// Har number spec ke `scene.optics` se aata hai (NASA ya "schematic" mark ke saath).
import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import * as THREE from 'three';
import {COLORS} from '../design/tokens';
import {FatLine, partialPoints} from './lines';
import type {LightPathScene as Spec, Vec3} from './types';

// Ek ray ka poora raasta:
//  1. aage se andar -> primary mirror
//  2. primary -> secondary (converge)
//  3. secondary -> wapas primary ke beech ke hole se -> focus
//  4. focus -> instruments
export const rayPath = (spec: Spec, radius: number, angle: number): Vec3[][] => {
  const {primary, secondary, instruments} = spec.optics;
  const front = spec.optics.tube.len / 2;
  const x = Math.cos(angle) * radius;
  const y = Math.sin(angle) * radius;
  const hit: Vec3 = [x, y, primary.z];
  const sec: Vec3 = [Math.cos(angle) * 0.06, Math.sin(angle) * 0.06, secondary.z];
  const focus: Vec3 = [0, 0, (primary.z + instruments.z) / 2 + 0.2];
  const bay: Vec3 = [x * 0.35, y * 0.35, instruments.z + instruments.size[2] / 2];
  return [
    [
      [x, y, front + 1.2],
      hit,
    ],
    [hit, sec],
    [sec, focus],
    [focus, bay],
  ];
};

const CutTube: React.FC<{spec: Spec}> = ({spec}) => {
  const {tube} = spec.optics;
  const geo = useMemo(() => {
    // Khula tube: near side kata hua, taaki andar ka light path dikhe
    const g = new THREE.CylinderGeometry(
      tube.dia / 2,
      tube.dia / 2,
      tube.len,
      64,
      1,
      true,
      Math.PI * 0.5 + (tube.cut * Math.PI) / 2,
      Math.PI * 2 - tube.cut * Math.PI,
    );
    g.rotateX(Math.PI / 2);
    return g;
  }, [tube]);
  return (
    <mesh geometry={geo}>
      <meshStandardMaterial
        color={COLORS.soft}
        metalness={0.25}
        roughness={0.62}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
};

const PrimaryMirror: React.FC<{spec: Spec}> = ({spec}) => {
  const {primary} = spec.optics;
  const geo = useMemo(() => {
    const rOut = primary.dia / 2;
    const rIn = primary.hole / 2;
    const pts: THREE.Vector2[] = [];
    const N = 40;
    for (let i = 0; i <= N; i += 1) {
      const r = rIn + ((rOut - rIn) * i) / N;
      const sag = primary.sag * Math.pow(r / rOut, 2);
      pts.push(new THREE.Vector2(r, sag));
    }
    const g = new THREE.LatheGeometry(pts, 72);
    g.rotateX(Math.PI / 2); // axis Z par
    return g;
  }, [primary]);
  return (
    <mesh geometry={geo} position={[0, 0, primary.z]}>
      <meshPhysicalMaterial
        color={COLORS.white}
        metalness={0.55}
        roughness={0.28}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
};

const SecondaryMirror: React.FC<{spec: Spec}> = ({spec}) => {
  const {secondary, tube} = spec.optics;
  const struts = useMemo(() => {
    return [0, 1, 2, 3].map((i) => {
      const a = (i * Math.PI) / 2 + Math.PI / 4;
      const r = tube.dia / 2 - 0.05;
      const from = new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, secondary.z - 1.1);
      const to = new THREE.Vector3(Math.cos(a) * 0.16, Math.sin(a) * 0.16, secondary.z);
      const mid = from.clone().add(to).multiplyScalar(0.5);
      const len = from.distanceTo(to);
      const q = new THREE.Quaternion().setFromUnitVectors(
        new THREE.Vector3(0, 0, 1),
        to.clone().sub(from).normalize(),
      );
      return {mid: mid.toArray() as Vec3, q, len};
    });
  }, [secondary, tube]);
  return (
    <group>
      <mesh position={[0, 0, secondary.z]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[secondary.dia / 2, secondary.dia / 2, 0.06, 48]} />
        <meshPhysicalMaterial color={COLORS.white} metalness={0.55} roughness={0.28} />
      </mesh>
      {struts.map((s, i) => (
        <mesh key={i} position={s.mid} quaternion={s.q}>
          <cylinderGeometry args={[0.018, 0.018, s.len, 10]} />
          <meshStandardMaterial color={COLORS.muted} metalness={0.3} roughness={0.6} />
        </mesh>
      ))}
    </group>
  );
};

const Instruments: React.FC<{spec: Spec}> = ({spec}) => {
  const {instruments} = spec.optics;
  const [sx, sy, sz] = instruments.size;
  const all: Vec3[] = [
    [-(sx / 2 + 0.06), -(sy / 2 + 0.06), 0],
    [sx / 2 + 0.06, -(sy / 2 + 0.06), 0],
    [-(sx / 2 + 0.06), sy / 2 + 0.06, 0],
    [sx / 2 + 0.06, sy / 2 + 0.06, 0],
  ];
  return (
    <group position={[0, 0, instruments.z]}>
      {all.slice(0, instruments.count).map((b, i) => (
        <mesh key={i} position={b}>
          <boxGeometry args={[sx, sy, sz]} />
          <meshStandardMaterial color={COLORS.soft} metalness={0.35} roughness={0.6} />
        </mesh>
      ))}
    </group>
  );
};

// Rays: 4 step, narration ke saath ek-ek karke khinchti hain. Jo step abhi khinch
// raha hai wahi screen ka ek accent element hai; purane steps white (ek accent rule).
const Rays: React.FC<{spec: Spec; t: number}> = ({spec, t}) => {
  const {rays} = spec;
  const angle = Math.PI * 0.25;
  const paths = rays.radius.map((r) => rayPath(spec, r, angle));
  const drawn: {points: Vec3[]; accent: boolean; key: string}[] = [];
  rays.steps.forEach((step, si) => {
    if (t < step.at) return;
    const p = Math.min(1, (t - step.at) / step.draw);
    const accent = p < 1;
    paths.forEach((segs, ri) => {
      drawn.push({points: partialPoints(segs[si], p), accent, key: `${si}-${ri}`});
    });
  });
  return (
    <group>
      {drawn.map((l) => (
        <FatLine
          key={l.key}
          points={l.points}
          width={rays.width}
          color={l.accent ? COLORS.accent : COLORS.soft}
          opacity={l.accent ? 1 : 0.5}
        />
      ))}
    </group>
  );
};

// Cutaway ka kinara: 2 px lines (technical drawing), isse shell padhna aasan hota hai
const CutEdges: React.FC<{spec: Spec}> = ({spec}) => {
  const {tube} = spec.optics;
  const r = tube.dia / 2;
  const l = tube.len / 2;
  const a = r * Math.SQRT1_2;
  return (
    <group>
      <FatLine points={[[a, a, -l], [a, a, l]]} width={2} color={COLORS.line} opacity={0.7} />
      <FatLine points={[[a, -a, -l], [a, -a, l]]} width={2} color={COLORS.line} opacity={0.7} />
    </group>
  );
};

const Axis: React.FC<{spec: Spec}> = ({spec}) => (
  <FatLine
    points={[
      [0, 0, spec.optics.tube.len / 2],
      [0, 0, spec.optics.instruments.z],
    ]}
    width={2}
    color={COLORS.line}
    opacity={0.45}
  />
);

export const LightPathBody: React.FC<{spec: Spec}> = ({spec}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <group>
      <CutTube spec={spec} />
      <CutEdges spec={spec} />
      <PrimaryMirror spec={spec} />
      <SecondaryMirror spec={spec} />
      <Instruments spec={spec} />
      <Axis spec={spec} />
      <Rays spec={spec} t={frame / fps} />
    </group>
  );
};
