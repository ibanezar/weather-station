---
name: crnivec
description: Črnivec in Lipa (crnivec.si, DRSI postaja, vozišče/poledica, igra Čez Črnivec, push opozorila, zapore NAP). Uporabi pri delu na crnivec*, generate_crnivec_*, crnivec_zones.py, crnivec-site/, crnivec-igra/.
---

# crnivec

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Črnivec (`/crnivec/`) — izmerjeno s postaje DRSI, vozišče je ocena

Humorna stran »Kako je čez Črnivec?« ima od 25. 9. 2026 pod statusom seznam
**»Čez Črnivec zdaj«** (temperatura, vozišče, sneg, megla, veter —
`check_rows()` v `tools/generate_crnivec_page.py`).

- **Na prelazu je prava vremenska postaja DRSI** (Direkcija RS za
  infrastrukturo, postaja 201; 262 je Gornji Grad). Meri na 10 minut:
  temperatura, vlaga, rosišče, veter, sunki in dnevne padavine. **Temperature
  cestišča ne objavlja.** Vir je seznam, ki ga bere javna stran ceste.si/vreme.
  Ta ni dokumentiran API, zato ga `worker.js` `/crnivec-drsi` bere z robnim
  predpomnilnikom 5 minut (`cf.cacheTtl`), tako da DRSI dobi največ en klic
  na 5 minut ne glede na obisk. Navedba vira (DRSI) je obvezna.
- **Meritev je stara največ 40 minut** (`DRSI_MAX_AGE_MIN`), sicer vrstica
  pade na model ali reče »ni meritve«. Megla in veter **nimata modelske
  rezerve**: model je za Rečico na dnu doline, megla ali veter tam pa nista
  megla ali veter na 902 m.
- **Vozišče je vedno ocena**: `black_ice_category()` iz `winter_engine.py`
  (ista formula kot na `/zima/`, uvožena), z izmerjenimi vhodi, kjer so, in
  padavine zadnjih treh ur (`weather["now"]` iz `compute_pass_weather`).
- **Indeks poganja izmerjena temperatura** (od 25. 9. 2026), kadar je
  meritev sveža. Prej je šel iz modela za Rečico z gradientom in je lahko
  kazal »Cesta je suha«, ko je bilo na prelazu že pod ničlo. Sneg ostaja iz
  modela, ker ga DRSI ne meri. Na vseh **štirih** mestih velja isto pravilo:
  - `with_measurement()` + `fetch_drsi_crnivec()` v `tools/crnivec_zones.py`
    (stran, OG kartica in tema zgodbe `CRNIVEC`);
  - `uporabiStanje()` v JS strani;
  - `_drsiCrnivec()` v znački `/crnivec/znacka.svg` v `worker.js`.

  Kjer je temperatura izmerjena, je tako tudi označena (kartica, »Posodobljeno«,
  OG slika, zgodba). Kadar je kakšna druga vrstica »nevarno«, indeks pa
  zelen/rumen, se izpiše `check_warn_text()`.
- **Megla in mokra cesta v naslovu in merilniku** (8. 10. 2026; kamera je kazala gosto
  meglo in mokro cesto, stran pa »Cesta je suha«): `pick_zone()` da ob vlagi na prelazu
  ≥ 97 % (`FOG_RH_STOP`, izmerjena, kot vrstica Megla) in > 5 °C cono **tak-tak** namesto
  »suho k popr« -- kopije: `pickZoneLive()` na strani, `badge` v `/crnivec/znacka.svg`
  (`worker.js`). Naslov, opis in vrstica indeksa gredo prek `status_for()` ↔ `stanjeNaslov()`:
  megla > mokro vozišče (`measured_wet()`: dež zadnje ure ALI danes padlo in rosišče ≤ 1,5 °C
  pod temperaturo) > besedilo cone. Vidljivosti nihče ne meri, megla je sklep iz vlage.
  Pri ledu in snegu (verige, spolzko) ostane, kot je. **Kamero (`CAM_URL`) vedno poglej**,
  preden razglasiš stanje ceste za pravilno.
