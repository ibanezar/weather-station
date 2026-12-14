import { useCallback, useEffect, useRef, useState } from 'react';
import { HomeButton } from './common';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { Art } from '../art/art';
import { IDEAS } from '../data/ideas';
import { clearDrawings, getDrawing, listDrawings, newId, putDrawing, removeDrawing, type Drawing } from '../logic/gallery';

/** Platno ima stalno velikost (ležeče 1024 × 768 ali pokončno 768 × 1024, izbrano ob začetku risbe); na zaslonu se samo poveča ali pomanjša. */
export const LONG_SIDE = 1024, SHORT_SIDE = 768;
export const paperSize = (land: boolean) => (land ? { w: LONG_SIDE, h: SHORT_SIDE } : { w: SHORT_SIDE, h: LONG_SIDE });
export const COLORS = ['#E8574A', '#F29E4C', '#FFD166', '#4F9D69', '#5BA8D9', '#9B7EDE', '#F28AAE', '#8A5A32', '#2F3E46'];
const COLOR_NAMES = ['RDEČA', 'ORANŽNA', 'RUMENA', 'ZELENA', 'MODRA', 'VIJOLIČNA', 'ROŽNATA', 'RJAVA', 'ČRNA'];
export const SIZES = [7, 16, 34];
const SIZE_NAMES = ['TANKO', 'SREDNJE', 'DEBELO'];

export interface Stroke { c: string; w: number; pts: number[]; clear?: boolean }

/** Narisan potez: pika ali gladka krivulja (srednje točke kot končne točke kvadratnih krivulj). */
export function paintStroke(ctx: CanvasRenderingContext2D, s: Stroke): void {
  const p = s.pts;
  if (p.length < 2) return;
  ctx.strokeStyle = s.c; ctx.fillStyle = s.c; ctx.lineWidth = s.w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (p.length === 2) { ctx.beginPath(); ctx.arc(p[0], p[1], s.w / 2, 0, Math.PI * 2); ctx.fill(); return; }
  ctx.beginPath(); ctx.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length - 2; i += 2) ctx.quadraticCurveTo(p[i], p[i + 1], (p[i] + p[i + 2]) / 2, (p[i + 1] + p[i + 3]) / 2);
  ctx.lineTo(p[p.length - 2], p[p.length - 1]);
  ctx.stroke();
}

/** Ponovno nariše vse: bel list, morebitna osnova (nadaljevanje stare risbe) in potezi po zadnjem brisanju. */
export function redrawAll(ctx: CanvasRenderingContext2D, strokes: Stroke[], base: CanvasImageSource | null): void {
  const { width: W, height: H } = ctx.canvas;
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  let last = -1;
  strokes.forEach((s, i) => { if (s.clear) last = i; });
  if (last < 0 && base) ctx.drawImage(base, 0, 0, W, H);
  for (let i = last + 1; i < strokes.length; i++) paintStroke(ctx, strokes[i]);
}
export const hasInk = (strokes: Stroke[]) => {
  let last = -1;
  strokes.forEach((s, i) => { if (s.clear) last = i; });
  return strokes.slice(last + 1).some((s) => !s.clear);
};

const pickIdea = (not: number) => { let i = Math.floor(Math.random() * IDEAS.length); if (i === not) i = (i + 1) % IDEAS.length; return i; };

