import React from 'react';
import {useAnchor, useCam, usePlan, useT} from '../context';
import {Label, Rise, Roll, Small} from '../text';
import {C, F, SMALL, inOut, mix, prog, slam} from '../theme';
import {Bars, Curve, Versus, YearCount} from './data';
import {CountryMap, DotColumns} from './map';
import {Parts, Suspense} from './stage';
import {Balance, BigBehind, Duel, Garage, Launch, Lowest, PhotoDepth, Race, Rings, Split} from './motion';

export type Template = {on: 'stage' | 'footage'; Behind?: React.FC<any>; Front?: React.FC<any>};
const At: React.FC<{x: number; y: number; right?: boolean; children: React.ReactNode}> = ({x, y, right, children}) =>
  <div style={{position: 'absolute', top: y, ...(right ? {right: 1920 - x} : {left: x})}}>{children}</div>;

/** The bike's name stands behind the bike. */
const Reveal: Template = {on: 'stage',
  Behind: ({name, number, kicker, at, nameAt, end: stop, leave = 0}) => { const end = stop - leave; return <>
    <At x={118} y={84}><Small at={at} until={end} size={34} color={C.gold}>{kicker}</Small></At>
    <At x={106} y={146}><div style={{display: 'flex', gap: 60}}><Rise at={nameAt[0]} until={end} size={380} step={0.045}>{name}</Rise><Rise at={nameAt[1]} until={end} size={380} step={0.06} color={C.accent}>{number}</Rise></div></At>
  </>; }};

/** Engine lifts out of the bike. Each spoken figure takes the main place and pushes the last one down. */
const Pistons: React.FC<{x: number; y: number; at: number; until: number}> = ({x, y, at, until}) => {
  const t = useT(), a = prog(t, at, 0.7) * (1 - prog(t, until, 0.3, inOut)), spin = (t - at) * 9;
  const one = (dx: number, ph: number) => { const r = 34, cx = dx, cy = 210, px = cx + r * Math.sin(spin + ph), py = cy - r * Math.cos(spin + ph), top = py - Math.sqrt(104 ** 2 - (px - cx) ** 2);
    return <g key={dx}><path d={`M${cx - 46} 10V150M${cx + 46} 10V150`} stroke={C.gold} strokeWidth={4} opacity={0.55} /><rect x={cx - 41} y={top - 24} width={82} height={46} rx={6} fill={C.text} /><path d={`M${cx - 41} ${top - 12}h82`} stroke="#0008" strokeWidth={4} />
      <line x1={cx} y1={top} x2={px} y2={py} stroke={C.text} strokeWidth={13} strokeLinecap="round" /><circle cx={cx} cy={cy} r={r + 14} fill="none" stroke={C.gold} strokeWidth={4} opacity={0.7} /><circle cx={px} cy={py} r={11} fill={C.accent} /></g>; };
  return <svg width={312} height={324} viewBox="0 0 260 270" style={{position: 'absolute', left: x, top: y, opacity: a, transform: `translateY(${(1 - a) * 40}px)`}}>{one(62, 0)}{one(190, Math.PI * 1.5)}</svg>;
};
const Engine: Template = {on: 'stage',
  Front: ({figures, title, at, end}) => {
    const t = useT(), pt = useAnchor()('engine');
    return <>
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(90deg, transparent 48%, rgba(7,7,8,.88) 66%)', opacity: prog(t, at, 0.5) * (1 - prog(t, end - 0.4, 0.4))}} />
      <svg width={1920} height={1080} style={{position: 'absolute'}}>{(() => { const p = prog(t, at + 0.35, 0.8, inOut) * (1 - prog(t, end - 0.35, 0.3)); const len = 1130 - pt[0] - 250;
        return <path d={`M${pt[0] + 250} ${pt[1] - 120}H1130`} stroke={C.gold} strokeWidth={3} strokeDasharray={`${Math.max(0, len * p)} 4000`} opacity={0.8} />; })()}</svg>
      <At x={1180} y={150}><Label at={at + 0.2} until={end - 0.35} size={54}>{title}</Label></At>
      {figures.map((f: any, i: number) => { if (t < f.at) return null;
        const later = figures.slice(i + 1).reduce((n: number, g: any) => n + prog(t, g.at - 0.12, 0.5, slam), 0);
        const s = mix(1, 0.42, Math.min(1, later)), y = 250 + (later > 0 ? 272 * Math.min(1, later) + 128 * Math.max(0, later - 1) : 0), gone = prog(t, end - 0.35, 0.3, inOut);
        return <div key={i} style={{position: 'absolute', left: 1176, top: y, transformOrigin: '0 0', transform: `scale(${s}) translateX(${gone * 120}px)`, opacity: (1 - gone) * mix(1, 0.75, Math.min(1, later)), display: 'flex', alignItems: 'flex-end', gap: 24}}>
          <Roll at={f.at} value={f.value.value} from={Math.round(f.value.value * 0.6)} dur={0.7} size={290} /><div data-text={f.label} style={{fontFamily: F.head, fontWeight: 800, fontSize: 84, color: C.accent, lineHeight: 1, paddingBottom: 8, opacity: prog(t, f.at + 0.15, 0.3), whiteSpace: 'nowrap'}}>{f.label}</div></div>; })}
      <Pistons x={1560} y={640} at={at + 0.5} until={end - 0.35} />
    </>; }};