- **»Naslednjih 6 ur«** (`forecast_hours()`/`forecast_sentence()`, dodano
  25. 9. 2026) pod statusom kaže ure +1, +3 in +6: temperaturo, padavine in
  oceno vozišča. Vhodi so `next_hours` iz `compute_pass_weather`. Razlika
  meritev−model se prenese v napoved in **linearno izzveni v 6 urah**
  (`NEXT_BIAS_HOURS`), sicer bi temperatura med »zdaj« in »čez uro« skočila.
  Stavek primerja temperaturo + vozišče zdaj z **najhujšo** uro (prvo, ki
  doseže najvišjo raven), ne s prvo slabšo — sicer bi omenil »4 °C ob 14:00«
  in zamolčal sneg ob 18:00. Megle in vetra napoved nima (model je za dno
  doline). Statični izris je iz jutranjega teka, JS ga ob živi napovedi
  prepiše.
- **Model prelaza je umerjen z meritvami DRSI** (`compute_pass_calibration`
  v `winter_engine.py`, od 25. 9. 2026). Preračun iz doline z gradientom ne
  vidi nočne inverzije: primerjava z meritvami je pokazala, da je ponoči
  ~3 °C prehladen, podnevi ~1,5 °C pretopel in je v treh od štirih
  septembrskih noči napovedal »visoko« nevarnost poledice pri 5–6 °C na
  prelazu. Vsak dan se iz zadnjih 10 dni (zgodovina DRSI + Open-Meteo
  `past_days`) izračuna povprečno odstopanje po uri dneva. Zunaj učnega
  obdobja je napaka padla z 2,1 na 1,0 °C, ponoči z 2,8 na 1,1 °C. Popravek
  velja za `next_hours`, `temp_cal_c` in poledico v `special`, **ne pa za
  indeks** (ta ima meritev) in ne za `/zima/`. Ob napaki je `calib` `None` in
  stran to v opombi pove. Profil prostega ozračja (925/850 hPa) sem preizkusil
  in je enako slab v nasprotno smer (~3 °C pretopel), zato ga ne uvajaj kot
  »izboljšavo«.
- **»Na poti v službo in domov«** (`commute_windows()`, 25. 9. 2026): termina
  6:00–8:00 in 14:00–16:00 za danes in 3 dni (`COMMUTE_HOURS`/`COMMUTE_DAYS`
  v `winter_engine.py`, vhodi `commute_hours` po istem vzorcu kot
  `next_hours`, z umeritvijo DRSI). Termin je povzetek svojih ur: najslabša
  raven, najnižja temperatura, najslabše vozišče in padavine v terminu (prva
  ura termina nosi padavine iz ure pred njim, zato se ne šteje). Pretečen
  termin danes je »že mimo«. JS kopija `izrisiVoznje()`/`povzemiOkno()` teče
  na istem živem klicu Open-Meteo (`forecast_days=4`). Posamezna ura je v
  obeh jezikih ena funkcija (`eval_hour()`/`oceniUro()`) za ta pas in za
  »Naslednjih 6 ur«.
- **»Vreme na Črnivcu za 7 dni«** (`week_html()`, 25. 9. 2026, ključna beseda
  »vreme črnivec 7 dni«): `compute_pass_daily()` v `winter_engine.py` (izhod
  `weather["daily"]`) -- najnižja/najvišja temperatura na 902 m z isto
  umeritvijo DRSI po uri dneva, padavine, najvišja verjetnost, nov sneg
  (`snow_fraction`) in najslabša poledica (`black_ice_category_for_hour`).
  Dan 0 je samo preostanek današnjega dne. **Samo strežniški izris**, brez JS
  kopije (dnevni povzetek se čez dan malo spremeni). Na telefonu je tabela
  preurejena v vrstice z oznako nad vrednostjo (CSS, `data-l`).
