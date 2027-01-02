---
name: nevihte-arso
description: Nevihte, toča in opozorila ARSO: /nevihte/, nevihtna karta (WX-STORMMAP), poročila o neurjih, poročila in ugibalnik snega/zmrzali, kalkulator drv, vreme za prireditev, dolina v tednu, /arso-toca. Uporabi pri delu na nevihtah, ARSO opozorilih in teh straneh.
---

# nevihte-arso

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Opozorila ARSO gredo na `/nevihte/`, ne v blog

Prej je vsako opozorilo ARSO dobilo svojo blog objavo in šlo na FB/IG. GA4
(21. 7. – 17. 8. 2026) pokaže, da jih nihče ni bral: 5 objav, 10 ogledov,
**0 sekund** povprečnega časa branja, v Search Consoleu skupaj en klik. Objave
niso prinesle obiska, so pa redčile blog (12 od 99 objav) in sitemap.

Opozorilo je **stanje, ne novica** — velja nekaj ur in se prekliče. Zato:

- `tools/inject_arso_warnings.py` piše aktivna opozorila med markerja `WX-ARSO`
  na `/nevihte/`; `arso-newsjack.yml` teče vsakih 15 minut in nič ne objavlja.
- Čas preverjanja je v besedilu **samo datum, brez ure** — ura bi ob ciklu 15
  minut delala ~96 commitov na dan, tudi ko se opozorila ne spremenijo.
- 15. člen ZDMHS (navedba vira in časa izdaje ARSO) velja tudi tu — `fmt_issued()`
  in `classify()` sta uvožena iz `generate_arso_newsjack_post.py`, ne podvojena.
- 12 prejšnjih objav je pretvorjenih v **preusmeritve** na `/nevihte/` (noindex +
  canonical), ne izbrisanih — indeksirani URL-ji se ne smejo sesuti v 404.
- `generate_arso_newsjack_post.py` ostaja v repozitoriju zaradi teh dveh funkcij
  in zgodovine; kot generator objav se ne uporablja več.

**Stopnja in živa osvežitev (1. 1. 2027):** kartica nosi »Rdeče/Oranžno/Rumeno opozorilo«, najhujša je prva, potekla (`validEnd`) odpadejo. Posnetek v
strani zaostaja za urami (cron), zato ga `nevihte/opozorila.js` (ROČNO pisan) osveži z `/arso-warning`; ob napaki ali polju `error` obdrži zadnje stanje,
skrije potekla in to pove. `build_body()` ↔ `gradi()` je namerna podvojitev (`test_parity.arso_blok`); kategorije in nasveti gredo v JS iz `<script id="arso-kat">`.
`?v=` pečat skripte zapiše `frame()` (uporablja ga tudi `generate_nevihte_page.py`).

## Poročila o neurjih (`/nevihte/porocila/`, 7. 10. 2026)

Ideja po pregledu neurje.si (njihova moderirana poročila o toči, nalivih, vetru). Izvedba je naša:

- Worker `/nevihte/porocilo` (POST) shrani poročilo kot `cakajoce` v R2
  (`feedback/nevihte-porocila.json`); javni `/nevihte/porocila` (GET) vrne **samo odobrena**
  (privzeto 48 ur). Poročilo je do odobritve skrito — brez moderacije se nič ne objavi.
- **Moderacija je ročna**: `python3 tools/nevihte_moderacija.py list|odobri|zavrni <id>`
  (`DELETE_SECRET`, isti zaklep po IP kot galerija). Ni v nobenem workflowu.
- **Brez fotografij in brez GPS** (kraj + regija): fotografije bi terjale lastno moderacijo in
  odstranjevanje EXIF, natančna lokacija razkriva zasebna zemljišča. Če kdaj dodaš fotografije,
  uporabi obstoječi galerijski vzorec (`photos/`, status `pending`).
- Poročilo bralca **ni meritev in ni uradno opozorilo** — tako piše na strani. Ne mešaj ga v
  nevihtno karto ali njeno preverjanje (`verify_storm_map.py` meri samo proti strelam).
- `NP_TIPI`/`NP_REGIJE` v `worker.js` sta namerna podvojitev s
  `tools/generate_nevihte_porocila_page.py` (`test_parity.py` ju primerja). Besedilo bralcev se
  izriše samo prek `textContent`.
