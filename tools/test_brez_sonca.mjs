// tools/test_brez_sonca.mjs — /brez-sonca/: čista logika strani, skladnost podatkov, ploščic, strani in CSV.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), D = path.join(R, 'brez-sonca'), B = createRequire(import.meta.url)(path.join(D, 'brezsonca.js'));
const P = JSON.parse(fs.readFileSync(path.join(D, 'naselja.json'))), N = B.pripravi(P), html = fs.readFileSync(path.join(D, 'index.html'), 'utf8');
let n = 0; const t = (ime, f) => { f(); n++; console.log('✓', ime); };

t('datumi in sezona', () => {
  assert.equal(B.datum(0, 1), '21. decembra'); assert.equal(B.datum(-50), '1. november'); assert.equal(B.datum(79, 1), '10. marca'); assert.equal(B.datum(43, 1), '2. februarja');
  assert.equal(B.danes(Date.UTC(2027, 0, 11, 9)), 21); assert.equal(B.danes(Date.UTC(2026, 11, 20, 23, 30)), 0); assert.equal(B.danes(Date.UTC(2031, 1, 1, 9)), 42);   // tudi druga leta, po našem času
  assert.equal(B.danes(Date.UTC(2027, 5, 1)), null); assert.equal(B.danes(Date.UTC(2027, 9, 31, 12)), null); assert.equal(B.danes(Date.UTC(2027, 10, 1, 12)), -50);
});
t('slovnica števil', () => {
  assert.deepEqual([1, 2, 3, 5, 101, 102, 104, 111].map(B.his), ['1 hiša', '2 hiši', '3 hiše', '5 hiš', '101 hiša', '102 hiši', '104 hiše', '111 hiš']);
  assert.equal(B.ur(85), '1 ura in 30 minut'); assert.equal(B.ur(300), '5 ur'); assert.equal(B.ur(119), '2 uri'); assert.equal(B.ur(20), '20 minut');
});
t('vsota po naseljih = vsa Slovenija, vsak dan', () => {
  assert.equal(N.reduce((s, q) => s + q.his, 0), P.his); assert.equal(N.reduce((s, q) => s + q.brez, 0), P.brez); assert.equal(B.vSloveniji(P, 0), P.brez);
  for (const d of [-60, -30, -5, 5, 21, 43, 60]) assert.equal(N.reduce((s, q) => s + B.vSenci(q, d), 0), B.vSloveniji(P, d), 'dan ' + d);
});
t('naselja: urejeno, v mejah, največ na obrat', () => {
  for (const q of N) {
    assert.ok(q.brez <= q.his && q.r0 <= q.brez && (q.r1 >= q.brez), q.oznaka); assert.equal(q.b.length, q.brez); assert.equal(q.a.length, q.brez); assert.ok(q.lat > 45.4 && q.lat < 46.9 && q.lon > 13.3 && q.lon < 16.7, q.oznaka);
    for (let i = 1; i < q.b.length; i++) assert.ok(q.b[i] >= q.b[i - 1] && q.a[i] >= q.a[i - 1]); if (q.brez) { assert.equal(B.vSenci(q, 0), q.brez); assert.ok(B.vSenci(q, 25) <= q.brez && B.vSenci(q, 60) <= B.vSenci(q, 40)); assert.equal(q.naj, 0); }
  }
});
t('iskanje: oznake enolične, imena s strešicami in brez', () => {
  const s = new Map(); for (const q of N) { const k = q.slug; if (s.has(k)) console.log('  enak naslov', k); s.set(k, q); } assert.ok(N.length - s.size <= 2, 'preveč enakih');
  assert.equal(B.najdi(N, 'cezsoca').ime, 'Čezsoča'); assert.equal(B.najdi(N, ' ČEZSOČA ').ime, 'Čezsoča'); assert.equal(B.najdi(N, 'Polje (Bohinj)').obcina, 'Bohinj'); assert.equal(B.najdi(N, 'Jesenice').obcina, 'Jesenice'); assert.equal(B.najdi(N, 'xyz'), null); assert.equal(B.najdi(N, ''), null);
  assert.equal(B.predlogi(N, 'rečica ob', 5)[0].ime, 'Rečica ob Savinji'); assert.equal(B.najblizje(N, 46.314, 13.557).q.ime, 'Čezsoča');
});
t('besedila brez praznin', () => { for (const q of N) { const p = B.povej(q), b = [p.velika, p.pod, ...p.opis].join(' '); assert.ok(!/undefined|NaN|null|  /.test(b), q.oznaka + ': ' + b); assert.ok(p.opis.length); } });
t('Slovenija na strani se ujema s podatki', () => {
  assert.ok(html.includes(`brez neposrednega sonca ${P.brez} hiš`)); for (const m of html.matchAll(/data-kraj="([^"]+)"/g)) assert.ok(B.najdi(N, m[1]) && B.najdi(N, m[1]).slug === m[1], m[1]);
  const c = B.najdi(N, 'cezsoca'), dat = (L, pred) => B.datum(pred ? 1 - Math.round(B.sredina(L)) : Math.round(B.sredina(L)), 1); assert.ok(html.includes(`izgubi okoli ${dat(c.a, 1)} in ga dobi nazaj okoli ${dat(c.b)}, zadnja pa šele okoli ${B.datum(c.b.at(-1), 1)}`), 'Čezsoča');
  const v = fs.readFileSync(path.join(D, 'kraji-brez-sonca.csv'), 'utf8').trim().split('\n').slice(1).map(r => r.split(';')); assert.equal(v.length, N.filter(q => q.brez).length); assert.equal(v.reduce((s, r) => s + +r[3], 0), P.brez);
  assert.ok(!/ulica|hisna_st|naslov/i.test(fs.readFileSync(path.join(D, 'kraji-brez-sonca.csv'), 'utf8').split('\n')[0]), 'samo vsote po naseljih, brez naslovov');
});
t('ploščice: vsako naselje ima svojo, hiše se ujemajo', () => {
  let h = 0, s = 0; const ima = new Set(fs.readdirSync(path.join(D, 'p')));
  for (const f of ima) { const b = fs.readFileSync(path.join(D, 'p', f)), l1 = b.readUInt32LE(0), l2 = b.readUInt32LE(4), k = b.readUInt32LE(8); assert.equal(b.length, 12 + l1 + l2 + 4 * k, f); assert.equal(b.toString('latin1', 12, 16) + b.toString('latin1', 12 + l1, 16 + l1), 'RIFFRIFF', f); for (let i = 0; i < k; i++) if (b[12 + l1 + l2 + 4 * i + 3]) s++; h += k; }
  assert.ok(h > P.his * .97 && h <= P.his, `hiš v ploščicah ${h}`); assert.ok(s > P.brez * .97 && s <= P.brez, `brez sonca ${s}`);
  for (const q of N) for (const [a, o] of [[q.lat, q.lon], [q.gla, q.glo]]) assert.ok(ima.has(`${Math.floor(o / .1 + 1e-9)}_${Math.floor(a / .07 + 1e-9)}.bin`), q.oznaka);
});
console.log(`${n} preizkusov`);
