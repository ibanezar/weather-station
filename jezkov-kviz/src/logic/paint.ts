/** Poteze risbe: čista logika, ki jo platno lahko kadar koli nariše znova (NAZAJ, nadaljevanje). */
import { sheetCanvas, type Sheet } from './sheets';
export const STAMPS = ['zvezda', 'srce', 'cvet', 'smesko', 'snezinka', 'metulj', 'tacka', 'balon', 'luna', 'strela', 'sonce'] as const;
/** Dodatki: večji deli za pošasti in junake. Otrok jih s prstom povleče na mesto, postavi se en. */
export const PARTS = ['oci', 'oko', 'usta', 'rogovi', 'krila', 'maska', 'plasc', 'krona', 'klobuk', 'ocala', 'brki'] as const;
export type Stamp = (typeof STAMPS)[number];
export type Part = (typeof PARTS)[number];
export type Brush = 'copic' | 'voscenka' | 'akvarel' | 'sijaj' | 'mavrica' | 'pikice' | 'kanta' | Stamp | Part;
export const isStamp = (b: Brush): b is Stamp => (STAMPS as readonly string[]).includes(b);
export const isPart = (b: Brush): b is Part => (PARTS as readonly string[]).includes(b);
/** Zrcalo: 1 = brez, 2 = levo in desno enako, 6 = šestkrat okoli sredine. */
export type Mirror = 1 | 2 | 6;

export interface Stroke { c: string; w: number; pts: number[]; b?: Brush; m?: Mirror; /** guma: odkrije ozadje tega lista */ e?: Sheet }

/** Najmanjša razdalja med zaporednima točkama (pikice in štampiljke so redkejše). */
export const minStep = (s: Stroke): number => (s.b && isStamp(s.b) ? stampSize(s) * 1.15 : s.b === 'pikice' ? Math.max(5, s.w * 0.5) : 1.5);
const stampSize = (s: Stroke) => (s.b && isPart(s.b) ? 90 + s.w * 7 : 30 + s.w * 4.2);
/** Ti načini se med risanjem vsakič narišejo v celoti (prosojnost se sicer nabira, dodatek pa se premika). */
export const wholeLive = (s: Stroke) => s.b === 'sijaj' || s.b === 'akvarel' || (!!s.b && isPart(s.b));

/** Poteza in njene zrcalne kopije. */
export function copies(s: Stroke, W: number, H: number): Stroke[] {
  if (s.m === 2) return [s, { ...s, pts: s.pts.map((v, i) => (i % 2 ? v : W - v)) }];
  if (s.m !== 6) return [s];
  return [0, 1, 2, 3, 4, 5].map((k) => {
    const a = (k * Math.PI) / 3, co = Math.cos(a), si = Math.sin(a), pts: number[] = [];
    for (let i = 0; i < s.pts.length; i += 2) { const x = s.pts[i] - W / 2, y = s.pts[i + 1] - H / 2; pts.push(W / 2 + x * co - y * si, H / 2 + x * si + y * co); }
    return { ...s, pts };
  });
}

/** Ponovljivo »naključje«: ista poteza je po NAZAJ videti enako. */
const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };

