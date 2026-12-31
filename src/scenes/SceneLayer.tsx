// Batch 3B scene layer: three.js canvas (ACES + PBR + studio env), ek continuous camera
// move, JSON se aaye labels, aur model ka credit screen par.
import React, {useLayoutEffect} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {COLORS, FONTS, SAFE} from '../design/tokens';
import {poseAt} from './geom';
import {LabelLayer} from './LabelLayer';
import {LightPathBody} from './LightPathScene';
import {ModelBody} from './ModelScene';
import {OrbitBody} from './OrbitScene';
import {Studio} from './Studio';
import type {CameraMove, Scene} from './types';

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
    cam.near = 0.02;
    cam.far = 4000;
    cam.lookAt(pose.target[0], pose.target[1], pose.target[2]);
    cam.updateProjectionMatrix();
  }, [camera, pose.pos, pose.target, pose.fov]);
  return null;
};

const Body: React.FC<{scene: Scene}> = ({scene}) => {
  if (scene.kind === 'lightpath') return <LightPathBody spec={scene} />;
  if (scene.kind === 'orbit') return <OrbitBody spec={scene} />;
  return <ModelBody spec={scene} />;
};

const Canvas: React.FC<{scene: Scene; dur: number; fade?: number}> = ({scene, dur, fade = 1}) => {
  const start = poseAt(scene.camera, 0);
  return (
    <div style={{position: 'absolute', inset: 0, opacity: fade}}>
      <ThreeCanvas
        width={1920}
        height={1080}
        style={{position: 'absolute', inset: 0}}
        camera={{fov: start.fov, position: start.pos, near: 0.02, far: 4000}}
        gl={{antialias: true, toneMapping: THREE.ACESFilmicToneMapping}}
        onCreated={({gl}) => {
          gl.toneMapping = THREE.ACESFilmicToneMapping;
          gl.toneMappingExposure = scene.exposure;
        }}
      >
        <Studio lights={scene.lights} envIntensity={scene.env_intensity} />
        <Rig move={scene.camera} dur={dur} />
        <Body scene={scene} />
      </ThreeCanvas>
    </div>
  );
};

// Model ka credit screen par (Batch 3B: licence ke saath credit dikhana zaroori)
const Credit: React.FC<{text: string}> = ({text}) => (
  <div
    style={{
      position: 'absolute',
      left: SAFE.x,
      top: SAFE.y - 22,
      fontFamily: FONTS.mono,
      fontSize: 18,
      letterSpacing: 1.2,
      color: COLORS.soft,
      opacity: 0.78,
      whiteSpace: 'nowrap',
    }}
  >
    {text}
  </div>
);

export const SceneLayer: React.FC<{scene: Scene; dur: number}> = ({scene, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const exterior = scene.kind === 'lightpath' ? scene.exterior : undefined;
  // Cross-fade: exterior (NASA model) upar ki canvas par, cutaway neeche — opacity 1 -> 0
  let fade = 1;
  if (exterior) {
    const a = exterior.fade_from;
    const b = exterior.fade_to;
    fade = t <= a ? 1 : t >= b ? 0 : 1 - (t - a) / (b - a);
  }
  return (
    <AbsoluteFill style={{background: scene.background}}>
      <Canvas scene={scene} dur={dur} />
      {exterior && t < exterior.fade_to && (
        <Canvas scene={{...scene, kind: 'model', model: scene.model} as Scene} dur={dur} fade={fade} />
      )}
      <LabelLayer scene={scene} dur={dur} />
      {scene.credits ? <Credit text={scene.credits} /> : null}
    </AbsoluteFill>
  );
};
