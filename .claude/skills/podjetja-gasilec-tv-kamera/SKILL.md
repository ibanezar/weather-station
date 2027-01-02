---
name: podjetja-gasilec-tv-kamera
description: Stran za podjetja (/podjetja/), MeteoGasilec (/meteogasilec/), TV prikaz (/tv/), vremenska kamera (cam-worker/, cam/, časovni zdrs), anketa. Uporabi pri teh mapah in generatorjih.
---

# podjetja-gasilec-tv-kamera

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## MeteoGasilec — dva načina uporabe

`/meteogasilec/` ima od 28. 8. 2026 dva na sebi: **pripravljalni** (dnevni FWI,
metodologija, FIRMS, vreme za intervencije — vse za Rečico ob Savinji) in
**operativni** (`/meteogasilec/intervencija/` — hiter pogled med intervencijo:
GPS lokacija, grafičen veter, detektor obrata vetra, kopiraj briefing).

- **`meteogasilec/gasilec.js`** — nova skupna klientska datoteka, ROČNO pisana
  (ni generirana), deljena med vsemi `/meteogasilec/*` stranmi. Vsebuje kompas
  (`windCompassSvg`), detektor obrata vetra (`angleDiff`/`detectWindShift`),
  freshness (`renderFreshness`) in generator briefinga (`buildBriefing`). Ta
  strani ne nalagajo `app.js` (samostojne, self-contained — enako kot FIRMS
  widget), zato je bilo to potrebno, da FWI/kompas logika ne bi postala tretja
  ločena kopija iste stvari (poleg `app.js` in `gasilec_model.py`). Načelo
  "generatorji strani si ne delijo knjižnic" iz tega dokumenta velja med
  RAZLIČNIMI Python generatorji — ne med podstranmi ENEGA generatorja
  (`generate_gasilec_page.py` generira vseh sedem `/meteogasilec/*` strani).
  FWI izračun v tej datoteki (`calcOneDayFWI`/`fwiClass`) je namerna dobesedna
  kopija iz `app.js` (glej opombo na vrhu `gasilec_model.py`) — če spremeniš
  formulo/pragove, popravi vse tri kopije (app.js, gasilec_model.py,
  gasilec.js). Isto velja za 16-smerna imena vetra (`_DIRS` v
  `generate_gasilec_page.py` ↔ `GASILEC_DIRS` v gasilec.js).
- **GPS na `/intervencija/` velja za vreme/veter VEDNO, za FWI/ISI pa samo, če
  je lokacija >2 km od Rečice ob Savinji** — pod tem pragom ostane prikazan
  FWI za Rečico (`meteogasilec/index.json`, zgrajen dnevno), nad njim JS
  pokliče Open-Meteo `daily` za GPS točko in prek `Gasilec.fwiSeriesFromDaily()`
  (gasilec.js) preračuna lokalni FWI/ISI — četrta namerna kopija iste FWI
  formule (poleg app.js, gasilec_model.py, gasilec.js-ovega `calcOneDayFWI`),
  ker klientska stran ne more klicati Python kode. Opomba pod naslovom
  (`#gf-fwi-note`) vedno pove, za katero lokacijo je FWI prikazan.
- **Obrat vetra ≥45° je MeteoGasilec kriterij, ne uradno opozorilo ARSO** —
  vedno tako označen. Prag: obrat smeri >=45° IN veter/sunki na vsaj eni
  strani >=15 km/h (da se pri skoraj brezvetrju ne sproža po nepotrebnem).
- **Uradna opozorila ARSO so jasno ločena od MeteoGasilec lastnih ocen — in
  pred njimi po vrstnem redu na strani** (uradni status nad FWI heroj, ne pod
  njim — 28. 8. 2026 popravljeno po zunanjem UX pregledu, ki je opozoril, da
  bi uporabnik FWI-jevo besedno oznako, npr. »Visoka«, lahko zamenjal za
  uradno oceno). `generate_gasilec_page.py` (`fetch_arso_alerts` = uvožen
  `fetch_alerts()` iz `generate_arso_newsjack_post.py`, isti Worker
  `/arso-warning` endpoint kot `/nevihte/` WX-ARSO) zajame opozorila **ob
  generiranju strani** in jih izriše strežniško (`arso_widget_html()`) — stran
  je varnostno-kritična, zato nalagajoč se placeholder ("Preverjam …") ne sme
  biti edino, kar vidi uporabnik ali crawler, dokler JS ne odgovori. Klientski
  `Gasilec.renderArsoWidget()` ta posnetek ob nalaganju osveži z živimi podatki
  (opozorilo je stanje, ne novica — enkrat-dnevni posnetek bi v urah zastaral,
  glej razdelek o ARSO opozorilih zgoraj), **če pa živi klic spodleti, posnetka
  ne izbriše niti ne prepiše z "ni aktivnih"** — oboje bi bila varnostno
  nevarna napačno-pomirjujoča trditev. Iz istega razloga `fetch_ok=False` (Worker
  nedosegljiv že ob generiranju) izpiše "ni bilo mogoče preveriti", nikoli "ni
  aktivnih opozoril". Prikazan na `/meteogasilec/` (razdelek »🏛 Uradna
  opozorila«, nad FWI kartico) in strnjeno na `/intervencija/` (nad vremensko
  kartico, isto načelo), od koder se aktivna opozorila (vključno z rezervnim
  posnetkom, če se živi klic ni še izvedel ali je spodletel) vključijo tudi v
  »Kopiraj briefing« (`buildBriefing()`).
