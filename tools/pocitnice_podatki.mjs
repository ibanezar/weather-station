#!/usr/bin/env node
/* Vreme med zimskimi počitnicami 2013–2026 za 292 krajev -> zimske-pocitnice/leta.json (za /zimske-pocitnice/). Enkratno, ročno, brez omrežja: vir je arhiv strani /rojstnodnevno-vreme/ (ERA5).
   Skupini in vrstni red: 8. člen Pravilnika o šolskem koledarju za osnovne šole (Uradni list RS 50/12, velja od šolskega leta 2012/13): zahod ima prvi teden, kadar se šolsko leto
   začne z liho letnico (sodo leto počitnic), sicer vzhod. Prvi teden se začne tretji ponedeljek v februarju, leta 2023 izjemoma 30. januarja (18.a člen).
   Zapis kraja: [ime, lat, lon, višina, prebivalci, stran (0 vzhod, 1 zahod), dnevi, drugi, tx]
     dnevi = 5 znakov na leto za svoj teden (pon–pet): koda 48 + ure sonca × 2 + 32 (vsaj 1 mm padavin) + 64 (sneg na tleh); drugi = 1 znak na leto: ure sonca v TUJEM tednu (48 + ure × 2);
     tx = 1 znak na leto: povprečje najvišjih temperatur (100 + °C). To je izračun, ne meritev. */
import fs from 'fs'; import zlib from 'zlib'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const KOR = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), req = createRequire(import.meta.url), R = req(path.join(KOR, 'rojstnodnevno-vreme/rojstni.js')), Q = req(path.join(KOR, 'zimske-pocitnice/pocitnice.js')), DAN = 864e5, OD = 2013, DO = 2026;
const ber = f => { const b = fs.readFileSync(path.join(KOR, f)); return new Uint8Array(b[0] === 31 ? zlib.gunzipSync(b) : b); }, js = f => JSON.parse(fs.readFileSync(path.join(KOR, f)));
const N = js('brez-sonca/naselja.json'), zahod = new Set(Object.values(js('data/pocitnice-obcine.json').zahod).flat()); if (zahod.size !== 80 || [...zahod].some(o => !N.obcine.includes(o))) throw new Error('občine');
const A = js('rojstnodnevno-vreme/kraji.json').kraji, S = js('snezak/kraji.json').kraji, celice = {}, raz = (q, k) => (q[2] - k[1]) ** 2 + ((q[3] - k[2]) * .69) ** 2;
const kraji = S.map(q => { const k = A.find(z => z[0] === q[0]); let b = null, d = 9; for (const n of N.n) { const e = raz(n, q) * (n[0] === q[0] ? .02 : 1); if (e < d) { d = e; b = n; } }
  const st = zahod.has(N.obcine[b[1]]) ? 1 : 0, D = R.odpri(celice[k[5]] ||= ber(`rojstnodnevno-vreme/v/${k[5]}.bin`), ber(`rojstnodnevno-vreme/t/${k[1]}.bin`)); let dn = '', dr = '', tx = '';
  const dan = t => { const u = new Date(t), w = R.dan(D, u.getUTCFullYear(), u.getUTCMonth() + 1, u.getUTCDate()); if (!w) throw new Error(k[0] + ' ' + u.toISOString()); return w; };
  for (let y = OD; y <= DO; y++) { const t = Q.teden(y, st), o = Q.teden(y, 1 - st); let s = 0, x = 0; for (let j = 0; j < 5; j++) { const w = dan(t + j * DAN); dn += String.fromCharCode(48 + Math.round(w.so * 2) + (w.rr >= 1 ? 32 : 0) + (w.odeja > 0 ? 64 : 0)); x += w.tx / 5; s += dan(o + j * DAN).so; } dr += String.fromCharCode(48 + Math.round(s * 2)); tx += String.fromCharCode(100 + Math.round(x)); }
  return [k[0], k[2], k[3], k[4], q[3], st, dn, dr, tx]; });
if (kraji.length !== 292) throw new Error('nepopolni podatki');
// prvi ali drugi teden: kolikokrat je bil od leta 1950 (isti datumi po pravilu) po vsej Sloveniji bolj sončen drugi
let dr = 0; const A2 = S.map(q => { const k = A.find(z => z[0] === q[0]); return R.odpri(celice[k[5]], ber(`rojstnodnevno-vreme/t/${k[1]}.bin`)); });
for (let y = 1950; y <= DO; y++) { const s = [0, 1].map(w => { let u = 0; for (const D of A2) for (let j = 0; j < 5; j++) { const t = new Date(Q.prvi(y) + (w * 7 + j) * DAN), v = R.dan(D, t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate()); u += v.so; } return u; }); if (s[1] > s[0]) dr++; }
fs.writeFileSync(path.join(KOR, 'zimske-pocitnice/leta.json'), JSON.stringify({ od: OD, do: DO, drugi: [dr, DO - 1949], kraji })); console.log('drugi teden bolj sončen:', dr, 'od', DO - 1949); console.log('✓ zimske-pocitnice/leta.json', fs.statSync(path.join(KOR, 'zimske-pocitnice/leta.json')).size, 'zahod', kraji.filter(k => k[5]).length);
for (let y = OD; y <= DO; y++) { const z = Q.izid({ od: OD, do: DO, kraji }, y); console.log(y, z.ur.map(v => v.toFixed(1)).join(' : '), ['vzhod', 'zahod'][z.zmaga]); }
