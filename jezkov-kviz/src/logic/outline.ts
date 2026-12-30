/** Iz barvne ploske sličice naredi črtno predlogo (kot v pobarvanki): črta je povsod, kjer se barva spremeni.
 *  Predloga nastane v brskalniku, zato jo ima vsaka sličica brez ročnega risanja. */
const SIDE = 760, PAD = 14, THR = 16;
const cache = new Map<string, string>();

function edges(src: ImageData): ImageData {
  const { width: w, height: h, data: d } = src;
  const out = new ImageData(w, h), o = out.data;
  const diff = (a: number, b: number) => Math.abs(d[a] - d[b]) + Math.abs(d[a + 1] - d[b + 1]) + Math.abs(d[a + 2] - d[b + 2]);
  for (let y = 0; y < h - 1; y++) for (let x = 0; x < w - 1; x++) {
    const i = (y * w + x) * 4;
    if (diff(i, i + 4) > THR || diff(i, i + w * 4) > THR) { o[i] = 47; o[i + 1] = 62; o[i + 2] = 70; o[i + 3] = 255; }
  }
  return out;
}

export async function outline(id: string, svg: SVGSVGElement): Promise<string | null> {
  const hit = cache.get(id);
  if (hit) return hit;
  const s = svg.cloneNode(true) as SVGSVGElement;
  // senca na tleh, rdečica in odsevi v obrisu samo motijo
  s.querySelectorAll('[opacity]').forEach((e) => { if (parseFloat(e.getAttribute('opacity')!) <= 0.6 && /^(ellipse|circle)$/.test(e.tagName)) e.remove(); });
  s.setAttribute('width', String(SIDE)); s.setAttribute('height', String(SIDE));
  const img = new Image();
  img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(s))}`;
  try { await img.decode(); } catch { return null; }
  const full = SIDE + 2 * PAD;
  const canvas = () => { const c = document.createElement('canvas'); c.width = c.height = full; return c; };
  const a = canvas(), ac = a.getContext('2d', { willReadFrequently: true })!;
  ac.fillStyle = '#fff'; ac.fillRect(0, 0, full, full);
  ac.drawImage(img, PAD, PAD, SIDE, SIDE);
  ac.putImageData(edges(ac.getImageData(0, 0, full, full)), 0, 0);
  // odebelitev: ista tanka črta, odtisnjena v krogu
  const b = canvas(), bc = b.getContext('2d')!;
  for (let k = 0; k < 12; k++) bc.drawImage(a, Math.cos((k * Math.PI) / 6) * 2, Math.sin((k * Math.PI) / 6) * 2);
  const url = b.toDataURL('image/png');
  cache.set(id, url);
  return url;
}
