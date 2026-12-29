---
name: naslovnica-css-performanca
description: Hitrost naslovnice: kritični CSS (critical_css.mjs), odloženi GTM, Inter podmnožica, CLS, INP, lenii paket app-lazy, preprost/napredni pogled. Uporabi pri spremembah index.html, style.css, app.js, ki vplivajo na prvi izris.
---

# naslovnica-css-performanca

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Kritični CSS in odloženi GTM na naslovni strani (6. 10. 2026)

PageSpeed (mobile) je za `/` javil 1,9 s zadržanega prvega izrisa (`style.min.css` 45 KiB +
`fonts.css`) in 5,2 s dela glavne niti, od tega 290 KiB GTM/gtag. Zato:

- **Kritični CSS je izpeljan, ne ročen.** `tools/critical_css.mjs` (Playwright) naloži stran v 12
  stanjih (telefon/namizje × tema × nov/napredni/preprosti pogled) in v `index.html` med
  `CRITICAL-CSS:START/END` zapiše pravila za prvih ~1,5 zaslonov + `@font-face` iz
  `fonts/fonts.css`. Celoten `style.min.css` se naloži brez blokiranja (`rel=preload` + `onload`,
  `<noscript>` rezerva). Osvežuje ga `minify-assets.yml` (`continue-on-error`); zastarel blok
  povzroči kvečjemu kratek drugačen izris, ne zlomljene strani. `node tools/critical_css.mjs`
  poženi tudi ročno, če spremeniš zgornji del strani.
- **Element brez postavitve šteje, če ga skriva LASTNO pravilo** (`display:none`, `[hidden]`) in
  je starš viden — brez tega pravilo, ki skriva pasico, manjka in se pasica pred celotnim CSS
  pokaže neoblikovana (prva različica: 10–24 % slikovnih pik drugačnih, zdaj < 0,3 %).
  Preverjeno z zakasnjenim `style.min.css`.
- **GTM in gtag.js se naložita ob prvi interakciji ali 5 s po `load`** (`GA_DELAY_MS` v `<head>`).
  Kdor odide prej brez interakcije, v GA ni zabeležen. Samo `index.html`; ostale strani
  (generatorji) imajo še vedno običajen snippet.
- **Inter ima slovensko podmnožico** (`fonts/Inter-sl-normal-400.woff2`, 5,5 KiB, samo
  Č č Š š Ž ž Ć ć Đ đ; `tools/build_inter_sl_subset.py`, enkratno, izhod je commitan). Preloadana je
  ona, ne polni `latin-ext` (133 KiB). V `fonts/fonts.css` je deklarirana **za** vsakim
  `latin-ext` obrazom Inter (5 uteži) — pri istem fontu ima prednost kasneje deklariran obraz
  za znake v svojem `unicode-range`; polni `latin-ext` ostane kot rezerva in se naloži le, če
  stran rabi znak zunaj podmnožice (preverjeno: na naslovni se ne naloži). Če v podmnožico
  dodaš znake, popravi `UNICODES` v skripti IN `unicode-range` v `fonts.css`. Lab FCP (lokalni
  Lighthouse) se zaradi tega ni premaknil (2,56 s s preloadi in brez; brez preloadov 2,85 s) —
  merilo je PageSpeed na živi strani.

### Zavihki se na širokem zaslonu ne lomijo (CLS na namizju, 5. 11. 2026)

**Od 29. 12. 2026 je meni v glavi** (absolutna lega, brez lastne vrstice; glej »Glavni meni v glavi« v skillu `naslovnica-podoba`), zato pravilo `flex-wrap:nowrap` pri 75em ne obstaja več. Nauk o rezervni pisavi in merjenju velja naprej.

Živa stran je imela na namizju (1280 px) CLS 0,16–0,21 (v avditu 0,11–0,40): ob ~2,1 s je `.tab-nav-wrap` skočil z 84 na 49 px in potisnil vse pod seboj (`ticker-wrap`, hero) za 34 px navzgor. Vzrok: z rezervno pisavo (`Inter Fallback`) so bili gumbi vseh 11 zavihkov skupaj ~2 px preširoki, zadnji se je zalomil v drugo vrstico; po prihodu Interja in polnega CSS je vse stalo v eno. Popravek: `@media(min-width:75em){.tab-nav{flex-wrap:nowrap}}` (`style.css`, tudi v kritičnem CSS). Presežek pade v odmik ovoja (.5rem). Enota je `em`, ne `px`: pri večji privzeti pisavi brskalnika se meja premakne skupaj z gumbi. Pod 1200 px zavihki še vedno prehajajo v drugo vrstico (končno stanje je tam 2 vrstici, ni skoka). CLS na namizju: 0,158 → 0,005.

