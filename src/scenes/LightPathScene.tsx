// SCENE 1 — Hubble ka half-section cutaway + light path (Batch 3B).
// Har number spec ke `scene.optics` se aata hai (NASA ya "schematic" mark ke saath).
// Section: bahar brushed silver, andar matte black + baffle rings, wall thickness dikhti hai.
import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import * as THREE from 'three';
import {COLORS} from '../design/tokens';
import {FatLine, partialPoints} from './lines';
import type {LightPathScene as Spec, Vec3} from './types';

// Mirror ki asli surface: sag profile (LatheGeometry jaisa hi) — ray exactly surface par tikta hai
export const surfaceZ = (primary: Spec['optics']['primary'], radius: number) => {
  const rOut = primary.dia / 2;
  return primary.z + primary.sag * Math.pow(radius / rOut, 2);
};

// Ek ray ka raasta 4 legs mein: andar -> primary -> secondary -> hole -> focal plane
export const rayPath = (spec: Spec, radius: number, angle: number): Vec3[][] => {
  const {primary, secondary, instruments} = spec.optics;
  const front = spec.optics.tube.len / 2;
  const x = Math.cos(angle) * radius;
  const y = Math.sin(angle) * radius;
  const hitR = Math.hypot(x, y);
  const hit: Vec3 = [x, y, surfaceZ(primary, hitR)];
  const secR = 0.05; // secondary par axis ke paas
  const sec: Vec3 = [Math.cos(angle) * secR, Math.sin(angle) * secR, secondary.z - 0.032];
  const hole: Vec3 = [Math.cos(angle) * secR, Math.sin(angle) * secR, primary.z];
  const focus: Vec3 = [0, 0, instruments.z + instruments.size[2] / 2 - 0.15];
  return [
    [
      [x, y, front + 0.9],
      hit,
    ],
    [hit, sec],
    [sec, hole],
    [hole, focus],
  ];
};

