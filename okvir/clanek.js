/* Grafi Chart.js v članku sledijo temi. Barve v člankih so zapisane za temno podlago; svetlo različico vsake prebere iz tabele
   <style id="barve"> (tools/blog_okvir.py), zato je izračun samo eden. Naloži se pred Chart.js in skriptami članka. */
(function () {
  'use strict';
  var C, koren = document.documentElement, grafi = [];
  /* barva, ki jo skripta članka vpiše v slog elementa (temo zamenja CSS sam); #rrggbb22 = prosojna podlaga */
  window.okBarva = function (c) {
    var m = /^#([0-9a-f]{6})([0-9a-f]{2})$/i.exec(c || ''), k = m || kljuc(String(c || ''));
    if (m) return 'color-mix(in srgb,var(--x-' + m[1].toLowerCase() + ',#' + m[1] + ') ' + Math.round(parseInt(m[2], 16) / 2.55) + '%,transparent)';
    return k ? 'var(--x-' + k + ',' + c + ')' : c;
  };
  function kljuc(c) {
    var m, a = 1, r;
    if ((m = /^#([0-9a-f]{3,8})$/i.exec(c))) {
      r = m[1].toLowerCase();
      if (r.length === 3) r = r.replace(/./g, '$&$&');
      if (r.length === 8) { a = parseInt(r.slice(6), 16) / 255; r = r.slice(0, 6); }
      return r + (a >= 1 ? '' : '-' + Math.round(a * 1000));
    }
    if ((m = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)[\s,/]*([\d.]+)?\s*\)$/i.exec(c))) {
      a = m[4] == null ? 1 : +m[4];
      return [m[1], m[2], m[3]].map(function (x) { return ('0' + (+x).toString(16)).slice(-2); }).join('') + (a >= 1 ? '' : '-' + Math.round(a * 1000));
    }
    return '';
  }
  var slog;
  function barva(c) {
    if (typeof c !== 'string' || koren.dataset.theme === 'dark') return c;
    var k = kljuc(c.trim());
    return k && (slog = slog || getComputedStyle(koren)).getPropertyValue('--x-' + k).trim() || c;
  }
  function prevod(v, ime) {   // kopija nastavitev z barvami za trenutno temo; podatki (data, labels) ostanejo isti
    if (typeof v === 'string') return ime === 'family' ? 'Inter' : barva(v);
    if (typeof v === 'function') return /colou?r/i.test(ime) ? function () { return prevod(v.apply(this, arguments), ime); } : v;
    if (Array.isArray(v)) return ime === 'data' || ime === 'labels' ? v : v.map(function (x) { return prevod(x, ime); });
    if (v && Object.getPrototypeOf(v) === Object.prototype) {
      var o = {};
      Object.keys(v).forEach(function (k) { o[k] = prevod(v[k], k); });
      return o;
    }
    return v;
  }
  function pripravi(cfg) {
    return Object.assign({}, cfg, { options: prevod(cfg.options || {}, ''), data: Object.assign({}, cfg.data, { datasets: (cfg.data.datasets || []).map(function (d) { return prevod(d, ''); }) }) });
  }
  function osnova() { C.defaults.color = koren.dataset.theme === 'dark' ? '#b7c6bd' : '#4f5f55'; C.defaults.borderColor = koren.dataset.theme === 'dark' ? 'rgba(255,255,255,.1)' : 'rgba(28,42,34,.12)'; C.defaults.font.family = 'Inter'; }
  // Chart.js se lahko naloži za to skripto ali šele na zahtevo: ovoj dobi v trenutku, ko se knjižnica prijavi
  var ovoj;
  function ovij(x) {
    C = x; osnova();
    ovoj = class extends x { constructor(el, cfg) { super(el, pripravi(cfg)); grafi.push([this, cfg]); } };
  }
  if (window.Chart) ovij(window.Chart);
  Object.defineProperty(window, 'Chart', { configurable: true, get: function () { return ovoj; }, set: ovij });
  document.addEventListener('ok-tema', function () {
    slog = null; if (!C) return; osnova();
    grafi.forEach(function (g) {
      var n = pripravi(g[1]);
      g[0].options = n.options;
      g[0].data.datasets.forEach(function (d, i) { Object.keys(n.data.datasets[i]).forEach(function (k) { if (k !== 'data') d[k] = n.data.datasets[i][k]; }); });
      g[0].update('none');
    });
  });
})();
