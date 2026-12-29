---
name: sonce-dolina-varpolje
description: Sonce v dolini, jutro v dolini (obzorje, DEM, prvi žarek) in sosednja postaja Varpolje IREICA7 (dolinski dvoboj, dolinski profil), Prvo sonce leta (/prvo-sonce/), Kraji brez sonca (/brez-sonca/). Uporabi pri prvo-sonce, brez-sonca, sonce-v-dolini, jutro-v-dolini, horizons.json, varpolje*.
---

# sonce-dolina-varpolje

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Sonce v dolini in jutro v dolini (`/sonce-v-dolini/`, `/jutro-v-dolini/`, 3. 11. 2026)

Dve strani, ki ju drugje ni: koliko sonca dolina ZARES dobi (hribi zakrijejo koledarski vzhod) in kdaj se po jasni noči ogreje.

- **Obzorje** (`data/horizons.json`, enkraten `tools/build_horizons.py`, vir Copernicus GLO-30): za Rečico in `NEARBY_TOWNS` po 360 azimutih do 30 km, z ukrivljenostjo Zemlje. **DEM je površinski model (gozd je vključen)**; prvih 150 m žarka je preskočenih (hiše, najbližja drevesa).
  Zato je ob vsaki številki razpon za ±1,5° obzorja (`OFFSET_DEG`): v Gornjem Gradu pozimi sonce komaj preseže greben in razpon je 1,2–4,7 h. Brez razpona številke ne objavljaj.
  Položaj sonca je NOAA/Meeus (`tools/sonce_horizont.py`, test proti znanim vzhodom/zahodom). Referenčno leto 2027; zamik med leti < 1 min.
- **`/sonce-v-dolini/`** (`generate_sonce_page.py`, ročno, ni v workflowu; ob spremembi `horizons.json` ga poženi in commitaj; osvežuje ga tudi `test-napovedi-daily.yml` zaradi rezultata preverjanja): orodje (kraj + dan, podatki `dnevi.json`; brez JS stran pove, da ga rabi), ključni dnevi, graf, dnevi brez sonca, ure po mesecih.
  Solčava ima po izračunu 60 dni (22. 11.–20. 1.) brez sonca; ni izmerjeno. **To je geometrija ob jasnem nebu, ne vremenska napoved.**
- **Preverjanje s postajo še ni končano** (iskreno napisano na strani): urni zapis sevanja je pregrob (megla izgleda kot hrib, privzeti model čistega neba je pri nizkem soncu preradodaren; RMSE z obzorjem 56,1 proti 57,1 W/m² brez njega, torej ju ne loči).
  Zato `tools/log_solar_5min.py` zapisuje 5-minutno sevanje in temperaturo ob vzhodu/zahodu v `data/solar-5min.csv` (korak v `test-napovedi-daily.yml`; **backfill do 85 dni: ročno poženi `hourly-backfill.yml`, okno Ecowitta se vsak dan krči**),
  `tools/eval_sonce.py` zazna hiter skok sevanja (prvi žarek) in ga primerja z modelom → `data/sonce-preverjanje.json`; stran prikaže rezultat, ko je ≥ 15 jasnih jutr. Detektor skoka je heuristika (pragovi `JUMP_*` niso umerjeni).
- **Rezultat preverjanja (3. 11. 2026, backfill 85 dni, 65 jutr in 73 večerov): model obzorja se na IREICA1 NE ujema.** Izmerjeni skok sevanja je zjutraj mediano +126 min po izračunanem prvem žarku (razpon +30 do +205), zvečer −47 min
  (−173 do −10). Primeri 12. 8., 12. 9., 13. 10.: sevanje raste postopoma, nato skoči ob 8.40, 9.45, 9.20 (model 6.53, 7.19, 7.44). **Ni napaka detektorja in ni gozd na pobočju**: pri `SKIP_M` 30, 60, 90 in 150 m je obzorje Rečice enako, skok pa pride, ko je sonce
  ~25° in več, kar hrib ne naredi. **Domneva (ni dokazana): senzor stoji v senci bližnjega objekta ali drevesa.** Zato `horizons.json` velja za odprt teren, s to postajo ga ni mogoče ne potrditi ne ovreči; stran to pove. Če kdo preveri okolico senzorja (ali
  izmeri sevanje drugje), je to prvi korak. **Ne popravljaj obzorja po tej razliki** (bi bila umerjanje na lokalno senco, ne na dolino).
