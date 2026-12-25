/* /snezak/ -- koliko časa stoji snežak. Čisti izračun, isti v brskalniku, v generatorju (node) in v preizkusu.
   Energijska bilanca vsake kepe posebej: sonce, toplotno sevanje, topel zrak in veter, vlaga, dež. Brez umerjanja na pravih snežakih (stran to pove).
   Vreme: {t0: ura prvega koraka (ms UTC), dt: ure na korak, T, Td (°C), v (km/h, 10 m), dni, dif (W/m²), obl (%), dez (mm na korak), sneg (cm na korak)}. */
(function (g) {
  'use strict';
  var L = 334e3, RHO = 420, SIG = 5.67e-8, RAZM = [4, 3, 2], STIK = .92;   // kepe 4 : 3 : 2 (spodaj, sredina, glava); STIK: kepe so malo pogreznjene ena v drugo
  function nasicen(t) { return 6.112 * Math.exp(17.62 * t / (243.12 + t)); }
  // višina (m) -> polmeri kep (m)
  function kepe(vis) { var k = vis / (STIK * 18); return RAZM.map(function (r) { return k * r; }); }
  // položaj sonca: {v: višina °, az: azimut °} (približek NOAA, napaka pod 0,2°)
  function sonce(ms, lat, lon) {
    var d = ms / 864e5 - 10957.5, r = Math.PI / 180, M = (357.529 + .98560028 * d) * r, l = (280.459 + .98564736 * d + 1.915 * Math.sin(M) + .02 * Math.sin(2 * M)) * r, e = 23.439 * r;
    var ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l)), de = Math.asin(Math.sin(e) * Math.sin(l)), H = ((280.46062 + 360.98564737 * d + lon) % 360) * r - ra, f = lat * r;
    var h = Math.asin(Math.sin(f) * Math.sin(de) + Math.cos(f) * Math.cos(de) * Math.cos(H));
    return { v: h / r, az: (Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(f) - Math.tan(de) * Math.cos(f)) / r + 180 + 360) % 360 };
  }
  // obzorje: višina hriba (°) po azimutih 90, 100, … 270
  function zaHribom(s, ob) { if (s.v <= 0) return true; if (!ob) return false; var x = (s.az - 90) / 10; if (x < 0 || x > 18) return s.v < 3; var i = Math.min(17, Math.floor(x)); return s.v < ob[i] + (ob[i + 1] - ob[i]) * (x - i); }
  /* o: {vis (m), senca (bool), start (ms), lat, lon, ob, dT, alb, rho, veter} -> potek po urah in mejniki */
  function stopi(w, o) {
    var rho = (o.rho || 1) * RHO, R0 = kepe(o.vis), R = R0.slice(), C = [0, 0, 0], n = w.T.length, konec = w.t0 + n * w.dt * 36e5, svez = 1, voda0 = 0, pot = [], glava = null, vse = null, voda = 0, luza = 0, odeja = 30;   // odeja: mm vode v snegu okoli snežaka, samo za sliko
    var M = function (r) { return 4 / 3 * Math.PI * r * r * r * rho; }, m0 = M(R0[0]) + M(R0[1]) + M(R0[2]);
    var V = { sonce: 0, zrak: 0, dez: 0 };
    for (var ms = o.start; ms < konec; ms += 36e5) {
      var x = Math.max(0, (ms + 18e5 - w.t0) / 36e5 / w.dt - .5), i = Math.min(n - 1, Math.floor(x)), j = Math.min(n - 1, i + 1), f = Math.min(1, x - i), k = Math.min(n - 1, Math.floor((ms - w.t0) / 36e5 / w.dt));
      var q = function (a) { return a[i] + (a[j] - a[i]) * f; }, dni = 0, dn = (ms - w.t0) / 864e5;
      var T = q(w.T) + (o.dT || 0) * Math.min(3, .8 + .18 * Math.max(0, dn)), Td = Math.min(T, q(w.Td) + (o.dT || 0) * .7), s = sonce(ms + 18e5, o.lat, o.lon), rain = w.dez[k] / w.dt, sn = w.sneg[k] / w.dt;
      if (!o.senca && !zaHribom(s, o.ob)) dni = w.dni[k];
      var dif = q(w.dif) * (o.senca ? .5 : 1), obl = q(w.obl) / 100, u = Math.max(.3, q(w.v) / 3.6 * .5 * (o.veter || 1) * (o.senca ? .75 : 1)), TK = T + 273.15, ea = nasicen(Td);
      svez = sn > .15 ? Math.min(1, svez + sn * .5) : svez * (T > 0 ? .986 : .997);
      var alb = .52 + .26 * svez + (o.alb || 0), eps = Math.min(1, 1.24 * Math.pow(ea / TK, 1 / 7) * (1 + .22 * Math.pow(obl, 2.75)));
      if (o.senca) eps = (1 + eps) / 2;
      var Tg = (T > 0 ? T * .5 : T) + 273.15, LW = .5 * eps * SIG * Math.pow(TK, 4) + .5 * SIG * Math.pow(Tg, 4), SW = (1 - alb) * (dni / 4 + dif / 2 + (dni * Math.max(0, Math.sin(s.v * Math.PI / 180)) + dif) * .2), Q1 = 0;
      for (var b = 0; b < 3; b++) {
        var r = R[b]; if (r <= .012) { if (r > 0) voda += M(r); R[b] = 0; continue; }
        var Re = 2 * r * u / 1.36e-5, h = .0243 / (2 * r) * (2 + (.4 * Math.sqrt(Re) + .06 * Math.pow(Re, 2 / 3)) * .87);
        var Hz = h * T, E = h * 1.6 * (ea - 6.112), D = 4186 * Math.max(0, T) * rain / 3600 / 4, Q = SW + .98 * (LW - SIG * Math.pow(273.15, 4)) + Hz + E + D;
        if (Q <= 0) { C[b] = Math.min(C[b] - Q * 3600, rho * r / 3 * (2100 * Math.max(0, -T) + .03 * L)); var e2 = h * 1.6 * (ea - nasicen(Math.min(0, T))); if (e2 < 0) R[b] = r + e2 * 3600 / 2.83e6 / rho; continue; }
        var J = Q * 3600, a = Math.min(J, C[b]); C[b] -= a; J -= a; var dr = Math.min(r, J / (rho * L)), dm = M(r) - M(r - dr); R[b] = r - dr; voda += dm;
        if (J > 0) { var p = [Math.max(0, SW), Math.max(0, Hz) + Math.max(0, E) + Math.max(0, .98 * (LW - SIG * Math.pow(273.15, 4))), D], ps = p[0] + p[1] + p[2] || 1; V.sonce += dm * p[0] / ps; V.zrak += dm * p[1] / ps; V.dez += dm * p[2] / ps; }
      }
      var m = M(R[0]) + M(R[1]) + M(R[2]); odeja = Math.max(0, Math.min(60, odeja + sn * 1.43 - Math.max(0, T) * (.10 + rain * .05) - SW * .0022 * (T > -1 ? 1 : 0)));
      luza = (luza + voda - voda0) * .965; voda0 = voda;
      pot.push({ ms: ms + 36e5, R: R.slice(), m: m / m0, odeja: odeja, luza: luza, T: T, obl: obl, dez: rain, sneg: sn, v: q(w.v), sonce: s, dni: dni });
      if (!glava && R[2] <= R0[2] * .5) glava = ms + 36e5;
      if (R[0] <= .012) { vse = ms + 36e5; break; }
    }
    return { R0: R0, m0: m0, pot: pot, glava: glava, vse: vse, konec: konec, vzrok: V };
  }
  // najkrajši in najdaljši razumen izid: toplejše/hladnejše vreme, bolj/manj umazan in zbit sneg, veter
  function razpon(w, o) {
    var z = function (d) { var c = {}; for (var k in o) c[k] = o[k]; for (k in d) c[k] = d[k]; return stopi(w, c); };
    return { prej: z({ dT: 1, alb: -.08, rho: .85, veter: 1.3 }), sred: stopi(w, o), pozneje: z({ dT: -1, alb: .08, rho: 1.15, veter: .75 }) };
  }
  /* snezak/vreme.bin (tools/snezak_vreme.py) -> {osvezeno (ms), kraj(i) → vreme} */
  function beri(buf) {
    var d = new DataView(buf), n = d.getUint16(8, true), m = d.getUint16(10, true), dt = d.getUint8(12), t0 = d.getUint32(0, true) * 36e5; if (d.getUint8(13) !== 2 || buf.byteLength !== 16 + n * m * 8) throw new Error('vreme.bin');
    var B = new Uint8Array(buf, 16);
    return { osvezeno: d.getUint32(4, true) * 6e4, t0: t0, konec: t0 + n * dt * 36e5, krajev: m, kraj: function (i) {
      var w = { t0: t0, dt: dt, T: [], Td: [], v: [], dni: [], dif: [], obl: [], dez: [], sneg: [] };
      for (var s = 0, o = i * n, p = n * m; s < n; s++, o++) { var T = B[o] / 4 - 35; w.T.push(T); w.Td.push(T - B[o + p] / 10); w.v.push(B[o + 2 * p]); w.dni.push(B[o + 3 * p] * 4); w.dif.push(B[o + 4 * p] * 3); w.obl.push(B[o + 5 * p]); w.dez.push(B[o + 6 * p] / 10); w.sneg.push(B[o + 7 * p] / 10); }
      return w; } };
  }
  g.SnezakModel = { beri: beri, stopi: stopi, razpon: razpon, kepe: kepe, sonce: sonce, zaHribom: zaHribom, RHO: RHO };
  if (typeof module !== 'undefined') module.exports = g.SnezakModel;
})(typeof window !== 'undefined' ? window : globalThis);
