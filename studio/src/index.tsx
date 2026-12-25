import React from 'react';
import {Composition, Freeze, registerRoot, useCurrentFrame} from 'remotion';
import {Video} from './Video';

const Any = Video as React.FC<any>;
/** The video at chosen moments between frames. It must be as long as the video, because Freeze cannot go past the end of its composition. `render` mixes these into motion blur for fast frames. */
const Between: React.FC<any> = ({times, ...p}) => <Freeze frame={times[useCurrentFrame()]}><Any {...p} /></Freeze>;
const size = {width: 1920, height: 1080, fps: 30, durationInFrames: 300};
registerRoot(() => <>
  <Composition id="Video" component={Any} {...size} defaultProps={{plan: null, probe: false} as any}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.round(props.plan.duration * props.plan.fps), fps: props.plan.fps})} />
  <Composition id="Between" component={Between} {...size} defaultProps={{plan: null, times: [0]} as any}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.max(props.times.length, Math.round(props.plan.duration * props.plan.fps)), fps: props.plan.fps})} />
</>);
