---
name: modelske-karte
description: Modelske karte, primerjava modelov (/primerjava-modelov/), WeatherNext 3 (/weathernext/), sinoptika/stratosfera/indeksi/prah (atmos_*), lasten WRF. Uporabi pri teh straneh, /modeli-karta*, /sneg-karta.json, log_wn3, wrf/.
---

# modelske-karte

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Modelske karte (zavihek na naslovni strani, 22. 10. 2026)

Zavihek »Modelske karte« (meni Napoved, `#tab-modelmaps`, `initModelMaps()` v lenem paketu `app.js`) kaže **samo izhod numeričnih
modelov** — ne meritev, radarja, strel ali opozoril (Filipova odločitev). Spremenljivke: padavine od zdaj in v 3 h, sneg (ICON-D2),
temperatura 2 m, ničta izoterma, veter 10 m s puščicami, sunki, CAPE, oblačnost, tlak z izobarami. Prikaz: ena karta, dva modela
drug ob drugem ali razlika A − B (diverging lestvica); dotik karte pokaže vrednosti vseh modelov na točki.

- **Viri so trije, vsi na isti mreži 0,1°** (`lat0/lon0/d/nx/ny` nosi odgovor, zavihek ničesar ne podvaja): `/modeli-karta.json`
  (padavine, temperatura, sunki), **`/modeli-karta2.json`** (`_modeliKarta2()` v workerju: veter + smer, oblačnost, tlak, CAPE,
  ničta izoterma; KV `modeli_karta2_v1`, 60 min) in `/sneg-karta.json` (naloži se šele ob izbiri »Sneg«). Karta2 prevzame `t0`
  osnovne karte (če ni starejša od 5 h), da se koraki ujemajo.
- **Vsaka spremenljivka ima svojo časovno os**: `_mmIdx()` poišče korak vira, najbližji skupnemu drsniku (največ 1,5 h razlike),
  sicer ni podatka. Sneg se sešteva po urah od `t0` skupne karte; če snežni podatek okna ne pokriva, je `null`, ne ugibanje.
- **Model, ki spremenljivke nima, je izklopljen, vrednosti se ne izmišlja**: C-LAEF nima ničte izoterme (ima tlak `msl`; `snowlmt` je meja
  sneženja, druga količina), IFS nima ničte izoterme (v workerju so to `null` polja; `_mmHas()`). CAPE je v 3-urnem koraku **največ**, ostalo trenutna vrednost.
- **CAPE ni napoved neviht** in tako piše (potrebna sta sprožilec in CIN). Mreža 0,1° ne razloči dolin — pove se pod karto.
- Izris je canvas (brez Leafleta, kot snežna karta); maska Slovenije je obris `SLO_POLY`, narisan na skrito platno.
- **Namerna podvojitev**: lestvice in polja v `MM_VARS` ↔ `MK2_VARS` v workerju; preverja ju `test_parity.modelske_karte`
  (skupaj z `_mk2Reduce`, časovno poravnavo in snegom). Nova spremenljivka = polje v `_mk2Build()` + vnos v `MM_VARS`.
- **Prva izdelava traja 15–60 s in lahko ob 429 odpove** (23. 10. 2026: prvi dan je zavihek obtičal na skeletonu, `/modeli-karta.json` in
  karta2 sta vračala samo AROME, ker Open-Meteo iz workerja ni odgovarjal): nepopolna izdelava (`failed`) je sveža samo 5 min
  (`MK_PARTIAL_TTL_MS`, velja tudi za `/modeli-karta.json`), popolna a potekla karta2 se postreže takoj in osveži v ozadju
  (`ctx.waitUntil`, polje `refreshing`), ob 429 se čaka 20/40 s. Zavihek se pokaže s prvim virom, ki prispe, drugi se vgradi naknadno;
  spremenljivka brez vira je izklopljena.
