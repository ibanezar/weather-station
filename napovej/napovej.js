/*
 * napovej/napovej.js — »Prehiti model«: vsak dan napoveš jutrišnjo najvišjo in
 * najnižjo temperaturo ter dež za Rečico ob Savinji, naslednji dan pa te oceni
 * meritev postaje IREICA1 — po ISTEM pravilu kot ARSO, Open-Meteo, MTR in
 * ECMWF AIFS na semaforju /tocnost-napovedi/.
 *
 * Zakaj je to več kot kviz: nasprotniki niso izmišljeni. So iste napovedi, ki
 * jih tools/verify_forecasts.py vsak večer zabeleži kot čakajoče in jih naslednji
 * dan oceni. Igra jih samo pokaže še tebi in tvojo oceno zloži zraven, na isto
 * tabelo. Zato je »premagal sem Open-Meteo« tu preverljiva trditev in ne občutek.
 *
 * ROČNO pisana, samostojna datoteka (ni generirana). Stran /napovej/ ne nalaga
 * app.js — isto načelo kot igra/igra.js in meteogasilec/gasilec.js.
 *
 * TA DATOTEKA KROGA NE SESTAVLJA. Krog dneva (tarčni datum, napovedi modelov,
 * namigi, razrešeni dnevi) v celoti pripravi tools/generate_napovej_page.py in
 * ga zapiše vdelanega v HTML (#np-krog) ter v /napovej/krog.json. Razlog je isti
 * kot pri igri /igra/: modelski teki se čez dan menjajo, zato bi klic iz
 * brskalnika ob 7:00 in ob 20:00 dal drugačne nasprotnike, deljeni rezultati pa
 * ne bi bili primerljivi.
 *
 * NIČESAR NE SKRIVA. Napovedi modelov so v isti datoteki, ki jo naloži brskalnik,
 * in so tako ali tako objavljene drugod po strani. Igra jih pred oddajo samo ne
 * kaže — kdor jih prepiše, ne igra proti modelu, ampak je model.
 *
 * OSEBNA ZGODOVINA (sezona, niz, "kako sem se odrezal") ostane v localStorage —
 * ni računa, ni gesla. JAVNA LESTVICA (dan/teden/mesec, glej izrisiLestvico) pa
 * ni prepisljiva: ob zaklepu napovedi (shrani(), spodaj) gre isti vnos tudi na
 * worker (posljiNaLestvico), ki ga naslednje jutro oceni SAM proti izmerjenemu
 * dnevu (_cronScoreNapovej v worker.js) — igralec svojega rezultata za lestvico
 * nikoli ne izračuna in ne odda sam. Kdor bi po tem popravil localStorage, na
 * javni lestvici s tem ne spremeni ničesar; kvečjemu zavede sam sebe v kartici
 * "Tvoja sezona" spodaj.
 *
 * ZGRADBA: spodaj je najprej ČIST MODEL (ocenjevanje, sezonska statistika) brez
 * vsake navezave na DOM, nato prikazni del. Model se izvozi tudi za Node, ker ga
 * preverja tools/test_napovej.mjs — isti pristop kot pri igri /igra/ in pri Horn
 * naklonu v gasilec.js. Novo pravilo ocenjevanja naj gre v model, ne v prikaz.
 */
