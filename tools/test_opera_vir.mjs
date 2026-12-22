/*
 * tools/test_opera_vir.mjs — izpad evropskega radarskega vira (OPERA) mora biti viden v /health.
 * Novembra 2026 se je arhiv preselil; stari naslov je vračal prazen seznam z 200, slika je
 * nastajala naprej samo iz ARSO, opravilo pa je javljalo »v redu«. Požene PRAVI worker.js
 * z lažnim omrežjem in prebere, kaj opravilo zapiše.
 * Poganjanje: node tools/test_opera_vir.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
src = src.replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
src += '\nexport { _cronBeat as __beat, _cronRenderRadarComposite as __render, OPERA_S3 as __s3 };\n';
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'opera-'));
fs.writeFileSync(path.join(dir, 'worker.mjs'), src);

let napake = 0;
const ok = (p, ime) => { console.log(`${p ? 'ok  ' : 'NAPAKA'} ${ime}`); if (!p) napake++; };
const zig = (min) => new Date(Date.now() - min * 60000).toISOString().replace(/[-:]/g, '').slice(0, 13);

async function zdravje(starostMin) {
  const klici = [];
  globalThis.fetch = async (u) => {
    const url = String(u && u.url || u);
    klici.push(url);
    if (!url.includes('list-type=2')) return new Response('', { status: 404 });
    const s = starostMin == null ? null : zig(starostMin);
    const k = s ? `<Key>${s.slice(0, 4)}/${s.slice(4, 6)}/${s.slice(6, 8)}/OPERA/COMP/OPERA@${s}@0@DBZH.tiff</Key>` : '';
    return new Response(`<ListBucketResult>${k}</ListBucketResult>`, { status: 200 });
  };
  const m = await import(`${pathToFileURL(path.join(dir, 'worker.mjs')).href}?t=${starostMin}`);   // svež modul: seznam ključev ima memo
  const kv = new Map();
  const env = {
    COUNTER_KV: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v); } },
    PHOTOS_R2: { get: async () => null, put: async () => {}, delete: async () => {}, list: async () => ({ objects: [], truncated: false }) },
  };
  await m.__beat(env, 'radar_composite', () => m.__render(env));
  return { z: JSON.parse(kv.get('cron:health:radar_composite')), klici, s3: m.__s3 };
}

const prazen = await zdravje(null);
ok(prazen.klici.some((u) => u.startsWith(prazen.s3)), 'opravilo vpraša nastavljeni arhiv');
ok(prazen.z.ok === false && /OPERA/.test(prazen.z.err), 'prazen arhiv = opravilo javi izpad OPERE');
const star = await zdravje(110);
ok(star.z.ok === false && /zadnji posnetek/.test(star.z.err), '110 min star posnetek = izpad');
const svez = await zdravje(12);
ok(svez.z.ok === true, 'svež posnetek = v redu');
ok(!/cloudferro/.test(prazen.s3), 'stari, prazni naslov se ne vrne');

fs.rmSync(dir, { recursive: true, force: true });
console.log(napake ? `\n${napake} napak` : '\nVse v redu');
process.exit(napake ? 1 : 0);
