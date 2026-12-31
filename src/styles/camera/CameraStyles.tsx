import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

type Timing = {startSec?: number; durSec?: number};

const W = VIDEO.width;
const H = VIDEO.height;
const FPS = VIDEO.fps;

// DESIGN.md: camera linear aur slow chalta hai, 1.08 se zyada zoom nahi.
export const CAM_MAX = 1.08;

const linear = (t: number) => t;

const useP = (startSec: number, durSec: number, easing = EASE.smooth) => {
  const frame = useCurrentFrame();
  return progress(frame, startSec, durSec, easing);
};

const camEase = (ease?: 'linear' | 'smooth') => (ease === 'linear' ? linear : EASE.smooth);

const camZoom = (z: number) => Math.min(z, CAM_MAX);

const Clip: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{overflow: 'hidden'}}>{children}</AbsoluteFill>
);

// 1. PushIn: dheere zoom in (from > to karo to pull-out). ox/oy = zoom ka kendra (%)
export const PushIn: React.FC<
  Timing & {
    children: React.ReactNode;
    from?: number;
    to?: number;
    ox?: number;
    oy?: number;
    ease?: 'linear' | 'smooth';
  }
> = ({children, from = 1, to = 1.16, ox = 50, oy = 50, startSec = 0, durSec = 5, ease}) => {
  const p = useP(startSec, durSec, camEase(ease));
  const a = camZoom(from);
  const b = camZoom(to);
  return (
    <Clip>
      <AbsoluteFill
        style={{transform: `scale(${lerp(p, a, b)})`, transformOrigin: `${ox}% ${oy}%`}}
      >
        {children}
      </AbsoluteFill>
    </Clip>
  );
};

// 2. Pan: oversize photo par side mein dheere khisakna. dir = content kis taraf jaata dikhe
export const Pan: React.FC<
  Timing & {
    children: React.ReactNode;
    dir?: 'left' | 'right' | 'up' | 'down';
    zoom?: number;
    ease?: 'linear' | 'smooth';
  }
