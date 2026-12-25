/* /vincenc/ -- stran: letniki 1966–2025, sonce na 22. januar po vinorodnih krajih, napoved in slika za deljenje. Čiste funkcije so v window.Vincenc (test: tools/test_vincenc.mjs). */
(function () {
  'use strict';
  var URA = 36e5, SONCNO = 4.5, MES = ['januarja', 'februarja', 'marca', 'aprila', 'maja', 'junija', 'julija', 'avgusta', 'septembra', 'oktobra', 'novembra', 'decembra'];
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function st(v, n) { return v.toFixed(n === undefined ? 1 : n).replace('.', ',').replace('-', '−'); }
  function ur(h) { if (h === null) return 'ni podatka o soncu'; var n = Math.round(h); return h < .25 ? 'nič sonca' : h < .75 ? 'pol ure sonca' : n === 1 ? 'uro sonca' : n === 2 ? '2 uri sonca' : n < 5 ? n + ' ure sonca' : n + ' ur sonca'; }
  /* D: vincenc/podatki.json. leto(D, kraj, l) -> {leto, h, moz, tx, pad, sneg, ocena, opis, des, soncno, izid} */
  function leto(D, k, l) {
    var i = l - D.od, v = i >= 0 && i < D.kraji[k].sonce.length && D.kraji[k].sonce[i] !== null ? D.kraji[k] : null, o = D.ocene[l], des = o ? D.desetletja[Math.floor((l - 1966) / 10)] : null, h = v ? v.sonce[i] / 10 : null;
    var z = { leto: l, h: h, moz: D.kraji[k].dan, tx: v ? v.tx[i] : null, pad: v ? v.pad[i] / 10 : null, sneg: v ? v.sneg[i] : null, ocena: o ? o[0] : null, opis: o ? o[1] : null, des: des };
    z.soncno = h !== null && h >= SONCNO; z.dober = o ? o[0] > des + .001 : null;
    z.podravje = D.kraji[k].dezela === 'Podravje'; z.izid = h === null || !o || !z.podravje ? null : z.soncno ? (z.dober ? 'drzi' : 'nedrzi') : 'molci'; return z;
  }
  var IZID = { drzi: 'Pregovor drži', nedrzi: 'Pregovor ne drži', molci: 'Sonca ni bilo dovolj, pregovor molči' };
  function stop(t) { return st(t, 0).replace('−0', '0') + ' °C'; }
  function ucinek(z) { return z.ocena > z.des + .001 ? 'boljši od povprečja desetletja' : z.ocena < z.des - .001 ? 'slabši od povprečja desetletja' : 'povprečen za svoje desetletje'; }
  function gladina(o) { return o === null ? 0 : Math.max(.06, Math.min(.97, (o - 1.7) / 3.4)); }
  function videz(z) { var d = z.h === null ? .5 : Math.min(1, z.h / z.moz); return { obl: 1 - .94 * ss(.05, .85, d), dni: ss(.03, .5, d), sneg: z.sneg === null ? .2 : z.sneg < .5 ? 0 : .16 + .8 * ss(0, 12, z.sneg), vino: gladina(z.ocena), tok: ss(.18, .75, d) }; }
  /* napoved iz /snezak/vreme.bin: ure sonca 22. januarja po lokalnem času. Korak je 3 h; sonce sije, ko je neposredno sevanje nad 120 W/m² (WMO), delež iz povprečja koraka. */
  function napoved(w, danMs, lat, lon, sonce) {
    var h = 0, n = 0; for (var i = 0; i < w.T.length; i++) { var a = w.t0 + i * w.dt * URA; if (a < danMs - URA || a >= danMs + 23 * URA) continue; n++; var v = 0; for (var q = 0; q < 6; q++) if (sonce(a + (q + .5) * w.dt * URA / 6, lat, lon).v > 2) v++; if (v) h += w.dt * v / 6 * Math.min(1, w.dni[i] / (v / 6) / 420); }
    return n * w.dt >= 21 ? h : null;
  }
  function kamera(as, ro, rp) { var o = as < 1; return { az: Math.max(-16, Math.min(16, ro || 0)), p: Math.max(1.5, Math.min(16, 4 + (rp || 0))), d: o ? 9.4 : 9.4, fov: as < .7 ? 47 : as < 1 ? 44 : 40, x: o ? .72 : 1.1 + .5 * ss(1.3, 1.9, as), y: 2.35 }; }
  function mesaj(a, b, f) { var r = {}; Object.keys(a).forEach(function (k) { r[k] = a[k] + (b[k] - a[k]) * f; }); return r; }
  function najdi(D, s) { s = goli(s || ''); for (var i = 0; i < D.kraji.length; i++) if (goli(D.kraji[i].ime) === s) return i; return -1; }
  function napisRazglednice(x, W, H, o) {          // o: {z: leto(), kraj, ime}
    var m = W / 1080, z = o.z, F = '"Space Grotesk",Inter,system-ui,sans-serif', g = x.createLinearGradient(0, 0, 0, H * .30); g.addColorStop(0, 'rgba(12,18,44,.62)'); g.addColorStop(1, 'rgba(12,18,44,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .30);
    g = x.createLinearGradient(0, H * .70, 0, H); g.addColorStop(0, 'rgba(24,12,6,0)'); g.addColorStop(.45, 'rgba(24,12,6,.80)'); g.addColorStop(1, 'rgba(24,12,6,.90)'); x.fillStyle = g; x.fillRect(0, H * .70, W, H * .30);
    x.textAlign = 'left'; x.fillStyle = '#fff'; x.textBaseline = 'alphabetic'; x.font = '600 ' + 40 * m + 'px Inter,system-ui,sans-serif'; x.fillText((o.ime ? o.ime + ', ' : '') + 'letnik', 62 * m, 92 * m); x.font = '700 ' + 168 * m + 'px ' + F; x.fillText(z.leto, 54 * m, 246 * m);
    var y = H - 226 * m; x.font = '700 ' + 76 * m + 'px ' + F; var t = z.opis ? z.opis.charAt(0).toUpperCase() + z.opis.slice(1) : ur(z.h).charAt(0).toUpperCase() + ur(z.h).slice(1); while (x.measureText(t).width > W - 120 * m) x.font = x.font.replace(/([\d.]+)px/, function (_, n) { return n * .94 + 'px'; }); x.fillText(t, 60 * m, y);
    x.font = '600 ' + 37 * m + 'px Inter,system-ui,sans-serif'; var v = 'Na Vincenca, 22. januarja: ' + ur(z.h) + ' (' + o.kraj + ')'; while (x.measureText(v).width > W - 120 * m) x.font = x.font.replace(/([\d.]+)px/, function (_, n) { return n * .95 + 'px'; }); x.fillText(v, 62 * m, y + 66 * m);
    x.fillStyle = '#ffd766'; x.font = '700 ' + 37 * m + 'px Inter,system-ui,sans-serif'; x.fillText('Kakšen letnik ste vi? meteorec.si/vincenc', 62 * m, y + 128 * m);
    x.fillStyle = 'rgba(255,255,255,.82)'; x.font = '500 ' + 24 * m + 'px Inter,system-ui,sans-serif'; x.fillText(z.opis ? 'Ocena letnika: KGZS – Zavod Maribor, za Podravje. Sonce: izračun ERA5.' : 'Sonce: izračun ERA5.', 62 * m, y + 176 * m);
  }
  var api = { leto: leto, ucinek: ucinek, stop: stop, gladina: gladina, videz: videz, napoved: napoved, kamera: kamera, mesaj: mesaj, najdi: najdi, ur: ur, st: st, ss: ss, goli: goli, IZID: IZID, SONCNO: SONCNO, napisRazglednice: napisRazglednice };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Vincenc = api;

  var app = document.getElementById('vi'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches;
  if (par.get('vdelava')) document.documentElement.classList.add('vi-vdelava');
  var D = null, Z = null, k = 0, pripravljen = false, cas = 0, cilj = null, igra = false, raf = 0, zadnji = 0, vid = true, kak = mob ? .62 : .72, casi = [], ro = 0, rp = 0, vw = 0, vh = 0, t0 = performance.now(), izbran = null, A = 0, B = 0, nap = null;
  try { Z = new window.VincencPrizor.Prizor($('vi-gl')); } catch (e) { app.classList.add('brez3d'); if (window.console) console.warn(e); }
  fetch(ds.podatki).then(function (r) { if (!r.ok) throw new Error('podatki ' + r.status); return r.json(); }).then(function (d) {
    D = d; A = 1966; B = 2025; var c = $('vi-cas'); c.min = A; c.max = B; k = Math.max(0, najdi(D, par.get('kraj') || ds.kraj)); $('vi-kraj').value = k; var l = +par.get('letnik'); izbran = l >= D.od && l <= 2026 ? l : null; cas = izbran && izbran >= A && izbran <= B ? izbran : A; if (izbran) $('vi-leto').value = izbran;
    velikost(); new ResizeObserver(velikost).observe($('vi-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('vi-oder'));
    gumbi(); izpis(); napisi(); prenesiNapoved(); pocakaj();
  }).catch(function (e) { $('vi-say').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.'; if (window.console) console.warn(e); });
  /* prizor se prevaja v ozadju; besedilo, obrazec in napoved ne čakajo nanj */
  function pocakaj() {
    if (!Z) { app.classList.add('gotovo'); return; } if (!Z.nared()) { setTimeout(pocakaj, 80); return; }
    try { Z.pripravi(); } catch (e) { Z = null; app.classList.add('brez3d', 'gotovo'); if (window.console) console.warn(e); return; }
    pripravljen = true; narisi(); app.classList.add('gotovo'); igra = !still && !izbran && cilj === null; gumbi(); dejanje();
  }
  function velikost() { var b = $('vi-oder').getBoundingClientRect(); vw = Math.round(b.width); vh = Math.round(b.height); if (D) narisi(); }
  function kick() { if (!raf && vid && !document.hidden && D && !still && pripravljen) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var d = zadnji ? Math.min(.12, (ts - zadnji) / 1000) : .016;
    if (zadnji) { casi.push(ts - zadnji); if (casi.length > 14) { casi.sort(function (a, b) { return a - b; }); var m = casi[7]; if (m > 46 && kak > .28) kak *= .82; else if (m < 19 && kak < (mob ? .85 : 1)) kak *= 1.08; casi = []; } } zadnji = ts;
    if (igra) { cas += d / 1.5; if (cas >= B) { cas = B; igra = false; gumbi(); } } else if (cilj !== null) { var r = cilj - cas; cas += r * Math.min(1, d * 5); if (Math.abs(r) < .004) { cas = cilj; cilj = null; } }
    narisi(); if (igra || cilj !== null || performance.now() - nazadnje < 9000) raf = requestAnimationFrame(okvir);     // po dejanju se curek in vino gibljeta še nekaj sekund
  }
  var nazadnje = performance.now(); function dejanje() { nazadnje = performance.now(); kick(); if (still) narisi(); }
  function stanje() { var i = Math.min(B, Math.floor(cas + 1e-6)), f = cas - i, a = videz(leto(D, k, i)); if (f > .62 && i < B) a = mesaj(a, videz(leto(D, k, i + 1)), ss(.62, 1, f)); return a; }
  function vsebina() { var v = stanje(); return { sonce: { v: 13, az: 203 }, dni: v.dni, obl: v.obl, sneg: v.sneg, vino: v.vino, tok: v.tok, t: (performance.now() - t0) / 1000 }; }
  function narisi() {
    if (!D || !vw) return; var dp = Math.min(window.devicePixelRatio || 1, 2), giblje = !still && (igra || cilj !== null || performance.now() - nazadnje < 8800), f = Math.min(giblje ? dp * kak : dp, (giblje ? 1200 : 1900) / Math.max(vw, vh));
    if (Z && pripravljen) Z.render(Object.assign(vsebina(), { kam: kamera(vw / vh, ro, rp), w: vw * f, h: vh * f })); napisi();
  }
  var zn = ''; function napisi() {
    var l = Math.min(B, Math.floor(cas + .19 + 1e-6)), z = leto(D, k, l), c = $('vi-cas'); c.value = cas; c.style.setProperty('--p', (cas - A) / (B - A) * 100 + '%'); if (zn === l + '|' + k) return; zn = l + '|' + k;
    $('vi-dat').textContent = l; $('vi-stanje').textContent = ur(z.h) + (z.h === null ? '' : ' na Vincenca'); $('vi-vr').textContent = D.kraji[k].ime + (z.tx === null ? '' : ', ' + stop(z.tx)); $('vi-n').textContent = st(z.ocena).replace(',0', ''); $('vi-n-k').textContent = z.opis; var i = $('vi-izid'); i.textContent = z.izid ? IZID[z.izid] : ''; i.className = 'vi-izid ' + (z.izid || ''); c.setAttribute('aria-valuetext', l + ', ' + ur(z.h) + ', letnik ' + z.opis);
  }
  function gumbi() { $('vi-play').innerHTML = igra ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Ustavi</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Predvajaj</span>'; }
  $('vi-play').onclick = function () { if (!D) return; if (igra) igra = false; else { if (still) { cas = cas >= B ? A : Math.floor(cas) + 1; narisi(); return; } if (cas >= B - .01) cas = A; cilj = null; igra = true; } gumbi(); dejanje(); };
  $('vi-cas').oninput = function () { igra = false; cilj = null; cas = +this.value; gumbi(); dejanje(); }; $('vi-cas').onchange = function () { cilj = Math.round(cas); if (still) { cas = cilj; cilj = null; } dejanje(); };
  if (!$('vi-oder').requestFullscreen) $('vi-cel').hidden = true; $('vi-cel').onclick = function () { document.fullscreenElement ? document.exitFullscreen() : $('vi-oder').requestFullscreen(); };
  document.addEventListener('visibilitychange', kick);
  (function () { var c = $('vi-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; ro = Math.max(-16, Math.min(16, p[2] - (e.clientX - p[0]) * .08)); if (e.pointerType === 'mouse') rp = Math.max(-2.5, Math.min(12, p[3] + (e.clientY - p[1]) * .05)); dejanje(); }); c.addEventListener('pointerup', function () { p = null; }); c.addEventListener('pointercancel', function () { p = null; }); })();
  /* glasba: naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('vi-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('vi-zvok').onclick = zvok; else $('vi-zvok').hidden = true;
  document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  /* ── vaš letnik ── */
  function izpis() {
    if (!izbran) { $('vi-res').hidden = true; return; } var z = leto(D, k, izbran), kr = D.kraji[k].ime; $('vi-res').hidden = false; $('vi-r-kraj').textContent = 'Letnik ' + izbran; $('vi-r-vel').textContent = z.opis ? z.opis.charAt(0).toUpperCase() + z.opis.slice(1) : ur(z.h).charAt(0).toUpperCase() + ur(z.h).slice(1);
    $('vi-r-pod').textContent = z.opis ? 'Ocena ' + st(z.ocena).replace(',0', '') + ' od 5, ' + ucinek(z) + '.' : 'Redne ocene letnikov, ki jih uporabljamo, se začnejo z letom 1966.';
    var p = z.h === null ? ['Za ta dan nimamo podatka o soncu.'] : ['Vincencevo, ' + kr + ': ' + ur(z.h) + ', najvišja temperatura ' + stop(z.tx) + (z.sneg >= 1 ? (z.sneg < 5 ? ', na tleh malo snega' : ', na tleh sneg') : '') + '.']; if (z.izid) p.push(z.izid === 'molci' ? 'Za sončen dan štejemo vsaj ' + st(SONCNO) + ' ure sonca, zato pregovor za to leto ni ničesar obljubljal.' : IZID[z.izid] + ': sonce je obljubilo dobro vino, letnik pa je bil ' + ucinek(z) + '.'); if (z.opis && !z.podravje) p.push('Ocena velja za Podravje, zato pregovora s soncem v kraju ' + kr + ' ne primerjamo.'); $('vi-r-opis').innerHTML = p.map(function (s) { return '<p>' + s + '</p>'; }).join('');
  }
  function izberi() { var l = Math.round(+$('vi-leto').value); if (!(l >= D.od && l <= 2026)) { $('vi-say').textContent = 'Vpišite letnico od ' + D.od + ' do 2026.'; return; } $('vi-say').textContent = ''; izbran = l; igra = false; gumbi(); if (l >= A && l <= B) { if (still) cas = l; else { cas = Math.max(A, l - 1.2); cilj = l; } } izpis(); dejanje(); }
  $('vi-form').onsubmit = function (e) { e.preventDefault(); if (!D) return; izberi(); $('vi-leto').blur(); };
  $('vi-kraj').onchange = function () { if (!D) return; k = +this.value; zn = ''; izpis(); napovej(); dejanje(); };
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-letnik]'); if (!a || !D) return; e.preventDefault(); $('vi-leto').value = a.dataset.letnik; izberi(); $('vi-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  function ime() { return $('vi-ime').value.trim().slice(0, 24); }
  $('vi-deli').onclick = function () { var z = leto(D, k, izbran), u = location.origin + location.pathname + '?letnik=' + izbran + '&kraj=' + goli(D.kraji[k].ime), b = (ime() ? ime() + ', letnik ' : 'Letnik ') + izbran + (z.opis ? ': ' + z.opis : '') + '. Na Vincenca: ' + ur(z.h) + '. Kakšen letnik ste vi?'; if (navigator.share) navigator.share({ title: 'Kakšen letnik ste?', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('vi-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('vi-say').textContent = u; }); };
  function razglednica(w, h) { var c = document.createElement('canvas'), x = c.getContext('2d'), z = leto(D, k, izbran); c.width = w; c.height = h; if (Z) { var v = videz(z); if (z.ocena === null) v.vino = .55; Z.render({ sonce: { v: 13, az: 203 }, dni: v.dni, obl: v.obl, sneg: v.sneg, vino: v.vino, tok: v.tok, t: 1, kam: kamera(w / h), w: w * 1.5, h: h * 1.5 }); x.imageSmoothingQuality = 'high'; x.drawImage(Z.platno, 0, 0, w, h); narisi(); } else { x.fillStyle = '#7a4a12'; x.fillRect(0, 0, w, h); } napisRazglednice(x, w, h, { z: z, kraj: D.kraji[k].ime, ime: ime() }); return c; }
  $('vi-shrani').onclick = function () { razglednica(1080, 1350).toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'letnik-' + izbran + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
  api.razglednica = razglednica;
  /* ── napoved za letošnji 22. januar: ista datoteka kot /snezak/ ── */
  function vincenc() { var d = new Date(), l = d.getUTCFullYear(); if (d.getTime() > Date.UTC(l, 0, 23)) l++; return Date.UTC(l, 0, 22); }
  function prenesiNapoved() { var v = vincenc(); if (v - Date.now() > 14.5 * 864e5 || !window.SnezakModel) { napovej(); return; } fetch('/snezak/vreme.bin', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw 0; return r.arrayBuffer(); }).then(function (b) { nap = window.SnezakModel.beri(b); if (Date.now() - nap.osvezeno > 60 * URA) nap = null; napovej(); }).catch(napovej); }
  function napovej() {
    var v = vincenc(), l = new Date(v).getUTCFullYear(), n = Math.ceil((v - Date.now()) / 864e5), e = $('vi-nap'); if (!e) return;
    if (!nap) { e.textContent = n > 14 ? 'Napoved za 22. januar ' + l + ' bo tu od 8. januarja naprej. Do takrat je še ' + n + ' dni.' : 'Sveže napovedi trenutno ni.'; return; }
    var u = D.kraji.map(function (q) { return { ime: q.ime, h: napoved(nap.kraj(q.i), v, q.lat, q.lon, window.SnezakModel.sonce) }; }); if (u[k].h === null) { e.textContent = 'Napoved še ne sega do 22. januarja ' + l + '.'; return; }
    e.innerHTML = '<b>' + D.kraji[k].ime + ': ' + ur(u[k].h) + '.</b> ' + (u[k].h >= SONCNO ? 'Po pregovoru se obeta dobro vino.' : 'Za pregovor premalo.') + (n > 6 ? ' Napoved za toliko dni naprej je še zelo negotova.' : ''); $('vi-nap-t').innerHTML = u.sort(function (a, b) { return b.h - a.h; }).map(function (q) { return '<tr><th>' + q.ime + '</th><td class="st">' + ur(q.h) + '</td></tr>'; }).join(''); $('vi-nap-o').hidden = false;
  }
})();
