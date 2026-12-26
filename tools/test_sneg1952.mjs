// Test /sneg-1952/: podatki, stavki o višini, geometrija prizora, usklajenost konstant in gradiva. Brez omrežja: node tools/test_sneg1952.mjs
import { readFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
const R = new URL('..', import.meta.url).pathname, r = createRequire(import.meta.url), S = r(R + 'sneg-1952/sneg.js'), P = r(R + 'sneg-1952/prizor.js'), D = JSON.parse(readFileSync(R + 'sneg-1952/kraji.json')), beri = f => readFileSync(R + f, 'utf8');
let n = 0; const test = (ime, f) => { f(); n++; console.log('✓', ime); }, K = i => S.kraj(D, S.najdi(D, i));

test('podatki: 292 krajev, vsak ima razred, 15 meritev je v razredu s karte ali tik ob njem', () => {
  assert.equal(D.kraji.length, 292); assert.equal(D.dan, '1952-02-15'); assert.equal(D.meje.length, 8);
  for (const k of D.kraji) { assert.ok(k[4] >= 0 && k[4] < 8, k[0]); assert.ok(k[1] > 45.4 && k[1] < 46.9 && k[2] > 13.3 && k[2] < 16.65, k[0]); }
  const m = D.kraji.filter(k => k[5]); assert.equal(m.length, 15); for (const k of m) { const [a, b] = D.meje[k[4]]; assert.ok(k[5] >= a - 13 && k[5] <= b + 13, k[0] + ' ' + k[5]); assert.ok(k[6] === null || k[6] < k[5]); }
});
test('meritve iz poročila ARSO', () => { for (const [i, a, b] of [['Ljubljana', 48, 146], ['Kočevje', 39, 141], ['Bovec', 66, 188], ['Bled', 58, 180], ['Postojna', 10, 94], ['Ribnica', 5, 128], ['Gornji Grad', 49, 130], ['Idrija', 72, 201]]) { const q = K(i); assert.deepEqual([q.prej, q.izm, q.cm], [a, b, b], i); } });
test('Celje, Maribor in Slovenj Gradec imajo najvišjo odejo 16. februarja', () => { assert.deepEqual(D.kraji.filter(k => k[7]).map(k => k[0]).sort(), ['Celje', 'Maribor', 'Slovenj Gradec']); assert.equal(K('Maribor').dan, 16); assert.equal(K('Ljubljana').dan, 15); assert.equal(S.napisi(D, S.najdi(D, 'Celje'), 170).dan, '16. februarja 1952'); });
test('razredi s karte: Pomurje 40–80, Rečica 80–120, Koper skoraj nič', () => { assert.equal(S.sneg(K('Murska Sobota')), '40–80 cm'); assert.equal(S.sneg(K('Rečica ob Savinji')), '80–120 cm'); assert.equal(S.sneg(K('Koper')), 'manj kot 3 cm'); assert.equal(S.sneg(K('Kranjska Gora')), 'več kot 200 cm'); assert.equal(S.sneg(K('Ljubljana')), '146 cm'); });
test('prikazana višina je znotraj razreda', () => { S.PRIKAZ.forEach((c, i) => assert.ok(c > D.meje[i][0] && c < D.meje[i][1], i)); });
test('del telesa narašča s snegom', () => {
  const red = ['', ...S.DELI.map(d => d[1])]; let p = 0; for (let c = 0; c <= 230; c++) { const i = red.indexOf(S.del(c, 170)); assert.ok(i >= p, c); p = i; } assert.equal(S.del(170, 170), null); assert.equal(S.del(169, 170), 'vrha glave');
  for (const [c, d] of [[2, ''], [48, 'kolen'], [88, 'bokov'], [100, 'pasu'], [120, 'prsi'], [146, 'brade'], [160, 'oči']]) assert.equal(S.del(c, 170), d, c);
});
test('stavki: meritev, razpon, skoraj nič, čez glavo', () => {
  assert.equal(S.segal(K('Ljubljana'), 170), 'Sneg bi vam segal do brade.'); assert.equal(S.segal(K('Ljubljana'), 120), 'Sneg bi vam segal čez glavo.'); assert.equal(S.segal(K('Rečica ob Savinji'), 170), 'Sneg bi vam segal od bokov do prsi.');
  assert.equal(S.segal(K('Koper'), 170), 'Snega skoraj ni bilo.'); assert.equal(S.segal(K('Kranjska Gora'), 210), 'Sneg bi vam segal vsaj do oči.'); assert.equal(S.segal(K('Kranjska Gora'), 180), 'Sneg bi vam segal čez glavo.'); assert.equal(S.segal(K('Solčava'), 165), 'Sneg bi vam segal od prsi pa čez glavo.');
  for (const k of D.kraji) for (let v = 60; v <= 210; v += 5) { const s = S.segal(S.kraj(D, D.kraji.indexOf(k)), v); assert.ok(/^(Sneg bi|Sneg vam|Snega skoraj)/.test(s) && !/undefined|null| do \.|od  /.test(s), k[0] + v + s); }
});
test('rast snega: začne pri prejšnji, konča pri končni višini', () => { assert.equal(S.rast(0, 48, 146, 5), 48); assert.equal(S.rast(5, 48, 146, 5), 146); assert.equal(S.rast(99, 48, 146, 5), 146); let p = 0; for (let t = 0; t <= 5; t += .1) { const v = S.rast(t, 0, 100, 5); assert.ok(v >= p); p = v; } });
test('iskanje: brez šumnikov in po začetku imena', () => { assert.equal(K('crnomelj').ime, 'Črnomelj'); assert.equal(K('recica').ime, 'Rečica ob Savinji'); assert.equal(S.najdi(D, 'xyz'), -1); assert.equal(D.kraji[S.najblizji(D, 46.05, 14.5).i][0], 'Ljubljana'); });
test('prizor: človek je tako visok kot palica pri isti višini, sneg narašča navzgor', () => {
  let p = 9; for (let z = 0; z <= 2.8; z += .1) { const y = P.lega(z).y; assert.ok(y < p); p = y; }
  assert.ok(P.lega(1).y - P.lega(2).y > P.lega(0).y - P.lega(1).y, 'kamera je nad snegom: višji deli so bliže in zato večji');
  for (const k of ['odrasel', 'otrok']) { const L = P.LIKA[k], g = P.lega(1.75); assert.ok(Math.abs(L.o[1] - g.y) < .02, k + ' vrh ' + L.o[1] + ' ' + g.y); assert.ok(Math.abs(L.n[1] - P.lega(0).y) < .001); }
  for (const [c, a] of [[0, 0], [10, 0], [15, 1], [146, 8], [280, 14], [400, 14]]) assert.equal(P.par(c).a, a, c); assert.equal(P.par(400).m, 1);
});
test('izrez obdrži palico in človeka na vseh oblikah odra', () => { for (const [w, h] of [[390, 488], [800, 690], [1080, 1350], [1920, 1080], [756, 630]]) { const [a, b, c, d] = P.izrez(w, h); assert.ok(a >= 0 && b >= 0 && c <= 1.0001 && d <= 1.0001); assert.ok(a < .245 && c > .72, w + 'x' + h + ' ' + a + ' ' + c); assert.ok(b <= .27 && d > .86, w + 'x' + h + ' ' + b + ' ' + d); assert.ok(Math.abs((c - a) * 1.2 / (d - b) - w / h) < .01); } });
test('gradivo: vse sličice obstajajo, stran jih navaja', () => { const h = beri('sneg-1952/index.html'); for (const c of P.VIS) { assert.ok(existsSync(`${R}sneg-1952/s-${c}.webp`), c); assert.ok(existsSync(`${R}sneg-1952/s-${c}-m.webp`), c + '-m'); assert.ok(h.includes(`/sneg-1952/s-${c}$.webp?v=`), c); } for (const f of ['prag', 'odrasel', 'otrok', 'karta']) assert.ok(h.includes(`/sneg-1952/${f}.webp?v=`), f); });
test('stran: vir ARSO, okvir karte je v obeh skriptah enak, glasba je navedena', () => {
  const h = beri('sneg-1952/index.html'), o = s => /OKVIR = \(([^)]*)\)/.exec(s)[1]; assert.ok(h.includes('Vir: ARSO')); assert.ok(h.includes('Agencija Republike Slovenije za okolje')); assert.equal(o(beri('tools/generate_sneg1952_page.py')), o(beri('tools/build_sneg_1952_karta.py'))); assert.ok(h.includes('Johannes Brahms') && h.includes('data-glasba='));
  const L = s => /LIK = \(([^)]*)\)/.exec(s)[1].replace(/\s/g, ''); assert.equal(L(beri('tools/sneg_1952_izris/scena.py')), L(beri('tools/sneg_1952_izris/pakiraj.py')));
});
console.log(`${n} preizkusov, vsi v redu`);