- **Neodvisna priča: sosednja postaja Varpolje (5. 11. 2026).** IREICA7 (~1,6 km, isto dno doline) v `station.json` objavlja `solar_radiation_wm2`, a samo TRENUTNO vrednost. Worker zato vsakič v 5-minutnem cronu (`_cronVarpoljeSolar`, 4.–21. ura, `/health` ime `varpolje_solar`) zapiše [čas, sevanje, UV, °C] v R2 (`feedback/varpolje-solar.json`, zadnjih 72 h; `_vpsAppend()` zavrne posnetke, starejše od 15 min, in neveljavne vrednosti), javno `GET /varpolje-solar.json`. `tools/log_varpolje_solar.py` ga enkrat na dan prenese v `data/varpolje-solar-5min.csv` (zadnjih 120 dni), `tools/eval_sonce_varpolje.py` pa z ISTIM detektorjem (`eval_sonce.detect_first_ray`) primerja čas prvega žarka in zapiše `data/sonce-varpolje.json` (`razsodba` šele od 15 dni z obema zapisoma; korak v `test-napovedi-daily.yml`, `continue-on-error`). **Branje razlike IREICA1 − IREICA7:** ≥ +30 min = IREICA1 vidi sonce pozneje, lokalna senca se podpre (model obzorja za odprt teren je lahko pravilen); pod 30 min = obe vidita sonce ob istem času, senca ni lokalna in model obzorja (DEM) ne drži za to dolino; ≤ −30 min = senca je pri Varpolju. Ne dokazuje vzroka (drevo, streha, napaka senzorja). **Sosed je gost**: podatek gre samo v to primerjavo (ne v `history.json`, MTR, semafor), berejo se samo sevanje, UV in temperatura, notranjega bloka worker ne prebere in ne shrani. **Stran `/sonce-v-dolini/` razsodbo že zna prikazati** (`varpolje_html()` v `generate_sonce_page.py`; prazno, dokler `razsodba` ni izdana, besedilo za vse tri izide, brez trditve o vzroku; `test_sonce.py`); generator teče znova takoj za `eval_sonce_varpolje.py` v `test-napovedi-daily.yml`, da razsodba ne zaostane dan. **Ker je zgodovina šele od uvedbe, rezultat pride po ~15 jasnih jutrih (okoli konca novembra, odvisno od vremena).** Test: `tools/test_varpolje_solar.py` (v `parity.yml`, 3 mutacije); vrstica v `REGISTER`.
- **Zamik na `/jutro-v-dolini/` je izmerjen na isti postaji, zato vsebuje to senco** (zamik od izračunanega prvega žarka do +3 °C); velja za IREICA1, drugje bi bil lahko krajši. Stran to pove.
- **`/jutro-v-dolini/`** (`generate_jutro_page.py`, `zima-forecast.yml`, `continue-on-error`): napoved = prvi žarek (teren) + **izmerjen** zamik do dviga za 3 °C nad jutranjim minimumom (`tools/eval_jutro.py` → `data/jutro-zamik.json`).
  Izmerjeno na 87 jasnih, mirnih jutrih (13. 7.–2. 11. 2026): povprečno ~1,5 h, odstopanje ~0,5 h. Jasno in mirno za statistiko = dnevni razpon ≥ 10 °C in veter 0–7 h < 3 km/h (izmerjeno); za napoved oblačnost 3–10 h < 30 % in modelski veter < 6 km/h (model precenjuje veter ~2×).
