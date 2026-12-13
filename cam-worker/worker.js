/**
 * cam-upload — sprejem slik vremenske kamere (star Android telefon, Termux) in njihova objava.
 *
 *   POST /upload       glava X-Cam-Token (== secret CAM_TOKEN), telo image/jpeg do 2 MB.
 *                      Shrani latest.jpg in archive/YYYY/MM/DD/HHMM.jpg (čas Europe/Ljubljana).
 *   GET  /latest.jpg   javno, Cache-Control max-age=60, ETag (If-None-Match -> 304).
 *   POST /upload       z glavo X-Cam-Dark: <0-255> je »temna slika«: telefon je posnel skoraj črno sličico (leča zakrita,
 *                      kamera brez osvetlitve) in je ne pošlje. Worker slike ne shrani (ne latest.jpg, ne arhiv), samo
 *                      zabeleži, da je telefon živ (seen.json). Telo se ne prebere.
 *   GET  /latest.json  {"updated": ISO, "size": bajti, "age_s": starost ob odgovoru,
 *                       "seen": ISO zadnjega stika telefona (slika ALI temen signal), "seen_age_s",
 *                       "dark": povprečna svetlost zadnje zavržene slike ali null, če je zadnji stik prava slika}.
 *
 *
 * Časovni zdrs (dnevni posnetek, ki ga sestavi delovni tok v GitHub Actions iz arhiva):
 *   GET  /admin/day?datum=YYYY-MM-DD   seznam slik tistega (ljubljanskega) dne {datum, frames:[{key,size}]}, urejen po času.
 *   GET  /admin/archive?key=archive/…  ena slika iz arhiva (ključ mora ustrezati archive/YYYY/MM/DD/HHMM.jpg).
 *   PUT  /admin/timelapse?datum=…      telo video/mp4 (do 25 MB, mora biti MP4), shrani timelapse/YYYY-MM-DD.mp4.
 *                                      Vse tri zahtevajo glavo X-Cam-Admin-Token (== secret CAM_ADMIN_TOKEN, loceno od CAM_TOKEN
 *                                      telefona: kdor ukrade telefon, ne more brati arhiva ali pisati posnetkov). Brez secreta 503.
 *   GET  /timelapse.json               javno: {days:[{date,size,updated,url}]}, najnovejši prvi (največ 31).
 *   GET  /timelapse/YYYY-MM-DD.mp4     javno, s podporo Range (206), da <video> lahko preskakuje in iOS sploh predvaja.
 *
 * R2: vezava CAM_R2 (bucket meteorec-cam). Arhiv po 30 dneh briše lifecycle pravilo bucketa
 * (glej README.md), ne ta koda. CORS samo za izvore iz ALLOWED_ORIGINS (privzeto meteorec.si).
 *
 * Varnostna pravila (isto kot v glavnem workerju):
 *   - brez secreta CAM_TOKEN je nalaganje ZAPRTO (503), nikoli odprto;
 *   - žeton se primerja v konstantnem času (hash obeh strani, nato XOR);
 *   - žeton se preveri PRED branjem telesa, telo se bere z zgornjo mejo (tudi brez Content-Length);
 *   - samo JPEG (tip + začetni bajti), nič drugega ne pride v bucket.
 */

const MAX_BYTES = 2 * 1024 * 1024;
const MIN_BYTES = 1024;
const TZ = 'Europe/Ljubljana';
const LATEST = 'latest.jpg';
const SEEN = 'seen.json';   // zadnji stik telefona, ki ni slika (temen signal)
const MAX_VIDEO_BYTES = 25 * 1024 * 1024;
const MIN_VIDEO_BYTES = 1024;
const MAX_LIST_DAYS = 31;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const ARCHIVE_KEY_RE = /^archive\/\d{4}\/\d{2}\/\d{2}\/\d{4}\.jpg$/;
const TIMELAPSE_KEY_RE = /^timelapse\/(\d{4}-\d{2}-\d{2})\.mp4$/;

function json(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...extra },
  });
}