> = ({children, dir = 'left', zoom = 1.2, startSec = 0, durSec = 5, ease}) => {
  const p = useP(startSec, durSec, camEase(ease));
  zoom = camZoom(zoom);
  const mx = ((zoom - 1) * W) / 2;
  const my = ((zoom - 1) * H) / 2;
  const x = dir === 'left' ? lerp(p, mx, -mx) : dir === 'right' ? lerp(p, -mx, mx) : 0;
  const y = dir === 'up' ? lerp(p, my, -my) : dir === 'down' ? lerp(p, -my, my) : 0;
  return (
    <Clip>
      <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) scale(${zoom})`}}>
        {children}
      </AbsoluteFill>
    </Clip>
  );
};

// 3. Tilt3D: halka 3D ghumav (perspective). ry/rx degree mein
export const Tilt3D: React.FC<
  Timing & {children: React.ReactNode; ry?: number; rx?: number; zoom?: number}
> = ({children, ry = 9, rx = 3, zoom = 1.14, startSec = 0, durSec = 5}) => {
  const p = useP(startSec, durSec);
  return (
    <Clip>
      <AbsoluteFill
        style={{
          transform: `perspective(1600px) rotateY(${lerp(p, -ry, ry)}deg) rotateX(${lerp(p, rx, -rx)}deg) scale(${zoom})`,
        }}
      >
        {children}
      </AbsoluteFill>
    </Clip>
  );
};

// 4. RackFocus: focus peeche se aage (ya aage se peeche) khinchta hai
export const RackFocus: React.FC<
  Timing & {
    back: React.ReactNode;
    front: React.ReactNode;
    to?: 'back' | 'front';
    maxBlur?: number;
  }
> = ({back, front, to = 'back', maxBlur = 18, startSec = 0.6, durSec = 1.6}) => {
  const p = useP(startSec, durSec, EASE.inOut);
  const backBlur = to === 'back' ? lerp(p, maxBlur, 0) : lerp(p, 0, maxBlur);
  const frontBlur = to === 'back' ? lerp(p, 0, maxBlur * 0.8) : lerp(p, maxBlur * 0.8, 0);
  return (
    <Clip>
      <AbsoluteFill style={{filter: `blur(${backBlur}px)`, transform: 'scale(1.04)'}}>{back}</AbsoluteFill>
      <AbsoluteFill style={{filter: `blur(${frontBlur}px)`}}>{front}</AbsoluteFill>
    </Clip>
  );
};

// 5. SpeedRamp: video/animation ki speed beech mein dheemi ya tez
// children ko (t, rate) milta hai. t = content ka samay (seconds). Video ke liye startFrom = t * fps.
export type RampKey = {at: number; rate: number};

const rateAt = (keys: RampKey[], t: number): number => {
  if (t <= keys[0].at) return keys[0].rate;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (t < b.at) return lerp((t - a.at) / (b.at - a.at), a.rate, b.rate);
  }
  return keys[keys.length - 1].rate;
};

export const SpeedRamp: React.FC<{
  keys: RampKey[];
  children: (t: number, rate: number) => React.ReactNode;
}> = ({keys, children}) => {
  const frame = useCurrentFrame();
  let t = 0;
  for (let f = 0; f < frame; f++) t += rateAt(keys, (f + 0.5) / FPS) / FPS;
  return <AbsoluteFill>{children(t, rateAt(keys, frame / FPS))}</AbsoluteFill>;
};

// 6. FreezeFrame: freezeAtSec par frame ruk jaata hai, halka zoom + dhundhla rang, pehle ek halki flash
export const FreezeFrame: React.FC<{
  freezeAtSec: number;
  children: (t: number) => React.ReactNode;
}> = ({freezeAtSec, children}) => {
  const frame = useCurrentFrame();
  const now = frame / FPS;
  const t = Math.min(now, freezeAtSec);
  const p = progress(frame, freezeAtSec, 0.8, EASE.out);
  const flash = Math.max(0, 1 - Math.max(0, now - freezeAtSec) / 0.25) * (now >= freezeAtSec ? 0.45 : 0);
  return (
    <Clip>
      <AbsoluteFill
        style={{
          transform: `scale(${lerp(p, 1, 1.05)})`,
          filter: `saturate(${lerp(p, 1, 0.55)}) brightness(${lerp(p, 1, 0.88)})`,
        }}
      >
        {children(t)}
      </AbsoluteFill>
      <AbsoluteFill
        style={{
          opacity: p * 0.7,
          background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(0,0,0,0.65) 100%)',
        }}
      />
      <AbsoluteFill style={{background: COLORS.white, opacity: flash}} />
    </Clip>
  );
};

// 7. Handheld: halka haath se pakda camera jaisa hilna (amp = kitna)
export const Handheld: React.FC<{children: React.ReactNode; amp?: number}> = ({
  children,
  amp = 1,
}) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const x = amp * (5 * Math.sin(t * 1.3) + 3 * Math.sin(t * 2.7 + 1));
  const y = amp * (4 * Math.sin(t * 1.1 + 2) + 2.5 * Math.sin(t * 3.1));
  const r = amp * 0.25 * Math.sin(t * 0.9);
  return (
    <Clip>
      <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) rotate(${r}deg) scale(1.04)`}}>
        {children}
      </AbsoluteFill>
    </Clip>
  );
};

// ---------- Previews ----------
const Scene: React.FC<{label?: string}> = ({label = 'Camera'}) => (
  <AbsoluteFill style={{background: 'linear-gradient(135deg, #0B1220 0%, #1B2E52 50%, #7A3E5C 100%)'}}>
    <AbsoluteFill
      style={{
        opacity: 0.35,
        backgroundImage:
          'repeating-linear-gradient(0deg, rgba(244,246,250,0.18) 0 2px, transparent 2px 120px), repeating-linear-gradient(90deg, rgba(244,246,250,0.18) 0 2px, transparent 2px 120px)',
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: 1180,
        top: 200,
        width: 460,
        height: 460,
        borderRadius: 230,
        background: 'radial-gradient(circle at 35% 35%, #E8B76A, transparent 70%)',
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: 420,
        top: 300,
        width: 600,
        height: 380,
        borderRadius: 20,
        border: `2px solid ${COLORS.line}`,
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: SAFE.x,
        bottom: SAFE.y + 20,
        fontFamily: FONTS.title,
        fontSize: 150,
        color: COLORS.white,
      }}
    >
      {label}
    </div>
  </AbsoluteFill>
);

