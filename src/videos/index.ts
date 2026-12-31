import {VIDEO as hubbleTelescope} from './hubble-telescope';
import type {VideoSpec} from '../engine/types';
import {DEMO} from './demo';
import {VIDEO as designDemo} from './design-demo';
import {VIDEO as V_voyager_test} from './voyager-test';
import {VIDEO as sceneLightpath} from './scene-lightpath';
import {VIDEO as sceneOrbit} from './scene-orbit';

// Naya video: uski spec file banao aur yahan list mein jodo
export const VIDEOS: VideoSpec[] = [hubbleTelescope, DEMO, designDemo,
  V_voyager_test,
  sceneLightpath,
  sceneOrbit,
];