const I = {
  palette: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M20 5 C 9 5 4 13 4 21 C 4 31 12 36 19 35 C 24 34 22 29 26 28 C 31 27 36 27 36 21 C 36 11 29 5 20 5Z" fill="#fff" /><circle cx={13} cy={17} r={3.4} fill="#E8574A" /><circle cx={21} cy={12} r={3.4} fill="#FFD166" /><circle cx={29} cy={17} r={3.4} fill="#4F9D69" /><circle cx={12} cy={26} r={3.4} fill="#5BA8D9" /></svg>,
  eraser: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M8 26 L22 8 Q25 5 28 8 L34 14 Q37 17 34 20 L22 34 H12Z" fill="#fff" /><path d="M16 34 L8 26" stroke="#fff" strokeWidth={3} /><path d="M17 17 L27 27" stroke="#F28AAE" strokeWidth={5} /></svg>,
  undo: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M14 10 L6 18 L14 26 M7 18 H24 Q34 18 34 28" fill="none" stroke="#fff" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>,
  fresh: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M10 4 H24 L32 12 V36 H10Z" fill="#fff" /><path d="M24 4 V12 H32" fill="#DDEEF8" /><path d="M16 24 H26 M21 19 V29" stroke="#5BA8D9" strokeWidth={4} strokeLinecap="round" /></svg>,
  save: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M6 8 Q6 6 8 6 H28 L34 12 V32 Q34 34 32 34 H8 Q6 34 6 32Z" fill="#fff" /><rect x={12} y={6} width={14} height={10} fill="#4F9D69" /><rect x={11} y={22} width={18} height={12} rx={2} fill="#DDEEF8" /></svg>,
  gallery: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><rect x={5} y={7} width={30} height={26} rx={4} fill="#fff" /><path d="M8 30 L16 19 L22 26 L26 21 L32 30Z" fill="#4F9D69" /><circle cx={27} cy={14} r={3.4} fill="#FFD166" /></svg>,
  dice: <svg viewBox="0 0 40 40" width={26} height={26} aria-hidden="true"><rect x={5} y={5} width={30} height={30} rx={7} fill="#fff" /><circle cx={14} cy={14} r={3} fill="#2F3E46" /><circle cx={26} cy={26} r={3} fill="#2F3E46" /><circle cx={26} cy={14} r={3} fill="#2F3E46" /><circle cx={14} cy={26} r={3} fill="#2F3E46" /></svg>,
};

const toBlob = (c: HTMLCanvasElement) => new Promise<Blob | null>((r) => c.toBlob((b) => r(b), 'image/png'));

