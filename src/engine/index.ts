import {Engine, ENGINE_FRAMES} from './Engine';
import type {PreviewItem} from '../design/types';

export const PREVIEWS: PreviewItem[] = [
  {id: 'engine', component: Engine, durationInFrames: ENGINE_FRAMES},
];
