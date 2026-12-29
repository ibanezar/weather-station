// Test za hod sonca v glavi naslovnice (hod-sonca.js): sonce in pravilo »je vidno« morata biti ista kot v tools/sonce_horizont.py
// in v poskusu lab/dolina/model.js, besedilo berljivo na vsakem nebu, vpisana koda in podatki pa sveži.
import { readFileSync } from 'fs';
import { createRequire } from 'module';
import { execFileSync } from 'child_process';
import { createHash } from 'crypto';
const R = new URL('..', import.meta.url).pathname, req = createRequire(import.meta.url), read = f => readFileSync(R + f, 'utf8');
req(R + 'hod-sonca.js'); req(R + 'lab/dolina/model.js');
const S = globalThis.HodSonca, L = globalThis.Dolina; let bad = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { bad++; console.error('✗ ' + m); } };
const place = JSON.parse(read('data/horizons.json')).places.find(p => p.id === 'recica'), D = JSON.parse(read('hod-sonca/greben.json')), HZ = D.h.map(v => v / 10);

ok(HZ.length === 360 && HZ.every((v, i) => Math.abs(v - place.horizon[i]) < 1e-9), 'obzorje v greben.json ni isto kot data/horizons.json');
ok(read('hod-sonca.js').includes(`LAT = ${place.lat}, LON = ${place.lon}`), 'koordinati postaje se razlikujeta od data/horizons.json');
// prvo in zadnje sonce: proti Pythonu in proti labu, čez vse leto
const dates = ['2026-12-28', '2027-01-20', '2027-03-21', '2027-06-21', '2027-09-05', '2027-10-31', '2027-12-21'];
const py = JSON.parse(execFileSync('python3', ['-c', `
import sys, json, datetime as dt
sys.path.insert(0, 'tools')
import sonce_horizont as s
o = []
for d in ${JSON.stringify(dates)}:
    t = dt.datetime.fromisoformat(d + 'T11:00:00+00:00')
    o.append([float(x) for x in s.sun_position(${place.lat}, ${place.lon}, t.timestamp())])
print(json.dumps(o))`], { cwd: R, encoding: 'utf8' }));
dates.forEach((d, i) => {
  const q = S.sun(Date.parse(d + 'T11:00:00Z')), p = py[i], alt = Math.min(Math.abs(p[0] - q.alt), Math.abs(p[1] - q.alt)), az = Math.min(Math.abs(p[0] - q.az), Math.abs(p[1] - q.az));
  ok(alt < 0.1 && az < 0.15, `${d}: lega sonca se razlikuje od sonce_horizont.py (${p} / ${q.alt.toFixed(2)}, ${q.az.toFixed(2)})`);
  const a = S.sunDay(d, HZ), b = L.sunDay(d, place); ok(a && b && a.from === b.from && a.to === b.to, `${d}: prvo ali zadnje sonce ni isto kot v labu`);
});
ok(S.sunDay('2026-12-28', Array(360).fill(80)) === null, 'dan brez sonca mora vrniti null');
// luna: polna 24. 12. 2026 ob 01.28 UTC, mlaj 9. 12. 2026 ob 00.52 UTC (efemeride)
ok(Math.abs(S.moon(Date.parse('2026-12-24T01:28Z')).faza - 0.5) < 0.01, 'polna luna 24. 12. 2026');
{ const f = S.moon(Date.parse('2026-12-09T00:52Z')).faza; ok(Math.min(f, 1 - f) < 0.01, 'mlaj 9. 12. 2026'); }
// berljivost besedila na vsakem nebu
const icons = ['clear-day', 'clear-night', 'partly-cloudy-day', 'overcast-day', 'overcast-night', 'fog-day', 'fog-night', 'rain', 'snow', 'thunderstorms-day-rain', 'sleet', ''];
for (const ic of icons) for (let alt = -30; alt <= 67; alt++) { const q = S.skyColors(alt, S.weather(ic)), w = Math.min(S.contrast(q.ink, q.c[0]), S.contrast(q.ink, q.c[1])); ok(w >= 4.5, `kontrast ${w.toFixed(2)} pri ${ic || 'brez ikone'}, sonce ${alt}°`); }
// prehojena pot in rob sonca (Filip, 28. 12. 2026: »sonce je slabo kontrastno«): črta sama izbere barvo po višini, zato mora biti vidna povsod od vrha do grebena
for (const ic of icons.filter(q => !/night/.test(q))) for (let alt = 1; alt <= 67; alt++) { const q = S.skyColors(alt, S.weather(ic)); let w = 99, v = 99; for (let f = 0; f <= 1.001; f += 0.05) { const c = S.skyAt(q, f); w = Math.min(w, S.contrast(S.sunEdge(c), c)); v = Math.min(v, S.contrast(S.inkOn(c), c)); } ok(w >= 3, `pot ${w.toFixed(2)} : 1 pri ${ic || 'brez ikone'}, višina ${alt}°`); ok(v >= 4.2, `ure in vrhovi ${v.toFixed(2)} : 1 pri ${ic || 'brez ikone'}, višina ${alt}°`); }
{ const q = S.skyColors(18, S.weather('clear-day')); ok(!q.dark && S.sunEdge(S.skyAt(q, 0.5))[0] > 240 && S.sunEdge(S.skyAt(q, 1))[0] < 200, 'naravna svetloba: na jasnem nebu je besedilo belo, pot zgoraj bela, ob svetlem grebenu temnejša'); }
ok(S.skyAt(S.skyColors(18, S.weather('clear-day')), 0).join() === S.skyColors(18, S.weather('clear-day')).c[0].join() && /addColorStop\(SREDA/.test(read('hod-sonca.js')), 'skyAt() mora biti isti preliv, kot ga riše sky()');
ok(S.weather('rain').rain && !S.weather('snow').rain && S.weather('overcast-snow').snow && S.weather('fog-day').fog && S.weather('clear-night').cover === 0, 'vreme iz imena ikone');
for (let e = -1; e < 70; e += 0.7) ok(S.lift(e + 0.1) > S.lift(e) && Math.abs(S.unlift(S.lift(e)) - e) < 1e-6, 'stisnjena višina mora biti naraščajoča in obrnljiva');
// vrhovi: samo preverjeni na DEM (build_razgled.py), na grebenu ali tik pod njim
ok(D.g.length === 1440 && D.v.length === 3 && D.v.every(v => v[1] > 1000 && v[2] > 90 && v[2] < 270), 'seznam vrhov ali greben');
// vpis v index.html je svež
const html = read('index.html'), m = /<!-- HOD-SONCA:START[^>]*-->([\s\S]*?)<!-- HOD-SONCA:END -->/.exec(html), h8 = createHash('sha256').update(readFileSync(R + 'hod-sonca/razgled.webp')).digest('hex').slice(0, 8);
ok(m && m[1].includes('razgled.webp?v=' + h8), 'slika razgleda v index.html ima staro različico (npm run minify)');
ok(m && m[1].includes(JSON.stringify(D).slice(0, -1)), 'podatki v index.html niso isti kot greben.json (npm run minify)');
ok(html.indexOf('HodSonca.zacni()') > html.indexOf('id="nb-say"'), 'klic zacni() mora stati za glavno ploščico');
// pasica ARSO spusti stran z odmikom .wrap (velikosti elementov ostanejo iste): prizor se mora takrat narisati znova; vrstici nad vsebino sta neprosojni
const css = read('style.css'), rule = q => (css.split('\n' + q + '{')[1] || '').split('}')[0];
ok(/observe\(wr, \{ box: 'border-box' \}\)/.test(read('hod-sonca.js')) && /querySelector\('\.wrap'\)/.test(read('hod-sonca.js')), 'hod-sonca.js mora spremljati odmik .wrap (box: border-box)');
ok(rule('.theme-btn').startsWith('position:absolute') && rule('.theme-btn').includes('color:var(--text)'), 'gumb za temo ne sme biti fiksen in mora imeti barvo besedila');
ok(rule('.alert-ticker').includes('),var(--bg)') && rule('  .app-bottomnav').includes('),var(--bg)'), 'pasica opozoril in spodnja vrstica morata biti neprosojni');
ok(html.indexOf('id="alerts-wrap"') > 0 && html.indexOf('id="alerts-wrap"') < html.indexOf('<div class="wrap'), 'pasica opozoril mora stati pred .wrap, sicer jo gumb za temo prekrije');
// odzivnost zavihkov: barve samo ob spremembi, risanje šele po izrisu, slika ostane ob menjavi zavihka
const src = read('hod-sonca.js');
ok(/if \(st\.getPropertyValue\('--nb-' \+ k\) !== v\)/.test(src) && /requestAnimationFrame\(\(\) => \{ setTimeout\(/.test(src) && !/last = '';\s*\}/.test(src), 'hod-sonca.js spet zadržuje klik na zavihek (barve na korenu, risanje pred izrisom)');
// dan se da premikati in obiskovalec to vidi: gumb, puščici, napis, ura pod številko
const htm = read('index.html');
ok(/id="nb-dan" hidden/.test(htm) && /id="nb-ura" hidden/.test(htm) && /class="hb-namig"/.test(htm), 'index.html: manjka gumb, ura ali napis za premikanje dneva');
ok(/' · napoved'/.test(src) && /' · izmerjeno'/.test(src), 'ura v prizoru mora povedati, ali je napoved ali meritev');
for (const i of ['play', 'pause', 'rotate-cw']) ok(htm.includes('id="i-' + i + '"'), 'v skladu manjka ikona ' + i);
ok(/html \.hero\.hero-b\.card:hover\{background:(none|0 0)/.test(read('style.min.css')), 'pod miško ovoj hero kartice spet prekrije prizor (.card:hover)');
ok(/dataset\.t0=_forecastHours\[0\]\.t\.getTime\(\)/.test(read('app.js')) && /dataset\.t0 \+ \(v - 1\) \* H/.test(src), 'sonce in oznaka ure ne bereta iste ure (fc-slider dataset.t0)');
// premik strani med nalaganjem: noč kamere in prostor za pasico sta znana pred prvim izrisom
const cam = read('cam/cam.js'), meja = i => +(cam.match(new RegExp(i + ' = (-?\\d+)')) || [])[1];
ok(src.includes('> a ? ' + meja('DAWN_ALT_DEG') + ' : ' + meja('DUSK_ALT_DEG') + ')'), 'HodSonca.kamera() in cam/cam.js imata različni meji noči');
ok(/data-wxcam-frame><\/div>\s*<\/div>\s*<script>window\.HodSonca&&HodSonca\.kamera/.test(htm), 'noč kamere ni določena takoj za kartico kamere');
ok(htm.indexOf("classList.add('pasica')") > 0 && htm.indexOf("classList.add('pasica')") < htm.indexOf('<body') && /html\.pasica \.wrap\{padding-top:40px\}/.test(htm) && /\.alert-ticker\{[^}]*height:40px/.test(read('style.min.css')), 'prostor za pasico ni rezerviran pred prvim izrisom ali ni enako visok kot pasica');
ok(/CRITICAL-CSS:START[\s\S]*\.alert-ticker\{[^}]*height:40px[\s\S]*CRITICAL-CSS:END/.test(htm), 'pasica opozoril nima pravil v kritičnem CSS (pred celotnim CSS bi bila višja od rezerviranega prostora)');
ok(/<footer style="content-visibility:auto/.test(htm), 'noga nima content-visibility: ikoni v njej ob prihodu CSS povečata premik strani');
ok(!/\.app-bottomnav\{[^}]*mask-image/.test(read('style.css')), 'maska cele spodnje vrstice: skoznjo proseva kartica');
ok(/inkY = \(x, y\) => css\(inkOn\(vz\(x, y\)\)\)/.test(src), 'ure in vrhovi morajo barvo brati iz narisanega neba (oblaki, sij)');
ok(/hero-station\.is-stale\{[^}]*background:#fdf0d5/.test(read('style.min.css')), 'zastarela meritev na temnem nebu rabi svojo podlago');
console.log(bad ? `${bad} napak od ${n}` : `Vse v redu (${n} preverjanj).`); process.exit(bad ? 1 : 0);