- **Veter + teren** (`/intervencija/`, razdelek »🏔 Veter + teren«) — za
  trenutno aktivno lokacijo (GPS ali privzeta Rečica) `Gasilec.
  fetchElevationGrid()` pokliče Open-Meteo Elevation API za mrežo 3×3
  (korak 90 m — ločljivost DEM-a, ki ga API uporablja), `computeSlopeAspect()`
  iz nje izračuna naklon/ekspozicijo po Horn (1981) metodi (standardni GIS
  algoritem, isti kot ArcGIS/QGIS — **enotno testiran z Node na sintetičnih
  mrežah znane smeri pred vklopom**, ker gre za novo geometrijo, ne kopijo
  obstoječe formule). Opozorilo "veter in pobočje sta poravnana" je
  MeteoGasilec kriterij (razlika ≤45°), namenoma poenostavljen (brez
  vegetacije/gostote gozda) — jasna opomba na strani. Povsem klientsko, brez
  strežniške rezerve (odvisno od trenutne lokacije, enako kot lokalni FWI).
- **Vodotoki** (`/meteogasilec/vodotoki/`) — NE podvaja ARSO hidro branja:
  uvozi `fetch_arso_stations()`/`station_status()` iz
  `tools/generate_vodostaj_page.py` (obstoječa polna stran `/vodostaj-savinje/`
  z GloFAS napovedjo in zgodovino poplav), prikaže samo 3 najbližje postaje ob
  Savinji + povezavo na polno stran. Besedilo namenoma pravi "najbližji
  vodotok/postaja", NE "vodo lahko črpaš" — vodostaj ne pove nič o fizičnem
  dostopu vozila.
- **Freshness sistem — nikoli ne skrivaj stare vrednosti, samo jo označi.**
  `renderFreshness()` izpiše 🟢 (<26h, en dnevni tek zamujen), 🟡 (26–50h) ali
  🔴 (>50h, zamujena ≥2 teka) glede na `data-generated` na `.gf-hero`. Uveden
  po incidentu, ko je stran tiho kazala včerajšnji datum brez opozorila.
- **Hidranti (`meteogasilec/hidranti.json`) so cron + statičen JSON, NE Worker
  proxy.** `tools/fetch_hydrants.py` teče enkrat dnevno znotraj
  `gasilec-forecast.yml` (ne ločen delavni tok — hidranti se spreminjajo
  redko) in povpraša javni Overpass strežnik za bbox **Zgornje Savinjske
  doline** (Solčava–Luče–Ljubno–Rečica–Mozirje–Nazarje–Gornji Grad,
  `46.26,14.60,46.45,15.05`) — regionalno, ne nacionalno, isti lokalni
  značaj kot preostanek strani. Overpass glavni strežnik (`overpass-api.de`)
  je pri gradnji zavračal zahteve iz podatkovnega centra (connection reset) —
  zato `OVERPASS_MIRRORS` poskusi več javnih zrcal po vrsti
  (`overpass.openstreetmap.fr` prvo, ker je delovalo zanesljivo). Ob napaki
  vseh zrcal skript obdrži star `hidranti.json` in konča z 0 — isto načelo
  "raje star podatek kot prazna stran" kot `inject_forecast.py`. Tri stanja
  hidranta (🟢 preverjeno/🟡 samo OSM/🔴 nedelujoče) gredo prek ročne
  `HYDRANT_OVERRIDES` tabele v `fetch_hydrants.py` — isti vzorec (ključ +
  obvezen `razlog`) kot `CALIBRATION` v `import_species_db.py`.
- **`/meteogasilec/karta/` je prva stran v repozitoriju z zunanjo JS
  knjižnico** (Leaflet 1.9.4 prek `unpkg.com`, samo na tej strani, z SRI
  `integrity` atributom na obeh `<script>`/`<link>` tagih). Doslej so vse
  karte na strani (nevihtni potencial, gobarska) risane kot lasten
  vektor/SVG — to zadošča za nacionalni pregled, ne pa za "najdi pot do
  hidranta 180 m stran", kjer je prava ulična karta (OSM raster ploščice)
  bistvo funkcije. Stran ima strežniško izrisan rezervni seznam 10
  najbližjih hidrantov (brez JS/za pajke) in klientsko Leaflet karto s sloji
  (hidranti iz `hidranti.json`, FIRMS prek Worker `/pozari`, isti klic kot
  `firms_widget_html()`). Če se Leaflet iz kakršnega koli razloga ne
  naloži, inline skript to preveri (`typeof L==='undefined'`) in pusti samo
  rezervni seznam — nikoli ne podre strani z nedefinirano spremenljivko.
- `/intervencija/` gumb "Odpri operativno karto" vodi na
  `/meteogasilec/karta/?lat=..&lon=..` (karta prebere query parametra in se
  centrira nanju), ne več na surov OpenStreetMap URL.
- `/meteogasilec/kalkulator/` (cisterna, penilo, statični tlak) je povsem
  klientski, brez zunanjih podatkov — formule ostanejo lokalne v
  `build_kalkulator_page()`, ne v `gasilec.js` (nič drugega jih ne rabi).
- Nova `/meteogasilec/*` podstran gre tudi v `CORE` v `tools/seo_audit.py` —
  isto pravilo kot za gobarske in ostale podstrani drugod v tem dokumentu.

## Anketa obiskovalcev (popup ODSTRANJEN 12. 12. 2026)

Filip je anketo (popup od 2. obiska, `initSurvey()` v lazy paketu `app.js`, `#survey` v `style.css`) **odstranil za vselej**: kode in sloga ni več, `SURVEY_OPTS` tudi ne. **Ne vračaj je brez Filipove odločitve.**
Ostalo je samo branje že zbranih odgovorov: worker `POST /anketa` (+ `ANKETA_Q1/Q2/Q3/Q5`), `GET /anketa/rezultati` (`Bearer DELETE_SECRET`), `tools/anketa_rezultati.py` in skrita stran `/anketa-rezultati/`.
Ker popupa ni, nič več ne pošilja odgovorov; endpoint in stran se lahko kasneje tudi odstranita (skupaj z razdelkom v `zasebnost.html` in `tools/test_anketa.mjs`), če odgovorov ne rabiš več.

## Stran za podjetja (`/podjetja/`, 30.–31. 10. 2026)

