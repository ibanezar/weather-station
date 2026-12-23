// Test /bozicek/: pot in ure (let.json), napoved (vreme.json), logika let.js (izrezana iz prave datoteke) in usklajenost s stranjo. Brez omrežja.
import { readFileSync, statSync } from 'node:fs';
import vm from 'node:vm';
const R = new URL('../', import.meta.url), read = p => readFileSync(new URL(p, R), 'utf8');
const m = { exports: {} }; vm.runInNewContext(read('bozicek/let.js'), { module: m, Math, Date });
const g = {}; vm.runInNewContext(read('bozicek/prizor.js') + ';this.P = globalThis.BozicekPrizor', g);
const S = m.exports, P = g.P, L = JSON.parse(read('bozicek/let.json')), V = JSON.parse(read('bozicek/vreme.json')), page = read('bozicek/index.html'), K = L.kraji;
let bad = 0; const ok = (n, c) => { console.log((c ? 'ok   ' : 'FAIL ') + n); if (!c) bad++; };

ok('vsi kraji iz data/bozicek-kraji.json, brez dvojnikov', K.length === JSON.parse(read('data/bozicek-kraji.json')).kraji.length && new Set(K.map(k => k[0].toLowerCase())).size === K.length);
ok('ure strogo naraščajo od 18.00 do 24.00', K[0][5] === S.START && K[K.length - 1][5] === S.KONEC && K.every((k, i) => !i || k[5] > K[i - 1][5]));
ok('od Hodoša do Kredarice', K[0][0] === 'Hodoš' && K[K.length - 1][0] === 'Kredarica');
// ure so objavljene in deljene: če se spremeni pot, mora biti to namerno
const T = n => S.ura(K.find(k => k[0] === n)[5]);
ok('objavljene ure so enake', T('Ljubljana') === '23.14' && T('Maribor') === '22.04' && T('Koper') === '20.36' && T('Rečica ob Savinji') === '22.34');
ok('vzlet = 24. 12. 2026 ob 18.00 po našem času', (S.VZLET + S.START) * 6e4 === Date.UTC(2026, 11, 24, 17, 0));
ok('stanje pred/zivo/po', S.stanje(1079.9) === 'pred' && S.stanje(1080) === 'zivo' && S.stanje(1439.9) === 'zivo' && S.stanje(1440) === 'po');
ok('napoved: vsak kraj, 7 polj, 9 ur, brez lukenj', K.every(k => V.kraji[k[0]]?.length === 7 && V.kraji[k[0]].every(a => a.length === 9 && a.every(v => typeof v === 'number'))));
const w = [[0, 10, 0], [0, 1, 0], [0, 0, 0], [0, 100, 0], [0, 61, 0], [10, 20, 30], [350, 10, 20]];
ok('interpolacija po času', S.vreme(w, 17.5 * 60).t === 5 && S.vreme(w, 18 * 60).oblaki === 100 && S.vreme(w, 99 * 60).t === 0);
const q = o => S.vrsta({ t: 1, mm: 0, sneg: 0, oblaki: 0, koda: 0, ...o });
ok('vrsta vremena', q({}) === 'jasno' && q({ oblaki: 25 }) === 'delno' && q({ oblaki: 60 }) === 'pretezno' && q({ oblaki: 88 }) === 'oblacno' && q({ koda: 45 }) === 'megla' && q({ mm: .1, koda: 61 }) === 'dez' && q({ sneg: .1, mm: .2 }) === 'sneg' && q({ koda: 73 }) === 'sneg');
ok('vsaka vrsta ima ime in misel', Object.keys(S.IME).every(k => S.MISEL[k]) && Object.keys(S.MISEL).length === 7);
ok('zapis števil in vetra', S.st(-2.6) === '–3' && S.st(-.3) === '0' && S.ura(1330) === '22.10' && S.veter(350) === 'severni' && S.veter(315) === 'severozahodni' && S.doVzleta(1500) === '1 dan 1 h' && S.doVzleta(61) === '1 h 1 min');
const st = S.steza(K, P.wx, P.wy), far = K.map(k => { const p = st.pot(k[5]); return Math.hypot(p[0] - P.wx(k[2]), p[1] - P.wy(k[1])); });
ok('sani so ob uri kraja blizu kraja (največ ' + Math.max(...far).toFixed(1) + ' km)', Math.max(...far) < 14 && far.reduce((a, b) => a + b) / far.length < 5);
// kamera: sani ostanejo v kadru od blizu, na pogledu vse Slovenije in ves čas prehoda (23. 12. 2026 so med prehodom ušle čez spodnji rob)
const D = S.podatki(L, V, P.wx, P.wy), pr = P.Prizor.prototype; let out = 0;
for (const [w, h] of [[1200, 750], [360, 450], [1080, 1920]]) for (let min = 1080; min <= 1440; min += 6) for (let ov = 0; ov <= 1.001; ov += .1) {
  const c = pr.camera.call({ D }, { min, t: 1, ov, w, h }), q = D.kam(min), z = pr.proj(c, q[0], q[1], 9, w, h); if (!(z[2] > 0 && z[0] > 0 && z[0] < w && z[1] > .15 * h && z[1] < .85 * h)) out++; }
