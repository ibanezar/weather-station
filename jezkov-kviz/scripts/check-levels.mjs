/* Preverjanje težavnosti in pisanja (brez brskalnika). Zagon: node --experimental-strip-types --no-warnings scripts/check-levels.mjs */
import fs from 'node:fs';
import { pickRoundLevel } from '../src/logic/round.ts';
import { STROKES, glyphDots } from '../src/data/glyphs.ts';
import { RULES, emptyTrace, lift, touchDot, verdict } from '../src/logic/trace.ts';

const Q = JSON.parse(fs.readFileSync(new URL('../src/data/vprasanja.json', import.meta.url), 'utf8'));
let fails = 0;
const bad = (m) => { fails++; console.log('NAPAKA', m); };

// --- podatki ---
const ids = new Set();
for (const q of Q) {
  if (ids.has(q.id)) bad(`podvojen id ${q.id}`); ids.add(q.id);
  if (![1, 2, 3].includes(q.lvl)) bad(`${q.id}: lvl ${q.lvl}`);
  if (q.a.length !== 3 || new Set(q.a).size !== 3 || q.ap.length !== 3) bad(`${q.id}: odgovori`);
  if (q.q !== q.q.toUpperCase() || q.a.some((x) => x !== x.toUpperCase())) bad(`${q.id}: male črke`);
}
// --- izbira krogov po težavnosti ---
const pools = {};
for (const q of Q) (pools[`${q.kat}/${q.pod ?? ''}`] ||= []).push(q);
const rows = [];
for (const [name, pool] of Object.entries(pools)) {
  const avg = [];
  for (const level of [1, 2, 3]) {
    let seen = new Set(), sum = 0, n = 0;
    const near1 = pool.filter((q) => Math.abs(q.lvl - level) <= 1).length;
    for (let r = 0; r < 40; r++) {
      const res = pickRoundLevel(pool, seen, level);
      seen = res.seen;
      if (res.picked.length !== 5 || new Set(res.picked.map((q) => q.id)).size !== 5) bad(`${name} L${level}: krog nima 5 različnih vprašanj`);
      for (const q of res.picked) { sum += q.lvl; n++; if (near1 >= 10 && Math.abs(q.lvl - level) > 1) bad(`${name} L${level}: preveč oddaljeno vprašanje ${q.id}`); }
    }
    avg.push(sum / n);
    const exact = pool.filter((q) => q.lvl === level).length;
    if (exact >= 10) { const first = pickRoundLevel(pool, new Set(), level).picked; if (first.some((q) => q.lvl !== level)) bad(`${name} L${level}: prvi krog ni samo izbrane stopnje`); }
  }
  if (!(avg[0] <= avg[1] + 0.01 && avg[1] <= avg[2] + 0.01) || avg[0] >= avg[2]) bad(`${name}: povprečna težavnost ni naraščajoča ${avg.map((x) => x.toFixed(2))}`);
  rows.push(`${name.padEnd(18)} ${pool.length.toString().padStart(3)} vpr.  L1 ${pool.filter((q) => q.lvl === 1).length}  L2 ${pool.filter((q) => q.lvl === 2).length}  L3 ${pool.filter((q) => q.lvl === 3).length}   povpr. ${avg.map((x) => x.toFixed(2)).join(' / ')}`);
}
console.log(rows.join('\n'));

// --- pisanje ---
const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
const path = (dots, t, level, pick = () => true, jitter = 0) => {
  lift(t);
  for (let i = 0; i < dots.length; i++) if (pick(dots[i], i)) touchDot(dots, t, dots[i].x + (rnd() - 0.5) * jitter, dots[i].y + (rnd() - 0.5) * jitter, level);
};
for (const ch of Object.keys(STROKES)) {
  const dots = glyphDots(ch);
  if (dots.length < 10) bad(`${ch}: premalo pikic`);
  for (const level of [1, 2, 3]) {
    const t = emptyTrace(dots.length); path(dots, t, level, () => true, 8);
    if (verdict(dots, t, level) !== 'done') bad(`${ch} L${level}: natančna sled ni sprejeta`);
    const e = emptyTrace(dots.length);
    if (verdict(dots, e, level) !== 'more') bad(`${ch} L${level}: prazna sled je sprejeta`);
    const half = emptyTrace(dots.length); path(dots, half, level, (_, i) => i < dots.length * 0.4);
    if (verdict(dots, half, level) !== 'more') bad(`${ch} L${level}: 40 % sledi je sprejetih`);
    // brez zadnjega poteza (strešica, prečka): ne sme biti sprejeto
    const last = STROKES[ch].length - 1;
    if (last > 0) { const sk = emptyTrace(dots.length); path(dots, sk, level, (d) => d.s !== last); if (verdict(dots, sk, level) === 'done') bad(`${ch} L${level}: preskočen zadnji potez je sprejet`); }
    // packanje po vsej deski
    const sc = emptyTrace(dots.length);
    for (let i = 0; i < 400; i++) touchDot(dots, sc, -24 + rnd() * 148, -24 + rnd() * 192, level);
    if (verdict(dots, sc, level) === 'done') bad(`${ch} L${level}: packanje je sprejeto`);
  }
}
console.log(`pisanje: ${Object.keys(STROKES).length} znakov preverjenih; pravila`, JSON.stringify(RULES));
console.log(fails ? `KONEC: ${fails} napak` : 'KONEC: vse v redu');
process.exit(fails ? 1 : 0);
