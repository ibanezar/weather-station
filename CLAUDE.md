# Meteorec — navodila za delo z blogom

## NIKOLI ne objavljaj meritev iz hiše

Postaja poleg zunanjih meri tudi **notranjo temperaturo in vlago**. To je
Filipova zasebna stvar in ne gre ven — ne v članek, ne na stran, ne v
objavo na FB/IG. Nobene izjeme.

Kje je to zarezano (če dodajaš nov vir ali odjemalca, zareži tudi tam):

- `worker.js`, `/ecowitt-current` — blok `indoor` se izbriše pri viru, tako
  da ga noben odjemalec sploh ne dobi.
- `tools/generate_daily_post.py`, `fetch_current()` — blok se izbriše še
  enkrat, ker gre cel odgovor v `call_claude()` kot `trenutne_razmere` in bi
  model o njem pisal, če bi ga videl.
- `app.js`, Ecowitt kartica — notranjih meritev ne prikazuje.
- `tools/generate_story_card.py`, `fetch_current()` — blok se izbriše, ker gre
  kartica na FB/IG zgodbe; na njej sme biti samo zunanja temperatura.

Zgodilo se je 30. 7. 2026: dnevni članek je objavil notranjo temperaturo in
občuteno temperaturo v hiši, ker je surov Ecowitt odgovor romal naravnost v
model. Odstavek je odstranjen, obe zarezi sta postavljeni.

**Dopolnitev 29. 10. 2026:** `test_privacy.py` zdaj pregleda **vse** javne datoteke v repozitoriju (ne samo seznama) za ključe `indoor`/`tempinf`
in za besedilo z meritvijo iz hiše (»notranji senzor«, »v hiši … 25 °C«), ter preverja, da worker od Ecowitta sploh ne zahteva `indoor` (tudi
`/ecowitt-history`). Pri tem je našel članek iz julija (`blog/vroc-julijski-dan-…-0712.html`), ki je navajal izmerjeno notranjo temperaturo in vlago
(pred pravilom z 30. 7.); odstavek je odstranjen. Nasvet (»notranja temperatura naj bo 24 °C«) ni meritev in ni prepovedan.

**Ključi postaje niso v kodi (22. 12. 2026).** `EW_APP`, `EW_API`, `EW_MAC` (in neobvezni `WU_KEY`) so samo skrivnosti v Cloudflaru
in GitHubu, ker je repozitorij javen, z njimi pa se notranje meritve preberejo mimo vseh zarez. Ne vračaj rezervnih vrednosti v kodo;
`test_privacy.py` jih zavrne, `deploy-worker.yml` se brez skrivnosti ustavi. Odjemalci berejo `api.meteorec.si/current` in `/hourly`
(z lastnim User-Agent, privzeti Pythonov dobi 403). Navodila: `docs/nastavitev-skrivnosti.md`, razdelek 3.

**To preverja stroj** (od 1. 10. 2026): `python3 tools/test_privacy.py`, workflow
`privacy.yml`. Test požene pravi `worker.js` z lažnim Ecowittom in Varpoljem, ki
vrneta blok `indoor`, in preveri, da ga ne vrne nobena javna točka; da ga režejo
Python odjemalci (`fetch_current()`); da noben **nov** odjemalec `/ecowitt-current`
ni dodan brez zareze (seznam `KNOWN_CLIENTS` v testu); in da javne datoteke ne
omenjajo `indoor`. Ko dodaš nov vir ali odjemalca, ga dodaj v test. Prvi zagon je
našel, da korenska kopija `generate_daily_post.py` (ne teče v nobenem workflowu)
bloka ni rezala; zdaj ga.

## Rečica: vedno »na Rečici«

Rečica ob Savinji je **»na Rečici«**, nikoli »v Rečici« (Filipovo pravilo, 2. 1. 2027). Velja **povsod**: članki, strani, naslovi, metapodatki, kartice in slike,
objave na FB/IG, obvestila, e-pošta, koda, dokumentacija in odgovori v seji. V naštevanju drugi kraj dobi svoj predlog: »na Rečici in v Mozirju«.
Ime kraja, sestavljeno v kodi (`'v ' + kraj`), mora za Rečico dati »na«, za druge kraje ostane »v«.

