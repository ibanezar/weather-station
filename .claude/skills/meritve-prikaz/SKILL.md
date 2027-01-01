---
name: meritve-prikaz
description: Prikaz meritev na naslovni in pristajalni: WX-STATIC, junaška kartica padavin, moja opozorila (push vnaprej), lasten radar, vrsta padavin ob ledišču, vodostaj (/vodostaj-savinje/), LightningLogger/strele. Uporabi pri inject_current_weather.py, app.js (padavine, radar, vodostaj), worker.js (radar, strele).
---

# meritve-prikaz

## Časovni pas obiskovalca (29. 12. 2026)

`_casPostaje()` na vrhu `app.js` v tujem časovnem pasu prestavi `Date` na ljubljanski čas (branje, pisanje, nizi brez pasu, `toLocale…`), ker meritve in napovedi nosijo ljubljansko uro brez pasu: v New Yorku je bila napoved za »zdaj« 6 ur napačna, v Tokiu sveža meritev »stara 8 h«. V Sloveniji se ne zgodi nič. Zato v `app.js` ostane običajen `new Date(o.obsTimeLocal…)`; popravkov po mestih ne dodajaj. Izjema je `Intl.DateTimeFormat`: vedno navedi `timeZone`. Velja samo za naslovnico: podstrani z lastno skripto tega nimajo. Test: `tools/test_cas_postaje.py`.

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Statična meritev (WX-STATIC) — dve strani, ne ena

`tools/inject_current_weather.py` piše zadnjo meritev kot **crawlable HTML** med
markerja `<!-- WX-STATIC:START … -->` / `<!-- WX-STATIC:END -->`. Cilji so v
`TARGETS`; trenutno sta dva:

- `index.html` — poleg bloka popravi še junaško kartico, tabelo zadnjih 7 dni in
  dnevni povzetek (to obstaja samo tu);
- `vreme-recica-ob-savinji/index.html` — samo blok, takoj pod `<h1>`.

Zakaj tudi pristajalna stran: »vreme rečica ob savinji« je s ~1 950 prikazi in
pozicijo ~9,5 največja neizkoriščena poizvedba, stran pa je obiskovalca po
trenutno vreme pošiljala na naslovno. Zdaj nanj odgovori sama.

- Sklepni stavek bloka je za vsako stran svoj (`TAIL_*`) — na pristajalni strani
  nad blokom ni žive kartice, zato tam ne sme pisati »posodablja se zgoraj«.
- Besedilo bloka gradita `build_block_history()` / `build_block_live()`.
  `generate_seo_pages.py` prvo **uvozi** (ne prepiše) za rezervni zapis, ki ga
  zapiše ob generiranju strani — dva prepisa bi se razšla.
- Markerja na pristajalno stran zapiše generator; če ju ni, skript javi napako za
  tisto stran in nadaljuje z drugo (izhod 1).
- Osvežujeta `prerender-current.yml` (urno, `--live`) in `generate-seo-pages.yml`
  (takoj po generiranju, da stran ni pol dneva na rezervnem zapisu).
- **Krajevne strani** (`/vreme-mozirje/`, `-nazarje/`, `-ljubno-ob-savinji/`, `-gornji-grad/`, `-luce/`, `-solcava/`;
  22. 10. 2026) imajo isti blok pod `<h1>`, a z besedilom »Vreme v Mozirju: najbližja meritev je s postaje IREICA1 …«.
  `generate_seo_pages.py` zapiše v odstavek `data-loc`/`data-where`, `town_targets()` v injektorju odkrije strani po
  teh atributih -- podatki o kraju so samo v generatorju. Razlog: GSC (18. 6.–15. 10.) »vreme mozirje« 753 prikazov,
  poz. 11, nič klikov; naslov je zdaj »Vreme X danes, po urah in 7 dni«. **Smer postaje glede na kraj je nasprotna
  smeri kraja glede na postajo** (`_opposite_compass()`): prej je na 11 straneh pisalo, da je postaja severovzhodno od
  Mozirja, v resnici je jugozahodno. Test: `tools/test_town_pages.py` (v `parity.yml`).