Pristajalna stran za oglase (kmetije, turizem, gradbeništvo, občine) z obrazcem za povpraševanje. Generator `tools/generate_podjetja_page.py`, ročno pisana `podjetja/podjetja.css` in `podjetja.js`. **Podatke osvežuje `podjetja-page.yml`** (od 2. 11. 2026, glej spodaj).

- **Podatki na strani so posnetek na dan generiranja** (`load_data()`: zunanji `tempLow` iz `history.json`, zadnjih 365 dni, in napoved Open-Meteo, izdana dan prej, iz `forecast_verification.json`). Datumi obdobja so izpisani na strani. Ob osvežitvi: `python3 tools/generate_podjetja_page.py` in commit.
- **Samodejna osvežitev** (`podjetja-page.yml`, 2. 11. 2026): stran bere dva vira, ki ju pišeta različna workflowa (`update-history.yml`, `forecast-verify.yml`) v nezagotovljenem vrstnem redu (cron zamuja ure). Zato teče ob koncu **obeh** (`workflow_run`) in enkrat dnevno ob 06:50 UTC kot rezerva; brez spremembe vhodov ne commita. Prej je bil `parity` (`test_podjetja.py`: »committana stran je enaka izhodu generatorja«) rdeč vsak dan, ker je stran zaostajala za `history.json` (31. 10.–2. 11. trikrat zapored, vsakič ročna regeneracija). **Varovalka:** če se smer napake obrne (»napoved je bila previsoka« → »prenizka«), workflow NE commita in pade z napako, ker so naslovi na strani presoja, ki jo mora prebrati človek; takrat poženi generator ročno po pregledu besedila. Pred commitom teče `test_podjetja.py`. Notranjih meritev ne bere (velja pravilo z vrha dokumenta); `test_podjetja.py` preverja, da se številke na strani ujemajo z viri.
- **Besedilo o napovedi se sestavi iz izračunanih številk** (smer »previsoka/prenizka« sledi predznaku povprečne napake). Če se razmerje obrne, se obrne tudi besedilo; trditev v naslovih (»Napoved je za dolino. Vi imate polje.«) pa je presoja, ne meritev, in jo je treba po osvežitvi prebrati.
- **Cene**: stikalo `SHOW_PRICES`; ob `False` izgine vsak znesek, tudi iz JSON-LD. **`META_PIXEL_ID` je prazen**: Pixel se ne naloži, dokler ni vpisan. Google tag in Pixel se naložita šele po soglasju (`wx-cookie-consent`).
- **Obrazec** gre na `POST /api/povprasevanje` v `worker.js` (honeypot, čas oddaje ≥ 3 s, 5 oddaj/uro po IP, R2 `feedback/povprasevanja.json`, e-obvestilo prek Resend). `POV_*` seznami v workerju so podvojitev z generatorjem (preverja `test_podjetja.py`); `tools/test_podjetja_worker.mjs` poganja pravi worker.
- **CSS/JS imata `?v=<hash>`** (`ver()` v generatorju): Cloudflare in brskalnik hranita datoteke leto dni, brez pečata sprememba ni vidna.
- **Fotografije na strani so AI-ILUSTRACIJE, ne naša oprema in ne stranke** (6. 11. 2026, `primer-*.webp`: hero in 4 primeri; `postaja-detajl.webp`: shema z oznakami). Vsaka ima vidno oznako »Ilustracija«, pod primeri je opozorilo (`ILLUS_NOTE`), `test_podjetja.py` zahteva oboje. **Ne uporabljaj jih kot dokaz referenc ali specifikacij opreme** in ne dodajaj besedila o »naših strankah«. Prava fotografija `podjetja/img/postaja.jpg` ima prednost pri shemi (oznake so umerjene na `postaja-detajl.webp`, pri pravi sliki se skrijejo). PNG izvirniki (~11 MB) niso v repozitoriju.
- **Primer noči je izmišljen** in označen kot primer; ne spreminjaj ga v trditev o referenci. Izmišljenih ocen, števila strank in citatov na strani ni in jih ne dodajaj.
- **Prenova po UX/CRO pregledu (6. 11. 2026):** hero 55/45 s fotografijo + telefonom; **telefon se začne z VZORČNIMI vrednostmi (`SAMPLE`, razred `is-sample`, oznaka »Primer prikaza«)**, ob uspešnem branju IREICA1 JS preklopi na `is-live`, ob napaki ostanejo vzorčne in označene (nikoli prazna plošča, nikoli vzorec brez oznake). Drseči trak dejavnosti je statičen nabor. Cene: ločeno enkratno / mesečno / **skupaj v prvem letu** (`first_year()` = enkratno + 12 × mesečno, JS prišteje pribitek za mobilni internet); paket Pro ima oznako »Za podjetja, ki potrebujejo opozorila« (ne »najbolj prodajan«: ni podatka). Obrazec: obvezni so le podjetje, lokacija, dejavnost (brez vnaprejšnje izbire), kontakt + soglasje; št. postaj, spremljanje, WiFi in opombe so v zloženem »Dodatne informacije« (worker še vedno zahteva `postaj` in `wifi`, zato imajo privzeti vrednosti `1` in »Ne vem«). Na telefonu je spodnji CTA (`#sticky`, skrit v herou, ob obrazcu, med tipkanjem, ob meniju in piškotkih). Noč ima ilustrativen graf in primer obvestila (oboje označeno). Kalkulator ima opis meje in CTA. Zahvala našteje korake brez obljube časa.
- **Merjenje (GA4, samo po soglasju):** `hero_cta_click`, `cta_click` (parameter `location`), `industry_select`, `package_select`, `pricing_connection_change`, `lead_form_start`, `lead_form_step` (parameter `field`, brez vrednosti), `generate_lead`; obstoječi `use_calculator`, `select_package`, `select_connection` in `Lead` (Meta Pixel) ostajajo nespremenjeni, zato GTM sprožilci ne odpadejo (`calculator_interaction` iz pregleda = `use_calculator`).
- **Podstrani po dejavnostih (6. 11. 2026):** `/podjetja/kmetije/`, `/turizem/`, `/gradbenistvo/`, `/obcine/` (+ `/hmeljarji/`, `/komunala/`, `/zimska-sluzba/`; vsaka dejavnost z glavne strani ima svojo stran, vsaka je svoj iskalni cilj). **Vsebina je v `SEG_PAGES` v `tools/generate_podjetja_page.py`**, isti generator in isti skupni gradniki (`top_html`, `hero_html`, `packages_html`, `faq_html`, `form_html`, `bottom_html`, `schema_blocks`) kot glavna stran: nova dejavnost = vnos v `CASES` (z `page`) in v `SEG_PAGES`, nato generator, `CORE` v `seo_audit.py` (`--fix` za sitemap) in `llms.txt`. Podstran nosi samo trditve, ki jih že nosi glavna stran (paketi, deli postaje, skupni FAQ); pri vsakem področju je napisano, v katerem paketu je, in ob vsakem tveganju (dvigalo, beton, strele, toča, uradna opozorila) je pripomba, da odločitev in mejo določi stranka po navodilih. **Primerjava napovedi, kalkulator pozebe in noč na polju so samo na `/kmetije/`** (pozeba je tam bistvo; drugje bi bila ista vsebina podvojena). Obrazec dobi dejavnost in segment iz `PODJETJA_CFG.segment/dej` (JS), skupno vprašanje o WiFi in roku se bere iz `faq_list()` (zneski ob `SHOW_PRICES`). **Filipove odločitve (6. 11. 2026):** »višina vode« je **dodatni Ecowitt senzor po dogovoru** (paket Po meri; mesto in izvedbo določi ogled, tip senzorja ni naveden), je na `/turizem/` in med dodatnimi deli postaje; **požarne ogroženosti za občine NE ponujamo** (MeteoGasilec velja samo za Rečico), zato je ni na `/obcine/` in na kartici občine; pripomba na `/gradbenistvo/`, da postaja ni uradna meritev za projekt, ostane. `POV_SPREMLJATI` ima zdaj »višina vode« in »mraz in poledica«; možnost »požarna ogroženost« je ostala v obrazcu (splošen seznam), na podstraneh je ne ponujamo.
  - **Tri nove podstrani (6. 11. 2026): `/hmeljarji/`, `/komunala/`, `/zimska-sluzba/`** (segmenta `hmelj`, `komunala`, `zimska`; nove dejavnosti v obrazcu »Komunala in javne službe«, »Zimska služba in vzdrževanje cest«; hmeljarji spadajo pod »Kmetijstvo …«). **Ilustracije** (AI, Filip, 6. 11. 2026): `primer-hmelj`, `primer-komunala`, `primer-zimska` (1200 × 800 WebP); prompti v `docs/podjetja-ilustracije-prompti.md`. Dejavnost brez ilustracije (`img=None` v `CASES`) dobi kartico brez slike in v herou splošno ilustracijo postaje (`hero_img()`); gozdarstvo je prva, ki bi jo potrebovala. **Zimska služba: postaja meri zrak, rosišče in padavine v tekoči obliki, NE temperature cestišča in NE snega/snežne odeje**; to piše na strani in v FAQ (test `test_podjetja.py` zahteva obe izjavi). Dodatni senzor za temperaturo cestišča ni v ponudbi: ne dodajaj ga brez Filipove odločitve. **Komunala**: brez imena konkretnega podjetja (ni reference; test), pretoka in zapolnjenosti kanalov postaja ne meri. **Hmeljarji**: postaja ne svetuje škropljenja in ne zazna toče; povezava na `/agrometeo/` je označena kot modelska ocena. **Gozdarstvo je dogovorjeno kot naslednji korak** (najprej pogovor s Filipom, kaj ponuditi: veter/žled/nevihte, okna za sečnjo in spravilo, dodatni senzorji); požarne ogroženosti ne ponujamo, dokler ni narejena za druge lokacije.
