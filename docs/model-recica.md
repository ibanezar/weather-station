# MTR — lastni napovedni model za Rečico (MOS)

**MTR (Meteorec)** je ime tega modela: napoved za dno doline, izračunana iz
Open-Meteo in **popravka, naučenega na meritvah te postaje**. Zato "MOS"
(Model Output Statistics) in ne "svoj model vremena": sinoptiko — kje je
fronta, kakšna zračna masa priteka — prispeva Open-Meteo, MTR popravi tisto,
česar globalna mreža za to lego ne zna.

Prikazana različica (»MTR v1« ipd.) je izpeljana iz `model_version` v
`model/recica-mos.json` — glavna števika pred piko. Nikjer je ne zapisujemo
trdo, da se sama dvigne, ko se model kdaj znova nauči pod novo verzijo.

```
historical-forecast-api (*_previous_day1..3) ─┐
history.json (meritve postaje)               ─┴─▶ train_recica_mos.py
                                                        │  mesečno
                                                        ▼
                                              model/recica-mos.json
                                                        │
api.open-meteo.com (živa napoved) ─────────────────────┤ dnevno
                                                        ▼
                                              predict_recica_mos.py
                                                        │
                            ┌───────────────────────────┼──────────────────┐
                            ▼                           ▼                  ▼
                   napoved-modela.json        verify_forecasts.py     kartica
                                              (/tocnost-napovedi/)    (app.js)
```

## Zakaj sploh deluje

Postaja stoji na dnu ozke doline na 360 m. Open-Meteo za to točko računa na
mreži, ki doline ne razreši, in razlika ni naključna:

| razmere | postaja proti modelu |
|---|---|
| dnevni maksimum, vse leto | **+0,82 °C** |
| nočni minimum, vse leto | **−0,94 °C** |
| nočni minimum ob jasni in mirni noči (n = 192) | **−1,55 °C** |

Ponoči se na dnu doline nabere hladen zrak; ob jasnem nebu in brez vetra ga nič
ne premeša, zato je odstopanje takrat največje. To je ponovljiv vzorec, ki ga je
mogoče izračunati iz značilk, ki jih Open-Meteo napove — oblačnosti in vetra
ponoči. Prav to počne značilka `coldpool`.

## Vhod

**Učenje:** `historical-forecast-api.open-meteo.com`, spremenljivke
`*_previous_dayN` — napoved, kakršna je resnično bila N dni prej. To je edini
pošten vir. ERA5 arhiv (`archive-api`) bi modelu povedal, kakšno je vreme *bilo*,
in bi veščino močno precenil: naučili bi se popravljati analizo, uporabljali pa
napoved. Te spremenljivke segajo do **~2024-01**, ne dlje — od tod velikost učne
množice.

**Oznake:** `history.json`, samo dnevi s `src` `station` ali `wu`. Dnevi `era5`
so modelska ocena in bi model učili njegovega lastnega vhoda.

**Napoved:** `api.open-meteo.com/v1/forecast`, iste urne spremenljivke.

Značilke gradi **ena sama funkcija** — `daily_features()` v
`train_recica_mos.py`, ki jo napovedovalnik uvozi. Dva prepisa bi se prej ali
slej razšla in model bi tiho dobival druge vhode, kot jih pozna.

## Model

- **temperatura** — grebenska regresija (λ = 2) za `tmax` in `tmin`, posebej za
  vsak vodilni čas D+1..D+3. 16 značilk: napovedani Tmax/Tmin, oblačnost, veter,
  vlaga, tlak, obsevanje in padavine (vsaka tudi nočno povprečje, kjer je
  smiselno), letni hod prek `sin`/`cos` dneva v letu, člen hladne kotanje ter
  dve sezonski interakciji.
- **padavine** — logistična regresija za verjetnost mokrega dne (≥ 0,2 mm).
- **verjetnost, da dnevna vsota doseže 1 oz. 5 mm** (`pop1`, `pop5`, 21. 10. 2026): isti vhodi in ista
  logistična regresija kot `pop`, drug cilj (`POP_THRESHOLDS` v `train_recica_mos.py`). Koeficienti se
  zapišejo samo, če je pozitivnih dni ≥ 30 in je veščina proti klimatologiji (izpuščanje celega leta)
  pozitivna; sicer polje v napovedi ostane `null` in kartica vrstice ne pokaže. Prototip na arhivu
  šestih virov (`tools/ai/eval_pop_thresholds.py --csv`, 874 dni, manj značilk): Brier D+1 0,085 (1 mm) in
  0,064 (5 mm) proti klimatologiji 0,206 / 0,137, zanesljivost dobra. **Številke s pravim `pop_vector` še
  niso izmerjene** — prvo učenje (`mos-train.yml`) jih zapiše v `skill.pop1/pop5`; preveri, preden
  jih kje navedeš.
- **grobo pričakovana količina (`mm`, 22. 10. 2026)** je povprečje petih virov (best_match + `MULTI_MODELS`),
  ne naučen popravek (`mean_precip` v `predict_recica_mos.py`; `mm_n` = število virov, pod 4 se ne objavi).
  Na 875 dneh (`tools/ai/eval_precip_amount.py`, izpuščanje leta) je boljše od surovega best_match:
  MAE D+1 1,96 proti 2,30 mm, D+2 2,26 proti 2,40, D+3 2,49 proti 2,62; RMSE 4,78 / 5,48 / 5,80 proti
  6,04 / 5,97 / 6,44. Grebenska regresija na sqrt(mm) s temi vhodi ni dala nič več od povprečja (D+1 2,10).
  Napaka na dneh ≥ 1 mm ostaja 5,5–6,9 mm, razred (<1 / 1–5 / 5–15 / >15 mm) zadene v 69–76 %,
  zato je na straneh vedno »~« in »grobo«. Zamrzne se tudi v `today`.
- **naučene količine padavin še vedno ni.** Poskus je dal ~5 % izboljšave, kar je v
  okviru šuma; količina, ki jo objavimo, je surova vrednost Open-Meteo in je
  tako tudi označena.
- **persistence (včerajšnja meritev) ni v modelu.** Preizkušena je bila in ni
  prispevala nič (1,10 proti 1,11 °C). Model je brez nje preprostejši in ni
  odvisen od tega, ali je arhiv postaje že osvežen.
- **ECMWF AIFS kot drugi vhod je preizkušen in za zdaj izklopljen** — glej
  spodnji razdelek.

Vse je čisti Python iz standardne knjižnice: pri 16 značilkah in ~900 vzorcih se
normalne enačbe rešijo z Gauss-Jordanovo eliminacijo v milisekundah, logistična
regresija pa po Newtonu (IRLS), kjer je vsak korak ena utežena grebenska
regresija. Nobeno drugo orodje v tem repozitoriju nima numpy in ga tudi to ne
potrebuje.

## Kaj kaže preverjanje

Veščina se meri z **izpuščanjem celega leta**: model se nauči na vseh letih razen
enem in oceni na izpuščenem. Naključna delitev bi tu lagala — vreme je iz dneva v
dan močno odvisno, zato bi imel testni dan skoraj vedno svojega soseda v učni
množici.

Trenutne številke so v `model/recica-mos.json` pod `leads.<N>.skill`; izpiše jih
tudi `python3 tools/train_recica_mos.py --report`. Ob uvedbi (učna množica
2024-01 → 2026-08, ~920 dni):

| | Open-Meteo | MTR | izboljšanje |
|---|---|---|---|
| Tmax D+1 | 1,38 °C | 1,10 °C | 20 % |
| Tmin D+1 | 1,58 °C | 1,24 °C | 21 % |
| Tmax D+2 | 1,68 °C | 1,26 °C | 25 % |
| Tmin D+2 | 2,47 °C | 1,33 °C | 46 % |
| Tmax D+3 | 1,84 °C | 1,45 °C | 21 % |
| Tmin D+3 | 2,47 °C | 1,44 °C | 42 % |

Verjetnost padavin, Brierjeva ocena (manjše je bolje, klimatologija 0,254):
0,159 pri D+1, 0,172 pri D+2, 0,179 pri D+3.

Popravki, ki jih model dela, so omejeni in ne bežijo: Tmax od −1,7 do +2,3 °C
(povprečno +0,82), Tmin od −4,4 do +1,5 °C (povprečno −0,93). To je približno
tisto, kar pove tabela pristranskosti zgoraj — model ni iznašel ničesar novega,
le sistematično uporabi znano razliko.

Pomembna opozorila k tem številkam:

- To je **hindcast**, ne obljuba. Živo oceno daje `/tocnost-napovedi/`, kjer se
  model meri po istem pravilu kot ARSO in Open-Meteo in kjer lahko tudi izgubi.
  Šele ~30 razrešenih dni pove, ali se hindcast potrjuje.
- **Skok napake Open-Meteo pri Tmin z D+1 na D+2 (1,58 → 2,47 °C) je bil
  preverjen** — na videz je prevelik za en dan razlike. Dve razlagi sta bili
  izključeni: (1) zamik serije `previous_day2` za dan — navzkrižna korelacija z
  analizo ima vrh pri zamiku 0 (0,965), sosednja vrhova sta pri ±24 h bistveno
  nižja (0,83); (2) manjkajoče jutranje ure, ki bi minimum pobrale iz toplejšega
  dela dneva — pokritost je enaka, 365/365 dni s polnimi 24 urami in polnimi
  urami 00–05. Skok je torej resničen: nočni minimum v dolini je odvisen od
  tega, ali bo sevalna noč, in ta pogoj model na dva dni ujame slabše.
  Če se `previous_dayN` kdaj obnaša drugače, ponovi ta dva testa.
