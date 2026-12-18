import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Svg } from '../art/parts';
import { Pik } from '../art/pik';
import { Art } from '../art/art';
import { Reward, KINDS, type RewardKind } from '../art/rewards';
import { CATS } from '../data/categories';
import { QUESTIONS } from '../data/questions';
import { LIMITS, ROUND_OPTIONS } from '../logic/timer';
import { DEFAULTS, LEVEL_NAMES, today, type Saved, type Settings } from '../logic/store';
import { FAMILY } from '../data/family';
import { HomeButton, PikHero, Stars } from './common';
import { useLock } from './Lock';
import { clearDrawings, countDrawings } from '../logic/gallery';

/* ---------- gozd z nagradami ---------- */
export interface Item { kind: RewardKind; v: number; x: number; y: number }
export const X_MIN = 8, X_MAX = 92, Y_MIN = 58, Y_MAX = 91, FOREST_MAX = 80;

export function parseItems(list: string[]): Item[] {
  const out: Item[] = [];
  for (const s of list) {
    const [k, v, x, y] = s.split('|');
    if ((k === 'gliva' || k === 'cvet' || k === 'ptica') && [v, x, y].every((n) => Number.isFinite(Number(n)))) out.push({ kind: k, v: Number(v), x: Number(x), y: Number(y) });
  }
  return out;
}
export const packItem = (i: Item) => `${i.kind}|${i.v}|${Math.round(i.x)}|${Math.round(i.y)}`;
export const clampPos = (x: number, y: number) => ({ x: Math.min(X_MAX, Math.max(X_MIN, x)), y: Math.min(Y_MAX, Math.max(Y_MIN, y)) });

function Meadow({ items, children, onTap, className = '' }: { items: Item[]; children?: ReactNode; onTap?: (x: number, y: number) => void; className?: string }) {
  const sorted = useMemo(() => [...items].sort((a, b) => a.y - b.y), [items]);
  return (
    <div
      className={`meadow ${onTap ? 'tappable' : ''} ${className}`}
      onClick={onTap ? (e) => {
        const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
        onTap(((e.clientX - r.left) / r.width) * 100, ((e.clientY - r.top) / r.height) * 100);
      } : undefined}
    >
      {sorted.map((it, i) => (
        <span key={i} className="meadow-item" style={{ left: `${it.x}%`, top: `${it.y}%`, zIndex: Math.round(it.y) }}><Reward kind={it.kind} v={it.v} /></span>
      ))}
      {children}
    </div>
  );
}

/* ---------- nagrada po krogu: izberi in postavi ---------- */
export function RewardScreen({ saved, setSaved, onNext, onHome }: { saved: Saved; setSaved: (s: Saved) => void; onNext: () => void; onHome: () => void }) {
  const [step, setStep] = useState<'choose' | 'place' | 'placed'>('choose');
  const [kind, setKind] = useState<RewardKind>('gliva');
  const v = saved.forest.length % 3;
  const [spot] = useState(() => clampPos(20 + Math.random() * 60, 66 + Math.random() * 20));
  const items = useMemo(() => parseItems(saved.forest), [saved.forest]);
  const placed = useRef(false);

  const place = (x: number, y: number) => {
    if (placed.current) return; // hitro večkratno tapkanje postavi samo eno nagrado
    placed.current = true;
    const p = clampPos(x, y);
    setSaved({ ...saved, forest: [...saved.forest, packItem({ kind, v, x: p.x, y: p.y })].slice(-FOREST_MAX) });
    setStep('placed');
  };

  if (step === 'choose') {
    return (
      <div className="screen reward">
        <div className="band"><div className="band-title">IZBERI NAGRADO</div></div>
        <div className="reward-opts">
          {KINDS.map((k) => (
            <button key={k.id} className="opt" onClick={() => { setKind(k.id); setStep('place'); }} aria-label={k.label}>
              <span className="opt-art"><Reward kind={k.id} v={v} /></span>
              <span className="opt-label">{k.label}</span>
            </button>
          ))}
        </div>
        <HomeButton onHome={onHome} />
      </div>
    );
  }
  const live = step === 'place';
  const shown: Item[] = live ? items : items.slice(0, -1);
  return (
    <div className="screen reward place">
      <div className="band">
        <div className="band-title">{live ? 'POSTAVI JO V GOZD' : 'TVOJ GOZD RASTE!'}</div>
      </div>
      <Meadow items={shown} onTap={live ? place : undefined}>
        {live && (
          <button className="meadow-item preview" style={{ left: `${spot.x}%`, top: `${spot.y}%` }} onClick={(e) => { e.stopPropagation(); place(spot.x, spot.y); }} aria-label="POSTAVI">
            <Reward kind={kind} v={v} />
          </button>
        )}
        {!live && items.length > 0 && (() => { const it = items[items.length - 1]; return <span className="meadow-item pop" style={{ left: `${it.x}%`, top: `${it.y}%`, zIndex: 99 }}><Reward kind={it.kind} v={it.v} /></span>; })()}
      </Meadow>
      {!live && <button className="play next" onClick={onNext}>NAPREJ</button>}
      <HomeButton onHome={onHome} />
    </div>
  );
}

