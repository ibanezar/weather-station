# Analiza WeatherNext 3 za Rečico (interno)

Izdelano 2026-12-08 z `python3 tools/ai/eval_wn3.py` in `--cells`. Samo teki 00 UTC od izida WN3 (3. 9. 2026), 95 dni do 7. 12. 2026.

## Povzetek

- **Izbira celice odloča.** Najbližje vozlišče mreže 0,05° (46,35 / 14,90) leži po DEM na ~955 m (pobočje), Rečica na 366 m; Rečica je skoraj točno na sredini med vozliščema 46,30 in 46,35. S to celico je WN3 pri Tmax ~3,5 °C prenizek in najslabši model.
- **Pravilo izbire (vnaprej, ne po rezultatu):** najbližje vozlišče z višino DEM do 100 m nad postajo → 46,30 / 14,90 (413 m, ista razdalja do Rečice).
- **S celico na dnu doline** je WN3 pri D+1 Tmax enak ICON/Open-Meteo in značilno boljši od ECMWF IFS, AIFS in WN2; pri Tmin D+1 slabši od ICON in MTR, pri D+2 in D+3 značilno boljši od vseh Open-Meteo modelov. Ostaja pristranskost (Tmax ~−1 °C, Tmin ~+1,2 °C), kot pri ostalih modelih (dnevni razpon dna doline).
- Tabela celic je za presojo pravila, ne za izbiro najboljše celice (izbor najboljše od 25 na istih podatkih bi bil preveč optimističen).

## S celico 46,30 / 14,90 (dno doline)

### WeatherNext 3 proti IREICA1, D+1

### po izidu (teki od 2026-09-03, pošteno merilo): 95 dni z meritvijo
Obdobje 2026-09-04 – 2026-12-07.

**Tmax** — WN3 sam: MAE 1,50 °C, pristranskost −1,00 °C (n = 95)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 95 | 1,50 | 2,03 | −1,00 | −1,45 | −0,54 ± 0,23 **izstopa** |
| ICON | 95 | 1,50 | 1,46 | −1,00 | −0,77 | 0,03 ± 0,18 |
| Open-Meteo | 95 | 1,50 | 1,52 | −1,00 | −0,91 | −0,03 ± 0,19 |
| AIFS | 95 | 1,50 | 1,99 | −1,00 | −1,68 | −0,49 ± 0,18 **izstopa** |
| WN2 | 95 | 1,50 | 2,64 | −1,00 | −2,48 | −1,15 ± 0,24 **izstopa** |
| MTR | 92 | 1,50 | 1,28 | −0,99 | 0,38 | 0,22 ± 0,34 |

**Tmin** — WN3 sam: MAE 1,64 °C, pristranskost 1,22 °C (n = 95)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 95 | 1,64 | 2,10 | 1,22 | 1,24 | −0,46 ± 0,26 **izstopa** |
| ICON | 95 | 1,64 | 1,19 | 1,22 | 0,47 | 0,45 ± 0,23 **izstopa** |
| Open-Meteo | 95 | 1,64 | 1,47 | 1,22 | 1,16 | 0,16 ± 0,25 |
| AIFS | 95 | 1,64 | 1,91 | 1,22 | 1,71 | −0,27 ± 0,17 **izstopa** |
| WN2 | 95 | 1,64 | 2,06 | 1,22 | 1,42 | −0,42 ± 0,21 **izstopa** |
| MTR | 92 | 1,63 | 1,09 | 1,24 | 0,27 | 0,53 ± 0,26 **izstopa** |

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 608 dni z meritvijo
Obdobje 2024-01-02 – 2026-09-03.

**Tmax** — WN3 sam: MAE 1,56 °C, pristranskost −1,20 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 535 | 1,58 | 2,17 | −1,25 | −1,80 | −0,60 ± 0,10 **izstopa** |
| ICON | 535 | 1,58 | 1,32 | −1,25 | −0,78 | 0,26 ± 0,09 **izstopa** |
| Open-Meteo | 535 | 1,58 | 1,32 | −1,25 | −0,78 | 0,26 ± 0,09 **izstopa** |
| AIFS | 402 | 1,57 | 2,06 | −1,26 | −1,87 | −0,49 ± 0,08 **izstopa** |
| WN2 | 21 | 1,91 | 3,94 | −1,88 | −3,94 | −2,02 ± 0,38 **izstopa** |
| MTR | 31 | 1,99 | 1,02 | −1,96 | −0,64 | 0,97 ± 0,36 **izstopa** |

