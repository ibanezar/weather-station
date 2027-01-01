/* Skupna galerija: dve »napravi« (ločena brskalnika) proti PRAVEMU worker.js v pomnilniku. Nič ne gre v pravo omrežje:
 * https://meteorec.si/izakov-kviz/ streže mapa gradnje, api.meteorec.si pa worker; zaklep dobi preizkusno geslo.
 * Zagon: node scripts/check-oblak.cjs [mapa gradnje, privzeto dist]; SHOTS=mapa shrani slike. */
const { chromium } = require('playwright');
const fs = require('node:fs'), path = require('node:path'), { pathToFileURL } = require('node:url');
const DIST = path.resolve(process.argv[2] || path.join(__dirname, '../dist'));
const PW = 'preizkusno-geslo-1';
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.webmanifest': 'application/json' };
let fails = 0;
const ok = (c, m) => { if (!c) fails++; console.log((c ? 'ok      ' : 'NAPAKA  ') + m); };

async function pack() {
  const c = globalThis.crypto, b64 = (u) => Buffer.from(u).toString('base64'), salt = c.getRandomValues(new Uint8Array(16));
  const base = await c.subtle.importKey('raw', Buffer.from(PW), 'PBKDF2', false, ['deriveKey']);
  const key = await c.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: 1000, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['encrypt']);
  const iv = c.getRandomValues(new Uint8Array(12));
  return JSON.stringify({ v: 1, iter: 1000, salt: b64(salt), check: { iv: b64(iv), data: b64(await c.subtle.encrypt({ name: 'AES-GCM', iv }, key, Buffer.from('JEZKOV-KVIZ'))) }, files: {} });
}

