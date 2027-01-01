import { useCallback, useEffect, useRef, useState } from 'react';
import { HomeButton } from './common';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { Art } from '../art/art';
import { IDEAS, IDEA_GROUPS, traceArt, type IdeaGroup } from '../data/ideas';
import { outline } from '../logic/outline';
import { copies, drawStamp, isPart, isStamp, minStep, paintPoint, paintStroke, redrawAll, wholeLive, type Brush, type Mirror, type Stroke } from '../logic/paint';
import { isDark, isSheet, paintSheet, SHEETS, type Sheet } from '../logic/sheets';
import { emitGallery, getDrawing, listDrawings, newId, onGallery as onGalleryChange, openDoc, putDrawing, removeDrawing, type Drawing } from '../logic/gallery';

/** Platno ima stalno velikost (ležeče 1024 × 768 ali pokončno 768 × 1024, izbrano ob začetku risbe); na zaslonu se samo poveča ali pomanjša. */
export const LONG_SIDE = 1024, SHORT_SIDE = 768;
export const paperSize = (land: boolean) => (land ? { w: LONG_SIDE, h: SHORT_SIDE } : { w: SHORT_SIDE, h: LONG_SIDE });
export const COLORS = ['#E8574A', '#F29E4C', '#FFD166', '#4F9D69', '#5BA8D9', '#9B7EDE', '#F28AAE', '#8A5A32', '#2F3E46',
  '#A9DDF5', '#2B4C9B', '#2BB5A6', '#A4D65E', '#F6CFA8', '#9AA5AB', '#FFFFFF', '#2F6B4A', '#D63A8A'];
const COLOR_NAMES = ['RDEČA', 'ORANŽNA', 'RUMENA', 'ZELENA', 'MODRA', 'VIJOLIČNA', 'ROŽNATA', 'RJAVA', 'ČRNA', 'SVETLO MODRA', 'TEMNO MODRA', 'TURKIZNA', 'SVETLO ZELENA', 'KOŽNA', 'SIVA', 'BELA', 'TEMNO ZELENA', 'MALINASTA'];
export const SIZES = [7, 16, 34];
const SIZE_NAMES = ['TANKA', 'SREDNJA', 'DEBELA'];

/** Tri strani izbirnika: čopiči (z debelino in zrcalom), nalepke, dodatki. Gumb na koncu obrne stran. */
type Page = 0 | 1 | 2;
const PAGES: { label: string; list: { id: Brush; label: string }[] }[] = [
  { label: 'ČOPIČI', list: [
    { id: 'copic', label: 'ČOPIČ' }, { id: 'voscenka', label: 'VOŠČENKA' }, { id: 'akvarel', label: 'VODENKA' }, { id: 'sijaj', label: 'SIJAJ' },
    { id: 'mavrica', label: 'MAVRICA' }, { id: 'pikice', label: 'PIKICE' }, { id: 'kanta', label: 'KANTA' }] },
  { label: 'NALEPKE', list: [
    { id: 'zvezda', label: 'ZVEZDA' }, { id: 'srce', label: 'SRCE' }, { id: 'cvet', label: 'CVET' }, { id: 'smesko', label: 'SMEŠKO' }, { id: 'snezinka', label: 'SNEŽINKA' }, { id: 'metulj', label: 'METULJ' },
    { id: 'tacka', label: 'TAČKA' }, { id: 'balon', label: 'BALON' }, { id: 'luna', label: 'LUNA' }, { id: 'strela', label: 'STRELA' }, { id: 'sonce', label: 'SONCE' }] },
  { label: 'DODATKI', list: [
    { id: 'oci', label: 'OČI' }, { id: 'oko', label: 'OKO' }, { id: 'usta', label: 'USTA' }, { id: 'rogovi', label: 'ROGOVI' }, { id: 'krila', label: 'KRILA' }, { id: 'maska', label: 'MASKA' },
    { id: 'plasc', label: 'PLAŠČ' }, { id: 'krona', label: 'KRONA' }, { id: 'klobuk', label: 'KLOBUK' }, { id: 'ocala', label: 'OČALA' }, { id: 'brki', label: 'BRKI' }] },
];
const BRUSHES = PAGES.flatMap((p) => p.list);
const pageOf = (b: Brush): Page => (isStamp(b) ? 1 : isPart(b) ? 2 : 0);
const MIRRORS: Record<Mirror, string> = { 1: 'BREZ ZRCALA', 2: 'ZRCALO', 6: 'VZOREC' };
/** Vidnost predloge: 0 = brez, 1 = rahla, 2 = močna. Izbira velja do zaprtja aplikacije. */
type Help = 0 | 1 | 2;
const HELP_NAMES = ['BREZ', 'RAHLA', 'MOČNA'];
let lastHelp: Help = 1;