- Honeypot `website`, omejitev 10 poročil/uro po IP (`nevihte_porocilo_rl:<ip>`).

### Poročila o snegu in snežni ugibalnik (`/zima/sneg-porocila/`, `/zima/sneg-ugibalnik/`, 18. 11. 2026)

Postaja IREICA1 snega ne meri, zato MTR sneg (kartica »Sneg v dolini«) nima izmerjene resnice. Dva poceni vira:

- **Poročila (`tools/generate_sneg_porocila_page.py`, ročno, stran je statična):** en dotik = stanje (`lezi`/`pada`/`dez-sneg`/`brez`) + višinski pas
  (`p0` do 400 m, `p1` 400–700, `p2` 700–1000, `p3` nad 1000) + regija (12 statističnih regij). `POST /sneg/porocilo`, `GET /sneg/porocila?ur=24|72` v `worker.js`.
  **Brez prostega besedila, GPS, IP-ja in id-ja v zapisu, zato brez moderacije** (druga pot kot `/nevihte/porocila/`). R2 `feedback/sneg-porocila.json`, zapisi se
  ob vsakem zapisu režejo na 72 h (cap 5000). Javni so samo agregati po celici (regija × pas); **sodba šele od `SNEG_MIN_N` = 3 poročil, od katerih jih vsaj
  `SNEG_MIN_SHARE` = 60 % pove isto**, sicer »premalo poročil« ali »poročila se razhajajo«. Zlorabe: ista celica z iste naprave 1× na 2 h (KV `sneg_cell:<ip>:<regija>:<pas>`),
  30 poročil/uro po IP, honeypot. KV je neatomaren, IP-ji se menjajo: poročilo je **neverificirano opažanje, ne meritev in ne uradna informacija** (tako piše na strani).
  `STANJA`/`PASOVI`/`REGIJE` in pragova sta namerna podvojitev worker ↔ generator (`test_parity.sneg_porocila`).
- **Ugibalnik (`tools/generate_sneg_ugibalnik_page.py`, ročno; JS `zima/sneg-ugibalnik/ugibalnik.js` je ROČNO pisan, model izvožen za Node):** ugib datuma prvega snega
  (≥ 1 cm višine odeje, ARSO Gornji Grad, od 1. oktobra) — **isti dogodek kot `/novosti/prvi-sneg-<sezona>/`** (`detect_first_snow()`), ne nova meritev.
  `tools/sneg_ugibalnik_resolve.py` (korak v `seo-smart-routine.yml`, `continue-on-error`) prepiše datum iz `novosti.json` v `data/sneg-ugibalnik.json`
  (prepiše samo ob spremembi); bereta ga stran in worker (`POST /sneg/ugibanje` po prvem snegu vrne 409; če vira ne doseže, ne zapira). Zmagovalca določi brskalnik
  (`ranking()`): najmanjša razlika v dneh, pri izenačenju prej oddan ugib, **ugibi, oddani na dan snega ali po njem (lokalni datum), se izločijo** — zato je fail-open
  na workerju neškodljiv. En ugib na naključni id brskalnika (`wx-sneg-ugib-id`), zaklenjen; datum od danes do 30. aprila; 10 ugibov/dan po IP. Dogodek z `gap`
  je »prvi v podatkih, ki jih imamo«. Klimatologija na strani (prvi dan z ≥ 1 cm po zimah 2019/20–2025/26: 22. 11.–25. 12., mediana 2. 12.) je izračunana iz arhiva
  ARSO (`daily-1748.json`). Ugibalnik je zabava brez nagrad.
- Test: `tools/test_sneg.mjs` (pravi `worker.js` z lažnim R2/KV/fetch + model ugibalnika; v `parity.yml`), 8 mutacij v `mutation_check.py`. `zasebnost.html` oba opisuje.
- **Arhiv:** `tools/log_sneg_porocila.py` (korak v `seo-smart-routine.yml`, dnevno) doda agregate zadnjih 24 h v `data/sneg-porocila-dnevno.csv` (regija × pas, števila po stanjih, sodba);
  preskoči tek, če je zadnji zapis mlajši od 20 h (okna se ne prekrivajo), in ob nedosegljivem workerju ali brez poročil ne zapiše nič (**praznina ni »ni snega«**). Test: `test_sneg_porocila_log.py` (v `parity.yml`, skupaj z razrešitvijo ugibalnika).
