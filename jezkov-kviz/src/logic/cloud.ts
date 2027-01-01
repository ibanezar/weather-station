/** Skupna družinska galerija: risbe se uskladijo med vsemi napravami, odklenjenimi z istim geslom.
 *
 *  Zasebnost: vsaka risba se zašifrira NA NAPRAVI (AES-256-GCM s ključem galerije). Ključ galerije je naključen in v oblaku
 *  shranjen samo zavit s ključem iz gesla, zato strežnik risb ne more prebrati, menjava gesla pa samo na novo zavije ključ.
 *  Strežnik pozna le zgoščeno vrednost žetona, izpeljanega iz ključa gesla.
 *
 *  Nič se ne povozi: vsako pošiljanje pove, iz katere različice je nastalo. Če je nekdo vmes risbo spremenil, ostaneta obe. */
import { emitGallery, listDrawings, newId, onGallery, openDoc, pendingDeletes, setPendingDelete, updateDrawing, type Drawing } from './gallery';
import { b64d, b64e, type Sealed } from './lock';

const API = 'https://api.meteorec.si/jk-risbe';
/** Samo objavljena aplikacija: razvoj in samodejni preizkusi ne smejo pisati v pravo galerijo. */
const LIVE = typeof location !== 'undefined' && location.hostname === 'meteorec.si';
const EVERY_MS = 5 * 60 * 1000;

export interface CloudState { on: boolean; busy: boolean; error: 'net' | 'full' | 'key' | null; done: number; total: number; trash: number }
let state: CloudState = { on: false, busy: false, error: null, done: 0, total: 0, trash: 0 };
const subs = new Set<() => void>();
export const cloudState = () => state;
export const onCloud = (f: () => void) => { subs.add(f); return () => { subs.delete(f); }; };
const set = (p: Partial<CloudState>) => { state = { ...state, ...p }; subs.forEach((f) => f()); };

type Bytes = Uint8Array<ArrayBuffer>;
const hex = (b: ArrayBuffer) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');
const utf = (s: string) => new TextEncoder().encode(s) as Bytes;

let pass: CryptoKey | null = null, token = '', gk: CryptoKey | null = null;
let running = false, again = false, timer = 0, off: (() => void)[] = [];

const device = (() => {
  try {
    const k = 'jezkov-kviz-naprava', v = localStorage.getItem(k) || Math.random().toString(36).slice(2, 8);
    localStorage.setItem(k, v); return v;
  } catch { return Math.random().toString(36).slice(2, 8); }
})();

class Fail extends Error { constructor(readonly kind: 'net' | 'full' | 'key') { super(kind); } }
async function api(path: string, init: RequestInit = {}): Promise<Response> {
  let r: Response;
  try { r = await fetch(API + path, { ...init, cache: 'no-store', headers: { ...(init.headers ?? {}), Authorization: `Bearer ${token}` } }); } catch { throw new Fail('net'); }
  if (r.status === 401 || r.status === 403) throw new Fail('key');
  if (r.status === 507) throw new Fail('full');
  if (!r.ok && r.status !== 404 && r.status !== 409) throw new Fail('net');
  return r;
}

/** Ključ galerije: prva naprava ga ustvari, druge ga odvijejo. */
async function galleryKey(): Promise<CryptoKey> {
  if (gk) return gk;
  const unwrap = async (r: Response) => {
    const { w } = (await r.json()) as { w: Sealed };
    try {
      const raw = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(w.iv) }, pass!, b64d(w.data));
      return await crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']);
    } catch { throw new Fail('key'); }
  };
  let r = await api('/kljuc');
  if (r.status === 404) {
    const iv = crypto.getRandomValues(new Uint8Array(12)), raw = crypto.getRandomValues(new Uint8Array(32));
    const w: Sealed = { iv: b64e(iv), data: b64e(new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, pass!, raw))) };
    await api('/kljuc', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ w }) });
    r = await api('/kljuc'); // vedno uporabi shranjenega: drugo napravo je lahko za hip prehitela prva
    if (!r.ok) throw new Fail('net');
  }
  return (gk = await unwrap(r));
}

/** Zapis v oblaku: iv (12) + šifrirano [dolžina glave (4) | glava JSON | PNG]; id je vezan na vsebino (AAD). */
async function seal(key: CryptoKey, d: Drawing, v: string): Promise<Bytes> {
  const head = utf(JSON.stringify({ v, ts: d.ts, idea: d.idea, help: d.help ?? 0, bg: d.bg })), img = new Uint8Array(await d.blob.arrayBuffer());
  const plain = new Uint8Array(4 + head.length + img.length);
  new DataView(plain.buffer).setUint32(0, head.length); plain.set(head, 4); plain.set(img, 4 + head.length);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const enc = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: utf(d.id) }, key, plain));
  const out = new Uint8Array(12 + enc.length); out.set(iv); out.set(enc, 12);
  return out;
}
async function unseal(key: CryptoKey, id: string, buf: ArrayBuffer): Promise<Drawing> {
  const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: new Uint8Array(buf, 0, 12), additionalData: utf(id) }, key, new Uint8Array(buf, 12));
  const n = new DataView(plain).getUint32(0);
  const h = JSON.parse(new TextDecoder().decode(new Uint8Array(plain, 4, n))) as { v: string; ts: number; idea: string; help: 0 | 1 | 2; bg?: string };
  return { id, ts: h.ts, idea: h.idea, help: h.help, bg: h.bg, blob: new Blob([new Uint8Array(plain, 4 + n)], { type: 'image/png' }), up: h.ts, sv: h.v };
}

