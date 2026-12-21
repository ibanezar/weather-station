/*
 * tools/test_napovej_kartica.mjs — ROČNI preizkus kartice »Moja napoved« na /napovej/ (Playwright, Chromium).
 *
 * Model kartice (kartica(), najboljsiDvoboj()) pokriva tools/test_napovej.mjs v Nodu. Ta preizkus preveri še sam izris: stran zažene iz
 * repozitorija, v localStorage vsadi igralčeve napovedi (iz pravega napovej/krog.json), klikne »Ustvari kartico« in preveri
 *   1. kartice ni pod 3 razrešenimi dnevi (gumba ni, piše koliko dni še manjka),
 *   2. canvas je 1080 × 1350, ni prazen in na strani ni napake v skripti,
 *   3. na kartici ni nič od notranjih meritev (izris uporablja samo igralčeve vnose in zunanje meritve iz krog.json).
 * Slika gre v argument (privzeto kartica.png v trenutni mapi), da jo je mogoče pogledati.
 *
 * Zaženi:  node tools/test_napovej_kartica.mjs [izhod.png]
 */
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = process.argv[2] || 'kartica.png';
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png' };

let failed = 0;
function ok(name, cond, detail) {
  if (cond) { console.log(`  ✓ ${name}`); return; }
  failed++;
  console.log(`  ✗ ${name}${detail ? '  — ' + detail : ''}`);
}

const server = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]);
  if (p.endsWith('/')) p += 'index.html';
  const f = path.join(ROOT, p);
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;

const krog = JSON.parse(fs.readFileSync(path.join(ROOT, 'napovej', 'krog.json'), 'utf8'));
const dnevi = Object.keys(krog.razreseni).filter((d) => krog.razreseni[d].dejansko).sort();
const odmiki = [0.4, -0.8, 1.6, 0.2, 2.4, -0.3, 1.1, 0.6, -1.9];
function vnosi(n) {
  const v = {};
  dnevi.slice(-n).forEach((d, i) => {
    const dej = krog.razreseni[d].dejansko;
    const o = odmiki[i % odmiki.length];
    v[d] = { tmax: Math.round((dej.tmax + o) * 10) / 10, tmin: Math.round((dej.tmin - o / 2) * 10) / 10, dez: dej.dez || 0 };
  });
  return v;
}

async function odpri(browser, v, ime) {
  const page = await browser.newPage({ viewport: { width: 900, height: 900 } });
  const napake = [];
  page.on('pageerror', (e) => napake.push(String(e)));
  await page.addInitScript(([vn, im]) => {
    localStorage.setItem('meteorec-napovej-v1', JSON.stringify({ v: 1, vnosi: vn }));
    if (im) localStorage.setItem('meteorec-napovej-ime', im);
  }, [v, ime]);
  // zunanji viri (pisave, GTM) v testu niso potrebni
  await page.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort());
  await page.goto(`${base}/napovej/`, { waitUntil: 'load' });
  return { page, napake };
}

const browser = await chromium.launch();
try {
  console.log('\nPremalo dni');
  {
    const { page, napake } = await odpri(browser, vnosi(2), '');
    await page.waitForSelector('#np-kartica', { timeout: 8000 });
    ok('gumba za kartico ni pod 3 dnevi', (await page.$('#np-kartica-btn')) === null);
    const txt = await page.textContent('#np-kartica');
    ok('pove, koliko dni še manjka', /še 1 dan/.test(txt), txt.trim().slice(0, 120));
    ok('brez napake v skripti', napake.length === 0, napake.join(' | '));
    await page.close();
  }

  console.log('\nIzris kartice');
  {
    const { page, napake } = await odpri(browser, vnosi(9), 'Testni igralec');
    await page.waitForSelector('#np-kartica-btn', { timeout: 8000 });
    await page.click('#np-kartica-btn');
    await page.waitForSelector('#np-kartica-out:not([hidden])');
    const r = await page.evaluate(() => {
      const c = document.getElementById('np-kartica-canvas');
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      let razlicni = 0;
      for (let i = 0; i < d.length; i += 4 * 997) if (d[i] !== d[0] || d[i + 1] !== d[1]) razlicni++;
      return { w: c.width, h: c.height, razlicni, url: c.toDataURL('image/png') };
    });
    ok('canvas je 1080 × 1350 (4:5)', r.w === 1080 && r.h === 1350, `${r.w}×${r.h}`);
    ok('slika ni prazna', r.razlicni > 200, String(r.razlicni));
    ok('brez napake v skripti', napake.length === 0, napake.join(' | '));
    ok('gumba za prenos in deljenje sta na strani', (await page.$('#np-kartica-dl')) !== null && (await page.$('#np-kartica-share')) !== null);
    fs.writeFileSync(OUT, Buffer.from(r.url.split(',')[1], 'base64'));
    console.log(`  – slika: ${OUT}`);
    const izvor = fs.readFileSync(path.join(ROOT, 'napovej', 'napovej.js'), 'utf8');
    const del = izvor.slice(izvor.indexOf('function narisiKartico'), izvor.indexOf('function poveziKartico'));
    ok('izris ne bere notranjih meritev', !/indoor|tempinf|notranj/i.test(del));
    await page.close();
  }
} finally {
  await browser.close();
  server.close();
}
console.log(failed ? `\n${failed} test(ov) ni uspelo.\n` : '\nVsi testi so uspeli.\n');
process.exit(failed ? 1 : 0);
