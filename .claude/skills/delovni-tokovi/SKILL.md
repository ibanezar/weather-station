---
name: delovni-tokovi
description: Zanesljivost delovnih tokov: zelena kljukica ni dokaz, GitHub cron zamuja ure, časovna vrata (gate), varuh svežine REGISTER, dimni test, /health cron opravil, vrstni red workflowov. Uporabi pri novem ali spremenjenem workflowu, check_freshness.py, *_gate.py, git add v workflowih.
---

# delovni-tokovi

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Zelena kljukica workflowa ni dokaz, da je izdelek nastal (1. 10. 2026)

**GitHubov cron zdaj zamuja 5–7 ur** (cron 05:00 UTC steče ~11:00 UTC = 13:00 po naši
uri; `update-history` ob 01:15 UTC steče ob ~07:00). Delovni tokovi s časovnimi
vrati (`tools/*_gate.py`) tak tek zavrnejo in **vseeno javijo uspeh** — zato je bilo:

- **nevihtne karte od 31. 8.** (okno 6:00–8:00, zadnja karta `2026-08-31`),
- **padavinske karte od 11. 9.** (isto okno; to okno je bilo za padavinsko karto tudi
  sicer napačno — pred jutranjo meritvijo ARSO podatka ni, glej spodaj) — en mesec oz. 20 dni brez nove karte,
  brez opozorila nikogar. Odkrito je bilo naključno ob gradnji preverjanja strel.
- Termika (`igra_gate.py`, okno 5:00–12:00): današnji nivo je bil ob 13:00 še
  včerajšnji (`igra/nivo.json` `datum` = včeraj). Okna **nisem razširil**: kdor je igral
  zjutraj, ne sme zvečer dobiti drugačnega stropa (glej razdelek Termika) — to je
  Filipova odločitev, ne napaka v kodi.
- Dnevna zgodba (6:00–18:00), digest (7:00–18:00): široka okna, delujeta.
  `frost-risk.json` je od 27. 8. star **zaradi sezone** (mar–maj), ne okvare.

Kar je zdaj narejeno:

- **Pozni tek kart:** `storm_map_gate.py` in `precip_map_gate.py` po koncu okna
  (`WINDOW_END` = 8:00) do `LATE_END` = 20:00 še vedno sestavita karto (stran + arhiv sta
  spet sveža), a izhod `late=true` **prepreči objavo na FB/IG** (jutranja karta, objavljena
  popoldne, bi lagala); `inject_storm_map.py` na strani pove, ob kateri uri je karta
  nastala. `tools/test_gates.py` zaklene vedenje (22 preverjanj).
- **Padavinska karta potrebuje podatkovno rešitev, ne samo vrat** (ugotovljeno ob prvem
  pozno zagnanem teku 1. 10.): ARSO `rr24h_val` je zapolnjen **samo v jutranji meritvi**
  (8:00 CEST), v urnih meritvah čez dan je prazen — generator je zato padel z »ni
  nobene postaje z rr24h_val«. Zato **Cloudflare cron 06:30/07:30 UTC**
  (`_cronSnapshotArsoRr24h` v `worker.js`) jutranji posnetek shrani v KV
  (`arso_rr24h:<datum>`, 3 dni), generator ga prebere prek `/arso-rr24h` kadarkoli
  čez dan (`fetch_snapshot()`), brez posnetka pade nazaj na živi vir. To NE rabi
  `GH_DISPATCH_TOKEN`. `tools/test_precip_snapshot.py` preverja, da worker razbere iste
  postaje kot ET. Prvi posnetek nastane naslednje jutro po deployu; do takrat pozni tek
  pade (vidno kot rdeč tek in v varuhu svežine).
- **Padavinska karta ima svoje okno, 7:00–11:00** (`precip_map_gate.py`, 2. 10. 2026):
  okno 6:00–8:00 je bilo prepisano od nevihtne karte, podatek pa obstaja šele po jutranji
  meritvi ARSO ob 06:00 UTC — prvi dan z `GH_DISPATCH_TOKEN` so vsi štirje sproženi teki
  padli z »ni nobene postaje z rr24h_val«. Karto zdaj sproži **worker takoj za jutranjim
  posnetkom** (cron `30 6-7 * * *`: `_cronSnapshotArsoRr24h`, nato dispatch
  `precip-map.yml`, beat `dispatch_precip`), ne skupni dispatch ob 4:10–5:40 UTC.
