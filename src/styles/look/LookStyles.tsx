import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {inOut, lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

const W = VIDEO.width;
const H = VIDEO.height;

type Blend = React.CSSProperties['mixBlendMode'];

// 1. Grade: rang ka mood. strength 0 (kuch nahi) se 1 (poora) tak
export type LookName = 'neutral' | 'cold' | 'warm' | 'archive' | 'duotone';

type Def = {
  contrast: number;
  saturate: number;
  brightness: number;
  sepia: number;
  gray: number;
  tints: {color: string; opacity: number; blend: Blend}[];
};

const LOOKS: Record<LookName, Def> = {
  neutral: {contrast: 1.05, saturate: 1, brightness: 1, sepia: 0, gray: 0, tints: []},
  cold: {
    contrast: 1.08,
    saturate: 0.9,
    brightness: 0.97,
    sepia: 0,
    gray: 0,
    tints: [
      {color: '#2D5FB0', opacity: 0.24, blend: 'soft-light'},
      {color: '#0E1E3C', opacity: 0.08, blend: 'screen'},
    ],
  },
  warm: {
    contrast: 1.06,
    saturate: 1.1,
    brightness: 1,
    sepia: 0,
    gray: 0,
    tints: [{color: '#E8A050', opacity: 0.24, blend: 'soft-light'}],
  },
  archive: {
    contrast: 0.92,
    saturate: 0.8,
    brightness: 1.04,
    sepia: 0.35,
    gray: 0,
    tints: [
      {color: '#C9A878', opacity: 0.2, blend: 'multiply'},
      {color: '#2A2218', opacity: 0.22, blend: 'screen'},
    ],
  },
  duotone: {
    contrast: 1.1,
    saturate: 1,
    brightness: 1,
    sepia: 0,
    gray: 1,
    tints: [
      {color: '#E8B76A', opacity: 1, blend: 'multiply'},
      {color: '#0B1220', opacity: 1, blend: 'screen'},
    ],
  },
};

export const Grade: React.FC<{
  children: React.ReactNode;
  look?: LookName;
  strength?: number;
}> = ({children, look = 'neutral', strength = 1}) => {
  const d = LOOKS[look];
  const filter = `contrast(${lerp(strength, 1, d.contrast)}) saturate(${lerp(strength, 1, d.saturate)}) brightness(${lerp(strength, 1, d.brightness)}) sepia(${lerp(strength, 0, d.sepia)}) grayscale(${lerp(strength, 0, d.gray)})`;
  return (
    <AbsoluteFill style={{isolation: 'isolate'}}>
      <AbsoluteFill style={{filter}}>{children}</AbsoluteFill>
      {d.tints.map((t, i) => (
        <AbsoluteFill
          key={i}
          style={{background: t.color, opacity: t.opacity * strength, mixBlendMode: t.blend}}
        />
      ))}
    </AbsoluteFill>
  );
};

// 2. FilmGrain: halka chalta hua daana (amount 0.06 se 0.14 asli video ke liye)
const NOISE = `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='256' height='256'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")`;

export const FilmGrain: React.FC<{amount?: number}> = ({amount = 0.1}) => {
  const frame = useCurrentFrame();
  const k = Math.floor(frame / 2);
  return (
    <AbsoluteFill
      style={{
        backgroundImage: NOISE,
        backgroundSize: '256px 256px',
        backgroundPosition: `${(k * 73) % 256}px ${(k * 151) % 256}px`,
        opacity: amount,
        mixBlendMode: 'overlay',
        pointerEvents: 'none',
      }}
    />
  );
};

// 3. Letterbox: upar-neeche kaali patti (ratio 2.39 = cinema)
export const Letterbox: React.FC<{
  ratio?: number;
  startSec?: number;
  durSec?: number;
}> = ({ratio = 2.39, startSec = 0, durSec = 0}) => {
  const frame = useCurrentFrame();
  const p = durSec > 0 ? progress(frame, startSec, durSec, EASE.inOut) : 1;
  const bar = Math.max(0, (H - W / ratio) / 2) * p;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: bar, background: '#000'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: bar, background: '#000'}} />
    </AbsoluteFill>
  );
};

