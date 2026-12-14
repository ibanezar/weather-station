import type { ReactNode } from 'react';

/** Skupne barve in sestavni deli ilustracij (enoten ploski slog, brez obrob). */
export const INK = '#2F3E46';
export const CREAM = '#FFF6E5';

function hexToRgb(h: string): [number, number, number] {
  const s = h.replace('#', '');
  const n = parseInt(s.length === 3 ? s.split('').map((c) => c + c).join('') : s, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** amt > 0 posvetli, amt < 0 potemni (mešanje z belo/črno). */
export function shade(hex: string, amt: number): string {
  const [r, g, b] = hexToRgb(hex);
  const t = amt >= 0 ? 255 : 0;
  const k = Math.abs(amt);
  const f = (v: number) => Math.round(v + (t - v) * k);
  return `#${[f(r), f(g), f(b)].map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}

export function Eye({ x, y, r = 4.5, color = INK }: { x: number; y: number; r?: number; color?: string }) {
  return (
    <g>
      <circle cx={x} cy={y} r={r} fill={color} />
      <circle cx={x + r * 0.32} cy={y - r * 0.34} r={r * 0.36} fill="#fff" />
    </g>
  );
}

export function Shadow({ cx = 100, cy = 174, rx = 58 }: { cx?: number; cy?: number; rx?: number }) {
  return <ellipse cx={cx} cy={cy} rx={rx} ry={Math.max(4, rx * 0.09)} fill={INK} opacity={0.14} />;
}

export function Blush({ x, y, r = 5 }: { x: number; y: number; r?: number }) {
  return <ellipse cx={x} cy={y} rx={r * 1.2} ry={r * 0.8} fill="#F4978E" opacity={0.55} />;
}

/** Poligon z ostmi (za bodice, krono, zvezdo ...) po loku. */
export function spikePath(cx: number, cy: number, R: number, n: number, amp: number, a0 = Math.PI, a1 = 2 * Math.PI): string {
  const pts: string[] = [];
  for (let i = 0; i <= n * 2; i++) {
    const a = a0 + ((a1 - a0) * i) / (n * 2);
    const rad = i % 2 === 0 ? R : R - amp;
    pts.push(`${(cx + Math.cos(a) * rad).toFixed(1)},${(cy + Math.sin(a) * rad).toFixed(1)}`);
  }
  return pts.join(' ');
}

export function Svg({ children, size, vb = '0 0 200 200', title }: { children: ReactNode; size?: number | string; vb?: string; title?: string }) {
  return (
    <svg viewBox={vb} width={size} height={size} role="img" aria-label={title} aria-hidden={title ? undefined : true} focusable="false" style={{ display: 'block' }}>
      {children}
    </svg>
  );
}
