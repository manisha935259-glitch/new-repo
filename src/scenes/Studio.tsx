// Studio: environment map (procedural, koi download nahi) + key / fill / rim lights.
// Metal ko kuch reflect karna hi padta hai, warna PBR metal kaala dikhta hai.
import React, {useMemo} from 'react';
import {useThree} from '@react-three/fiber';
import {useEffect} from 'react';
import * as THREE from 'three';
import {COLORS} from '../design/tokens';
import type {Light} from './types';

const warmWhite = () => new THREE.Color(COLORS.white).lerp(new THREE.Color(COLORS.accent), 0.16);

// Chhota equirect gradient: upar softbox (bright), neeche halka, horizon par patli line.
// PMREM se studio jaisi reflections milti hain — koi HDRI file nahi chahiye.
const envTexture = () => {
  const w = 256;
  const h = 128;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, '#3b4454');   // zenith
  g.addColorStop(0.42, '#8d97a8');
  g.addColorStop(0.52, '#b9c1cf'); // horizon
  g.addColorStop(0.75, '#20262f');
  g.addColorStop(1, '#0a0d12');   // floor
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  // do softboxes (upar-aage aur peeche ka side light)
  const soft = (x: number, y: number, rx: number, ry: number, alpha: number) => {
    const rg = ctx.createRadialGradient(x, y, 0, x, y, Math.max(rx, ry));
    rg.addColorStop(0, `rgba(255,250,240,${alpha})`);
    rg.addColorStop(1, 'rgba(255,250,240,0)');
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(rx / Math.max(rx, ry), ry / Math.max(rx, ry));
    ctx.translate(-x, -y);
    ctx.fillStyle = rg;
    ctx.fillRect(x - rx, y - ry, rx * 2, ry * 2);
    ctx.restore();
  };
  soft(w * 0.28, h * 0.18, w * 0.22, h * 0.2, 0.95);
  soft(w * 0.78, h * 0.26, w * 0.16, h * 0.14, 0.5);
  const tex = new THREE.CanvasTexture(canvas);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
};

export const Studio: React.FC<{lights: Light[]; envIntensity?: number}> = ({
  lights,
  envIntensity = 1,
}) => {
  const {gl, scene} = useThree();

  useEffect(() => {
    const tex = envTexture();
    if (!tex) return;
    const pmrem = new THREE.PMREMGenerator(gl);
    pmrem.compileEquirectangularShader();
    const env = pmrem.fromEquirectangular(tex).texture;
    scene.environment = env;
    if ('environmentIntensity' in scene) {
      (scene as unknown as {environmentIntensity: number}).environmentIntensity = envIntensity;
    }
    tex.dispose();
    pmrem.dispose();
    return () => {
      scene.environment = null;
    };
  }, [gl, scene, envIntensity]);

  return (
    <>
      {lights.map((l, i) => {
        const dir = new THREE.Vector3(...l.dir).normalize();
        const pos: [number, number, number] = [dir.x * 120, dir.y * 120, dir.z * 120];
        const color =
          l.kind === 'key'
            ? warmWhite()
            : l.kind === 'rim'
              ? new THREE.Color(COLORS.white).lerp(new THREE.Color(COLORS.accentCool), 0.45)
              : new THREE.Color(COLORS.soft);
        return (
          <directionalLight key={i} position={pos} intensity={l.intensity} color={color} />
        );
      })}
    </>
  );
};

export const useWarmWhite = warmWhite;
