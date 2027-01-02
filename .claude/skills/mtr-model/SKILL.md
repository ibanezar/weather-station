---
name: mtr-model
description: Lasten napovedni model MTR (MOS), živa osvežitev, veter, MTR sneg, zmrzal, kartica MTR, Test napovedi (/test-napovedi/), /tocnost-napovedi/, »Prehiti model« (/napovej/), napoved na pristajalni strani, Open-Meteo 429. Uporabi pri train_recica_mos, predict_recica_mos, verify_forecasts, napoved-modela*.json.
---

# mtr-model

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Open-Meteo: glave `X-RateLimit-*` in čakanje ob 429 (8. 12. 2026)

Vsak odgovor Open-Meteo nosi `X-RateLimit-Limit` (600 na minuto), `-Remaining`, `-Cost` (klic s 560 točkami šteje več kot 1), `-Window` (60 s) in `-Reset` (epoha v sekundah, konec okna). Ob 429 zato **ne čakamo na slepo 20/40 s**, ampak do ponastavitve okna (`Retry-After` ima prednost, 1–60 s, brez glav ostane privzeto čakanje): `_omWaitMs()` v `worker.js` (`_mkFetchOM`, torej modelske karte), `om_wait_seconds()` v `gobe_model.py` (`fetch_forecast`) in `winter_engine.py` (`fetch_open_meteo_retry`). Tri kopije so namerna podvojitev: `test_parity.om_cakanje_429`. **Ni narejeno:** brskalniški ovoj v `app.js` (`_archFetch`: ne vemo, ali Open-Meteo izpostavi glave prek CORS), ostali Python odjemalci (`verify_forecasts.py`, `log_*.py`, `build_forecast_archive.py`) in vnaprejšnje zmanjšanje hitrosti po `Remaining`. Odgovora 429 z glavami živo nismo videli (samo 200): oblika `Reset` ob 429 je domneva.

## Napoved na pristajalni strani

`tools/inject_forecast.py` piše 7-dnevno napoved (`WX-FC7`) in napoved po urah
(`WX-FCH`) na `/vreme-recica-ob-savinji/`. Razlog je isti kot pri meritvi:
»vreme rečica ob savinji po urah« in »… 14 dni« sta poizvedbi, na kateri je stran
odgovarjala le z besedilom »napoved je na naslovni strani«.

- **Vira se ne zlivata v eno številko** (isto načelo kot na kartici za zgodbe):
  Open-Meteo pokriva vseh 7 dni, MTR ima **svoj stolpec** in samo dneve, za katere
  je naučen. Ime različice se izpelje iz `model_version` — ne zapisuj ga trdo.
- Ob nedosegljivem Open-Meteo skript pusti staro napoved in konča z 0 — raje malo
  stara napoved kot prazna stran. Brez markerjev javi napako in vrne 1.
- Rezervni zapis (ob generiranju strani) je iz committanega `napoved-modela.json`,
  ker je to edini napovedni vir v repozitoriju.

### Široke tabele na telefonu se ovijejo same (1. 10. 2026)

Mobilni pregled (`tools/check_mobile_overflow.mjs`) je našel, da se je vsaka mesečna stran
arhiva (tabela dni, 555 px na 360 px), letne strani, `/klima/`, `/temperatura/`, `/teden/`,
`/podatki/`, `/vreme-za-padalce/` in `/invazivke/` premikala vstran. Oba `page_shell`
(`generate_seo_pages.py`, `seo_smart_routine.py`) zdaj vsako tabelo `stats`/`hub-table`
ovije v `.tbl-x` (`wrap_wide_tables()`, pravilo v `vreme.css` — brez robov, ožje tabele
ostanejo enake). Nova stran prek teh lupin torej ne more pozabiti ovoja.

### `.data-table` / `.table-scroll` živita v `vreme/vreme.css`

Razreda sta bila v uporabi na 12 straneh `/vreme/mesec/*/`, definirana pa v nobenem
CSS — tabele so se izrisovale s privzetim slogom brskalnika, povezave v njih pa v
privzeti modri (kontrast 2,1:1 na temnem ozadju). Popravljeno 17. 8. 2026; isti slog
uporablja napoved. Če dodajaš tabelo na stran, ki nalaga `vreme.css`, uporabi ta
razreda in ne novih.

## MTR — lastni napovedni model (MOS)

**MTR (Meteorec)** je poskusni statistični model za Rečico: vzame Open-Meteo
kot vhod in mu doda popravek za dno doline, naučen na meritvah postaje.
Prikazana različica (»MTR v1« ipd.) se izpelje iz `model_version` — nikjer je
ne zapisuj trdo. Podrobno v `docs/model-recica.md`.

Interni identifikatorji (`meteorec` ključ v `forecast_verification.json`,
imena datotek/funkcij) ostajajo nespremenjeni — MTR je prikazna znamka nad
tem stikom, ne preimenovanje kode.

- `tools/train_recica_mos.py` → `model/recica-mos.json` (koeficienti + izmerjena
  veščina). **Datoteke ne ureja nihče ročno** — nastane samo iz učenja, mesečno
  prek `mos-train.yml` ali ročno.
- `tools/predict_recica_mos.py` → `napoved-modela.json`, teče v
  `forecast-verify.yml` **pred** `verify_forecasts.py`, ki napoved zabeleži kot
  tretji vir na semaforju `/tocnost-napovedi/` — ob ARSO in Open-Meteo, po istem
  merilu. Kartico v `app.js` sestavi `fetchMosForecast()` → `renderMtrCard()`.

### Živa osvežitev napovedi čez dan (23. 10. 2026)

`napoved-modela.json` je **zamrznjena dnevna napoved** (01:35 UTC, `forecast-verify.yml`): gre na semafor
točnosti in je čez dan ne smemo prepisovati, sicer bi MTR ocenjevali po napovedi, nastali bližje dogodku,
ARSO in Open-Meteo pa po jutranji. Kartice na strani zato berejo **`napoved-modela-live.json`**
(`predict_recica_mos.py --live`, `mtr-live.yml`, 4 termini/dan: 04:40, 10:40, 16:40, 22:40 UTC ob novih tekih
Open-Meteo). Ista oblika, `today` se prepiše iz zamrznjene (junaška ploščica ostane »včerajšnja napoved za danes«).

- `_mtrFetch()` v `app.js`: živa datoteka, ob napaki rezerva na zamrznjeno. Na živo prehajajo kartica MTR,
  kartica »Verjetnost padavin«, pas dni in obeti za padavine; **semafor, igra, zgodba, digest in generatorji
  strani (`inject_forecast.py` …) še vedno berejo zamrznjeno** — namerno.
- **Računa se v Pythonu, zato Cloudflare cron ne more nadomestiti GitHubovega** (druga kopija modela v workerju
  bi se razšla, kot opozarja `daily_features`). Cloudflare bi lahko le sprožil workflow, to pa terja
  `GH_DISPATCH_TOKEN` (nastavljen, a se zdaj uporablja samo za `vodostaj-forecast.yml` in `daily-story.yml`; živa osvežitev MTR bi terjala nov vnos v worker). GitHubov cron združuje teke, razmik med osvežitvami je torej neenakomeren.
- Model je naučen na jutranjem zajemu D+1; popoldanski vhodi so svežji, a **točnosti po poznejših osvežitvah ne
  merimo**. Če bi jo želeli, bi bilo treba živo napoved posebej beležiti (ne na semafor).