/** The turn in the story: room goes cold, words land one by one. */
const HonestPart: Template = {on: 'stage',
  Behind: ({words, at, end}) => <>{words.map((w: any, i: number) => <At key={i} x={112} y={120 + i * 228}><Rise at={w.at} until={end - 0.3} size={264} step={0.02} color={i === words.length - 2 ? C.accent : C.text}>{w.text}</Rise></At>)}</>};

/** A ruler in the bike's own scale: wheelbase gives inches, so the height shown is real. */
const Measure: Template = {on: 'stage',
  Front: ({value, unit, label, at, valueAt, to, end}) => {
    const t = useT(), {rig} = usePlan(), c = useCam(), pt = useAnchor();
    const ppi = (rig.points.front_axle[0] - rig.points.rear_axle[0]) / rig.wheelbase_in * c.z, g = pt('ground')[1], target = pt(to);
    const x = pt('tail')[0] - 95, max = Math.ceil(value.value / 6 + 0.6) * 6, grow = prog(t, at, 0.7), gone = prog(t, end - 0.3, 0.3, inOut);
    const v = value.value * prog(t, valueAt, 0.9), y = g - v * ppi, reach = prog(t, valueAt + 0.75, 0.5, inOut);
    return <div style={{opacity: 1 - gone}}>
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        <rect x={x - 62} y={g - max * ppi * grow} width={62} height={max * ppi * grow} fill={C.text} rx={4} />
        {Array.from({length: max + 1}, (_, i) => i * ppi <= max * ppi * grow - 6 && i > 0 && i < max ? <g key={i}><line x1={x} x2={x - (i % 6 ? 14 : 26)} y1={g - i * ppi} y2={g - i * ppi} stroke="#111" strokeWidth={i % 6 ? 2 : 4} />{i % 12 ? null : <text x={x - 31} y={g - i * ppi - 7} fontFamily={F.head} fontWeight={800} fontSize={30} textAnchor="middle" fill="#111">{i}</text>}</g> : null)}
        <path d={`M${x} ${y}H${mix(x, target[0] + 60 * c.z, reach)}`} stroke={C.accent} strokeWidth={7} />
        <rect x={x - 76} y={y - 15} width={92} height={30} rx={5} fill={C.accent} opacity={prog(t, valueAt - 0.1, 0.2)} />
        {reach > 0.9 ? <circle cx={target[0]} cy={y} r={13 + 26 * prog(t, valueAt + 1.2, 0.8)} fill="none" stroke={C.accent} strokeWidth={5} opacity={1 - prog(t, valueAt + 1.2, 0.8)} /> : null}
      </svg>
      <At x={112} y={150}><Label at={at + 0.1} size={64}>{label}</Label></At>
      <At x={106} y={246}><div style={{display: 'flex', alignItems: 'flex-end', gap: 22}}><Roll at={valueAt} value={value.value} decimals={1} dur={0.9} size={250} /><div data-text={unit} style={{fontFamily: F.head, fontWeight: 800, fontSize: 90, color: C.accent, lineHeight: 1, opacity: prog(t, valueAt, 0.3)}}>{unit}</div></div></At>
    </div>; }};

