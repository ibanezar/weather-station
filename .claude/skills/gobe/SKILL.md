---
name: gobe
description: Gobarska napoved, model gob (gobe_model.py, species_rules.yaml), baza vrst, kalkulator valov, opažanja, gobji alarm, detektiv, MeteoGobar. Uporabi pri vsem pod gobarska-napoved/, generate_gobe_*, import_species_db.
---

# gobe

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Kalkulator rasti po dežju (`/gobarska-napoved/valovi/`, 9. 10. 2026)

`valovi_widget_html()` v `tools/generate_gobe_page.py`. Do 3 deževni dogodki (datum + mm), privzeto
zadnji dnevi z ≥ 10 mm na IREICA1.

- **Zamiki in pragovi se berejo iz `species_rules.yaml`** (`_valovi_groups()`), vsaka vrsta ima svoje okno
  (lisička 4–14 d); skupina pokaže unijo oken svojih vrst. Prikazane vrste so ročno izbrane (`VALOVI_GROUPS`).
- **Ujemanje dežja** (odstotek ob vrsti) je `rainFit()`: ista logika kot `gobe_model` — sprožilni dež v zamiku
  (prag `rain_7d_min` × dolžina okna / 7) in zaloga vode 14 dni pred njim (`rain_14d_min`), utež
  `rain_trigger`/`rain_base`. **Temperatura, vlaga tal, teren in geologija NISO všteti** — stran to pove.
  Usklajenost JS ↔ Python preverja `test_parity.valovi_dez`. Če spremeniš formulo v `gobe_model`, spremeni JS.
- Dež po današnjem dnevu je 0 (brez scenarijev). Postajni dež (`STATION`, 75 dni) vnese zalogo vode; kljukica
  ga izklopi (drug kraj). Vneseni dogodek ima prednost pred postajo za isti datum.
- Okno vala je odvisno od časa dogodka, ocena dežja pa je ločena: dež, ki ne doseže praga, okna ne zapre.
- **Rezultat najprej za odločitev** (14. 10. 2026, po pregledu bralca): glavni stavek pove stanje »danes (datum)«, vsaka skupina ima velik datumski razpon (»12.–18. oktobra«), stanje (pred oknom / v oknu / za oknom) in pri več dogodkih vrstico za vsak dež z oknom, ki ga je sprožil. Drugi dež v oknu prvega se prišteje k sprožilnemu dežju (`rainFit` bere vse dogodke), zato stran pri prekrivanju oken to pove. Pogled `analyze()` je skupen za prikaz in za **primerjavo scenarijev** (»Shrani kot scenarij A« ↔ trenutni B: okno, stanje, ujemanje). Izraz je dosledno »ujemanje padavinskih pravil«; »zaloga vode« se ne uporablja, ker kalkulator ne pozna vlage tal (predhodne padavine). **Zgodovine valov in opažanj na isti časovnici še ni** (potrebuje tudi podatke o neuspešnih iskanjih).
- **Napoved dežja in temperatura v oknu** (14. 10. 2026): brskalnik ob nalaganju enkrat pokliče Open-Meteo za Rečico (`parseOM()`, predpomnilnik 1 h v `localStorage`; ne prek workerja, en klic na obisk). Napoved dežja za naslednjih 7 dni (kljukica `gvalFc`, privzeto vklopljena, `f=0` v povezavi) gre v `get(k)` za dneve po današnjem; napovedan izdaten dan (≥ `VALOVI_RAIN_MM`, največ 2) postane dogodek z oznako **napoved** (`fc:true`) in svoje okno. Ob nedosegljivem viru stran to pove in računa kot prej. **Temperatura je ločena od ujemanja dežja in ne vpliva na odstotek**: za dneve okna se prikaže talna (povprečje 6 in 18 cm; lesne vrste zračna na 2 m) temperatura iz Open-Meteo, ista spremenljivka in isto dnevno povprečje kot `gobe_model.build_series`, in koliko dni ustreza krivulji vrste (`trapezoid()`/`curveOf()` ↔ `gobe_model.trapezoid`/`eval_species`, `test_parity.valovi_temperatura`). Za pretekle dni je to modelski podatek Open-Meteo, ne meritev postaje (talne temperature postaja ne meri). **Vlaga v oknu** (vlaga tal 3–9 cm, zračna vlaga z dvigom ob rosišču; `ramp()`/`airHumFit()` ↔ `gobe_model.ramp`/`eval_species`, `test_parity.valovi_vlaga`, pragovi iz `species_rules.yaml`) je prikazana ločeno in prav tako ne vpliva na odstotek; vlaga tal je modelska vrednost za mrežno celico, ne meritev v gozdu (stran to pove). Predpomnilnik `wx-valovi-om-v2`.
- **Mobile-first vrstni red** (14. 10. 2026, po UX predlogu): kratek uvod → 1 Vnesi padavine (vsak dogodek je kartica z oznakama »Datum dežja« / »Količina (mm)«, polja in gumbi ≥ 48 px, pisava 16 px proti povečavi v iOS) → 2 Prilagodi izračun → gumb »Izračunaj gobje valove« → 3 Rezultat (tri kartice: ime, velik datumski razpon, status z besedilom in ikono, ujemanje pravil je sekundarno v zloženem delu) → zložljivi razdelki (časovnica, kako deluje model, zakaj je rezultat takšen, omejitve, primerjava). Izračun je takojšen in teče sproti; gumb samo premakne pogled na rezultat. Časovnica je na telefonu privzeto zaprta. Opozorilo, da odstotek ni verjetnost najdbe, ostane vidno ob rezultatu. Podoba je temno zelena (ravne kartice, brez gradientov); barve skupin (turkizna/jantarna/vijolična) so podatkovne in ostanejo.
- **Aplikacijski videz (14. 10. 2026, po pripombi bralca, da obrazec »ni ničemur podoben«)**: temno zelena premium podoba, ravni elementi kot v pravi mobilni aplikaciji. Datum dežja izbereš s čipi (Danes/Včeraj/Pred 2 d …) ali z datumskim poljem, količino s stepperjem ±5 mm in prednastavitvami (10/20/35/50 mm); skupina in teren sta čipa (skriti `select` ostaneta nosilca vrednosti, ker ju bere vsa logika — **ID-ji elementov se ne spreminjajo**); kljukici sta stikali; rezultat je hero kartica s stavkom in kartice skupin z barvnim sijem, napredkom okna (`windowBar()`) in ploščicami temperatura/vlaga tal/zračna vlaga (`statTiles()`). Na telefonu je skrita zgornja glava strani (ostane aplikacijska vrstica in spodnja navigacija), `h1` je vizualno skrit, a v HTML (SEO). Formul ne spreminja — samo prikaz; `test_parity` ostane enak.
- **Lastna podoba »Gobji valovi«** (14. 10. 2026): stran ima svoj logotip, barve in OG sliko, ostalo (glava, noga, spodnja
  navigacija) je skupno. Znak so trije valovi v barvah skupin (turkizna/jantarna/vijolična) v obliki klobuka gobe + kaplji dežja;
  `tools/build_valovi_brand.py` zapiše `gobarska-napoved/valovi/logo-valovi.svg`, `favicon.svg` in `og/valovi-src/valovi.html`,
  `node tools/render_valovi_brand.mjs` iz tega naredi `og/valovi.jpg` (ročno, izhod je commitan; dnevi v OG sliki so
  zapisani ročno, ob spremembi oken popravi). Barve in CSS strani so `VALOVI_BRAND_CSS` v `generate_gobe_page.py`, prek
  parametra `brand=` v `subpage_shell()` (drugim podstranem se ne spremeni nič). Barve skupin morajo ostati enake kot v `VALOVI_GROUPS`.