export function drawStamp(ctx: CanvasRenderingContext2D, k: Stamp | Part, x: number, y: number, size: number, color: string): void {
  const r = size / 2;
  ctx.save(); ctx.translate(x, y); ctx.fillStyle = color; ctx.strokeStyle = color; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath();
  if (k === 'zvezda') {
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, q = i % 2 ? r * 0.46 : r; ctx.lineTo(Math.cos(a) * q, Math.sin(a) * q); }
    ctx.closePath(); ctx.fill();
  } else if (k === 'srce') {
    ctx.moveTo(0, r * 0.9); ctx.bezierCurveTo(-r * 1.7, -r * 0.3, -r * 0.75, -r * 1.35, 0, -r * 0.4); ctx.bezierCurveTo(r * 0.75, -r * 1.35, r * 1.7, -r * 0.3, 0, r * 0.9); ctx.fill();
  } else if (k === 'cvet') {
    for (let i = 0; i < 6; i++) { const a = (i * Math.PI) / 3; ctx.moveTo(0, 0); ctx.arc(Math.cos(a) * r * 0.62, Math.sin(a) * r * 0.62, r * 0.36, 0, Math.PI * 2); }
    ctx.fill(); ctx.beginPath(); ctx.arc(0, 0, r * 0.34, 0, Math.PI * 2); ctx.fillStyle = color === '#FFD166' ? '#F29E4C' : '#FFD166'; ctx.fill();
  } else if (k === 'smesko') {
    const line = color === '#2F3E46' ? '#FFFFFF' : '#2F3E46';
    ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = line; ctx.strokeStyle = line; ctx.lineWidth = r * 0.14;
    ctx.beginPath(); ctx.arc(-r * 0.36, -r * 0.22, r * 0.13, 0, Math.PI * 2); ctx.arc(r * 0.36, -r * 0.22, r * 0.13, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(0, r * 0.05, r * 0.5, Math.PI * 0.15, Math.PI * 0.85); ctx.stroke();
  } else if (k !== 'snezinka') {
    drawMore(ctx, k, r, color);
  } else {
    ctx.lineWidth = r * 0.16;
    for (let i = 0; i < 6; i++) {
      ctx.save(); ctx.rotate((i * Math.PI) / 3);
      ctx.moveTo(0, 0); ctx.lineTo(0, -r * 0.9); ctx.moveTo(-r * 0.26, -r * 0.82); ctx.lineTo(0, -r * 0.55); ctx.lineTo(r * 0.26, -r * 0.82);
      ctx.restore();
    }
    ctx.stroke();
  }
  ctx.restore();
}

