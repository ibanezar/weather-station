import { useCallback, useEffect, useRef, useState } from 'react';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { FAMILY } from '../data/family';
import { BONUS_DAY_MIN, IDLE_S, dayOf, fmt, grantBonus, loadClock, remainingSec, rollover, saveClock, tick, zoneOf, type Clock } from '../logic/timer';
import { useLock } from './Lock';

/** Dnevna omejitev igranja: ura teče samo, ko je aplikacija vidna in se je otrok v zadnjih 90 sekundah dotaknil zaslona. */
export function usePlayTimer(limitMin: number) {
  const clock = useRef<Clock>(loadClock());
  const [, force] = useState(0);
  const lastAct = useRef(Date.now());
  const limitMinRef = useRef(limitMin);
  limitMinRef.current = limitMin;
  const rem = remainingSec(clock.current, limitMin);

  const commit = useCallback((c: Clock) => { clock.current = c; saveClock(c); force((n) => n + 1); }, []);

  useEffect(() => {
    const act = () => { lastAct.current = Date.now(); };
    const evs = ['pointerdown', 'pointermove', 'keydown', 'touchstart'] as const;
    evs.forEach((e) => window.addEventListener(e, act, { passive: true }));
    let last = Date.now(), n = 0;
    const id = window.setInterval(() => {
      const now = Date.now(), dt = (now - last) / 1000; last = now;
      let c = rollover(clock.current, dayOf());
      const up = remainingSec(c, limitMinRef.current) <= 0;
      const active = !up && document.visibilityState === 'visible' && now - lastAct.current < IDLE_S * 1000;
      const next = tick(c, dt, active);
      const changed = next !== clock.current;
      clock.current = next; c = next;
      if (changed) { force((x) => x + 1); if (++n % 5 === 0) saveClock(c); }
    }, 1000);
    const flush = () => saveClock(clock.current);
    document.addEventListener('visibilitychange', flush);
    window.addEventListener('pagehide', flush);
    return () => {
      window.clearInterval(id);
      evs.forEach((e) => window.removeEventListener(e, act));
      document.removeEventListener('visibilitychange', flush);
      window.removeEventListener('pagehide', flush);
      flush();
    };
  }, []);

  return { rem, used: Math.round(clock.current.used), bonus: clock.current.bonus, extend: (min: number) => commit(grantBonus(clock.current, min)) };
}

const HourIcon = () => (
  <svg viewBox="0 0 40 40" width="100%" height="100%" aria-hidden="true">
    <circle cx="20" cy="21" r="14" fill="#fff" stroke="currentColor" strokeWidth="3.4" />
    <path d="M20 12 V21 L26 25" fill="none" stroke="currentColor" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M14 4 H26" stroke="currentColor" strokeWidth="3.6" strokeLinecap="round" />
  </svg>
);

/** Vidna vrstica na vrhu: ura, preostali čas in črta, ki se krajša. */
export function TimeBar({ rem, total }: { rem: number; total: number }) {
  const z = zoneOf(rem);
  const pct = total > 0 ? Math.min(100, Math.max(0, (rem / total) * 100)) : 0;
  const mins = Math.ceil(rem / 60);
  return (
    <div className={`timebar z-${z}`} role="img" aria-label={`OSTALO JE ŠE ${mins} ${mins === 1 ? 'MINUTA' : 'MINUT'} IGRANJA`}>
      <span className="tb-ico"><HourIcon /></span>
      <span className="tb-lab">OSTALO</span>
      <span className="tb-time">{fmt(rem)}</span>
      <span className="tb-track" aria-hidden="true"><i style={{ width: `${pct}%` }} /></span>
    </div>
  );
}

const PENALTY_S = 30;

/** Ob izteku časa: zaslon čez vse. Starš ga odklene z geslom in izbere, koliko časa še dovoli. */
export function TimeUp({ onExtend }: { onExtend: (min: number) => void }) {
  const { hasPassword, verify } = useLock();
  const [open, setOpen] = useState(false);
  const [ok, setOk] = useState(false);
  const [pw, setPw] = useState('');
  const [bad, setBad] = useState(0);
  const [wait, setWait] = useState(0);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { if (open && !ok) input.current?.focus(); }, [open, ok]);
  useEffect(() => {
    if (wait <= 0) return;
    const t = window.setTimeout(() => setWait((w) => w - 1), 1000);
    return () => window.clearTimeout(t);
  }, [wait]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || wait > 0 || !pw) return;
    setBusy(true);
    const good = await verify(pw);
    setBusy(false);
    if (good) { setOk(true); setPw(''); return; }
    const n = bad + 1; setBad(n); setPw('');
    if (n % 5 === 0) setWait(PENALTY_S);
    input.current?.focus();
  };
  return (
    <div className="timeup" role="alertdialog" aria-modal="true" aria-label="ČAS ZA IGRANJE JE KONEC">
      <div className={`timeup-card ${open ? 'open' : ''} ${open && ok ? 'ok' : ''}`}>
        <div className="pik-hero sleepy"><Svg vb="0 0 200 200"><Pik pose="sleep" /></Svg></div>
        <div className="sleep-title">ČAS ZA IGRANJE JE KONEC.</div>
        <div className="sleep-sub">SE VIDIMO JUTRI, {FAMILY.child}!</div>
        {!open && <button className="parent-open" onClick={() => setOpen(true)}>ZA STARŠE: ODKLENI</button>}
        {open && !ok && (hasPassword ? (
          <form className="tu-form" onSubmit={submit}>
            <label className="lock-label" htmlFor="tu-geslo">VPIŠI GESLO</label>
            <input id="tu-geslo" ref={input} className={`lock-input ${bad && !busy ? 'shake' : ''}`} key={bad} type="password" value={pw} onChange={(e) => setPw(e.target.value)}
              autoComplete="current-password" autoCapitalize="none" autoCorrect="off" spellCheck={false} aria-label="GESLO" aria-invalid={bad > 0} />
            <div className="lock-msg" role="status" aria-live="polite">{busy ? 'PREVERJAM ...' : wait > 0 ? `PREVEČ POSKUSOV. POČAKAJ ${wait} S` : bad > 0 ? 'NAPAČNO GESLO' : ''}</div>
            <div className="tu-row">
              <button type="button" className="tu-cancel" onClick={() => { setOpen(false); setPw(''); setBad(0); }}>NAZAJ</button>
              <button type="submit" className="play lock-go" disabled={busy || wait > 0 || !pw}>ODKLENI</button>
            </div>
          </form>
        ) : (
          <div className="tu-form"><button className="play lock-go" onClick={() => setOk(true)}>ODKLENI</button></div>
        ))}
        {open && ok && (
          <div className="tu-form">
            <div className="tu-ask">KOLIKO ČASA ŠE DOVOLIŠ?</div>
            <div className="tu-opts">
              <button onClick={() => onExtend(15)}>ŠE 15 MINUT</button>
              <button onClick={() => onExtend(30)}>ŠE 30 MINUT</button>
              <button onClick={() => onExtend(BONUS_DAY_MIN)}>DO JUTRI</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
