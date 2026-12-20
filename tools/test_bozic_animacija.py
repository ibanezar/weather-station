#!/usr/bin/env python3
"""Test animacije »Božič v dolini 2019–2025« (tools/bozic_animacija.py).

Varuje: (1) da so vse številke v animaciji NEODVISNO ponovno prebrane iz history.json (Rečica) in data/arso-sneg-postaje/daily-1748.json
(Gornji Grad), (2) da so uporabljene samo meritve (ne ERA5) in samo zunanja polja, (3) da so trditve v besedilu (najnižja, najvišja, 3 od 7,
2 od 7, največ snega) skladne s podatki, (4) da je prizorov toliko, kot jih časovnica zahteva, in da se ne prekrivajo, (5) da JS veljavno
razčleni (node --check), (6) da v izhodu ni notranjih meritev.
Poženi: python3 tools/test_bozic_animacija.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozic_animacija as ba  # noqa: E402

ROOT = ba.ROOT
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("✗", msg)


def main():
    D = ba.build_data()
    H = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    H = H.get("days", H) if "days" in H else H
    G = json.load(open(os.path.join(ROOT, "data", "arso-sneg-postaje", "daily-1748.json"), encoding="utf-8"))
    gd = {r[0]: r for r in G["days"]}
    check(G["fields"][:2] == ["date", "snow_depth_cm"], "ARSO polja se niso spremenila")

    n = 0
    for yi, y in enumerate(ba.YEARS):
        for di, d in enumerate(ba.DAYS):
            k = f"{y}-12-{d}"
            c = D["cells"][yi][di]
            h = H[k]
            check(h.get("src") != "era5", f"{k}: ERA5 ni meritev")
            check(c["tmax"] == h["tempHigh"] and c["tmin"] == h["tempLow"] and c["pr"] == h["precipTotal"], f"{k}: Rečica se ne ujema")
            check(c["snow"] == gd[k][1] and c["new"] == gd[k][2], f"{k}: Gornji Grad se ne ujema")
            check(c["tmin"] <= c["tmax"], f"{k}: razpon temperature")
            check(ba.SCALE_LO <= c["tmin"] and c["tmax"] <= ba.SCALE_HI, f"{k}: izven lestvice")
            n += 1
    check(n == 21, "21 dni")

    # trditve
    st = D["stats"]
    allc = [c for r in D["cells"] for c in r]
    check(st["tmin"] == min(c["tmin"] for c in allc) and st["tmax"] == max(c["tmax"] for c in allc), "skrajni vrednosti")
    check(st["n_snow"] == sum(1 for r in D["cells"] if any(c["snow"] >= 1 for c in r)), "število let z odejo")
    check(st["n_xmas"] == sum(1 for r in D["cells"] if r[1]["snow"] >= 1), "število božičev z odejo")
    check(st["big"] == max(c["snow"] for c in allc), "največ snega")
    txt = " ".join(s["head"] + " " + " ".join(s["sub"]) for s in D["scenes"])
    check("−7,3" in txt and "14,2" in txt and "3 od 7" in txt and "2 od 7" in txt, "povzetek v besedilu")
    check(not re.search(r"\d\.\d", txt), "decimalna pika v besedilu")

    # časovnica
    sc = D["scenes"]
    check(len(sc) == 1 + len(ba.YEARS) + 4, "število prizorov")
    check(all(abs(sc[i]["b"] - sc[i + 1]["a"]) < 1e-6 for i in range(len(sc) - 1)), "prizori so strnjeni")
    check(abs(sc[-1]["b"] - D["total"]) < 1e-6, "konec = trajanje")
    check(all(len(s["sub"]) <= 2 for s in sc), "največ dve vrstici podnaslova")
    check(D["total"] <= 45, "video ni predolg")

    # notranje meritve ne smejo v izhod
    blob = json.dumps(D, ensure_ascii=False) + ba.STATIC_SVG + ba.JS
    check(not re.search(r"indoor|tempinf|humidityin|notranj", blob, re.I), "notranje meritve v animaciji")

    # JS
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "a.js")
        open(p, "w", encoding="utf-8").write(ba.JS)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        check(r.returncode == 0, "JS ni veljaven: " + r.stderr[:300])
    html = ba.inline_html(D)
    check("Brez zvoka" in html and "neogrevan" in html, "opombe v napisu")
    check("ARSO" in html, "navedba vira ARSO")

    if FAILS:
        print(f"\n✗ {len(FAILS)} napak")
        sys.exit(1)
    print("✓ test_bozic_animacija: vse v redu")


if __name__ == "__main__":
    main()
