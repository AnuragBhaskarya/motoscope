// Scenes made only for this video. One that works in a second video moves to studio/src/templates.
import React, {useId} from 'react';
import {AbsoluteFill} from 'remotion';
import {useT} from '@studio/context';
import {Shots} from '@studio/Footage';
import {Rise, Small} from '@studio/text';
import {C, F, SMALL, inOut, mix, prog, slam} from '@studio/theme';

// Chrome stops drawing text taller than about 14,000 px, so the zoom is kept below that.
/** Footage plays inside a year, we fly through the digits into the footage, then the name lands. */
const YearWindow = {on: 'footage', Front: ({year, at, flyAt, shots, name, nameAt, credit}: any) => {
  const mask = useId().replace(/\W/g, ''), t = useT(), fly = prog(t, flyAt, 0.75, (n) => n ** 3), z = 0.94 + 0.06 * prog(t, 0, 1.2) + 0.05 * Math.max(0, t) + 12 * fly, a = prog(t, at, 0.5);
  return <AbsoluteFill style={{background: '#000'}}>
    <Shots shots={shots} />
    {fly < 1 ? <svg width={1920} height={1080} style={{position: 'absolute', opacity: 1 - prog(t, flyAt + 0.6, 0.15)}}>
      <defs><mask id={mask}><rect width={1920} height={1080} fill="#fff" /><g transform={`translate(360 600) scale(${z}) translate(-360 -600)`}><text x={960} y={830} textAnchor="middle" fontFamily={F.head} fontWeight={900} fontSize={840} fill="#000">{year}</text></g></mask></defs>
      <rect width={1920} height={1080} fill={C.bg} mask={`url(#${mask})`} /><rect width={1920} height={1080} fill={C.bg} opacity={1 - a} /></svg> : null}
    {t >= nameAt - 0.15 ? <AbsoluteFill style={{background: `rgba(7,7,8,${0.55 * prog(t, nameAt - 0.15, 0.4, inOut)})`}} /> : null}
    {t >= nameAt - 0.1 ? <div style={{position: 'absolute', left: 0, right: 0, top: 300, display: 'flex', justifyContent: 'center', opacity: prog(t, nameAt - 0.1, 0.2, (n) => n), transform: `scale(${mix(1.16, 1, prog(t, nameAt - 0.1, 0.45)) + 0.02 * Math.max(0, t - nameAt)})`}}>
      <div data-text={name} style={{fontFamily: F.head, fontWeight: 900, fontSize: 590, lineHeight: 0.8, color: C.text}}>{name}</div></div> : null}
    <div style={{position: 'absolute', right: 84, bottom: 84}}><Small at={flyAt + 0.7} size={SMALL} style={{letterSpacing: '0.02em'}}>{credit}</Small></div>
  </AbsoluteFill>; }};

/** Two feelings in type: fast leans and streaks, slow spreads out and breathes. */
const Verdict = {on: 'footage', Front: ({shots, fast, fastAt, slow, slowAt, credit, end}: any) => {
  const t = useT(), f = prog(t, fastAt, 0.3, slam), leave = prog(t, slowAt - 0.55, 0.35, (n) => n * n), s = Math.max(0, t - slowAt);
  return <AbsoluteFill>
    <Shots shots={shots} />
    {t >= fastAt && leave < 1 ? <div style={{position: 'absolute', left: 112, top: 640, transform: `translateX(${mix(-900, 0, f) + 2200 * leave}px)`}}>
      {[3, 2, 1].map((k) => <div key={k} style={{position: 'absolute', left: -k * (30 + 130 * (1 - f) + 260 * leave), top: 0, fontFamily: F.head, fontStyle: 'italic', fontWeight: 900, fontSize: 330, lineHeight: 0.9, whiteSpace: 'nowrap', color: C.accent, opacity: 0.16}}>{fast}</div>)}
      <div data-text={fast} style={{position: 'relative', fontFamily: F.head, fontStyle: 'italic', fontWeight: 900, fontSize: 330, lineHeight: 0.9, whiteSpace: 'nowrap', color: C.text}}>{fast}</div></div> : null}
    <AbsoluteFill style={{background: 'linear-gradient(rgba(7,7,8,.72), transparent 52%)', opacity: prog(t, slowAt - 0.2, 0.7)}} />
    {t >= slowAt ? <div style={{position: 'absolute', left: 0, right: 0, top: 150, transform: `translate(112px, ${-5 * s}px)`}}>
      <Rise at={slowAt} size={225} step={0.07} style={{gap: `${0.01 + 0.06 * prog(t, slowAt, 3.2)}em`}}>{slow}</Rise></div> : null}
    <div style={{position: 'absolute', right: 84, bottom: 84}}><Small at={shots[0].at} size={SMALL} style={{letterSpacing: '0.02em'}}>{credit}</Small></div>
  </AbsoluteFill>; }};

export const custom: Record<string, any> = {YearWindow, Verdict};