- Varuh svežine ima vrstico »Napoved MTR (živa)«, test: `tools/test_mtr_live.py` (v `parity.yml`).
- **Dnevnik osvežitev** (24. 10. 2026): `predict_recica_mos.py --live` doda vsako osvežitev v `data/mtr-live-log.csv`
  (`issued_at` UTC, `valid_at`, `lead_days`, `hours_before`, tmax/tmin/pop/p_frost/mm, Open-Meteo). Na semafor ne gre.
  `hours_before` = ure od izdaje do začetka dneva po lokalnem času; ≤ 0 pomeni, da dan že teče (pri terminu 22:40 UTC je
  `today` še UTC datum, zato je »lead 1« že lokalni danes). `python3 tools/ai/eval_live_refresh.py` primerja zadnjo
  osvežitev v razredu ur z zamrznjeno napovedjo na istih dneh (uparjen blokovni bootstrap); pod 20 dni na razred sklepa ni.
  Do takrat ne trdi, da so poznejše osvežitve boljše.

### Izbirnik modela (mLM) in zasidranje ur na meritev (2. 11. 2026)

Po meteoblue mLM (izbere model, ki je najbolje simuliral zadnje meritve) smo na lastnih podatkih preizkusili izbirnik (`tools/ai/eval_selector.py`): **čisti izbor modela ne pomaga**, koristi odštevanje nedavne napake, ki jo MTR že ima; MTR je boljši od vseh variant. Ne uvajaj izbirnika brez novega dokaza; podrobnosti v `docs/model-recica.md`.
Obdržana je ena ideja: krivulja in drsnik na junaški kartici sta zasidrana na zadnjo meritev (`anchorHours()` v `app.js`, popravek meritev − model izzveni v 6 urah, omejen na 4 °C, meritev starejša od 30 min ne zasidra). **Čas izzvenevanja je prvič izmerjen (3. 11. 2026):** najbližje je 9 h, a je razlika proti 6 h le 0,02 °C (šum, ~108 dni poleti in jeseni), zato ostaja 6; ponovi po zimi (docs/model-recica.md). Oceno da `tools/ai/eval_anchor.py` (ni urnega arhiva napovedi, zato je to obstojnost napake izpred dneva), potrebuje omrežje: poganja ga delovni tok **`mtr-anchor-eval.yml`** (ročni zagon, vhoda `since` in `lead`, rezultat v povzetku teka in artefaktu, nič ne zapiše v repozitorij; `ANCHOR_HOURS` se ne spreminja samodejno). Obeti, hitra vprašanja in stavek »Danes« ostanejo na surovi modelski napovedi. Test: `tools/test_anchor.py` (v `parity.yml`).

### Kuhinja v zavihku MTR (3. 11. 2026): časovnica, poskusi, čaka na podatke

Razdelek »03 · Kuhinja« (`index.html`, `#tab-mtr`) ima tri kartice: **»Kako je nastal«** (`#mos-hist`, vrstica na vsako vgrajeno spremembo), **»Poskusi, ki niso uspeli«** (`#mos-neg`, izid: slabše / brez dobitka /
uhajanje / premalo podatkov, vsak z datumom in številko) in **»Čaka na podatke«** (`#mos-pend`). **Vsebina je zapisana na enem mestu, v `tools/generate_mtr_page.py`** (`HIST`, `NEG`, `PEND`, `REPRO_*`), po `docs/model-recica.md`:
generator iz nje naredi kartice v `index.html` (med markerjema `MTR-KUHINJA:START/END`, **ne urejaj ročno**) in samostojno stran **`/mtr/`** (»Kako nastaja MTR«: na kratko, časovnica, poskusi, čaka na podatke, tabela »Ponovi sam«
z ukazi, podatki, FAQ; je v `CORE`, sitemapu in `llms.txt`). **Nov poskus ali vgrajena sprememba modela = vnos v generator + poglavje v dokumentu, nato `python3 tools/generate_mtr_page.py`, `MODIFIED` v generatorju popravi ročno,
in commit** (ni v workflowu). Negativnega rezultata se ne skriva; pri uhajanju in premalo podatkih se ne trdi ne uspeh ne neuspeh. Test: `tools/test_mtr_page.py` (v `parity.yml`: committano = izhod generatorja, vse skripte iz
»Ponovi sam« obstajajo, številke v »Na kratko« so v dokumentu, JS števcev na strani in v `app.js` imata ista besedila: to je namerna podvojitev).

- Števce za »Čaka na podatke« piše `tools/mtr_pending.py` → `data/mtr-pending.json` (korak v `mtr-live.yml`, `continue-on-error`; vrstica v `REGISTER`). Razrešene dni po razredih šteje **uvožen** `analyze()` iz
  `tools/ai/eval_live_refresh.py` (razred »že teče« se ne šteje); prag 20 dni je `MIN_DAYS` tam, 120 zimskih dni (nov–feb) je v dokumentu. `renderMtrPending()` v `app.js` doda števila in vrstice napredka;
  brez datoteke ostane samo besedilo. Test: `tools/test_mtr_pending.py` (v `parity.yml`).
- Vrstice brez števca (pas negotovosti ob jasnih nočeh, drift 2027, čas izzvenevanja) imajo stanje zapisano v besedilu: ob spremembi ga popravi ročno.
- **Ne dodajaj MAE osvežitve proti zamrznjeni napovedi na stran, dokler razred nima 20 dni** (`eval_live_refresh.py` to že zahteva).

### Veter in sunki v dolini (24. 10. 2026)

Postaja stoji na zavetrnem dnu doline: Open-Meteo povprečni veter precenjuje ~2× (razmerje postaja/model 0,50, korelacija 0,75;
sunki postaje so ~2× večji od modelskega *vetra*, zato jih primerjamo z modelskimi sunki). MTR ima zato `wind` (Open-Meteo × naučena
skala) in `gust` (ridge v log1p, pri D+1/D+2 značilno boljši od skale in log-linearne osnove, pri D+3 šum); MAE sunkov D+1 3,9 proti 7,1 km/h
surovega modela (`tools/ai/eval_mtr7_wind.py`, docs/model-recica.md).

- **Zajem je ločen od `HOURLY_VARS`** (`WIND_EXTRA_VARS` = sunki + smer): temperaturni model in njegov zajem sta nespremenjena in
  neuspešen zajem vetra izpusti samo veter. Stolpce gradi ena funkcija, `wind_columns()`/`wind_vector()` v `train_recica_mos.py` —
  **ne podvajaj je**.
- **Kartica (`renderMtrWind`) vedno pove, da je veter umerjen na postajo**, in kaže surov Open-Meteo ob strani. Vsak nov prikaz
  modelskega vetra za Rečico mora povedati, ali je surov ali umerjen; surov model je tu za polovico previsok.
- Veter **ne gre na semafor** (`forecast_verification.json`): tam ga nihče ne meri. Poskusna ocena, ne opozorilo.
- **Zaživi šele po ponovnem učenju** (`mos-train.yml`): model brez `wind` v `leads.<N>` pusti polja `None` in kartica je skrita.
  Test: `tools/test_mtr_wind.py` (v `parity.yml`).

### MTR sneg (v0.6, 2. 1. 2027)

