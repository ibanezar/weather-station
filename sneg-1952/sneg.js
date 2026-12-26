/* /sneg-1952/ — Sneg leta 1952 pred vašimi vrati: kako visoko bi vam segal sneg 15. februarja 1952. Podatki: kraji.json (karta in meritve ARSO, tools/build_sneg_1952.py).
   Čiste funkcije so v window.Sneg1952 (test: tools/test_sneg1952.mjs), prizor je v prizor.js. */
(function () {
  'use strict';
  var PRIKAZ = [1, 6, 15, 30, 60, 100, 160, 220];                              // cm v prizoru, kadar je znan samo razred s karte
  /* do kod seže sneg glede na telesno višino: spodnja meja deleža, del telesa (rodilnik) */
  var DELI = [[.03, 'gležnjev'], [.10, 'sredine meč'], [.21, 'kolen'], [.33, 'sredine stegen'], [.44, 'bokov'], [.55, 'pasu'], [.66, 'prsi'], [.77, 'ramen'], [.845, 'brade'], [.905, 'oči'], [.96, 'vrha glave'], [1, null]];
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function del(cm, visina) { var r = cm / visina, d = ''; for (var i = 0; i < DELI.length; i++) if (r >= DELI[i][0]) d = DELI[i][1]; return d; }      // '' = pod gležnji, null = čez glavo
  function kraj(D, i) { var k = D.kraji[i], m = D.meje[k[4]]; return { ime: k[0], m: k[3], razred: k[4], lo: m[0], hi: m[1], izm: k[5], prej: k[6], dan: k[7] || 15, cm: k[5] || PRIKAZ[k[4]] }; }
  function sneg(q) { return q.izm ? q.izm + ' cm' : q.razred === 0 ? 'manj kot 3 cm' : q.razred === 7 ? 'več kot 200 cm' : q.lo + '–' + q.hi + ' cm'; }
  /* stavek o človeku: ena vrednost ali razpon od–do */
  function segal(q, v) {
    if (!q.izm && q.razred === 0) return 'Snega skoraj ni bilo.'; var a = del(q.izm || (q.razred === 7 ? 200 : q.lo), v), b = del(q.izm || (q.razred === 7 ? 200 : q.hi), v);
    if (a === null) return 'Sneg bi vam segal čez glavo.'; if (!q.izm && q.razred === 7) return 'Sneg bi vam segal vsaj do ' + a + '.'; if (a === '' && b === '') return 'Sneg vam ne bi segal niti do gležnjev.'; if (a === b) return 'Sneg bi vam segal do ' + a + '.';
    if (a === '') return 'Sneg bi vam segal največ do ' + b + '.'; return 'Sneg bi vam segal od ' + a + (b === null ? ' pa čez glavo.' : ' do ' + b + '.');
  }
  function najdi(D, s) { s = goli(s || ''); if (!s) return -1; var p = -1; for (var i = 0; i < D.kraji.length; i++) { var g = goli(D.kraji[i][0]); if (g === s) return i; if (p < 0 && g.indexOf(s) === 0) p = i; } return p; }
  function najblizji(D, lat, lon) { var b = -1, m = 1e9; D.kraji.forEach(function (k, i) { var x = (k[2] - lon) * 77.2, y = (k[1] - lat) * 111.3, d = x * x + y * y; if (d < m) { m = d; b = i; } }); return { i: b, km: Math.sqrt(m) }; }
  /* rast snega: sekunde od začetka → cm; zadnjo tretjino se upočasni */
  function rast(T, od, d, tr) { var x = cl(T / tr, 0, 1); x = 1 - Math.pow(1 - x, 2.2); return od + (d - od) * x; }
  function napisi(D, i, v) { var q = kraj(D, i); return { kraj: q.ime, dan: q.dan + '. februarja 1952', vel: sneg(q), pod: segal(q, v), oseba: 'pri višini ' + v + ' cm', klic: 'Kaj pa vam? meteorec.si/sneg-1952', vir: (q.izm ? 'Meritev' : 'Karta') + ': ARSO. Prizor je ponazorjen.' }; }
  function skrci(x, t, font, px, w) { x.font = font.replace('$', px); while (x.measureText(t).width > w && px > 10) { px *= .95; x.font = font.replace('$', px); } return px; }
  function napisSlike(x, W, H, o) {
    var m = W / 1080, F = '700 $px "Space Grotesk",Inter,system-ui,sans-serif', I = '600 $px Inter,system-ui,sans-serif', l = 60 * m, w = W - 120 * m, g = x.createLinearGradient(0, 0, 0, H * .36); g.addColorStop(0, 'rgba(10,20,44,.94)'); g.addColorStop(.66, 'rgba(10,20,44,.84)'); g.addColorStop(1, 'rgba(10,20,44,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .36);
    g = x.createLinearGradient(0, H * .84, 0, H); g.addColorStop(0, 'rgba(10,20,44,0)'); g.addColorStop(1, 'rgba(10,20,44,.80)'); x.fillStyle = g; x.fillRect(0, H * .84, W, H * .16);
    x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff'; skrci(x, o.kraj, F, 104 * m, w); x.fillText(o.kraj, l - 4 * m, 120 * m); x.font = I.replace('$', 38 * m); x.fillText(o.dan, l, 172 * m); x.fillStyle = '#ffd766'; skrci(x, o.vel + ' snega', F, 96 * m, w); x.fillText(o.vel + (o.vel.indexOf('cm') > 0 ? ' snega' : ''), l - 3 * m, 270 * m); x.fillStyle = '#fff'; skrci(x, o.pod, I, 40 * m, w); x.fillText(o.pod, l, 326 * m);
    x.fillStyle = '#fff'; skrci(x, o.klic, I, 42 * m, w); x.fillText(o.klic, l, H - 82 * m); x.font = '500 ' + 24 * m + 'px Inter,system-ui,sans-serif'; x.fillText(o.vir, l, H - 40 * m);
  }
  var api = { PRIKAZ: PRIKAZ, DELI: DELI, del: del, kraj: kraj, sneg: sneg, segal: segal, najdi: najdi, najblizji: najblizji, rast: rast, napisi: napisi, napisSlike: napisSlike, goli: goli, skrci: skrci };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Sneg1952 = api;

  var app = document.getElementById('sn'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches;
  if (par.get('vdelava')) document.documentElement.classList.add('sn-vdelava');
  var D = null, Z = null, P = window.SnegPrizor, S = JSON.parse(ds.slike), moj = -1, Q = null, visina = cl(Math.round(+par.get('visina')) || +shrani('wx-visina') || 170, 60, 210), od = 0, T = 0, TR = 5.5, ura = 0, kaz = visina, zdaj = 0, vid = true, raf = 0, zad = 0, tece = false, nal = {};
  function shrani(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function im(u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { no(new Error(u)); }; i.src = u; }); }
  function vzemi(k) { return nal[k] || (nal[k] = im(typeof k === 'number' ? S[P.VIS[k]].replace('$', mob ? '-m' : '') : S[k]).then(function (i) { Z.dodaj(k, i); })); }
  /* sličice od začetka do cilja, po vrsti */
  function doCilja(a, b) { var p = P.par(a).a, q = P.par(b).b, L = []; for (var i = p; i <= q; i++) L.push(vzemi(i)); return Promise.all(L); }
  function pozeni() {
    if (!Q || !Z) return; od = Q.prej || 0; tece = false; T = 0; var c = Q; if (still) { od = Q.cm; }
    doCilja(od, Q.cm).then(function () { if (c !== Q) return; T = still ? TR : 0; tece = !still; zdaj = still ? Q.cm : od; stanje(); narisi(); kick(); });
  }
  function stanje() {
    if (!Q) return; var kon = T >= TR; $('sn-kje').textContent = Q.ime; $('sn-kdaj').textContent = (!kon && Q.prej ? 'Od 12. do ' : '') + Q.dan + '. februarja 1952'; $('sn-n').textContent = kon || !Q.prej ? sneg(Q) : '+' + (Q.izm - Q.prej) + ' cm';
    $('sn-izid').textContent = segal(Q, visina); $('sn-vis').textContent = visina + ' cm'; $('sn-visina').style.setProperty('--p', (visina - 60) / 150 * 100 + '%');
    $('sn-pod').textContent = Q.izm ? (Q.prej ? 'Izmerjeno. 12. februarja ga je bilo ' + Q.prej + '\u00a0cm.' : 'Izmerjeno.') : Q.razred === 0 ? 'Po karti ARSO. Marsikje drugje ga je bilo čez dva metra.' : 'Razpon po karti ARSO, meritve za ta kraj nimamo.';
  }
  function narisi() { if (!Z) return; var b = $('sn-oder').getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2), w = Math.round(b.width * d), h = Math.round(b.height * d), f = Math.min(1, 1600 / Math.max(w, h)); if (!w) return; Z.render({ w: Math.round(w * f), h: Math.round(h * f), cm: zdaj, visina: kaz, t: ura + 20, pada: still || !Q || Q.cm < 3 ? 0 : tece ? 1 : .55 }); }
  function kick() { if (!raf && vid && !document.hidden && Z && !still) { zad = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var d = zad ? Math.min(.1, (ts - zad) / 1000) : .016; zad = ts; ura += d; kaz += (visina - kaz) * Math.min(1, d * 9);
    if (tece) { T += d; zdaj = rast(T, od, Q.cm, TR); if (T >= TR) { T = TR; zdaj = Q.cm; tece = false; } stanje(); } narisi(); raf = requestAnimationFrame(okvir);
  }
  function izberi(i, tiho) { moj = i; Q = kraj(D, i); $('sn-kraj').value = Q.ime; $('sn-say').textContent = ''; T = 0; stanje(); pika(); pozeni(); if (!tiho) try { history.replaceState(null, '', location.pathname + '?kraj=' + goli(Q.ime)); } catch (e) { /* vdelava */ } }
  function pika() { var o = JSON.parse(ds.okvir), k = D.kraji[moj], p = $('sn-pika'); p.style.left = (k[2] - o[0]) / (o[2] - o[0]) * 100 + '%'; p.style.top = (o[3] - k[1]) / (o[3] - o[1]) * 100 + '%'; p.hidden = false; p.firstElementChild.textContent = Q.ime + ': ' + sneg(Q); var e = p.firstElementChild, w = p.parentNode.clientWidth, s = e.offsetWidth, x = parseFloat(p.style.left) / 100 * w; e.style.left = cl(-s / 2, -x, w - x - s) + 'px'; }

  fetch(ds.kraji).then(function (r) { return r.json(); }).then(function (d) {
    D = d; $('sn-kraji').innerHTML = D.kraji.map(function (k) { return '<option value="' + k[0] + '">'; }).join(''); var k = najdi(D, par.get('kraj')); if (k < 0) k = najdi(D, 'Ljubljana'); $('sn-visina').value = visina;
    try { Z = new P.Prizor($('sn-gl')); } catch (e) { izberi(k, true); throw e; }
    return Promise.all([vzemi('prag'), vzemi('odrasel'), vzemi('otrok'), vzemi(0), vzemi(1)]).then(function () { izberi(k, true); if (!still) zdaj = od; narisi(); app.classList.add('gotovo'); new ResizeObserver(narisi).observe($('sn-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('sn-oder')); });
  }).catch(function (e) { if (window.console) console.warn(e); app.classList.add('brez3d', 'gotovo'); if (!D) $('sn-say').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.'; });

  $('sn-play').onclick = function () { pozeni(); }; $('sn-visina').oninput = function () { visina = +this.value; shrani('wx-visina', visina); stanje(); if (still) { kaz = visina; narisi(); } };
  $('sn-form').onsubmit = function (e) { e.preventDefault(); if (!D) return; var k = najdi(D, $('sn-kraj').value); if (k < 0) { $('sn-say').textContent = 'Tega kraja ni med ' + D.kraji.length + ' kraji. Izberite najbližji večji kraj.'; return; } $('sn-kraj').blur(); izberi(k); };
  $('sn-kraj').onchange = function () { if (D && D.kraji.some(function (k) { return k[0] === $('sn-kraj').value; })) izberi(najdi(D, this.value)); };
  if (!navigator.geolocation) $('sn-moja').hidden = true; $('sn-moja').onclick = function () { $('sn-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { if (!D) return; var n = najblizji(D, p.coords.latitude, p.coords.longitude); if (n.km > 25) { $('sn-say').textContent = 'Videti je, da ste zunaj Slovenije. Kraj vpišite.'; return; } izberi(n.i); }, function () { $('sn-say').textContent = 'Lokacije ni mogoče dobiti. Kraj vpišite.'; }, { timeout: 9000 }); };
  $('sn-karta').onclick = function (e) { if (!D) return; var o = JSON.parse(ds.okvir), b = this.getBoundingClientRect(), n = najblizji(D, o[3] - (e.clientY - b.top) / b.height * (o[3] - o[1]), o[0] + (e.clientX - b.left) / b.width * (o[2] - o[0])); if (n.km > 14) return; izberi(n.i); };
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[data-kraj]'); if (!a || !D) return; e.preventDefault(); izberi(najdi(D, a.dataset.kraj)); $('sn-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  if (!$('sn-oder').requestFullscreen) $('sn-cel').hidden = true; $('sn-cel').onclick = function () { if (document.fullscreenElement) document.exitFullscreen(); else $('sn-oder').requestFullscreen(); };
  document.addEventListener('visibilitychange', kick);
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('sn-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('sn-zvok').onclick = zvok; else $('sn-zvok').hidden = true; document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  $('sn-deli').onclick = function () { if (!Q) return; var u = location.origin + location.pathname + '?kraj=' + goli(Q.ime), b = Q.ime + ', ' + Q.dan + '. februarja 1952: ' + sneg(Q) + (Q.razred || Q.izm ? ' snega. Kako visoko bi segal vam?' : ' snega. Kako je bilo pri vas?'); if (navigator.share) navigator.share({ title: 'Sneg leta 1952 pred vašimi vrati', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('sn-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('sn-say').textContent = u; }); };
  function kartica(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = w; c.height = h; if (Z) { Z.render({ w: w, h: h, cm: Q.cm, visina: visina, t: 26.2, pada: Q.cm < 3 ? 0 : .5 }); x.drawImage(Z.cv, 0, 0); narisi(); } else { x.fillStyle = '#1b2a4a'; x.fillRect(0, 0, w, h); } napisSlike(x, w, h, napisi(D, moj, visina)); return c; }
  $('sn-shrani').onclick = function () { if (!Q) return; doCilja(Q.cm, Q.cm).then(function () { kartica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'sneg-1952-' + goli(Q.ime) + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); }); };
  api.kartica = kartica; api.stanje = function () { return { kraj: Q && Q.ime, cm: zdaj, T: T, tece: tece, visina: visina }; };
})();
