/* /bozicek/ — Božiček nad Slovenijo: čas leta, napoved po krajih in upravljanje strani. Izris je v prizor.js.
   Pot in ure (let.json) so igra, vreme (vreme.json, tools/bozicek_let.py) je napoved modela. */
(function () {
  'use strict';
  var VZLET = Date.UTC(2026, 11, 24, 17, 0) / 6e4 - 1080;   // minuta 0 = 24. 12. 2026 ob 0.00 po našem času (UTC+1)
  var START = 1080, KONEC = 1440;
  var NEBO = [25, 60, 88];                                  // oblačnost v %: jasno | delno oblačno | pretežno oblačno | oblačno
  var MOKRO = 0.1;                                          // mm v uri

  /* ── čista logika (preverja jo tools/test_bozicek.mjs) ── */
  function ura(m) { m = Math.floor(m + 1e-6); return Math.floor(m / 60) + '.' + ('0' + m % 60).slice(-2); }
  function st(v, n) { return (n ? v.toFixed(n) : String(Math.round(v))).replace('.', ',').replace(/^-0(,0)?$/, '0').replace('-', '–'); }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  function vreme(w, min) {                                  // napoved kraja v minuti leta; w = [t, mm, sneg, oblaki, koda, veter, smer]
    var u = Math.max(0, Math.min(w[0].length - 1, min / 60 - 17)), i = Math.floor(u), j = Math.min(i + 1, w[0].length - 1), f = u - i, n = f < .5 ? i : j;
    var L = function (a) { return a[i] + (a[j] - a[i]) * f; };
    return { t: L(w[0]), mm: w[1][n], sneg: w[2][n], oblaki: L(w[3]), koda: w[4][n], veter: L(w[5]), smer: w[6][n] };
  }
  function vrsta(q) {
    if (q.sneg > 0 || (q.koda >= 71 && q.koda <= 77) || q.koda === 85 || q.koda === 86) return 'sneg';
    if (q.mm >= MOKRO) return 'dez';
    if (q.koda === 45 || q.koda === 48) return 'megla';
    return q.oblaki < NEBO[0] ? 'jasno' : q.oblaki < NEBO[1] ? 'delno' : q.oblaki < NEBO[2] ? 'pretezno' : 'oblacno';
  }
  var IME = { sneg: 'sneži', dez: 'dež', megla: 'megla', jasno: 'jasno', delno: 'delno oblačno', pretezno: 'pretežno oblačno', oblacno: 'oblačno' };
  var MISEL = {
    jasno: 'Ozrite se v nebo: kaže na jasno noč, luna pa bo skoraj polna. Boljše priložnosti za opazovanje sani ne bo.',
    delno: 'Nekaj oblakov bo, a med njimi bo dovolj lukenj. Glejte proti luni.',
    pretezno: 'Oblakov bo precej. Če se pokaže luknja, bodite hitri.',
    oblacno: 'Oblaki ga bodo skrili. Odprite okno in prisluhnite zvončkom.',
    megla: 'Kaže na meglo. Rudolf bo prižgal nos, vi pa pustite luč na oknu.',
    dez: 'Kaže na dež, zato bodo darila pod ponjavo. Copati naj ostanejo na suhem.',
    sneg: 'Kaže na sneg! Sani bodo pristale tako, kot se spodobi.'
  };
  function veter(d) { return ['severni', 'severovzhodni', 'vzhodni', 'jugovzhodni', 'južni', 'jugozahodni', 'zahodni', 'severozahodni'][Math.round(d / 45) % 8]; }
  function glajenje(P, korak, sig) {                        // Gaussovo glajenje poti (enakomerni časovni koraki)
    var r = Math.ceil(sig * 3 / korak), k = [], s = 0, i, j, o = []; for (i = -r; i <= r; i++) { var g = Math.exp(-Math.pow(i * korak / sig, 2) / 2); k.push(g); s += g; }
    for (i = 0; i < P.length; i++) { var a = 0, b = 0; for (j = -r; j <= r; j++) { var q = P[Math.max(0, Math.min(P.length - 1, i + j))]; a += q[0] * k[j + r]; b += q[1] * k[j + r]; } o.push([a / s, b / s]); }
    return o;
  }
  function steza(K, wx, wy) {                               // lega sani po minutah: pot(min), kamera kam(min), smer(min)
    var DT = .25, A = START - 40, B = KONEC + 40, P = [], n = K.length, i = 0, m;
    var a = [wx(K[0][2]), wy(K[0][1])], z = [wx(K[n - 1][2]), wy(K[n - 1][1])];
    for (m = A; m <= B; m += DT) {
      if (m <= K[0][5]) { P.push([a[0] + (K[0][5] - m) * 5.2, a[1] + (K[0][5] - m) * 1.4]); continue; }
      if (m >= K[n - 1][5]) { P.push([z[0] + (m - K[n - 1][5]) * 4.6, z[1] + (m - K[n - 1][5]) * 4]); continue; }
      while (K[i + 1][5] < m) i++; var f = (m - K[i][5]) / Math.max(1e-6, K[i + 1][5] - K[i][5]), p = [wx(K[i][2]), wy(K[i][1])], q = [wx(K[i + 1][2]), wy(K[i + 1][1])]; P.push([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]);
    }
    var S = glajenje(P, DT, 1.5), C = glajenje(P, DT, 5.5), D = [], k;
    for (k = 0; k < S.length; k++) { var u = S[Math.max(0, k - 6)], v = S[Math.min(S.length - 1, k + 6)], l = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; D.push([(v[0] - u[0]) / l, 0]); }
    D = glajenje(D, DT, .8);
    var at = function (T) { return function (m) { var x = Math.max(0, Math.min(T.length - 1.001, (m - A) / DT)), i = Math.floor(x), f = x - i; return [T[i][0] + (T[i + 1][0] - T[i][0]) * f, T[i][1] + (T[i + 1][1] - T[i][1]) * f]; }; };
    var s = at(S), c = at(C), d = at(D);
    return { pot: s, kam: function (m) { var a = s(m), b = c(m); return [b[0] * .55 + a[0] * .45, b[1] * .55 + a[1] * .45]; }, smer: function (m) { return d(m)[0]; } };
  }
  function podatki(let_, vr, wx, wy) {                      // vhod za Prizor
    var S = steza(let_.kraji, wx, wy);
    return { kraji: let_.kraji, start: START, konec: KONEC, pot: S.pot, kam: S.kam, smer: S.smer,
      oblaki: function (m) { return let_.kraji.map(function (k) { var w = vr && vr.kraji[k[0]]; return [wx(k[2]), wy(k[1]), w ? Math.min(1, vreme(w, m).oblaki / 100) : .35]; }); } };
  }
  function stanje(minZdaj) { return minZdaj < START ? 'pred' : minZdaj < KONEC ? 'zivo' : 'po'; }
  function doVzleta(min) { var d = Math.floor(min / 1440), h = Math.floor(min % 1440 / 60), m = Math.floor(min % 60); return d ? d + ' ' + plural(d, 'dan', 'dneva', 'dni', 'dni') + ' ' + h + ' h' : h ? h + ' h ' + m + ' min' : Math.max(1, m) + ' min'; }
  var api = { ura: ura, st: st, vreme: vreme, vrsta: vrsta, IME: IME, MISEL: MISEL, veter: veter, steza: steza, podatki: podatki, stanje: stanje, doVzleta: doVzleta, plural: plural, START: START, KONEC: KONEC, VZLET: VZLET };
  if (typeof module !== 'undefined') { module.exports = api; return; }
  window.BozicekLet = api;

  var $ = function (id) { return document.getElementById(id); }, app = $('bz'); if (!app) return;
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, B = window.BozicekPrizor;
  var L, V, D, Z, moj = -1, min = START, t = 0, ov = 0, ovT = 0, d = 104, dT = 104, v = 3, nacin = 'let', igra = false, vid = true, zadnji = 0, raf = 0, dpr = 1, pocasi = 0, sound = null, cilj = null;
  var zdaj = function () { return Date.now() / 6e4 - VZLET; };
  function slika(u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = no; i.src = u; }); }
  function json(u) { return fetch(u).then(function (r) { if (!r.ok) throw 0; return r.json(); }); }
  var ds = app.dataset;
  json(ds.let).then(function (l) {
    L = l; $('bz-list').innerHTML = l.kraji.map(function (k) { return k[0]; }).sort(function (a, b) { return a.localeCompare(b, 'sl'); }).map(function (n) { return '<option value="' + n + '">'; }).join('');
    return Promise.all([json(ds.vreme + '?t=' + Math.floor(Date.now() / 6e5)).catch(function () { return null; }), slika(ds.teren).catch(function () { return null; }), slika(ds.visine).catch(function () { return null; }), slika(ds.jeleni).catch(function () { return null; }), slika(ds.sani).catch(function () { return null; })]);
  }).then(function (r) {
    V = r[0]; D = podatki(L, V, B.wx, B.wy); kartica(); obvesti();
    var q = new URLSearchParams(location.search).get('kraj'), i = q ? najdi(q) : -1; if (i >= 0) izberi(i, false);
    try { if (!r[1] || !r[2] || !r[3] || !r[4]) throw 0; Z = new B.Prizor($('bz-gl'), $('bz-ov'), D, { teren: r[1], visine: r[2], jeleni: r[3], sani: r[4] }); } catch (e) { app.classList.add('brez3d'); return; }
    start();
  }).catch(function () { $('bz-kje').textContent = 'Podatkov ni bilo mogoče naložiti. Osvežite stran.'; });

  function najdi(n) { n = (n || '').trim().toLowerCase(); return L.kraji.findIndex(function (k) { return k[0].toLowerCase() === n; }); }

  /* ── potek ── */
  function start() {
    app.classList.add('gotovo'); velikost(); new ResizeObserver(velikost).observe($('bz-oder'));
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('bz-oder'));
    document.addEventListener('visibilitychange', kick);
    var s = stanje(zdaj());
    if (s === 'zivo') zivo(); else if (moj >= 0) prelet(); else if (still) { min = 1330; ov = ovT = 1; nacin = 'let'; igra = false; } else { min = START - 2; igra = true; }
    vmes(); kick(); narisi(0);
    setInterval(function () {                               // stran, odprta pred vzletom, ob 18.00 sama preklopi v živo
      var n = stanje(zdaj()); if (n !== s && n === 'zivo') zivo(); else if (n !== s) { if (nacin === 'zivo') { nacin = 'let'; min = KONEC; ovT = 1; v = 3; } vmes(); kick(); } s = n; obvesti();
    }, 2000);
  }
  function zivo() { nacin = 'zivo'; min = zdaj(); v = 1 / 60; dT = 74; igra = !still; cilj = null; vmes(); kick(); }
  function velikost() {
    var r = $('bz-oder').getBoundingClientRect(), k = Math.min(window.devicePixelRatio || 1, 2); dpr = k; Z && (Z.vw = Math.round(r.width * k), Z.vh = Math.round(r.height * k)); if (Z && !igra) narisi(0);
  }
  var casi = [];
  function kick() { if (!raf && igra && vid && !document.hidden) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!igra || !vid || document.hidden) return; var dt = zadnji ? Math.min(.1, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 40) { casi.sort(function (a, b) { return a - b; }); if (casi[20] > 42 && !pocasi) pocasi = 1; casi = []; } } zadnji = ts;
    narisi(dt); raf = requestAnimationFrame(okvir);
  }
  function narisi(dt) {
    if (!Z || !Z.vw) return; t += dt; ov += (ovT - ov) * (still ? 1 : Math.min(1, dt * 2.6)); d += (dT - d) * Math.min(1, dt * 1.6); if (Math.abs(ov - ovT) < .002) ov = ovT;
    if (nacin === 'zivo') min = zdaj(); else if (igra) { min += dt * v; if (cilj !== null && min > cilj + 5) { v += (3 - v) * Math.min(1, dt * .8); dT = 104; } if (min >= KONEC + 3) { min = KONEC + 3; ovT = 1; if (ov > .98) { igra = false; vmes(); } } }
    Z.render({ min: min, t: t, v: v, ov: ov, d: d, w: Z.vw, h: Z.vh, k: dpr, moj: moj, mir: !igra, gs: pocasi ? .6 : 1 }); napisi();
  }
  var zNap = -1, zKje = null;
  function kjeSem() { var K = L.kraji, i = 0; while (i + 1 < K.length && K[i + 1][5] <= min + .4) i++; return i; }
  function napisi() {
    var m = Math.max(START, Math.min(KONEC, min)), n = Math.floor(m); if (n !== zNap) { zNap = n; $('bz-ura').textContent = ura(m); $('bz-cas').value = n; $('bz-cas').setAttribute('aria-valuetext', ura(m)); $('bz-cas').style.setProperty('--p', (m - START) / 3.6 + '%'); }
    var i = kjeSem(), k = L.kraji[i]; if (i === zKje) return; zKje = i;
    var w = V && V.kraji[k[0]], q = w && vreme(w, k[5]), done = min >= START ? i + 1 : 0;
    $('bz-kje').textContent = min < START ? 'Vzlet v Hodošu' : k[0]; $('bz-vr').textContent = q ? st(q.t) + ' °C, ' + IME[vrsta(q)] : ''; $('bz-stevec').textContent = done + ' od ' + L.kraji.length;
  }
  function vmes() {
    $('bz-play').innerHTML = igra && nacin !== 'zivo' ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>' + (nacin === 'zivo' ? 'Cel let' : 'Predvajaj') + '</span>';
    $('bz-pogled').setAttribute('aria-pressed', ovT > .5); $('bz-pogled').lastElementChild.textContent = ovT > .5 ? 'Od blizu' : 'Vsa Slovenija';
    $('bz-zivo').hidden = stanje(zdaj()) !== 'zivo' || nacin === 'zivo'; app.classList.toggle('zivo', nacin === 'zivo'); obvesti();
  }
  function obvesti() {
    var m = zdaj(), s = stanje(m), e = $('bz-stanje'); e.textContent = nacin === 'zivo' ? 'V živo' : s === 'pred' ? 'Vzlet čez ' + doVzleta(START - m) : s === 'zivo' ? 'Posnetek, Božiček že leti' : 'Posnetek leta 24. decembra';
    if (V && V.osvezeno) { var o = new Date(V.osvezeno); $('bz-osv').textContent = 'Napoved osvežena ' + o.toLocaleDateString('sl-SI', { day: 'numeric', month: 'numeric', timeZone: 'Europe/Ljubljana' }) + ' ob ' + o.toLocaleTimeString('sl-SI', { hour: 'numeric', minute: '2-digit', timeZone: 'Europe/Ljubljana' }).replace(':', '.') + '.'; }
  }
  $('bz-play').onclick = function () { if (nacin === 'zivo') { nacin = 'let'; min = START - 2; v = 3; dT = 104; igra = true; cilj = null; } else { if (!igra && min >= KONEC) { min = START - 2; ovT = 0; } igra = !igra; if (igra && cilj === null) v = 3; } vmes(); kick(); };
  $('bz-pogled').onclick = function () { ovT = ovT > .5 ? 0 : 1; vmes(); if (igra) kick(); else { var n = 0; (function f() { narisi(1 / 60); if (ov !== ovT && ++n < 240) requestAnimationFrame(f); })(); } };
  $('bz-zivo').onclick = zivo;
  $('bz-cas').oninput = function () { nacin = 'let'; cilj = null; v = 3; dT = 104; min = +this.value; zNap = -1; vmes(); if (!igra) narisi(0); };
  $('bz-zvok').onclick = function () { zvok(); this.setAttribute('aria-pressed', !!sound); this.lastElementChild.textContent = sound ? 'Tišina' : 'Zvončki'; };
  if (!$('bz-oder').requestFullscreen) $('bz-cel').hidden = true;
  $('bz-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('bz-oder').requestFullscreen(); };

  /* zvončki: sintetični (brez posnetkov), v ritmu galopa */
  function zvok() {
    if (sound) { clearInterval(sound.i); sound.c.close(); sound = null; return; }
    var A = window.AudioContext || window.webkitAudioContext; if (!A) return; var c = new A(), g = c.createGain(), n = c.currentTime + .1, s = 0; g.gain.value = .16; g.connect(c.destination);
    function zvon(at, vol) { [2093, 2637, 3322, 4186, 5274, 6217].forEach(function (f, i) { var o = c.createOscillator(), e = c.createGain(); o.type = 'sine'; o.frequency.value = f * (1 + (Math.random() - .5) * .012); e.gain.setValueAtTime(0, at); e.gain.linearRampToValueAtTime(vol * [.5, .7, .9, .8, .55, .35][i], at + .004); e.gain.exponentialRampToValueAtTime(.0001, at + .24 - i * .02); o.connect(e); e.connect(g); o.start(at); o.stop(at + .3); }); }
    sound = { c: c, i: setInterval(function () { while (n < c.currentTime + .35) { zvon(n, s % 4 === 0 ? .42 : s % 2 ? .16 : .28); n += .1613; s++; } }, 90) };
  }

  /* ── vaš kraj ── */
  var IK = {
    jasno: '<path d="M20 14.5A8 8 0 1 1 10 4a6.6 6.6 0 0 0 10 10.5z"/>', delno: '<path d="M17 9a5 5 0 0 1-6-6 5.6 5.6 0 0 0-3 5"/><path d="M7 20h9a3.6 3.6 0 0 0 .4-7.2A5 5 0 0 0 7 12a4 4 0 0 0 0 8z"/>',
    oblacno: '<path d="M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z"/>', megla: '<path d="M4 8h16M4 12h11M9 16h11M4 20h9"/>',
    dez: '<path d="M7 14h10a3.8 3.8 0 0 0 .4-7.5A5.6 5.6 0 0 0 6.4 6 4 4 0 0 0 7 14zM8 17l-1 3M12.5 17l-1 3M17 17l-1 3"/>', sneg: '<path d="M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9M12 6l-2-2M12 6l2-2M12 18l-2 2M12 18l2 2"/>'
  }; IK.pretezno = IK.oblacno;
  function izberi(i, glej) { moj = i; $('bz-kraj').value = L.kraji[i][0]; kartica(); $('bz-say').textContent = ''; if (glej) { $('bz-res').scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' }); } if (Z && !igra) narisi(0); }
  function kartica() {
    var r = $('bz-res'); if (moj < 0) { r.hidden = true; return; } r.hidden = false; var k = L.kraji[moj], w = V && V.kraji[k[0]], q = w && vreme(w, k[5]), s = q && vrsta(q);
    $('bz-r-kraj').textContent = k[0]; $('bz-r-ura').textContent = ura(k[5]); $('bz-r-red').textContent = 'postanek ' + (moj + 1) + ' od ' + L.kraji.length;
    $('bz-r-misel').textContent = s ? MISEL[s] : 'Napovedi trenutno ni mogoče naložiti.'; $('bz-r-vr').hidden = !q; if (!q) return;
    $('bz-r-ik').innerHTML = IK[s]; $('bz-r-nebo').textContent = IME[s]; $('bz-r-t').textContent = st(q.t) + ' °C'; $('bz-r-v').textContent = st(q.veter) + ' km/h'; $('bz-r-vs').textContent = veter(q.smer) + ' veter 3 km visoko';
  }
  function prelet() { var k = L.kraji[moj]; nacin = 'let'; cilj = k[5]; min = Math.max(START - 3, k[5] - 5.5); v = .75; dT = 78; ovT = 0; igra = !still; zNap = -1; zKje = null; vmes(); if (still) { min = k[5]; ov = 0; d = 78; narisi(0); } else kick(); }
  $('bz-kraj').onchange = function () { var i = najdi(this.value); if (i < 0) { if (this.value.trim()) $('bz-say').textContent = 'Tega kraja ni na seznamu. Izberite najbližjega.'; return; } izberi(i, true); };
  $('bz-kraj').onfocus = function () { this.select(); };
  $('bz-form').onsubmit = function (e) { e.preventDefault(); $('bz-kraj').onchange(); };
  $('bz-glej').onclick = function () { prelet(); $('bz-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); };
  function naslov() { return location.origin + location.pathname + '?kraj=' + encodeURIComponent(L.kraji[moj][0].toLowerCase()); }
  function besedilo() { var k = L.kraji[moj]; return k[0] + ': Božiček leti mimo ob ' + ura(k[5]) + '. Kdaj pride k vam?'; }
  $('bz-deli').onclick = function () { var u = naslov(), b = besedilo(); if (navigator.share) navigator.share({ title: 'Božiček nad Slovenijo', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('bz-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('bz-say').textContent = u; }); };
  $('bz-shrani').onclick = function () { var c = voscilnica(1080, 1350); c.toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'bozicek-' + L.kraji[moj][0].toLowerCase().replace(/[^a-zčšž0-9]+/g, '-') + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };

  /* slika za deljenje: isti prizor nad izbranim krajem */
  function voscilnica(W, H) {
    var k = L.kraji[moj], w = V && V.kraji[k[0]], q = w && vreme(w, k[5]), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = W; c.height = H;
    if (Z) { Z.render({ min: k[5] + .3, t: t || 2, v: .5, ov: 0, d: 78, w: W, h: H, k: 1.9, moj: -1, mir: true, napisi: false }); x.drawImage(Z.glc, 0, 0, W, H); x.drawImage(Z.ovc, 0, 0); if (Z.vw) narisi(0); }
    return napisVoscilnice(x, W, H, k[0], ura(k[5]), q ? 'Napoved: ' + st(q.t) + ' °C, ' + IME[vrsta(q)] : ''), c;
  }
  function napisVoscilnice(x, W, H, kraj, cas, vr) {
    var g = x.createLinearGradient(0, H * .56, 0, H); g.addColorStop(0, 'rgba(3,8,22,0)'); g.addColorStop(.5, 'rgba(3,8,22,.80)'); g.addColorStop(1, 'rgba(3,8,22,.96)'); x.fillStyle = g; x.fillRect(0, H * .56, W, H);
    g = x.createLinearGradient(0, 0, 0, H * .16); g.addColorStop(0, 'rgba(3,8,22,.6)'); g.addColorStop(1, 'rgba(3,8,22,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .16);
    var F = '"Space Grotesk",Inter,system-ui,sans-serif', I = 'Inter,system-ui,sans-serif', p = 76; x.textBaseline = 'alphabetic'; x.textAlign = 'left';
    x.fillStyle = '#eaf1fc'; x.font = '600 34px ' + I; x.fillText('Božiček nad Slovenijo', p, 92); x.textAlign = 'right'; x.fillStyle = '#b9c9e4'; x.font = '500 30px ' + I; x.fillText('24. december', W - p, 92); x.textAlign = 'left';
    x.fillStyle = '#ffd766'; x.font = '700 236px ' + F; x.fillText(cas, p - 12, H - 262); var s = 92; do { x.font = '700 ' + s + 'px ' + F; s -= 4; } while (x.measureText(kraj).width > W - 2 * p); x.fillStyle = '#fff'; x.fillText(kraj, p, H - 156);
    x.fillStyle = '#c9d7ee'; x.font = '500 32px ' + I; x.fillText(vr, p, H - 84); x.textAlign = 'right'; x.fillStyle = '#ffe08a'; x.font = '600 32px ' + I; x.fillText('meteorec.si/bozicek', W - p, H - 84); x.textAlign = 'left';
  }
  api.voscilnica = function (i, W, H) { moj = i; return voscilnica(W, H); };
})();