**Od v0.6 velja (ima prednost pred opisom v0.4/v0.5 spodaj):** ARSO vodi novi sneg pod datumom **jutranjega odčitka**, zato je sneg dne d v seriji pod d+1 (`snow_after()`); `p_snow` za dan d pomeni sneg od 7.00 dne d do 7.00 dne d+1. Kdor bere `data/arso-sneg-postaje/` po dnevih, mora upoštevati isti zamik.
`p_snow` je preslikava meritev (`pair_vector()`, dva dni) + **delež modelov z vsaj 1,5 mm pri ≤ 2 °C** (`cold_models`, urni arhiv `data/sneg-hourly-archive.csv`; Filip: če domala vsi modeli kažejo sneg, kartica ne sme pisati 20 %). Skill D+1 0,25 → 0,53 (`docs/model-recica.md`, v0.6). Brez urne napovedi ostane sama preslikava.
`napoved-snega.json` ima tudi `lead: 0` (danes; v dnevnik ne gre); kartica pokaže prvih pet dni od `_snowFrom()`. Ponovno učenje: najprej `sneg-snowfall-eval.yml` (arhiv), nato `sneg-forecast.yml` z `train`.

Poskusna napoved snega za **D+1..D+5** (`tools/train_sneg_mos.py` → `model/sneg-mos.json`, `predict_sneg_mos.py` → `napoved-snega.json` + `data/sneg-forward-log.csv`, `verify_sneg.py` → `data/sneg-verification.json`,
`sneg-forecast.yml` 4×/dan, v sezoni oktober–april; zunaj nje utrip enkrat na dan). **Postaja snega ne meri.** Dva sloja, ki ju ne zamenjuj:

1. **Osnovni model (proksi, `p_proxy`)**: verjetnost »mokrega hladnega dne« na Rečici (padavine ≥ 0,2 mm in T povp. ≤ 1 °C), logit na T, padavinah in deležu mokrih modelov iz štirih modelov (arhiv napovedi, 39 dogodkov, izpuščanje zime: Brier skill +0,20..+0,11 za D+1..D+5; surov prag brez veščine). Proksi je proti opazovanemu snegu precenjeval 3–4× (od 148 proksi dni jih ima ≥ 1 cm novega snega v Gornjem Gradu 38).
2. **Sneg na ARSO postaji (`p_snow`, to kaže kartica)**: možnost **merljivega snega** (nov sneg ≥ 1 cm ob jutranjem odčitku) na **Gornjem Gradu** (ID 1748, 428 m, 9 km od Rečice; glavna postaja). Od v0.4 je to **preslikava meritev na Rečici (T povp., padavine) → sneg na postaji, naučena na VSEH sedmih zimah opazovanj** (2019/20–2025/26; Gornji Grad 52 dni z ≥ 1 cm, Luče 74, Radegunda 106, Solčava 72),
   ne več kalibracija proksija na ~2 zimi arhiva napovedi (v0.3: 34 dogodkov na petih postajah brez znanih imen, skill +0,04..+0,24). Preslikava je logit na iste štiri značilke kot osnovni model (`obs_x()` = `vector()` z deležem mokrih modelov 0/1), ob napovedi pa dobi napovedane vhode. **Preverjeno z izpuščanjem zime na napovedanih vhodih** (model, naučen na opazovanjih ostalih zim, napove sneg iz napovedi izpuščene zime): Gornji Grad skill +0,27, +0,27, +0,21, +0,24, +0,21 (D+1..D+5), AUC 0,96–0,98, povprečna napoved ≈ dejanska pogostost (10 dogodkov v dveh zimah: ocena je groba; Luče, Radegunda, Solčava podobno, +0,2..+0,3).
   **Krčenje proti klimatologiji** (`shrink_logit()`): preslikava ne ve, da so napovedi z vodilnim časom slabše (brez krčenja je bil razred ≥ 50 % pri D+5 napovedan 77 %, dejansko 44 %), zato se logit skrči proti pogostosti snega na postaji (`obs_pp.<id>.shrink`). **Od v0.5 (25. 11. 2026) se shrink izbere iz same preslikave na sneg** (`fit_obs_shrink()`: mreža 1,0…0,4, skupni Brier štirih postaj, zima izpuščena, napovedani vhodi; ob izenačenju zmaga 1,0): D+1 1,0, D+2 1,0, D+3 0,9, D+4 0,9, D+5 0,7. **Prej** je bil shrink naklon kalibracije osnovnega modela (proksi z ostro mejo T ≤ 1 °C, 0,64..0,77) in je bil pri D+1..D+4 prestrog: Brier je bil brez krčenja boljši, srednja napoved pa že enaka dejanski pogostosti. Posledica: 25. 11. 2026 je bil za jutri (T povp. 1,6 °C, 21 mm, vsi modeli in ansambli sneg do nižin; ansambli 64 % ≥ 1 cm na Rečici) prikazan 27 %, zdaj 45 %. `p_snow` še vedno pada z vodilnim časom, a šele od D+3.
   Model nosi vse štiri postaje v dolini (`obs_pp`: 1748 Gornji Grad, 1749 Luče, 1747 Radegunda, 1750 Solčava; `VALLEY_STATIONS`); `napoved-snega.json` ima poleg `p_snow` (glavna postaja) še `stations` po imenu. Višina je zapisana samo, kjer jo je mogoče preveriti v ARSO viru (Gornji Grad 428 m, Radegunda 794 m); višin Luč in Solčave ne navajamo. Gomilsko (3145, Spodnja Savinjska) je shranjeno kot nižinska primerjava, model ga ne uporablja.

- **Podatki in osveževanje**: dnevne serije (višina odeje, novi sneg, padavine) so v `data/arso-sneg-postaje/daily-<id>.json` (prvi vnos iz izvoza iz ARSO arhiva, Filip 9. 11. 2026), jih osvežuje `tools/refresh_arso_sneg.py` (`arso-sneg-refresh.yml`, dnevno; prazna nova vrednost ne prepiše stare; arhiv zaostaja ~9 dni) in piše `osvezeno.json` (vrstica v `REGISTER`, 72 h). **Datum je dan jutranjega odčitka, sneg je padel dan prej** (popravljeno v v0.6; prej je tu pisalo obratno).
- **Kartica `#snow-card`** (»Sneg v dolini — MTR«, za kartico MTR, Filipova odločitev 9. 11. 2026): pet dni, `p_snow` zaokrožen na 5 % (pod 5 % »< 5 %«), besedna ocena (od v0.6 pragovi 5/35/65 % prikazanega odstotka), T povp. modelov in padavine, značka »poskusno«, opomba, ki imenuje postajo Gornji Grad in pove, da ne pove količine ali obleži. `fetchSnowMtr()`/`renderSnowCard()` v `app.js`, klic v `runAdvancedOnly()`,
  brez `simple-keep`. **Višina zaprte kartice je rezervirana v CSS po stopnjah** (13 stopenj od 20,4 rem na namizju do 30,8 rem pri ≤ 327 px, blok `.snow-card{min-height}` v `style.css`): naravna višina se spreminja stopničasto, ker se besedilo lomi različno, in je odvisna tudi od vsebine (negativne temperature, daljše vrednosti), zato je izmerjena na **raznolikem vzorcu** in ne na današnjih podatkih. Ob spremembi besedila ali ploščic poženi `PW=$(npm root -g)/playwright node tools/check_snow_card.mjs` (`PRINT=1` izpiše višine, `WIDTHS=` preglasi seznam širin); izpis »MANJ« pomeni, da je treba stopnjo dvigniti. Zunaj sezone ali ob napaki se skrije, ob starosti > 30 h piše »podatki niso sveži«.
