import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { HomeButton, LevelButton } from './common';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { Art } from '../art/art';
import { STROKES, glyphDots, hasCaron, pathD, type Dot } from '../data/glyphs';
import { WTABS, itemsOf, type WItem, type WTab } from '../data/writeItems';
import type { Level } from '../data/questions';
import { RULES, emptyTrace, lift, strokeShare, touchDot, verdict, type Trace } from '../logic/trace';
import type { Saved } from '../logic/store';

const VB_N = '-24 -24 148 192';
const VB_T = '-24 -76 148 244';

/** Majhna upodobitev črke (za izbiro). */
function Mini({ ch }: { ch: string }) {
  return (
    <svg viewBox={hasCaron(ch) ? VB_T : VB_N} aria-hidden="true">
      {(STROKES[ch] ?? []).map((s, i) => <path key={i} d={pathD(s)} fill="none" stroke="currentColor" strokeWidth={22} strokeLinecap="round" strokeLinejoin="round" />)}
    </svg>
  );
}

const TICK = <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#4F9D69" /><path d="M6.5 12.5 L10.5 16.5 L17.5 8" fill="none" stroke="#fff" strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round" /></svg>;

export function WritePick({ tab, setTab, saved, setSaved, onPick, onHome }: { tab: WTab; setTab: (t: WTab) => void; saved: Saved; setSaved: (s: Saved) => void; onPick: (tab: WTab, idx: number) => void; onHome: () => void }) {
  const items = itemsOf(tab);
  const done = new Set(saved.written);
  return (
    <div className="screen wpick">
      <div className="band"><div className="band-title">PIŠI</div></div>
      <div className="wp-tabs" role="group" aria-label="KAJ BOŠ PISAL">
        {WTABS.map((t) => <button key={t.id} className={`wp-tab ${t.id === tab ? 'on' : ''}`} aria-pressed={t.id === tab} onClick={() => setTab(t.id)}>{t.name}</button>)}
      </div>
      <div className="wp-scroll">
      <div className="wp-grid" data-tab={tab}>
        {items.map((it, i) => (
          <button key={it.key} className={`wp-item ${done.has(it.key) ? 'done' : ''}`} onClick={() => onPick(tab, i)} aria-label={`PIŠI ${it.say}`}>
            {tab === 'i'
              ? <><span className="wp-face">{it.art && <Art id={it.art} />}</span><span className="wp-name">{it.label}</span></>
              : <span className="wp-glyph"><Mini ch={it.letters[0]} /></span>}
            {done.has(it.key) && <span className="wp-tick">{TICK}</span>}
          </button>
        ))}
      </div>
      </div>
      <LevelButton level={saved.level} onChange={(level) => setSaved({ ...saved, level })} />
      <HomeButton onHome={onHome} />
    </div>
  );
}

const I = {
  show: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M13 7 L33 20 L13 33Z" fill="#fff" /></svg>,
  again: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><path d="M31 20 A11 11 0 1 1 25 10 M25 4 V12 H33" fill="none" stroke="#fff" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>,
  all: <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden="true"><rect x={6} y={6} width={12} height={12} rx={3} fill="#fff" /><rect x={22} y={6} width={12} height={12} rx={3} fill="#fff" /><rect x={6} y={22} width={12} height={12} rx={3} fill="#fff" /><rect x={22} y={22} width={12} height={12} rx={3} fill="#fff" /></svg>,
  next: <svg viewBox="0 0 40 40" width={38} height={38} aria-hidden="true"><path d="M8 20 H30 M21 9 L32 20 L21 31" fill="none" stroke="#fff" strokeWidth={5.5} strokeLinecap="round" strokeLinejoin="round" /></svg>,
};

const PRAISE = ['BRAVO!', 'ODLIČNO!', 'SUPER!', 'TAKO JE!', 'LEPO SI NAPISAL!'];

