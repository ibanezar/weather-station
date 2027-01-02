---
name: strani-vsakdan
description: Strani »vreme za …« (astma, migrena, sklepi, ADHD, vrtnarji, kolesarji, čebelarji, ribolov, psi), agrometeo, strani po zamisli 18. 11. (adventni koledar, Vreme 2026, zgrešitve, rojstni dan, nebo nocoj, sončna elektrarna), opozorila po ocenah. Uporabi pri day_score_common.py, vsakdan-forecast.yml in teh straneh.
---

# strani-vsakdan

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Strani po zamisli 18. 11. 2026 (adventni koledar, Vreme 2026, zgrešitve, rojstni dan, nebo nocoj, sončna elektrarna)

Šest strani brez novih podatkovnih virov in brez Claude API-ja; vse so v `CORE` (`seo_audit.py`), `llms.txt` in imajo test v `parity.yml` ter mutacije v `mutation_check.py`. Nobena ni v workflowu (podatki se spreminjajo počasi): po novem letu / večji posodobitvi `history.json` poženi generator ročno in commitaj.

- **`/adventni-koledar/`** (`generate_advent_page.py`, `adventni-koledar/advent.js`): 24 vrat, vsaka eno izračunano dejstvo za koledarski dan 1.–24. 12. (najhladnejša noč, najtoplejši dan, največ padavin, povprečje, zmrzal, sunek; vrsta po `KINDS`). Vrata odpre JS po datumu v Ljubljani (`?dan=N` za predogled), januar = vsa odprta. Vsebina je v HTML (JSON); zgodovinski podatki, ne napoved. Test: `test_advent.mjs`.
- **`/vreme-2026/`** (`generate_wrapped_page.py`): letni pregled do zadnjega dne meritve (najhladnejša noč, najtoplejši/najmokrejši dan, sunek, zmrzalne noči, vroči dnevi ≥ 30 °C, dnevi z dežjem, padavine); dnevi brez meritve se ne štejejo, pokritost je izpisana; **ob koncu leta ga osveži ročno** (do takrat je delen, tako piše). Osebna različica (shranjeni kraji) NI narejena. Test: `test_wrapped.py` (neodvisen izračun iz `history.json`).
- **`/zgresitve/`** (`generate_zgresitve_page.py`): za vsak mesec z ≥ 15 razrešenimi dnevi trije dnevi z največjo absolutno napako katerega koli vira (ARSO, Open-Meteo, AIFS, WN2, MTR) iz `forecast_verification.json`, s tabelo vseh virov. Pregled dni, ne ocena kakovosti (za to je `/tocnost-napovedi/`); ARSO je napoved za Ljubno. Po koncu meseca poženi ročno. Test: `test_zgresitve.py`.
- **`/rojstnodnevno-vreme/` »Vreme na dan, ko ste se rodili«** (prenova 25. 12. 2026): datum in kraj (292 krajev, od 1. 1. 1950), WebGL-prizor (medvedek ob oknu), vsi rojstni dnevi, koledar vseh datumov, slika za deljenje, Brahmsova Uspavanka (Gregor Quendel, CC BY 4.0, navedba obvezna na strani in v opisu videa).
  - **Podatki so enkratni in ročni:** `era5_arhiv.py <mapa>` (urni ERA5/ERA5-Land iz odprtega arhiva Open-Meteo na AWS, ~40 min, brez dnevne kvote API-ja) → `rojstni_podatki.py <mapa> --preveri <GHCN>` (umeritev, `tools/rojstni_popravek.json`) → `--zapisi` (`v/`, `t/`, `kraji.json`) → `rojstni_izid.mjs` (`izid.json`) → `generate_rojstni_page.py`. Ponovi po novem letu.
  - **To je izračun, ne meritev;** stran navede napako na izpuščeni postaji. Meritve postaj (GHCN, vir ECA&D, nekomercialna raba) so samo za preverbo in umeritev: posameznih vrednosti ne objavljamo. Izmerjen dan padavin teče od 7. do 7. ure naslednjega dne.
  - Zapis je v JS (`odpri()`, `dan()`) in v `rojstni_podatki.py` (`zapisi()`): spremeni oba, `test_rojstni.mjs` bere prave datoteke. Temperatura kraja je razlika do osnove celice; zapis ene celice brez krajev iz iste izdaje je neuporaben, zato vedno zapiši vse.
  - `prizor.js` je čista funkcija stanja (stran, slika, OG, video `tools/rojstni_video.html`). Dnevno teče samo generator (`seo-smart-routine.yml`) zaradi `postaja.json` (Rečica, zunanje meritve od 2019).
  - Vpisani datum in ime ne gresta na strežnik, v naslov strani ali v analitiko. Tako naj ostane.