- **Podrobnosti dneva** (9. 11. 2026, Filip): klik, Enter ali presledek na dnevu odpre pod ploščicami ploščo `#snow-detail` (isti razred `pd-detail-wrap` in isti vzorec kot pri »Naslednjih 7 dni«: `toggleSnowDetail()`, Esc in ✕ zapreta in vrneta fokus, drugi dan preklopi). Ploščica je `role="button"` z `aria-expanded`. Plošča: velika možnost za Gornji Grad z besedno oceno in kratko razlago iz povprečne temperature in padavin modelov (`_snowWhy()`, brez trditev o količini ali obleži), **ista ocena za Gornji Grad, Luče, Radegundo in Solčavo** (`stations` v dnevu), kaj vidijo modeli (T povp., padavine, število modelov, proksi »mokri hladni dan« z opombo, da precenjuje 3–4×) in opomba, da je modelska ocena. Pri D+4 in D+5 pove, da se ocena krči proti običajni pogostosti. **Višina postaje pride iz `station_meta` v `napoved-snega.json`** (`predict_sneg_mos.build_payload()` iz `VALLEY_STATIONS`, višina samo, kjer je preverjena), ne iz `app.js`: brez ključa (stara datoteka) višine ne prikaže. Odprta plošča kartico podaljša, kar ni CLS (sproži ga uporabnik). Test: `tools/check_snow_card.mjs`, `test_sneg_mos.py` (payload).
- **Ne dodajaj** centimetrov, višine odeje ali besede »obleži«; zgodbe/FB/IG samodejno ne. **Preverjanje naprej v času** (`verify_sneg.py`): `leads` = `p_proxy` proti IREICA1, `snow` = `p_snow` (samo izdaje različice ≥ 0,4) proti novemu snegu na Gornjem Gradu iz arhiva; do 15 dogodkov na vodilni čas je rezultat zgoden (`min_events`) in se ne tolmači. Šele izmerjen skill naprej v času pove, ali je model res boljši od klimatologije.
- **Živi vir snega (za naprej)**: ARSO `observationAms_si_latest.xml` nosi polje `snow` (višina odeje) tudi za Gornji Grad (GORNJ-GRA_), Radegundo (RADEG-NDA_) in Logarsko dolino; `tools/log_arso_snow_live.py` + `arso-snow-live.yml` (4×/dan, `[skip ci]`) beležita postaje v 35 km v `data/arso-snow-live.csv`. Je globina odeje, ne novi sneg, in ima prednost pred arhivom pri svežini (arhiv zaostaja ~9 dni); v preverjanje še ni vključen. Mozirja, Luč in Solčave v živem viru ni (ročne postaje).
- **ARSO arhiv**: seznama postaj ni (`locations.xml` 500); `webmet/archive/data.xml` sprejme več ID-jev in vrne samo vrednosti (85 padavine, 88 višina odeje, 89 novi sneg), brez imen in koordinat. Arhivski ID-ji niso enaki oznakam živega vira: `GORNJ-GRA_` je v arhivu **1748**, `RADEG-NDA_` **1747**; `METEO-16036` sprejme kot `16036` in vrne samo prazne dni (`tools/arso_resolve_stations.py`, ročno). Pet postaj iz v0.3 (1651, 1652, 1801, 3002, 3152) ostaja v `data/arso-sneg-postaje/` samo za zgodovinski preizkus `eval_snowfall_openmeteo.py` (`OBS_STATIONS_LEGACY`). Pregled: `tools/arso_snow_stations.py`, `arso-snow-stations.yml`. Iz peskovnika `meteo.arso.gov.si` ni dosegljiv.
  Normale 1971–2000 in zimska poročila 2022–2026 niso dnevna resnica. Študija Hrvatin in Zorn (Kronika 73, 2025, DOI 10.56420/Kronika.73.3.18) obravnava dneve s snežno odejo 1961–2024 za Mozirje, Gornji Grad, Luče, Solčavo, Logarsko dolino in Radegundo: samo trendi (Sen), ne dnevni podatki; neodvisno sidro, ne učni niz.
- **Open-Meteo `snowfall`/`snow_depth` (9. 11. 2026, preizkušeno v Actions, `data/sneg-snowfall-eval.json`):** `snow_depth_previous_dayN` je povsod `null`; `snowfall_previous_dayN` obstaja, a je sam šibkejši od logita (AUC 0,60–0,82 proti 0,90–0,92) in v kombinaciji poslabša skill pri izpuščeni zimi. **Ne dodajaj ga v model** brez več zim; podrobnosti v `docs/model-recica.md` (preizkus je tekel na kalibraciji v0.3 na petih neznanih postajah).
- Značilke, proksi in prileganje so v `train_sneg_mos.py` (ena kopija; `tools/ai/eval_sneg.py` jih uvaža). Test: `tools/test_sneg_mos.py` (v `parity.yml`, 65 preverb); vrstici v `REGISTER`. Notranjih meritev model ne bere.

### Verjetnost zmrzali in razlog za popravek (6. 10. 2026)

`predict_recica_mos.py` poleg napovedi zapiše za vsak dan še `p_frost` (P(Tmin ≤ 0 °C),
normalna aproksimacija iz `tmin_sd` × `FROST_SD_K` = 1,15, ker je sd na kartici iz učne
množice in je ~5–15 % prenizek) in `night_regime` (`clear_calm` / `overcast` / `mixed` iz
nočne oblačnosti in vetra). Backtest po mesecih (`tools/ai/eval_frost.py`, 366 dni, 99
zmrzalnih noči): Brier 0,066–0,077 proti 0,197 pri klimatologiji; v srednjem območju
30–70 % je zmrzal pogostejša od napovedi. Pas P10–P90 na kartici je ±1,2816 · `tmax_sd`/`tmin_sd`; ta sd je v `predict_recica_mos.py` pomnožen s
`SD_OOS_K` = 1,05, ker je sd iz učne množice prenizek (pokritost 76–81 % namesto 80 %; z 1,05 je
78–84 %, `tools/ai/eval_mtr_calibration.py`). `p_frost` računa iz surovega sd z lastnim faktorjem. Kartica pokaže »zmrzal N %« (zaokroženo na 5 %,
pod 10 % nič) in razlog; `/sezona/` uporabi isto številko. Razlog (jasno in mirno: popravek
−1,5 °C, oblačno: −0,5 °C) je izmerjen na zadnjem letu — pragovi so v Pythonu, JS le preslika
kodo v stavek (ne podvajaj pragov). `/trendi/` kaže zanesljivostni diagram
(`data/mtr-reliability.json`, ročno z `tools/ai/export_reliability.py`; BACKTEST, ne živo).
**Kazalnika zaupanja iz razhajanja modelov ni** (`tools/ai/eval_confidence.py`: Spearman
0,04–0,19, pri Tmin D+1 in D+3 brez učinka) — semafor, ki ne napove napake, bi bil laž.
**Zima in pas P10–P90 (13. 12. 2026, `docs/model-recica.md`, `tools/ai/eval_mtr8_winter.py`):** zima je težja tudi za surov Open-Meteo, dobitek MTR je pozimi ~11 % proti ~18 % čez vse leto, novembra in decembra 2026 je MTR pri Tmax celo slabši od surovega (pristranskost +0,9 / +1,25 °C). Z dnevnimi značilkami je mogoče pridobiti kvečjemu ~0,05 °C; napake prejšnjih dni in drsni popravek ne pomagajo. Jasna napaka je bil enoten K = 1,05 v pasu: pozimi je bila pokritost 59–73 % (živo novembra in decembra 60 %) namesto 80 %, zato `walk_forward_cv` meri pokritost po sezonah in učenje zapiše `band_k.<cilj>.cold` (samo razširitev, ≥ 60 hladnih dni; `predict_day` ga uporabi z linearnim prehodom 14. 10.–1. 11. in 3. 3.–20. 3.). Točkovna napoved in `p_frost` se ne spremenita; učinek po ponovnem učenju (`mos-train.yml`).

