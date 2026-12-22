/*
 * tools/_radar_vrh_test.mjs — pomočnik za tools/test_radar_vrh.py.
 * Požene PRAVI worker.js (lažno omrežje in R2) in izpiše JSON.
 *   node tools/_radar_vrh_test.mjs datoteke a.h5 b.h5     → združena mreža višin iz teh posnetkov
 *   node tools/_radar_vrh_test.mjs cron a.h5              → potek opravila: seznam, izračun, zapis, izpad
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = fs.readFileSync(path.join(ROOT, 'worker.js'), 'utf8').replace('import { DurableObject } from "cloudflare:workers";',
  'class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }')
  + '\nexport { _vrhRadar, _vrhZdruzi, _cronRadarVrh, _msToStamp, VRH_MREZA, VRH_Q_KM };\n';
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'vrh-'));
fs.writeFileSync(path.join(dir, 'w.mjs'), src);
const m = await import(pathToFileURL(path.join(dir, 'w.mjs')).href);
fs.rmSync(dir, { recursive: true, force: true });

const beri = (f) => { const b = fs.readFileSync(f); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
const [nacin, ...dat] = process.argv.slice(2);
let out;
if (nacin === 'datoteke') {
  const t0 = performance.now(), del = [];
  for (const f of dat) del.push(await m._vrhRadar(beri(f)));
  out = { mreza: m.VRH_MREZA, qv: m.VRH_Q_KM, v: [...m._vrhZdruzi(del)], ms: Math.round(performance.now() - t0) };
} else {
  const r2m = new Map(), kor = 300000, zdaj = Math.floor(Date.now() / kor) * kor;
  const env = { PHOTOS_R2: { get: async (k) => r2m.has(k) ? { text: async () => r2m.get(k) } : null, put: async (k, v) => { r2m.set(k, v); } } };
  let zigi = [], radarji = [], pokvarjen = false, prenosi = 0;
  globalThis.fetch = async (u) => {
    const url = new URL(String(u));
    if (!url.searchParams.has('list-type')) { prenosi++; return new Response(pokvarjen ? new Uint8Array(64) : beri(dat[0])); }
    const p = url.searchParams.get('prefix'), ime = p.split('/')[4];
    const k = radarji.includes(ime) ? zigi.map((z) => `${z.slice(0, 4)}/${z.slice(4, 6)}/${z.slice(6, 8)}/${p.split('/')[3]}/${ime}/PVOL/${ime}@${z}@0.5_1.3@DBZH_TH.h5`).filter((x) => x.startsWith(p)) : [];
    return new Response(k.map((x) => `<Key>${x}</Key>`).join(''));
  };
  const stanje = () => { const d = JSON.parse(r2m.get('radar/vrh.json') || '{"okvirji":[]}'); return d.okvirji.map((f) => [f.zig, f.radarji.length, Buffer.from(f.v, 'base64').length]); };
  out = {};
  out.prazno = await m._cronRadarVrh(env);
  zigi = [2, 3, 4, 5].map((n) => m._msToStamp(zdaj - n * kor)); radarji = ['hrpun'];
  out.prvi = [await m._cronRadarVrh(env), stanje()];
  out.drugi = [await m._cronRadarVrh(env), stanje()];
  prenosi = 0; await m._cronRadarVrh(env); out.brezNovega = prenosi;
  radarji = ['hrpun', 'hupog']; await m._cronRadarVrh(env); out.dopolnjen = stanje();
  zigi = [m._msToStamp(zdaj - kor)]; pokvarjen = true; out.pokvarjen = [await m._cronRadarVrh(env), stanje().length];
  const r = await m.default.fetch(new Request('https://api.meteorec.si/radar-vrh.json'), env, { waitUntil() {} });
  out.tocka = [r.status, r.headers.get('access-control-allow-origin'), (await r.json()).okvirji.length];
}
process.stdout.write(JSON.stringify(out));
process.exit(0);