- **Obremenitev Open-Meteo (28. 12. 2026)**: vse tri karte se gradijo samo ob obisku in največ na 3 ure (`MK_TTL_MS`, isti rok za `SK_TTL_MS` in
  `MK2_TTL_MS`; prej 30–60 min, do ~78.000 uteženih klicev na dan ob kvoti 10.000). Utež izdelave: 560 + 1008 + 560. Zgornja meja ob obisku v vsakem
  3-urnem oknu je še vedno ~17.000, torej **nad kvoto**. Naslednji korak, če se 429 ponovi: ICON-D2 za vse tri karte v enem klicu (10 spremenljivk = 560),
  ICON-EU in IFS na 6 ur (skupaj ~8.500). Test: `tools/test_karte_kvota.mjs` (šteje klice v pravem workerju).
- **Osvežitev v ozadju mora končati v 30 s** (29. 12. 2026): Cloudflare delo v `ctx.waitUntil()` 30 s po odgovoru prekine, prekinjena osvežitev ne shrani ničesar in vsak naslednji obisk
  bi znova prenesel vso mrežo Open-Meteo. Zato ima ves prenos GeoSphere en rok 20 s (`CLAEF_ROK_MS`), `_mkClaim()` pa poskus zapiše v KV **pred** začetkom (največ en poskus na 5 min za vse obiskovalce).
  Rok 30 s na kos (en dan na živi strani) je bil napačen: karta se je postregla hitro, `tried` pa se ni premaknil. Po spremembi preveri `tried`, ne samo časa odgovora.
- **Izpad GeoSphere ne prenese znova Open-Meteo** (`_mkKeep()`; prej na 5 min cela mreža). Ob porabljeni urni ali dnevni kvoti se ne čaka in ne ponavlja.
  Shranjena karta se postreže takoj, tudi nepopolna.
- **Začetek vseh kart je na 3-urni mreži UTC** (`_mkT0()`), zato se koraki ujemajo. Karta je lahko nekaj ur stara: odjemalci pretekle korake odrežejo in
  padavine štejejo od novega začetka (`_mmTrim` v app.js ↔ `trimPast` v `/primerjava-modelov/`, po urah v `karta.js`; `test_parity.karta_odreze_preteklost`).
  Nov odjemalec kart mora narediti enako. V preizkusu s Playwrightom izklopi servisnega delavca (`serviceWorkers:'block'`), sicer `route()` klicev ne prestreže.
- **7. 11. 2026: zavihek je kazal prazne karte, ker je GeoSphere (AROME) vrnil `timestamps: []` (`reference_time` star 3 dni, vir zastal).** Worker je to sprejel kot veljaven model s samimi `null`, `/modeli-karta.json` je imel samo ta prazen AROME (`failed:["open-meteo"]`), odjemalec ga je štel za vir in zgradil prazno ogrodje; `/modeli-karta2.json` je medtem visel >120 s (429 + čakanje). Popravek: prazen tek GeoSphere je napaka, model brez ene vrednosti se ne vrne (`_mkHasData`), prvi klic Open-Meteo ima ponovitve kot karta2 (`_mkFetchOM`), odgovor nosi `errors` z razlogom, odjemalec zavrže modele brez vrednosti in ima rok 70 s. Razlog napake Open-Meteo pri `/modeli-karta.json` (verjetno 429: vse tri karte delijo kvoto) se vidi šele v `errors` po deployu.
- Živega Open-Meteo odgovora za celotno mrežo ob pisanju ni bilo mogoče preizkusiti do konca (429 iz skupnega izhoda peskovnika):
  oblika odgovora je preverjena na 140 točkah in AROME na vseh. Po deployu workerja preveri `/modeli-karta2.json`.
- **AROME je zamenjan s C-LAEF AlpeAdria 1 km (27. 11. 2026).** GeoSphere je `nwp-v1-1h-2500m` in `ensemble-v1-1h-2500m` **ugasnil 4. 11. 2026**; zato je
  bil zavihek od tedaj brez GeoSphere vira (zgoraj opisani »prazen tek« 7. 11. je skoraj gotovo ta ugasnitev, ne začasna težava). Zdaj `_mkClaef()` / `_mk2Claef()`
  (`worker.js`, skupni `_claefFetch()`, pretvorbo parametrov delata čisti `_claefP1()` in `_claefP2()`) berejo `nwp-v2-1h-1km`: `tp` je količina v uri (NE kumulativa kot `rr_acc`),
  `2t`, `10fg` m/s (skalar), `10u`/`10v`, `msl` Pa, `tcc` že v % (AROME je imel delež), `cape`. Ključ modela je `claef` (do 4. 11. `arome`), KV ključa sta `modeli_karta_v2` in
  `modeli_karta2_v2`. Test: `test_parity.claef_pretvorba` (enote). **Odgovora GeoSphere v2 (`reference_time`, oblika geojson) iz razvojnega okolja ni bilo mogoče preizkusiti**
  (proxy 403, imena parametrov so iz `…/metadata`): **po deployu preveri `/modeli-karta.json` in `/modeli-karta2.json` (model `claef`, `failed` prazen; oblačnost med 0 in 100,
  tlak okoli 1000 hPa, sunki smiselni) in zavihek Modelske karte**.

