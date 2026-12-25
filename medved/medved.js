/* /medved/ — Medved na svečnico: ali bi medved 2. februarja v vašem kraju videl svojo senco. Vsa leta od 1950 (leta.json, izračun ERA5) in napoved (/snezak/vreme.bin, dnevno).
   Čiste funkcije so v window.Medved (test: tools/test_medved.mjs), prizor in karta sta v prizor.js. */
(function () {
  'use strict';
  var DAN = 864e5, URA = 36e5, LETOS = 2027, SENCA = 4.5;                       // SENCA: vsaj toliko ur sonca = medved vidi senco
  var MES = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function ss(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function svecnica(y) { return Date.UTC(y, 1, 2); }
  function datum(ms) { var d = new Date(ms); return d.getUTCDate() + '. ' + MES[d.getUTCMonth()]; }
  function senca(h) { return h >= SENCA; }
  function ur(h) { var v = Math.round(h * 2) / 2; return v < .5 ? 'brez sonca' : String(v).replace('.', ',') + ' ' + (v % 1 ? 'ure' : v === 1 ? 'uro' : v === 2 ? 'uri' : v < 5 ? 'ure' : 'ur') + ' sonca'; }
  /* leto v kraju: h = ure sonca, a = odstopanje naslednjih 40 dni od sosednjih let (°C), hladno = zima je še trajala */
  function leto(D, k, l) { var i = l - D.od, q = D.kraji[k], h = (q[5].charCodeAt(i) - 48) / 2, a = (q[6].charCodeAt(i) - 300) / 10; return { leto: l, h: h, senca: senca(h), a: a, hladno: a < 0 }; }
  function polje(D, l) { return D.kraji.map(function (_, k) { return leto(D, k, l).h; }); }
  function delez(H) { return Math.round(100 * H.filter(senca).length / H.length); }
  /* izročili: 'brlog' (Mengeš, Bela krajina): senca → nazaj v brlog, zime še ne bo konec; 'zunaj' (Koroška): sonce → ostane zunaj */
  function vBrlog(s, izr) { return izr === 'zunaj' ? !s : s; }
  function povzetek(D, k) { var r = { let: 0, senc: 0, prav: 0, zadnja: null }; for (var l = D.od; l <= D.do; l++) { var z = leto(D, k, l); r.let++; if (z.senca) { r.senc++; r.zadnja = l; } if (z.senca === z.hladno) r.prav++; } r.pravZunaj = r.let - r.prav; return r; }
  /* Slovenija kot celota: senca v vsaj polovici krajev, izid po povprečju vseh krajev */
  function drzava(D) { var L = []; for (var l = D.od; l <= D.do; l++) { var s = 0, a = 0; D.kraji.forEach(function (_, k) { var z = leto(D, k, l); s += z.senca; a += z.a; }); s = s / D.kraji.length; a /= D.kraji.length; L.push({ leto: l, delez: Math.round(s * 100), senca: s >= .5, a: a, hladno: a < 0 }); } return L; }
  /* napoved iz vreme.bin (model.js: beri): ure sonca, dež in sneg na dan danMs (polnoč UTC); null, če dan ni cel. Kot v /vincenc/: sonce sije, ko je neposredno sevanje nad 120 W/m². */
  function napoved(w, danMs, lat, lon, sonce) {
    var h = 0, n = 0, sn = 0, de = 0; for (var i = 0; i < w.T.length; i++) { var a = w.t0 + i * w.dt * URA; if (a < danMs - URA || a >= danMs + 23 * URA) continue; n++; sn += w.sneg[i]; de += w.dez[i]; var v = 0; for (var q = 0; q < 6; q++) if (sonce(a + (q + .5) * w.dt * URA / 6, lat, lon).v > 2) v++; if (v) h += w.dt * v / 6 * Math.min(1, w.dni[i] / (v / 6) / 420); }
    return n * w.dt >= 21 ? { h: h, sneg: sn, dez: de } : null;
  }
  function videz(h) { return .02 + .96 * ss(1.2, 6.8, h); }                     // delež sončne slike v prizoru
  function najdi(D, s) { s = goli(s || ''); if (!s) return -1; var p = -1; for (var i = 0; i < D.kraji.length; i++) { var g = goli(D.kraji[i][0]); if (g === s) return i; if (p < 0 && g.indexOf(s) === 0) p = i; } return p; }
  function najblizji(D, lat, lon) { var b = -1, m = 1e9; D.kraji.forEach(function (k, i) { var x = (k[2] - lon) * 77.2, y = (k[1] - lat) * 111.3, d = x * x + y * y; if (d < m) { m = d; b = i; } }); return { i: b, km: Math.sqrt(m) }; }
  /* potek prizora: sekunde od začetka -> {f: 'spi'|'izhod'|'mir'|'umik'|'prazen', t: čas v posnetku} */
  var IZHOD = 4, ODLOCI = 9.5, UMIK = 4;
  function potek(T, brlog) { return T < 0 ? { f: 'spi', t: 0 } : T < IZHOD ? { f: 'izhod', t: T } : !brlog || T < ODLOCI ? { f: 'mir', t: (T - IZHOD) % 2 } : T < ODLOCI + UMIK ? { f: 'umik', t: T - ODLOCI } : { f: 'prazen', t: 0 }; }
  function skrci(x, t, font, px, w) { x.font = font.replace('$', px); while (x.measureText(t).width > w && px > 10) { px *= .95; x.font = font.replace('$', px); } return px; }
  function napisi(D, k, o) { var p = povzetek(D, k); return { kraj: D.kraji[k][0], vel: o && o.napoved ? (o.senca ? 'Medved bo videl senco' : 'Medved sence ne bo videl') : p.senc + '\u2011krat je videl svojo senco', pod: o && o.napoved ? 'Napoved za svečnico, 2. februarja ' + LETOS : 'na ' + p.let + ' svečnic od leta ' + D.od, klic: 'Kaj pa pri vas? meteorec.si/medved', vir: 'Senca: vsaj 4,5 ure sonca. Izračun, ne meritev.' }; }
  function napisSlike(x, W, H, o) {
    var m = W / 1080, F = '700 $px "Space Grotesk",Inter,system-ui,sans-serif', I = '600 $px Inter,system-ui,sans-serif', l = 60 * m, w = W - 120 * m, g = x.createLinearGradient(0, 0, 0, H * .34); g.addColorStop(0, 'rgba(10,28,64,.84)'); g.addColorStop(.55, 'rgba(10,28,64,.52)'); g.addColorStop(1, 'rgba(10,28,64,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .34);
    x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff'; skrci(x, o.kraj, F, 118 * m, w); x.fillText(o.kraj, l - 4 * m, 142 * m); x.fillStyle = '#ffd766'; skrci(x, o.vel, F, 66 * m, w); x.fillText(o.vel, l - 2 * m, 228 * m); x.fillStyle = '#fff'; skrci(x, o.pod, I, 38 * m, w); x.fillText(o.pod, l, 288 * m);
    x.fillStyle = '#10264a'; skrci(x, o.klic, I, 40 * m, w); x.fillText(o.klic, l, H - 84 * m); x.font = '500 ' + 24 * m + 'px Inter,system-ui,sans-serif'; x.fillText(o.vir, l, H - 40 * m);
  }
  var api = { SENCA: SENCA, LETOS: LETOS, IZHOD: IZHOD, ODLOCI: ODLOCI, UMIK: UMIK, svecnica: svecnica, datum: datum, senca: senca, ur: ur, leto: leto, polje: polje, delez: delez, vBrlog: vBrlog, povzetek: povzetek, drzava: drzava, napoved: napoved, videz: videz, najdi: najdi, najblizji: najblizji, potek: potek, napisi: napisi, napisSlike: napisSlike, goli: goli, ss: ss, cl: cl };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Medved = api;

  var app = document.getElementById('md'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches;
  if (par.get('vdelava')) document.documentElement.classList.add('md-vdelava');
  var D = null, W = null, Z = null, M = null, POV = null, moj = -1, nacin = { v: 'leto', l: 2026 }, H = null, vre = null, izr = par.get('izrocilo') === 'koroska' ? 'zunaj' : 'brlog', T = -1, Tz = 0, so = .5, raf = 0, zad = 0, vid = true, faza = 'spi', vir = null, prejMix = 0, slicice = {};
  var now = function () { var c = par.get('cas'); return c ? Date.parse(c) : Date.now(); };                                        // ?cas= je za preizkus in posnetke
  var im = function (u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { no(new Error(u)); }; i.src = u; }); };
  function danMs() { return Math.floor((now() + URA) / DAN) * DAN; }
  function napovedi(ms) { if (!W || !window.SnezakModel || now() - W.osvezeno > 3 * DAN) return null; var r = D.kraji.map(function (k, i) { return napoved(W.kraj(i), ms, k[1], k[2], window.SnezakModel.sonce); }); return r[0] ? r : null; }
  /* ── posnetki medveda: izhod, mirovanje (zanka), umik; zgoraj je sončna, spodaj oblačna slika ── */
  var V = {}, naslednji = null;
  ['izhod', 'mir', 'umik'].forEach(function (n) { var v = document.createElement('video'); v.muted = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.preload = 'none'; v.loop = n === 'mir'; v.dataset.src = ds['v' + n]; V[n] = v; });
  function nalozi() { Object.keys(V).forEach(function (n) { var v = V[n]; if (!v.src) { v.preload = 'auto'; v.src = v.dataset.src; v.load(); } }); }
  function pozeni() {
    T = 0; Tz = 0; faza = 'izhod'; nalozi(); stanje(); if (still) { mirno(); return; }
    var v = V.izhod; v.currentTime = 0; var p = v.play(); if (p) p.catch(function () { mirno(); }); V.mir.pause(); V.umik.pause(); kick();
  }
  /* brez predvajanja (varčni način, manj gibanja): takoj pokaže medveda pred brlogom ali prazen brlog */
  function mirno() { faza = 'slika'; T = 99; stanje(); if (Z && slicice.medo) { Z.slicica(slicice.medo); vir = 'slika'; } narisi(); }
  function menjaj(n) { var v = V[n]; v.currentTime = 0; var p = v.play(); if (p) p.catch(function () { }); naslednji = { n: n, t: 0 }; }
  function tik(d) {
    T += d; Tz += d; var c = V.izhod, b = vBrlog(jeSenca(), izr);
    if (faza === 'izhod' && (c.ended || (c.duration && c.currentTime > c.duration - .03))) { faza = 'mir'; menjaj('mir'); T = IZHOD; stanje(); }
    else if (faza === 'mir' && b && T > ODLOCI) { faza = 'umik'; menjaj('umik'); T = ODLOCI; stanje(); }
    else if (faza === 'umik' && V.umik.ended) { faza = 'prazen'; stanje(); }
    if (naslednji) { naslednji.t += d; if (naslednji.t > .34 && V[naslednji.n].readyState >= 2) { vir = naslednji.n; prejMix = 0; naslednji = null; } }
  }
  function slika() {
    if (!Z || vir === 'slika') return; var a = faza === 'izhod' ? V.izhod : vir && V[vir], b = naslednji && V[naslednji.n]; if (faza === 'izhod') vir = 'izhod';
    if (a && a.readyState >= 2) { Z.slicica(a); Z.ima = true; } if (b && b.readyState >= 2) { Z.slicica(null, b); prejMix = ss(.02, .32, naslednji.t); } else if (!b) prejMix = 0;
  }
  function jeSenca() { return vre ? senca(vre.h) : true; }
  /* ── kaj kaže stran: leto, danes ali letošnja svečnica; kraj ali vsa Slovenija ── */
  function nastavi(n, tiho) {
    var ms = n.v === 'danes' ? danMs() : svecnica(n.l), q = n.v === 'leto' && n.l <= D.do ? null : napovedi(ms); if (n.v !== 'leto' && !q) return nastavi({ v: 'leto', l: D.do }, tiho); if (n.v === 'leto' && n.l > D.do && !q) return nastavi({ v: 'leto', l: D.do }, tiho);
    nacin = n; H = q ? q.map(function (o) { return o.h; }) : polje(D, n.l); nacin.q = q; izberiVreme(); if (n.v === 'leto') $('md-cas').value = n.l; if (M) { M.nastavi(H.map(function (h) { return ss(SENCA - 1.6, SENCA + 1.6, h) > .5 ? 1 : 0; })); karta(); }
    ['danes', 'letos'].forEach(function (g) { $('md-' + g).setAttribute('aria-pressed', g === 'danes' ? n.v === 'danes' : n.v === 'leto' && n.l === LETOS); }); app.classList.toggle('brez-leta', n.v !== 'leto'); var c = $('md-cas'); c.style.setProperty('--p', (c.value - c.min) / (c.max - c.min) * 100 + '%'); stanje(); izpis(); if (!tiho) ponovi();
  }
  function izberiVreme() { var q = nacin.q; if (moj >= 0) vre = q ? q[moj] : { h: H[moj], sneg: 0 }; else { var s = H.slice().sort(function (a, b) { return a - b; }), h = s[s.length >> 1]; vre = { h: h, sneg: q ? q.map(function (o) { return o.sneg; }).sort(function (a, b) { return a - b; })[q.length >> 1] : 0 }; } }
  var pz = 0; function ponovi() { clearTimeout(pz); if (T >= 0 && faza !== 'izhod' && faza !== 'umik' && faza !== 'prazen' && faza !== 'slika') { T = Math.min(T, IZHOD + .5); stanje(); dejanje(); return; } pz = setTimeout(pozeni, 160); }
  function kdaj() { return nacin.v === 'danes' ? 'Danes, ' + datum(danMs()) : nacin.l > D.do ? 'Svečnica ' + nacin.l + ', napoved' : 'Svečnica ' + nacin.l; }
  function stanje() {
    if (!D || !vre) return; var s = jeSenca(), b = vBrlog(s, izr), p = delez(H), kje = moj >= 0 ? D.kraji[moj][0] : 'Slovenija', bo = nacin.v === 'leto' && nacin.l > D.do;
    $('md-kje').textContent = kje; $('md-kdaj').textContent = kdaj(); $('md-n').textContent = p + ' %'; $('md-n-k').textContent = 'krajev s senco';
    var a = faza === 'spi' ? 'Medved še spi.' : faza === 'izhod' ? 'Medved se je zbudil. Bo videl svojo senco?' : (s ? 'Svojo senco ' + (bo ? 'bo videl' : 'vidi') : 'Sence ' + (bo ? 'ne bo' : 'ni')) + (moj < 0 ? ' v ' + (s ? p : 100 - p) + ' % krajev' : '') + '. ' + (b ? 'Nazaj v brlog, zime še ne bo konec.' : 'Ostane zunaj, zime bo kmalu konec.');
    $('md-izid').textContent = a; app.classList.toggle('sonce', s); $('md-play').lastElementChild.textContent = faza === 'spi' ? 'Zbudi medveda' : 'Še enkrat';
  }
  function izpis() {
    var r = $('md-res'); $('md-slo').hidden = moj < 0; if (moj < 0) { r.hidden = true; return; } r.hidden = false; var k = D.kraji[moj], p = povzetek(D, moj), h = [], q, L = napovedi(svecnica(LETOS)), d = napovedi(danMs());
    $('md-r-kraj').textContent = k[0]; $('md-r-vel').textContent = p.senc + '\u2011krat je videl svojo senco'; $('md-r-pod').textContent = 'na ' + p.let + ' svečnic od leta ' + D.od;
    if (L && svecnica(LETOS) + DAN > now()) h.push('<b>' + (senca(L[moj].h) ? 'Napoved za 2. februar: senco bo videl' : 'Napoved za 2. februar: sence ne bo') + '</b> (' + ur(L[moj].h) + ').'); else if (d) h.push('<b>' + (senca(d[moj].h) ? 'Danes bi jo videl' : 'Danes je ne bi videl') + '</b> (' + ur(d[moj].h) + ').');
    if (nacin.v === 'leto' && nacin.l <= D.do) { q = leto(D, moj, nacin.l); h.push('Leta ' + nacin.l + ': ' + ur(q.h) + (q.senca ? ', senca je bila.' : ', sence ni bilo.') + ' Naslednjih 40 dni je bilo ' + (Math.abs(q.a) < .3 ? 'približno enako toplih kot v sosednjih letih.' : Math.abs(q.a).toFixed(1).replace('.', ',') + ' °C ' + (q.a < 0 ? 'hladnejših' : 'toplejših') + ' kot v sosednjih letih.')); }
    h.push('Če bi medved po senci napovedal, da zime še ne bo konec, bi imel tu prav <b>' + p.prav + '\u2011krat</b>. Po koroški različici bi imel prav ' + p.pravZunaj + '\u2011krat.'); $('md-r-opis').innerHTML = h.map(function (t) { return '<p>' + t + '</p>'; }).join('');
    var tr = ''; for (var l = D.od; l <= D.do; l++) { q = leto(D, moj, l); tr += '<button type="button" tabindex="-1" data-leto="' + l + '" class="' + (q.senca ? 's' : '') + (nacin.v === 'leto' && nacin.l === l ? ' on' : '') + '" title="' + l + ': ' + ur(q.h) + '"></button>'; } $('md-trak').innerHTML = tr;
  }
  /* ── izris ── */
  function cilj() { return vre ? videz(vre.h) : .5; }
  function narisi() {
    if (!Z) return; var b = $('md-oder').getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2), w = Math.round(b.width * d), h = Math.round(b.height * d), f = Math.min(1, 1700 / Math.max(w, h)); if (!w) return; if (still) so = cilj();
    var sm = faza === 'slika' ? !vBrlog(jeSenca(), izr) || T < 100 : faza !== 'spi' && faza !== 'prazen'; slika(); Z.render({ w: Math.round(w * f), h: Math.round(h * f), t: Tz + 40, sonce: so, medved: sm && (Z.ima || vir === 'slika') ? 1 : 0, mix: prejMix, sneg: vre && vre.sneg > .3 ? Math.min(1, .35 + vre.sneg / 8) : 0, sapa: faza === 'mir' || faza === 'slika' ? ss(0, 1, T - IZHOD) : 0, pr: still ? .5 : ss(0, 7, T) });
  }
  function karta() { if (!M || !M.z) return; var b = $('md-karta').getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2); if (b.width) M.render({ w: Math.round(b.width * d), h: Math.round(b.height * d), k: d, moj: moj }); }
  function kick() { if (!raf && vid && !document.hidden && Z && !still) { zad = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) { raf = 0; if (!vid || document.hidden) return; var d = zad ? Math.min(.1, (ts - zad) / 1000) : .016; zad = ts; if (T >= 0 && faza !== 'slika') tik(d); else Tz += d; so += (cilj() - so) * Math.min(1, d * 2.6); narisi(); raf = requestAnimationFrame(okvir); }
  function dejanje() { if (still) narisi(); else kick(); }

  Promise.all([fetch(ds.leta).then(function (r) { return r.json(); }), fetch(ds.vreme).then(function (r) { return r.ok ? r.arrayBuffer() : null; }).then(function (b) { return b && window.SnezakModel ? window.SnezakModel.beri(b) : null; }).catch(function () { return null; })]).then(function (a) {
    D = a[0]; W = a[1]; $('md-kraji').innerHTML = D.kraji.map(function (k) { return '<option value="' + k[0] + '">'; }).join(''); var L = napovedi(svecnica(LETOS)), d = napovedi(danMs()); $('md-danes').hidden = !d; $('md-letos').hidden = !L; $('md-cas').max = L ? LETOS : D.do; $('md-meja').textContent = L ? LETOS : D.do;
    var k = najdi(D, par.get('kraj')), l = +par.get('leto'); if (k >= 0) { moj = k; $('md-kraj').value = D.kraji[k][0]; } nastavi(l >= D.od && l <= +$('md-cas').max ? { v: 'leto', l: l } : L && svecnica(LETOS) + DAN > now() ? { v: 'leto', l: LETOS } : d ? { v: 'danes' } : { v: 'leto', l: D.do }, true); so = cilj();
    var m = mob ? '-m' : ''; return Promise.all([im(ds.sonce.replace('$', m)), im(ds.oblak.replace('$', m)), im(ds.medo)]);
  }).then(function (i) {
    slicice.medo = i[2]; Z = new window.MedvedPrizor.Prizor($('md-gl'), { sonce: i[0], oblak: i[1] }); app.classList.add('gotovo'); new ResizeObserver(function () { narisi(); }).observe($('md-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; var z = V[faza]; if (z && z.src) { if (vid) { var p = z.play(); if (p) p.catch(function () { }); } else z.pause(); } kick(); }).observe($('md-oder'));
    narisi(); if (still) mirno(); else setTimeout(function () { if (T < 0) pozeni(); }, 900); kick(); return nalozKarto();
  }).catch(function (e) { if (window.console) console.warn(e); app.classList.add('brez3d', 'gotovo'); if (!D) $('md-say').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.'; });
  function nalozKarto() {
    return new Promise(function (ok) { if (!window.IntersectionObserver) return ok(); var o = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { o.disconnect(); ok(); } }, { rootMargin: '900px' }); o.observe($('md-karta')); }).then(function () { return Promise.all([ds.relief, ds.visine, ds.barva, ds.ikonaSenca, ds.ikonaBrez].map(im)); })
      .then(function (q) { M = new window.MedvedPrizor.Karta($('md-k-gl'), $('md-k-ov'), D.kraji, { relief: q[0], visine: q[1], barva: q[2], sonceIkona: q[3], oblakIkona: q[4] }); M.nastavi(H.map(function (h) { return senca(h) ? 1 : 0; })); (document.fonts ? document.fonts.load('600 12px Inter', 'Čž') : Promise.resolve()).then(karta); karta(); app.classList.add('karta'); new ResizeObserver(karta).observe($('md-karta')); }).catch(function (e) { if (window.console) console.warn(e); $('md-karta').hidden = true; });
  }
  /* ── gumbi ── */
  $('md-play').onclick = function () { if (D) pozeni(); }; $('md-cas').oninput = function () { if (D) nastavi({ v: 'leto', l: +this.value }); }; $('md-danes').onclick = function () { if (D) nastavi({ v: 'danes' }); }; $('md-letos').onclick = function () { if (D) nastavi({ v: 'leto', l: LETOS }); };
  function izrocilo(i) { izr = i; ['brlog', 'zunaj'].forEach(function (g) { $('md-i-' + g).setAttribute('aria-pressed', g === i); }); } izrocilo(izr); ['brlog', 'zunaj'].forEach(function (g) { $('md-i-' + g).onclick = function () { izrocilo(g); if (D) { stanje(); if (faza === 'slika') narisi(); else ponovi(); } }; });
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-leto]'); if (!a || !D) return; e.preventDefault(); nastavi({ v: 'leto', l: +a.dataset.leto }); if (!a.closest('#md-trak')) $('md-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  if (!$('md-oder').requestFullscreen) $('md-cel').hidden = true; $('md-cel').onclick = function () { if (document.fullscreenElement) document.exitFullscreen(); else $('md-oder').requestFullscreen(); };
  document.addEventListener('visibilitychange', function () { var z = V[faza]; if (z && z.src) { if (document.hidden) z.pause(); else { var p = z.play(); if (p) p.catch(function () { }); } } kick(); });
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('md-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('md-zvok').onclick = zvok; else $('md-zvok').hidden = true; document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  function izberi(k) { moj = k; $('md-kraj').value = k < 0 ? '' : D.kraji[k][0]; $('md-say').textContent = ''; izberiVreme(); stanje(); izpis(); karta(); ponovi(); }
  $('md-slo').onclick = function () { izberi(-1); }; $('md-form').onsubmit = function (e) { e.preventDefault(); if (!D) return; var k = najdi(D, $('md-kraj').value); if (k < 0) { $('md-say').textContent = 'Tega kraja ni med ' + D.kraji.length + ' kraji. Izberite najbližji večji kraj.'; return; } $('md-kraj').blur(); izberi(k); };
  if (!navigator.geolocation) $('md-moja').hidden = true; $('md-moja').onclick = function () { $('md-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { var n = najblizji(D, p.coords.latitude, p.coords.longitude); if (n.km > 25) { $('md-say').textContent = 'Videti je, da ste zunaj Slovenije. Kraj vpišite.'; return; } izberi(n.i); }, function () { $('md-say').textContent = 'Lokacije ni mogoče dobiti. Kraj vpišite.'; }, { timeout: 9000 }); };
  $('md-karta').onclick = function (e) { if (!M) return; var b = this.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height, m = 46 / b.width, i = -1; m *= m; D.kraji.forEach(function (_, j) { var p = M.xy(j), d = Math.pow(p[0] - x, 2) + Math.pow((p[1] - y) * b.height / b.width, 2); if (d < m) { m = d; i = j; } }); if (i >= 0) izberi(i); };
  function delna() { var L = napovedi(svecnica(LETOS)); return L && svecnica(LETOS) + DAN > now() ? { napoved: true, senca: senca(L[moj].h) } : null; }
  $('md-deli').onclick = function () { var n = napisi(D, moj, delna()), u = location.origin + location.pathname + '?kraj=' + goli(D.kraji[moj][0]), b = n.kraj + ': ' + n.vel.charAt(0).toLowerCase() + n.vel.slice(1) + ' (' + n.pod.charAt(0).toLowerCase() + n.pod.slice(1) + '). Kaj pa pri vas?'; if (navigator.share) navigator.share({ title: 'Medved na svečnico', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('md-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('md-say').textContent = u; }); };
  function kartica(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'), o = delna(); c.width = w; c.height = h; if (Z) { Z.slicica(slicice.medo); Z.render({ w: w, h: h, t: 41.2, sonce: o && !o.senca ? .02 : .98, medved: 1, sapa: 1, pr: .3 }); x.drawImage(Z.o.cv, 0, 0); if (vir === 'slika' || still) narisi(); } else { x.fillStyle = '#9db8dc'; x.fillRect(0, 0, w, h); } napisSlike(x, w, h, napisi(D, moj, o)); return c; }
  $('md-shrani').onclick = function () { kartica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'medved-' + goli(D.kraji[moj][0]) + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  api.kartica = kartica; api.faza = function () { return faza; };
})();
