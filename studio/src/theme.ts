import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/800.css';
import '@fontsource/barlow-condensed/900.css';
import '@fontsource/barlow-condensed/900-italic.css';
import '@fontsource/inter/600.css';
import {Easing, interpolate} from 'remotion';

// LOCKED. Change only with the user's agreement. The version goes into every plan.json.
export const VERSION = '0.1';
export const C = {bg: '#070708', text: '#f4efe6', dim: '#a49c90', accent: '#e0762f', gold: '#d9b77a', cool: '#8fb4c9'};
export const F = {head: '"Barlow Condensed"', small: 'Inter'};
export const SAFE = 80; // no text nearer the frame edge than this
export const SMALL = 28; // smallest text height at 1080p
export const FONTS = ['600', '800', '900', 'italic 900'].map((w) => `${w} 40px "Barlow Condensed"`).concat('600 40px Inter');

export const out = Easing.bezier(0.16, 1, 0.3, 1);
export const inOut = Easing.bezier(0.7, 0, 0.2, 1);
export const slam = Easing.bezier(0.2, 0.9, 0.25, 1);

/** Progress 0-1 of something that begins at `at` seconds and takes `dur` seconds. */
export const prog = (t: number, at: number, dur = 0.5, ease: (n: number) => number = out) =>
  dur <= 0 ? (t >= at ? 1 : 0) : interpolate(t, [at, at + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
export const mix = (a: number, b: number, p: number) => a + (b - a) * p;