## WeatherNext 3 pod drobnogledom (`/weathernext/`, 8. 12. 2026)

Stran samo s podatki Google WeatherNext 3 (Filip: »samo s podatki iz weathernext«). Dva dela: **napoved naprej** (najnovejši tek, 15 dni) in **preverba** (tek izpred 15 dni ob meritvah IREICA1).
**Napoved naprej je Filipova odločitev (8. 12. 2026: »imam dovoljenje, naredi«), čeprav pisnega Googlovega dovoljenja za javni prikaz realnih podatkov v pošti ni** (Googlovo sporočilo s 7. 12. potrdi samo dostop, glej `docs/wn3-pogoji.md`, razdelek »Odločitev 8. 12. 2026«). Ne sprašuj ga znova; dovoljenje, ko pride, priloži v ta dokument.

- **Zajem** `tools/fetch_wn3_page.py` (korak v `wn3-log.yml`, dvakrat na dan in način `page`): (1) `forward`: najnovejši popoln tek ob 00/06/12/18 UTC (`rank_full_runs()`, samo teki s +360 h; vmesni imajo 48 h), ure od lokalne polnoči danes (`forward_leads()`), zemljevid Slovenije za **jutri**; ob napaki ostane prejšnji `forward` iz datoteke. (2) Pretekli del (ključi na vrhu): tek 00 UTC izpred `RUN_AGE_DAYS` = 15 dni, `drop_future()` zavrže vsako uro z lokalnim datumom od danes ali mlajšo od 1 h, zemljevid za **včeraj** iz teka predvčerajšnjim (D+1). Oba dela: celica `CELL_0P05` (dno doline, ne najbližje vozlišče), urno temperatura in rosišče 0,05° s p10/p25/p75/p90, padavine 0,1° (povprečje, p50/p75/p90), na 3 ure veter, oblačnost po slojih, tlak (p10/p90), obsevanje.
- **Generator** `tools/generate_weathernext_page.py` + ročno pisana `weathernext/wn.css`, `wn.js` (`?v=` pečat): hero s karticama Danes/Jutri, 01 pahljača temperature z oznako »zdaj«, 02 dnevi (ploščice: najhladnejša noč, najtoplejši dan, največ padavin, sneg ali suhi dnevi), 03 padavine, 04 oblaki in sonce, 05 veter in tlak, 06 zemljevid (Jutri/Včeraj × najnižja/najvišja/padavine, canvas na reliefu `zima/snezna-karta/relief.webp`), 07 negotovost po dnevih; preverba: 08 pahljača z meritvijo (bela), 09 dnevi z izmerjenimi Tmin/Tmax in »zadetkom«, 10 razpon proti dejanski napaki, 11 D+1..D+3 od izida (`wn3-forward-log.csv`). Napoved naprej, starejša od `FWD_MAX_AGE_H` = 48 h od teka, se ne prikaže (stran pokaže samo preverbo). `assert_past()` velja za preverbo. JS bere nabor po `data-set` grafa (`p` = preverba, `f` = napoved). Na ozkem zaslonu grafi drsijo vodoravno (`.wn-scroll`, dostopna regija).
- **Obvezno na strani**: oznaka »eksperimentalni, niso validirani za rabo v praksi« (pod herom), napotilo na ARSO in navedba `ATTRIBUTION` (© Google LLC, CC BY 4.0 za pretekle, Googlovi pogoji za realne, opis sprememb). Meritev je vedno bela; barve serij so preverjene z `validate_palette.js` na podlagi #0b1424. »Delež članov s padavinami« je razred iz kvantilov (vsaj 50/25/10 %), ne verjetnost; dnevni razpon (p10/p90 urnih vrednosti) ni kvantil dnevnega ekstrema; vrsta padavin je ocena iz temperature (pravilo `precipKind`).
- **Zastavica `WN3_PUBLIC_FORECAST`** (`log_wn3.public_forecast()`, privzeto vklopljena po Filipovi odločitvi 8. 12. 2026): repozitorijska spremenljivka `WN3_PUBLIC_FORECAST=false` izklopi napoved naprej (`fetch_wn3_page.py` je ne prebere in ne ohrani, `forward_ok()` je ne prikaže, kartice z napovedjo se ne izrišejo), nato `wn3-log.yml` z `mode=page`. Neznana vrednost šteje za izklop. Pasice na naslovnici zastavica ne skrije (statični HTML). Nov javni izpis realnih podatkov WN3 mora spoštovati zastavico (test v `test_wn3_log.py`).
- Ob napaki zajema ali testa korak obnovi stari `data/wn3-page.json` in stran (nič od teka ne gre v commit). Vrstica v `REGISTER` (60 h), `CORE`, `llms.txt`, `related_links()`. Test: `tools/test_weathernext_page.py` (v `parity.yml`). Dnevnik `wn3-forward-log.csv` ostane z zamikom (samo pretekli dnevi).
- **Naslovnica (8. 12. 2026, Filip: »novo, ekskluzivno, gumb, ki bo takoj viden vsem«):** pasica `.wn-promo` (značka NOVO, povezava na `/weathernext/`) pod vrstico stanja, na telefonu `order:0` (nad navbarjem; temperatura je pri 390 px ~343 px od vrha), vidna tudi v preprostem pogledu; statični HTML s stalno višino in pravili v kritičnem CSS (brez CLS). Na telefonu je dvovrstična, brez besede »Google«, pod 380 px brez »AI napoved« v naslovu. Povezava je tudi v meniju Napoved. **Odstrani pasico, ko stran ni več nova** (HTML + blok »Pasica NOVO« na koncu `style.css`, nato `npm run minify && node tools/critical_css.mjs`).
- **Kartice za FB/IG** (8. 12. 2026): `tools/generate_weathernext_cards.py` (ROČNO, HTML + SVG, posnetek s Chromiumom) → `og/weathernext-kartica-1..4.jpg` in `og/weathernext-zgodba.jpg`, besedila v `docs/fb-weathernext.md`. Številke iz istih funkcij kot stran in iz `data/test-napovedi.json` (povzetek pod primerjavo AI modelov je izračunan). Kartici 1 in 2 nosita napoved teka in nastaneta samo, če tek ni starejši od 30 h; izris pade, če vsebina seže čez rob. Vsaka kartica ima oznako »eksperimentalni podatki« in © Google LLC.
- **Ni narejeno:** arhiv več tekov (vsak dan se prepiše isti JSON), primerjava zemljevida z meritvami drugih postaj, OG slika strani, napoved naprej na naslovnici. **Živo preizkušen je samo pretekli del**; napoved naprej je preizkušena na sintetičnih podatkih: po prvem teku `wn3-log.yml` (način `page`) preveri, da `data/wn3-page.json` ima `forward` z današnjim tekom in da stran pokaže Danes/Jutri.

