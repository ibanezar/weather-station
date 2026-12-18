/** Dnevna omejitev igranja. Šteje samo čas, ko je aplikacija vidna in se je otrok je v zadnjih 90 sekundah dotaknil zaslona.
 *  Stanje je ločeno od napredka (ne izgine ob »IZBRIŠI NAPREDEK«); samo na napravi, nič se ne pošilja. */
export interface Clock { day: string; used: number; bonus: number }

export const TIME_KEY = 'jezkov-kviz-cas';
export const IDLE_S = 90;       // brez dotika toliko časa ne šteje
export const WARN_S = 300;      // zadnjih 5 minut: oranžno
export const LAST_S = 60;       // zadnja minuta: rdeče
export const LIMITS = [10, 15, 20, 30, 45, 60] as const;
export const ROUND_OPTIONS = [2, 3, 4, 5, 6, 8, 10] as const;
export const DEFAULT_LIMIT = 30;
export const BONUS_DAY_MIN = 24 * 60; // »DO JUTRI«

export const dayOf = (d = new Date()) => d.toLocaleDateString('sv-SE');

export function loadClock(day = dayOf()): Clock {
  try {
    const r = JSON.parse(localStorage.getItem(TIME_KEY) ?? 'null');
    if (r && r.day === day && Number.isFinite(r.used) && Number.isFinite(r.bonus)) return { day, used: Math.max(0, r.used), bonus: Math.max(0, r.bonus) };
  } catch { /* ni shrambe */ }
  return { day, used: 0, bonus: 0 };
}
export function saveClock(c: Clock): void { try { localStorage.setItem(TIME_KEY, JSON.stringify(c)); } catch { /* polna shramba */ } }

/** Nov dan: števec se ponastavi. */
export const rollover = (c: Clock, day: string): Clock => (c.day === day ? c : { day, used: 0, bonus: 0 });

/** Koliko sekund še lahko igra (lahko je 0, nikoli negativno). */
export const remainingSec = (c: Clock, limitMin: number): number => Math.max(0, Math.round((limitMin + c.bonus) * 60 - c.used));

/** En korak ure: `dt` sekund se prišteje samo, če je aplikacija vidna in otrok aktiven. Skoki (zaspan tablični) se omejijo na 2 s. */
export function tick(c: Clock, dt: number, active: boolean): Clock {
  if (!active) return c;
  return { ...c, used: c.used + Math.min(Math.max(dt, 0), 2) };
}

export const grantBonus = (c: Clock, minutes: number): Clock => ({ ...c, bonus: c.bonus + minutes });

export type Zone = 'ok' | 'warn' | 'last' | 'up';
export const zoneOf = (rem: number): Zone => (rem <= 0 ? 'up' : rem <= LAST_S ? 'last' : rem <= WARN_S ? 'warn' : 'ok');

export function fmt(sec: number): string {
  const m = Math.floor(sec / 60), s = sec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}