/** Ostale nalepke in dodatki; mere so v enotah polmera `r` okoli (0, 0). */
function drawMore(c: CanvasRenderingContext2D, k: Stamp | Part, r: number, color: string): void {
  const INK = '#2F3E46', W = '#FFFFFF', gold = '#FFD166';
  c.scale(r, r);
  const o = (x: number, y: number, a: number, b = a, f = color, rot = 0) => { c.fillStyle = f; c.beginPath(); c.ellipse(x, y, a, b, rot, 0, 7); c.fill(); };
  const p = (d: string, f: string | null = color, s: string | null = null, w = 0.07) => { const q = new Path2D(d); if (f) { c.fillStyle = f; c.fill(q); } if (s) { c.strokeStyle = s; c.lineWidth = w; c.stroke(q); } };
  const eye = (x: number, y: number, q: number) => { o(x, y, q, q, INK); o(x, y, q * 0.88, q * 0.88, W); o(x + q * 0.12, y + q * 0.1, q * 0.46, q * 0.46, INK); o(x - q * 0.04, y - q * 0.08, q * 0.16, q * 0.16, W); };
  if (k === 'metulj') { for (const s of [-1, 1]) { o(s * 0.48, -0.32, 0.46, 0.4, color, s * -0.5); o(s * 0.38, 0.38, 0.32, 0.36, color); o(s * 0.5, -0.34, 0.17, 0.17, W); } o(0, 0, 0.1, 0.62, INK); p('M0 -.55 L-.22 -.92 M0 -.55 L.22 -.92', null, INK); }
  else if (k === 'tacka') { o(0, 0.32, 0.5, 0.42); for (const [x, y] of [[-0.68, -0.08], [-0.27, -0.5], [0.27, -0.5], [0.68, -0.08]]) o(x, y, 0.2, 0.27); }
  else if (k === 'balon') { o(0, -0.3, 0.55, 0.65); p('M-.12 .44 L.12 .44 L0 .28Z'); p('M0 .44 Q.2 .62 0 .78 T0 1', null, INK, 0.05); o(-0.2, -0.52, 0.11, 0.18, W, 0.4); }
  else if (k === 'luna') p('M.3 -.95 A.95 .95 0 1 0 .3 .95 A1.15 1.15 0 0 1 .3 -.95Z');
  else if (k === 'strela') p('M.15 -1 L-.6 .15 L-.08 .15 L-.25 1 L.6 -.25 L.08 -.25 L.42 -1Z');
  else if (k === 'sonce') { c.strokeStyle = color; c.lineWidth = 0.15; for (let i = 0; i < 8; i++) { const a = (i * Math.PI) / 4; c.beginPath(); c.moveTo(Math.cos(a) * 0.68, Math.sin(a) * 0.68); c.lineTo(Math.cos(a) * 0.92, Math.sin(a) * 0.92); c.stroke(); } o(0, 0, 0.52); }
  else if (k === 'oci') { eye(-0.45, 0, 0.42); eye(0.45, 0, 0.42); }
  else if (k === 'oko') { eye(0, 0, 0.7); p('M-.72 -.1 A.72 .72 0 0 1 .72 -.1 Q0 -.5 -.72 -.1Z'); }
  else if (k === 'usta') { p('M-.85 -.3 Q0 -.05 .85 -.3 Q.65 .65 0 .65 Q-.65 .65 -.85 -.3Z', INK); p('M-.3 .5 Q0 .15 .3 .5 Q0 .68 -.3 .5Z', '#E8574A'); p('M-.6 -.22 L-.45 .15 L-.28 -.16Z M-.18 -.14 L0 .22 L.18 -.14Z M.28 -.16 L.45 .15 L.6 -.22Z', W); }
  else if (k === 'rogovi') for (const s of [-1, 1]) { c.save(); c.scale(s, 1); p('M.25 .5 Q.5 .35 .6 .5 Q1.05 0 .8 -.75 Q.7 -.1 .25 .5Z', color, INK, 0.05); p('M.48 .2 L.72 .3 M.64 -.05 L.86 0', null, INK, 0.05); c.restore(); }
  else if (k === 'krila') for (const s of [-1, 1]) { c.save(); c.scale(s, 1); p('M.12 .3 Q.35 -.75 1 -.6 Q.82 -.35 .92 -.1 Q.7 -.1 .7 .18 Q.5 .12 .42 .42 Q.28 .28 .12 .3Z', color, INK, 0.05); c.restore(); }
  else if (k === 'maska') { p('M-.95 -.2 Q-.5 -.5 0 -.25 Q.5 -.5 .95 -.2 Q.95 .35 .5 .38 Q.2 .38 0 .12 Q-.2 .38 -.5 .38 Q-.95 .35 -.95 -.2Z'); o(-0.45, 0.02, 0.2, 0.14, W); o(0.45, 0.02, 0.2, 0.14, W); }
  else if (k === 'plasc') { p('M-.35 -.85 Q0 -.68 .35 -.85 Q.55 0 .9 .8 Q.6 .68 .45 .88 Q.2 .7 0 .9 Q-.2 .7 -.45 .88 Q-.6 .68 -.9 .8 Q-.55 0 -.35 -.85Z', color, INK, 0.05); o(0, -0.74, 0.12, 0.12, gold); }
  else if (k === 'krona') { const g = color === INK ? gold : color; p('M-.8 .5 L-.9 -.45 L-.42 0 L0 -.65 L.42 0 L.9 -.45 L.8 .5Z', g, INK, 0.05); for (const x of [-0.45, 0, 0.45]) o(x, 0.26, 0.1, 0.1, W); }
  else if (k === 'klobuk') { p('M-.5 .35 L-.42 -.75 Q0 -.9 .42 -.75 L.5 .35Z', color, INK, 0.05); o(0, 0.4, 0.95, 0.17, color); p('M-.49 .25 L-.475 0 L.475 0 L.49 .25Z', color === gold ? '#E8574A' : gold); }
  else if (k === 'ocala') { for (const x of [-0.5, 0.5]) { o(x, 0, 0.42, 0.42, color); o(x, 0, 0.3, 0.3, '#DDF1FA'); } p('M-.12 -.05 Q0 -.2 .12 -.05 M-.9 -.05 L-1 -.2 M.9 -.05 L1 -.2', null, color, 0.12); }
  else if (k === 'brki') p('M0 -.1 Q.3 -.4 .6 -.05 Q.8 .15 1 -.15 Q.95 .42 .5 .36 Q.15 .32 0 .08 Q-.15 .32 -.5 .36 Q-.95 .42 -1 -.15 Q-.8 .15 -.6 -.05 Q-.3 -.4 0 -.1Z');
}