- **Cela Slovenija** (20. 10. 2026): izbirnik »Območje« (`_valovi_locations()`: območja iz napovedi brez zaščitenih + `VALOVI_EXTRA_LOCATIONS` po regijah — orientacijska središča, teren grobo po podlagi, samo za kalkulator, ne za glavno napoved; gumb »Najbližje območje« uporabi geolokacijo samo v brskalniku, do 50 km). **Rečica ostane edina z izmerjenim dežjem** (postaja IREICA1, `STATION`); za vsako drugo območje je pretekli dež (75 dni), napoved, temperatura in vlaga **modelski podatek Open-Meteo za točko območja** in je tako označen (`pastMm()`/`srcName()`). Predlog dogodkov (`suggest()`) je za druga območja iz modela. Ob izbiri se teren prednastavi po `terrain` območja. Predpomnilnik `wx-valovi-om-v3` hrani samo eno lokacijo (ključ `lat,lon`). Izbira je v povezavi (`l=<ime>`). Formule se ne spreminjajo; višina rastišča še vedno ni všteta.
- **Izbira vrste/skupine in terena** (9. 10. 2026): teren (kisla/bazična/vlažna) pomnoži ujemanje z geološkim faktorjem
  vrste — `geoFactor()` je kopija pravila v `gobe_model.eval_species` (ujemanje `match_factor`, neujemanje `mismatch_factor`,
  lesne vrste in nevtralna afiniteta brez), prikaz je omejen na 100 % kot indeks v modelu. Tooltip ob vrsti pokaže ujemanje po
  vseh treh terenih. **Višina (`elevation_pref_m`) in temperatura NISTA všteti** — kalkulator ne pozna lokacije, samo teren.
  Usklajenost preverja `test_parity.valovi_geologija`.

## Gobarski model — rastni zamik po ekoloških skupinah

Vsaka vrsta v `species_rules.yaml` ima `ecology` (`mikorizna`, `razkrojevalka`,
`lesna`) in iz skupine izpeljan `fruiting_lag_days`. Model za ta zamik
**premakne obe padavinski okni nazaj v čas** (`gobe_model.eval_species`):
sprožilni dež se šteje v oknu `lag_min`–`lag_max` dni pred dnem napovedi,
zaloga vode pa 14 dni do začetka tega okna.

- **Ne vračaj okna, ki se konča danes.** Prav to je bila napaka v v1.1: dež
  izpred dveh dni je jurčku dvignil indeks enako kot kukmaku, čeprav mikorizna
  vrsta pred 8–16 dnevi po dežju ne more roditi. Pripombo je javno postavil
  bralec na FB, popravljeno v v1.2 (12. 8. 2026).
- Vlaga tal in zračna vlaga **ostaneta na tekočem dnevu** — zamaknjeni okni
  povesta, ali je bil trosnjak sploh sprožen, ta dva pa, ali danes lahko
  nabrekne in se ne posuši.