- Model je **poskusen** in tako tudi označen povsod, kjer se prikaže.

## Poskus: ECMWF AIFS kot drugi vhod (`--aifs`)

AIFS je AI model ECMWF, ki ga Windy prikazuje kot 15-dnevni podaljšek modela
ECMWF; prek Open-Meteo je dosegljiv kot `models=ecmwf_aifs025_single`. Na
`/tocnost-napovedi/` teče kot samostojen tekmovalec in tam **izgublja** — pri
maksimalni temperaturi se moti za ±3,0 °C proti ±1,4 °C pri Open-Meteo.

Zanimivo je, **zakaj** izgublja. Napaka je skoraj čista pristranskost, ne
razpršenost (26 dni, julij–avgust 2026):

| | povprečni odklon | razpršenost |
|---|---|---|
| Open-Meteo, Tmax | −1,05 °C | 1,33 °C |
| AIFS, Tmax | −3,02 °C | **1,11 °C** |
| Open-Meteo, Tmin | +1,14 °C | 1,50 °C |
| AIFS, Tmin | +3,20 °C | 1,82 °C |

Mreža 0,25° dnevni razpon stisne za dobrih 6 °C — natanko tista vrsta
sistematičnega premika, ki jo MOS odstrani. Pri Tmax je AIFS iz dneva v dan celo
**bolj dosleden** od Open-Meteo. Zato poskus: AIFS ne kot zamenjava vhoda, ampak
kot dodatne značilke (`AIFS_TEMP_FEATURES`, `AIFS_POP_FEATURES`) — njegova
Tmax/Tmin in razlika do privzetega modela.

Izmerjeno na **istih dnevih** (2025-02-20 → 2026-08-09, presek datumov, isto
izpuščanje celega leta):

| | MTR brez AIFS | MTR z AIFS | |
|---|---|---|---|
| Tmax D+1 | 1,34 °C | 1,30 °C | −3 % |
| Tmax D+2 | 1,77 °C | 1,60 °C | −10 % |
| Tmax D+3 | 1,96 °C | 1,83 °C | −7 % |
| Tmin D+1 | 1,26 °C | 1,16 °C | −8 % |
| Tmin D+2 | 1,43 °C | 1,27 °C | −11 % |
| Tmin D+3 | 1,46 °C | 1,35 °C | −8 % |
| Brier D+1..3 | 0,158 / 0,173 / 0,175 | 0,157 / 0,169 / 0,168 | |

Izboljšanje je majhno, a **dosledno v vseh 12 celicah po letih** — ne šum. Največ
prispeva razlika med modeloma: kadar se AIFS in Open-Meteo razideta, je
negotovost večja.

**Zakaj kljub temu ni vklopljeno.** Arhiv AIFS se začne 2025-02-20, zato se učna
množica skrči z ~930 na ~530 dni. Na tako kratkem oknu se popravek za Tmax ne
posploši — brez cele jeseni in zime v učni množici je osnova na tem oknu celo
slabša od surovega Open-Meteo (−1,2 % pri D+1). Primerjava tistega, kar je
dejansko mogoče objaviti:

| D+1 | Tmax | Tmin |
|---|---|---|
| produkcija (dolgo okno, brez AIFS) | **1,10 °C** | 1,24 °C |
| kratko okno z AIFS | 1,30 °C | **1,16 °C** |

Pri Tmin bi AIFS že zdaj zmagal, pri Tmax pa izguba učnih podatkov odtehta.
Zato ostane produkcija pri MTR v1, poskus pa je ohranjen za ponovitev, ko bo
arhiv AIFS dolg ~3 leta (predvidoma pomlad 2028 za tri cele sezone; smiselno ga
je ponoviti že po naslednji zimi).

Ponovitev:

```
python3 tools/train_recica_mos.py --from 2025-02-20 --report          # osnova
python3 tools/train_recica_mos.py --from 2025-02-20 --aifs --report   # z AIFS
```

Ob vklopu se `uses_aifs` zapiše v `model/recica-mos.json` in
`predict_recica_mos.py` sam pobere še živo napoved AIFS — drugih posegov ni.

## Vzdrževanje

Kar se lahko pokvari:

- **Open-Meteo preimenuje ali umakne spremenljivko** → zajem vrne prazne serije,
  `daily_features()` vrne `None`, učenje javi premalo vzorcev. Popravek:
  uskladi `HOURLY_VARS` v `train_recica_mos.py` (napovedovalnik jih uvozi).
- **`*_previous_dayN` se preneha objavljati** → modela ni več mogoče znova
  naučiti; obstoječi koeficienti delujejo naprej, a se ne osvežujejo.
- **Postaja izpade za dlje časa** → manj učnih vzorcev, veščina pade. Pod 200
  vzorci se vodilni čas sam izpusti.
- **`model/recica-mos.json` se nikoli ne ureja ročno.** Nastane samo iz učenja.

## Zasebnost

Model se uči izključno iz `history.json` (zunanje meritve) in Open-Meteo.
Nobenih notranjih meritev. Datoteka `all_Rečiškapstaja(...).xlsx` ima stolpce
`Indoor` in se v tem cevovodu **ne uporablja**; če bi jo kdaj kdo vključil, mora
te stolpce zavreči.

## Poskusi, ki MTR v1 niso izboljšali (6. 10. 2026)

Vsi so walk-forward po mesecih, okno 2025-10 → 2026-10 (366 dni), primerjava z MTR v1 na istih
dneh, razlika preverjena z uparjenim blokovnim bootstrapom (`tools/ai/eval_significance.py`).
Skripte so v `tools/ai/` in niso v nobenem workflowu.

| Poskus | Rezultat |
|---|---|
| LightGBM nad dnevnim arhivom več modelov (`eval_mtr2.py`) | slabši od v1 (Tmin D+2 1,40 proti 1,27 °C) |
| LightGBM / ridge na značilkah v1 + Tmax/Tmin drugih modelov (`eval_mtr2_hourly.py`) | **Tmax D+2 −0,08 °C, D+3 −0,12 °C resnično** (CI95 brez ničle); Tmax D+1 in vsi Tmin šum |
| Predhodno učenje lokalnega odstopanja na 7 letih ERA5 (`eval_mtr2_models.py`) | brez dobitka (≤ 0,007 °C čez prejšnjo vrstico) |
| Kazalnik zaupanja iz razhajanja modelov (`eval_confidence.py`) | Spearman 0,04–0,19; pri Tmin D+1/D+3 brez učinka → ne objavljaj |
| Verjetnost padavin: LightGBM / povprečje z v1 (`eval_mtr_calibration.py`) | D+1 Brier 0,172 → 0,165; D+2, D+3 brez dobitka |

**Verjetnost zmrzali** (`tools/ai/eval_frost.py`, 366 dni, 99 zmrzalnih noči; P(Tmin ≤ 0 °C) iz normalne aproksimacije, sd iz učne množice × `FROST_SD_K` = 1,15): Brierjeva ocena 0,066–0,077
(po mesecih) proti 0,197 pri klimatologiji. V srednjem območju 30–70 % je zmrzal pogostejša od napovedi. To ni poskus, ki ni uspel, ampak preverjanje vgrajene funkcije (6. 10. 2026).

Edino ponovljivo izboljšanje je več-modelni Tmax pri D+2 in D+3 (~0,1 °C). **Vgrajeno 6. 10. 2026**
kot `--multi-tmax` v `train_recica_mos.py` (glej razdelek spodaj); za tmin ni vklopljeno.
Ko bodo na voljo urni arhivi vseh modelov in dovolj zbranih ansamblov, ponovi `eval_mtr2_models.py`
(značilke HM še niso preizkušene — urni podatki po modelih se zaradi omejitev Open-Meteo niso prenesli).

## `--multi-tmax`: Tmax drugih modelov kot značilke (6. 10. 2026)

Za model tmax se k 16 osnovnim značilkam (in cond/bias, če so vklopljeni) dodajo `MULTI_FEATURES`:
razlika Tmax modelov IFS, GFS, ICON, ARPEGE do privzetega Open-Meteo, razlika njihovega povprečja
in razpršenost vseh vhodov. Vir pri učenju je `data/forecast-archive.csv` (po vodilnem času in
datumu), pri napovedi živi klic Open-Meteo `models=<id>` za vsak model
(`predict_recica_mos.fetch_live_multi`, dnevni ekstrem iz urnih vrednosti po lokalnem času, enako kot
arhiv). Manjkajoč model je nevtralen (razlika 0); pri < 2 modelih za dan se dan preskoči, pri
nobenem dosegljivem pa se napoved ne osveži (stara ostane, kot pri pristranskosti).
Učni vzorci za tmax so omejeni na dneve z arhivom (od 2024-05-26); tmin ostaja pri
prvotnem oknu. Meritev v okviru lastnega walk-forward (`train_recica_mos.py --report`, isto
okno 2024-05-26 → 2026-10-05, `--use-bias-tmin --use-cond-tmin`):

| Tmax | brez | z `--multi-tmax` |
|---|---|---|
| D+1 | 1,11 °C | 1,04 °C |
| D+2 | 1,34 °C | 1,24 °C |
| D+3 | 1,53 °C | 1,40 °C |

`model/recica-mos.json` nosi `uses_multi_features` in `multi_models`; model, naučen brez zastavice,
deluje kot prej. Test: `tools/test_mtr_extras.py`.

## Poskusi 23. 10. 2026: značilke po režimu noči in pas negotovosti

