import type {VideoSpec} from '../engine/types';
import type {Word} from '../styles/captions/CaptionStyles';
import {markWords, parseMarked} from '../styles/captions/CaptionStyles';

// Demo: voice ki jagah har shabd ka time nakli (0.5 sec) rakha hai
const MARKED =
  '[Voyager] ek rocket *utha*, aur 1977 se *safar* shuru ho gaya, jo aaj bhi chal raha hai. Aaj wo 24,500,000,000 km door hai, aur abhi bhi *sunta* hai.';

const clean = parseMarked(MARKED)
  .map((p) => p.text)
  .join(' ');

const timed: Word[] = clean.split(' ').map((text, i) => ({
  text,
  start: 0.3 + i * 0.5,
  end: 0.3 + (i + 1) * 0.5 - 0.05,
}));

export const DEMO: VideoSpec = {
  id: 'demo',
  shots: [
    {id: 'Launch', file: 'placeholder:0', dur: 4, motion: {type: 'pushin'}, credit: 'Image: Demo'},
    {
      id: 'Jupiter',
      file: 'placeholder:1',
      dur: 4,
      motion: {type: 'pan', dir: 'left'},
      transition: {type: 'dissolve', dur: 1},
    },
    {
      id: 'Saturn',
      file: 'placeholder:2',
      dur: 4,
      motion: {type: 'tilt3d'},
      transition: {type: 'push', dir: 'left', dur: 1},
    },
    {
      id: 'Dot',
      file: 'placeholder:3',
      dur: 4,
      motion: {type: 'handheld'},
      transition: {type: 'zoomThrough', dur: 1},
    },
    {
      id: 'Today',
      file: 'placeholder:4',
      dur: 4,
      motion: {type: 'pullout'},
      transition: {type: 'softWipe', dur: 1},
    },
  ],
  overlays: [
    {t_from: 0.6, t_to: 3.4, type: 'datestamp', props: {text: '05 SEP 1977'}},
    {
      t_from: 4.2,
      t_to: 8,
      type: 'sidecallout',
      props: {text: 'Voyager 1', sub: 'Interstellar space', side: 'right'},
    },
    {
      t_from: 8.5,
      t_to: 13,
      type: 'bignumber',
      props: {label: 'Distance from Earth', value: 24500000000, unit: 'km'},
    },
    {
      t_from: 13.2,
      t_to: 16,
      type: 'quote',
      props: {text: 'Look again at that dot.', author: 'Carl Sagan'},
    },
  ],
  captions: {style: 'reveal', words: markWords(timed, MARKED)},
  look: {grade: 'cold', strength: 0.8, grain: 0.08, leak: 0.15},
  audio: {
    music: 'audio/test-music.wav',
    musicVolume: 0.35,
    fadeIn: 1.5,
    fadeOut: 2,
    // Demo mein awaaz ke teen hisse, taaki ducking saaf sune
    duck: {amount: 0.3, segments: [[0.3, 4.2], [6.5, 9.5], [11.5, 14.8]]},
    autoSfx: {transition: 'audio/test-whoosh.wav', volume: 0.6},
    sfx: [{at: 8.6, file: 'audio/test-whoosh.wav', volume: 0.5}],
  },
};
