import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, sec} from '../../design/tokens';
import {lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

// Har mask ek wrapper hai: children (photo/video/scene) ko is tarah dikhata hai.
// startSec = kab shuru, durSec = kitni der mein.
type Timing = {startSec?: number; durSec?: number};

const useP = (startSec: number, durSec: number) => {
  const frame = useCurrentFrame();
  return progress(frame, startSec, durSec, EASE.inOut);
};

const maskStyle = (mask: string): React.CSSProperties => ({
  WebkitMaskImage: mask,
  maskImage: mask,
});

// 1. Linear: soft-edge wipe se reveal
export const LinearReveal: React.FC<
  Timing & {
    children: React.ReactNode;
    dir?: 'right' | 'left' | 'down' | 'up';
    soft?: number;
  }
> = ({children, startSec = 0.5, durSec = 1.3, dir = 'right', soft = 20}) => {
  const p = useP(startSec, durSec);
  const to =
    dir === 'right' ? 'to right' : dir === 'left' ? 'to left' : dir === 'down' ? 'to bottom' : 'to top';
  const x = lerp(p, -soft, 100 + soft);
  return (
    <AbsoluteFill
      style={maskStyle(`linear-gradient(${to}, #000 ${x - soft}%, transparent ${x}%)`)}
    >
      {children}
    </AbsoluteFill>
  );
};

// 2. Iris: gol dayra badhte hue reveal
export const IrisReveal: React.FC<
  Timing & {children: React.ReactNode; cx?: number; cy?: number; soft?: number}
> = ({children, startSec = 0.5, durSec = 1.5, cx = 50, cy = 50, soft = 70}) => {
  const p = useP(startSec, durSec);
  const r = lerp(p, -soft, 1500);
  return (
    <AbsoluteFill
      style={maskStyle(
        `radial-gradient(circle at ${cx}% ${cy}%, #000 ${r}px, transparent ${r + soft}px)`,
      )}
    >
      {children}
    </AbsoluteFill>
  );
};

// 3. Spotlight: ek gol roshni, baaki dhundhla. from/to pixel mein.
export const Spotlight: React.FC<
  Timing & {
    children: React.ReactNode;
    from: {x: number; y: number};
    to: {x: number; y: number};
    radius?: number;
    dim?: number;
  }
> = ({children, from, to, radius = 280, dim = 0.78, startSec = 0.4, durSec = 2.6}) => {
  const frame = useCurrentFrame();
  const p = useP(startSec, durSec);
  const fadeIn = progress(frame, 0, 0.6, EASE.out);
  const x = lerp(p, from.x, to.x);
  const y = lerp(p, from.y, to.y);
  return (
    <AbsoluteFill>
      {children}
      <AbsoluteFill
        style={{
          opacity: fadeIn,
          background: `radial-gradient(circle at ${x}px ${y}px, rgba(5,7,13,0) ${radius * 0.7}px, rgba(5,7,13,${dim}) ${radius * 1.3}px)`,
        }}
      />
    </AbsoluteFill>
  );
};

// 4. Vignette: kinare dheere se andhere
export const Vignette: React.FC<
  Timing & {children: React.ReactNode; strength?: number}
> = ({children, strength = 0.75, startSec = 0, durSec = 1.2}) => {
  const p = useP(startSec, durSec);
  return (
    <AbsoluteFill>
      {children}
      <AbsoluteFill
        style={{
          opacity: p,
          background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 40%, rgba(0,0,0,${strength}) 100%)`,
        }}
      />
    </AbsoluteFill>
  );
};

// 5. Rounded: gol kone wala dabba phailkar poori screen banta hai
export const RoundedReveal: React.FC<
  Timing & {children: React.ReactNode; radius?: number}
> = ({children, startSec = 0.5, durSec = 1.4, radius = 80}) => {
  const p = useP(startSec, durSec);
  const ix = lerp(p, 460, 0);
  const iy = lerp(p, 260, 0);
  const r = lerp(p, radius, 0);
  return (
    <AbsoluteFill style={{clipPath: `inset(${iy}px ${ix}px ${iy}px ${ix}px round ${r}px)`}}>
      {children}
    </AbsoluteFill>
  );
};

// 6. Split: beech se dono taraf khulta hai
export const SplitReveal: React.FC<Timing & {children: React.ReactNode}> = ({
  children,
  startSec = 0.5,
  durSec = 1.3,
}) => {
  const p = useP(startSec, durSec);
  const side = (1 - p) * 50;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{clipPath: `inset(0 ${side}% 0 ${side}%)`}}>{children}</AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: 0,
          bottom: 0,
          width: 2,
          marginLeft: -1,
          background: COLORS.accent,
          opacity: Math.sin(Math.PI * p) * 0.9,
        }}
      />
    </AbsoluteFill>
  );
};

// 7. TextMask: photo/video sirf bade akshar ke andar dikhta hai
export const TextMask: React.FC<
  Timing & {
    children: React.ReactNode;
    text: string;
    fontSize?: number;
    family?: string;
  }
> = ({children, text, fontSize = 400, family = FONTS.title, startSec = 0.3, durSec = 1.4}) => {
  const p = useP(startSec, durSec);
  return (
    <AbsoluteFill style={{isolation: 'isolate'}}>
      {children}
      <AbsoluteFill
        style={{
          background: '#000',
          mixBlendMode: 'multiply',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <div
          style={{
            fontFamily: family,
            fontSize,
            lineHeight: 1,
            color: '#fff',
            opacity: p,
            letterSpacing: lerp(p, 30, 0),
            transform: `scale(${lerp(p, 1.12, 1)})`,
          }}
        >
          {text}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// 8. LayerPeek: peeche wali layer aage wali ke peeche se nikalkar wapas jaati hai
export const LayerPeek: React.FC<
  Timing & {
    front: React.ReactNode;
    back: React.ReactNode;
    dir?: 'right' | 'left';
    travel?: number;
  }
> = ({front, back, dir = 'right', travel = 640, startSec = 0.5, durSec = 3}) => {
  const p = useP(startSec, durSec);
  const sign = dir === 'right' ? 1 : -1;
  const x = sign * travel * Math.sin(Math.PI * p);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{transform: `translateX(${x}px)`}}>{back}</AbsoluteFill>
      <AbsoluteFill style={{filter: 'drop-shadow(0 24px 56px rgba(0,0,0,0.6))'}}>
        {front}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- Previews ----------
const Photo: React.FC = () => (
  <AbsoluteFill
    style={{background: 'linear-gradient(135deg, #2A1B3D 0%, #7A3E5C 55%, #D98A5A 100%)'}}
  >
    <div
      style={{
        position: 'absolute',
        left: 1100,
        top: 230,
        width: 480,
        height: 480,
        borderRadius: 240,
        background: 'radial-gradient(circle at 35% 35%, #E8B76A, transparent 70%)',
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        right: SAFE.x,
        top: 700,
        height: 2,
        background: COLORS.line,
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        bottom: SAFE.y + 30,
        fontFamily: FONTS.title,
        fontSize: 140,
        color: COLORS.white,
      }}
    >
      Photo
    </div>
  </AbsoluteFill>
);

const Card: React.FC<{x: number; y: number; label: string; c1: string; c2: string}> = ({
  x,
  y,
  label,
  c1,
  c2,
}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: 760,
      height: 480,
      borderRadius: 28,
      background: `linear-gradient(135deg, ${c1}, ${c2})`,
      border: `1px solid ${COLORS.line}`,
      display: 'flex',
      alignItems: 'flex-end',
      padding: 36,
      boxSizing: 'border-box',
    }}
  >
    <div style={{fontFamily: FONTS.title, fontSize: 72, color: COLORS.white}}>{label}</div>
  </div>
);

const Base: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{background: `linear-gradient(135deg, ${COLORS.deep}, ${COLORS.space})`}}>
    {children}
  </AbsoluteFill>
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
    }}
  >
    {id}
  </div>
);

type Demo = {id: string; el: React.ReactElement};

const DEMOS: Demo[] = [
  {id: 'linear', el: <LinearReveal><Photo /></LinearReveal>},
  {id: 'iris', el: <IrisReveal><Photo /></IrisReveal>},
  {
    id: 'spotlight',
    el: (
      <Spotlight from={{x: 500, y: 420}} to={{x: 1350, y: 560}}>
        <Photo />
      </Spotlight>
    ),
  },
  {id: 'vignette', el: <Vignette><Photo /></Vignette>},
  {id: 'rounded', el: <RoundedReveal><Photo /></RoundedReveal>},
  {id: 'split', el: <SplitReveal><Photo /></SplitReveal>},
  {id: 'textmask', el: <TextMask text="VOYAGER"><Photo /></TextMask>},
  {
    id: 'layerpeek',
    el: (
      <LayerPeek
        front={<Card x={260} y={300} label="Front" c1="#0B1220" c2="#3F6AA8" />}
        back={<Card x={260} y={300} label="Back" c1="#7A3E5C" c2="#D98A5A" />}
      />
    ),
  },
];

const DEMO_SEC = 4.2;

const make = (d: Demo): React.FC => () => (
  <Base>
    {d.el}
    <Tag id={d.id} />
  </Base>
);

const All: React.FC = () => (
  <Base>
    {DEMOS.map((d, i) => (
      <Sequence key={d.id} from={i * sec(DEMO_SEC)} durationInFrames={sec(DEMO_SEC)}>
        <Base>
          {d.el}
          <Tag id={d.id} />
        </Base>
      </Sequence>
    ))}
  </Base>
);

export const PREVIEWS: PreviewItem[] = [
  {id: 'masks-all', component: All, durationInFrames: sec(DEMO_SEC) * DEMOS.length},
  ...DEMOS.map((d) => ({
    id: `mask-${d.id}`,
    component: make(d),
    durationInFrames: sec(DEMO_SEC),
  })),
];
