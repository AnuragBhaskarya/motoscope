import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';
import {usePlan, useT} from './context';
import {Layer, type Join} from './joins';
import {Label, Small} from './text';
import {C, SMALL, inOut, mix, prog} from './theme';

/** `studio.mjs` works out `show` and rebuilds the clip so it starts exactly there. */
export type Shot = {src: string; at: number; until: number; show: number; join?: Join; zoom?: [number, number]; origin?: string; label?: string; labelAt?: number; credit?: string; dark?: number; size?: number};

/** `render` unpacks clips into pictures first (`plan.frames` says where), because opening a video inside the browser is the slowest part of a frame. */
const Clip: React.FC<{shot: Shot; style: React.CSSProperties}> = ({shot: s, style}) => { const {fps} = useVideoConfig(), {frames} = usePlan(), t = useT();
  if (frames) return <Img src={`${frames}/${s.src.split('/').pop()}/${Math.max(0, Math.floor((t - s.show) * fps + 0.01)) + 1}.jpg`} style={style} />;
  return <Sequence from={Math.round(s.show * fps)} layout="none"><OffthreadVideo muted src={staticFile(s.src)} style={style} /></Sequence>; };

/** Real footage or a photo, always moving, with an optional label that sums up the line. */
const View: React.FC<{shot: Shot; carried?: boolean}> = ({shot: s, carried}) => {
  const t = useT();
  const k = (t - s.show) / (s.until - s.show), z = mix(...(s.zoom ?? [1.03, 1.09]), k) * (carried ? 1 + 0.13 * prog(t, s.show, 1.0) : 1), wipe = s.join?.type === 'wipe', e = prog(t, s.at, 0.42, inOut);
  const fill: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};
  const clip = wipe ? `polygon(0 0, ${e * 125}% 0, ${e * 125 - 18}% 100%, 0 100%)` : undefined;
  return <AbsoluteFill>
    <AbsoluteFill style={{clipPath: clip, overflow: 'hidden', background: '#000'}}>
      <AbsoluteFill style={{transform: `scale(${z})`, transformOrigin: s.origin ?? '50% 50%'}}>
        {/\.(jpg|png)$/.test(s.src) ? <Img src={staticFile(s.src)} style={fill} /> :
          <Clip shot={s} style={fill} />}
      </AbsoluteFill>
      <AbsoluteFill style={{background: `rgba(7,7,8,${s.dark ?? 0})`}} />
      <AbsoluteFill style={{background: 'linear-gradient(transparent 58%, rgba(0,0,0,.72))'}} />
    </AbsoluteFill>
    {clip && e < 1 ? <svg width={1920} height={1080} style={{position: 'absolute'}}><path d={`M${19.2 * e * 125} 0L${19.2 * (e * 125 - 18)} 1080`} stroke={C.accent} strokeWidth={14} /></svg> : null}
    {s.label ? <div style={{position: 'absolute', left: 112, bottom: 104}}><Label at={s.labelAt ?? s.at} until={s.until - 0.28} size={s.size ?? 104}>{s.label}</Label></div> : null}
    {s.credit ? <div style={{position: 'absolute', right: 84, bottom: 84}}><Small at={s.at} until={s.until - 0.28} size={SMALL} style={{letterSpacing: '0.02em', opacity: 0.6}}>{s.credit}</Small></div> : null}
  </AbsoluteFill>;
};

/** Shots in order, each joined to the next. */
export const Shots: React.FC<{shots: Shot[]; first?: Join}> = ({shots, first}) => { const t = useT();
  return <>{shots.map((s, i) => t < s.show - 0.001 || t >= s.until - 0.001 ? null :
    <Layer key={i} start={s.at} end={s.until} join={i ? s.join : undefined} next={shots[i + 1]?.join}><View shot={s} carried={(i ? s.join : first)?.type === 'through'} /></Layer>)}</>; };
