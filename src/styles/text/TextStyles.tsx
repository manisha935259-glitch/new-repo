import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, EASE, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {formatNumber, inOut, lerp, progress} from '../../design/anim';
import type {PreviewItem} from '../../design/types';

export type Side = 'left' | 'right';
type Base = {durSec?: number; side?: Side};

const SHADOW = `0 2px 28px ${COLORS.shadow}`;

const edge = (side: Side): React.CSSProperties =>
  side === 'left' ? {left: SAFE.x} : {right: SAFE.x};

const align = (side: Side): React.CSSProperties => ({
  textAlign: side,
  alignItems: side === 'left' ? 'flex-start' : 'flex-end',
});

const useLife = (durSec: number) => {
  const frame = useCurrentFrame();
  return {frame, life: inOut(frame, durSec)};
};

// 1. Lower third: neeche, patli line ke saath
export const LowerThird: React.FC<Base & {text: string; sub?: string}> = ({
  text,
  sub,
  side = 'left',
  durSec = 4,
}) => {
  const {frame, life} = useLife(durSec);
  const line = progress(frame, 0, 0.8, EASE.out);
  const t = progress(frame, 0.25, 0.7);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          bottom: SAFE.y + 40,
          display: 'flex',
          flexDirection: 'column',
          gap: 14,
          opacity: life,
          ...edge(side),
          ...align(side),
        }}
      >
        <div style={{width: 360 * line, height: 2, background: COLORS.accent}} />
        <div
          style={{
            fontFamily: FONTS.body,
            fontWeight: 600,
            fontSize: 52,
            color: COLORS.white,
            textShadow: SHADOW,
            opacity: t,
            transform: `translateY(${lerp(t, 16, 0)}px)`,
          }}
        >
          {text}
        </div>
        {sub ? (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: 24,
              letterSpacing: 3,
              textTransform: 'uppercase',
              color: COLORS.soft,
              textShadow: SHADOW,
              opacity: t,
            }}
          >
            {sub}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 2. Side callout: kinare par, line ke saath, mask reveal
export const SideCallout: React.FC<Base & {text: string; sub?: string}> = ({
  text,
  sub,
  side = 'left',
  durSec = 4,
}) => {
  const {frame, life} = useLife(durSec);
  const bar = progress(frame, 0, 0.7, EASE.out);
  const reveal = progress(frame, 0.2, 0.9, EASE.inOut);
  const subP = progress(frame, 0.7, 0.7);
  const hide = (1 - reveal) * 100;
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: '50%',
          transform: 'translateY(-50%)',
          display: 'flex',
          flexDirection: side === 'left' ? 'row' : 'row-reverse',
          gap: 28,
          opacity: life,
          ...edge(side),
        }}
      >
        <div
          style={{
            width: 3,
            background: COLORS.accent,
            transform: `scaleY(${bar})`,
            transformOrigin: 'top',
          }}
        />
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
            maxWidth: 620,
            ...align(side),
          }}
        >
          <div
            style={{
              clipPath: `inset(0 ${side === 'left' ? hide : 0}% 0 ${
                side === 'right' ? hide : 0
              }%)`,
              fontFamily: FONTS.elegant,
              fontWeight: 500,
              fontSize: 60,
              lineHeight: 1.15,
              color: COLORS.white,
              textShadow: SHADOW,
            }}
          >
            {text}
          </div>
          {sub ? (
            <div
              style={{
                fontFamily: FONTS.body,
                fontSize: 26,
                color: COLORS.soft,
                textShadow: SHADOW,
                opacity: subP,
              }}
            >
              {sub}
            </div>
          ) : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// 3. Big number: ginti ke saath chadhta number
export const BigNumber: React.FC<
  Base & {
    value: number;
    decimals?: number;
    prefix?: string;
    unit?: string;
    label?: string;
  }
> = ({value, decimals = 0, prefix, unit, label, side = 'left', durSec = 5}) => {
  const {frame, life} = useLife(durSec);
  const count = progress(frame, 0.2, 2.4, EASE.out);
  const rise = progress(frame, 0, 0.7);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: '50%',
          transform: 'translateY(-50%)',
          display: 'flex',
          flexDirection: 'column',
          gap: 10,
          opacity: life * rise,
          ...edge(side),
          ...align(side),
        }}
      >
        {label ? (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: 24,
              letterSpacing: 6,
              textTransform: 'uppercase',
              color: COLORS.accent,
              textShadow: SHADOW,
            }}
          >
            {label}
          </div>
        ) : null}
        <div
          style={{
            display: 'flex',
            alignItems: 'baseline',
            gap: 18,
            fontFamily: FONTS.numbers,
            fontWeight: 500,
            color: COLORS.white,
            textShadow: SHADOW,
            fontVariantNumeric: 'tabular-nums',
          }}
        >
          {prefix ? <span style={{fontSize: 60, color: COLORS.soft}}>{prefix}</span> : null}
          <span style={{fontSize: 150, lineHeight: 1}}>
            {formatNumber(value * count, decimals)}
          </span>
          {unit ? <span style={{fontSize: 56, color: COLORS.accent}}>{unit}</span> : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// 4. Date stamp: upar kone mein, letter-spacing expand
export const DateStamp: React.FC<Base & {text: string}> = ({
  text,
  side = 'left',
  durSec = 3,
}) => {
  const {frame, life} = useLife(durSec);
  const p = progress(frame, 0, 1.0, EASE.out);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: SAFE.y,
          display: 'flex',
          alignItems: 'center',
          gap: 18,
          flexDirection: side === 'left' ? 'row' : 'row-reverse',
          opacity: life,
          ...edge(side),
        }}
      >
        <div style={{width: 48 * p, height: 2, background: COLORS.accent}} />
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 30,
            letterSpacing: lerp(p, 0, 10),
            color: COLORS.white,
            textShadow: SHADOW,
            opacity: p,
          }}
        >
          {text}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// 5. Chapter card: beech mein, blur-in
