// Scenes made only for this video. One that works in a second video moves to studio/src/templates.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {useT} from '@studio/context';
import {Shots} from '@studio/Footage';
import {Rise, Roll, Small} from '@studio/text';
import {C, F, SMALL, mix, prog} from '@studio/theme';

/** The answer: what you give up is quiet, what you keep is big. */
const Tally = {on: 'footage', Front: ({shots, losses, keep, keepAt, value, keepText, credit}: any) => {
  const t = useT(), k = prog(t, keepAt - 0.15, 0.6);
  return <AbsoluteFill>
    <Shots shots={shots} />
    <AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(7,7,8,.9), rgba(7,7,8,.62) 42%, transparent 72%)'}} />
    <div style={{position: 'absolute', left: 112, top: mix(330, 170, k), transformOrigin: '0 0', transform: `scale(${mix(1, 0.62, k)})`, opacity: mix(1, 0.72, k)}}>
      {losses.map((l: any, i: number) => <div key={i} style={{position: 'absolute', top: i * 196}}><Rise at={l.at} size={200} step={0.025}>{l.text}</Rise></div>)}</div>
    {t >= keepAt - 0.1 ? <div style={{position: 'absolute', left: 104, top: 490}}><Roll at={keepAt} value={value.value} from={2000} dur={1.0} prefix="$" comma size={360} color={C.text} /></div> : null}
    <div style={{position: 'absolute', left: 112, top: 826}}><Rise at={keepAt + 0.55} size={104} weight={800} color={C.accent} step={0.018}>{keepText}</Rise></div>
    <div style={{position: 'absolute', right: 84, bottom: 50}}><Small at={shots[0].at} size={SMALL} style={{letterSpacing: '0.02em', opacity: 0.75}}>{credit}</Small></div>
  </AbsoluteFill>; }};

export const custom: Record<string, any> = {Tally};