- **Ugibalnik prve zmrzali (`/ugibalnik-zmrzal/`, 19. 11. 2026)** po istem vzorcu: `tools/generate_zmrzal_ugibalnik_page.py` (ROČNO, samo klimatologija iz `history.json`: prva zmrzal po jesenih od 2020, brez ERA5), **ista ročno pisana `zima/sneg-ugibalnik/ugibalnik.js`** (nastavitve so atributi `data-*` na `#ug-app`, `cfgFrom()`; brez njih veljajo snežne, zato snežna stran ostane nespremenjena), worker `GET /zmrzal/ugibanja`, `POST /zmrzal/ugibanje`, razrešitev `tools/zmrzal_ugibalnik_resolve.py` → `data/zmrzal-ugibalnik.json` (korak v `seo-smart-routine.yml`). **Merilo je zmrzal (najnižja temperatura dneva ≤ 0 °C na IREICA1, od 1. septembra), ne slana** (led na površini; postaja meri zrak). Resnica je dogodek `prva-zmrzal-<sezona>` v `novosti.json`, **ki do 19. 11. 2026 ni nastal nikoli** (pogoj »prej ni bilo zmrzali« je štel zimske zmrzali od 1. januarja; popravljeno v `detect_events()`, `tools/test_first_frost.py`; dogodek za 2026 nastane ob naslednjem teku, prva zmrzal je bila 23. 10., −0,1 °C). **Sezona se začne 1. avgusta, ugib je od 1. septembra do 31. decembra**; stran je ne zapiše (JS jo izračuna iz datuma), zato je ob prehodu sezone ni treba regenerirati, ob koncu sezone pa poženi generator (klimatologija). Konstante `SEASON_MONTH`/`END_MD` (razreševalnik) ↔ `_zSezona()` (worker) ↔ `data-season-month` (stran) varuje `tools/test_zmrzal_ugibalnik.mjs` (pravi worker z lažno uro, 15 mutacij) in `test_zmrzal_resolve.py`. Ni narejeno: FB/IG objava in zgodba. **Po deployu workerja preveri** `GET /zmrzal/ugibanja` in oddajo ugiba (od 1. avgusta 2027).
- **Ni narejeno:** uporaba arhiva v `verify_sneg.py` (poročila MTR snega še ne preverjajo; potrebuje nabor dni z dovolj poročili); vrstica v `REGISTER` (`check_freshness.py`);
  FB/IG objava in zgodba za ugibalnik. **Po deployu workerja preveri** `GET /sneg/porocila` in `/sneg/ugibanja` ter oddajo na obeh straneh.

### Kalkulator drv (`/zima/poraba-drv/`, 18. 11. 2026)

`tools/generate_drva_page.py` (dnevno v `seo-smart-routine.yml`, da stran kaže letošnje stopinjske dni do včeraj; commit `zima/poraba-drv/`) + ROČNO pisan `zima/poraba-drv/drva.js`
(model `remaining/scenarios/modeA/modeB/dayIndex` izvožen za Node, kot pri ugibalniku). V stran se vdela (`#drva-data`) kumulativna krivulja stopinjskih dni po sezonah iz `history.json`
(samo `tempAvg`, brez ERA5): **ista definicija kot članek »Koliko kuriti?« (`hdd()` v `generate_zima_clanki.py`: dan pod 12 °C prispeva 20 − T, sezona 1. 10.–30. 4.)** in iste številke
(5 sezon 2020/21–2024/25: 3156, 3281, 2781, 2565, 2817, povprečje 2920; generator pade, če se razlikujejo). Sezona 2025/26 (4 manjkajoči dnevi, 2877) je samo izbira »lanske« zime.

- **Dva načina:** A = lanska poraba (prm) × razmerje stopinjskih dni (z neobveznim od vremena neodvisnim deležem, ki se pri »od danes do 30. 4.« razdeli po deležu sezone); B = iz hiše
  (m², kWh/m²·leto v povprečni zimi, izkoristek peči, energija v prm). Tri scenarije (najtoplejša, povprečna, najhladnejša zima), »cela sezona« in »od danes do 30. 4.«, rezerva, neobvezna cena.
