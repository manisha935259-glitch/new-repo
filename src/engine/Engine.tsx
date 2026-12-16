import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Transition} from '../styles/transitions/TransitionStyles';
import * as Cap from '../styles/captions/CaptionStyles';
import {Look} from '../styles/look/LookStyles';
import {sec} from '../design/tokens';
import {ShotView} from './Shot';
import {Overlays} from './Overlays';
import {totalSec, validate} from './validate';
import type {Overlay, Shot, Style, Word} from './types';
import shotsJson from './job/shots.json';
import overlaysJson from './job/overlays.json';
import captionsJson from './job/captions.json';
import styleJson from './job/style.json';

const shots = shotsJson as unknown as Shot[];
const overlays = overlaysJson as unknown as Overlay[];
const words = captionsJson as unknown as Word[];
const style = styleJson as unknown as Style;

export const ENGINE_FRAMES = Math.max(1, sec(totalSec(shots)));

const CAPTIONS: Record<string, React.FC<any>> = {
  clean: Cap.CaptionClean as React.FC<any>,
  reveal: Cap.CaptionReveal as React.FC<any>,
  serif: Cap.CaptionSerif as React.FC<any>,
  glass: Cap.CaptionGlass as React.FC<any>,
  focus: Cap.CaptionFocus as React.FC<any>,
};

// Har shot ka frame range
let acc = 0;
const cuts = shots.map((s) => {
  const from = sec(acc);
  acc += s.dur;
  return {from, to: sec(acc)};
});

// i = aane wale shot ka index; transition cut point ke beech mein
const half = (i: number) => {
  const t = shots[i]?.transition;
  if (i === 0 || !t || t.type === 'cut') return 0;
  const d = Math.min(t.dur ?? 1, shots[i - 1].dur / 2, shots[i].dur / 2);
  return Math.floor(sec(d) / 2);
};

const clip = (i: number) => {
  const from = cuts[i].from - half(i);
  const len = cuts[i].to + half(i + 1) - from;
  return (
    <Sequence key={i} from={from} durationInFrames={Math.max(1, len)}>
      <ShotView shot={shots[i]} sec={len / sec(1)} />
    </Sequence>
  );
};

const Picture: React.FC = () => {
  const f = useCurrentFrame();
  const next = shots.findIndex((_, i) => {
    const h = half(i);
    return h > 0 && f >= cuts[i].from - h && f < cuts[i].from + h;
  });
  if (next > 0) {
    const h = half(next);
    const t = shots[next].transition!;
    return (
      <Transition type={t.type as any} dir={t.dir} p={(f - cuts[next].from + h) / (2 * h)}
        a={clip(next - 1)} b={clip(next)} />
    );
  }
  const i = cuts.findIndex((c) => f >= c.from && f < c.to);
  return clip(i < 0 ? shots.length - 1 : i);
};

export const Engine: React.FC = () => {
  validate(shots, overlays, style);
  const LookLayer = Look as React.FC<any>;
  const Caption = CAPTIONS[style.caption ?? 'none'];
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <LookLayer {...style.look}>
        <Picture />
      </LookLayer>
      <Overlays items={overlays} />
      {Caption && words.length > 0 ? <Caption words={words} /> : null}
      {style.audio ? <Audio src={staticFile(style.audio)} /> : null}
    </AbsoluteFill>
  );
};