// 4. ArchiveCard: purani photo jaise kagaz ke frame mein, halka tedha, caption ke saath
export const ArchiveCard: React.FC<{
  children: React.ReactNode;
  caption?: string;
  rotate?: number;
  durSec?: number;
}> = ({children, caption, rotate = -1.2, durSec = 5}) => {
  const frame = useCurrentFrame();
  const life = inOut(frame, durSec, 0.8, 0.7);
  const drift = progress(frame, 0, durSec, (t) => t);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: life}}>
      <div
        style={{
          position: 'relative',
          background: '#E9E4D8',
          padding: '26px 26px 84px',
          boxShadow: '0 40px 90px rgba(0,0,0,0.6)',
          transform: `rotate(${rotate}deg) scale(${lerp(drift, 1, 1.04)}) translateY(${(1 - life) * 30}px)`,
        }}
      >
        <div
          style={{
            position: 'relative',
            width: 1000,
            height: 620,
            overflow: 'hidden',
            filter: 'sepia(0.25) contrast(0.95)',
          }}
        >
          {children}
        </div>
        {caption ? (
          <div
            style={{
              position: 'absolute',
              left: 30,
              bottom: 28,
              fontFamily: FONTS.mono,
              fontSize: 22,
              letterSpacing: 3,
              textTransform: 'uppercase',
              color: '#4A4338',
            }}
          >
            {caption}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 5. CreditTag: chhota "Image: NASA/JPL" tag kone mein
export const CreditTag: React.FC<{
  text: string;
  side?: 'left' | 'right';
  durSec?: number;
}> = ({text, side = 'right', durSec = 4}) => {
  const frame = useCurrentFrame();
  const life = inOut(frame, durSec, 0.5, 0.5);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          bottom: 40,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          flexDirection: side === 'left' ? 'row' : 'row-reverse',
          opacity: life * 0.85,
          ...(side === 'left' ? {left: SAFE.x} : {right: SAFE.x}),
        }}
      >
        <div style={{width: 28, height: 1, background: COLORS.soft}} />
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 20,
            letterSpacing: 3,
            textTransform: 'uppercase',
            color: COLORS.soft,
            textShadow: `0 1px 8px ${COLORS.shadow}`,
          }}
        >
          {text}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// 6. AmbientLeak: kone se dheere hilti garam roshni
export const AmbientLeak: React.FC<{strength?: number; color?: string}> = ({
  strength = 0.5,
  color = '255,150,70',
}) => {
  const frame = useCurrentFrame();
  const t = frame / VIDEO.fps;
  const x = 12 + 10 * Math.sin(t * 0.4);
  const y = 20 + 8 * Math.cos(t * 0.3);
  const op = strength * (0.7 + 0.3 * Math.sin(t * 0.9));
  return (
    <AbsoluteFill
      style={{
        opacity: op,
        mixBlendMode: 'screen',
        pointerEvents: 'none',
        background: `radial-gradient(ellipse at ${x}% ${y}%, rgba(${color},0.9) 0%, rgba(${color},0.35) 30%, rgba(${color},0) 62%)`,
      }}
    />
  );
};

// Sab ek saath: engine yahi use karega
export const Look: React.FC<{
  children: React.ReactNode;
  grade?: LookName;
  strength?: number;
  grain?: number;
  letterbox?: number;
  leak?: number;
}> = ({children, grade = 'neutral', strength = 1, grain = 0, letterbox = 0, leak = 0}) => (
  <AbsoluteFill>
    <Grade look={grade} strength={strength}>
      {children}
    </Grade>
    {leak > 0 ? <AmbientLeak strength={leak} /> : null}
    {grain > 0 ? <FilmGrain amount={grain} /> : null}
    {letterbox > 0 ? <Letterbox ratio={letterbox} /> : null}
  </AbsoluteFill>
);