- **Notranjih meritev tu ni** in ne smejo priti — velja pravilo z vrha dokumenta.
- Razred bloka je `CLS_*`: na naslovni strani `wx-static` (v `style.css` namenoma
  vizualno skrit — vrednosti kaže živa kartica), na pristajalni `wx-static wx-now`,
  ker tam žive kartice ni in mora biti viden. **Vidnost mora biti izrecna**: prej je
  bil viden le zato, ker se `style.css` na tej strani ne naloži (nalagajo se
  `fonts.css`, `blog.css`, `vreme.css`) — to je bilo naključje, ne odločitev.

## Stalno beleženje strel (LightningLogger)

Kartica "Strele v bližini" (`#ltg-list`, `app.js` `connectLightning()`) se poveže
neposredno iz brskalnika na Blitzortung WebSocket (`ws1/ws2/ws7/ws8.blitzortung.org`
— izmenično, ker imata `live.`/`ws.` gostitelja potekla TLS certifikata) in kaže
strele zadnjo uro. To je **klientski prikaz, ne zapis** — deluje samo, dokler ima
kdo stran odprto v naprednem pogledu (`runAdvancedOnly()`), zato ni primerna
osnova za zgodovino (31. 8. 2026: `_ltgRetry` v `connectLightning()` sploh ni bila
deklarirana, zato se povezava nikoli ni vzpostavila — glej git zgodovino; to je
ločena napaka od tega, da klient sam po sebi ne more biti trajen zapisovalnik).

Za trajen zapis skrbi **`LightningLogger`**, Durable Object v `worker.js`:

- Drži lastno, trajno odhodno WebSocket povezavo na isto Blitzortung omrežje
  (ista `_ltgDecode` LZW-dekodirna logika kot v app.js, namerna podvojitev —
  strežnik nima dostopa do klientske kode, isto načelo kot `_smerBesedilo`).
- Vsako strelo znotraj 200 km od postaje (isti obseg kot klientska kartica)
  zapiše v svoj SQLite: surove dogodke (`strikes`, 14 dni, isti rok kot stare
  karte/zgodbe drugod) in trajne dnevne povzetke (`daily` — število + najbližja
  razdalja), isto načelo kot `history.json`.
- **Durable Objecti se zbudijo šele ob prvem dohodnem klicu** — zato obstoječi
  5-minutni cron v `scheduled()` (`_cronKeepLightningAlive`) DO vsakič "prebudi"
  in preveri/obnovi povezavo. Brez tega klica bi DO ostal speč in se nikoli ne
  bi povezal.
- Javno bran prek `GET /strele-zgodovina.json` (`?ur=`, `?dni=`) — ločeno od
  klientske kartice, ki bere neposredno iz svoje WebSocket povezave.
- **Cena:** dokler je odhodna WebSocket povezava odprta, se DO ne more
  hibernirati in se ves čas zaračunava po trajanju (GB-s) — okvirno
  ~10.800 GB-s/dan pri privzetih 128 MB. Brezplačni plan ima 13.000 GB-s/dan
  (zelo tesno), plačljiv (5 $/mesec) ima 400.000 GB-s/mesec vključenih (dovolj
  rezerve). Ob prekoračitvi na brezplačnem planu klici v ta DO preprosto
  odpovedo (ni doplačila) — ločen meter od običajnih Worker zahtev, torej
  ostala stran ostane nedotaknjena. Podrobnosti in vezava v `wrangler.toml`.
- **Ponovna vzpostavitev ne čaka na cron** (1. 10. 2026): ob prekinitvi `close`/`error` nastavi
  alarm (`_scheduleReconnect`, 10 s; `alarm()` poskuša znova, dokler se vtičnica ne odpre).
  **Zombi** (odprta, a brez sporočila > `LTG_STALE_MS` = 3 min; Blitzortung pošilja strele z
  vsega sveta, tišina pomeni mrtvo povezavo) in zataknjeno odpiranje (> 20 s) se zapreta in
  zamenjata — prej se je ob `readyState` 0 ustvarila nova vtičnica brez zapiranja stare, ob
  prekinitvi pa se je izgubilo do 5 min strel. V pokritost (`uptime`) šteje samo **sveža**
  povezava. **Pokritost piše tok sporočil sam** (`_onMessage`, enkrat na režo), ne le klic
  crona: petminutni cron tike izpušča (opravila si delijo proračun) in je živo povezavo
  zapisal kot luknjo — 1. 10. 2026 10 od 13 rež v uri, kar bi nevihtno preverjanje (< 90 %)
  vsak dan preskočilo. Vsak deploy workerja restartira DO (do 10 s luknje) — več deployev na dan = nižja
  pokritost tistega dne, nevihtno preverjanje ga pri < 90 % preskoči. Simulacijo poganja
  `tools/test_lightning_logger.py` (lažen WebSocket, SQLite, alarmi).
