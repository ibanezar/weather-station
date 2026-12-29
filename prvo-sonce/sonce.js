/* /prvo-sonce/ — potek jutra, kamera, iskalnik kraja in slika za deljenje. Izris pokrajine je v prizor.js.
   Ure (kraji.json, tools/build_prvo_sonce.py) so izračun iz reliefa ob jasnem nebu, vreme (vreme.json) je napoved modela. */
(function () {
  'use strict';
  var POLNOC = Date.UTC(2026, 11, 31, 23, 0) / 6e4;         // minuta 0 = 1. 1. 2027 ob 0.00 po našem času
  var START = 442, KONEC = 780;                             // 7.22–13.00
  var NEBO = [25, 60, 88];                                  // oblačnost v %, isto kot /bozicek/

  /* ── čista logika (preverja jo tools/test_prvo_sonce.mjs) ── */
  function mixn(a, b, t) { return a + (b - a) * t; }
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function gl(x) { x = cl(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); }
  function ura(m) { m = Math.round(m); return Math.floor(m / 60) + '.' + ('0' + m % 60).slice(-2); }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  function minut(n) { return n + ' ' + plural(n, 'minuto', 'minuti', 'minute', 'minut'); }
  function trajanje(n) { n = Math.round(n); if (n < 60) return minut(n); var h = Math.floor(n / 60), m = n % 60; return h + ' ' + plural(h, 'uro', 'uri', 'ure', 'ur') + (m ? ' in ' + minut(m) : ''); }
  function kraj(k) { return { ime: k[0], lat: k[1], lon: k[2], preb: k[3] || 0, m: k[4], med: k[5] == null ? 9999 : k[5], p10: k[6], p90: k[7], ravno: k[8], az: k[9] }; }
  function mesto(K, q) { var r = 1; K.forEach(function (k) { if (k.med < q.med) r++; }); return r; }   // enaka ura = isto mesto
  function smer(az) { return ['severovzhod', 'vzhod', 'jugovzhod', 'jug', 'jugozahod', 'zahod', 'severozahod', 'sever'][Math.floor(((az + 337.5) % 360) / 45)]; }
  function vrsta(q) {                                       // q: {o: skupna, n: nizka oblačnost, koda, mm}
    if (q.koda >= 71 && q.koda <= 77 || q.koda === 85 || q.koda === 86) return 'sneg'; if (q.mm >= .1) return 'dez'; if (q.koda === 45 || q.koda === 48) return 'megla';
    return q.o < NEBO[0] ? 'jasno' : q.o < NEBO[1] ? 'delno' : q.o < NEBO[2] ? 'pretezno' : 'oblacno';
  }
  var IME = { sneg: 'sneži', dez: 'dež', megla: 'megla', jasno: 'jasno', delno: 'delno oblačno', pretezno: 'pretežno oblačno', oblacno: 'oblačno' };
  var MISEL = { jasno: 'Kaže na jasno jutro. Prvi žarek boste zelo verjetno videli.', delno: 'Med oblaki bo dovolj lukenj, zato možnost je.', pretezno: 'Oblakov bo precej, za sonce boste potrebovali malo sreče.', oblacno: 'Kaže na oblačno jutro. Sonce bo vzšlo nad oblaki.', megla: 'Kaže na meglo. Višje v hribu je lahko medtem že sončno.', dez: 'Kaže na dež. Sonce bo treba počakati.', sneg: 'Kaže na sneg. Sonce bo treba počakati, novo leto bo pa belo.' };
  function vreme(w, min) {                                  // w = [oblaki, nizki, koda, mm, t] po urah od 7. ure
    var u = cl(min / 60 - 7, 0, w[0].length - 1), i = Math.floor(u), j = Math.min(i + 1, w[0].length - 1), f = u - i, n = f < .5 ? i : j; return { o: mixn(w[0][i], w[0][j], f), n: mixn(w[1][i], w[1][j], f), koda: w[2][n], mm: w[3][n], t: mixn(w[4][i], w[4][j], f) };
  }
  function stanje(m) { return m < START ? 'pred' : m < KONEC ? 'zivo' : 'po'; }
  function hitrost(min) { return mixn(1.3, 3.2, gl((min - 454) / 12)) + 15 * gl((min - 540) / 50); }     // minut jutra na sekundo predvajanja

  /* kamera: uvod proti soncu nad Ljubljansko kotlino, nato dvig na pogled vse Slovenije */
  function kamere(min, t, as) {
    var port = cl((1.25 - as) / .6, 0, 1), u = gl((min - 455) / 10), v = Math.sin(t * .05) * 2.2;
    var A = { x: -20 + (min - 442) * .35, y: -8 - (min - 442) * .18, az: 121 + (min - 442) * .22, p: mixn(-6, -8.5, port), d: 62 - (min - 442) * .7, fov: mixn(44, 58, port) };
    var B = { x: mixn(2, 0, port), y: mixn(0, 8, port), az: mixn(-12, -8, port) + v, p: mixn(-30, -39, port), d: mixn(195, 268, port), fov: mixn(38, 50, port) };
    return vmes(A, B, u);
  }
  function vmes(a, b, u) { if (u <= 0) return a; if (u >= 1) return b; var da = ((b.az - a.az + 540) % 360) - 180, hop = Math.sin(Math.PI * u); return { x: mixn(a.x, b.x, u), y: mixn(a.y, b.y, u), az: a.az + da * u, p: mixn(a.p, b.p, u) - hop * 4, d: Math.exp(mixn(Math.log(a.d), Math.log(b.d), u)), fov: mixn(a.fov, b.fov, u) }; }
  function kamKraj(Z, B, q, as) {                           // pogled proti soncu čez kraj: prvi položaj, iz katerega hribi kraja ne zakrivajo
    var X = B.wx(q.lon), Y = B.wy(q.lat), z = Z.hz(X, Y), az = q.med < 9000 ? q.az : 165, port = cl((1.25 - as) / .6, 0, 1), best = null, P = [-12, -15, -18, -22, -27, -33, -40], O = [0, 14, -14, 28, -28], D = [19, 14, 10];
    for (var i = 0; i < P.length && !best; i++) for (var d = 0; d < 3 && !best; d++) for (var o = 0; o < 5 && !best; o++) {
      var a = (az + O[o]) * Math.PI / 180, p = P[i] * Math.PI / 180, ok = true, n; for (n = 1; n <= 24 && ok; n++) { var s = D[d] * n / 24, x = X - Math.sin(a) * Math.cos(p) * s, y = Y - Math.cos(a) * Math.cos(p) * s, h = z - Math.sin(p) * s; if (Z.hz(x, y) > h - .12 - (n > 18 ? 1.3 : 0)) ok = false; }
      if (ok) best = { az: az + O[o], p: P[i], d: D[d] };
    }
    best = best || { az: az, p: -48, d: 12 }; return { x: X, y: Y, az: best.az, p: best.p, d: best.d * mixn(1, 1.12, port), fov: mixn(48, 60, port) };
  }
  var api = { ura: ura, plural: plural, minut: minut, trajanje: trajanje, kraj: kraj, mesto: mesto, smer: smer, vrsta: vrsta, IME: IME, MISEL: MISEL, vreme: vreme, stanje: stanje, hitrost: hitrost, kamere: kamere, vmes: vmes, kamKraj: kamKraj, gl: gl, START: START, KONEC: KONEC, POLNOC: POLNOC };
  if (typeof module !== 'undefined') { module.exports = api; return; }

  /* ── obzorje kraja: prava silhueta hribov in pot sonca (platno; isti izris za stran in sliko za deljenje) ── */
  var BARVE = [['#0d1730', '#1a2747'], ['#2b365e', '#3d4673'], ['#6a6390', '#8d7a9c']];
  function obzorje(x, X, Y, W, H, o, q, sonce, k, min) {    // o: {az0, plasti}, min: trenutna minuta (sonce) ali null
    var L = o.plasti, s = sonce(q.med < 9000 ? q.med : 720, q.lat, q.lon), sirina = 58, a0 = cl(s.az - sirina * .5, o.az0, o.az0 + L[0].length - 1 - sirina), px = W / sirina, top = 0, i, j; for (i = 0; i <= sirina; i++) for (j = 0; j < 3; j++) top = Math.max(top, L[j][Math.min(L[j].length - 1, Math.round(a0 - o.az0 + i))] / 10);
    var vis = Math.max(9, Math.min(34, Math.max(top * 1.35, q.med < 9000 ? Math.max(s.vid, sonce(Math.min(735, q.med + 80), q.lat, q.lon).vid) * 1.15 : 0))), py = Math.min(H * .86 / vis, px * 1.6), dno = Y + H, yy = function (v) { return dno - H * .13 - v * py; }, xx = function (a) { return X + (a - a0) * px; };
    x.save(); x.beginPath(); x.rect(X, Y, W, H); x.clip();
    var g = x.createLinearGradient(0, Y, 0, dno); g.addColorStop(0, '#2d4a86'); g.addColorStop(.45, '#a98fb0'); g.addColorStop(.78, '#f7b26e'); g.addColorStop(1, '#ffd99a'); x.fillStyle = g; x.fillRect(X, Y, W, H);
    var c = sonce(min == null ? (q.med < 9000 ? q.med : 720) : min, q.lat, q.lon), sx = xx(c.az), sy = yy(c.vid), R = Math.max(W, H) * .62; g = x.createRadialGradient(sx, sy, 0, sx, sy, R); g.addColorStop(0, 'rgba(255,240,205,.95)'); g.addColorStop(.12, 'rgba(255,205,130,.62)'); g.addColorStop(.5, 'rgba(255,160,80,.16)'); g.addColorStop(1, 'rgba(255,140,60,0)'); x.fillStyle = g; x.fillRect(X, Y, W, H);
    // pot sonca z urami
    x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 1.6 * k; x.setLineDash([2 * k, 6 * k]); x.lineCap = 'round'; x.beginPath(); for (var m = 440; m < 860; m += 4) { var t = sonce(m, q.lat, q.lon); x.lineTo(xx(t.az), yy(t.vid)); } x.stroke(); x.setLineDash([]);
    x.fillStyle = '#fff6df'; x.beginPath(); x.arc(sx, sy, Math.max(5 * k, .27 * px * 1.9), 0, 7); x.fill();
    for (j = 2; j >= 0; j--) { g = x.createLinearGradient(0, yy(top), 0, dno); g.addColorStop(0, BARVE[j][1]); g.addColorStop(1, BARVE[j][0]); x.fillStyle = g; x.beginPath(); x.moveTo(X, dno); for (i = 0; i <= sirina * 4; i++) { var u = a0 - o.az0 + i / 4, n = Math.min(L[j].length - 2, Math.floor(u)), f = u - n; f = f * f * (3 - 2 * f); x.lineTo(X + i / 4 * px, yy(mixn(L[j][n], L[j][n + 1], f) / 10)); } x.lineTo(X + W, dno); x.fill(); }
    x.font = '600 ' + 12.5 * k + 'px Inter,system-ui,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    for (m = 480; m <= 840; m += 60) { t = sonce(m, q.lat, q.lon); var hx = xx(t.az), hy = yy(t.vid), hr = Math.max(L[0][cl(Math.round(t.az - o.az0), 0, L[0].length - 1)], L[1][cl(Math.round(t.az - o.az0), 0, L[1].length - 1)], L[2][cl(Math.round(t.az - o.az0), 0, L[2].length - 1)]) / 10; if (hx < X + 20 * k || hx > X + W - 20 * k || hy < Y + 26 * k || Math.abs(m - q.med) < 14 || t.vid < hr) continue; x.fillStyle = '#fff'; x.beginPath(); x.arc(hx, hy, 3 * k, 0, 7); x.fill(); x.strokeStyle = 'rgba(30,25,60,.55)'; x.lineWidth = 3 * k; x.strokeText(ura(m), hx, hy - 14 * k); x.fillText(ura(m), hx, hy - 14 * k); }
    x.fillStyle = 'rgba(255,255,255,.86)'; [[90, 'vzhod'], [112.5, 'VJV'], [135, 'jugovzhod'], [157.5, 'JJV'], [180, 'jug'], [202.5, 'JJZ']].forEach(function (n) { var h = xx(n[0]); if (h > X + 34 * k && h < X + W - 34 * k) x.fillText(n[1], h, dno - 12 * k); });
    x.restore(); x.textAlign = 'left'; x.textBaseline = 'alphabetic';
  }
  /* slika kraja in napisi na njej: skupno za stran in tools/prvo_sonce_video.html */
  function dol(c) { c.p -= 9; c.fov += 4; return c; }                 // spodnji del slike pokrijejo napisi, zato je kraj više v kadru
  function slikaKraja(Z, B, k, c, x, y, W, H, g) { Z.render({ min: k.med < 9000 ? k.med + 3 : 720, t: 4, kam: dol(kamKraj(Z, B, k, W / H)), w: W, h: H, k: g * 1.5, moj: k, napisi: 'moj' }); var q = c.getContext('2d'); q.drawImage(Z.glc, x, y, W, H); q.drawImage(Z.ovc, x, y, W, H); }
  function napisRazglednice(x, W, H, k) {
    var F = '"Space Grotesk",Inter,system-ui,sans-serif', I = 'Inter,system-ui,sans-serif', p = 72, g = x.createLinearGradient(0, H * .52, 0, H); g.addColorStop(0, 'rgba(8,12,34,0)'); g.addColorStop(.5, 'rgba(8,12,34,.74)'); g.addColorStop(1, 'rgba(8,12,34,.95)'); x.fillStyle = g; x.fillRect(0, H * .52, W, H * .48);
    g = x.createLinearGradient(0, 0, 0, H * .17); g.addColorStop(0, 'rgba(8,12,34,.55)'); g.addColorStop(1, 'rgba(8,12,34,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .17);
    x.textBaseline = 'alphabetic'; x.textAlign = 'left'; x.fillStyle = '#fff'; x.font = '600 34px ' + I; x.fillText('Prvo sonce leta 2027', p, 92); x.textAlign = 'right'; x.font = '500 30px ' + I; x.fillText('1. januar', W - p, 92); x.textAlign = 'left';
    var ima = k.med < 9000; x.fillStyle = '#ffd766'; x.font = '700 ' + (ima ? 236 : 128) + 'px ' + F; x.fillText(ima ? ura(k.med) : 'Brez sonca', p - 10, H - 262); var s = 92; do { x.font = '700 ' + s + 'px ' + F; s -= 4; } while (x.measureText(k.ime).width > W - 2 * p); x.fillStyle = '#fff'; x.fillText(k.ime, p, H - 156);
    x.fillStyle = '#d5deef'; x.font = '500 30px ' + I; x.fillText(ima ? 'Izračun na podlagi reliefa' : 'Velja za polovico naselja', p, H - 84); x.textAlign = 'right'; x.fillStyle = '#ffe08a'; x.font = '600 32px ' + I; x.fillText('meteorec.si/prvo-sonce', W - p, H - 84); x.textAlign = 'left';
  }
  api.obzorje = obzorje; api.slikaKraja = slikaKraja; api.napisRazglednice = napisRazglednice; window.PrvoSonce = api;

  var $ = function (id) { return document.getElementById(id); }, app = $('ps'); if (!app) return;
  if (/[?&]vdelava=1/.test(location.search)) document.documentElement.classList.add('ps-vdelava');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, B = window.PrvoSoncePrizor, ds = app.dataset, mob = Math.min(screen.width, screen.height) < 700;
  var K, V, O, Z, q = null, min = START, t = 0, nacin = 'film', igra = false, vid = true, zadnji = 0, raf = 0, dpr = 1, pocasi = 0, kam = null, od = null, odT = 1, ro = 0, rp = 0, nov = -1, zadUra = -1, casi = [];
  var zdaj = function () { return Date.now() / 6e4 - POLNOC; };
  function slika(u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = no; i.src = u; }); }
  function json(u) { return fetch(u).then(function (r) { if (!r.ok) throw 0; return r.json(); }); }
  json(ds.kraji).then(function (d) {
    K = d.kraji.map(kraj); $('ps-list').innerHTML = K.map(function (k) { return k.ime; }).sort(function (a, b) { return a.localeCompare(b, 'sl'); }).map(function (n) { return '<option value="' + n + '">'; }).join('');
    json(ds.vreme + '?t=' + Math.floor(Date.now() / 6e5)).then(function (v) { V = v; kartica(); }).catch(function () { V = null; });
    var u = new URLSearchParams(location.search).get('kraj'), i = u ? najdi(u) : null; if (i) izberi(i, false);
    var m = mob ? 'M' : ''; return Promise.all([slika(ds['barva' + m]), slika(ds['relief' + m]), slika(ds.visine), fetch(ds.luci).then(function (r) { return r.arrayBuffer(); })]);
  }).then(function (r) { Z = new B.Prizor($('ps-gl'), $('ps-ov'), { kraji: K }, { barva: r[0], relief: r[1], visine: r[2] }, r[3]); start(); }).catch(function (e) { app.classList.add('brez3d'); if (!K) $('ps-say').textContent = 'Podatkov ni bilo mogoče naložiti. Osvežite stran.'; if (window.console) console.warn(e); });
  function najdi(n) { n = (n || '').trim().toLowerCase(); var b = function (s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }; return K.find(function (k) { return k.ime.toLowerCase() === n; }) || K.find(function (k) { return b(k.ime) === b(n); }) || null; }

  /* ── potek ── */
  function start() {
    app.classList.add('gotovo'); velikost(); new ResizeObserver(velikost).observe($('ps-oder'));
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('ps-oder')); document.addEventListener('visibilitychange', kick);
    var s = stanje(zdaj()); $('ps-moja').hidden = !navigator.geolocation;
    if (s === 'zivo') zivo(); else if (q) prelet(); else if (still) { min = 478; nacin = 'film'; } else { min = START; igra = true; }
    gumbi(); kick(); narisi(0);
    setInterval(function () { var n = stanje(zdaj()); if (n !== s) { if (n === 'zivo') zivo(); else if (nacin === 'zivo') { nacin = 'film'; min = KONEC; igra = false; } s = n; gumbi(); } else pove(); }, 2000);
  }
  function zivo() { nacin = 'zivo'; min = zdaj(); igra = !still; ro = rp = 0; gumbi(); kick(); }
  function velikost() { var r = $('ps-oder').getBoundingClientRect(); dpr = Math.min(window.devicePixelRatio || 1, 2); if (Z) { Z.vw = Math.round(r.width * dpr); Z.vh = Math.round(r.height * dpr); if (!igra) narisi(0); } }
  function kick() { if (!raf && igra && vid && !document.hidden) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!igra || !vid || document.hidden) return; var dt = zadnji ? Math.min(.1, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 40) { casi.sort(function (a, b) { return a - b; }); if (casi[20] > 40 && pocasi < 2) pocasi++; casi = []; } } zadnji = ts; narisi(dt); raf = requestAnimationFrame(okvir);
  }
  function hoce() { var as = Z.vw / Z.vh; return nacin === 'kraj' && q ? (Z.kk && Z.kk.q === q && Z.kk.as === as ? Z.kk.k : (Z.kk = { q: q, as: as, k: kamKraj(Z, B, q, as) }).k) : kamere(nacin === 'zivo' ? Math.max(min, 466) : min, t, as); }
  function preklopi(n) { od = kam; odT = od && !still ? 0 : 1; nacin = n; ro = rp = 0; }
  function narisi(dt) {
    if (!Z || !Z.vw) return; t += dt;
    if (nacin === 'zivo') min = zdaj(); else if (igra && odT > .75) { min += dt * (nacin === 'kraj' ? 1.5 : hitrost(min)); if (nacin === 'kraj' && min > cilj()) { min = cilj(); igra = false; gumbi(); } if (min >= KONEC) { min = KONEC; igra = false; gumbi(); } }
    var h = hoce(); if (odT < 1) { odT = Math.min(1, odT + dt / 2.4); h = vmes(od, h, gl(odT)); } kam = h; var k = { x: h.x, y: h.y, az: h.az + ro, p: cl(h.p + rp, -80, -3), d: h.d, fov: h.fov };
    Z.render({ min: min, t: t, kam: k, w: Z.vw, h: Z.vh, k: dpr, moj: q, gs: [1, .7, .5][pocasi] }); napisi();
  }
  function cilj() { return q && q.med < 9000 ? q.med + 14 : 735; }
  function napisi() {
    var u = Math.floor(min); if (u !== zadUra) { zadUra = u; $('ps-ura').textContent = ura(u); var c = $('ps-cas'); c.value = u; c.setAttribute('aria-valuetext', ura(u)); c.style.setProperty('--p', (u - START) / (KONEC - START) * 100 + '%'); }
    var n = 0; while (n < K.length && K[n].med <= min) n++; if (n === nov) return; nov = n; $('ps-n').textContent = n; $('ps-kdo').textContent = n ? K[n - 1].ime : 'Še pred soncem';
  }
  function gumbi() {
    $('ps-play').innerHTML = igra && nacin !== 'zivo' ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>' + (nacin === 'zivo' ? 'Celo jutro' : 'Predvajaj') + '</span>';
    $('ps-zivo').hidden = stanje(zdaj()) !== 'zivo' || nacin === 'zivo'; $('ps-vsa').hidden = nacin !== 'kraj'; app.classList.toggle('zivo', nacin === 'zivo'); pove();
  }
  function pove() { var m = zdaj(), s = stanje(m), d = Math.ceil(-m / 1440); $('ps-stanje').textContent = nacin === 'zivo' ? 'V živo' : s === 'pred' ? (m >= 0 ? 'Danes zjutraj' : d <= 2 && m >= -1440 ? 'Jutri zjutraj' : '1. januar, čez ' + d + ' ' + plural(d, 'dan', 'dneva', 'dni', 'dni')) : '1. januar 2027'; }
  $('ps-play').onclick = function () { if (nacin === 'zivo') { preklopi('film'); min = START; igra = true; } else { if (!igra && min >= KONEC) { min = START; if (nacin === 'kraj') preklopi('film'); } else if (!igra && nacin === 'kraj' && min >= cilj()) min = Math.max(START, cilj() - 24); igra = !igra; } gumbi(); kick(); };
  $('ps-vsa').onclick = function () { preklopi('film'); if (min < 466) min = 466; igra = !still; gumbi(); if (still) narisi(0); else kick(); };
  $('ps-zivo').onclick = function () { preklopi('zivo'); zivo(); };
  $('ps-cas').oninput = function () { if (nacin === 'zivo') nacin = 'film'; min = +this.value; igra = false; gumbi(); narisi(0); };
  if (!$('ps-oder').requestFullscreen) $('ps-cel').hidden = true;
  $('ps-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('ps-oder').requestFullscreen(); };
  (function () { var c = $('ps-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; ro = p[2] - (e.clientX - p[0]) * .18; if (e.pointerType === 'mouse') rp = cl(p[3] - (e.clientY - p[1]) * .10, -30, 24); if (!igra) narisi(0); }); c.addEventListener('pointerup', function () { p = null; }); c.addEventListener('pointercancel', function () { p = null; }); })();

  /* glasba: posnetek (E. Grieg, Jutro; Musopen, javna last), naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, glasbaPrej = false;
  function gumbGlasbe() { var g = $('ps-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() {
    if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; }
    if (!glasba.paused) { glasba.pause(); return; }
    var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); });
  }
  if (ds.glasba) $('ps-zvok').onclick = zvok; else $('ps-zvok').hidden = true;
  document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { glasbaPrej = !glasba.paused; glasba.pause(); } else if (glasbaPrej) { glasbaPrej = false; zvok(); } });

  /* ── vaš kraj ── */
  function izberi(k, glej) { q = k; $('ps-kraj').value = k.tocka ? '' : k.ime; $('ps-say').textContent = ''; kartica(); if (!O) json(ds.obzorja).then(function (d) { O = d; pano(); }).catch(function () { $('ps-pano-o').hidden = true; }); else pano(); if (glej && Z) prelet(); }
  function kartica() {
    var r = $('ps-res'); if (!q) { r.hidden = true; return; } r.hidden = false; var ima = q.med < 9000, zam = ima ? Math.round(q.med) - Math.round(q.ravno) : 0;
    $('ps-r-kraj').textContent = q.ime; $('ps-r-ura').textContent = ima ? ura(q.med) : 'Brez sonca'; $('ps-r-ura').classList.toggle('dolgo', !ima);
    var a = []; if (!ima) a.push(q.tocka ? 'Po izračunu te točke 1. januarja sonce do 14. ure ne doseže.' : 'Po izračunu sonce 1. januarja ne doseže polovice naselja.' + (q.p10 && q.p10 < 900 ? ' Najbolj odprti deli ga dobijo okoli ' + ura(q.p10) + '.' : ''));
    else { if (!q.tocka) { var m = mesto(K, q); a.push(m === 1 ? 'Prvi med ' + K.length + ' kraji.' : m + '. mesto med ' + K.length + ' kraji.'); } a.push(zam >= 4 ? 'Na ravnini bi vzšlo ob ' + ura(q.ravno) + ', hribi ga zadržijo za ' + trajanje(zam) + '.' : zam <= -2 ? 'Zaradi višine ga vidite ' + trajanje(-zam) + ' prej, kot bi ga na ravnini.' : 'Hribi ga skoraj nič ne zadržijo.'); if (q.p10 && q.p90 && q.p90 - q.p10 >= 8) a.push('Po naselju se ura razlikuje: od ' + ura(q.p10) + ' do ' + ura(q.p90) + '.'); if (!q.tocka && q.p90 == null) a.push('Nekateri deli ga ta dan ne dobijo.'); }
    $('ps-r-opis').textContent = a.join(' '); $('ps-r-kam').textContent = ima ? 'Glejte proti ' + ({ jugovzhod: 'jugovzhodu', jug: 'jugu', vzhod: 'vzhodu', jugozahod: 'jugozahodu' })[smer(q.az)] + '.' : '';
    var w = V && V.kraji[q.ime], n = w && ima && vreme(w, q.med), s = n && vrsta(n); $('ps-r-vr').hidden = !n; if (n) { $('ps-r-vr').textContent = 'Napoved ob tej uri: ' + IME[s] + ', ' + String(Math.round(n.t)).replace('-', '–') + ' °C. ' + MISEL[s]; }
    $('ps-glej').hidden = !Z && !app.classList.contains('gotovo') && app.classList.contains('brez3d'); $('ps-deli').hidden = !!q.tocka;
  }
  function plasti() { var h = O && O.kraji[q.ime]; return h ? { az0: O.az0, plasti: h } : null; }
  function pano() { var c = $('ps-pano'), h = plasti(); $('ps-pano-o').hidden = !h; if (!h) return; var r = c.getBoundingClientRect(), k = Math.min(window.devicePixelRatio || 1, 2); if (!r.width) return; c.width = Math.round(r.width * k); c.height = Math.round(r.height * k); obzorje(c.getContext('2d'), 0, 0, c.width, c.height, h, q, B.sonce, k, null); }
  window.addEventListener('resize', function () { if (q && O) pano(); });
  function prelet() { preklopi('kraj'); min = Math.max(START, cilj() - 24); igra = !still; if (still) min = cilj() - 8; gumbi(); if (still) narisi(0); else kick(); }
  $('ps-kraj').onchange = function () { var k = najdi(this.value); if (!k) { if (this.value.trim()) $('ps-say').textContent = 'Tega kraja ni na seznamu. Izberite najbližjega ali uporabite svojo lokacijo.'; return; } if (k !== q) izberi(k, true); };
  $('ps-kraj').onfocus = function () { this.select(); }; $('ps-form').onsubmit = function (e) { e.preventDefault(); q = null; $('ps-kraj').onchange(); };
  $('ps-moja').onclick = function () {
    var s = $('ps-say'); s.textContent = 'Iščem lokacijo …';
    navigator.geolocation.getCurrentPosition(function (g) { var la = g.coords.latitude, lo = g.coords.longitude; if (!Z || !Z.vSloveniji(lo, la)) { s.textContent = Z ? 'Vaša lokacija ni v Sloveniji. Vpišite kraj.' : 'Za to potrebujete 3D prikaz. Vpišite kraj.'; return; }
      var m = Z.casTocke(lo, la), rv = START; while (rv < 500 && B.sonce(rv, la, lo).vid < -.267) rv += .25; izberi({ ime: 'Vaša lokacija', tocka: true, lat: la, lon: lo, preb: 0, med: m == null ? 9999 : m, ravno: rv, az: B.sonce(m || 700, la, lo).az }, true); s.textContent = 'Lokacija ostane v vaši napravi.'; },
    function () { s.textContent = 'Lokacije ni bilo mogoče določiti. Vpišite kraj.'; }, { timeout: 9000, maximumAge: 6e5 });
  };
  $('ps-glej').onclick = function () { prelet(); $('ps-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); };
  function besedilo() { return q.med < 9000 ? q.ime + ': prvo sonce leta 2027 ob ' + ura(q.med) + '. Kdaj pa pri vas?' : q.ime + ': 1. januarja brez sonca. Kdaj pa pri vas?'; }
  $('ps-deli').onclick = function () { var u = location.origin + location.pathname + '?kraj=' + encodeURIComponent(q.ime.toLowerCase()), b = besedilo(); if (navigator.share) navigator.share({ title: 'Prvo sonce leta 2027', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('ps-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('ps-say').textContent = u; }); };
  $('ps-shrani').onclick = function () { razglednica(q, 1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'prvo-sonce-2027-' + q.ime.toLowerCase().replace(/[^a-zčšž0-9]+/g, '-') + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  function razglednica(k, W, H) { var c = document.createElement('canvas'); c.width = W; c.height = H; if (Z) { slikaKraja(Z, B, k, c, 0, 0, W, H, 1.9); if (Z.vw) narisi(0); } napisRazglednice(c.getContext('2d'), W, H, k); return c; }
  api.razglednica = razglednica;
})();
