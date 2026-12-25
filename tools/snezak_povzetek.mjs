// tools/snezak_povzetek.mjs -- številke za besedilo /snezak/ (JSON na izhod): 1,5 m visok snežak na soncu, postavljen ob uri osvežitve napovedi. Isti model kot stran.
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const req = createRequire(import.meta.url), D = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'snezak');
const M = req(path.join(D, 'model.js')), S = req(path.join(D, 'snezak.js')), b = fs.readFileSync(path.join(D, 'vreme.bin'));
const W = M.beri(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), K = S.kraji(JSON.parse(fs.readFileSync(path.join(D, 'kraji.json'), 'utf8')));
if (K.length !== W.krajev) throw new Error('vreme.bin in kraji.json nista usklajena');
const start = Math.floor(W.osvezeno / 36e5) * 36e5, mx = (W.konec - start) / 864e5, kr = ms => { const d = S.lok(ms); return `${d.getUTCDate()}. ${d.getUTCMonth() + 1}.`; };
const L = S.povsod(W, K, { vis: 1.5, start }).map(z => ({ ime: z.k.ime, slug: z.k.slug, m: z.k.m, d: z.dni, gora: S.GORE.test(z.k.ime), dni: z.dni >= mx - .05 ? 'več kot ' + Math.floor(mx) : S.st(z.dni), do: z.g ? kr(z.g) : 'pozneje', kratko: z.g ? 'do ' + S.dan(z.g) : 'vsaj do ' + S.dan(W.konec) }));
const N = L.filter(k => !k.gora).sort((a, b) => b.d - a.d || b.m - a.m), d = S.lok(start);
console.log(JSON.stringify({ datum: d.toISOString().slice(0, 10), osvezeno: new Date(W.osvezeno).toISOString().slice(0, 19) + '+00:00', danes: S.dan(start), meje: S.MEJE, barve: S.BARVE, kraji: L, naj: N.slice(0, 8), najm: N.slice(-8).reverse() }));
