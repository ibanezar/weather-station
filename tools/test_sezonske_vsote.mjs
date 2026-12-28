// Kartici »Tekoča vsota padavin« in »Tekoči seštevek sončnih ur« (app.js): decembra je »Zima« tekoča zima, ne prejšnja;
// v povprečje gredo samo popolna obdobja (postaja meri od 7. 11. 2019, leto 2019 je zniževalo normo).
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const js = readFileSync(join(ROOT, 'app.js'), 'utf8');
const izrez = ime => {
  const i = js.indexOf('function ' + ime + '('), k = js.indexOf('\n}\n', i);
  if (i < 0 || k < 0) throw new Error('ni funkcije ' + ime);
  return js.slice(i, k + 2);
};
const { _seasonNow, _precipPeriods } = new Function(izrez('_seasonNow') + izrez('_precipPeriods') + 'return{_seasonNow,_precipPeriods};')();
let napak = 0;
const enako = (a, b, opis) => { if (JSON.stringify(a) !== JSON.stringify(b)) { napak++; console.error(`NAPAKA: ${opis}: ${JSON.stringify(a)} namesto ${JSON.stringify(b)}`); } };

enako(_seasonNow(2026, 12), { lbl: 'Zima 2026/27', keys: ['2026-12', '2027-01', '2027-02'] }, 'december');
enako(_seasonNow(2027, 1), { lbl: 'Zima 2026/27', keys: ['2026-12', '2027-01', '2027-02'] }, 'januar');
enako(_seasonNow(2027, 2).lbl, 'Zima 2026/27', 'februar');
enako(_seasonNow(2027, 3), { lbl: 'Pomlad', keys: ['2027-03', '2027-04', '2027-05'] }, 'marec');
enako(_seasonNow(2027, 8).lbl, 'Poletje', 'avgust');
enako(_seasonNow(2027, 11).keys, ['2027-09', '2027-10', '2027-11'], 'november');

// 1 mm na dan od 7. 11. 2019, letos (2026) 2 mm na dan: vsako popolno obdobje ima za normo število svojih dni.
const store = {};
for (let t = Date.UTC(2019, 10, 7); t <= Date.UTC(2026, 11, 28); t += 864e5) {
  const d = new Date(t).toISOString().slice(0, 10);
  store[d] = { precipTotal: d >= '2026' ? 2 : 1 };
}
const [mesec, zima, leto] = _precipPeriods(store, new Date(2026, 11, 28, 12));
enako([mesec.val, mesec.norm, mesec.n], [56, 31, 7], 'december: 7 popolnih decembrov');
enako([zima.val, zima.n], [56, 7], 'zima decembra: samo tekoči december, 7 dokončanih zim');
enako(Math.round(zima.norm), Math.round((90 * 6 + 1 * 2 + 31 + 59 * 2) / 7), 'norma zime (zadnja ima jan. in feb. 2026)');
enako([leto.val, leto.n], [724, 6], 'letos: leto 2019 ni popolno in ne sme v normo');
enako(Math.round(leto.norm), 362, 'norma letos do 28. 12.');
const jan = _precipPeriods(store, new Date(2027, 0, 10, 12));
enako(jan[1].val, 56, 'januarja zima vključi december');
enako(jan[0].n, 7, 'januar: 7 popolnih januarjev (2020–2026)');

if (/season==='Zima'/.test(js.slice(js.indexOf('function buildPrecipNormals('), js.indexOf('async function buildSunshineNormals(') + 4500))) { napak++; console.error('NAPAKA: kartici morata uporabiti _seasonNow()'); }
const sonce = js.slice(js.indexOf('async function buildSunshineNormals('), js.indexOf('async function buildSunshineNormals(') + 2500);
if (!sonce.includes('_seasonNow(curYear,curMonth)')) { napak++; console.error('NAPAKA: sončne ure ne uporabljajo _seasonNow()'); }
console.log(napak ? `${napak} napak` : 'Sezonske vsote: vse v redu.');
process.exit(napak ? 1 : 0);
