/* Kartice pod prizorom »Dolina«: obeti, postaja v 24 urah, radar, dolina, zadnji dnevi, mesec, MTR, sneg, kamere.
   Podatke in izračune dobi iz dolina.js (window.DolinaApp) in model.js; težje vire naloži šele, ko pridejo na vrsto. */
(function () {
  'use strict';
  const A = window.DolinaApp, { S, M, n, h, num, NB, H, API, jget, spline } = A, $ = id => document.getElementById(id), now = () => Date.now();
  const WD = ['ned.', 'pon.', 'tor.', 'sre.', 'čet.', 'pet.', 'sob.'];
  const noon = k => new Date(k + 'T12:00:00Z'), dname = k => k === M.nextKey(M.dayKey(now())) ? 'Jutri' : WD[noon(k).getUTCDay()].replace(/^./, c => c.toUpperCase()) + ' ' + noon(k).getUTCDate() + '.';
  const icon = (name, alt) => { const i = h('img'); i.src = '/icons/weather/' + name + '.svg'; i.alt = alt || ''; i.width = i.height = 58; return i; };
  const big = (v, u) => { const e = h('p', 'n', v); if (u) e.append(h('small', '', u)); return e; };
  const quiet = p => p.catch(() => null), pct = x => num(x, 0) + NB + '%';
  const D = { hist: null, snow: null, acc: null, tried: {} };

  // ── hitri odgovori ──
  const QI = { zmrzal: 'clear-night', dez: 'rain', megla: 'fog-night', vrocina: 'clear-day', nevihta: 'thunderstorms-day-rain' };
  function quick() {
    const L = M.quick(A.hrs(), S.mtr, now(), S.obs && A.age() < 30 ? S.obs.metric.precipRate : 0); if (!L.length) return;
    $('quick').replaceChildren(...L.map(q => { const e = h('div', 'card q ' + q.id + (q.hot ? ' hot' : '')); e.append(h('p', 't', q.title), h('strong', '', q.big), h('p', 'w', q.when), h('p', 'o', q.note || NB), icon(q.title === 'Sneg' ? 'snow' : QI[q.id])); return e; }));
  }

  // ── obeti ──
  const rangeBar = (lo, hi, a, b) => { const e = h('span', 'bar'), i = h('i'), w = Math.max(1, b - a); i.style.left = (lo - a) / w * 100 + '%'; i.style.right = (b - hi) / w * 100 + '%'; i.style.background = 'linear-gradient(90deg,' + M.tcol(lo) + ',' + M.tcol(hi) + ')'; e.append(i); return e; };
  const deg = v => num(v, 0) + '°';
  function outlook() {
    const all = A.hrs(), t = now(), next = all.filter(x => x.t > t), cur = all.filter(x => x.t <= t).pop(); if (!next.length) return;
    const cell = (lab, x, v, mm) => { const e = h('div', 'hr'), w = M.wx(x.code, x.night); e.append(h('span', '', lab), icon(w[0], w[1]), h('b', '', deg(v)), h('i', '', mm >= 0.1 ? num(mm, 1) + NB + 'mm' : NB)); return e; };
    const L = [cell('zdaj', cur || next[0], S.obs && A.age() < 30 ? S.obs.metric.temp : (cur || next[0]).v, 0)], f = next.filter(x => x.t - t > 0.5 * H);
    // vsaka druga ura; padavine v ploščici so vsota obeh ur
    for (let i = 0; i < 24 && f[i]; i += 2) L.push(cell(M.clock(f[i].t), f[i], f[i].v, f[i].mm + (i ? f[i - 1].mm : 0)));
    const box = $('hours'), sc = box.scrollLeft; box.replaceChildren(...L); box.scrollLeft = sc;
    if (!S.om || !S.om.daily) return; const G = M.days(S.om, S.mtr, t), a = Math.min(...G.map(d => d.lo)), b = Math.max(...G.map(d => d.hi));
    $('days').replaceChildren(...G.map(d => {
      const e = h('div', 'day'), w = M.wx(d.code), v = h('span', 'v', deg(d.hi)), r = h('span', 'r'); v.append(h('small', '', deg(d.lo)));
      if (d.mm >= 0.2) r.append(h('b', '', num(d.mm, d.mm < 10 ? 1 : 0) + NB + 'mm')); else r.append('suho'); r.append(h('span', 'sep', ', '), h('br'), 'možnost ' + pct(d.pp));
      e.append(h('span', 'd', dname(d.key)), icon(w[0], w[1]), h('span', 'l', w[1]), v, rangeBar(d.lo, d.hi, a, b), r); return e;
    }));
  }

  // ── postaja v 24 urah ──
  function spark(P, col, o) {
    o = o || {}; const W = 260, HH = 48, s = n('svg', { viewBox: '0 0 ' + W + ' ' + HH, preserveAspectRatio: 'none', 'aria-hidden': 'true' }), t1 = now(), t0 = t1 - 24 * H, V = P.map(p => p[1]); if (P.length < 3) return s;
    let mn = o.zero ? 0 : Math.min(...V), mx = Math.max(...V); if (mx - mn < (o.min || 1)) { const c = (mx + mn) / 2, k = (o.min || 1) / 2; if (o.zero) mx = o.min; else { mn = c - k; mx = c + k; } }
    const X = t => (t - t0) / (t1 - t0) * W, Y = v => HH - 2 - (v - mn) / (mx - mn) * (HH - 6);
    if (o.bars) { s.append(n('line', { x1: 0, x2: W, y1: HH - 1, y2: HH - 1, stroke: '#2b554c', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke' })); P.forEach(p => { if (p[1] > 0) s.append(n('rect', { x: X(p[0]) - 4, width: 8, y: Y(p[1]), height: HH - Y(p[1]), fill: col })); }); return s; }
    const d = spline(P.map(p => [X(p[0]), Y(p[1])])); s.append(n('path', { d: d + 'L' + X(P[P.length - 1][0]).toFixed(1) + ' ' + HH + 'L' + X(P[0][0]).toFixed(1) + ' ' + HH + 'Z', fill: col, opacity: 0.16 }), n('path', { d, fill: 'none', stroke: col, 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke' })); return s;
  }
  const slot = t => 'med ' + M.hourOf(t) + '. in ' + (M.hourOf(t) + 1) + '. uro';
  function tiles() {
    const t = now(), L = S.hourly.map(o => ({ o, m: o.metric || {}, t: o.epoch ? o.epoch * 1000 : Date.parse(o.obsTimeUtc) })).filter(x => x.t > t - 24.5 * H && x.t <= t); if (L.length < 6) { if (!S.hourly.length) return; }
    const ob = S.obs && A.age() < 90 ? S.obs : null, om = ob ? ob.metric : {}, out = [];
    const tile = (title, big, sub, pic, sub2) => { const e = h('div', 'card tile'); e.append(h('h3', '', title), big, h('p', '', sub || NB)); if (sub2 != null) e.append(h('p', '', sub2 || NB)); if (pic) e.append(pic); out.push(e); };
    const ser = f => L.map(x => [x.t, f(x)]).filter(p => p[1] != null && isFinite(p[1])), top = (P, s) => P.length ? P.reduce((a, b) => s * b[1] > s * a[1] ? b : a) : null;
    const T = ser(x => x.m.tempAvg), hi = top(ser(x => x.m.tempHigh).concat(om.temp != null ? [[S.obsT, om.temp]] : []), 1), lo = top(ser(x => x.m.tempLow).concat(om.temp != null ? [[S.obsT, om.temp]] : []), -1);
    if (hi && lo) tile('Temperatura', big(num(lo[1], 1) + ' do ' + num(hi[1], 1), '°C'), 'najtopleje ' + slot(hi[0]), spark(T.concat(om.temp != null ? [[S.obsT, om.temp]] : []), '#ff9a63', { min: 4 }));
    const g = top(ser(x => x.m.windgustHigh), 1), last = L[L.length - 1], wd = ob && ob.winddir != null ? ob.winddir : last && last.o.winddirAvg;
    if (g) tile('Sunki vetra', big('do ' + num(g[1], 1), 'km/h'), slot(g[0]) + (om.windSpeed >= 1 && wd != null ? ', zdaj smer ' + M.dir(wd) : ''), spark(ser(x => x.m.windgustHigh), '#7fd6b4', { zero: 1, min: 15 }));
    const hn = ob && ob.humidity != null ? [[S.obsT, ob.humidity]] : [], hh = top(ser(x => x.o.humidityHigh).concat(hn), 1), hl = top(ser(x => x.o.humidityLow).concat(hn), -1); if (hh && hl) tile('Vlaga', big(num(hl[1], 0) + ' do ' + num(hh[1], 0), '%'), om.dewpt != null && om.temp != null ? 'do rosišča ' + num(om.temp - om.dewpt, 1) + NB + '°C' : '', spark(ser(x => x.o.humidityAvg).concat(hn), '#8cc4f2', { min: 20 }));
    const P = ser(x => x.m.pressureMax != null && x.m.pressureMin != null ? (x.m.pressureMax + x.m.pressureMin) / 2 : null); if (P.length > 5 && om.pressure != null) { const d = om.pressure - P[0][1]; tile('Sprememba tlaka', big((d > 0 ? '+' : '') + num(d, 1), 'hPa'), 'v 24 urah, zdaj ' + num(om.pressure, 0) + NB + 'hPa', spark(P.concat([[S.obsT, om.pressure]]), '#c3b2f5', { min: 6 })); }
    // dež po urah iz dnevnega seštevka, ki se ob polnoči postavi na nič
    const R = []; L.forEach((x, i) => { const p = L[i - 1]; if (!p || x.m.precipTotal == null || p.m.precipTotal == null || x.t - p.t > 2.1 * H) return; R.push([x.t, M.dayKey(x.t) === M.dayKey(p.t) ? Math.max(0, x.m.precipTotal - p.m.precipTotal) : x.m.precipTotal]); });
    if (R.length > 5) { const s = R.reduce((q, p) => q + p[1], 0); tile('Dež', big(num(s, 1), 'mm'), s > 0 ? 'danes ' + num(om.precipTotal, 1) + NB + 'mm' : 'brez padavin', spark(R, '#8cc4f2', { bars: 1, zero: 1, min: 1 })); }
    const uv = S.om && S.om.daily && S.om.daily.uv_index_max[S.om.daily.time.indexOf(M.dayKey(t))]; if (om.solarRadiation != null) tile('Moč sonca', big(num(om.solarRadiation, 0), 'W/m²'), uv != null ? 'UV danes do ' + num(uv, 0) : '', spark(ser(x => x.o.solarRadiationHigh), '#ffd25e', { zero: 1, min: 100 }));
    const v = S.varp, vt = v && Date.parse(v.updated_utc); if (v && v.current.pm25_ugm3 != null && t - vt < 2 * H) { const p = v.current.pm25_ugm3, sc = h('div', 'scale'), i = h('i'); i.style.left = Math.min(100, Math.sqrt(p / 100) * 100) + '%'; sc.append(i); tile('Delci PM₂,₅', big(num(p, 0), 'µg/m³'), M.pm(p) + ', Varpolje ob ' + M.clock(vt), sc); }
    const L0 = M.moon(t), dn = x => { const k = Math.max(0, Math.round((M.midnight(M.dayKey(x)) - M.midnight(M.dayKey(t))) / (24 * H))); return k === 0 ? 'danes' : k === 1 ? 'jutri' : k === 2 ? 'čez 2 dneva' : 'čez ' + k + ' dni'; }, first = L0.full < L0.fresh;
    tile(L0.name, big(num(L0.pct, 0), '% osvetljene'), first ? 'polna luna ' + dn(L0.full) : 'mlaj ' + dn(L0.fresh), moonPic(L0));
    $('tiles').replaceChildren(...out);
  }
  function moonPic(m) { const s = n('svg', { viewBox: '-30 -30 60 60', class: 'moon', 'aria-hidden': 'true' }), r = 26, wax = m.e < 180, c = Math.cos(m.e * Math.PI / 180), x = Math.abs(c) * r; s.append(n('circle', { r, fill: '#0f2824' })); if (m.pct > 1) s.append(n('path', { d: 'M0 ' + -r + 'A' + r + ' ' + r + ' 0 0 ' + (wax ? 1 : 0) + ' 0 ' + r + 'A' + x.toFixed(2) + ' ' + r + ' 0 0 ' + ((wax ? c > 0 : c < 0) ? 0 : 1) + ' 0 ' + -r + 'Z', fill: '#f3ecd2' })); return s; }

  // ── radar ──
  const R = { view: 'sirok', data: null, border: null, img: null, timer: null, i: 0, cache: {} };
  const CITY = { sirok: [['Rečica', 46.3258, 14.9211, 1], ['Ljubljana', 46.0511, 14.5051], ['Maribor', 46.5547, 15.6459], ['Koper', 45.5469, 13.7294], ['Zagreb', 45.815, 15.9819], ['Celovec', 46.6249, 14.3053], ['Gradec', 47.0707, 15.4395], ['Benetke', 45.4408, 12.3155]], savinja: [['Rečica', 46.3258, 14.9211, 1], ['Solčava', 46.4201, 14.6918], ['Luče', 46.3565, 14.7436], ['Gornji Grad', 46.296, 14.8077], ['Velenje', 46.3592, 15.1109], ['Celje', 46.2309, 15.2604], ['Žalec', 46.2515, 15.1649, 0, 1], ['Kamnik', 46.2259, 14.6121]] };
  const merc = la => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360));
  function radarBase() {
    const v = R.data.pogledi.find(p => p.id === R.view), [[la0, lo0], [la1, lo1]] = v.meje, W = 1024, HH = Math.round(W * (merc(la1) - merc(la0)) / ((lo1 - lo0) * Math.PI / 180)), X = lo => (lo - lo0) / (lo1 - lo0) * W, Y = la => (merc(la1) - merc(la)) / (merc(la1) - merc(la0)) * HH, box = $('map'), vb = '0 0 ' + W + ' ' + HH; box.style.aspectRatio = W + '/' + HH;
    const base = n('svg', { viewBox: vb, 'aria-hidden': 'true' }), over = n('svg', { viewBox: vb, role: 'img', 'aria-label': 'Radarska karta, ' + v.ime });
    if (R.border) { const d = 'M' + R.border.map(p => X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L') + 'Z'; base.append(n('path', { d, fill: '#23473f' })); over.append(n('path', { d, fill: 'none', stroke: '#a9c2ba', 'stroke-width': 2, opacity: 0.8 })); }
    const fs = box.clientWidth < 420 ? 34 : 24; CITY[R.view].forEach(c => { const x = X(c[2]), y = Y(c[1]); if (x < 10 || x > 1014) return; over.append(n('circle', { cx: x, cy: y, r: c[3] ? 11 : 5, fill: c[3] ? '#ffd25e' : '#e9f1ee', stroke: '#0f2824', 'stroke-width': 3 }), n('text', { x: x + (c[4] ? 0 : 15), y: y + (c[4] ? fs + 12 : 8), 'text-anchor': c[4] ? 'middle' : 'start', 'font-size': fs, 'font-weight': c[3] ? 700 : 500, fill: '#fff', stroke: '#0f2824', 'stroke-width': 5, 'paint-order': 'stroke', 'stroke-linejoin': 'round' }, c[0])); });
    R.img = h('img'); R.img.alt = ''; box.replaceChildren(base, R.img, over);
  }
  const frameUrl = i => API + '/radar-composite?pogled=' + R.view + '&t=' + R.data.okvirji[i].zig, pre = i => { const u = frameUrl(i); return R.cache[u] || (R.cache[u] = new Promise(r => { const g = new Image(); g.onload = () => r(u); g.onerror = () => { delete R.cache[u]; r(null); }; g.src = u; })); };
  async function show(i) { R.i = i; $('ra-t').value = i; $('ra-c').textContent = M.clock(Date.parse(R.data.okvirji[i].cas)); $('ra-t').setAttribute('aria-valuetext', $('ra-c').textContent); const u = await pre(i); if (u && R.i === i) { R.img.src = u; R.img.style.visibility = ''; } else if (!u && R.i === i) R.img.style.visibility = 'hidden'; }
  const stop = () => { clearInterval(R.timer); R.timer = null; $('ra-play').textContent = 'Predvajaj zadnjo uro'; };
  async function radar() {
    const [d, b] = await Promise.all([quiet(jget(API + '/radar-composite.json')), R.border || quiet(jget('/radar-3d/slovenija.json'))]); if (b) R.border = b;
    if (!d || !d.okvirji || !d.okvirji.length) { if (!R.data) $('map').replaceChildren(h('p', 'wait nomap', 'Radarske slike trenutno ni.')); return; }
    const latest = !R.data || R.i === R.data.okvirji.length - 1; R.data = d; $('ra-t').max = d.okvirji.length - 1; $('ra-t').value = R.i;
    if (!R.img) { radarBase(); const G = d.legenda.filter((_, i) => i % 2 === 0); $('ra-l').replaceChildren(...G.map(l => { const s = h('span', '', num(l.mmh, l.mmh < 1 ? 1 : 0)); s.style.borderTopColor = l.barva; return s; }), h('b', '', NB + 'mm/h')); }
    if (latest && !R.timer) show(d.okvirji.length - 1); else R.i = Math.min(R.i, d.okvirji.length - 1);
  }
  $('ra-t').addEventListener('input', e => { if (!R.data) return; stop(); show(+e.target.value); });
  $('ra-play').addEventListener('click', async () => { if (!R.data) return; if (R.timer) { stop(); return; } $('ra-play').textContent = 'Nalagam'; const v = R.view, N = R.data.okvirji.length; await Promise.all(R.data.okvirji.map((_, i) => pre(i))); if (R.view !== v || R.timer) return; $('ra-play').textContent = 'Ustavi'; let i = 0, wait = 0; show(0); R.timer = setInterval(() => { if (document.hidden) return; if (i >= N - 1 && wait++ < 3) return; wait = 0; i = i >= N - 1 ? 0 : i + 1; show(i); }, 420); });
  const press = (sel, b) => document.querySelectorAll(sel).forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => { press('[data-view]', b); R.view = b.dataset.view; stop(); if (R.data) { radarBase(); show(R.data.okvirji.length - 1); } }));

  // ── dolina zdaj ──
  function valley() {
    const L = [], t = now(), add = (name, m, v, note) => { const e = h('div', 'vr'), s = h('span', '', name); s.append(h('small', '', m)); e.append(s, h('b', '', v), h('i', '', note)); L.push(e); }, T = v => num(v, 1) + NB + '°C';
    if (S.obs && A.age() < 90) add('Rečica', '366 m', T(S.obs.metric.temp), 'veter ' + num(S.obs.metric.windSpeed, 0) + NB + 'km/h');
    const v = S.varp; if (v && t - Date.parse(v.updated_utc) < 2 * H) add('Varpolje', 'IREICA7', T(v.current.temp_c), 'veter ' + num(v.current.wind_speed_kmh, 0) + NB + 'km/h');
    const P = S.pass && S.pass.postaje || {}; [['gornji_grad', 'Gornji Grad', '431 m'], ['crnivec', 'Črnivec', '902 m']].forEach(([k, a, b]) => { const p = P[k]; if (p && p.temp_c != null && t - Date.parse(p.ts) < 3 * H) add(a, b, T(p.temp_c), 'veter ' + num(p.veter_kmh, 0) + NB + 'km/h'); });
    (S.water || []).filter(w => w.reka === 'Savinja' && ['Solčava I', 'Nazarje', 'Letuš I'].includes(w.merilno_mesto) && w.pretok != null).sort((a, b) => a.pretok - b.pretok).forEach(w => add('Savinja', w.merilno_mesto.replace(' I', ''), num(w.pretok, w.pretok < 100 ? 1 : 0) + NB + 'm³/s', w.temperatura != null ? 'voda ' + num(w.temperatura, 1) + NB + '°C' : ''));
    if (L.length) $('valley').replaceChildren(...L);
  }

  // ── zadnjih 7 dni, mesec ──
  function past() {
    if (!D.hist) return; const K = Object.keys(D.hist).filter(k => k < M.dayKey(now()) && D.hist[k].tempHigh != null).sort().slice(-7).reverse(), L = K.map(k => D.hist[k]), a = Math.min(...L.map(d => d.tempLow)), b = Math.max(...L.map(d => d.tempHigh));
    $('past').replaceChildren(...K.map((k, i) => { const d = L[i], e = h('div', 'day'), v = h('span', 'v', deg(d.tempHigh)), r = h('span', 'r'); v.append(h('small', '', deg(d.tempLow))); if (d.precipTotal >= 0.2) r.append(h('b', '', num(d.precipTotal, 1) + NB + 'mm')); else r.append('suho'); r.append(h('span', 'sep', ', '), h('br'), 'srednja ' + num(d.tempAvg, 1) + '°', ...(d.windgustHigh != null ? [h('span', 'sep', ', '), h('br'), 'sunki ' + num(d.windgustHigh, 0) + NB + 'km/h'] : [])); e.append(h('span', 'd', dname(k)), v, rangeBar(d.tempLow, d.tempHigh, a, b), r); return e; }));
    const key = M.dayKey(now()), m = M.month(D.hist, key), box = $('month'), mi = +key.slice(5, 7) - 1; $('mo-h').textContent = ['Januar', 'Februar', 'Marec', 'April', 'Maj', 'Junij', 'Julij', 'Avgust', 'September', 'Oktober', 'November', 'December'][mi] + ' do zdaj';
    if (!m || m.avg == null) { box.replaceChildren(h('p', 'wait', 'Za primerjavo je v mesecu še premalo dni.')); return; }
    const row = (b1, s) => { const e = h('div', 'mr'); e.append(h('b', '', b1), h('span', '', s)); return e; }, df = m.cur.avg - m.avg, tot = m.prev.length + 1;
    box.replaceChildren(row(num(m.cur.avg, 1) + NB + '°C', 'povprečje, ' + (Math.abs(df) < 0.1 ? 'enako kot običajno' : num(Math.abs(df), 1) + NB + '°C ' + (df > 0 ? 'topleje' : 'hladneje') + ' kot običajno')), row(num(m.cur.mm, 0) + NB + 'mm', 'padavin, običajno do tega dne ' + num(m.mm, 0) + NB + 'mm'), row(num(m.cur.lo, 1) + ' do ' + num(m.cur.hi, 1) + NB + '°C', 'najnižja in najvišja v mesecu'), h('p', 'src', m.rank + '. najtoplejši od ' + tot + '. Primerjava: isti dnevi ' + m.prev[0].y + '–' + m.prev[m.prev.length - 1].y + ', naša postaja.'));
  }

  // ── MTR ──
  let Q = 'tmax';
  function mtr() {
    const svg = $('mtr'), W = svg.clientWidth, HH = svg.clientHeight; if (!W || !D.hist || !S.mtr) return; svg.textContent = ''; svg.setAttribute('viewBox', '0 0 ' + W + ' ' + HH);
    const today = M.dayKey(now()), hk = Q === 'tmax' ? 'tempHigh' : 'tempLow', K = Object.keys(D.hist).filter(k => k < today && D.hist[k][hk] != null).sort().slice(W > 600 ? -14 : -6), F = S.mtr.filter(d => d.date > today && d[Q] != null); if (!K.length || !F.length) return;
    const d0 = noon(K[0]).getTime(), d1 = noon(F[F.length - 1].date).getTime(), l = 34, r = 26, X = k => l + (noon(k).getTime() - d0) / (d1 - d0) * (W - l - r), sd = d => 1.28 * (d[Q + '_sd'] || 0), V = K.map(k => D.hist[k][hk]).concat(F.flatMap(d => [d[Q] - sd(d), d[Q] + sd(d), d['om_' + Q]])).filter(v => v != null), lo = Math.floor(Math.min(...V)) - 1, hi = Math.ceil(Math.max(...V)) + 1, Y = v => HH - 30 - (v - lo) / (hi - lo) * (HH - 46);
    const st = [1, 2, 5, 10].find(s => (hi - lo) / s <= 6) || 10; for (let v = Math.ceil(lo / st) * st; v <= hi; v += st) svg.append(n('line', { x1: l, x2: W, y1: Y(v), y2: Y(v), stroke: '#2c4a43' }), n('text', { x: 0, y: Y(v) + 5, 'font-size': 14, fill: '#a9c2ba' }, num(v, 0) + '°'));
    svg.append(n('path', { d: 'M' + F.map(d => X(d.date) + ' ' + Y(d[Q] + sd(d))).join('L') + 'L' + F.slice().reverse().map(d => X(d.date) + ' ' + Y(d[Q] - sd(d))).join('L') + 'Z', fill: '#ff9a63', opacity: 0.2 }));
    const line = (P, c, dash) => svg.append(n('path', { d: 'M' + P.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L'), fill: 'none', stroke: c, 'stroke-width': 3, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', 'stroke-dasharray': dash || 'none' }));
    line(K.map(k => [X(k), Y(D.hist[k][hk])]), '#fff'); line(F.filter(d => d['om_' + Q] != null).map(d => [X(d.date), Y(d['om_' + Q])]), '#c3b2f5', '2 8'); line(F.map(d => [X(d.date), Y(d[Q])]), '#ff9a63');
    F.forEach(d => { const dn = d['om_' + Q] > d[Q]; svg.append(n('circle', { cx: X(d.date), cy: Y(d[Q]), r: 5.5, fill: '#ff9a63' }), n('text', { x: X(d.date), y: Y(d[Q]) + (dn ? 25 : -13), 'text-anchor': 'middle', 'font-size': 16, 'font-weight': 650, fill: '#fff', stroke: '#14302b', 'stroke-width': 4, 'paint-order': 'stroke' }, num(d[Q], 0) + '°')); });
    const TD = S.hourly.filter(o => (o.obsTimeLocal || '').slice(0, 10) === today && o.metric).map(o => o.metric[hk]).concat(S.obs && A.age() < 90 ? [S.obs.metric.temp] : []).filter(v => v != null); if (TD.length) { const v = Q === 'tmax' ? Math.max(...TD) : Math.min(...TD), y = K[K.length - 1]; line([[X(y), Y(D.hist[y][hk])], [X(today), Y(v)]], '#fff'); svg.append(n('circle', { cx: X(today), cy: Y(v), r: 5.5, fill: '#14302b', stroke: '#fff', 'stroke-width': 3 })); }
    const step = W > 600 ? 3 : 2, tx = (k, s) => svg.append(n('text', { x: X(k), y: HH - 4, 'text-anchor': 'middle', 'font-size': 14, fill: '#a9c2ba' }, s)); K.forEach((k, i) => { if ((K.length - 1 - i) % step === 0) tx(k, noon(k).getUTCDate() + '.' + (W > 600 ? ' ' + (noon(k).getUTCMonth() + 1) + '.' : '')); }); tx(today, W > 600 ? 'danes' : 'dan.'); F.forEach(d => tx(d.date, WD[noon(d.date).getUTCDay()].slice(0, W > 600 ? 4 : 3)));
    svg.setAttribute('aria-label', (Q === 'tmax' ? 'Najvišja' : 'Najnižja') + ' dnevna temperatura. MTR napoveduje: ' + F.map(d => dname(d.date).toLowerCase() + ' ' + num(d[Q], 0) + ' °C').join(', ') + '.');
    const a = D.acc && D.acc.leads && D.acc.leads['1'], z = a && a.all_time[Q], rr = a && a.rolling && a.rolling[Q] && a.rolling[Q].slice(-1)[0], since = a && a.date_range.from.split('-').map(Number);
    $('mtr-s').textContent = 'Krogec: danes do zdaj. Pas: razpon, v katerem MTR pričakuje 8 od 10 dni.' + (z ? ' Povprečna napaka za en dan vnaprej od ' + since[2] + '. ' + since[1] + '.: MTR ' + num(z.mae_mtr, 1) + NB + '°C, Open-Meteo ' + num(z.mae_om, 1) + NB + '°C.' + (rr && rr.n >= 20 ? ' Zadnjih 30 dni: MTR ' + num(rr.mae_mtr, 1) + NB + '°C, Open-Meteo ' + num(rr.mae_om, 1) + NB + '°C.' : '') : '');
  }
  document.querySelectorAll('[data-q]').forEach(b => b.addEventListener('click', () => { press('[data-q]', b); Q = b.dataset.q; mtr(); }));

  // ── sneg ──
  function snow() {
    if (!D.tried.snow) return; const G = D.snow && D.snow.in_season && (D.snow.days || []).filter(d => d.date > M.dayKey(now()) && d.p_snow != null); if (!G || !G.length) { $('snow-card').hidden = true; return; }
    $('snow').replaceChildren(...G.map(d => { const e = h('div', 'sr'), b = h('span', 'bar'), i = h('i'), p = d.p_snow * 100; i.style.left = 0; i.style.width = Math.max(1, p) + '%'; i.style.background = '#cfe2ff'; b.append(i); e.append(h('span', '', dname(d.date)), b, h('b', '', p < 1 ? '< 1' + NB + '%' : pct(p))); return e; }), h('p', 'src', 'Možnost vsaj 1 cm novega snega v Gornjem Gradu. Poskusni model MTR, naša postaja snega ne meri.'));
  }

  // ── kamere ARSO ──
  $('cams').replaceChildren(...[0, 1, 2, 3].map(() => h('div', 'ph')));
  const CAMS = [['Logarska dolina', 'n'], ['Pavličevo sedlo', 'ne'], ['Radegunda', 'sw'], ['Celje', 'n']];
  async function cams() {
    const d = await quiet(jget(API + '/arso-cam?format=json&obmocje=Savinjska')), L = CAMS.map(([k, s]) => d && (d.kamere || []).find(c => c.kamera === k && c.smer === s)).filter(c => c && now() - Date.parse(c.posnet) < 3 * H); if (!L.length) { if (!$('cams').querySelector('a')) $('cams-card').hidden = true; return; }
    $('cams-card').hidden = false; $('cams').replaceChildren(...L.map(c => { const a = h('a'), i = h('img'), u = API + c.slika + '&t=' + encodeURIComponent(c.posnet); a.href = u; i.src = u; i.alt = 'Kamera ' + c.kamera; i.loading = 'lazy'; i.width = 640; i.height = 360; a.append(i, c.kamera, h('small', '', 'ob ' + M.clock(Date.parse(c.posnet)))); return a; }));
  }

  A.draw = () => { [quick, outlook, tiles, valley, past, mtr, snow].forEach(f => { try { f(); } catch (e) { console.error('kartica ' + f.name, e); } }); if (S.done) { ['hours', 'days', 'tiles', 'valley'].forEach(id => { if (!$(id).childElementCount) $(id).append(h('p', 'wait', 'Podatkov trenutno ni.')); }); $('quick').hidden = !$('quick').querySelector('strong'); } };
  // radar, arhiv in kamere šele, ko se jim bralec približa
  const near = (id, f) => { const go = () => { f(); setInterval(() => { if (!document.hidden) f(); }, 3e5); }; if (!('IntersectionObserver' in window)) { go(); return; } const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); go(); } }, { rootMargin: '500px' }); o.observe($(id)); };
  near('map', radar); near('cams-card', cams);
  let got = 0; near('past', () => { if (got) return; got = 1; quiet(jget('/history.json', 25000)).then(d => { if (d) D.hist = d; else { got = 0; ['past', 'month'].forEach(id => $(id).replaceChildren(h('p', 'wait', 'Arhiva ni bilo mogoče prebrati.'))); $('mtr-s').textContent = 'Za graf manjkajo meritve iz arhiva.'; } A.draw(); }); quiet(jget('/data/mtr-accuracy.json')).then(d => { D.acc = d; A.draw(); }); });
  quiet(jget('/napoved-snega.json')).then(d => { D.snow = d; D.tried.snow = 1; snow(); });
  A.draw();
})();
