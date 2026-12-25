import React from 'react';
import {AbsoluteFill} from 'remotion';
import {useT} from './context';
import {inOut, prog} from './theme';

/** How a scene or shot arrives. It starts `dur` seconds early and is fully there on its cue, so nothing waits.
 *  through: the old picture speeds up towards us and the new one carries on the same movement.
 *  pull: the new picture settles back from close up.   fade: soft change.   wipe: a slanted edge crosses, starting on the cue. */
export type Join = {type: 'through' | 'pull' | 'fade' | 'wipe'; dur: number; amount?: number; origin?: string};
const RAMP = 0.55; // seconds the old picture needs to gather speed; it is fastest at the moment of the change, never slowing

export const outgoing = (t: number, end: number, next?: Join) => {
  if (next?.type !== 'through') return {scale: 1, blur: 0};
  const k = Math.max(0, Math.min(1, (t - (end - RAMP)) / RAMP));
  return {scale: 1 + (next.amount ?? 0.9) * k ** 3, blur: 7 * Math.max(0, (k - 0.55) / 0.45) ** 2};
};
export const incoming = (t: number, start: number, join?: Join) => {
  if (!join || join.type === 'wipe') return {opacity: 1, scale: 1, blur: 0};
  const o = prog(t, start - join.dur, join.dur, (n) => n * n * (3 - 2 * n)), s = prog(t, start - join.dur, join.dur + 0.6);
  return {opacity: o, scale: join.type === 'pull' ? 1.22 - 0.22 * s : 1, blur: join.type === 'fade' ? 0 : 7 * (1 - o) ** 2};
};

export const Layer: React.FC<{start: number; end: number; join?: Join; next?: Join; children: React.ReactNode}> = ({start, end, join, next, children}) => {
  const t = useT(), a = incoming(t, start, join), b = outgoing(t, end, next), scale = a.scale * b.scale, blur = Math.max(a.blur, b.blur);
  return <AbsoluteFill style={{opacity: a.opacity, overflow: 'hidden', ...(scale !== 1 ? {transform: `scale(${scale})`, transformOrigin: b.scale !== 1 ? next?.origin ?? '50% 50%' : '50% 50%'} : {}), ...(blur > 0.4 ? {filter: `blur(${blur}px)`} : {})}}>{children}</AbsoluteFill>;
};
export const fadeOut = (t: number, end: number, dur = 0.9) => prog(t, end - dur, dur, inOut);