function corsHeaders(request, env) {
  const h = { Vary: 'Origin' };
  const origin = request.headers.get('Origin');
  const allowed = String(env.ALLOWED_ORIGINS || 'https://meteorec.si').split(',').map(s => s.trim()).filter(Boolean);
  if (origin && allowed.includes(origin)) {
    h['Access-Control-Allow-Origin'] = origin;
    h['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS';
    h['Access-Control-Allow-Headers'] = 'If-None-Match, If-Modified-Since, Range';
    h['Access-Control-Expose-Headers'] = 'Content-Range, Content-Length, Accept-Ranges';
    h['Access-Control-Max-Age'] = '86400';
  }
  return h;
}

/** Primerjava žetonov v konstantnem času: hash (enaka dolžina) in XOR vseh bajtov. */
async function tokenOk(given, expected) {
  if (!given || !expected) return false;
  const enc = new TextEncoder();
  const [a, b] = await Promise.all([
    crypto.subtle.digest('SHA-256', enc.encode(given)),
    crypto.subtle.digest('SHA-256', enc.encode(expected)),
  ]);
  const x = new Uint8Array(a);
  const y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

/** Telo do `max` bajtov; null, če je večje (ne glede na to, ali je Content-Length podan). */
async function readLimited(request, max) {
  const declared = Number(request.headers.get('Content-Length'));
  if (Number.isFinite(declared) && declared > max) return null;
  if (!request.body) return new Uint8Array(0);
  const reader = request.body.getReader();
  const chunks = [];
  let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > max) {
      await reader.cancel();
      return null;
    }
    chunks.push(value);
  }
  const out = new Uint8Array(total);
  let off = 0;
  for (const c of chunks) {
    out.set(c, off);
    off += c.byteLength;
  }
  return out;
}

/**
 * archive/YYYY/MM/DD/HHMM.jpg po lokalnem času. `hourCycle: 'h23'` je nujen: brez njega
 * nekatere izvedbe Intl ob polnoči vrnejo uro »24«. Ob prehodu na zimski čas se ena lokalna
 * ura ponovi (02:00–02:59) in druga slika prepiše prvo z istim imenom; za arhiv to ne šteje.
 */