/* ---------- moj gozd ---------- */
export function MyForestScreen({ saved, onHome }: { saved: Saved; onHome: () => void }) {
  const items = useMemo(() => parseItems(saved.forest), [saved.forest]);
  return (
    <div className="screen myforest">
      <div className="band"><div className="band-title">{FAMILY.child}OV GOZD</div></div>
      <Meadow items={items} />
      {items.length === 0 && <div className="empty"><PikHero pose="think" /><div className="empty-text">GOZD JE ŠE PRAZEN. IGRAJ IN DOBI NAGRADO!</div></div>}
      <HomeButton onHome={onHome} />
    </div>
  );
}

/* ---------- gibalni odmor ---------- */
export function BreakScreen({ onNext, onHome }: { onNext: () => void; onHome: () => void }) {
  const [n, setN] = useState(0);
  const done = n >= 5;
  return (
    <div className="screen break">
      <div className="break-card">
        <div className="break-title">{done ? 'BRAVO!' : 'SKOČI 5-KRAT KOT ŽABA!'}</div>
        <div className="break-frog" key={n}><Art id="zaba" /></div>
        <div className="pads" aria-label={`${n} OD 5`}>
          {Array.from({ length: 5 }, (_, i) => (
            <svg key={i} className={`pad ${i < n ? 'on' : ''}`} viewBox="0 0 40 28" aria-hidden="true">
              <ellipse cx="20" cy="16" rx="18" ry="10" fill={i < n ? '#4F9D69' : '#BFE3C8'} />
              <path d="M20 16 L32 8" stroke="#fff" strokeWidth="0" />
              {i < n && <ellipse cx="20" cy="13" rx="6" ry="3.4" fill="#FFD166" />}
            </svg>
          ))}
        </div>
        {done
          ? <button className="play next" onClick={onNext}>NAPREJ</button>
          : <button className="play jump" onClick={() => setN((c) => Math.min(5, c + 1))}>SKOK!</button>}
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

/* ---------- konec dneva ---------- */
export function SleepScreen({ onHome }: { onHome: () => void }) {
  return (
    <div className="screen sleep">
      <div className="sleep-card">
        <div className="pik-hero big sleepy"><Svg vb="0 0 200 200"><Pik pose="sleep" /></Svg></div>
        <div className="sleep-title">GOZD GRE SPAT.</div>
        <div className="sleep-sub">SE VIDIMO JUTRI, {FAMILY.child}!</div>
        <div className="sleep-family" aria-label="LAHKO NOČ, DRUŽINA!">
          {(['mojca', 'filip', 'ema', 'izak'] as const).map((w) => <span key={w} className="sleep-face"><Art id={`p:${w}`} /></span>)}
        </div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

/* ---------- vstop za starše: držanje 3 sekunde ---------- */
export function HoldButton({ onHold }: { onHold: () => void }) {
  const [p, setP] = useState(0);
  const t0 = useRef(0);
  const timer = useRef<number | undefined>(undefined);
  const stop = () => { window.clearInterval(timer.current); timer.current = undefined; setP(0); };
  const start = () => {
    if (timer.current !== undefined) return;
    t0.current = Date.now();
    timer.current = window.setInterval(() => {
      const f = (Date.now() - t0.current) / 3000;
      if (f >= 1) { stop(); onHold(); } else setP(f);
    }, 50);
  };
  useEffect(() => () => window.clearInterval(timer.current), []);
  const C = 2 * Math.PI * 34;
  return (
    <button
      className="parent-btn"
      aria-label="ZA STARŠE: DRŽI 3 SEKUNDE"
      onPointerDown={start} onPointerUp={stop} onPointerLeave={stop} onPointerCancel={stop}
      onKeyDown={(e) => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) start(); }} onKeyUp={stop} onBlur={stop}
      onContextMenu={(e) => e.preventDefault()}
    >
      <svg viewBox="0 0 80 80" width={64} height={64} aria-hidden="true">
        <circle cx="40" cy="40" r="34" fill="none" stroke="rgba(255,255,255,.35)" strokeWidth="6" />
        <circle cx="40" cy="40" r="34" fill="none" stroke="#FFD166" strokeWidth="6" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - p)} transform="rotate(-90 40 40)" />
        <rect x="26" y="38" width="28" height="22" rx="6" fill="#fff" />
        <path d="M31 38 V32 a9 9 0 0 1 18 0 V38" fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
        <circle cx="40" cy="49" r="3.4" fill="#5B6B73" />
      </svg>
      <span>STARŠI</span>
    </button>
  );
}

