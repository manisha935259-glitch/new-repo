import React from 'react';
import {Composition} from 'remotion';
import {VIDEO} from './design/tokens';
import {loadAllFonts} from './design/fonts';
import {REGISTRY} from './registry';

loadAllFonts();

export const RemotionRoot: React.FC = () => (
  <>
    {REGISTRY.map((item) => (
      <Composition
        key={item.id}
        id={item.id}
        component={item.component}
        durationInFrames={item.durationInFrames}
        fps={VIDEO.fps}
        width={VIDEO.width}
        height={VIDEO.height}
        defaultProps={item.defaultProps ?? {}}
      />
    ))}
  </>
);
