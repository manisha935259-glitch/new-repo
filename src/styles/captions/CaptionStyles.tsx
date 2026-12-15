import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {lerp} from '../../design/anim';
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

const clamp01 = (n: number) => Math.max(0, Math.min(1, n));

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

// Abhi kaun si line, kaun sa shabd bol raha hai, fade kitna.
const useCaption = (words: Word[], maxWords: number) => {
  const frame = useCurrentFrame();
  const t = frame / VIDEO.fps;
  const lines = React.useMemo(() => groupLines(words, maxWords, 34), [words, maxWords]);

  let idx = -1;
  lines.forEach((l, i) => {
    if (t >= l[0].start - 0.05) idx = i;
  });
  const line = idx >= 0 ? lines[idx] : null;
  if (!line || t >= line[line.length - 1].end + 0.25) {
    return {line: null as Word[] | null, t, active: -1, fade: 0, fadeOut: 0};
  }

  const fadeIn = clamp01((t - (line[0].start - 0.05)) / 0.2);
  const fadeOut = clamp01((line[line.length - 1].end + 0.25 - t) / 0.2);
  const fade = Math.min(fadeIn, fadeOut);

  let active = 0;
  line.forEach((w, i) => {
    if (t >= w.start) active = i;
  });
  return {line, t, active, fade, fadeOut};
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

// 1. Clean: halka weight, upar patli accent line, blur-in
export const CaptionClean: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.5,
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
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 18,
              opacity: fade,
            }}
          >
            <div style={{width: 56 * fade, height: 2, background: pal.accent}} />
            <div
              style={{
                fontFamily: FONTS.body,
                fontWeight: 500,
                fontSize: 46,
                letterSpacing: 0.8,
                lineHeight: 1.35,
                textAlign: 'center',
                color: pal.primary,
                textShadow: `0 1px 3px ${pal.shadow}, 0 6px 36px ${pal.shadow}`,
                filter: `blur(${lerp(fade, 6, 0)}px)`,
                transform: `translateY(${lerp(fade, 8, 0)}px)`,
              }}
            >
              {line.map((w) => w.text).join(' ')}
            </div>
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 2. Reveal: shabd ek-ek karke blur se ubharte hain
export const CaptionReveal: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.5,
}) => {
  const {line, t, fadeOut} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      <Scrim at="bottom" tone={tone} strength={scrim} />
      {line ? (
        <Wrap bottom={SAFE.y + 30}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 500,
              fontSize: 50,
              letterSpacing: 0.6,
              lineHeight: 1.35,
              textAlign: 'center',
              color: pal.primary,
              textShadow: `0 1px 3px ${pal.shadow}, 0 6px 36px ${pal.shadow}`,
              opacity: fadeOut,
            }}
          >
            {line.map((w, i) => {
              const p = clamp01((t - w.start + 0.05) / 0.28);
              return (
                <span
                  key={i}
                  style={{
                    display: 'inline-block',
                    marginRight: i < line.length - 1 ? 14 : 0,
                    opacity: p,
                    filter: `blur(${lerp(p, 8, 0)}px)`,
                    transform: `translateY(${lerp(p, 12, 0)}px)`,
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

// 3. Serif: seedha serif font, upar-neeche hairline
export const CaptionSerif: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.5,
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
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 20,
              opacity: fade,
            }}
          >
            <div style={{width: 140 * fade, height: 1, background: pal.line}} />
            <div
              style={{
                fontFamily: FONTS.elegant,
                fontWeight: 500,
                fontSize: 60,
                letterSpacing: 0.6,
                lineHeight: 1.2,
                textAlign: 'center',
                color: pal.primary,
                textShadow: `0 2px 28px ${pal.shadow}`,
                transform: `translateY(${lerp(fade, 8, 0)}px)`,
              }}
            >
              {line.map((w) => w.text).join(' ')}
            </div>
            <div style={{width: 140 * fade, height: 1, background: pal.line}} />
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 4. Glass: chhota frosted pill
export const CaptionGlass: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
}) => {
  const {line, fade} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      {line ? (
        <Wrap bottom={SAFE.y + 24}>
          <div
            style={{
              fontFamily: FONTS.body,
              fontWeight: 500,
              fontSize: 40,
              letterSpacing: 0.6,
              textAlign: 'center',
              whiteSpace: 'nowrap',
              color: pal.primary,
              background: `rgba(${pal.scrim},0.38)`,
              backdropFilter: 'blur(18px) saturate(1.2)',
              padding: '14px 36px',
              borderRadius: 999,
              border: `1px solid ${pal.line}`,
              boxShadow: '0 10px 40px rgba(0,0,0,0.25)',
              opacity: fade,
              transform: `translateY(${lerp(fade, 10, 0)}px) scale(${lerp(fade, 0.97, 1)})`,
            }}
          >
            {line.map((w) => w.text).join(' ')}
          </div>
        </Wrap>
      ) : null}
    </AbsoluteFill>
  );
};

// 5. Focus: bol raha shabd roshan + patli underline, baaki halke
export const CaptionFocus: React.FC<CaptionProps> = ({
  words,
  maxWords = 6,
  tone = 'light',
  scrim = 0.5,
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
              fontWeight: 500,
              fontSize: 50,
              letterSpacing: 0.6,
              lineHeight: 1.4,
              textAlign: 'center',
              color: pal.primary,
              textShadow: `0 1px 3px ${pal.shadow}, 0 6px 36px ${pal.shadow}`,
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
                    display: 'inline-block',
                    marginRight: i < line.length - 1 ? 14 : 0,
                    paddingBottom: 4,
                    borderBottom: `2px solid ${isActive ? pal.accent : 'transparent'}`,
                    opacity: isActive ? 1 : spoken ? 0.75 : 0.35,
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
  {id: 'reveal', el: <CaptionReveal words={W} />},
  {id: 'serif', el: <CaptionSerif words={W} />},
  {id: 'glass', el: <CaptionGlass words={W} />},
  {id: 'focus', el: <CaptionFocus words={W} />},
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
