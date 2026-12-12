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
    h['Access-Control-Allow-Headers'] = 'If-None-Match, If-Modified-Since';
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

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const cors = corsHeaders(request, env);
    try {
      if (url.pathname === '/upload') return await handleUpload(request, env);

      if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
      if (request.method !== 'GET' && request.method !== 'HEAD') {
        return json({ error: 'method_not_allowed' }, 405, { ...cors, Allow: 'GET, HEAD, OPTIONS' });
      }
      if (url.pathname === '/latest.jpg') return await handleLatestJpg(request, env, cors);
      if (url.pathname === '/latest.json') return await handleLatestJson(env, cors);
      return json({ error: 'not_found' }, 404, cors);
    } catch (e) {
      // Napake ne pokažemo navzven (kot v glavnem workerju), v dnevnik jo.
      console.error('cam-upload', e && e.message);
      return json({ error: 'internal' }, 500, cors);
    }
  },
};