- **Brez napovedi, kadar pravilo ne velja**: jutro ni jasno/mirno (stran pove, zakaj) ali v mesecu (m−1…m+1 skupaj) ni ≥ 8 izmerjenih jutr. **Pozimi zamika ne izposojaj iz poletja** (zimskih meritev ni; december–februar zdaj brez napovedi). Ni napoved zmrzali ali megle.
- Napovedi se beležijo v `data/jutro-napovedi.csv` (samo jutra po današnjem; zadnja izdaja pred dnem prepiše), `eval_jutro.py` jih ocenjuje proti meritvi; rezultat na strani od 10 ocenjenih. `winter_engine.compute_warmup_inputs()` piše vhode v `winter-data.json` → `warmup`.
- Notranjih meritev tu ni (zunanja polja, `test_privacy.py` zeleno). Test: `tools/test_sonce.py` (v `parity.yml`). Vrstica v `REGISTER` (`check_freshness.py`), kartici na hubu `/zima/` (v generatorju; stran se osveži ob naslednjem teku), `CORE`, `llms.txt`.
- **Ni narejeno:** zimski zamik (potrebuje zimo), obzorje za poljubno točko, upoštevanje megle, ločena napoved za Varpolje. **Živega Open-Meteo odgovora za `warmup` ni bilo mogoče preizkusiti** (peskovnik): oblika je preizkušena na sintetičnih podatkih; po prvem teku `zima-forecast.yml` preveri `jutro-v-dolini/`.

## Prvo sonce leta 2027 (`/prvo-sonce/`, 24. 12. 2026)

Ob kateri uri 1. januarja 2027 sonce doseže 292 krajev (seznam `data/bozicek-kraji.json`), s 3D animacijo jutra (lasten WebGL, brez knjižnic).

- **Ura kraja = polovica naselja**: mediana do 40 pozidanih točk (ESA WorldCover), razpon 10.–90. percentil; planine, prelazi in koče (`GORE`) okolica 250 m. Ena sama točka je zavajala (Ljubljana). GLO-30 vsebuje stavbe, zato je teren v naseljih in na ravnem
  očiščen z morfološkim odpiranjem (~210 m); gozd ostane. Obzorje do 160 km, prvih 150 m preskočenih. **To je geometrija ob jasnem nebu, ne napoved in ne meritev; s postajo ni preverjena** (glej zgoraj, IREICA1).
- **`/sonce-v-dolini/` da za iste kraje lahko nekaj minut drugačno uro** (ena točka, obzorje do 30 km, preprostejši lom, stavbe v modelu). Ne izenačuj ju na silo.
- `tools/build_prvo_sonce.py` (`dem | kraji | cas | slike`) je enkraten in potrebuje ploščice GLO-30 in WorldCover, ki jih v repozitoriju ni. **Ure (`prvo-sonce/kraji.json`) so objavljene in deljene: ne spreminjaj jih brez razloga** (`test_prvo_sonce.mjs` jih zaklene).
  Napačne lege iz `data/bozicek-kraji.json` so popravljene v `POPRAVKI` (Mojstrana, Kranjska Gora, Koroška Bela, Črnivec …); **pri vsaki novi strani po krajih uporabi popravljene lege iz `prvo-sonce/kraji.json`**.
