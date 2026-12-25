#!/usr/bin/env python3
"""
tools/build_snezak_kraji.py -- snezak/kraji.json: kraji za /snezak/ (ENKRATNO, ročno; rabi dem.npy iz tools/build_prvo_sonce.py).

Imena, koordinate in višine so iz prvo-sonce/kraji.json. Dodano je obzorje po azimutih 90, 100, … 270° (mediana petih točk do 300 m okoli kraja),
da hrib nad krajem zakrije sonce tudi snežaku.   Raba: python3 tools/build_snezak_kraji.py --dem pot/dem.npy
Po spremembi seznama je treba znova dobiti napoved (tools/snezak_vreme.py): vreme.bin je v istem vrstnem redu.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_storm_map import SLO_POLY  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem", required=True)
    z = np.load(ap.parse_args().dem, mmap_mode="r")
    S = json.load(open(os.path.join(ROOT, "prvo-sonce", "kraji.json"), encoding="utf-8"))["kraji"]
    r = np.geomspace(150, 60000, 420)
    pad = r ** 2 / (2 * 6371000) * .87
    out = []
    for ime, lat, lon, preb, m in sorted((k[:5] for k in S), key=lambda k: k[0]):
        O = []
        for dy, dx in ((0, 0), (250, 0), (-250, 0), (0, 250), (0, -250)):
            la, lo = lat + dy / 111195, lon + dx / 111195 / math.cos(math.radians(lat))
            v = []
            g = z[int((47 - la) * 3600), int((lo - 13) * 3600)] * .25 + 1.5
            for a in range(90, 271, 10):
                b = -9.
                for d in (-3, 0, 3):
                    A = math.radians(a + d)
                    y = ((47 - la - r * math.cos(A) / 111195) * 3600).astype(int)
                    x = ((lo - 13 + r * math.sin(A) / 111195 / math.cos(math.radians(la))) * 3600).astype(int)
                    ok = (y >= 0) & (x >= 0) & (y < z.shape[0]) & (x < z.shape[1])
                    b = max(b, float(np.max((z[y[ok], x[ok]] * .25 - g - pad[ok]) / r[ok]))) if d else b
                v.append(max(0, math.degrees(math.atan(b))))
            O.append(v)
        out.append([ime, round(lat, 3), round(lon, 3), preb, m, [round(x) for x in np.median(O, 0)]])
    with open(os.path.join(ROOT, "snezak", "kraji.json"), "w", encoding="utf-8") as f:
        json.dump({"polja": ["ime", "lat", "lon", "prebivalci", "višina_m", "obzorje_90_270"], "kraji": out, "obris": SLO_POLY}, f, ensure_ascii=False, separators=(",", ":"))
    print(len(out), "krajev;", *(f"{k[0]} {k[5]}" for k in out if k[0] in ("Solčava", "Koper", "Mojstrana")), sep="\n")


if __name__ == "__main__":
    main()
