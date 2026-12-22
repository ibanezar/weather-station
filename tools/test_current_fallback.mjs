/*
 * tools/test_current_fallback.mjs — / (trenutna meritev) v PRAVEM worker.js (lažen WU in Ecowitt):
 *   - WU je od 2. 11. 2026 stalno 401: meritev pride iz Ecowitt real_time brez klica WU, stran ne dobi napake
 *     (3. 12. 2026: »Napaka: HTTP 503« na naslovnici);
 *   - zadnja dobra meritev se 30 s drži v pomnilniku (več obiskovalcev = en klic Ecowitta);
 *   - ob izpadu Ecowitta se do 15 min uporabi zadnja meritev z ORIGINALNIM časom prenosa (ne »zdaj«);
 *   - po 15 min brez Ecowitta odjemalec dobi napako WU, ne izmišljene podatke;
 *   - cron opozorila (pragovi, začetek/konec dežja) ne smeta brati samo WU: ob WU 401 sta nehala pošiljati.
 * Poganjanje: node tools/test_current_fallback.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');

// Cron opozorila: tudi ob WU 401 morata dobiti meritev (prek _currentMetric, ne neposredno iz CURRENT_URL).
for (const fn of ['_cronCheckThresholds', '_cronCheckRainStartStop']) {
  const i = src.indexOf('async function ' + fn + '(');
  assert.ok(i > 0, fn + ' obstaja');
  const body = src.slice(i, i + 700);
  assert.ok(body.includes('_currentMetric(env)'), fn + ' mora brati meritev prek _currentMetric (WU je 401)');
  assert.ok(!/fetch\(CURRENT_URL/.test(body), fn + ' ne sme brati samo WU');
}

src = src.replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'current-'));
const file = path.join(dir, 'worker.mjs');
fs.writeFileSync(file, src);

let clock = Date.now();
Date.now = () => clock;
let wuCalls = 0, ecCalls = 0, ecFails = false, temp = -2;
const val = x => ({ value: String(x) });
globalThis.fetch = async (url) => {
  const u = String(url);
  if (u.includes('api.weather.com')) { wuCalls++; return new Response('{"errors":[{"error":{"code":"CDN-0001"}}]}', { status: 401 }); }
  if (u.includes('api.ecowitt.net')) {
    ecCalls++;
    if (/indoor/i.test(u)) throw new Error('Ecowitt zahteva ne sme omenjati indoor');
    if (ecFails) return new Response('{"code":-1,"msg":"boom"}', { status: 200 });
    return new Response(JSON.stringify({ code: 0, msg: 'success', data: {
      outdoor: { temperature: val(temp), humidity: val(99), dew_point: val(-2.1) },
      wind: { wind_speed: val(0), wind_gust: val(0), wind_direction: val(208) },
      pressure: { relative: val(1035.5) },
      rainfall: { rain_rate: val(0), daily: val(0.2) },
      solar_and_uvi: { solar: val(0), uvi: val(0) },
    } }), { status: 200 });
  }
  return new Response('{}', { status: 200 });
};
const mod = await import(pathToFileURL(file).href);
const env = { EW_APP: 'a', EW_API: 'b', EW_MAC: 'm' };
const call = () => mod.default.fetch(new Request('https://x.test/', { headers: { Origin: 'https://meteorec.si' } }), env, { waitUntil() {} });

// 1) WU 401, Ecowitt ok → 200 z meritvijo, WU se sploh ne kliče
let res = await call(); let j = await res.json();
assert.equal(res.status, 200, 'ob WU 401 mora stran dobiti meritev');
assert.equal(j.observations[0].metric.temp, -2);
assert.equal(wuCalls, 0, 'WU (stalno 401) se ne sme klicati, ko Ecowitt dela');
assert.equal(ecCalls, 1);
assert.ok(!/indoor|tempinf/i.test(JSON.stringify(j)), 'odgovor ne sme vsebovati notranjih meritev');
const t1 = j.observations[0].obsTimeUtc;

// 2) znotraj 30 s: predpomnilnik, brez novega klica Ecowitta
clock += 10_000;
res = await call(); j = await res.json();
assert.equal(ecCalls, 1, 'znotraj 30 s se Ecowitt ne kliče znova');
assert.equal(j.observations[0].obsTimeUtc, t1);

// 3) po 60 s Ecowitt odpove → zadnja dobra meritev z originalnim časom (ne »zdaj«); pred tem en ponoven poskus
clock += 60_000; ecFails = true; ecCalls = 0;
res = await call(); j = await res.json();
assert.equal(res.status, 200, 'ob kratkem izpadu Ecowitta mora stran dobiti zadnjo meritev, ne napake');
assert.equal(j.observations[0].obsTimeUtc, t1, 'rezervna meritev nosi čas originalnega prenosa');
assert.ok(ecCalls >= 2, 'en ponoven poskus pred rezervo, klicev: ' + ecCalls);

// 4) po 15 min brez Ecowitta (tudi history ne vrne ničesar) → napaka 503 z veljavnim JSON-om, ne izmišljeni podatki
//    in ne prazno telo (5. 12. 2026: WU 204 posredovan naprej → »Unexpected end of JSON input«; glej test_current_offline.mjs)
clock += 20 * 60_000; wuCalls = 0;
res = await call(); j = await res.json();
assert.equal(res.status, 503, 'brez svežih podatkov odjemalec dobi napako, ne praznega uspeha');
assert.equal(j.error, 'no_data', 'napaka je veljaven JSON');
assert.ok(wuCalls >= 1, 'WU je rezerva, ko Ecowitt ne dela');

// 5) Ecowitt spet dela → zdrava meritev, drugačen čas
ecFails = false; temp = -3;
res = await call(); j = await res.json();
assert.equal(res.status, 200); assert.equal(j.observations[0].metric.temp, -3);

console.log('OK  test_current_fallback: 5 scenarijev + cron opozorila');
