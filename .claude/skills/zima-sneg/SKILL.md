---
name: zima-sneg
description: Zimske strani in sneg: /zima/*, meja sneženja, žled, poledica, snežna karta, vreme v gorah, zimska opozorila na telefon, dežemer in taljenje snega (precipMelt), winter_engine.py, zima-forecast.yml. Uporabi pri delu na zimskih straneh in snegu.
---

# zima-sneg

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Zimska opozorila na telefon (29. 10. 2026)

Štiri ocene (**poledica**, **sneg v dolini**, **žled**, **nad meglo**) imajo isti gradnik »Opozorilo na telefon« kot strani »vreme za …« (razdelek »Strani »vreme za …« in migrena«, opozorila po ocenah).
Obiskovalec si sam izbere raven in dan (danes/jutri), worker pa obvestilo pošlje enkrat na pravilo in ciljni dan. Gradnik je na `/zima/poledica/`, `/zima/meja-snezenja/`, `/zima/zled/` in `/zima/nad-meglo/`; hub `/zima/` ima povezave nanje.

- **Ocene piše Python, worker jih samo bere.** `zima_ocene()` v `tools/generate_zima_page.py` iz `data/winter-data.json` (`black_ice_outlook`, `freezing_rain`, `snow_line.daily`, `fog.daily`) zapiše `data/zima-ocene.json`
  (`write_zima_ocene()`, v koraku `zima-forecast.yml`, isti `git add`). **Ločena datoteka od `data/vsakdan-ocene.json`**, ker ju pišeta različna workflowa (`astma-forecast.yml` je bil ukinjen prav zaradi dvojnega pisanja).
  Worker (`_oceneData()`) obe datoteki združi in **svežino presoja po strani** (36 h od `generated` datoteke strani): zimska stran, ki je poleti ni, ne zavre ostalih, stara stran ne sproži ničesar.
- **Ravni** (`ZIMA_ALERTS`): poledica in žled nizko/srednje/visoko (kot na straneh); sneg po dnevni količini novega snega v dolini (`SNEG_CM_BANDS`: od 0,2 / 1 / 5 cm; model, ne meritev, postaja snega ne meri);
  nad meglo po zgornji meji jutranje inverzije (`MEGLA_TOP_BANDS`: do 500 m, 500–900 m, nad 900 m). Razlog v obvestilu so meja megle in vrhovi nad njo (Golte, Menina planina, Smrekovec, Raduha, `elevation_m ≥ 1000`).
  Ponoči (22–7) se ne pošilja; ocena za »jutri« je dnevna, ne samo jutranja (poledica je najslabša čez dan in kraje).
- Sprožitev je po **dnevni oceni**, ne po uri: obvestilo »jutri raven visoko« lahko pride že popoldne ali zvečer prej, ko ga model prvič napove. Če se napoved obrne, drugega obvestila ni (stanje je po ciljnem dnevu).
- Naročnine in pravila so v `push/ocene-subs.json` (skupaj z ostalimi stranmi, največ 5 pravil na napravo). `zasebnost.html` zimske strani omenja.
- **Nova zimska ocena** = vnos v `ZIMA_ALERTS` + izračun v `zima_ocene()` + `with_alert()` v `main()`. Test: `tools/test_zima_alarm.py` (pragovi, razlogi, možnosti obrazca ↔ ravni, veljaven JS), `tools/test_ocene.mjs` (združitev datotek in svežina po strani); mutacije v `mutation_check.py`; vrstica v `REGISTER` (`check_freshness.py`).
- **Ni narejeno:** zgodba/FB kartica za »nad meglo« (jutranje teme zgodbe imajo stroga časovna okna, glej dnevno zgodbo), napoved po urah za poledico (ocena je dnevna).

## Zimske strani po SEO raziskavi (25. 11. 2026)

Povzetek in stanje po prioritetah: `docs/seo-zima-sneg-2026-27.md` (obsegi iskanj so OpenRush ocene, ne GSC). Test: `tools/test_zima_seo.py` (v `parity.yml`, 3 mutacije).

- **»Meja sneženja« je ničta izoterma − 250 m** (`winter_engine.snow_line_from_freezing_level()`, ne pod 0 m). Do 25. 11. 2026 je `current_line_m`/`forecast_24h_m`/`daily.line_m` nosil surovo izotermo, čeprav so stran, FAQ in snežna karta trdili 250 m nižje (Snegofili so odmik že imeli). Zanesljivost (`confidence`) se še računa iz premika surove izoterme (`CONF_SWING_*`). Konstante `SNOW_OFFSET_M`, `SNOW_MIX_HALF_M`, `CONF_SWING_*` v `generate_zima_page.py` so namerna podvojitev (test). Po deployu poženi `zima-forecast.yml`; pred tem so strani še na starih številkah.
- **Razmejitev namenov (kanibalizacija 14. 11.):** `/zima/meja-snezenja/` = do katere višine sneži v dolini; `/zima/snezna-karta/` = kje po Sloveniji in koliko novega snega (opis ne vsebuje »meja sneženja«); `/snegofili/` = sneg v Alpah, kamere, izmerjena odeja; `/vreme-v-gorah/` = vreme Golte in vrhovi; hub `/zima/` ima usmerjevalnik »kaj iščete?«. Nova zimska stran z istim namenom = najprej razmejitev.
- **Snegofili FAQ** se izriše brez ubeganja (odgovori smejo vsebovati `<a>`); v njih ne uporabljaj `<` in `&`.
- **`/vreme-v-gorah/` blok »Sneg na Golteh«** je iz `data/snegofili.json` samo, če je posnetek mlajši od 36 h; korak v `zima-forecast.yml` je zato PO Snegofilih. Golte nimajo kamere v naših podatkih: strani »Golte kamera« ne delaj brez vira.
- **Ni narejeno:** strani smučišč (ni podatkov o podlagi in odprtosti), stran z kamerami, samostojna stran »višina snega« (odločitev v docs).
- **GEO/SEO pregled 28. 11. 2026 (zima):** (1) **`dateModified`**: `seo.webpage_schema(..., date_modified=)` ga piše za hub `/zima/` in 7 podstrani (`_dm(data)` = lokalni datum `generated_at` iz `winter-data.json`), `/vreme-v-gorah/`, `/snegofili/`, `/jutro-v-dolini/` (isti vir) in `/zima/poraba-drv/` (zadnji dan z meritvijo). **Datum je čas nastanka podatkov, ne zagona generatorja; brez podatka ga ni** (ne ugibaj). `/sonce-v-dolini/` in ročno generirane strani ga nimajo (vsebina je statična; `date_published=TODAY` pri `/zima/snezna-karta/` je znana nedoslednost). (2) **`geo_audit.py` `FRESHNESS_PAGES`** zdaj vsebuje zimske strani (prag 2 dni, `poraba-drv` 3): 26. 11. sta bili strani 2 dni stari brez opozorila. (3) **`lastmod` v `sitemap.xml`**: `tools/sitemap_lastmod.py` (korak v `zima-forecast.yml` pred commitom, samo naprej, samo strani z `dateModified`) in `core_sitemap_entries()` (prednost `dateModified` strani); prej ga je pisal samo `wire_all()` ob objavi članka, zato je bil pri dnevnih straneh več dni star. (4) **Meja sneženja `0 m` je spodnja omejitev** (izoterma − 250 m, ne pod 0 m): `line_phrase()` v `generate_zima_page.py` piše »v nižinah (0 m n. m. ali nižje)« in opis strani »sneži lahko do dna doline«, ne »pri 0 m«. (5) **`llms.txt` je ročno vzdrževan** in `geo_audit.py` ne preverja, da so v njem vse strani iz `CORE` (samo da povezave obstajajo): ob novi zimski strani dopiši vnos. Test: `tools/test_zima_seo.py`, `test_sitemap_lastmod.py`, 4 mutacije (`[28.11.]`). Po deployu poženi `zima-forecast.yml`, da strani dobijo `dateModified`.

## Sneg po Sloveniji v HTML (`tools/sneg_slovenija.py`, 21. 12. 2026)

GSC: »meja sneženja« (1.293 prikazov, 5 klikov) išče Slovenijo, stran pa je imela samo dolino. En modul piše besedilo in tabele za tri strani, namen strani ostane ločen:
`/zima/meja-snezenja/#slovenija` (meja po slovenskih točkah), `/zima/snezna-karta/` (»Na kratko« nad karto), `/snegofili/` (izmerjena odeja po postajah ARSO).

- Prva dva sta **model** iz `data/snegofili.json`; `snegofili_data.py` zato v `zima-forecast.yml` teče PRED stranmi `/zima/`. Posnetek, starejši od 36 h, se ne prikaže.
- Tretji je **meritev**: `data/arso-snow-slo.json` piše `log_arso_snow_live.py` (`arso-snow-live.yml`), vse slovenske postaje; prazno polje ne izbriše prejšnje meritve, starejša od 36 h izpade. Brez datoteke velja `arso-snow-live.csv` (okolica Rečice).
- Snegofili se zgradijo enkrat na dan, zato ima vsaka vrstica uro meritve. Test: `tools/test_zima_seo.py`, razdelek 8c.

## Žled (`/zima/zled/`, 7. 10. 2026)

Ideja po neurje.si (njihova stran o žledenju in sondaži). Naša je ločena od `/zima/poledica/`:
poledica je sevalno ohlajanje cestišča, **žled je dež, ki zmrzuje**.

- `freezing_rain_hour()` v `winter_engine.py`: pojav je samo, če so HKRATI izpolnjeni mraz pri
  tleh (≤ 0 °C), topla plast (≥ 0,5 °C na 925 ali 850 hPa) in ≥ 0,1 mm/h; ≥ 0,5 mm/h = visoko.
  Brez tople plasti pada sneg, brez mraza dež ne zmrzuje. Rezultat: `winter-data.json` →
  `freezing_rain` (raven 48 h, ure, 7-dnevni pregled, lasten `generated_at_local`).
- **Modelski pokazatelj, ne napoved žleda**: ne pove debeline ledu, ne zajame lokalnih razlik
  v dolini; stran to pove in napoti na ARSO. Pragovi so podvojeni v `generate_zima_page.py`
  (`FR_*`), besedilo na strani jih navaja — `tools/test_freezing_rain.py` preverja usklajenost.
- Sondaža Ljubljana je **slika ARSO, vdelana z navedbo vira** (15. člen ZDMHS); če ARSO naslov
  spremeni, slika odpade (`ARSO_SOUNDING_IMG`). Sondaža je za Ljubljano, ne za Rečico.
- Neurje.si iz tega ni prevzet: besedilo je naše, slike njihove nismo uporabili.

## Vreme v gorah (`/vreme-v-gorah/`, 7. 10. 2026)

Ideja po neurje.si (»Napoved za gore«). Podatke računa `compute_mountains()` v `winter_engine.py`
za `HIGH_POINTS` (Golte, Menina planina, Smrekovec, Raduha) → `winter-data.json` → `mountains`
(`generated_at_local` + `peaks`); stran piše `tools/generate_gore_page.py` v koraku `zima-forecast.yml`
(brez lastnega API-ja, kot `generate_zima_page.py`).

- **Ocena na višini, ne meritev, ne uradna gorska napoved.** Temperatura: gradient iz Rečice (kot povsod);
  veter: linearna interpolacija med 10 m in nivoji 925/850/700 hPa po geopotencialni višini
  (`ridge_wind_kmh`; `wind_speed_<hpa>hPa` je zato v `fetch_open_meteo`); občutena temperatura:
  vetrno hlajenje (Environment Canada, samo ≤ 10 °C in > 4,8 km/h). Model ne vidi terena: grebeni so
  vetrovnejši, padavine so dolinske brez orografskega ojačanja — stran to pove. **Ne dodajaj ocen
  nevarnosti ali priporočil za ture** brez meritev na vrhu.
- Višine vrhov so preverjene (glej opombo pri `HIGH_POINTS`); Open-Meteo Elevation jih zravna, zato jih
  ne jemlji iz DEM.
- Test: `tools/test_gore.py`. Stran je v `CORE`, `llms.txt` in na hubu `/zima/`.

## Dežemer in taljenje snega (`precipMelt`, 27. 11. 2026)

Dežemer IREICA1 je prekucni in **neogrevan** (Filip): sneg ob ≤ 0 °C obleži v lijaku (0,0 mm), nato ga čez uro ali več stali toplejši zrak ali sonce in zapiše kot »dež«, ko nič ne pada
(26. 11. 2026: ob 6–13 h 0,0 mm kljub rasti odeje z 9 na 17 cm, ob 14–17 h 1,7 mm pri 0,6–0,7 °C in soncu; Filip potrdil, da je bilo suho). Isto velja za ivje/slano v lijaku ob prvem jutranjem soncu (0,3–0,5 mm).

- **`tools/melt_precip.py`** razvrsti ure s padavinami v `precip` / `melt` / `uncertain` (serija zaporednih ur, vrzel do 1 ure ne prekine). `melt`: nobena ura serije ni ≥ 1,5 °C (`LIQUID_T`), v prejšnjih 12 h je temperatura padla na ≤ 0,5 °C (`COLD_T`, hladen lijak) IN je v seriji sonce ≥ 10 W/m² (`SUN_MIN`).
  `uncertain` (osamljen drobec ≤ 0,5 mm ponoči pri ledišču) se NE šteje za taljenje. Nočne padavine ob 0…1,5 °C (moker sneg se tali sproti) so `precip`. **Pragovi so presoja iz nekaj dogodkov, ne umerjeni**; edino preverjanje je 26. 11.
- **`precipMelt` v `history.json`** (mm, del `precipTotal`, ne dodatek) piše `update_history.py` iz 5-min podatkov (`hours_from_ecowitt()`: prirastki kumulative `rainfall.daily`, ne max−min po uri; en dan pred mesecem je samo kontekst). `precipTotal` se ne spreminja (rekordi, arhiv, članki).
  **Polje manjka = ni izračunano** (dnevi pred uvedbo, ERA5, dnevi z < 20 urami meritev, ročno postavljen seštevek); 0 = izračunano, brez taljenja. Zapis dneva se pri vsakem teku povozi, zato polja ne piši ločeno od `update_history.py`.
  Ecowitt ima 5-min ločljivost samo ~90 dni nazaj: za backfill poženi `update-history.yml` z mesecem (`month=2026-10`, `2026-11`).
- **Prikaz:** dnevna stran arhiva (`gen_daily_pages()`) ima vrstico »od tega taljenje snega v dežemeru« (samo ≥ 0,1 mm). **Stran starega meseca se ne prepiše brez `force`** (`gen_daily_pages` preskoči obstoječe), zato strani iz oktobra (27. in 28. 10.) vrstice ne dobijo sama; `generate-seo-pages.yml` nima vhoda `force`, skripta `--force` pa prepiše vse dnevne strani (velik commit), zato ga ne poganjaj zaradi dveh dni. Dnevi v tekočem mesecu se prepišejo vedno.
- **Ni narejeno:** ploščica »Padlo danes« in mesečna tabela, FB/IG, `export_dataset.py`/Zenodo CSV (nimajo stolpca), zgrešene padavine (sneg, ki nikoli ni prišel v dežemer: odeja 9 → 17 cm, dežemer 1,7 mm), obravnava ob ledišču v MTR/`/tocnost-napovedi/` (padavine postaje so tam še vedno surove).
  Test: `tools/test_melt_precip.py` (v `parity.yml`), `validate_history.py` preveri `precipMelt ≤ precipTotal`.

## Snežna karta (`/zima/snezna-karta/`, 20. 10. 2026)

**Generalka na sintetični zimi (29. 10. 2026):** `tools/test_winter_scenario.py` (v `parity.yml`) podtakne `winter_engine.fetch_open_meteo()` sintetično
napoved (topel začetek → snežna fronta → žled → mraz), požene pravi `main()` in generatorje strani v kopiji repozitorija ter preveri smer izračunov
(meja sneženja, sneg po pasovih, žled, poledica, gore) in da v strani ne pride `None`/`NaN`. `tools/test_snezna_karta.mjs` (ročno, Playwright) požene
`karta.js` v brskalniku na sintetičnem `/sneg-karta.json`. Našel je napako: ura, za katero ICON-D2 nima podatka (sega 48 h od svojega teka), je
pisala »model nikjer ne napoveduje sneženja« -- zdaj »za izbrano uro model nima podatkov«. Živega Open-Meteo odgovora to še vedno ne nadomešča.

Ideja po Neurje.si »Snow Map« (sneženje po urah, meja sneženja, skupni novi sneg na eni karti). Izvedba je naša, po vzorcu `/primerjava-modelov/`:

- `worker.js` `/sneg-karta.json` (`_snegKarta()`): mreža 0,1° (ista geometrija kot `MK_*`), **ICON-D2** prek Open-Meteo, urno do +48 h: `sn` (sneženje, enota 0,1 cm), `ln` (meja sneženja, enota 10 m), `z` (višina modelske celice). KV `sneg_karta_v1`, 3 ure (skupni rok kart, glej skill `modelske-karte`; obvestilo »sneži« zato sprejme karto do 4 ur, `SG_SLO_MAX_AGE_MS`); endpoint ob klicu ne dela zapisa.
- Meja sneženja = `freezing_level_height` − `SK_SNOW_LINE_OFFSET_M` (250 m) — namerna podvojitev `SNOW_LEVEL_OFFSET_M` iz `winter_engine.py`, preverja `test_parity.konstante_workerja`.
- `tools/generate_snezna_karta_page.py` piše samo besedilo/FAQ in JS; vse številke se računajo v brskalniku (skupno = vsota ur od zdaj do izbrane ure). Od 21. 12. 2026 ga poganja `zima-forecast.yml` (prej ni bil v nobenem workflowu in prenova z 25. 11. ni bila nikoli objavljena).
- **Ni uradna napoved in ni višina snežne odeje**; mreža 0,1° ne razloči dolin in pobočij — stran to pove. Brez podlage z imeni krajev in brez zooma (Neurje.si ima C-LAEF 1 km + MapTiler); nadgradnja bi bila Leaflet kot na `/meteogasilec/karta/`.
- **Živega Open-Meteo odgovora ob pisanju ni bilo mogoče preizkusiti** (peskovnik brez dostopa): JS je preizkušen na sintetičnih podatkih. Po deployu workerja preveri `/sneg-karta.json` (oblika `hourly.snowfall`/`freezing_level_height` ob `models=icon_d2` z eno samo vrsto modela).
- Koda je v skupnih datotekah `zima/snezna-karta/karta.js` in `karta.css` (piše jih generator, `?v=` datum); isti JS poganja stran in **vdelano karto na vrhu `/zima/`** (`#sk-app` z `data-compact`/`data-view`/`data-hours`; hub jo vdela prek `snow_map_assets()` v `generate_zima_page.py`). Ne podvajaj JS-ja v hub.
- **Animacija in podlaga (24. 11. 2026, po Neurje.si-jevi »Animaciji sneženja«; Filipova izbira: interaktivno na strani, ne video):** gumb ▶ vrti napoved z `requestAnimationFrame` (`play()` v JS, hitrost ×1/×2/×4 ur na sekundo), med urami se polje **linearno prehaja** (`fieldAt()`; kjer ena od ur nima podatka, tudi vmesna nima), prekrivni sloj se riše iz **bikubično interpoliranega** polja (`sample(…, soft)`, Catmull-Rom, vrednosti v središčih celic ostanejo) na 6-kratni gostoti mreže, barvna lestvica je zvezna (`ramp()`; mejniki in enote kot prej, barve so svetlejše zaradi temne podlage). Na sliki so ura (po 5 min), datum, oznaka vira (»ICON-D2, modelska napoved, ne meritev«), kraji (14, `CITIES`; Murska Sobota samo od 600 px širine zaradi ure) in časovnica z dnevi (dotik časovnice = preskok); v celozaslonskem načinu (`⛶`, ni na iPhonu, kjer element ne podpira fullscreen) dotik predvaja/ustavi. **Gradivo za FB/IG je posnetek zaslona ali zaslonski posnetek predvajanja**: ura in vir sta zato na sliki. Izris je še vedno 0,1° (okoli 8 × 11 km): gladko gibanje ni večja natančnost in stran to pove.
- **Relief (`zima/snezna-karta/relief.webp`, 1360 × 600, ~50 kB)** je temno senčena podlaga v ISTEM okvirju kot mreža workerja (lon 13,3–16,7, lat 45,4–46,9): enkraten, ROČEN `python3 tools/build_snow_relief.py` (`pip install tifffile imagecodecs`, Copernicus GLO-30 z AWS, 8 ploščic ~150 MB, 28 s); izhod je commitan. **Če se okvir mreže (`MK_*` v workerju) spremeni, relief ne ustreza več in ga je treba zgraditi znova.** Podlaga je samo prikaz; licenčna navedba (Copernicus DEM, © DLR / Airbus) je v opombi pod karto. Brez slike (nalaganje ne uspe) karta deluje na ravni temni podlagi. **Koda je v `JS_SRC`/`CSS_SRC` v `generate_snezna_karta_page.py`, ne v `karta.js`**: ta datoteka se vsakič prepiše (`write_assets()`).
- **Test:** `tools/test_snezna_karta.mjs` šteje pobarvane točke PREKRIVNEGA sloja prek `data-px` na platnu (podlaga je pobarvana povsod, kanal alfa ne pove nič), preveri relief (`data-rel`), predvajanje, premor in da ročna izbira ure ustavi predvajanje. Ob spremembi izrisa poženi tudi pregled z živim odgovorom (`curl …/sneg-karta.json`, Playwright, posnetek `.sk-map` pri 390 in 1200 px). **Ni narejeno:** izvoz v MP4/WebM iz brskalnika (MediaRecorder), animacija ločljivosti 2,5 km (GeoSphere AROME iz razvojnega okolja ni dosegljiv), 15-minutni koraki (model je urni).
- Stran je v `CORE`, `llms.txt` in na hubu `/zima/`.


## Božični časovni stroj (`/bozicni-casovni-stroj/`, 22. 12. 2026)

Interaktivna karta snega 25. 12. ob 7. uri od 1961 (ideja: časovni trak ARSO). Namen je ločen od `/bela-recica/` (napoved za letos).

- **Letna rutina (ročno):** ko ARSO objavi novo karto, `python3 tools/build_bozic_karte.py` (prebere razrede iz barv PNG v mreži 1 km → `karte.json`), popravi `MODIFIED` in zadnji odgovor FAQ v `tools/generate_bozic_page.py`, nato ga poženi. Nov okvir ali paleta slike = skripta se ustavi. 22. 12. 2026 karte za 2025 še ni bilo.
- **Karte do 2013 so gladke, od 2014 upoštevajo relief.** Deležev pred in po 2014 se ne primerja. Gladke karte v dolinah kažejo preveč snega (1981–2010: Rečica 63 % po kartah, 30–40 % po ARSO-vi verjetnostni karti; Bovec 100 % proti 30–40 %). Stran zato pokaže obe številki in opozorilo (`OVER`), kviz take kraje izpusti. **Številke s teh kart za našo dolino ne uporabljaj v člankih brez te opombe.**
- Bel božič je tu ≥ 2 cm (0–2 cm ima na kartah isto barvo kot kopno), verjetnost ARSO pa je za ≥ 1 cm.
- `stroj.js`/`stroj.css` sta ročno pisana; po spremembi poženi generator (`?v=`). Test: `tools/test_bozic.mjs` (v `parity.yml`). OG slika: `og/bozicni-casovni-stroj.jpg`.


## Božiček nad Slovenijo (`/bozicek/`, 23. 12. 2026)

Igra za sveti večer: 3D let nad reliefom Slovenije (WebGL), 292 krajev od 18.00 (Hodoš) do 24.00 (Kredarica); vreme je napoved Open-Meteo.

- **Ure v `bozicek/let.json` so po objavi zamrznjene** (ljudje jih delijo); `bozicek_let.py --pot` poženi samo za novo leto. Brez argumenta skript osveži samo `vreme.json` (`bozicek-vreme.yml`, 23. in 24. 12.; GitHub cron zamuja, zato ga 24. 12. popoldne poženi ročno).
- `prizor.js` je čista funkcija stanja: stran, slika za deljenje, OG in MP4 rišejo isto. `let.js`/`let.css`/`prizor.js` so ročno pisani; po spremembi poženi `generate_bozicek_page.py` (`?v=`).
- `teren.webp`/`visine.webp` sta enkratna (`build_bozicek_relief.py`, sneg po meritvah ARSO 23. 12. 2026). `OKVIR` in `HMAX` sta namerno podvojena (preverja `tools/test_bozicek.mjs`, v `parity.yml`).
- **Vprega (prenova 23. 12. 2026):** Božiček, sani in jeleni so sličice iz 3D-modelov Grab3D (CC0, narejeni z umetno inteligenco): `jeleni.webp` (12 sličic galopa) in `sani.webp` (6 sličic mahanja), izriše jih `tools/bozicek_vprega.py` (enkratno, Blender `bpy`; modelov ni v repozitoriju). Skripta zapiše tudi `JEL`/`SANI` v `prizor.js`; ročno ju ne popravljaj. Po menjavi sličic poženi generator (`?v=`), `--og` (in `tools/bozicek_pasica.mjs`, če je pasica na naslovnici).
- Posnetek: `tools/bozicek_video.mjs` (montaža v `bozicek_video.html`); programski WebGL rabi okoli 1 s na sličico, zato snemaj po kosih in jih združi z ffmpeg.
- **Kapa na logotipu in pasica na naslovnici** (23.–25. 12. 2026) sta odstranjeni 26. 12. 2026 (bloki `BOZIC-GLAVA/KAPA/PASICA` v `index.html`, `pasica.webp`, `vprega.webp`). Za naslednji december ju vzemi iz git zgodovine (`git log -S BOZIC-PASICA -- index.html`), popravi datume in postavi pasico pod hero kartico. `/logo.svg` ne menjaj: predpomnjen je za leto dni, zato ima `/bozicek/` svoj `logo-kapa.svg`.
- Naslednje leto: datumi so vpisani v `let.js` (`VZLET`), `bozicek_let.py`, generatorju in cronu.
- **Glasba** (`bozicek/glasba.mp3`, 23. 12. 2026): Čajkovski, Ples sladkorne vile, izvedba Kevin MacLeod, CC BY 3.0 (vir: Wikimedia Commons, `Dance of the Sugar Plum Fairies (ISRC USUAN1100270).mp3`; uvod skrajšan na 2 s, +5 dB, 112 kb/s). Navedba avtorja in licence v opombi strani je obvezna. Naloži se šele ob kliku, v ozadju se ustavi. Sintetični zvončki so umaknjeni (Filip: »grozna je«); zvoka ne računaj v brskalniku.

## Živi relief (`/zivi-relief/` in kartica `#relief-card` na naslovnici, 22. 12. 2026)

Osenčen relief doline (180 prerezov, Copernicus GLO-30), obarvan po modelski temperaturi na višini; svetla točka je živa meritev IREICA1.

- **Sklepi so iz `winter_engine.py`** (inverzija, ničta izoterma, meja sneženja), `tools/build_relief_napoved.py` jih zapiše v `zivi-relief/napoved.json`; `relief.js` samo interpolira in riše. Megla je sklep (rosišče, veter, inverzija), pragovi niso preverjeni z opazovanji; meja je lahko nižja kot na `/zima/nad-meglo/` (ustavi se pri prvi plasti, toplejši od dna).
- **`relief.js` in `stage.css` sta skupna strani in kartici** (`data-compact`: samo trenutna ura, meritev iz `window.__wxObs`, brez lastnih klicev API-ja; naloži ju `loadRelief()` v `app.js` šele blizu zaslona). Cloudflare ju hrani leto dni: po spremembi poženi `python3 tools/generate_zivi_relief_page.py` (pečata `?v=` na strani IN v `index.html`), sicer `test_relief.py` pade. **Novega naslova `?v=` ne odpiraj, dokler `pages build and deployment` ni končan:** 22. 12. 2026 je prezgodnji `curl` v eno Cloudflarovo vozlišče za leto dni shranil staro kodo pod novim pečatom (rešitev: nov pečat).
- **Izris (prenova 22. 12. 2026; prej 105 barvnih črt, Filipu preveč):** `prepare()` izračuna senco pobočij, `raster()` za vsako točko platna enkrat (ob velikosti odra) zapiše višino, razdaljo in senco, `draw()` na uro samo prebarva (barva po višini × senca, zračna perspektiva, megla po poti pogleda, bela meja). Na sliki je samo ena črta: ničta izoterma oziroma meja sneženja; plastnic ne dodajaj. Slika za Facebook (`build_meteorec_cover.py`) ostaja črtna.
- Dnevno v `zima-forecast.yml` (`continue-on-error`). Datoteka ima 54 ur; brez osvežitve stran pove, da je napoved zastarela, relief je takrat siv.
- **Drugi kraji (22. 12. 2026, `?kraj=luce`):** Mozirje, Nazarje, Ljubno, Gornji Grad, Luče, Solčava. Smeri pogleda in vrhovi so v `tools/relief_kraji.py`, reliefi v `relief-<id>.json` (naložijo se šele ob izbiri), napoved v `napoved-kraji.json` (en klic Open-Meteo za vse, temperatura pri tleh na višini kraja; izpad ne ustavi Rečice). Polna točka = meritev samo na Rečici in v Gornjem Gradu (DRSI), drugod votla = model. Arhivska primera sta samo za Rečico. Krajevne strani in `/vreme-recica-ob-savinji/` imajo povezavo na svoj kraj (`relief_link()` v `generate_seo_pages.py`). Canonical ostane `/zivi-relief/`; ločenih strani po krajih ni. Nov kraj ali druga smer = vnos v `POGLEDI` + ponoven `build_relief_lines.py`.
- `relief*.json` so enkratni (`tools/build_relief_lines.py`, ročno; `imagecodecs` namesti s `pip install --only-binary :all:`). `primeri.json` sta resnična dneva. OG slika `og/zivi-relief.jpg` je ročni posnetek primera 3. 12. 2026 (osveži ga ob spremembi izrisa).
- Barvna lestvica se prilagodi prikazanim 24 uram: iste barve ob različnih dneh ne pomenijo iste temperature.

## Snežak (`/snezak/`, 25. 12. 2026)

Kraj, višina, lega in dan → kdaj snežaku po napovedi pade glava in kdaj se stopi (povod: svetovni dan snežaka, 18. 1.).

- **`snezak/model.js`** je edini izračun (stran, besedilo, test, video): energijska bilanca treh kep 4 : 3 : 2, 420 kg/m³ (sonce, nebo, topel zrak in veter, vlaga, dež, nočna hladna zaloga). `glava` = glava izgubi polovico premera, `vse` = spodnja kepa izgine. `razpon()`: ±0,8 °C prvi dan do ±3 °C na koncu, gostota, albedo, veter. **Ni umerjen na pravih snežakih**; stran to pove in prosi bralce za slike. Ko pridejo, umeri `RHO`, albedo in prag `glava`, ne besedila.
- **Napoved:** `snezak/vreme.bin` (`tools/snezak_vreme.py`, Open-Meteo 16 dni po 3 h, vrednosti po poljih skupaj zaradi stiskanja v gitu), `snezak-vreme.yml` enkrat na dan od novembra do marca; sezona je vpisana v cronu in v `check_freshness.py`. Isti tek zgradi stran in `danes.json`. Zunaj sezone stran pove, da napovedi nima.
- `prizor.js` je čista funkcija stanja (WebGL, brez knjižnic), `snezak.js` stran, slika za deljenje in padavine. Po spremembi poženi `generate_snezak_page.py` (`?v=`). Višina krajev in obzorje: `kraji.json` (`build_snezak_kraji.py`, enkratno).
- **»Snežak iz novembrskega snega«** in video sta izračun iz izmerjenih zunanjih ur (`tools/snezak_video_vreme.json`), ne opazovanje. Ob spremembi modela popravi `snezak/preizkus.json` (test pade, če se ne ujema).
- Test: `tools/test_snezak.mjs` (v `parity.yml`). Objave: `docs/fb-snezak.md`. Stran ne preverja, ali je pri bralcu sneg.

## Vincenc (`/vincenc/`, 25. 12. 2026)

Pregovor »Če na Vincenca sonce sije, se dobro vino v čaše vlije« na 60 letnikih; 3D kozarec, »Kakšen letnik ste?« s sliko za deljenje, napoved za 22. 1.

- **Ocene letnikov veljajo samo za Podravje** (zbornik »Vinski letnik 2025«, KGZS – Zavod Maribor). Za Primorsko in Posavje stran pokaže samo sonce, brez sodbe. Drugih ocen ne izmišljaj. Primerjava je znotraj desetletja, ker so ocene s časom zrasle.
- **Sonce je izračun ERA5** (`tools/vincenc_podatki.py --arhiv <mapa>`, mapo naredi `tools/era5_arhiv.py`; rabi `tools/rojstni_popravek.json`). Megle v dolini ne vidi. Sončen dan = vsaj 4,5 ure.
- Izid (25. 12. 2026): 15 od 37 dobrih letnikov po sončnem, 12 od 23 po oblačnem Vincencu, p = 0,43: pregovora podatki ne potrdijo. Številke v besedilu izračuna `tools/vincenc_povzetek.mjs`; ročno jih ne vpisuj, tudi v `docs/fb-vincenc.md` in `llms.txt` jih po menjavi podatkov preveri.
- Napoved bere `snezak/vreme.bin` (16 dni, zato od približno 7. januarja) in `snezak/model.js`; brez novembrsko-marčnega `snezak-vreme.yml` je ni.
- Vsako leto: dodaj oceno novega letnika in leto v `vincenc_podatki.py`, poženi `generate_vincenc_page.py`. Test: `tools/test_vincenc.mjs` (v `parity.yml`), mutaciji v `mutation_check.py`.

## Kurenti preganjajo zimo (`/kurenti/`, 25. 12. 2026)

3D tek kurentov s Ptuja čez Slovenijo (6.–9. 2. 2027) in zima na pustni torek po krajih od 1950.

- **Belo pred črto kurentov ni podatek**, pomeni samo »še čakajo«. Za črto je pravo stanje: `nastavi(zime)` v `prizor.js` interpolira 292 krajev z upoštevanjem višine. To mora na strani ostati povedano.
- **Merilo za zimo** (`zima()` v `kurenti.js`): sneg na tleh ≥ 1 cm ali najvišja < 5 °C. Zgodovina `leta.json` (`tools/kurenti_podatki.mjs`, enkratno, iz arhiva `/rojstnodnevno-vreme/`) sneg iz ERA5-Land dopolni z računom iz padavin in temperature, ker ga ERA5-Land v alpskih dolinah zgreši (Rateče: ujemanje 77 → 92 %; Postojna pa 88 → 84 %). Temperatura je v zapisu na pol stopinje **navzdol**: zaokroževanje na celo stopinjo je leto 2021 s 24 % znižalo na 9 %.
- **Ure prihoda so igra** (pravi obhodi imajo svoj urnik) in so po objavi zamrznjene: ljudje jih delijo. Odvisne so od `doseg()` v `prizor.js` in `START_H`/`UR` v `kurenti.js`; test primerja prizor in `leta.json`.
- Letošnje stanje: `kurenti/zima.json` (`tools/kurenti_zima.py`, `kurenti-zima.yml`, december–marec, vsak dan). Pustni torek se ob prazniku shrani v polje `pust`. **Leta 2028:** `LETOS` v `kurenti.js`, `PUST` v `kurenti_zima.py`, datumi v generatorju, leto 2027 dodaj v `leta.json`.
- Lik: `tools/kurent_lik.py` (geometrija v Blenderju, `bpy`), `kurent_tek.py` (10 sličic teka × 2 smeri × 2 vrsti), `kurenti_atlas.py` (atlas 8 × 5). Sličic ne zrcali: ježevka je v levi roki. Oprava sledi opisom Slovenskega etnografskega muzeja in ptujske knjižnice; Filip je lika potrdil.
- Relief in satelitska podlaga sta iz `/prvo-sonce/`; `OKVIR`, `HMAX`, `EX` so namerna podvojitev (test). `?cas=2027-02-07T12:00:00Z` pokaže stran ob izbranem času.
- Glasba: Grieg, V dvorani gorskega kralja, Musopen, javna last (`tools/kurenti_glasba.sh`). Pravih zvoncev ni, ker prostega posnetka nismo našli; sintetičnih ne dodajaj. Video: `tools/kurenti_video.html`; `T2` je poravnan z vstopom orkestra.
- Po spremembi `kurenti.js`, `prizor.js`, `kurenti.css` ali podatkov poženi `tools/generate_kurenti_page.py`. Test: `tools/test_kurenti.mjs` (v `parity.yml`), tri mutacije.

## Medved na svečnico (`/medved/`, 25. 12. 2026)

3D medved 2. februarja pokuka iz brloga in vidi senco ali pa ne; 292 krajev, vsa leta od 1950 in napoved.

- **Izročili sta dve in si nasprotujeta**, stran vedno pokaže obe: Mengeš (senca → nazaj v brlog, zima še traja) in Koroška po Kuretu (toplo in jasno → ostane zunaj). Privzeta je mengeška. Ne piši, da je ena »prava«.
- **Merilo:** senca = vsaj 4,5 ure sonca (`SENCA`, naša meja). Izid = povprečna temperatura naslednjih 40 dni proti sosednjim ±7 letom, zato segrevanje podnebja izida ne določa. Rezultat 42 : 35 od 77 let je naključje; generator ima `assert`, da besedilo »kot met kovanca« ne ostane ob drugačnih podatkih.
- Podatki: `medved/leta.json` (`tools/medved_podatki.mjs`, enkratno, iz arhiva `/rojstnodnevno-vreme/`); vrstni red krajev mora biti kot v `snezak/kraji.json`, ker napoved bere stran sama iz `/snezak/vreme.bin` (`snezak-vreme.yml`, november–marec). Napoved za 2. 2. je na voljo od približno 18. 1.; prej stran kaže »danes«. **Leta 2028:** `LETOS` v `medved.js`, datumi v generatorju, leto 2027 dodaj v `leta.json`.
- **Prizor sta dve sliki istega kadra** (sonce, oblaki), ki ju `prizor.js` zliva po napovedi. Medved je v posnetkih `izhod.mp4`, `mir.mp4` (zanka), `umik.mp4`: zgoraj sončna, spodaj oblačna različica izreza `IZ` (enake številke v `prizor.js` in `tools/medved_izris/pakiraj.py`). Če brskalnik predvajanja ne dovoli, stran pokaže sliko `medo.webp`.
- Izris: `tools/medved_izris/` (Blender `bpy`; `scena.py` → `izris.py` → `pakiraj.py`, okoli 2 uri na 4 jedrih). Modeli (medved Grab3D CC0, gozd in skale Poly Haven CC0) niso v repozitoriju.
- Karta: relief meče sence samo tam, kjer sije sonce; `OKVIR` je namerna podvojitev iz `/prvo-sonce/` (test).
- Glasba: Mozart, Figarova svatba, uvertura, Češki narodni simfonični orkester (Musopen), javna last (`tools/medved_glasba.sh`). V videu je vstop orkestra (8,2 s) poravnan s trenutkom, ko medved zagleda senco (`T1` v `tools/medved_video.html`).
- Po spremembi katere koli datoteke v `medved/` poženi `tools/generate_medved_page.py`. Test: `tools/test_medved.mjs` (v `parity.yml`), tri mutacije.

## Zimske počitnice (`/zimske-pocitnice/`, 25. 12. 2026)

Dvoboj vzhoda in zahoda po urah sonca med zimskimi počitnicami (2013–2026 izid 7 : 7) in letošnja napoved. Slovenija je v 3D prelomljena na dve lebdeči plošči; bolj sončna se dvigne.

- **Termini in strani:** 8. člen pravilnika o šolskem koledarju (Uradni list RS 50/12). Prvi teden = tretji ponedeljek v februarju; v sodih letih ga ima zahod, v lihih vzhod; izjema 2023 (30. 1. in 6. 2.). Občine zahoda so v `data/pocitnice-obcine.json`. Pred 2013 je veljala druga delitev, zato starejših let ne dodajaj.
- **Podatki:** `tools/pocitnice_podatki.mjs` (iz arhiva `/rojstnodnevno-vreme/`, brez omrežja) → `leta.json`; `tools/build_pocitnice_plosci.py` → `strani.webp`, `rob.json` (meja po naseljih, zglajena, na nekaj km natančna). Vreme je ERA5, ne meritev.
- **Letos:** `tools/pocitnice_napoved.py` (`pocitnice-napoved.yml`, 31. 1.–1. 3.) → `napoved.json`. Dokler ni znanih vseh deset dni, stran zmagovalca ne razglasi. Za novo leto popravi `LETOS` (`pocitnice.js`), `OD`/`DO` (skript), `YEAR` v `check_freshness.py` in po koncu počitnic dodaj sezono v `leta.json` (`DO`, ko arhiv ERA5 seže čez februar).
- `prizor.js` je čista funkcija stanja (stran, kartica, OG, video). Video: `tools/pocitnice_video.html` + `tools/pocitnice_glasba.sh` (Mendelssohn, Italijanska, Musopen, javna last). Test: `tools/test_pocitnice.mjs` (3 mutacije).

## Sneg leta 1952 (`/sneg-1952/`, 25. 12. 2026)

Hiša, merilna palica in človek izbrane višine v snegu 15. 2. 1952; 292 krajev. Obletnica (75 let) je 15. 2. 2027.

- **Podatki so iz enega vira:** ARSO, Vremenske skrajnosti 1948–2018, 3. del (`tools/build_sneg_1952.py`): 15 krajev ima meritev postaje, drugi samo razpon razreda s karte (umeritev na 21 mestih, 17 od 18 postaj v pravem razredu). Kjer je samo razpon, ga tako tudi napiši; ena številka zanj je izmišljena. Prizor takrat pokaže `PRIKAZ` (približna sredina).
- `del()` v `sneg.js` prevede delež telesne višine v del telesa; pragovi so naši.
- **Prizor** (`prizor.js`): 16 sličic hiše pri višinah `VIS`, vmes rob snega določa `prag.webp` (višina snega, ki zakrije točko slike). `KAM` in `LIKA` zapiše `tools/sneg_1952_izris/pakiraj.py`, ročno ju ne popravljaj. Izris: `scena.py` (Blender `bpy`, okoli 40 minut), modela Grab3D in teksture Poly Haven (CC0) niso v repozitoriju.
- Karta (`karta.webp`, `tools/build_sneg_1952_karta.py`) ima `KARTA_OKVIR`, ki mora biti enak `OKVIR` v generatorju (test).
- Glasba: Brahms, 3. simfonija, 3. stavek, Češki narodni simfonični orkester (Musopen), javna last (`tools/sneg1952_glasba.sh`). Video: `tools/sneg1952_video.html`.
- Po spremembi v `sneg-1952/` poženi `tools/generate_sneg1952_page.py`. Test: `tools/test_sneg1952.mjs` (v `parity.yml`), tri mutacije.
