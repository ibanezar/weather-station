/*
 * tools/test_cam_ui.mjs — komponenta vremenske kamere (cam/cam.js + cam.css) v pravem brskalniku.
 * ROČNO (Playwright, ni v CI): worker je lažen (page.route), ura je lažna (page.clock), zato ni
 * odvisno od delovanja Cloudflara. Preveri:
 *   - sveža slika se prikaže, okvir ima stalno razmerje stranic (CLS), starost je »pravkar« / »pred N min«,
 *   - starejša od 30 min ali nedosegljiv vir: »Kamera trenutno ni na voljo«, slika ni vidna,
 *   - starost se šteje po uri strežnika in sama preide v »ni na voljo«, ko mine 30 min,
 *   - anketiranje na 5 min, ob napaki z naraščajočim zamikom (30 s, 60 s …), nova slika = nov naslov (?t=),
 *   - skrit element (preprosti pogled) ne naredi nobene zahteve, skrit zavihek ustavi anketiranje,
 *   - ponoči (zjutraj sonce pod −3°, zvečer pod −12°) je kartica skrita in ne naredi nobene zahteve; ob zori se pokaže in začne
 *     anketirati; ko se zvečer stemni, izgine in anketiranje stoji; data-always skrivanje izklopi,
 *   - dostopnost: alt, role=status, ime povezave,
 *   - časovni zdrs: brez posnetkov ni gumba, gumb ne premakne postavitve, nič se ne prenese pred klikom, klik
 *     zažene pravi H.264 posnetek (zgrajen z ffmpeg), izbirnik dneva, Esc/»Nazaj« vrneta sliko, napaka predvajanja,
 *     neveljaven datum v seznamu se zavrže, največ 7 dni, ponoči se video zapre, reduced-motion ne zažene sam,
 *     okvir se ob odprtju videa ne spremeni (21/9 in 4/3).
 * Poganjanje: PW=$(npm root -g)/playwright node tools/test_cam_ui.mjs
 */
import fs from 'node:fs';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || 'playwright');

const BASE = 'https://cam-upload.filip-eremita.workers.dev';
const PAGE_URL = 'https://meteorec.si/__cam_test__/';
const CSS = fs.readFileSync(path.join(ROOT, 'cam', 'cam.css'), 'utf8');
const JS = fs.readFileSync(path.join(ROOT, 'cam', 'cam.js'), 'utf8');

// Najmanjši veljaven JPEG 8 × 6 (1x1 ni dovolj za okvir z object-fit; vsebina ni pomembna).
const JPEG = Buffer.from('/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAAGAAgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD7/ooooA//2Q==', 'base64');

// Pravi H.264 posnetek (1 s, 320×240, faststart), kot ga sestavi tools/build_cam_timelapse.py.
const MP4 = (() => {
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'camtl-')), 'v.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc=size=320x240:rate=12:duration=1',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f]);
  return fs.readFileSync(f);
})();

let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };

/** Lažen worker: stanje, ki ga test spreminja, in števec zahtev. */
function makeServer() {
  // tl = seznam datumov za /timelapse.json (null = 404); mp4 = 'ok' | '404'
  const s = { meta: null, status: 200, jsonHits: 0, jpgUrls: [], tl: null, tlHits: 0, mp4Urls: [], mp4: 'ok', tlRaw: null };
  s.fresh = (ageS = 0, updated = Date.now() - ageS * 1000) => { s.meta = { updated: new Date(updated).toISOString(), size: 417741, age_s: ageS }; s.status = 200; };
  return s;
}

