# WeatherNext 3 kot dodatek k MTR (interno, predpreizkus)

Izdelano z `python3 tools/ai/eval_mtr_wn3.py`.

## MTR + WeatherNext 3, D+1 (92 dni, teki WN3 od 2026-09-03)

Obdobje 2026-09-04 – 2026-12-06; navzkrižno preverjanje po tednih, bootstrap po tednih (2000×).

**Tmax** — surovo: MTR 1,28 °C, WN3 1,50 °C

| kombinacija | MAE (navzkrižno) | razlika do A (95 % interval) |
|---|---|---|
| A: MTR s popravkom odmika | 1,24 | — |
| B: a·MTR + b·WN3 + c | 1,20 | −0,04 (−0,18 … 0,14) (ni ločljivo od šuma) |
| C: (MTR + WN3)/2 + c | 1,28 | 0,04 (−0,14 … 0,24) (ni ločljivo od šuma) |

**Tmin** — surovo: MTR 1,09 °C, WN3 1,63 °C

| kombinacija | MAE (navzkrižno) | razlika do A (95 % interval) |
|---|---|---|
| A: MTR s popravkom odmika | 1,11 | — |
| B: a·MTR + b·WN3 + c | 1,03 | −0,07 (−0,19 … 0,06) (ni ločljivo od šuma) |
| C: (MTR + WN3)/2 + c | 1,00 | −0,10 (−0,26 … 0,06) (ni ločljivo od šuma) |

Negativna razlika = kombinacija je bližje meritvi kot MTR sam. Bootstrap po tednih upošteva, da so sosednji dnevi soodvisni, a je pri ~14 tednih še vedno grob. Ni dokaz za vgradnjo v MTR; ta zahteva walk-forward po mesecih v `train_recica_mos.py` na daljšem nizu (realni teki WN3 rastejo vsak dan).