- **Prenova po pregledu s skillom design-taste-frontend (25. 12. 2026)**, velja pred starejšimi opisi zgoraj:
  - **Opozorilo pride ob IZMERJENI meji, ne iz napovedi (Filip, 25. 12. 2026).** Nikjer ne piši »temperatura bo padla« ali »pred pozebo opozorimo«; čas za ukrep nastane, ker stranka mejo nastavi nad ničlo (`NOC_MEJA` = 2 °C: opozorilo 00.40, ničla 02.10). **Toče ne obljubljamo nikjer**, tudi ne v obrazcu (oznaka »Dež«, vrednost v workerju ostaja »dež in toča«).
  - **Vrstni red glavne strani:** hero (dva gumba) → demo s posnetkom → dejavnosti → dokaz (napoved, kalkulator) → paketi → deli postaje → koraki → lastna postaja → vprašanja → obrazec. Podstrani imajo pakete prav tako pred deli postaje in koraki. Noč s pozebo je samo na `/kmetije/`, glavna stran nanjo povezuje.
  - **Odstranjeno, ne vračaj:** oznaka nad naslovom, pas s številkami, nabor »Za koga«, rumena izjava, »V živo« na ilustraciji (zdaj je na prikazu telefona, ki kaže pravo meritev), »Povezava: WiFi« v vsakem paketu, drugi CTA v dokazu in pod vprašanji.
  - **Posnetek dema** (`podjetja/demo/predogled.webp`, `predogled-m.webp`) je ročen in označen z datumom (`PREDOGLED_DATUM` v `generate_podjetja_demo.py`). Ob spremembi videza dema naredi novega in popravi datum in mere.
  - **Kalkulator** posebej pokaže april in maj (razred `pom` na črticah, `#prag-s`), ker 97 dni v letu večinoma pomeni zimo.
  - **Osi grafa napake so HTML** (`.chart-y`, `.chart-x`), ne SVG besedilo: na telefonu so bile prej skrite.
  - **Kartica »Druga dejavnost?« nima `id`-ja:** `podjetja.js` zato bere `.case[id]`; z `.case` se je ob praznem `#` izbrala sama in izpraznila polje »Vaša dejavnost«.
  - Kontakt (ime, telefon, e-naslov) na strani še ni objavljen: čaka na Filipov podatek.
