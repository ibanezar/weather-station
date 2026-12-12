/*
 * tools/test_cam_worker.mjs — worker kamere (cam-worker/worker.js) v pravi kodi, lažen R2:
 *   - brez secreta CAM_TOKEN je nalaganje zaprto (503), napačen/manjkajoč žeton 401, nič se ne zapiše,
 *   - samo image/jpeg: tip 415, prevelika slika 413 (tudi brez Content-Length), ne-JPEG 400,
 *   - uspešno nalaganje zapiše latest.jpg in arhiv po ljubljanskem času (poletni/zimski čas, polnoč),
 *   - GET /latest.jpg (Cache-Control 60 s, ETag, If-None-Match -> 304), /latest.json (updated, size, age_s),
 *   - CORS samo za meteorec.si, ne-dovoljen izvor ne dobi glave,
 *   - neuspel zapis arhiva nalaganja ne podre, neuspel zapis latest.jpg je 502,
 *   - temen signal (X-Cam-Dark): žeton velja, slike ne shrani, zapiše samo seen.json, latest.json pove seen/dark.
 * Poganjanje: node tools/test_cam_worker.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { mock } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// Kopija kot .mjs, da test ne zavisi od tega, ali Node zazna module v .js brez package.json "type".
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cam-'));
const file = path.join(dir, 'worker.mjs');
fs.copyFileSync(path.join(ROOT, 'cam-worker', 'worker.js'), file);
const mod = await import(pathToFileURL(file).href);

class FakeR2 {
  constructor() { this.store = new Map(); this.failKeys = new Set(); }
  async put(key, value, opts) {
    if (this.failKeys.has(key) || [...this.failKeys].some(k => k === '*' || (k.endsWith('*') && key.startsWith(k.slice(0, -1))))) throw new Error('r2 down');
    const bytes = new Uint8Array(await new Response(value).arrayBuffer());
    const etag = crypto.createHash('md5').update(bytes).digest('hex');
    this.store.set(key, { bytes, etag, uploaded: new Date(), contentType: opts?.httpMetadata?.contentType });
  }
  meta(key, rec) {
    return { key, size: rec.bytes.length, uploaded: rec.uploaded, httpEtag: `"${rec.etag}"`, etag: rec.etag };
  }
  async head(key) { const r = this.store.get(key); return r ? this.meta(key, r) : null; }
  async get(key, opts) {
    const r = this.store.get(key);
    if (!r) return null;
    const m = this.meta(key, r);
    const inm = opts?.onlyIf?.get?.('If-None-Match');
    if (inm && inm === m.httpEtag) return m; // pogoj ni izpolnjen: objekt brez telesa (kot R2)
    return { ...m, body: new Response(r.bytes).body };
  }
}

const r2 = new FakeR2();
const env = { CAM_R2: r2, CAM_TOKEN: 'tok-' + 'x'.repeat(40), ALLOWED_ORIGINS: 'https://meteorec.si' };
let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };

function jpeg(n = 5000, fill = 7) {
  const b = new Uint8Array(n).fill(fill);
  b[0] = 0xff; b[1] = 0xd8; b[2] = 0xff; b[3] = 0xe0;
  b[n - 2] = 0xff; b[n - 1] = 0xd9;
  return b;
}
const send = (p, init = {}, e = env) => mod.default.fetch(new Request('https://cam.test' + p, init), e);
const upload = (body, headers = {}, e = env) => send('/upload', {
  method: 'POST',
  headers: { 'X-Cam-Token': env.CAM_TOKEN, 'Content-Type': 'image/jpeg', ...headers },
  body,
}, e);

// ── zaprtost in avtorizacija ──
check((await upload(jpeg(), {}, { ...env, CAM_TOKEN: undefined })).status === 503, 'brez secreta CAM_TOKEN je nalaganje zaprto (503)');
check((await upload(jpeg(), { 'X-Cam-Token': 'napacen' })).status === 401, 'napačen žeton: 401');
check((await upload(jpeg(), { 'X-Cam-Token': '' })).status === 401, 'prazen žeton: 401');
{
  const h = { 'Content-Type': 'image/jpeg' };
  check((await send('/upload', { method: 'POST', headers: h, body: jpeg() })).status === 401, 'brez glave X-Cam-Token: 401');
}
check((await send('/upload', { method: 'GET' })).status === 405, 'GET /upload: 405');
check(r2.store.size === 0, 'po zavrnjenih zahtevah ni v R2 nič');

// ── vsebina ──
check((await upload(jpeg(), { 'Content-Type': 'text/plain' })).status === 415, 'tip, ki ni image/jpeg: 415');
check((await upload(jpeg(), { 'Content-Type': 'image/png' })).status === 415, 'image/png: 415');
check((await upload(jpeg(2 * 1024 * 1024 + 1))).status === 413, 'večje od 2 MB: 413');
{
  // brez Content-Length (pretok): meja se uveljavi med branjem
  const big = jpeg(2 * 1024 * 1024 + 4096);
  const stream = new ReadableStream({ start(c) { for (let i = 0; i < big.length; i += 65536) c.enqueue(big.slice(i, i + 65536)); c.close(); } });
  const res = await send('/upload', {
    method: 'POST', duplex: 'half', headers: { 'X-Cam-Token': env.CAM_TOKEN, 'Content-Type': 'image/jpeg' }, body: stream,
  });
  check(res.status === 413, 'večje od 2 MB brez Content-Length (pretok): 413');
}
check((await upload(jpeg(2 * 1024 * 1024))).status === 200, 'natanko 2 MB je še sprejeto');
r2.store.clear();
{
  const notJpeg = new Uint8Array(5000).fill(1);
  check((await upload(notJpeg)).status === 400, 'telo brez JPEG začetka: 400');
  check((await upload(new Uint8Array(0))).status === 400, 'prazno telo: 400');
  check((await upload(jpeg(200))).status === 400, 'premajhno telo (< 1 kB): 400');
  check(r2.store.size === 0, 'nobeden neveljaven vnos ni v R2');
}

// ── uspešno nalaganje in ime arhiva (ljubljanski čas) ──
mock.timers.enable({ apis: ['Date'], now: Date.parse('2026-07-15T10:05:30Z') }); // CEST, UTC+2
{
  const body = jpeg(8000, 9);
  const res = await upload(body);
  const j = await res.json();
  check(res.status === 200 && j.ok === true && j.size === 8000, 'veljavna slika: 200 {ok, size}');
  check(j.key === 'archive/2026/07/15/1205.jpg', 'arhiv po poletnem času: 10:05 UTC = 12:05 (' + j.key + ')');
  check(r2.store.has('latest.jpg') && r2.store.has('archive/2026/07/15/1205.jpg'), 'zapisana latest.jpg in arhiv');
  check(r2.store.get('latest.jpg').contentType === 'image/jpeg', 'content-type v R2 je image/jpeg');
  check(Buffer.from(r2.store.get('latest.jpg').bytes).equals(Buffer.from(body)), 'shranjeni bajti so enaki poslanim');
}
mock.timers.setTime(Date.parse('2026-12-11T23:30:00Z')); // CET, UTC+1, čez polnoč
{
  const j = await (await upload(jpeg(6000))).json();
  check(j.key === 'archive/2026/12/12/0030.jpg', 'arhiv po zimskem času čez polnoč: 23:30 UTC = 00:30 naslednji dan (' + j.key + ')');
}
mock.timers.setTime(Date.parse('2026-12-11T23:00:00Z')); // ura 00:00 ne sme postati »2400«
{
  const j = await (await upload(jpeg(6000))).json();
  check(j.key === 'archive/2026/12/12/0000.jpg', 'polnoč je 0000, ne 2400 (' + j.key + ')');
}

// ── branje ──
mock.timers.setTime(Date.now() + 90_000);
{
  const res = await send('/latest.jpg', { headers: { Origin: 'https://meteorec.si' } });
  const buf = Buffer.from(await res.arrayBuffer());
  check(res.status === 200 && res.headers.get('Content-Type') === 'image/jpeg', 'GET /latest.jpg: 200 image/jpeg');
  check(res.headers.get('Cache-Control') === 'public, max-age=60', 'Cache-Control: public, max-age=60');
  check(buf.length === 6000 && buf[0] === 0xff, 'telo je zadnja poslana slika');
  const etag = res.headers.get('ETag');
  check(!!etag, 'ETag je nastavljen');
  const again = await send('/latest.jpg', { headers: { 'If-None-Match': etag } });
  check(again.status === 304, 'If-None-Match z veljavnim ETag: 304');
  check(res.headers.get('Access-Control-Allow-Origin') === 'https://meteorec.si', 'CORS: meteorec.si dovoljen');
  check((await send('/latest.jpg', { method: 'HEAD' })).status === 200, 'HEAD /latest.jpg: 200');
}
{
  const res = await send('/latest.json', { headers: { Origin: 'https://meteorec.si' } });
  const j = await res.json();
  check(res.status === 200 && typeof j.updated === 'string' && !Number.isNaN(Date.parse(j.updated)), 'latest.json: updated je ISO čas');
  check(j.size === 6000, 'latest.json: size = velikost zadnje slike');
  check(j.age_s >= 90 && j.age_s <= 91, 'latest.json: age_s = starost ob odgovoru (' + j.age_s + ')');
  check(res.headers.get('Access-Control-Allow-Origin') === 'https://meteorec.si', 'latest.json: CORS za meteorec.si');
}
{
  const res = await send('/latest.json', { headers: { Origin: 'https://example.com' } });
  check(res.status === 200 && !res.headers.get('Access-Control-Allow-Origin'), 'tuj izvor ne dobi Access-Control-Allow-Origin');
  const pre = await send('/latest.json', { method: 'OPTIONS', headers: { Origin: 'https://meteorec.si' } });
  check(pre.status === 204 && pre.headers.get('Access-Control-Allow-Origin') === 'https://meteorec.si', 'OPTIONS: 204 za meteorec.si');
  const up = await upload(jpeg(), {}, env);
  check(!up.headers.get('Access-Control-Allow-Origin'), 'odgovor /upload nima CORS (samo telefon)');
}
check((await send('/neznano')).status === 404, 'neznana pot: 404');
check((await send('/latest.jpg', { method: 'POST', body: 'x' })).status === 405, 'POST /latest.jpg: 405');

// ── temna slika: telefon samo javi, da je živ ──
{
  const before = new Map([...r2.store].map(([k, v]) => [k, v.bytes.length]));
  const archiveBefore = [...r2.store.keys()].filter(k => k.startsWith('archive/')).length;
  const hdr = (v, extra = {}) => ({ 'X-Cam-Dark': v, ...extra });
  check((await upload(new Uint8Array(0), hdr('3'), { ...env, CAM_TOKEN: undefined })).status === 503, 'temen signal brez secreta: 503');
  check((await upload(new Uint8Array(0), hdr('3', { 'X-Cam-Token': 'napacen' }))).status === 401, 'temen signal z napačnim žetonom: 401 (žeton velja tudi tu)');
  for (const bad of ['abc', '-1', '256', '1.5', '', '1000', '3 4']) {
    check((await upload(new Uint8Array(0), hdr(bad))).status === 400, `temen signal z neveljavno vrednostjo »${bad}«: 400`);
  }
  check(!r2.store.has('seen.json'), 'zavrnjeni temni signali ne zapišejo ničesar');

  mock.timers.setTime(Date.parse('2026-12-12T09:00:00Z'));
  const res = await upload(new Uint8Array(0), hdr('4', { 'Content-Type': 'text/plain' }));
  const j = await res.json();
  check(res.status === 200 && j.ok === true && j.dark === 4 && j.stored === false, 'temen signal: 200 {ok, dark, stored:false} (tip in telo se ne preverjata)');
  check(r2.store.has('seen.json'), 'temen signal zapiše seen.json');
  check(r2.store.get('latest.jpg').bytes.length === before.get('latest.jpg'), 'temen signal ne povozi latest.jpg');
  check([...r2.store.keys()].filter(k => k.startsWith('archive/')).length === archiveBefore, 'temen signal ne doda v arhiv');
  check((await upload(new Uint8Array(0), hdr('0'))).status === 200 && (await upload(new Uint8Array(0), hdr('255'))).status === 200, 'meji 0 in 255 sta veljavni');

  // latest.json: novejši temen stik, starejša slika
  mock.timers.setTime(Date.parse('2026-12-12T09:10:00Z'));
  await upload(new Uint8Array(0), hdr('7'));
  mock.timers.setTime(Date.parse('2026-12-12T09:12:00Z'));
  const lj = await (await send('/latest.json')).json();
  check(lj.seen_age_s === 120 && lj.dark === 7, 'latest.json: seen = zadnji temen stik (starost 120 s), dark = 7 (' + JSON.stringify(lj) + ')');
  check(lj.age_s > lj.seen_age_s, 'latest.json: age_s (zadnja prava slika) ostane starejši od seen_age_s');

  // nova prava slika je novejša od temnega signala: dark = null
  mock.timers.setTime(Date.parse('2026-12-12T09:15:00Z'));
  check((await upload(jpeg(7000))).status === 200, 'prava slika po temnem signalu je sprejeta');
  mock.timers.setTime(Date.parse('2026-12-12T09:16:00Z'));
  const lj2 = await (await send('/latest.json')).json();
  check(lj2.dark === null && lj2.seen_age_s === 60 && lj2.age_s === 60, 'po novi sliki: dark = null, seen = updated (' + JSON.stringify(lj2) + ')');

  // pokvarjen seen.json ne podre latest.json
  r2.store.set('seen.json', { bytes: new TextEncoder().encode('{ne json'), etag: 'x', uploaded: new Date(), contentType: 'application/json' });
  const lj3 = await send('/latest.json');
  check(lj3.status === 200 && (await lj3.json()).dark === null, 'pokvarjen seen.json: latest.json še vedno 200');
  // seen.json ni na voljo javno
  check((await send('/seen.json')).status === 404, '/seen.json ni javna pot (404)');
}

// ── prazen bucket ──
{
  const empty = { ...env, CAM_R2: new FakeR2() };
  check((await send('/latest.jpg', {}, empty)).status === 404, 'brez slike: /latest.jpg 404');
  check((await send('/latest.json', {}, empty)).status === 404, 'brez slike: /latest.json 404');
}

// ── odpoved R2 ──
{
  const flaky = new FakeR2();
  flaky.failKeys.add('archive/*');
  const res = await upload(jpeg(), {}, { ...env, CAM_R2: flaky });
  const j = await res.json();
  check(res.status === 200 && j.archive === false && flaky.store.has('latest.jpg'), 'arhiv odpove, latest.jpg je zapisana: 200 z archive:false');
  const down = new FakeR2();
  down.failKeys.add('*');
  check((await upload(jpeg(), {}, { ...env, CAM_R2: down })).status === 502, 'latest.jpg se ne zapiše: 502');
}
mock.timers.reset();

if (fails) { console.error(`\n${fails} napak`); process.exit(1); }
console.log('\nvse v redu');
