/*
 * tools/test_cam_ui.mjs — komponenta vremenske kamere (cam/cam.js + cam.css) v pravem brskalniku.
 * ROČNO (Playwright, ni v CI): worker je lažen (page.route), ura je lažna (page.clock), zato ni
 * odvisno od delovanja Cloudflara. Preveri:
 *   - sveža slika se prikaže, okvir ima stalno razmerje stranic (CLS), starost je »pravkar« / »pred N min«,
 *   - starejša od 30 min ali nedosegljiv vir: »Kamera trenutno ni na voljo«, slika ni vidna,
 *   - starost se šteje po uri strežnika in sama preide v »ni na voljo«, ko mine 30 min,
 *   - anketiranje na 5 min, ob napaki z naraščajočim zamikom (30 s, 60 s …), nova slika = nov naslov (?t=),
 *   - skrit element (preprosti pogled) ne naredi nobene zahteve, skrit zavihek ustavi anketiranje,
 *   - dostopnost: alt, role=status, ime povezave.
 * Poganjanje: PW=$(npm root -g)/playwright node tools/test_cam_ui.mjs
 */
import fs from 'node:fs';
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

let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.error('✗ ' + m); } else console.log('✓ ' + m); };

/** Lažen worker: stanje, ki ga test spreminja, in števec zahtev. */
function makeServer() {
  const s = { meta: null, status: 200, jsonHits: 0, jpgUrls: [] };
  s.fresh = (ageS = 0, updated = Date.now() - ageS * 1000) => { s.meta = { updated: new Date(updated).toISOString(), size: 417741, age_s: ageS }; s.status = 200; };
  return s;
}

async function open(browser, srv, { hidden = false, ratio = '' } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.clock.install({ time: new Date('2026-12-11T10:00:00Z') });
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
    return route.fulfill({ status: 404, body: '' });
  });
  const html = `<!doctype html><html lang="sl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>:root{--muted:#8a94a6;--blue:#3b82f6;--r-md:14px}body{margin:0;font:16px sans-serif;background:#0a0f1c;color:#e8eef7}
.card{margin:16px;padding:16px;border-radius:20px;background:#121a2b}.chart-hdr{display:flex;justify-content:space-between;margin-bottom:8px}</style>
<style>${CSS}</style></head><body>
<div style="height:${hidden ? 0 : 0}px"></div>
<div class="card chart-card wxcam" data-wxcam ${ratio ? `style="--wxcam-ar:${ratio}"` : ''} ${hidden ? 'hidden' : ''}>
  <div class="chart-hdr"><span>Kamera v Rečici</span><span class="chart-range" data-wxcam-time></span></div>
  <div data-wxcam-frame></div>
</div>
<script>${JS}</script></body></html>`;
  await page.route(PAGE_URL, (r) => r.fulfill({ status: 200, contentType: 'text/html', body: html }));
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
    check(await page.evaluate(() => window.__cls) < 0.01, 'CLS < 0,01 (' + (await page.evaluate(() => window.__cls)).toFixed(4) + ')');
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
} finally {
  await browser.close();
}

if (fails) { console.error(`\n${fails} napak`); process.exit(1); }
console.log('\nvse v redu');