- Prikaz na domači strani (kartica »Strele v bližini«, samo napredni pogled):
  `fetchLightningHistory()` v `app.js` pokliče `/strele-zgodovina.json?ur=24&dni=14`
  **enkrat ob nalaganju** in iz istega odgovora nariše stolpčni graf strel po dnevih
  (`ltgHistoryChart()`, 14 dni, dnevi brez strel prazni; dan je **UTC**, kot ga piše
  `LightningLogger`) in zemljevid strel zadnjih 24 ur (`renderLightningMap()`).
  Vrednost in najbližja strela sta v `<title>` stolpca in v `aria-label` grafa.
  Klientski WebSocket (zadnja ura) in trajni zapis ostajata ločena vira.

## Junaška kartica: padavine — izmerjeno in napovedano ločeno

Bralec je 10. 9. 2026 vprašal, ali številka na padavinski ploščici pomeni
napoved ali koliko je danes že padlo. Ploščica je bila označena samo z besedo
»Danes«, obe vrednosti na njej pa sta bili **meritvi** postaje: kumulativa
dežemera od polnoči (`hs-rain-today`) in trenutna intenziteta (`hs-rain-rate`).
Napovedi na njej sploh ni bilo, jo je pa lahko omenil napovedni stavek v istem
heroju (`forecastPhrase()`), kar je dvoumnost še povečalo.

- Oznaka ploščice je **»Padlo danes«**, ne »Danes«.
- Napoved je svoja vrstica (`hs-rain-fc`, `renderHeroRainOutlook()`) in se
  vedno začne z besedo »napoved«. Vira se ne zlivata v eno številko — isto
  načelo kot pri vodostaju in na kartici za zgodbe.
- Podatek pride iz `_forecastHours`, ki jih `fetchComingUp()` že prenese
  (`precipitation` je bil v klicu, a se je zavrgel) — **nobenega novega klica**,
  glej dnevne meje spodaj.
- **Ura, ki teče, se ne šteje.** Njen dež je deloma že v izmerjeni kumulativi
  od polnoči in bi ga sicer prikazali dvakrat.
- Količina in verjetnost se razideta (0 mm ob 70 % ni redkost), zato ima vsak
  primer svoj stavek — sicer bi si ploščica nasprotovala z napovednim stavkom
  v briefingu, ki gre po verjetnosti.
- **Pred številko v `hs-rain-today` ne sme priti noben element** in v
  `hs-rain-rate` ne sme priti vgnezden element: prvo bere `numOf()` prek
  `firstChild.nodeValue` (deljiva slika), drugo pa prepiše
  `tools/inject_current_weather.py` z regexom, ki `<` ne prečka. Zato je
  napovedna vrstica ločen sosednji element in v statičnem HTML ostane prazna —
  brez JS napovedi ni in je stran ne sme trditi.

## Moja opozorila — pragovi tudi po napovedi (push vnaprej)

Osebni pragovi v »Moja opozorila« (`_thr` v `app.js`) so do 22. 9. 2026 veljali
samo za **izmerjene** vrednosti in samo pri odprti strani. Po zgledu aplikacije
Meteocentar (opozorilo, ko napovedani sunki presežejo uporabnikov prag) je zdaj
v obrazcu kljukica **»Opozori vnaprej po napovedi«**:

- Ločen opt-in, kot jutranji povzetek: pragovi gredo na strežnik kot `fc` na
  naročnini v `push/subs.json` samo, če je kljukica vklopljena; `fc: null` ga
  izklopi, klic brez `fc` ga pusti pri miru.
- `_cronCheckForecastThresholds()` v `worker.js` teče v petminutnem cronu, a se
  sam omeji na enkrat na uro (`_lastRun` v `push/fc_state.json` — ne na minuto 0,
  ker tik lahko izpade). En klic Open-Meteo za vse vasi z naročniki.
