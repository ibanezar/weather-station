import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { Forest } from './Forest';
import { startCloud, stopCloud } from '../logic/cloud';
import { decryptPortraits, deriveKey, forgetKey, loadPack, rememberKey, restoreKey, verifyKey, type Pack } from '../logic/lock';

const PortraitCtx = createContext<Record<string, string>>({});
export const usePortraits = () => useContext(PortraitCtx);
const LockCtx = createContext<{ canLock: boolean; lock: () => void; hasPassword: boolean; verify: (pw: string) => Promise<boolean> }>({ canLock: false, lock: () => {}, hasPassword: false, verify: async () => false });
export const useLock = () => useContext(LockCtx);

const MAX_FAILS = 5, PENALTY_S = 30;

function LockScreen({ onTry }: { onTry: (pw: string, remember: boolean) => Promise<boolean> }) {
  const [pw, setPw] = useState('');
  const [remember, setRemember] = useState(true);
  const [busy, setBusy] = useState(false);
  const [bad, setBad] = useState(0);
  const [wait, setWait] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { input.current?.focus(); }, []);
  useEffect(() => {
    if (wait <= 0) return;
    const t = window.setTimeout(() => setWait((w) => w - 1), 1000);
    return () => window.clearTimeout(t);
  }, [wait]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || wait > 0 || !pw) return;
    setBusy(true);
    const ok = await onTry(pw, remember);
    setBusy(false);
    if (!ok) {
      const n = bad + 1;
      setBad(n); setPw('');
      if (n % MAX_FAILS === 0) setWait(PENALTY_S);
      input.current?.focus();
    }
  };
  return (
    <div className="screen lock-screen">
      <form className="lock-card" onSubmit={submit}>
        <div className="lock-pik"><Svg vb="0 0 200 200"><Pik pose="think" /></Svg></div>
        <h1 className="lock-title">ZAKLENJENO</h1>
        <label className="lock-label" htmlFor="geslo">VPIŠI GESLO</label>
        <input id="geslo" ref={input} className={`lock-input ${bad && !busy ? 'shake' : ''}`} key={bad} type="password" value={pw} onChange={(e) => setPw(e.target.value)}
          autoComplete="current-password" autoCapitalize="none" autoCorrect="off" spellCheck={false} aria-label="GESLO" aria-invalid={bad > 0} />
        <div className="lock-msg" role="status" aria-live="polite">
          {busy ? 'ODKLEPAM ...' : wait > 0 ? `PREVEČ POSKUSOV. POČAKAJ ${wait} S` : bad > 0 ? 'NAPAČNO GESLO' : ''}
        </div>
        <button type="button" className={`lock-remember ${remember ? 'on' : ''}`} role="switch" aria-checked={remember} onClick={() => setRemember((v) => !v)}>
          <span className="box" aria-hidden="true">{remember ? '✓' : ''}</span>ZAPOMNI SI TO NAPRAVO
        </button>
        <button type="submit" className="play lock-go" disabled={busy || wait > 0 || !pw}>ODKLENI</button>
      </form>
    </div>
  );
}

/** Ovoj okoli aplikacije: dokler ni odklenjena, ne pokaže ničesar razen zaslona za geslo. */
export function LockGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<'loading' | 'locked' | 'open'>('loading');
  const [urls, setUrls] = useState<Record<string, string>>({});
  const pack = useRef<Pack | null>(null);
  const live = useRef<string[]>([]);

  const show = useCallback((u: Record<string, string>) => { live.current.forEach((x) => URL.revokeObjectURL(x)); live.current = Object.values(u); setUrls(u); }, []);

  useEffect(() => {
    let dead = false;
    (async () => {
      const p = await loadPack();
      if (dead) return;
      if (!p) { setState('open'); return; } // razvoj brez šifriranih slik
      pack.current = p;
      const k = await restoreKey(p);
      if (dead) return;
      if (k) { void startCloud(k); show(await decryptPortraits(k, p)); if (!dead) setState('open'); } else setState('locked');
    })();
    return () => { dead = true; };
  }, [show]);

  const tryPw = useCallback(async (pw: string, remember: boolean) => {
    const p = pack.current;
    if (!p) return false;
    try {
      const k = await deriveKey(pw, p);
      if (!(await verifyKey(k, p))) return false;
      if (remember) await rememberKey(k); else forgetKey();
      void startCloud(k);
      show(await decryptPortraits(k, p));
      setState('open');
      return true;
    } catch { return false; }
  }, [show]);

  const lock = useCallback(() => { forgetKey(); stopCloud(); show({}); setState('locked'); }, [show]);
  /** Preveri geslo (npr. za podaljšanje časa igranja), ne da bi karkoli odklenilo ali shranilo. */
  const verify = useCallback(async (pw: string) => {
    const p = pack.current;
    if (!p) return false;
    try { return await verifyKey(await deriveKey(pw, p), p); } catch { return false; }
  }, []);

  return (
    <PortraitCtx.Provider value={urls}>
      <LockCtx.Provider value={{ canLock: !!pack.current, lock, hasPassword: !!pack.current, verify }}>
        {state === 'open' ? children : (
          <div className="app">
            <Forest night={false} />
            {state === 'locked' && <LockScreen onTry={tryPw} />}
          </div>
        )}
      </LockCtx.Provider>
    </PortraitCtx.Provider>
  );
}
