import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

export type TransitionType =
  | 'cut'
  | 'dissolve'
  | 'dipBlack'
  | 'flash'
  | 'push'
  | 'whip'
  | 'zoomThrough'
  | 'blurDissolve'
  | 'softWipe'
  | 'lightLeak'
  | 'matchDissolve'
  | 'focusPull'
  | 'lumaFade';

// dir = content kis taraf jaata hai (a us taraf nikalta hai, b opposite se aata hai)
export type Dir = 'left' | 'right' | 'up' | 'down';

type Props = {
  type: TransitionType;
  a: React.ReactNode; // jaane wala scene
  b: React.ReactNode; // aane wala scene
  p: number; // 0 se 1 (linear progress)
  dir?: Dir;
};

const clamp01 = (n: number) => Math.max(0, Math.min(1, n));

// lumaFade: pura kaala 0.46 -> 0.54 (progress), yaani 0.056 s (0.7 s transition mein).
// pipeline/design_frame.py ka `luma_black_seconds()` isi ke barabar hai.
export const LUMA_DOWN_END = 0.46;
export const LUMA_UP_END = 0.54;

const vec = (dir: Dir) =>
  dir === 'left'
    ? {x: -1, y: 0}
    : dir === 'right'
      ? {x: 1, y: 0}
      : dir === 'up'
        ? {x: 0, y: -1}
        : {x: 0, y: 1};

const Layer: React.FC<{style?: React.CSSProperties; children: React.ReactNode}> = ({
  style,
  children,
}) => <AbsoluteFill style={{overflow: 'hidden', ...style}}>{children}</AbsoluteFill>;

const easeInOutCubic = (t: number) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

