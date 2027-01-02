#!/usr/bin/env python3
"""
tools/test_relief.py — test strani »Živi relief« (/zivi-relief/) in kartice na naslovnici: sklepi ostanejo isti kot v winter_engine.py,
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

# 4b) drugi kraji: relief za vsak kraj, isti pogled (kamera, poudarek), njegova višina; gumb, napoved in ključi se ujemajo
import relief_kraji as rk  # noqa: E402
K = json.loads(read("napoved-kraji.json"))
page_html, ids = read("index.html"), {k["id"] for k in rk.kraji()}
assert set(K["kraji"]) == ids and len(ids) == len(rk.seo.NEARBY_TOWNS), "manjka kraj"
for kr in rk.kraji():
    raw = read(f"relief-{kr['id']}.json")
    assert len(gzip.compress(raw.encode())) < 150_000
    Q = json.loads(raw)
    assert all(Q[k] == R[k] for k in ("w", "h", "x0", "dx", "ve", "focal", "cam", "horizon", "sx", "sd", "d"))
    assert Q["elev"] == kr["elev"] and Q["ime"] == kr["ime"] and Q["pogled"] == kr["pogled"] and Q["fx"] == kr["fx"], kr["id"]
    assert Q["peaks"], f"{kr['id']}: noben vrh ni podpisan"
    ure = K["kraji"][kr["id"]]
    assert len(ure) == rn.HOURS_AHEAD and all(x["z"][0] == kr["elev"] for x in ure)
    assert not any("izm" in x for x in ure)
    assert page_html.count(f'data-kraj="{kr["id"]}"') == 1
assert page_html.count("data-kraj=") == len(ids) + 1
# višina kraja pride v profil in v sklepe (brez inverzije je »vrh« dno TEGA kraja, ne Rečice)
v = rn.ura(hourly(-6.0, -1.0, 4.0), 0, 522)
assert v["z"] == [522, 780, 1500, 3000] and v["inv"] == 10.0
assert we.compute_inversion_profile(hourly(6.0, 3.0, -1.0), 0, 522) == (522, 0.0)
assert we.compute_inversion_profile(hourly(6.0, 3.0, -1.0), 0) == (we.ELEV, 0.0)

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
          "višine so poudarjene 1,5-krat", "Megla je sklep"):
    assert s in html, s
assert "noindex" not in html and "@" + "KRATKO" not in html
assert "kraj === 'gornji-grad'" in js, "meritev smeta imeti samo Rečica in Gornji Grad"
assert "@" + "KRAJI" not in html
assert "ne meritev" in js and "prefers-reduced-motion" in js
assert "https://api.meteorec.si" in js and "workers.dev" not in js + html and "open-meteo.com" not in js

# 7) naslovnica: pečata sta sveža (Cloudflare hrani .js/.css leto dni), kartica loči meritev in model, koda je lena
import generate_zivi_relief_page as gp  # noqa: E402
with open(gp.HOME, encoding="utf-8") as f:
    home = f.read()
assert gp.stamp_home(home) == home, "poženi python3 tools/generate_zivi_relief_page.py"
for n in ("relief.js", "stage.css", "relief.css"):
    assert gp.ver(n) in html, n
assert "Izmerjena je samo točka na Rečici" in home and "megla je sklep" in home
assert '<script src="/zivi-relief/' not in home

# 8) povzetek: predznak, ednina razpona, brez inverzije
def nap(c0, c1, inv):
    return {"izdano": "2026-12-22T16:38+00:00", "ure": [{"t": "2026-12-23T06:00", "z": [366, 1500], "c": [c0, c1], "izoterma": 1234, "inv": inv}]}


k = gp.kratko(nap(-6.2, 3.8, 10.0))
assert "17.38" in k and "–6" in k and "23. 12. ob 6. uri" in k and "približno 1230" in k, k
assert "Izrazite inverzije model ne napoveduje" in gp.kratko(nap(6, -1, 0))
print("✓ test_relief")
