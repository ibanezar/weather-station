// tools/test_vincenc.mjs — /vincenc/: ocene letnikov, sodba o pregovoru, besedila, napoved iz /snezak/vreme.bin, usklajenost s stranjo.
import assert from 'node:assert/strict'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), D = path.join(R, 'vincenc'), req = createRequire(import.meta.url), V = req(path.join(D, 'vincenc.js')), M = req(path.join(R, 'snezak', 'model.js')), P = JSON.parse(fs.readFileSync(path.join(D, 'podatki.json'))), html = fs.readFileSync(path.join(D, 'index.html'), 'utf8');
let n = 0, padli = 0; const t = (ime, f) => { try { f(); n++; console.log('✓', ime); } catch (e) { padli++; console.error('✗', ime + ':', e.message); } };

t('ocene: 60 letnikov, povprečja desetletij kot v zborniku (3,20 3,60 4,25 4,50 4,33 4,39)', () => {
  const L = Object.keys(P.ocene).map(Number); assert.equal(L.length, 60); assert.equal(Math.min(...L), 1966); assert.equal(Math.max(...L), 2025); assert.ok(L.every(l => P.ocene[l][0] >= 2 && P.ocene[l][0] <= 5 && P.ocene[l][1]));
  [3.2, 3.6, 4.25, 4.5, 4.33, 4.39].forEach((v, i) => assert.ok(Math.abs(P.desetletja[i] - v) <= .0501, i + ': ' + P.desetletja[i]));
  assert.equal(L.filter(l => P.ocene[l][0] === 5).length, 9); assert.equal(P.ocene[1980][1], 'zadosten'); assert.equal(P.ocene[2014][0], 3.4);
});
t('podatki o soncu so popolni in možni', () => {
  for (const k of P.kraji) for (const p of ['sonce', 'tx', 'pad', 'sneg']) { assert.equal(k[p].length, 2026 - P.od + 1, k.ime + ' ' + p); assert.ok(k[p].every(x => x !== null), k.ime + ' ' + p + ': manjkajo leta'); }
  for (const k of P.kraji) { assert.ok(k.sonce.every(x => x >= 0 && x <= 92), k.ime); assert.ok(k.tx.every(x => x > -25 && x < 22), k.ime); } for (const p of ['t', 'sonce', 'pad']) assert.ok(P.rast[p].length === 60 && P.rast[p].every(x => x !== null), 'rastna doba ' + p);
});
t('sodba o pregovoru', () => {
  const Q = { od: 2000, ocene: { 2000: [5, 'odličen'], 2001: [3, 'dober'], 2002: [5, 'odličen'], 2003: [4, 'prav dober'], 2004: [5, 'odličen'] }, desetletja: [0, 0, 0, 4, 4, 4], kraji: [{ ime: 'A', dezela: 'Podravje', dan: 8.4, sonce: [45, 80, 44, 80, null], tx: [1, 1, 1, 1, null], pad: [0, 0, 0, 0, null], sneg: [0, 0, 0, 0, null] }] };
  assert.deepEqual([2000, 2001, 2002, 2003, 2004].map(l => V.leto(Q, 0, l).izid), ['drzi', 'nedrzi', 'molci', 'nedrzi', null]); Q.kraji[0].dezela = 'Primorska'; assert.equal(V.leto(Q, 0, 2000).izid, null, 'ocene veljajo samo za Podravje');
  assert.equal(V.leto(Q, 0, 1999).h, null); assert.equal(V.ur(null), 'ni podatka o soncu');
});
t('besedila: ure in kozarec', () => {
  assert.deepEqual([0, .5, 1, 2, 3, 4.6, 8.3].map(V.ur), ['nič sonca', 'pol ure sonca', 'uro sonca', '2 uri sonca', '3 ure sonca', '5 ur sonca', '8 ur sonca']); assert.ok(V.gladina(5) > V.gladina(4) && V.gladina(4) > V.gladina(2) && V.gladina(2) > 0 && V.gladina(5) <= .97);
  const v = (h, s) => V.videz({ h, moz: 8.4, sneg: s, ocena: 4 }); assert.ok(v(8, 0).obl < .15 && v(0, 0).obl > .95 && v(0, 0).tok === 0 && v(8, 0).tok === 1); assert.ok(v(4, 0).sneg === 0 && v(4, 20).sneg > .9);
});
t('napoved: ure sonca iz korakov po 3 h', () => {
  const d = Date.UTC(2027, 0, 22), w = x => ({ t0: d - 24 * 36e5, dt: 3, T: Array(24).fill(0), dni: Array(24).fill(x) }), f = x => V.napoved(w(x), d, 46.5, 15.6, M.sonce);
  assert.ok(f(800) > 7 && f(800) < 9.5, 'jasno ' + f(800)); assert.equal(f(0), 0); assert.ok(f(150) > 1 && f(150) < f(400)); const kratek = w(800); kratek.T.length = 10; assert.equal(V.napoved(kratek, d, 46.5, 15.6, M.sonce), null, 'napoved, ki dneva ne pokriva v celoti');
});
t('kraji se ujemajo z vrsticami napovedi', () => { const K = JSON.parse(fs.readFileSync(path.join(R, 'snezak', 'kraji.json'))).kraji; for (const k of P.kraji) { assert.equal(K[k.i][0], k.ime); assert.ok(Math.hypot((K[k.i][1] - k.lat) * 111, (K[k.i][2] - k.lon) * 77) < 9, k.ime); } });
t('stran navaja izračunane številke in vir ocen', () => {
  const p = JSON.parse(execFileSync('node', [path.join(R, 'tools', 'vincenc_povzetek.mjs')], { maxBuffer: 1e7 })), m = p.kraji[0]; assert.ok(html.includes(`v ${m.soncnihDobrih} od ${m.soncnih} primerov`) && html.includes(`po oblačnem v ${m.oblacnihDobrih} od ${m.oblacnih}`), 'poženi generate_vincenc_page.py');
  assert.equal((html.match(/<circle class="[son]"/g) || []).length, 60); assert.ok(html.includes('Kmetijsko gozdarskega zavoda Maribor') && html.includes('ERA5')); assert.ok(!/undefined|NaN|None/.test(html.replace(/<script[\s\S]*?<\/script>/g, '')));
});
console.log(`${n} OK, ${padli} padlih`); process.exit(padli ? 1 : 0);