- Okno je 1–12 h; **ura, ki teče, se ne šteje** (urna vrednost z žigom T velja
  za T-1h..T). Isti dogodek se naznani enkrat — ponovno šele, ko napoved pade pod
  prag in spet zraste, in najprej po 12 h.
- Besedilo vedno pove, da gre za modelsko napoved in ne uradno opozorilo.
- `FC_THR_LIMITS` je namerna podvojitev med `worker.js` in `app.js` — če
  spremeniš eno, spremeni drugo, sicer strežnik tiho zavrže prag iz obrazca.

## Lasten radar padavin — luknja v animaciji ni dovoljena

Kompozit (ARSO jedro + obroč EUMETNET OPERA) sestavi `worker.js`
(`/radar-composite`, `/radar-composite.json`), animacijo pa vodi `app.js`
(`refreshMeteorecRadar`). Animacija pokriva zadnjo uro s korakom 5 minut in
**preskoči vsak okvir, ki ni naložen** — zato je vsak izpadel okvir viden kot
skok v času (»slika preskoči iz 6:15 na 6:40«). Tri zareze, ki to preprečujejo:

- **Neuspel prenos okvirja se ponovi.** Ob napaki `mradLoadFrame()` plast
  odpne in `f.layer` postavi nazaj na `null`; prej je plast ostala pripeta,
  zato je bil okvir do konca seje označen kot »že v delu« in ga ni nič več
  poskusilo naložiti. Poskusov je največ `MRAD_POSKUSOV` — vsak zgrešen okvir
  workerja stane poln izris (glej dnevne meje spodaj).
- **Cron doriše luknje, ne le najnovejšega okvirja.** Vseh šest opravil
  petminutnega crona si deli en proračun, zato kak tik izpade in okvir ostane
  mrzel; `_cronRenderRadarComposite` zato po čiščenju (`_radarCompositeUpkeep`
  vrne, kaj je v R2) doriše do `COMP_BACKFILL_MAX` manjkajočih okvirjev iz
  okna animacije, od najnovejšega proti najstarejšemu.
- **Seznam ključev OPERA sega tri ure nazaj**, ne dve: OPERA zaostaja ~10 minut,
  animacija sega uro nazaj od zadnjega posnetka, torej je najstarejši potrebni
  žig lahko star 75 minut in je tik po prehodu polne ure padel iz seznama.
- **Naslov arhiva OPERA (`OPERA_S3`) se lahko preseli** (22. 12. 2026): stari bucket CloudFerro je ostal dosegljiv, a prazen, zato so obroč in
  nevihtne celice (`/radar-cells.json`) tiho odpadli, `/health` pa je pisal »v redu«. Zdaj je na `s3.r1.cloud.eumetsat.int`; `radar_composite` javi
  napako, če posnetkov ni ali je zadnji starejši od `OPERA_IZPAD_MIN` = 90 min (`tools/test_opera_vir.mjs`). Trenutni naslov: dokumentacija EUMETNET Open Radar Data.

### Radar v 3D (`/radar-3d/` in kartica na naslovnici, 22. 12. 2026)

Slovenija iz črt, padavine kot zavese do **vrha radarskega odboja** (ne vrha oblaka). `tools/build_radar3d.py` (ročno) zgradi `teren.json` in `posnetek.json`; arhiv hrani samo ~24 ur.
- Stran in kartica `#radar3d-card` (takoj pod navadnim radarjem, samo napredni pogled) imata isto kodo `radar-3d/radar3d.js` in `stage.css`; kartica je `data-compact` (brez drsnika, enkratno predvajanje, vedno živi način). **Po spremembi JS/CSS poženi `tools/generate_radar3d_page.py`** (pečati `?v=` na strani in v kartici; preverja `test_radar3d.py`). Naloži se šele blizu zaslona (`loadRadar3d()` v `app.js`).
- Živa slika se osveži na 5 minut samo, če je oder viden. `/lab/radar-3d/` je preusmeritev.
- Slovenskih, avstrijskih in italijanskih prostorskih posnetkov v odprtem arhivu ni. Višina je iz `hrpun`, `hrbil`, `hrgol`, `hupog`; najnižji snop je nad Rečico ~2,4 km, snopi so 1–3 km narazen. Kjer višine ni, je obarvana samo črta terena: ne izmišljaj je.
- Kompozit OPERA ima lahko ozke proge v smeri radarja (Goli čez Snežnik, do 120 mm/h); `brez_prog()` jih izloči. Test: `tools/test_radar3d.py`.
- **Višine v živo:** `_cronRadarVrh()` v workerju (lasten cron `1-59/5`, `/health` ime `radar_vrh`) prebere posnetke HDF5 z lastnim malim bralnikom in zapiše zadnjih 70 min v R2 `radar/vrh.json`; javno `GET /radar-vrh.json` (~9 kB stisnjeno). En termin je ~5 MB prenosa in ~0,5 s procesorja. Izračun je namerna podvojitev `build_radar3d.py` (`tools/test_radar_vrh.py` na istih datotekah, tudi na pravih: podaj poti). Mreža mora biti ista kot `teren.json`.