export const ChapterCard: React.FC<{
  number: string;
  title: string;
  sub?: string;
  durSec?: number;
}> = ({number, title, sub, durSec = 5}) => {
  const {frame, life} = useLife(durSec);
  const a = progress(frame, 0.1, 0.8);
  const line = progress(frame, 0.3, 0.9, EASE.out);
  const t = progress(frame, 0.5, 1.1);
  const s = progress(frame, 1.1, 0.8);
  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        background: `rgba(5,7,13,${0.55 * life})`,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 26,
          opacity: life,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 24,
            letterSpacing: lerp(a, 2, 14),
            color: COLORS.accent,
            opacity: a,
          }}
        >
          CHAPTER {number}
        </div>
        <div style={{width: 160 * line, height: 2, background: COLORS.accent}} />
        <div
          style={{
            fontFamily: FONTS.elegant,
            fontWeight: 500,
            fontSize: 110,
            color: COLORS.white,
            textShadow: SHADOW,
            filter: `blur(${lerp(t, 18, 0)}px)`,
            opacity: t,
          }}
        >
          {title}
        </div>
        {sub ? (
          <div
            style={{
              fontFamily: FONTS.body,
              fontSize: 28,
              color: COLORS.soft,
              opacity: s,
            }}
          >
            {sub}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 6. Quote: elegant italic
export const QuoteText: React.FC<Base & {text: string; author?: string}> = ({
  text,
  author,
  side = 'left',
  durSec = 6,
}) => {
  const {frame, life} = useLife(durSec);
  const p = progress(frame, 0, 1.0);
  const a = progress(frame, 0.7, 0.8);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: '50%',
          transform: 'translateY(-50%)',
          maxWidth: 1000,
          display: 'flex',
          flexDirection: 'column',
          gap: 24,
          opacity: life,
          ...edge(side),
          ...align(side),
        }}
      >
        <div
          style={{
            fontFamily: FONTS.title,
            fontSize: 140,
            lineHeight: 0.6,
            color: COLORS.accent,
            opacity: p,
          }}
        >
          “
        </div>
        <div
          style={{
            fontFamily: FONTS.elegant,
            fontStyle: 'italic',
            fontWeight: 500,
            fontSize: 68,
            lineHeight: 1.2,
            color: COLORS.white,
            textShadow: SHADOW,
            opacity: p,
            transform: `translateY(${lerp(p, 20, 0)}px)`,
          }}
        >
          {text}
        </div>
        {author ? (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: 24,
              letterSpacing: 4,
              textTransform: 'uppercase',
              color: COLORS.soft,
              opacity: a,
            }}
          >
            — {author}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 7. Leader label: object par point karti line + label (x, y pixel mein)
export const LeaderLabel: React.FC<{
  x: number;
  y: number;
  text: string;
  sub?: string;
  dx?: number;
  dy?: number;
  durSec?: number;
}> = ({x, y, text, sub, dx = 240, dy = -150, durSec = 4}) => {
  const {frame, life} = useLife(durSec);
  const dot = progress(frame, 0, 0.4);
  const diag = progress(frame, 0.2, 0.6, EASE.out);
  const under = progress(frame, 0.7, 0.5, EASE.out);
  const t = progress(frame, 0.9, 0.6);
  const ex = x + dx;
  const ey = y + dy;
  const dir = dx >= 0 ? 1 : -1;
  const ux = ex + dir * 280 * under;
  return (
    <AbsoluteFill style={{opacity: life}}>
      <svg
        width={VIDEO.width}
        height={VIDEO.height}
        style={{position: 'absolute', left: 0, top: 0}}
      >
        <circle cx={x} cy={y} r={9 * dot} fill="none" stroke={COLORS.white} strokeWidth={2} />
        <circle cx={x} cy={y} r={3 * dot} fill={COLORS.accent} />
        <line
          x1={x}
          y1={y}
          x2={lerp(diag, x, ex)}
          y2={lerp(diag, y, ey)}
          stroke={COLORS.white}
          strokeWidth={2}
        />
        <line x1={ex} y1={ey} x2={ux} y2={ey} stroke={COLORS.white} strokeWidth={2} />
      </svg>
      <div
        style={{
          position: 'absolute',
          ...(dir === 1 ? {left: ex} : {right: VIDEO.width - ex}),
          bottom: VIDEO.height - ey + 14,
          width: 300,
          textAlign: dir === 1 ? 'left' : 'right',
          opacity: t,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.body,
            fontWeight: 600,
            fontSize: 34,
            color: COLORS.white,
            textShadow: SHADOW,
          }}
        >
          {text}
        </div>
        {sub ? (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: 20,
              letterSpacing: 2,
              color: COLORS.soft,
              marginTop: 6,
              textShadow: SHADOW,
            }}
          >
            {sub}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 8. Stat compare: do number saath mein
type Stat = {value: number; label: string};

export const StatCompare: React.FC<
  Base & {a: Stat; b: Stat; decimals?: number; unit?: string}
> = ({a, b, decimals = 0, unit, side = 'left', durSec = 6}) => {
  const {frame, life} = useLife(durSec);
  const count = progress(frame, 0.2, 2.2, EASE.out);
  const div = progress(frame, 0, 0.8, EASE.out);
  const col = (s: Stat) => (
    <div style={{display: 'flex', flexDirection: 'column', gap: 10}}>
      <div
        style={{
          fontFamily: FONTS.mono,
          fontSize: 22,
          letterSpacing: 5,
          textTransform: 'uppercase',
          color: COLORS.accent,
          textShadow: SHADOW,
        }}
      >
        {s.label}
      </div>
      <div
        style={{
          display: 'flex',
          alignItems: 'baseline',
          gap: 12,
          fontFamily: FONTS.numbers,
          fontWeight: 500,
          color: COLORS.white,
          textShadow: SHADOW,
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        <span style={{fontSize: 110, lineHeight: 1}}>
          {formatNumber(s.value * count, decimals)}
        </span>
        {unit ? <span style={{fontSize: 40, color: COLORS.soft}}>{unit}</span> : null}
      </div>
    </div>
  );
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: '50%',
          transform: 'translateY(-50%)',
          display: 'flex',
          flexDirection: 'row',
          alignItems: 'stretch',
          gap: 56,
          opacity: life,
          ...edge(side),
        }}
      >
        {col(a)}
        <div
          style={{
            width: 2,
            background: COLORS.line,
            transform: `scaleY(${div})`,
            transformOrigin: 'center',
          }}
        />
        {col(b)}
      </div>
    </AbsoluteFill>
  );
};

// 9. Timeline tag: saal + dot + line + label
export const TimelineTag: React.FC<Base & {year: string; label: string}> = ({
  year,
  label,
  side = 'left',
  durSec = 4,
}) => {
  const {frame, life} = useLife(durSec);
  const line = progress(frame, 0, 0.9, EASE.out);
  const t = progress(frame, 0.3, 0.7);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          bottom: SAFE.y + 40,
          display: 'flex',
          flexDirection: 'column',
          gap: 14,
          opacity: life,
          ...edge(side),
          ...align(side),
        }}
      >
        <div
          style={{
            fontFamily: FONTS.numbers,
            fontWeight: 500,
            fontSize: 84,
            lineHeight: 1,
            color: COLORS.accent,
            textShadow: SHADOW,
            opacity: t,
          }}
        >
          {year}
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            flexDirection: side === 'left' ? 'row' : 'row-reverse',
          }}
        >
          <div style={{width: 14, height: 14, borderRadius: 7, background: COLORS.white}} />
          <div style={{width: 420 * line, height: 2, background: COLORS.line}} />
        </div>
        <div
          style={{
            fontFamily: FONTS.body,
            fontWeight: 500,
            fontSize: 32,
            color: COLORS.white,
            textShadow: SHADOW,
            opacity: t,
          }}
        >
          {label}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// 10. Kicker: chhoti uppercase line, upar
