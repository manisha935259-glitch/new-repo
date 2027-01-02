import type React from 'react';
import type {Tone} from '../design/tone';
import type {Dir, TransitionType} from '../styles/transitions/TransitionStyles';
import type {LookName} from '../styles/look/LookStyles';
import type {Word} from '../styles/captions/CaptionStyles';

export type MotionType = 'static' | 'pushin' | 'pullout' | 'pan' | 'tilt3d' | 'handheld';

export type Motion = {
  type: MotionType;
  dir?: 'left' | 'right' | 'up' | 'down'; // pan ke liye
  amount?: number; // zoom/hilne ki matra (max 0.08 - DESIGN.md)
  ease?: 'linear' | 'smooth'; // camera linear chalta hai (DESIGN.md)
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
  // crop: 0 = image ka upar ka hissa dikhao, 0.5 = center (default)
  crop?: number;
  // Batch 3: 3D scene. file = 'scene:<kind>', poora JSON block yahan.
  scene?: unknown;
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

// SFX ek jagah: at = seconds, file = public/ ke andar
export type SfxCue = {at: number; file: string; volume?: number};

export type AudioSpec = {
  voice?: string;
  voiceVolume?: number; // default 1
  // Voice file ke tukde: chapter card ki chuppi par audio rukta hai.
  // File badalti nahi, render ke waqt `start` se `dur` tak bajti hai, `at` par.
  voiceParts?: {at: number; start: number; dur: number}[];
  music?: string;
  musicVolume?: number; // base volume, default 0.25
  fadeIn?: number; // music fade-in (seconds)
  fadeOut?: number; // music fade-out (seconds, video ke aakhir mein)
  // Ducking: awaaz ke time music dheema. segments na do to captions ke words se nikalta hai.
  duck?: {
    amount?: number; // dheema hokar base ka itna hissa (0.35 = 35%)
    attack?: number; // dheema hone mein lagne wala samay
    release?: number; // wapas tez hone mein lagne wala samay
    segments?: [number, number][]; // [shuru, khatam] seconds
  };
  sfx?: SfxCue[];
  // Har transition ke shuru par apne aap SFX
  autoSfx?: {transition?: string; volume?: number};
};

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
