#!/usr/bin/env python3
"""tools/test_naslovnica_skladnost.py — naslovnica ne sme trditi dveh stvari o istem trenutku (24. 12. 2026).

Pregled 24. 12. 2026 je našel: pasica z obvestilom naše postaje je imela oznako »ARSO«; ob izmerjenih 0,9 °C je urni trak
pisal »zdaj 4°«; glavna kartica je pravila »Možna megla«, ploščica pa »Ne kaže, vidljivost dobra«. Test požene PRAVO kodo
iz app.js in preveri še vrstni red: nad hero kartico ni pasic, ki ne odgovarjajo na »kakšno je vreme zdaj«.
Zaženi:  python3 tools/test_naslovnica_skladnost.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from test_parity import js  # noqa: E402

CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


print("oznaka vira v pasici opozoril")
OWN = "{title:'Blizu zmrzišča',desc:'hladno'}"
OFF = "{title:'Veter',desc:'rumeno',official:true}"
r = js("app.js", ["alertBarLabel", "alertBarSegments"], [
    {"expr": f"[alertBarLabel([{OWN}]),alertBarSegments([{OWN}])]"},
    {"expr": f"[alertBarLabel([{OFF}]),alertBarSegments([{OFF}])]"},
    {"expr": f"[alertBarLabel([{OFF},{OWN}]),alertBarSegments([{OFF},{OWN}])]"},
])
check(r[0] == ["Postaja", ["Blizu zmrzišča — hladno"]], "obvestilo postaje ni ARSO", str(r[0]))
check(r[1] == ["ARSO", ["Veter — rumeno"]], "uradno opozorilo je ARSO", str(r[1]))
check(r[2] == ["ARSO", ["Veter — rumeno", "Postaja: Blizu zmrzišča — hladno"]], "mešana pasica loči vira", str(r[2]))

print("urni trak")
r = js("app.js", ["cuHourlyTemps", "ANCHOR_MAX_AGE_MIN"], [
    {"expr": "cuHourlyTemps([1,2,3],[1.4,2,3],0.5,5)"},
    {"expr": "cuHourlyTemps([1,2,3],[1.4,2,3],0.5,31)"},
    {"expr": "cuHourlyTemps([1,2,3],[1.4,2,3],null,5)"},
])
check(r[0] == [0.5, 2, 3], "»zdaj« je sveža meritev, ostalo zasidrana napoved", str(r[0]))
check(r[1] == [1.4, 2, 3] and r[2] == [1.4, 2, 3], "brez sveže meritve ostane napoved", str(r[1:]))

print("megla in zmrzal")
NONE = "{state:'none',pill:'Ne',val:'Ne kaže',sub:'v 24 h'}"
r = js("app.js", ["_qaFogNow"], [
    {"expr": f"_qaFogNow({NONE},true)"},
    {"expr": f"_qaFogNow({NONE},false)"},
    {"expr": "_qaFogNow({state:'near',pill:'Možna',val:'5:00'},true)"},
])
check(r[0]["state"] == "near" and r[0]["pill"] == "Možna" and r[0]["val"] == "Zdaj", "megla zdaj ni »Ne«", str(r[0]))
check(r[0]["facts"] == [["Model, naslednjih 24 ur", "megle ne kaže"]], "model ostane naveden", str(r[0]["facts"]))
check(r[1]["pill"] == "Ne" and r[2]["val"] == "5:00", "sicer ostane odgovor modela", str(r[1:]))

app = read("app.js")
fog = app[app.index("  fog(hrs){"):]
fog = fog[:fog.index("},") + 2]
check("vidljivost dobra" not in fog, "ploščica megle ne trdi vidljivosti (nihče je ne meri)")
frost = app[app.index("  frost(hrs0){"):app.index("  rain(hrs){")]
check("_anchoredHours(hrs0)" in frost and "h.raw" in frost, "zmrzal bere zasidrane ure, surovi model navede posebej")

print("vrstni red na strani")
html = read("index.html")
hero = html.index('class="hero hero-b')
tab = html.index('id="tab-current"')
for name, needle in (("WeatherNext", 'class="wn-promo'), ("Božiček", "<!-- BOZIC-PASICA:START")):
    if needle in html:   # Božična pasica odpade 26. 12.
        check(html.index(needle) > hero > tab, f"{name} je pod hero kartico")
promo = re.search(r'<a class="wn-promo[^"]*"', html)
check(promo is None or "simple-keep" in promo.group(0), "WeatherNext ostane viden v preprostem pogledu")

print(f"\n{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
