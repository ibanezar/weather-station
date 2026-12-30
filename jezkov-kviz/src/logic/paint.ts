/** Poteze risbe: čista logika, ki jo platno lahko kadar koli nariše znova (NAZAJ, nadaljevanje). */
export type Brush = 'copic' | 'mavrica' | 'pikice' | 'kanta' | Stamp;
export type Stamp = 'zvezda' | 'srce' | 'cvet' | 'smesko' | 'snezinka';
export const STAMPS: Stamp[] = ['zvezda', 'srce', 'cvet', 'smesko', 'snezinka'];
export const isStamp = (b: Brush): b is Stamp => (STAMPS as string[]).includes(b);
const STAMP_SCALE = 4.2;

export interface Stroke { c: string; w: number; pts: number[]; b?: Brush }

/** Najmanjša razdalja med zaporednima točkama (pikice in štampiljke so redkejše). */
export const minStep = (s: Stroke): number => (s.b && isStamp(s.b) ? stampSize(s) * 1.15 : s.b === 'pikice' ? Math.max(5, s.w * 0.5) : 1.5);
const stampSize = (s: Stroke) => 30 + s.w * STAMP_SCALE;

/** Ponovljivo »naključje«: ista poteza je po NAZAJ videti enako. */
const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };

export function drawStamp(ctx: CanvasRenderingContext2D, k: Stamp, x: number, y: number, size: number, color: string): void {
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

/** Nariše eno točko poteze (indeks točke `i`) in vrne prevoženo pot do nje; tako se poteza med risanjem dopolnjuje. */
export function paintPoint(ctx: CanvasRenderingContext2D, s: Stroke, i: number, len: number): number {
  const p = s.pts, x = p[i * 2], y = p[i * 2 + 1];
  if (s.b && isStamp(s.b)) { drawStamp(ctx, s.b, x, y, stampSize(s), s.c); return len; }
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
  ctx.strokeStyle = s.b === 'mavrica' ? `hsl(${Math.round(l * 0.45) % 360} 85% 58%)` : s.c;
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
  const p = s.pts;
  if (p.length < 2) return;
  if (s.b === 'kanta') { floodFill(ctx, p[0], p[1], s.c); return; }
  if (s.b && s.b !== 'copic') { let len = 0; for (let i = 0; i < p.length / 2; i++) len = paintPoint(ctx, s, i, len); return; }
  ctx.strokeStyle = s.c; ctx.fillStyle = s.c; ctx.lineWidth = s.w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (p.length === 2) { ctx.beginPath(); ctx.arc(p[0], p[1], s.w / 2, 0, Math.PI * 2); ctx.fill(); return; }
  ctx.beginPath(); ctx.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length - 2; i += 2) ctx.quadraticCurveTo(p[i], p[i + 1], (p[i] + p[i + 2]) / 2, (p[i + 1] + p[i + 3]) / 2);
  ctx.lineTo(p[p.length - 2], p[p.length - 1]);
  ctx.stroke();
}

/** Ponovno nariše vse: bel list, morebitna osnova (nadaljevanje stare risbe) in vse poteze. */
export function redrawAll(ctx: CanvasRenderingContext2D, strokes: Stroke[], base: CanvasImageSource | null): void {
  const { width: W, height: H } = ctx.canvas;
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  if (base) ctx.drawImage(base, 0, 0, W, H);
  for (const s of strokes) paintStroke(ctx, s);
}
