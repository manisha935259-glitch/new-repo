import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {COLORS, FONTS, SAFE, VIDEO, sec} from '../design/tokens';
import {Transition} from '../styles/transitions/TransitionStyles';
import {Handheld, Pan, PushIn, Tilt3D} from '../styles/camera/CameraStyles';
import {AmbientLeak, CreditTag, FilmGrain, Grade, Letterbox} from '../styles/look/LookStyles';
import {
  CaptionClean,
  CaptionFocus,
  CaptionGlass,
  CaptionReveal,
  CaptionSerif,
  limitHighlights,
} from '../styles/captions/CaptionStyles';
import {
  BigNumber,
  ChapterCard,
  DateStamp,
  Kicker,
  LeaderLabel,
  LowerThird,
  QuoteText,
  SideCallout,
  StatCompare,
  TimelineTag,
  SourceTag,
  TermCard,
  DateLocation,
} from '../styles/text/TextStyles';
import {ProgressRing, RouteDraw, TimelineBar, VList} from '../styles/sequences/SequenceStyles';
import {SceneLayer} from '../scenes/SceneLayer';
import type {Scene} from '../scenes/types';
import type {Shot, VideoSpec} from './types';

const DEFAULT_T = 0.8;

// DESIGN.md Batch 1: camera 1.08 se zyada nahi, transition 0.5 s, ye types hi allowed.
export const CAM_MAX_SCALE = 0.08;
export const TRANS_SEC = 0.5;
const TRANS_MAX: Record<string, number> = {
  cut: 0,
  dissolve: 0.5,
  dipBlack: 0.5,
  push: 0.5,
  zoomThrough: 0.5,
  softWipe: 0.5,
  // Batch 2 (DESIGN.md §2)
  matchDissolve: 0.8,
  focusPull: 0.6,
  lumaFade: 0.7,
};
const ALLOWED_TRANSITIONS = Object.keys(TRANS_MAX);

// Ye overlays screen par apna accent element laate hain -> caption quiet ho jaata hai
const ACCENT_OVERLAYS = new Set([
  'lowerthird',
  'sidecallout',
  'bignumber',
  'datestamp',
  'chaptercard',
  'quote',
  'leaderlabel',
  'statcompare',
  'timelinetag',
  'kicker',
  'progressring',
  'timelinebar',
  'vlist',
  'route',
  // Batch 2.1: TermCard/DateLocation screen par ho to caption ka accent hatta hai
  // (caption dikhta rehta hai, sirf accent band/highlight nahi).
  'termcard',
  'datelocation',
]);

// ---------- Timeline ----------
type Slot = {shot: Shot; start: number; len: number; tin: number}; // frames

export const layout = (shots: Shot[]) => {
  let cursor = 0;
  const slots: Slot[] = shots.map((shot, i) => {
    const len = sec(shot.dur);
    const t = shot.transition;
    const tin =
      i === 0 || !t || t.type === 'cut' ? 0 : Math.min(sec(t.dur ?? DEFAULT_T), len - 1);
    const start = i === 0 ? 0 : cursor - tin;
    cursor = start + len;
    return {shot, start, len, tin};
  });
  return {slots, total: cursor};
};

export const videoDuration = (spec: VideoSpec) => layout(spec.shots).total;

// ---------- Style maps ----------
type Entry = {c: React.ComponentType<any>; dur: boolean};

// dur = true: overlay ki lambai (t_to - t_from) durSec ban jaati hai
const OVERLAYS: Record<string, Entry> = {
  lowerthird: {c: LowerThird, dur: true},
  sidecallout: {c: SideCallout, dur: true},
  bignumber: {c: BigNumber, dur: true},
  datestamp: {c: DateStamp, dur: true},
  chaptercard: {c: ChapterCard, dur: true},
  quote: {c: QuoteText, dur: true},
  leaderlabel: {c: LeaderLabel, dur: true},
  statcompare: {c: StatCompare, dur: true},
  timelinetag: {c: TimelineTag, dur: true},
  kicker: {c: Kicker, dur: true},
  progressring: {c: ProgressRing, dur: true},
  sourcetag: {c: SourceTag, dur: true},
  termcard: {c: TermCard, dur: true},
  datelocation: {c: DateLocation, dur: true},
  timelinebar: {c: TimelineBar, dur: false},
  vlist: {c: VList, dur: false},
  route: {c: RouteDraw, dur: false},
};

const CAPTIONS = {
  clean: CaptionClean,
  reveal: CaptionReveal,
  serif: CaptionSerif,
  glass: CaptionGlass,
  focus: CaptionFocus,
};

