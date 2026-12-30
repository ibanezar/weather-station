/* Preverjanje po SPEC 9: brez drsenja, gumbi >= 80 px, razmik >= 16 px, vprašanje >= 30/40 px,
 * samo velike črke, hitro tapkanje ne pokvari stanja. Zagon: node scripts/check.cjs [URL]
 * Potrebuje Playwright (globalno nameščen). */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const SIZES = (process.env.SIZES || '360x640,390x844,412x915,640x360,844x390,768x1024,1024x768,1280x800').split(',').map((x) => x.split('x').map(Number));
const ROUNDS = +(process.env.ROUNDS || 3);
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO (aplikacija je zaklenjena z geslom)'); process.exit(1); }
/** Odpre aplikacijo in jo odklene z geslom. */
async function openApp(p) {
  // dolgi pregledi ne smejo naleteti na dnevno omejitev igranja
  await p.addInitScript(() => { try { localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 })); } catch (e) {} });
  await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
  if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
  await p.waitForTimeout(500);
}
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

async function layoutChecks(p, tag, w, h, loose = false) {
  const r = await p.evaluate((loose) => {
    const out = [];
    const de = document.documentElement;
    if (!loose && (de.scrollHeight > innerHeight + 1 || de.scrollWidth > innerWidth + 1 || document.body.scrollHeight > innerHeight + 1)) out.push(`drsenje ${de.scrollWidth}x${de.scrollHeight}`);
    document.querySelectorAll('button').forEach((b) => {
      const r = b.getBoundingClientRect();
      if (r.width < 79.5 || r.height < 79.5) out.push(`gumb premajhen ${Math.round(r.width)}x${Math.round(r.height)} ${b.className}`);
      if (!loose && (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1)) out.push(`gumb izven zaslona ${b.className} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
    });
    const pbody = document.querySelector('.parent-body')?.getBoundingClientRect();
    const pw = document.querySelector('.palette-wrap');
    const bs = [...document.querySelectorAll('button')].filter((b) => !pw || pw.contains(b)).filter((b) => b.offsetParent !== null || getComputedStyle(b).position === 'fixed').filter((b) => { if (!pbody || !b.closest('.parent-body')) return true; const r = b.getBoundingClientRect(); return r.top >= pbody.top - 1 && r.bottom <= pbody.bottom + 1; }).map((b) => [b, b.getBoundingClientRect()]);
    for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) {
      const a = bs[i][1], c = bs[j][1];
      if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1 && !bs[i][0].classList.contains('meadow-item') && !bs[j][0].classList.contains('meadow-item')) out.push(`gumba se prekrivata ${bs[i][0].className} / ${bs[j][0].className}`);
    }
    document.querySelectorAll('.tile').forEach((t) => {
      const l = t.querySelector('.tile-label'); if (!l) return;
      const a = t.getBoundingClientRect(), r = l.getBoundingClientRect();
      if (r.left < a.left - 1 || r.right > a.right + 1 || r.bottom > a.bottom + 1 || l.scrollWidth > l.clientWidth + 1) out.push('napis na ploščici je odrezan: ' + l.textContent);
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
  }, loose);
  r.forEach((m) => bad(`${tag} ${w}x${h}: ${m}`));
}


async function rewardFlow(p, tag, w, h) {
  // konec kroga -> NAPREJ -> izberi nagrado -> postavi -> NAPREJ
  await p.waitForSelector('.result-card'); await layoutChecks(p, tag + '.konec', w, h);
  await p.click('.result-card .play'); await p.waitForSelector('.reward-opts'); await p.waitForTimeout(450);
  await layoutChecks(p, tag + '.nagrada', w, h);
  await p.click('.opt:nth-child(1)'); await p.waitForSelector('.meadow-item.preview'); await p.waitForTimeout(450);
  await layoutChecks(p, tag + '.postavi', w, h);
  await p.evaluate(() => { const b = document.querySelector('.meadow-item.preview'); b?.click(); b?.click(); });
  await p.waitForSelector('.play.next'); await p.waitForTimeout(300);
  await layoutChecks(p, tag + '.postavljeno', w, h);
  await p.click('.play.next'); await p.waitForTimeout(450);
}
async function openZivali(p, sub) {
  await p.click('.tiles-big .tile:first-child'); await p.waitForTimeout(350); await p.click(`.subs-grid .tile:nth-child(${sub})`); await p.waitForTimeout(450);
}

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const p = await ctx.newPage();
    await p.addInitScript(() => { if (!localStorage.getItem('jezkov-kviz-v1') && !sessionStorage.getItem('f3')) localStorage.setItem('jezkov-kviz-v1', JSON.stringify({ settings: { rounds: 99, breaks: false, calm: false } })); });
    const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
    await openApp(p);
    await layoutChecks(p, 'start', w, h);
    await p.click('.play'); await p.waitForTimeout(450); await layoutChecks(p, 'izbira', w, h);
    await p.click('.tiles-big .tile:first-child'); await p.waitForTimeout(450); await layoutChecks(p, 'podkategorije', w, h);
    await p.click('.home'); await p.waitForTimeout(300); await p.click('.play'); await p.waitForTimeout(300);
    for (let sub = 1; sub <= 6; sub++) {
      for (let rounds = 0; rounds < ROUNDS; rounds++) {
        await openZivali(p, sub);
        for (let qn = 0; qn < 5; qn++) {
          await layoutChecks(p, `kviz${sub}.${rounds}.${qn}`, w, h);
          if (qn === 0 && rounds === 0 && sub === 1) {
            const a = await p.$$('.ans');
            await a[0].click(); await a[0].click({ force: true }).catch(() => {}); await p.waitForTimeout(150);
          }
          const n = await p.$$eval('.ans', (x) => x.length);
          for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) await p.evaluate((idx) => document.querySelectorAll('.ans')[idx]?.click(), i);
          await p.waitForTimeout(40);
          const leaves = await p.$$eval('.leaf-done', (x) => x.length);
          if (leaves > qn + 1) bad(`listi ${leaves} > ${qn + 1} (${w}x${h})`);
          await p.waitForTimeout(1900);
        }
        await rewardFlow(p, `zivali${sub}.${rounds}`, w, h);
      }
    }
    // ostalih šest kategorij (JUNAKI so v veliki ploščici, ostale v majhnih)
    const CATS = [['.tiles-big .tile:nth-child(2)', 'junaki', +(process.env.ROUNDS_JUN || 8)], ['.tiles-small .tile:nth-child(1)', 'narava', 2], ['.tiles-small .tile:nth-child(2)', 'stevila', 2],
      ['.tiles-small .tile:nth-child(3)', 'barve', 2], ['.tiles-small .tile:nth-child(4)', 'telo', 2], ['.tiles-small .tile:nth-child(5)', 'promet', 2]];
    for (const [sel, name, nr] of CATS) {
      for (let rounds = 0; rounds < nr; rounds++) {
        await p.click(sel); await p.waitForTimeout(450);
        for (let qn = 0; qn < 5; qn++) {
          await layoutChecks(p, `${name}.${rounds}.${qn}`, w, h);
          const n = await p.$$eval('.ans', (x) => x.length);
          for (let i = 0; i < n; i++) await p.evaluate((idx) => document.querySelectorAll('.ans')[idx]?.click(), i);
          await p.waitForTimeout(1900);
        }
        await rewardFlow(p, `${name}.${rounds}`, w, h);
      }
    }
    await ctx.close();
    // ---- faza 3: privzete nastavitve (3 krogi, gibalni odmor), gozd, starši ----
    const c3 = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const q = await c3.newPage(); const e3 = []; q.on('pageerror', (e) => e3.push(e.message)); q.on('console', (m) => m.type() === 'error' && e3.push(m.text()));
    await openApp(q);
    await layoutChecks(q, 'start3', w, h);
    await q.click('.forest-btn'); await q.waitForTimeout(450); await layoutChecks(q, 'gozd-prazen', w, h);
    for (let r = 1; r <= 3; r++) {
      await q.click('.home'); await q.waitForTimeout(300);
      if (r === 3) { /* po treh krogih mora IGRAJ voditi v spanje šele po krogu 3 */ }
      await q.click('.play'); await q.waitForTimeout(350);
      await q.click('.tiles-big .tile:nth-child(2)'); await q.waitForTimeout(450);
      for (let qn = 0; qn < 5; qn++) { await q.evaluate(() => document.querySelectorAll('.ans').forEach((a) => a.click())); await q.waitForTimeout(1900); }
      await rewardFlow(q, `f3.${r}`, w, h);
      if (r === 2) {
        if (!(await q.$('.break-card'))) bad(`gibalni odmor manjka ${w}x${h}`);
        else {
          await layoutChecks(q, 'odmor', w, h);
          for (let k = 0; k < 8; k++) await q.evaluate(() => document.querySelector('.play.jump')?.click());
          await q.waitForTimeout(500); await layoutChecks(q, 'odmor-konec', w, h);
          await q.click('.play.next'); await q.waitForTimeout(450);
        }
      }
      if (r === 3) {
        if (!(await q.$('.sleep-card'))) bad(`spanje manjka ${w}x${h}`); else await layoutChecks(q, 'spanje', w, h);
      }
    }
    await q.click('.home'); await q.waitForTimeout(300); await q.click('.play'); await q.waitForTimeout(450);
    if (!(await q.$('.sleep-card'))) bad(`IGRAJ po treh krogih ne vodi v spanje ${w}x${h}`);
    await q.click('.home'); await q.waitForTimeout(300);
    await q.click('.forest-btn'); await q.waitForTimeout(450); await layoutChecks(q, 'gozd', w, h);
    const nItems = await q.$$eval('.meadow-item', (x) => x.length); if (nItems !== 3) bad(`v gozdu ${nItems} namesto 3 (${w}x${h})`);
    await q.click('.home'); await q.waitForTimeout(300);
    // starši: kratek pritisk ne odpre, 3 s odpre
    const pb = await q.$('.parent-btn'); const bb = await pb.boundingBox();
    await q.mouse.move(bb.x + 40, bb.y + 40); await q.mouse.down(); await q.waitForTimeout(800); await q.mouse.up(); await q.waitForTimeout(200);
    if (await q.$('.parent-body')) bad(`starševski del se je odprl prezgodaj ${w}x${h}`);
    await q.mouse.move(bb.x + 40, bb.y + 40); await q.mouse.down(); await q.waitForTimeout(3300); await q.mouse.up(); await q.waitForSelector('.parent-body'); await q.waitForTimeout(350);
    await layoutChecks(q, 'starsi', w, h, true);
    await q.click('.seg button:nth-child(4)'); await q.click('.switch:nth-of-type(1)').catch(() => {});
    await q.evaluate(() => { document.querySelector('.parent-body').scrollTop = 99999; }); await q.waitForTimeout(200);
    await layoutChecks(q, 'starsi-dno', w, h, true);
    await q.click('button:has-text("IZBRIŠI NAPREDEK")'); await q.waitForTimeout(200); await layoutChecks(q, 'starsi-potrdi', w, h, true);
    await q.click('.confirm-row .danger'); await q.waitForTimeout(300);
    const total = await q.evaluate(() => JSON.parse(localStorage.getItem('jezkov-kviz-v1')).total); if (total !== 0) bad(`izbris napredka ni deloval ${w}x${h}`);
    e3.forEach((e) => bad(`konzola3 ${w}x${h}: ${e}`));
    await c3.close();

    // ---- risanje in galerija ----
    const c4 = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const d = await c4.newPage(); const e4 = []; d.on('pageerror', (e) => e4.push(e.message)); d.on('console', (m) => m.type() === 'error' && e4.push(m.text()));
    await openApp(d);
    await d.click('.draw-btn'); await d.waitForTimeout(450); await layoutChecks(d, 'risanje', w, h);
    const ink = () => d.evaluate(() => { const c = document.querySelector('canvas'); const x = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < x.length; i += 4) if (x[i + 2] < 235 || x[i + 1] < 235 || x[i] < 235) n++; return n; });
    const dims = await d.evaluate(() => { const c = document.querySelector('canvas'); return [c.width, c.height]; });
    if ((w >= h) !== (dims[0] > dims[1])) bad(`risanje ${w}x${h}: usmerjenost lista ${dims}`);
    if ((await ink()) !== 0) bad(`risanje ${w}x${h}: list ni prazen`);
    const stroke = async (k) => { const bx = await d.locator('canvas').boundingBox(); const cx = bx.x + bx.width / 2, cy = bx.y + bx.height * (0.3 + 0.2 * k); await d.mouse.move(cx - bx.width * .3, cy); await d.mouse.down(); for (let i = 0; i <= 24; i++) await d.mouse.move(cx - bx.width * .3 + i * bx.width * .025, cy + Math.sin(i / 3) * bx.height * .06); await d.mouse.up(); };
    await stroke(0);
    const ink1 = await ink(); if (ink1 < 500) bad(`risanje ${w}x${h}: potez ni viden (${ink1})`);
    await d.click('.tcol'); await d.waitForTimeout(250); await layoutChecks(d, 'paleta', w, h);
    await d.click('.pcol:nth-child(5)'); await d.waitForTimeout(200);
    await d.click('.tbrush'); await d.waitForTimeout(250); await layoutChecks(d, 'čopiči', w, h); await d.click('.bsize:nth-child(3)'); await stroke(1);
    const ink2 = await ink(); if (ink2 <= ink1) bad(`risanje ${w}x${h}: drugi potez ni viden`);
    await d.click('.tundo'); await d.waitForTimeout(100);
    const ink3 = await ink(); if (Math.abs(ink3 - ink1) > ink1 * 0.03) bad(`risanje ${w}x${h}: nazaj ne vrne stanja (${ink1} / ${ink3})`);
    await d.click('.terase'); await stroke(0); await d.click('.terase'); // guma čez prvi potez
    const ink4 = await ink(); if (ink4 >= ink1 * 0.5) bad(`risanje ${w}x${h}: guma ne briše (${ink1} -> ${ink4})`);
    await d.click('.tundo'); await d.waitForTimeout(100);
    await d.click('.idea'); await d.waitForTimeout(250); await layoutChecks(d, 'predloge', w, h, true); await d.click('.pclose'); // podrobno: check-drawing.cjs
    await d.click('.tsave'); await d.waitForSelector('.draw-toast'); await layoutChecks(d, 'risanje-shranjeno', w, h);
    await d.waitForTimeout(1700);
    await d.click('.gal'); await d.waitForSelector('.gal-item'); await d.waitForTimeout(300);
    await layoutChecks(d, 'galerija', w, h);
    if ((await d.$$('.gal-item')).length !== 1) bad(`galerija ${w}x${h}: ni ene risbe`);
    await d.click('.gal-item'); await d.waitForTimeout(300); await layoutChecks(d, 'risba', w, h);
    await d.click('.gok'); await d.waitForSelector('canvas'); await d.waitForTimeout(400);
    if ((await ink()) < 200) bad(`nadaljuj ${w}x${h}: stara risba se ni naložila`);
    await stroke(2); await d.click('.home'); await d.waitForTimeout(600); // DOMOV samodejno shrani
    const count = await d.evaluate(() => new Promise((res) => { const r = indexedDB.open('jezkov-kviz-risbe', 1); r.onsuccess = () => { const q = r.result.transaction('risbe').objectStore('risbe').count(); q.onsuccess = () => res(q.result); }; }));
    if (count !== 1) bad(`risanje ${w}x${h}: po nadaljevanju je risb ${count}, pričakovana 1 (prepis iste risbe)`);
    await d.click('.draw-btn'); await d.waitForTimeout(300); await d.click('.gal'); await d.waitForSelector('.gal-item'); await d.waitForTimeout(300);
    await d.click('.gal-item'); await d.waitForTimeout(200); await d.click('.gdel'); await d.waitForTimeout(150); await layoutChecks(d, 'risba-potrdi', w, h); await d.click('.gdel.yes'); await d.waitForTimeout(500);
    if (!(await d.$('.gal-empty'))) bad(`galerija ${w}x${h}: izbris ni deloval`); else await layoutChecks(d, 'galerija-prazna', w, h);
    console.log(`risanje ${w}x${h}: potezi, paleta, guma, nazaj, shranjevanje, nadaljevanje, izbris preverjeni`);
    e4.forEach((e) => bad(`konzola4 ${w}x${h}: ${e}`));
    await c4.close();
    errs.forEach((e) => bad(`konzola ${w}x${h}: ${e}`));
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
