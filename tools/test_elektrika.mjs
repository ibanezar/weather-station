/* tools/test_elektrika.mjs — /elektrika/: bloki omrežnine, najcenejše okno, vir, licenca in obvestila (prava koda iz elektrika.js in worker.js). */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const M = createRequire(import.meta.url)('../elektrika/elektrika.js');
const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
const js = fs.readFileSync(path.join(ROOT, 'elektrika/elektrika.js'), 'utf8');

// 1. namerna podvojitev: jedro je v obeh datotekah isto
const jedro = s => s.match(/\/\/ <elektrika-jedro>[\s\S]*?\/\/ <\/elektrika-jedro>/)[0];
assert.equal(jedro(src), jedro(js), 'jedro v worker.js in elektrika.js se razlikuje');

// 2. dnevi in bloki 2027
for (const [l, d] of [[2026, '2026-04-05'], [2027, '2027-03-28'], [2028, '2028-04-16'], [2030, '2030-04-21']]) assert.equal(M._elVelikaNoc(l), d);
for (const d of ['2027-01-01', '2027-01-02', '2027-02-08', '2027-03-29', '2027-10-31', '2027-01-09', '2027-01-10']) assert.equal(M._elProst(d), true, d);
for (const d of ['2027-01-04', '2027-03-26', '2027-03-30']) assert.equal(M._elProst(d), false, d);
const dan = d => Array.from({ length: 24 }, (_, h) => M._elBlok(d, h)).join('');
assert.equal(dan('2027-01-04'), '333333' + '111111' + '22222' + '111' + '22' + '33', 'delavnik, višja sezona');
assert.equal(dan('2027-03-01'), '555555' + '333333' + '44444' + '333' + '33' + '55', 'delavnik, nižja sezona');
assert.equal(dan('2027-01-09'), '444444' + '333333' + '44444' + '333' + '33' + '44', 'dela prost dan, višja');
assert.equal(dan('2027-07-10'), '555555' + '444444' + '55555' + '444' + '44' + '55', 'dela prost dan, nižja');
assert.equal(M._elBlok('2027-02-26', 7), 1); assert.equal(M._elBlok('2027-10-29', 7), 3); assert.equal(M._elBlok('2027-11-02', 7), 1);
assert.equal(M._elOmreznina('2027-01-04', 7), 2.174); assert.equal(M._elOmreznina('2031-01-06', 7), 0, 'neznano leto: brez omrežnine, ne stara cena');

// 3. ure in okno
const tocke = (d, cena, offH = 1, n = 96) => Array.from({ length: n }, (_, i) => [Date.parse(d + 'T00:00:00Z') / 1000 - offH * 3600 + i * 900, cena(Math.floor(i / 4))]);
const A = tocke('2027-01-04', h => (h === 2 || h === 3 ? 10 : h === 13 || h === 14 ? 50 : 150));
const B = tocke('2027-01-05', h => (h >= 10 && h < 12 ? -20 : 120));
let u = M._elUre(A);
assert.equal(u.length, 24); assert.deepEqual([u[0].d, u[0].h], ['2027-01-04', 0]); assert.equal(u[13].borza, 5); assert.equal(u[13].cena, 5 + 2.114);
assert.equal(M._elUre([[0, 10], [900, 30]])[0].borza, 2, 'povprečje četrtur');
const o = (n, noc, od) => { const x = M._elOkno(u, '2027-01-04', n, noc, od); return x && [x.hOd, x.hDo]; };
assert.deepEqual(o(2, true), [2, 4], 'ves dan'); assert.deepEqual(o(2, false), [13, 15], 'brez noči');
assert.deepEqual(o(2, false, Date.UTC(2027, 0, 4, 12, 30)), [13, 15], 'tekoča ura še šteje');
assert.deepEqual(o(2, false, Date.UTC(2027, 0, 4, 13, 0))[0] >= 14, true, 'pretekla ura ne šteje');
assert.equal(o(4, false, Date.UTC(2027, 0, 4, 18, 0)), null, 'do 22. ure ni več 4 ur');
assert.equal(M._elOkno(u.filter(x => x.h !== 13), '2027-01-04', 2, false).hOd !== 12, true, 'okno ne preskoči manjkajoče ure');
assert.equal(M._elImaDan(u, '2027-01-04'), true); assert.equal(M._elImaDan(u.slice(0, 20), '2027-01-04'), false);
// omrežnina odloči pri enaki ceni na borzi: ob delavniku pozimi je podnevi najceneje v bloku 2, ne 1
u = M._elUre(tocke('2027-01-04', () => 100)); assert.deepEqual(o(3, false), [12, 15]);
// premik ure: 23 in 25 ur
assert.equal(M._elImaDan(M._elUre(tocke('2027-03-28', () => 1, 1, 92)), '2027-03-28'), true);
const J = M._elUre(tocke('2027-10-31', h => (h === 2 || h === 3 ? 0 : 90), 2, 100));
assert.equal(J.length, 25); assert.equal(M._elOkno(J, '2027-10-31', 2, true).hDo, 3, 'podvojena 2. ura: okno je strnjeno v resničnem času');
assert.equal(M._elRazpon({ hOd: 12, hDo: 15 }), 'od 12. do 15. ure'); assert.equal(M._elSt(-1.25), '−1,2'); assert.equal(M._elSt(7.16), '7,2');