### Kartica MTR na naslovni strani je GRAFIČNA, ne tabela

Zavihek `#tab-mtr` je bil do 13. 9. 2026 seznam številk v vrsticah in je bil
nepregleden: bralec je moral popravek modela sestaviti v glavi, grafa ni bilo
nobenega. Zdaj to pokaže geometrija:

- **Hero graf** (`drawMtrChart()`) — zadnjih 14 IZMERJENIH dni postaje, nato 3
  dnevi napovedi MTR s pasom negotovosti (P10–P90) in Open-Meteo kot
  primerjalno črto. Razmik med zeleno in vijolično črto **je** popravek modela.
  Napovedni del ima rahlo podlago, ker je subjekt kartice napoved, preteklost
  pa kontekst.
- **Kartica stoji na dveh mestih in koda se ne podvaja.** Polna je na zavihku
  (`mos-`), skrajšana na naslovni strani takoj za 7-dnevno napovedjo
  (`hmos-`, brez KPI-jev in dvoboja — natančnost se razlaga na enem mestu).
  Montaže so samo id-predpone v `MTR_MOUNT_IDS`; risalne funkcije sprejmejo
  predpono, `renderMtrCard()` pa prerisuje vse najdene. Nova kartica torej ne
  pomeni nove kode — dovolj je predpona tu in elementi v HTML. Stanje (izbrana
  meritev) je skupno, zato preklop na eni kartici velja za obe. Prej je bil na
  naslovni strani samo skok na zavihek (`.mtr-jump-card`, "ne podvojena
  kartica"); od 13. 9. 2026 je tam graf, skok pa je ostal kot noga kartice.
- **Dnevne ploščice, KPI ploščice in "dvoboj"** (`drawMtrDuel()`) — za vsak
  razrešen dan stolpec v smeri vira, ki je bil bližje meritvi; višina je
  razlika napak. Semafor vseh štirih virov (`/tocnost-napovedi/`) in rolling
  trend po sezonah (`/trendi/`) ostaneta na svojih straneh — tu je samo MTR
  proti Open-Meteu, ker je prav ta razlika trditev te kartice.
- **Preklopnik Tmax/Tmin** prerisuje vse štiri dele. Model popravlja obe
  meritvi po svoje (podnevi navzgor, ponoči navzdol), zato sta to dve zgodbi
  in ne ena — tudi dvoboj se izide drugače (Tmax 26/40, Tmin 21/40).
- **Vse kartice zavihka so grafične, brez tabel in vrstic s številkami** (25. 10. 2026). Veter (`renderMtrWind`: stolpec
  umerjeno + navpična oznaka surovega Open-Meteo, skupna os), »Jasne noči so njegov teren« (`renderMtrSituations`: par
  stolpcev MTR / Open-Meteo na skupni lestvici napake, odstotek ob paru) in »Kje se je zmotil« (`renderMtrMisses`: stolpec
  odstopanja od ničle, ARSO kot oznaka na isti lestvici, zgoraj delež napovedi v ±1 °C) uporabljajo iste barve serij
  (`MTR_CC`) kot hero graf in drugo mnenje WN2. Številke ostanejo v besedilu ob stolpcu in v `aria-label` vrstice.
  Nova kartica na tem zavihku naj bo grafična po istem vzorcu (`wn2-legend` za legendo, `MTR_CC` za barve), ne tabela.

Pravila, ki jih ne obračaj:

- **Barve serij so IZRAČUNANE, ne izbrane na oko.** Par `#059669`/`#a855f7`
  (temna tema) in `#047857`/`#6d28d9` (svetla) gre skozi vseh šest testov
  palete — svetlost, kroma, ločljivost pri barvni slepoti, kontrast proti
  podlagi. Znamčna zelena `#34d399` ostane na znački in logotipu, v graf pa ne
  gre: na tem zelo temnem ozadju pade test svetlosti. Če menjaš barve, jih
  spet poženi skozi validator (skill `dataviz`,
  `scripts/validate_palette.js`), ne ugibaj — prav ugibanje je bilo vzrok, da
  je bil prejšnji poskus neberljiv.
- **Meritve so ravne daljice med dnevi, ne zglajena krivulja.** `smoothPath()`
  bi med dvema dnevoma narisal preval pod izmerjeni minimum oziroma nad
  maksimum — torej vrednosti, ki jih postaja ni izmerila. Zglajena je lahko
  urna serija, dnevna ne.
- **viewBox je odziven** (`narrow` v obeh risalnih funkcijah): na ozkem
  zaslonu se enak viewBox stisne v pas in pisava pade pod 5 px. Ožji viewBox
  pomeni sorazmerno večjo pisavo; preteklost se hkrati skrajša na 8 dni, da se
  točke ne zlepijo. Ob prestopu praga prerisuje poslušalec `resize`.
- **Osne oznake nosijo barvo besedila, ne barve serije** — identiteto nosijo
  črte, legenda in neposredni oznaki ob koncu črt.
- `forecast_verification.json` bereta ta kartica in značka zaupanja v heroju —
  gre skozi `_verifOnce()`, da se 46 kB datoteka prenese enkrat.
- Grafi nosijo barve v atributih SVG, ne v CSS, zato jih `setTheme()` ob
  menjavi teme izrecno preriše (`renderMtrCard()`).
- Četrti vir na semaforju je **ECMWF AIFS** (`models=ecmwf_aifs025_single` prek
  Open-Meteo) — AI model, ki ga Windy prikazuje kot 15-dnevni podaljšek modela
  ECMWF. Edini vir tu z arhivom preteklih napovedi, zato ga
  `tools/backfill_aifs_verification.py` napolni tudi za nazaj; isti skript v
  workflowu zapolni dneve, ki bi viru ušli. Ločljivost 0,25° pomeni, da doline
  ne vidi — na semaforju je zato pošteno, a slabo, in tako je tudi povedano.
- Peti vir je **Google DeepMind WeatherNext 2** (ključ `wn2`, povprečje 64
  članov `google_weathernext2_ensemble_mean`), dodan 7. 10. 2026. Open-Meteo ga
  streže na **ensemble API-ju**, ne na `/v1/forecast` (`ENSEMBLE_API` v
  `verify_forecasts.py`). Arhiv `*_previous_dayN` ima šele od 4. 9. 2026 in je
  **drseče okno ~92 dni** — kar dnevni tek zamudi za več kot tri mesece, je
  izgubljeno. Starejši datumi na ensemble API-ju so zlepljeni najsvežejši teki,
  ne napoved dan prej — **ne polni semaforja z njimi**. Isti skript
  (`backfill_aifs_verification.py`, `SOURCES`) polni oba AI modela.
  WeatherNext 3 (3. 9. 2026; urno, 5 km temperatura in rosišče, 10 km ostalo, učen tudi na postajnih meritvah) prek Open-Meteo ni.
  **Filip ima dostop odobren (28. 11. 2026)** prek obrazca WeatherNext Data Request (Cloud Storage Zarr, Earth Engine, BigQuery) in je po lastnem poročilu od Googla dobil
  odgovor, da raba velja tudi za delno komercialno stran in da smemo vse, kar smo vprašali; **besedila odgovora v repozitoriju ni** (pred javno objavo napovedi ali primerjav ga
  priloži v `docs/`). Pogoji: realni podatki (čas < 1 h nazaj in prihodnost) = GDM Real-Time Weather Forecasting Experimental Data Terms, starejši CC BY 4.0 (disclaimer pravi mejo 1 h,
  PDF s pogoji 48 h; navedba iz Googlovega vira: »eksperimentalno, ni validirano za rabo v praksi« — to mora ostati vidno ob vsakem prikazu). **Za nas: statistična zbirka**
  `gs://weathernext3_statistics_spatial/weathernext_3_0_0_statistics/zarr/` (mean, p10…p90, urni koraki, brez `Requester Pays`); surov ansambel `gs://weathernext3_spatial/…` ima `Requester Pays`
  (prenos plača projekt, strežnik `us-east1`). Arhiv od 2024 (do konca 2025 osem tekov na dan, od 2026 24), 15 dni naprej pri tekih 00/06/12/18, 48 h pri vmesnih. Dostop do Actions bo potreboval
  servisni račun na seznamu in secret `GCP_SA_KEY` (ključ nikoli v klepet ali repozitorij). **Dostop za servisni račun deluje (8. 12. 2026)**; `tools/log_wn3.py` + `wn3-log.yml` (dnevno 09:40 UTC, ročno `probe`/`log`/`backfill`) **z zamikom** (od 8. 12. 2026: `log` prebere iz arhiva samo teke, katerih dnevi D+1..D+3 so že mimo, `delayed_window()`; `save_rows()` zavrže vsak dan od današnjega naprej, `drop_realtime()`) zapiše D+1..D+3 za Rečico v `data/wn3-forward-log.csv` (`station_head_temperature_2m` ensemblsko povprečje urnih vrednosti na 0,05°, p10/p90, padavine 0,1°; vrstica v `REGISTER`; test `test_wn3_log.py`). **Zbirka objavi mapo teka, preden so podatki zapisani** (8. 12. 2026: `20261208_00hr` brez vrednosti): `find_init()` preskoči nepopoln tek in vzame prejšnjega, vrstica nosi `init_time`. **Javna raba (8. 12. 2026, Filip: »lahko uporabljam wn podatke«):** WN3 je v tabeli »AI modeli« na `/test-napovedi/` (`AI_ENSEMBLE_LABELS`, `wn3_station_head`; `compute_forecast_test_metrics.py` bere `data/wn3-forward-log.csv`). **Pisna podlaga je v `docs/wn3-pogoji.md`** (8. 12. 2026, iz Googlovih sporočil in pogojev): pretekli podatki (čas ≥ 1 h nazaj) so CC BY 4.0 (navedba © Google LLC, povezava na licenco, opis sprememb), realni (danes in naprej) samo interno ali kot izdelek z dodano vrednostjo, iz katerega WN3 ni razbrati (npr. MTR z WN3 kot vhodom, z Googlovo navedbo); **surove napovedi WN3 za danes ali naprej se javno ne prikazujejo in ne commitajo** (repozitorij je javen). Izrecnega pisnega dovoljenja za komercialno rabo v nabiralniku ni. Ob vsakem prikazu mora ostati besedilo, da so Googlovi podatki **eksperimentalni in niso validirani za rabo v praksi** (v tabeli ga piše `generate_test_napovedi_page.py`). WN3 je v primerjavi **neobvezen** (`AI_OPTIONAL`): vstopi šele s 15 skupnimi dnevi z ostalimi AI modeli, sicer tabela ostane kakršna je. **Zgodovina za nazaj:** `wn3-log.yml` mode `backfill` (`from`, `to`, `days`) vzame tek 00 UTC iz arhiva zbirke za vsak dan (`2026_to_present`, od 2026-01-01; ponovni zagon je varen, dan brez popolnega teka se izpusti), 8. 12. 2026 sprožen za celo leto, 1. 1.–6. 12. (D+1..D+3; dnevnik ima ~1017 vrstic, prvi tek 1. 1. 2026). Dnevna napaka ni povprečje dnevnih ekstremov članov, ampak ekstrem ansamblskega povprečja urnih vrednosti, zato je Tmax nekoliko nižji, Tmin višji kot pri povprečju članov. **Semafor (8. 12. 2026):** WN3 je šesti vir na `/tocnost-napovedi/` (ključ `wn3` v `forecast_verification.json`): `verify_forecasts.fill_wn3()` ob vsakem teku prepiše D+1 (tek 00 UTC dan prej, samo teki od izida) iz `data/wn3-forward-log.csv` na že razrešene dni, ki WN3 še nimajo (zamrznjeno, ne prepisuje); dnevnik zaostaja nekaj dni, zato zadnji dnevi WN3 dobijo pozneje. **Vsak klic `build_record()` mora podati `wn3`** (sicer ga zbriše; tudi `backfill_aifs_verification.py`). Barva `#d95926` (validator, zadnja v vrstnem redu). Test `test_wn3_semafor.py`. Stanje po fazah načrta: `docs/weathernext3.md`. **Ni narejeno:** WN3 v MTR kot značilka, na naslovnici, ocena po vodilnih časih v urah, `/zgresitve/` in igra `/napovej/` (svoja seznama virov); padavine WN3 so v dnevniku, a se v tabeli AI ne primerjajo (samo Tmax). **Celica 0,05° (8. 12. 2026): NE najbližje vozlišče.** Rečica leži skoraj na sredini med vozliščema 46,30 in 46,35; najbližje (46,35 / 14,90) je na pobočju (~955 m po DEM) in je dalo Tmax ~3,5 °C prenizek (tako je bilo nekaj ur javno na `/test-napovedi/`). Pravilo, izbrano vnaprej: najbližje vozlišče z višino DEM največ 100 m nad postajo (`pick_cell()`, višine `data/wn3-cells-elev.json`) → `CELL_0P05` = 46,30 / 14,90 (413 m); `point()` ob drugi celici pade, test zahteva, da ima dnevnik samo to celico. Diagnostika 25 celic (`data/wn3-cells.csv`, `docs/analiza-wn3.md`): napaka Tmax narašča z višino vozlišča; s celico na dnu doline je WN3 pri D+1 Tmax enak ICON in značilno boljši od IFS, AIFS in WN2 (95 dni od izida). Ocena: `python3 tools/ai/eval_wn3.py [--cells]` (parno na skupnih dnevih, teki pred `RELEASE_DATE` 3. 9. 2026 ločeni, ker so naknadno izračunani). **Nova točka (kraj) za WN3 = najprej preveri višino vozlišča**, nikoli samo najbližje. **WN3 kot dodatek k MTR (predpreizkus 8. 12. 2026, `tools/ai/eval_mtr_wn3.py`, `docs/analiza-wn3-mtr.md`):** na 92 dneh (D+1, navzkrižno po tednih, bootstrap po tednih) kombinacija MTR + WN3 zmanjša MAE za 0,04 °C (Tmax) in 0,07–0,10 °C (Tmin), a interval vključuje ničlo: **ni vgrajeno**. Ponovi, ko bo ≥ 180 dni tekov po izidu; vgradnja šele z walk-forward po mesecih v `train_recica_mos.py` in z Googlovo navedbo za izdelek z dodano vrednostjo (`docs/wn3-pogoji.md`).
  Googlov Maps **Weather API ne uporabljaj**: pogoji (21.1) prepovedujejo rabo v
  vremenski aplikaciji, napoved pa sme ostati shranjena največ 24 ur.
- Na `/test-napovedi/` so AI ansambli (WN2, AIFS ENS, AIFS Europe) **ločena
  tabela na istih dneh** kot referenčni modeli (`AI_ENSEMBLE_LABELS` /
  `AI_REFERENCE` v `compute_forecast_test_metrics.py`), ne v glavni lestvici —
  mesec proti dvema letoma ni isto merilo.
- Na kartici MTR je razpon WN2 (P10–P90 iz članov, `wn2` v
  `napoved-modela.json`) samo **kartica z vrsticami** (`renderMtrWn2()`, `#mos-wn2`; popravek `renderMtrWhy()` je kartica s ploščicami), ne
  tretja črta v grafu — barve grafa so validirane. Ni značilka modela: na 31
  dneh je imela razlika WN2−Open-Meteo nekaj signala za napako Tmax, a za
  učenje je vzorec premajhen. Ponovno preveri, ko se nabere pol leta.
- **`--multi-tmax`** (od 6. 10. 2026, v `mos-train.yml`): za tmax so dodane značilke Tmax drugih
  modelov (`MULTI_FEATURES`; vir pri učenju `data/forecast-archive.csv`, pri napovedi živi klic
  `models=<id>` v `predict_recica_mos.fetch_live_multi`). Walk-forward: D+1 1,11→1,04, D+2 1,34→1,24,
  D+3 1,53→1,40 °C. Pri tminu je dobiček šum (ni vklopljeno). Vse ostale poskuse, ki niso uspeli
  (LightGBM, ERA5, kazalnik zaupanja), glej `docs/model-recica.md`.
- Značilke gradi ena sama funkcija (`train_recica_mos.daily_features`), ki jo
  napovedovalnik uvozi. **Ne podvajaj je** — dva prepisa se razideta in model
  tiho dobiva druge vhode, kot jih pozna.
- **Kdaj MTR pomaga** (`/trendi/`, 1. 10. 2026): `compute_mtr_accuracy_metrics.py` razčleni D+1
  po vremenskem položaju dneva iz meritev postaje (`situation_of()`: jasen in miren —
  razpon ≥ 14 °C brez dežja; moker ≥ 1 mm; vmes). Prvi rezultat (avg–sep): ob jasnih dneh
  Tmax 0,69 proti 1,54 °C, ob mokrih dneh Tmin skoraj brez koristi, v »vmes« Tmin celo
  slabši od Open-Meteo. Stran to pove z rdečo — ne skrivaj negativnega rezultata.
- Model se uči **samo** iz `history.json` in Open-Meteo. Nobenih notranjih
  meritev; datoteka `all_Rečiškapstaja(...).xlsx` ima stolpce `Indoor` in se v
  tem cevovodu ne uporablja.

### Open-Meteo klic ima retry — en spodleteli poskus ne sme sesuti teka

19.–20. 9. 2026 je bilo v eni uri sedem zaporednih tekov `gobe-forecast.yml`
neuspešnih zaradi prehodnih napak proti Open-Meteo (SSL handshake/read
timeout) — vsakič je en sam spodleteli klic (97 lokacij v enem zahtevku je
velika, počasna poizvedba) takoj sesul cel tek, ročno ponavljanje celega
delovnega toka pa počasno in drago v primerjavi s tem, da skripta sama
počaka in poskusi znova.

- `gobe_model.fetch_forecast()` zdaj ob `URLError`/`TimeoutError`/
  `JSONDecodeError` počaka in poskusi znova — `FETCH_RETRY_DELAYS_S = (5, 15,
  45)` sekund, torej do 4 poskusov skupaj. Oba klicatelja
  (`gobe_model.py` in `generate_gobe_page.py`) to dobita zastonj, ker gre
  skozi isto funkcijo — **ne podvajaj retry logike na klicnem mestu**.
- Po izčrpanih poskusih funkcija vrže zadnjo napako naprej — oba klicatelja jo
  še vedno lovita in končata z `sys.exit(1)` (raje jasna napaka v logu kot
  napol zapisana stran), samo da je zdaj to zadnja možnost, ne prva.
- `generate_gobe_page.py`-jev `except` je ob tem popravku dobil še
  `json.JSONDecodeError` (prej ga ni lovil, `gobe_model.py`-jev ga je) — brez
  tega bi ta specifična napaka po izčrpanih poskusih ušla kot nepričakovan
  sledljivostni izpis namesto standardnega "✗ Open-Meteo: …".

## Test napovedi (`/test-napovedi/`) — primerjava modelov proti IREICA1

Ločeno od `/tocnost-napovedi/` (ta meri samo ARSO+Open-Meteo+MTR pri D+1, dan za
dnem). `/test-napovedi/` meri **pet Open-Meteo virov (ECMWF IFS, ICON, GFS,
ARPEGE, best_match) po vodilnem času D+1..D+7**, z izhodiščema klimatologija in
persistenca — ker Open-Meteo Previous Runs API (`previous-runs-api.open-meteo.com`,
spremenljivke `..._previous_dayN`) za te modele arhivira nazaj do sredine 2024,
je bilo možno enkraten backfill namesto čakanja na sprotno beleženje.

- `tools/build_forecast_archive.py` — zajame urne `_previous_day1..7` vrednosti,
  agregira v dnevni Tmax/Tmin/padavine **po lokalnem času (Europe/Ljubljana)** in
  piše `data/forecast-archive.csv` (dodaja samo nove vrstice, arhiva ne prepisuje).
  Dnevni tek kliče z majhnim `--past-days` (10) — poln backfill (~820) je bil
  enkraten.
- `tools/log_forward_forecasts.py` — ARSO (prek Worker `/arso-forecast`) in
  Yr/MET Norway (`api.met.no`, obvezen User-Agent) nimata arhiva nazaj, zato se
  beležita sproti od uvedbe naprej, v isto shemo kot zgoraj
  (`data/forecast-forward-log.csv`) — `tools/compute_forecast_test_metrics.py`
  ju bere po isti poti, samo z manj zgodovine.
- `tools/log_hourly_observations.py` — urne meritve IREICA1 za bodočo analizo
  "pristranskost po urah dneva" iz prvotnega načrta. **Ecowitt vrne polno 5-min
  ločljivost samo za zadnjih ~90 dni** (starejše poizvedbe so na strežniku že
  podvzorčene na ~6 točk/dan — preverjeno ob gradnji, ni v Ecowitt dokumentaciji)
  — zato tega ni šlo zapolniti za nazaj kot arhiv napovedi zgoraj, samo od zdaj
  naprej. Ker bi hkrati potrebovali tudi urne (ne dnevne) napovedi vseh petih
  virov za nazaj — kar bi `data/forecast-archive.csv` napihnilo ~150×, na
  velikost, ki v repozitorij ne sodi — stran namesto tega prikaže primerjavo
  Tmax- proti Tmin-pristranskosti pri D+1 (ista zgodba — spregledana nočna
  inverzija — brez urnega arhiva).
  **Od 6. 10. 2026** zapis nosi še zunanja polja `dewpoint_c`, `wind_kmh`, `gust_kmh`,
  `pressure_hpa`, `solar_wm2` (priprava na urni popravek napovedi; notranjih blokov ne
  bere). Zgodovina za nazaj ne obstaja — `--backfill 85` (ročno, z Ecowitt secreti) dopolni
  prazna polja za zadnjih ~85 dni, preden jih Ecowitt podvzorči. Test: `tools/test_hourly_log.py`.
- `tools/log_ensemble_forecasts.py` (od 6. 10. 2026, korak v `test-napovedi-daily.yml`) —
  dnevni zajem ansamblov ECMWF ENS, ICON-EPS in GEFS v `data/ensemble-forward-log.csv`
  (razpon članov Tmax/Tmin, `p_wet`, `p_frost`). Ansambli nimajo arhiva nazaj, zato se
  zgodovina za verjetnostni model (zmrzal, padavine) nabira samo s tekočim zajemom.
  Na strani se ne prikazuje. Test: `tools/test_ensemble_log.py`.
- `tools/log_profile_forecasts.py` (od 24. 10. 2026, korak v `test-napovedi-daily.yml`) — dnevni zajem PRAVIH napovedi
  višinskega profila (T925/T850 → stabilnost), oblačnosti po slojih, snega, vlage tal in mejne plasti za D+1..D+3 v
  `data/profile-forward-log.csv`. Open-Meteo za te spremenljivke nima arhiva `previous_dayN`; poskus iz zlepljenih serij
  (`tools/ai/eval_mtr4.py`) ni ločil dobitka od uhajanja informacije (docs/model-recica.md, »Poskusi 24. 10. 2026«), zato se
  pošteni podatki nabirajo samo s tekočim zajemom — vsak dan zamujenega zajema je izgubljen. Agregacija je ena funkcija
  (`daily_columns()`), ki jo uvaža tudi eval. **Ne dodajaj teh značilk v MTR, dokler niso izmerjene na tem dnevniku.**
  Test: `tools/test_profile_log.py`.
- `tools/compute_forecast_test_metrics.py` — MAE/bias/RMSE/delež >3 °C in
  kontingenčna tabela za padavine (0,2 in 5 mm), po (vir, vodilni čas), proti
  klimatologiji (±7 dni okoli koledarskega dne, iz cele postajne zgodovine —
  ne ERA5, postaja ima dovolj let sama) in persistenci. Piše
  `data/test-napovedi.json`.
- `tools/generate_test_napovedi_page.py` — `test-napovedi/index.html` (grafi so
  inline SVG, izrisani v brskalniku iz `/data/test-napovedi.json` — isti vzorec
  kot `TREND_JS` v `generate_gobe_page.py`, brez zunanjih JS knjižnic) in javni
  `test-napovedi/podatki.csv` (samo razrešeni dnevi, licenca CC BY 4.0 v glavi).
- `tools/generate_forecast_test_post.py` — mesečni povzetek (predloga s pravimi
  izračunanimi številkami, brez LLM osnutka — isti vzorec kot
  `invasive_watch.py` — nato en prehod lekture prek `generate_daily_post.call_lektor`).
  `--wire` pokliče `wire_all()`.
- **FB/IG objava je namenoma izklopljena** za mesečni članek (drugače od ostalih
  petih objavljalnih workflowov) — nova vrsta vsebine, prva objava naj gre skozi
  ročni pregled, preden se doda.
- Delavna toka: `test-napovedi-daily.yml` (01:50 UTC, po `update-history.yml` in
  `forecast-verify.yml`) in `test-napovedi-monthly.yml` (1. v mesecu, 05:15 UTC).

## »Prehiti model« (`/napovej/`) — igralec kot peti tekmovalec semaforja

Igra, v kateri obiskovalec vsak dan napove jutrišnjo najvišjo/najnižjo temperaturo
in dež za Rečico, naslednje jutro pa ga oceni meritev IREICA1 — po istem pravilu
kot ARSO, Open-Meteo, MTR in ECMWF AIFS na `/tocnost-napovedi/`. Druga igra na
strani (prva je »Termika«, `/igra/`) in namenoma po istem vzorcu: Python sestavi
krog dneva, JS ga samo igra.

- **Nasprotniki se NE zajemajo na novo.** `tools/generate_napovej_page.py` bere
  `tools/.forecast_pending.json` (čakajoče napovedi za jutri, zapiše jih
  `verify_forecasts.py`) in `forecast_verification.json` (razrešeni dnevi). Drug
  zajem bi pomenil drugo napoved pod istim imenom in dva semaforja, ki se
  razideta — isto načelo kot `daily_features` pri MTR. Zato skript teče v
  `forecast-verify.yml`, takoj za `generate_tocnost_page.py`, in nikjer drugje.
- **Glavna ocena teče samo po temperaturah.** ARSO objavlja besedno napoved brez
  milimetrov, MTR pa verjetnost padavin (`pop`), ne količine — skupna ocena po
  dežju bi merila štiri vire po treh različnih merilih. Dež je zato ločena mera:
  ali je vir zadel, da bo padlo vsaj **0,2 mm**. Ta prag je isti kot `WET_DAY_MM`
  v `verify_forecasts.py` in `MOKER_MM` v `napovej/napovej.js` — če ga
  spreminjaš, spremeni na vseh treh mestih.
- **Modeli se v sezonski statistiki merijo SAMO na dnevih, ki jih je igralec
  igral.** Sicer bi bila na isti tabeli tvojih pet dni proti njihovim petdesetim,
  kar sta dve različni meritvi in ne primerjava.
- **Osebna zgodovina je v `localStorage`, javna lestvica pa je overjena na
  strežniku — ločeno, ne mešaj ju.** »Tvoja sezona« (niz, sezonska statistika)
  ostane samo v brskalniku, oddana napoved se zaklene (`shrani()` obstoječega
  vnosa ne prepiše), a ker vse teče pri igralcu, jo je mogoče prirediti — to je
  namerno, ni računa in ni gesla. Javna lestvica (dan/teden/mesec, kartica
  »Lestvica« na strani) gre prek `COUNTER_KV` (kot je bilo predvideno), a NE
  tako, da bi igralec sam odddal svoj rezultat: `posljiNaLestvico()` v
  napovej.js ob zaklepu (isti trenutek kot `shrani()`) pošlje samo *napoved*
  (še ne rezultat) na `POST /napovej/vnos` v worker.js — datum mora biti
  natanko jutrišnji (Ljubljana), en vnos na (datum, igralec), ni popravljiv.
  `_cronScoreNapovej()` (nov Cron Trigger `5 2 * * *` v `wrangler.toml`, 30 min
  po `forecast-verify.yml`) naslednje jutro sam prebere
  `forecast_verification.json` z meteorec.si in oceni vsak oddan vnos proti
  dejanski meritvi — ISTA formula točk kot `oceni()`/`tocke()` v napovej.js,
  namerna podvojitev (worker nima dostopa do klientske kode, isto načelo kot
  `_smerBesedilo`/`_ltgDecode` drugod v worker.js; če spremeniš `TOL_T` ali
  formulo, spremeni na obeh mestih). Zapiše `napovej:dan:<datum>` (javen
  seznam) ter za teden/mesec najboljši dan vsakega igralca (`napovej:teden:
  <YYYY-Www>`, `napovej:mesec:<YYYY-MM>`) — "high score" obdobja, ne vsota.
  `GET /napovej/lestvica?obdobje=dan|teden|mesec` servira top 10, `napovej.js`
  (`izrisiLestvico()`) jih izriše v kartici. Igralec je naslovljen po
  naključnem id-ju v `localStorage` (`meteorec-napovej-igralec`), vzdevek
  (`meteorec-napovej-ime`) je prostovoljen okras, ne identiteta, in gre skozi
  `escHtml()` pri izrisu (uporabniško besedilo, vrnjeno vsem obiskovalcem).
- **Krog je vedno za JUTRI.** Za dan, ki že teče, igra napovedi ne sprejema
  (`odprt()`); ob izpadu dnevnega teka ostane stari krog in stran to označi —
  raje star podatek kot prazna stran, a brez pobiranja napovedi za nazaj.
- Model (ocenjevanje, sezona, niz) je v `napovej/napovej.js` ločen od prikaza in
  izvožen za Node; preverja ga `tools/test_napovej.mjs`, ki teče v istem
  workflowu pred objavo — isto kot `test_igra.mjs` pri Termiki.
- Stran je v `CORE` v `tools/seo_audit.py`, v `llms.txt` in med hitrimi
  povezavami na naslovni strani; datoteki `napovej/napovej.css` in
  `napovej.js` sta v `asset-versions.yml`.

