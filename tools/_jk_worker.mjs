/* Pravi worker.js z lažnim R2 (pogoji onlyIf, customMetadata, strani po 1000) za preizkuse galerije Ježkovega kviza. */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export async function jkWorker() {
  const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8').replace('import { DurableObject } from "cloudflare:workers";',
    'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'jk-')), 'worker.mjs');
  fs.writeFileSync(file, src);
  const mod = await import(pathToFileURL(file).href);
  const store = new Map(), kvm = new Map();
  let n = 0;
  const bytes = async (v) => (typeof v === 'string' ? Buffer.from(v) : Buffer.from(await new Response(v).arrayBuffer()));
  const obj = (k, o) => o && { key: k, etag: o.etag, size: o.body.length, customMetadata: o.meta, body: o.body, text: async () => o.body.toString(), arrayBuffer: async () => new Uint8Array(o.body).buffer };
  const r2 = {
    head: async (k) => obj(k, store.get(k)) || null,
    get: async (k) => obj(k, store.get(k)) || null,
    put: async (k, v, o = {}) => {
      const body = await bytes(v), cur = store.get(k), c = o.onlyIf;
      if (c instanceof Headers ? c.get('If-None-Match') === '*' && cur : c?.etagMatches && cur?.etag !== c.etagMatches) return null;
      store.set(k, { body, meta: o.customMetadata || {}, etag: createHash('md5').update(body).update(String(++n)).digest('hex') });
      return obj(k, store.get(k));
    },
    delete: async (k) => { store.delete(k); },
    list: async ({ prefix = '', cursor }) => {
      const all = [...store.keys()].filter((k) => k.startsWith(prefix)).sort(), i = Number(cursor || 0), page = all.slice(i, i + 1000);
      return { objects: page.map((k) => obj(k, store.get(k))), truncated: i + 1000 < all.length, cursor: String(i + 1000) };
    },
  };
  const env = { PHOTOS_R2: r2, COUNTER_KV: { get: async (k) => kvm.get(k) ?? null, put: async (k, v) => { kvm.set(k, v); } } };
  const waits = [];
  const ctx = { waitUntil: (p) => waits.push(p), passThroughOnException() {} };
  return { mod, env, store, waits, ctx, fetch: (req) => mod.default.fetch(req, env, ctx) };
}
