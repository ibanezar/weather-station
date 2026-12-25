// tools/vincenc_povzetek.mjs -- številke za besedilo /vincenc/ (isti izračun kot stran). Izpiše JSON; bere ga generate_vincenc_page.py.
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'vincenc'), V = createRequire(import.meta.url)(path.join(R, 'vincenc.js')), D = JSON.parse(fs.readFileSync(path.join(R, 'podatki.json')));
const lnF = [0]; for (let i = 1; i < 200; i++) lnF[i] = lnF[i - 1] + Math.log(i); const C = (n, k) => k < 0 || k > n ? -Infinity : lnF[n] - lnF[k] - lnF[n - k];
// Fisher, dvostransko: kako pogosto bi naključno razporejeni sončni dnevi dali vsaj tako veliko razliko
function fisher(a, b, c, d) { const n = a + b + c + d, p = x => Math.exp(C(a + b, x) + C(c + d, a + c - x) - C(n, a + c)), p0 = p(a); let s = 0; for (let x = 0; x <= a + c; x++) { const q = p(x); if (q <= p0 * (1 + 1e-9)) s += q; } return Math.min(1, s); }
const r = (x, y) => { const n = x.length, mx = x.reduce((a, b) => a + b) / n, my = y.reduce((a, b) => a + b) / n; let a = 0, b = 0, c = 0; for (let i = 0; i < n; i++) { a += (x[i] - mx) * (y[i] - my); b += (x[i] - mx) ** 2; c += (y[i] - my) ** 2; } return a / Math.sqrt(b * c); };
const kraji = D.kraji.map((q, k) => {
  const L = []; for (let l = 1966; l <= 2025; l++) { const z = V.leto(D, k, l); if (z.h !== null) L.push(z); }
  const s = L.filter(z => z.soncno), o = L.filter(z => !z.soncno), d = A => A.filter(z => z.dober).length, h = A => A.length ? A.reduce((a, z) => a + z.ocena - z.des, 0) / A.length : 0, vsi = q.sonce.filter(x => x !== null);
  return { ime: q.ime, dezela: q.dezela, let: L.length, soncnih: s.length, soncnihDobrih: d(s), oblacnih: o.length, oblacnihDobrih: d(o), p: fisher(d(s), s.length - d(s), d(o), o.length - d(o)), odmikSonce: h(s), odmikOblak: h(o), r: r(L.map(z => z.h), L.map(z => z.ocena - z.des)), povprecje: vsi.reduce((a, b) => a + b, 0) / vsi.length / 10, delezSoncnih: vsi.filter(x => x / 10 >= V.SONCNO).length / vsi.length, letVseh: vsi.length, konj: vsi.filter(x => x >= 3).length };
});
const pod = kraji.filter(k => k.dezela === 'Podravje'), M = []; for (let l = 1966; l <= 2025; l++) M.push(V.leto(D, 0, l));
const od = M.map(z => z.ocena - z.des), rast = {}; for (const k of ['t', 'sonce', 'pad']) { const v = D.rast[k], g = v.map((x, i) => i).filter(i => v[i] !== null); if (g.length < 50) continue; const dm = i => { const j = g.filter(x => Math.floor(x / 10) === Math.floor(i / 10)); return v[i] - j.reduce((a, x) => a + v[x], 0) / j.length; }; rast[k] = r(g.map(dm), g.map(i => od[i])); }
const L = z => ({ leto: z.leto, h: z.h, ur: V.ur(z.h), ocena: z.ocena, opis: z.opis, izid: z.izid });
console.log(JSON.stringify({ kraji, rast, leta: M.map(L), najboljsi: M.filter(z => z.ocena >= 4.8).map(L), najslabsi: M.filter(z => z.ocena - z.des <= -.7).map(L), manjka: M.filter(z => z.h === null).length + D.rast.t.filter(x => x === null).length, vsiPodravje: pod.length }));
