#!/usr/bin/env node
// Skupni okvir podstrani: iz naslovnice prepiše meni in barve neba, da se ne moreta raziti.
//   node tools/okvir_build.mjs          zapiše okvir/zacni.js, okvir/okvir.js in okvir/okvir.css (samo dele med oznakama)
//   node tools/okvir_build.mjs --preveri  nič ne zapiše; izhod 1, če je kaj zastarelo (tools/test_okvir.py)
// Viri: index.html (meni, »Meni«, ikone), style.css (slog menija), hod-sonca.js (barve neba).
import { createRequire } from 'module';
import { readFileSync, writeFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), beri = f => readFileSync(join(ROOT, f), 'utf8');
createRequire(import.meta.url)(join(ROOT, 'hod-sonca.js'));
const H = globalThis.HodSonca, html = beri('index.html');

// ── ikone iz sklada ──
export const ikona = ime => {
  const m = html.match(new RegExp(`<symbol[^>]*id="i-${ime}"[^>]*>(.*?)</symbol>`, 's'));
  if (!m) throw new Error(`ikone i-${ime} ni v skladu`);
  return m[1].replace(/\s*\/>\s*/g, '/>').trim();
};

// ── meni: [skupina, ime, naslov, [[podnaslov, [[ime, naslov, samoTelefon], …]], …]] ──
const golo = s => s.replace(/<svg.*?<\/svg>/gs, '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const postavke = s => [...s.matchAll(/<(button|a)([^>]*)>(.*?)<\/\1>/gs)].map(([, , a, t]) => {
  const tab = a.match(/switchTab\('([\w-]+)'\)/), href = a.match(/href="([^"]+)"/);
  if (!tab && !href) throw new Error('postavka menija brez cilja: ' + t);
  return [golo(t), tab ? (tab[1] === 'current' ? '/' : '/#tab-' + tab[1]) : href[1], ...(/class="tab-mob"/.test(a) ? [1] : [])];
});
export function meni() {
  const s = html.slice(html.indexOf('id="tab-nav">'), html.indexOf('id="ticker-wrap"'));
  const kosi = s.split(/(?=<div class="tab-dropdown" id=")|(?=<button class="tab-btn(?: active)?" id=")/).slice(1);
  return kosi.flatMap(k => {
    if (k.startsWith('<button')) { const [p] = postavke(k); return [[k.match(/id="tab-btn-([\w-]+)"/)[1], p[0], p[1]]]; }
    const g = k.match(/id="tab-dd-([\w-]+)"/)[1], sek = k.split('<div class="tab-dd-sec">').slice(1).map(x => [golo((x.match(/tab-dd-group-lbl">(.*?)<\/div>/) || [, ''])[1]), postavke(x)]);
    return [[g, golo(k.match(/class="tab-dd-t">(.*?)<\/div>/)[1]), '', sek]];
  });
}
// »Meni« ob logotipu: null je ločilo; izdelki (logotip) so v meniju samo na telefonu
export function hitri() {
  const s = html.slice(html.indexOf('<div class="qn-drop-menu">'), html.indexOf('class="qn-mode"'));
  const o = [...s.matchAll(/<span class="qn-drop-sep( qn-mob-sep)?"|<a href="([^"]+)"([^>]*)>(.*?)<\/a>/gs)].map(m => {
    if (!m[2]) return m[1] ? 1 : 0;
    const img = m[4].match(/<img[^>]*src="([^"]+)"/), i = m[4].match(/#i-([\w-]+)"/);
    return [golo(m[4].replace(/\p{Extended_Pictographic}\uFE0F?/gu, '')), m[2], img ? img[1] : ikona(i ? i[1] : 'info')];
  });
  while (typeof o.at(-1) === 'number') o.pop();
  return o;
}

// ── nebo: barve za vsako stopinjo višine sonca (−18° … 67°); besedilo ima tudi čez najsvetlejši oblak vsaj 4,5 : 1 ──
export const OBLAK = 0.2, OD = -18, DO = 67;
const mix = (a, b, f) => a.map((x, i) => x + (b[i] - x) * f), hx = c => c.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
const BELA = [255, 255, 255];
export function nebo() {
  let t = '';
  for (let a = OD; a <= DO; a++) {
    const C = H.skyColors(a, { cover: 0.42 }), slab = c => Math.min(H.contrast(C.ink, c), H.contrast(C.ink, mix(c, BELA, OBLAK)));
    const [c0, c1] = [0, 1].map(i => { let c = C.c[i]; for (let n = 0; n < 60 && slab(c.map(Math.round)) < 4.55; n++) c = mix(c, C.dark ? BELA : [0, 0, 0], 0.02); return c; });
    t += hx(c0) + hx(c1) + hx(C.c[2]) + (C.dark ? 't' : 'b');
  }
  return t;
}

const zacni = () => `/* Okvir podstrani: tema in barve neba pred prvim izrisom. ZGRAJENO s tools/okvir_build.mjs, ne urejaj ročno. */
(function(){var d=document.documentElement,s=d.style,N='${nebo()}';
try{d.dataset.theme=localStorage.getItem('wx-theme')||'dark'}catch(e){}
function nebo(){var R=Math.PI/180,n=Date.now()/864e5+2440587.5-2451545,a=(357.529+.98560028*n)*R,L=(280.459+.98564736*n+1.915*Math.sin(a)+.02*Math.sin(2*a))*R,e=(23.439-36e-8*n)*R,D=Math.asin(Math.sin(e)*Math.sin(L)),h=((18.697374558+24.06570982441908*n)*15+14.921137)*R-Math.atan2(Math.sin(L)*Math.cos(e),Math.cos(L)),f=46.325779*R,
v=Math.asin(Math.sin(f)*Math.sin(D)+Math.cos(f)*Math.cos(D)*Math.cos(h))/R,k=Math.max(0,Math.min(${DO - OD},Math.round(v)+${-OD}))*19,t=N[k+18]==='t';
[0,1,2].forEach(function(i){s.setProperty('--nb-c'+i,'#'+N.substr(k+i*6,6))});
s.setProperty('--nb-ink',t?'#0d231f':'#fff');s.setProperty('--nb-pill',t?'rgb(255 255 255/.62)':'rgb(8 18 28/.5)');s.setProperty('--nb-senca',t?'transparent':'rgb(8 28 48/.45)');s.setProperty('--nb-obl',v>-4?1:.35);return v}
nebo();window.okNebo=nebo})();
`;

// slog menija iz style.css: na podstraneh so postavke povezave, ne gumbi
export function slogMenija() {
  const css = beri('style.css'), a = css.indexOf('.tab-nav-wrap{position:relative'), k = '.tab-nav [hidden]{display:none!important}';
  let s = css.slice(a, css.indexOf(k, a) + k.length);
  s = s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^html\[data-nebo\].*\n/m, '').replace(/^:root:not.*\n/m, '')
    .replaceAll('.tab-find .ic{', '.tab-find .ok-ic{').replaceAll('.tab-cap button', '.tab-cap :is(a,button)').replaceAll('.tab-dd-menu button.active', '.tab-dd-menu a.active').replaceAll('.tab-dd-menu button,', '').replaceAll('.tab-dd-menu button:hover,', '');
  if (a < 0 || !s.includes('#tab-dd-skupnost{grid-area')) throw new Error('slog menija v style.css se je preselil');
  return s;
}

