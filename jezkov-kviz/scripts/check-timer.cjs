/* Dnevna omejitev igranja v brskalniku. Zagon: JK_GESLO=... SIZES=390x844 node scripts/check-timer.cjs [URL] (potrebuje vite preview) */
const { chromium } = require('playwright');
const URL = process.argv[2] || 'http://localhost:4174/';
const SIZES = (process.env.SIZES || '360x640,390x844,640x360,844x390,820x1180,1366x1024').split(',').map((x) => x.split('x').map(Number));
const PW = process.env.JK_GESLO;
if (!PW) { console.log('NAPAKA: nastavi JK_GESLO'); process.exit(1); }
const day = (d = new Date()) => d.toLocaleDateString('sv-SE');
let fails = 0; const bad = (m) => { fails++; console.log('NAPAKA', m); };
const secs = (t) => { const m = /(\d+):(\d\d)/.exec(t || ''); return m ? +m[1] * 60 + +m[2] : -1; };

async function open(b, w, h, seed, { clock = false } = {}) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true, serviceWorkers: 'block' });
  const p = await ctx.newPage();
  p.on('pageerror', (e) => bad(`${w}x${h} napaka strani: ${e.message}`));
  if (clock) await p.clock.install({ time: new Date() });
  await p.addInitScript((s) => { if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); for (const [k, v] of Object.entries(s)) localStorage.setItem(k, v); } }, seed || {});
  await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
  if (await p.$('.lock-screen')) { await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 }); }
  await p.waitForTimeout(300);
  return { ctx, p };
}
const clockText = (p) => p.textContent('.timebar .tb-time');

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    const tag = `${w}x${h}`;
    // 1) začetek dneva: vrstica vidna na vrhu, 30:00, nič ne sega pod njo
    let { ctx, p } = await open(b, w, h, {});
    const bar = await p.evaluate(() => { const e = document.querySelector('.timebar'); if (!e) return null; const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, h: r.height, w: r.width, txt: e.querySelector('.tb-time').textContent, lab: e.querySelector('.tb-lab').textContent, cls: e.className, fs: parseFloat(getComputedStyle(e.querySelector('.tb-time')).fontSize), tr: e.querySelector('.tb-track').getBoundingClientRect().width, aria: e.getAttribute('aria-label') }; });
    if (!bar) { bad(`${tag}: vrstice s časom ni`); await ctx.close(); continue; }
    if (bar.top > 1 || bar.w < w - 2) bad(`${tag}: vrstica ni čez vso širino na vrhu`);
    if (secs(bar.txt) < 1790) bad(`${tag}: na začetku ni 30:00 (${bar.txt})`);
    if (bar.fs < 24) bad(`${tag}: številke časa so premajhne (${bar.fs}px)`);
    if (bar.tr < 40) bad(`${tag}: črta časa je preozka (${bar.tr})`);
    if (!/OSTALO/.test(bar.lab) || !/ŠE \d+ MINUT/.test(bar.aria)) bad(`${tag}: oznaka ali aria (${bar.lab} / ${bar.aria})`);
    const over = await p.evaluate((bh) => [...document.querySelectorAll('.playfield button, .playfield .screen *')].filter((e) => { const r = e.getBoundingClientRect(); return r.height > 0 && r.top < bh - 1; }).map((e) => e.className).slice(0, 3), bar.bottom);
    if (over.length) bad(`${tag}: vsebina sega pod vrstico: ${over}`);
    const ov = await p.evaluate(() => { const de = document.documentElement; return de.scrollHeight > innerHeight + 1 || de.scrollWidth > innerWidth + 1; });
    if (ov) bad(`${tag}: drsenje strani`);
    // vse glavne zaslone preglej: gumbi ≥ 80, pod vrstico, znotraj zaslona
    const small = async (name) => { const r = await p.evaluate((bh) => [...document.querySelectorAll('.playfield button, .timeup button')].filter((e) => e.offsetParent !== null && !e.closest('.wp-grid')).map((e) => ({ c: e.className, r: e.getBoundingClientRect() })).filter((x) => x.r.width < 79.5 || x.r.height < 79.5 || x.r.top < bh - 1 || x.r.bottom > innerHeight + 1 || x.r.right > innerWidth + 1).map((x) => `${x.c} ${Math.round(x.r.width)}x${Math.round(x.r.height)}@${Math.round(x.r.top)}`), bar.bottom); if (r.length) bad(`${tag} ${name}: ${r.join('; ')}`); };
    await small('začetni');
    await p.click('.play:not(.draw-btn):not(.write-btn)'); await p.waitForSelector('.tiles-big'); await small('izbira');
    await p.click('.home'); await p.waitForSelector('.start');
    await p.click('.draw-btn'); await p.waitForSelector('.draw, .paper, .wr-board, canvas'); await p.waitForTimeout(200);
    const dr = await p.evaluate((bh) => { const de = document.documentElement; return { over: de.scrollHeight > innerHeight + 1, top: Math.min(...[...document.querySelectorAll('.playfield button')].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect().top)) >= bh - 1 }; }, bar.bottom);
    if (dr.over || !dr.top) bad(`${tag}: risanje: drsenje ali gumb pod vrstico`);
    await ctx.close();

    // 2) cone: oranžno pri 5 min, rdeče pri 1 min
    for (const [left, cls] of [[240, 'z-warn'], [45, 'z-last']]) {
      ({ ctx, p } = await open(b, w, h, { 'jezkov-kviz-cas': JSON.stringify({ day: day(), used: 1800 - left, bonus: 0 }) }));
      const c = await p.getAttribute('.timebar', 'class');
      if (!c.includes(cls)) bad(`${tag}: pri ${left} s ni ${cls} (${c})`);
      await ctx.close();
    }

    // 3) nastavljen krajši čas, nov dan ponastavi, včerajšnja poraba se ne prenese
    ({ ctx, p } = await open(b, w, h, { 'jezkov-kviz-v1': JSON.stringify({ settings: { rounds: 3, breaks: true, calm: false, limit: 15 } }), 'jezkov-kviz-cas': JSON.stringify({ day: '2000-01-01', used: 99999, bonus: 99 }) }));
    const t15 = secs(await clockText(p)); if (t15 < 890 || t15 > 900) bad(`${tag}: omejitev 15 minut in nov dan (${t15})`);
    await ctx.close();

    // 4) iztek časa: zaslon čez vse, napačno geslo, pravilno geslo, podaljšanje
    ({ ctx, p } = await open(b, w, h, { 'jezkov-kviz-cas': JSON.stringify({ day: day(), used: 1800 - 3, bonus: 0 }) }));
    for (let i = 0; i < 6; i++) { await p.mouse.move(10 + i, 10 + i); await p.waitForTimeout(700); }
    await p.waitForSelector('.timeup', { timeout: 8000 }).catch(() => bad(`${tag}: ob izteku ni zaslona`));
    if (await p.$('.timeup')) {
      const cov = await p.evaluate(() => { const r = document.querySelector('.timeup').getBoundingClientRect(); return r.width >= innerWidth - 1 && r.height >= innerHeight - 1; });
      if (!cov) bad(`${tag}: zaslon ob izteku ne pokrije vsega`);
      const lowers = await p.evaluate(() => [...document.querySelectorAll('.timeup *')].filter((e) => !e.children.length && (e.textContent || '').trim() && e.textContent.trim() !== e.textContent.trim().toUpperCase()).length);
      if (lowers) bad(`${tag}: male črke na zaslonu ob izteku`);
      await p.click('.parent-open'); await p.waitForSelector('#tu-geslo');
      await p.fill('#tu-geslo', 'napacno-geslo'); await p.press('#tu-geslo', 'Enter'); await p.waitForSelector('.lock-msg:has-text("NAPAČNO")', { timeout: 15000 }).catch(() => bad(`${tag}: napačno geslo ni zavrnjeno`));
      if (!(await p.$('.timeup'))) bad(`${tag}: napačno geslo je odklenilo`);
      await p.fill('#tu-geslo', PW); await p.press('#tu-geslo', 'Enter'); await p.waitForSelector('.tu-opts', { timeout: 20000 }).catch(() => bad(`${tag}: pravilno geslo ne odpre izbire`));
      const small2 = await p.evaluate(() => [...document.querySelectorAll('.timeup button')].filter((e) => e.offsetParent && (e.getBoundingClientRect().height < 79.5 || e.getBoundingClientRect().bottom > innerHeight + 1 || e.getBoundingClientRect().top < -1)).map((e) => e.className));
      if (small2.length) bad(`${tag}: gumbi ob podaljšanju premajhni ali izven zaslona ${small2}`);
      await p.click('.tu-opts button:nth-child(1)'); await p.waitForTimeout(400);
      if (await p.$('.timeup')) bad(`${tag}: po podaljšanju zaslon ostane`);
      const t = secs(await clockText(p)); if (t < 880 || t > 905) bad(`${tag}: po +15 min ni ~15:00 (${t})`);
      await p.reload(); await p.waitForSelector('.start'); await p.waitForTimeout(300);
      const t2 = secs(await clockText(p)); if (t2 < 860 || t2 > 905) bad(`${tag}: stanje po ponovnem nalaganju se ne ohrani (${t2})`);
    }
    await ctx.close();

    // 5) brez dotikov čas ne teče (lažna ura): 100 s mirovanja = največ 90 s
    ({ ctx, p } = await open(b, w, h, {}, { clock: true }));
    await p.clock.runFor(100000);
    const idle = 1800 - secs(await clockText(p)); if (idle > 92 || idle < 60) bad(`${tag}: mirovanje 100 s je odštelo ${idle} s (pričakovano ≤ 90)`);
    await p.clock.runFor(100000);
    const idle2 = 1800 - secs(await clockText(p)); if (idle2 > 94) bad(`${tag}: dolgo mirovanje še naprej odšteva (${idle2} s)`);
    await p.mouse.move(50, 200); await p.clock.runFor(10000);
    const act = 1800 - secs(await clockText(p)); if (act < idle2 + 8) bad(`${tag}: po dotiku čas spet ne teče (${act} vs ${idle2})`);
    await ctx.close();
    console.log(`${tag} pregledano`);
  }
  await b.close();
  console.log(fails ? `NAPAK: ${fails}` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