function archiveKey(date) {
  const parts = {};
  for (const p of new Intl.DateTimeFormat('en-GB', {
    timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(date)) {
    if (p.type !== 'literal') parts[p.type] = p.value;
  }
  return `archive/${parts.year}/${parts.month}/${parts.day}/${parts.hour}${parts.minute}.jpg`;
}

async function handleUpload(request, env) {
  if (request.method !== 'POST') return json({ error: 'method_not_allowed' }, 405, { Allow: 'POST' });
  // Brez nastavljene skrivnosti je nalaganje zaprto.
  if (!env.CAM_TOKEN) return json({ error: 'upload_disabled' }, 503);
  if (!(await tokenOk(request.headers.get('X-Cam-Token'), env.CAM_TOKEN))) return json({ error: 'unauthorized' }, 401);

  // Temna slika: samo »živ sem«, nobene slike. Veljati mora celo število 0-255.
  const darkHdr = request.headers.get('X-Cam-Dark');
  if (darkHdr !== null) {
    const mean = /^\d{1,3}$/.test(darkHdr.trim()) ? Number(darkHdr.trim()) : NaN;
    if (!(mean >= 0 && mean <= 255)) return json({ error: 'bad_dark_value' }, 400);
    await env.CAM_R2.put(SEEN, JSON.stringify({ seen: new Date().toISOString(), dark: mean }),
      { httpMetadata: { contentType: 'application/json' } });
    return json({ ok: true, dark: mean, stored: false });
  }

  const ct = (request.headers.get('Content-Type') || '').split(';')[0].trim().toLowerCase();
  if (ct !== 'image/jpeg') return json({ error: 'unsupported_media_type', expected: 'image/jpeg' }, 415);

  const body = await readLimited(request, MAX_BYTES);
  if (body === null) return json({ error: 'too_large', max_bytes: MAX_BYTES }, 413);
  const isJpeg = body.length >= MIN_BYTES && body[0] === 0xff && body[1] === 0xd8 && body[2] === 0xff;
  if (!isJpeg) return json({ error: 'not_a_jpeg' }, 400);

  const now = new Date();
  const key = archiveKey(now);
  const opts = { httpMetadata: { contentType: 'image/jpeg' } };
  const [latest, archive] = await Promise.allSettled([
    env.CAM_R2.put(LATEST, body, opts),
    env.CAM_R2.put(key, body, opts),
  ]);
  // Najnovejša slika je bistvo; če se arhiv ne zapiše, je nalaganje še vedno uspešno.
  if (latest.status !== 'fulfilled') return json({ error: 'storage' }, 502);
  return json({ ok: true, size: body.length, key, archive: archive.status === 'fulfilled' });
}

async function handleLatestJpg(request, env, cors) {
  // onlyIf: R2 sam primerja If-None-Match / If-Modified-Since in ob ujemanju vrne objekt brez telesa.
  const obj = await env.CAM_R2.get(LATEST, { onlyIf: request.headers });
  if (!obj) return json({ error: 'no_image' }, 404, cors);
  const headers = new Headers(cors);
  headers.set('Content-Type', 'image/jpeg');
  headers.set('Cache-Control', 'public, max-age=60');
  headers.set('ETag', obj.httpEtag);
  headers.set('Last-Modified', obj.uploaded.toUTCString());
  headers.set('X-Content-Type-Options', 'nosniff');
  headers.set('Cross-Origin-Resource-Policy', 'cross-origin');
  if (!obj.body) return new Response(null, { status: 304, headers });
  return new Response(request.method === 'HEAD' ? null : obj.body, { status: 200, headers });
}

async function handleLatestJson(env, cors) {
  const head = await env.CAM_R2.head(LATEST);
  if (!head) return json({ error: 'no_image' }, 404, cors);
  const now = Date.now();
  const ageS = Math.max(0, Math.round((now - head.uploaded.getTime()) / 1000));
  // Zadnji stik telefona: prava slika ali temen signal, kar je novejše.
  let seenMs = head.uploaded.getTime();
  let dark = null;
  try {
    const obj = await env.CAM_R2.get(SEEN);
    if (obj && obj.body) {
      const rec = JSON.parse(await new Response(obj.body).text());
      const t = Date.parse(rec && rec.seen);
      if (Number.isFinite(t) && t > seenMs) {
        seenMs = t;
        dark = Number.isInteger(rec.dark) ? rec.dark : null;
      }
    }
  } catch (_) { /* seen.json je dodatek: pokvarjen zapis ne sme podreti latest.json */ }
  return json(
    {
      updated: head.uploaded.toISOString(), size: head.size, age_s: ageS,
      seen: new Date(seenMs).toISOString(), seen_age_s: Math.max(0, Math.round((now - seenMs) / 1000)), dark,
    },
    200,
    { ...cors, 'Cache-Control': 'public, max-age=30' },
  );
}

/** Koledarski datum YYYY-MM-DD, ki res obstaja (ne 2026-02-30) in je v razumnem obdobju. */
function validDate(s) {
  if (typeof s !== 'string' || !DATE_RE.test(s)) return false;
  const d = new Date(s + 'T00:00:00Z');
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s && s >= '2020-01-01' && s <= '2100-01-01';
}

/** Admin zahteve: null = dovoljeno, sicer že pripravljen odgovor. Brez secreta je vse zaprto. */
async function adminDenied(request, env) {
  if (!env.CAM_ADMIN_TOKEN) return json({ error: 'admin_disabled' }, 503);
  if (!(await tokenOk(request.headers.get('X-Cam-Admin-Token'), env.CAM_ADMIN_TOKEN))) return json({ error: 'unauthorized' }, 401);
  return null;
}

/** Vsi objekti pod predpono (R2 list vrača do 1000 naenkrat). Zgornja meja je varovalka pred neskončno zanko. */
async function listAll(env, prefix) {
  const out = [];
  let cursor;
  for (let i = 0; i < 20; i++) {
    const res = await env.CAM_R2.list({ prefix, cursor, limit: 1000 });
    for (const o of res.objects || []) out.push(o);
    if (!res.truncated) break;
    cursor = res.cursor;
  }
  return out;
}

async function handleAdmin(request, env, url) {
  const denied = await adminDenied(request, env);
  if (denied) return denied;

  if (url.pathname === '/admin/day') {
    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405, { Allow: 'GET' });
    const datum = url.searchParams.get('datum');
    if (!validDate(datum)) return json({ error: 'bad_date' }, 400);
    const prefix = `archive/${datum.slice(0, 4)}/${datum.slice(5, 7)}/${datum.slice(8, 10)}/`;
    const frames = (await listAll(env, prefix))
      .filter(o => ARCHIVE_KEY_RE.test(o.key))
      .map(o => ({ key: o.key, size: o.size }))
      .sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
    return json({ datum, frames });
  }

  if (url.pathname === '/admin/archive') {
    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405, { Allow: 'GET' });
    const key = url.searchParams.get('key');
    if (!key || !ARCHIVE_KEY_RE.test(key)) return json({ error: 'bad_key' }, 400);
    const obj = await env.CAM_R2.get(key);
    if (!obj || !obj.body) return json({ error: 'not_found' }, 404);
    return new Response(obj.body, { status: 200, headers: { 'Content-Type': 'image/jpeg', 'Cache-Control': 'no-store' } });
  }

  if (url.pathname === '/admin/timelapse') {
    if (request.method !== 'PUT') return json({ error: 'method_not_allowed' }, 405, { Allow: 'PUT' });
    const datum = url.searchParams.get('datum');
    if (!validDate(datum)) return json({ error: 'bad_date' }, 400);
    const body = await readLimited(request, MAX_VIDEO_BYTES);
    if (body === null) return json({ error: 'too_large', max_bytes: MAX_VIDEO_BYTES }, 413);
    // MP4 se začne z velikostjo škatle (4 bajti) in »ftyp«.
    const isMp4 = body.length >= MIN_VIDEO_BYTES && body[4] === 0x66 && body[5] === 0x74 && body[6] === 0x79 && body[7] === 0x70;
    if (!isMp4) return json({ error: 'not_an_mp4' }, 400);
    const key = `timelapse/${datum}.mp4`;
    await env.CAM_R2.put(key, body, { httpMetadata: { contentType: 'video/mp4' } });
    return json({ ok: true, key, size: body.length });
  }
  return json({ error: 'not_found' }, 404);
}

