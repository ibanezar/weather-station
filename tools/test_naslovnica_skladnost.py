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

print("možen sneg v dnevu")
SNOW = ["cuSnow", "arsoSnowText", "cuSnowCard", "cuSnowDetail", "cuSnowTag", "cuDaySky", "cuHourCode", "CU_RAIN_TO_SNOW", "CU_SNOW_MAX_C", "CU_SNOW_LIKELY_C", "CU_SNOW_MIN_MM", "CU_SNOW_CODES", "CU_ICE_CODES"]
PRE = ("const _fmtN=(v,d)=>v.toFixed(d).replace('.',','),fmt=_fmtN,_ico=n=>'['+n+']',_galEsc=x=>x.replace(/</g,'&lt;'),"
       "_wmoCat=c=>'k'+c,_wmoImg=c=>'i'+c,_wmoTxt=c=>'t'+c;")


def day(rows, date="2027-01-02"):
    """rows: (ura, temperatura, mm, koda) -> urna napoved kot jo vrne Open-Meteo."""
    return ("{time:[" + ",".join(f"'{date}T{x[0]:02d}:00'" for x in rows) + "],"
            + ",".join(f"{k}:[" + ",".join(str(x[i]) for x in rows) + "]" for i, k in ((1, "temperature_2m"), (2, "precipitation"), (3, "weather_code"))) + "}")


