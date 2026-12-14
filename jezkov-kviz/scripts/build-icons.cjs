/* Enkratno (po potrebi): iz razvojne strani ?ikona zapiše public/icon-*.png in public/icon.svg.
 * Zagon: npm run dev (port 5199), nato node scripts/build-icons.cjs */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const BASE = process.argv[2] || 'http://localhost:5199/';
const OUT = path.join(__dirname, '..', 'public');
(async () => {
  const b = await chromium.launch();
  const jobs = [['icon-192.png', 192, 8], ['icon-512.png', 512, 8], ['icon-maskable-512.png', 512, 22], ['apple-touch-icon.png', 180, 8]];
  for (const [name, size, pad] of jobs) {
    const p = await b.newPage({ viewport: { width: size, height: size }, deviceScaleFactor: 1 });
    await p.goto(`${BASE}?ikona=${pad}`); await p.waitForSelector('#ikona svg'); await p.waitForTimeout(200);
    await p.screenshot({ path: path.join(OUT, name) }); await p.close();
  }
  const p = await b.newPage({ viewport: { width: 512, height: 512 } });
  await p.goto(`${BASE}?ikona=8`); await p.waitForSelector('#ikona svg');
  const inner = await p.$eval('#ikona svg', (e) => e.innerHTML);
  fs.writeFileSync(path.join(OUT, 'icon.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><rect width="200" height="200" rx="40" fill="#4F9D69"/><g transform="translate(16 -2) scale(.84)">${inner}</g></svg>`);
  await b.close();
  console.log('ikone zapisane');
})();
