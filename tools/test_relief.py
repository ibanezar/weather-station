#!/usr/bin/env python3
"""
tools/test_relief.py — test prototipa »Živi relief« (lab/zivi-relief/): sklepi ostanejo isti kot v winter_engine.py,
megla ne sega v toplejši zrak, datoteka reliefa ostane majhna, stran ne zlije meritve in modela.

Usage:  python3 tools/test_relief.py
"""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_relief_napoved as rn  # noqa: E402
import winter_engine as we  # noqa: E402


def read(n):
    with open(os.path.join(rn.DIR, n), encoding="utf-8") as f:
        return f.read()


def hourly(t2, t925, t850, td=None, wind=2.0, precip=0.0, fl=1500):
    return {"time": ["2026-12-03T08:00"], "temperature_2m": [t2], "dew_point_2m": [t2 if td is None else td],
            "wind_speed_10m": [wind], "precipitation": [precip], "freezing_level_height": [fl],
            "temperature_925hPa": [t925], "geopotential_height_925hPa": [780.0],
            "temperature_850hPa": [t850], "geopotential_height_850hPa": [1500.0],
            "temperature_700hPa": [-5.0], "geopotential_height_700hPa": [3000.0]}


# 1) sklepi iz enega vira
h = hourly(-6.0, -1.0, 4.0)
u = rn.ura(h, 0)
top, inv = we.compute_inversion_profile(h, 0)
assert u["inv"] == inv == 10.0 and top == 1500
assert u["z"] == [we.ELEV, 780, 1500, 3000] and u["c"][0] == -6.0
assert u["izoterma"] == 1500 and u["sneg"] is None, "brez padavin stran kaže ničto izotermo"
wet = rn.ura(hourly(1, 0, -4, precip=0.5, fl=900), 0)
assert wet["sneg"] == round(we.snow_line_from_freezing_level(900)) == 650

# 2) megla: samo ob vseh treh pogojih in nikoli v zraku, ki je toplejši od dna
assert u["megla"] == 780, "globoka inverzija (vrh 1500 m) ne sme zaliti pobočij do vrha"
assert rn.ura(hourly(-1.0, -1.2, 1.0), 0)["megla"] == 1500, "prva plast ni toplejša, druga je"
assert rn.ura(hourly(-6.0, -1.0, 4.0, td=-8.0), 0)["megla"] is None, "suh zrak"
assert rn.ura(hourly(-6.0, -1.0, 4.0, wind=12.0), 0)["megla"] is None, "veter"
assert rn.ura(hourly(6.0, 3.0, -1.0), 0)["megla"] is None, "ni inverzije"

# 3) manjkajoč profil ustavi zapis, ne nariše izmišljenega
bad = hourly(1, None, None)
assert rn.ura(bad, 0) is None

# 4) relief: velikost, oblika, resnične višine
raw = read("relief.json")
assert len(gzip.compress(raw.encode())) < 150_000
R = json.loads(raw)
assert len(R["d"]) == len(R["z"]) and R["d"] == sorted(R["d"]) and R["ve"] == 1.5 and R["elev"] == we.ELEV
hmax = 0
for dz in R["z"]:
    assert len(dz) == len(R["z"][0])
    a = 0
    for v in dz:
        a += v
        assert 200 < a * R["q"] < 2700
        hmax = max(hmax, a * R["q"])
assert hmax > 2200, "Kamniško-Savinjske Alpe manjkajo"

# 5) podatki: polne ure, primera imata meritev, živa napoved je nima
P, N = json.loads(read("primeri.json")), json.loads(read("napoved.json"))
assert P["pravila"] == N["pravila"] == rn.PRAVILA
assert set(P["primeri"]) == {p[0] for p in rn.PRIMERI}
for p in P["primeri"].values():
    assert len(p["ure"]) == 25 and all(x["izm"] is not None for x in p["ure"])
i = P["primeri"]["inverzija"]
assert i["ure"][i["zacetek"]]["inv"] >= 5 and P["primeri"]["obicajen"]["ure"][20]["inv"] == 0
assert not any("izm" in x for x in N["ure"]), "napoved ne sme nositi »meritve«"

# 6) stran: vir, poudarjene višine, oznake, samo api.meteorec.si
html, js = read("index.html"), read("relief.js")
for s in ("Copernicus GLO-30 DEM", "© DLR e.V. 2010–2014", "© Airbus Defence and Space GmbH 2014–2018",
          "višine so poudarjene 1,5-krat", "noindex", "Megla je sklep"):
    assert s in html, s
assert "ne meritev" in js and "prefers-reduced-motion" in js
assert "https://api.meteorec.si" in js and "workers.dev" not in js + html and "open-meteo.com" not in js
print("✓ test_relief")
