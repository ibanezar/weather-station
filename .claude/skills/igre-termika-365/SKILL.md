---
name: igre-termika-365
description: Igre na strani: Termika (/igra/), 365-0 (/365-0/, 365-0-game/), Zamudometer zbora (/reciskipobi/). Uporabi pri igra/, 365-0*, reciskipobi/.
---

# igre-termika-365

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Termika (`/igra/`) — igra jadralnega padalca na dnevnem vremenu

Arkadna igra, v kateri z Golt letiš po dolini, koliko daleč te nesejo dvigi.
**Nivo ni izmišljen — sestavi ga dnevna napoved.** Zato velja nekaj pravil, ki
jih ni videti iz kode:

- **Nivo računa Python, ne brskalnik.** Modelski teki Open-Meteo se čez dan
  menjajo; klic iz brskalnika ob 7:00 in ob 20:00 bi dal drugačen strop in
  drugačne dvige, obljuba »isti dan, isti nivo za vse« pa bi bila laž in
  deljeni rezultati neprimerljivi. `tools/generate_igra_page.py` zapiše
  `igra/nivo.json` in ga vdela v `igra/index.html`; vrednosti so **kvantizirane**
  (strop na 25 m, dvigi na 0,1 m/s), da drobna sprememba med tekoma ne premakne
  nivoja pod nogami igralcev, ki so ga že igrali.
- Napoved zajame `fetch_forecast()` iz `generate_padalci_page`, oceno
  priletnosti `fly_score()` od tam — **uvožena, ne podvojena.** Če igra
  potrebuje novo spremenljivko, jo dodaj v `HOURLY_VARS` **tam**, ne tu.
- **Koridorji** (`igra/koridorji.json`) so smeri preleta z Golt: proti Celju,
  Solčavi, Kamniku, Črni. Vsak dan izbere enega **gradientni veter na 850 hPa**
  (`izberi_koridor()`) — tako kot pilot, ki leti tja, kamor ga nese. Geometrijo
  (potek, mejnike, višinski profil) pripravi enkratni
  `tools/build_igra_corridors.py`; **Open-Meteo Elevation API mesta izravna**
  (Golte 1400 → 705 m), zato je višina vzletišča zapisana ročno in zlita z DEM
  prek `max()` — glej opombo tam, preden se zaneseš na te višine.
- **Igralec lahko poleg vetrom izbrane proge poskusi tudi preostale tri**
  (izbirnik smeri v uvodnem/pokrajinskem oknu, `switchCorridor()` v `igra.js`).
  Strop, dvigi, baza in ostalo iz konvekcije so **enaki za vse štiri** —
  odvisni samo od vremena, ne od azimuta — zato jih `build_level()` izračuna
  enkrat (`skupno`) in nato v zanki doda le vetrovno/turbulenčno komponento
  (odvisno od azimuta) in geometrijo vsakega koridorja. `nivo.json` in
  `#pg-level` nosita en poln nivo (vetrom izbrani, kot doslej) PLUS
  `vse_koridorje` — polni nivoji za vsa štiri, brez katerega bi bila igra spet
  omejena na eno progo na dan.
  - **Krožnega sklica se `build_level()` izogne namerno**: `vse_koridorje[id]`
    NE nosi svoje kopije `vse_koridorje` (drugače bi se `json.dumps` zavrtel
    sam vase). Zato si `igra.js` ob prvem `applyLevel()` shrani celotno
    množico v ločeno spremenljivko `vseNivojev` — če bi izbirnik namesto tega
    bral `sim.level.vse_koridorje`, bi po prvem `switchCorridor()` izginil
    (`sim.level` postane eden od podrejenih nivojev, ki te množice nima).
  - **Ozadnja osvežitev `nivo.json`** (zaradi service workerja je lahko
    svežji od vdelanega) **ne sme povoziti ročne izbire smeri** — zastavek
    `korRocnoIzbran` v `loadLevel()` to prepreči; brez njega bi hiter klik na
    izbirnik tik po nalaganju strani včasih izgubil izbiro nazaj na vetrom
    izbrano progo.
  - **Dnevna lestvica šteje samo prelet vetrom izbrane proge** — drugače bi
    mešala proge različnih dolžin (Črna 11,5 km proti Celju 42 km). Rezultat
    na eni od preostalih treh gre naprej samo v "vsi časi" po koridorju.
    `posljiRezultat()` pošlje `bonus=1`, ko `korId() !== featuredKorId`;
    worker.js takrat izpusti pisanje v `igra:dan:<datum>` (rekord po
    koridorju piše vedno). Zastavek je namerno opt-OUT — star predpomnjen
    odjemalec brez njega ohrani natanko prejšnje obnašanje.
