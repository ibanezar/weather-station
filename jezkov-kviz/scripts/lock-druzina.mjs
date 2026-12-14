/* Zaklene družinske fotografije: private/druzina/<ključ>.webp -> public/druzina.enc (šifrirano z geslom).
 * Šifriranje: PBKDF2-SHA256 (600 000 ponovitev) -> AES-256-GCM. Brez gesla je datoteka neuporabna, zato jo je
 * varno hraniti v javnem repozitoriju; izvirne slike (private/) niso v gitu.
 * Zagon: JK_GESLO='...' node scripts/lock-druzina.mjs
 * Geslo se NE zapiše nikamor (ne v datoteko, ne v git). Za zamenjavo gesla znova zaženi z novim. */
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { webcrypto as crypto } from 'node:crypto';

const WHO = ['mojca', 'ema', 'filip', 'izak'];
const ITER = 600000;
const pw = process.env.JK_GESLO;
if (!pw || pw.length < 10) { console.error('NAPAKA: nastavi JK_GESLO (vsaj 10 znakov), npr. JK_GESLO=... node scripts/lock-druzina.mjs'); process.exit(1); }

const b64 = (u8) => Buffer.from(u8).toString('base64');
const salt = crypto.getRandomValues(new Uint8Array(16));
const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
const key = await crypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: ITER, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
const enc = async (bytes) => {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const data = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, bytes));
  return { iv: b64(iv), data: b64(data) };
};

const files = {};
for (const w of WHO) {
  const p = `private/druzina/${w}.webp`;
  if (!existsSync(p)) { console.error(`NAPAKA: manjka ${p}`); process.exit(1); }
  files[w] = await enc(readFileSync(p));
}
const out = { v: 1, iter: ITER, salt: b64(salt), check: await enc(new TextEncoder().encode('JEZKOV-KVIZ')), files };
writeFileSync('public/druzina.enc', JSON.stringify(out));
console.log(`OK: public/druzina.enc (${Math.round(JSON.stringify(out).length / 1024)} kB, ${WHO.length} slike)`);