- **Merjenje namiznega CLS je mogoče samo s stisnjenimi odgovori**: `python3 -m http.server` brez gzip/brotli ne reproducira premika (HTML se naloži prepozno, polni CSS in pisave so že tu). Uporabi strežnik z gzipom/brotlijem ali živo stran (Playwright, CDP omejitev 200 kB/s, 150 ms, CPU 4×, `PerformanceObserver('layout-shift')` z `sources`).
- **Nov zavihek ali daljša oznaka** lahko na ≥ 1200 px preseže vrstico (`flex-wrap:nowrap` tam ne lomi): preveri `scrollWidth` proti `clientWidth` na `.tab-nav` pri 1200 px; če je zavihkov preveč, jih je treba prestaviti v spustni meni, ne vrniti prelom.

### Čuvaj videza žive strani (`visual-watch.yml`, 5. 11. 2026) in `display:contents` v kritičnem CSS

Smoke test pove, da stran obstaja, varuh svežine, da so podatki sveži; **videza ni gledal nihče** in je CLS 0,16–0,21 na namizju (zavihki, glej zgoraj) visel teden dni. `tools/visual_watch.mjs` meri na ŽIVI strani (Playwright, CDP 200 kB/s + 150 ms + CPU 4×): CLS na 390 in 1280 px (**mediana treh tekov**, meja 0,10), vodoravni razliv pri 360 px na šestih ključnih straneh in axe (serious/critical) na `.hero-b` v obeh temah. Ob preseženi meji workflow odpre issue `visual-fail` (osveži opis, brez komentarja ob vsakem teku), ko je spet v redu, ga zapre. Teče po vsaki objavi Pages in dnevno ob 08:50 UTC. Odločitveno logiko (mediana, meje) preverja `tools/test_visual_watch.mjs` (v `parity.yml`).

