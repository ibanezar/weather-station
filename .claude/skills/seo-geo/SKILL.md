---
name: seo-geo
description: SEO/GEO: smart rutina (hub strani, /novosti/), slovar pojmov, sezonski vodič, GEO audit, /podatki/ + Zenodo, izgled /tocnost-napovedi/, GSC/GA4 prenova, vreme savinjska. Uporabi pri seo_audit, geo_audit, seo_smart_routine, sitemapu, llms.txt, GSC.
---

# seo-geo

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## SEO smart routina — hub strani in vremenski dogodki

`tools/seo_smart_routine.py` teče dnevno ob 01:45 UTC
(`.github/workflows/seo-smart-routine.yml`, po `update-history.yml`, pred
`generate-seo-pages.yml`) in vzdržuje dve stvari, ki ju drugi generatorji ne
pokrivajo:

- **Klimatološke hub strani** — `/klima/`, `/padavine/`, `/temperatura/`,
  `/teden/` — mesečne norme, letne vsote, rekordi, samodejni FAQ, izračunani
  iz celotne `history.json`. Osvežujejo se ob vsakem teku (`force=True`).
- **Vremenski dogodki** (`/novosti/<slug>/` + indeks `/novosti/`) —
  `detect_events()`/`detect_heat_waves()`/`detect_droughts()` v zadnjih 30
  (oz. 30 za valove/sušo) dneh zaznajo nove absolutne rekorde, rekorde za
  koledarski dan, sezonska prva, toplotne valove in sušna obdobja. Vsak
  dogodek dobi svojo stran (ustvari se enkrat, potem ostane nespremenjena) in
  vnos v **`novosti.json`** — to je edini vir resnice za to, kateri dogodki
  sploh obstajajo; ko dogodek pade iz 30-dnevnega okna zaznave, ga skript ne
  najde več sam, zato mora priti iz shranjenega kataloga.

Svoj **`sitemap-seo.xml`** (ne `sitemap.xml`) — isti vzorec kot
`sitemap-weather.xml` za arhiv vremena; oba sta v `robots.txt` in v
`SITEMAPS` v `tools/seo_audit.py`. `generate_monthly_post.py` `wire_all()`
te strani zato izpusti iz svojega prepisa sitemap.xml — ne podvajaj vpisov
med sitemapi. Po teku pošlje IndexNow za vse spremenjene URL-je
(`--skip-indexnow` za ročni preizkus).

**Prva snežna odeja sezone** (`detect_first_snow()`, `/novosti/prvi-sneg-<leto>/`, 14. 11. 2026): postaja IREICA1 snega ne meri, zato je vir višina odeje
**ARSO za Gornji Grad** (`GORNJ-GRA_`, arhivski ID 1748, 428 m, 9 km od Rečice), prag 1 cm, sezona od 1. oktobra. Dva vira, ki se ne zlivata: dnevni arhiv
(`data/arso-sneg-postaje/daily-1748.json`, zaostaja ~9 dni) in naši odčitki (`data/arso-snow-live.csv`, od 9. 11. 2026). **Med njima je lahko luknja** (arhiv do 31. 10., odčitki od 9. 11.):
takrat dogodek nosi `gap`, stran jo izpiše z datumi in pravi »prva v podatkih, ki jih imamo«; brez `last_value_date` v `osvezeno.json` pokritosti ne poznamo in dogodka ni.
Datum je **lokalni** (23.30 UTC je že naslednji dan). Višina odeje ni količina novega snega; stran to pove in navede vir ARSO (14. člen ZDMHS). **Nov tip dogodka v `/novosti/`** mora
paziti na hero (`hero_where`), vir (`source_para`) in enoto v indeksu, sicer mu stran pripiše meritev IREICA1. Na FB/IG ne gre. Preizkus na pravem snegu še ni bil mogoč
(do 14. 11. so vse vrednosti 0): po prvem snegu preveri `/novosti/prvi-sneg-2026/`. Test: `tools/test_first_snow.py` (v `parity.yml`).