export function DrawScreen({ onHome, onGallery, editId }: { onHome: () => void; onGallery: () => void; editId?: string }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const strokes = useRef<Stroke[]>([]);
  const base = useRef<HTMLImageElement | null>(null);
  const live = useRef<{ id: number; s: Stroke } | null>(null);
  const dirty = useRef(false);
  const docId = useRef<string>(newId());
  const [land, setLand] = useState(() => typeof window === 'undefined' || window.innerWidth >= window.innerHeight);
  const [rev, setRev] = useState(0); // povečaj, ko se osnova ali usmerjenost spremeni: platno se nariše znova
  const [color, setColor] = useState(COLORS[0]);
  const [size, setSize] = useState(1);
  const [erase, setErase] = useState(false);
  const [palette, setPalette] = useState(false);
  const [canUndo, setCanUndo] = useState(false);
  const [idea, setIdea] = useState(() => pickIdea(-1));
  const [toast, setToast] = useState<string | null>(null);
  const tool = useRef({ color, size, erase });
  tool.current = { color, size, erase };
  const busy = useRef(false);

  const ctx = () => cv.current!.getContext('2d')!;
  const redraw = useCallback(() => { redrawAll(ctx(), strokes.current, base.current); setCanUndo(strokes.current.length > 0); }, []);

  // začetek: bel list ali nadaljevanje stare risbe
  useEffect(() => {
    if (!editId) return;
    let dead = false;
    getDrawing(editId).then((d) => {
      if (!d || dead) return;
      const url = URL.createObjectURL(d.blob);
      const img = new Image();
      img.onload = () => {
        if (dead) return;
        base.current = img; docId.current = d.id;
        setLand(img.naturalWidth >= img.naturalHeight);
        setRev((r) => r + 1);
        URL.revokeObjectURL(url);
      };
      img.src = url;
    });
    return () => { dead = true; };
  }, [editId]);
  // sprememba velikosti platna ga izbriše, zato ga po vsaki spremembi narišemo znova
  useEffect(() => { redraw(); }, [land, rev, redraw]);

  const flash = (t: string) => { setToast(t); window.setTimeout(() => setToast(null), 1500); };

  const pos = (e: { clientX: number; clientY: number }) => {
    const r = cv.current!.getBoundingClientRect();
    const c = cv.current!;
    return [(e.clientX - r.left) * (c.width / r.width), (e.clientY - r.top) * (c.height / r.height)] as const;
  };

  const down = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (live.current) return; // drugi prst (npr. dlan) ne risa
    e.preventDefault();
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ni podprto */ }
    const t = tool.current;
    const [x, y] = pos(e);
    const s: Stroke = { c: t.erase ? '#FFFFFF' : t.color, w: t.erase ? SIZES[t.size] * 1.8 : SIZES[t.size], pts: [x, y] };
    live.current = { id: e.pointerId, s };
    paintStroke(ctx(), s);
  };
  const move = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const l = live.current;
    if (!l || l.id !== e.pointerId) return;
    const evs = (e.nativeEvent as PointerEvent).getCoalescedEvents?.() ?? [];
    const list = evs.length ? evs : [e.nativeEvent as PointerEvent];
    const c = ctx();
    for (const ev of list) {
      const [x, y] = pos(ev);
      const p = l.s.pts, n = p.length;
      if (Math.abs(x - p[n - 2]) + Math.abs(y - p[n - 1]) < 1.5) continue;
      // med risanjem ravni odsek (hitro); ob koncu poteza se vse nariše gladko
      c.strokeStyle = l.s.c; c.lineWidth = l.s.w; c.lineCap = 'round'; c.lineJoin = 'round';
      c.beginPath(); c.moveTo(p[n - 2], p[n - 1]); c.lineTo(x, y); c.stroke();
      p.push(x, y);
    }
  };
  const up = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const l = live.current;
    if (!l || l.id !== e.pointerId) return;
    live.current = null;
    strokes.current.push(l.s);
    dirty.current = true;
    setCanUndo(true);
    redraw(); // čist potez iz gladke krivulje
  };

  const undo = () => {
    if (live.current) return;
    strokes.current.pop();
    dirty.current = true;
    redraw();
  };
  const persist = async (): Promise<'ok' | 'full' | 'fail' | 'empty'> => {
    if (!hasInk(strokes.current) && !base.current) return 'empty';
    if (!hasInk(strokes.current) && !dirty.current) return 'empty';
    const blob = await toBlob(cv.current!);
    if (!blob) return 'fail';
    const r = await putDrawing({ id: docId.current, ts: Date.now(), idea: IDEAS[idea].text, blob });
    if (r === 'ok') dirty.current = false;
    return r;
  };
  const save = async () => {
    if (busy.current) return;
    busy.current = true;
    const r = await persist();
    busy.current = false;
    flash(r === 'ok' ? 'SHRANJENO!' : r === 'full' ? 'GALERIJA JE POLNA' : r === 'empty' ? 'NAJPREJ NARIŠI' : 'NI ŠLO SHRANITI');
  };
  const fresh = async () => {
    if (busy.current) return;
    busy.current = true;
    if (dirty.current) await persist(); // nič ne izgine: stara risba gre v galerijo
    busy.current = false;
    strokes.current = []; base.current = null; docId.current = newId(); dirty.current = false;
    setIdea((i) => pickIdea(i));
    redraw();
  };
  const leave = async (next: () => void) => {
    if (busy.current) return;
    busy.current = true;
    if (dirty.current && hasInk(strokes.current)) await persist();
    busy.current = false;
    next();
  };

  const pickColor = (c: string) => { setColor(c); setErase(false); setPalette(false); };
  const cur = IDEAS[idea];

  return (
    <div className="screen draw">
      <div className="draw-top">
        <button className="idea" onClick={() => setIdea((i) => pickIdea(i))} aria-label={`NARIŠI ${cur.text}! DOTAKNI SE ZA NOVO IDEJO`}>
          {cur.art && <span className="idea-art"><Art id={cur.art} /></span>}
          <span className="idea-text"><small>NARIŠI</small><b>{cur.text}!</b></span>
          <span className="idea-dice">{I.dice}</span>
        </button>
        <button className="tool gal" onClick={() => leave(onGallery)} aria-label="MOJE RISBE">{I.gallery}<span>RISBE</span></button>
      </div>
      <div className="draw-stage">
        <div className="paper" data-o={land ? 'l' : 'p'}>
          <canvas ref={cv} width={paperSize(land).w} height={paperSize(land).h} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} aria-label="LIST ZA RISANJE" />
          {toast && <div className="draw-toast" role="status"><div className="draw-toast-pik"><Svg vb="0 0 200 200"><Pik pose="happy" /></Svg></div>{toast}</div>}
        </div>
      </div>
      <div className="draw-tools">
        <button className="tool tcol" onClick={() => setPalette(true)} aria-label="BARVA" style={{ ['--sw' as string]: color }}>
          <span className="swatch-dot" />{I.palette}<span>BARVA</span>
        </button>
        <button className="tool tsize" onClick={() => setSize((s) => (s + 1) % SIZES.length)} aria-label={`DEBELINA: ${SIZE_NAMES[size]}`}>
          <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><circle cx={20} cy={20} r={[4, 8, 14][size]} fill="#fff" /></svg><span>{SIZE_NAMES[size]}</span>
        </button>
        <button className={`tool terase ${erase ? 'on' : ''}`} onClick={() => setErase((v) => !v)} aria-pressed={erase} aria-label="GUMA">{I.eraser}<span>GUMA</span></button>
        <button className="tool tundo" onClick={undo} disabled={!canUndo} aria-label="NAZAJ">{I.undo}<span>NAZAJ</span></button>
        <button className="tool tnew" onClick={fresh} aria-label="NOV LIST">{I.fresh}<span>NOV LIST</span></button>
        <button className="tool tsave" onClick={save} aria-label="SHRANI">{I.save}<span>SHRANI</span></button>
      </div>
      {palette && (
        <div className="palette-wrap" onClick={() => setPalette(false)} role="dialog" aria-label="IZBERI BARVO">
          <div className="palette" onClick={(e) => e.stopPropagation()}>
            {COLORS.map((c, i) => (
              <button key={c} className={`pcol ${c === color && !erase ? 'on' : ''}`} style={{ background: c }} onClick={() => pickColor(c)} aria-label={COLOR_NAMES[i]} aria-pressed={c === color && !erase}>
                {c === color && !erase && <svg viewBox="0 0 24 24" width={36} height={36} aria-hidden="true"><path d="M5 12.5 L10 17.5 L19 7" fill="none" stroke="#fff" strokeWidth={3.6} strokeLinecap="round" strokeLinejoin="round" /></svg>}
              </button>
            ))}
          </div>
        </div>
      )}
      <HomeButton onHome={() => leave(onHome)} />
    </div>
  );
}

