import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {inOut, lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

type Timing = {startSec?: number; durSec?: number};
type Dir4 = 'left' | 'right' | 'up' | 'down';

const W = VIDEO.width;
const H = VIDEO.height;

const clamp01 = (n: number) => Math.max(0, Math.min(1, n));

// from = content kis taraf se aata hai
const fromVec = (dir: Dir4) =>
  dir === 'right'
    ? {x: 1, y: 0}
    : dir === 'left'
      ? {x: -1, y: 0}
      : dir === 'down'
        ? {x: 0, y: 1}
        : {x: 0, y: -1};

const useP = (startSec: number, durSec: number) => {
  const frame = useCurrentFrame();
  return progress(frame, startSec, durSec, EASE.inOut);
};

// 1. SlideIn: kinare se aata hai, rukta hai, wapas jaata hai
export const SlideIn: React.FC<{
  children: React.ReactNode;
  dir?: Dir4;
  distance?: number;
  durSec?: number;
  inSec?: number;
  outSec?: number;
}> = ({children, dir = 'right', distance = 700, durSec = 4, inSec = 0.9, outSec = 0.8}) => {
  const frame = useCurrentFrame();
  const life = inOut(frame, durSec, inSec, outSec);
  const v = fromVec(dir);
  return (
    <AbsoluteFill
      style={{
        opacity: life,
        transform: `translate(${v.x * distance * (1 - life)}px, ${v.y * distance * (1 - life)}px)`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

// 2. Parallax: kai layer alag-alag speed se chalti hain (depth: chhota = door/dheema)
// Rules: (1) har layer ko frame se bada rakho (kinara na dikhe), jitna travel*depth/2.
// (2) Text/label layers ke andar mat rakho, wo screen se bahar ja sakta hai.
//     Text ko ParallaxSlide ke upar alag overlay mein rakho.
export const ParallaxSlide: React.FC<
  Timing & {
    layers: React.ReactNode[];
    depths?: number[];
    dir?: 'left' | 'right';
    travel?: number;
  }
> = ({layers, depths = [0.25, 0.6, 1], dir = 'left', travel = 420, startSec = 0.3, durSec = 3.6}) => {
  const p = useP(startSec, durSec);
  const s = dir === 'left' ? -1 : 1;
  return (
    <AbsoluteFill>
      {layers.map((node, i) => (
        <AbsoluteFill
          key={i}
          style={{transform: `translateX(${s * travel * (depths[i] ?? 1) * (p - 0.5)}px)`}}
        >
          {node}
        </AbsoluteFill>
      ))}
    </AbsoluteFill>
  );
};

// 3. Stack: naya card upar aata hai, purane peeche chhote aur dhundhle hote jaate hain
export const StackSlide: React.FC<{
  items: React.ReactNode[];
  gapSec?: number;
  enterSec?: number;
  dir?: Dir4;
}> = ({items, gapSec = 1.4, enterSec = 0.9, dir = 'right'}) => {
  const frame = useCurrentFrame();
  const v = fromVec(dir);
  return (
    <AbsoluteFill>
      {items.map((node, i) => {
        const e = progress(frame, i * gapSec, enterSec, EASE.out);
        let depth = 0;
        for (let j = i + 1; j < items.length; j++) {
          depth += progress(frame, j * gapSec, enterSec, EASE.inOut);
        }
        return (
          <AbsoluteFill
            key={i}
            style={{
              padding: 90,
              opacity: clamp01(e * 3),
              transform: `translate(${v.x * W * (1 - e)}px, ${v.y * H * (1 - e) - 28 * depth}px) scale(${1 - 0.05 * depth})`,
              filter: `brightness(${1 - 0.3 * Math.min(depth, 2)})`,
            }}
          >
            <div
              style={{
                position: 'relative',
                width: '100%',
                height: '100%',
                borderRadius: 24,
                overflow: 'hidden',
                boxShadow: '0 30px 80px rgba(0,0,0,0.55)',
              }}
            >
              {node}
            </div>
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};

// 4. SlideBehind: peeche wali layer aage wali ke peeche se nikalkar bahar rukti hai
export const SlideBehind: React.FC<
  Timing & {
    front: React.ReactNode;
    back: React.ReactNode;
    dir?: 'right' | 'left';
    travel?: number;
  }
> = ({front, back, dir = 'right', travel = 520, startSec = 0.5, durSec = 1.4}) => {
  const p = useP(startSec, durSec);
  const sign = dir === 'right' ? 1 : -1;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{transform: `translateX(${sign * travel * p}px)`}}>{back}</AbsoluteFill>
      <AbsoluteFill style={{filter: 'drop-shadow(0 24px 56px rgba(0,0,0,0.6))'}}>
        {front}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// 5. SplitScreen: do panel do taraf se aakar beech mein milte hain
export const SplitScreen: React.FC<
  Timing & {
    left: React.ReactNode;
    right: React.ReactNode;
    ratio?: number;
    gap?: number;
  }
> = ({left, right, ratio = 0.5, gap = 6, startSec = 0.4, durSec = 1.2}) => {
  const p = useP(startSec, durSec);
  const leftW = W * ratio - gap / 2;
  const rightW = W - leftW - gap;
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: 0,
          height: H,
          width: leftW,
          left: lerp(p, -leftW, 0),
          overflow: 'hidden',
        }}
      >
        {left}
      </div>
      <div
        style={{
          position: 'absolute',
          top: 0,
          height: H,
          width: rightW,
          left: lerp(p, W, leftW + gap),
          overflow: 'hidden',
        }}
      >
        {right}
      </div>
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: leftW,
          width: gap,
          background: COLORS.accent,
          opacity: p,
        }}
      />
    </AbsoluteFill>
  );
};

// 6. Carousel: photo ek ke baad ek, beech wali badi aur roshan
export const Carousel: React.FC<{
  items: React.ReactNode[];
  holdSec?: number;
  moveSec?: number;
  cardW?: number;
  cardH?: number;
  gap?: number;
}> = ({items, holdSec = 1.4, moveSec = 0.9, cardW = 1000, cardH = 620, gap = 70}) => {
  const frame = useCurrentFrame();
  const t = frame / VIDEO.fps;
  const step = holdSec + moveSec;
  const n = items.length;
  const k = Math.min(Math.floor(t / step), n - 1);
  const within = t - k * step;
  const mv = k >= n - 1 ? 0 : EASE.inOut(clamp01((within - holdSec) / moveSec));
  const f = k + mv;
  return (
    <AbsoluteFill>
      {items.map((node, i) => {
        const d = clamp01(Math.abs(i - f));
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              top: (H - cardH) / 2,
              left: W / 2 - cardW / 2 + (i - f) * (cardW + gap),
              width: cardW,
              height: cardH,
              borderRadius: 24,
              overflow: 'hidden',
              transform: `scale(${lerp(d, 1, 0.82)})`,
              filter: `brightness(${lerp(d, 1, 0.45)})`,
              boxShadow: '0 30px 80px rgba(0,0,0,0.5)',
            }}
          >
            {node}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------- Previews ----------
const PALETTE: [string, string][] = [
  ['#0B1220', '#3F6AA8'],
  ['#2A1B3D', '#D98A5A'],
  ['#0F2A2E', '#4FA39A'],
  ['#2D1F10', '#E8B76A'],
  ['#1A1F3A', '#8E7CC3'],
];

const Panel: React.FC<{label: string; i: number}> = ({label, i}) => {
  const [c1, c2] = PALETTE[i % PALETTE.length];
  return (
    <AbsoluteFill style={{background: `linear-gradient(135deg, ${c1} 0%, ${c2} 100%)`}}>
      <div
        style={{
          position: 'absolute',
          right: 120,
          top: 120,
          width: 260,
          height: 260,
          borderRadius: 130,
          background: 'radial-gradient(circle at 35% 35%, rgba(255,255,255,0.45), transparent 70%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 60,
          bottom: 40,
          fontFamily: FONTS.title,
          fontSize: 110,
          color: COLORS.white,
        }}
      >
        {label}
      </div>
    </AbsoluteFill>
  );
};

const Box: React.FC<{x: number; y: number; w: number; h: number; label: string; i: number}> = ({
  x,
  y,
  w,
  h,
  label,
  i,
}) => {
  const [c1, c2] = PALETTE[i % PALETTE.length];
  return (
    <div
      style={{
        position: 'absolute',
        left: x,
        top: y,
        width: w,
        height: h,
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
};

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

const ParallaxBack: React.FC = () => (
  <AbsoluteFill
    style={{
      left: -160,
      right: -160,
      background: 'linear-gradient(135deg, #0B1220 0%, #1B2E52 55%, #3F6AA8 100%)',
    }}
  />
);

const ParallaxMid: React.FC = () => (
  <AbsoluteFill>
    {[300, 900, 1500].map((x, i) => (
      <div
        key={x}
        style={{
          position: 'absolute',
          left: x,
          top: 180 + i * 90,
          width: 220,
          height: 220,
          borderRadius: 110,
          background: 'radial-gradient(circle at 35% 35%, #7FB2FF, transparent 70%)',
        }}
      />
    ))}
  </AbsoluteFill>
);

// Sirf neeche ka andhera kinara (text nahi). Kinara bahut bada, taaki hilne par khali jagah na dikhe.
const ParallaxFront: React.FC = () => (
  <AbsoluteFill>
    <div
      style={{
        position: 'absolute',
        left: -400,
        right: -400,
        bottom: 0,
        height: 260,
        background: 'linear-gradient(to top, #05070D 40%, rgba(5,7,13,0))',
      }}
    />
  </AbsoluteFill>
);

// Text hilne wali layers ke upar, alag se (nahi hilta)
const ParallaxLabel: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      left: SAFE.x,
      bottom: SAFE.y + 20,
      fontFamily: FONTS.title,
      fontSize: 130,
      color: COLORS.white,
    }}
  >
    Parallax
  </div>
);

type Demo = {id: string; durSec: number; el: React.ReactElement};

const DEMOS: Demo[] = [
  {
    id: 'slidein',
    durSec: 4,
    el: (
      <SlideIn dir="right">
        <Box x={1000} y={290} w={760} h={500} label="Slide in" i={1} />
      </SlideIn>
    ),
  },
  {
    id: 'parallax',
    durSec: 4.5,
    el: (
      <>
        <ParallaxSlide
          layers={[<ParallaxBack key="b" />, <ParallaxMid key="m" />, <ParallaxFront key="f" />]}
        />
        <ParallaxLabel />
      </>
    ),
  },
  {
    id: 'stack',
    durSec: 7,
    el: (
      <StackSlide
        items={[
          <Panel key="1" label="One" i={0} />,
          <Panel key="2" label="Two" i={1} />,
          <Panel key="3" label="Three" i={2} />,
          <Panel key="4" label="Four" i={3} />,
        ]}
      />
    ),
  },
  {
    id: 'slidebehind',
    durSec: 4,
    el: (
      <SlideBehind
        front={<Box x={260} y={300} w={760} h={480} label="Front" i={0} />}
        back={<Box x={260} y={300} w={760} h={480} label="Back" i={1} />}
      />
    ),
  },
  {
    id: 'splitscreen',
    durSec: 4,
    el: <SplitScreen left={<Panel label="Left" i={0} />} right={<Panel label="Right" i={1} />} />,
  },
  {
    id: 'carousel',
    durSec: 11,
    el: (
      <Carousel
        items={[
          <Panel key="1" label="1977" i={0} />,
          <Panel key="2" label="1979" i={1} />,
          <Panel key="3" label="1980" i={2} />,
          <Panel key="4" label="1990" i={3} />,
          <Panel key="5" label="2012" i={4} />,
        ]}
      />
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
    id: 'slides-all',
    component: All,
    durationInFrames: DEMOS.reduce((s, d) => s + sec(d.durSec), 0),
  },
  ...DEMOS.map((d) => ({
    id: `slide-${d.id}`,
    component: make(d),
    durationInFrames: sec(d.durSec),
  })),
];
