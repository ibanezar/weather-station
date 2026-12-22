#!/usr/bin/env python3
"""
tools/relief_kraji.py — kraji »Živega reliefa« poleg Rečice: smer pogleda in vrhovi (ime, koordinate in višina kraja so
iz generate_seo_pages.NEARBY_TOWNS, ne podvojeno).

Azimuti so izbrani v DEM-u: kraj je z 9 km oddaljene kamere viden, za njim so prepoznavni vrhovi. Solčava gleda po
dolini navzdol, ker jo v drugih smereh zakrijejo bližnja pobočja. `fx` je sredina izreza na ozkem zaslonu (enote prizora).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

# Vrh se podpiše le, če je v DEM-u ob koordinati vrh te višine (±60 m) in je viden (build_meteorec_cover.find_peaks).
VRHOVI = [("Ojstrica", 46.3636, 14.6372, 2350), ("Raduha", 46.4100, 14.7381, 2062), ("Smrekovec", 46.4183, 14.8983, 1577),
          ("Peca", 46.5056, 14.7578, 2125)]

POGLEDI = {
    "mozirje": (286, 780, "Pogled čez Mozirje proti zahodu."),
    "nazarje": (327, 800, "Pogled čez Nazarje proti severozahodu."),
    "ljubno-ob-savinji": (292, 826, "Pogled čez Ljubno ob Savinji proti zahodu."),
    "gornji-grad": (276, 980, "Pogled čez Gornji Grad proti zahodu."),
    "luce": (277, 820, "Pogled čez Luče proti zahodu."),
    "solcava": (87, 860, "Pogled čez Solčavo proti vzhodu, po dolini Savinje navzdol."),
}


def kraji():
    towns = {t["slug"].replace("vreme-", ""): t for t in seo.NEARBY_TOWNS}
    return [{"id": k, "ime": towns[k]["town"], "loc": towns[k]["loc"], "lat": towns[k]["lat"], "lon": towns[k]["lon"],
             "elev": towns[k]["elev"], "az": az, "fx": fx, "pogled": p} for k, (az, fx, p) in POGLEDI.items()]
