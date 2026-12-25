/* /kurenti/ — kurenti od pustne sobote do pustnega torka tečejo s Ptuja čez Slovenijo; stanje zime po krajih za vsak pust od 1950, za danes in za letos.
   Čiste funkcije so v window.Kurenti (test: tools/test_kurenti.mjs), prizor je v prizor.js. Zgodovina: leta.json (izračun ERA5), napoved: zima.json (tools/kurenti_zima.py, dnevno). */
(function () {
  'use strict';
  var DAN = 864e5, URA = 36e5, LETOS = 2027, START_H = 8, UR = 10.5, DNI = ['nedelja', 'ponedeljek', 'torek', 'sreda', 'četrtek', 'petek', 'sobota'], DNI4 = ['nedeljo', 'ponedeljek', 'torek', 'sredo', 'četrtek', 'petek', 'soboto'], MES = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function ss(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function mix(a, b, t) { return a + (b - a) * t; }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  /* pustni torek (polnoč UTC): 47 dni pred veliko nočjo (gregorijanski izračun) */
  function pust(y) { var a = y % 19, b = Math.floor(y / 100), c = y % 100, d = b >> 2, e = b % 4, f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = c >> 2, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), n = h + l - 7 * m + 114; return Date.UTC(y, Math.floor(n / 31) - 1, n % 31 + 1) - 47 * DAN; }
  function datum(ms) { var d = new Date(ms); return d.getUTCDate() + '. ' + MES[d.getUTCMonth()]; }
  function iso(ms) { return new Date(ms).toISOString().slice(0, 10); }
  /* merilo: zima je, ko je na tleh vsaj 1 cm snega ali se čez dan ne ogreje do 5 °C */
  function zima(t, sneg) { return t < 5 || sneg; }
  function beriT(s, i) { return (s.charCodeAt(i) - 300) / 2; }
  function leto(D, k, l) { var i = l - D.od, q = D.kraji[k], t = beriT(q[5], i), s = q[6][i] === '1'; return { leto: l, t: t, sneg: s, zima: zima(t, s) }; }
  function polje(D, l) { return D.kraji.map(function (_, k) { return leto(D, k, l).zima ? 1 : 0; }); }
  function stevilo(z) { return z.reduce(function (a, b) { return a + b; }, 0); }
  function delez(z) { return Math.round(100 * stevilo(z) / z.length); }
  function letaZime(D, k) { var r = []; for (var l = D.od; l <= D.do; l++) if (leto(D, k, l).zima) r.push(l); return r; }
  /* zima.json: dan ISO -> [{t, cm, zima}] ali null; pustni torek po prazniku ostane shranjen v N.pust */
  function dan(N, d) { if (!N) return null; var i = N.dnevi.indexOf(d), T = N.t, S = N.s; if (i < 0) { if (!N.pust || N.pust.dan !== d) return null; T = N.pust.t; S = N.pust.s; i = 0; } return T.map(function (t, k) { var v = beriT(t, i), c = S[k].charCodeAt(i) - 48; return { t: v, cm: c, sneg: c >= 1, zima: zima(v, c >= 1) }; }); }
  /* tek: štirje dnevi po 10,5 ure, od pustne sobote ob 8.00 do pustnega torka ob 18.30 (ob pustu velja zimski čas, UTC + 1) */
  function zacetek(l) { return pust(l) - 3 * DAN; }
  function cas(l, f) { var h = cl(f, 0, 1) * 4 * UR, d = Math.min(3, Math.floor(h / UR)); return zacetek(l) + d * DAN + (START_H + h - d * UR) * URA; }          // krajevni čas, zapisan kot UTC
  function lega(l, now) { var t = now + URA - zacetek(l), d = Math.floor(t / DAN); if (d < 0) return 0; if (d > 3) return 1; return cl((d + cl(((t - d * DAN) / URA - START_H) / UR, 0, 1)) / 4, 0, 1); }
  function vZivo(l, now) { var t = now + URA; return t >= zacetek(l) + START_H * URA && t < pust(l) + DAN; }
  function kdaj(l, f) { var c = Math.round(cas(l, f) / 6e4) * 6e4, d = new Date(c); return { ms: c, dan: DNI4[d.getUTCDay()], datum: datum(c), ura: d.getUTCHours() + '.' + ('0' + d.getUTCMinutes()).slice(-2) }; }
  function st(t) { var v = Math.round(t); return (v < 0 ? '−' + -v : v) + ' °C'; }
  function opisZime(q) { return (q.t < 5 ? 'čez dan največ ' + st(q.t) : 'do ' + st(q.t)) + (q.cm ? ', ' + (q.cm >= 60 ? 'več kot 60' : q.cm) + ' cm snega' : q.sneg ? ', na tleh sneg' : ', brez snega'); }
  function najdi(D, s) { s = goli(s || ''); if (!s) return -1; var p = -1; for (var i = 0; i < D.kraji.length; i++) { var g = goli(D.kraji[i][0]); if (g === s) return i; if (p < 0 && g.indexOf(s) === 0) p = i; } return p; }
  function najblizji(D, lat, lon) { var b = -1, m = 1e9; D.kraji.forEach(function (k, i) { var x = (k[2] - lon) * 77.2, y = (k[1] - lat) * 111.3, d = x * x + y * y; if (d < m) { m = d; b = i; } }); return { i: b, km: Math.sqrt(m) }; }
  /* kamera: p = 0 nizko ob vodji, 1 pregled Slovenije; as = širina/višina */
  function pregled(as) { var o = as < 1.15; return { x: o ? -2 : -1, y: o ? -4 : -5, az: 0, p: o ? -58 : -50, d: Math.max(238, 432 / Math.max(.72, as)), fov: 36 }; }
  function kamera(as, p, vodja, ro, rp) { var a = pregled(as), b = { x: vodja[0] - 5, y: vodja[1] - 2, az: 62, p: -11, d: as < 1 ? 56 : 44, fov: as < 1 ? 50 : 42 }, e = ss(0, 1, p), r = {}; ['x', 'y', 'p', 'fov', 'az'].forEach(function (k) { r[k] = mix(b[k], a[k], e); }); r.d = Math.exp(mix(Math.log(b.d), Math.log(a.d), e)); r.az += ro || 0; r.p = cl(r.p + (rp || 0), -80, -8); return r; }
  function vKraj(as, x, y) { return { x: x + 3, y: y + (as < 1 ? 5 : 3), az: 28, p: -17, d: as < 1 ? 50 : 44, fov: as < 1 ? 48 : 42 }; }
  function mesaj(a, b, t) { var r = {}; ['x', 'y', 'az', 'p', 'd', 'fov'].forEach(function (k) { r[k] = k === 'd' ? Math.exp(mix(Math.log(a.d), Math.log(b.d), t)) : mix(a[k], b[k], t); }); return r; }
  function skrci(x, t, font, px, w) { x.font = font.replace('$', px); while (x.measureText(t).width > w && px > 10) { px *= .95; x.font = font.replace('$', px); } return px; }
  function napisSlike(x, W, H, o) {                     // o: {kraj, zg, vel, pod, mera}
    var m = W / 1080, F = '700 $px "Space Grotesk",Inter,system-ui,sans-serif', I = '600 $px Inter,system-ui,sans-serif', g = x.createLinearGradient(0, 0, 0, H * .36), l = 60 * m, w = W - 120 * m; g.addColorStop(0, 'rgba(8,22,50,.82)'); g.addColorStop(1, 'rgba(8,22,50,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .36);
    g = x.createLinearGradient(0, H * .66, 0, H); g.addColorStop(0, 'rgba(8,22,50,0)'); g.addColorStop(.5, 'rgba(8,22,50,.80)'); g.addColorStop(1, 'rgba(8,22,50,.92)'); x.fillStyle = g; x.fillRect(0, H * .66, W, H * .34);
    x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff'; skrci(x, o.kraj, F, 118 * m, w); x.fillText(o.kraj, l - 4 * m, 142 * m); skrci(x, o.zg, I, 42 * m, w); x.fillText(o.zg, l, 206 * m);
    var y = H - 232 * m; skrci(x, o.vel, F, 80 * m, w); x.fillText(o.vel, l - 2 * m, y); skrci(x, o.pod, I, 38 * m, w); x.fillText(o.pod, l, y + 62 * m); x.fillStyle = '#ffd766'; skrci(x, o.klic, I, 38 * m, w); x.fillText(o.klic, l, y + 124 * m); x.fillStyle = 'rgba(255,255,255,.84)'; x.font = '500 ' + 24 * m + 'px Inter,system-ui,sans-serif'; x.fillText(o.vir, l, y + 174 * m);
  }
  var VIR = 'Zima: sneg na tleh ali temperatura čez dan pod 5 °C. Izračun, ne meritev.';
  function napisi(D, k) { var n = letaZime(D, k).length, v = D.do - D.od + 1, q = kdaj(LETOS, D.kraji[k][7]); return { kraj: D.kraji[k][0], zg: 'Kurenti pridejo v ' + q.dan + ' ob ' + q.ura, vel: n + '-krat jih je čakala zima', pod: 'v ' + v + ' pustnih torkih od leta ' + D.od, klic: 'Kaj pa pri vas? meteorec.si/kurenti', vir: VIR }; }
  var api = { pust: pust, zima: zima, leto: leto, polje: polje, delez: delez, stevilo: stevilo, letaZime: letaZime, dan: dan, cas: cas, lega: lega, vZivo: vZivo, kdaj: kdaj, zacetek: zacetek, opisZime: opisZime, najdi: najdi, najblizji: najblizji, kamera: kamera, pregled: pregled, vKraj: vKraj, mesaj: mesaj, datum: datum, iso: iso, ss: ss, goli: goli, napisi: napisi, napisSlike: napisSlike, LETOS: LETOS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Kurenti = api;

  var app = document.getElementById('ku'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches;
  if (par.get('vdelava')) document.documentElement.classList.add('ku-vdelava');
  var D = null, N = null, Z = null, raf = 0, zadnji = 0, vid = true, kak = mob ? .62 : .74, casi = [], ro = 0, rp = 0, vw = 0, vh = 0, t0 = performance.now(), TEK = 13;
  var nacin = null, F = 0, vrni = 0, faza = 'mir', T = 0, cp = 1, moj = -1, kam = null, kamOd = null, kamT = 1, nazadnje = performance.now();     // faza: mir (izid), vraca (zima se vrne), tek, zivo
  var im = function (u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { no(new Error(u)); }; i.src = u; }); };
  var now = function () { var c = par.get('cas'); return c ? Date.parse(c) : Date.now(); };                                   // ?cas= je za preizkus in posnetke
  Promise.all([fetch(ds.leta).then(function (r) { if (!r.ok) throw new Error('leta ' + r.status); return r.json(); }), fetch(ds.zima, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })]).then(function (a) {
    D = a[0]; N = a[1]; if (N && now() - N.osvezeno * 6e4 > 3 * DAN && !N.pust) N = null;
    var pr = dan(N, iso(pust(LETOS))); $('ku-cas').max = pr ? LETOS : D.do; $('ku-letos').hidden = !pr; $('ku-danes').hidden = !danes();
    $('ku-kraji').innerHTML = D.kraji.map(function (k) { return '<option value="' + k[0] + '">'; }).join('');
    var l = +par.get('leto'); if (l >= D.od && l <= +$('ku-cas').max) nastavi({ v: 'leto', l: l }); else if (vZivo(LETOS, now()) && danes()) nastavi({ v: 'zivo' }); else if (pr) nastavi({ v: 'leto', l: LETOS }); else if (danes()) nastavi({ v: 'danes' }); else nastavi({ v: 'leto', l: D.do });
    var k = najdi(D, par.get('kraj')); if (k >= 0) izberi(k, true); else izpis();
    velikost(); new ResizeObserver(velikost).observe($('ku-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('ku-oder'));
    var m = mob ? '-m' : ''; return Promise.all([ds.barva, ds.relief, ds.visine, ds.kurenti].map(function (u, i) { return im(i === 2 ? u : u.replace('$', m)); }));
  }).then(function (i) {
    Z = new window.KurentiPrizor.Prizor($('ku-gl'), $('ku-ov'), D.kraji.map(function (k) { return { ime: k[0], lat: k[1], lon: k[2], m: k[3], preb: k[4] }; }), { barva: i[0], relief: i[1], visine: i[2], kurenti: i[3] }, D.doseg);
    Z.nastavi(nacin.zime); if (faza === 'mir' && !still && moj < 0 && !par.get('leto')) pozeni(true); narisi(); app.classList.add('gotovo'); gumbi(); dejanje();
  }).catch(function (e) { if (window.console) console.warn(e); app.classList.add('brez3d', 'gotovo'); if (!D) $('ku-say').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.'; });

  function danes() { return dan(N, iso(now() + URA)); }
  /* izbere, kaj kaže zemljevid: {v: 'leto', l} | {v: 'danes'} | {v: 'zivo'} */
  function nastavi(n) {
    var q = n.v === 'leto' && n.l <= D.do ? null : dan(N, n.v === 'leto' ? iso(pust(n.l)) : iso(now() + URA)); n.zime = q ? q.map(function (o) { return o.zima ? 1 : 0; }) : polje(D, n.l); n.q = q; nacin = n; if (Z) Z.nastavi(n.zime);
    if (n.v === 'zivo') { faza = 'zivo'; F = lega(LETOS, now()); } else if (faza === 'zivo' || faza === 'mir') { faza = 'mir'; F = 1.12; }
    if (n.v === 'leto') $('ku-cas').value = n.l; ['danes', 'letos', 'zivo'].forEach(function (g) { var e = $('ku-' + g), on = g === 'letos' ? n.v === 'leto' && n.l === LETOS : n.v === g; if (e) e.setAttribute('aria-pressed', on); }); $('ku-zivo').hidden = !vZivo(LETOS, now()) || !danes(); glava(); app.classList.toggle('brez-leta', n.v !== 'leto');
  }
  function glava() {
    var n = nacin, p = delez(n.zime), d = n.v === 'leto' ? pust(n.l) : now() + URA; $('ku-dat').textContent = n.v === 'leto' ? n.l : n.v === 'danes' ? 'Danes' : 'V živo'; $('ku-dan').textContent = n.v === 'leto' ? 'pustni torek, ' + datum(d) + (n.l > D.do && d + DAN > now() ? ', napoved' : '') : datum(d) + (n.v === 'danes' ? ', če bi bil pust' : '');
    $('ku-n').textContent = p + ' %'; $('ku-n-k').textContent = 'krajev z zimo'; var c = $('ku-cas'), a = +c.min, b = +c.max; c.style.setProperty('--p', (c.value - a) / (b - a) * 100 + '%'); c.setAttribute('aria-valuetext', c.value + ', zima v ' + p + ' % krajev');
  }
  function izid() { var n = nacin, z = stevilo(n.zime), v = n.zime.length; return z === 0 ? 'Zime ni bilo nikjer. Kurenti niso imeli kaj preganjati.' : z / v < .1 ? 'Zima se drži samo še v ' + z + ' od ' + v + ' krajev.' : z / v > .9 ? 'Zima vztraja skoraj povsod, v ' + z + ' od ' + v + ' krajev.' : 'Zima vztraja v ' + z + ' od ' + v + ' krajev.'; }
  /* ── tek in izris ── */
  function pozeni(prvi) { if (nacin.v === 'zivo') { nastavi(danes() ? { v: 'danes' } : { v: 'leto', l: D.do }); } moj = prvi ? moj : -1; faza = prvi ? 'tek' : 'vraca'; T = 0; if (prvi) { F = 0; cp = 0; } vrni = 0; kamOd = null; kamT = 1; gumbi(); napoved(); dejanje(); }
  function ustavi() { faza = 'mir'; F = 1.12; vrni = 0; cp = 1; gumbi(); napoved(); dejanje(); }
  function napoved() { var e = $('ku-izid'); e.textContent = faza === 'mir' ? izid() : faza === 'zivo' ? 'Kurenti tečejo do pustnega torka, 9. februarja, zvečer.' : 'Bela pokrajina še čaka kurente.'; }
  function tik(d) {
    if (faza === 'vraca') { T += d; vrni = ss(0, .8, T); cp = 1 - ss(.1, 1.5, T); if (T >= 1.5) { faza = 'tek'; T = 0; F = 0; vrni = 0; } }
    else if (faza === 'tek') { T += d; var u = T / TEK; F = .03 + 1.09 * (u < .25 ? u * .72 : .18 + (u - .25) * 1.0934); cp = ss(.16, .62, u); if (u >= 1) { ustavi(); } }
    else if (faza === 'zivo') F = lega(LETOS, now()); if (kamT < 1) kamT = Math.min(1, kamT + d / 1.6);
  }
  function giblje() { return faza === 'vraca' || faza === 'tek' || kamT < 1 || performance.now() - nazadnje < 6000 || faza === 'zivo'; }
  function vodja() { var a = 196 * Math.PI / 180, R = D.doseg[98], P = window.KurentiPrizor.PTUJ, k = Math.max(.02, F) * R; return [P[0] + Math.cos(a) * k, P[1] + Math.sin(a) * k]; }
  function kamZdaj() { var as = vw / vh, c = moj >= 0 && (faza === 'mir' || faza === 'zivo') ? vKraj(as, Z.K[moj][0], Z.K[moj][1]) : kamera(as, faza === 'zivo' ? 1 : cp, vodja(), 0, 0); if (kamOd && kamT < 1) c = mesaj(kamOd, c, ss(0, 1, kamT)); kam = Object.assign({}, c); c.az += ro; c.p = cl(c.p + rp, -80, -8); return c; }
  function premik() { kamOd = kam; kamT = still ? 1 : 0; ro = rp = 0; }
  function gost() { if (moj < 0 || faza !== 'mir') return null; var X = Z.K[moj][0] + 5.2, Y = Z.K[moj][1] + .6; return { x: X, y: Y, z: Z.hz(X, Y), sx: -.9, sy: -.35, rog: moj % 2, faza: 0, v: 17, spredaj: true }; }
  function stanje() { return { F: F, vrni: vrni, t: (performance.now() - t0) / 1000, tece: still ? 0 : 1, kam: kamZdaj(), moj: moj, gost: gost(), kur: faza === 'mir' ? 0 : faza === 'tek' ? 1 - ss(1.0, 1.10, F) : 1 }; }
  function narisi() { if (!Z || !vw) return; var dp = Math.min(window.devicePixelRatio || 1, 2), f = giblje() && !still ? dp * kak : dp; f = Math.min(f, 1900 / Math.max(vw, vh)); Z.render(Object.assign(stanje(), { w: Math.round(vw * dp), h: Math.round(vh * dp), gs: f / dp, k: dp, vrh: 74, dno: vw < 760 ? 168 : 138 })); }
  function kick() { if (!raf && vid && !document.hidden && Z && !still) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var d = zadnji ? Math.min(.12, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 14) { casi.sort(function (a, b) { return a - b; }); var m = casi[7]; if (m > 46 && kak > .28) kak *= .82; else if (m < 19 && kak < (mob ? .85 : 1)) kak *= 1.08; casi = []; } } zadnji = ts;
    tik(d); narisi(); if (giblje() || moj >= 0) raf = requestAnimationFrame(okvir); else narisi();
  }
  function dejanje() { nazadnje = performance.now(); if (still) narisi(); else kick(); }
  function velikost() { var b = $('ku-oder').getBoundingClientRect(); vw = Math.round(b.width); vh = Math.round(b.height); narisi(); }
  function gumbi() { var t = faza === 'tek' || faza === 'vraca'; $('ku-play').innerHTML = t ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Na izid</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Poženi<span class="d"> kurente</span></span>'; app.classList.toggle('tece', t); }
  $('ku-play').onclick = function () { if (!D) return; if (faza === 'tek' || faza === 'vraca') ustavi(); else if (still || !Z) ustavi(); else pozeni(false); };
  $('ku-cas').oninput = function () { if (!D) return; if (faza !== 'mir') { faza = 'mir'; cp = 1; vrni = 0; gumbi(); } nastavi({ v: 'leto', l: +this.value }); napoved(); izpis(); dejanje(); };
  [['danes', { v: 'danes' }], ['letos', { v: 'leto', l: LETOS }], ['zivo', { v: 'zivo' }]].forEach(function (q) { $('ku-' + q[0]).onclick = function () { if (!D) return; faza = 'mir'; cp = 1; vrni = 0; nastavi(Object.assign({}, q[1])); gumbi(); napoved(); izpis(); dejanje(); }; });
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-leto]'); if (!a || !D) return; e.preventDefault(); faza = 'mir'; cp = 1; vrni = 0; nastavi({ v: 'leto', l: +a.dataset.leto }); gumbi(); napoved(); izpis(); dejanje(); $('ku-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  if (!$('ku-oder').requestFullscreen) $('ku-cel').hidden = true; $('ku-cel').onclick = function () { if (document.fullscreenElement) document.exitFullscreen(); else $('ku-oder').requestFullscreen(); }; document.addEventListener('visibilitychange', kick);
  (function () {
    var c = $('ku-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp, 0]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; var dx = e.clientX - p[0], dy = e.clientY - p[1]; p[4] = Math.max(p[4], Math.hypot(dx, dy)); if (p[4] < 6) return; ro = cl(p[2] - dx * .12, -70, 70); if (e.pointerType === 'mouse') rp = cl(p[3] - dy * .08, -24, 34); dejanje(); });
    c.addEventListener('pointerup', function (e) { var q = p; p = null; if (!q || q[4] >= 6 || !Z || !Z.c) return; var b = c.getBoundingClientRect(), k = Z.ovc.width / b.width, X = (e.clientX - b.left) * k, Y = (e.clientY - b.top) * k, m = 60 * 60 * k, i = -1; D.kraji.forEach(function (o, j) { var x = Z.K[j][0], y = Z.K[j][1], r = Z.proj(Z.c, x, y, Z.hz(x, y), Z.ovc.width, Z.ovc.height), d = Math.pow(r[0] - X, 2) + Math.pow(r[1] - Y, 2); if (r[2] > 0 && d < m) { m = d; i = j; } }); if (i >= 0) izberi(i); }); c.addEventListener('pointercancel', function () { p = null; });
  })();
  /* glasba: naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('ku-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('ku-zvok').onclick = zvok; else $('ku-zvok').hidden = true; document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  /* ── vaš kraj ── */
  function izberi(k, tiho) { moj = k; $('ku-kraj').value = D.kraji[k][0]; $('ku-say').textContent = ''; if (faza === 'tek' || faza === 'vraca') { faza = 'mir'; F = 1.12; cp = 1; vrni = 0; gumbi(); napoved(); } if (!tiho) premik(); $('ku-slo').hidden = false; izpis(); dejanje(); }
  $('ku-slo').onclick = function () { premik(); moj = -1; this.hidden = true; $('ku-kraj').value = ''; izpis(); dejanje(); };
  $('ku-form').onsubmit = function (e) { e.preventDefault(); if (!D) return; var k = najdi(D, $('ku-kraj').value); if (k < 0) { $('ku-say').textContent = 'Tega kraja ni med ' + D.kraji.length + ' kraji. Izberite najbližji večji kraj.'; return; } $('ku-kraj').blur(); izberi(k); };
  if (!navigator.geolocation) $('ku-moja').hidden = true; $('ku-moja').onclick = function () { $('ku-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { var n = najblizji(D, p.coords.latitude, p.coords.longitude); if (n.km > 25) { $('ku-say').textContent = 'Videti je, da ste zunaj Slovenije. Kraj vpišite.'; return; } izberi(n.i); }, function () { $('ku-say').textContent = 'Lokacije ni mogoče dobiti. Kraj vpišite.'; }, { timeout: 9000 }); };
  function izpis() {
    var r = $('ku-res'); if (moj < 0) { r.hidden = true; return; } r.hidden = false; var k = D.kraji[moj], q = kdaj(LETOS, k[7]), L = letaZime(D, moj), v = D.do - D.od + 1, bilo = q.ms - URA < now(), h = [];
    $('ku-r-kraj').textContent = k[0]; $('ku-r-vel').textContent = (bilo ? 'Kurenti so prišli v ' : 'Kurenti pridejo v ') + q.dan + ' ob ' + q.ura; $('ku-r-pod').textContent = q.datum + ' ' + LETOS; var p = dan(N, iso(q.ms)), d = danes();
    if (p && !bilo) h.push('<b>' + (p[moj].zima ? 'Zima jih bo pričakala.' : 'Zime najbrž ne bo več.') + '</b> Napoved za ta dan: ' + opisZime(p[moj]) + '.'); else if (d) h.push('<b>' + (d[moj].zima ? 'Danes je zima še tu:' : 'Danes zime ni:') + '</b> ' + opisZime(d[moj]) + '.');
    if (nacin.v === 'leto' && nacin.l <= D.do) { var o = leto(D, moj, nacin.l); h.push('Pustni torek ' + nacin.l + ': ' + opisZime(o) + (o.zima ? '. Zima je bila tu.' : '. Zime ni bilo.')); }
    h.push('Od leta ' + D.od + ' jih je zima tu čakala <b>' + L.length + '-krat</b> v ' + v + ' pustnih torkih' + (L.length ? ', nazadnje leta ' + L[L.length - 1] : '') + '.'); $('ku-r-opis').innerHTML = h.map(function (s) { return '<p>' + s + '</p>'; }).join('');
    var tr = ''; for (var l = D.od; l <= D.do; l++) { var z = leto(D, moj, l); tr += '<button type="button" tabindex="-1" data-leto="' + l + '" class="' + (z.zima ? 'z' : '') + (nacin.v === 'leto' && nacin.l === l ? ' on' : '') + '" title="' + l + ': ' + opisZime(z) + '"></button>'; } $('ku-trak').innerHTML = tr;
  }
  $('ku-deli').onclick = function () { var n = napisi(D, moj), u = location.origin + location.pathname + '?kraj=' + goli(D.kraji[moj][0]), b = n.kraj + ': kurenti pridejo v ' + kdaj(LETOS, D.kraji[moj][7]).dan + ' ob ' + kdaj(LETOS, D.kraji[moj][7]).ura + '. Od leta ' + D.od + ' jih je na pustni torek zima čakala ' + letaZime(D, moj).length + '-krat. Kaj pa pri vas?'; if (navigator.share) navigator.share({ title: 'Kurenti preganjajo zimo', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('ku-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('ku-say').textContent = u; }); };
  function slika(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'), f = faza; c.width = w; c.height = h; if (Z) { faza = 'mir'; var s = { F: 1.12, t: 1.32, tece: 1, kam: vKraj(w / h, Z.K[moj][0], Z.K[moj][1]), moj: moj, gost: gost(), w: w, h: h, k: 2, gs: 1.4 }; s.kam.p = -14; s.kam.d = 44; s.kam.y += 3; s.vrh = 330; s.dno = 210; Z.render(s); x.imageSmoothingQuality = 'high'; x.drawImage(Z.glc, 0, 0, w, h); x.drawImage(Z.ovc, 0, 0); faza = f; narisi(); } else { x.fillStyle = '#17335f'; x.fillRect(0, 0, w, h); } napisSlike(x, w, h, napisi(D, moj)); return c; }
  $('ku-shrani').onclick = function () { slika(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'kurenti-' + goli(D.kraji[moj][0]) + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  api.slika = slika;
})();
