/** Ozadja lista: ploska, da jih KANTA lahko prebarva. Guma odkrije ozadje, ne belega papirja. */
export const SHEETS = [
  { id: 'bel', label: 'BEL LIST' }, { id: 'travnik', label: 'TRAVNIK' }, { id: 'noc', label: 'NOČ' },
  { id: 'morje', label: 'MORJE' }, { id: 'vesolje', label: 'VESOLJE' }, { id: 'zima', label: 'ZIMA' },
  { id: 'mesto', label: 'MESTO' }, { id: 'jama', label: 'JAMA' }, { id: 'vulkan', label: 'VULKAN' },
] as const;
export type Sheet = (typeof SHEETS)[number]['id'];
export const isSheet = (s?: string): s is Sheet => SHEETS.some((x) => x.id === s);
/** Na temnih listih je predloga svetla. */
export const isDark = (s: Sheet) => s === 'noc' || s === 'vesolje' || s === 'jama';

export function paintSheet(c: CanvasRenderingContext2D, id: Sheet, W: number, H: number): void {
  const u = Math.min(W, H) / 100;
  const fill = (col: string, y = 0, h = H) => { c.fillStyle = col; c.fillRect(0, y, W, h); };
  const dot = (x: number, y: number, r: number, col: string) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
  const poly = (col: string, p: number[]) => { c.fillStyle = col; c.beginPath(); for (let i = 0; i < p.length; i += 2) c.lineTo(p[i] * W, p[i + 1] * H); c.closePath(); c.fill(); };
  const hill = (col: string, y: number, k: number, amp: number) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, H); for (let i = 0; i <= 60; i++) c.lineTo((i / 60) * W, H * (y + amp * Math.sin((i / 60) * 6.3 * k + k))); c.lineTo(W, H); c.fill(); };
  const cloud = (x: number, y: number, r: number) => { for (const [a, b, q] of [[0, 0, 1], [1.1, -0.35, 1.2], [2.3, 0, 1]]) dot(x + a * r, y + b * r, q * r, '#FFFFFF'); };
  const stars = (n: number, col: string) => { for (let i = 1; i <= n; i++) dot(((i * 0.618) % 1) * W, ((i * i * 0.3719 + 0.05) % 1) * H * 0.95, u * (0.35 + (i % 3) * 0.25), col); };
  fill('#FFFFFF');
  if (id === 'travnik') { fill('#CDEBFA'); dot(W * 0.88, H * 0.14, u * 9, '#FFD166'); cloud(W * 0.14, H * 0.16, u * 5); cloud(W * 0.5, H * 0.1, u * 4); hill('#B5E0A0', 0.7, 1, 0.04); hill('#8FCF7E', 0.82, 1.4, 0.025); }
  if (id === 'noc') { fill('#22315E'); stars(34, '#FFF3C4'); dot(W * 0.84, H * 0.17, u * 9, '#FFE9A8'); dot(W * 0.805, H * 0.14, u * 8, '#22315E'); hill('#1A4A46', 0.84, 1.2, 0.03); }
  if (id === 'morje') { fill('#BFE8F7'); fill('#8CD0EC', H * 0.12); fill('#6FBFE3', H * 0.5); hill('#F4DFA6', 0.87, 1.3, 0.02); for (const x of [0.08, 0.14, 0.9]) { c.strokeStyle = '#4F9D69'; c.lineWidth = u * 2; c.lineCap = 'round'; c.beginPath(); c.moveTo(x * W, H * 0.93); c.bezierCurveTo((x - 0.05) * W, H * 0.84, (x + 0.05) * W, H * 0.78, x * W, H * 0.68); c.stroke(); } for (let i = 0; i < 7; i++) dot((0.72 + (i % 3) * 0.03) * W, H * (0.25 + i * 0.07), u * (1 + (i % 2)), '#E6F7FD'); }
  if (id === 'vesolje') { fill('#1B1B3A'); stars(46, '#FFFFFF'); dot(W * 0.13, H * 0.2, u * 9, '#F29E4C'); c.strokeStyle = '#FFD166'; c.lineWidth = u * 1.6; c.beginPath(); c.ellipse(W * 0.13, H * 0.2, u * 15, u * 4, -0.35, 0, 7); c.stroke(); dot(W * 0.9, H * 0.78, u * 12, '#5BA8D9'); dot(W * 0.88, H * 0.75, u * 3.5, '#7ED492'); dot(W * 0.93, H * 0.82, u * 3, '#7ED492'); }
  if (id === 'zima') { fill('#D5E8F5'); poly('#AFC9DD', [0, 0.72, 0.22, 0.3, 0.42, 0.66, 0.62, 0.36, 1, 0.74, 1, 1, 0, 1]); poly('#FFFFFF', [0.22, 0.3, 0.15, 0.435, 0.2, 0.41, 0.235, 0.45, 0.29, 0.425]); poly('#FFFFFF', [0.62, 0.36, 0.54, 0.455, 0.6, 0.44, 0.65, 0.47, 0.7, 0.44]); hill('#FFFFFF', 0.74, 1, 0.03); for (let i = 1; i < 22; i++) dot(((i * 0.618) % 1) * W, ((i * i * 0.2713) % 0.7) * H, u * 0.9, '#FFFFFF'); }
  if (id === 'mesto') { fill('#FFE7C2'); ['#9DB7D5', '#B9A6DD', '#F2B8A0', '#9ED0C3', '#9DB7D5', '#F2CF8D', '#B9A6DD'].forEach((col, i) => { const x = i / 7, t = 0.3 + ((i * 37) % 23) / 100; poly(col, [x, t, x + 1 / 7, t, x + 1 / 7, 0.8, x, 0.8]); for (let a = 0; a < 2; a++) for (let b = t + 0.05; b < 0.7; b += 0.11) poly('#FFF6D6', [x + 0.025 + a * 0.058, b, x + 0.06 + a * 0.058, b, x + 0.06 + a * 0.058, b + 0.05, x + 0.025 + a * 0.058, b + 0.05]); }); fill('#7C8A92', H * 0.8); for (let i = 0; i < 6; i++) poly('#FFFFFF', [i / 6 + 0.04, 0.89, i / 6 + 0.12, 0.89, i / 6 + 0.12, 0.91, i / 6 + 0.04, 0.91]); }
  if (id === 'jama') { fill('#4A3F55'); const t = [0, 0]; for (let i = 0; i < 9; i++) t.push(i / 9, 0.05, (i + 0.5) / 9, 0.12 + ((i * 7) % 5) * 0.035); t.push(1, 0.05, 1, 0); poly('#2E2638', t); hill('#2E2638', 0.86, 1.6, 0.03); for (const [x, y, k] of [[0.1, 0.86, '#5BD6E0'], [0.17, 0.9, '#F28AAE'], [0.88, 0.88, '#A4D65E']] as const) poly(k, [x - 0.025, y, x, y - 0.13, x + 0.025, y, x, y + 0.04]); }
  if (id === 'vulkan') { fill('#FFD9B0'); poly('#8A5A4A', [0.5, 0.8, 0.66, 0.34, 0.8, 0.34, 0.97, 0.8]); poly('#E8574A', [0.66, 0.34, 0.8, 0.34, 0.77, 0.52, 0.745, 0.44, 0.72, 0.58, 0.695, 0.42]); for (const [x, y, r] of [[0.72, 0.24, 6], [0.78, 0.17, 7], [0.7, 0.12, 6]]) dot(x * W, y * H, r * u, '#B9AFB0'); hill('#C9A26B', 0.78, 1, 0.02); hill('#A4C96B', 0.88, 1.5, 0.02); }
}
const cache = new Map<string, HTMLCanvasElement>();
export function sheetCanvas(id: Sheet, w: number, h: number): HTMLCanvasElement {
  const k = `${id}${w}x${h}`;
  let c = cache.get(k);
  if (!c) { c = document.createElement('canvas'); c.width = w; c.height = h; paintSheet(c.getContext('2d')!, id, w, h); if (cache.size > 3) cache.clear(); cache.set(k, c); }
  return c;
}