const resolveOverlay = (spec: VideoSpec, type: string): Entry | null => {
  if (type.startsWith('custom:')) {
    const c = spec.custom?.[type.slice(7)];
    return c ? {c, dur: true} : null;
  }
  return OVERLAYS[type] ?? null;
};

// ---------- Validation ----------
export const validateSpec = (spec: VideoSpec): string[] => {
  const errs: string[] = [];
  if (!spec.shots.length) errs.push('shots khali hain');
  const {slots} = layout(spec.shots);
  slots.forEach((s, i) => {
    const next = slots[i + 1];
    if (!s.shot.file) errs.push(`shot ${s.shot.id}: file nahi di`);
    if (s.len <= s.tin + (next?.tin ?? 0)) {
      errs.push(`shot ${s.shot.id}: dur transition ke overlap se chhoti hai`);
    }
  });
  (spec.overlays ?? []).forEach((o, i) => {
    if (o.t_to <= o.t_from) errs.push(`overlay ${i}: t_to, t_from se bada hona chahiye`);
    if (!resolveOverlay(spec, o.type)) errs.push(`overlay ${i}: style "${o.type}" nahi mila`);
    if (o.type === 'bignumber' && !(o.props as {label?: string})?.label) {
      errs.push(`overlay ${i}: bignumber ka label nahi hai`);
    }
  });
  slots.forEach((s, i) => {
    const t = s.shot.transition;
    if (!t) return;
    if (!ALLOWED_TRANSITIONS.includes(t.type)) {
      errs.push(`shot ${s.shot.id}: transition "${t.type}" allowed nahi (DESIGN.md)`);
    }
    const cap = TRANS_MAX[t.type];
    if (cap !== undefined && t.type !== 'cut' && (t.dur ?? cap) > cap + 1e-6) {
      errs.push(`shot ${s.shot.id}: transition ${t.dur}s, max ${cap}s`);
    }
    const m = s.shot.motion;
    if (m && m.type !== 'static' && m.type !== 'handheld' && m.type !== 'tilt3d') {
      if ((m.amount ?? CAM_MAX_SCALE) > CAM_MAX_SCALE + 1e-6) {
        errs.push(`shot ${s.shot.id}: camera ${m.amount}, max ${CAM_MAX_SCALE}`);
      }
    }
  });
  const parts = spec.audio?.voiceParts ?? [];
  parts.forEach((p, i) => {
    if (p.dur <= 0) errs.push(`voice part ${i}: dur 0 hai`);
    const prev = parts[i - 1];
    if (prev && p.at < prev.at + prev.dur - 0.002) {
      errs.push(`voice part ${i}: pichle tukde se takra raha hai`);
    }
  });
  return errs;
};

// ---------- Media ----------
const PAL: [string, string][] = [
  ['#0B1220', '#3F6AA8'],
  ['#2A1B3D', '#D98A5A'],
  ['#0F2A2E', '#4FA39A'],
  ['#2D1F10', '#E8B76A'],
  ['#1A1F3A', '#8E7CC3'],
];

const Placeholder: React.FC<{n: number; label: string}> = ({n, label}) => {
  const [c1, c2] = PAL[Math.abs(n) % PAL.length];
  return (
    <AbsoluteFill style={{background: `linear-gradient(135deg, ${c1} 0%, ${c2} 100%)`}}>
      <AbsoluteFill
        style={{
          opacity: 0.3,
          backgroundImage:
            'repeating-linear-gradient(0deg, rgba(244,246,250,0.2) 0 2px, transparent 2px 120px), repeating-linear-gradient(90deg, rgba(244,246,250,0.2) 0 2px, transparent 2px 120px)',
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
          background: 'radial-gradient(circle at 35% 35%, rgba(255,255,255,0.5), transparent 70%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: SAFE.x,
          top: 140,
          fontFamily: FONTS.mono,
          fontSize: 28,
          letterSpacing: 6,
          color: COLORS.soft,
          textTransform: 'uppercase',
        }}
      >
        placeholder
      </div>
      <div
        style={{
          position: 'absolute',
          left: SAFE.x,
          bottom: 300,
          fontFamily: FONTS.title,
          fontSize: 120,
          color: COLORS.white,
        }}
      >
        {label}
      </div>
    </AbsoluteFill>
  );
};

const cover: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};

