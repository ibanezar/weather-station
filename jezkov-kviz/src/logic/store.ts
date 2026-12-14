/** Napredek je shranjen samo na napravi (localStorage). Brez strežnika, brez sledenja. */
export interface Settings { rounds: number; breaks: boolean; calm: boolean }
export interface Saved { seen: string[]; days: Record<string, number>; total: number; settings: Settings; forest: string[] }

const KEY = 'jezkov-kviz-v1';
export const DEFAULTS: Saved = { seen: [], days: {}, total: 0, settings: { rounds: 3, breaks: true, calm: false }, forest: [] };

export function load(): Saved {
  try {
    const r = JSON.parse(localStorage.getItem(KEY) ?? 'null');
    if (r && typeof r === 'object') return { ...DEFAULTS, ...r, settings: { ...DEFAULTS.settings, ...(r.settings ?? {}) } };
  } catch { /* ni shrambe */ }
  return { ...DEFAULTS, settings: { ...DEFAULTS.settings } };
}
export function save(s: Saved): void {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* polna shramba */ }
}
export const today = () => new Date().toLocaleDateString('sv-SE');