setTimeout(() => { console.log('NAPAKA  preizkus traja predolgo'); process.exit(1); }, 90000).unref();
(async () => {
  const { jkWorker } = await import(pathToFileURL(path.join(__dirname, '../../tools/_jk_worker.mjs')).href);
  const w = await jkWorker(), enc = await pack(), b = await chromium.launch();
  const sent = []; // vse, kar zapusti napravo
  async function device(name, size, seed = 0) {
    const ctx = await b.newContext({ viewport: size, serviceWorkers: 'block', acceptDownloads: true });
    const net = { down: false };
    await ctx.route('**/*', async (route) => {
      const q = route.request(), u = new URL(q.url());
      if (u.hostname === 'api.meteorec.si') {
        if (net.down) return route.abort();
        const body = q.postDataBuffer(); if (body) sent.push(body);
        const r = await w.fetch(new Request(q.url(), { method: q.method(), headers: { ...q.headers(), origin: 'https://meteorec.si' }, body: body && q.method() !== 'GET' ? body : undefined }));
        return route.fulfill({ status: r.status, headers: Object.fromEntries(r.headers), body: Buffer.from(await r.arrayBuffer()) });
      }
      if (u.hostname !== 'meteorec.si') return route.abort();
      const f = u.pathname.replace('/izakov-kviz/', '') || 'index.html';
      if (f === 'druzina.enc') return route.fulfill({ body: enc, contentType: 'application/json' });
      const p = path.join(DIST, f);
      return fs.existsSync(p) ? route.fulfill({ body: fs.readFileSync(p), contentType: TYPE[path.extname(p)] || 'application/octet-stream' }) : route.fulfill({ status: 404, body: '' });
    });
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on('pageerror', (e) => ok(false, `${name}: ${e.message}`));
    await p.addInitScript(() => { try { localStorage.setItem('jezkov-kviz-cas', JSON.stringify({ day: new Date().toLocaleDateString('sv-SE'), used: 0, bonus: 100000 })); } catch (e) {} });
    await p.goto('https://meteorec.si/izakov-kviz/'); await p.waitForSelector('.lock-screen');
    if (seed) await p.evaluate(async (n) => { // risbe iz prejšnje različice aplikacije: brez podatkov o oblaku
      const db = await new Promise((r) => { const q = indexedDB.open('jezkov-kviz-risbe', 1); q.onupgradeneeded = () => q.result.createObjectStore('risbe', { keyPath: 'id' }); q.onsuccess = () => r(q.result); });
      for (let i = 0; i < n; i++) {
        const c = document.createElement('canvas'); c.width = 1024; c.height = 768; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 1024, 768); x.fillStyle = '#E8574A'; x.fillRect(0, 0, 100 + i, 100);
        const blob = await new Promise((r) => c.toBlob(r)); const t = db.transaction('risbe', 'readwrite'); t.objectStore('risbe').put({ id: 'stara' + i + 'x', ts: 1e12 + i, idea: 'PSA', blob }); await new Promise((r) => { t.oncomplete = r; });
      }
      db.close();
    }, seed);
    const d = { p, net, name,
      unlock: async (pw = PW) => { await p.fill('.lock-input', pw); await p.click('.lock-go'); },
      rows: () => p.evaluate(() => new Promise((res) => { const q = indexedDB.open('jezkov-kviz-risbe', 1); q.onupgradeneeded = () => q.result.createObjectStore('risbe', { keyPath: 'id' }); q.onsuccess = () => { const g = q.result.transaction('risbe').objectStore('risbe').getAll(); g.onsuccess = async () => { q.result.close(); const o = []; for (const d of g.result) { const h = await crypto.subtle.digest('SHA-256', await d.blob.arrayBuffer()); o.push({ id: d.id, clean: d.up === d.ts, sv: d.sv, idea: d.idea, h: [...new Uint8Array(h)].slice(0, 6).join('-') }); } res(o.sort((a, b) => (a.id < b.id ? -1 : 1))); }; }; })),
      until: async (f, m) => { let r; for (let i = 0; i < 60; i++) { r = await d.rows(); if (f(r)) return ok(true, m), r; await p.waitForTimeout(150); } ok(false, `${m}: ${JSON.stringify(r.slice(0, 4))} (${r.length})`); return r; },
      wake: () => p.evaluate(() => window.dispatchEvent(new Event('online'))),
      home: async () => { if (await p.$('.home')) { await p.click('.home'); await p.waitForSelector('.draw-btn'); } },
      line: async (k) => { const r = await p.locator('.paper canvas').boundingBox(); await p.mouse.move(r.x + r.width * .2, r.y + r.height * k); await p.mouse.down(); await p.mouse.move(r.x + r.width * .8, r.y + r.height * k, { steps: 8 }); await p.mouse.up(); },
      draw: async (k) => { await d.home(); await p.click('.draw-btn'); await p.waitForSelector('.paper canvas'); await p.waitForTimeout(150); await d.line(k); await p.click('.home'); await p.waitForSelector('.draw-btn'); },
      open: async (i = 0) => { await d.home(); await p.click('.draw-btn'); await p.click('.gal'); await p.waitForSelector('.gal-item'); await p.locator('.gal-item').nth(i).click(); },
      parent: async () => { await d.home(); const r = await p.locator('.parent-btn').boundingBox(); await p.mouse.move(r.x + 30, r.y + 30); await p.mouse.down(); await p.waitForSelector('.parent-body'); await p.mouse.up(); await p.locator('.art-parent').scrollIntoViewIfNeeded(); },
    };
    return d;
  }
  const key = (r) => r.map((x) => x.id + x.h).join();

  const a = await device('tablica', { width: 1024, height: 768 }, 30);
  await a.unlock('napacno-geslo'); await a.p.waitForTimeout(600);
  ok(sent.length === 0 && w.store.size === 0, 'pred odklepom ne gre v oblak nič');
  await a.unlock(); await a.p.waitForSelector('.start');
  let ra = await a.until((r) => r.length === 30 && r.every((x) => x.clean && x.sv), 'stare risbe se same pošljejo');
  ok(!sent.some((x) => x.includes('PNG') || x.includes('PSA') || x.includes('IHDR')), 'v oblak gredo samo šifrirani podatki');

  const t = await device('telefon', { width: 360, height: 640 });
  await t.unlock(); await t.p.waitForSelector('.start');
  await t.until((r) => key(r) === key(ra), 'druga naprava dobi vse risbe, enake do zadnjega bajta');
  await t.p.click('.draw-btn'); await t.p.click('.gal'); await t.p.waitForSelector('.gmore');
  ok((await t.p.$$('.gal-item')).length === 24, 'galerija nariše prvih 24'); await t.p.click('.gmore');
  ok((await t.p.$$('.gal-item')).length === 30, 'POKAŽI VEČ pokaže ostale');

  await t.draw(.3); await t.until((r) => r.length === 31 && r.every((x) => x.clean), 'nova risba s telefona je poslana');
  await a.wake(); await a.until((r) => r.length === 31, 'in pride na tablico');

  // ista risba na obeh napravah hkrati (telefon brez povezave)
  t.net.down = true;
  await t.open(); await t.p.click('.gok'); await t.p.waitForTimeout(400); await t.line(.5); await t.home();
  await a.open(); await a.p.click('.gok'); await a.p.waitForTimeout(400); await a.line(.7); await a.home();
  await a.until((r) => r.every((x) => x.clean), 'tablica pošlje svojo različico');
  ok((await t.rows()).filter((x) => !x.clean).length === 1, 'brez povezave risba počaka na telefonu');
  await t.parent(); await t.p.click('.cloud-sync'); await t.p.waitForSelector('.cloud-line.bad'); ok(/NI DOSEGLJIV/.test(await t.p.textContent('.cloud-line')), 'starši vidijo, da oblak ni dosegljiv');
  t.net.down = false; await t.wake();
  let rt = await t.until((r) => r.length === 32 && r.every((x) => x.clean), 'po vrnitvi povezave ostaneta obe različici');
  await a.wake(); await a.until((r) => key(r) === key(rt), 'obe napravi imata enako galerijo');

  // oblak med risanjem ne zamenja risbe na listu
  await a.open(); await a.p.click('.gok'); await a.p.waitForTimeout(300);
  await t.open(); await t.p.click('.gdel'); await t.p.click('.gdel.yes'); await t.until((r) => r.length === 31, 'izbris na telefonu');
  await t.p.waitForTimeout(1600); await a.wake(); await a.p.waitForTimeout(900);
  ok((await a.rows()).length === 32, 'risba, ki je na listu, med risanjem ne izgine');
  await a.line(.9); await a.home();
  await a.until((r) => r.length === 32 && r.every((x) => x.clean), 'dorisana risba ostane kljub izbrisu drugje');
  await t.wake(); rt = await t.until((r) => r.length === 32, 'in se vrne tudi na telefon');

  // izbris, vrnitev iz koša
  await t.open(3); await t.p.click('.gdel'); await t.p.click('.gdel.yes'); await t.until((r) => r.length === 31, 'izbris na telefonu'); await t.p.waitForTimeout(1600);
  await a.wake(); await a.until((r) => r.length === 31, 'izbrisana izgine tudi na tablici');
  await a.parent(); await a.p.waitForSelector('.cloud-restore');
  if (process.env.SHOTS) { await a.p.screenshot({ path: `${process.env.SHOTS}/starsi-tablica.png` }); await t.parent(); await t.p.waitForTimeout(600); await t.p.screenshot({ path: `${process.env.SHOTS}/starsi-telefon.png` }); }
  await a.p.click('.cloud-restore'); await a.until((r) => r.length >= 32, 'VRNI IZBRISANE jo vrne');
  const txt = await a.p.evaluate(() => document.querySelector('.parent').innerText); ok(!/[a-zčšž]/.test(txt), 'samo velike črke');
  ok(await a.p.evaluate(() => [...document.querySelectorAll('.art-parent button')].every((x) => { const r = x.getBoundingClientRect(); return r.height >= 79.5 && x.scrollWidth <= x.clientWidth + 1; })), 'gumbi vsaj 80 px, napisi niso odrezani');

  // prenos (šele ko se usklajevanje umiri: nova risba pripravljeno datoteko razveljavi)
  await a.p.waitForFunction(() => !document.querySelector('.cloud-sync')?.disabled); await a.p.waitForTimeout(1500);
  await a.p.waitForFunction(() => !document.querySelector('.zip-make')?.disabled); await a.p.click('.zip-make'); await a.p.waitForSelector('.zip-save');
  const [dl] = await Promise.all([a.p.waitForEvent('download'), a.p.click('.zip-save')]); const zip = await dl.path();
  const py = `import zipfile,sys\nz=zipfile.ZipFile(sys.argv[1]);assert z.testzip() is None\nn=z.namelist();assert len(set(n))==len(n) and all(z.read(x)[:4]==b"\\x89PNG" for x in n);print(len(n))`;
  const cnt = +require('node:child_process').execFileSync('python3', ['-I', '-c', py, zip]).toString();
  ok(cnt === (await a.rows()).length && /\.zip$/.test(dl.suggestedFilename()), `prenos: veljaven zip s ${cnt} risbami`);

  // napaka strežnika ne pobriše ničesar
  const before = (await a.rows()).length; w.store.clear(); await a.wake(); await a.p.waitForTimeout(1500);
  ok((await a.rows()).length === before, 'če oblak izgubi podatke, risbe na napravi ostanejo');
  await b.close();
  console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('NAPAKA', e.message.split('\n').slice(0, 4).join(' ')); process.exit(1); });