- **»Posebne razmere · 48 ur«** (`special_items()`): sneg po dnevih, začetek,
  meja sneženja in verjetnost padavin, poledica (`compute_black_ice_for_location`
  z umeritvijo) in megla (regionalni `data["fog"]`: prelaz nad, na robu ±100 m
  ali pod oceno zgornje meje jutranje megle). Samo strežniški izris iz
  jutranjega teka, čas izračuna je izpisan. Brez posebnosti je ena vrstica.
- **»Črnivec proti dolini«** (`valley_compare()`, 25. 9. 2026): meritev DRSI
  na prelazu proti meritvi DRSI v Gornjem Gradu, obe iz `/crnivec-drsi`.
  Višini postaj (903 m in 428 m) sta iz DEM, v `DRSI_ELEV_M` v
  `crnivec_zones.py`. Razlika se primerja s pričakovano za 475 m (−3,1 °C,
  ±1,5 °C): inverzija, manjša razlika, običajna ali večja. Obe meritvi morata
  biti sveži (40 min) in narejeni v razmiku največ 30 minut, sicer se kartica
  skrije. **Primerjava prelaza s preračunanim modelom je prepovedana**: to bi
  bila konstanta gradienta (−3,5 °C vsak dan), ne podatek.
- **»V zadnjih 60 minutah«** (25. 9. 2026): sprememba temperature, vlage,
  vetra in padavine v zadnji uri. Izračuna jo `_drsiTrend()` v `worker.js` iz
  zgodovine postaje DRSI (`vremenski_podatki`, 10-minutni zapisi) in jo doda
  v odgovor `/crnivec-drsi` kot `trend`. Konca okna sta zaokrožena na 5
  minut, da je URL stabilen in ga `cacheTtl` ujame. Padavine upoštevajo
  polnočno ponastavitev `dailyRainMm`. Besedilo izriše samo JS
  (`izrisiTrend()`), statične različice ni, ker bi bila vedno stara.
- **»Zime na Črnivcu«** (`arso_section_html()`, 25. 9. 2026): meritve
  padavinske postaje **ARSO Črnivec** (id 3391, 848 m, od 2021) po sezonah
  (1. 7.–30. 6.): največja snežna odeja z datumom, dni z odejo, dni sneženja
  in skupni novi sneg. Vir je arhiv `meteo.arso.gov.si/webmet/archive/data.xml`
  (`group=dailyData0`, spremenljivke 85/88/89; ključi točk so minute od
  1. 1. 1800). Enkrat na dan se ves arhiv prenese v `data/crnivec-arso.json`
  (predpomnilnik, v `git add` koraku `zima-forecast.yml`). **Arhiv zaostaja
  3–4 tedne**, zato ni vir za trenutno stanje ali indeks, samo za zgodovino.
  Padavine so v predpomnilniku za poznejše umerjanje snežnega modela.
- **»Črnivec pravi …«** (`CRNIVEC_SAYS`, 25. 9. 2026): stavek prelaza v
  prvi osebi v oblačku pod opisom statusa. Vezan je na stanje: cona indeksa
  ali »megla«, kadar je megla verjetna in je cona suho/okoli ničle. Izbere se
  s FNV-1a nad `datum|stanje` (ASCII), ne s sha256, ker mora JS
  (`izberiRek()`) sinhrono dati isti indeks. To je ločeno od »Meteorec
  nasveta« (`QUOTES`), ki so šale, neodvisne od vremena.