- **Javna lestvica NI enako preverjena kot pri `/napovej/`.** Ob vsakem
  pristanku `posljiRezultat()` v `igra.js` pošlje razdaljo na
  `POST /igra/rezultat` v `worker.js`; strežnik obdrži najboljši rezultat
  vsakega igralca (naključen id v `localStorage`, `wx-igra-igralec` — vzdevek
  `wx-igra-ime` je okras, ne identiteta), tako za **danes** (`igra:dan:<datum>`,
  TTL 60 dni) kot za **vse čase po koridorju** (`igra:rekord:<koridor>`, brez
  TTL — pravi rekord ne sme sam izginiti). `GET /igra/lestvica?obdobje=dan` oz.
  `?koridor=<id>` servira top 10; kartica `#pg-lb` pod igro (glej
  `build_body()`) ju izriše z zavihkoma. Ker je »Termika« čista klientska
  fizika brez izmerjenega dogodka, proti kateremu bi strežnik lahko preveril
  rezultat (drugače kot pri `/napovej/`, kjer se napoved oceni proti postaji),
  edino, kar `POST /igra/rezultat` preveri, je, da razdalja ne presega dolžine
  koridorja — namerna PODVOJITEV `konec_km` iz `igra/koridorji.json` v
  `IGRA_KORIDORJI_KM` (worker javne datoteke ne bere ob vsakem vnosu; če
  koridorje kdaj znova zgradiš z drugo geometrijo, popravi tudi tam). Stran to
  odkrito pove v FAQ, namesto da bi se delala varna.
- **`igra/igra.js` je ročno pisan** (ni generiran) in razdeljen na čisti
  MODEL (izvoženi `IgraModel` / `module.exports`) in prikazni del. Model je
  brez DOM-a prav zato, da ga lahko poganja `tools/test_igra.mjs` — 53
  trditev, med njimi ta, da **vreme res poganja razdaljo** (primerjava proti
  mrtvemu zraku) in da mediana jedra termike presega spuščanje med kroženjem.
  Testi tečejo v delavnem toku **pred objavo**; ob padcu se nivo ne objavi.
- `opis_dneva()` v generatorju in `dayRating()` v `igra.js` sta namerna
  podvojitev (Python piše stran, JS teče v igri) — **veji morata ostati
  usklajeni**, sicer igralec na strani prebere »soliden dan«, igra pa mu takoj
  zatem javi »nizek strop«.
- **Stran je celozaslonska** (`#pg-game`, `100svh`): `igra/igra.css` skrije
  glavo, nogo, ozadje in spodnjo navigacijo. Ni članek in naj tako tudi ne
  izgleda. Selektorji so pisani kot `body .selector`, ker se `blog.css` nalaga
  za `head_extras` in bi drugače prevladal.
