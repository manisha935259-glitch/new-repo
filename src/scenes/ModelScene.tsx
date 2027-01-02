// Official NASA model (pipeline/models/fetch.py se, manifest.json mein licence ke saath).
// Model ki jagah, size aur tilt scene JSON se aate hain — yahan sirf apply hote hain.
import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {useNasaModel} from './nasaModel';
import type {ModelScene as Spec, ModelSpec} from './types';

const DEG = Math.PI / 180;

export const ModelGroup: React.FC<{model: ModelSpec}> = ({model}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const {object} = useNasaModel(model.url, model.fit_size);
  const spin = model.rotation_deg + (model.spin_deg_per_sec ?? 0) * t;
  return (
    <group position={model.position}>
      <group rotation={model.tilt_deg.map((d) => d * DEG) as [number, number, number]}>
        <group rotation={[0, spin * DEG, 0]}>
          <primitive object={object} />
        </group>
      </group>
    </group>
  );
};

export const ModelBody: React.FC<{spec: Spec}> = ({spec}) => <ModelGroup model={spec.model} />;