// ---------- shell (half-section, wall thickness dikhti hai) ----------
const Shell: React.FC<{spec: Spec}> = ({spec}) => {
  const {tube} = spec.optics;
  const rOut = tube.dia / 2;
  const rIn = rOut - tube.wall;
  const len = tube.len;
  const geo = useMemo(() => {
    const half = (r: number) => {
      const g = new THREE.CylinderGeometry(r, r, len, 96, 1, true, Math.PI, Math.PI);
      g.rotateX(Math.PI / 2);
      return g;
    };
    const face = new THREE.PlaneGeometry(len, tube.wall);
    face.rotateY(Math.PI / 2); // lambai Z par, thickness Y par
    return {outer: half(rOut), inner: half(rIn), face};
  }, [rOut, rIn, len, tube.wall]);

  return (
    <group>
      {/* bahar: brushed silver */}
      <mesh geometry={geo.outer}>
        <meshStandardMaterial color={COLORS.soft} metalness={0.92} roughness={0.28} envMapIntensity={1.7} />
      </mesh>
      {/* andar: matte black */}
      <mesh geometry={geo.inner}>
        <meshStandardMaterial
          color="#0E131B"
          metalness={0.12}
          roughness={0.88}
          side={THREE.DoubleSide}
          envMapIntensity={0.55}
        />
      </mesh>
      {/* cut faces — wall thickness */}
      {[1, -1].map((s) => (
        <mesh key={s} geometry={geo.face} position={[0, s * (rIn + tube.wall / 2), 0]}>
          <meshStandardMaterial color={COLORS.soft} metalness={0.9} roughness={0.24} envMapIntensity={1.7} />
        </mesh>
      ))}
      {/* dono sire par annulus — wall thickness end par bhi */}
      {[1, -1].map((s) => (
        <mesh key={`ring${s}`} position={[0, 0, (s * len) / 2]}>
          <ringGeometry args={[rIn, rOut, 96, 1, Math.PI, Math.PI]} />
          <meshStandardMaterial
            color={COLORS.soft}
            metalness={0.9}
            roughness={0.26}
            envMapIntensity={1.7}
            side={THREE.DoubleSide}
          />
        </mesh>
      ))}
      {/* baffle rings: andar ki taraf nikle hue washers (matte black) */}
      {Array.from({length: tube.baffles}).map((_, i) => {
        const z = -len / 2 + (len / (tube.baffles + 1)) * (i + 1);
        return (
          <group key={`b${i}`} position={[0, 0, z]}>
            <mesh>
              <ringGeometry args={[rIn * 0.72, rIn * 0.92, 64, 1, Math.PI, Math.PI]} />
              <meshStandardMaterial
                color="#1B2430"
                metalness={0.3}
                roughness={0.7}
                side={THREE.DoubleSide}
                envMapIntensity={0.8}
              />
            </mesh>
            <mesh>
              <cylinderGeometry args={[rIn * 0.92, rIn * 0.92, 0.05, 64, 1, true, Math.PI, Math.PI]} />
              <meshStandardMaterial
                color="#232D3A"
                metalness={0.3}
                roughness={0.65}
                side={THREE.DoubleSide}
                envMapIntensity={0.8}
              />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

// ---------- primary: concave polished, asli central hole ----------
const Primary: React.FC<{spec: Spec}> = ({spec}) => {
  const {primary} = spec.optics;
  const geo = useMemo(() => {
    const rOut = primary.dia / 2;
    const rIn = primary.hole / 2;
    const pts: THREE.Vector2[] = [];
    const N = 48;
    for (let i = 0; i <= N; i += 1) {
      const r = rIn + ((rOut - rIn) * i) / N;
      pts.push(new THREE.Vector2(r, primary.sag * Math.pow(r / rOut, 2)));
    }
    const g = new THREE.LatheGeometry(pts, 128);
    g.rotateX(Math.PI / 2);
    return g;
  }, [primary]);
  return (
    <group position={[0, 0, primary.z]}>
      <mesh geometry={geo}>
        <meshStandardMaterial
          color={COLORS.white}
          metalness={1}
          roughness={0.06}
          side={THREE.DoubleSide}
          envMapIntensity={1.5}
        />
      </mesh>
      {/* hole ka kinara */}
      <mesh position={[0, 0, 0.004]}>
        <ringGeometry args={[primary.hole / 2, primary.hole / 2 + 0.012, 96]} />
        <meshStandardMaterial color={COLORS.white} metalness={0.9} roughness={0.3} side={THREE.DoubleSide} />
      </mesh>
      {/* mirror cell ka kinara (bezel) */}
      <mesh position={[0, 0, primary.sag]}>
        <ringGeometry args={[primary.dia / 2, primary.dia / 2 + 0.05, 96]} />
        <meshStandardMaterial color={COLORS.soft} metalness={0.85} roughness={0.35} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

// ---------- secondary: clear disc, thin struts ----------
const Secondary: React.FC<{spec: Spec}> = ({spec}) => {
  const {secondary, tube} = spec.optics;
  const struts = useMemo(() => {
    return [0, 1, 2].map((i) => {
      const a = (i * Math.PI * 2) / 3 + Math.PI / 2;
      const rOut = tube.dia / 2 - tube.wall;
      const from = new THREE.Vector3(Math.cos(a) * rOut, Math.sin(a) * rOut, secondary.z - 1.6);
      const to = new THREE.Vector3(Math.cos(a) * 0.14, Math.sin(a) * 0.14, secondary.z);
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
        <cylinderGeometry args={[secondary.dia / 2, secondary.dia / 2, 0.06, 64]} />
        <meshStandardMaterial color={COLORS.white} metalness={1} roughness={0.08} envMapIntensity={1.4} />
      </mesh>
      <mesh position={[0, 0, secondary.z - 0.033]} rotation={[0, 0, 0]}>
        <ringGeometry args={[secondary.dia / 2, secondary.dia / 2 + 0.02, 64]} />
        <meshStandardMaterial color={COLORS.soft} metalness={0.85} roughness={0.35} side={THREE.DoubleSide} />
      </mesh>
      {struts.map((s, i) => (
        <mesh key={i} position={s.mid} quaternion={s.q}>
          <cylinderGeometry args={[0.014, 0.014, s.len, 8]} />
          <meshStandardMaterial color={COLORS.soft} metalness={0.7} roughness={0.4} />
        </mesh>
      ))}
    </group>
  );
};

// ---------- instruments: ek dark housing + ek focal plane (grey boxes nahi) ----------
const InstrumentBay: React.FC<{spec: Spec}> = ({spec}) => {
  const {instruments} = spec.optics;
  const [sx, sy, sz] = instruments.size;
  const planeZ = sz / 2 - 0.15;
  return (
    <group position={[0, 0, instruments.z]}>
      <mesh>
        <boxGeometry args={[sx, sy, sz]} />
        <meshStandardMaterial color="#191F28" metalness={0.3} roughness={0.72} envMapIntensity={0.7} />
      </mesh>
      {/* ek focal plane */}
      <mesh position={[0, 0, planeZ]}>
        <circleGeometry args={[0.22, 64]} />
        <meshStandardMaterial color={COLORS.white} metalness={0.6} roughness={0.25} side={THREE.DoubleSide} />
      </mesh>
      <mesh position={[0, 0, planeZ]}>
        <ringGeometry args={[0.22, 0.26, 64]} />
        <meshStandardMaterial color={COLORS.soft} metalness={0.7} roughness={0.35} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

// ---------- rays: 2 symmetric, 4 px, leg by leg + moving head ----------
const Rays: React.FC<{spec: Spec; t: number}> = ({spec, t}) => {
  const {rays} = spec;
  const paths = rays.radius.map((r, i) =>
    rayPath(spec, r, ((rays.azimuth_deg[i % rays.azimuth_deg.length] ?? 22) * Math.PI) / 180),
  );
  const legs: {points: Vec3[]; accent: boolean; head?: Vec3; key: string}[] = [];
  rays.steps.forEach((step, si) => {
    if (t < step.at) return;
    const p = Math.min(1, (t - step.at) / step.draw);
    const accent = p < 1;
    paths.forEach((segs, ri) => {
      if (!segs[si]) return;
      const pts = partialPoints(segs[si], p);
      if (pts.length > 1) {
        legs.push({points: pts, accent, head: accent ? pts[pts.length - 1] : undefined, key: `${si}-${ri}`});
      }
    });
  });
  return (
    <group>
      {legs.map((l) => (
        <group key={l.key}>
          <FatLine
            points={l.points}
            width={rays.width}
            color={l.accent ? COLORS.accent : COLORS.white}
            opacity={l.accent ? 1 : 0.4}
          />
          {l.head && (
            <mesh position={l.head}>
              <sphereGeometry args={[rays.head, 16, 12]} />
              <meshBasicMaterial color={COLORS.accent} />
            </mesh>
          )}
        </group>
      ))}
    </group>
  );
};

export const LightPathBody: React.FC<{spec: Spec}> = ({spec}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <group>
      <Shell spec={spec} />
      <Primary spec={spec} />
      <Secondary spec={spec} />
      <InstrumentBay spec={spec} />
      <Rays spec={spec} t={frame / fps} />
    </group>
  );
};
