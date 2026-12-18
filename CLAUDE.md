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

**To preverja stroj** (od 1. 10. 2026): `python3 tools/test_privacy.py`, workflow
`privacy.yml`. Test požene pravi `worker.js` z lažnim Ecowittom in Varpoljem, ki
vrneta blok `indoor`, in preveri, da ga ne vrne nobena javna točka; da ga režejo
Python odjemalci (`fetch_current()`); da noben **nov** odjemalec `/ecowitt-current`
ni dodan brez zareze (seznam `KNOWN_CLIENTS` v testu); in da javne datoteke ne
omenjajo `indoor`. Ko dodaš nov vir ali odjemalca, ga dodaj v test. Prvi zagon je
našel, da korenska kopija `generate_daily_post.py` (ne teče v nobenem workflowu)
bloka ni rezala; zdaj ga.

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

## Objava na Facebook in Instagram

Vsak nov članek, ki ga `wire_all()` zapiše v `blog.json`, se samodejno objavi
tudi na FB strani in IG računu Meteorec — vklopljeno v vseh petih
objavljalnih workflowih (`daily-post.yml`, `monthly-post.yml`,
`storm-watch.yml`, `arso-newsjack.yml`, `invasive-watch.yml`), kot zadnja
koraka po uspešnem push-u na `main` (`continue-on-error: true`, da napaka na
FB/IG ne podre objave članka).

- **`tools/post_to_facebook.py`** — Graph API, najprej `/photos` (OG slika +
  caption + link), ob napaki fallback na `/feed` (samo link). Besedilo objave
  je prilagojeno tipu članka glede na predpono sluga (glej `PREFIXES` v
  skripti).
  **Od 2. 10. 2026 je privzeta objava LINK objava (`/feed` + `link`), ne več OG
  slika s povezavo v prvem komentarju** (`FB_POST_MODE=photo` vrne staro vedenje;
  ob napaki linka skript sam pade na sliko). Razlog so podatki strani (Meta
  Business Suite, 2. 7.–1. 10.): objave z linkom 5–15 % klikov na doseženo osebo
  (20 klikov pri dosegu 137), slika + link v komentarju < 1 % pri podobnem dosegu;
  od 17. 8. je bilo klikov na povezavo nič. Vzorec je majhen (4 link objave) —
  če se pokaže drugače, vrni. Povezava ima `utm_source=facebook&utm_medium=social
  &utm_campaign=<tip>`; kratke povezave `i/<koda>` imajo v ciljnem naslovu
  `utm_source=instagram` (canonical ostane čist), da GA4 ne šteje FB/IG kot
  »Direct«. Pred objavo skript pogleda zadnje objave strani in **preskoči članek,
  ki je že objavljen** (3 dni; best-effort, `FB_FORCE=1` v `social-repost.yml`
  ga izklopi). Test: `tools/test_social_post.py` (v `parity.yml`).
- **Workflow ne sme objaviti »zadnjih N člankov s predpono«, samo NOVE.**
  `invasive-watch.yml` je vsak ponedeljek znova objavil `invazivka*` (5 zadnjih iz
  `blog.json`) — isti dve objavi tedenskega pregleda šestkrat, vse z dosegom 1–2.
  Zdaj posname `blog.json` pred generiranjem in `tools/new_slugs.py` vrne samo
  slugi, ki jih prej ni bilo. Isto načelo za vsak nov workflow.
- **Doseg na FB (podatki 2. 7.–1. 10. 2026):** ~9 od ~75 objav je naredilo ~78 %
  ogledov; samodejne predloge (nevihtna karta, ARSO, Invazivke-alarm) so imele
  doseg 1–2. Zmagale so objave z napisanim uvodom s konkretno številko (gobe po
  dežju, podatkovne zgodbe o dolini, napoved z neobičajnim podatkom). Sledilcev
  je bilo +19 v 93 dneh. Stran je torej distribucija, ne kanal rasti — promet iz
  družbenih omrežij (24 % sej v GA4) gre večinoma mimo strani.
- **`tools/post_to_instagram.py`** — Instagram Graph API, dvostopenjsko
  (`/media` container → `/media_publish`). Uporablja isto OG sliko.
- **`tools/short_links.py`** — kratke povezave `meteorec.si/i/<koda>`.
  Instagram povezave **nikjer** ne naredi klikabilne (ne v podpisu, ne v
  komentarju; API ne pozna nalepke s povezavo v zgodbah) — klikabilna je samo
  povezava v bio. Bralec jo mora pretipkati, zato gre v prvi komentar kratka
  koda in ne polni URL članka (čez 70 znakov). Strani `i/<koda>.html` (meta
  refresh + canonical + `noindex`) in preslikavo `i/index.json` piše
  `wire_all()` — **izpeljano, ročno se ne ureja**; `--backfill` naredi kode za
  vse članke iz `blog.json`. Koda je izpeljana iz sluga (sha256) in se ob trku
  podaljša, zato je merodajen `i/index.json` (`lookup()`), ne izračun. Objavljena
  koda se ne spreminja. V sitemap preusmeritve ne gredo. Facebook povezave
  linkificira sam, zato tam kratke ni.

- **`tools/fb_comments.py`** — ROČNO orodje (ni v nobenem workflowu) za
  pregled/odgovarjanje na FB komentarje: `list [--unanswered-only]`,
  `reply <comment_id> "besedilo"`.
- **`tools/fb_page_stats.py`** — ročno orodje za pregled odziva (samo
  deljenja — všečki/komentarji niso dostopni brez polnega Meta App Review).
- **`.github/workflows/social-repost.yml`** — ročni workflow_dispatch za
  (re)objavo poljubnega članka po slugu (prazno = zadnji), uporaben tudi za
  end-to-end test secretov.

### Dnevna zgodba (story) ob 6:00

Poleg objav ob člankih gre vsak dan zjutraj ven še kartica v formatu zgodbe
(1080×1920) — `.github/workflows/daily-story.yml`.

- `tools/generate_story_card.py` ima ~27 tem (registrator `@topic(ime,
  prioriteta)`, seznam `TOPICS`), vsaka s 5+ besedilnimi različicami (skupaj
  čez 100 — `python3 tools/generate_story_card.py --list-topics` izpiše
  natančno število). Vsaka tema je funkcija `t_*(ctx)`, ki vrne kartico ali
  `None`, če danes ne velja (npr. FROST rabi `tmin<=0`); izmed upravičenih
  zmaga tista z najvišjo prioriteto (zmrzal/sneg/nevihta pred splošnim
  povzetkom). Besedilna različica se izbere determinístično po datumu
  (`hashlib.sha256(datum|ime_teme)`), da je isti dan vedno ista, drug dan pa
  praviloma drugačna. Podatkovni viri: napoved + UV/veter/sončni vzhod
  (Open-Meteo), ARSO, kakovost zraka + cvetni prah (Open-Meteo air-quality),
  gobarski indeks (`gobarska-napoved/index.json`) in `history.json` (rekordi,
  primerjava z včeraj, suh niz). Zapiše `og/story/<datum>.jpg` +
  `og/story/latest.json`, stare kartice (>14 dni) pobriše sam.
- Nova tema gre v isto datoteko: funkcija `t_ime(ctx)` z `@topic("IME",
  prioriteta)`, vrne `card(...)` ali `None`. **Ne uvažaj** modelov iz drugih
  generatorjev (npr. `gobe_model.py`) — ta skript bere samo že objavljene,
  committane JSON-e (isto načelo kot drugod v repozitoriju: generatorji strani
  so samostojni, ne si delijo knjižnic).
- Padavinska številka ARSO in verjetnost Open-Meteo sta na kartici **označeni z
  virom** in se ne zlivata v eno število — ta dva vira se pri padavinah pogosto
  močno razideta.
- Dolga vrednost v statistiki (npr. ime gobje vrste) se v `render()` skrajša
  (`fit_value_text()`) — brez tega pade čez oznako na levi, ker se je prej
  merilo proti celotni širini vrstice namesto proti prostoru, ki ga oznaka
  pusti.
- Objavita `tools/post_story_to_facebook.py` (`/photos?published=false` →
  `/photo_stories`) in `tools/post_story_to_instagram.py`
  (`media_type=STORIES` → `/media_publish`). Zgodbe nimajo podpisa — vse mora
  biti na sliki. Uporabljata iste secrete kot objave člankov.
- **Termin:** cron teče po UTC, zato sta nastavljena dva (04:00 in 05:00 UTC),
  `tools/story_gate.py` pa spusti skozi samo tistega, ki je pri nas med 6:00 in
  15:00, in poskrbi, da gre zgodba ven enkrat na dan (stanje v
  `tools/.story_state.json`). Tako termin drži poleti in pozimi, prenese pa tudi
  zamudo GitHubovega crona — konec avgusta 2026 je ta štiri dni zapored zamujal
  6-12 ur namesto običajne 1-2 uri in okno 6:00-12:00 vsakič zgrešil (nobena
  kartica ni šla ven); okno je bilo zato razširjeno do 15:00.
- Ker FB/IG sliko poberata prek javnega URL-ja, workflow po push-u počaka, da jo
  GitHub Pages res postreže (do 10 minut), preden objavi.
- **Dnevna zgodba gre ven samo med 6:00 in 7:00** (19. 10. 2026, Filip): napoved dneva popoldne laže (kartica »danes hladneje« ob 11:44). `story_gate.py` `WINDOW_END = 7`; zamujen cron = danes ni kartice. Ker GitHubov cron zamuja 5–7 ur, bo kartica brez Cloudflare sprožilca večinoma izpadla. **Žeton `GH_DISPATCH_TOKEN` JE nastavljen (ugotovljeno 5. 11. 2026). Od 14. 11. 2026 worker sproži tudi `daily-story.yml`** (`_cronDispatchScheduledWorkflows`, 4:10/4:40/5:10/5:40 UTC, `force: "false"`: pozimi sta v oknu 5:10 in 5:40, poleti 4:10 in 4:40, ostale zavrne `story_gate.py`, drugi v oknu pa ne objavi znova). **Po deployu workerja preveri, da je zgodba naslednje jutro šla ven; če je, spusti prag svežine v `check_freshness.py` (zdaj 168 h).** (glej razdelek »Zakaj cron zamuja«).
- **Jutranje teme gredo ven samo zjutraj, večerna kartica pa dan prej** (13. 10. 2026): FROST,
  COLD_MORNING in FOG_MORNING (`MORNING_TOPICS`) so čez dan lagale -- cron zamuja ure in opoldne je
  kartica »Hladno jutro danes« povedala nekaj, kar je že mimo. Zdaj so dovoljene samo pred 10:00
  (`MORNING_LAST_HOUR`) in samo, če večerna kartica za današnje jutro še ni šla ven. Večerno kartico
  (`generate_story_card.py --evening`, `evening-story.yml`, vrata `story_gate.py --evening`, okno
  17:00–23:00) sestavi urna napoved za jutri 0:00–9:00: min ≤ 0 °C → `FROST_TOMORROW`, ≤ 5 °C →
  `COLD_TOMORROW`, sicer ni kartice in ni objave. Stanje je ločeno (`tools/.story_evening_state.json`,
  ključ = datum jutrišnjega jutra), meta v `og/story/latest-evening.json` (ne `latest.json`, da varuh
  svežine jutranje zgodbe ne zmoti). Testi: `tools/test_gates.py`.
- **Izpad zgodbe je pričakovan** (22. 10. 2026, issue #1224): zadnja zgodba je 19. 10., ker okno 6–7 in zamujanje crona
  brez `GH_DISPATCH_TOKEN` dnevni tek zgrešita. Filip je izpade sprejel; prag svežine zgodbe v `check_freshness.py` je
  zato 168 h (7 dni). Vrnitev rednosti: `daily-story.yml` je od 14. 11. 2026 v `_cronDispatchScheduledWorkflows` (izpad naj bi se ustavil po deployu workerja); sicer razširi `WINDOW_END`.
- **VS_YESTERDAY samo do 7:00** (19. 10. 2026): kartica »Danes bo hladneje kot včeraj« je šla ven ob 11:44, ohladitev pa je bila šele popoldne. Po 7:00 tema odpade (`VS_YESTERDAY_LAST_HOUR`), zgodbo dobi druga tema.

Potrebni GitHub Secrets: `FB_PAGE_ID`, `FB_PAGE_TOKEN` (trajni Page Access
Token — Meta app "Meteorec", App ID 4757580174464018), `IG_ACCOUNT_ID`,
`IG_ACCESS_TOKEN` (Instagram Business Login token, ~60 dni, ročno se osveži
prek `GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=<trenutni>`
— brez app secreta).

**Pozor:** FB Page Token se lahko nepričakovano invalidira ("session
invalidated" napaka), če se na Facebook računu zgodi karkoli, kar sproži
varnostno ponastavitev seje (npr. prijave v nova zasebna okna/naprave). Če
`post_to_facebook.py` odpove z OAuthException code 190, je treba token
ponovno generirati prek Graph API Explorerja (isti postopek kot za prvotno
nastavitev — glej git zgodovino za natančen tok).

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

## Strani po zamisli 18. 11. 2026 (adventni koledar, Vreme 2026, zgrešitve, rojstni dan, nebo nocoj, sončna elektrarna)

Šest strani brez novih podatkovnih virov in brez Claude API-ja; vse so v `CORE` (`seo_audit.py`), `llms.txt` in imajo test v `parity.yml` ter mutacije v `mutation_check.py`. Nobena ni v workflowu (podatki se spreminjajo počasi): po novem letu / večji posodobitvi `history.json` poženi generator ročno in commitaj.

- **`/adventni-koledar/`** (`generate_advent_page.py`, `adventni-koledar/advent.js`): 24 vrat, vsaka eno izračunano dejstvo za koledarski dan 1.–24. 12. (najhladnejša noč, najtoplejši dan, največ padavin, povprečje, zmrzal, sunek; vrsta po `KINDS`). Vrata odpre JS po datumu v Ljubljani (`?dan=N` za predogled), januar = vsa odprta. Vsebina je v HTML (JSON); zgodovinski podatki, ne napoved. Test: `test_advent.mjs`.
- **`/vreme-2026/`** (`generate_wrapped_page.py`): letni pregled do zadnjega dne meritve (najhladnejša noč, najtoplejši/najmokrejši dan, sunek, zmrzalne noči, vroči dnevi ≥ 30 °C, dnevi z dežjem, padavine); dnevi brez meritve se ne štejejo, pokritost je izpisana; **ob koncu leta ga osveži ročno** (do takrat je delen, tako piše). Osebna različica (shranjeni kraji) NI narejena. Test: `test_wrapped.py` (neodvisen izračun iz `history.json`).
- **`/zgresitve/`** (`generate_zgresitve_page.py`): za vsak mesec z ≥ 15 razrešenimi dnevi trije dnevi z največjo absolutno napako katerega koli vira (ARSO, Open-Meteo, AIFS, WN2, MTR) iz `forecast_verification.json`, s tabelo vseh virov. Pregled dni, ne ocena kakovosti (za to je `/tocnost-napovedi/`); ARSO je napoved za Ljubno. Po koncu meseca poženi ročno. Test: `test_zgresitve.py`.
- **`/rojstnodnevno-vreme/`** (`generate_rojstni_page.py`, `rojstni.js`): vnos datuma → izmerjeno vreme tistega dne (postaja od 2019-11-07; za prejšnja leta NE izmišljamo, ERA5 ni uporabljen) in povprečje/ekstremi za koledarski dan. Vdelan niz (~50 kB), vnos ostane v brskalniku. Test: `test_rojstni.mjs`.
- **`/nebo-nocoj/`** (`generate_nebo_page.py`, `nebo.js`): brskalnik prebere NOAA SWPC (napoved Kp) in Open-Meteo (oblačnost 20–5 h); sij »možen« samo ob Kp ≥ 7 IN nočni oblačnosti < 70 % (Kp 6 je mejno; brez podatka ne trdi nič; **prag je pravilo palca, ne garancija**). Roji (IMO: Leonidi 17. 11., Geminidi 14. 12., Ursidi 22. 12., Kvadrantidi 3. 1.; ZHR 15/150/10/110) z lunino osvetljenostjo (preprost sinodični model, ±1 dan). **Opozorilo na telefon (19. 11. 2026, izbirno, `worker.js` »Nebo alarm«):** gradnik na strani (`#nb-alarm`, kljukici »vrh roja« in »možen sij«), ločen seznam `push/nebo-subs.json` (`site:"nebo"` v `/push/subscribe`, brez kljukic = odjava s tega seznama, brskalnika ne odjavi), cron `_cronCheckNebo` (`CRON_JOBS.nebo`, enkrat na uro, **samo zvečer 17–23**, brez naročnikov virov ne kliče). **Roji:** obvestilo na večer vrha (`NEBO_SHOWERS` ↔ `SHOWERS` v `nebo.js`), če je nočna oblačnost (20–5) < 70 %, z lunino osvetljenostjo. **Sij:** napovedani Kp (največ od −3 h do +24 h) ≥ 7 IN oblačnost < 70 %. Največ eno obvestilo na vrsto in večer (`st.sij`/`st.roji` = lokalni datum). **Brez podatka o oblačnosti se ne pošlje nič.** Splošni alarm za sij (`_cronCheckAurora`, vsem naročnikom, samo opazovani Kp, brez oblačnosti) ostaja; nebo alarm ima isti `tag: "wx-aurora"`, da obvestili na isti napravi ne podvojita. NOAA vrstice se berejo kot seznami z glavo ALI objekti (`_nebKpMax()`), ker oblike iz peskovnika ni bilo mogoče preveriti: **po deployu preveri `/health` (`nebo`) in prvi večer ob Kp ≥ 7**. Konstante so podvojitev `nebo.js` ↔ `worker.js`: `tools/test_nebo_alarm.mjs` (v `parity.yml`, prava koda iz workerja, 10 mutacij). Opisano na `zasebnost.html`. Živi odgovor NOAA in Open-Meteo ni bil preizkušen (peskovnik): oblika je preizkušena na lažnih odgovorih; po deployu preveri stran. Test: `test_nebo.mjs`.
- **`/sonce-elektrarna/`** (`generate_elektrarna_page.py`, `elektrarna.js`): Open-Meteo `global_tilted_irradiance` (naklon, azimut 0 = jug) → kWh = Σ sevanje/1000 × kWp × PR; **PR 80 % je moja predpostavka**, sence, sneg in omejitev razsmernika niso upoštevani (pozimi ocena previsoka). Z meritvijo postaje se ne primerja (v `history.json` je samo dnevni maksimum sevanja). Živi klic ni bil preizkušen (peskovnik). Test: `test_elektrarna.mjs`.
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

## Zimska opozorila na telefon (29. 10. 2026)

Štiri ocene (**poledica**, **sneg v dolini**, **žled**, **nad meglo**) imajo isti gradnik »Opozorilo na telefon« kot strani »vreme za …« (razdelek »Strani »vreme za …« in migrena«, opozorila po ocenah).
Obiskovalec si sam izbere raven in dan (danes/jutri), worker pa obvestilo pošlje enkrat na pravilo in ciljni dan. Gradnik je na `/zima/poledica/`, `/zima/meja-snezenja/`, `/zima/zled/` in `/zima/nad-meglo/`; hub `/zima/` ima povezave nanje.

- **Ocene piše Python, worker jih samo bere.** `zima_ocene()` v `tools/generate_zima_page.py` iz `data/winter-data.json` (`black_ice_outlook`, `freezing_rain`, `snow_line.daily`, `fog.daily`) zapiše `data/zima-ocene.json`
  (`write_zima_ocene()`, v koraku `zima-forecast.yml`, isti `git add`). **Ločena datoteka od `data/vsakdan-ocene.json`**, ker ju pišeta različna workflowa (`astma-forecast.yml` je bil ukinjen prav zaradi dvojnega pisanja).
  Worker (`_oceneData()`) obe datoteki združi in **svežino presoja po strani** (36 h od `generated` datoteke strani): zimska stran, ki je poleti ni, ne zavre ostalih, stara stran ne sproži ničesar.
- **Ravni** (`ZIMA_ALERTS`): poledica in žled nizko/srednje/visoko (kot na straneh); sneg po dnevni količini novega snega v dolini (`SNEG_CM_BANDS`: od 0,2 / 1 / 5 cm; model, ne meritev, postaja snega ne meri);
  nad meglo po zgornji meji jutranje inverzije (`MEGLA_TOP_BANDS`: do 500 m, 500–900 m, nad 900 m). Razlog v obvestilu so meja megle in vrhovi nad njo (Golte, Menina planina, Smrekovec, Raduha, `elevation_m ≥ 1000`).
  Ponoči (22–7) se ne pošilja; ocena za »jutri« je dnevna, ne samo jutranja (poledica je najslabša čez dan in kraje).
- Sprožitev je po **dnevni oceni**, ne po uri: obvestilo »jutri raven visoko« lahko pride že popoldne ali zvečer prej, ko ga model prvič napove. Če se napoved obrne, drugega obvestila ni (stanje je po ciljnem dnevu).
- Naročnine in pravila so v `push/ocene-subs.json` (skupaj z ostalimi stranmi, največ 5 pravil na napravo). `zasebnost.html` zimske strani omenja.
- **Nova zimska ocena** = vnos v `ZIMA_ALERTS` + izračun v `zima_ocene()` + `with_alert()` v `main()`. Test: `tools/test_zima_alarm.py` (pragovi, razlogi, možnosti obrazca ↔ ravni, veljaven JS), `tools/test_ocene.mjs` (združitev datotek in svežina po strani); mutacije v `mutation_check.py`; vrstica v `REGISTER` (`check_freshness.py`).
- **Ni narejeno:** zgodba/FB kartica za »nad meglo« (jutranje teme zgodbe imajo stroga časovna okna, glej dnevno zgodbo), napoved po urah za poledico (ocena je dnevna).

## Zimske strani po SEO raziskavi (25. 11. 2026)

Povzetek in stanje po prioritetah: `docs/seo-zima-sneg-2026-27.md` (obsegi iskanj so OpenRush ocene, ne GSC). Test: `tools/test_zima_seo.py` (v `parity.yml`, 3 mutacije).

- **»Meja sneženja« je ničta izoterma − 250 m** (`winter_engine.snow_line_from_freezing_level()`, ne pod 0 m). Do 25. 11. 2026 je `current_line_m`/`forecast_24h_m`/`daily.line_m` nosil surovo izotermo, čeprav so stran, FAQ in snežna karta trdili 250 m nižje (Snegofili so odmik že imeli). Zanesljivost (`confidence`) se še računa iz premika surove izoterme (`CONF_SWING_*`). Konstante `SNOW_OFFSET_M`, `SNOW_MIX_HALF_M`, `CONF_SWING_*` v `generate_zima_page.py` so namerna podvojitev (test). Po deployu poženi `zima-forecast.yml`; pred tem so strani še na starih številkah.
- **Razmejitev namenov (kanibalizacija 14. 11.):** `/zima/meja-snezenja/` = do katere višine sneži v dolini; `/zima/snezna-karta/` = kje po Sloveniji in koliko novega snega (opis ne vsebuje »meja sneženja«); `/snegofili/` = sneg v Alpah, kamere, izmerjena odeja; `/vreme-v-gorah/` = vreme Golte in vrhovi; hub `/zima/` ima usmerjevalnik »kaj iščete?«. Nova zimska stran z istim namenom = najprej razmejitev.
- **Snegofili FAQ** se izriše brez ubeganja (odgovori smejo vsebovati `<a>`); v njih ne uporabljaj `<` in `&`.
- **`/vreme-v-gorah/` blok »Sneg na Golteh«** je iz `data/snegofili.json` samo, če je posnetek mlajši od 36 h; korak v `zima-forecast.yml` je zato PO Snegofilih. Golte nimajo kamere v naših podatkih: strani »Golte kamera« ne delaj brez vira.
- **Ni narejeno:** strani smučišč (ni podatkov o podlagi in odprtosti), stran z kamerami, samostojna stran »višina snega« (odločitev v docs).
- **GEO/SEO pregled 28. 11. 2026 (zima):** (1) **`dateModified`**: `seo.webpage_schema(..., date_modified=)` ga piše za hub `/zima/` in 7 podstrani (`_dm(data)` = lokalni datum `generated_at` iz `winter-data.json`), `/vreme-v-gorah/`, `/snegofili/`, `/jutro-v-dolini/` (isti vir) in `/zima/poraba-drv/` (zadnji dan z meritvijo). **Datum je čas nastanka podatkov, ne zagona generatorja; brez podatka ga ni** (ne ugibaj). `/sonce-v-dolini/` in ročno generirane strani ga nimajo (vsebina je statična; `date_published=TODAY` pri `/zima/snezna-karta/` je znana nedoslednost). (2) **`geo_audit.py` `FRESHNESS_PAGES`** zdaj vsebuje zimske strani (prag 2 dni, `poraba-drv` 3): 26. 11. sta bili strani 2 dni stari brez opozorila. (3) **`lastmod` v `sitemap.xml`**: `tools/sitemap_lastmod.py` (korak v `zima-forecast.yml` pred commitom, samo naprej, samo strani z `dateModified`) in `core_sitemap_entries()` (prednost `dateModified` strani); prej ga je pisal samo `wire_all()` ob objavi članka, zato je bil pri dnevnih straneh več dni star. (4) **Meja sneženja `0 m` je spodnja omejitev** (izoterma − 250 m, ne pod 0 m): `line_phrase()` v `generate_zima_page.py` piše »v nižinah (0 m n. m. ali nižje)« in opis strani »sneži lahko do dna doline«, ne »pri 0 m«. (5) **`llms.txt` je ročno vzdrževan** in `geo_audit.py` ne preverja, da so v njem vse strani iz `CORE` (samo da povezave obstajajo): ob novi zimski strani dopiši vnos. Test: `tools/test_zima_seo.py`, `test_sitemap_lastmod.py`, 4 mutacije (`[28.11.]`). Po deployu poženi `zima-forecast.yml`, da strani dobijo `dateModified`.

## Žled (`/zima/zled/`, 7. 10. 2026)

Ideja po neurje.si (njihova stran o žledenju in sondaži). Naša je ločena od `/zima/poledica/`:
poledica je sevalno ohlajanje cestišča, **žled je dež, ki zmrzuje**.

- `freezing_rain_hour()` v `winter_engine.py`: pojav je samo, če so HKRATI izpolnjeni mraz pri
  tleh (≤ 0 °C), topla plast (≥ 0,5 °C na 925 ali 850 hPa) in ≥ 0,1 mm/h; ≥ 0,5 mm/h = visoko.
  Brez tople plasti pada sneg, brez mraza dež ne zmrzuje. Rezultat: `winter-data.json` →
  `freezing_rain` (raven 48 h, ure, 7-dnevni pregled, lasten `generated_at_local`).
- **Modelski pokazatelj, ne napoved žleda**: ne pove debeline ledu, ne zajame lokalnih razlik
  v dolini; stran to pove in napoti na ARSO. Pragovi so podvojeni v `generate_zima_page.py`
  (`FR_*`), besedilo na strani jih navaja — `tools/test_freezing_rain.py` preverja usklajenost.
- Sondaža Ljubljana je **slika ARSO, vdelana z navedbo vira** (15. člen ZDMHS); če ARSO naslov
  spremeni, slika odpade (`ARSO_SOUNDING_IMG`). Sondaža je za Ljubljano, ne za Rečico.
- Neurje.si iz tega ni prevzet: besedilo je naše, slike njihove nismo uporabili.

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

## Vreme v gorah (`/vreme-v-gorah/`, 7. 10. 2026)

Ideja po neurje.si (»Napoved za gore«). Podatke računa `compute_mountains()` v `winter_engine.py`
za `HIGH_POINTS` (Golte, Menina planina, Smrekovec, Raduha) → `winter-data.json` → `mountains`
(`generated_at_local` + `peaks`); stran piše `tools/generate_gore_page.py` v koraku `zima-forecast.yml`
(brez lastnega API-ja, kot `generate_zima_page.py`).

- **Ocena na višini, ne meritev, ne uradna gorska napoved.** Temperatura: gradient iz Rečice (kot povsod);
  veter: linearna interpolacija med 10 m in nivoji 925/850/700 hPa po geopotencialni višini
  (`ridge_wind_kmh`; `wind_speed_<hpa>hPa` je zato v `fetch_open_meteo`); občutena temperatura:
  vetrno hlajenje (Environment Canada, samo ≤ 10 °C in > 4,8 km/h). Model ne vidi terena: grebeni so
  vetrovnejši, padavine so dolinske brez orografskega ojačanja — stran to pove. **Ne dodajaj ocen
  nevarnosti ali priporočil za ture** brez meritev na vrhu.
- Višine vrhov so preverjene (glej opombo pri `HIGH_POINTS`); Open-Meteo Elevation jih zravna, zato jih
  ne jemlji iz DEM.
- Test: `tools/test_gore.py`. Stran je v `CORE`, `llms.txt` in na hubu `/zima/`.

## Snegofili (`/snegofili/`, 13. 11. 2026)

Stran za »lov na sneg« po alpskem loku (Filipova odločitev: širše od Slovenije, s kamerami): lestvica ~40 točk, novi sneg nazaj in naprej (24/72 h), temperatura, meja sneženja, kamere.
Ne podvaja snežne karte (Slovenija, mreža 0,1°) in `/vreme-v-gorah/` (4 vrhovi brez kamer).

- **Točke so ROČEN seznam** `data/snegofili-tocke.json` (`potrjeno: false`): koordinate so približne (±5 km), višine iz spomina in jih mora **Filip potrditi** (Open-Meteo Elevation gore zravna: Golte 1400 → 705 m). Višino dobi Open-Meteo prek `elevation=`.
- `tools/snegofili_data.py` → `data/snegofili.json`: en batch klic Open-Meteo, sneg = padavine × `winter_engine.snow_fraction()` × `SNOW_RATIO_CM_PER_MM` (**ista ocena kot `/vreme-v-gorah/`, ne nova formula**). Okna: nazaj (zdaj−N, zdaj], naprej (zdaj, zdaj+N]; ura, ki teče, se ne šteje naprej. Ob izpadu ostane stari posnetek. Korak v `zima-forecast.yml` (`continue-on-error`). `tools/generate_snegofili_page.py` piše stran; brez podatkov zapiše začasno stran brez številk.
- **Model ni meritev; izmerjeno je ločeno**: stolpec »Izmerjeno« je višina odeje ARSO iz `data/arso-snow-live.csv` (`arso_id`, ≤ 24 h star), vira se ne zlivata. Ni plazovni bilten.
- **Kamere:** ARSO prek workerja `/arso-cam?format=json&kamera=<ime>` (`arso_cam`; imena preveri korak »Kamere ARSO« v povzetku teka `zima-forecast.yml`, `tools/check_snegofili_cams.py`; točka brez kamere se tiho izpusti) in DRSI Črnivec (`CAM_URL`).
  **Tuje kamere so povezave, vdelava (gumb »Kamera v živo« na kartici, iframe šele po kliku) samo prek `valid_embed()`:** `embed_kind` `windy` ali `youtube`, https na dovoljenem gostitelju (`EMBED_HOSTS`: `webcams.windy.com`, `embed.windy.com`,
  `www.youtube-nocookie.com`), `embed_terms` (povezava ali datum potrdila) in `checked`; JS preveri gostitelja še enkrat. Windy vdelava dobi obvezno navedbo po njihovih pogojih (`WINDY_CREDIT`, `api.windy.com/webcams/terms`).
  **WhatsUpCams (S3MEA) NI na seznamu in ne sme biti brez pisnega dovoljenja**: pogoji (`whatsupcams.com/en/terms/`) prepovedujejo framing in javni prikaz, licenca je samo osebno nekomercialno gledanje; prevzem njihovega HLS toka ali sličic s `cdn.whatsupcams.com` je enako prepovedan.
  Osnutek prošnje: `docs/osnutek-whatsupcams-dovoljenje.md`. ID-jev Windy kamer iz peskovnika ni mogoče določiti: vnos kamere prepiše Filip iz `embed.windy.com/config/webcam` (URL iframa gre v `embed`). Če Windy namesto iframa ponudi samo skripto, je to treba posebej obravnavati (skripta tretjih ni v tej shemi). `zasebnost.html` kamere tretjih omenja.
- **Opozorilo na telefon (19. 11. 2026, `worker.js` »Snegofili alarm«):** obiskovalec izbere do 3 pravila {točka, prag 5/15/30 cm} (`#sg-alarm`, `alarm_html()` v generatorju, JS v `snegofili.js`); ločen seznam `push/snegofili-subs.json` (`site:"snegofili"`, prazen seznam pravil = odjava, brskalnika ne odjavi). **Ocene piše Python, worker bere `data/snegofili.json`** (`next24_cm`, `_sgData()` prek `meteorec.si`, rob 30 min): računa ne podvaja. Obvestilo ob PREHODU čez prag (`SG_RESET_FRAC` 50 % praga za ponoven oborožitev, `SG_COOLDOWN_MS` 12 h), največ eno na napravo (ostala pravila se omenijo), ne ponoči (22–7), podatki starejši od 36 h ne sprožijo nič (cron javi napako prek `/health`, `CRON_JOBS.snegofili`). Besedilo vedno pove, da je modelska ocena iz padavin in meje sneženja, ni meritev in ni plazovni bilten. Prage 5/15/30 veže `test_snegofili_alarm.mjs` na `step()` v `snegofili.js`, `test_snegofili.py` pa `ALARM_CM`/`ALARM_MAX_RULES` na worker. **Po deployu:** ročno poženi `zima-forecast.yml` (generira stran z gradnikom), preveri `/health` (`snegofili`) in oddajo pravila. Test: `tools/test_snegofili_alarm.mjs` (v `parity.yml`, 10 mutacij). `zasebnost.html` ga opisuje. **»Sneži kjerkoli v Sloveniji« (22. 11. 2026):** okno pod kazalniki (`#sg-slo`, `sloLoad()`/`sloPaint()`) in izbirna kljukica v obrazcu opozorila (`slo: true` na naročnini, lahko brez pravil) gledata **isto karto ICON-D2 `/sneg-karta.json`** (mreža 0,1°, kot `/zima/snezna-karta/`), ne seznam 53 točk: ta je dnevni posnetek (`zima-forecast.yml` enkrat na dan), karta pa se obnovi na 30 min. »Sneži« = vsaj `SLO_MIN_CELLS` = 3 celice **znotraj obrisa Slovenije** (`SLO_MASK`, 240 celic) z ≥ 0,1 cm/h v kateri od ur, ki pokrijejo naslednje 3 ure (ure po žigu, ne po indeksu); karta starejša od 2 h ne pove nič (ne skrije in ne pokaže). Okno kliče karto ob nalaganju in nato največ na 10 min, samo ko je zavihek viden. Push (`_sgSloNotify`, cron `snegofili`, tiho 22–7) pošlje obvestilo ob prehodu »nikjer« → »sneži«, največ enkrat na 12 h, in ne bere karte, če nihče nima `slo`. **Namerna trojna podvojitev:** `SLO_MASK` in pragovi v `worker.js` ↔ `snegofili.js` ↔ obris `SLO_POLY` v `app.js` (`test_snegofili_alarm.mjs` primerja masko z obrisom, okno z pushem na istih kartah). Živa karta je bila 22. 11. 2026 preverjena v brskalniku (okno je pokazalo pravo sneženje). **Kje sneži (22. 11. 2026, Filip: »okno ne pokaže kje sneži«):** okno ima miniaturni zemljevid (`sloMap()`: 240 celic iz `SLO_MASK`, obarvane po jakosti 0,1 / 0,5 / 1 cm/h) in kraje (`sloPlaces()`: vsaka celica dobi najbližji kraj iz `SLO_PLACES`, ~50 krajev in smučišč; po kraju največja vrednost in število celic, najmočnejše prvo, največ 8). **Koordinate krajev so iz spomina (±5 km, celica je 10 × 8 km)**, zato stran piše »v okolici« in »najbližje naselje ali smučišče«; imena so samo prikaz in na odločitev, ali sneži, ne vplivajo. `sloHits()` je skupna osnova za povzetek in zemljevid. Push obvestilo imen krajev še nima (bi terjalo četrto kopijo `SLO_PLACES` v workerju).
- **Prenova 19. 11. 2026 (vse v `snegofili.js`/`.css`, generator le poda ogrodje):** pas **»Kjer zdaj sneži«** (točke z ≥ 0,1 cm/h po urni seriji ob uri drsnika, `snowing()`; kartica s sličico kamere, kjer je, in podij nazaj/naprej 24 h), **kamerni zid** (ploščice so v HTML, rezerviran prostor; sličice nalaga JS leno prek IntersectionObserver, osvežitev največ na 5 min samo za vidne; značka »po modelu sneži / ne sneži« ob uri drsnika; lightbox s prejšnjo/naslednjo; **sličice, ne video v živo, in stran to pove**), **podrobnost točke** (modalno okno z grafi 96 ur: sneg po urah, temperatura, meja sneženja proti višini točke, drsnik ure, primerjava z drugo točko, povezava `#t-<id>`, deljenje), **toplotna karta** 40 točk × 97 ur (canvas, razvrstitev, kazalec ure), **»Kam peljem?«** (`plan()`: okno n24/n48/p24, razdalja, višina, prag; ni priporočilo za turo), sparkline in zvezdica (**priljubljene samo v `localStorage` `wx-sg-fav`**) na kartici, preklop karte »zadnjih 24 h / naslednjih 24 h«, razdelek **izmerjene odeje ARSO** (meritev ločeno od modela, navedba vira) in povzetek (4 ploščice). Brez JS ostanejo karta, prerez, kartice, kamerni zid (prazne ploščice) in seznam tujih povezav; stari HTML z novim JS ne pade (vse je pogojno na elemente).
  Model v JS (`snowing`, `hstep`, `plan`) preverja `test_snegofili.py` (node), brskalniški `tools/test_snegofili_ui.mjs` (ročno, Playwright, lažen worker; 40 preverjanj pri 1280 in 390 px), axe (`a11y_sweep.mjs /snegofili/` + modalna okna): 0 napak. **Oznake vrstic toplotne karte niso gumbi** (17 px < 24 px cilj): tipkovnica ima kartice in pas. `cam_info()` v generatorju daje kamere v `sg-pts` (`ca` ARSO, `cd` DRSI, `ce` dovoljena vdelava, `cl` https povezave); **vdelava (Windy/YouTube) v lightboxu in na kartici deluje šele, ko ima točka `embed` + `embed_terms` + `checked`; Filip teh vnosov še ni dal, zato je video v živo 0 točk** (ID-jev iz peskovnika ni mogoče določiti, Windy ni dosegljiv). Ostane nepreizkušeno: živ odgovor `/arso-cam` (lažen), po deployu preveri, da sličice in značke prikažejo kamere.
- **Windy (19. 11. 2026):** razdelek »Sneg in veter na zemljevidu Windy« (`windy_map_html()`, `WINDY_MAP`/`WINDY_OVERLAYS` v generatorju): iframe `embed.windy.com/embed2.html` šele po kliku, plast (nov sneg, veter, temperatura, oblaki) izbere obiskovalec; navedba windy.com. **Vzorec URL-ja in imena plasti (`snowAccu` …) so iz spomina, ker Windy iz peskovnika ni dosegljiv**: Filip naj v `embed.windy.com/config/map` preveri/kopira pravi `src` in ga vstavi v `WINDY_MAP` (z `{overlay}`). **Kamere Windy (19. 11. 2026): 11 kamer na 8 točkah** (Kredarica, Jungfraujoch ×2, Zermatt ×2 [Matterhorn Glacier, Gornergrat], Aiguille du Midi, Chamonix [Le Brévent], Passo Pordoi [Sasso Pordoi], Sölden ×2, St. Anton [Rendl]), iz Filipove kode `windy-webcam-timelapse-player` (`data-play="day"`). **Windyjeva skripta `player.js` se NE izvaja**: `tools/add_windy_cam.py` iz `data-id`/`data-play` sestavi iframe `webcams.windy.com/webcams/public/embed/player/<id>/<play>` (oblika iz spomina, **živo nepreizkušena**: peskovnik Windyja ne doseže; če se v brskalniku ne predvaja, preveri URL v `src` iframea, ki ga skripta ustvari, in popravi `PLAYER` v skripti). **`day` je časovni zdrs zadnjega dne, ne tok v živo**, in tako piše povsod. Iframe se naloži šele po kliku v lightboxu (več kamer na točko = gumbi), z navedbo »Webcams provided by windy.com« in povezavo na stran kamere (`url`). Točke z ARSO kamero (Kredarica) imajo sličico in gumb za časovni zdrs. Kamere Windy, ki jih ni na seznamu točk (Pokljuka, Vršič, Velika planina, Stelvio, Marmolada, Ischgl, Hintertux, Hallstatter Glacier ...), čakajo na nove točke. Vnos: `python3 tools/add_windy_cam.py <id točke> '<koda sidra ali iframe>' [--cam-id ID]` vstavi vnos z `embed_kind`, `embed_terms` in `checked` (pogoje uporabe mora Filip prebrati sam; datum je njegovo potrdilo; stran ima komercialni del `/podjetja/`, zato preveri, ali pogoji brezplačne vdelave to dopuščajo).
- **Nova podoba »Powder« (19. 11. 2026, Filipova izbira A):** znamka (azurna ikona z dvema vrhovoma, oranžen »beacon« = tu zdaj sneži; ime pisano `snegofili`, pisava Bricolage Grotesque 800, obrisana v SVG) v `snegofili/brand/` se zgradi z `tools/build_snegofili_brand.py` (`pip install fonttools brotli`) in `render_snegofili_brand.mjs` (ROČNO; `logo-hero.svg` brez podnapisa je za hero). Stran je v panelu `.sg-app` s tokeni `--sg-*` (svetla in temna različica po `data-theme` ali `prefers-color-scheme`); hero je azurno nebo, **okna s podatki (karta, prerez, toplotna karta, modalno okno) so temna v obeh temah**, ker je lestvica snega validirana na temni podlagi. Oranžna `#ff5a1f` se uporablja samo za »zdaj sneži« in kazalec ure; besedilo v oranžni na svetli podlagi je `#b83200`. Pisava naslovov je v `snegofili/fonts/` (kopija iz `podjetja/fonts/`). Modalno okno je zunaj `.sg-app` (v `body`), zato mora imeti vse tokene prek `.sg-app,.sg-modal` in dobesedne barve za temno okno. axe v obeh temah: 0 napak.
- **Prenova po UX/UI pregledu (19. 11. 2026, `docs`: PDF »Meteorec Snegofili UX/UI audit«; Filip Powder ni maral):** temno modra nadzorna plošča v obeh temah (svetlejša modra = model, bela = meritev, **vijolična `#b79bff` = časovne funkcije** (drsnik, kazalec ure, primerjava), oranžna samo »zdaj sneži« in priljubljene, rdeče ni). Zaporedje: hero (naslov, podnaslov, vrstica »Trenutno ne sneži« / »sneži na N od M točk«, **štiri kartice**: največ novega snega 24 h nazaj, napoved 24 h, lokacij z novim snegom, merilnih postaj ARSO; **Alpe in območje do 200 km od Rečice sta ločena podatka** (`sg-st-*-c`)) → lepljiva navigacija (`#sg-nav`, `overflow:clip` na `.sg-app`, ker `hidden` prekine sticky) → zemljevid (privzeto Slovenija + Avstrija + severna Italija, gumb za ves lok; klik odpre **ploščo `#sg-panel`**: pod zemljevidom, na ≤ 640 px spodnji list; podrobnosti šele po gumbu) → Kjer zdaj sneži → prerez → 96 ur (izbor »Samo Slovenija«) → kamere (filter slovenskih) → Kam peljem → Windy → primerjava lokacij (iskalnik) → meritve → opozorila → FAQ. **Oznake `.sg-bdg` Model / Meritev / Slika kamere** ločijo vire; model pod 1 cm piše **»<1 cm«**, »ni podatka« samo kjer vrednosti ni, izmerjena 0 je »izmerjena ničla«. Kamere: »Oglej si aktualno sliko« (ARSO/DRSI), »Odpri kamero Windy« (časovni zdrs), videa v živo ni. Meja sneženja: višina + »točka N m nad/pod njo« (avditov predlog »meja N m nad točko« je obrnjen). Terminologija: zadnjih 24 ur / naslednjih 24 ur / trenutna ura. Ni narejeno iz avdita: P2 napredni filtri (razdalja/višina na kartici), prikaz zadnjega sproženega opozorila, »Samo lokacije s sneženjem« je že (`data-f="fresh"`).
- **Sličice Windy kamer (21. 11. 2026, Filip dal ključ):** ploščice kamer brez ARSO/DRSI slike so bile črne z napisom; zdaj kažejo sličico Windy kamere. Worker `GET /windy-thumb?id=<Windy id>` (`_windyThumb()`) prebere Windy Webcams API v3 (`api.windy.com/webcams/api/v3/webcams/<id>?include=images`, **secret `WINDY_API_KEY` na workerju `weatherireica1`**, ključ gre samo v glavo `x-windy-api-key`) in vrne `{preview, thumbnail}`: naslova z **žetonom, ki velja ~10 min** (brezplačni ključ), zato ga ne zapisuj v podatke; worker rezultat drži 8 min v pomnilniku izolata (brez KV), napako 60 s. **Dovoljene so samo kamere, ki so v `data/snegofili-tocke.json` z Windy vdelavo** (id iz `embed` URL-ja, seznam se bere z meteorec.si in drži 1 h), sicer bi poljuben id porabil kvoto ključa; slike samo z domen `*.windy.com` https. Brez ključa ali ob napaki vrne 200 z `error` in ploščica ostane z napisom (nikoli izmišljena slika). JS (`loadCam()` → `st.thumb`, `camPic()`, `paintCam()`) naloži sličico leno kot pri ARSO; oznaka »Sličica · Windy, po kliku časovni zdrs« je zgoraj levo, v razdelku Kamere je navedba »Webcams provided by windy.com« (pogoj Windyja). Ključ je `Webcams API` na `api.windy.com/keys`; **pogoje in omejitev števila klicev je preveril Filip**. **Odgovor Windyja ni bil preizkušen živo** (peskovnik `api.windy.com` ne doseže): oblika `images.current.preview/thumbnail` je po dokumentaciji v3, test uporablja lažen odgovor. **Po deployu workerja preveri** `GET /windy-thumb?id=<id kamere>` (pričakuj `preview`) in da ploščice pokažejo slike; če pride `windy_401`/`windy_403`, preveri ključ. Test: `tools/test_windy_thumb.mjs` (v `parity.yml`), `test_snegofili_ui.mjs`.
- **Rubrika »Po svetu« (21. 11. 2026, Filip: »Japonska ima ogromno snega zdaj«; obseg Japonska + Severna Amerika):** `#po-svetu` med »Lokacije« in »Meritve« (v navigaciji, ne v spodnji vrstici telefona), **17 točk**: 11 smučišč na Japonskem (Hokkaido: Niseko, Kiroro, Furano, Rusutsu; Tohoku: Hakkoda, Zao, Gassan; Honšu: Hakuba, Nozawa Onsen, Myōkō, Shiga Kōgen) in 6 v Severni Ameriki (Whistler, Lake Louise, Mt. Baker, Jackson Hole, Alta, Mammoth). **Ločen seznam in ločena datoteka od alpskega loka**: točke so ROČEN `data/snegofili-svet-tocke.json`, rezultat `data/snegofili-svet.json` (piše ga `main_world()` v `tools/snegofili_data.py`, **ločen klic Open-Meteo**: izpad enega ne podre drugega, ob izpadu ostane stari posnetek). Svet NI v `snegofili.json`, zemljevidu, prerezu, toplotni karti, lestvici, opozorilih ali kazalnikih (ti so alpski: »do 200 km od Rečice«, razvrstitev po zahodu proti vzhodu), zato jih ne meša. Prikaz je **strežniški** (`svet_html()` → `.sg-wc` kartice, brez JS): nov sneg zadnjih/naslednjih 24 ur, 72 ur, sličica poteka sneženja 48 h nazaj in naprej (`spark_svg()`, SVG iz serije `sn`), temperatura, meja sneženja, stanje (Sneg / Moker sneg / Dež); skupini Japonska in Severna Amerika, v skupini po snegu v 72 h. **Ista ocena kot za Alpe (1 mm ≈ 1 cm × delež iz ničte izoterme), brez nove formule**, z eno dopolnitvijo: **kadar model ničte izoterme ne vrne** (Open-Meteo best_match jo za nekatere modele, verjetno japonske, ne ponuja), `snow_frac()` oceni delež iz temperature na višini točke (≤ 0 °C sneg, ≥ 2 °C dež); brez tega bi taka ura štela za »nič snega« in Japonska bi izgledala suha. Tak primer kaže »meja sneženja: ni podatka (sneg po temperaturi)«. **Japonski sneg je pogosto suh (razmerje čez 10:1), zato je prava količina lahko večja od modelske**; stran to pove. Merjene odeje za te točke ni, kamer ni. **Koordinate in višine (zgornji del smučišča) so iz spomina, neverificirane** (Elevation API in Open-Meteo iz peskovnika nista dosegljiva, `potrjeno: false`): Filip naj jih preveri. **Živega odgovora Open-Meteo za Japonsko in Ameriko ni bilo mogoče preizkusiti**: test in predogled sta na sintetičnih podatkih. **Po prvem teku `zima-forecast.yml` preveri** `data/snegofili-svet.json` (17 točk), da imajo japonske točke smiselne številke (ne vse ničle) in da je dnevnik teka brez napake »svet«. Nova točka = vnos v seznam (država JP/CA/US ali dopolni `COUNTRIES_WORLD`/`WORLD_GROUPS` in zastavo v CSS). `git add` datoteke je v `zima-forecast.yml` ločen (`if [ -e … ]`), sicer bi manjkajoča pot podrla celoten `git add`. Vrstica v `REGISTER` (72 h). Test: `test_snegofili.py` (seznam, `snow_frac`, serija, sličica, razdelek), `test_snegofili_ui.mjs` (če razdelek obstaja), axe 0 napak. **Kamere na karticah (20. 11. 2026):** točka v `data/snegofili-svet-tocke.json` ima lahko `kamere` v isti obliki kot alpske (`world_card_html()` ↔ `cam_links()`/`cam_slot()`): Windy vdelava (samo prek `valid_embed()`: `embed_kind`, `embed_terms`, `checked`) da lazno sličico (`.sg-wc-cam`, JS `worldCams()` → worker `/windy-thumb`, ki dovoli tudi id-je iz tega seznama), gumb »Odpri kamero Windy« (časovni zdrs, ne tok v živo) in navedbo; povezava (`url` + `ponudnik`) brez vdelave se prikaže kot »Ponudnik: odpri kamero«. Vnos Windy: `python3 tools/add_windy_cam.py <id točke> '<koda>' --svet`. **Windy kamere (20. 11. 2026, Filip dal id-je):** 16 od 17 točk (vse razen Rusutsuja) ima po eno kamero Windy `day` (časovni zdrs); id-je je podal Filip, ne iz spomina, in so **živo nepreizkušeni** (Windy iz peskovnika ni dosegljiv; naslov kamere je splošen »Windy kamera«, ker imena nismo videli). Niseko, Whistler in Alta imata poleg tega še povezavo na stran smučišča (Niseko United, Tourism Whistler, AltaCam). Rusutsu ima samo »ni kamere«. **Po deployu preveri**, da sličice na kartici »Po svetu« pokažejo prave kamere in da se časovni zdrs predvaja (ob napačnem id-ju kartica pove »Sličica kamere ni na voljo«). Točke brez kamere pišejo »ni kamere«. Test: `test_snegofili.py` (»svet kamere«), `test_windy_thumb.mjs`.
- **Svetla tema (21. 11. 2026, Filip: »svetlo temo bi raje«):** podlaga strani, kartice (lokacije, »Kjer zdaj sneži«, meritve, opozorila, FAQ) in lepljiva navigacija so svetle (`--sg-*` žetoni na `.sg-app`, blok na vrhu `snegofili.css`). **Temna ostanejo hero, kazalniki, okno z zemljevidom in lestvico, prerez, toplotna karta, modalno okno in spodnja navigacija** (`.sg-hero,.sg-win,.sg-mp,.sg-stat,.sg-tabbar,.sg-profwrap,.sg-heatsec` ponovno razglasijo temne žetone), ker je lestvica snega validirana na temni podlagi (#0b1b33). Nov temen del = dodaj razred v ta seznam; nov svetel del naj uporablja žetone, ne trdih barv. Značke `.sg-bdg` imajo svetlo in temno različico. Svetle teme po sistemski nastavitvi ni (stran je vedno svetla); axe (`a11y_sweep.mjs /snegofili/`) 0 napak. Na telefonu je aplikacija čez vso širino zaslona (≤ 640 px), logotip je večji od naslova »Kje zdaj pada sneg?«.
- **Polna širina na računalniku (19. 11. 2026, Filip):** od 900 px `.sg-app` presega ozko kolono strani (`width:min(1800px,100vw-3rem)` + negativen levi odmik, brez `transform`, ker bi ta prekinil `position:fixed` spodnjega lista); od 1100 px je plošča izbrane točke ob zemljevidu (`.sg-mapgrid:has(.sg-panel[hidden])` jo skrije), zemljevid ima `max-height:76vh`. Test `test_snegofili_ui.mjs` dopušča 1–3 točke v »Kam peljem« (odvisno od današnjih podatkov).
- **Fotografija v ozadju hero dela (19. 11. 2026, Filip dal sliko):** `snegofili/img/hero-zima.jpg` (1600 px, ~240 kB), `HERO_PHOTO` v generatorju, temna prekrivna plast in zamegljene kartice za berljivost (`.sg-hero.has-photo`). **Izvor in licenca slike nista zapisana** (slika je od Filipa): če zahteva navedbo, dodaj vnos `hero-zima` v `snegofili/img/credits.json` (`avtor`, `licenca`, `licenca_url`, `stran`) in navedba se izpiše pod herom. `tools/fetch_snegofili_photos.py` je ROČNO orodje za proste fotografije z Wikimedia Commons (CC0/CC BY/CC BY-SA, zmanjša, zapiše avtorja v `credits.json`); Wikimedia upload strežnik hitro vrne 429 (Retry-After do 10 min) in iz peskovnika ni zanesljiv; okolje ima dovoljena `commons.wikimedia.org` in `upload.wikimedia.org` (ne `thumb.wikimedia.org`).
- **Brez glave Meteorec (19. 11. 2026, Filip):** `/snegofili/` je samostojna aplikacija: `.site-head` je skrita s CSS (`body .site-head{display:none}`), drobtine in značka postaje niso več v telesu (drobtine ostanejo v JSON-LD), povratek je gumb »← MeteoZima« v herou (`.sg-back`). Spodnja navigacija Meteorec (`.app-bottomnav`) na telefonu ostane.
- **Postavitev po mockupu (20. 11. 2026, Filip: »še nisva čisto tam«):** hero je nizek (~300 px na računalniku, ~330 px na telefonu: logotip, naslov, vrstica »sneži na N od M točk« + čas, dva gumba), **štirje kazalniki so zunaj herou in segajo čez njegov rob** (ikona, skrajšane oznake; na telefonu 2×2 brez značk in vrstice »do 200 km«), povzetni odstavek (`hero_sentence()`, SEO besedilo) je pod zemljevidom (`.sg-brief`). **Zemljevid je v prvem zaslonu**; ob njem (≥ 1100 px) je lestvica »Kje bo največ novega snega?« (prej »Kam peljem«: isti `#kam-peljem`, ID-ji `sg-pl-*` in `plan()` nespremenjeni, zdaj `top: 5`, vrstica = številka, krog, ime, višina in razdalja, vrednost; klik izbere točko na zemljevidu prek `selectOnMap()`/`go()`). Ko je izbrana točka, plošča `#sg-panel` zamenja lestvico (`:has(.sg-panel:not([hidden]))`); pod 1100 px je lestvica pod kontrolami zemljevida. **Prerez in toplotna karta sta na računalniku eno pod drugo, čez vso širino** (21. 11. 2026, Filip: dva stolpca sta pustila prazen prostor pod nižjim oknom; `.sg-duo` je ostal ovoj, prerez ima ≥ 1280 px `max-height:540px`, sicer bi se pisava pri 1920 px povečala čez mero, in je v oknu na sredini). **Krogci ob krajih so zastave** (CSS gradienti po `data-c`, brez datotek) in jih fotografija kraja (`img/kraji/<id>.jpg`, `f:1`) samodejno nadomesti. **Na telefonu je spodnja navigacija strani** (`#sg-tabbar`: Zemljevid, Kje sneži, Kamere, Lokacije, Opozorila; skupna `.app-bottomnav` in lepljiva `#sg-nav` sta tam skriti). **Namerno ni prevzeto iz mockupa:** oznaka »V ŽIVO« na kameri (imamo sličice in časovni zdrs), »Brez snega« ob Rečici (postaja snega ne meri), gladek preliv snega čez Alpe (53 točk, interpolacija bi izmišljala vrednosti), svetle kartice (Filipova izbira je temno modra) in terenska podlaga zemljevida (potrebuje Leaflet in licenco ploščic). Test: `test_snegofili_ui.mjs` (na telefonu preveri `#sg-tabbar`, lestvica 1–5 točk), axe 0 napak (`a11y_sweep.mjs /snegofili/`).
- **Sneg v Rečici (ročna meritev, 20. 11. 2026):** postaja snega ne meri, lastnik ga izmeri ročno. `data/snegofili-recica.json` (`meritve`: `cas` v UTC, `cm`, neobvezno `novi`) piše orodje `python3 tools/snegofili_recica.py <cm> [--novi <cm>] [--cas "YYYY-MM-DD HH:MM"]` (čas po naši uri, zima +1 h; 0 je veljavna izmerjena ničla). Stran (`recicaUi()` v `snegofili.js`) datoteko prebere v brskalniku (`/data/snegofili-recica.json`), zato posodobitev ne potrebuje teka `zima-forecast.yml`, samo commit in objavo Pages. **Peta ploščica »Rečica, sneg v dolini« (značka Meritev) je skrita, dokler meritve ni**; starejša od 72 h je označena kot stara z datumom, starejša od 30 dni se skrije, meritev iz prihodnosti ali neveljavna se zavrne. Ob svežo meritev (≤ 72 h) dobi oznaka Rečice na zemljevidu vrednost (»Rečica · 3 cm«). **Meritev je ločena od modela** (ne zlivata se). Še ni narejeno: uporaba teh meritev za preverjanje snežnega modela (`verify_sneg.py`; prva prava resnica za Rečico) in spletni obrazec za vnos (zdaj prek orodja). Test: `test_snegofili.py` (`recicaState`, CLI, oblika datoteke), `test_snegofili_ui.mjs`, 6 mutacij.
- **Poliranje po zunanjem UX pregledu (20. 11. 2026, pregled je bil samo po besedilu strani, interaktivnosti ni preizkusil):** status pod mejo sneženja ni več »Dež ali suho«: **»Dež«** (≥ 0,1 mm padavin v tekoči uri po modelu) ali **»Brez padavin«**; `precip_now_mm` v `data/snegofili.json` (statična kartica, `phase_text()`) in serija `p` (desetinke mm) v `snegofili/ure.json` (JS `ptxt()`, odziva se na drsnik). **Brez teh polj (stari posnetek do prvega teka `zima-forecast.yml` po deployu) ostane splošna oznaka »Dež ali suho«**; stanja Sneg in Moker sneg se ne spreminjata. Kamere: vrstica na kartici imenuje vir (»ARSO: aktualna slika«, »Windy: časovni zdrs«, »ni kamere«), samo Windy ne vodi več na razdelek ARSO kamer. »96 ur« je **»96-urni pregled sneženja«** (48 nazaj + 48 naprej). **Seznam lokacij pokaže privzeto 12 točk** (po izbrani razvrstitvi) in gumb »Prikaži vseh N lokacij«; filter ali iskanje pokaže vse zadetke (vse kartice ostanejo v HTML za iskalnike). Windy je zložen (`<details class="sg-fold">`). Hero kaže ob času izračuna tudi starost najnovejše meritve ARSO (`freshness()` v JS). Ploščica Rečica ima brez meritve statično besedilo »ni meritve« (skrita, dokler JS ne najde meritve). **Ni narejeno iz pregleda:** kompaktne in razširjene kartice lokacij (obstoječa kartica ima že skupno strukturo; pregled je ocenil gostoto, ne uporabe), filtri v spodnjem panelu na telefonu, skupine po državah. Pregled je napačno bral kamere pri Kredarici: ARSO slika in Windy časovni zdrs sta dva različna vira in imata zato dva gumba. Test: `test_snegofili.py` (`phase_text`, `ptxt`, `cam_links`, serija `p`), `test_snegofili_ui.mjs`, 2 mutaciji.
- **Merila na karticah v herou (22. 11. 2026, Filip: »graficni dodatek kot meter«):** kartici »Nov sneg« imata vodoravno **lato 0–60 cm** (korenska lestvica kot polnilo padavin na naslovnici, nad 60 cm polna; ista lestvica na obeh karticah, da je razmerje 32 : 59 vidno), »Lokacij s snegom« **20 segmentov**, »Postaj ARSO« **stolpce izmerjenih višin** (največ 6, merilo vsaj do 20 cm, da 1 cm ob drugih ničlah ne izgleda kot polna odeja; ničla je črtica), Rečica **lato z oznako krožca pri izmerjeni ničli** in **svežino meritve** (3 pike = 3 dni, po 72 h prazne). Modelski del je azurni gradient (oznaka Model), meritev bela. `gauge_pos()` (generator) ↔ `gaugePos()` (`snegofili.js`) je namerna podvojitev (`test_snegofili.py`, 3 mutacije); lato in segmente na drsnik ure posodablja `stats()`, stolpci postaj so statični, Rečico (`recGauge()`) polni `recicaUi()`. Višine so rezervirane že v statičnem HTML (brez CLS). **Ni narejeno:** urni stolpci na kartici »naslednjih 24 ur« (varianta B iz predloga; vijolična, serija `sn` iz `ure.json`) in 53 pik namesto segmentov. Po mergu poženi `zima-forecast.yml`, da se generirana stran osveži.
- **Telefon (21. 11. 2026, Filip: »čudno na fonu«, posnetki ~392 px):** nad herom je bil temen pas ~48 px (`.wrap{padding-top:32px}` + `.sg-app{margin-top:1rem}`) in 1 px svetel rob; zdaj hero seže do vrha (`body:has(.sg-app) .wrap{padding-top:0}`, `border:0`). Gumb »MeteoZima« je ob ≤ 400 px zlomil pod logotip (logotip 64 px × 332/87 = 244 px + gumb 119 px > širina): vrstica je `nowrap`, logotip se skrči (`max-width:calc(100% - 7rem)`), gumb je nižji. Uvod »Kamere« je skrajšan (dolg odstavek je bil 9 vrstic; navedba windy.com in opozorilo »verjemite sliki« sta v ločeni drobni opombi `.sg-cam-note`), kamerni zid je na telefonu v 2 stolpcih (4:3, manjši napisi; prej 51 velikih ploščic v enem stolpcu). Ni narejeno: napis »Sličica · Windy, po kliku časovni zdrs« je v ploščici na telefonu odrezan z »…«; podvojen stavek o največ snega pod zemljevidom (`.sg-brief`) je SEO besedilo in ostaja.
- **Powder Tracker (20. 11. 2026, po PDF »Snegofili: vsebinski pregled«, točka P1 »Powder Tracker«):** razdelek `#powder` (nav »Powder«) med »Kjer zdaj sneži« in prerezom: lestvica Alp + `Po svetu` (Japonska, Severna Amerika) po svežini snega, **strežniško izrisana** (`powder_html()` v generatorju; JS v `snegofili.js` samo skriva vrstice po kategoriji in območju, kompaktne vrstice, privzeto 5 vrstic na računalniku in 3 na telefonu + gumb »Pokaži vseh N točk«). Kategorije (`powder_category()`, prvo pravilo, ki velja): **Powder alert** (≥ 15 cm v 24 h nazaj, temperatura zdaj ≤ 0 °C, sunki < 50 km/h), **Svež sneg** (≥ 5 cm v 24 h ali ≥ 20 cm v 72 h), **Sneg prihaja** (≥ 10 cm v naslednjih 24 h ali ≥ 20 cm v 72 h), **Nekaj snega** (≥ 5 cm v 72 h nazaj ali naprej). Meje so konstante `PW_*` (naša izbira, izpisane pod »Kako razvrščamo« in v FAQ; test jih veže). **Vedno modelski potencial, ne izmerjena kakovost pršiča** (PDF: ne označuj »najboljši pršič« samo po količini snega): v oceno vstopata še temperatura zdaj in veter, vrstica pove tudi »suh/običajen/moker sneg po temperaturi« (≤ −3 / ≤ 0 / nad 0 °C). Veter (`wind_kmh`, `gust_kmh`, 10 m) piše `snegofili_data.py` (`wind_speed_10m`, `wind_gusts_10m` v `HOURLY`); **polji manjkata, dokler ne steče `zima-forecast.yml` po deployu**, tedaj sunek ne zniža powder alerta (neznan veter ne blokira). Živi odgovor Open-Meteo za veter ni bil preizkušen (peskovnik): po prvem teku preveri, da imajo točke v `data/snegofili.json` in `snegofili-svet.json` `wind_kmh`/`gust_kmh`. Test: `test_snegofili.py` (meje, vrstni red, izris, veter), 5 mutacij (`snegofili powder: …`). **Ni narejeno iz PDF-ja:** dejanska višina odeje za več točk, snežni arhiv/sezona, stanje smučišč, snežni dogodki, satelit.
- **Namestitev kot aplikacija (21. 11. 2026, po vzoru crnivec.si):** `snegofili/manifest.json` (obseg in id `/snegofili/`, standalone, ikone iz `snegofili/brand/`: 192, 512, maskable; **ločen manifest je nujen**, sicer bi namestitev s te strani postala aplikacija Meteorec s korena, isto kot pri MeteoGobarju) + `<link rel="manifest">` in iOS oznake v `head_extras()`. Gumb »Namesti« (`#sg-install`, ikona v herou ob »MeteoZima«, na računalniku z besedo) je privzeto skrit; `snegofili.js` ga pokaže ob `beforeinstallprompt` (klik sproži namestitveno okno), na iPhonu takoj in klik izpiše navodilo »Na začetni zaslon« (`#sg-install-hint`); v nameščeni aplikaciji (`display-mode: standalone`) ga ni. Isti vzorec kot `crn-install` v `generate_crnivec_page.py` (namerna podvojitev, stran ne nalaga skupne kode). Lastnega service workerja ni (kot pri MeteoGobarju); korenski `/sw.js` se registrira šele ob opozorilu. **Namestitvenega okna iz peskovnika ni mogoče preizkusiti**: preizkušeni so gumb, dogodek (lažen) in opomba za iOS; po deployu preveri v Chromu (DevTools → Application → Manifest) in na telefonu. Test: `test_snegofili.py` (manifest, ikone, glava, JS).
- **Slovenija po regijah, snežna sezona in arhiv, razlaga razmerja (22. 11. 2026, po PDF »Snegofili: ponovni vsebinski pregled«):** (1) `#slovenija` (`slovenija_html()`): slovenske točke po polju `regija` iz `data/snegofili-tocke.json` (Gorenjska in Julijci, Kamniško-Savinjske Alpe, Savinjska in Štajerska), največ novega snega med točkami regije (ne povprečje) za 24 ur nazaj, 24 in **48** ur naprej (48 h iz `snegofili/ure.json`, ura, ki teče, se ne šteje; v podatkih je samo 24 in 72), sneženje zdaj, mediana meje sneženja, največja izmerjena odeja. **Karavank in Pohorja nismo ločili** (regija je Filipova delitev, geomorfološke razvrstitve iz spomina ne uvajamo; Rogla je v »Savinjska in Štajerska«): ločitev terja potrjene točke ali novo polje `gorovje`. (2) `#sezona` (`sezona_html()`): **dnevnik modelskega novega snega** `tools/log_snegofili_sezona.py` → `data/snegofili-sezona.csv` (`date,id,cm`, okt–apr; korak v `zima-forecast.yml` za `snegofili_data.py`, `git add` posebej): zapiše samo POLNE lokalne dneve iz `snegofili/ure.json` (zadnji žig dneva ≥ 1 h za »zdaj«), prepiše dan z vrednostjo poznejšega teka, stara serija (> 36 h) ne zapiše nič, **dan, ki ga ni bilo ob nobenem teku, ostane prazen** (ne ocenjujemo za nazaj; Open-Meteo iz peskovnika ni dosegljiv). Beleženje od 20. 11. 2026, stran to pove (»sneg, ki je zapadel prej, ni všet«). Seštevek je model, ne odeja. Vsak dan brez poteka `zima-forecast.yml` je izgubljen dan; vrstice v `REGISTER` ni (zunaj sezone se ne piše, `snegofili.json` pa je že v njem). Poleg dnevnika **izmerjene zime ARSO** (`arso_seasons()`: 1. 10.–30. 4., največja odeja z datumom, dni ≥ 1 cm, novi sneg skupaj, samo dnevi z meritvijo) za Gornji Grad (428 m) in Radegundo (794 m) iz `data/arso-sneg-postaje/daily-*.json`; tekoča zima je zaradi zaostanka arhiva (> 3 tedne) skoraj prazna in je označena z zadnjim datumom meritve. Višin Luč in Solčave ne navajamo (neznane). (3) Razlaga: zložena razdelka »Kako računamo nov sneg …« in »Kako so izbrane lokacije« (`METHOD_FOLD`) ter 4 nova vprašanja v FAQ; **razmerje 1 mm ≈ 1 cm je poenostavitev** in tako piše (suh sneg redkejši, moker gostejši), `test_snegofili.py` zahteva `SNOW_RATIO_CM_PER_MM == 1.0`. Test: `test_snegofili.py` (dnevnik, sezona, ARSO zime, regije), 6 mutacij `snegofili sezona/regije/ARSO zime`, brskalniški `test_snegofili_ui.mjs` (103) in axe 0 napak. **Po prvem teku `zima-forecast.yml` preveri**, da se `data/snegofili-sezona.csv` podaljša za nov dan. **Iz pregleda NI narejeno:** Ski Resort Report (odprtost prog, višina podlage, uradna poročila smučišč: nima virov, ki jih smemo brati samodejno), fotografije skupnosti (ostalo iz pregleda je od 23. 11. 2026 narejeno, glej naslednji odstavek). Pregled je pisal, da je Powder Tracker »skrit v FAQ«: ni, je od 20. 11. samostojen razdelek `#powder` v navigaciji. **Izmerjene zime ARSO kot grafi (22. 11. 2026, Filip: »dajva tole lepo naredit, graf?«):** `season_charts_html()` v generatorju namesto dveh tabel nariše tri primerjalne vodoravne stolpčne grafe (največja odeja, dni z odejo ≥ 1 cm, novi sneg skupaj): vrstica = zima (najnovejša zgoraj), v vrstici en stolpec na postajo (Gornji Grad 428 m, Radegunda 794 m), **lestvica je v vsakem grafu skupna obema postajama**, najmočnejša zima postaje ima krepko številko, tekoča (nepopolna) zima je bleda z datumom zadnje meritve, dan brez meritve je »—« brez stolpca. Stolpci so HTML (ne SVG: pisava sledi CSS, vrstica ima `aria-label` z vsemi vrednostmi); tabela z datumom največje odeje ostane v zloženem delu (`<details class="sg-fold">`). Postaje in sezone še vedno dajeta `ARSO_SEASON_STATIONS` in `arso_seasons()`; nova postaja = vnos v `ARSO_SEASON_STATIONS` (največ 4 barve `.sg-sz-b.a…d`: za tretjo in četrto še CSS).
- **Južna polobla, snežni dogodki, Svet snega, satelit (23. 11. 2026, po istem PDF-ju):** (1) **Južna polobla** v rubriki »Po svetu«: 9 točk v `data/snegofili-svet-tocke.json` (Čile: Valle Nevado, Portillo; Argentina: Las Leñas, Cerro Catedral; Nova Zelandija: Mt Hutt, Coronet Peak, The Remarkables; Avstralija: Perisher, Thredbo), država `CL/AR/NZ/AU` v `COUNTRIES_WORLD`, skupina »Južna polobla« (`WORLD_GROUPS`, filter `juzna` v Powder Trackerju, zastavice v CSS). **Koordinate so preverjene samo z Open-Meteo Elevation** (celica modela leži med vznožjem in vrhom smučišča, DEM 1050–3000 m), **višine vrhov so iz spomina** (`potrjeno: false`). Ker je tam od okt. do maja poletje ali prehod, **je pričakovati ničle** in stran to pove (`south_note()`, samo v mesecih zunaj junij–september). (2) **Snežni dogodki** (`#dogodki`, `snow_events()`): iz dnevnika sezone; dogodek = zaporedje ZAPOREDNIH zabeleženih dni, ko ima vsaj `min_pts` točk vsaj `day_cm` cm v enem polnem dnevu (`EV_SCOPES`: Alpe ≥ 10 cm na ≥ 3 točkah, Slovenija ≥ 5 cm na ≥ 2 točkah; meje so naša izbira, izpisane na strani); vrzel v dnevniku prekine dogodek. Brez meje sneženja po dnevih in brez primerjave modelov (tega ne beležimo; stran to pove). (3) **`/snegofili/svet-snega/`** (`tools/generate_svet_snega_page.py`, ročno, `CORE`, `llms.txt`, test `test_svet_snega.py` v `parity.yml`): poljudni vodnik (nastanek snega, oblike snežink po Nakajevem diagramu, vrste snega na tleh, razmerje padavine : sneg, kako brati Snegofile, FAQ). **Splošno znano ozadje, ne lastna raziskava**; številke orientacijske, brez virov v besedilu (naši poenostavitvi, meja 250 m pod ničto izotermo in 1 mm ≈ 1 cm, sta označeni in vezani na `winter_engine`). Prekrivanje z `/slovar/sneg/` je namerno omejeno: slovar je definicija, vodnik vrste in branje podatkov. (4) **Satelit: samo povezave** (NASA Worldview, Copernicus Browser, EUMETSAT View, korenski naslovi), vdelave ni: **ti gostitelji iz razvojnega okolja niso dosegljivi**, zato oblike snemalnih naslovov (GIBS/WVS) nisem mogel preveriti in je ne trdim. Vdelava (npr. snežna pokritost MODIS za Alpe) terja preizkus na živem naslovu. **Open-Meteo je bil 23. 11. 2026 iz razvojnega okolja dosegljiv** (zato prejšnji zapisi »iz peskovnika ni dosegljiv« ne veljajo vedno): prvi živi tek `snegofili_data.py` je dal 53 alpskih in 26 svetovnih točk, Japonska in Severna Amerika imata smiselne vrednosti (ne vse ničle; npr. Gassan 92 cm v 72 h, Whistler 110 cm naslednjih 72 h). Test: `test_snegofili.py` (država/skupina/zastavice, `south_note`, `snow_events`), `test_svet_snega.py`.
- **Ni narejeno:** dolgoročna zgodovina sezon za gorske točke (dnevnik teče šele od 20. 11. 2026), časovni zdrs 24 h ARSO kamer (potrebuje shranjevanje sličic v R2 prek workerja), Pohorje, Kamniško sedlo, Črna prst, Soriška planina (koordinat in višin nisem mogel zanesljivo določiti iz spomina; dodaj po potrditvi). **13 točk dodanih 19. 11. 2026** (Velika planina, Pokljuka, Vršič, Passo Stelvio, Madonna di Campiglio, Marmolada/Fedaia, Canazei, Val Gardena, Alta Badia, Ischgl, Hintertux, St. Christoph, Dachstein; skupaj 53) z **višinami in koordinatami iz spomina, neverificiranimi** (Elevation API iz peskovnika ni dosegljiv: kvota/403) in 20 kamerami Windy; **nove točke dobijo podatke in se prikažejo šele po teku `zima-forecast.yml`** (do takrat je `data/snegofili.json` brez njih; ob 429 ostane stari posnetek, ponovi tek), vdelane kamere za tuje točke (čakajo na ID-je Windy ali uradne YouTube kanale). Prvi živi tek (18. 11. 2026) je uspel: 40/40 točk, 5 z izmerjeno odejo ARSO, vrstica v `REGISTER` (48 h) in 11 mutacij (`snegofili: …`) so dodane; možen 429 ostaja (korak je `continue-on-error`, ob izpadu ostane stari posnetek). Test: `tools/test_snegofili.py` (v `parity.yml`).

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

## Vrsta padavin ob ledišču: sneg ni dež (26. 11. 2026)

Ob sneženju (0,1 °C, vlaga 99 %) je stran hkrati pisala »Možna megla« (hero), »Nevihta … Nad vasjo dežuje, višek ~15 mm/h« (nowcast), »zelo suho« (rosišče) in »možnost dežja« (stavek), čeprav je hitro vprašanje ob njej že kazalo »Sneg«.
Vzrok: radar odbojnosti dežja in snega ne loči (moker sneg da visoko odbojnost → worker je razglasil »nevihto«, čeprav je CAPE 0), dežemer snega slabo zazna (trenutno 0,0 mm/h), lestvica rosišča je poletna.

- **Vrsta padavin je ocena iz temperature zraka**, na treh mestih z isto mejo (do 0,5 °C sneg, od 2,5 °C dež, vmes dež s snegom; ista kot `_qaRainRun()`): `precipKind()` v `app.js`, `precip_kind()` v `tools/inject_current_weather.py` in `_radVrsta()` v `worker.js`. Preverja `test_parity.precip_vrsta`. Postaja vrste padavin ne meri: stran piše »ocena«, ne »meritev«.
- **Hero**: `getCondition(obs, when, radarWet)` vrne »Sneženje« / »Dež s snegom«, ko je ob ledišču `precipRate > 0` ALI radar nad Rečico kaže ≥ 0,5 mm/h in je vlaga ≥ 80 % (`_ncPrecipNow`, nastavi ga nowcast). `updateBgFromObs()` ima sneg pred nočjo, dežjem in meglo. Dež s snegom ima ikono `sleet` ne glede na ozadje (`_condIconName`).
- **Nowcast** (`_ncRender()`): ob ledišču značka »Sneg« / »Dež s snegom«, nevihte in toče ne razglaša (ozračje je stabilno), jakost je označena kot groba (radar mm/h je za dež). Za Rečico odloča temperatura postaje, drugje `okolje.t` iz workerja (modelska temperatura doline, **ne višine kraja**: Solčava in Logarska sta hladnejši). Worker ob ledišču postavi `nevihta/jedro = null`, `toca = false` in push obvestilo pove »Sneg« namesto »Nevihta«/»Dež«.
- **Ni narejeno:** količina snega iz radarja (Z–R za dež precenjuje/podcenjuje, ne trdi nič), temperatura po višini kraja za druge vasi, urna napoved »Padlo danes« za sneg (kumulativa dežemera je za sneg nezanesljiva), ikona dežja ponoči (`night` v `_WXCOND_ICON` ima prednost pred oznako »Dež«, zato je ob nočnem dežju ikona luna; opazka ob pregledu, zunaj te naloge).
- **Po deployu workerja preveri** `/nowcast` (polji `vrsta` in `okolje.t`); do takrat stran uporablja temperaturo postaje (za Rečico enako) in je za druge vasi brez vrste (privzeto dež).
- **Čip »Sneg na tleh« v glavni ploščici** (26. 11. 2026, `#hero-snow` v `.hero-chips`): ročna meritev lastnika iz `data/snegofili-recica.json` (isti vir kot `/snegofili/`; vnos z `tools/snegofili_recica.py`). **Viden samo, ko je ZADNJA meritev mlajša od 72 h (`HERO_SNOW_MAX_H` = `RECICA_STALE_H`) in > 0** (izmerjena ničla na naslovnici ni prikazana). Vedno označen »ročna meritev, danes ob 7:40«, ne zlit z modelom (MTR sneg) ali dežemerom. `heroSnowChipHtml()` v `app.js` ↔ `hero_snow_chip_html()` v `inject_current_weather.py` je namerna podvojitev (`test_parity.hero_sneg_cip`); injektor ga zapiše v statični HTML (urni `prerender-current.yml`), da ga JS ne odkrije šele po nalaganju (CLS), JS (`renderHeroSnow()`, največ en klic na 10 min) ga ob prihodu osveži ali skrije. Nova meritev = samo commit datoteke; naslovnica jo pokaže ob naslednjem nalaganju, statični izris ob naslednjem urnem teku. **CLS čipa še ni izmerjen na živi strani** (lokalni strežnik brez stiskanja ga ne reproducira): po deployu preveri `visual-watch`.

## Dežemer in taljenje snega (`precipMelt`, 27. 11. 2026)

Dežemer IREICA1 je prekucni in **neogrevan** (Filip): sneg ob ≤ 0 °C obleži v lijaku (0,0 mm), nato ga čez uro ali več stali toplejši zrak ali sonce in zapiše kot »dež«, ko nič ne pada
(26. 11. 2026: ob 6–13 h 0,0 mm kljub rasti odeje z 9 na 17 cm, ob 14–17 h 1,7 mm pri 0,6–0,7 °C in soncu; Filip potrdil, da je bilo suho). Isto velja za ivje/slano v lijaku ob prvem jutranjem soncu (0,3–0,5 mm).

- **`tools/melt_precip.py`** razvrsti ure s padavinami v `precip` / `melt` / `uncertain` (serija zaporednih ur, vrzel do 1 ure ne prekine). `melt`: nobena ura serije ni ≥ 1,5 °C (`LIQUID_T`), v prejšnjih 12 h je temperatura padla na ≤ 0,5 °C (`COLD_T`, hladen lijak) IN je v seriji sonce ≥ 10 W/m² (`SUN_MIN`).
  `uncertain` (osamljen drobec ≤ 0,5 mm ponoči pri ledišču) se NE šteje za taljenje. Nočne padavine ob 0…1,5 °C (moker sneg se tali sproti) so `precip`. **Pragovi so presoja iz nekaj dogodkov, ne umerjeni**; edino preverjanje je 26. 11.
- **`precipMelt` v `history.json`** (mm, del `precipTotal`, ne dodatek) piše `update_history.py` iz 5-min podatkov (`hours_from_ecowitt()`: prirastki kumulative `rainfall.daily`, ne max−min po uri; en dan pred mesecem je samo kontekst). `precipTotal` se ne spreminja (rekordi, arhiv, članki).
  **Polje manjka = ni izračunano** (dnevi pred uvedbo, ERA5, dnevi z < 20 urami meritev, ročno postavljen seštevek); 0 = izračunano, brez taljenja. Zapis dneva se pri vsakem teku povozi, zato polja ne piši ločeno od `update_history.py`.
  Ecowitt ima 5-min ločljivost samo ~90 dni nazaj: za backfill poženi `update-history.yml` z mesecem (`month=2026-10`, `2026-11`).
- **Prikaz:** dnevna stran arhiva (`gen_daily_pages()`) ima vrstico »od tega taljenje snega v dežemeru« (samo ≥ 0,1 mm). **Stran starega meseca se ne prepiše brez `force`** (`gen_daily_pages` preskoči obstoječe), zato strani iz oktobra (27. in 28. 10.) vrstice ne dobijo sama; `generate-seo-pages.yml` nima vhoda `force`, skripta `--force` pa prepiše vse dnevne strani (velik commit), zato ga ne poganjaj zaradi dveh dni. Dnevi v tekočem mesecu se prepišejo vedno.
- **Ni narejeno:** ploščica »Padlo danes« in mesečna tabela, FB/IG, `export_dataset.py`/Zenodo CSV (nimajo stolpca), zgrešene padavine (sneg, ki nikoli ni prišel v dežemer: odeja 9 → 17 cm, dežemer 1,7 mm), obravnava ob ledišču v MTR/`/tocnost-napovedi/` (padavine postaje so tam še vedno surove).
  Test: `tools/test_melt_precip.py` (v `parity.yml`), `validate_history.py` preveri `precipMelt ≤ precipTotal`.

## Vodostaj — izmerjeno pred modelom, pragovi po postajah

**Stran `/vodostaj-savinje/` (13. 11. 2026) kaže tudi pritoke.** `fetch_arso_basin()` iz ARSO XML vzame postaje na Savinji + reke iz `TRIB_RIVERS` (Dreta, Lučnica, Bolska, Paka, Ložnica, Hudinja, Voglajna …) v `BASIN_BBOX`; seznam je ugibanje, ker iz peskovnika ARSO ni dosegljiv. **Po prvem teku `vodostaj-forecast.yml` preberi dnevnik**: izpiše tudi postaje v okolici, ki se niso uvrstile — če je med njimi pritok, ga dodaj. Pritok brez pragov ARSO ostane **neocenjen** (siv), enotni približek 80/200/400 velja samo za Savinjo (`card_level()`). `fetch_arso_stations()` ostaja samo Savinja, ker ga uvaža MeteoGasilec. Naslov/h1/opis dobijo ime prvega pritoka samo, če ga ARSO meri.

**Živa struga in merilna lata (13. 11. 2026, `vodostaj-savinje/reka.js`, ročno pisana).** Hero na `/vodostaj-savinje/`: canvas z delci, ki tečejo po Savinji (hitrost in širina struge iz IZMERJENEGA pretoka, log lestvica), pritoki kot veje, postaje kot boje; pod njim lata (trapezni prerez struge, gladina z valovi, prag 1.–3. ARSO kot črte, za Letuš še avgust 2023 = 1100 m³/s). **Prikaz, ne simulacija**: hitrost delcev ni izmerjena hitrost vode, višina vode na lati je sorazmerna s pretokom do 3. praga (ne s cm vodostaja; razmerje pretok–vodostaj ni premo), pritok brez pragov ARSO ima fiksno višino in opombo. Podatki: vgrajen posnetek (`#vod-data`) + `GET /arso-water?pritoki=1` (worker, Savinja + `ARSO_PRITOKI`, rob 5 min; klic ob nalaganju in nato največ na 5 min, samo ko je zavihek viden). **Meritev starejša od 2 h (`STALE_MIN`) ali prenos ne uspe = voda MIRUJE in pill to pove** (nikoli »živo« samo zato, ker je prenos uspel). Brez JS ostane statična shema (SVG, ki ga vidijo iskalniki). Višina hero platna je rezervirana (`HERO_H` v JS = `.vod-live-stage` v CSS generatorja, test to primerja; CLS 0,001), animacija steče 0,6 s po `load`, stoji zunaj zaslona, ob skritem zavihku in ob `prefers-reduced-motion`. **Podvojitve (preverja `test_parity.vodostaj_reka`):** `cardLevel`/`cardLabel`/`THRESH` v `reka.js` ↔ `card_level`/`card_label`/`THRESHOLDS`; `ARSO_PRITOKI` v workerju ↔ `TRIB_RIVERS`. `reka.js` ima `?v=<md5>` pečat (`reka_ver()`), zato po spremembi poženi `vodostaj-forecast.yml`.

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

## Open-Meteo: glave `X-RateLimit-*` in čakanje ob 429 (8. 12. 2026)

Vsak odgovor Open-Meteo nosi `X-RateLimit-Limit` (600 na minuto), `-Remaining`, `-Cost` (klic s 560 točkami šteje več kot 1), `-Window` (60 s) in `-Reset` (epoha v sekundah, konec okna). Ob 429 zato **ne čakamo na slepo 20/40 s**, ampak do ponastavitve okna (`Retry-After` ima prednost, 1–60 s, brez glav ostane privzeto čakanje): `_omWaitMs()` v `worker.js` (`_mkFetchOM`, torej modelske karte), `om_wait_seconds()` v `gobe_model.py` (`fetch_forecast`) in `winter_engine.py` (`fetch_open_meteo_retry`). Tri kopije so namerna podvojitev: `test_parity.om_cakanje_429`. **Ni narejeno:** brskalniški ovoj v `app.js` (`_archFetch`: ne vemo, ali Open-Meteo izpostavi glave prek CORS), ostali Python odjemalci (`verify_forecasts.py`, `log_*.py`, `build_forecast_archive.py`) in vnaprejšnje zmanjšanje hitrosti po `Remaining`. Odgovora 429 z glavami živo nismo videli (samo 200): oblika `Reset` ob 429 je domneva.

## Meje Cloudflare — od 10. 9. 2026 plačljiv plan (Workers Paid)

Worker je na **Workers Paid** (5 $/mesec). Meje niso več dnevne in trde, ampak
mesečne z doplačilom — kar pomeni, da prekoračitev zdaj **stane denar, namesto
da bi stran padla**. Prejšnja pravila so bila pisana za brezplačni plan; kar od
njih velja naprej in kar ne, je spodaj.

Kaj se je s prehodom spremenilo (in kaj to odklene):

- **CPU: 10 ms → 30 s na invokacijo.** To je bila najbolj boleča meja. Zaradi
  nje sta bila `COMP_BACKFILL_MAX = 2` in ločen cron urnik za ICON/celice (glej
  opombo pri `_cronRenderIconAndCells`). Meja je zdaj 26 (celo okno animacije)
  s časovnim proračunom `COMP_BACKFILL_MS`.
- **Podzahteve: 50 → 1000 na invokacijo.** Kompozit radarja lahko v enem tiku
  prenese ploščice za več okvirjev.
- **KV zapisi/delete/list: 1000 na dan → ~1 M na mesec vključenih.** Prej je
  bila to najtesnejša meja v celem projektu.
- **Durable Objecti: 400.000 GB-s/mesec vključenih.** `LightningLogger` je prej
  sam pojedel ~83 % brezplačne dnevne kvote; zdaj je udoben.
- **Zahteve: 100.000/dan → 10 M/mesec vključenih**, potem doplačilo. Napake
  `HTTP 429, error code: 1027` za ves preostanek dneva ni več.

Kaj velja naprej:

- **Pravilo »noben klic iz `app.js` pogosteje kot na 5 minut« ostane**, a ni več
  varovalka pred izpadom, ampak pred računom. Pri 25-sekundnem utripu en sam
  odprt zavihek naredi 3456 zahtev na dan. Preden ga kje zrahljaš, si v
  nadzorni plošči Cloudflare postavi mejo porabe.
- **Endpoint, ki ga brskalnik kliče v zanki, naj še vedno ne dela KV zapisa ali
  `list` ob vsakem klicu.** KV je za to napačno orodje ne glede na plan.
- Widget »koliko je trenutno online« (odstranjen 9. 9. 2026, ker je delal ~70 %
  vseh zahtev na worker: utrip na 25 s + `kv.put` + `kv.list` ob vsakem klicu,
  stran je popoldne padla z 1027) se **v tej obliki še vedno ne vrača**.
  Vrnitev je zdaj mogoča, a prek Durable Objecta s hibernacijo WebSocketa ali
  Analytics Engine, ne prek KV. Endpoint `/online` je do takrat prazna
  vljudnostna lupina za stare predpomnjene odjemalce.
- Workers AI ostaja pri 10.000 brezplačnih Neuronih/dan, nad tem se obračuna —
  zato `IDENTIFY_DAILY_CAP` ni več trda nujnost, ampak izbira stroška.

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
  **Rezultat (objava 15. 12. 2026 ob ~21:00 UTC, preverjeno 18. 12. 2026):** `deploy-worker.yml` uspel, `api.meteorec.si/health` vrne 200 in `ok: true`, naslov workers.dev kaže Cloudflarovo stran »There is nothing here yet« (ugasnjen). Kartica `weatherireica1` (Metrics, 24 h): **~12 k invocations** (izhodišče 924,1 k, cilj < 330 k), torej padec za več kot 98 %; v 7-dnevnem grafu je promet po 16. 12. blizu ničle. Tuja naprava (Opera TV OMI/4.21.2.50, Maribor) ni naša in je nismo mogli ustaviti; po ugasnitvi do workerja ne pride več. Ali Cloudflare zahteve, zavrnjene na workers.dev, še obračuna, ni potrjeno (pogledaj Billing → Usage).
  **Povratek:** `workers_dev = true` v `wrangler.toml` in ponovna objava prek `deploy-worker.yml`. Samo stikalo v nadzorni plošči ne zdrži: naslednja objava ga povozi z vrednostjo iz datoteke.
- Ker `api.meteorec.si` leži v coni, lahko tja postaviš WAF ali omejitev hitrosti (npr. po User-Agent), preden zahteva pride do workerja.

## Javni vnosi: omejitve po IP in zgornje meje (29. 10. 2026)

Pregled `worker.js` je našel javne POST-e brez zaščite; popravljeno, preizkus `tools/test_worker_abuse.mjs` (v `parity.yml`, 23 mutacij v `mutation_check.py`).

- **`/push/subscribe`** (vse štiri veje: meteorec, crnivec, migrena, gobe) sprejme samo **https naslov znanih push strežnikov** (`PUSH_HOST_OK`: FCM,
  Mozilla, Windows, Apple; brez vrat). Prej je bil sprejet poljuben URL, worker pa je nanj pošiljal POST z VAPID podpisom (odboj) in lažne naročnine so
  lahko zapolnile seznam (5000) in izrinile prave. **Nov push ponudnik = nov vzorec v `PUSH_HOST_OK`**, sicer njegovi naročniki dobijo 400. Prijave: 30/uro/IP.
- **`_ipLimited(env, request, ime, max, ttl)`** je skupni blag ščit (KV ni atomaren, vzporedni klici mejo malo presežejo): `/napovej/vnos` 10/dan (brez
  tega bi mreža napovedi zasedla vrh lestvice), `/igra/rezultat` in `/crnivec/igra/rezultat` 60/uro, `/blog-comments` 15/uro (vsak komentar pošlje
  e-pošto in šteje v oceno), `/observations` 10/uro. Lestvice iger: slovar igralcev največ 1000 (`_capPlayers`), sicer ga napolnijo naključni id-ji.
- Telo, ki ni objekt, in polja, ki niso nizi, dajo 400/ne 500; globalni `catch` ne vrača več `e.message`.
- **Ni narejeno:** časovno neodvisna primerjava skrivnosti (`===` pri Bearer), preverjanje `ts` pri Paddle webhooku (ponovitev ujetega zahtevka;
  Paddle ob ponovnih poskusih morda podpiše znova, zato brez dokaza ne spreminjam), nov atomaren števec (Durable Object).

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

## Kritični CSS in odloženi GTM na naslovni strani (6. 10. 2026)

PageSpeed (mobile) je za `/` javil 1,9 s zadržanega prvega izrisa (`style.min.css` 45 KiB +
`fonts.css`) in 5,2 s dela glavne niti, od tega 290 KiB GTM/gtag. Zato:

- **Kritični CSS je izpeljan, ne ročen.** `tools/critical_css.mjs` (Playwright) naloži stran v 12
  stanjih (telefon/namizje × tema × nov/napredni/preprosti pogled) in v `index.html` med
  `CRITICAL-CSS:START/END` zapiše pravila za prvih ~1,5 zaslonov + `@font-face` iz
  `fonts/fonts.css`. Celoten `style.min.css` se naloži brez blokiranja (`rel=preload` + `onload`,
  `<noscript>` rezerva). Osvežuje ga `minify-assets.yml` (`continue-on-error`); zastarel blok
  povzroči kvečjemu kratek drugačen izris, ne zlomljene strani. `node tools/critical_css.mjs`
  poženi tudi ročno, če spremeniš zgornji del strani.
- **Element brez postavitve šteje, če ga skriva LASTNO pravilo** (`display:none`, `[hidden]`) in
  je starš viden — brez tega pravilo, ki skriva pasico, manjka in se pasica pred celotnim CSS
  pokaže neoblikovana (prva različica: 10–24 % slikovnih pik drugačnih, zdaj < 0,3 %).
  Preverjeno z zakasnjenim `style.min.css`.
- **GTM in gtag.js se naložita ob prvi interakciji ali 5 s po `load`** (`GA_DELAY_MS` v `<head>`).
  Kdor odide prej brez interakcije, v GA ni zabeležen. Samo `index.html`; ostale strani
  (generatorji) imajo še vedno običajen snippet.
- **Inter ima slovensko podmnožico** (`fonts/Inter-sl-normal-400.woff2`, 5,5 KiB, samo
  Č č Š š Ž ž Ć ć Đ đ; `tools/build_inter_sl_subset.py`, enkratno, izhod je commitan). Preloadana je
  ona, ne polni `latin-ext` (133 KiB). V `fonts/fonts.css` je deklarirana **za** vsakim
  `latin-ext` obrazom Inter (5 uteži) — pri istem fontu ima prednost kasneje deklariran obraz
  za znake v svojem `unicode-range`; polni `latin-ext` ostane kot rezerva in se naloži le, če
  stran rabi znak zunaj podmnožice (preverjeno: na naslovni se ne naloži). Če v podmnožico
  dodaš znake, popravi `UNICODES` v skripti IN `unicode-range` v `fonts.css`. Lab FCP (lokalni
  Lighthouse) se zaradi tega ni premaknil (2,56 s s preloadi in brez; brez preloadov 2,85 s) —
  merilo je PageSpeed na živi strani.

### Zavihki se na širokem zaslonu ne lomijo (CLS na namizju, 5. 11. 2026)

Živa stran je imela na namizju (1280 px) CLS 0,16–0,21 (v avditu 0,11–0,40): ob ~2,1 s je `.tab-nav-wrap` skočil z 84 na 49 px in potisnil vse pod seboj (`ticker-wrap`, hero) za 34 px navzgor. Vzrok: z rezervno pisavo (`Inter Fallback`) so bili gumbi vseh 11 zavihkov skupaj ~2 px preširoki, zadnji se je zalomil v drugo vrstico; po prihodu Interja in polnega CSS je vse stalo v eno. Popravek: `@media(min-width:75em){.tab-nav{flex-wrap:nowrap}}` (`style.css`, tudi v kritičnem CSS). Presežek pade v odmik ovoja (.5rem). Enota je `em`, ne `px`: pri večji privzeti pisavi brskalnika se meja premakne skupaj z gumbi. Pod 1200 px zavihki še vedno prehajajo v drugo vrstico (končno stanje je tam 2 vrstici, ni skoka). CLS na namizju: 0,158 → 0,005.

- **Merjenje namiznega CLS je mogoče samo s stisnjenimi odgovori**: `python3 -m http.server` brez gzip/brotli ne reproducira premika (HTML se naloži prepozno, polni CSS in pisave so že tu). Uporabi strežnik z gzipom/brotlijem ali živo stran (Playwright, CDP omejitev 200 kB/s, 150 ms, CPU 4×, `PerformanceObserver('layout-shift')` z `sources`).
- **Nov zavihek ali daljša oznaka** lahko na ≥ 1200 px preseže vrstico (`flex-wrap:nowrap` tam ne lomi): preveri `scrollWidth` proti `clientWidth` na `.tab-nav` pri 1200 px; če je zavihkov preveč, jih je treba prestaviti v spustni meni, ne vrniti prelom.

### Čuvaj videza žive strani (`visual-watch.yml`, 5. 11. 2026) in `display:contents` v kritičnem CSS

Smoke test pove, da stran obstaja, varuh svežine, da so podatki sveži; **videza ni gledal nihče** in je CLS 0,16–0,21 na namizju (zavihki, glej zgoraj) visel teden dni. `tools/visual_watch.mjs` meri na ŽIVI strani (Playwright, CDP 200 kB/s + 150 ms + CPU 4×): CLS na 390 in 1280 px (**mediana treh tekov**, meja 0,10), vodoravni razliv pri 360 px na šestih ključnih straneh in axe (serious/critical) na `.hero-b` v obeh temah. Ob preseženi meji workflow odpre issue `visual-fail` (osveži opis, brez komentarja ob vsakem teku), ko je spet v redu, ga zapre. Teče po vsaki objavi Pages in dnevno ob 08:50 UTC. Odločitveno logiko (mediana, meje) preverja `tools/test_visual_watch.mjs` (v `parity.yml`).

- **Prvi zagon je takoj našel drugo napako: CLS 0,172 na telefonu.** Vzrok je `critical_css.mjs`: `.hero-b .hero-left{display:contents}` nima škatle (`getClientRects()` je prazen), zato ga je generator štel za neprikazanega in pravilo je manjkalo v kritičnem CSS. Do prihoda celotnega CSS je bila glavna ploščica flex (159 px), potem mreža z `grid-area` (180 px); čip »od včeraj« je skočil 38 px, vse pod njim tudi. Zdaj `visible()` šteje `display:contents` element za viden, če je viden njegov prvi otrok (**pravilo velja za vsak nov `display:contents` element nad pregibom**). CLS na telefonu: 0,172 → 0,011–0,040. Test: `test_hero_ploscice.py` zahteva obe pravili tudi v kritičnem CSS.
- **Odzivnost (INP, 5. 11. 2026)**: četrta meritev v čuvaju. Štirje dotiki pod CPU 4× (`INP_STEPS`: »Pokaži podrobnosti«, zavihka MTR in Zdaj, spet podrobnosti), najdaljši dotik (`worstInteraction()`: dogodki z istim `interactionId` so en dotik), mediana treh tekov. **Prvi izmerek: telefon 352–528 ms, namizje 568–640 ms; zavihek MTR je najpočasnejši (~560 ms)**, kar je po CWV »slabo« (> 500 ms), čeprav je pod 4× omejitvijo (srednji telefon). Meja issue-ja `INP_MAX` = 800 ms je zato **varovalka pred poslabšanjem, ne cilj**; nad `INP_POOR` = 500 ms poročilo samo opozori. Zmanjšanje (npr. odlog dela ob preklopu zavihka) je ločena naloga: najprej profil `switchTab()`. Ob izboljšavi spusti `INP_MAX`. **Profil (19. 11. 2026, Playwright, CPU 4×):** klik na MTR je ~270 ms (telefon) oz. ~390 ms (namizje), od tega skripta le ~80 ms (`renderMtrCard` ~77 ms) in ~90 ms spodnje meje; ostalo je risanje (slog, postavitev ~11 000 px dolgega zavihka), ne `switchTab()`. Zato odlog JS dela ne pomaga; pomaga `content-visibility:auto` na blokih pod hero kartico (konec `style.css`, »Zavihek MTR«): telefon ~270 → ~150 ms, namizje ~390 → ~220–280 ms (hrupno); CLS in velikosti grafov pri pomikanju nespremenjeni. Živega INP ni bilo mogoče primerjati (peskovnik): po deployu preveri `visual-watch`; če je napaka (grafi, skoki pri pomikanju), pravilo odstrani. Nov blok na zavihku MTR pod herom: dodaj ga v isti selektor.
- Čuvaj je namerno **samo živa stran** (lokalni strežnik brez stiskanja ne reproducira premikov). Meja 0,10 je Core Web Vitals »dobro«; ob dežju in prihodu radarja (nowcast nad hero kartico, Filipova odločitev) lahko telefon preseže mejo za en dan: to je vsebina, ne napaka v kodi, in se issue zapre sam.

### Delo glavne niti in prvi izris naslovne strani (6. 10. 2026, drugi krog)

Profil (Chromium, CPU 4× počasnejši, brez omrežja): skript je bil < 1 s od ~11 s dela glavne niti — ostalo
je bilo **risanje**, ne JS. Zato:

- **Okrasna platna (hero, mreža, pokrajina, zvezdno nebo) stečejo šele 1,5 s po `load`** (`_decoReady`),
  stojijo, kadar platna ni na zaslonu (`IntersectionObserver`, `_watchVisible`) ali ob
  `prefers-reduced-motion`, in jih časovnik (`_scheduleFrame`) vleče na 15–25 sl./s (zvezdno nebo) oz.
  20 sl./s (hero, pokrajina) na dotik. Prej je bil »preskoči 2 od 3 sličic« še vedno `requestAnimationFrame`
  ob vsakem vsync-u: brskalnik je 60× na sekundo opravil poln cikel sličice (Commit 5,2 s → 0,7 s).
  Polnozaslonsko zvezdno nebo teče ponoči — PageSpeed je merili ob 21:10, zato je bil »Other« 18,5 s.
- **Velikost platna pokrajine se bere ob spremembi** (`ResizeObserver`, `_artDirty`), ne v vsaki sličici
  (`getBoundingClientRect` v zanki = prisiljena postavitev vsako sličico).
- **`init()` steče po prvem izrisu** (dvojni rAF/`setTimeout` na dnu `app.js`) — prej je takoj po
  razčlenitvi zasedel glavno nit in je prvi izris čakal nanj. Uvoz `history.json` je po prvem valu
  (`_whenIdle`), `_insStore()` pomni razčlenjeno shrambo (25 klicev je vsakič razčlenilo ~0,5 MB JSON).
- **Piškotna pasica je na vrhu `<body>`** in jo pokaže razred `cookie-need` na `<html>` (skripta v `<head>`).
  Ob prvem obisku je ona LCP element (največji besedilni blok); na dnu strani se je izrisala šele po razčlenitvi
  vsega HTML. Odstavek uporablja sistemsko pisavo.
- **`.countdown-fill` animira `transform`, ne `width`** (prehod širine je ob vsakem popravku, 1/s, v vsaki
  sličici sprožil postavitev, za zmeraj). `.skel-shimmer` ima 3 ponovitve, ne neskončno (ob nedosegljivem viru bi
  prerisoval background-position v nedogled). CSS zvezd je na telefonu 16, na namizju 30 (prej 55).
- **Dve funkciji `beaufort()`** sta se prekrili (druga vrača `{bf,name}`): kartica vetra je pisala
  »Beaufort: undefined«. Druga se zdaj imenuje `beaufortGust()`.
- Lightning WebSocket ima eksponentni zamik (10 s → 5 min), en časovnik naenkrat.
- Inter ima podmnožico tudi za **kurzivo** (`Inter-sl-italic-400.woff2`, 2,7 KiB; `latin-ext` kurziva je 60 KiB).
- **Lighthouse na lokalnem strežniku ni merilo za LCP**: Lantern v simulacijo vključi vse, kar se je v
  opazovanem sledu končalo pred LCP, na localhostu torej tudi 290 KiB JS (LCP 4–6 s ob FCP 2,1 s). Za LCP
  poglej PageSpeed na živi strani ali opazovane čase pod CDP omejitvijo omrežja (`Network.emulateNetworkConditions`).

### Layout shift, prazne zahteve in leni paket kode (7. 10. 2026, tretji krog)

Pravi CLS smo prvič izmerili s **pravimi podatki pod omejitvijo omrežja** (Playwright, CDP `Network.emulateNetworkConditions`
+ `Emulation.setCPUThrottlingRate`, `PerformanceObserver('layout-shift')` s `previousRect`/`currentRect`): 0,78 (nov obiskovalec) in 0,26
(napredni pogled) → 0,02 / 0,03. Vzroki in popravki:

- **Ponudba pogleda (`#mode-intro`) je bila v kritičnem CSS brez pravila, ki jo pokaže**: `critical_css.mjs` je iskal
  elemente z `[hidden]`, JS pa `hidden` po nalaganju odstrani, zato pravilo `html[data-mode-intro="1"] .mode-intro[hidden]` ni našlo
  elementa in je manjkalo. Celoten CSS jo je pokazal šele ob prihodu (~4,6 s v počasnem omrežju) in potisnil vso stran za ~390 px.
  Generator zdaj pri preizkusu ujemanja odstrani `[hidden]`. **Preizkus kritičnega CSS z zakasnjenim `style.min.css` ne zadošča, če
  JS v tem času že spremeni stanje** — merjenje je treba ponoviti z omejenim omrežjem.
- **Rezervna pisava `Inter Fallback`** (`fonts/fonts.css`: `local('Arial')` + `size-adjust 107,06 %`, `ascent-override 90,49 %`,
  `descent-override 22,56 %`) je v `font-family` za Inter v `style.css` (31 mest + Space Grotesk). Ob zamenjavi pisave se besedilo ne
  preoblikuje več.
- **Vrstica stanja (`.status`)** ima od prvega izrisa širine končnih besedil (`min-width` v `ch` na `#status-text`, `#updated`,
  `#local-time`, monospace): sicer se je ob prihodu podatkov prelomila drugače in vse pod njo se je premaknilo za ~22 px.
  `_syncAlertBarHeight()` ob **pravem** opozorilu še vedno premakne stran (za višino pasice) — to je vsebina, ne napaka.
- **`/google-weather-alerts` in `/ai-brief` vrneta 200** z `error:"no_key"` (prej 503): manjkajoči ključ je nastavitev, ne izpad;
  odjemalec bere `error` v telesu, 503 pa je ob vsakem nalaganju pustil napako v konzoli (Best Practices 93). Ko ključe nastaviš,
  ni treba spremeniti nič.
- **Open-Meteo arhiv/zgodovinska napoved/ansambel** gredo skozi ovoj `fetch()` v `app.js` (vrh datoteke): predpomnilnik 6 h v
  `localStorage` (odgovori < 150 kB, skupaj ≤ 500 kB, najstarejši odpadejo — `wx-history-v1` si deli ~5 MB in ga ne sme izpodriniti),
  enaki klici si delijo odgovor, vzporedno največ 2, ob 429 en ponovni poskus. Pred tem je stran ob enem nalaganju poslala do 9 zahtev
  na `archive-api` in dobivala 429. Test: `tools/test_om_fetch.mjs` (v `parity.yml`).
- **`<td>` brez glave** v tabeli »toplotna karta po letih« (`twh-grid`): leto je zdaj `<th scope="row">`, stolpci `scope="col"`.
- **Leni paket kode** (`app-lazy.min.js`, ~73 kB): `tools/minify_assets.mjs` razreže `app.js` pri vrstici `// @@LAZY-PACK` (od tam do
  konca datoteke je trenutno razdelek »METEO NERD« z glosarjem, skupnostjo, nevihtno karto, srednjeročno/dolgoročno napovedjo).
  Paket se naloži ob prvem klicu katere od njegovih funkcij ali po ~20 s mirovanja; v `app.min.js` stojijo **nadomestki** z istimi
  imeni (`_lazyStubs`, prvi stavek bundla), ki ob klicu naložijo paket in pokličejo pravo funkcijo (vrnejo obljubo). Build z `acorn`
  preveri: (1) v paketu so samo deklaracije; (2) jedro in `index.html` (inline `onclick`, vgrajene skripte, `ime(` v nizih) uporabljajo
  iz paketa samo **funkcije** — za spremenljivko build pade z jasnim sporočilom. **Nova koda za konec `app.js` gre torej v paket**
  (ne sme imeti stavkov, ki se izvedejo ob nalaganju); če jo mora poklicati jedro, mora biti funkcija. Nerazrezan `app.js` (razvoj,
  testi, profiliranje) deluje brez paketa. Izbrani razdelek je en sam, ker je statična analiza pokazala, da je preostala koda prepletena
  (switchTab, applyObs, refresh* kličejo funkcije vseh razdelkov) — nadaljnji paketi zahtevajo ročen pregled klicnih mest.
- **Source map** (`valid-source-maps`) NI narejen: mapa je ~1,5 MB in bi pri vsakem buildu napihnila git zgodovino; opozorilo je
  neocenjeno v PageSpeedu.

## Snežna karta (`/zima/snezna-karta/`, 20. 10. 2026)

**Generalka na sintetični zimi (29. 10. 2026):** `tools/test_winter_scenario.py` (v `parity.yml`) podtakne `winter_engine.fetch_open_meteo()` sintetično
napoved (topel začetek → snežna fronta → žled → mraz), požene pravi `main()` in generatorje strani v kopiji repozitorija ter preveri smer izračunov
(meja sneženja, sneg po pasovih, žled, poledica, gore) in da v strani ne pride `None`/`NaN`. `tools/test_snezna_karta.mjs` (ročno, Playwright) požene
`karta.js` v brskalniku na sintetičnem `/sneg-karta.json`. Našel je napako: ura, za katero ICON-D2 nima podatka (sega 48 h od svojega teka), je
pisala »model nikjer ne napoveduje sneženja« -- zdaj »za izbrano uro model nima podatkov«. Živega Open-Meteo odgovora to še vedno ne nadomešča.

Ideja po Neurje.si »Snow Map« (sneženje po urah, meja sneženja, skupni novi sneg na eni karti). Izvedba je naša, po vzorcu `/primerjava-modelov/`:

- `worker.js` `/sneg-karta.json` (`_snegKarta()`): mreža 0,1° (ista geometrija kot `MK_*`), **ICON-D2** prek Open-Meteo, urno do +48 h: `sn` (sneženje, enota 0,1 cm), `ln` (meja sneženja, enota 10 m), `z` (višina modelske celice). KV `sneg_karta_v1`, 30 min; endpoint ob klicu ne dela zapisa.
- Meja sneženja = `freezing_level_height` − `SK_SNOW_LINE_OFFSET_M` (250 m) — namerna podvojitev `SNOW_LEVEL_OFFSET_M` iz `winter_engine.py`, preverja `test_parity.konstante_workerja`.
- `tools/generate_snezna_karta_page.py` piše samo besedilo/FAQ in JS; vse številke se računajo v brskalniku (skupno = vsota ur od zdaj do izbrane ure). Ni v nobenem workflowu: po spremembi ga poženi ročno in commitaj.
- **Ni uradna napoved in ni višina snežne odeje**; mreža 0,1° ne razloči dolin in pobočij — stran to pove. Brez podlage z imeni krajev in brez zooma (Neurje.si ima C-LAEF 1 km + MapTiler); nadgradnja bi bila Leaflet kot na `/meteogasilec/karta/`.
- **Živega Open-Meteo odgovora ob pisanju ni bilo mogoče preizkusiti** (peskovnik brez dostopa): JS je preizkušen na sintetičnih podatkih. Po deployu workerja preveri `/sneg-karta.json` (oblika `hourly.snowfall`/`freezing_level_height` ob `models=icon_d2` z eno samo vrsto modela).
- Koda je v skupnih datotekah `zima/snezna-karta/karta.js` in `karta.css` (piše jih generator, `?v=` datum); isti JS poganja stran in **vdelano karto na vrhu `/zima/`** (`#sk-app` z `data-compact`/`data-view`/`data-hours`; hub jo vdela prek `snow_map_assets()` v `generate_zima_page.py`). Ne podvajaj JS-ja v hub.
- **Animacija in podlaga (24. 11. 2026, po Neurje.si-jevi »Animaciji sneženja«; Filipova izbira: interaktivno na strani, ne video):** gumb ▶ vrti napoved z `requestAnimationFrame` (`play()` v JS, hitrost ×1/×2/×4 ur na sekundo), med urami se polje **linearno prehaja** (`fieldAt()`; kjer ena od ur nima podatka, tudi vmesna nima), prekrivni sloj se riše iz **bikubično interpoliranega** polja (`sample(…, soft)`, Catmull-Rom, vrednosti v središčih celic ostanejo) na 6-kratni gostoti mreže, barvna lestvica je zvezna (`ramp()`; mejniki in enote kot prej, barve so svetlejše zaradi temne podlage). Na sliki so ura (po 5 min), datum, oznaka vira (»ICON-D2, modelska napoved, ne meritev«), kraji (14, `CITIES`; Murska Sobota samo od 600 px širine zaradi ure) in časovnica z dnevi (dotik časovnice = preskok); v celozaslonskem načinu (`⛶`, ni na iPhonu, kjer element ne podpira fullscreen) dotik predvaja/ustavi. **Gradivo za FB/IG je posnetek zaslona ali zaslonski posnetek predvajanja**: ura in vir sta zato na sliki. Izris je še vedno 0,1° (okoli 8 × 11 km): gladko gibanje ni večja natančnost in stran to pove.
- **Relief (`zima/snezna-karta/relief.webp`, 1360 × 600, ~50 kB)** je temno senčena podlaga v ISTEM okvirju kot mreža workerja (lon 13,3–16,7, lat 45,4–46,9): enkraten, ROČEN `python3 tools/build_snow_relief.py` (`pip install tifffile imagecodecs`, Copernicus GLO-30 z AWS, 8 ploščic ~150 MB, 28 s); izhod je commitan. **Če se okvir mreže (`MK_*` v workerju) spremeni, relief ne ustreza več in ga je treba zgraditi znova.** Podlaga je samo prikaz; licenčna navedba (Copernicus DEM, © DLR / Airbus) je v opombi pod karto. Brez slike (nalaganje ne uspe) karta deluje na ravni temni podlagi. **Koda je v `JS_SRC`/`CSS_SRC` v `generate_snezna_karta_page.py`, ne v `karta.js`**: ta datoteka se vsakič prepiše (`write_assets()`).
- **Test:** `tools/test_snezna_karta.mjs` šteje pobarvane točke PREKRIVNEGA sloja prek `data-px` na platnu (podlaga je pobarvana povsod, kanal alfa ne pove nič), preveri relief (`data-rel`), predvajanje, premor in da ročna izbira ure ustavi predvajanje. Ob spremembi izrisa poženi tudi pregled z živim odgovorom (`curl …/sneg-karta.json`, Playwright, posnetek `.sk-map` pri 390 in 1200 px). **Ni narejeno:** izvoz v MP4/WebM iz brskalnika (MediaRecorder), animacija ločljivosti 2,5 km (GeoSphere AROME iz razvojnega okolja ni dosegljiv), 15-minutni koraki (model je urni).
- Stran je v `CORE`, `llms.txt` in na hubu `/zima/`.

## Modelske karte (zavihek na naslovni strani, 22. 10. 2026)

Zavihek »Modelske karte« (meni Napoved, `#tab-modelmaps`, `initModelMaps()` v lenem paketu `app.js`) kaže **samo izhod numeričnih
modelov** — ne meritev, radarja, strel ali opozoril (Filipova odločitev). Spremenljivke: padavine od zdaj in v 3 h, sneg (ICON-D2),
temperatura 2 m, ničta izoterma, veter 10 m s puščicami, sunki, CAPE, oblačnost, tlak z izobarami. Prikaz: ena karta, dva modela
drug ob drugem ali razlika A − B (diverging lestvica); dotik karte pokaže vrednosti vseh modelov na točki.

- **Viri so trije, vsi na isti mreži 0,1°** (`lat0/lon0/d/nx/ny` nosi odgovor, zavihek ničesar ne podvaja): `/modeli-karta.json`
  (padavine, temperatura, sunki), **`/modeli-karta2.json`** (`_modeliKarta2()` v workerju: veter + smer, oblačnost, tlak, CAPE,
  ničta izoterma; KV `modeli_karta2_v1`, 60 min) in `/sneg-karta.json` (naloži se šele ob izbiri »Sneg«). Karta2 prevzame `t0`
  osnovne karte (če ni starejša od 5 h), da se koraki ujemajo.
- **Vsaka spremenljivka ima svojo časovno os**: `_mmIdx()` poišče korak vira, najbližji skupnemu drsniku (največ 1,5 h razlike),
  sicer ni podatka. Sneg se sešteva po urah od `t0` skupne karte; če snežni podatek okna ne pokriva, je `null`, ne ugibanje.
- **Model, ki spremenljivke nima, je izklopljen, vrednosti se ne izmišlja**: C-LAEF nima ničte izoterme (ima tlak `msl`; `snowlmt` je meja
  sneženja, druga količina), IFS nima ničte izoterme (v workerju so to `null` polja; `_mmHas()`). CAPE je v 3-urnem koraku **največ**, ostalo trenutna vrednost.
- **CAPE ni napoved neviht** in tako piše (potrebna sta sprožilec in CIN). Mreža 0,1° ne razloči dolin — pove se pod karto.
- Izris je canvas (brez Leafleta, kot snežna karta); maska Slovenije je obris `SLO_POLY`, narisan na skrito platno.
- **Namerna podvojitev**: lestvice in polja v `MM_VARS` ↔ `MK2_VARS` v workerju; preverja ju `test_parity.modelske_karte`
  (skupaj z `_mk2Reduce`, časovno poravnavo in snegom). Nova spremenljivka = polje v `_mk2Build()` + vnos v `MM_VARS`.
- **Prva izdelava traja 15–60 s in lahko ob 429 odpove** (23. 10. 2026: prvi dan je zavihek obtičal na skeletonu, `/modeli-karta.json` in
  karta2 sta vračala samo AROME, ker Open-Meteo iz workerja ni odgovarjal): nepopolna izdelava (`failed`) je sveža samo 5 min
  (`MK_PARTIAL_TTL_MS`, velja tudi za `/modeli-karta.json`), popolna a potekla karta2 se postreže takoj in osveži v ozadju
  (`ctx.waitUntil`, polje `refreshing`), ob 429 se čaka 20/40 s. Zavihek se pokaže s prvim virom, ki prispe, drugi se vgradi naknadno;
  spremenljivka brez vira je izklopljena.
- **Obremenitev Open-Meteo**: ena izdelava karte2 je 560 točk × 3 modeli (+ 6 kosov GeoSphere); gradi se samo ob obisku, največ
  enkrat na uro. Skupaj s `/modeli-karta.json` in `/sneg-karta.json` je to že blizu brezplačne dnevne kvote Open-Meteo — če se pojavi
  429, podaljšaj `MK2_TTL_MS`, ne dodajaj poskusov.
- **7. 11. 2026: zavihek je kazal prazne karte, ker je GeoSphere (AROME) vrnil `timestamps: []` (`reference_time` star 3 dni, vir zastal).** Worker je to sprejel kot veljaven model s samimi `null`, `/modeli-karta.json` je imel samo ta prazen AROME (`failed:["open-meteo"]`), odjemalec ga je štel za vir in zgradil prazno ogrodje; `/modeli-karta2.json` je medtem visel >120 s (429 + čakanje). Popravek: prazen tek GeoSphere je napaka, model brez ene vrednosti se ne vrne (`_mkHasData`), prvi klic Open-Meteo ima ponovitve kot karta2 (`_mkFetchOM`), odgovor nosi `errors` z razlogom, odjemalec zavrže modele brez vrednosti in ima rok 70 s. Razlog napake Open-Meteo pri `/modeli-karta.json` (verjetno 429: vse tri karte delijo kvoto) se vidi šele v `errors` po deployu.
- Živega Open-Meteo odgovora za celotno mrežo ob pisanju ni bilo mogoče preizkusiti do konca (429 iz skupnega izhoda peskovnika):
  oblika odgovora je preverjena na 140 točkah in AROME na vseh. Po deployu workerja preveri `/modeli-karta2.json`.
- **AROME je zamenjan s C-LAEF AlpeAdria 1 km (27. 11. 2026).** GeoSphere je `nwp-v1-1h-2500m` in `ensemble-v1-1h-2500m` **ugasnil 4. 11. 2026**; zato je
  bil zavihek od tedaj brez GeoSphere vira (zgoraj opisani »prazen tek« 7. 11. je skoraj gotovo ta ugasnitev, ne začasna težava). Zdaj `_mkClaef()` / `_mk2Claef()`
  (`worker.js`, skupni `_claefFetch()`, pretvorbo parametrov delata čisti `_claefP1()` in `_claefP2()`) berejo `nwp-v2-1h-1km`: `tp` je količina v uri (NE kumulativa kot `rr_acc`),
  `2t`, `10fg` m/s (skalar), `10u`/`10v`, `msl` Pa, `tcc` že v % (AROME je imel delež), `cape`. Ključ modela je `claef` (do 4. 11. `arome`), KV ključa sta `modeli_karta_v2` in
  `modeli_karta2_v2`. Test: `test_parity.claef_pretvorba` (enote). **Odgovora GeoSphere v2 (`reference_time`, oblika geojson) iz razvojnega okolja ni bilo mogoče preizkusiti**
  (proxy 403, imena parametrov so iz `…/metadata`): **po deployu preveri `/modeli-karta.json` in `/modeli-karta2.json` (model `claef`, `failed` prazen; oblačnost med 0 in 100,
  tlak okoli 1000 hPa, sunki smiselni) in zavihek Modelske karte**.

## WeatherNext 3 pod drobnogledom (`/weathernext/`, 8. 12. 2026)

Stran samo s podatki Google WeatherNext 3 (Filip: »samo s podatki iz weathernext«). Dva dela: **napoved naprej** (najnovejši tek, 15 dni) in **preverba** (tek izpred 15 dni ob meritvah IREICA1).
**Napoved naprej je Filipova odločitev (8. 12. 2026: »imam dovoljenje, naredi«), čeprav pisnega Googlovega dovoljenja za javni prikaz realnih podatkov v pošti ni** (Googlovo sporočilo s 7. 12. potrdi samo dostop, glej `docs/wn3-pogoji.md`, razdelek »Odločitev 8. 12. 2026«). Ne sprašuj ga znova; dovoljenje, ko pride, priloži v ta dokument.

- **Zajem** `tools/fetch_wn3_page.py` (korak v `wn3-log.yml`, dvakrat na dan in način `page`): (1) `forward`: najnovejši popoln tek ob 00/06/12/18 UTC (`rank_full_runs()`, samo teki s +360 h; vmesni imajo 48 h), ure od lokalne polnoči danes (`forward_leads()`), zemljevid Slovenije za **jutri**; ob napaki ostane prejšnji `forward` iz datoteke. (2) Pretekli del (ključi na vrhu): tek 00 UTC izpred `RUN_AGE_DAYS` = 15 dni, `drop_future()` zavrže vsako uro z lokalnim datumom od danes ali mlajšo od 1 h, zemljevid za **včeraj** iz teka predvčerajšnjim (D+1). Oba dela: celica `CELL_0P05` (dno doline, ne najbližje vozlišče), urno temperatura in rosišče 0,05° s p10/p25/p75/p90, padavine 0,1° (povprečje, p50/p75/p90), na 3 ure veter, oblačnost po slojih, tlak (p10/p90), obsevanje.
- **Generator** `tools/generate_weathernext_page.py` + ročno pisana `weathernext/wn.css`, `wn.js` (`?v=` pečat): hero s karticama Danes/Jutri, 01 pahljača temperature z oznako »zdaj«, 02 dnevi (ploščice: najhladnejša noč, najtoplejši dan, največ padavin, sneg ali suhi dnevi), 03 padavine, 04 oblaki in sonce, 05 veter in tlak, 06 zemljevid (Jutri/Včeraj × najnižja/najvišja/padavine, canvas na reliefu `zima/snezna-karta/relief.webp`), 07 negotovost po dnevih; preverba: 08 pahljača z meritvijo (bela), 09 dnevi z izmerjenimi Tmin/Tmax in »zadetkom«, 10 razpon proti dejanski napaki, 11 D+1..D+3 od izida (`wn3-forward-log.csv`). Napoved naprej, starejša od `FWD_MAX_AGE_H` = 48 h od teka, se ne prikaže (stran pokaže samo preverbo). `assert_past()` velja za preverbo. JS bere nabor po `data-set` grafa (`p` = preverba, `f` = napoved). Na ozkem zaslonu grafi drsijo vodoravno (`.wn-scroll`, dostopna regija).
- **Obvezno na strani**: oznaka »eksperimentalni, niso validirani za rabo v praksi« (pod herom), napotilo na ARSO in navedba `ATTRIBUTION` (© Google LLC, CC BY 4.0 za pretekle, Googlovi pogoji za realne, opis sprememb). Meritev je vedno bela; barve serij so preverjene z `validate_palette.js` na podlagi #0b1424. »Delež članov s padavinami« je razred iz kvantilov (vsaj 50/25/10 %), ne verjetnost; dnevni razpon (p10/p90 urnih vrednosti) ni kvantil dnevnega ekstrema; vrsta padavin je ocena iz temperature (pravilo `precipKind`).
- **Zastavica `WN3_PUBLIC_FORECAST`** (`log_wn3.public_forecast()`, privzeto vklopljena po Filipovi odločitvi 8. 12. 2026): repozitorijska spremenljivka `WN3_PUBLIC_FORECAST=false` izklopi napoved naprej (`fetch_wn3_page.py` je ne prebere in ne ohrani, `forward_ok()` je ne prikaže, kartice z napovedjo se ne izrišejo), nato `wn3-log.yml` z `mode=page`. Neznana vrednost šteje za izklop. Pasice na naslovnici zastavica ne skrije (statični HTML). Nov javni izpis realnih podatkov WN3 mora spoštovati zastavico (test v `test_wn3_log.py`).
- Ob napaki zajema ali testa korak obnovi stari `data/wn3-page.json` in stran (nič od teka ne gre v commit). Vrstica v `REGISTER` (60 h), `CORE`, `llms.txt`, `related_links()`. Test: `tools/test_weathernext_page.py` (v `parity.yml`). Dnevnik `wn3-forward-log.csv` ostane z zamikom (samo pretekli dnevi).
- **Naslovnica (8. 12. 2026, Filip: »novo, ekskluzivno, gumb, ki bo takoj viden vsem«):** pasica `.wn-promo` (značka NOVO, povezava na `/weathernext/`) pod vrstico stanja, na telefonu `order:0` (nad navbarjem; temperatura je pri 390 px ~343 px od vrha), vidna tudi v preprostem pogledu; statični HTML s stalno višino in pravili v kritičnem CSS (brez CLS). Na telefonu je dvovrstična, brez besede »Google«, pod 380 px brez »AI napoved« v naslovu. Povezava je tudi v meniju Napoved. **Odstrani pasico, ko stran ni več nova** (HTML + blok »Pasica NOVO« na koncu `style.css`, nato `npm run minify && node tools/critical_css.mjs`).
- **Kartice za FB/IG** (8. 12. 2026): `tools/generate_weathernext_cards.py` (ROČNO, HTML + SVG, posnetek s Chromiumom) → `og/weathernext-kartica-1..4.jpg` in `og/weathernext-zgodba.jpg`, besedila v `docs/fb-weathernext.md`. Številke iz istih funkcij kot stran in iz `data/test-napovedi.json` (povzetek pod primerjavo AI modelov je izračunan). Kartici 1 in 2 nosita napoved teka in nastaneta samo, če tek ni starejši od 30 h; izris pade, če vsebina seže čez rob. Vsaka kartica ima oznako »eksperimentalni podatki« in © Google LLC.
- **Ni narejeno:** arhiv več tekov (vsak dan se prepiše isti JSON), primerjava zemljevida z meritvami drugih postaj, OG slika strani, napoved naprej na naslovnici. **Živo preizkušen je samo pretekli del**; napoved naprej je preizkušena na sintetičnih podatkih: po prvem teku `wn3-log.yml` (način `page`) preveri, da `data/wn3-page.json` ima `forward` z današnjim tekom in da stran pokaže Danes/Jutri.

## Primerjava modelov (`/primerjava-modelov/`, 7. 10. 2026)

Zamisel je Neurje.si-jeva primerjava modelov (ICON-D2, ICON-EU, ALADIN/SI, C-LAEF 1 km), prirejena našim
možnostim. `tools/generate_primerjava_modelov_page.py` piše samo besedilo, FAQ in tabelo »kdo je doslej držal«
(D+1 MAE iz `data/test-napovedi.json`, osvežuje jo `test-napovedi-daily.yml`); **vse številke se nalagajo v
brskalniku**, ker se modelski teki menjajo čez dan, GitHubov cron pa zamuja ure.

- **Točka (Rečica)**: ICON-D2, ICON-EU, ECMWF IFS iz Open-Meteo, C-LAEF AlpeAdria 1 km + pas ansambla (10.–90. percentil)
  iz GeoSphere Austria (`nwp-v2-1h-1km` in `ensemble-v2-1h-1km`, `dataset.api.hub.geosphere.at`, CC BY 4.0, CORS odprt). Do 4. 11. 2026 je bil tu AROME 2,5 km (ugasnjen).
  `tp` je količina v zadnji uri, sunek `10fg` v m/s × 3,6, ansambel `2t_p10`/`2t_p90`.
- **Karte (Slovenija)**: `worker.js` `/modeli-karta.json` (`_modeliKarta()`) sestavi mrežo 0,1° (35 × 16 točk) za
  vse štiri modele, korak 3 h do +48 h, in jo drži 30 min v `COUNTER_KV` (`modeli_karta_v2`) — brskalnik ne
  sme sam klicati 560 točk (omejitve API-jev), zapis KV pa se naredi največ enkrat na 30 min, ne ob vsakem klicu.
  GeoSphere ima omejitev **5 zahtevkov/s in 240/uro** ter URL do ~2 KB, zato točke gredo v kosih po 100.
  Podatek nosi svojo geometrijo (`lat0/lon0/d/nx/ny`), zato je stran ne podvaja. Obris Slovenije generator
  prebere iz `app.js` (`SLO_POLY`) in pade, če ga ne najde.
- **Poštenost**: C-LAEF AlpeAdria 1 km je od septembra 2026 javen (operativen od 18. 6. 2026), a **nima arhiva napovedi, zato na `/test-napovedi/` nima ocene in stran ne trdi, da je v dolini boljši**.
  0,1° je pregled vzorca, ne zamenjava za polno ločljivost — to piše pod kartami. ICON-D2 sega 48 h od svojega teka, zato je zadnji korak zanj prazen
  (karta to napiše). C-LAEF nima arhiva v `/test-napovedi/`, zato tam nima ocene. **ICON-D2 arhiv IMA** (probe `om-models-probe.yml`, 28. 11. 2026): `icon_d2` / `dwd_icon_d2` imata
  `previous_day1` od 3. 3. 2024 (100 % ur), `previous_day2+` ne (model sega 48 h). **Ni pa nov podatek** (probe `--diff icon_d2,icon_seamless`, 365 dni, 8732 ur, 28. 11. 2026): `previous_day1` temperature je pri obeh v 100 % ur enak (razlika < 0,05 °C, največ 0,40 °C), ker `icon_seamless` (»ICON« na semaforju) pri D+1 vzame ICON-D2. **Samostojne vrstice ICON-D2 na `/test-napovedi/` ne dodajaj**; D+2 in dlje ICON-D2 nima.
  **IFS 9 km (`ecmwf_ifs`) je drug podatek kot `ecmwf_ifs025`** (probe 8. 12. 2026, 365 dni, 8418 ur: povprečna |razlika| temperature pri D+1 0,54 °C, največ 4,0 °C, enaka v 5,9 % ur), semafor pa uporablja samo `ecmwf_ifs025` (25 km).
  **Arhiv `previous_dayN` 9 km sega le do 1. 10. 2025** (`previous_day1` 46 % ur v 900-dnevnem oknu; `previous_day2` od 3. 1. 2025), torej je krajši od glavne lestvice (od 15. 6. 2024). Zato ga ne dodajaj v glavno tabelo: bil bi mesec proti dvema letoma, drugo merilo.
  **Odprto:** vrstica »ECMWF IFS 9 km« v ločeni tabeli na istih dneh (kot AI ansambli, `AI_REFERENCE` v `compute_forecast_test_metrics.py`); terja `ecmwf_ifs` v `build_forecast_archive.py` z ločenim začetkom arhiva in prilagoditev besedila strani. Dokler tega ni, o 9 km modelu na strani ne trdi nič.
  **DWD SMI (vlaga tal za gobe, 8. 12. 2026): ni uporabljen.** `smi` na `opendata.dwd.de` je polje ICON-D2 (modelska vlaga tal), »Bodenfeuchteindex SMI« UFZ je mHM za Nemčijo; model gob (`gobe_model.py`) že bere `soil_moisture_3_to_9cm` iz Open-Meteo. `opendata.dwd.de` je iz razvojnega okolja nedosegljiv, zato polja nismo videli. Ne dodajaj, dokler ni primerjave z izmerjenimi najdbami, ki bi pokazala dobiček. `dwd_icon_d2_native` ima arhiv samo od 22. 9. 2026, `dwd_icon_d2_ruc_native` ga nima,
  AICON je `dwd_aicon_global_native` (arhiv od 21. 10. 2026), `ncep_aigfs025` od 22. 1. 2026 z luknjami (~76 % ur). LACE (september 2026) poroča o **pozitivnem odklonu padavin v Alpah, pozimi na 1 km močnejšem kot na 2,5 km**.
- **Sneg C-LAEF (27. 11. 2026): višine snega NI.** Open-Meteo `snow_depth` za `geosphere_claef_austria` je prazen (enota »undefined«), v GeoSphere API v2 parametra `sd` ni (samo `sf`, `rain`, `tp`, `snowlmt`). Mogoče je
  samo novi sneg (`snowfall`, Open-Meteo pretvori vodni ekvivalent z 0,7 cm/mm; `sf` iz GeoSphere je kg/m²). Trditev »C-LAEF je najnatančnejši pri višini snega« s temi viri ni preverljiva.
  **Beleženje:** `tools/log_claef_snow.py` (korak v `test-napovedi-daily.yml`, `continue-on-error`) zapiše dnevno napovedi snega C-LAEF, ICON-D2 in IFS za 8 ARSO postaj (`data/claef-snow-log.csv`: novi sneg po dnevih,
  višina ob 7:00 samo kjer jo model ima, višina modelske celice in postaje); ocena `python3 tools/ai/eval_claef_snow.py` proti `data/arso-snow-live.csv` (višina odeje; novi sneg = pozitiven prirastek odeje, to je približek).
  **Pod 15 dni sklepa ni**; prvi zajem 27. 11. 2026. Vrstica v `REGISTER`, test `tools/test_claef_snow_log.py`. **Ni narejeno:** C-LAEF v snežni karti (`/sneg-karta.json`) in v Snegofilih; sprememba ni smiselna, dokler ocena ne pokaže koristi.
- Stran **ne bere postaje**, notranjih meritev torej ni.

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

## Preprost ⇄ napredni pogled domače strani

Domača stran ima dve različici, med katerima obiskovalec preklaplja z gumbom
**Prikaz** na vrhu (in s ponudbo na dnu strani):

- **preprosto** — samo trenutno vreme, dnevni povzetek, obeti, radar in
  7-dnevna napoved, večja pisava, brez zavihkov;
- **napredno** — vse, kot doslej.

Kako je narejeno:

- Izbira se hrani v `localStorage` pod `wx-mode`, postavi jo inline skripta v
  `<head>` (kot tema), tako da ob nalaganju ni preskoka. Deljive povezave:
  `?pogled=preprosto` / `?pogled=napredno`.
- **Privzeto je napredno** — brez izbire, brez JS in za pajke se torej ne
  skrije nič. Tega ne obračaj: preprosti pogled skriva večino vsebine in bi
  kot privzetek stran osiromašil tudi za iskalnike.
- Skrivanje je v `style.css` (razdelek »PREPROST ⇄ NAPREDNI POGLED«) po načelu
  **allowlist**: v `#tab-current` ostane vidno samo tisto, kar ima razred
  `simple-keep`. **Nova kartica na domači strani je torej v preprostem pogledu
  samodejno skrita** — če sodi med bistvene, ji dopiši `simple-keep`.
- V `app.js` je logika pri `setWxMode()` / `chooseWxMode()`. Delo, ki polni
  skrite kartice ali drži odprto povezavo (strele, pelod, vremenska umetnost,
  kamere, normale …), je v `init()` ovito v `runAdvancedOnly()` — v vrsto gre
  in se izvede šele ob preklopu na napredni pogled. Novo tako delo dodajaj
  enako.

### Naslovnica: nad pregibom samo bistvo (1. 11. 2026)

Zavihek »Zdaj« je imel ~37 kartic. Zdaj je nad pregibom: hero, obeti, »Zakaj je danes takšno vreme«, dnevni povzetek, Dolina zdaj, radar, kamere in MTR (graf z 14 dnevi + 3 dnevi napovedi). Vse ostalo je v `#more-wrap` pod gumbom **»Pokaži podrobnosti«** (`initMoreToggle()` v `app.js`, izbira v `localStorage` `wx-more-open`).

- **Ovoj je zložen z višino 0 + `overflow:hidden` + `visibility:hidden` + `inert`, NE z `display:none` ali `<details>`**: grafi tako še merijo širino, IntersectionObserver pa jih ne šteje za vidne. Elementi in id-ji ostanejo v DOM-u (JS, pajki). Brez prehoda višine (CLS). Ob odprtju se sproži `resize`.
- **Nova kartica na naslovnici gre privzeto v `#more-wrap`**; nad pregib sodi samo, če je odgovor na »kakšno je vreme zdaj in kaj sledi«. Preprosti pogled ostane allowlist (`simple-keep`); ovoj nima `simple-keep`, torej je v njem skrit sam.
- Kakovost zraka + Agrometeo in Pelod na naslovnici sta `hidden` (podvojeno z zavihkoma Okolje); elementi so ostali, ker jih polni JS.
- Dolinski dvoboj je od istega dne zložen del kartice »Dolina zdaj«. Nič ni združeno v nove kartice (grafi 24 h, sonce/luna …): to je nadaljnji korak, ki zahteva spremembe v `app.js`.
- Po spremembi zgornjega dela strani: `npm run minify && node tools/critical_css.mjs` in commitaj `index.html`.

### Ponudba izbire pogleda se pokaže pred prvim izrisom (CLS, 1. 10. 2026)

`#mode-intro` je prej odkril `initModeUI()` v `app.js` po nalaganju — nov obiskovalec
(ravno tisti, ki ga meri Google) je dobil skok strani za ~380 px, CLS na telefonu 0,285
(»slabo«). Zdaj inline skripta v `<head>` (ista kot za `wx-mode`) postavi
`data-mode-intro="1"`, CSS pa ponudbo pokaže že ob prvem izrisu; `hideModeIntro()`
oznako pobriše. CLS na telefonu: 0,06. **Nov element nad vsebino, ki ga odkrije JS, naj
dobi isto obravnavo** (odločitev v `<head>` ali rezerviran prostor), ne `hidden=false` po
nalaganju.

## Črnivec (`/crnivec/`) — izmerjeno s postaje DRSI, vozišče je ocena

Humorna stran »Kako je čez Črnivec?« ima od 25. 9. 2026 pod statusom seznam
**»Čez Črnivec zdaj«** (temperatura, vozišče, sneg, megla, veter —
`check_rows()` v `tools/generate_crnivec_page.py`).

- **Na prelazu je prava vremenska postaja DRSI** (Direkcija RS za
  infrastrukturo, postaja 201; 262 je Gornji Grad). Meri na 10 minut:
  temperatura, vlaga, rosišče, veter, sunki in dnevne padavine. **Temperature
  cestišča ne objavlja.** Vir je seznam, ki ga bere javna stran ceste.si/vreme.
  Ta ni dokumentiran API, zato ga `worker.js` `/crnivec-drsi` bere z robnim
  predpomnilnikom 5 minut (`cf.cacheTtl`), tako da DRSI dobi največ en klic
  na 5 minut ne glede na obisk. Navedba vira (DRSI) je obvezna.
- **Meritev je stara največ 40 minut** (`DRSI_MAX_AGE_MIN`), sicer vrstica
  pade na model ali reče »ni meritve«. Megla in veter **nimata modelske
  rezerve**: model je za Rečico na dnu doline, megla ali veter tam pa nista
  megla ali veter na 902 m.
- **Vozišče je vedno ocena**: `black_ice_category()` iz `winter_engine.py`
  (ista formula kot na `/zima/`, uvožena), z izmerjenimi vhodi, kjer so, in
  padavine zadnjih treh ur (`weather["now"]` iz `compute_pass_weather`).
- **Indeks poganja izmerjena temperatura** (od 25. 9. 2026), kadar je
  meritev sveža. Prej je šel iz modela za Rečico z gradientom in je lahko
  kazal »Cesta je suha«, ko je bilo na prelazu že pod ničlo. Sneg ostaja iz
  modela, ker ga DRSI ne meri. Na vseh **štirih** mestih velja isto pravilo:
  - `with_measurement()` + `fetch_drsi_crnivec()` v `tools/crnivec_zones.py`
    (stran, OG kartica in tema zgodbe `CRNIVEC`);
  - `uporabiStanje()` v JS strani;
  - `_drsiCrnivec()` v znački `/crnivec/znacka.svg` v `worker.js`.

  Kjer je temperatura izmerjena, je tako tudi označena (kartica, »Posodobljeno«,
  OG slika, zgodba). Kadar je kakšna druga vrstica »nevarno«, indeks pa
  zelen/rumen, se izpiše `check_warn_text()`.
- **Megla in mokra cesta v naslovu in merilniku** (8. 10. 2026; kamera je kazala gosto
  meglo in mokro cesto, stran pa »Cesta je suha«): `pick_zone()` da ob vlagi na prelazu
  ≥ 97 % (`FOG_RH_STOP`, izmerjena, kot vrstica Megla) in > 5 °C cono **tak-tak** namesto
  »suho k popr« -- kopije: `pickZoneLive()` na strani, `badge` v `/crnivec/znacka.svg`
  (`worker.js`). Naslov, opis in vrstica indeksa gredo prek `status_for()` ↔ `stanjeNaslov()`:
  megla > mokro vozišče (`measured_wet()`: dež zadnje ure ALI danes padlo in rosišče ≤ 1,5 °C
  pod temperaturo) > besedilo cone. Vidljivosti nihče ne meri, megla je sklep iz vlage.
  Pri ledu in snegu (verige, spolzko) ostane, kot je. **Kamero (`CAM_URL`) vedno poglej**,
  preden razglasiš stanje ceste za pravilno.
- **»Naslednjih 6 ur«** (`forecast_hours()`/`forecast_sentence()`, dodano
  25. 9. 2026) pod statusom kaže ure +1, +3 in +6: temperaturo, padavine in
  oceno vozišča. Vhodi so `next_hours` iz `compute_pass_weather`. Razlika
  meritev−model se prenese v napoved in **linearno izzveni v 6 urah**
  (`NEXT_BIAS_HOURS`), sicer bi temperatura med »zdaj« in »čez uro« skočila.
  Stavek primerja temperaturo + vozišče zdaj z **najhujšo** uro (prvo, ki
  doseže najvišjo raven), ne s prvo slabšo — sicer bi omenil »4 °C ob 14:00«
  in zamolčal sneg ob 18:00. Megle in vetra napoved nima (model je za dno
  doline). Statični izris je iz jutranjega teka, JS ga ob živi napovedi
  prepiše.
- **Model prelaza je umerjen z meritvami DRSI** (`compute_pass_calibration`
  v `winter_engine.py`, od 25. 9. 2026). Preračun iz doline z gradientom ne
  vidi nočne inverzije: primerjava z meritvami je pokazala, da je ponoči
  ~3 °C prehladen, podnevi ~1,5 °C pretopel in je v treh od štirih
  septembrskih noči napovedal »visoko« nevarnost poledice pri 5–6 °C na
  prelazu. Vsak dan se iz zadnjih 10 dni (zgodovina DRSI + Open-Meteo
  `past_days`) izračuna povprečno odstopanje po uri dneva. Zunaj učnega
  obdobja je napaka padla z 2,1 na 1,0 °C, ponoči z 2,8 na 1,1 °C. Popravek
  velja za `next_hours`, `temp_cal_c` in poledico v `special`, **ne pa za
  indeks** (ta ima meritev) in ne za `/zima/`. Ob napaki je `calib` `None` in
  stran to v opombi pove. Profil prostega ozračja (925/850 hPa) sem preizkusil
  in je enako slab v nasprotno smer (~3 °C pretopel), zato ga ne uvajaj kot
  »izboljšavo«.
- **»Na poti v službo in domov«** (`commute_windows()`, 25. 9. 2026): termina
  6:00–8:00 in 14:00–16:00 za danes in 3 dni (`COMMUTE_HOURS`/`COMMUTE_DAYS`
  v `winter_engine.py`, vhodi `commute_hours` po istem vzorcu kot
  `next_hours`, z umeritvijo DRSI). Termin je povzetek svojih ur: najslabša
  raven, najnižja temperatura, najslabše vozišče in padavine v terminu (prva
  ura termina nosi padavine iz ure pred njim, zato se ne šteje). Pretečen
  termin danes je »že mimo«. JS kopija `izrisiVoznje()`/`povzemiOkno()` teče
  na istem živem klicu Open-Meteo (`forecast_days=4`). Posamezna ura je v
  obeh jezikih ena funkcija (`eval_hour()`/`oceniUro()`) za ta pas in za
  »Naslednjih 6 ur«.
- **»Vreme na Črnivcu za 7 dni«** (`week_html()`, 25. 9. 2026, ključna beseda
  »vreme črnivec 7 dni«): `compute_pass_daily()` v `winter_engine.py` (izhod
  `weather["daily"]`) -- najnižja/najvišja temperatura na 902 m z isto
  umeritvijo DRSI po uri dneva, padavine, najvišja verjetnost, nov sneg
  (`snow_fraction`) in najslabša poledica (`black_ice_category_for_hour`).
  Dan 0 je samo preostanek današnjega dne. **Samo strežniški izris**, brez JS
  kopije (dnevni povzetek se čez dan malo spremeni). Na telefonu je tabela
  preurejena v vrstice z oznako nad vrednostjo (CSS, `data-l`).
- **»Posebne razmere · 48 ur«** (`special_items()`): sneg po dnevih, začetek,
  meja sneženja in verjetnost padavin, poledica (`compute_black_ice_for_location`
  z umeritvijo) in megla (regionalni `data["fog"]`: prelaz nad, na robu ±100 m
  ali pod oceno zgornje meje jutranje megle). Samo strežniški izris iz
  jutranjega teka, čas izračuna je izpisan. Brez posebnosti je ena vrstica.
- **»Črnivec proti dolini«** (`valley_compare()`, 25. 9. 2026): meritev DRSI
  na prelazu proti meritvi DRSI v Gornjem Gradu, obe iz `/crnivec-drsi`.
  Višini postaj (903 m in 428 m) sta iz DEM, v `DRSI_ELEV_M` v
  `crnivec_zones.py`. Razlika se primerja s pričakovano za 475 m (−3,1 °C,
  ±1,5 °C): inverzija, manjša razlika, običajna ali večja. Obe meritvi morata
  biti sveži (40 min) in narejeni v razmiku največ 30 minut, sicer se kartica
  skrije. **Primerjava prelaza s preračunanim modelom je prepovedana**: to bi
  bila konstanta gradienta (−3,5 °C vsak dan), ne podatek.
- **»V zadnjih 60 minutah«** (25. 9. 2026): sprememba temperature, vlage,
  vetra in padavine v zadnji uri. Izračuna jo `_drsiTrend()` v `worker.js` iz
  zgodovine postaje DRSI (`vremenski_podatki`, 10-minutni zapisi) in jo doda
  v odgovor `/crnivec-drsi` kot `trend`. Konca okna sta zaokrožena na 5
  minut, da je URL stabilen in ga `cacheTtl` ujame. Padavine upoštevajo
  polnočno ponastavitev `dailyRainMm`. Besedilo izriše samo JS
  (`izrisiTrend()`), statične različice ni, ker bi bila vedno stara.
- **»Zime na Črnivcu«** (`arso_section_html()`, 25. 9. 2026): meritve
  padavinske postaje **ARSO Črnivec** (id 3391, 848 m, od 2021) po sezonah
  (1. 7.–30. 6.): največja snežna odeja z datumom, dni z odejo, dni sneženja
  in skupni novi sneg. Vir je arhiv `meteo.arso.gov.si/webmet/archive/data.xml`
  (`group=dailyData0`, spremenljivke 85/88/89; ključi točk so minute od
  1. 1. 1800). Enkrat na dan se ves arhiv prenese v `data/crnivec-arso.json`
  (predpomnilnik, v `git add` koraku `zima-forecast.yml`). **Arhiv zaostaja
  3–4 tedne**, zato ni vir za trenutno stanje ali indeks, samo za zgodovino.
  Padavine so v predpomnilniku za poznejše umerjanje snežnega modela.
- **»Črnivec pravi …«** (`CRNIVEC_SAYS`, 25. 9. 2026): stavek prelaza v
  prvi osebi v oblačku pod opisom statusa. Vezan je na stanje: cona indeksa
  ali »megla«, kadar je megla verjetna in je cona suho/okoli ničle. Izbere se
  s FNV-1a nad `datum|stanje` (ASCII), ne s sha256, ker mora JS
  (`izberiRek()`) sinhrono dati isti indeks. To je ločeno od »Meteorec
  nasveta« (`QUOTES`), ki so šale, neodvisne od vremena.
- **Hierarhija strani je »odločitev v 5 sekundah«** (26. 9. 2026): na telefonu
  morajo biti status, gumba **Kamera v živo** in **Uradno stanje ceste**
  (`PROMET_URL`, promet.si) in začetek seznama »zdaj« v prvem zaslonu — zato
  je na telefonu glava brez maskote (gora je že v logotipu tik nad njo; dve
  gori sta delovali zmedeno), h1 pa čez vso širino. Meteorec je
  vreme, prevoznost/zapore so promet.si; gumb to ločnico pove z besedo.
  - Posebne razmere gredo **takoj pod status samo, kadar kaj velja**
    (`sp_alert` v `build_body()`, razred `has-alert` premakne vrstice na
    namizju); brez posebnosti je ena vrstica in ostane za vožnjami.
  - Živa zapora ima **pasico nad statusom** (`#crn-zapore-banner`, v
    `ZAPORE_JS`), a samo ob dejanskem dogodku; brez dogodka ali ob napaki
    vira ostane skrita. Razdelek »Zapore« z besedilom ostane spodaj (SEO).
  - Zgornja napisa con na merilniku (»TAK-TAK«, »VZEMI VERIGE«;
    `gauge_svg()`, samo stranska različica) sta na telefonu ~12 px in stojita
    pri 120°/60° (razred `crn-gl-top`, na namizju ju pomanjša CSS). Skrajna
    napisa ob straneh loka ostaneta, kot sta bila — Filipova odločitev
    27. 9. 2026. Deljena slika (`static=True`) je nespremenjena.
  - Kartic Temperatura/Snežna odeja ni več: temperatura je v seznamu, snežna
    odeja pa je dodatek k vrstici »Sneg« (`snowpack_text()` ↔ `SNOWPACK` v
    JS). Raven vrstice nosi samo nov sneg.
- `black_ice_category()` omeji rosišče na temperaturo zraka: za višje kraje
  je rosišče iz doline, temperatura pa preračunana, zato je bilo rosišče
  lahko nad temperaturo.
- Pravila so v Pythonu (statični izris) in v JS (`vrsticeSeznama()`,
  `cestaVrstica()`, `blackIceLive()`, `napovedUr()`, `stavekNapovedi()`,
  `calibAt()`, `primerjavaDoline()`, `izberiRek()`, `oceniUro()`,
  `povzemiOkno()`), kar je namerna podvojitev. **Če spremeniš eno, spremeni
  drugo.**
- **Stran živi na svoji domeni `crnivec.si`** (od 25. 9. 2026, domena pri
  Neoservu, DNS na Cloudflare). Filip je izrecno želel ločeno stran z ločeno
  domeno, ne preusmeritve na `meteorec.si/crnivec/`.
  - Generator piše `crnivec-site/` (stran + `manifest.json`, ikone,
    `robots.txt`, `sitemap.xml`). Stran gradi isti `page_shell()`, nato jo
    `to_crnivec_site()` prestavi: canonical/og:url na `https://crnivec.si/`,
    korensko-relativne povezave (glava, noga, CSS, pisave) absolutno na
    `meteorec.si`. Izjeme so v `CRN_LOCAL`. Shema je svoja (`site_schema()`):
    WebSite crnivec.si, avtor je isti `@id` kot na meteorec.si.
  - Streže jo worker `crnivec-si` brez kode, samo s statičnimi datotekami
    (`wrangler-crnivec.toml`, route `crnivec.si/*`). Objavi ga
    `zima-forecast.yml` takoj po commitu (push z `GITHUB_TOKEN` ne sproži
    drugih workflowov) in `deploy-crnivec.yml` ob ročni spremembi na `main`.
    GitHub Pages ima eno domeno na repozitorij (`CNAME`), zato ne Pages.
  - Živi podatki gredo še naprej na glavni worker; `crnivec.si` je zato v
    `ALLOWED_ORIGINS` v `worker.js`. Brez tega na strani ne dela nič živega.
  - `meteorec.si/crnivec/` je samo preusmeritev (`redirect_stub()`: noindex +
    canonical + takojšnja preusmeritev), isti vzorec kot stare ARSO objave.
    Pravi 301 da Redirect Rule v coni `meteorec.si`. Stran **ni** v `CORE`
    v `seo_audit.py` — ne vračaj je tja, ima svoj sitemap na crnivec.si.
  - `www.crnivec.si` → 301 na `crnivec.si` (Redirect Rule v coni `crnivec.si`).
  - **Znamka** (logotip, favicon, ikone PWA, FB naslovnica in profilna) je v
    `crnivec-brand/` (25. 9. 2026). Znak je ista gora kot maskota na strani
    (`mountain_icon_svg()`), na rdeči podlagi `#dc2626`. SVG-je piše
    `tools/build_crnivec_brand.py` (besedilo obrisano v poti iz `fonts/`),
    PNG/ICO pa `tools/render_crnivec_brand.mjs` (Chromium), ki jih tudi
    skopira v `crnivec-site/`. Oboje je ročno; generator strani samo kopira
    `BRAND_FILES` iz `crnivec-brand/`. Logotip na domeni je
    `/logo-crnivec.svg`, **ne** `/logo.svg` — to ime ima Meteorecova glava.
    Favicon (`favicon.svg`/`.ico`) je poenostavljen znak brez snega in obrisa
    gore, sicer se pri 16 px zlije.
  - Povezave z meteorec.si (hitre povezave na naslovni strani, vrstica
    Črnivec na `/zima/`, `/zima/prevoznost-prelazov/`, blog, `llms.txt`) in
    besedilo na slikah (OG, zgodba, deljena slika) kažejo na `crnivec.si`.
  - SEO/GEO (25. 9. 2026, po keyword researchu): `<title>` »Prelaz Črnivec:
    kamera, vreme in stanje ceste« (»kako je čez črnivec« v Googlu ni
    poizvedba, kamera/vreme/cesta so), razdelki so `<h2>`, pod dashboardom
    »O prelazu«, »Zapore« in FAQ (`faq_items()` → vidno besedilo in
    `FAQPage` iz istega seznama). Prelaz je `Place` s sameAs iz
    `PLACE_SAMEAS["Črnivec (prelaz)"]` (Wikidata Q8079815).
  - Na domeni so še `llms.txt`, `404.html` (`not_found_handling`), ključ
    IndexNow (isti kot za meteorec.si) — vse piše `write_site_files()`.
    Ping IndexNow pošlje `zima-forecast.yml` po objavi. `geo_audit.py`
    (`check_crnivec_site()`) preveri canonical, dolžino naslova, FAQPage in
    da te datoteke obstajajo.
  - **Žive zapore** (razdelek »Zapore«): `worker.js` `/crnivec-zapore`
    (`_crnivecZapore()`) bere GeoJSON prometnih dogodkov in del na cesti
    Prometno-informacijskega centra prek NAP (`b2b.nap.si`, HTTP Basic,
    secreta `NAP_USER`/`NAP_PASS`, račun in odobritev na nap.si) in obdrži
    samo R1-225 ali omembe Črnivca. Vir je za vso Slovenijo, zato ga bere
    največ enkrat na 5 minut (pomnilnik izolata + KV `crnivec_zapore`; Cache
    API na workers.dev ne deluje). Prikaz je samo JS (`ZAPORE_JS`), ker je
    zapora stanje. Brez secretov ali ob napaki blok ostane skrit in velja
    statično besedilo s povezavami — nikoli ne izpiše »ni zapor«, če vira ni
    prebral.

### Opozorila s prelaza na telefon (Web Push, 27. 9. 2026)

Gumb **»🔔 Opozorila«** je ikona v desnem delu vrhnje vrstice (`.crn-top-r`,
ob 🎮 igri; na telefonu samo ikona, od 600 px z besedo — 28. 9. 2026 prenova
glave) (`ALERTS_HTML`/`ALERTS_JS` v `generate_crnivec_page.py`; 27. 9. 2026 Filip:
takoj na vrhu, a en gumb, ne kartica — prvi zaslon ostane statusu) naroči
napravo na push obvestila. Kaj sproži obvestilo, povedo `title` gumba,
sporočilo ob vklopu (`#crn-alerts-status`) in FAQ. Brez podpore v brskalniku
je gumb skrit, na iPhonu ob kliku pove, da je treba stran dodati na začetni
zaslon. Pošilja jih `_cronCheckCrnivec()` v `worker.js` (5-minutni cron).

- **Ločen seznam naročnin** `push/crnivec-subs.json` (`CRN_PUSH_KEY`), ne
  `push/subs.json`. Kdor se naroči na crnivec.si, ne dobi vročine v Rečici in
  obratno. `_pushAll()` brez četrtega argumenta crnivec.si naročnikov ne
  doseže — tako mora ostati. Endpointi so isti `/push/subscribe`,
  `/push/unsubscribe`, `/push/send`, z `site: "crnivec"` v telesu.
- **Samo izmerjeno, nikoli model**: mraz (DRSI ≤ 0 °C, ponastavi ≥ 1 °C),
  padavine okoli ničle (dnevna vsota DRSI +0,2 mm pri ≤ 1,5 °C), sunki
  ≥ 70 km/h in nova zapora PIC na R1-225 (+ »ni več zapor«, ko se končajo vse,
  o katerih smo obvestili). Pragovi so `CRN_*` v `worker.js`; besedilo na
  kartici in v FAQ jih navaja — **če spremeniš prag, popravi tudi besedilo**.
- Obvestilo gre ob **prehodu** v stanje (histereza + 3 h hladilne dobe po
  vrsti), ne ob vsakem tiku. Prvi tek zapore samo zabeleži (ob uvedbi ni
  izbruha obvestil o delih, ki trajajo tedne). Napaka vira zapor nikoli ne
  pošlje »ni zapor«.
- **Tihi čas 22:00–5:00**: nič se ne pošlje in stanje se ne posodobi; prvi tik
  novega dne vremenska stanja ponovno oboroži, zato jutranja zmrzal pride ob
  5:00, tudi če je bila že sinoči.
- Brez naročnikov cron virov ne kliče.
- crnivec.si ima **svoj** `sw.js` (`SW_JS`, piše `write_site_files()`): samo
  push in klik, **brez predpomnjenja** — stran se ne sme zatakniti na stari
  različici. Na iPhonu push deluje le v nameščeni aplikaciji (Dodaj na
  začetni zaslon); kartica to pove.
- Lipa opozoril nima (ni postaje DRSI ne zapor v viru).

### »Kaj pa čez Lipo?« — `crnivec.si/lipa/` (26. 9. 2026)

Filip je želel še prelaz **Lipa** (723 m, lokalna cesta Vransko–Lipa–Šmartno ob
Dreti). Med prelazoma se preklaplja s stikalom **Črnivec | Lipa** tik nad
naslovom (`pass_switch()`, `.crn-pass`, z višino obeh prelazov) — od 28. 9.
2026 namesto povezave »Kaj pa čez Lipo?« v vrhnji vrstici, ki je bila skupaj
z opozorili in igro na telefonu razmetana v dve vrstici. Vrhnja vrstica je
zdaj samo logotip levo in ikone (namesti, 🔔, 🎮) desno.

- **Na Lipi ni postaje DRSI ne kamere** (preverjeno na seznamu ceste.si;
  najbližje so Gornji Grad, Špitalič, Učak, 9–11 km stran). Vse je **ocena
  modela** in tako tudi piše (`LIPA_BREZ_MERITVE`). Vrstic Megla in Veter ni
  (model zanju nima rezerve — isto pravilo kot zgoraj), umeritve DRSI tudi ne:
  izračunana je na Črnivcu in se na drug prelaz brez meritve ne prenaša.
- Podatki: `PASSES["lipa"]` v `winter_engine.py` (ista serija kot Črnivec,
  preračunana na 723 m). Snežna odeja je linearno med pasovoma 600/900 m
  (`snowpack_at()`). Prelaz je zato tudi na `/zima/prevoznost-prelazov/`.
- **Koda ni podvojena.** `build_lipa_body()` kliče iste Python pomočnike kot
  Črnivec (`check_rows`, `forecast_hours`, `commute_windows`, `special_items`
  …, ki imajo višino kot parameter), JS pa je isti `SHARE_JS_TEMPLATE` s
  `PASS_JS["lipa"]` (`drsi: false` → brez klica meritve in brez vrstic
  Megla/Veter). Stran ima iste id-je elementov; česar ni (kamera, glasovanje,
  poročila, dolina, zapore), JS preskoči. Nova stvar na Črnivcu, ki je vezana
  na višino, gre torej skozi `PASS_JS`/parameter `elev`, ne kot vtipkan 902.
- V sitemapu in `llms.txt` crnivec.si, `geo_audit.py` (`CRN_PAGES`) preveri
  canonical, naslov in FAQPage tudi za `/lipa/`. Wikidata je v
  `PLACE_SAMEAS["Lipa (prelaz)"]` (Q12794904).

### Igra »Čez Črnivec« — `crnivec.si/igra/` (28. 9. 2026)

Arkadna vožnja od Stahovice čez prelaz do Gornjega Grada. Bistvo je ena
odločitev: **verige** (na startu zastonj, med vožnjo samo pri miru in +15 s;
z njimi največ 50 km/h, na ledu/snegu pa veliko več oprijema).

- **Nivo sestavi Python, ne brskalnik** (`tools/generate_crnivec_igra.py`,
  isti razlog kot Termika: isti dan, isti nivo za vse). Termin je današnja pot
  v službo (`commute_hours` + `eval_hour()`, najhujša ura termina), vozišče po
  kilometrih je `black_ice_category()` + `road_row()` na višini odseka — ista
  ocena kot vrstica »Vozišče«, uvožena, ne podvojena. Megla je jutranja
  `data["fog"]["top_m"]`, sunki samo **izmerjeni** DRSI (brez modelske rezerve).
  Nova vrednost v `road_row()` mora v `ROAD_TO_SURF`, sicer v igri pade na suho.
- **Avto zavija samo z volanom** (`kWant = volan * KMAX`, omejeno z oprijemom).
  Prva različica je ukrivljenost ceste prištela sama in je v ovinek zavila brez
  igralca — ne vračaj take »pomoči«. Test preveri, da brez volana avto v prvem
  ovinku zapelje v jarek.
- **Kamera sledi cesti, ne avtu** (`kamera()`, zglajena smer ceste malo
  naprej): ob volanu se obrne in premakne avto, okolica ne. Volan je mehak
  (`vnos()`: zasuk ~1,8/s, pri hitrosti počasneje). Na zaslonu večji `h`
  zavije levo (`buildTrack`), enako kot `k > 0` in `psi > 0` v modelu.
- Grafika (samo prikaz, fizike ne spreminja): višinski profil proge v HUD-u,
  pobarvan po površinah iz `nivo.json` (`narisiProfil()`), opozorilni znaki in
  odbojne ograje pri ovinkih s polmerom pod 30 m (`najdiOvinke()`), table
  Stahovica / ČRNIVEC 902 m / Gornji Grad, sledi zdrsa, pršec in iskrice
  (`ucinki()`), zavorne luči, senca in tresenje ob jarku.
- Vreme in pokrajina na zaslonu (samo prikaz): nivo nosi še `svetloba`
  (noc/somrak/dan iz višine sonca ob uri nivoja, `sun_altitude()`),
  `padavine_mm` in po odsekih `pada` (dez/sneg po istem pravilu kot sneg na
  cesti, t ≤ 1 °C) in `odeja` (snežna odeja na višini odseka iz
  `snowpack.by_elevation`). Ponoči/v somraku žarometi izrežejo stožec iz temne
  plasti (`tema()`), sunki nosijo listje (`veter()`). Pokrajina
  (`postaviPokrajino()`): listavci spodaj, smreke nad `Z_GOZD` (620 m), hiše ob
  Stahovici in Gornjem Gradu, kilometrski kamni.
- **Proga je prava R1-225 iz OpenStreetMap** (`crnivec-igra/proga.json`, sestavi
  jo ENKRATNI `tools/build_crnivec_igra_proga.py`: Overpass → najkrajša pot
  Stahovica–Gornji Grad (18,3 km) → višine Open-Meteo Elevation → proga igre).
  Stisnjena je na 3,4 km **neenakomerno**: ostri ovinki obdržijo pravi kot in
  ostanejo skoraj v pravi velikosti (nobeden ožji od `K_GAME_MAX`, sicer ga volan
  ne zmore), ravnine in blagi ovinki se stisnejo, blagim se del kota izgubi
  (cesta ima 7700° zavojev — pri enakomernem stiskanju bi bila vsa proga en
  ovinek). Iz iste datoteke pridejo dolžina in profil v generatorju, vrh
  (`vrh_km`) in table naselij (OSM `place` ob cesti, ne imena odsekov — ta so
  naslovna). Igra dobi progo vdelano (`#cv-proga`), `kmNa()`/`sNaKm()` pretvarjata
  metre igre v kilometre ceste. Navedba »© OpenStreetMap« je pod igro (ODbL). Ob
  nedosegljivem Open-Meteo sprejme skript `--visine FILE`. Led je v zaplatah,
  sejanih iz datuma.
- Zvok (Web Audio, sestavljen sproti, privzeto izklopljen, `crn-igra-zvok`):
  motor, »TAK-TAK« verig, zdrs, jarek, cilj. Slika rezultata za deljenje
  (`slikaRezultata()`, 1080×1080 s profilom) gre prek `navigator.share` z
  datoteko ali se prenese.
- `crnivec-igra/voznja.js` in `voznja.css` sta **ročno pisana**; generator ju
  skopira v `crnivec-site/igra/` (skupaj z `index.html` in `nivo.json`).
  Model je brez DOM-a in ga preverja `tools/test_crnivec_igra.mjs` (vozniki-
  roboti: na suhem so verige počasnejše, na ledu hitrejše, predrzen voznik na
  ledu konča v jarku, današnji nivo je prevozen). Test teče v
  `zima-forecast.yml` takoj za generatorjem, pred commitom.
- Lestvica: `worker.js` `/crnivec/igra/rezultat` in `/crnivec/igra/lestvica`
  (`crnivec_igra:dan:<datum>` v `COUNTER_KV`, najboljši čas igralca, TTL 60 dni).
  Preveri samo datum (danes) in spodnjo mejo časa `CRN_IGRA_MIN_S` — namerna
  podvojitev `L / VMAX` iz `voznja.js` (3400 m / 25 m/s); **če spremeniš dolžino
  proge (`GAME_LEN_TARGET`) ali VMAX, popravi tudi tam**. Kazni (8 s jarek, 15 s verige) navaja FAQ strani.
- Stran je v sitemapu in `llms.txt` crnivec.si ter v `CRN_PAGES` v `geo_audit.py`.
  Z glavne strani vodi nanjo kartica ob lestvici poročevalcev (ne v prvem zaslonu).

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

### MTR sneg (v0.4, 9. 11. 2026)

Poskusna napoved snega za **D+1..D+5** (`tools/train_sneg_mos.py` → `model/sneg-mos.json`, `predict_sneg_mos.py` → `napoved-snega.json` + `data/sneg-forward-log.csv`, `verify_sneg.py` → `data/sneg-verification.json`,
`sneg-forecast.yml` 4×/dan, v sezoni oktober–april; zunaj nje utrip enkrat na dan). **Postaja snega ne meri.** Dva sloja, ki ju ne zamenjuj:

1. **Osnovni model (proksi, `p_proxy`)**: verjetnost »mokrega hladnega dne« v Rečici (padavine ≥ 0,2 mm in T povp. ≤ 1 °C), logit na T, padavinah in deležu mokrih modelov iz štirih modelov (arhiv napovedi, 39 dogodkov, izpuščanje zime: Brier skill +0,20..+0,11 za D+1..D+5; surov prag brez veščine). Proksi je proti opazovanemu snegu precenjeval 3–4× (od 148 proksi dni jih ima ≥ 1 cm novega snega v Gornjem Gradu 38).
2. **Sneg na ARSO postaji (`p_snow`, to kaže kartica)**: možnost **merljivega snega** (nov sneg ≥ 1 cm ob jutranjem odčitku) na **Gornjem Gradu** (ID 1748, 428 m, 9 km od Rečice; glavna postaja). Od v0.4 je to **preslikava meritev v Rečici (T povp., padavine) → sneg na postaji, naučena na VSEH sedmih zimah opazovanj** (2019/20–2025/26; Gornji Grad 52 dni z ≥ 1 cm, Luče 74, Radegunda 106, Solčava 72),
   ne več kalibracija proksija na ~2 zimi arhiva napovedi (v0.3: 34 dogodkov na petih postajah brez znanih imen, skill +0,04..+0,24). Preslikava je logit na iste štiri značilke kot osnovni model (`obs_x()` = `vector()` z deležem mokrih modelov 0/1), ob napovedi pa dobi napovedane vhode. **Preverjeno z izpuščanjem zime na napovedanih vhodih** (model, naučen na opazovanjih ostalih zim, napove sneg iz napovedi izpuščene zime): Gornji Grad skill +0,27, +0,27, +0,21, +0,24, +0,21 (D+1..D+5), AUC 0,96–0,98, povprečna napoved ≈ dejanska pogostost (10 dogodkov v dveh zimah: ocena je groba; Luče, Radegunda, Solčava podobno, +0,2..+0,3).
   **Krčenje proti klimatologiji** (`shrink_logit()`): preslikava ne ve, da so napovedi z vodilnim časom slabše (brez krčenja je bil razred ≥ 50 % pri D+5 napovedan 77 %, dejansko 44 %), zato se logit skrči proti pogostosti snega na postaji (`obs_pp.<id>.shrink`). **Od v0.5 (25. 11. 2026) se shrink izbere iz same preslikave na sneg** (`fit_obs_shrink()`: mreža 1,0…0,4, skupni Brier štirih postaj, zima izpuščena, napovedani vhodi; ob izenačenju zmaga 1,0): D+1 1,0, D+2 1,0, D+3 0,9, D+4 0,9, D+5 0,7. **Prej** je bil shrink naklon kalibracije osnovnega modela (proksi z ostro mejo T ≤ 1 °C, 0,64..0,77) in je bil pri D+1..D+4 prestrog: Brier je bil brez krčenja boljši, srednja napoved pa že enaka dejanski pogostosti. Posledica: 25. 11. 2026 je bil za jutri (T povp. 1,6 °C, 21 mm, vsi modeli in ansambli sneg do nižin; ansambli 64 % ≥ 1 cm v Rečici) prikazan 27 %, zdaj 45 %. `p_snow` še vedno pada z vodilnim časom, a šele od D+3.
   Model nosi vse štiri postaje v dolini (`obs_pp`: 1748 Gornji Grad, 1749 Luče, 1747 Radegunda, 1750 Solčava; `VALLEY_STATIONS`); `napoved-snega.json` ima poleg `p_snow` (glavna postaja) še `stations` po imenu. Višina je zapisana samo, kjer jo je mogoče preveriti v ARSO viru (Gornji Grad 428 m, Radegunda 794 m); višin Luč in Solčave ne navajamo. Gomilsko (3145, Spodnja Savinjska) je shranjeno kot nižinska primerjava, model ga ne uporablja.

- **Podatki in osveževanje**: dnevne serije (višina odeje, novi sneg, padavine) so v `data/arso-sneg-postaje/daily-<id>.json` (prvi vnos iz izvoza iz ARSO arhiva, Filip 9. 11. 2026), jih osvežuje `tools/refresh_arso_sneg.py` (`arso-sneg-refresh.yml`, dnevno; prazna nova vrednost ne prepiše stare; arhiv zaostaja ~9 dni) in piše `osvezeno.json` (vrstica v `REGISTER`, 72 h). **ARSO pripiše datum odčitka dnevu, ko je sneg padel** (proksi na isti datum zadene 38 od 52 dogodkov v Gornjem Gradu, na dan prej 26): poravnava z istim datumom je prava.
- **Kartica `#snow-card`** (»Sneg v dolini — MTR«, za kartico MTR, Filipova odločitev 9. 11. 2026): pet dni, `p_snow` zaokrožen na 5 % (pod 5 % »< 5 %«), besedna ocena (pragovi 5/15/35 %), T povp. modelov in padavine, značka »poskusno«, opomba, ki imenuje postajo Gornji Grad in pove, da ne pove količine ali obleži. `fetchSnowMtr()`/`renderSnowCard()` v `app.js`, klic v `runAdvancedOnly()`,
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

## MeteoGasilec — dva načina uporabe

`/meteogasilec/` ima od 28. 8. 2026 dva na sebi: **pripravljalni** (dnevni FWI,
metodologija, FIRMS, vreme za intervencije — vse za Rečico ob Savinji) in
**operativni** (`/meteogasilec/intervencija/` — hiter pogled med intervencijo:
GPS lokacija, grafičen veter, detektor obrata vetra, kopiraj briefing).

- **`meteogasilec/gasilec.js`** — nova skupna klientska datoteka, ROČNO pisana
  (ni generirana), deljena med vsemi `/meteogasilec/*` stranmi. Vsebuje kompas
  (`windCompassSvg`), detektor obrata vetra (`angleDiff`/`detectWindShift`),
  freshness (`renderFreshness`) in generator briefinga (`buildBriefing`). Ta
  strani ne nalagajo `app.js` (samostojne, self-contained — enako kot FIRMS
  widget), zato je bilo to potrebno, da FWI/kompas logika ne bi postala tretja
  ločena kopija iste stvari (poleg `app.js` in `gasilec_model.py`). Načelo
  "generatorji strani si ne delijo knjižnic" iz tega dokumenta velja med
  RAZLIČNIMI Python generatorji — ne med podstranmi ENEGA generatorja
  (`generate_gasilec_page.py` generira vseh sedem `/meteogasilec/*` strani).
  FWI izračun v tej datoteki (`calcOneDayFWI`/`fwiClass`) je namerna dobesedna
  kopija iz `app.js` (glej opombo na vrhu `gasilec_model.py`) — če spremeniš
  formulo/pragove, popravi vse tri kopije (app.js, gasilec_model.py,
  gasilec.js). Isto velja za 16-smerna imena vetra (`_DIRS` v
  `generate_gasilec_page.py` ↔ `GASILEC_DIRS` v gasilec.js).
- **GPS na `/intervencija/` velja za vreme/veter VEDNO, za FWI/ISI pa samo, če
  je lokacija >2 km od Rečice ob Savinji** — pod tem pragom ostane prikazan
  FWI za Rečico (`meteogasilec/index.json`, zgrajen dnevno), nad njim JS
  pokliče Open-Meteo `daily` za GPS točko in prek `Gasilec.fwiSeriesFromDaily()`
  (gasilec.js) preračuna lokalni FWI/ISI — četrta namerna kopija iste FWI
  formule (poleg app.js, gasilec_model.py, gasilec.js-ovega `calcOneDayFWI`),
  ker klientska stran ne more klicati Python kode. Opomba pod naslovom
  (`#gf-fwi-note`) vedno pove, za katero lokacijo je FWI prikazan.
- **Obrat vetra ≥45° je MeteoGasilec kriterij, ne uradno opozorilo ARSO** —
  vedno tako označen. Prag: obrat smeri >=45° IN veter/sunki na vsaj eni
  strani >=15 km/h (da se pri skoraj brezvetrju ne sproža po nepotrebnem).
- **Uradna opozorila ARSO so jasno ločena od MeteoGasilec lastnih ocen — in
  pred njimi po vrstnem redu na strani** (uradni status nad FWI heroj, ne pod
  njim — 28. 8. 2026 popravljeno po zunanjem UX pregledu, ki je opozoril, da
  bi uporabnik FWI-jevo besedno oznako, npr. »Visoka«, lahko zamenjal za
  uradno oceno). `generate_gasilec_page.py` (`fetch_arso_alerts` = uvožen
  `fetch_alerts()` iz `generate_arso_newsjack_post.py`, isti Worker
  `/arso-warning` endpoint kot `/nevihte/` WX-ARSO) zajame opozorila **ob
  generiranju strani** in jih izriše strežniško (`arso_widget_html()`) — stran
  je varnostno-kritična, zato nalagajoč se placeholder ("Preverjam …") ne sme
  biti edino, kar vidi uporabnik ali crawler, dokler JS ne odgovori. Klientski
  `Gasilec.renderArsoWidget()` ta posnetek ob nalaganju osveži z živimi podatki
  (opozorilo je stanje, ne novica — enkrat-dnevni posnetek bi v urah zastaral,
  glej razdelek o ARSO opozorilih zgoraj), **če pa živi klic spodleti, posnetka
  ne izbriše niti ne prepiše z "ni aktivnih"** — oboje bi bila varnostno
  nevarna napačno-pomirjujoča trditev. Iz istega razloga `fetch_ok=False` (Worker
  nedosegljiv že ob generiranju) izpiše "ni bilo mogoče preveriti", nikoli "ni
  aktivnih opozoril". Prikazan na `/meteogasilec/` (razdelek »🏛 Uradna
  opozorila«, nad FWI kartico) in strnjeno na `/intervencija/` (nad vremensko
  kartico, isto načelo), od koder se aktivna opozorila (vključno z rezervnim
  posnetkom, če se živi klic ni še izvedel ali je spodletel) vključijo tudi v
  »Kopiraj briefing« (`buildBriefing()`).
- **Veter + teren** (`/intervencija/`, razdelek »🏔 Veter + teren«) — za
  trenutno aktivno lokacijo (GPS ali privzeta Rečica) `Gasilec.
  fetchElevationGrid()` pokliče Open-Meteo Elevation API za mrežo 3×3
  (korak 90 m — ločljivost DEM-a, ki ga API uporablja), `computeSlopeAspect()`
  iz nje izračuna naklon/ekspozicijo po Horn (1981) metodi (standardni GIS
  algoritem, isti kot ArcGIS/QGIS — **enotno testiran z Node na sintetičnih
  mrežah znane smeri pred vklopom**, ker gre za novo geometrijo, ne kopijo
  obstoječe formule). Opozorilo "veter in pobočje sta poravnana" je
  MeteoGasilec kriterij (razlika ≤45°), namenoma poenostavljen (brez
  vegetacije/gostote gozda) — jasna opomba na strani. Povsem klientsko, brez
  strežniške rezerve (odvisno od trenutne lokacije, enako kot lokalni FWI).
- **Vodotoki** (`/meteogasilec/vodotoki/`) — NE podvaja ARSO hidro branja:
  uvozi `fetch_arso_stations()`/`station_status()` iz
  `tools/generate_vodostaj_page.py` (obstoječa polna stran `/vodostaj-savinje/`
  z GloFAS napovedjo in zgodovino poplav), prikaže samo 3 najbližje postaje ob
  Savinji + povezavo na polno stran. Besedilo namenoma pravi "najbližji
  vodotok/postaja", NE "vodo lahko črpaš" — vodostaj ne pove nič o fizičnem
  dostopu vozila.
- **Freshness sistem — nikoli ne skrivaj stare vrednosti, samo jo označi.**
  `renderFreshness()` izpiše 🟢 (<26h, en dnevni tek zamujen), 🟡 (26–50h) ali
  🔴 (>50h, zamujena ≥2 teka) glede na `data-generated` na `.gf-hero`. Uveden
  po incidentu, ko je stran tiho kazala včerajšnji datum brez opozorila.
- **Hidranti (`meteogasilec/hidranti.json`) so cron + statičen JSON, NE Worker
  proxy.** `tools/fetch_hydrants.py` teče enkrat dnevno znotraj
  `gasilec-forecast.yml` (ne ločen delavni tok — hidranti se spreminjajo
  redko) in povpraša javni Overpass strežnik za bbox **Zgornje Savinjske
  doline** (Solčava–Luče–Ljubno–Rečica–Mozirje–Nazarje–Gornji Grad,
  `46.26,14.60,46.45,15.05`) — regionalno, ne nacionalno, isti lokalni
  značaj kot preostanek strani. Overpass glavni strežnik (`overpass-api.de`)
  je pri gradnji zavračal zahteve iz podatkovnega centra (connection reset) —
  zato `OVERPASS_MIRRORS` poskusi več javnih zrcal po vrsti
  (`overpass.openstreetmap.fr` prvo, ker je delovalo zanesljivo). Ob napaki
  vseh zrcal skript obdrži star `hidranti.json` in konča z 0 — isto načelo
  "raje star podatek kot prazna stran" kot `inject_forecast.py`. Tri stanja
  hidranta (🟢 preverjeno/🟡 samo OSM/🔴 nedelujoče) gredo prek ročne
  `HYDRANT_OVERRIDES` tabele v `fetch_hydrants.py` — isti vzorec (ključ +
  obvezen `razlog`) kot `CALIBRATION` v `import_species_db.py`.
- **`/meteogasilec/karta/` je prva stran v repozitoriju z zunanjo JS
  knjižnico** (Leaflet 1.9.4 prek `unpkg.com`, samo na tej strani, z SRI
  `integrity` atributom na obeh `<script>`/`<link>` tagih). Doslej so vse
  karte na strani (nevihtni potencial, gobarska) risane kot lasten
  vektor/SVG — to zadošča za nacionalni pregled, ne pa za "najdi pot do
  hidranta 180 m stran", kjer je prava ulična karta (OSM raster ploščice)
  bistvo funkcije. Stran ima strežniško izrisan rezervni seznam 10
  najbližjih hidrantov (brez JS/za pajke) in klientsko Leaflet karto s sloji
  (hidranti iz `hidranti.json`, FIRMS prek Worker `/pozari`, isti klic kot
  `firms_widget_html()`). Če se Leaflet iz kakršnega koli razloga ne
  naloži, inline skript to preveri (`typeof L==='undefined'`) in pusti samo
  rezervni seznam — nikoli ne podre strani z nedefinirano spremenljivko.
- `/intervencija/` gumb "Odpri operativno karto" vodi na
  `/meteogasilec/karta/?lat=..&lon=..` (karta prebere query parametra in se
  centrira nanju), ne več na surov OpenStreetMap URL.
- `/meteogasilec/kalkulator/` (cisterna, penilo, statični tlak) je povsem
  klientski, brez zunanjih podatkov — formule ostanejo lokalne v
  `build_kalkulator_page()`, ne v `gasilec.js` (nič drugega jih ne rabi).
- Nova `/meteogasilec/*` podstran gre tudi v `CORE` v `tools/seo_audit.py` —
  isto pravilo kot za gobarske in ostale podstrani drugod v tem dokumentu.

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
- **Pravo vreme** (18. 10. 2026): kartica »Vreme v Rečici, zadnjih 7 dni« na začetku in koncu igre (najnižja/najvišja
  temperatura, padavine) iz worker endpointa `/detektiv/vreme` (`_detektivVreme()`): bere `history.json` (rob 1 h), **ne
  Ecowitta**, in vrne samo `tempHigh`/`tempLow`/`precipTotal` po beli listi — notranjih meritev ne more vrniti.
  Brez podatka kartice ni (nikoli izmišljena vrednost); zgodbe primerov so izmišljene in z vremenom niso vezane.
  Test: `test_parity.detektiv_vreme`, `test_detektiv.py` (`povzetekVremena`). Endpoint začne delovati po deployu workerja.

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
- **Naša postaja na padavinski karti** (20. 11. 2026, Filip): `generate_precip_map.py` doda na karto (`/padavine-karta/`, feed, zgodba) IREICA1 v Rečici kot oznako z vijoličnim robom, barvo po istih pragovih kot ARSO.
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

## Smrdljivci: iNaturalist × vreme (`/blog/smrdljivci-inaturalist-vreme-1011.html`, 11. 10. 2026)

Članek po bralčevem vprašanju »smrdljivcev je čedalje več, kaka povezava z vremenom?«. Ročno pognan, ne del
nobenega workflowa (isti vzorec kot `study_inat_lag.py`).

- `tools/study_inat_smrdljivci.py` povpraša iNaturalist (Slovenija, place 8228) in zapiše **samo agregate** v
  `data/inat-smrdljivci.json` — posameznih opažanj ne hrani in ne objavlja (licence so po opažanju različne).
  `tools/generate_smrdljivci_post.py` iz tega JSON-a sestavi članek (številke v besedilu, grafih in tabelah so vse
  iz njega, nič ni vtipkano) in z `--wire` pokliče `wire_all()`. Objavljen članek se ne prepiše (`--force`).
- **Surovo število opažanj ni merilo**: opazovalcev v Sloveniji je iz leta v leto več (vsa opažanja 5 439 → 74 247
  od 1. 1. do 10. 10.). Vedno **enako obdobje** za vsa leta in **delež med vsemi opažanji žuželk**.
- **Vreme brez kontrole ne šteje**: ob toplih dneh ljudje fotografirajo več vsega. Kontrola so OSTALI smrdljivci
  (Pentatomidae brez *Halyomorpha halys*); šele razlika med marmorirano in njimi je trditev (okno 1. 10.–5. 11.,
  najvišja temperatura IREICA1, prag 15 °C, 18 °C kot preverjanje). Interval je Poissonov in je **optimističen**
  (opažanja istega opazovalca se kopičijo) — tako je tudi napisano.
- **Število različnih opazovalcev** (`halys_observers`) gre zraven vsakega jesenskega števila: letošnjih 15 opažanj
  stoji 7 opazovalcev, lani 8 opažanj 7 opazovalcev — povečanje je v opažanjih na opazovalca, ne v opazovalcih.
- Vremenski kazalniki po letih (vsota stopinjskih dni apr–sep nad 10 °C, povprečna najvišja temperatura
  15. 9.–10. 10.) so samo ob tabeli; Spearman na 7 letih (0,32) **ni dokaz** in tako piše. Postaja meri od
  novembra 2019, zato vremenska analiza zajame leta 2020–2026.
- `generate_smrdljivci_post.py` ima `assert`, da je letošnja jesen res največja doslej (uvod in naslov to trdita).
  Če podatke osvežiš in trditev ne drži več, generator pade — besedilo je treba pregledati, ne zaobiti asserta.
- Članek je **posnetek na dan objave**; ob osvežitvi podatkov se sam ne spremeni. Lektura še ni bila opravljena
  (`lektura.yml` je izklopljena od 2. 10. 2026); na FB/IG ne gre samodejno (nova vrsta vsebine), pošlji ga po
  pregledu s `social-repost.yml`.
- **Fotografije** (12. 10. 2026): tri Filipove fotografije stenic za uvodom (`img/blog/<slug>/foto-N.jpg`, 640 × 960,
  **brez EXIF** — originali (1335 × 2000) ne gredo v repozitorij). Vrste je določil Filip: fotografiji 1 in 2 uhata rusonožka, fotografija 3 rjava usnjatka (v `PHOTOS` v generatorju). Na nobeni
  ni marmorirana smrdljivka, zato podpis to pove. Latinskih imen in družin v podpisu ni (preslikava slovenskih imen ni preverjena v viru). Fotografija 1 je tudi
  ozadje OG slike (`--og-photo <original>`; privzeta slika postaje je bila generična).
- **Posodobitev že objavljenega članka**: `generate_smrdljivci_post.py --force --wire` ohrani izvirni `datePublished`,
  datum v glavi in vnos v `blog.json`; nastavi `dateModified` in `updated` (`touch_existing()`), `wire_all()` ne
  pokliče drugič. Slogovni pregled po `docs/slog-pisanja.md` (ednina, brez »kontrole« in »vidimo«) je opravljen;
  lektura prek workflowa še ne.
- **Besedilo je Filipov lektoriran tekst (12. 10. 2026)**: v generatorju je zapisan z njegovimi stavki, številke pa še vedno
  iz JSON-a (`numw()`/`numg()`/`opazw()` zapišejo števnike do 12 z besedo, `big()` ločuje tisočice s piko šele od 10.000).
  Skupina je v besedilu in grafih »drugi smrdljivci«, ne »ostali«. Ukrepi imajo `<h3>` in so razdelek 02 (takoj za podatkom »koliko jih je«; bralec je pripomnil, da je članek sama statistika), viri so razdelek 07.
  Meta opis ≤ 160 znakov (assert), avtor govori v ednini. Obe tabeli (celo leto 1. 1.–10. 10.; jesen 15. 9.–10. 10.) uporabljata
  za vsa leta enako obdobje.
- **Razdelek »Kako se jih znebiti?«** (12. 10. 2026, ob želji bralca): povzetek virov, ne lastnih preizkusov. Viri so v
  slovarju `SRC` v generatorju in na koncu razdelka: portal IVR (Modic idr., 2023), Strokovna priporočila Biotehniške
  fakultete (2024), N1 (14. 10. 2025), University of Maryland Extension (2021, **ameriška** priporočila, tako tudi označena)
  in Vse za moj dan o Krškem (24. 5. 2026). Pravila: **ne priporoči konkretnih pesticidov ali odmerkov** (samo napoti na
  etiketo in FITO-INFO, kot pri agrometeu); vsak ukrep ima vir, lastni sklepi so označeni z »moj sklep«; N1 navaja ustanove
  svetovalk nedosledno, zato so v besedilu kraji (novogoriška, celjska svetovalka). WVU Extension vrača 403 in ni naveden.
  Trditev o zbiranju v poslopjih zdaj navaja Strokovna priporočila (prej »splošno znana lastnost«). Predloge za FB, ki so
  trdile »nasvetov za zatiranje v članku ni«, so zastarele.

## Slana in gobe (`/blog/slana-gobarska-sezona-1018.html`, 18. 10. 2026)

Nadaljevanje članka o vrhu sezone (`vrh-gobarske-sezone-oktober-1014`, ta je **objavljen**, ne osnutek, kot še stoji v
`docs/osnutek-vrh-sezone-oktober.md`). Ročno pognan, ne del nobenega workflowa.

- `tools/generate_slana_gobe_post.py` sestavi članek iz treh committanih virov: `history.json` (samo `tempLow`
  zunanjega senzorja), `data/inat-glive-po-tednih.json` in `data/tla-temperatura-dnevna.json` (dnevna povprečja
  temperature tal, Open-Meteo/ERA5-Land, povprečje plasti 0–7 in 7–28 cm; `--fetch-tla` jo osveži). Pragovi vrst so iz
  `species_rules.yaml`. Objavljen članek se ne prepiše (`--force`); `--wire` pokliče `wire_all()` in OG sliko.
- **Trditve varujejo assert-i** (prva noč ≤ 0 °C oktobra v 2020/2021/2023/2025, vrh gob po njej; padec pod polovico vrha
  v tednu od 4. 11. v 5 od 6 let; tla pod 3,5 °C šele od 17. 11.). Če se podatki osvežijo in trditev ne drži več,
  generator pade: besedilo je treba pregledati, ne zaobiti asserta. Odstavek »letos« pade, ko pade prva ničelna noč.
- **Rezultat je negativen in tako tudi piše:** prva slana vala ne konča; padec v novembru je splošen (upadejo tudi vsa
  opažanja iNaturalista, gobe nekoliko bolj) in se ne ujema ne s slano ne s temperaturo tal. Leto 2021 (noč pod –2 °C že
  oktobra, tla < 7,5 °C 29. 10., najzgodnejši padec) je ena sama jesen in ni uporabljena kot dokaz.
- Prag v bazi vrst je parameter modela, ne izmerjena meja rasti; tla so reanaliza, ne meritev v gozdu (oboje piše v članku).
- Lektura še ni bila opravljena (`lektura.yml` je izklopljena od 2. 10. 2026); na FB/IG ne gre samodejno (nova vrsta
  vsebine), po pregledu ga pošlji s `social-repost.yml`.

## 16 noči pod 5 °C, prave slane pa še ni (`/blog/16-noci-pod-5-c-slane-se-ni-1021.html`, 21. 10. 2026)

Ročno pognan članek brez tabel (dva grafa + ploščice), ne del nobenega workflowa. `tools/generate_slane_se_ni_post.py`
bere samo `history.json` (zunanji `tempLow`/`tempHigh`/`precipTotal`) in `napoved-modela.json`.

- **Časovno vezan posnetek**: zadnji dan v `history.json` mora biti 20. 10. in napoved modela mora biti današnja, sicer
  generator pade (assert-i). Ko postaja prvič izmeri ≤ 0 °C, `first_freeze(H, 2026)` ni več `None` in članek je treba
  prenoviti, ne zaobiti asserta; naravno nadaljevanje je članek »prva ničla je bila …«.
- Prag »hladna noč« (< 5 °C) je naša izbira za primerjavo med jesenmi, ne uradna meja; napoved zmrzali (`p_frost`) je
  poskusni MTR in je tako označena. Slana (led na površini) in zmrzal (≤ 0 °C v zraku) se razlikujeta; šteje samo zmrzal.
- Lektura je opravljena ročno (Filip, 21. 10. 2026; besedilo je v generatorju). Na FB/IG ne gre samodejno; kartice (`tools/generate_slane_se_ni_card_variants.py`, ista varovalka kot članek) in besedila so v `docs/fb-slane-se-ni.md`.
  Kartica 3 (petkovo jutro) je vezana na napoved, zato jo je treba objaviti pred petkom zjutraj.

## Prvi vikend po dežju (`tools/generate_dopust_gobe_post.py`, 22. 10. 2026) -- čaka na Filipov pregled

Osnutek `docs/osnutek-dopust-gobe.md` je v generatorju (`blog/prvi-vikend-po-dezju-jurcki-1022.html`, **še ni objavljen**: brez
`--wire` se datoteka tudi ne sme commitati, ker bi šla z mergem javno brez vnosa v `blog.json`). Bere samo `history.json`
(`src != era5`) in okna iz `species_rules.yaml`; dogodek = dnevi ≥ 3 mm z vrzeljo ≤ 1 dan, skupaj ≥ 20 mm, avg-nov 2020-2026.
Assert-i: 53 dogodkov, jurček 0/53 v prvem vikendu, 53/53 v drugem, lisička 28/53, primer 10.-11. 9. = 120,7 mm.
**Osnutek je navajal 52 in 37 -- z jasno definicijo teh številk ni mogoče ponoviti**, članek navaja izračunane. Koledarski del je
aritmetika in je tako povedan; na blogu so že štirje članki o zamiku po dežju. Objava: Filip prebere `docs/lektura-dopust-gobe.txt`
(`--text`), nato `--wire`; na FB/IG ne gre samodejno.

## Zimski članki po iskalnih izrazih (`tools/generate_zima_clanki.py`, 27. 10. 2026)

Osem ročnih podatkovnih člankov, izbranih po analizi iskalnih namenov (GSC je o zimi imel skoraj nič, zato so izrazi **presoja, ne meritev**;
obseg preveri v Ahrefsu ali iz GSC čez 2–3 tedne): zimske gume (`kdaj-menjati-zimske-gume-recica-1027`), prvi sneg v dolini, bel božič,
žled ali poledica, Črnivec pozimi, prvi sneg na Goltah in v Solčavi, stopinjski dnevi (kurjenje), jutranja megla. Posodobljen je tudi
`zima-2026-2027-el-nino-napoved` (opis v `<meta>`/JSON-LD, ker je imel »zima 2026/27« 126 prikazov brez klika).

- Številke iz `history.json` (brez ERA5), `data/hourly-observations.csv`, `data/crnivec-arso.json` in modelskega posnetka `data/winter-data.json`.
  Vsako trditev varuje `assert`; ob osvežitvi podatkov generator pade -- besedilo je treba prenoviti, ne zaobiti asserta (isti vzorec kot `generate_slane_se_ni_post.py`).
  Generator zahteva `history.json` do 26. 10. in `winter-data.json` z dne 27. 10.; ni v nobenem workflowu.
- **Postaja ne meri snega.** »Hladen padavinski dan« (≥ 0,2 mm, povprečje ≤ 1 °C) je približek in je tako imenovan; sneg v člankih je samo ARSO Črnivec (848 m, od aprila 2021).
  »Nasičen zrak« (temperatura − rosišče ≤ 0,5 °C) ni megla -- vidljivosti nihče ne meri.
- Stopinjski dnevi so 12/20 °C (moja definicija, ni za obračun). Zimska oprema 15. 11.–15. 3.: članki vedno napotijo na AMZS, pravil ne razlagajo na dolgo.
- Članki so posnetek na dan objave. Lektura po `lektura.yml` še ni opravljena (izklopljena od 2. 10. 2026); na FB/IG ne gredo samodejno. Po mergu: IndexNow.
- **Dvig megle po sevanju je preizkušen in NE deluje** (5. 11. 2026, `docs/analiza-megla-sevanje.md`, `tools/ai/eval_megla_sevanje.py`): čas, ko sevanje IREICA1 preseže delež jasnega neba, ni povezan s koncem nasičenosti zraka (Spearman −0,12 … 0,25), se pri pragu 0,3 → 0,7 pomakne za 1 h 20 min in je jeseni na nemeglenih jutrih enak ali poznejši kot na meglenih (10.30 proti 10.05). Določata ga višina sonca in senca pred senzorjem (glej »Sonce v dolini«), ne megla. Članek o megli ostane pri »nasičenem zraku«; **ne dodajaj »izmerjenega dviga megle« iz sevanja**, dokler analiza po zimi ali na drugi postaji tega ne obrne.

## Veliko vreme: sinoptika, stratosfera, indeksi, prah (22. 10. 2026)

Ideja po polarnivrtinec.si (Polarni vrtinec VRTINEC: sinoptika, stratosfera, indeksi, prah, WRF). Podatki so javni, izris in
besedilo naši; skupne pomočnike (prenos, graf SVG, Lambertova projekcija, osnova karte, ovoj strani) drži `tools/atmos_common.py`,
vsak generator je svoja datoteka. Osvežuje jih `atmos-forecast.yml` (09:40 UTC, vsak vir `continue-on-error`, ob izpadu rdeč tek;
`check_freshness.py` REGISTER ima štiri vrstice). Test: `tools/test_atmos.py` (v `parity.yml`). Vse štiri strani so v `CORE`,
`llms.txt`, med povezavami na naslovni strani samo `/sinopticna/` (»Vreme nad Evropo«); med seboj se povezujejo prek `related_links()`.

- **`/sinopticna/`** (`generate_sinopticna_page.py`): ECMWF IFS open data 0,25° (CC BY 4.0, `ecmwf-opendata` + `eccodes`), tek **00 UTC**,
  koraki +0…+96 h, dve karti (tlak + T850, višina 500 hPa), WebP v `sinopticna/karte/` (**prepisane na isto ime**, da repozitorij ne
  raste z arhivom). **Front ni**: fronte so analiza sinoptika, ne polje modela — stran tega ne sme trditi. H/L sta iskana z `local_extrema`
  (izrazitost 3 hPa, razmik 10°); nad gorami (Alpe, Pireneji) so artefakt redukcije tlaka. Obris obale/meja je `data/europe-outline.json`
  (Natural Earth 50 m, javna domena; enkraten `tools/build_europe_outline.py`). Brez novega teka (`data/sinopticna.json` → `run`) tek konča brez
  sprememb; `--force` nariše znova. **IFS 0,1° (9 km) ni uporabljen** (ECMWF ga objavlja od 20. 10. 2026 z 2 h zamika, datoteke `-sfc` in `-pl` ločeno, AIFS ostane 0,25°): za sinoptično karto Evrope 0,25° zadošča, 9 km bi samo podaljšal prenos. Če bo kdaj treba točko za Rečico, jo da Open-Meteo `ecmwf_ifs` (glej `/test-napovedi/` spodaj).
- **`/stratosfera/`** (`generate_stratosfera_page.py`): NOAA GFS na AWS (`noaa-gfs-bdp-pds`, bajtna območja prek `.idx` → samo 10 hPa UGRD/TMP):
  zonalni veter 10 hPa pri 60 °N (povprečje po dolžinah) in temperatura polarne kape 60–90 °N (cos φ). `data/stratosfera.json` **nabira
  zgodovino** (00 UTC analiza, `BACKFILL_DAYS` = 75 nazaj iz arhiva) in hrani zadnjo napoved do +10 dni. `data/stratosfera-klima.json`
  (enkraten `--climatology`, vsake 3 dni zime 2021/22–2025/26) da pas »prejšnjih zim« — to je **kratek vzorec, ne klimatologija**, in tako
  piše. SSW = u < 0 pozimi (11–3) po WMO; **ena napoved ni zanesljiva** in stran ne napoveduje mraza. Test varuje razvrstitev stanj
  (`classify()`), razpon in `.idx` razčlenjevanje.
  **Ansambel AIFS ENS (8. 12. 2026):** poleg GFS do +10 dni stran kaže 51 članov ECMWF AIFS ENS do +15 dni (povprečje + pas 10.–90. percentila, pozimi število članov z u < 0).
  Vir je zrcalo odprtih podatkov na AWS (`ecmwf-forecasts.s3.eu-central-1.amazonaws.com/<ymd>/<hh>z/aifs-ens/0p25/enfo/<ymd><hh>0000-<step>h-enfo-<pf|cf>.grib2`; `data.ecmwf.int` hrani samo ~4 dni
  in iz razvojnega okolja ni dosegljiv). Datoteka koraka ima 2,9 GB, zato se prek `.index` (JSON po vrsticah, `_offset`/`_length`) vzame samo `param=u`, `levtype=pl`, `levelist=10` vsakega člana
  (~0,5 MB): 16 dnevnih korakov (`ENS_STEPS` 0…360 po 24 h) × 51 polj ≈ 400 MB na dan. **Zrcalo ob vzporednih območjih vrne 503** (v prvem poskusu je padlo 8 od 16 korakov): 4 niti, `_retry_get()` s 6 poskusi in
  odmikom, član, ki ne uspe, se izpusti (korak velja od 40 članov). Ansambel je dodatek: ob izpadu ostane prejšnji `d["ensemble"]`, GFS del gre naprej. **To je model strojnega učenja in zanesljivosti v stratosferi nismo preverjali**
  (stran to pove); barva ansambla `#60a5fa` ni šla skozi validator palete. Živo je preizkušeno branje enega polja in treh korakov, ne dolgoročno obnašanje. Test: `test_atmos.py` (`.index`, povzetek, besedilo).
- **`/indeksi/`** (`generate_indeksi_page.py`): AO (z1000), NAO (z500) dnevno iz CPC CDAS + napoved ansambla GEFS (31 članov) in GFS za
  zadnji čas izdaje, ENSO: ONI (CPC) + Niño 3.4 (PSL). Delitev moči ENSO (0,5/1/1,5/2) je konvencija, ne uradno pravilo — tako piše.
  **MJO ni vključen namenoma**: običajni vir (RMM, avstralski BoM) samodejnega prenosa izrecno prepoveduje (HTTP 403 in besedilo), CPC-jev
  ekvivalent pa nima ustaljene razlage predznaka. Ne dodajaj ga s skrivanjem User-Agenta.
- **`/prah/`** (`generate_prah_page.py`): CAMS prek Open-Meteo Air Quality, mreža 2° × 2,5° (`cams_global`, 540 točk v kosih po 100) za
  zemljevid največje urne vrednosti po lokalnem dnevu (4 dni) + 6 krajev (privzeta domena, 0,1°) za prah in PM10. `/kakovost-zraka/`
  kaže trenutno stanje za dolino, tu je napoved in Sredozemlje. Razredi »nizka/zmerna/visoka« (10/50 µg/m³) so **naša delitev**; za prah
  uradnih mej ni, PM10 ima mejo EU 50 in smernico WHO 45 (navedeni samo kot primerjava). Je modelska napoved, ne meritev.
- Notranjih meritev na teh straneh ni in ne smejo priti (test preveri, da generirane datoteke ne omenjajo `indoor`).
- **Ni narejeno:** lastni WRF (potrebuje strežnik; glej pogovor), MJO, satelit, sondaža, evropska snežna karta.

## Lasten WRF 0,5 km (`wrf/`, `docs/wrf-model.md`, 22. 10. 2026)

Ideja po polarnivrtinec.si (WRF 0,5 km za Ljubljansko kotlino). **Namen je merjenje, ne stran**: ali lasten model dolino napove bolje kot
Open-Meteo/MTR. Brez dokaza proti IREICA1 ne nastane nobena stran, kartica ali zgodba (glej `tools/verify_wrf.py`).

- `wrf/Dockerfile` (WRF 4.6.1 + WPS 4.6.0, Ubuntu 20.04, gfortran, MPI dmpar; slika `ghcr.io/ibanezar/weather-station-wrf`, gradi jo
  `wrf-image.yml` ob spremembi Dockerfile ali ročno). **Gradnja traja ~1 uro in v repozitoriju ni samodejnega dnevnega teka.**
- `wrf/config.py`: domene 13,5 → 4,5 → 1,5 → 0,5 km (60 × 60 km d04, središče Rečica), namelisti; `tools/test_wrf.py` (v `parity.yml`) preverja
  gnezdenje, število vrednosti na domeno in da namelist ne vsebuje ničesar nenavadnega. Tek ob **12 UTC, 36 h**: napoved za jutrišnji lokalni
  dan je 12–36 ur v teku (spin-up inverzije); 00 UTC bi dal Tmin v 5. uri teka.
- **Preizkušeno do konca v peskovniku** (sintetična statika, pravi GFS + DEM): MYNN se sesuje (privzet YSU); d04 brez `wrf/limit_slope.py` (22°) zraste w v 2 s — ne
  odstranjuj. Časovni korak 4 × dx. Hitrost ~0,5 s/s modela na 4 jedrih (36 h ≈ 4–5 h na 16 jedrih, ne preizkušeno). Preizkus brez WPS_GEOG: `wrf/smoke.sh`.
- `wrf/fetch_gfs.py`: GFS 0,25° (AWS) samo polja iz `Vtable.GFS` prek bajtnih območij (~150 MB/korak). `wrf/dem_tiles.py`: Copernicus GLO-30 →
  ploščice WPS (`$GEOG/cop30m`) in popravek `GEOGRID.TBL`; **brez tega 0,5 km ne pomeni nič** (privzeti teren GMTED2010 je 900 m).
- `wrf/run.sh` je cel cevovod v vsebniku; `wrf/extract.py` zapiše `data/wrf/recica-<tek>.json` (celica 0,5 km, višina celice, 30-min vrednosti,
  dnevni povzetek po lokalnem dnevu). Veter je trenutna vrednost, ne sunek; Tmin/Tmax sta iz 30-min izhoda.
- **Verifikacija** (`tools/verify_wrf.py` → `data/wrf-verification.json`): samo dnevi, ko imajo VSI viri napoved in meritev; IREICA1 je edina
  referenca (ne Varpolje, ne DRSI); do 30 dni »zgodno«; negativen rezultat se objavi enako.
- **WPS_GEOG** je samo na `www2.mmm.ucar.edu`, katerega potrdilo ima nepopolno verigo (v peskovniku curl pade) — TLS preverjanja ne izklapljaj.
- Notranjih meritev cevovod ne bere. Ni narejeno: samodejen najem strežnika (Hetzner), umerjanje fizike, ansambel.

## Anketa obiskovalcev (popup ODSTRANJEN 12. 12. 2026)

Filip je anketo (popup od 2. obiska, `initSurvey()` v lazy paketu `app.js`, `#survey` v `style.css`) **odstranil za vselej**: kode in sloga ni več, `SURVEY_OPTS` tudi ne. **Ne vračaj je brez Filipove odločitve.**
Ostalo je samo branje že zbranih odgovorov: worker `POST /anketa` (+ `ANKETA_Q1/Q2/Q3/Q5`), `GET /anketa/rezultati` (`Bearer DELETE_SECRET`), `tools/anketa_rezultati.py` in skrita stran `/anketa-rezultati/`.
Ker popupa ni, nič več ne pošilja odgovorov; endpoint in stran se lahko kasneje tudi odstranita (skupaj z razdelkom v `zasebnost.html` in `tools/test_anketa.mjs`), če odgovorov ne rabiš več.

## Podoba naslovnice: premium poliranje (26. 10. 2026, PR #1284 in nadaljevanje)

Samo videz (`style.css`, `index.html`, malo `app.js`); logika in id-ji so nedotaknjeni. Kar velja po prenovi:

- **Prvi zaslon na telefonu:** ponudba pogleda (`#mode-intro`) je ena vrstica (opis in `small` skrita), preklopnik Prikaz je med ponudbo skrit (`html[data-mode-intro="1"] .mode-switch-wrap`), piškotna pasica je nizka, `.sub-loc` skrit. Temperatura mora biti ob prvem obisku vidna brez pomikanja — ne vračaj velike ponudbe.
- **`.status` ima na ≤ 420 px `min-height:132px`** (rezervacija; brez nje se vrstica ob prihodu gumbov podaljša za ~44 px in potisne zavihke: CLS 0,05–0,1). Če dodaš gumb v `.status`, preveri višino na 320/390 px.
- **Ploščice (`.hm`)**: barvni poudarek je `::before` trak znotraj ploščice, ne `border-left`. **Pred številko v `hs-rain-today` še vedno ne sme priti noben element** (pravilo `numOf()`). `.hm.pulse-live` animira samo senco (`live-pulse-hm`).
- **Dolina zdaj**: oznaka stanja (`.hv-kind`), gradient (`.hv-grad`) in lestvica barv (`#hv-lg-bar`, gradient iz `VALLEY_COLORS` prek `hvColor()`, ne podvojen v CSS). Višina podnožja `.hv-foot` je rezervirana (mobile 5,6 rem, ≤ 360 px 6,4 rem; namizje 3,4 rem) — ob spremembi besedila izmeri skok kartice pred in po podatkih.
- **Brez emojijev v prikazu podatkov:** ikone so iz sklada (`<svg class="ic"><use href="#i-…">`): »Ta mesec«, letni rekordi, stanje inverzije. Nov emoji v JS-generiranem prikazu je napaka (med napravami se razlikujejo, ne dajo se prebarvati). Ikona mora obstajati v skladu v `index.html` (`id="i-…"`).
- **Kontrast:** v svetli temi prosojnost besedila (`opacity`) spusti kontrast pod 4,5:1 (`.hm-sub`, `.past-days-hdr-lbl` — popravljeno). Pred novo `opacity` pri drobnem besedilu preveri v obeh temah.
- **320 px:** `.hm` ima na ≤ 360 px manjše odmike, razpon min–maks se ne sme prelomiti; ploščice meseca uporabljajo `minmax(0,1fr)`.
- **Nowcast (`#nowcast-wrap`, »Naslednjih 45 minut«) ostane nad hero kartico po Filipovi odločitvi** (26. 10. 2026), čeprav ob prihodu radarja ob dežju zraste za ~340 px in da CLS 0,07–0,17. Možna rešitev, če bo treba: premik pod hero kartico. Ne rezerviraj prostora za mirno vreme (prazna luknja).
- **Merjenje CLS:** Playwright + CDP (`Network.emulateNetworkConditions` 200 kB/s, 150 ms; `Emulation.setCPUThrottlingRate` 4×), `PerformanceObserver('layout-shift')`. Posamezni teki so zelo nestanovitni (osnovna različica 0,02–0,10 v 5 s): primerjaj vsaj 3 teke. Open-Meteo vrne ob veliko meritvah 429/503 in kartice (obeti) ostanejo prazne — ne zamenjaj za napako v kodi.

### Poenotena podoba kartic pod hero kartico (5. 11. 2026)

Referenca sta hero in »Vremenski obeti« (kartica z ikono v čipu, znotraj ploščice, krepka vrednost, tiha pojasnila). Spodnje kartice so imele drugačne odmike (22/25 px proti 16/19 px), polmere (16, 18, 20), leve barvne robove, emoji naslove in tanke monospace številke. Zdaj velja (blok na koncu `style.css`, »Poenotena podoba kartic na naslovnici«; samo podoba, id-ji in JS so nedotaknjeni):

- **Žetoni na `#tab-current`**: `--u-pad` (odmik kartice, `1rem 1.2rem 1.1rem`), `--tile-bg/--tile-bd/--tile-r` (ploščica znotraj kartice: `--fc-bg`, `--fc-border`, `--r-md`), `--tile-solo-bg/--tile-solo-bd` (ploščica neposredno na podlagi strani, enaka kot meritve v hero). Nova kartica ali ploščica vzame žeton, ne piše lastne podlage ali polmera.
- **Kartica** `.card`, `.chart-card`, `.insight-card`, `.omx-card`, `.subscribe-box` imajo isti odmik in polmer `--r-lg`; naslov je povsod `.clabel` z ikono iz sklada v čipu (`.insight-card .ic-head`, `.omx-title`, naslov naročniškega bloka in noge so preslikani nanj). **Brez emojijev v naslovih in brez levih barvnih robov** (`autoAccentCards()` doda `ca-*` rob kartici, katere naslov vsebuje emoji: zato naslov postavi ikono, ne emoji; JS, ki piše naslove, kliče `_ico()`).
- **Ploščice v karticah** (`anom-item`, `bio-item`, `ms-item`, `photo-macro-item`, `streak-item`, `mtr-why`, `mc-item`, `mtr-day`, `yr-item`) imajo isto podlago, rob in polmer. Semantična barva stanja (npr. `mc-item` po vrsti opozorila) ostane v podlagi, ne v levem robu.
- **Vrednosti** (`.cval`, `.ws-big`, `.yr-val`, `.anom-val`, `.mtr-day-val`, `.mtr-why-val`, `.omx-main` …) so Inter, krepko, tabelarične števke, kot v hero (prej tanek JetBrains Mono). Mono ostane za meta besedilo (čas osvežitve, osi grafov). Številke v ploščicah: **decimalna vejica, nelomljiv presledek pred enoto** (`_fmtN()` v `app.js`); pika v teh karticah je napaka.
- **Povzetek dneva** (`.day-summary`) ni več ena temna škatla s črtami in puščicami, ampak štiri ploščice kot meritve v hero (čip z ikono, vrednost, pojasnilo); `inject_current_weather.py` jih polni po id-jih (`day-high` …), zato id-jev ne spreminjaj. Na namizju sta kartici »Zakaj …« in povzetek dneva čez vso širino (prej vsaka v polovici).
- **»Zakaj je danes takšno vreme?«** (`generateWhyWeather()`, `_whyTile()`) ni več odstavek, ampak tri ploščice: **tlačni sistem**, **zrak v dolini**, **kaj sledi**. Vsaka ima čip z ikono (barva po tonu: `ok`/`info`/`warn`/`alert`), naslov, en kratek stavek, lestvico (tlak, razlika do rosišča; nevtralna, `.hm-scale-dew` je v skupnem pravilu in v `SCALES` testa) in številke v pilulah. **Pogoji in pragovi so isti kot v prejšnjem odstavku** (vrstni red vej je pomemben: nasičen zrak pride pred slano), spremenila sta se oblika in dolžina besedila. Vse je izpeljano iz meritve postaje in tako piše pod ploščicami (ni napoved). Naslov pri megli je »Pogoji za meglo«, ne »Megla je zelo verjetna«: vidljivosti nihče ne meri, hero pravi »Možna megla«. Skelet v `index.html` ima tri ploščice (višina rezervirana, CLS 0). Test: `tools/test_why_card.py` (v `parity.yml`: 12 kombinacij vhodov, vse veje, brez `undefined`/emoji/decimalne pike).
- **Osi in oznake grafov** (5. 11. 2026): vsi SVG `<text>` na `#tab-current` so Inter s tabelaričnimi števkami **z enim CSS pravilom** (`#tab-current svg text`): `font-family` je v kodi grafov atribut (JetBrains Mono, ~100 mest) in ima prednost nič, zato ga CSS prevzame brez posega v `app.js`. Nov graf ne rabi nič posebnega. `.chart-range` je Inter; mono ostane samo za časovne žige (`.cu-time`, `.why-updated`).
- **Vrhovi dneva** pod »Urnim temperaturnim profilom« so tri ploščice (`.hp-tile`: najtopleje, najhladneje, amplituda), ne vrstica z emoji.
- **Fenološki koledar**: vrstica je ploščica (ikona iz sklada v čipu, ime in opomba, pilula stanja, **lestvica položaja v oknu GDD5** `hm-scale-range` z `--p` iz `totalGdd`, datumsko okno in GDD). Zadnji vnos (jesen) nima GDD okna in lestvice ne dobi. Barva ikone in pilule je stanje (`aktivno` zeleno, `kmalu` jantarno, `mimo`/`kasneje` tiho). `PHENO[].icon` je ime ikone v skladu, ne emoji.
- **Fotografski pomočnik** (`applyPhotographyWidget()`): faza dneva je pilula z ikono iz sklada (`photo-phase-pill`), dogodki dneva so sedem stolpcev z barvno piko odseka časovnice, časom in oznako (najbližji znotraj 0,5 h je poudarjen), ploščice vrednosti imajo glavo z ikono in lestvico (`hm-scale-range`; temperatura brez lestvice), subjekti so pilule s piko stanja (zelena = ugodno), nasvet je ploščica (`#photo-tip`, prazna je skrita). **Besede »Zlata«, »Modra«, »Noč«, »Somrak« v `phase` so ključ za oceno svetlobe (`phase.includes(…)`)**: ne spreminjaj jih brez klica `ls`. Brez emoji, temperatura z vejico.
- **Emoji v podatkovnih seznamih** (ponovni pregled, 5. 11. 2026): Aktivni nizi, Mikroklima, Sezonski mejniki, Sezona v teku (in »pred/za lanskim«), Značaj postaje, rekord dneva v »Ta dan na postaji«, aktivnosti v »Vremenskem indeksu«, oznaka vremenske umetnosti in luna v »Lunini fazi« so ikone iz sklada: seznami z emoji gredo skozi **`_emoIco()`** (preslikava `_EMO_IC`, neznan emoji pade na `sparkles`), luna je `moonGlyph()` kot v hero. Nov podatkovni seznam z emoji = vnos v `_EMO_IC`. Preverjanje: skript, ki pregleda besedilna vozlišča `#tab-current` za emoji (tipografski ✓ ostane).
- **Slovnica enot v nizih** (`_unitD()`: 1 dan, 2 dneva, 3+ dni; 1 noč, 2 noči) in **`bio-humidex-box`**: rob je bil `hCol+'55'` = »var(--green)55«, neveljaven CSS, zato je ostal bel; zdaj `color-mix(...)`.
- **Decimalna vejica na naslovnici (5. 11. 2026):** obeti (`cu-drain`), biometeo, Mikroklima (čipi podatkov), anomalija dneva, podnebna primerjava, luna in osi grafov 24 h / urnega profila uporabljajo `fmt()`/`_fmtN()` (nelomljiv presledek pred enoto, pravi minus). Pregled: DOM sken `#tab-current` za `\d\.\d` — ostanejo samo datumi (»2.11.«) in licenca (»CC BY 4.0«). Pri predznaku pazi: `sT`/`sR` prenašata minus, številka je `Math.abs`.
- **Roža vetrov** je tri ploščice (`.wr-tile`: roža + legenda, sunki po dnevih, porazdelitev); graf sunkov vzame širino iz `clientWidth` (viewBox 240–480), da pisava ni ogromna na namizju. ID-ji so nespremenjeni.
- **Kartica MTR na naslovnici (`#hmos-…`, 6. 11. 2026)** je v isti podobi kot Obeti: naslov z ikono v čipu (ne logotip), žig »posod. …« desno (mono, na telefonu pod naslovom), preklop Tmax/Tmin kot pilula, ploščice dni in »Kaj model popravi« v Inter (brez monospace) brez ugnezdene škatle. Samo CSS blok na koncu `style.css` (`#tab-current …`); zavihek MTR (`#tab-mtr`) ima svojo podobo in je nedotaknjen.
- **Zavihek »Napoved« (`#tab-forecast2`, 5. 11. 2026):** naslov kartice napovedi in legenda grafa »Pregled neba — 24 ur« imata ikone iz sklada (`.sky-lg`), vrstica vira nima več emoji ure. Graf se ne naloži brez Open-Meteo, zato je preverjena samo legenda.
- **Ostali zavihki: osrednja normalizacija v besedilu (19. 11. 2026, `_slDecPane()` v `app.js`).** Pregled (`tabscan`, Playwright, vsi zavihki z omrežjem) je našel ~1400 emojijev in ~500 decimalnih pik; ročno popravljanje ~750 mest `.toFixed(` je tvegano (koordinate v atributih SVG morajo ostati s piko), zato popravek ni po klicnih mestih, ampak na izhodu, po vzoru enega CSS pravila za pisavo osi: `MutationObserver` + `switchTab()` zaženeta (debounce 250 ms) prehod po besedilnih vozliščih **aktivnega zavihka** (razen naslovnice, ki je urejena pri viru, galerije in skupnosti z uporabniškim besedilom). (1) **Decimalna vejica** (`_slDecText()`, `_SL_DEC`): samo 1–2 decimalki (tri bi bile tisočica: »2.541 dni«), ne za datumom (»2.11.«), različico (»v2.1«), potjo/ID in »CC BY 4.0«; velja tudi za atributa `title` in `aria-label`. Chart.js dobi `defaults.locale = 'sl-SI'`. (2) **Emojiji → ikone iz sklada** (`_EMO_NORM`, `_slEmoNode()`), barvni krogi 🔵🟠🟤🔴🟡⚪🩵 → CSS pike v isti barvi (`_EMO_DOT`, `.emo-dot`), ker so barvna oznaka stopnje; samo emojiji s preslikavo, **taksonomski/folklorni (žuželke, ptiči, pregovori, otroški del) in neznani ostanejo**, tudi v SVG besedilu in v atributih. Ikona v preslikavi mora biti v spritu (`tools/emoji_to_icons.py`, `EXTRA`; ikone iz `lucide-static`): to preverja `tools/test_decimals.py` (v `parity.yml`). **Nov emoji v podatkovnem prikazu zavihka = vnos v `_EMO_NORM` in ikona v spritu**, ne ročna zamenjava na vsakem mestu. Rezultat: emojiji v zavihkih ~1400 → ~100 (narava, pregovori, otroški del, puščice ↔), decimalnih pik 0. Strošek: drugi prehod brez sprememb 1,4–6,8 ms (CPU 4×). **Ni narejeno:** emojiji v `title`/`aria-label` in v SVG `<text>`; `.toFixed(` v kodi ostaja (izpis je vejica po normalizaciji).
- Po spremembi: `npm run minify && node tools/critical_css.mjs` in commit `index.html` (kritični CSS je izpeljan).

### Naslovnica na telefonu: temperatura nad pregibom (6. 11. 2026)

Filip: zgornji del je »natrpan, preveč vsega namesto vremenskih podatkov«. Pred spremembo je bila temperatura na telefonu (390 × 844) pri 591–644 px (~76 % višine), po njej pri ~174 px (~21 %). Samo ≤ 560 px (blok »Naslovnica na telefonu« na koncu `style.css`); širši zasloni so pikselsko enaki kot prej.

- **Glava je ena vrstica** (logotip levo, Meni desno, levo od fiksnega gumba teme). Pilula postaje (`.stn-badge`) odpade (isto piše vrstica v hero), MeteoGobar/Črnivec/MeteoZima in preklop Preprosto/Napredno so **v meniju** (`.qn-mob`, `.qn-mode` v `index.html`; stanje preklopa sledi `dataset.mode` ob odprtju menija). Na ≤ 360 px je Meni samo ikona.
- **Statusna vrstica je ena vrstica stalne višine** (`min-height:40px`, pilula »V živo« + ikone Deli, Osveži, Obvestila, Moja opozorila, Namesti; besedila gumbov so skrita s `font-size:0`, imena ostanejo). »Posodobljeno: čas« (`.st-upd`) in lokalni čas sta na telefonu skrita: hero piše »pred N min«. Nov gumb v tej vrstici mora biti ikona 38 px, sicer se vrstica prelomi (CLS).
- **Tekoči trak (`#ticker-wrap`) je na telefonu skrit** (ostane v DOM, JS ga polni). Vrnitev: odstrani `.ticker-wrap` iz bloka.
- **Hero je pred zavihki.** `main` je stolpec z `order`, `#tab-current.active` je `display:contents`, da je `.hero` neposreden element in lahko stoji pred `.tab-nav-wrap`. Vrstni red: 0 ponudba pogleda, status, odštevalnik, živi dogodek, **nowcast (ostane nad herom, Filipova odločitev 26. 10.)** → 1 hero → 2 zavihki → 3 vse ostalo (teaserji, kartice, ostali zavihki). Na drugih zavihkih hera ni (ni aktiven), zavihki so tam takoj pod statusom. JS ne bere škatle `#tab-current` (samo `classList`), zato `display:contents` ne moti. **Nov element nad herom naj dobi `order:0` samo, če odgovarja na »kakšno je vreme zdaj«**; privzeto `order:3`.
- **Dopolnitev 9. 11. 2026 (Filip): glavni navbar je neposredno pod vrstico »IREICA1 · Rečica ob Savinji · 366 m · pred N min«.** Vrstica (`#hero-station`) ni več v hero kartici, ampak je otrok `main` tik pred `.tab-nav-wrap` (na vseh širinah; prej je bila prva vrstica hero mreže, zato je mreža brez področja `st`). Vrstni red na telefonu: vrstica postaje (order 1) → navbar (2) → hero (3) → ostalo (4). Pravila slogov so `main>.hero-station`, ne več `.hero-b .hero-station`. Vrstica je vidna tudi na drugih zavihkih (kaže svežino meritve).
- **Panel »Vremenski dogodek v teku« (`#live-event-wrap`) je pod hero kartico, ne nad njo** (5. 12. 2026, issue #1731): sproži se po prvi meritvi (~5 s) in je ob zmrzali sprožil skoraj vsako decembrsko jutro (`evaluateLiveEvent()`); nad herom je stran potisnil za ~160 px (CLS na telefonu 0,21 → 0,06 po premiku). Element, ki ga JS odkrije šele po podatkih, ne sodi nad hero (izjema je nowcast po Filipovi odločitvi). **Pozimi (december–februar) zmrzal sproži dogodek šele pri ≤ −10 °C** (Filip, 5. 12. 2026; `liveFrostLimit()`, vnos »močan mraz«), ostale mesece pri ≤ 0 °C. Test: `tools/test_live_event.py` (v `parity.yml`, 3 mutacije).
- Posledica (stanje do 9. 11. 2026): zavihki Napoved/MTR … so bili pod herom (~1,6 zaslona), zdaj nad njim. Če se pokaže, da jih obiskovalci iščejo, jih je mogoče vrniti nad hero z enim pravilom (`main>.tab-nav-wrap{order:-1}`) ali dodati spodnji navigaciji.
- Po spremembi: `npm run minify && node tools/critical_css.mjs` in commit `index.html`.

### Hero B: ploščice namesto ene škatle (1. 11. 2026)

Filip je hero kartico imel za »veliko zmedo« (pred prvo meritvijo devet blokov petih slogov, podvojene informacije). Izbral je varianto B iz štirih predlogov. Samo videz in razporeditev, id-ji so ostali:

- `.hero.hero-b` je mreža brez lastne podlage; vsaka ploščica (`.hb-tile`, `.hm`) nosi svojo. Zaporedje: vrstica postaje → glavna (temperatura, ikona + stanje, en čip »od včeraj«) → **»Danes«** (krepek stavek + graf + drsnik) → 4 meritve (2×2; na ≥ 760 px v desnem stolpcu) → `<details class="hb-more">` »Več podrobnosti« (razpon dneva, UV, PM₂,₅, luna) → podnožje (dnevno dejstvo + točnost MTR) → zvok/deli.
- **»Občutek« je čip samo, če se od temperature razlikuje ≥ 1 °C** (`applyObs`); sicer ponavlja številko. **Rosišče** je samo še v ploščici vlage (`hs-dew-line`); `#dew-line` je v HTML skrit zaradi `inject_current_weather.py` (`dewpt-hero`). Vrstica »danes 74–97 %« pri vlagi in sparklini 24 h v ploščicah tlaka/vlage so skriti (podatki ostanejo v DOM).
- Stavek v »Danes« ima prvi del krepek (`renderHeroBriefing()` sestavi `<strong>`, ne `textContent`); `hero-briefing` in `hero-spark-wrap` imata v skritem stanju rezerviran prostor (brez CLS). **Oblaček »ZDAJ« je pozicioniran glede na rob `.hero-spark-wrap`, zato je prostor nad grafom `margin-top`, ne `padding-top`.**
- `#hero-canvas` je zdaj v glavni ploščici (`_heroCanvas.parentElement`), ne v `.hero`.
- Nova ploščica na hero kartici = vnos v `.hero-metrics` ali `.hb-more`; na ≥ 760 px potrebuje `grid-area`.
- Po spremembi: `npm run minify` + `node tools/critical_css.mjs` (kritični CSS je izpeljan).

### Hitra vprašanja: ploščice z odgovorom (2. 11. 2026)

Vrstica pod hero kartico (`#qa-bar`) ni več treh emoji gumbov z odgovorom v temnem pojavnem oknu. Tri ploščice stalne višine (10,8 rem na telefonu, 7,4 rem v širokem prikazu; rezervirano že v HTML: brez CLS) kažejo odgovor same: značka (Da, Blizu, Ne, Možna), ključna številka in čas (»−1,2 °C · jutri ob 5:00«). Tap odpre podrobnosti (graf, dejstva, vir) pod ploščicami, ne čez zaslon.

- **Izbor ploščic** (`_qaPlan()`): vedno **dež** v sredini; jun–sep vročina + nevihta, ostalo zmrzal (mar–maj, okt–feb) + megla ali, ob napovedani snežni kodi (nov–feb), sneg, maj tudi nevihta. Prej je »Kdaj bo dež?« zaradi prioritete 20 v praksi izpadel; vprašanji »UV« in »Kaj naj oblečem?« sta odstranjeni (UV je ploščica na heroju, obleka v stavku »Danes«). Nova tema = vnos v `_QA` + `_QA_LABEL` + izbor v `_qaPlan()`.
- **Podatki**: urna napoved Open-Meteo (`_forecastHours`, ista kot za obete, nobenega novega klica). Zmrzal poleg tega kaže **MTR `p_frost`** (`_mtrFetch()`, po datumu jutra z najnižjo točko), ločeno od Open-Meteo (vira se ne zlivata); brez MTR ploščica deluje naprej brez te vrstice. Jutranji okvir je prvo jutro (0:00–9:00) z vsaj štirimi urami, sicer naslednje.
- **Urna vrednost z žigom T velja za T-1h..T**: začetek dežja je T-1, konec T; prva ura (T = zdaj) se izpiše kot »Zdaj«. Dež šteje od verjetnosti ≥ 50 % (kot prej), trajanje se razširi, dokler je verjetnost ≥ 40 % ali padavine ≥ 0,1 mm.
- Vse je **modelska napoved, ne meritev** in tako piše pod grafom. Za meglo piše, da vidljivosti nihče ne meri; za sneg, da postaja snega ne meri.
- Grafi so SVG z barvami v CSS razredih (`.qa-*`, barva pojava je `--qh`), zato menjava teme ne zahteva ponovnega izrisa. Ikone so iz sklada (`#i-…`), ne emoji. Ob izpadu podatkov se po 20 s pokaže »ni podatka«, ne večno nalaganje.
- **Videz »barvne kartice«** (2. 11. 2026, po Filipovi izbiri variante A): vsak pojav ima gradient svoje barve (`--qh` → `--qh2`), veliko ikono v ozadju (`.qa-art`), krog z gradientom ob ikoni in obarvano številko; moč barve nosi stanje (Da > Blizu > Ne), utišano je samo to, česar ni. Na ≥ 600 px širine **kontejnerja** (`.qa-bar`, `@container qa`, ne okna) je ploščica vodoravna (velik krog, številka 2 rem) in se podrobnosti razdelijo v dva stolpca (graf levo, dejstva desno), sicer bi bil graf čez vso širino trikrat povečan. Barve pojavov so iz sloga strani (`--cyan`, `--rain-col`, `--blue`, `--purple`, `--amber`), tema se menja prek `[data-theme="dark"]`; barva ikone v krogu je bela (svetla tema) oz. temna (temna). Alternativne različice (graf v ploščici, skupni pas 24 ur, vrstice) so bile pokazane in zavrnjene; skupni pas ali vrstice sta možnost, če bo spet premalo izkoriščen širok zaslon.
- **Nalaganje je odporno na počasen ali odpovedan Open-Meteo** (2. 11. 2026, ploščice so ostale v »nalagam« in »Vremenski obeti« prazni): `_archFetch()` ima rok 20 s (prej je odgovor brez konca držal vso vrsto) in **odgovora z napako (`error:true`, npr. 429) ne shrani v predpomnilnik** (prej je ostal do konca seje, ponovni klic je dobil isto napako); `fetchComingUp()` ob neuspehu ponovi 3× (4 s, 10 s, 10 s). Zadnji uspešen prenos (do 3 h star) je v `localStorage` `wx-qa-hours-v1`: ploščice ga pokažejo takoj in v podrobnostih to povedo (»Prikazan je zadnji prenos (pred N min)«); svež odgovor jih prepiše. Brez prenosa in brez shrambe po 20 s piše »ni podatka«, ne večno »nalagam«. Obeti in hero še vedno berejo samo svež `_forecastHours` (shramba velja samo za ploščice).
- **Rezerva prek workerja** (2. 11. 2026, uporabnik: graf na heroju, 7 dni in obeti se ne naložijo): neposreden klic Open-Meteo iz brskalnika ob 429 (omejitev po IP) ne uspe, `fetchComingUp()` zato ob odgovoru brez `hourly`/`daily` pokliče `PROXY + '/napoved-om'` (`worker.js`, stalen URL brez parametrov obiskovalca, rob 10 min prek `cacheTtlByStatus`, napake se ne predpomnijo). Tako Open-Meteo dobi en klic na 10 min za vse obiskovalce. Začne delovati po deployu workerja.
- **Hitrost** (2. 11. 2026, »izredno počasno«): `fetchComingUp()` NE gre več skozi `_archFetch` (ta vrsta streže tudi arhivske klice, 650 ms razmika in rok 20 s: napoved je čakala za njimi). Vrstni red: `wx-cu-v1` (celoten odgovor v `localStorage`, do 20 min star se uporabi brez klica) → worker `/napoved-om` (8 s) → neposredno Open-Meteo (10 s) → shramba do 3 h stara (tak izris vrne `false`, torej se klic ponovi). Pred workerjevim deployem `/napoved-om` vrne 404 in gre klic naprej na Open-Meteo.
- Po spremembi: `npm run minify && node tools/critical_css.mjs` in commit `index.html`.

### Ploščice hero kartice: glava z ikono, lestvica, barva po vremenu (31. 10. 2026)

Po referencah (komplet kartic, merilniki UV/vetra/tlaka, vremenske kartice Aeris). Samo prikaz; id-ji in pravila `numOf()`/`hs-rain-rate` veljajo naprej.

- **Anatomija ploščice**: oznaka z ikono v barvnem čipu (`.hm-ic`, ikone iz sklada) je zgoraj, vrednost pod njo. Vrstni red postavi CSS `order`, DOM ostane vrednost → lestvica → oznaka, da se `.hm-lbl+.hm-sub` in branje ne spremenita.
- **Lestvica z oznako položaja** (`.hm-scale`, `renderHeroScales()` v `app.js`): vlaga 0–100 %, veter 0–50 km/h (črtica = sunek), tlak 980–1040 hPa (črtica pri 1013), UV 0–11, današnji razpon min–maks (oznaka = trenutna temperatura), dež je polnilo **količine danes** po korenu do 30 mm (do 4. 11. 2026 intenzitete do 10 mm/h; glej spodaj). Višina je rezervirana v HTML, oznaka se pokaže šele ob podatku (`data-on`): brez CLS. Na preprostem pogledu skrito. **Meje lestvic so izbira za prikaz, ne pragovi opozoril.**
- **Barva hero kartice po vremenu**: `setHeroWx()` postavi `data-wx` (`clear`/`cloud`/`rain`/`storm`/`snow`/`night`), CSS rahlo obarva kot žarenje v zgornjem desnem kotu (≤ 22 %). Brez atributa je videz nespremenjen. Nov `data-wx` = tudi barva v obeh temah in preveri kontrast besedila.
- Nov kritični CSS in `style.min.css` naredi `minify-assets.yml` po mergu; do takrat se lestvice pred celotnim CSS kratko pokažejo brez oblike.

### Ikona stanja, kontrast v svetli temi in pas brez emoji (4. 11. 2026, audit `docs/audit-grafika-hero-2026-11.md`)

- **Ikona stanja ponoči:** `_condImg()` izbere nočno različico (`_WXCOND_ICON_NIGHT`: megla, nevihta) po **pravem sončnem zahodu na postaji** (`_isNightAt()` prek `sunTimes()`, rezerva ura 23–5), ne po uri. Ob 21. uri novembra je bila ob oznaki »Oblačno« ikona `fog-day` (sonce). Kadar je `_wxCond === 'fog'`, je oznaka pod ikono **»Možna megla«** (`_condLabelShown()`; megla je sklep iz vlage in vetra, vidljivosti nihče ne meri): ikona in oznaka sta ista odločitev. Statična ikona v `inject_current_weather.py` megle ne pozna (JS jo po nalaganju zamenja). Test: `test_parity.hero_ikona_noc_in_megla`. **Isti sončni zahod velja za oznako in ikono** (5. 11. 2026, pregled kode): `getCondition()` in `_getConditionLabelFromObs()` štejeta noč prek `_isNightAt(čas, obs)` (koordinate iz meritve, rezerva `_lastBriefObs`, šele nato ura <5 / >22), ne več po uri; prej je bilo ob 17.–23. uri novembra »Oblačno« z ikono oblaka tudi ob jasnem nebu. Statična ikona (`hero_is_night()` / `sun_times_utc()` v `inject_current_weather.py`) je kopija `sunTimes()`; `test_parity.hero_ikona` primerja oboje (z in brez koordinat, 19. ura). **Ikona pretekle ure na drsniku** (`_condImg(label,108,true)`) ne prevzame `_wxCond`: stanje (megla, nevihta, sneg) opisuje zdaj, ne tiste ure. Ime ikone je čista funkcija `_condIconName(label,wc,night)`. Ozadje/zvezdno nebo (`updateBgFromObs`, `showStarfield`, fotografije) še vedno štejejo noč po uri 23–5.
- **Pretekle ure v grafu »Danes«** so utišane z barvo in težo (`.hsc-col.past`), **ne z `opacity` celega stolpca** (prej 2,3:1 in 3,5:1 v svetli temi). Gumba »Poslušaj vreme«/»Deli karto« imata v `.hero-b` podlago kartice (v svetli temi je stran živo modra, prosojen gumb je imel 2,0:1). axe na `.hero-b`: 0 kršitev v obeh temah.
- **Pas nad hero kartico (`buildTicker()`) in `.dfc-icon` v nogi:** ikone iz sklada (`_ico()`, `generate_daily_fact.py` zapiše ime ikone), decimalna vejica (`dc()`), presledek pred `%` in `°C`. Test: `test_parity.hero_pas_brez_emoji`.

### Ploščica »Padlo danes«: ena časovna os (4. 11. 2026, audit točki 2 in 3)

- **Lestvica pod številko je količina danes** (`heroScalePos()` `rain`, polno = 30 mm, koren; Python kopija v `hero_scale_positions()`, test `hero_lestvice`): prazna proga pod »6,3 mm« se je brala kot »skoraj nič«, ker je kodirala intenziteto (0 mm/h). Intenziteta je samo besedilo »trenutno 0,0 mm/h« (modro, ko dežuje). Ključ v `_hsc` je `rt` (`precipTotal`), ne več `rr`.
- **Tri vrstice, tri okna, vsako poimenovano:** »napoved: … do polnoči« (Open-Meteo, **preostanek dneva**; »do polnoči« je zdaj viden tudi na telefonu, ploščica je v mreži 2 stolpcev), MTR (zamrznjena napoved za **cel dan**) in izmerjeno nad njima. `_heroMtrText()`: dokler danes ni padlo (izmerjeno < `HERO_WET_MM` = 0,2 mm, isti prag kot `WET_DAY_MM`, test `prag mokrega dne`), piše **»MTR za cel dan: dež 85 % …«**; ko je že padlo, v preteklem času **»MTR je napovedal: dež 85 % · ~2,0 mm«** (brez »≥ 5 mm«), da ne trdi nasprotja z napovedjo za preostanek dneva in je viden napovedano proti izmerjenemu. MTR vrstice **ne skrivaj**, ko se je zmotil: to je odgovornost, ne hrup. Test: `test_parity.hero_mtr_vrstica`.
- Pravili z vrha razdelka ostajata: pred številko v `hs-rain-today` ni elementa, `hs-rain-rate` je `<span id>` brez vgnezdenega elementa.

### Tipografska lestvica hero kartice (4. 11. 2026, audit točka 6)

- **Pet stopenj + prikazna številka** (`style.css`, takoj pred temo »dark«): `--fs-xs` 12 px (oznake, ure, drobni podatki, gumbi), `--fs-sm` 13 px (sekundarno besedilo, enote, oznake ploščic), `--fs-md` 16 px (stavek »Danes«), `--fs-lg` 20 px (vrednost hitrega vprašanja na telefonu, fluidno do 17 px na 320 px), `--fs-val` 24 px / `--fs-val-wide` 28 px od 760 px (vrednosti meritev), `--fs-xl` 32 px (hitro vprašanje v širokem prikazu). Prej 18 velikosti, deset med 10 in 14 px in ~40 besedil pod 12 px; zdaj 7 vrednosti in **nič pod 12 px**. Temperatura (`.temp-huge`) in ikone so prikazne in so zunaj lestvice.
- **Nov rem v hero kartici ni dovoljen** (`.hero-b …`, `.hsc-col`, `.qa-…`, `.sc-btn`): vzemi spremenljivko. `tools/test_hero_tipografija.py` (v `parity.yml`) pade na vsaki drugi vrednosti. Enote z vgrajenim `font-size:.7rem` (HTML in JS) preglasita `.hero-b .hm-val>span[style]` in `.hero-b .hm-sub [style*="font-size"]`.
- **Posledica 12 px:** najširša temperatura v stolpcu grafa je ~24 px (»−12,3°« ~37 px), zato `renderHeroSpark` stolpce **izmeri** in jih pri premajhnem razmiku zloži na vsakih 6 ur (na 390 px ostane 3 h, od ~360 px navzdol 6 h). Prej fiksen prag 27 px. Širina oznake najvišje temperature je `7,1 px × znaki` (prej 6,2 pri 10,5 px).
- **Ni narejeno:** preprost pogled (`html[data-mode="simple"]`) ima svoje velikosti in ni preslikan na lestvico; ostali deli naslovnice (kartice pod hero kartico) so izven obsega.

### Barvna skala temperature je podatkovna barva, ne znamčna (4. 11. 2026, audit točka 7)

- Hladni pas skale (`tempColor()`, 0–8 °C) je bil cian `#67e8f9`, **10 ΔE od znamčnega ciana** (`--cyan` `#22d3ee`, »rec« v logotipu): ista barva je hkrati pomenila »znamka« in »hladno« (in številka ima še žarenje). Zdaj: temna tema <0 `#bae6fd`, 0–8 **`#8ab4ff`** (periwinkle), svetla <0 `#1e3a8a`, 0–8 `#1d4ed8`, 8–15 `#15803d` (prej teal `#0f766e`, 23 ΔE od svetlega ciana `#0e7490`). `feelsStyle()` (hladni stopnji, v svetli še »Hladno«), kartica za deljenje in stolpčni graf mesečnih temperatur (`an-monthly-temp`) imajo iste barve.
- **Črta in polnilo grafa »Danes« imata svojo funkcijo** `tempColorChart()` (5. 11. 2026): pas 15–22 °C v `tempColor()` je barva besedila (bela/skoraj črna), kar je za številko prav, za črto in polnilo pa ne (črta kot os, polnilo kot lisa); zato graf tam uporabi limeto (`#bef264` / `#4d7c0f`), drugod je enaka `tempColor()`. Test: `test_temp_barve.py` (ΔE do sosednjih stopenj ≥ 12, do znamčnega ciana ≥ 25, kontrast črte 3:1).
- **Pravilo:** nobena stopnja skale ni bliže znamčnemu cianu kot 25 ΔE (CIE Lab), sosednji stopnji sta ≥ 12 ΔE narazen, kontrast na podlagi kartice ≥ 4,5:1. Test: `tools/test_temp_barve.py` (v `parity.yml`). Če se znamčni cian spremeni, test pade na preverjanju `--cyan`: posodobi `BRAND_CYAN` in preveri ΔE znova. **Znamčni cian ne sme postati barva podatka** (vrednost, stolpec, črta) na kartici, ki ima ob sebi logotip.
- Legende skale ni (nobena stopnja ni edini nosilec pomena: številka je izpisana, barva je podkrepitev). Žarenje (`#temp-val`, `text-shadow … currentColor`) je samo na glavni številki; drobne podatkovne številke (stolpci, pas, hitra vprašanja) ga nimajo, tako naj ostane.
- **Ni narejeno:** zelena stopnja 8–15 °C v temni temi (`#6ee7b7`) je 17 ΔE od UI-akcenta `#6FBF95` (zavihek »Zdaj«); `.mtr-st.st-frost` (`#67e8f9`) in ploščica »Zmrzal« med hitrimi vprašanji (`--cyan`) so ostala v ciano družini (pojav, ne temperatura).

### Hierarhija ploščic in lestvice vrednosti (4. 11. 2026, audit točki 8 in 9)

- **Dve ravni ploščic** (`--hb-bg1/bd1/sh1` in `--hb-bg2/bd2/sh2` na `.hero-b`, svetla tema v `:root:not([data-theme="dark"]) .hero-b`): **raven 1** = glavna ploščica (`.hero-top`) in »Danes« (`.hb-day`): močnejša podlaga, svetel rob, senca. **Raven 2** = meritve (`.hm`), »Več podrobnosti«, noga, hitra vprašanja (`.hb-tile`): ravno, brez sence. Prej so imele vse enako podlago, rob in senco (`--hero-bg`, `--sh-1`), hierarhijo je nosila samo velikost. Nova ploščica v hero kartici izbere raven, ne piše lastne podlage.
- **Svetla raven 2 je `.93`, ne manj**: pri `.8` zasije modra podlaga strani skozi in kontrast mutiranega besedila pade na ~4,2:1 (axe ga je ujel kot napako na povezavi MTR v nogi).
- **Pravila ravni stojijo PRED spremenljivkami**: clean-css 5.3.3 (level 1) je ob obratnem vrstnem redu tiho izpustil `.hero-b .hb-tile` iz `style.min.css` (hb-foot in hitra vprašanja bi izgubila podlago in rob, `style.css` pa bi izgledal pravilno). Test `test_hero_ploscice.py` preverja tudi minificiran CSS.
- **Lestvice vrednosti:** vlaga, veter, tlak in razpon dneva so **ena nevtralna sekvenčna lestvica** (`--sc-bg` iz barve besedila, 10 → 42 %), brez barvnega pomena. Prej pet različnih gradientov (rdeč konec pri vetru je zvenel kot nevarnost, meje so izbira prikaza). **Semantične barve samo tam, kjer obstaja prag: UV** (zeleno → rdeče). Dež je polnilo količine (ena barva), luna upodobitev (temno → osvetljeno). Nova lestvica mora biti v `SCALES` v `tools/test_hero_ploscice.py`.
- Ni narejeno: višina hero kartice na telefonu (~1,6 zaslona); ploščice so enako visoke kot prej.

### Graf »Danes«, PM₂,₅, megla, tap-cilji, polmeri (5. 11. 2026, audit točke 10–16)

- **Črta grafa nosi barvo temperaturne skale** (`tempColor()` po točkah, vodoravni `linearGradient` `heroSparkLine`), polnilo pod njo je barva zdajšnje temperature (kot številka v glavni ploščici); pika, vodilo in sij prevzamejo barvo izbrane ure (`moveHeroSparkMarker`). Prej: črta modra, številka cian, oznake bele. CSS `.hspark-line` NE sme imeti `stroke` (pravilo bi preglasilo atribut). Graf se ob menjavi teme prerisuje prek `_themeRedraw`.
- **Stavek pod »Danes«** (`forecastPhrase()`): kadar je vrh naslednjih 24 ur (zaokroženo) višji od današnjega in je jutri, se začne z »V naslednjih 24 urah do približno N °C«, dež dobi besedo »jutri«; sicer ostane »Danes do približno …«. Razlog: zvečer je oznaka grafa pokazala »↑ 8,1° · jutri 13:00« pod »Danes do približno 6 °C«. Test: `test_parity.hero_stavek_danes_ali_24_ur`.
- **PM₂,₅ Varpolje** ima lestvico (`.hm-scale-pm`, razredi EAQI 10/20/25/50/75 µg/m³ na korenski skali do 100, `pmScalePos()`; meje v CSS so `sqrt(meja/100)`, preverja `test_pm_tile.py`), vrstico vira in časa (`hs-pm-src`: »sosednja postaja IREICA7 · pred N min«) in **nevtralno številko** (barvo razreda nosita lestvica in besedna oznaka; prej je bila cela številka vijolična). Je gost, ne referenca: IREICA1 ostaja podpis kartice.
- **Meglene proge** na glavni ploščici (`#hero-canvas`, tip `wisp`): trde elipse so zamenjali mehki radialni prelivi (`_wispGrad`); ostre vodoravne proge ob robu so izgledale kot napaka izrisa.
- **Tap-cilji ≥ 44 px** (`.hero-b .sc-btn`, povezava MTR), na ≤ 420 px gumba delita vrstico (`flex:1 1 0`), na ≤ 360 px je prvi širši; besedilo se ne prelomi (preverjeno na 320 px).
- **Polmeri hero kartice so žetoni** `--r-sm` 8 / `--r-md` 14 / `--r-lg` 20 / `--r-pill`: ploščice 20, notranji bloki 14, čipi in gumbi pilula (prej 10, 13, 14, 16, 50px, 99px).
- **`%` je vezan s številko** (`\u00A0%` v obetih, hitrih vprašanjih in kartici MTR): »verjetnost 0 %« se na 320 px ne lomi.
- Po spremembi `app.js` ali `style.css`: `npm run minify && node tools/critical_css.mjs`.

### Graf »Danes«: črta + stolpci po 3 ure, graf sam premika uro (1. 11. 2026)

Filip je izbral varianto C izmed štirih predlogov (kapsule, žareča črta, črta in ikone, nebo). Samo prikaz; podatki in `_fcSliderUpdate()` so nespremenjeni.

- **Pod črto je stolpec na vsake 3 ure** (`#hero-spark-cols`, `.hsc-col`): ikona vremena (Meteocons, ista kot v obetih), temperatura, ura na steni. Prihodnje ure so iz `_forecastHours` (`_wmoIconName`), pretekle iz urnih meritev (`_COND_ICON[_getConditionLabelFromObs]`; **ne `_condImg()`**, ta bere trenutno stanje `_wxCond` in bi vsem preteklim stolpcem dal današnjo ikono). Pod 27 px razmika (ozek zaslon) so stolpci na 6 ur, sicer se temperature prekrivajo.
- **Ločenega drsnika ni več na zaslonu**: vlečenje po `#hero-spark-wrap` (pointer events, `touch-action:pan-y`) nastavi vrednost skritega `#fc-slider` in sproži `input`; ta ostane za tipkovnico in bralnike zaslona (Escape ali dvojni dotik vrneta na »zdaj«). Skriti drsnik ima `position:absolute;1px;opacity:0`, ne `display:none`, da ga tipkovnica doseže. Vlečenje velja samo ob pritisku (tudi z miško), ne ob lebdenju: hero številka bi se sicer spreminjala ob vsakem premiku miške.
- Oznaka (`#hero-spark-now`) kaže uro in temperaturo (`05:00 · 6,9°`, z vejico) in ostane znotraj kartice; oznaka najvišje temperature (↑ vrednost · ura, od zdaj naprej) se umakne, če bi jo prekrila.
- **Višina je rezervirana** (`.hero-b .hero-spark-wrap[hidden]{height:184px}` = SVG 110 + stolpci 72 + 2): pri spremembi višin popravi obe mesti, sicer je CLS. Po spremembi: `npm run minify && node tools/critical_css.mjs`.
- Podatek o izmerjeni uri v stolpcu je zaokrožen na polno uro (meritev je lahko ob :16), samo za oznako.
- **Graf začne pri prvi razpoložljivi uri** (`minH = pts[0].h`, ne trdih −6 h): brez urnih meritev (še niso naložene ali jih ni) je bila leva petina prazna (2. 11. 2026, živa stran). `#fc-slider.min` se postavi na isto vrednost, sicer vlečenje in krivulja nista na isti skali. Ura, ki ni današnja, ima v oznaki besedo (`_sparkDayWord()`: »jutri 13:00«); zvečer je najtoplejša ura že jutri, stavek »Danes do približno N °C« pa šteje samo današnji dan.

### Drugi krog: predizrisane lestvice, luna, rosišče, sparkline, kartice dni (31. 10. 2026)

- **Lestvice v predizrisanem HTML**: `heroScalePos()` (app.js, čista funkcija) in `hero_scale_positions()` + `patch_hero_scales()` (`tools/inject_current_weather.py`) zapišeta `--p`/`--p2`/`data-on` v `#hsc-*`, da oznake ne čakajo na JS. Podvojitev preverja `test_parity.hero_lestvice` (+ 3 mutacije). Lestvica lune (`hsc-moon`) je samo JS (datum, ne meritev).
- **Ploščica Luna** (`renderHeroMoon()`, `calcMoon()`): faza, osvetljenost in dni do polne lune/mlaja, računano lokalno. Glif (`moonGlyph()`) je namenoma brez `<defs>`/id-jev, ker ima velika risba v kartici Astro (`moonPhaseSVG`) id-je in bi se podvajali. Sekundarna vrstica ima zdaj 4 ploščice (span 3), na telefonu je Luna čez dva stolpca.
- **Rosišče pod vlago** (`hs-dew-line`, `dewLabel()`); **sparkline** 24 h za tlak in vlago (`renderTileSpark()`, urne meritve; razpon osi je najmanj 4 hPa oz. 25 %, da šum ne izgleda kot sprememba). Samo prikaz, v preprostem pogledu skrito.
- **Ta mesec / Rekordi leta**: glava ploščice je ikonski čip kot na hero (`_yrHead()`); padavine imajo **segmentirano vrstico** (`_segBar()`, 10 polj po 20 % običajnega za isto obdobje, sredina označena; običajno = povprečje prejšnjih let iz `buildClimateCard`, `_climRain`). Naslovi kartic na `#tab-current` imajo ikono v čipu (`.clabel>.ic:first-child`).
- **Kartice dni v obetih** (`fetchComingUp()`, 31. 10. 2026, drugi krog): `data-wx` iz WMO kode (`_wmoCat()`); scena je `<span class="cu-scene">` v kartici (nebo, sonce/oblaki/dež/sneg/megla/nevihta in gričevje, stalna višina 10,6 rem z mehkim izzvenom, da ne seže čez vrstico padavin; ne animira se). Velika najvišja temperatura, **vrstica razpona** znotraj tedna (od najnižje do najvišje temperature tedna, barvi iz `tempColor()`; vir številk je isti kot na kartici: MTR, kjer ga ima dan, sicer Open-Meteo, vira se ne zlivata), vikend ima piko ob oznaki, emojiji pri padavinah so ikone iz sklada. Barve neba so barve prikaza, ne podatkov. `.cu-day>*` mora ostati `position:relative`, sicer scena prekrije besedilo.
- **Kritični CSS je bil zastarel** (ugotovljeno 31. 10.): korak v `minify-assets.yml` je `continue-on-error` in je trajal ~20 s (najverjetneje pade pri nameščanju Playwrighta), zato `index.html` ni dobil novih pravil. Izmerjeno (Playwright, CDP omejitev 200 kB/s + 150 ms + CPU 4×, 3 teki): **CLS na telefonu 0,36 pri zastarelem kritičnem CSS, 0,043 s svežim** (namizje 0,036 → 0,015). Po večjih spremembah `style.css` zato poženi `npm run minify && node tools/critical_css.mjs` in commitaj `index.html`; ne zanašaj se na CI.

### Radar: drsnik, napoved za točko; pilula stanja podatka (31. 10. 2026)

Po referenci IMSS (časovni trak s predvajanjem, klik na točko) in pilulah »Live« iz ostalih referenc. Samo `app.js`/`style.css`/`index.html`, workerja ni bilo treba spreminjati.

- **Drsnik `#mrad-track`**: ročica, vlečenje (pointer events, `touch-action:none`), tipkovnica (puščice, Home, End; `role="slider"`, `aria-valuetext` je ura okvirja) in tri časovne oznake pod trakom (prvi, srednji, zadnji okvir). Stari `onclick` je zamenjal `onpointerdown`; `meteorecRadarSeek()` je ostal. Prvi okvir, ki ni naložen, se preskoči na najbližjega naloženega (kot prej).
- **Značka zadnjega okvirja**: »zdaj« samo, če je okvir mlajši od 20 min, sicer »pred N min« (jantarno). Starega okvirja ne skrijemo.
- **Klik na prazen del karte** odpre okno z **modelsko napovedjo Open-Meteo za tisto točko** (padavine 6 h nazaj in 18 h naprej, temperatura zdaj, vsoti 6 h/18 h). **Ni radar in ni meritev** in tako piše v oknu; radarskih vrednosti iz slike ne beremo (ni CORS-a ne preslikave barv). Točka je zaokrožena na 0,01°, rezultat se 10 min hrani po točki; klik na celico, okno ali kontrolnik ga ne sproži. Brez podatka okno pove, da napovedi ni bilo mogoče prebrati.
- **Pilula `#live-pill` v vrstici stanja**: zelena do 20 min od zadnje meritve (`_lastObsTime`), jantarna do 90 min (»Zamuda N min«), nato rdeča (»Meritev stara …«); osvežuje se na 30 s. Med nalaganjem in ob napaki je časovnik ne prepiše (`data-fresh="loading|error"`). Prej je vrstica ne glede na starost pisala »V živo«.
- Preizkus je bil v brskalniku z lažnim odgovorom workerja in Open-Meteo; **živega odgovora Open-Meteo za `past_hours` + `forecast_hours` ni bilo mogoče preveriti** (peskovnik), po deployu preveri klik na karto.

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

## Stran za podjetja (`/podjetja/`, 30.–31. 10. 2026)

Pristajalna stran za oglase (kmetije, turizem, gradbeništvo, občine) z obrazcem za povpraševanje. Generator `tools/generate_podjetja_page.py`, ročno pisana `podjetja/podjetja.css` in `podjetja.js`. **Podatke osvežuje `podjetja-page.yml`** (od 2. 11. 2026, glej spodaj).

- **Podatki na strani so posnetek na dan generiranja** (`load_data()`: zunanji `tempLow` iz `history.json`, zadnjih 365 dni, in napoved Open-Meteo, izdana dan prej, iz `forecast_verification.json`). Datumi obdobja so izpisani na strani. Ob osvežitvi: `python3 tools/generate_podjetja_page.py` in commit.
- **Samodejna osvežitev** (`podjetja-page.yml`, 2. 11. 2026): stran bere dva vira, ki ju pišeta različna workflowa (`update-history.yml`, `forecast-verify.yml`) v nezagotovljenem vrstnem redu (cron zamuja ure). Zato teče ob koncu **obeh** (`workflow_run`) in enkrat dnevno ob 06:50 UTC kot rezerva; brez spremembe vhodov ne commita. Prej je bil `parity` (`test_podjetja.py`: »committana stran je enaka izhodu generatorja«) rdeč vsak dan, ker je stran zaostajala za `history.json` (31. 10.–2. 11. trikrat zapored, vsakič ročna regeneracija). **Varovalka:** če se smer napake obrne (»napoved je bila previsoka« → »prenizka«), workflow NE commita in pade z napako, ker so naslovi na strani presoja, ki jo mora prebrati človek; takrat poženi generator ročno po pregledu besedila. Pred commitom teče `test_podjetja.py`. Notranjih meritev ne bere (velja pravilo z vrha dokumenta); `test_podjetja.py` preverja, da se številke na strani ujemajo z viri.
- **Besedilo o napovedi se sestavi iz izračunanih številk** (smer »previsoka/prenizka« sledi predznaku povprečne napake). Če se razmerje obrne, se obrne tudi besedilo; trditev v naslovih (»Napoved je za dolino. Vi imate polje.«) pa je presoja, ne meritev, in jo je treba po osvežitvi prebrati.
- **Cene**: stikalo `SHOW_PRICES`; ob `False` izgine vsak znesek, tudi iz JSON-LD. **`META_PIXEL_ID` je prazen**: Pixel se ne naloži, dokler ni vpisan. Google tag in Pixel se naložita šele po soglasju (`wx-cookie-consent`).
- **Obrazec** gre na `POST /api/povprasevanje` v `worker.js` (honeypot, čas oddaje ≥ 3 s, 5 oddaj/uro po IP, R2 `feedback/povprasevanja.json`, e-obvestilo prek Resend). `POV_*` seznami v workerju so podvojitev z generatorjem (preverja `test_podjetja.py`); `tools/test_podjetja_worker.mjs` poganja pravi worker.
- **CSS/JS imata `?v=<hash>`** (`ver()` v generatorju): Cloudflare in brskalnik hranita datoteke leto dni, brez pečata sprememba ni vidna.
- **Fotografije na strani so AI-ILUSTRACIJE, ne naša oprema in ne stranke** (6. 11. 2026, `primer-*.webp`: hero in 4 primeri; `postaja-detajl.webp`: shema z oznakami). Vsaka ima vidno oznako »Ilustracija«, pod primeri je opozorilo (`ILLUS_NOTE`), `test_podjetja.py` zahteva oboje. **Ne uporabljaj jih kot dokaz referenc ali specifikacij opreme** in ne dodajaj besedila o »naših strankah«. Prava fotografija `podjetja/img/postaja.jpg` ima prednost pri shemi (oznake so umerjene na `postaja-detajl.webp`, pri pravi sliki se skrijejo). PNG izvirniki (~11 MB) niso v repozitoriju.
- **Primer noči je izmišljen** in označen kot primer; ne spreminjaj ga v trditev o referenci. Izmišljenih ocen, števila strank in citatov na strani ni in jih ne dodajaj.
- **Prenova po UX/CRO pregledu (6. 11. 2026):** hero 55/45 s fotografijo + telefonom; **telefon se začne z VZORČNIMI vrednostmi (`SAMPLE`, razred `is-sample`, oznaka »Primer prikaza«)**, ob uspešnem branju IREICA1 JS preklopi na `is-live`, ob napaki ostanejo vzorčne in označene (nikoli prazna plošča, nikoli vzorec brez oznake). Drseči trak dejavnosti je statičen nabor. Cene: ločeno enkratno / mesečno / **skupaj v prvem letu** (`first_year()` = enkratno + 12 × mesečno, JS prišteje pribitek za mobilni internet); paket Pro ima oznako »Za podjetja, ki potrebujejo opozorila« (ne »najbolj prodajan«: ni podatka). Obrazec: obvezni so le podjetje, lokacija, dejavnost (brez vnaprejšnje izbire), kontakt + soglasje; št. postaj, spremljanje, WiFi in opombe so v zloženem »Dodatne informacije« (worker še vedno zahteva `postaj` in `wifi`, zato imajo privzeti vrednosti `1` in »Ne vem«). Na telefonu je spodnji CTA (`#sticky`, skrit v herou, ob obrazcu, med tipkanjem, ob meniju in piškotkih). Noč ima ilustrativen graf in primer obvestila (oboje označeno). Kalkulator ima opis meje in CTA. Zahvala našteje korake brez obljube časa.
- **Merjenje (GA4, samo po soglasju):** `hero_cta_click`, `cta_click` (parameter `location`), `industry_select`, `package_select`, `pricing_connection_change`, `lead_form_start`, `lead_form_step` (parameter `field`, brez vrednosti), `generate_lead`; obstoječi `use_calculator`, `select_package`, `select_connection` in `Lead` (Meta Pixel) ostajajo nespremenjeni, zato GTM sprožilci ne odpadejo (`calculator_interaction` iz pregleda = `use_calculator`).
- **Podstrani po dejavnostih (6. 11. 2026):** `/podjetja/kmetije/`, `/turizem/`, `/gradbenistvo/`, `/obcine/` (+ `/hmeljarji/`, `/komunala/`, `/zimska-sluzba/`; vsaka dejavnost z glavne strani ima svojo stran, vsaka je svoj iskalni cilj). **Vsebina je v `SEG_PAGES` v `tools/generate_podjetja_page.py`**, isti generator in isti skupni gradniki (`top_html`, `hero_html`, `packages_html`, `faq_html`, `form_html`, `bottom_html`, `schema_blocks`) kot glavna stran: nova dejavnost = vnos v `CASES` (z `page`) in v `SEG_PAGES`, nato generator, `CORE` v `seo_audit.py` (`--fix` za sitemap) in `llms.txt`. Podstran nosi samo trditve, ki jih že nosi glavna stran (paketi, deli postaje, skupni FAQ); pri vsakem področju je napisano, v katerem paketu je, in ob vsakem tveganju (dvigalo, beton, strele, toča, uradna opozorila) je pripomba, da odločitev in mejo določi stranka po navodilih. **Primerjava napovedi, kalkulator pozebe in noč na polju so samo na `/kmetije/`** (pozeba je tam bistvo; drugje bi bila ista vsebina podvojena). Obrazec dobi dejavnost in segment iz `PODJETJA_CFG.segment/dej` (JS), skupno vprašanje o WiFi in roku se bere iz `faq_list()` (zneski ob `SHOW_PRICES`). **Filipove odločitve (6. 11. 2026):** »višina vode« je **dodatni Ecowitt senzor po dogovoru** (paket Po meri; mesto in izvedbo določi ogled, tip senzorja ni naveden), je na `/turizem/` in med dodatnimi deli postaje; **požarne ogroženosti za občine NE ponujamo** (MeteoGasilec velja samo za Rečico), zato je ni na `/obcine/` in na kartici občine; pripomba na `/gradbenistvo/`, da postaja ni uradna meritev za projekt, ostane. `POV_SPREMLJATI` ima zdaj »višina vode« in »mraz in poledica«; možnost »požarna ogroženost« je ostala v obrazcu (splošen seznam), na podstraneh je ne ponujamo.
  - **Tri nove podstrani (6. 11. 2026): `/hmeljarji/`, `/komunala/`, `/zimska-sluzba/`** (segmenta `hmelj`, `komunala`, `zimska`; nove dejavnosti v obrazcu »Komunala in javne službe«, »Zimska služba in vzdrževanje cest«; hmeljarji spadajo pod »Kmetijstvo …«). **Ilustracije** (AI, Filip, 6. 11. 2026): `primer-hmelj`, `primer-komunala`, `primer-zimska` (1200 × 800 WebP); prompti v `docs/podjetja-ilustracije-prompti.md`. Dejavnost brez ilustracije (`img=None` v `CASES`) dobi kartico brez slike in v herou splošno ilustracijo postaje (`hero_img()`); gozdarstvo je prva, ki bi jo potrebovala. **Zimska služba: postaja meri zrak, rosišče in padavine v tekoči obliki, NE temperature cestišča in NE snega/snežne odeje**; to piše na strani in v FAQ (test `test_podjetja.py` zahteva obe izjavi). Dodatni senzor za temperaturo cestišča ni v ponudbi: ne dodajaj ga brez Filipove odločitve. **Komunala**: brez imena konkretnega podjetja (ni reference; test), pretoka in zapolnjenosti kanalov postaja ne meri. **Hmeljarji**: postaja ne svetuje škropljenja in ne zazna toče; povezava na `/agrometeo/` je označena kot modelska ocena. **Gozdarstvo je dogovorjeno kot naslednji korak** (najprej pogovor s Filipom, kaj ponuditi: veter/žled/nevihte, okna za sečnjo in spravilo, dodatni senzorji); požarne ogroženosti ne ponujamo, dokler ni narejena za druge lokacije.
- **Odprto za Filipa (pregled predlaga, podatkov ni):** garancija, območje postavitve, obseg vzdrževanja in strošek mobilne naročnine (FAQ še ne trdi nič), prave fotografije postaje in nadzorne plošče, reference. Ne izmišljaj jih.
- Pisave (Bricolage Grotesque, DM Sans) so gostovane lokalno v `podjetja/fonts/`; ne nalagaj jih od Googla.

## Poizvedba »vreme savinjska« (4. 11. 2026)

Cilj je rang za »vreme savinjska«, a **ločene strani nismo naredili**: `/vreme-zgornja-savinjska-dolina/` že obstaja in druga stran z isto namero bi se kanibalizirala (isti vzorec kot `/pojmi/`, glej zgoraj).
Stran je zato okrepljena: naslov »Vreme Savinjska: Zgornja Savinjska dolina, danes in 7 dni«, meritev v živo (`WX-STATIC`, atributa `data-loc`/`data-where` kot pri krajevnih straneh), napoved po urah in za 7 dni (`WX-FCH`/`WX-FC7`, Open-Meteo za postajne koordinate, **brez MTR stolpca**, drug naslov kot na `/vreme-recica-ob-savinji/`)
in razdelek »katera Savinjska je mišljena?«. **Pokrivamo samo zgornji del doline**; za Žalec, Celje, Velenje stran napoti na ARSO in ne trdi, da postaja velja tam. Pot strani je v `PATHS` v `prerender-current.yml`.
**Podatkov o poizvedbi ni**: izvoza GSC (`docs/gsc-2026-10*.md`) ne vsebujeta niti prikazov niti položaja za ta izraz; učinek preveri v GSC čez 2–3 tedne in šele nato odloči o nadaljnjih korakih (npr. povezave z naslovnice, članek).

## Igra 365-0 (`/365-0/`, 7. 11. 2026)

Ločen projekt (Vite + TypeScript, brez povezave z ostalim delom strani). **Izvorna koda je v `365-0-game/`** (svoj `CLAUDE.md`, `SPEC.md`, testi); `365-0/` je **generiran izhod gradnje**, ki ga zapiše `365-0-publish.yml` ob spremembi `365-0-game/**` na `main` -- ne urejaj ga ročno. Pages streže repozitorij kot datoteke, zato izvorna mapa ne more biti na istem URL-ju kot izhod. Obe mapi sta v `SKIP_DIRS` v `check_links.py` in `geo_audit.py`. Podatke (vreme 2016-2025) osveži `365-0-data.yml`.

- **Anonimno štetje iger** (8. 11. 2026): igra ob začetku in koncu igre pošlje `POST /365-0/stat` (`ev`, `mode`, `chase`, ob koncu `grade` in `rerolls`; `365-0-game/src/app/counts.ts`). Brez oznake igralca, brez IP v zapisu (IP je samo v KV števcu omejitve, 120/uro), strežnik hrani samo vsote za mesec v `COUNTER_KV` (`g365:YYYY-MM`). Vsote so **približne** (KV ni atomaren). Odjemalec pošilja **samo z `meteorec.si`** (`isLiveSite`), zato razvoj, e2e in predogledi ne onesnažijo števcev; v Nastavitvah ga igralec izklopi (`settings.counts`), zasebnost v igri to pove. Branje: `GET /365-0/stat?mesec=YYYY-MM` z `Bearer DELETE_SECRET` (isti zaklep po IP kot anketa). Namen je uravnoteženje (ali je tema pretežka, kje ljudje odnehajo: `start` proti `finish`, razporeditev ocen), ne sledenje. `G365_CHASES`/`G365_GRADES` v workerju sta namerna podvojitev `CHASE_IDS`/`GRADE_IDS`: preverja `tools/test_g365_stat.mjs` (v `parity.yml`, 3 mutacije). Nova tema ali ocena v igri = popravi tudi worker, sicer bo štetje zavrnjeno z 400.
- **Dnevna uganka »Kje je to bilo?«** (8. 11. 2026, `#/mystery`, `365-0-game/src/engine/mystery.ts`, `src/ui/screens/mystery.ts`): pravi dan vremena (najvišja/najnižja temperatura, nebo, veter, dolžina dneva), znan mesec, tri mesta; eno je pravo. Prvi namig je zastonj, vsak naslednji (prostovoljno ali po napačnem ugibanju) stane točko: 4 točke z enim namigom do 1 s štirimi, 0 po dveh napačnih. **Uganke so zgrajene vnaprej**: `scripts/lib/mystery.ts` iz istih surovih ERA5 odgovorov kot `world.v1.json` sestavi `public/data/mystery.v1.json` (400 dni od `MYSTERY_FROM`, ~88 kB, 17 kB gzip; piše ga `365-0-data.yml` skupaj z `world.v1.json`, **peskovnik surovih podatkov nima**). Uganka za datum je odvisna samo od datuma in podatkov (`makeRng('mystery', datum, poskus)`), zato daljša datoteka že objavljenih ugank ne spremeni; za datum zunaj datoteke se zaporedje ponovi (nikoli ne zmanjka). **Pravično**: pravo mesto se mora z dnevom ujemati (`ANSWER_MAX_MISFIT` 1,5 SD), napačni dve se morata jasno razlikovati (`DECOY_TIERS`: najprej ≥ 2,5 SD in ≥ 8 °C razlike od mesečnega povprečja, nato postopno blažje) in sta iz druge države kot pravo; če nobena stopnja ne dá dveh, generator pade (ne izmisli si uganke). Dolžina dneva se izračuna iz zemljepisne širine (`dayLengthMinutes`, deklinacija sonca, na nekaj minut natančno), ne iz podatkov. Razlaga na koncu kaže p10-p90 najvišje/najnižje temperature in delež deževnih dni za vsa tri mesta (`typ`). **Vreme je ERA5 za celico ~25 km, ne postaja**; igra to pove. Rezultat dneva se shrani sproti (`Stored.mystery[datum]`, tudi nedokončan, da osvežitev ne omogoči ponovnega ugibanja); končana uganka ohrani serijo dni (`completeDaily`). Anonimno štetje: `mode:"mystery"` (`start`/`finish`, `points` 0-4; worker, `tools/test_g365_stat.mjs`). Lahka različica (znan mesec); težja (brez meseca, samo s podatki in dolžino dneva) še ni narejena.
- **Vizualni sloj igre** (8. 11. 2026; vse ravno, brez gradientov in senc, po SPEC 6): (1) **trakovi na kartici mesta**: deset tankih trakov, eden za vsako shranjeno leto, razdeljen po tipih dni, urejenih zmaga, neodločeno, poraz za izbrano temo (`src/engine/strip.ts`, `year-strip` v `cityCard.ts`); uporabljajo razrede `day-*`, torej tudi vzorce za barvno slepoto. Trak je `aria-hidden`: isto pove besedilo o tveganju. (2) **Poudarna barva po temi**: `data-chase` na `<html>` (`App.render`, izbirnik na Home) nastavi `--accent`/`--on-accent` na barvo dneva, na katerem tema zmaga (`tokens.css`, konec datoteke); uganka vedno ostane zlata. Nova tema = nov `--on-day-*` in par v `PAIRS` v `scripts/lib/tokens.ts` (`npm run contrast`). (3) **Uganka z risanimi namigi** (`components/clueViz.ts`: razpon temperature, polnila za oblačnost/dež/sneg/veter, 24-urni krog z dnevom) in **pikčast zemljevid sveta ob koncu** (`canvas/worldmap.ts`, `engine/worldmap.ts`, `src/data/worldmask.json`: maska kopnega na mreži 3°, 120 × 54 celic, 6,7 kB). Masko je enkrat zgradil `scripts/world-mask/build.mjs` iz Natural Earth 110m (javna domena, prek paketa `world-atlas`; paketi niso odvisnosti igre), zapis je commitan. (4) **Koledar zadnjih 12 tednov v Statistiki** (`calendar()` v `progress-stats.ts`): dan je zapolnjen, če je končana dnevna igra katere koli teme ali uganka, zlat za oboje.
- **Statistika** (`#/stats`, `src/app/progress-stats.ts`) je izračunana iz shranjenega napredka v brskalniku (`daily`, `bestEndless`, `runs`), nič ne gre na strežnik.

## Prenova strani z organskim prometom po GSC + GA4 (14. 11. 2026)

Izvozi (Search Console 6 mesecev, Looker Studio strani × poizvedbe, GA4) so v `docs/gsc-ga4-2026-11-14.md` (analiza), `docs/seo-strani-za-prenovo-2026-11-14.md` (seznam strani po skupinah A–G) in `docs/gsc-strani-x-poizvedbe-2026-11-14.csv`. **Ugotovitve, ki veljajo naprej:**
- ~80 % klikov je znamka (»meteorec«); brez nje ~1,1 % CTR. Poizvedbe »vreme X« imajo tudi na poz. 6–9 CTR 0,1–0,3 %: pričakuj desetine klikov, ne stotine. `/baza-vrst/strupene/` (CTR 5,6 %) je najmočnejša stran: **ne spreminjaj je** (v `build_baza_vrst_pages()` je izvzeta).
- **Kanibalizacija**: dve strani z istim namenom si delita položaj (naslovnica proti `/vreme-recica-ob-savinji/`, `/zima/meja-snezenja/` proti `/zima/snezna-karta/`, `/biovreme/` proti `/slovar/biovreme/`). Naslovnica ima naslov »Meteorec: lastna vremenska postaja IREICA1, vreme v živo« (poskus; merilo je GSC okoli 12. 12. 2026: če se naslovnica ne umakne ali padejo znamčni kliki, vrni staro obliko »Vreme Rečica ob Savinji v živo — postaja IREICA1«). Nova stran z istim namenom kot obstoječa = najprej razmejitev, ne nova stran.
- **Vsi bloki »Na kratko« so izračunani** (nič vtipkanega) in imajo test: krajevne strani (`monthly_climate()`, `town_climate_blocks()`, `recent_days_block()`, `day_normal()` v `generate_seo_pages.py`; `test_town_pages.py`), `/zima/meja-snezenja/` (`snow_line_kratko()`; `test_winter_scenario.py`), baza vrst (`baza_kratko()` v `generate_gobe_page.py`; `test_baza_kratko.py`), `/podatki/` (z DOI), slovar (`related_terms_html()`, naslovi »Kaj je X?«; `test_pojmi.py`).
- **Krajevne strani**: Rečica ima »Na kratko«, graf zadnjih 14 izmerjenih dni proti običajnemu za ta čas (±7 dni, prejšnja leta, samo meritve) in grafa po mesecih; šest krajev ima »Na kratko« in grafa po mesecih (temperatura z višinskim popravkom, padavine so izmerjene v Rečici in so tako označene); Menina in trije kampi imajo živo meritev (`data-loc`, injektor jih najde sam). **Logarska dolina ima napoved (Open-Meteo za koordinate doline), meritve NI** (postaja je ~30 km stran); Logarska mora biti v `git add` v `generate-seo-pages.yml`, v `PATHS` v `prerender-current.yml` in v `TOWNS` v `inject_forecast.py`.
- **Ne commitaj lokalno generiranih strani z vbrizganimi bloki** (krajevne strani, `/zima/*`): generator jih prepiše z rezervnim besedilom, urni injektorji jih šele nato napolnijo. Commitaj samo generator, strani zgradi delovni tok (po mergu ga poženi ročno). Po `generate-seo-pages.yml` krajevne strani nekaj časa nimajo tabel napovedi, dokler jih `prerender-current.yml` ne napolni.
- **`indexnow-bot.yml`** (nov): po uspešnem teku »Generate SEO pages«, »Zima«, »Gobarska napoved« in »Biovreme« javi iskalnikom HTML strani, spremenjene v zadnjih 6 urah (največ 300; brez `/i/`, `/pojmi/`, skritih strani). `indexnow.yml` pokrije samo korenske `*.html`, ker imajo commiti botov `[skip ci]`. Iz peskovnika IndexNow ni dosegljiv (proxy 403).
- **Znana težava (14. 11. 2026)**: `zima-forecast.yml` je padel v koraku igre Črnivec (`test_crnivec_igra.mjs`: »današnji nivo je prevozen — jarki 3«), test pa teče PRED commitom, zato se je zaradi igre ustavil commit vseh zimskih strani. **Popravljeno 14. 11. 2026 (vzrok je bil robot v testu, ne igra):** robot je zaviranje načrtoval z oprijemom zaplate pod seboj (suho, μ 1,0), čeprav je zaviral šele na ledu pred prvo serpentino (μ 0,17), in je vanjo pripeljal z 8 m/s namesto 4,4 m/s. Zdaj je za zaviranje merodajen najslabši oprijem na poti do ovinka. Preverjeno na današnjem nivoju (60 % ledu po vsej cesti) in 240 razporedih zaplat (delež ledu 0,3–1,0, 60 datumov): 0 padcev. Po mergu ročno poženi `zima-forecast.yml`, da zimske strani dobijo nove naslove in bloke »Na kratko«.
- **Ni narejeno**: skupini D in E iz seznama (orodne strani, »vreme za …«) čakata na podatke o povpraševanju (GSC čez nekaj tednov ali Ahrefs); krajevne strani po vzoru Vodostaja z živo strugo (graf izmerjenih 24 ur) niso narejene; vodostaj po prenovi (13. 11.) izmeri GSC okoli 12. 12.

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

## TV prikaz (`/tv/`, 3. 12. 2026)

Ena nepomična stran za televizor (16:9, ročno pisan `tv/index.html`, brez generatorja in workflowa). **noindex, ni v `CORE`, sitemapu in `llms.txt` in ni povezana od nikoder** (isti vzorec kot `/anketa-rezultati/`); naslov je `meteorec.si/tv/`.

- **Prikaz:** ura in datum (**ljubljanski pas prek `Intl`, ne pas TV-ja**), temperatura in stanje, osem ploščic (občutek, vlaga, veter, tlak z 3-urnim trendom, dež danes, rosišče, UV, sonce), animiran radar (Leaflet z istimi SRI kot `/meteogasilec/karta/`, kompozit workerja, zadnja ura), napoved 24 ur (12 stolpcev po 2 h), 7 dni (Open-Meteo + vrstica MTR) in pas opozoril ARSO, ki se pokaže samo ob aktivnih.
- **Viri so iste končne točke kot naslovnica** (`/`, `/hourly`, `/napoved-om`, `/arso-warning`, `/radar-composite*`) in `napoved-modela-live.json`; nič novega v workerju. Intervali: meritev 5 min, ostalo 10–30 min (pravilo mej iz razdelka o Cloudflare); ob napaki ponovni poskus z zamikom do rednega intervala. **Notranjih meritev ne bere** (`test_privacy.py` zelen). MTR dan se izbere po **datumu**, ne po `lead`; vira se ne zlivata (MTR je ločena vrstica na kartici dne).
- **Poštenost ob izpadu:** stara vrednost ostane (nikoli prazen zaslon); značka »V živo« sledi starosti meritve (20/90 min); če vira opozoril ni mogoče prebrati, noga pove »ni podatka« in **nikoli »ni aktivnih«**; radar ob napaki pove, da ni dosegljiv. Stanje: padavine, ki jih meri postaja, imajo prednost (sneg/dež s snegom po temperaturi, kot na naslovnici); če model napoveduje padavine, postaja pa ne meri nobenih, prikaz pove »Oblačno« in ne trdi dežja. Navedba ARSO (vir + čas izdaje) je ob vsakem opozorilu (15. člen ZDMHS).
- **Delovanje na TV:** `wakeLock`, tipka F ali dvojni klik = celozaslonski način, vsebina se na 3 minute premakne za 0,25 rem (zaščita OLED pred vžigom), ponovno nalaganje na ~6 h (nova različica strani). Mere so v rem (`html{font-size:min(100vw/120,100vh/67.5)}`: 1920 × 1080 = 16 px), vrstice imajo `min-height`; **nov blok mora v proračun višine 1080 px** (opozorila + glava + noga + 3 vrstice), sicer se vrstice odrežejo.
- **Preizkus:** Playwright z lažnimi odgovori workerja (1920 × 1080, 1366 × 768, 1920 × 1200; z opozorili in brez, vse odpove, stara meritev, sneženje, TV v tujem časovnem pasu): brez prelivov in napak v konzoli. **Živi odgovori workerja niso bili preizkušeni** (peskovnik): po objavi odpri `/tv/` na pravem TV-ju in preveri radar, ploščice in opozorila.
- **Viri podatkov in starejši televizorji (3. 12. 2026):** na prvem pravem televizorju je ostal napis »Nalaganje«, nato »Ni povezave z virom (omrežje)«: stran in zemljevid sta se nalagala, `workers.dev` pa ne (filter DNS ali star nabor korenskih certifikatov; vzroka iz daljave nismo ločili). Zato: (1) **`tv/tv.js` je ES5** (XHR + Promise, brez async/await, puščic, const/let, `Intl.hourCycle`, `AbortController`; ljubljanski čas po pravilih EU računa skripta sama, velikost `rem` nastavi skripta): ne dodajaj novejše sintakse; (2) podatki gredo **najprej prek `meteorec.si/tv-api/*`** (route v `wrangler.toml`, `TV_API_PATHS` v `worker.js`: izrecen seznam končnih točk, samo GET/HEAD, vse ostalo 404), nato pade skripta na `workers.dev` (`BASES`, `api()`, `base()`); nova končna točka na strani /tv/ = vnos v `TV_API_PATHS`; (3) značka na zaslonu pove vzrok izpada (»Ni povezave z virom (omrežje / časovna omejitev / HTTP …)«, »Napaka: … (tv.js:vrstica)«, »Skripta se ni zagnala«). **Vzrok izpada na Philips televizorju (3. 12. 2026): stran se je odprla po `http://meteorec.si/tv/` (domena ne preusmeri na https), `isAllowedOrigin()` pa je izvor `http://meteorec.si` zavračal s 403** (tudi same-origin prek Referer); zato sta `http://meteorec.si` in `http://www.meteorec.si` v `ALLOWED_ORIGINS` (podatki so javni). Route rabi pravico Cloudflare žetona **Zone → Workers Routes: Edit** za cono meteorec.si; brez nje `deploy-worker.yml` pade pri objavi in prejšnji worker teče naprej. Test: `tools/test_tv_api.mjs` (v `parity.yml`).
- **Ni narejeno:** luna, kakovost zraka, kamere, svetla tema, nastavitve prek `?` v naslovu (npr. kraj ali brez radarja).
- **Štiri variante podobe (3. 12. 2026, vedno temna tema; Filip izbere eno):** `/tv/aurora/` (steklene kartice čez barvne lise, dve koloni), `/tv/tipo/` (črna podlaga, brez kartic, velika tipografija, jantarni poudarek), `/tv/radar/` (zemljevid je ozadje celega zaslona, plošče ob robovih; `data-zoomw`, `data-shift`) in `/tv/merilniki/` (instrumentna plošča, JetBrains Mono, obročni kazalniki). Izvirna podoba `/tv/` ostane. **Logika je ena sama** (`tv/tv.js`, skupni slog `tv/tv-base.css`); varianta je samo HTML + CSS. **Pogodba ID-jev:** `stage, live, clock, date, warn, temp, obs-t, cond-i/t/s, tmin, tmax, tmin-t, tmax-t, v-/s-` (`feel, hum, wind, pres, rain, dew, uv, sun`), `arrow, map, rmsg, rt, rb, rsc, rtk, hchart, days, foot-r`; manjkajoči id tv.js tiho prezre (odklopljen element), zato lahko varianta kaj izpusti. `tv.js` poleg tega na `<html>` nastavi `--f-hum/wind/pres/uv/rain/temp` (deleži 0–1 za merilnike; lestvice 0–100 %, 0–50 km/h, 980–1040 hPa, 0–11, 0–30 mm po korenu, −15…35 °C), `--dir`, `--tcol`, `--uvcol`; obročni kazalniki so samo prikaz lege vrednosti, številka je podatek. `body[data-cols]` = število stolpcev ur. **Pravila iz izvirne strani veljajo za vse variante** (poštenost ob izpadu, MTR po datumu in ločeno, navedba ARSO, brez notranjih meritev, rem proračun 1080 px: preveri z opozorili in brez, 1920 × 1080, 1366 × 768, 1920 × 1200). Nova varianta = nova mapa `tv/<ime>/index.html`, ne kopija skripte. Preizkus: Playwright z lažnimi odgovori (enako kot za izvirnik); `top` v Merilnikih kaže 4 px preseganja črte besedila (pisava JetBrains Mono), na sliki nič ni odrezano.

## Vremenska kamera (`cam-worker/`, `cam/`, 11. 12. 2026)

Star Android telefon (Termux + Termux:API) vsakih 5 min posname sliko in jo pošlje workerju `cam-upload` (**ločen worker in ločen bucket R2 `meteorec-cam`**, ne `worker.js`). Namestitev, deploy in odpravljanje težav: `cam-worker/README.md`.

- **Worker** (`cam-worker/worker.js`, `wrangler.toml`; deploy ročno `npx wrangler deploy` iz mape, workflowa ni): `POST /upload` (glava `X-Cam-Token` == secret `CAM_TOKEN`, telo `image/jpeg` do 2 MB), `GET /latest.jpg` (max-age 60, ETag, 304), `GET /latest.json` (`updated`, `size`, `age_s`).
  **Brez secreta je nalaganje zaprto (503)**; žeton se primerja v konstantnem času in pred branjem telesa; telo se bere z mejo tudi brez `Content-Length`; sprejme samo JPEG (tip in začetni bajti). Arhiv `archive/YYYY/MM/DD/HHMM.jpg` po ljubljanskem času, brisanje po 30 dneh je **lifecycle pravilo bucketa** (`wrangler r2 bucket lifecycle add`), ne koda. CORS samo za `ALLOWED_ORIGINS` (`https://meteorec.si`; **`http://meteorec.si` ni dovoljen**: kdor stran odpre po http, vidi »Kamera trenutno ni na voljo«, glej opombo o `/tv/` zgoraj, da domena http ne preusmeri vedno).
- **Telefon ne sme poslati surove slike**: 12 Mpx posnetek je nad 2 MB (preizkus: 3 MB -> 413). `cam.sh` jo zmanjša (1600 px, kakovost 80), zasuka po EXIF in **izbriše EXIF (GPS lokacija v javni sliki)**; brez ImageMagicka pošlje izvirnik, a ga zavrne, če je nad mejo, in to zapiše v dnevnik. Nočni premor (22–5) je privzeto 20-min korak, ne izklop: stran pokaže »Kamera trenutno ni na voljo«, ko je slika starejša od 30 min, torej bi izklop pomenil vsako noč to sporočilo. **Termux nima paketa `tzdata`** (`pkg install tzdata` pade z »Unable to locate package« in zaradi tega se ne namesti nič), zato `local_hour()` v `cam.sh` ob manjkajočem pasu uro izračuna iz UTC po pravilih EU (samo za Europe/Ljubljana; preizkušeno proti `zoneinfo`, 2860 točk, 0 napak; `CAM_NOW_UTC` je samo za preizkus).
- **`cam/cam.js` + `cam.css`**: komponenta `[data-wxcam]` (okvir z `--wxcam-ar`, privzeto 4/3: brez CLS). Starost se šteje po uri STREŽNIKA (`age_s`), ne po telefonu obiskovalca; zastarela (> 30 min) ali nedosegljiva = »Kamera trenutno ni na voljo« in slike se ne prenese; anketira na 5 min samo ko je kartica blizu zaslona in zavihek viden (skrit element v preprostem pogledu ne naredi nobene zahteve); naslov slike nosi `?t=<čas posnetka>`. `DEFAULT_BASE` v `cam.js` in `CAM_URL` v `cam.sh` sta namerna podvojitev naslova workerja (poddomena računa je izpeljana iz glavnega workerja in ni bila preverjena z deployem).
- **Smer:** kamera je obrnjena proti **jugozahodu (JZ)** (Filip, 13. 12. 2026); piše kot žig »Pogled proti JZ« levo zgoraj na sliki (`.wxcam-frame::after` v `cam.css`; v glavi kartice bi na telefonu prelomil vrstico) in v privzetem alt besedilu slike (`DEFAULT_ALT` v `cam.js`). Če telefon premakneš, popravi oboje.
- **Logotip in temperatura na sliki** (13. 12. 2026, Filip): prekrivna sloja v brskalniku (`.wxcam-brand` spodaj levo, `.wxcam-temp` zgoraj desno; slika v R2 se ne spremeni). Temperatura je **zunanja meritev IREICA1**, ki jo `app.js` v `applyObs()` objavi kot `window.__wxObs = {temp, t}` in dogodek `wx:obs` (`t` = čas meritve postaje); `cam.js` jo prikaže samo, če je mlajša od 30 min (`TEMP_MAX_AGE_MS`), sicer je ni (nikoli stara ali izmišljena vrednost). Samo ko je vidna živa slika; med časovnim zdrsom ju ni (posnetek ima lasten napis). Pogodbo `app.js` ↔ `cam.js` preverja `test_cam_night.py`. Po spremembi `app.js` minificirano različico naredi `minify-assets.yml` (po mergu); dokler je ni, temperature na sliki ni. **Ni narejeno:** logotip/temperatura vžgana v sliko (živo ali časovni zdrs).
- **Stanje:** kartica »Kamera v Rečici« je na naslovnici (12. 12. 2026) **v hero kartici, tik nad »Pokaži vse meritve«** (`.hb-cam` v `.hero-b`, mrežno področje `cam` med `day`/`met` in `more`, na ≥ 760 px razmerje 21/9; Filipova izbira); v preprostem pogledu je skrita (`display:none`, brez zahtev). Po spremembi mesta ali sloga: `npm run minify && node tools/critical_css.mjs`. **Ponoči je kartica skrita** (12. 12. 2026, Filip: nočne slike so črne): `cam.js` izračuna višino sonca za postajo (isti NOAA/Meeus kot `tools/sonce_horizont.py`, `sunAltitudeDeg()`), ko je pod mejo, nastavi `data-wxcam-night`, CSS jo skrije in **ne naredi nobene zahteve**; preverja vsako minuto, ob zori se pokaže in prične anketirati. **Meja je asimetrična** (Filip, 12. 12. 2026: »do 17:30 kaži sliko«): zjutraj (sonce se dviga) `DAWN_ALT_DEG` = −3°, ker so slike pred zoro črne, zvečer (zahaja) `DUSK_ALT_DEG` = −12° (konec nautičnega mraka; 12. 12. ob 17:28, poleti ob ~22:30), ker kamera z avtomatsko osvetlitvijo mrak še dobro posname; smer pove višina sonca čez 5 min. Meja je višina sonca, ne ura, ker se čas mraka čez leto spreminja. `data-night-alt` na elementu določi eno mejo za oba konca, `data-always` skrivanje izklopi. Ko je skrita, `style.css` (`:has(.hb-cam[data-wxcam-night])`) odstrani tudi mrežno vrstico `cam`, sicer ostane dodaten razmik. Telefon ponoči pošilja le na 20 min (`cam.sh`), zato stran čez dan kaže sliko, ponoči je ni. Test: `tools/test_cam_night.py` (JS proti Pythonu, v `parity.yml`), `test_cam_ui.mjs` (ura je lažna), mutacije `kamera: … [12.12.]`.
  **Temne slike in varuh (12. 12. 2026):** `cam.sh` po posnetku izmeri povprečno svetlost (ImageMagick, `DARK_MIN` = 12 od 255, `DARK_RETRIES` = 2, ponovni poskus zavrže prvi kader). Temne slike **ne pošlje** (stran bi pokazala črn kvadrat; ostane zadnja svetla slika, po 30 min »ni na voljo«); namesto nje gre `POST /upload` z glavo `X-Cam-Dark: <svetlost>` in brez telesa: worker slike ne shrani (ne `latest.jpg`, ne arhiv, zato temnih kadrov tudi v časovnem zdrsu ne bo), zapiše samo `seen.json`, `latest.json` pa nosi `seen`/`seen_age_s` (zadnji stik telefona) in `dark`. **Brez ImageMagicka se temne slike ne zaznajo** (gre ven kot prej). **Po objavi je treba worker `cam-upload` znova objaviti (`npx wrangler deploy`) in na telefonu posodobiti `cam.sh`**; stari worker glavo `X-Cam-Dark` zavrne (415). Varuh: `camera_health()` v `tools/check_freshness.py` (`freshness-watch.yml`) javi (1) telefon, ki ne javi ničesar > 3 h (`seen_age_s`), in (2) nobene svetle slike > 30 h (`age_s`); noč in zakrita leča zato ne sprožita napačnega alarma za »telefon«. Test: `tools/test_cam_sh.py` (lažna kamera in curl, ImageMagick, v `parity.yml`), `test_cam_worker.mjs`, `test_freshness.py`, 10 mutacij `kamera: telefon/varuh/temen signal`. `cam/cam.css` in `cam.js` sta v `ASSETS` v `update_asset_versions.py` (`?v=` pečat). Odstavek o kameri je v `zasebnost.html` (slika javna, arhiv 30 dni). Preizkus z lažnim workerjem je treba delati s `serviceWorkers:'block'`: `sw.js` strani sicer vzame zahteve mimo `page.route`. Kamera ne sme gledati v notranjost hiše ali na sosedovo dvorišče.
- **Testi:** `tools/test_cam_worker.mjs` (pravi `cam-worker/worker.js`, lažen R2; v `parity.yml`, 12 mutacij `kamera: …`), `tools/test_cam_ui.mjs` (ročno, Playwright, lažen worker in ura). Preizkušeno tudi z lokalnim emulatorjem R2 (`wrangler dev`) in `cam.sh` z lažnim `termux-camera-photo`.
  **Ni preizkušeno:** pravi Cloudflare R2 in lifecycle pravilo, pravi Termux na telefonu (kamera iz ozadja z ugasnjenim zaslonom, `termux-camera-photo` na konkretnem modelu, Termux:Boot). Po deployu in prvi namestitvi preveri `~/cam.log` (»OK … kB«), `GET /latest.json` in da `archive/` dobiva datoteke.
- **Časovni zdrs (13. 12. 2026):** `tools/build_cam_timelapse.py` + `.github/workflows/cam-timelapse.yml` (dnevno 02:20 UTC, poskusi zadnje tri zaključene dneve, nič se ne commita) iz arhiva R2 sestavi `timelapse/YYYY-MM-DD.mp4` (Pillow doda uro in datum, ffmpeg H.264 `yuv420p` `faststart`, temne slike < 12/255 zavrže, dan z < 12 svetlimi slikami se preskoči) in ga naloži nazaj. **Worker dobi tri admin poti z LOČENIM žetonom `CAM_ADMIN_TOKEN`** (`/admin/day`, `/admin/archive`, `PUT /admin/timelapse`; brez secreta 503; žeton telefona `CAM_TOKEN` jih NE odpre in admin žeton ne odpre `/upload`: kdor ukrade telefon, ne more brati arhiva) ter javni `/timelapse.json` in `/timelapse/DATUM.mp4` z Range (206/416; brez Range iOS ne predvaja). `/admin/archive` sprejme samo ključe `archive/LLLL/MM/DD/HHMM.jpg`. **Nastavitev je ročna:** `wrangler secret put CAM_ADMIN_TOKEN` + `wrangler deploy`, GitHub secret `CAM_ADMIN_TOKEN`, `wrangler r2 bucket lifecycle add meteorec-cam timelapse-30d timelapse/ --expire-days 30`, prvi zagon ročno (`workflow_dispatch`); brez secreta na GitHubu tek pade (rdeč, namerno). Kartica (`cam/cam.js`): ko je v vidnem polju, enkrat prebere `/timelapse.json` (največ na 6 h, ob napaki na 10 min), gumb »Časovni zdrs« je prekrit znotraj okvirja (brez CLS), `<video>` se ustvari šele po kliku (muted, loop, `object-fit: contain`: okvir ostane 21/9 oz. 4/3, stran se ne premakne), naslov videa se sestavi iz datuma (polje `url` se ne uporablja), ponoči se video zapre, v skritem zavihku ustavi, ob `prefers-reduced-motion` se ne zažene sam. Varuh (`camera_health()`): vrstica »Kamera: časovni zdrs« samo, ko je vsaj en dan v seznamu; alarm, če od konca najnovejšega dneva mine > 72 h. Testi: `test_cam_worker.mjs` (admin, Range), `test_cam_timelapse.py` (pravi ffmpeg in Pillow, lokalni HTTP strežnik; v `parity.yml` z namestitvijo ffmpeg, v CI brez njega pade), `test_cam_ui.mjs` (pravi H.264 v Chromiumu), `test_freshness.py`; 42 mutacij `[13.12.]`. **Ni preizkušeno v živo:** pravi R2 (`list`, `get` z `range`), tek v GitHub Actions, ffmpeg na runnerju. Ob preskoku lažne ure v UI testu uporabljaj `fastForward`, ne `runFor` (pri `runFor` se v isti seriji sproži tudi 10-s rok prenosa in prekine zahtevek).
- **Ni narejeno:** pot na lastni domeni (kot `meteorec.si/tv-api/*`), če `workers.dev` na kakšnem omrežju ni dosegljiv; FB/IG objava slik ali posnetkov (nova vrsta vsebine: po pregledu); prenos posnetka za deljenje (gumb »Prenesi«).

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

## Sneg v dolini in na višinah (`/blog/sneg-dolina-in-gore-petek-sobota-1112.html`, 12. 11. 2026)

Ročni članek, nadaljevanje članka z 9. 11. (ansambli). `tools/generate_sneg_gore_post.py` bere posnetek `data/sneg-gore-1112.json` (`--fetch`: urna napoved Open-Meteo za Rečico **prek workerja `/napoved-om`**, ker je neposredni dostop do Open-Meteo iz peskovnika dnevno omejen, poleg `napoved-modela.json`, `napoved-snega.json` in izvlečka `winter-data.json`). **Ansamblov ni osvežil** in tako piše: je en izračun, ne verjetnost; odstotkov z 9. 11. ne obnavlja.

- Temperatura na višini je standardni gradient iz Rečice (0,65 °C/100 m), sneg po istem pragu kot članek z 9. 11. (0,5–2,5 °C); **ob koncu padavin je količina snega na višinah zelo občutljiva** (Golte 2 cm osnovno, 14 cm pri 2 °C hladnejšem zraku), zato sta v grafu oba scenarija. Raduha je samo opisana (model brez orografije).
- Assert-i zahtevajo, da je v dolini in na Črnivcu sneg 0 ter da dež preneha pred ohladitvijo; če se napoved obrne, generator pade -- članek je treba prenoviti. Posnetek mora biti današnji. Lektura (`lektura.yml`) je izklopljena; na FB/IG ne gre samodejno.

## Polarni vrtinec novembra (`/blog/polarni-vrtinec-se-je-ustavil-novembra-1110.html`, 10. 11. 2026)

Ročni članek ob članku Scientific American (4. 11. 2026) o rekordno zgodnji motnji polarnega vrtinca. Ni v nobenem workflowu.

- `tools/generate_polarni_vrtinec_post.py` bere `data/stratosfera.json`, `data/stratosfera-klima.json`, `data/polarni-vrtinec-1110.json` in `history.json` (samo zunanja `tempAvg`/`tempLow`, brez ERA5). **Posnetek na dan objave**: assert-i zahtevajo analizo do 8. 11. in napoved GFS z dne 9. 11.; ker `atmos-forecast.yml` `stratosfera.json` prepiše vsak dan, generator po 10. 11. pade. Za popravek besedila uredi committan HTML ali vrni `data/stratosfera.json` iz commita članka; assertov ne zaobidi. Ponovni zagon: `--force` (brez `--wire`, vnos v `blog.json` že obstaja).
- `tools/build_polarni_vrtinec_data.py` (enkratno, omrežje + `pip install eccodes`): datumi obratov vetra v našem arhivu GFS in zemljevida 10 hPa (`img/blog/<slug>/vrtinec-pred|po.webp`; azimutna projekcija, 15° V navzdol, obala iz kopenske maske GFS). **Datumi obratov so naš izračun iz trenutnih analiz ob 00 UTC, ne uradni seznam** (reanalize, dnevna povprečja); članek to pove in ne trdi, da je »velik SSW« potrjen (–0,5 m/s 6. 11., Met Office: šibek in kratek obrat). Viri se o letnici dosedanjega rekorda (28. 11.) razhajajo (1958/1968/1969/2025); članek jih navede, ne izbere.
- **Lastna analiza je majhen vzorec in tako piše**: 7 obratov od 2019, odstopanje `tempAvg` od povprečja postaje v dneh 14–42; 6 toplejših, hladnejši samo po 28. 11. 2025. Ni napoved in ni vzrok.
- Video `polarni-vrtinec-airs-2019.mp4` je animacija NASA/JPL-Caltech AIRS (januar 2019, javna last, navedba vira ob videu); kaže dogodek 2019, ne letošnjega.
- **Interaktivni grafi v članku** (prvi tak članek): statičen SVG iz Pythona v dveh širinah (360/680, preklop s CSS), JS doda križ, oblaček, preklop veter/temperatura, skrivanje prejšnjih zim in drsnik za primerjavo zemljevidov; brez JS ostanejo grafi in oba zemljevida vidni. Barvi `#3987e5`/`#d95926` sta preverjeni z `validate_palette.js` (temna podlaga). **Atributi v SVG morajo biti v narekovajih** (`stroke-opacity=.55/>` je v HTML požrl preostanek grafa).
- Lektura prek workflowa ni opravljena (besedilo: `docs/lektura-polarni-vrtinec.txt`); na FB/IG ne gre samodejno (`social-repost.yml` po pregledu). Po mergu: IndexNow.

## Mega El Niño (`/blog/mega-el-nino-10-c-je-konica-rekordi-so-resnicni-1124.html`, 24. 11. 2026)

Ročni članek ob novici New York Posta o »mega El Niñu« (Ryan Maue: »+10 °C« ob Galápagosu). Ni v nobenem workflowu.

- `tools/generate_mega_el_nino_post.py` bere `data/el-nino-mega-1124.json` (**posnetek zunanjih podatkov**: nizi ONI/RONI za pet dogodkov iz datotek NOAA CPC, verjetnosti jakosti CPC, tedenske vrednosti Niño regij, tedenski BoM, projekcije Carbon Brief) in `history.json` (samo zunanja `tempAvg`, dec–feb po zimah). Zemljevid kopnega je maska iz igre 365-0 (`365-0-game/src/data/worldmask.json`, Natural Earth). Trditve varujejo assert-i (npr. ONI za avg–okt 2026 je najvišji za sezono, RONI pa pod 1997): če se podatki osvežijo in trditev ne drži več, generator pade, besedilo je treba prenoviti. Ponovni zagon: `--force` (brez `--wire`, vnos v `blog.json` že obstaja).
- **Bistvo članka je razlika med ravnili**: tradicionalni indeks proti relativnemu (RONI, od njega NOAA preverja »zgodovinski« dogodek, ≥ +2,5 °C), tedensko proti mesečnemu proti 3-mesečnemu, regija Niño 3.4 proti lokalni konici. ONI za avg–okt je rekorden (+2,46), RONI (+1,97) pa je bil leta 1997 višji (+2,07); to piše v članku in je v assert-ih. Ne trdi »rekord« brez povedi, kateri indeks.
- **Neodkrito, tako piše v članku:** zemljevida ECMWF, ki ga je objavil Maue, nisem videl (številka je po medijih); **tradicionalne tedenske vrednosti Niño regij in starejši tedni so po sledilnikih (FloodRadar, ElNinoLive, El Niño Observatory), ki berejo datoteke NOAA**; samo relativne vrednosti zadnjega tedna so potrjene v predstavitvi CPC z 23. 11. (NOAA iz razvojnega okolja ni dosegljiv neposredno; datoteki ONI/RONI sem prebral prek `mcp__Exa__web_fetch_exa`). Zemljevid posledic (`REGIONS`) je shematski (grobi pravokotniki po napovedih WMO, Copernicus, FEWS NET), ne karta padavin.
- Grafi so strežniški SVG/HTML z JS za oblačke, preklop ONI/RONI in tradicionalno/relativno, legendo dogodkov in izbiro območij; brez JS ostanejo vidni (prva plast). Barve so reže 1–4 preverjene palete (`validate_palette.js`, temna podlaga); 2026 je bela (poudarek, ne kategorija). OG ozadje (`make_og_background()`) je pikčast Pacifik, ne fotografija.
- Lektura prek workflowa ni opravljena (`lektura.yml` izklopljena od 2. 10. 2026); besedilo za pregled: `docs/lektura-mega-el-nino.txt` (`--text`). Na FB/IG ne gre samodejno. Po mergu: IndexNow. Članek je posnetek na dan objave in se ne osvežuje sam; naslednji mejniki: ENFEN 30. 11., CPC 10. 12. 2026.

## Ježkov kviz (`jezkov-kviz/`, 14. 12. 2026)

Ločen projekt, ni povezan z vremenskim delom strani: spletna aplikacija (Vite + React + TypeScript, PWA, brez strežnika) s kvizom za 6-letnika, ki že skoraj bere. Navodila: `jezkov-kviz/SPEC.md` (prepis uvoženih navodil), stanje po fazah spodaj. **Ni v sitemapu, `CORE`, `llms.txt` ali kateremkoli workflowu; mapa je v `SKIP_DIRS` pri `check_links.py` in `geo_audit.py`.**

- **Obvezno: brez zvoka in samo VELIKE TISKANE ČRKE povsod** (naslovi, gumbi, vprašanja, odgovori, pohvale, starševski del). Zagotovljeno trikrat: besedila v podatkih so zapisana z velikimi črkami, `text-transform: uppercase` na vseh elementih, `scripts/check.cjs` pa pregleda vsa besedila, `aria-label` in SVG besedila.
- Vprašanja: `src/data/vprasanja.json` (prvi odgovor je pravilen, aplikacija vrstni red premeša); sličice po kodi: žival (`pes`), predmet (`t:med`), zvok v oblačku (`b:AV AV!`), pike (`n:4`). **Vse ilustracije so lastne SVG v ploskem slogu** (`src/art/`: `quad.tsx` gradnik štirinožcev, `mammals/birds/critters/sea.tsx`, `things.tsx`, `pik.tsx` = maskota, `tiles.tsx`). Okvirji živali (`bbox.json`) so izmerjeni z `getBBox` in pri novi živali jih je treba osvežiti (`?galerija` v dev strežniku → izmeri vsak `svg`). **Junaki nastopajo samo po imenu, slike so splošne** (plašč, maska, strela, ščit brez znaka).
- Napredek je samo na napravi (`localStorage`, ključ `jezkov-kviz-v1`): videna vprašanja, krogi po dnevih, nastavitve. V krogu se vprašanja ne ponavljajo, najprej pridejo na vrsto še nevidena (`logic/round.ts`); stanje kviza je čist reducer, zato hitro večkratno tapkanje ne pokvari stanja.
- Fazi po SPEC 8: **1. in 2. faza narejeni** (videz, začetni zaslon, izbira, ŽIVALI v 4 podkategorijah, SVET JUNAKOV in NARAVA, ŠTEVILA, BARVE IN OBLIKE, TELO IN ZDRAVJE, PROMET IN VARNOST; skupaj 136 vprašanj); 3. nagradni gozd, gibalni odmor, starševski del, 4. PWA in delovanje brez povezave (narejeno, glej spodaj).
- **Faza 3 narejena (14. 12. 2026):** po krogu NAPREJ vodi v nagrado (izbira GLIVA/CVET/PTICA, ena tapa postavi v gozd; nagrade so v `forest` kot `vrsta|barva|x|y`, največ 80), nato po dveh krogih gibalni odmor (5 skokov kot žaba, izklopljiv), po zadnjem krogu dneva (privzeto 3) spanje s PIK-om in nočnim gozdom; IGRAJ isti dan vodi v spanje. Začetni zaslon: MOJ GOZD (levo zgoraj) in STARŠI (desno zgoraj, držanje 3 s). Starševski del: krogi danes/skupaj, vprašanja po kategorijah, krogov na dan 2-5, gibalni odmor, manj animacij, izbris napredka z dvojno potrditvijo. Imena družine so v `src/data/family.ts` (pozdrav, pohvale, spanje, 9 osebnih vprašanj `f1`-`f9`). Pregled `scripts/check.cjs` zdaj vodi skozi celoten tok in starševski del.
- **Sličice pri vprašanjih:** pri vprašanjih o barvah ne smejo izdati odgovora (`t:*-obris` = črtna risba brez barve, odgovori so barvni vzorci `sw:#hex`); pri številih so odgovori pike (`n:4`, račun `e:2+1`). **SVET JUNAKOV: samo splošne sličice** (plašč, maska, strela, kladivo, ščit brez znaka, mreža, trizob ...), imena likov so le besedilo; junak je predstavljen s predmetom, njegovo lastno ime v človeški obliki (npr. BRUCE BANNER) s poklicem (znanstvenik, izumitelj, fotograf, novinar, gospod). Likov in njihovih logotipov ne riši.
- Preverjanje: `npm run build && npm run preview`, nato `node scripts/check.cjs` (Playwright; 8 velikosti od 360 px; brez drsenja, gumbi ≥ 80 px, razmik ≥ 16 px, vprašanje ≥ 30/40 px, vsa vprašanja v vseh podkategorijah, hitro tapkanje).
- **Faza 4 narejena (14. 12. 2026): PWA in delovanje brez povezave.** `public/manifest.webmanifest` (ime in opis z velikimi črkami, `lang: sl`, `display: standalone`, `scope` in `start_url` relativna) + ikone (`icon-192/512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`, `icon.svg`: PIK na zeleni podlagi). **Ikone so izpeljane, ne ročne:** `scripts/build-icons.cjs` (potrebuje dev strežnik na 5199 in Playwright) upodobi dev stran `?ikona=<odmik>` (`src/icon.tsx`). **Service worker piše gradnja, ne človek:** vtičnik `offlineSw()` v `vite.config.ts` po gradnji zapiše `dist/sw.js` (vse datoteke gradnje gredo ob prvem obisku v predpomnilnik, ime predpomnilnika je zgoščena vrednost vsebine, stari se pobrišejo ob aktivaciji, brez ponovnega nalaganja). **`caches.match` mora imeti `ignoreVary: true`**: modulni skripti nosijo glavo `Origin`, strežnik pošilja `Vary: Origin`, brez tega so JS/CSS brez povezave zgrešili predpomnilnik in je ostal prazen zaslon. Registracija je samo v produkciji (`main.tsx`). Preizkus: `node scripts/check-offline.cjs` (preview na 4174: počaka na aktiven service worker, izklopi omrežje, osveži, preveri pisavo Nunito, slike, napake in odigra krog). **Ni preizkušeno:** namestitveno okno in namestitev na pravi telefon/tablet (iOS »Dodaj na začetni zaslon«), dotik na pravi napravi.
- **Poudarek na živalih in težja vprašanja (14. 12. 2026, Filip: »poudarek vprašanj naj bo na živalih, lahko tudi težja«):** živali imajo zdaj 112 od 196 vprašanj. Dve novi podkategoriji: **ZA POZNAVALCE** (`znalci`, 23 težjih vprašanj: tri srca hobotnice, kamelina grba je maščoba, metulj okuša z nogami, lastovka v zimo na toplo ...) in **VSE ŽIVALI** (`vse`, `MIX_SUB`: meša vse štiri skupine). Dodanih je še 29 lažjih (domače, gozd, divje, morje; »KJE ŽIVI ...?« z odgovori iz scen). Pravilo: sličica vprašanja ne sme izdati odgovora (zato `t:`/`b:` namesto žive živali); **trditve v težjih vprašanjih morajo biti preverljiva dejstva** (npr. največja ptica noj, največja mačka tiger). `scripts/check-art.mjs` (rolldown) zgradi `artExists()` in preveri, da vsa vprašanja nimajo manjkajočih sličic, treh odgovorov in malih črk.
- **Risanje in galerija (14. 12. 2026, Filip: »fant zelo rad riše«):** gumb RISAJ na začetnem zaslonu (poleg IGRAJ, **ni omejen z dnevno kvoto krogov**, ker ni kviz). `src/ui/Draw.tsx`: list (platno 1024 × 768 ležeče ali 768 × 1024 pokončno, izbrano ob začetku po obliki zaslona; nadaljevanje stare risbe prevzame njeno obliko), 9 barv (plošča 3 × 3, vsak gumb ≥ 80 px, ne 9 gumbov v vrsti), 3 debeline, guma (bela barva), NAZAJ (seznam potezov, `redrawAll()`), NOV LIST, SHRANI, ideja za risanje (`src/data/ideas.ts`, 4. sklon: NARIŠI ŽIRAFO!, tap menja idejo). **Nič ne izgine:** NOV LIST in DOMOV samodejno shranita neshranjeno risbo; prepis iste risbe pri nadaljevanju (isti `id`). Galerija `GalleryScreen` (do 60 risb, `MAX_DRAWINGS`; ob polni pove »GALERIJA JE POLNA«), ogled, NADALJUJ, IZBRIŠI z dvojno potrditvijo. **Risbe so samo v tej napravi** (IndexedDB `jezkov-kviz-risbe` prek `src/logic/gallery.ts`; brez IndexedDB v pomnilniku do zaprtja strani), nikamor se ne pošljejo; ob »IZBRIŠI NAPREDEK« v starševskem delu se risbe NE izbrišejo; ima svoj števec (»RISB V GALERIJI«) in gumb »IZBRIŠI VSE RISBE« z dvojno potrditvijo. Samo en prst riše (drugi, npr. dlan, se prezre). Preverjanje v `scripts/check.cjs`: poteze, paleta, guma, nazaj, shranjevanje, nadaljevanje, samodejno shranjevanje, izbris, usmerjenost lista.
- **Tablica (14. 12. 2026, Filip: »največ uporabljana naprava«):** blok »tablica« na koncu `styles.css` (≥ 700 × 600): gumbi 100–120 px (DOMOV, MOJ GOZD, STARŠI, orodja za risanje), večji napisi in ilustracije, začetni zaslon večji; **ležeča tablica (≥ 900 × 600): kviz v dveh stolpcih (vprašanje levo, odgovori desno v stolpcu), orodja za risanje ob strani (list čim večji), začetni zaslon v vrsti**. Telefon ostane nespremenjen (pravila so za večje zaslone). Preverjeno na 768 × 1024, 1024 × 768, 820 × 1180, 1180 × 820, 800 × 1280, 1280 × 800, 1024 × 1366 in 1366 × 1024. **Preverjanje je dobilo dve novi pravili:** napis na ploščici ne sme biti odrezan (našlo napis ZA POZNAVALCE pri 360 px), prazna galerija na ležečem telefonu ne sme imeti gumba izven zaslona. Pri slikah zaslona vedno poglej tudi ležečo postavitev: preverjanje ne vidi besedila, ki ga odreže `overflow: hidden` na starših, ki niso gumbi.
- **Ni narejeno:** preizkus na pravi tablici (dotik s prstom in pisalom, iOS Safari: IndexedDB v zasebnem načinu, namestitev na začetni zaslon), pritisk pisala (debelina po sili), shranjevanje risbe v sliko za deljenje (namenoma ni: brez povezave z zunanjimi storitvami).
- **Zasebna aplikacija z geslom in družinske fotografije (14. 12. 2026, Filip: »samo zame, zakleniva z geslom, naredi vse slike«):** ob zagonu je prvi zaslon ZAKLENJENO (`ui/Lock.tsx`, `logic/lock.ts`); brez gesla se ne pokaže nič iz aplikacije. **Pravo zaščito dajo šifrirane slike, ne zaslon:** repozitorij je javen, zato so 4 portreti (Mojca, Ema, Filip, Izak) v gitu samo kot `public/druzina.enc` (PBKDF2-SHA256, 600 000 ponovitev, AES-256-GCM; kontrolno besedilo ugotovi pravilno geslo), izvirniki so v `private/druzina/*.webp` (izven gita, `.gitignore`). **Geslo ni v repozitoriju in ga ne zapisuj nikamor** (ne v CLAUDE.md, commit, skripte); Filip ga ima. Zamenjava gesla ali slik: izvirnike daj v `private/druzina/` (mojca, ema, filip, izak `.webp`), nato `JK_GESLO='novo geslo (vsaj 10 znakov)' node scripts/lock-druzina.mjs` in commit `public/druzina.enc`. **Gesla ne spreminjaj brez izvirnikov**: iz `druzina.enc` slik ne moreš dobiti nazaj brez starega gesla. Geslo mora biti dolgo (naključno; šifrirana datoteka je javna, napadalec lahko poskuša ugibati brez povezave).
  - Po pravilnem geslu aplikacija slike odšifrira v brskalniku (blob URL) in jih da `Portrait` (`art/portrait.tsx`, koda `p:<ključ>` v `Art`); brez odklepa ali datoteke se pokaže barvni krog z začetnico. Opcija »ZAPOMNI SI TO NAPRAVO« (privzeto vklopljena) hrani izpeljan ključ v `localStorage` (`jezkov-kviz-kljuc`), ne gesla; otrok torej ne vpisuje gesla, ko je tablica enkrat odklenjena. Starševski del ima »ZAKLENI APLIKACIJO« (pobriše ključ). Po 5 napačnih poskusih 30 s premora. Brez `druzina.enc` (razvoj) zaklepa ni.
  - **`vite build` pade, če `public/druzina.enc` manjka** (da ne objavimo odklenjene različice); za namerno odprto gradnjo `JK_ALLOW_OPEN=1`. Preverjanja (`check.cjs`, `check-offline.cjs`, `check-lock.cjs`) potrebujejo geslo v `JK_GESLO`.
  - **Kar zaklep NE zaščiti:** imena družine v kodi in vprašanjih (so v javnem repozitoriju), koda in vprašanja kviza, risbe v galeriji (IndexedDB, ni šifriran, samo na napravi). Zaklep je preprosta ovira in zaščita fotografij, ne popolna varnost (kdor ima dostop do odklenjene tablice, vidi vse).
  - **Kje so slike uporabljene:** pozdrav na začetnem zaslonu (Izak), zaslon spanja (vsa družina), ideje za risanje (NARIŠI MAMO, OČETA, SESTRO EMO, SEBE s portretom kot navdihom), 9 vprašanj v TELO IN ZDRAVJE (kdo je mama/oče/sestra, očala, brada, modra jakna, kodrasti lasje, najmanjši, kdo je Izak). Test: `scripts/check-lock.cjs` (napačno geslo, pravilno geslo, odšifrirane slike, »zapomni si«, zaklepanje, brez nešifriranih podatkov v `druzina.enc`).
- **Objava (14. 12. 2026):** izvorna koda je v `jezkov-kviz/`, **zgrajena aplikacija je na `https://meteorec.si/izakov-kviz/`** (`.github/workflows/jezkov-kviz-publish.yml`: ob spremembi `jezkov-kviz/**` na `main` zgradi in zapiše `izakov-kviz/`; ta mapa je generirana, ročno je ne urejaj). Stran je `noindex`, ni v sitemapu, `CORE` ali `llms.txt`; mapa je v `SKIP_DIRS` pri `check_links.py` in `geo_audit.py`. Vse poti so relativne, zato aplikacija deluje v podmapi; service worker ima obseg `/izakov-kviz/`. Gradnja potrebuje `public/druzina.enc` (sicer pade).
- **Vaje iz angleščine (14. 12. 2026, Filip):** nova kategorija ANGLEŠČINA (`anglescina`, 196 vprašanj, ID-ji `e001`…; brez podkategorij; ploščica `TILES.anglescina` v `art/tiles.tsx`). Šest vrst: žival ali predmet na sličici → angleška beseda (ploščica odgovora je prva črka); angleška beseda v oblačku → sličica z imenom v slovenščini; barve (vzorec ↔ beseda); števila 1–10 (pike ↔ beseda); pozdravi (HELLO/GOODBYE/THANKS/PLEASE/YES/NO/SORRY ↔ ZDRAVO …); družina (KDO JE MUM/DAD/SISTER/BROTHER? s portreti, KAKO SE PO ANGLEŠKO REČE TEJ OSEBI?). **Brez zvoka (izgovorjave ni), samo velike tiskane črke.** Besede v oblačku so dolge največ 7 črk (daljše se ne prilegajo; ELEPHANT, BUTTERFLY ipd. so samo kot odgovor). Vprašanja so izpeljana skriptno (seznam parov žival/predmet/barva v generatorju, napačna odgovora naključna z drugačno začetnico); **angleške besede in slovenska imena je treba lektorirati** (lektura je opravljena samo za prejšnjih 205 vprašanj). Sličice `t:*` morajo ustrezati angleški besedi (npr. `uho` = EAR, `oci` = EYES, `ladja` = SHIP); če kakšna ne ustreza, jo zamenjaj.
- **Branje (15. 12. 2026, Filip: »fant se šele uči brati«):** nova kategorija BRANJE (`branje`, 304 vprašanj, ID-ji `r001`…; brez podkategorij, ploščica `TILES.branje`: kocke A B C). **Generira jo `scripts/gen-branje.py`** (seznam besed s sličicami, abeceda, števila in barve z besedami; napačni odgovori so naključni, začetnice se po možnosti razlikujejo; ponovni zagon prepiše samo vprašanja `kat == branje`). Vrste: S KATERO ČRKO SE ZAČNE? (sličica → črka), KATERA BESEDA JE TO? (sličica ali barva → beseda; lahka različica z različnimi začetnicami, težja z isto začetnico, ko mora otrok prebrati vso besedo), KATERA BESEDA SE ZAČNE Z ČRKO X?, KATERA ČRKA MANJKA: PE_? (manjka prva ali zadnja črka, sličica pove besedo), abeceda (KATERA ČRKA PRIDE ZA/PRED …, **slovenska abeceda brez Q W X Y**), imena družine (KAKO JE IME TEJ OSEBI?, S KATERO ČRKO SE ZAČNE IME?: portreti, brez odklepa je krog z začetnico), števila in barve z besedo v oblačku. **Brez zvoka (branja na glas ni), samo velike tiskane črke.** Besede v oblačku so dolge največ 7 črk. **Ploščica odgovora je prva črka besede** (opora za začetnika); pri težji različici so vse ploščice enake in jih mora otrok razlikovati po besedi. Slovenske besede ob sličicah (npr. HIŠA za `t:hisica`) je treba lektorirati. **Izbirni zaslon ima zdaj tri velike ploščice (ŽIVALI, JUNAKI, BRANJE) in šest majhnih (3 × 2)**; v ležečem telefonu so velike ploščice v stolpcih (sličica nad napisom).
- **Branje 2 (18. 12. 2026, Filip: »razširiva igro branja, razišči kaj je kul«):** BRANJE ima zdaj **podkategorije** (`BRANJE_SUBS` v `categories.ts`, id-ji z `b-`, da se ne zamenjajo z živalmi; ščitnik `Sub.mix` in `Sub.game` namesto `MIX_SUB`) in izbirni zaslon z **devetimi ploščicami** (3 × 3; v ležečem telefonu 5 × 2): ČRKE, BESEDE, RIME, ZLOGI, STAVKI, KAJ NE SODI?, **SESTAVI BESEDO**, **SPOMIN**, VSE BRANJE. `SubScreen` je splošen (`cat` v zaslonu `sub`). Raziskava (Reading Rockets, NC DPI, slovenski učiteljski članki na dlib.si; **dokazov za »odd-one-out« in »sight words« nisem našel**, zato jih ne trdimo): zaporedje je fonološko zavedanje (rime, zlogi, prvi in zadnji glas), nato besede in stavki; igre so iz pogostih aplikacij (zloženje besede iz črk, spomin beseda–slika).
  - **Vprašanja `x###`** (265, `scripts/gen-branje2.py`; **vrstni red zagona: `gen-branje.py`, `tag-levels.py`, `gen-branje2.py`**; vsak skript pri ponovnem zagonu odstrani samo svoje: `gen-branje.py` samo `r###`, `tag-levels.py` ne prepiše `lvl` pri `x###`, `gen-branje2.py` prepiše `x###` in znova zapiše `pod` starim `r###`). Vrste: S KATERO ČRKO SE KONČA (brez besed na LJ/NJ), rime (natančne, ročno preverjene; težja različica z isto začetnico napačnih odgovorov; »katera se NE rima«), zlogi (**število zlogov je ročno preverjeno po besedi**, odgovori so pike), stavki (preberi stavek, poišči žival; napačni odgovori so ročno izbrani, da ne ustrezajo stavku: ŽABA ne ob »ZAJEC SKAČE«, ŽELVA ne ob »POLŽ JE POČASEN«), »KOLIKO BESED IMA STAVEK«, KATERA BESEDA NE SODI K OSTALIM (skupine živali, prevozi, telo, nebo), najdaljša/najkrajša beseda. **Nova beseda ali rima = vnos v seznam v `gen-branje2.py` in ponovni zagon**; zloge in rime preveri človek, ne generator. Nelektorirano.
  - **Igri** (`src/ui/ReadGames.tsx`, zaslon `game`): krog = ena igra (po koncu `reward` kot kviz, šteje v dnevne kroge, `seen` se ne dotakne). SESTAVI BESEDO: slika + prazne vrzeli + ploščice; ploščica je pravilna samo, če je naslednja črka (napačna se strese, po dveh napakah utripa prava); LAHKO: 3–4 črke in bleda vodila v vrzelih, SREDNJE: 4–5 črk, TEŽKO: 5 črk + ena odvečna. **Največ 6 ploščic** (dve vrsti po tri na 360 px, ploščice so ≥ 80 px z razmikom 16 px). SPOMIN: pari slika–beseda (3, 4, 6 parov po stopnji; besede ≤ 5 črk), nepravi par se po 1,3 s obrne nazaj. V ležečem telefonu ima sestavljanje drugačno mrežo (slika levo, črke desno); spomin brez traku listov.
  - Preverjanje: `JK_GESLO=… node scripts/check-reading.cjs` (predogled 4174; devet podkategorij, kvizi, obe igri do konca na vseh treh stopnjah, razmiki ploščic igre, odrezano besedilo; velikosti `SIZES=`), `check-art.mjs`, `check-levels.mjs`. **Ni preizkušeno:** dotik s prstom na pravi tablici; zloge in rime naj prebere učitelj ali starš, preden se zanašamo nanje.
- **SPOMIN S POŠASTMI (18. 12. 2026, Filip: »dodaj še igro spomin, s pošastmi«):** samostojna igra za iskanje parov, **ni kategorija vprašanj** (zato ni v `CATS`, v starševskem delu ni vrstice »0 / 0«), ampak široka ploščica **SPOMIN S POŠASTMI** pod kategorijami na izbirnem zaslonu (`GAME_TILES` v `categories.ts`, `.tiles-game` / `.tile-wide`; izbira ima zdaj tri vrste: 3 velike, 6 majhnih, 1 široka; v ležečem telefonu so to tri vrste po ≥ 80 px). **Ločena je od SPOMINA v BRANJU** (ta je par slika–beseda). Igra (`src/ui/Posasti.tsx`, `PosastiGame`) uporablja iste pare kot BRANJE (3, 4, 6 parov po težavnosti: `POSASTI_PAIRS`), isto mrežo `rg-grid` in kartice `rg-card`; krog šteje enkrat (`useCountRound`), nato nagrada. **Brez zvoka in brez besedila na karticah** (hrbtna stran je zaspano oko z zvezdico). Pošasti (`src/art/posasti.tsx`, koda sličice `m:<ime>`, osem: zelena enooka, vijolična na pecljih, oranžna kosmata, modra kockasta, rdeča rogata, rumeni duhec, roza z lovkami, turkizen zmajček) so lastne SVG v ploskem slogu; vsaka ima svojo barvo, silhueto in obraz, da jih otrok loči že po obrisu. Nova pošast = funkcija v `MONSTERS` (ogled: dev strežnik `?galerija=posasti`). **Izvožene so `PRAISE`, `shuffle`, `useCountRound`, `Props` iz `ReadGames.tsx`** (skupne igre). Odprta karta ima `data-m` (ime pošasti) samo za preizkus. Preverjanje: `JK_GESLO=… node scripts/check-posasti.cjs` (predogled 4174; izbira, vse tri težavnosti, napačen par se obrne nazaj, tretji dotik med obračanjem je ignoriran, krog šteje natanko enkrat, razmik med karticami ≥ 8 px, brez drsenja, gumbi ≥ 80 px, šest velikosti). **Ni preizkušeno:** dotik s prstom na pravi tablici.
- **Težavnost (16. 12. 2026, Filip: »več težavnosti za večino iger«):** tri stopnje **LAHKO, SREDNJE, TEŽKO** (`saved.level`, privzeto SREDNJE; v prikazu zvezdice). Gumb `LevelButton` (en dotik zamenja stopnjo) je na izbirnem zaslonu kategorij, pri podkategorijah živali, pri izbiri pisanja in med pisanjem; starši jo nastavijo tudi v »ZA STARŠE«. **Vsako vprašanje ima `lvl` (1–3)** v `src/data/vprasanja.json`; **zapiše jih `scripts/tag-levels.py`** (obsegi id-jev za BRANJE in ANGLEŠČINO, ročni seznami za ostalo; ponovni zagon je varen in odstrani ter znova ustvari nova vprašanja `v###`). Isti skript doda ~110 novih vprašanj za majhne kategorije (števila: štetje pik, računi do 10, največje/najmanjše; barve: prepoznava, beseda → barva, mešanje, oblike; narava, promet, telo). **Izbira kroga** (`pickRoundLevel()` v `src/logic/round.ts`): najprej vprašanja izbrane stopnje, nato sosednja; če jih je blizu manj kot 10, se doseg razširi na razdaljo 2; nevidena imajo prednost. Nekateri bazeni so majhni (telo ima 0 težkih, narava in promet po 1): tam TEŽKO pomeni »najtežja, ki jih imamo«. Preverja `scripts/check-levels.mjs` (vsa vprašanja imajo `lvl`, povprečna težavnost narašča z izbrano stopnjo, krogi so pravilni).
- **Pisanje črk (PIŠI, 16. 12. 2026, Filip: »fant se šele uči pisati«):** tretji gumb na začetnem zaslonu (RISAJ in PIŠI v isti vrsti). Izbira (`WritePick`): zavihki **ČRKE** (25 črk slovenske abecede), **ŠTEVILA** (1–9, 0) in **IMENA** (IZAK, EMA, MOJCA, FILIP, MAMA, OČE; MAMA in OČE imata obraz Mojce in Filipa). Pisanje (`TraceScreen`/`Board` v `src/ui/Write.tsx`): velika črka z **vodilom, pikicami in številkami začetkov potez** (poteze so v `src/data/glyphs.ts`: prostor 100 × 140, strešica nad črko; vsak potez je zaporedje točk v smeri pisanja), otrok riše s prstom, pokrite pikice so zelene, **POKAŽI** odriše poteze po vrsti (pri »manj animacij« samo osvetli), **PONOVI** počisti, **VSE** vrne na izbiro, **NAPREJ** je onemogočen, dokler črka ni napisana. Pri imenih se črke pišejo ena za drugo (trak z besedo nad desko). Ob črki je sličica in beseda (A KOT AVTO; E, F, I imajo obraz družine). **Stopnje:** LAHKO = široko vodilo + pikice + puščice; SREDNJE = samo pikice in številke; TEŽKO = samo številke in majhna kazalka črke v kotu (pišeš po spominu; po uspehu se črka pokaže zeleno). **Sodba** (`src/logic/trace.ts`): delež pokritih pikic (70/78/72 %), vsak potez mora biti pokrit (merjeno na pikicah, ki jih ne pokrije drug potez: prečka pri A ni »že napisana« zato, ker jo pokrijeta nogi), dolžina sledi največ 3,5-kratnik črke in največ 35 % točk daleč od črke (sicer »POČASI PO PIKICAH« in sled se izbriše: packanje ne zadostuje). Napisane črke so v `saved.written` (`c:A`, `s:5`, `i:EMA`), na izbiri imajo kljukico, v starševskem delu je števec. Preverjata `scripts/check-levels.mjs` (vse črke: natančna sled sprejeta, prazna, polovična, preskočen potez in packanje zavrnjeni) in `scripts/check-write.cjs` (brskalnik: A na vseh treh stopnjah, packanje, POKAŽI, PONOVI, ime EMA, kviz po težavnosti). **Ni preizkušeno:** pravi prst ali pisalo na tablici (tolerance 19–22 so presoja, prilagodi po preizkusu).
- **Dnevna omejitev igranja (15. 12. 2026, Filip: »max 30 minut«):** vrstica na vrhu vseh zaslonov (`TimeBar` v `ui/TimeBar.tsx`: ura, OSTALO m:ss in črta, ki se krajša; zelena, zadnjih 5 minut oranžna, zadnjo minuto rdeča in utripa, razen ob »manj animacij«). Šteje samo čas, ko je aplikacija vidna in se je otrok v zadnjih 90 s dotaknil zaslona (`logic/timer.ts`, čiste funkcije); skoki ure se omejijo na 2 s. Ob izteku zaslon `TimeUp` pokrije vse (Pik spi, »ČAS ZA IGRANJE JE KONEC«): ostane do naslednjega dne (lokalni datum, števec se ponastavi) ali ga starš odklene z geslom aplikacije (preveri `verify()` v `LockGate`, nič ne shrani) in izbere ŠE 15 MINUT / ŠE 30 MINUT / DO JUTRI. Čas igranja (10, 15, 20, 30, 45, 60 min, privzeto 30; do 18. 12. 2026 največ 30, Filip: »povečaj limite«) in krogov na dan (2, 3, 4, 5, 6, 8, 10, privzeto 3) nastavijo starši v »ZA STARŠE« (`LIMITS`, `ROUND_OPTIONS` v `logic/timer.ts`; `.seg` se zdaj zlomi v več vrst, prej je na telefonu izven zaslona ostalo 30, 5 in TEŽKO); tam je tudi stat porabljenih minut. Stanje (`jezkov-kviz-cas`) je ločeno od napredka: »IZBRIŠI NAPREDEK« ga ne ponastavi. **Znana luknja:** starševski del je za držanjem 3 s, torej ga otrok, ki to odkrije, lahko podaljša z nastavitvijo (varovanje z geslom bi bilo možno). Brez šifrirane datoteke (razvoj) geslo ne obstaja in `TimeUp` odklene brez njega. Vrstica zasede 44–72 px; `.screen` in vse absolutne stvari so zdaj znotraj `.stage` pod njo, `--bar-h` je spremenljivka (nova absolutna stvar naj bo v `.stage`). **Dolgi pregledi (`check.cjs`, `check-write.cjs`) vanj zapišejo bonus, da ne naletijo na omejitev.** Test: `scripts/check-timer.mjs` (logika) in `scripts/check-timer.cjs` (brskalnik: vrstica na vseh velikostih, cone, iztek, napačno in pravilno geslo, podaljšanje, nov dan, mirovanje z lažno uro). **Ni preizkušeno:** pravi tablični zaslon, skrit zavihek na pravi napravi.
- **Lektura besedil (14. 12. 2026, Filip):** vsa besedila (zasloni, 205 vprašanj, manifest) so lektorirana; popravljenih je 54 vprašanj in 7 napisov (npr. »KAKO SE IMENUJE MLADIČ PSA?«, »DEBELINA: TANKA/SREDNJA/DEBELA«, »ZNOVA VNESTI GESLO«, opis v manifestu »BREZ SPLETNE POVEZAVE«). Nova besedila pišemo v istem slogu: polni stavki, brez skrajšav, z velikimi tiskanimi črkami. Pri vprašanjih ostaja prvi odgovor pravilen.