/** Javen seznam posnetkov: najnovejši prvi. Prazen bucket ni napaka (stran takrat gumba ne pokaže). */
async function handleTimelapseJson(env, cors) {
  const days = (await listAll(env, 'timelapse/'))
    .map(o => ({ m: TIMELAPSE_KEY_RE.exec(o.key), o }))
    .filter(x => x.m)
    .map(x => ({
      date: x.m[1], size: x.o.size,
      updated: x.o.uploaded instanceof Date ? x.o.uploaded.toISOString() : null,
      url: `/timelapse/${x.m[1]}.mp4`,
    }))
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0))
    .slice(0, MAX_LIST_DAYS);
  return json({ days }, 200, { ...cors, 'Cache-Control': 'public, max-age=300' });
}

/** Range: null = ni (ali ni razumljiv, odgovorimo s celoto), 'unsat' = 416, sicer {start,end} (vključno). */
function parseRange(header, size) {
  if (!header) return null;
  const m = /^bytes=(\d*)-(\d*)$/.exec(header.trim());
  if (!m || (m[1] === '' && m[2] === '')) return null;
  if (m[1] === '') {
    const n = Number(m[2]);
    if (!(n > 0) || size === 0) return 'unsat';
    return { start: Math.max(0, size - n), end: size - 1 };
  }
  const start = Number(m[1]);
  if (start >= size) return 'unsat';
  const end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1);
  if (end < start) return null;
  return { start, end };
}

async function handleTimelapseMp4(request, env, cors, datum) {
  const key = `timelapse/${datum}.mp4`;
  const head = await env.CAM_R2.head(key);
  if (!head) return json({ error: 'not_found' }, 404, cors);
  const size = head.size;
  const headers = new Headers(cors);
  headers.set('Content-Type', 'video/mp4');
  headers.set('Accept-Ranges', 'bytes');
  headers.set('Cache-Control', 'public, max-age=3600');
  headers.set('ETag', head.httpEtag);
  headers.set('X-Content-Type-Options', 'nosniff');
  headers.set('Cross-Origin-Resource-Policy', 'cross-origin');
  if (request.method === 'HEAD') {
    headers.set('Content-Length', String(size));
    return new Response(null, { status: 200, headers });
  }
  const range = parseRange(request.headers.get('Range'), size);
  if (range === 'unsat') {
    headers.set('Content-Range', `bytes */${size}`);
    return new Response(null, { status: 416, headers });
  }
  if (range) {
    const obj = await env.CAM_R2.get(key, { range: { offset: range.start, length: range.end - range.start + 1 } });
    if (!obj || !obj.body) return json({ error: 'not_found' }, 404, cors);
    headers.set('Content-Range', `bytes ${range.start}-${range.end}/${size}`);
    headers.set('Content-Length', String(range.end - range.start + 1));
    return new Response(obj.body, { status: 206, headers });
  }
  const obj = await env.CAM_R2.get(key);
  if (!obj || !obj.body) return json({ error: 'not_found' }, 404, cors);
  headers.set('Content-Length', String(size));
  return new Response(obj.body, { status: 200, headers });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const cors = corsHeaders(request, env);
    try {
      if (url.pathname === '/upload') return await handleUpload(request, env);
      if (url.pathname.startsWith('/admin/')) return await handleAdmin(request, env, url);

      if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
      if (request.method !== 'GET' && request.method !== 'HEAD') {
        return json({ error: 'method_not_allowed' }, 405, { ...cors, Allow: 'GET, HEAD, OPTIONS' });
      }
      if (url.pathname === '/latest.jpg') return await handleLatestJpg(request, env, cors);
      if (url.pathname === '/latest.json') return await handleLatestJson(env, cors);
      if (url.pathname === '/timelapse.json') return await handleTimelapseJson(env, cors);
      {
        const m = /^\/timelapse\/(\d{4}-\d{2}-\d{2})\.mp4$/.exec(url.pathname);
        if (m && validDate(m[1])) return await handleTimelapseMp4(request, env, cors, m[1]);
      }
      return json({ error: 'not_found' }, 404, cors);
    } catch (e) {
      // Napake ne pokažemo navzven (kot v glavnem workerju), v dnevnik jo.
      console.error('cam-upload', e && e.message);
      return json({ error: 'internal' }, 500, cors);
    }
  },
};