- **Lesne vrste tečejo po zračni, ne talni temperaturi** (v1.3): rastejo na
  lesu nad tlemi in talne temperature na 6–18 cm ne čutijo. Iz istega razloga
  zanje **ne velja geološki množitelj** — podlaga gozda ne odloča, kaj raste na
  bezgovi veji. Trapez sestavi model iz `air_temp` in `scoring.temperature.
  air_shoulder_c`. Komponenta se zato imenuje `temperature`, ne `soil_temp`.
- Prag `rain_7d_min` je izražen kot 7-dnevna kumulativa in se preračuna na
  dolžino okna vrste, da skupine z daljšim oknom niso samodejno v prednosti.
- Kdor spreminja zamike, mora poskrbeti tudi za dolžino zgodovine:
  `past_days_needed()` pove, koliko preteklih dni potrebuje poizvedba, in isto
  funkcijo uporabi `gobe_trend.py` za zalet pred 1. aprilom. Prekratka
  zgodovina se ne javi kot napaka — okno se tiho skrajša.
- `species_rules.yaml` nastane iz `data/baza_gob.xlsx` prek
  `tools/import_species_db.py`; skupino izpelje `derive_ecology()` iz stolpca
  substrat. Ročni popravek v YAML regeneracija povozi — popravi skript.

### Ročno umerjanje posameznih vrst

Indeks je **delež izpolnjenih zahtev vrste**, ne primerjava med vrstami. Vrsta z
ohlapnimi pragovi zato zasede vrh, še preden je v gozdu kaj za nabrat — bezgova
uhljevka je bila edina celoletna vrsta z najnižjimi pragovi in je bila v
petletnem backtestu najboljši dan vsakega leta, vselej s 100 %.

Take primere popravi tabela `CALIBRATION` v `tools/import_species_db.py`: ključ
je slug vrste, vrednosti prepišejo polja iz baze, `razlog` pa se izpiše kot
`# ROČNO UMERJENO: …` v YAML. **Vsak vnos potrebuje razlog** in gre vanjo šele,
ko je primerjava med vrstami dokazljivo popačena — ne zato, da bi popravil vtis
o posameznem dnevu.

**Lisička ima svoj zamik 4–14 dni** (9. 10. 2026), ne skupinskih 8–16. Bralec je pripomnil, da lisičke
niso tako počasne; študija iNaturalist × Open-Meteo (`tools/study_inat_lag.py`, zaključki v
`docs/inat-lag-studija-zakljucki.md`; n = 255 jeseni na širšem območju in 180 maja–julija) kaže mediano
6–7 dni po začetku dežja in vrh pri 6–8 dneh. Backtest dež-sprožilca (`tools/backtest_lag_window.py`,
AUC 0,570 → 0,600 jeseni, 0,633 → 0,658 poleti) to podpira zmerno; krajša okna (3–10, 2–8) so enako dobra, zato je
izbrano konzervativno 4–14. **Drugim mikoriznim vrstam zamika ne spreminjaj brez enake študije**: jurček je pri 8–16
najboljši, ježek in kostanjevka imata premalo opažanj, marela (razkrojevalka, 2–8 d) po opažanjih ni hitra, a je to
deloma pristranskost (stari trosnjaki). Zamik umerjene vrste gre v `CALIBRATION` (`fruiting_lag_days`), opomba »ROČNO
UMERJENO« se izpiše ob njem; `tools/test_species_calibration.py` varuje, da skupina ostane nedotaknjena.

## Baza vrst: preverjeno jedro in razširjeni seznam

Baza ima 300 vrst iz dveh virov, ki ju uvoznik združi (in ju ne mešaj):

- `data/baza_gob.xlsx` — 145 vrst, zbranih na terenu; v YAML gredo z
  `verified: true` in indeks dobijo po pravilu užitnosti.
- `data/baza_gob_dodatek.csv` — 155 vrst, izbranih po dejanskih zapisih o
  pojavljanju v Sloveniji (GBIF, rangirano po številu zapisov) in opisanih po
  literaturi. V YAML gredo z `verified: false`, indeks pa dobijo **samo**, kjer
  stolpec `Indeks` pravi `da`. Zato je CSV in ne vrstice v xlsx: sestavljene
  trditve o užitnosti in dvojnicah morajo biti vidne v diffu.

Pravila, ki jih ne obračaj:

- **Nepreverjena vrsta praviloma ne dobi indeksa.** Indeks pomeni »pojdi po to
  gobo«; dokler vrsta ni preverjena na terenu, to ni pošteno. Trenutno jih ima
  indeks 10 od 155 — same nezamenljive užitne vrste.
- Na kartici vrste je oznaka »ni terensko preverjeno«; ne odstranjuj je, dokler
  vrsta ni res preverjena (takrat gre vrstica iz CSV v xlsx).
- Pri dodajanju vrst preveri sinonime: GBIF vrača tudi stara imena
  (`Boletus badius` = `Imleria badia`), uvoznik pa lovi le enak slug. Primerjaj
  po sprejetem imenu **in** po vrstnem imenu proti obstoječim vrstam.
- Fotografije doda `tools/fetch_species_photos.py` z Wikimedia Commons; sprejme
  samo licence z dovoljeno objavo (CC0, javna domena, CC BY, CC BY-SA, GFDL) in
  vsako vpiše v `CREDITS.json`, ki se izriše v tabelo virov. Vrsta brez proste
  slike ostane pri rezervnem prikazu — to ni napaka. Sito zavrne mikroskopijo
  in risbe **po kategorijah na Commons**, ne po imenu datoteke: ime tega ne
  izda, kategorija »Fungal spores« pa. `--target dvojnice` polni primerjalne
  slike, imeni datotek vzame iz generatorja strani.