- **Orientacijski izračun, ne obračun** (tako piše). Poraba je sorazmerna s stopinjskimi dnevi (poenostavitev: topla voda, sončni dobitki, način ogrevanja). Pet sezon je malo, zima je lahko hladnejša od najhladnejše.
- **Viri za energijo drv:** 500 kg na prm (predpis, Uradni list RS 14/2017), ~4 kWh/kg pri 20 % vlage, vsakih 10 % vode ~12 % manj (občinski priročnik »Les kot energent za ogrevanje«, Lendava);
  presetov 2000/1760/1550 kWh/prm. **Drevesnih vrst ne ločimo** (razlike niso preverjene). Potrebe po toploti (35/70/150/220 kWh/m²·leto) so ocene; samo »pod 35« je iz literature; izkoristek 75 % je naša
  predpostavka. Vrednosti so vse vnosna polja, uporabnik jih lahko spremeni. Vnosi so samo v brskalniku (`wx-drva-v1`).
- Test: `tools/test_drva.mjs` (model + vdelani podatki; v `parity.yml`), 4 mutacije v `mutation_check.py`. **Ni narejeno:** primerjava z dejansko porabo iz več let, ločitev drevesnih vrst, drugi energenti (peleti, olje).

### Vreme za poroko in prireditve (`/vreme-za-prireditev/`, 18. 11. 2026)

Klimatologija po datumih (ne napoved): `tools/generate_prireditev_page.py` (od 19. 11. 2026 dnevno v `seo-smart-routine.yml`, skupaj z `generate_rojstni_page.py`: testa `test_prireditev.mjs`/`test_rojstni.mjs` zahtevata enakost vdelanih podatkov s `history.json`, ki se dnevno daljša) + ROČNO pisan
`vreme-za-prireditev/prireditev.js` (model `buildDays/share/exact/best/wilson` izvožen za Node). V stran se vdelajo dnevne vrednosti iz `history.json` (najvišja, najnižja, padavine; ~40 kB,
brez ERA5, dan z manjkajočim poljem odpade), JS za izbran datum in okno ±3/7/14 dni izračuna **delež »primernih« dni v vseh letih** (padavine strogo pod pragom IN najvišja v obsegu IN neobvezno
najnižja ≥ meja), pokaže točno ta datum po letih in najboljše datume v ±14 dneh. Merila profilov (poroka 0,2 mm, 18–30 °C; večerna prireditev 0,2 mm, 18–33 °C, najnižja ≥ 9; šport 1 mm, 10–25 °C)
so MOJA izbira (vidna in spremenljiva na strani); **dnevne padavine so strožje merilo od ur prireditve** (stran to pove). Interval (Wilson) je optimističen, ker so sosednji dnevi soodvisni; razlike
med sosednjimi datumi so ob 7 letih šum. Toče, neviht in vetra podatki ne vsebujejo, kar stran izrecno pove. Statična tabela po mesecih je rezerva brez JS (iz vseh dni meseca, ne iz okna).
Podatki so z ene postaje na dnu doline (366 m). Test: `tools/test_prireditev.mjs` (model + enakost vdelanih podatkov s `history.json`; v `parity.yml`), 4 mutacije. **Ni narejeno:** več postaj/višin,
upoštevanje ur dneva (`hourly-observations.csv` je prekratek), povezava s trenutno napovedjo.

### Dolina v tednu: tedenski povzetek in e-pošta (`/dolina-v-tednu/`, 18. 11. 2026)

`tools/generate_dolina_v_tednu.py` (`dolina-v-tednu.yml`, ponedeljki 04:40 UTC, GitHubov cron zamuja ure) iz `history.json` (samo zunanja polja, brez ERA5) izračuna povzetek zadnjega **popolnega** tedna (pon–ned,
`last_full_week()`; teden z < 6 dnevi meritev se ne objavi): skrajne vrednosti, povprečje proti »običajnemu« (isti koledarski teden prejšnjih let, ±3 dni, **samo ob ≥ 3 prejšnjih letih**), padavine, zmrzal,
najmočnejši sunek, novosti iz `novosti.json`, članki iz `blog.json`, napoved MTR **po datumu** (ne po `lead`; samo če ni starejša od 2 dni). Naslov tedna je prvo pravilo, ki velja (moker ≥ 20 mm in ≥ 2× običajno,
skoraj suh, ±2 °C, ≥ 4 zmrzali, sunek ≥ 50 km/h, sicer običajen); nič ni vtipkano. Zapisi v `data/dolina-v-tednu.json` (en na teden, najnovejši prvi), stran kaže zadnji teden + 11 prejšnjih.

