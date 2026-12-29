/*
 * tools/test_karte_kvota.mjs — poraba Open-Meteo pri kartah v PRAVEM worker.js (lažni viri in KV, premaknjena ura):
 * karta se izdela največ na 3 ure, izpad GeoSphere ne prenese znova mreže Open-Meteo, porabljena dnevna kvota ne čaka in ne ponavlja,
 * shranjena karta se postreže takoj, vse tri karte pa začnejo na isti 3-urni mreži.
 * Poganjanje: node tools/test_karte_kvota.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8').replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'karte-')), 'worker.mjs');
fs.writeFileSync(file, src);
const mod = await import(pathToFileURL(file).href);

const H = 3600000, MIN = 60000, start = Date.UTC(2026, 11, 28, 13, 20), T0 = Date.UTC(2026, 11, 28, 12);
let now = start, napak = 0, brezRoka = 0, klici = 0, tocke = 0, geo = 0, om = 200, gs = 200, kv = new Map(), ozadje = [];
Date.now = () => now;
const roki = []; AbortSignal.timeout = ms => { roki.push(ms); return new AbortController().signal; };
const ok = (c, m) => { if (!c) { napak++; console.error('✗ ' + m); } };
const ure = () => Array.from({ length: 72 }, (_, i) => new Date(Math.floor(now / (24 * H)) * 24 * H + i * H).toISOString().slice(0, 16));
globalThis.fetch = async (x, init) => {
  const u = String(x), T = ure();
  if (u.includes('api.open-meteo.com')) {
    const q = new URL(u).searchParams, n = q.get('latitude').split(',').length, vars = q.get('hourly').split(','), modeli = q.get('models').split(',');
    klici++;
    if (om !== 200) return new Response(JSON.stringify({ error: true, reason: 'Daily API request limit exceeded. Please try again tomorrow.' }), { status: om });
    tocke += n * Math.max(1, vars.length * modeli.length / 10);   // utež Open-Meteo: točke × (spremenljivke × modeli / 10), najmanj 1 na točko
    const hourly = { time: T };
    vars.forEach(v => (modeli.length > 1 ? modeli.map(m => v + '_' + m) : [v]).forEach(k => { hourly[k] = T.map(() => 1); }));
    return new Response(JSON.stringify(Array.from({ length: n }, () => ({ elevation: 400, hourly }))), { status: 200 });
  }
  geo++; if (!(init && init.signal)) brezRoka++;
  if (gs !== 200) return new Response('x', { status: gs });
  const n = u.split('lat_lon=').length - 1, p = {};
  u.match(/parameters=([^&]+)/)[1].split(',').forEach(k => { p[k] = { data: T.map(() => 1) }; });
  return new Response(JSON.stringify({ reference_time: T[0] + ':00Z', timestamps: T.map(t => t + ':00Z'),
    features: Array.from({ length: n }, () => ({ properties: { parameters: p } })) }), { status: 200 });
};
const env = { COUNTER_KV: { get: async k => kv.has(k) ? JSON.parse(kv.get(k)) : null, put: async (k, v) => { kv.set(k, v); } } };
const ctx = { waitUntil: p => ozadje.push(p), passThroughOnException() {} };
const get = async p => {
  klici = 0; geo = 0; ozadje = [];
  const r = await mod.default.fetch(new Request('https://api.meteorec.si' + p, { headers: { Origin: 'https://meteorec.si' } }), env, ctx);
  const j = await r.json(); await Promise.all(ozadje);
  return { s: r.status, j, klici, geo };
};
const KARTE = ['/modeli-karta.json', '/modeli-karta2.json', '/sneg-karta.json'];
let r;

for (const p of KARTE) {
  now = start; r = await get(p);
  ok(r.s === 200 && r.klici === 4, p + ': prva izdelava prenese mrežo');
  ok(r.j.t0 === T0, p + ': začetek na 3-urni mreži');
  now = start + 3 * H - MIN; r = await get(p); ok(r.klici === 0 && !r.j.refreshing, p + ': do 3 ur brez novega prenosa');
  now = start + 3 * H + MIN; r = await get(p); ok(r.j.refreshing && r.j.t0 === T0 && r.klici === 4, p + ': potekla karta se postreže takoj in osveži v ozadju');
}

// cel dan z obiskom vsakih 15 minut
kv = new Map(); tocke = 0;
for (now = start; now < start + 24 * H; now += 15 * MIN) for (const p of KARTE) await get(p);
console.log('Uteženih klicev Open-Meteo na dan ob stalnem obisku: ' + Math.round(tocke));
ok(tocke <= 8 * (560 + 560 + 1008), 'največ 8 izdelav vsake karte na dan');

// GeoSphere odpove: ponavlja se samo GeoSphere, polja Open-Meteo ostanejo
for (const p of KARTE.slice(0, 2)) {
  kv = new Map(); now = start; gs = 503;
  r = await get(p); ok(r.j.failed.join() === 'geosphere' && r.j.models.icon_d2, p + ': karta brez C-LAEF');
  now += 4 * MIN; r = await get(p); ok(r.klici === 0 && r.geo === 0, p + ': nepopolna karta velja 5 min');
  now += 2 * MIN; r = await get(p); ok(r.klici === 0 && r.geo > 0 && r.j.models.icon_d2, p + ': ponovi se samo GeoSphere');
  gs = 200; now += 6 * MIN; await get(p); r = await get(p);
  ok(r.j.models.claef && r.j.models.icon_d2 && !r.j.failed.length && r.j.generated === start, p + ': C-LAEF se doda, starost karte ostane');
}

// porabljena dnevna kvota: en klic brez čakanja; shranjena karta se postreže takoj
kv = new Map(); now = start; om = 429;
const t = performance.now();
r = await get('/modeli-karta.json');
ok(r.klici === 1 && performance.now() - t < 1000 && /Daily/.test(r.j.errors.join()), 'dnevna kvota: brez ponavljanja in čakanja, razlog je viden');
now += 6 * MIN; r = await get('/modeli-karta.json'); ok(r.j.refreshing && r.j.models.claef, 'nepopolna karta se postreže takoj');
om = 200; now += 6 * MIN; await get('/modeli-karta.json'); r = await get('/modeli-karta.json');
ok(r.j.models.icon_d2 && !r.j.failed.length, 'po vrnitvi vira je karta popolna');

// Cloudflare delo v ozadju prekine 30 s po odgovoru: osvežitev, ki se ne shrani, se ne sme ponoviti ob vsakem obisku
for (const p of KARTE) {
  kv = new Map(); now = start; await get(p);
  const shrani = env.COUNTER_KV.put; env.COUNTER_KV.put = async (k, v) => { if (/_poskus$/.test(k)) kv.set(k, v); };
  now = start + 3 * H + MIN; r = await get(p); ok(r.klici === 4, p + ': potekla karta sproži osvežitev');
  now += MIN; r = await get(p); ok(r.klici === 0 && r.geo === 0 && r.j.refreshing && r.s === 200, p + ': prekinjena osvežitev se ne ponovi takoj');
  now += 5 * MIN; r = await get(p); ok(r.klici === 4, p + ': po 5 min se poskusi znova');
  env.COUNTER_KV.put = shrani;
}
roki.length = 0; kv = new Map(); now = start; await get('/modeli-karta.json');
ok(roki.length === 1 && roki[0] <= 20000, 'en rok za ves prenos GeoSphere, s časom za shranjevanje pred prekinitvijo po 30 s (' + roki + ')');
ok(brezRoka === 0,'klic GeoSphere ima časovni rok');
ok(/const SG_SLO_MAX_AGE_MS = 4 \* 3600 \* 1000;/.test(src), 'obvestilo »sneži« sprejme karto do konca njenega roka');
console.log(napak ? napak + ' napak' : 'Karte in kvota: vse v redu.');
process.exit(napak ? 1 : 0);