/* ---------- starševski del ---------- */
function Toggle({ label, on, set }: { label: string; on: boolean; set: (v: boolean) => void }) {
  return (
    <div className="prow">
      <div className="plabel">{label}</div>
      <button className={`switch ${on ? 'on' : ''}`} role="switch" aria-checked={on} aria-label={label} onClick={() => set(!on)}><span>{on ? 'DA' : 'NE'}</span></button>
    </div>
  );
}

export function ParentScreen({ saved, setSaved, onHome, used, bonus }: { saved: Saved; setSaved: (s: Saved) => void; onHome: () => void; used: number; bonus: number }) {
  const [confirm, setConfirm] = useState(false);
  const [confirmArt, setConfirmArt] = useState(false);
  const { canLock, lock } = useLock();
  const [nDraw, setNDraw] = useState<number | null>(null);
  useEffect(() => { countDrawings().then(setNDraw).catch(() => setNDraw(0)); }, []);
  const d = saved.days[today()] ?? 0;
  const seen = new Set(saved.seen);
  const set = (p: Partial<Settings>) => setSaved({ ...saved, settings: { ...saved.settings, ...p } });
  return (
    <div className="screen parent">
      <div className="band"><div className="band-title">ZA STARŠE</div></div>
      <div className="parent-body">
        <section className="psec">
          <h2>DANES</h2>
          <div className="stats">
            <div className="stat"><b>{Math.round(used / 60)}</b><span>MINUT IGRANJA DANES (OD {saved.settings.limit + bonus})</span></div>
            <div className="stat"><b>{d}</b><span>KROGOV DANES (OD {saved.settings.rounds})</span></div>
            <div className="stat"><b>{saved.total}</b><span>KROGOV SKUPAJ</span></div>
            <div className="stat"><b>{saved.forest.length}</b><span>NAGRAD V GOZDU</span></div>
            <div className="stat"><b>{nDraw ?? 0}</b><span>RISB V GALERIJI</span></div>
            <div className="stat"><b>{saved.written.length}</b><span>NAPISANIH ČRK, ŠTEVIL IN IMEN</span></div>
          </div>
        </section>
        <section className="psec">
          <h2>VPRAŠANJA PO KATEGORIJAH</h2>
          <p className="pnote">ŠTEVILO RAZLIČNIH VPRAŠANJ, KI JIH JE OTROK ŽE VIDEL</p>
          {CATS.map((c) => {
            const all = QUESTIONS.filter((q) => q.kat === c.id);
            const n = all.filter((q) => seen.has(q.id)).length;
            return (
              <div className="catrow" key={c.id}>
                <div className="catname">{c.name}</div>
                <div className="catbar"><i style={{ width: `${all.length ? (n / all.length) * 100 : 0}%`, background: c.color }} /></div>
                <div className="catnum">{n} / {all.length}</div>
              </div>
            );
          })}
        </section>
        <section className="psec">
          <h2>NASTAVITVE</h2>
          <div className="prow">
            <div className="plabel">ČAS IGRANJA NA DAN (MINUT)</div>
            <div className="seg" role="group" aria-label="ČAS IGRANJA NA DAN">
              {LIMITS.map((n) => (
                <button key={n} className={saved.settings.limit === n ? 'on' : ''} aria-pressed={saved.settings.limit === n} onClick={() => set({ limit: n })}>{n}</button>
              ))}
            </div>
          </div>
          <div className="prow">
            <div className="plabel">KROGOV NA DAN</div>
            <div className="seg" role="group" aria-label="KROGOV NA DAN">
              {ROUND_OPTIONS.map((n) => (
                <button key={n} className={saved.settings.rounds === n ? 'on' : ''} aria-pressed={saved.settings.rounds === n} onClick={() => set({ rounds: n })}>{n}</button>
              ))}
            </div>
          </div>
          <div className="prow">
            <div className="plabel">TEŽAVNOST (KVIZ IN PISANJE)</div>
            <div className="seg" role="group" aria-label="TEŽAVNOST">
              {([1, 2, 3] as const).map((n) => (
                <button key={n} className={`lvl-opt ${saved.level === n ? 'on' : ''}`} aria-pressed={saved.level === n} onClick={() => setSaved({ ...saved, level: n })}><Stars n={n} h={16} /><span>{LEVEL_NAMES[n]}</span></button>
              ))}
            </div>
          </div>
          <Toggle label="GIBALNI ODMOR PO DVEH KROGIH" on={saved.settings.breaks} set={(v) => set({ breaks: v })} />
          <Toggle label="MANJ ANIMACIJ" on={saved.settings.calm} set={(v) => set({ calm: v })} />
        </section>
        {canLock && (
          <section className="psec">
            <h2>ZAKLEP</h2>
            <button className="plain lockbtn" onClick={lock}>ZAKLENI APLIKACIJO</button>
            <p className="pnote">PO ZAKLEPU JE TREBA ZNOVA VNESTI GESLO. FOTOGRAFIJE DRUŽINE SO SHRANJENE V ŠIFRIRANI OBLIKI.</p>
          </section>
        )}
        <section className="psec">
          <h2>RISBE</h2>
          {!confirmArt
            ? <button className="danger" onClick={() => setConfirmArt(true)} disabled={!nDraw}>IZBRIŠI VSE RISBE</button>
            : (
              <div className="confirm">
                <div className="pnote strong">ALI RES ŽELIŠ IZBRISATI VSE RISBE?</div>
                <div className="confirm-row">
                  <button className="danger" onClick={async () => { await clearDrawings(); setNDraw(0); setConfirmArt(false); }}>DA, IZBRIŠI</button>
                  <button className="plain" onClick={() => setConfirmArt(false)}>NE</button>
                </div>
              </div>
            )}
          <p className="pnote">RISBE SO SHRANJENE SAMO V TEJ NAPRAVI. UKAZ »IZBRIŠI NAPREDEK« JIH NE IZBRIŠE.</p>
        </section>
        <section className="psec">
          <h2>NAPREDEK</h2>
          {!confirm
            ? <button className="danger" onClick={() => setConfirm(true)}>IZBRIŠI NAPREDEK</button>
            : (
              <div className="confirm">
                <div className="pnote strong">ALI RES ŽELIŠ IZBRISATI VSE KROGE IN GOZD?</div>
                <div className="confirm-row">
                  <button className="danger" onClick={() => { setSaved({ ...DEFAULTS, settings: saved.settings }); setConfirm(false); }}>DA, IZBRIŠI</button>
                  <button className="plain" onClick={() => setConfirm(false)}>NE</button>
                </div>
              </div>
            )}
          <p className="pnote">PODATKI SO SHRANJENI SAMO V TEJ NAPRAVI. NIČ SE NE POŠILJA NIKAMOR.</p>
        </section>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}
