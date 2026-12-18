/* Preverjanje igre SPOMIN S POŠASTMI: široka ploščica na izbirnem zaslonu, igra do konca na vseh treh težavnostih,
   pravilno število kartic, napačen par se obrne nazaj, dvojni dotik ne naredi napake, krog se šteje enkrat.
   Zagon (predogled na 4174): JK_GESLO=... NODE_PATH=$(npm root -g) node scripts/check-posasti.cjs
   Razvoj brez zaklepa: URL=http://localhost:5199/ (datoteko druzina.enc strežnik ne sme postreči).
   Velikosti: SIZES="360x640,640x360" (privzeto šest). Posnetki: SHOTS=mapa. */
const { chromium } = require('playwright');
const URL = process.env.URL || 'http://localhost:4174/';
const PW = process.env.JK_GESLO;
const SIZES = (process.env.SIZES || '360x640,390x844,640x360,844x390,820x1180,1366x1024').split(',').map((s) => s.split('x').map(Number));
const SHOTS = process.env.SHOTS;
const PAIRS = { 1: 3, 2: 4, 3: 6 };
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

async function openApp(p, level) {
  await p.addInitScript((lv) => {
    try {
      localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 }));
      if (!sessionStorage.getItem('f')) { sessionStorage.setItem('f', '1'); localStorage.setItem('jezkov-kviz-v1', JSON.stringify({ level: lv, settings: { rounds: 99, breaks: false, calm: false, limit: 30 } })); }
    } catch (e) { /* */ }
  }, level);
  if (!PW) await p.route('**/druzina.enc', (r) => r.fulfill({ status: 404, body: '' }));
  await p.goto(URL); await p.waitForSelector('.lock-screen, .start');
  if (await p.$('.lock-screen')) {
    if (!PW) { bad('zaklep brez gesla: nastavi JK_GESLO'); process.exit(1); }
    await p.fill('.lock-input', PW); await p.click('.lock-go'); await p.waitForSelector('.start', { timeout: 20000 });
  }
  await p.waitForTimeout(300);
}

async function layout(p, tag) {
  const r = await p.evaluate(() => {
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
      const rowOverlap = a.top < c.bottom - 1 && c.top < a.bottom - 1, colOverlap = a.left < c.right - 1 && c.left < a.right - 1;
      const gx = Math.max(c.left - a.right, a.left - c.right), gy = Math.max(c.top - a.bottom, a.top - c.bottom);
      if (!/rg-card/.test(bs[i][0].className) || !/rg-card/.test(bs[j][0].className)) continue;
      if (rowOverlap && gx >= 0 && gx < 7.5) out.push(`razmik ${Math.round(gx)} px ${bs[i][0].className}/${bs[j][0].className}`);
      if (colOverlap && gy >= 0 && gy < 7.5) out.push(`razmik ${Math.round(gy)} px (navpično) ${bs[i][0].className}/${bs[j][0].className}`);
    }
    document.querySelectorAll('.tile-label b,.tile-label i,.tile-label').forEach((l) => {
      if (l.scrollWidth > l.clientWidth + 2) out.push(`besedilo odrezano ${l.className}: ${l.textContent}`);
    });
    return out;
  });
  r.forEach((m) => bad(`${tag}: ${m}`));
}

