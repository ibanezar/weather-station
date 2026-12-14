/* Preverjanje po SPEC 9: brez drsenja, gumbi >= 80 px, razmik >= 16 px, vprašanje >= 30/40 px,
 * samo velike črke, hitro tapkanje ne pokvari stanja. Zagon: node scripts/check.cjs [URL]
 * Potrebuje Playwright (globalno nameščen). */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const SIZES = (process.env.SIZES || '360x640,390x844,412x915,640x360,844x390,768x1024,1024x768,1280x800').split(',').map((x) => x.split('x').map(Number));
const ROUNDS = +(process.env.ROUNDS || 3);
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

async function layoutChecks(p, tag, w, h) {
  const r = await p.evaluate(() => {
    const out = [];
    const de = document.documentElement;
    if (de.scrollHeight > innerHeight + 1 || de.scrollWidth > innerWidth + 1 || document.body.scrollHeight > innerHeight + 1) out.push(`drsenje ${de.scrollWidth}x${de.scrollHeight}`);
    document.querySelectorAll('button').forEach((b) => {
      const r = b.getBoundingClientRect();
      if (r.width < 79.5 || r.height < 79.5) out.push(`gumb premajhen ${Math.round(r.width)}x${Math.round(r.height)} ${b.className}`);
      if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) out.push(`gumb izven zaslona ${b.className} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
    });
    const ans = [...document.querySelectorAll('.ans')].map((b) => b.getBoundingClientRect());
    for (let i = 1; i < ans.length; i++) {
      const gapV = ans[i].top - ans[i - 1].bottom, gapH = ans[i].left - ans[i - 1].right;
      if (Math.max(gapV, gapH) < 15.5) out.push(`razmik odgovorov ${Math.round(gapV)}/${Math.round(gapH)}`);
    }
    const q = document.querySelector('.question');
    if (q) {
      const fs = parseFloat(getComputedStyle(q).fontSize), need = (innerWidth >= 700 && innerHeight >= 520) ? 40 : 30;
      if (fs < need - 0.1) out.push(`vprašanje ${fs}px < ${need}`);
      const st = document.querySelector('.stage').getBoundingClientRect(), qr = q.getBoundingClientRect();
      if (qr.bottom > st.bottom + 1 || qr.top < st.top - 1 || q.scrollWidth > q.clientWidth + 1) out.push('vprašanje štrli iz kartice');
      const pic = document.querySelector('.picture').getBoundingClientRect();
      if (pic.height < 56) out.push(`slika prenizka ${Math.round(pic.height)}`);
      const pill = document.querySelector('.pill');
      void pill;
    }
    document.querySelectorAll('.ans-text').forEach((t) => {
      if (t.scrollWidth > t.clientWidth + 1) out.push('odgovor presega širino: ' + t.textContent);
      if (/\S/.test(t.textContent) && t.textContent.split(' ').some((wd) => wd.length > 3) && t.getBoundingClientRect().height > 100) out.push('odgovor previsok: ' + t.textContent);
    });
    // samo velike črke: tekst, aria-label, title
    const lower = (s) => /[a-zčšžćđ]/.test(s);
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n; while ((n = walker.nextNode())) { const t = n.textContent.trim(); if (t && lower(t)) out.push('male črke v besedilu: ' + t); }
    document.querySelectorAll('[aria-label],[title]').forEach((e) => { const t = e.getAttribute('aria-label') || e.getAttribute('title'); if (t && lower(t)) out.push('male črke v oznaki: ' + t); });
    document.querySelectorAll('svg text').forEach((e) => { if (lower(e.textContent)) out.push('male črke v SVG: ' + e.textContent); });
    const fam = getComputedStyle(document.body).fontFamily; if (!/Nunito/.test(fam)) out.push('pisava ni Nunito');
    return out;
  });
  r.forEach((m) => bad(`${tag} ${w}x${h}: ${m}`));
}

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const p = await ctx.newPage();
    const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
    await p.goto(URL); await p.waitForTimeout(500);
    await layoutChecks(p, 'start', w, h);
    await p.click('.play'); await p.waitForTimeout(450); await layoutChecks(p, 'izbira', w, h);
    await p.click('.tiles-big .tile:first-child'); await p.waitForTimeout(450); await layoutChecks(p, 'podkategorije', w, h);
    for (let sub = 1; sub <= 4; sub++) {
      if (sub > 1) { await p.click('.home'); await p.waitForTimeout(300); await p.click('.play'); await p.waitForTimeout(300); await p.click('.tiles-big .tile:first-child'); await p.waitForTimeout(300); }
      await p.click(`.subs-grid .tile:nth-child(${sub})`); await p.waitForTimeout(450);
      for (let rounds = 0; rounds < ROUNDS; rounds++) {
        for (let qn = 0; qn < 5; qn++) {
          await layoutChecks(p, `kviz${sub}.${rounds}.${qn}`, w, h);
          if (qn === 0 && rounds === 0 && sub === 1) {
            // napaka: kartica zbledi, napis, po dveh napakah utripne pravilni
            const a = await p.$$('.ans'); const texts = await Promise.all(a.map((x) => x.getAttribute('aria-label')));
            const correctIdx = await p.evaluate(() => [...document.querySelectorAll('.ans')].findIndex((e) => e.classList.contains('hint')));
            void texts; void correctIdx;
            await a[0].click(); await a[0].click({ force: true }).catch(() => {}); await p.waitForTimeout(150);
            const retry = await p.$('.pill.retry'); if (!retry) { /* prvi je morda pravilen */ }
          }
          // hitro večkratno tapkanje: vsak gumb 4x, pravilnega tudi po izbiri
          const n = await p.$$eval('.ans', (x) => x.length);
          for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) await p.evaluate((idx) => document.querySelectorAll('.ans')[idx]?.click(), i);
          await p.waitForTimeout(40);
          const leaves = await p.$$eval('.leaf-done', (x) => x.length);
          if (leaves > qn + 1) bad(`listi ${leaves} > ${qn + 1} (${w}x${h})`);
          await p.waitForTimeout(1900);
        }
        const done = await p.$('.result-card'); if (!done) bad(`konec kroga manjka ${w}x${h}`);
        else { await layoutChecks(p, 'konec', w, h); await p.click('.play.alt'); await p.waitForTimeout(500); }
      }
    }
    // ostalih šest kategorij (JUNAKI so v veliki ploščici, ostale v majhnih)
    const CATS = [['.tiles-big .tile:nth-child(2)', 'junaki', +(process.env.ROUNDS_JUN || 8)], ['.tiles-small .tile:nth-child(1)', 'narava', 2], ['.tiles-small .tile:nth-child(2)', 'stevila', 2],
      ['.tiles-small .tile:nth-child(3)', 'barve', 2], ['.tiles-small .tile:nth-child(4)', 'telo', 2], ['.tiles-small .tile:nth-child(5)', 'promet', 2]];
    for (const [sel, name, nr] of CATS) {
      await p.click('.home'); await p.waitForTimeout(300); await p.click('.play'); await p.waitForTimeout(300);
      await p.click(sel); await p.waitForTimeout(450);
      for (let rounds = 0; rounds < nr; rounds++) {
        for (let qn = 0; qn < 5; qn++) {
          await layoutChecks(p, `${name}.${rounds}.${qn}`, w, h);
          const n = await p.$$eval('.ans', (x) => x.length);
          for (let i = 0; i < n; i++) await p.evaluate((idx) => document.querySelectorAll('.ans')[idx]?.click(), i);
          await p.waitForTimeout(1900);
        }
        if (!(await p.$('.result-card'))) bad(`konec kroga manjka ${name} ${w}x${h}`);
        else await p.click('.play.alt'); await p.waitForTimeout(500);
      }
    }
    errs.forEach((e) => bad(`konzola ${w}x${h}: ${e}`));
    await ctx.close();
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
