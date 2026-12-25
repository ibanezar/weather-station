// Test /prvo-sonce/: ure (kraji.json), obzorja, logika sonce.js in prizor.js (izrezani iz pravih datotek) ter usklajenost s stranjo in CSV. Brez omrežja.
import { readFileSync, existsSync } from 'node:fs';
import vm from 'node:vm';
const R = new URL('../', import.meta.url), read = p => readFileSync(new URL(p, R), 'utf8');
const m = { exports: {} }; vm.runInNewContext(read('prvo-sonce/sonce.js'), { module: m, Math, Date });
const g = {}; vm.runInNewContext(read('prvo-sonce/prizor.js') + ';this.P = globalThis.PrvoSoncePrizor', g);
const S = m.exports, P = g.P, D = JSON.parse(read('prvo-sonce/kraji.json')), O = JSON.parse(read('prvo-sonce/obzorja.json')), K = D.kraji.map(S.kraj), page = read('prvo-sonce/index.html'), py = read('tools/build_prvo_sonce.py');
let bad = 0; const ok = (n, c) => { console.log((c ? 'ok   ' : 'FAIL ') + n); if (!c) bad++; };
const N = n => K.find(k => k.ime === n), T = n => S.ura(N(n).med);

ok('vsi kraji iz data/bozicek-kraji.json, brez dvojnikov', K.length === JSON.parse(read('data/bozicek-kraji.json')).kraji.length && new Set(K.map(k => k.ime.toLowerCase())).size === K.length);
ok('kraji so urejeni po uri', K.every((k, i) => !i || k.med >= K[i - 1].med));
// ure so objavljene in deljene: sprememba mora biti namerna
ok('objavljene ure so enake', T('Ljubljana') === '8.05' && T('Maribor') === '7.47' && T('Koper') === '8.03' && T('Celje') === '8.14' && T('Kranjska Gora') === '10.50' && T('Rečica ob Savinji') === '8.20');
ok('razpon naselja objema polovico', K.every(k => k.med > 9000 || (k.p10 <= k.med && (k.p90 == null || k.p90 >= k.med))));
ok('ravno obzorje je med 7.36 in 7.52', K.every(k => k.ravno > 456 && k.ravno < 472));
ok('nihče nima sonca prej kot 10 minut pred ravnim obzorjem', K.every(k => k.med > k.ravno - 10));
ok('minuta 0 = 1. 1. 2027 ob 0.00 po našem času', S.POLNOC * 6e4 === Date.UTC(2026, 11, 31, 23, 0));
ok('stanje pred/zivo/po', S.stanje(441.9) === 'pred' && S.stanje(442) === 'zivo' && S.stanje(780) === 'po');
// lega sonca: v Ljubljani 1. 1. 2027 opoldne po soncu (okoli 12.05) približno 21° visoko
ok('sonce opoldne', (() => { const s = P.sonce(725.5, 46.05, 14.51); return Math.abs(s.az - 180) < .6 && s.vid > 20.8 && s.vid < 21.2; })());
// ura kraja = trenutek, ko sonce pogleda čez njegovo obzorje (obzorja.json je zaokroženo in redkejše, zato toleranca)
const vr = (k, min) => { const s = P.sonce(min, k.lat, k.lon), L = O.kraji[k.ime], u = s.az - O.az0, i = Math.max(0, Math.min(L[0].length - 2, Math.floor(u))), f = u - i, h = Math.max(...L.map(l => (l[i] * (1 - f) + l[i + 1] * f) / 10)); return s.vid + .267 - h; };
const naHrib = K.filter(k => k.med < 9000).map(k => Math.abs(vr(k, k.med))).sort((a, b) => a - b);
ok('ob uri kraja je sonce na grebenu (mediana ' + naHrib[naHrib.length >> 1].toFixed(2) + '°, največ ' + naHrib.at(-1).toFixed(2) + '°)', naHrib[naHrib.length >> 1] < .15 && naHrib[Math.floor(naHrib.length * .95)] < .7);
ok('obzorje za vsak kraj, tri plasti', O.az0 === 112 && K.every(k => O.kraji[k.ime]?.length === 3 && O.kraji[k.ime].every(l => l.length === O.kraji.Ljubljana[0].length)));
// namerne podvojitve: okvir, HMAX, T0 in koda časa
ok('okvir, HMAX in T0 enaki v podlagi in prizoru', py.match(/^OKVIR = \(([^)]+)\)/m)[1].split(',').map(Number).join() === [...P.OKVIR].join() && +py.match(/^T0 = (\d+)/m)[1] === P.T0 && new RegExp('HMAX = ' + P.HMAX).test(py));
ok('koda časa: naraščajoča, 180 → +90 min', [...Array(253).keys()].every(v => P.koda2min(v + 1) > P.koda2min(v)) && P.koda2min(180) === P.T0 + 90);
ok('zapis ur in trajanja', S.ura(498.6) === '8.19' && S.trajanje(1) === '1 minuto' && S.trajanje(2) === '2 minuti' && S.trajanje(63) === '1 uro in 3 minute' && S.trajanje(120) === '2 uri' && S.trajanje(300) === '5 ur');
ok('mesto pri enaki uri je isto', S.mesto(K, K[0]) === 1 && S.mesto([{ med: 1 }, { med: 2 }, { med: 2 }], { med: 2 }) === 2);
const w = [[0, 100, 50, 50, 50, 50, 50], [0, 0, 0, 0, 0, 0, 0], [0, 45, 3, 3, 3, 3, 3], [0, 0, 0, 0, 0, 0, 0], [-4, 0, 0, 0, 0, 0, 0]];
ok('napoved po uri', S.vreme(w, 450).o === 50 && S.vreme(w, 450).t === -2 && S.vreme(w, 480).koda === 45 && S.vreme(w, 9999).t === 0);
const q = o => S.vrsta({ o: 0, n: 0, koda: 0, mm: 0, t: 0, ...o });
ok('vrsta vremena ima ime in misel', q({}) === 'jasno' && q({ o: 25 }) === 'delno' && q({ o: 60 }) === 'pretezno' && q({ o: 88 }) === 'oblacno' && q({ koda: 45 }) === 'megla' && q({ mm: .1 }) === 'dez' && q({ koda: 73 }) === 'sneg' && Object.keys(S.IME).every(k => S.MISEL[k]));
ok('film traja 40–70 s', (() => { let a = S.START, t = 0; while (a < S.KONEC && t < 200) { a += S.hitrost(a) / 30; t += 1 / 30; } return t > 40 && t < 70; })());
const rows = [...page.matchAll(/<tr><th><a href="\/prvo-sonce\/\?kraj=[^"]+">([^<]+)<\/a><\/th><td>([^<]+)<\/td>/g)];
ok('tabele na strani = kraji.json', rows.length > 300 && rows.every(r => N(r[1]).med < 9000 ? T(r[1]) === r[2] : /ne doseže/.test(r[2])));
const csv = read('prvo-sonce/ure-po-krajih.csv').trim().split('\n').slice(1).map(l => l.split(';'));
ok('CSV = kraji.json', csv.length === K.length && csv.every(c => N(c[0]).med < 9000 ? T(c[0]) === c[1] : c[1] === 'do 14. ure ne'));
ok('stran pove, kaj je risba, in navede vire', /Megla v kotlinah je ponazorjena in ni napoved/.test(page) && /ni napoved vremena/.test(page) && ['Open-Meteo', 'Copernicus DEM', 'WorldCover', 'GeoNames', 'Vir: ARSO'].every(v => page.includes(v)));
if (existsSync(new URL('prvo-sonce/vreme.json', R))) { const V = JSON.parse(read('prvo-sonce/vreme.json')); ok('napoved: vsak kraj, 5 polj, 7 ur', K.every(k => V.kraji[k.ime]?.length === 5 && V.kraji[k.ime].every(a => a.length === 7 && a.every(v => typeof v === 'number')))); }
console.log(bad ? `\n${bad} napak` : '\nvse v redu'); process.exit(bad ? 1 : 0);
