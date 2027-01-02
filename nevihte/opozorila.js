// Živa osvežitev uradnih opozoril ARSO na /nevihte/. ROČNO pisana datoteka.
// Statični posnetek v strani osveži delovni tok, ki na GitHubu zamuja ure; opozorilo pa velja nekaj ur.
// NAMERNA PODVOJITEV build_body() iz tools/inject_arso_warnings.py (test_parity.arso_blok). Kategorije, nasveti in ikone
// pridejo iz <script id="arso-kat">, ki ga zapiše Python, zato jih tu ni.
(function () {
  'use strict';

  const API = 'https://api.meteorec.si/arso-warning?region=SLOVENIA_NORTH-EAST';
  const OSVEZI_MS = 300000;
  const RAVNI = { red: ['rdeča', 'Rdeče opozorilo', '--s3'], orange: ['oranžna', 'Oranžno opozorilo', '--s2'], yellow: ['rumena', 'Rumeno opozorilo', '--s1'] };
  const VRSTNI = ['red', 'orange', 'yellow'];
  const URADNO = 'https://meteo.arso.gov.si/met/sl/warning/';

  const esc = s => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  const minus = s => s.replace(/(^|[\s(~>])-(?=\d)/g, '$1−');
  const dva = n => String(n).padStart(2, '0');

  // Deli datuma po ljubljanskem času, ne po času obiskovalca.
  function deli(ms) {
    const o = {};
    new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Ljubljana', year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date(ms)).forEach(p => { o[p.type] = p.value; });
    return { d: +o.day, m: +o.month, y: o.year, h: o.hour, min: o.minute };
  }
  const datum = t => t.d + '. ' + t.m + '. ' + t.y;

  function sklon(n) {
    const r100 = n % 100, r10 = n % 10;
    if (r100 !== 11 && r10 === 1) return 'je aktivno <strong>' + n + '</strong> opozorilo';
    if (r100 !== 12 && r100 !== 13 && r100 !== 14 && r10 === 2) return 'sta aktivni <strong>' + n + '</strong> opozorili';
    if (r100 !== 12 && r100 !== 13 && r100 !== 14 && (r10 === 3 || r10 === 4)) return 'so aktivna <strong>' + n + '</strong> opozorila';
    return 'je aktivnih <strong>' + n + '</strong> opozoril';
  }

  function kategorija(kat, a) {
    if (a.type && kat.vrste[a.type]) return kat.vrste[a.type];
    const blob = ((a.text || '') + ' ' + (a.desc || '') + ' ' + (a.more || '')).toLowerCase();
    const zadetek = kat.besede.find(([beseda]) => blob.includes(beseda));
    return zadetek ? kat.vrste[zadetek[1]] : kat.privzeto;
  }

  const rang = a => { const i = VRSTNI.indexOf(a.level); return i < 0 ? VRSTNI.length : i; };

  function gradi(kat, alerts, issued, zdaj, dodatek) {
    const t = deli(zdaj);
    const preverjeno = '<time datetime="' + t.y + '-' + dva(t.m) + '-' + dva(t.d) + '">' + datum(t) + '</time>' + (dodatek || '');
    const veljavna = alerts.filter(a => !(Date.parse(a.validEnd) < zdaj)).sort((a, b) => rang(a) - rang(b));
    if (!veljavna.length) {
      return '  <p class="archive-intro">Za severovzhodno Slovenijo trenutno <strong>ni aktivnih opozoril</strong> ARSO. Preverjeno ' + preverjeno + '.</p>';
    }
    const izdano = Date.parse(issued);
    const u = deli(isNaN(izdano) ? zdaj : izdano);
    const zig = (isNaN(izdano) ? 'zajeto ' : 'izdano ') + datum(u) + ' ob ' + u.h + ':' + u.min;
    const najvisja = RAVNI[veljavna[0].level];
    const kartice = veljavna.map(a => {
      const c = kategorija(kat, a), raven = RAVNI[a.level];
      const glava = raven ? '<i class="ok-pika" style="--c:var(' + raven[2] + ')"></i> ' + raven[1] : c.glava;
      const besedilo = minus(esc(a.text || a.desc || a.more || '')) || '—';
      return '    <div class="card" style="margin-bottom:.9rem"' + (a.validEnd ? ' data-do="' + esc(a.validEnd) + '"' : '') + '>\n' +
        '      <div class="clabel">' + glava + '</div>\n' +
        '      <p class="archive-intro" style="margin:0">' + besedilo + '</p>' +
        (c.nasvet ? '\n      <p style="margin:.6rem 0 0">' + c.nasvet + '</p>' : '') +
        (c.url && c.napis ? '\n      <p class="muted-note" style="margin:.5rem 0 0"><a href="' + esc(c.url) + '">' + c.napis + '</a></p>' : '') +
        '\n    </div>';
    });
    return '  <p class="archive-intro">Za severovzhodno Slovenijo ' + sklon(veljavna.length) + ' ARSO. ' +
      (najvisja ? 'Najvišja stopnja: <strong>' + najvisja[0] + '</strong>. ' : '') +
      'Vir: Agencija RS za okolje, ' + zig + '; preverjeno ' + preverjeno + '. Uradno besedilo in opozorila za vso Slovenijo so na ' +
      '<a href="' + URADNO + '" target="_blank" rel="noopener">strani ARSO</a>.</p>\n' + kartice.join('\n');
  }

  if (typeof module !== 'undefined' && module.exports) { module.exports = { gradi }; return; }

  const el = document.getElementById('arso-blok'), vir = document.getElementById('arso-kat');
  if (!el || !vir) return;
  let kat;
  try { kat = JSON.parse(vir.textContent); } catch (_) { return; }

  // Brez odgovora obdržimo zadnje stanje, skrijemo potekla opozorila in to povemo. Nikoli »ni opozoril«, če vira nismo prebrali.
  function napaka() {
    const kartice = Array.from(el.querySelectorAll('[data-do]'));
    kartice.forEach(c => { if (Date.parse(c.getAttribute('data-do')) < Date.now()) c.hidden = true; });
    const vsePotekle = kartice.length > 0 && kartice.every(c => c.hidden);
    const uvod = el.querySelector('p.archive-intro');
    if (vsePotekle && uvod) uvod.hidden = true;
    let op = el.querySelector('.arso-napaka');
    if (!op) { op = document.createElement('p'); op.className = 'muted-note arso-napaka'; el.prepend(op); }
    op.innerHTML = 'Stanja opozoril zdaj ni bilo mogoče preveriti. ' +
      (vsePotekle ? 'Opozorila iz zadnjega preverjanja so potekla. ' : 'Spodaj je zadnje preverjeno stanje. ') +
      'Preveri na <a href="' + URADNO + '" target="_blank" rel="noopener">strani ARSO</a>.';
  }

  let zadnji = 0;
  function nalozi() {
    zadnji = Date.now();
    const moznosti = window.AbortSignal && AbortSignal.timeout ? { signal: AbortSignal.timeout(10000) } : {};
    fetch(API, moznosti).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(d => {
      if (d.error || !Array.isArray(d.alerts)) throw new Error('vir ni dosegljiv');
      const t = deli(Date.now());
      el.innerHTML = gradi(kat, d.alerts, d.issued, Date.now(), ' ob ' + t.h + '.' + t.min);
    }).catch(napaka);
  }
  nalozi();
  setInterval(() => { if (!document.hidden) nalozi(); }, OSVEZI_MS);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - zadnji > OSVEZI_MS) nalozi(); });
})();
