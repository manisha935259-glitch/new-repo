import React from 'react';
import {Sequence} from 'remotion';
import * as T from '../styles/text/TextStyles';
import {CreditTag} from '../styles/look/LookStyles';
import {sec} from '../design/tokens';
import {CUSTOM_OVERLAYS} from './custom';
import type {Overlay} from './types';

const MAP: Record<string, React.FC<any>> = {
  lowerthird: T.LowerThird as React.FC<any>,
  sidecallout: T.SideCallout as React.FC<any>,
  bignumber: T.BigNumber as React.FC<any>,
  datestamp: T.DateStamp as React.FC<any>,
  chaptercard: T.ChapterCard as React.FC<any>,
  quote: T.QuoteText as React.FC<any>,
  leaderlabel: T.LeaderLabel as React.FC<any>,
  statcompare: T.StatCompare as React.FC<any>,
  timelinetag: T.TimelineTag as React.FC<any>,
  kicker: T.Kicker as React.FC<any>,
  credit: CreditTag as React.FC<any>,
};

export const Overlays: React.FC<{items: Overlay[]}> = ({items}) => (
  <>
    {items.map((o, i) => {
      const C = CUSTOM_OVERLAYS[o.type] ?? MAP[o.type];
      if (!C) throw new Error(`Unknown overlay type: ${o.type}`);
      const dur = o.t_to - o.t_from;
      return (
        <Sequence key={i} from={sec(o.t_from)} durationInFrames={Math.max(1, sec(dur))}>
          <C text={o.text} side={o.side} tone={o.tone ?? 'light'} scrim={o.scrim ?? true}
            startSec={0} durSec={dur} {...o.props} />
        </Sequence>
      );
    })}
  </>
);