## Vrsta padavin ob ledišču: sneg ni dež (26. 11. 2026)

Ob sneženju (0,1 °C, vlaga 99 %) je stran hkrati pisala »Možna megla« (hero), »Nevihta … Nad vasjo dežuje, višek ~15 mm/h« (nowcast), »zelo suho« (rosišče) in »možnost dežja« (stavek), čeprav je hitro vprašanje ob njej že kazalo »Sneg«.
Vzrok: radar odbojnosti dežja in snega ne loči (moker sneg da visoko odbojnost → worker je razglasil »nevihto«, čeprav je CAPE 0), dežemer snega slabo zazna (trenutno 0,0 mm/h), lestvica rosišča je poletna.

- **Vrsta padavin je ocena iz temperature zraka**, na treh mestih z isto mejo (do 0,5 °C sneg, od 2,5 °C dež, vmes dež s snegom; ista kot `_qaRainRun()`): `precipKind()` v `app.js`, `precip_kind()` v `tools/inject_current_weather.py` in `_radVrsta()` v `worker.js`. Preverja `test_parity.precip_vrsta`. Postaja vrste padavin ne meri: stran piše »ocena«, ne »meritev«.
- **Hero**: `getCondition(obs, when, radarWet)` vrne »Sneženje« / »Dež s snegom«, ko je ob ledišču `precipRate > 0` ALI radar nad Rečico kaže ≥ 0,5 mm/h in je vlaga ≥ 80 % (`_ncPrecipNow`, nastavi ga nowcast). `updateBgFromObs()` ima sneg pred nočjo, dežjem in meglo. Dež s snegom ima ikono `sleet` ne glede na ozadje (`_condIconName`).
- **Nowcast** (`_ncRender()`): ob ledišču značka »Sneg« / »Dež s snegom«, nevihte in toče ne razglaša (ozračje je stabilno), jakost je označena kot groba (radar mm/h je za dež). Za Rečico odloča temperatura postaje, drugje `okolje.t` iz workerja (modelska temperatura doline, **ne višine kraja**: Solčava in Logarska sta hladnejši). Worker ob ledišču postavi `nevihta/jedro = null`, `toca = false` in push obvestilo pove »Sneg« namesto »Nevihta«/»Dež«.
- **Ni narejeno:** količina snega iz radarja (Z–R za dež precenjuje/podcenjuje, ne trdi nič), temperatura po višini kraja za druge vasi, urna napoved »Padlo danes« za sneg (kumulativa dežemera je za sneg nezanesljiva), ikona dežja ponoči (`night` v `_WXCOND_ICON` ima prednost pred oznako »Dež«, zato je ob nočnem dežju ikona luna; opazka ob pregledu, zunaj te naloge).
- **Po deployu workerja preveri** `/nowcast` (polji `vrsta` in `okolje.t`); do takrat stran uporablja temperaturo postaje (za Rečico enako) in je za druge vasi brez vrste (privzeto dež).
- **Čip »Sneg na tleh« v glavni ploščici** (26. 11. 2026, `#hero-snow` v `.hero-chips`): ročna meritev lastnika iz `data/snegofili-recica.json` (isti vir kot `/snegofili/`; vnos z `tools/snegofili_recica.py`). **Viden samo, ko je ZADNJA meritev mlajša od 72 h (`HERO_SNOW_MAX_H` = `RECICA_STALE_H`) in > 0** (izmerjena ničla na naslovnici ni prikazana). Vedno označen »ročna meritev, danes ob 7:40«, ne zlit z modelom (MTR sneg) ali dežemerom. `heroSnowChipHtml()` v `app.js` ↔ `hero_snow_chip_html()` v `inject_current_weather.py` je namerna podvojitev (`test_parity.hero_sneg_cip`); injektor ga zapiše v statični HTML (urni `prerender-current.yml`), da ga JS ne odkrije šele po nalaganju (CLS), JS (`renderHeroSnow()`, največ en klic na 10 min) ga ob prihodu osveži ali skrije. Nova meritev = samo commit datoteke; naslovnica jo pokaže ob naslednjem nalaganju, statični izris ob naslednjem urnem teku. **CLS čipa še ni izmerjen na živi strani** (lokalni strežnik brez stiskanja ga ne reproducira): po deployu preveri `visual-watch`.

