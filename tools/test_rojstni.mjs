// Test /rojstnodnevno-vreme/: čiste funkcije strani, zapisi vremena in meritve postaje proti history.json.
import { createRequire } from 'module'; import fs from 'fs'; import zlib from 'zlib';
const R = createRequire(import.meta.url)('../rojstnodnevno-vreme/rojstni.js'), M = new URL('../rojstnodnevno-vreme/', import.meta.url);
let bad = 0; const ok = (b, m) => { if (!b) { bad++; console.log('NAPAKA', m); } }, eq = (a, b, m) => ok(JSON.stringify(a) === JSON.stringify(b), `${m}: ${JSON.stringify(a)} != ${JSON.stringify(b)}`), blizu = (a, b, t, m) => ok(Math.abs(a - b) <= t, `${m}: ${a} != ${b}`);
/* datumi in sklanjatev */
eq([R.obstaja(2000, 2, 29), R.obstaja(1999, 2, 29), R.obstaja(2020, 4, 31), R.validDate(2, 29), R.validDate(13, 1)], [true, false, false, true, false], 'datumi');
eq(R.dvt(1991, 6, 25), 'torek', 'dan v tednu'); eq([1, 2, 3, 5, 101, 11].map(n => R.sklon(n, ['ura', 'uri', 'ure', 'ur'])), ['1 ura', '2 uri', '3 ure', '5 ur', '101 ura', '11 ur'], 'sklanjatev');
/* sonce in luna: Ljubljana; polna luna 21. 1. 2000, mlaj in mrk 11. 8. 1999 */
blizu(R.vzhodi(2027, 6, 21, 46.05, 14.51)[0], 5.18, .03, 'vzhod ob kresu'); blizu(R.vzhodi(1965, 7, 3, 46.05, 14.51)[0], 4.26, .03, 'vzhod brez poletnega časa'); blizu(R.vzhodi(2026, 12, 21, 46.05, 14.51)[1], 16.31, .04, 'zahod decembra');
eq([R.mena(2000, 1, 21).ime, R.mena(1999, 8, 11).ime, R.mena(2000, 1, 14).ime, R.mena(2000, 1, 10).ime, R.mena(2000, 1, 24).ime], ['polna luna', 'mlaj', 'prvi krajec', 'rastoča luna', 'pojemajoča luna'], 'mene');
ok(R.luna(R.cas(2000, 1, 21, 0), 46.05, 14.51).v > 55, 'zimska polna luna je opolnoči visoko');
/* umeten zapis: 800 dni; vsak deseti dan dež 4 mm, vsak dvajseti od teh 5 cm snega */
const n = 800, v = new Uint8Array(n * 9), t = new Uint8Array(n * 5);
for (let i = 0; i < n; i++) { v[7 * n + i] = 90; v[8 * n + i] = 110; t[i] = 127 + (i % 9); t[n + i] = 131; v[n + i] = i % 10 ? 40 : 0; v[2 * n + i] = 10; if (i % 10 === 0) { v[i] = 32; for (let q = 0; q < 4; q++) v[(3 + q) * n + i] = 7 + 8 * (q === 1 ? 2 : 0); } if (i % 20 === 0) { t[2 * n + i] = 54; t[3 * n + i] = 3; t[4 * n + i] = 2; } }
t[5] = 255; const D = R.odpri(v, t), a = R.dan(D, 1950, 1, 21), b = R.dan(D, 1950, 1, 11), c = R.dan(D, 1950, 1, 12);
eq([a.tn, a.tx, +a.rr.toFixed(1), +a.sn.toFixed(1), a.odeja, a.wg, a.deli[1].sneg, a.deli[0].sneg, a.deli[1].pad], [1, 12, 4, 5.1, 7, 30, true, false, 2], 'odpiranje zapisa');
eq(R.dan(D, 1950, 1, 6), null, 'manjkajoča najnižja: ni dneva'); eq(R.dan(D, 1949, 12, 31), null, 'pred letom 1950'); eq(R.dan(D, 1952, 6, 1), null, 'po koncu zapisa'); eq(R.dan(D, 1951, 2, 29), null, '29. 2. v navadnem letu');
eq([a, b, c].map(z => R.vrsta(z, 46)), ['sneg', 'dez', 'sonce'], 'vrsta dneva'); eq(R.naslov(b, 46), 'Ko ste se rodili, je deževalo', 'naslov'); eq(R.brezVas(R.naslov(a, 46)), 'Na dan rojstva je snežilo', 'nevtralen naslov');
eq(R.rojstni(D, 1950, 3, 1).map(z => z.y), [1950, 1951, 1952], 'rojstni dnevi do konca zapisa'); eq(R.rojstni(D, 1952, 2, 29).map(z => z.y), [1952], 'prestopni dan');
{ const r = R.rang(D, { ...c, tn: 30, tx: 40 }); eq(r.delez, 1, 'najtoplejši dan'); ok(r.vsi.length > 25 && r.vsi.length <= 45, 'okno ±7 dni v vseh letih ' + r.vsi.length); }
{ const k = R.koledar(D, 46, 'dez'), s = R.koledar(D, 46, 'sneg'); eq(k.length, 366, 'koledar'); blizu(k.reduce((x, y) => x + y) / 366, .1, .02, 'delež mokrih'); blizu(s.reduce((x, y) => x + y) / 366, .05, .02, 'delež sneženja'); }
{ const p = R.prizor(a, 9, { lat: 46, lon: 14.5, m: 300 }); ok(p.snezi > .4 && p.dez === 0 && p.sneg > .5, 'prizor: sneženje'); const d = R.prizor(b, 9, { lat: 46, lon: 14.5, m: 300 }); ok(d.dez > .4 && d.snezi === 0, 'prizor: dež'); const s = R.prizor(c, 12, { lat: 46, lon: 14.5, m: 300 }); ok(s.dni > .8 && s.sonce.v > 15, 'prizor: sonce'); }
{ const z = { tn: 0, tx: 20 }; blizu(R.temp(z, 6), 0, 1e-6, 'najhladneje ob 6'); blizu(R.temp(z, 15), 20, 1e-6, 'najtopleje ob 15'); blizu(R.temp(z, 0), R.temp(z, 24), 1e-6, 'polnoč se ujema'); }
ok(R.letniCas(7, 1, 300).zel === 1 && R.letniCas(10, 20, 300).jes > .9 && R.letniCas(1, 10, 300).zel === 0, 'letni časi');
/* pravi zapisi */
const K = JSON.parse(fs.readFileSync(new URL('kraji.json', M))), B = p => new Uint8Array(zlib.gunzipSync(fs.readFileSync(new URL(p, M))));
eq(K.kraji.length, 292, 'število krajev'); ok(K.do >= '2026-11-01', 'konec zapisa ' + K.do); ok(K.kraji.every(k => fs.existsSync(new URL(`t/${k[1]}.bin`, M)) && fs.existsSync(new URL(`v/${k[5]}.bin`, M))), 'datoteka za vsak kraj');
eq(fs.readdirSync(new URL('t/', M)).length, 292, 'ni odvečnih datotek');
const od = i => { const k = K.kraji.find(q => q[0] === i); return R.odpri(B(`v/${k[5]}.bin`), B(`t/${k[1]}.bin`)); }, LJ = od('Ljubljana'), MB = od('Maribor');
eq(LJ.n, K.dni, 'dni v zapisu'); { let m = 0; const e = Math.round((Date.parse(K.do) - Date.UTC(1950, 0, 1)) / 864e5) + 1; for (let i = 0; i < e; i++) if (isNaN(LJ.tn[i] + LJ.tx[i]) || LJ.tn[i] > LJ.tx[i] || LJ.v[i] === 255) m++; eq(m, 0, 'luknje ali obrnjene temperature'); }
blizu(R.dan(LJ, 1950, 7, 5).tx, 38.8, 3, 'Ljubljana 5. 7. 1950'); blizu(R.dan(LJ, 2013, 8, 8).tx, 40.2, 3.5, 'Ljubljana 8. 8. 2013'); ok(R.dan(LJ, 1956, 2, 16).tn < -18, 'mraz februarja 1956'); ok(R.dan(MB, 1985, 1, 8).tn < -14, 'mraz januarja 1985');
/* postaja: samo zunanje meritve, enake kot v history.json */
const P = JSON.parse(fs.readFileSync(new URL('postaja.json', M))), hist = JSON.parse(fs.readFileSync(new URL('../history.json', import.meta.url))), H = hist.days || hist; eq(Object.keys(P), ['start', 't', 'n', 'p'], 'polja postaje'); let cnt = 0;
// history.json dobi zaključen dan ponoči, postaja.json šele dopoldne: zadnja dneva smeta manjkati, starejši ne (enako test_prireditev.mjs)
let cakajo = 0;
for (const [k, h] of Object.entries(H)) { const i = Math.round((Date.parse(k) - Date.parse(P.start)) / 864e5); if (i >= P.t.length) { cakajo++; continue; } if (h.src === 'era5') continue; const f = h.tempHigh != null && h.tempLow != null && h.precipTotal != null; ok(i >= 0 && i < P.t.length && (f ? P.t[i] === Math.round(h.tempHigh * 10) / 10 && P.n[i] === Math.round(h.tempLow * 10) / 10 : P.t[i] === null), 'meritev ' + k); cnt++; } ok(cnt > 2000, 'premalo dni postaje');
ok(cakajo <= 2, 'postaja.json zaostaja največ 2 dni (zdaj ' + cakajo + ')');
const html = fs.readFileSync(new URL('index.html', M), 'utf8'), N = JSON.parse(fs.readFileSync(new URL('rojstni_popravek.json', import.meta.url))).napaka; ok(!/indoor|tempinf/i.test(html), 'notranji ključi'); ok(html.includes(String(N.maeMax).replace('.', ',')) && html.includes(String(N.maeMin).replace('.', ',')) && /ne meritev/.test(html), 'stran pove napako'); ok(/Gregor Quendel/.test(html) && /CC BY 4\.0/.test(html), 'navedba glasbe'); ok(!/gtag\([^)]*ro-/.test(html), 'vnos ne gre v analitiko');
console.log(bad ? bad + ' napak' : 'rojstni: OK'); process.exit(bad ? 1 : 0);