- **Hierarhija strani je »odločitev v 5 sekundah«** (26. 9. 2026): na telefonu
  morajo biti status, gumba **Kamera v živo** in **Uradno stanje ceste**
  (`PROMET_URL`, promet.si) in začetek seznama »zdaj« v prvem zaslonu — zato
  je na telefonu glava brez maskote (gora je že v logotipu tik nad njo; dve
  gori sta delovali zmedeno), h1 pa čez vso širino. Meteorec je
  vreme, prevoznost/zapore so promet.si; gumb to ločnico pove z besedo.
  - Posebne razmere gredo **takoj pod status samo, kadar kaj velja**
    (`sp_alert` v `build_body()`, razred `has-alert` premakne vrstice na
    namizju); brez posebnosti je ena vrstica in ostane za vožnjami.
  - Živa zapora ima **pasico nad statusom** (`#crn-zapore-banner`, v
    `ZAPORE_JS`), a samo ob dejanskem dogodku; brez dogodka ali ob napaki
    vira ostane skrita. Razdelek »Zapore« z besedilom ostane spodaj (SEO).
  - Zgornja napisa con na merilniku (»TAK-TAK«, »VZEMI VERIGE«;
    `gauge_svg()`, samo stranska različica) sta na telefonu ~12 px in stojita
    pri 120°/60° (razred `crn-gl-top`, na namizju ju pomanjša CSS). Skrajna
    napisa ob straneh loka ostaneta, kot sta bila — Filipova odločitev
    27. 9. 2026. Deljena slika (`static=True`) je nespremenjena.
  - Kartic Temperatura/Snežna odeja ni več: temperatura je v seznamu, snežna
    odeja pa je dodatek k vrstici »Sneg« (`snowpack_text()` ↔ `SNOWPACK` v
    JS). Raven vrstice nosi samo nov sneg.
- `black_ice_category()` omeji rosišče na temperaturo zraka: za višje kraje
  je rosišče iz doline, temperatura pa preračunana, zato je bilo rosišče
  lahko nad temperaturo.
- Pravila so v Pythonu (statični izris) in v JS (`vrsticeSeznama()`,
  `cestaVrstica()`, `blackIceLive()`, `napovedUr()`, `stavekNapovedi()`,
  `calibAt()`, `primerjavaDoline()`, `izberiRek()`, `oceniUro()`,
  `povzemiOkno()`), kar je namerna podvojitev. **Če spremeniš eno, spremeni
  drugo.**
