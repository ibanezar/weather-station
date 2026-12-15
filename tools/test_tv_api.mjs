/*
 * tools/test_tv_api.mjs — pot meteorec.si/tv-api/* v PRAVEM worker.js (lažen fetch in KV):
 *   - dovoljene končne točke (TV_API_PATHS) se prepišejo na običajno pot (/tv-api/napoved-om → /napoved-om),
 *   - vse ostalo (druge poti, POST, pobeg iz poti) je 404 in ne pride do obdelave v workerju,
 *   - stran /tv/ (tv/tv.js) kliče samo končne točke s tega seznama,
 *   - pot v wrangler.toml je na meteorec.si/tv-api/* (route brez nje bi pot pustil pri GitHub Pages).
 * Poganjanje: node tools/test_tv_api.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
src = src.replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tvapi-'));
const file = path.join(dir, 'worker.mjs');
fs.writeFileSync(file, src);
const mod = await import(pathToFileURL(file).href);

const upstream = [];
globalThis.fetch = async (u) => {
  upstream.push(String(u));
  return new Response(JSON.stringify({ hourly: { time: [] }, daily: { time: [] } }), { status: 200, headers: { 'Content-Type': 'application/json' } });
};
const kvm = new Map();
const env = { COUNTER_KV: { get: async k => kvm.get(k) ?? null, put: async (k, v) => { kvm.set(k, v); }, delete: async k => { kvm.delete(k); } } };
const ctx = { waitUntil() {}, passThroughOnException() {} };
let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };
const call = (p, method = 'GET') => mod.default.fetch(new Request('https://meteorec.si' + p, { method, headers: { Referer: 'https://meteorec.si/tv/' } }), env, ctx);

// ── dovoljena končna točka se prepiše in doseže pravo obdelavo ──
upstream.length = 0;
let r = await call('/tv-api/napoved-om');
check(r.status === 200, '/tv-api/napoved-om vrne 200');
check(upstream.some(u => u.startsWith('https://api.open-meteo.com/v1/forecast')), '/tv-api/napoved-om doseže obdelavo /napoved-om (klic Open-Meteo)');
check(!!(await r.json()).hourly, 'odgovor je napoved');

// ── vse ostalo je 404 in ne doseže workerja ──
for (const p of ['/tv-api/premium/subscribers', '/tv-api/anketa/rezultati', '/tv-api/365-0/stat', '/tv-api/crnivec-drsi', '/tv-api/hourly/../anketa', '/tv-api//napoved-om', '/tv-api/napoved-om/x', '/tv-api']) {
  upstream.length = 0;
  r = await call(p);
  const body = await r.text();
  check(r.status === 404 || r.status === 301 || r.status === 308 || p === '/tv-api', p + ' ni dosegljiv prek /tv-api (' + r.status + ')');
  check(upstream.length === 0 || p === '/tv-api', p + ' ne sproži nobenega klica navzven');
  void body;
}
for (const m of ['POST', 'PUT', 'DELETE']) {
  upstream.length = 0;
  r = await call('/tv-api/napoved-om', m);
  check(r.status === 404 && upstream.length === 0, m + ' /tv-api/napoved-om je 404');
}

// ── stran, odprta po http:// (televizorji), ni zavrnjena ──
for (const h of [{ Origin: 'http://meteorec.si' }, { Referer: 'http://meteorec.si/tv/' }]) {
  r = await mod.default.fetch(new Request('https://meteorec.si/tv-api/napoved-om', { headers: h }), env, ctx);
  check(r.status === 200, 'http:// izvor ' + JSON.stringify(h) + ' dobi 200 (' + r.status + ')');
}

// ── običajna pot (workers.dev) deluje nespremenjeno ──
upstream.length = 0;
r = await call('/napoved-om');
check(r.status === 200 && upstream.length === 1, 'pot brez predpone deluje kot prej');

// ── stran /tv/ kliče samo končne točke s seznama ──
const wsrc = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
const list = JSON.parse(wsrc.match(/const TV_API_PATHS = (\[[^\]]*\]);/)[1]);
const tv = fs.readFileSync(path.join(ROOT, 'tv/tv.js'), 'utf8');
const used = new Set();
for (const m of tv.matchAll(/api\('(\/[^'?]*)/g)) used.add(m[1]);
for (const m of tv.matchAll(/base\(\)\+'(\/[^'?]*)/g)) used.add(m[1]);
check(used.size >= 6, 'tv.js kliče ' + used.size + ' končnih točk');
for (const u of used) check(list.includes(u), 'tv.js kliče ' + u + ' in je na seznamu TV_API_PATHS');

// ── wrangler.toml ──
const toml = fs.readFileSync(path.join(ROOT, 'wrangler.toml'), 'utf8');
const head = toml.split(/^\[/m)[0];
check(/pattern\s*=\s*"meteorec\.si\/tv-api\/\*"/.test(head) && /zone_name\s*=\s*"meteorec\.si"/.test(head), 'wrangler.toml: route meteorec.si/tv-api/* (na vrhu, ne v tabeli)');
// Faza 2 (15. 12. 2026): workers.dev je izklopljen, vsi odjemalci kličejo api.meteorec.si. Vrstica je izrecna
// (ne samo izpuščena), da je odločitev vidna; povratek = `workers_dev = true` in ponovna objava.
check(/^workers_dev\s*=\s*false\s*$/m.test(head), 'wrangler.toml: workers_dev = false (workers.dev izklopljen)');
check(!/^workers_dev\s*=\s*true\s*$/m.test(head), 'wrangler.toml: workers_dev ni true');
check(/pattern\s*=\s*"api\.meteorec\.si\/\*"/.test(head), 'wrangler.toml: route api.meteorec.si/* (edini javni naslov workerja)');
// Nobena skripta strani /tv/ ne sme več imeti vira na workers.dev (televizorji so v zadnjem koraku ostali brez njega).
check(!/\.workers\.dev/.test(tv.replace(/\/\*[\s\S]*?\*\//g, '')), 'tv/tv.js: v kodi ni naslova workers.dev (komentarji se ne štejejo)');
check(/https:\/\/api\.meteorec\.si/.test(tv), 'tv/tv.js: vir https://api.meteorec.si');

console.log(fails ? '\n' + fails + ' NAPAK' : '\nvse v redu');
process.exit(fails ? 1 : 0);
