#!/usr/bin/env node
// Animacija »Kje je bil na božič sneg?« za FB (MP4 1080 × 1350, brez zvoka) iz bozicni-casovni-stroj/karte.json.
// Uporaba: node tools/bozic_animacija.mjs OUT.mp4   (Playwright + ffmpeg; ~1 min). Naslovna sličica: OUT.jpg.
// Vse številke so izračunane iz kart. Od 2014 so karte ARSO podrobnejše; posnetek to izpiše in deležev ne primerja.
import { createRequire } from 'node:module';
import { readFileSync, mkdtempSync, writeFileSync, rmSync, copyFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const { chromium } = createRequire('/opt/node22/lib/node_modules/')('playwright');
const ROOT = new URL('../', import.meta.url), OUT = process.argv[2];
if (!OUT) { console.error('manjka OUT.mp4'); process.exit(1); }
const d = JSON.parse(readFileSync(new URL('bozicni-casovni-stroj/karte.json', ROOT)));
const font = ['latin', 'latin-ext'].map(s => `@font-face{font-family:Inter;font-weight:100 900;src:url(data:font/woff2;base64,${readFileSync(new URL(`fonts/Inter-${s}-normal-400.woff2`, ROOT)).toString('base64')});unicode-range:${s === 'latin' ? 'U+0-FF,U+2013-2014,U+2019,U+2026' : 'U+100-2AF'}}`).join('');
const FPS = 30, INTRO = 2.8, STEP = .3, OUTRO = 5;

function setup({ d, INTRO, STEP }) {
  const COL = ['#2c5a45', '#447aa6', '#6b9dc7', '#97bede', '#c6dcf0', '#ffffff'], W = 1080, H = 1350, GOLD = '#f2c14e';
  const dec = s => { const o = []; for (const c of s) { const k = c.charCodeAt(0) - 35; for (let n = 0; n <= Math.floor(k / 6); n++) o.push(k % 6); } return o; };
  const cells = []; let p = 0; d.maska.forEach((n, i) => { if (i % 2) for (let j = 0; j < n; j++) cells.push(p + j); p += n; });
  const maps = d.karte.map(dec), share = maps.map(g => 100 * g.filter(v => v > 0).length / g.length);
  const layer = maps.map(g => { const c = document.createElement('canvas'); c.width = d.w; c.height = d.h; const x = c.getContext('2d'); g.forEach((v, i) => { x.fillStyle = COL[v]; x.fillRect(cells[i] % d.w, Math.floor(cells[i] / d.w), 1, 1); }); return c; });
  const N = maps.length, END = INTRO + N * STEP + .8, best = share.slice(0, 2014 - d.od).reduce((m, v, i, a) => v > a[m] ? i : m, 0), worst = share.reduce((m, v, i, a) => v < a[m] ? i : m, 0);
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const fl = Array.from({ length: 170 }, () => ({ x: rnd(), y: rnd(), v: .07 + rnd() * .13, r: 1.6 + rnd() * 3.4, p: rnd() * 6 }));
  const cv = document.querySelector('canvas'), x = cv.getContext('2d');
  const pct = v => v > 0 && v < 1 ? 'manj kot 1 %' : Math.round(v) + ' %';
  const cl = v => Math.max(0, Math.min(1, v));
  const T = (t, px, py, size, w, col, al = 'left') => { x.font = `${w} ${size}px Inter`; x.fillStyle = col; x.textAlign = al; x.fillText(t, px, py); };
  function map(i, a, y) { x.save(); x.globalAlpha *= a; x.shadowColor = 'rgba(120,180,240,.4)'; x.shadowBlur = 40; x.imageSmoothingQuality = 'high'; x.drawImage(layer[i], 30, y, 1020, 1020 * d.h / d.w); x.restore(); }
  const home = cells[Object.fromEntries(d.kraji)['Rečica ob Savinji']];
  function pin(y) {           // Rečica ob Savinji, vedno nad snegom
    const k = 1020 / d.w, px = 30 + (home % d.w + .5) * k, py = y + (Math.floor(home / d.w) + .5) * k;
    x.beginPath(); x.arc(px, py, 13, 0, 7); x.fillStyle = GOLD; x.fill(); x.lineWidth = 5; x.strokeStyle = '#0a1424'; x.stroke();
    x.font = '700 34px Inter'; x.textAlign = 'left'; x.lineJoin = 'round'; x.lineWidth = 9; x.strokeText('Rečica ob Savinji', px + 24, py + 12); x.fillStyle = '#ffd978'; x.fillText('Rečica ob Savinji', px + 24, py + 12);
  }
  function snow(t, k) { x.fillStyle = 'rgba(255,255,255,.85)'; fl.slice(0, Math.round(170 * k)).forEach(f => { const y = (f.y + t * f.v) % 1; x.beginPath(); x.arc((f.x + Math.sin(y * 9 + f.p) * .012) * W, y * H, f.r, 0, 7); x.fill(); }); }
  window.render = t => {
    x.globalAlpha = 1; const g = x.createRadialGradient(540, 0, 0, 540, 200, 1200); g.addColorStop(0, '#1f3a60'); g.addColorStop(1, '#0a1424'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    if (t < INTRO) {
      map(best, 1, 480); snow(t, 1); pin(480);
      T('Kje je bil', 60, 170, 118, 800, '#fff'); T('na božič sneg?', 60, 300, 118, 800, '#fff'); T(`${N} božičev, od ${d.od} do ${d.do}`, 62, 380, 46, 500, GOLD);
      T('Na karti: ' + (d.od + best), 60, 1230, 34, 500, '#b9c9de');
    } else if (t < END) {
      const q = (t - INTRO) / STEP, i = Math.min(N - 1, Math.floor(q)), f = cl((q - i) / .45), pr = i ? i - 1 : best, s = share[pr] + (share[i] - share[pr]) * f;
      map(pr, 1, 330); map(i, f, 330); snow(t, s / 100); pin(330);
      T(String(d.od + i), 52, 250, 230, 800, '#fff'); T(pct(share[i]), 1024, 170, share[i] > 0 && share[i] < 1 ? 58 : 96, 800, GOLD, 'right');
      T('Slovenije z vsaj 2 cm', 1024, 215, 32, 500, '#b9c9de', 'right'); T('snega 25. 12. zjutraj', 1024, 255, 32, 500, '#b9c9de', 'right');
      const bw = 960 / N; share.forEach((v, k) => { x.fillStyle = 'rgba(255,255,255,.08)'; x.fillRect(60 + k * bw, 1080, bw - 3, 130); if (k > i) return; const h = Math.max(4, 1.3 * v) * (k === i ? f : 1); x.fillStyle = k === i ? GOLD : '#97bede'; x.fillRect(60 + k * bw, 1210 - h, bw - 3, h); });
      for (let y = 1970; y <= d.do; y += 10) T(String(y), 60 + (y - d.od + .5) * bw, 1245, 26, 500, '#b9c9de', 'center');
      T('Bolj belo = več snega, zeleno = do 2 cm', 60, 1060, 28, 500, '#b9c9de');
      if (d.od + i >= 2014) T('Od 2014 podrobnejše karte', 1020, 1060, 28, 600, '#ffd978', 'right');
    } else {
      const u = t - END, a = cl(u / .6); map(N - 1, 1 - a, 330); x.globalAlpha = a; map(best, .22, 480); snow(t, .6);
      T('Najbolj bel', 60, 150, 46, 600, '#b9c9de'); T(String(d.od + best), 54, 330, 190, 800, '#fff'); T(pct(share[best]), 1020, 330, 130, 800, GOLD, 'right');
      x.globalAlpha = a * cl((u - .7) / .6); T('Najbolj zelen', 60, 460, 46, 600, '#b9c9de'); T(String(d.od + worst), 54, 640, 190, 800, '#fff'); T(pct(share[worst]), 1020, 640, 130, 800, GOLD, 'right');
      x.globalAlpha = a * cl((u - 1.5) / .6); T('Koliko belih božičev', 60, 850, 78, 800, '#fff'); T('je imel vaš kraj?', 60, 945, 78, 800, '#fff');
      x.fillStyle = GOLD; x.beginPath(); x.roundRect(60, 1010, 960, 110, 24); x.fill(); T('meteorec.si/bozicni-casovni-stroj', 540, 1081, 48, 700, '#1c1503', 'center');
    }
    x.globalAlpha = 1; T('Vir: ARSO · izris: Meteorec', 60, 1310, 28, 500, '#b9c9de');
    return cv.toDataURL('image/jpeg', .93);
  };
  return END;
}
const dir = mkdtempSync(join(tmpdir(), 'bozic-')), b = await chromium.launch(), PAR = 4, t0 = Date.now(); let n;
const name = i => join(dir, String(i).padStart(5, '0') + '.jpg');
await Promise.all(Array.from({ length: PAR }, async (_, k) => {
  const p = await b.newPage(); await p.setContent(`<style>${font}</style><canvas width=1080 height=1350></canvas><p style="font:800 9px Inter">aščž–</p>`);
  await p.evaluate(() => Promise.all([document.fonts.load('800 20px Inter', 'a'), document.fonts.load('800 20px Inter', 'čšž')]));
  const end = await p.evaluate(setup, { d, INTRO, STEP }); n = Math.round((end + OUTRO) * FPS);
  for (let i = k; i < n; i += PAR) writeFileSync(name(i), Buffer.from((await p.evaluate(t => window.render(t), i / FPS)).split(',')[1], 'base64'));
}));
await b.close();
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(dir, '%05d.jpg'), '-vf', 'scale=in_range=pc:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-movflags', '+faststart', OUT]);
copyFileSync(name(30), OUT.replace(/\.mp4$/, '.jpg'));
for (const [i, t] of [1, 9, 20.5, 22, 26.5].entries()) if (process.env.PREGLED) copyFileSync(name(Math.min(n - 1, Math.round(t * FPS))), join(process.env.PREGLED, `f${i}.jpg`));
rmSync(dir, { recursive: true }); console.log(`✓ ${OUT}: ${(n / FPS).toFixed(1)} s, ${n} sličic, ${((Date.now() - t0) / 1000).toFixed(0)} s dela`);