export const Kicker: React.FC<Base & {text: string}> = ({
  text,
  side = 'left',
  durSec = 3,
}) => {
  const {frame, life} = useLife(durSec);
  const bar = progress(frame, 0, 0.6, EASE.out);
  const t = progress(frame, 0.2, 0.7);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: SAFE.y,
          display: 'flex',
          alignItems: 'center',
          gap: 16,
          flexDirection: side === 'left' ? 'row' : 'row-reverse',
          opacity: life,
          ...edge(side),
        }}
      >
        <div style={{width: 6, height: 34 * bar, background: COLORS.accent}} />
        <div
          style={{
            fontFamily: FONTS.body,
            fontWeight: 500,
            fontSize: 24,
            letterSpacing: 7,
            textTransform: 'uppercase',
            color: COLORS.white,
            textShadow: SHADOW,
            opacity: t,
            transform: `translateX(${lerp(t, side === 'left' ? -14 : 14, 0)}px)`,
          }}
        >
          {text}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- Previews (demo clips) ----------
const Backdrop: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill
    style={{
      background: `linear-gradient(135deg, ${COLORS.deep} 0%, #1B2740 55%, ${COLORS.space} 100%)`,
    }}
  >
    {children}
  </AbsoluteFill>
);

const make =
  (el: React.ReactElement): React.FC =>
  () => <Backdrop>{el}</Backdrop>;