- **Odprto za Filipa (pregled predlaga, podatkov ni):** garancija, območje postavitve, obseg vzdrževanja in strošek mobilne naročnine (FAQ še ne trdi nič), prave fotografije postaje in nadzorne plošče, reference. Ne izmišljaj jih.
- Pisave (Bricolage Grotesque, DM Sans) so gostovane lokalno v `podjetja/fonts/`; ne nalagaj jih od Googla.

### Demo nadzorne plošče (`/podjetja/demo/`, 22. 12. 2026)

Filipova želja: stranka naj vidi, kaj dobi, z vsem, kar ponujamo. Generator `tools/generate_podjetja_demo.py` (kliče ga `main()` v `generate_podjetja_page.py`), ročno pisana `podjetja/demo/demo.js` in `demo.css`.

- **Nova postavka paketa v `PACKAGES` = vnos v `DEMO_COVER` in po potrebi modul v `MODULES`** (`test_podjetja.py` sicer pade). Nova dejavnost v `CASES` = vnos v `SEG` v `demo.js`.
- **Oznaka vira na kartici je obvezna:** »IREICA1« samo za prave podatke (`/`, `/hourly`, `napoved-modela-live.json`, `forecast_verification.json`), »Vzorec« za senzorje, ki jih IREICA1 nima (strele, vlaga tal, višina vode, druge postaje). Ob izpadu vira se pokažejo vzorčne meritve in oznaka se spremeni v »Vzorec«.
- **Mesečno poročilo** (`monthly_report()`) pokaže zadnje tri zaključene mesece, tudi ko je popravek slabši od splošne napovedi (november 2026: 1,3 proti 1,1 °C). Ne izbiraj samo lepih mesecev.
- Stanje je v naslovu (`?segment=…&paket=…`), izbira se prenese v obrazec prek `window.PODJETJA_API` (`podjetja.js`). Zneskov na demu ni. Dogodki: `demo_package`, `demo_industry`, `demo_alert_test`.
- Demo je ponazoritev; prava nadzorna plošča za stranke v tem repozitoriju ne obstaja.

## TV prikaz (`/tv/`, 3. 12. 2026)

Ena nepomična stran za televizor (16:9, ročno pisan `tv/index.html`, brez generatorja in workflowa). **noindex, ni v `CORE`, sitemapu in `llms.txt` in ni povezana od nikoder** (isti vzorec kot `/anketa-rezultati/`); naslov je `meteorec.si/tv/`.

