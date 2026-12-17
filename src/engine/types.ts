import type React from 'react';
import type {Tone} from '../design/tone';
import type {Dir, TransitionType} from '../styles/transitions/TransitionStyles';
import type {LookName} from '../styles/look/LookStyles';
import type {Word} from '../styles/captions/CaptionStyles';

export type MotionType = 'static' | 'pushin' | 'pullout' | 'pan' | 'tilt3d' | 'handheld';

export type Motion = {
  type: MotionType;
  dir?: 'left' | 'right' | 'up' | 'down'; // pan ke liye
  amount?: number; // zoom/hilne ki matra
};

// Is shot ke AANE ka transition (pichle shot se). dur seconds mein.
export type TransitionSpec = {type: TransitionType; dur?: number; dir?: Dir};

export type Shot = {
  id: string;
  file: string; // 'media/a.jpg', 'media/b.mp4' (public/ ke andar) ya 'placeholder:0'
  dur: number; // seconds (transition ka overlap isi mein shamil hai)
  motion?: Motion; // na do to halka pushin
  transition?: TransitionSpec;
  grade?: LookName;
  credit?: string; // "Image: NASA/JPL"
  startFrom?: number; // video clip kahan se shuru (seconds)
};

// type = text/sequence style ki ID (lowerthird, bignumber, ...) ya 'custom:<id>'
export type Overlay = {
  t_from: number;
  t_to: number;
  type: string;
  props?: Record<string, unknown>;
};

export type CaptionSpec = {
  style: 'clean' | 'reveal' | 'serif' | 'glass' | 'focus';
  words: Word[];
  tone?: Tone;
  scrim?: number;
  maxWords?: number;
};

export type LookSpec = {
  grade?: LookName;
  strength?: number;
  grain?: number;
  letterbox?: number;
  leak?: number;
};

export type AudioSpec = {voice?: string; music?: string; musicVolume?: number};

export type VideoSpec = {
  id: string;
  shots: Shot[];
  overlays?: Overlay[];
  captions?: CaptionSpec;
  look?: LookSpec;
  audio?: AudioSpec;
  // video ke apne custom styles: 'custom:<id>' yahin se load hote hain
  custom?: Record<string, React.ComponentType<any>>;
};
