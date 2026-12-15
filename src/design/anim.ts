// Animation helpers: sab text, caption aur transition styles yahi use karenge.
import {interpolate} from 'remotion';
import {EASE, VIDEO} from './tokens';

type EasingFn = (t: number) => number;

// 0 se 1 tak progress (easing ke saath). startSec/durSec seconds mein.
export const progress = (
  frame: number,
  startSec: number,
  durSec: number,
  easing: EasingFn = EASE.out,
  fps: number = VIDEO.fps,
): number =>
  interpolate(frame, [startSec * fps, (startSec + durSec) * fps], [0, 1], {
    easing,
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

// Andar aana, rukna, bahar jana: ek hi value (0 se 1 se 0).
export const inOut = (
  frame: number,
  totalSec: number,
  inSec: number = 0.6,
  outSec: number = 0.5,
  fps: number = VIDEO.fps,
): number => {
  const enter = progress(frame, 0, inSec, EASE.out, fps);
  const exit = 1 - progress(frame, totalSec - outSec, outSec, EASE.inOut, fps);
  return Math.min(enter, exit);
};

// p (0 se 1) ko from se to ke beech badalna.
export const lerp = (p: number, from: number, to: number): number =>
  from + (to - from) * p;

// Number ko 1,234 jaisa dikhana.
export const formatNumber = (n: number, decimals: number = 0): string =>
  n.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