const pickIdea = (not: number) => { let i = Math.floor(Math.random() * IDEAS.length); if (i === not) i = (i + 1) % IDEAS.length; return i; };

const I = {
  palette: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M20 5 C 9 5 4 13 4 21 C 4 31 12 36 19 35 C 24 34 22 29 26 28 C 31 27 36 27 36 21 C 36 11 29 5 20 5Z" fill="#fff" /><circle cx={13} cy={17} r={3.4} fill="#E8574A" /><circle cx={21} cy={12} r={3.4} fill="#FFD166" /><circle cx={29} cy={17} r={3.4} fill="#4F9D69" /><circle cx={12} cy={26} r={3.4} fill="#5BA8D9" /></svg>,
  eraser: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M8 26 L22 8 Q25 5 28 8 L34 14 Q37 17 34 20 L22 34 H12Z" fill="#fff" /><path d="M16 34 L8 26" stroke="#fff" strokeWidth={3} /><path d="M17 17 L27 27" stroke="#F28AAE" strokeWidth={5} /></svg>,
  undo: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M14 10 L6 18 L14 26 M7 18 H24 Q34 18 34 28" fill="none" stroke="#fff" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>,
  fresh: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M10 4 H24 L32 12 V36 H10Z" fill="#fff" /><path d="M24 4 V12 H32" fill="#DDEEF8" /><path d="M16 24 H26 M21 19 V29" stroke="#5BA8D9" strokeWidth={4} strokeLinecap="round" /></svg>,
  save: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M6 8 Q6 6 8 6 H28 L34 12 V32 Q34 34 32 34 H8 Q6 34 6 32Z" fill="#fff" /><rect x={12} y={6} width={14} height={10} fill="#4F9D69" /><rect x={11} y={22} width={18} height={12} rx={2} fill="#DDEEF8" /></svg>,
  gallery: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><rect x={5} y={7} width={30} height={26} rx={4} fill="#fff" /><path d="M8 30 L16 19 L22 26 L26 21 L32 30Z" fill="#4F9D69" /><circle cx={27} cy={14} r={3.4} fill="#FFD166" /></svg>,
  trace: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M6 32 C 4 14 20 4 27 13" fill="none" stroke="#fff" strokeWidth={4} strokeLinecap="round" strokeDasharray="1 7" /><path d="M14 33 L16 25 L30 11 L36 17 L22 31Z" fill="#fff" /></svg>,
  back: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M11 11 L29 29 M29 11 L11 29" stroke="#fff" strokeWidth={6} strokeLinecap="round" /></svg>,
  dice: <svg viewBox="0 0 40 40" width={26} height={26} aria-hidden="true"><rect x={5} y={5} width={30} height={30} rx={7} fill="#fff" /><circle cx={14} cy={14} r={3} fill="#2F3E46" /><circle cx={26} cy={26} r={3} fill="#2F3E46" /><circle cx={26} cy={14} r={3} fill="#2F3E46" /><circle cx={14} cy={26} r={3} fill="#2F3E46" /></svg>,
};

const toBlob = (c: HTMLCanvasElement) => new Promise<Blob | null>((r) => c.toBlob((b) => r(b), 'image/png'));