**Tmin** — WN3 sam: MAE 1,82 °C, pristranskost 1,49 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 535 | 1,79 | 1,94 | 1,46 | 1,25 | −0,15 ± 0,10 **izstopa** |
| ICON | 535 | 1,79 | 1,52 | 1,46 | 0,88 | 0,27 ± 0,10 **izstopa** |
| Open-Meteo | 535 | 1,79 | 1,52 | 1,46 | 0,88 | 0,27 ± 0,10 **izstopa** |
| AIFS | 402 | 1,82 | 2,81 | 1,50 | 2,64 | −0,98 ± 0,11 **izstopa** |
| WN2 | 21 | 1,65 | 2,54 | 1,35 | 2,38 | −0,89 ± 0,62 **izstopa** |
| MTR | 31 | 1,78 | 1,10 | 1,57 | −0,24 | 0,68 ± 0,36 **izstopa** |

Razpon: Tmax ≤ največ urnega p90 v 72 % dni (n = 608), Tmin ≥ najmanj urnega p10 v 70 % dni (n = 608). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 237, lažnih alarmov 156, zgrešenih 41, pravilno suhih 174 (pravilnih 68 %).

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

### WeatherNext 3 proti IREICA1, D+2

### po izidu (teki od 2026-09-03, pošteno merilo): 94 dni z meritvijo
Obdobje 2026-09-05 – 2026-12-07.

**Tmax** — WN3 sam: MAE 1,60 °C, pristranskost −1,02 °C (n = 94)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 94 | 1,60 | 2,07 | −1,02 | −1,37 | −0,46 ± 0,24 **izstopa** |
| ICON | 94 | 1,60 | 1,73 | −1,02 | −0,72 | −0,12 ± 0,23 |
| Open-Meteo | 94 | 1,60 | 1,70 | −1,02 | −0,78 | −0,09 ± 0,23 |
| AIFS | 94 | 1,60 | 2,06 | −1,02 | −1,63 | −0,45 ± 0,19 **izstopa** |
| WN2 | 94 | 1,60 | 2,73 | −1,02 | −2,56 | −1,13 ± 0,27 **izstopa** |

**Tmin** — WN3 sam: MAE 1,77 °C, pristranskost 1,25 °C (n = 94)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 94 | 1,77 | 2,27 | 1,25 | 1,29 | −0,51 ± 0,27 **izstopa** |
| ICON | 94 | 1,77 | 2,55 | 1,25 | 2,23 | −0,79 ± 0,28 **izstopa** |
| Open-Meteo | 94 | 1,77 | 2,34 | 1,25 | 1,90 | −0,57 ± 0,29 **izstopa** |
| AIFS | 94 | 1,77 | 2,14 | 1,25 | 1,92 | −0,37 ± 0,19 **izstopa** |
| WN2 | 94 | 1,77 | 2,13 | 1,25 | 1,46 | −0,37 ± 0,24 **izstopa** |

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 608 dni z meritvijo
Obdobje 2024-01-03 – 2026-09-04.

**Tmax** — WN3 sam: MAE 1,61 °C, pristranskost −1,30 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 536 | 1,65 | 2,27 | −1,35 | −1,84 | −0,62 ± 0,12 **izstopa** |
| ICON | 536 | 1,65 | 1,71 | −1,35 | −1,19 | −0,07 ± 0,10 |
| Open-Meteo | 536 | 1,65 | 1,71 | −1,35 | −1,19 | −0,07 ± 0,10 |
| AIFS | 402 | 1,69 | 2,13 | −1,36 | −1,89 | −0,44 ± 0,09 **izstopa** |
| WN2 | 22 | 2,29 | 4,40 | −2,28 | −4,40 | −2,11 ± 0,37 **izstopa** |

