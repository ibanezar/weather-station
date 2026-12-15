import type { Dot } from '../data/glyphs';

/** Pravila po težavnosti: tol = največja razdalja prsta od pikice, need = delež pokritih pikic,
 *  strokeNeed = najmanjši delež pokritosti vsakega poteza (merjen na pikicah, ki jih ne pokrijejo drugi potezi). */
export const RULES = {
  1: { tol: 22, need: 0.7, strokeNeed: 0.55 },
  2: { tol: 19, need: 0.78, strokeNeed: 0.65 },
  3: { tol: 20, need: 0.72, strokeNeed: 0.6 },
} as const;
export type Lvl = 1 | 2 | 3;
/** Sled sme biti dolga največ toliko kot črka; daljša je packanje. */
export const INK_MAX = 3.5;
/** Največji delež točk, ki so daleč od črke. */
export const BAD_MAX = 0.35;

export interface Trace { covered: boolean[]; good: number; bad: number; len: number; last: [number, number] | null }
export const emptyTrace = (n: number): Trace => ({ covered: new Array(n).fill(false), good: 0, bad: 0, len: 0, last: null });
/** Prst se dvigne: naslednja točka se ne veže na prejšnjo. */
export const lift = (t: Trace) => { t.last = null; };

/** Vnese eno točko prsta: pokrije pikice v dosegu, šteje bližino črke in dolžino sledi. Vrne true, če se je kaj pokrilo. */
export function touchDot(dots: Dot[], t: Trace, x: number, y: number, level: Lvl): boolean {
  const tol = RULES[level].tol;
  let min = Infinity, changed = false;
  for (let i = 0; i < dots.length; i++) {
    const d = Math.hypot(dots[i].x - x, dots[i].y - y);
    if (d < min) min = d;
    if (d <= tol && !t.covered[i]) { t.covered[i] = true; changed = true; }
  }
  if (min <= tol * 1.1) t.good++; else t.bad++;
  if (t.last) t.len += Math.hypot(x - t.last[0], y - t.last[1]);
  t.last = [x, y];
  return changed;
}

/** Dolžina črke (vsota razmikov med pikicami istega poteza). */
export function pathLength(dots: Dot[]): number {
  let l = 0;
  for (let i = 1; i < dots.length; i++) if (dots[i].s === dots[i - 1].s) l += Math.hypot(dots[i].x - dots[i - 1].x, dots[i].y - dots[i - 1].y);
  return l;
}

/** Delež pokritosti po potezih; pri vsakem potezu štejejo samo pikice, ki jih ne pokrije drug potez (sicer bi prečka pri A veljala za napisano, ker jo pokrijeta nogi). */
export function strokeShare(dots: Dot[], covered: boolean[], tol: number): number[] {
  const n = dots.reduce((m, d) => Math.max(m, d.s + 1), 0);
  const out: number[] = [];
  for (let s = 0; s < n; s++) {
    const mine = dots.map((d, i) => [d, i] as const).filter(([d]) => d.s === s);
    const excl = mine.filter(([d]) => dots.every((o) => o.s === s || Math.hypot(o.x - d.x, o.y - d.y) > tol));
    const use = excl.length ? excl : mine;
    out.push(use.length ? use.filter(([, i]) => covered[i]).length / use.length : 1);
  }
  return out;
}

/** done: črka napisana; messy: pokrito, a preveč packanja; more: še ni. */
export function verdict(dots: Dot[], t: Trace, level: Lvl): 'done' | 'messy' | 'more' {
  if (!dots.length) return 'more';
  const r = RULES[level];
  const share = t.covered.filter(Boolean).length / dots.length;
  if (share < r.need || strokeShare(dots, t.covered, r.tol).some((p) => p < r.strokeNeed)) return 'more';
  const total = t.good + t.bad;
  if (t.len > pathLength(dots) * INK_MAX || (total > 0 && t.bad / total > BAD_MAX)) return 'messy';
  return 'done';
}
