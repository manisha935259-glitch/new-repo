// SCENE 2 — orbit: Blue Marble (din + raat), patli atmosphere, ring jo Earth ke peeche
// chhupta hai, aur NASA model ring par chalta hua (peeche fading trail).
import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig, staticFile} from 'remotion';
import {useLoader} from '@react-three/fiber';
import * as THREE from 'three';
import {COLORS} from '../design/tokens';
import {FatLine} from './lines';
import {useNasaModel} from './nasaModel';
import type {OrbitScene as Spec, Vec3} from './types';

const DEG = Math.PI / 180;

export const onRing = (deg: number, radius: number, incDeg: number): Vec3 => {
  const a = deg * DEG;
  const i = incDeg * DEG;
  const x = Math.cos(a) * radius;
  const ys = Math.sin(a) * radius;
  // orbit plane equator se 28.5 deg jhuka hai (scene_geom.marker_pos jaisa hi ganit)
  return [x, ys * Math.sin(i), -ys * Math.cos(i)];
};

const ringPoints = (radius: number, incDeg: number, steps = 240): Vec3[] =>
  Array.from({length: steps + 1}).map((_, k) => onRing((360 * k) / steps, radius, incDeg));

// Raat ki taraf: din ke texture ke upar additive city lights, sirf suraj se door hisse par
const nightMaterial = (map: THREE.Texture, sun: THREE.Vector3, gain: number) =>
  new THREE.ShaderMaterial({
    uniforms: {uNight: {value: map}, uSun: {value: sun}, uGain: {value: gain}},
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vN;
      void main() {
        vUv = uv;
        vN = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: `
      uniform sampler2D uNight;
      uniform vec3 uSun;
      uniform float uGain;
      varying vec2 vUv;
      varying vec3 vN;
      void main() {
        float lit = dot(normalize(vN), normalize(uSun));
        float night = smoothstep(0.06, -0.30, lit);
        vec3 c = texture2D(uNight, vUv).rgb;
        gl_FragColor = vec4(c * night * uGain, 1.0);
      }`,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthWrite: false,
  });

const atmosphereMaterial = (power: number, strength: number) =>
  new THREE.ShaderMaterial({
    uniforms: {uPower: {value: power}, uStrength: {value: strength}},
    vertexShader: `
      varying vec3 vN;
      varying vec3 vV;
      void main() {
        vec4 world = modelMatrix * vec4(position, 1.0);
        vN = normalize(mat3(modelMatrix) * normal);
        vV = normalize(cameraPosition - world.xyz);
        gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: `
      uniform float uPower;
      uniform float uStrength;
      varying vec3 vN;
      varying vec3 vV;
      void main() {
        float rim = pow(clamp(1.0 - dot(vN, vV), 0.0, 1.0), uPower);
        gl_FragColor = vec4(vec3(0.85, 0.92, 1.0) * rim * uStrength, rim);
      }`,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
  });

const Earth: React.FC<{spec: Spec}> = ({spec}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const {earth, lights} = spec;
  const day = useLoader(THREE.TextureLoader, staticFile(earth.day_texture));
  const night = useLoader(THREE.TextureLoader, staticFile(earth.night_texture));
  const sun = useMemo(() => {
    const key = lights.find((l) => l.kind === 'key') ?? lights[0];
    return new THREE.Vector3(...key.dir).normalize();
  }, [lights]);
  useMemo(() => {
    day.colorSpace = THREE.SRGBColorSpace;
    night.colorSpace = THREE.SRGBColorSpace;
    day.anisotropy = 8;
  }, [day, night]);
  const nightMat = useMemo(() => nightMaterial(night, sun, earth.night_gain ?? 1), [night, sun, earth.night_gain]);
  const atm = earth.atmosphere;
  const atmIn = useMemo(() => atmosphereMaterial(atm.inner.power, atm.inner.strength), [atm]);
  const atmOut = useMemo(() => atmosphereMaterial(atm.outer.power, atm.outer.strength), [atm]);
  const spin = (earth.rotation_deg + earth.rotation_per_sec * t) * DEG;

  return (
    <group>
      <mesh rotation={[0, spin, 0]}>
        <sphereGeometry args={[earth.radius, 160, 96]} />
        <meshStandardMaterial map={day} roughness={1} metalness={0} envMapIntensity={0} />
      </mesh>
      <mesh rotation={[0, spin, 0]} scale={1.0015}>
        <sphereGeometry args={[earth.radius, 160, 96]} />
        <primitive object={nightMat} attach="material" />
      </mesh>
      <mesh scale={atm.inner.scale}>
        <sphereGeometry args={[earth.radius, 96, 64]} />
        <primitive object={atmIn} attach="material" />
      </mesh>
      <mesh scale={atm.outer.scale}>
        <sphereGeometry args={[earth.radius, 96, 64]} />
        <primitive object={atmOut} attach="material" />
      </mesh>
    </group>
  );
};

// Ring ke peeche Earth: depthTest on (default) — ring Earth ke andar se nahi dikhta
const Ring: React.FC<{spec: Spec}> = ({spec}) => {
  const radius = spec.earth.radius * spec.orbit.radius_ratio;
  const pts = useMemo(() => ringPoints(radius, spec.orbit.inclination_deg), [radius, spec.orbit.inclination_deg]);
  return <FatLine points={pts} width={spec.orbit.width} color={COLORS.white} opacity={spec.orbit.opacity} />;
};

const Hubble: React.FC<{spec: Spec}> = ({spec}) => {
  const {object: model} = useNasaModel(spec.model.url, spec.model.fit_size);
  const {marker} = spec;
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const radius = spec.earth.radius * spec.orbit.radius_ratio;
  const inc = spec.orbit.inclination_deg;
  const deg = marker.start_deg + marker.deg_per_sec * t;
  const pos = onRing(deg, radius, inc);
  const trail = Array.from({length: marker.trail_steps}).map((_, i) => {
    const k = (i + 1) / marker.trail_steps;
    const p = onRing(deg - marker.trail_deg * k, radius, inc);
    return {p, k};
  });
  return (
    <group>
      {trail.map((s, i) => (
        <mesh key={i} position={s.p}>
          <sphereGeometry args={[marker.size * (0.32 + 0.45 * (1 - s.k)), 10, 8]} />
          <meshBasicMaterial color={COLORS.white} transparent opacity={0.5 * (1 - s.k) + 0.05} />
        </mesh>
      ))}
      <group position={pos} rotation={spec.model.tilt_deg.map((d) => d * DEG) as [number, number, number]}>
        <group rotation={[0, (spec.model.rotation_deg * Math.PI) / 180, 0]}>
          <primitive object={model} />
        </group>
      </group>
    </group>
  );
};

export const OrbitBody: React.FC<{spec: Spec}> = ({spec}) => (
  <group>
    <Earth spec={spec} />
    <Ring spec={spec} />
    <Hubble spec={spec} />
  </group>
);