const Media: React.FC<{shot: Shot}> = ({shot}) => {
  const f = shot.file;
  // Batch 3: 3D scene (JSON block shot.scene mein hi rehta hai)
  if (f.startsWith('scene:')) {
    return <SceneLayer scene={shot.scene as Scene} dur={shot.dur} />;
  }
  if (f.startsWith('placeholder:')) {
    return <Placeholder n={Number(f.slice(12)) || 0} label={shot.id} />;
  }
  // DESIGM.md Batch 2: caption/card subject ko na dhake — image ka crop upar shift.
  const crop: React.CSSProperties =
    shot.crop === undefined ? {} : {objectPosition: `50% ${Math.round(shot.crop * 100)}%`};
  const style = {...cover, ...crop};
  if (/\.(mp4|mov|webm|m4v)$/i.test(f)) {
    return (
      <OffthreadVideo
        src={staticFile(f)}
        muted
        startFrom={sec(shot.startFrom ?? 0)}
        style={style}
      />
    );
  }
  return <Img src={staticFile(f)} style={style} />;
};

const withMotion = (shot: Shot, node: React.ReactNode): React.ReactNode => {
  const m = shot.motion ?? {type: 'pushin' as const};
  const d = shot.dur;
  switch (m.type) {
    case 'static':
      return node;
    case 'pushin':
      return (
        <PushIn from={1} to={1 + Math.min(m.amount ?? CAM_MAX_SCALE, CAM_MAX_SCALE)} durSec={d} ease={m.ease ?? 'linear'}>
          {node}
        </PushIn>
      );
    case 'pullout':
      return (
        <PushIn from={1 + Math.min(m.amount ?? CAM_MAX_SCALE, CAM_MAX_SCALE)} to={1} durSec={d} ease={m.ease ?? 'linear'}>
          {node}
        </PushIn>
      );
    case 'pan':
      return (
        <Pan dir={m.dir ?? 'left'} zoom={1 + Math.min(m.amount ?? CAM_MAX_SCALE, CAM_MAX_SCALE)} durSec={d} ease={m.ease ?? 'linear'}>
          {node}
        </Pan>
      );
    case 'tilt3d':
      return <Tilt3D durSec={d}>{node}</Tilt3D>;
    case 'handheld':
      return <Handheld amp={m.amount ?? 1}>{node}</Handheld>;
  }
};

// Ek shot: media + camera + (grade) + credit
const ShotView: React.FC<{shot: Shot}> = ({shot}) => {
  const moved = withMotion(shot, <Media shot={shot} />);
  const graded = shot.grade ? <Grade look={shot.grade}>{moved}</Grade> : moved;
  const creditDur = Math.min(3.4, Math.max(1, shot.dur - 1));
  return (
    <AbsoluteFill>
      {graded}
      {shot.credit ? (
        <Sequence from={sec(0.6)} durationInFrames={sec(creditDur)}>
          <CreditTag text={shot.credit} durSec={creditDur} />
        </Sequence>
      ) : null}
    </AbsoluteFill>
  );
};

// Overlap wali jagah: pichla shot (aage badhta hua) aur naya shot, transition se mile
const TransitionWindow: React.FC<{prev: Slot; cur: Slot}> = ({prev, cur}) => {
  const frame = useCurrentFrame();
  const t = cur.shot.transition!;
  return (
    <Transition
      type={t.type}
      dir={t.dir}
      p={Math.min(1, frame / cur.tin)}
      a={
        <Sequence from={-(cur.start - prev.start)}>
          <ShotView shot={prev.shot} />
        </Sequence>
      }
      b={<ShotView shot={cur.shot} />}
    />
  );
};

// Chapter card: solid #05070D parde ke saath, aur us waqt captions band
const CHAPTER_FADE = 0.35;

const SolidBackdrop: React.FC<{fade?: number}> = ({fade = CHAPTER_FADE}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const step = Math.max(1, Math.round(fade * fps));
  const a = Math.max(0, Math.min(1, frame / step, (durationInFrames - 1 - frame) / step));
  return <AbsoluteFill style={{background: COLORS.space, opacity: a}} />;
};

// Captions ek hi component se aate hain, isliye chapter card ke waqt use chhupate hain
const CaptionGate: React.FC<{
  hidden: [number, number][];
  children: React.ReactNode;
}> = ({hidden, children}) => {
  const frame = useCurrentFrame();
  const off = hidden.some(([a, b]) => frame >= a && frame < b);
  return off ? null : <>{children}</>;
};

// Ek screen = ek accent: overlay ka accent chal raha ho to caption quiet
const CaptionLayer: React.FC<{
  Cap: React.ComponentType<any>;
  words: ReturnType<typeof limitHighlights>;
  tone?: never | string;
  scrim?: number;
  maxWords?: number;
  accentWindows: [number, number][];
}> = ({Cap, words, tone, scrim, maxWords, accentWindows}) => {
  const frame = useCurrentFrame();
  const margin = Math.round(0.3 * VIDEO.fps);
  const quiet = accentWindows.some(([a, b]) => frame >= a - margin && frame < b + margin);
  return <Cap words={words} tone={tone} scrim={scrim} maxWords={maxWords} quiet={quiet} />;
};

