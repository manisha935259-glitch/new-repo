import type {PreviewItem} from './design/types';
import {DesignPreview} from './design/DesignPreview';
import {PREVIEWS as text} from './styles/text';
import {PREVIEWS as captions} from './styles/captions';
import {PREVIEWS as transitions} from './styles/transitions';
import {PREVIEWS as masks} from './styles/masks';
import {PREVIEWS as slides} from './styles/slides';
import {PREVIEWS as sequences} from './styles/sequences';
import {PREVIEWS as camera} from './styles/camera';
import {PREVIEWS as look} from './styles/look';
import {toPreviewItems} from './engine';
import {VIDEOS} from './videos';

export const REGISTRY: PreviewItem[] = [
  {id: 'design-system', component: DesignPreview, durationInFrames: 150},
  ...text,
  ...captions,
  ...transitions,
  ...masks,
  ...slides,
  ...sequences,
  ...camera,
  ...look,
  ...toPreviewItems(VIDEOS),
];