# prava napoved z 30. 12. 2026 za 2. 1. 2027: topel dan, zvečer 22 mm pri 0,6-1,1 °C, model vse šteje za dež
REAL = day([(14, 11, 1.9, 61), (16, 6.8, 2.4, 61), (17, 5.4, 2.6, 63), (18, 1.1, 3.9, 63), (19, 1.1, 4.7, 63), (20, .6, 4.1, 63), (21, .7, 4.1, 63), (22, .8, 4.1, 63), (23, .8, 1.3, 61)])
D = "'2027-01-02'"
r = js("app.js", SNOW, [
    {"expr": f"cuSnow({D},{REAL})"},
    {"expr": f"cuSnowCard(cuSnow({D},{REAL}),cuDaySky(63,cuSnow({D},{REAL})))"},
    {"expr": f"cuSnowDetail(cuSnow({D},{REAL}),{{shortFcst_sl:'sneženje',precip:59.8}},'Ljubno')"},
    {"expr": f"cuSnow({D}," + day([(10, 2.1, 9, 63), (11, 5, 9, 63)]) + ")"},           # pretoplo
    {"expr": f"cuSnow({D}," + day([(10, .5, .9, 61)]) + ")"},                          # premalo
    {"expr": f"cuSnow({D}," + day([(10, -1, 9, 66)]) + ")"},                           # zmrzujoč dež
    {"expr": f"cuSnow({D}," + day([(2, 1, 9, 61)], "2027-01-03") + ")"},               # drug dan
    {"expr": f"cuSnow({D}," + day([(4, 0, 8, 73), (5, 2, 2, 73)]) + ")"},              # sneg po modelu
    {"expr": f"cuSnow({D},{REAL},'2027-01-02T23:00')"},                                # pretekle ure
    {"expr": f"cuSnowCard(cuSnow({D}," + day([(4, 0, 8, 73)]) + "),cuDaySky(73,null))"},   # opis sneg že omenja: pove količino
    {"expr": "[cuSnowDetail(null,{shortFcst_sl:'delno oblačno'},''),cuSnowDetail(null,undefined,''),arsoSnowText({shortFcst_sl:'snežne plohe'})]"},
    {"expr": f"[null,{{shortFcst_sl:'sneženje'}}].map(a=>cuSnow({D}," + day([(10, 1.8, 8, 63)]) + ",null,a)).map(x=>[x.likely,x.lo,x.hi])"},
    {"expr": f"[[80," + day([(8, 7, 30, 80), (18, 1.3, 6, 63), (20, 1.5, 12, 63)]) + f"],[95,{REAL}],[63," + day([(10, .5, 9, 63), (11, 2.5, 2, 63)]) + "],[63," + day([(4, 1, 5, 63), (10, 4, 6, 63)])
             + "],[63," + day([(4, 1, 2, 63), (10, 4, 9, 63)]) + "],[63," + day([(4, 1.9, 9, 63)]) + f"],[3," + day([(4, 1, 0, 3)])
             + f"]].map(([c,h])=>{{const s=cuDaySky(c,cuSnow({D},h));return [s.wx,s.txt,s.snow]}})"},
    {"expr": "[cuHourCode(63,4,1.4),cuHourCode(80,.3,.5),cuHourCode(65,9,0),cuHourCode(63,4,1.7),cuHourCode(63,0,0),cuHourCode(66,2,-1),cuHourCode(3,0,-5),cuHourCode(73,1,0),cuHourCode(63,2,null)]"},
    {"expr": f"cuSnowCard(cuSnow({D}," + day([(10, 1.9, 8, 63)]) + f"),cuDaySky(63,cuSnow({D}," + day([(10, 1.9, 8, 63)]) + ")))"},
], prelude=PRE)
check(r[12][0] == ["snow", "Dež, nato sneg", True], "dan s toplim dežjem in večernim snegom", str(r[12][0]))
check(r[12][1] == ["k95", "t95", False], "nevihta ostane nevihta", str(r[12][1]))
check(r[12][2] == ["snow", "t73", True] and r[12][3] == ["snow", "Sneg, nato dež", True], "pretežno sneg in obrnjen vrstni red", str(r[12][2:4]))
check([x[2] for x in r[12][4:]] == [False] * 3, "malo snega, negotov sneg in suh dan ne spremenijo opisa", str(r[12][4:]))
check(r[13] == [73, 71, 75, 63, 63, 66, 3, 73, 63], "koda ure ob ledišču", str(r[13]))
check("možen sneg" in r[14], "negotov sneg ostane oznaka", str(r[14]))
check(r[11] == [[False, 0, 10], [True, 2, 10]], "pri 1,8 °C možen, ob strinjanju ARSO verjeten", str(r[11]))
check(r[0] and round(r[0]["mm"], 1) == 22.2 and (r[0]["lo"], r[0]["hi"], r[0]["when"]) == (5, 20, "zvečer"), "topel dan z večernim ohlajanjem", str(r[0]))
check("5–20\u00a0cm" in r[1] and "zvečer" in r[1], "kartica pove količino snega", str(r[1]))
check(all(x in r[2] for x in ("Verjeten sneg: 5 do 20", "22,2", "0,6 do 1,1", "Med 18. in 23. uro", "ARSO</b> (Ljubno): sneženje", "59,8")), "podrobnosti", str(r[2]))
check(r[3:7] == [None] * 4, "brez lažnega snega (toplo, malo, zmrzujoč dež, drug dan)", str(r[3:7]))
check((r[7]["lo"], r[7]["hi"], r[7]["when"]) == (5, 10, "ponoči"), "sneg po modelu ima spodnjo mejo", str(r[7]))
check(round(r[8]["mm"], 1) == 1.3, "pretekle ure ne štejejo", str(r[8]))
check("4–10\u00a0cm" in r[9], "sneg po modelu ima količino", str(r[9]))
check( r[10] == ["", "", "snežne plohe"], "brez podvajanja in brez praznih vrstic", str(r[9:]))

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
fog = app[app.index("  fog(hrs0){"):]
fog = fog[:fog.index("},") + 2]
check("vidljivost dobra" not in fog, "ploščica megle ne trdi vidljivosti (nihče je ne meri)")
frost = app[app.index("  frost(hrs0){"):app.index("  rain(hrs){")]
check("_anchoredHours(hrs0)" in frost and "h.raw" in frost, "zmrzal bere zasidrane ure, surovi model navede posebej")

print("vrstni red na strani")
html = read("index.html")
hero = html.index('class="hero hero-b')
tab = html.index('id="tab-current"')
if 'class="wn-promo' in html:
    check(html.index('class="wn-promo') > hero > tab, "WeatherNext je pod hero kartico")
check("BOZIC-" not in html and "bz-kapa" not in html, "božična kapa in pasica sta odstranjeni (26. 12. 2026)")
promo = re.search(r'<a class="wn-promo[^"]*"', html)
check(promo is None or "simple-keep" in promo.group(0), "WeatherNext ostane viden v preprostem pogledu")

print(f"\n{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