async function pass1(): Promise<void> {
  const key = await galleryKey();
  // 1. brisanja (409: nekdo je risbo vmes spremenil, zato ostane)
  for (const [id, base] of Object.entries(pendingDeletes())) {
    await api(`/d/${id}?base=${encodeURIComponent(base)}`, { method: 'DELETE' });
    if (pendingDeletes()[id] === base) setPendingDelete(id, null);
  }
  const res = await api('/seznam');
  if (!res.ok) throw new Fail('net');
  const { d: rows, kos } = (await res.json()) as { d: [string, string, number][]; kos: number };
  const srv = new Map(rows.map(([id, v, del]) => [id, { v, del: !!del }]));
  const local = await listDrawings();
  const todo = local.filter((d) => d.up !== d.ts || !srv.has(d.id));
  set({ trash: kos, total: local.length, done: local.length - todo.length });
  let changed = false;

  // 2. pošiljanje
  for (const d of todo) {
    const v = `${d.ts.toString(36)}-${device}`;
    const base = srv.has(d.id) ? d.sv ?? '' : '';
    const r = await api(`/d/${d.id}?v=${v}&base=${encodeURIComponent(base)}`, { method: 'PUT', headers: { 'Content-Type': 'application/octet-stream' }, body: await seal(key, d, v) });
    if (r.ok) {
      let gone = true;
      await updateDrawing(d.id, (cur) => { if (!cur) return undefined; gone = false; return { ...cur, up: d.ts, sv: v }; });
      if (gone && d.id in pendingDeletes()) { setPendingDelete(d.id, v); again = true; } // izbrisana med pošiljanjem
      srv.set(d.id, { v, del: false });
      set({ done: state.done + 1 });
    } else if (openDoc.id !== d.id) {
      // risba se je spremenila (ali bila izbrisana) drugje: naša različica dobi svoje mesto, tuja pride pod prvotnim
      const id = newId();
      await updateDrawing(id, () => ({ ...d, id, up: undefined, sv: undefined }));
      await updateDrawing(d.id, (cur) => (cur && cur.ts === d.ts ? null : undefined));
      changed = again = true;
    }
  }

  // 3. prevzem novih, spremenjenih in izbrisanih
  const have = new Map((await listDrawings()).map((d) => [d.id, d]));
  const pull: string[] = [];
  for (const [id, s] of srv) {
    const d = have.get(id);
    if (id === openDoc.id || id in pendingDeletes() || (d && d.up !== d.ts)) continue;
    if (s.del) { if (d) { await updateDrawing(id, (cur) => (cur && cur.up === cur.ts ? null : undefined)); changed = true; } } else if (!d || d.sv !== s.v) pull.push(id);
  }
  set({ total: state.total + pull.filter((id) => !have.has(id)).length });
  const worker = async () => {
    for (let id = pull.shift(); id; id = pull.shift()) {
      const r = await api(`/d/${id}`);
      if (!r.ok) continue;
      let d: Drawing;
      try { d = await unseal(key, id, await r.arrayBuffer()); } catch { continue; } // poškodovan zapis ne ustavi ostalih
      const fresh = !have.has(id);
      await updateDrawing(id, (cur) => (id === openDoc.id || id! in pendingDeletes() || (cur && cur.up !== cur.ts) ? undefined : d));
      changed = true;
      if (fresh) set({ done: state.done + 1 });
    }
  };
  try { await Promise.all([worker(), worker(), worker(), worker()]); } finally { if (changed) emitGallery('cloud'); }
}

export async function syncNow(): Promise<void> {
  if (!pass || !LIVE) return;
  if (running) { again = true; return; }
  running = true;
  set({ busy: true });
  let error: CloudState['error'] = null;
  const mine = token;
  try {
    for (let i = 0; i < 4; i++) { again = false; await pass1(); if (!again) break; }
  } catch (e) { error = e instanceof Fail ? e.kind : 'net'; }
  running = false;
  if (token === mine) set({ busy: false, error });
}
const soon = (ms = 1200) => { window.clearTimeout(timer); timer = window.setTimeout(() => { void syncNow(); }, ms); };

/** Po odklepu: izpelji žeton in začni usklajevati (ob shranjevanju, vrnitvi na stran, vrnitvi povezave in na 5 minut). */
export async function startCloud(key: CryptoKey): Promise<void> {
  if (!LIVE) return;
  stopCloud();
  pass = key;
  const raw = b64e(new Uint8Array(await crypto.subtle.exportKey('raw', key)));
  token = hex(await crypto.subtle.digest('SHA-256', utf(`JEZKOV-KVIZ-GALERIJA:${raw}`)));
  set({ on: true });
  void navigator.storage?.persist?.().catch(() => false); // naj brskalnik risb ne čisti sam
  const wake = () => { if (document.visibilityState === 'visible') soon(300); };
  const iv = window.setInterval(wake, EVERY_MS);
  window.addEventListener('online', wake); document.addEventListener('visibilitychange', wake);
  off = [onGallery((w) => { if (w === 'local') soon(); }), () => window.clearInterval(iv), () => window.removeEventListener('online', wake), () => document.removeEventListener('visibilitychange', wake)];
  soon(50);
}
export function stopCloud(): void {
  off.forEach((f) => f()); off = [];
  window.clearTimeout(timer);
  pass = gk = null; token = '';
  set({ on: false, busy: false, error: null, done: 0, total: 0, trash: 0 });
}
/** Vrne vse risbe, izbrisane v zadnjih 30 dneh. */
export async function restoreTrash(): Promise<number> {
  try { const r = await api('/obnovi', { method: 'POST' }); const { n } = (await r.json()) as { n: number }; await syncNow(); return n; } catch { return -1; }
}