- Čas prvega žarka za vsako točko je v `relief.webp` (8 bitov, `koda()` ↔ `koda2min()`); iz njega so sence, ugašanje lučk in »moja lokacija« (ostane v brskalniku). Okvir, `HMAX`, `T0` in koda so podvojeni v Pythonu in JS (test).
- Navpično pretiravanje je 2,2, sonce je enako raztegnjeno, da vzide za pravim grebenom. **Megla v kotlinah in zimske barve so risba**, stran in video to povesta.
- **Videz je plakat v sitotisku (29. 12. 2026, Filip: »da ne bo generičen«):** papir `#fbf0d6`, črnilo `#0e183c`, rdeča, pikčast raster (`ra()` v senčilnikih), krogi okoli sonca, pisava Big Shoulders Display (OFL, `prvo-sonce/font/`). Brez prelivov, sija in zameglitve. Senca je vedno modra, sonce rumeno do krem, rdeč rob = posijalo pred nekaj minutami. Napisi so na papirju nad prizorom, ne čez sliko. V pokončnem kadru mora biti vidna vsa Slovenija (`kamere()`).
- **Zvok je obvezen na strani in v videu** (Filip, 25. 12. 2026: »Vedno bova tudi dodala zvok«). `tools/prvo_sonce_glasba.sh`: Grieg, Jutro (Musopen, javna last); na strani gumb »Glasba« (naloži se ob kliku), v videu je vstop orkestra poravnan s prvim soncem v Ljubljani (20,5 s). Ob spremembi odsekov `O` v `prvo_sonce_video.html` popravi tudi reze.
- Napoved: `tools/prvo_sonce_vreme.py` + `prvo-sonce-vreme.yml`, samo 28. 12.–1. 1. opoldne; prej stran napovedi ne pokaže.
- Po spremembi `prizor.js`/`sonce.js`/`sonce.css`: `python3 tools/generate_prvo_sonce_page.py` (pečat `?v=`, CSV). Video in slike: `tools/prvo_sonce_video.mjs`. Vdelava za medije: `?vdelava=1`.
- Za leto 2028: datum v `build_prvo_sonce.py` (`DAN`), `POLNOC` v `sonce.js`, besedila, okno napovedi. Ure se med leti premaknejo za manj kot minuto.

## Sosednja postaja Varpolje (IREICA7) — dolinski dvoboj

Prijatelj iz Varpolja (občina Rečica ob Savinji, ~1,6 km jugozahodno, isto dno
doline) svojo postajo javno objavlja kot JSON na
`https://varpolje.si/station.json`. Vključena je kot **primerjava**, ker ena
sama postaja ne more pokazati, koliko se dve točki v isti dolini razideta —
razlika je največja zjutraj, ko se na dnu doline nabira hladen zrak.

**IREICA1 ostaja edina referenca.** Sosednja postaja je gost:

- **ne** gre v `history.json`, **ne** v učenje ali napovedovanje modela MTR in
  **ne** na semafor `/tocnost-napovedi/`. Tam se meri Filipova postaja in nič
  drugega — sicer se arhiv in izmerjena veščina modela tiho popačita.
- V vsakem prikazu je meritev IREICA1 navedena prva in vizualno poudarjena.

Kje je vključena:

- `worker.js`, `/varpolje-current` — proxy do `varpolje.si/station.json`.
  Prek workerja gre zato, ker sosedov strežnik ne pošilja glave CORS in je
  brskalnik na meteorec.si ne sme brati neposredno. Vir se osveži na ~5 minut,
  zato `Cache-Control: max-age=120`. **Zasebnost velja tudi za sosedovo hišo**:
  blok notranjih meritev se izbriše pri viru, čeprav ga trenutni odgovor nima
  (glej pravilo na vrhu tega dokumenta).
- `app.js`, `fetchValleyDuel()` + zložen `<details id="duel-card">` na dnu kartice »Dolina zdaj« (od 1. 11. 2026; prej samostojna kartica; povzetek razlike je v `#duel-sum`, višina povzetka je stalna zaradi CLS) —
  obe temperaturi, razlika in razlaga. Kartica ni `simple-keep`, torej je v
  preprostem pogledu skrita; klic gre skozi `runAdvancedOnly()`, interval pa se
  sproži samo v naprednem pogledu (drugače bi se klici kopičili v vrsti).
  Navedba prijatelja je konstanta `DUEL_NEIGHBOUR`.
- `tools/generate_story_card.py`, tema `VALLEY_DUEL` (prioriteta 47) — kartica
  za zgodbo se sproži samo ob razliki **≥ 2 °C** in samo, če sosedov posnetek
  ni starejši od 45 minut. Zastarel posnetek ni primerjava, ampak dve različni
  uri. Ker zgodbe nimajo podpisa, je navedba prijatelja tretja vrstica
  statistike na sami sliki.

