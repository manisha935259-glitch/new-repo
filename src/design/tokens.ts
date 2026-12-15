// Design tokens: sab styles yahin se rang, speed, spacing lenge.
import {Easing} from 'remotion';

export const VIDEO = {
  width: 1920,
  height: 1080,
  fps: 30,
} as const;

export const COLORS = {
  space: '#05070D',
  deep: '#0B1220',
  white: '#F4F6FA',
  soft: '#B8C0CF',
  muted: '#6F7A8F',
  accent: '#E8B76A',
  accentCool: '#7FB2FF',
  line: 'rgba(244,246,250,0.35)',
  shadow: 'rgba(0,0,0,0.55)',
} as const;

export const FONTS = {
  title: '"DM Serif Display", serif',
  elegant: '"Cormorant Garamond", serif',
  body: '"Inter", sans-serif',
  numbers: '"Space Grotesk", sans-serif',
  mono: '"IBM Plex Mono", monospace',
  deva: '"Noto Sans Devanagari", sans-serif',
} as const;

// Safe zone: text isse bahar na jaye (pixels)
export const SAFE = {
  x: 120,
  y: 80,
} as const;

// Timing (seconds mein), sab animation inhi se chalenge
export const TIMING = {
  fast: 0.3,
  base: 0.6,
  slow: 1.0,
  hold: 2.5,
} as const;

// Easing: sirf smooth, koi bounce nahi
export const EASE = {
  smooth: Easing.bezier(0.25, 0.1, 0.25, 1),
  out: Easing.bezier(0.16, 1, 0.3, 1),
  inOut: Easing.bezier(0.65, 0, 0.35, 1),
} as const;

export const sec = (s: number, fps: number = VIDEO.fps): number =>
  Math.round(s * fps);
