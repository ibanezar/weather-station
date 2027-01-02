# FB/IG objave: »Najkrajši dan: Rečica 7 h 16 min sonca, Solčava nič« (21. 12. 2026)

Gradivo (vse nastane iz istega izračuna kot članek, `python3 tools/sonce_animacija.py --video`):

| Datoteka | Format | Vsebina |
|---|---|---|
| `img/blog/sonce-v-dolini-najkrajsi-dan-1221/razlaga.mp4` | feed 1080×1350 (4:5), 44 s, brez zvoka | koledar, Rečica, Luče, Solčava, povzetek za sedem krajev |
| `img/blog/sonce-v-dolini-najkrajsi-dan-1221/razlaga-zgodba.mp4` | zgodba 1080×1920 (9:16), 44 s, brez zvoka | isto |
| `og/sonce-v-dolini-najkrajsi-dan-1221.jpg` | OG 1200×630 | slika za link objavo (se potegne sama) |
| `og/sonce-v-dolini-najkrajsi-dan-1221-kartica-1.jpg` | 1080×1350 | **7 h 16 min** sonca na Rečici proti koledarju (8 h 36 min), ure sonca za sedem krajev |
| `og/sonce-v-dolini-najkrajsi-dan-1221-kartica-2.jpg` | 1080×1350 | **8.13–15.29**: prvi in zadnji žarek po krajih na časovni osi (Gornji Grad: dva odseka) |
| `og/sonce-v-dolini-najkrajsi-dan-1221-kartica-3.jpg` | 1080×1350 | **60 dni** brez sonca v Solčavi (22. 11.–20. 1.): sonce opoldne 20°, greben 27° |

Kartice: `python3 tools/generate_sonce_ursidi_cards.py --only sonce` (številke iz istega izračuna kot članek; ob spremembi podatkov pade na varovalkah).

Pisano po `docs/slog-pisanja.md` (razdelek 7): uvod s številko, kratki stavki, vprašanje na koncu, UTM povezava, vikanje.

**Objavite 21. 12. zjutraj** (članek ima ta datum). Članek je pripravljen kot datoteka, vendar ni v `blog.json`: na dan objave poženite
`python3 tools/generate_sonce_solsticij_post.py --wire --force` (številke o preverjanju s postajo se osvežijo iz JSON-ov), nato commit na `main`, IndexNow
in po pregledu `social-repost.yml` (slug `sonce-v-dolini-najkrajsi-dan-1221`). Objava ne gre samodejno (nova vrsta vsebine). Lektura prek `lektura.yml` je izklopljena; besedilo za pregled: `docs/lektura-sonce-solsticij.txt` (`--text`).

---

## Objava 1: besedilo za FB (link objava)

☀️ Najkrajši dan v letu ima po koledarju 8 h 36 min sonca. Na Rečici ga je po mojem izračunu 7 h 16 min, v Lučah 3 h 44 min, v Solčavi pa nič.

Vzrok niso oblaki, ampak hribi. Sonce je opoldne le 20° nad obzorjem, greben na jugu nad Solčavo pa seže 27° visoko. Obdobje brez sonca traja po izračunu 60 dni, od 22. 11. do 20. 1.

V 44 sekundah animacije vidite, kdaj sonce v posameznem kraju pride in kdaj izgine za hribom.

Kdaj sonce pride do vaše hiše?

👉 https://meteorec.si/blog/sonce-v-dolini-najkrajsi-dan-1221.html?utm_source=facebook&utm_medium=social&utm_campaign=sonce-v-dolini-1221

(Izračun za jasno nebo iz modela terena Copernicus DEM, ne meritev in ne vremenska napoved. Razpon zaradi gozda in natančnosti terena je ±1,5° obzorja. Izmerjeni čas prvega žarka na postaji IREICA1 se z izračunom ne ujema; to je v članku.)

## Objava 2: galerija treh kartic (FB album ali IG karusel)

Vrstni red: kartica 1, 2, 3.

☀️ Najkrajši dan v letu: koledar obljublja 8 h 36 min sonca, dolina da manj.

1️⃣ Na Rečici je sonca po izračunu 7 h 16 min.
2️⃣ V Lučah posije le od 9.50 do 13.34, v Gornjem Gradu v dveh odsekih.
3️⃣ V Solčavi je greben na jugu višji od sonca 60 dni, od 22. 11. do 20. 1.

Vzrok niso oblaki, ampak hribi: sonce je opoldne le 20° nad obzorjem.

Kdaj sonce pride do vaše hiše?

(Izračun za jasno nebo iz modela terena Copernicus DEM, ne meritev. Razpon zaradi gozda je ±1,5° obzorja.)

**Prvi komentar (FB):** Članek z animacijo in tabelo za sedem krajev: https://meteorec.si/blog/sonce-v-dolini-najkrajsi-dan-1221.html?utm_source=facebook&utm_medium=social&utm_campaign=sonce-v-dolini-1221
**IG:** povezava ni klikabilna; v prvem komentarju kratka povezava `meteorec.si/i/<koda>` (po `--wire` jo ustvari `short_links.py`, koda je v `i/index.json`), v bio povezava na članek ali `meteorec.si/sonce-v-dolini/`.

Nadomestno besedilo (alt) za kartice:
1. Stolpci ur sonca 21. decembra: koledar 8 h 36 min, Rečica 7 h 16 min, Nazarje 6 h 57 min, Mozirje 6 h 42 min, Ljubno 6 h 29 min, Luče 3 h 44 min, Gornji Grad 3 h 5 min, Solčava nič.
2. Časovna os od 7.00 do 16.30: prvi in zadnji žarek po krajih; Solčava sonca nima, Gornji Grad ima dva odseka.
3. Sonce opoldne 20°, greben 27°; obdobje brez sonca na koledarju od 22. 11. do 20. 1.

## Objava 3: video (feed ali zgodba), podpis

☀️ 21. december: 8 h 36 min sonca po koledarju. Na Rečici 7 h 16 min, v Lučah 3 h 44 min, v Solčavi nič.

Kje pri vas sonce izgine za hribom? Izračun za sedem krajev: meteorec.si/sonce-v-dolini/

(Izračun ob jasnem nebu, ne meritev.)

## Opombe

- Številke so iz izračuna (`data/horizons.json`, razpon ±1,5° obzorja kot na `/sonce-v-dolini/`); test `tools/test_sonce_animacija.py` jih primerja s tisto stranjo.
- Solčava: izračun velja za točko središča kraja (644 m); domačije više na pobočju imajo drugačno obzorje (članek to pove).
- Ne pišite, da sonca v Solčavi »ni«, brez »po izračunu« in »ob jasnem nebu«: izmerjenega dokaza za to nimamo.
