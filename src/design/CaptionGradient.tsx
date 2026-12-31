import React from 'react';
import {AbsoluteFill} from 'remotion';
import {COLORS, VIDEO} from './tokens';

// DESIGN.md Batch 2: caption ke peeche ek hi gradient — koi box nahi.
// #05070D, upar 0% se neeche 70%, frame ke bottom 28% mein.
export const CAPTION_GRADIENT_H = 0.28;
export const CAPTION_GRADIENT_MAX = 0.7;

const rgb = (hex: string) => {
  const h = hex.replace('#', '');
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
};

export const CaptionGradient: React.FC<{strength?: number}> = ({strength = 1}) => {
  const s = Math.max(0, Math.min(1, strength));
  if (s <= 0) return null;
  const [r, g, b] = rgb(COLORS.space);
  const a = (CAPTION_GRADIENT_MAX * s).toFixed(3);
  const h = Math.round(VIDEO.height * CAPTION_GRADIENT_H);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: h,
          background: `linear-gradient(to bottom, rgba(${r},${g},${b},0) 0%, rgba(${r},${g},${b},${a}) 100%)`,
        }}
      />
    </AbsoluteFill>
  );
};
