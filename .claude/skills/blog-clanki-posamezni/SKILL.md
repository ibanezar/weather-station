---
name: blog-clanki-posamezni
description: Že objavljeni ročni članki in njihovi generatorji (smrdljivci, slana in gobe, 16 noči, prvi vikend po dežju, zimski članki, sneg dolina/gore, polarni vrtinec, mega El Niño). Uporabi pri spremembi teh člankov ali pri pisanju podobnega podatkovnega članka.
---

# blog-clanki-posamezni

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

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


## Fen in sneg (`/blog/fen-in-sneg-na-recici-0102.html`, 2. 1. 2027)

Ročni članek, ni v nobenem workflowu. `tools/generate_fen_sneg_post.py` bere posnetek `data/fen-sneg-0102.json` (dogodki in mokri dnevi nov–apr 2019–2026, dogodek 1.–2. 1. po urah) in ročno meritev iz `data/snegofili-recica.json`.

- **Razred vetra je tok na 850 hPa, ne potrjen fen pri tleh** (ERA5 1,5° do 10. 1. 2023, ICON-EU od 3. 12. 2023; vmes ni podatkov). Delež snega ob jugu je majhen vzorec in tako piše.
- Dežemer je neogrevan: po prehodu v sneg Rečice ne primerjaj s padavinami ARSO.
- Lektura ni opravljena (besedilo: `docs/lektura-fen-sneg.txt`); na FB/IG ne gre samodejno.