const FrontShapes: React.FC = () => (
  <AbsoluteFill>
    {[220, 760, 1300].map((x, i) => (
      <div
        key={x}
        style={{
          position: 'absolute',
          left: x,
          top: 420 + i * 60,
          width: 300,
          height: 300,
          borderRadius: 150,
          background: 'radial-gradient(circle at 35% 35%, #7FB2FF, rgba(63,106,168,0.7) 70%)',
        }}
      />
    ))}
    <div
      style={{
        position: 'absolute',
        left: 1000,
        top: 120,
        fontFamily: FONTS.title,
        fontSize: 150,
        color: COLORS.white,
      }}
    >
      Near
    </div>
  </AbsoluteFill>
);

const Runner: React.FC<{t: number; note?: string}> = ({t, note}) => {
  const x = 200 + t * 300;
  return (
    <AbsoluteFill style={{background: 'linear-gradient(135deg, #0B1220 0%, #1B2E52 100%)'}}>
      <div style={{position: 'absolute', left: 120, right: 120, top: 540, height: 2, background: COLORS.line}} />
      <div style={{position: 'absolute', left: 200, width: x - 200, top: 538, height: 5, background: COLORS.accent}} />
      <div
        style={{
          position: 'absolute',
          left: x - 28,
          top: 512,
          width: 56,
          height: 56,
          borderRadius: 28,
          background: COLORS.white,
          boxShadow: `0 0 40px ${COLORS.accent}`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: SAFE.x,
          top: 200,
          fontFamily: FONTS.numbers,
          fontWeight: 500,
          fontSize: 120,
          color: COLORS.white,
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        {t.toFixed(1)}s
      </div>
      {note ? (
        <div style={{position: 'absolute', left: SAFE.x, top: 350, fontFamily: FONTS.mono, fontSize: 30, letterSpacing: 4, color: COLORS.accent}}>
          {note}
        </div>
      ) : null}
    </AbsoluteFill>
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
    }}
  >
    {id}
  </div>
);

const RAMP: RampKey[] = [
  {at: 0, rate: 1},
  {at: 1.5, rate: 1},
  {at: 2.5, rate: 0.25},
  {at: 4, rate: 0.25},
  {at: 5, rate: 1},
];

type Demo = {id: string; durSec: number; el: React.ReactElement};

const DEMOS: Demo[] = [
  {id: 'pushin', durSec: 5.5, el: <PushIn ox={70} oy={40} durSec={5.5}><Scene label="Push in" /></PushIn>},
  {id: 'pan', durSec: 5.5, el: <Pan durSec={5.5}><Scene label="Pan" /></Pan>},
  {id: 'tilt3d', durSec: 5.5, el: <Tilt3D durSec={5.5}><Scene label="Tilt 3D" /></Tilt3D>},
  {
    id: 'rackfocus',
    durSec: 4.5,
    el: <RackFocus back={<Scene label="Far" />} front={<FrontShapes />} />,
  },
  {
    id: 'speedramp',
    durSec: 7,
    el: (
      <SpeedRamp keys={RAMP}>
        {(t, rate) => <Runner t={t} note={`SPEED ${rate.toFixed(2)}x`} />}
      </SpeedRamp>
    ),
  },
  {
    id: 'freeze',
    durSec: 5.5,
    el: <FreezeFrame freezeAtSec={2.5}>{(t) => <Runner t={t} />}</FreezeFrame>,
  },
  {id: 'handheld', durSec: 5, el: <Handheld><Scene label="Handheld" /></Handheld>},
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
    id: 'camera-all',
    component: All,
    durationInFrames: DEMOS.reduce((s, d) => s + sec(d.durSec), 0),
  },
  ...DEMOS.map((d) => ({
    id: `cam-${d.id}`,
    component: make(d),
    durationInFrames: sec(d.durSec),
  })),
];
