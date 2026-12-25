import React from 'react';
import {AbsoluteFill, Easing, Img, staticFile} from 'remotion';
import {usePlan, useT, type Plan, type Rig} from '../context';
import {Shots, type Shot} from '../Footage';
import {Label, Rise, Roll, Small} from '../text';
import {C, F, SMALL, inOut, mix, prog} from '../theme';
import type {Template} from './index';

const calm = Easing.inOut(Easing.sin); // the gentlest start and stop, for anything people must follow with their eyes

/** Many years pass in a moment. The number counts in place and only a small marker travels, so it is easy to watch. */
export const YearCount: Template = {on: 'footage', Front: ({from, to, at, stopAt}: any) => {
  const t = useT(), p = prog(t, at, stopAt - at, calm), y = mix(from, to, p), L = 420, R = 1500, x = mix(L, R, p), Y = 660, inn = prog(t, at - 0.2, 0.4);
  const tens = Array.from({length: Math.floor(Math.max(from, to) / 10) - Math.ceil(Math.min(from, to) / 10) + 1}, (_, i) => (Math.ceil(Math.min(from, to) / 10) + i) * 10), X = (n: number) => mix(L, R, (n - from) / (to - from));
  return <AbsoluteFill style={{background: C.bg, overflow: 'hidden'}}>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 50% 50% at 50% 48%, rgba(224,118,47,.17), transparent)'}} />
    <div data-text={p >= 1 ? String(to) : undefined} style={{position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', fontFamily: F.head, fontWeight: 900, fontSize: 230, lineHeight: 0.9, color: C.text, fontVariantNumeric: 'tabular-nums', opacity: inn, transform: `scale(${1 + 0.05 * prog(t, stopAt - 0.1, 0.9)})`}}>{Math.round(y)}</div>
    <svg width={1920} height={1080} style={{position: 'absolute', opacity: inn}}>
      <path d={`M${L} ${Y}H${R}`} stroke={C.text} strokeOpacity={0.16} strokeWidth={4} strokeLinecap="round" />
      <path d={`M${L} ${Y}H${x}`} stroke={C.accent} strokeWidth={6} strokeLinecap="round" />
      {tens.map((n) => { const near = Math.max(0, 1 - Math.abs(y - n) / 9), done = to > from ? y >= n : y <= n; return <g key={n}><path d={`M${X(n)} ${Y - 9 - 13 * near}V${Y + 9 + 13 * near}`} stroke={done ? C.accent : C.dim} strokeOpacity={done ? 1 : 0.5} strokeWidth={4} strokeLinecap="round" /></g>; })}
      <circle cx={x} cy={Y} r={30} fill={C.accent} opacity={0.22} /><circle cx={x} cy={Y} r={12} fill={C.text} />
      <text x={L} y={Y + 70} textAnchor="middle" fontFamily={F.small} fontWeight={600} fontSize={SMALL} fill={C.dim}>{from}</text><text x={R} y={Y + 70} textAnchor="middle" fontFamily={F.small} fontWeight={600} fontSize={SMALL} fill={C.dim} opacity={prog(t, stopAt - 0.2, 0.3)}>{to}</text>
    </svg>
  </AbsoluteFill>; }};

// ---------- charts ----------
const QUIET = '#7b7367'; // bars and lines that are only there for comparison
const EDGE = 200, FLOOR = 7; // left edge of every chart; shadow blur of glowing marks
const short = (n: number) => (n >= 1e6 ? `${+(n / 1e6).toFixed(1)}M` : n >= 1e4 ? `${Math.round(n / 1e3)}K` : n.toLocaleString('en-US'));
const nice = (n: number) => { const p = 10 ** Math.floor(Math.log10(n)); return [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((k) => k * p).find((k) => k >= n * 1.02) ?? 10 * p; };

/** Slow footage far behind a chart: dark, soft and a little grey, so it adds life and never competes with the numbers. */
const Backdrop: React.FC<{shots?: Shot[]; at: number}> = ({shots, at}) => { const t = useT();
  return <AbsoluteFill style={{background: C.bg, overflow: 'hidden'}}>
    {shots?.length ? <AbsoluteFill style={{filter: 'blur(6px) saturate(.55)', transform: 'scale(1.05)', opacity: 0.62}}><Shots shots={shots} /></AbsoluteFill> : null}
    <AbsoluteFill style={{background: 'linear-gradient(rgba(7,7,8,.72), rgba(7,7,8,.38) 45%, rgba(7,7,8,.82))'}} />
    <AbsoluteFill style={{background: `radial-gradient(ellipse 60% 55% at ${48 + 4 * Math.sin((t - at) / 5)}% 62%, rgba(224,118,47,.16), transparent)`}} />
  </AbsoluteFill>; };
const Head: React.FC<{title: string; sub?: string; at: number; until: number; width?: number}> = ({title, sub, at, until}) => <>
  <div style={{position: 'absolute', left: EDGE - 38, top: 92}}><Label at={at} until={until} size={72}>{title}</Label></div>
  {sub ? <div style={{position: 'absolute', left: EDGE, top: 184}}><Small at={at + 0.15} until={until} size={SMALL} style={{letterSpacing: '0.04em'}}>{sub}</Small></div> : null}</>;
const Credit: React.FC<{children?: string; at: number; until: number}> = ({children, at, until}) => children ? <div style={{position: 'absolute', right: 84, bottom: 50}}><Small at={at} until={until} size={SMALL} style={{letterSpacing: '0.02em', opacity: 0.75}}>{children}</Small></div> : null;

/** A curve through every real point that never rises or dips further than the data does (monotone cubic). */
export const smooth = (pts: [number, number][]) => { const n = pts.length, h = pts.slice(1).map((p, i) => p[0] - pts[i][0]), d = pts.slice(1).map((p, i) => (p[1] - pts[i][1]) / h[i]);
  const m = pts.map((_, i) => i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : (3 * (h[i - 1] + h[i])) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i]));
  return (x: number) => { if (x <= pts[0][0]) return pts[0][1]; if (x >= pts[n - 1][0]) return pts[n - 1][1]; const i = pts.findIndex((p, k) => k < n - 1 && x < pts[k + 1][0]), s = (x - pts[i][0]) / h[i];
    return pts[i][1] * (1 + 2 * s) * (1 - s) ** 2 + h[i] * m[i] * s * (1 - s) ** 2 + pts[i + 1][1] * s * s * (3 - 2 * s) + h[i] * m[i + 1] * s * s * (s - 1); }; };

