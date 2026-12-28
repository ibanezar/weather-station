/* Čisti izračuni za poskus »Dolina«: sonce, obzorje, nebo, krivulja po urah, stavek. Brez DOM-a, zato jih
   tools/test_lab_dolina.mjs požene neposredno. Pravilo »sonce je vidno« je isto kot v tools/sonce_horizont.py. */
(function (g) {
  'use strict';
  const TZ = 'Europe/Ljubljana', H = 36e5, R = Math.PI / 180, LIMB = 0.833;
  const num = (x, d) => x == null || !isFinite(x) ? '–' : (x < 0 && Math.abs(x) >= 0.5 / 10 ** d ? '−' : '') + Math.abs(x).toFixed(d).replace('.', ',');
  const parts = t => Object.fromEntries(new Intl.DateTimeFormat('sv-SE', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t)).map(p => [p.type, p.value]));
  const dayKey = t => { const p = parts(t); return p.year + '-' + p.month + '-' + p.day; };
  const hourOf = t => +parts(t).hour;
  const clock = t => { const p = parts(t); return +p.hour + '.' + p.minute; };
  // polnoč lokalnega dne: poskusi oba zamika (CET, CEST)
  const midnight = key => { for (const o of ['+01:00', '+02:00']) { const t = Date.parse(key + 'T00:00:00' + o), p = parts(t); if (p.hour === '00' && dayKey(t) === key) return t; } return Date.parse(key + 'T00:00:00+01:00'); };
  const nextKey = key => dayKey(midnight(key) + 26 * H);

  function sun(t, lat, lon) {
    const d = t / 864e5 + 2440587.5 - 2451545, a = (357.529 + 0.98560028 * d) * R, q = 280.459 + 0.98564736 * d;
    const L = (q + 1.915 * Math.sin(a) + 0.02 * Math.sin(2 * a)) * R, e = (23.439 - 36e-8 * d) * R;
    const ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L)), de = Math.asin(Math.sin(e) * Math.sin(L));
    const ha = ((18.697374558 + 24.06570982441908 * d) * 15 + lon) * R - ra, la = lat * R;
    const alt = Math.asin(Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(ha));
    const az = Math.atan2(-Math.sin(ha), Math.tan(de) * Math.cos(la) - Math.sin(la) * Math.cos(ha)) / R;
    return { az: (az + 360) % 360, alt: alt / R };
  }
  function ridge(hz, az) { const n = hz.length; az = ((az % 360) + 360) % 360; const i = Math.floor(az), f = az - i; return hz[i % n] * (1 - f) + hz[(i + 1) % n] * f; }
  const visible = (s, hz) => s.alt + LIMB > Math.max(ridge(hz, s.az), 0);
  // prvi in zadnji trenutek sonca nad grebenom na dan `key`
  function sunDay(key, p) { const t0 = midnight(key), t1 = midnight(nextKey(key)); let a = null, b = null; for (let t = t0; t < t1; t += 6e4) if (visible(sun(t, p.lat, p.lon), p.horizon)) { if (a == null) a = t; b = t; } return a == null ? null : { from: a, to: b + 6e4 }; }

  // ── nebo ──
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mix = (a, b, f) => a.map((x, i) => x + (b[i] - x) * f);
  const css = c => 'rgb(' + c.map(Math.round).join(',') + ')';
  const lum = c => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const SKY = [[-16, '#0b1722', '#152a33'], [-7, '#1a3049', '#4d6780'], [-1, '#3f6484', '#e0ab84'], [5, '#6596b8', '#f0d5ac'], [14, '#7ba7c6', '#eceadb'], [50, '#76b0d8', '#e3ecea']].map(s => [s[0], hex(s[1]), hex(s[2])]);
  const INK = hex('#0f2723'), WHITE = [255, 255, 255];
  const wet = c => c >= 51 && c <= 99, snow = c => (c >= 71 && c <= 77) || c === 85 || c === 86;
  const cover = c => c == null ? 0.3 : c === 0 ? 0 : c === 1 ? 0.12 : c === 2 ? 0.35 : c === 3 ? 0.72 : c === 45 || c === 48 ? 0.85 : 0.95;
  function skyColors(alt, code) {
    let i = 0; while (i < SKY.length - 2 && alt > SKY[i + 1][0]) i++;
    const f = Math.min(1, Math.max(0, (alt - SKY[i][0]) / (SKY[i + 1][0] - SKY[i][0])));
    let top = mix(SKY[i][1], SKY[i + 1][1], f), bot = mix(SKY[i][2], SKY[i + 1][2], f);
    const day = Math.min(1, Math.max(0, (alt + 8) / 16)), k = cover(code), rain = wet(code) && !snow(code);
    top = mix(top, mix(hex('#131c22'), hex(rain ? '#526772' : '#9fb0b7'), day), k); bot = mix(bot, mix(hex('#222f36'), hex(rain ? '#8fa3a8' : '#d3dad8'), day), k);
    // besedilo leži na zgornjih dveh tretjinah neba: izberi boljšo barvo, nato nebo premakni do kontrasta 4,6 : 1
    const worst = ink => Math.min(...[0, 0.35, 0.66].map(x => contrast(ink, mix(top, bot, x))));
    const ink = worst(INK) >= worst(WHITE) ? INK : WHITE, to = ink === INK ? WHITE : [0, 0, 0];
    for (let n = 0; n < 30 && worst(ink) < 4.6; n++) { top = mix(top, to, 0.04); bot = mix(bot, to, 0.04); }
    return { top, bot, ink, worst: worst(ink) };
  }

  // ── krivulja: Open-Meteo po urah, prilagojena meritvi in MTR, da ima ista ura povsod isto vrednost ──
  function hours(om) { const o = (om.utc_offset_seconds || 0) * 1e3, h = om.hourly; return h.time.map((s, i) => ({ t: Date.parse(s + ':00Z') - o, key: s.slice(0, 10), raw: h.temperature_2m[i], v: h.temperature_2m[i], mm: h.precipitation[i] || 0, pp: h.precipitation_probability[i], code: h.weather_code[i], night: !!h.is_day && h.is_day[i] === 0 })).filter(x => x.raw != null); }
  function correct(hrs, mtrDays, now, meas) {
    const A = [];
    if (meas != null) { let i = -1; hrs.forEach((h, j) => { if (h.t <= now) i = j; }); if (i >= 0 && i < hrs.length - 1) { const f = (now - hrs[i].t) / (hrs[i + 1].t - hrs[i].t); A.push([now, meas - (hrs[i].raw + (hrs[i + 1].raw - hrs[i].raw) * f)]); } }
    const lim = {}, today = dayKey(now);
    (mtrDays || []).forEach(d => {
      if (d.date <= today || d.tmin == null || d.tmax == null) return; const D = hrs.filter(h => h.key === d.date); if (D.length < 20) return;
      const lo = D.reduce((a, b) => b.raw < a.raw ? b : a), hi = D.reduce((a, b) => b.raw > a.raw ? b : a); if (lo === hi) return;
      lim[d.date] = d; A.push([lo.t, d.tmin - lo.raw], [hi.t, d.tmax - hi.raw]);
    });
    A.sort((a, b) => a[0] - b[0]); if (!A.length) return hrs;
    A.push([A[A.length - 1][0] + 12 * H, 0]);
    return hrs.map(h => {
      if (h.t < now) return h; let off = 0;
      if (h.t <= A[0][0]) off = A[0][1]; else for (let j = 0; j < A.length - 1; j++) if (h.t <= A[j + 1][0]) { const f = (h.t - A[j][0]) / ((A[j + 1][0] - A[j][0]) || 1); off = A[j][1] + (A[j + 1][1] - A[j][1]) * f; break; }
      let v = h.raw + off; const L = lim[h.key]; if (L) v = Math.min(L.tmax, Math.max(L.tmin, v)); return Object.assign({}, h, { v });
    });
  }

  // ── stavek ── vrednost z žigom T velja za uro pred T; dež šteje od verjetnosti 50 % (kot hitra vprašanja na naslovnici)
  const isWet = h => h.mm >= 0.1 && (h.pp == null || h.pp >= 50);
  const deg = (a, b) => Math.round(a) === Math.round(b) ? 'okoli ' + num(a, 0) + '\u00a0°C' : 'od ' + num(a, 0) + ' do\u00a0' + num(b, 0) + '\u00a0°C';
  function sentence(hrs, mtrDays, now, rate, temp) {
    const key = dayKey(now), tm = nextKey(key), ahead = hrs.filter(h => h.t > now), today = ahead.filter(h => h.t <= midnight(tm)), h0 = hourOf(now);
    if (!ahead.length) return ''; let a;
    const kind = h => snow(h.code) ? 'sneg' : 'dež';
    if (rate > 0) { const e = ahead.find(h => !(h.mm >= 0.1)); a = (temp != null && temp <= 1 ? 'Padavine' : 'Dež') + (e && e.t - H > now ? ' do približno ' + clock(e.t - H) + '.' : '.'); }
    else { const w = today.find(isWet); if (!w) a = h0 < 12 ? 'Danes suho.' : h0 < 18 ? 'Do noči suho.' : 'Do polnoči suho.'; else if (w.t - H <= now + H / 2) a = 'Kmalu ' + kind(w) + '.'; else a = 'Suho do približno ' + clock(w.t - H) + ', nato ' + kind(w) + '.'; }
    const D = hrs.filter(h => h.key === tm); if (D.length < 20) return a;
    const m = (mtrDays || []).find(d => d.date === tm), v = D.map(h => h.v), lo = m ? m.tmin : Math.min(...v), hi = m ? m.tmax : Math.max(...v), W = D.filter(isWet), mm = W.reduce((s, h) => s + h.mm, 0);
    return a + ' Jutri ' + (mm >= 1 ? (W.filter(h => snow(h.code)).length > W.length / 2 ? 'sneg, ' : 'dež, ') : '') + deg(lo, hi) + '.';
  }

  // ── kartice pod prizorom ──
  const DIR = ['sever', 'severovzhod', 'vzhod', 'jugovzhod', 'jug', 'jugozahod', 'zahod', 'severozahod'], dir = d => d == null ? '' : DIR[Math.round(d / 45) % 8];
  const wx = (c, night) => { const n = night ? 'night' : 'day';
    return c == null ? ['cloudy', ''] : c === 0 ? ['clear-' + n, 'Jasno'] : c === 1 ? ['partly-cloudy-' + n, 'Pretežno jasno'] : c === 2 ? ['partly-cloudy-' + n, 'Delno oblačno'] : c === 3 ? ['overcast', 'Oblačno'] : c === 45 || c === 48 ? ['fog-' + n, 'Megla'] : c <= 57 ? ['drizzle', 'Rosenje'] : c === 66 || c === 67 ? ['sleet', 'Leden dež'] : c === 61 ? ['overcast-drizzle', 'Rahel dež'] : c === 63 ? ['rain', 'Dež'] : c === 65 ? ['rain', 'Močan dež'] : c <= 77 ? ['snow', c === 71 ? 'Rahel sneg' : 'Sneg'] : c <= 82 ? ['partly-cloudy-' + n + '-rain', 'Plohe'] : c <= 86 ? ['partly-cloudy-' + n + '-snow', 'Snežne plohe'] : ['thunderstorms-' + n + '-rain', 'Nevihte']; };
  const TC = [[-12, '#b9d4ff'], [0, '#8ab4ff'], [8, '#7fd6b4'], [15, '#cfe58a'], [22, '#ffd25e'], [30, '#ff9a63'], [37, '#ff6f61']].map(q => [q[0], hex(q[1])]);
  const tcol = v => { let i = 0; while (i < TC.length - 2 && v > TC[i + 1][0]) i++; return css(mix(TC[i][1], TC[i + 1][1], Math.min(1, Math.max(0, (v - TC[i][0]) / (TC[i + 1][0] - TC[i][0]))))); };
  // hitri odgovori za naslednjih 24 ur; »hot« je pojav, ki se res obeta
  function quick(hrs, mtrDays, now, rate) {
    const L = hrs.filter(h => h.t > now && h.t <= now + 24 * H); if (L.length < 12) return [];
    const today = dayKey(now), day = t => dayKey(t) === today ? 'danes' : 'jutri', at = t => day(t) + ' ob ' + clock(t), out = [], mo = +today.slice(5, 7);
    const w = L.find(isWet), pp = Math.max(...L.map(h => h.pp || 0)); let r;
    if (rate > 0) r = { big: 'Zdaj dežuje', when: num(rate, 1) + '\u00a0mm/h na postaji', hot: 1 };
    else if (!w) r = { big: 'Ne kaže', when: 'v naslednjih 24 urah', note: 'verjetnost do ' + num(pp, 0) + '\u00a0%' };
    else { let e = L.indexOf(w), mm = 0; while (e < L.length && L[e].mm >= 0.1) mm += L[e++].mm; const st = w.t - H; r = { big: st <= now + H / 2 ? 'Kmalu' : at(st), when: 'do ' + (e < L.length ? 'približno ' + clock(L[e - 1].t) : 'konca dneva ali dlje'), note: 'približno ' + num(mm, mm < 10 ? 1 : 0) + '\u00a0mm', hot: 1 }; }
    const rain = Object.assign({ id: 'dez', title: w && snow(w.code) ? 'Sneg' : 'Dež' }, r);
    if (mo >= 5 && mo <= 9) {
      const x = L.reduce((a, b) => b.v > a.v ? b : a), s = L.find(h => h.code >= 95); out.push({ id: 'vrocina', title: 'Najtopleje', big: num(x.v, 0) + '\u00a0°C', when: at(x.t), note: x.v >= 30 ? 'vroč dan' : '', hot: x.v >= 30 }, rain, { id: 'nevihta', title: 'Nevihta', big: s ? 'Možna' : 'Ne kaže', when: s ? at(s.t - H) : 'v naslednjih 24 urah', hot: !!s });
    } else {
      const x = L.reduce((a, b) => b.v < a.v ? b : a), m = (mtrDays || []).find(d => d.date === dayKey(x.t) && d.date > today), f = L.filter(h => h.code === 45 || h.code === 48);
      out.push({ id: 'zmrzal', title: x.v <= 0 ? 'Zmrzal' : 'Najhladneje', big: num(x.v, 0) + '\u00a0°C', when: at(x.t), note: m && m.p_frost != null ? 'MTR: možnost zmrzali ' + num(m.p_frost * 100, 0) + '\u00a0%' : '', hot: x.v <= 0 }, rain, { id: 'megla', title: 'Megla', big: f.length ? 'Možna' : 'Ne kaže', when: f.length ? at(f[0].t - H) : 'v naslednjih 24 urah', note: 'vidljivosti ne merimo', hot: f.length > 0 });
    }
    return out;
  }
  // dnevi od jutri: temperature MTR, kjer jih ima, sicer Open-Meteo; količina dežja je vedno Open-Meteo
  function days(om, mtrDays, now) {
    const today = dayKey(now), D = om.daily; return D.time.map((k, i) => { const m = (mtrDays || []).find(d => d.date === k && d.tmax != null && d.tmin != null); return { key: k, code: D.weather_code[i], hi: m ? m.tmax : D.temperature_2m_max[i], lo: m ? m.tmin : D.temperature_2m_min[i], mm: D.precipitation_sum[i], pp: m && m.pop != null ? m.pop * 100 : D.precipitation_probability_max[i], mtr: !!m }; }).filter(d => d.key > today && d.hi != null && d.lo != null).slice(0, 7);
  }
  // luna: razlika ekliptičnih dolžin z glavnimi popravki; faza 0 mlaj, 180 polna
  function elong(t) { const d = t / 864e5 + 2440587.5 - 2451545, D = 297.8502 + 12.19074912 * d, M = 357.5291 + 0.98560028 * d, P = 134.9634 + 13.06499295 * d, F = 93.2721 + 13.22935024 * d, s = x => Math.sin(x * R); return (((D + 6.289 * s(P) - 1.274 * s(P - 2 * D) + 0.658 * s(2 * D) + 0.214 * s(2 * P) - 0.186 * s(M) - 0.114 * s(2 * F) - 1.915 * s(M)) % 360) + 360) % 360; }
  function moon(t) {
    const e = elong(t), pct = (1 - Math.cos(e * R)) / 2 * 100, next = a => { let p = (elong(t) - a + 360) % 360; for (let k = 1; k < 31 * 24; k++) { const q = (elong(t + k * H) - a + 360) % 360; if (q < p - 180) return t + k * H; p = q; } return null; };
    const nm = e < 7 || e > 353 ? 'Mlaj' : e < 84 ? 'Rastoči srp' : e < 96 ? 'Prvi krajec' : e < 173 ? 'Rastoča luna' : e <= 187 ? 'Polna luna' : e < 264 ? 'Pojemajoča luna' : e <= 276 ? 'Zadnji krajec' : 'Pojemajoči srp';
    return { e, pct, name: nm, full: next(180), fresh: next(0) };
  }
  // mesec do včeraj proti istim dnem v prejšnjih letih (leto šteje, če ima vsaj 80 % dni)
  function month(hist, today) {
    const y = +today.slice(0, 4), mm = today.slice(5, 7), dd = +today.slice(8), last = dd - 1; if (last < 3) return null;
    const get = yr => { const a = []; for (let d = 1; d <= last; d++) { const v = hist[yr + '-' + mm + '-' + String(d).padStart(2, '0')]; if (v && v.tempAvg != null) a.push(v); } return a.length >= Math.max(3, last * 0.8) ? { avg: a.reduce((s, v) => s + v.tempAvg, 0) / a.length, mm: a.reduce((s, v) => s + (v.precipTotal || 0), 0), hi: Math.max(...a.map(v => v.tempHigh)), lo: Math.min(...a.map(v => v.tempLow)), n: a.length } : null; };
    const cur = get(y), prev = []; for (let k = 2019; k < y; k++) { const g = get(k); if (g) prev.push(Object.assign({ y: k }, g)); } if (!cur || prev.length < 3) return cur ? { cur, prev, last } : null;
    return { cur, prev, last, avg: prev.reduce((s, p) => s + p.avg, 0) / prev.length, mm: prev.reduce((s, p) => s + p.mm, 0) / prev.length, rank: 1 + prev.filter(p => p.avg > cur.avg).length };
  }
  // razredi evropskega indeksa za PM2,5
  const pm = v => v == null ? '' : v <= 10 ? 'dober zrak' : v <= 20 ? 'sprejemljiv zrak' : v <= 25 ? 'zmeren zrak' : v <= 50 ? 'slab zrak' : v <= 75 ? 'zelo slab zrak' : 'izredno slab zrak';
  g.Dolina = { H, num, dayKey, hourOf, clock, midnight, nextKey, sun, ridge, visible, sunDay, skyColors, css, mix, wet, snow, cover, hours, correct, sentence, isWet, contrast, dir, wx, tcol, quick, days, moon, month, pm };
})(typeof window === 'undefined' ? globalThis : window);