- **Prikaz:** ura in datum (**ljubljanski pas prek `Intl`, ne pas TV-ja**), temperatura in stanje, osem ploščic (občutek, vlaga, veter, tlak z 3-urnim trendom, dež danes, rosišče, UV, sonce), animiran radar (Leaflet z istimi SRI kot `/meteogasilec/karta/`, kompozit workerja, zadnja ura), napoved 24 ur (12 stolpcev po 2 h), 7 dni (Open-Meteo + vrstica MTR) in pas opozoril ARSO, ki se pokaže samo ob aktivnih.
- **Viri so iste končne točke kot naslovnica** (`/`, `/hourly`, `/napoved-om`, `/arso-warning`, `/radar-composite*`) in `napoved-modela-live.json`; nič novega v workerju. Intervali: meritev 5 min, ostalo 10–30 min (pravilo mej iz razdelka o Cloudflare); ob napaki ponovni poskus z zamikom do rednega intervala. **Notranjih meritev ne bere** (`test_privacy.py` zelen). MTR dan se izbere po **datumu**, ne po `lead`; vira se ne zlivata (MTR je ločena vrstica na kartici dne).
- **Poštenost ob izpadu:** stara vrednost ostane (nikoli prazen zaslon); značka »V živo« sledi starosti meritve (20/90 min); če vira opozoril ni mogoče prebrati, noga pove »ni podatka« in **nikoli »ni aktivnih«**; radar ob napaki pove, da ni dosegljiv. Stanje: padavine, ki jih meri postaja, imajo prednost (sneg/dež s snegom po temperaturi, kot na naslovnici); če model napoveduje padavine, postaja pa ne meri nobenih, prikaz pove »Oblačno« in ne trdi dežja. Navedba ARSO (vir + čas izdaje) je ob vsakem opozorilu (15. člen ZDMHS).
- **Delovanje na TV:** `wakeLock`, tipka F ali dvojni klik = celozaslonski način, vsebina se na 3 minute premakne za 0,25 rem (zaščita OLED pred vžigom), ponovno nalaganje na ~6 h (nova različica strani). Mere so v rem (`html{font-size:min(100vw/120,100vh/67.5)}`: 1920 × 1080 = 16 px), vrstice imajo `min-height`; **nov blok mora v proračun višine 1080 px** (opozorila + glava + noga + 3 vrstice), sicer se vrstice odrežejo.
- **Preizkus:** Playwright z lažnimi odgovori workerja (1920 × 1080, 1366 × 768, 1920 × 1200; z opozorili in brez, vse odpove, stara meritev, sneženje, TV v tujem časovnem pasu): brez prelivov in napak v konzoli. **Živi odgovori workerja niso bili preizkušeni** (peskovnik): po objavi odpri `/tv/` na pravem TV-ju in preveri radar, ploščice in opozorila.
- **Viri podatkov in starejši televizorji (3. 12. 2026):** na prvem pravem televizorju je ostal napis »Nalaganje«, nato »Ni povezave z virom (omrežje)«: stran in zemljevid sta se nalagala, `workers.dev` pa ne (filter DNS ali star nabor korenskih certifikatov; vzroka iz daljave nismo ločili). Zato: (1) **`tv/tv.js` je ES5** (XHR + Promise, brez async/await, puščic, const/let, `Intl.hourCycle`, `AbortController`; ljubljanski čas po pravilih EU računa skripta sama, velikost `rem` nastavi skripta): ne dodajaj novejše sintakse; (2) podatki gredo **najprej prek `meteorec.si/tv-api/*`** (route v `wrangler.toml`, `TV_API_PATHS` v `worker.js`: izrecen seznam končnih točk, samo GET/HEAD, vse ostalo 404), nato pade skripta na `workers.dev` (`BASES`, `api()`, `base()`); nova končna točka na strani /tv/ = vnos v `TV_API_PATHS`; (3) značka na zaslonu pove vzrok izpada (»Ni povezave z virom (omrežje / časovna omejitev / HTTP …)«, »Napaka: … (tv.js:vrstica)«, »Skripta se ni zagnala«). **Vzrok izpada na Philips televizorju (3. 12. 2026): stran se je odprla po `http://meteorec.si/tv/` (domena ne preusmeri na https), `isAllowedOrigin()` pa je izvor `http://meteorec.si` zavračal s 403** (tudi same-origin prek Referer); zato sta `http://meteorec.si` in `http://www.meteorec.si` v `ALLOWED_ORIGINS` (podatki so javni). Route rabi pravico Cloudflare žetona **Zone → Workers Routes: Edit** za cono meteorec.si; brez nje `deploy-worker.yml` pade pri objavi in prejšnji worker teče naprej. Test: `tools/test_tv_api.mjs` (v `parity.yml`).
- **Ni narejeno:** luna, kakovost zraka, kamere, svetla tema, nastavitve prek `?` v naslovu (npr. kraj ali brez radarja).
- **Štiri variante podobe (3. 12. 2026, vedno temna tema; Filip izbere eno):** `/tv/aurora/` (steklene kartice čez barvne lise, dve koloni), `/tv/tipo/` (črna podlaga, brez kartic, velika tipografija, jantarni poudarek), `/tv/radar/` (zemljevid je ozadje celega zaslona, plošče ob robovih; `data-zoomw`, `data-shift`) in `/tv/merilniki/` (instrumentna plošča, JetBrains Mono, obročni kazalniki). Izvirna podoba `/tv/` ostane. **Logika je ena sama** (`tv/tv.js`, skupni slog `tv/tv-base.css`); varianta je samo HTML + CSS. **Pogodba ID-jev:** `stage, live, clock, date, warn, temp, obs-t, cond-i/t/s, tmin, tmax, tmin-t, tmax-t, v-/s-` (`feel, hum, wind, pres, rain, dew, uv, sun`), `arrow, map, rmsg, rt, rb, rsc, rtk, hchart, days, foot-r`; manjkajoči id tv.js tiho prezre (odklopljen element), zato lahko varianta kaj izpusti. `tv.js` poleg tega na `<html>` nastavi `--f-hum/wind/pres/uv/rain/temp` (deleži 0–1 za merilnike; lestvice 0–100 %, 0–50 km/h, 980–1040 hPa, 0–11, 0–30 mm po korenu, −15…35 °C), `--dir`, `--tcol`, `--uvcol`; obročni kazalniki so samo prikaz lege vrednosti, številka je podatek. `body[data-cols]` = število stolpcev ur. **Pravila iz izvirne strani veljajo za vse variante** (poštenost ob izpadu, MTR po datumu in ločeno, navedba ARSO, brez notranjih meritev, rem proračun 1080 px: preveri z opozorili in brez, 1920 × 1080, 1366 × 768, 1920 × 1200). Nova varianta = nova mapa `tv/<ime>/index.html`, ne kopija skripte. Preizkus: Playwright z lažnimi odgovori (enako kot za izvirnik); `top` v Merilnikih kaže 4 px preseganja črte besedila (pisava JetBrains Mono), na sliki nič ni odrezano.

## Vremenska kamera (`cam-worker/`, `cam/`, 11. 12. 2026)

Star Android telefon (Termux + Termux:API) vsakih 5 min posname sliko in jo pošlje workerju `cam-upload` (**ločen worker in ločen bucket R2 `meteorec-cam`**, ne `worker.js`). Namestitev, deploy in odpravljanje težav: `cam-worker/README.md`.

- **Worker** (`cam-worker/worker.js`, `wrangler.toml`; deploy ročno `npx wrangler deploy` iz mape, workflowa ni): `POST /upload` (glava `X-Cam-Token` == secret `CAM_TOKEN`, telo `image/jpeg` do 2 MB), `GET /latest.jpg` (max-age 60, ETag, 304), `GET /latest.json` (`updated`, `size`, `age_s`).
  **Brez secreta je nalaganje zaprto (503)**; žeton se primerja v konstantnem času in pred branjem telesa; telo se bere z mejo tudi brez `Content-Length`; sprejme samo JPEG (tip in začetni bajti). Arhiv `archive/YYYY/MM/DD/HHMM.jpg` po ljubljanskem času, brisanje po 30 dneh je **lifecycle pravilo bucketa** (`wrangler r2 bucket lifecycle add`), ne koda. CORS samo za `ALLOWED_ORIGINS` (`https://meteorec.si`; **`http://meteorec.si` ni dovoljen**: kdor stran odpre po http, vidi »Kamera trenutno ni na voljo«, glej opombo o `/tv/` zgoraj, da domena http ne preusmeri vedno).