**Tmin** — WN3 sam: MAE 1,83 °C, pristranskost 1,56 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 536 | 1,78 | 2,07 | 1,51 | 1,32 | −0,30 ± 0,11 **izstopa** |
| ICON | 536 | 1,78 | 2,44 | 1,51 | 2,24 | −0,66 ± 0,10 **izstopa** |
| Open-Meteo | 536 | 1,78 | 2,44 | 1,51 | 2,24 | −0,66 ± 0,10 **izstopa** |
| AIFS | 402 | 1,83 | 2,98 | 1,55 | 2,83 | −1,14 ± 0,13 **izstopa** |
| WN2 | 22 | 1,66 | 2,44 | 1,36 | 2,24 | −0,77 ± 0,52 **izstopa** |

Razpon: Tmax ≤ največ urnega p90 v 72 % dni (n = 608), Tmin ≥ najmanj urnega p10 v 72 % dni (n = 608). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 236, lažnih alarmov 170, zgrešenih 42, pravilno suhih 160 (pravilnih 65 %).

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

### WeatherNext 3 proti IREICA1, D+3

### po izidu (teki od 2026-09-03, pošteno merilo): 93 dni z meritvijo
Obdobje 2026-09-06 – 2026-12-07.

**Tmax** — WN3 sam: MAE 1,61 °C, pristranskost −0,88 °C (n = 93)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 93 | 1,61 | 2,24 | −0,88 | −1,13 | −0,62 ± 0,27 **izstopa** |
| ICON | 93 | 1,61 | 1,88 | −0,88 | −0,79 | −0,27 ± 0,26 **izstopa** |
| Open-Meteo | 93 | 1,61 | 1,87 | −0,88 | −0,85 | −0,25 ± 0,26 |
| AIFS | 93 | 1,61 | 2,12 | −0,88 | −1,58 | −0,51 ± 0,21 **izstopa** |
| WN2 | 93 | 1,61 | 2,85 | −0,88 | −2,53 | −1,23 ± 0,31 **izstopa** |

**Tmin** — WN3 sam: MAE 1,93 °C, pristranskost 1,29 °C (n = 93)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 93 | 1,93 | 2,39 | 1,29 | 1,29 | −0,46 ± 0,27 **izstopa** |
| ICON | 93 | 1,93 | 2,60 | 1,29 | 2,05 | −0,67 ± 0,31 **izstopa** |
| Open-Meteo | 93 | 1,93 | 2,42 | 1,29 | 1,71 | −0,49 ± 0,32 **izstopa** |
| AIFS | 93 | 1,93 | 2,25 | 1,29 | 2,04 | −0,32 ± 0,20 **izstopa** |
| WN2 | 93 | 1,93 | 2,29 | 1,29 | 1,59 | −0,36 ± 0,25 **izstopa** |

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 608 dni z meritvijo
Obdobje 2024-01-04 – 2026-09-05.

**Tmax** — WN3 sam: MAE 1,78 °C, pristranskost −1,27 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 536 | 1,78 | 2,29 | −1,32 | −1,77 | −0,51 ± 0,13 **izstopa** |
| ICON | 536 | 1,78 | 1,85 | −1,32 | −1,17 | −0,06 ± 0,11 |
| Open-Meteo | 536 | 1,78 | 1,85 | −1,32 | −1,17 | −0,06 ± 0,11 |
| AIFS | 402 | 1,78 | 2,16 | −1,35 | −1,85 | −0,38 ± 0,10 **izstopa** |
| WN2 | 23 | 2,50 | 4,57 | −2,35 | −4,57 | −2,07 ± 0,44 **izstopa** |

**Tmin** — WN3 sam: MAE 1,91 °C, pristranskost 1,54 °C (n = 608)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 536 | 1,86 | 2,09 | 1,50 | 1,30 | −0,24 ± 0,11 **izstopa** |
| ICON | 536 | 1,86 | 2,37 | 1,50 | 2,08 | −0,51 ± 0,11 **izstopa** |
| Open-Meteo | 536 | 1,86 | 2,37 | 1,50 | 2,08 | −0,51 ± 0,11 **izstopa** |
| AIFS | 402 | 1,94 | 3,06 | 1,57 | 2,85 | −1,12 ± 0,13 **izstopa** |
| WN2 | 23 | 1,57 | 2,32 | 1,29 | 2,15 | −0,76 ± 0,49 **izstopa** |

