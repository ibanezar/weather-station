/* Okvir podstrani: glavni meni (isti kot na naslovnici), »Vse« na telefonu, »Meni« in tema.
   Brez te skripte ostane v HTML osem navadnih povezav. Seznam med oznakama MENI zapiše tools/okvir_build.mjs iz index.html. */
(() => {
  'use strict';
  /* MENI:START */
const MENI=[["current","Zdaj","/"],["fc","Napoved","",[["",[["MTR, naš model","/#tab-mtr",1],["Lokalna napoved","/#tab-forecast2"],["Srednja (16 dni)","/#tab-srednja"],["Dolgoročna","/#tab-dolgorocna"],["Po meri","/#tab-po-meri"]]],["Modeli",[["Modelske karte","/#tab-modelmaps"],["AI napoved","/#tab-ai"],["AI napoved WeatherNext","/weathernext/"]]]]],["mtr","MTR","/#tab-mtr"],["nevihte","Nevihte","",[["",[["Lovec na nevihte","/#tab-storm"],["Nevihtni zemljevid SLO","/#tab-stormmap"]]]]],["kraji","Kraji","",[["Vasi v dolini",[["Rečica ob Savinji","/vreme-recica-ob-savinji/"],["Mozirje","/vreme-mozirje/"],["Nazarje","/vreme-nazarje/"],["Ljubno ob Savinji","/vreme-ljubno-ob-savinji/"],["Luče","/vreme-luce/"],["Solčava","/vreme-solcava/"],["Gornji Grad","/vreme-gornji-grad/"],["Cela dolina","/vreme-zgornja-savinjska-dolina/"]]],["Kampi in turizem",[["Kamp Menina","/vreme-kamp-menina/"],["Logarska dolina","/vreme-logarska-dolina/"],["Glamping Savinja","/vreme-glamping-savinja/"],["Forest Camping Mozirje","/vreme-forest-camping-mozirje/"],["Herbal Glamping Ljubno","/vreme-herbal-glamping-ljubno/"],["Vreme za padalce","/vreme-za-padalce/"]]]]],["okolje","Okolje","",[["",[["Narava","/#tab-life"],["Vodostaj","/#tab-water"],["Oceanologija","/#tab-oceanologija"],["Kakovost zraka","/#tab-zrak"],["Agrometeo","/#tab-agro"],["Elektrika","/elektrika/"]]]]],["data","Podatki","",[["Postaja",[["Zgodovina","/#tab-history"],["Analize","/#tab-analysis"],["Klimatologija","/#tab-climate"],["Rekordi","/#tab-records"],["Dogodki","/#tab-extremes"],["Okolica","/#tab-surroundings"],["Napredno","/#tab-nerd"],["Novosti","/novosti/"]]],["Dolina in modeli",[["Padavine (dolina)","/padavine/"],["Temperatura (dolina)","/temperatura/"],["Ta teden v zgodovini","/teden/"],["Test napovedi","/test-napovedi/"],["Primerjava modelov","/primerjava-modelov/"],["Vreme nad Evropo","/sinopticna/"],["Zanimivosti","/#tab-trivia"],["Slovarček","/#tab-glossary"]]]]],["skupnost","Skupnost","",[["",[["Galerija","/#tab-gallery"],["Skupnost","/#tab-community"],["Šola","/sola/"]]]]]],
HITRI=[["Blog","/blog/","<path d=\"M12 5v16\"/><path d=\"M20.001 19A2 2 0 0022 17V5a2 2 0 00-1.999-2L16 3.002A5 5 0 0012 5a5 5 0 00-4-2H4a2 2 0 00-2 2v12a2 2 0 001.999 2H8a5 5 0 014 2 5 5 0 014-2z\"/>"],["Trendi","/trendi/","<path d=\"M16 7h6v6\"/><path d=\"m22 7-8.5 8.5-5-5L2 17\"/>"],["Arhiv","/vreme/","<path d=\"M8 2v3\"/><path d=\"M16 2v3\"/><rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\"/><path d=\"M3 9h18\"/>"],["Po mesecih","/vreme/mesec/","<path d=\"M8 2v3\"/><path d=\"M16 2v3\"/><rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\"/><path d=\"M3 9h18\"/>"],["Ta čas v dolini","/sezona/","<path d=\"M11 20a10 10 0 0010-10 25.9 25.9 0 00-1.04-7.281 1 1 0 00-1.755-.325C15.833 5.5 13 5.5 9.8 6.1A7 7 0 0011 20\"/><path d=\"M2 21a5 5 0 012.911-4.544C7.613 15.212 8.351 15.24 11 13\"/>"],["O postaji","/o-postaji.html","<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"M12 16v-4\"/><path d=\"M12 8h.01\"/>"],0,["Igra: Termika","/igra/","<path d=\"M12.8 19.6A2 2 0 1 0 14 16H2\"/><path d=\"M17.5 8a2.5 2.5 0 1 1 2 4H2\"/><path d=\"M9.8 4.4A2 2 0 1 1 11 8H2\"/>"],["Igra: Prehiti model","/napovej/","<circle cx=\"12\" cy=\"12\" r=\"10\"/><circle cx=\"12\" cy=\"12\" r=\"6\"/><circle cx=\"12\" cy=\"12\" r=\"2\"/>"],["Šola","/sola/","<path d=\"M14 21v-3a2 2 0 0 0-4 0v3\"/><path d=\"M18 4.933V21\"/><path d=\"m4 6 7.106-3.79a2 2 0 0 1 1.788 0L20 6\"/><path d=\"m6 11-3.52 2.147a1 1 0 0 0-.48.854V19a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a1 1 0 0 0-.48-.853L18 11\"/><path d=\"M6 4.933V21\"/><circle cx=\"12\" cy=\"9\" r=\"2\"/>"],1,["MeteoGobar","/gobarska-napoved/","/gobarska-napoved/logo-gobar.svg"],["Črnivec","https://crnivec.si/","/crnivec-brand/favicon.svg"],["MeteoZima","/zima/","/zima/logo-zima.svg"],["Snegofili","/snegofili/","/snegofili/brand/favicon.svg"]];
/* MENI:END */
  const $ = (s, o = document) => o.querySelector(s), $$ = (s, o = document) => [...o.querySelectorAll(s)], koren = document.documentElement;
  const tu = location.pathname.replace(/index\.html$/, ''), jeTu = h => h === tu, CH = '<svg class="tab-ch" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.75 6 7.75 9 4.75"/></svg>';
  const pov = ([ime, h, mob]) => `<a href="${h}"${jeTu(h) ? ' class="active" aria-current="page"' : mob ? ' class="tab-mob"' : ''}>${ime}</a>`;

  // ── glavni meni ──
  const ovoj = $('.tab-nav-wrap'), nav = $('#tab-nav'), kapsula = $('.tab-cap');
  if (ovoj && nav && kapsula) {
    const raz = ovoj.dataset.razdelek || (MENI.find(m => m[3] && m[3].some(s => s[1].some(p => jeTu(p[1])))) || [])[0] || '';
    nav.innerHTML = `<div class="tab-find"><svg class="ok-ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg><input type="search" id="tab-find" placeholder="Poišči, npr. vodostaj" aria-label="Poišči razdelek" autocomplete="off"></div>
      <p class="tab-none" id="tab-none" role="status" hidden>Ni zadetka. Poskusite s krajšo besedo.</p>` + MENI.map(([g, ime, h, sek]) => {
        const on = g === raz ? ' dd-active' : '';
        return !sek ? `<a class="tab-btn${on}" href="${h}">${ime}</a>` : `<div class="tab-dropdown" id="tab-dd-${g}"><div class="tab-dd-t">${ime}</div>
          <button type="button" class="tab-btn tab-dd-trigger${on}" aria-expanded="false" aria-controls="tab-dd-${g}-menu" id="tab-dd-${g}-btn">${ime}${CH}</button>
          <div class="tab-dd-menu" id="tab-dd-${g}-menu">${sek.map(([n, p]) => `<div class="tab-dd-sec">${n ? `<div class="tab-dd-group-lbl">${n}</div>` : ''}${p.map(pov).join('')}</div>`).join('')}</div></div>`;
      }).join('');
    const stara = $('#tab-vse'), vse = document.createElement('button');
    vse.type = 'button'; vse.id = 'tab-vse'; vse.className = stara.className; vse.innerHTML = stara.innerHTML; vse.setAttribute('aria-expanded', 'false'); vse.setAttribute('aria-controls', 'tab-nav'); stara.replaceWith(vse);

    const uskladi = () => {
      $$('.tab-dd-trigger', nav).forEach(b => b.setAttribute('aria-expanded', $('#' + b.getAttribute('aria-controls')).classList.contains('open')));
      vse.setAttribute('aria-expanded', nav.classList.contains('open'));
    };
    const zapri = () => { nav.classList.remove('open'); $$('.tab-dd-menu.open', nav).forEach(m => m.classList.remove('open')); uskladi(); };
    const odpri = b => { const m = $('#' + b.getAttribute('aria-controls')), je = m.classList.contains('open'); zapri(); if (!je) m.classList.add('open'); uskladi(); };
    const isci = q => {
      const n = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''), t = n(q.trim()); let vsi = 0;
      $$('.tab-dropdown', nav).forEach(d => {
        const cela = n($('.tab-dd-t', d).textContent).includes(t); let k = 0;   // »kraji« pokaže ves razdelek
        $$('.tab-dd-sec', d).forEach(s => { let m = 0; $$('a', s).forEach(x => { const da = cela || n(x.textContent).includes(t); x.hidden = !da; m += da; }); s.hidden = !m; k += m; });
        d.hidden = !k; vsi += k;
      });
      nav.classList.toggle('isce', !!t); $('#tab-none').hidden = !!vsi;
    };
    vse.addEventListener('click', () => {
      const da = !nav.classList.contains('open'); zapri(); if (!da) return;
      $('#tab-find').value = ''; isci(''); nav.classList.add('open'); nav.scrollTop = 0; uskladi();
      const sp = $('.app-bottomnav'), dno = (sp && sp.getBoundingClientRect().top) || innerHeight;   // do spodnje vrstice, da zadnji razdelek ni pod njo
      nav.style.setProperty('--vse-h', Math.max(240, dno - nav.getBoundingClientRect().top - 10) + 'px');
    });
    nav.addEventListener('click', e => { const b = e.target.closest('.tab-dd-trigger'); if (b) odpri(b); });
    $('#tab-find').addEventListener('input', e => isci(e.target.value));
    document.addEventListener('click', e => { if (!e.target.closest('.tab-dropdown,.tab-cap,.tab-nav.open')) zapri(); });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') {
        if (nav.classList.contains('open')) { zapri(); vse.focus(); return; }
        const m = $('.tab-dd-menu.open', nav); if (m) { zapri(); $('#' + m.id.replace(/-menu$/, '-btn')).focus(); }
        return;
      }
      const dd = e.target.closest && e.target.closest('.tab-dropdown');
      if (!dd || nav.classList.contains('open') || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
      const m = $('.tab-dd-menu', dd), b = $('.tab-dd-trigger', dd);
      if (!m.classList.contains('open')) { if (e.key !== 'ArrowDown' || e.target !== b) return; odpri(b); }
      const p = $$('a', m).filter(x => x.offsetParent), i = p.indexOf(document.activeElement); e.preventDefault();
      p[e.key === 'ArrowDown' ? (i + 1) % p.length : i <= 0 ? p.length - 1 : i - 1].focus();
    });
    // tabulator iz menija ga zapre, da odprt seznam ne prekriva strani
    nav.addEventListener('focusout', e => { if (!nav.classList.contains('open') && e.relatedTarget && !e.relatedTarget.closest('.tab-dropdown')) zapri(); });
  }

  // ── »Meni« ob logotipu ──
  const hm = $('.ok-meni'), hs = hm && $('.ok-meni-s', hm);
  if (hs) {
    hs.innerHTML = HITRI.map(p => typeof p === 'number' ? `<span class="ok-meni-l${p ? ' ok-mob' : ''}"></span>` :
      `<a href="${p[1]}"${jeTu(p[1]) ? ' aria-current="page"' : ''}${p[2][0] === '/' ? ` class="ok-mob"><img src="${p[2]}" alt="" width="20" height="20">` : `><svg class="ok-ic" viewBox="0 0 24 24" aria-hidden="true">${p[2]}</svg>`}${p[0]}</a>`).join('');
    document.addEventListener('click', e => { if (hm.open && !hm.contains(e.target)) hm.open = false; });
    hm.addEventListener('keydown', e => { if (e.key === 'Escape' && hm.open) { hm.open = false; $('summary', hm).focus(); } });
  }

  // ── tema: ista izbira kot na naslovnici (wx-theme); stran, ki riše na platno, posluša dogodek »ok-tema« ──
  const g = $('#theme-btn');
  if (g) g.addEventListener('click', () => {
    const t = koren.dataset.theme === 'dark' ? 'light' : 'dark'; koren.dataset.theme = t;
    try { localStorage.setItem('wx-theme', t); } catch (e) { /* zasebni način */ }
    document.dispatchEvent(new CustomEvent('ok-tema', { detail: t }));
  });
  addEventListener('storage', e => { if (e.key === 'wx-theme' && e.newValue) koren.dataset.theme = e.newValue; });
  if (window.okNebo) setInterval(() => { if (!document.hidden) window.okNebo(); }, 6e5);
})();
