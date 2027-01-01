/* Risanje: predloge (risanje po črtah), čopiči, štampiljke, kanta. Zagon: node scripts/check-drawing.cjs [URL]
 * Zaklenjena gradnja potrebuje JK_GESLO; brez public/druzina.enc (JK_ALLOW_OPEN=1) teče tudi brez gesla. SHOTS=mapa shrani slike. */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const SIZES = (process.env.SIZES || '360x640,390x844,640x360,844x390,768x1024,1024x768,1280x800').split(',').map((x) => x.split('x').map(Number));
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
    const p = await c.newPage(); p.setDefaultTimeout(8000); const T = `${w}x${h}`;
    p.on('pageerror', (e) => bad(`${T}: ${e.message}`));
    await p.addInitScript(() => { try { localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 })); } catch (e) {} });
    await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
    if (await p.$('.lock-screen')) { await p.fill('.lock-input', process.env.JK_GESLO || ''); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
    const shot = async (n) => { if (process.env.SHOTS) await p.screenshot({ path: `${process.env.SHOTS}/${n}-${T}.png` }); };
    const wait = (ms) => p.waitForTimeout(ms);
    /** Gumbi v danem okviru: velikost, v zaslonu, razmik, napis ni odrezan, velike črke. */
    const layout = async (sel, tag) => (await p.evaluate((sel) => {
      const out = [], bs = [...document.querySelectorAll(sel)], rs = bs.map((x) => x.getBoundingClientRect());
      if (!bs.length) out.push('ni gumbov ' + sel);
      bs.forEach((x, i) => {
        const r = rs[i], n = x.getAttribute('aria-label') || x.textContent;
        if (r.width < 79.5 || r.height < 79.5) out.push(`premajhen ${n} ${r.width | 0}x${r.height | 0}`);
        if (r.left < 0 || r.right > innerWidth + 1 || r.top < 0 || r.bottom > innerHeight + 1) out.push(`izven zaslona ${n}`);
        if (x.scrollWidth > x.clientWidth + 1 || x.scrollHeight > x.clientHeight + 1) out.push(`odrezan napis ${n}`);
        x.querySelectorAll('span').forEach((s) => { const q = s.getBoundingClientRect(); if (q.left < r.left - 1 || q.right > r.right + 1) out.push(`napis štrli ${n}`); });
        if (/[a-zčšž]/.test(x.innerText + (x.getAttribute('aria-label') || ''))) out.push(`male črke ${n}`);
        for (let j = i + 1; j < rs.length; j++) if (Math.max(rs[j].top - r.bottom, rs[j].left - r.right, r.left - rs[j].right, r.top - rs[j].bottom) < 11.5) out.push(`premajhen razmik ${n}`);
      });
      return out;
    }, sel)).forEach((m) => bad(`${tag} ${T}: ${m}`));
    const ink = () => p.evaluate(() => { const c = document.querySelector('.paper canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; const s = new Set(); for (let i = 0; i < d.length; i += 4) if (d[i] < 235 || d[i + 1] < 235 || d[i + 2] < 235) { n++; s.add((d[i] >> 5) * 64 + (d[i + 1] >> 5) * 8 + (d[i + 2] >> 5)); } return { n, colors: s.size, part: n / (c.width * c.height), sum: d.reduce((a, v, i) => (a * 31 + v) | 0, 7) }; });
    const line = async (pts) => { const r = await p.locator('.paper canvas').boundingBox(); const at = ([x, y]) => [r.x + r.width * x, r.y + r.height * y]; await p.mouse.move(...at(pts[0])); await p.mouse.down(); for (const q of pts.slice(1)) await p.mouse.move(...at(q), { steps: 14 }); await p.mouse.up(); };
    const brush = async (id) => { await p.click('.tbrush'); for (let i = 0; i < 3 && !(await p.$(`[data-b=${id}]`)); i++) await p.click('.bpage'); await p.click(`[data-b=${id}]`); };
    const fresh = async (s = 'bel') => { await p.click('.tnew'); await p.click(`[data-s=${s}]`); };

    await p.click('.draw-btn'); await p.waitForSelector('.paper canvas'); await wait(450);
    if (await p.$('.guide')) bad(`${T}: predloga je na listu brez izbire`);

    // izbirnik: vsak zavihek
    await p.click('.idea'); await wait(200);
    await layout('.pick-side button', 'izbirnik');
    const tabs = await p.$$('.ptab');
    for (let i = 0; i < tabs.length; i++) {
      await tabs[i].click(); await wait(80);
      const r = await p.evaluate(() => { const l = document.querySelector('.pick-list'), out = []; if (l.scrollWidth > l.clientWidth + 1) out.push('vodoravno drsenje'); l.querySelectorAll('.pidea').forEach((x) => { const a = x.getBoundingClientRect(); if (a.width < 79.5) out.push('ozka ' + x.textContent); if (x.scrollWidth > x.clientWidth + 1) out.push('odrezano ' + x.textContent); if (!x.querySelector('svg *')) out.push('brez sličice ' + x.textContent); }); if (l.clientHeight < 130) out.push('seznam prenizek ' + l.clientHeight); return out; });
      r.forEach((m) => bad(`izbirnik ${T} zavihek ${i}: ${m}`));
    }
    await p.click('.ptab:nth-child(2)'); await wait(100); await shot('izbirnik');
    await p.click('.pidea:nth-child(4)'); await p.waitForSelector('.guide'); await wait(250);
    if ((await ink()).n) bad(`${T}: predloga je zapisana na list, morala bi biti samo pod njim`);
    const op = () => p.evaluate(() => +getComputedStyle(document.querySelector('.guide')).opacity);
    const o1 = await op();
    await line([[.3, .3], [.5, .2], [.7, .5]]);
    const i1 = await ink(); if (i1.n < 300) bad(`${T}: poteza po predlogi ni vidna`);
    await shot('predloga');
    await p.click('.idea'); await p.click('.phelp'); await p.click('.pclose'); await wait(200);
    if ((await op()) <= o1) bad(`${T}: močna pomoč ni močnejša`);
    await p.click('.idea'); await p.click('.phelp'); await p.click('.pclose'); await wait(200);
    if (await p.$('.guide')) bad(`${T}: BREZ ne skrije predloge`);
    if ((await ink()).sum !== i1.sum) bad(`${T}: menjava pomoči je spremenila risbo`);
    await p.click('.idea'); await p.click('.phelp');
    await p.click('.pidea:nth-child(9)'); await p.waitForSelector('.guide'); await wait(500); // druga predloga: nov list, stara v galerijo
    if ((await ink()).n) bad(`${T}: nova predloga nima novega lista`);

    // čopiči
    await p.click('.tcol'); await wait(150); await layout('.pcol', 'barve'); await shot('barve'); await p.click('.pcol:nth-child(1)');
    await p.click('.tbrush'); await wait(150); await layout('.brushes button', 'čopiči'); await shot('copici'); for (const n of ['nalepke', 'dodatki']) { await p.click('.bpage'); await wait(80); await layout('.brushes button', n); await shot(n); } await p.click('.bpage'); await p.click('.bsize:nth-child(2)');
    // kanta: zapre se v krog, zunaj ne steče; NAZAJ jo povrne
    await line([[.3, .3], [.7, .3], [.7, .7], [.3, .7], [.3, .3]]);
    const ring = await ink();
    await brush('kanta'); await p.click('.tcol'); await p.click('.pcol:nth-child(5)'); await line([[.5, .5]]); await wait(100);
    const f1 = await ink(); if (f1.part < .12 || f1.part > .3) bad(`${T}: kanta je zapolnila ${(f1.part * 100).toFixed(0)} % lista`);
    await p.click('.tundo'); await wait(150); if ((await ink()).sum !== ring.sum) bad(`${T}: NAZAJ po kanti ne vrne risbe`);
    await line([[.5, .5]]);
    await brush('mavrica'); const m0 = await ink(); await line([[.1, .1], [.9, .12]]); const m1 = await ink(); if (m1.colors < m0.colors + 5) bad(`${T}: mavrica nima barv (${m0.colors} -> ${m1.colors})`);
    let prev = m1;
    for (const [i, k] of ['pikice', 'zvezda', 'srce', 'cvet', 'smesko', 'snezinka'].entries()) {
      await brush(k); await p.click('.tcol'); await p.click(`.pcol:nth-child(${[4, 3, 1, 7, 2, 6][i]})`);
      await line(i ? [[.1 + i * .13, .87]] : [[.08, .3], [.15, .7]]);
      const n = await ink(); if (n.n <= prev.n + 100) bad(`${T}: ${k} ni viden`); prev = n;
    }
    for (const k of ['voscenka', 'akvarel', 'sijaj', 'metulj', 'tacka', 'balon', 'luna', 'strela', 'sonce', 'oci', 'oko', 'usta', 'rogovi', 'krila', 'maska', 'plasc', 'krona', 'klobuk', 'ocala', 'brki']) {
      await brush(k); await line([[.3, .45], [.34, .6]]); const n = await ink(); if (n.sum === prev.sum) bad(`${T}: ${k} ni viden`);
      await p.click('.tundo'); await wait(60); if ((await ink()).sum !== prev.sum) bad(`${T}: NAZAJ po ${k} ne vrne risbe`);
    }
    await brush('snezinka'); await shot('copici-risba');
    await line([[.5, .5], [.6, .5]]); await p.click('.tundo'); await wait(200);
    if ((await ink()).sum !== prev.sum) bad(`${T}: NAZAJ ne nariše enake risbe (pikice, mavrica)`);

    // shranjena risba je brez predloge in si predlogo zapomni
    await p.click('.gal'); await p.waitForSelector('.gal-item'); await wait(300);
    if ((await p.$$('.gal-item')).length !== 2) bad(`${T}: v galeriji ni dveh risb`);
    await p.click('.gal-item'); await p.click('.gok'); await p.waitForSelector('.guide', { timeout: 4000 }).catch(() => bad(`${T}: ob nadaljevanju ni predloge`));
    if ((await ink()).sum !== prev.sum) bad(`${T}: shranjena risba ni enaka narisani`);

    // zrcalo in vzorec: leva in desna stran enaki; ozadja: guma odkrije ozadje, tudi po nadaljevanju
    await p.click('.home'); await p.click('.draw-btn'); await p.waitForSelector('.paper canvas'); await wait(300);
    await p.click('.tbrush'); await p.click('.bmirror'); await p.click('[data-b=copic]'); await line([[.1, .2], [.3, .6]]);
    const sides = await p.evaluate(() => { const c = document.querySelector('.paper canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let l = 0, r = 0; for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 1] < 200) { if (x < c.width / 2) l++; else r++; } return [l, r]; });
    if (sides[0] < 500 || Math.abs(sides[0] - sides[1]) > sides[0] * .02) bad(`${T}: zrcalo ni enako na obeh straneh ${sides}`);
    await p.click('.tbrush'); await p.click('.bmirror'); await p.click('[data-b=sijaj]'); await line([[.5, .35], [.6, .15]]); await shot('vzorec');
    await p.click('.tbrush'); await p.click('.bmirror'); await p.click('[data-b=copic]');
    await p.click('.tnew'); await wait(250); await layout('.sheets button', 'listi'); await shot('listi'); await p.click('[data-s=noc]'); await wait(200);
    const night = await ink(); await p.evaluate(() => { const c = document.querySelector('.paper canvas'); window.__n = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; }); await p.click('.tcol'); await p.click('.pcol:nth-child(3)'); await line([[.2, .5], [.7, .5]]); const drawn = await ink(); if (drawn.sum === night.sum) bad(`${T}: poteza na ozadju ni vidna`);
    await shot('noc');
    await p.click('.home'); await p.click('.draw-btn'); await p.click('.gal'); await p.waitForSelector('.gal-item'); await p.click('.gal-item'); await p.click('.gok'); await p.waitForSelector('.paper canvas'); await wait(400);
    await p.click('.tbrush'); await p.click('.bsize:nth-child(3)'); await p.click('.terase'); for (const y of [.48, .5, .52]) await line([[.14, y], [.78, y]]);
    const left = await p.evaluate(() => { const c = document.querySelector('.paper canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i++) if (Math.abs(d[i] - window.__n[i]) > 12) n++; return n; });
    if (left) bad(`${T}: guma po nadaljevanju ne odkrije ozadja (${left})`);
    await line([[.1, .1], [.2, .1]]);
    for (const s of ['travnik', 'morje', 'vesolje', 'zima', 'mesto', 'jama', 'vulkan']) { await fresh(s); await wait(80); if ((await ink()).part < .2) bad(`${T}: ozadje ${s} ni vidno`); if (w === 1024) await shot('list-' + s); }
    await p.click('.idea'); await p.click('.ptab:nth-child(7)'); await p.click('.pidea:nth-child(5)'); await p.waitForSelector('.guide'); await wait(200); await shot('predloga-list');

    // listanje in predstavitev
    await p.click('.gal'); await p.waitForSelector('.gal-item'); const total = (await p.$$('.gal-item')).length; await p.click('.gal-item'); await wait(450); await layout('.view button', 'ogled'); await shot('ogled');
    const head = () => p.textContent('.view .band-title'), src = () => p.evaluate(() => document.querySelector('.gal-big img').src);
    if ((await head()) !== `RISBA 1 OD ${total}`) bad(`${T}: naslov ogleda ${await head()}`);
    await p.click('.gnext'); if ((await head()) !== `RISBA 2 OD ${total}`) bad(`${T}: NASLEDNJA ne deluje`);
    await p.click('.gprev'); await p.click('.gprev'); if ((await head()) !== `RISBA ${total} OD ${total}`) bad(`${T}: pred prvo ni zadnje`);
    const big = await p.locator('.gal-big').boundingBox(), sw = async (a, z) => { const y = big.y + big.height / 2; await p.mouse.move(big.x + big.width * a, y); await p.mouse.down(); await p.mouse.move(big.x + big.width * z, y, { steps: 5 }); await p.mouse.up(); };
    await sw(.8, .2); if ((await head()) !== `RISBA 1 OD ${total}`) bad(`${T}: poteg levo ne lista`);
    await p.click('.gdel'); await wait(100); await layout('.view button', 'izbris'); await p.click('.gno');
    await p.click('.gal-big'); await p.waitForSelector('.show'); await wait(450); await layout('.show button', 'predstavitev'); await shot('predstavitev');
    const s0 = await src(); // ena menjava po 4 s
    await p.click('.splay'); await wait(4400); if ((await src()) === s0) bad(`${T}: predstavitev ne menja risb`); await p.click('.splay'); await p.click('.sclose'); await p.click('.gback'); await p.click('.gal-new'); await p.waitForSelector('.paper canvas'); await wait(300);

    // polna galerija: opozorilo, risba ne izgine; stare risbe (brez podatka o predlogi) se odprejo
    const have = await p.evaluate(() => new Promise((res) => { const r = indexedDB.open('jezkov-kviz-risbe', 1); r.onsuccess = () => { const q = r.result.transaction('risbe').objectStore('risbe').count(); q.onsuccess = () => { res(q.result); r.result.close(); }; }; }));
    await p.evaluate(async (n) => {
      const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 768; const x = cv.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 1024, 768); x.fillStyle = '#E8574A'; x.fillRect(100, 100, 300, 300);
      const blob = await new Promise((r) => cv.toBlob(r)); const db = await new Promise((r) => { const q = indexedDB.open('jezkov-kviz-risbe', 1); q.onsuccess = () => r(q.result); });
      const tx = db.transaction('risbe', 'readwrite'); for (let i = 0; i < n; i++) tx.objectStore('risbe').put({ id: 'stara' + i, ts: i, idea: 'PSA', blob }); await new Promise((r) => { tx.oncomplete = r; }); db.close();
    }, 300 - have);
    const count = () => p.evaluate(() => new Promise((res) => { const r = indexedDB.open('jezkov-kviz-risbe', 1); r.onsuccess = () => { const q = r.result.transaction('risbe').objectStore('risbe').count(); q.onsuccess = () => { res(q.result); r.result.close(); }; }; }));
    await p.click('.gal'); await p.waitForSelector('.gal-item'); await p.locator('.gal-item').last().click(); await p.click('.gok'); await p.waitForSelector('.paper canvas'); await wait(400);
    if ((await ink()).n !== 90000) bad(`${T}: stara risba se ne odpre pravilno`);
    if (await p.$('.guide')) bad(`${T}: stara risba ima predlogo`);
    await p.click('.home'); await p.click('.draw-btn'); await p.waitForSelector('.paper canvas'); await wait(300);
    await line([[.2, .2], [.8, .8]]); const own = await ink();
    const warned = async (sel, what) => { await p.click(sel); if (sel === '.tnew') await p.click('[data-s=bel]'); await p.waitForSelector('.lost').catch(() => bad(`${T}: ${what} ob polni galeriji ne opozori`)); };
    await warned('.tnew', 'NOV LIST'); await wait(150); await layout('.lost button', 'opozorilo'); await shot('opozorilo');
    await p.click('.lkeep'); if ((await ink()).sum !== own.sum) bad(`${T}: NAZAJ NA RISBO ni ohranil risbe`);
    await warned('.home', 'DOMOV'); await p.click('.lkeep'); if ((await ink()).sum !== own.sum) bad(`${T}: DOMOV je izgubil risbo`);
    await p.click('.idea'); await p.click('.ptab:nth-child(5)'); await warned('.pidea:nth-child(3)', 'nova predloga');
    await p.click('.lgal'); await p.waitForSelector('.gal-item'); if ((await count()) !== 301) bad(`${T}: pot v galerijo ni ohranila risbe (${await count()})`);
    await p.click('.gal-new'); await p.waitForSelector('.paper canvas'); await wait(300); await line([[.2, .2], [.8, .8]]);
    await warned('.tnew', 'NOV LIST'); await p.click('.ldrop'); await wait(200);
    if ((await ink()).n || (await count()) !== 301) bad(`${T}: ZAVRZI ne naredi novega lista`);

    // vse predloge dajo obris (enkrat zadošča)
    if (w === 360) {
      const urls = {};
      for (let t = 1; t <= 7; t++) {
        await p.click('.idea'); await p.click(`.ptab:nth-child(${t})`); await wait(50);
        const n = await p.$$eval('.pidea:not(.prand)', (x) => x.length); await p.click('.pclose');
        for (let k = 1; k <= n; k++) {
          await p.click('.idea'); await p.click(`.ptab:nth-child(${t})`); const el = p.locator(`.pidea:nth-child(${k + 1})`); const name = await el.getAttribute('aria-label'); await el.click();
          if (await p.evaluate(() => { let y = null; for (const n of document.querySelector('.idea-text b').childNodes) for (let i = 0; i < n.length; i++) { if (n.data[i] === ' ') { y = null; continue; } const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getBoundingClientRect().top; if (y !== null && Math.abs(q - y) > 3) return true; y = q; } return false; })) bad(`${name}: beseda na gumbu je prelomljena`);
          if (/^(SVOJO POŠAST|SVOJE BITJE|SVOJO DRUŽINO|SVOJO NAJLJUBŠO ŽIVAL|ŽIVALSKI VRT|IZMIŠLJENO ŽIVAL)$/.test(name)) { await wait(150); if (await p.$('.guide')) bad(`${name}: predloga brez sličice`); continue; }
          await p.waitForSelector('.guide', { timeout: 4000 }).catch(() => bad(`${name}: ni predloge`));
          const r = await p.evaluate(async () => { const i = document.querySelector('.guide'); await i.decode(); const c = document.createElement('canvas'); c.width = c.height = 200; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 200, 200); const d = x.getImageData(0, 0, 200, 200).data; let n = 0; for (let k = 3; k < d.length; k += 4) if (d[k] > 60) n++; return { src: i.src, part: n / 40000 }; });
          if (r.part < .01 || r.part > .45) bad(`${name}: obris pokriva ${(r.part * 100).toFixed(1)} %`);
          urls[name] = r.src;
        }
      }
      console.log(`predloge z obrisom: ${Object.keys(urls).length}`);
      if (process.env.SHOTS) {
        const q = await c.newPage(); await q.setViewportSize({ width: 1300, height: 900 });
        await q.setContent(`<div style="display:grid;grid-template-columns:repeat(12,1fr);font:10px sans-serif">${Object.entries(urls).map(([n, u]) => `<div>${n}<img src="${u}" width=104></div>`).join('')}</div>`); await q.waitForTimeout(500);
        await q.screenshot({ path: `${process.env.SHOTS}/obrisi.png`, fullPage: true }); await q.close();
      }
    }
    console.log(`risanje ${T}: preverjeno`);
    await c.close();
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