/** Deska za eno črko: vodilo, pikice, številke začetkov; prst riše sled. */
function Board({ ch, level, calm, demoTick, onDone }: { ch: string; level: Level; calm: boolean; demoTick: number; onDone: () => void }) {
  const svg = useRef<SVGSVGElement>(null);
  const strokes = STROKES[ch];
  const dots = useMemo<Dot[]>(() => glyphDots(ch), [ch]);
  const byStroke = useMemo(() => strokes.map((_, s) => dots.filter((d) => d.s === s)), [strokes, dots]);
  const tr = useRef<Trace>(emptyTrace(dots.length));
  const [covered, setCovered] = useState<boolean[]>(() => tr.current.covered.slice());
  const [ink, setInk] = useState<string[]>([]);
  const [live, setLive] = useState('');
  const [done, setDone] = useState(false);
  const [hint, setHint] = useState<string | null>(null);
  const [demo, setDemo] = useState<{ s: number; k: number } | null>(null);
  const [flash, setFlash] = useState(false);
  const cur = useRef<{ id: number; pts: number[] } | null>(null);
  const [praise] = useState(() => PRAISE[Math.floor(Math.random() * PRAISE.length)]);

  const clear = useCallback(() => {
    tr.current = emptyTrace(dots.length);
    setCovered(tr.current.covered.slice()); setInk([]); setLive(''); cur.current = null;
  }, [dots.length]);

  // pokaži: vodilo se odrisuje po vrsti potez za potezom
  useEffect(() => {
    if (!demoTick || done) return;
    clear();
    if (calm) { setFlash(true); const t = window.setTimeout(() => setFlash(false), 1500); return () => window.clearTimeout(t); }
    setDemo({ s: 0, k: 0 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [demoTick]);
  useEffect(() => {
    if (!demo) return;
    const sd = byStroke[demo.s];
    const end = demo.k >= sd.length - 1;
    const t = window.setTimeout(() => {
      if (!end) setDemo({ s: demo.s, k: demo.k + 1 });
      else if (demo.s + 1 < byStroke.length) setDemo({ s: demo.s + 1, k: 0 });
      else setDemo(null);
    }, end ? 380 : 36);
    return () => window.clearTimeout(t);
  }, [demo, byStroke]);

  const pos = (e: { clientX: number; clientY: number }): [number, number] | null => {
    const el = svg.current; const m = el?.getScreenCTM();
    if (!el || !m) return null;
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    return [p.x, p.y];
  };
  const feed = (x: number, y: number) => { if (touchDot(dots, tr.current, x, y, level)) setCovered(tr.current.covered.slice()); };
  const down = (e: React.PointerEvent<SVGSVGElement>) => {
    if (done || demo || flash || cur.current) return;
    const p = pos(e); if (!p) return;
    e.preventDefault();
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ni podprto */ }
    cur.current = { id: e.pointerId, pts: [p[0], p[1]] };
    lift(tr.current);
    feed(p[0], p[1]);
    setLive(`M${p[0].toFixed(1)} ${p[1].toFixed(1)} L${p[0].toFixed(1)} ${p[1].toFixed(1)}`);
  };
  const move = (e: React.PointerEvent<SVGSVGElement>) => {
    const c = cur.current;
    if (!c || c.id !== e.pointerId) return;
    const evs = (e.nativeEvent as PointerEvent).getCoalescedEvents?.() ?? [];
    for (const ev of evs.length ? evs : [e.nativeEvent as PointerEvent]) {
      const p = pos(ev); if (!p) continue;
      const n = c.pts.length, lx = c.pts[n - 2], ly = c.pts[n - 1];
      const dist = Math.hypot(p[0] - lx, p[1] - ly);
      if (dist < 1.2) continue;
      const steps = Math.ceil(dist / 4); // vmesne točke: hiter prst ne preskoči pikic
      for (let i = 1; i <= steps; i++) feed(lx + ((p[0] - lx) * i) / steps, ly + ((p[1] - ly) * i) / steps);
      c.pts.push(p[0], p[1]);
    }
    setLive(c.pts.reduce((d, v, i) => (i % 2 ? d + ` ${v.toFixed(1)}` : d + `${i ? 'L' : 'M'}${v.toFixed(1)}`), ''));
  };
  const up = (e: React.PointerEvent<SVGSVGElement>) => {
    const c = cur.current;
    if (!c || c.id !== e.pointerId) return;
    cur.current = null;
    const d = c.pts.reduce((a, v, i) => (i % 2 ? a + ` ${v.toFixed(1)}` : a + `${i ? 'L' : 'M'}${v.toFixed(1)}`), '');
    setInk((s) => [...s, d]); setLive('');
    const v = verdict(dots, tr.current, level);
    if (v === 'done') { setDone(true); onDone(); }
    else if (v === 'messy') {
      setHint('POČASI PO PIKICAH');
      window.setTimeout(() => { setHint(null); clear(); }, 1400);
    }
  };

  const share = strokeShare(dots, covered, RULES[level].tol);
  const showBand = level === 1 || done || flash;
  const showDots = level <= 2;
  const demoPaths = demo ? byStroke.map((sd, s) => (s < demo.s ? sd : s === demo.s ? sd.slice(0, demo.k + 1) : [])).filter((p) => p.length > 1) : [];
  const head = demo ? byStroke[demo.s][demo.k] : null;

  return (
    <div className={`wr-board ${done ? 'is-done' : ''}`}>
      <svg ref={svg} className="wr-svg" viewBox={hasCaron(ch) ? VB_T : VB_N} role="img" aria-label={`PIŠI ${ch} PO PIKICAH`}
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
        {showBand && strokes.map((s, i) => <path key={`b${i}`} d={pathD(s)} className={`wr-band ${done ? 'ok' : ''} ${flash ? 'flash' : ''}`} />)}
        {level === 3 && !done && <g className="wr-ref" transform="translate(-14 -14) scale(.32)">{strokes.map((s, i) => <path key={i} d={pathD(s)} fill="none" stroke="#B8A98A" strokeWidth={14} strokeLinecap="round" strokeLinejoin="round" />)}</g>}
        {ink.map((d, i) => <path key={i} d={d} className="wr-ink" />)}
        {live && <path d={live} className="wr-ink" />}
        {showDots && dots.map((d, i) => <circle key={i} data-s={d.s} cx={d.x} cy={d.y} r={covered[i] ? 4.6 : 3.4} className={`wr-dot ${covered[i] ? 'on' : ''}`} />)}
        {!done && strokes.map((_, i) => {
          if (share[i] >= RULES[level].strokeNeed) return null;
          const first = byStroke[i];
          const a = first[0], b = first[Math.min(2, first.length - 1)];
          const dx = b.x - a.x, dy = b.y - a.y, l = Math.hypot(dx, dy) || 1, ux = dx / l, uy = dy / l;
          const ax = b.x + ux * 4, ay = b.y + uy * 4;
          return (
            <g key={`m${i}`} className="wr-start">
              {level <= 2 && <path d={`M${ax + ux * 9} ${ay + uy * 9} L${ax - ux * 4 - uy * 8} ${ay - uy * 4 + ux * 8} L${ax - ux * 4 + uy * 8} ${ay - uy * 4 - ux * 8}Z`} className="wr-arrow" />}
              <circle cx={a.x} cy={a.y} r={11} className="wr-mark" />
              <text x={a.x} y={a.y + 5.2} textAnchor="middle" className="wr-num">{i + 1}</text>
            </g>
          );
        })}
        {demoPaths.map((p, i) => <path key={`d${i}`} d={pathD(p.map((d) => [d.x, d.y] as [number, number]))} className="wr-demo" />)}
        {head && <circle cx={head.x} cy={head.y} r={9} className="wr-head" />}
      </svg>
      {hint && <div className="wr-toast retry" role="status">{hint}</div>}
      {done && <div className="wr-toast" role="status"><div className="draw-toast-pik"><Svg vb="0 0 200 200"><Pik pose="happy" /></Svg></div>{praise}</div>}
    </div>
  );
}

export function TraceScreen({ tab, start, saved, setSaved, onAll, onHome }: { tab: WTab; start: number; saved: Saved; setSaved: (s: Saved) => void; onAll: () => void; onHome: () => void }) {
  const items = itemsOf(tab);
  const [idx, setIdx] = useState(Math.min(Math.max(start, 0), items.length - 1));
  const [pos, setPos] = useState(0);
  const [done, setDone] = useState(false);
  const [rev, setRev] = useState(0);
  const [demoTick, setDemoTick] = useState(0);
  const item: WItem = items[idx];
  const ch = item.letters[pos];
  const word = item.letters.length > 1;

  const onDone = () => {
    setDone(true);
    if (pos === item.letters.length - 1 && !saved.written.includes(item.key)) setSaved({ ...saved, written: [...saved.written, item.key] });
  };
  const reset = () => { setDone(false); setRev((r) => r + 1); };
  const next = () => {
    if (!done) return;
    setDone(false); setRev((r) => r + 1); setDemoTick(0);
    if (pos < item.letters.length - 1) setPos(pos + 1);
    else if (idx < items.length - 1) { setIdx(idx + 1); setPos(0); }
    else onAll();
  };

  return (
    <div className="screen write">
      <div className="wr-top">
        <div className="wr-title" aria-live="polite">
          {item.art && <span className="wr-art"><Art id={item.art} /></span>}
          <span className="wr-text"><small>PIŠI</small><b>{item.say}</b></span>
        </div>
      </div>
      <div className="wr-stage">
        {word && (
          <div className="wr-strip" aria-label={`BESEDA ${item.label}`}>
            {item.letters.map((c, i) => <span key={i} className={`wr-let ${i < pos || (i === pos && done) ? 'done' : i === pos ? 'now' : ''}`}>{c}</span>)}
          </div>
        )}
        <Board key={`${idx}-${pos}-${rev}`} ch={ch} level={saved.level} calm={saved.settings.calm} demoTick={demoTick} onDone={onDone} />
      </div>
      <div className="wr-tools">
        <button className="tool tshow" onClick={() => !done && setDemoTick((t) => t + 1)} aria-label="POKAŽI, KAKO SE PIŠE">{I.show}<span>POKAŽI</span></button>
        <button className="tool tagain" onClick={reset} aria-label="PONOVI">{I.again}<span>PONOVI</span></button>
        <LevelButton variant="tool" level={saved.level} onChange={(level) => { setSaved({ ...saved, level }); setDone(false); setRev((r) => r + 1); }} />
        <button className="tool tall" onClick={onAll} aria-label="VSE">{I.all}<span>VSE</span></button>
        <button className="tool tnext" onClick={next} disabled={!done} aria-label="NAPREJ">{I.next}<span>NAPREJ</span></button>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}
