import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile} from 'remotion';
import {PushIn, Pan, Handheld} from '../styles/camera/CameraStyles';
import {CUSTOM_MOTIONS} from './custom';
import type {Shot} from './types';

const DEMO: Record<string, string> = {
  'demo:1': 'linear-gradient(135deg,#0B1220,#3F6AA8)',
  'demo:2': 'linear-gradient(135deg,#2A1B3D,#D98A5A)',
  'demo:3': 'linear-gradient(135deg,#06201F,#2F7F75)',
  'demo:4': 'linear-gradient(135deg,#140B0B,#8A4B3A)',
};

const Media: React.FC<{file: string}> = ({file}) => {
  const cover: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};
  if (file.startsWith('demo:')) {
    return (
      <AbsoluteFill style={{background: DEMO[file] ?? DEMO['demo:1']}}>
        <div style={{position: 'absolute', left: 1150, top: 250, width: 440, height: 440,
          borderRadius: 220, background: 'radial-gradient(circle at 35% 35%,#ffffff88,transparent 70%)'}} />
      </AbsoluteFill>
    );
  }
  if (/\.(mp4|webm|mov)$/i.test(file)) {
    return <OffthreadVideo src={staticFile(file)} muted style={cover} />;
  }
  return <Img src={staticFile(file)} style={cover} />;
};

export const ShotView: React.FC<{shot: Shot; sec: number}> = ({shot, sec}) => {
  const media = <Media file={shot.file} />;
  const m = shot.motion ?? {type: 'pushin'};
  const time = {startSec: 0, durSec: sec};
  const amt = m.amount ?? 0.1;
  const Push = PushIn as React.FC<any>;
  const PanCam = Pan as React.FC<any>;
  const Hand = Handheld as React.FC<any>;
  const Custom = CUSTOM_MOTIONS[m.type];

  let body: React.ReactNode = media;
  if (Custom) body = <Custom {...time} {...m}>{media}</Custom>;
  else if (m.type === 'pushin') body = <Push {...time} from={1} to={1 + amt}>{media}</Push>;
  else if (m.type === 'pullout') body = <Push {...time} from={1 + amt} to={1}>{media}</Push>;
  else if (m.type === 'pan') body = <PanCam {...time} dir={m.dir ?? 'left'} zoom={1 + amt}>{media}</PanCam>;
  else if (m.type === 'handheld') body = <Hand {...time}>{media}</Hand>;

  return <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>{body}</AbsoluteFill>;
};