### Baza vrst je razbita na strani po užitnosti

`/baza-vrst/` ima vseh 300 vrst, pod njo pa so `uzitne`, `pogojno-uzitne`,
`strupene` in `neuzitne` (`BAZA_CATS` + `species_section_html()`). Razlog je
dvojen: ena stran s 300 karticami je 405 kB, skupina pa 100–170 kB, in vsaka
skupina je svoj iskalni cilj (»užitne gobe«, »strupene gobe«).

- Med skupinami se hodi **po povezavah, ne s filtrom v JS** — vsaka ima svoj
  URL, naslov in canonical. Iskanje in »V sezoni zdaj« sta filtra v JS znotraj
  trenutne strani.
- Kartice so vse v HTML, naenkrat se jih izriše 24 (`SP_JS`), gumb odpre
  naslednjih 48. **Ne prestavljaj izrisa v JSON** — prav ta seznam je vsebina,
  po kateri stran najdejo iskalniki; brez JS morajo biti vidne vse.
- Nova skupina gre v `BAZA_CATS` in v `CORE` v `tools/seo_audit.py`, sicer je
  v nobenem sitemapu ni.

### Premium napoved v KV gre stisnjena — in tiha odpoved je prepovedana

Dnevni premium payload (97 lokacij × 108 vrst × 7 dni) je dvakrat prerasel mejo
velikosti na `POST /premium/data` (18. 7. 2026 mejo 1 MiB, konec avgusta 2026
mejo 8 MiB pri ~27 MB). Ker je `curl -sf` v `gobe-forecast.yml` napako požrl in
je tek ostal zelen, je KV **tedne stregla staro napoved** — 4. 9. 2026 je stran
še vedno kazala avgustovsko »Napoved po gozdovih«. Pravila po popravku:

- Payload piše `premium_wire()` v `tools/gobe_model.py`: kompaktno, razlage v
  skupnem seznamu `explanations` (vnos vrste nosi le kazalec `e`). V Worker gre
  **gzipan** (`X-Premium-Gzip: 1`), tak ostane v KV in se odvije šele ob branju,
  v toku — `/premium/forecast` odjemalcu vrne enak JSON kot prej.
- **Cele napovedi Worker ne sme `JSON.parse`-ati** (~12,5 MiB odvito preseže
  njegov pomnilnik). Alarmi (`/premium/notify`, validacija pravil v
  `/premium/alerts`) berejo ločen izvleček dneva 0, `premium:today`, ki ga piše
  `premium_today()` in potisne isti korak delovnega toka.
- **Push v KV ob napaki pade** (`::error::` + izhod 1), generiranje in objava
  strani pa tečeta naprej z `if: always()` — statične strani od KV niso odvisne.

### Glavna stran gobarja je pristajalna, ne zbirna

`/gobarska-napoved/` nosi samo junaško kartico z dnevnim indeksom, **mrežo
zmožnosti** (`GOBE_CATEGORIES` → `.gp-feat`, grupirano v 4 skupine — glej
spodaj), premium s cenikom in pogosta vprašanja. Vse ostalo ima svojo stran:
`danes` (indeks po območjih), `tereni`, `nasveti`, `dnevnik`, poleg že prej
ločenih `zemljevid`, `koledar`, `trend`, `baza-vrst`, `dvojnice`.

- **Kartice zmožnosti so grupirane v 4 skupine** (`GOBE_CATEGORIES` v
  `tools/generate_gobe_page.py`): 🍄 Napoved, 🗺 Kje nabirati, 🔍 Prepoznaj
  gobo, ♡ Moje gobe — popravljeno 24. 8. 2026, ko je zunanji UX pregled
  pravilno opozoril, da je prejšnji ploski seznam (13 enakovrednih kartic,
  `GOBE_FEATURES`) uporabnika soočil z vsem naenkrat namesto da bi ga vodil.
  **Nova zmožnost ni nov razdelek na glavni strani** — dobi svojo podstran
  (`subpage_shell()`) in vnos pod ustrezno od 4 skupin v `GOBE_CATEGORIES`.
  Redkeje obiskane podstrani (koledar, trend, metodologija, nasveti, FAQ) so
  namesto lastne kartice samo povezava v vrstici `GOBE_MORE` pod skupinami —
  za tja sodi vse, kar ni ena od štirih glavnih uporabnikovih namer.
- Brez uvrstitve (v `GOBE_CATEGORIES` ali `GOBE_MORE`) je podstran
  nedosegljiva, ker drugih menijev na strani ni (hitri meni je odstranjen,
  spodnja navigacija je omejena na pet ciljev).
- Vsaka kartica ima **risano ikono** (`_FI_*`, 24×24, obris `currentColor` +
  ploskve istega currentColor z nizko prekrivnostjo) in svoj poudarek `--fa`.
  **Ne uporabljaj emoji** — med platformami se razlikujejo in se ne dajo
  prebarvati. Preveri, da je ikona berljiva pri ~20 px; drobni detajli
  (goba v lupi, klicaj v trikotniku) se pri tej velikosti zlijejo.
