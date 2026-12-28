// Poskus /lab/dolina/: sonce proti tools/sonce_horizont.py, kontrast neba, krivulja, stavek in povezave.
import fs from 'node:fs'; import { createHash } from 'node:crypto'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import assert from 'node:assert/strict'; import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); process.chdir(root);
await import('../lab/dolina/model.js'); const M = globalThis.Dolina;
const places = JSON.parse(fs.readFileSync('data/horizons.json', 'utf8')).places, recica = places.find(p => p.id === 'recica');

// 1. prvi in zadnji sončni trenutek se z izračunom strani /sonce-v-dolini/ ujemata na 3 minute
const py = `import sys,json,datetime as d\nsys.path.insert(0,'tools')\nimport sonce_horizont as s\nP=s.load_horizons()\nP=P['places'] if isinstance(P,dict) and 'places' in P else P\nP=list(P.values()) if isinstance(P,dict) else P\no=[]\nfor p in P:\n  for k in ['2026-03-25','2026-06-21','2026-10-25','2026-12-21','2026-12-28']:\n    r=s.day_profile(p['lat'],p['lon'],p['horizon'],d.date.fromisoformat(k));o.append([p['id'],k,{a:b for a,b in r.items() if isinstance(b,(int,float,type(None)))}])\nprint(json.dumps(o,default=float))`;
const rows = JSON.parse(execFileSync('python3', ['-c', py], { encoding: 'utf8' })); let cmp = 0;
for (const [id, k, r] of rows) {
  const s = M.sunDay(k, places.find(p => p.id === id)), f = Object.keys(r).find(x => /first|start|od/.test(x) && !/flat/.test(x)), l = Object.keys(r).find(x => /last|end|do/.test(x) && !/flat/.test(x)); assert(f && l, 'ključi: ' + Object.keys(r));
  if (r[f] == null) { assert.equal(s, null, id + ' ' + k); cmp++; continue; }
  const min = t => { const [h, m] = M.clock(t).split('.').map(Number); return h * 60 + m; };
  assert(Math.abs(min(s.from) - r[f]) <= 3 && Math.abs(min(s.to) - r[l]) <= 3, `${id} ${k}: ${M.clock(s.from)}–${M.clock(s.to)} proti ${r[f]}–${r[l]}`); cmp++;
}
// 2. besedilo na nebu ima ob vsaki uri in vsakem vremenu kontrast vsaj 4,5 : 1
let worst = 99; for (let a = -30; a <= 68; a += 0.5) for (const c of [null, 0, 1, 2, 3, 45, 61, 65, 73, 95]) worst = Math.min(worst, M.skyColors(a, c).worst); assert(worst >= 4.5, 'kontrast ' + worst);
// 3. krivulja: zdaj teče skozi meritev, dnevi MTR imajo natanko napovedani skrajnosti
const om = { utc_offset_seconds: 3600, hourly: { time: [], temperature_2m: [], precipitation: [], precipitation_probability: [], weather_code: [] } };
for (let i = 0; i < 96; i++) { const d = 28 + Math.floor(i / 24), h = i % 24; om.hourly.time.push(`2026-12-${d}T${String(h).padStart(2, '0')}:00`); om.hourly.temperature_2m.push(4 + 4 * Math.sin((h - 9) / 24 * 2 * Math.PI)); om.hourly.precipitation.push(d === 31 && h > 2 ? 1 : 0); om.hourly.precipitation_probability.push(d === 31 && h > 2 ? 90 : 0); om.hourly.weather_code.push(d === 31 ? 61 : 2); }
const now = Date.parse('2026-12-28T13:00:00+01:00'), mtr = [{ date: '2026-12-29', tmin: -1.4, tmax: 10.4 }, { date: '2026-12-30', tmin: -3.3, tmax: 8.1 }, { date: '2026-12-31', tmin: 6.4, tmax: 11 }], raw = M.hours(om), hrs = M.correct(raw, mtr, now, 7);
const at = hrs.find(h => h.t === now); assert(Math.abs(at.v - 7) < 1e-6, 'zdaj ' + at.v);
for (const m of mtr) { const v = hrs.filter(h => h.key === m.date).map(h => h.v); assert(Math.abs(Math.min(...v) - m.tmin) < 0.05 && Math.abs(Math.max(...v) - m.tmax) < 0.05, m.date + ' ' + Math.min(...v) + ' ' + Math.max(...v)); }
assert.equal(M.correct(raw, null, now, null), raw);
// 4. stavek
const say = (t, rate, T, H = hrs) => M.sentence(H, mtr, Date.parse(t), rate, T).replace(/\u00a0/g, ' ');
assert.equal(say('2026-12-28T13:00:00+01:00', 0, 7), 'Do noči suho. Jutri od −1 do 10 °C.');
assert.equal(say('2026-12-30T20:00:00+01:00', 0, 3), 'Do polnoči suho. Jutri dež, od 6 do 11 °C.');
assert.match(say('2026-12-28T13:00:00+01:00', 1.2, 7), /^Dež/); assert.match(say('2026-12-28T13:00:00+01:00', 1.2, 0.4), /^Padavine/);
assert.match(say('2026-12-28T08:00:00+01:00', 0, 1, hrs.map(h => h.t === Date.parse('2026-12-28T17:00:00+01:00') ? { ...h, mm: 1, pp: 80, code: 73 } : h)), /^Suho do približno 16\.00, nato sneg\./);
assert.equal(M.sentence([], mtr, now, 0, 7), ''); assert.equal(M.num(-0.04, 1), '0,0'); assert.equal(M.num(null, 1), '–');
// 5. kartice: hitri odgovori, dnevi, luna, mesec, ikone
const Q = (H, r = 0, t = now) => Object.fromEntries(M.quick(H, [{ ...mtr[0], p_frost: 0.64 }], t, r).map(q => [q.id, q]));
let q = Q(hrs); assert.equal(q.zmrzal.big, '−1\u00a0°C'); assert(q.zmrzal.hot && /^jutri ob \d+\.00$/.test(q.zmrzal.when) && /64/.test(q.zmrzal.note)); assert.equal(q.dez.big, 'Ne kaže'); assert(!q.megla.hot);
q = Q(hrs.map(h => { const k = Math.round((h.t - now) / 36e5); return k >= 4 && k <= 6 ? { ...h, mm: 1.5, pp: 80, code: 61 } : h; })); assert.equal(q.dez.big, 'danes ob 16.00'); assert.equal(q.dez.when, 'do približno 19.00'); assert.match(q.dez.note, /4,5/); assert.equal(Q(hrs, 1.2).dez.big, 'Zdaj dežuje');
const om2 = { daily: { time: ['2026-12-28', '2026-12-29', '2027-01-01'], weather_code: [61, 3, 63], temperature_2m_max: [6, 8, 8.4], temperature_2m_min: [1, 1.2, 1.7], precipitation_sum: [0, 0, 16.4], precipitation_probability_max: [3, 0, 93] } }, G = M.days(om2, [{ ...mtr[0], pop: 0.35 }], now);
assert.deepEqual(G.map(d => [d.key, d.hi, d.lo, Math.round(d.pp), d.mtr]), [['2026-12-29', 10.4, -1.4, 35, true], ['2027-01-01', 8.4, 1.7, 93, false]]);
// znani luni: polna 24. 12. 2026 ob 1.28 UTC, mlaj 7. 1. 2027 ob 20.24 UTC
let m = M.moon(Date.parse('2026-12-20T12:00:00Z')); assert(Math.abs(m.full - Date.parse('2026-12-24T01:28:00Z')) < 3 * 36e5, new Date(m.full).toISOString()); assert(Math.abs(m.fresh - Date.parse('2027-01-07T20:24:00Z')) < 3 * 36e5, new Date(m.fresh).toISOString()); assert.equal(m.name, 'Rastoča luna'); assert.equal(M.moon(now).name, 'Pojemajoča luna');
const hist = JSON.parse(fs.readFileSync('history.json', 'utf8')), mo = M.month(hist, '2026-12-28'), days = Array.from({ length: 27 }, (_, i) => hist[`2026-12-${String(i + 1).padStart(2, '0')}`]); assert.equal(mo.prev.length, 7); assert(Math.abs(mo.cur.avg - days.reduce((s, d) => s + d.tempAvg, 0) / 27) < 1e-9); assert.equal(mo.cur.lo, Math.min(...days.map(d => d.tempLow))); assert.equal(M.month(hist, '2026-12-02'), null);
for (const c of [0, 1, 2, 3, 45, 48, 51, 55, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 82, 85, 86, 95, 96, 99]) for (const n of [false, true]) { const [f, l] = M.wx(c, n); assert(l && fs.existsSync(`icons/weather/${f}.svg`), 'ikona ' + c + ' ' + f); }
// 6. povezave obstajajo, stran je noindex, notranjih meritev ne omenja
const html = fs.readFileSync('lab/dolina/index.html', 'utf8'), js = ['dolina', 'kartice', 'model'].map(f => fs.readFileSync(`lab/dolina/${f}.js`, 'utf8')).join('\n'); assert.match(html, /noindex/); assert(!/indoor|tempinf/i.test(html + js)); assert(!/workers\.dev/.test(html + js));
const links = new Set([...html.matchAll(/href="(\/[^"#?]*)"/g), ...js.matchAll(/'(\/[a-z0-9-]+(?:\/[a-z0-9-]+)*\/?(?:\.html)?)'/g)].map(m => m[1])); links.delete('/'); links.delete('/icons/weather/'); let ok = 0;
for (const u of links) { if (/^\/(current|hourly|napoved-om|arso-warning|arso-water|crnivec-drsi|varpolje-current|radar-composite\.json)$/.test(u)) continue; assert(fs.existsSync('.' + u + (u.endsWith('/') ? 'index.html' : '')), 'mrtva povezava ' + u); ok++; }
// 7. strežnik predpomni .js in .css eno leto, zato mora ?v= ustrezati vsebini; popravi: node tools/test_lab_dolina.mjs --write
const stamp = html.replace(/((?:href|src)="(\/[^"?]+\.(?:css|js)))(?:\?v=[0-9a-f]+)?"/g, (_, a, f) => `${a}?v=${createHash('sha256').update(fs.readFileSync('.' + f)).digest('hex').slice(0, 8)}"`);
if (process.argv.includes('--write')) fs.writeFileSync('lab/dolina/index.html', stamp); else assert.equal(html, stamp, 'zastarel ?v= v lab/dolina/index.html, poženi z --write');
console.log(`OK: sonce ${cmp} dni, kontrast ≥ ${worst.toFixed(2)}, krivulja, stavek, ${ok} povezav`);