- **Stran živi na svoji domeni `crnivec.si`** (od 25. 9. 2026, domena pri
  Neoservu, DNS na Cloudflare). Filip je izrecno želel ločeno stran z ločeno
  domeno, ne preusmeritve na `meteorec.si/crnivec/`.
  - Generator piše `crnivec-site/` (stran + `manifest.json`, ikone,
    `robots.txt`, `sitemap.xml`). Stran gradi isti `page_shell()`, nato jo
    `to_crnivec_site()` prestavi: canonical/og:url na `https://crnivec.si/`,
    korensko-relativne povezave (glava, noga, CSS, pisave) absolutno na
    `meteorec.si`. Izjeme so v `CRN_LOCAL`. Shema je svoja (`site_schema()`):
    WebSite crnivec.si, avtor je isti `@id` kot na meteorec.si.
  - Streže jo worker `crnivec-si` brez kode, samo s statičnimi datotekami
    (`wrangler-crnivec.toml`, route `crnivec.si/*`). Objavi ga
    `zima-forecast.yml` takoj po commitu (push z `GITHUB_TOKEN` ne sproži
    drugih workflowov) in `deploy-crnivec.yml` ob ročni spremembi na `main`.
    GitHub Pages ima eno domeno na repozitorij (`CNAME`), zato ne Pages.
  - Živi podatki gredo še naprej na glavni worker; `crnivec.si` je zato v
    `ALLOWED_ORIGINS` v `worker.js`. Brez tega na strani ne dela nič živega.
  - `meteorec.si/crnivec/` je samo preusmeritev (`redirect_stub()`: noindex +
    canonical + takojšnja preusmeritev), isti vzorec kot stare ARSO objave.
    Pravi 301 da Redirect Rule v coni `meteorec.si`. Stran **ni** v `CORE`
    v `seo_audit.py` — ne vračaj je tja, ima svoj sitemap na crnivec.si.
  - `www.crnivec.si` → 301 na `crnivec.si` (Redirect Rule v coni `crnivec.si`).
  - **Znamka** (logotip, favicon, ikone PWA, FB naslovnica in profilna) je v
    `crnivec-brand/` (25. 9. 2026). Znak je ista gora kot maskota na strani
    (`mountain_icon_svg()`), na rdeči podlagi `#dc2626`. SVG-je piše
    `tools/build_crnivec_brand.py` (besedilo obrisano v poti iz `fonts/`),
    PNG/ICO pa `tools/render_crnivec_brand.mjs` (Chromium), ki jih tudi
    skopira v `crnivec-site/`. Oboje je ročno; generator strani samo kopira
    `BRAND_FILES` iz `crnivec-brand/`. Logotip na domeni je
    `/logo-crnivec.svg`, **ne** `/logo.svg` — to ime ima Meteorecova glava.
    Favicon (`favicon.svg`/`.ico`) je poenostavljen znak brez snega in obrisa
    gore, sicer se pri 16 px zlije.
  - Povezave z meteorec.si (hitre povezave na naslovni strani, vrstica
    Črnivec na `/zima/`, `/zima/prevoznost-prelazov/`, blog, `llms.txt`) in
    besedilo na slikah (OG, zgodba, deljena slika) kažejo na `crnivec.si`.
  - SEO/GEO (25. 9. 2026, po keyword researchu): `<title>` »Prelaz Črnivec:
    kamera, vreme in stanje ceste« (»kako je čez črnivec« v Googlu ni
    poizvedba, kamera/vreme/cesta so), razdelki so `<h2>`, pod dashboardom
    »O prelazu«, »Zapore« in FAQ (`faq_items()` → vidno besedilo in
    `FAQPage` iz istega seznama). Prelaz je `Place` s sameAs iz
    `PLACE_SAMEAS["Črnivec (prelaz)"]` (Wikidata Q8079815).
  - Na domeni so še `llms.txt`, `404.html` (`not_found_handling`), ključ
    IndexNow (isti kot za meteorec.si) — vse piše `write_site_files()`.
    Ping IndexNow pošlje `zima-forecast.yml` po objavi. `geo_audit.py`
    (`check_crnivec_site()`) preveri canonical, dolžino naslova, FAQPage in
    da te datoteke obstajajo.
  - **Žive zapore** (razdelek »Zapore«): `worker.js` `/crnivec-zapore`
    (`_crnivecZapore()`) bere GeoJSON prometnih dogodkov in del na cesti
    Prometno-informacijskega centra prek NAP (`b2b.nap.si`, HTTP Basic,
    secreta `NAP_USER`/`NAP_PASS`, račun in odobritev na nap.si) in obdrži
    samo R1-225 ali omembe Črnivca. Vir je za vso Slovenijo, zato ga bere
    največ enkrat na 5 minut (pomnilnik izolata + KV `crnivec_zapore`; Cache
    API na workers.dev ne deluje). Prikaz je samo JS (`ZAPORE_JS`), ker je
    zapora stanje. Brez secretov ali ob napaki blok ostane skrit in velja
    statično besedilo s povezavami — nikoli ne izpiše »ni zapor«, če vira ni
    prebral.

### Opozorila s prelaza na telefon (Web Push, 27. 9. 2026)

Gumb **»🔔 Opozorila«** je ikona v desnem delu vrhnje vrstice (`.crn-top-r`,
ob 🎮 igri; na telefonu samo ikona, od 600 px z besedo — 28. 9. 2026 prenova
glave) (`ALERTS_HTML`/`ALERTS_JS` v `generate_crnivec_page.py`; 27. 9. 2026 Filip:
takoj na vrhu, a en gumb, ne kartica — prvi zaslon ostane statusu) naroči
napravo na push obvestila. Kaj sproži obvestilo, povedo `title` gumba,
sporočilo ob vklopu (`#crn-alerts-status`) in FAQ. Brez podpore v brskalniku
je gumb skrit, na iPhonu ob kliku pove, da je treba stran dodati na začetni
zaslon. Pošilja jih `_cronCheckCrnivec()` v `worker.js` (5-minutni cron).

