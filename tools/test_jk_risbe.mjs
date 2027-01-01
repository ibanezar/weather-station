/* Skupna galerija risb Ježkovega kviza (/jk-risbe/*) v PRAVEM worker.js: lastništvo, 409 namesto povoženja, koš, meje.
 * Poganjanje: node tools/test_jk_risbe.mjs */
import { createHash } from 'node:crypto';
import { jkWorker } from './_jk_worker.mjs';

const w = await jkWorker();
let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };
const A = 'a'.repeat(64), B = 'b'.repeat(64), C = 'c'.repeat(64);
const call = (p, method = 'GET', body, token = A, h = {}) => w.fetch(new Request('https://api.meteorec.si/jk-risbe' + p, {
  method, body, headers: { Origin: 'https://meteorec.si', 'CF-Connecting-IP': '7.7.7.7', ...(token ? { Authorization: 'Bearer ' + token } : {}), ...h } }));
const st = async (...a) => (await call(...a)).status;
const png = (c) => new Uint8Array(100).fill(c);
const W = (s) => JSON.stringify({ w: { iv: 'iv' + s, data: 'data' + s } });
const D = 'jk-risbe/d/', KOS = 'jk-risbe/kos/';

check(await st('/seznam', 'GET', undefined, null) === 401 && await st('/seznam', 'GET', undefined, 'kratek') === 401, 'brez žetona ali z neveljavnim: 401');
check(await st('/seznam') === 403 && await st('/d/risba1?v=v1-aaa&base=', 'PUT', png(1)) === 403, 'dokler galerije nihče ne prevzame, ni branja in pisanja');
check(await st('/kljuc') === 404, 'ključ: galerija je prosta');
check(await st('/kljuc', 'PUT', '{"w":1}') === 400, 'neveljaven ključ: 400');
check(await st('/kljuc', 'PUT', W('1')) === 200, 'prva naprava prevzame galerijo');
check((await (await call('/kljuc')).json()).w.data === 'data1', 'druga naprava z istim geslom dobi zavit ključ');
check(!w.store.get('jk-risbe/lastnik.json').body.toString().includes(A), 'žeton ni shranjen v odprti obliki');
for (const [p, m, b] of [['/kljuc', 'GET'], ['/kljuc', 'PUT', W('x')], ['/seznam', 'GET'], ['/d/risba1', 'GET'], ['/d/risba1?v=v1-aaa', 'PUT', png(1)], ['/d/risba1?base=', 'DELETE'], ['/obnovi', 'POST']])
  check(await st(p, m, b, B) === 403, `tuj žeton: 403 (${m} ${p})`);
await call('/kljuc', 'PUT', W('2'));
check((await (await call('/kljuc')).json()).w.data === 'data1', 'ponovni prevzem ne zamenja ključa galerije');

check(await st('/d/risba1?v=v1-aaa&base=', 'PUT', png(1)) === 200, 'nova risba');
check(await st('/d/risba1?v=v1-aaa&base=', 'PUT', png(1)) === 200, 'ponovitev istega pošiljanja ni spor');
check(await st('/d/risba1?v=v9-bbb&base=', 'PUT', png(9)) === 409, 'druga naprava brez osnove: 409');
check(await st('/d/risba1?v=v2-aaa&base=v1-aaa', 'PUT', png(2)) === 200, 'nadaljevanje iz prave različice');
check(await st('/d/risba1?v=v3-bbb&base=v1-aaa', 'PUT', png(3)) === 409, 'nadaljevanje iz stare različice: 409');
const r = await call('/d/risba1');
check(new Uint8Array(await r.arrayBuffer())[0] === 2 && r.headers.get('Cache-Control') === 'no-store', 'branje vrne zadnjo različico, brez predpomnjenja');
check(await st('/d/risba1?base=v1-aaa', 'DELETE') === 409 && !w.store.has(KOS + 'risba1'), 'izbris stare različice: 409, nova ostane');
check(await st('/d/risba1?base=v2-aaa', 'DELETE') === 200 && await st('/d/risba1') === 404, 'izbris');
let l = await (await call('/seznam')).json();
check(JSON.stringify(l) === JSON.stringify({ d: [['risba1', 'v2-aaa', 1]], kos: 1 }), 'seznam pove, da je izbrisana, in šteje koš');
check(await st('/d/risba1?v=v4-bbb&base=v2-aaa', 'PUT', png(4)) === 409, 'izbrisane risbe se ne oživi s pošiljanjem');
check(await st('/d/risba1?base=v2-aaa', 'DELETE') === 200 && await st('/d/nikoli1?base=', 'DELETE') === 200, 'ponovni izbris in izbris neznane: 200');
check((await (await call('/obnovi', 'POST')).json()).n === 1 && new Uint8Array(await (await call('/d/risba1')).arrayBuffer())[0] === 2, 'vrnitev iz koša');
l = await (await call('/seznam')).json();
check(l.d[0][1] === 'v2-aaa' && l.d[0][2] === 0 && l.kos === 0, 'po vrnitvi je različica ista, koš prazen');