- **Termin:** isti dvojni-cron + gate vzorec kot dnevna zgodba
  (`tools/igra_gate.py`, okno 5:00–12:00, lastno stanje
  `tools/.igra_state.json`), v `.github/workflows/padalci-forecast.yml`.
  Nivo mora biti gotov **pred 6:00**, ker ga takrat prebere dnevna zgodba, in
  objavljen do 7:00. Popoldne se ne sme več spremeniti — kdor je igral zjutraj,
  ne sme zvečer dobiti drugačnega stropa; če cron zgreši celo dopoldne, ostane
  včerajšnji nivo, ki ga stran označi kot nesvežega (🟡/🔴). **Od 19. 11. 2026 workflow sproži tudi worker** (`_cronDispatchScheduledWorkflows`,
  `force: "false"`, isti cron 4:10/4:40/5:10/5:40 UTC kot zgodba): GitHubov cron je namreč `padalci-forecast.yml` zaganjal šele ob 12:00–13:30 UTC, zunaj okna,
  in nivo od 14. 11. ni nastal (issue #1517). Okno ostaja 5:00–12:00; `tools/test_dispatch_force.py` zahteva `force: "false"` za vsak dispatch workflowa z vrati.
- Če je prejšnji nivo **že današnji** (jutranji tek je uspel, poznejši pa je
  našel Open-Meteo nedosegljiv), `rezervni_level()` tega ne sme označiti za
  zastarelega — glej opombo tam.
- **Dnevna OG kartica** (`tools/generate_igra_og.py`) je narisan profil
  današnjega koridorja s stropom, dvigi in mejniki — `og/igra/<datum>.jpg`,
  stare čez 14 dni pobriše sama, isto kot zgodbe in nevihtne karte. Datirano
  ime je namerno: Facebook si sliko za URL predpomni, zato bi stalno ime
  pomenilo, da vsak dan deli včerajšnjo. Riše se **v istem teku** kot nivo (in
  ne v svojem koraku), da slika in `og:image` na strani ne moreta biti iz
  različnih dni; ob manjkajočem Pillow ali napaki pade stran nazaj na splošno
  `og-image.jpg` in nivo se vseeno objavi.
- **Tema `IGRA` v `tools/generate_story_card.py`** (prioriteta 39) da igro na
  dnevno zgodbo, a **samo ob nosilnem dnevu** (dvig ≥ 1,7 m/s nad spuščanjem
  med kroženjem, strop ≥ 1600 m, brez megle in dežja) — vsakodnevna kartica bi
  bila oglas in bi imela isto usodo kot stare ARSO objave. Bere že zapisan
  `igra/nivo.json` in sprejme **samo današnji nivo iz žive napovedi**; če nivo
  še ni osvežen, tema tiho odpade in zgodbo dobi druga.
- `igra/igra.css` in `igra/igra.js` sta v `ASSETS` v
  `tools/update_asset_versions.py` in v `paths` v `asset-versions.yml`; stran
  je v `CORE` v `tools/seo_audit.py`.

## Igra 365-0 (`/365-0/`, 7. 11. 2026)

Ločen projekt (Vite + TypeScript, brez povezave z ostalim delom strani). **Izvorna koda je v `365-0-game/`** (svoj `CLAUDE.md`, `SPEC.md`, testi); `365-0/` je **generiran izhod gradnje**, ki ga zapiše `365-0-publish.yml` ob spremembi `365-0-game/**` na `main` -- ne urejaj ga ročno. Pages streže repozitorij kot datoteke, zato izvorna mapa ne more biti na istem URL-ju kot izhod. Obe mapi sta v `SKIP_DIRS` v `check_links.py` in `geo_audit.py`. Podatke (vreme 2016-2025) osveži `365-0-data.yml`.

- **Anonimno štetje iger** (8. 11. 2026): igra ob začetku in koncu igre pošlje `POST /365-0/stat` (`ev`, `mode`, `chase`, ob koncu `grade` in `rerolls`; `365-0-game/src/app/counts.ts`). Brez oznake igralca, brez IP v zapisu (IP je samo v KV števcu omejitve, 120/uro), strežnik hrani samo vsote za mesec v `COUNTER_KV` (`g365:YYYY-MM`). Vsote so **približne** (KV ni atomaren). Odjemalec pošilja **samo z `meteorec.si`** (`isLiveSite`), zato razvoj, e2e in predogledi ne onesnažijo števcev; v Nastavitvah ga igralec izklopi (`settings.counts`), zasebnost v igri to pove. Branje: `GET /365-0/stat?mesec=YYYY-MM` z `Bearer DELETE_SECRET` (isti zaklep po IP kot anketa). Namen je uravnoteženje (ali je tema pretežka, kje ljudje odnehajo: `start` proti `finish`, razporeditev ocen), ne sledenje. `G365_CHASES`/`G365_GRADES` v workerju sta namerna podvojitev `CHASE_IDS`/`GRADE_IDS`: preverja `tools/test_g365_stat.mjs` (v `parity.yml`, 3 mutacije). Nova tema ali ocena v igri = popravi tudi worker, sicer bo štetje zavrnjeno z 400.
- **Dnevna uganka »Kje je to bilo?«** (8. 11. 2026, `#/mystery`, `365-0-game/src/engine/mystery.ts`, `src/ui/screens/mystery.ts`): pravi dan vremena (najvišja/najnižja temperatura, nebo, veter, dolžina dneva), znan mesec, tri mesta; eno je pravo. Prvi namig je zastonj, vsak naslednji (prostovoljno ali po napačnem ugibanju) stane točko: 4 točke z enim namigom do 1 s štirimi, 0 po dveh napačnih. **Uganke so zgrajene vnaprej**: `scripts/lib/mystery.ts` iz istih surovih ERA5 odgovorov kot `world.v1.json` sestavi `public/data/mystery.v1.json` (400 dni od `MYSTERY_FROM`, ~88 kB, 17 kB gzip; piše ga `365-0-data.yml` skupaj z `world.v1.json`, **peskovnik surovih podatkov nima**). Uganka za datum je odvisna samo od datuma in podatkov (`makeRng('mystery', datum, poskus)`), zato daljša datoteka že objavljenih ugank ne spremeni; za datum zunaj datoteke se zaporedje ponovi (nikoli ne zmanjka). **Pravično**: pravo mesto se mora z dnevom ujemati (`ANSWER_MAX_MISFIT` 1,5 SD), napačni dve se morata jasno razlikovati (`DECOY_TIERS`: najprej ≥ 2,5 SD in ≥ 8 °C razlike od mesečnega povprečja, nato postopno blažje) in sta iz druge države kot pravo; če nobena stopnja ne dá dveh, generator pade (ne izmisli si uganke). Dolžina dneva se izračuna iz zemljepisne širine (`dayLengthMinutes`, deklinacija sonca, na nekaj minut natančno), ne iz podatkov. Razlaga na koncu kaže p10-p90 najvišje/najnižje temperature in delež deževnih dni za vsa tri mesta (`typ`). **Vreme je ERA5 za celico ~25 km, ne postaja**; igra to pove. Rezultat dneva se shrani sproti (`Stored.mystery[datum]`, tudi nedokončan, da osvežitev ne omogoči ponovnega ugibanja); končana uganka ohrani serijo dni (`completeDaily`). Anonimno štetje: `mode:"mystery"` (`start`/`finish`, `points` 0-4; worker, `tools/test_g365_stat.mjs`). Lahka različica (znan mesec); težja (brez meseca, samo s podatki in dolžino dneva) še ni narejena.
- **Vizualni sloj igre** (8. 11. 2026; vse ravno, brez gradientov in senc, po SPEC 6): (1) **trakovi na kartici mesta**: deset tankih trakov, eden za vsako shranjeno leto, razdeljen po tipih dni, urejenih zmaga, neodločeno, poraz za izbrano temo (`src/engine/strip.ts`, `year-strip` v `cityCard.ts`); uporabljajo razrede `day-*`, torej tudi vzorce za barvno slepoto. Trak je `aria-hidden`: isto pove besedilo o tveganju. (2) **Poudarna barva po temi**: `data-chase` na `<html>` (`App.render`, izbirnik na Home) nastavi `--accent`/`--on-accent` na barvo dneva, na katerem tema zmaga (`tokens.css`, konec datoteke); uganka vedno ostane zlata. Nova tema = nov `--on-day-*` in par v `PAIRS` v `scripts/lib/tokens.ts` (`npm run contrast`). (3) **Uganka z risanimi namigi** (`components/clueViz.ts`: razpon temperature, polnila za oblačnost/dež/sneg/veter, 24-urni krog z dnevom) in **pikčast zemljevid sveta ob koncu** (`canvas/worldmap.ts`, `engine/worldmap.ts`, `src/data/worldmask.json`: maska kopnega na mreži 3°, 120 × 54 celic, 6,7 kB). Masko je enkrat zgradil `scripts/world-mask/build.mjs` iz Natural Earth 110m (javna domena, prek paketa `world-atlas`; paketi niso odvisnosti igre), zapis je commitan. (4) **Koledar zadnjih 12 tednov v Statistiki** (`calendar()` v `progress-stats.ts`): dan je zapolnjen, če je končana dnevna igra katere koli teme ali uganka, zlat za oboje.
- **Statistika** (`#/stats`, `src/app/progress-stats.ts`) je izračunana iz shranjenega napredka v brskalniku (`daily`, `bestEndless`, `runs`), nič ne gre na strežnik.

## Zamudometer zbora Rečiški pobi (`/reciskipobi/`, 25. 11. 2026)

Zasebna šaljiva aplikacija zbora: vnos, kdo je zamudil, za koliko in zakaj, s predlogi izgovorov in kazni, »sramotnim zidom« in dnevnikom. **Ni povezana z vremenskim delom strani**: noindex, ni v `CORE`, sitemapu in `llms.txt`, ni povezana od nikoder, v `indexnow-bot.yml` je med izvzetimi (isti vzorec kot `/anketa-rezultati/`).

- **Geslo preverja strežnik, ne stran** (stran je javna datoteka, podatki so za workerjem): `worker.js` `/zbor/zamude` (GET), `/zbor/zamuda` (POST), `/zbor/izbrisi` (POST), vsi z `Authorization: Bearer <ZBOR_GESLO>`, primerjava `_safeEq()`. **Brez secreta `ZBOR_GESLO` je vse zaprto (503), nikoli odprto.** Nastavi: `wrangler secret put ZBOR_GESLO` (geslo izbere Filip, v repozitorij ne gre). Zaklep po IP: 10 napačnih gesel = 15 min (`zbor_fail:<ip>`), 60 vnosov/uro po IP. Geslo se v brskalniku hrani v `localStorage` (»Ostani prijavljen«) ali `sessionStorage`.
- Shramba R2 `feedback/zbor-zamude.json` (cap 3000, najnovejši prvi): `id, ts, kdo, datum, dogodek, minute, izostal, zakaj, kazen`. **Brez IP in user-agenta.** Poškodovane shrambe se ne prepiše (500). Na `zasebnost.html` NI opisano (stran je zasebna); zapisi vsebujejo imena članov in razloge, zato jih ne izvažaj javno.
- **Izgovor preverja postaja:** če razlog omenja dež, sneg, poledico, vročino, veter, nevihto ali meglo, stran iz javnega `/history.json` (samo ZUNANJA dnevna polja; dnevi z `src == "era5"` se ne štejejo) pokaže, ali dan to potrjuje (`PRAVILA` v `index.html`; pragovi so naši, groba presoja po dnevnih vrednostih, ne po urah). Za današnji dan verdikta še ni (postaja ga zapiše, ko se dan zaključi), dnevnik ga doda sam. Notranjih meritev stran ne sme brati (`test_privacy.py`, `test_zbor.mjs`).
- `ZBOR_DOGODKI` (worker) ↔ izbirnik `name="dogodek"` na strani je namerna podvojitev (`tools/test_zbor.mjs`, v `parity.yml`, 5 mutacij v `mutation_check.py`). Seznami izgovorov in kazni so samo v `index.html`.
- Ikona `icon.svg` → `icon-192.png`/`icon-512.png` (ročno, Chromium); `manifest.json` ima lasten obseg, da namestitev ne postane aplikacija Meteorec.
- **Polži (ocena zamude, 26. 11. 2026):** 1–5 po minutah (`zvezdice()`: ≤ 5, ≤ 15, ≤ 30, ≤ 60, nad 60 ali duh vaje), vsaka stopnja ima svojega polža (`#gz1`…`#gz5`: sprint, znoj, utrujen, speč, duh; i-ti v vrsti = i-ta stopnja). Ocena je izpeljana iz minut, zato velja tudi za stare zapise. Animacija (`.anim`, samo ob `prefers-reduced-motion: no-preference`) teče samo v hero kartici, na podiju, rezultatu in v razporeditvi: v dnevniku bi 3000 zapisov z animacijo trgalo telefon.
- **Kazenska blagajna:** cena zamude je odvisna od polža (`CENIK_C`: 50 / 100 / 200 / 300 / 500, **plača se v PIVIH, en evro = eno pivo** (28. 11. 2026, Filip): pol piva, 1 pivo, 2, 3 piva, 5 pivov; skupni zneski so v pivih (`fmtP()`: »1,5 piva«), na strani evrov ni), **izračunana, ne shranjena**; zapis hrani samo `placano` + `placanoTs`. `POST /zbor/placilo { ids (≤ 50), placano }` (isti Bearer, zaklep in omejitev kot ostalo); odjemalec ob novem zapisu ne more sam poslati `placano`. Pohvala ne more biti plačana. Zavihek »Blagajna«, v dnevniku gumb »Poravnano/Razveljavi«.
- **Pohvala za pravočasnost:** `tip: "pravocasen"` na `POST /zbor/zamuda` (minute 0, brez izgovora in kazni, en zapis na osebo, dan in dogodek). Serija »Železna točnost« (`serijaTocnosti()`): od zadnje vaje osebe nazaj do prve zamude; vaje brez zapisa osebe se ne štejejo, zato je merodajna samo, če se pravočasni res vpisujejo. Stari zapisi nimajo `tip` in so zamude (`jeZ()`).
- **Naslovi (Polž, Duh, Stalni gost, Lažnivec, Zlati pravočasnež, Železna točnost)** in grafi (točke po tednih, koledar 14 tednov, zamude po pevcih) so izračunani v brskalniku iz zapisov; »Lažnivec« šteje izgovore, ki jih postaja ovrže (`verdicts()`), zato čaka na `/history.json`. Barve stopenj 1–5 so ena ordinalna lestvica (`LVC`, preverjena z `validate_palette.js --ordinal` proti podlagi `#0d1610`); legenda ima besedilo, ne samo barvo. **Čiste funkcije (cenik, serije, tedni, dnevi) so v bloku `/*MODEL:START*/…/*MODEL:END*/` na strani**, `tools/test_zbor.mjs` jih izreže in preizkusi; nova čista funkcija gre v ta blok.
- **Prihajajoči termini (28. 11. 2026):** kartica »Prihajajoče« na vrhu zavihka Vpiši (do 6 terminov, najbližji prvi; današnji še šteje, pretekli ne) in vrstica »Naslednji: Nastop · jutri … · zbor ob 15:00« v hero. Termin = vrsta (isti `ZBOR_DOGODKI`), datum, **ura zbora** (ura, ko se dobimo; ne začetek nastopa), neobvezno kje (60 znakov) in opomba (140). Worker: `GET /zbor/dogodki`, `POST /zbor/dogodek`, `POST /zbor/dogodek-izbrisi`, isto geslo, zaklep in omejitev kot zamude; shramba je **ločena**, R2 `feedback/zbor-dogodki.json` (cap 200), da brisanje terminov ne more zadeti dnevnika. Datum ne sme biti v preteklosti (po ljubljanskem dnevu), en termin na datum + vrsto + uro, termini starejši od 14 dni se ob zapisu odrežejo. Današnji termin ima gumb »Vpiši zamude«, ki izpolni datum in vrsto v obrazcu. **`SEED` na strani je enkratni začetni vnos (nastop 29. 11. 2026, zbor ob 15:00)**: strežnik ga še ni imel, ker ga pri pisanju ni bilo mogoče vnesti (geslo zbora je samo pri Filipu); ko ga kdo doda prek obrazca (isti datum, vrsta, ura), ga strežniški zapis zamenja (`zlij()`), po datumu pa sam izgine; brisati ga ni mogoče in ni treba. Nov enkratni vnos prek `SEED` ne dodajaj: termini se vnašajo v aplikaciji. Test: `tools/test_zbor.mjs` (worker, model `prihajajoci`/`kdajBes`/`zlij`, izbirnik terminov ↔ `ZBOR_DOGODKI`), 8 mutacij `zbor: termin …`.


## Zadnja luč (`/zadnja-luc/`, 23. 12. 2026)

3D-grozljivka za odrasle: ena sama `index.html` (Three.js 0.170.0 s cdn.jsdelivr.net) in `viri/` (teksture in modeli Poly Haven, telesa MakeHuman, zvoki FSD50K; vse CC0).

- **Stran je nepovezana in `noindex`**, izvzeta v `indexnow-bot.yml`; ni v `CORE` in ne v sitemapu. Vsebuje nenadne prestrašitve in temo smrti, zato je ne povezuj z naslovnice ali z otroških strani brez Filipove odločitve.
- **Vreme:** `vremeIz()` bere samo zunanje vrednosti (`temp`, `windSpeed`, `precipRate`, `humidity`) iz `https://api.meteorec.si/current`, enkrat ob nalaganju in samo na meteorec.si. Brez odgovora igra sama izbere vreme noči.
- **Napredek** je v `localStorage`: `zadnja-luc` (število najdenih orožij, pred 23. 12. 2026 prižganih svetilk), `zadnja-luc-noc` (seme, težavnost, spomini, junak `j`), `zadnja-luc-uci`, `zadnja-luc-grafika3`. Stari zapisi morajo delovati tudi po posodobitvi.
- **Cilj in boj:** pet orožij ob svetilkah (`ORO`, `SV`), nato Gospodar gozda pred kočo (`gospodar()`), šele potem vrata ali klet. Junak je v `J` (`beriJ()` prenese tudi star zapis brez `j`), škoda v `rana()`, poškodbe igralca samo prek `rani()`.
- **Brez zamrznitve ob prvem prihodu pošasti:** ob nalaganju se trikrat izriše vse, kar je sicer skrito (tudi orožja, lačni in volna v sobah). Nov material ali model mora biti takrat v sceni, sicer se senčilnik prevede sredi igre.
- Razpored noči je odvisen od semena (`naredi(seme, tez)`). Ob spremembi mest za petrolej preveri, da trakovi ne vodijo čez potok ali most: na takem mestu igralec obtiči.