const vstavi = (src, ime, vsebina) => {
  const a = `/* ${ime}:START */`, b = `/* ${ime}:END */`, i = src.indexOf(a), j = src.indexOf(b);
  if (i < 0 || j < i) throw new Error(`manjkata oznaki ${ime}`);
  return src.slice(0, i + a.length) + '\n' + vsebina + '\n' + src.slice(j);
};
export function izhodi() {
  return {
    'okvir/zacni.js': zacni(),
    'okvir/okvir.js': vstavi(beri('okvir/okvir.js'), 'MENI', `const MENI=${JSON.stringify(meni())},\nHITRI=${JSON.stringify(hitri())};`),
    'okvir/okvir.css': vstavi(beri('okvir/okvir.css'), 'MENI', slogMenija()),
  };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const pr = process.argv.includes('--preveri'); let slabo = 0;
  for (const [f, v] of Object.entries(izhodi())) {
    let zdaj = ''; try { zdaj = beri(f); } catch { /* nova datoteka */ }
    if (zdaj === v) continue;
    if (pr) { slabo++; console.log(`✗ ${f} je zastarela: poženi node tools/okvir_build.mjs`); } else { writeFileSync(join(ROOT, f), v); console.log('zapisano', f); }
  }
  process.exit(slabo ? 1 : 0);
}