- **E-pošta je LOČEN seznam od naročnine na nove članke** (drug namen, druga privolitev; `/blog-subscribe` ostaja nedotaknjen): `worker.js` `/tedenski/prijava` (dvojni opt-in, 5/uro po IP, honeypot),
  `/tedenski/potrdi`, `/tedenski/odjava` (en klik, `List-Unsubscribe`), `POST /tedenski/poslji` (`SUBSCRIBE_SECRET || DELETE_SECRET`, `_safeEq`; `html` mora vsebovati `{{ODJAVA}}`, ≤ 100 kB;
  **en teden se pošlje samo enkrat**: KV `tedenski_poslano:<teden>`, `force` ga obide). R2 `subscribers/tedenski-pending.json` / `tedenski-confirmed.json`: samo e-naslov, žeton, čas.
  Pošilja Resend (`RESEND_API_KEY`, `SUBSCRIBE_FROM`/`NOTIFY_FROM`), kot pri članih.
- **Pošiljanje je privzeto IZKLOPLJENO**: korak v `dolina-v-tednu.yml` teče samo ob repozitorijski spremenljivki `TEDENSKI_POSLJI=true` ali ročnem zagonu z `poslji=true`; potrebuje secret `SUBSCRIBE_SECRET`
  (isti problem kot `morning-digest.yml`: dokler ga ni, pošiljanje pade, stran in arhiv pa se vseeno posodobita). **Pred vklopom:** preveri Resend pošiljatelja/domeno in pošlji `python3 tools/send_dolina_v_tednu.py --dry-run`
  (izpiše zadevo in HTML). `send_dolina_v_tednu.py` pošlje samo zapis, mlajši od 9 dni.
- `zasebnost.html` ima razdelek (e-naslov brez združevanja z drugimi seznami, ponudnik kot obdelovalec). Test: `tools/test_dolina_v_tednu.py` (izračun, slovnica, napoved, e-pošta, pošiljalec) in `tools/test_tedenski.mjs`
  (pravi worker, lažen R2/KV/Resend; obe v `parity.yml`), 9 mutacij. **Ni narejeno:** povezava do prijave z naslovnice/bloga, FB/IG objava povzetka, tedenski povzetek za druge kraje, vrstica v `REGISTER`.

## Toča zdaj po radarju ARSO (`/arso-toca`, 7. 10. 2026)

Neurje.si prikazuje »verjetnost toče« — vir je ARSO (`warning_hp_<POKRAJINA>_latest.rss`, 15 pokrajin,
osvežitev ~10 min, stopnja 0–3/3 iz radarjev Lisca in Pasja ravan). Pri nas:

- `worker.js` `/arso-toca` prebere vseh 15 RSS vzporedno, rob predpomni 5 min (`cf.cacheTtl`),
  `_parseArsoToca()` razbere stopnjo in čas izdaje. Pokrajina brez odgovora ima `level:null` — **nikoli
  ne izpiši »ni toče«, če vira nisi prebral** (isto načelo kot ARSO opozorila na MeteoGasilcu).
  Test razčlenjevanja je v `tools/test_parity.py` (`arso_toca_razclenjevanje`); regexa sta nizova
  (`RegExp`), ker izrezovalnik `_parity_js.mjs` ne prenese oklepajev v regex literalih.
- Prikaz (`TOCA_LIVE_HTML`) je **samo JS** na `/toca/` in `/nevihte/` — to je zaznano stanje, ne
  novica; statični posnetek bi hitro zastarel. Klic ob nalaganju in nato največ na 5 min, samo ko je
  zavihek viden. Namerna podvojitev med `generate_toca_page.py` in `generate_nevihte_page.py`.