/** Sličica čopiča ali štampiljke (štampiljko nariše ista koda kot na list). */
function BrushIcon({ b }: { b: Brush }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current?.getContext('2d');
    if (c && (isStamp(b) || isPart(b))) { c.clearRect(0, 0, 80, 80); drawStamp(c, b, 40, 40, 68, isPart(b) ? '#FFD166' : '#FFFFFF'); }
  }, [b]);
  if (isStamp(b) || isPart(b)) return <canvas key={b} className="bicon" ref={ref} width={80} height={80} aria-hidden="true" />;
  return (
    <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true">
      {b === 'copic' && <><path d="M17 21 L31 5 Q36 4 35 9 L21 24Z" fill="#FFD166" /><path d="M16 21 Q9 22 9 29 Q8 34 4 35 Q18 38 21 25Z" fill="#fff" /></>}
      {b === 'voscenka' && <><path d="M12 22 L26 8 L33 15 L19 29Z" fill="#fff" /><path d="M12 22 L19 29 L9 32Z" fill="#FFD166" /><path d="M5 36 L10 34 L14 37 L19 34 L24 37 L30 34" fill="none" stroke="#fff" strokeWidth={2.6} strokeDasharray="3 2" /></>}
      {b === 'akvarel' && <><circle cx={15} cy={16} r={11} fill="#fff" opacity={0.55} /><circle cx={25} cy={18} r={11} fill="#FFD166" opacity={0.6} /><circle cx={19} cy={26} r={11} fill="#7ED492" opacity={0.6} /></>}
      {b === 'sijaj' && <><path d="M8 30 Q14 6 21 20 T34 10" fill="none" stroke="#FFF3A8" strokeWidth={12} strokeLinecap="round" opacity={0.45} /><path d="M8 30 Q14 6 21 20 T34 10" fill="none" stroke="#fff" strokeWidth={4.5} strokeLinecap="round" /></>}
      {b === 'mavrica' && ['#E8574A', '#FFD166', '#7ED492', '#fff'].map((c, i) => <path key={c} d={`M${4 + i * 4} 31 A${16 - i * 4} ${16 - i * 4} 0 0 1 ${36 - i * 4} 31`} fill="none" stroke={c} strokeWidth={4.2} />)}
      {b === 'pikice' && [[12, 10, 4], [24, 8, 3], [31, 17, 4], [19, 19, 5], [8, 23, 3], [28, 29, 5], [15, 32, 4]].map(([x, y, r]) => <circle key={x} cx={x} cy={y} r={r} fill="#fff" />)}
      {b === 'kanta' && <><path d="M8 18 L20 6 L33 19 L20 32 Q17 34 14 31 L8 25 Q5 21 8 18Z" fill="#fff" /><path d="M8 19 H33 L20 32 Q17 34 14 31 L8 25Z" fill="#FFD166" /><path d="M35 24 Q39 31 35 33 Q31 31 35 24Z" fill="#FFD166" /></>}
    </svg>
  );
}

function MirrorIcon({ m }: { m: Mirror }) {
  return (
    <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true">
      {m === 6 ? [0, 60, 120, 180, 240, 300].map((a) => <ellipse key={a} cx={20} cy={10} rx={4.5} ry={8} fill="#fff" transform={`rotate(${a} 20 20)`} />)
        : <><path d="M17 8 V32 L4 32Z" fill="#fff" /><path d="M23 8 V32 L36 32Z" fill="#fff" opacity={m === 2 ? 1 : 0.4} /><path d="M20 4 V36" stroke="#FFD166" strokeWidth={2.6} strokeDasharray="4 3" /></>}
    </svg>
  );
}
/** Pomanjšan list za izbiro ozadja (nariše ga ista koda kot na list). */
function SheetThumb({ id }: { id: Sheet }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => { const c = ref.current?.getContext('2d'); if (c) paintSheet(c, id, 160, 120); }, [id]);
  return <canvas ref={ref} width={160} height={120} aria-hidden="true" />;
}

