import {COLORS} from './tokens';

export type Tone = 'light' | 'dark';

// light = andheri photo par safed text, dark = ujli photo par kaala text
export const TONES = {
  light: {
    primary: COLORS.white,
    secondary: COLORS.soft,
    accent: COLORS.accent,
    line: 'rgba(244,246,250,0.35)',
    shadow: 'rgba(0,0,0,0.55)',
    scrim: '5,7,13',
  },
  dark: {
    primary: '#0A0F1A',
    secondary: '#2B3548',
    accent: '#9A6A1A',
    line: 'rgba(10,15,26,0.45)',
    shadow: 'rgba(255,255,255,0.45)',
    scrim: '244,246,250',
  },
} as const;
