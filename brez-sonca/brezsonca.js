/* /brez-sonca/ — iskalnik naselij, drsnik datuma, kamera in slika za deljenje. Maketo izriše maketa.js.
   Podatki: naselja.json (tools/build_brez_sonca.py naselja): izračun iz reliefa ob jasnem nebu, vsote po naseljih. */
(function () {
  'use strict';
  var OD = -50, DO = 79;                                    // 1. november – 10. marec, dnevi od zimskega obrata
  var MES = ['januar', 'februar', 'marec', 'april', 'maj', 'junij', 'julij', 'avgust', 'september', 'oktober', 'november', 'december'], MESR = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];

  /* ── čista logika (preverja jo tools/test_brez_sonca.mjs) ── */
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function mixn(a, b, t) { return a + (b - a) * t; }
  function gl(x) { x = cl(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  function his(n) { return n + ' ' + plural(n, 'hiša', 'hiši', 'hiše', 'hiš'); }
  function dni(n) { return n + ' ' + plural(n, 'dan', 'dneva', 'dni', 'dni'); }
  function ur(min) { var m = Math.round(min / 10) * 10, h = Math.floor(m / 60); m %= 60; return (h ? h + ' ' + plural(h, 'ura', 'uri', 'ure', 'ur') : '') + (m ? (h ? ' in ' : '') + m + ' minut' : h ? '' : '0 minut'); }
  function datum(d, r) { var t = new Date(Date.UTC(2026, 11, 21) + Math.round(d) * 864e5); return t.getUTCDate() + '. ' + (r ? MESR : MES)[t.getUTCMonth()]; }
  /* danes kot dnevi od najbližjega obrata; null zunaj sezone (takrat stran pokaže 21. december) */
  function danes(ms) {
    var p = {}; new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Ljubljana', year: 'numeric', month: 'numeric', day: 'numeric' }).formatToParts(new Date(ms)).forEach(function (q) { p[q.type] = +q.value; });
    var l = p.month >= 7 ? p.year : p.year - 1, d = Math.round((Date.UTC(p.year, p.month - 1, p.day) - Date.UTC(l, 11, 21)) / 864e5); return d >= OD && d <= DO ? d : null;
  }
  function niz(s) { var o = [], i; for (i = 0; s && i < s.length; i++) o.push(s.charCodeAt(i) - 35); return o; }
  function naselje(v, O) {
    return { ime: v[0], obcina: O[v[1]], lat: v[2], lon: v[3], his: v[4], med: v[5], naj: v[6], maks: v[7], brez: v[8] || 0, r0: v[9] || 0, r1: v[10] || 0, dniMed: v[11] || 0, dniMaks: v[12] || 0, b: niz(v[13]), a: niz(v[14]), gla: v[15] || v[2], glo: v[16] || v[3] };
  }
  function vSenci(q, d) { var L = d >= 0 ? q.b : q.a, k = Math.abs(d), n = 0; for (var i = 0; i < L.length; i++) if (L[i] > k) n++; return n; }   // število hiš brez sonca na dan d
  function vSloveniji(P, d) { var L = d >= 0 ? P.vrnitev : P.slovo, k = Math.abs(d), n = 0; for (var i = k + 1; i < L.length; i++) n += L[i]; return n; }
  function sredina(L) { var n = L.length; return n ? (L[(n - 1) >> 1] + L[n >> 1]) / 2 : 0; }                                                       // L je urejen
  function goli(s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function pripravi(P) {
    var N = P.n.map(function (v) { return naselje(v, P.obcine); }), st = {}; N.forEach(function (q) { q.g = goli(q.ime); st[q.g] = (st[q.g] || 0) + 1; });
    N.forEach(function (q) { var d = st[q.g] > 1 && q.ime !== q.obcina; q.oznaka = d ? q.ime + ' (' + q.obcina + ')' : q.ime; q.slug = goli(q.oznaka); }); return N;
  }
  function najdi(N, s) { var g = goli(s || ''), b = null; if (!g) return null; N.forEach(function (q) { if (q.slug === g || goli(q.ime + ' ' + q.obcina) === g) { if (!b || b.slug !== g) b = q; } }); if (b) return b; N.forEach(function (q) { if (q.g === g && (!b || q.his > b.his)) b = q; }); return b; }
  function predlogi(N, s, n) { var g = goli(s || ''); if (!g) return []; return N.filter(function (q) { return q.g.indexOf(g) === 0 || q.g.indexOf('-' + g) > 0; }).sort(function (a, b) { return (a.g.indexOf(g) ? 1 : 0) - (b.g.indexOf(g) ? 1 : 0) || b.his - a.his; }).slice(0, n); }
  function najblizje(N, la, lo) { var b = null, m = 1e9; N.forEach(function (q) { var d = Math.hypot((q.lat - la) * 111.2, (q.lon - lo) * 77); if (d < m) { m = d; b = q; } }); return { q: b, km: m }; }
  function odstotek(q) { return q.brez / q.his; }
  /* besedilo kartice: {velika, pod, opis[]} */
  function povej(q) {
    if (!q.brez) {
      var o = []; o.push(q.naj >= 60 ? 'Po izračunu ima tudi najbolj senčna hiša ob jasnem nebu vsaj ' + ur(q.naj) + ' sonca.' : 'Po izračunu nobena hiša ni povsem brez sonca, najbolj senčna pa ga ima manj kot uro.');
      if (q.r1) o.push('Vrednost je na meji: če je hrib le malo višji, kot ga pozna model, je brez sonca ' + his(q.r1) + '.');
      return { velika: ur(q.med), pod: 'sonca ima 21. decembra značilna hiša', opis: o };
    }
    var m = Math.round(sredina(q.b)), z = Math.round(sredina(q.a)), p = [], vse = q.brez === q.his;
    if (q.brez === 1) p.push('Sonce izgine okoli ' + datum(1 - z, 1) + ' in se vrne okoli ' + datum(m, 1) + '.');
    else {
      if (q.brez >= 10) p.push('Polovica teh hiš je brez sonca vsaj ' + dni(q.dniMed) + '. Značilna med njimi ga izgubi okoli ' + datum(1 - z, 1) + ' in ga dobi nazaj okoli ' + datum(m, 1) + '.');
      p.push((q.brez >= 10 ? 'Najdlje traja senca ' : 'Senca traja največ ') + dni(q.dniMaks) + ', zadnjo hišo sonce doseže okoli ' + datum(q.b[q.b.length - 1], 1) + '.');
    }
    if (!vse && odstotek(q) < .5) p.push('Značilna hiša v naselju ima 21. decembra ' + ur(q.med) + ' sonca.');
    if (q.r1 > q.r0) p.push('Če je obzorje za stopinjo nižje ali višje od izračunanega, je takih hiš od ' + q.r0 + ' do ' + q.r1 + '.');
    return { velika: vse ? 'Vse hiše' : q.brez + ' od ' + q.his, pod: vse ? '(' + q.his + ') so 21. decembra brez sonca' : plural(q.his, 'hiše', 'hiš', 'hiš', 'hiš') + ' je 21. decembra brez sonca', opis: p };
  }
  var api = { OD: OD, DO: DO, plural: plural, his: his, dni: dni, ur: ur, datum: datum, danes: danes, niz: niz, naselje: naselje, vSenci: vSenci, vSloveniji: vSloveniji, sredina: sredina, goli: goli, pripravi: pripravi, najdi: najdi, predlogi: predlogi, najblizje: najblizje, povej: povej, gl: gl, mixn: mixn, cl: cl, kamera: kamera, vmes: vmes, dalec: dalec, sosedje: sosedje, napisRazglednice: napisRazglednice, krivulja: krivulja };

  /* pogled proti jugu čez naselje: prvi položaj, iz katerega ga hribi ne zakrivajo */
  function kamera(Z, x, y, as) {
    var port = cl((1.25 - as) / .6, 0, 1), z = Z.Z(x, y), best = null, A = [195, 180, 212, 165, 228, 150], P = [-15, -18, -22, -27, -33, -42], D = [5600, 4300, 3400];
    // najprej strogo: tudi pobočje pred krajem ne sme zakriti spodnjega dela kadra; če takega pogleda ni, zadošča prost pogled na kraj
    for (var strogo = 1; strogo >= 0 && !best; strogo--) for (var i = 0; i < P.length && !best; i++) for (var d = 0; d < D.length && !best; d++) for (var o = 0; o < 6 && !best; o++) {
      var a = A[o] * Math.PI / 180, p = P[i] * Math.PI / 180, ok = true; for (var n = 2; n <= 40 && ok; n++) { var u = n / 40, s = D[d] * u, X = x - Math.sin(a) * Math.cos(p) * s, Y = y - Math.cos(a) * Math.cos(p) * s, h = z - Math.sin(p) * s; if (Math.abs(X) < 4150 && Math.abs(Y) < 4150 && Z.Z(X, Y) > h - 60 - (n > 30 ? 90 : 0) - strogo * 420 * u) ok = false; }
      if (ok) best = { az: A[o], p: P[i], d: D[d] };
    }
    best = best || { az: 185, p: -50, d: 3600 }; return { x: x, y: y, az: best.az, p: best.p, d: best.d * mixn(1, 1.12, port), fov: mixn(33, 36, port), dvig: mixn(-.16, .04, port) };
  }
  function dalec(as) { var port = cl((1.25 - as) / .6, 0, 1); return { x: 0, y: 300, az: 203, p: mixn(-27, -34, port), d: mixn(15600, 18500, port), fov: 30, z: -500, dvig: 0 }; }
  function vmes(a, b, u) { if (u <= 0) return a; if (u >= 1) return b; var da = ((b.az - a.az + 540) % 360) - 180; return { x: mixn(a.x, b.x, u), y: mixn(a.y, b.y, u), z: mixn(a.z || 0, b.z || 0, u), az: a.az + da * u, p: mixn(a.p, b.p, u), d: Math.exp(mixn(Math.log(a.d), Math.log(b.d), u)), fov: mixn(a.fov, b.fov, u), dvig: mixn(a.dvig || 0, b.dvig || 0, u) }; }
  /* napisi na maketi: izbrano naselje in večji sosedje */
  function sosedje(N, Z, q) { return N.map(function (k) { var m = k === q; return { ime: k.ime, x: ((m ? k.glo : k.lon) - Z.lon) * Z.kx, y: ((m ? k.gla : k.lat) - Z.lat) * 111195, h: k.his, moj: m }; }).filter(function (k) { return Math.abs(k.x) < 4050 && Math.abs(k.y) < 4050; }).sort(function (a, b) { return b.moj - a.moj || b.h - a.h; }).slice(0, 12); }
  /* koliko hiš je brez sonca po dnevih: SVG */
  function krivulja(f, vrh, W, H, d) {                      // f(dan) → število
    var x = function (k) { return 4 + (k - OD) / (DO - OD) * (W - 8); }, y = function (n) { return H - 24 - n / vrh * (H - 46); }, s = '', i, m = [[-50, 'nov.'], [-20, 'dec.'], [11, 'jan.'], [42, 'feb.'], [70, 'mar.']];
    for (i = OD; i <= DO; i++) s += (i === OD ? 'M' : 'L') + x(i).toFixed(1) + ' ' + y(f(i)).toFixed(1);
    var o = '<path class="bs-k-p" d="' + s + 'L' + x(DO) + ' ' + (H - 24) + 'L' + x(OD) + ' ' + (H - 24) + 'Z"/><path class="bs-k-c" d="' + s + '"/>';
    m.forEach(function (q) { o += '<path class="bs-k-m" d="M' + x(q[0]).toFixed(1) + ' ' + (H - 24) + 'v5"/><text x="' + (x(q[0]) + 4).toFixed(1) + '" y="' + (H - 7) + '">' + q[1] + '</text>'; });
    if (d !== null && d !== undefined) { var n = f(d), l = x(d) > W * .6; o += '<path class="bs-k-d" d="M' + x(d).toFixed(1) + ' 14V' + (H - 24) + '"/><circle class="bs-k-t" cx="' + x(d).toFixed(1) + '" cy="' + y(n).toFixed(1) + '" r="5"/><text class="bs-k-n" x="' + (x(d) + (l ? -8 : 8)).toFixed(1) + '" y="13"' + (l ? ' text-anchor="end"' : '') + '>' + n + '</text>'; }
    return o;
  }
  /* napis na sliki za deljenje (platno W × H, maketa je že izrisana) */
  function napisRazglednice(x, W, H, q) {
    var F = '"Space Grotesk",Inter,system-ui,sans-serif', I = 'Inter,system-ui,sans-serif', p = 72, g = x.createLinearGradient(0, H * .50, 0, H), t = povej(q); g.addColorStop(0, 'rgba(6,11,30,0)'); g.addColorStop(.42, 'rgba(6,11,30,.80)'); g.addColorStop(1, 'rgba(6,11,30,.97)'); x.fillStyle = g; x.fillRect(0, H * .50, W, H * .5);
    g = x.createLinearGradient(0, 0, 0, H * .17); g.addColorStop(0, 'rgba(6,11,30,.6)'); g.addColorStop(1, 'rgba(6,11,30,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .17);
    x.textBaseline = 'alphabetic'; x.textAlign = 'left'; x.fillStyle = '#fff'; x.font = '600 34px ' + I; x.fillText('Kraji brez sonca', p, 92); x.textAlign = 'right'; x.font = '500 30px ' + I; x.fillText('21. december', W - p, 92); x.textAlign = 'left';
    var s = 96; do { x.font = '700 ' + s + 'px ' + F; s -= 4; } while (x.measureText(q.ime).width > W - 2 * p); x.fillStyle = '#fff'; x.fillText(q.ime, p, H - 392);
    s = 170; do { x.font = '700 ' + s + 'px ' + F; s -= 4; } while (x.measureText(t.velika).width > W - 2 * p); x.fillStyle = '#ffd766'; x.fillText(t.velika, p - 6, H - 236); x.fillStyle = '#e6edf8'; x.font = '600 36px ' + I; x.fillText(q.brez ? (q.brez === q.his ? 'brez neposrednega sonca' : 'hiš brez neposrednega sonca') : 'sonca pri značilni hiši', p, H - 176);
    x.fillStyle = '#c9d5ea'; x.font = '500 30px ' + I; x.fillText(q.brez ? 'Zadnja dobi sonce ' + datum(q.b[q.b.length - 1], 1) : 'Izračun na podlagi reliefa', p, H - 78); x.textAlign = 'right'; x.fillStyle = '#ffe08a'; x.font = '600 32px ' + I; x.fillText('meteorec.si/brez-sonca', W - p, H - 78); x.textAlign = 'left';
  }
  if (typeof module !== 'undefined') { module.exports = api; return; }
  window.BrezSonca = api;

  var $ = function (id) { return document.getElementById(id); }, app = $('bs'); if (!app) return;
  if (/[?&]vdelava=1/.test(location.search)) document.documentElement.classList.add('bs-vdelava');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, ds = app.dataset, mob = Math.min(screen.width, screen.height) < 700, MO = window.MaketaOrodja;
  var P, N, Z, q = null, tocka = null, D0 = danes(Date.now()), dan = 0, cilj = DO, igra = false, vid = true, raf = 0, zadnji = 0, dpr = 1, kam = null, od = null, odT = 1, ro = 0, rp = 0, blizu = true, vw = 0, vh = 0, zDan = null, casi = [], slabo = 0;
  function json(u) { return fetch(u).then(function (r) { if (!r.ok) throw r.status; return r.json(); }); }

  json(ds.naselja).then(function (d) {
    P = d; N = pripravi(d); stevec(); try { Z = new window.Maketa($('bs-gl'), $('bs-ov')); Z.redko = mob; } catch (e) { app.classList.add('brez3d'); Z = null; if (window.console) console.warn(e); }
    var u = new URLSearchParams(location.search).get('kraj'), k = u && najdi(N, u); $('bs-moja').hidden = !navigator.geolocation;
    velikost(); new ResizeObserver(velikost).observe($('bs-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('bs-oder')); document.addEventListener('visibilitychange', kick);
    dan = still ? (D0 === null ? 0 : D0) : OD; izberi(k || najdi(N, ds.kraj), !!k, true);
  }).catch(function (e) { app.classList.add('brez3d'); $('bs-say').textContent = 'Podatkov ni bilo mogoče naložiti. Osvežite stran.'; if (window.console) console.warn(e); });

  function stevec() { var d = D0 === null ? 0 : D0, n = vSloveniji(P, d); document.querySelectorAll('[data-bs-danes]').forEach(function (e) { e.textContent = (d === 0 ? '21. decembra' : 'Danes, ' + datum(d, 1) + ',') + ' je v Sloveniji brez neposrednega sonca ' + his(n) + '.'; }); var s = $('bs-slo'); if (s) s.innerHTML = krivulja(function (k) { return vSloveniji(P, k); }, P.brez, 640, 230, d); }

  /* ── izbira kraja ── */
  function izberi(k, pisi, prvic, t) {                       // t: {lat, lon} točka obiskovalca
    if (!k) return; q = k; tocka = null; $('bs-kraj').value = pisi ? k.oznaka : ''; $('bs-say').textContent = ''; kartica(); document.querySelectorAll('#bs-izbor button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.kraj === k.slug ? 'true' : 'false'); });
    if (!Z) return; app.classList.add('nalaga'); $('bs-shrani').disabled = true; zDan = null; napisi(); var la = t ? t.lat : k.gla, lo = t ? t.lon : k.glo;
    return Z.nalozi(ds.ploscice, la, lo, ds.v).then(function (ok) {
      if (!ok) return; app.classList.remove('nalaga'); $('bs-shrani').disabled = false; app.classList.add('gotovo'); Z.kraji = sosedje(N, Z, k); if (t) pokaziTocko(0, 0, true);
      blizu = true; ro = rp = 0; od = dalec(vw / vh); odT = still ? 1 : 0; if (prvic) { cilj = D0 === null ? 0 : D0; igra = !still; } else if (!igra) { dan = D0 === null ? 0 : D0; }
      gumbi(); zDan = null; narisi(0); kick();
    }).catch(function (e) { app.classList.remove('nalaga'); $('bs-say').textContent = 'Makete te doline ni bilo mogoče naložiti.'; if (window.console) console.warn(e); });
  }
  function kartica() { var t = povej(q), d = D0 === null ? 0 : D0; $('bs-r-kraj').textContent = q.ime + (q.ime === q.obcina ? '' : ', občina ' + q.obcina); $('bs-r-vel').textContent = t.velika; $('bs-r-pod').textContent = t.pod; $('bs-r-opis').innerHTML = t.opis.map(function (s) { return '<p>' + s + '</p>'; }).join(''); $('bs-res').hidden = false; var s = $('bs-r-kriv'), o = $('bs-r-kriv-o'); o.hidden = !(q.brez > 1); if (q.brez > 1) s.innerHTML = krivulja(function (k) { return vSenci(q, k); }, q.brez, 460, 170, d); }

  /* ── potek ── */
  function velikost() { var r = $('bs-oder').getBoundingClientRect(); dpr = Math.min(window.devicePixelRatio || 1, mob ? 2 : 1.75); vw = Math.round(r.width); vh = Math.round(r.height); if (Z && Z.polje) narisi(0); }
  function kick() { if (!raf && (igra || odT < 1) && vid && !document.hidden && Z && Z.polje) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var dt = zadnji ? Math.min(.1, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 24) { casi.sort(function (a, b) { return a - b; }); if (casi[12] > 42 && slabo < 2) slabo++; casi = []; } } zadnji = ts;
    if (igra && odT > .35) { dan += dt * 8.5; if (dan >= cilj) { dan = cilj; igra = false; gumbi(); } } narisi(dt); if (igra || odT < 1) raf = requestAnimationFrame(okvir); else narisi(0);
  }
  function narisi(dt) {
    if (!Z || !Z.polje || !vw) return; if (odT < 1) odT = Math.min(1, odT + dt / 3.2); var as = vw / vh, h = blizu ? kamera(Z, 0, 0, as) : dalec(as); if (od && odT < 1) h = vmes(od, h, gl(odT)); kam = h;
    Z.render({ dan: Math.abs(dan), kam: { x: h.x, y: h.y, z: h.z, az: h.az + ro, p: cl(h.p + rp, -80, -8), d: h.d, fov: h.fov, dvig: h.dvig }, w: vw, h: vh, pr: dpr * (igra || odT < 1 ? [1, .75, .55][slabo] : 1), k: mob ? .95 : 1.05, moj: tocka && [tocka.x, tocka.y], zgoraj: mob ? 128 : 96, spodaj: 120 }); napisi();
  }
  function napisi() { var d = Math.round(dan); if (d === zDan) return; zDan = d; var n = vSenci(q, d), c = $('bs-cas'); $('bs-dat').textContent = datum(d); $('bs-stanje').textContent = d === D0 ? 'Danes' : d === 0 ? 'Zimski obrat, najnižje sonce' : d < 0 ? 'Sonce se spušča' : 'Sonce se vrača'; c.value = d; c.setAttribute('aria-valuetext', datum(d)); c.style.setProperty('--p', (d - OD) / (DO - OD) * 100 + '%'); $('bs-n').textContent = n; $('bs-n-e').textContent = plural(n, 'hiša', 'hiši', 'hiše', 'hiš') + ' brez sonca'; $('bs-n-k').textContent = q.ime + ', od ' + q.his; }
  function gumbi() { $('bs-play').innerHTML = igra ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Predvajaj</span>'; $('bs-danes').hidden = D0 === null; $('bs-pog').lastElementChild.textContent = blizu ? 'Vsa dolina' : 'Od blizu'; }
  $('bs-play').onclick = function () { if (igra) igra = false; else { if (dan >= DO - 1 || cilj < DO && dan >= cilj) dan = OD; cilj = DO; igra = true; } gumbi(); kick(); };
  $('bs-danes').onclick = function () { igra = false; dan = D0; gumbi(); narisi(0); };
  $('bs-cas').oninput = function () { igra = false; dan = +this.value; gumbi(); narisi(0); };
  $('bs-pog').onclick = function () { od = kam; odT = still ? 1 : 0; blizu = !blizu; ro = rp = 0; gumbi(); narisi(0); kick(); };
  if (!$('bs-oder').requestFullscreen) $('bs-cel').hidden = true;
  $('bs-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('bs-oder').requestFullscreen(); };

  /* vlečenje obrača, klik pove dan za točko */
  function pokaziTocko(X, Y, moja) {
    tocka = { x: X, y: Y }; var la = Z.lat + Y / 111195, lo = Z.lon + X / Z.kx, v = Z.polje.dan(la, lo); if (v === null) return; v &= 127;
    $('bs-say').textContent = (moja ? 'Na vaši lokaciji' : 'Na izbrani točki') + (v ? ' po izračunu sonca ni približno od ' + datum(-v + 1, 1) + ' do ' + datum(v, 1) + '.' : ' sonce po izračunu posije vsak dan v letu.') + ' Natančnost je okoli 45 m.'; $('bs-tocka').textContent = v ? 'Tu brez sonca do ' + datum(v, 1) : 'Tu sonce posije vsak dan'; $('bs-tocka').hidden = false;
  }
  (function () {
    var c = $('bs-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp, 0]; c.setPointerCapture(e.pointerId); });
    c.addEventListener('pointermove', function (e) { if (!p) return; p[4] = Math.max(p[4], Math.hypot(e.clientX - p[0], e.clientY - p[1])); if (p[4] < 6) return; ro = p[2] + (e.clientX - p[0]) * .25; if (e.pointerType === 'mouse') rp = cl(p[3] - (e.clientY - p[1]) * .12, -40, 20); if (!igra && odT >= 1) narisi(0); });
    c.addEventListener('pointerup', function (e) { if (p && p[4] < 6 && Z && Z.K) { var r = c.getBoundingClientRect(), t = Z.zadetek(Z.K, e.clientX - r.left, e.clientY - r.top, r.width, r.height); if (t) { pokaziTocko(t[0], t[1]); if (!igra) narisi(0); } } p = null; }); c.addEventListener('pointercancel', function () { p = null; });
  })();

  /* glasba: posnetek (A. Vivaldi, Zima, Largo), naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, glasbaPrej = false;
  function gumbGlasbe() { var g = $('bs-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('bs-zvok').onclick = zvok; else $('bs-zvok').hidden = true;
  document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { glasbaPrej = !glasba.paused; glasba.pause(); } else if (glasbaPrej) { glasbaPrej = false; zvok(); } });

  /* ── iskalnik, lokacija, deljenje ── */
  function skrij() { $('bs-tocka').hidden = true; }
  $('bs-kraj').oninput = function () { var L = predlogi(N || [], this.value, 12); $('bs-list').innerHTML = L.map(function (k) { return '<option value="' + k.oznaka + '">'; }).join(''); };
  $('bs-kraj').onfocus = function () { this.select(); };
  $('bs-kraj').onchange = function () { if (!N) return; var k = najdi(N, this.value) || predlogi(N, this.value, 1)[0]; if (!k) { if (this.value.trim()) $('bs-say').textContent = 'Tega naselja ne najdem. Preverite zapis ali uporabite svojo lokacijo.'; return; } if (k !== q) { skrij(); izberi(k, true); } };
  $('bs-form').onsubmit = function (e) { e.preventDefault(); q = null; $('bs-kraj').onchange(); if (!q) q = najdi(N, ds.kraj); $('bs-kraj').blur(); };
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-kraj]'); if (!a || a === app || !N) return; var k = najdi(N, a.dataset.kraj); if (!k) return; e.preventDefault(); skrij(); izberi(k, true); $('bs-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  $('bs-moja').onclick = function () { $('bs-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { var la = p.coords.latitude, lo = p.coords.longitude, b = najblizje(N, la, lo); if (b.km > 12) { $('bs-say').textContent = 'Lokacija je zunaj Slovenije, zato izračuna zanjo ni.'; return; } izberi(b.q, true, false, { lat: la, lon: lo }); }, function () { $('bs-say').textContent = 'Lokacije ni bilo mogoče prebrati. Naselje lahko vpišete.'; }, { timeout: 12000, maximumAge: 6e5 }); };
  function besedilo() { var t = povej(q); return q.brez ? q.ime + ': ' + (q.brez === q.his ? 'vse hiše so' : his(q.brez) + ' od ' + q.his + ' ' + plural(q.brez, 'je', 'sta', 'so', 'je')) + ' 21. decembra brez sonca. Kako je pri vas?' : q.ime + ': ' + t.velika + ' sonca na najkrajši dan. Kako je pri vas?'; }
  $('bs-deli').onclick = function () { var u = location.origin + location.pathname + '?kraj=' + q.slug, b = besedilo(); if (navigator.share) navigator.share({ title: 'Kraji brez sonca', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('bs-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('bs-say').textContent = u; }); };
  function razglednica(W, H) { var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = W; c.height = H; if (Z && Z.polje) { var k = kamera(Z, 0, 0, W / H); k.dvig = .30; k.d *= 1.05; Z.render({ dan: 0, kam: k, w: W, h: H, pr: 1, k: 1.9, zgoraj: 130, spodaj: 560 }); x.drawImage(Z.c, 0, 0); x.drawImage(Z.o, 0, 0); narisi(0); } else { x.fillStyle = '#14223f'; x.fillRect(0, 0, W, H); } napisRazglednice(x, W, H, q); return c; }
  $('bs-shrani').onclick = function () { razglednica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'brez-sonca-' + q.slug + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  api.razglednica = razglednica;
})();