Preverja `python3 tools/test_na_recici.py` (`--write` popravi), workflow `na-recici.yml` ob vsakem PR, pushu na `main` in enkrat na dan. Test vidi samo
besedilo: v slikah in dinamično sestavljenih nizih napake ne ujame.

## Lektura je OBVEZNA za vsak članek

Vsak blog članek — ne glede na to, ali ga generira avtomatika ali je napisan
ročno v seji — mora pred koncem dela skozi lekturo:

- Samodejni članki (dnevni, mesečni, storm-watch): lektura je vgrajena v
  `tools/generate_daily_post.py` (`call_lektor`).
- Ročno napisani ali naknadno urejeni članki: po objavi na `main` obvezno
  poženi workflow **"Lektura obstoječih objav"** (`lektura.yml`) z inputom
  `slugs=<slug članka>`. Workflow popravke sam commita na `main`.

**Workflow `lektura.yml` je IZKLOPLJEN od 2. 10. 2026** (Filipova odločitev):
API ključ nima dobroimetja (»credit balance is too low«) in je vsak tek padel.
Posel je v `if: ${{ false }}` — ročni zagon se preskoči. Dokler ga Filip ne
vklopi, ga ne poganjaj in ga ne vklapljaj sam. Izklopljena je tudi **vgrajena
lektura** v generatorjih: `LEKTURA_VKLOPLJENA = False` v
`tools/generate_daily_post.py` — `call_lektor()` (skozi gre vsak generator)
API-ja ne kliče in vrne članek nespremenjen. Ponovni vklop: obe stikali nazaj.

Lektor preverja slovnico, slog, interno konsistentnost in — posebej pomembno —
anglicizme/kalke (dobesedni prevodi, prekomerni trpnik, angleški narekovaji,
vezaj namesto pomišljaja).

`tools/lektor_existing_posts.py` po dejansko apliciranih popravkih zapiše tudi
`dateModified` v JSON-LD in `updated` v `blog.json` (prek `touch_existing()`) —
prej je lektura besedilo spremenila, shema pa je še naprej trdila, da je stran
nespremenjena od objave (najdeno pri GEO pregledu, popravljeno 2. 9. 2026).

## Objava člankov

- **Pred pisanjem ali urejanjem besedila (članek, FB/IG, kartica, odgovor na komentar) preberi `docs/slog-pisanja.md`** in upoštevaj razdelek »Preverjanje pred objavo«: naslov ≤ 60 znakov, zapis ure in števk po Pravopisu, vejice, anglicizmi, napoved cela števila / meritev z decimalko. Filipove popravke dodaj v seznam napak v vodniku.

