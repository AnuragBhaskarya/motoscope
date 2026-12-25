import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, staticFile} from 'remotion';
import {usePlan, useT} from '../context';
import {Label, Rise, Small} from '../text';
import {C, F, SMALL, inOut, mix, prog} from '../theme';
import {Slam} from './motion';
import {smooth} from './data';
import type {Template} from './index';

/** A map made by tools/mapmaker, drawn on a globe, so one picture goes from space down to one country. */
type LL = [number, number];
type MapFile = {center: LL; target: LL[][]; near: LL[][]; world: LL[][]; dots: LL[]; start: LL};
const files: Record<string, MapFile> = {};
const useMap = (src: string) => { const [m, set] = useState<MapFile | undefined>(files[src]), [h] = useState(() => (files[src] ? null : delayRender('map')));
  useEffect(() => { if (!m) fetch(staticFile(src)).then((r) => r.json()).then((j) => { files[src] = j; set(j); }); }, [m, src]);
  useEffect(() => { if (m && h !== null) continueRender(h); }, [m, h]); return m; };

type View = {lon: number; lat: number; R: number; x: number; y: number};
const rad = Math.PI / 180, rnd = (i: number, k: number) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
const project = ([lon, lat]: LL, v: View): [number, number, number] => { const l = (lon - v.lon) * rad, p = lat * rad, q = v.lat * rad, cp = Math.cos(p), sp = Math.sin(p), cl = Math.cos(l);
  return [v.x + v.R * cp * Math.sin(l), v.y - v.R * (Math.cos(q) * sp - Math.sin(q) * cp * cl), Math.sin(q) * sp + Math.cos(q) * cp * cl]; };
/** Where the camera is: the globe turns, then dives to the country when its name is said. */
const viewAt = (t: number, p: any, m: MapFile): View => { const s = prog(t, p.landAt - 0.55, 1.35, inOut), turn = m.center[0] - 118 + (t - p.at) * 26, push = 1 + 0.012 * Math.max(0, t - p.landAt);
  return {lon: mix(turn, m.center[0], s), lat: mix(14, m.center[1], s), R: Math.exp(mix(Math.log(430 * (0.86 + 0.14 * prog(t, p.at, 1.4))), Math.log(1700), s)) * push, x: mix(960, p.x ?? 1290, s), y: mix(690, 552, s)}; };

const Canvas: React.FC<{draw: (g: CanvasRenderingContext2D) => void}> = ({draw}) => { const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => { const g = ref.current!.getContext('2d', {willReadFrequently: true})!; g.clearRect(0, 0, 1920, 1080); draw(g); g.getImageData(0, 0, 1, 1); }); // kept off the graphics card and read back, so a frame is never captured half drawn
  return <canvas ref={ref} width={1920} height={1080} style={{position: 'absolute'}} />; };