- **Ločen seznam naročnin** `push/crnivec-subs.json` (`CRN_PUSH_KEY`), ne
  `push/subs.json`. Kdor se naroči na crnivec.si, ne dobi vročine na Rečici in
  obratno. `_pushAll()` brez četrtega argumenta crnivec.si naročnikov ne
  doseže — tako mora ostati. Endpointi so isti `/push/subscribe`,
  `/push/unsubscribe`, `/push/send`, z `site: "crnivec"` v telesu.
- **Samo izmerjeno, nikoli model**: mraz (DRSI ≤ 0 °C, ponastavi ≥ 1 °C),
  padavine okoli ničle (dnevna vsota DRSI +0,2 mm pri ≤ 1,5 °C), sunki
  ≥ 70 km/h in nova zapora PIC na R1-225 (+ »ni več zapor«, ko se končajo vse,
  o katerih smo obvestili). Pragovi so `CRN_*` v `worker.js`; besedilo na
  kartici in v FAQ jih navaja — **če spremeniš prag, popravi tudi besedilo**.
- Obvestilo gre ob **prehodu** v stanje (histereza + 3 h hladilne dobe po
  vrsti), ne ob vsakem tiku. Prvi tek zapore samo zabeleži (ob uvedbi ni
  izbruha obvestil o delih, ki trajajo tedne). Napaka vira zapor nikoli ne
  pošlje »ni zapor«.
- **Tihi čas 22:00–5:00**: nič se ne pošlje in stanje se ne posodobi; prvi tik
  novega dne vremenska stanja ponovno oboroži, zato jutranja zmrzal pride ob
  5:00, tudi če je bila že sinoči.
- Brez naročnikov cron virov ne kliče.
- crnivec.si ima **svoj** `sw.js` (`SW_JS`, piše `write_site_files()`): samo
  push in klik, **brez predpomnjenja** — stran se ne sme zatakniti na stari
  različici. Na iPhonu push deluje le v nameščeni aplikaciji (Dodaj na
  začetni zaslon); kartica to pove.
- Lipa opozoril nima (ni postaje DRSI ne zapor v viru).

### »Kaj pa čez Lipo?« — `crnivec.si/lipa/` (26. 9. 2026)

Filip je želel še prelaz **Lipa** (723 m, lokalna cesta Vransko–Lipa–Šmartno ob
Dreti). Med prelazoma se preklaplja s stikalom **Črnivec | Lipa** tik nad
naslovom (`pass_switch()`, `.crn-pass`, z višino obeh prelazov) — od 28. 9.
2026 namesto povezave »Kaj pa čez Lipo?« v vrhnji vrstici, ki je bila skupaj
z opozorili in igro na telefonu razmetana v dve vrstici. Vrhnja vrstica je
zdaj samo logotip levo in ikone (namesti, 🔔, 🎮) desno.

- **Na Lipi ni postaje DRSI ne kamere** (preverjeno na seznamu ceste.si;
  najbližje so Gornji Grad, Špitalič, Učak, 9–11 km stran). Vse je **ocena
  modela** in tako tudi piše (`LIPA_BREZ_MERITVE`). Vrstic Megla in Veter ni
  (model zanju nima rezerve — isto pravilo kot zgoraj), umeritve DRSI tudi ne:
  izračunana je na Črnivcu in se na drug prelaz brez meritve ne prenaša.
- Podatki: `PASSES["lipa"]` v `winter_engine.py` (ista serija kot Črnivec,
  preračunana na 723 m). Snežna odeja je linearno med pasovoma 600/900 m
  (`snowpack_at()`). Prelaz je zato tudi na `/zima/prevoznost-prelazov/`.
