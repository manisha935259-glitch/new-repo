import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {FONTS, SAFE, VIDEO, sec} from '../../design/tokens';
import {lerp} from '../../design/anim';
import {TONES} from '../../design/tone';
import type {Tone} from '../../design/tone';
import {CaptionGradient} from '../../design/CaptionGradient';
import type {PreviewItem} from '../../design/types';

// name = naam, key = zaroori shabd, num = number/tareekh
export type Emphasis = 'name' | 'key' | 'num';

// Ek shabd: text + kab shuru + kab khatam (seconds mein). Voice timing se aayega.
export type Word = {text: string; start: number; end: number; emphasis?: Emphasis};

// DESIGN.md Batch 1: max 2 lines, 42 chars per line, max 2 highlight per sentence.
export const CAP_LINE_CHARS = 42;
export const CAP_MAX_ROWS = 2;
export const CAP_MAX_HIGHLIGHTS = 2;

type CaptionProps = {
  words: Word[];
  maxWords?: number;
  tone?: Tone;
  scrim?: number;
  // quiet = screen par koi doosra accent element hai: caption ka accent band
  quiet?: boolean;
};

const clamp01 = (n: number) => Math.max(0, Math.min(1, n));

// ---------- Script markup ----------
// [Naam] = name, *shabd* = key, jisme digit ho wo num (apne aap)
type Parsed = {text: string; emphasis?: Emphasis};

export const parseMarked = (marked: string): Parsed[] => {
  const out: Parsed[] = [];
  const re = /\[([^\]]+)\]|\*([^*]+)\*/g;

  const pushPlain = (s: string) => {
    if (!s) return;
    const attach = out.length > 0 && !/^\s/.test(s);
    s.split(/\s+/)
      .filter(Boolean)
      .forEach((t, i) => {
        if (i === 0 && attach) {
          out[out.length - 1].text += t;
        } else {
          out.push({text: t, emphasis: /\d/.test(t) ? 'num' : undefined});
        }
      });
  };

  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(marked)) !== null) {
    pushPlain(marked.slice(last, m.index));
    const e: Emphasis = m[1] !== undefined ? 'name' : 'key';
    (m[1] ?? m[2])
      .split(/\s+/)
      .filter(Boolean)
      .forEach((t) => out.push({text: t, emphasis: e}));
    last = m.index + m[0].length;
  }
  pushPlain(marked.slice(last));
  return out;
};

const norm = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');

// Voice ke timed words par script ka emphasis lagata hai (text voice wala hi rehta hai)
export const markWords = (words: Word[], marked: string): Word[] => {
  const parsed = parseMarked(marked);
  if (parsed.length === words.length) {
    return words.map((w, i) => ({...w, emphasis: parsed[i].emphasis}));
  }
  let ptr = 0;
  return words.map((w) => {
    const target = norm(w.text);
    for (let k = ptr; k < Math.min(parsed.length, ptr + 4); k++) {
      if (norm(parsed[k].text) === target) {
        ptr = k + 1;
        return {...w, emphasis: parsed[k].emphasis};
      }
    }
    return {...w, emphasis: /\d/.test(w.text) ? ('num' as Emphasis) : undefined};
  });
};

// Emphasis ka look: sab caption styles mein same
const emph = (
  e: Emphasis | undefined,
  pal: (typeof TONES)[Tone],
  quiet: boolean = false,
): React.CSSProperties => {
  if (quiet) {
    if (e === 'name') {
      return {fontFamily: FONTS.title, fontWeight: 400, color: pal.primary, letterSpacing: 1.2};
    }
    if (e === 'key') {
      return {fontWeight: 700, color: pal.primary};
    }
    if (e === 'num') {
      return {fontFamily: FONTS.numbers, fontWeight: 600, color: pal.primary};
    }
    return {};
  }
  if (e === 'name') {
    return {fontFamily: FONTS.title, fontWeight: 400, color: pal.accent, letterSpacing: 1.2};
  }
  if (e === 'key') {
    return {
      fontWeight: 700,
      color: pal.primary,
      background: `linear-gradient(transparent 62%, ${pal.accent}59 62%)`,
    };
  }
  if (e === 'num') {
    return {
      fontFamily: FONTS.numbers,
      fontWeight: 600,
      color: pal.accent,
      fontVariantNumeric: 'tabular-nums',
    };
  }
  return {};
};

const Words: React.FC<{line: Word[]; tone: Tone; quiet?: boolean}> = ({line, tone, quiet}) => {
  const pal = TONES[tone];
  return (
    <>
      {line.map((w, i) => (
        <React.Fragment key={i}>
          <span style={emph(w.emphasis, pal, quiet)}>{w.text}</span>
          {i < line.length - 1 ? ' ' : ''}
        </React.Fragment>
      ))}
    </>
  );
};