- **Naša postaja na padavinski karti** (20. 11. 2026, Filip): `generate_precip_map.py` doda na karto (`/padavine-karta/`, feed, zgodba) IREICA1 na Rečici kot oznako z vijoličnim robom, barvo po istih pragovih kot ARSO.
  **Isto 24-urno okno kot ARSO** (06:00 UTC do 06:00 UTC = 7:00 CET): `fetch_station_rr24h()` vzame dnevni kumulativi `rainfall.daily` (samo zunanje polje, Ecowitt `device/history`, en klic na lokalni dan,
  ker kumulativa pade ob lokalni polnoči) in sešteje (zadnja vrednost prvega dne − vrednost ob začetku okna) + vrednost ob koncu okna. **Brez številke, ne napačna številka:** vrzel ≥ 15 min ob robu okna ali zvečer prvega dne,
  kumulativa, ki pade, Ecowitt nedosegljiv ali dan z ročnim popravkom dežemera (`PRECIP_OVERRIDES`/`PRECIP_TEST_DEDUCTIONS` v `update_history.py`) → karta je brez postaje kot prej (pika z imenom). Postaja je gost med ARSO:
  **ne šteje v lestvico »Postaje z največ dežja«, v `top` ali v `should_post`**; v nogi slike in na strani je navedena ločeno. `latest.json` ima `station_mm`. Test: `tools/test_precip_station.py` (v `parity.yml`).
  Poznejši tek (`late`) uporabi isto okno (do 06:00 UTC tistega dne), ne »zadnjih 24 ur do zdaj«.
- **Cloudflare varovalka** (`_cronDispatchScheduledWorkflows`) kliče `storm-map.yml` in
  `vodostaj-forecast.yml` (padavinske karte ne več — glej zgoraj). Rabi `GH_DISPATCH_TOKEN`; ta je od ≥ 2. 10. nastavljen (5. 11. 2026 preverjeno), `storm-map.yml` je na pavzi, zato dejansko tečeta `vodostaj-forecast.yml` in od 14. 11. 2026 `daily-story.yml` (`force: "false"`, ker je privzeti `force` pri ročnem zagonu `true`). Pozni tek ostaja dopolnilo za delovne tokove, ki jih worker ne sproži.
- **Varuh svežine** `tools/check_freshness.py` (`freshness-watch.yml`, 06:40 in 18:40
  UTC): gleda sam izdelek (`REGISTER`: datoteka, polje s časom, največja starost) in
  ob zastarelem odpre issue z oznako `stale-output`, ko je spet vse sveže, ga zapre.
  **Nov dnevni izdelek = nova vrstica v `REGISTER`**; `tools/test_freshness.py` preveri,
  da se vsaka vrstica res razreši (napačna pot bi sicer pomenila, da nikoli ne opozori).
  Praga sta radodarna (zamude so ure); lovi okvare, ki trajajo dneve. **Izpad vira:** izdelek, ki ob izpadu obdrži stari `generated_at`, lahko zapiše `napaka` in `zadnji_poskus` (vzorec: `record_failure()` v `refresh_arso_sneg.py`, 5. 12. 2026); varuh ju izpiše ob zastarelosti (`failure_note()`). Isti izdelek je v `REGISTER` samo enkrat (test). **Načini branja** (`REGISTER`): `ts`, `date`, `maxkey`, `csvdate` (prvi stolpec zadnje vrstice), `csvcol` (stolpec po imenu, datum ali ISO čas) in `firstdate` (seznam JSON, prvi zapis) in `regexdate` (besedilna datoteka, regex zajame datum; uporabljen za kartico dnevnega dejstva v `index.html`, ki je 19. 11. 2026 po povozu bota zaostajala dan za `history.json`). 19. 11. 2026 so dodani tudi dnevniki, ki se nabirajo samo s tekočim zajemom in jih izpad nepovratno prizadene (`profile-/ensemble-/forecast-forward-log.csv`, `hourly-observations.csv`, `solar-5min.csv`, `varpolje-solar-5min.csv`, `mtr-live-log.csv`), odčitki ARSO snega, `sneg-verification.json`, `sonce-preverjanje.json`, `snegofili.json` in `dolina-v-tednu.json`.