export function DrawScreen({ onHome, onGallery, editId }: { onHome: () => void; onGallery: () => void; editId?: string }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const strokes = useRef<Stroke[]>([]);
  const base = useRef<HTMLImageElement | null>(null);
  const live = useRef<{ id: number; s: Stroke; len: number } | null>(null);
  const snap = useRef<HTMLCanvasElement | null>(null); // risba brez poteze, ki pravkar nastaja
  const dirty = useRef(false);
  const docId = useRef<string>(newId());
  const [land, setLand] = useState(() => typeof window === 'undefined' || window.innerWidth >= window.innerHeight);
  const [rev, setRev] = useState(0); // povečaj, ko se osnova ali usmerjenost spremeni: platno se nariše znova
  const [color, setColor] = useState(COLORS[0]);
  const [size, setSize] = useState(1);
  const [erase, setErase] = useState(false);
  const [brush, setBrush] = useState<Brush>('copic');
  const [palette, setPalette] = useState(false);
  const [brushes, setBrushes] = useState<Page | null>(null);
  const [mirror, setMirror] = useState<Mirror>(1);
  const [sheets, setSheets] = useState(false);
  const [sheet, setSheet] = useState<Sheet>('bel');
  const bg = useRef<Sheet>('bel');
  const [picker, setPicker] = useState<IdeaGroup | null>(null);
  const [help, setHelp] = useState<Help>(lastHelp);
  const [lost, setLost] = useState<{ why: 'full' | 'fail'; go: () => void } | null>(null); // risbe ni bilo mogoče shraniti: najprej vprašaj
  const [traced, setTraced] = useState(false); // predloga je na listu šele, ko jo otrok izbere
  const [guide, setGuide] = useState<string | null>(null);
  const source = useRef<HTMLDivElement>(null);
  const [canUndo, setCanUndo] = useState(false);
  const [idea, setIdea] = useState(() => pickIdea(-1));
  const [toast, setToast] = useState<string | null>(null);
  const tool = useRef({ color, size, erase, brush, mirror });
  tool.current = { color, size, erase, brush, mirror };
  const busy = useRef(false);

  const ctx = () => cv.current!.getContext('2d')!;
  const keep = useCallback(() => {
    const c = cv.current!, s = (snap.current ??= document.createElement('canvas'));
    if (s.width !== c.width || s.height !== c.height) { s.width = c.width; s.height = c.height; }
    s.getContext('2d')!.drawImage(c, 0, 0);
  }, []);
  const redraw = useCallback(() => { redrawAll(ctx(), strokes.current, base.current, bg.current); keep(); setCanUndo(strokes.current.length > 0); }, [keep]);

  // risba na listu: oblak je med risanjem ne zamenja; ob odhodu se lahko uskladi
  useEffect(() => { openDoc.id = editId ?? docId.current; return () => { openDoc.id = null; emitGallery('local'); }; }, [editId]);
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
        bg.current = isSheet(d.bg) ? d.bg : 'bel'; setSheet(bg.current);
        const i = IDEAS.findIndex((x) => x.text === d.idea);
        if (i >= 0) { setIdea(i); if (d.help) { setHelp(d.help); setTraced(true); } }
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

  const cur = IDEAS[idea];
  const art = traceArt(cur);
  const showGuide = traced && help > 0 && !!art;
  // predloga: obris sličice, ki je skrito izrisana v `source`
  useEffect(() => {
    setGuide(null);
    const svg = source.current?.querySelector('svg');
    if (!showGuide || !art || !svg) return;
    let dead = false;
    outline(art, svg).then((u) => { if (!dead) setGuide(u); });
    return () => { dead = true; };
  }, [showGuide, art]);

  const flash = (t: string) => { setToast(t); window.setTimeout(() => setToast(null), 1500); };

  const pos = (e: { clientX: number; clientY: number }) => {
    const r = cv.current!.getBoundingClientRect();
    const c = cv.current!;
    return [(e.clientX - r.left) * (c.width / r.width), (e.clientY - r.top) * (c.height / r.height)] as const;
  };

  const commit = (s: Stroke) => { strokes.current.push(s); dirty.current = true; setCanUndo(true); keep(); };
  const down = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (live.current) return; // drugi prst (npr. dlan) ne risa
    e.preventDefault();
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ni podprto */ }
    const t = tool.current;
    const [x, y] = pos(e);
    const s: Stroke = { c: t.erase ? '#FFFFFF' : t.color, w: t.erase ? SIZES[t.size] * 1.8 : SIZES[t.size], pts: [x, y], b: t.erase ? 'copic' : t.brush, m: t.mirror, e: t.erase ? bg.current : undefined };
    paintStroke(ctx(), s);
    if (s.b === 'kanta') { commit(s); return; } // kanta je en dotik
    live.current = { id: e.pointerId, s, len: 0 };
  };
  const move = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const l = live.current;
    if (!l || l.id !== e.pointerId) return;
    const evs = (e.nativeEvent as PointerEvent).getCoalescedEvents?.() ?? [];
    const list = evs.length ? evs : [e.nativeEvent as PointerEvent];
    const c = ctx(), step = minStep(l.s);
    for (const ev of list) {
      const [x, y] = pos(ev);
      const p = l.s.pts, n = p.length;
      if (Math.hypot(x - p[n - 2], y - p[n - 1]) < step) continue;
      if (l.s.b && isPart(l.s.b)) { p[0] = x; p[1] = y; continue; } // dodatek se premika s prstom
      p.push(x, y);
      if (wholeLive(l.s)) continue;
      const at = l.len;
      for (const k of copies({ ...l.s, pts: p.slice(-4) }, c.canvas.width, c.canvas.height)) l.len = paintPoint(c, k, 1, at); // med risanjem ravni odsek (hitro); ob koncu gladka krivulja
    }
    if (wholeLive(l.s)) { c.drawImage(snap.current!, 0, 0); paintStroke(c, l.s); }
  };
  const up = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const l = live.current;
    if (!l || l.id !== e.pointerId) return;
    live.current = null;
    const c = ctx();
    c.drawImage(snap.current!, 0, 0); // čista poteza na nedotaknjeno risbo (brez ponovnega risanja vseh)
    paintStroke(c, l.s);
    commit(l.s);
  };

  const undo = () => {
    if (live.current) return;
    strokes.current.pop();
    dirty.current = true;
    redraw();
  };
  const persist = async (over = false): Promise<'ok' | 'full' | 'fail' | 'empty'> => {
    if (strokes.current.length === 0 && !base.current) return 'empty';
    if (strokes.current.length === 0 && !dirty.current) return 'empty';
    const blob = await toBlob(cv.current!);
    if (!blob) return 'fail';
    const r = await putDrawing({ id: docId.current, ts: Date.now(), idea: cur.text, blob, help: traced ? help : 0, bg: bg.current }, over);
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
  const fresh = async (s: Sheet) => {
    setSheets(false);
    if (busy.current) return;
    busy.current = true;
    const r = dirty.current ? await persist() : 'ok'; // nič ne izgine: stara risba gre v galerijo
    busy.current = false;
    const go = () => { bg.current = s; setSheet(s); blank(); if (!showGuide) setIdea((i) => pickIdea(i)); }; // ob predlogi ostane ista: otrok lahko poskusi znova
    if (r === 'full' || r === 'fail') setLost({ why: r, go }); else go();
  };
  const blank = () => { strokes.current = []; base.current = null; docId.current = openDoc.id = newId(); dirty.current = false; redraw(); };
  /** Izbira predloge: druga slika dobi nov list (prejšnja risba gre v galerijo), ista slika ostane na istem. */
  const choose = async (i: number) => {
    if (busy.current) return;
    setPicker(null);
    if (i !== idea && (strokes.current.length > 0 || base.current)) {
      busy.current = true;
      const r = dirty.current ? await persist() : 'ok';
      busy.current = false;
      if (r === 'full' || r === 'fail') { setLost({ why: r, go: () => { blank(); setIdea(i); setTraced(true); } }); return; }
      blank();
      if (r === 'ok') flash('RISBA JE SHRANJENA');
    }
    setIdea(i); setTraced(true);
  };
  const cycleHelp = () => { const n = ((help + 1) % 3) as Help; lastHelp = n; setHelp(n); if (n) setTraced(true); };
  const leave = async (next: () => void, over = false) => {
    if (busy.current) return;
    busy.current = true;
    const r = dirty.current && strokes.current.length > 0 ? await persist(over) : 'ok';
    busy.current = false;
    if (r === 'full' || r === 'fail') setLost({ why: r, go: next }); else next();
  };

  const pickColor = (c: string) => { setColor(c); setErase(false); setPalette(false); if (brush === 'mavrica') setBrush('copic'); };
  const pickBrush = (b: Brush) => { setBrush(b); setErase(false); setBrushes(null); };
  const brushName = BRUSHES.find((b) => b.id === brush)!.label;

  return (
    <div className="screen draw">
      <div className="draw-top">
        <button className="idea" onClick={() => setPicker(cur.group)} aria-label={`NARIŠI ${cur.text}! DOTAKNI SE ZA IZBIRO PREDLOGE`}>
          {cur.art && <span className="idea-art"><Art id={cur.art} /></span>}
          <span className={`idea-text ${cur.text.split(' ').some((x) => x.length > 6) ? 'long' : ''}`}><small>NARIŠI</small><b>{cur.text}!</b></span>
          <span className="idea-dice">{I.trace}</span>
        </button>
        <button className="tool gal" onClick={() => leave(onGallery, true)} aria-label="MOJE RISBE">{I.gallery}<span>RISBE</span></button>
      </div>
      <div className="draw-stage">
        <div className="paper" data-o={land ? 'l' : 'p'}>
          {mirror > 1 && <svg className="axis" data-dark={isDark(sheet)} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{mirror === 2 ? <path d="M50 0 V100" /> : <path d="M50 0 V100 M0 50 H100" />}</svg>}
          {guide && <img className="guide" data-dark={isDark(sheet)} data-help={help} src={guide} alt="" draggable={false} />}
          <canvas ref={cv} width={paperSize(land).w} height={paperSize(land).h} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} aria-label="LIST ZA RISANJE" />
          {toast && <div className="draw-toast" role="status"><div className="draw-toast-pik"><Svg vb="0 0 200 200"><Pik pose="happy" /></Svg></div>{toast}</div>}
        </div>
      </div>
      <div className="draw-tools">
        <button className="tool tcol" onClick={() => setPalette(true)} aria-label="BARVA" style={{ ['--sw' as string]: color }}>
          <span className="swatch-dot" />{I.palette}<span>BARVA</span>
        </button>
        <button className="tool tbrush" onClick={() => setBrushes(pageOf(brush))} aria-label={`ČOPIČ: ${brushName}, ${SIZE_NAMES[size]}`}><BrushIcon b={brush} /><span>{brushName}</span></button>
        <button className={`tool terase ${erase ? 'on' : ''}`} onClick={() => setErase((v) => !v)} aria-pressed={erase} aria-label="GUMA">{I.eraser}<span>GUMA</span></button>
        <button className="tool tundo" onClick={undo} disabled={!canUndo} aria-label="NAZAJ">{I.undo}<span>NAZAJ</span></button>
        <button className="tool tnew" onClick={() => setSheets(true)} aria-label="NOV LIST">{I.fresh}<span>NOV LIST</span></button>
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
      {brushes !== null && (
        <div className="palette-wrap" onClick={() => setBrushes(null)} role="dialog" aria-label={`IZBERI: ${PAGES[brushes].label}`}>
          <div className="palette brushes" onClick={(e) => e.stopPropagation()}>
            {brushes === 0 && SIZES.map((_, i) => (
              <button key={i} className={`tool bsize ${i === size ? 'on' : ''}`} onClick={() => { setSize(i); setBrushes(null); }} aria-pressed={i === size}>
                <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><circle cx={20} cy={20} r={[4, 8, 14][i]} fill="#fff" /></svg><span>{SIZE_NAMES[i]}</span>
              </button>
            ))}
            {PAGES[brushes].list.map((b) => (
              <button key={b.id} className={`tool bkind ${b.id === brush && !erase ? 'on' : ''}`} data-b={b.id} onClick={() => pickBrush(b.id)} aria-pressed={b.id === brush && !erase}><BrushIcon b={b.id} /><span>{b.label}</span></button>
            ))}
            {brushes === 0 && <button className={`tool bmirror ${mirror > 1 ? 'on' : ''}`} data-m={mirror} onClick={() => setMirror(mirror === 1 ? 2 : mirror === 2 ? 6 : 1)} aria-pressed={mirror > 1}><MirrorIcon m={mirror} /><span>{MIRRORS[mirror]}</span></button>}
            <button className="tool bpage" onClick={() => setBrushes(((brushes + 1) % 3) as Page)}><BrushIcon b={(['zvezda', 'oci', 'copic'] as const)[brushes]} /><span>{PAGES[(brushes + 1) % 3].label}</span></button>
          </div>
        </div>
      )}
      {sheets && (
        <div className="palette-wrap" onClick={() => setSheets(false)} role="dialog" aria-label="IZBERI NOV LIST">
          <div className="palette sheets" onClick={(e) => e.stopPropagation()}>
            {SHEETS.map((s) => <button key={s.id} className="psheet" data-s={s.id} onClick={() => fresh(s.id)}><SheetThumb id={s.id} /><span>{s.label}</span></button>)}
          </div>
        </div>
      )}
      {picker && (
        <div className="palette-wrap picker" role="dialog" aria-label="IZBERI, KAJ BOŠ NARISAL">
          <div className="pick-side">
            {IDEA_GROUPS.map((x) => (
              <button key={x.id} className={`tool ptab ${x.id === picker ? 'on' : ''}`} onClick={() => setPicker(x.id)} aria-pressed={x.id === picker}><span className="ptab-art"><Art id={x.art} /></span><span>{x.label}</span></button>
            ))}
            <button className="tool phelp" data-help={help} onClick={cycleHelp} aria-label={`POMOČ S ČRTAMI: ${HELP_NAMES[help]}`}>{I.trace}<span>POMOČ:<br />{HELP_NAMES[help]}</span></button>
            <button className="tool pclose" onClick={() => setPicker(null)}>{I.back}<span>ZAPRI</span></button>
          </div>
          <div className="pick-list" key={picker}>
            <button className="pidea prand" onClick={() => { const own = IDEAS.flatMap((x, i) => (x.group === picker && i !== idea ? [i] : [])); choose(own[Math.floor(Math.random() * own.length)]); }}><span className="pidea-art"><svg viewBox="0 0 40 40" aria-hidden="true"><rect x={5} y={5} width={30} height={30} rx={7} fill="#fff" />{[[14, 14], [26, 26], [26, 14], [14, 26], [20, 20]].map(([x, y]) => <circle key={x * 40 + y} cx={x} cy={y} r={2.8} fill="#7658BC" />)}</svg></span><span className="pidea-text">PRESENETI ME</span></button>
            {IDEAS.map((x, i) => x.group === picker && (
              <button key={x.text} className={`pidea ${i === idea ? 'on' : ''}`} onClick={() => choose(i)} aria-label={x.text}>
                <span className="pidea-art">{x.art ? <Art id={x.art} /> : <Svg vb="0 0 200 200"><Pik pose="think" /></Svg>}</span><span className="pidea-text">{x.text}</span>
              </button>
            ))}
          </div>
        </div>
      )}
      {lost && (
        <div className="palette-wrap" role="alertdialog" aria-label="RISBA NI SHRANJENA">
          <div className="lost">
            <div className="lost-title">{lost.why === 'full' ? 'GALERIJA JE POLNA!' : 'NI ŠLO SHRANITI!'}</div>
            <div className="lost-text">{lost.why === 'full' ? 'TA RISBA ŠE NI SHRANJENA. V GALERIJI IZBRIŠI KAKŠNO STARO RISBO.' : 'TA RISBA ŠE NI SHRANJENA.'}</div>
            <button className="tool lkeep" onClick={() => setLost(null)}>NAZAJ NA RISBO</button>
            {lost.why === 'full' && <button className="tool lgal" onClick={() => { setLost(null); leave(onGallery, true); }}>POJDI V GALERIJO</button>}
            <button className="tool ldrop" onClick={() => { const { go } = lost; setLost(null); go(); }}>ZAVRZI RISBO</button>
          </div>
        </div>
      )}
      <div className="guide-src" ref={source} aria-hidden="true">{showGuide && art && <Art id={art} />}</div>
      <HomeButton onHome={() => leave(onHome)} />
    </div>
  );
}

