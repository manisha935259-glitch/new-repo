import type React from 'react';

// Har preview (style ka demo) ka ek hi format.
export type PreviewItem = {
  id: string;
  component: React.ComponentType<any>;
  durationInFrames: number;
  defaultProps?: Record<string, unknown>;
};
