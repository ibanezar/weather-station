import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

/** Po gradnji zapiše dist/sw.js: vse datoteke gradnje gredo v predpomnilnik ob prvem obisku,
 *  nato aplikacija (pisave, slike, vprašanja) deluje brez povezave. Ime predpomnilnika je
 *  izpeljano iz vsebine, zato nova gradnja samodejno zamenja staro. */
function offlineSw(): Plugin {
  let outDir = 'dist';
  const walk = (d: string): string[] => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
  return {
    name: 'jezkov-offline-sw',
    apply: 'build',
    configResolved(c) { outDir = c.build.outDir; },
    closeBundle() {
      const files = walk(outDir).map((f) => relative(outDir, f).split('\\').join('/')).filter((f) => f !== 'sw.js').sort();
      const hash = createHash('sha256');
      for (const f of files) hash.update(f).update(readFileSync(join(outDir, f)));
      const cache = `jezkov-kviz-${hash.digest('hex').slice(0, 12)}`;
      const sw = `/* Samodejno ustvarjeno ob gradnji (vite.config.ts). */
const CACHE = ${JSON.stringify(cache)};
const FILES = ${JSON.stringify(['./', ...files.map((f) => './' + f)])};
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('jezkov-kviz-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== self.location.origin) return;
  e.respondWith(caches.match(r, { ignoreSearch: true, ignoreVary: true }).then((hit) => hit || (r.mode === 'navigate' ? caches.match('./index.html') : fetch(r))));
});
`;
      writeFileSync(join(outDir, 'sw.js'), sw);
    },
  };
}

/** Aplikacija je zasebna: brez public/druzina.enc (zaklep z geslom) se gradnja ustavi, da je ne objavimo odklenjene.
 *  Za namerno odprto gradnjo: JK_ALLOW_OPEN=1. */
function requireLock(): Plugin {
  return {
    name: 'jezkov-require-lock',
    apply: 'build',
    buildStart() {
      if (!existsSync('public/druzina.enc') && !process.env.JK_ALLOW_OPEN) {
        throw new Error('Manjka public/druzina.enc (zaklep z geslom). Zaženi: JK_GESLO=... node scripts/lock-druzina.mjs (izvirne slike so v private/druzina/). Za odprto gradnjo: JK_ALLOW_OPEN=1.');
      }
    },
  };
}

export default defineConfig({
  // Relativna pot: gradnja deluje iz katere koli podmape.
  base: './',
  plugins: [react(), requireLock(), offlineSw()],
  build: { target: 'es2022', sourcemap: false },
});