/** Change over time. The bike rides the line it draws. Values are printed only at real points. */
export const Curve: Template = {on: 'footage', Front: ({points, title, sub, at, stops, marks = [], drop, shots, credit, end, bike}: any) => {
  const t = useT(), plan = usePlan(), rig = plan.bikes[bike ?? plan.rig.id], out = end - 0.35, gone = prog(t, out, 0.35, inOut);
  const L = EDGE + 60, R = 1700, T = 352, B = 880, x0 = points[0][0], x1 = points[points.length - 1][0], max = nice(Math.max(...points.map((p: any) => p[1])));
  const X = (v: number) => L + ((v - x0) / (x1 - x0)) * (R - L), Y = (v: number) => B - (v / max) * (B - T), f = smooth(points), inv = (px: number) => x0 + ((px - L) / (R - L)) * (x1 - x0), yAt = (px: number) => Y(f(inv(px)));
  const u = stops.reduce((v: number, s: any) => mix(v, s.x, prog(t, s.at - (s.dur ?? 1.6), s.dur ?? 1.6, calm)), inv(L + 600 * 0.3 + 46)), tip = X(u), drawn = mix(L, tip, prog(t, at + 0.2, 0.9)); // the bike is on the line from the start
  const N = Math.max(1, Math.ceil((drawn - L) / 6)), xs: number[] = Array.from({length: N + 1}, (_, i) => L + ((drawn - L) * i) / N), line = xs.map((x, i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${yAt(x).toFixed(1)}`).join('');
  const intro = prog(t, at + 0.1, 0.8), grid = [1, 2, 3].map((k) => (max * k) / 3);
  // Both wheels stand on the line: the front one at its tip, the rear one a wheelbase behind.
  const z = 0.3, wb = 600 * z; let rear = tip - wb; for (let i = 0; i < 6; i++) rear = tip - Math.sqrt(Math.max(1, wb ** 2 - (yAt(tip) - yAt(rear)) ** 2));
  const a = Math.atan2(yAt(tip) - yAt(rear), tip - rear), [ra, gr] = [rig.points.rear_axle, rig.points.ground], push = 1 + 0.012 * Math.max(0, t - at) / 4;
  return <AbsoluteFill><Backdrop shots={shots} at={at} />
    <AbsoluteFill style={{opacity: 1 - gone, transform: `scale(${push})`, transformOrigin: '50% 60%'}}>
      <svg width={1920} height={1080} style={{position: 'absolute', overflow: 'visible'}}>
        <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={C.accent} stopOpacity={0.42} /><stop offset="1" stopColor={C.accent} stopOpacity={0} /></linearGradient>
          <linearGradient id="ink" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#b4571d" /><stop offset="1" stopColor="#ff9147" /></linearGradient></defs>
        {grid.map((g, i) => { const p = prog(t, at + 0.15 + i * 0.1, 0.9); return <g key={g} opacity={p}><path d={`M${L} ${Y(g)}H${mix(L, R + 60, p)}`} stroke={C.text} strokeOpacity={0.13} strokeWidth={2} /><text x={L - 24} y={Y(g) + 10} textAnchor="end" fontFamily={F.small} fontWeight={600} fontSize={SMALL} fill={C.dim}>{short(g)}</text></g>; })}
        <path d={`M${L} ${B}H${mix(L, R + 60, intro)}`} stroke={C.text} strokeOpacity={0.4} strokeWidth={3} />
        {points.map(([v]: any, i: number) => { const on = u >= v - 0.02; return <text key={v} x={X(v)} y={B + 48} textAnchor="middle" fontFamily={F.small} fontWeight={600} fontSize={SMALL} fill={on ? C.text : C.dim} opacity={prog(t, at + 0.3 + i * 0.03, 0.4) * (on ? 1 : 0.6)}>{v}</text>; })}
        {u > x0 ? <><path d={`${line}L${drawn} ${B}L${L} ${B}Z`} fill="url(#fill)" /><path d={line} fill="none" stroke={C.accent} strokeWidth={22} strokeOpacity={0.2} strokeLinecap="round" strokeLinejoin="round" style={{filter: `blur(${FLOOR}px)`}} /><path d={line} fill="none" stroke="url(#ink)" strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" /></> : null}
        {drop ? (() => { const hi = f(drop.from), lo = f(drop.to), p = prog(t, drop.at, 0.7, calm), x = X(drop.to) + 84; return p > 0 ? <g opacity={1 - prog(t, drop.until ?? out, 0.4)}><path d={`M${X(drop.from)} ${Y(hi)}H${mix(X(drop.from), x + 26, p)}`} stroke={C.text} strokeOpacity={0.6} strokeWidth={3} strokeDasharray="4 12" strokeLinecap="round" />
          <path d={`M${x} ${Y(hi)}V${mix(Y(hi), Y(lo) - 6, prog(t, drop.at + 0.35, 0.7, calm))}`} stroke={C.cool} strokeWidth={7} strokeLinecap="round" /><path d={`M${x - 15} ${Y(lo) - 24}L${x} ${Y(lo) - 6}L${x + 15} ${Y(lo) - 24}`} fill="none" stroke={C.cool} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" opacity={prog(t, drop.at + 0.85, 0.25)} /></g> : null; })() : null}
        {marks.map((m: any) => { const p = prog(t, m.at, 0.5), x = X(m.x), y = Y(f(m.x)), far = m.below ? 74 : m.high ?? 212; return p > 0 ? <g key={m.x}><path d={`M${x} ${y}V${mix(y, m.below ? y + far - 18 : y - far + 12, p)}`} stroke={C.text} strokeOpacity={m.align === 'side' ? 0 : 0.45 * (m.until ? 1 - prog(t, m.until, 0.3) : 1)} strokeWidth={3} /><circle cx={x} cy={y} r={34 * p} fill="none" stroke={C.accent} strokeWidth={4} opacity={1 - p} /><circle cx={x} cy={y} r={13 * p} fill={C.text} stroke={C.bg} strokeWidth={5} /></g> : null; })}
      </svg>
      <div style={{position: 'absolute', left: rear - ra[0] * z, top: yAt(rear) - gr[1] * z - 3, width: rig.size[0] * z, height: rig.size[1] * z, transformOrigin: `${ra[0] * z}px ${gr[1] * z}px`, transform: `rotate(${a}rad)`, opacity: prog(t, at + 0.35, 0.6)}}>
        <Img src={staticFile(`bikes/${rig.id}/rim.png`)} style={{position: 'absolute', left: -30 * z, top: -30 * z, width: (rig.size[0] + 60) * z, height: (rig.size[1] + 60) * z, opacity: 0.8}} /><Img src={staticFile(`bikes/${rig.id}/bike.png`)} style={{position: 'absolute', width: '100%', height: '100%', filter: 'brightness(1.12)'}} /></div>
      {drop ? <div style={{position: 'absolute', left: X(drop.to) + 116, top: (Y(f(drop.from)) + Y(f(drop.to))) / 2 - 56, opacity: 1 - prog(t, drop.until ?? out, 0.4)}}><Rise at={drop.at + 0.45} size={120}>{drop.text}</Rise></div> : null}
      {marks.map((m: any) => { const x = X(m.x), y = Y(f(m.x)), v = points.find((q: any) => q[0] === m.x)[1], top = m.below ? y + 70 : y - (m.high ?? 212) - (m.text ? 150 : 108); const side = m.align === 'side';
        return <div key={m.x} style={{position: 'absolute', ...(side ? {right: 1920 - x + 262, top: y - 128} : {top, left: x, transform: 'translateX(-50%)'}), display: 'flex', flexDirection: 'column', alignItems: side ? 'flex-end' : 'center', gap: 8, opacity: m.until ? 1 - prog(t, m.until, 0.3) : 1}}>
          <Rise at={m.at} size={m.big ? 170 : 100} step={0.02}>{v.toLocaleString('en-US')}</Rise>{m.text ? <Small at={m.at + 0.2} size={SMALL} color={C.gold} style={{letterSpacing: '0.04em'}}>{m.text}</Small> : null}</div>; })}
    </AbsoluteFill>
    <Head title={title} sub={sub} at={at} until={out} /><Credit at={at + 0.5} until={out}>{credit}</Credit>
  </AbsoluteFill>; }};

/** One set of bars. It can change to another measure, and each bike keeps its place and colour. Bars always start at zero. */
export const Bars: Template = {on: 'footage', Front: ({rows, sets, gap, at, shots, credit, end}: any) => {
  const t = useT(), out = end - 0.35, L = EDGE, W = 1190, H = 62, y = (i: number) => 356 + i * 220;
  const set = Math.max(0, sets.reduce((k: number, s: any, i: number) => (t >= s.at ? i : k), 0)), max = (s: any) => Math.max(...s.values);
  const share = (i: number) => sets.reduce((v: number, s: any, k: number) => mix(v, s.values[i] / max(s), prog(t, s.show[i], k ? 1.0 : 1.2, k ? calm : undefined)), 0);
  return <AbsoluteFill><Backdrop shots={shots} at={at} />
    <AbsoluteFill style={{opacity: 1 - prog(t, out, 0.35, inOut)}}>
      <svg width={1920} height={1080} style={{position: 'absolute'}}><defs><linearGradient id="hot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#a34c17" /><stop offset="1" stopColor="#ff8b3d" /></linearGradient><linearGradient id="calm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#4d483f" /><stop offset="1" stopColor={QUIET} /></linearGradient></defs>
        <path d={`M${L} ${y(0) - 40}V${mix(y(0) - 40, y(rows.length - 1) + H + 40, prog(t, at + 0.1, 0.8))}`} stroke={C.text} strokeOpacity={0.4} strokeWidth={3} />
        {rows.map((r: any, i: number) => { const w = share(i) * W; return <g key={i}><rect x={L + 2} y={y(i)} width={W * prog(t, at + 0.15 + i * 0.1, 0.9)} height={H} rx={8} fill={C.text} opacity={0.055} />{w > 2 ? <g>{r.main ? <rect x={L} y={y(i)} width={w} height={H} fill={C.accent} opacity={0.4} style={{filter: 'blur(18px)'}} /> : null}
          <path d={`M${L + 2} ${y(i)}H${L + w - 8}Q${L + w} ${y(i)} ${L + w} ${y(i) + 8}V${y(i) + H - 8}Q${L + w} ${y(i) + H} ${L + w - 8} ${y(i) + H}H${L + 2}Z`} fill={r.main ? 'url(#hot)' : 'url(#calm)'} /><path d={`M${L + 6} ${y(i) + 5}H${L + Math.max(8, w - 10)}`} stroke="#fff" strokeOpacity={0.22} strokeWidth={3} strokeLinecap="round" />{sets.map((s: any, k: number) => { const q = prog(t, s.show[i] + 0.7, 0.8, inOut); return q > 0 && q < 1 ? <rect key={k} x={L + (w - 90) * q} y={y(i) + 2} width={90} height={H - 4} fill="#fff" opacity={0.28 * Math.sin(Math.PI * q)} style={{filter: 'blur(14px)'}} /> : null; })}</g> : null}</g>; })}
        {gap ? (() => { const p = prog(t, gap.at, 0.7, calm) * (1 - prog(t, gap.until ?? out, 0.3)), s = sets[gap.set ?? 0], a = L + (s.values[gap.from] / max(s)) * W, b = L + (s.values[gap.to] / max(s)) * W, Yg = y(gap.from) + H + 46; return p > 0 ? <g opacity={Math.min(1, p * 3)}><path d={`M${a} ${y(gap.from) + H + 12}V${Yg + 18}M${b} ${Yg - 18}V${y(gap.to) - 12}`} stroke={C.text} strokeOpacity={0.5} strokeWidth={3} strokeDasharray="3 10" strokeLinecap="round" /><path d={`M${a} ${Yg}H${mix(a, b, p)}`} stroke={C.gold} strokeWidth={6} strokeLinecap="round" /></g> : null; })() : null}
      </svg>
      {gap && t >= gap.at ? <div style={{position: 'absolute', left: L + (sets[gap.set ?? 0].values[gap.to] / max(sets[gap.set ?? 0])) * W + 30, top: y(gap.from) + H + 12, opacity: 1 - prog(t, gap.until ?? out, 0.3)}}><Rise at={gap.at + 0.3} size={80} weight={800} color={C.gold}>{gap.text}</Rise></div> : null}
      {rows.map((r: any, i: number) => { const w = share(i) * W;
        return <React.Fragment key={i}>
          <div style={{position: 'absolute', left: L + 4, top: y(i) - 66, display: 'flex', alignItems: 'baseline', gap: 20}}><Rise at={at + 0.2 + i * 0.12} size={56} weight={800} step={0.012}>{r.name}</Rise><Small at={at + 0.45 + i * 0.12} size={SMALL} style={{letterSpacing: '0.02em'}}>{r.note ?? ''}</Small></div>
          {sets.map((s: any, k: number) => { const until = sets[k + 1]?.show[i]; if (t < s.show[i] || (until && t > until + 0.2)) return null;
            return <div key={k} style={{position: 'absolute', left: L + w + 26, top: y(i) + H / 2 - 51, display: 'flex', alignItems: 'flex-end', gap: 14, opacity: until ? 1 - prog(t, until, 0.18) : 1}}>
              <Roll at={s.show[i] + (k ? 0.15 : 0)} value={s.values[i]} from={Math.round(s.values[i] * 0.55)} dur={1.1} prefix={s.prefix ?? ''} comma={s.values[i] >= 1000} decimals={Number.isInteger(s.values[i]) ? 0 : 1} size={118} color={r.main ? C.text : '#cfc7ba'} />{s.unit ? <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 44, lineHeight: 1.05, color: C.dim, opacity: prog(t, s.show[i] + 0.3, 0.3)}}>{s.unit}</div> : null}</div>; })}
        </React.Fragment>; })}
    </AbsoluteFill>
    {sets.map((s: any, k: number) => t >= s.at && (!sets[k + 1] || t < sets[k + 1].at + 0.3) ? <Head key={k} title={s.title} sub={s.sub} at={s.at + (k ? 0.15 : 0)} until={sets[k + 1] ? sets[k + 1].at - 0.15 : out} /> : null)}
    <Credit at={at + 0.5} until={out}>{credit}</Credit>
  </AbsoluteFill>; }};

/** Two bikes at true scale on a balance. It tips by weight; the heavier side goes down. */
export const Versus: Template = {on: 'footage', Front: ({bikes, names, values, unit, title, sub, at, valueAt, gap, shots, credit, end}: any) => {
  const t = useT(), plan = usePlan(), out = end - 0.35, z0 = 0.86, mid = 960, base = 838, half = 468;
  const s = Math.max(0, t - valueAt[1] - 0.15), want = Math.sign(values[0] - values[1]) * 30, settle = s > 0 ? want * (1 - Math.exp(-3.1 * s) * Math.cos(5.4 * s)) : 0, first = rig0(plan, bikes[0]);
  const ppi = (600 / first.wheelbase_in) * z0, inn = prog(t, at + 0.1, 0.9);
  return <AbsoluteFill><Backdrop shots={shots} at={at} />
    <AbsoluteFill style={{opacity: 1 - prog(t, out, 0.35, inOut)}}>
      <svg width={1920} height={1080} style={{position: 'absolute', opacity: inn}}>
        {[-1, 1].map((k) => { const y = base + (k < 0 ? settle : -settle); return <g key={k}><ellipse cx={mid + k * half} cy={y + 12} rx={430} ry={26} fill="#000" opacity={0.65} /><path d={`M${mid + k * half - 420} ${y + 4}H${mid + k * half + 420}`} stroke={C.gold} strokeWidth={5} strokeLinecap="round" /><path d={`M${mid + k * half} ${y + 6}V${y + 92}`} stroke={C.gold} strokeOpacity={0.7} strokeWidth={5} /></g>; })}
        <path d={`M${mid - half} ${base + 92 + settle}L${mid + half} ${base + 92 - settle}`} stroke={C.gold} strokeWidth={9} strokeLinecap="round" /><path d={`M${mid} ${base + 96}L${mid - 40} ${base + 164}H${mid + 40}Z`} fill={C.accent} /><circle cx={mid} cy={base + 92} r={13} fill={C.text} />
      </svg>
      {bikes.map((id: string, i: number) => { const rig = rig0(plan, id), z = ppi / (600 / rig.wheelbase_in), k = i ? 1 : -1, cx = (rig.points.rear_axle[0] + rig.points.front_axle[0]) / 2, y = base + (i ? -settle : settle), p = prog(t, at + 0.1 + i * 0.15, 1.0);
        return <div key={id} style={{position: 'absolute', left: mid + k * half - cx * z + k * 220 * (1 - p), top: y - rig.points.ground[1] * z + 3, width: rig.size[0] * z, height: rig.size[1] * z, opacity: Math.min(1, p * 1.6)}}>
          <Img src={staticFile(`bikes/${id}/rim.png`)} style={{position: 'absolute', left: -30 * z, top: -30 * z, width: (rig.size[0] + 60) * z, height: (rig.size[1] + 60) * z, opacity: 0.55}} /><Img src={staticFile(`bikes/${id}/bike.png`)} style={{position: 'absolute', width: '100%', height: '100%'}} /></div>; })}
      {bikes.map((id: string, i: number) => <div key={id} style={{position: 'absolute', left: EDGE, width: 760, top: 262, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 6, ...(i ? {left: mid + 150} : {})}}>
        <Small at={at + 0.4 + i * 0.12} size={32} color={i ? C.dim : C.gold} style={{letterSpacing: '0.06em'}}>{names[i]}</Small>
        <div style={{display: 'flex', alignItems: 'flex-end', gap: 14}}><Roll at={valueAt[i]} value={values[i]} from={Math.round(values[i] * 0.6)} dur={1.0} size={150} />{t >= valueAt[i] ? <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 56, lineHeight: 1.1, color: C.accent, opacity: prog(t, valueAt[i] + 0.2, 0.3)}}>{unit}</div> : null}</div></div>)}
      {gap && t >= gap.at ? <div style={{position: 'absolute', left: EDGE + 330, top: 330}}><Label at={gap.at} size={84} color={C.gold}>{gap.text}</Label></div> : null}
    </AbsoluteFill>
    <Head title={title} sub={sub} at={at} until={out} /><Credit at={at + 0.5} until={out}>{credit}</Credit>
  </AbsoluteFill>; }};
const rig0 = (plan: Plan, id: string): Rig => { const r = plan.bikes[id]; if (!r) throw new Error(`The plan has no bike "${id}". Add it to "bikes".`); return r; };