## Primerjava modelov (`/primerjava-modelov/`, 7. 10. 2026)

Zamisel je Neurje.si-jeva primerjava modelov (ICON-D2, ICON-EU, ALADIN/SI, C-LAEF 1 km), prirejena našim
možnostim. `tools/generate_primerjava_modelov_page.py` piše samo besedilo, FAQ in tabelo »kdo je doslej držal«
(D+1 MAE iz `data/test-napovedi.json`, osvežuje jo `test-napovedi-daily.yml`); **vse številke se nalagajo v
brskalniku**, ker se modelski teki menjajo čez dan, GitHubov cron pa zamuja ure.

- **Točka (Rečica)**: ICON-D2, ICON-EU, ECMWF IFS iz Open-Meteo, C-LAEF AlpeAdria 1 km + pas ansambla (10.–90. percentil)
  iz GeoSphere Austria (`nwp-v2-1h-1km` in `ensemble-v2-1h-1km`, `dataset.api.hub.geosphere.at`, CC BY 4.0, CORS odprt). Do 4. 11. 2026 je bil tu AROME 2,5 km (ugasnjen).
  `tp` je količina v zadnji uri, sunek `10fg` v m/s × 3,6, ansambel `2t_p10`/`2t_p90`.
- **Karte (Slovenija)**: `worker.js` `/modeli-karta.json` (`_modeliKarta()`) sestavi mrežo 0,1° (35 × 16 točk) za
  vse štiri modele, korak 3 h do +48 h, in jo drži 30 min v `COUNTER_KV` (`modeli_karta_v2`) — brskalnik ne
  sme sam klicati 560 točk (omejitve API-jev), zapis KV pa se naredi največ enkrat na 30 min, ne ob vsakem klicu.
  GeoSphere ima omejitev **5 zahtevkov/s in 240/uro** ter URL do ~2 KB, zato točke gredo v kosih po 100.
  Podatek nosi svojo geometrijo (`lat0/lon0/d/nx/ny`), zato je stran ne podvaja. Obris Slovenije generator
  prebere iz `app.js` (`SLO_POLY`) in pade, če ga ne najde.
