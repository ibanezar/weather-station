/* /rojstnodnevno-vreme/ -- stran: vreme na dan rojstva in na vse rojstne dneve od 1950 za 292 krajev. Čiste funkcije so v window.Rojstni (test: tools/test_rojstni.mjs).
   Vpisani datum ostane v brskalniku: ne gre ne v naslov strani ne v analitiko. */
(function () {
  'use strict';
  var DAN = 864e5, PRVI = Date.UTC(1950, 0, 1), RAD = Math.PI / 180;
  var MES = ['januar', 'februar', 'marec', 'april', 'maj', 'junij', 'julij', 'avgust', 'september', 'oktober', 'november', 'december'], MESR = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];
  var DVT = ['nedelja', 'ponedeljek', 'torek', 'sreda', 'četrtek', 'petek', 'sobota'], DELI = ['ponoči', 'dopoldne', 'popoldne', 'zvečer'];
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function st(v, n) { return v.toFixed(n || 0).replace('.', ',').replace('-', '−').replace(/^−0$/, '0'); }
  function sklon(n, a) { var k = n % 100; return n + ' ' + (k === 1 ? a[0] : k === 2 ? a[1] : k === 3 || k === 4 ? a[2] : a[3]); }        // [ednina, dvojina, 3-4, 5+]
  function validDate(m, d) { return m >= 1 && m <= 12 && d >= 1 && d <= [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]; }
  function obstaja(y, m, d) { return validDate(m, d) && new Date(Date.UTC(y, m - 1, d)).getUTCMonth() === m - 1; }
  function datum(y, m, d) { return d + '. ' + MESR[m - 1] + ' ' + y; }
  function dvt(y, m, d) { return DVT[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; }
  /* ── zapis: v = celica ERA5 (padavine, sonce, sunek, štirje deli dneva, osnovna najnižja in najvišja), t = kraj (razlika najnižje in najvišje do osnove, nov sneg, razred odeje, deli dneva s snegom); glej tools/rojstni_podatki.py ── */
  function odpri(v, t) { var n = t.length / 5; if (n !== Math.floor(n) || v.length !== n * 9) throw new Error('zapis');
    var a = new Float32Array(n), b = new Float32Array(n); for (var i = 0; i < n; i++) { a[i] = t[i] === 255 ? NaN : (v[7 * n + i] + t[i] - 127) / 2 - 45; b[i] = t[n + i] === 255 ? NaN : (v[8 * n + i] + t[n + i] - 127) / 2 - 45; } return { n: n, v: v, t: t, tn: a, tx: b }; }
  var ODEJA = [0, 1, 3, 7, 14, 30];
  function dan(D, y, m, d) {
    if (!obstaja(y, m, d)) return null; var i = Math.round((Date.UTC(y, m - 1, d) - PRVI) / DAN), n = D.n; if (i < 0 || i >= n || isNaN(D.tn[i] + D.tx[i]) || D.v[i] === 255) return null;
    var k = function (j) { return D.v[j * n + i]; }, z = { y: y, m: m, d: d, tn: D.tn[i], tx: D.tx[i], sn: Math.pow(D.t[2 * n + i] / 24, 2), odeja: ODEJA[D.t[3 * n + i]] || 0, rr: Math.pow(k(0) / 16, 2), so: k(1) / 4, wg: k(2) * 3, deli: [] };
    for (var q = 0; q < 4; q++) { var b = k(3 + q); z.deli.push({ obl: (b & 7) / 7, pad: b >> 3, sneg: !!(D.t[4 * n + i] >> q & 1) }); } return z;
  }
  /* ── nebo: sonce in luna (nizka natančnost, nekaj stotink stopinje oziroma okoli 0,3°) ── */
  function zamik(ms) { try { var p = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Ljubljana', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(ms), o = {}; p.forEach(function (q) { o[q.type] = +q.value; }); return Math.round((Date.UTC(o.year, o.month - 1, o.day, o.hour, o.minute) - ms) / 6e4) / 60; } catch (e) { return 1; } }
  function cas(y, m, d, h) { var a = Date.UTC(y, m - 1, d) + h * 36e5, z = zamik(a - 36e5); return a - z * 36e5; }        // krajevna ura -> ms UTC
  function lega(ra, de, ms, lat, lon) { var T = (ms / DAN + 2440587.5 - 2451545), g = (280.46061837 + 360.98564736629 * T + lon) * RAD, H = g - ra, la = lat * RAD, v = Math.asin(Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(H)); return { v: v / RAD, az: (Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(la) - Math.tan(de) * Math.cos(la)) / RAD + 180 + 360) % 360 }; }
  function dolzS(T) { var g = (357.528 + .9856003 * T) * RAD; return (280.46 + .9856474 * T + 1.915 * Math.sin(g) + .02 * Math.sin(2 * g)); }
  function ekv(l, b, T) { var e = (23.439 - 4e-7 * T) * RAD; l *= RAD; b *= RAD; return [Math.atan2(Math.sin(l) * Math.cos(e) - Math.tan(b) * Math.sin(e), Math.cos(l)), Math.asin(Math.sin(b) * Math.cos(e) + Math.cos(b) * Math.sin(e) * Math.sin(l))]; }
  function sonce(ms, lat, lon) { var T = ms / DAN + 2440587.5 - 2451545, q = ekv(dolzS(T), 0, T); return lega(q[0], q[1], ms, lat, lon); }
  function lunaL(T) { var s = function (a, b) { return Math.sin((a + b * T) * RAD); }; return [218.316 + 13.176396 * T + 6.289 * s(134.963, 13.064993) + 1.274 * s(100.737, 11.316496) + .658 * s(235.7, 24.381498) + .214 * s(269.926, 26.129986) - .186 * s(357.529, .985600) - .114 * s(186.544, 26.458701), 5.128 * s(93.272, 13.22935) + .281 * s(228.235, 26.294343) + .278 * s(41.691, -.165643 + 0)]; }
  function luna(ms, lat, lon) { var T = ms / DAN + 2440587.5 - 2451545, L = lunaL(T), q = ekv(L[0], L[1], T), p = lega(q[0], q[1], ms, lat, lon); p.faza = ((((L[0] - dolzS(T)) % 360) + 360) % 360) / 360; return p; }
  function mena(y, m, d) {        // glavna mena, če nastopi ta krajevni dan, sicer rastoča/pojemajoča
    var a = luna(cas(y, m, d, 0), 46, 14.5).faza, b = luna(cas(y, m, d, 24), 46, 14.5).faza; if (b < a) return { ime: 'mlaj', f: 0 }; var G = [[.25, 'prvi krajec'], [.5, 'polna luna'], [.75, 'zadnji krajec']];
    for (var i = 0; i < 3; i++) if (a < G[i][0] && b >= G[i][0]) return { ime: G[i][1], f: G[i][0] }; var f = (a + b) / 2; return { ime: f < .5 ? 'rastoča luna' : 'pojemajoča luna', f: f };
  }
  function vzhodi(y, m, d, lat, lon) { var a = null, b = null, p = sonce(cas(y, m, d, 0), lat, lon).v; for (var i = 1; i <= 288; i++) { var v = sonce(cas(y, m, d, 0) + i * 3e5, lat, lon).v, f = (-.833 - p) / (v - p); if (p < -.833 && v >= -.833) a = (i - 1 + f) / 12; if (p >= -.833 && v < -.833) b = (i - 1 + f) / 12; p = v; } return [a, b]; }
  function uraS(h) { var x = Math.round(h * 60); return Math.floor(x / 60) + '.' + ('0' + x % 60).slice(-2); }
  function dolzina(m, d, lat) { var n = (Date.UTC(2001, m - 1, Math.min(d, 28)) - Date.UTC(2001, 0, 1)) / DAN + 1, de = -23.44 * Math.cos(2 * Math.PI * (n + 10) / 365.25) * RAD, c = (Math.sin(-.833 * RAD) - Math.sin(lat * RAD) * Math.sin(de)) / (Math.cos(lat * RAD) * Math.cos(de)); return 24 * Math.acos(Math.max(-1, Math.min(1, c))) / Math.PI; }
  /* ── opis dneva ── */
  function vrsta(z, lat) { var s = z.so / dolzina(z.m, z.d, lat); return z.sn >= .5 ? 'sneg' : z.rr >= 1 ? 'dez' : s >= .55 ? 'sonce' : s >= .2 ? 'delno' : 'oblacno'; }
  function naslov(z, lat) {
    var v = vrsta(z, lat);
    if (v === 'sneg') return z.sn >= 10 ? 'Ko ste se rodili, je močno snežilo' : 'Ko ste se rodili, je snežilo';
    if (v === 'dez') return z.rr >= 25 ? 'Ko ste se rodili, je lilo' : z.rr < 4 ? 'Ko ste se rodili, je malo deževalo' : 'Ko ste se rodili, je deževalo';
    if (z.tx >= 30) return 'Ko ste se rodili, je bila prava vročina'; if (z.tx < 0) return 'Ko ste se rodili, je ves dan zmrzovalo'; if (z.wg >= 80) return 'Ko ste se rodili, je pošteno pihalo';
    return v === 'sonce' ? 'Ko ste se rodili, je sijalo sonce' : v === 'delno' ? 'Ko ste se rodili, se je sonce skrivalo za oblaki' : 'Ko ste se rodili, je bilo oblačno';
  }
  function brezVas(t) { return t.replace('Ko ste se rodili, ', 'Na dan rojstva '); }
  function nebo(o) { return o < .25 ? 'jasno' : o < .6 ? 'delno oblačno' : o < .88 ? 'pretežno oblačno' : 'oblačno'; }
  function delDneva(q) { return nebo(q.obl) + (q.pad ? ', ' + (q.sneg ? ['', 'rahel sneg', 'sneg', 'močan sneg', 'zelo močan sneg'] : ['', 'rahel dež', 'dež', 'močan dež', 'zelo močan dež'])[Math.min(4, q.pad)] : ', brez padavin'); }
  function rojstni(D, y, m, d) { var o = []; for (var l = y; l <= 2100; l++) { if (Date.UTC(l, m - 1, d) >= PRVI + D.n * DAN) break; var z = dan(D, l, m, d); if (z) o.push(z); } return o; }
  /* kje je dan med vsemi dnevi ±7 od istega datuma od 1950: delež hladnejših po povprečju najnižje in najvišje */
  function rang(D, z) { var x = (z.tn + z.tx) / 2, a = []; for (var l = 1950; l < 2100; l++) { var s = Math.round((Date.UTC(l, z.m - 1, z.d) - PRVI) / DAN); if (s - 7 >= D.n) break; for (var i = Math.max(0, s - 7); i <= Math.min(D.n - 1, s + 7); i++) if (!isNaN(D.tn[i] + D.tx[i])) a.push((D.tn[i] + D.tx[i]) / 2); } var h = a.filter(function (q) { return q < x - 1e-6; }).length; return { vsi: a, x: x, delez: h / a.length }; }
  /* koledar 366 dni: delež let s soncem, dežjem ali snegom, zglajen čez ±3 dni */
  function koledar(D, lat, kaj) {
    var h = new Float64Array(366), n = new Float64Array(366), mej = []; for (var q = 0; q < 366; q++) { var e = new Date(Date.UTC(2000, 0, 1 + q)); mej.push(Math.ceil(dolzina(e.getUTCMonth() + 1, e.getUTCDate(), lat) * .55 * 4)); }
    for (var i = 0; i < D.n; i++) { if (D.v[i] === 255) continue; var u = new Date(PRVI + i * DAN), p = Math.round((Date.UTC(2000, u.getUTCMonth(), u.getUTCDate()) - Date.UTC(2000, 0, 1)) / DAN); n[p]++; h[p] += kaj === 'sonce' ? D.v[D.n + i] >= mej[p] : kaj === 'sneg' ? D.t[2 * D.n + i] >= 17 : D.v[i] >= 16; }
    return Array.from(h, function (_, k) { var a = 0, b = 0; for (var j = -3; j <= 3; j++) { var r = (k + j + 366) % 366; a += h[r]; b += n[r]; } return a / b; });
  }
  function izDneva(k) { var e = new Date(Date.UTC(2000, 0, 1 + k)); return [e.getUTCMonth() + 1, e.getUTCDate()]; }
  /* stanje prizora ob uri h krajevnega dne */
  function letniCas(m, d, vis) { var n = (Date.UTC(2001, m - 1, d) - Date.UTC(2001, 0, 1)) / DAN + 1, p = Math.max(-300, vis - 300) * .03; return { zel: ss(88 + p, 122 + p, n) * (1 - ss(272 - p * .6, 300 - p * .6, n)), jes: ss(262 - p * .6, 286 - p * .6, n) * (1 - ss(306 - p * .6, 326 - p * .6, n)) }; }
  function temp(z, h) { var a = h < 6 ? .5 + .5 * Math.cos(Math.PI * (h + 9) / 15) : h < 15 ? .5 - .5 * Math.cos(Math.PI * (h - 6) / 9) : .5 + .5 * Math.cos(Math.PI * (h - 15) / 15); return z.tn + (z.tx - z.tn) * a; }
  function prizor(z, h, kr) {
    var q = Math.max(0, Math.min(3, (h - 3) / 6)), i = Math.min(2, Math.floor(q)), f = ss(.25, .75, q - i), A = z.deli[i], B = z.deli[i + 1], J = [0, .28, .55, .82, 1], mo = function (p) { return J[Math.min(4, p.pad)]; }, me = function (a, b) { return a + (b - a) * f; };
    var ms = cas(z.y, z.m, z.d, h), s = sonce(ms, kr.lat, kr.lon), l = luna(ms, kr.lat, kr.lon), o = me(A.obl, B.obl), T = temp(z, h), c = letniCas(z.m, z.d, kr.m), pad = Math.max(mo(A) * (1 - f), mo(B) * f), sneg = pad > 0 && (mo(A) * (1 - f) > mo(B) * f ? A.sneg : B.sneg);
    var del = z.so / dolzina(z.m, z.d, kr.lat); o = Math.max(o * (1 - .45 * ss(.45, .95, del)), pad * .9);
    return { sonce: s, luna: { v: l.v > 0 ? 6 + l.v * .13 : -20, az: 180 + Math.max(-15, Math.min(15, (l.az - 180) * .16)), faza: l.faza }, obl: o, dni: ss(.95, .55, o) * (1 - pad), dez: sneg ? 0 : pad, snezi: sneg ? pad : 0, sneg: z.odeja < 1 ? (z.sn >= 1 ? .45 : 0) : .55 + .45 * ss(1, 12, z.odeja), veter: ss(15, 85, z.wg), mraz: ss(-3, -13, T), zel: c.zel, jes: c.jes, tem: T, sal: ss(9, 5, z.tx) };
  }
  function kamera(as, ro, rp) { var o = as < 1.05, x = Math.max(-4, Math.min(4, (ro || 0))); return { x: 1.2 + x, y: 7.4 + (rp || 0), z: o ? 25 : 24, cx: .1 + x * .1, cy: o ? 5.9 : 5.1, fov: as < .74 ? 45 : o ? 42 : 38 }; }
  function list(z) { var w = new Date(Date.UTC(z.y, z.m - 1, z.d)).getUTCDay(); return { mesec: MES[z.m - 1], dan: z.d, leto: z.y, dvt: DVT[w], rdec: w === 0 }; }
  function skrci(x, t, w) { while (x.measureText(t).width > w) x.font = x.font.replace(/([\d.]+)px/, function (_, n) { return n * .95 + 'px'; }); }
  function podatki(z) { var o = [st(z.tn) + ' do ' + st(z.tx) + '\u00a0°C']; if (z.sn >= .5) o.push('sneg'); else if (z.rr >= 1) o.push('dež ' + st(z.rr) + '\u00a0mm'); if (z.so >= .5) o.push(sklon(Math.round(z.so), ['ura', 'uri', 'ure', 'ur']) + ' sonca'); return o.join(', '); }
  function napisi(x, W, H, o) {          // slika za deljenje; o: {z, kraj, ime, naslov, vrstica}
    var m = W / 1080, F = '"Space Grotesk",Inter,system-ui,sans-serif', I = 'Inter,system-ui,sans-serif', g = x.createLinearGradient(0, H * .70, 0, H); g.addColorStop(0, 'rgba(20,12,8,0)'); g.addColorStop(.34, 'rgba(20,12,8,.86)'); g.addColorStop(1, 'rgba(20,12,8,.94)'); x.fillStyle = g; x.fillRect(0, H * .70, W, H * .30);
    x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff'; var y = H - 236 * m; if (o.ime) { x.font = '700 ' + 46 * m + 'px ' + I; x.fillStyle = '#ffd766'; skrci(x, o.ime, W - 120 * m); x.fillText(o.ime, 60 * m, y - 64 * m); x.fillStyle = '#fff'; }
    x.font = '700 ' + 66 * m + 'px ' + F; skrci(x, o.naslov, W - 120 * m); x.fillText(o.naslov, 60 * m, y + 12 * m); x.font = '600 ' + 38 * m + 'px ' + I; skrci(x, o.vrstica, W - 120 * m); x.fillText(o.vrstica, 60 * m, y + 76 * m);
    x.fillStyle = '#ffd766'; x.font = '700 ' + 36 * m + 'px ' + I; x.fillText('Kakšno vreme je bilo na vaš dan? meteorec.si', 60 * m, y + 142 * m); x.fillStyle = 'rgba(255,255,255,.82)'; x.font = '500 ' + 24 * m + 'px ' + I; x.fillText('Izračun ERA5 od leta 1950, ne meritev.', 60 * m, y + 190 * m);
  }
  var api = { odpri: odpri, dan: dan, validDate: validDate, obstaja: obstaja, sonce: sonce, luna: luna, mena: mena, vzhodi: vzhodi, cas: cas, dolzina: dolzina, vrsta: vrsta, naslov: naslov, brezVas: brezVas, delDneva: delDneva, rojstni: rojstni, rang: rang, koledar: koledar, izDneva: izDneva, prizor: prizor, kamera: kamera, list: list, letniCas: letniCas, temp: temp, podatki: podatki, napisi: napisi, datum: datum, dvt: dvt, sklon: sklon, st: st, ss: ss, goli: goli, uraS: uraS, MESR: MESR };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Rojstni = api;
  function razpakiraj(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); if (!window.DecompressionStream) throw new Error('star brskalnik'); return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); }).then(function (b) { return new Uint8Array(b); }); }
  api.nalozi = function (osn, kr, p) { return Promise.all([razpakiraj(osn + 'v/' + kr.c + '.bin' + p), razpakiraj(osn + 't/' + kr.s + '.bin' + p)]).then(function (a) { return odpri(a[0], a[1]); }); };

  var app = document.getElementById('ro'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches, K = JSON.parse($('ro-kraji').textContent).map(function (a) { return { ime: a[0], s: a[1], lat: a[2], lon: a[3], m: a[4], c: a[5] }; }), OSN = ds.osnova;
  if (par.get('vdelava')) document.documentElement.classList.add('ro-vdelava');
  var D = null, Z = null, kr = null, vse = [], z = null, pripravljen = false, ura = 7, igra = null, raf = 0, zadnji = 0, vid = true, kak = mob ? .6 : .7, casi = [], ro = 0, rp = 0, vw = 0, vh = 0, t0 = performance.now(), izbran = null, li = 0, postaja = null, kaj = 'sonce', nal = 0;
  try { Z = new window.RojstniPrizor.Prizor($('ro-gl')); } catch (e) { app.classList.add('brez3d'); if (window.console) console.warn(e); }
  function najdi(s) { s = goli(s || ''); for (var i = 0; i < K.length; i++) if (K[i].s === s) return K[i]; var z = s.length > 2 ? K.filter(function (k) { return k.s.indexOf(s) === 0; }) : []; return z.length === 1 ? z[0] : null; }
  /* začetek: znan dan, da prizor ni prazen */
  (function () { var a = /^(\d{4})-(\d\d)-(\d\d)$/.exec(par.get('datum') || ''), b = ds.datum.split('-').map(Number), q = najdi(par.get('kraj')) || najdi(ds.kraj); kr = q; $('ro-kraj').value = q.ime; var n = a ? [+a[1], +a[2], +a[3]] : b; if (a) { $('ro-d').value = n[2]; $('ro-m').value = n[1]; $('ro-l').value = n[0]; } odpriKraj(q).then(function () { izberi(n, !!a); velikost(); new ResizeObserver(velikost).observe($('ro-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('ro-oder')); pocakaj(); }).catch(napaka); })();
  function napaka(e) { app.classList.remove('nalaga'); $('ro-say').textContent = window.DecompressionStream ? 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.' : 'Za ta izračun potrebujete novejšo različico brskalnika.'; if (window.console) console.warn(e); }
  function odpriKraj(q) { var n = ++nal; app.classList.add('nalaga'); return api.nalozi(OSN, q, ds.pecat).then(function (d) { if (n !== nal) return; D = d; kr = q; app.classList.remove('nalaga'); }); }
  function pocakaj() {
    if (!Z) { app.classList.add('gotovo'); return; } if (!Z.nared()) { setTimeout(pocakaj, 80); return; }
    try { Z.pripravi(); } catch (e) { Z = null; app.classList.add('brez3d', 'gotovo'); if (window.console) console.warn(e); return; }
    pripravljen = true; narisi(); app.classList.add('gotovo'); if (!still) igra = 'dan'; gumbi(); kick();
  }
  function velikost() { var b = $('ro-oder').getBoundingClientRect(); vw = Math.round(b.width); vh = Math.round(b.height); narisi(); }
  function kick() { if (!raf && vid && !document.hidden && z && !still && pripravljen) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  var nazadnje = performance.now(); function dejanje() { nazadnje = performance.now(); if (still) narisi(); else kick(); }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var d = zadnji ? Math.min(.12, (ts - zadnji) / 1000) : .016;
    if (zadnji) { casi.push(ts - zadnji); if (casi.length > 14) { casi.sort(function (a, b) { return a - b; }); var m = casi[7]; if (m > 46 && kak > .28) kak *= .82; else if (m < 19 && kak < (mob ? .85 : 1)) kak *= 1.08; casi = []; } } zadnji = ts;
    if (igra === 'dan') { ura += d * (sonceDol() ? 1.9 : 1.05); if (ura >= 24) ura -= 24; } else if (igra === 'vsi') { li += d / 1.35; if (li >= vse.length) { li = vse.length - 1; igra = null; gumbi(); } pokaziLeto(Math.floor(li)); ura = 9.5 + (li % 1) * 5; }
    narisi(); if (igra || performance.now() - nazadnje < 9000) raf = requestAnimationFrame(okvir);
  }
  function sonceDol() { return sonce(cas(z.y, z.m, z.d, ura), kr.lat, kr.lon).v < -8; }
  function narisi() {
    if (!z || !vw) return; var dp = Math.min(window.devicePixelRatio || 1, 2), giblje = !still && (igra || performance.now() - nazadnje < 8800), f = Math.min(giblje ? dp * kak : dp, (giblje ? 1200 : 1900) / Math.max(vw, vh));
    if (Z && pripravljen) Z.render(Object.assign(prizor(z, ura, kr), { kol: list(z), t: still ? 7 : (performance.now() - t0) / 1000, kam: kamera(vw / vh, ro, rp), w: vw * f, h: vh * f })); napis();
  }
  function napis() { var c = $('ro-cas'), i = Math.min(3, Math.floor(ura / 6)); c.value = ura; c.style.setProperty('--p', ura / 24 * 100 + '%'); $('ro-ura').textContent = Math.floor(ura) + '.00'; $('ro-zdaj').textContent = delDneva(z.deli[i]); c.setAttribute('aria-valuetext', Math.floor(ura) + '. ura, ' + delDneva(z.deli[i])); document.querySelectorAll('#ro-deli button').forEach(function (b, k) { b.setAttribute('aria-pressed', !igra && k === i); }); }
  function gumbi() { $('ro-play').innerHTML = igra === 'dan' ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Ves dan</span>'; $('ro-vsi').lastElementChild.textContent = igra === 'vsi' ? 'Ustavi' : mob ? 'Vsa leta' : 'Vsi rojstni dnevi'; }
  $('ro-play').onclick = function () { if (!z) return; if (still) { ura = (Math.floor(ura / 3) * 3 + 3) % 24; narisi(); return; } igra = igra === 'dan' ? null : 'dan'; gumbi(); dejanje(); };
  $('ro-vsi').onclick = function () { if (!z) return; if (igra === 'vsi') igra = null; else if (still) { li = (Math.floor(li) + 1) % vse.length; ura = 12; pokaziLeto(li); narisi(); return; } else { if (li >= vse.length - 1.01) li = 0; igra = 'vsi'; } gumbi(); dejanje(); };
  $('ro-cas').oninput = function () { igra = null; ura = Math.min(23.98, +this.value); gumbi(); dejanje(); };
  if (!$('ro-oder').requestFullscreen) $('ro-cel').hidden = true; $('ro-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('ro-oder').requestFullscreen(); };
  document.addEventListener('visibilitychange', kick);
  (function () { var c = $('ro-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; ro = Math.max(-4, Math.min(4, p[2] - (e.clientX - p[0]) * .022)); if (e.pointerType === 'mouse') rp = Math.max(-1.5, Math.min(2.5, p[3] + (e.clientY - p[1]) * .012)); dejanje(); }); c.addEventListener('pointerup', function () { p = null; }); c.addEventListener('pointercancel', function () { p = null; }); })();
  /* glasba: naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('ro-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  $('ro-zvok').onclick = zvok; document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  /* ── izbrani dan ── */
  function izberi(n, tvoj) { var q = dan(D, n[0], n[1], n[2]); if (!q) return false; izbran = tvoj ? n : null; z = q; vse = rojstni(D, n[0], n[1], n[2]); li = 0; app.classList.toggle('tvoj', !!tvoj); izpis(); dejanje(); return true; }
  function pokaziLeto(i) { if (vse[i] && vse[i] !== z) { z = vse[i]; glava(); oznaci(); } }
  function glava() { var r = z.y - vse[0].y; $('ro-dat').textContent = z.d + '. ' + z.m + '. ' + z.y; $('ro-kj').textContent = kr.ime; $('ro-tmp').textContent = st(z.tx) + '\u00a0°C'; $('ro-tmn').textContent = 'najnižja ' + st(z.tn) + '\u00a0°C'; $('ro-let').textContent = r ? r + '. rojstni dan' : izbran ? 'dan rojstva' : 'rojstvo Slovenije'; }
  function dejstvo(a, b) { return '<div><dt>' + a + '</dt><dd>' + b + '</dd></div>'; }
  function izpis() {
    var o = vse[0], r = rang(D, o), v = vzhodi(o.y, o.m, o.d, kr.lat, kr.lon), l = mena(o.y, o.m, o.d), p = Math.round(r.delez * 100); glava();
    $('ro-r-kdaj').textContent = dvt(o.y, o.m, o.d).replace(/^./, function (c) { return c.toUpperCase(); }) + ', ' + datum(o.y, o.m, o.d) + ', ' + kr.ime; $('ro-r-nas').textContent = izbran ? naslov(o, kr.lat) : naslov(o, kr.lat).replace('Ko ste se rodili', 'Ko se je rodila Slovenija');
    $('ro-r-dej').innerHTML = dejstvo('Temperatura', st(o.tn) + ' do ' + st(o.tx) + '\u00a0°C') + dejstvo('Padavine', o.sn >= .5 ? 'okoli ' + st(o.sn) + ' cm novega snega' : o.rr >= .3 ? st(o.rr, o.rr < 10 ? 1 : 0) + '\u00a0mm' : 'brez') + dejstvo('Sonce', o.so < .25 ? 'nič' : st(o.so, 0) === '0' ? 'manj kot uro' : sklon(Math.round(o.so), ['ura', 'uri', 'ure', 'ur'])) + dejstvo('Najmočnejši sunek', 'okoli ' + o.wg + '\u00a0km/h') + dejstvo('Luna', l.ime) + dejstvo('Sonce nad obzorjem', 'od ' + uraS(v[0]) + ' do ' + uraS(v[1]) + (o.m > 3 && o.m < 10 && zamik(cas(o.y, o.m, o.d, 12)) === 1 ? ', še brez poletnega časa' : ''));
    $('ro-r-rang').textContent = 'Bilo je ' + (p >= 90 ? 'nenavadno toplo' : p >= 65 ? 'topleje kot običajno' : p > 35 ? 'približno običajno toplo' : p > 10 ? 'hladneje kot običajno' : 'nenavadno mrzlo') + ' za ta del leta: ' + (p >= 50 ? 'topleje kot na ' : 'hladneje kot na ') + (p > 99 || p < 1 ? 'skoraj vseh dneh okoli ' : Math.max(p, 100 - p) + '\u00a0% dni okoli ') + o.d + '. ' + MESR[o.m - 1] + ' od leta 1950.';
    $('ro-post').hidden = true; if (kr.s === 'recica-ob-savinji' && o.y >= 2019) meritev(o);
    seznam(); kolIzpis();
  }
  function meritev(o) { var i = function (p) { var k = Math.round((Date.UTC(o.y, o.m - 1, o.d) - Date.parse(p.start)) / DAN); if (o !== vse[0] || p.t[k] == null || p.n[k] == null || p.p[k] == null) return; $('ro-post').textContent = 'Postaja Meteorec na Rečici je ta dan izmerila od ' + st(p.n[k], 1) + ' do ' + st(p.t[k], 1) + '\u00a0°C in ' + st(p.p[k], 1) + '\u00a0mm padavin.'; $('ro-post').hidden = false; }; if (postaja) i(postaja); else fetch(ds.postaja).then(function (r) { return r.json(); }).then(function (p) { postaja = p; i(p); }).catch(function () { /* brez meritve */ }); }
  /* ── vsi rojstni dnevi ── */
  var IMEV = { sonce: 'sončno', delno: 'delno sončno', oblacno: 'oblačno', dez: 'dež', sneg: 'sneg' };
  function seznam() {
    var n = vse.length, W = 960, H = 300, lo = Math.min.apply(null, vse.map(function (q) { return q.tn; })), hi = Math.max.apply(null, vse.map(function (q) { return q.tx; })); lo = Math.floor((lo - 1) / 5) * 5; hi = Math.ceil((hi + 1) / 5) * 5; var X = function (i) { return 46 + (i + .5) * (W - 56) / n; }, Y = function (t) { return 14 + (hi - t) / (hi - lo) * (H - 50); }, b = Math.min(26, (W - 56) / n * .66), h = '';
    for (var t = lo; t <= hi; t += hi - lo > 30 ? 10 : 5) h += '<line class="m' + (t === 0 ? ' n' : '') + '" x1="42" x2="' + W + '" y1="' + Y(t) + '" y2="' + Y(t) + '"/><text x="36" y="' + (Y(t) + 4) + '" text-anchor="end">' + st(t) + '°</text>';
    vse.forEach(function (q, i) { var k = vrsta(q, kr.lat), a = Y(q.tx), c = Math.max(b, Y(q.tn) - a); h += '<rect class="' + k + '" data-i="' + i + '" x="' + (X(i) - b / 2) + '" y="' + (a - (c === b ? (b - Y(q.tn) + a) / 2 : 0)) + '" width="' + b + '" height="' + c + '" rx="' + Math.min(b / 2, 7) + '"><title>' + q.y + ': ' + IMEV[k] + ', ' + st(q.tn) + ' do ' + st(q.tx) + '\u00a0°C</title></rect>'; if (q.y % (n > 45 ? 10 : 5) === 0 || n < 9) h += '<text x="' + X(i) + '" y="' + (H - 10) + '" text-anchor="middle">' + q.y + '</text>'; });
    $('ro-graf').innerHTML = h; oznaci(); var c = {}; vse.forEach(function (q) { var k = vrsta(q, kr.lat); c[k] = (c[k] || 0) + 1; }); var warm = vse.reduce(function (a, q) { return q.tx > a.tx ? q : a; }), cold = vse.reduce(function (a, q) { return q.tn < a.tn ? q : a; }), kratk = function (x) { return sklon(x || 0, ['dan', 'dneva', 'dnevi', 'dni']); };
    $('ro-vsi-t').innerHTML = (n === 1 ? 'Zaenkrat je tu samo dan rojstva.' : 'Od ' + sklon(n, ['dneva', 'dni', 'dni', 'dni']).replace(/^(\d+) .*/, '$1') + ' dni, vključno z dnem rojstva, je bilo <b>sončnih ' + (c.sonce || 0) + '</b>, z dežjem ' + (c.dez || 0) + ' in s snegom ' + (c.sneg || 0) + '. Najtopleje je bilo leta <b>' + warm.y + '</b> (' + st(warm.tx) + '\u00a0°C), najhladneje leta <b>' + cold.y + '</b> (' + st(cold.tn) + '\u00a0°C).'); $('ro-vsi-s').textContent = vse[0].m === 2 && vse[0].d === 29 ? 'Prikazana so samo prestopna leta.' : '';
  }
  function oznaci() { var i = vse.indexOf(z); document.querySelectorAll('#ro-graf rect').forEach(function (r) { r.classList.toggle('moj', +r.dataset.i === i); }); $('ro-leto').textContent = z.y + ': ' + IMEV[vrsta(z, kr.lat)] + ', ' + st(z.tn) + ' do ' + st(z.tx) + '\u00a0°C'; }
  $('ro-graf').onclick = function (e) { var r = e.target.closest('rect'); if (!r) return; igra = null; li = +r.dataset.i; ura = 12; pokaziLeto(li); gumbi(); dejanje(); };
  $('ro-nazaj').onclick = function () { korak(-1); }; $('ro-naprej').onclick = function () { korak(1); };
  function korak(d) { if (!z) return; igra = null; li = Math.max(0, Math.min(vse.length - 1, vse.indexOf(z) + d)); ura = 12; pokaziLeto(li); gumbi(); dejanje(); }
  /* ── koledar vseh datumov ── */
  function kolIzpis() {
    if (!D) return; var a = koledar(D, kr.lat, kaj), hi = Math.max.apply(null, a), lo = Math.min.apply(null, a), h = '', o = vse[0], w = 28, vi = 22, k = 0; for (var m = 0; m < 12; m++) { h += '<text x="38" y="' + (m * (vi + 3) + 37) + '" text-anchor="end">' + MES[m].slice(0, 3) + '</text>'; for (var d = 1; d <= [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m]; d++, k++) h += '<rect x="' + (46 + (d - 1) * (w + 1.4)) + '" y="' + (m * (vi + 3) + 21) + '" width="' + w + '" height="' + vi + '" rx="4" data-k="' + k + '" style="fill-opacity:' + (hi > lo ? .05 + .95 * (a[k] - lo) / (hi - lo) : .05).toFixed(3) + '"' + (o.m === m + 1 && o.d === d ? ' class="moj"' : '') + '><title>' + d + '. ' + MESR[m] + ': ' + Math.round(a[k] * 100) + '\u00a0% let</title></rect>'; }
    for (var e = 1; e <= 31; e += 5) h += '<text x="' + (46 + (e - 1) * (w + 1.4) + w / 2) + '" y="13" text-anchor="middle">' + e + '.</text>'; var g = $('ro-kol'); g.setAttribute('class', kaj); g.innerHTML = h; var i = a.indexOf(hi), q = izDneva(i), v = a[Math.round((Date.UTC(2000, o.m - 1, o.d) - Date.UTC(2000, 0, 1)) / DAN)], IK = { sonce: 'je bilo sončno', dez: 'je deževalo ali snežilo', sneg: 'je snežilo' }[kaj];
    var naj = { sonce: 'Največ možnosti za sončen rojstni dan', dez: 'Največ možnosti za moker rojstni dan', sneg: 'Največ možnosti za sneženje na rojstni dan' }[kaj]; $('ro-kol-t').innerHTML = naj + ' imajo v kraju ' + kr.ime + ' rojeni okoli <b>' + q[1] + '. ' + MESR[q[0] - 1] + '</b> (' + Math.round(hi * 100) + '\u00a0% let). ' + (o.d + '. ' + MESR[o.m - 1]) + ' ' + IK + ' v ' + Math.round(v * 100) + '\u00a0% let.';
  }
  $('ro-kaj').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; kaj = b.dataset.kaj; this.querySelectorAll('button').forEach(function (q) { q.setAttribute('aria-pressed', q === b); }); kolIzpis(); };
  /* ── obrazec ── */
  $('ro-form').onsubmit = function (e) {
    e.preventDefault(); var d = +$('ro-d').value, m = +$('ro-m').value, l = +$('ro-l').value, q = najdi($('ro-kraj').value), s = $('ro-say'); s.textContent = '';
    if (!q) { s.textContent = 'Kraja ni na seznamu. Izberite najbližji večji kraj.'; $('ro-kraj').focus(); return; } if (!obstaja(l, m, d)) { s.textContent = l < 1000 ? 'Vpišite leto s štirimi števkami.' : 'Tega datuma ni v koledarju.'; return; } if (l < 1950) { s.textContent = 'Izračun se začne z letom 1950.'; return; }
    $('ro-kraj').value = q.ime;
    var gre = function () { if (!izberi([l, m, d], true)) { s.textContent = 'Za ta dan podatkov še ni.'; return; } ura = 11; if (!still) igra = 'dan'; gumbi(); narisi(); document.activeElement && document.activeElement.blur(); $('ro-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); };
    if (q !== kr || !D) odpriKraj(q).then(gre).catch(napaka); else gre();
  };
  $('ro-deli').onclick = function (e) { var b = e.target.closest('button'); if (!b || !z) return; igra = null; pokaziLeto(li = 0); ura = +b.dataset.h; gumbi(); narisi(); dejanje(); };
  function ime() { return $('ro-ime').value.trim().slice(0, 24); }
  function razglednica(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'), o = vse[0], u = sonce(cas(o.y, o.m, o.d, ura), kr.lat, kr.lon).v > -12 || igra === null ? ura : 12, k = kamera(w / h); c.width = w; c.height = h; k.cy -= .7; k.z += 1; if (Z && pripravljen) { Z.render(Object.assign(prizor(o, igra ? 11 : u, kr), { kol: list(o), t: 7, kam: k, w: w * 1.5, h: h * 1.5 })); x.imageSmoothingQuality = 'high'; x.drawImage(Z.platno, 0, 0, w, h); narisi(); } else { x.fillStyle = '#5a3a20'; x.fillRect(0, 0, w, h); } napisi(x, w, h, { z: o, ime: ime(), naslov: brezVas(naslov(o, kr.lat)), vrstica: kr.ime + ': ' + podatki(o) }); return c; }
  api.razglednica = razglednica;
  $('ro-shrani').onclick = function () { razglednica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'rojstni-dan.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  $('ro-poslji').onclick = function () { var o = vse[0], u = location.origin + location.pathname, b = brezVas(naslov(o, kr.lat)) + ' (' + kr.ime + ', ' + podatki(o) + '). Kakšno vreme je bilo na vaš dan?'; if (navigator.share) navigator.share({ title: 'Vreme na dan, ko ste se rodili', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('ro-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('ro-say').textContent = u; }); };
})();