- **Koda ni podvojena.** `build_lipa_body()` kliče iste Python pomočnike kot
  Črnivec (`check_rows`, `forecast_hours`, `commute_windows`, `special_items`
  …, ki imajo višino kot parameter), JS pa je isti `SHARE_JS_TEMPLATE` s
  `PASS_JS["lipa"]` (`drsi: false` → brez klica meritve in brez vrstic
  Megla/Veter). Stran ima iste id-je elementov; česar ni (kamera, glasovanje,
  poročila, dolina, zapore), JS preskoči. Nova stvar na Črnivcu, ki je vezana
  na višino, gre torej skozi `PASS_JS`/parameter `elev`, ne kot vtipkan 902.
- V sitemapu in `llms.txt` crnivec.si, `geo_audit.py` (`CRN_PAGES`) preveri
  canonical, naslov in FAQPage tudi za `/lipa/`. Wikidata je v
  `PLACE_SAMEAS["Lipa (prelaz)"]` (Q12794904).

### Igra »Čez Črnivec« — `crnivec.si/igra/` (28. 9. 2026)

Arkadna vožnja od Stahovice čez prelaz do Gornjega Grada. Bistvo je ena
odločitev: **verige** (na startu zastonj, med vožnjo samo pri miru in +15 s;
z njimi največ 50 km/h, na ledu/snegu pa veliko več oprijema).

- **Nivo sestavi Python, ne brskalnik** (`tools/generate_crnivec_igra.py`,
  isti razlog kot Termika: isti dan, isti nivo za vse). Termin je današnja pot
  v službo (`commute_hours` + `eval_hour()`, najhujša ura termina), vozišče po
  kilometrih je `black_ice_category()` + `road_row()` na višini odseka — ista
  ocena kot vrstica »Vozišče«, uvožena, ne podvojena. Megla je jutranja
  `data["fog"]["top_m"]`, sunki samo **izmerjeni** DRSI (brez modelske rezerve).
  Nova vrednost v `road_row()` mora v `ROAD_TO_SURF`, sicer v igri pade na suho.
- **Avto zavija samo z volanom** (`kWant = volan * KMAX`, omejeno z oprijemom).
  Prva različica je ukrivljenost ceste prištela sama in je v ovinek zavila brez
  igralca — ne vračaj take »pomoči«. Test preveri, da brez volana avto v prvem
  ovinku zapelje v jarek.
- **Kamera sledi cesti, ne avtu** (`kamera()`, zglajena smer ceste malo
  naprej): ob volanu se obrne in premakne avto, okolica ne. Volan je mehak
  (`vnos()`: zasuk ~1,8/s, pri hitrosti počasneje). Na zaslonu večji `h`
  zavije levo (`buildTrack`), enako kot `k > 0` in `psi > 0` v modelu.
- Grafika (samo prikaz, fizike ne spreminja): višinski profil proge v HUD-u,
  pobarvan po površinah iz `nivo.json` (`narisiProfil()`), opozorilni znaki in
  odbojne ograje pri ovinkih s polmerom pod 30 m (`najdiOvinke()`), table
  Stahovica / ČRNIVEC 902 m / Gornji Grad, sledi zdrsa, pršec in iskrice
  (`ucinki()`), zavorne luči, senca in tresenje ob jarku.
- Vreme in pokrajina na zaslonu (samo prikaz): nivo nosi še `svetloba`
  (noc/somrak/dan iz višine sonca ob uri nivoja, `sun_altitude()`),
  `padavine_mm` in po odsekih `pada` (dez/sneg po istem pravilu kot sneg na
  cesti, t ≤ 1 °C) in `odeja` (snežna odeja na višini odseka iz
  `snowpack.by_elevation`). Ponoči/v somraku žarometi izrežejo stožec iz temne
  plasti (`tema()`), sunki nosijo listje (`veter()`). Pokrajina
  (`postaviPokrajino()`): listavci spodaj, smreke nad `Z_GOZD` (620 m), hiše ob
  Stahovici in Gornjem Gradu, kilometrski kamni.