const DEMOS: {id: string; el: React.ReactElement}[] = [
  {id: 'lowerthird', el: <LowerThird text="Voyager 1" sub="Interstellar space" durSec={5} />},
  {
    id: 'sidecallout',
    el: (
      <SideCallout
        text="The most distant human-made object"
        sub="Over 24 billion km from Earth"
        side="right"
        durSec={5}
      />
    ),
  },
  {
    id: 'bignumber',
    el: <BigNumber label="Distance from Earth" value={24500000000} unit="km" durSec={5} />,
  },
  {id: 'datestamp', el: <DateStamp text="05 SEP 1977" durSec={5} />},
  {
    id: 'chaptercard',
    el: <ChapterCard number="01" title="The Launch" sub="Cape Canaveral, 1977" durSec={5} />,
  },
  {
    id: 'quote',
    el: <QuoteText text="Look again at that dot." author="Carl Sagan" durSec={5} />,
  },
  {
    id: 'leaderlabel',
    el: <LeaderLabel x={1000} y={620} text="Golden Record" sub="Sounds of Earth" durSec={5} />,
  },
  {
    id: 'statcompare',
    el: (
      <StatCompare
        a={{value: 17, label: 'Speed km/s'}}
        b={{value: 24, label: 'Billion km away'}}
        durSec={5}
      />
    ),
  },
  {
    id: 'timelinetag',
    el: <TimelineTag year="1977" label="Launch from Cape Canaveral" durSec={5} />,
  },
  {id: 'kicker', el: <Kicker text="Voyager 1" durSec={5} />},
];

const All: React.FC = () => (
  <Backdrop>
    {DEMOS.map((d, i) => (
      <Sequence key={d.id} from={i * sec(5)} durationInFrames={sec(5)}>
        {d.el}
      </Sequence>
    ))}
  </Backdrop>
);

export const PREVIEWS: PreviewItem[] = [
  {id: 'text-all', component: All, durationInFrames: sec(5) * DEMOS.length},
  ...DEMOS.map((d) => ({
    id: `text-${d.id}`,
    component: make(d.el),
    durationInFrames: sec(5),
  })),
];