- **`/nebo-nocoj/`** (`generate_nebo_page.py`, `nebo.js`): brskalnik prebere NOAA SWPC (napoved Kp) in Open-Meteo (oblačnost 20–5 h); sij »možen« samo ob Kp ≥ 7 IN nočni oblačnosti < 70 % (Kp 6 je mejno; brez podatka ne trdi nič; **prag je pravilo palca, ne garancija**). Roji (IMO: Leonidi 17. 11., Geminidi 14. 12., Ursidi 22. 12., Kvadrantidi 3. 1.; ZHR 15/150/10/110) z lunino osvetljenostjo (preprost sinodični model, ±1 dan). **Opozorilo na telefon (19. 11. 2026, izbirno, `worker.js` »Nebo alarm«):** gradnik na strani (`#nb-alarm`, kljukici »vrh roja« in »možen sij«), ločen seznam `push/nebo-subs.json` (`site:"nebo"` v `/push/subscribe`, brez kljukic = odjava s tega seznama, brskalnika ne odjavi), cron `_cronCheckNebo` (`CRON_JOBS.nebo`, enkrat na uro, **samo zvečer 17–23**, brez naročnikov virov ne kliče). **Roji:** obvestilo na večer vrha (`NEBO_SHOWERS` ↔ `SHOWERS` v `nebo.js`), če je nočna oblačnost (20–5) < 70 %, z lunino osvetljenostjo. **Sij:** napovedani Kp (največ od −3 h do +24 h) ≥ 7 IN oblačnost < 70 %. Največ eno obvestilo na vrsto in večer (`st.sij`/`st.roji` = lokalni datum). **Brez podatka o oblačnosti se ne pošlje nič.** Splošni alarm za sij (`_cronCheckAurora`, vsem naročnikom, samo opazovani Kp, brez oblačnosti) ostaja; nebo alarm ima isti `tag: "wx-aurora"`, da obvestili na isti napravi ne podvojita. NOAA vrstice se berejo kot seznami z glavo ALI objekti (`_nebKpMax()`), ker oblike iz peskovnika ni bilo mogoče preveriti: **po deployu preveri `/health` (`nebo`) in prvi večer ob Kp ≥ 7**. Konstante so podvojitev `nebo.js` ↔ `worker.js`: `tools/test_nebo_alarm.mjs` (v `parity.yml`, prava koda iz workerja, 10 mutacij). Opisano na `zasebnost.html`. Živi odgovor NOAA in Open-Meteo ni bil preizkušen (peskovnik): oblika je preizkušena na lažnih odgovorih; po deployu preveri stran. Test: `test_nebo.mjs`.
- **`/sonce-elektrarna/`** (`generate_elektrarna_page.py`, `elektrarna.js`): Open-Meteo `global_tilted_irradiance` (naklon, azimut 0 = jug) → kWh = Σ sevanje/1000 × kWp × PR; **PR 80 % je moja predpostavka**, sence, sneg in omejitev razsmernika niso upoštevani (pozimi ocena previsoka). Z meritvijo postaje se ne primerja (v `history.json` je samo dnevni maksimum sevanja). Živi klic ni bil preizkušen (peskovnik). Test: `test_elektrarna.mjs`.
- **`/elektrika/`** (2. 1. 2027; `generate_elektrika_page.py`, `elektrika.js`, lasten `manifest.json`): najcenejše strnjeno okno 1–4 ur danes/jutri = cena za dan vnaprej (SI) + omrežnina za energijo, po celih urah, brez DDV in pribitka. Vir Energy-Charts kliče samo cron `_cronElektrika` (meja vira 2/min), kopija je v R2 `cache/elektrika.json`, obiskovalec bere `/elektrika`. **Cene se objavijo samo, če `license_info` v odgovoru pove CC BY 4.0** (»private and internal use« ne sme ven); sicer stran pokaže le časovne bloke. **Rezerva (2. 1. 2027):** Energy-Charts → SMARD (`260` = Slovenija) → `data/elektrika.json`, ki ga zapiše `elektrika-rezerva.yml` (`tools/elektrika_rezerva.mjs`, ista koda iz workerja; brez urnika, sproži ga worker največ enkrat na uro, ko cen ne dobi sam). Obvestili: 18–22 »jutri« in 20 min pred oknom (`push/elektrika-subs.json`, `site:"elektrika"`). Blok `<elektrika-jedro>` je v `elektrika.js` in `worker.js` isti: spremeni oba. **Vsako novo leto** vpiši postavke (`EL_POSTAVKE`) in preveri urnik blokov (`EL_BLOKI`, uro.si); brez vpisa omrežnina v vsoti ne šteje. Test: `test_elektrika.mjs`.
- **`/vreme-na-fotografiji/`** (`generate_zig_page.py`, `zig.js`; #8): izbereš fotografijo in dan, canvas v brskalniku napiše DNEVNO najnižjo/najvišjo temperaturo in padavine (ne ure: urnega arhiva ni); fotografija se ne naloži; za dan brez popolne meritve žiga ne izmišlja. Test: `test_zig.mjs`.
- **Ni narejeno iz seznama 25 idej** (opombe: #22 API bi podvojil `/podatki/`, #19 widget in #24 bilten potrebujeta živ vir meritve, ki ni statična datoteka, zato nista narejena brez preizkusa; #15 ARSO iz peskovnika ni dosegljiv): #15, #10, #20, #23, #19, #22, #24; #1, #2, #4 (oprema), #17 (pravna formulacija) in #21 (računi/Wikipedija) čakajo na Filipovo odločitev.

### Samodejna poročila po nevihti (`/novosti/nevihta-<datum>/`, 7. 10. 2026)

`detect_storms()` v `tools/seo_smart_routine.py` (dnevno, skupaj z ostalimi dogodki) zazna dan,
ko je `LightningLogger` zabeležil ≥ 300 strel IN je bila najbližja ≤ 15 km
(`STORM_MIN_STRIKES`, `STORM_MAX_CLOSEST_KM`). **Samo število strel ne zadošča**: logger šteje
v radiju 200 km, daljna nevihta nad Jadranom da tisoče strel. Stran združi strele
(`/strele-zgodovina.json`, dan po **UTC**) z dnevnim povzetkom postaje (lokalni dan; razlika do
2 h je na strani povedana), ustvari se enkrat in gre v `novosti.json`. Dan brez meritve postaje
(`history.json` zaostaja) se preskoči in zazna naslednji tek. Okno iskanja je 14 dni
(`STORM_LOOKBACK_DAYS`), ker worker hrani dnevne povzetke 365 dni, a to je meja ažurnosti.
Test: `tools/test_storm_events.py`. Na FB/IG **ne gre** (nova vrsta vsebine; ARSO-izkušnja iz
razdelka zgoraj). Šest septembrskih dni je bilo ustvarjenih za nazaj ob uvedbi.

## Agrometeo (`/agrometeo/` + zavihek na naslovni strani) — modelirana ocena, ne diagnoza

Bralec je 28. 8. 2026 pravilno opozoril, da je stran svoje modelirane ocene prikazovala
z večjo agronomsko gotovostjo, kot jo GDD/vremenski model dejansko lahko zagotovi:
»Hmelj: 1144 GDD — storžki · obiranje čez 106 GDD« ob dejanskem stanju, ko je IHPS že
sredi avgusta poročal, da je Savinjski golding v tehnološki zrelosti — in »Hmeljeva
pepelovka — 100 %«, kar bralcu zveni kot skoraj potrjena bolezen, ne kot weather-suitability
heuristika. Popravljeno v `tools/generate_agrometeo_page.py` in `app.js`
(`_buildAgroHop`/`_buildAgroHopDisease`/`_buildAgroSpray`):

- **GDD pove modelirano razvojno fazo, ne tehnološko zrelost.** Fenološka tabela (`HOP_STAGES`)
  ostaja (uporabna groba ocena), a besedilo okrog nje zdaj eksplicitno pravi, da gre za oceno
  iz enega dejavnika (temperature) za dolino kot celoto — dejanska zrelost je odvisna tudi od
  sorte, tehnoloških ukrepov, tal in lokacije. Poleg nje je nova, **ročno vzdrževana** tabela
  »Tehnološka zrelost — IHPS« (`IHPS_STATUS` v obeh datotekah, namerna podvojitev, isto načelo
  kot `HOP_STAGES`) — vpiši ročno ob vsaki novi objavi na ihps.si, z virom in datumom. Ne
  izpeljuj statusa iz GDD.
- **Bolezni: »primernost«, ne »tveganje %«.** `hop_disease_risk()`/`_buildAgroHopDisease()`
  računata odstotek še naprej (za barvo/dolžino stolpička), a stran ga ne izpisuje kot
  »Tveganje 100 %« — izpiše samo kvalitativno oznako (`suitability_label()`: nizka/zmerna/visoka
  primernost) in eksplicitno opombo, da gre za meteorološki indikator, ne prognostično napoved
  ali diagnozo po metodologiji IHPS.
- **»Okno za škropljenje« → »Meteorološko okno za nanos«**, povsod (h2, FAQ, `clabel` v
  `index.html`), z opombo, da ocena upošteva samo veter/padavine/temperaturo — ne etikete
  sredstva, zanašanja, bližine voda ali opraševalcev; pred uporabo FFS preveri etiketo, FITO-INFO
  in priporočila IHPS.
- **Freshness na `/agrometeo/`**: stran generira cron (`agrometeo-forecast.yml`, dnevno) in je,
  za razliko od zavihka na naslovni strani (ta vedno kliče Open-Meteo v živo), statičen posnetek
  — če cron enkrat ali večkrat izostane, stran tiho kaže vse starejši datum brez opozorila. Zdaj
  `data-generated` na strani + vgrajen inline `<script>` (isti prag kot MeteoGasilec: 🟡 26–50h,
  🔴 >50h) izpiše »Podatki niso sveži« in nad 50h doda »trenutnih priporočil ne uporabljajte za
  odločanje«. Ne skrivaj stare vrednosti, samo jo označi — isto načelo kot `renderFreshness()`
  v `meteogasilec/gasilec.js`.

## Strani »vreme za …« in migrena (29. 10. 2026)

Šest strani po istem vzorcu, brez lastnih podatkov: `/astma/` (`generate_astma_page.py`, samostojen, ima tudi JS za osebne sprožilce),
`/susenje-perila/`, `/vreme-za-kolesarje/`, `/vreme-za-cebelarje/`, `/vreme-za-ribolov/`, `/vreme-za-pse/` in `/migrena/`
(skupni pogon `tools/day_score_common.py` + po ena konfiguracija `generate_*_page.py`; `vsakdan-forecast.yml`, dnevno 6:30 UTC).

- **Ocena = točke slabosti 0-3 na dejavnik, vsota, manj je bolje** (štiri ravni; en dejavnik s 3 točkami da vsaj raven 2, »veto«).
  Pragovi so naši, ne klinični in ne fizikalni; vsaka stran to pove in ima opozorilo (ni zdravniški/veterinarski/čebelarski nasvet).
  Samo modelska napoved Open-Meteo za Rečico, **brez meritev postaje**; analiza dnevnika na `/migrena/` bere samo ZUNANJA polja
  iz `history.json` (nikoli notranjih; velja pravilo z vrha dokumenta).
- **Barve skupin** (največ 4) so sloti 1-4 preverjene palete (`validate_palette.js`, dataviz): ne menjaj jih na oko. Nova stran = nova
  konfiguracija (dejavniki, skupine, pragovi, FAQ), ne nov izris; vpis v `CORE` v `seo_audit.py`, `llms.txt`, `vsakdan-forecast.yml`.
- **Open-Meteo klic se deli** med strani (`fetch_ctx()`, predpomnilnik 30 min v začasni datoteki): pet generatorjev zapored je sicer dobilo 429.
- Test: `test_day_pages.py` (pragovi, veto, okno po urah, izris, usklajenost konfiguracij), `test_migrena.py` (točke, graf tlaka,
  `dvLevel` ↔ `level_index`, `migAnalyze` na sintetičnih podatkih, ID-ji za JS), `test_migrena_alarm.mjs` (prava koda iz `worker.js`).
- **`/migrena/`: dnevnik napadov je samo v brskalniku** (`wx-migrena-dnevnik`, `wx-migrena-sprozilci`), na strežnik ne gre nič; izvoz CSV je
  za zdravnika. `migAnalyze()` primerja dneve napada z ostalimi dnevi (brez dni ±1 ob napadu) po Welchu in označi samo razliko > 1,96 SE;
  pod 5 napadov ali 10 primerjalnih dni **ne trdi nič**. Ne dodajaj zdravil ali odmerkov; rdeče zastavice in 112 ostanejo vidne.
- **Migrenski alarm** (`worker.js`, blok »Migrenski alarm«): ločen seznam `push/migrena-subs.json` (`site:"migrena"` v `/push/subscribe`,
  odjava ne odjavi brskalnika), naročnina nosi samo prag (3/5/8 hPa v 24 h, `MIG_THR_ALLOWED` ↔ `ALARM_THR` v generatorju) in stanje.
  Cron `_cronCheckMigrena` (enkrat na uro, tiho 22-7, brez naročnikov ne kliče vira) pošlje obvestilo ob PREHODU čez prag (histereza 1 hPa,
  hladilna doba 12 h). Besedilo pove, da je modelska napoved. Opisano na `zasebnost.html`.
- **Opozorila po ocenah (29. 10. 2026, obiskovalec si jih nastavi sam)**: na vsaki strani »vreme za …« in na `/astma/` je gradnik »Opozorilo na telefon«
  (`alert_html()`/`alert_script()` v `day_score_common.py`; `/migrena/` ga nima, ker ima svoj alarm za padec tlaka — `no_ocene`). Obiskovalec izbere
  raven (`le0` »odlično«, `le1` »dobro ali boljše«, `ge2` »slabo ali slabše«, `ge3` »neprimerno«; imena iz `cfg["levels"]`) in dan (danes/jutri).
  **Ocene dni piše Python, worker jih samo bere**: vsak generator zapiše svojo stran v `data/vsakdan-ocene.json` (`write_summary()`: `naslov`, `url`,
  `levels`, `days[{date, lvl, reasons≤2}]`, `generated` UTC); računa se ne podvaja v JS. `_cronCheckOcene` (worker, enkrat na uro, tiho 22–7, brez
  naročnikov ne bere vira) pošlje **največ eno obvestilo na napravo** (ostala pravila se omenijo) in **enkrat na pravilo in ciljni dan** (`st[ključ] =
  datum`; neuspeh pošiljanja stanja ne zapiše). Ocene starejše od 36 h ne sprožijo nič, cron javi napako prek `_cronBeat` (vidno v `/health`).
  Ločen seznam `push/ocene-subs.json` (`site:"ocene"`, prazen seznam pravil = odjava, brskalnika ne odjavi); do 5 pravil na napravo za vse strani skupaj
  (`OCENE_MAX_RULES` ↔ `ALERT_MAX_RULES`, test primerja). Pravila so tudi v `localStorage` (`wx-ocene-pravila`). Test: `test_ocene.mjs` (prava koda iz
  `worker.js`), `test_day_pages.py` (gradnik, zapis ocen, JS). Opisano na `zasebnost.html`. **Nova stran prek `D.main()` dobi opozorila sama** (potrebuje `short`).
  `astma-forecast.yml` je ukinjen: `/astma/` teče v `vsakdan-forecast.yml`, ker oba piše isto datoteko ocen.
- Ikona glave z bliskom (`img/migrena/glava-blisk.png`) je Filipova slika; ime izvirnika (`3998088.png`) kaže na Flaticon, licenco/navedbo preveri on.

## Vreme in ADHD (`/adhd/`, 5. 11. 2026)

Stran po vzorcu »vreme za …« (`tools/generate_adhd_page.py` na `day_score_common.py`, `vsakdan-forecast.yml`, opozorila po ocenah dobi sama). **Razlika od `/migrena/` in `/astma/`: za vpliv vremena NA SIMPTOME ADHD ni
trdnih dokazov, zato stran ocene ne piše kot »sprožilce simptomov«.** Meri pogoje za navade, ki jih vreme res spreminja: gibanje na prostem (dež, mraz, veter, nevihta), vročino (in zdravila: samo splošna opomba, brez imen in odmerkov) in toplo
noč (spanje; zunanja napoved, ne spalnica), svetloba je 1 točka. Pragovi so naši, ne klinični (`th` = 1/2/5). **Ne dodajaj dejavnikov tipa »tlak/veter/vlaga sproži nemir« brez dokaza**; test (`test_day_pages.py`) zavrne besede »sproži simptome/napad/nemir«.

- Noč za zadnji dan napovedi ni na voljo (jutra po njem ni v napovedi): ocena 0 točk z besedilom »še ni na voljo«, ne ugibanje (`night_min()`).
- Raziskava v razdelku (Faber Taylor in Kuo, 2009, 17 otrok) je navedena kot majhna; novih trditev o ADHD ne dodajaj brez vira in brez omilitve. Zdravil zaradi vremena stran ne svetuje spreminjati.
- **Ciljna publika so starši otrok z ADHD** (5. 11. 2026, Filip): naslov »Vreme in ADHD pri otrocih«, razdelek **»Za starše«** (`parent_html()`: pot v šolo 7.00–8.00 in najboljše okno po pouku 13.00–19.00, danes in jutri). Računa se **cel dan, ne od trenutne ure**: stran je posnetek, ki ga cron zgradi ob poljubni uri, zato »že mimo« ne sme biti odvisen od ure generiranja. »Še temno« je izpeljano iz sevanja (< 10 W/m², kot pri oknu po urah), sončnega vzhoda se ne računa na novo.
- Dnevnik/analiza (kot na `/migrena/`) **ni narejena**; možen naslednji korak (za starše: zapis otrokovega dne, samo v brskalniku). Ker ima stran gradnik opozoril, je v `zasebnost.html` ADHD naveden skupaj z ostalimi stranmi.
- Prva stran nastane ob prvem teku `vsakdan-forecast.yml` (ročno poženi po mergu); do takrat je v CORE, a `adhd/index.html` še ne obstaja.

## Vreme za vrtnarje (`/vreme-za-vrtnarje/`, 5. 11. 2026)

Stran po vzorcu »vreme za …« (`tools/generate_vreme_za_vrtnarje_page.py`). **Raven ni »kako lep je dan«, ampak koliko ukrepanja vreme zahteva** (brez skrbi, pozorno, ukrepajte, nujno; `th` = 1/2/3): zmrzal ponoči, vročina, suša, veter, močan dež, toča/nevihta.
Zato je gradnik opozoril na telefon tu posebej uporaben (»jutri ukrepajte«). Okno po urah je okno za delo na vrtu.

- **Zmrzal je edini dejavnik, ki ne gre samo iz Open-Meteo**: modeli so ob jasnih mirnih nočeh na dnu doline običajno previsoki (glej MTR). Za prve tri noči se uporabi **MTR `p_frost` in `tmin`** iz `napoved-modela.json` (zamrznjena dnevna napoved),
  za ostale noči Open-Meteo; vir je vedno naveden v besedilu dejavnika (vira se ne zlivata). **Noč, ki se začne zvečer dneva d, šteje jutro d+1: MTR dan se izbere po datumu `d+1`, ne po `lead`** (test to zaklene). Brez MTR in za zadnji dan napovedi noči ni (0 točk, piše »še ni na voljo«).
  Jasna mirna noč (`night_regime == clear_calm`) in najnižja ≤ 3 °C = vsaj 1 točka (slana). Pragovi `FROST_P_TH` 15/40/70 % so naša izbira.
- **Suša** je ocena iz **modelskih** padavin zadnjih 7 dni in temperature (zato `past_days: 7` v konfiguraciji, en dodaten klic Open-Meteo); vlage tal ne meri in tako piše.
- Od `/opozorilo-pred-pozebo/` se razlikuje: tista ocenjuje pozebo sadnega drevja v marcu–maju, ta velja vse leto za vrt (FAQ to pove, povezava je na strani).
- Ne obravnava škropljenja in sredstev (etiketa, FITO-INFO). Pragovi so naši in veljajo za občutljive vrtnine.

## Vreme in sklepi (`/sklepi/`, 5. 11. 2026)

Stran po vzoru `/migrena/` (`tools/generate_sklepi_page.py`, test `tools/test_sklepi.py`): 5-dnevna ocena dejavnikov (padec in nizek tlak, vlaga, veter, mraz), graf tlaka (isti `pressure_chart()` kot migrena, stavek ob njem je parameter `tail`) in **dnevnik bolečine samo v brskalniku**
(`wx-sklepi-dnevnik`: datum, 0–10, opomba; izvoz CSV). **Dokazi o vplivu vremena so mešani, zato ocena ne napoveduje bolečine in ne trdi vzroka**; dejavniki so tisti, ki jih ljudje najpogosteje omenjajo (projekt Cloudy with a Chance of Pain, Dixon in sod., 2019: majhne povprečne povezave
z vlago, tlakom in vetrom). **Dež in nevihta nista dejavnika** (ni dokaza). Ne dodajaj dejavnikov in trditev brez vira.

- **Analiza `sklAnalyze()` (JS, samo v tej datoteki)**: Spearmanova korelacija bolečine z 10 dejavniki po meritvah IREICA1 (`history.json`, **samo zunanja polja; dnevi z `src == "era5"` so reanaliza in se ne štejejo**). Pod `MIN_DAYS` = 14 zapisov stran ne trdi nič;
  merilo »izstopa« je strožje od 1,96 (`Z_CRIT` = 2,58, Fisherjev z), ker se primerja več dejavnikov hkrati, in stran pove, da je kakšna povezava lahko še naključna ter da je bolečina sosednjih dni podobna. Test primerja JS s Python referenco Spearmana (vezi, povprečni ranki).
- Rdeče zastavice (nenadno otekel, rdeč, topel sklep, vročina, poškodba …) in 112 morajo ostati vidne (test). Ne dodajaj zdravil ali odmerkov. Dnevnik na strežnik ne gre; opisano na `zasebnost.html`. Gradnik opozoril po ocenah je na strani (ne svoj alarm kot pri migreni).

