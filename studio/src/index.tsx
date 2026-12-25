import React from 'react';
import {Composition, Freeze, registerRoot, useCurrentFrame} from 'remotion';
import {Video} from './Video';

const Any = Video as React.FC<any>;
/** Several moments of the video in one picture. Taking a picture costs far more than drawing it, so `render` takes four at a time and cuts them apart.
    Moments may lie between frames; those are mixed into motion blur. It must be as long as the video, because Freeze cannot go past the end of its composition. */
const Sheet: React.FC<any> = ({times, cols, rows, ...p}) => { const f = useCurrentFrame(), n = cols * rows;
  return <div style={{position: 'absolute', width: 1920 * cols, height: 1080 * rows, background: '#000'}}>{times.slice(f * n, f * n + n).map((t: number, i: number) =>
    <div key={i} style={{position: 'absolute', left: 1920 * (i % cols), top: 1080 * Math.floor(i / cols), width: 1920, height: 1080, overflow: 'hidden'}}><Freeze frame={t}><Any {...p} /></Freeze></div>)}</div>; };
const size = {width: 1920, height: 1080, fps: 30, durationInFrames: 300};
registerRoot(() => <>
  <Composition id="Video" component={Any} {...size} defaultProps={{plan: null, probe: false} as any}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.round(props.plan.duration * props.plan.fps), fps: props.plan.fps})} />
  <Composition id="Sheet" component={Sheet} {...size} defaultProps={{plan: null, times: [0], cols: 2, rows: 2} as any}
    calculateMetadata={({props}: any) => ({width: 1920 * props.cols, height: 1080 * props.rows, durationInFrames: Math.max(props.times.length, Math.round(props.plan.duration * props.plan.fps)), fps: props.plan.fps})} />
</>);
