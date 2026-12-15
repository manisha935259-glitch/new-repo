import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {COLORS, FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {TONES} from '../../design/tone';
import type {Tone} from '../../design/tone';
import {Scrim} from '../../design/Scrim';
import type {PreviewItem} from '../../design/types';

// Ek shabd: text + kab shuru + kab khatam (seconds mein). Voice timing se aayega.
export type Word = {text: string; start: number; end: number};

type CaptionProps = {
  words: Word[];
  maxWords?: number;
  tone?: Tone;
  scrim?: number;
};

const groupLines = (words: Word[], maxWords: number, maxChars: number): Word[][] => {
  const lines: Word[][] = [];
  let cur: Word[] = [];
  let chars = 0;
  for (const w of words) {
    const add = w.text.length + 1;
    if (cur.length > 0 && (cur.length >= maxWords || chars + add > maxChars)) {
      lines.push(cur);
      cur = [];
      chars = 0;
    }
    cur.push(w);
    chars += add;
    if (/[.!?।]$/.test(w.text)) {
      lines.push(cur);
      cur = [];
      chars = 0;
    }
  }
  if (cur.length) lines.push(cur);
  return lines;
};

// Abhi kaun si line dikhani hai, kaun sa shabd bol raha hai, fade kitna hai.
const useCaption = (words: Word[], maxWords: number) => {
  const frame = useCurrentFrame();
  const t = frame / VIDEO.fps;
  const lines = React.useMemo(() => groupLines(words, maxWords, 34), [words, maxWords]);

  let idx = -1;
  lines.forEach((l, i) => {
    if (t >= l[0].start - 0.05) idx = i;
  });
  const line = idx >= 0 ? lines[idx] : null;
  if (!line || t >= line[line.length - 1].end + 0.2) {
    return {line: null as Word[] | null, t, active: -1, fade: 0};
  }

  const fadeIn = (t - (line[0].start - 0.05)) / 0.15;
  const fadeOut = (line[line.length - 1].end + 0.2 - t) / 0.15;
  const fade = Math.max(0, Math.min(1, fadeIn, fadeOut));

  let active = 0;
  line.forEach((w, i) => {
    if (t >= w.start) active = i;
  });
  return {line, t, active, fade};
};

const Wrap: React.FC<{bottom: number; children: React.ReactNode}> = ({bottom, children}) => (
  <div
    style={{
      position: 'absolute',
      left: 0,
      right: 0,
      bottom,
      display: 'flex',
      justifyContent: 'center',
      padding: `0 ${SAFE.x}px`,
    }}
  >
    {children}
  </div>
);

// 1. Clean: safed text, halka shadow, neeche scrim
export const CaptionClean: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.45,
}) => {
  const {line, fade} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      <Scrim at="bottom" tone={tone} strength={scrim} />
      {line ? (
        <Wrap bottom={SAFE.y + 30}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 600,
              fontSize: 56,
              lineHeight: 1.25,
              textAlign: 'center',
              color: pal.primary,
              textShadow: `0 2px 24px ${pal.shadow}`,
              opacity: fade,
              transform: `translateY(${(1 - fade) * 10}px)`,
            }}
          >
            {line.map((w) => w.text).join(' ')}
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 2. Highlight: bol rahe shabd ka rang badalta hai
export const CaptionHighlight: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.45,
}) => {
  const {line, active, fade, t} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      <Scrim at="bottom" tone={tone} strength={scrim} />
      {line ? (
        <Wrap bottom={SAFE.y + 30}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 600,
              fontSize: 56,
              lineHeight: 1.25,
              textAlign: 'center',
              textShadow: `0 2px 24px ${pal.shadow}`,
              opacity: fade,
            }}
          >
            {line.map((w, i) => {
              const spoken = t >= w.start;
              const isActive = i === active;
              return (
                <span
                  key={i}
                  style={{
                    color: isActive ? pal.accent : pal.primary,
                    opacity: spoken ? 1 : 0.5,
                    marginRight: i < line.length - 1 ? 16 : 0,
                  }}
                >
                  {w.text}
                </span>
              );
            })}
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 3. Bar: halke dhundhle patti ke andar text
export const CaptionBar: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
}) => {
  const {line, fade} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      {line ? (
        <Wrap bottom={SAFE.y + 20}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 500,
              fontSize: 48,
              lineHeight: 1.25,
              textAlign: 'center',
              color: pal.primary,
              background: `rgba(${pal.scrim},0.62)`,
              backdropFilter: 'blur(10px)',
              padding: '16px 38px',
              borderRadius: 12,
              border: `1px solid ${pal.line}`,
              opacity: fade,
              transform: `translateY(${(1 - fade) * 8}px)`,
            }}
          >
            {line.map((w) => w.text).join(' ')}
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 4. Cinema: upar-neeche kaali patti (letterbox), neeche wali mein italic text
const BAR_H = 138;

export const CaptionCinema: React.FC<CaptionProps> = ({words, maxWords = 7}) => {
  const {line, fade} = useCaption(words, maxWords);
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: BAR_H, background: '#000'}} />
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: BAR_H,
          background: '#000',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: `0 ${SAFE.x}px`,
        }}
      >
        {line ? (
          <div
            style={{
              fontFamily: FONTS.elegant,
              fontStyle: 'italic',
              fontWeight: 500,
              fontSize: 54,
              textAlign: 'center',
              color: COLORS.white,
              opacity: fade,
            }}
          >
            {line.map((w) => w.text).join(' ')}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// 5. Minimal: chhota, shant text
export const CaptionMinimal: React.FC<CaptionProps> = ({
  words,
  maxWords = 8,
  tone = 'light',
  scrim = 0.35,
}) => {
  const {line, fade} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      <Scrim at="bottom" tone={tone} strength={scrim} />
      {line ? (
        <Wrap bottom={SAFE.y}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 500,
              fontSize: 36,
              letterSpacing: 1.5,
              textAlign: 'center',
              color: pal.primary,
              textShadow: `0 2px 18px ${pal.shadow}`,
              opacity: fade * 0.92,
            }}
          >
            {line.map((w) => w.text).join(' ')}
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// ---------- Previews ----------
const SAMPLE = 'ek rocket utha, aur ek safar shuru ho gaya, jo aaj bhi chal raha hai.';

const timed = (text: string, start = 0.3, per = 0.36): Word[] =>
  text.split(' ').map((w, i) => ({
    text: w,
    start: start + i * per,
    end: start + (i + 1) * per - 0.04,
  }));

const W = timed(SAMPLE);

// Neeche ujla gradient: scrim ka fayda dikhane ke liye
const Backdrop: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill
    style={{background: 'linear-gradient(170deg, #1B2740 0%, #5B7096 60%, #C9D3E3 100%)'}}
  >
    {children}
  </AbsoluteFill>
);

type Demo = {id: string; el: React.ReactElement};

const DEMOS: Demo[] = [
  {id: 'clean', el: <CaptionClean words={W} />},
  {id: 'highlight', el: <CaptionHighlight words={W} />},
  {id: 'bar', el: <CaptionBar words={W} />},
  {id: 'cinema', el: <CaptionCinema words={W} />},
  {id: 'minimal', el: <CaptionMinimal words={W} />},
];

const make =
  (el: React.ReactElement): React.FC =>
  () => <Backdrop>{el}</Backdrop>;

const All: React.FC = () => (
  <Backdrop>
    {DEMOS.map((d, i) => (
      <Sequence key={d.id} from={i * sec(6)} durationInFrames={sec(6)}>
        {d.el}
      </Sequence>
    ))}
  </Backdrop>
);

export const PREVIEWS: PreviewItem[] = [
  {id: 'captions-all', component: All, durationInFrames: sec(6) * DEMOS.length},
  ...DEMOS.map((d) => ({
    id: `caption-${d.id}`,
    component: make(d.el),
    durationInFrames: sec(6),
  })),
];