ok('sani so ves čas v kadru', out === 0);
// namerni podvojitvi: okvir podlage in največja višina
const py = read('tools/build_bozicek_relief.py');
ok('okvir in HMAX enaka v podlagi in prizoru', py.match(/^OKVIR = \(([^)]+)\)/m)[1].split(',').map(Number).join() === P.OKVIR.join() && +py.match(/^HMAX = ([\d.]+)/m)[1] === P.HMAX);
ok('vsi kraji so v okvirju', K.every(k => k[2] > P.OKVIR[0] && k[2] < P.OKVIR[2] && k[1] > P.OKVIR[1] && k[1] < P.OKVIR[3]));
const rows = [...page.matchAll(/<tr><th><a href="\/bozicek\/\?kraj=[^"]+">([^<]+)<\/a><\/th><td>([\d.]+)<\/td>/g)];
ok('tabela na strani = let.json', rows.length > 15 && rows.every(r => T(r[1]) === r[2]));
ok('stran loči igro od napovedi in navede vire', /Pot in ure so igra, vreme pa prava napoved/.test(page) && ['Open-Meteo', 'Copernicus DEM', 'GeoNames', 'Vir: ARSO'].every(v => page.includes(v)));
// vprega: sličice iz bozicek_vprega.py morajo ustrezati konstantam v prizoru, sicer jeleni »skačejo« po listu
const webp = f => { const b = readFileSync(new URL('bozicek/' + f, R)), i = b.indexOf('VP8X'); return [b.readUIntLE(i + 12, 3) + 1, b.readUIntLE(i + 15, 3) + 1]; };
for (const [f, O] of [['jeleni.webp', P.JEL], ['sani.webp', P.SANI]]) ok(f + ' ustreza konstantam', webp(f).join() === [O.w * O.st, O.h * Math.ceil(O.n / O.st)].join() && statSync(new URL('bozicek/' + f, R)).size < 2e5);
ok('Rudolfov nos za vsako sličico', P.JEL.nos.length === P.JEL.n && P.JEL.nos.every(n => n[0] > P.JEL.w / 2 && n[0] < P.JEL.w));
ok('obe sliki vprege in slika za deljenje na strani', /data-jeleni="[^"]+jeleni\.webp\?v=\w+"/.test(page) && /data-sani="[^"]+sani\.webp\?v=\w+"/.test(page) && statSync(new URL('og/bozicek-sani.jpg', R)).size > 5e4 && page.includes('Grab3D'));
ok('podlaga pod 1 MB', statSync(new URL('bozicek/teren.webp', R)).size < 1e6);
// glasba: posnetek z navedbo vira, naloži se šele ob kliku (ne ob odprtju strani)
const ljs = read('bozicek/let.js');
ok('glasba je posnetek pod 1,5 MB, z navedbo avtorja in licence', /data-glasba="[^"]+glasba\.mp3\?v=\w+"/.test(page) && statSync(new URL('bozicek/glasba.mp3', R)).size < 1.5e6 && page.includes('Kevin MacLeod') && page.includes('creativecommons.org/licenses/by/3.0'));
ok('glasba se ne naloži sama in ne igra v ozadju', !/<audio|autoplay/.test(page) && /bz-zvok'\)\.onclick = zvok/.test(ljs) && /document\.hidden\) \{ glasbaPrej/.test(ljs) && !/createOscillator/.test(ljs));
if (bad) { console.error(`✗ ${bad} napak`); process.exit(1); } console.log('✓ vse v redu');
