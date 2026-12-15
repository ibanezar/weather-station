/** Poteze velikih tiskanih črk in števk za pisanje po pikicah.
 *  Prostor: širina 0-100, višina 0-140 (y navzdol); strešica (Č, Š, Ž) je nad črko (y < 0).
 *  Vsak potez je zaporedje točk v smeri pisanja; poteze si sledijo v vrstnem redu pisanja. */
export type Pt = [number, number];
const D = Math.PI / 180;
/** Lok elipse: kot 0 je desno, 90 spodaj (y navzdol); manjši kot pomeni nasprotno od urnega kazalca na zaslonu. */
function arc(cx: number, cy: number, rx: number, ry: number, a0: number, a1: number): Pt[] {
  const n = Math.max(2, Math.ceil(Math.abs(a1 - a0) / 9));
  const out: Pt[] = [];
  for (let i = 0; i <= n; i++) {
    const a = (a0 + ((a1 - a0) * i) / n) * D;
    out.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]);
  }
  return out;
}
function quad(p0: Pt, c: Pt, p1: Pt): Pt[] {
  const out: Pt[] = [];
  for (let i = 0; i <= 10; i++) {
    const t = i / 10, u = 1 - t;
    out.push([u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1]]);
  }
  return out;
}
/** Združi dele v en potez (podvojene stične točke se izpustijo). */
function join(...parts: Pt[][]): Pt[] {
  const out: Pt[] = [];
  for (const p of parts) for (const pt of p) {
    const l = out[out.length - 1];
    if (!l || Math.hypot(l[0] - pt[0], l[1] - pt[1]) > 0.5) out.push(pt);
  }
  return out;
}
const CARON: Pt[] = [[28, -52], [50, -26], [72, -52]];

const C_ARC = arc(50, 70, 44, 70, -40, -320);
const BOWL_TOP = join([[16, 0], [48, 0]], arc(48, 35, 35, 35, -90, 90), [[16, 70]]);

export const STROKES: Record<string, Pt[][]> = {
  A: [[[8, 140], [50, 0], [92, 140]], [[24, 94], [76, 94]]],
  B: [[[16, 0], [16, 140]], BOWL_TOP, join([[16, 70], [52, 70]], arc(52, 105, 38, 35, -90, 90), [[16, 140]])],
  C: [C_ARC],
  Č: [C_ARC, CARON],
  D: [[[16, 0], [16, 140]], join([[16, 0], [40, 0]], arc(40, 70, 52, 70, -90, 90), [[16, 140]])],
  E: [[[84, 0], [16, 0], [16, 140], [84, 140]], [[16, 70], [72, 70]]],
  F: [[[84, 0], [16, 0], [16, 140]], [[16, 70], [72, 70]]],
  G: [join(arc(50, 70, 44, 70, -40, -360), [[56, 70]])],
  H: [[[16, 0], [16, 140]], [[84, 0], [84, 140]], [[16, 70], [84, 70]]],
  I: [[[50, 0], [50, 140]]],
  J: [join([[66, 0], [66, 100]], arc(36, 100, 30, 40, 0, 170))],
  K: [[[16, 0], [16, 140]], [[86, 0], [16, 82]], [[40, 60], [88, 140]]],
  L: [[[16, 0], [16, 140], [84, 140]]],
  M: [[[10, 140], [10, 0], [50, 92], [90, 0], [90, 140]]],
  N: [[[16, 140], [16, 0], [84, 140], [84, 0]]],
  O: [arc(50, 70, 44, 70, -90, -450)],
  P: [[[16, 0], [16, 140]], join([[16, 0], [48, 0]], arc(48, 38, 38, 38, -90, 90), [[16, 76]])],
  R: [[[16, 0], [16, 140]], join([[16, 0], [48, 0]], arc(48, 36, 36, 36, -90, 90), [[16, 72]]), [[48, 72], [88, 140]]],
  S: [join(arc(50, 35, 38, 35, -30, -270), arc(50, 105, 42, 35, -90, 150))],
  Š: [join(arc(50, 35, 38, 35, -30, -270), arc(50, 105, 42, 35, -90, 150)), CARON],
  T: [[[8, 0], [92, 0]], [[50, 0], [50, 140]]],
  U: [join([[16, 0], [16, 96]], arc(50, 96, 34, 44, 180, 0), [[84, 0]])],
  V: [[[8, 0], [50, 140], [92, 0]]],
  Z: [[[10, 0], [90, 0], [10, 140], [90, 140]]],
  Ž: [[[10, 0], [90, 0], [10, 140], [90, 140]], CARON],
  // števke
  '0': [arc(50, 70, 38, 70, -90, -450)],
  '1': [[[22, 36], [56, 0], [56, 140]]],
  '2': [join(arc(50, 40, 38, 38, -190, 40), [[12, 140], [88, 140]])],
  '3': [join(arc(46, 35, 34, 35, -150, 90), arc(46, 105, 40, 35, -90, 150))],
  '4': [[[64, 0], [8, 100], [92, 100]], [[64, 0], [64, 140]]],
  '5': [join([[82, 0], [24, 0], [20, 66]], arc(46, 101, 42, 40, -125, 150))],
  '6': [join(quad([74, 4], [16, 36], [12, 98]), arc(50, 98, 38, 42, 180, -180))],
  '7': [[[10, 0], [90, 0], [34, 140]]],
  '8': [join(arc(50, 35, 30, 35, -90, -270), arc(50, 105, 38, 35, -90, 270), arc(50, 35, 30, 35, 90, -90))],
  '9': [join(arc(50, 42, 36, 42, -20, -380), quad([84, 28], [90, 96], [44, 140]))],
};
export const hasCaron = (ch: string) => 'ČŠŽ'.includes(ch);
export const GLYPH_CHARS = Object.keys(STROKES);

/** Točke v enakih razmikih vzdolž poteza (začetek in konec vedno vključena). */
export function sampleStroke(pts: Pt[], spacing = 10): Pt[] {
  const out: Pt[] = [pts[0]];
  let carry = 0;
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const len = Math.hypot(x1 - x0, y1 - y0);
    if (len === 0) continue;
    let d = spacing - carry;
    while (d <= len + 1e-9) { out.push([x0 + ((x1 - x0) * d) / len, y0 + ((y1 - y0) * d) / len]); d += spacing; }
    carry = len - (d - spacing);
  }
  const last = pts[pts.length - 1], l = out[out.length - 1];
  if (Math.hypot(last[0] - l[0], last[1] - l[1]) > spacing * 0.4) out.push(last);
  return out;
}

export interface Dot { x: number; y: number; s: number }
export function glyphDots(ch: string, spacing = 10): Dot[] {
  const dots: Dot[] = [];
  (STROKES[ch] ?? []).forEach((st, s) => sampleStroke(st, spacing).forEach(([x, y]) => dots.push({ x, y, s })));
  return dots;
}
export const pathD = (pts: Pt[]) => pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
