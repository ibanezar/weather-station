/* Posodobitev nameščene aplikacije: stara različica se po objavi zamenja z novo, čeprav posrednik (kot Cloudflare) eno leto
 * vrača star odgovor za isti naslov .js, in risbe ostanejo. Zagon: node scripts/check-update.cjs <mapa gradnje, JK_ALLOW_OPEN=1> */
const { chromium } = require('playwright');
const http = require('node:http'), fs = require('node:fs'), path = require('node:path');
const DIST = path.resolve(process.argv[2] || path.join(__dirname, '../dist'));
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2' };
let ver = 1, fails = 0;
const edge = new Map(), ok = (c, m) => { if (!c) fails++; console.log((c ? 'ok      ' : 'NAPAKA  ') + m); };
const srv = http.createServer((q, r) => {
  const f = q.url.split('?')[0].slice(1) || 'index.html', p = path.join(DIST, f), ext = path.extname(p);
  if (!fs.existsSync(p)) { r.writeHead(404); return r.end(); }
  let body = ext === '.js' ? edge.get(q.url) : null;
  if (!body) {
    body = fs.readFileSync(p);
    if (f === 'index.html') body = Buffer.from(body.toString().replace('<head>', `<head><meta name="razlicica" content="${ver}">`));
    if (f === 'sw.js') body = Buffer.from(body.toString().replace(/"jezkov-kviz-[0-9a-f]+"/, `"jezkov-kviz-00000000000${ver}"`));
    if (ext === '.js') edge.set(q.url, body);
  }
  r.writeHead(200, { 'Content-Type': TYPE[ext] || 'application/octet-stream', 'Cache-Control': ext === '.js' ? 'max-age=31536000' : 'max-age=600' }); r.end(body);
});
(async () => {
  await new Promise((r) => srv.listen(0, r));
  const url = `http://localhost:${srv.address().port}/`, b = await chromium.launch(), ctx = await b.newContext();
  const open = async () => { const p = await ctx.newPage(); await p.goto(url); await p.waitForSelector('.start'); const v = await p.getAttribute('meta[name=razlicica]', 'content'); return { p, v }; };
  const cache = async (p, n) => { // waitForFunction z async pogojem uspe vedno, zato ročno
    for (let i = 0; i < 40; i++) { if (await p.evaluate(async () => (await caches.keys()).join()) === `jezkov-kviz-00000000000${n}`) return true; await p.waitForTimeout(150); }
    return false;
  };
  let { p, v } = await open();
  ok(v === '1' && await cache(p, 1), 'prva različica je nameščena');
  await p.evaluate(() => new Promise((r) => { const q = indexedDB.open('jezkov-kviz-risbe', 1); q.onupgradeneeded = () => q.result.createObjectStore('risbe', { keyPath: 'id' }); q.onsuccess = () => { const t = q.result.transaction('risbe', 'readwrite'); t.objectStore('risbe').put({ id: 'stara1', ts: 1, idea: 'PSA', blob: new Blob(['x']) }); t.oncomplete = () => { q.result.close(); r(); }; }; }));
  await p.close(); ver = 2;
  ({ p, v } = await open());
  ok(v === '1' && await cache(p, 2), 'po objavi prvo odprtje pokaže staro in v ozadju prenese novo');
  await p.close(); ({ p, v } = await open());
  ok(v === '2', 'drugo odprtje pokaže novo različico');
  ok(await p.evaluate(() => new Promise((r) => { const q = indexedDB.open('jezkov-kviz-risbe', 1); q.onsuccess = () => { const c = q.result.transaction('risbe').objectStore('risbe').count(); c.onsuccess = () => r(c.result); }; })) === 1, 'risbe ostanejo');
  await p.close(); await ctx.setOffline(true); ({ p, v } = await open()); ok(v === '2', 'deluje brez povezave');
  await b.close(); srv.close(); console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu'); process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('NAPAKA', e.message.split('\n')[0]); process.exit(1); });
