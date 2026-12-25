import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import wall from '../assets/wall.jpg';
import floor from '../assets/floor.jpg';
import {useCam, usePlan, useT, type Scene} from './context';
import {C, inOut, mix, prog} from './theme';

/** Light level of the bike and the room. Scenes give `light` steps; the stage blends between them. */
export type Light = {at: number; bike: number; room: number; rim: number; cool?: number; dur?: number};
const lightAt = (scenes: Scene[], t: number) => {
  const all: Light[] = scenes.flatMap((s) => s.props.light ?? []).sort((a: Light, b: Light) => a.at - b.at);
  let v = {bike: 1, room: 1, rim: 0.4, cool: 0};
  for (const l of all) { const k = prog(t, l.at, l.dur ?? 0.7, inOut); if (k > 0) v = {bike: mix(v.bike, l.bike, k), room: mix(v.room, l.room, k), rim: mix(v.rim, l.rim, k), cool: mix(v.cool, l.cool ?? 0, k)}; }
  return v;
};

/** A part that stands alone: how far it is lifted out of the bike, and how dark the rest is, 0 to 1. */
export type Lift = {part: string; k: number; dark: number};

/** One room and one bike for the whole video. Only the camera, the light and the graphics change. */
export const Stage: React.FC<{behind: React.ReactNode; front: React.ReactNode; drop?: number; pulled?: number; lifts?: Lift[]}> = ({behind, front, drop = 0, pulled = 0, lifts = []}) => {
  const plan = usePlan(), t = useT(), c = useCam(), L = lightAt(plan.scenes, t);
  const {rig} = plan, [w, h] = rig.size, id = rig.id;
  const ground = rig.points.ground[1] * c.z + c.y, depth = 1 + (c.z - 1.15) * 0.35;
  const horizon = ground - 95 * depth, wx = -340 + (c.x - 400) * 0.22;
  const mid = (rig.points.rear_axle[0] + rig.points.front_axle[0]) / 2 * c.z + c.x;
  const sweeps: number[] = plan.scenes.flatMap((s) => s.props.sweep ?? []);
  const box: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: w, height: h, transformOrigin: '0 0', transform: `translate(${c.x}px,${c.y - drop * c.z}px) scale(${c.z})`};
  const full: React.CSSProperties = {position: 'absolute', inset: 0, width: '100%', height: '100%'};
  const e = rig.points.engine, pull = 1 + 0.16 * pulled, lone = Math.min(1, lifts.reduce((n, l) => n + l.dark, 0));
  return <AbsoluteFill style={{background: C.bg, overflow: 'hidden'}}>
    <Img src={wall} style={{position: 'absolute', left: wx, top: horizon - 1300, width: 2600, height: 1300, transformOrigin: '50% 100%', transform: `scale(${depth})`, opacity: L.room}} />
    <div style={{position: 'absolute', left: mid - 1100, top: horizon - 2100, width: 2200, height: 2100, opacity: L.room * 0.9, background: `radial-gradient(ellipse 34% 60% at 50% 45%, rgba(235,238,242,.30), rgba(200,205,215,.10) 55%, transparent 75%)`}} />
    <div style={{position: 'absolute', left: mid - 1000, top: ground - 750, width: 2000, height: 900, opacity: L.room * (1 - L.cool), background: `radial-gradient(ellipse 50% 50% at 50% 55%, rgba(224,118,47,.24), transparent 72%)`}} />
    <div style={{position: 'absolute', left: mid - 1000, top: ground - 750, width: 2000, height: 900, opacity: L.cool * L.room, background: `radial-gradient(ellipse 50% 50% at 50% 55%, rgba(110,160,190,.22), transparent 72%)`}} />
    <AbsoluteFill>{behind}</AbsoluteFill>
    <Img src={floor} style={{position: 'absolute', left: wx, top: horizon, width: 2600, height: 700, transformOrigin: '50% 0', transform: `scale(${depth})`, opacity: 0.35 + 0.65 * L.room}} />
    <div style={{position: 'absolute', left: 0, right: 0, top: horizon - 1, bottom: 0, background: `linear-gradient(rgba(0,0,0,.75), rgba(0,0,0,.25) 9%, rgba(0,0,0,.55) 40%, rgba(0,0,0,.95))`}} />
    <div style={{position: 'absolute', left: mid - 900, top: ground - 130, width: 1800, height: 300, opacity: L.room, background: 'radial-gradient(ellipse 50% 50% at 50% 50%, rgba(240,235,225,.32), transparent 70%)'}} />
    <div style={{...box, transform: `translate(${c.x}px,${ground + (rig.points.ground[1] + drop) * c.z - 4}px) scale(${c.z},${-c.z})`, opacity: 0.16 * L.bike, WebkitMaskImage: 'linear-gradient(transparent 55%, black)'}}><Img src={staticFile(`bikes/${id}/bike.png`)} style={full} /></div>
    <div style={{position: 'absolute', left: rig.points.rear_axle[0] * c.z + c.x - 190 * c.z, top: ground - 17 * c.z, width: (rig.points.front_axle[0] - rig.points.rear_axle[0] + 380) * c.z, height: 34 * c.z, opacity: 0.95 - Math.min(0.6, drop / 60), background: 'radial-gradient(ellipse 50% 50% at 50% 50%, #000 40%, transparent 72%)'}} />
    {lone > 0 ? <AbsoluteFill style={{background: '#050506', opacity: 0.62 * lone}} /> : null}
    <div style={box} data-bike={id}>
      <Img src={staticFile(`bikes/${id}/rim.png`)} style={{position: 'absolute', left: -30, top: -30, width: w + 60, height: h + 60, opacity: L.rim * (1 - 0.5 * lone)}} />
      <Img src={staticFile(`bikes/${id}/bike.png`)} style={{...full, filter: `brightness(${L.bike * (1 - 0.68 * pulled) * (1 - 0.76 * lone)}) saturate(${1 - 0.35 * L.cool})`}} />
      <Img src={staticFile(`bikes/${id}/rim.png`)} style={{position: 'absolute', left: -30, top: -30, width: w + 60, height: h + 60, opacity: L.rim * 0.7 * (1 - pulled) * (1 - lone)}} />
      {sweeps.map((at) => { const p = prog(t, at, 1.0, inOut); return p > 0 && p < 1 ? <div key={at} style={{...full, WebkitMaskImage: `url(${staticFile(`bikes/${id}/bike.png`)})`, WebkitMaskSize: '100% 100%', background: `linear-gradient(105deg, transparent ${p * 150 - 42}%, rgba(255,240,215,.75) ${p * 150 - 25}%, transparent ${p * 150 - 8}%)`}} /> : null; })}
      {pulled > 0 ? <Img src={staticFile(`bikes/${id}/engine.png`)} style={{...full, transformOrigin: `${e[0]}px ${e[1]}px`, transform: `translateY(${-10 * pulled}px) scale(${pull})`, filter: `brightness(${1 + 0.18 * pulled})`}} /> : null}
      {lifts.filter((l) => l.k > 0).map(({part, k}) => { const [x, y] = rig.parts![part]; return <Img key={part} src={staticFile(`bikes/${id}/${part === 'engine' ? 'engine' : `part-${part}`}.png`)} style={{...full, opacity: Math.min(1, k * 5), transformOrigin: `${x}px ${y}px`, transform: `translateY(${-12 * k}px) scale(${1 + 0.14 * k})`, filter: `brightness(${1 + 0.16 * k}) drop-shadow(0 0 ${9 * k}px rgba(255,176,104,${0.4 * k}))`}} />; })}
    </div>
    {Array.from({length: 22}, (_, i) => { const k = (i * 0.618) % 1, m = (i * 0.377) % 1; const x = ((k * 2100 + t * (12 + m * 22) + c.x * 0.4 * (0.5 + m)) % 2100 + 2100) % 2100 - 90, y = (m * 1000 - t * (6 + k * 10) + 2000) % 1000;
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: 3 + m * 3, height: 3 + m * 3, borderRadius: 9, background: C.gold, opacity: (0.12 + 0.3 * k) * L.room}} />; })}
    <AbsoluteFill>{front}</AbsoluteFill>
  </AbsoluteFill>;
};
