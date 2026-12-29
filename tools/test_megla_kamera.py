#!/usr/bin/env python3
"""tools/test_megla_kamera.py — »Možna megla« na naslovnici (29. 12. 2026): vlaga jo samo nakaže, podnevi odloči slika kamere.

Decembra je bila vlaga > 91 % ob brezvetrju skoraj ves dan, megle pa skoraj nikoli (kamera: 854 posnetkov po starem pravilu, zabrisanih ~50).
Test požene PRAVE funkcije iz app.js na točkah iz pravih posnetkov (tools/megla_kamera_vzorci.json: izreza dreves in neba, vsaka 17. točka).
Če telefon premakneš, izreza (KAM_IZREZ) in vzorci ne veljajo več: umeri znova. Zaženi:  python3 tools/test_megla_kamera.py
"""
import json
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


rgba = "(v=>{const o=[];for(let i=0;i<v.length;i+=3)o.push(v[i],v[i+1],v[i+2],255);return o;})"
names = ["KAM_VELJA_MS", "KAM_KONTRAST", "_kam", "_meglaIzSlike", "_kamMegla", "_meglaPogoji", "_modelMegla", "_meglaZdaj"]
pre = "var _forecastHours=[];"
V = json.loads(read("tools/megla_kamera_vzorci.json"))
WANT = {k: k.startswith("megla") for k in V}
calls = [{"expr": f"_meglaIzSlike({rgba}({json.dumps(v['drevesa'])}),{rgba}({json.dumps(v['nebo'])}))"} for v in V.values()]
calls.append({"expr": f"_meglaIzSlike({rgba}([9,9,9]),{rgba}([20,22,26]))"})
r = js("app.js", names, calls, prelude=pre)
for (k, want), got in zip(WANT.items(), r):
    check(got is want, f"slika »{k}«", f"{got}, pričakovano {want}")
check(r[-1] is None, "pretemna slika ni presoja", str(r[-1]))
check(sum(WANT.values()) == 2 and len(WANT) == 5, "vzorci: dva meglena, trije brez megle")

OBS = "{humidity:%s,uv:0,metric:{windSpeed:%s}}"


def zdaj(kam, wmo, hum=99, wind=0, zamik=0):
    return {"expr": f"(_kam={kam},_forecastHours=[{{t:new Date(Date.now()+{zamik}*36e5),wmo:{wmo}}}],_meglaZdaj({OBS % (hum, wind)}))"}


sveza = "{t:Date.now()-6e5,megla:%s}"
r = js("app.js", names, [
    zdaj(sveza % "false", 45), zdaj(sveza % "true", 3), zdaj("null", 3), zdaj("null", 45), zdaj("null", 48),
    zdaj("{t:Date.now()-31*6e4,megla:true}", 3), zdaj("{t:Date.now()-31*6e4,megla:false}", 45), zdaj(sveza % "null", 3),
    zdaj(sveza % "true", 45, hum=80), zdaj(sveza % "true", 45, wind=8), zdaj("null", 45, zamik=3),
], prelude=pre)
for got, want, name in zip(r, [False, True, False, True, True, False, True, False, False, False, False], [
        "kamera vidi daleč: ni megle, tudi če jo kaže model", "kamera vidi meglo", "brez kamere sama vlaga ni dovolj", "brez kamere: vlaga in model",
        "ivjasta megla v modelu", "stara slika ne potrdi megle", "stara slika megle ne ovrže", "pretemna slika: odloči model",
        "kamera sama megle ne razglasi (suh zrak)", "veter meglo izključi", "model za čez tri ure ne velja za zdaj"]):
    check(got is want, name, str(got))

r = js("app.js", ["_qaBrezMegle"], [{"expr": f"_qaBrezMegle([{{t:new Date(),wmo:45}},{{t:new Date(Date.now()+72e5),wmo:45}}],{k}).map(h=>h.wmo)"} for k in ("false", "true", "null")],
       prelude="var _QA_FOG=[45,48];")
check(r == [[3, 45], [45, 45], [45, 45]], "ploščica: kamera popravi samo tekočo uro modela", str(r))

app, cam = read("app.js"), read("cam/cam.js")
base = [re.search(p, s).group(1) for p, s in ((r"KAM_BASE='([^']+)'", app), (r"DEFAULT_BASE = '([^']+)'", cam))]
check(base[0] == base[1], "naslov kamere je v app.js in cam.js isti", str(base))
check(app.count("cond='fog'") == 2 and len(re.findall(r"_meglaZdaj\(obs\)\)\s*cond='fog'", app)) == 2, "ozadje in risba o megli ne odločata sama")
check(cam.count("crossOrigin = 'anonymous'") == 2, "kartica kamere uporabi isti prenos slike")
look = app[app.index("async function _poglejKamero"):]
look = look[:look.index("\n}\n")]
check("_isNightAt(" in look and "_kamPoskus<29e4" in look and "!_meglaPogoji(obs)" in look, "slika se prenese samo podnevi, ob vlagi in največ na 5 minut")
check(app.count("_kamMegla()!==false") == 5, "besedila o megli odpadejo, ko kamera vidi daleč", str(app.count("_kamMegla()!==false")))

print(f"{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
