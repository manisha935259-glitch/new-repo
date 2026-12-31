// SCENE 2 — Earth + true-scale orbit ring (28.5° inclination) + enlarged Hubble marker.
// Earth texture: NASA Blue Marble (public/SCENES.md mein source + licence).
import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {useLoader} from '@react-three/fiber';
import * as THREE from 'three';
import {staticFile} from 'remotion';
import {COLORS} from '../design/tokens';
import {FatLine} from './lines';
import {markerPos, ringPoints} from './orbit';
import type {OrbitScene as Spec} from './types';

const Earth: React.FC<{spec: Spec; t: number}> = ({spec, t}) => {
  const texture = useLoader(THREE.TextureLoader, staticFile(spec.earth.texture));
  const deg = spec.earth.rotation_deg + spec.earth.rotation_per_sec * t;
  return (
    <group rotation={[0, 0, 0]}>
      <mesh rotation={[0, (deg * Math.PI) / 180, 0]}>
        <sphereGeometry args={[spec.earth.radius, 128, 64]} />
        <meshStandardMaterial map={texture} metalness={0} roughness={1} />
      </mesh>
      <mesh scale={1 + spec.earth.rim}>
        <sphereGeometry args={[spec.earth.radius, 96, 48]} />
        <shaderMaterial
          transparent
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.BackSide}
          uniforms={{uColor: {value: new THREE.Color(COLORS.soft)}}}
          vertexShader={`
            varying vec3 vN;
            varying vec3 vP;
            void main() {
              vN = normalize(normalMatrix * normal);
              vec4 mv = modelViewMatrix * vec4(position, 1.0);
              vP = mv.xyz;
              gl_Position = projectionMatrix * mv;
            }
          `}
          fragmentShader={`
            uniform vec3 uColor;
            varying vec3 vN;
            varying vec3 vP;
            void main() {
              float rim = 1.0 - abs(dot(normalize(vN), normalize(-vP)));
              float a = pow(clamp(rim, 0.0, 1.0), 3.5) * 0.62;
              gl_FragColor = vec4(uColor, a);
            }
          `}
        />
      </mesh>
    </group>
  );
};

export const OrbitBody: React.FC<{spec: Spec}> = ({spec}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const ring = useMemo(() => ringPoints(spec), [spec]);
  const m = markerPos(spec, t);
  return (
    <group>
      <Earth spec={spec} t={t} />
      <FatLine points={ring} width={spec.orbit.width} color={COLORS.soft} opacity={spec.orbit.opacity} />
      {/* Hubble marker — asli scale par ye sub-pixel hota, isliye bada kiya gaya
          (screen par "NOT TO SCALE" likha jaata hai). Yahan model nahi hai. */}
      <group position={m}>
        <mesh>
          <sphereGeometry args={[spec.marker.size, 24, 16]} />
          <meshBasicMaterial color={COLORS.accent} />
        </mesh>
        <mesh position={[0, spec.marker.size * 2.6, 0]}>
          <boxGeometry args={[spec.marker.size * 0.2, spec.marker.size * 5.2, spec.marker.size * 0.2]} />
          <meshBasicMaterial color={COLORS.accent} />
        </mesh>
      </group>
    </group>
  );
};
