# FB/IG objave: Ursidi, noč 22. → 23. 12. 2026 (članek, animacija, kartice)

Gradivo (vse nastane iz istega izračuna kot članek):

| Datoteka | Format | Vsebina |
|---|---|---|
| `blog/ursidi-luna-radiant-1222.html` | članek | ni v `blog.json`, dokler ga ne objavite (spodaj) |
| `og/ursidi-luna-radiant-1222.jpg` | OG 1200×630 | slika za link objavo (se potegne sama) |
| `og/ursidi-luna-radiant-1222-kartica-1.jpg` | 1080×1350 | **98 %** osvetljena luna; višina lune in radianta čez noč, vrh ob 23.00 in ura 5.00 |
| `og/ursidi-luna-radiant-1222-kartica-2.jpg` | 1080×1350 | **70° → 19°**: primerjava 23.00 in 5.00 (radiant, luna, idealna frekvenca) |
| `og/ursidi-luna-radiant-1222-kartica-3.jpg` | 1080×1350 | **14 min** temnega neba brez lune (hrib zakrije luno ob 5.38, astronomska zora ob 5.52) |
| `img/ursidi-1222/razlaga.mp4` | feed 1080×1350, 44 s, brez zvoka | animacija noči |
| `img/ursidi-1222/razlaga-zgodba.mp4` | zgodba 1080×1920, 44 s, brez zvoka | isto |

Kartice: `python3 tools/generate_sonce_ursidi_cards.py --only ursidi` (številke iz istega izračuna kot članek; ob spremembi podatkov pade na varovalkah).
Pisano po `docs/slog-pisanja.md` (razdelek 7): uvod s številko, kratki stavki, vprašanje na koncu, UTM povezava, vikanje.

**Objavite 22. 12. dopoldne ali popoldne** (vrh je zvečer). Pred objavo preverite napoved oblačnosti za večer na `/nebo-nocoj/`: če bo nebo pretežno oblačno, to dodajte v prvi odstavek.
Članek: na dan objave `python3 tools/generate_ursidi_post.py --wire --force`, commit na `main`, IndexNow, nato `social-repost.yml` (slug `ursidi-luna-radiant-1222`) ali ročno spodnje objave. Ne gre samodejno (nova vrsta vsebine). Lektura: `docs/lektura-ursidi.txt`.

---

## Objava 1: link objava (priporočeno; po objavi članka)

🌠 Nocoj imajo Ursidi vrh: po IMO ob 23.00 po našem času, do 10 utrinkov na uro ob idealnem nebu. Letos jih zasenči luna, ki je 98 % osvetljena.

Ob 23.00 je luna 70° visoko, radiant pa le 35°. Ob 5.00 je luna že nizko (19°), radiant pa višje (54°). Na Rečici jo po izračunu hrib zakrije okoli 5.38, astronomska zora je ob 5.52. Po izračunu je zato ugodnejše jutro kot večer.

V članku je animacija cele noči in izračun po urah.

Ali boste izkoristili jutro?

👉 https://meteorec.si/blog/ursidi-luna-radiant-1222.html?utm_source=facebook&utm_medium=social&utm_campaign=ursidi-1222

(Izračun in ponazoritev, ne meritev. Roj: IMO, koledar 2026; ura vrha je negotova, viri se razlikujejo za približno eno uro. Luna po skrajšani Meeusovi teoriji, osvetljenost je približna: IMO navaja 96 %. Število vidnih utrinkov ni napoved.)

**Opomba:** povezava mora kazati na `ursidi-luna-radiant-1222.html` (slug članka). Če članka ne objavite, uporabite besedilo iz objave 3 in povezavo `https://meteorec.si/nebo-nocoj/?utm_source=facebook&utm_medium=social&utm_campaign=ursidi-1222`.

## Objava 2: galerija treh kartic (FB album ali IG karusel)

Vrstni red: kartica 1, 2, 3.

🌠 Ursidi 22. 12.: vrh ob 23.00, luna pa skoraj do zore.

1️⃣ Luna je 98 % osvetljena, ob vrhu roja 70° visoko.
2️⃣ Ob 5.00 je luna le 19° visoko, radiant pa 54°.
3️⃣ Na Rečici hrib zakrije luno ob 5.38, astronomska zora je ob 5.52: 14 minut temnega neba brez lune.

Zato je po izračunu ugodnejše jutro kot večer. Gledajte proti severu, v smeri Malega voza.

Kdaj boste pogledali vi?

(Izračun, ne meritev. Število vidnih utrinkov ni napoved. Roj: IMO.)

**Prvi komentar (FB):** Članek z animacijo in izračunom po urah: https://meteorec.si/blog/ursidi-luna-radiant-1222.html?utm_source=facebook&utm_medium=social&utm_campaign=ursidi-1222
**IG:** povezava ni klikabilna; v prvem komentarju kratka povezava `meteorec.si/i/<koda>` (po `--wire` jo ustvari `short_links.py`, koda je v `i/index.json`), v bio povezava na članek.

Nadomestno besedilo (alt) za kartice:
1. Graf višine lune in radianta čez noč 22. na 23. december; luna je najvišje ob 23.00, radiant se čez noč dviguje.
2. Primerjava ob 23.00 in 5.00: radiant 35° in 54°, luna 70° in 19°, idealno 6 in 8 utrinkov na uro.
3. Časovnica noči: astronomska noč do 5.52, luna nad ravnim obzorjem do 7.20, na Rečici do 5.38; 14 minut temnega neba brez lune.

## Objava 3: podpis za video v zgodbi ali na IG

🌠 Ursidi, noč 22. → 23. 12.: vrh ob 23.00, do 10 utrinkov na uro. Luna 98 %.

Radiant 34° → 60°, luna ob 5.00 že nizko. Oblačnost za nocoj: meteorec.si/nebo-nocoj/

(Izračun in ponazoritev, ne meritev. Podatki o roju: IMO, koledar 2026; ura vrha je negotova (viri se razlikujejo za približno eno uro). Luna po skrajšani Meeusovi teoriji, osvetljenost je približna: IMO navaja 96 %. Utrinki v animaciji so naključni, število vidnih ni napoved.)

## Opombe

- Moč roja in ura vrha sta po IMO: ZHR 10, vrh 22. 12. ob 22 h UT (= 23.00); drugi viri navajajo drugačno uro (EarthSky 20.59 UT, WhatTheStar 22.03 UT), zato pišemo, da je ura vrha negotova.
- Osvetljenost lune 98 % je naš izračun; IMO v PDF koledarju piše 96 %, v spletnem koledarju za noč 21.–22. 89 %. Razlogov za razliko ne poznam; v objavi je navedeno, da je osvetljenost približna.
- 14 minut temnega neba brez lune velja za Rečico (obzorje iz modela terena, ki vključuje gozd). Na ravnem obzorju bi ga bilo 0 minut, zato v videu in zgodbi piše »ravno obzorje«.
- »Idealna frekvenca« je ZHR × sin(višina radianta): poenostavitev brez lune, svetlobe in mejne magnitude. Ni napoved števila utrinkov.
- Položaje zvezd (Severnica, Kochab, Mali voz, Veliki voz, Kasiopeja) sem vnesel po spominu (okoli 0,1°); primerjajte z zvezdno karto, če boste sliko uporabili za več kot ponazoritev.
- Notranjih meritev postaje animacija, kartice in članek ne uporabljajo.