/** Voščenka: barva z drobnimi luknjami; vzorec je pripet na list, zato se odseki lepo prekrijejo. */
const wax = new Map<string, HTMLCanvasElement>();
function waxTile(color: string): HTMLCanvasElement {
  let t = wax.get(color);
  if (!t) {
    t = document.createElement('canvas'); t.width = t.height = 128;
    const c = t.getContext('2d')!; c.fillStyle = color;
    for (let i = 0; i < 64 * 64; i++) if (rnd(i) > 0.3) c.fillRect((i % 64) * 2, (i >> 6) * 2, 2, 2);
    wax.set(color, t);
  }
  return t;
}
/** Barva poteze: navadna, voščenka ali guma (vzorec ozadja lista). */
const ink = (ctx: CanvasRenderingContext2D, s: Stroke): string | CanvasPattern =>
  (s.e ? ctx.createPattern(sheetCanvas(s.e, ctx.canvas.width, ctx.canvas.height), 'no-repeat') : s.b === 'voscenka' ? ctx.createPattern(waxTile(s.c), 'repeat') : null) ?? s.c;

/** Nariše eno točko poteze (indeks točke `i`) in vrne prevoženo pot do nje; tako se poteza med risanjem dopolnjuje. */
export function paintPoint(ctx: CanvasRenderingContext2D, s: Stroke, i: number, len: number): number {
  const p = s.pts, x = p[i * 2], y = p[i * 2 + 1];
  if (s.b && (isStamp(s.b) || isPart(s.b))) { drawStamp(ctx, s.b, x, y, stampSize(s), s.c); return len; }
  if (s.b === 'pikice') {
    ctx.fillStyle = s.c;
    const R = 14 + s.w * 1.5;
    for (let k = 0; k < 9; k++) {
      const q = i * 31 + k * 7 + x, a = rnd(q) * Math.PI * 2, d = Math.sqrt(rnd(q + 0.37)) * R;
      ctx.beginPath(); ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, 2 + rnd(q + 0.71) * (2 + s.w * 0.08), 0, Math.PI * 2); ctx.fill();
    }
    return len;
  }
  const x0 = i ? p[i * 2 - 2] : x, y0 = i ? p[i * 2 - 1] : y;
  const l = len + Math.hypot(x - x0, y - y0);
  ctx.strokeStyle = s.b === 'mavrica' ? `hsl(${Math.round(l * 0.45) % 360} 85% 58%)` : ink(ctx, s);
  ctx.lineWidth = s.w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x, y); ctx.stroke();
  return l;
}

