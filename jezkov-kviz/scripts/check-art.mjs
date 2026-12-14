/* Preveri, da ima vsako vprašanje obstoječe sličice (vprašanje in odgovori). Zagon: node scripts/check-art.mjs */
import { rolldown } from 'rolldown';
import { pathToFileURL } from 'node:url';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const dir = mkdtempSync(join(resolve('.'), '.tmp-art-'));
const entry = join(dir, 'entry.ts');
const out = join(dir, 'a.mjs');
const root = resolve('.');
writeFileSync(entry, `export { artExists } from ${JSON.stringify(root + '/src/art/art.tsx')}; export { default as raw } from ${JSON.stringify(root + '/src/data/vprasanja.json')};`);
const bundle = await rolldown({ input: entry, platform: 'node', external: ['react', 'react/jsx-runtime'], logLevel: 'silent' });
await bundle.write({ file: out, format: 'esm' });
const { artExists, raw } = await import(pathToFileURL(out).href);
let bad = 0;
for (const q of raw) {
  if (q.a.length !== 3 || q.ap.length !== 3) { console.log('NAPAKA', q.id, 'ni treh odgovorov'); bad++; }
  for (const c of [q.qp, ...q.ap]) if (!artExists(c)) { console.log('NAPAKA', q.id, 'manjka sličica', c); bad++; }
  for (const t of [q.q, ...q.a]) if (/[a-zčšž]/.test(t)) { console.log('NAPAKA', q.id, 'male črke', t); bad++; }
}
rmSync(dir, { recursive: true, force: true });
console.log(bad ? `KONEC: ${bad} napak` : `KONEC: vse v redu (${raw.length} vprašanj)`);
process.exit(bad ? 1 : 0);