const world = (g: CanvasRenderingContext2D, m: MapFile, v: View, hot: number, alpha = 1) => {
  g.save(); g.globalAlpha = alpha; const halo = g.createRadialGradient(v.x, v.y, v.R * 0.96, v.x, v.y, v.R * 1.22); halo.addColorStop(0, 'rgba(224,118,47,.42)'); halo.addColorStop(0.25, 'rgba(224,118,47,.14)'); halo.addColorStop(1, 'rgba(224,118,47,0)');
  g.fillStyle = halo; g.fillRect(0, 0, 1920, 1080); g.beginPath(); g.arc(v.x, v.y, v.R, 0, 7); g.clip();
  const sea = g.createRadialGradient(v.x - v.R * 0.3, v.y - v.R * 0.4, 0, v.x, v.y, v.R); sea.addColorStop(0, '#1a2027'); sea.addColorStop(0.7, '#0d1115'); sea.addColorStop(1, '#07080a'); g.fillStyle = sea; g.fillRect(0, 0, 1920, 1080);
  g.strokeStyle = 'rgba(244,239,230,.055)'; g.lineWidth = 1.5; const path = (pts: LL[]) => { let pen = false; g.beginPath(); for (const p of pts) { const [x, y, z] = project(p, v); if (z > 0) { pen ? g.lineTo(x, y) : g.moveTo(x, y); pen = true; } else pen = false; } g.stroke(); };
  for (let a = -180; a < 180; a += 15) path(Array.from({length: 61}, (_, i) => [a, -90 + i * 3] as LL)); for (let a = -75; a <= 75; a += 15) path(Array.from({length: 121}, (_, i) => [-180 + i * 3, a] as LL));
  const shape = (rs: LL[][], fill: string | CanvasGradient, line: string, w: number) => { g.beginPath(); for (const r of rs) { const q = r.map((p) => project(p, v)); if (!q.some((p) => p[2] > 0)) continue; if (q.every((p) => p[0] < -50 || p[0] > 1970 || p[1] < -50 || p[1] > 1130) && v.R > 900 && r.length < 400 && !q.some((p) => p[0] < 0 && p[1] < 1080)) continue;
      q.forEach(([x, y, z], i) => { if (z < 0) { const d = Math.hypot(x - v.x, y - v.y) || 1; x = v.x + ((x - v.x) / d) * v.R; y = v.y + ((y - v.y) / d) * v.R; } i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.closePath(); } g.fillStyle = fill; g.fill(); g.strokeStyle = line; g.lineWidth = w; g.stroke(); };
  shape(m.world, '#2b2d33', 'rgba(244,239,230,.10)', 1); shape(m.near, '#2b2d33', 'rgba(244,239,230,.16)', 1.5);
  shape(m.target, '#2b2d33', 'rgba(244,239,230,.16)', 1.5); // like every other country until it is named
  if (hot > 0) { g.globalAlpha = alpha * hot; const c = project(m.center, v), f = g.createRadialGradient(c[0], c[1], 40, c[0], c[1], 620); f.addColorStop(0, '#7a3a14'); f.addColorStop(1, '#3a1c0c'); g.shadowColor = 'rgba(224,118,47,.9)'; g.shadowBlur = 46; shape(m.target, f, '#ff9a55', 3.5); g.shadowBlur = 0; }
  g.restore(); };
const dot = (g: CanvasRenderingContext2D, x: number, y: number, r: number, a: number, color: string) => { if (a <= 0.01) return; g.globalAlpha = a; g.fillStyle = color; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
/** Where dot i is while it circles the globe and after it lands. */
const place = (i: number, t: number, p: any, m: MapFile, v: View) => { const n = m.dots.length, k = i / n, j = (i * 389) % n, born = prog(t, p.swarmAt + 0.9 * (j / n), 0.6), la = Math.asin(2 * ((j + 0.5) / n) - 1), lo = j * 2.39996 + (t - p.swarmAt) * (0.75 + 0.5 * rnd(i, 1)), rho = v.R * mix(1.0, 1.13 + 0.34 * rnd(i, 2) ** 2, born);
  const x0 = rho * Math.cos(la) * Math.sin(lo), y0 = rho * Math.sin(la), z = Math.cos(la) * Math.cos(lo), x = v.x + x0 * 0.96 + y0 * 0.22, y = v.y - y0 * 0.96 + x0 * 0.22, back = z < 0 && Math.hypot(x - v.x, y - v.y) < v.R;
  const land = prog(t, p.landAt - 0.1 + 0.6 * k, 0.75, (q) => q * q * (3 - 2 * q)), q = project(m.dots[i], v), lift = Math.sin(Math.PI * land) * (60 + 140 * rnd(i, 3));
  const sx = Math.max(-200, Math.min(2120, x)), sy = Math.max(-200, Math.min(1280, y)); return {x: mix(sx, q[0], land), y: mix(sy, q[1], land) - lift, land, a: mix(born * (back ? 0 : z < 0 ? 0.35 : 0.95), 1, land)}; };

/** Our bike rides on top of the turning world until the camera dives. */
const Rider: React.FC<{v: View; at: number; leave: number}> = ({v, at, leave}) => { const t = useT(), {rig} = usePlan(), z = 0.36, go = prog(t, leave, 0.6, (n) => n * n), a = -0.30 * (1 - prog(t, at, 1.0)) + 0.9 * go, g = rig.points.ground, mid = (rig.points.rear_axle[0] + rig.points.front_axle[0]) / 2, bob = 2.5 * Math.sin(t * 17) * Math.sin(t * 5.3);
  return <div style={{position: 'absolute', left: v.x - mid * z, top: v.y - v.R - g[1] * z + 9, width: rig.size[0] * z, height: rig.size[1] * z, transformOrigin: `${mid * z}px ${g[1] * z + v.R - 9}px`, transform: `rotate(${a}rad) translateY(${bob}px)`, opacity: (1 - go) * prog(t, at, 0.4)}}>
    <Img src={staticFile(`bikes/${rig.id}/rim.png`)} style={{position: 'absolute', left: -30 * z, top: -30 * z, width: (rig.size[0] + 60) * z, height: (rig.size[1] + 60) * z}} /><Img src={staticFile(`bikes/${rig.id}/bike.png`)} style={{position: 'absolute', width: '100%', height: '100%', filter: 'brightness(1.15)'}} /></div>; };

/** Globe -> country. A swarm of dots, each a fixed amount, circles the globe and lands in the country when it is named. */
export const CountryMap: Template = {on: 'footage', Front: (p: any) => { const t = useT(), m = useMap(p.map); if (!m) return null;
  const v = viewAt(t, p, m), hot = prog(t, p.landAt - 0.05, 0.6), s = project(m.start, v), pin = prog(t, p.pinAt, 0.5), move = p.landAt - 0.45;
  return <AbsoluteFill style={{background: C.bg}}><Canvas draw={(g) => { for (let i = 0; i < 90; i++) dot(g, (rnd(i, 5) * 2100 - (t - p.at) * 9 * rnd(i, 6) + 4200) % 2100 - 90, rnd(i, 7) * 1080, 0.8 + 1.4 * rnd(i, 8), 0.35 * (1 - hot), '#f4efe6'); world(g, m, v, hot);
      if (t >= p.landAt) for (const d of [0, 0.35]) { const w = prog(t, p.landAt + 0.15 + d, 1.5, (n) => n); if (w > 0 && w < 1) { g.globalAlpha = 0.5 * (1 - w); g.strokeStyle = '#ffd9b0'; g.lineWidth = 4; g.beginPath(); g.arc(s[0], s[1], 760 * w, 0, 7); g.stroke(); } }
      m.dots.forEach((_, i) => { const d = place(i, t, p, m, v), hit = d.land >= 1 ? 1 - prog(t, p.landAt + 0.65 + 0.6 * (i / m.dots.length), 0.5) : 0; dot(g, d.x, d.y, mix(2.6 + 1.6 * rnd(i, 4), 5, d.land) + 4 * hit, d.a, d.land > 0.5 ? '#ffe3c2' : '#ffb27a'); });
      if (pin > 0) { g.globalAlpha = pin * (1 - prog(t, p.end - 0.36, 0.33, inOut)); g.fillStyle = C.accent; g.strokeStyle = C.text; g.lineWidth = 5; g.beginPath(); g.arc(s[0], s[1], 15 * pin, 0, 7); g.fill(); g.stroke(); g.lineWidth = 3; g.beginPath(); g.moveTo(s[0] + 18, s[1]); g.lineTo(s[0] + 18 + 34 * pin, s[1]); g.stroke(); } g.globalAlpha = 1; }} />
    <AbsoluteFill style={{opacity: 1 - prog(t, p.end - 0.36, 0.33, inOut)}}>
    <AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(7,7,8,.88), rgba(7,7,8,.35) 40%, transparent 56%)', opacity: prog(t, move, 0.8)}} />
    {p.rider && t < p.landAt + 0.3 ? <Rider v={v} at={p.at} leave={move} /> : null}
    {p.who ? <Slam at={p.whoAt} size={130} x={960} y={400} center color={C.gold} to={{at: move, x: 114, y: 176, size: 72}}>{p.who}</Slam> : null}
    <Slam at={p.numberAt} size={270} x={960} y={530} center rock={14} to={{at: move, x: 112, y: 262, size: 150}}>{p.number}</Slam>
    <div style={{position: 'absolute', left: 112, top: 432}}><Rise at={p.landAt} size={230} color={C.accent} step={0.04}>{p.place}</Rise></div>
    <div style={{position: 'absolute', left: 118, top: 668}}><Small at={p.landAt + 0.5} size={34} color={C.text} style={{letterSpacing: '0.02em'}}>{p.what}</Small></div>
    <div style={{position: 'absolute', left: 118, top: 730, display: 'flex', alignItems: 'center', gap: 18, opacity: prog(t, p.landAt + 0.8, 0.4)}}><div style={{width: 13, height: 13, borderRadius: 9, background: '#ffe3c2'}} /><Small at={p.landAt + 0.8} size={SMALL} style={{letterSpacing: '0.02em'}}>{p.unit}</Small></div>
    {pin > 0 ? <div style={{position: 'absolute', left: s[0] + 64, top: s[1] - 40}}><Rise at={p.pinAt + 0.1} size={50} weight={800} step={0.015}>{p.pin}</Rise><Small at={p.pinAt + 0.25} size={SMALL} style={{letterSpacing: '0.02em'}}>{p.pinNote}</Small></div> : null}
    <div style={{position: 'absolute', left: 118, bottom: 56}}><Small at={p.landAt + 0.9} size={SMALL} style={{letterSpacing: '0.02em', opacity: 0.75}}>{p.credit}</Small></div>
    </AbsoluteFill>
  </AbsoluteFill>; }};

/** The dots leave the map and become the graph: one column a year, one dot for the same amount as on the map. Then the bike rides over the top. */
export const DotColumns: Template = {on: 'footage', Front: ({points, title, titleAt, at, firstAt, fillAt, rideAt, per, credit, end}: any) => { const t = useT(), plan = usePlan(), src = plan.scenes.find((s) => s.template === 'CountryMap')!.props, m = useMap(src.map); if (!m) return null;
  const n = points.length, wide = 20, cell = 10.4, gap = 50, W = wide * cell, left = 1800 - n * W - (n - 1) * gap, base = 838, last = n - 1, out = end - 0.35, gone = prog(t, out, 0.35, inOut);
  const cx = (c: number) => left + c * (W + gap) + W / 2, count = (c: number) => Math.round(points[c][1] / per), top = (c: number) => base - (Math.ceil(count(c) / wide)) * cell - 4, slot = (c: number, j: number): LL => [left + c * (W + gap) + ((j % wide) + 0.5) * cell, base - (Math.floor(j / wide) + 0.5) * cell];
  const v = viewAt(t, src, m), away = prog(t, at, 0.75, inOut), start = (c: number) => (c === last ? at : c === 0 ? firstAt : fillAt + 0.16 * (c - 1));
  const rig = plan.rig, z = 0.3, wb = 600 * z, line = smooth(points.map((_: any, c: number) => [cx(c), top(c)] as [number, number])), ride = prog(t, rideAt, 1.55, (q) => q * q * (3 - 2 * q)), tip = mix(cx(0) + 30, cx(last) + 64, ride), Y = (x: number) => (x < cx(0) ? top(0) : x > cx(last) ? top(last) : line(x)); let rear = tip - wb; for (let i = 0; i < 6; i++) rear = tip - Math.sqrt(Math.max(1, wb ** 2 - (Y(tip) - Y(rear)) ** 2));
  const lean = Math.atan2(Y(tip) - Y(rear), tip - rear), on = prog(t, rideAt - 0.35, 0.35), [ra, gr] = [rig.points.rear_axle, rig.points.ground];
  return <AbsoluteFill style={{background: C.bg}}>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 62% 55% at 62% 70%, rgba(224,118,47,.20), transparent)', opacity: away}} />
    <AbsoluteFill style={{opacity: 1 - gone, transform: `scale(${1 + 0.008 * Math.max(0, t - at)})`, transformOrigin: '70% 75%'}}><Canvas draw={(g) => { if (away < 1) world(g, m, {...v, R: v.R * (1 - 0.12 * away)}, 1, 1 - away);
        g.globalAlpha = away * 0.45; g.strokeStyle = C.text; g.lineWidth = 3; g.beginPath(); g.moveTo(left - 40, base + 3); g.lineTo(mix(left - 40, left + n * W + (n - 1) * gap + 40, away), base + 3); g.stroke();
        for (let c = 0; c < n; c++) for (let j = 0, k = count(c); j < k; j++) { const [x, y] = slot(c, j), color = c === last ? '#ff8b3d' : c === 0 ? '#f4efe6' : '#7b7367';
          if (c === last) { const a = m.dots[j] ? place(j, t, src, m, v) : {x, y, a: 0}, q = prog(t, at + 0.55 * (j / k), 0.8, inOut), lift = Math.sin(Math.PI * q) * (90 + 120 * rnd(j, 9)); dot(g, mix(a.x, x, q), mix(a.y, y, q) - lift, mix(5, 4.1, q), 1, q > 0.6 ? color : '#ffe3c2'); }
          else { const q = prog(t, start(c) + 0.5 * (j / k), 0.38, (r) => r * r); if (q > 0) dot(g, x, y - 220 * (1 - q), 4.1, Math.min(1, q * 2), color); } }
        if (on > 0) { g.globalAlpha = 0.9; g.strokeStyle = C.text; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); for (let x = cx(0) - 150; x <= tip; x += 5) x === cx(0) - 150 ? g.moveTo(x, Y(x)) : g.lineTo(x, Y(x)); g.globalAlpha = 0.9 * on; g.stroke(); } g.globalAlpha = 1; }} />
      {on > 0 ? <div style={{position: 'absolute', left: rear - ra[0] * z - 160 * (1 - on), top: Y(rear) - gr[1] * z - 3, width: rig.size[0] * z, height: rig.size[1] * z, transformOrigin: `${ra[0] * z}px ${gr[1] * z}px`, transform: `rotate(${lean}rad)`, opacity: on}}><Img src={staticFile(`bikes/${rig.id}/rim.png`)} style={{position: 'absolute', left: -30 * z, top: -30 * z, width: (rig.size[0] + 60) * z, height: (rig.size[1] + 60) * z}} /><Img src={staticFile(`bikes/${rig.id}/bike.png`)} style={{position: 'absolute', width: '100%', height: '100%', filter: 'brightness(1.15)'}} /></div> : null}
      {points.map(([year, value]: LL, c: number) => { const a = start(c) + (c === last ? 0.75 : 0.35), main = c === 0 || c === last; return t < a ? null : <div key={c} style={{position: 'absolute', left: cx(c) - 200, width: 400, top: base + 22, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4}}>
        <div data-text={String(year)} style={{fontFamily: F.small, fontWeight: 600, fontSize: 30, color: main ? C.text : C.dim, opacity: prog(t, a, 0.4)}}>{year}</div>{main ? <Rise at={a + 0.1} size={76} step={0.02} color={C.text}>{value.toLocaleString('en-US')}</Rise> : null}</div>; })}
    </AbsoluteFill>
    <Slam at={titleAt[0]} until={out} size={130} x={112} y={78}>{title[0]}</Slam><Slam at={titleAt[1]} until={out} size={230} x={108} y={190} color={C.accent}>{title[1]}</Slam>
    <div style={{position: 'absolute', left: 118, bottom: 34}}><Small at={at + 0.9} until={out} size={SMALL} style={{letterSpacing: '0.02em', opacity: 0.75}}>{credit}</Small></div>
  </AbsoluteFill>; }};
