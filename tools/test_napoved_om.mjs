/*
 * tools/test_napoved_om.mjs — /napoved-om v PRAVEM worker.js (lažen Open-Meteo in R2):
 * sveža kopija se vrne brez živega klica, ob 429 se vrne kopija do 3 h, starejša ne; cron kopijo osvežuje na ~15 min,
 * neuspešen odgovor je ne povozi, /health pa napako javi šele, ko je kopija starejša od ene ure.
 * Poganjanje: node tools/test_napoved_om.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8').replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }') + '\nexport { _cronNapovedOm };\n';
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'napoved-'));
const file = path.join(dir, 'worker.mjs');
fs.writeFileSync(file, src);
const mod = await import(pathToFileURL(file).href);

const KEY = 'cache/napoved-om.json', MIN = 60000;
let up = 200, klici = 0, napak = 0;
const napoved = t => ({ hourly: { time: ['x'], temperature_2m: [t] }, daily: { time: ['x'] } });
globalThis.fetch = async () => {
  klici++;
  return up === 200 ? new Response(JSON.stringify(napoved(7)), { status: 200 })
    : new Response(JSON.stringify({ error: true, reason: 'Daily API request limit exceeded.' }), { status: up });
};
const shramba = new Map();
const env = { PHOTOS_R2: { get: async k => shramba.has(k) ? { text: async () => shramba.get(k) } : null, put: async (k, v) => { shramba.set(k, v); } } };
const ctx = { waitUntil() {}, passThroughOnException() {} };
const ok = (c, m) => { if (!c) { napak++; console.error('✗ ' + m); } };
const kopija = min => { shramba.clear(); if (min != null) shramba.set(KEY, JSON.stringify({ ts: Date.now() - min * MIN, data: napoved(3) })); klici = 0; };
const get = async () => {
  const r = await mod.default.fetch(new Request('https://api.meteorec.si/napoved-om', { headers: { Origin: 'https://meteorec.si' } }), env, ctx);
  return { s: r.status, vir: r.headers.get('X-Napoved-Vir'), cc: r.headers.get('Cache-Control'), j: await r.json() };
};
let r;

up = 429;
kopija(10); r = await get(); ok(r.s === 200 && r.vir === 'kopija' && klici === 0 && r.j.hourly.temperature_2m[0] === 3, 'sveža kopija gre brez živega klica');
kopija(100); r = await get(); ok(r.s === 200 && r.vir === 'stara-kopija' && klici === 1, 'ob 429 se vrne kopija, mlajša od 3 h');
kopija(181); r = await get(); ok(r.s === 502 && r.j.error === true && /429.*Daily/.test(r.j.detail) && r.cc === 'no-store', 'kopija, starejša od 3 h, se ne vrne; razlog je viden');
kopija(null); r = await get(); ok(r.s === 502 && r.j.reason === 'open_meteo_unreachable', 'brez kopije in vira je 502');
shramba.set(KEY, '{pokvarjeno'); r = await get(); ok(r.s === 502, 'pokvarjena kopija ne podre točke');
up = 200;
kopija(30); r = await get(); ok(r.s === 200 && r.vir === 'zivo' && r.j.hourly.temperature_2m[0] === 7, 'zastarelo kopijo nadomesti živ odgovor');

kopija(null); ok(await mod._cronNapovedOm(env) === true && JSON.parse(shramba.get(KEY)).data.hourly.temperature_2m[0] === 7, 'cron shrani napoved');
kopija(10); await mod._cronNapovedOm(env); ok(klici === 0, 'cron ne kliče vira, dokler je kopija mlajša od 14 min');
kopija(15); await mod._cronNapovedOm(env); ok(klici === 1, 'cron po 15 min osveži');
up = 429;
kopija(30); let c = await mod._cronNapovedOm(env); ok(c === true && JSON.parse(shramba.get(KEY)).data.hourly.temperature_2m[0] === 3, 'neuspeh ne povozi kopije in še ni napaka');
kopija(61); c = await mod._cronNapovedOm(env); ok(c && c.ok === false && /429/.test(c.reason), 'po eni uri /health pove kodo napake');

const w = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
ok(/_cronBeat\(env, "napoved_om"/.test(w) && /napoved_om: 20/.test(w), 'opravilo je v cronu in v /health');
console.log(napak ? napak + ' napak' : 'Napoved prek strežnika: vse v redu.');
process.exit(napak ? 1 : 0);
