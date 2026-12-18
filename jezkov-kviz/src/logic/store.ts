import { LIMITS } from './timer';
/** Napredek je shranjen samo na napravi (localStorage). Brez strežnika, brez sledenja. */
export interface Settings { rounds: number; breaks: boolean; calm: boolean; limit: number }
export interface Saved { seen: string[]; days: Record<string, number>; total: number; settings: Settings; forest: string[]; level: 1 | 2 | 3; written: string[] }

const KEY = 'jezkov-kviz-v1';
export const DEFAULTS: Saved = { seen: [], days: {}, total: 0, settings: { rounds: 3, breaks: true, calm: false, limit: 30 }, forest: [], level: 2, written: [] };

export function load(): Saved {
  try {
    const r = JSON.parse(localStorage.getItem(KEY) ?? 'null');
    if (r && typeof r === 'object') {
      const out = { ...DEFAULTS, ...r, settings: { ...DEFAULTS.settings, ...(r.settings ?? {}) } } as Saved;
      if (![1, 2, 3].includes(out.level)) out.level = 2;
      if (!(LIMITS as readonly number[]).includes(out.settings.limit)) out.settings.limit = 30;
      if (!Array.isArray(out.written)) out.written = [];
      return out;
    }
  } catch { /* ni shrambe */ }
  return { ...DEFAULTS, settings: { ...DEFAULTS.settings } };
}
export function save(s: Saved): void {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* polna shramba */ }
}
export const today = () => new Date().toLocaleDateString('sv-SE');

export const LEVEL_NAMES = ['', 'LAHKO', 'SREDNJE', 'TEŽKO'] as const;