- Nova podstran gre tudi v `CORE` v `tools/seo_audit.py` — sicer je ni v nobenem
  sitemapu. To je edini vpis: iz `CORE` jo poberta tako `--fix` kot `wire_all()`.
- FAQ ostane na glavni strani, ker nosi `FAQPage` strukturirane podatke za
  glavni URL.

**Izjema (18. 9. 2026): interaktivni izbirnik takoj pod junaško kartico.**
Filip je izrecno želel, da uporabnik vrsto/dan/območje preizkusi takoj, brez
klika na podstran — to je zavestna izjema od pravila "nova zmožnost ni nov
razdelek na glavni strani" zgoraj, ne spodrsljaj. `picker_section_html()` v
`tools/generate_gobe_page.py` izriše majhen izbirnik (5 najpogostejših vrst
× 7 dni × 12 osrednjih območij) med heroj in mrežo zmožnosti.

- Podatke da `gm.picker_wire()` (`tools/gobe_model.py`) iz iste `premium`
  napovedi, ki jo `build_body()` že ima v pomnilniku — brez dodatnega klica
  na Open-Meteo. Matrika je **namenoma pod-množica**: `PICKER_SPECIES_IDS`
  (5 vrst, ne vseh ~100 z indeksom) × `PICKER_LOCATION_NAMES` (12 fiksnih,
  poimenskih lokacij, ne "top N po današnji oceni" — slednje bi se
  razvrstilo drugače vsak dan in izbirnik bi bil videti nedosleden med obiski).
  To ostaja **okus** polne premium napovedi (97 lokacij × ~100+ vrst), ne
  njena brezplačna zamenjava — če se seznam kdaj razširi, naj ostane manjši
  red velikosti od premium ponudbe, sicer se ogrozi razlog za plačilo.
- Isti `gm.picker_wire()` piše tudi prost, javen `gobarska-napoved/izbirnik.json`
  (privzeta pot `--out-picker` v `gobe_model.py`, zapisan poleg `index.json`
  v isti `gobe-forecast.yml` step — `git add gobarska-napoved/` ga pobere
  samodejno, brez sprememb workflowa). Stran ga ne prenaša prek omrežja:
  `build_body()` isto matriko vgradi neposredno v HTML (`<script>` z JSON),
  da izbirnik deluje takoj, brez dodatnega klica — datoteka obstaja za
  morebitno drugo uporabo, ne kot vir strani same.
- Privzeto stanje (prva vrsta, danes, domača lokacija) je izrisano
  strežniško (vidno brez JS in za pajke); JS ob spremembi izbire samo bere
  že vgrajeno matriko. Pragova `levelWord()`/`levelClass()` v vgrajenem JS-u
  sta namerna podvojitev `gm.level()`/`level_class()` — isto načelo kot
  `_smerBesedilo`/`_ltgDecode` drugod v repozitoriju; če spremeniš pragove
  tam, spremeni tudi tu.

### Vizualna prenova glavne strani (15. 10. 2026, po oblikovalskem predlogu)

Predlog (PDF »Vizualna prenova«) je zahteval odločitev v nekaj sekundah na telefonu. Kar velja po prenovi:

- **Zaporedje:** hero → lepljiva navigacija (`SECTION_NAV`) → Najboljša območja (`#obmocja`, `mini_map_preview_html`) →
  7 dni (`#izbirnik` + `#premium`) → Najbolj obetavne vrste (`#vrste`, `top_species_html`) → Orodja (`#zmoznosti`) → FAQ.
  **Vsako sidro v `SECTION_NAV` mora obstajati v `build_body()`**, sicer povezava ne vodi nikamor.
