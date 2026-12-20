/*
 * tools/test_customers.mjs — stranke in opozorila v PRAVEM worker.js (lažen KV, Ecowitt in Resend):
 *   - /customers zahteva admin skrivnost, preverja vnos (MAC, pragi, paket),
 *   - cron prebere postajo vsake stranke, shrani meritev, NE shrani notranjih meritev,
 *   - pozeba/veter/dež: obvestilo ob prehodu, premor, histereza, razrešitev,
 *   - izpad postaje (admin po 20 min, stranka po 60 min), neverjeten skok se ne ocenjuje.
 * Poganjanje: node tools/test_customers.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
src = src.replace('import { DurableObject } from "cloudflare:workers";', 'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cust-'));
const file = path.join(dir, 'worker.mjs');
fs.writeFileSync(file, src);
const mod = await import(pathToFileURL(file).href);

const kvm = new Map();
const env = {
  DELETE_SECRET: 's3cret', RESEND_API_KEY: 'rk', NOTIFY_EMAIL: 'admin@example.si', EW_APP: 'a', EW_API: 'b',
  COUNTER_KV: { get: async (k, t) => { const v = kvm.get(k); if (v == null) return null; return t === 'json' ? JSON.parse(v) : v; }, put: async (k, v) => { kvm.set(k, v); }, delete: async k => { kvm.delete(k); } },
};
const ctx = { waitUntil() {}, passThroughOnException() {} };
let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };

// ── simulirana ura: vsak cron tik je 5 min naprej; postaja javi čas ZADNJE objave (ob izpadu ostane stari)
let simNow = Date.now(); Date.now = () => simNow;
let eco = { temp: 5, gust: 10, rain: 0, ts: simNow - 60000 };
const reading = (o) => { eco = { gust: 10, rain: 0, ...o, ts: simNow - 60000 + 5 * 60000 }; };   // nova objava 1 min pred naslednjim tikom
const ecoCalls = []; let mails = [];
globalThis.fetch = async (url, init) => {
  const u = String(url);
  if (u.startsWith('https://api.ecowitt.net/')) {
    ecoCalls.push(u);
    return new Response(JSON.stringify({ code: 0, data: {
      outdoor: { temperature: { value: String(eco.temp), time: String(Math.floor(eco.ts / 1000)) }, humidity: { value: '80' } },
      indoor: { temperature: { value: '23.47' }, humidity: { value: '47.3' } },
      wind: { wind_speed: { value: '5' }, wind_gust: { value: String(eco.gust) } },
      rainfall: { rain_rate: { value: String(eco.rain) }, daily: { value: '1.0' } }, pressure: { relative: { value: '1010' } },
    } }), { status: 200 });
  }
  if (u.startsWith('https://api.resend.com/')) { mails.push(JSON.parse(init.body)); return new Response('{}', { status: 200 }); }
  return new Response('{}', { status: 404 });
};
const call = (p, method = 'GET', body, auth = 'Bearer s3cret') => mod.default.fetch(new Request('https://api.meteorec.si' + p, { method, headers: { Authorization: auth, 'Content-Type': 'application/json', 'CF-Connecting-IP': '1.2.3.4' }, body: body ? JSON.stringify(body) : undefined }), env, ctx);
let pending = [];
// runCron(o): postaja objavi novo meritev o (če o ni podan, ne objavi: izpad); čas gre 5 min naprej
const runCron = async (o) => { simNow += 5 * 60000; if (o) eco = { gust: 10, rain: 0, ...o, ts: simNow - 60000 }; pending = []; await mod.default.scheduled({ cron: '*/5 * * * *' }, env, { waitUntil: p => pending.push(p), passThroughOnException() {} }); await Promise.all(pending); };

// ── dostop in vnos
check((await call('/customers', 'GET', null, 'Bearer napacno')).status === 401, '/customers brez prave skrivnosti: 401');
check((await call('/customers', 'POST', { firma: 'X', paket: 'zlato', stations: [] })).status === 400, 'neveljaven paket: 400');
check((await call('/customers', 'POST', { firma: 'X', paket: 'pro', stations: [{ mac: 'zz' }] })).status === 400, 'neveljaven MAC: 400');
check((await call('/customers', 'POST', { firma: 'X', paket: 'pro', stations: [{ mac: 'AA:BB:CC:DD:EE:01' }], rules: [{ type: 'frost', threshold: 99 }] })).status === 400, 'prag izven mej: 400');
const cr = await (await call('/customers', 'POST', { firma: 'Sadjarstvo Novak', paket: 'pro', stations: [{ id: 'sad', name: 'Sadovnjak', mac: 'aa:bb:cc:dd:ee:01' }], contacts: { emails: ['novak@example.si', 'slab'] } })).json();
check(cr.ok && cr.customer.stations[0].mac === 'AA:BB:CC:DD:EE:01', 'stranka ustvarjena, MAC normaliziran');
check(cr.customer.rules.length === 3 && cr.customer.rules[0].threshold === 0, 'privzeta pravila (pozeba 0, veter 60, dež 20)');
check(cr.customer.contacts.emails.length === 1, 'neveljaven e-naslov zavržen');
const id = cr.customer.id;

