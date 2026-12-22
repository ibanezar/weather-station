/*
 * tools/test_current_offline.mjs — GET / (trenutna meritev) v PRAVEM worker.js, ko postaja NE pošilja (5. 12. 2026).
 *
 * Ecowitt real_time je vrnil {code:0,data:[]}, WU pa 204 brez telesa; worker je prazen 204 posredoval naprej,
 * stran pa je pokazala »Unexpected end of JSON input«. Zdaj:
 *   - postaja offline, a Ecowitt history ima zapise → 200 z zadnjo znano meritvijo in NJENIM pravim časom,
 *   - nič ni podatka → 503 z veljavnim JSON-om (nikoli prazno telo),
 *   - postaja živa → živa meritev (obsTimeUtc = zdaj).
 * Poganjanje: node tools/test_current_offline.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
src = src.replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cur-'));
const file = path.join(dir, 'worker.mjs');
fs.writeFileSync(file, src);
const mod = await import(pathToFileURL(file).href);

const env = { EW_APP: 'app', EW_API: 'api', EW_MAC: 'm', PHOTOS_R2: { get: async () => null, put: async () => {} },
  COUNTER_KV: { get: async () => null, put: async () => {}, delete: async () => {} } };
const ctx = { waitUntil() {}, passThroughOnException() {} };
let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };

// Stanje lažnih virov
let mode = 'offline';          // offline | empty | live
let wuStatus = 204;
const lastTs = Math.floor(Date.now() / 1000) - 4 * 3600;   // zadnji vzorec je star 4 h
const series = vals => Object.fromEntries(vals.map((v, i) => [String(lastTs - (vals.length - 1 - i) * 300), v]));
const J = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json' } });

globalThis.fetch = async (url) => {
  const u = String(url);
  if (u.includes('api.ecowitt.net/api/v3/device/real_time')) {
    if (mode === 'live') return J({ code: 0, data: { outdoor: { temperature: { value: '3.2' }, humidity: { value: '80' }, dew_point: { value: '0.1' } },
      wind: { wind_speed: { value: '1.5' }, wind_gust: { value: '3' }, wind_direction: { value: '90' } }, pressure: { relative: { value: '1020' } },
      rainfall: { rain_rate: { value: '0' }, daily: { value: '0' } }, solar_and_uvi: { solar: { value: '10' }, uvi: { value: '0' } } } });
    return J({ code: 0, msg: 'success', data: [] });            // postaja offline: data je prazen seznam
  }
  if (u.includes('api.ecowitt.net/api/v3/device/history')) {
    if (mode === 'empty') return J({ code: 0, data: [] });
    return J({ code: 0, data: {
      outdoor: { temperature: { list: series([-1.5, -1.4, -1.3]) }, humidity: { list: series([99, 99, 99]) }, dew_point: { list: series([-1.6, -1.5, -1.4]) } },
      wind: { wind_speed: { list: series([1, 2, 3]) }, wind_gust: { list: series([2, 3, 4]) }, wind_direction: { list: series([90, 90, 90]) } },
      rainfall: { daily: { list: series([0, 0, 0]) }, rain_rate: { list: series([0, 0, 0]) } },
      pressure: { relative: { list: series([1034, 1034.4, 1035]) } },
      solar_and_uvi: { solar: { list: series([0, 0, 0]) }, uvi: { list: series([0, 0, 0]) } } } });
  }
  if (u.includes('api.weather.com')) return new Response(wuStatus === 204 ? null : '{"errors":[{"code":"CDN-0001"}]}', { status: wuStatus });
  return new Response('{}', { status: 404 });
};

const get = async p => mod.default.fetch(new Request('https://w.test' + p, { headers: { Origin: 'https://meteorec.si', 'CF-Connecting-IP': '9.9.9.1' } }), env, ctx);

// 1) postaja offline, WU 204 → zadnja znana meritev s pravim (starim) časom
{
  const r = await get('/'); const t = await r.text(); let d = null; try { d = JSON.parse(t); } catch (_) {}
  check(r.status === 200 && d, 'offline: 200 in veljaven JSON (ne prazno telo)');
  const o = d?.observations?.[0];
  check(o && o.metric.temp != null, 'offline: zadnja znana meritev ima temperaturo');
  const ageH = o ? (Date.now() - new Date(o.obsTimeUtc).getTime()) / 36e5 : 0;
  check(ageH > 3.5 && ageH < 4.5, 'offline: obsTimeUtc je PRAVI čas zadnjega vzorca (stara ~4 h), ne »zdaj" (' + ageH.toFixed(2) + ' h)');
  check(!('indoor' in (o || {})) && !JSON.stringify(d).includes('indoor'), 'offline: brez notranjih meritev');
}
// 2) WU 401 namesto 204: isto vedenje
{
  wuStatus = 401;
  const r = await get('/'); const d = await r.json().catch(() => null);
  check(r.status === 200 && d?.observations?.[0]?.metric?.temp != null, 'offline + WU 401: zadnja znana meritev');
}
// 3) nič podatka nikjer → 503 z veljavnim JSON-om
{
  mode = 'empty'; wuStatus = 204;
  const r = await get('/'); const t = await r.text(); let d = null; try { d = JSON.parse(t); } catch (_) {}
  check(r.status === 503 && d?.error === 'no_data', 'brez podatkov: 503 + JSON {error:"no_data"} (ne prazno telo)');
}
// 4) postaja živa → živa meritev
{
  mode = 'live';
  const r = await get('/'); const d = await r.json();
  const o = d.observations[0]; const ageMin = (Date.now() - new Date(o.obsTimeUtc).getTime()) / 6e4;
  check(r.status === 200 && o.metric.temp === 3.2 && ageMin < 1, 'živa postaja: živa meritev (obsTimeUtc = zdaj)');
}

if (fails) { console.error('\n' + fails + ' neuspelih'); process.exit(1); }
console.log('\nvse v redu');