- **Hero (`#danes`):** indeks, besedna ocena, sprememba glede na včeraj z besedo (`_delta_text()`: »4 točke manj kot
  včeraj«, ne »−4«), čas osvežitve, najboljši teren, **en** primarni gumb (območja), največ dve bližnjici (7 dni,
  prepoznava). Deli / zemljevid / opažanje so povezave, ne gumbi. `gp-share-btn` in `gp-share-msg` ostaneta (PAGE_JS).
  Barve ravni indeksa (`level_color`) ostanejo iste kot povsod; nova je samo podlaga hero kartice (#183B2C) in zelena
  primarnega gumba (#78A95F).
- **Indeks je povsod `/100`**, nikoli `%` (to je ocena ugodnosti, ne verjetnost najdbe). Velja za strežniški in
  odjemalski izris, legende (»55–100«, brez odstotkov), meta opis in besedilo za deljenje. `%` ostane pri vlagi tal in
  pri »ujemanju padavinskih pravil« na `/valovi/` — to sta drugi meri.
- **Čas osvežitve je `generated` iz `compute_forecast`** (čas izračuna, po naši uri, `fmt_updated()`), ne datum strani.
  Če je starejši od 26 h, ga JS označi (»podatki niso sveži«); stare vrednosti ne skrivamo.
- **Brezplačno z e-pošto:** povsod isti stavek (»brezplačno z e-pošto, brez gesla in plačila«). Besede »Premium« ne
  uporabljamo v naslovih in vprašanjih, dokler je `PREMIUM_FREE_LAUNCH` vklopljen.
- **Na telefonu je krovna vsebina skrita samo na glavni strani** (`HUB_MOBILE_CSS`: glava strani, drobtinice, značka
  postaje, podnaslov; h1 ostane, manjši). Isti vzorec kot `/valovi/`; podstrani ga ne dobijo. SOS gumb je na telefonu
  prilepljen na zgornji rob, zato ima kicker hero kartice desni odmik.
- **Kartice vrst vodijo na `/baza-vrst/<skupina>/?q=<ime>`** — `SP_JS` bere `?q=` in vnaprej napolni iskalnik.
- **Ni narejeno (P2 iz predloga):** svetla podlaga celotne strani (stran je temna in vsi razdelki to predpostavljajo),
  mikroanimacije, napredni grafi. Emoji so ostali v kartici območij (teren) in v skritih karticah po prijavi.

### Skrita stran z naslovi za gobje FB skupine (9. 10. 2026)

`tools/gobe_naslovi.py` (ročni CLI, `--izberi N` zapiše izbiro v `data/gobe-naslovi-log.csv`) sestavi
kandidate za uvod objave iz že committanih podatkov (izbirnik, indeks, trend, `history.json`); predloga
velja samo, kadar številka obstaja. Isti kandidati so na **skriti strani**
`/gobarska-napoved/orodje-naslovi/` (`tools/generate_gobe_naslovi_page.py`, korak v `gobe-forecast.yml`):
noindex, **ni v `CORE`/sitemapu in ni povezana od nikoder** — namenoma, samo za Filipa. Povezava ima
`utm_medium=group&utm_campaign=gn-<predloga>`, da GA4 loči, katera vrsta naslova prinaša klike.
Naslov kartice v skupini FB vzame iz `og:title` članka, ne iz te strani.

## Gobarska opažanja — javna, ločena od dnevnika

Kartica **»Dodaj opažanje«** na `/gobarska-napoved/danes/` (18. 9. 2026) pusti
obiskovalca prijaviti, katero vrsto je res našel, kje in koliko —
`opazovanje_section_html()`/`OPZ_JS` v `tools/generate_gobe_page.py`, shranjeno
prek `worker.js` `/gobe/opazovanje` (POST) in `/gobe/opazovanja` (GET).

- **To NI Gobarjev dnevnik.** Dnevnik (`diary_html`/`build_dnevnik_page`) je
  izrecno zaseben — samo `localStorage`, nikamor se ne pošlje (glej pravilo o
  zasebnosti na vrhu tega dokumenta, ki velja za notranje meritve, isto načelo
  pa je veljalo za razlog dnevnikove zasebnosti). Opažanje je namenoma
  nasprotno: vedno gre na strežnik in je **javno vsem obiskovalcem** — brez
  tega ne more pomagati pri zanesljivosti napovedi. Dve ločeni funkciji, ne
  ena z stikalom, da dnevnikova zasebnost ostane brezpogojna.
- **Območje, ne GPS.** Nabiralci so znano zaščitniški do točnih lokacij
  najdb — obrazec zato ponudi izbiro med že znanimi nabiralnimi območji
  modela (`premium["locations"]`, brez zaščitenih — ista izločitev kot
  povsod drugod), nikoli koordinat. `sorted(loc["name"] for loc in
  premium["locations"])` v `build_body()` je edini vir tega seznama za
  spustni meni — ne uvajaj drugega.
- **Zaenkrat samo zbira in prikazuje — brez povratne vezave v
  `gobe_model.py`.** Model se še naprej uči izključno iz `history.json` in
  Open-Meteo (glej opombo pri MTR zgoraj o istem načelu). Ko se nabere dovolj
  opažanj, je vgradnja kot dodaten signal ločen, kasnejši korak — ne
  poskušaj indeksa popravljati po opažanjih, dokler te odločitve ni.
  **Pripravljeno, a IZKLOPLJENO (9. 10. 2026):** bralec je pripomnil, da bodo vrste,
  ki so že rasle, ob dežju hitrejše, zamik pa je v modelu privzet za skupino.
  `gobe_model.py` zato zna (stikalo `--use-observations` ali `GOBE_USE_OBSERVATIONS=1`,
  **nikjer vklopljeno**) prebrati `/gobe/opazovanja` in mikoriznim vrstam na območju, kjer
  so že aktivne, skrajšati zamik na 3–10 dni (`OBS_*`). Signal je strog, ker je vnos javen in
  nepreverjen: najmanj 3 opažanja iste vrste na istem območju, na 2 različnih dneh, v zadnjih
  21 dneh; ime vrste se prepozna tudi kot »Jurček« ali latinsko (`species_aliases()`, dvoumna
  imena se zavržejo). Zamik se ne podaljša nikoli, brez stikala je izhod enak. Vrednosti
  (3–10, 3 opažanja) **niso umerjene** — pred vklopom primerjaj z izmerjenimi najdbami.
  Vklop je odločitev: dodaj stikalo v `gobe-forecast.yml`. Test: `tools/test_gobe_observations.py`
  (v `parity.yml`).
- **Shramba je isti R2/`feedback/` vzorec kot `/observations` in
  `/blog-comments`** v `worker.js`: en JSON seznam (`feedback/gobe-opazovanja.json`),
  honeypot polje `website` (tiho `{ok:true}`, isto ime povsod v repozitoriju),
  ščit pred dvojnim oddajanjem (isti vnos v zadnji minuti) in kapica na
  dolžino datoteke (1000 vnosov) — ločeno od kapice, koliko jih vrne `GET`
  (200, znotraj zadnjih ≤30 dni). Brez avtentikacije in brez e-naslova, ker
  opažanje (drugače od `/premium/*`) ne odklepa ničesar.
- **Blag per-IP rate limit** (`gobe_obs_rl:<ip>` v `COUNTER_KV`, 20/uro) —
  isto načelo kot `premium_login_rl`, samo po IP namesto po e-naslovu, ker tu
  ni e-naslova za ključ.
- **`KOLICINE` (`posamezno`/`nekaj`/`obilo`) je namerna podvojitev** med
  `worker.js` (validacija) in spustnim menijem v `opazovanje_section_html()`
  — če dodaš/preimenuješ stopnjo, popravi oboje, sicer strežnik zavrne
  vrednost, ki jo obrazec pošlje.
- Vrsta in opomba sta prosto besedilo (brez strežniške validacije proti
  `species_rules.yaml` — worker nima dostopa do Python podatkov, isto načelo
  kot vzdevek pri `/napovej/` in `/igra/`); klientski datalist ponudi znane
  vrste, ne prisili vanje. Vse uporabniško besedilo se pri izrisu seznama
  vstavlja prek `textContent`, nikoli `innerHTML` z vgrajenim nizom.
- Obrazec je progresivna izboljšava kot dnevnik in prijava na napoved —
  brez JS ne odda ničesar; seznam nedavnih opažanj se prav tako ne da
  strežniško izrisati (spreminja se sproti), zato ga `OPZ_JS` ob nalaganju
  strani prenese sam.

### Gobji radar in Gobji alarm (15. 10. 2026)

Dva dodatka za gobarsko stran, zgrajena na obstoječih podatkih (nobenega novega vira):

- **Gobji radar** (`/gobarska-napoved/zemljevid/`, `build_zemljevid_page()`): drsnik čez **7 dni napovedi** barva
  območja po indeksu izbranega dne (`ds` = [indeks, stopnja] za vsak dan, stopnjo izračuna Python, JS je ne računa) in
  kljukica »Najdbe bralcev« nariše **bel obroč** ob območjih z javnimi opažanji zadnjih 30 dni (`/gobe/opazovanja?dni=30`
  ob odprtju karte; območje opažanja = ime območja modela). Popup pokaže zadnje vnose (`esc()`, neovereno).
  **Nazaj v čas ni drsnika**: indeksa po območjih za pretekle dni nihče ne hrani (`indeks-zgodovina.json` je samo
  za Rečico). Če to želiš, mora `gobe-forecast.yml` dnevno zapisati arhiv po območjih (kot `data/storm-map-forecasts/`).
- **Gobji alarm** (kartica pod izbirnikom na glavni strani): Web Push brez prijave. Lasten seznam naročnin
  `push/gobe-subs.json` (`GOBE_PUSH_KEY`, `site:"gobe"` v `/push/subscribe`) — **odjava ne odjavi brskalnika**,
  ker je lahko naročen tudi na vremenska opozorila (isti `sw.js`, isti VAPID). Do 3 pravila `{species_id, location,
  threshold}`, samo vrste in območja **izbirnika** (`izbirnik.json`; polna paleta in nastavljivi pragovi so Premium);
  worker seznam prebere prek `_gobePicker()` (predpomnilnik 1 h), ga ne podvaja. Prag 40–95 (UI ponudi 55 in 75).
- Pošiljanje: `POST /gobe/alarm-notify` (Bearer `PREMIUM_SYNC_KEY`, korak v `gobe-forecast.yml` po `/premium/notify`)
  prebere `premium:today` iz KV — iste vrednosti kot Premium alarm po e-pošti. Obvestilo gre ob **prehodu čez prag**
  (histereza 8 točk, `GOBE_ALARM_RESET_PTS`) in najprej po 3 dneh (`GOBE_ALARM_COOLDOWN_DAYS`); stanje je na naročnini
  (`st`). Besedilo pove, da je to ocena, ne obljuba najdbe. Test: `tools/test_gobe_alarm.mjs` (v `parity.yml`,
  prava koda iz `worker.js` z lažnim R2).
- **Razmislek o napaki:** ob najdbah 20. 9. in 13. 10. je bil indeks 43 in 41, torej pod pragom 55. Alarm pri 55+ bi
  jih zgrešil — pragova ne spuščaj, dokler ni podatkov (glej članek `jurcki-preverba-napovedi-1015`).

### Moje območje, namestitev kot aplikacija in negativna opažanja (15. 10. 2026)

- **Moje območje** (izbirnik na glavni strani): izbira območja se zapomni v `localStorage` (`gobe-moje-obmocje`), gumb
  »Najbližje območje« uporabi geolokacijo **samo v brskalniku** (nikamor se ne pošlje) in izbere najbližje središče
  območja iz `izbirnik.json` (`lat`/`lon` sta zato v `picker_wire()`; to so središča območij, že javna na zemljevidu).
  Nad 40 km stran ne izbere nič. Alarm uporabi isto izbiro.
- **MeteoGobar je namestljiva aplikacija**: `gobarska-napoved/manifest.json` (obseg `/gobarska-napoved/`, ikone
  `icon-192.png`/`icon-512.png` iz `logo-gobar.svg` na #183B2C) + `GOBE_PWA_HEAD` v obeh `head_extras`. Ločen manifest je
  nujen: korenski `manifest.json` bi namestitev s te strani naredil za aplikacijo Meteorec. Kartica Gobji alarm pokaže
  gumb »Namesti« (`beforeinstallprompt`) in na **iPhonu v Safariju** navodilo »Dodaj na začetni zaslon« (tam `PushManager`
  ne obstaja in je kartica prej kar izginila); alarm tam deluje samo v nameščeni aplikaciji.
- **Negativna opažanja**: količina `nic` (»Nič — iskal sem, a nisem našel«) je četrta vrednost `KOLICINE` (worker ↔ obrazec ↔
  prikaz, `test_parity`). **Ni znak aktivnosti vrste**: `active_species_areas()` jih preskoči (test v
  `test_gobe_observations.py`), na radarju ne naredijo belega obroča, v popupu so le štetje »Brez najdb«. Namen: šele z njimi
  je mogoče šteti napačne alarme (dan z visokim indeksom, ko nihče ni našel ničesar). Še ni analize, samo zbiranje.

## Gobarski detektiv (`/igra/gobarski-detektiv/`, 18. 10. 2026)

Poučna igra prepoznavanja gob: **16 parov dvojnic, 32 vrst** (jurček/žolčasti goban, lisička/lažna lisička,
poljski kukmak/zelena mušnica, pšenična/poljska koprenka, užitna/zlata sirovka, rdečkasta/panterjeva mušnica …).
Krog je `KROG_DOLZINA` = 6 naključnih parov, iz vsakega en primerek; igralec ga pregleda po sledeh in imenuje.

- **Ovoj piše `tools/generate_gobarski_detektiv_page.py`** (statična stran, ni v nobenem workflowu: po spremembi
  ovoja ga poženi ročno in commitaj). Igra je **ročno pisan** `igra/gobarski-detektiv/detektiv.js` + `detektiv.css`
  (model brez DOM-a, izvožen za Node). Podatkov postaje ne bere; notranjih meritev ni.
- **Imena in užitnost vrst morajo biti ista kot v `species_rules.yaml`** — preverja `tools/test_detektiv.py`
  (v `parity.yml`). Nov par = vnos v `PARI` z vsemi šestimi sledmi in `spec` za ilustracijo; število vrst in parov v `N_VRST`/`N_PAROV` v generatorju mora ustrezati (test to preveri). **Vsaka vrsta mora biti v bazi; zaščitenih (npr. knežja mušnica) ne dodajaj.**
- **Opozorilo (gob ne uživaj na podlagi igre, 112) mora ostati vidno** pod igro (`.gd-warning`) in ob koncu
  (`.gd-final-warning`); test to preveri. Točke: 2 za pravilno vrsto, +1 za pregled ≥ 4 od 6 sledi.
- Povezave: kartica v skupini »Prepoznaj gobo« na `/gobarska-napoved/` (`GOBE_CATEGORIES`; v committano
  stran vstavljena tudi ročno), odstavek na `/sola/`, `CORE` v `seo_audit.py`, `llms.txt`.
- **Pravo vreme** (18. 10. 2026): kartica »Vreme na Rečici, zadnjih 7 dni« na začetku in koncu igre (najnižja/najvišja
  temperatura, padavine) iz worker endpointa `/detektiv/vreme` (`_detektivVreme()`): bere `history.json` (rob 1 h), **ne
  Ecowitta**, in vrne samo `tempHigh`/`tempLow`/`precipTotal` po beli listi — notranjih meritev ne more vrniti.
  Brez podatka kartice ni (nikoli izmišljena vrednost); zgodbe primerov so izmišljene in z vremenom niso vezane.
  Test: `test_parity.detektiv_vreme`, `test_detektiv.py` (`povzetekVremena`). Endpoint začne delovati po deployu workerja.

## Podoba v skupnem okviru (29. 12. 2026)

Vse gobarske strani gradi `page_shell(…, okvir="", znamka="gobe")`: meni in tema sta z naslovnice, logotip, zeleno nebo, SOS in spodnja navigacija pa ostanejo MeteoGobar. Pravila okvira so v skillu `naslovnica-podoba`.

- **Barve in postavitev so v `okvir/gobe.css`**, ne v `PAGE_CSS`: naloži se zadnja in velja za obe temi. Barva v generatorju mora biti žeton (`var(--t0)` … `var(--t3)` za stopnje indeksa, `var(--e-<skupina>)` za besedilo skupin na `/valovi/`), sicer je v eni od tem neberljiva. Izjema so oznake na karti Leaflet, ker je podlaga vedno svetla.
- **Emoji v predlogi ostane, v HTML pa gre ikona:** `ikone_v_html()` ga pred zapisom zamenja po tabeli `IKONE`. Nov emoji = vnos v `IKONE` in slika `.gi-<ime>` v `gobe.css` (preverja `test_okvir.py`).
- **Vrh:** prva stran in `/danes/` imata veliko številko, odgovor in merilo (`okvir.vrh_dela`), ostale samo naslov. Fotografija je pod vsebino, da podatki na telefonu niso pod prvim zaslonom.
- Graf »Indeks v zadnjih dveh tednih« (`potek_html()`) bere `indeks-zgodovina.json`; manjkajoč dan je luknja, ne ravna črta. Napoved je črtkana.
- Teren in višino izpiše `teren_txt()`; območje brez zapisanega terena ima samo višino.
- **Zgrajenih strani ne commitaj z veje:** gradi jih `gobe-forecast.yml`, ki pošilja tudi alarme. Lokalni predogled potrebuje napoved, ki je brez omrežja ni.
