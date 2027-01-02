/* tools/elektrika_rezerva.mjs — rezervni prenos cen elektrike za /elektrika/ (elektrika-rezerva.yml).
 * Worker ga sproži, ko sam ne dobi cen niti od Energy-Charts niti od SMARD; GitHubov strežnik ima drug naslov IP. Zapiše data/elektrika.json.
 * Vira in preverjanje (licenca, cel dan) sta prava koda iz worker.js, ne kopija. Brez cen za danes stare datoteke ne povozi in konča z napako. */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8');
const a = src.indexOf('// ── Elektrika (/elektrika/)'), b = src.indexOf('// ── Migrenski alarm (Web Push');
if (a < 0 || b < a) throw new Error('blok Elektrika v worker.js ni najden');
const ctx = vm.createContext({ console, fetch, AbortController, setTimeout, clearTimeout });
vm.runInContext(src.slice(a, b) + '\nthis.W={EL_VIRI,_elPrenesi,_elLokalno};', ctx);

const z = ctx.W._elLokalno(Date.now());
const n = await ctx.W._elPrenesi(ctx.W.EL_VIRI, z.d, z.h >= 13);
fs.writeFileSync(path.join(ROOT, 'data', 'elektrika.json'), JSON.stringify({ generated_at: new Date().toISOString(), vir: n.vir, licenca: n.licenca, tocke: n.tocke }) + '\n');
console.log(`${z.d} ${z.h} h: ${n.vir}, ${n.tocke.length} cen${n.napaka ? ' (' + n.napaka + ')' : ''}`);