## Vodostaj — izmerjeno pred modelom, pragovi po postajah

**Stran `/vodostaj-savinje/` (13. 11. 2026) kaže tudi pritoke.** `fetch_arso_basin()` iz ARSO XML vzame postaje na Savinji + reke iz `TRIB_RIVERS` (Dreta, Lučnica, Bolska, Paka, Ložnica, Hudinja, Voglajna …) v `BASIN_BBOX`; seznam je ugibanje, ker iz peskovnika ARSO ni dosegljiv. **Po prvem teku `vodostaj-forecast.yml` preberi dnevnik**: izpiše tudi postaje v okolici, ki se niso uvrstile — če je med njimi pritok, ga dodaj. Pritok brez pragov ARSO ostane **neocenjen** (siv), enotni približek 80/200/400 velja samo za Savinjo (`card_level()`). `fetch_arso_stations()` ostaja samo Savinja, ker ga uvaža MeteoGasilec. Naslov/h1/opis dobijo ime prvega pritoka samo, če ga ARSO meri.

**Živa struga in merilna lata (13. 11. 2026, `vodostaj-savinje/reka.js`, ročno pisana).** Hero na `/vodostaj-savinje/`: canvas z delci, ki tečejo po Savinji (hitrost in širina struge iz IZMERJENEGA pretoka, log lestvica), pritoki kot veje, postaje kot boje; pod njim lata (trapezni prerez struge, gladina z valovi, prag 1.–3. ARSO kot črte, za Letuš še avgust 2023 = 1100 m³/s). **Prikaz, ne simulacija**: hitrost delcev ni izmerjena hitrost vode, višina vode na lati je sorazmerna s pretokom do 3. praga (ne s cm vodostaja; razmerje pretok–vodostaj ni premo), pritok brez pragov ARSO ima fiksno višino in opombo. Podatki: vgrajen posnetek (`#vod-data`) + `GET /arso-water?pritoki=1` (worker, Savinja + `ARSO_PRITOKI`, rob 5 min; klic ob nalaganju in nato največ na 5 min, samo ko je zavihek viden). **Meritev starejša od 2 h (`STALE_MIN`) ali prenos ne uspe = voda MIRUJE in pill to pove** (nikoli »živo« samo zato, ker je prenos uspel). Brez JS ostane statična shema (SVG, ki ga vidijo iskalniki). Višina hero platna je rezervirana (`HERO_H` v JS = `.vod-live-stage` v CSS generatorja, test to primerja; CLS 0,001), animacija steče 0,6 s po `load`, stoji zunaj zaslona, ob skritem zavihku in ob `prefers-reduced-motion`. **Podvojitve (preverja `test_parity.vodostaj_reka`):** `cardLevel`/`cardLabel`/`THRESH` v `reka.js` ↔ `card_level`/`card_label`/`THRESHOLDS`; `ARSO_PRITOKI` v workerju ↔ `TRIB_RIVERS`. `reka.js` ima `?v=<md5>` pečat (`reka_ver()`), zato po spremembi poženi `vodostaj-forecast.yml`.

