import React from 'react';
import {AbsoluteFill} from 'remotion';
import {useAnchor, useCam, usePlan, useT} from '../context';
import {Label, Rise, Small} from '../text';
import {C, F, SMALL, inOut, mix, out, prog} from '../theme';
import type {Template} from './index';

/** Core stage scenes. `studio.mjs` works out their camera and light, so a plan only says which part, which word, and when. */
type Part = {part: string; text: string; note?: string; at: number; side?: 'left' | 'right'; alone?: boolean};

/** One part after another: the camera goes there, the rest of the room gets darker, and a line runs from the part to its name.
    A part with `alone` is lifted out of the bike instead, and everything else goes dark. */
export const Parts: Template = {on: 'stage', Front: ({parts, end}: {parts: Part[]; end: number}) => { const t = useT(), pt = useAnchor(), c = useCam(), {rig} = usePlan(), now = parts.reduce((n, p, i) => (t >= p.at - 0.35 ? i : n), 0);
  const a = pt(parts[Math.max(0, now - 1)].part), b = pt(parts[now].part), k = prog(t, parts[now].at - 0.35, 0.75, inOut), x = mix(a[0], b[0], k), y = mix(a[1], b[1], k), on = prog(t, parts[0].at - 0.35, 0.6, inOut) * (1 - prog(t, end - 0.35, 0.35, inOut)), r = 300 * Math.max(0.8, c.z / 1.7), lamp = 1 - mix(parts[Math.max(0, now - 1)].alone ? 1 : 0, parts[now].alone ? 1 : 0, k);
  return <><AbsoluteFill style={{opacity: on * lamp, background: `radial-gradient(circle ${r * 2.6}px at ${x}px ${y}px, transparent 24%, rgba(5,5,6,.62) 52%, rgba(5,5,6,.84))`}} />
    {parts.map((p, i) => { const stop = Math.min(parts[i + 1]?.at ?? end, end) - 0.32; if (t < p.at - 0.05 || t > stop + 0.35) return null;
      const box = p.alone ? rig.parts![p.part] : null, wide = box && box[2] > 450, right = p.side !== 'left' || wide, q = box && !wide ? pt([box[0] + (right ? 0.57 : -0.57) * box[2], box[1] - 0.08 * box[3]]) : pt(p.part), // the line leaves from the edge of a lone part, so it never crosses it
        gone = prog(t, stop, 0.3, inOut), ring = prog(t, p.at - 0.05, 0.5), line = prog(t, p.at + 0.05, 0.4, inOut), tx = wide ? q[0] + 260 : right ? 1180 : 740, ty = wide ? 400 : 430, bend = wide ? q[0] + 130 : right ? Math.max(q[0] + 60, tx - 190) : Math.min(q[0] - 60, tx + 190), L = Math.hypot(bend - q[0], ty - q[1]) + Math.abs(tx - bend), pulse = ((t - p.at) % 1.5) / 1.5;
      return <div key={i} style={{opacity: 1 - gone}}><svg width={1920} height={1080} style={{position: 'absolute'}}>
          {p.alone ? null : <circle cx={q[0]} cy={q[1]} r={mix(150, 30, ring)} fill="none" stroke={C.gold} strokeWidth={5} opacity={ring} />}{t > p.at + 0.5 && !p.alone ? <circle cx={q[0]} cy={q[1]} r={30 + 46 * out(pulse)} fill="none" stroke={C.gold} strokeWidth={3} opacity={0.6 * (1 - pulse)} /> : null}<circle cx={q[0]} cy={q[1]} r={9 * ring} fill={C.accent} />
          <path d={`M${q[0]} ${q[1]}L${bend} ${ty}H${tx}`} fill="none" stroke={C.gold} strokeWidth={4} strokeLinejoin="round" strokeDasharray={`${L * line} 9999`} strokeDashoffset={p.alone ? 0 : -32 * line} /></svg>
        <div style={{position: 'absolute', top: ty - 74, ...(right ? {left: tx + 26} : {right: 1920 - tx + 26})}}><Rise at={p.at + 0.12} size={p.text.length > 12 ? 118 : 158} step={0.018}>{p.text}</Rise>{p.note ? <div style={{marginTop: 14, marginLeft: 6, textAlign: right ? 'left' : 'right'}}><Small at={p.at + 0.4} size={34} color={C.text} style={{letterSpacing: '0.02em', opacity: 0.85}}>{p.note}</Small></div> : null}</div></div>; })}
    {parts.length > 2 ? <div style={{position: 'absolute', left: 0, right: 0, bottom: 62, display: 'flex', justifyContent: 'center', gap: 14, opacity: on}}>{parts.map((p, i) => t < parts[Math.max(0, i)].at - 0.2 ? null : <div key={i} style={{width: mix(0, i === now ? 54 : 16, prog(t, p.at - 0.2, 0.4)), height: 6, borderRadius: 4, background: i === now ? C.accent : C.dim}} />)}</div> : null}</>; }};

/** The bike waits in the dark. Only its outline shows, a light searches over it, the question lands, and the headlight wakes up. It never gives the answer. */
export const Suspense: Template = {on: 'stage',
  Front: ({at, words, size = 250, lampAt, end}: any) => { const t = useT(), pt = useAnchor(), {rig} = usePlan(), c = useCam(), h = pt('headlight'), s = t - lampAt, lamp = s < 0 ? 0 : s < 0.07 ? 0.8 : s < 0.14 ? 0.1 : s < 0.2 ? 0.9 : s < 0.3 ? 0.25 : mix(0.5, 1, prog(t, lampAt + 0.3, 0.5)), flood = prog(t, end - 0.22, 0.22, (n) => n * n * n), x = mix(-500, 2400, prog(t, at + 0.1, Math.max(1.4, end - at - 0.2), (n) => n)), w = rig.size[0] * c.z, gone = prog(t, end - 0.28, 0.26, (n) => n * n);
    return <><AbsoluteFill style={{background: `radial-gradient(ellipse ${w * 0.3}px 900px at ${x}px 620px, transparent, rgba(4,4,5,.55) 75%)`, opacity: prog(t, at, 0.5) * (1 - 0.7 * lamp)}} />
      {lamp > 0 ? <><div style={{position: 'absolute', left: h[0] + 14, top: h[1] - 420, width: 1500, height: 840, opacity: lamp * 0.8, filter: 'blur(16px)'}}><div style={{position: 'absolute', inset: 0, clipPath: 'polygon(0 47%, 100% 4%, 100% 96%, 0 53%)', background: 'linear-gradient(90deg, rgba(255,226,170,.8), rgba(255,206,140,.2) 45%, transparent 90%)'}} /></div>
        <div style={{position: 'absolute', left: h[0] - 420, top: h[1] - 420, width: 860, height: 840, opacity: lamp, background: 'radial-gradient(circle, rgba(255,246,220,1) 0 3%, rgba(255,214,150,.55) 9%, rgba(224,118,47,.18) 26%, transparent 60%)'}} /></> : null}
      <div style={{position: 'absolute', left: 112, top: 96, opacity: 1 - gone, transform: `scale(${1 + 0.014 * Math.max(0, t - words[0].at)})`, transformOrigin: '0 40%'}}>{words.map((w: any, i: number) => <div key={i} style={{height: size * 0.93}}><Rise at={w.at} size={size} step={0.022} color={w.hot ? C.accent : C.text}>{w.text}</Rise></div>)}</div>
      <AbsoluteFill style={{background: '#ffe9cf', opacity: 0.38 * flood * lamp}} /></>; }};