Razpon: Tmax ≤ največ urnega p90 v 70 % dni (n = 608), Tmin ≥ najmanj urnega p10 v 71 % dni (n = 608). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 240, lažnih alarmov 180, zgrešenih 38, pravilno suhih 150 (pravilnih 64 %).

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

## Pred izidom: 2024–2025 (vsak drugi dan) in teki 2026 do 2. 9. (8. 12. 2026)

Teki pred 3. 9. 2026 so Googlovi naknadno izračunani in lahko ležijo v učnem obdobju modela, zato **niso pošteno merilo** in niso v javni tabeli. 608 dni z meritvijo (2024-01-02 – 2026-09-03: vzorec vsak drugi dan iz arhiva 2024–2025 + teki 2026 iz dnevnika), isti celici 46,30 / 14,90. Ocena D+1:

- **Tmax:** MAE 1,56 °C, pristranskost −1,20 °C; proti ICON/Open-Meteo je WN3 celo nekoliko slabši (+0,26 ± 0,09 °C), boljši od IFS (−0,60) in AIFS (−0,49).
- **Tmin:** MAE 1,82 °C, pristranskost +1,49 °C.
- **Primerjava s pošteno oceno (95 dni po izidu):** Tmax MAE 1,50 / pristranskost −1,00, Tmin 1,64 / +1,22. Pred izidom ni videti prednosti, ki bi kazala na učno obdobje (nasprotno: napake so večje). Zaključek o primerjavi z ostalimi modeli se zato ne spremeni: WN3 je pri Tmax enak ICON, pri Tmin slabši od ICON in MTR; boljši je od IFS, AIFS in WN2.
- Arhiv vzorči vsak drugi dan, zato so sosednji dnevi manj soodvisni kot pri zaporednih, a interval »izstopa« je še vedno optimističen.

## Z dosedanjo celico 46,35 / 14,90 (~955 m)

### WeatherNext 3 proti IREICA1, D+1

### po izidu (teki od 2026-09-03, pošteno merilo): 95 dni z meritvijo
Obdobje 2026-09-04 – 2026-12-07.

**Tmax** — WN3 sam: MAE 3,48 °C, pristranskost −3,47 °C (n = 95)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 95 | 3,48 | 2,03 | −3,47 | −1,45 | 1,44 ± 0,28 **izstopa** |
| ICON | 95 | 3,48 | 1,46 | −3,47 | −0,77 | 2,02 ± 0,31 **izstopa** |
| Open-Meteo | 95 | 3,48 | 1,52 | −3,47 | −0,91 | 1,96 ± 0,31 **izstopa** |
| AIFS | 95 | 3,48 | 1,99 | −3,47 | −1,68 | 1,49 ± 0,20 **izstopa** |
| WN2 | 95 | 3,48 | 2,64 | −3,47 | −2,48 | 0,84 ± 0,15 **izstopa** |
| MTR | 92 | 3,51 | 1,28 | −3,51 | 0,38 | 2,23 ± 0,49 **izstopa** |

**Tmin** — WN3 sam: MAE 2,07 °C, pristranskost 0,81 °C (n = 95)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 95 | 2,07 | 2,10 | 0,81 | 1,24 | −0,03 ± 0,20 |
| ICON | 95 | 2,07 | 1,19 | 0,81 | 0,47 | 0,87 ± 0,26 **izstopa** |
| Open-Meteo | 95 | 2,07 | 1,47 | 0,81 | 1,16 | 0,59 ± 0,30 **izstopa** |
| AIFS | 95 | 2,07 | 1,91 | 0,81 | 1,71 | 0,15 ± 0,28 |
| WN2 | 95 | 2,07 | 2,06 | 0,81 | 1,42 | 0,01 ± 0,19 |
| MTR | 92 | 2,10 | 1,09 | 0,80 | 0,27 | 1,00 ± 0,29 **izstopa** |

