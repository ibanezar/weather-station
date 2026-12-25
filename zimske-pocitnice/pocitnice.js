/* /zimske-pocitnice/ — kdo je imel med zimskimi počitnicami več sonca: vzhod ali zahod? 2013–2026 in letos.
   Čiste funkcije so v window.Pocitnice (test: tools/test_pocitnice.mjs), prizor je v prizor.js. Zgodovina: leta.json (izračun ERA5, tools/pocitnice_podatki.mjs), letos: napoved.json (tools/pocitnice_napoved.py, dnevno v februarju). */
(function () {
  'use strict';
  var DAN = 864e5, URA = 36e5, LETOS = 2027, STRAN = ['vzhod', 'zahod'], DNI = ['ponedeljek', 'torek', 'sreda', 'četrtek', 'petek'], MES = ['januarja', 'februarja', 'marca'];
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function ss(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function mix(a, b, t) { return a + (b - a) * t; }
  function goli(s) { return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  /* prvi teden se začne tretji ponedeljek v februarju (izjema 2023); v sodih letih ga ima zahod, v lihih vzhod (8. člen pravilnika) */
  function prvi(y) { if (y === 2023) return Date.UTC(2023, 0, 30); var d = new Date(Date.UTC(y, 1, 1)).getUTCDay(); return Date.UTC(y, 1, 1 + (8 - d) % 7 + 14); }
  function teden(y, st) { return prvi(y) + ((y % 2 === 0) === (st === 1) ? 0 : 7 * DAN); }
  function iso(ms) { return new Date(ms).toISOString().slice(0, 10); }
  function termin(y, st) { var a = new Date(teden(y, st)), b = new Date(+a + 4 * DAN), i = a.getUTCMonth() === b.getUTCMonth(); return a.getUTCDate() + '.' + (i ? '–' : ' ' + MES[a.getUTCMonth()] + '–') + b.getUTCDate() + '. ' + MES[b.getUTCMonth()]; }
  function koda(c) { var v = c - 48; return { h: (v & 31) / 2, mokro: !!(v & 32), sneg: !!(v & 64) }; }
  /* vreme kraja i v j-tem dnevu njegovih počitnic leta y; null = za ta dan še ni napovedi. N = napoved.json: {dnevi: [ISO], z: [koda na dan], tx: […]} */
  function dan(D, N, i, y, j) { if (y <= D.do) return koda(D.kraji[i][6].charCodeAt((y - D.od) * 5 + j)); if (!N) return null; var k = N.dnevi.indexOf(iso(teden(y, D.kraji[i][5]) + j * DAN)); return k < 0 ? null : koda(N.z[i].charCodeAt(k)); }
  /* izid leta: ur = povprečje ur sonca na kraj po straneh, dni = koliko dni je že znanih, zmaga 0/1 ali −1 (nepopolno ali izenačeno na desetinko) */
  function izid(D, y, N) {
    var s = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]], n = [0, 0], dni = [5, 5], sn = [0, 0]; D.kraji.forEach(function (k, i) { var t = k[5]; n[t]++; for (var j = 0; j < 5; j++) { var q = dan(D, N, i, y, j); if (!q) { dni[t] = Math.min(dni[t], j); continue; } s[t][j] += q.h; sn[t] += q.sneg ? 1 : 0; } });
    var ur = [0, 1].map(function (t) { return s[t].slice(0, dni[t]).reduce(function (a, b) { return a + b; }, 0) / n[t]; }), cel = dni[0] === 5 && dni[1] === 5, d = Math.round(ur[0] * 10) - Math.round(ur[1] * 10);
    return { leto: y, ur: ur, poDnevih: [0, 1].map(function (t) { return s[t].map(function (v) { return v / n[t]; }); }), dni: dni, sneg: [0, 1].map(function (t) { return dni[t] ? sn[t] / n[t] / dni[t] : 0; }), popoln: cel, zmaga: !cel || !d ? -1 : d > 0 ? 0 : 1 };
  }
  function rezultat(D) { var r = [0, 0]; for (var y = D.od; y <= D.do; y++) { var z = izid(D, y).zmaga; if (z >= 0) r[z]++; } return r; }
  /* kraj: ure sonca med svojimi počitnicami in v tednu, ko je počitnice imela druga stran */
  function kraj(D, i, y) { var k = D.kraji[i], u = 0, m = 0, s = 0, q; for (var j = 0; j < 5; j++) { q = dan(D, null, i, y, j); u += q.h; m += q.mokro ? 1 : 0; s += q.sneg ? 1 : 0; } var o = (k[7].charCodeAt(y - D.od) - 48) / 2; return { leto: y, ur: u, drugi: o, mokri: m, sneg: s, tx: k[8].charCodeAt(y - D.od) - 100, zadel: u > o }; }
  function zadetki(D, i) { var r = []; for (var y = D.od; y <= D.do; y++) if (kraj(D, i, y).zadel) r.push(y); return r; }
  /* polja vremena za prizor: 5 dni in povprečje tedna; dan brez podatka je svetel in suh */
  function polja(D, y, N) { var n = D.kraji.length, P = [], j, i, c = new Float32Array(n * 3); for (j = 0; j < 5; j++) { var v = new Float32Array(n * 3); for (i = 0; i < n; i++) { var q = dan(D, N, i, y, j), a = q ? cl(q.h / 9.2, 0, 1) : .8, b = q && q.sneg ? 1 : 0, m = q && q.mokro ? 1 : 0; v[i * 3] = a; v[i * 3 + 1] = b; v[i * 3 + 2] = m; c[i * 3] += a / 5; c[i * 3 + 1] += b / 5; c[i * 3 + 2] += m / 5; } P.push(v); } for (i = 0; i < n; i++) c[i * 3 + 2] = c[i * 3 + 2] > .55 ? c[i * 3 + 2] : 0; P.push(c); return P; }
  /* potek predvajanja: T sekunde, uvod = prelom Slovenije na začetku; j = koliko dni je mimo (0–5) */
  var UVOD = 3, NA_DAN = 1.25, KONEC = 1.4;
  function dolzina(uvod) { return (uvod ? UVOD : .5) + 5 * NA_DAN + KONEC; }
  function potek(T, uvod) { var a = uvod ? UVOD : .5; return { raz: uvod ? ss(.8, 2.7, T) : 1, j: cl((T - a) / NA_DAN, 0, 5), stevec: uvod ? ss(2.4, 3, T) : 1, konec: ss(a + 5 * NA_DAN, a + 5 * NA_DAN + .8, T) }; }
  function doDne(I, t, j) { var s = 0; for (var k = 0; k < 5; k++) s += (k < I.dni[t] ? I.poDnevih[t][k] : 0) * cl(j - k, 0, 1); return s; }
  function dvig(a, b) { var d = 11 * Math.tanh((a - b) / 9); return [d, -d]; }
  function vmes(P, j, out) { var a = Math.min(4, Math.floor(j)), f = ss(.70, 1, j - a), A = P[a], B = P[a + 1]; if (j >= 5) { A = B = P[5]; f = 0; } for (var i = 0; i < out.length; i++) out[i] = A[i] + (B[i] - A[i]) * f; return out; }
  function st1(v) { return v.toFixed(1).replace('.', ','); }
  function ure(v) { return v % 1 ? st1(v) + ' ure' : v + ' ' + plural(v, 'ura', 'uri', 'ure', 'ur'); }
  function najdi(D, s) { s = goli(s || ''); if (!s) return -1; var p = -1; for (var i = 0; i < D.kraji.length; i++) { var g = goli(D.kraji[i][0]); if (g === s) return i; if (p < 0 && g.indexOf(s) === 0) p = i; } return p; }
  function najblizji(D, lat, lon) { var b = -1, m = 1e9; D.kraji.forEach(function (k, i) { var x = (k[2] - lon) * 77.2, y = (k[1] - lat) * 111.3, d = x * x + y * y; if (d < m) { m = d; b = i; } }); return { i: b, km: Math.sqrt(m) }; }
  function mesaj(a, b, t) { var r = {}; ['x', 'y', 'z', 'az', 'p', 'd', 'fov', 'sh'].forEach(function (k) { r[k] = k === 'd' ? Math.exp(mix(Math.log(a.d), Math.log(b.d), t)) : mix(a[k], b[k], t); }); return r; }
  function stevca(I, u, a) { return [0, 1].map(function (t) { return { v: st1(u[t]), e: I.dni[t] < 5 && I.dni[t] > 0 ? 'ure sonca do ' + ['', 'ponedeljka', 'torka', 'srede', 'četrtka'][I.dni[t]] : 'ure sonca', n: STRAN[t].toUpperCase(), a: I.dni[t] ? a : 0, z: I.zmaga === t }; }); }
  function skrci(x, t, font, px, w) { x.font = font.replace('$', px); while (x.measureText(t).width > w && px > 10) { px *= .95; x.font = font.replace('$', px); } return px; }
  function napisSlike(x, W, H, o) {
    var m = W / 1080, F = '700 $px "Space Grotesk",Inter,system-ui,sans-serif', I = '600 $px Inter,system-ui,sans-serif', g = x.createLinearGradient(0, 0, 0, H * .32), l = 60 * m, w = W - 120 * m; g.addColorStop(0, 'rgba(8,22,50,.86)'); g.addColorStop(.6, 'rgba(8,22,50,.5)'); g.addColorStop(1, 'rgba(8,22,50,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .32);
    g = x.createLinearGradient(0, H * .66, 0, H); g.addColorStop(0, 'rgba(8,22,50,0)'); g.addColorStop(.5, 'rgba(8,22,50,.84)'); g.addColorStop(1, 'rgba(8,22,50,.94)'); x.fillStyle = g; x.fillRect(0, H * .66, W, H * .34);
    x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff'; skrci(x, o.kraj, F, 118 * m, w); x.fillText(o.kraj, l - 4 * m, 142 * m); skrci(x, o.zg, I, 42 * m, w); x.fillText(o.zg, l, 206 * m);
    var y = H - 232 * m; skrci(x, o.vel, F, 84 * m, w); x.fillText(o.vel, l - 2 * m, y); skrci(x, o.pod, I, 38 * m, w); x.fillText(o.pod, l, y + 62 * m); x.fillStyle = '#ffd766'; skrci(x, o.klic, I, 38 * m, w); x.fillText(o.klic, l, y + 124 * m); x.fillStyle = 'rgba(255,255,255,.84)'; x.font = '500 ' + 24 * m + 'px Inter,system-ui,sans-serif'; x.fillText(o.vir, l, y + 174 * m);
  }
  function napisi(D, k) { var n = zadetki(D, k).length, v = D.do - D.od + 1; return { kraj: D.kraji[k][0], zg: 'Zimske počitnice, ' + STRAN[D.kraji[k][5]], vel: n + '-krat smo zadeli sonce', pod: 'V ' + v + ' letih je bil naš teden ' + n + '-krat bolj sončen od drugega.', klic: 'Kaj pa pri vas? meteorec.si/zimske-pocitnice', vir: 'Od leta ' + D.od + '. Izračun ERA5, ne meritev.' }; }
  /* slika za deljenje: plošča kraja iz zadnjega leta, ko je njegov teden zmagal */
  function kartica(Z, D, x, W, H, k) { var n = zadetki(D, k), l = n.length ? n[n.length - 1] : D.do, J = izid(D, l), v = dvig(J.ur[0], J.ur[1]), c = window.PocitnicePrizor.pogled(W / H, .4, .17, .24); Z.nastavi(polja(D, l)[5]); Z.render({ w: W, h: H, k: 2.2, gs: 1.3, t: 4, raz: 1, sklad: 1, dv: v, zmaga: J.zmaga, kam: c, moj: k, kraji: [], stevec: stevca(J, J.ur, 0) }); x.imageSmoothingQuality = 'high'; x.drawImage(Z.glc, 0, 0, W, H); x.drawImage(Z.ovc, 0, 0); napisSlike(x, W, H, napisi(D, k)); }
  function stavek(I) { var a = STRAN[I.zmaga], r = Math.abs(Math.round(I.ur[0] * 10) - Math.round(I.ur[1] * 10)) / 10; return I.zmaga < 0 ? '' : a.charAt(0).toUpperCase() + a.slice(1) + (r < 1 ? ' za las: ' + st1(r) + ' ure' : ': ' + st1(r) + ' ure') + ' več sonca.'; }
  var api = { prvi: prvi, teden: teden, termin: termin, iso: iso, dan: dan, izid: izid, rezultat: rezultat, kraj: kraj, zadetki: zadetki, polja: polja, potek: potek, dolzina: dolzina, doDne: doDne, dvig: dvig, vmes: vmes, stevca: stevca, st1: st1, ure: ure, najdi: najdi, najblizji: najblizji, mesaj: mesaj, goli: goli, ss: ss, stavek: stavek, napisi: napisi, napisSlike: napisSlike, kartica: kartica, STRAN: STRAN, DNI: DNI, LETOS: LETOS, DAN: DAN };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return; window.Pocitnice = api;

  var app = document.getElementById('zp'); if (!app) return;
  var $ = function (i) { return document.getElementById(i); }, ds = app.dataset, par = new URLSearchParams(location.search), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches, mob = window.matchMedia('(max-width:760px)').matches;
  if (par.get('vdelava')) document.documentElement.classList.add('zp-vdelava');
  var MESTA = ['Ljubljana', 'Maribor', 'Koper', 'Celje', 'Kranj', 'Novo mesto', 'Murska Sobota', 'Nova Gorica', 'Kočevje', 'Velenje', 'Postojna', 'Ptuj', 'Krško', 'Bovec', 'Slovenj Gradec', 'Trbovlje'], mesta = [];
  var D = null, N = null, Z = null, raf = 0, zadnji = 0, vid = true, kak = mob ? .62 : .78, casi = [], ro = 0, rp = 0, vw = 0, vh = 0, t0 = performance.now(), nazadnje = performance.now();
  var L = 0, I = null, PO = null, tece = false, T = 0, uvod = false, moj = -1, V = null, dv = [0, 0], kam = null, kamOd = null, kamT = 1, uSt = [0, 0], dnevi = -1;
  var im = function (u) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { no(new Error(u)); }; i.src = u; }); };
  var now = function () { var c = par.get('cas'); return c ? Date.parse(c) : Date.now(); };                                   // ?cas= je za preizkus in posnetke
  Promise.all([fetch(ds.leta).then(function (r) { if (!r.ok) throw new Error('leta ' + r.status); return r.json(); }), fetch(ds.napoved, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })]).then(function (a) {
    D = a[0]; N = a[1]; if (N && (!N.dnevi || !N.dnevi.length || N.leto !== LETOS)) N = null; if (N && now() - N.osvezeno * 6e4 > 3 * DAN && N.dnevi.length < 10) N = null; mesta = (mob ? MESTA.filter(function (m, i) { return i < 4 || i === 5 || i === 6 || i === 8 || i === 13; }) : MESTA).map(function (m) { return najdi(D, m); });
    $('zp-cas').max = N ? LETOS : D.do; $('zp-letos').hidden = !N; $('zp-kraji').innerHTML = D.kraji.map(function (k) { return '<option value="' + k[0] + '">'; }).join('');
    var l = +par.get('leto'); nastavi(l >= D.od && l <= +$('zp-cas').max ? l : N ? LETOS : D.do); var k = najdi(D, par.get('kraj')); if (k >= 0) izberi(k, true); else izpis();
    velikost(); new ResizeObserver(velikost).observe($('zp-oder')); if (window.IntersectionObserver) new IntersectionObserver(function (e) { vid = e[0].isIntersecting; kick(); }).observe($('zp-oder'));
    var m = mob ? '-m' : ''; return Promise.all([im(ds.barva.replace('$', m)), im(ds.relief.replace('$', m)), im(ds.visine), im(ds.strani), fetch(ds.rob).then(function (r) { return r.json(); })]);
  }).then(function (i) {
    Z = new window.PocitnicePrizor.Prizor($('zp-gl'), $('zp-ov'), D.kraji, { barva: i[0], relief: i[1], visine: i[2], strani: i[3] }, i[4]);
    V = new Float32Array(D.kraji.length * 3); V.set(PO[5]); Z.nastavi(V); if (!still && moj < 0 && !par.get('leto')) pozeni(true); else mir(); app.classList.add('gotovo'); narisi(); dejanje();
  }).catch(function (e) { if (window.console) console.warn(e); app.classList.add('brez3d', 'gotovo'); if (!D) $('zp-say').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite pozneje.'; });

  function nastavi(l) { L = l; I = izid(D, l, N); PO = polja(D, l, N); $('zp-cas').value = l; $('zp-letos').setAttribute('aria-pressed', l === LETOS); glava(); if (!tece) { uSt = I.ur.slice(); napoved(); } }
  function glava() {
    $('zp-leto').textContent = L; $('zp-ter').innerHTML = [0, 1].sort(function (a, b) { return teden(L, a) - teden(L, b); }).map(function (t) { return '<span class="s' + t + '">' + STRAN[t] + '</span> ' + termin(L, t); }).join('<br>') + (L > D.do ? '<br>' + (now() + URA > Math.max(teden(L, 0), teden(L, 1)) + 5 * DAN ? 'model' : 'napoved') : '');
    var r = rezultat(D), c = $('zp-cas'), a = +c.min, b = +c.max; $('zp-rez').innerHTML = '<span class="s0">' + r[0] + '</span> : <span class="s1">' + r[1] + '</span>'; c.style.setProperty('--p', (c.value - a) / (b - a) * 100 + '%'); c.setAttribute('aria-valuetext', L + ', vzhod ' + st1(I.ur[0]) + ', zahod ' + st1(I.ur[1]) + ' ure sonca');
  }
  function napoved() { var e = $('zp-izid'), t; if (tece) return; if (I.popoln) t = stavek(I) || 'Izenačeno na desetinko ure.'; else t = 'Napoved še ne sega čez obe počitnici, zato zmagovalca še ni.'; e.textContent = t; }
  function pozeni(z) { tece = true; uvod = z; T = 0; dnevi = -1; if (moj >= 0) { premik(); moj = -1; $('zp-slo').hidden = true; izpis(); } gumbi(); $('zp-izid').textContent = z ? 'Počitnice imamo ločeno.' : ''; dejanje(); }
  function mir() { tece = false; uSt = I ? I.ur.slice() : [0, 0]; gumbi(); napoved(); dejanje(); }
  function giblje() { return tece || kamT < 1 || performance.now() - nazadnje < 15000; }
  function tik(d) {
    var P = null, e = 1 - Math.exp(-d * 5), c, k; if (tece) { T += d; P = potek(T, uvod); uSt = [doDne(I, 0, P.j), doDne(I, 1, P.j)]; vmes(PO, P.j, V); Z.nastavi(V); c = Math.min(4, Math.floor(P.j)); if (P.j > 0 && c !== dnevi) { dnevi = c; $('zp-izid').textContent = DNI[c].charAt(0).toUpperCase() + DNI[c].slice(1); } if (T >= dolzina(uvod)) { mir(); } }
    else { var naj = 0; for (k = 0; k < V.length; k++) { c = PO[5][k] - V[k]; naj = Math.max(naj, Math.abs(c)); V[k] += c * e; } if (naj > .004) Z.nastavi(V); }
    var q = I.dni[0] && I.dni[1] && (I.popoln || tece) ? dvig(uSt[0], uSt[1]) : [0, 0]; dv[0] += (q[0] - dv[0]) * e; dv[1] += (q[1] - dv[1]) * e; if (kamT < 1) kamT = Math.min(1, kamT + d / 1.5); return P;
  }
  function kamKraj(k) { var K = Z.K[k], t = D.kraji[k][5], s = vw / vh < 1 ? 1 : 0, o = s ? [t ? 35 : -51, t ? -69 : 65] : [t ? -11 : 11, t ? -3 : 3]; return { x: K[0] + o[0], y: K[1] + o[1], z: dv[t] + 6, az: 8, p: -25, d: s ? 150 : 112, fov: 30, sh: .12 }; }
  function kamZdaj() { var as = vw / vh, vrh = (vw < 500 ? 118 : vw < 760 ? 92 : 40) / vh, dno = (vw < 760 ? 138 : 120) / vh, c = moj >= 0 ? kamKraj(moj) : window.PocitnicePrizor.pogled(as, .5 + .5 * Math.sin((performance.now() - t0) / 9000), vrh, dno); if (kamOd && kamT < 1) c = mesaj(kamOd, c, ss(0, 1, kamT)); kam = Object.assign({}, c); c.az += ro; c.p = cl(c.p + rp, -75, -8); return c; }
  function premik() { kamOd = kam; kamT = still || !kam ? 1 : 0; ro = rp = 0; }
  function stanje(P) { return { t: (performance.now() - t0) / 1000, raz: P ? P.raz : 1, sklad: vw / vh < 1 ? 1 : 0, dv: dv, zmaga: tece ? -1 : I.zmaga, kam: kamZdaj(), moj: moj, kraji: mesta, plasti: mob ? 9 : 12, stevec: moj >= 0 ? [] : stevca(tece ? Object.assign({}, I, { zmaga: P && P.konec > .5 ? I.zmaga : -1 }) : I, uSt, P ? P.stevec : 1) }; }
  function narisi(P) { if (!Z || !vw) return; if (still) dv = I.popoln ? dvig(I.ur[0], I.ur[1]) : [0, 0]; var dp = Math.min(window.devicePixelRatio || 1, 2), g = giblje() && !still ? dp * kak : dp; g = Math.min(g, 1900 / Math.max(vw, vh)); Z.render(Object.assign(stanje(P), { w: Math.round(vw * dp), h: Math.round(vh * dp), gs: g / dp, vrh: vw < 500 ? .2 : 0, k: dp * (vw < 500 ? .86 : 1) })); }
  function kick() { if (!raf && vid && !document.hidden && Z && !still) { zadnji = 0; raf = requestAnimationFrame(okvir); } }
  function okvir(ts) {
    raf = 0; if (!vid || document.hidden) return; var d = zadnji ? Math.min(.12, (ts - zadnji) / 1000) : .016; if (zadnji) { casi.push(ts - zadnji); if (casi.length > 14) { casi.sort(function (a, b) { return a - b; }); var m = casi[7]; if (m > 46 && kak > .28) kak *= .82; else if (m < 19 && kak < (mob ? .85 : 1)) kak *= 1.08; casi = []; } } zadnji = ts;
    var P = tik(d); narisi(P); if (giblje()) raf = requestAnimationFrame(okvir); else narisi();
  }
  function dejanje() { nazadnje = performance.now(); if (still) { if (Z) { V.set(PO[5]); Z.nastavi(V); } narisi(); } else kick(); }
  function velikost() { var b = $('zp-oder').getBoundingClientRect(); vw = Math.round(b.width); vh = Math.round(b.height); if (V) narisi(); }
  function gumbi() { $('zp-play').innerHTML = tece ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Na izid</span>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg><span>Predvajaj<span class="d"> teden</span></span>'; }
  function leto(l) { tece = false; gumbi(); nastavi(l); izpis(); dejanje(); }
  $('zp-play').onclick = function () { if (!D) return; if (tece || still || !Z) mir(); else pozeni(false); };
  $('zp-cas').oninput = function () { if (D) leto(+this.value); }; $('zp-letos').onclick = function () { if (D) leto(LETOS); };
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-leto]'); if (!a || !D) return; e.preventDefault(); leto(+a.dataset.leto); if (!a.closest('#zp-trak')) $('zp-oder').scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); });
  if (!$('zp-oder').requestFullscreen) $('zp-cel').hidden = true; $('zp-cel').onclick = function () { if (document.fullscreenElement) document.exitFullscreen(); else $('zp-oder').requestFullscreen(); }; document.addEventListener('visibilitychange', kick);
  (function () {
    var c = $('zp-ov'), p = null; c.addEventListener('pointerdown', function (e) { p = [e.clientX, e.clientY, ro, rp, 0]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', function (e) { if (!p) return; var dx = e.clientX - p[0], dy = e.clientY - p[1]; p[4] = Math.max(p[4], Math.hypot(dx, dy)); if (p[4] < 6) return; ro = cl(p[2] - dx * .12, -80, 80); if (e.pointerType === 'mouse') rp = cl(p[3] - dy * .08, -40, 18); dejanje(); });
    c.addEventListener('pointerup', function (e) { var q = p; p = null; if (!q || q[4] >= 6 || !Z || !Z.cam || tece) return; var b = c.getBoundingClientRect(), m = 3600, i = -1; D.kraji.forEach(function (o, j) { var x = Z.K[j][0], y = Z.K[j][1], r = Z.tocka(x, y, Z.hz(x, y), o[5]), d = Math.pow(r[0] * b.width - e.clientX + b.left, 2) + Math.pow(r[1] * b.height - e.clientY + b.top, 2); if (r[2] > 0 && d < m) { m = d; i = j; } }); if (i >= 0) izberi(i); }); c.addEventListener('pointercancel', function () { p = null; });
  })();
  /* glasba: naloži se šele ob kliku, v skritem zavihku utihne */
  var glasba = null, prej = false;
  function gumbGlasbe() { var g = $('zp-zvok'), on = !!glasba && !glasba.paused, b = on ? 'Ustavi glasbo' : 'Glasba'; g.lastElementChild.textContent = b; g.setAttribute('aria-label', b); g.classList.toggle('on', on); }
  function zvok() { if (!glasba) { glasba = new Audio(ds.glasba); glasba.loop = true; glasba.onplay = glasba.onpause = gumbGlasbe; } if (!glasba.paused) { glasba.pause(); return; } var p = glasba.play(); if (p) p.catch(function () { glasba = null; gumbGlasbe(); }); }
  if (ds.glasba) $('zp-zvok').onclick = zvok; else $('zp-zvok').hidden = true; document.addEventListener('visibilitychange', function () { if (!glasba) return; if (document.hidden) { prej = !glasba.paused; glasba.pause(); } else if (prej) { prej = false; zvok(); } });
  /* ── vaš kraj ── */
  function izberi(k, tiho) { if (tece) mir(); moj = k; $('zp-kraj').value = D.kraji[k][0]; $('zp-say').textContent = ''; if (!tiho) premik(); $('zp-slo').hidden = false; izpis(); dejanje(); }
  $('zp-slo').onclick = function () { premik(); moj = -1; this.hidden = true; $('zp-kraj').value = ''; $('zp-say').textContent = ''; izpis(); dejanje(); };
  $('zp-form').onsubmit = function (e) { e.preventDefault(); if (!D) return; var k = najdi(D, $('zp-kraj').value); if (k < 0) { $('zp-say').textContent = 'Tega kraja ni med ' + D.kraji.length + ' kraji. Izberite najbližji večji kraj.'; return; } $('zp-kraj').blur(); izberi(k); };
  if (!navigator.geolocation) $('zp-moja').hidden = true; $('zp-moja').onclick = function () { $('zp-say').textContent = 'Iščem lokacijo.'; navigator.geolocation.getCurrentPosition(function (p) { var n = najblizji(D, p.coords.latitude, p.coords.longitude); if (n.km > 25) { $('zp-say').textContent = 'Videti je, da ste zunaj Slovenije. Kraj vpišite.'; return; } izberi(n.i); }, function () { $('zp-say').textContent = 'Lokacije ni mogoče dobiti. Kraj vpišite.'; }, { timeout: 9000 }); };
  function dnevov(n) { return n + ' ' + plural(n, 'dan', 'dneva', 'dni', 'dni'); }
  function izpis() {
    var r = $('zp-res'); if (moj < 0) { r.hidden = true; return; } r.hidden = false; var k = D.kraji[moj], Zd = zadetki(D, moj), v = D.do - D.od + 1, h = [], q, l;
    $('zp-r-kraj').textContent = k[0] + ', ' + STRAN[k[5]]; $('zp-r-vel').textContent = Zd.length + '-krat ste zadeli bolj sončen teden'; $('zp-r-pod').textContent = 'v ' + v + ' letih, od ' + D.od + ' do ' + D.do;
    if (L <= D.do) { q = kraj(D, moj, L); h.push('<b>' + L + ', ' + termin(L, k[5]) + ':</b> ' + ure(q.ur) + ' sonca, čez dan povprečno ' + String(q.tx).replace('-', '−') + ' °C, ' + (q.mokri ? dnevov(q.mokri) + ' s padavinami' : 'brez padavin') + ', ' + (q.sneg ? q.sneg === 5 ? 'ves teden sneg na tleh' : dnevov(q.sneg) + ' s snegom na tleh' : 'brez snega') + '.');
      h.push(q.ur === q.drugi ? 'V drugem tednu bi imeli enako sonca.' : (q.zadel ? 'Dobro ste jo odnesli. V drugem tednu bi imeli ' : 'V drugem tednu bi imeli več, ') + ure(q.drugi) + '.'); }
    else { var u = 0, n = 0; for (l = 0; l < 5; l++) { q = dan(D, N, moj, L, l); if (q) { u += q.h; n++; } } h.push(n ? '<b>' + L + ', ' + termin(L, k[5]) + ':</b> po napovedi ' + ure(u) + ' sonca' + (n < 5 ? ' v prvih ' + n + ' dneh, za druge napovedi še ni' : '') + '.' : 'Za vaše počitnice, ' + termin(L, k[5]) + ', napovedi še ni.'); }
    $('zp-r-opis').innerHTML = h.map(function (s) { return '<p>' + s + '</p>'; }).join('');
    var tr = ''; for (l = D.od; l <= D.do; l++) { q = kraj(D, moj, l); tr += '<button type="button" data-leto="' + l + '" class="' + (q.zadel ? 'z' : '') + (l === L ? ' on' : '') + '" aria-label="' + l + ': ' + ure(q.ur) + ' sonca, drugi teden ' + ure(q.drugi) + '">' + String(l).slice(2) + '</button>'; } $('zp-trak').innerHTML = tr;
  }
  $('zp-deli').onclick = function () { var u = location.origin + location.pathname + '?kraj=' + goli(D.kraji[moj][0]), b = D.kraji[moj][0] + ': v ' + (D.do - D.od + 1) + ' letih smo ' + zadetki(D, moj).length + '-krat zadeli bolj sončen teden zimskih počitnic. Kaj pa pri vas?'; if (navigator.share) navigator.share({ title: 'Kdo je zadel boljše počitnice?', text: b, url: u }).catch(function () { /* preklic */ }); else navigator.clipboard.writeText(b + ' ' + u).then(function () { $('zp-say').textContent = 'Besedilo in povezava sta kopirana.'; }, function () { $('zp-say').textContent = u; }); };
  api.vse = function () { return { D: D, Z: Z }; };
  $('zp-shrani').onclick = function () { var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 1080; c.height = 1350; if (Z) { kartica(Z, D, x, 1080, 1350, moj); Z.nastavi(V); narisi(); } else { x.fillStyle = '#17335f'; x.fillRect(0, 0, 1080, 1350); napisSlike(x, 1080, 1350, napisi(D, moj)); } c.toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'zimske-pocitnice-' + goli(D.kraji[moj][0]) + '.jpg'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }, 'image/jpeg', .92); };
})();