**`novosti.json` je v korenu repozitorija, ne v mapi `novosti/`** — v
`git add` koraku delavnega toka ju je treba navesti ločeno
(`novosti/ novosti.json`). 19.–20. 8. 2026 je koraku manjkal `novosti.json`,
zato se je katalog lokalno pravilno posodabljal, a nikoli commital: strani
so nastajale in ostajale žive, ko pa je dogodek padel iz 30-dnevnega okna
zaznave, je tiho izginil iz `/novosti/` in iz `sitemap-seo.xml`, ker ga v
(stalno starem) katalogu ni bilo. Popravljeno; 3 tako osirotele strani so
bile ročno povrnjene v katalog. Če spreminjaš, kaj skript zapiše na disk, se
prepričaj, da isto pot pokriva tudi `git add`.

## Vremenski pojmi: vsebina živi na `/slovar/` (27. 10. 2026)

Šest kratkih razlag (inverzija, kumulonimbus, vetrna roža, hladna fronta, barometer, albedo) je bilo 22. 10. objavljenih kot
samostojne `/pojmi/` strani. GSC (izvoz 27. 10.) je pokazal **kanibalizacijo**: za »hladna fronta« (712 prikazov, poz. 9,3)
rangira starejša `/slovar/hladna-fronta/` (736 prikazov), naša `/pojmi/` stran je imela 5 prikazov na poz. 23; enako albedo,
barometer, kumulonimbus. Zato so vsebina in številke s postaje preseljene na slovarske strani, `/pojmi/*` pa so preusmeritve.

- `tools/generate_pojmi_pages.py` je zdaj samo **vir vsebine** (`pages()`, `slovar_extras()`); `gen_slovar_pages()` v
  `generate_seo_pages.py` iz nje doda odsek »Na kratko«, razlago, »Kaj kaže postaja«, vidni FAQ in povezave ter prevzame naslov in
  opis (naslov ≤ 60 znakov). Pojem z `slovar_extras` ne dobi še generičnega bloka `station_facts` (bi bil podvojen).
  Preslikava slugov: `SLOVAR_SLUG` (inverzija → `temperaturna-inverzija`); povezave `/pojmi/…` v besedilu se preslikajo.
- `/pojmi/*` so `redirect_stub()` (noindex + canonical + takojšnja preusmeritev, kot stare ARSO objave); zapiše jih
  `python3 tools/generate_pojmi_pages.py`, v nobenem workflowu ni več. Niso v `CORE` in ne v sitemapu. Pravi 301 bi dala
  Redirect Rule v coni meteorec.si (ročno).
- **Daljše razlage (22. 12. 2026): `tools/slovar_razlage.py`** (ciklon, anticiklon, kondenzacija, konvekcija, megla; po prikazih v GSC najmočnejše tanke strani). Pojem brez stare `/pojmi/` strani gre **sem**, ne v `pages()`,
  ker `pages()` zapiše tudi preusmeritev `/pojmi/<slug>/`. Naslednji kandidati po GSC: intenziteta padavin, Beaufortova lestvica, sunek vetra, burja. Zračni tlak namerno ni razširjen (pokriva ga barometer).
- **Novi pojem = vnos v `pages()`** in obstoječa slovarska stran (slug mora obstajati v `GLOSSARY_TERMS`). Ne ustvarjaj
  samostojne strani za pojem, ki ga slovar že ima.
- Številke so kazalniki, ne dokazi (razpon temperature ob visokem tlaku, delež dni z dežjem po padcu tlaka ≥ 5 hPa, največji
  padec povprečne temperature); če dejstvo nima dovolj dni (< 30), se razdelek izpusti. Test: `tools/test_pojmi.py` (v `parity.yml`).

## Sezonski vodič (`/sezona/`) in povzetek meseca (1. 10. 2026)

