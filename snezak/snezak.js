/* /snezak/ -- stran: izbira kraja in snežaka, potek taljenja, karta, slika za deljenje. Izračun je v model.js, risba v prizor.js. */
(function () {
  'use strict';
  var MO = typeof module !== 'undefined' ? require('./model.js') : window.SnezakModel, DAN = 864e5, URA = 36e5;
  var DNEVI = ['nedelja', 'ponedeljek', 'torek', 'sreda', 'četrtek', 'petek', 'sobota'], DO = ['nedelje', 'ponedeljka', 'torka', 'srede', 'četrtka', 'petka', 'sobote'];
  var MES = ['januar', 'februar', 'marec', 'april', 'maj', 'junij', 'julij', 'avgust', 'september', 'oktober', 'november', 'december'], MESR = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];
  // zadnja nedelja v marcu in oktobru ob 1.00 UTC
  function zamik(ms) { var y = new Date(ms).getUTCFullYear(), n = function (m) { var d = new Date(Date.UTC(y, m, 31, 1)); return d.getTime() - d.getUTCDay() * DAN; }; return ms >= n(2) && ms < n(9) ? 2 : 1; }
  function lok(ms) { return new Date(ms + zamik(ms) * URA); }                 // naš čas v poljih getUTC*
  function dan(ms) { var d = lok(ms); return d.getUTCDate() + '. ' + MESR[d.getUTCMonth()]; }
  function doDne(ms) { return DO[lok(ms).getUTCDay()] + ', ' + dan(ms); }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function st(v, n) { return v.toFixed(n === undefined ? 1 : n).replace('.', ','); }
  function pl(n, a, b, c, d) { var m = n % 100; return n + ' ' + (m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d); }
  function dni(n) { return pl(n, 'dan', 'dneva', 'dnevi', 'dni'); }
  function visina(R) { return (R[0] * 1.8 + R[1] * 1.8 + R[2] * 1.88) * 1.0135 || 0; }
  /* izid v besedah; r: MO.razpon(...) */
  function povej(r, start, konec) {
    var s = r.sred, g = s.glava, o = { opis: [] }, zad = s.pot[s.pot.length - 1], d = function (x) { return (x - start) / DAN; };
    if (g) {
      o.velika = d(g) < 1 && lok(g).getUTCDate() === lok(start).getUTCDate() ? 'Še danes pade' : 'Do ' + doDne(g); o.kratko = 'do ' + dan(g);
      o.pod = 'Takrat mu po izračunu pade glava, po ' + (d(g) < 1.5 ? pl(Math.max(1, Math.round((g - start) / URA)), 'uri', 'urah', 'urah', 'urah') : pl(Math.round(d(g)), 'dnevu', 'dneh', 'dneh', 'dneh')) + '.';
      var a = r.prej.glava, b = r.pozneje.glava; o.opis.push('Razumen razpon je od ' + dan(a || g) + (b ? ' do ' + dan(b) + '.' : ' do konca napovedi in dlje.'));
      o.opis.push(s.vse ? 'Zadnji sneg se stopi okoli ' + dan(s.vse) + '.' : 'Kup snega ostane tudi po ' + dan(konec) + ', ko se napoved konča.');
    } else {
      o.velika = 'Vsaj do ' + dan(konec); o.kratko = 'vsaj do ' + dan(konec); o.pod = 'Dlje napoved ne seže. Takrat bo po izračunu visok še okoli ' + st(visina(zad.R)) + ' m.';
      o.opis.push(r.prej.glava ? 'Če bo topleje od napovedi, lahko glava pade že okoli ' + dan(r.prej.glava) + '.' : 'Zdrži tudi, če bo nekoliko topleje od napovedi.');
    }
    var V = s.vzrok, sk = V.sonce + V.zrak + V.dez; if (sk > s.m0 * .05) { var q = [['topel in vlažen zrak', V.zrak], ['sonce', V.sonce], ['dež', V.dez]].sort(function (x, y) { return y[1] - x[1]; }).filter(function (x) { return x[1] / sk >= .02; }).map(function (x) { return x[0] + ' ' + Math.round(x[1] / sk * 100) + ' %'; }); o.opis.push('Kaj ga tali: ' + q.join(', ') + '.'); }
    return o;
  }
  /* karta in lestvica: koliko dni zdrži v vsakem kraju */
  function povsod(W, K, o) { return K.map(function (k, i) { var s = MO.stopi(W.kraj(i), { vis: o.vis, senca: o.senca, start: o.start, lat: k.lat, lon: k.lon, ob: k.ob }); return { k: k, g: s.glava, dni: ((s.glava || s.konec) - o.start) / DAN }; }); }
  function kraji(d) { return d.kraji.map(function (k, i) { return { i: i, ime: k[0], slug: goli(k[0]), lat: k[1], lon: k[2], preb: k[3], m: k[4], ob: k[5] }; }); }
  // gorske točke (brez prebivalcev) so na karti, v lestvici naselij pa jih ni
  var GORE = /^(Golte|Kanin|Kredarica|Krvavec|Menina planina|Pokljuka|Rogla|Velika planina|Vogel|Vršič|Črnivec)/;
  var BARVE = ['#c2410c', '#ea8a3a', '#f3c98b', '#b9d3f2', '#6fa3e6', '#2f63c4'], MEJE = [1, 2, 4, 7, 11];
  function barva(d) { var i = 0; while (i < 5 && d >= MEJE[i]) i++; return BARVE[i]; }
  function xy(lat, lon) { return [(lon - 13.33) * 640 / 3.3, (46.9 - lat) * 640 / 3.3 / Math.cos(46.1 * Math.PI / 180)]; }
  /* višina snežaka in temperatura do konca: SVG */
  function krivulja(s, start, W, H, t) {
    var P = s.pot, n = P.length, kon = P[n - 1].ms, v0 = visina(s.R0), x = function (ms) { return 30 + (ms - start) / (kon - start) * (W - 36); }, y = function (v) { return H - 26 - v / v0 * (H - 50); }, a = '', b = '', i, mn = 0, mx = 1;
    for (i = 0; i < n; i++) { mn = Math.min(mn, P[i].T); mx = Math.max(mx, P[i].T); } var z = function (T) { return H - 26 - (T - mn) / (mx - mn) * (H - 50); };
    for (i = 0; i < n; i += Math.max(1, Math.floor(n / 240))) { a += (i ? 'L' : 'M') + x(P[i].ms).toFixed(1) + ' ' + y(visina(P[i].R)).toFixed(1); b += (i ? 'L' : 'M') + x(P[i].ms).toFixed(1) + ' ' + z(P[i].T).toFixed(1); }
    var o = '<path class="sn-k-p" d="' + a + 'L' + x(kon) + ' ' + (H - 26) + 'L30 ' + (H - 26) + 'Z"/><path class="sn-k-c" d="' + a + '"/><path class="sn-k-0" d="M30 ' + z(0).toFixed(1) + 'H' + W + '"/><path class="sn-k-t2" d="' + b + '"/><text x="0" y="' + (z(0) + 4).toFixed(1) + '">0 °C</text>';
    var dd = Math.ceil((kon - start) / DAN / 6) || 1, m = start - (start + zamik(start) * URA) % DAN + DAN; for (i = 0; m < kon; m += DAN, i++) if (i % dd === 0 && x(m) < W - 34) o += '<path class="sn-k-m" d="M' + x(m).toFixed(1) + ' ' + (H - 26) + 'v5"/><text x="' + (x(m) + 3).toFixed(1) + '" y="' + (H - 8) + '">' + lok(m).getUTCDate() + '. ' + (lok(m).getUTCMonth() + 1) + '.</text>';
    if (s.glava) o += '<path class="sn-k-d" d="M' + x(s.glava).toFixed(1) + ' 16V' + (H - 26) + '"/><text class="sn-k-n" x="' + (x(s.glava) + (x(s.glava) > W * .6 ? -6 : 6)).toFixed(1) + '" y="14"' + (x(s.glava) > W * .6 ? ' text-anchor="end"' : '') + '>pade glava</text>';
    return o;
  }
  /* stanje prizora ob času ms (zvezno med urami) */
  function stanje(s, start, ms, lat, lon) {
    var P = s.pot, x = Math.max(0, (ms - start) / URA - 1), i = Math.min(P.length - 1, Math.floor(x)), j = Math.min(P.length - 1, i + 1), f = Math.min(1, x - i), a = P[i], b = P[j], z = { R: ms <= start ? s.R0 : a.R, m: 1, odeja: 30, luza: 0 };
    if (ms < start + URA) { b = a; a = { R: s.R0, m: 1, odeja: 30, luza: 0, T: b.T, obl: b.obl, dni: b.dni, v: b.v, dez: b.dez, sneg: b.sneg }; f = Math.max(0, (ms - start) / URA); }
    var q = function (k) { return a[k] + (b[k] - a[k]) * f; }, so = MO.sonce(ms, lat, lon), su = Math.max(.06, Math.sin(Math.max(1, so.v) * Math.PI / 180));
    return { R0: s.R0, R: a.R.map(function (r, n) { return r + (b.R[n] - r) * f; }), m: q('m'), T: q('T'), obl: q('obl'), dez: b.dez, sneg: b.sneg, kritje: Math.min(1, q('odeja') / 14), luza: .15 * Math.sqrt(Math.max(0, q('luza'))) * Math.min(1, Math.max(0, q('T') / 2)), dni: Math.min(1, Math.max((1 - Math.pow(q('obl'), 1.6)) * .95, q('dni') / 700)) + .05, sonce: so, t: (ms - start) / URA * .35 };
  }
  function kamera(as, ro, rp) { var p = Math.min(1, Math.max(0, (1.35 - as) / .55)); return { az: -7 + (ro || 0), p: Math.min(32, Math.max(1.5, 3.5 + (rp || 0))), d: 2.95 - .10 * p, fov: 35 + 4 * p, y: .43 + .05 * p }; }
  /* padavine: prosojna plast čez prizor, položaji so odvisni samo od časa (isti v videu) */
  function nk(i) { var v = Math.sin(i * 12.9898) * 43758.5453; return v - Math.floor(v); }
  function padavine(x, w, h, s, t) {
    x.clearRect(0, 0, w, h); var n = Math.min(260, Math.round(s.sneg * 170)), i, k = h / 700; x.fillStyle = 'rgba(255,255,255,.92)';
    for (i = 0; i < n; i++) { var a = nk(i + 1), g = nk(i + 301), v = .10 + .16 * nk(i + 601), y = ((g + t * v) % 1) * h, q = (a + .025 * Math.sin(t * 1.3 + i)) * w; x.beginPath(); x.arc(q, y, (1.1 + 2.6 * ((i * .317) % 1)) * k, 0, 7); x.globalAlpha = .45 + .5 * ((i * .211) % 1); x.fill(); }
    n = Math.min(220, Math.round(s.dez * 90)); x.globalAlpha = .42; x.strokeStyle = '#dbe7f7'; x.lineWidth = 1.2 * k; x.beginPath(); for (i = 0; i < n; i++) { var X = nk(i + 901) * w, Y = ((nk(i + 1201) + t * (1.1 + .5 * nk(i + 1501))) % 1) * h; x.moveTo(X, Y); x.lineTo(X - 2.5 * k, Y + 19 * k); } x.stroke(); x.globalAlpha = 1;
  }
  /* napis na sliki za deljenje (prizor je že na platnu) */
  function napisRazglednice(x, W, H, o) {                     // o: {ime, kraj, t: povej(), start, vis}
    var F = '"Space Grotesk",Inter,system-ui,sans-serif', I = 'Inter,system-ui,sans-serif', p = 72, g = x.createLinearGradient(0, 0, 0, H * .36), s, naj = function (b, m, t) { s = m; do { x.font = '700 ' + s + 'px ' + b; s -= 3; } while (x.measureText(t).width > W - 2 * p); };
    g.addColorStop(0, 'rgba(12,24,58,.86)'); g.addColorStop(.62, 'rgba(12,24,58,.52)'); g.addColorStop(1, 'rgba(12,24,58,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .36); g = x.createLinearGradient(0, H * .84, 0, H); g.addColorStop(0, 'rgba(12,24,58,0)'); g.addColorStop(1, 'rgba(12,24,58,.82)'); x.fillStyle = g; x.fillRect(0, H * .84, W, H * .16);
    x.textBaseline = 'alphabetic'; x.textAlign = 'left'; x.fillStyle = '#fff'; var a = (o.ime || 'Snežak') + ', ' + o.kraj; naj(F, 62, a); x.fillText(a, p, 118);
    x.fillStyle = '#ffd766'; naj(F, 118, o.t.velika); x.fillText(o.t.velika, p - 4, 246); x.fillStyle = '#eaf1fb'; x.font = '600 35px ' + I; x.fillText(o.t.kratko.indexOf('vsaj') === 0 ? 'bo po izračunu še stal' : 'bo po izračunu obdržal glavo', p, 306);
    x.fillStyle = '#eaf1fb'; x.font = '600 30px ' + I; x.fillText('Visok ' + st(o.vis) + ' m, postavljen ' + dan(o.start), p, H - 62); x.textAlign = 'right'; x.fillStyle = '#ffe08a'; x.fillText('meteorec.si/snezak', W - p, H - 62); x.textAlign = 'left';
  }
  var api = { zamik: zamik, lok: lok, dan: dan, doDne: doDne, goli: goli, st: st, dni: dni, pl: pl, visina: visina, povej: povej, povsod: povsod, kraji: kraji, GORE: GORE, BARVE: BARVE, MEJE: MEJE, barva: barva, xy: xy, krivulja: krivulja, stanje: stanje, kamera: kamera, padavine: padavine, napisRazglednice: napisRazglednice, MES: MES, DNEVI: DNEVI };
  if (typeof module !== 'undefined') { module.exports = api; return; }
  window.Snezak = api;

  var $ = function (id) { return document.getElementById(id); }, app = $('sn'); if (!app) return;
  if (/[?&]vdelava=1/.test(location.search)) document.documentElement.classList.add('sn-vdelava');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, ds = app.dataset, mob = Math.min(screen.width, screen.height) < 700, Q = new URLSearchParams(location.search);
  var W, K, Z, q, r, t, start, ms = 0, konec = 0, igra = false, vid = true, raf = 0, zadnji = 0, kak = mob ? .62 : .72, casi = [], ro = 0, rp = 0, vw = 0, vh = 0, ox = $('sn-ov').getContext('2d'), padla = false, zadnjiNapis = '';
  Promise.all([fetch(ds.kraji).then(function (r) { if (!r.ok) throw r.status; return r.json(); }), fetch(ds.vreme).then(function (r) { if (!r.ok) throw r.status; return r.arrayBuffer(); })]).then(function (a) {
    K = kraji(a[0]); W = MO.beri(a[1]); if (W.krajev !== K.length) throw new Error('kraji');
    if (W.konec - Date.now() < 3 * DAN) throw 'staro';
    try { Z = new window.SnezakPrizor.Prizor($('sn-gl')); } catch (e) { app.classList.add('brez3d'); if (window.console) console.warn(e); }
    var s = $('sn-kdaj'), z = Date.now(), h = ''; for (var i = 0; i < 8 && z + (i + 3) * DAN < W.konec; i++) h += '<option value="' + i + '">' + (i === 0 ? 'zdaj' : i === 1 ? 'jutri ob 12. uri' : DNEVI[lok(z + i * DAN).getUTCDay()] + ', ' + dan(z + i * DAN) + ', ob 12. uri') + '</option>'; s.innerHTML = h;
    var v = parseFloat(Q.get('visina')); if (v >= .4 && v <= 4) $('sn-vis').value = v; if (Q.get('lega') === 'senca') $('sn-senca').checked = true;
    $('sn-moja').hidden = !navigator.geolocation; q = najdi(Q.get('kraj')) || najdi(ds.kraj); if (Q.get('kraj')) $('sn-kraj').value = q.ime;
    velikost(); new ResizeObserver(velikost).observe($('sn-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('sn-oder'));
    app.classList.add('gotovo'); izracun(true); var d = lok(W.osvezeno); $('sn-osv').textContent = 'Napoved osvežena ' + dan(W.osvezeno) + ' ob ' + d.getUTCHours() + '.' + ('0' + d.getUTCMinutes()).slice(-2) + '.';
  }).catch(function (e) { app.classList.add('brez3d'); $('sn-say').textContent = e === 'staro' ? 'Svežo napoved za snežaka imamo od novembra do konca marca.' : 'Napovedi trenutno ni, zato izračuna ne moremo pokazati. Poskusite pozneje.'; if (window.console) console.warn(e); });
  function najdi(s) { s = goli(s || ''); if (!s || !K) return null; return K.filter(function (k) { return k.slug === s; })[0] || K.filter(function (k) { return k.slug.indexOf(s) === 0; }).sort(function (a, b) { return b.preb - a.preb; })[0] || null; }
  function izbor() { var n = +$('sn-kdaj').value, z = Date.now(); if (n) { var p = z + n * DAN; z = p - (p + zamik(p) * URA) % DAN + 12 * URA; } return { vis: +$('sn-vis').value, senca: $('sn-senca').checked, start: Math.floor(z / URA) * URA }; }
  var cakaKarta = 0;
  function izracun(predvajaj) {
    var o = izbor(); start = o.start; r = MO.razpon(W.kraj(q.i), { vis: o.vis, senca: o.senca, start: start, lat: q.lat, lon: q.lon, ob: q.ob }); t = povej(r, start, W.konec); konec = r.sred.pot[r.sred.pot.length - 1].ms;
    $('sn-vis-o').textContent = st(o.vis) + ' m'; $('sn-r-kraj').textContent = q.ime + ', ' + q.m + ' m'; $('sn-r-vel').textContent = t.velika; $('sn-r-pod').textContent = t.pod; $('sn-r-opis').innerHTML = t.opis.map(function (s) { return '<p>' + s + '</p>'; }).join(''); $('sn-r-kriv').innerHTML = krivulja(r.sred, start, 460, 190); $('sn-res').hidden = false;
    document.querySelectorAll('#sn-izbor button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.kraj === q.slug ? 'true' : 'false'); });
    var c = $('sn-cas'); c.max = Math.round((konec - start) / URA * 4); c.style.setProperty('--gl', r.sred.glava ? (r.sred.glava - start) / (konec - start) * 100 + '%' : '100%');
    ms = predvajaj === true ? start : Math.min(Math.max(ms, start), konec); padla = false; if (predvajaj === true) igra = !still; gumbi(); narisi(); kick(); clearTimeout(cakaKarta); cakaKarta = setTimeout(function () { karta(o); }, 160);
  }
  function karta(o) {
    var L = povsod(W, K, o), mx = (W.konec - start) / DAN; $('sn-tocke').innerHTML = L.slice().sort(function (a, b) { return (a.k === q) - (b.k === q); }).map(function (z) { var p = xy(z.k.lat, z.k.lon); return '<circle data-kraj="' + z.k.slug + '" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="' + (z.k === q ? 9 : 6.2) + '"' + (z.k === q ? ' class="moj"' : '') + ' fill="' + barva(z.dni) + '"><title>' + z.k.ime + ': ' + (z.g ? 'do ' + dan(z.g) : 'vsaj do ' + dan(W.konec)) + '</title></circle>'; }).join('');
    var N = L.filter(function (z) { return !GORE.test(z.k.ime); }).sort(function (a, b) { return b.dni - a.dni || b.k.m - a.k.m; }), v = function (z) { return '<tr><th><a href="?kraj=' + z.k.slug + '" data-kraj="' + z.k.slug + '">' + z.k.ime + '</a></th><td class="st">' + (z.dni >= mx - .05 ? 'več kot ' + Math.floor(mx) : st(z.dni)) + '</td><td class="st">' + (z.g ? lok(z.g).getUTCDate() + '. ' + (lok(z.g).getUTCMonth() + 1) + '.' : 'pozneje') + '</td></tr>'; };
    $('sn-naj').innerHTML = N.slice(0, 8).map(v).join(''); $('sn-najm').innerHTML = N.slice(-8).reverse().map(v).join(''); $('sn-karta-o').textContent = 'Snežak, visok ' + st(o.vis) + ' m, postavljen ' + dan(o.start) + (o.senca ? ', v senci' : ', na soncu');
  }
  /* ── potek ── */
  function velikost() { var b = $('sn-oder').getBoundingClientRect(); vw = Math.round(b.width); vh = Math.round(b.height); if (r) narisi(); }
  function kick() { if (!raf && igra && vid && !document.hidden && r) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function trajanje() { return Math.min(26, Math.max(12, 9 + (konec - start) / DAN * 1.15)); }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden || !igra) return; var d = zadnji ? Math.min(.12, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 14) { casi.sort(function (a, b) { return a - b; }); var m = casi[7]; if (m > 46 && kak > .3) kak *= .82; else if (m < 19 && kak < (mob ? .9 : 1)) kak *= 1.08; casi = []; } } zadnji = ts;
    ms += d * (konec - start) / trajanje() * (MO.sonce(ms, q.lat, q.lon).v > -5 ? .78 : 1.4);   // noč mine hitreje if (ms >= konec) { ms = konec; igra = false; gumbi(); } narisi(); if (igra) raf = requestAnimationFrame(okvir);
  }
  function narisi() {
    if (!r || !vw) return; var s = stanje(r.sred, start, ms, q.lat, q.lon), dp = Math.min(window.devicePixelRatio || 1, 2), f = igra ? dp * kak : Math.min(dp * 1.5, 2), mx = igra ? 1250 : 2000; f = Math.min(f, mx / Math.max(vw, vh));
    if (Z) Z.render(Object.assign(s, { kam: kamera(vw / vh, ro, rp), w: vw * f, h: vh * f })); var c = $('sn-ov'); if (c.width !== vw || c.height !== vh) { c.width = vw; c.height = vh; } padavine(ox, vw, vh, s, (ms - start) / (konec - start) * trajanje()); napisi(s);
  }
  function napisi(s) {
    var d = lok(ms), k = d.getUTCDate() + '|' + d.getUTCHours() + '|' + q.slug + start; var c = $('sn-cas'); c.value = Math.round((ms - start) / URA * 4); if (k === zadnjiNapis) return; zadnjiNapis = k;
    var v = visina(s.R), n = Math.floor((ms - start) / DAN) + 1; $('sn-dat').textContent = d.getUTCDate() + '. ' + MES[d.getUTCMonth()]; $('sn-stanje').textContent = d.getUTCHours() + '. ura, ' + n + '. dan'; $('sn-n').textContent = v > .03 ? st(v, 2) + ' m' : '0 m'; $('sn-n-k').textContent = v > .03 ? 'ostalo je ' + Math.max(1, Math.round(s.m * 100)) + ' % snega' : 'snežaka ni več';
    $('sn-vr').textContent = (s.sneg > .05 ? 'sneg, ' : s.dez > .1 ? 'dež, ' : s.obl > .75 ? 'oblačno, ' : s.obl > .35 ? 'delno oblačno, ' : 'jasno, ') + st(s.T, 0).replace('-0', '0').replace('-', '−') + ' °C'; c.setAttribute('aria-valuetext', $('sn-dat').textContent + ', ' + $('sn-stanje').textContent);
    var g = r.sred.glava && ms >= r.sred.glava; if (g && !padla && igra) { var e = $('sn-dog'); e.textContent = 'Glava je padla.'; e.classList.add('on'); setTimeout(function () { e.classList.remove('on'); }, 1900); } padla = !!g;
  }
  function gumbi() { $('sn-play').innerHTML = igra ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Predvajaj</span>'; }
  $('sn-play').onclick = function () { if (igra) igra = false; else { if (ms >= konec - URA) ms = start; igra = true; } gumbi(); if (igra) kick(); else narisi(); };
  $('sn-cas').oninput = function () { igra = false; ms = start + this.value * URA / 4; gumbi(); narisi(); };
  if (!$('sn-oder').requestFullscreen) $('sn-cel').hidden = true;
  $('sn-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('sn-oder').requestFullscreen(); };
  document.addEventListener('visibilitychange', kick);
  (function () { var c = $('sn-ov'), p = null, z = 0; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; ro = p[2] - (e.clientX - p[0]) * .3; if (e.pointerType === 'mouse') rp = p[3] + (e.clientY - p[1]) * .08; if (!igra && !z) z = requestAnimationFrame(function () { z = 0; narisi(); }); }); c.addEventListener('pointerup', function () { p = null; }); c.addEventListener('pointercancel', function () { p = null; }); })();
  /* glasba: naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('sn-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('sn-zvok').onclick = zvok; else $('sn-zvok').hidden = true;
  document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  /* ── vnosi ── */
  function izberi(k, drsi) { q = k; $('sn-kraj').value = k.ime; $('sn-say').textContent = ''; izracun(true); if (drsi) $('sn-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); }
  $('sn-kraj').oninput = function () { var s = goli(this.value); $('sn-list').innerHTML = !s || !K ? '' : K.filter(function (k) { return ('-' + k.slug).indexOf('-' + s) >= 0; }).sort(function (a, b) { return b.preb - a.preb; }).slice(0, 12).map(function (k) { return '<option value="' + k.ime + '">'; }).join(''); };
  $('sn-kraj').onfocus = function () { this.select(); };
  $('sn-kraj').onchange = function () { if (!K || !this.value.trim()) return; var k = najdi(this.value); if (!k) { $('sn-say').textContent = 'Tega kraja nimamo. Vpišite bližnji večji kraj ali uporabite svojo lokacijo.'; return; } if (k !== q) izberi(k); };
  $('sn-form').onsubmit = function (e) { e.preventDefault(); $('sn-kraj').onchange(); $('sn-kraj').blur(); };
  $('sn-vis').oninput = function () { if (r) izracun(false); }; $('sn-kdaj').onchange = function () { izracun(true); }; $('sn-senca').onchange = $('sn-sonce').onchange = function () { izracun(true); };
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-kraj]'); if (!a || a === app || !K) return; var k = najdi(a.dataset.kraj); if (!k) return; e.preventDefault(); izberi(k, !a.closest('#sn-izbor')); });
  $('sn-moja').onclick = function () { $('sn-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { var la = p.coords.latitude, lo = p.coords.longitude, b = null, m = 1e9; K.forEach(function (k) { var d = Math.hypot((k.lat - la) * 111, (k.lon - lo) * 77); if (d < m && !GORE.test(k.ime)) { m = d; b = k; } }); if (m > 25) { $('sn-say').textContent = 'Lokacija je zunaj Slovenije, zato napovedi zanjo ni.'; return; } izberi(b); $('sn-say').textContent = 'Najbližji kraj z napovedjo je ' + b.ime + '.'; }, function () { $('sn-say').textContent = 'Lokacije ni bilo mogoče prebrati. Kraj lahko vpišete.'; }, { timeout: 12000, maximumAge: 6e5 }); };
  function ime() { return $('sn-ime').value.trim().slice(0, 24); }
  $('sn-deli').onclick = function () { var o = izbor(), u = location.origin + location.pathname + '?kraj=' + q.slug + '&visina=' + o.vis + (o.senca ? '&lega=senca' : ''), b = (ime() || 'Snežak') + ', ' + q.ime + ': ' + (t.kratko.indexOf('vsaj') === 0 ? 'stal bo ' + t.kratko : t.velika.indexOf('Še') === 0 ? 'glava pade še danes' : 'glavo bo obdržal ' + t.kratko) + '. Koliko časa bi stal vaš?'; if (navigator.share) navigator.share({ title: 'Koliko časa bo stal vaš snežak?', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('sn-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('sn-say').textContent = u; }); };
  function razglednica(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'), o = izbor(); c.width = w; c.height = h; if (Z) { var s = stanje(r.sred, start, start + 2 * URA, q.lat, q.lon); s.sonce = { v: 15, az: 196 }; s.obl = .12; s.dni = 1; s.R = r.sred.R0; s.kritje = 1; s.luza = 0; var k = kamera(w / h); k.d = 3.05; k.y = .70; Z.render(Object.assign(s, { kam: k, w: w * 1.6, h: h * 1.6 })); x.imageSmoothingQuality = 'high'; x.drawImage(Z.platno, 0, 0, w, h); narisi(); } else { x.fillStyle = '#3c6ea8'; x.fillRect(0, 0, w, h); } napisRazglednice(x, w, h, { ime: ime(), kraj: q.ime, t: t, start: start, vis: o.vis }); return c; }
  $('sn-shrani').onclick = function () { razglednica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'snezak-' + q.slug + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  api.razglednica = razglednica;
})();
