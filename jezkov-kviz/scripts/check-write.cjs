/* Preverjanje pisanja črk in težavnosti v brskalniku. Zagon: JK_GESLO=... SIZES=390x844,640x360 node scripts/check-write.cjs [URL]
 * Potrebuje Playwright in `vite preview` (privzeto http://localhost:4174/). */
const { chromium } = require('playwright');
const fs = require('fs');
const URL = process.argv[2] || 'http://localhost:4174/';
const SIZES = (process.env.SIZES || '360x640,390x844,640x360,844x390,820x1180,1366x1024').split(',').map((x) => x.split('x').map(Number));
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO'); process.exit(1); }
const QS = JSON.parse(fs.readFileSync(__dirname + '/../src/data/vprasanja.json', 'utf8'));
const LVL = Object.fromEntries(QS.map((q) => [q.id, q.lvl]));
let fails = 0; const bad = (m) => { fails++; console.log('NAPAKA', m); };

async function openApp(p) {
  // dolgi pregledi ne smejo naleteti na dnevno omejitev igranja
  await p.addInitScript(() => { try { localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 })); } catch (e) {} });
  await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
  if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
  await p.waitForTimeout(500);
}
async function layout(p, tag, loose = false) {
  const r = await p.evaluate((loose) => {
    const out = [], de = document.documentElement;
    if (!loose && (de.scrollHeight > innerHeight + 1 || de.scrollWidth > innerWidth + 1)) out.push(`drsenje ${de.scrollWidth}x${de.scrollHeight}`);
    const bs = [...document.querySelectorAll('button')].filter((b) => b.offsetParent !== null || getComputedStyle(b).position === 'fixed');
    bs.forEach((b) => {
      const r = b.getBoundingClientRect();
      if (r.width < 79.5 || r.height < 79.5) out.push(`gumb premajhen ${Math.round(r.width)}x${Math.round(r.height)} ${b.className}`);
      if (!b.closest('.wp-grid') && (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1)) out.push(`gumb izven zaslona ${b.className}`);
    });
    const vis = bs.filter((b) => { const g = b.closest('.wp-grid'); if (!g) return true; const gr = g.getBoundingClientRect(), r = b.getBoundingClientRect(); return r.top >= gr.top - 1 && r.bottom <= gr.bottom + 1; });
    for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
      const a = vis[i].getBoundingClientRect(), c = vis[j].getBoundingClientRect();
      if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1) out.push(`gumba se prekrivata ${vis[i].className} / ${vis[j].className}`);
    }
    // razmik med gumbi v isti vrsti ali stolpcu
    document.querySelectorAll('body *').forEach((el) => {
      if (el.children.length) return;
      const t = (el.textContent || '').trim();
      if (t && t !== t.toUpperCase()) out.push('male črke: ' + t.slice(0, 30));
      if (t && el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow !== 'visible' && el.clientWidth > 0 && !el.closest('svg')) out.push('odrezano besedilo: ' + t.slice(0, 30));
    });
    return out;
  }, loose);
  r.forEach((m) => bad(`${tag}: ${m}`));
}
const saved = (p) => p.evaluate(() => JSON.parse(localStorage.getItem('jezkov-kviz-v1') || '{}'));
async function setLevel(p, want, sel) {
  const names = { 1: 'LAHKO', 2: 'SREDNJE', 3: 'TEŽKO' };
  for (let i = 0; i < 4; i++) {
    const lab = await p.getAttribute(sel, 'aria-label');
    if (lab.includes(names[want])) return;
    await p.click(sel); await p.waitForTimeout(250);
  }
  bad(`stopnje ${want} ni mogoče nastaviti`);
}
/** Središča pikic po potezih (v zaslonskih koordinatah). */
const dotsByStroke = (p) => p.$$eval('.wr-dot', (els) => { const m = {}; els.forEach((e) => { const r = e.getBoundingClientRect(); (m[e.dataset.s] ||= []).push([r.x + r.width / 2, r.y + r.height / 2]); }); return Object.keys(m).sort((a, b) => a - b).map((k) => m[k]); });
async function traceStrokes(p, strokes, jitter = 0) {
  for (const st of strokes) {
    await p.mouse.move(st[0][0], st[0][1]); await p.mouse.down();
    for (const [x, y] of st.slice(1)) await p.mouse.move(x + (Math.random() - 0.5) * jitter, y + (Math.random() - 0.5) * jitter, { steps: 2 });
    await p.mouse.up();
  }
}

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true }); const p = await c.newPage();
    const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
    const T = `${w}x${h}`;
    await openApp(p); await layout(p, `${T} začetek`);
    await p.click('.write-btn'); await p.waitForSelector('.wp-grid'); await p.waitForTimeout(350); await layout(p, `${T} izbira pisanja`, true);
    if ((await p.$$('.wp-item')).length !== 25) bad(`${T}: črk ni 25`);
    await p.click('.wp-tab >> nth=1'); await p.waitForTimeout(200); if ((await p.$$('.wp-item')).length !== 10) bad(`${T}: števk ni 10`);
    await p.click('.wp-tab >> nth=0'); await p.waitForTimeout(200);
    // ---- A na vseh treh stopnjah ----
    await p.click('.wp-item >> nth=0'); await p.waitForSelector('.wr-svg'); await p.waitForTimeout(350); await layout(p, `${T} pisanje A`);
    for (const lvl of [1, 3, 2]) {
      await setLevel(p, 2, '.tlvl');
      const strokes = await dotsByStroke(p);
      if (strokes.length !== 2) bad(`${T}: A ima ${strokes.length} potez(ov)`);
      await setLevel(p, lvl, '.tlvl');
      await p.waitForTimeout(250); await layout(p, `${T} pisanje A stopnja ${lvl}`);
      if (await p.$('.wr-board.is-done')) bad(`${T}: A je takoj opravljen`);
      // polovica poteza ne sme zadostovati
      await traceStrokes(p, [strokes[0].slice(0, Math.floor(strokes[0].length / 2))]);
      if (await p.$('.wr-board.is-done')) bad(`${T} L${lvl}: polovica črke je sprejeta`);
      await p.click('.tagain'); await p.waitForTimeout(250);
      await setLevel(p, lvl, '.tlvl');
      await traceStrokes(p, strokes, 5);
      await p.waitForSelector('.wr-board.is-done', { timeout: 3000 }).catch(() => bad(`${T} L${lvl}: natančna sled A ni sprejeta`));
      if (await p.$('.tnext:disabled')) bad(`${T} L${lvl}: NAPREJ je še onemogočen`);
      if (lvl === 2) {
        const s = await saved(p); if (!(s.written || []).includes('c:A')) bad(`${T}: A ni zapisan med napisanimi`);
        await layout(p, `${T} A opravljen`);
        await p.click('.tnext'); await p.waitForTimeout(400);
        const title = await p.textContent('.wr-text b'); if (!/^B /.test(title)) bad(`${T}: po A ne pride B (${title})`);
      } else { await p.click('.tagain'); await p.waitForTimeout(250); }
    }
    // ---- packanje (B) ne sme biti sprejeto ----
    await setLevel(p, 1, '.tlvl');
    const bb = await p.locator('.wr-board').boundingBox();
    await p.mouse.move(bb.x + 20, bb.y + 20); await p.mouse.down();
    for (let i = 0; i < 90; i++) await p.mouse.move(bb.x + 20 + ((i * 53) % (bb.width - 40)), bb.y + 20 + ((i * 97) % (bb.height - 40)), { steps: 2 });
    await p.mouse.up(); await p.waitForTimeout(300);
    if (await p.$('.wr-board.is-done')) bad(`${T}: packanje je sprejeto`);
    await p.waitForTimeout(1700);
    // ---- pokaži ----
    await p.click('.tshow'); await p.waitForSelector('.wr-head', { timeout: 3000 }).catch(() => bad(`${T}: POKAŽI ne pokaže`));
    await p.waitForSelector('.wr-head', { state: 'detached', timeout: 12000 }).catch(() => bad(`${T}: POKAŽI se ne konča`));
    // ---- ponovi ----
    const sB = await dotsByStroke(p);
    await traceStrokes(p, [sB[0].slice(0, 8)]);
    if ((await p.$$('.wr-dot.on')).length < 3) bad(`${T}: sled ne obarva pikic`);
    await p.click('.tagain'); await p.waitForTimeout(250);
    if ((await p.$$('.wr-dot.on')).length !== 0) bad(`${T}: PONOVI ne počisti`);
    // ---- ime EMA ----
    await p.click('.tall'); await p.waitForSelector('.wp-grid'); await p.waitForTimeout(250);
    await p.click('.wp-tab >> nth=2'); await p.waitForTimeout(250); await layout(p, `${T} izbira imen`, true);
    await p.click('.wp-item >> nth=1'); await p.waitForSelector('.wr-strip'); await p.waitForTimeout(350); await layout(p, `${T} ime EMA`);
    await setLevel(p, 1, '.tlvl');
    for (let k = 0; k < 3; k++) {
      const strokes = await dotsByStroke(p);
      await traceStrokes(p, strokes, 4);
      await p.waitForSelector('.wr-board.is-done', { timeout: 3000 }).catch(() => bad(`${T}: črka ${k + 1} imena ni sprejeta`));
      if (k < 2) { await p.click('.tnext'); await p.waitForTimeout(400); }
    }
    { const s = await saved(p); if (!(s.written || []).includes('i:EMA')) bad(`${T}: EMA ni zapisana`); if ((s.written || []).includes('i:IZAK')) bad(`${T}: IZAK je zapisan, čeprav ga ni napisal`); }
    await p.click('.tall'); await p.waitForSelector('.wp-grid'); await p.waitForTimeout(300);
    if ((await p.$$('.wp-item.done')).length !== 1) bad(`${T}: ni kljukice pri EMA`);
    // ---- kviz po težavnosti ----
    await p.click('.home'); await p.waitForSelector('.start'); await p.waitForTimeout(300);
    for (const lvl of [1, 3]) {
      await p.evaluate(() => { const s = JSON.parse(localStorage.getItem('jezkov-kviz-v1')); s.seen = []; localStorage.setItem('jezkov-kviz-v1', JSON.stringify(s)); });
      await p.reload(); await p.waitForSelector('.lock-screen, .start');
      if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); }
      await p.waitForSelector('.start'); await p.waitForTimeout(300);
      await p.click('.play:has-text("IGRAJ")'); await p.waitForSelector('.lvl-btn'); await p.waitForTimeout(300);
      await layout(p, `${T} izbira kviza`);
      await setLevel(p, lvl, '.lvl-btn');
      await p.click('.tiles-small .tile >> nth=1'); await p.waitForSelector('.quiz'); await p.waitForTimeout(400); // ŠTEVILA
      const s = await saved(p);
      const seen = s.seen || [];
      if (seen.length !== 5) bad(`${T}: krog ima ${seen.length} vprašanj`);
      const wrong = seen.filter((id) => LVL[id] !== lvl);
      if (wrong.length) bad(`${T}: ŠTEVILA, stopnja ${lvl}: vprašanja ${wrong.join(',')} niso te stopnje`);
      await p.click('.home'); await p.waitForSelector('.start'); await p.waitForTimeout(250);
    }
    errs.forEach((e) => bad(`konzola ${T}: ${e}`));
    console.log(`${T}: pisanje (A po treh stopnjah, packanje, pokaži, ponovi, ime EMA) in kviz po težavnosti preverjeni`);
    await c.close();
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