Razpon: Tmax ≤ največ urnega p90 v 20 % dni (n = 95), Tmin ≥ najmanj urnega p10 v 63 % dni (n = 95). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 33, lažnih alarmov 20, zgrešenih 12, pravilno suhih 30 (pravilnih 66 %).

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 0 dni z meritvijo

Premalo dni za oceno.

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

### WeatherNext 3 proti IREICA1, D+2

### po izidu (teki od 2026-09-03, pošteno merilo): 94 dni z meritvijo
Obdobje 2026-09-05 – 2026-12-07.

**Tmax** — WN3 sam: MAE 3,49 °C, pristranskost −3,49 °C (n = 94)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 94 | 3,49 | 2,07 | −3,49 | −1,37 | 1,43 ± 0,31 **izstopa** |
| ICON | 94 | 3,49 | 1,73 | −3,49 | −0,72 | 1,76 ± 0,36 **izstopa** |
| Open-Meteo | 94 | 3,49 | 1,70 | −3,49 | −0,78 | 1,79 ± 0,35 **izstopa** |
| AIFS | 94 | 3,49 | 2,06 | −3,49 | −1,63 | 1,43 ± 0,24 **izstopa** |
| WN2 | 94 | 3,49 | 2,73 | −3,49 | −2,56 | 0,76 ± 0,18 **izstopa** |

**Tmin** — WN3 sam: MAE 2,10 °C, pristranskost 0,80 °C (n = 94)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 94 | 2,10 | 2,27 | 0,80 | 1,29 | −0,17 ± 0,20 |
| ICON | 94 | 2,10 | 2,55 | 0,80 | 2,23 | −0,45 ± 0,30 **izstopa** |
| Open-Meteo | 94 | 2,10 | 2,34 | 0,80 | 1,90 | −0,24 ± 0,29 |
| AIFS | 94 | 2,10 | 2,14 | 0,80 | 1,92 | −0,04 ± 0,29 |
| WN2 | 94 | 2,10 | 2,13 | 0,80 | 1,46 | −0,03 ± 0,18 |

Razpon: Tmax ≤ največ urnega p90 v 26 % dni (n = 94), Tmin ≥ najmanj urnega p10 v 64 % dni (n = 94). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 34, lažnih alarmov 18, zgrešenih 11, pravilno suhih 31 (pravilnih 69 %).

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 0 dni z meritvijo

Premalo dni za oceno.

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

### WeatherNext 3 proti IREICA1, D+3

### po izidu (teki od 2026-09-03, pošteno merilo): 93 dni z meritvijo
Obdobje 2026-09-06 – 2026-12-07.

**Tmax** — WN3 sam: MAE 3,46 °C, pristranskost −3,40 °C (n = 93)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 93 | 3,46 | 2,24 | −3,40 | −1,13 | 1,22 ± 0,37 **izstopa** |
| ICON | 93 | 3,46 | 1,88 | −3,40 | −0,79 | 1,58 ± 0,40 **izstopa** |
| Open-Meteo | 93 | 3,46 | 1,87 | −3,40 | −0,85 | 1,59 ± 0,39 **izstopa** |
| AIFS | 93 | 3,46 | 2,12 | −3,40 | −1,58 | 1,34 ± 0,24 **izstopa** |
| WN2 | 93 | 3,46 | 2,85 | −3,40 | −2,53 | 0,62 ± 0,18 **izstopa** |

**Tmin** — WN3 sam: MAE 2,18 °C, pristranskost 0,91 °C (n = 93)

| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |
|---|---|---|---|---|---|---|
| ECMWF IFS | 93 | 2,18 | 2,39 | 0,91 | 1,29 | −0,21 ± 0,20 **izstopa** |
| ICON | 93 | 2,18 | 2,60 | 0,91 | 2,05 | −0,42 ± 0,29 **izstopa** |
| Open-Meteo | 93 | 2,18 | 2,42 | 0,91 | 1,71 | −0,24 ± 0,28 |
| AIFS | 93 | 2,18 | 2,25 | 0,91 | 2,04 | −0,08 ± 0,29 |
| WN2 | 93 | 2,18 | 2,29 | 0,91 | 1,59 | −0,11 ± 0,19 |

