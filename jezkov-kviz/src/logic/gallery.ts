/** Galerija risb na tej napravi (IndexedDB). Skupno galerijo na vseh napravah ureja `cloud.ts`.
 *  Če IndexedDB ni na voljo (npr. zasebni način), risbe ostanejo v pomnilniku do zaprtja strani. */
export interface Drawing {
  id: string; ts: number; idea: string; blob: Blob;
  /** vidnost predloge (0-2), da se ob nadaljevanju vrne */
  help?: 0 | 1 | 2;
  /** ozadje lista (`sheets.ts`), da guma po nadaljevanju odkrije pravo ozadje */
  bg?: string;
  /** `ts` zadnje različice, ki je že v oblaku (drugačen od `ts` = čaka na pošiljanje) */
  up?: number;
  /** oznaka različice v oblaku, iz katere je nastala ta risba */
  sv?: string;
}
export const MAX_DRAWINGS = 300;

const DB = 'jezkov-kviz-risbe', ST = 'risbe', DEL = 'jezkov-kviz-izbrisane';
let opening: Promise<IDBDatabase | null> | null = null;
const mem = new Map<string, Drawing>();

/** Spremembe galerije: `local` = otrok je kaj naredil (pošlji), `cloud` = prišlo je z druge naprave (osveži prikaz). */
type Who = 'local' | 'cloud';
const listeners = new Set<(w: Who) => void>();
export const onGallery = (f: (w: Who) => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
export const emitGallery = (w: Who) => listeners.forEach((f) => f(w));
/** Risba, ki je pravkar na listu: oblak je med risanjem ne zamenja in ne izbriše. */
export const openDoc: { id: string | null } = { id: null };

function db(): Promise<IDBDatabase | null> {
  if (!opening) {
    opening = new Promise((res) => {
      try {
        const r = indexedDB.open(DB, 1);
        r.onupgradeneeded = () => { r.result.createObjectStore(ST, { keyPath: 'id' }); };
        r.onsuccess = () => res(r.result);
        r.onerror = () => res(null);
        r.onblocked = () => res(null);
      } catch { res(null); }
    });
  }
  return opening;
}

/** Ena zahteva v shrambo; `undefined`, če shrambe ni. */
function read<T>(f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | null> {
  return db().then((d) => new Promise<T | null>((res, rej) => {
    if (!d) { res(null); return; }
    const rq = f(d.transaction(ST, 'readonly').objectStore(ST));
    rq.onsuccess = () => res(rq.result);
    rq.onerror = () => rej(rq.error);
  }));
}

/** Prebere in zapiše v isti transakciji, da se shranjevanje z lista in usklajevanje z oblakom ne povozita. `null` = izbriši, `undefined` = pusti. */
export async function updateDrawing(id: string, f: (cur: Drawing | undefined) => Drawing | null | undefined): Promise<void> {
  const d = await db();
  if (!d) {
    const n = f(mem.get(id));
    if (n === null) mem.delete(id); else if (n) mem.set(id, n);
    return;
  }
  await new Promise<void>((res, rej) => {
    const tx = d.transaction(ST, 'readwrite'), s = tx.objectStore(ST);
    const g = s.get(id) as IDBRequest<Drawing | undefined>;
    g.onsuccess = () => { const n = f(g.result); if (n === null) s.delete(id); else if (n) s.put(n); };
    tx.oncomplete = () => res();
    tx.onerror = () => rej(tx.error);
    tx.onabort = () => rej(tx.error);
  });
}

export async function listDrawings(): Promise<Drawing[]> {
  let r: Drawing[] | null = null;
  try { r = await read<Drawing[]>((s) => s.getAll() as IDBRequest<Drawing[]>); } catch { /* nazaj na pomnilnik */ }
  return (r ?? [...mem.values()]).sort((a, b) => b.ts - a.ts);
}
export async function getDrawing(id: string): Promise<Drawing | undefined> {
  try { const r = await read<Drawing | undefined>((s) => s.get(id) as IDBRequest<Drawing | undefined>); if (r) return r; } catch { /* nazaj na pomnilnik */ }
  return mem.get(id);
}
export async function countDrawings(): Promise<number> {
  try { const r = await read<number>((s) => s.count()); if (r !== null) return r; } catch { /* nazaj na pomnilnik */ }
  return mem.size;
}

/** 'ok' = shranjeno, 'full' = galerija je polna, 'fail' = shranjevanje ni uspelo. `over` dovoli eno risbo čez mejo (pot v galerijo, kjer se naredi prostor). */
export async function putDrawing(d: Drawing, over = false): Promise<'ok' | 'full' | 'fail'> {
  if (!over && (await countDrawings()) >= MAX_DRAWINGS && !(await getDrawing(d.id))) return 'full';
  try {
    await updateDrawing(d.id, (cur) => ({ ...d, up: cur?.up, sv: cur?.sv }));
    emitGallery('local');
    return 'ok';
  } catch { return 'fail'; }
}

/** Izbrisane risbe, ki jih je treba izbrisati še v oblaku: id -> različica, ki jo je otrok videl. */
export function pendingDeletes(): Record<string, string> {
  try { return JSON.parse(localStorage.getItem(DEL) || '{}') as Record<string, string>; } catch { return {}; }
}
export function setPendingDelete(id: string, v: string | null): void {
  const all = pendingDeletes();
  if (v === null) delete all[id]; else all[id] = v;
  try { localStorage.setItem(DEL, JSON.stringify(all)); } catch { /* ni shrambe */ }
}
async function drop(id: string): Promise<void> {
  try { await updateDrawing(id, (cur) => { setPendingDelete(id, cur?.sv ?? ''); return null; }); } catch { /* ni shrambe */ }
}
export async function removeDrawing(id: string): Promise<void> { await drop(id); emitGallery('local'); }
export async function clearDrawings(): Promise<void> {
  for (const d of await listDrawings()) await drop(d.id);
  emitGallery('local');
}
export const newId = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