**Svežina strani (20. 12. 2026):** `/vodostaj-savinje/` je statičen HTML, `vodostaj-forecast.yml` pa je tekel samo enkrat na dan (+ občasno ob drugih generatorjih), zato so kartice, tabela in »Na kratko« ob 19.40 še kazali meritev ob 16.00 (živi sta bili samo struga in lata). Zdaj: cron vsako uro (`20 * * * *`; ARSO objavi na uro) **in** `refreshStatic()` v `reka.js` ob živem klicu prepiše `.vod-card[data-sid]`, `tr[data-sid]`, `.vod-hero-main[data-sid]` in `[data-sid][data-f]` v »Na kratko«. `data-sid` = šifra postaje, piše ga generator; `refreshStatic()` ↔ `station_card_html()`/`gauge_html()` je namerna podvojitev (spremeni eno, spremeni drugo). Ne vrni nazaj »osvežuje se dnevno«.

Zavihek »Vodostaj« (`app.js`, `initVodostaj`), stran `/vodostaj-savinje/` in
`/meteogasilec/vodotoki/` mešajo dva vira, ki se ne smeta zliti v eno številko:

- **Glavna številka je IZMERJEN pretok ARSO, ne GloFAS.** Open-Meteo Flood
  (GloFAS) ima mrežo ~5 km in Savinje v ozki dolini ne razloči: 10. 9. 2026 je
  celica pri Rečici kazala 1,9 m³/s, ARSO pa je pri Nazarjah izmeril 7,75 in
  pri Letušu 9,28 (celica nad Letušem je dala 0,08). Model ostane na strani kot
  **napoved poteka**, izrecno označen; kartica je prej modelsko vrednost
  pokazala kot »Pretok zdaj« tik nad izmerjeno in bralec je videl dve številki
  za isto reko.
- **Stanje postaje se meri po pragovih TE postaje.** ARSO v hidro XML pošlje
  `prvi/drugi/tretji_vv_pretok` za vsako postajo posebej in svojo oznako
  pretoka (`pretok_znacilni`); worker jih posreduje kot `vv1/vv2/vv3` in
  `znacilni`. Naš enotni `_RIVER_THRESHOLDS` (80/200/400 m³/s) je umerjen na
  Letuš in je bil za druge postaje napačen v obe smeri: pri Solčavi je prag za
  »Opozorilo« ležal nad tretjim pragom ARSO (100 m³/s), torej bi pravo visoko
  vodo prikazali kot normalno stanje. Približek se uporabi samo tam, kjer ARSO
  pragov nima (Medlog), in je tam označen z »(ocena)«.
- Oceno računata `riverStationStatus()` v `app.js` in
  `station_level()`/`station_status()` v `tools/generate_vodostaj_page.py` —
  namerna podvojitev (klient proti generatorju, isto načelo kot drugod v
  dokumentu); **če spremeniš eno, spremeni drugo**. `/meteogasilec/vodotoki/`
  funkciji uvozi, ne podvaja, in barvo čipa izpelje iz `station_level()`, ne iz
  besedila oznake — to se med postajami razlikuje.
- Nobena od teh oznak ni uradno opozorilo in tako mora tudi pisati na strani;
  za ukrepanje veljata ARSO in URSZR.


## Tlak v history.json: stopnica avgusta 2022 (23. 12. 2026)

Postaja je do 4. 8. 2022 kazala ~8,9 hPa preveč (primerjava s Celjem, `docs/analiza-znaki-jutri.md`). `correct_pressure()` v `update_history.py` surov zajem popravi, `history.json` je že popravljen: **ne kliči ga na podatkih iz `history.json`** (popravek bi se odštel dvakrat). 5. in 6. 8. 2022 sta brez tlaka. Pozimi ostane odmik –3 do –5 hPa, do 30. 6. 2024 je na dan ena sama vrednost. Blok »Tlak in vlaga« na naslovnici je vtipkan ročno. Test: `test_pojmi.py`.

## Krajevne strani in vodostaj v skupnem okvirju (29. 12. 2026)

Korak 2 prenove podstrani (okvir: skill `naslovnica-podoba`). Obe vrsti strani imata zgoraj eno veliko številko, stavek z odgovorom, kartice in šele nato besedilo.