Isti walk-forward po mesecih kot v produkciji (okno 2025-10 → 2026-10, 383 dni, produkcijske zastavice: Tmin
`--use-bias-tmin --use-cond-tmin`, Tmax `--multi-tmax`), uparjen blokovni bootstrap (7-dnevni bloki).
Skripti: `tools/ai/eval_mtr3.py` (značilke), `tools/ai/eval_mtr_sd.py` (sd).

**Značilke: nič ni resnično.** Mehka utež »jasna in mirna noč« (`regime`: utež, utež × razlika temperature
in rosišča, utež × Tmin, utež × tlak), razredna obravnava mokrih dni (`wet`: ure z dežjem, interakcija s
temperaturo), razlika temperatura − rosišče (`dp`) in kombinacija so pri vseh šestih celicah (Tmax/Tmin × D+1..D+3)
v šumu: razlike MAE od −0,023 do +0,013 °C, vsak interval zaupanja zajema 0. Tmin D+1: osnova 1,234,
`regime` 1,231, `dp` 1,234. **Ne dodajaj teh značilk**; ostanek napake ob jasnih nočeh ni linearen v teh
vhodih. Preostane urni model (potrebuje urne meritve, glej `data/hourly-observations.csv`).

**sd po režimu noči: pri Tmax pomaga, pri Tmin ne.** Ena sama sd je pri Tmax preširoka ob jasnih nočeh
(pokritost P10–P90 89–92 % namesto 80 %) in preozka ob oblačnih (74–75 %). Z ločeno sd po razredu
(`night_regime`) je 72–81 % v vseh razredih in logaritemska ocena je pri D+1/D+2/D+3 boljša
(1,739→1,735, 1,897→1,875, 2,017→1,999). Pri Tmin in `p_frost` razlike ni (Brier zmrzali 0,0632 / 0,0631),
zato ostane tam globalna sd. **Vgrajeno**: `residual_sd_by_regime()` v `train_recica_mos.py` zapiše
`residual_sd_regime.tmax` (razred z < 40 dnevi ga nima), `predict_day` ga uporabi za pas na kartici; brez njega
velja globalna sd, stari modeli delujejo nespremenjeno. Pokritost 72 % ob jasnih nočeh pri D+3 je še vedno
pod nominalnimi 80 %: razred ima le 74 dni. Ponovi, ko se nabere več.

## Poskusi 24. 10. 2026: višinski nivoji, sloji oblačnosti, sneg, mejna plast, sonce

Skripti: `tools/ai/fetch_profile_cache.py` (zajem), `tools/ai/eval_mtr4.py` (isti walk-forward po mesecih in
uparjeni blokovni bootstrap kot `eval_mtr3.py`; okno 2025-10 → 2026-10, n = 384 dni na celico).

**Za večino teh spremenljivk pošten arhiv ne obstaja.** Open-Meteo nima `*_previous_dayN` za višinske nivoje
(T925/T850; HTTP 400) ter za oblačnost po slojih, višino snega, vlago tal in mejno plast (same vrednosti `null`,
preverjeno na `historical-forecast-api` in `previous-runs-api`). Dobiti jih je mogoče samo kot zlepljeno serijo
najsvežejšega teka, ki je blizu analize. Zato je eval nad njimi **zgornja meja in ne napoved**. Edino
`sunshine_duration` ima pravi `previous_dayN`.

| kandidat | rezultat |
|---|---|
| `sun` (sončni čas, **prava napoved**) | šum pri vseh šestih celicah (Tmin D+1 celo −0,004, CI [−0,009; −0,000]). **Mrtvo.** |
| `blh` (mejna plast) | šum / Tmin D+2 −0,004. **Mrtvo, tudi kot zgornja meja.** |
| `snow` (višina snega + vlaga tal) | šum povsod; v vzorcu je samo **20 dni s snegom > 1 cm** od 779, torej **ni preizkušljivo**, ne ovrženo. |
| `prof`, `cloud3`, `stab` | dobitek, ki narašča z vodilnim časom (Tmax `prof` 0,03 → 0,17 → 0,30 °C) — podpis uhajanja. |

**Kontrola uhajanja (`ctrl`).** Namesto profila model dobi zlepljeni Tmax/Tmin istega dne iz iste serije
(čisti »nowcast«, brez kakršne koli informacije o profilu). Pri Tmax `ctrl` premaga `prof` v vseh treh vodilnih
časih (0,145 / 0,316 / 0,451 proti 0,030 / 0,168 / 0,301 °C): **dobitek profila pri Tmax je ves razložen z
uhajanjem, dokaza o resnični informaciji ni.** Pri Tmin je `stab` (T925 − T2m ponoči, T850 − T2m podnevi) pri
D+2/D+3 dosegel 0,157/0,166 °C proti `ctrl` 0,223/0,304 — pod stropom uhajanja, zato **ne moremo ločiti**
informacije od uhajanja (pozimi 0,23–0,29 °C, ena zima). To je edini kandidat s fizikalnim razlogom (inverzija).

**Kaj to pomeni.** Brez arhiva napovedi se vprašanje »ali stabilnost iz višinskih nivojev izboljša Tmin« ne da
odločiti. Pošten odgovor zahteva, da od zdaj sproti beležimo prave napovedi izpred 1–3 dni (T925/T850, sloji
oblačnosti, sneg) in ponovimo eval po zimi (ni narejeno; prva prava zima s tem arhivom je 2026/27).
**Ne dodajaj teh značilk v produkcijski model, dokler niso izmerjene na pravih napovedih.**

**Beleženje pravih napovedi teče od 24. 10. 2026** (`tools/log_profile_forecasts.py`, korak v
`test-napovedi-daily.yml`, `continue-on-error`): za D+1..D+3 zapiše dnevne stolpce (`inv_n`, `lapse_d`, `t850_d`,
`w925_n`, sloji oblačnosti, `snow_max`, `soil_mean`, `blh_max`) v `data/profile-forward-log.csv`. Agregacija je ena
funkcija, `daily_columns()`; `eval_mtr4.py` jo uvaža (`groups_from_columns()` preslika stolpce v skupine kandidatov),
tako da učenje in napoved nikoli ne dobita različnih vhodov (preverjeno: izhod za vseh 881 dni enak staremu).
Test: `tools/test_profile_log.py` (v `parity.yml`). Izdaja je ob uri teka workflowa (GitHubov cron zamuja ure), zato je
lahko naslednji tek modela že vključen — razlika do arhiva `previous_dayN`, ki jo je treba imeti v mislih.
**Še ni narejeno:** eval, ki bere ta dnevnik (potrebuje meritve IREICA1 za iste dneve, `build_samples`); smiselno ga je
napisati po zimi 2026/27, ko bo vsaj ~120 zimskih dni. Do takrat ne objavljaj nobene številke o koristi profila.

## Dnevnik živih osvežitev (24. 10. 2026)

Model je naučen na jutranjem zajemu D+1; kartice pa od 23. 10. berejo živo osvežitev (4 termini na dan), katere točnosti
nismo merili. `predict_recica_mos.py --live` zato vsako osvežitev doda v `data/mtr-live-log.csv` (na semafor ne gre, ta
še naprej meri zamrznjeno jutranjo napoved). `tools/ai/eval_live_refresh.py` združi dnevnik z meritvijo in zamrznjeno
napovedjo iz `forecast_verification.json` ter za vsak razred `hours_before` izpiše MAE in uparjeno razliko z blokovnim
bootstrapom. **Rezultata še ni**: potrebuje vsaj 20 razrešenih dni na razred (~3 tedne). Pozor na razred »že teče«:
osvežitev ob 22:40 UTC je že po lokalni polnoči in vključuje del dneva, zato ni poštena primerjava z jutranjo.

## Poskus 24. 10. 2026: utež novejših dni

Skripta: `tools/ai/eval_mtr5_recency.py` (isti walk-forward po mesecih, produkcijske zastavice, uparjen blokovni bootstrap
kot `eval_mtr3.py`; okno 2025-10 → 2026-10, n = 384 dni na celico, **pravi** `previous_dayN`, brez uhajanja). Vprašanje: ali se
nočni/dnevni ostanek skozi leta premika (rast drevja, gradnja, staranje senzorjev), tako da so starejši dnevi slabši učitelj?
Utež dneva `0,5 ** (starost / polčas)`; lambda iz notranje validacije, ne popravljena za uteži.

| polčas | Tmax D+1/D+2/D+3 | Tmin D+1/D+2/D+3 |
|---|---|---|
| 365 dni | šum / šum / šum | šum / **slabše** / šum (−0,015 °C) |
| 180 dni | šum / šum / slabše | šum / slabše / slabše |
| 90 dni | **slabše** (−0,06…−0,09 °C) pri vseh | šum / slabše / slabše (−0,09 °C) |

**Brez dobitka pri nobenem polčasu.** Krajši polčas je dosledno slabši, ker utež skrči efektivno učno množico (~900 dni), preden
bi premik karkoli prinesel. Dokaza za drift ni; **MTR ostane pri enakomernih utežeh**. Če se po dveh letih meritev (2027) pokaže
razlika v povprečnem ostanku med letoma, poskus ponovi.

## Poskus 24. 10. 2026: krčenje popravka po režimu noči

Skripta: `tools/ai/eval_mtr6_shrink.py`. Ideja iz `/trendi/`: v dnevih »vmes« je Tmin slabši od Open-Meteo, zato popravek tam
škodi; namesto značilk (te so 23. 10. padle v šum) popravek množimo z `w`: `pred' = om + w · (pred − om)`. `w` po `night_regime`
(`clear_calm`/`overcast`/`mixed`, izračunan iz **napovedane** oblačnosti in vetra, torej brez uhajanja) se uči ločeno in pošteno:
walk-forward po mesecih od 2025-04, `w` za testni mesec je tisti iz mreže 0,0…1,2, ki minimizira MAE na preteklih izven-vzorčnih
napovedih (razred z < 30 dnevi dobi 1,0). Okno 2025-10 → 2026-10, n = 384 dni, pravi `previous_dayN`, produkcijske zastavice.

