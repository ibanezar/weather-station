// »Živi relief«: črte reliefa (relief.json) obarva po temperaturi na višini.
// Vse sklepe (inverzija, meja sneženja, megla) izračuna tools/build_relief_napoved.py; tu je samo izris.
// Poganja stran /zivi-relief/ in kartico na naslovnici (#zr-stage z data-compact: samo trenutna ura, brez lastnih klicev API-ja).
(() => {
'use strict';
const API = 'https://api.meteorec.si';
const $ = id => document.getElementById('zr-' + id) || document.createElement('i');   // del, ki ga kartica nima, je prazen element
const DIR = '/zivi-relief/';
const cv = $('cv'), ctx = cv.getContext('2d'), stage = $('stage'), hr = $('hr');
const calm = matchMedia('(prefers-reduced-motion:reduce)'), compact = 'compact' in stage.dataset;
const Y0 = 96, Y1 = 640;              // izrez prizora po višini (enote naslovne slike)
const BINS = 96, MIN_SPAN = 12;       // barvnih stopenj; najmanjši razpon lestvice v °C
const MEAS_MAX_MIN = 40;              // starejša meritev ni »zdaj« (enako kot dolinski profil)
// Hladno → toplo. Znamčni cian (#22d3ee) ni barva podatka, zato ga tu ni.
const RAMP = [[0,[42,100,238]],[.26,[104,98,248]],[.48,[172,104,240]],[.68,[238,124,190]],[.86,[255,176,130]],[1,[255,233,176]]];

let R, F, P, view, tab, dom = [0, 12], mode = 'zivo', rows = [], pos = 0, live = null, drsi = null;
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
const COL = Array.from({length: BINS}, (_, i) => `rgb(${ramp(i / (BINS - 1))})`);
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
function prepare() {
  const near = new Float32Array(R.z[0].length).fill(1e4);
  tab = R.z.map((dz, k) => {
    const n = dz.length, z = new Float32Array(n), y = new Float32Array(n), vis = new Uint8Array(n);
    let a = 0;
    for (let i = 0; i < n; i++) { a += dz[i]; z[i] = a * R.q; y[i] = projY(R.d[k], z[i]); }
    for (let i = 0; i < n; i++) { vis[i] = y[i] <= near[i] + 1 ? 1 : 0; if (y[i] < near[i]) near[i] = y[i]; }
    return {d: R.d[k], z, y, vis, low: y.reduce((m, v) => Math.max(m, v)), a: Math.min(1, Math.max(.62, 1.3 - R.d[k] / 45000))};
  });
}
function layout() {
  // višino odra določa CSS (brez skoka ob nalaganju); ozek zaslon pokaže ožji izrez okoli postaje
  const w = stage.clientWidth, h = stage.clientHeight, s = h / (Y1 - Y0), vw = w / s;
  const x0 = mix(750, R.w / 2, Math.max(0, Math.min(1, (vw - 620) / 1000))) - vw / 2;
  view = {w, h, s, x0, dpr: Math.min(2, devicePixelRatio || 1)};
  place($('st'), R.sx, projY(R.sd, R.elev));
  R.peaks.forEach((p, i) => {
    const e = $('pk' + i);
    e.innerHTML = `<b>${p.name}</b> ${p.h} m`;
    const x = (p.x - x0) * s; e.hidden = x < 4 || x > w - 4;
    const half = e.offsetWidth / 2, cx = Math.max(half + 8, Math.min(w - half - 8, x));
    e.style.left = cx + 'px'; e.style.top = (p.y - Y0) * s - 3 + 'px';
    e.style.setProperty('--tick', x - cx + half + 'px');
  });
}
function place(e, X, Y) { e.style.left = (X - view.x0) * view.s + 'px'; e.style.top = (Y - Y0) * view.s + 'px'; }

function draw(r) {
  const t0 = performance.now(), {s, x0} = view, q = lowRes ? 1 : view.dpr;
  const W = Math.round(view.w * q), H = Math.round(view.h * q);
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const k = s * q;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);
  ctx.setTransform(k, 0, 0, k, -x0 * k, -Y0 * k);
  ctx.lineJoin = 'round'; ctx.lineCap = 'butt';
  const c0 = Math.max(0, Math.floor((x0 - R.x0) / R.dx) - 1);
  const c1 = Math.min(tab[0].z.length - 1, Math.ceil((x0 + view.w / s - R.x0) / R.dx) + 1);
  const hop = lowRes ? 2 : 1;                       // med gibanjem na počasnem telefonu vsaka druga točka
  const X = c => R.x0 + c * R.dx;
  const maxQ = 1500, bin = new Uint8Array(maxQ);   // barva po višini (2 m)
  for (let i = 0; i < maxQ; i++) bin[i] = Math.round(Math.max(0, Math.min(1, (tempAt(r, i * R.q) - dom[0]) / (dom[1] - dom[0]))) * (lowRes ? 23 : BINS - 1)) * (lowRes ? 4 : 1);
  const lw = 1 / Math.pow(s, .45), edge = edgeOf(r), fogA = r.fogA != null ? r.fogA : (r.megla ? 1 : 0), fogZ = r.megla;

  let B = 0;                                        // do kod je platno že porisano (nižje ni treba prekrivati)
  const fog = (d, dd, end) => {                          // rezina megle v razdalji d: vse pod višino fogZ
    const layers = [[0, .45], [45, .55]];
    for (const [down, part] of layers) {
      const y = projY(d, fogZ - down);
      if (y > end) continue;
      ctx.globalAlpha = fogA * part * (1 - Math.exp(-dd / 3600));
      ctx.fillStyle = '#a9c0ee'; ctx.fillRect(x0 - 2, y, view.w / s + 4, end - y);
    }
    ctx.globalAlpha = 1;
  };
  for (let i = tab.length - 1; i >= 0; i--) {
    const L = tab[i], z = L.z, y = L.y; B = Math.min(Y1 + 4, Math.max(B, L.low + 3));
    if (fogA > 0 && fogZ) fog(L.d, L.d * .0175, B);
    ctx.beginPath(); ctx.moveTo(X(c0), y[c0]);
    for (let c = c0 + 1; c < c1; c += hop) ctx.lineTo(X(c), y[c]);
    ctx.lineTo(X(c1), y[c1]);
    ctx.lineTo(X(c1), B); ctx.lineTo(X(c0), B); ctx.closePath();
    ctx.fillStyle = '#050c18'; ctx.fill();
    ctx.globalAlpha = L.a; ctx.lineWidth = (L.d < 9500 ? 1.9 : L.d < 14000 ? 1.55 : 1.2) * lw;
    let open = false, cur = -1;                     // vidni odseki, združeni po barvi
    for (let c = c0; c + hop <= c1; c += hop) {
      if (!L.vis[c] && !L.vis[c + hop]) { if (open) { ctx.stroke(); open = false; } continue; }
      const b = bin[Math.max(0, Math.round((z[c] + z[c + hop]) / 2 / R.q))];
      if (!open || b !== cur) {
        if (open) ctx.stroke();
        ctx.beginPath(); ctx.moveTo(X(c), y[c]); ctx.strokeStyle = mono ? '#7c8aa6' : COL[b]; cur = b; open = true;
      }
      ctx.lineTo(X(c + hop), y[c + hop]);
    }
    if (open) ctx.stroke();
    if (i > 0 && edge) contour(L, tab[i - 1], edge, c0, c1, X, lw);
    ctx.globalAlpha = 1;
  }
  if (fogA > 0 && fogZ) for (let d = R.d[0] / 1.0175; projY(d, fogZ - 45) < Y1; d /= 1.0175) fog(d, d * .0175, Y1 + 4);
  cost = performance.now() - t0;
}
// plastnica na višini H med dvema sosednjima črtama (marching squares)
function contour(A, B, H, c0, c1, X, lw) {
  ctx.beginPath(); let any = false;
  const p = [0, 0, 0, 0, 0, 0, 0, 0];
  for (let c = c0; c < c1; c++) {
    const a = A.z[c] - H, b = A.z[c + 1] - H, d = B.z[c] - H, e = B.z[c + 1] - H;
    if ((a > 0) === (b > 0) && (a > 0) === (d > 0) && (a > 0) === (e > 0)) continue;
    let n = 0;
    const add = (u, v, xu, yu, xv, yv) => { if ((u > 0) !== (v > 0)) { const t = u / (u - v); p[n++] = mix(xu, xv, t); p[n++] = mix(yu, yv, t); } };
    add(a, b, X(c), A.y[c], X(c + 1), A.y[c + 1]); add(b, e, X(c + 1), A.y[c + 1], X(c + 1), B.y[c + 1]);
    add(d, e, X(c), B.y[c], X(c + 1), B.y[c + 1]); add(a, d, X(c), A.y[c], X(c), B.y[c]);
    for (let j = 0; j + 3 < n; j += 4) { ctx.moveTo(p[j], p[j + 1]); ctx.lineTo(p[j + 2], p[j + 3]); any = true; }
  }
  if (any) { ctx.lineWidth = 2.6 * lw; ctx.strokeStyle = '#f4f8ff'; ctx.stroke(); }
}
function edgeLabel(r) {
  const el = $('edge'), H = edgeOf(r); el.hidden = true;
  if (!H) return;
  const vw = view.w / view.s, tx = view.x0 + vw * .8; let best = null;
  for (const L of tab) for (let c = 0; c < L.z.length - 1; c++) {
    if (!L.vis[c] || (L.z[c] > H) === (L.z[c + 1] > H)) continue;
    const x = R.x0 + c * R.dx, y = L.y[c];
    if (x < view.x0 + vw * .6 || x > view.x0 + vw * .9) continue;
    const g = Math.abs(x - tx) + L.d / 100;
    if (!best || g < best[0]) best = [g, x, y];
  }
  if (!best) return;
  el.textContent = (r.sneg != null ? 'Meja sneženja ' : 'Ničta izoterma ') + metres(H);
  el.hidden = false; place(el, best[1], best[2]);
  const half = el.offsetWidth / 2, x = parseFloat(el.style.left);
  el.style.left = Math.max(half + 6, Math.min(view.w - half - 6, x)) + 'px';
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
  for (const r of rows) for (const z of [366, 800, 1200, 1600, 2000, 2400]) { const t = tempAt(r, z); lo = Math.min(lo, t); hi = Math.max(hi, t); }
  lo = Math.floor(lo); hi = Math.ceil(hi);
  if (hi - lo < MIN_SPAN) { const m = Math.round((lo + hi) / 2); lo = m - MIN_SPAN / 2; hi = m + MIN_SPAN / 2; }
  dom = [lo, hi];
  $('lg-bar').style.background = `linear-gradient(90deg,${RAMP.map(([p, c]) => `rgb(${c}) ${p * 100}%`)})`;
  const pct = v => (v - lo) / (hi - lo) * 100, mid = lo < 0 && hi > 0 ? 0 : Math.round((lo + hi) / 2);
  $('lg-num').innerHTML = [lo, ...(pct(mid) > 14 && pct(mid) < 86 ? [mid] : []), hi].map(v => `<span style="left:${pct(v)}%">${whole(v)}</span>`).join('');
}
function verdict(r) {
  const j = r.c.indexOf(Math.max(...r.c)), up = tempAt(r, 1500);
  if (r.inv >= 1) return `Zgoraj je topleje kot v dolini. Po modelu je na dnu ${whole(r.c[0])}, na višini ${metres(r.z[j])} pa ${whole(r.c[j])}.`;
  if (r.c[0] - up < 2) return `Dolina in pobočja so skoraj enako topli. Po modelu je na dnu ${whole(r.c[0])}, na višini 1500 m pa ${whole(up)}.`;
  return `Z višino se hladi, kot je običajno. Po modelu je na dnu ${whole(r.c[0])}, na višini 1500 m pa ${whole(up)}.`;
}
function point(p) {
  $('st').hidden = !p; if (!p) return;
  $('st').classList.toggle('model', p.t == null);
  $('st-t').textContent = p.t != null ? dec(p.t) : whole(p.model);
  $('st-s').textContent = p.t != null ? p.sub : 'model, Rečica';
  const st = $('st'), chip = st.querySelector('.zr-chip');
  st.classList.toggle('left', parseFloat(st.style.left) + 17 + chip.offsetWidth > view.w - 6);   // ozek zaslon: oznaka na levi strani točke
}
function texts() {
  const i = Math.round(pos), r = rows[i], zivo = mode === 'zivo';
  $('verdict').textContent = verdict(r);
  $('when').textContent = zivo ? (i ? `Čez ${i} h: ${when(r.t)}` : `Zdaj: ${when(r.t)}`) : when(r.t);
  hr.setAttribute('aria-valuetext', $('when').textContent);
  // točka postaje: polna = izmerjeno, votla = model
  let m = null, sub;
  if (!zivo && r.izm != null) { m = r.izm; sub = 'izmerjeno, Rečica'; }
  if (zivo && !i && live) { m = live.t; sub = `izmerjeno ob ${clock(live.at)}`; }
  point(m != null ? {t: m, sub} : {model: r.c[0]});
  const dl = a => a.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  const meas = m != null ? [['Rečica, 366 m', dec(m)]] : [];
  if (zivo && !i && drsi) for (const [k, n] of [['gornji_grad', 'Gornji Grad, 428 m'], ['crnivec', 'Črnivec, 903 m']]) {
    const s = drsi[k]; if (s && s.temp_c != null && fresh(s.ts)) meas.push([n, dec(s.temp_c)]);
  }
  $('f-meas').innerHTML = dl(meas);
  $('f-meas-n').textContent = zivo && i ? 'Za prihodnje ure meritve ni. Točka na dnu je zato votla in kaže model.'
    : !meas.length ? 'Sveže meritve ta hip ni. Točka na dnu je zato votla in kaže model.'
    : zivo ? 'Rečica je naša postaja IREICA1, drugi dve sta cestni postaji DRSI.' : 'Urni zapis postaje IREICA1.';
  $('f-mod').innerHTML = dl([1500, 800, 366].map(z => [z === 366 ? 'Dno doline, 366 m' : z + ' m', whole(tempAt(r, z))]));
  const e = edgeOf(r), top = Math.max(...R.peaks.map(p => p.h));
  $('f-mod-n').textContent = e == null ? '' : r.sneg != null ? `Padavine so napovedane, meja sneženja je približno ${metres(e)}.`
    : e > top ? `Ničta izoterma je približno ${metres(e)}, nad vrhovi, zato roba na pobočju ni.` : `Ničta izoterma je približno ${metres(e)}.`;
  $('f-fog').textContent = r.megla ? `Narisana je do približno ${metres(r.megla)}, ker je zrak pri tleh po modelu skoraj nasičen, vetra je malo in nad dnom je inverzija. Izmerjena ni; dejanska meja je lahko precej nižja.`
    : 'Za to uro ni narisana, ker je podatki modela ne podpirajo. To ni zagotovilo, da je ne bo.';
  cv.setAttribute('aria-label', `Relief Zgornje Savinjske doline, ${when(r.t)}. ${verdict(r)}`);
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
  $('edge').hidden = true; $('st').hidden = true; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height);
  if (tab) { mono = true; draw(FLAT); point(live && {t: live.t, sub: `izmerjeno ob ${clock(live.at)}`}); }   // relief ostane, a brez barv temperature
  for (const id of ['f-meas', 'f-mod', 'f-meas-n', 'f-mod-n', 'f-fog', 'ticks', 'lg-num']) $(id).textContent = '';
}
async function choose(m) {
  if (playing) setPlay(false);
  cancelAnimationFrame(raf); mode = m; lowRes = mono = false;
  document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === m));
  let start = 0;
  if (m === 'zivo') {
    const i = F ? F.ure.findIndex(u => u.t === nowKey()) : -1;
    $('note').textContent = F ? `Napoved modela je bila prenesena ${when0(F.izdano)}.` : '';
    if (i < 0 || F.ure.length - i < 2) return fail(F ? 'Napoved je zastarela, zato je ne prikazujem.' + (compact ? '' : ' Primera spodaj delujeta.') : 'Napovedi ni mogoče naložiti. Poskusite znova pozneje.');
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
document.addEventListener('visibilitychange', () => { if (document.hidden) { if (playing) setPlay(false); } else measure(); });
if (compact) document.addEventListener('wx:obs', measure);
else setInterval(() => { if (!document.hidden) measure(); }, 5 * 60e3);

(async () => {
  const [r, f] = await Promise.allSettled([get(DIR + 'relief.json'), get(DIR + 'napoved.json')]);
  if (!r.value) return fail('Reliefa ni mogoče naložiti. Poskusite znova pozneje.');
  R = r.value; F = f.value; prepare(); layout();
  const g = F && F.pravila;
  if (g) $('rules').textContent = `Megla je sklep iz modela, ne meritev. Narišem jo, kadar je razlika do rosišča pri tleh največ ${g.rosisce_c}\u00a0°C, veter do ${g.veter_kmh}\u00a0km/h in inverzija vsaj ${String(g.inverzija_c).replace('.', ',')}\u00a0°C. Sega do prve modelske plasti, ki je toplejša od dna, zato je narisana meja zgornja ocena. Pragovi še niso preverjeni z opazovanji.`;
  let w = view.w;
  new ResizeObserver(() => { if (stage.clientWidth && stage.clientWidth !== w) { w = stage.clientWidth; layout(); if (rows.length) paint(true); else choose(mode); } }).observe(stage);
  const q = new URLSearchParams(location.search).get('dan');
  if (compact) return measure();
  await choose(q === 'inverzija' || q === 'obicajen' ? q : 'zivo');
  measure();
})();
})();