- `generate_nevihte_page.py` prepiše bloka WX-STORMMAP/WX-ARSO na rezervno besedilo — **po ponovnem
  zagonu ga ne commitaj brez injektorjev** (jih poganja `nevihte-forecast.yml`).
- Ni uradno opozorilo; stran napoti na ARSO.

## Nevihtna karta Slovenije (WX-STORMMAP)

Vsak dan mora biti do 7:00 zjutraj po naši uri pripravljena nova karta (zahteva
31. 8. 2026, prej je bil termin 10:00) — `tools/generate_storm_map.py` sestavi **lastno**
statično karto nevihtnega potenciala za vso Slovenijo (ne kopija tuje karte,
npr. Neurje.si) in jo `tools/inject_storm_map.py` vgradi med markerja
WX-STORMMAP na `/nevihte/` — isti vzorec kot WX-ARSO zgoraj (rezervni blok v
`generate_nevihte_page.py`, injektor javi napako in konča z 1, če markerjev
ni).

- **Ocena je ista formula kot povsod na strani** — `storm_threat_score()` iz
  `generate_nevihte_page.py` je uvožena, ne podvojena. Mreža točk, obris
  Slovenije in barvna lestvica pa so prepisani iz app.js (`SLO_POLY`,
  `SLO_CITIES`, `buildSloGrid`, `sloScoreColor` — živi zavihek »Lovec na
  nevihte« → karta Slovenije na naslovni strani). JS in Python ne moreta
  deliti iste kode — **če spremeniš eno, spremeni tudi drugo**.
- Ocena na vsaki mrežni točki je **najvišja pričakovana danes** (od zdaj do
  konca dneva), ne trenutna — karta pove, kaj lahko danes pričakuješ.
- Piše `og/storm-map/<datum>.jpg` (1080×1350, feed) in `<datum>-story.jpg`
  (1080×1920, zgodba) + `latest.json` (kazalec + `should_post`). Stare karte
  (>14 dni) pobriše sam, isto kot dnevna zgodba.
- **FB/IG (feed + zgodba, oboje) gresta ven samo, če je nekje v Sloveniji
  danes vsaj ZMERNO** (ocena >= 22) — `should_post` v `latest.json`,
  preverjajo ga `tools/post_storm_map_to_facebook.py`,
  `tools/post_storm_map_to_instagram.py` in workflow sam (za zgodbo). Razlog:
  vsakodnevna objava "brez neviht" bi imela isto usodo kot stare ARSO objave
  (glej razdelek zgoraj — 0 sekund povprečnega časa branja).
- Zgodba gre prek obstoječih `tools/post_story_to_facebook.py` /
  `post_story_to_instagram.py` (sprejmeta URL slike kot argument) — ni
  podvojenega objavljalnika za zgodbe, samo za feed (karta ni blog članek iz
  `blog.json`, zato `tools/post_to_facebook.py`/`post_to_instagram.py` ne
  ustrezata).
- **Termin:** isti dvojni-cron + gate vzorec kot dnevna zgodba
  (`tools/storm_map_gate.py`, okno 6:00–8:00 — trdi rok je 7:00 zjutraj,
  lastno stanje `tools/.storm_map_state.json` — ločeno od `.story_state.json`).
  Če cron zamudi tudi to okno, `nevihte-forecast.yml` vgradi zadnjo znano
  karto, jasno označeno kot staro (glej `tools/inject_storm_map.py`) — raje
  star podatek kot prazna stran.
- Slovenija je širša kot visoka, zato bi sredinjena karta na pokončni zgodbi
  (9:16) pustila velik prazen pas nad/pod njo — `render()` v
  `generate_storm_map.py` zato karto poravna na vrh in prazen prostor pod njo
  (če ga je dovolj) zapolni s seznamom potenciala po mestih namesto praznine.

**NA PAVZI do aprila 2027** (28. 10. 2026, Filip: pozimi je nevihta redka): posla v `storm-map.yml` in `storm-verify.yml` imata
`if: ${{ false }}`, worker ne sproži `storm-map.yml` (`_cronDispatchScheduledWorkflows`), vrstici v `REGISTER` (`check_freshness.py`) sta
zakomentirani. `/nevihte/` kaže zadnjo karto, označeno kot staro (`inject_storm_map.py`). Vklop aprila: odstrani `if`, odkomentiraj dispatch
v workerju in obe vrstici v `REGISTER`. Kartice na FB/IG ne gredo ven.

