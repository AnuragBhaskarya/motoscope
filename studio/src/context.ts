import {createContext, useContext} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import type {Join} from './joins';
import {Easing} from 'remotion';
import {mix, prog} from './theme';

const glide = Easing.bezier(0.55, 0, 0.2, 1); // leaves gently, arrives gently

export type XY = [number, number];
/** Put the bike point `focus` at screen position `on`, at `zoom` screen pixels per cutout pixel. */
export type Pose = {at: number; focus: string | XY; zoom: number; on: XY; dur?: number; push?: number};
export type Rig = {id: string; size: XY; wheelbase_in: number; points: Record<string, XY>; parts?: Record<string, [number, number, number, number]>}; // parts: middle x, y, width, height
export type Scene = {id: string; template: string; start: number; end: number; show: number; join?: Join; camera?: Pose[]; props: any; ends?: string};
export type Plan = {fps: number; duration: number; audio?: string; rig: Rig; bikes: Record<string, Rig>; scenes: Scene[]; frames?: string};

export const PlanContext = createContext<Plan>(null as any);
export const usePlan = () => useContext(PlanContext);
/** Seconds since the video began. Every time in a plan is on this clock. */
export const useT = () => useCurrentFrame() / useVideoConfig().fps;

export type Cam = {z: number; x: number; y: number};
export const camera = (plan: Plan, t: number): Cam => {
  const poses = plan.scenes.flatMap((s) => s.camera ?? []).sort((a, b) => a.at - b.at);
  const one = (p: Pose): Cam => {
    const z = p.zoom * (1 + (p.push ?? 0.02) * Math.max(0, t - p.at)); // the camera never fully stops
    const f = typeof p.focus === 'string' ? plan.rig.points[p.focus] : p.focus;
    if (!f) throw new Error(`The rig has no point "${p.focus}"`);
    return {z, x: p.on[0] - f[0] * z, y: p.on[1] - f[1] * z};
  };
  let c = one(poses[0]);
  for (const p of poses.slice(1)) {
    const k = p.dur === 0 ? (t >= p.at ? 1 : 0) : prog(t, p.at, p.dur ?? 1.1, glide);
    if (k > 0) { const n = one(p); c = {z: mix(c.z, n.z, k), x: mix(c.x, n.x, k), y: mix(c.y, n.y, k)}; }
  }
  return c;
};
export const useCam = () => { const plan = usePlan(); return camera(plan, useT()); };
/** Where a rig point is on screen right now. Graphics attach to this, never to fixed positions. */
export const useAnchor = () => { const c = useCam(); const {rig} = usePlan();
  return (p: string | XY): XY => { const q = typeof p === 'string' ? rig.points[p] : p; return [q[0] * c.z + c.x, q[1] * c.z + c.y]; }; };
