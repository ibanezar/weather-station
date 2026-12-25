// Povzetek za /rojstnodnevno-vreme/ (tabela krajev, pogosta vprašanja) z istimi funkcijami kot stran. Ročno po rojstni_podatki.py --zapisi.
import fs from 'fs'; import zlib from 'zlib'; import { createRequire } from 'module';
const R = createRequire(import.meta.url)('../rojstnodnevno-vreme/rojstni.js'), M = new URL('../rojstnodnevno-vreme/', import.meta.url), B = p => new Uint8Array(zlib.gunzipSync(fs.readFileSync(new URL(p, M))));
const K = JSON.parse(fs.readFileSync(new URL('kraji.json', M))).kraji, IZB = ['Ljubljana', 'Maribor', 'Celje', 'Kranj', 'Koper', 'Nova Gorica', 'Novo mesto', 'Velenje', 'Murska Sobota', 'Ptuj', 'Kočevje', 'Postojna', 'Bovec', 'Rečica ob Savinji'];
const iso = i => new Date(Date.UTC(1950, 0, 1) + i * 864e5).toISOString().slice(0, 10), md = k => R.izDneva(k).join('-'), out = [];
for (const ime of IZB) {
  const k = K.find(q => q[0] === ime); if (!k) throw new Error(ime);
  const D = R.odpri(B(`v/${k[5]}.bin`), B(`t/${k[1]}.bin`)), o = { ime };
  for (const w of ['sonce', 'dez', 'sneg']) { const a = R.koledar(D, k[2], w), m = Math.max(...a); o[w] = [md(a.indexOf(m)), +m.toFixed(3)]; }
  let a = 0, b = 0; for (let i = 1; i < D.n; i++) { if (D.tn[i] < D.tn[a]) a = i; if (D.tx[i] > D.tx[b]) b = i; }
  o.mraz = [iso(a), D.tn[a]]; o.vroc = [iso(b), D.tx[b]]; out.push(o); console.log(JSON.stringify(o));
}
fs.writeFileSync(new URL('izid.json', M), JSON.stringify({ kraji: out }));
