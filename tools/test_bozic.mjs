// Test /bozicni-casovni-stroj/: zapis karte.json, logika stroj.js (izrezana iz prave datoteke) in usklajenost s stranjo. Brez omrežja.
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const R = new URL('../', import.meta.url), read = p => readFileSync(new URL(p, R), 'utf8');
const m = { exports: {} }; vm.runInNewContext(read('bozicni-casovni-stroj/stroj.js'), { module: m });
const S = m.exports, d = JSON.parse(read('bozicni-casovni-stroj/karte.json')), page = read('bozicni-casovni-stroj/index.html');
const gen = read('tools/generate_bozic_page.py'), js = read('bozicni-casovni-stroj/stroj.js');
let bad = 0; const ok = (n, c) => { console.log((c ? 'ok   ' : 'FAIL ') + n); if (!c) bad++; };

const maps = d.karte.map(s => S.decode(s, 6)), prob = S.decode(d.verjetnost, 10), cells = S.cellsOf(d);
ok('ena karta na leto', maps.length === d.do - d.od + 1 && d.od === 1961);
ok('vsaka karta ima vse celice', maps.every(g => g.length === d.n && g.every(v => v >= 0 && v <= 5)));
ok('verjetnost ima vse celice', prob.length === d.n && prob.every(v => v >= 0 && v <= 9));
ok('maska: n celic v mreži', cells.length === d.n && cells[d.n - 1] < d.w * d.h);
ok('površina Slovenije 19–22 tisoč km²', d.n > 19000 && d.n < 22000);
ok('kraji so na karti, brez dvojnikov', d.kraji.every(k => k[1] >= 0 && k[1] < d.n) && new Set(d.kraji.map(k => k[0].toLowerCase())).size === d.kraji.length);
const id = Object.fromEntries(d.kraji), P = n => S.place(maps, prob, d.od, id[n], d.od), xy = n => [cells[id[n]] % d.w, Math.floor(cells[id[n]] / d.w)];
// zračne razdalje na mreži 1 km (lega krajev)
const dist = (a, b) => Math.hypot(xy(a)[0] - xy(b)[0], xy(a)[1] - xy(b)[1]);
ok('Ljubljana–Maribor ~104 km', Math.abs(dist('Ljubljana', 'Maribor') - 104) < 4);
ok('Koper–Murska Sobota ~224 km', Math.abs(dist('Koper', 'Murska Sobota') - 224) < 5);
// vrednosti, odčitane s slik ARSO
const at = (y, n) => maps[y - d.od][id[n]];
ok('1999: Murska Sobota 5–10, Celje 10–20, Koper kopno', at(1999, 'Murska Sobota') === 2 && at(1999, 'Celje') === 3 && at(1999, 'Koper') === 0);
ok('1969: Novo mesto 20–50; 1976: Ljubljana kopno', at(1969, 'Novo mesto') === 4 && at(1976, 'Ljubljana') === 0);
ok('opozorilo: Bovec in Rečica da, Ljubljana in Celje ne', P('Bovec').over && P('Rečica ob Savinji').over && !P('Ljubljana').over && !P('Celje').over);
const born = S.place(maps, prob, d.od, id['Celje'], 2000);
ok('leto rojstva zoži štetje', born.total === d.do - 1999 && born.white <= P('Celje').white && born.series.length === maps.length);
ok('sklanjatev', ['a', 'b', 'c', 'c', 'd', 'a'].join() === [1, 2, 3, 4, 5, 101].map(n => S.plural(n, 'a', 'b', 'c', 'd')).join());
ok('odstotki', S.pctTxt(0) === '0 %' && S.pctTxt(.2) === 'manj kot 1 %' && S.probTxt({ lo: 0, hi: 10 }) === 'manj kot 10 %' && S.probTxt({ lo: 30, hi: 40 }) === '30–40 %');
// namerna podvojitev: konstante v generatorju in stroj.js; tabela na strani = izračun v JS
for (const c of ['NEW_METHOD', 'OVER']) ok(c + ' enak v generatorju in stroj.js', gen.match(new RegExp('^' + c + ' = (\\d+)', 'm'))[1] === js.match(new RegExp('var ' + c + ' = (\\d+)'))[1]);
for (const n of ['Celje', 'Koper', 'Rečica ob Savinji', 'Kranjska Gora']) {
  const r = P(n); ok('tabela na strani: ' + n, page.includes(`<th>${n}</th><td>${S.probTxt(r)}</td><td>${r.white} od ${r.total}${r.over ? ' *' : ''}</td><td>${r.last ?? 'nikoli'}</td>`));
}
ok('skriti gumbi kviza so res skriti (display:grid ne povozi hidden)', read('bozicni-casovni-stroj/stroj.css').includes('.cs [hidden]{display:none!important}'));
ok('vir ARSO je naveden', page.includes('Vir: Agencija Republike Slovenije za okolje') && js.includes('Vir: ARSO'));
if (bad) { console.error(`✗ ${bad} napak`); process.exit(1); } console.log('✓ vse v redu');
