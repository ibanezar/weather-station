// »Živi relief«: osenčen relief (višine iz relief.json), obarvan po temperaturi na višini.
// Vse sklepe (inverzija, meja sneženja, megla) izračuna tools/build_relief_napoved.py; tu je samo izris (senca, barva, megla).
// Poganja stran /zivi-relief/ in kartico na naslovnici (#zr-stage z data-compact: samo trenutna ura, brez lastnih klicev API-ja).
(() => {
'use strict';
const API = 'https://api.meteorec.si';
const $ = id => document.getElementById('zr-' + id) || document.createElement('i');   // del, ki ga kartica nima, je prazen element
const DIR = '/zivi-relief/';
const cv = $('cv'), ctx = cv.getContext('2d'), stage = $('stage'), hr = $('hr');
const calm = matchMedia('(prefers-reduced-motion:reduce)'), compact = 'compact' in stage.dataset;
const Y0 = 96, Y1 = 640;              // izrez prizora po višini (enote naslovne slike)
const MIN_SPAN = 12;                  // najmanjši razpon barvne lestvice v °C
const MAX_PX = 1.5e6;                 // največ točk platna (hitrost predvajanja)
const MEAS_MAX_MIN = 40;              // starejša meritev ni »zdaj« (enako kot dolinski profil)
// Hladno → toplo. Znamčni cian (#22d3ee) ni barva podatka, zato ga tu ni.
const RAMP = [[0,[42,100,238]],[.26,[104,98,248]],[.48,[172,104,240]],[.68,[238,124,190]],[.86,[255,176,130]],[1,[255,233,176]]];

let R, F, P, K, kraj = 'recica', izbran = 'recica', view, tab, dom = [0, 12], mode = 'zivo', rows = [], pos = 0, live = null, drsi = null;
const RECICA = {ime: 'Rečica', loc: 'Rečici', pogled: $('view').textContent, fx: 750};   // relief.json teh polj nima
const shramba = {};                   // že naloženi reliefi krajev
let raf = 0, playing = false, lowRes = false, cost = 0, mono = false;

const mix = (a, b, t) => a + (b - a) * t;
const ramp = t => {
  t = Math.max(0, Math.min(1, t));
  for (let i = 1; i < RAMP.length; i++) if (t <= RAMP[i][0]) {
    const p = RAMP[i - 1], q = RAMP[i], u = (t - p[0]) / (q[0] - p[0]);
    return p[1].map((v, k) => Math.round(mix(v, q[1][k], u)));
  }
  return RAMP[RAMP.length - 1][1];
};
const tempAt = (r, z) => {
  const Z = r.z, C = r.c;
  if (z <= Z[0]) return C[0];
  for (let i = 1; i < Z.length; i++) if (z <= Z[i]) return mix(C[i - 1], C[i], (z - Z[i - 1]) / (Z[i] - Z[i - 1]));
  return C[C.length - 1];
};
const sgn = s => s.replace('-', '–');
const whole = v => sgn(String(Math.round(v) || 0)) + '\u00a0°C';                 // model: cela števila
const dec = v => sgn((Math.round(v * 10) / 10 || 0).toFixed(1).replace('.', ',')) + '\u00a0°C'; // meritev: decimalka
const metres = m => Math.round(m / 10) * 10 + '\u00a0m';
const edgeOf = r => r.sneg != null ? r.sneg : r.izoterma;

// ── relief ──
const projY = (d, z) => R.horizon + R.focal * (R.cam - (z - R.elev) * R.ve) / d;
// Senca pobočij se izračuna enkrat: svetloba z leve, nekaj je pride tudi od gledalca, da osojna pobočja niso črna.
function prepare() {
  const n = R.z[0].length, K = R.z.length;
  R.top = 0;
  tab = R.z.map((dz, k) => {
    const z = new Float32Array(n), y = new Float32Array(n);
    let a = 0;
    for (let i = 0; i < n; i++) { a += dz[i]; z[i] = a * R.q; R.top = Math.max(R.top, z[i]); y[i] = projY(R.d[k], z[i]); }
    return {d: R.d[k], z, y, sh: new Float32Array(n)};
  });
  for (let k = 0; k < K; k++) {
    const A = tab[Math.max(0, k - 1)], B = tab[Math.min(K - 1, k + 1)], L = tab[k], m = L.d / R.focal;
    for (let i = 0; i < n; i++) {
      const l = Math.max(0, i - 1), r = Math.min(n - 1, i + 1);
      const p = (L.z[r] - L.z[l]) * R.ve / ((r - l) * R.dx * m);                       // naklon v desno
      const q = (B.z[i] - A.z[i]) * R.ve / (B.d - A.d) - p * (R.x0 + i * R.dx - R.sx) / R.focal; // naklon stran od gledalca
      const u = 1 / Math.hypot(p, q, 1);
      const sun = Math.max(0, (p * .72 + q * .22 + .62) * u), front = Math.max(0, (q * .8 + .6) * u);
      L.sh[i] = Math.pow(.1 + .72 * sun + .22 * front, .62);   // blaga krivulja: ravno dno ≈ .8, osoje niso črne
    }
  }
}
// Za vsako točko platna: višina, razdalja, senca in greben (spredaj proti ozadju). Odvisno samo od velikosti odra, ne od ure.
function raster(q) {
  const W = Math.round(view.w * q), H = Math.round(view.h * q), k = view.s * q, N = W * H;
  const g = {q, W, H, z: new Float32Array(N), d: new Float32Array(N), sh: new Float32Array(N), gr: new Float32Array(N), a: new Uint8Array(N), cut: new Uint8Array(N), img: ctx.createImageData(W, H)};
  const last = tab[0].z.length - 2;
  for (let x = 0; x < W; x++) {
    const cx = Math.max(0, Math.min(last + .999, (view.x0 + (x + .5) / k - R.x0) / R.dx)), c = cx | 0, u = cx - c;
    const at = (L, key) => L[key][c] + (L[key][c + 1] - L[key][c]) * u;
    let top = H, y0 = H + 1, z0 = at(tab[0], 'z'), s0 = at(tab[0], 'sh'), d0 = tab[0].d;
    for (let j = 0; j < tab.length; j++) {
      const L = tab[j], y1 = (at(L, 'y') - Y0) * k, z1 = at(L, 'z'), s1 = at(L, 'sh');
      if (y1 < top) {
        const from = Math.max(0, Math.ceil(y1 - .5)), base = top;
        for (let y = base - 1; y >= from; y--) {
          const t = y0 > y1 ? Math.max(0, Math.min(1, (y0 - y - .5) / (y0 - y1))) : 1, i = y * W + x;
          g.z[i] = z0 + (z1 - z0) * t; g.d[i] = d0 + (L.d - d0) * t; g.sh[i] = s0 + (s1 - s0) * t; g.a[i] = 255;
          // pod prvim prerezom ni terena: temen rob, ki se izgubi v ozadje (brez izoterme in megle)
          if (!j) { g.cut[i] = 1; g.sh[i] = .2; g.a[i] = 255 * Math.max(0, 1 - (y - y1) / (70 * k)); }
        }
        // rob proti nebu: delna pokritost namesto stopnic
        top = Math.min(top, from);
        if (from > 0) { const i = (from - 1) * W + x; g.z[i] = z1; g.d[i] = L.d; g.sh[i] = s1; g.a[i] = Math.max(0, Math.min(1, from - y1)) * 255; }
      }
      y0 = y1; z0 = z1; s0 = s1; d0 = L.d;
    }
  }
  // strmina višine na točko (za enako debelo mejo) in svetel rob grebena, za katerim je ozadje precej dlje
  for (let y = 1; y < H; y++) for (let x = 1; x < W; x++) {
    const i = y * W + x; if (!g.a[i]) continue;
    if (g.cut[i]) { g.gr[i] = 1e-6; continue; }
    let e = 1; const same = j => g.a[j] && Math.abs(g.d[j] - g.d[i]) < g.d[i] * .03;
    for (const j of [i - 1, i + 1, i - W, i + W]) if (same(j)) e = Math.max(e, Math.abs(g.z[i] - g.z[j]));
    g.gr[i] = e;
    const back = g.a[i - W] < 128 ? 1 : Math.min(1, Math.max(0, (g.d[i - W] / g.d[i] - 1.06) / .25));
    if (back > 0) g.sh[i] = Math.min(1.2, g.sh[i] + .25 * back);
  }
  return g;
}
const buf = () => {
  const full = Math.min(Math.max(1.5, view.dpr), Math.sqrt(MAX_PX / (view.w * view.h))), q = lowRes ? Math.min(1, full / 2) : full;
  return view.bufs[q] = view.bufs[q] || raster(q);
};
function layout() {
  // višino odra določa CSS (brez skoka ob nalaganju); ozek zaslon pokaže ožji izrez okoli postaje
  const w = stage.clientWidth, h = stage.clientHeight, s = h / (Y1 - Y0), vw = w / s;
  const x0 = mix(R.fx, R.w / 2, Math.max(0, Math.min(1, (vw - 620) / 1000))) - vw / 2;
  view = {w, h, s, x0, bufs: {}, dpr: Math.min(2, devicePixelRatio || 1)};
  place($('st'), R.sx, projY(R.sd, R.elev));
  const boxes = [];
  for (let i = 0; i < 4; i++) {
    const e = $('pk' + i), p = R.peaks[i];
    if (!p) { e.hidden = true; continue; }
    e.innerHTML = `<b>${p.name}</b> ${p.h} m`;
    const x = (p.x - x0) * s; e.hidden = x < 4 || x > w - 4;
    const half = e.offsetWidth / 2, cx = Math.max(half + 8, Math.min(w - half - 8, x));
    e.style.left = cx + 'px'; e.style.top = (p.y - Y0) * s - 3 + 'px';
    e.style.setProperty('--tick', x - cx + half + 'px');
    if (e.hidden) continue;
    if (boxes.some(([l, r]) => cx - half < r + 8 && cx + half > l - 8)) e.hidden = true;   // napisa bi se prekrila
    else boxes.push([cx - half, cx + half]);
  }
}
function place(e, X, Y) { e.style.left = (X - view.x0) * view.s + 'px'; e.style.top = (Y - Y0) * view.s + 'px'; }

const HAZE = [46, 44, 92], FOG = [158, 178, 224], EDGE = [244, 248, 255];
function draw(r) {
  const t0 = performance.now(), g = buf(), {W, H, z, d, sh, gr, a, cut, img} = g, out = img.data;
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const lut = new Uint8Array(3000 * 3);             // barva po višini (1 m)
  for (let i = 0; i < 3000; i++) { const c = mono ? [124, 138, 166] : ramp((tempAt(r, i) - dom[0]) / (dom[1] - dom[0])); lut[i * 3] = c[0]; lut[i * 3 + 1] = c[1]; lut[i * 3 + 2] = c[2]; }
  const edge = edgeOf(r) || -1e4, fogA = r.fogA != null ? r.fogA : (r.megla ? 1 : 0), fogZ = fogA > 0 && r.megla || 0;
  const eye = Math.max(R.elev + R.cam / R.ve, fogZ + 100), half = 1.1 * g.q;   // oko je nad meglo
  for (let i = 0, o = 0, n = W * H; i < n; i++, o += 4) {
    if (!a[i]) { out[o + 3] = 0; continue; }
    const Z = z[i], D = d[i], s = sh[i], l = (Z | 0) * 3, h = Math.min(.5, Math.max(0, (D - 9000) / 50000));
    let R1 = lut[l] * s, G1 = lut[l + 1] * s, B1 = lut[l + 2] * s;
    R1 += (HAZE[0] - R1) * h; G1 += (HAZE[1] - G1) * h; B1 += (HAZE[2] - B1) * h;
    if (Z < fogZ && !cut[i]) {                                 // pot pogleda skozi plast megle
      const f = fogA * .92 * (1 - Math.exp(-D * (fogZ - Z) / (eye - Z) / 900)), v = .84 + .16 * s;
      R1 += (FOG[0] * v - R1) * f; G1 += (FOG[1] * v - G1) * f; B1 += (FOG[2] * v - B1) * f;
    }
    const e = half + .5 - Math.abs(Z - edge) / gr[i];
    if (e > 0) { const f = Math.min(1, e) * .9; R1 += (EDGE[0] - R1) * f; G1 += (EDGE[1] - G1) * f; B1 += (EDGE[2] - B1) * f; }
    out[o] = R1; out[o + 1] = G1; out[o + 2] = B1; out[o + 3] = a[i];
  }
  ctx.putImageData(img, 0, 0);
  cost = performance.now() - t0;
}
function edgeLabel(r) {
  const el = $('edge'), H = edgeOf(r); el.hidden = true;
  if (!H) return;
  const g = buf(); let best = null;
  for (let y = 2; y < g.H; y += 2) for (let x = Math.round(g.W * .6); x < g.W * .9; x += 2) {
    const i = y * g.W + x;
    if (g.a[i] < 255 || Math.abs(g.z[i] - H) > g.gr[i] * 1.5) continue;
    const c = Math.abs(x - g.W * .8) / g.q / view.s + g.d[i] / 100;
    if (!best || c < best[0]) best = [c, x / g.q, y / g.q];
  }
  if (!best) return;
  el.textContent = (r.sneg != null ? 'Meja sneženja ' : 'Ničta izoterma ') + metres(H);
  el.hidden = false; el.style.top = best[2] + 'px';
  const half = el.offsetWidth / 2;
  el.style.left = Math.max(half + 6, Math.min(view.w - half - 6, best[1])) + 'px';
}

// ── podatki ──
const between = (a, b, t) => {
  if (t <= 0) return a; if (t >= 1) return b;
  const n = Math.min(a.z.length, b.z.length), L = (u, v) => u == null || v == null ? (t < .5 ? u : v) : mix(u, v, t);
  const ea = edgeOf(a), eb = edgeOf(b);
  return {z: a.z.slice(0, n).map((v, i) => mix(v, b.z[i], t)), c: a.c.slice(0, n).map((v, i) => mix(v, b.c[i], t)),
    izoterma: L(ea, eb), sneg: null, megla: L(a.megla, b.megla) || a.megla || b.megla,
    fogA: mix(a.megla ? 1 : 0, b.megla ? 1 : 0, t)};
};
const rowAt = p => { const i = Math.floor(p); return i + 1 < rows.length ? between(rows[i], rows[i + 1], p - i) : rows[rows.length - 1]; };
const nowKey = () => {
  const o = {};
  for (const p of new Intl.DateTimeFormat('en-GB', {timeZone: 'Europe/Ljubljana', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23'}).formatToParts()) o[p.type] = p.value;
  return `${o.year}-${o.month}-${o.day}T${o.hour}:00`;
};
const DAYS = ['nedelja', 'ponedeljek', 'torek', 'sreda', 'četrtek', 'petek', 'sobota'];
const when = t => {
  const [y, m, d] = t.slice(0, 10).split('-').map(Number), h = +t.slice(11, 13);
  return `${DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]}, ${d}. ${m}., ob ${h}. uri`;
};
const clock = iso => new Intl.DateTimeFormat('sl-SI', {timeZone: 'Europe/Ljubljana', hour: 'numeric', minute: '2-digit', hourCycle: 'h23'}).format(new Date(iso)).replace(':', '.');
const fresh = iso => { const a = (Date.now() - new Date(iso)) / 6e4; return a > -5 && a <= MEAS_MAX_MIN; };

function setDomain() {
  let lo = 99, hi = -99;
  for (const r of rows) for (const z of [R.elev, 800, 1200, 1600, 2000, 2400]) { const t = tempAt(r, z); lo = Math.min(lo, t); hi = Math.max(hi, t); }
  lo = Math.floor(lo); hi = Math.ceil(hi);
  if (hi - lo < MIN_SPAN) { const m = Math.round((lo + hi) / 2); lo = m - MIN_SPAN / 2; hi = m + MIN_SPAN / 2; }
  dom = [lo, hi];
  $('lg-bar').style.background = `linear-gradient(90deg,${RAMP.map(([p, c]) => `rgb(${c}) ${p * 100}%`)})`;
  const pct = v => (v - lo) / (hi - lo) * 100, mid = lo < 0 && hi > 0 ? 0 : Math.round((lo + hi) / 2);
  $('lg-num').innerHTML = [lo, ...(pct(mid) > 14 && pct(mid) < 86 ? [mid] : []), hi].map(v => `<span style="left:${pct(v)}%">${whole(v)}</span>`).join('');
}
function verdict(r) {
  const j = r.c.indexOf(Math.max(...r.c)), up = tempAt(r, 1500);
  if (r.inv >= 1 && r.z[j] - r.z[0] < 200) return `Hladen zrak je samo pri tleh. Po modelu je na dnu ${whole(r.c[0])}, na višini ${metres(r.z[j])} ${whole(r.c[j])}, na 1500 m pa ${whole(up)}.`;   // Solčava
  if (r.inv >= 1) return `Zgoraj je topleje kot v dolini. Po modelu je na dnu ${whole(r.c[0])}, na višini ${metres(r.z[j])} pa ${whole(r.c[j])}.`;
  if (r.c[0] - up < 2) return `Dolina in pobočja so skoraj enako topli. Po modelu je na dnu ${whole(r.c[0])}, na višini 1500 m pa ${whole(up)}.`;
  return `Z višino se hladi, kot je običajno. Po modelu je na dnu ${whole(r.c[0])}, na višini 1500 m pa ${whole(up)}.`;
}
function point(p) {
  $('st').hidden = !p; if (!p) return;
  $('st').classList.toggle('model', p.t == null);
  $('st-t').textContent = p.t != null ? dec(p.t) : whole(p.model);
  $('st-s').textContent = p.t != null ? p.sub : 'model, ' + R.ime;
  const st = $('st'), chip = st.querySelector('.zr-chip');
  st.classList.toggle('left', parseFloat(st.style.left) + 17 + chip.offsetWidth > view.w - 6);   // ozek zaslon: oznaka na levi strani točke
}
// Lastna meritev kraja: Rečica (IREICA1) in Gornji Grad (cestna postaja DRSI); drugi kraji je nimajo.
function own() {
  if (kraj === 'recica') return live && {t: live.t, sub: `izmerjeno ob ${clock(live.at)}`};
  const s = kraj === 'gornji-grad' && drsi && drsi.gornji_grad;
  return s && s.temp_c != null && fresh(s.ts) ? {t: s.temp_c, sub: `izmerjeno ob ${clock(s.ts)}, DRSI`} : null;
}
function texts() {
  const i = Math.round(pos), r = rows[i], zivo = mode === 'zivo';
  $('verdict').textContent = verdict(r);
  $('when').textContent = zivo ? (i ? `Čez ${i} h: ${when(r.t)}` : `Zdaj: ${when(r.t)}`) : when(r.t);
  hr.setAttribute('aria-valuetext', $('when').textContent);
  // točka postaje: polna = izmerjeno, votla = model
  const m = zivo ? (i ? null : own()) : r.izm != null ? {t: r.izm, sub: 'izmerjeno, Rečica'} : null;
  point(m || {model: r.c[0]});
  const dl = a => a.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  const rec = zivo ? (i || !live ? null : live.t) : r.izm, meas = rec != null ? [['Rečica, 366 m', dec(rec)]] : [];
  if (zivo && !i && drsi) for (const [k, n] of [['gornji_grad', 'Gornji Grad, 428 m'], ['crnivec', 'Črnivec, 903 m']]) {
    const s = drsi[k]; if (s && s.temp_c != null && fresh(s.ts)) meas.push([n, dec(s.temp_c)]);
  }
  $('f-meas').innerHTML = dl(meas);
  $('f-meas-n').textContent = zivo && i ? 'Za prihodnje ure meritve ni. Točka na dnu je zato votla in kaže model.'
    : !meas.length ? 'Sveže meritve ta hip ni. Točka na dnu je zato votla in kaže model.'
    : !m ? `${R.loc === RECICA.loc ? 'Na' : 'V'} ${R.loc} sveže meritve nimamo, zato je točka na dnu votla in kaže model. Zgoraj so postaje v okolici.`
    : zivo ? 'Rečica je naša postaja IREICA1, drugi dve sta cestni postaji DRSI.' : 'Urni zapis postaje IREICA1.';
  $('f-mod').innerHTML = dl([1500, 800, R.elev].map(z => [z === R.elev ? `Dno doline, ${z} m` : z + ' m', whole(tempAt(r, z))]));
  const e = edgeOf(r), top = R.top;
  $('f-mod-n').textContent = e == null ? '' : r.sneg != null ? `Padavine so napovedane, meja sneženja je približno ${metres(e)}.`
    : e > top ? `Ničta izoterma je približno ${metres(e)}, nad vrhovi, zato roba na pobočju ni.` : `Ničta izoterma je približno ${metres(e)}.`;
  $('f-fog').textContent = r.megla ? `Narisana je do približno ${metres(r.megla)}, ker je zrak pri tleh po modelu skoraj nasičen, vetra je malo in nad dnom je inverzija. Izmerjena ni; dejanska meja je lahko precej nižja.`
    : 'Za to uro ni narisana, ker je podatki modela ne podpirajo. To ni zagotovilo, da je ne bo.';
  cv.setAttribute('aria-label', `Relief Zgornje Savinjske doline, ${R.ime}, ${when(r.t)}. ${verdict(r)}`);
}
function paint(settled) { draw(rowAt(pos)); if (settled) { texts(); edgeLabel(rows[Math.round(pos)]); } else $('edge').hidden = true; }

function glide(to) {
  cancelAnimationFrame(raf);
  if (calm.matches) { pos = to; return paint(true); }
  const from = pos, t0 = performance.now(), ms = 320;
  const step = t => {
    const u = Math.min(1, Math.max(0, (t - t0) / ms)); pos = mix(from, to, 1 - (1 - u) ** 3);
    lowRes = u < 1 && (lowRes || cost > 22);        // počasen telefon: med gibanjem manj točk
    if (u >= 1) pos = to;
    paint(u >= 1);
    if (u < 1) raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
}
function setPlay(on) {
  playing = on; $('play').setAttribute('aria-label', on ? 'Ustavi' : 'Predvajaj 24 ur');
  $('play-ic').setAttribute('d', on ? 'M6 5h4v14H6zM14 5h4v14h-4z' : 'M7 4.5v15l12-7.5z');
  cancelAnimationFrame(raf); clearTimeout(setPlay.t);
  if (!on) { glide(Math.round(pos)); hr.value = Math.round(pos); return; }
  if (pos >= rows.length - 1) pos = 0;
  if (calm.matches) {
    const hop = () => { if (!playing) return; if (pos >= rows.length - 1) return setPlay(false); pos = Math.round(pos) + 1; hr.value = pos; paint(true); setPlay.t = setTimeout(hop, 1200); };
    return hop();
  }
  let last = performance.now(), shown = Math.round(pos), slow = 0;
  const step = t => {
    if (!playing) return;
    if (t - last >= 30) {                           // do ~30 sličic na sekundo
      if (t - last > 48 && ++slow > 3) lowRes = true; // razmik med sličicami ujame tudi počasno rasterizacijo
      pos = Math.min(rows.length - 1, pos + Math.min(120, t - last) / 520); last = t;
      paint(false);
      const i = Math.round(pos); if (i !== shown) { shown = i; hr.value = i; texts(); }
      if (pos >= rows.length - 1) { lowRes = false; return setPlay(false); }
    }
    raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
}

function ticks() {
  const n = rows.length - 1;
  $('ticks').innerHTML = rows.map((r, i) => +r.t.slice(11, 13) % 6 ? '' : `<span style="left:${i / n * 100}%">${+r.t.slice(11, 13)} h</span>`).join('');
}
const FLAT = {z: [0, 3000], c: [0, 0], izoterma: null, sneg: null, megla: null, fogA: 0};
function fail(msg) {
  rows = []; hr.disabled = $('play').disabled = true; $('verdict').textContent = msg; $('when').textContent = 'Ni podatkov';
  $('edge').hidden = true; $('st').hidden = true; ctx.clearRect(0, 0, cv.width, cv.height);
  if (tab) { mono = true; draw(FLAT); point(own()); }   // relief ostane, a brez barv temperature
  for (const id of ['f-meas', 'f-mod', 'f-meas-n', 'f-mod-n', 'f-fog', 'ticks', 'lg-num']) $(id).textContent = '';
}
// Drug kraj: svoj relief in svoja napoved (napoved-kraji.json); arhivska primera sta samo za Rečico.
async function krajNa(id) {
  if (playing) setPlay(false);
  const mark = () => document.querySelectorAll('[data-kraj]').forEach(b => b.setAttribute('aria-pressed', b.dataset.kraj === izbran));
  izbran = id; mark();
  const b = document.querySelector(`[data-kraj="${id}"]`), row = b.parentElement; row.scrollLeft = b.offsetLeft - row.offsetLeft - (row.clientWidth - b.offsetWidth) / 2;
  const u = id === 'recica' ? '' : '-' + id;
  const [r, f] = await Promise.allSettled([shramba[id] || get(DIR + `relief${u}.json`), u ? K || get(DIR + 'napoved-kraji.json') : shramba.F]);
  if (izbran !== id) return;                        // medtem izbran drug kraj
  if (!r.value) {
    izbran = kraj; mark();
    $('note').textContent = 'Reliefa za ta kraj ni mogoče naložiti. Poskusite znova pozneje.'; return;
  }
  cancelAnimationFrame(raf);
  kraj = id; shramba[id] = R = r.value; if (u) K = f.value;
  F = u ? K && K.kraji[id] && {izdano: K.izdano, ure: K.kraji[id]} : f.value;
  $('modes').hidden = !!u; $('view').textContent = R.pogled;
  history.replaceState(null, '', u ? '?kraj=' + id : location.pathname);
  prepare(); rows = []; layout();
  return choose('zivo');
}
async function choose(m) {
  if (playing) setPlay(false);
  cancelAnimationFrame(raf); mode = m; lowRes = mono = false;
  document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === m));
  let start = 0;
  if (m === 'zivo') {
    const i = F ? F.ure.findIndex(u => u.t === nowKey()) : -1;
    $('note').textContent = F ? `Napoved modela je bila prenesena ${when0(F.izdano)}.` : '';
    if (i < 0 || F.ure.length - i < 2) return fail(F ? 'Napoved je zastarela, zato je ne prikazujem.' + (compact || kraj !== 'recica' ? '' : ' Primera spodaj delujeta.') : 'Napovedi ni mogoče naložiti. Poskusite znova pozneje.');
    rows = F.ure.slice(i, i + 25);
  } else {
    try { P = P || await get(DIR + 'primeri.json'); } catch (e) { return fail('Primera ni mogoče naložiti. Poskusite znova pozneje.'); }
    if (mode !== m) return;
    rows = P.primeri[m].ure; start = P.primeri[m].zacetek;
    $('note').textContent = 'To ni trenutno vreme. Barve so arhivski izračun modela za ta dan, točka na dnu je takratna meritev postaje.';
  }
  pos = start; hr.max = rows.length - 1; hr.value = start; hr.disabled = $('play').disabled = false;
  setDomain(); ticks(); paint(true);
}
const when0 = iso => { const p = {timeZone: 'Europe/Ljubljana', day: 'numeric', month: 'numeric'}; return new Intl.DateTimeFormat('sl-SI', p).format(new Date(iso)) + ' ob ' + clock(iso); };
async function get(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }

async function measure() {
  if (compact) {                                    // naslovnica meritev že ima (dogodek wx:obs v app.js)
    const o = window.__wxObs; live = o && fresh(o.t) ? {t: o.temp, at: o.t} : null;
    return remeasured();
  }
  const [a, b] = await Promise.allSettled([get(API + '/current'), get(API + '/crnivec-drsi')]);
  const o = a.value && a.value.observations && a.value.observations[0], t = o && o.metric && o.metric.temp;
  live = typeof t === 'number' && fresh(o.obsTimeUtc) ? {t, at: o.obsTimeUtc} : null;
  drsi = b.value && b.value.ok ? b.value.postaje : null;
  remeasured();
}
function remeasured() {
  if (mode !== 'zivo' || !R) return;
  if (!rows.length || (rows[0].t !== nowKey() && !playing && Math.round(pos) === 0)) return choose('zivo');
  texts();
}

hr.addEventListener('input', () => { if (playing) { playing = false; setPlay.t && clearTimeout(setPlay.t); $('play').setAttribute('aria-label', 'Predvajaj 24 ur'); $('play-ic').setAttribute('d', 'M7 4.5v15l12-7.5z'); } glide(+hr.value); });
$('play').addEventListener('click', () => setPlay(!playing));
document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => choose(b.dataset.mode)));
document.querySelectorAll('[data-kraj]').forEach(b => b.addEventListener('click', () => krajNa(b.dataset.kraj)));
document.addEventListener('visibilitychange', () => { if (document.hidden) { if (playing) setPlay(false); } else measure(); });
if (compact) document.addEventListener('wx:obs', measure);
else setInterval(() => { if (!document.hidden) measure(); }, 5 * 60e3);

(async () => {
  const [r, f] = await Promise.allSettled([get(DIR + 'relief.json'), get(DIR + 'napoved.json')]);
  if (!r.value) return fail('Reliefa ni mogoče naložiti. Poskusite znova pozneje.');
  shramba.recica = R = Object.assign(r.value, RECICA); shramba.F = F = f.value; prepare(); layout();
  const g = F && F.pravila;
  if (g) $('rules').textContent = `Megla je sklep iz modela, ne meritev. Narišem jo, kadar je razlika do rosišča pri tleh največ ${g.rosisce_c}\u00a0°C, veter do ${g.veter_kmh}\u00a0km/h in inverzija vsaj ${String(g.inverzija_c).replace('.', ',')}\u00a0°C. Sega do prve modelske plasti, ki je toplejša od dna, zato je narisana meja zgornja ocena. Pragovi še niso preverjeni z opazovanji.`;
  let w = view.w;
  new ResizeObserver(() => { if (stage.clientWidth && (stage.clientWidth !== w || compact && Math.abs(stage.clientHeight - view.h) > 2)) { w = stage.clientWidth; layout(); if (rows.length) paint(true); else choose(mode); } }).observe(stage);
  const par = new URLSearchParams(location.search), q = par.get('dan'), k = par.get('kraj');
  if (compact) return measure();
  if (k && k !== 'recica' && document.querySelector(`[data-kraj="${CSS.escape(k)}"]`)) await krajNa(k);
  else await choose(q === 'inverzija' || q === 'obicajen' ? q : 'zivo');
  measure();
})();
})();