- Vse izpeljane datoteke (blog.json, blog/index.html, sitemap.xml,
  blog/rss.xml, blog/tema/*, blog/related.json, OG slika) ureja
  `wire_all()` iz `tools/generate_monthly_post.py` — nikoli ročno.
- **Fiksni del `sitemap.xml` je `CORE` iz `tools/seo_audit.py`** — ne seznam v
  `rewrite_sitemap_and_index()`. Seznama sta bila nekoč dva in sta se razšla:
  podstrani gobarske napovedi so bile samo v `CORE`, zato jih je vsaka objava
  članka (ki sitemap prepiše na novo) pobrisala, nedeljski `seo-audit.yml` pa
  vrnil — 13 strani je bilo večino dni v nobenem sitemapu. Popravljeno
  17. 8. 2026; **ne uvajaj drugega seznama ključnih strani**.
- Po objavi na `main` pošlji IndexNow ping (glej korak v `daily-post.yml`).
- Dnevni članki gredo prek sistema jutranjih predlogov: cron pripravi tri
  predloge, Filip po e-pošti izbere, klik sproži objavo (`daily-post.yml`).
  **Od 2. 10. 2026 IZKLOPLJENO** (Filipova odločitev, API ključ nima
  dobroimetja): vsi trije posli v `daily-post.yml` imajo `if: false && (...)`,
  zato ni ne predlogov ne članka. Ne vklapljaj sam; za vklop odstrani `false && `.
  Iz istega razloga je izklopljen `makro-daily.yml` (makro objave, osnutek piše
  Claude): `if: ${{ false }}` na poslu `publish`.

### `<title>` ne sme čez 60 znakov

Google daljše naslove odreže, Semrush javi »too much text within the title
tags«. Zato gre vsak `<title>` skozi `seo_title()` iz
`tools/generate_monthly_post.py` — **novi predlogi in generatorji naj ga
uporabijo enako** (`<title>{seo_title(title)}</title>`, drugi argument je
pripona, npr. `" | Meteorec, Rečica ob Savinji"`).

Funkcija skrajša **samo title tag** — naslov članka (h1, `og:title`, JSON-LD,
`blog.json`) pusti nedotaknjen, ker se ta objavlja tudi na FB/IG in ga lektor
po pravilu ne spreminja. Vzame najbogatejšo različico naslova, ki se še
prilega (cel naslov → brez oklepajskega dodatka → do dvopičja/pomišljaja), in
pripono doda le, če po tem ostane pod mejo.

Modelu je meja 60 znakov povedana že v pozivu (`generate_daily_post.py` in
`generate_daily_proposals.py`), tako da so naslovi praviloma dovolj kratki že
ob nastanku; `seo_title()` je varovalka za ostalo.

### Uporaba vsebine s strani tretjih (12. 10. 2026)

NaDlani.si je 10. 10. 2026 objavil članek z grafi, ki prevzemajo naše parametre (okna zamikov, temperaturni
trapezi po vrstah; koda je napisana na novo), kot vir pa navedel »Meteorec, Facebook« brez povezave. Zato imajo
ročni gobarski članki pod besedilom vrstico »Uporaba vsebine« (povzemanje samo z navedbo avtorja in povezavo,
za prepis ali vdelavo grafov vprašajte). **Nov ročni analitični članek jo dobi tudi.** Samodejni generatorji je
nimajo. Dokaz o prvenstvu: datum objave v `blog.json` in git zgodovina.

## API na api.meteorec.si, workers.dev se ukinja (15. 12. 2026)

15. 12. 2026 je ena tuja naprava (televizor, brskalnik Opera/OMI) vsako 1–2 s naložila staro kopijo naslovnice in naredila ~2000 zahtev na minuto na worker (zadnjih 30 dni 29 M zahtev, 19 M plačljivih).
Naprave ne ustavi nič, kar je v naši coni: strani z meteorec.si ne prenaša (cona je videla ~5 zahtev na minuto), zato je ne doseže ne preusmeritev televizorjev na `/tv/` v `index.html`, ne varovalka pred zanko v `app.js`, ne WAF pravilo.
Klici gredo na `workers.dev`, ki je zunaj cone: tam ni WAF-a in omejitve hitrosti, plačljiva pa je vsaka zahteva, tudi zavrnjena.

- **Faza 1 (narejeno 15. 12. 2026):** `wrangler.toml` `routes` ima `api.meteorec.si/*`; v coni je proksiran DNS zapis `api` (AAAA `100::`), brez njega ime ne obstaja. Vsi klicatelji (`app.js` `PROXY`, strani, generatorji, orodja, delovni tokovi, 120 datotek) kličejo `https://api.meteorec.si`.
  **Nova koda uporabi `api.meteorec.si`, ne `workers.dev`.** `workers_dev = true` ostane do združitve faze 2 (glej spodaj). `app.min.js` in paket `365-0/` zgradita njuna delovna toka.
- **Faza 2 (15. 12. 2026, PR #1850):** `wrangler.toml` ima `workers_dev = false` (komentar prepisan), `tools/test_tv_api.mjs` zahteva `false`, route `api.meteorec.si/*` in `meteorec.si/tv-api/*` ter da `tv/tv.js` nima naslova workers.dev v kodi; `docs/premium-setup.md` in `docs/nastavitev-skrivnosti.md` kažeta na `https://api.meteorec.si`. `tv/tv.js` nima vira na workers.dev (viri: `meteorec.si/tv-api`, `api.meteorec.si`). **Odločitve pred združitvijo (Filip, 15. 12. 2026):**
  (a) dnevnik Query Builderja (vzorec ~25 s) je pokazal samo eno napravo na workers.dev: televizor z brskalnikom Opera TV (OMI/4.21.2.50) iz Maribora, ki vsake nekaj sekund naloži staro kopijo naslovnice (poti `nowcast`, `radar-cells.json`, `strele-zgodovina.json`, `crnivec-drsi` …, ki jih `/tv/` ne kliče). `/tv/` workers.dev ne uporablja;
  (b) Paddle: Filip pravi, da ga nihče ne uporablja, webhook zato NI preklopljen na `https://api.meteorec.si/premium/webhook`. Če se plačila kdaj vklopijo, mora biti webhook na api;
  (c) stare povezave v že poslanih e-poštah (potrditev/odjava blog-subscribe, potrditev/odjava `tedenski`, izklop opozoril Premium) so na workers.dev in po ukinitvi ne delujejo: **sprejeto, brez preusmeritve** (workers.dev ni v naši coni, preusmeritve tam ni mogoče postaviti). Nove e-pošte so na api, ker worker povezave gradi iz `url.origin`, vsi klicatelji pa kličejo api. Kdor se ne more odjaviti, naj piše; Filip ga odstrani ročno iz seznama v R2 (`subscribers/*.json`).
  Vdelave značke Črnivec pri tretjih (`/crnivec/znacka.svg`) in morebitne neznane porabnike pokaže isti Query Builder.
  **Preverjanje po združitvi** (po objavi `deploy-worker.yml`): workers.dev `/health` vrne 404 ali napako 1042; `https://api.meteorec.si/health` vrne 200; naslovnica in `/tv/` delujeta (podatki, radar, ploščice); število zahtev v 24 h na kartici `weatherireica1` pade z izhodišča 924,1 k (cilj pod ~330 k na dan; da zahteve na ukinjen workers.dev niso zaračunane, ni potrjeno). Če TV še kliče workers.dev, bo njegova napaka vidna v nogi (`tv.js` izpiše vzrok po virih).
  **Povratek:** `workers_dev = true` v `wrangler.toml` in ponovna objava prek `deploy-worker.yml`. Samo stikalo v nadzorni plošči ne zdrži: naslednja objava ga povozi z vrednostjo iz datoteke.
- Ker `api.meteorec.si` leži v coni, lahko tja postaviš WAF ali omejitev hitrosti (npr. po User-Agent), preden zahteva pride do workerja.

## Lokalni slogovni pregled (`tools/lektura_scan.py`, 30. 10. 2026)

Ker je `lektura.yml` izklopljena, `python3 tools/lektura_scan.py [-v] [--md POROČILO]` brez API-ja najde verjetne slogovne pasti iz `docs/slog-pisanja.md`: odstotek in enota brez presledka
(`52,6%`, `33,6°C`), decimalna pika, ura z dvopičjem (`ob 8:04`), ravni narekovaji `"…"` in `„…”`, vezaj namesto pomišljaja, vezaj v obsegu (`18-19`), podvojena beseda, števniki, znani anglicizmi.
**To ni lektura**: pravila najdejo kandidate (npr. »je je« je pravilno), odločitev je človekova. Prvi pregled (161 člankov, 125 mest): `docs/lektura-scan-2026-10.md`. Objavljenih člankov se
ne popravlja na debelo (datum objave, FB/IG, shema); popravek posameznega članka gre skozi `touch_existing()`. Pravila preverja `tools/test_lektura_scan.py` (v `parity.yml`).
Narekovaji „…“ so pravopisno dovoljeni, vodnik predpisuje »…«: pravilo je samo informativno.

## Avtorizacija končnih točk (30. 10. 2026)

`tools/test_worker_auth.mjs` (v `parity.yml`, 8 mutacij) zaklene: sync ključ `/premium/data`, Paddle podpis `/premium/webhook` (503 brez skrivnosti, 401 brez/s tujim podpisom, naročnina samo po veljavnem),
žeton in potek naročnine, admin skrivnost z zaklepom po IP (`/premium/subscribers`, `/gallery/pending`, moderacija poročil), skrivnosti `/push/send`, `/blog-subscribe/notify`, `/gobe/alarm-notify`.
Vse primerjave skrivnosti gredo skozi `_safeEq()` (konstanten čas). **Ni narejeno:** preverjanje `ts` pri Paddle webhooku (ponovitev ujetega zahtevka bi naročniku samo podaljšala rok; zavrnitev
legitimnega ponovnega poskusa bi pomenila plačilo brez dostopa), omejitev `/ai-debug` (javno bere ARSO) in `/debug-headers`. Časovna vrata brez testa so zdaj pokrita s `tools/test_gates_daily.py`.

## Navedba vira ARSO (29. 10. 2026)

Pogoji ponovne uporabe (`meteo.arso.gov.si/uploads/meteo/help/sl/copyright.html`, 14. člen ZDMHS): kdor objavi ali povzame ARSO informacije, navede »Vir: Agencija Republike Slovenije za okolje« ali »Vir: ARSO«.
Formulacija »Javne informacije Slovenije«, ARSO - met iz neuradnih ovojev ni predpisana. Vrstica z virom je zdaj tudi na `/tocnost-napovedi/`, `/test-napovedi/` in `/meteogasilec/vodotoki/`; `tools/test_arso_vir.py` (v `parity.yml`) zahteva navedbo na straneh s podatki ARSO -- novo tako stran dodaj v `PAGES`.

## Test usklajenosti namernih podvojitev (`tools/test_parity.py`)

Dokument na ducatu mest pravi »če spremeniš eno, spremeni drugo«. Od 1. 10. 2026
to **preverja stroj**: `python3 tools/test_parity.py` (workflow `parity.yml`, teče ob
spremembi katere od kopij; ~5 s). JS funkcije se s pomočnikom `tools/_parity_js.mjs`
**izrežejo iz pravih datotek** (`app.js`, `worker.js`, `gasilec.js`, `igra.js`,
`napovej.js` in iz že generirane strani `crnivec-site/index.html`,
`gobarska-napoved/index.html`) in poženejo na istih vhodih kot Python kopija — test
torej ne primerja kopije v testu, ampak kodo, ki jo dobi bralec.

Pokriva: FWI (app.js ↔ gasilec.js ↔ gasilec_model.py), stanje vodomerne postaje po
pragovih ARSO, poledica/vozišče/ura/povzetek termina/meja sneženja/FNV-1a/besedila
»Črnivec pravi« (generirana stran ↔ `winter_engine.py`, `generate_crnivec_page.py`),
točkovanje `/napovej/` (worker ↔ napovej.js) in prag mokrega dne (tri mesta),
konstante workerja (`IGRA_KORIDORJI_KM`, `CRN_IGRA_MIN_S`, `KOLICINE`), pragove
gobarskega indeksa, nevihtno karto (obris, mreža, mesta, barve, stopnje), 16 smeri
vetra in LZW dekoder strel, oceno dneva v Termiki (`opis_dneva` ↔ `dayRating`),
stavek »Naslednjih 6 ur« in umeritev DRSI po uri, konstante in izbiro cone v znački
`/crnivec/znacka.svg`, agrometeo (fenološke stopnje hmelja, ročni status IHPS, GDD poljščin,
primernost za bolezni), pragove opozoril na telefon proti besedilu na strani, meje pragov »Opozori vnaprej« (`FC_THR_LIMITS`, worker ↔ app.js), starost
meritve DRSI in oznake dni.

- **Nova namerna podvojitev = nov `@test`.** Ko v dokument zapišeš »če spremeniš
  eno, spremeni drugo«, dodaj tudi preizkus v `test_parity.py`. Brez njega je
  opomba samo upanje.
- Test JS bere iz **generirane strani** za Črnivec/gobe. Ko spremeniš predlogo v
  generatorju, regeneriraj stran (ali isto spremembo ročno prenesi v committano
  stran), sicer test še vidi staro kopijo.
- **Mutacijski preizkus** (`tools/mutation_check.py`, `mutation-check.yml`, ročno/mesečno, ~6 min):
  vnese 90 majhnih napak (prag, konstanta, obrnjen pogoj, odstranjena varovalka) in preveri, da
  PRIPADAJOČI test pade — `test_parity`, `test_gates`, `test_stale_inputs`, `test_storm_verify`,
  `test_lightning_logger`, `test_freshness`, `test_precip_snapshot`, `test_valley_profile`,
  `test_privacy`. Prvi zagon (1. 10. 2026): 60/65 ujetih, **5 preživelih = 5 lukenj v testih**
  (povzetek ni preverjal vrstnega reda vnosov, kontingenca mejne ocene, mejni primeri profila),
  vse zapolnjene → 65/65. Nov test ali nova varovalka = nova vrstica v `MUTACIJE`; mutant, ki
  preživi, je ali luknja v testu ali ekvivalenten mutant (odveč varovalka) — oboje popravi.
  Skript poganja teste z `python -B` in briše `__pycache__`: mutacija enake dolžine v isti sekundi
  (npr. `LATE_END = 20` → `24`) je sicer pustila veljaven mutiran `.pyc` in naslednji tek je padel brez razloga.
- Znana, namerno neizenačena zaokroževanja: Python `round()` zaokroži x.5 na sodo,
  JS `Math.round` navzgor. Test se jim izogne z vhodi (padavine v korakih 0,1 mm,
  popravek meritve s sodimi desetinkami) ali toleranco ±1 (barve na karti).
- Znana, nepopravljena razlika: `_napovejSkupaj()` v workerju ob manjkajoči ENI
  temperaturi ne oceni (null), `oceni()` v napovej.js oceni po preostali. V praksi
  nedosegljivo (igralec odda obe, `forecast_verification.json` ima obe meritvi).

Prvi zagon (1. 10. 2026) je našel tri prava razhajanja, vsa popravljena:
1. **FWI pri DMC = DC = 0** (mraz po močnem dežju): Python je vrgel
   `ZeroDivisionError` (generator `/meteogasilec/` bi ob taki zimski noči padel), JS
   je tiho vrnil `NaN`. BUI je zdaj 0 v vseh treh kopijah.
2. **`groundTempLive()` na crnivec.si in /lipa/** je pri vetru > 20 km/h izgubil
   preostali sevalni primanjkljaj (linearna ekstrapolacija + zareza pri 0 namesto
   krajne vrednosti 0,15 kot `interp()` v `winter_engine.py`): živa ocena poledice
   je bila do 0,45 °C preveč optimistična.
3. **Termika: vrstni red vej** `opis_dneva()` (nizek strop pred dežjem) se je razlikoval
   od `dayRating()` (dež pred nizkim stropom): ob dežju in nizkem stropu je stran
   pisala eno, igra drugo.

## Razvoj

- Razvoj na seji veji, merge v `main` prek PR; `main` je produkcija
  (GitHub Pages + auto-deploy Cloudflare workerja ob spremembi worker.js).
- **Veja po squash merge-u:** ob naslednjem delu začni z `git checkout -B <veja> origin/main`; remote veja ima še stare commite, zato push zavrne (»fetch first«). Ne force-pushaj: `git fetch origin <veja> && git merge -s ours --no-edit FETCH_HEAD` obdrži trenutno drevo.
- **Konflikt v datoteki, ki jo pišejo boti (`index.html`, `history.json`, `*.min.*`)** ob združevanju `main` v vejo: vzemi `main` (`git checkout --theirs`/`origin/main`), nato ponovno zgradi svoje spremembe. Z vzetjem veje (`--ours`) squash povozi jutranji commit bota (19. 11. 2026: kartica »Včeraj rekord za …« je ostala na 17. 11.). Po taki združitvi poženi `inject_record_watch.py` in `generate_daily_fact.py` ali počakaj na `update-history.yml`.
- **Po mergu spremembe generatorja strani vedno takoj ročno poženi workflow,
  ki stran zgradi** (`workflow_dispatch` na `main`, npr. `zima-forecast.yml`
  za crnivec.si in `/zima/`) — Filip želi spremembe videti takoj, ne šele ob
  naslednjem cronu. Pred tem preveri, da je ponovni tek isti dan varen
  (npr. snežna odeja v `winter_engine.py` se drugič isti dan preskoči).


## Skilli po področjih (naloži pred delom na področju)

Podrobna pravila so od 18. 12. 2026 razdeljena v skille (`.claude/skills/<ime>/SKILL.md`; prej so bila vsa v tem dokumentu). **Pred spremembo česarkoli iz področja najprej naloži ustrezni skill** (orodje Skill); brez tega manjkajo pasti, ki jih ta dokument ne ponavlja. Nov razdelek o posebnem področju dodaj v ustrezen skill, ne sem; sem sodijo samo pravila, ki veljajo povsod.

| Skill | Področje |
|---|---|
| `fb-ig-objave` | Objava člankov, zgodb in kartic na Facebook/Instagram (post_to_facebook, post_to_instagram, kratke povezave i/<koda>, dnevna zgodba 6:00, st |
| `snegofili` | Stran /snegofili/ (lov na sneg po Alpah, kamere, Windy, Po svetu, Powder Tracker, opozorila, sezona). |
| `zima-sneg` | Zimske strani in sneg: /zima/*, meja sneženja, žled, poledica, snežna karta, vreme v gorah, zimska opozorila na telefon, dežemer in taljenje |
| `nevihte-arso` | Nevihte, toča in opozorila ARSO: /nevihte/, nevihtna karta (WX-STORMMAP), poročila o neurjih, poročila in ugibalnik snega/zmrzali, kalkulato |
| `crnivec` | Črnivec in Lipa (crnivec.si, DRSI postaja, vozišče/poledica, igra Čez Črnivec, push opozorila, zapore NAP). |
| `sonce-dolina-varpolje` | Sonce v dolini, jutro v dolini (obzorje, DEM, prvi žarek) in sosednja postaja Varpolje IREICA7 (dolinski dvoboj, dolinski profil), Prvo sonce leta (/prvo-sonce/), Kraji brez sonca (/brez-sonca/). |
| `mtr-model` | Lasten napovedni model MTR (MOS), živa osvežitev, veter, MTR sneg, zmrzal, kartica MTR, Test napovedi (/test-napovedi/), /tocnost-napovedi/, |
| `modelske-karte` | Modelske karte, primerjava modelov (/primerjava-modelov/), WeatherNext 3 (/weathernext/), sinoptika/stratosfera/indeksi/prah (atmos_*), last |
| `gobe` | Gobarska napoved, model gob (gobe_model.py, species_rules.yaml), baza vrst, kalkulator valov, opažanja, gobji alarm, detektiv, MeteoGobar. |
| `naslovnica-css-performanca` | Hitrost naslovnice: kritični CSS (critical_css.mjs), odloženi GTM, Inter podmnožica, CLS, INP, lenii paket app-lazy, preprost/napredni pogle |
| `naslovnica-podoba` | Podoba naslovnice in hero kartice (hero B, žetoni, tipografska lestvica, barvna skala temperature, hitra vprašanja, graf Danes, ploščice, ik |
| `meritve-prikaz` | Prikaz meritev na naslovni in pristajalni: WX-STATIC, junaška kartica padavin, moja opozorila (push vnaprej), lasten radar, vrsta padavin ob |
| `worker-cloudflare` | Cloudflare worker in meje: Workers Paid meje, javni vnosi in omejitve po IP. |
| `seo-geo` | SEO/GEO: smart rutina (hub strani, /novosti/), slovar pojmov, sezonski vodič, GEO audit, /podatki/ + Zenodo, izgled /tocnost-napovedi/, GSC/ |
| `delovni-tokovi` | Zanesljivost delovnih tokov: zelena kljukica ni dokaz, GitHub cron zamuja ure, časovna vrata (gate), varuh svežine REGISTER, dimni test, /he |
| `blog-clanki-posamezni` | Že objavljeni ročni članki in njihovi generatorji (smrdljivci, slana in gobe, 16 noči, prvi vikend po dežju, zimski članki, sneg dolina/gore |
| `strani-vsakdan` | Strani »vreme za …« (astma, migrena, sklepi, ADHD, vrtnarji, kolesarji, čebelarji, ribolov, psi), agrometeo, strani po zamisli 18. 11. (adve |
| `igre-termika-365` | Igre na strani: Termika (/igra/), 365-0 (/365-0/, 365-0-game/), Zamudometer zbora (/reciskipobi/). |
| `podjetja-gasilec-tv-kamera` | Stran za podjetja (/podjetja/), MeteoGasilec (/meteogasilec/), TV prikaz (/tv/), vremenska kamera (cam-worker/, cam/, časovni zdrs), anketa. |
| `jezkov-kviz` | Ježkov kviz (jezkov-kviz/, izakov-kviz/): kviz za otroka, risanje, pisanje, branje, igre, zaklep z geslom, časovna omejitev, PWA. |

## Dostopnost podstrani (23. 12. 2026)

- Vsaka stran ima `<main>` (članek `<article role="main">`, ker `blog.css` rabi `.wrap > article`) in povezavo »Preskoči na vsebino«. Doda ju `add_landmarks()` iz `tools/landmarks.py`: kliče ga
  ovoj `page_shell()` (SEO in smart rutina), `wire_all()` (vsak blog članek) in strani tem. **Nov generator z lastno predlogo ga pokliče tudi**; objavljene strani popravi `python3 tools/landmarks.py --write`.
- V skupnih slogih ni pisave pod 12 px (izjema: besedilo v SVG). Povezave in gumbi so visoki vsaj 24 px. Preverja `tools/test_landmarks.py` (v `parity.yml`).