- **`/sezona/`** (`tools/generate_sezona_page.py`, dnevno v `seo-smart-routine.yml`) —
  »Ta čas v dolini«: klimatologija letnega časa s postaje (prva jesenska / zadnja
  spomladanska zmrzal — mediana, najzgodneje, najpozneje; vroči dnevi poleti; dnevi z
  zmrzaljo pozimi), letošnje stanje, današnji gobarski indeks in najnižja napoved MTR
  (oboje **po datumu**, ne po vrstnem redu workflowov) ter povezave na strani, ki so ta
  čas pomembne (`LINKS`). Leto brez meritve na začetku obdobja ne šteje (sicer bi bila
  »prva zmrzal« le prva izmerjena); pod tremi leti ni klimatologije.
- **Mesečne strani arhiva** (`/vreme/YYYY/MM/`) imajo odstavek »na kratko« in FAQ
  (`month_summary()` v `generate_seo_pages.py`, FAQ shema in vidno besedilo iz istega
  seznama). Uvrstitev je samo med enakimi meseci z ≥ 25 dnevi meritev (`RANK_MIN_DAYS`),
  vsaj tri leta; tekoči mesec se ne uvršča. Strani istega koledarskega meseca kot tekoči
  se prepišejo ob vsakem teku, ker se jim uvrstitev spremeni.
- Oboje preverja `tools/test_sezona.py` (v `parity.yml`).
- **Letni pregled »Vremensko leto v številkah«** (`tools/generate_year_review_post.py`,
  `year-review.yml`, 1. oktobra): vremensko leto 1. 10.–30. 9. (cela zima v enem kosu),
  predloga s pravimi številkami + en prehod `call_lektor`, isti vzorec in isti HTML
  (`generate_forecast_test_post.build_html` s parametri) kot mesečni test napovedi.
  Pragovi dni in norme so uvoženi iz `generate_seo_pages`/`seo_smart_routine`. Objavljen
  članek se ne prepiše (`--force`). Na FB/IG **ne gre samodejno** (nova vrsta vsebine) —
  po pregledu ga pošlji s `social-repost.yml`.

## Izgled `/tocnost-napovedi/` (4. 11. 2026)

Stran je bila zid besedila s petimi črtami čez 30 dni in tabelami, ki so na telefonu uhajale čez rob. Zdaj je vse **strežniško izrisano** (HTML/CSS + inline SVG, brez JS; `forecast_verification.json` ne
nalaga več brskalnik): lestvica po napaki (Tmax/Tmin), včerajšnji dan na temperaturni osi (meritev = bela črta, napoved = pika), stalna pristranskost (napaka s predznakom), drseče 7-dnevno povprečje, MTR proti
Open-Meteo po vodilnem času (stolpci) ter toplotni tabeli (meseci, zadnji dnevi). `answer_block()` ostaja nespremenjen (test `test_tocnost_answer.py`, GEO).

