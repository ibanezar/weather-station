/* Demo nadzorne plošče. Živo: api.meteorec.si/ in /hourly (samo zunanje meritve IREICA1) ter napoved MTR.
   Vzorčni senzorji (strele, tla, voda, druge postaje) so izmišljeni in na kartici označeni. Če živi vir
   odpove, kartica dobi vzorčne meritve IN oznako »Vzorec«: vzorec nikoli ne nosi oznake IREICA1. */
(function () {
  'use strict';
  var CFG = window.PODJETJA_CFG || {}, API = window.PODJETJA_API || { paket: function () {}, segment: function () {}, track: function () {} };
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  var NB = '\u00a0', RED = ['osnovni', 'pro', 'premium', 'po-meri'];
  var IME = { osnovni: 'Osnovni', pro: 'Pro', premium: 'Premium', 'po-meri': 'Po meri' };

  /* dejavnosti: ključi = CASES v generatorju (preverja test_podjetja.py) */
  var SEG = {
    kmetija: { ime: 'Sadovnjak, primer', dej: 'Kmetijstvo, sadjarstvo, vinogradništvo', temp: 2, gust: 30, za: ['opozorila', 'tla', 'napoved'],
      namig: 'Pri pozebi šteje vsaka stopinja. Spodaj nastavite mejo in poglejte, kdaj bi vas postaja zbudila.', tla: ['Spodnji del nasada', 'Zgornji del nasada'], st: ['Sadovnjak', 'Njiva ob potoku', 'Vinograd'], r: ['temp', 'lt', 1, 'hum', 'gt', 90] },
    kamp: { ime: 'Kamp, primer', dej: 'Turizem in gostinstvo', temp: 3, gust: 35, za: ['strele', 'vticnik', 'voda'],
      namig: 'Terasa, šotori in senčniki so odvisni od sunkov in neviht, gostje pa od vremena, ki ga pokažete na svoji strani.', tla: ['Prostor za šotore', 'Zelenica'], st: ['Recepcija', 'Prostor ob vodi', 'Terasa'], r: ['gust', 'gt', 30, 'rain', 'gt', 0.5] },
    gradbenistvo: { ime: 'Gradbišče, primer', dej: 'Gradbeništvo', temp: 5, gust: 40, za: ['opozorila', 'graf', 'postaje'],
      namig: 'Veter pri delu na višini ter mraz in dež ob betoniranju. Mejo določite po navodilih proizvajalca in svojem načrtu varnosti.', tla: ['Gradbena jama', 'Dostopna pot'], st: ['Gradbišče A', 'Gradbišče B', 'Skladišče'], r: ['temp', 'lt', 5, 'rain', 'gt', 0.5] },
    obcina: { ime: 'Občina, primer', dej: 'Občina ali javna ustanova', temp: 0, gust: 45, za: ['vticnik', 'postaje', 'opozorila'],
      namig: 'Meritev za vaš kraj, vtičnik za občinsko stran in opora pri odločitvah o prireditvah.', tla: ['Mestni park', 'Športno igrišče'], st: ['Občinska stavba', 'Zgornja vas', 'Prireditveni prostor'], r: ['gust', 'gt', 40, 'rain', 'gt', 2] },
    hmelj: { ime: 'Hmeljišče, primer', dej: 'Kmetijstvo, sadjarstvo, vinogradništvo', temp: 2, gust: 35, za: ['opozorila', 'tla', 'strele'],
      namig: 'Pozeba spomladi, veter na žičnicah in vlaga: vse na vašem hmeljišču.', tla: ['Hmeljišče sever', 'Hmeljišče jug'], st: ['Hmeljišče sever', 'Hmeljišče jug', 'Sušilnica'], r: ['hum', 'gt', 90, 'temp', 'gt', 12] },
    komunala: { ime: 'Komunala, primer', dej: 'Komunala in javne službe', temp: 0, gust: 45, za: ['pravila', 'voda', 'postaje'],
      namig: 'Naliv, veter in mraz v kraju, kjer delate. Pretoka in zapolnjenosti kanalov postaja ne meri.', tla: ['Park', 'Nasip'], st: ['Center kraja', 'Čistilna naprava', 'Zgornji zaselek'], r: ['rain', 'gt', 4, 'gust', 'gt', 0] },
    zimska: { ime: 'Zimska služba, primer', dej: 'Zimska služba in vzdrževanje cest', temp: 1, gust: 40, za: ['opozorila', 'pravila', 'postaje'],
      namig: 'Mraz, vlaga in padavine na odseku. Postaja meri zrak: temperature cestišča in višine snega ne meri.', tla: ['Brežina', 'Bankina'], st: ['Odsek v dolini', 'Prelaz', 'Most'], r: ['temp', 'lt', 1, 'rain', 'gt', 0.1] }
  };
  var KOL = { temp: { ime: 'Temperatura', e: '°C', d: 1 }, gust: { ime: 'Sunki vetra', e: 'km/h', d: 0 }, rain: { ime: 'Dež na uro', e: 'mm', d: 1 }, hum: { ime: 'Vlaga', e: '%', d: 0 } };

  var S = { seg: 'kmetija', paket: 'po-meri', kol: 'temp', obd: 24, ure: [], vzorec: false, now: null };
  function n(v, d) { return v == null || isNaN(v) ? '–' : Number(v).toFixed(d).replace('.', ',').replace('-', '\u2212'); }
  function q(v, k) { return n(v, KOL[k].d) + NB + KOL[k].e; }
  function put(id, t) { var x = $('#' + id); if (x) x.textContent = t; }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function p2(x) { return (x < 10 ? '0' : '') + x; }
  function dan(u) { return u.D + '. ' + u.M + '.'; }
  /* 1 opozorilo, 2 opozorili, 3–4 opozorila, 5+ opozoril */
  function skl(c, o) { var m = c % 100; return c + ' ' + (m === 1 ? o[0] : m === 2 ? o[1] : m === 3 || m === 4 ? o[2] : o[3]); }
  function vir(id, ok, txt) { var b = $('#m-' + id + ' .dm-src'); if (!b) return; b.className = 'dm-src ' + (ok ? 'zivo' : 'sample'); b.textContent = txt || (ok ? 'IREICA1' : 'Vzorec'); }

  /* ── podatki ── */
  /* precipTotal je vsota od polnoči: dež v uri = razlika, ob novem dnevu začne znova */
  function urne(obs) {
    var out = [], prej = null;
    obs.forEach(function (o) {
      var m = o.metric || {}, t = /^(\d+)-(\d+)-(\d+) (\d+)/.exec(o.obsTimeLocal || ''); if (!t) return;
      var key = t[1] + t[2] + t[3], tot = m.precipTotal, r = null;
      if (tot != null) { r = prej && prej.key === key ? Math.max(0, tot - prej.tot) : tot; prej = { key: key, tot: tot }; }
      out.push({ D: +t[3], M: +t[2], h: +t[4], key: key, ep: o.epoch, temp: m.tempLow, tmax: m.tempHigh, gust: m.windgustHigh, rain: r, hum: o.humidityAvg });
    });
    /* prvi zapis nima predhodnika, zato njegova vsota ni dež ene ure (razen ob polnoči) */
    if (out.length && out[0].h > 0) out[0].rain = null;
    return out.slice(-168);
  }
  function vzorcneUre() {
    var out = [], z = new Date(); z.setMinutes(0, 0, 0);
    for (var i = 167; i >= 0; i--) {
      var d = new Date(z.getTime() - i * 36e5), h = d.getHours(), day = Math.floor(i / 24), t = 5 + 5 * Math.sin((h - 9) / 24 * 2 * Math.PI) - (day === 2 ? 3 : 0);
      out.push({ D: d.getDate(), M: d.getMonth() + 1, h: h, key: '' + d.getFullYear() + p2(d.getMonth() + 1) + p2(d.getDate()), ep: Math.floor(d / 1000), temp: Math.round(t * 10) / 10, tmax: Math.round(t * 10 + 6) / 10,
        gust: Math.round(8 + 6 * Math.sin(i / 5) + (day === 4 && h > 13 && h < 18 ? 30 : 0)), rain: day === 4 && h > 13 && h < 19 ? 2.4 : 0, hum: Math.round(78 - 16 * Math.sin((h - 9) / 24 * 2 * Math.PI)) });
    }
    return out;
  }
  function json(u) { return fetch(u).then(function (r) { if (!r.ok) throw 0; return r.json(); }); }

  function zdaj() {
    return json(CFG.worker + '/').then(function (d) {
      var o = d.observations[0], m = o.metric; if (!m || m.temp == null) throw 0;
      var t = /(\d+)-(\d+)-(\d+) (\d+):(\d+)/.exec(o.obsTimeLocal || ''), min = (Date.now() - Date.parse(o.obsTimeUtc)) / 6e4;
      S.now = { temp: m.temp, hum: o.humidity, dew: m.dewpt, wind: m.windSpeed, gust: m.windGust, rain: m.precipTotal, pres: m.pressure, cas: t ? 'ob ' + +t[4] + '.' + t[5] : 'ni znan', star: !(min < 40) };
      ['zdaj', 'stanje', 'vticnik'].forEach(function (i) { vir(i, true); }); risiZdaj();
    }).catch(function () {
      if (S.now && !S.now.vz) { S.now.star = true; risiZdaj(); return; }
      S.now = { temp: -1.2, hum: 86, dew: -3.1, wind: 8, gust: 14, rain: 0, pres: 1018, cas: '', vz: true };
      ['zdaj', 'stanje', 'vticnik'].forEach(function (i) { vir(i, false); }); risiZdaj();
    });
  }
  function risiZdaj() {
    var w = S.now; if (!w) return;
    put('d-temp', n(w.temp, 1) + NB + '°C'); put('d-hum', n(w.hum, 0) + NB + '%'); put('d-dew', n(w.dew, 1) + NB + '°C'); put('d-wind', n(w.wind, 0) + NB + 'km/h');
    put('d-gust', n(w.gust, 0) + NB + 'km/h'); put('d-rain', n(w.rain, 1) + NB + 'mm'); put('d-pres', n(w.pres, 0) + NB + 'hPa');
    put('d-stik', w.vz ? 'ob 7.35' : w.cas); put('d-stanje', w.star ? 'Podatek je star' : 'Deluje');
    put('w-temp', n(w.temp, 1) + NB + '°C'); put('w-vec', 'veter ' + n(w.wind, 0) + NB + 'km/h, dež danes ' + n(w.rain, 1) + NB + 'mm');
    put('w-cas', w.vz ? 'Vzorčna vrednost' : 'Meritev ' + w.cas); postaje();
  }
  function ure() {
    return json(CFG.worker + '/hourly').then(function (d) {
      var u = urne(d.observations || []); if (u.length < 24) throw 0;
      S.ure = u; S.vzorec = false;
    }).catch(function () { if (!S.ure.length) { S.ure = vzorcneUre(); S.vzorec = true; } }).then(function () {
      ['graf', 'opozorila', 'pravila'].forEach(function (i) { vir(i, !S.vzorec); });
      put('d-popolnost', S.vzorec ? '–' : S.ure.length + ' od 168 ur'); graf(); tabela(); opozorila(); pravila();
    });
  }

  /* ── risanje ── */
  function lestvica(lo, hi, st) {
    var k = (hi - lo) / st || 1, p = Math.pow(10, Math.floor(Math.log(k) / Math.LN10)), s = [1, 2, 5, 10].filter(function (x) { return x * p >= k; })[0] * p, a = [];
    for (var v = Math.floor(lo / s) * s; v < hi + s; v += s) a.push(+v.toFixed(6));
    return a;
  }
  /* pts: [{y, x (napis na osi), t (oblaček)}]; o: {bar, meja, min, max, H, e, d} */
  function risi(box, pts, o) {
    var W = Math.max(260, box.clientWidth || 600), H = o.H || 230, L = 46, R = 10, T = 14, B = 26, ys = pts.map(function (p) { return p.y; }).filter(function (y) { return y != null; });
    if (!ys.length) { box.innerHTML = '<p class="dm-p">Za to obdobje ni meritev.</p>'; return; }
    var lo = o.min != null ? o.min : Math.min.apply(0, ys), hi = Math.max.apply(0, ys); if (o.max != null) hi = o.max;
    if (o.meja != null) { lo = Math.min(lo, o.meja); hi = Math.max(hi, o.meja); }
    if (hi - lo < 1) hi = lo + 1;
    var tk = lestvica(lo, hi, 4); if (o.max != null) tk = tk.filter(function (t) { return t <= o.max; });
    lo = tk[0]; hi = tk[tk.length - 1];
    var dec = (tk[1] - tk[0]) % 1 ? 1 : 0, N = pts.length, bw = (W - L - R) / N;
    var X = function (i) { return L + (i + .5) * bw; }, Y = function (v) { return T + (hi - v) / (hi - lo) * (H - T - B); };
    var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(o.alt) + '">';
    tk.forEach(function (t) { s += '<line class="g" x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(t) + '" y2="' + Y(t) + '"/><text x="' + (L - 8) + '" y="' + (Y(t) + 4) + '" text-anchor="end">' + n(t, dec) + '</text>'; });
    if (o.bar) pts.forEach(function (p, i) { if (p.y > 0) { var h = Y(lo) - Y(p.y), w = Math.min(24, Math.max(1, bw - 2)), r = Math.min(4, w / 2, h); s += '<path class="b" d="M' + (X(i) - w / 2) + ' ' + Y(lo) + 'v' + -(h - r) + 'q0 ' + -r + ' ' + r + ' ' + -r + 'h' + (w - 2 * r) + 'q' + r + ' 0 ' + r + ' ' + r + 'v' + (h - r) + 'z"/>'; } });
    else if (o.dot) pts.forEach(function (p, i) { if (p.y != null) s += '<circle class="d" r="6" cx="' + X(i) + '" cy="' + Y(p.y) + '"/>'; });
    else { var d = '', pen = false; pts.forEach(function (p, i) { if (p.y == null) { pen = false; return; } d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(p.y).toFixed(1); pen = true; }); s += '<path class="l" d="' + d + '"/>'; }
    if (o.meja != null) s += '<line class="m" x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(o.meja) + '" y2="' + Y(o.meja) + '"/><text x="' + (o.levo ? L + 4 : W - R) + '" y="' + (Y(o.meja) - 6) + '" text-anchor="' + (o.levo ? 'start' : 'end') + '">' + esc(o.mejaT) + '</text>';
    pts.forEach(function (p, i) { if (p.x) s += '<text x="' + X(i) + '" y="' + (H - 6) + '" text-anchor="' + (X(i) < L + 24 ? 'start' : X(i) > W - 34 ? 'end' : 'middle') + '">' + esc(p.x) + '</text>'; });
    box.innerHTML = s + '<line class="c" y1="' + T + '" y2="' + (H - B) + '" visibility="hidden"/></svg><div class="dm-tip" hidden></div>';
    var svg = $('svg', box), c = $('.c', box), tip = $('.dm-tip', box);
    function off() { tip.hidden = true; c.setAttribute('visibility', 'hidden'); }
    svg.addEventListener('pointermove', function (e) {
      var b = svg.getBoundingClientRect(), i = Math.max(0, Math.min(N - 1, Math.floor(((e.clientX - b.left) * W / b.width - L) / bw)));
      if (o.dot) { var best = -1; pts.forEach(function (p, j) { if (p.y != null && (best < 0 || Math.abs(j - i) < Math.abs(best - i))) best = j; }); i = best; }
      if (i < 0 || pts[i].y == null) { off(); return; }
      c.setAttribute('x1', X(i)); c.setAttribute('x2', X(i)); c.setAttribute('visibility', 'visible');
      tip.hidden = false; tip.textContent = pts[i].t; var tw = tip.offsetWidth / 2; tip.style.left = Math.max(tw, Math.min(b.width - tw, X(i) * b.width / W)) + 'px';
    });
    svg.addEventListener('pointerleave', off);
  }
  function graf() {
    var k = S.kol, u = S.ure.slice(-S.obd), K = KOL[k]; if (!u.length) return;
    var pts = u.map(function (x, i) {
      var lab = S.obd === 24 ? (x.h % 6 === 0 ? x.h + '.00' : '') : (x.h === 12 ? dan(x) : '');
      return { y: x[k], x: lab, t: dan(x) + ' ' + x.h + '.00: ' + q(x[k], k) };
    });
    var meja = k === 'temp' ? +$('#o-temp').value : k === 'gust' ? +$('#o-gust').value : null, ys = u.map(function (x) { return x[k]; }).filter(function (y) { return y != null; });
    var lo = Math.min.apply(0, ys), hi = Math.max.apply(0, ys), sum = ys.reduce(function (a, b) { return a + b; }, 0), za = S.obd === 24 ? 'V zadnjih 24 urah' : 'V zadnjih 7 dneh';
    var op = k === 'rain' ? za + ' je padlo ' + n(sum, 1) + NB + 'mm dežja, največ ' + n(hi, 1) + NB + 'mm v eni uri.' : k === 'gust' ? za + ' je bil najmočnejši sunek ' + q(hi, k) + '.' : za + ': od ' + q(lo, k) + ' do ' + q(hi, k) + '.';
    if (!ys.length) op = '';
    risi($('#g-svg'), pts, { H: innerWidth > 980 ? 340 : 230, bar: k === 'rain', min: k === 'rain' || k === 'gust' ? 0 : null, max: k === 'hum' ? 100 : null, meja: meja, mejaT: 'vaša meja ' + (meja == null ? '' : q(meja, k).replace(/,0/, '')), alt: K.ime + ', ' + op });
    put('g-opis', op + (k === 'temp' ? ' Prikazana je najnižja temperatura v vsaki uri.' : ''));
  }
  function tabela() {
    var d = {}, red = [];
    S.ure.forEach(function (x) { var y = d[x.key]; if (!y) { y = d[x.key] = { x: x, lo: null, hi: null, g: null, r: null }; red.push(y); }
      if (x.temp != null) y.lo = y.lo == null ? x.temp : Math.min(y.lo, x.temp); if (x.tmax != null) y.hi = y.hi == null ? x.tmax : Math.max(y.hi, x.tmax);
      if (x.gust != null) y.g = Math.max(y.g || 0, x.gust); if (x.rain != null) y.r = (y.r || 0) + x.rain; });
    $('#g-tab').innerHTML = '<table class="dm-tab"><thead><tr><th scope="col">Dan</th><th scope="col">Najnižja</th><th scope="col">Najvišja</th><th scope="col">Sunek</th><th scope="col">Dež</th></tr></thead><tbody>' +
      red.map(function (y) { return '<tr><th scope="row">' + dan(y.x) + '</th><td>' + q(y.lo, 'temp') + '</td><td>' + q(y.hi, 'temp') + '</td><td>' + q(y.g, 'gust') + '</td><td>' + q(y.r, 'rain') + '</td></tr>'; }).join('') + '</tbody></table>';
  }

  /* zaporedne ure, ki izpolnijo pogoj, so eno opozorilo */
  function dogodki(f) {
    var ev = [], cur = null;
    S.ure.forEach(function (x) {
      if (!f(x)) { cur = null; return; }
      if (cur && x.ep - cur.zad.ep < 7500) { cur.zad = x; cur.x.push(x); } else ev.push(cur = { od: x, zad: x, x: [x] });
    });
    return ev;
  }
  function kdaj(v) { return dan(v.od) + ' ob ' + v.od.h + '.00'; }
  var OBL = ['opozorilo', 'opozorili', 'opozorila', 'opozoril'];
  function opozorila() {
    var t = +$('#o-temp').value, g = +$('#o-gust').value; put('o-temp-v', n(t, 0) + NB + '°C'); put('o-gust-v', g + NB + 'km/h');
    if (!S.ure.length) return;
    var a = dogodki(function (x) { return x.temp != null && x.temp <= t; }).map(function (v) { return { v: v, t: 'Mraz', b: q(Math.min.apply(0, v.x.map(function (x) { return x.temp; })), 'temp') }; });
    var b = dogodki(function (x) { return x.gust != null && x.gust >= g; }).map(function (v) { return { v: v, t: 'Veter', b: q(Math.max.apply(0, v.x.map(function (x) { return x.gust; })), 'gust') }; });
    var vse = a.concat(b).sort(function (x, y) { return y.v.od.ep - x.v.od.ep; });
    put('o-izid', vse.length ? 'V zadnjih 7 dneh bi prejeli ' + skl(vse.length, OBL) + ' (mraz: ' + a.length + ', veter: ' + b.length + ').' : 'V zadnjih 7 dneh s temi mejami ne bi prejeli nobenega opozorila.');
    $('#o-log').innerHTML = vse.slice(0, 3).map(function (x) { return '<li><span>' + x.t + '<small>' + kdaj(x.v) + '</small></span><b>' + x.b + '</b></li>'; }).join('');
  }
  function pravila() {
    var g = function (i) { return { k: $('#r' + i + '-k').value, o: $('#r' + i + '-o').value, v: parseFloat($('#r' + i + '-v').value) }; }, p = [g(1)], dva = $('#r-in').checked;
    if (dva) p.push(g(2));
    ['k', 'o', 'v'].forEach(function (s) { $('#r2-' + s).disabled = !dva; });
    if (!S.ure.length) return;
    if (p.some(function (c) { return isNaN(c.v); })) { put('r-izid', 'Vpišite vrednost.'); return; }
    var ev = dogodki(function (x) { return p.every(function (c) { return x[c.k] != null && (c.o === 'lt' ? x[c.k] <= c.v : x[c.k] >= c.v); }); });
    put('r-izid', ev.length ? 'V zadnjih 7 dneh bi to pravilo sprožilo ' + skl(ev.length, OBL) + ', zadnjič ' + kdaj(ev[ev.length - 1]) + '.' : 'V zadnjih 7 dneh se to pravilo ne bi sprožilo.');
  }

  /* ── popravljena napoved (živo, model MTR za našo postajo) ── */
  function napoved() {
    json('/napoved-modela-live.json').then(function (d) {
      if (!(Date.now() - Date.parse(d.generated_at) < 36 * 36e5) || !d.days.length) throw 0;
      var DN = ['ned.', 'pon.', 'tor.', 'sre.', 'čet.', 'pet.', 'sob.'], c = function (v) { return n(v, 0).replace(/^\u22120$/, '0'); };
      $('#n-telo').innerHTML = '<table class="dm-tab"><caption>Najnižja / najvišja temperatura</caption><thead><tr><th scope="col">Dan</th><th scope="col">Popravljena</th><th scope="col">Splošna</th></tr></thead><tbody>' + d.days.map(function (x) {
        var p = x.date.split('-'), w = new Date(Date.UTC(+p[0], p[1] - 1, +p[2])).getUTCDay();
        return '<tr><th scope="row">' + DN[w] + ' ' + +p[2] + '. ' + +p[1] + '.</th><td><strong>' + c(x.tmin) + ' / ' + c(x.tmax) + NB + '°C</strong></td><td>' + c(x.om_tmin) + ' / ' + c(x.om_tmax) + NB + '°C</td></tr>'; }).join('') + '</tbody></table>' +
        '<p class="dm-p">Popravek se uči na meritvah postaje. Napoved je informativna, natančnosti ne jamčimo.</p>';
    }).catch(function () { $('#n-telo').innerHTML = '<p class="dm-p">Sveže napovedi trenutno ni mogoče naložiti.</p>'; });
  }

  /* ── vzorčni senzorji ── */
  var STR = { 6: 24, 13: 21, 21: 18, 29: 15, 36: 13, 44: 11, 52: 8 }, VODA = [41, 41, 40, 40, 42, 47, 58, 71, 78, 74, 66, 59, 54, 51, 49, 47, 46, 45, 44, 44, 43, 43, 42, 42];
  function vzorci() {
    var g = SEG[S.seg], i, a = [];
    for (i = 0; i <= 60; i++) a.push({ y: STR[i] || null, x: i === 0 ? 'pred 60 min' : i === 60 ? 'zdaj' : '', t: 'Pred ' + (60 - i) + ' min: ' + STR[i] + NB + 'km' });
    risi($('#s-svg'), a, { dot: true, levo: true, min: 0, max: 30, H: 190, meja: 10, mejaT: 'meja 10' + NB + 'km', alt: 'Vzorec: sedem strel v zadnji uri, oddaljenost se je zmanjšala s 24 na 8 km.' });
    put('s-opis', 'Zadnja strela: 8' + NB + 'km. Nevihta se je približala, zato pride opozorilo.');
    $('#t-telo').innerHTML = [[g.tla[0], 24, 'suho, razmislite o namakanju'], [g.tla[1], 41, 'dovolj vlage']].map(function (x) {
      return '<div class="dm-meter"><p><span>' + esc(x[0]) + '</span><b>' + x[1] + NB + '%</b></p><div class="bar"><i style="width:' + x[1] + '%"></i></div><small class="dm-p">' + (S.seg === 'kmetija' || S.seg === 'hmelj' ? x[2] : x[1] < 30 ? 'suho' : 'vlažno') + '</small></div>'; }).join('');
    risi($('#v-svg'), VODA.map(function (v, j) { return { y: v, x: j === 0 ? 'pred 24 h' : j === 23 ? 'zdaj' : '', t: 'Pred ' + (23 - j) + ' h: ' + v + NB + 'cm' }; }), { min: 0, max: 100, H: 190, meja: 70, mejaT: 'meja 70' + NB + 'cm', alt: 'Vzorec: višina vode v 24 urah, vrh 78 cm nad mejo 70 cm.' });
    put('v-opis', 'Zdaj 42' + NB + 'cm. Voda je za kratek čas presegla mejo, zato bi prejeli opozorilo.');
  }
  function postaje() {
    var w = S.now, s = SEG[S.seg].st; if (!w) return;
    var v = [[w.vz ? s[0] : 'Rečica ob Savinji', w.vz ? 'vzorec' : 'IREICA1, prava meritev', w.temp, w.gust], [s[1], 'vzorec', 3.4, 12], [s[2], 'vzorec', 1.8, 26]];
    $('#p-telo').innerHTML = v.map(function (x) { return '<li><span>' + esc(x[0]) + '<small>' + x[1] + '</small></span><b>' + n(x[2], 1) + NB + '°C<small>sunki ' + n(x[3], 0) + NB + 'km/h</small></b></li>'; }).join('');
    vir('postaje', false, w.vz ? 'Vzorec' : 'Delno vzorec');
  }

  /* ── paket in dejavnost ── */
  function url() { try { history.replaceState(null, '', location.pathname + '?segment=' + S.seg + '&paket=' + S.paket + location.hash); } catch (e) {} }
  function paket(id, klik) {
    S.paket = id; var r = RED.indexOf(id);
    $$('#d-pak button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-v') === id); });
    $$('.dm').forEach(function (m) {
      var zap = RED.indexOf(m.getAttribute('data-tier')) > r, b = $('.dm-body', m);
      m.classList.toggle('locked', zap); b.inert = zap; b.setAttribute('aria-hidden', zap); $('.dm-lock', m).hidden = !zap;
    });
    put('d-podpora', r >= 2 ? 'Prednostna' : 'Vključena v naročnino'); put('d-cta-t', 'Ogledujete si paket ' + IME[id] + '.');
    if (klik) { url(); API.paket(id); API.track('demo_package', { package: id }); }
  }
  function segment(id, klik) {
    var g = SEG[id]; S.seg = id; $('#d-seg').value = id; put('d-ime', g.ime); put('d-namig', g.namig); $('#o-temp').value = g.temp; $('#o-gust').value = g.gust;
    [1, 2].forEach(function (i) { var o = (i - 1) * 3; $('#r' + i + '-k').value = g.r[o]; $('#r' + i + '-o').value = g.r[o + 1]; $('#r' + i + '-v').value = g.r[o + 2]; });
    $('#r-in').checked = !(g.r[4] === 'gt' && g.r[5] === 0);
    $$('.dm').forEach(function (m) { var on = g.za.indexOf(m.id.slice(2)) >= 0; m.classList.toggle('za', on); $('.dm-za', m).hidden = !on; });
    $('#o-notif').hidden = true; API.segment(id, g.dej); vzorci(); postaje(); graf(); opozorila(); pravila();
    if (klik) { url(); API.track('demo_industry', { industry: id }); }
  }

  $('#d-pak').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) paket(b.getAttribute('data-v'), true); });
  $$('[data-pokazi]').forEach(function (b) { b.addEventListener('click', function () { var h = b.closest('.dm').querySelector('h3'); paket(b.getAttribute('data-pokazi'), true); h.tabIndex = -1; h.focus({ preventScroll: true }); }); });
  $('#d-seg').addEventListener('change', function (e) { segment(e.target.value, true); });
  $('#d-cta').addEventListener('click', function () { API.paket(S.paket); });
  [['#g-kol', 'kol'], ['#g-obd', 'obd']].forEach(function (x) {
    $(x[0]).addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return; var v = b.getAttribute('data-v'); S[x[1]] = x[1] === 'obd' ? +v : v;
      $$('button', $(x[0])).forEach(function (o) { o.setAttribute('aria-pressed', o === b); }); graf();
    });
  });
  $$('#o-temp,#o-gust').forEach(function (i) { i.addEventListener('input', function () { opozorila(); graf(); $('#o-notif').hidden = true; }); });
  $$('#m-pravila select,#m-pravila input').forEach(function (i) { i.addEventListener('input', pravila); });
  $('#o-test').addEventListener('click', function () {
    var t = n(+$('#o-temp').value, 0) + NB + '°C', b = $('#o-notif');
    b.innerHTML = '<span class="notif-app"><img src="/logo.svg" alt="" width="18" height="18">Meteorec <i>zdaj</i></span><b>Opozorilo: mraz</b><span>Temperatura je padla na vašo mejo (' + t + ').</span><small>Primer obvestila, ne meritev</small>';
    b.hidden = false; API.track('demo_alert_test', {});
  });
  var rt = 0, sir = innerWidth; addEventListener('resize', function () { if (innerWidth === sir) return; sir = innerWidth; clearTimeout(rt); rt = setTimeout(function () { graf(); vzorci(); }, 150); });

  var qs = new URLSearchParams(location.search), ps = qs.get('segment'), pp = qs.get('paket');
  segment(Object.prototype.hasOwnProperty.call(SEG, ps) ? ps : 'kmetija', false); paket(RED.indexOf(pp) >= 0 ? pp : 'po-meri', false);
  zdaj(); ure(); napoved();
  setInterval(function () { if (!document.hidden) zdaj(); }, 3e5);
})();
