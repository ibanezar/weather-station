/* Poskus naslovnice »Dolina«: živi podatki, iste poti kot produkcija (api.meteorec.si: /current, /hourly, /napoved-om,
   /nowcast, /arso-warning, /arso-water, /crnivec-drsi; datoteke napoved-modela-live.json, data/horizons.json, blog.json).
   Samo zunanje meritve. Izračuni so v model.js. */
(function () {
  'use strict';
  const M = window.Dolina, H = M.H, num = M.num, API = 'https://api.meteorec.si', $ = id => document.getElementById(id), NB = '\u00a0';
  const S = { obs: null, obsT: null, hourly: [], om: null, mtr: null, place: null, near: null, warn: null, river: null, pass: null, sky: '' };
  const NS = 'http://www.w3.org/2000/svg';
  const n = (tag, at, txt) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt != null) e.textContent = txt; return e; };
  const h = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const val = (id, v, unit, sub) => { const e = $(id); e.textContent = v; if (unit && v !== '–') e.append(h('small', '', unit)); if (sub != null) $(id + '-s').textContent = sub || NB; };
  const jget = async (u, ms) => { const c = new AbortController(), t = setTimeout(() => c.abort(), ms || 12000); try { const r = await fetch(u, { signal: c.signal }); if (!r.ok) throw new Error('HTTP ' + r.status); return await r.json(); } finally { clearTimeout(t); } };
  const now = () => Date.now(), age = () => S.obsT == null ? Infinity : (now() - S.obsT) / 6e4;
  const spline = P => { let s = 'M' + P[0].map(x => x.toFixed(1)).join(' '); for (let i = 0; i < P.length - 1; i++) { const a = P[i - 1] || P[i], b = P[i], c = P[i + 1], d = P[i + 2] || c; s += 'C' + [b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]].map(x => x.toFixed(1)).join(' '); } return s; };

  let hrs = [];
  function rebuild() { if (!S.om) return; hrs = M.correct(M.hours(S.om), S.mtr, now(), S.obs && age() < 30 ? S.obs.metric.temp : null); }

  // ── prizor ──
  const DEMO = { vecer: () => ['set', 1], noc: () => ['midnight', 0], dez: () => ['noon', 63], sneg: () => ['noon', 73], poletje: () => ['summer', 1] };
  function moment() {
    const t = now(); if (!S.sky) { const c = hrs.filter(x => x.t <= t).pop(); let code = c ? c.code : null; const m = S.obs && S.obs.metric; if (m && age() < 30 && m.precipRate > 0 && !M.wet(code)) code = m.temp <= 0.5 ? 73 : 61; return { t, code }; }
    const [k, code] = DEMO[S.sky](), d0 = M.midnight(M.dayKey(t)), sd = S.place && M.sunDay(M.dayKey(t), S.place);
    if (k === 'summer') return { t: Date.parse(M.dayKey(t).slice(0, 4) + '-06-21T12:30:00Z'), code };
    return { t: k === 'set' && sd ? sd.to - 12 * 6e4 : k === 'midnight' ? d0 + 1.5 * H : d0 + 13 * H, code };
  }
  function scene() {
    const el = $('scene'), svg = $('sky'), W = el.clientWidth, HH = el.offsetHeight, y0 = $('low').offsetTop - 20, wide = W > 760, { t, code } = moment(), p = S.place;
    svg.textContent = ''; svg.setAttribute('width', W); svg.setAttribute('height', HH); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + HH);
    const s = p ? M.sun(t, p.lat, p.lon) : { alt: 15, az: 180 }, C = M.skyColors(s.alt, code), ink = M.css(C.ink); el.style.setProperty('--sky-ink', ink);
    const defs = n('defs'), lin = (id, st, y2) => { const g = n('linearGradient', { id, x1: 0, x2: 0, y1: 0, y2, gradientUnits: 'userSpaceOnUse' }); st.forEach(q => g.append(n('stop', { offset: q[0], 'stop-color': q[1] }))); return g; };
    defs.append(lin('g-sky', [[0, M.css(C.top)], [1, M.css(C.bot)]], y0 - 40)); svg.append(defs, n('rect', { width: W, height: y0 + 10, fill: 'url(#g-sky)' }));
    if (!p) { svg.append(n('rect', { y: y0 - 90, width: W, height: HH, fill: '#0c211e' })); return; }
    const key = M.dayKey(t), sd = M.sunDay(key, p), a0 = sd ? M.sun(sd.from, p.lat, p.lon).az : 125, a1 = sd ? M.sun(sd.to, p.lat, p.lon).az : 235;
    const span = Math.min(360, (a1 - a0) / (wide ? 0.57 : 0.7)), left = (a0 + a1) / 2 - span * (wide ? 0.565 : 0.5), X = a => (a - left) / span * W;
    const P = [], path = [], tick = []; let top = 0; const d0 = M.midnight(key);
    for (let m = 0; m < 1440; m += 5) { const q = M.sun(d0 + m * 6e4, p.lat, p.lon); if (q.alt > 0) { path.push(q); top = Math.max(top, q.alt); if (wide && m % 60 === 0 && M.visible(q, p.horizon)) tick.push([q, m / 60]); } }
    const k = Math.min(wide ? 15.5 : 9.2, (y0 - (wide ? 262 : 90)) / (top || 20)), Y = e => y0 - e * k;
    for (let a = Math.floor(left) - 2; a <= left + span + 2; a++) P.push([X(a), Y(M.ridge(p.horizon, a))]);
    const clear = 1 - M.cover(code), up = M.visible(s, p.horizon), line = C.ink[0] > 200 ? '#cfe0e2' : '#fffdf2';
    if (path.length > 2) svg.append(n('path', { d: spline(path.map(q => [X(q.az), Y(q.alt)])), fill: 'none', stroke: line, 'stroke-width': 2, 'stroke-dasharray': '1 9', 'stroke-linecap': 'round', opacity: s.alt < -4 ? 0.4 : 0.95 }));
    tick.forEach(([q, hr]) => { if (Math.abs(q.az - s.az) < 7 && up) return; const x = X(q.az), y = Y(q.alt); if (hr % 2 && top > 35) return; svg.append(n('circle', { cx: x, cy: y, r: 4, fill: line }), n('text', { x, y: y + 26, 'text-anchor': 'middle', 'font-size': 16, fill: ink }, hr)); });
    if (s.alt > -6) {
      const g = n('radialGradient', { id: 'g-sun' }), low = s.alt < 6; [[0, 0.95], [0.12, 0.8], [0.4, 0.3], [1, 0]].forEach(q => g.append(n('stop', { offset: q[0], 'stop-color': low ? '#ffd9a0' : '#fff3c4', 'stop-opacity': q[1] * (0.25 + 0.75 * clear) }))); defs.append(g);
      const x = X(s.az), y = Y(s.alt), r = wide ? 25 : 15; svg.append(n('circle', { cx: x, cy: y, r: r * (wide ? 9 : 6), fill: 'url(#g-sun)' }), n('circle', { cx: x, cy: y, r, fill: '#fff', opacity: 0.35 + 0.65 * clear }));
    }
    const dk = Math.min(1, Math.max(0, (s.alt + 8) / 14)), wetNow = M.wet(code), crest = M.css(M.mix([13, 28, 29], wetNow ? [82, 110, 110] : [44, 85, 76], dk)), body = M.css(M.mix([12, 29, 27], [23, 59, 52], dk));
    const g2 = n('linearGradient', { id: 'g-hill', x1: 0, x2: 0, y1: y0 - 14 * k, y2: HH, gradientUnits: 'userSpaceOnUse' }); [[0, crest], [0.24, body], [1, '#0c211e']].forEach(q => g2.append(n('stop', { offset: q[0], 'stop-color': q[1] }))); defs.append(g2);
    if (wetNow) fall(svg, W, y0, M.snow(code));
    svg.append(n('path', { d: spline(P) + 'L' + (W + 20) + ' ' + HH + 'L-20 ' + HH + 'Z', fill: 'url(#g-hill)' }));
  }
  function fall(svg, W, y0, snow) {
    let r = 7; const rnd = () => (r = r * 16807 % 2147483647) / 2147483647, g = n('g', snow ? { fill: '#fff', opacity: 0.8 } : { stroke: '#e4eef0', 'stroke-width': 1.5, 'stroke-linecap': 'round', opacity: 0.38 }); g.style.setProperty('--fall', y0 + 'px');
    for (let i = 0, c = Math.round(W / (snow ? 14 : 16)); i < c; i++) {
      const x = rnd() * (W + 160), y = rnd() * y0, w = n('g', { class: snow ? 'flake' : 'drop' }), l = 14 + rnd() * 20, T = snow ? 11 + rnd() * 9 : 1 + rnd() * 0.7; w.style.animationDuration = T + 's'; w.style.animationDelay = -y / y0 * T + 's';
      if (matchMedia('(prefers-reduced-motion:reduce)').matches) w.setAttribute('transform', 'translate(0 ' + y + ')');
      w.append(snow ? n('circle', { cx: x, cy: 0, r: 1.4 + rnd() * 2 }) : n('line', { x1: x, y1: 0, x2: x - l * 0.32, y2: l })); g.append(w);
    }
    svg.append(g);
  }

  // ── krivulja ──
  const dayWord = t => { const a = M.dayKey(t), b = M.dayKey(now()); return a === b ? 'danes' : a === M.nextKey(b) ? 'jutri' : new Intl.DateTimeFormat('sl-SI', { timeZone: 'Europe/Ljubljana', weekday: 'long' }).format(new Date(t)); };
  const measured = () => S.hourly.map(o => ({ t: o.epoch ? o.epoch * 1000 : Date.parse(o.obsTimeUtc), v: o.metric && o.metric.tempAvg, pr: o.metric })).filter(o => o.v != null && isFinite(o.t));
  let pts = [], cx = null, plot = null;
  function curve() {
    const svg = $('curve'), W = svg.clientWidth, HH = svg.clientHeight, wide = W > 700, t = now(), t0 = wide ? M.midnight(M.dayKey(t)) : t - 3 * H, t1 = t0 + (wide ? 48 : 24) * H; svg.textContent = ''; svg.setAttribute('viewBox', '0 0 ' + W + ' ' + HH);
    const o = measured().filter(p => p.t >= t0 && p.t <= t).map(p => ({ t: p.t, v: p.v })); if (S.obs && S.obsT > t0 && (!o.length || S.obsT > o[o.length - 1].t)) o.push({ t: S.obsT, v: S.obs.metric.temp });
    const f = hrs.filter(p => p.t > t && p.t <= t1); if (!o.length && !f.length) return;
    const all = o.concat(f), mx = Math.max(...all.map(p => p.v)), mn = Math.min(...all.map(p => p.v)), T = 44, B = HH - 56, px = Math.min(9.6, (B - T) / Math.max(1, mx - mn)), mid = (T + B) / 2 + (mx + mn) / 2 * px;
    const X = q => (q - t0) / (t1 - t0) * W, Y = v => mid - v * px; plot = { X, t0, t1, W, HH, Y };
    const tm = M.midnight(M.nextKey(M.dayKey(t))), xm = X(tm); if (tm < t1) { svg.append(n('line', { x1: xm, x2: xm, y1: 8, y2: HH - 24, stroke: '#3b5e56' })); if (W - xm > 50) svg.append(n('text', { x: xm + 10, y: 18, fill: '#a9c2ba', 'font-size': 16 }, 'Jutri')); if (xm > 70) svg.append(n('text', { x: 0, y: 18, fill: '#a9c2ba', 'font-size': 16 }, 'Danes')); }
    f.filter(p => M.isWet(p)).forEach(p => { const w = W / ((t1 - t0) / H), hh = Math.min(44, Math.max(2, p.mm * 14)); svg.append(n('rect', { x: X(p.t - H), y: HH - 26 - hh, width: Math.max(2, w - 2), height: hh, fill: '#8cc4f2', opacity: 0.75 })); });
    const F = o.length ? [o[o.length - 1], ...f] : f;
    if (F.length > 1) svg.append(n('path', { d: spline(F.map(p => [X(p.t), Y(p.v)])), fill: 'none', stroke: '#ff9a63', 'stroke-width': 3.5, 'stroke-linecap': 'round' }));
    if (o.length > 1) svg.append(n('path', { d: spline(o.map(p => [X(p.t), Y(p.v)])), fill: 'none', stroke: '#fff', 'stroke-width': 3.5, 'stroke-linecap': 'round' }));
    if (o.length) { const l = o[o.length - 1]; svg.append(n('circle', { cx: X(l.t), cy: Y(l.v), r: 8, fill: '#ffd25e' })); }
    const step = Math.max(3, Math.ceil(46 / (W / ((t1 - t0) / H)) / 3) * 3);
    for (let q = Math.ceil(t0 / H) * H; q < t1; q += H) {
      const hr = M.hourOf(q); if (hr % step) continue; const x = X(q); if (x < 14 || x > W - 14) continue;
      const near = all.reduce((a, b) => Math.abs(b.t - q) < Math.abs(a.t - q) ? b : a); svg.append(n('text', { x, y: HH - 6, 'text-anchor': 'middle', 'font-size': 15, fill: '#a9c2ba' }, hr));
      if (Math.abs(near.t - q) <= 40 * 6e4 && !(o.length && Math.abs(x - X(o[o.length - 1].t)) < 14)) svg.append(n('text', { x, y: Y(near.v) - 16, 'text-anchor': 'middle', 'font-size': 18, 'font-weight': 600, fill: '#fff' }, num(near.v, 0) + '°'));
    }
    cx = n('line', { y1: 26, y2: HH - 26, stroke: '#fff', opacity: 0 }); svg.append(cx); pts = o.map(p => ({ ...p, m: 1 })).concat(f);
    const fv = f.map(p => p.v); svg.setAttribute('aria-label', 'Temperatura po urah.' + (fv.length ? ' Napoved do ' + dayWord(t1 - H) + ' ' + M.clock(f[f.length - 1].t) + ': od ' + num(Math.min(...fv), 0) + ' do ' + num(Math.max(...fv), 0) + ' °C.' : ''));
  }
  const CAP = 'Temperatura po urah';
  $('curve').addEventListener('pointermove', e => { if (!plot || !pts.length) return; const x = e.clientX - $('curve').getBoundingClientRect().left, t = plot.t0 + x / plot.W * (plot.t1 - plot.t0), p = pts.reduce((a, b) => Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a), px = plot.X(p.t); cx.setAttribute('x1', px); cx.setAttribute('x2', px); cx.setAttribute('opacity', 0.6); const w = dayWord(p.t); $('curve-t').textContent = w[0].toUpperCase() + w.slice(1) + ' ob ' + M.clock(p.t) + ': ' + num(p.v, p.m ? 1 : 0) + NB + '°C' + (p.m ? ', izmerjeno' : p.mm >= 0.1 ? ', ' + num(p.mm, 1) + NB + 'mm' : ''); });
  ['pointerleave', 'pointercancel'].forEach(v => $('curve').addEventListener(v, () => { if (cx) cx.setAttribute('opacity', 0); $('curve-t').textContent = CAP; }));

  // ── številke ──
  const back = ms => { const w = S.obsT - ms; let b = null; S.hourly.forEach(o => { const t = o.epoch ? o.epoch * 1000 : Date.parse(o.obsTimeUtc); if (Math.abs(t - w) < 45 * 6e4 && (!b || Math.abs(t - w) < Math.abs(b.t - w))) b = { t, o }; }); return b && b.o; };
  function numbers() {
    const o = S.obs, m = o && o.metric; if (!m) return; const a = age(), old = a > 20;
    $('temp').textContent = num(m.temp, 1); $('where').textContent = 'Rečica ob Savinji, ' + (old ? 'zadnja meritev ' + (a > 24 * 60 ? 'je starejša od enega dne' : 'ob ' + M.clock(S.obsT)) : 'izmerjeno ob ' + M.clock(S.obsT));
    val('wind', num(m.windSpeed, 1), 'km/h', m.windGust != null ? 'sunki do ' + num(m.windGust, 1) : ''); val('hum', num(o.humidity, 0), '%', m.dewpt != null ? 'rosišče ' + num(m.dewpt, 1) + NB + '°C' : '');
    const y = M.dayKey(M.midnight(M.dayKey(S.obsT)) - 6 * H), yr = S.hourly.filter(q => (q.obsTimeLocal || '').slice(0, 10) === y && q.metric && q.metric.precipTotal != null).map(q => q.metric.precipTotal);
    val('rain', num(m.precipTotal, 1), 'mm', m.precipRate > 0 ? 'zdaj ' + num(m.precipRate, 1) + ' mm/h' : yr.length ? 'včeraj ' + num(Math.max(...yr), 1) + NB + 'mm' : '');
    const r = back(3 * H), rm = r && r.metric, d = rm && rm.pressureMax != null && rm.pressureMin != null ? m.pressure - (rm.pressureMax + rm.pressureMin) / 2 : null;
    val('pres', num(m.pressure, 1), 'hPa', d == null ? '' : Math.abs(d) < 1 ? 'miren zadnje 3 ure' : (d > 0 ? 'raste, +' : 'pada, ') + num(d, 1) + ' v 3 urah');
  }
  function sunText() {
    if (!S.place) return; const t = now(), k = M.dayKey(t), d = M.sunDay(k, S.place), nx = M.sunDay(M.nextKey(k), S.place);
    if (d && t < d.from) val('sun', 'od ' + M.clock(d.from), '', 'takrat pride čez greben'); else if (d && t < d.to) val('sun', 'do ' + M.clock(d.to), '', 'potem ga skrije greben'); else if (nx) val('sun', 'od ' + M.clock(nx.from), '', 'jutri čez greben');
  }
  function say() { if (hrs.length) $('say').textContent = M.sentence(hrs, S.mtr, now(), S.obs && age() < 30 ? S.obs.metric.precipRate : 0, S.obs && S.obs.metric.temp); }

  // ── vredno vedeti ──
  const LV = { yellow: 'rumeno opozorilo', orange: 'oranžno opozorilo', red: 'rdeče opozorilo' };
  function know() {
    const L = [], add = (title, text, src, href) => L.push([title, text, src, href]), v = S.near && S.near.vasi && S.near.vasi[0];
    if (v && S.near.starost_min <= 25) { if (v.toca && !(v.zdaj >= 12)) add('Možna toča', 'Radar kaže močno jedro na poti proti Rečici, čez približno ' + v.jedro + ' minut.', 'radar ARSO', '/nevihte/'); else if (v.nevihta != null && !(v.zdaj >= 10)) add('Nevihta', 'Čez približno ' + v.nevihta + ' minut lahko doseže Rečico.', 'radar ARSO', '/nevihte/'); else if (v.dez != null && !(v.zdaj >= 6)) add('Dež se bliža', 'Rečico lahko doseže čez približno ' + v.dez + ' minut.', 'radar ARSO', '/radar-3d/'); }
    const by = {}; (S.warn && S.warn.alerts || []).forEach(a => { if (!LV[a.level] || (a.validEnd && Date.parse(a.validEnd) < now())) return; const k = String(a.text).split('·')[0].trim(); (by[k] = by[k] || []).push(a); });
    Object.keys(by).forEach(k => { const a = by[k][0], d = String(a.desc || '').trim(); add(k, 'ARSO: ' + String(a.timeStr || '').replace(/(\d\d):(\d\d)/g, '$1.$2') + '.' + (d && d.toLowerCase() !== k.toLowerCase() ? ' ' + d : ''), LV[a.level], '/nevihte/'); });
    const c = S.pass && S.pass.postaje && S.pass.postaje.crnivec, ct = c && Date.parse(c.ts);
    if (c && c.temp_c != null && now() - ct < 3 * H) add('Črnivec', num(c.temp_c, 1) + NB + '°C na prelazu' + (c.sunki_kmh != null ? ', sunki do ' + num(c.sunki_kmh, 0) + NB + 'km/h' : '') + '. ' + (c.padavine_danes_mm > 0 ? 'Danes je padlo ' + num(c.padavine_danes_mm, 1) + NB + 'mm.' : 'Danes brez padavin.'), 'DRSI, ' + M.clock(ct), '/crnivec/');
    const b = S.obs && age() < 90 && back(24 * H); if (b) { const d = S.obs.metric.temp - b.metric.tempAvg; if (Math.abs(d) >= 2) add((d > 0 ? 'Topleje' : 'Hladneje') + ' kot včeraj', 'Za ' + num(Math.abs(d), 0) + NB + '°C ob istem času. Včeraj je bilo ' + num(b.metric.tempAvg, 1) + NB + '°C.', 'naša postaja', '/podatki/'); }
    const ul = $('know'); if (!L.length) { ul.replaceChildren(h('li', 'wait', S.warn ? 'Ta čas ni opozoril in nič posebnega.' : 'Opozoril ni bilo mogoče prebrati.')); return; }
    ul.replaceChildren(...L.slice(0, 5).map(r => { const lv = Object.keys(LV).find(k => LV[k] === r[2]), li = h('li', lv ? 'warn ' + lv : ''), B = h('b'), a = h('a', '', r[0]); a.href = r[3]; B.append(a); li.append(B, h('span', '', r[1]), h('i', '', r[2])); return li; }));
    if (!S.warn && S.warnTried) ul.append(h('li', 'wait', 'Opozoril ARSO ni bilo mogoče prebrati.'));
  }

  // skupno stanje za kartice.js (kartice pod prizorom)
  const X = window.DolinaApp = { S, M, n, h, num, NB, H, API, jget, spline, back, age, dayWord, measured, hrs: () => hrs, draw: null };
  function draw() { rebuild(); numbers(); sunText(); say(); scene(); curve(); know(); if (X.draw) X.draw(); }
  const quiet = p => p.catch(() => null);
  let lastTry = 0;
  async function loadObs() {
    lastTry = now(); const d = await quiet(jget(API + '/current')), o = d && d.observations && d.observations[0];
    if (o && o.metric && o.metric.temp != null) { S.obs = o; S.obsT = o.epoch ? o.epoch * 1000 : Date.parse(o.obsTimeUtc); } else if (!S.obs) $('where').textContent = 'Rečica ob Savinji, meritve trenutno ni';
    draw();
  }
  async function loadSlow() {
    const later = (u, f) => quiet(jget(u, 15000)).then(d => { f(d); draw(); });
    await Promise.all([
      later(API + '/hourly', d => { if (d && d.observations) S.hourly = d.observations; }), later(API + '/napoved-om', d => { if (d && d.hourly) S.om = d; }),
      later('/napoved-modela-live.json', d => { if (d && d.days) S.mtr = d.days; }), later(API + '/arso-warning', d => { S.warnTried = 1; if (d && Array.isArray(d.alerts)) S.warn = d; }),
      later(API + '/nowcast?vas=recica', d => { S.near = d; }), later(API + '/crnivec-drsi', d => { if (d) S.pass = d; }),
      later(API + '/varpolje-current', d => { if (d && d.current) S.varp = d; }), later(API + '/arso-water', d => { if (d && d.stations) S.water = d.stations.map(x => x.properties || {}); const s = (d && d.stations || []).map(x => x.properties || {}).find(x => x.merilno_mesto === 'Nazarje' && x.reka === 'Savinja'); if (s) val('river', num(s.pretok, s.pretok < 100 ? 1 : 0), 'm³/s', /običajni|^$/.test(s.znacilni || '') ? 'v Nazarjah, ' + s.vodostaj + NB + 'cm' : s.znacilni + ', ' + s.vodostaj + NB + 'cm'); else if ($('river').textContent === '–') $('river-s').textContent = 'ni podatka'; }),
    ]);
    S.done = 1; draw();
  }
  quiet(jget('/data/horizons.json')).then(d => { S.place = d && d.places.find(p => p.id === 'recica') || null; draw(); });
  quiet(jget('/blog.json')).then(d => { const k = M.dayKey(now()), L = (d || []).filter(p => p.date <= k).sort((a, b) => a.date < b.date ? 1 : -1).slice(0, 3); $('posts').replaceChildren(...(L.length ? L.map(p => { const a = h('a', 'post'); a.href = p.url; const [, m, q] = p.date.split('-').map(Number); a.append(h('strong', '', p.title.replace(/(\d) (°C|h|min|mm|cm|km\/h)(?![a-zčšž])/g, '$1' + NB + '$2').replace(/ –(?=\d)/g, ' −')), h('span', '', q + '. ' + ['januar', 'februar', 'marec', 'april', 'maj', 'junij', 'julij', 'avgust', 'september', 'oktober', 'november', 'december'][m - 1])); return a; }) : [h('p', '', 'Zapisov ni bilo mogoče prebrati.')])); });
  loadObs(); loadSlow();
  setInterval(() => { if (document.hidden) return; loadObs(); }, 6e4); setInterval(() => { if (!document.hidden) loadSlow(); }, 6e5);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && now() - lastTry > 6e4) { loadObs(); loadSlow(); } });
  let w0 = innerWidth, rz; addEventListener('resize', () => { if (innerWidth === w0) return; w0 = innerWidth; clearTimeout(rz); rz = setTimeout(() => { scene(); curve(); if (X.draw) X.draw(); }, 120); });
  if (document.fonts) document.fonts.ready.then(() => { scene(); curve(); });
  document.querySelectorAll('[data-sky]').forEach(b => b.addEventListener('click', () => { S.sky = b.dataset.sky; document.querySelectorAll('[data-sky]').forEach(x => x.setAttribute('aria-pressed', String(x === b))); scene(); scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); }));

  // ── vse strani ──
  const ALL = [
    ['Dež in nevihte', ['Nevihte in opozorila', '/nevihte/'], ['Radar v 3D', '/radar-3d/'], ['Toča', '/toca/'], ['Padavine v dolini', '/padavine/'], ['Karta padavin', '/padavine-karta/']],
    ['Napoved', ['Napoved za Rečico', '/vreme-recica-ob-savinji/'], ['Model MTR', '/mtr/'], ['Primerjava modelov', '/primerjava-modelov/'], ['Kako točne so napovedi', '/tocnost-napovedi/'], ['WeatherNext', '/weathernext/'], ['Vreme nad Evropo', '/sinopticna/']],
    ['Zima', ['MeteoZima', '/zima/'], ['Meja sneženja', '/zima/meja-snezenja/'], ['Poledica', '/zima/poledica/'], ['Snežna odeja', '/zima/snezna-odeja/'], ['Snegofili, sneg v Alpah', '/snegofili/']],
    ['Ceste in voda', ['Črnivec', '/crnivec/'], ['Prevoznost prelazov', '/zima/prevoznost-prelazov/'], ['Vodostaj Savinje', '/vodostaj-savinje/']],
    ['Kraji', ['Mozirje', '/vreme-mozirje/'], ['Nazarje', '/vreme-nazarje/'], ['Ljubno ob Savinji', '/vreme-ljubno-ob-savinji/'], ['Luče', '/vreme-luce/'], ['Solčava', '/vreme-solcava/'], ['Gornji Grad', '/vreme-gornji-grad/'], ['Logarska dolina', '/vreme-logarska-dolina/'], ['Vreme v gorah', '/vreme-v-gorah/']],
    ['Sonce in dolina', ['Sonce v dolini', '/sonce-v-dolini/'], ['Jutro v dolini', '/jutro-v-dolini/'], ['Nebo nocoj', '/nebo-nocoj/'], ['Dolina v tednu', '/dolina-v-tednu/']],
    ['Gobe in vrt', ['Gobarska napoved', '/gobarska-napoved/'], ['Vreme za vrtnarje', '/vreme-za-vrtnarje/'], ['Opozorilo pred pozebo', '/opozorilo-pred-pozebo/'], ['Agrometeo', '/agrometeo/']],
    ['Dom in prosti čas', ['Sušenje perila', '/susenje-perila/'], ['Sončna elektrarna', '/sonce-elektrarna/'], ['Kolesarji', '/vreme-za-kolesarje/'], ['Vreme za prireditev', '/vreme-za-prireditev/']],
    ['Zdravje', ['Migrena', '/migrena/'], ['Astma', '/astma/'], ['Sklepi', '/sklepi/'], ['Kakovost zraka', '/kakovost-zraka/']],
    ['Arhiv in postaja', ['Podatki', '/podatki/'], ['Rekordi', '/rekord/'], ['Trendi', '/trendi/'], ['Podnebje', '/klima/'], ['Vreme na rojstni dan', '/rojstnodnevno-vreme/'], ['O postaji', '/o-postaji.html']],
  ];
  const fold = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''), dlg = $('all');
  ALL.forEach(([t, ...L]) => { const s = h('section', 'topic'); s.append(h('h3', '', t)); L.forEach(([x, u]) => { const a = h('a', '', x); a.href = u; a.dataset.k = fold(t + ' ' + x); s.append(a); }); $('topics').append(s); });
  $('q').addEventListener('input', () => { const q = fold($('q').value.trim()); let any = 0; document.querySelectorAll('.topic').forEach(s => { let c = 0; s.querySelectorAll('a').forEach(a => { a.hidden = !a.dataset.k.includes(q); a.style.display = a.hidden ? 'none' : ''; c += !a.hidden; }); s.hidden = !c; any += c; }); $('none').hidden = any > 0; });
  document.querySelectorAll('[data-open-all]').forEach(b => b.addEventListener('click', () => { dlg.showModal(); if (matchMedia('(hover:hover)').matches) $('q').focus(); }));
  $('all-x').addEventListener('click', () => dlg.close()); dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
})();
