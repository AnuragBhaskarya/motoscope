import React, {useLayoutEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {custom} from '@video/scenes';
import grain from '../assets/grain.png';
import {PlanContext, useT, type Plan} from './context';
import {Shots} from './Footage';
import {Layer, fadeOut} from './joins';
import {Stage} from './Stage';
import {templates} from './templates';
import {FONTS, inOut, prog, slam} from './theme';

/** Reports every text box, so `studio check` can find small, clipped or colliding text. */
const Probe: React.FC = () => { const f = useCurrentFrame();
  useLayoutEffect(() => { const boxes = [...document.querySelectorAll<HTMLElement>('[data-text],[data-says]')].map((el) => {
      let o = 1, clip = {l: -1e4, t: -1e4, r: 1e4, b: 1e4}; for (let n: HTMLElement | null = el; n; n = n.parentElement) { const st = getComputedStyle(n); o *= Number(st.opacity); if (n !== el && st.overflow === 'hidden' && n.offsetWidth < 1900) { const c = n.getBoundingClientRect(); clip = {l: c.left, t: c.top, r: c.right, b: c.bottom}; } }
      const r = el.getBoundingClientRect(), k = r.height / (el.offsetHeight || 1); return {text: el.dataset.text ?? '', says: el.dataset.says, x: r.left, y: r.top, w: r.width, h: r.height, size: parseFloat(getComputedStyle(el).fontSize) * k, o, hidden: r.right < clip.l + 2 || r.left > clip.r - 2 || r.left < clip.l - r.width * 0.1, off: r.right < 8 || r.left > 1912 || r.bottom < 8 || r.top > 1072}; });
    const bike = [...document.querySelectorAll<HTMLElement>('[data-bike]')].map((el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height * 0.6]; })[0];
    console.log('PROBE' + JSON.stringify({f, boxes, bike})); }, [f]); return null; };

const Inner: React.FC<{plan: Plan; probe?: boolean}> = ({plan, probe}) => {
  const t = useT(), all = {...templates, ...custom};
  const S = plan.scenes, last = S.length - 1;
  // A scene stays underneath while the next one wipes in, so a wipe never shows black.
  const live = S.filter((s, i) => t >= s.show - 0.001 && t < s.end + (S[i + 1]?.join?.type === 'wipe' ? 0.45 : 0) - 0.001);
  const on = (s: any) => s && all[s.template]?.on === 'stage', staged = live.filter(on), next = (s: any) => S[S.indexOf(s) + 1];
  const view = (part: 'Behind' | 'Front') => staged.map((s) => { const T = all[s.template][part]; return T ? <T key={s.id} {...s.props} end={s.end} /> : null; });
  const pull = plan.scenes.filter((s) => s.template === 'Engine').reduce((n, s) => n + prog(t, s.start + 0.15, 0.7) * (1 - prog(t, s.end - 0.4, 0.4, inOut)), 0);
  const lifts = plan.scenes.filter((s) => s.template === 'Parts').flatMap((s) => s.props.parts.map((p: any, i: number) => { const n = s.props.parts[i + 1], stop = Math.min(n?.at ?? s.end, s.end), rise = p.alone ? prog(t, p.at - 0.2, 0.7) : 0, down = 1 - prog(t, stop - 0.5, 0.45, inOut);
      return {part: p.part, k: rise * down, dark: rise * (n?.alone ? 1 - prog(t, n.at - 0.2, 0.7) : n ? 1 - prog(t, n.at - 0.2, 0.75, inOut) : down)}; })).filter((l) => l.k > 0 || l.dark > 0); // it stays dark from one lone part to the next
  const w = plan.scenes.find((s) => s.template === 'Weight'); let drop = 0, shake = 0;
  if (w) { const h = w.props.hitAt; drop = 46 * prog(t, w.start, 0.32, inOut) * (1 - prog(t, h - 0.1, 0.12, (n) => n * n)); const d = t - h; shake = d > 0 && d < 0.6 ? Math.exp(-7 * d) * 16 * Math.sin(70 * d) : 0; }
  return <AbsoluteFill style={{background: '#070708'}}>
    {live.map((s) => { const T = all[s.template]; if (!T && s.template !== 'Footage') throw new Error(`No template "${s.template}"`);
      if (on(s)) { if (s !== staged[0]) return null; const end = staged[staged.length - 1]; // one stage, however many of its scenes are showing
        const prev = S[S.indexOf(s) - 1], n = next(end);
        return <Layer key="stage" start={s.start} end={end.end} join={on(prev) ? undefined : s.join} next={on(n) ? undefined : n?.join}><AbsoluteFill style={{transform: `translateY(${shake}px)`}}><Stage behind={view('Behind')} front={view('Front')} drop={drop} pulled={pull} lifts={lifts} /></AbsoluteFill></Layer>; }
      return <Layer key={s.id} start={s.start} end={s.end} join={s.join} next={next(s)?.join}>{s.template === 'Footage' ? <Shots shots={s.props.shots} first={s.join} /> : <T.Front {...s.props} end={s.end} join={s.join} />}</Layer>; })}
    {plan.scenes.filter((s) => s.props.flash).map((s) => { const p = prog(t, s.start, 0.35, slam); return t >= s.start && p < 1 ? <AbsoluteFill key={s.id} style={{background: '#ffe9cf', opacity: 0.5 * (1 - p)}} /> : null; })}
    <AbsoluteFill style={{backgroundImage: `url(${grain})`, backgroundPosition: `${-((Math.floor(t * 12) * 37) % 512)}px ${-((Math.floor(t * 12) * 53) % 512)}px`, opacity: 0.035}} /><Img src={grain} style={{display: 'none'}} />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 75% 75% at 50% 50%, transparent 60%, rgba(0,0,0,.42))'}} />
    <AbsoluteFill style={{background: '#000', opacity: Math.max(1 - prog(t, 0, 0.45, inOut), fadeOut(t, S[last].end - 0.04))}} />
    {plan.audio ? <Audio src={staticFile(plan.audio)} /> : null}
    {probe ? <Probe /> : null}
  </AbsoluteFill>;
};

export const Video: React.FC<{plan: Plan; probe?: boolean}> = (p) => {
  const [ready, set] = useState(false), [h] = useState(() => delayRender('fonts'));
  useLayoutEffect(() => { Promise.all(FONTS.map((f) => document.fonts.load(f))).then(() => { set(true); requestAnimationFrame(() => continueRender(h)); }); }, [h]);
  return <PlanContext.Provider value={p.plan}>{ready ? <Inner {...p} /> : null}</PlanContext.Provider>;
};