| | Tmax D+1/D+2/D+3 | Tmin D+1/D+2/D+3 |
|---|---|---|
| razlika MAE (osnova − krčenje) | −0,023 (**slabše**) / −0,008 / −0,023 (šum) | +0,004 / −0,021 / −0,013 (šum) |

**Brez dobitka in brez razloga zanj.** Naučeni `w` je skoraj povsod **1,0–1,2, ne pod 1**: popravek MTR v nobenem režimu ni preveč
močan, če kaj, je (zaradi grebenske regularizacije) rahlo prešibak. Zato krčenje nikjer ne pomaga, pri Tmax D+1 je celo značilno
slabše. Tudi razred »mixed« pri Tmin ima `w` ≈ 1,0. Rezultat »v ›vmes‹ je Tmin slabši od Open-Meteo« iz `/trendi/` je torej
**lastnost teh dni (večja nepredvidljivost obeh virov), ne napačen popravek**; krčenje ga ne reši. Povečanje (`w > 1`) tudi ne
izboljša (diff negativen), ker so ocene `w` med meseci šumne. **MTR ostane brez krčenja.**

## Poskus 24. 10. 2026: MOS za veter in sunke v dolini

Skripti: `tools/ai/fetch_wind_cache.py` (sunki in smer, **pravi** `wind_gusts_10m_previous_dayN`), `tools/ai/eval_mtr7_wind.py`.
Cilja iz `history.json` (IREICA1, km/h): `windspeedAvg` (dnevno povprečje, proti Open-Meteo povprečju `wind_speed_10m`) in
`windgustHigh` (dnevni največji sunek, proti največjemu modelskemu sunku). Isti walk-forward po mesecih in uparjeni blokovni
bootstrap kot `eval_mtr3.py`, okno 2025-10 → 2026-10, n = 384 dni. Model v `log1p` prostoru (veter je asimetričen), ocena v km/h.

**Diagnostika:** postaja stoji na zavetrnem dnu doline. Na 877 dneh je povprečni veter postaje 2,22 km/h proti 4,44 km/h pri
Open-Meteo (**razmerje 0,50**, korelacija 0,75); največji sunek postaje je 18,0 km/h, največji modelski *veter* pa le 10,1 km/h.

| MAE (km/h) | surov OM | skala (mediana razmerja) | log-linearno (1 značilka) | MOS |
|---|---|---|---|---|
| povprečni veter D+1 / D+2 / D+3 | 2,16 / 2,71 / 2,74 | 0,57 / 0,58 / 0,60 | 0,57 / 0,58 / 0,61 | 0,53 / 0,58 / 0,60 |
| največji sunek D+1 / D+2 / D+3 | 7,15 / 8,36 / 8,51 | 4,72 / 4,89 / 4,80 | 4,34 / 4,75 / 4,69 | **3,93 / 4,44 / 4,57** |

- **Povprečni veter: ves dobitek je v skali.** Surov model ima pristranskost +2,1 do +2,7 km/h; že množenje z mediano razmerja jo odpravi
  (MAE −74 %). Polni MOS ni značilno boljši ne od skale ne od log-linearne osnove pri nobenem vodilnem času.
- **Sunki: MOS doda majhen, a pravi dobitek** pri D+1 (−0,41 km/h proti log-linearni, CI [+0,06; +0,79], proti skali −0,80) in D+2
  (−0,31 km/h, CI [+0,03; +0,60]); pri D+3 šum. Skupaj proti surovemu modelu je MAE sunkov 45 % manjša pri D+1.
- Samo skala je torej dovolj za povprečni veter; za sunke se nekaj dobi tudi iz značilk (hitrost po delih dneva, smer, oblačnost, sevanje, tlak).

**Vgrajeno 24. 10. 2026 (po odločitvi Filipa):** veter in sunki so del MTR.
- **Učenje** (`train_recica_mos.py`): povprečni veter = Open-Meteo × skala (mediana razmerja postaja/model, `wind.mean.ratio`; ridge
  ni značilno boljši), sunki = ridge v `log1p` prostoru z 15 značilkami (`WIND_FEATURES`, `wind.gust.coefficients`). Sunki se
  zapišejo samo, če so v walk-forward boljši od surovega Open-Meteo. Veščina je v `leads.<N>.wind.<mean|gust>.skill`
  (MAE surov / skala / model, pristranskost). Zajem sunkov in smeri je **ločen** od `HOURLY_VARS` (`WIND_EXTRA_VARS`, lasten ključ
  `wind<N>:…` v predpomnilniku): temperaturni model in njegov zajem se nista spremenila, neuspešen zajem vetra izpusti samo veter.
- **Stolpci** gradi ena funkcija, `wind_columns()` + `wind_vector()` (isto načelo kot `daily_features`); uvaža jo napovedovalnik
  in `tools/ai/eval_mtr7_wind.py` (enakost z evalom preverjena na 2643 vektorjih).
- **Napoved** (`predict_recica_mos.py`): živi klic doda `WIND_EXTRA_VARS` samo, kadar ima model veter (isti klic, brez nove
  zahteve); polja `wind`, `gust`, `om_wind`, `om_gust`, `gust_mae`, `gust_mae_om` v `napoved-modela.json` in živi različici
  (`None`, kadar jih ni). **Na semafor in v `forecast_verification.json` ne gre**: veter tam ni merjen.
- **Kartica**: `renderMtrWind()` (`#mos-wind`, samo polna kartica) — vrstica na dan »veter ~1, sunki do 11 km/h« z napisom
  **»umerjeno na postajo«**, surov Open-Meteo ob strani in napaka sunkov. Skrita, kadar polj ni.
- Test: `tools/test_mtr_wind.py` (v `parity.yml`). **Veter zaživi šele po ponovnem učenju** (`mos-train.yml`, ročno ali 1. v mesecu):
  do takrat model v `model/recica-mos.json` nima `wind` in kartica je skrita.

## Poskusi 2. 11. 2026: izbirnik modela po meteoblue mLM in zasidranje ur na meritev