- **Poštenost**: C-LAEF AlpeAdria 1 km je od septembra 2026 javen (operativen od 18. 6. 2026), a **nima arhiva napovedi, zato na `/test-napovedi/` nima ocene in stran ne trdi, da je v dolini boljši**.
  0,1° je pregled vzorca, ne zamenjava za polno ločljivost — to piše pod kartami. ICON-D2 sega 48 h od svojega teka, zato je zadnji korak zanj prazen
  (karta to napiše). C-LAEF nima arhiva v `/test-napovedi/`, zato tam nima ocene. **ICON-D2 arhiv IMA** (probe `om-models-probe.yml`, 28. 11. 2026): `icon_d2` / `dwd_icon_d2` imata
  `previous_day1` od 3. 3. 2024 (100 % ur), `previous_day2+` ne (model sega 48 h). **Ni pa nov podatek** (probe `--diff icon_d2,icon_seamless`, 365 dni, 8732 ur, 28. 11. 2026): `previous_day1` temperature je pri obeh v 100 % ur enak (razlika < 0,05 °C, največ 0,40 °C), ker `icon_seamless` (»ICON« na semaforju) pri D+1 vzame ICON-D2. **Samostojne vrstice ICON-D2 na `/test-napovedi/` ne dodajaj**; D+2 in dlje ICON-D2 nima.
  **IFS 9 km (`ecmwf_ifs`) je drug podatek kot `ecmwf_ifs025`** (probe 8. 12. 2026, 365 dni, 8418 ur: povprečna |razlika| temperature pri D+1 0,54 °C, največ 4,0 °C, enaka v 5,9 % ur), semafor pa uporablja samo `ecmwf_ifs025` (25 km).
  **Arhiv `previous_dayN` 9 km sega le do 1. 10. 2025** (`previous_day1` 46 % ur v 900-dnevnem oknu; `previous_day2` od 3. 1. 2025), torej je krajši od glavne lestvice (od 15. 6. 2024). Zato ga ne dodajaj v glavno tabelo: bil bi mesec proti dvema letoma, drugo merilo.
  **Odprto:** vrstica »ECMWF IFS 9 km« v ločeni tabeli na istih dneh (kot AI ansambli, `AI_REFERENCE` v `compute_forecast_test_metrics.py`); terja `ecmwf_ifs` v `build_forecast_archive.py` z ločenim začetkom arhiva in prilagoditev besedila strani. Dokler tega ni, o 9 km modelu na strani ne trdi nič.
  **DWD SMI (vlaga tal za gobe, 8. 12. 2026): ni uporabljen.** `smi` na `opendata.dwd.de` je polje ICON-D2 (modelska vlaga tal), »Bodenfeuchteindex SMI« UFZ je mHM za Nemčijo; model gob (`gobe_model.py`) že bere `soil_moisture_3_to_9cm` iz Open-Meteo. `opendata.dwd.de` je iz razvojnega okolja nedosegljiv, zato polja nismo videli. Ne dodajaj, dokler ni primerjave z izmerjenimi najdbami, ki bi pokazala dobiček. `dwd_icon_d2_native` ima arhiv samo od 22. 9. 2026, `dwd_icon_d2_ruc_native` ga nima,
  AICON je `dwd_aicon_global_native` (arhiv od 21. 10. 2026), `ncep_aigfs025` od 22. 1. 2026 z luknjami (~76 % ur). LACE (september 2026) poroča o **pozitivnem odklonu padavin v Alpah, pozimi na 1 km močnejšem kot na 2,5 km**.