- **Prvi zagon je takoj našel drugo napako: CLS 0,172 na telefonu.** Vzrok je `critical_css.mjs`: `.hero-b .hero-left{display:contents}` nima škatle (`getClientRects()` je prazen), zato ga je generator štel za neprikazanega in pravilo je manjkalo v kritičnem CSS. Do prihoda celotnega CSS je bila glavna ploščica flex (159 px), potem mreža z `grid-area` (180 px); čip »od včeraj« je skočil 38 px, vse pod njim tudi. Zdaj `visible()` šteje `display:contents` element za viden, če je viden njegov prvi otrok (**pravilo velja za vsak nov `display:contents` element nad pregibom**). CLS na telefonu: 0,172 → 0,011–0,040. Test: `test_hero_ploscice.py` zahteva obe pravili tudi v kritičnem CSS.
- **Odzivnost (INP, 5. 11. 2026)**: četrta meritev v čuvaju. Štirje dotiki pod CPU 4× (`INP_STEPS`: »Pokaži podrobnosti«, zavihka MTR in Zdaj, spet podrobnosti), najdaljši dotik (`worstInteraction()`: dogodki z istim `interactionId` so en dotik), mediana treh tekov. **Prvi izmerek: telefon 352–528 ms, namizje 568–640 ms; zavihek MTR je najpočasnejši (~560 ms)**, kar je po CWV »slabo« (> 500 ms), čeprav je pod 4× omejitvijo (srednji telefon). Meja issue-ja `INP_MAX` = 800 ms je zato **varovalka pred poslabšanjem, ne cilj**; nad `INP_POOR` = 500 ms poročilo samo opozori. Zmanjšanje (npr. odlog dela ob preklopu zavihka) je ločena naloga: najprej profil `switchTab()`. Ob izboljšavi spusti `INP_MAX`. **Profil (19. 11. 2026, Playwright, CPU 4×):** klik na MTR je ~270 ms (telefon) oz. ~390 ms (namizje), od tega skripta le ~80 ms (`renderMtrCard` ~77 ms) in ~90 ms spodnje meje; ostalo je risanje (slog, postavitev ~11 000 px dolgega zavihka), ne `switchTab()`. Zato odlog JS dela ne pomaga; pomaga `content-visibility:auto` na blokih pod hero kartico (konec `style.css`, »Zavihek MTR«): telefon ~270 → ~150 ms, namizje ~390 → ~220–280 ms (hrupno); CLS in velikosti grafov pri pomikanju nespremenjeni. Živega INP ni bilo mogoče primerjati (peskovnik): po deployu preveri `visual-watch`; če je napaka (grafi, skoki pri pomikanju), pravilo odstrani. Nov blok na zavihku MTR pod herom: dodaj ga v isti selektor.
- **Premik ob pasici, nočni kameri in ikonah v nogi (28. 12. 2026; z rezervacijo 0,045–0,096 → 0,000 lokalno):** (1) prostor za pasico opozoril (40 px) se rezervira pred prvim izrisom (`html.pasica`, skripta v `<head>`): ponovni obisk iz `wx-pasica` (1 h), prvi obisk iz `data-pasica` na `<html>`, ki ga urno vpiše `inject_current_weather.py` (pragovi = `checkAlerts()`, `test_parity.pasica_rezervacija`); sprosti se šele, ko odgovorita postaja in ARSO. Napačen namig da en premik (~0,045), kot prej. (2) `HodSonca.kamera()` skrije kamero ponoči pred izrisom (meji iz `cam/cam.js`). (3) Noga ima `content-visibility:auto`: Chrome je lego SVG ikon v njej ob prihodu celotnega CSS štel kot skok čez ves zaslon in s tem povečal vsak majhen premik v isti sličici (`overflow:visible` na SVG ni pomagal). (4) Pravila pasice morajo biti v kritičnem CSS (`critical_css.mjs` vstavi vzorčno pasico): če pride pred celotnim CSS, je sicer visoka 61 px. **Lokalno meri z zakasnjenim `style.min.css` (~2 s)**, sicer točk 3 in 4 ne vidiš in dobiš lažnih 0,000. Za iskanje virov je sled `LayoutShift` (`frame_max_distance`, `impacted_nodes`) boljša od `sources`.
- Čuvaj je namerno **samo živa stran** (lokalni strežnik brez stiskanja ne reproducira premikov). Meja 0,10 je Core Web Vitals »dobro«; ob dežju in prihodu radarja (nowcast nad hero kartico, Filipova odločitev) lahko telefon preseže mejo za en dan: to je vsebina, ne napaka v kodi, in se issue zapre sam.

### Delo glavne niti in prvi izris naslovne strani (6. 10. 2026, drugi krog)

Profil (Chromium, CPU 4× počasnejši, brez omrežja): skript je bil < 1 s od ~11 s dela glavne niti — ostalo
je bilo **risanje**, ne JS. Zato:

- **Okrasna platna (hero, mreža, pokrajina, zvezdno nebo) stečejo šele 1,5 s po `load`** (`_decoReady`),
  stojijo, kadar platna ni na zaslonu (`IntersectionObserver`, `_watchVisible`) ali ob
  `prefers-reduced-motion`, in jih časovnik (`_scheduleFrame`) vleče na 15–25 sl./s (zvezdno nebo) oz.
  20 sl./s (hero, pokrajina) na dotik. Prej je bil »preskoči 2 od 3 sličic« še vedno `requestAnimationFrame`
  ob vsakem vsync-u: brskalnik je 60× na sekundo opravil poln cikel sličice (Commit 5,2 s → 0,7 s).
  Polnozaslonsko zvezdno nebo teče ponoči — PageSpeed je merili ob 21:10, zato je bil »Other« 18,5 s.
- **Velikost platna pokrajine se bere ob spremembi** (`ResizeObserver`, `_artDirty`), ne v vsaki sličici
  (`getBoundingClientRect` v zanki = prisiljena postavitev vsako sličico).
- **`init()` steče po prvem izrisu** (dvojni rAF/`setTimeout` na dnu `app.js`) — prej je takoj po
  razčlenitvi zasedel glavno nit in je prvi izris čakal nanj. Uvoz `history.json` je po prvem valu
  (`_whenIdle`), `_insStore()` pomni razčlenjeno shrambo (25 klicev je vsakič razčlenilo ~0,5 MB JSON).
