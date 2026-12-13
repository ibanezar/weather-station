/*
 * tools/test_cam_worker.mjs — worker kamere (cam-worker/worker.js) v pravi kodi, lažen R2:
 *   - brez secreta CAM_TOKEN je nalaganje zaprto (503), napačen/manjkajoč žeton 401, nič se ne zapiše,
 *   - samo image/jpeg: tip 415, prevelika slika 413 (tudi brez Content-Length), ne-JPEG 400,
 *   - uspešno nalaganje zapiše latest.jpg in arhiv po ljubljanskem času (poletni/zimski čas, polnoč),
 *   - GET /latest.jpg (Cache-Control 60 s, ETag, If-None-Match -> 304), /latest.json (updated, size, age_s),
 *   - CORS samo za meteorec.si, ne-dovoljen izvor ne dobi glave,
 *   - neuspel zapis arhiva nalaganja ne podre, neuspel zapis latest.jpg je 502,
 *   - temen signal (X-Cam-Dark): žeton velja, slike ne shrani, zapiše samo seen.json, latest.json pove seen/dark,
 *   - časovni zdrs: admin končne točke (seznam dneva, slika iz arhiva, nalaganje mp4) z ločenim žetonom CAM_ADMIN_TOKEN,
 *     javni /timelapse.json in /timelapse/DATUM.mp4 z Range (206/416).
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
    this.lastGetOpts = opts;
    if (opts?.range) {
      const { offset, length } = opts.range;
      return { ...m, body: new Response(r.bytes.slice(offset, offset + length)).body };
    }
    return { ...m, body: new Response(r.bytes).body };
  }
  // R2 list: urejeno po ključu, `limit` na stran, cursor = ključ zadnjega objekta prejšnje strani.
  async list({ prefix = '', cursor, limit = 1000 } = {}) {
    this.listCalls = (this.listCalls || 0) + 1;
    const keys = [...this.store.keys()].filter(k => k.startsWith(prefix)).sort();
    const from = cursor ? keys.findIndex(k => k > cursor) : 0;
    const rest = from < 0 ? [] : keys.slice(from);
    const page = rest.slice(0, limit);
    return {
      objects: page.map(k => this.meta(k, this.store.get(k))),
      truncated: rest.length > limit,
      cursor: page.length ? page[page.length - 1] : undefined,
    };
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

// ── časovni zdrs: admin končne točke z ločenim žetonom ──
{
  const ADM = 'adm-' + 'y'.repeat(40);
  const aenv = { ...env, CAM_R2: new FakeR2(), CAM_ADMIN_TOKEN: ADM };
  const A = (p, init = {}, e = aenv, tok = ADM) => send(p, { ...init, headers: { 'X-Cam-Admin-Token': tok, ...(init.headers || {}) } }, e);
  const put = async (key, bytes) => aenv.CAM_R2.put(key, bytes, { httpMetadata: { contentType: 'image/jpeg' } });
  const mp4 = (n = 5000, fill = 3) => { const b = new Uint8Array(n).fill(fill); b.set([0, 0, 0, 0x18, 0x66, 0x74, 0x79, 0x70, 0x69, 0x73, 0x6f, 0x6d], 0); return b; };

  // zaprtost
  check((await send('/admin/day?datum=2026-12-12', {}, { ...env, CAM_ADMIN_TOKEN: undefined })).status === 503, 'admin brez secreta CAM_ADMIN_TOKEN: 503');
  check((await A('/admin/day?datum=2026-12-12', {}, aenv, 'napacen')).status === 401, 'admin z napačnim žetonom: 401');
  check((await send('/admin/day?datum=2026-12-12', {}, aenv)).status === 401, 'admin brez glave: 401');
  check((await A('/admin/day?datum=2026-12-12', {}, aenv, env.CAM_TOKEN)).status === 401, 'žeton telefona (CAM_TOKEN) NE odpre admin poti: 401');
  {
    const res = await send('/upload', { method: 'POST', headers: { 'X-Cam-Token': ADM, 'Content-Type': 'image/jpeg' }, body: jpeg() }, aenv);
    check(res.status === 401, 'admin žeton NE odpre nalaganja slik: 401');
  }
  check((await A('/admin/neznano')).status === 404, 'neznana admin pot (z veljavnim žetonom): 404');

  // seznam dneva
  for (const k of ['archive/2026/12/12/0905.jpg', 'archive/2026/12/12/0800.jpg', 'archive/2026/12/12/1215.jpg',
                   'archive/2026/12/11/2355.jpg', 'archive/2026/12/13/0000.jpg', 'archive/2026/12/12/skrito.txt']) await put(k, jpeg(3000));
  {
    const res = await A('/admin/day?datum=2026-12-12');
    const j = await res.json();
    check(res.status === 200 && j.datum === '2026-12-12', '/admin/day: 200 z datumom');
    check(JSON.stringify(j.frames.map(f => f.key)) === JSON.stringify(['archive/2026/12/12/0800.jpg', 'archive/2026/12/12/0905.jpg', 'archive/2026/12/12/1215.jpg']),
      '/admin/day: samo slike tistega dne, urejene po času (' + j.frames.map(f => f.key.slice(-8)).join(',') + ')');
    check(j.frames.every(f => f.size === 3000), '/admin/day: vsaka slika ima velikost');
    check(res.headers.get('Cache-Control') === 'no-store' && !res.headers.get('Access-Control-Allow-Origin'), '/admin/day: no-store in brez CORS');
  }
  for (const bad of ['', '2026-13-01', '2026-02-30', '12.12.2026', '2026-12-12/../x', '1999-01-01', '2026-1-1']) {
    check((await A('/admin/day?datum=' + encodeURIComponent(bad))).status === 400, `/admin/day z neveljavnim datumom »${bad}«: 400`);
  }
  check((await A('/admin/day')).status === 400, '/admin/day brez datuma: 400');
  check((await A('/admin/day?datum=2026-12-12', { method: 'POST', body: 'x' })).status === 405, 'POST /admin/day: 405');
  check((await (await A('/admin/day?datum=2026-12-20')).json()).frames.length === 0, 'dan brez slik: prazen seznam, ne napaka');
  {
    // več kot ena stran R2 (1000): seznam mora prebrati vse strani
    const big = new FakeR2();
    for (let i = 0; i < 1100; i++) big.store.set(`archive/2026/12/14/${String(Math.floor(i / 60)).padStart(2, '0')}${String(i % 60).padStart(2, '0')}.jpg`, { bytes: new Uint8Array(10), etag: 'e', uploaded: new Date() });
    const j = await (await A('/admin/day?datum=2026-12-14', {}, { ...aenv, CAM_R2: big })).json();
    check(j.frames.length === 1100 && big.listCalls === 2, 'seznam dneva prebere vse strani R2 (1100 slik v 2 klicih)');
  }

  // slika iz arhiva
  {
    const res = await A('/admin/archive?key=' + encodeURIComponent('archive/2026/12/12/0905.jpg'));
    const buf = Buffer.from(await res.arrayBuffer());
    check(res.status === 200 && res.headers.get('Content-Type') === 'image/jpeg' && buf.length === 3000 && buf[0] === 0xff, '/admin/archive: vrne sliko');
    check((await A('/admin/archive?key=' + encodeURIComponent('archive/2026/12/12/0001.jpg'))).status === 404, '/admin/archive: ni slike = 404');
    for (const bad of ['latest.jpg', 'seen.json', 'archive/../seen.json', 'archive/2026/12/12/0905.jpg/../../x', 'timelapse/2026-12-12.mp4', 'archive/2026/12/12/skrito.txt', '']) {
      check((await A('/admin/archive?key=' + encodeURIComponent(bad))).status === 400, `/admin/archive s ključem »${bad}«: 400 (samo slike iz arhiva)`);
    }
  }

  // nalaganje posnetka
  {
    const up = (body, d = '2026-12-12', init = {}) => A('/admin/timelapse?datum=' + d, { method: 'PUT', body, ...init });
    const body = mp4(6000);
    const res = await up(body);
    const j = await res.json();
    check(res.status === 200 && j.ok && j.key === 'timelapse/2026-12-12.mp4' && j.size === 6000, 'PUT /admin/timelapse: 200 {ok, key, size}');
    check(aenv.CAM_R2.store.get('timelapse/2026-12-12.mp4').contentType === 'video/mp4', 'posnetek se shrani kot video/mp4');
    check((await up(new Uint8Array(6000).fill(1))).status === 400, 'telo, ki ni MP4: 400');
    check((await up(mp4(200))).status === 400, 'premajhno telo: 400');
    check((await up(jpeg(6000))).status === 400, 'JPEG kot posnetek: 400');
    check((await up(mp4(6000), '2026-02-30')).status === 400, 'neveljaven datum: 400');
    check((await up(mp4(25 * 1024 * 1024 + 1))).status === 413, 'večje od 25 MB: 413');
    check((await up(mp4(6000), '2026-12-12', { method: 'POST' })).status === 405, 'POST namesto PUT: 405');
    {
      const big = mp4(25 * 1024 * 1024 + 8192);
      const stream = new ReadableStream({ start(c) { for (let i = 0; i < big.length; i += 65536) c.enqueue(big.slice(i, i + 65536)); c.close(); } });
      const r = await A('/admin/timelapse?datum=2026-12-12', { method: 'PUT', duplex: 'half', body: stream });
      check(r.status === 413, 'večje od 25 MB brez Content-Length (pretok): 413');
    }
    check((await A('/admin/timelapse?datum=2026-12-12', { method: 'PUT', body: mp4(6000) }, aenv, 'napacen')).status === 401, 'nalaganje posnetka z napačnim žetonom: 401');
    check(Buffer.from(aenv.CAM_R2.store.get('timelapse/2026-12-12.mp4').bytes).equals(Buffer.from(body)), 'zavrnjena nalaganja ne povozijo shranjenega posnetka');
    const flaky = new FakeR2(); flaky.failKeys.add('timelapse/*');
    check((await A('/admin/timelapse?datum=2026-12-12', { method: 'PUT', body: mp4(6000) }, { ...aenv, CAM_R2: flaky })).status === 500, 'odpoved R2 pri nalaganju: 500 (ne 200)');
  }

  // javni seznam in strežba
  {
    const pub = { ...aenv, CAM_R2: new FakeR2() };
    check((await (await send('/timelapse.json', {}, pub)).json()).days.length === 0, '/timelapse.json brez posnetkov: {days:[]} (ne 404)');
    for (const d of ['2026-12-10', '2026-12-12', '2026-12-11']) await pub.CAM_R2.put(`timelapse/${d}.mp4`, mp4(4000), { httpMetadata: { contentType: 'video/mp4' } });
    await pub.CAM_R2.put('timelapse/skrito.txt', new Uint8Array(5), {});
    await pub.CAM_R2.put('archive/2026/12/12/0905.jpg', jpeg(3000), {});
    const res = await send('/timelapse.json', { headers: { Origin: 'https://meteorec.si' } }, pub);
    const j = await res.json();
    check(res.status === 200 && j.days.map(d => d.date).join() === '2026-12-12,2026-12-11,2026-12-10', '/timelapse.json: najnovejši dan prvi, brez tujih ključev (' + j.days.map(d => d.date) + ')');
    check(j.days[0].url === '/timelapse/2026-12-12.mp4' && j.days[0].size === 4000, '/timelapse.json: url in velikost');
    check(res.headers.get('Access-Control-Allow-Origin') === 'https://meteorec.si' && res.headers.get('Cache-Control') === 'public, max-age=300', '/timelapse.json: CORS in predpomnilnik 5 min');
    check(!(await (await send('/timelapse.json', {}, pub)).text()).includes('archive'), '/timelapse.json ne izda poti arhiva');

    const full = await send('/timelapse/2026-12-12.mp4', { headers: { Origin: 'https://meteorec.si' } }, pub);
    const fb = Buffer.from(await full.arrayBuffer());
    check(full.status === 200 && full.headers.get('Content-Type') === 'video/mp4' && fb.length === 4000, 'GET posnetka: 200 video/mp4, cela datoteka');
    check(full.headers.get('Accept-Ranges') === 'bytes' && full.headers.get('Content-Length') === '4000', 'GET posnetka: Accept-Ranges in Content-Length');
    check(full.headers.get('Cross-Origin-Resource-Policy') === 'cross-origin' && full.headers.get('Cache-Control') === 'public, max-age=3600', 'GET posnetka: CORP in predpomnilnik');
    const head = await send('/timelapse/2026-12-12.mp4', { method: 'HEAD' }, pub);
    check(head.status === 200 && head.headers.get('Content-Length') === '4000', 'HEAD posnetka: 200 z velikostjo');

    const R = (r, d = '2026-12-12') => send(`/timelapse/${d}.mp4`, { headers: { Range: r } }, pub);
    let r = await R('bytes=0-99');
    check(r.status === 206 && r.headers.get('Content-Range') === 'bytes 0-99/4000' && (await r.arrayBuffer()).byteLength === 100, 'Range 0-99: 206, Content-Range 0-99/4000, 100 bajtov');
    r = await R('bytes=3900-');
    check(r.status === 206 && r.headers.get('Content-Range') === 'bytes 3900-3999/4000' && r.headers.get('Content-Length') === '100', 'Range od 3900 do konca: 206');
    r = await R('bytes=-50');
    check(r.status === 206 && r.headers.get('Content-Range') === 'bytes 3950-3999/4000', 'Range zadnjih 50 bajtov: 206');
    r = await R('bytes=3990-99999');
    check(r.status === 206 && r.headers.get('Content-Range') === 'bytes 3990-3999/4000', 'Range čez konec se skrajša na velikost: 206');
    r = await R('bytes=4000-');
    check(r.status === 416 && r.headers.get('Content-Range') === 'bytes */4000', 'Range za koncem: 416 z Content-Range */4000');
    r = await R('bytes=0-1,5-6');
    check(r.status === 200 && (await r.arrayBuffer()).byteLength === 4000, 'več območij naenkrat: celotna datoteka (200)');
    r = await R('items=0-5');
    check(r.status === 200, 'neznana enota Range: celotna datoteka (200)');
    r = await R('bytes=50-10');
    check(r.status === 200, 'Range z obrnjenim območjem: celotna datoteka (200)');
    check((await send('/timelapse/2026-12-09.mp4', {}, pub)).status === 404, 'posnetka ni: 404');
    check((await send('/timelapse/2026-02-30.mp4', {}, pub)).status === 404, 'neveljaven datum v poti: 404');
    check((await send('/timelapse/skrito.txt', {}, pub)).status === 404, 'tuja pot pod /timelapse/: 404');
    check((await send('/timelapse/2026-12-12.mp4', { method: 'POST', body: 'x' }, pub)).status === 405, 'POST posnetka: 405');
    const pre = await send('/timelapse/2026-12-12.mp4', { method: 'OPTIONS', headers: { Origin: 'https://meteorec.si', 'Access-Control-Request-Headers': 'range' } }, pub);
    check(pre.status === 204 && /Range/.test(pre.headers.get('Access-Control-Allow-Headers') || ''), 'OPTIONS: Range je dovoljen glavi');
  }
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
