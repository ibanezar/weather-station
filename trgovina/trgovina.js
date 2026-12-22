/* Trgovina v pripravi: predogled plakata po datumu, vrtljiva skodelica in izbor (samo v brskalniku; naročila ne odda). */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var hex = function (h) { return [1, 3, 5].map(function (i) { return parseInt(h.slice(i, i + 2), 16); }); };
  var mix = function (a, b, t) { return a.map(function (v, i) { return v + (b[i] - v) * t; }); };
  var css = function (c, a) { return 'rgba(' + c.map(Math.round).join(',') + ',' + (a === undefined ? 1 : a) + ')'; };
  var num = function (v) { return v.toFixed(1).replace('.', ',').replace('-', '−'); };
  var Z = [330, 600, 1050, 1600, 2050, 2450];
  var MES = ['januar', 'februar', 'marec', 'april', 'maj', 'junij', 'julij', 'avgust', 'september', 'oktober', 'november', 'december'];

  /* Barve po povprečni temperaturi dneva (°C). To je izbira videza, ne podatkovna lestvica. */
  var KEY = [
    { t: -9, l: ['#e8f6ff', '#a9d8ff', '#6fb4ff', '#5a8cf5', '#8f9dff', '#dfe6ff'], s: ['#0b1f4a', '#2a5aa8', '#9cc7ee'], d: ['#ffffff', '#cfe6ff'], land: '#071633', soft: '#a9c8ee' },
    { t: 3, l: ['#22d3ee', '#3896f8', '#7c6cfa', '#f48cbe', '#ffc48c', '#fff0cd'], s: ['#070f26', '#2b2058', '#a83f7a'], d: ['#ffd9a0', '#ff7f8f'], land: '#060c1a', soft: '#b9b3da' },
    { t: 14, l: ['#d9f99d', '#86e3a0', '#3fc7a5', '#37a3b8', '#8fd0ec', '#f3ffe0'], s: ['#0b2b38', '#23746f', '#f0cf86'], d: ['#fffbe0', '#ffdf78'], land: '#051d23', soft: '#a9d3c4' },
    { t: 26, l: ['#ffd36b', '#ffab3d', '#ff7a3a', '#ff4d4d', '#ff5f8a', '#ffc2b0'], s: ['#3b0d2e', '#b3263f', '#ff9a4d'], d: ['#fff0b8', '#ffc14d'], land: '#22081c', soft: '#f0b79c' }];
  function pal(t) {
    var i = 1; while (i < KEY.length - 1 && t > KEY[i].t) i++;
    var a = KEY[i - 1], b = KEY[i], k = Math.max(0, Math.min(1, (t - a.t) / (b.t - a.t)));
    var m = function (x, y) { return x.map(function (h, j) { return mix(hex(h), hex(y[j]), k); }); };
    return { l: m(a.l, b.l), s: m(a.s, b.s), d: m(a.d, b.d), land: mix(hex(a.land), hex(b.land), k), soft: mix(hex(a.soft), hex(b.soft), k) };
  }
  function lineCol(P, z) {
    for (var i = 1; i < Z.length; i++) if (z <= Z[i]) return mix(P.l[i - 1], P.l[i], Math.max(0, (z - Z[i - 1]) / (Z[i] - Z[i - 1])));
    return P.l[5];
  }

  var REL = null, HIST = null, histP = null, cur = null;
  function hist() {
    if (!histP) histP = fetch('/history.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { HIST = j; return j; }).catch(function (e) { histP = null; throw e; });
    return histP;
  }
  /* Povprečje istega koledarskega dne (±3 dni) iz let postaje: samo za barvo starejših datumov. */
  function normal(iso) {
    var y0 = 2020, s = 0, n = 0;
    for (var y = y0; y < y0 + 60; y++) for (var o = -3; o <= 3; o++) {
      var r = HIST[new Date(Date.UTC(y, +iso.slice(5, 7) - 1, +iso.slice(8) + o)).toISOString().slice(0, 10)];
      if (r && r.tempAvg != null) { s += r.tempAvg; n++; }
    }
    return n ? s / n : 10;
  }
  function sunEl(iso) {
    var d = Date.parse(iso + 'T00:00Z'), n = (d - Date.UTC(+iso.slice(0, 4), 0, 0)) / 864e5;
    return 90 - 46.33 - 23.44 * Math.cos(2 * Math.PI * (n + 10) / 365.25);
  }
  function fit(x, t, w, s, wt) { do { x.font = wt + ' ' + s + 'px "Inter Display",sans-serif'; s -= 4; } while (x.measureText(t).width > w && s > 30); }

  function draw(o) {
    var c = $('p'), x = c.getContext('2d'), P = pal(o.t), land = css(P.land), g, i;
    x.setTransform(1, 0, 0, 1, 0, 0);
    g = x.createLinearGradient(0, 0, 0, 700); P.s.forEach(function (v, k) { g.addColorStop(k / 2, css(v)); });
    x.fillStyle = g; x.fillRect(0, 0, 1000, 1400);
    var sy = 490 - (sunEl(o.iso) - 20) / 47 * 175;
    g = x.createLinearGradient(0, sy - 210, 0, sy + 210); g.addColorStop(0, css(P.d[0])); g.addColorStop(1, css(P.d[1]));
    x.fillStyle = g; x.beginPath(); x.arc(500, sy, 205, 0, 7); x.fill();
    if (o.rain >= 0.2) {
      var sd = parseInt(o.iso.replace(/-/g, ''), 10) % 2147483647, rnd = function () { sd = sd * 16807 % 2147483647; return sd / 2147483647; };
      x.strokeStyle = 'rgba(255,255,255,.5)'; x.lineWidth = 2; x.lineCap = 'round'; x.beginPath();
      for (i = Math.min(260, Math.round(8 + o.rain * 3)); i--;) { var rx = rnd() * 1040, ry = rnd() * 600, rl = 16 + rnd() * 24; x.moveTo(rx, ry); x.lineTo(rx - rl * .28, ry + rl); }
      x.stroke();
    }
    if (REL) for (var j = REL.lines.length - 1; j >= 0; j--) {
      var L = REL.lines[j], d = L[0], n = L.length - 1, Y = 0, ys = [];
      for (i = 0; i < n; i++) { Y += L[i + 1]; ys.push(Y / 10); }
      var X = function (k) { return REL.x0 + k * REL.step; };
      x.beginPath(); x.moveTo(X(0), ys[0]); for (i = 1; i < n; i++) x.lineTo(X(i), ys[i]);
      var line = new Path2D(); line.moveTo(X(0), ys[0]); for (i = 1; i < n; i++) line.lineTo(X(i), ys[i]);
      x.lineTo(1030, 1500); x.lineTo(-30, 1500); x.closePath(); x.fillStyle = land; x.fill();
      g = x.createLinearGradient(X(0), 0, X(n - 1), 0);
      for (i = 0; i < n; i += 4) g.addColorStop(i / (n - 1), css(lineCol(P, 366 + (REL.H - (ys[i] - REL.horizon) * d / REL.F) / REL.VE)));
      x.strokeStyle = g; x.lineWidth = 1.75 * (d < 9500 ? 1.35 : d < 15000 ? 1.1 : .85); x.stroke(line);
    }
    var s = REL ? REL.sy : 1046;
    g = x.createRadialGradient(500, s, 0, 500, s, 58); g.addColorStop(0, 'rgba(255,214,110,.8)'); g.addColorStop(1, 'rgba(255,190,80,0)');
    x.fillStyle = g; x.fillRect(440, s - 60, 120, 120); x.fillStyle = '#fffbe8'; x.beginPath(); x.arc(500, s, 6.5, 0, 7); x.fill();
    g = x.createLinearGradient(0, 1060, 0, 1190); g.addColorStop(0, css(P.land, 0)); g.addColorStop(1, land); x.fillStyle = g; x.fillRect(0, 1060, 1000, 400);
    var soft = css(P.soft), T = function (t, px, py, f, col, al) { x.font = f + ' "Inter Display",sans-serif'; x.fillStyle = col; x.textAlign = al; x.fillText(t, px, py); };
    x.textAlign = 'left'; x.fillStyle = '#fff'; if ('letterSpacing' in x) x.letterSpacing = '-4px'; fit(x, o.big, 540, 118, 800); x.fillText(o.big, 66, 1288); if ('letterSpacing' in x) x.letterSpacing = '0px';
    T(o.date, 934, 1246, '600 34px', '#fff', 'right'); if (o.sub) T(o.sub, 934, 1286, '500 22px', soft, 'right');
    T('Rečica ob Savinji, 366 m', 70, 1344, '500 21px', soft, 'left'); T('46,326° S  14,921° V', 934, 1344, '500 21px', soft, 'right');
    c.setAttribute('aria-label', 'Predogled plakata: ' + o.big + ', ' + o.date + (o.sub ? ', ' + o.sub : ''));
    var R = document.documentElement.style; R.setProperty('--land', land); R.setProperty('--sky', css(P.s[0])); R.setProperty('--glow', css(P.s[1])); R.setProperty('--soft', soft);
  }

  function build(iso, r, name, norm) {
    var dt = +iso.slice(8) + '. ' + MES[+iso.slice(5, 7) - 1] + ' ' + iso.slice(0, 4);
    if (!r) return { iso: iso, t: norm, rain: 0, big: name || 'Tvoj dan', date: dt, sub: '' };
    var cold = r.tempAvg < 10, v = num(cold ? r.tempLow : r.tempHigh) + '\u00A0°C', both = 'od ' + num(r.tempLow) + ' do ' + num(r.tempHigh) + '\u00A0°C';
    return { iso: iso, t: r.tempAvg, rain: r.precipTotal || 0, big: name || v, date: dt, sub: name ? both : (cold ? 'najnižja' : 'najvišja') + ' temperatura dneva' };
  }
  var tok = 0;
  function show() {
    var iso = $('d').value, my = ++tok; if (!/^\d{4}-\d\d-\d\d$/.test(iso)) return;
    document.querySelectorAll('.quick button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.d === iso); });
    hist().then(function (H) {
      if (my !== tok) return;
      var r = H[iso], ok = r && r.tempAvg != null && r.tempLow != null && r.tempHigh != null;
      cur = build(iso, ok ? r : null, $('n').value.trim(), ok ? 0 : normal(iso)); draw(cur);
      $('info').textContent = ok
        ? 'Izmerjeno na postaji: od ' + num(r.tempLow) + ' do ' + num(r.tempHigh) + '\u00A0°C, padavine ' + num(r.precipTotal || 0) + '\u00A0mm.'
        : 'Za ta dan nimamo meritve. Barve so iz povprečja istega koledarskega dne od leta 2019, zato na plakatu ni temperature.';
    }).catch(function () { if (my === tok) $('info').textContent = 'Meritev ni bilo mogoče naložiti. Preveri povezavo in izberi datum še enkrat.'; });
  }

  /* Začetni plakat ne čaka na celoten arhiv: vrednosti so iz history.json za 8. 1. 2026. */
  var FIRST = { tempAvg: -9.5, tempLow: -16.5, tempHigh: 2.5, precipTotal: 1.3 };
  var today = new Date(); today.setDate(today.getDate() - 1); $('d').max = today.toISOString().slice(0, 10);
  $('d').value = '2026-01-08'; document.querySelector('.quick button').setAttribute('aria-pressed', 'true');
  cur = build('2026-01-08', FIRST, ''); $('info').textContent = 'Izmerjeno na postaji: od −16,5 do 2,5\u00A0°C, padavine 1,3\u00A0mm.';
  var fonts = Promise.all([500, 600, 800].map(function (w) { return document.fonts.load(w + ' 40px "Inter Display"', 'č°−'); })).catch(function () {});
  Promise.all([fetch('relief.json').then(function (r) { return r.json(); }).then(function (j) { REL = j; }).catch(function () {}), fonts]).then(function () { draw(cur); });
  $('d').addEventListener('change', show);
  var tn; $('n').addEventListener('input', function () { clearTimeout(tn); tn = setTimeout(show, 200); });
  document.querySelectorAll('.quick button').forEach(function (b) { b.addEventListener('click', function () { $('d').value = b.dataset.d; show(); }); });
  document.querySelectorAll('[name=o]').forEach(function (r) { r.addEventListener('change', function () { $('frame').classList.toggle('fr', r.value !== 'brez okvirja'); }); });

  /* ── skodelica ── */
  var pano = new Image(), mc = $('m'), mx = mc.getContext('2d'), rot = 240, seen = false, touched = false;
  var DIR = ['severu', 'severovzhodu', 'vzhodu', 'jugovzhodu', 'jugu', 'jugozahodu', 'zahodu', 'severozahodu'];
  function mug() {
    var x = mx, cx = 620, top = 170, R = 340, h = 2 * Math.PI * R * .371, ry = 46, i;
    x.clearRect(0, 0, 1240, 1120);
    var az = ((rot + 120) % 360 + 360) % 360; $('dir').textContent = DIR[Math.round(az / 45) % 8]; $('r').value = Math.round((rot % 360 + 360) % 360) % 360;
    var g = x.createRadialGradient(cx, top + h + ry, 40, cx, top + h + ry, 470); g.addColorStop(0, 'rgba(0,0,0,.75)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    x.save(); x.translate(0, (top + h + ry) * .86); x.scale(1, .14); x.fillStyle = g; x.fillRect(0, 0, 1240, 2200); x.restore();
    var a = -rot * Math.PI / 180, front = Math.cos(a) > 0;
    function handle() {
      var s = Math.sin(a), c = Math.cos(a), P = [[.96, .16], [1.42, .13], [1.62, .3], [1.6, .52], [1.42, .72], [.96, .84]].map(function (p) { return [cx + p[0] * R * s, top + p[1] * h + ry * c * p[0]]; });
      var path = function () { x.beginPath(); x.moveTo(P[0][0], P[0][1]); for (i = 1; i < P.length - 1; i++) x.quadraticCurveTo(P[i][0], P[i][1], i === P.length - 2 ? P[i + 1][0] : (P[i][0] + P[i + 1][0]) / 2, i === P.length - 2 ? P[i + 1][1] : (P[i][1] + P[i + 1][1]) / 2); };
      x.lineCap = x.lineJoin = 'round'; path(); x.strokeStyle = '#050914'; x.lineWidth = 78; x.stroke(); path(); x.strokeStyle = '#18213f'; x.lineWidth = 70; x.stroke();
      x.save(); x.translate(-10, -7); path(); x.strokeStyle = '#3a4877'; x.lineWidth = 16; x.stroke(); x.restore();
    }
    if (!front) handle();
    x.fillStyle = '#070d1c'; x.beginPath(); x.ellipse(cx, top + h, R, ry, 0, 0, Math.PI); x.fill();
    if (pano.complete && pano.naturalWidth) {
      var W = pano.naturalWidth, Hh = pano.naturalHeight;
      for (var px = -R; px < R; px += 2) {
        var t0 = Math.asin(px / R), t1 = Math.asin(Math.min(1, (px + 2) / R)), u = (((rot * Math.PI / 180 + t0) / (2 * Math.PI)) % 1 + 1) % 1 * W, w = Math.max(1, (t1 - t0) / (2 * Math.PI) * W);
        x.drawImage(pano, Math.min(u, W - w), 0, w, Hh, cx + px, top + ry * Math.cos(t0) - 1, 2.6, h);
      }
    }
    x.save(); x.beginPath(); x.moveTo(cx - R, top); x.ellipse(cx, top, R, ry, 0, Math.PI, 0, true); x.lineTo(cx + R, top + h); x.ellipse(cx, top + h, R, ry, 0, 0, Math.PI); x.closePath(); x.clip();
    g = x.createLinearGradient(cx - R, 0, cx + R, 0);
    [[0, 'rgba(0,0,0,.62)'], [.14, 'rgba(0,0,0,.1)'], [.2, 'rgba(255,255,255,.2)'], [.27, 'rgba(255,255,255,.2)'], [.33, 'rgba(255,255,255,0)'], [.62, 'rgba(0,0,0,.05)'], [1, 'rgba(0,0,0,.72)']].forEach(function (s) { g.addColorStop(s[0], s[1]); });
    x.fillStyle = g; x.fillRect(cx - R, top - ry, 2 * R, h + 3 * ry); x.restore();
    x.fillStyle = '#1b2547'; x.beginPath(); x.ellipse(cx, top, R, ry, 0, 0, 7); x.fill();
    x.fillStyle = '#090f20'; x.beginPath(); x.ellipse(cx, top + 2, R - 15, ry - 7, 0, 0, 7); x.fill();
    x.save(); x.beginPath(); x.ellipse(cx, top + 2, R - 15, ry - 7, 0, 0, 7); x.clip(); x.fillStyle = '#35190e'; x.beginPath(); x.ellipse(cx, top + 30, R - 20, ry - 8, 0, 0, 7); x.fill(); x.restore();
    if (front) handle();
  }
  pano.onload = mug;
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, on = false, last = 0;
  function spin(ts) { if (!on || touched) return; if (ts - last > 32) { rot += Math.min(60, ts - last) * .012; last = ts; mug(); } requestAnimationFrame(spin); }
  new IntersectionObserver(function (e) {
    on = e[0].isIntersecting; if (!on) return;
    if (!seen) { seen = true; pano.src = 'img/panorama.webp'; }
    if (!still && !touched) { last = performance.now(); requestAnimationFrame(spin); }
  }, { rootMargin: '200px' }).observe(mc);
  $('r').addEventListener('input', function () { touched = true; rot = +this.value; mug(); });
  var dragX = null;
  mc.addEventListener('pointerdown', function (e) { touched = true; dragX = e.clientX; mc.setPointerCapture(e.pointerId); });
  mc.addEventListener('pointermove', function (e) { if (dragX === null) return; rot -= (e.clientX - dragX) * 180 / (mc.clientWidth * .86); dragX = e.clientX; mug(); });
  ['pointerup', 'pointercancel'].forEach(function (t) { mc.addEventListener(t, function () { dragX = null; }); });
  mug();

  /* ── izbor ── */
  var KEYS = 'mt-trgovina-v1', items = []; try { items = JSON.parse(localStorage.getItem(KEYS)) || []; } catch (e) {}
  if (!Array.isArray(items)) items = [];
  function save() { try { localStorage.setItem(KEYS, JSON.stringify(items)); } catch (e) {} $('bag-n').textContent = items.length; }
  function list() {
    var ul = $('list'); ul.textContent = '';
    items.forEach(function (t, i) { var li = document.createElement('li'), s = document.createElement('span'), b = document.createElement('button'); s.textContent = t; b.type = 'button'; b.textContent = 'Odstrani'; b.setAttribute('aria-label', 'Odstrani: ' + t); b.onclick = function () { items.splice(i, 1); save(); list(); }; li.append(s, b); ul.append(li); });
    $('note').textContent = (items.length ? '' : 'Izbor je še prazen. ') + 'Naročanje še ni odprto, cene bodo znane ob odprtju. Izbor ostane shranjen samo v tem brskalniku.';
  }
  function add(t) { items.push(String(t)); save(); list(); $('dlg').showModal(); }
  document.querySelectorAll('[data-add]').forEach(function (b) { b.addEventListener('click', function () { add(b.dataset.add); }); });
  document.querySelectorAll('.tee').forEach(function (f) { f.addEventListener('submit', function (e) { e.preventDefault(); add(f.dataset.n + ', ' + f.b.value + ', ' + f.s.value); }); });
  $('f').addEventListener('submit', function (e) { e.preventDefault(); var q = new FormData(this); add('Plakat ' + cur.date + ($('n').value.trim() ? ' »' + $('n').value.trim() + '«' : '') + ', ' + q.get('v') + ', ' + q.get('o')); });
  $('bag').addEventListener('click', function () { list(); $('dlg').showModal(); }); $('close').addEventListener('click', function () { $('dlg').close(); });
  save();
})();