- **Piškotna pasica je na vrhu `<body>`** in jo pokaže razred `cookie-need` na `<html>` (skripta v `<head>`).
  Ob prvem obisku je ona LCP element (največji besedilni blok); na dnu strani se je izrisala šele po razčlenitvi
  vsega HTML. Odstavek uporablja sistemsko pisavo.
- **`.countdown-fill` animira `transform`, ne `width`** (prehod širine je ob vsakem popravku, 1/s, v vsaki
  sličici sprožil postavitev, za zmeraj). `.skel-shimmer` ima 3 ponovitve, ne neskončno (ob nedosegljivem viru bi
  prerisoval background-position v nedogled). CSS zvezd je na telefonu 16, na namizju 30 (prej 55).
- **Dve funkciji `beaufort()`** sta se prekrili (druga vrača `{bf,name}`): kartica vetra je pisala
  »Beaufort: undefined«. Druga se zdaj imenuje `beaufortGust()`.
- Lightning WebSocket ima eksponentni zamik (10 s → 5 min), en časovnik naenkrat.
- Inter ima podmnožico tudi za **kurzivo** (`Inter-sl-italic-400.woff2`, 2,7 KiB; `latin-ext` kurziva je 60 KiB).
- **Lighthouse na lokalnem strežniku ni merilo za LCP**: Lantern v simulacijo vključi vse, kar se je v
  opazovanem sledu končalo pred LCP, na localhostu torej tudi 290 KiB JS (LCP 4–6 s ob FCP 2,1 s). Za LCP
  poglej PageSpeed na živi strani ali opazovane čase pod CDP omejitvijo omrežja (`Network.emulateNetworkConditions`).

### Layout shift, prazne zahteve in leni paket kode (7. 10. 2026, tretji krog)

Pravi CLS smo prvič izmerili s **pravimi podatki pod omejitvijo omrežja** (Playwright, CDP `Network.emulateNetworkConditions`
+ `Emulation.setCPUThrottlingRate`, `PerformanceObserver('layout-shift')` s `previousRect`/`currentRect`): 0,78 (nov obiskovalec) in 0,26
(napredni pogled) → 0,02 / 0,03. Vzroki in popravki:

- **Ponudba pogleda (`#mode-intro`) je bila v kritičnem CSS brez pravila, ki jo pokaže**: `critical_css.mjs` je iskal
  elemente z `[hidden]`, JS pa `hidden` po nalaganju odstrani, zato pravilo `html[data-mode-intro="1"] .mode-intro[hidden]` ni našlo
  elementa in je manjkalo. Celoten CSS jo je pokazal šele ob prihodu (~4,6 s v počasnem omrežju) in potisnil vso stran za ~390 px.
  Generator zdaj pri preizkusu ujemanja odstrani `[hidden]`. **Preizkus kritičnega CSS z zakasnjenim `style.min.css` ne zadošča, če
  JS v tem času že spremeni stanje** — merjenje je treba ponoviti z omejenim omrežjem.
- **Rezervna pisava `Inter Fallback`** (`fonts/fonts.css`: `local('Arial')` + `size-adjust 107,06 %`, `ascent-override 90,49 %`,
  `descent-override 22,56 %`) je v `font-family` za Inter v `style.css` (31 mest + Space Grotesk). Ob zamenjavi pisave se besedilo ne
  preoblikuje več.
- **Vrstica stanja (`.status`)** ima od prvega izrisa širine končnih besedil (`min-width` v `ch` na `#status-text`, `#updated`,
  `#local-time`, monospace): sicer se je ob prihodu podatkov prelomila drugače in vse pod njo se je premaknilo za ~22 px.
  `_syncAlertBarHeight()` ob **pravem** opozorilu še vedno premakne stran (za višino pasice) — to je vsebina, ne napaka.
- **`/google-weather-alerts` in `/ai-brief` vrneta 200** z `error:"no_key"` (prej 503): manjkajoči ključ je nastavitev, ne izpad;
  odjemalec bere `error` v telesu, 503 pa je ob vsakem nalaganju pustil napako v konzoli (Best Practices 93). Ko ključe nastaviš,
  ni treba spremeniti nič.