await call('/d/risba1?base=v2-aaa', 'DELETE');
const day = 86400_000, tick = async (hour) => { await w.mod.default.scheduled({ cron: '18 * * * *', scheduledTime: Date.UTC(2027, 0, 5, hour, 18) }, w.env, w.ctx); await Promise.all(w.waits); };
globalThis.fetch = async () => new Response('{}');
w.store.get(KOS + 'risba1').meta.izbrisana = String(Date.now() - 29 * day); await tick(1);
check(w.store.has(KOS + 'risba1'), 'po 29 dneh je risba še v košu');
w.store.get(KOS + 'risba1').meta.izbrisana = String(Date.now() - 31 * day); await tick(1);
check(!w.store.has(KOS + 'risba1') && w.store.has(D + 'risba1'), 'po 31 dneh izgine iz koša, nagrobnik ostane');

check(await st('/d/../x', 'GET') === 404 && await st('/d/a/b', 'GET') === 404 && await st('/d/RISBA11?v=v1-aaa', 'PUT', png(1)) === 404, 'neveljaven id: 404');
check(await st('/d/risba2?v=../x&base=', 'PUT', png(1)) === 400, 'neveljavna različica: 400');
check(await st('/d/risba2?v=v1-aaa&base=', 'PUT', new Uint8Array(3_000_001)) === 413 && await st('/d/risba2?v=v1-aaa&base=', 'PUT', new Uint8Array(3)) === 413, 'prevelika ali prazna: 413');
for (let i = 0; i < 1100; i++) w.store.set(D + 'grob' + i, { body: Buffer.alloc(0), meta: { v: 'v1-aaa', izbrisana: '1' }, etag: 'x' });
check((await (await call('/seznam')).json()).d.length === 1101, 'seznam čez 1000 zapisov je popoln');
for (let i = 0; i < 600; i++) w.store.set(D + 'polno' + i, { body: Buffer.alloc(50), meta: { v: 'v1-aaa' }, etag: 'x' + i });
check(await st('/d/risba3?v=v1-aaa&base=', 'PUT', png(1)) === 507, 'nad 600 risb: 507');
check(await st('/d/polno1?v=v2-aaa&base=v1-aaa', 'PUT', png(1)) === 200, 'obstoječa risba se pri polni galeriji še shrani');

const hc = createHash('sha256').update(C).digest('hex');
check(await st('/kljuc', 'PUT', JSON.stringify({ ...JSON.parse(W('3')), novi: hc })) === 200, 'menjava gesla s starim žetonom');
check(await st('/seznam') === 403 && await st('/seznam', 'GET', undefined, C) === 200 && (await (await call('/kljuc', 'GET', undefined, C)).json()).w.data === 'data3', 'po menjavi velja samo nov žeton');
check((await w.fetch(new Request('https://api.meteorec.si/jk-risbe/seznam', { headers: { Origin: 'https://tuja.si', Authorization: 'Bearer ' + C } }))).status === 403, 'tuja stran: 403');

console.log(fails ? `\n${fails} NAPAK` : '\nVse v redu');
process.exit(fails ? 1 : 0);