Razpon: Tmax ≤ največ urnega p90 v 28 % dni (n = 93), Tmin ≥ najmanj urnega p10 v 66 % dni (n = 93). Pričakovano bi bilo ~90 %, a to ni pravi percentil dnevnega ekstrema.

Moker dan (≥ 0,2 mm): zadetih 31, lažnih alarmov 25, zgrešenih 13, pravilno suhih 24 (pravilnih 59 %).

### pred izidom (naknadno izračunani teki, lahko učno obdobje): 0 dni z meritvijo

Premalo dni za oceno.

Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle (optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.

## Celice 0,05° okoli Rečice, D+1 (teki od 2026-09-03)

Višina je DEM v točki vozlišča (ne povprečje celice in ne višina, ki jo uporablja model).

| celica | višina | dni | MAE Tmax | pristr. Tmax | MAE Tmin | pristr. Tmin |
|---|---|---|---|---|---|---|
| 46,35 / 15,00 | 368 m | 95 | 1,49 | −1,08 | 1,43 | 0,91 |
| 46,25 / 15,00 | 325 m | 95 | 1,39 | −0,86 | 1,63 | 1,24 |
| 46,35 / 14,95 | 383 m | 95 | 1,70 | −1,44 | 1,42 | 0,81 |
| 46,30 / 14,90 | 413 m | 95 | 1,50 | −1,00 | 1,64 | 1,22 |
| 46,30 / 14,85 | 456 m | 95 | 1,72 | −1,39 | 1,61 | 1,09 |
| 46,40 / 15,00 | 439 m | 95 | 2,09 | −1,99 | 1,46 | 0,61 |
| 46,35 / 14,85 | 533 m | 95 | 2,20 | −2,08 | 1,41 | 0,45 |
| 46,30 / 14,95 | 479 m | 95 | 1,93 | −1,77 | 2,05 | 1,53 |
| 46,25 / 14,95 | 435 m | 95 | 2,02 | −1,89 | 2,04 | 1,48 |
| 46,30 / 14,80 | 506 m | 95 | 2,37 | −2,21 | 1,73 | 0,99 |
| 46,35 / 14,80 | 671 m | 95 | 2,71 | −2,64 | 1,51 | 0,24 |
| 46,30 / 15,00 | 777 m | 95 | 2,03 | −1,91 | 2,21 | 1,67 |
| 46,25 / 14,90 | 854 m | 95 | 2,89 | −2,85 | 2,41 | 1,55 |
| 46,40 / 14,95 | 933 m | 95 | 3,44 | −3,44 | 1,89 | 0,49 |
| 46,35 / 14,90 ← dosedanja | 955 m | 95 | 3,48 | −3,47 | 2,07 | 0,81 |
| 46,45 / 15,00 | 947 m | 95 | 3,59 | −3,59 | 1,98 | 0,43 |
| 46,45 / 14,85 | 1109 m | 95 | 4,04 | −4,04 | 1,91 | −0,07 |
| 46,45 / 14,90 | 773 m | 95 | 4,30 | −4,30 | 2,04 | 0,07 |
| 46,45 / 14,80 | 1145 m | 95 | 4,53 | −4,51 | 2,06 | −0,27 |
| 46,40 / 14,80 | 1377 m | 95 | 4,69 | −4,63 | 1,95 | −0,49 |
| 46,40 / 14,85 | 1004 m | 95 | 4,64 | −4,60 | 2,01 | −0,22 |
| 46,45 / 14,95 | 964 m | 95 | 4,57 | −4,57 | 2,21 | 0,20 |
| 46,25 / 14,85 | 1361 m | 95 | 4,41 | −4,41 | 2,60 | 1,12 |
| 46,25 / 14,80 | 1375 m | 95 | 4,94 | −4,93 | 2,53 | 0,77 |
| 46,40 / 14,90 | 1263 m | 95 | 5,54 | −5,52 | 2,30 | −0,27 |