- **Sneg C-LAEF (27. 11. 2026): višine snega NI.** Open-Meteo `snow_depth` za `geosphere_claef_austria` je prazen (enota »undefined«), v GeoSphere API v2 parametra `sd` ni (samo `sf`, `rain`, `tp`, `snowlmt`). Mogoče je
  samo novi sneg (`snowfall`, Open-Meteo pretvori vodni ekvivalent z 0,7 cm/mm; `sf` iz GeoSphere je kg/m²). Trditev »C-LAEF je najnatančnejši pri višini snega« s temi viri ni preverljiva.
  **Beleženje:** `tools/log_claef_snow.py` (korak v `test-napovedi-daily.yml`, `continue-on-error`) zapiše dnevno napovedi snega C-LAEF, ICON-D2 in IFS za 8 ARSO postaj (`data/claef-snow-log.csv`: novi sneg po dnevih,
  višina ob 7:00 samo kjer jo model ima, višina modelske celice in postaje); ocena `python3 tools/ai/eval_claef_snow.py` proti `data/arso-snow-live.csv` (višina odeje; novi sneg = pozitiven prirastek odeje, to je približek).
  **Pod 15 dni sklepa ni**; prvi zajem 27. 11. 2026. Vrstica v `REGISTER`, test `tools/test_claef_snow_log.py`. **Ni narejeno:** C-LAEF v snežni karti (`/sneg-karta.json`) in v Snegofilih; sprememba ni smiselna, dokler ocena ne pokaže koristi.
- Stran **ne bere postaje**, notranjih meritev torej ni.

## Veliko vreme: sinoptika, stratosfera, indeksi, prah (22. 10. 2026)

Ideja po polarnivrtinec.si (Polarni vrtinec VRTINEC: sinoptika, stratosfera, indeksi, prah, WRF). Podatki so javni, izris in
besedilo naši; skupne pomočnike (prenos, graf SVG, Lambertova projekcija, osnova karte, ovoj strani) drži `tools/atmos_common.py`,
vsak generator je svoja datoteka. Osvežuje jih `atmos-forecast.yml` (09:40 UTC, vsak vir `continue-on-error`, ob izpadu rdeč tek;
`check_freshness.py` REGISTER ima štiri vrstice). Test: `tools/test_atmos.py` (v `parity.yml`). Vse štiri strani so v `CORE`,
`llms.txt`, med povezavami na naslovni strani samo `/sinopticna/` (»Vreme nad Evropo«); med seboj se povezujejo prek `related_links()`.

- **`/sinopticna/`** (`generate_sinopticna_page.py`): ECMWF IFS open data 0,25° (CC BY 4.0, `ecmwf-opendata` + `eccodes`), tek **00 UTC**,
  koraki +0…+96 h, dve karti (tlak + T850, višina 500 hPa), WebP v `sinopticna/karte/` (**prepisane na isto ime**, da repozitorij ne
  raste z arhivom). **Front ni**: fronte so analiza sinoptika, ne polje modela — stran tega ne sme trditi. H/L sta iskana z `local_extrema`
  (izrazitost 3 hPa, razmik 10°); nad gorami (Alpe, Pireneji) so artefakt redukcije tlaka. Obris obale/meja je `data/europe-outline.json`
  (Natural Earth 50 m, javna domena; enkraten `tools/build_europe_outline.py`). Brez novega teka (`data/sinopticna.json` → `run`) tek konča brez
  sprememb; `--force` nariše znova. **IFS 0,1° (9 km) ni uporabljen** (ECMWF ga objavlja od 20. 10. 2026 z 2 h zamika, datoteke `-sfc` in `-pl` ločeno, AIFS ostane 0,25°): za sinoptično karto Evrope 0,25° zadošča, 9 km bi samo podaljšal prenos. Če bo kdaj treba točko za Rečico, jo da Open-Meteo `ecmwf_ifs` (glej `/test-napovedi/` spodaj).