### Preverjanje karte proti dejanskim strelam (1. 10. 2026)

Karta je do zdaj trdila oceno, ne da bi kdo izmeril, ali drži. Zdaj jo vsak dan
po polnoči preveri `tools/verify_storm_map.py` (`storm-verify.yml`, 01:20 UTC):

- `generate_storm_map.py` poleg slik zapiše **trajen** arhiv ocene po mrežnih
  točkah, `data/storm-map-forecasts/<datum>.json` (slike se po 14 dneh pobrišejo,
  arhiv ne).
- Worker vrne strele okna po celicah iste mreže:
  `/strele-zgodovina.json?celice=1&od=<ms>&do=<ms>` (`LightningLogger.cells()`,
  SQL v `LTG_CELLS_SQL`; okno največ 36 h, surove strele se hranijo 14 dni).
- **Okno je od izdaje karte do polnoči**, ne ves dan: ocena je »najvišja od zdaj do
  konca dneva«, zato karta, ki je zaradi zamude crona nastala ob 13:00, ni kaznovana
  za jutranjo nevihto.
- **Prazen zapis ni »ni strel«.** `keepAlive()` vsakih 5 minut zabeleži, da je bila
  povezava živa (tabela `uptime`); dan z < 90 % pokritosti (ali pred začetkom
  zapisa pokritosti) se označi `skipped` z razlogom in se ne šteje.
- Točka je »zadeta«, če je v njeni celici (≈ 20 × 17 km) vsaj ena strela.
  Rezultat (po stopnjah ocene + dnevna raven) gre med markerja `WX-STORMVERIF` na
  `/nevihte/`; `nevihte-forecast.yml` ga po vsakem generiranju strani vgradi nazaj
  (`verify_storm_map.py inject`). Do `MIN_STORM_DAYS` (10) dni s strelami nad
  Slovenijo stran pove, da je rezultat zgoden — čez zimo bo to trajalo.
- Teste (`tools/test_storm_verify.py`, v `parity.yml`) poganjajo okno, pokritost,
  kontingenčne tabele in **isti SQL nad sqlite3** kot v Pythonu.

**Odkrito ob tem — karte od 31. 8. ni:** `storm-map.yml` teče po GitHubovem
urniku šele 11:00–12:00 UTC (= 13:00–14:00 po naši uri), gate pa spusti samo
6:00–8:00, zato vsak dan »uspe« brez dela; zadnja karta je `2026-08-31`. Varovalka v
workerju (`_cronDispatchScheduledWorkflows`) ne naredi nič: `workflow_dispatch` ni
bilo od 31. 8. niti enega, torej **secret `GH_DISPATCH_TOKEN` takrat ni bil nastavljen**
(`wrangler secret put GH_DISPATCH_TOKEN`, fine-grained PAT, Actions: read & write). **Zdaj je nastavljen** (5. 11. 2026: `/health` → `dispatch` ok, `vodostaj-forecast.yml` se sproži na 30 min od ≥ 2. 10.).
Hkrati so bili njeni termini napačni (6:10–7:40 **UTC** je 7:10–9:40 po naši uri,
poleti vsi zunaj okna) — popravljeno na 4:10/4:40/5:10/5:40 UTC. Brez žetona se
ne bo spremenilo nič: preverjanje dobi napoved šele, ko karta nastane v svojem oknu.

## Prenova podstrani (29. 12. 2026)

- **`/arso-warning` ob izpadu ARSO vrne 200 s praznim `alerts` in poljem `error`.** To ni »ni opozoril«: `fetch_alerts()` in `gasilec.js` v tem primeru vržeta napako, stran pove, da vira ni bilo mogoče preveriti (`test_stale_inputs.py`, mutacija). Nov odjemalec mora polje `error` upoštevati; `tv/tv.js` ga še ne.
- Na `/nevihte/` je prva kartica uradno opozorilo ARSO, šele nato naša ocena. Markerji `WX-ARSO`, `WX-STORMMAP` in `WX-STORMVERIF` morajo ostati v isti kartici kot njihov `<h2>`.
