// NASA model loader: GLB (Draco + webp textures) ko normalize karke deta hai.
// Model ka bounding box se center + scale — scene JSON sirf fit_size deta hai.
import {useMemo} from 'react';
import {staticFile} from 'remotion';
import {useLoader} from '@react-three/fiber';
import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/examples/jsm/loaders/DRACOLoader.js';

let draco: DRACOLoader | null = null;
const getDraco = () => {
  if (!draco) {
    draco = new DRACOLoader();
    draco.setDecoderPath(staticFile('draco/'));
  }
  return draco;
};

export const useNasaModel = (url: string, fitSize: number) => {
  const gltf = useLoader(GLTFLoader, staticFile(url), (loader) => {
    (loader as GLTFLoader).setDRACOLoader(getDraco());
  });
  return useMemo(() => {
    const root = gltf.scene.clone(true);
    const box = new THREE.Box3().setFromObject(root);
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    const longest = Math.max(size.x, size.y, size.z) || 1;
    root.position.set(-center.x, -center.y, -center.z);
    const inner = new THREE.Group();
    inner.add(root);
    inner.scale.setScalar(fitSize / longest);
    const outer = new THREE.Group();
    outer.add(inner);
    return {object: outer, size: size.toArray() as [number, number, number]};
  }, [gltf, fitSize]);
};