- **Telefon ne sme poslati surove slike**: 12 Mpx posnetek je nad 2 MB (preizkus: 3 MB -> 413). `cam.sh` jo zmanjša (1600 px, kakovost 80), zasuka po EXIF in **izbriše EXIF (GPS lokacija v javni sliki)**; brez ImageMagicka pošlje izvirnik, a ga zavrne, če je nad mejo, in to zapiše v dnevnik. Nočni premor (22–5) je privzeto 20-min korak, ne izklop: stran pokaže »Kamera trenutno ni na voljo«, ko je slika starejša od 30 min, torej bi izklop pomenil vsako noč to sporočilo. **Termux nima paketa `tzdata`** (`pkg install tzdata` pade z »Unable to locate package« in zaradi tega se ne namesti nič), zato `local_hour()` v `cam.sh` ob manjkajočem pasu uro izračuna iz UTC po pravilih EU (samo za Europe/Ljubljana; preizkušeno proti `zoneinfo`, 2860 točk, 0 napak; `CAM_NOW_UTC` je samo za preizkus).
- **`cam/cam.js` + `cam.css`**: komponenta `[data-wxcam]` (okvir z `--wxcam-ar`, privzeto 4/3: brez CLS). Starost se šteje po uri STREŽNIKA (`age_s`), ne po telefonu obiskovalca; zastarela (> 30 min) ali nedosegljiva = »Kamera trenutno ni na voljo« in slike se ne prenese; anketira na 5 min samo ko je kartica blizu zaslona in zavihek viden (skrit element v preprostem pogledu ne naredi nobene zahteve); naslov slike nosi `?t=<čas posnetka>`. `DEFAULT_BASE` v `cam.js` in `CAM_URL` v `cam.sh` sta namerna podvojitev naslova workerja (poddomena računa je izpeljana iz glavnega workerja in ni bila preverjena z deployem).
- **Slika odloča tudi o »Možna megla« na naslovnici** (29. 12. 2026, `_poglejKamero()` v `app.js`, skill `naslovnica-podoba`): ob premiku telefona umeri `KAM_IZREZ`.
- **Smer:** kamera je obrnjena proti **jugozahodu (JZ)** (Filip, 13. 12. 2026); piše kot žig »Pogled proti JZ« levo zgoraj na sliki (`.wxcam-frame::after` v `cam.css`; v glavi kartice bi na telefonu prelomil vrstico) in v privzetem alt besedilu slike (`DEFAULT_ALT` v `cam.js`). Če telefon premakneš, popravi oboje.
- **Logotip in temperatura na sliki** (13. 12. 2026, Filip): prekrivna sloja v brskalniku (`.wxcam-brand` spodaj levo, `.wxcam-temp` zgoraj desno; slika v R2 se ne spremeni). Temperatura je **zunanja meritev IREICA1**, ki jo `app.js` v `applyObs()` objavi kot `window.__wxObs = {temp, t}` in dogodek `wx:obs` (`t` = čas meritve postaje); `cam.js` jo prikaže samo, če je mlajša od 30 min (`TEMP_MAX_AGE_MS`), sicer je ni (nikoli stara ali izmišljena vrednost). Samo ko je vidna živa slika; med časovnim zdrsom ju ni (posnetek ima lasten napis). Pogodbo `app.js` ↔ `cam.js` preverja `test_cam_night.py`. Po spremembi `app.js` minificirano različico naredi `minify-assets.yml` (po mergu); dokler je ni, temperature na sliki ni. **Ni narejeno:** logotip/temperatura vžgana v sliko (živo ali časovni zdrs).
- **Stanje:** kartica »Kamera na Rečici« je na naslovnici (12. 12. 2026) **v hero kartici, tik nad »Pokaži vse meritve«** (`.hb-cam` v `.hero-b`, mrežno področje `cam` med `day`/`met` in `more`, na ≥ 760 px razmerje 21/9; Filipova izbira); v preprostem pogledu je skrita (`display:none`, brez zahtev). Po spremembi mesta ali sloga: `npm run minify && node tools/critical_css.mjs`. **Ponoči je kartica skrita** (12. 12. 2026, Filip: nočne slike so črne): `cam.js` izračuna višino sonca za postajo (isti NOAA/Meeus kot `tools/sonce_horizont.py`, `sunAltitudeDeg()`), ko je pod mejo, nastavi `data-wxcam-night`, CSS jo skrije in **ne naredi nobene zahteve**; preverja vsako minuto, ob zori se pokaže in prične anketirati. **Meja je asimetrična** (Filip, 12. 12. 2026: »do 17:30 kaži sliko«): zjutraj (sonce se dviga) `DAWN_ALT_DEG` = −3°, ker so slike pred zoro črne, zvečer (zahaja) `DUSK_ALT_DEG` = −12° (konec nautičnega mraka; 12. 12. ob 17:28, poleti ob ~22:30), ker kamera z avtomatsko osvetlitvijo mrak še dobro posname; smer pove višina sonca čez 5 min. Meja je višina sonca, ne ura, ker se čas mraka čez leto spreminja. `data-night-alt` na elementu določi eno mejo za oba konca, `data-always` skrivanje izklopi. Ko je skrita, `style.css` (`:has(.hb-cam[data-wxcam-night])`) odstrani tudi mrežno vrstico `cam`, sicer ostane dodaten razmik. Telefon ponoči pošilja le na 20 min (`cam.sh`), zato stran čez dan kaže sliko, ponoči je ni. Test: `tools/test_cam_night.py` (JS proti Pythonu, v `parity.yml`), `test_cam_ui.mjs` (ura je lažna), mutacije `kamera: … [12.12.]`.
  **Temne slike in varuh (12. 12. 2026):** `cam.sh` po posnetku izmeri povprečno svetlost (ImageMagick, `DARK_MIN` = 12 od 255, `DARK_RETRIES` = 2, ponovni poskus zavrže prvi kader). Temne slike **ne pošlje** (stran bi pokazala črn kvadrat; ostane zadnja svetla slika, po 30 min »ni na voljo«); namesto nje gre `POST /upload` z glavo `X-Cam-Dark: <svetlost>` in brez telesa: worker slike ne shrani (ne `latest.jpg`, ne arhiv, zato temnih kadrov tudi v časovnem zdrsu ne bo), zapiše samo `seen.json`, `latest.json` pa nosi `seen`/`seen_age_s` (zadnji stik telefona) in `dark`. **Brez ImageMagicka se temne slike ne zaznajo** (gre ven kot prej). **Po objavi je treba worker `cam-upload` znova objaviti (`npx wrangler deploy`) in na telefonu posodobiti `cam.sh`**; stari worker glavo `X-Cam-Dark` zavrne (415). Varuh: `camera_health()` v `tools/check_freshness.py` (`freshness-watch.yml`) javi (1) telefon, ki ne javi ničesar > 3 h (`seen_age_s`), in (2) nobene svetle slike > 30 h (`age_s`); noč in zakrita leča zato ne sprožita napačnega alarma za »telefon«. Test: `tools/test_cam_sh.py` (lažna kamera in curl, ImageMagick, v `parity.yml`), `test_cam_worker.mjs`, `test_freshness.py`, 10 mutacij `kamera: telefon/varuh/temen signal`. `cam/cam.css` in `cam.js` sta v `ASSETS` v `update_asset_versions.py` (`?v=` pečat). Odstavek o kameri je v `zasebnost.html` (slika javna, arhiv 30 dni). Preizkus z lažnim workerjem je treba delati s `serviceWorkers:'block'`: `sw.js` strani sicer vzame zahteve mimo `page.route`. Kamera ne sme gledati v notranjost hiše ali na sosedovo dvorišče.