/** Kanta: zapolni povezano območje podobne barve; rob za 1 točko razširi, da ob mehkem robu črte ne ostane bel obris. */
export function floodFill(ctx: CanvasRenderingContext2D, px: number, py: number, color: string): void {
  const { width: w, height: h } = ctx.canvas;
  const x0 = Math.floor(px), y0 = Math.floor(py);
  if (x0 < 0 || y0 < 0 || x0 >= w || y0 >= h) return;
  const img = ctx.getImageData(0, 0, w, h), d = img.data;
  const at = (y0 * w + x0) * 4, tr = d[at], tg = d[at + 1], tb = d[at + 2], T = 40;
  const n = parseInt(color.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const mask = new Uint8Array(w * h);
  const ok = (i: number) => !mask[i] && Math.abs(d[i * 4] - tr) <= T && Math.abs(d[i * 4 + 1] - tg) <= T && Math.abs(d[i * 4 + 2] - tb) <= T;
  const stack = [y0 * w + x0];
  while (stack.length) {
    const i = stack.pop()!;
    if (!ok(i)) continue;
    const row = i - (i % w);
    let a = i, z = i;
    while (a > row && ok(a - 1)) a--;
    while (z < row + w - 1 && ok(z + 1)) z++;
    mask.fill(1, a, z + 1);
    for (const o of [-w, w]) {
      if ((o < 0 && row === 0) || (o > 0 && row + w >= w * h)) continue;
      let open = false;
      for (let k = a + o; k <= z + o; k++) { const f = ok(k); if (f && !open) stack.push(k); open = f; }
    }
  }
  const put = (i: number) => { d[i * 4] = r; d[i * 4 + 1] = g; d[i * 4 + 2] = b; d[i * 4 + 3] = 255; };
  for (let i = 0; i < mask.length; i++) {
    if (!mask[i]) continue;
    put(i);
    const x = i % w;
    if (x > 0) put(i - 1);
    if (x < w - 1) put(i + 1);
    if (i >= w) put(i - w);
    if (i + w < mask.length) put(i + w);
  }
  ctx.putImageData(img, 0, 0);
}

/** Cela poteza: navadna je gladka krivulja (srednje točke kot končne točke kvadratnih krivulj). */
export function paintStroke(ctx: CanvasRenderingContext2D, s: Stroke): void {
  for (const k of copies(s, ctx.canvas.width, ctx.canvas.height)) paintOne(ctx, k);
}
function paintOne(ctx: CanvasRenderingContext2D, s: Stroke): void {
  const p = s.pts;
  if (p.length < 2) return;
  if (s.b === 'kanta') { floodFill(ctx, p[0], p[1], s.c); return; }
  if (s.b === 'sijaj') {
    ctx.save();
    for (const [k, a] of [[3, 0.14], [2.2, 0.2], [1.5, 0.45]]) { ctx.globalAlpha = a; curve(ctx, p, s.w * k, s.c); }
    ctx.globalAlpha = 1; curve(ctx, p, s.w * 0.9, s.c); curve(ctx, p, s.w * 0.4, '#FFFFFF');
    ctx.restore(); return;
  }
  if (s.b === 'akvarel') {
    ctx.save();
    for (const [k, a] of [[2.6, 0.22], [2.1, 0.22], [1.5, 0.16]]) { ctx.globalAlpha = a; curve(ctx, p, s.w * k, s.c); }
    ctx.restore(); return;
  }
  if (s.b && s.b !== 'copic' && s.b !== 'voscenka') { let len = 0; for (let i = 0; i < p.length / 2; i++) len = paintPoint(ctx, s, i, len); return; }
  curve(ctx, p, s.w, ink(ctx, s));
}
function curve(ctx: CanvasRenderingContext2D, p: number[], w: number, style: string | CanvasPattern): void {
  ctx.strokeStyle = style; ctx.fillStyle = style; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (p.length === 2) { ctx.beginPath(); ctx.arc(p[0], p[1], w / 2, 0, Math.PI * 2); ctx.fill(); return; }
  ctx.beginPath(); ctx.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length - 2; i += 2) ctx.quadraticCurveTo(p[i], p[i + 1], (p[i] + p[i + 2]) / 2, (p[i + 1] + p[i + 3]) / 2);
  ctx.lineTo(p[p.length - 2], p[p.length - 1]);
  ctx.stroke();
}

/** Ponovno nariše vse: list z ozadjem, morebitna osnova (nadaljevanje stare risbe) in vse poteze. */
export function redrawAll(ctx: CanvasRenderingContext2D, strokes: Stroke[], base: CanvasImageSource | null, sheet: Sheet = 'bel'): void {
  const { width: W, height: H } = ctx.canvas;
  ctx.drawImage(sheetCanvas(sheet, W, H), 0, 0);
  if (base) ctx.drawImage(base, 0, 0, W, H);
  for (const s of strokes) paintStroke(ctx, s);
}