/** Koliko risb se nariše naenkrat (nekaj sto velikih slik bi napolnilo pomnilnik tablice). */
const PAGE = 24;
export function GalleryScreen({ onHome, onDraw, onEdit }: { onHome: () => void; onDraw: () => void; onEdit: (id: string) => void }) {
  const [items, setItems] = useState<(Drawing & { url: string })[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [shown, setShown] = useState(PAGE);
  const [show, setShow] = useState<'play' | 'stop' | null>(null); // risba čez cel zaslon
  const [dir, setDir] = useState(0);
  const from = useRef<number | null>(null);
  const urls = useRef<string[]>([]);

  const load = useCallback(async () => {
    const list = await listDrawings();
    urls.current.forEach((u) => URL.revokeObjectURL(u));
    const withUrl = list.map((d) => ({ ...d, url: URL.createObjectURL(d.blob) }));
    urls.current = withUrl.map((d) => d.url);
    setItems(withUrl);
  }, []);
  useEffect(() => { load(); const off = onGalleryChange((w) => { if (w === 'cloud') load(); }); return () => { off(); urls.current.forEach((u) => URL.revokeObjectURL(u)); }; }, [load]);

  const at = items?.findIndex((d) => d.id === open) ?? -1;
  const sel = items?.[at], many = (items?.length ?? 0) > 1;
  const step = useCallback((k: number) => {
    if (!items?.length || at < 0) return;
    setDir(k); setConfirm(false); setOpen(items[(at + k + items.length) % items.length].id);
  }, [items, at]);
  // predstavitev: naslednja risba po 4 sekundah
  useEffect(() => { if (show !== 'play' || !many) return; const h = window.setTimeout(() => step(1), 4000); return () => window.clearTimeout(h); }, [show, many, step]);
  const swipe = {
    onPointerDown: (e: React.PointerEvent) => { from.current = e.clientX; },
    onPointerUp: (e: React.PointerEvent) => {
      const d = from.current === null ? 0 : e.clientX - from.current; from.current = null;
      if (Math.abs(d) > 45) { if (many) step(d < 0 ? 1 : -1); } else if (!show) setShow('stop');
    },
    onPointerCancel: () => { from.current = null; },
  };
  const arrow = (k: 1 | -1) => <button className={`tool ${k > 0 ? 'gnext' : 'gprev'}`} disabled={!many} onClick={() => step(k)} aria-label={k > 0 ? 'NASLEDNJA RISBA' : 'PREJŠNJA RISBA'}><svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d={k > 0 ? 'M14 7 L27 20 L14 33' : 'M26 7 L13 20 L26 33'} fill="none" stroke="#fff" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" /></svg></button>;
  const playIcon = (on: boolean) => <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d={on ? 'M10 7 H17 V33 H10Z M23 7 H30 V33 H23Z' : 'M11 6 L33 20 L11 34Z'} fill="#fff" /></svg>;
  if (sel) {
    const pic = <img key={sel.id} className={dir > 0 ? 'from-r' : dir < 0 ? 'from-l' : ''} src={sel.url} alt={`RISBA: ${sel.idea}`} draggable={false} />;
    if (show) {
      return (
        <div className="screen show" role="dialog" aria-label="PREDSTAVITEV RISB">
          <div className="gal-big" {...swipe}>{pic}</div>
          <div className="show-actions">
            {arrow(-1)}
            <button className="tool splay" disabled={!many} onClick={() => setShow(show === 'play' ? 'stop' : 'play')}>{playIcon(show === 'play')}<span>{show === 'play' ? 'USTAVI' : 'PREDVAJAJ'}</span></button>
            {arrow(1)}
            <button className="tool sclose" onClick={() => setShow(null)}>{I.back}<span>ZAPRI</span></button>
          </div>
        </div>
      );
    }
    return (
      <div className="screen gallery view">
        <div className="band"><div className="band-title">RISBA {at + 1} OD {items!.length}</div></div>
        <div className="gal-big" {...swipe}>{pic}</div>
        <div className="gal-actions">
          {confirm
            ? <>
                <button className="tool gdel yes" onClick={async () => { await removeDrawing(sel.id); setConfirm(false); setOpen(null); load(); }}>DA, IZBRIŠI</button>
                <button className="tool gno" onClick={() => setConfirm(false)}>NE</button>
              </>
            : <>
                {arrow(-1)}
                <button className="tool splay" disabled={!many} onClick={() => setShow('play')}>{playIcon(false)}<span>PREDVAJAJ</span></button>
                {arrow(1)}
                <button className="tool gok" onClick={() => onEdit(sel.id)}>{I.trace}<span>NADALJUJ</span></button>
                <button className="tool gback" onClick={() => setOpen(null)}>{I.gallery}<span>RISBE</span></button>
                <button className="tool gdel" onClick={() => setConfirm(true)}>{I.back}<span>IZBRIŠI</span></button>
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
            {items.slice(0, shown).map((d) => (
              <button key={d.id} className="gal-item" onClick={() => { setDir(0); setOpen(d.id); }} aria-label={`RISBA: ${d.idea}`}><img src={d.url} alt="" loading="lazy" decoding="async" /></button>
            ))}
            {items.length > shown && <button className="tool gmore" onClick={() => setShown((n) => n + PAGE)}>POKAŽI VEČ</button>}
          </div>
        )}
        <button className="play alt gal-new" onClick={onDraw}>RISAJ</button>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}