// Engine yahi use karega: p dekar a aur b ko mila deta hai.
export const Transition: React.FC<Props> = ({type, a, b, p, dir = 'left'}) => {
  const e = EASE.inOut(clamp01(p));
  const W = VIDEO.width;
  const H = VIDEO.height;
  const v = vec(dir);
  const mid = Math.sin(Math.PI * clamp01(p));

  switch (type) {
    case 'cut':
      return <Layer>{p < 0.5 ? a : b}</Layer>;

    case 'dissolve':
      return (
        <>
          <Layer>{a}</Layer>
          <Layer style={{opacity: e}}>{b}</Layer>
        </>
      );

    case 'dipBlack':
      return (
        <>
          <AbsoluteFill style={{background: '#000'}} />
          <Layer style={{opacity: 1 - clamp01(e * 2)}}>{a}</Layer>
          <Layer style={{opacity: clamp01(e * 2 - 1)}}>{b}</Layer>
        </>
      );

    case 'flash':
      return (
        <>
          <Layer>{p < 0.5 ? a : b}</Layer>
          <AbsoluteFill style={{background: COLORS.white, opacity: mid}} />
        </>
      );

    case 'push':
      return (
        <>
          <Layer
            style={{
              transform: `translate(${v.x * W * e * 0.35}px, ${v.y * H * e * 0.35}px)`,
              filter: `brightness(${lerp(e, 1, 0.6)}) blur(${mid * 5}px)`,
            }}
          >
            {a}
          </Layer>
          <Layer
            style={{
              transform: `translate(${-v.x * W * (1 - e)}px, ${-v.y * H * (1 - e)}px)`,
              filter: `blur(${mid * 5}px)`,
              boxShadow: '0 0 90px rgba(0,0,0,0.55)',
            }}
          >
            {b}
          </Layer>
        </>
      );

    case 'whip': {
      const pe = easeInOutCubic(clamp01(p));
      const blur = Math.sin(Math.PI * pe) * 38;
      return (
        <>
          <Layer
            style={{
              transform: `translate(${v.x * W * pe}px, ${v.y * H * pe}px) scale(1.04)`,
              filter: `blur(${blur}px)`,
            }}
          >
            {a}
          </Layer>
          <Layer
            style={{
              transform: `translate(${-v.x * W * (1 - pe)}px, ${-v.y * H * (1 - pe)}px) scale(1.04)`,
              filter: `blur(${blur}px)`,
            }}
          >
            {b}
          </Layer>
        </>
      );
    }

    case 'zoomThrough':
      return (
        <>
          <Layer
            style={{
              transform: `scale(${lerp(e, 1, 1.9)})`,
              filter: `blur(${e * 10}px)`,
            }}
          >
            {a}
          </Layer>
          <Layer
            style={{
              transform: `scale(${lerp(e, 0.7, 1)})`,
              opacity: clamp01((e - 0.2) / 0.6),
              filter: `blur(${(1 - e) * 10}px)`,
            }}
          >
            {b}
          </Layer>
        </>
      );

    case 'blurDissolve':
      return (
        <>
          <Layer style={{filter: `blur(${e * 22}px)`}}>{a}</Layer>
          <Layer style={{opacity: e, filter: `blur(${(1 - e) * 22}px)`}}>{b}</Layer>
        </>
      );

    case 'softWipe': {
      const x = lerp(e, -20, 120);
      const mask = `linear-gradient(to right, #000 ${x - 20}%, transparent ${x}%)`;
      return (
        <>
          <Layer>{a}</Layer>
          <Layer style={{WebkitMaskImage: mask, maskImage: mask}}>{b}</Layer>
        </>
      );
    }

    case 'lightLeak':
      return (
        <>
          <Layer>{a}</Layer>
          <Layer style={{opacity: clamp01((e - 0.35) / 0.3)}}>{b}</Layer>
          <AbsoluteFill
            style={{
              background: `radial-gradient(ellipse at ${lerp(e, 10, 90)}% 40%, rgba(255,175,85,0.95) 0%, rgba(255,110,60,0.5) 35%, rgba(255,80,40,0) 70%)`,
              opacity: mid,
              mixBlendMode: 'screen',
            }}
          />
        </>
      );

    // ---------- Batch 2 (DESIGN.md §2) ----------
    // 4. matchDissolve 0.8 s: crossfade, aane wala shot 1.02 se 1.00 par aata hai.
    case 'matchDissolve': {
      const m = EASE.inOut(clamp01(p));
      return (
        <>
          <Layer>{a}</Layer>
          <Layer style={{opacity: m, transform: `scale(${lerp(m, 1.02, 1)})`}}>{b}</Layer>
        </>
      );
    }

    // 5. focusPull 0.6 s: jaane wala 0 -> 12 px blur, beech mein swap, aane wala 12 -> 0.
    case 'focusPull': {
      const t = clamp01(p);
      const out = lerp(clamp01(t * 2), 0, 12);
      const inc = lerp(clamp01(t * 2 - 1), 12, 0);
      return (
        <>
          <Layer style={{filter: `blur(${out.toFixed(2)}px)`, opacity: t < 0.5 ? 1 : 0}}>{a}</Layer>
          <Layer style={{filter: `blur(${inc.toFixed(2)}px)`, opacity: t < 0.5 ? 0 : 1}}>{b}</Layer>
        </>
      );
    }

    // 6. lumaFade 0.7 s: shadow pehle, highlight baad mein.
    // (Per-pixel luma curve SVG gamma filter se hoti hai — woh DESIGN.md mein nahi likha,
    //  isliye yahan veil curve.)
    // Batch 2.1: pura kaala sirf LUMA_HOLD tak — 0.08 x 0.7 s = 0.056 s (limit 0.1 s).
    case 'lumaFade': {
      const t = clamp01(p);
      const at = LUMA_DOWN_END; // yahan tak pura kaala
      const from = LUMA_UP_END; // yahan se khulna shuru
      const veil =
        t < at ? EASE.inOut(t / at) : t < from ? 1 : Math.max(0, 1 - EASE.inOut((t - from) / (1 - from)));
      const swap = (at + from) / 2;
      return (
        <>
          <Layer style={{opacity: t < swap ? 1 : 0}}>{a}</Layer>
          <Layer style={{opacity: t < swap ? 0 : 1}}>{b}</Layer>
          <AbsoluteFill style={{background: '#000', opacity: Math.max(0, Math.min(1, veil))}} />
        </>
      );
    }
  }
};