async function open(browser, srv, { hidden = false, ratio = '', time = '2026-12-11T10:00:00Z', attrs = '', ctxOpts = {}, viewport = { width: 390, height: 844 } } = {}) {
  const ctx = await browser.newContext({ viewport, ...ctxOpts });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.clock.install({ time: new Date(time) });
  await page.route(`${BASE}/**`, async (route) => {
    const u = new URL(route.request().url());
    const cors = { 'access-control-allow-origin': 'https://meteorec.si' };
    if (u.pathname === '/latest.json') {
      srv.jsonHits++;
      if (srv.status !== 200 || !srv.meta) return route.fulfill({ status: srv.status === 200 ? 404 : srv.status, headers: cors, body: '{"error":"x"}' });
      return route.fulfill({ status: 200, headers: { ...cors, 'content-type': 'application/json' }, body: JSON.stringify(srv.meta) });
    }
    if (u.pathname === '/latest.jpg') {
      srv.jpgUrls.push(u.pathname + u.search);
      return route.fulfill({ status: 200, headers: { ...cors, 'content-type': 'image/jpeg' }, body: JPEG });
    }
    if (u.pathname === '/timelapse.json') {
      srv.tlHits++;
      if (srv.tlRaw) return route.fulfill({ status: 200, headers: { ...cors, 'content-type': 'application/json' }, body: JSON.stringify(srv.tlRaw) });
      if (!srv.tl) return route.fulfill({ status: 404, headers: cors, body: '{"error":"x"}' });
      return route.fulfill({ status: 200, headers: { ...cors, 'content-type': 'application/json' },
        body: JSON.stringify({ days: srv.tl.map((d) => ({ date: d, size: MP4.length, updated: d + 'T02:30:00.000Z', url: `/timelapse/${d}.mp4` })) }) });
    }
    if (/^\/timelapse\/\d{4}-\d{2}-\d{2}\.mp4$/.test(u.pathname)) {
      srv.mp4Urls.push(u.pathname);
      if (srv.mp4 === '404') return route.fulfill({ status: 404, headers: cors, body: '{"error":"not_found"}' });
      const rng = /^bytes=(\d+)-(\d*)$/.exec(route.request().headers()['range'] || '');
      const hdr = { ...cors, 'content-type': 'video/mp4', 'accept-ranges': 'bytes' };
      if (rng) {
        const a = Number(rng[1]); const b = rng[2] ? Math.min(Number(rng[2]), MP4.length - 1) : MP4.length - 1;
        return route.fulfill({ status: 206, headers: { ...hdr, 'content-range': `bytes ${a}-${b}/${MP4.length}` }, body: MP4.subarray(a, b + 1) });
      }
      return route.fulfill({ status: 200, headers: hdr, body: MP4 });
    }
    return route.fulfill({ status: 404, body: '' });
  });
  const html = `<!doctype html><html lang="sl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>:root{--muted:#8a94a6;--blue:#3b82f6;--r-md:14px}body{margin:0;font:16px sans-serif;background:#0a0f1c;color:#e8eef7}
.card{margin:16px;padding:16px;border-radius:20px;background:#121a2b}.chart-hdr{display:flex;justify-content:space-between;margin-bottom:8px}</style>
<style>${CSS}</style></head><body>
<div style="height:${hidden ? 0 : 0}px"></div>
<div class="card chart-card wxcam" data-wxcam ${attrs} ${ratio ? `style="--wxcam-ar:${ratio}"` : ''} ${hidden ? 'hidden' : ''}>
  <div class="chart-hdr"><span>Kamera na Rečici</span><span class="chart-range" data-wxcam-time></span></div>
  <div data-wxcam-frame></div>
</div>
<script>${JS}</script></body></html>`;
  await page.route(PAGE_URL, (r) => r.fulfill({ status: 200, contentType: 'text/html', body: html }));
  await page.route('https://meteorec.si/logo.svg', (r) => r.fulfill({ status: 200, contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="20" fill="#f59e0b"/></svg>' }));
  await page.addInitScript(() => {
    window.__cls = 0;
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true });
  });
  await page.goto(PAGE_URL);
  return { ctx, page, errors };
}

const state = (p) => p.evaluate(() => document.querySelector('[data-wxcam]').dataset.wxcamState);
const text = (p, sel) => p.evaluate((s) => document.querySelector(s)?.textContent.trim(), sel);
const frameBox = (p) => p.evaluate(() => { const r = document.querySelector('.wxcam-frame').getBoundingClientRect(); return { w: r.width, h: r.height }; });
const settle = async (p, ms = 300) => { await p.clock.runFor(ms); await p.waitForTimeout(150); };

const browser = await chromium.launch();
try {
  // ── 1. sveža slika ──
  {
    const srv = makeServer();
    srv.fresh(5);
    const { ctx, page, errors } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    check(await state(page) === 'live', 'sveža slika: stanje live');
    check((await text(page, '[data-wxcam-time]')) === 'pravkar', 'starost 5 s: »pravkar« (' + await text(page, '[data-wxcam-time]') + ')');
    const nat = await page.evaluate(() => document.querySelector('.wxcam-img').naturalWidth);
    check(nat > 0, 'slika je naložena (naturalWidth ' + nat + ')');
    const href = await page.evaluate(() => document.querySelector('.wxcam-link').href);
    check(/\/latest\.jpg\?t=\d+$/.test(href), 'povezava vodi na to isto sliko z ?t= (' + href.replace(BASE, '') + ')');
    const box = await frameBox(page);
    check(Math.abs(box.w / box.h - 4 / 3) < 0.01, 'okvir ima razmerje 4/3 (' + (box.w / box.h).toFixed(3) + ')');
    check(await page.evaluate(() => !!document.querySelector('.wxcam-img').alt), 'slika ima alt besedilo');
    check(await page.evaluate(() => document.querySelector('.wxcam-msg').getAttribute('role') === 'status'), 'sporočilo ima role=status');
    check(await page.evaluate(() => !!document.querySelector('.wxcam-link').getAttribute('aria-label')), 'povezava ima ime (aria-label)');
    check(await page.evaluate(() => document.querySelector('.wxcam-msg').hidden), 'sporočilo je skrito, ko je slika vidna');
    check(await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-frame'), '::after').content) === '"Pogled proti JZ"', 'žig »Pogled proti JZ« je na sliki');
    check((await page.evaluate(() => document.querySelector('.wxcam-img').alt)).includes('jugozahod'), 'alt besedilo omenja jugozahod');
    check(await page.evaluate(() => window.__cls) < 0.01, 'CLS < 0,01 (' + (await page.evaluate(() => window.__cls)).toFixed(4) + ')');
    // ── logotip in temperatura na sliki ──
    const disp = (sel) => page.evaluate((q) => { const e = document.querySelector(q); return e ? getComputedStyle(e).display : 'ni'; }, sel);
    check(await disp('.wxcam-brand') !== 'none', 'logotip je viden na živi sliki');
    check(await page.evaluate(() => document.querySelector('.wxcam-brand img').naturalWidth > 0), 'logotip se naloži (/logo.svg)');
    check(await disp('.wxcam-temp') === 'none' && await page.evaluate(() => document.querySelector('.wxcam-temp').hidden), 'brez meritve temperature ni (ni izmišljene vrednosti)');
    const sendObs = (temp, ageMin) => page.evaluate(([t, a]) => { window.__wxObs = { temp: t, t: Date.now() - a * 60000 }; document.dispatchEvent(new CustomEvent('wx:obs', { detail: window.__wxObs })); }, [temp, ageMin]);
    await sendObs(-6.04, 2);
    check((await text(page, '.wxcam-temp')) === '\u22126,0\u00a0°C', 'temperatura: pravi minus, decimalna vejica, nelomljiv presledek (' + await text(page, '.wxcam-temp') + ')');
    check(await disp('.wxcam-temp') !== 'none', 'sveža temperatura je vidna');
    check(await page.evaluate(() => /IREICA1/.test(document.querySelector('.wxcam-temp').title)), 'temperatura v naslovu pove vir (IREICA1)');
    await sendObs(-0.04, 2);
    check((await text(page, '.wxcam-temp')) === '0,0\u00a0°C', '−0,04 se izpiše kot 0,0 (brez »−0,0«)');
    await sendObs(12.46, 2);
    check((await text(page, '.wxcam-temp')) === '12,5\u00a0°C', 'pozitivna: 12,5 °C');
    await sendObs(5, 31);
    check(await page.evaluate(() => document.querySelector('.wxcam-temp').hidden), 'meritev starejša od 30 min se ne prikaže');
    await sendObs(5, -20);
    check(await page.evaluate(() => document.querySelector('.wxcam-temp').hidden), 'meritev iz prihodnosti se ne prikaže');
    await page.evaluate(() => { window.__wxObs = { temp: NaN, t: Date.now() }; document.dispatchEvent(new CustomEvent('wx:obs')); });
    check(await page.evaluate(() => document.querySelector('.wxcam-temp').hidden), 'neveljavna vrednost se ne prikaže');
    await sendObs(7.2, 1);
    const bb = await page.evaluate(() => { const f = document.querySelector('.wxcam-frame').getBoundingClientRect(); const b = document.querySelector('.wxcam-brand').getBoundingClientRect(); const t = document.querySelector('.wxcam-temp').getBoundingClientRect();
      return { brandInside: b.left >= f.left && b.bottom <= f.bottom + 0.5, tempInside: t.right <= f.right + 0.5 && t.top >= f.top, brandBottom: b.top > f.top + f.height / 2, tempTop: t.bottom < f.top + f.height / 2 }; });
    check(bb.brandInside && bb.brandBottom, 'logotip je znotraj okvirja spodaj levo');
    check(bb.tempInside && bb.tempTop, 'temperatura je znotraj okvirja zgoraj desno');
    check(await page.evaluate(() => window.__cls) < 0.01, 'dodatka na sliki ne premakneta postavitve (CLS ' + (await page.evaluate(() => window.__cls)).toFixed(4) + ')');
    check(errors.length === 0, 'brez napak v konzoli');
    await ctx.close();
  }

  // ── 2. starost po uri strežnika, pa še sprememba čez čas ──
  {
    const srv = makeServer();
    srv.fresh(12 * 60); // 12 min
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]');
    check((await text(page, '[data-wxcam-time]')) === 'pred 12 min', 'starost 12 min: »pred 12 min« (' + await text(page, '[data-wxcam-time]') + ')');
    await page.clock.runFor(90 * 1000);
    await settle(page);
    check((await text(page, '[data-wxcam-time]')) === 'pred 13 min', 'po 90 s se starost poveča brez nove zahteve (' + await text(page, '[data-wxcam-time]') + ')');
    check(srv.jsonHits === 1, 'v tej minuti ni bilo druge zahteve latest.json (' + srv.jsonHits + ')');
    await ctx.close();
  }

  // ── 3. zastarela slika (strežnik pove starost 3 h) ──
  {
    const srv = makeServer();
    srv.fresh(3 * 3600);
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="stale"]', { timeout: 5000 });
    check((await text(page, '.wxcam-msg')) === 'Kamera trenutno ni na voljo', 'starejša od 30 min: »Kamera trenutno ni na voljo«');
    check((await text(page, '[data-wxcam-time]')).startsWith('zadnja slika '), 'prikazan je čas zadnje slike (' + await text(page, '[data-wxcam-time]') + ')');
    check(await page.evaluate(() => document.querySelector('.wxcam-link').hidden), 'slika ni vidna');
    check(srv.jpgUrls.length === 0, 'zastarele slike se sploh ne prenese');
    check(await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-frame'), '::after').content) === 'none', 'brez slike (ni na voljo) tudi žiga smeri ni');
    check(await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-brand')).display) === 'none', 'brez slike tudi logotipa ni');
    const box = await frameBox(page);
    check(Math.abs(box.w / box.h - 4 / 3) < 0.01, 'okvir ostane enake velikosti tudi brez slike');
    await ctx.close();
  }

  // ── 4. slika postane zastarela sama (29 min -> 31 min), nič novega s strežnika ──
  {
    const srv = makeServer();
    srv.fresh(29 * 60);
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]');
    await page.clock.runFor(2 * 60 * 1000);
    await settle(page);
    check(await state(page) === 'stale', 'čez 2 min je 29 min stara slika zastarela (stanje ' + await state(page) + ')');
    await ctx.close();
  }

  // ── 5. anketiranje: po 5 min nova zahteva, nova slika dobi nov ?t= ──
  {
    const srv = makeServer();
    srv.fresh(60);
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]');
    check(srv.jsonHits === 1 && srv.jpgUrls.length === 1, 'ob nalaganju ena zahteva latest.json in ena slike');
    const firstT = srv.jpgUrls[0];
    await page.clock.runFor(4 * 60 * 1000);
    await settle(page);
    check(srv.jsonHits === 1, 'pred 5 min ni nove zahteve');
    srv.fresh(10); // nova slika
    await page.clock.runFor(61 * 1000);
    await settle(page, 800);
    check(srv.jsonHits === 2, 'po 5 min ena nova zahteva latest.json (' + srv.jsonHits + ')');
    check(srv.jpgUrls.length === 2 && srv.jpgUrls[1] !== firstT, 'nova slika ima nov naslov (?t=)');
    check((await text(page, '[data-wxcam-time]')) === 'pravkar', 'po novi sliki je starost spet »pravkar«');
    await ctx.close();
  }

  // ── 6. nedosegljiv vir: napaka, nato zamik 30 s, 60 s; ob vrnitvi se okrepi ──
  {
    const srv = makeServer();
    srv.status = 500;
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="error"]', { timeout: 5000 });
    check((await text(page, '.wxcam-msg')) === 'Kamera trenutno ni na voljo', 'worker 500: »Kamera trenutno ni na voljo«');
    const hits1 = srv.jsonHits;
    await page.clock.runFor(31 * 1000); await settle(page);
    check(srv.jsonHits === hits1 + 1, 'ponovni poskus po 30 s (' + srv.jsonHits + ')');
    await page.clock.runFor(31 * 1000); await settle(page);
    check(srv.jsonHits === hits1 + 1, 'naslednji poskus še ne čez 31 s (zamik se podvoji)');
    srv.fresh(20);
    await page.clock.runFor(31 * 1000); await settle(page, 800);
    check(await state(page) === 'live', 'ko worker spet dela, se slika prikaže (stanje ' + await state(page) + ')');
    await ctx.close();
  }

  // ── 7. skrit element (preprosti pogled) ne naredi nobene zahteve ──
  {
    const srv = makeServer();
    srv.fresh(5);
    const { ctx, page } = await open(browser, srv, { hidden: true });
    await page.clock.runFor(10 * 60 * 1000); await settle(page);
    check(srv.jsonHits === 0 && srv.jpgUrls.length === 0, 'skrit element: nobene zahteve (json ' + srv.jsonHits + ', slik ' + srv.jpgUrls.length + ')');
    await ctx.close();
  }

  // ── 8. skrit zavihek ustavi anketiranje, vrnitev osveži ──
  {
    const srv = makeServer();
    srv.fresh(5);
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]');
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await page.clock.runFor(12 * 60 * 1000); await settle(page);
    check(srv.jsonHits === 1, 'v skritem zavihku ni anketiranja (' + srv.jsonHits + ')');
    srv.fresh(20);
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await settle(page, 800);
    check(srv.jsonHits === 2, 'ob vrnitvi na zavihek takoj osveži (' + srv.jsonHits + ')');
    await ctx.close();
  }

  // ── 9. drugo razmerje stranic prek --wxcam-ar ──
  {
    const srv = makeServer();
    srv.fresh(5);
    const { ctx, page } = await open(browser, srv, { ratio: '16/9' });
    await page.waitForSelector('[data-wxcam-state="live"]');
    const box = await frameBox(page);
    check(Math.abs(box.w / box.h - 16 / 9) < 0.01, 'razmerje 16/9 prek CSS spremenljivke (' + (box.w / box.h).toFixed(3) + ')');
    await ctx.close();
  }

  // ── 10. ponoči je kartica skrita in brez zahtev; ob zori se pokaže ──
  {
    const srv = makeServer();
    srv.fresh(5);
    // 11. 12. ob 19:00 UTC je trdna noč (sonce ~ −30°)
    const { ctx, page } = await open(browser, srv, { time: '2026-12-11T19:00:00Z' });
    await page.clock.runFor(2000); await settle(page);
    const disp = await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display);
    check(disp === 'none', 'ponoči je kartica skrita (display ' + disp + ')');
    check(srv.jsonHits === 0 && srv.jpgUrls.length === 0, 'ponoči nobene zahteve (json ' + srv.jsonHits + ', slik ' + srv.jpgUrls.length + ')');
    await page.clock.runFor(5 * 60 * 60 * 1000); await settle(page);   // do 00:00 UTC: še vedno noč
    check(srv.jsonHits === 0, 'cele noči nobene zahteve (' + srv.jsonHits + ')');
    // zora: 12. 12. sonce preseže −3° (zjutraj velja ta meja) okoli 06:10 UTC; do 06:30 UTC je zagotovo gor
    await page.clock.runFor(6.5 * 60 * 60 * 1000); await settle(page, 1500);
    const disp2 = await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display);
    check(disp2 !== 'none', 'ob zori se kartica spet pokaže (display ' + disp2 + ')');
    await page.waitForFunction(() => document.querySelector('[data-wxcam]').dataset.wxcamState === 'live', null, { timeout: 5000 }).catch(() => {});
    check(srv.jsonHits >= 1, 'po zori se začne anketirati (' + srv.jsonHits + ')');
    await ctx.close();
  }

  // ── 11. stemni se med ogledom: kartica izgine in anketiranje stoji ──
  {
    const srv = makeServer();
    srv.fresh(5);
    // 11. 12. ob 14:00 UTC je še dan (sonce ~ +4°); zvečer pade pod −12° okoli 16:28 UTC (17:28 po naši uri)
    const { ctx, page } = await open(browser, srv, { time: '2026-12-11T14:00:00Z' });
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    check(await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display) !== 'none', 'popoldne je kartica vidna');
    await page.clock.runFor(2 * 60 * 60 * 1000 + 15 * 60 * 1000); await settle(page);   // 16:15 UTC = 17:15: mrak, še vidna
    check(await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display) !== 'none', 'ob 17:15 (mrak) je kartica še vidna');
    await page.clock.runFor(30 * 60 * 1000); await settle(page);   // 16:45 UTC = 17:45: noč
    check(await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display) === 'none', 'ob 17:45 kartica izgine');
    const hits = srv.jsonHits;
    srv.fresh(5);
    await page.clock.runFor(30 * 60 * 1000); await settle(page);
    check(srv.jsonHits === hits, 'po mraku ni več zahtev (' + hits + ' → ' + srv.jsonHits + ')');
    await ctx.close();
  }

  // ── 12. data-always: kartica ostane tudi ponoči ──
  {
    const srv = makeServer();
    srv.fresh(5);
    const { ctx, page } = await open(browser, srv, { time: '2026-12-11T19:00:00Z', attrs: 'data-always' });
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    check(await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display) !== 'none', 'data-always: kartica je vidna tudi ponoči');
    await ctx.close();
  }

  // ── 13. časovni zdrs: brez posnetkov ni gumba ──
  for (const [label, setup] of [['seznam 404', (s) => { s.tl = null; }], ['prazen seznam', (s) => { s.tl = []; }]]) {
    const srv = makeServer(); srv.fresh(5); setup(srv);
    const { ctx, page, errors } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    await settle(page, 600);
    check(srv.tlHits === 1, `${label}: seznam prebran enkrat (${srv.tlHits})`);
    check(await page.evaluate(() => document.querySelector('.wxcam-tl-open').hidden), `${label}: gumb »Časovni zdrs« je skrit`);
    check(await page.evaluate(() => !document.querySelector('video')), `${label}: <video> ne obstaja`);
    check(errors.length === 0, `${label}: brez napak v konzoli`);
    await ctx.close();
  }
  {
    // seznam ni dosegljiv: ponovni poskus šele čez 10 min (anketiranje slike je na 5 min, seznam ne sme z njim)
    const srv = makeServer(); srv.fresh(5);
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    await settle(page, 600);
    check(srv.tlHits === 1, 'seznam 404: prvi poskus (' + srv.tlHits + ')');
    srv.tl = ['2026-12-10']; srv.fresh(5);
    // fastForward (ne runFor): vsak časovnik sproži enkrat; pri runFor bi se v isti seriji sprožil tudi 10-s rok prenosa in prekinil zahtevek
    await page.clock.fastForward(5 * 60 * 1000 + 5000); await settle(page, 600);
    check(srv.tlHits === 1 && await page.evaluate(() => document.querySelector('.wxcam-tl-open').hidden), 'po 5 min (poll slike) seznam še ni ponovno zahtevan (' + srv.tlHits + ')');
    // 10 min po neuspehu je meja; poll slike je na 5 min in se ne ujema natančno, zato ponovni poskus steče pri polu med 10. in 15. minuto
    for (let i = 0; i < 2 && srv.tlHits < 2; i++) { await page.clock.fastForward(5 * 60 * 1000 + 5000); srv.fresh(5); await settle(page, 800); }
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 3000 }).catch(() => {});
    check(srv.tlHits === 2 && await page.evaluate(() => !document.querySelector('.wxcam-tl-open').hidden), 'ponovni poskus po 10–15 min uspe in gumb se pojavi (' + srv.tlHits + ')');
    await ctx.close();
  }

  // ── 14. gumb se pojavi brez premika postavitve in brez prenosa videa ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10', '2026-12-09'];
    const { ctx, page } = await open(browser, srv, { attrs: 'data-always' });   // 6 h čez mrak: brez skrivanja kartice
    await page.waitForSelector('[data-wxcam-state="live"]', { timeout: 5000 });
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    check(srv.mp4Urls.length === 0 && await page.evaluate(() => !document.querySelector('video')), 'pred klikom se posnetek NE prenese in <video> ne obstaja');
    const geo = await page.evaluate(() => {
      const f = document.querySelector('.wxcam-frame').getBoundingClientRect(); const b = document.querySelector('.wxcam-tl-open').getBoundingClientRect();
      return { fh: f.height, inside: b.left >= f.left && b.right <= f.right && b.top >= f.top && b.bottom <= f.bottom, bh: b.height, cls: window.__cls };
    });
    check(geo.inside, 'gumb je znotraj okvirja slike (prekrit, ne dodaja višine)');
    check(geo.bh >= 40, 'gumb je dovolj velik za dotik (' + geo.bh + ' px)');
    check(geo.cls < 0.01, 'pojav gumba ne povzroči premika postavitve (CLS ' + geo.cls.toFixed(4) + ')');
    check(await page.evaluate(() => /Časovni zdrs/.test(document.querySelector('.wxcam-tl-open').textContent) && !!document.querySelector('.wxcam-tl-open').getAttribute('aria-label')), 'gumb ima besedilo in aria-label');
    // seznam se bere največ na 6 h, čeprav se slika anketira na 5 min (v pol ure je 6 pollov slike, a en sam prenos seznama)
    for (let i = 0; i < 6; i++) { srv.fresh(5); await page.clock.fastForward(5 * 60 * 1000 + 2000); await settle(page, 300); }   // 30 min
    check(srv.tlHits === 1, 'v pol ure se seznam NE bere znova (' + srv.tlHits + ')');
    // (Osvežitev po 6 h tu ni preizkušena: pri skoku lažne ure za 6 h se 10-sekundni rok prenosa izteče, preden prispe pravi odgovor.)
    await ctx.close();
  }

  // ── 15. klik: pravi posnetek, izbirnik dneva, nazaj na sliko ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10', '2026-12-09', '2026-12-08'];
    const { ctx, page, errors } = await open(browser, srv);
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    const before = await frameBox(page);
    await page.click('.wxcam-tl-open');
    await page.waitForSelector('video');
    await page.waitForFunction(() => { const v = document.querySelector('video'); return v && v.readyState >= 1 && v.videoWidth > 0; }, null, { timeout: 8000 });
    const v = await page.evaluate(() => { const v = document.querySelector('video'); const r = document.querySelector('[data-wxcam]');
      return { src: v.src, muted: v.muted, loop: v.loop, controls: v.controls, inline: v.playsInline, w: v.videoWidth, h: v.videoHeight, fit: getComputedStyle(v).objectFit,
        mode: r.dataset.wxcamVideo, label: v.getAttribute('aria-label'), linkShown: getComputedStyle(document.querySelector('.wxcam-link')).display !== 'none',
        openShown: getComputedStyle(document.querySelector('.wxcam-tl-open')).display !== 'none', focus: document.activeElement.className }; });
    check(v.src === BASE + '/timelapse/2026-12-10.mp4', 'predvaja najnovejši dan (' + v.src.replace(BASE, '') + ')');
    check(v.muted && v.loop && v.controls && v.inline, 'video: brez zvoka, v zanki, s kontrolami, playsinline');
    check(v.w === 320 && v.h === 240 && v.fit === 'contain', 'pravi H.264 posnetek se predvaja, vsebovan v okvirju (' + v.w + '×' + v.h + ', ' + v.fit + ')');
    const during = await frameBox(page);
    check(Math.abs(during.h - before.h) < 1 && Math.abs(during.w - before.w) < 1, 'med videom ima okvir isto velikost kot prej (brez premika strani)');
    check(v.mode === '1' && !v.linkShown && !v.openShown, 'v video načinu: žive slike in gumba »Časovni zdrs« ni');
    check(await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-frame'), '::after').content) === 'none', 'v video načinu žiga smeri ni (ne prekriva vrstice za dan)');
    check(await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-brand')).display === 'none' && getComputedStyle(document.querySelector('.wxcam-temp')).display === 'none'), 'v video načinu logotipa in temperature ni (posnetek ima lasten napis)');
    check(/Časovni zdrs/.test(v.label || ''), 'video ima aria-label (' + v.label + ')');
    check(/wxcam-tl-close/.test(v.focus), 'fokus gre na »Nazaj na sliko«');
    check(/^Časovni zdrs · /.test(await text(page, '[data-wxcam-time]')), 'naslov kartice pove dan posnetka (' + await text(page, '[data-wxcam-time]') + ')');
    check(await page.evaluate(() => !document.querySelector('.wxcam-tl-day').hidden && document.querySelector('.wxcam-tl-day').options.length === 3), 'izbirnik dneva: viden, 3 dnevi');
    check(await page.evaluate(() => document.querySelector('.wxcam-tl-day').getAttribute('aria-label') === 'Dan časovnega zdrsa'), 'izbirnik ima ime');
    // drug dan
    await page.selectOption('.wxcam-tl-day', '1');
    await page.waitForFunction((u) => document.querySelector('video').src === u, BASE + '/timelapse/2026-12-09.mp4');
    check(srv.mp4Urls.includes('/timelapse/2026-12-09.mp4'), 'izbira drugega dne naloži drug posnetek');
    // nazaj
    await page.click('.wxcam-tl-close');
    await settle(page, 200);
    const after = await page.evaluate(() => { const r = document.querySelector('[data-wxcam]'); const q = document.querySelector('.wxcam-frame').getBoundingClientRect();
      return { mode: r.dataset.wxcamVideo, video: !!document.querySelector('video'), vrh: document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2)?.className, link: getComputedStyle(document.querySelector('.wxcam-link')).display !== 'none',
        open: getComputedStyle(document.querySelector('.wxcam-tl-open')).display !== 'none', focus: document.activeElement.className, barHidden: document.querySelector('.wxcam-tl-bar').hidden }; });
    check(!after.mode && !after.video && after.link && after.open && after.barHidden, 'nazaj: živa slika in gumb sta spet tu, video je odstranjen');
    check(after.vrh === 'wxcam-img', 'nazaj: slika je res vidna, nič je ne prekriva (' + after.vrh + ')');
    check(/wxcam-tl-open/.test(after.focus), 'fokus se vrne na gumb »Časovni zdrs«');
    const box = await frameBox(page);
    check(Math.abs(box.h - before.h) < 1, 'višina okvirja po vrnitvi je enaka kot prej (' + before.h.toFixed(0) + ' → ' + box.h.toFixed(0) + ')');
    check(/^pravkar|^pred /.test(await text(page, '[data-wxcam-time]')), 'naslov kartice se vrne na starost slike (' + await text(page, '[data-wxcam-time]') + ')');
    // Esc
    await page.click('.wxcam-tl-open');
    await page.waitForSelector('[data-wxcam-video]');
    await page.keyboard.press('Escape');
    await settle(page, 100);
    check(await page.evaluate(() => !document.querySelector('[data-wxcam]').dataset.wxcamVideo), 'Esc zapre video');
    check(errors.length === 0, 'brez napak v konzoli (' + errors.join('|') + ')');
    await ctx.close();
  }

  // ── 15b. skrit zavihek ustavi video ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    await page.click('.wxcam-tl-open');
    await page.waitForFunction(() => document.querySelector('video') && !document.querySelector('video').paused, null, { timeout: 8000 });
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await settle(page, 300);
    check(await page.evaluate(() => document.querySelector('video').paused), 'skrit zavihek ustavi video');
    await ctx.close();
  }

  // ── 16. en dan: brez izbirnika; napaka predvajanja vrne sliko ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10']; srv.mp4 = '404';
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    await page.click('.wxcam-tl-open');
    check(await page.evaluate(() => document.querySelector('.wxcam-tl-day').hidden), 'en sam dan: izbirnika ni');
    await page.waitForFunction(() => !document.querySelector('[data-wxcam]').dataset.wxcamVideo, null, { timeout: 8000 });
    check(await state(page) === 'live' && await page.evaluate(() => getComputedStyle(document.querySelector('.wxcam-link')).display !== 'none'), 'napaka predvajanja: nazaj na živo sliko');
    check((await text(page, '[data-wxcam-time]')) === 'Posnetka ni mogoče predvajati', 'napaka predvajanja: besedilo (' + await text(page, '[data-wxcam-time]') + ')');
    await ctx.close();
  }

  // ── 17. neveljaven datum v seznamu se zavrže, največ 7 dni, polje url se ne uporablja ──
  {
    const srv = makeServer(); srv.fresh(5);
    srv.tlRaw = { days: [
      { date: '2026-12-10"><img src=x onerror=alert(1)>', url: '/x' },
      { date: '2026-12-09', url: 'https://evil.example/a.mp4' },
      { date: 12345 }, null, 'niz', { nodate: 1 },
      ...['08', '07', '06', '05', '04', '03', '02', '01'].map((d) => ({ date: '2026-12-' + d, url: '/x' })),
    ] };
    const { ctx, page, errors } = await open(browser, srv);
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    check(await page.evaluate(() => document.querySelector('.wxcam-tl-day').options.length) === 7, 'največ 7 dni v izbirniku');
    check(await page.evaluate(() => [...document.querySelector('.wxcam-tl-day').options].every((o) => !/[<>"]/.test(o.textContent))), 'neveljavni datumi (z oznakami) se zavržejo');
    await page.click('.wxcam-tl-open');
    await page.waitForSelector('video');
    check((await page.evaluate(() => document.querySelector('video').src)) === BASE + '/timelapse/2026-12-09.mp4', 'naslov videa se sestavi iz datuma, polje url strežnika se prezre');
    check(await page.evaluate(() => !document.querySelector('[data-wxcam] img[src="x"]')), 'v DOM ni vbrizganih elementov');
    check(errors.length === 0, 'brez napak v konzoli');
    await ctx.close();
  }

  // ── 18. skrita kartica in noč ne naredita zahteve za časovni zdrs; ponoči se video zapre ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv, { hidden: true });
    await settle(page, 600);
    check(srv.tlHits === 0 && srv.mp4Urls.length === 0, 'skrita kartica: 0 zahtev za časovni zdrs (' + srv.tlHits + ')');
    await ctx.close();
  }
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv, { time: '2026-12-11T19:00:00Z' });   // 20:00: noč
    await settle(page, 600);
    check(srv.tlHits === 0, 'ponoči: 0 zahtev za časovni zdrs');
    await ctx.close();
  }
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv, { time: '2026-12-11T16:00:00Z' });   // 17:00, mrak −12° ob 17:28
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    await page.click('.wxcam-tl-open');
    await page.waitForSelector('[data-wxcam-video]');
    await page.clock.runFor(40 * 60 * 1000); await settle(page);
    check(await page.evaluate(() => getComputedStyle(document.querySelector('[data-wxcam]')).display === 'none' && !document.querySelector('[data-wxcam]').dataset.wxcamVideo
      && !document.querySelector('video')), 'ko se stemni, se video zapre (odstranjen) in kartica izgine');
    await ctx.close();
  }

  // ── 19. reduced-motion: video se ne zažene sam; sicer se ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv, { ctxOpts: { reducedMotion: 'reduce' } });
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    await page.click('.wxcam-tl-open');
    await page.waitForFunction(() => document.querySelector('video')?.readyState >= 1, null, { timeout: 8000 });
    await page.waitForTimeout(400);
    check(await page.evaluate(() => document.querySelector('video').paused), 'prefers-reduced-motion: video se ne zažene sam');
    await ctx.close();
  }
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv);
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    await page.click('.wxcam-tl-open');
    await page.waitForFunction(() => document.querySelector('video') && !document.querySelector('video').paused, null, { timeout: 8000 });
    check(true, 'brez reduced-motion: video se zažene sam (brez zvoka)');
    await ctx.close();
  }

  // ── 20. širok zaslon (21/9): okvir se ob odprtju videa ne spremeni, video je vsebovan (črna robova) ──
  {
    const srv = makeServer(); srv.fresh(5); srv.tl = ['2026-12-10'];
    const { ctx, page } = await open(browser, srv, { viewport: { width: 1280, height: 800 }, ratio: '21/9' });
    await page.waitForSelector('.wxcam-tl-open:not([hidden])', { timeout: 5000 });
    const wide = await frameBox(page);
    check(Math.abs(wide.w / wide.h - 21 / 9) < 0.02, 'širok okvir ima razmerje 21/9 (' + (wide.w / wide.h).toFixed(2) + ')');
    await page.click('.wxcam-tl-open');
    await page.waitForFunction(() => document.querySelector('video')?.videoWidth > 0, null, { timeout: 8000 });
    const play = await page.evaluate(() => { const f = document.querySelector('.wxcam-frame').getBoundingClientRect(); const v = document.querySelector('video'); const r = v.getBoundingClientRect();
      return { fw: f.width, fh: f.height, vw: r.width, vh: r.height, fit: getComputedStyle(v).objectFit }; });
    check(Math.abs(play.fw - wide.w) < 1 && Math.abs(play.fh - wide.h) < 1, 'okvir v video načinu ostane 21/9 (' + (play.fw / play.fh).toFixed(2) + '), stran se ne premakne');
    check(play.vw <= play.fw + 1 && play.vh <= play.fh + 1 && play.fit === 'contain', 'video je znotraj okvirja (contain)');
    await page.click('.wxcam-tl-close');
    await settle(page, 200);
    const back = await frameBox(page);
    check(Math.abs(back.w - wide.w) < 1 && Math.abs(back.h - wide.h) < 1, 'po vrnitvi je okvir nespremenjen');
    await ctx.close();
  }
} finally {
  await browser.close();
}

if (fails) { console.error(`\n${fails} napak`); process.exit(1); }
console.log('\nvse v redu');