- **`/stratosfera/`** (`generate_stratosfera_page.py`): NOAA GFS na AWS (`noaa-gfs-bdp-pds`, bajtna območja prek `.idx` → samo 10 hPa UGRD/TMP):
  zonalni veter 10 hPa pri 60 °N (povprečje po dolžinah) in temperatura polarne kape 60–90 °N (cos φ). `data/stratosfera.json` **nabira
  zgodovino** (00 UTC analiza, `BACKFILL_DAYS` = 75 nazaj iz arhiva) in hrani zadnjo napoved do +10 dni. `data/stratosfera-klima.json`
  (enkraten `--climatology`, vsake 3 dni zime 2021/22–2025/26) da pas »prejšnjih zim« — to je **kratek vzorec, ne klimatologija**, in tako
  piše. SSW = u < 0 pozimi (11–3) po WMO; **ena napoved ni zanesljiva** in stran ne napoveduje mraza. Test varuje razvrstitev stanj
  (`classify()`), razpon in `.idx` razčlenjevanje.
  **Ansambel AIFS ENS (8. 12. 2026):** poleg GFS do +10 dni stran kaže 51 članov ECMWF AIFS ENS do +15 dni (povprečje + pas 10.–90. percentila, pozimi število članov z u < 0).
  Vir je zrcalo odprtih podatkov na AWS (`ecmwf-forecasts.s3.eu-central-1.amazonaws.com/<ymd>/<hh>z/aifs-ens/0p25/enfo/<ymd><hh>0000-<step>h-enfo-<pf|cf>.grib2`; `data.ecmwf.int` hrani samo ~4 dni
  in iz razvojnega okolja ni dosegljiv). Datoteka koraka ima 2,9 GB, zato se prek `.index` (JSON po vrsticah, `_offset`/`_length`) vzame samo `param=u`, `levtype=pl`, `levelist=10` vsakega člana
  (~0,5 MB): 16 dnevnih korakov (`ENS_STEPS` 0…360 po 24 h) × 51 polj ≈ 400 MB na dan. **Zrcalo ob vzporednih območjih vrne 503** (v prvem poskusu je padlo 8 od 16 korakov): 4 niti, `_retry_get()` s 6 poskusi in
  odmikom, član, ki ne uspe, se izpusti (korak velja od 40 članov). Ansambel je dodatek: ob izpadu ostane prejšnji `d["ensemble"]`, GFS del gre naprej. **To je model strojnega učenja in zanesljivosti v stratosferi nismo preverjali**
  (stran to pove); barva ansambla `#60a5fa` ni šla skozi validator palete. Živo je preizkušeno branje enega polja in treh korakov, ne dolgoročno obnašanje. Test: `test_atmos.py` (`.index`, povzetek, besedilo).
- **`/indeksi/`** (`generate_indeksi_page.py`): AO (z1000), NAO (z500) dnevno iz CPC CDAS + napoved ansambla GEFS (31 članov) in GFS za
  zadnji čas izdaje, ENSO: ONI (CPC) + Niño 3.4 (PSL). Delitev moči ENSO (0,5/1/1,5/2) je konvencija, ne uradno pravilo — tako piše.
  **MJO ni vključen namenoma**: običajni vir (RMM, avstralski BoM) samodejnega prenosa izrecno prepoveduje (HTTP 403 in besedilo), CPC-jev
  ekvivalent pa nima ustaljene razlage predznaka. Ne dodajaj ga s skrivanjem User-Agenta.
