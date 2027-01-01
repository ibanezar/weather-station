/* Zaklene družinske fotografije: private/druzina/<ključ>.webp -> public/druzina.enc (šifrirano z geslom).
 * Šifriranje: PBKDF2-SHA256 (600 000 ponovitev) -> AES-256-GCM. Brez gesla je datoteka neuporabna, zato jo je
 * varno hraniti v javnem repozitoriju; izvirne slike (private/) niso v gitu.
 * Zagon: JK_GESLO='...' node scripts/lock-druzina.mjs
 * MENJAVA GESLA: dodaj še JK_STARO='staro geslo'. Skripta v oblaku na novo zavije ključ skupne galerije (risb ne spreminja);
 * brez tega naprave z novim geslom ne bi več prišle do risb v oblaku. Če še ni skupne galerije, to pove in nadaljuje.
 * Geslo se NE zapiše nikamor (ne v datoteko, ne v git). Za zamenjavo gesla znova zaženi z novim. */
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { webcrypto as crypto } from 'node:crypto';

const WHO = ['mojca', 'ema', 'filip', 'izak'];
const ITER = 600000;
const pw = process.env.JK_GESLO;
if (!pw || pw.length < 10) { console.error('NAPAKA: nastavi JK_GESLO (vsaj 10 znakov), npr. JK_GESLO=... node scripts/lock-druzina.mjs'); process.exit(1); }

const starPack = existsSync('public/druzina.enc') ? JSON.parse(readFileSync('public/druzina.enc', 'utf8')) : null;
const staro = process.env.JK_STARO;
if (starPack && !staro && !process.env.JK_BREZ_GALERIJE) {
  console.error('NAPAKA: public/druzina.enc že obstaja. Dodaj JK_STARO="staro geslo" (tudi če je enako), da skupna galerija ostane dosegljiva, ali JK_BREZ_GALERIJE=1, če je nočeš ohraniti.');
  process.exit(1);
}
const b64 = (u8) => Buffer.from(u8).toString('base64');
const salt = crypto.getRandomValues(new Uint8Array(16));
const derive = async (geslo, sol, iterations) => crypto.subtle.deriveKey({ name: 'PBKDF2', salt: sol, iterations, hash: 'SHA-256' },
  await crypto.subtle.importKey('raw', new TextEncoder().encode(geslo), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
const key = await derive(pw, salt, ITER);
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
if (starPack && staro) await preklopiGalerijo();
writeFileSync('public/druzina.enc', JSON.stringify(out));
console.log(`OK: public/druzina.enc (${Math.round(JSON.stringify(out).length / 1024)} kB, ${WHO.length} slike)`);

/** Ključ galerije odvije s starim geslom in ga zavije z novim (glej src/logic/cloud.ts in /jk-risbe/kljuc v workerju). */
async function preklopiGalerijo() {
  const API = 'https://api.meteorec.si/jk-risbe/kljuc', d64 = (s) => new Uint8Array(Buffer.from(s, 'base64'));
  const sha = async (s) => Buffer.from(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s))).toString('hex');
  const zeton = async (k) => sha(`JEZKOV-KVIZ-GALERIJA:${b64(new Uint8Array(await crypto.subtle.exportKey('raw', k)))}`);
  const star = await derive(staro, d64(starPack.salt), starPack.iter);
  try { await crypto.subtle.decrypt({ name: 'AES-GCM', iv: d64(starPack.check.iv) }, star, d64(starPack.check.data)); } catch { console.error('NAPAKA: JK_STARO ni pravo staro geslo. Nič ni spremenjeno.'); process.exit(1); }
  const headers = { Authorization: `Bearer ${await zeton(star)}`, 'Content-Type': 'application/json', 'User-Agent': 'jezkov-kviz' };
  const r = await fetch(API, { headers });
  if (r.status === 404) { console.log('Skupne galerije še ni: ni kaj preklopiti.'); return; }
  if (!r.ok) { console.error(`NAPAKA: galerija ni dosegljiva (HTTP ${r.status}). Nič ni spremenjeno.`); process.exit(1); }
  const { w } = await r.json();
  const raw = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: d64(w.iv) }, star, d64(w.data)));
  const p = await fetch(API, { method: 'PUT', headers, body: JSON.stringify({ w: await enc(raw), novi: await sha(await zeton(key)) }) });
  if (!p.ok) { console.error(`NAPAKA: preklop ni uspel (HTTP ${p.status}). Nič ni spremenjeno.`); process.exit(1); }
  console.log('OK: skupna galerija uporablja novo geslo. Takoj objavi novo public/druzina.enc: do takrat naprave v oblak ne morejo.');
}