// Ek sentence mein max 2 highlight (DESIGN.md): baaki highlight hata do.
export const limitHighlights = (words: Word[], perSentence = CAP_MAX_HIGHLIGHTS): Word[] => {
  const out: Word[] = [];
  let used = 0;
  for (const w of words) {
    const marked = Boolean(w.emphasis);
    const item = marked && used >= perSentence ? {...w, emphasis: undefined} : {...w};
    if (item.emphasis) used += 1;
    out.push(item);
    if (/[.!?]$/.test(w.text)) used = 0;
  }
  return out;
};

// Ek line ki chaudai (words ke beech ek space).
const rowChars = (r: Word[]) => r.reduce((n, w) => n + w.text.length + 1, 0) - 1;

const greedyRows = (line: Word[], maxChars: number): Word[][] => {
  const rows: Word[][] = [];
  let cur: Word[] = [];
  let chars = 0;
  for (const w of line) {
    const add = (cur.length ? 1 : 0) + w.text.length;
    if (cur.length && chars + add > maxChars) {
      rows.push(cur);
      cur = [w];
      chars = w.text.length;
    } else {
      cur.push(w);
      chars += add;
    }
  }
  if (cur.length) rows.push(cur);
  return rows;
};

// Group ko <=42 chars ki rows mein todo. Widow ("par." akela doosri line par) aur
// 3+ rows dono par rows ko barabar baantte hain - shabd kabhi girte nahi.
export const splitRows = (line: Word[], maxChars = CAP_LINE_CHARS): Word[][] => {
  const rows = greedyRows(line, maxChars);
  const two = rows.length === 2;
  const widow = two && rowChars(rows[1]) < 0.4 * (rowChars(rows[0]) + rowChars(rows[1]));
  if (rows.length <= CAP_MAX_ROWS && !widow) return rows;

  let bestCut = 1;
  let bestCost = Infinity;
  for (let cut = 1; cut < line.length; cut++) {
    const a = rowChars(line.slice(0, cut));
    const b = rowChars(line.slice(cut));
    const over = Math.max(0, a - maxChars) + Math.max(0, b - maxChars);
    const cost = over * 1000 + Math.abs(a - b);
    if (cost < bestCost) {
      bestCost = cost;
      bestCut = cut;
    }
  }
  return [line.slice(0, bestCut), line.slice(bestCut)];
};

// Ek caption group (max 2 rows) ko line-by-line render karo.
const Rows: React.FC<{line: Word[]; tone: Tone; quiet?: boolean; style?: React.CSSProperties}> = ({
  line,
  tone,
  quiet,
  style,
}) => {
  const rows = splitRows(line);
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, ...style}}>
      {rows.map((row, i) => (
        <div key={i} style={{textAlign: 'center'}}>
          <Words line={row} tone={tone} quiet={quiet} />
        </div>
      ))}
    </div>
  );
};

// Caption ka group = ek poora vaakya (max 2 rows). Isse "par." jaisa aadha-adhoora
// shabd apni alag line par nahi aata; wrapping Rows/splitRows karta hai.
export const CAP_GROUP_CHARS = 80; // 2 rows x 42 chars (thoda margin)
export const CAP_GROUP_WORDS = 12;

const groupLines = (words: Word[], maxWords: number): Word[][] => {
  const lines: Word[][] = [];
  let cur: Word[] = [];
  let chars = 0;
  const capWords = Math.max(CAP_GROUP_WORDS, maxWords);
  for (const w of words) {
    cur.push(w);
    chars += w.text.length + 1;
    if (/[.!?।]$/.test(w.text) || chars >= CAP_GROUP_CHARS || cur.length >= capWords) {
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
  const lines = React.useMemo(() => groupLines(words, maxWords), [words, maxWords]);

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
  quiet = false,
}) => {
  const {line, fade} = useCaption(words, maxWords);
  const pal = TONES[tone];
  return (
    <AbsoluteFill>
      {line ? <CaptionGradient strength={scrim} /> : null}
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
            {/* quiet: doosra accent element screen par hai, isliye caption ka accent band */}
            {quiet ? null : <div style={{width: 56 * fade, height: 2, background: pal.accent}} />}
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
              <Rows line={line} tone={tone} quiet={quiet} />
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
      {line ? <CaptionGradient strength={scrim} /> : null}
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
                    ...emph(w.emphasis, pal),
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
      {line ? <CaptionGradient strength={scrim} /> : null}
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
              <Words line={line} tone={tone} />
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
            <Words line={line} tone={tone} />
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
      {line ? <CaptionGradient strength={scrim} /> : null}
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
                    ...emph(w.emphasis, pal),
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
const MARKED =
  '[Voyager] ek rocket *utha*, aur 1977 se *safar* shuru ho gaya, jo aaj bhi chal raha hai.';

const timed = (text: string, start = 0.3, per = 0.32): Word[] =>
  text.split(' ').map((w, i) => ({
    text: w,
    start: start + i * per,
    end: start + (i + 1) * per - 0.04,
  }));

// Voice se aaye timed words (sirf saaf text) + script ka markup = emphasis wale words
const CLEAN = parseMarked(MARKED)
  .map((p) => p.text)
  .join(' ');
const W = markWords(timed(CLEAN), MARKED);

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
