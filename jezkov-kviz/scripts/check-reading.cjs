/* Preverjanje BRANJA: devet podkategorij, vsi kvizi in obe igri (sestavi besedo, spomin) na vseh treh težavnostih.
   Zagon (predogled na 4174): JK_GESLO=... NODE_PATH=$(npm root -g) node scripts/check-reading.cjs
   Velikosti: SIZES="360x640,640x360" (privzeto šest). */
const { chromium } = require('playwright');
const URL = process.env.URL || 'http://localhost:4174/';
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO'); process.exit(1); }
const SIZES = (process.env.SIZES || '360x640,390x844,640x360,844x390,820x1180,1366x1024').split(',').map((s) => s.split('x').map(Number));
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

async function openApp(p, level) {
  await p.addInitScript((lv) => {
    try {
      localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 }));
      if (!sessionStorage.getItem('f')) { sessionStorage.setItem('f', '1'); localStorage.setItem('jezkov-kviz-v1', JSON.stringify({ level: lv, settings: { rounds: 99, breaks: false, calm: false, limit: 30 } })); }
    } catch (e) { /* */ }
  }, level);
  await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
  if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
  await p.waitForTimeout(300);
}
async function openBranje(p) {
  if (!(await p.$('.start'))) { await p.click('.home'); await p.waitForSelector('.start'); }
  await p.click('.play'); await p.waitForSelector('.tiles-big'); await p.click('.tiles-big .tile:nth-child(3)'); await p.waitForSelector('.subs-grid[data-n="9"]'); await p.waitForTimeout(250);
}
async function layout(p, tag, loose = false) {
  const r = await p.evaluate((loose) => {
    const out = [];
    const de = document.documentElement;
    if (de.scrollHeight > innerHeight + 1 || de.scrollWidth > innerWidth + 1) out.push(`drsenje ${de.scrollWidth}x${de.scrollHeight}`);
    const bs = [...document.querySelectorAll('button')].filter((b) => b.offsetParent !== null || getComputedStyle(b).position === 'fixed').map((b) => [b, b.getBoundingClientRect()]);
    for (const [b, r] of bs) {
      if (r.width < 79.5 || r.height < 79.5) out.push(`gumb premajhen ${Math.round(r.width)}x${Math.round(r.height)} ${b.className}`);
      if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) out.push(`gumb izven zaslona ${b.className} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
    }
    for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) {
      const a = bs[i][1], c = bs[j][1];
      if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1) out.push(`gumba se prekrivata ${bs[i][0].className} / ${bs[j][0].className}`);
    }
    // razmik med sosednjima gumboma vsaj 16 px (le če sta v isti vrsti ali stolpcu)
    for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) {
      const a = bs[i][1], c = bs[j][1];
      const rowOverlap = a.top < c.bottom - 1 && c.top < a.bottom - 1, colOverlap = a.left < c.right - 1 && c.left < a.right - 1;
      const gx = Math.max(c.left - a.right, a.left - c.right), gy = Math.max(c.top - a.bottom, a.top - c.bottom);
      if (!/rg-/.test(bs[i][0].className) || !/rg-/.test(bs[j][0].className)) continue;   // razmik ploščic igre (ostali zasloni so starejši in preverjeni drugje)
      if (rowOverlap && gx >= 0 && gx < 15.5) out.push(`razmik ${Math.round(gx)} px ${bs[i][0].className}/${bs[j][0].className}`);
      if (colOverlap && gy >= 0 && gy < 15.5 && !loose) out.push(`razmik ${Math.round(gy)} px (navpično) ${bs[i][0].className}/${bs[j][0].className}`);
    }
    document.querySelectorAll('.tile-label,.rg-card-word,.rg-slot,.ans-text,.question').forEach((l) => {
      if (l.scrollWidth > l.clientWidth + 2 && getComputedStyle(l).overflow !== 'visible') out.push(`besedilo odrezano ${l.className}: ${l.textContent}`);
    });
    return out;
  }, loose);
  r.forEach((m) => bad(`${tag}: ${m}`));
}
async function playQuiz(p, tag, w, h) {
  for (let q = 0; q < 5; q++) {
    await p.waitForSelector('.quiz .ans, .result', { timeout: 8000 });
    if (await p.$('.result')) break;
    if (q === 0) await layout(p, `${tag} kviz`, true);
    const txt = await p.$eval('.question', (e) => e.textContent); if (!txt || /[a-zčšž]/.test(txt)) bad(`${tag}: napačno besedilo vprašanja "${txt}"`);
    const ans = await p.$$('.ans');
    for (const a of ans) { if (await p.$('.quiz.is-right')) break; if (await a.isEnabled()) { await a.click(); await p.waitForTimeout(120); } }
    await p.waitForSelector('.quiz.is-right', { timeout: 3000 }).catch(() => bad(`${tag}: ni pravilnega odgovora`));
    await p.waitForTimeout(1900);
  }
  await p.waitForSelector('.result', { timeout: 6000 }).catch(() => bad(`${tag}: ni konca kroga`));
}

async function playSestavi(p, tag) {
  let first = true;
  for (let i = 0; i < 5; i++) {
    await p.waitForSelector('.rg-slots');
    if (first) { await layout(p, `${tag} sestavi`, true); first = false; }
    const word = (await p.$eval('.rg-slots', (e) => e.getAttribute('aria-label'))).split(':')[0];
    const chars = Array.from(word);
    // enkrat se zmotimo (napačna črka): ploščica se mora stresti, napredek se ne sme premakniti
    if (i === 0) {
      const wrong = await p.evaluateHandle((c0) => [...document.querySelectorAll('.rg-tile:not(.used)')].find((b) => b.textContent !== c0) || null, chars[0]);
      const el = wrong.asElement();
      if (el) { await el.click(); await p.waitForTimeout(100); if (!(await p.$('.rg-tile.wrong'))) bad(`${tag}: napačna črka se ni stresla`); const on = (await p.$$('.rg-slot.on')).length; if (on !== 0) bad(`${tag}: napačna črka je zapolnila vrzel`); }
    }
    for (const c of chars) {
      const h = await p.evaluateHandle((c) => [...document.querySelectorAll('.rg-tile:not(.used)')].find((b) => b.textContent === c) || null, c);
      const el = h.asElement(); if (!el) { bad(`${tag}: ni ploščice za črko ${c} (${word})`); return; }
      await el.click(); await p.waitForTimeout(70);
    }
    await p.waitForSelector('.rg-ok .pill', { timeout: 2000 }).catch(() => bad(`${tag}: ni pohvale za besedo ${word}`));
    await p.waitForTimeout(1700);
  }
  await p.waitForSelector('.result', { timeout: 5000 }).catch(() => bad(`${tag}: ni konca igre`));
}

async function playSpomin(p, tag) {
  await p.waitForSelector('.rg-card');
  await layout(p, `${tag} spomin`, true);
  const n = (await p.$$('.rg-card')).length;
  const known = {}; const matched = new Set();
  const label = async (i) => (await p.$$('.rg-card'))[i].getAttribute('aria-label');
  const click = async (i) => { await (await p.$$('.rg-card'))[i].click(); await p.waitForTimeout(80); };
  let guard = 0;
  while (matched.size < n && guard++ < 60) {
    const a = [...Array(n).keys()].find((i) => !matched.has(i)); await click(a); const A = await label(a);
    const b = Object.keys(known).map(Number).find((i) => known[i] === A && i !== a && !matched.has(i));
    if (b !== undefined) { await click(b); matched.add(a); matched.add(b); await p.waitForTimeout(800); continue; }
    known[a] = A;
    const c = [...Array(n).keys()].find((i) => i !== a && !matched.has(i) && !(i in known));
    if (c === undefined) { await p.waitForTimeout(1500); continue; }
    await click(c); const C = await label(c);
    if (C === A) { matched.add(a); matched.add(c); delete known[a]; await p.waitForTimeout(800); }
    else { known[c] = C; await p.waitForTimeout(1500); }
  }
  await p.waitForSelector('.result', { timeout: 5000 }).catch(() => bad(`${tag}: ni konca spomina`));
}

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    for (const level of [1, 2, 3]) {
      const tag = `${w}x${h} L${level}`;
      const ctx = await b.newContext({ viewport: { width: w, height: h } });
      const p = await ctx.newPage();
      const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
      await openApp(p, level);
      await openBranje(p);
      await layout(p, `${tag} podkategorije`);
      const labels = await p.$$eval('.subs-grid .tile-label', (l) => l.map((e) => e.textContent));
      if (labels.length !== 9) bad(`${tag}: podkategorij ${labels.length}`);
      // kvizi: vsaka podkategorija enkrat (na srednji stopnji vsi, sicer samo prva in zadnja)
      const subs = level === 2 ? [1, 2, 3, 4, 5, 6, 9] : [1, 6];
      for (const s of subs) {
        await p.click(`.subs-grid .tile:nth-child(${s})`); await playQuiz(p, `${tag} ${labels[s - 1]}`, w, h);
        await p.click('.home'); await p.waitForSelector('.start'); await openBranje(p);
      }
      await p.click('.subs-grid .tile:nth-child(7)'); await playSestavi(p, `${tag} SESTAVI`);
      if (await p.$('.result .play')) { await p.click('.result .play'); await p.waitForTimeout(500); }
      await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
      if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start'); }
      await openBranje(p);
      await p.click('.subs-grid .tile:nth-child(8)'); await playSpomin(p, `${tag} SPOMIN`);
      errs.forEach((e) => bad(`${tag}: konzola ${e}`));
      await ctx.close();
      console.log(`${tag} ${fails ? 'napake do zdaj: ' + fails : 'v redu'}`);
    }
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
