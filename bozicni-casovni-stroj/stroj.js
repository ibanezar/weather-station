/* /bozicni-casovni-stroj/ — karta snega na božič po letih. Podatki: karte.json (tools/build_bozic_karte.py, vir ARSO). */
(function () {
  'use strict';
  var COL = ['#2c5a45', '#447aa6', '#6b9dc7', '#97bede', '#c6dcf0', '#ffffff'];
  var CM = ['0–2 cm', '2–5 cm', '5–10 cm', '10–20 cm', '20–50 cm', 'več kot 50 cm'];
  var NEW_METHOD = 2014;      // od tega leta karte ARSO upoštevajo relief
  var OVER = 10;              // karta kaže > 10 odstotnih točk več kot ARSO-va verjetnost = opozorilo
  var CITIES = ['Ljubljana', 'Maribor', 'Celje', 'Koper', 'Murska Sobota', 'Novo mesto', 'Kranj'];
  var ROUNDS = 8;

  /* ── čista logika (preverja jo tools/test_bozic.mjs) ── */
  function decode(s, base) {
    var out = [], i, k, n;
    for (i = 0; i < s.length; i++) { k = s.charCodeAt(i) - 35; n = Math.floor(k / base) + 1; while (n--) out.push(k % base); }
    return out;
  }
  function cellsOf(d) {       // zaporedna številka celice → položaj v mreži w × h
    var out = [], p = 0;
    d.maska.forEach(function (n, i) { if (i % 2) for (var j = 0; j < n; j++) out.push(p + j); p += n; });
    return out;
  }
  function share(g) { var n = 0, i; for (i = 0; i < g.length; i++) if (g[i] > 0) n++; return 100 * n / g.length; }
  function plural(n, a, b, c, d) { var m = n % 100; return m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d; }
  function place(maps, prob, od, i, from) {
    var r = { white: 0, total: 0, last: null, series: [], ref: 0 };
    maps.forEach(function (g, k) {
      var y = od + k, w = g[i] > 0; r.series.push(g[i]);
      if (y >= from) { r.total++; if (w) { r.white++; r.last = y; } }
      if (w && y >= 1981 && y <= 2010) r.ref++;
    });
    r.lo = prob[i] * 10; r.hi = r.lo + 10; r.mapPct = 100 * r.ref / 30;
    r.over = r.mapPct > r.hi + OVER;
    return r;
  }
  function pctTxt(v) { return v > 0 && v < 1 ? 'manj kot 1 %' : v > 99 && v < 100 ? 'več kot 99 %' : Math.round(v) + ' %'; }
  function probTxt(r) { return r.lo === 0 ? 'manj kot 10 %' : r.lo === 90 ? 'več kot 90 %' : r.lo + '–' + r.hi + ' %'; }
  if (typeof module !== 'undefined') { module.exports = { decode: decode, cellsOf: cellsOf, share: share, place: place, plural: plural, pctTxt: pctTxt, probTxt: probTxt }; return; }

  var $ = function (id) { return document.getElementById(id); };
  var root = $('cs'); if (!root) return;
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var D, maps, prob, cells, inv, shares, layers, year, prev, fade = 1, timer = null, sel = null, from, raf = 0, quiz = null;

  fetch(root.dataset.src).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(start)
    .catch(function () { $('cs-pct').innerHTML = 'Podatkov ni bilo mogoče naložiti. Osvežite stran.'; });

  function start(d) {
    D = d; maps = d.karte.map(function (s) { return decode(s, 6); }); prob = decode(d.verjetnost, 10); cells = cellsOf(d);
    inv = {}; cells.forEach(function (p, i) { inv[p] = i; });
    shares = maps.map(share); layers = maps.map(paint);
    var q = new URLSearchParams(location.search), y = +q.get('leto');
    year = prev = y >= d.od && y <= d.do ? Math.floor(y) : 1969;
    $('cs-list').innerHTML = d.kraji.map(function (k) { return '<option value="' + k[0] + '">'; }).join('');
    var o = '<option value="">vsi božiči od ' + d.od + '</option>';
    for (y = d.do; y >= d.od; y--) o += '<option>' + y + '</option>';
    $('cs-born').innerHTML = o; from = d.od;
    pick(find(q.get('kraj')) || find('Rečica ob Savinji'));
    bind(); sizeAll(); go(year); quizStart();
  }
  function find(n) { n = (n || '').trim().toLowerCase(); if (!n) return null; return D.kraji.find(function (k) { return k[0].toLowerCase() === n; }) || null; }

  /* ── karta ── */
  function paint(g) {
    var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = D.w; c.height = D.h;
    for (var k = 0; k < 6; k++) { x.fillStyle = COL[k]; for (var i = 0; i < g.length; i++) if (g[i] === k) x.fillRect(cells[i] % D.w, Math.floor(cells[i] / D.w), 1, 1); }
    return c;
  }
  var cv = $('cs-map'), bars = $('cs-bars'), flakes = [];
  function fit(c) { var r = c.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2); c.width = Math.round(r.width * k); c.height = Math.round(r.height * k); return k; }
  function sizeAll() { cv.k = fit(cv); bars.k = fit(bars); draw(); drawBars(); }
  function mapInto(x, W, H, k, label) {
    var s = W / D.w; x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high';
    x.save(); x.shadowColor = 'rgba(120,180,240,.35)'; x.shadowBlur = 18 * k;
    if (fade < 1) { x.drawImage(layers[prev - D.od], 0, 0, W, H); x.shadowBlur = 0; x.globalAlpha = fade; }
    x.drawImage(layers[year - D.od], 0, 0, W, H); x.restore();
    x.font = '600 ' + 12 * k + 'px Inter,system-ui,sans-serif'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    var names = W / k < 480 ? ['Ljubljana', 'Maribor', 'Koper'] : CITIES;
    if (label) names.forEach(function (n) { var i = find(n)[1]; if (!sel || !near(i, sel.i)) dot(x, s, i, n, k, false); });
    if (sel) dot(x, s, sel.i, sel.name, k, true);
  }
  function near(a, b) {       // napis izbranega kraja bi prekril sosednjega
    var p = cells[a], q = cells[b]; return Math.abs(p % D.w - q % D.w) < 50 && Math.abs(Math.floor(p / D.w) - Math.floor(q / D.w)) < 9;
  }
  function dot(x, s, i, name, k, big) {
    var px = (cells[i] % D.w + .5) * s, py = (Math.floor(cells[i] / D.w) + .5) * s, r = (big ? 6 : 3) * k;
    x.beginPath(); x.arc(px, py, r, 0, 7); x.fillStyle = big ? '#f2c14e' : '#fff'; x.fill(); x.lineWidth = 2 * k; x.strokeStyle = '#0a1424'; x.stroke();
    if (!name) return;
    var w = x.measureText(name).width, tx = px + r + 5 * k; if (tx + w > D.w * s) tx = px - r - 5 * k - w;
    x.lineWidth = 4 * k; x.strokeText(name, tx, py); x.fillStyle = big ? '#ffd978' : '#fff'; x.fillText(name, tx, py);
  }
  function draw() {
    var x = cv.getContext('2d'), k = cv.k; x.clearRect(0, 0, cv.width, cv.height); mapInto(x, cv.width, cv.height, k, true);
    x.fillStyle = 'rgba(255,255,255,.85)';
    flakes.forEach(function (f) { x.beginPath(); x.arc(f.x * cv.width, f.y * cv.height, f.r * k, 0, 7); x.fill(); });
  }
  function loop() {           // teče samo, dokler je kaj za premikati in je karta vidna
    raf = 0; var want = still || !vis || document.hidden ? 0 : Math.round(shares[year - D.od] * .7);
    if (fade < 1) fade = Math.min(1, fade + .07);
    while (flakes.length < want) flakes.push({ x: Math.random(), y: flakes.seeded ? -.02 : Math.random(), r: .8 + Math.random() * 2, v: .0009 + Math.random() * .0018, p: Math.random() * 6 });
    flakes.seeded = true;
    flakes = flakes.filter(function (f) { f.y += f.v; f.x += Math.sin(f.y * 9 + f.p) * .0004; if (f.y > 1) { if (flakes.length > want) return false; f.y = -.02; f.x = Math.random(); } return true; });
    flakes.seeded = true; draw(); kick();
  }
  function kick() { if (!raf && vis && !document.hidden && (fade < 1 || (!still && (flakes.length || shares[year - D.od] >= 1)))) raf = requestAnimationFrame(loop); }
  var vis = true;

  /* ── časovnica ── */
  function drawBars() {
    var x = bars.getContext('2d'), k = bars.k, W = bars.width, H = bars.height - 16 * k, n = maps.length, w = W / n;
    x.clearRect(0, 0, W, bars.height); x.font = 11 * k + 'px Inter,system-ui,sans-serif'; x.textBaseline = 'bottom';
    shares.forEach(function (s, i) {
      var y = D.od + i, h = Math.max(2 * k, s / 100 * (H - 4 * k));
      x.fillStyle = 'rgba(255,255,255,.07)'; x.fillRect(i * w, 0, w - k, H);
      x.fillStyle = y === year ? '#f2c14e' : '#a8cae4'; x.fillRect(i * w, H - h, w - k, h);
      if (y % 10 === 0) { x.fillStyle = '#b9c9de'; x.textAlign = 'center'; x.fillText(y, (i + .5) * w, bars.height); }
    });
    var m = (NEW_METHOD - D.od) * w - k / 2; x.strokeStyle = 'rgba(242,193,78,.9)'; x.setLineDash([3 * k, 3 * k]); x.lineWidth = k; x.beginPath(); x.moveTo(m, 0); x.lineTo(m, H); x.stroke(); x.setLineDash([]);
  }
  function go(y) {
    y = Math.max(D.od, Math.min(D.do, y)); if (y !== year) { prev = year; year = y; fade = still ? 1 : 0; }
    $('cs-year').textContent = year;
    $('cs-pct').innerHTML = '<b>' + pctTxt(shares[year - D.od]) + '</b>površine Slovenije z vsaj 2 cm snega 25. decembra ob 7. uri';
    bars.setAttribute('aria-valuenow', year); bars.setAttribute('aria-valuetext', year + ': ' + pctTxt(shares[year - D.od]) + ' Slovenije pod snegom');
    drawBars(); draw(); tiles(); kick();
  }
  function stop() { clearInterval(timer); timer = null; $('cs-play').textContent = '▶ Predvajaj'; }
  function play() {
    if (timer) return stop();
    if (year === D.do) go(D.od);
    $('cs-play').textContent = '❚❚ Ustavi';
    timer = setInterval(function () { if (year >= D.do) stop(); else go(year + 1); }, 850);
  }

  /* ── kraj ── */
  function pick(k) { sel = { name: k[0], i: k[1] }; $('cs-place').value = k[0]; placeCard(); }
  function placeCard() {
    var r = place(maps, prob, D.od, sel.i, from), n = sel.name || 'Izbrana točka';
    $('cs-name').textContent = n;
    var h = '<div><b>' + probTxt(r) + '</b>verjetnost belega božiča po ARSO (vsaj 1 cm, obdobje 1981–2010)</div><div><b>' + r.white + ' od ' + r.total + '</b>' +
      plural(r.total, 'božiča', 'božičev', 'božičev', 'božičev') + (from > D.od ? ' od leta ' + from : '') + ' z vsaj 2 cm snega po kartah' + (r.last ? ', nazadnje ' + r.last : '') + '</div>';
    $('cs-res').innerHTML = h;
    $('cs-warn').hidden = !r.over;
    if (r.over) $('cs-warn').textContent = 'Karte do leta 2013 tukaj kažejo preveč snega. Risane so gladko med postajami in doline ne ločijo od okoliških hribov: v letih 1981–2010 je sneg na ' +
      Math.round(r.mapPct) + ' % kart, ARSO z upoštevanjem reliefa pa verjetnost ocenjuje na ' + probTxt(r) + '. Pri tem kraju verjemite verjetnosti.';
    tiles(r);
  }
  function tiles(r) {
    var box = $('cs-dec');
    if (r) {
      var h = '', d0 = Math.floor(D.od / 10) * 10, y, c;
      for (; d0 <= D.do; d0 += 10) {
        h += '<span>' + d0 + '</span>';
        for (y = d0; y < d0 + 10; y++) {
          if (y < D.od || y > D.do) { h += '<i></i>'; continue; }
          c = r.series[y - D.od];
          h += '<button type="button" data-y="' + y + '" data-k="' + c + '" style="--k:' + COL[c] + '"' + (y < from ? ' class="off"' : '') + ' title="' + y + ': ' + CM[c] + '" aria-label="' + y + ', ' + CM[c] + '">’' + String(y).slice(2) + '</button>';
        }
      }
      box.innerHTML = h;
    }
    var old = box.querySelector('[aria-current]'); if (old) old.removeAttribute('aria-current');
    var now = box.querySelector('[data-y="' + year + '"]'); if (now) now.setAttribute('aria-current', 'true');
  }

  /* ── kviz: samo kraji, kjer se karta ujema z ARSO-vo verjetnostjo, in kjer izid ni vedno isti ── */
  function quizStart() {
    var pool = D.kraji.filter(function (k) { var r = place(maps, prob, D.od, k[1], D.od); return !r.over && r.white >= 12 && r.white <= 52; });
    quiz = { pool: pool, log: [], q: null, used: {} }; ask();
  }
  function ask() {
    var k, y, a = Math.random() < .5 ? 1 : 0, t = 0;
    do { k = quiz.pool[Math.floor(Math.random() * quiz.pool.length)]; y = D.od + Math.floor(Math.random() * maps.length); t++; }
    while (t < 500 && ((maps[y - D.od][k[1]] > 0 ? 1 : 0) !== a || quiz.used[y]));
    quiz.used[y] = 1; quiz.q = { k: k, y: y, a: maps[y - D.od][k[1]] > 0 ? 1 : 0 };
    $('cs-q').textContent = k[0] + ', božič ' + y + ': bel ali zelen?'; $('cs-fb').textContent = ''; $('cs-ans').hidden = false; $('cs-next').hidden = true; dots();
  }
  function dots() { var h = ''; for (var i = 0; i < ROUNDS; i++) h += '<i class="' + (quiz.log[i] === undefined ? '' : quiz.log[i] ? 'ok' : 'no') + '"></i>'; $('cs-dots').innerHTML = h; }
  function answer(a) {
    var q = quiz.q, ok = a === q.a; quiz.log.push(ok); dots(); stop(); pick(q.k); go(q.y);
    $('cs-fb').textContent = (ok ? 'Drži. ' : 'Ne. ') + 'Karta za ' + q.y + ' tam kaže ' + CM[maps[q.y - D.od][q.k[1]]] + ' snega.';
    $('cs-ans').hidden = true; $('cs-next').hidden = false; var end = quiz.log.length === ROUNDS;
    if (end) $('cs-fb').textContent += ' Rezultat: ' + quiz.log.filter(Boolean).length + ' od ' + ROUNDS + '.';
    $('cs-next').textContent = end ? 'Še enkrat' : 'Naslednje vprašanje'; $('cs-next').focus({ preventScroll: true });
  }

  /* ── deljenje ── */
  function say(t) { $('cs-say').textContent = t; }
  function link() { return location.origin + location.pathname + '?leto=' + year + (sel.name ? '&kraj=' + encodeURIComponent(sel.name) : ''); }
  function shareIt() {
    var t = 'Božič ' + year + ': ' + pctTxt(shares[year - D.od]) + ' Slovenije pod snegom';
    if (navigator.share) navigator.share({ title: t, text: t, url: link() }).catch(function () {});
    else if (navigator.clipboard) navigator.clipboard.writeText(link()).then(function () { say('Povezava je kopirana.'); }, function () { say(link()); });
    else say(link());
  }
  function saveImg() {
    var c = document.createElement('canvas'), x = c.getContext('2d'), W = c.width = 1080, H = c.height = 1080, f = fade; fade = 1;
    var g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#1b3152'); g.addColorStop(.6, '#0a1424'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    var F = 'px Inter,system-ui,sans-serif'; x.fillStyle = '#fff'; x.font = '800 200' + F; x.fillText(year, 56, 220);
    x.font = '800 72' + F; x.textAlign = 'right'; x.fillText(pctTxt(shares[year - D.od]), 1020, 150);
    x.font = '400 30' + F; x.fillStyle = '#b9c9de'; x.fillText('Slovenije pod snegom', 1020, 196); x.textAlign = 'left';
    x.save(); x.translate(40, 262); mapInto(x, 1000, 1000 * D.h / D.w, 2, true); x.restore();
    x.font = '400 26' + F; x.textBaseline = 'alphabetic';
    var px = 60; COL.forEach(function (q, i) { x.fillStyle = q; x.fillRect(px, 948, 26, 26); x.fillStyle = '#b9c9de'; var t = ['0–2', '2–5', '5–10', '10–20', '20–50', '> 50 cm'][i]; x.fillText(t, px + 36, 971); px += 66 + x.measureText(t).width; });
    x.fillText('Sneg 25. 12. ob 7. uri · Vir: ARSO', 60, 1036); x.textAlign = 'right'; x.fillStyle = '#ffd978'; x.fillText('meteorec.si', 1020, 1036); fade = f;
    c.toBlob(function (b) { var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'bozic-' + year + '.png'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); say('Slika je shranjena.'); });
  }

  function bind() {
    $('cs-play').onclick = play; $('cs-prev').onclick = function () { stop(); go(year - 1); }; $('cs-nxt').onclick = function () { stop(); go(year + 1); };
    $('cs-share').onclick = shareIt; $('cs-img').onclick = saveImg;
    function scrub(e) { var r = bars.getBoundingClientRect(); stop(); go(D.od + Math.floor((e.clientX - r.left) / r.width * maps.length)); }
    bars.onpointerdown = function (e) { bars.setPointerCapture(e.pointerId); scrub(e); }; bars.onpointermove = function (e) { if (e.buttons) scrub(e); };
    bars.onkeydown = function (e) { var s = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageUp: 10, PageDown: -10, Home: -99, End: 99 }[e.key]; if (s) { e.preventDefault(); stop(); go(year + s); } };
    cv.onclick = function (e) {
      var r = cv.getBoundingClientRect(), cx = Math.floor((e.clientX - r.left) / r.width * D.w), cy = Math.floor((e.clientY - r.top) / r.height * D.h), i = inv[cy * D.w + cx];
      if (i === undefined) return;
      var best = null, bd = 17; D.kraji.forEach(function (k) { var p = cells[k[1]], dx = p % D.w - cx, dy = Math.floor(p / D.w) - cy, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = k; } });
      if (best) pick(best); else { sel = { name: '', i: i }; $('cs-place').value = ''; placeCard(); }
      draw();
    };
    $('cs-place').oninput = function () { var k = find(this.value); say(''); if (k) { pick(k); draw(); } };
    $('cs-place').onchange = function () { if (this.value && !find(this.value)) say('Tega kraja ni na seznamu. Tapnite ga na karti.'); };
    $('cs-place').onfocus = function () { this.select(); };
    $('cs-born').onchange = function () { from = +this.value || D.od; placeCard(); };
    $('cs-dec').onclick = function (e) { var b = e.target.closest('button'); if (b) { stop(); go(+b.dataset.y); } };
    $('cs-ans').onclick = function (e) { var b = e.target.closest('button'); if (b) answer(+b.dataset.a); };
    $('cs-next').onclick = function () { if (quiz.log.length === ROUNDS) quizStart(); else ask(); };
    var t; addEventListener('resize', function () { clearTimeout(t); t = setTimeout(sizeAll, 120); });
    document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else kick(); });
    if (window.IntersectionObserver) new IntersectionObserver(function (en) { vis = en[0].isIntersecting; kick(); }).observe(cv);
  }
})();