- **Open-Meteo arhiv/zgodovinska napoved/ansambel** gredo skozi ovoj `fetch()` v `app.js` (vrh datoteke): predpomnilnik 6 h v
  `localStorage` (odgovori < 150 kB, skupaj ≤ 500 kB, najstarejši odpadejo — `wx-history-v1` si deli ~5 MB in ga ne sme izpodriniti),
  enaki klici si delijo odgovor, vzporedno največ 2, ob 429 en ponovni poskus. Pred tem je stran ob enem nalaganju poslala do 9 zahtev
  na `archive-api` in dobivala 429. Test: `tools/test_om_fetch.mjs` (v `parity.yml`).
- **`<td>` brez glave** v tabeli »toplotna karta po letih« (`twh-grid`): leto je zdaj `<th scope="row">`, stolpci `scope="col"`.
- **Leni paket kode** (`app-lazy.min.js`, ~73 kB): `tools/minify_assets.mjs` razreže `app.js` pri vrstici `// @@LAZY-PACK` (od tam do
  konca datoteke je trenutno razdelek »METEO NERD« z glosarjem, skupnostjo, nevihtno karto, srednjeročno/dolgoročno napovedjo).
  Paket se naloži ob prvem klicu katere od njegovih funkcij ali po ~20 s mirovanja; v `app.min.js` stojijo **nadomestki** z istimi
  imeni (`_lazyStubs`, prvi stavek bundla), ki ob klicu naložijo paket in pokličejo pravo funkcijo (vrnejo obljubo). Build z `acorn`
  preveri: (1) v paketu so samo deklaracije; (2) jedro in `index.html` (inline `onclick`, vgrajene skripte, `ime(` v nizih) uporabljajo
  iz paketa samo **funkcije** — za spremenljivko build pade z jasnim sporočilom. **Nova koda za konec `app.js` gre torej v paket**
  (ne sme imeti stavkov, ki se izvedejo ob nalaganju); če jo mora poklicati jedro, mora biti funkcija. Nerazrezan `app.js` (razvoj,
  testi, profiliranje) deluje brez paketa. Izbrani razdelek je en sam, ker je statična analiza pokazala, da je preostala koda prepletena
  (switchTab, applyObs, refresh* kličejo funkcije vseh razdelkov) — nadaljnji paketi zahtevajo ročen pregled klicnih mest.
- **Source map** (`valid-source-maps`) NI narejen: mapa je ~1,5 MB in bi pri vsakem buildu napihnila git zgodovino; opozorilo je
  neocenjeno v PageSpeedu.

## Preprost ⇄ napredni pogled domače strani

Domača stran ima dve različici, med katerima obiskovalec preklaplja z gumbom
**Prikaz** na vrhu (in s ponudbo na dnu strani):

- **preprosto** — samo trenutno vreme, dnevni povzetek, obeti, radar in
  7-dnevna napoved, večja pisava, brez zavihkov;
- **napredno** — vse, kot doslej.

Kako je narejeno:

- Izbira se hrani v `localStorage` pod `wx-mode`, postavi jo inline skripta v
  `<head>` (kot tema), tako da ob nalaganju ni preskoka. Deljive povezave:
  `?pogled=preprosto` / `?pogled=napredno`.
- **Privzeto je napredno** — brez izbire, brez JS in za pajke se torej ne
  skrije nič. Tega ne obračaj: preprosti pogled skriva večino vsebine in bi
  kot privzetek stran osiromašil tudi za iskalnike.
- Skrivanje je v `style.css` (razdelek »PREPROST ⇄ NAPREDNI POGLED«) po načelu
  **allowlist**: v `#tab-current` ostane vidno samo tisto, kar ima razred
  `simple-keep`. **Nova kartica na domači strani je torej v preprostem pogledu
  samodejno skrita** — če sodi med bistvene, ji dopiši `simple-keep`.
- V `app.js` je logika pri `setWxMode()` / `chooseWxMode()`. Delo, ki polni
  skrite kartice ali drži odprto povezavo (strele, pelod, vremenska umetnost,
  kamere, normale …), je v `init()` ovito v `runAdvancedOnly()` — v vrsto gre
  in se izvede šele ob preklopu na napredni pogled. Novo tako delo dodajaj
  enako.