### Zakaj cron zamuja: GitHub dostavi ~6 tekov na dan (meritev 1. 10. 2026)

Pogosti workflowi sploh ne tečejo na urnik: `toca-tracker` (`*/15`, 96/dan) ima ~6,1 teka/dan,
`retry-pages-deploy` (`*/20`, 72/dan) ~5,9/dan, `prerender-current` (urno, 24/dan) ~5/dan
(100 zaporednih tekov zajema ~16 dni). GitHub cron dogodke očitno združuje v pakete na
~4 ure — zato dnevni workflowi zamujajo 5–7 ur in časovna vrata (6:00–8:00) tiho zavračajo
vsak tek. **Pogosti urniki so torej varljivi:** `*/15` pomeni ~vsake 4 ure; karkoli, kar
potrebuje boljšo ločljivost (opozorila, jutranje karte), mora teči na Cloudflaru
(`wrangler.toml` crons) ali ga mora Cloudflare sprožiti prek `GH_DISPATCH_TOKEN`.
`tools/measure_cron_throughput.py` (korak v `freshness-watch.yml`, tabela v povzetku teka)
to meri vsak dan; vzroka (obremenitev repozitorija ali politika GitHuba) ni mogoče ločiti,
zato redčenje urnikov ni bilo izvedeno brez dokaza, da pomaga — primerjaj tabelo čez čas.

**`prerender-current.yml` sproži worker vsako uro ob :18** (29. 12. 2026, cron `18 * * * *`, beat `dispatch_prerender`): GitHub ga je zaganjal na 4–8 ur, zato je bila meritev v HTML stara, `data-pasica` (velja 150 min) pa potekla in se je stran ob prihodu pasice opozoril premaknila (CLS telefon 0,05, namizje 0,07). GitHubov urnik ostane kot rezerva; workflow nima vrat, dvojni tek je neškodljiv. **Vsak urnik v `wrangler.toml` rabi svojo vejo z `return` v `scheduled()`**, sicer požene vsa petminutna opravila (`test_dispatch_force.py`).

### Zima in crnivec.si: vrata, ponovni poskus in rdeč tek ob starih podatkih (26. 11. 2026)

crnivec.si je bil 26. 11. dopoldne star dva dni: `zima-forecast.yml` ima en GitHubov cron (`50 5 * * *`), ki je zamujal 8–11 ur (tek 24. 11. ob 16:29, 25. 11. ob 16:08 UTC), in 25. 11. je Open-Meteo odpovedal
(»handshake operation timed out«). `winter_engine.py` je obdržal stari `data/winter-data.json` in vrnil 0, tek je bil zelen, stran pa je pisala »Posodobljeno 24. 11. ob 17:29«. Zdaj:

- **Ponovni poskusi:** `fetch_open_meteo_retry()` (4 poskusi, zamiki 5/15/45 s, isti vzorec kot `gobe_model.fetch_forecast`); `main()` jo kliče namesto `fetch_open_meteo()`. Po zadnjem izpadu ostane stari zapis (kot prej).
- **Worker sproži zimo** (`_cronDispatchScheduledWorkflows`, 4:10/4:40/5:10/5:40 UTC, `force: "false"`). Štirikratni klic je varen zaradi **vrat**: posel `gate` v `zima-forecast.yml` (`tools/zima_gate.py check`) spusti skozi samo tek,
  ki `generated_at` v `data/winter-data.json` danes (po lokalnem datumu) še ni premaknil. Ker se `generated_at` zapiše samo ob uspešnem klicu Open-Meteo, je naslednji termin (30 min pozneje) **hkrati ponovni poskus**;
  pozni GitHubov cron isti dan ne naredi nič. Ročni zagon ima `force` privzeto `true` (obide vrata, kot pri dnevni zgodbi); dispatch brez `force: "false"` bi obšel vrata (preverja `test_dispatch_force.py`).