Povod: meteoblue Learning MultiModel ([mLM](https://content.meteoblue.com/en/research-education/specifications/data-sources/post-processing/meteoblue-learning-multimodel-mlm/))
iz skupine modelov izbere tistega, ki je najbolje simuliral zadnje meritve, in nadaljuje z njim. Njihova navedba (september–oktober 2018,
več kot 30 000 postaj po svetu): napaka temperature 1,2 K pri 24 h in 2,0 K pri 6 dneh, 0,8 K bolje kot surovi modeli. Veljavno samo za temperaturo, rosišče in veter.
Ta številka za Rečico nič ne pove (drugo obdobje, globalno povprečje, drug nabor modelov), zato smo idejo preizkusili na lastnih podatkih.

**Izbirnik na IREICA1** (`tools/ai/eval_selector.py`, brez omrežja; `data/forecast-archive.csv` + `history.json`, dnevi `station`/`wu`, pravi `previous_dayN`).
Napoved vodilnega časa L za dan D je izdana na D−L, zato okno napak seže do D−L−1. Modeli: IFS, GFS, ICON, ARPEGE; okno 2025-10 → 2026-10, n = 392 dni, uparjen 7-dnevni blokovni bootstrap.
MAE v °C (MTR je iz tega dokumenta, drugo obdobje in drugi dnevi, zato **samo za red velikosti**, ne uparjeno):

| | fiksni najboljši (ICON) | izbirnik 7 d | izbirnik 30 d | izbirnik 30 d + popravek | povprečje + popravek 30 d | MTR |
|---|---|---|---|---|---|---|
| Tmax D+1 | 1,39 | 1,50 (slabše) | 1,46 (slabše) | 1,30 (šum) | 1,25 (boljše) | 1,04 |
| Tmin D+1 | 1,53 | 1,64 (slabše) | 1,59 (šum) | 1,41 (šum) | 1,65 (šum) | 1,24 |
| Tmax D+2 | 1,75 | 1,89 (slabše) | 1,83 (šum) | 1,53 (boljše) | 1,45 (boljše) | 1,24 |
| Tmin D+2 | 2,15 | 2,23 (šum) | 2,20 (šum) | 1,74 (boljše) | 1,82 (boljše) | 1,33 |
| Tmax D+3 | 1,89 | 2,01 (slabše) | 1,85 (šum) | 1,70 (šum) | 1,58 (boljše) | 1,40 |
| Tmin D+3 | 2,22 | 2,34 (slabše) | 2,25 (šum) | 1,87 (boljše) | 1,89 (boljše) | 1,44 |

- **Čisti izbor modela ne pomaga.** Model, ki je bil v zadnjih 3–30 dneh najboljši, ni boljši napovednik jutrišnjega kot model, ki je bil najboljši na vseh dosedanjih dneh (ICON). Pri Tmax D+1 je celo značilno slabši pri vseh štirih oknih (3, 7, 14, 30 dni; celotno obdobje od 2024-07, n = 849).
  Uteženo povprečje po 1/MAE je še slabše. Uspešnost modelov se čez dneve ne ohranja dovolj, da bi se izbira splačala.
- **Koristi popravek, ne izbira.** Ko izbranemu modelu odštejemo njegovo povprečno napako v oknu (`sel30+bc`) ali odštejemo napako povprečja štirih modelov (`mean4+bc30`), se MAE zmanjša za 0,2–0,4 °C pri D+2 in D+3 (interval zaupanja ne zajema 0) in za 0,15 °C pri Tmax D+1.
  To je ista informacija kot `err_lag1/ma3/ma7` v MTR (`build_bias_series`), ki jo ima MTR že vgrajeno.
- **MTR je pri vsaki celici boljši od vseh variant** (1,04 proti 1,25 pri Tmax D+1; 1,33 proti 1,74 pri Tmin D+2). Uparjene primerjave nismo naredili (zahteva urni predpomnilnik Open-Meteo, v peskovniku ni omrežja); razlika je tolikšna, da za MTR ni mogoče trditi, da bi izbirnik karkoli dodal.
- **Sklep: izbirnika ne uvajamo.** Ostane merilo, ki ga lahko ponovimo (`python3 tools/ai/eval_selector.py 2025-10-01`).

**Zasidranje napovedi ur na zadnjo meritev** (`anchorHours()` v `app.js`, preizkus `tools/test_anchor.py`, mutacije v `mutation_check.py`). To je tisti del mLM, ki ga imamo za koristen: napoved izhaja iz trenutne meritve.
Krivulja v junaški kartici je prej povezala izmerjene zadnje ure z modelskimi vrednostmi in skočila, če se je model ob »zdaj« razlikoval od postaje. Zdaj se razlika meritev − model ob »zdaj«
(model interpoliran med urama) prišteje naslednjim uram in linearno izzveni v `ANCHOR_HOURS` = 6 urah, omejena na ±`ANCHOR_MAX_C` = 4 °C; meritev, starejša od 30 min, ne zasidra ničesar.

- Velja **samo** za krivuljo in drsnik na junaški kartici (`drawHeroSparkline()`, `_fcSliderUpdate()`). Obeti, ploščice »hitra vprašanja« (zmrzal, vročina), stavek »Danes« in MTR berejo nespremenjeno modelsko napoved (`_forecastHours[].temp`): tam ura ni pomembna toliko kot ekstrem.
- **Čas izzvenevanja (6 h) je prevzet s Črnivca** (`NEXT_BIAS_HOURS`), kjer ni bil izmerjen; na Rečici je prvič izmerjen 3. 11. 2026 (spodaj). Pošten urni arhiv napovedi, izdanih »pred nekaj urami«, ne obstaja.
  `tools/ai/eval_anchor.py` oceni obstojnost napake po urah iz napovedi `previous_day1` proti `data/hourly-observations.csv` (ocena iz sintetičnih podatkov je preverjena: iz AR(1) z φ = 0,85 dobi w_k = 0,85^k).
  Potrebuje omrežje (Open-Meteo, ni v peskovniku): poganja ga delovni tok `mtr-anchor-eval.yml` (ročni zagon na GitHubovem tekaču, rezultat v povzetku teka, nič se ne zapiše v repozitorij) ali ga poženi doma, in šele nato spremeni `ANCHOR_HOURS`. Napaka napovedi izpred dneva ni enaka napaki napovedi, izdane pred nekaj urami, zato je rezultat ocena zgornje meje obstojnosti.

**Prvi rezultat (3. 11. 2026, `mtr-anchor-eval.yml`, run 41604153367)**: okno 13. 7.–1. 11. 2026, napoved D+1, 2611 ur s parom napak (~108 dni, poletje in jesen, en kraj).
Optimalna utež napake `w_k` (najmanjši kvadrati skozi izhodišče): k = 1: 0,88; 2: 0,75; 3: 0,62; 4: 0,52; 5: 0,43; 6: 0,34; 7: 0,27; 8: 0,21; 9: 0,17; 10: 0,15; 11 in 12: 0,14.
Povprečna MAE čez k = 1…12 (°C): brez zasidranja 1,690; linearno čez 3 h 1,592; čez 6 h 1,518; čez 9 h 1,500; čez 12 h 1,513; optimalna `w_k` 1,503.
- Zasidranje pomaga: že 6 h odpravi okoli 0,17 °C od 0,19 °C, ki jih je mogoče pridobiti.
- Izmerjena krivulja izzveni počasneje od 6 h; najbližja linearna oblika je 9 h (uteži 0,89; 0,78; 0,67; 0,56; 0,44; 0,33; 0,22 proti izmerjenim). Razlika 6 h proti 9 h je **0,018 °C** povprečne MAE, v mejah, ki jih ~108 dni iz ene sezone ne loči.
- Ostanek `w_k` ≈ 0,14 čez 10 h je trajna dnevna pristranskost, ki je nobena od linearnih oblik ne zajame.
- **`ANCHOR_HOURS` ostaja 6.** Ponovi po zimi 2026/27 (inverzije trajajo dlje, pričakovano je počasnejše izzvenevanje); šele takrat razmisli o 9 h.
- Ni na semaforju in ni vpisano nikamor kot točnost: je prikaz.

## MTR sneg (proksi), 9. 11. 2026

**Kaj je.** Verjetnost »snežnega dne« na Rečici za D+1..D+5. **Postaja snega ne meri**, zato je cilj proksi:
padavine ≥ 0,2 mm IN dnevno povprečje temperature zraka ≤ 1,0 °C (»mokri hladni dan«). Dež pri 1 °C in sneg pri 2 °C
proksi zgreši; model ne napoveduje debeline snega in ne ali sneg obleži. Definicija je na enem mestu
(`train_sneg_mos.is_snow_day`), prag 1,0 °C je izbira (občutljivost 0,5 / 1,5 °C v `tools/ai/eval_sneg.py`: skill podoben).

**Model.** Ločena logistična regresija (L2) za vsak vodilni čas na treh značilkah iz štirih modelov arhiva
napovedi (best_match, IFS, GFS, ICON; vsaj 3): povprečje (Tmax+Tmin)/2, log1p(povprečne padavine) in
temperatura × delež modelov z dežjem. Nato kalibracijska premica na izpuščenih zimah (b ≈ 0,7–0,77, ker je surov logit
preveč samozavesten). Skripti: `tools/train_sneg_mos.py` (učenje, offline), `predict_sneg_mos.py` (živo),
`verify_sneg.py` (preverjanje naprej), `sneg-forecast.yml` (4 termini/dan). Model: `model/sneg-mos.json`.

**Rezultat na arhivu** (izpuščanje cele zime; 459 dni, 39 dogodkov, zime 2024/25, 2025/26 in jesen 2026):
Brierjev skill proti klimatologiji +0,20 / +0,17 / +0,15 / +0,12 / +0,11 (D+1..D+5); AUC 0,87 / 0,86 / 0,85 / 0,83 / 0,80. Surov best_match z
enostavnim pragom skoraj brez veščine (+0,07 / +0,01 / −0,01 / −0,07 / −0,20). D+6 (skill +0,12) ni boljši od D+5 in ga ni. **Opozorila:** (1) 39 dogodkov, dve in pol zime: razlike
med variantami so znotraj šuma; (2) obliko (interakcija) sem izbral med petimi variantami, dobitek +0,02..0,04 skilla;
(3) kalibracija je prilagojena na istih OOF napovedih, zato je skill rahlo optimističen; (4) resnica je odvisna od
iste temperature, ki jo model napoveduje (skupaj z padavinami je to vse, kar »sneg« tu pomeni).

**Pošteno preverjanje je naprej v času.** Vsaka živa osvežitev gre v `data/sneg-forward-log.csv`, `verify_sneg.py`
pa za vsak ciljni dan vzame najzgodnejšo izdajo v razredu vodilnega časa (model je učen na previous_dayN) in zapiše
`data/sneg-verification.json`. Pod 15 dogodki na vodilni čas je rezultat zgoden in se ne tolmači.

**Prikaz.** Kartica `#snow-card` na naslovnici (Filipova odločitev 9. 11. 2026: takoj, z oznako »poskusno« in opombo o proksiju). Zgodbe in FB/IG objave ni.

**Še ni narejeno / odprto.** Prava resnica bi izboljšala vse: urni zapis postaje z mokrim termometrom
(`data/hourly-observations.csv` teče od julija 2026, to bo prva zima), ARSO snežne meritve, poročila obiskovalcev
(`snezi`). Višinski podatki (meja sneženja, T850) niso vključeni: za njih ni arhiva napovedi (glej poskuse 24. 10.).
Količine snega (cm) ni; 1 mm ≈ 1 cm (10:1) v `winter_engine.py` ostaja ločena, nepreverjena ocena.

### Zunanji viri resnice za sneg: kaj ARSO da in česa ne (9. 11. 2026)

Preverjeno, ali ARSO-va gradiva dajo opazovan sneg za dolino (da bi proksi nadomestili s pravo resnico). **Ne dajo.**

- **Povezava `meteo.arso.gov.si/met/sl/agromet/period/snow/`** so *normale* 1971–2000 (dni s snežno odejo ≥ 1 cm ob 7. uri in največja debelina po mesecih, ~35 postaj), ne tekoče meritve. Najbližji postaji Rečici (366 m)
  sta Velenje (390 m) in Celje (241 m); Mozirja ni. Dni s snežno odejo na leto: Celje 47, Velenje 43, Šmartno pri Slovenj Gradcu 74; po mesecih (nov–apr) Celje 5/12/15/11/5/1, Velenje 4/9/14/10/5/1.
- **Zimska podnebna poročila 2022–2026** (PDF, ARSO) so besedilna: kvalitativne ocene snega (zime 2021/22 do 2025/26 so po nižinah vse skromne s snegom; 2025/26: Ljubljana 10 dni s snežno odejo proti normali 32, severovzhod 25–45 dni) in
  nobene tabele po postajah. Za proksi in kartico niso uporabna kot podatek, samo kot kontekst.
- **Primerjava velikosti reda** (ni validacija): proksi (padavine ≥ 0,2 mm in T povp. ≤ 1 °C) da na Rečici v sedmih zimah povprečno 21 dni na zimo (nov 2,1; dec 9,1; jan 7,4; feb 1,4; mar 0,7; apr 0,3), ARSO-va normala za dni s snežno
  odejo je 43–47. To sta različni količini (snežna odeja vztraja še dneve po sneženju; proksi šteje samo dneve s padavinami) in različni obdobji (1971–2000 proti 2019–2026, ko se je zima po poročilih ogrela za ~1,5–3 °C).
  Oblika ujame december/januar kot vrh; februar je v zadnjih zimah dosti redkejši kot v normalah (februar 2026 je bil 6. najtoplejši od 1950).
- **Če se ARSO normale kdaj pokažejo na strani**, je obvezna navedba »Vir: Agencija Republike Slovenije za okolje« (glej razdelek o navedbi vira ARSO v CLAUDE.md); vrednosti so prepisane s posnetka zaslona, ne iz strojno berljivega vira.
- **Pregled ARSO arhiva v GitHub Actions (9. 11. 2026, `tools/arso_snow_stations.py`, `arso-snow-stations.yml`, podatki v `data/arso-sneg-postaje/`).**
  `meteo.arso.gov.si` je iz Actions dosegljiv. **Seznama postaj arhiva nisem našel** (`locations.xml` vrne 500, podatkovni vir `archive_si.xml` je v knjižnici aplikacije sestavljen dinamično); `webmet/archive/data.xml` pa sprejme več ID-jev hkrati in vrne
  samo vrednosti (padavine, višina odeje, novi sneg), brez imena in koordinat. Zato je lokacija določena iz podatkov: skeniranje ID-jev 1–5500 (74 postaj z zimskimi podatki) in korelacija dnevnih padavin z IREICA1 (nov.–mar. 2024/25).
  **Imen in lokacij teh postaj ne poznam**; najboljša korelacija je le r = 0,71 (sosednja postaja bi imela ~0,8–0,9), torej nobena ni gotovo blizu Rečice. Pet postaj ima neprekinjen zapis snega 2020–2025: ID 1651, 1652, 1801, 3002, 3152.
- **Rezultat (opazovan novi sneg ≥ 1 cm proti proksiju na Rečici, nov.–apr., 1082 dni, 5 postaj, isti dan):** proksi (T ≤ 1 °C, P ≥ 0,2 mm) ima F1 = 0,23 (natančnost 0,14, priklic 0,61); najboljši prag je **T ≤ 0,5 °C in P ≥ 1 mm** (F1 0,32, natančnost 0,26, priklic 0,41).
  Torej proksi **precenjuje dneve z merljivim snegom 3–7-krat** (vključi tudi dež s snegom in sneg < 1 cm), na vsaki izmed petih postaj je optimalni prag T ≤ 0–1 °C, nikjer višji. Sezonska vsota novega snega: postaje 7–72 cm (povprečje 2020/21–2025/26: 25, 72, 22, 14, 7 cm), proksi na Rečici ~75 cm (padavine na proksi dneh pri 10:1),
  torej primerljivo samo z najbolj zasneženo postajo (1652), drugje je proksi višji. **Izjava na kartici »sneg v dolini« velja torej kot zgornja meja možnosti sneženja, ne kot verjetnost ≥ 1 cm.** Opozorilo: postaje niso na Rečici, nepoznana višina in lokacija mešata napako proksija z razliko v legi.
- **Naslednji koraki (ni narejeno):** (1) ponovno učenje modela na strožjem proksiju (T ≤ 0,5 °C, P ≥ 1 mm) ali neposredno na opazovanem novem snegu ≥ 1 cm; (2) ugotoviti imena/lokacije ID-jev (npr. s primerjavo z urnimi podatki sosednjih postaj ali ročno prek aplikacije arhiva) in izbrati postajo v Zg. Savinjski dolini;
  (3) višina postaj (ni v odgovoru `data.xml`). Navedba vira pri vsakem javnem prikazu: »Vir: Agencija Republike Slovenije za okolje«.

### MTR sneg v0.3: kalibracija na opazovan sneg (9. 11. 2026)

Po pregledu ARSO arhiva (zgoraj) je proksi precenjeval dneve z merljivim snegom 3–7×. **Strožji proksi (T ≤ 0,5 °C, P ≥ 1 mm; F1 0,32) ima v arhivu napovedi (maj 2024–nov 2026) samo 8 dogodkov**, (T ≤ 0,5, P ≥ 0,5) 12: premalo za učenje modela po vodilnih časih.
Zato osnovni model (proksi T ≤ 1 °C, P ≥ 0,2 mm, 39 dogodkov) ostane in dobi **drugi sloj**: `p_snow = sigmoid(a + z)`, kjer je z surov logit osnovnega modela, `a` pa naučen na parih (dan, postaja) z opazovanim novim snegom ≥ 1 cm na petih ARSO postajah
(2162 parov, 34 dogodkov, delež 1,6 %; a ≈ −2,4..−2,7).

| vodilni čas | skill (zima izpuščena) intercept | skill prosta (a, b) | AUC intercept |
|---|---|---|---|
| D+1 | +0,04 | −0,11 | 0,92 |
| D+2 | +0,21 | +0,17 | 0,92 |
| D+3 | +0,08 | −0,04 | 0,90 |
| D+4 | +0,24 | +0,19 | 0,92 |
| D+5 | +0,16 | +0,06 | 0,90 |

Zato samo intercept (b = 1). **Opozorila:** dve zimi (2024/25, 2025/26), 34 dogodkov, izpuščanje zime ima torej dva pregiba; postaje so izbrane po korelaciji padavin (r ≤ 0,71) in niso nujno v dolini; opazovanje je jutranji odčitek ob 7. uri istega dne
(poravnava »isti dan« je bila boljša od »dan prej«); preverjanje je znotraj istih zim (kalibracija je prilagojena tem podatkom). Tipični izhodi: hladen mokri dan (T −1 °C, 6 mm) D+1: proksi 68 %, merljiv sneg 25 %; rahlo nad ničlo (1,5 °C, 3 mm): 19 % in 2 %;
suh mraz: 36 % in 5 % (padavine v osnovnem modelu premalo dušijo suhe dni: znana slabost).
**Kartica pokaže `p_snow`.** Ker je ob napovedi za 10.–14. 11. (dež do petka, sobota T povp. 3,8 °C in < 1 mm) vsak dan pod 5 %, piše »merljiv sneg v okolici ni verjeten«; model ne vidi prehoda na sneg ob koncu dežja (dnevno povprečje), ki ga omenja članek.
**Še ni narejeno:** imena in višine ID-jev; učenje neposredno na opazovanju po vodilnih časih (potrebuje več zim); sveže ARSO serije za preverjanje `p_snow` naprej; urna ločljivost (prehod dež → sneg).

### MTR sneg v0.4: preslikava meritev v sneg na imenovani postaji (9. 11. 2026)

**Kaj se je spremenilo.** Filip je iz ARSO arhiva izvozil dnevne serije (višina odeje, novi sneg) za Gornji Grad (ID 1748), Radegundo (1747), Luče (1749), Solčavo (1750) in Gomilsko (3145), od 1. 9. 2019. Doslej (v0.3) smo ciljali »tipično od petih postaj« brez znanih imen, kalibracija pa je bila prilagojena na ~2 zimi arhiva napovedi (34 dogodkov). Zdaj so postaje imenovane in opazovanj je sedem zim, zato ima v0.4 drugačno zasnovo (perfect-prognosis): preslikavo (T povp., padavine na Rečici) → »nov sneg ≥ 1 cm na postaji« naučimo na VSEH zimah, v živo pa ji podamo napovedane vhode.

**Podatki.** Dni z ≥ 1 cm novega snega (sezona oktober–april, 2019/20–2025/26): Gornji Grad 52, Luče 74, Solčava 72, Radegunda 106, Gomilsko 40. **Popravek 2. 1. 2027: naslednja trditev je bila napačna, glej v0.6.** Datum v arhivu je dan, ko je sneg padel (odčitek ob 7. uri naslednjega dne je pripisan prejšnjemu): proksi na isti datum zadene 38 od 52 dogodkov v Gornjem Gradu, na D−1 26, na D+1 34. Od 148 proksi dni (padavine ≥ 0,2 mm, T povp. ≤ 1 °C) jih ima ≥ 1 cm novega snega v Gornjem Gradu 38 (26 %), v Radegundi 57 (39 %): proksi precenjuje 2,5–4×.

**Preverjanje.** Za vsako izpuščeno zimo (2024/25, 2025/26 imata arhiv napovedi) se preslikava nauči na opazovanjih OSTALIH zim in napove sneg iz NAPOVEDANIH vhodov (štirje modeli, vodilni čas D+1..D+5); skill je Brier proti pogostosti snega v učnih zimah. Primerjava s staro kalibracijo proksija na istih dneh (Gornji Grad, brez krčenja): intercept-kalibracija +0,09 / +0,04 / −0,02 (D+1..D+3) proti +0,31 / +0,35 / +0,22 pri preslikavi. Razlog je statističen: preslikava uporablja 52 dogodkov namesto 10, kalibracija pa le dogodke iz arhiva napovedi.

| Gornji Grad (10 dogodkov v dveh zimah) | D+1 | D+2 | D+3 | D+4 | D+5 |
| --- | --- | --- | --- | --- | --- |
| skill brez krčenja | +0,31 | +0,35 | +0,22 | +0,23 | +0,08 |
| skill s krčenjem (v0.4) | +0,27 | +0,27 | +0,21 | +0,24 | +0,21 |
| AUC (s krčenjem) | 0,98 | 0,98 | 0,97 | 0,96 | 0,96 |

Luče (14 dogodkov), Radegunda (21) in Solčava (13) dajo s krčenjem +0,19..+0,28 pri vseh petih vodilnih časih (D+5: +0,18..+0,26); AUC 0,92–0,97. Med postajami razlike niso statistično razločljive (10–21 dogodkov).

**Krčenje proti klimatologiji.** Preslikava ne ve, da napovedi z vodilnim časom izgubljajo zanesljivost, zato je bil `p_snow` pri enakih vhodih enak za vse vodilne čase. Zanesljivost po razredih (štiri postaje skupaj, ki so korelirane, dve zimi): pri D+5 je bil razred napovedi ≥ 0,5 napovedan v povprečju 0,77, dejansko pa 0,44 (n = 34); pri D+1 0,73 proti 0,67 (n = 18). Logit se zato skrči proti pogostosti snega na postaji z naklonom kalibracije osnovnega modela za isti vodilni čas (0,64–0,77; ta naklon se je naučil na proksiju, ne na snegu, torej ni dodatna prostost glede na sneg). Posledica: D+5 +0,17 → +0,23 (vse štiri postaje), razred ≥ 0,5 se ujame (0,64 proti 0,71, n = 14); D+1 izgubi 0,03 (znotraj šuma, dogodkov je 10).

**Popravek krčenja (v0.5, 25. 11. 2026).** Za jutri (26. 11.) je kartica kazala 27 %, čeprav so vsi determinski modeli (razen ARPEGE) in ansambel (92/143 članov ≥ 1 cm na Rečici) napovedovali sneg do nižin. Vzrok ni vhod, ampak krčenje: pri T povp. 1,6 °C, 21 mm in vseh modelih mokrih je neskrčen logit 0,46, krčenje s 0,742 ga je spustilo na 0,27. Naklon 0,64–0,77 je bil iz proksija (ostra meja T ≤ 1 °C, občutljiva na napake napovedi), ne iz snega. Na napovedanih vhodih (štiri postaje, zima izpuščena) je pooled Brier brez krčenja najboljši pri D+1 in D+2 (skill +0,27/+0,32 proti +0,24/+0,25 s starim krčenjem), pri D+3 in D+4 je optimum 0,9, pri D+5 0,7; srednja napoved je pri D+1 brez krčenja že enaka dejanski pogostosti (0,020 proti 0,022 v Gornjem Gradu). Shrink zdaj izbere `fit_obs_shrink()` (mreža, en parameter na vodilni čas). Opozorila: dogodkov je 10 (Gornji Grad) oz. 14–21 (ostale), razlike pri D+1/D+2 so znotraj šuma, a gredo vse v isto smer pri vseh štirih postajah; jasnih scenarijev (hladno, 20+ mm, vsi modeli enotni) je v učni množici malo, zato ostaja 45 % še vedno pod ansamblom (64 % ≥ 1 cm na Rečici, mediana 10,8 cm): ansambel sneg računa iz fizike padavinske faze, naš model samo iz dnevnega povprečja temperature in vsote padavin. **Ni narejeno:** značilka najvišje temperature dneva (na opazovanjih, zima izpuščena, +0,01…+0,04 skilla pri vseh štirih postajah, jutri bi dala 0,52–0,54 brez krčenja; na napovedanih vhodih dveh zim razlika ni razločljiva) in mešanje z ansamblom (ni arhiva za kalibracijo).

**Omejitve (ne tolmači preveč).** (1) Dve zimi napovedanih vhodov in 10 dogodkov v Gornjem Gradu: skill ima velik interval, zanesljivost po razredih pri visokih verjetnostih je ocena na 14–34 primerih. (2) Preslikava predpostavlja, da so napovedani vhodi podobni meritvam; ansambel štirih modelov je za dolino v povprečju (Tmax pod, Tmin nad meritvijo) pristranski in to krčenje le delno popravi. (3) Zima za učenje in preverjanje deli iste postaje (nepodvojena enota je zima, ne dan). (4) Gornji Grad (428 m) ni Rečica (366 m): verjetnost velja za njegovo lego. (5) Preverjanje naprej v času (`verify_sneg.py`, ključ `snow`) še nima podatkov; do prvih 15 dogodkov na vodilni čas ne trdi nič.

**Česa nismo naredili.** Dvoparametrična kalibracija (a, b) na snegu ostaja nestabilna (glej v0.3). Nismo dodajali višine, vlage tal ali Open-Meteo `snowfall` (zadnje: poskus spodaj). Živi vir `snow` (ARSO `observationAms`, polje višine odeje za avtomatske postaje) se beleži (`data/arso-snow-live.csv`), a v model in preverjanje še ne vstopa.

### MTR sneg v0.6: pravi dan in soglasje modelov (2. 1. 2027)

Povod (Filip): kartica je za Gornji Grad 1. 1. 2027 kazala 15–25 %, čeprav so domala vsi modeli napovedovali sneg (sobota 2. 1.: čez dan 5 °C, zvečer fronta, 1 °C in okoli 25 mm).

**Napaka: dan je bil zamaknjen.** ARSO novi sneg in padavine vodi pod datumom jutranjega odčitka (ob 7.00). Padavine Gornjega Grada se z IREICA1 ujemajo s korelacijo 0,75 za dan prej in 0,43 za isti dan (Luče 0,71 in 0,45). Do v0.5 smo jih učili na istem datumu, zato je sneg sobotnega večera štel k nedelji. Kartica tega dne zdaj pomeni sneg od 7.00 tega dne do 7.00 naslednjega (`snow_after()`), preslikava pa dobi temperaturo in padavine obeh dni (`pair_vector()`).

**Novo: koliko modelov kaže padavine v mrazu.** `tools/build_sneg_hourly_archive.py` (ročno, `sneg-snowfall-eval.yml`) iz Previous Runs zbere urne napovedi štirih modelov za vse štiri postaje in jih sešteje v oknu odčitka (`data/sneg-hourly-archive.csv`, oktober 2024 naprej). Model »kaže sneg«, če ima v oknu vsaj 1,5 mm padavin pri 2 °C ali manj. Drugi korak (`fit_agree()`) je logit na deležu takih modelov, logitu preslikave in odmiku postaje.

Štiri postaje skupaj, zima izpuščena, napovedani vhodi, 63 dogodkov; vrednosti so skill / AUC:

| | D+1 | D+2 | D+3 | D+4 | D+5 |
| --- | --- | --- | --- | --- | --- |
| v0.5 za sneg do naslednjega jutra | 0,25 / 0,92 | 0,20 / 0,91 | 0,22 / 0,93 | 0,17 / 0,90 | 0,11 / 0,89 |
| pravi dan, brez soglasja | 0,40 / 0,97 | 0,30 / 0,97 | 0,31 / 0,97 | 0,14 / 0,95 | 0,02 / 0,95 |
| v0.6 | 0,53 / 0,98 | 0,46 / 0,98 | 0,35 / 0,96 | 0,29 / 0,96 | 0,13 / 0,94 |

Pri D+1 je bilo napovedi nad 50 % prej 10, zdaj 48, sneg je padel v 73 % primerov; nad 80 % je bilo 23 primerov (povprečna napoved 90 %, sneg v 91 %). Pri D+5 so visoke številke pretirane (nad 50 %: sneg v 39 %).

**Omejitve.** Značilko sem izbral med enajstimi kombinacijami na istih zimah, zato je skill rahlo optimističen; razlika proti v0.5 je precej večja od razlik med kombinacijami. Dogodki na štirih postajah niso neodvisni (v Gornjem Gradu jih je 12). »Danes« (lead 0) uporablja model za jutri in ločeno ni preverjen. Modelov za ponovno učenje: najprej `sneg-snowfall-eval.yml`, nato `sneg-forecast.yml` z `train`. Preverjanje naprej v času (`verify_sneg.py`, `snow`) šteje samo izdaje od v0.6.

### Open-Meteo `snowfall` in `snow_depth` kot vhod za MTR sneg: preizkušeno, ne gre (9. 11. 2026)

Preizkus v GitHub Actions (`tools/ai/eval_snowfall_openmeteo.py`, `sneg-snowfall-eval.yml`, rezultat `data/sneg-snowfall-eval.json`; previous-runs API iz peskovnika ni dosegljiv). Napovedi, izdane 1–5 dni prej, za Rečico, štirje modeli
(best_match, IFS, GFS, ICON), oktober 2024–april 2026, proti opazovanemu novemu snegu ≥ 1 cm na petih ARSO postajah (2100 parov dan × postaja, 34 dogodkov).

- **`snow_depth_previous_dayN` je povsod `null`** (0 vrednosti pri vseh modelih in vodilnih časih): za učenje neuporaben (potrjuje opombo 24. 10.). Živa napoved `snow_depth` obstaja, a brez zgodovine ni mogoče izmeriti koristi.
- **`snowfall_previous_dayN` obstaja** (12–14 tisoč urnih vrednosti na model), a je neničelen le ~50 ur na model v dveh zimah.
- **Sam po sebi je šibkejši od osnovnega logita**: AUC proti opazovanemu snegu 0,77 / 0,60 / 0,72 / 0,77 / 0,82 (D+1..D+5; nemonotono, torej šum) proti 0,92 / 0,92 / 0,90 / 0,92 / 0,90. Dnevna vsota > 0 na D+1: 19 zadetkov, 61 napačnih alarmov, 15 zgrešenih.
- **V kombinaciji ne pomaga**: logit + zastavica »snowfall > 0« ima pri izpuščeni zimi skill −0,27 / +0,19 / −0,01 / −0,04 / +0,07 proti +0,04 / +0,21 / +0,08 / +0,24 / +0,16 pri sedanjem modelu (samo intercept na logitu); AUC pri D+1 pade z 0,92 na 0,86.
  **Ne dodajaj `snowfall` v MTR sneg**, dokler ni več zim (na dveh zimah in 34 dogodkih je bolj šum kot signal).
- Živa napoved za 9.–15. 11. 2026 (Rečica, best_match/IFS/GFS): `snowfall` = 0,0 cm in `snow_depth` = 0 vseh sedem dni, tudi v soboto/nedeljo (T povp. 1–4 °C, padavin < 2 mm); kartica kaže < 5 %. Neodvisna, a ne dokazana potrditev.

## Zima za MTR: zakaj je dobitek manjši in kaj se še da (13. 12. 2026)

Povod (Filip): MTR je poleti in jeseni veliko natančnejši kot pozimi. Skripta: `tools/ai/eval_mtr8_winter.py` (brez omrežja; ponovi vse številke spodaj).

**Kaj kažejo podatki.**
- **Zima je težja tudi za surov Open-Meteo**: MAE Tmax D+1 je decembra in januarja ~1,8–1,9 °C, poleti 0,8–1,3 °C (`data/forecast-archive.csv`, D+1 best_match, postajni dnevi). Dobitek MTR je zato pozimi manjši: v hladnem delu leta (nov–feb od 2025-11) je dnevni posnetek modela 1,56 → 1,39 °C (~11 %) pri Tmax D+1, čez vse leto 1,37 → 1,13 °C (~18 %). Produkcijski walk-forward (`leads.1.skill.tmax.per_month`): dec 2025 1,76 → 1,56, jan 1,83 → 1,46, feb 1,30 → 1,01 °C, a **maja 2026 1,04 → 1,74 in novembra 2026 1,27 → 1,64 °C (slabše od surovega)**.
- **Živo (verification, MTR D+1, napoved − meritev)**: Tmax nov 2026 pristranskost **+0,88** (surov OM −0,05), MAE 1,68 proti 1,36 (n = 30); dec 2026 (10 dni) +1,25 proti −0,29, MAE 2,03 proti 1,57. Tmin je nov 1,31 proti 1,15, dec 0,97 proti 1,56. MTR torej pozimi še vedno doda ~+1 °C k Tmax, ki se ga je naučil na sončnih dneh preteklih zim, medtem ko je bil Open-Meteo novembra in decembra 2026 skoraj brez pristranskosti (megleni, motni dnevi). Pristranskost MTR se iz meseca v mesec premika (Tmax avg–dec: −0,60, −0,21, +0,35, +0,88, +1,25).
- **Zimske napake so večdnevni nizi**: obratno od pričakovanja so dolgi nizi (≥ 3 dni z ≥ 2 °C) **vsi pozitivni** (meritev toplejša od Open-Meteo za 3–4 °C): 14.–18. 12. 2024, 27.–30. 12. 2024, 18.–20. 12. 2025, 11.–16. 1. 2026, 18.–20. 1. 2026. Avtokorelacija napake Open-Meteo Tmax pozimi je r = 0,23 (lag 1) in 0,15 (lag 2, kar je ob izdaji D+1 že znano), torej majhna.

**Poskusi na dnevnem posnetku (NI produkcijski model: nima urnih značilk).** Hladno obdobje nov–feb od 2025-11 (n = 158), Δ = MAE osnove − MAE variante, uparjen 7-dnevni blokovni bootstrap, pozitivno = boljše:

| varianta | Tmax D+1 / D+2 / D+3 | Tmin D+1 / D+2 / D+3 |
|---|---|---|
| zimski naklon (`W` × om_tmax, povprečje modelov, razpršenost, padavine) | šum / šum / šum (+0,00 / +0,04 / +0,03) | **+0,06 [+0,00; +0,11]** / +0,05 / **+0,05 [+0,01; +0,08]** |
| hinge pri hladni Tmax (5 °C) in topli (18 °C) | +0,07 [−0,01; +0,16] / +0,02 / +0,01 | šum |
| napake prejšnjih dni (lag1/ma3/ma7), tudi × zima | šum / šum / šum | šum |
| opazovani režim včerajšnjega dne (DTR, vlaga postaje) | +0,04 [−0,01; +0,10] / −0,02 / +0,01 | šum |
| sezonsko lokalna utež učnih dni (τ = 60 d) | +0,03 / +0,02 / +0,03 | +0,02 / +0,04 / +0,05 |
| **prilagodljiv popravek iz lastnih zadnjih napak MTR** (okno 7–45 d, α 0,3–1,0) | največ +0,04 (Tmax, 14 d, v šumu), **pri Tmin škodi** (−0,02 … −0,25) | škoda |

Torej: **z dnevnimi značilkami je v zimi mogoče pridobiti kvečjemu ~0,05 °C (≈ 3 %), skoraj nič je zunaj šuma**. Značilke napak prejšnjih dni in prilagodljiv popravek (obstoječe ugotovitve iz 24. 10. potrjene tudi za zimo) ne pomagajo; pristranskost MTR je torej mesečno spremenljiva, a ne dovolj počasna in predvidljiva, da bi jo ujel drsni popravek. **Ne vgrajuj nobene od teh variant brez potrditve z urnimi značilkami.**

**Kaj je vgrajeno: sezonsko umerjen pas P10–P90** (samo širina pasu, ne točkovna napoved in ne `p_frost`). Pas na kartici je napoved ± 1,2816 · sd · K z enim K = 1,05 za vse leto. Izmerjeno:
- živo (Tmax D+1, meritev znotraj pasu; globalna sd, režimske sd ni v zapisu): avg 93 %, sep 79 %, okt 81 %, **nov 60 %, dec 60 %** (cilj 80 %); Tmin 89 / 97 / 81 / 80 / 100 %;
- izven vzorca na dnevnem posnetku (nov–feb proti mar–okt, pri K = 1,05): Tmax D+1..D+3 hladno 68 / 72 / 73 %, toplo 85 / 82 / 82 %; Tmin hladno 71 / 59 / 60 %, toplo 81 / 84 / 82 %; K za 80 % je pozimi 1,16–1,29, poleti 0,88–1,14;
- izven časa (K iz napak do maja 2026, test nov–dec 2026, n = 42): pokritost Tmax D+1 62 → 69 %, D+2 76 → 83 %, Tmin D+1 81 → 88 %. Preostanek pri Tmax D+1 je dejanska pristranskost (+1 °C), ne širina pasu: ozek pas je simptom, ne vzrok.

Izvedba: `walk_forward_cv` zdaj za vsak testni dan zapiše |napaka| / sd (tista sd, ki bi jo kartica pokazala: v-vzorčna sd rezine, za Tmax po režimu noči) in iz tega `band` (`n`, `k` = kvantil 80 % / 1,2816, `coverage_base`) za hladni (1. 11. – 3. 3.) in topli del leta (20. 3. – 14. 10., vmes prehod; `cold_weight_doy()`). Učenje zapiše `leads.<N>.band_k.<cilj>.cold` **samo, če je ≥ 60 hladnih izven-vzorčnih dni in K presega osnovnih 1,05** (pas se pozimi samo razširi; poletni pas se ne spreminja). `predict_day` ga uporabi z linearnim prehodom (`band_k_at()`); brez `band_k` (stari model) velja SD_OOS_K kot prej. Test: `tools/test_mtr_extras.py`, 8 mutacij `mtr pas: …`. **Zaživi šele po ponovnem učenju** (`mos-train.yml`, ročno ali 1. 1. 2027): do takrat model nima `band_k` in kartica kaže stari pas. Po učenju preveri v dnevniku vrstice »pas P10–P90 (hladno …)« in `band_k` v `model/recica-mos.json`. Opozorilo: K se oceni iz ene zime in Nov 2026 (~120 hladnih dni), zato je ocena nenatančna (± ~10 %); ponovi po zimi 2026/27.

**Kar ni preizkušeno in kaj je pravi vzvod.**
1. **Več zim učnih podatkov.** Arhiv napovedi `previous_dayN` je od maja 2024: v učni množici sta le dve zimi (2024/25, 2025/26), november in december 2026 sta prva izven nje. Največ izboljšave zimi je pričakovati od zime 2026/27 (tretja zima); ponovi `mos-train.yml --report` in ta eval po koncu zime. Ali kak model ponuja `previous_dayN` za več zim, nisem preveril (`om-models-probe.yml` je tu orodje).
2. **Urne zimske značilke** (`W` × oblačnost, vlaga, tlak, veter, sevanje, `coldpool`; indeks jasnega neba; hinge pri hladni Tmax) bi bilo treba izmeriti na pravem urnem arhivu (`eval_mtr3.py` z novimi `EXTRAS`, zajem `fetch_hourly_cache.py` na GitHub runnerju: `historical-forecast-api.open-meteo.com` iz razvojnega okolja ni dosegljiv). Dnevni posnetek jih ne vidi, zato je njihov morebitni dobitek neznan; pričakovanje (iz zgornje tabele) je ≤ ~0,05 °C.
3. **Sneg na tleh** (odeja in megla) bi bila fizikalno najbolj smiselna zimska značilka, a je v vzorcu ~20 dni s snegom > 1 cm (glej poskus 24. 10.): ni preizkušljivo.
4. Dnevnik živih osvežitev (`data/mtr-live-log.csv`) in `data/profile-forward-log.csv` bosta po tej zimi prvič dovolj dolga za pošteno oceno (glej razdelka od 24. 10.).
