import React from 'react';
import {AbsoluteFill} from 'remotion';
import {TONES} from './tone';
import type {Tone} from './tone';

export type ScrimAt =
  | 'left'
  | 'right'
  | 'top'
  | 'bottom'
  | 'center'
  | {x: number; y: number};

// Text ke peeche halka gradient: photo dhundhli nahi hoti, text padhne layak rehta hai.
export const Scrim: React.FC<{
  at: ScrimAt;
  tone?: Tone;
  strength?: number;
  opacity?: number;
}> = ({at, tone = 'light', strength = 0.5, opacity = 1}) => {
  if (strength <= 0) return null;
  const c = TONES[tone].scrim;
  const a = (n: number) => `rgba(${c},${(strength * n).toFixed(3)})`;

  let background: string;
  if (at === 'left') {
    background = `linear-gradient(to right, ${a(1)} 0%, ${a(0.6)} 30%, ${a(0)} 65%)`;
  } else if (at === 'right') {
    background = `linear-gradient(to left, ${a(1)} 0%, ${a(0.6)} 30%, ${a(0)} 65%)`;
  } else if (at === 'top') {
    background = `linear-gradient(to bottom, ${a(1)} 0%, ${a(0.55)} 25%, ${a(0)} 55%)`;
  } else if (at === 'bottom') {
    background = `linear-gradient(to top, ${a(1)} 0%, ${a(0.55)} 28%, ${a(0)} 60%)`;
  } else if (at === 'center') {
    background = `radial-gradient(ellipse at center, ${a(1)} 0%, ${a(0.5)} 45%, ${a(0)} 80%)`;
  } else {
    background = `radial-gradient(circle at ${at.x}px ${at.y}px, ${a(1)} 0px, ${a(0.5)} 220px, ${a(0)} 480px)`;
  }

  return <AbsoluteFill style={{background, opacity, pointerEvents: 'none'}} />;
};