// 4. worker: vir, licenca, obvestila
const a = src.indexOf('// ── Elektrika (/elektrika/)'), b = src.indexOf('// ── Migrenski alarm (Web Push');
assert(a > 0 && b > a, 'blok Elektrika ni najden');
const store = {}, sent = [], drugi = [], sprozeni = []; let klici = [], odgovor, code = 201;
const ni = () => ({ ok: false, status: 503 }); let rezerva = ni;
const r2 = { get: async k => (k in store ? { text: async () => store[k] } : null), put: async (k, v) => { store[k] = v; } };
const ctx = vm.createContext({ console, AbortController, setTimeout, clearTimeout,
  fetch: async url => { if (/smard|raw\.github/.test(url)) { drugi.push(url); return rezerva(url); } klici.push(url); return odgovor(); },
  _cronDispatchGithubWorkflow: async (_e, f) => { sprozeni.push(f); },
  _sendPush: async (_e, sub, p) => { sent.push({ ep: sub.endpoint, ...p }); return code; } });
vm.runInContext(src.slice(a, b) + '\nthis.W={_elOsvezi,_elNotify,_cronElektrika,_elLicencaOk,EL_KEY,EL_PUSH_KEY,EL_VIRI,_elPrenesi};', ctx);
const { W } = ctx, env = { PHOTOS_R2: r2, VAPID_PRIVATE: 'x' };
const CC = 'CC BY 4.0 (creativecommons.org/licenses/by/4.0) from Bundesnetzagentur | SMARD.de';
const json = (t, lic = CC) => () => ({ ok: true, json: async () => ({ license_info: lic, unix_seconds: t.map(x => x[0]), price: t.map(x => x[1]), unit: 'EUR / MWh' }) });
const cas = (d, h, m = 0) => Date.UTC(2027, 0, d, h - 1, m);   // lokalni čas (zima)
const shramba = () => JSON.parse(store[W.EL_KEY]);
assert.equal(W._elLicencaOk(CC), true); assert.equal(W._elLicencaOk('for private and internal use only'), false); assert.equal(W._elLicencaOk(''), false);
assert.equal(W._elLicencaOk('CC BY 4.0 for some zones, this zone: private and internal use'), false, 'mešano besedilo licence: raje ne');

odgovor = json(A); assert.equal(await W._cronElektrika(env, cas(4, 9)), true);
assert.match(klici[0], /bzn=SI&start=2027-01-04&end=2027-01-04$/); assert.equal(shramba().ok, true); assert.equal(shramba().tocke.length, 96);
await W._cronElektrika(env, cas(4, 12, 30)); assert.equal(klici.length, 1, 'pred 13. uro vira ne kliče znova');
assert.equal(sprozeni.length, 0);
await W._cronElektrika(env, cas(4, 13, 5)); await W._cronElektrika(env, cas(4, 13, 10)); assert.equal(klici.length, 2, 'največ en poskus na 14 min');
assert.match(klici[1], /end=2027-01-05$/);
odgovor = () => ({ ok: false, status: 429 }); await W._cronElektrika(env, cas(4, 13, 20));
assert.equal(shramba().tocke.length, 96, 'ob napaki stare cene ostanejo'); assert.match(shramba().napaka, /Energy-Charts: HTTP 429; SMARD: HTTP 503; GitHub: HTTP 503/);
assert.match((await W._cronElektrika(env, cas(4, 20, 30))).reason, /jutri/, 'zvečer brez cen za jutri: /health javi');
odgovor = json([...A, ...B]); assert.equal(await W._cronElektrika(env, cas(4, 20, 50)), true);
const k = klici.length; await W._cronElektrika(env, cas(4, 21, 30)); assert.equal(klici.length, k, 'ko je vse tu, vira ne kliče');
delete store[W.EL_KEY]; odgovor = json(A, 'restricted to private and internal use');
assert.match((await W._cronElektrika(env, cas(4, 9))).reason, /licenca/); assert.deepEqual([shramba().ok, shramba().tocke], [undefined, undefined], 'brez dovoljenja cen ne shranimo');

// rezervni viri: SMARD (tedenske datoteke, null = še ni cene), nato kopija z GitHuba; GitHub se sproži največ enkrat na uro
const pon = Date.UTC(2027, 0, 3, 23), teden = t => ({ ok: true, json: async () => ({ series: [[pon - 9e5, 999], ...t.map(x => [x[0] * 1000, x[1]]), [pon + 3 * 864e5, null]] }) });
const smard = t => url => (url.endsWith('index_quarterhour.json') ? { ok: true, json: async () => ({ timestamps: [pon - 14 * 864e5, pon - 7 * 864e5, pon, pon + 7 * 864e5] }) }
  : url.endsWith(`260_DE_quarterhour_${pon}.json`) ? teden(t) : url.includes('smard') ? { ok: true, json: async () => ({ series: [] }) } : ni());