// ── cron: normalno stanje
await runCron({ temp: 5 });
let obs = JSON.parse(kvm.get(`cust:obs:${id}:sad`));
check(obs.last.temp === 5 && obs.hist.length === 1, 'meritev shranjena');
check(!JSON.stringify([...kvm.values()]).includes('23.47') && !JSON.stringify([...kvm.values()]).toLowerCase().includes('indoor'), 'notranje meritve se ne shranijo');
check(ecoCalls.every(u => !u.includes('indoor')), 'Ecowitt se ne prosi za notranje podatke');
check(mails.length === 0, 'brez obvestila pri normalnih vrednostih');

// ── pozeba: prehod, premor, histereza, razrešitev
await runCron({ temp: -1 });
check(mails.length === 1 && mails[0].to.includes('novak@example.si') && /Pozeba/.test(mails[0].subject), 'pozeba: obvestilo stranki ob prehodu');
check(/ne uradno/.test(mails[0].html), 'obvestilo vsebuje pripombo, da ni uradno opozorilo');
await runCron({ temp: -1.5 });
check(mails.length === 1, 'pozeba še traja: brez ponovitve znotraj premora (180 min)');
await runCron({ temp: 0.5 });
let st = JSON.parse(kvm.get('cust:state:' + id));
check(st['frost1:sad'].active === true, 'histereza: pri 0,5 °C pozeba še velja');
await runCron({ temp: 2 });
st = JSON.parse(kvm.get('cust:state:' + id));
check(!st['frost1:sad'].active && mails.length === 1, 'pri 2 °C razrešeno brez dodatnega obvestila');
await runCron({ temp: -2 });
check(mails.length === 2, 'ponovna pozeba po razrešitvi: novo obvestilo');
for (let i = 0; i < 37; i++) await runCron({ temp: -2 });   // 37 × 5 min = 185 min
check(mails.length === 3 && /še traja/.test(mails[2].html), 'pozeba traja > 180 min: ponovitev po premoru');

// ── veter in dež
await runCron({ temp: 5, gust: 75 });
check(mails.length === 4 && /Veter/.test(mails[3].subject), 'veter: obvestilo pri sunku 75 km/h');
await runCron({ temp: 5, rain: 30 });
check(mails.length === 5 && /Dež/.test(mails[4].subject), 'dež: obvestilo pri 30 mm/h');
await runCron({ temp: 5 });

// ── izpad postaje: postaja neha pošiljati (čas zadnje objave se ne premakne)
mails = [];
await runCron(); await runCron(); await runCron();   // zadnja objava je 16 min stara
check(mails.length === 0, 'izpad < 20 min: brez obvestila');
await runCron(); await runCron();                    // 26 min
check(mails.length === 1 && mails[0].to.length === 1 && mails[0].to[0] === 'admin@example.si', 'izpad 26 min: obvestilo samo adminu');
for (let i = 0; i < 8; i++) await runCron();         // 66 min
check(mails.length === 2 && mails[1].to.includes('novak@example.si'), 'izpad > 60 min: obvestilo tudi stranki');
for (let i = 0; i < 3; i++) await runCron();
check(mails.length === 2, 'izpad se ne ponavlja');
await runCron({ temp: 5 });
st = JSON.parse(kvm.get('cust:state:' + id));
check(!st['offline:sad'], 'ob vrnitvi podatkov izpad razrešen');

// ── neverjeten skok ne sproži pravil
mails = [];
await runCron({ temp: 5 });
await runCron({ temp: -30 });
check(mails.length === 0, 'neverjeten skok temperature (−35 °C v 5 min) ne sproži pozebe');

// ── pregled in brisanje
const list = await (await call('/customers')).json();
check(list.customers.length === 1 && list.customers[0].stations[0].temp === -30, 'seznam stranek vrne stanje postaj');
check((await call('/customers/' + id, 'DELETE')).status === 200 && ![...kvm.keys()].some(k => k.includes(id)), 'brisanje odstrani vse ključe stranke');

console.log(fails ? `\n${fails} NAPAK` : '\nVse v redu');
process.exit(fails ? 1 : 0);