### Naslovnica: nad pregibom samo bistvo (1. 11. 2026)

Zavihek »Zdaj« je imel ~37 kartic. Zdaj je nad pregibom: hero, obeti, »Zakaj je danes takšno vreme«, dnevni povzetek, Dolina zdaj, radar, kamere in MTR (graf z 14 dnevi + 3 dnevi napovedi). Vse ostalo je v `#more-wrap` pod gumbom **»Pokaži podrobnosti«** (`initMoreToggle()` v `app.js`, izbira v `localStorage` `wx-more-open`).

- **Ovoj je zložen z višino 0 + `overflow:hidden` + `visibility:hidden` + `inert`, NE z `display:none` ali `<details>`**: grafi tako še merijo širino, IntersectionObserver pa jih ne šteje za vidne. Elementi in id-ji ostanejo v DOM-u (JS, pajki). Brez prehoda višine (CLS). Ob odprtju se sproži `resize`.
- **Nova kartica na naslovnici gre privzeto v `#more-wrap`**; nad pregib sodi samo, če je odgovor na »kakšno je vreme zdaj in kaj sledi«. Preprosti pogled ostane allowlist (`simple-keep`); ovoj nima `simple-keep`, torej je v njem skrit sam.
- Kakovost zraka + Agrometeo in Pelod na naslovnici sta `hidden` (podvojeno z zavihkoma Okolje); elementi so ostali, ker jih polni JS.
- Dolinski dvoboj je od istega dne zložen del kartice »Dolina zdaj«. Nič ni združeno v nove kartice (grafi 24 h, sonce/luna …): to je nadaljnji korak, ki zahteva spremembe v `app.js`.
- Po spremembi zgornjega dela strani: `npm run minify && node tools/critical_css.mjs` in commitaj `index.html`.

### Ponudba izbire pogleda se pokaže pred prvim izrisom (CLS, 1. 10. 2026)

`#mode-intro` je prej odkril `initModeUI()` v `app.js` po nalaganju — nov obiskovalec
(ravno tisti, ki ga meri Google) je dobil skok strani za ~380 px, CLS na telefonu 0,285
(»slabo«). Zdaj inline skripta v `<head>` (ista kot za `wx-mode`) postavi
`data-mode-intro="1"`, CSS pa ponudbo pokaže že ob prvem izrisu; `hideModeIntro()`
oznako pobriše. CLS na telefonu: 0,06. **Nov element nad vsebino, ki ga odkrije JS, naj
dobi isto obravnavo** (odločitev v `<head>` ali rezerviran prostor), ne `hidden=false` po
nalaganju.

## Preizkus lokalne kode proti živi strani (28. 12. 2026)

Kadar Playwright odpre `https://meteorec.si/` z lokalnim `index.html`, mora lokalno streči **vse** datoteke z `?v=` (`app.min.js`, `app-lazy.min.js`, `style.min.css`, `razgled.webp`). Sicer brskalnik novo oznako zahteva pred objavo in rob Cloudflara pod njo za leto dni shrani staro datoteko. Rešitev je `PREDPOMNILNIK` v `tools/minify_assets.mjs` (nova oznaka). Po objavi primerjaj sha256 žive datoteke z datoteko v `main`.

## Fotografije na podstraneh: velikost in GPS (22. 12. 2026)

- **Ročno dodana fotografija gre skozi `python3 tools/shrink_photos.py`** (`--check` samo preveri): `img/blog` do 1600 px brez metapodatkov, drugje odstrani samo GPS. Fotografije s telefona nosijo koordinate; pet jih je bilo javno objavljenih (odstranjeno 22. 12. 2026, v git zgodovini ostanejo). V CI ni.
- **Slika nad pregibom ne sme imeti `loading="lazy"`**: dobi `fetchpriority="high"` in manjšo različico za telefon (`srcset`; pri ozadju v CSS dva `preload` z `media`, kot na `/snegofili/`).
- Laboratorij (390 px, 200 kB/s, CPU 4×): večina podstrani ima LCP ~1,1 s. Odprto: `/snegofili/` LCP ~3,4 s (štiri datoteke CSS) in premik ob zamenjavi pisave Space Grotesk pri naslovih člankov (članek 0822: CLS 0,18; nima rezervne pisave z enakimi merami, kot jo ima Inter).