- **Proga je prava R1-225 iz OpenStreetMap** (`crnivec-igra/proga.json`, sestavi
  jo ENKRATNI `tools/build_crnivec_igra_proga.py`: Overpass → najkrajša pot
  Stahovica–Gornji Grad (18,3 km) → višine Open-Meteo Elevation → proga igre).
  Stisnjena je na 3,4 km **neenakomerno**: ostri ovinki obdržijo pravi kot in
  ostanejo skoraj v pravi velikosti (nobeden ožji od `K_GAME_MAX`, sicer ga volan
  ne zmore), ravnine in blagi ovinki se stisnejo, blagim se del kota izgubi
  (cesta ima 7700° zavojev — pri enakomernem stiskanju bi bila vsa proga en
  ovinek). Iz iste datoteke pridejo dolžina in profil v generatorju, vrh
  (`vrh_km`) in table naselij (OSM `place` ob cesti, ne imena odsekov — ta so
  naslovna). Igra dobi progo vdelano (`#cv-proga`), `kmNa()`/`sNaKm()` pretvarjata
  metre igre v kilometre ceste. Navedba »© OpenStreetMap« je pod igro (ODbL). Ob
  nedosegljivem Open-Meteo sprejme skript `--visine FILE`. Led je v zaplatah,
  sejanih iz datuma.
- Zvok (Web Audio, sestavljen sproti, privzeto izklopljen, `crn-igra-zvok`):
  motor, »TAK-TAK« verig, zdrs, jarek, cilj. Slika rezultata za deljenje
  (`slikaRezultata()`, 1080×1080 s profilom) gre prek `navigator.share` z
  datoteko ali se prenese.
- `crnivec-igra/voznja.js` in `voznja.css` sta **ročno pisana**; generator ju
  skopira v `crnivec-site/igra/` (skupaj z `index.html` in `nivo.json`).
  Model je brez DOM-a in ga preverja `tools/test_crnivec_igra.mjs` (vozniki-
  roboti: na suhem so verige počasnejše, na ledu hitrejše, predrzen voznik na
  ledu konča v jarku, današnji nivo je prevozen). Test teče v
  `zima-forecast.yml` takoj za generatorjem, pred commitom.
- Lestvica: `worker.js` `/crnivec/igra/rezultat` in `/crnivec/igra/lestvica`
  (`crnivec_igra:dan:<datum>` v `COUNTER_KV`, najboljši čas igralca, TTL 60 dni).
  Preveri samo datum (danes) in spodnjo mejo časa `CRN_IGRA_MIN_S` — namerna
  podvojitev `L / VMAX` iz `voznja.js` (3400 m / 25 m/s); **če spremeniš dolžino
  proge (`GAME_LEN_TARGET`) ali VMAX, popravi tudi tam**. Kazni (8 s jarek, 15 s verige) navaja FAQ strani.
- Stran je v sitemapu in `llms.txt` crnivec.si ter v `CRN_PAGES` v `geo_audit.py`.
  Z glavne strani vodi nanjo kartica ob lestvici poročevalcev (ne v prvem zaslonu).

### API poti: `/crnivec-api/`, ne `/crnivec/` (2. 1. 2027)

Na `api.meteorec.si` vse pod `/crnivec/` s 301 preusmeri na `crnivec.si` (pravilo za staro stran `meteorec.si/crnivec/` v coni
ne preverja gostitelja), zato od prehoda na `api.meteorec.si` (15. 12. 2026) niso delali poročila, glasovanje, lestvici in značka.
Odjemalci kličejo `api.meteorec.si/crnivec-api/…`, `worker.js` to na začetku `fetch()` prepiše v `/crnivec/…`. **Nova pot gre
v worker kot `/crnivec/…`, odjemalec jo kliče kot `/crnivec-api/…`** (preverja `tools/test_worker_abuse.mjs`).

