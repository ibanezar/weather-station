/* /weathernext/ — ročno pisan JS (generator: tools/generate_weathernext_page.py).
   Brez JS so vsi grafi vidni (strežniški SVG); tu so samo kazalec z oblački, preklopi in zemljevid. */
(function () {
  'use strict';
  var root = document.getElementById('wn');
  var el = document.getElementById('wn-data');
  if (!root || !el) return;
  var D;
  try { D = JSON.parse(el.textContent); } catch (e) { return; }

  var SETS = { p: D, f: D.f };   // pretekli del (z meritvami) in napoved naprej
  var fmtT = new Intl.DateTimeFormat('sl-SI', { timeZone: 'Europe/Ljubljana', weekday: 'short', day: 'numeric', month: 'numeric', hour: 'numeric', minute: '2-digit', hour12: false });
  function n1(x, d) {
    if (x === null || x === undefined || isNaN(x)) return '–';
    var s = Number(x).toFixed(d === undefined ? 1 : d).replace('.', ',');
    if (s.charAt(0) === '-') s = '−' + s.slice(1);
    if (/^−0(,0+)?$/.test(s)) s = s.slice(1);
    return s;
  }
  function deg(x, d) { return n1(x, d) + ' °C'; }
  function when(ms) {
    var p = {};
    fmtT.formatToParts(new Date(ms)).forEach(function (q) { p[q.type] = q.value; });
    return (p.weekday || '').replace('.', '') + ' ' + p.day + '. ' + p.month + '. ob ' + p.hour + '.' + p.minute;
  }
  var COMPASS = ['S', 'SSV', 'SV', 'VSV', 'V', 'VJV', 'JV', 'JJV', 'J', 'JJZ', 'JZ', 'ZJZ', 'Z', 'ZSZ', 'SZ', 'SSZ'];
  function fromDir(u, v) {
    if (u === null || v === null || (Math.abs(u) < 1e-6 && Math.abs(v) < 1e-6)) return '';
    var a = (Math.atan2(-u, -v) * 180 / Math.PI + 360) % 360;
    return COMPASS[Math.floor((a + 11.25) / 22.5) % 16];
  }
  var WET = ['manj kot desetina', 'vsaj desetina', 'vsaj četrtina', 'vsaj polovica'];
  function wetClass(S, k) {
    var h = S.h;
    if (h.pr50[k] >= 0.1) return 3;
    if (h.pr75[k] >= 0.1) return 2;
    if (h.pr90[k] >= 0.1) return 1;
    return 0;
  }
  function row(dot, label, value) {
    return '<div class="r"><span>' + (dot ? '<i style="background:' + dot + '"></i>' : '') + label + '</span><span>' + value + '</span></div>';
  }
  function near3(S, k) {
    var ks = S.s3.k, best = -1, bd = 1e9;
    for (var j = 0; j < ks.length; j++) {
      if (ks[j] === null) continue;
      var dd = Math.abs(ks[j] - k);
      if (dd < bd) { bd = dd; best = j; }
    }
    return bd <= 2 ? best : -1;
  }

  // ── svežina ────────────────────────────────────────────
  var age = root.querySelector('.wn-age');
  if (age) {
    var h = (Date.now() - Date.parse(age.getAttribute('data-gen'))) / 3.6e6;
    if (h > 30) { age.classList.add('old'); age.textContent = ' · napoved ni sveža (' + Math.round(h) + ' h)'; }
  }

  // ── kazalec in oblački ─────────────────────────────────
  var C = { temp: '#e76624', pr: '#338ced', wind: '#9887ef', press: '#00a888', obs: '#eef2f8' };
  function tipFor(S, kind, k) {
    var h = S.h, s = S.s3, O = S.o || {}, T0 = Date.parse(S.t0), j, out = '';
    function ob(key) { return O[key] ? O[key][k] : null; }
    if (kind === 'fan') {
      out = '<b>' + when(T0 + k * 3.6e6) + '</b>' + row(C.temp, 'napoved', deg(h.t[k], 1))
        + row('', '50 % članov', n1(h.t25[k]) + ' do ' + n1(h.t75[k]) + ' °C')
        + row('', '80 % članov', n1(h.t10[k]) + ' do ' + n1(h.t90[k]) + ' °C');
      if (ob('t') !== null) out += row(C.obs, 'izmerjeno', deg(ob('t'), 1));
      return out;
    }
    if (kind === 'precip') {
      return '<b>' + when(T0 + k * 3.6e6) + '</b>' + row(C.pr, 'napoved', n1(h.pr[k], 1) + ' mm')
        + row('', 'p90', n1(h.pr90[k], 1) + ' mm') + row('', 'članov z dežjem', WET[wetClass(S, k)])
        + (ob('pr') !== null ? row(C.obs, 'izmerjeno', n1(ob('pr'), 1) + ' mm') : '');
    }
    j = near3(S, k);
    if (j < 0) return '';
    var kj = s.k[j], t = T0 + kj * 3.6e6;
    function oj(key) { return O[key] ? O[key][kj] : null; }
    if (kind === 'sky') {
      return '<b>' + when(t) + '</b>' + row('', 'oblaki skupaj', n1(s.tcc[j], 0) + ' %') + row('', 'visoki', n1(s.hcc[j], 0) + ' %')
        + row('', 'srednji', n1(s.mcc[j], 0) + ' %') + row('', 'nizki', n1(s.lcc[j], 0) + ' %')
        + row('#d28e05', 'sonce, napoved', n1(s.ssr[j], 0) + ' W/m²')
        + (oj('ssr') !== null ? row(C.obs, 'sonce, izmerjeno', n1(oj('ssr'), 0) + ' W/m²') : '');
    }
    if (kind === 'wind') {
      var dir = fromDir(s.u[j], s.v[j]);
      return '<b>' + when(t) + '</b>' + row(C.wind, 'napoved', n1(s.ws[j] * 3.6, 0) + ' km/h')
        + row('', 'p90', n1(s.ws90[j] * 3.6, 0) + ' km/h') + (dir ? row('', 'piha iz', dir) : '')
        + (oj('ws') !== null ? row(C.obs, 'izmerjeno', n1(oj('ws'), 0) + ' km/h') : '');
    }
    if (kind === 'press') {
      return '<b>' + when(t) + '</b>' + row(C.press, 'napoved', n1(s.msl[j], 1) + ' hPa')
        + row('', '80 % članov', n1(s.msl10[j], 0) + ' do ' + n1(s.msl90[j], 0))
        + (oj('msl') !== null ? row(C.obs, 'izmerjeno', n1(oj('msl'), 1) + ' hPa') : '');
    }
    return '';
  }
  function verifTip(w, k) {
    var r = D.v[w][k];
    if (!r) return '';
    var dd = r[0].split('-');
    var diff = r[1] - r[2];
    return '<b>' + (+dd[2]) + '. ' + (+dd[1]) + '.</b>' + row(C.temp, 'napoved dan prej', deg(r[1], 1))
      + row(C.obs, 'izmerjeno', deg(r[2], 1)) + row('', 'razlika', (diff > 0 ? '+' : '') + n1(diff, 1) + ' °C');
  }
  root.querySelectorAll('svg[data-wn]').forEach(function (svg) {
    var wrap = svg.closest('.wn-cwrap') || svg.parentNode;
    var tip = wrap.querySelector('.wn-tip');
    var kind = svg.getAttribute('data-wn');
    var S = SETS[svg.getAttribute('data-set') || 'p'];
    var x0 = +svg.getAttribute('data-x0'), x1 = +svg.getAttribute('data-x1'), n = +svg.getAttribute('data-n');
    var line = svg.querySelector('.wn-cross line');
    var hit = svg.querySelector('.wn-hit');
    if (!hit || !line || !n || (kind.indexOf('verif') !== 0 && !S)) return;
    if (!tip) { tip = document.createElement('div'); tip.className = 'wn-tip'; tip.hidden = true; wrap.style.position = 'relative'; wrap.appendChild(tip); }
    var vb = svg.viewBox.baseVal;
    function move(ev) {
      var r = svg.getBoundingClientRect();
      var cx = (ev.touches ? ev.touches[0].clientX : ev.clientX);
      var x = (cx - r.left) / r.width * vb.width;
      var k = Math.round((x - x0) / (x1 - x0) * (n - 1));
      if (k < 0 || k >= n) return leave();
      var xs = x0 + (x1 - x0) * k / Math.max(n - 1, 1);
      line.setAttribute('x1', xs); line.setAttribute('x2', xs);
      var html = kind.indexOf('verif') === 0 ? verifTip(kind.slice(5), k) : tipFor(S, kind, k);
      if (!html) return leave();
      tip.innerHTML = html;
      tip.hidden = false;
      wrap.classList.add('act');
      var px = (xs / vb.width) * r.width;
      var wr = wrap.getBoundingClientRect();
      var off = r.left - wr.left;
      var tw = tip.offsetWidth;
      var left = off + px + 14;
      if (left + tw > wr.width - 6) left = off + px - tw - 14;
      tip.style.left = Math.max(6, left) + 'px';
    }
    function leave() { tip.hidden = true; wrap.classList.remove('act'); }
    hit.addEventListener('pointermove', move);
    hit.addEventListener('pointerdown', move);
    hit.addEventListener('pointerleave', leave);
  });

  // ── preklop meritev pri preverjanju ────────────────────
  var vsec = document.getElementById('doslej');
  if (vsec) {
    vsec.querySelectorAll('.wn-tabs button').forEach(function (b) {
      b.addEventListener('click', function () {
        var v = b.getAttribute('data-v');
        vsec.querySelectorAll('.wn-tabs button').forEach(function (o) { o.classList.toggle('on', o === b); o.setAttribute('aria-pressed', o === b); });
        vsec.querySelectorAll('.wn-vbox').forEach(function (bx) { bx.hidden = bx.getAttribute('data-v') !== v; });
      });
    });
  }

  // ── zemljevid ──────────────────────────────────────────
  var cv = document.getElementById('wn-map');
  if (!cv || !D.maps) return;
  var dayKey = D.maps.jutri ? 'jutri' : 'vceraj';
  var M = D.maps[dayKey];
  if (!M) return;
  Object.keys(D.maps).forEach(function (k) { D.maps[k].poly = D.mpoly; D.maps[k].cities = D.mcities || []; });
  var EXT = { lon0: 13.3, lon1: 16.7, lat0: 45.4, lat1: 46.9 };   // = okvir reliefa (tools/build_snow_relief.py)
  var COS = Math.cos(46.15 * Math.PI / 180);
  var Wd = 1100, Hd = Math.round(Wd * (EXT.lat1 - EXT.lat0) / ((EXT.lon1 - EXT.lon0) * COS));
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = Wd * dpr; cv.height = Hd * dpr;
  var ctx = cv.getContext('2d');
  ctx.scale(dpr, dpr);
  function px(lon) { return (lon - EXT.lon0) / (EXT.lon1 - EXT.lon0) * Wd; }
  function py(lat) { return (EXT.lat1 - lat) / (EXT.lat1 - EXT.lat0) * Hd; }
  var relief = new Image();
  var mode = 'tmin';

  function lerp(a, b, f) { return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f]; }
  function hex(h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
  var MID = hex('#5a6578'), C1 = hex('#2f6fd0'), C2 = hex('#a8d4ff'), W1 = hex('#cf5f26'), W2 = hex('#ffc896');
  var P0 = hex('#1d4f92'), P1 = hex('#9cd0ff');
  function tempRange() {
    var a = M.t[mode], m = 0;
    for (var i = 0; i < a.length; i++) if (a[i] !== null) m = Math.max(m, Math.abs(a[i]));
    return Math.max(5, Math.ceil(m / 5) * 5);
  }
  function colorT(v, R) {
    var f = Math.max(-1, Math.min(1, v / R)), c;
    if (f < 0) c = f > -0.5 ? lerp(MID, C1, -f * 2) : lerp(C1, C2, (-f - 0.5) * 2);
    else c = f < 0.5 ? lerp(MID, W1, f * 2) : lerp(W1, W2, (f - 0.5) * 2);
    return c;
  }
  function precipMax() {
    var a = M.p.sum, m = 0;
    for (var i = 0; i < a.length; i++) if (a[i] !== null) m = Math.max(m, a[i]);
    var steps = [5, 10, 20, 30, 50, 80, 120];
    for (var j = 0; j < steps.length; j++) if (m <= steps[j]) return steps[j];
    return Math.ceil(m / 50) * 50;
  }
  function grid() { return mode === 'sum' ? M.p : M.t; }
  function field() { return mode === 'sum' ? M.p.sum : M.t[mode]; }
  function sample(lat, lon) {
    var g = grid(), a = field();
    var fi = (lat - g.lat0) / g.d, fj = (lon - g.lon0) / g.d;
    var i0 = Math.floor(fi), j0 = Math.floor(fj);
    if (i0 < 0 || j0 < 0 || i0 >= g.ny - 1 || j0 >= g.nx - 1) {
      var ii = Math.round(fi), jj = Math.round(fj);
      if (ii < 0 || jj < 0 || ii >= g.ny || jj >= g.nx) return null;
      return a[ii * g.nx + jj];
    }
    var di = fi - i0, dj = fj - j0, s = 0, w = 0;
    [[0, 0, (1 - di) * (1 - dj)], [1, 0, di * (1 - dj)], [0, 1, (1 - di) * dj], [1, 1, di * dj]].forEach(function (q) {
      var v = a[(i0 + q[0]) * g.nx + (j0 + q[1])];
      if (v !== null) { s += v * q[2]; w += q[2]; }
    });
    return w > 0 ? s / w : null;
  }
  function polyPath(c) {
    c.beginPath();
    M.poly.forEach(function (p, i) { if (i) c.lineTo(px(p[0]), py(p[1])); else c.moveTo(px(p[0]), py(p[1])); });
    c.closePath();
  }
  function draw() {
    ctx.clearRect(0, 0, Wd, Hd);
    ctx.fillStyle = '#0a1120'; ctx.fillRect(0, 0, Wd, Hd);
    if (relief.complete && relief.naturalWidth) { ctx.globalAlpha = 1; ctx.drawImage(relief, 0, 0, Wd, Hd); }
    var g = grid(), a = field();
    var off = document.createElement('canvas');
    off.width = g.nx; off.height = g.ny;
    var oc = off.getContext('2d'), img = oc.createImageData(g.nx, g.ny);
    var R = mode === 'sum' ? precipMax() : tempRange();
    for (var i = 0; i < g.ny; i++) {
      for (var j = 0; j < g.nx; j++) {
        var v = a[i * g.nx + j], o = ((g.ny - 1 - i) * g.nx + j) * 4;
        if (v === null) { img.data[o + 3] = 0; continue; }
        var c, al;
        if (mode === 'sum') {
          if (v < 0.1) { img.data[o + 3] = 0; continue; }
          var f = Math.sqrt(Math.min(1, v / R));
          c = lerp(P0, P1, f); al = 0.35 + 0.55 * f;
        } else { c = colorT(v, R); al = 0.78; }
        img.data[o] = c[0]; img.data[o + 1] = c[1]; img.data[o + 2] = c[2]; img.data[o + 3] = Math.round(al * 255);
      }
    }
    oc.putImageData(img, 0, 0);
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
    var x0 = px(g.lon0 - g.d / 2), x1 = px(g.lon0 + (g.nx - 0.5) * g.d);
    var y0 = py(g.lat0 + (g.ny - 0.5) * g.d), y1 = py(g.lat0 - g.d / 2);
    ctx.save(); ctx.globalCompositeOperation = 'source-over';
    ctx.drawImage(off, x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
    // zunaj Slovenije zatemni
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, Wd, Hd);
    M.poly.forEach(function (p, k) { if (k) ctx.lineTo(px(p[0]), py(p[1])); else ctx.moveTo(px(p[0]), py(p[1])); });
    ctx.closePath();
    ctx.fillStyle = 'rgba(8,14,26,.62)'; ctx.fill('evenodd');
    ctx.restore();
    polyPath(ctx); ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(255,255,255,.75)'; ctx.stroke();
    // kraji
    ctx.font = '600 15px Inter, system-ui, sans-serif'; ctx.textBaseline = 'middle';
    var cities = M.cities.map(function (c) { return c[0].indexOf('Rečica') === 0 ? [c[0], c[1], c[2], 1] : c; });
    cities.forEach(function (c) {
      var x = px(c[2]), y = py(c[1]);
      if (x < 10 || x > Wd - 10 || y < 10 || y > Hd - 10) return;
      var v = sample(c[1], c[2]);
      var lab = c[0] + (v === null ? '' : ' ' + (mode === 'sum' ? n1(v, v < 10 ? 1 : 0) : n1(v, 0) + '°'));
      ctx.beginPath(); ctx.arc(x, y, c[3] ? 5 : 3.5, 0, Math.PI * 2);
      ctx.fillStyle = c[3] ? '#ffffff' : 'rgba(255,255,255,.9)'; ctx.fill();
      if (c[3]) { ctx.lineWidth = 2; ctx.strokeStyle = '#e76624'; ctx.stroke(); }
      ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(8,14,26,.85)'; ctx.lineJoin = 'round';
      ctx.strokeText(lab, x + 8, y); ctx.fillStyle = c[3] ? '#ffd9c2' : '#ffffff'; ctx.fillText(lab, x + 8, y);
    });
    legendBar(R);
  }
  function legendBar(R) {
    var sc = document.getElementById('wn-scale');
    if (!sc) return;
    var stops = [], k;
    if (mode === 'sum') {
      for (k = 0; k <= 10; k++) { var f = k / 10, c = lerp(P0, P1, f); stops.push('rgb(' + c.map(Math.round) + ') ' + (k * 10) + '%'); }
      sc.innerHTML = '<span>0,1</span><span class="bar" style="background:linear-gradient(90deg,' + stops.join(',') + ')"></span><span>' + R + ' mm (24 h)</span>';
    } else {
      for (k = -10; k <= 10; k++) { var c2 = colorT(k / 10 * R, R); stops.push('rgb(' + c2.map(Math.round) + ') ' + ((k + 10) * 5) + '%'); }
      sc.innerHTML = '<span>−' + R + ' °C</span><span class="bar" style="background:linear-gradient(90deg,' + stops.join(',') + ')"></span><span>+' + R + ' °C</span><span>(siva = 0 °C)</span>';
    }
  }
  relief.onload = draw;
  relief.onerror = draw;
  relief.src = '/zima/snezna-karta/relief.webp';
  draw();
  var mt = root.querySelector('.wn-maptabs');
  if (mt) mt.querySelectorAll('button').forEach(function (b) {
    b.addEventListener('click', function () {
      mode = b.getAttribute('data-m');
      mt.querySelectorAll('button').forEach(function (o) { o.classList.toggle('on', o === b); o.setAttribute('aria-pressed', o === b); });
      draw();
    });
  });
  var md = root.querySelector('.wn-mapday');
  if (md) md.querySelectorAll('button').forEach(function (b) {
    b.addEventListener('click', function () {
      dayKey = b.getAttribute('data-d');
      M = D.maps[dayKey];
      md.querySelectorAll('button').forEach(function (o) { o.classList.toggle('on', o === b); o.setAttribute('aria-pressed', o === b); });
      draw();
    });
  });
  var mtip = root.querySelector('.wn-maptip');
  cv.addEventListener('pointermove', function (ev) {
    var r = cv.getBoundingClientRect();
    var x = (ev.clientX - r.left) / r.width * Wd, y = (ev.clientY - r.top) / r.height * Hd;
    var lon = EXT.lon0 + x / Wd * (EXT.lon1 - EXT.lon0), lat = EXT.lat1 - y / Hd * (EXT.lat1 - EXT.lat0);
    var v = sample(lat, lon);
    if (v === null) { mtip.hidden = true; return; }
    mtip.textContent = mode === 'sum' ? n1(v, 1) + ' mm' : deg(v, 1);
    mtip.style.left = (ev.clientX - r.left) + 'px'; mtip.style.top = (ev.clientY - r.top) + 'px';
    mtip.hidden = false;
  });
  cv.addEventListener('pointerleave', function () { mtip.hidden = true; });
})();
