import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {formatNumber, inOut, lerp, progress} from '../../design/anim';
import {Scrim} from '../../design/Scrim';
import type {PreviewItem} from '../../design/types';

type Timing = {startSec?: number; durSec?: number};

const W = VIDEO.width;
const H = VIDEO.height;
const clamp01 = (n: number) => Math.max(0, Math.min(1, n));
const linear = (t: number) => t;
const SHADOW = `0 2px 28px ${COLORS.shadow}`;

const PALETTE: [string, string][] = [
  ['#0B1220', '#3F6AA8'],
  ['#2A1B3D', '#D98A5A'],
  ['#0F2A2E', '#4FA39A'],
  ['#2D1F10', '#E8B76A'],
  ['#1A1F3A', '#8E7CC3'],
];

// 1. RoadmapStrip: 15-20 photo/text ek ke baad ek, bilkul same speed, beech wala roshan
export type RoadItem = {year: string; title: string; node?: React.ReactNode};

export const RoadmapStrip: React.FC<{
  items: RoadItem[];
  perItemSec?: number;
  cardW?: number;
  cardH?: number;
  gap?: number;
}> = ({items, perItemSec = 0.9, cardW = 460, cardH = 560, gap = 60}) => {
  const frame = useCurrentFrame();
  const t = frame / VIDEO.fps;
  const speed = (cardW + gap) / perItemSec;
  // shuru mein halka accelerate, phir ek jaisi speed
  const tEff = t < 0.5 ? 0 : t < 1.1 ? ((t - 0.5) * (t - 0.5)) / 1.2 : 0.3 + (t - 1.1);
  const offset = speed * tEff;
  const cardTop = 190;
  const lineY = cardTop + cardH + 62;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 0, right: 0, top: lineY, height: 2, background: COLORS.line}} />
      {items.map((it, i) => {
        const cx = W / 2 + i * (cardW + gap) - offset;
        if (Math.abs(cx - W / 2) > W) return null;
        const d = clamp01(Math.abs(cx - W / 2) / (cardW + gap));
        const [c1, c2] = PALETTE[i % PALETTE.length];
        return (
          <React.Fragment key={i}>
            <div
              style={{
                position: 'absolute',
                left: cx - cardW / 2,
                top: cardTop,
                width: cardW,
                height: cardH,
                borderRadius: 22,
                overflow: 'hidden',
                background: 'rgba(11,18,32,0.9)',
                border: `1px solid ${COLORS.line}`,
                boxShadow: '0 24px 70px rgba(0,0,0,0.5)',
                transform: `scale(${lerp(d, 1, 0.86)})`,
                opacity: lerp(d, 1, 0.5),
              }}
            >
              <div
                style={{
                  position: 'relative',
                  width: '100%',
                  height: cardH - 150,
                  background: `linear-gradient(135deg, ${c1}, ${c2})`,
                }}
              >
                {it.node}
              </div>
              <div style={{padding: '18px 26px'}}>
                <div
                  style={{
                    fontFamily: FONTS.numbers,
                    fontWeight: 500,
                    fontSize: 40,
                    color: COLORS.accent,
                  }}
                >
                  {it.year}
                </div>
                <div style={{fontFamily: FONTS.body, fontWeight: 500, fontSize: 28, color: COLORS.white}}>
                  {it.title}
                </div>
              </div>
            </div>
            <div
              style={{
                position: 'absolute',
                left: cx - 8,
                top: lineY - 7,
                width: 16,
                height: 16,
                borderRadius: 8,
                background: d < 0.25 ? COLORS.accent : COLORS.muted,
                transform: `scale(${lerp(d, 1.3, 0.8)})`,
              }}
            />
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};

// 2. TimelineBar: neeche bar bharta hai, tareekhein ek-ek karke aati hain
// at = 0.06 se 0.94 ke beech rakho, warna label kinare par kat sakta hai.
export type Mark = {at: number; date: string; label: string};

export const TimelineBar: React.FC<Timing & {marks: Mark[]; scrim?: number}> = ({
  marks,
  startSec = 0.4,
  durSec = 5,
  scrim = 0.5,
}) => {
  const frame = useCurrentFrame();
  const p = progress(frame, startSec, durSec, linear);
  const life = inOut(frame, startSec + durSec + 1.2, 0.6, 0.6);
  const x0 = SAFE.x;
  const x1 = W - SAFE.x;
  const y = H - SAFE.y - 150;
  return (
    <AbsoluteFill>
      <Scrim at="bottom" strength={scrim} opacity={life} />
      <div style={{opacity: life}}>
        <div style={{position: 'absolute', left: x0, width: x1 - x0, top: y, height: 2, background: COLORS.line}} />
        <div style={{position: 'absolute', left: x0, width: (x1 - x0) * p, top: y - 1, height: 4, background: COLORS.accent}} />
        <div
          style={{
            position: 'absolute',
            left: x0 + (x1 - x0) * p - 7,
            top: y - 6,
            width: 14,
            height: 14,
            borderRadius: 7,
            background: COLORS.white,
            boxShadow: `0 0 18px ${COLORS.accent}`,
            opacity: p < 1 ? 1 : 0,
          }}
        />
        {marks.map((m, i) => {
          const a = clamp01((p - m.at) * 25);
          const x = x0 + m.at * (x1 - x0);
          return (
            <div key={i} style={{opacity: a}}>
              <div
                style={{
                  position: 'absolute',
                  left: x - 8,
                  top: y - 7,
                  width: 16,
                  height: 16,
                  borderRadius: 8,
                  background: COLORS.accent,
                  transform: `scale(${lerp(a, 0.4, 1)})`,
                }}
              />
              <div
                style={{
                  position: 'absolute',
                  left: x - 150,
                  width: 300,
                  top: y - 62 + (1 - a) * 8,
                  textAlign: 'center',
                  fontFamily: FONTS.numbers,
                  fontWeight: 500,
                  fontSize: 38,
                  color: COLORS.accent,
                  textShadow: SHADOW,
                }}
              >
                {m.date}
              </div>
              <div
                style={{
                  position: 'absolute',
                  left: x - 150,
                  width: 300,
                  top: y + 28 - (1 - a) * 8,
                  textAlign: 'center',
                  fontFamily: FONTS.body,
                  fontWeight: 500,
                  fontSize: 28,
                  color: COLORS.white,
                  textShadow: SHADOW,
                }}
              >
                {m.label}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// 3. HScroll: lambi photo/map par dheere se side mein pan
export const HScroll: React.FC<
  Timing & {children: React.ReactNode; contentWidth: number; dir?: 'left' | 'right'}
> = ({children, contentWidth, dir = 'left', startSec = 0.4, durSec = 4.5}) => {
  const frame = useCurrentFrame();
  const p = progress(frame, startSec, durSec, EASE.inOut);
  const span = contentWidth - W;
  const x = dir === 'left' ? lerp(p, 0, -span) : lerp(p, -span, 0);
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: contentWidth,
          height: H,
          transform: `translateX(${x}px)`,
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};

// 4. VList: list ek-ek line judti hai, naya beech mein, purane upar khisakte hain
export type ListItem = {title: string; sub?: string};

export const VList: React.FC<{
  items: ListItem[];
  gapSec?: number;
  side?: 'left' | 'right';
  rowH?: number;
}> = ({items, gapSec = 1.3, side = 'left', rowH = 130}) => {
  const frame = useCurrentFrame();
  const es = items.map((_, i) => progress(frame, 0.3 + i * gapSec, 0.7, EASE.out));
  const f = es.reduce((s, e) => s + e, 0);
  return (
    <AbsoluteFill>
      <Scrim at={side} strength={0.5} />
      {items.map((it, i) => {
        const age = Math.max(0, f - 1 - i);
        const op = es[i] * (1 - 0.65 * clamp01(age / 2.2));
        const y = H / 2 + (i - (f - 1)) * rowH - rowH / 2;
        const newest = age < 0.5;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              top: y,
              height: rowH,
              display: 'flex',
              alignItems: 'center',
              gap: 28,
              flexDirection: side === 'left' ? 'row' : 'row-reverse',
              textAlign: side,
              opacity: op,
              ...(side === 'left' ? {left: SAFE.x} : {right: SAFE.x}),
            }}
          >
            <div
              style={{
                fontFamily: FONTS.mono,
                fontSize: 30,
                letterSpacing: 3,
                color: COLORS.accent,
                textShadow: SHADOW,
              }}
            >
              {String(i + 1).padStart(2, '0')}
            </div>
            <div style={{width: 3, height: 60, background: newest ? COLORS.accent : COLORS.line}} />
            <div>
              <div
                style={{
                  fontFamily: FONTS.body,
                  fontWeight: 600,
                  fontSize: 54,
                  color: newest ? COLORS.white : COLORS.soft,
                  textShadow: SHADOW,
                }}
              >
                {it.title}
              </div>
              {it.sub ? (
                <div style={{fontFamily: FONTS.mono, fontSize: 24, letterSpacing: 2, color: COLORS.soft, textShadow: SHADOW}}>
                  {it.sub}
                </div>
              ) : null}
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// 5. RouteDraw: naksha par raasta kheenchta hai, dot chalta hai, padav par label
export type RoutePt = {x: number; y: number; label?: string; sub?: string; pos?: 'up' | 'down'};

const cr = (p0: number, p1: number, p2: number, p3: number, t: number) =>
  0.5 *
  (2 * p1 +
    (-p0 + p2) * t +
    (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
    (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);

const routeAt = (pts: RoutePt[], u: number): [number, number] => {
  const n = pts.length;
  const i = Math.max(0, Math.min(Math.floor(u), n - 2));
  const t = u - i;
  const g = (k: number) => pts[Math.max(0, Math.min(n - 1, k))];
  const a = g(i - 1);
  const b = g(i);
  const c = g(i + 1);
  const d = g(i + 2);
  return [cr(a.x, b.x, c.x, d.x, t), cr(a.y, b.y, c.y, d.y, t)];
};

const polyUpTo = (pts: RoutePt[], u: number): string => {
  const k = Math.max(2, Math.round(u * 40));
  const out: string[] = [];
  for (let s = 0; s <= k; s++) {
    const [x, y] = routeAt(pts, (u * s) / k);
    out.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  }
  return out.join(' ');
};

export const RouteDraw: React.FC<Timing & {points: RoutePt[]}> = ({
  points,
  startSec = 0.4,
  durSec = 5,
}) => {
  const frame = useCurrentFrame();
  const p = progress(frame, startSec, durSec, EASE.inOut);
  const n = points.length;
  const u = p * (n - 1);
  const [dx, dy] = routeAt(points, u);
  const fadeIn = progress(frame, 0, 0.6, EASE.out);
  return (
    <AbsoluteFill style={{opacity: fadeIn}}>
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <polyline
          points={polyUpTo(points, n - 1)}
          fill="none"
          stroke={COLORS.line}
          strokeWidth={2}
          strokeDasharray="4 10"
        />
        {u > 0.01 ? (
          <polyline
            points={polyUpTo(points, u)}
            fill="none"
            stroke={COLORS.accent}
            strokeWidth={4}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ) : null}
        {points.map((pt, i) => (
          <circle
            key={i}
            cx={pt.x}
            cy={pt.y}
            r={u >= i - 0.02 ? 9 : 6}
            fill={u >= i - 0.02 ? COLORS.white : COLORS.muted}
          />
        ))}
        <circle cx={dx} cy={dy} r={18} fill={COLORS.accent} opacity={0.25} />
        <circle cx={dx} cy={dy} r={8} fill={COLORS.accent} />
      </svg>
      {points.map((pt, i) => {
        if (!pt.label) return null;
        const a = clamp01((u - i + 0.02) * 6);
        const up = (pt.pos ?? 'up') === 'up';
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: pt.x - 160,
              width: 320,
              textAlign: 'center',
              top: up ? pt.y - 96 - (1 - a) * -8 : pt.y + 26 + (1 - a) * -8,
              opacity: a,
            }}
          >
            <div style={{fontFamily: FONTS.body, fontWeight: 600, fontSize: 32, color: COLORS.white, textShadow: SHADOW}}>
              {pt.label}
            </div>
            {pt.sub ? (
              <div style={{fontFamily: FONTS.mono, fontSize: 20, letterSpacing: 2, color: COLORS.soft, textShadow: SHADOW}}>
                {pt.sub}
              </div>
            ) : null}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// 6. ProgressRing: gol ring bharta hai, andar number ginti ke saath
export const ProgressRing: React.FC<{
  fill: number; // 0 se 1
  value: number;
  unit?: string;
  label?: string;
  decimals?: number;
  side?: 'left' | 'right';
  durSec?: number;
}> = ({fill, value, unit, label, decimals = 0, side = 'left', durSec = 5}) => {
  const frame = useCurrentFrame();
  const life = inOut(frame, durSec);
  const p = progress(frame, 0.2, 2.4, EASE.out);
  const size = 420;
  const r = 170;
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: '50%',
          transform: 'translateY(-50%)',
          width: size,
          opacity: life,
          ...(side === 'left' ? {left: SAFE.x} : {right: SAFE.x}),
        }}
      >
        <div style={{position: 'relative', width: size, height: size}}>
          <svg width={size} height={size} style={{transform: 'rotate(-90deg)'}}>
            <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={COLORS.line} strokeWidth={8} />
            <circle
              cx={size / 2}
              cy={size / 2}
              r={r}
              fill="none"
              stroke={COLORS.accent}
              strokeWidth={10}
              strokeLinecap="round"
              pathLength={100}
              strokeDasharray={100}
              strokeDashoffset={100 - 100 * fill * p}
            />
          </svg>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 4,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.numbers,
                fontWeight: 500,
                fontSize: 96,
                lineHeight: 1,
                color: COLORS.white,
                textShadow: SHADOW,
                fontVariantNumeric: 'tabular-nums',
              }}
            >
              {formatNumber(value * p, decimals)}
            </div>
            {unit ? (
              <div style={{fontFamily: FONTS.mono, fontSize: 26, letterSpacing: 4, color: COLORS.accent}}>
                {unit}
              </div>
            ) : null}
          </div>
        </div>
        {label ? (
          <div
            style={{
              marginTop: 18,
              textAlign: 'center',
              fontFamily: FONTS.mono,
              fontSize: 24,
              letterSpacing: 5,
              textTransform: 'uppercase',
              color: COLORS.soft,
              textShadow: SHADOW,
            }}
          >
            {label}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// ---------- Previews ----------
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

const ROAD: RoadItem[] = [
  {year: '1977', title: 'Launch'},
  {year: '1978', title: 'Asteroid belt'},
  {year: '1979', title: 'Jupiter'},
  {year: '1980', title: 'Saturn'},
  {year: '1981', title: 'Titan data'},
  {year: '1985', title: 'Past Uranus'},
  {year: '1990', title: 'Pale Blue Dot'},
  {year: '1998', title: 'Farthest probe'},
  {year: '2004', title: 'Termination shock'},
  {year: '2012', title: 'Heliopause'},
  {year: '2018', title: 'Plasma wave'},
  {year: '2023', title: 'Glitch'},
];

const MARKS: Mark[] = [
  {at: 0.08, date: '1977', label: 'Launch'},
  {at: 0.3, date: '1979', label: 'Jupiter'},
  {at: 0.5, date: '1980', label: 'Saturn'},
  {at: 0.7, date: '1990', label: 'Pale Blue Dot'},
  {at: 0.92, date: '2012', label: 'Interstellar'},
];

const WIDE_W = 5760;
const WideStrip: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      inset: 0,
      background: 'linear-gradient(90deg, #0B1220 0%, #1B2E52 25%, #7A3E5C 60%, #D98A5A 100%)',
    }}
  >
    {[0, 1, 2, 3, 4, 5].map((i) => (
      <div key={i} style={{position: 'absolute', left: i * 960 + 160, top: 0, bottom: 0}}>
        <div style={{position: 'absolute', top: 300, width: 2, height: 480, background: COLORS.line}} />
        <div
          style={{
            position: 'absolute',
            top: 380,
            left: 36,
            fontFamily: FONTS.title,
            fontSize: 150,
            color: COLORS.white,
          }}
        >
          {1977 + i * 7}
        </div>
      </div>
    ))}
  </div>
);

const ROUTE: RoutePt[] = [
  {x: 300, y: 820, label: 'Earth', sub: '1977', pos: 'down'},
  {x: 620, y: 470, label: 'Jupiter', sub: '1979', pos: 'up'},
  {x: 980, y: 330, label: 'Saturn', sub: '1980', pos: 'up'},
  {x: 1380, y: 540, label: 'Heliopause', sub: '2012', pos: 'down'},
  {x: 1680, y: 250, label: 'Interstellar', sub: 'today', pos: 'down'},
];

type Demo = {id: string; durSec: number; el: React.ReactElement};

const DEMOS: Demo[] = [
  {id: 'roadmap', durSec: 11.5, el: <RoadmapStrip items={ROAD} />},
  {id: 'timeline', durSec: 7, el: <TimelineBar marks={MARKS} />},
  {
    id: 'hscroll',
    durSec: 5.5,
    el: (
      <HScroll contentWidth={WIDE_W}>
        <WideStrip />
      </HScroll>
    ),
  },
  {
    id: 'vlist',
    durSec: 8,
    el: (
      <VList
        items={[
          {title: 'Launch', sub: '05 SEP 1977'},
          {title: 'Jupiter flyby', sub: 'MAR 1979'},
          {title: 'Saturn and Titan', sub: 'NOV 1980'},
          {title: 'Pale Blue Dot', sub: '14 FEB 1990'},
          {title: 'Interstellar space', sub: '2012'},
        ]}
      />
    ),
  },
  {id: 'route', durSec: 6.5, el: <RouteDraw points={ROUTE} />},
  {
    id: 'ring',
    durSec: 5,
    el: <ProgressRing fill={0.68} value={68} unit="PERCENT" label="Power left" />,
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
    id: 'sequences-all',
    component: All,
    durationInFrames: DEMOS.reduce((s, d) => s + sec(d.durSec), 0),
  },
  ...DEMOS.map((d) => ({
    id: `seq-${d.id}`,
    component: make(d),
    durationInFrames: sec(d.durSec),
  })),
];
