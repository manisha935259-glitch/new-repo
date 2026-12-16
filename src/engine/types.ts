export type Motion = {type: 'none' | 'pushin' | 'pullout' | 'pan' | 'handheld' | string; dir?: string; amount?: number};
export type Cut = {type: string; dur?: number; dir?: 'left' | 'right' | 'up' | 'down'};
export type Shot = {beat_id: string; file: string; dur: number; motion?: Motion; transition?: Cut};
export type Overlay = {
  t_from: number; t_to: number; type: string;
  text?: string; side?: 'left' | 'right'; tone?: 'light' | 'dark'; scrim?: boolean;
  props?: Record<string, unknown>;
};
export type Word = {text: string; start: number; end: number};
export type Style = {
  caption?: 'clean' | 'reveal' | 'serif' | 'glass' | 'focus' | 'none';
  look?: {grade?: string; strength?: number; grain?: number; letterbox?: unknown; leak?: unknown};
  audio?: string;
  voiceSec?: number;
};
