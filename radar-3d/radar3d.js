/* Radar v 3D (/radar-3d/ in kartica na naslovnici): Slovenija iz črt, padavine kot zavese od tal do vrha radarskega odboja.
   Podatki: teren.json in posnetek.json (tools/build_radar3d.py), »zdaj« iz api.meteorec.si/radar-composite.
   Višina zavese je samo tam, kjer jo je radar izmeril; drugje je obarvana le črta terena. */
(() => {
  'use strict';
  const API = 'https://api.meteorec.si';
  const VE = 5, KOT = 34 * Math.PI / 180, ZASUK0 = 0.16, ZASUK_MAX = 0.75;
  // Ista lestvica kot radar na naslovnici (COMP_RGB v workerju).
  const BARVE = [null, '#5a96ff', '#3278ff', '#005aeb', '#00a0e6', '#00c8b4', '#28cd46', '#82dc00', '#d2e600', '#ffc800', '#ff9600', '#ff5a00', '#e11414', '#af003c', '#be00be'];
  const RGB = BARVE.map((c) => c && [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16)));
  const KRAJI = [['Ljubljana', 14.506, 46.051, 0], ['Maribor', 15.646, 46.554, 0], ['Koper', 13.73, 45.548, 0], ['Novo mesto', 15.169, 45.804, 1], ['Triglav', 13.837, 46.378, 1], ['Murska Sobota', 16.166, 46.662, 1]];
  const RECICA = [14.9211, 46.3258];

  // Kartica na naslovnici (data-compact) nima drsnika, izbire in razlage: manjkajoči element nadomesti prazen, ki ni v strani.
  const DIR = '/radar-3d/', nadom = {};
  const $ = (id) => document.getElementById(id) || (nadom[id] ||= document.createElement(id === 'r3-cas' ? 'input' : 'span'));
  const cv = $('r3-cv'), oder = $('r3-oder'), kartica = oder.hasAttribute('data-compact'), ctx = cv.getContext('2d');
  const mirno = matchMedia('(prefers-reduced-motion:reduce)').matches;
  let T, SLO, NX, NY, tx, ty, okvirji = [], pos = 0, igra = false, nacin = null, zasuk = ZASUK0;
  let sx, sy, W = 0, H = 0, dpr = 1, kam = null, raf = 0;
  const shramba = {};

  // ── Geometrija ──
  const km = (lon, lat) => [(lon - 14.98) * 111.32 * Math.cos(46.13 * Math.PI / 180), (lat - 46.13) * 111.32];
  function kamera() {
    const ozko = W < 620;
    const R = ozko ? 460 : 440;
    kam = { ca: Math.cos(zasuk), sa: Math.sin(zasuk), cp: Math.cos(KOT), sp: Math.sin(KOT), R, f: W * R / (ozko ? 292 : Math.max(318, 318 * (W / H) / 2.05)), cx: W * .5, cy: H * (ozko ? .53 : .57) };
  }
  function tocka(x, y, z) {                              // z v km nad morjem
    const k = kam, xr = x * k.ca - y * k.sa, yr = x * k.sa + y * k.ca, v = z * VE;
    const s = k.f / (k.R + yr * k.cp - v * k.sp);
    return [k.cx + xr * s, k.cy - (v * k.cp + yr * k.sp) * s];
  }
  function projiciraj() {
    kamera();
    for (let i = 0; i < NX * NY; i++) { const p = tocka(tx[i % NX], ty[(i / NX) | 0], T[i]); sx[i] = p[0]; sy[i] = p[1]; }
  }

  // ── Okvir: jakost (0–14, zvezno) in vrh (km, 0 = neznan) ──
  function vmesni() {
    const a = okvirji[Math.floor(pos)], b = okvirji[Math.min(okvirji.length - 1, Math.floor(pos) + 1)], t = pos % 1;
    if (!t || a === b) return a;
    const j = new Float32Array(NX * NY), v = new Float32Array(NX * NY);
    for (let i = 0; i < j.length; i++) {
      j[i] = a.j[i] * (1 - t) + b.j[i] * t;
      v[i] = a.v[i] && b.v[i] ? a.v[i] * (1 - t) + b.v[i] * t : a.v[i] || b.v[i];
    }
    return { j, v };
  }

  function crta(od, doo, ys) { ctx.moveTo(sx[od], ys[od]); for (let i = od + 1; i <= doo; i++) ctx.lineTo(sx[i], ys[i]); }

  const vy = [];
  function narisi() {
    raf = 0;
    if (!T || !W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.lineJoin = 'round';
    const o = okvirji.length ? vmesni() : null;
    const tanko = W < 620 ? .8 : 1;
    const korakR = W < 620 ? 2 : 1;                       // na telefonu so črte sicer tesneje kot 2 px
    for (let r = 0; r < NY; r += korakR) {
      const z = r * NX, k = z + NX - 1, blizu = r / NY;
      // Zapolnjena ploskev pod črto zakrije, kar je za grebenom.
      ctx.beginPath(); crta(z, k, sy);
      const dno = Math.max(sy[z], sy[k]) + 26;
      ctx.lineTo(sx[k], dno); ctx.lineTo(sx[z], dno); ctx.closePath();
      ctx.fillStyle = '#071123'; ctx.fill();
      for (const [kje, barva] of [[0, `rgba(96,118,160,${.2 + .14 * blizu})`], [1, `rgba(176,194,228,${.42 + .3 * blizu})`]]) {
        ctx.beginPath();
        for (let i = z; i <= k; i++) {
          if (SLO[i] !== kje) continue;
          let e = i; while (e < k && SLO[e + 1] === kje) e++;
          crta(Math.max(z, i - 1), e, sy); i = e;
        }
        ctx.strokeStyle = barva; ctx.lineWidth = tanko; ctx.stroke();
      }
      if (!o) continue;
      // Zavese: ločen odsek za vsako barvo; vrh je zglajen čez sosednji točki.
      for (let i = z; i <= k; i++) {
        const c = Math.round(o.j[i]);
        if (!c) continue;
        const visoko = o.v[i] > 0;
        let e = i; while (e < k && Math.round(o.j[e + 1]) === c && (o.v[e + 1] > 0) === visoko) e++;
        const od = Math.max(z, i - (i > z && Math.round(o.j[i - 1]) ? 1 : 0));
        if (visoko) {
          for (let q = od; q <= e; q++) {
            const l = o.v[Math.max(z, q - 1)], d = o.v[Math.min(k, q + 1)], s = o.v[q] || o.v[i];
            const vrh = Math.max(T[q], (s * 2 + (l || s) + (d || s)) / 4);
            vy[q] = tocka(tx[q - z], ty[r], vrh)[1];
            vy.x = vy.x || []; vy.x[q] = tocka(tx[q - z], ty[r], vrh)[0];
          }
          ctx.beginPath(); ctx.moveTo(sx[od], sy[od]);
          for (let q = od; q <= e; q++) ctx.lineTo(vy.x[q], vy[q]);
          for (let q = e; q >= od; q--) ctx.lineTo(sx[q], sy[q]);
          ctx.globalAlpha = (.1 + Math.min(.16, c * .016)) * (korakR > 1 ? 1.6 : 1); ctx.fillStyle = BARVE[c]; ctx.fill();
          ctx.beginPath(); ctx.moveTo(vy.x[od], vy[od]);
          for (let q = od + 1; q <= e; q++) ctx.lineTo(vy.x[q], vy[q]);
          if (e === od) ctx.lineTo(vy.x[e] + 1.5, vy[e]);
          ctx.globalAlpha = .55 + Math.min(.45, c * .06); ctx.lineWidth = tanko * 1.35; ctx.strokeStyle = BARVE[c]; ctx.stroke();
        } else {
          ctx.beginPath(); crta(od, e, sy); if (e === od) ctx.lineTo(sx[e] + 1.5, sy[e]);
          ctx.globalAlpha = .9; ctx.lineWidth = tanko * 1.7; ctx.strokeStyle = BARVE[c]; ctx.stroke();
        }
        ctx.globalAlpha = 1; i = e;
      }
    }
    merilo();
  }
  const zahtevaj = () => { if (!raf) raf = requestAnimationFrame(narisi); };

  // Merilni drog nad Rečico: 5 in 10 km, da višina zaves nekaj pomeni.
  function merilo() {
    const [x, y] = km(...RECICA), a = tocka(x, y, .37), b = tocka(x, y, 10);
    ctx.strokeStyle = '#ffd98a'; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b);
    for (const h of [5, 10]) { const p = tocka(x, y, h); ctx.moveTo(p[0] - 5, p[1]); ctx.lineTo(p[0] + 5, p[1]); }
    ctx.stroke();
    ctx.fillStyle = '#ffd98a'; ctx.beginPath(); ctx.arc(a[0], a[1], 4.5, 0, 7); ctx.fill();
  }

  // ── Napisi (HTML, da so ostri in berljivi) ──
  const napisi = [];
  function pripraviNapise() {
    for (const [ime, lon, lat, sirse] of KRAJI) dodaj(ime, lon, lat, null, sirse ? 'r3-n sirse' : 'r3-n');
    dodaj('Rečica', ...RECICA, .37, 'r3-n rec');
    dodaj('5 km', ...RECICA, 5, 'r3-n mer'); dodaj('10 km', ...RECICA, 10, 'r3-n mer');
  }
  function dodaj(ime, lon, lat, z, cls) {
    const e = document.createElement('span'); e.className = cls; e.textContent = ime; oder.append(e);
    const [x, y] = km(lon, lat);
    if (z == null) { const c = Math.round((lon - lonlat.lon[0]) / (lonlat.lon[1] - lonlat.lon[0]) * (NX - 1)), r = Math.round((lonlat.lat[0] - lat) / (lonlat.lat[0] - lonlat.lat[1]) * (NY - 1)); z = T[r * NX + c]; }
    napisi.push({ e, x, y, z });
  }
  function postaviNapise() { for (const n of napisi) { const p = tocka(n.x, n.y, n.z); n.e.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`; } }

  function velikost() {
    const b = oder.getBoundingClientRect(); W = b.width; H = b.height; dpr = Math.min(devicePixelRatio || 1, W < 620 ? 1.5 : 2);
    cv.width = W * dpr; cv.height = H * dpr;
    if (T) { projiciraj(); postaviNapise(); zahtevaj(); }
  }

  // ── Viri ──
  let lonlat;
  const json = async (u) => { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw new Error(u + ' HTTP ' + r.status); return r.json(); };
  async function teren() {
    const [d, p] = await Promise.all([json(DIR + 'teren.json'), json(DIR + 'slovenija.json')]);
    NX = d.nx; NY = d.ny; lonlat = d; T = new Float32Array(NX * NY); SLO = new Uint8Array(NX * NY); sx = new Float32Array(NX * NY); sy = new Float32Array(NX * NY);
    tx = []; ty = [];
    for (let r = 0; r < NY; r++) {
      const lat = d.lat[0] + (d.lat[1] - d.lat[0]) * r / (NY - 1); ty.push(km(0, lat)[1]);
      let v = 0; const sek = [];
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > lat) !== (p[j][1] > lat)) sek.push(p[i][0] + (lat - p[i][1]) / (p[j][1] - p[i][1]) * (p[j][0] - p[i][0]));
      for (let c = 0; c < NX; c++) {
        const lon = d.lon[0] + (d.lon[1] - d.lon[0]) * c / (NX - 1); if (!r) tx.push(km(lon, 0)[0]);
        v += d.z[r][c]; T[r * NX + c] = v * d.q / 1000;
        SLO[r * NX + c] = sek.filter((s) => s < lon).length % 2;
      }
    }
  }
  async function posnetek() {
    const d = await json(DIR + 'posnetek.json');
    return d.okvirji.map((o) => {
      const j = new Float32Array(NX * NY), v = new Float32Array(NX * NY); let i = 0;
      o.i.forEach((k, n) => { i += k; j[i] = parseInt(o.j[n], 16); v[i] = o.v[n] * d.qv; });
      return { cas: new Date(o.t), j, v };
    });
  }
  // Živa slika: paletni PNG v Mercatorju; barvo vsake točke preslikamo nazaj v stopnjo lestvice.
  async function zivo() {
    const [m, vis] = await Promise.all([json(API + '/radar-composite.json'), json(API + '/radar-vrh.json').catch(() => null)]), [[la0, lo0], [la1, lo1]] = m.meje;
    // Višine: najbližji termin, največ 10 minut stran; mreža mora biti ista kot teren.
    const ms = (z) => Date.parse(z.replace(/^(....)(..)(..)T(..)(..)$/, '$1-$2-$3T$4:$5:00Z')), g3 = vis && vis.mreza;
    const vrhi = g3 && g3.nx === NX && g3.ny === NY && g3.lon0 === lonlat.lon[0] && g3.lat0 === lonlat.lat[0] ? vis.okvirji : [];
    const visine = (zig) => {
      const t = ms(zig), f = vrhi.reduce((a, b) => !a || Math.abs(ms(b.zig) - t) < Math.abs(ms(a.zig) - t) ? b : a, null);
      if (!f || Math.abs(ms(f.zig) - t) > 600000) return null;
      if (!f.b) f.b = atob(f.v);
      return (i) => f.b.charCodeAt(i) * vis.qv;
    };
    if (!m.okvirji || !m.okvirji.length) throw new Error('ni okvirjev');
    const merc = (l) => Math.log(Math.tan(Math.PI / 4 + l * Math.PI / 360)), c2 = document.createElement('canvas'), g = c2.getContext('2d', { willReadFrequently: true });
    const slike = await Promise.all(m.okvirji.map((f) => new Promise((da) => {
      const im = new Image(); im.crossOrigin = 'anonymous'; im.onload = () => da({ f, im }); im.onerror = () => da(null);
      im.src = API + '/radar-composite?pogled=sirok&t=' + encodeURIComponent(f.zig);
    })));
    const out = [];
    for (const s of slike) {
      if (!s) continue;
      await new Promise((da) => setTimeout(da));          // vmes pusti dihati glavni niti
      const w = c2.width = s.im.naturalWidth, h = c2.height = s.im.naturalHeight; g.clearRect(0, 0, w, h); g.drawImage(s.im, 0, 0);
      const px = g.getImageData(0, 0, w, h).data, j = new Float32Array(NX * NY);
      for (let r = 0; r < NY; r++) {
        const lat = lonlat.lat[0] + (lonlat.lat[1] - lonlat.lat[0]) * r / (NY - 1), y = Math.round((merc(la1) - merc(lat)) / (merc(la1) - merc(la0)) * h - .5);
        for (let c = 0; c < NX; c++) {
          const lon = lonlat.lon[0] + (lonlat.lon[1] - lonlat.lon[0]) * c / (NX - 1), q = (y * w + Math.round((lon - lo0) / (lo1 - lo0) * w - .5)) * 4;
          if (px[q + 3] < 80) continue;                  // prosojno = suho, 45 = ni pokritja
          let naj = 1e9;
          for (let b = 1; b < RGB.length; b++) { const e = (px[q] - RGB[b][0]) ** 2 + (px[q + 1] - RGB[b][1]) ** 2 + (px[q + 2] - RGB[b][2]) ** 2; if (e < naj) { naj = e; j[r * NX + c] = b; } }
        }
      }
      const vi = visine(s.f.zig), v = new Float32Array(NX * NY);
      if (vi) for (let i = 0; i < j.length; i++) if (j[i]) v[i] = vi(i);
      out.push({ cas: new Date(s.f.cas), j, v, h: !!vi });
    }
    if (!out.length) throw new Error('slike se niso naložile');
    return out;
  }
  // Izmišljena poletna nevihta: samo za ogled, kako bi bilo videti ob visokem oblaku.
  function nevihta() {
    const jedra = [[14.35, 46.12, 13.2, 11.6, 13], [14.05, 45.95, 10.5, 9.8, 11], [14.72, 45.86, 8.2, 8.4, 9]];
    return Array.from({ length: 13 }, (_, n) => {
      const j = new Float32Array(NX * NY), v = new Float32Array(NX * NY);
      for (let i = 0; i < j.length; i++) {
        const x = tx[i % NX], y = ty[(i / NX) | 0];
        for (const [lo, la, vrh, moc, r] of jedra) {
          const [a, b] = km(lo + n * .055, la + n * .021), rast = .72 + .28 * Math.sin((n + 1) / 13 * Math.PI);
          const d = Math.hypot((x - a) * .82, y - b) / r * (1 + .16 * Math.sin(3 * Math.atan2(y - b, x - a) + lo * 9)), ja = moc * rast * Math.exp(-d * d * .55);
          const na = Math.hypot((x - a - 13) * .62, y - b - 3) / r;                 // nakovalo, ki ga nese veter
          if (ja > j[i]) j[i] = ja;
          v[i] = Math.max(v[i], ja >= .5 ? vrh * rast * (.42 + .58 * Math.exp(-d * d * .8)) : 0, na < 1.5 && j[i] >= .5 ? vrh * rast * .74 : 0);
        }
        if (j[i] < .5) { j[i] = 0; v[i] = 0; }
      }
      return { cas: new Date(Date.UTC(2026, 6, 15, 14, n * 5)), j, v };
    });
  }

  const VIRI = {
    posnetek: { nalozi: posnetek, opis: (s) => `Resnične padavine 22. decembra 2026. Vrh odboja nad Slovenijo sega do ${s.vrh}\u00a0km, ob nevihtah poleti seže tudi nad 12 km.`, op: 'Jakost: evropski kompozit OPERA. Višina: hrvaški radarji in madžarski radar Pogányvár; slovenski v odprtem arhivu niso na voljo. Kjer višine ni, je obarvana samo črta terena.' },
    zivo: { nalozi: zivo, opis: (s) => s.mokrih ? `Zadnja slika je z ${ura(s.cas)}. Padavine pokrivajo ${s.delez < 1 ? 'manj kot 1' : 'približno ' + Math.round(s.delez)} % Slovenije${s.vrh ? `, najvišje segajo do ${s.vrh}\u00a0km` : ''}.` : `Zadnja slika je z ${ura(s.cas)}. Nad Slovenijo radar ne vidi padavin.${kartica ? '' : ' Kako je videti dež, pokaže gumb »Dež 22. decembra«.'}`, op: () => okvirji.length && !okvirji[okvirji.length - 1].h ? 'Živa slika našega radarja (ARSO in OPERA). Višine trenutno niso na voljo, zato so padavine narisane na tleh.' : 'Lega in jakost: naš radar (ARSO in OPERA). Višina: hrvaški radarji in madžarski radar Pogányvár, nova slika vsakih 5 minut. Kjer višine ni, je obarvana samo črta terena.' },
    nevihta: { nalozi: async () => nevihta(), opis: () => 'Izmišljena poletna nevihta z oblakom do 13\u00a0km. Samo za ogled, kako bi bilo videti.', op: 'To niso podatki. Nevihta je izračunana v brskalniku in ne ustreza nobenemu resničnemu dnevu.' },
  };
  const ura = (d) => d.toLocaleTimeString('sl-SI', { hour: 'numeric', minute: '2-digit', timeZone: 'Europe/Ljubljana' }).replace(':', '.');

  function stanje() {
    const o = okvirji[okvirji.length - 1]; let m = 0, n = 0, vrh = 0;
    for (let i = 0; i < o.j.length; i++) if (SLO[i]) { n++; if (o.j[i] >= 1) m++; }
    for (const f of nacin === 'zivo' ? [o] : okvirji) { const q = f.v.filter((x, i) => x > 0 && SLO[i]).sort(); if (q.length) vrh = Math.max(vrh, q[Math.floor(q.length * .99)]); }
    return { cas: o.cas, mokrih: m, delez: 100 * m / n, vrh: Math.round(vrh) };
  }
  function kazi() {
    const o = okvirji[Math.round(pos)]; if (!o) return;
    const dr = $('r3-cas'); dr.value = pos;
    const t = nacin === 'nevihta' ? `izmišljeno, ${Math.round(pos) * 5}. minuta` : `${o.cas.toLocaleDateString('sl-SI', { day: 'numeric', month: 'numeric', timeZone: 'Europe/Ljubljana' })} ob ${ura(o.cas)}`;
    $('r3-ura').textContent = t; dr.setAttribute('aria-valuetext', t);
    zahtevaj();
  }
  function predvajaj(da) {
    igra = da && okvirji.length > 1; $('r3-play').setAttribute('aria-label', igra ? 'Ustavi' : 'Predvajaj'); $('r3-play').dataset.igra = igra ? 1 : 0;
    if (!igra) return; let prej = performance.now(), stoj = 0;
    const korak = (t) => {
      if (!igra) return; const dt = Math.max(0, Math.min(120, t - prej)); prej = t;
      if (vidno && !document.hidden) {
        if (pos >= okvirji.length - 1) { stoj += dt; if (kartica) { predvajaj(false); return; } if (stoj > 1400) { stoj = 0; pos = 0; } } else pos = Math.min(okvirji.length - 1, pos + dt / 420);
        kazi();
      }
      requestAnimationFrame(korak);
    };
    requestAnimationFrame(korak);
  }
  let vidno = true, vlecem = 0;
  async function izberi(n) {
    const moj = ++vlecem; nacin = n; predvajaj(false);
    document.querySelectorAll('[data-nacin]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.nacin === n));
    $('r3-izmisljeno').hidden = n !== 'nevihta';
    if (!shramba[n]) {
      $('r3-opis').textContent = 'Nalagam radarske slike.';
      try { shramba[n] = await VIRI[n].nalozi(); } catch (e) { if (moj === vlecem) { okvirji = []; $('r3-opis').textContent = 'Radarskih slik zdaj ni mogoče naložiti. Poskusite znova čez nekaj minut.'; $('r3-ura').textContent = ''; $('r3-play').disabled = $('r3-cas').disabled = true; zahtevaj(); } return; }
    }
    if (moj !== vlecem) return;
    okvirji = shramba[n]; pos = okvirji.length - 1; $('r3-cas').max = pos; $('r3-play').disabled = $('r3-cas').disabled = pos < 1;
    const op = VIRI[n].op; $('r3-op').textContent = typeof op === 'function' ? op() : op;
    $('r3-opis').textContent = VIRI[n].opis(stanje()); kazi();
    if (!mirno && okvirji.some((f) => f.j.some((x) => x >= 1))) { pos = 0; predvajaj(true); }
    oder.dataset.nalozeno = n;
  }

  // Živa slika se na 5 minut osveži sama, če jo kdo gleda; predvajanja ne prekine, ob napaki ostane prejšnja.
  setInterval(async () => {
    if (nacin !== 'zivo') { delete shramba.zivo; return; }
    if (!vidno || document.hidden || igra) return;
    const nova = await zivo().catch(() => null);
    if (!nova || nacin !== 'zivo' || igra) return;
    const naKoncu = pos >= okvirji.length - 1;
    shramba.zivo = okvirji = nova; $('r3-cas').max = nova.length - 1; pos = naKoncu ? nova.length - 1 : Math.min(pos, nova.length - 1);
    $('r3-play').disabled = $('r3-cas').disabled = nova.length < 2; $('r3-opis').textContent = VIRI.zivo.opis(stanje()); $('r3-op').textContent = VIRI.zivo.op(); kazi();
  }, 300000);

  // ── Dotik: levo in desno zavrti pogled, navpično ostane pomik strani ──
  let prijem = null;
  oder.addEventListener('pointerdown', (e) => { prijem = [e.clientX, zasuk]; oder.setPointerCapture(e.pointerId); });
  oder.addEventListener('pointermove', (e) => { if (prijem) obrni(prijem[1] - (e.clientX - prijem[0]) / W * 1.6); });
  for (const t of ['pointerup', 'pointercancel']) oder.addEventListener(t, () => { prijem = null; });
  function obrni(a) { zasuk = Math.max(-ZASUK_MAX, Math.min(ZASUK_MAX, a)); projiciraj(); postaviNapise(); zahtevaj(); }
  oder.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); obrni(zasuk + (e.key === 'ArrowLeft' ? .08 : -.08)); } });
  $('r3-cas').addEventListener('input', (e) => { predvajaj(false); pos = +e.target.value; kazi(); });
  $('r3-play').addEventListener('click', () => { if (!igra && pos >= okvirji.length - 1) pos = 0; predvajaj(!igra); });
  document.querySelectorAll('[data-nacin]').forEach((b) => b.addEventListener('click', () => izberi(b.dataset.nacin)));
  new IntersectionObserver((v) => { vidno = v[0].isIntersecting; }).observe(oder);

  teren().then(() => { pripraviNapise(); velikost(); new ResizeObserver(velikost).observe(oder); const q = new URLSearchParams(location.search).get('nacin'); return izberi(!kartica && q in VIRI ? q : 'zivo'); })
    .catch(() => { $('r3-opis').textContent = 'Terena ni mogoče naložiti. Osvežite stran.'; });
  window.__r3 = { postavi: (p, z) => { predvajaj(false); pos = p; if (z != null) obrni(z); kazi(); }, get n() { return okvirji.length; }, meri: () => { const t = performance.now(); for (let i = 0; i < 10; i++) narisi(); return (performance.now() - t) / 10; } };
})();
