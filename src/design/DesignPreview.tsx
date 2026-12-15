import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {COLORS, FONTS, SAFE} from './tokens';
import {progress} from './anim';

const FONT_ROWS: {label: string; family: string; sample: string; size: number}[] = [
  {label: 'Title', family: FONTS.title, sample: 'Voyager 1', size: 84},
  {label: 'Elegant', family: FONTS.elegant, sample: 'The Pale Blue Dot', size: 64},
  {label: 'Body', family: FONTS.body, sample: 'Launched on 5 September 1977', size: 40},
  {label: 'Numbers', family: FONTS.numbers, sample: '24,500,000,000 km', size: 56},
  {label: 'Mono', family: FONTS.mono, sample: '05 SEP 1977 / 12:56 UTC', size: 36},
  {label: 'Devanagari', family: FONTS.deva, sample: 'ek rocket utha, ek safar shuru hua', size: 40},
];

const SWATCHES = Object.entries(COLORS).filter(([k]) => k !== 'line' && k !== 'shadow');

export const DesignPreview: React.FC = () => {
  const frame = useCurrentFrame();

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse at 30% 20%, ${COLORS.deep}, ${COLORS.space})`,
        padding: `${SAFE.y}px ${SAFE.x}px`,
      }}
    >
      <div
        style={{
          fontFamily: FONTS.mono,
          fontSize: 22,
          letterSpacing: 6,
          color: COLORS.accent,
          marginBottom: 28,
        }}
      >
        DESIGN SYSTEM
      </div>

      {FONT_ROWS.map((row, i) => {
        const p = progress(frame, 0.2 + i * 0.15, 0.6);
        return (
          <div
            key={row.label}
            style={{
              display: 'flex',
              alignItems: 'baseline',
              gap: 32,
              marginBottom: 14,
              opacity: p,
              transform: `translateY(${(1 - p) * 16}px)`,
            }}
          >
            <div
              style={{
                width: 190,
                fontFamily: FONTS.mono,
                fontSize: 20,
                color: COLORS.muted,
              }}
            >
              {row.label}
            </div>
            <div
              style={{
                fontFamily: row.family,
                fontSize: row.size,
                color: COLORS.white,
                lineHeight: 1.1,
              }}
            >
              {row.sample}
            </div>
          </div>
        );
      })}

      <div style={{display: 'flex', gap: 16, marginTop: 'auto'}}>
        {SWATCHES.map(([name, color], i) => {
          const p = progress(frame, 1.2 + i * 0.08, 0.5);
          return (
            <div key={name} style={{opacity: p}}>
              <div
                style={{
                  width: 120,
                  height: 70,
                  background: color,
                  border: `1px solid ${COLORS.line}`,
                  borderRadius: 6,
                }}
              />
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: 16,
                  color: COLORS.soft,
                  marginTop: 8,
                }}
              >
                {name}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
