#!/usr/bin/env python3
"""Test izračuna vrha odboja za prototip »Radar v 3D« (tools/build_radar3d.py) in oblike objavljenih datotek."""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_radar3d as r3  # noqa: E402

napake = []


def ok(p, ime):
    print(("ok   " if p else "NAPAKA ") + ime)
    if not p:
        napake.append(ime)


r, h = r3.snop(np.array([93.0]), math.radians(0.5), 1.03)
ok(abs(h[0] - 2.35) < 0.05, "snop 0,5° s Puntijarke je nad Rečico na ~2,4 km")
ok(r[0] >= 93, "poševna razdalja ni krajša od razdalje po tleh")
hh = np.array([[2.0], [4.0], [7.0], [10.0]])
vrh = lambda *d: r3.vrh_stolpca(np.array([[x] for x in d], float), hh)[0]
P = r3.TOP_DBZ
ok(np.isnan(vrh(-20, -20, -20, -20)), "brez odboja je višina neznana, ne 0")
ok(4 < vrh(30, P + 5, P - 5, -20) < 7, "vrh je med zadnjim mokrim in prvim suhim snopom")
ok(vrh(30, 30, 30, 30) == 10, "odboj v najvišjem snopu: vrh ni višji od njega")
ok(vrh(P + 5, P - 5, 40, -20) < 4, "odboj nad suho vrzeljo je motnja")
ok(4 < vrh(-20, P + 10, -20, -20) < 7, "suh najnižji snop (oblak nad njim) ne izniči odboja višje")
ok(np.isnan(vrh(np.nan, np.nan, np.nan, np.nan)), "zunaj dosega ni višine")
j = np.zeros((3, 30), int)
j[:, 10:12] = 13                 # proga
j[:, 16:28] = 9                  # širok naliv
c = r3.brez_prog(j)
ok(c[1, 10] == 0 and c[1, 22] == 9, "ozka proga odpade, širok naliv ostane")

T = json.load(open(os.path.join(r3.OUT, "teren.json"), encoding="utf-8"))
ok(len(T["z"]) == T["ny"] and all(len(v) == T["nx"] for v in T["z"]), "teren: oblika mreže")
z = np.cumsum(T["z"], axis=1) * T["q"]
i = round((T["lat"][0] - 46.3258) / (T["lat"][0] - T["lat"][1]) * (T["ny"] - 1))
j = round((14.9211 - T["lon"][0]) / (T["lon"][1] - T["lon"][0]) * (T["nx"] - 1))
ok(330 < z[i, j] < 520, f"teren pri Rečici je dno doline ({z[i, j]} m)")
ok(2300 < z.max() < 3900 and z.min() >= 0, "teren: razpon višin")
D = json.load(open(os.path.join(r3.OUT, "posnetek.json"), encoding="utf-8"))
ok(D["mmh"] == r3.MMH, "posnetek ima isto lestvico")
for o in D["okvirji"]:
    idx = np.cumsum(o["i"])
    if not (len(o["i"]) == len(o["j"]) == len(o["v"]) and idx.max() < T["nx"] * T["ny"] and max(o["v"]) * D["qv"] < 16):
        ok(False, "okvir " + o["t"])
ok(len(D["okvirji"]) >= 12, "posnetek ima uro okvirjev")
# Stran in kartica na naslovnici: ista lestvica in sveži pečati (Cloudflare hrani JS/CSS leto dni).
import generate_radar3d_page as stran  # noqa: E402
js = open(os.path.join(r3.OUT, "radar3d.js"), encoding="utf-8").read()
ok("[null, " + ", ".join(f"'{b}'" for b in stran.BARVE) + "]" in js, "lestvica na strani = lestvica v risbi")
html = open(os.path.join(r3.OUT, "index.html"), encoding="utf-8").read()
ok(all(stran.ver(p) in html for p in ("/radar-3d/radar3d.js", "/radar-3d/stage.css", "/radar-3d/radar3d.css")), "pečati na strani so sveži")
dom = open(stran.HOME, encoding="utf-8").read()
ok(stran.stamp_home(dom) == dom, "pečati v kartici na naslovnici so sveži")
ok("linear-gradient(90deg," + ",".join(stran.BARVE) + ")" in dom, "lestvica v kartici = lestvica na strani")

print("\nVse v redu" if not napake else f"\n{len(napake)} napak")
sys.exit(1 if napake else 0)