// ---------- Previews ----------
const Scene: React.FC<{label?: string}> = ({label = 'Look'}) => (
  <AbsoluteFill style={{background: 'linear-gradient(135deg, #2B4A7A 0%, #6B5B95 50%, #D98A5A 100%)'}}>
    {[
      {x: 220, y: 200, c: '#3F6AA8'},
      {x: 520, y: 330, c: '#E8A050'},
      {x: 820, y: 200, c: '#4FA39A'},
      {x: 1120, y: 330, c: '#D9B38C'},
      {x: 1420, y: 200, c: '#B04A5A'},
    ].map((o) => (
      <div
        key={o.x}
        style={{
          position: 'absolute',
          left: o.x,
          top: o.y,
          width: 240,
          height: 240,
          borderRadius: 120,
          background: `radial-gradient(circle at 35% 35%, ${o.c}, rgba(0,0,0,0.35) 100%)`,
        }}
      />
    ))}
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        right: SAFE.x,
        top: 690,
        height: 70,
        background: 'linear-gradient(90deg, #000, #fff)',
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        bottom: SAFE.y,
        fontFamily: FONTS.title,
        fontSize: 120,
        color: COLORS.white,
      }}
    >
      {label}
    </div>
  </AbsoluteFill>
);

const GradeDemo: React.FC<{look: LookName}> = ({look}) => {
  const frame = useCurrentFrame();
  const s = progress(frame, 0.6, 1.2, EASE.inOut);
  return (
    <Grade look={look} strength={s}>
      <Scene label={look} />
    </Grade>
  );
};

const Base: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{background: COLORS.space}}>{children}</AbsoluteFill>
);

const Tag: React.FC<{id: string}> = ({id}) => (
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
      textShadow: '0 2px 12px rgba(0,0,0,0.7)',
    }}
  >
    {id}
  </div>
);

type Demo = {id: string; durSec: number; el: React.ReactElement};

const DEMOS: Demo[] = [
  {id: 'grade-neutral', durSec: 3.5, el: <GradeDemo look="neutral" />},
  {id: 'grade-cold', durSec: 3.5, el: <GradeDemo look="cold" />},
  {id: 'grade-warm', durSec: 3.5, el: <GradeDemo look="warm" />},
  {id: 'grade-archive', durSec: 3.5, el: <GradeDemo look="archive" />},
  {id: 'grade-duotone', durSec: 3.5, el: <GradeDemo look="duotone" />},
  {
    id: 'grain',
    durSec: 3,
    el: (
      <>
        <Scene label="Grain (strong)" />
        <FilmGrain amount={0.35} />
      </>
    ),
  },
  {
    id: 'letterbox',
    durSec: 4,
    el: (
      <>
        <Scene label="Letterbox" />
        <Letterbox ratio={2.39} startSec={0.5} durSec={1.2} />
      </>
    ),
  },
  {
    id: 'archivecard',
    durSec: 5,
    el: (
      <ArchiveCard caption="NASA / JPL  1977">
        <Scene label="Archive" />
      </ArchiveCard>
    ),
  },
  {
    id: 'credit',
    durSec: 4,
    el: (
      <>
        <Scene label="Credit" />
        <CreditTag text="Image: NASA/JPL-Caltech" />
      </>
    ),
  },
  {
    id: 'leak',
    durSec: 5,
    el: (
      <>
        <Scene label="Ambient leak" />
        <AmbientLeak strength={0.7} />
      </>
    ),
  },
  {
    id: 'stack',
    durSec: 5,
    el: (
      <Look grade="cold" grain={0.12} letterbox={2.39} leak={0.25}>
        <Scene label="Look stack" />
      </Look>
    ),
  },
];

const make = (d: Demo): React.FC => () => (
  <Base>
    {d.el}
    <Tag id={d.id} />
  </Base>
);

const All: React.FC = () => {
  let from = 0;
  return (
    <Base>
      {DEMOS.map((d) => {
        const dur = sec(d.durSec);
        const start = from;
        from += dur;
        return (
          <Sequence key={d.id} from={start} durationInFrames={dur}>
            <Base>
              {d.el}
              <Tag id={d.id} />
            </Base>
          </Sequence>
        );
      })}
    </Base>
  );
};

export const PREVIEWS: PreviewItem[] = [
  {
    id: 'look-all',
    component: All,
    durationInFrames: DEMOS.reduce((s, d) => s + sec(d.durSec), 0),
  },
  ...DEMOS.map((d) => ({
    id: `look-${d.id}`,
    component: make(d),
    durationInFrames: sec(d.durSec),
  })),
];
