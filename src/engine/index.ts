import React from 'react';
import type {PreviewItem} from '../design/types';
import {VideoComposition, videoDuration} from './Engine';
import type {VideoSpec} from './types';

export type {
  AudioSpec,
  CaptionSpec,
  LookSpec,
  Motion,
  Overlay,
  Shot,
  TransitionSpec,
  VideoSpec,
} from './types';

// Har video registry mein "video-<id>" naam se jud jaata hai
export const toPreviewItems = (videos: VideoSpec[]): PreviewItem[] =>
  videos.map((spec) => ({
    id: `video-${spec.id}`,
    component: (() => React.createElement(VideoComposition, {spec})) as React.FC,
    durationInFrames: videoDuration(spec),
  }));
