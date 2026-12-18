---
name: fb-ig-objave
description: Objava člankov, zgodb in kartic na Facebook/Instagram (post_to_facebook, post_to_instagram, kratke povezave i/<koda>, dnevna zgodba 6:00, story_gate, GH_DISPATCH_TOKEN). Uporabi pri delu na objavah na FB/IG, zgodbah, tokenih Meta ali social-repost.
---

# fb-ig-objave

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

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