// ---------- Video ----------
export const VideoComposition: React.FC<{spec: VideoSpec}> = ({spec}) => {
  const errors = validateSpec(spec);
  if (errors.length) throw new Error('Video spec galat hai:\n' + errors.join('\n'));

  const {slots} = layout(spec.shots);
  const look = spec.look ?? {};
  const bar = look.letterbox
    ? Math.max(0, (VIDEO.height - VIDEO.width / look.letterbox) / 2)
    : 0;
  const Cap = spec.captions ? CAPTIONS[spec.captions.style] : null;
  const voice = spec.audio?.voice;
  const parts = spec.audio?.voiceParts ?? [];
  // Batch 3: 3D scene ka accent (ray/marker) chalta ho to caption quiet
  const sceneWindows = slots
    .filter((s) => s.shot.file.startsWith('scene:'))
    .map((s) => [s.start, s.start + s.len] as [number, number]);
  const accentWindows = [
    ...(spec.overlays ?? [])
      .filter((o) => ACCENT_OVERLAYS.has(o.type))
      .map((o) => [sec(o.t_from), sec(o.t_to)] as [number, number]),
    ...sceneWindows,
  ];
  const chapterWindows = (spec.overlays ?? [])
    .filter((o) => o.type === 'chaptercard')
    .map((o) => [sec(o.t_from), sec(o.t_to)] as [number, number]);

  const shots = (
    <AbsoluteFill>
      {slots.map((s, i) => {
        const next = slots[i + 1];
        const soloFrom = s.start + s.tin;
        const soloTo = s.start + s.len - (next ? next.tin : 0);
        return (
          <React.Fragment key={s.shot.id}>
            {soloTo > soloFrom ? (
              <Sequence from={soloFrom} durationInFrames={soloTo - soloFrom}>
                <Sequence from={-s.tin}>
                  <ShotView shot={s.shot} />
                </Sequence>
              </Sequence>
            ) : null}
            {i > 0 && s.tin > 0 ? (
              <Sequence from={s.start} durationInFrames={s.tin}>
                <TransitionWindow prev={slots[i - 1]} cur={s} />
              </Sequence>
            ) : null}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );

  return (
    <AbsoluteFill style={{background: '#000'}}>
      {look.grade ? (
        <Grade look={look.grade} strength={look.strength ?? 1}>
          {shots}
        </Grade>
      ) : (
        shots
      )}
      {look.leak ? <AmbientLeak strength={look.leak} /> : null}
      {look.grain ? <FilmGrain amount={look.grain} /> : null}
      {look.letterbox ? <Letterbox ratio={look.letterbox} /> : null}

      <div style={{position: 'absolute', left: 0, right: 0, top: bar, bottom: bar}}>
        {(spec.overlays ?? []).map((o, i) => {
          const entry = resolveOverlay(spec, o.type);
          if (!entry) return null;
          // Bina label ka big number nahi dikhta
          if (o.type === 'bignumber' && !(o.props as {label?: string})?.label) return null;
          const len = o.t_to - o.t_from;
          const props = entry.dur ? {durSec: len, ...(o.props ?? {})} : (o.props ?? {});
          const C = entry.c;
          return (
            <Sequence key={i} from={sec(o.t_from)} durationInFrames={Math.max(1, sec(len))}>
              {o.type === 'chaptercard' ? <SolidBackdrop /> : null}
              <C {...props} />
            </Sequence>
          );
        })}
        {Cap && spec.captions ? (
          <CaptionGate hidden={chapterWindows}>
            <CaptionLayer
              Cap={Cap}
              words={limitHighlights(spec.captions.words)}
              tone={spec.captions.tone}
              scrim={spec.captions.scrim}
              maxWords={spec.captions.maxWords}
              accentWindows={accentWindows}
            />
          </CaptionGate>
        ) : null}
      </div>

      {voice ? (
        parts.length ? (
          // Chapter card ki chuppi: ek hi file, render ke waqt tukdon mein
          parts.map((part, i) => (
            <Sequence
              key={`voice-${i}`}
              from={sec(part.at)}
              durationInFrames={Math.max(1, sec(part.dur))}
            >
              <Audio src={staticFile(voice)} startFrom={sec(part.start)} endAt={sec(part.start + part.dur)} />
            </Sequence>
          ))
        ) : (
          <Audio src={staticFile(voice)} />
        )
      ) : null}
      {spec.audio?.music ? (
        <Audio src={staticFile(spec.audio.music)} volume={spec.audio.musicVolume ?? 0.2} loop />
      ) : null}
    </AbsoluteFill>
  );
};