(function (global) {
  'use strict';

  // ═══════════════════════════════════════════════════════════════════════
  //  MODEL — čisto ocenjevanje, brez DOM.
  // ═══════════════════════════════════════════════════════════════════════

  // Prag mokrega dneva. ISTI kot pri učenju MTR (train_recica_mos.py) in pri
  // Brierjevi oceni v verify_forecasts.py — če ga spremeniš, spremeni tam.
  var MOKER_MM = 0.2;

  // Toleranca za točke: pri tolikšni napaki je kategorija vredna 0 točk.
  // 5 °C ni izbrano na pamet — toliko je bila avgusta 2026 največja dnevna
  // napaka ARSO na semaforju. Napoved, ki se zmoti za več, ni več napoved.
  var TOL_T = 5;
  var TOL_DEZ = 10;   // mm; nad tem je napoved dežja brez vrednosti

  // Tekmovalci. Vrstni red je vrstni red na tabeli; `dez` pove, ali vir sploh
  // napoveduje milimetre — ARSO objavlja besedno napoved brez njih, MTR pa
  // verjetnost padavin (pop), ne količine. Zato glavna ocena teče SAMO po
  // temperaturah: le tako so vsi štirje modeli in igralec na istem merilu.
  var VIRI = [
    { id: 'arso', ime: 'ARSO', dez: false },
    { id: 'open_meteo', ime: 'Open-Meteo', dez: true },
    { id: 'meteorec', ime: 'MTR', dez: false },
    { id: 'aifs', ime: 'ECMWF AIFS', dez: true }
  ];

  function napaka(nap, dej) {
    if (nap === null || nap === undefined || dej === null || dej === undefined) return null;
    return Math.round(Math.abs(nap - dej) * 10) / 10;
  }

  function tocke(err, tol) {
    if (err === null || err === undefined) return null;
    return Math.max(0, Math.round(100 * (1 - err / tol)));
  }

  /* Ali je vir napovedal moker dan? Milimetri, kjer jih vir ima; verjetnost
     (pop >= 0,5) pri MTR. Vrne null, če vir o padavinah ne pove ničesar. */
  function mokro(nap) {
    if (!nap) return null;
    if (nap.dez !== null && nap.dez !== undefined) return nap.dez >= MOKER_MM;
    if (nap.pop !== null && nap.pop !== undefined) return nap.pop >= 0.5;
    return null;
  }

  /* Ocena ene napovedi proti izmerjenemu dnevu.
     nap: {tmax, tmin, dez?, pop?}   dej: {tmax, tmin, dez}
     Glavna ocena (`skupaj`) je povprečje točk obeh temperatur — dež je zraven
     kot ločena mera, ker ga polovica virov ne napoveduje v milimetrih. */
  function oceni(nap, dej) {
    if (!nap || !dej) return null;
    var e = {
      tmax: napaka(nap.tmax, dej.tmax),
      tmin: napaka(nap.tmin, dej.tmin),
      dez: napaka(nap.dez, dej.dez)
    };
    var t = {
      tmax: tocke(e.tmax, TOL_T),
      tmin: tocke(e.tmin, TOL_T),
      dez: tocke(e.dez, TOL_DEZ)
    };
    var temp = [];
    if (t.tmax !== null) temp.push(t.tmax);
    if (t.tmin !== null) temp.push(t.tmin);
    var m = mokro(nap);
    var dejMokro = (dej.dez === null || dej.dez === undefined) ? null : dej.dez >= MOKER_MM;
    return {
      napake: e,
      tocke: t,
      skupaj: temp.length ? Math.round(temp.reduce(function (a, b) { return a + b; }, 0) / temp.length) : null,
      mokro: m,
      zadel_mokro: (m === null || dejMokro === null) ? null : (m === dejMokro)
    };
  }

  /* Lestvica enega razrešenega dne: igralec + vsi modeli, ki so ta dan
     napovedali, urejeni po skupni oceni. Vir brez ocene (manjkajoča napoved)
     na lestvico ne gre — ne sme pristati na dnu, kot da bi se zmotil. */
  function lestvica(dan, vnos) {
    var out = [];
    var dej = dan && dan.dejansko;
    if (!dej) return out;
    if (vnos) {
      var o = oceni(vnos, dej);
      if (o && o.skupaj !== null) out.push({ id: 'ti', ime: 'Ti', jaz: true, nap: vnos, o: o });
    }
    VIRI.forEach(function (v) {
      var nap = (dan.modeli || {})[v.id];
      if (!nap) return;
      var oc = oceni(nap, dej);
      if (oc && oc.skupaj !== null) out.push({ id: v.id, ime: v.ime, jaz: false, nap: nap, o: oc });
    });
    out.sort(function (a, b) { return b.o.skupaj - a.o.skupaj; });
    return out;
  }

  /* Koliko modelov je igralec ta dan premagal (in koliko jih je sploh bilo). */
  function premagani(vrstice) {
    var jaz = null, modeli = 0, pod = 0;
    vrstice.forEach(function (r) { if (r.jaz) jaz = r; else modeli++; });
    if (!jaz) return null;
    vrstice.forEach(function (r) { if (!r.jaz && r.o.skupaj < jaz.o.skupaj) pod++; });
    return { premagal: pod, od: modeli, mesto: vrstice.indexOf(jaz) + 1, skupaj: vrstice.length };
  }

  function povp(a) {
    if (!a.length) return null;
    return Math.round((a.reduce(function (x, y) { return x + y; }, 0) / a.length) * 100) / 100;
  }

  /* Sezonska statistika. KLJUČNO: modele meri SAMO na dnevih, ki jih je igralec
     tudi igral. Primerjava s 50-dnevnim povprečjem modela proti tvojim petim
     dnevom ne bi bila primerjava, ampak dve različni meritvi na isti tabeli. */
  function sezona(razreseni, vnosi) {
    var dnevi = Object.keys(vnosi || {}).filter(function (d) {
      return razreseni && razreseni[d] && razreseni[d].dejansko;
    }).sort();
    var zbir = {};
    function prazno(ime) {
      return { ime: ime, tmax: [], tmin: [], dez: [], skupaj: [], mokro_zadel: 0, mokro_n: 0, n: 0 };
    }
    zbir.ti = prazno('Ti');
    VIRI.forEach(function (v) { zbir[v.id] = prazno(v.ime); });

    var zmage = 0, remiji = 0;
    dnevi.forEach(function (d) {
      var dan = razreseni[d];
      var vrstice = lestvica(dan, vnosi[d]);
      vrstice.forEach(function (r) {
        var z = zbir[r.id];
        if (!z) return;
        z.n++;
        if (r.o.napake.tmax !== null) z.tmax.push(r.o.napake.tmax);
        if (r.o.napake.tmin !== null) z.tmin.push(r.o.napake.tmin);
        if (r.o.napake.dez !== null) z.dez.push(r.o.napake.dez);
        if (r.o.skupaj !== null) z.skupaj.push(r.o.skupaj);
        if (r.o.zadel_mokro !== null) { z.mokro_n++; if (r.o.zadel_mokro) z.mokro_zadel++; }
      });
      var p = premagani(vrstice);
      if (p && p.mesto === 1) zmage++;
      else if (p && p.premagal > 0) remiji++;
    });

    var vrsta = Object.keys(zbir).map(function (id) {
      var z = zbir[id];
      return {
        id: id, ime: z.ime, n: z.n,
        mae_tmax: povp(z.tmax), mae_tmin: povp(z.tmin), mae_dez: povp(z.dez),
        tocke: povp(z.skupaj),
        mokro_delez: z.mokro_n ? Math.round((z.mokro_zadel / z.mokro_n) * 100) : null
      };
    }).filter(function (z) { return z.n > 0; });
    vrsta.sort(function (a, b) { return (b.tocke === null ? -1 : b.tocke) - (a.tocke === null ? -1 : a.tocke); });

    return { dnevi: dnevi, n: dnevi.length, vrstice: vrsta, zmage: zmage, delne: remiji, niz: niz(vnosi) };
  }

  /* Niz zaporednih dni z oddano napovedjo, šteto nazaj od zadnjega oddanega.
     Meri vztrajnost, ne uspeha — zato ne zahteva razrešitve. */
  function niz(vnosi) {
    var d = Object.keys(vnosi || {}).sort();
    if (!d.length) return 0;
    var n = 1;
    for (var i = d.length - 1; i > 0; i--) {
      var a = new Date(d[i] + 'T00:00:00Z').getTime();
      var b = new Date(d[i - 1] + 'T00:00:00Z').getTime();
      if (Math.round((a - b) / 86400000) === 1) n++; else break;
    }
    return n;
  }

  /* Datum + n dni, brez odvisnosti od časovnega pasu (delamo v UTC polnoči). */
  function plusDni(iso, n) {
    var t = new Date(iso + 'T00:00:00Z');
    t.setUTCDate(t.getUTCDate() + n);
    return t.toISOString().slice(0, 10);
  }

  function danesISO(zdaj) {
    var d = zdaj || new Date();
    return [d.getFullYear(),
      String(d.getMonth() + 1).padStart(2, '0'),
      String(d.getDate()).padStart(2, '0')].join('-');
  }

  /* Ali krog še sprejema napoved? Tarča mora biti PRIHODNJI dan: za dan, ki že
     teče (ali je mimo), napoved ni napoved. Ob izpadu dnevnega teka je krog
     zastarel in stran to pove, namesto da bi tiho pobirala napovedi za nazaj. */
  function odprt(krog, zdaj) {
    if (!krog || !krog.tarca) return false;
    return krog.tarca > danesISO(zdaj);
  }

  /* Osebna kartica za deljenje (»Moja napoved«). Ista sezonska statistika kot
     tabela »Tvoja sezona«, le zloženo za sliko: mesto med viri, dvoboji z vsakim
     modelom (po dnevih, ki si jih igral), najboljši in najslabši dan.
     Pod MIN_KARTICA razrešenimi dnevi kartice ni: tri dni še ni vzorec in kartica
     bi trdila več, kot podatki dopuščajo. Samo zunanje vrednosti, ki jih je igralec
     sam vpisal; notranjih meritev tu ni. */
  var MIN_KARTICA = 3;

  function kartica(razreseni, vnosi) {
    var s = sezona(razreseni, vnosi);
    if (s.n < MIN_KARTICA) return null;
    var jaz = null;
    s.vrstice.forEach(function (z) { if (z.id === 'ti') jaz = z; });
    if (!jaz || jaz.tocke === null) return null;

    var proti = {};
    VIRI.forEach(function (v) { proti[v.id] = { id: v.id, ime: v.ime, zmage: 0, remiji: 0, porazi: 0, n: 0 }; });
    var najb = null, najs = null;
    s.dnevi.forEach(function (d) {
      var vr = lestvica(razreseni[d], vnosi[d]);
      var j = vr.filter(function (r) { return r.jaz; })[0];
      if (!j) return;
      vr.forEach(function (r) {
        if (r.jaz || !proti[r.id]) return;
        var p = proti[r.id];
        p.n++;
        if (j.o.skupaj > r.o.skupaj) p.zmage++;
        else if (j.o.skupaj < r.o.skupaj) p.porazi++;
        else p.remiji++;
      });
      var rec = { datum: d, skupaj: j.o.skupaj, nap: j.nap, dej: razreseni[d].dejansko };
      if (!najb || rec.skupaj > najb.skupaj) najb = rec;   // ob izenačenju ostane starejši dan
      if (!najs || rec.skupaj < najs.skupaj) najs = rec;
    });
    return {
      n: s.n, od: s.dnevi[0], do: s.dnevi[s.dnevi.length - 1],
      tocke: jaz.tocke, mae_tmax: jaz.mae_tmax, mae_tmin: jaz.mae_tmin,
      mesto: s.vrstice.indexOf(jaz) + 1, skupaj: s.vrstice.length, vrstice: s.vrstice,
      proti: VIRI.map(function (v) { return proti[v.id]; }).filter(function (p) { return p.n > 0; }),
      najboljsi: najb, najslabsi: najs, zmage: s.zmage, niz: s.niz
    };
  }

  /* Dvoboj, s katerim se igralec najraje pohvali: model, ki ga je premagal v
     največjem deležu dni (ob izenačenju tisti z več dnevi). null, če ni nobenega
     dne z zmago: kartica potem ne trdi »premagal sem …«. */
  function najboljsiDvoboj(k) {
    var best = null;
    (k && k.proti || []).forEach(function (p) {
      if (p.zmage < 1) return;
      var d = p.zmage / p.n;
      if (!best || d > best.d || (d === best.d && p.n > best.p.n)) best = { p: p, d: d };
    });
    return best ? best.p : null;
  }

  var Model = {
    MOKER_MM: MOKER_MM, TOL_T: TOL_T, TOL_DEZ: TOL_DEZ, VIRI: VIRI, MIN_KARTICA: MIN_KARTICA,
    napaka: napaka, tocke: tocke, mokro: mokro, oceni: oceni,
    lestvica: lestvica, premagani: premagani, sezona: sezona, niz: niz,
    kartica: kartica, najboljsiDvoboj: najboljsiDvoboj,
    plusDni: plusDni, danesISO: danesISO, odprt: odprt
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = Model;
  global.Napovej = Model;

  if (typeof document === 'undefined') return;   // Node: samo model, brez prikaza

  // ═══════════════════════════════════════════════════════════════════════
  //  PRIKAZ
  // ═══════════════════════════════════════════════════════════════════════

  var LS = 'meteorec-napovej-v1';
  var LS_IGRALEC = 'meteorec-napovej-igralec';
  var LS_IME = 'meteorec-napovej-ime';
  // Worker, ki oceni oddane napovedi in servira javno lestvico — glej
  // POST /napovej/vnos in GET /napovej/lestvica v worker.js. Ista domena kot
  // ARSO_WORKER v meteogasilec/gasilec.js (en sam Cloudflare Worker za vse).
  var LESTVICA_WORKER = 'https://api.meteorec.si';
  var $ = function (id) { return document.getElementById(id); };

  function st(v, d) {
    if (v === null || v === undefined) return '—';
    return v.toFixed(d === undefined ? 1 : d).replace('.', ',');
  }

  function escHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* Naključen, trajen id igralca (localStorage) — NI identiteta, samo ključ,
     da lestvica za teden/mesec ve, kateri vnosi so istega igralca. Vzdevek
     (ime) je ločen in prostovoljen okras, ki se lahko med dnevi spremeni. */
  function igralecId() {
    var re = /^[a-zA-Z0-9_-]{8,40}$/;
    try {
      var id = localStorage.getItem(LS_IGRALEC);
      if (id && re.test(id)) return id;
    } catch (e) { /* fall through */ }
    var abc = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    var bajti = (window.crypto && crypto.getRandomValues) ? crypto.getRandomValues(new Uint8Array(24)) : null;
    var novId = '';
    for (var i = 0; i < 24; i++) {
      novId += abc[(bajti ? bajti[i] : Math.floor(Math.random() * 256)) % abc.length];
    }
    try { localStorage.setItem(LS_IGRALEC, novId); } catch (e) { /* ni localStorage — id ostane samo za ta klic */ }
    return novId;
  }

  function beriIme() {
    try { return localStorage.getItem(LS_IME) || ''; } catch (e) { return ''; }
  }

  function shraniIme(ime) {
    try { localStorage.setItem(LS_IME, ime); } catch (e) { /* ni usodno — polje se prihodnjič ne prednastavi */ }
  }

  /* Slovenska množina: 1 dan, 2 dneva, 3 dnevi, 5 dni. Brez tega piše
     »niz 1 dni«, kar je drobna reč, a je prvo, kar bralec opazi. */
  function mnozina(n, ena, dva, tri, pet) {
    var m = Math.abs(n) % 100;
    if (m === 1) return ena;
    if (m === 2) return dva;
    if (m === 3 || m === 4) return tri;
    return pet;
  }

  function datumSlo(iso) {
    var p = iso.split('-');
    return Number(p[2]) + '. ' + Number(p[1]) + '. ' + p[0];
  }

  /* ── Shramba ────────────────────────────────────────────────────────────
     Oddana napoved se NE prepiše. Enkrat oddana je oddana — sicer bi lahko
     zjutraj, ko je dan že razrešen, popravil včerajšnjo in »premagal« vse. */
  function beri() {
    try {
      var d = JSON.parse(localStorage.getItem(LS) || '{}');
      return (d && typeof d.vnosi === 'object' && d.vnosi) ? d.vnosi : {};
    } catch (e) { return {}; }
  }

  function shrani(datum, vnos) {
    var vsi = beri();
    if (vsi[datum]) return false;              // zaklenjeno, ne dotikamo se
    vsi[datum] = vnos;
    try {
      localStorage.setItem(LS, JSON.stringify({ v: 1, vnosi: vsi }));
    } catch (e) { return false; }
    return true;
  }

  /* ── Krog ───────────────────────────────────────────────────────────────
     Vdelan v HTML; če je krog.json svežji (stran je predpomnjena, datoteka pa
     ne), ga zamenjamo — isti vzorec kot nivo.json pri igri. */
  function vdelanKrog() {
    var el = $('np-krog');
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  var krog = vdelanKrog();

  function osveziKrog() {
    if (!krog) return Promise.resolve();
    return fetch('/napovej/krog.json', { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (nov) {
        if (nov && nov.tarca && (!krog.tarca || nov.tarca > krog.tarca)) krog = nov;
      })
      .catch(function () { /* stran deluje z vdelanim krogom */ });
  }

  /* ── Izris ──────────────────────────────────────────────────────────────── */

  function izrisiNamig() {
    if (!krog || !krog.namig) return;
    var k = krog.namig.klima || {}, v = krog.namig.vceraj || {};
    var pari = [
      ['np-h-tmax', st(k.tmax_med) + ' °C'],
      ['np-h-tmin', st(k.tmin_med) + ' °C'],
      ['np-h-dez', k.dez_delez === null || k.dez_delez === undefined ? '—' : k.dez_delez + ' %'],
      ['np-h-vtmax', st(v.tmax) + ' °C'],
      ['np-h-vtmin', st(v.tmin) + ' °C'],
      ['np-h-vdez', st(v.dez) + ' mm']
    ];
    pari.forEach(function (p) { var el = $(p[0]); if (el) el.textContent = p[1]; });
    var d = $('np-h-datum');
    if (d && v.datum) d.textContent = datumSlo(v.datum);
  }

  function vrsticaLestvice(r, kat) {
    var val, err;
    if (kat === 'tmax') { val = st(r.nap.tmax) + ' °C'; err = r.o.napake.tmax; }
    else { val = st(r.nap.tmin) + ' °C'; err = r.o.napake.tmin; }
    return '<tr' + (r.jaz ? ' class="np-me"' : '') + '><th>' + r.ime + '</th>' +
      '<td>' + val + '</td><td>' + (err === null ? '—' : '±' + st(err)) + '</td></tr>';
  }

  /* Kartica oddaje: pred oddajo obrazec, po oddaji tvoja napoved + nasprotniki. */
  function izrisiOddajo() {
    var box = $('np-play');
    var f = $('np-form'), l = $('np-locked');
    if (!box || !krog || !f || !l) return;   // kartico je morda že prevzelo obvestilo
    var tarca = krog.tarca;
    var vnos = beri()[tarca];

    if (!odprt(krog) && !vnos) {
      box.innerHTML = '<p class="np-note">🟡 Krog za ' + datumSlo(tarca) + ' je zaključen, ' +
        'nov pa še ni bil objavljen. Napovedi za dan, ki že teče, igra ne sprejema — ' +
        'poskusi znova, ko se stran zjutraj osveži.</p>';
      return;
    }
    if (!vnos) {
      f.hidden = false;
      l.hidden = true;
      return;
    }

    f.hidden = true;
    l.hidden = false;

    var modeli = VIRI.map(function (v) {
      var m = (krog.modeli || {})[v.id];
      if (!m) return '';
      var dez = m.dez !== null && m.dez !== undefined ? st(m.dez) + ' mm'
        : (m.pop !== null && m.pop !== undefined ? Math.round(m.pop * 100) + ' % možnost' : '—');
      return '<tr><th>' + v.ime + '</th><td>' + st(m.tmax) + ' °C</td><td>' + st(m.tmin) +
        ' °C</td><td>' + dez + '</td></tr>';
    }).join('');

    l.innerHTML =
      '<p class="np-kicker">Tvoja napoved za ' + datumSlo(tarca) + ' je zaklenjena</p>' +
      '<table class="np-table np-wide"><tr><th></th><th>Najvišja</th><th>Najnižja</th><th>Dež</th></tr>' +
      '<tr class="np-me"><th>Ti</th><td>' + st(vnos.tmax) + ' °C</td><td>' + st(vnos.tmin) +
      ' °C</td><td>' + st(vnos.dez) + ' mm</td></tr>' + modeli + '</table>' +
      '<p class="np-note">Tako so se odločili modeli. Jutri zjutraj, ko postaja izmeri ' +
      'dejanski dan, te ta stran oceni po istem pravilu kot njih.</p>';
  }

  /* Zadnji razrešeni dan, ki ga je igralec igral — »kako sem se odrezal«. */
  function izrisiIzid() {
    var box = $('np-result');
    if (!box || !krog) return;
    var vnosi = beri(), raz = krog.razreseni || {};
    var dnevi = Object.keys(vnosi).filter(function (d) { return raz[d] && raz[d].dejansko; }).sort();
    if (!dnevi.length) { box.hidden = true; return; }
    var d = dnevi[dnevi.length - 1];
    var dan = raz[d], vrstice = lestvica(dan, vnosi[d]), p = premagani(vrstice);
    if (!p) { box.hidden = true; return; }
    var dej = dan.dejansko;

    var naslov = p.mesto === 1
      ? '🏆 ' + datumSlo(d) + ': premagal si vse modele'
      : (p.premagal > 0
        ? '✅ ' + datumSlo(d) + ': premagal si ' + p.premagal + ' od ' + p.od + ' modelov'
        : '📉 ' + datumSlo(d) + ': tokrat so bili modeli boljši');

    box.hidden = false;
    box.innerHTML =
      '<h2 class="np-h2">' + naslov + '</h2>' +
      '<p class="np-note">Postaja je izmerila <strong>' + st(dej.tmax) + ' °C</strong> / <strong>' +
      st(dej.tmin) + ' °C</strong>, padavine ' + st(dej.dez) + ' mm.</p>' +
      '<div class="np-cols">' +
      '<div><h3>Najvišja</h3><table class="np-table">' +
      vrstice.slice().sort(function (a, b) {
        return (a.o.napake.tmax === null ? 99 : a.o.napake.tmax) - (b.o.napake.tmax === null ? 99 : b.o.napake.tmax);
      }).map(function (r) { return vrsticaLestvice(r, 'tmax'); }).join('') + '</table></div>' +
      '<div><h3>Najnižja</h3><table class="np-table">' +
      vrstice.slice().sort(function (a, b) {
        return (a.o.napake.tmin === null ? 99 : a.o.napake.tmin) - (b.o.napake.tmin === null ? 99 : b.o.napake.tmin);
      }).map(function (r) { return vrsticaLestvice(r, 'tmin'); }).join('') + '</table></div>' +
      '</div>' +
      '<p class="np-share-row"><button type="button" class="np-btn np-ghost" id="np-share">Deli rezultat</button>' +
      '<span id="np-share-msg" class="np-note"></span></p>';

    var btn = $('np-share');
    if (btn) btn.addEventListener('click', function () { deli(d, vrstice, p); });
  }

  function deli(d, vrstice, p) {
    var jaz = vrstice.filter(function (r) { return r.jaz; })[0];
    var vrstic = vrstice.map(function (r) {
      return (r.jaz ? '👤 ' : '🤖 ') + r.ime + ' ' + r.o.skupaj;
    }).join('\n');
    var txt = 'Prehiti model · ' + datumSlo(d) + '\n' +
      'Moja napoved: ' + st(jaz.nap.tmax) + ' / ' + st(jaz.nap.tmin) + ' °C\n' +
      vrstic + '\n' +
      p.mesto + '. mesto od ' + p.skupaj + '\n' +
      'https://meteorec.si/napovej/';
    if (navigator.share) {
      navigator.share({ text: txt }).catch(function () { });
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(txt).then(function () {
        var m = $('np-share-msg');
        if (m) m.textContent = 'Rezultat je kopiran.';
      }).catch(function () { });
    }
  }

  function izrisiSezono() {
    var box = $('np-season');
    if (!box || !krog) return;
    var s = sezona(krog.razreseni || {}, beri());
    if (!s.n) { box.hidden = true; return; }
    var vrstice = s.vrstice.map(function (z) {
      return '<tr' + (z.id === 'ti' ? ' class="np-me"' : '') + '><th>' + z.ime + '</th>' +
        '<td>' + st(z.tocke, 0) + '</td>' +
        '<td>±' + st(z.mae_tmax) + '</td>' +
        '<td>±' + st(z.mae_tmin) + '</td>' +
        '<td>' + (z.mokro_delez === null ? '—' : z.mokro_delez + ' %') + '</td>' +
        '<td>' + z.n + '</td></tr>';
    }).join('');
    box.hidden = false;
    box.innerHTML =
      '<h2 class="np-h2">Tvoja sezona</h2>' +
      '<p class="np-note">' + s.n + ' ' +
      mnozina(s.n, 'razrešena napoved', 'razrešeni napovedi', 'razrešene napovedi', 'razrešenih napovedi') +
      ' · ' + s.zmage + '× prvo mesto · trenutni niz ' + s.niz + ' ' +
      mnozina(s.niz, 'dan', 'dneva', 'dnevi', 'dni') + '. Modeli so tu merjeni ' +
      '<strong>samo na dnevih, ki si jih igral</strong> — drugače primerjava ne bi bila poštena.</p>' +
      '<table class="np-table np-wide"><tr><th></th><th>Točke</th><th>Najvišja</th><th>Najnižja</th>' +
      '<th>Mokro/suho</th><th>Dni</th></tr>' + vrstice + '</table>' +
      '<p class="np-note">Točke: 100 pomeni popolno napoved, 0 pomeni zgrešeno za 5 °C ali več; ' +
      'stolpca s temperaturama sta povprečni absolutni napaki v °C. »Mokro/suho« je delež dni, ' +
      'ko je vir pravilno napovedal, ali bo dneva vsaj ' + st(MOKER_MM) + ' mm dežja.</p>' + blokKartice(s.n);
    poveziKartico();
  }

  /* ── Kartica za deljenje ────────────────────────────────────────────────────
     Slika 1080 × 1350 (4:5, za FB/IG), narisana v brskalniku iz tvojih podatkov
     (localStorage + krog). Na strežnik ne gre nič; ime je na kartici samo, če je
     vpisano v polje za javno lestvico. */
  var KARTICA_W = 1080, KARTICA_H = 1350;
  var KFONT = '"Inter", "Segoe UI", system-ui, -apple-system, sans-serif';

  function blokKartice(n) {
    var h = '<div class="np-kartica" id="np-kartica"><h3 class="np-h2">Kartica za deljenje</h3>';
    if (n < MIN_KARTICA) {
      var manjka = MIN_KARTICA - n;
      return h + '<p class="np-note">Kartica je na voljo po ' + MIN_KARTICA + ' razrešenih napovedih; še ' +
        manjka + ' ' + mnozina(manjka, 'dan', 'dneva', 'dnevi', 'dni') + '.</p></div>';
    }
    return h + '<p class="np-note">Slika s tvojim rezultatom proti modelom, pripravljena za Facebook in Instagram. ' +
      'Nastane v tvojem brskalniku; na kartici je ime samo, če je vpisano v polje za javno lestvico.</p>' +
      '<p class="np-share-row"><button type="button" class="np-btn" id="np-kartica-btn">Ustvari kartico</button></p>' +
      '<div id="np-kartica-out" hidden><canvas id="np-kartica-canvas" class="np-kartica-canvas" width="' + KARTICA_W +
      '" height="' + KARTICA_H + '" role="img" aria-label="Kartica Moja napoved"></canvas>' +
      '<p class="np-share-row"><button type="button" class="np-btn np-ghost" id="np-kartica-dl">Prenesi sliko</button>' +
      '<button type="button" class="np-btn np-ghost" id="np-kartica-share">Deli</button>' +
      '<span id="np-kartica-msg" class="np-note"></span></p></div></div>';
  }

  /* Negativne temperature s pomišljajem (Pravopis), decimalna vejica. */
  function kt(v) {
    if (v === null || v === undefined) return '—';
    return st(v).replace('-', '–');
  }

  function datumKratko(iso) {
    var p = iso.split('-');
    return Number(p[2]) + '. ' + Number(p[1]) + '.';
  }

  function zaobljen(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  /* Besedilo v največ `sirina` slikovnih točk: pisavo zmanjšamo, dokler ne gre. */
  function prilagodi(ctx, txt, teza, velikost, sirina, min) {
    var v = velikost;
    ctx.font = teza + ' ' + v + 'px ' + KFONT;
    while (ctx.measureText(txt).width > sirina && v > (min || 14)) {
      v -= 1;
      ctx.font = teza + ' ' + v + 'px ' + KFONT;
    }
    return v;
  }

  function narisiKartico(canvas, k, ime) {
    var W = KARTICA_W, H = KARTICA_H, P = 72;
    var ctx = canvas.getContext('2d');
    var g = ctx.createLinearGradient(0, 0, W * 0.4, H);
    g.addColorStop(0, '#0a1424'); g.addColorStop(0.55, '#0f2740'); g.addColorStop(1, '#123a5a');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // mehka sijaja in izolinije kot ozadje
    var r1 = ctx.createRadialGradient(W * 0.88, 80, 0, W * 0.88, 80, 520);
    r1.addColorStop(0, 'rgba(92,200,255,.28)'); r1.addColorStop(1, 'rgba(92,200,255,0)');
    ctx.fillStyle = r1; ctx.fillRect(0, 0, W, H);
    var r2 = ctx.createRadialGradient(80, H - 60, 0, 80, H - 60, 560);
    r2.addColorStop(0, 'rgba(255,207,92,.16)'); r2.addColorStop(1, 'rgba(255,207,92,0)');
    ctx.fillStyle = r2; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(160,200,235,.07)'; ctx.lineWidth = 2;
    for (var i = 1; i <= 7; i++) { ctx.beginPath(); ctx.arc(W + 40, -40, 150 * i, 0, Math.PI * 2); ctx.stroke(); }

    ctx.textBaseline = 'alphabetic';
    // glava
    ctx.fillStyle = '#8fc7ee'; ctx.font = '700 26px ' + KFONT;
    if ('letterSpacing' in ctx) ctx.letterSpacing = '4px';
    ctx.fillText('METEOREC · PREHITI MODEL', P, 108);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    ctx.fillStyle = '#ffffff'; ctx.font = '800 92px ' + KFONT;
    ctx.fillText('Moja napoved', P, 214);
    ctx.fillStyle = '#9fb8d2'; ctx.font = '500 30px ' + KFONT;
    var obdobje = k.od === k.do ? datumKratko(k.od) : datumKratko(k.od) + ' – ' + datumKratko(k.do) + ' ' + k.do.slice(0, 4);
    ctx.fillText(obdobje + ' · ' + k.n + ' ' + mnozina(k.n, 'razrešen dan', 'razrešena dneva', 'razrešeni dnevi', 'razrešenih dni'), P, 262);
    if (ime) {
      var iz = String(ime).slice(0, 22);
      ctx.textAlign = 'right'; ctx.fillStyle = '#d6e6f5'; ctx.font = '600 30px ' + KFONT;
      ctx.fillText(iz, W - P, 108);
      ctx.textAlign = 'left';
    }

    // obroč s točkami
    var cx = P + 190, cy = 470, R = 150;
    ctx.lineWidth = 34; ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(255,255,255,.12)';
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
    var delez = Math.max(0, Math.min(1, k.tocke / 100));
    var og = ctx.createLinearGradient(cx - R, cy - R, cx + R, cy + R);
    og.addColorStop(0, '#5cc8ff'); og.addColorStop(1, '#7af0c8');
    ctx.strokeStyle = og;
    if (delez > 0) { ctx.beginPath(); ctx.arc(cx, cy, R, -Math.PI / 2, -Math.PI / 2 + delez * Math.PI * 2); ctx.stroke(); }
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffffff'; ctx.font = '800 118px ' + KFONT;
    ctx.fillText(String(Math.round(k.tocke)), cx, cy + 34);
    ctx.fillStyle = '#9fb8d2'; ctx.font = '500 26px ' + KFONT;
    ctx.fillText('točk od 100', cx, cy + 82);
    ctx.textAlign = 'left';

    // mesto in podatki desno
    var tx = cx + R + 70, tw = W - P - tx;
    ctx.fillStyle = '#ffcf5c'; prilagodi(ctx, k.mesto + '. mesto od ' + k.skupaj, '800', 60, tw);
    ctx.fillText(k.mesto + '. mesto od ' + k.skupaj, tx, cy - 40);
    ctx.fillStyle = '#d6e6f5'; ctx.font = '500 28px ' + KFONT;
    ctx.fillText('primerjava z modeli', tx, cy + 4);
    var stat = k.zmage + '× prvo mesto';
    ctx.fillStyle = '#ffffff'; prilagodi(ctx, stat, '700', 36, tw);
    ctx.fillText(stat, tx, cy + 64);
    var niz = 'niz ' + k.niz + ' ' + mnozina(k.niz, 'dan', 'dneva', 'dnevi', 'dni');
    ctx.fillStyle = '#9fb8d2'; prilagodi(ctx, niz, '500', 30, tw);
    ctx.fillText(niz, tx, cy + 108);

    // dvoboj
    var dv = najboljsiDvoboj(k);
    var y0 = 668;
    zaobljen(ctx, P, y0, W - 2 * P, 104, 28);
    ctx.fillStyle = 'rgba(92,200,255,.14)'; ctx.fill();
    ctx.strokeStyle = 'rgba(92,200,255,.45)'; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = '#ffffff';
    var dtxt = dv ? 'Dvoboj z ' + dv.ime + ': zmaga v ' + dv.zmage + ' od ' + dv.n + ' ' + mnozina(dv.n, 'dneva', 'dni', 'dni', 'dni')
      : 'Povprečna napaka najvišje temperature: ±' + st(k.mae_tmax) + ' °C';
    prilagodi(ctx, dtxt, '700', 38, W - 2 * P - 56);
    ctx.fillText(dtxt, P + 28, y0 + 66);

    // stolpci: ti in modeli (največ 5 vrstic: jaz + 4 viri)
    var by = 818;
    ctx.fillStyle = '#8fc7ee'; ctx.font = '700 24px ' + KFONT;
    if ('letterSpacing' in ctx) ctx.letterSpacing = '3px';
    ctx.fillText('POVPREČNE TOČKE', P, by);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    var x0 = P + 250, bw = W - P - x0 - 90, vrh = 100;
    k.vrstice.forEach(function (z, i) {
      var yy = by + 24 + i * 56;
      var jazz = z.id === 'ti';
      ctx.fillStyle = jazz ? '#ffcf5c' : '#d6e6f5';
      ctx.font = (jazz ? '800 ' : '600 ') + '30px ' + KFONT;
      ctx.fillText(jazz ? 'Jaz' : z.ime, P, yy + 36);
      zaobljen(ctx, x0, yy + 8, bw, 36, 18); ctx.fillStyle = 'rgba(255,255,255,.1)'; ctx.fill();
      var tc = z.tocke === null ? 0 : Math.max(0, Math.min(vrh, z.tocke));
      if (tc > 0) {
        zaobljen(ctx, x0, yy + 8, Math.max(36, bw * tc / vrh), 36, 18);
        ctx.fillStyle = jazz ? '#ffcf5c' : '#5b8fc9'; ctx.fill();
      }
      ctx.fillStyle = jazz ? '#ffcf5c' : '#d6e6f5'; ctx.font = '700 30px ' + KFONT;
      ctx.textAlign = 'right';
      ctx.fillText(z.tocke === null ? '—' : String(Math.round(z.tocke)), W - P, yy + 36);
      ctx.textAlign = 'left';
    });

    // najboljši dan
    var ny = by + 24 + k.vrstice.length * 56 + 34;
    var nb = k.najboljsi;
    if (nb && ny + 92 < H - 80) {
      ctx.fillStyle = '#9fb8d2'; ctx.font = '600 26px ' + KFONT;
      ctx.fillText('Najboljši dan', P, ny);
      ctx.fillStyle = '#ffffff';
      var l1 = datumKratko(nb.datum) + ' · ' + nb.skupaj + ' ' + mnozina(nb.skupaj, 'točka', 'točki', 'točke', 'točk');
      prilagodi(ctx, l1, '800', 40, W - 2 * P);
      ctx.fillText(l1, P, ny + 48);
      ctx.fillStyle = '#d6e6f5';
      var l2 = 'napoved ' + kt(nb.nap.tmax) + ' / ' + kt(nb.nap.tmin) + ' °C, izmerjeno ' +
        kt(nb.dej && nb.dej.tmax) + ' / ' + kt(nb.dej && nb.dej.tmin) + ' °C';
      prilagodi(ctx, l2, '500', 28, W - 2 * P);
      ctx.fillText(l2, P, ny + 90);
    }

    // noga
    ctx.fillStyle = '#ffffff'; ctx.font = '800 34px ' + KFONT;
    ctx.fillText('meteorec.si/napovej', P, H - 40);
    ctx.fillStyle = '#7f9bb7'; ctx.font = '500 22px ' + KFONT;
    ctx.textAlign = 'right';
    ctx.fillText('Merjeno po postaji IREICA1 na Rečici ob Savinji', W - P, H - 40);
    ctx.textAlign = 'left';
  }

  function poveziKartico() {
    var btn = $('np-kartica-btn');
    if (!btn || !krog) return;
    btn.addEventListener('click', function () {
      var k = kartica(krog.razreseni || {}, beri());
      var out = $('np-kartica-out'), cv = $('np-kartica-canvas');
      if (!k || !out || !cv) return;
      var narisi = function () { narisiKartico(cv, k, beriIme()); out.hidden = false; };
      // pisave naj bodo naložene, sicer se ob prvem risanju zamenja nadomestna
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(narisi, narisi); else narisi();
    });
    var dl = $('np-kartica-dl'), sh = $('np-kartica-share');
    var kot = function (cb) {
      var cv = $('np-kartica-canvas');
      if (cv && cv.toBlob) cv.toBlob(cb, 'image/png');
    };
    if (dl) dl.addEventListener('click', function () {
      kot(function (blob) {
        if (!blob) return;
        var a = document.createElement('a');
        a.href = URL.createObjectURL(blob); a.download = 'moja-napoved-meteorec.png';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      });
    });
    if (sh) sh.addEventListener('click', function () {
      kot(function (blob) {
        if (!blob) return;
        var datoteka = new File([blob], 'moja-napoved-meteorec.png', { type: 'image/png' });
        var m = $('np-kartica-msg');
        if (navigator.canShare && navigator.canShare({ files: [datoteka] })) {
          navigator.share({ files: [datoteka], text: 'Prehiti model · https://meteorec.si/napovej/' }).catch(function () { });
        } else if (m) {
          m.textContent = 'Deljenje slike tu ni mogoče; prenesi jo in jo naloži sam.';
        }
      });
    });
  }

  function izrisi() {
    izrisiNamig();
    izrisiOddajo();
    izrisiIzid();
    izrisiSezono();
  }

  /* ── Oddaja ─────────────────────────────────────────────────────────────── */

  function stevilo(el, min, max) {
    var v = parseFloat(String(el.value).replace(',', '.'));
    if (!isFinite(v) || v < min || v > max) return null;
    return Math.round(v * 10) / 10;
  }

  function oddaj(e) {
    e.preventDefault();
    var msg = $('np-msg');
    if (!krog || !odprt(krog)) {
      msg.textContent = 'Krog ni odprt — stran se osveži vsako jutro.';
      return;
    }
    var tmax = stevilo($('np-tmax'), -30, 45);
    var tmin = stevilo($('np-tmin'), -35, 35);
    var dez = stevilo($('np-dez'), 0, 200);
    if (tmax === null || tmin === null || dez === null) {
      msg.textContent = 'Vpiši vse tri vrednosti (najvišja −30 do 45 °C, najnižja −35 do 35 °C, dež 0–200 mm).';
      return;
    }
    if (tmin > tmax) {
      msg.textContent = 'Najnižja temperatura ne more biti višja od najvišje.';
      return;
    }
    var imeEl = $('np-ime');
    var ime = imeEl ? imeEl.value.trim().slice(0, 24) : '';
    if (!shrani(krog.tarca, { tmax: tmax, tmin: tmin, dez: dez, ob: new Date().toISOString() })) {
      msg.textContent = 'Napoved za ta dan je že oddana.';
    } else {
      shraniIme(ime);
      posljiNaLestvico(krog.tarca, { tmax: tmax, tmin: tmin, dez: dez }, ime);
    }
    izrisi();
  }

  /* Napoved gre ob zaklepu tudi na worker, da jo lestvica lahko naslednji dan
     oceni sama (glej opombo na vrhu datoteke). Tiha napaka: lestvica je okras,
     ne sme podreti igre, če je worker nedosegljiv ali je krog na strežniku
     (redko, ob izpadu jutranjega teka) že zaprt. */
  function posljiNaLestvico(datum, vnos, ime) {
    try {
      var qs = new URLSearchParams({
        datum: datum, igralec: igralecId(),
        tmax: String(vnos.tmax), tmin: String(vnos.tmin), dez: String(vnos.dez), ime: ime || ''
      });
      fetch(LESTVICA_WORKER + '/napovej/vnos?' + qs.toString(), { method: 'POST' }).catch(function () {});
    } catch (e) { /* npr. URLSearchParams manjka v starem brskalniku — lestvica ni bistvena */ }
  }

  function poveziDrsnike() {
    [['np-tmax', 'np-tmax-r'], ['np-tmin', 'np-tmin-r'], ['np-dez', 'np-dez-r']].forEach(function (p) {
      var num = $(p[0]), rng = $(p[1]);
      if (!num || !rng) return;
      rng.addEventListener('input', function () { num.value = rng.value; });
      num.addEventListener('input', function () {
        var v = parseFloat(String(num.value).replace(',', '.'));
        if (isFinite(v)) rng.value = v;
      });
    });
  }

  /* ── Lestvica ───────────────────────────────────────────────────────────
     Javna, ločena od "Tvoje sezone" zgoraj: prikaže NAJBOLJŠI rezultat vsakega
     igralca v obdobju, kot ga je ocenil worker (glej opombo na vrhu datoteke).
     Neodvisna od vdelanega kroga — naloži se vedno, tudi če krog danes ni
     sestavljen. */
  var OBDOBJA = { dan: 'Danes', teden: 'Ta teden', mesec: 'Ta mesec' };

  function izrisiLestvico(obdobje) {
    var body = $('np-leaderboard-body');
    if (!body) return;
    body.innerHTML = '<p class="np-note">Nalagam …</p>';
    fetch(LESTVICA_WORKER + '/napovej/lestvica?obdobje=' + encodeURIComponent(obdobje), { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.lestvica || !d.lestvica.length) {
          body.innerHTML = '<p class="np-note">Za "' + (OBDOBJA[obdobje] || obdobje).toLowerCase() +
            '" še ni ocenjenih napovedi.</p>';
          return;
        }
        var vrstice = d.lestvica.map(function (r, i) {
          return '<tr><th>' + (i + 1) + '.</th><td>' + escHtml(r.ime) + '</td><td>' + r.skupaj + '</td></tr>';
        }).join('');
        body.innerHTML = '<table class="np-table"><tr><th></th><th>Igralec</th><th>Točke</th></tr>' +
          vrstice + '</table>';
      })
      .catch(function () {
        body.innerHTML = '<p class="np-note">Lestvice trenutno ni mogoče naložiti.</p>';
      });
  }

  function poveziLestvico() {
    var zavihki = document.querySelectorAll('#np-leaderboard .np-tab');
    for (var i = 0; i < zavihki.length; i++) {
      zavihki[i].addEventListener('click', function () {
        for (var j = 0; j < zavihki.length; j++) zavihki[j].setAttribute('aria-pressed', 'false');
        this.setAttribute('aria-pressed', 'true');
        izrisiLestvico(this.getAttribute('data-obdobje'));
      });
    }
    if (zavihki.length) izrisiLestvico('dan');
  }

  function init() {
    poveziLestvico();
    if (!krog) return;
    poveziDrsnike();
    var f = $('np-form');
    if (f) f.addEventListener('submit', oddaj);
    var imeEl = $('np-ime');
    if (imeEl) imeEl.value = beriIme();
    izrisi();
    osveziKrog().then(izrisi);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})(typeof globalThis !== 'undefined' ? globalThis : this);