- **Testi:** `tools/test_cam_worker.mjs` (pravi `cam-worker/worker.js`, lažen R2; v `parity.yml`, 12 mutacij `kamera: …`), `tools/test_cam_ui.mjs` (ročno, Playwright, lažen worker in ura). Preizkušeno tudi z lokalnim emulatorjem R2 (`wrangler dev`) in `cam.sh` z lažnim `termux-camera-photo`.
  **Ni preizkušeno:** pravi Cloudflare R2 in lifecycle pravilo, pravi Termux na telefonu (kamera iz ozadja z ugasnjenim zaslonom, `termux-camera-photo` na konkretnem modelu, Termux:Boot). Po deployu in prvi namestitvi preveri `~/cam.log` (»OK … kB«), `GET /latest.json` in da `archive/` dobiva datoteke.
- **Časovni zdrs (13. 12. 2026):** `tools/build_cam_timelapse.py` + `.github/workflows/cam-timelapse.yml` (od 29. 12. 2026 ga sproži worker ob 02:18 in 03:18 UTC, `/health` → `dispatch_zdrs`; GitHubov cron 02:20 je zamujal 6–7 ur in je rezerva; poskusi zadnje tri zaključene dneve, nič se ne commita) iz arhiva R2 sestavi `timelapse/YYYY-MM-DD.mp4` (Pillow doda uro in datum, ffmpeg H.264 `yuv420p` `faststart`, temne slike < 12/255 zavrže, dan z < 12 svetlimi slikami se preskoči) in ga naloži nazaj. **Worker dobi tri admin poti z LOČENIM žetonom `CAM_ADMIN_TOKEN`** (`/admin/day`, `/admin/archive`, `PUT /admin/timelapse`; brez secreta 503; žeton telefona `CAM_TOKEN` jih NE odpre in admin žeton ne odpre `/upload`: kdor ukrade telefon, ne more brati arhiva) ter javni `/timelapse.json` in `/timelapse/DATUM.mp4` z Range (206/416; brez Range iOS ne predvaja). `/admin/archive` sprejme samo ključe `archive/LLLL/MM/DD/HHMM.jpg`. **Nastavitev je ročna:** `wrangler secret put CAM_ADMIN_TOKEN` + `wrangler deploy`, GitHub secret `CAM_ADMIN_TOKEN`, `wrangler r2 bucket lifecycle add meteorec-cam timelapse-30d timelapse/ --expire-days 30`, prvi zagon ročno (`workflow_dispatch`); brez secreta na GitHubu tek pade (rdeč, namerno). Kartica (`cam/cam.js`): ko je v vidnem polju, enkrat prebere `/timelapse.json` (največ na 6 h, ob napaki na 10 min), gumb »Časovni zdrs« je prekrit znotraj okvirja (brez CLS), `<video>` se ustvari šele po kliku (muted, loop, `object-fit: contain`: okvir ostane 21/9 oz. 4/3, stran se ne premakne), naslov videa se sestavi iz datuma (polje `url` se ne uporablja), ponoči se video zapre, v skritem zavihku ustavi, ob `prefers-reduced-motion` se ne zažene sam. Varuh (`camera_health()`): vrstica »Kamera: časovni zdrs« samo, ko je vsaj en dan v seznamu; alarm, če od konca najnovejšega dneva mine > 72 h. Testi: `test_cam_worker.mjs` (admin, Range), `test_cam_timelapse.py` (pravi ffmpeg in Pillow, lokalni HTTP strežnik; v `parity.yml` z namestitvijo ffmpeg, v CI brez njega pade), `test_cam_ui.mjs` (pravi H.264 v Chromiumu), `test_freshness.py`; 42 mutacij `[13.12.]`. **Ni preizkušeno v živo:** pravi R2 (`list`, `get` z `range`), tek v GitHub Actions, ffmpeg na runnerju. Ob preskoku lažne ure v UI testu uporabljaj `fastForward`, ne `runFor` (pri `runFor` se v isti seriji sproži tudi 10-s rok prenosa in prekine zahtevek).
- **Ni narejeno:** pot na lastni domeni (kot `meteorec.si/tv-api/*`), če `workers.dev` na kakšnem omrežju ni dosegljiv; FB/IG objava slik ali posnetkov (nova vrsta vsebine: po pregledu); prenos posnetka za deljenje (gumb »Prenesi«).

## MeteoGasilec v novem okviru (29. 12. 2026)

- V vrhu strani je velika vrednost **uradno opozorilo ARSO**, FWI z lestvico je desno in je označen kot naš izračun. Vrstnega reda ne obračaj.
- Ure na `/meteogasilec/intervencija/` so ljubljanske (prej UTC zaradi `toISOString()`): v JS uporabi `Gasilec.hm()`.
- Emoji ostanejo samo v besedilu briefinga (gre v SMS in Viber), na strani so ikone iz sklada.
