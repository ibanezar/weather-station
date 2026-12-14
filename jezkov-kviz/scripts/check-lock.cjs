/* Preverjanje zaklepa: napačno geslo, pravilno geslo, zapomni si napravo, ponovno zaklepanje, šifrirane slike.
 * Zagon: JK_GESLO='...' node scripts/check-lock.cjs [URL]   (potrebuje Playwright, preview na 4174) */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO'); process.exit(1); }
let fails = 0; const bad = (m) => { fails++; console.log('NAPAKA', m); };

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[390, 844], [844, 390], [820, 1180]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const p = await ctx.newPage(); const errs = [];
    p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
    await p.goto(URL); await p.waitForSelector('.lock-screen');
    if (await p.$('.start')) bad(`${w}x${h}: aplikacija je vidna za zaklepom`);
    const lowercase = await p.evaluate(() => { const out = []; const wk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = wk.nextNode())) { const t = n.textContent.trim(); if (t && /[a-zčšž]/.test(t)) out.push(t); } return out; });
    if (lowercase.length) bad(`${w}x${h}: male črke na zaklepu: ${lowercase}`);
    // geometrija zaklepa: gumbi >= 80 px in znotraj zaslona
    const geo = await p.evaluate(() => [...document.querySelectorAll('button, input')].map((e) => { const r = e.getBoundingClientRect(); return [e.className, r.width, r.height, r.left, r.top, r.right, r.bottom, innerWidth, innerHeight]; }));
    for (const [c, bw, bh, l, t, r, bo, iw, ih] of geo) { if (bw < 79.5 || bh < 79.5) bad(`${w}x${h}: ${c} ${Math.round(bw)}x${Math.round(bh)} < 80`); if (l < -1 || t < -1 || r > iw + 1 || bo > ih + 1) bad(`${w}x${h}: ${c} izven zaslona`); }
    await p.screenshot({ path: `/tmp/claude-0/s/209096958288/scratchpad/lock-${w}x${h}.png` });
    await p.fill('.lock-input', 'napacno-geslo-123'); await p.click('.lock-go'); await p.waitForSelector('.lock-msg:has-text("NAPAČNO GESLO")', { timeout: 15000 });
    if (!(await p.$('.lock-screen'))) bad(`${w}x${h}: napačno geslo je odklenilo`);
    // brez shranjenega ključa po napačnem geslu
    if (await p.evaluate(() => localStorage.getItem('jezkov-kviz-kljuc'))) bad(`${w}x${h}: napačno geslo je shranilo ključ`);
    await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 15000 });
    // slike so odšifrirane in naložene
    await p.waitForTimeout(400);
    const imgs = await p.evaluate(async () => { const a = [...document.querySelectorAll('image')].map((i) => i.getAttribute('href')); const ok = []; for (const h of a) { try { const r = await fetch(h); const bl = await r.blob(); ok.push(bl.type === 'image/webp' && bl.size > 5000); } catch { ok.push(false); } } return ok; });
    if (!imgs.length || imgs.some((x) => !x)) bad(`${w}x${h}: portret ni odšifriran (${JSON.stringify(imgs)})`);
    if (!(await p.evaluate(() => localStorage.getItem('jezkov-kviz-kljuc')))) bad(`${w}x${h}: ključ ni shranjen kljub »zapomni si«`);
    await p.screenshot({ path: `/tmp/claude-0/s/209096958288/scratchpad/lock-open-${w}x${h}.png` });
    // ponovno nalaganje: brez gesla
    await p.reload(); await p.waitForSelector('.start', { timeout: 15000 });
    if (await p.$('.lock-screen')) bad(`${w}x${h}: ponovno nalaganje zahteva geslo kljub shranjenemu ključu`);
    // starši: ZAKLENI
    const pb = await p.$('.parent-btn'); const bb = await pb.boundingBox();
    await p.mouse.move(bb.x + 40, bb.y + 40); await p.mouse.down(); await p.waitForTimeout(3300); await p.mouse.up(); await p.waitForSelector('.parent-body');
    await p.click('button:has-text("ZAKLENI APLIKACIJO")'); await p.waitForSelector('.lock-screen');
    if (await p.evaluate(() => localStorage.getItem('jezkov-kviz-kljuc'))) bad(`${w}x${h}: ZAKLENI ni pobrisal ključa`);
    await p.reload(); await p.waitForSelector('.lock-screen');
    // brez »zapomni si«
    await p.fill('.lock-input', PW); await p.click('.lock-remember'); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 15000 });
    if (await p.evaluate(() => localStorage.getItem('jezkov-kviz-kljuc'))) bad(`${w}x${h}: ključ shranjen kljub izklopljenemu »zapomni si«`);
    await p.reload(); await p.waitForSelector('.lock-screen');
    // datoteka z gesla: dist ne vsebuje nešifriranih slik
    errs.forEach((e) => bad(`${w}x${h} konzola: ${e}`));
    await ctx.close();
  }
  // šifrirana datoteka ne vsebuje slike v čisti obliki
  const r = await (await b.newPage()).request.get(URL + 'druzina.enc'); const t = await r.text();
  if (/RIFF|WEBP/.test(t)) bad('druzina.enc vsebuje nešifrirane podatke');
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