- **Barve virov so preverjene z `validate_palette.js` (dark, podlaga #0a0f1c) in veljajo za vso stran**: ARSO `#c98500`, Open-Meteo `#3987e5`, AIFS `#d55181`, WN2 `#9085e9`, MTR `#199e70` (`SRC_DEFS`, CSS `--s-<ključ>`).
  Prejšnja paleta je padla (AIFS `#a78bfa` ob Open-Meteo `#60a5fa`: ΔE 0,3 pri barvni slepoti). **Vrstni red je del preverjanja** (sosednji pari); nov vir = nov vnos na koncu in nov zagon validatorja. Barva pripada viru, besedilo je vedno v barvi besedila.
- Primerja se samo na dnevih, ko so napovedovali VSI viri (`_common_days()`); vrstica »Skupaj« v mesečni tabeli tega ne zagotavlja in je tako označena.
- Nov graf na tej strani: strežniški izris + `aria-label` s številkami; legenda in oznake ob koncu črt, ne samo barva.

## Podatki kot citirljiv nabor (`/podatki/`, Zenodo, 5. 11. 2026)

Cilj (GEO, `docs/geo-plan-2026-10.md`: 14 % omemb, zmagamo tam, kjer je podatek samo naš): desetletni niz postaje naj bo **citirljiv vir**, ne samo JSON na strani.

- `tools/export_dataset.py` → `podatki/ireica1-dnevni-podatki.csv` (v `update-history.yml`, isti commit kot `history.json`): **samo zunanje meritve**, dnevi z `src == "era5"` (reanaliza, ne meritev postaje) so izpuščeni, prazno polje je prazno (ne 0), enote v imenih stolpcev. Stran `/podatki/` šteje dni po istem pravilu (prej je v »2541 dni meritev« tiho štela tudi 5 dni reanalize).
- Shema `#dataset` (`archive_dataset_schema()`): `distribution` je zdaj **seznam JSON + CSV** (ključ je bil v slovarju dvakrat, drugi je prepisal prvega); `identifier`/`sameAs` dobita DOI, **šele ko obstaja** (`data/dataset-metadata.json` → `doi`). DOI se ne izmišlja nikjer; `/podatki/` ima razdelek »Kako citirati« (brez DOI: URL + datum dostopa). `CITATION.cff` v korenu repozitorija.
- **`tools/zenodo_publish.py` je ROČNO orodje; nabor je objavljen (DOI `10.5281/zenodo.23979571`, DOI vseh različic `…570`, različica 2026-11-04, v `data/dataset-metadata.json`)** (potrebuje `ZENODO_TOKEN`; zapisa z DOI ni mogoče umakniti). `/podatki/` ima od 14. 11. 2026 blok »Na kratko« (izračunan, z DOI) in FAQPage. Privzeto naredi samo OSNUTEK na Zenodo (pregled na spletu), objava šele z `--publish`, preizkus z `--sandbox`; nova različica z `--new-version ID` (DOI koncepta ostane). Po objavi skript zapiše `doi` v `data/dataset-metadata.json`; nato `python3 tools/generate_podatki_page.py` in `doi:` v `CITATION.cff`. Zapis je **posnetek na datum izdaje** (različica = zadnji dan v CSV); ponovno objavi občasno (npr. ob koncu leta), ne dnevno.
- Postaja je amaterska (Ecowitt, brez uradne kalibracije in presoje lokacije; domneva o senci senzorja, glej »Sonce v dolini«): to piše na strani in v opisu zapisa, ne olepšuj. Test: `tools/test_dataset_export.py` (v `parity.yml`: izvoz, lažen Zenodo odjemalec, shema).

## GEO — citiranost pri AI asistentih

`tools/geo_audit.py` preverja tisto, kar `seo_audit.py` ne: veljavnost
JSON-LD, ujemanje FAQPage sheme z vidno vsebino, avtorsko entiteto,
zastarelost `dateModified` na ključnih straneh, skoraj podvojeno vsebino med
kraji v dolini in neveljavne `@id` reference. Poganjaj ga **ob vsaki novi
strani ali generatorju** — isto načelo kot obvezna lektura zgoraj: nova stran
ni končana, dokler `geo_audit.py` zanjo ne javi 0 napak. Novo strukturirano
entiteto (Person/Organization/Place `sameAs`) dodajaj v skupni register
(`PLACE_SAMEAS` v `generate_monthly_post.py`), ne kot vtipkan niz na novem
mestu — glej opombo pri registru, zakaj.

**Načrt in prvi ukrepi (27. 10. 2026, `docs/geo-plan-2026-10.md`):** izhodišče 3 omembe od 21 poskusov (14 %), delež glasu 6 %;
zmagamo tam, kjer je podatek samo naš (natančnost modelov za Rečico, termika), izgubimo na splošnih vprašanjih (ARSO, nevihtna karta, FWI).
Narejeno: `/meteogasilec/metodologija/` ima razdelek »Kako izračunam FWI« (postopek + **izračunan** primer iz `calc_one_day_fwi`, ne vtipkan)
in FAQ; `/nevihte/` ima FAQ »Kje lahko spremljam nevihtno karto Slovenije?« (brez številk preverjanja v besedilu, da ne zastarijo);
`/klima/` kaže vidno »Posodobljeno«. Panel poganjaj 3× na asistenta (odgovori variirajo) in vključi Google AI Overview ter Claude.

**Narejeno 29. 10. 2026:** `/tocnost-napovedi/` ima blok **»Na kratko«** (`answer_block()` v `generate_tocnost_page.py`): kateri vir je za Rečico
najbolj natančen pri Tmax in Tmin v zadnjih 30 dneh (samo dnevi, ko so napovedovali VSI viri), razlika označena kot nezanesljiva, če interval ±1,96 SE
parjenih napak vključuje ničlo, in stalna pristranskost povedana naglas. **Odkrito pri tem:** ARSO je pri Tmax tri mesece zapored ~4,4 °C pod meritvijo
(Ljubno, `txsyn`; brez zamika datuma), AIFS 2,1 °C, WN2 3,2 °C, Open-Meteo 1,2 °C -- postaja je verjetno topla proti vsem modelom. Zato je lestvica
tudi mera pristranskosti, ne samo kakovosti. **`llms-full.txt`** (`tools/generate_llms_full.py`, dnevno v `seo-smart-routine.yml`) je uvodno besedilo
vseh strani iz `CORE`, izrezano iz objavljenih HTML; Bing (faza 4.1), panel ×3 in Wikidata ostanejo ročno.
**Hub strani (29. 10. 2026):** `/klima/`, `/padavine/`, `/temperatura/` (`kratko_html()` v `seo_smart_routine.py`) in `/rekord/` (`gen_records_page`) imajo blok **»Na kratko«**
z vidnim »Posodobljeno«: stavek je izračunan iz istih spremenljivk kot FAQ in tabele (ista številka na isti strani), nič ni vtipkano. Test: `tools/test_hub_kratko.py`
(v `parity.yml`). Nova hub stran naj dobi isto. `tools/test_stale_inputs.py` ni več odvisen od prave `.forecast_pending.json` (je bil vzrok rdečega `parity` 29. 10.).
**Pristranskost postaje ali modelov (29. 10. 2026, `tools/ai/eval_station_bias.py` → `docs/analiza-pristranskost-postaje.md`):** senzor IREICA1 ni topel (opoldne +0,3 °C
proti Varpolju); vsi modeli imajo Tmax pod in Tmin nad meritvijo v skoraj vseh mesecih (tudi pozimi), torej ne ujamejo dnevnega razpona dna doline. ARSO je pri Tmax
−4,4 °C, a po odštetem odmiku ±1,6 °C (Open-Meteo ±1,3): to je odmik, ne šum; vzrok (`txsyn` ali kraj Ljubno) je nerazrešen. Blok »Na kratko« to pove in navede napako brez odmika.

**Sledenje omembam** (`data/geo-mentions.json`, prazen seznam do prvega
vnosa) — ročen, mesečni dnevnik, ne avtomatiziran sistem. Panel 17 vprašanj
(informativna, primerjalna, priporočilo, how-to — ne le ključne besede) in
natančna shema vnosa (asistent, `prompt_id`, `mentioned`,
`competitors_mentioned`) sta v `docs/geo-prompt-panel.md` — vsak mesec
rotiraj 6–8 vprašanj iz panela med ChatGPT, Perplexity in Google AI
Overview. Pomočnik `tools/geo_mentions.py` (`plan` / `add` / `report`) bere
id-je iz tabele v `docs/geo-prompt-panel.md` (en vir), preveri vnos in izračuna delež glasu. Brez tega ni mogoče vedeti, ali GEO delo sploh kaj spremeni, in
brez `competitors_mentioned` ni mogoče govoriti o deležu glasu, samo o
"omenjen/ni omenjen".

**Vsebina brez `dateModified`** (preverjanje 8, 1. 10. 2026): `geo_audit.py` iz git zgodovine
najde stran, katere vidno besedilo se je spremenilo za ≥ 200 znakov (`MIN_CHANGED_CHARS`),
`dateModified` pa ostal starejši. Samodejni bloki (`<!-- x:start … x:end -->`, sorodni,
teme, podatki) se ne štejejo. Prvi tek: 0 opozoril (trije ročni popravki z dodano povezavo
so pod mejo). Ročno popravljen članek gre skozi lekturo, ta pa `dateModified` osveži sama
(`touch_existing()`). V plitvem klonu (CI) je preverjanje tiho.

**Search Console** — repozitorij nima dostopa do GSC. Izvoz »Učinkovitost → Izvozi« (ZIP)
predela `tools/gsc_opportunities.py IZVOZ.zip --out docs/gsc-YYYY-MM.md`: poizvedbe na
pragu (položaj 4–20, razvrščene po dodatnih klikih), nizek CTR na prvi strani (popravi
naslov) in poizvedbe brez ustrezne strani. Stolpci se berejo po vrstnem redu, ker so
glave v jeziku vmesnika.

## Poizvedba »vreme savinjska« (4. 11. 2026)

Cilj je rang za »vreme savinjska«, a **ločene strani nismo naredili**: `/vreme-zgornja-savinjska-dolina/` že obstaja in druga stran z isto namero bi se kanibalizirala (isti vzorec kot `/pojmi/`, glej zgoraj).
Stran je zato okrepljena: naslov »Vreme Savinjska: Zgornja Savinjska dolina, danes in 7 dni«, meritev v živo (`WX-STATIC`, atributa `data-loc`/`data-where` kot pri krajevnih straneh), napoved po urah in za 7 dni (`WX-FCH`/`WX-FC7`, Open-Meteo za postajne koordinate, **brez MTR stolpca**, drug naslov kot na `/vreme-recica-ob-savinji/`)
in razdelek »katera Savinjska je mišljena?«. **Pokrivamo samo zgornji del doline**; za Žalec, Celje, Velenje stran napoti na ARSO in ne trdi, da postaja velja tam. Pot strani je v `PATHS` v `prerender-current.yml`.
**Podatkov o poizvedbi ni**: izvoza GSC (`docs/gsc-2026-10*.md`) ne vsebujeta niti prikazov niti položaja za ta izraz; učinek preveri v GSC čez 2–3 tedne in šele nato odloči o nadaljnjih korakih (npr. povezave z naslovnice, članek).

## Prenova strani z organskim prometom po GSC + GA4 (14. 11. 2026)

Izvozi (Search Console 6 mesecev, Looker Studio strani × poizvedbe, GA4) so v `docs/gsc-ga4-2026-11-14.md` (analiza), `docs/seo-strani-za-prenovo-2026-11-14.md` (seznam strani po skupinah A–G) in `docs/gsc-strani-x-poizvedbe-2026-11-14.csv`. **Ugotovitve, ki veljajo naprej:**
- ~80 % klikov je znamka (»meteorec«); brez nje ~1,1 % CTR. Poizvedbe »vreme X« imajo tudi na poz. 6–9 CTR 0,1–0,3 %: pričakuj desetine klikov, ne stotine. `/baza-vrst/strupene/` (CTR 5,6 %) je najmočnejša stran: **ne spreminjaj je** (v `build_baza_vrst_pages()` je izvzeta).
- **Kanibalizacija**: dve strani z istim namenom si delita položaj (naslovnica proti `/vreme-recica-ob-savinji/`, `/zima/meja-snezenja/` proti `/zima/snezna-karta/`, `/biovreme/` proti `/slovar/biovreme/`). Naslovnica ima naslov »Meteorec: lastna vremenska postaja IREICA1, vreme v živo« (poskus; merilo je GSC okoli 12. 12. 2026: če se naslovnica ne umakne ali padejo znamčni kliki, vrni staro obliko »Vreme Rečica ob Savinji v živo — postaja IREICA1«). Nova stran z istim namenom kot obstoječa = najprej razmejitev, ne nova stran.
- **Vsi bloki »Na kratko« so izračunani** (nič vtipkanega) in imajo test: krajevne strani (`monthly_climate()`, `town_climate_blocks()`, `recent_days_block()`, `day_normal()` v `generate_seo_pages.py`; `test_town_pages.py`), `/zima/meja-snezenja/` (`snow_line_kratko()`; `test_winter_scenario.py`), baza vrst (`baza_kratko()` v `generate_gobe_page.py`; `test_baza_kratko.py`), `/podatki/` (z DOI), slovar (`related_terms_html()`, naslovi »Kaj je X?«; `test_pojmi.py`).
- **Krajevne strani**: Rečica ima »Na kratko«, graf zadnjih 14 izmerjenih dni proti običajnemu za ta čas (±7 dni, prejšnja leta, samo meritve) in grafa po mesecih; šest krajev ima »Na kratko« in grafa po mesecih (temperatura z višinskim popravkom, padavine so izmerjene na Rečici in so tako označene); Menina in trije kampi imajo živo meritev (`data-loc`, injektor jih najde sam). **Logarska dolina ima napoved (Open-Meteo za koordinate doline), meritve NI** (postaja je ~30 km stran); Logarska mora biti v `git add` v `generate-seo-pages.yml`, v `PATHS` v `prerender-current.yml` in v `TOWNS` v `inject_forecast.py`.
- **Ne commitaj lokalno generiranih strani z vbrizganimi bloki** (krajevne strani, `/zima/*`): generator jih prepiše z rezervnim besedilom, urni injektorji jih šele nato napolnijo. Commitaj samo generator, strani zgradi delovni tok (po mergu ga poženi ročno). Po `generate-seo-pages.yml` krajevne strani nekaj časa nimajo tabel napovedi, dokler jih `prerender-current.yml` ne napolni.
- **`indexnow-bot.yml`** (nov): po uspešnem teku »Generate SEO pages«, »Zima«, »Gobarska napoved« in »Biovreme« javi iskalnikom HTML strani, spremenjene v zadnjih 6 urah (največ 300; brez `/i/`, `/pojmi/`, skritih strani). `indexnow.yml` pokrije samo korenske `*.html`, ker imajo commiti botov `[skip ci]`. Iz peskovnika IndexNow ni dosegljiv (proxy 403).
- **Znana težava (14. 11. 2026)**: `zima-forecast.yml` je padel v koraku igre Črnivec (`test_crnivec_igra.mjs`: »današnji nivo je prevozen — jarki 3«), test pa teče PRED commitom, zato se je zaradi igre ustavil commit vseh zimskih strani. **Popravljeno 14. 11. 2026 (vzrok je bil robot v testu, ne igra):** robot je zaviranje načrtoval z oprijemom zaplate pod seboj (suho, μ 1,0), čeprav je zaviral šele na ledu pred prvo serpentino (μ 0,17), in je vanjo pripeljal z 8 m/s namesto 4,4 m/s. Zdaj je za zaviranje merodajen najslabši oprijem na poti do ovinka. Preverjeno na današnjem nivoju (60 % ledu po vsej cesti) in 240 razporedih zaplat (delež ledu 0,3–1,0, 60 datumov): 0 padcev. Po mergu ročno poženi `zima-forecast.yml`, da zimske strani dobijo nove naslove in bloke »Na kratko«.
- **`/biovreme/` (22. 12. 2026)**: danes, jutri in pojutrišnjem za 8 krajev (`PLACES`), vse ocene računa `assess()` po koledarskem dnevu; meje so naše, ne ARSO. Izpad kakovosti zraka strani ne podre. `/slovar/biovreme/` ostane razlaga pojma. Test: `tools/test_biovreme.py`.
- **Zima 2026/27 (22. 12. 2026)**: `tools/generate_zima_doslej.py` (dnevno v `seo-smart-routine.yml`) v članku o zimi osveži blok `zima-doslej`: isti dnevi od 1. 12. proti prejšnjim zimam, samo meritve postaje. Podatek NOAA o El Niñu je ročen (nov izid okrog 10. v mesecu). Test: `test_zima_doslej.py`.
- **Okrešelj (`WX-OKR`)** je blok na `/vreme-logarska-dolina/`, ne svoja stran: Open-Meteo z `elevation=1378`, polni ga `inject_forecast.py`.
- **Ni narejeno**: skupini D in E iz seznama (orodne strani, »vreme za …«) čakata na podatke o povpraševanju (GSC čez nekaj tednov ali Ahrefs); krajevne strani nimajo žive struge po vzoru Vodostaja (graf izmerjenih 24 ur imata od 21. 12. 2026 Rečica in Mozirje); vodostaj po prenovi (13. 11.) izmeri GSC okoli 12. 12.

## Rečica in Mozirje: zadnjih 24 ur in primerjava krajev (21. 12. 2026)

`tools/town_blocks.py` gradi dva bloka, ki sta **namenoma samo na `/vreme-recica-ob-savinji/` in `/vreme-mozirje/`** (`"blocks": True` v `NEARBY_TOWNS`): enaka tabela na vseh krajevnih straneh bi bila podvojena vsebina, meritev iz Rečice pa je za Solčavo ali Luče premalo povedna.
- **`WX-24H` (izmerjeno)** polni `inject_current_weather.py --live` iz urnih meritev WU, ki jih že prenese. Dež je razlika kumulative od polnoči; luknja čez polnoč = vsote ni (ne prenizka številka). Pod 20 urami ali pri meritvi, starejši od 3 h, pokaže rezervno besedilo.
- **`WX-CMP` (napoved)** polni `inject_forecast.py` iz že prenesenih napovedi, brez novih klicev. Višine krajev (`CMP_ELEV`) so podvojitev `NEARBY_TOWNS`; ujemanje preverja `test_town_pages.py`.
- **`WX-SUM` (napoved v stavkih, 22. 12. 2026)** je na ostalih krajevnih straneh (Nazarje, Ljubno, Gornji Grad, Luče, Solčava, Kamp Menina, Logarska dolina): danes, nocoj, jutri in naslednji dnevi za koordinate kraja, zato je besedilo na vsaki strani drugačno. Polni ga `inject_forecast.py` brez novih klicev; kraj s predlogom je v atributu `data-kraj` bloka (piše ga generator). Logarska ima modelsko napoved, meritev tam ni.
- Stran brez markerjev se tiho izpusti. Po spremembi generatorja zadošča `generate-seo-pages.yml` (sam požene oba injektorja).

## Napake 404 v Search Console (22. 12. 2026)

Pregled vseh 70 naslovov iz GSC; **števila ne poskušaj spraviti na nič**, večina je neškodljiva:

- 24 naslovov člankov, odrezanih pri vezaju (`/blog/gobe-pod-`): v repozitoriju jih ni, nastanejo zunaj strani. `404.html` prek `blog.json` odpre edini ustrezni članek ali ponudi več zadetkov (za obiskovalce; Google naslov še vedno vidi kot 404).
- 34 naslovov API-ja in delov kode (`/premium/…`, `/push/…`, `/100</div>`): Google jih izlušči iz JavaScripta. Ne preusmerjaj in ne blokiraj.
- `/trend/`, `/koledar/`, `/baza-vrst/` so preusmeritve na `/gobarska-napoved/…` (ročne datoteke). Strani tem (`/blog/tema/…`) večinoma že obstajajo.
- Test: `tools/test_404.py` (v `parity.yml`).

## Hub strani, rekordi in trendi v novem okviru (29. 12. 2026)

- `/trendi/` ima zdaj generator: `tools/generate_trendi_page.py` (dnevno v `seo-smart-routine.yml`) in ročno pisan `trendi/trendi.js`; po spremembi skripte poženi generator (`?v=`).
- **`windspeedHigh` je do maja 2026 nosil sunek, od takrat hitrost.** Za niz skozi leta vzemi `windgustHigh`, šele ob manjkajočem `windspeedHigh`; sicer se pokaže padec vetra, ki ga ni bilo.
- `/teden/`, `/klima/`, `/padavine/`, `/temperatura/` se osvežijo vsak dan (na strani je prej pisalo »vsak ponedeljek«).