// Sequence ke andar rakho: startSec se durSec tak transition chalta hai.
export const TimedTransition: React.FC<
  Omit<Props, 'p'> & {startSec: number; durSec: number}
> = ({startSec, durSec, ...rest}) => {
  const frame = useCurrentFrame();
  const p = progress(frame, startSec, durSec, (t) => t);
  return <Transition {...rest} p={p} />;
};

// ---------- Previews ----------
const Scene: React.FC<{
  label: string;
  c1: string;
  c2: string;
  c3: string;
  glow: string;
}> = ({label, c1, c2, c3, glow}) => (
  <AbsoluteFill style={{background: `linear-gradient(135deg, ${c1} 0%, ${c2} 55%, ${c3} 100%)`}}>
    <div
      style={{
        position: 'absolute',
        left: 1180,
        top: 260,
        width: 420,
        height: 420,
        borderRadius: 210,
        background: `radial-gradient(circle at 35% 35%, ${glow}, transparent 70%)`,
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        right: SAFE.x,
        top: 640,
        height: 2,
        background: COLORS.line,
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        bottom: SAFE.y + 40,
        fontFamily: FONTS.title,
        fontSize: 150,
        color: COLORS.white,
      }}
    >
      {label}
    </div>
  </AbsoluteFill>
);

const SceneA = () => (
  <Scene label="Scene A" c1="#0B1220" c2="#1B2E52" c3="#3F6AA8" glow="#7FB2FF" />
);
const SceneB = () => (
  <Scene label="Scene B" c1="#2A1B3D" c2="#7A3E5C" c3="#D98A5A" glow="#E8B76A" />
);

type Demo = {id: TransitionType; dir?: Dir; durSec: number};

const DEMOS: Demo[] = [
  {id: 'cut', durSec: 0.1},
  {id: 'dissolve', durSec: 1.2},
  {id: 'dipBlack', durSec: 1.4},
  {id: 'flash', durSec: 0.8},
  {id: 'push', dir: 'left', durSec: 1.1},
  {id: 'whip', dir: 'left', durSec: 0.7},
  {id: 'zoomThrough', durSec: 1.2},
  {id: 'blurDissolve', durSec: 1.3},
  {id: 'softWipe', durSec: 1.3},
  {id: 'lightLeak', durSec: 1.4},
  {id: 'matchDissolve', durSec: 0.8},
  {id: 'focusPull', durSec: 0.6},
  {id: 'lumaFade', durSec: 0.7},
];

const DEMO_SEC = 3.6;

const DemoClip: React.FC<{d: Demo}> = ({d}) => (
  <AbsoluteFill>
    <TimedTransition
      type={d.id}
      dir={d.dir}
      a={<SceneA />}
      b={<SceneB />}
      startSec={1.1}
      durSec={d.durSec}
    />
    <div
      style={{
        position: 'absolute',
        top: SAFE.y,
        right: SAFE.x,
        fontFamily: FONTS.mono,
        fontSize: 26,
        letterSpacing: 4,
        color: COLORS.white,
        textTransform: 'uppercase',
      }}
    >
      {d.id}
    </div>
  </AbsoluteFill>
);

const All: React.FC = () => (
  <AbsoluteFill>
    {DEMOS.map((d, i) => (
      <Sequence key={d.id} from={i * sec(DEMO_SEC)} durationInFrames={sec(DEMO_SEC)}>
        <DemoClip d={d} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

export const PREVIEWS: PreviewItem[] = [
  {id: 'transitions-all', component: All, durationInFrames: sec(DEMO_SEC) * DEMOS.length},
  ...DEMOS.map((d) => ({
    id: `trans-${d.id}`,
    component: (() => <DemoClip d={d} />) as React.FC,
    durationInFrames: sec(DEMO_SEC),
  })),
];
