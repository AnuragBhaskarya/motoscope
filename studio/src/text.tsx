import React from 'react';
import {useT} from './context';
import {C, F, inOut, prog, slam} from './theme';

type P = {children: string | number; at: number; until?: number; size: number; color?: string; weight?: number; style?: React.CSSProperties; name?: string};

/** Big type. Letters rise from behind a hidden line, one after another. */
export const Rise: React.FC<P & {step?: number; outline?: boolean}> = ({children, at, until, size, color = C.text, weight = 900, step = 0.03, outline, style, name}) => {
  const t = useT(); const s = String(children);
  if (t < at || (until !== undefined && t > until + 0.4)) return null;
  const gone = until === undefined ? 0 : prog(t, until, 0.35, inOut);
  return <div data-text={name ?? s} style={{fontFamily: F.head, fontWeight: weight, fontSize: size, lineHeight: 0.86, color, whiteSpace: 'pre', display: 'flex', width: 'max-content', overflow: 'hidden', padding: '0.05em 0.03em', opacity: 1 - gone, ...style}}>
    {[...s].map((ch, i) => { const p = prog(t, at + i * step, 0.5, slam);
      return <span key={i} style={{display: 'inline-block', transform: `translateY(${(1 - p) * 105 - gone * 60}%)`, ...(outline ? {color: 'transparent', WebkitTextStroke: `${Math.max(3, size / 90)}px ${color}`} : {})}}>{ch}</span>; })}
  </div>;
};

/** A 2-5 word label: gold bar grows, then the words wipe in. */
export const Label: React.FC<P & {align?: 'left' | 'right'}> = ({children, at, until, size, color = C.text, weight = 800, align = 'left', style, name}) => {
  const t = useT(); if (t < at || (until !== undefined && t > until + 0.3)) return null;
  const a = prog(t, at, 0.3), b = prog(t, at + 0.08, 0.45), gone = until === undefined ? 0 : prog(t, until, 0.25, inOut);
  return <div style={{display: 'flex', flexDirection: align === 'right' ? 'row-reverse' : 'row', alignItems: 'center', gap: size * 0.32, opacity: 1 - gone, ...style}}>
    <div style={{width: 6, height: size * 1.05, background: C.accent, transform: `scaleY(${a})`, flexShrink: 0}} />
    <div style={{overflow: 'hidden'}}><div data-text={name ?? String(children)} style={{fontFamily: F.head, fontWeight: weight, fontSize: size, lineHeight: 1.05, color, whiteSpace: 'nowrap', letterSpacing: '0.01em', transform: `translateX(${(1 - b) * (align === 'right' ? 102 : -102)}%)`}}>{children}</div></div>
  </div>;
};

export const Small: React.FC<P> = ({children, at, until, size, color = C.dim, style, name}) => {
  const t = useT(); if (t < at || (until !== undefined && t > until + 0.3)) return null;
  const a = prog(t, at, 0.5), gone = until === undefined ? 0 : prog(t, until, 0.25, inOut);
  return <div data-text={name ?? String(children)} style={{fontFamily: F.small, fontWeight: 600, fontSize: size, lineHeight: 1.2, color, letterSpacing: `${0.3 - 0.2 * a}em`, whiteSpace: 'nowrap', opacity: a * (1 - gone), ...style}}>{children}</div>;
};

/** Digits roll like an odometer and stop on the true value. They never pass it. */
export const Roll: React.FC<{value: number; from?: number; at: number; dur?: number; size: number; prefix?: string; decimals?: number; comma?: boolean; color?: string; style?: React.CSSProperties; name?: string}> =
({value, from = 0, at, dur = 1.1, size, prefix = '', decimals = 0, comma, color = C.text, style, name}) => {
  const t = useT(); if (t < at) return null;
  const k = 10 ** decimals, end = Math.round(value * k), now = (from * k + (end - from * k) * prog(t, at, dur));
  const len = String(end).length; const cells: React.ReactNode[] = [];
  for (let i = 0; i < len; i++) {
    const place = 10 ** (len - 1 - i), rest = (now + 1e-6) % place;
    const turn = Math.max(0, rest - (place - 1)); // a digit turns only during the last step before a carry, so it always lands exactly
    const d = (Math.floor((now + 1e-6) / place) % 10) + turn;
    cells.push(<span key={i} style={{display: 'inline-block', height: '0.86em', overflow: 'hidden', width: '0.475em'}}>
      <span style={{display: 'block', transform: `translateY(${-d * 0.86}em)`}}>{[...'01234567890'].map((n, j) => <span key={j} style={{display: 'block', height: '0.86em', lineHeight: 0.86, textAlign: 'center'}}>{n}</span>)}</span></span>);
    const left = len - 1 - i;
    if (decimals && left === decimals) cells.push(<span key="d" style={{height: '0.86em', lineHeight: 0.86}}>.</span>);
    if (comma && left === 3) cells.push(<span key="c" style={{height: '0.86em', lineHeight: 0.86}}>,</span>);
  }
  return <div data-text={name ?? `${prefix}${value}`} style={{fontFamily: F.head, fontWeight: 900, fontSize: size, lineHeight: 0.86, display: 'flex', color, opacity: prog(t, at, 0.2), ...style}}>{prefix ? <span>{prefix}</span> : null}{cells}</div>;
};