/** The bike drops onto the floor as its weight lands behind it. */
const Weight: Template = {on: 'stage',
  Behind: ({value, unit, hitAt, end}) => { const t = useT(), p = prog(t, hitAt, 0.28, slam), gone = prog(t, end - 0.3, 0.3, inOut); if (t < hitAt) return null;
    return <div style={{position: 'absolute', left: 0, right: 0, top: 56, display: 'flex', justifyContent: 'center', alignItems: 'flex-end', gap: 36, opacity: p * (1 - gone), transform: `scale(${mix(1.5, 1, p) + 0.012 * (t - hitAt)})`}}>
      <div data-text={String(value.value)} style={{fontFamily: F.head, fontWeight: 900, fontSize: 690, lineHeight: 0.8, color: C.text}}>{value.value}</div><div data-text={unit} style={{fontFamily: F.head, fontWeight: 800, fontSize: 220, lineHeight: 0.9, color: C.accent}}>{unit}</div></div>; },
  Front: ({hitAt, note, noteAt, end}) => { const t = useT(), pt = useAnchor(), p = prog(t, hitAt, 0.9), g = pt('ground');
    return <>{p > 0 && p < 1 ? <svg width={1920} height={1080} style={{position: 'absolute'}}>{Array.from({length: 26}, (_, i) => { const a = (i * 0.618) % 1, s = i % 2 ? 1 : -1; return <circle key={i} cx={g[0] + s * (380 + 520 * a * p + 90 * p)} cy={g[1] - 70 * Math.sin(Math.PI * p) * ((i * 0.37) % 1) - 4} r={3 + 7 * a} fill="#cbbfae" opacity={(1 - p) * 0.55} />; })}</svg> : null}
      <At x={112} y={938}><Label at={noteAt} until={end - 0.3} size={76}>{note}</Label></At></>; }};

/** Price on a swinging tag, then what comes with it. */
const Price: Template = {on: 'stage',
  Front: ({value, label, valueAt, at, extra, extraAt, small, end}) => { const t = useT(), d = prog(t, at, 0.6), s = Math.max(0, t - at), gone = prog(t, end - 0.3, 0.3, inOut);
    const swing = 11 * Math.exp(-1.1 * s) * Math.cos(5.2 * s) + 0.7 * Math.sin(1.7 * s), hit = prog(t, valueAt + 1.1, 0.5);
    return <div style={{opacity: 1 - gone}}><div style={{position: 'absolute', left: 1080, top: mix(-640, -30, d), transformOrigin: '360px 0', transform: `rotate(${swing}deg)`}}>
        <div style={{position: 'absolute', left: 358, top: -200, width: 4, height: 375, background: C.gold}} />
        <svg width={720} height={400} style={{position: 'absolute', left: 0, top: 130}}><path d="M70 4H650L716 70V396H4V70Z" fill="#15120f" stroke={C.gold} strokeWidth={4} /><circle cx={360} cy={46} r={14} fill="#000" stroke={C.gold} strokeWidth={4} /></svg>
        <div style={{position: 'absolute', left: 0, top: 208, width: 720, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 22}}>
          <Small at={at + 0.2} size={32} color={C.gold}>{label}</Small>
          <Roll at={valueAt} value={value.value} prefix="$" comma dur={1.1} size={236} style={{transform: `scale(${1 + 0.05 * Math.sin(Math.PI * hit)})`}} />
        </div></div>
      <At x={1140} y={620}><Label at={extraAt} size={84}>{extra}</Label></At>
      <At x={1166} y={736}><Small at={valueAt + 1.2} size={SMALL}>{small}</Small></At></div>; }};

export const templates: Record<string, Template> = {Reveal, Engine, HonestPart, Measure, Weight, Price, YearCount, Curve, Bars, Versus, CountryMap, DotColumns, BigBehind, Duel, Split, Race, Balance, PhotoDepth, Garage, Rings, Launch, Lowest, Parts, Suspense};