- **Zadnji korak `require-fresh 30`** pobarva tek rdeče, če je `winter-data.json` starejši od 30 h (en zamujen dan še ni napaka, dva sta). Strani so do takrat že objavljene, s starimi podatki, označenimi z datumom.
- Pri izpadu en tek ne obnovi `data/winter-data.json`, a vseeno sestavi in objavi strani (z datumom zadnje osvežitve); `/snegofili/` ima ločen klic Open-Meteo in deluje naprej.
- Test: `tools/test_zima_gate.py` (v `parity.yml`, 7 mutacij v `mutation_check.py`). **Po deployu workerja preveri** `/health` → `dispatch` (zima je zdaj med dispatchi) in da je crnivec.si naslednje jutro osvežen pred 7:00 po naši uri.

### Dimni test in mrtve povezave (1. 10. 2026)

- **`smoke-test.yml`** (po vsaki objavi Pages + dnevno): `tools/smoke_test.py` na ŽIVI strani
  preveri ključne strani (`CORE` iz `seo_audit.py` — isti seznam kot sitemap) in crnivec.si:
  200 brez preusmeritve, `<title>`, canonical nase, JSON-LD se razčleni, stran ni prazna,
  og:image obstaja; plus `style.min.css`, `app.min.js`, `history.json`, `sitemap.xml`, `llms.txt`.
  Ob napaki issue `smoke-fail` (samo osveži opis, brez komentarja ob vsakem teku).
- **`link-check.yml`** (tedensko): `tools/check_links.py` — notranje povezave iz repozitorija
  (brez omrežja, vse strani) in zunanji URL-ji. Issue `broken-links`. Prvi tek je našel 13
  notranjih: `render_topics_html()` je povezoval teme z ≥ 2 objavama (po surovem tagu),
  `build_tag_pages()` pa jih gradi pri `TAG_MIN_POSTS` = 3 (po slugu) — zdaj oba štejeta po
  slugu z istim pragom; kartica vrste brez proste slike ne zahteva več `.jpg` (404).
- **Pregled dostopnosti in razliva vseh strani iz `CORE`** (`tools/a11y_sweep.mjs`, ročno, ni v CI; 19. 11. 2026): 360 px, svetla in temna shema, razliv + axe-core (serious/critical). Prvi tek: 128 strani, **0 razlivov**, 9 skupin napak axe, vse popravljene v generatorjih: kontrast povezav v odstavkih brez lastnega sloga (`/o-postaji.html`, povezava na naslovnici), pilule vodostaja (`.vod-pill`: besedilo je zmešano z belo, ne čista barva ravni), gumb »Vklopi opozorilo« (`#2368c8`, bel napis 5,4:1), majhna števila v toplotni tabeli točnosti (`var(--text)`), `aria-label` na `<b>` brez vloge (zdaj `role="img"`), drsne regije brez fokusa (`tabindex="0" role="region" aria-label`: `.gp-scroll`, `.sg-scroll`, `.pr-tbl`), `role="tablist"` brez `tab` (sinoptika je `group`), `role="separator"` z gumbom (`.section-fold`), `role="img"` brez imena (lata vodostaja). **Pravila:** drsna škatla (`overflow:auto`) mora imeti `tabindex="0"`, vlogo in ime; `aria-label` na elementu brez vloge ni dovoljen; besedilo v barvi ravni/serije na 16 % podlagi običajno ne doseže 4,5:1: zmešaj z belo ali uporabi barvo besedila in barvo prenesi na rob/piko. Zgrajene strani (vodostaj, sinoptika, snegofili, vreme za …) dobijo popravke ob naslednjem teku svojega workflowa; po mergu ga poženi ročno. Axe: `npm i axe-core` kjerkoli, `AXE=…/axe.min.js`.
- **Vsak klic workerja iz Pythona mora poslati User-Agent.** Cloudflare privzeti
  `Python-urllib/3.x` zavrne s **403** (tudi `/health`, `/push/send`, `/arso-rr24h`,
  `/strele-zgodovina.json`). 1. 10. 2026 je to tiho kvarilo jutranji povzetek (403 je
  izgledal kot napačno geslo), branje jutranjega posnetka padavin, preverjanje nevihtne
  karte in branje `/health` — vsi so ob napaki le padli nazaj. Konstanta `WORKER_UA` v
  skriptah; `tools/test_worker_ua.py` (v `parity.yml`) zavrne nov klic brez nje.