- **Krajevne strani:** `tools/kraji_okvir.py` gradi `WX-VRH` (številka), `WX-ODG` (stavek) in `WX-PLO` (štiri ploščice). Polnita jih oba injektorja, vrstni red je `inject_current_weather.py`, nato `inject_forecast.py`.
- **Izmerjena številka iz Rečice stoji samo do `NAJDLJE_KM` = 5 km od postaje** (Rečica, pregled doline, Mozirje, Nazarje, Kamp Menina), z zapisano razdaljo. Drugje je številka napoved za kraj z oznako »ni meritev«. Kadar postaja ne oddaja, jo do vrnitve nadomesti napoved, tako označena. Vira se nikoli ne zlijeta.
- Stavek do 15. ure govori o današnjem višku, pozneje o noči; današnji višek ni nikoli nižji od izmerjene temperature. MTR dobi samo stran Rečice.
- Grafa po urah in po dnevih imata risbo za telefon (`.ok-tel`) in za računalnik (`.ok-pc`), tabele so v `<details>` in ostanejo v HTML.
- `inject_forecast.py` računa uro z `_zdaj()` (Ljubljana). Prej je strežnik v UTC začel napoved uro ali dve prezgodaj.
- **Vodostaj:** velika številka je izmerjen pretok pri Nazarjah. Postaje so razvrščene po toku (`tok()`), ne po zemljepisni dolžini: Veliko Širje je zadnje. Ploščica modela primerja model z običajnim pretokom po modelu, meritev navede posebej. `tok()` in `odgovor()` sta podvojeni v `reka.js` (`test_parity.vodostaj_reka`).
- Test: `tools/test_town_pages.py`, razdelka 9 in 10.

## Možen sneg v »Naslednjih 7 dni« (30. 12. 2026)

Kartica za 2. 1. 2027 je pisala samo »dež, 43 mm«, čeprav je model zvečer dal 22 mm pri 0,6–1,1 °C, ARSO pa »sneženje« (Filip: Windy kaže 15–30 cm). `cuSnow()` v `app.js` zato šteje **ure ob ledišču, ne povprečja dneva**; velja za obete na naslovnici in dnevne kartice v zavihku Napoved.

- Šteje ure s padavinami do 2 °C ali s kodo snega, skupaj vsaj 1 mm; zmrzujoč dež ne šteje. »Verjeten sneg«: povprečje teh ur do 1,6 °C (do 31. 12. 1,2), koda snega ali strinjanje ARSO; sicer »možen sneg«. Zgornja meja 1 cm na mm, spodnja četrtina tega (0 pri »možen«).
- Filip želi pri snegu odločnejšo napoved. **Praga slonita na eni noči** (26. 11. 2026: 9 cm pri 0,4–1,8 °C, dežemer 8,4 mm) in nista umerjena: po vsakem takem dogodku primerjaj z `data/snegofili-recica.json`.
- **Opis in ikona dneva (31. 12. 2026):** `cuDaySky()` ob verjetnem snegu z vsaj četrtino padavin napiše »Dež, nato sneg«, nad 60 % sneg; oznaka takrat pove centimetre. `cuHourCode()` uri do 1,6 °C da snežno ikono (trak 24 ur, graf »Danes«, hitri odgovori, zavihek Napoved).
- **Open-Meteo ostane glavni vir.** Meritve IREICA1, 58 dni od 1. 11. 2026, D+3: napaka Tmax/Tmin je 1,4/1,8 °C pri Open-Meteo (best_match), 2,9/2,7 pri ARSO (Ljubno, v povprečju 2 °C prehladen), 2,0/2,4 pri Yr, 2,0/2,2 pri ECMWF. Slaba je bila vrsta padavin, ne temperatura.
- ARSO je v podrobnostih vedno ločen vir (velja za Ljubno); kadar samo ARSO kaže sneg, piše »ARSO: sneg«.
- **Krajevne strani (1. 1. 2027):** `tools/sneg_napoved.py` je namerna podvojitev `cuSnow()`, `cuDaySky()` in `cuHourCode()` (`test_parity.sneg_v_obetih`). Uporabljajo jo stavek in ploščice na vrhu, grafa po dnevih in urah, odstavek »Sneg:« pod grafom, napoved v stavkih in Okrešelj. Temperatura je za vsak kraj svoja, ARSO je za vse Ljubno.
- **Ni narejeno:** MTR sneg, ki še računa s povprečjem dneva in fronte z večerno ohladitvijo podceni. Test: `tools/test_naslovnica_skladnost.py`.