export function GalleryScreen({ onHome, onDraw, onEdit }: { onHome: () => void; onDraw: () => void; onEdit: (id: string) => void }) {
  const [items, setItems] = useState<(Drawing & { url: string })[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [confirm, setConfirm] = useState(false);
  const urls = useRef<string[]>([]);

  const load = useCallback(async () => {
    const list = await listDrawings();
    urls.current.forEach((u) => URL.revokeObjectURL(u));
    const withUrl = list.map((d) => ({ ...d, url: URL.createObjectURL(d.blob) }));
    urls.current = withUrl.map((d) => d.url);
    setItems(withUrl);
  }, []);
  useEffect(() => { load(); return () => { urls.current.forEach((u) => URL.revokeObjectURL(u)); }; }, [load]);

  const sel = items?.find((d) => d.id === open);
  if (sel) {
    return (
      <div className="screen gallery view">
        <div className="band"><div className="band-title">MOJA RISBA</div></div>
        <div className="gal-big"><img src={sel.url} alt={`RISBA: ${sel.idea}`} /></div>
        <div className="gal-actions">
          <button className="tool gok" onClick={() => onEdit(sel.id)}>{I.undo}<span>NADALJUJ</span></button>
          <button className="tool gback" onClick={() => { setOpen(null); setConfirm(false); }}>{I.gallery}<span>RISBE</span></button>
          {!confirm
            ? <button className="tool gdel" onClick={() => setConfirm(true)}>IZBRIŠI</button>
            : <>
                <button className="tool gdel yes" onClick={async () => { await removeDrawing(sel.id); setConfirm(false); setOpen(null); load(); }}>DA, IZBRIŠI</button>
                <button className="tool gno" onClick={() => setConfirm(false)}>NE</button>
              </>}
        </div>
        <HomeButton onHome={onHome} />
      </div>
    );
  }
  return (
    <div className="screen gallery">
      <div className="band"><div className="band-title">MOJE RISBE</div></div>
      <div className="gal-body">
        {items && items.length === 0 && (
          <div className="gal-empty"><div className="gal-pik"><Svg vb="0 0 200 200"><Pik pose="think" /></Svg></div><div className="soon-text">ŠE NI RISB</div></div>
        )}
        {items && items.length > 0 && (
          <div className="gal-grid">
            {items.map((d) => (
              <button key={d.id} className="gal-item" onClick={() => setOpen(d.id)} aria-label={`RISBA: ${d.idea}`}><img src={d.url} alt="" /></button>
            ))}
          </div>
        )}
        <button className="play alt gal-new" onClick={onDraw}>RISAJ</button>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

export async function deleteAllDrawings() { await clearDrawings(); }
