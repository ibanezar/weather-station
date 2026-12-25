// tools/test_snezak.mjs — /snezak/: smer in velikost taljenja, zapis napovedi (Python ↔ JS), besedila, usklajenost s stranjo.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), D = path.join(R, 'snezak'), req = createRequire(import.meta.url), M = req(path.join(D, 'model.js')), S = req(path.join(D, 'snezak.js'));
const berem = f => { const b = fs.readFileSync(path.join(D, f)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
const K = S.kraji(JSON.parse(fs.readFileSync(path.join(D, 'kraji.json')))), W = M.beri(berem('vreme.bin')), html = fs.readFileSync(path.join(D, 'index.html'), 'utf8');
let n = 0; const t = (ime, f) => { f(); n++; console.log('✓', ime); };
const T0 = Date.UTC(2026, 0, 5), vr = o => { const w = { t0: T0, dt: 1 }; for (const [k, v] of Object.entries(Object.assign({ T: 5, Td: 3, v: 5, dni: 0, dif: 30, obl: 95, dez: 0, sneg: 0 }, o))) w[k] = Array(24 * 60).fill(v); return w; };
const dni = (o, p) => { const s = M.stopi(vr(o), Object.assign({ vis: 1.5, start: T0, lat: 46.3, lon: 14.9 }, p)); return { g: s.glava ? (s.glava - T0) / 864e5 : Infinity, v: s.vse ? (s.vse - T0) / 864e5 : Infinity, s }; };

t('kepe: višina in teža', () => {
  for (const v of [.4, 1.5, 4]) { const k = M.kepe(v), r = k.R || k; assert.ok(Math.abs(S.visina(r) - v) < v * .01, 'višina ' + v); assert.ok(r[0] > r[1] && r[1] > r[2]); }
  assert.ok(Math.abs(dni({}).s.m0 - 130) < 5, 'stran navaja okoli 130 kg');
});
t('taljenje: prava smer', () => {
  const a = dni({}); assert.ok(dni({ T: 10, Td: 8 }).g < a.g, 'topleje'); assert.ok(dni({ v: 25 }).g < a.g, 'veter'); assert.ok(dni({ Td: -5 }).g > a.g, 'suh zrak'); assert.ok(dni({ dez: 2 }).g < a.g, 'dež');
  assert.ok(dni({}, { vis: 3 }).g > a.g && dni({}, { vis: .75 }).g < a.g, 'velikost'); assert.equal(dni({ T: -5, Td: -8 }).g, Infinity); assert.ok(a.v > a.g);
  const o = { T: 2, Td: -3, dni: 500, obl: 10, dif: 60 }; assert.ok(dni(o, { senca: true }).g > dni(o).g, 'senca'); assert.ok(dni(o, { ob: Array(19).fill(60) }).g >= dni(o).g, 'za hribom');
});
t('številke, ki jih navaja besedilo', () => {
  const a = dni({}); assert.ok(a.g > 2.4 && a.g < 3.5, 'glava pri 5 °C: ' + a.g); assert.ok(a.v > 10 && a.v < 14, 'vse pri 5 °C: ' + a.v); assert.ok(dni({ T: 10, Td: 8, v: 20 }).g < 1, '10 °C in veter');
  const k = dni({}, { vis: 3 }).g / a.g; assert.ok(k > 2.3 && k < 2.75, 'dvakrat višji: ' + k);
  const w = JSON.parse(fs.readFileSync(path.join(R, 'tools', 'snezak_video_vreme.json'))), p = JSON.parse(fs.readFileSync(path.join(D, 'preizkus.json'))), s = M.stopi(w, { vis: 1.5, start: w.t0, lat: 46.32, lon: 14.92 });
  assert.equal(new Date(w.t0).toISOString().slice(0, 16) + 'Z', p.start); assert.ok(Math.abs((s.glava - w.t0) / 864e5 - p.glava_dni) < .2 && Math.abs((s.vse - w.t0) / 864e5 - p.vse_dni) < .2, 'preizkus.json ne ustreza modelu'); assert.ok(html.includes(p.besedilo));
});
t('potek: voda + sneg = začetna masa, premeri ne rastejo', () => {
  const s = dni({ T: 6, dez: .3 }).s; for (let i = 1; i < s.pot.length; i++) for (const j of [0, 1, 2]) assert.ok(s.pot[i].R[j] <= s.pot[i - 1].R[j] + 1e-9); assert.ok(s.pot.at(-1).m < .01); assert.ok(s.glava > s.pot[0].ms && s.glava < s.vse);
  const z = s.vzrok; assert.ok(Math.abs(z.sonce + z.zrak + z.dez - s.m0) < s.m0 * .15, 'vzroki ' + JSON.stringify(z));
});
t('razpon obsega osrednji izid v vseh krajih', () => {
  const start = Math.floor(W.osvezeno / 36e5) * 36e5; for (const k of K.filter((_, i) => i % 9 === 0)) { const r = M.razpon(W.kraj(k.i), { vis: 1.5, start, lat: k.lat, lon: k.lon, ob: k.ob }), f = x => x || Infinity; assert.ok(f(r.prej.glava) <= f(r.sred.glava) && f(r.sred.glava) <= f(r.pozneje.glava), k.ime);
    const p = S.povej(r, start, W.konec), b = [p.velika, p.pod, p.kratko, ...p.opis].join(' '); assert.ok(!/undefined|NaN|null|  |\.\./.test(b), k.ime + ': ' + b); }
});
t('napoved: obseg in zdrave vrednosti', () => {
  assert.equal(K.length, 292); assert.equal(W.krajev, 292); assert.equal(new Set(K.map(k => k.slug)).size, 292); assert.ok(W.konec - W.osvezeno > 7 * 864e5);
  for (const k of K) { const w = W.kraj(k.i); assert.equal(k.ob.length, 19, k.ime); assert.ok(w.T.every(x => x > -35 && x < 28.75), k.ime); assert.ok(w.obl.every(x => x <= 100) && w.Td.every((x, i) => x <= w.T[i]), k.ime); }
  const m = n => { const w = W.kraj(K.find(k => k.ime === n).i).T; return w.reduce((a, b) => a + b, 0) / w.length; }; assert.ok(m('Kredarica') < m('Ljubljana') && m('Ljubljana') < m('Koper'), 'vrstni red krajev v datoteki');
});
t('zapis v Pythonu bere JS enako', () => {
  const b = execFileSync('python3', ['-c', `
import sys; sys.path.insert(0, 'tools'); import snezak_vreme as v
def k(a): return {'temperature_2m': [a + i * .25 for i in range(7)], 'dew_point_2m': [a + i * .25 - 2 for i in range(7)], 'wind_speed_10m': [10] * 7, 'direct_normal_irradiance': [0, 100, 200, 300, 400, 400, 400], 'diffuse_radiation': [30] * 7, 'cloud_cover': [50] * 7, 'rain': [9, .5, .5, .5, 0, 0, 0], 'showers': [0] * 7, 'snowfall': [0, 0, 0, 0, 1, 1, 1]}
sys.stdout.buffer.write(v.zapakiraj([k(0), k(8)], 490000, 29400000)[0])`], { cwd: R });
  const w = M.beri(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), a = w.kraj(1); assert.equal(w.t0, 490000 * 36e5); assert.equal(w.osvezeno, 29400000 * 6e4); assert.equal(w.krajev, 2); assert.equal(a.T.length, 2);
  assert.deepEqual([a.T[0], a.T[1], a.v[0], a.dni[0], a.dni[1], a.dif[0], a.obl[0], a.dez[0], a.dez[1], a.sneg[1]], [8.25, 9, 10, 200, 400, 30, 50, 1.5, 0, 3]); assert.ok(Math.abs(a.Td[0] - 6.25) < 1e-9); assert.equal(w.kraj(0).T[0], .25);
});
t('datumi po našem času in slovnica', () => {
  assert.equal(S.dan(Date.UTC(2026, 11, 31, 23, 30)), '1. januarja'); assert.equal(S.doDne(Date.UTC(2027, 0, 18, 12)), 'ponedeljka, 18. januarja'); assert.equal(S.zamik(Date.UTC(2027, 2, 28, 0, 59)), 1); assert.equal(S.zamik(Date.UTC(2027, 2, 28, 1)), 2); assert.equal(S.zamik(Date.UTC(2026, 9, 25, 1)), 1);
  assert.deepEqual([1, 2, 3, 5, 101, 102].map(S.dni), ['1 dan', '2 dneva', '3 dnevi', '5 dni', '101 dan', '102 dneva']); assert.equal(S.goli('Rečica ob Savinji'), 'recica-ob-savinji');
});
t('stran: kraji, navedbe in opozorila', () => {
  for (const m of html.matchAll(/data-kraj="([^"]+)"/g)) assert.ok(K.some(k => k.slug === m[1]), m[1]); const d = S.lok(W.osvezeno).toISOString().slice(0, 10); assert.ok(html.includes(`postavljen ${S.dan(W.osvezeno)}`) && html.includes(`"dateModified": "${d}`) || html.includes(`"dateModified":"${d}`), 'stran ni iz te napovedi: poženi generate_snezak_page.py');
  for (const s of ['Open-Meteo', 'CC BY 4.0', 'Copernicus DEM', 'Izračuna še nismo preverili na pravem snežaku', 'Musopen']) assert.ok(html.includes(s), s); assert.ok(!/indoor|notranj/i.test(html));
});
console.log(`${n} preizkusov v redu`);
