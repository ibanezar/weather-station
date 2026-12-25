#!/usr/bin/env node
/* Svečnica (2. 2.) 1950–2026 za 292 krajev -> medved/leta.json (za /medved/). Enkratno, ročno, brez omrežja: vir je arhiv strani /rojstnodnevno-vreme/ (ERA5).
   Zapis na kraj: [ime, lat, lon, višina, prebivalci, h, a]; h = ure sonca 2. 2. (znak s kodo 48 + ure × 2), a = odstopanje povprečne temperature naslednjih 40 dni
   (3. 2. – 14. 3.) od povprečja istih dni v sosednjih letih (±7 let brez tega leta), znak s kodo 300 + desetinke °C. Sosednja leta zato, da segrevanje podnebja ne
   odloča namesto medveda. To je izračun, ne meritev. */
import fs from 'fs'; import zlib from 'zlib'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const KOR = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), req = createRequire(import.meta.url), R = req(path.join(KOR, 'rojstnodnevno-vreme/rojstni.js')), DAN = 864e5, OD = 1950, DO = 2026;
const ber = f => { const b = fs.readFileSync(path.join(KOR, f)); return new Uint8Array(b[0] === 31 ? zlib.gunzipSync(b) : b); }, js = f => JSON.parse(fs.readFileSync(path.join(KOR, f)));
const A = js('rojstnodnevno-vreme/kraji.json').kraji, S = js('snezak/kraji.json').kraji, celice = {};
const kraji = S.map(q => {                                     // vrstni red kot v snezak/kraji.json, ker je tak v napovedi snezak/vreme.bin
  const k = A.find(z => z[0] === q[0]);
  const D = R.odpri(celice[k[5]] ||= ber(`rojstnodnevno-vreme/v/${k[5]}.bin`), ber(`rojstnodnevno-vreme/t/${k[1]}.bin`)), T = []; let h = '';
  for (let y = OD; y <= DO; y++) { const z = R.dan(D, y, 2, 2); if (!z) throw new Error(k[0] + ' ' + y); h += String.fromCharCode(48 + Math.round(z.so * 2)); let s = 0;
    for (let d = 1; d <= 40; d++) { const u = new Date(Date.UTC(y, 1, 2) + d * DAN), w = R.dan(D, y, u.getUTCMonth() + 1, u.getUTCDate()); if (!w) throw new Error(k[0] + ' ' + u.toISOString()); s += (w.tn + w.tx) / 2; } T.push(s / 40); }
  const a = T.map((v, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - 7); j <= Math.min(T.length - 1, i + 7); j++) if (j !== i) { s += T[j]; n++; } return String.fromCharCode(300 + Math.round((v - s / n) * 10)); }).join('');
  return [k[0], k[2], k[3], k[4], q[3], h, a]; });
if (kraji.length !== 292) throw new Error('nepopolni podatki');
fs.writeFileSync(path.join(KOR, 'medved/leta.json'), JSON.stringify({ od: OD, do: DO, kraji })); console.log('✓ medved/leta.json', fs.statSync(path.join(KOR, 'medved/leta.json')).size);
