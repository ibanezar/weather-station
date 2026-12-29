/* Hod sonca nad grebeni za glavo naslovnice (28. 12. 2026). Vir za urejanje; `npm run minify` ga skrajša in vpiše v index.html
   med HOD-SONCA:START/END (prvi izris brez dodatne zahteve). Lega sonca in lune je izračunana, obzorje je iz DEM
   (data/horizons.json), planine iz hod-sonca/razgled.webp (tools/build_razgled.py). Oblaki, zvezde in barve so risba.
   Izračun sonca in pravilo »sonce je vidno« sta ista kot v tools/sonce_horizont.py: preverja tools/test_hod_sonca.mjs. */
(function (g) {
  'use strict';
  const LAT = 46.325779, LON = 14.921137, TZ = 'Europe/Ljubljana', H = 36e5, R = Math.PI / 180, LIMB = 0.833;
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, f) => a.map((x, i) => x + (b[i] - x) * f), hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const css = (c, a) => 'rgb(' + c.map(Math.round).join(' ') + (a == null ? '' : ' / ' + a) + ')', step = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

  // ── čas in telesa ──
  const parts = t => Object.fromEntries(new Intl.DateTimeFormat('sv-SE', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t)).map(p => [p.type, p.value]));
  const dayKey = t => { const p = parts(t); return p.year + '-' + p.month + '-' + p.day; };
  const clock = t => { const p = parts(t); return +p.hour + '.' + p.minute; };
  const midnight = key => { for (const o of ['+01:00', '+02:00']) { const t = Date.parse(key + 'T00:00:00' + o), p = parts(t); if (p.hour === '00' && dayKey(t) === key) return t; } return Date.parse(key + 'T00:00:00+01:00'); };
  function horizontal(d, ra, de, lat, lon) {   // rektascenzija in deklinacija (rad) → azimut in višina (°)
    const ha = ((18.697374558 + 24.06570982441908 * d) * 15 + lon) * R - ra, la = lat * R;
    const alt = Math.asin(Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(ha));
    return { az: (Math.atan2(-Math.sin(ha), Math.tan(de) * Math.cos(la) - Math.sin(la) * Math.cos(ha)) / R + 360) % 360, alt: alt / R };
  }
  const days = t => t / 864e5 + 2440587.5 - 2451545;
  const sunLon = d => { const a = (357.529 + 0.98560028 * d) * R; return (280.459 + 0.98564736 * d + 1.915 * Math.sin(a) + 0.02 * Math.sin(2 * a)) * R; };
  const eq = (L, B, e) => [Math.atan2(Math.sin(L) * Math.cos(e) - Math.tan(B) * Math.sin(e), Math.cos(L)), Math.asin(Math.sin(B) * Math.cos(e) + Math.cos(B) * Math.sin(e) * Math.sin(L))];
  function sun(t, lat = LAT, lon = LON) { const d = days(t), e = (23.439 - 36e-8 * d) * R, q = eq(sunLon(d), 0, e); return horizontal(d, q[0], q[1], lat, lon); }
  // luna: skrajšana vrsta (napaka ~0,3°), dovolj za risbo; `faza` 0 = mlaj, 0,5 = polna
  function moon(t) {
    const d = days(t), e = (23.439 - 36e-8 * d) * R, M = (134.963 + 13.064993 * d) * R, F = (93.272 + 13.22935 * d) * R, D = (297.85 + 12.190749 * d) * R, S = (357.529 + 0.98560028 * d) * R;
    const L = (218.316 + 13.176396 * d + 6.289 * Math.sin(M) + 1.274 * Math.sin(2 * D - M) + 0.658 * Math.sin(2 * D) + 0.214 * Math.sin(2 * M) - 0.186 * Math.sin(S)) * R, B = 5.128 * Math.sin(F) * R, q = eq(L, B, e);
    const f = ((L - sunLon(d)) / (2 * Math.PI) % 1 + 1) % 1; return Object.assign(horizontal(d, q[0], q[1], LAT, LON), { faza: f });
  }
  function at(a, az) { const n = a.length, x = ((az % 360 + 360) % 360) * n / 360, i = Math.floor(x), f = x - i; return a[i % n] * (1 - f) + a[(i + 1) % n] * f; }
  const visible = (s, hz) => s.alt + LIMB > Math.max(at(hz, s.az), 0);
  function sunDay(key, hz) { const t0 = midnight(key), t1 = midnight(dayKey(t0 + 26 * H)); let a = null, b = null; for (let t = t0; t < t1; t += 6e4) if (visible(sun(t), hz)) { if (a == null) a = t; b = t; } return a == null ? null : { from: a, to: b + 6e4 }; }

  // ── vreme iz ikone na kartici: ista odločitev kot ikona, zato se nebo in ikona ne moreta razhajati ──
  function weather(icon) {
    const s = icon || '', w = { cover: 0.45, rain: false, snow: false, fog: false };
    w.snow = /snow/.test(s); w.rain = !w.snow && /rain|drizzle|sleet|hail|thunder/.test(s); w.fog = /fog/.test(s);
    w.cover = /clear/.test(s) ? 0 : /partly/.test(s) ? 0.42 : /^fog/.test(s) ? 0.3 : /overcast|cloudy|rain|snow|drizzle|sleet|thunder/.test(s) ? 0.88 : 0.45; if (w.rain || w.snow) w.cover = Math.max(w.cover, 0.75);
    return w;
  }

  // ── nebo ──
  const lum = c => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // višina sonca: zgoraj, sredina, ob obzorju
  const SKY = [[-16, '#070f1c', '#0d1a2b', '#17283a'], [-8, '#142a47', '#2c4664', '#6b7288'], [-2, '#23406a', '#5a6d92', '#eda878'], [4, '#1f4f80', '#5583a6', '#f7cf98'], [14, '#1a5fa3', '#3f86bd', '#d3e6ea'], [50, '#1a66b0', '#3f8ecb', '#d3e8f0']].map(s => [s[0], ...s.slice(1).map(hex)]);
  const INK = hex('#0d231f'), WHITE = [255, 255, 255];
  function skyColors(alt, w) {
    let i = 0; while (i < SKY.length - 2 && alt > SKY[i + 1][0]) i++;
    const f = clamp((alt - SKY[i][0]) / (SKY[i + 1][0] - SKY[i][0]), 0, 1), day = clamp((alt + 8) / 16, 0, 1), k = Math.max(w.fog ? 0.45 : 0, w.cover * w.cover);
    const grey = [['#0e151d', w.rain ? '#50667a' : '#8ea6b8'], ['#151f29', w.rain ? '#7b8f9d' : '#b9c8d0'], ['#1f2b35', w.rain ? '#a3b1b5' : '#dbe1de']].map(q => mix(hex(q[0]), hex(q[1]), day));
    let c = [1, 2, 3].map(n => mix(mix(SKY[i][n], SKY[i + 1][n], f), grey[n - 1], k));
    // besedilo leži na zgornjih dveh tretjinah: izberi boljšo barvo besedila, nato nebo premakni do kontrasta 5 : 1
    const worst = ink => Math.min(contrast(ink, c[0]), contrast(ink, c[1])), ink = worst(INK) >= worst(WHITE) ? INK : WHITE, to = ink === INK ? WHITE : [0, 0, 0];
    for (let n = 0; n < 40 && worst(ink) < 5; n++) c = c.map((x, j) => j < 2 ? mix(x, to, 0.04) : x);
    c[2] = mix(c[2], [74, 98, 128], 0.5 * clamp(1 - day * 2.5, 0, 1));   // ponoči je nebo ob grebenu malo svetlejše, da se planine ločijo
    return { c, ink, dark: ink === INK, day };
  }
  // barva neba na višini f (0 = vrh strani, 1 = greben); napisi in črte na njem se odločajo vsak zase, ker je nebo ob grebenu svetlo tudi, kadar je besedilo zgoraj belo
  const SREDA = 0.78, skyAt = (C, f) => f < SREDA ? mix(C.c[0], C.c[1], clamp(f, 0, 1) / SREDA) : mix(C.c[1], C.c[2], clamp((f - SREDA) / (1 - SREDA), 0, 1));
  const DARK = hex('#071512'), inkOn = q => contrast(WHITE, q) >= contrast(DARK, q) ? WHITE : DARK;
  // rob sonca in prehojena pot: na temnem nebu topla bela, na svetlem medeno zlata, potemnjena do 3,2 : 1 (Filip: »sonce je slabo kontrastno«; test_hod_sonca.mjs)
  const HONEY = hex('#86602f'), UMBER = hex('#4f3716'), CREAM = hex('#fffaf0'), sunEdge = q => {
    if (contrast(CREAM, q) >= 3.2) return CREAM; let e = HONEY; for (let n = 0; n < 30 && contrast(e, q) < 3.2; n++) e = mix(e, UMBER, 0.12); return contrast(e, q) > contrast(CREAM, q) ? e : CREAM;
  };
  // stisnjena višina: nizko sonce in grebeni ostanejo v pravem razmerju, poletno opoldne pa ne splošči planin
  const lift = e => e > 0 ? 40 * Math.log(1 + e / 40) : e, unlift = y => y > 0 ? 40 * (Math.exp(y / 40) - 1) : y;

  const api = g.HodSonca = { sun, moon, visible, sunDay, weather, skyColors, skyAt, inkOn, sunEdge, contrast, lift, unlift, dayKey, clock, midnight, at };
  if (typeof document === 'undefined') return;

  // ── izris ──
  const NS = 'http://www.w3.org/2000/svg', $ = id => document.getElementById(id), root = document.documentElement, data = g.HOD_PODATKI || { g: [0], h: [0] }, HZ = data.h.map(v => v / 10);
  const RIDGE = []; data.g.reduce((s, v) => { RIDGE.push((s + v) / 100); return s + v; }, 0);
  const el = (t, a, x) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (x != null) e.textContent = x; return e; };
  const box = $('nebo'); if (!box || !RIDGE.length) return;
  const [skyC, sunS, hillC, land, fall, txt] = box.children, rnd = r => () => (r = r * 16807 % 2147483647) / 2147483647;
  let img = null, geo = null, last = '', nocK = '', samples = null, sig = '';
  const iconName = () => { const i = document.querySelector('#hero-icon img'); return i ? (i.getAttribute('src') || '').split('/').pop().replace('.svg', '') : ''; };
  let igra = null;   // predvajanje dneva: { h: zamik v urah, zvezno, c: oblačnost, ki se mehko preliva }
  const shift = () => { if (igra) return igra.h; const s = $('fc-slider'), v = s ? +s.value || 0 : 0, n = Date.now(); return v ? ((v > 0 && +s.dataset.t0 ? +s.dataset.t0 + (v - 1) * H : Math.round((n + v * H) / H) * H) - n) / H : 0; };   // graf »Danes« premika tudi sonce
  const active = () => { const p = $('tab-current'); return !p || p.classList.contains('active'); };

  function state() {
    const t = Date.now() + shift() * H, s = sun(t), w = weather(iconName()); if (igra) w.cover = igra.c += (w.cover - igra.c) * 0.25; const C = skyColors(s.alt, w), m = +dayKey(t).slice(5, 7);
    return { t, s, w, C, m, snow: w.snow || !!($('hero-snow') && !$('hero-snow').hidden) };
  }
  function colors(S) {
    const C = S.C, st = root.style, set = (k, v) => { if (st.getPropertyValue('--nb-' + k) !== v) st.setProperty('--nb-' + k, v); };   // vsak zapis na koren preračuna slog cele strani
    if (!root.dataset.nebo) root.dataset.nebo = '1'; set('ink', css(C.ink)); set('senca', C.dark ? 'transparent' : css(C.c[0], 0.6)); set('pill', C.dark ? 'rgb(255 255 255 / .62)' : 'rgb(8 18 28 / .5)'); if (!igra) set('sky', 'linear-gradient(' + css(C.c[0]) + ',' + css(C.c[1]) + ' ' + SREDA * 100 + '%,' + css(C.c[2]) + ')');
  }

  function measure() {
    const top = document.querySelector('.hero-top'); if (!top) return null;
    const r = top.getBoundingClientRect(), Y = window.scrollY, W = root.clientWidth, wide = W >= 760, b = r.bottom + Y;
    const rects = [...top.querySelectorAll('#temp-val,.temp-unit-sup,.hero-chips>*,.nb-say,.hero-icon,.condition-badge')].map(e => e.getBoundingClientRect()).filter(q => q.width).map(q => [q.left - 10, q.top + Y - 8, q.right + 10, q.bottom + Y + 6]);
    const c = v => Math.round(v);   // cele pike: drsenje premakne zaokroževanje in po nepotrebnem sproži novo risanje
    return { W, wide, top: c(r.top + Y), y0: c(b) - (wide ? 62 : 50), HH: c(b) + (wide ? 620 : 460), rects: rects.map(q => q.map(c)) };
  }
  const hits = (G, x, y, p = 0) => G.rects.some(q => x > q[0] - p && x < q[2] + p && y > q[1] - p && y < q[3] + p);

  function clouds(G, S) {
    const w = S.w; if (w.cover < 0.05) return null;
    const cw = 300, ch = 110, c = document.createElement('canvas'), x = c.getContext('2d'), r = rnd(9), N = 64, no = Array.from({ length: N * N }, r), im = x.createImageData(cw, ch); c.width = cw; c.height = ch;
    const smooth = f => f * f * (3 - 2 * f), v = (a, b) => { const i = Math.floor(a), j = Math.floor(b), p = smooth(a - i), q = smooth(b - j), n = (k, l) => no[((l % N + N) % N) * N + (k % N + N) % N]; return (n(i, j) * (1 - p) + n(i + 1, j) * p) * (1 - q) + (n(i, j + 1) * (1 - p) + n(i + 1, j + 1) * p) * q; };
    const out = x.createImageData(cw, ch), lit = mix(S.C.c[1], S.s.alt < 8 ? [255, 214, 176] : [255, 255, 255], (S.C.dark ? 0.15 : 0.08) + (S.C.dark ? 0.75 : 0.42) * S.C.day * (1 - 0.55 * w.cover)), sh = mix(S.C.c[0], S.w.rain ? [70, 84, 98] : [150, 166, 180], 0.35 * S.C.day), th = 0.74 - 0.42 * w.cover, asp = G.W / G.y0;
    for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) {
      const h = 1.12 - j / ch, z = 1.5 / (h + 0.12), u = (i / cw - 0.5) * asp * z * 1.35 + 7, q = z * 2.1; let a = 0, b = 0.5, m = 1.6;   // oblačni strop v perspektivi
      for (let o = 0; o < 5; o++) { a += b * v(u * m + o * 9, q * m * 1.35 + o * 5); b *= 0.52; m *= 2.05; }
      const d = step(th, th + 0.3, a), k = (j * cw + i) * 4, f = step(th + 0.08, th + 0.42, a), col = mix(lit, sh, f * (0.35 + 0.5 * w.cover)); out.data[k] = col[0]; out.data[k + 1] = col[1]; out.data[k + 2] = col[2]; out.data[k + 3] = 255 * d * (S.C.day > 0.3 ? 0.62 : 0.4) * step(0, 0.16, h - 0.1);
    }
    x.putImageData(out, 0, 0); return c;
  }

  // naravna svetloba (29. 12. 2026): sij je toplejši in temnejši od ploskve, sicer se belo sonce v njem izgubi
  const zar = (c, x, y, r, st, a) => { const q = c.createRadialGradient(x, y, 0, x, y, r); st.forEach(k => q.addColorStop(k[0], css(k[1], k[2] * a))); c.save(); c.globalCompositeOperation = 'screen'; c.fillStyle = q; c.fillRect(x - r, y - r, 2 * r, 2 * r); c.restore(); };
  const sij = S => { const a = (1 - 0.8 * S.w.cover * S.w.cover - (S.w.fog ? 0.35 : 0)) * step(-3, 1, S.s.alt), lo = step(14, 0, S.s.alt); return a > 0.01 && { a, lo, w1: mix([255, 236, 196], [255, 176, 100], lo), w2: mix([255, 226, 170], [255, 160, 90], lo) }; };

  function sky(G, S, X, Y) {
    skyC.width = G.W; skyC.height = Math.ceil(G.y0 + 24); const C = S.C.c, s = S.s, y0 = G.y0, W = G.wide, obl = clouds(G, S), sj = sij(S), sx = X(s.az), sy = Y(s.alt);
    const slikaj = (c, zvezde) => {
      let q = c.createLinearGradient(0, 0, 0, y0); q.addColorStop(0, css(C[0])); q.addColorStop(SREDA, css(C[1])); q.addColorStop(1, css(C[2])); c.fillStyle = q; c.fillRect(0, 0, G.W, y0 + 24);
      if (zvezde && s.alt < -5) { const r = rnd(77), a = clamp((-5 - s.alt) / 8, 0, 1) * (1 - S.w.cover * 0.85) * (S.w.fog ? 0.4 : 1); for (let i = 0, n = G.W * y0 / 5200; i < n; i++) { const x = r() * G.W, y = r() ** 1.25 * y0, m = r(); if (hits(G, x, y)) continue; c.fillStyle = css(m > 0.8 ? [255, 226, 196] : [226, 238, 255], a * (0.2 + 0.75 * r() ** 2)); c.beginPath(); c.arc(x, y, 0.45 + 1.15 * m ** 5, 0, 7); c.fill(); } }
      // sij ob soncu: širok ob obzorju, ožji okoli ploskve
      if (s.alt > -9) {
        const low = step(16, -2, s.alt), cl = (1 - 0.7 * S.w.cover) * (S.C.dark ? 1 : 0.6), warm = mix([255, 246, 214], [255, 170, 104], low), up = step(-9, 0, s.alt), rad = (W ? 0.42 : 0.75) * G.W;
        c.save(); c.translate(sx, Math.min(sy, y0)); c.scale(1, 0.62); q = c.createRadialGradient(0, 0, 0, 0, 0, rad); [[0, 0.75], [0.12, 0.42], [0.4, 0.14], [1, 0]].forEach(k => q.addColorStop(k[0], css(warm, k[1] * cl * up))); c.fillStyle = q; c.fillRect(-rad, -rad * 1.7, 2 * rad, 3.4 * rad); c.restore();
      }
      if (obl) { c.imageSmoothingQuality = 'high'; c.drawImage(obl, 0, 0, G.W, y0); }
      if (sj) { zar(c, sx, sy, W ? 560 : 270, [[0, sj.w2, 0.5], [0.14, sj.w2, 0.27], [0.36, sj.w2, 0.09], [0.7, sj.w2, 0.02], [1, sj.w2, 0]], sj.a); zar(c, sx, sy, W ? 118 : 60, [[0, [255, 236, 176], 0.95], [0.3, [255, 230, 164], 0.62], [0.62, [255, 222, 150], 0.2], [1, sj.w2, 0]], sj.a); }
    };
    slikaj(skyC.getContext('2d'), true);
    // isto nebo še v malem: ure in vrhovi iz njega preberejo barvo ozadja (branje velikega platna stane ~60 ms pri CPU 4×)
    const w = 96, h = 64, m = document.createElement('canvas'); m.width = w; m.height = h; const x = m.getContext('2d', { willReadFrequently: true }); x.scale(w / G.W, h / y0); slikaj(x, false); const p = x.getImageData(0, 0, w, h).data;
    return (a, b) => { const k = (clamp(Math.floor(b / y0 * h), 0, h - 1) * w + clamp(Math.floor(a / G.W * w), 0, w - 1)) * 4; return [p[k], p[k + 1], p[k + 2]]; };
  }

  function track(G, S, X, Y, sd, d0, vz) {
    sunS.textContent = txt.textContent = ''; [sunS, txt].forEach(v => { v.setAttribute('width', G.W); v.setAttribute('height', G.HH); });
    const s = S.s, defs = el('defs'), up = s.alt > -1, pts = []; sunS.append(defs);
    for (let m = 0; m <= 1440; m += 4) { const q = sun(d0 + m * 6e4); if (q.alt > -1) pts.push([X(q.az), Y(q.alt), d0 + m * 6e4]); }
    const na = y => skyAt(S.C, y / G.y0), inkY = (x, y) => css(inkOn(vz(x, y))), W = G.wide, ys = pts.map(p => p[1]), yt = Math.min(...ys, G.y0 - 1);
    // črta teče od temnega vrha do svetlega obzorja, zato se njena barva menja po višini
    const crta = (id, fn) => { const q = el('linearGradient', { id, gradientUnits: 'userSpaceOnUse', x1: 0, x2: 0, y1: yt, y2: G.y0 }); for (let i = 0; i <= 16; i++) { const v = fn(yt + (G.y0 - yt) * i / 16); q.append(el('stop', { offset: i / 16, 'stop-color': css(v[0]), 'stop-opacity': v[1] })); } defs.append(q); return 'url(#' + id + ')'; };
    const seg = (a, attr) => { let d = '', on = false; a.forEach(p => { if (hits(G, p[0], p[1])) { on = false; return; } d += (on ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); on = true; }); if (d) sunS.append(el('path', Object.assign({ d, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, attr))); };
    const sx = X(s.az), sy = Y(s.alt), done = pts.filter(p => p[2] <= S.t), rest = pts.filter(p => p[2] >= S.t); if (up) done.push([sx, sy, S.t]);
    if (pts.length) { seg(up ? rest : pts, { stroke: crta('nb-r', y => [inkOn(na(y)), up ? 0.5 : 0.4]), 'stroke-width': W ? 1.5 : 1.4 }); if (up && done.length > 1) seg(done, { stroke: crta('nb-p', y => [sunEdge(na(y)), 0.9]), 'stroke-width': W ? 2.2 : 1.9 }); }
    const font = { 'font-family': "Inter,'Inter Fallback',sans-serif", 'font-size': G.wide ? 13 : 12, 'font-weight': 600, 'text-anchor': 'middle', 'font-variant-numeric': 'tabular-nums' }, hrs = sd ? (sd.to - sd.from) / H : 0, every = G.wide ? (hrs > 9 ? 2 : 1) : hrs > 9 ? 4 : 2;
    const ure = [];
    if (sd) for (let h = 0; h < 24; h += every) {
      const q = sun(d0 + h * H), x = X(q.az), y = Y(q.alt); if (!visible(q, HZ) || Y(at(RIDGE, q.az)) - y < 30 || hits(G, x, y, 6) || hits(G, x, y + 20, 8) || (up && Math.hypot(x - sx, y - sy) < (G.wide ? 46 : 34))) continue;
      const q1 = sun(d0 + h * H + 3e5), dx = X(q1.az) - x, dy = Y(q1.alt) - y, n = Math.hypot(dx, dy) || 1, nx = -dy / n * 4, ny = dx / n * 4;
      ure.push([x, y]); sunS.append(el('path', { d: `M${(x - nx).toFixed(1)} ${(y - ny).toFixed(1)}L${(x + nx).toFixed(1)} ${(y + ny).toFixed(1)}`, stroke: inkY(x, y + 17), 'stroke-width': 1.6, 'stroke-linecap': 'round', opacity: up ? 0.9 : 0.6 }), el('text', Object.assign({ x, y: y + 21, fill: inkY(x, y + 17) }, font), h));
    }
    if (up) {
      const r = W ? 20 : 13, lo = step(14, 0, s.alt), a = 0.35 + 0.65 * (1 - 0.8 * S.w.cover * S.w.cover), rob = step(2.4, 1.5, contrast(CREAM, na(sy))), halo = el('radialGradient', { id: 'nb-h' }), disc = el('radialGradient', { id: 'nb-d' });
      [[0, 0.85], [0.46, 0.8], [0.62, 0.42], [0.8, 0.13], [1, 0]].forEach(k => halo.append(el('stop', { offset: k[0], 'stop-color': css(mix([255, 218, 124], [255, 170, 90], lo)), 'stop-opacity': k[1] * a })));
      [[0, '#ffffff'], [0.8, css(mix([255, 254, 246], [255, 244, 216], lo))], [1, css(mix([255, 249, 226], [255, 226, 170], lo))]].forEach(k => disc.append(el('stop', { offset: k[0], 'stop-color': k[1] }))); defs.append(halo, disc);
      sunS.append(el('circle', { cx: sx, cy: sy, r: r * 2.2, fill: 'url(#nb-h)', class: 'nb-halo' }), el('circle', Object.assign({ cx: sx, cy: sy, r, fill: 'url(#nb-d)' }, rob ? { stroke: css(HONEY), 'stroke-width': 1.2, 'stroke-opacity': 0.75 * rob } : {})));
    } else luna(G, S, X, Y, defs);
    // vrhovi, ki se s postaje res vidijo; ime odpade, kjer bi prekrilo besedilo, sončno pot ali sosednje ime
    const used = []; (data.v || []).forEach(([name, m, az]) => {
      const x = X(az), y = Y(at(RIDGE, az)), label = name + ' ' + m + ' m', half = label.length * 3.1 + 6, b = [x - half, y - 32, x + half, y - 8], over = (px, py) => px > b[0] - 6 && px < b[2] + 6 && py > b[1] - 8 && py < b[3] + 8;
      if (b[0] < 6 || b[2] > G.W - 6 || pts.some(p => over(p[0], p[1])) || ure.some(p => b[0] < p[0] + 12 && b[2] > p[0] - 12 && b[1] < p[1] + 23 && b[3] > p[1]) || (up && over(clamp(sx, b[0], b[2]), sy) && Math.abs(sx - x) < half + 30) || used.some(u => b[0] < u[2] + 10 && b[2] > u[0] - 10) || G.rects.some(q => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1])) return;
      used.push(b); sunS.append(el('path', { d: 'M' + x.toFixed(1) + ' ' + (y - 1).toFixed(1) + 'v-9', stroke: inkY(x, y - 5), 'stroke-width': 1, opacity: 0.7 }), el('text', Object.assign({}, font, { x, y: y - 15, fill: inkY(x, y - 19), 'font-size': 12, 'font-weight': 500 }), label));
    });
    if (sd) [[sd.from, 'prvo sonce '], [sd.to, 'zadnje sonce ']].forEach(q => { const x = clamp(X(sun(q[0]).az), G.wide ? 72 : 42, G.W - (G.wide ? 72 : 46)), t = el('text', Object.assign({ x, y: G.y0 + (G.wide ? 45 : 22), fill: '#f0f6f2' }, font), G.wide ? q[1] + clock(q[0]) : q[1]); if (!G.wide) t.append(el('tspan', { x, dy: 16 }, clock(q[0]))); txt.append(t); });   // na telefonu v dveh vrsticah: vmes stoji gumb
  }
  function luna(G, S, X, Y, defs) {
    const m = moon(S.t); if (m.alt < at(HZ, m.az) || S.s.alt > -4) return; const r = G.wide ? 17 : 11, x = X(m.az), y = Math.max(Y(m.alt), G.top + 26); if (x < r || x > G.W - r || hits(G, x, y, r * 2)) return;
    const k = Math.cos(2 * Math.PI * m.faza), right = m.faza < 0.5 ? 1 : 0, a = 1 - 0.75 * S.w.cover, gr = el('radialGradient', { id: 'nb-m' }), lit = (1 - k) / 2; [[0, 0.4 * lit], [0.3, 0.14 * lit], [1, 0]].forEach(q => gr.append(el('stop', { offset: q[0], 'stop-color': '#dfe9f6', 'stop-opacity': q[1] }))); defs.append(gr);
    const e = Math.abs(k) * r, sw = (k > 0) === !!right ? 0 : 1, gm = el('g', { opacity: a, transform: 'translate(' + x + ' ' + y + ') rotate(' + (right ? 18 : -18) + ')' });
    gm.append(el('circle', { r: r * 5, fill: 'url(#nb-m)' }), el('circle', { r, fill: '#33445a', opacity: 0.55 }), el('path', { d: 'M0 ' + -r + 'A' + r + ' ' + r + ' 0 0 ' + right + ' 0 ' + r + 'A' + e + ' ' + r + ' 0 0 ' + sw + ' 0 ' + -r, fill: '#f4f1e4' })); sunS.append(gm);
  }

  // ── planine: svetloba s prave smeri sonca, meglica po razdalji ──
  function hills(G, S, X, Y, inv) {
    const dpr = Math.min(2, g.devicePixelRatio || 1), hh = Math.ceil(G.k * lift(14.2)) + 8, low = Math.ceil(G.k * 1.5), h = hh + low, W = G.W, c = hillC, y1 = G.y0 - hh, s = S.s, C = S.C, day = clamp((s.alt + 7) / 13, 0, 1), clear = 1 - 0.8 * S.w.cover * S.w.cover - (S.w.fog ? 0.35 : 0);
    c.width = W * dpr; c.height = h * dpr; c.style.cssText = 'transform:translateY(' + y1 + 'px);width:' + W + 'px;height:' + h + 'px'; const x = c.getContext('2d'); x.scale(dpr, dpr);
    const P = new Path2D(), line = new Path2D(), sx0 = G.wide ? 2 : 1.5; for (let i = -2; i <= W + 2; i += sx0) { const y = Y(at(RIDGE, inv(i))) - y1; i < 0 && i < -1 ? (P.moveTo(i, y), line.moveTo(i, y)) : (P.lineTo(i, y), line.lineTo(i, y)); } P.lineTo(W + 4, h); P.lineTo(-4, h); P.closePath();
    const summer = 0.5 - 0.5 * Math.cos((S.m - 0.5) / 6 * Math.PI), warm = mix([255, 244, 222], [255, 178, 112], step(16, 0, s.alt)), sunI = 1.5 * clear * step(-2, 5, s.alt), hazeC = mix(mix(C.c[2], C.c[1], 0.35), [6, 11, 18], 0.62 * clamp(1 - C.day * 2.5, 0, 1)), hazeS = mix(hazeC, warm, 0.6 * clear * step(-6, 2, s.alt)), dist = S.w.fog ? 2.6 : S.w.rain || S.w.snow ? 5 : 7;
    const amb = mix([0.17, 0.24, 0.36], [0.62, 0.7, 0.78], day), woods = mix([62, 80, 62], [50, 92, 54], summer), field = mix([140, 138, 96], [122, 152, 80], summer), snowC = [226, 234, 244];
    let foot = mix(woods.map((v, i) => v * (amb[i] + 0.3 * sunI)), hazeC, 0.08);
    if (img) {
      if (!samples || samples.key !== G.key) {   // vzorči sliko enkrat na postavitev; svetloba se računa vsakič znova
        const n = W * h, D = new Float32Array(n), E = new Float32Array(n), N = new Float32Array(n), px = img.d, iw = img.w, ih = img.h / 4, T = new Float32Array(n), M = new Float32Array(n), F = new Float32Array(n);
        for (let j = 0; j < h; j++) { const e = unlift((hh - j) / G.k), v = clamp((14.5 - e) / 0.05, 0, ih - 1.01), v0 = v | 0, fv = v - v0; for (let i = 0; i < W; i++) { const top = at(RIDGE, inv(i)), vv = e > top - 0.05 ? clamp((14.55 - top) / 0.05, 0, ih - 1.01) : v, a = vv | 0, f = vv === v ? fv : vv - a, u = ((inv(i) % 360 + 360) % 360) / 360 * iw, b = u | 0, fu = u - b, b1 = (b + 1) % iw, k = j * W + i; [D, E, N, T].forEach((A, l) => { const o = (l * ih + a) * iw, o1 = o + iw; A[k] = (px[o + b % iw] * (1 - fu) + px[o + b1] * fu) * (1 - f) + (px[o1 + b % iw] * (1 - fu) + px[o1 + b1] * fu) * f; }); } }
        for (let k = 0; k < n; k++) { D[k] = 0.15 * Math.exp(D[k] / 255 * Math.log(200)); E[k] = (E[k] - 127.5) / 127.5; N[k] = (N[k] - 127.5) / 127.5; M[k] = 0.5 + 0.5 * step(0.2, 5, D[k]); F[k] = Math.exp(-D[k] / 3); } samples = { key: G.key, D, E, N, T, M, F };
      }
      const { D, E, N, T, M, F } = samples, gr = rnd(31), grain = Float32Array.from({ length: 4096 }, () => gr() - 0.5), Q = igra ? 2 : 1, w1 = Math.floor(W / Q), h1 = Math.floor(h / Q), off = document.createElement('canvas'); off.width = w1; off.height = h1; const o = off.getContext('2d'), im = o.createImageData(w1, h1), p = im.data, al = Math.max(s.alt, 1.5) * R, lx = Math.sin(s.az * R) * Math.cos(al), ly = Math.cos(s.az * R) * Math.cos(al), lz = Math.sin(al); let fs = [0, 0, 0], fn = 0;
      for (let i1 = 0; i1 < w1; i1++) {
        const i = i1 * Q, da = Math.abs((inv(i) - s.az + 540) % 360 - 180), tow = Math.exp(-da * da / 1100), hz = mix(hazeC, hazeS, tow);
        for (let j1 = 0; j1 < h1; j1++) {
          const j = j1 * Q, k = j * W + i, e = E[k], n = N[k], z = Math.sqrt(Math.max(0.05, 1 - e * e - n * n)), d = D[k], ex = d > 1.5 ? 1.75 : 1.35, q = 1 / Math.sqrt((e * e + n * n) * ex * ex + z * z), L = Math.max(0, (e * ex * lx + n * ex * ly + z * lz) * q) * sunI, tree = T[k] / 255, flat = 1 - tree, speck = 1 + grain[(i * 37 + j * 1013) & 4095] * 0.3 * tree * F[k], wh = S.snow ? 0.78 : 0, near = wh ? 1 : M[k], t = 1 - Math.exp(-d / dist) * (1 - 0.18 * tow * clear), sky = 0.72 + 0.28 * z, m = (j1 * w1 + i1) * 4;
          for (let b = 0; b < 3; b++) { let base = woods[b] + (field[b] - woods[b]) * flat; if (wh) base += (snowC[b] - base) * wh * (0.45 + 0.55 * flat); const v = base * near * speck * (amb[b] * sky + L * warm[b] / 255); p[m + b] = v + (hz[b] - v) * t; }
          p[m + 3] = 255; if (j1 === h1 - 2 && i1 % 7 === 0) { fs = [fs[0] + p[m], fs[1] + p[m + 1], fs[2] + p[m + 2]]; fn++; }
        }
      }
      const q0 = p.slice();   // rob bližnjega hriba: vmesne točke med blizu in daleč so v sliki temne, zato vzame povprečje sosed
      const o4 = 4 / Q * w1; for (let j = 4 / Q; j < h1 - 4 / Q; j++) for (let i = 0; i < w1; i++) { const k = j * Q * W + i * Q, n = j * w1 + i; if (D[k - 3 * W] > 1.35 * D[k + 3 * W]) for (let b = 0; b < 3; b++) p[n * 4 + b] = (q0[(n - o4) * 4 + b] + q0[(n + o4) * 4 + b]) / 2; }
      if (fn) foot = fs.map(v => v / fn); o.putImageData(im, 0, 0); x.save(); x.clip(P); x.imageSmoothingQuality = 'high'; x.drawImage(off, 0, 0, w1, h1, 0, 0, W, h); x.restore();
    } else { const far = mix(foot, hazeC, 0.42), q = x.createLinearGradient(0, h * 0.35, 0, h); q.addColorStop(0, css(far)); q.addColorStop(1, css(foot)); x.fillStyle = q; x.fill(P); }
    if (s.alt > -3 && clear > 0.3) { const q = x.createRadialGradient(X(s.az), Y(s.alt) - y1, 0, X(s.az), Y(s.alt) - y1, G.wide ? 340 : 150); q.addColorStop(0, css(mix([255, 252, 232], warm, 0.4), 0.85 * clear)); q.addColorStop(1, css(warm, 0)); x.strokeStyle = q; x.lineWidth = 1.6; x.stroke(line); }
    { const sj = sij(S); if (sj) { x.save(); x.clip(P); zar(x, X(s.az), Y(s.alt) - y1, G.wide ? 600 : 300, [[0, sj.w1, 0.45], [0.35, sj.w1, 0.225], [0.7, sj.w1, 0.063], [1, sj.w1, 0]], sj.a); x.restore(); } }   // svetloba se razlije čez greben
    if (S.w.fog) { const q = x.createLinearGradient(0, h * 0.4, 0, h); q.addColorStop(0, css(hazeC, 0)); q.addColorStop(0.75, css(hazeC, 0.75)); q.addColorStop(1, css(hazeC, 0.5)); x.fillStyle = q; x.save(); x.clip(P); x.fillRect(0, 0, W, h); x.restore(); foot = mix(foot, hazeC, 0.4); }
    let dark = mix(foot, [10, 28, 26], 0.55); while (contrast([240, 246, 242], dark) < 5) dark = mix(dark, [8, 20, 20], 0.12);   // napis »prvo sonce« leži na tem pasu
    { const q = x.createLinearGradient(0, hh - low * 0.6, 0, h); q.addColorStop(0, css(foot, 0)); q.addColorStop(0.7, css(foot, 0.9)); q.addColorStop(1, css(mix(foot, dark, 0.35))); x.save(); x.clip(P); x.fillStyle = q; x.fillRect(0, hh - low * 0.6, W, h); x.restore(); }   // mehak prehod v ospredje
    const f0 = G.y0 + low; land.style.cssText = 'transform:translateY(' + (f0 - 1) + 'px);height:' + (G.HH - f0 + 1) + 'px;background:linear-gradient(' + css(mix(foot, dark, 0.35)) + ',' + css(dark) + ' ' + (G.wide ? 18 : 12) + 'px,' + css(mix(dark, [9, 24, 25], 0.6)) + ' 55%,' + css([7, 16, 22]) + ')';
  }

  function precip(G, S) {
    const kind = S.w.snow ? 'sneg' : S.w.rain ? 'dez' : ''; fall.style.height = G.y0 + 'px'; if (fall.dataset.kind === kind) return; fall.dataset.kind = kind; if (!kind) return;
    const c = document.createElement('canvas'), n = 320, r = rnd(5); c.width = c.height = n; const x = c.getContext('2d'); x.strokeStyle = x.fillStyle = kind === 'dez' ? 'rgb(226 238 244 / .42)' : 'rgb(255 255 255 / .85)'; x.lineCap = 'round';
    for (let i = 0; i < (kind === 'dez' ? 34 : 40); i++) { const a = r() * n, b = r() * n, l = 12 + r() * 16; x.beginPath(); if (kind === 'dez') { x.lineWidth = 0.8 + r() * 0.7; [0, -n].forEach(o => { x.moveTo(a, b + o); x.lineTo(a - l * 0.22, b + l + o); }); x.stroke(); } else { x.arc(a, 4 + b * 0.97, 0.8 + r() * 1.6, 0, 7); x.fill(); } }
    fall.firstElementChild.style.backgroundImage = 'url(' + c.toDataURL() + ')';
  }

  function risi(force) {
    if (!active()) { delete root.dataset.nebo; return; }   // slika ostane na platnu: ob vrnitvi na zavihek je ni treba risati znova
    const S = state(); colors(S); const G = measure(); if (!G) return;
    const key = dayKey(S.t), d0 = midnight(key), sd = sunDay(key, HZ), noon = Math.max(sun(d0 + 12 * H).alt, sun(d0 + 13 * H).alt), a0 = sd ? sun(sd.from).az : 125, a1 = sd ? sun(sd.to).az : 235;
    const k = JSON.stringify([G, igra ? S.t : Math.floor(S.t / 6e4), S.w, S.snow, !!img, g.devicePixelRatio]); if (!force && k === last) return; last = k;
    const span = Math.min(360, (a1 - a0) / (G.wide ? 0.5 : 0.8)), left = (a0 + a1) / 2 - span * (G.wide ? 0.555 : 0.5), X = a => (a - left) / span * G.W, inv = x => left + x / G.W * span, top = lift(noon);
    G.k = Math.min(G.wide ? 330 : 154, top * (G.wide ? 15.5 : 8.4)) / top; G.key = [G.W, G.k.toFixed(3), left.toFixed(2), span.toFixed(2)].join(); const Y = e => G.y0 - G.k * lift(e);
    box.style.height = G.HH + 'px'; track(G, S, X, Y, sd, d0, sky(G, S, X, Y)); const hk = igra && S.s.alt < -9 ? JSON.stringify([G.key, G.y0, S.w.fog, S.snow, Math.round(S.w.cover * 8), S.m]) : ''; if (!hk || hk !== nocK) hills(G, S, X, Y, inv); nocK = hk; precip(G, S); geo = G;
    const o = $('nb-opis'); if (o) o.textContent = sd ? 'Sonce je danes nad grebenom od ' + clock(sd.from) + ' do ' + clock(sd.to) + '.' : 'Danes sonce ne pride nad greben.';
  }
  // barve in vklop takoj, risanje platen šele po izrisu zavihka: sicer klik čaka nanje (28. 12. 2026: vrnitev na »Zdaj« 870 namesto 440 ms pri CPU 4×)
  let wait = 0; const soon = () => { if (!wait && !igra) wait = requestAnimationFrame(() => { setTimeout(() => { wait = 0; risi(); }, 0); }); };
  api.risi = risi; colors(state());

  function start() {
    risi(); const I = new Image(); I.decoding = 'async'; I.onload = () => { const c = document.createElement('canvas'); c.width = I.naturalWidth; c.height = I.naturalHeight; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(I, 0, 0); const p = x.getImageData(0, 0, c.width, c.height).data, d = new Uint8Array(c.width * c.height); for (let i = 0; i < d.length; i++) d[i] = p[i * 4]; img = { d, w: c.width, h: c.height }; risi(); }; I.src = data.slika || '/hod-sonca/razgled.webp';
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hook); else hook();
  }

  // ── predvajanje dneva: gumb v prizoru požene isti drsnik kot vlečenje po grafu »Danes« ──
  const drsnik = () => $('fc-slider'), brez = g.matchMedia && matchMedia('(prefers-reduced-motion:reduce)');
  function nastavi(v) { const d = drsnik(); if (!d || +d.value === v) return; d.value = v; if (igra) igra.moj = true; d.dispatchEvent(new Event('input', { bubbles: true })); if (igra) igra.moj = false; }
  function oznaka() {
    const b = $('nb-dan'), u = $('nb-ura'), d = drsnik(), graf = $('hero-spark-wrap'); if (!b || !u || !d) return;
    const v = +d.value, now = $('hero-spark-now'); b.hidden = !graf || graf.hidden; root.toggleAttribute('data-ura', v !== 0);
    u.hidden = v === 0; if (v) u.textContent = (now ? now.textContent.split(' · ')[0] : clock(Date.now() + v * H)) + (v > 0 ? ' · napoved' : ' · izmerjeno');
    const st = igra ? 'ustavi' : v ? 'zdaj' : 'dan'; if (b.dataset.st === st) return; b.dataset.st = st;
    b.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#i-' + { ustavi: 'pause', zdaj: 'rotate-cw', dan: 'play' }[st] + '"/></svg><span>' + { ustavi: 'Ustavi', zdaj: 'Nazaj na zdaj', dan: 'Predvajaj dan' }[st] + '</span>';
  }
  function konec(nazaj) { if (!igra) return; clearTimeout(igra.id); igra = null; if (nazaj) nastavi(0); oznaka(); soon(); }
  function predvajaj() {
    const d = drsnik(), t0 = +d.dataset.t0 || Date.now() + H, vUri = h => clamp(Math.round((Date.now() + h * H - t0) / H) + 1, 1, +d.max || 24), max = Math.min(24, (t0 - Date.now()) / H + (+d.max || 24) - 1); let prej = performance.now(); igra = { h: 0, c: state().w.cover, id: 0 }; oznaka();
    const korak = () => {
      if (!igra) return; if (document.hidden || !active()) return konec(true);
      const z = performance.now(), dt = Math.min(0.25, (z - prej) / 1000); prej = z;
      igra.h += dt * (state().s.alt < -9 ? 4 : 1.7); if (igra.h >= max) return konec(true);   // noč teče hitreje
      const v = vUri(igra.h); nastavi(v); if (brez && brez.matches) { const f = igra.h; igra.h = (t0 + (v - 1) * H - Date.now()) / H; risi(); igra.h = f; } else risi();
      igra.id = setTimeout(() => requestAnimationFrame(korak), 16);
    };
    igra.id = setTimeout(korak, 60);
  }
  api.predvajaj = predvajaj;
  // ponoči kamere ni: povej pred prvim izrisom, sicer se mreža ploščic preuredi šele s cam.js (meji sta iz cam/cam.js)
  api.kamera = () => { const k = document.querySelector('.hb-cam'), n = Date.now(), a = sun(n).alt; if (k && a < (sun(n + 3e5).alt > a ? -3 : -12)) k.dataset.wxcamNight = '1'; };
  const takoj = () => { if (igra) return; if (active()) colors(state()); else delete root.dataset.nebo; soon(); };
  function hook() {
    risi(); const obs = new MutationObserver(takoj), w = (q, o) => { const e = document.querySelector(q); if (e) obs.observe(e, o); };
    w('#hero-icon', { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] }); w('#tab-current', { attributes: true, attributeFilter: ['class'] }); w('#hero-snow', { attributes: true, attributeFilter: ['hidden'] });
    const say = $('nb-say'), src = $('hb-text'); if (say && src) { const copy = () => { if (src.innerHTML.trim()) say.innerHTML = src.innerHTML; }; copy(); new MutationObserver(() => { copy(); soon(); }).observe(src, { childList: true, characterData: true, subtree: true }); }
    const ro = new ResizeObserver(soon), wr = document.querySelector('.wrap'); if (wr) ro.observe(wr, { box: 'border-box' });   // pasica opozoril spusti stran z odmikom .wrap: velikost elementov ostane ista
    ['.hero-top', '#main-content', 'header'].forEach(q => { const e = document.querySelector(q); if (e) ro.observe(e); });
    document.addEventListener('input', e => { if (e.target.id !== 'fc-slider') return; if (igra && !igra.moj) konec(); oznaka(); soon(); });
    const b = $('nb-dan'), graf = $('hero-spark-wrap'); if (b) b.addEventListener('click', () => igra ? konec() : +drsnik().value ? nastavi(0) : predvajaj()); if (graf) new MutationObserver(oznaka).observe(graf, { attributes: true, attributeFilter: ['hidden'] }); oznaka();
     addEventListener('resize', soon); document.addEventListener('visibilitychange', () => { if (!document.hidden) soon(); }); setInterval(() => { if (!document.hidden) soon(); }, 6e4);
  }
  api.zacni = start;
})(typeof window === 'undefined' ? globalThis : window);
