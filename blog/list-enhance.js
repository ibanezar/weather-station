/* Seznam člankov (/blog/ in strani tem): iskanje po naslovu, povzetku in temah, razvrščanje, »Pokaži več« ter ocene, komentarji
   in všečki ob datumu. Kartice, teme in povezave so v HTML (tools/blog_okvir.py), zato brez skripte stran deluje v celoti. */
(function () {
  'use strict';
  var PROXY = 'https://api.meteorec.si', NOVO_DNI = 14, KOS = 24;
  var list = document.querySelector('.post-list'), polje = document.getElementById('bf-input');
  if (!list) return;
  function norm(s) { return (s || '').toLowerCase().replace(/č|ć/g, 'c').replace(/š/g, 's').replace(/ž/g, 'z').replace(/đ/g, 'd'); }
  function mn(n, a, b, c, d) { var m = n % 100; return n + '\u00a0' + (m === 1 ? a : m === 2 ? b : m === 3 || m === 4 ? c : d); }
  var vse = [].map.call(list.children, function (li, i) {
    var a = li.querySelector('.post-card'), m = (a.getAttribute('href') || '').match(/([a-z0-9][a-z0-9-]*)\.html/i);
    return { li: li, slug: m ? m[1].toLowerCase() : '', hay: norm(li.textContent), avg: 0, n: 0, kom: 0, vsec: 0, i: i };
  });
  var po = {}, koliko = KOS, izraz = '', se, prazno = document.getElementById('bf-empty'), red = document.getElementById('bf-sort');
  vse.forEach(function (d) { po[d.slug] = d; });

  function izris() {
    var besede = norm(izraz).split(/\s+/).filter(Boolean), z = 0;
    vse.forEach(function (d) {
      var ok = besede.every(function (b) { return d.hay.indexOf(b) !== -1; });
      if (ok) z++;
      d.li.hidden = !ok || z > koliko;
    });
    list.classList.toggle('isce', !!besede.length || !!red && red.value !== 'new');
    if (prazno) prazno.hidden = z > 0;
    if (!se) {
      se = document.createElement('p'); se.className = 'bf-se';
      se.innerHTML = '<button type="button" class="bf-tag"></button>';
      list.insertAdjacentElement('afterend', se);
      se.firstChild.addEventListener('click', function () {
        var prej = koliko; koliko += KOS; izris();
        var v = vse.filter(function (d) { return !d.li.hidden; })[prej];
        if (v) v.li.querySelector('a').focus({ preventScroll: true });   // tipkovnica nadaljuje pri prvem novem članku
      });
    }
    se.hidden = z <= koliko;
    se.firstChild.textContent = 'Pokaži še ' + Math.min(KOS, z - koliko) + ' od ' + (z - koliko) + ' člankov';
  }
  izris();

  if (polje) {
    polje.addEventListener('input', function () { izraz = polje.value; koliko = KOS; izris(); });
    polje.form.addEventListener('submit', function (e) { e.preventDefault(); });
    var q = new URLSearchParams(location.search).get('q');   // npr. s strani 404
    if (q) { polje.value = izraz = q; izris(); }
  }
  if (red) {
    red.closest('.bf-sort').style.visibility = '';
    red.addEventListener('change', function () {
      var k = { rating: function (d) { return d.n ? d.avg * 1000 + d.n : -1; }, comments: function (d) { return d.kom; }, likes: function (d) { return d.vsec; } }[red.value];
      vse.sort(function (a, b) { return (k ? k(b) - k(a) : 0) || a.i - b.i; });
      vse.forEach(function (d) { list.appendChild(d.li); });
      koliko = KOS; izris();
    });
  }

  var slugi = vse.map(function (d) { return d.slug; }).filter(Boolean), json = function (u, z) { return fetch(u).then(function (r) { return r.json(); }).catch(function () { return z; }); };
  json('/blog.json', []).then(function (posts) {
    posts.forEach(function (p) {
      var d = po[(p.slug || '').toLowerCase()];
      if (!d) return;
      d.hay += ' ' + norm((p.tags || []).join(' '));
      var dni = (Date.now() - new Date(p.date).getTime()) / 864e5;
      if (dni >= 0 && dni <= NOVO_DNI) d.li.querySelector('.date').insertAdjacentHTML('afterbegin', '<span class="post-new">novo</span>');
    });
    if (izraz) izris();
  });
  var s = encodeURIComponent(slugi.join(','));
  Promise.all([json(PROXY + '/blog-comments?slugs=' + s, {}), json(PROXY + '/like?slugs=' + s, {})]).then(function (r) {
    var oc = r[0].ratings || {}, ko = r[0].comments || {}, vs = r[1].likes || {};
    slugi.forEach(function (x) {
      var d = po[x], o = oc[x], t = [];
      if (o && o.count) { d.avg = o.avg; d.n = o.count; t.push('★\u00a0' + o.avg.toFixed(1).replace('.', ',') + ' (' + o.count + ')'); }
      if ((d.kom = ko[x] || 0)) t.push(mn(d.kom, 'komentar', 'komentarja', 'komentarji', 'komentarjev'));
      d.vsec = vs[x] || 0;
      if (t.length) d.li.querySelector('.date').insertAdjacentHTML('beforeend', ' <span class="post-odziv">· ' + t.join(' · ') + '</span>');
    });
  });
})();