Če se vir kdaj ustavi ali spremeni obliko, vse tri točke tiho odpadejo
(kartica pove, da postaja ni dosegljiva, tema zgodbe se ne uvrsti) — nobena
druga stran od tega ni odvisna.

### Dolinski profil v živo (junaški prerez »Dolina zdaj«, 1. 10. 2026)

Izmerjena temperatura po višini — Rečica (IREICA1, 366 m), Gornji Grad (DRSI, 428 m) in
Črnivec (DRSI, 903 m) iz `/crnivec-drsi` (isti vir in navedba DRSI kot na crnivec.si) — je
prikazana **samo enkrat**: kartica »Dolina zdaj: Rečica → Črnivec« pod junaško kartico
(`fetchHeroValley()`, `heroValleySvg()`). Pod dvobojem je bil do 24. 10. 2026 še en graf iz
istih točk (`#duel-profile`, `fetchValleyProfile()`); odstranjen kot podvojen. Povzetek
(`valleyProfileSummary()`): gradient > 0 inverzija, > −0,4 šibek, > −0,9 običajen, sicer strm
(°C/100 m). Brez preračunov — **primerjava prelaza s preračunanim modelom
ostaja prepovedana** (glej Črnivec: »Črnivec proti dolini«). DRSI meritev starejša od 40 min se
izpusti (kot povsod); pod dvema točkama se graf skrije. Varpolje ni na grafu: nima objavljene
višine in stoji na istem dnu doline kot Rečica. Klic `/crnivec-drsi` je omejen na enkrat/5 min
(`_vpCache`). Logiko preverja `tools/test_valley_profile.py` (v `parity.yml`).

## Kraji brez sonca (`/brez-sonca/`, 25. 12. 2026)

Maketa doline (8,4 × 8,4 km, WebGL brez knjižnic, `maketa.js`) in iskalnik po vseh 6016 naseljih: katere hiše so 21. 12. brez neposrednega sonca in kdaj se vrne.

- **Izračun je enkraten in ročen** (`tools/build_brez_sonca.py`, koraki `hise`, `karta`, `naselja`, `izvoz`; potrebuje DEM, WorldCover, Sentinel-2 in `NASLOVI_HS.csv` iz `stefanb/gurs-rpe`, ki niso v repozitoriju). `karta` traja ~20 min, za preizkus dodaj `--okoli lat,lon`.
  Ploščice `brez-sonca/p/` imajo skupaj ~18 MB: ne gradi jih znova brez potrebe, ker vsaka nova različica ostane v git zgodovini.
- **Dan** = dnevi od zimskega obrata (21. 12.). `b` = prvi dan po obratu s soncem, `a` = enako pred obratom; hiša je na dan `d` v senci, če `|d| < b` oziroma `< a`. Stran velja za vsako leto (razlika do enega dne), zunaj 1. 11.–10. 3. pokaže 21. december.
- **Zasebnost:** objavimo samo vsote po naseljih in lege hiš brez naslova (javni register GURS, CC BY 4.0). Naslovov ne dodajaj ne v CSV ne v ploščice.
- **Ni izmerjeno.** Povsod je razpon za ±1° obzorja. Zunanja primerjava: Čezsoča po Krajevnem leksikonu brez sonca od srede novembra do konca februarja; izračun da polovico hiš 9. 11.–2. 2., zadnja 23. 2. Solčava: `/sonce-v-dolini/` navaja 60 dni za eno točko, tu je mediana senčnih hiš 73 dni; oboje je na strani pojasnjeno.
- Maketa: hribi 1,25-krat višji, hiše so večje, kot bi bile v merilu, drevesa so naključna v gozdnih celicah. Senca je izračunana (45 m), sončna svetloba na pobočjih je narisana.
- Glasba: Vivaldi, Zima, Largo (John Harrison, **CC BY-SA 4.0**: navedba je obvezna, video z njo mora biti pod isto licenco). Test: `tools/test_brez_sonca.mjs`. Video: `node tools/prvo_sonce_video.mjs --stran tools/brez_sonca_video.html izhod.mp4 1080 1350`.