odgovor = () => ({ ok: false, status: 504 });
delete store[W.EL_KEY]; rezerva = smard([...A, ...B]); sprozeni.length = 0; drugi.length = 0;
assert.equal(await W._cronElektrika(env, cas(4, 14)), true, 'SMARD nadomesti Energy-Charts');
assert.deepEqual([shramba().vir, shramba().tocke.length, sprozeni.length], ['SMARD', 192, 0]); assert(!drugi.some(u => u.includes(String(pon + 7 * 864e5))), 'prihodnjega tedna ne bere');
delete store[W.EL_KEY]; rezerva = smard(A); assert.equal(await W._cronElektrika(env, cas(4, 14)), true); assert.equal(sprozeni.length, 0, 'ob 14. uri je brez cen za jutri še običajno');
await W._cronElektrika(env, cas(4, 15, 10)); await W._cronElektrika(env, cas(4, 15, 30)); assert.deepEqual(sprozeni, ['elektrika-rezerva.yml'], 'po 15. uri GitHub, enkrat na uro');
await W._cronElektrika(env, cas(4, 16, 10)); assert.equal(sprozeni.length, 2);
const gh = (t, licenca = 'CC BY 4.0, Bundesnetzagentur | SMARD.de') => url => (url.includes('raw.github') ? { ok: true, json: async () => ({ vir: 'SMARD', licenca, tocke: t }) } : ni());
delete store[W.EL_KEY]; rezerva = gh([...A, ...B]); assert.equal(await W._cronElektrika(env, cas(4, 16)), true, 'kopija z GitHuba'); assert.equal(shramba().ok, true);
delete store[W.EL_KEY]; rezerva = gh(tocke('2027-01-02', () => 50)); assert.match((await W._cronElektrika(env, cas(4, 9))).reason, /GitHub: ni današnjih/, 'stara kopija ne velja');
rezerva = ni;

const ure = M._elUre([...A, ...B]);
const sub = (ep, x) => ({ endpoint: ep, keys: {}, ur: 2, noc: false, jutri: false, zacetek: false, st: {}, ...x });
const reset = s => { store[W.EL_PUSH_KEY] = JSON.stringify(s); sent.length = 0; };
reset([sub('j', { jutri: true }), sub('z', { zacetek: true }), sub('zn', { zacetek: true, noc: true })]);
await W._elNotify(env, ure, cas(4, 17, 55)); assert.equal(sent.length, 0);
await W._elNotify(env, ure, cas(4, 18, 0)); await W._elNotify(env, ure, cas(4, 18, 5));
assert.deepEqual(sent.map(x => [x.ep, x.title]), [['j', 'Jutri najceneje od 10. do 12. ure']], 'zvečer enkrat'); assert.match(sent[0].body, /0,2 c\/kWh/);
sent.length = 0; await W._elNotify(env, ure, cas(4, 12, 30)); assert.equal(sent.length, 0, 'pol ure prej še ne');
for (const m of [35, 40, 45]) await W._elNotify(env, ure, cas(4, 12, m));
assert.deepEqual(sent.map(x => [x.ep, x.title]), [['z', 'Najcenejša elektrika od 13. do 15. ure']], '20 min prej, enkrat');
sent.length = 0; await W._elNotify(env, ure, cas(4, 1, 45)); assert.deepEqual(sent.map(x => x.ep), ['zn'], 'ponoči samo, kdor je to izbral');
reset([sub('z', { zacetek: true })]); await W._elNotify(env, ure, cas(4, 13, 11)); assert.equal(sent.length, 0, 'zamujeno obvestilo se ne pošlje');
// okno, ki se začne opolnoči: obvestilo pride še prejšnji večer
reset([sub('p', { zacetek: true, noc: true, st: { zacetek: '2027-01-04' } })]);
await W._elNotify(env, M._elUre([...A, ...tocke('2027-01-05', h => (h < 2 ? 0 : 100))]), cas(4, 23, 45)); assert.equal(sent.length, 1);
code = 410; reset([sub('x', { jutri: true }), sub('y', {})]); await W._elNotify(env, ure, cas(4, 19));
assert.deepEqual(JSON.parse(store[W.EL_PUSH_KEY]).map(x => x.endpoint), ['y'], 'potekla naročnina se odstrani');

// 5. priklop
for (const s of ['body.site === "elektrika"', '_cronBeat(env, "elektrika"', 'path === "/elektrika"']) assert(src.includes(s), s);
assert(/elektrika: 20/.test(src), 'CRON_JOBS'); assert(!src.includes('@@JEDRO@@'));
const html = fs.readFileSync(path.join(ROOT, 'elektrika/index.html'), 'utf8');
for (const [, id] of js.matchAll(/\$\("([\w-]+)"\)/g)) assert(html.includes(`id="${id}"`), 'na strani manjka #' + id);
console.log('test_elektrika: vse v redu');
