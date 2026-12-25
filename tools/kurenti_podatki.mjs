#!/usr/bin/env node
/* Zima na pustni torek 1950–2026 za 292 krajev -> kurenti/leta.json (za /kurenti/). Enkratno, ročno, brez omrežja: vir je arhiv strani /rojstnodnevno-vreme/ (ERA5).

   Zima v kraju: najvišja dnevna temperatura pod 5 °C ali vsaj 1 cm snega na tleh. Odejo iz ERA5-Land dopolni račun iz dnevnih padavin in temperature (taljenje 4 mm na
   stopinjo nad 0,5 °C; sneg pod okoli 1,5 °C; prag 7 mm vode), ker ERA5-Land v alpskih dolinah sneg pogosto zgreši. Preizkus na februarjih 1950–2026 (GHCN): ujemanje
   dni s snegom in brez Rateče 77 -> 92 %, Novo mesto 84 -> 90, Kočevje 85 -> 88, Postojna 88 -> 84. To je izračun, ne meritev.
   Zapis: t = najvišja temperatura (znak s kodo 300 + pol stopinje, navzdol), s = sneg na tleh (0/1), po en znak na leto; zadnje polje je čas prihoda kurentov (0 = Ptuj, 1 = najdlje). */
import fs from 'fs'; import zlib from 'zlib'; import path from 'path'; import { execFileSync } from 'child_process'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const KOR = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), req = createRequire(import.meta.url), R = req(path.join(KOR, 'rojstnodnevno-vreme/rojstni.js')), Q = req(path.join(KOR, 'kurenti/kurenti.js'));
const ber = f => { const b = fs.readFileSync(path.join(KOR, f)); return new Uint8Array(b[0] === 31 ? zlib.gunzipSync(b) : b); }, DAN = 864e5, OD = 1950, DO = 2026;
const A = JSON.parse(fs.readFileSync(path.join(KOR, 'rojstnodnevno-vreme/kraji.json'))).kraji, S = JSON.parse(fs.readFileSync(path.join(KOR, 'snezak/kraji.json'))).kraji, P = new Map(S.map(k => [k[0], k[3]]));
// doseg črte kurentov po smereh od Ptuja in relativni čas prihoda (0-1) v kraj; obris Slovenije je v modrem kanalu prvo-sonce/visine.webp
req(path.join(KOR, 'kurenti/prizor.js')); const PZ = globalThis.KurentiPrizor, MW = 1024, MH = 732, maska = execFileSync('python3', ['-c', 'import sys;from PIL import Image;i=Image.open(sys.argv[1]);assert i.size==(1024,732);sys.stdout.buffer.write(i.convert("RGB").getchannel(2).tobytes())', path.join(KOR, 'prvo-sonce/visine.webp')], { maxBuffer: 1e7 });
let dos = PZ.doseg((x, y) => { const i = Math.round((x - PZ.B[0]) / (PZ.B[2] - PZ.B[0]) * (MW - 1)), j = Math.round((PZ.B[3] - y) / (PZ.B[3] - PZ.B[1]) * (MH - 1)); return i >= 0 && j >= 0 && i < MW && j < MH && maska[j * MW + i] > 110; });
const naj = Math.max(...A.map(k => PZ.prihod(dos, PZ.wx(k[3]), PZ.wy(k[2])))); dos = dos.map(v => Math.round(v * naj * 100) / 100);   // zadnji kraj doseže črta pri 1
const kraji = A.map(k => {
  const D = R.odpri(ber(`rojstnodnevno-vreme/v/${k[5]}.bin`), ber(`rojstnodnevno-vreme/t/${k[1]}.bin`)); let t = '', s = '';
  for (let y = OD; y <= DO; y++) { const p = Q.pust(y); let w = 0, z = null;
    for (let d = Math.max(Date.UTC(1950, 0, 1), Date.UTC(y - 1, 9, 1)); d <= p; d += DAN) { const q = new Date(d), b = R.dan(D, q.getUTCFullYear(), q.getUTCMonth() + 1, q.getUTCDate()); if (!b) continue; z = b;
      const tm = (b.tn + b.tx) / 2, f = Math.min(1, Math.max(0, (2.7 - tm) / 2.4)); w = Math.max(0, w + b.rr * f - 4 * Math.max(0, tm - .5) - (tm > 0 ? b.rr * (1 - f) * .05 * tm : 0)); }
    t += String.fromCharCode(300 + Math.floor(z.tx * 2)); s += w >= 7 || z.odeja >= 1 ? 1 : 0; }
  return [k[0], k[2], k[3], k[4], P.get(k[0]) || 0, t, s, Math.round(Math.min(1, PZ.prihod(dos, PZ.wx(k[3]), PZ.wy(k[2]))) * 1e4) / 1e4]; });
if (kraji.length !== 292 || kraji.some(k => k[5].length !== DO - OD + 1)) throw new Error('nepopolni podatki');
fs.writeFileSync(path.join(KOR, 'kurenti/leta.json'), JSON.stringify({ od: OD, do: DO, doseg: dos, kraji }));
const del = Array.from({ length: DO - OD + 1 }, (_, i) => Math.round(kraji.filter(k => k[5].charCodeAt(i) < 310 || k[6][i] === '1').length / 2.92));
console.log('✓ kurenti/leta.json', fs.statSync(path.join(KOR, 'kurenti/leta.json')).size, '\n' + del.map((v, i) => OD + i + ':' + v).join(' '));
