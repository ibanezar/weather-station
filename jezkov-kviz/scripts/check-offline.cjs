/* Preverjanje delovanja brez povezave: naloži aplikacijo, počaka na service worker,
 * izklopi omrežje, osveži in odigra krog. Zagon: node scripts/check-offline.cjs [URL]
 * Potrebuje Playwright (globalno nameščen). */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO (aplikacija je zaklenjena z geslom)'); process.exit(1); }
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[390, 844], [844, 390]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, serviceWorkers: 'allow' });
    const p = await ctx.newPage();
    const errs = [];
    p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(URL);
    await p.waitForSelector('.lock-screen, .start');
    if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
    // počakaj, da je service worker aktiven in je predpomnilnik poln
    const ready = await p.evaluate(async () => {
      const reg = await navigator.serviceWorker.ready;
      await new Promise((r) => { if (navigator.serviceWorker.controller) r(); else navigator.serviceWorker.addEventListener('controllerchange', () => r()); setTimeout(r, 4000); });
      const keys = await caches.keys();
      let n = 0;
      for (const k of keys) n += (await (await caches.open(k)).keys()).length;
      return { scope: reg.scope, caches: keys.length, entries: n };
    });
    if (!ready.entries) bad(`${w}x${h}: predpomnilnik je prazen`);
    console.log(`${w}x${h}: sw ${ready.scope}, predpomnilnikov ${ready.caches}, datotek ${ready.entries}`);

    await ctx.setOffline(true);
    const failed = [];
    p.on('requestfailed', (r) => failed.push(r.url()));
    await p.reload();
    await p.waitForSelector('.start', { timeout: 15000 }).catch(() => bad(`${w}x${h}: brez povezave se po osvežitvi pokaže zaklep ali nič`));
    const offImgs = await p.evaluate(() => [...document.querySelectorAll('image')].length);
    if (!offImgs) bad(`${w}x${h}: brez povezave ni portretov`);
    await p.waitForSelector('button', { timeout: 5000 }).catch(() => bad(`${w}x${h}: brez povezave se stran ne naloži`));
    // pisava mora biti res naložena (Nunito iz predpomnilnika)
    const font = await p.evaluate(async () => { await document.fonts.ready; return [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family); });
    if (!font.some((f) => /Nunito/.test(f))) bad(`${w}x${h}: pisava Nunito brez povezave ni naložena`);

    // odigraj krog: IGRAJ → ŽIVALI → prva podkategorija → 5 vprašanj
    await p.click('.play'); await p.waitForTimeout(350);
    await p.click('.tiles-big .tile:first-child'); await p.waitForTimeout(350);
    await p.click('.subs-grid .tile:nth-child(1)'); await p.waitForTimeout(450);
    let answered = 0;
    for (let i = 0; i < 5; i++) {
      if (!(await p.$('.question'))) break;
      await p.evaluate(() => document.querySelectorAll('.ans').forEach((a) => a.click()));
      await p.waitForTimeout(1900);
      answered++;
    }
    if (!(await p.$('.result-card'))) bad(`${w}x${h}: po petih vprašanjih ni zaslona z rezultatom`);
    const imgFail = await p.evaluate(() => [...document.images].filter((i) => !i.complete || i.naturalWidth === 0).length);
    if (imgFail) bad(`${w}x${h}: ${imgFail} slik se ni naložilo`);
    if (failed.length) bad(`${w}x${h}: neuspele zahteve brez povezave: ${failed.slice(0, 3).join(', ')}`);
    if (errs.length) bad(`${w}x${h}: napake v konzoli: ${errs.slice(0, 3).join(' | ')}`);
    await ctx.close();
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
