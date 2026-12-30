/** Galerija risb: shranjena samo v tej napravi (IndexedDB), brez strežnika.
 *  Če IndexedDB ni na voljo (npr. zasebni način), risbe ostanejo v pomnilniku do zaprtja strani. */
export interface Drawing { id: string; ts: number; idea: string; blob: Blob; /** vidnost predloge (0-2), da se ob nadaljevanju vrne */ help?: 0 | 1 | 2 }
export const MAX_DRAWINGS = 60;

const DB = 'jezkov-kviz-risbe', ST = 'risbe';
let opening: Promise<IDBDatabase | null> | null = null;
const mem = new Map<string, Drawing>();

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

function run<T>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | undefined> {
  return db().then((d) => new Promise<T | undefined>((res, rej) => {
    if (!d) { res(undefined); return; }
    try {
      const rq = f(d.transaction(ST, mode).objectStore(ST));
      rq.onsuccess = () => res(rq.result);
      rq.onerror = () => rej(rq.error);
    } catch (e) { rej(e); }
  }));
}

async function all(): Promise<Drawing[]> {
  try {
    const r = await run<Drawing[]>('readonly', (s) => s.getAll() as IDBRequest<Drawing[]>);
    if (r) return r;
  } catch { /* nazaj na pomnilnik */ }
  return [...mem.values()];
}

export async function listDrawings(): Promise<Drawing[]> {
  return (await all()).sort((a, b) => b.ts - a.ts);
}
export async function getDrawing(id: string): Promise<Drawing | undefined> {
  return (await all()).find((d) => d.id === id);
}
export async function countDrawings(): Promise<number> { return (await all()).length; }

/** 'ok' = shranjeno, 'full' = galerija je polna, 'fail' = shranjevanje ni uspelo. `over` dovoli eno risbo čez mejo (pot v galerijo, kjer se naredi prostor). */
export async function putDrawing(d: Drawing, over = false): Promise<'ok' | 'full' | 'fail'> {
  const cur = await all();
  if (!over && cur.length >= MAX_DRAWINGS && !cur.some((x) => x.id === d.id)) return 'full';
  try {
    const r = await run('readwrite', (s) => s.put(d));
    if (r === undefined) mem.set(d.id, d);
    return 'ok';
  } catch { return 'fail'; }
}
export async function removeDrawing(id: string): Promise<void> {
  mem.delete(id);
  try { await run('readwrite', (s) => s.delete(id)); } catch { /* ni shrambe */ }
}
export async function clearDrawings(): Promise<void> {
  mem.clear();
  try { await run('readwrite', (s) => s.clear()); } catch { /* ni shrambe */ }
}
export const newId = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
