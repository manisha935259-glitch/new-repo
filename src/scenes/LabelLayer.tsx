// Scene labels: Inter 28 px, 2 px leader line, SAFE ke andar, object aur captions
// par kabhi nahi. Har label apne bole gaye shabd se 0.15 s pehle aata hai — wo waqt
// JSON se aata hai (`labels[].at`), yahan sirf animate hota hai.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, TIMING, VIDEO} from '../design/tokens';
import {poseAt, project} from './geom';
import {markerPos} from './orbit';
import type {Scene, SceneLabel, SceneNote} from './types';

export const LABEL_SIZE = 40; // Batch 3B: Inter 40 px
export const LEADER_SIZE = 2;
export const CAPTION_BAND_TOP = 845; // captions iske neeche hote hain (850+)
const MARGIN = 24;

// Width ka andaza: Python lint bhi yahi formula use karta hai (scene_geom.label_width).
// Jaan-boojh kar thoda bada (0.62 em) — label SAFE se bahar kabhi nahi niklega.
export const labelWidth = (text: string, size: number = LABEL_SIZE) =>
  Math.ceil(text.length * size * 0.62) + 12;

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

export const anchorAt = (label: SceneLabel, at: number, scene: Scene) =>
  label.anchor === 'marker' && scene.kind === 'orbit' ? markerPos(scene, at) : (label.anchor as readonly [number, number, number]);

export const labelBox = (label: SceneLabel, at: number, scene: Scene) => {
  const pose = poseAt(scene.camera, Math.min(1, Math.max(0, at / Math.max(scene.dur, 1e-6))));
  const a = anchorAt(label, at, scene);
  const p = project([a[0], a[1], a[2]], pose, VIDEO.width, VIDEO.height);
  const size = scene.label_size || LABEL_SIZE;
  const w = labelWidth(label.text, size);
  const h = size + 12;
  let x0 = p.x + label.dx;
  if (label.side === 'left') x0 -= w;
  let y0 = p.y + label.dy;
  // clamp: SAFE + caption band
  x0 = clamp(x0, SAFE.x + MARGIN, VIDEO.width - SAFE.x - MARGIN - w);
  y0 = clamp(y0, SAFE.y + MARGIN, CAPTION_BAND_TOP - h);
  return {x0, y0, x1: x0 + w, y1: y0 + h, anchor: p, w, h};
};

const Label: React.FC<{label: SceneLabel; scene: Scene; dur: number}> = ({label, scene, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < label.at || t > label.until) return null;
  const box = labelBox(label, t, scene);
  const size = scene.label_size || LABEL_SIZE;
  const enter = Math.min(1, (t - label.at) / TIMING.base); // 0.6 s
  const exit = Math.min(1, Math.max(0, (label.until - t) / TIMING.fast)); // 0.3 s
  const e = EASE.out(enter);
  const opacity = Math.min(e, exit);
  const rise = (1 - e) * 24;
  const ax = box.anchor.x;
  const ay = box.anchor.y;
  const lx = label.side === 'right' ? box.x0 : box.x1;
  const ly = box.y0 + box.h / 2;
  const len = Math.hypot(ax - lx, ay - ly);
  const deg = (Math.atan2(ay - ly, ax - lx) * 180) / Math.PI;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, opacity}}>
      {/* 2 px leader line */}
      <div
        style={{
          position: 'absolute',
          left: lx,
          top: ly - LEADER_SIZE / 2,
          width: len,
          height: LEADER_SIZE,
          background: COLORS.line,
          transformOrigin: '0 50%',
          transform: `rotate(${deg}deg)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: ax - 3,
          top: ay - 3,
          width: 6,
          height: 6,
          borderRadius: 3,
          background: COLORS.line,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: box.x0,
          top: box.y0 + rise,
          width: box.w,
          fontFamily: FONTS.body,
          fontSize: size,
          fontWeight: 500,
          letterSpacing: 0.6,
          lineHeight: `${size + 12}px`,
          color: COLORS.white,
          whiteSpace: 'nowrap',
          textAlign: label.side === 'right' ? 'left' : 'right',
        }}
      >
        {label.text}
      </div>
    </div>
  );
};

const Note: React.FC<{note: SceneNote}> = ({note}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < note.at || t > note.until) return null;
  const enter = Math.min(1, (t - note.at) / TIMING.base);
  // align right: note.x RIGHT edge hai (scene_geom.label_width se hi width)
  const left = note.align === 'right' ? note.x - labelWidth(note.text, note.size) : note.x;
  return (
    <div
      style={{
        position: 'absolute',
        left,
        top: note.y,
        fontFamily: FONTS.mono,
        fontSize: note.size,
        letterSpacing: 2,
        color: COLORS.soft,
        opacity: EASE.out(enter),
        whiteSpace: 'nowrap',
      }}
    >
      {note.text}
    </div>
  );
};

export const LabelLayer: React.FC<{scene: Scene; dur: number}> = ({scene, dur}) => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    {scene.labels.slice(0, 4).map((l) => (
      <Label key={l.id} label={l} scene={scene} dur={dur} />
    ))}
    {scene.notes.map((n) => (
      <Note key={n.id} note={n} />
    ))}
  </AbsoluteFill>
);
