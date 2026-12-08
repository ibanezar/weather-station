# Analiza WeatherNext 3 za Rečico (interno)

Izdelano 2026-12-08 z `python3 tools/ai/eval_wn3.py`. **Ni za objavo**, dokler Googlov pisni odgovor o pogojih ni v `docs/` (CLAUDE.md, razdelek MTR).

## WeatherNext 3 proti IREICA1, D+1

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

## WeatherNext 3 proti IREICA1, D+2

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

## WeatherNext 3 proti IREICA1, D+3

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
