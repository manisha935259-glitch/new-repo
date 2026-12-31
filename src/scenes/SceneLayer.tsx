// Batch 3 ka scene layer: three.js canvas (ACES + PBR), ek sun key + 15% fill,
// ek continuous camera move, aur JSON se aaye labels.
import React, {useLayoutEffect} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {COLORS} from '../design/tokens';
import {poseAt} from './geom';
import {LabelLayer} from './LabelLayer';
import {LightPathBody} from './LightPathScene';
import {OrbitBody} from './OrbitScene';
import type {CameraMove, Light, Scene, Vec3} from './types';

const warmWhite = () => new THREE.Color(COLORS.white).lerp(new THREE.Color(COLORS.accent), 0.18);

const Lights: React.FC<{lights: Light[]}> = ({lights}) => (
  <>
    {lights.map((l, i) => {
      const dir = new THREE.Vector3(...l.dir).normalize();
      const pos: Vec3 = [dir.x * 100, dir.y * 100, dir.z * 100];
      const color =
        l.kind === 'key'
          ? warmWhite()
          : new THREE.Color(COLORS.soft);
      return (
        <directionalLight
          key={i}
          position={pos}
          intensity={l.intensity}
          color={color}
        />
      );
    })}
  </>
);

// Har frame camera JSON se set hoti hai — koi clock, koi random nahi (sirf frame).
const Rig: React.FC<{move: CameraMove; dur: number}> = ({move, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {camera} = useThree();
  const t = Math.min(1, Math.max(0, frame / fps / Math.max(dur, 0.001)));
  const pose = poseAt(move, t);
  useLayoutEffect(() => {
    const cam = camera as THREE.PerspectiveCamera;
    cam.position.set(pose.pos[0], pose.pos[1], pose.pos[2]);
    cam.fov = pose.fov;
    cam.near = 0.05;
    cam.far = 4000;
    cam.lookAt(pose.target[0], pose.target[1], pose.target[2]);
    cam.updateProjectionMatrix();
  }, [camera, pose.pos, pose.target, pose.fov]);
  return null;
};

export const SceneLayer: React.FC<{scene: Scene; dur: number}> = ({scene, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = Math.min(1, Math.max(0, frame / fps / Math.max(dur, 0.001)));
  const start = poseAt(scene.camera, t);
  return (
    <AbsoluteFill style={{background: scene.background}}>
      <ThreeCanvas
        width={1920}
        height={1080}
        style={{position: 'absolute', inset: 0}}
        camera={{fov: start.fov, position: start.pos, near: 0.05, far: 4000}}
        gl={{antialias: true, toneMapping: THREE.ACESFilmicToneMapping}}
        onCreated={({gl}) => {
          gl.toneMapping = THREE.ACESFilmicToneMapping;
          gl.toneMappingExposure = scene.exposure;
        }}
      >
        <Lights lights={scene.lights} />
        <Rig move={scene.camera} dur={dur} />
        {scene.kind === 'lightpath' ? <LightPathBody spec={scene} /> : <OrbitBody spec={scene} />}
      </ThreeCanvas>
      <LabelLayer scene={scene} dur={dur} />
    </AbsoluteFill>
  );
};