/** Odigra krog: odkrije pare po vrsti (spomni se, kaj je bilo pod karticami), vmes preveri napačen par. */
async function play(p, tag, level) {
  const n = PAIRS[level] * 2;
  const cards = await p.$$('.rg-card');
  if (cards.length !== n) bad(`${tag}: ${cards.length} kartic namesto ${n}`);
  await layout(p, `${tag}.zacetek`);
  const known = new Array(n).fill(null);
  const peek = async (i) => { await (await p.$$('.rg-card'))[i].click(); await p.waitForTimeout(60); return p.evaluate((i) => document.querySelectorAll('.rg-card')[i].dataset.m || null, i); };
  // 1) napačni pari: odpri po dve karticah, dokler ne poznamo vseh (vmes dvojni dotik na isto kartico)
  let wrongSeen = false;
  for (let i = 0; i < n; i++) {
    if (known[i]) continue;
    const a = await peek(i); known[i] = a;
    if (!a) { bad(`${tag}: kartica ${i} se ni odprla`); return; }
    await (await p.$$('.rg-card'))[i].click({ force: true }).catch(() => {});   // isto kartico še enkrat: ne sme narediti nič
    let j = known.findIndex((m, k) => k !== i && m === a);
    if (j < 0) {
      j = known.findIndex((m, k) => k > i && !m);
      if (j < 0) break;
      const b = await peek(j); known[j] = b;
      if (a === b) { await p.waitForTimeout(1000); continue; }
      wrongSeen = true;
      const faces = await p.$$eval('.rg-card.face:not(.matched)', (x) => x.length);
      if (faces !== 2) bad(`${tag}: po napačnem paru je odprtih ${faces} kartic`);
      await (await p.$$('.rg-card'))[(j + 1) % n].click({ force: true }).catch(() => {});  // tretja med obračanjem: ignorirana
      if (await p.$$eval('.rg-card.face:not(.matched)', (x) => x.length) !== 2) bad(`${tag}: tretja kartica se je odprla med obračanjem`);
      await p.waitForTimeout(1500);
      if (await p.$$eval('.rg-card.face:not(.matched)', (x) => x.length) !== 0) bad(`${tag}: napačen par se ni obrnil nazaj`);
    } else {
      await (await p.$$('.rg-card'))[j].click(); await p.waitForTimeout(1000);
    }
  }
  if (SHOTS) await p.screenshot({ path: `${SHOTS}/${tag.replace(/[^a-z0-9.-]/gi, '_')}-sredina.png` });
  // 2) poišči še neodkrite pare po spominu
  for (let guard = 0; guard < 30; guard++) {
    if (await p.$('.result')) break;
    const state = await p.$$eval('.rg-card', (x) => x.map((c) => c.classList.contains('matched')));
    const free = state.map((m, i) => (m ? -1 : i)).filter((i) => i >= 0);
    if (!free.length) break;
    const first = free[0];
    const mate = free.find((i) => i !== first && known[i] && known[i] === known[first]);
    if (mate === undefined) { // še neznana: odpri naslednjo neznano
      const unk = free.find((i) => !known[i]);
      if (unk === undefined) { bad(`${tag}: ni para za kartico ${first}`); break; }
      known[unk] = await peek(unk); await p.waitForTimeout(1400); continue;
    }
    await (await p.$$('.rg-card'))[first].click(); await p.waitForTimeout(60);
    await (await p.$$('.rg-card'))[mate].click(); await p.waitForTimeout(1000);
  }
  if (!wrongSeen && level > 1) console.log(`  (${tag}: napačen par ni bil preizkušen)`);
  await p.waitForSelector('.result', { timeout: 6000 }).catch(() => bad(`${tag}: konec kroga ni prišel`));
  await layout(p, `${tag}.konec`);
  const t = await p.evaluate(() => JSON.parse(localStorage.getItem('jezkov-kviz-v1') || '{}'));
  const today = new Date().toLocaleDateString('sv-SE');
  if ((t.days || {})[today] !== 1 || t.total !== 1) bad(`${tag}: krog se ni štel natanko enkrat (${JSON.stringify(t.days)}, skupaj ${t.total})`);
  await p.click('.result .play'); await p.waitForTimeout(500);
  if (!(await p.$('.reward-opts, .reward, .screen.reward'))) { const cls = await p.evaluate(() => document.querySelector('.screen')?.className); if (!/reward/.test(cls || '')) bad(`${tag}: po koncu ni nagrade (${cls})`); }
}

(async () => {
  const b = await chromium.launch();
  for (const [w, h] of SIZES) {
    for (const level of [1, 2, 3]) {
      const tag = `${w}x${h}.l${level}`;
      const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true });
      const p = await ctx.newPage(); const errs = [];
      p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && !(!PW && /404/.test(m.text())) && errs.push(m.text()));
      await openApp(p, level);
      await p.click('.play'); await p.waitForSelector('.tiles-big'); await p.waitForTimeout(350);
      if (level === 2) await layout(p, `${tag}.izbira`);
      if (SHOTS) await p.screenshot({ path: `${SHOTS}/${tag}-izbira.png` });
      const label = await p.$eval('.tile-wide', (e) => e.getAttribute('aria-label'));
      if (label !== 'SPOMIN S POŠASTMI') bad(`${tag}: napis ploščice "${label}"`);
      await p.click('.tile-wide'); await p.waitForSelector('.rg-grid'); await p.waitForTimeout(400);
      if (SHOTS) await p.screenshot({ path: `${SHOTS}/${tag}-igra.png` });
      await play(p, tag, level);
      if (errs.length) bad(`${tag}: napake v konzoli: ${errs.slice(0, 2).join(' | ')}`);
      // mala črka na zaslonu (razen v aria): samo VELIKE TISKANE ČRKE
      await ctx.close();
      console.log(`${tag} konec`);
    }
  }
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})();