### `git add … || true` požre napako, ko pot ne obstaja (19. 11. 2026)

V `seo-smart-routine.yml` je pot `data/sneg-porocila-dnevno.csv` (datoteka nastane šele ob prvih poročilih) prekinila CELOTEN `git add` (»pathspec did not match«), `|| true` je napako požrl in korak je izpisal »Ni sprememb.«: od 18. 11. se dnevni tek ni commital niti hub strani, `novosti.json`, `sitemap-seo.xml` ne ugibalnikov. Zelen tek je zavajal (glej razdelek »Zelena kljukica …«). Zdaj se vsaka pot doda posebej (`if [ -e "$p" ]`). **Nov `git add` s potjo, ki ob prvem teku morda še ne obstaja, naj ima isto obliko.**

### Zdravje Cloudflare cron opravil (`/health`, 1. 10. 2026)

Vsako opravilo v `scheduled()` teče prek `_cronBeat()`, ki zapiše KV `cron:health:<ime>`
`{ts, ok, err, ms}` (zapis le ob spremembi ali vsakih 15 min). `GET /health` jih vrne,
`check_freshness.py` (`worker_health()`) pa v `freshness-watch.yml` odpre issue, ko
opravilo zastara (`CRON_JOBS`: 20 min za petminutna, 30 h za dnevna) ali javi napako.
Opravilo, ki ob napaki samo vrne, mora vrniti `{ok:false, reason}` (ali `false`) — prazen
`catch (_) {}` je ravno to, kar je skrilo manjkajoči `GH_DISPATCH_TOKEN`. Nov cron =
vnos v `CRON_JOBS` + `_cronBeat` v `scheduled()`. Prikazano: `dispatch` javi »manjka
GH_DISPATCH_TOKEN«, kadar žeton ni nastavljen (zdaj je).

### Vrstni red workflowov ni zagotovljen — datoteko drugega workflowa preberi po datumu (1. 10. 2026)

Komentarji tipa »ob 05:00, po forecast-verify (01:35)« so bili zapisani za čas, ko je
cron zamujal minute. Zdaj vsak workflow zamuja 5–7 ur po svoje, zato **potrošnik ne sme
predpostaviti, da je datoteka producenta že današnja**. Revizija je našla štiri tihe
napake in jih popravila (`tools/test_stale_inputs.py` zaklene vse):

1. **Gasilska stran** `/meteogasilec/vreme-intervencije/` je en mesec (od 31. 8.) kot
   »Nacionalni nevihtni potencial **danes**« kazala EKSTREMNO z avgusta — `load_storm_map()`
   ni preverjal datuma. Zdaj blok pove, da današnja karta še ni izdana.
2. **Jutranji povzetek** je `lead == 1` imenoval »Danes«, a lead je glede na dan nastanka
   datoteke (jutri). Zdaj bere zamrznjeno napoved za današnji **datum** iz
   `.forecast_pending.json` (ali dan z današnjim datumom v `napoved-modela.json`), brez nje
   ne pošlje nič. **Workflow vsak dan pade (rdeč), ker secret `SUBSCRIBE_SECRET` ni
   nastavljen** — ko ga nastaviš, bodo naročniki dobili pravilne številke.
3. **Dnevni članek** (`fetch_mtr_forecast`) in 4. **kartica zgodbe** (`load_mtr_forecast`)
   sta isto jemala za »jutri«, ko je bila datoteka včerajšnja. Zdaj izbereta dan z jutrišnjim
   datumom.

Pravilo: **dan iz `napoved-modela.json` vedno izberi po `date`, nikoli po `lead`.** Stvari, ki
so že varne: `verify_forecasts.py` (neizmerjene dni drži v čakalni vrsti do 5 dni, napoved
modela sprejme samo z današnjim `generated_at`), `update-history` (trije termini + gate),
zgodba (`load_gobe_index`/`load_igra_level` zahtevata današnji datum), `inject_forecast.py`
in `generate_seo_pages.py` (MTR vrstice po datumu).