- **`/prah/`** (`generate_prah_page.py`): CAMS prek Open-Meteo Air Quality, mreža 2° × 2,5° (`cams_global`, 540 točk v kosih po 100) za
  zemljevid največje urne vrednosti po lokalnem dnevu (4 dni) + 6 krajev (privzeta domena, 0,1°) za prah in PM10. `/kakovost-zraka/`
  kaže trenutno stanje za dolino, tu je napoved in Sredozemlje. Razredi »nizka/zmerna/visoka« (10/50 µg/m³) so **naša delitev**; za prah
  uradnih mej ni, PM10 ima mejo EU 50 in smernico WHO 45 (navedeni samo kot primerjava). Je modelska napoved, ne meritev.
- Notranjih meritev na teh straneh ni in ne smejo priti (test preveri, da generirane datoteke ne omenjajo `indoor`).
- **Ni narejeno:** lastni WRF (potrebuje strežnik; glej pogovor), MJO, satelit, sondaža, evropska snežna karta.

## Lasten WRF 0,5 km (`wrf/`, `docs/wrf-model.md`, 22. 10. 2026)

Ideja po polarnivrtinec.si (WRF 0,5 km za Ljubljansko kotlino). **Namen je merjenje, ne stran**: ali lasten model dolino napove bolje kot
Open-Meteo/MTR. Brez dokaza proti IREICA1 ne nastane nobena stran, kartica ali zgodba (glej `tools/verify_wrf.py`).

- `wrf/Dockerfile` (WRF 4.6.1 + WPS 4.6.0, Ubuntu 20.04, gfortran, MPI dmpar; slika `ghcr.io/ibanezar/weather-station-wrf`, gradi jo
  `wrf-image.yml` ob spremembi Dockerfile ali ročno). **Gradnja traja ~1 uro in v repozitoriju ni samodejnega dnevnega teka.**
- `wrf/config.py`: domene 13,5 → 4,5 → 1,5 → 0,5 km (60 × 60 km d04, središče Rečica), namelisti; `tools/test_wrf.py` (v `parity.yml`) preverja
  gnezdenje, število vrednosti na domeno in da namelist ne vsebuje ničesar nenavadnega. Tek ob **12 UTC, 36 h**: napoved za jutrišnji lokalni
  dan je 12–36 ur v teku (spin-up inverzije); 00 UTC bi dal Tmin v 5. uri teka.
- **Preizkušeno do konca v peskovniku** (sintetična statika, pravi GFS + DEM): MYNN se sesuje (privzet YSU); d04 brez `wrf/limit_slope.py` (22°) zraste w v 2 s — ne
  odstranjuj. Časovni korak 4 × dx. Hitrost ~0,5 s/s modela na 4 jedrih (36 h ≈ 4–5 h na 16 jedrih, ne preizkušeno). Preizkus brez WPS_GEOG: `wrf/smoke.sh`.
- `wrf/fetch_gfs.py`: GFS 0,25° (AWS) samo polja iz `Vtable.GFS` prek bajtnih območij (~150 MB/korak). `wrf/dem_tiles.py`: Copernicus GLO-30 →
  ploščice WPS (`$GEOG/cop30m`) in popravek `GEOGRID.TBL`; **brez tega 0,5 km ne pomeni nič** (privzeti teren GMTED2010 je 900 m).
- `wrf/run.sh` je cel cevovod v vsebniku; `wrf/extract.py` zapiše `data/wrf/recica-<tek>.json` (celica 0,5 km, višina celice, 30-min vrednosti,
  dnevni povzetek po lokalnem dnevu). Veter je trenutna vrednost, ne sunek; Tmin/Tmax sta iz 30-min izhoda.
- **Verifikacija** (`tools/verify_wrf.py` → `data/wrf-verification.json`): samo dnevi, ko imajo VSI viri napoved in meritev; IREICA1 je edina
  referenca (ne Varpolje, ne DRSI); do 30 dni »zgodno«; negativen rezultat se objavi enako.
- **WPS_GEOG** je samo na `www2.mmm.ucar.edu`, katerega potrdilo ima nepopolno verigo (v peskovniku curl pade) — TLS preverjanja ne izklapljaj.
- Notranjih meritev cevovod ne bere. Ni narejeno: samodejen najem strežnika (Hetzner), umerjanje fizike, ansambel.

