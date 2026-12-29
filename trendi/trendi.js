/* Grafi na /trendi/ (HTML in številke v njem piše tools/generate_trendi_page.py; po spremembi te datoteke ga poženi, da dobi ?v=).
   Dnevne meritve iz history.json (samo zunanje) in točnost MTR iz data/mtr-accuracy.json, ki ga izračuna
   tools/compute_mtr_accuracy_metrics.py (ista datoteka napaja kartico MTR na naslovnici). */
(() => {
  'use strict';
  const $ = id => document.getElementById(id), MES = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'avg', 'sep', 'okt', 'nov', 'dec'];
  const st = (v, d = 1) => v == null || !Number.isFinite(v) ? '—' : v.toFixed(d).replace('.', ',').replace('-', '−');
  const pct = v => v == null || !Number.isFinite(v) ? '—' : (v > 0 ? '+' : '') + st(v) + ' %';
  const datum = d => +d.slice(8, 10) + '. ' + (+d.slice(5, 7)) + '. ' + d.slice(0, 4), mesec = d => MES[+d.slice(5, 7) - 1] + ' ' + d.slice(0, 4);
  const barva = z => getComputedStyle(document.documentElement).getPropertyValue(z).trim();
  const json = u => fetch(u).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  const risbe = [], PIS = "Inter, 'Inter Fallback', sans-serif";   // [graf, funkcija, ki sestavi nastavitve]: ob menjavi teme se narišejo znova

  function risi(id, nastavitve) {
    const g = echarts.init($(id)), r = [g, nastavitve];
    g.setOption(nastavitve()); risbe.push(r);
    return r;
  }
  document.addEventListener('ok-tema', () => risbe.forEach(([g, f]) => {
    const z = (g.getOption().dataZoom || [])[0], o = f();
    if (z && o.dataZoom) o.dataZoom.forEach(d => { d.start = z.start; d.end = z.end; });
    g.setOption(o, true);
  }));
  let cas; addEventListener('resize', () => { clearTimeout(cas); cas = setTimeout(() => risbe.forEach(([g]) => g.resize()), 120); });

  function osnova(dnevi, serije, enota, dec, oznakaX) {
    const tiha = barva('--muted'), mreza = barva('--mreza'), besedilo = barva('--text');
    return {
      backgroundColor: 'transparent', animation: false, textStyle: { fontFamily: PIS },
      tooltip: {
        trigger: 'axis', confine: true, backgroundColor: barva('--c-surface'), borderColor: barva('--card-border'), textStyle: { color: besedilo, fontSize: 13, fontFamily: PIS },
        axisPointer: { lineStyle: { color: tiha, type: 'dashed' } },
        formatter: p => '<div style="margin-bottom:2px;font-size:12px;color:' + tiha + '">' + datum(p[0].axisValue) + '</div>' +
          p.map(x => '<span style="color:' + x.color + '">●</span> ' + x.seriesName + ': <b>' + st(x.value, dec) + (enota ? '\u00a0' + enota : '') + '</b>').join('<br>'),
      },
      grid: { top: 12, bottom: 30, left: 46, right: 14 },
      xAxis: { type: 'category', data: dnevi, boundaryGap: false, axisLine: { lineStyle: { color: mreza } }, axisTick: { show: false }, splitLine: { show: false },
        axisLabel: { color: tiha, fontSize: 12, hideOverlap: true, alignMinLabel: 'left', alignMaxLabel: 'right', formatter: oznakaX } },
      yAxis: { type: 'value', axisLine: { show: false }, axisTick: { show: false }, splitLine: { lineStyle: { color: mreza } }, axisLabel: { color: tiha, fontSize: 12, formatter: v => st(v, dec > 1 ? 1 : 0) } },
      series: serije,
    };
  }
  const crta = (name, data, z, w = 1, polnilo = 0, vrsta = 'solid') => {
    const c = barva(z);
    return { name, type: 'line', data, symbol: 'none', itemStyle: { color: c }, lineStyle: { color: c, width: w, type: vrsta }, ...(polnilo ? { areaStyle: { color: c, opacity: polnilo } } : {}) };
  };

  // ── dnevne meritve ──
  async function meritve() {
    let dn, v;
    try { const h = Object.entries(await json('/history.json')).sort(([a], [b]) => a < b ? -1 : 1); dn = h.map(x => x[0]); v = k => h.map(x => x[1][k] ?? null); } catch (e) {
      $('loading').textContent = 'Podatkov trenutno ni mogoče naložiti. Poskusite znova čez nekaj minut.'; return;
    }
    $('loading').hidden = true;
    const trojka = (a, b, c, k) => () => [crta(c, v(k + 'Low'), '--tr-low'), crta(a, v(k + 'High'), '--tr-hot'), crta(b, v(k + 'Avg'), '--tr-avg', 1.6)];
    const G = {
      temp: ['°C', 1, trojka('Najvišja', 'Povprečna', 'Najnižja', 'temp')],
      rain: ['mm', 1, () => [{ name: 'Padavine', type: 'bar', data: v('precipTotal'), barMaxWidth: 6, large: true, itemStyle: { color: barva('--blue') } }]],
      // do maja 2026 je windspeedHigh nosil sunek, pozneje hitrost; brez windgustHigh bi graf kazal padec vetra, ki ga ni bilo
      wind: ['km/h', 0, () => { const h = v('windspeedHigh'); return [crta('Najmočnejši sunek', v('windgustHigh').map((x, i) => x ?? h[i]), '--purple', 1, .1)]; }],
      pressure: ['hPa', 0, trojka('Najvišji', 'Povprečni', 'Najnižji', 'pressure')],
      dewpt: ['°C', 1, trojka('Najvišje', 'Povprečno', 'Najnižje', 'dewpt')],
      solar: ['W/m²', 0, () => [crta('Obsevanje', v('solarHigh'), '--amber', 1, .12)]],
      uvi: ['', 0, () => [crta('UV-indeks', v('uviHigh'), '--purple', 1, .12)]],
    };
    const vsi = Object.entries(G).map(([k, [enota, dec, serije]]) => risi('chart-' + k, () => {
      const o = osnova(dn, serije(), enota, dec, mesec), a = barva('--c-accent');
      o.grid.bottom = 62;
      if (k === 'rain') o.xAxis.boundaryGap = true;
      if (k === 'pressure') o.yAxis.scale = true;
      o.dataZoom = [{ type: 'inside', start: 0, end: 100, zoomOnMouseWheel: 'ctrl', moveOnMouseMove: matchMedia('(pointer:fine)').matches, moveOnMouseWheel: false },
        { type: 'slider', start: 0, end: 100, bottom: 4, height: 22, showDetail: false, borderColor: barva('--card-border'), backgroundColor: 'transparent', fillerColor: a + '33',
          dataBackground: { lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 } }, selectedDataBackground: { lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 } },
          handleStyle: { color: a, borderColor: a }, moveHandleStyle: { color: a }, emphasis: { handleStyle: { color: a, borderColor: a }, moveHandleStyle: { color: a } } }];
      return o;
    })[0]);
    echarts.connect(vsi);   // skupni kazalec in skupno obdobje
    const gumbi = document.querySelectorAll('#tr-obdobje .range-btn');
    gumbi.forEach(b => b.addEventListener('click', () => {
      gumbi.forEach(x => x.setAttribute('aria-pressed', x === b));
      const n = +b.dataset.days, start = n ? Math.max(0, 100 - n / dn.length * 100) : 0;
      vsi.forEach(g => [0, 1].forEach(i => g.dispatchAction({ type: 'dataZoom', dataZoomIndex: i, start, end: 100 })));
    }));
  }

  // ── točnost MTR ──
  const LETNI = { zima: 'Zima (dec.–feb.)', pomlad: 'Pomlad (mar.–maj)', poletje: 'Poletje (jun.–avg.)', jesen: 'Jesen (sep.–nov.)' };
  const izb = e => Number.isFinite(e.tmax.improvement_pct) && Number.isFinite(e.tmin.improvement_pct) ? Math.round((e.tmax.improvement_pct + e.tmin.improvement_pct) / 2) : null;
  const kart = (naslov, vsebina) => '<section class="ok-k v1"><h3>' + naslov + '</h3>' + vsebina + '</section>';
  async function tocnost() {
    let acc;
    try { acc = await json('/data/mtr-accuracy.json'); } catch (e) { $('mtr-acc-loading').textContent = 'Podatki o točnosti trenutno niso na voljo.'; return; }
    const L = acc.leads || {};
    if (!L[1] && !L[2]) { $('mtr-acc-loading').textContent = 'Razrešenih napovedi je še premalo; graf bo na voljo čez nekaj dni.'; return; }
    $('mtr-acc-loading').hidden = true; $('mtr-acc-body').hidden = false;
    let lead = L[1] ? 1 : 2;
    const tocke = k => ((L[lead] || {}).rolling || {})[k] || [];
    const znacka = () => {
      const e = L[lead]; if (!e) return;
      const x = e.all_time.tmax, n = e.all_time.tmin, a = izb({ tmax: x, tmin: n });
      $('mtr-acc-badge').innerHTML = '<div class="ok-k v1"><p class="tr-mtr"><b>' + (a == null ? '—' : st(Math.abs(a), 0) + ' %') + '</b><span>' + (a < 0 ? 'večja' : 'manjša') + ' napaka kot pri surovem Open-Meteo, napoved za ' + (lead === 1 ? 'jutri' : 'pojutrišnjem') +
        '</span></p><p class="ok-pj">Najvišja temperatura: ' + st(x.mae_mtr, 2) + ' °C proti ' + st(x.mae_om, 2) + ' °C. Najnižja: ' + st(n.mae_mtr, 2) + ' °C proti ' + st(n.mae_om, 2) + ' °C. ' +
        e.n + ' razrešenih dni, od ' + datum(e.date_range.from) + ' do ' + datum(e.date_range.to) + '.</p></div>';
    };
    const napaka = (k, z) => () => { const p = tocke(k); return osnova(p.map(x => x.date), [crta('MTR', p.map(x => x.mae_mtr), z, 2.2), crta('Open-Meteo', p.map(x => x.mae_om), z, 1.8, 0, 'dashed')], '°C', 2, d => +d.slice(8) + '. ' + +d.slice(5, 7) + '.'); };
    const R = [risi('mtr-acc-chart-tmax', napaka('tmax', '--tr-hot')), risi('mtr-acc-chart-tmin', napaka('tmin', '--tr-low'))];
    const gumbi = document.querySelectorAll('#mtr-acc-leadbtns .range-btn');
    const izberi = n => { lead = n; gumbi.forEach(b => b.setAttribute('aria-pressed', +b.dataset.lead === n)); znacka(); R.forEach(([g, f]) => g.setOption(f(), true)); };
    gumbi.forEach(b => { b.disabled = !L[b.dataset.lead]; b.addEventListener('click', () => izberi(+b.dataset.lead)); });
    izberi(lead);

    // po letnih časih (samo z dovolj dnevi, MIN_SEASON_N v compute_mtr_accuracy_metrics.py)
    const S = acc.seasons || {}, vrste = Object.keys(LETNI).flatMap(s => [1, 2].filter(l => ((S[s] || {})[l] || {}).n >= 10).map(l => { const e = S[s][l], a = izb(e);
      return '<tr><th>' + LETNI[s] + ', ' + (l === 1 ? 'jutri' : 'pojutrišnjem') + '</th><td>' + pct(a) + '</td><td>' + e.n + '</td></tr>'; })).join('');
    $('mtr-acc-seasons').innerHTML = kart('Po letnih časih', vrste ? '<div class="tbl-x" tabindex="0" role="region" aria-label="Točnost MTR po letnih časih"><table class="stats"><thead><tr><th>Letni čas, napoved za</th><th>Boljši od Open-Meteo</th><th>Dni</th></tr></thead><tbody>' + vrste +
      '</tbody></table></div><p class="ok-pj">Samo letni časi z vsaj 10 razrešenimi dnevi; pri manj podatkih bi bila razlika naključna.</p>' : '<p class="ok-pj">Razrešenih dni je za to še premalo.</p>');

    // po vremenu dneva (situations): negativen odstotek = MTR slabši od Open-Meteo
    const P = acc.situations || {}, c = v => !v || v.mae_mtr == null ? '—' : st(v.mae_mtr, 2) + ' / ' + st(v.mae_om, 2) + ' °C <span style="color:var(' + (v.improvement_pct < 0 ? '--red' : '--green') + ')">(' + pct(v.improvement_pct) + ')</span>';
    const pv = ['jasno', 'vmes', 'mokro'].filter(k => P[k]).map(k => '<tr><th>' + P[k].label + ' (' + P[k].n + ' dni)</th><td>' + c(P[k].tmax) + '</td><td>' + c(P[k].tmin) + '</td></tr>').join('');
    if (pv) $('mtr-acc-situations').innerHTML = kart('Kdaj MTR pomaga in kdaj ne (napoved za jutri)', '<div class="tbl-x" tabindex="0" role="region" aria-label="Točnost MTR po vremenu dneva"><table class="stats"><thead><tr><th>Vreme tistega dne</th><th>Najvišja: MTR / Open-Meteo</th><th>Najnižja: MTR / Open-Meteo</th></tr></thead><tbody>' + pv +
      '</tbody></table></div><p class="ok-pj">Povprečna napaka proti meritvam postaje IREICA1. Popravek MTR je naučen za dno doline, zato najbolj pomaga ob jasnih, mirnih dneh z nočno inverzijo; ob dežju ali oblačnosti se dolina obnaša kot okolica in je popravek lahko celo slabši (rdeče). Samo položaji z vsaj 8 razrešenimi dnevi.</p>');
    json('/data/mtr-reliability.json').then(zanesljivost).catch(() => {});
  }

  /* Ko model reče X %, kolikokrat se je zgodilo (tools/ai/export_reliability.py). Preverjanje za nazaj po mesecih, ne živo. */
  function zanesljivost(d) {
    const o = v => Math.round(v * 100);
    const graf = (naslov, k, opis) => {
      const e = (d[k] || {})['D+1']; if (!e || !e.bins || !e.bins.length) return '';
      const W = 340, P = 44, S = W - P - 14, x = v => P + v * S, y = v => W - P - v * S, t = (a, b, s, r = '') => '<text x="' + a + '" y="' + b + '" ' + r + '>' + s + '</text>';
      let g = [0, .25, .5, .75, 1].map(v => '<path d="M' + x(0) + ' ' + y(v) + 'H' + x(1) + 'M' + x(v) + ' ' + y(0) + 'V' + y(1) + '" stroke="var(--mreza)"/>' + t(P - 7, y(v) + 4, o(v), 'text-anchor="end"') + t(x(v), W - P + 17, o(v), 'text-anchor="middle"')).join('');
      g += '<path d="M' + x(0) + ' ' + y(0) + 'L' + x(1) + ' ' + y(1) + '" stroke="var(--muted)" stroke-dasharray="4 3"/>';
      const p = e.bins.filter(b => b.n >= 10).map(b => [x(b.mean_p), y(b.freq), b]);
      g += '<polyline fill="none" stroke="var(--blue)" stroke-width="2.2" points="' + p.map(q => q[0] + ',' + q[1]).join(' ') + '"/>' + p.map(q => '<circle cx="' + q[0] + '" cy="' + q[1] + '" r="' + Math.max(3, Math.min(9, Math.sqrt(q[2].n) * .7)) +
        '" fill="var(--blue)"><title>napovedano ' + o(q[2].mean_p) + ' %, zgodilo se je v ' + o(q[2].freq) + ' % (' + q[2].n + ' dni)</title></circle>').join('');
      return '<div><h3>' + naslov + '</h3><svg viewBox="0 0 ' + W + ' ' + W + '" role="img" aria-label="' + naslov + ': napovedana verjetnost in delež dni, ko se je zgodilo">' + g + t(P + S / 2, W - 6, 'napovedana verjetnost (%)', 'text-anchor="middle"') +
        '<text transform="translate(12 ' + (P + S / 2 - 20) + ') rotate(-90)" text-anchor="middle">zgodilo se je (%)</text></svg><p class="ok-pj">' + opis + ' Brierjeva ocena ' + st(e.brier, 3) + ' (samo klimatologija: ' + st(e.brier_climatology, 3) + '; manj je bolje), ' + e.n + ' dni.</p></div>';
    };
    const zm = ((d.frost || {})['D+1'] || {}).frost_nights, h = graf('Dež jutri (vsaj 0,2 mm)', 'rain', 'Pika na črtkani črti pomeni popolno zanesljivost.') + graf('Zmrzal zjutraj (najnižja do 0 °C)', 'frost', zm ? 'V obdobju je bilo ' + zm + ' noči z zmrzaljo.' : '');
    if (!h) return;
    const b = (((d.rain || {})['D+1'] || {}).bins || []).slice(-1)[0];   // stavek o najvišjem razredu izhaja iz podatkov
    const vrhnji = b && b.hi >= 1 && b.n >= 20 ? ' Ob zelo visoki verjetnosti dežja (nad 90 %) je dež padel v ' + o(b.freq) + ' % dni' + (b.mean_p - b.freq > .05 ? '; MTR je tam nekoliko preveč samozavesten.' : '.') : '';
    $('mtr-reliability').innerHTML = kart('Ko MTR reče 70 %, se to zgodi v 70 % primerov?', '<div class="tr-zan" style="margin-top:.8rem">' + h + '</div><p class="ok-pj" style="margin-top:.8rem">Preverjanje za nazaj' + (d.since ? ' (od ' + MES[+d.since.slice(5, 7) - 1] + ' ' + d.since.slice(0, 4) + ')' : '') +
      ': vsak mesec je napovedan z modelom, učenim samo na prejšnjih mesecih. Točka nad črtkano črto pomeni, da se je dogodek zgodil pogosteje, kot je bilo napovedano. Razredi z manj kot 10 dnevi niso narisani.' + vrhnji + ' To ni sprotno preverjanje; graf se osveži ob ponovnem učenju modela.</p>');
  }

  if (typeof echarts === 'undefined') { ['loading', 'mtr-acc-loading'].forEach(i => { $(i).textContent = 'Knjižnice za grafe ni bilo mogoče naložiti. Povprečja po letih so zgoraj, mesečna na strani Klima.'; }); return; }
  meritve(); tocnost();
})();
