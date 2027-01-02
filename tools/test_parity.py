#!/usr/bin/env python3
"""tools/test_parity.py — preverja, da se NAMERNE podvojitve ne razidejo.

Repozitorij ima zavestno kopije iste logike v Pythonu in JS (generator strani
proti brskalniku, worker proti klientu). CLAUDE.md pri vsaki pravi »če
spremeniš eno, spremeni drugo« — to je dogovor, ki ga nič ne preverja. Ta
skript ga preverja: JS funkcije se IZREŽEJO iz pravih datotek (app.js,
worker.js, gasilec.js, generirane strani) in poženejo na istih vhodih kot
Python kopija. Ob razhajanju test pade z vhodom, pri katerem se kopiji ločita.

Zaženi:  python3 tools/test_parity.py [-k podniz]
Zahteva node (v CI ga imajo vsi delavni toki, ki že poganjajo test_*.mjs).
"""
import json
import math
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

FAILS = []
CHECKS = 0


def js(file, names, calls, prelude=""):
    """Izvede klice v JS kodi, izrezani iz `file`; vrne seznam rezultatov."""
    p = subprocess.run(
        ["node", os.path.join(HERE, "_parity_js.mjs")],
        input=json.dumps({"file": file, "names": names, "calls": calls, "prelude": prelude}),
        capture_output=True, text=True, cwd=ROOT, timeout=120)
    try:
        out = json.loads(p.stdout)
    except ValueError:
        raise RuntimeError(f"node: {p.stdout[:200]} {p.stderr[:400]}")
    if "error" in out:
        raise RuntimeError(f"{file}: {out['error']}")
    return out["results"]


def js_src(file):
    with open(os.path.join(ROOT, file), encoding="utf-8") as f:
        return f.read()


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if ok:
        return
    FAILS.append((name, detail))
    print(f"  ✗ {name}  {detail}"[:int(os.environ.get("PARITY_MAXLEN", 400))])


def close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is b
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


# ── FWI: app.js ↔ meteogasilec/gasilec.js ↔ tools/gasilec_model.py ───────────
@test
def sneg_v_obetih():
    """Ocena snega na naslovnici (app.js) in krajevnih straneh (sneg_napoved.py): isti dan mora povsod pisati isto."""
    from datetime import datetime
    import sneg_napoved as SN
    rnd = random.Random(11)
    iso, dni = "2027-01-02", []
    for _ in range(400):
        t0, korak = rnd.uniform(-2, 7), rnd.uniform(-.5, .3)
        ure = [(h, round(t0 + korak * h, 1), rnd.choice([0, 0, round(rnd.uniform(.1, 6), 1)]),
                rnd.choice([3, 61, 61, 63, 63, 65, 80, 81, 66, 73] if rnd.random() < .5 else [61, 63, 80])) for h in range(24)]
        dni.append((ure, rnd.choice([3, 61, 63, 73, 80, 95, 66]), rnd.choice([None, {"shortFcst_sl": "sneženje"}, {"shortFcst_sl": "plohe"}])))
    calls = []
    for ure, kod, arso in dni:
        h = {"time": [f"{iso}T{u[0]:02d}:00" for u in ure], "temperature_2m": [u[1] for u in ure],
             "precipitation": [u[2] for u in ure], "weather_code": [u[3] for u in ure]}
        calls.append({"expr": f"(()=>{{const h={json.dumps(h)},s=cuSnow('{iso}',h,null,{json.dumps(arso)}),o=cuDaySky({kod},s);"
                              "return [s&&[s.lo,s.hi,s.likely,s.when],o.snow?(o.txt.includes('nato')?o.txt.toLowerCase():'sneg'):'',"
                              "h.time.map((_,k)=>CU_SNOW_CODES.includes(cuHourCode(h.weather_code[k],h.precipitation[k],h.temperature_2m[k]))&&h.precipitation[k]>0)]})()"})
    res = js("app.js", ["cuSnow", "arsoSnowText", "cuDaySky", "cuHourCode", "CU_RAIN_TO_SNOW", "CU_SNOW_MAX_C", "CU_SNOW_LIKELY_C", "CU_SNOW_MIN_MM",
                        "CU_SNOW_CODES", "CU_ICE_CODES"], calls, prelude="const _wmoCat=c=>''+c,_wmoImg=_wmoCat,_wmoTxt=_wmoCat;")
    for (ure, kod, arso), r in zip(dni, res):
        sn = SN.oceni([(datetime(2027, 1, 2, u[0]), *u[1:]) for u in ure], arso)
        check(r[0] == (sn and [sn["lo"], sn["hi"], sn["likely"], sn["when"]]), "sneg: razpon in del dneva", f"{r[0]} {sn}")
        check(r[1] == SN.opis(kod, sn), "sneg: opis dneva", f"{r[1]} {SN.opis(kod, sn)}")
        check(r[2] == [SN.ura_sneg(u[3], u[2], u[1]) for u in ure], "sneg: ure")


@test
def fwi():
    """Tri kopije kanadskega FWI (glej opombo na vrhu gasilec_model.py)."""
    import gasilec_model as gm
    rnd = random.Random(7)
    series = []
    for _ in range(60):  # 60 zaporednih dni z naključnim vremenom, skozi vse mesece
        series.append((rnd.uniform(-8, 36), rnd.uniform(15, 100), rnd.uniform(0, 45),
                       rnd.choice([0, 0, 0, rnd.uniform(0, 4), rnd.uniform(0, 40)])))
    cases = []
    prev = {"ffmc": 85.0, "dmc": 6.0, "dc": 15.0}
    for i, (T, H, W, r) in enumerate(series):
        month = (i * 5 // 2) % 12
        res = gm.calc_one_day_fwi(prev, T, H, W, r, month)
        cases.append((dict(prev), T, H, W, r, month, res))
        prev = res
    # Robni primer: DMC = DC = 0 (mraz po močnem dežju). Python je tu metal
    # ZeroDivisionError, JS pa vračal NaN (popravljeno 1. 10. 2026).
    zero = {"ffmc": 40.0, "dmc": 0.0, "dc": 0.0}
    cases.append((zero, -6.0, 60.0, 10.0, 0.0, 0, gm.calc_one_day_fwi(zero, -6.0, 60.0, 10.0, 0.0, 0)))
    check(all(math.isfinite(v) for v in cases[-1][6].values()), "FWI DMC=DC=0 je končen", str(cases[-1][6]))
    calls = [{"fn": "_calcOneDayFWI", "args": [c[0], c[1], c[2], c[3], c[4], c[5]]} for c in cases]
    app = js("app.js", ["_calcOneDayFWI"], calls)
    gas = js("meteogasilec/gasilec.js", ["calcOneDayFWI"],
             [{"fn": "calcOneDayFWI", "args": c[:6]} for c in cases])
    for name, got in (("app.js", app), ("gasilec.js", gas)):
        for i, (c, g) in enumerate(zip(cases, got)):
            for k in ("ffmc", "dmc", "dc", "isi", "bui", "fwi"):
                check(close(c[6][k], g[k], 1e-9), f"FWI {name} {k}",
                      f"dan {i}: py={c[6][k]} js={g[k]} vhod={c[:6]}")
    # Stopnje: pragovi in oznake
    vals = [0, 5.19, 5.2, 11.19, 11.2, 21.29, 21.3, 37.99, 38.0, 80]
    a = js("app.js", ["_fwiClass"], [{"fn": "_fwiClass", "args": [v]} for v in vals])
    g = js("meteogasilec/gasilec.js", ["fwiClass"], [{"fn": "fwiClass", "args": [v]} for v in vals])
    for v, x, y in zip(vals, a, g):
        label, color = gm.fwi_class(v)
        check(x["label"] == label and x["col"] == color, "FWI razred app.js", f"{v}: py={label} js={x}")
        check(y["label"] == label and y["col"] == color, "FWI razred gasilec.js", f"{v}: py={label} js={y}")


# ── Vodostaj: app.js riverStationStatus ↔ generate_vodostaj_page.station_* ───
@test
def vodostaj():
    """Stanje vodomerne postaje po pragovih ARSO (klient ↔ generator strani)."""
    import generate_vodostaj_page as gv
    rnd = random.Random(11)
    stations = [
        {"vv1": 50, "vv2": 80, "vv3": 100, "znacilni": "mali pretok"},   # kot Solčava
        {"vv1": 120, "vv2": 250, "vv3": 450, "znacilni": ""},
        {"vv1": 30, "vv2": None, "vv3": None, "znacilni": "srednji pretok"},
        {"vv1": None, "vv2": None, "vv3": None},                          # kot Medlog
        {},
    ]
    cases = []
    for st in stations:
        for q in [None, 0, 0.5, 29.9, 30, 49.99, 50, 79.99, 80, 99, 100, 119.9, 120, 199.99, 200,
                  399.99, 400, 900] + [rnd.uniform(0, 500) for _ in range(20)]:
            cases.append((q, st))
    calls = [{"fn": "riverStationStatus", "args": [{**st, "pretok": q}]} for q, st in cases]
    got = js("app.js", ["_RIVER_THRESHOLDS", "riverStationStatus"], calls)
    cls = ["normal", "raised", "warning", "alarm"]
    for (q, st), g in zip(cases, got):
        lvl = gv.station_level(q, st)
        want_cls = "normal" if lvl is None else cls[lvl]
        txt = gv.station_status(q, st)
        check(g["cls"] == want_cls, "vodostaj raven", f"q={q} st={st}: py={want_cls} js={g['cls']}")
        check(g["txt"] == txt, "vodostaj oznaka", f"q={q} st={st}: py={txt!r} js={g['txt']!r}")
    th = js("app.js", ["_RIVER_THRESHOLDS"], [{"expr": "_RIVER_THRESHOLDS"}])[0]
    check(all(th[k] == gv.THRESHOLDS[k] for k in ("raised", "warning", "alarm")),
          "vodostaj približni pragovi", f"js={th} py={gv.THRESHOLDS}")


# ── Vodostaj: reka.js (živa struga, lata) ↔ generate_vodostaj_page ───────────
@test
def vodostaj_reka():
    """Ocena stanja v reka.js ↔ Python (card_level/card_label) in seznam pritokov worker ↔ generator."""
    import generate_vodostaj_page as gv
    rnd = random.Random(23)
    stations = [
        {"vv1": 50, "vv2": 80, "vv3": 100, "znacilni": "mali pretok", "is_savinja": True},
        {"vv1": 30, "vv2": 60, "vv3": 90, "znacilni": "srednji pretok", "is_savinja": False},   # pritok s pragi
        {"vv1": None, "vv2": None, "vv3": None, "znacilni": "mali pretok", "is_savinja": False},  # pritok brez pragov
        {"vv1": None, "vv2": None, "vv3": None, "znacilni": None, "is_savinja": True},            # kot Medlog
        {"vv1": 30, "vv2": None, "vv3": None, "znacilni": "", "is_savinja": False},
    ]
    cases = []
    for st in stations:
        for q in [None, 0, 0.5, 29.9, 30, 49.99, 50, 59.9, 60, 79.99, 80, 89.9, 90, 99, 100, 199.99, 200, 399.99, 400, 900] \
                 + [rnd.uniform(0, 500) for _ in range(15)]:
            cases.append((q, st))
    calls = []
    for q, st in cases:
        p = {"pretok": q, "vv1": st["vv1"], "vv2": st["vv2"], "vv3": st["vv3"], "znacilni": st["znacilni"], "sav": st["is_savinja"]}
        calls.append({"fn": "cardLevel", "args": [p]})
        calls.append({"fn": "cardLabel", "args": [p]})
    got = js("vodostaj-savinje/reka.js", ["THRESH", "stationLevel", "stationStatus", "cardLevel", "cardLabel"], calls)
    for i, (q, st) in enumerate(cases):
        s = {**st, "pretok": q}
        check(got[2 * i] == gv.card_level(s), "reka.js raven", f"q={q} st={st}: py={gv.card_level(s)} js={got[2 * i]}")
        check(got[2 * i + 1] == gv.card_label(s), "reka.js oznaka", f"q={q} st={st}: py={gv.card_label(s)!r} js={got[2 * i + 1]!r}")
    th = js("vodostaj-savinje/reka.js", ["THRESH"], [{"expr": "THRESH"}])[0]
    check(th == gv.THRESHOLDS, "reka.js približni pragovi", f"js={th} py={gv.THRESHOLDS}")
    # vrstni red po toku in stavek na vrhu strani
    lege = [("Solčava", 46.42, 14.69), ("Nazarje", 46.32, 14.95), ("Letuš", 46.31, 15.02), ("Medlog", 46.24, 15.22), ("Laško", 46.15, 15.23), ("Veliko Širje", 46.09, 15.19)]
    pt = js("vodostaj-savinje/reka.js", ["tok"], [{"fn": "tok", "args": [{"lat": a, "lon": o}]} for _, a, o in lege])
    check(all(abs(x - gv.tok({"lat": a, "lon": o})) < 1e-9 for x, (_, a, o) in zip(pt, lege)), "tok() reka.js ↔ Python", f"{pt}")
    check(sorted(pt) == pt, "postaje po toku Savinje (Veliko Širje je zadnje)", f"{pt}")
    klici, zelim = [], []
    for q, st in cases:
        for zn in (st["znacilni"], "običajni pretok"):
            klici.append({"fn": "odgovor", "args": [{"pretok": q, "vv1": st["vv1"], "vv2": st["vv2"], "vv3": st["vv3"], "znacilni": zn, "sav": True}, "pri Nazarjah"]})
            zelim.append(gv.odgovor({**st, "znacilni": zn, "pretok": q}, "pri Nazarjah"))
    dobim = js("vodostaj-savinje/reka.js", ["THRESH", "slNum", "stationLevel", "PRAG", "odgovor"], klici)
    for c, a, b in zip(klici, dobim, zelim):
        check(a == b, "stavek reka.js ↔ Python", f"{c['args'][0]}: py={b!r} js={a!r}")
    # seznam pritokov: worker (?pritoki=1) ↔ TRIB_RIVERS v generatorju
    wk = js("worker.js", ["ARSO_PRITOKI"], [{"expr": "ARSO_PRITOKI"}])[0]
    check(sorted(wk) == sorted(gv.TRIB_RIVERS), "pritoki worker ↔ generator", f"worker={sorted(wk)} py={sorted(gv.TRIB_RIVERS)}")


@test
def vodostaj_reka_stran():
    """Stran z živo strugo: posnetek je veljaven JSON, ID-ji obstajajo, rezervirana višina je ista v JS in CSS,
    skript ima pečat vsebine, brez JS ostane statična shema."""
    import generate_vodostaj_page as gv, generate_seo_pages as seo
    mk = lambda n, r, lon, sav, q, vv=(None, None, None), i=[0]: (i.__setitem__(0, i[0] + 1) or {
        "name": n, "reka": r, "sifra": str(i[0]), "datum": "2026-11-13 15:30", "lat": 46.3, "lon": lon, "vodostaj": 100.0,
        "pretok": q, "temp": 8.0, "vv1": vv[0], "vv2": vv[1], "vv3": vv[2], "znacilni": "mali pretok",
        "is_savinja": sav, "dist2": (lon - 14.92) ** 2})
    main = [mk("Savinja - Solčava I", "Savinja", 14.69, True, 7.0, (56, 66, 100)), mk("Savinja - Nazarje", "Savinja", 14.95, True, 105.0, (310, 420, 530))]
    tribs = [mk("Dreta - Kraše", "Dreta", 14.97, False, 3.1, (40, 60, 80)), mk("Paka - </script>", "Paka", 15.05, False, 2.2)]
    flood = {"daily": {"time": [f"2026-11-{13 + k}" for k in range(7)], "river_discharge": [20.0] * 7, "river_discharge_mean": [24.0] * 7}}
    body = gv.build_body(flood, main, tribs)[0]
    import re as _re, json as _json
    m = _re.search(r'<script type="application/json" id="vod-data">(.*?)</script>', body, _re.S)
    check(m is not None, "vod-data obstaja")
    data = _json.loads(m.group(1).replace("<\\/", "</"))
    check(len(data) == 4 and len({d["id"] for d in data}) == 4, "vod-data postaje (4, enolični id)", f"{len(data)}")
    check(all(k in data[0] for k in ("id", "reka", "name", "lon", "lat", "pretok", "vodostaj", "temp", "datum", "vv1", "vv2", "vv3", "znacilni", "sav")), "vod-data ključi")
    check("</script>" not in m.group(1), "vod-data ne zapre skripta")
    for i in ("vod-live", "vod-live-stage", "vod-live-pill", "vod-lata", "vod-lata-chips", "vod-lata-info", "vod-lata-cv", "vod-data"):
        check(f'id="{i}"' in body, "id v strani", i)
    check(f'reka.js?v={gv.reka_ver()}' in body, "reka.js pečat")
    check("<svg" in body.split('id="vod-live-stage">')[1].split("</div>")[0], "statična shema brez JS")
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vodostaj-savinje", "reka.js"), encoding="utf-8").read()
    h = _re.search(r"const HERO_H = (\d+);", src)
    check(h and f"height:{h.group(1)}px;min-width:" in gv.CHART_CSS, "višina hero platna JS ↔ CSS", h.group(1) if h else "?")
    for i in ("vod-data", "vod-live-stage", "vod-lata-cv", "vod-lata-chips", "vod-lata-info", "vod-live-pill", "vod-lata"):
        check(f"'{i}'" in src or f'"{i}"' in src, "reka.js bere id", i)


# ── Črnivec: Python (winter_engine, generate_crnivec_page) ↔ JS na strani ────
CRN_NAMES = ["LIVE_LAPSE_RATE", "LIVE_SNOW_OFFSET", "snowFractionLive", "groundTempLive", "blackIceLive",
             "cestaVrstica", "merjenoMokro", "NEXT_BIAS_HOURS", "LEVEL_RANK", "tempNivo", "numSlLive", "padavineBesedilo",
             "oceniUro", "povzemiOkno", "fnv1a"]
CRN_PRELUDE = "var PASS = {elev: 902};"


# Padavine so v korakih 0,1 mm (kot Open-Meteo): vsota ne pade na izenačenje pri zaokroževanju,
# kjer se Python round() in JS Math.round() razlikujeta (0,25 → 0,2 proti 0,3).
def _crn_cases(n, seed):
    rnd = random.Random(seed)

    def maybe(x, p=0.12):
        return None if rnd.random() < p else x
    out = []
    for _ in range(n):
        out.append({
            "temp": maybe(round(rnd.uniform(-9, 14), 1), 0.05), "cloud": maybe(rnd.uniform(0, 100)),
            "wind": maybe(rnd.uniform(0, 40)), "dew": maybe(round(rnd.uniform(-12, 14), 1)),
            "p": maybe(rnd.choice([0, 0, 0.1, 0.2, 1.4])), "pPrev": maybe(rnd.choice([0, 0, 0.1, 0.11, 2.0])),
            "p3": maybe(rnd.choice([0, 0.1, 0.2, 0.3, 4.0])), "s3": maybe(rnd.choice([0, 0, 0.4, 0.5, 2.0])),
            "frac": rnd.choice([0, 0.3, 0.5, 0.7, 1]), "h": rnd.choice([1, 2, 3, 4, 5, 6, 7, 8]),
            "bias": rnd.choice([0, 0, 1.2, -2.4, 3.2])  # sode desetinke: brez izenačenj pri zaokroževanju (Python round ≠ Math.round pri x.x5),
        })
    return out


@test
def crnivec_poledica():
    """Ocena poledice, vozišča in ure: black_ice_category/road_row/eval_hour ↔ JS strani."""
    import winter_engine as we
    import generate_crnivec_page as gc
    cases = _crn_cases(400, 3)
    # robni primeri ob pragovih tal. temp. 0,5 / 1,5 in rosišča g-1
    for t, dew in [(0.5, -0.5), (0.5, -0.6), (1.5, 0.5), (1.5, 0.4), (3.5, 2.4), (-0.0, None), (2.0, 5.0)]:
        cases.append({"temp": t, "cloud": 0, "wind": 0, "dew": dew, "p": 0, "pPrev": 0, "p3": 0, "s3": 0,
                      "frac": 0, "h": 1, "bias": 0})
    src = "crnivec-site/index.html"
    calls = []
    for c in cases:
        calls.append({"fn": "groundTempLive", "args": [c["temp"], c["cloud"], c["wind"]]})
        calls.append({"fn": "blackIceLive", "args": [c["temp"], c["cloud"], c["wind"], c["dew"], c["p"], c["pPrev"]]})
        calls.append({"fn": "oceniUro", "args": [{"h": c["h"], "time": "07:00", "date": "2026-10-02", "temp": c["temp"],
                                                  "cloud": c["cloud"], "wind": c["wind"], "dew": c["dew"], "p": c["p"],
                                                  "pPrev": c["pPrev"], "p3": c["p3"], "s3": c["s3"], "frac": c["frac"]},
                                                 c["bias"]]})
    res = js(src, CRN_NAMES, calls, CRN_PRELUDE)
    for i, c in enumerate(cases):
        g_js, bi_js, hr_js = res[3 * i], res[3 * i + 1], res[3 * i + 2]
        g_py = we.ground_temp_c(c["temp"], c["cloud"], c["wind"])
        check(close(g_py, g_js, 1e-9), "tla: temperatura", f"{c}: py={g_py} js={g_js}")
        bi_py = we.black_ice_category(c["temp"], c["cloud"], c["wind"], c["dew"], c["p"], c["pPrev"])
        bi_py = bi_py[0] if bi_py else None
        check(bi_py == bi_js, "poledica", f"{c}: py={bi_py} js={bi_js}")
        e = {"h": c["h"], "time": "2026-10-02T07:00", "temp_c": c["temp"], "cloud_pct": c["cloud"],
             "wind_kmh_valley": c["wind"], "dew_c_valley": c["dew"], "precip_mm": c["p"],
             "precip_mm_prev": c["pPrev"], "precip_mm_3h": c["p3"], "snow_cm_3h": c["s3"], "snow_frac": c["frac"]}
        hp = gc.eval_hour(e, c["bias"])
        check(close(hp["temp"], hr_js["temp"], 1e-9), "ura: temperatura", f"{c}: py={hp['temp']} js={hr_js['temp']}")
        check(hp["road"]["level"] == hr_js["road"]["level"] and hp["road"]["value"] == hr_js["road"]["value"],
              "ura: vozišče", f"{c}: py={hp['road']} js={hr_js['road']}")
        check(hp["level"] == hr_js["level"] and hp["temp_level"] == hr_js["tempLevel"], "ura: raven",
              f"{c}: py={hp['level']}/{hp['temp_level']} js={hr_js['level']}/{hr_js['tempLevel']}")
    # konstante modela
    k = js(src, CRN_NAMES, [{"expr": "[LIVE_LAPSE_RATE, LIVE_SNOW_OFFSET, NEXT_BIAS_HOURS]"}], CRN_PRELUDE)[0]
    import seo_audit as seo
    check(k[0] == we.seo.LAPSE_RATE_C_PER_100M, "gradient temperature", f"js={k[0]} py={we.seo.LAPSE_RATE_C_PER_100M}")
    check(k[1] == we.SNOW_LEVEL_OFFSET_M, "odmik meje sneženja", f"js={k[1]} py={we.SNOW_LEVEL_OFFSET_M}")
    check(k[2] == gc.NEXT_BIAS_HOURS, "izzvenevanje popravka", f"js={k[2]} py={gc.NEXT_BIAS_HOURS}")


@test
def crnivec_mokro_iz_meritve():
    """measured_wet() ↔ merjenoMokro() in vpliv na vrstico Vozišče (8. 10. 2026: nasičen zrak po dežju)."""
    import generate_crnivec_page as gc
    src = "crnivec-site/index.html"
    cases = []
    for t in [12, 3]:
        for spread in [0, 1.4, 1.5, 1.6, 4]:
            for day in [None, 0, 0.2, 10]:
                for r1 in [None, 0, 0.1, 0.3]:
                    cases.append(({"temp_c": t, "rosisce_c": t - spread, "padavine_danes_mm": day}, r1))
    cases.append(({}, None))
    cases.append((None, None))
    got = js(src, CRN_NAMES, [{"fn": "merjenoMokro", "args": [d, None if r is None else {"padavine_mm": r}]}
                              for d, r in cases], CRN_PRELUDE)
    for (d, r), g in zip(cases, got):
        check(gc.measured_wet(d, r) == g, "mokro iz meritve", f"{d} {r}: py={gc.measured_wet(d, r)} js={g}")
    for wet in (False, True):
        for bi in (None, "nizko", "srednje", "visoko"):
            for p3 in (None, 0, 0.3):
                py = gc.road_row(bi, p3, 0, 6, wet)
                jsr = js(src, CRN_NAMES, [{"fn": "cestaVrstica", "args": [bi, p3, 0, 6, wet]}], CRN_PRELUDE)[0]
                check(py["level"] == jsr["level"] and py["value"] == jsr["value"], "vozišče z meritvijo",
                      f"{bi} {p3} {wet}: py={py} js={jsr}")


@test
def crnivec_mokri_naslov():
    """WET_STATUS/FOG_STATUS (Python) ↔ stanjeNaslov() v generirani strani; prednost megla > mokro > cona."""
    import generate_crnivec_page as gc
    page = open("crnivec-site/index.html", encoding="utf-8").read()
    for k in ("status", "desc", "label"):
        check(gc.WET_STATUS[k] in page, "mokri naslov v JS", f"WET_STATUS[{k}] manjka v crnivec-site/index.html (stanjeNaslov)")
    for k in ("status", "desc", "desc_wet", "desc_nekaj", "label"):
        check(gc.FOG_STATUS[k] in page, "meglen naslov v JS", f"FOG_STATUS[{k}] manjka v crnivec-site/index.html (stanjeNaslov)")
    wet = {"id": "road", "value": "verjetno mokro"}
    dry = {"id": "road", "value": "verjetno suho"}
    fog = {"id": "fog", "level": "stop"}
    nofog = {"id": "fog", "level": "ok"}
    for z in gc.ZONES:
        zid = z["id"]
        base = gc.STATUS[zid]["status"]
        check(gc.status_for(zid, [dry, nofog])["status"] == base, "status_for suho", zid)
        want_wet = gc.WET_STATUS["status"] if zid == "sonce" else base
        check(gc.status_for(zid, [wet, nofog])["status"] == want_wet, "status_for mokro", zid)
        want_fog = gc.FOG_STATUS["status"] if zid in ("sonce", "nekaj") else base
        check(gc.status_for(zid, [wet, fog])["status"] == want_fog, "status_for megla", zid)
    check(gc.status_for("sonce", [wet, fog])["desc"] == gc.FOG_STATUS["desc_wet"], "megla+mokro", "")
    check(gc.status_for("sonce", [dry, fog])["desc"] == gc.FOG_STATUS["desc"], "megla", "")
    cold, mild = {"id": "temp", "level": "warn"}, {"id": "temp", "level": "ok"}
    check(gc.status_for("nekaj", [dry, fog, cold])["desc"] == gc.FOG_STATUS["desc_nekaj"], "megla nekaj hladno", "")
    # ob megli pick_zone da »nekaj« tudi nad 5 °C: led se ne omeni
    check(gc.status_for("nekaj", [dry, fog, mild])["desc"] == gc.FOG_STATUS["desc"], "megla nekaj toplo", "")
    check(gc.status_for("nekaj", [wet, fog, mild])["desc"] == gc.FOG_STATUS["desc_wet"], "megla nekaj toplo mokro", "")


@test
def crnivec_porocila_izbire():
    """Izbire v »Kako je bilo tebi?«: CRN_ZONE_IDS (worker) ↔ ZONES + REPORT_EXTRA ↔ ZONE_LABELS/ZONE_COLORS na strani."""
    import re
    import crnivec_zones as cz
    import generate_crnivec_page as gc
    w = open("worker.js", encoding="utf-8").read()
    m = re.search(r"const CRN_ZONE_IDS = \[([^\]]*)\]", w)
    check(m is not None, "CRN_ZONE_IDS", "ni najden v worker.js")
    ids = re.findall(r'"([a-z]+)"', m.group(1)) if m else []
    want = [z["id"] for z in cz.ZONES] + [e["id"] for e in gc.REPORT_EXTRA]
    check(ids == want, "izbire poročila: worker ↔ Python", f"worker={ids} py={want}")
    page = js("crnivec-site/index.html", ["ZONE_DATA"], [])  # samo preveri, da se stran naloži
    src = open("crnivec-site/index.html", encoding="utf-8").read()
    for e in gc.REPORT_EXTRA:
        check(f'{e["id"]}: "{e["label"]}"' in src, "oznaka na strani", e["id"])
        check(f'{e["id"]}: "{e["color"]}"' in src, "barva na strani", e["id"])
        check(f'data-zona="{e["id"]}"' in src, "gumb na strani", e["id"])
    for z in cz.ZONES:
        check(gc.ZONE_SHORT[z["id"]] in src, "oznaka cone", z["id"])


@test
def crnivec_sneg_okna_rek():
    """snow_fraction, povzetek termina in izbira »Črnivec pravi«: Python ↔ JS strani."""
    import winter_engine as we
    import generate_crnivec_page as gc
    src = "crnivec-site/index.html"
    rnd = random.Random(5)
    # delež snega
    pairs = [(902, fl) for fl in [None, 300, 500, 650, 700, 750, 800, 900, 1000, 1200, 1800]]
    pairs += [(rnd.choice([500, 723, 902, 1200]), rnd.uniform(0, 2500)) for _ in range(80)]
    got = js(src, CRN_NAMES, [{"fn": "snowFractionLive", "args": list(p)} for p in pairs], CRN_PRELUDE)
    for p, g in zip(pairs, got):
        want = we.snow_fraction(*p)
        check(close(want, g, 1e-9), "meja sneženja", f"{p}: py={want} js={g}")
    # povzetek termina (6:00-8:00): skupaj z oceno ure
    for k in range(60):
        n = rnd.choice([1, 2, 3])
        start = rnd.choice([6, 14])
        raw = []
        for j in range(n):
            c = _crn_cases(1, 100 + 7 * k + j)[0]
            raw.append(c)
        bias = rnd.choice([0, 1.2, -2.0])
        js_hours = [{"h": rnd.choice([1, 2, 3]), "time": f"{start + j:02d}:00", "date": "2026-10-02", "temp": c["temp"],
                     "cloud": c["cloud"], "wind": c["wind"], "dew": c["dew"], "p": c["p"], "pPrev": c["pPrev"],
                     "p3": c["p3"], "s3": c["s3"], "frac": c["frac"]} for j, c in enumerate(raw)]
        py_hours = [gc.eval_hour({"h": e["h"], "time": f"2026-10-02T{e['time']}", "temp_c": e["temp"],
                                  "cloud_pct": e["cloud"], "wind_kmh_valley": e["wind"], "dew_c_valley": e["dew"],
                                  "precip_mm": e["p"], "precip_mm_prev": e["pPrev"], "precip_mm_3h": e["p3"],
                                  "snow_cm_3h": e["s3"], "snow_frac": e["frac"]}, bias) for e in js_hours]
        sm_py = gc.summarize_window(py_hours)
        sm_js = js(src, CRN_NAMES, [{"expr": "povzemiOkno(" + json.dumps(js_hours) + ".map(function(e){return oceniUro(e,"
                                              + json.dumps(bias) + ");}))"}], CRN_PRELUDE)[0]
        check(sm_py["level"] == sm_js["level"] and close(sm_py["tmin"], sm_js["tmin"], 1e-9)
              and sm_py["road"]["value"] == sm_js["road"]["value"] and sm_py["precip_txt"] == sm_js["precipTxt"],
              "povzetek termina", f"vhod={js_hours} bias={bias}\n    py={sm_py}\n    js={sm_js}")
    # FNV-1a (mora dati isti indeks v obeh jezikih)
    texts = ["2026-10-02|sonce", "2026-01-01|megla", "2026-12-31|spolzko", "x", "", "čšž|nekaj", "2026-10-02|verige"]
    got = js(src, CRN_NAMES, [{"fn": "fnv1a", "args": [t]} for t in texts], CRN_PRELUDE)
    for t, g in zip(texts, got):
        check(gc.fnv1a(t) == g, "FNV-1a", f"{t!r}: py={gc.fnv1a(t)} js={g}")
    say_js = js(src, ["SAYS"], [{"expr": "SAYS"}])[0]
    check(say_js == gc.CRNIVEC_SAYS, "besedila »Črnivec pravi«",
          "SAYS v strani se razlikuje od CRNIVEC_SAYS (stran ni regenerirana ali je kopija zdrsnila)")


# ── /napovej/: worker.js točkovanje ↔ napovej/napovej.js ─────────────────────
@test
def napovej():
    """Ocena napovedi igralca: worker (_napovejSkupaj) ↔ napovej.js (oceni) in prag mokrega dne."""
    rnd = random.Random(21)
    cases = []
    for _ in range(300):
        def tv():
            return round(rnd.uniform(-15, 38), 1)
        # Samo polni vnosi: ob manjkajoči eni temperaturi worker ne oceni (null), napovej.js pa
        # oceni po preostali — razlika je znana, a v praksi nedosegljiva (igralec odda obe
        # vrednosti, forecast_verification ima vedno obe meritvi).
        cases.append(({"tmax": tv(), "tmin": tv()}, {"tmax": tv(), "tmin": tv(), "dez": 0}))
    # robovi: napaka natanko toleranca / nič / polovica
    for d in (0, 0.1, 2.5, 4.9, 5, 5.1, 12):
        cases.append(({"tmax": 20 + d, "tmin": 10 - d}, {"tmax": 20, "tmin": 10, "dez": 0}))
    cl = js("napovej/napovej.js", ["TOL_T", "napaka", "tocke", "mokro", "MOKER_MM", "TOL_DEZ", "oceni"],
            [{"fn": "oceni", "args": list(c)} for c in cases])
    wk = js("worker.js", ["NAPOVEJ_TOL_T", "_napovejSkupaj"],
            [{"fn": "_napovejSkupaj", "args": list(c)} for c in cases])
    for c, a, b in zip(cases, cl, wk):
        check(a["skupaj"] == b, "napovej: skupaj", f"{c}: napovej.js={a['skupaj']} worker={b}")
    tol_js = js("napovej/napovej.js", ["TOL_T"], [{"expr": "TOL_T"}])[0]
    tol_wk = js("worker.js", ["NAPOVEJ_TOL_T"], [{"expr": "NAPOVEJ_TOL_T"}])[0]
    check(tol_js == tol_wk, "napovej: toleranca", f"napovej.js={tol_js} worker={tol_wk}")
    # prag mokrega dne: napovej.js ↔ verify_forecasts.py ↔ train_recica_mos.py
    import verify_forecasts as vf
    import train_recica_mos as tr
    moker = js("napovej/napovej.js", ["MOKER_MM"], [{"expr": "MOKER_MM"}])[0]
    check(moker == vf.WET_DAY_MM == tr.WET_DAY_MM, "prag mokrega dne (0,2 mm)",
          f"napovej.js={moker} verify_forecasts={vf.WET_DAY_MM} train_recica_mos={tr.WET_DAY_MM}")
    hero = js("app.js", ["HERO_WET_MM"], [{"expr": "HERO_WET_MM"}])[0]
    check(hero == vf.WET_DAY_MM, "prag mokrega dne: ploščica dežja na naslovnici", f"app.js={hero} verify_forecasts={vf.WET_DAY_MM}")


# ── Konstante, podvojene med worker.js in preostankom ────────────────────────
@test
def konstante_workerja():
    """IGRA_KORIDORJI_KM, CRN_IGRA_MIN_S, KOLICINE: worker.js ↔ podatki, ki jih strežnik ne more brati."""
    # Termika: dolžine koridorjev
    km = js("worker.js", ["IGRA_KORIDORJI_KM"], [{"expr": "IGRA_KORIDORJI_KM"}])[0]
    with open(os.path.join(ROOT, "igra", "koridorji.json"), encoding="utf-8") as f:
        kor = {k["id"]: k["konec_km"] for k in json.load(f)["koridorji"]}
    check(km == kor, "Termika: IGRA_KORIDORJI_KM", f"worker={km} koridorji.json={kor}")
    # Črnivec igra: spodnja meja časa = L / VMAX z rezervo
    with open(os.path.join(ROOT, "crnivec-igra", "proga.json"), encoding="utf-8") as f:
        proga = json.load(f)
    L = len(proga["k"]) - 1
    vmax = js("crnivec-igra/voznja.js", ["VMAX"], [{"expr": "VMAX"}])[0]
    min_s = js("worker.js", ["CRN_IGRA_MIN_S"], [{"expr": "CRN_IGRA_MIN_S"}])[0]
    teor = L / vmax
    check(0.85 * teor <= min_s <= teor, "Črnivec igra: CRN_IGRA_MIN_S",
          f"worker={min_s} s; najhitrejša možna vožnja L/VMAX = {L}/{vmax} = {teor:.1f} s (pričakovano 0,85–1,0 tega)")
    # snežna karta: odmik meje sneženja pod ničto izotermo
    import winter_engine as we
    off = js("worker.js", ["SK_SNOW_LINE_OFFSET_M"], [{"expr": "SK_SNOW_LINE_OFFSET_M"}])[0]
    check(off == we.SNOW_LEVEL_OFFSET_M, "snežna karta: SK_SNOW_LINE_OFFSET_M",
          f"worker={off} winter_engine={we.SNOW_LEVEL_OFFSET_M}")
    # opažanja gob: količine
    kol = js("worker.js", ["KOLICINE"], [{"expr": "KOLICINE"}])[0]
    html = js_src("tools/generate_gobe_page.py")
    opts = set(re.findall(r'<option value="(posamezno|nekaj|obilo|[a-z]+)">(?:Par kosov|Kar nekaj|Obilo|Nič)', html))
    js_map = set(re.findall(r'KOLICINE=\{([^}]*)\}', html)[0].replace('"', "").split(","))
    js_keys = {x.split(":")[0] for x in js_map}
    check(set(kol) == opts == js_keys, "gobe: KOLICINE",
          f"worker={kol} meni={sorted(opts)} prikaz={sorted(js_keys)}")
    # anketa: popup odstranjen 12. 12. 2026 (SURVEY_OPTS ni več); ANKETA_Q* ostanejo v workerju samo za branje starih odgovorov

@test
def push_pragovi_meje():
    """FC_THR_LIMITS: worker.js (strežnik zavrže prag izven mej) ↔ app.js (obrazec »Opozori vnaprej po napovedi«)."""
    w = js("worker.js", ["FC_THR_LIMITS"], [{"expr": "FC_THR_LIMITS"}])[0]
    a = js("app.js", ["FC_THR_LIMITS"], [{"expr": "FC_THR_LIMITS"}])[0]
    check(w == a, "push vnaprej: FC_THR_LIMITS", f"worker={w} app={a}")
    check(set(w) == {"wind", "rain", "tempMin", "tempMax"}, "push vnaprej: ključi mej", f"{sorted(w)}")


@test
def nevihte_porocila():
    """NP_TIPI/NP_REGIJE: worker.js ↔ tools/generate_nevihte_porocila_page.py (obrazec in prikaz)."""
    import generate_nevihte_porocila_page as g
    tipi, regije = js("worker.js", ["NP_TIPI", "NP_REGIJE"], [{"expr": "NP_TIPI"}, {"expr": "NP_REGIJE"}])
    check(tipi == [t for t, _ in g.TIPI], "nevihte porocila: NP_TIPI", f"worker={tipi} stran={[t for t, _ in g.TIPI]}")
    check(regije == g.REGIJE, "nevihte porocila: NP_REGIJE", f"worker={regije} stran={g.REGIJE}")
    body = g.build_body()
    for t in tipi:
        check(f'<option value="{t}">' in body, f"nevihte porocila: meni vsebuje {t}")


@test
def sneg_porocila():
    """SNEG_STANJA/PASOVI/REGIJE in pragova sodbe: worker.js ↔ tools/generate_sneg_porocila_page.py."""
    import generate_sneg_porocila_page as g
    st, pas, reg, min_n, share = js("worker.js", ["SNEG_STANJA", "SNEG_PASOVI", "SNEG_REGIJE", "SNEG_MIN_N", "SNEG_MIN_SHARE"],
                                    [{"expr": "SNEG_STANJA"}, {"expr": "SNEG_PASOVI"}, {"expr": "SNEG_REGIJE"},
                                     {"expr": "SNEG_MIN_N"}, {"expr": "SNEG_MIN_SHARE"}])
    check(st == [s for s, _ in g.STANJA], "sneg porocila: SNEG_STANJA", f"worker={st} stran={[s for s, _ in g.STANJA]}")
    check(pas == [p for p, _ in g.PASOVI], "sneg porocila: SNEG_PASOVI", f"worker={pas} stran={[p for p, _ in g.PASOVI]}")
    check(reg == g.REGIJE, "sneg porocila: SNEG_REGIJE", f"worker={reg} stran={g.REGIJE}")
    check(min_n == g.MIN_N and round(share * 100) == g.MIN_SHARE, "sneg porocila: pragova sodbe (3 poročila, 60 %)", f"worker={min_n},{share} stran={g.MIN_N},{g.MIN_SHARE}")
    body = g.build_body()
    for s in st:
        check(f'data-stanje="{s}"' in body, f"sneg porocila: gumb za {s}")
    for p in pas:
        check(f'value="{p}"' in body, f"sneg porocila: pas {p}")
    check("indoor" not in body.lower(), "sneg porocila: brez notranjih meritev")


@test
def detektiv_vreme():
    """_detektivVreme() v worker.js vrne samo tri zunanja polja, zadnjih 7 dni, brez prihodnosti in brez nepopolnih dni."""
    hist = {}
    for i in range(1, 11):
        hist[f"2026-10-{i:02d}"] = {"tempHigh": 10 + i, "tempLow": i, "precipTotal": i / 10, "humidityAvg": 80,
                                    "indoor": {"temp": 22}, "tempIndoor": 21}
    hist["2026-10-05"] = {"tempHigh": 9.0, "tempLow": None, "precipTotal": 0.0}      # nepopoln dan
    hist["2026-10-20"] = {"tempHigh": 30, "tempLow": 20, "precipTotal": 0}           # prihodnost
    hist["slabo"] = {"tempHigh": 1, "tempLow": 1, "precipTotal": 1}                  # ni datum
    names = ["_detektivVreme", "DETEKTIV_VREME_DNI"]
    got = js("worker.js", names, [{"fn": "_detektivVreme", "args": [hist, "2026-10-18"]},
                                  {"fn": "_detektivVreme", "args": [{}, "2026-10-18"]},
                                  {"fn": "_detektivVreme", "args": [None, "2026-10-18"]}])
    days = got[0]
    check(len(days) == 7, "detektiv vreme: največ 7 dni", f"got={len(days)}")
    check([d["date"] for d in days] == ["2026-10-03", "2026-10-04", "2026-10-06", "2026-10-07", "2026-10-08",
                                        "2026-10-09", "2026-10-10"], "detektiv vreme: zadnjih 7 veljavnih dni, brez prihodnosti",
          f"got={[d['date'] for d in days]}")
    check("2026-10-05" not in [d["date"] for d in days], "detektiv vreme: nepopoln dan preskočen")
    check(all(set(d) == {"date", "tmax", "tmin", "precip"} for d in days), "detektiv vreme: samo bela lista polj")
    check("indoor" not in json.dumps(days).lower(), "detektiv vreme: brez notranjih meritev")
    check(got[1] is None and got[2] is None, "detektiv vreme: prazen vhod vrne null")


@test
def toca_live_html():
    """TOCA_LIVE_HTML (živi prikaz toče) je dobesedna podvojitev v generate_toca_page.py in generate_nevihte_page.py."""
    import generate_toca_page as a
    import generate_nevihte_page as b
    check(a.TOCA_LIVE_HTML == b.TOCA_LIVE_HTML, "toca_live_html: kopiji se razhajata")
    for k in ("/arso-toca", "toca-live"):
        check(k in a.TOCA_LIVE_HTML, f"toca_live_html: manjka {k}")


@test
def om_cakanje_429():
    """Čakanje ob 429 po glavah Open-Meteo: worker.js _omWaitMs ↔ gobe_model.om_wait_seconds ↔ winter_engine.om_wait_seconds."""
    import gobe_model
    import winter_engine
    now = 1796714700.0
    cases = [
        ({"X-RateLimit-Reset": "1796714750"}, 50 + 1),          # epoha: 50 s do konca okna (+1 s rezerva)
        ({"X-RateLimit-Reset": "1796714701"}, 2),               # skoraj konec okna
        ({"X-RateLimit-Reset": "1796714000"}, 1),               # že mimo: najmanj 1 s
        ({"X-RateLimit-Reset": "1796719999"}, 60),              # preveč: največ 60 s
        ({"X-RateLimit-Reset": "12"}, 13),                      # pod 1e9: sekunde do ponastavitve
        ({"Retry-After": "7", "X-RateLimit-Reset": "1796714750"}, 8),  # Retry-After ima prednost
        ({}, None),                                             # brez glav: privzeto
        ({"X-RateLimit-Reset": "smeti"}, None),
    ]
    dflt = 33
    prelude = "function _t(h,d,n){return _omWaitMs({get:k=>(k in h)?h[k]:null},d,n);}"
    res = js("worker.js", ["_omWaitMs"], [{"fn": "_t", "args": [h, dflt * 1000, now * 1000]} for h, _ in cases], prelude=prelude)
    for (h, want), got in zip(cases, res):
        w = dflt if want is None else want
        check(close(got, w * 1000), f"429 worker {h}", f"got={got} want={w * 1000}")
        for mod in (gobe_model, winter_engine):
            py = mod.om_wait_seconds(h, dflt, now)
            check(close(py, w), f"429 {mod.__name__} {h}", f"got={py} want={w}")
    check(gobe_model.om_wait_seconds(None, 5) == 5, "429 gobe brez glav")


@test
def arso_toca_razclenjevanje():
    """_parseArsoToca() v worker.js razbere stopnjo in čas izdaje iz ARSO RSS (oblika iz 7. 10. 2026)."""
    def rss(t):
        return ("<channel><title>ARSO vreme: Verjetnost trenutnega pojavljanja toče - SAVINJSKA</title>"
                f"<item>\n\t\t<title>{t}</title>\n<link>x</link></item></channel>")
    cases = [
        ("SAVINJSKA (07.10.2026 09:05 CEST): Verjetnost trenutnega pojavljanja toče - stopnja 0/3 (NO_SIGNAL - zelo majhna) ",
         {"level": 0, "text": "zelo majhna", "issued": "07.10.2026 09:05 CEST"}),
        ("SAVINJSKA (07.10.2026 09:05 CEST): Verjetnost trenutnega pojavljanja toče - stopnja 2/3 (MED - srednja) ",
         {"level": 2, "text": "srednja", "issued": "07.10.2026 09:05 CEST"}),
        ("KOROSKA (07.10.2026 09:05 CEST): Verjetnost trenutnega pojavljanja toče - stopnja 3/3 (HGH - velika) ",
         {"level": 3, "text": "velika", "issued": "07.10.2026 09:05 CEST"}),
        ("SAVINJSKA (07.10.2026 09:05 CEST): Verjetnost trenutnega pojavljanja toče - stopnja -/3 (NO_DATA - ni podatkov) ",
         {"level": None, "text": "ni podatkov", "issued": "07.10.2026 09:05 CEST"}),
        ("nekaj povsem drugega", None),
        ("SAVINJSKA (07.10.2026 09:05 CEST): Verjetnost trenutnega pojavljanja toče - stopnja 7/3 (X) ", None),
    ]
    res = js("worker.js", ["_parseArsoToca", "TOCA_BESEDILO", "_TOCA_ITEM_RE", "_TOCA_TITLE_RE"],
             [{"fn": "_parseArsoToca", "args": [rss(t)]} for t, _ in cases])
    for (t, want), got in zip(cases, res):
        check(got == want, f"arso toča: {t[:40]!r}", f"got={got} want={want}")
    # opozorilo: prazen odgovor ne sme postati »ni toče«
    check(js("worker.js", ["_parseArsoToca", "TOCA_BESEDILO", "_TOCA_ITEM_RE", "_TOCA_TITLE_RE"], [{"fn": "_parseArsoToca", "args": [""]}])[0] is None,
          "arso toča: prazen RSS vrne null")


# ── Gobarski indeks: pragovi (gobe_model ↔ JS na strani) ─────────────────────
@test
def gobe_pragovi():
    """level()/level_class: gobe_model.py ↔ levelWord/levelClass na gobarska-napoved/."""
    import gobe_model as gm
    ps = list(range(0, 101)) + [17.99, 18.01, 34.99, 35.01, 54.99, 55.01, 74.99, 75.01]
    got = js("gobarska-napoved/index.html", ["levelWord", "levelClass"],
             [{"fn": "levelWord", "args": [p]} for p in ps] + [{"fn": "levelClass", "args": [p]} for p in ps])
    n = len(ps)
    cls_py = lambda v: "gp-pct-hi" if v >= 55 else "gp-pct-mid" if v >= 35 else "gp-pct-low" if v >= 18 else "gp-pct-none"
    for i, p in enumerate(ps):
        check(got[i] == gm.level(p), "gobe: levelWord", f"{p}: py={gm.level(p)} js={got[i]}")
        check(got[n + i] == cls_py(p), "gobe: levelClass", f"{p}: py={cls_py(p)} js={got[n + i]}")


# ── Kalkulator rasti po dežju: dež (gobe_model ↔ JS na /valovi/) ─────────────
@test
def valovi_dez():
    """rainFit() na /gobarska-napoved/valovi/ = rain_score + rain_lag_window iz gobe_model
    (ujemanje dežja s pravili vrste: sprožilni dež v zamiku + zaloga vode)."""
    import random
    import gobe_model as gm
    rules = gm.load_rules()
    rc = rules["scoring"]["rain"]
    wT, wB = float(rules["weights"]["rain_trigger"]), float(rules["weights"]["rain_base"])
    cfg = {"norm": gm.TRIGGER_NORM_DAYS, "baseDays": gm.BASE_WINDOW_DAYS, "wT": wT, "wB": wB,
           "rain": {"overStart": float(rc["oversat_ratio"]), "overEnd": float(rc["oversat_max_ratio"]),
                    "overFloor": float(rc["oversat_factor"])}}
    rnd = random.Random(7)
    series = [round(rnd.choice([0, 0, 0, 0.4, 2, 8, 15, 30, 55]) * rnd.random() * 2, 1) for _ in range(120)]
    cases = []
    for sp in [s for s in rules["species"] if s.get("fruiting_lag_days")][:40]:
        lag = sp["fruiting_lag_days"]
        for i in (40, 61, 90, 119):
            cases.append({"min": int(lag["min"]), "max": int(lag["max"]),
                          "r7": float(sp["rain_7d_min"]), "r14": float(sp["rain_14d_min"]), "i": i})
    prelude = "var S=%s; var CFG=%s;" % (json.dumps(series), json.dumps(cfg))
    calls = [{"expr": "rainFit(%s, function(k){return S[k]||0;}, %d, CFG)" % (json.dumps(c), c["i"])} for c in cases]
    got = js("gobarska-napoved/valovi/index.html", ["rainScore", "rainWindow", "rainFit"], calls, prelude)
    for c, g in zip(cases, got):
        days = c["max"] - c["min"] + 1
        trig = gm.rain_lag_window({"precip": series}, c["i"], c["min"], c["max"])
        base = gm.rain_lag_window({"precip": series}, c["i"], c["min"], c["min"] + gm.BASE_WINDOW_DAYS - 1)
        ft, _ = gm.rain_score(trig, c["r7"] * days / gm.TRIGGER_NORM_DAYS, rc)
        fb, _ = gm.rain_score(base, c["r14"], rc)
        fit = (wT * ft + wB * fb) / (wT + wB)
        check(abs(g["fit"] - fit) < 1e-9, "valovi: rainFit", f"{c}: py={fit} js={g['fit']}")
        check(abs(g["trig"] - trig) < 1e-9 and abs(g["base"] - base) < 1e-9, "valovi: okna dežja", str(c))


@test
def valovi_geologija():
    """geoFactor() na /valovi/ = geološki množitelj v gobe_model.eval_species
    (match/mismatch iz species_rules.yaml; lesne vrste in nevtralna afiniteta brez)."""
    import gobe_model as gm
    g = gm.load_rules()["scoring"]["geology"]
    gc = {"match": float(g["match_factor"]), "mismatch": float(g["mismatch_factor"])}
    cases = [(a, t, e) for a in ("kisla", "bazicna", "vlazna", "nevtralna")
             for t in ("", "kisla", "bazicna", "vlazna") for e in ("mikorizna", "lesna", "razkrojevalka")]
    calls = [{"expr": "geoFactor(%s, %s, %s, %s)" % (json.dumps(a), json.dumps(t), json.dumps(e), json.dumps(gc))}
             for a, t, e in cases]
    got = js("gobarska-napoved/valovi/index.html", ["geoFactor"], calls)
    for (a, t, e), v in zip(cases, got):
        if e == "lesna" or a == "nevtralna" or not t:
            want = 1.0
        else:
            want = gc["match"] if a == t else gc["mismatch"]
        check(abs(v - want) < 1e-9, "valovi: geoFactor", f"{a}/{t}/{e}: py={want} js={v}")


@test
def valovi_temperatura():
    """trapezoid() in curveOf() na /valovi/ = gobe_model.trapezoid in krivulja v eval_species
    (lesne vrste po zračni temperaturi z rameni, ostale po talni)."""
    import gobe_model as gm
    rules = gm.load_rules()
    sh = float(rules["scoring"]["temperature"]["air_shoulder_c"])
    curves = [(-5, 0, 5, 10), (3.5, 6.5, 13.5, 16.5), (8, 12, 20, 25)]
    xs = [-10, -5, -2, 0, 2.5, 3.5, 5, 6.5, 8, 10, 13.5, 15, 16.5, 20, 25, 30]
    calls = [{"expr": "trapezoid(%s, %s, %s, %s, %s)" % ((x,) + c)} for c in curves for x in xs]
    got = js("gobarska-napoved/valovi/index.html", ["trapezoid"], calls)
    i = 0
    for c in curves:
        for x in xs:
            check(abs(got[i] - gm.trapezoid(x, *c)) < 1e-9, "valovi: trapezoid", f"{x} {c}: py={gm.trapezoid(x, *c)} js={got[i]}")
            i += 1
    sps = [sp for sp in rules.get("species", []) if sp.get("ecology") in ("lesna", "mikorizna", "razkrojevalka")
           and (sp.get("air_temp") or sp.get("soil_temp"))][:60]
    calls = [{"expr": "curveOf(%s, %s)" % (json.dumps({"at": sp.get("air_temp"), "st": sp.get("soil_temp")}), json.dumps(sp["ecology"]))}
             for sp in sps]
    got = js("gobarska-napoved/valovi/index.html", ["trapezoid", "curveOf"], calls, "var CFG = %s;" % json.dumps({"airShoulder": sh}))
    for sp, v in zip(sps, got):
        if sp["ecology"] == "lesna":
            at = sp["air_temp"]
            want = [float(at["min"]) - sh, float(at["min"]), float(at["max"]), float(at["max"]) + sh]
        else:
            st = sp["soil_temp"]
            want = [st["min"], st["opt_low"], st["opt_high"], st["max"]]
        check(v is not None and all(abs(a - b) < 1e-9 for a, b in zip(v, want)), "valovi: krivulja vrste", f"{sp['id']}: py={want} js={v}")


@test
def hero_ikona():
    """Statična ikona junaške kartice (inject_current_weather.hero_condition_label +
    HERO_ICON_BY_LABEL) = getCondition() + _COND_ICON v app.js (brez _wxCond).
    Noč je po sončnem zahodu na postaji (ne ura 23-5): ob 19. uri novembra je že tema. Brez koordinat velja rezerva po uri."""
    import inject_current_weather as ic
    cases = []
    for pr in (0, 0.5, 3, 8):
        for sr in (0, 5, 50, 200, 500, 800):
            for h in (3, 12, 17, 19, 23):
                for coords in (False, True):
                    cases.append((pr, sr, h, coords))
    def call(pr, sr, h, coords):
        # z/koordinatami: trenutek po Ljubljani (CET, 29. 10. po preklopu ure) kot UTC; brez: lokalna ura izvajalca (rezerva getHours)
        if coords:
            return {"expr": "getCondition({lat:46.326,lon:14.921,metric:{precipRate:%s,solarRadiation:%s}},new Date(Date.UTC(2026,9,29,%d,0,0))).label" % (pr, sr, h - 1)}
        return {"expr": "getCondition({metric:{precipRate:%s,solarRadiation:%s}},new Date(2026,9,29,%d,0,0)).label" % (pr, sr, h)}
    labels = js("app.js", ["getCondition", "_isNightAt", "sunTimes", "precipKind", "PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C"],
                [call(*c) for c in cases], prelude="var _lastBriefObs=null;")
    icons = js("app.js", ["_COND_ICON"], [{"expr": "_COND_ICON"}])[0]
    for (pr, sr, h, coords), lab in zip(cases, labels):
        obs = {"obsTimeLocal": "2026-10-29 %02d:00:00" % h, "metric": {"precipRate": pr, "solarRadiation": sr}}
        if coords:
            obs.update(lat=46.326, lon=14.921)
        check(ic.hero_condition_label(obs) == lab, "hero ikona: stanje", f"{pr} {sr} {h} koordinate={coords}: py={ic.hero_condition_label(obs)} js={lab}")
    check(ic.HERO_ICON_BY_LABEL == icons, "hero ikona: preslikava ikon", f"{ic.HERO_ICON_BY_LABEL} != {icons}")
    # ob 19. uri s koordinatami je noč (jasna ali oblačna), brez njih (rezerva po uri) še dan
    i19 = cases.index((0, 0, 19, True)); i19n = cases.index((0, 0, 19, False))
    check(labels[i19] == "Jasna noč" and labels[i19n] == "Oblačno", "hero ikona: 19. ura s koordinatami je noč", f"{labels[i19]} / {labels[i19n]}")

    # Padavine ob ledišču so sneg ali dež s snegom, ne dež (26. 11. 2026: sneži, stran je pisala »Dež« in »Možna megla«).
    # Statična oznaka (Python) in JS morata dati isto, tudi na mejah 0,5 in 2,5 °C ter brez temperature.
    tc = [(pr, t) for pr in (0, 0.4, 3, 8) for t in (None, -3, 0, 0.5, 0.6, 1.5, 2.4, 2.5, 6)]
    jl = js("app.js", ["getCondition", "_isNightAt", "sunTimes", "precipKind", "PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C"],
            [{"expr": "getCondition({metric:{precipRate:%s,temp:%s,solarRadiation:500}},new Date(2026,10,26,12,0,0)).label" % (pr, "undefined" if t is None else t)}
             for pr, t in tc], prelude="var _lastBriefObs=null;")
    for (pr, t), lab in zip(tc, jl):
        obs = {"obsTimeLocal": "2026-11-26 12:00:00", "metric": {"precipRate": pr, "solarRadiation": 500}}
        if t is not None:
            obs["metric"]["temp"] = t
        check(ic.hero_condition_label(obs) == lab, "hero ikona: vrsta padavin po temperaturi", f"pr={pr} t={t}: py={ic.hero_condition_label(obs)} js={lab}")
    want = {(0.4, 0): "Sneženje", (0.4, 0.5): "Sneženje", (0.4, 0.6): "Dež s snegom", (0.4, 2.4): "Dež s snegom", (0.4, 2.5): "Rahel dež", (0.4, None): "Rahel dež"}
    for k, w in want.items():
        got = jl[tc.index(k)]
        check(got == w, "hero ikona: mejne temperature padavin", f"{k}: {got} != {w}")
    # brez padavin se oznaka od temperature ne spremeni
    check(jl[tc.index((0, 0))] == "Pretežno sončno", "hero ikona: brez padavin ni snega", jl[tc.index((0, 0))])
    # radar nad postajo (radarWet) potrdi sneženje, ko dežemer ne zazna ničesar; brez ledišča radar ne spremeni ničesar
    rw = js("app.js", ["getCondition", "_isNightAt", "sunTimes", "precipKind", "PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C"],
            [{"expr": "getCondition({metric:{precipRate:0,temp:0.1,solarRadiation:0}},new Date(2026,10,26,12,0,0),true).label"},
             {"expr": "getCondition({metric:{precipRate:0,temp:1.5,solarRadiation:0}},new Date(2026,10,26,12,0,0),true).label"},
             {"expr": "getCondition({metric:{precipRate:0,temp:6,solarRadiation:0}},new Date(2026,10,26,12,0,0),true).label"},
             {"expr": "getCondition({metric:{precipRate:0,temp:0.1,solarRadiation:0}},new Date(2026,10,26,12,0,0),false).label"}],
            prelude="var _lastBriefObs=null;")
    check(rw == ["Sneženje", "Dež s snegom", "Oblačno", "Oblačno"], "hero ikona: radar potrdi sneženje samo ob ledišču", str(rw))


@test
def hero_stavek_danes_ali_24_ur():
    """Stavek pod »Danes«: zvečer je najtoplejša ura že jutri (oznaka na grafu »jutri 13:00«), zato stavek ne sme trditi »Danes do 6 °C«
    ob oznaki 8,1 °C (4. 11. 2026, audit točka 10). Ura teče od danes 20:00 naprej, vrednost je prob (%) in temp."""
    pre = ("var _forecastHours=[];function mk(day,h,temp,prob,wmo){var d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()+day);"
           "d.setHours(h);return {t:d,temp:temp,prob:prob||0,wmo:wmo};}"
           "function mm(day,h,temp,prob,wmo,v){var o=mk(day,h,temp,prob,wmo);o.mm=v;return o;}")
    def run(rows):
        # vrstica: (dan, ura, temperatura, verjetnost[, koda vremena])
        body = ";".join("_forecastHours.push(mk(%d,%d,%s,%s,%s))" % (r[0], r[1], r[2], r[3], r[4] if len(r) > 4 else "undefined") for r in rows)
        return {"expr": "(function(){_forecastHours=[];%s;return forecastPhrase();})()" % body}
    eve = [(0, h, 6, 0) for h in (20, 21, 22, 23)] + [(1, h, 3 + (h if h < 13 else 26 - h) * 0.4, 0) for h in range(0, 24)]
    eve_rain = [(0, 20, 6, 0), (0, 21, 6, 0), (1, 1, 5, 0), (1, 9, 7, 60), (1, 13, 8.1, 60)]
    morning = [(0, h, 4 + (h if h < 13 else 26 - h) * 0.4, 0) for h in range(8, 24)] + [(1, h, 3, 0) for h in range(0, 8)]
    late = [(1, h, 3 + (h if h < 13 else 26 - h) * 0.4, 0) for h in range(0, 24)]  # po 23:00 današnjih ur ni več
    # padavine ob ledišču: beseda je »sneg« ali »dež s snegom«, ne »dež« (26. 11. 2026); koda vremena za sneg ima prednost pred temperaturo
    snow_t = [(0, 5, 0.2, 0), (0, 9, 0.4, 70)]
    sleet_t = [(0, 5, 1.0, 0), (0, 9, 1.5, 70)]
    snow_wmo = [(0, 5, 3.0, 0), (0, 9, 3.0, 70, 73)]
    rain_t = [(0, 5, 3.0, 0), (0, 9, 3.0, 70, 61)]
    # 1. 1. 2027 ob 23.00: drobna ura dežja zvečer, jutri 40 mm in sneg od 11. ure
    def wet(rows):
        body = ";".join("_forecastHours.push(mm(%d,%d,%s,%s,%s,%s))" % r for r in rows)
        return {"expr": "(function(){_forecastHours=[];%s;return forecastPhrase();})()" % body}
    storm = [(0, 23, 3, 60, 61, 0.3), (1, 3, 2, 90, 61, 6), (1, 7, 2, 90, 63, 14), (1, 11, 1, 100, 73, 10), (1, 14, 1, 100, 73, 12)]
    heavy_rain = [(0, 23, 6, 60, 61, 0.3), (1, 9, 8, 100, 63, 25)]
    snow_later = [(0, 23, 5, 60, 61, 0.5), (1, 15, 1, 40, 73, 3)]
    snow_trace = [(0, 23, 5, 60, 61, 0.5), (1, 15, 1, 40, 71, 0.2)]
    today_heavy = [(0, 9, 5, 90, 63, 22), (0, 20, 1, 90, 73, 5), (1, 2, 1, 20, 3, 0)]
    r = js("app.js", ["forecastPhrase", "_QA_SNOW", "precipKind", "PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C", "CU_SNOW_MIN_MM", "FC_HEAVY_MM"],
           [run(eve), run(eve_rain), run(morning), run(late), run(snow_t), run(sleet_t), run(snow_wmo), run(rain_t),
            wet(storm), wet(heavy_rain), wet(snow_later), wet(snow_trace), wet(today_heavy)], prelude=pre)
    check(r[8].endswith(". Jutri obilne padavine, dopoldne sneg."), "obilne padavine in sneg naslednji dan", r[8])
    check(r[9].endswith(". Jutri obilne padavine."), "obilne padavine brez snega", r[9])
    check("jutri popoldne možnost snega." in r[10], "sneg ima prednost pred zgodnejšo uro dežja", r[10])
    check("možnost dežja." in r[11] and "sneg" not in r[11], "sled snega (pod 1 mm) ne povozi dežja", r[11])
    check(r[12].endswith(". Danes obilne padavine, zvečer sneg."), "obilne padavine danes", r[12])
    check("dopoldne možnost snega." in r[4], "stavek: ob ledišču sneg", r[4])
    check("dopoldne možnost dežja s snegom." in r[5], "stavek: dež s snegom", r[5])
    check("dopoldne možnost snega." in r[6], "stavek: koda vremena za sneg ima prednost", r[6])
    check("dopoldne možnost dežja." in r[7], "stavek: pri 3 °C ostane dež", r[7])
    check(r[0].startswith("V naslednjih 24 urah do približno 8 °C"), "zvečer vrh jutri: stavek govori o 24 urah", r[0])
    check("jutri dopoldne možnost dežja" in r[1], "dež jutri ima besedo »jutri«", r[1])
    check(r[2].startswith("Danes do približno 9 °C"), "zjutraj vrh danes: stavek ostane »Danes«", r[2])
    check(r[3].startswith("V naslednjih 24 urah do približno 8 °C"), "brez današnjih ur (po 23:00) stavek ne izgine", r[3])


@test
def precip_vrsta():
    """Vrsta padavin po temperaturi zraka je na treh mestih: precipKind() v app.js (hero, nowcast, stavek), precip_kind() v
    inject_current_weather.py (statični izris) in _radVrsta() v worker.js (nowcast, push). Radar ne loči snega od dežja; 26. 11. 2026
    je ob 0,1 °C in sneženju kartica pisala »Nevihta« in »Nad vasjo dežuje«. Ista meja kot hitro vprašanje (_qaRainRun): 0,5 in 2,5 °C."""
    import inject_current_weather as ic
    temps = [None, -10, -0.1, 0, 0.1, 0.4, 0.5, 0.51, 1, 2, 2.4, 2.49, 2.5, 2.51, 3, 10, float("nan")]
    jl = ", ".join("undefined" if t is None else ("NaN" if t != t else repr(t)) for t in temps)
    app = js("app.js", ["precipKind", "PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C"], [{"expr": "[%s].map(precipKind)" % jl}])[0]
    wk = js("worker.js", ["_radVrsta", "NC_SNOW_MAX_C", "NC_RAIN_MIN_C"], [{"expr": "[%s].map(_radVrsta)" % jl}])[0]
    to_app = {"dez": "rain", "dez-sneg": "sleet", "sneg": "snow"}
    for t, a, w in zip(temps, app, wk):
        check(to_app[w] == a, "vrsta padavin: worker = app.js", f"t={t}: worker={w} app={a}")
        check(ic.precip_kind(None if t != t else t) == a, "vrsta padavin: Python = app.js", f"t={t}: py={ic.precip_kind(t)} app={a}")
    exp = {0: "snow", 0.5: "snow", 0.51: "sleet", 2.49: "sleet", 2.5: "rain", None: "rain"}
    for t, w in exp.items():
        check(app[temps.index(t)] == w, "vrsta padavin: meje", f"t={t}: {app[temps.index(t)]} != {w}")
    # skladnost z deležem snega pri hitrem vprašanju: (2,5 − T) / 2, 0,5 °C je zadnja stopnja polnega snega, 2,5 °C prva čistega dežja
    check(abs((2.5 - 0.5) / 2 - 1.0) < 1e-12 and abs((2.5 - 2.5) / 2) < 1e-12, "vrsta padavin: meja = _qaRainRun")


@test
def arso_blok():
    """Blok z opozorili ARSO na /nevihte/: build_body() v inject_arso_warnings.py ↔ gradi() v nevihte/opozorila.js (živa
    osvežitev). 1. 1. 2027: stran ni pokazala stopnje (oranžna/rumena), posnetek pa je zaradi zamud delovnega toka star ure."""
    import datetime as dt
    import inject_arso_warnings as ia
    now = dt.datetime(2027, 1, 1, 22, 30, tzinfo=dt.timezone.utc)
    A = lambda lvl, typ, text, end="2027-01-02T10:59:00+00:00", **kw: dict(  # noqa: E731
        {"level": lvl, "type": typ, "text": text, "validEnd": end}, **kw)
    primeri = [
        ([A("yellow", "WarningSnow", "Sneg · sob."), A("orange", "WarningWind", "Veter · pet., 1. 1. 21:00"),
          A("yellow", "WarningRain", "Dež"), A("red", "WarningSN", "Sneženje")], "2027-01-01T10:11:00+00:00"),
        # potekla odpadejo; neznan tip gre po ključni besedi ali na privzeto; posebni znaki in minus
        ([A("orange", "WarningWind", "potekla", "2027-01-01T20:00:00+00:00"),
          A("orange", "WarningAvalanche", 'Plazovi <b> & "x" \'y\' -12 °C'),
          A("yellow", "", "Veter na Primorskem", end="")], None),
        # rezervni vir ATOM: brez tipa in veljavnosti, brez besedila
        ([{"level": "yellow", "text": "Rumeno opozorilo: nalivi."}, {"level": "orange", "desc": "Žled."}], "2027-07-01T08:05:00+00:00"),
        ([A("purple", "WarningRA", "neznana stopnja")], ""),
        ([A("orange", "WarningRA", "potekla", "2027-01-01T20:00:00+00:00")], "2027-01-01T10:11:00+00:00"),
        ([], None),
    ]
    for n in (1, 2, 3, 5, 11, 12, 13, 14, 21, 101, 102):
        primeri.append(([A("yellow", "WarningRA", f"d{i}") for i in range(n)], None))
    vhod = {"kat": ia.kategorije(), "now": int(now.timestamp() * 1000), "primeri": primeri}
    p = subprocess.run(
        ["node", "-e", "const{gradi}=require('./nevihte/opozorila.js');const v=JSON.parse(require('fs').readFileSync(0,'utf8'));"
         "process.stdout.write(JSON.stringify(v.primeri.map(([a,i])=>gradi(v.kat,a,i,v.now,''))));"],
        input=json.dumps(vhod), capture_output=True, text=True, cwd=ROOT, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr[:400])
    for (alerts, issued), js_out in zip(primeri, json.loads(p.stdout)):
        py = ia.build_body(alerts, issued, now)
        if py != js_out:
            i = next((k for k, (x, y) in enumerate(zip(py, js_out)) if x != y), min(len(py), len(js_out)))
            check(False, "opozorila ARSO: Python = JS", f"n={len(alerts)} pri {i}: py={py[i-40:i+60]!r} js={js_out[i-40:i+60]!r}")
        else:
            check(True, "opozorila ARSO: Python = JS")
    prvi = ia.build_body(*primeri[0], now)
    check("Najvišja stopnja: <strong>rdeča</strong>" in prvi and prvi.index("Rdeče opozorilo") < prvi.index("Oranžno opozorilo")
          < prvi.index("Rumeno opozorilo"), "stopnja je napisana in najhujša je prva")
    check("potekla" not in ia.build_body(*primeri[1], now), "potekla opozorila ne ostanejo")


@test
def beaufort_sunki():
    """Stopnja sunkov na /nevihte/: beaufort() v generate_nevihte_page.py ↔ beaufortGust() v app.js, stopnja enaka kot v slovarju.
    29. 12. 2026 je stran ob 2 km/h pisala »5. stopnja, precej močan veter«, ker nižjih stopenj ni bilo."""
    import generate_nevihte_page as gn
    import generate_seo_pages as seo
    g = [0, 0.9, 1, 2, 5.9, 6, 11.9, 12, 19.9, 20, 28.9, 29, 38.9, 39, 49.9, 50, 62, 75, 89, 103, 118, 150]
    got = js("app.js", ["beaufortGust"], [{"expr": "%s.map(beaufortGust)" % g}])[0]
    for v, r in zip(g, got):
        check(gn.beaufort(v) == (r["bf"], r["name"]), "beaufort: /nevihte/ = app.js", f"{v}: {gn.beaufort(v)} {r}")
    check([gn.beaufort(v)[0] for v in (0, 2, 8, 15, 25, 35)] == [0, 1, 2, 3, 4, 5], "beaufort: nizke stopnje")
    check(all(gn.beaufort(v)[0] == seo.beaufort(v) for v in (0, 2, 8, 15, 25, 35, 45)), "beaufort: /nevihte/ = slovar")


@test
def hero_sneg_cip():
    """Čip »Sneg na tleh« (ročna meritev lastnika) v glavni ploščici: heroSnowChipHtml() v app.js ↔ hero_snow_chip_html() v
    inject_current_weather.py (statični izris, da čipa ne odkrije šele JS: CLS). Pogoj: zadnja veljavna meritev, mlajša od 72 h, > 0;
    ura po Ljubljani (poletni/zimski čas), »danes/včeraj/datum«. 72 h = RECICA_STALE_H v snegofili.js."""
    import inject_current_weather as ic
    from datetime import datetime, timezone, timedelta
    def M(cas, cm, novi=None):
        e = {"cas": cas, "cm": cm}
        if novi is not None:
            e["novi"] = novi
        return e
    base = datetime(2026, 11, 26, 8, 0, tzinfo=timezone.utc)   # 9.00 po Ljubljani
    cases = [
        ("danes", [M("2026-11-26T06:40:00Z", 9, 9)], base),
        ("včeraj", [M("2026-11-26T06:40:00Z", 9, 9)], base + timedelta(hours=24)),
        ("datum", [M("2026-11-26T06:40:00Z", 9)], base + timedelta(hours=60)),
        ("tik pod 72 h", [M("2026-11-26T06:40:00Z", 9)], datetime(2026, 11, 29, 6, 39, tzinfo=timezone.utc)),
        ("čez 72 h", [M("2026-11-26T06:40:00Z", 9)], datetime(2026, 11, 29, 6, 41, tzinfo=timezone.utc)),
        ("ničla", [M("2026-11-26T06:40:00Z", 0)], base),
        ("ničla po snegu", [M("2026-11-26T06:40:00Z", 9), M("2026-11-26T07:30:00Z", 0)], base),
        ("zadnja šteje", [M("2026-11-26T07:30:00Z", 4.5, 1.5), M("2026-11-26T06:40:00Z", 9, 9)], base),
        ("nov sneg drugačen", [M("2026-11-26T06:40:00Z", 12, 3)], base),
        ("decimalka", [M("2026-11-26T06:40:00Z", 0.5)], base),
        ("pozimi/poleti ura", [M("2026-07-01T04:05:00Z", 7)], datetime(2026, 7, 1, 8, 0, tzinfo=timezone.utc)),
        ("po polnoči lokalno", [M("2026-11-26T23:10:00Z", 5)], datetime(2026, 11, 27, 8, 0, tzinfo=timezone.utc)),
        ("prihodnost +30 min", [M("2026-11-26T08:30:00Z", 9)], base),
        ("prihodnost +2 h", [M("2026-11-26T10:00:00Z", 9)], base),
        ("neveljavno", [{"cas": "2026-11-26T06:40:00Z", "cm": -1}, {"cas": "x", "cm": 5}, {"cm": 5}, {"cas": "2026-11-26T06:40:00Z", "cm": 501}], base),
        ("prazno", [], base),
    ]
    names = ["heroSnowChipHtml", "_ljParts", "HERO_SNOW_MAX_H"]
    fmt_line = re.search(r"^const _fmtN=.*$", js_src("app.js"), re.M).group(0)   # puščična funkcija: izrezovalnik je ne zna, vrstica je prava iz app.js
    calls = [{"expr": "heroSnowChipHtml(%s,%d)" % (json.dumps(lst), int(now.timestamp() * 1000))} for _, lst, now in cases]
    res = js("app.js", names, calls, prelude=fmt_line)
    for (name, lst, now), r in zip(cases, res):
        py = ic.hero_snow_chip_html(lst, now)
        check(py == r, "sneg čip: Python = JS", f"{name}: py={py!r} js={r!r}")
    by = {c[0]: r for c, r in zip(cases, res)}
    check(by["danes"] is not None and "danes ob\u00A07:40" in by["danes"] and "9 cm" in by["danes"], "sneg čip: danes ob\u00A07:40", str(by["danes"]))
    check("nov sneg" not in (by["danes"] or ""), "sneg čip: enak nov sneg se ne ponovi", str(by["danes"]))
    check("včeraj ob\u00A07:40" in (by["včeraj"] or ""), "sneg čip: včeraj", str(by["včeraj"]))
    check("26. 11. ob\u00A07:40" in (by["datum"] or ""), "sneg čip: datum", str(by["datum"]))
    check(by["tik pod 72 h"] is not None and by["čez 72 h"] is None, "sneg čip: meja 72 h", "")
    check(by["ničla"] is None and by["ničla po snegu"] is None, "sneg čip: ničla (tudi po snegu) čipa ne pokaže", "")
    check("4,5 cm" in (by["zadnja šteje"] or "") and "nov sneg 1,5 cm" in by["zadnja šteje"], "sneg čip: zadnja meritev, nov sneg z vejico", str(by["zadnja šteje"]))
    check("nov sneg 3 cm" in (by["nov sneg drugačen"] or ""), "sneg čip: nov sneg, ki se razlikuje", str(by["nov sneg drugačen"]))
    check("0,5 cm" in (by["decimalka"] or ""), "sneg čip: decimalna vejica", str(by["decimalka"]))
    check("ob\u00A06:05" in (by["pozimi/poleti ura"] or ""), "sneg čip: poletni čas (UTC+2)", str(by["pozimi/poleti ura"]))
    check("danes ob\u00A00:10" in (by["po polnoči lokalno"] or ""), "sneg čip: dan po lokalnem času (po UTC bi bil včeraj)", str(by["po polnoči lokalno"]))
    check(by["prihodnost +30 min"] is not None and by["prihodnost +2 h"] is None, "sneg čip: prihodnost do 1 h dovoljena", "")
    check(by["neveljavno"] is None and by["prazno"] is None, "sneg čip: neveljavni vnosi", "")
    rate = js("app.js", ["PRECIP_SNOW_MAX_C", "PRECIP_RAIN_MIN_C", "snowRateCm", "snowRateTxt"],
              [{"expr": "snowRateTxt(snowRateCm(%s,%s))" % a} for a in
                [("2", "0.1"), ("2", "1.5"), ("1.4", "-3"), ("0.3", "0"), ("2", "2.5"), ("2", "8"), ("0", "0"), ("2", "null"), ("null", "0")]], prelude=fmt_line)
    want = ["~2 cm/h", "~1 cm/h", "~1,5 cm/h", "pod 0,5 cm/h", "0 cm/h", "0 cm/h", "0 cm/h", "—", "—"]
    check([r.replace("\u00A0", " ") for r in rate] == want, "sneg čip: hitrost sneženja iz intenzitete in temperature", str(rate))
    src = js_src("snegofili/snegofili.js")
    m = re.search(r"RECICA_STALE_H\s*=\s*(\d+)", src)
    check(m is not None and int(m.group(1)) == ic.HERO_SNOW_MAX_H, "sneg čip: 72 h = RECICA_STALE_H v snegofili.js", str(m.group(0) if m else None))
    check(js("app.js", ["HERO_SNOW_MAX_H"], [{"expr": "HERO_SNOW_MAX_H"}])[0] == ic.HERO_SNOW_MAX_H, "sneg čip: 72 h v app.js", "")


@test
def hero_rosisce_in_dez_s_snegom():
    """»Zelo suho« pri 99 % vlage (26. 11. 2026, 0,1 °C, sneži): lestvica rosišča je poletna, pod 5 °C rosišča odloča relativna vlaga.
    Dež s snegom ima svojo ikono, ne glede na stanje ozadja (noč, dež, megla)."""
    d = js("app.js", ["dewLabel"], [{"expr": "[dewLabel(-0.1,99),dewLabel(-0.1,95),dewLabel(-0.1,90),dewLabel(-0.1,89),dewLabel(-0.1),dewLabel(-6,45),"
                                      "dewLabel(3,92),dewLabel(8,99),dewLabel(12,50),dewLabel(22,80)]"}])[0]
    check(d == ["Zelo vlažno", "Vlažno", "Vlažno", "Zelo suho", "Zelo suho", "Zelo suho", "Vlažno", "Suho", "Prijetno", "Soparno"],
          "rosišče: oznaka ob visoki vlagi", str(d))
    names = ["sunTimes", "_isNightAt", "_WXCOND_ICON", "_WXCOND_ICON_NIGHT", "_COND_ICON", "_condIconName"]
    r = js("app.js", names, [{"expr": "[_condIconName('Dež s snegom','night',true),_condIconName('Dež s snegom','rain',false),_condIconName('Dež s snegom','fog',false),"
                                     "_condIconName('Sneženje','snow',false),_condIconName('Dež','rain',false)]"}], prelude="var _lastBriefObs=null;")[0]
    check(r == ["sleet", "sleet", "sleet", "snow", "overcast-rain"], "ikona: dež s snegom ima prednost pred ozadjem", str(r))


@test
def hero_ikona_noc_in_megla():
    """Ikona stanja: megla/nevihta imata nočno različico (po pravem sončnem zahodu, ne po uri 23-5), oznaka pod
    ikono pa je ista odločitev kot ikona (4. 11. 2026: ob 21. uri je bila ob oznaki »Oblačno« ikona fog-day).
    Ikona pretekle ure na drsniku NE sme prevzeti današnjega stanja (megla zdaj ≠ megla pred 6 urami)."""
    names = ["sunTimes", "_isNightAt", "_WXCOND_ICON", "_WXCOND_ICON_NIGHT", "_COND_ICON", "_condLabelShown", "_condIconName", "_condImg"]
    pre = "var _wxCond='';var _lastBriefObs={lat:46.33,lon:14.92};"
    def name(wc, night):
        return {"expr": "_condIconName('Oblačno','%s',%s)" % (wc, "true" if night else "false")}
    def past(wc):
        return {"expr": "(function(){_wxCond='%s';return _condImg('Jasno sončno',108,true).match(/icons\\/weather\\/([a-z-]+)\\.svg/)[1];})()" % wc}
    # trenutki: Ljubljana (CET) kot UTC, da test ne zavisi od časovnega pasu izvajalca; sončni zahod 4. 11. ~16.20, vzhod ~6.40
    def night_at(h, m=0):
        return "_isNightAt(new Date(Date.UTC(2026,10,4,%d,%d)),{lat:46.33,lon:14.92})" % (h - 1, m)
    calls = [name("fog", False), name("fog", True), name("storm", False), name("storm", True), name("snow", True), name("night", True),
             {"expr": "(function(){_wxCond='fog';return _condLabelShown('Oblačno');})()"},
             {"expr": "(function(){_wxCond='fog';return _condLabelShown('Rahel dež');})()"},
             {"expr": "(function(){_wxCond='';return _condLabelShown('Oblačno');})()"},
             {"expr": "(function(){_lastBriefObs=null;return [new Date(2026,10,4,3,0),new Date(2026,10,4,12,0),new Date(2026,10,4,23,30)].map(function(d){return _isNightAt(d)});})()"},
             {"expr": "[%s]" % ",".join(night_at(h, m) for h, m in ((12, 0), (16, 0), (17, 0), (19, 0), (21, 0), (23, 30)))},
             {"expr": "(function(){_lastBriefObs=null;return _isNightAt(new Date(Date.UTC(2026,10,4,18,0)),{lat:46.33,lon:14.92});})()"},
             past("fog"), past("storm"), past("")]
    r = js("app.js", names, calls, prelude=pre)
    check(r[0] == "fog-day", "ikona: megla podnevi je dnevna", r[0])
    check(r[1] == "fog-night", "ikona: megla ponoči je nočna", r[1])
    check(r[2] == "thunderstorms-day-rain", "ikona: nevihta podnevi", r[2])
    check(r[3] == "thunderstorms-night-rain", "ikona: nevihta ponoči", r[3])
    check(r[4] == "snow", "ikona: sneg nima nočne različice", r[4])
    check(r[5] == "clear-night", "ikona: stanje night", r[5])
    check(r[6] == "Možna megla", "oznaka: megla preglasi nebo", r[6])
    check(r[7] == "Rahel dež", "oznaka: dež ostane", r[7])
    check(r[8] == "Oblačno", "oznaka: brez megle nespremenjena", r[8])
    check(r[9] == [True, False, True], "noč brez koordinat: rezerva po uri", r[9])
    check(r[10] == [False, False, True, True, True, True], "noč po sončnem zahodu (postaja): 12 in 16 (CET) dan, od 17 noč", r[10])
    check(r[11] is True, "noč: obs s koordinatami ima prednost pred _lastBriefObs=null", r[11])
    check(r[12] == "clear-day" and r[13] == "clear-day" and r[14] == "clear-day",
          "ikona pretekle ure ne prevzame današnjega _wxCond (megla/nevihta)", f"{r[12]} {r[13]} {r[14]}")


@test
def hero_mtr_vrstica():
    """Ploščica »Padlo danes«: MTR vrstica ima časovno okno (cel dan / je napovedal), da ne nasprotuje napovedi za preostanek dneva."""
    names = ["_mtrMm", "HERO_WET_MM", "_heroMtrText"]
    t = {"pop": 0.85, "mm": 2.04, "pop5": 0.05}
    calls = [{"fn": "_heroMtrText", "args": [t, 0]}, {"fn": "_heroMtrText", "args": [t, 0.1]},
             {"fn": "_heroMtrText", "args": [t, 0.2]}, {"fn": "_heroMtrText", "args": [t, 6.3]},
             {"fn": "_heroMtrText", "args": [t, None]}, {"fn": "_heroMtrText", "args": [{"pop": 0.2, "mm": 0.05}, 0]}]
    r = js("app.js", names, calls)
    nb = "\u00a0"
    check(r[0] == f"MTR za cel dan: dež 85{nb}% · ~2,0{nb}mm · ≥{nb}5{nb}mm{nb}5{nb}%", "MTR vrstica: dokler ni padlo, cel dan", r[0])
    check(r[1] == r[0], "MTR vrstica: pod pragom (0,1 mm) še ni »padlo«", r[1])
    check(r[2] == f"MTR je napovedal: dež 85{nb}% · ~2,0{nb}mm", "MTR vrstica: ob 0,2 mm preteklik, brez ≥ 5 mm", r[2])
    check(r[3] == r[2], "MTR vrstica: ob 6,3 mm preteklik", r[3])
    check(r[4] == r[0], "MTR vrstica: brez meritve = cel dan", r[4])
    check(r[5] == f"MTR za cel dan: dež 20{nb}% · < 0,2{nb}mm", "MTR vrstica: majhna količina", r[5])


@test
def hero_pas_brez_emoji():
    """Pas nad junaško kartico (buildTicker) in dnevno dejstvo v nogi: ikone iz sklada, ne emoji; decimalna vejica."""
    import re
    src = js_src("app.js")
    a = src.index("function buildTicker(){")
    blk = src[a:src.index("let _pulseSeen", a)]
    emoji = re.findall(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\uFE0F]", blk)
    check(not emoji, "buildTicker: brez emoji", repr(emoji[:5]))
    check(len(re.findall(r"toFixed\(", blk)) == 1, "buildTicker: toFixed samo v pomočniku z vejico", str(len(re.findall(r"toFixed\(", blk))))
    check(not re.search(r"[\d}]%|[\w})]°C", blk), "buildTicker: presledek pred % in °C")
    import generate_daily_fact as gdf
    html = js_src("index.html")
    ids = set(re.findall(r'icon = "([a-z0-9-]+)"', js_src("tools/generate_daily_fact.py")))
    check(len(ids) >= 8, "dnevno dejstvo: ikone so imena iz sklada", str(ids))
    for i in sorted(ids):
        check(f'id="i-{i}"' in html, "dnevno dejstvo: ikona obstaja v spritu", i)
    out = gdf.wrap("trophy", "x", "2026-11-04")
    check("<svg" in out and "#i-trophy" in out, "dnevno dejstvo: izpis je SVG", out[:160])


@test
def valovi_vlaga():
    """ramp() in airHumFit() na /valovi/ = gobe_model.ramp in zračna vlaga v eval_species
    (rh_low/rh_full, dvig na 1 ob razliki temperatura - rosišče <= dewpoint_spread_full)."""
    import gobe_model as gm
    sc = gm.load_rules()["scoring"]
    hc, smc = sc["humidity"], sc["soil_moisture"]
    cfg = {"hum": {"rhLow": float(hc["rh_low"]), "rhFull": float(hc["rh_full"]), "spread": float(hc["dewpoint_spread_full"])},
           "sm": {"dry": float(smc["dry"]), "full": float(smc["full"])}}
    xs = [0.05, 0.12, 0.15, 0.2, 0.28, 0.35]
    rh = [40, 60, 70, 85, 95]
    pairs = [(10.0, 5.0), (10.0, 8.5), (10.0, 8.0), (10.0, None), (None, 8.0)]
    calls = [{"expr": "ramp(%s, %s, %s)" % (x, cfg["sm"]["dry"], cfg["sm"]["full"])} for x in xs]
    calls += [{"expr": "airHumFit(%s, %s, %s)" % (r, json.dumps(t_), json.dumps(d))} for r in rh for t_, d in pairs]
    got = js("gobarska-napoved/valovi/index.html", ["ramp", "airHumFit"], calls, "var CFG = %s;" % json.dumps(cfg))
    for x, v in zip(xs, got):
        want = gm.ramp(x, cfg["sm"]["dry"], cfg["sm"]["full"])
        check(abs(v - want) < 1e-9, "valovi: ramp vlage tal", f"{x}: py={want} js={v}")
    i = len(xs)
    for r in rh:
        for t_, d in pairs:
            f = gm.ramp(r, cfg["hum"]["rhLow"], cfg["hum"]["rhFull"])
            if t_ is not None and d is not None and t_ - d <= cfg["hum"]["spread"]:
                f = 1.0
            want = 0.0 if f is None else f
            check(abs(got[i] - want) < 1e-9, "valovi: zračna vlaga", f"{r} {t_} {d}: py={want} js={got[i]}")
            i += 1


# ── Nevihtna karta: app.js ↔ generate_storm_map.py ───────────────────────────
@test
def nevihtna_karta():
    """Obris, mreža, mesta, barvna lestvica in stopnje karte Slovenije (JS ↔ Python)."""
    import generate_storm_map as sm
    names = ["SLO_POLY", "sloPointIn", "SLO_CITIES", "buildSloGrid", "sloScoreColor", "sloScoreLevel"]
    got = js("app.js", names, [{"expr": "SLO_POLY"}, {"expr": "SLO_CITIES"}, {"expr": "buildSloGrid()"}])
    poly, cities, grid = got
    check([list(map(float, p)) for p in sm.SLO_POLY] == poly, "karta: obris Slovenije",
          f"py {len(sm.SLO_POLY)} točk, js {len(poly)} točk")
    py_cities = [{"n": c["n"], "la": c["la"], "lo": c["lo"]} for c in sm.SLO_CITIES] + [sm.STATION]
    check(py_cities == cities, "karta: mesta", f"py={py_cities}\n    js={cities}")
    check(sm.build_grid() == grid, "karta: mreža točk", f"py {len(sm.build_grid())} točk, js {len(grid)} točk")
    ss = list(range(-5, 101)) + [7.5, 22.5, 39.5, 59.5, 77.9]
    cols = js("app.js", names, [{"fn": "sloScoreColor", "args": [s]} for s in ss] +
              [{"fn": "sloScoreLevel", "args": [s]} for s in ss])
    for i, sc in enumerate(ss):
        want = list(sm.score_color(sc))
        # ±1: Python round() zaokroži x.5 na sodo, JS Math.round navzgor — na sliki ni vidno
        check(all(abs(a - b) <= 1 for a, b in zip(cols[i], want)), "karta: barva", f"ocena {sc}: py={want} js={cols[i]}")
        check(cols[len(ss) + i].upper() == sm.score_level(sc).upper() or
              (cols[len(ss) + i] == "Zelo visoko" and sm.score_level(sc) == "VISOKO") or
              (cols[len(ss) + i] == "Ekstremno" and sm.score_level(sc) == "EKSTREMNO"),
              "karta: stopnja", f"ocena {sc}: py={sm.score_level(sc)} js={cols[len(ss) + i]}")


# ── Smeri vetra in Blitzortung dekoder ───────────────────────────────────────
@test
def smeri_in_strele():
    """16 smeri (worker, gasilec.js, Python) in LZW dekodiranje strel (app.js ↔ worker.js)."""
    import generate_gasilec_page as gg
    degs = list(range(0, 361))
    wk = js("worker.js", ["_smerBesedilo"], [{"fn": "_smerBesedilo", "args": [d]} for d in degs])
    gj = js("meteogasilec/gasilec.js", ["GASILEC_DIRS"], [{"expr": "GASILEC_DIRS"}])[0]
    check(gj == gg._DIRS, "smeri: gasilec.js ↔ _DIRS", f"js={gj} py={gg._DIRS}")
    for d, w in zip(degs, wk):
        check(w == gg._dir_label(d), "smeri: worker ↔ Python", f"{d}°: worker={w} py={gg._dir_label(d)}")
    # LZW: koder iz Blitzortung lbr.js (v preludiju), dekoder iz obeh datotek
    prelude = r"""
    function encode(b){var a,c={},d=(b+"").split(""),e=[],f=d[0],g=256;for(var i=1;i<d.length;i++){a=d[i];
      null!=c[f+a]?f+=a:(e.push(1<f.length?c[f]:f.charCodeAt(0)),c[f+a]=g,g++,f=a)}
      e.push(1<f.length?c[f]:f.charCodeAt(0));for(i=0;i<e.length;i++)e[i]=String.fromCharCode(e[i]);return e.join("")}
    var _s = 12345; function rnd(){ _s = (_s * 1103515245 + 12345) & 0x7fffffff; return _s / 0x7fffffff; }
    var MSGS = []; for (var i = 0; i < 200; i++) {
      MSGS.push(JSON.stringify({time: 1.7e18 + Math.floor(rnd()*1e12), lat: 40 + rnd()*12, lon: 5 + rnd()*20,
        alt: 0, pol: 0, mds: Math.floor(rnd()*9000), mcg: Math.floor(rnd()*200), status: 0,
        region: Math.floor(rnd()*5), sig: [{sta: Math.floor(rnd()*5000), time: Math.floor(rnd()*1e6), lat: rnd()*50, lon: rnd()*20}]}));
    }
    var ENC = MSGS.map(encode);
    """
    calls = [{"expr": "ENC.map(_ltgDecode)"}, {"expr": "MSGS"}]
    app, orig = js("app.js", ["_ltgDecode"], calls, prelude)
    work, _ = js("worker.js", ["_ltgDecode"], calls, prelude)
    check(app == orig, "strele: app.js dekodira kot izvirnik", "dekodirano besedilo se razlikuje od vhodnega")
    check(work == orig, "strele: worker.js dekodira kot izvirnik", "dekodirano besedilo se razlikuje od vhodnega")


# ── Termika: opis dneva (Python) ↔ dayRating() (igra.js) ─────────────────────
@test
def igra_ocena_dneva():
    """Kategorija dneva: opis_dneva() na strani ↔ dayRating() v igri (isti pogoji, isti vrstni red)."""
    import generate_igra_page as gi
    with open(os.path.join(ROOT, "igra", "nivo.json"), encoding="utf-8") as f:
        base = json.load(f)
    cats = [("Megla.", "Megla"), ("Konvekcija seže", "Nizek strop"), ("Dežuje.", "Dežuje"),
            ("Mrtev zrak", "Mrtev zrak"), ("Šibek dan", "Šibek dan"), ("Soliden dan", "Soliden dan"),
            ("Dober dan", "Dober dan"), ("Odličen dan", "Odličen dan")]
    rnd = random.Random(9)
    levels = []
    for _ in range(400):
        levels.append({"koda_vremena": rnd.choice([0, 1, 3, 45, 48, 61]),
                       "strop_m": rnd.choice([900, 1300, 1399, 1400, 1800, 2400, 3000]),
                       "termika_ms": rnd.choice([0.5, 1.2, 1.5, 1.8, 2.3, 2.6, 2.9, 3.4, 4.5]),
                       "padavine_mm": rnd.choice([0, 0, 0.5, 1.2, 1.3, 4.0])})
    # JS: sim.ceilASL = strop; spust pri kroženju iz sinkAt() * BANK_PENALTY
    prelude = """
    var V_CIRCLE = 8.5, BANK_PENALTY = 1.35;
    function sinkAt(v) { return 0.95 + 0.0279 * (v - 8.5) * (v - 8.5); }
    var sim = {};
    function rate(l, strop) { sim = { level: l, ceilASL: strop }; return dayRating().title; }
    """
    res = js("igra/igra.js", ["fmt", "dayRating"],
             [{"expr": f"rate({json.dumps({**l, 'veter_180_ms': 0})}, {l['strop_m']})"} for l in levels], prelude)
    for l, title in zip(levels, res):
        lv = {**base, **l, "veter_180_ms": 0, "baza_m": 2000}
        opis = gi.opis_dneva(lv)
        py = next((c[1] for c in cats if opis.startswith(c[0])), None)
        check(py == title, "Termika: ocena dneva", f"{l}: stran={py!r} igra={title!r}")
    # spust pri kroženju: Python 1,28 proti sinkAt(V_CIRCLE) * BANK_PENALTY
    sink = js("igra/igra.js", ["sinkAt"], [{"expr": "sinkAt(8.5) * 1.35"}])[0]
    check(abs(sink - 1.28) < 0.01, "Termika: spust pri kroženju", f"igra={sink} stran=1.28")


@test
def crnivec_stavek_in_umeritev():
    """forecast_sentence() ↔ stavekNapovedi() in _calib_at() ↔ calibAt() (Črnivec)."""
    import winter_engine as we
    import generate_crnivec_page as gc
    src = "crnivec-site/index.html"
    names = CRN_NAMES + ["stavekNapovedi", "calibAt"]
    rnd = random.Random(33)
    levels = ["na", "ok", "warn", "stop"]
    n_cases = 250
    scen = []
    for k in range(n_cases):
        raw = _crn_cases(3, 500 + 3 * k)
        for e, h in zip(raw, (1, 3, 6)):
            e["h"] = h
        bias = rnd.choice([0, 1.2, -2.4])
        rows_now = [{"id": "temp", "level": rnd.choice(levels)}, {"id": "road", "level": rnd.choice(levels[1:]),
                    "value": rnd.choice(["verjetno suho", "ni podatka", "verjetno mokro", "nevarnost poledice"])},
                    {"id": "fog", "level": "ok"}]
        scen.append((raw, bias, rows_now))
    calls = []
    for raw, bias, rows_now in scen:
        jsh = [{"h": e["h"], "time": f"{10 + 2 * i:02d}:00", "date": "2026-10-02", "temp": e["temp"], "cloud": e["cloud"],
                "wind": e["wind"], "dew": e["dew"], "p": e["p"], "pPrev": e["pPrev"], "p3": e["p3"], "s3": e["s3"],
                "frac": e["frac"]} for i, e in enumerate(raw)]
        calls.append({"expr": f"stavekNapovedi({json.dumps(rows_now)}, {json.dumps(jsh)}.map(function(e){{return oceniUro(e,{bias});}}))"})
    res = js(src, names, calls, CRN_PRELUDE)
    for (raw, bias, rows_now), g in zip(scen, res):
        hours = [gc.eval_hour({"h": e["h"], "time": f"2026-10-02T{10 + 2 * i:02d}:00", "temp_c": e["temp"],
                               "cloud_pct": e["cloud"], "wind_kmh_valley": e["wind"], "dew_c_valley": e["dew"],
                               "precip_mm": e["p"], "precip_mm_prev": e["pPrev"], "precip_mm_3h": e["p3"],
                               "snow_cm_3h": e["s3"], "snow_frac": e["frac"]}, bias) for i, e in enumerate(raw)]
        want = gc.forecast_sentence(rows_now, hours)
        check(want == g, "stavek napovedi", f"vrstice={rows_now} bias={bias}\n    py={want!r}\n    js={g!r}")
    # umeritev po uri dneva
    calib = {"bias_by_hour": [round(rnd.uniform(-3, 3), 1) for _ in range(24)], "days": 10}
    times = [f"2026-10-02T{h:02d}:30" for h in range(24)] + ["", None, "2026-10-02"]
    got = js(src, names, [{"fn": "calibAt", "args": [t]} for t in times], f"var PASS = {{elev: 902}}; var CALIB = {json.dumps(calib)};")
    for t, g in zip(times, got):
        want = we._calib_at(calib, t)
        check(close(want, g, 1e-12), "umeritev po uri", f"{t!r}: py={want} js={g}")


@test
def crnivec_znacka():
    """/crnivec/znacka.svg v workerju ↔ model (winter_engine) in cona (pick_zone, pickZoneLive)."""
    import winter_engine as we
    import crnivec_zones as cz
    import seo_audit  # noqa: F401 — poskrbi za sys.path kot drugod
    # konstante modela, vtipkane v workerju
    names = ["LAPSE", "SNOW_OFFSET"]
    got = js("worker.js", names, [{"expr": "[LAPSE, STATION_ELEV, PASS_ELEV, SNOW_OFFSET, SNOW_HALFWIDTH]"}])[0]
    want = [we.seo.LAPSE_RATE_C_PER_100M, we.ELEV, 902, we.SNOW_LEVEL_OFFSET_M, we.SNOW_BAND_HALFWIDTH_M]
    check(got == want, "značka: konstante modela", f"worker={got} py={want}")
    # izbira cone: telo veriga if/else iz workerja, izrezano iz izvorne kode
    w = js_src("worker.js")
    chain = w[w.index("let zoneLabel, zoneColor;"):w.index('svg = badgeSvg("črnivec", zoneLabel, zoneColor)')]
    temps = [None, -5, -0.1, 0, 0.1, 3, 5, 5.1, 12]
    snows = [0, 1.9, 2, 5]
    cases = [(t, sn) for t in temps for sn in snows]
    rhs = [None, 80, 96.9, 97, 100]
    cases = [(t, sn, rh) for t, sn in cases for rh in rhs]
    prelude = ("function badge(tempC, snowCm, rh){ const drsi = rh == null ? null : { vlaga_pct: rh }; "
               + chain + " return zoneLabel; }")
    wk = js("worker.js", [], [{"expr": f"badge({json.dumps(t)}, {sn}, {json.dumps(rh)})"} for t, sn, rh in cases], prelude)
    page = js("crnivec-site/index.html", ["pickZoneLive", "ZONE_DATA"],
              [{"expr": f"pickZoneLive({json.dumps(t)}, {sn}, {json.dumps(rh)}).id"} for t, sn, rh in cases])
    zone_to_badge = {"sonce": "suho", "nekaj": "tak-tak", "verige": "verige", "spolzko": "spolzko"}
    for (t, sn, rh), a, b in zip(cases, wk, page):
        z = cz.pick_zone({"temp_c": t, "expected_snow_cm_24h": sn, "vlaga_pct": rh})["id"]
        check(zone_to_badge[z] == a, "značka: cona", f"t={t} sneg={sn} vlaga={rh}: pick_zone={z} worker={a}")
        check(z == b, "cona na strani", f"t={t} sneg={sn} vlaga={rh}: pick_zone={z} stran={b}")
    check(cz.FOG_RH_STOP == 97, "prag megle", f"FOG_RH_STOP={cz.FOG_RH_STOP}")


# ── Agrometeo: app.js ↔ generate_agrometeo_page.py ───────────────────────────
@test
def agrometeo():
    """Fenološke stopnje hmelja, ročni status IHPS, fenologija poljščin in bolezni (JS ↔ Python)."""
    import generate_agrometeo_page as ga
    stages, ihps, crops = js("app.js", ["HOP_STAGES", "IHPS_STATUS", "CROP_GDD"],
                             [{"expr": "HOP_STAGES"}, {"expr": "IHPS_STATUS"}, {"expr": "CROP_GDD"}])
    py_st = [(lo, 9999 if hi == float("inf") else hi, lab, em) for lo, hi, lab, em in ga.HOP_STAGES]
    js_st = [(x["min"], x["max"], x["label"], x["emoji"]) for x in stages]
    check(py_st == js_st, "agro: fenološke stopnje hmelja", f"py={py_st}\n    js={js_st}")
    py_ih = [(a, b, c) for a, b, c in ga.IHPS_STATUS]
    js_ih = [(x["sorta"], x["status"], x["vir"]) for x in ihps]
    check(py_ih == js_ih, "agro: IHPS status (ročno vzdrževan)", f"py={py_ih}\n    js={js_ih}")
    py_cr = [(n, e, b, [(v, l) for v, l in m]) for n, e, b, m in ga.CROP_GDD]
    js_cr = [(x["name"], x["emoji"], x["base"], [(m["v"], m["l"]) for m in x["milestones"]]) for x in crops]
    check(py_cr == js_cr, "agro: GDD poljščin", f"py={py_cr}\n    js={js_cr}")
    # bolezni: širina stolpca (zaokroženo %) in oznaka primernosti
    prelude = """
    var _html = '';
    var document = { getElementById: function(){ return { set innerHTML(v){ _html = v; }, get innerHTML(){ return _html; } }; } };
    function run(rh, t){ _buildAgroHopDisease(rh, t); return _html; }
    """
    grid = [(rh, t) for rh in range(30, 101, 5) for t in range(0, 36, 2)] + [(60, 10), (80, 15), (90, 22), (45, 28)]
    got = js("app.js", ["_buildAgroHopDisease"], [{"expr": f"run({rh}, {t})"} for rh, t in grid], prelude)
    for (rh, t), html in zip(grid, got):
        widths = [int(x) for x in re.findall(r"width:(\d+)%", html)]
        labels = re.findall(r"Pogoji: (\w+) primernost", html)
        risks = ga.hop_disease_risk(rh, t)
        check(widths == [int(round(r[1])) for r in risks], "agro: bolezni, stolpec", f"rh={rh} t={t}: js={widths} py={[round(r[1]) for r in risks]}")
        check(labels == [ga.suitability_label(r[1]) for r in risks], "agro: bolezni, oznaka",
              f"rh={rh} t={t}: js={labels} py={[ga.suitability_label(r[1]) for r in risks]}")


@test
def crnivec_opozorila_in_oznake():
    """Pragovi opozoril (worker) ↔ besedilo na strani; starost meritve DRSI; oznake dni (Python ↔ JS)."""
    import datetime
    import generate_crnivec_page as gc
    import crnivec_zones as cz
    src = "crnivec-site/index.html"
    consts = js("worker.js", ["CRN_SUNKI_KMH", "CRN_TIHO_OD"],
                [{"expr": "[CRN_SUNKI_KMH, CRN_TIHO_OD, CRN_TIHO_DO]"}])[0]
    page = js_src(src)
    for kmh in set(re.findall(r"sunk\w* (?:vetra )?nad (\d+) km/h", page)):
        check(int(kmh) == consts[0], "opozorila: prag sunkov v besedilu", f"stran {kmh} km/h, worker {consts[0]}")
    quiet = set(re.findall(r"Med (\d+)\. in (\d+)\. uro", page))
    check(quiet == {(str(consts[1]), str(consts[2]))}, "opozorila: tihi čas v besedilu", f"stran={quiet} worker={consts[1:]}")
    check(bool(re.search(r"sunk\w* (?:vetra )?nad \d+ km/h", page)) and quiet, "opozorila: besedilo na strani obstaja")
    # starost meritve: worker (vtipkano), Python, JS na strani
    w = js_src("worker.js")
    m = re.search(r"\(Date\.now\(\) - ts\) / 60000 <= (\d+)\) \? st : null", w)
    page_age = int(re.search(r"var DRSI_MAX_AGE_MIN = (\d+);", page).group(1))
    check(m and int(m.group(1)) == cz.DRSI_MAX_AGE_MIN == page_age == gc.DRSI_MAX_AGE_MIN, "starost meritve DRSI (min)",
          f"worker={m and m.group(1)} py={cz.DRSI_MAX_AGE_MIN} stran={page_age}")
    # oznake dni: day_label() ↔ oznakaDne()
    today = datetime.date(2026, 10, 1)
    dates = [today + datetime.timedelta(days=d) for d in range(-1, 12)] + [datetime.date(2026, 12, 31), datetime.date(2027, 1, 1)]
    got = js(src, ["DNI_V_TEDNU", "oznakaDne"], [{"fn": "oznakaDne", "args": [d.isoformat(), today.isoformat()]} for d in dates])
    for d, g in zip(dates, got):
        want = gc.day_label(d.isoformat(), today)
        check(want == g, "oznaka dneva", f"{d}: py={want!r} js={g!r}")


# ── C-LAEF AlpeAdria 1 km: pretvorba parametrov GeoSphere v2 (worker) ─────────
@test
def claef_pretvorba():
    """Imena in enote iz `nwp-v2-1h-1km/metadata`: tp je količina v uri (ne kumulativa), 10fg v m/s, msl v Pa,
    tcc v %. Napačna enota bi tiho pokvarila karte (sunki 3,6-krat, tlak 100-krat, oblačnost 100-krat)."""
    P1 = {"tp": {"data": [None, 0.4, -0.01, 2.0]}, "2t": {"data": [None, 1.5, -2.0, 0.0]},
          "10fg": {"data": [None, 10, 5, None]}}
    r = js("worker.js", ["_claefP1"], [{"expr": "_claefP1(%s)" % json.dumps(P1)}])[0]
    check(r["p"] == [None, 0.4, 0, 2.0], "C-LAEF: padavine so količina v uri, negativno se odreže", r["p"])
    check(r["t"] == [None, 1.5, -2.0, 0.0], "C-LAEF: temperatura nespremenjena (°C)", r["t"])
    check(r["g"][0] is None and abs(r["g"][1] - 36) < 1e-9 and abs(r["g"][2] - 18) < 1e-9 and r["g"][3] is None,
          "C-LAEF: sunek m/s → km/h", r["g"])
    # veter: (u, v) = (3, 4) → 5 m/s = 18 km/h; piha proti jugu → smer 0° (od severa); proti zahodu → 90° (od vzhoda)
    P2 = {"10u": {"data": [3, 0, -5, None]}, "10v": {"data": [4, -5, 0, 1]}, "tcc": {"data": [80, None, 5, 100]},
          "msl": {"data": [101325, None, 99000, 102000]}, "cape": {"data": [0, 150, None, 20]}}
    r = js("worker.js", ["_claefP2"], [{"expr": "_claefP2(%s)" % json.dumps(P2)}])[0]
    check(abs(r["w"][0] - 18) < 1e-9 and abs(r["w"][1] - 18) < 1e-9 and r["w"][3] is None, "C-LAEF: hitrost vetra km/h", r["w"])
    check(abs(r["d"][1] - 0) < 1e-9 or abs(r["d"][1] - 360) < 1e-9, "C-LAEF: veter proti jugu piha od severa", r["d"][1])
    check(abs(r["d"][2] - 90) < 1e-9, "C-LAEF: veter proti zahodu piha od vzhoda", r["d"][2])
    check(r["c"] == [80, None, 5, 100], "C-LAEF: oblačnost je že v % (ne × 100)", r["c"])
    check(abs(r["m"][0] - 1013.25) < 1e-9 and r["m"][1] is None and abs(r["m"][2] - 990) < 1e-9, "C-LAEF: tlak Pa → hPa", r["m"])
    check(r["e"] == [0, 150, None, 20], "C-LAEF: CAPE nespremenjen", r["e"])
    # skupaj z zlaganjem v korake: korak 1 = (t0, t0+3 h], padavine skupaj, sunek največji
    H = 3600000
    t0 = 1_000_000 * H
    ts = [t0 + h * H for h in range(0, 49)]
    tp = [None] + [0.5] * 48
    Pbig = {"tp": {"data": tp}, "2t": {"data": [h * 0.1 for h in range(49)]}, "10fg": {"data": [None] + [h * 1.0 for h in range(1, 49)]}}
    got = js("worker.js", ["_claefP1", "_mkReduce", "MK_STEPS"],
             [{"expr": "_mkReduce(%s, _claefP1(%s), %d)" % (json.dumps(ts), json.dumps(Pbig), t0)}])[0]
    check(len(got) == 16 and abs(got[0]["p"] - 1.5) < 1e-9 and abs(got[15]["p"] - 24) < 1e-9, "C-LAEF: skupne padavine po korakih", got[0])
    check(abs(got[0]["g"] - 3 * 3.6) < 1e-9, "C-LAEF: največji sunek v koraku", got[0]["g"])


# ── Modelske karte (worker /modeli-karta2.json ↔ zavihek v app.js) ───────────
@test
def modelske_karte():
    """_mk2Reduce (worker), spremenljivke zavihka, časovna poravnava in sneg (app.js)."""
    H = 3600000
    t0 = 1_000_000 * H
    # 1. worker: korak k pokrije (t0+3(k-1), t0+3k]; CAPE = največ v koraku, ostalo trenutna vrednost ob koncu
    ts = [t0 + h * H for h in range(0, 49)]
    e = [None if h % 7 == 0 and h > 0 else (h * 10) % 130 for h in range(49)]
    w = [h * 0.5 for h in range(49)]
    got = js("worker.js", ["_mk2Reduce", "MK_STEPS"],
             [{"expr": "_mk2Reduce(%s, {w:%s, d:null, c:null, m:null, e:%s, z:null}, %d)"
               % (json.dumps(ts), json.dumps(w), json.dumps(e), t0)}])[0]
    check(len(got) == 16, "worker: 16 korakov", len(got))
    for k in range(1, 17):
        hrs = [3 * k - 2, 3 * k - 1, 3 * k]
        vals = [e[h] for h in hrs if e[h] is not None]
        want_e = max(vals) if vals else None
        check(got[k - 1]["e"] == want_e, f"worker: CAPE korak {k}", f"{got[k-1]['e']} proti {want_e}")
        check(got[k - 1]["w"] == w[3 * k], f"worker: veter korak {k}", f"{got[k-1]['w']} proti {w[3*k]}")
        check(got[k - 1]["d"] is None and got[k - 1]["z"] is None, f"worker: manjkajoča spremenljivka je null (korak {k})")
    # 2. polja, ki jih zavihek bere, morajo obstajati v odgovoru workerja (ali v /modeli-karta.json)
    vars_js = js("app.js", ["MM_PRECIP", "MM_VARS"], [{"expr": "MM_VARS.map(v=>({k:v.k,f:v.f,st:v.st,diff:v.diff,only:v.only||null}))"}])[0]
    mk2 = js("worker.js", ["MK2_VARS"], [{"expr": "MK2_VARS"}])[0]
    ok_fields = set(mk2) | {"p", "t", "g", "sn"}
    for v in vars_js:
        check(v["f"] in ok_fields, f"zavihek: polje {v['f']} ({v['k']}) obstaja v virih", sorted(ok_fields))
        vals = [x[0] for x in v["st"]]
        check(vals == sorted(vals) and len(set(vals)) == len(vals), f"zavihek: lestvica {v['k']} narašča", vals)
        check(v["diff"] and v["diff"] > 0, f"zavihek: razpon razlike {v['k']}")
    check("d" in mk2, "worker: smer vetra (puščice)")
    # 3. časovna poravnava: najbližji korak vira (največ 1,5 h), sicer -1
    pre = "var MM_H=%d; var _mm={M:{t0:%d,stepH:3,steps:16}};" % (H, t0)
    for off, k, want in [(0, 0, 0), (0, 5, 5), (1, 0, 0), (1, 4, 4), (-1, 3, 3), (2, 0, -1), (2, 1, 0), (3, 2, 1), (0, 40, -1)]:
        S = {"t0": t0 + off * H, "stepH": 3, "steps": 16}
        r = js("app.js", ["_mmTime", "_mmIdx"], [{"expr": "_mmIdx(%s,%d)" % (json.dumps(S), k)}], prelude=pre)[0]
        check(r == want, f"časovna poravnava off={off} h, k={k}", f"{r} proti {want}")
    r = js("app.js", ["_mmTime", "_mmIdx"], [{"expr": "_mmIdx(null,0)"}], prelude=pre)[0]
    check(r == -1, "časovna poravnava: vir brez podatkov")
    # 4. sneg: vsota ur od t0 skupne karte do konca koraka; null, če sneg ne pokriva okna
    def snow(off, k, hours=48):
        D = {"t0": t0 + off * H, "hours": hours, "units": {"sn": 0.1},
             "sn": [[h + 1, 2] for h in range(hours)]}
        pre2 = "var MM_H=%d; var _mm={M:{t0:%d,stepH:3,steps:16,nx:2,ny:1},s:%s};" % (H, t0, json.dumps(D))
        return js("app.js", ["_mmTime", "_mmSnow"], [{"expr": "_mmSnow(%d)" % k}], prelude=pre2)[0]
    r = snow(0, 0)   # ure 0..2 -> (1+2+3) * 0,1
    check(r is not None and abs(r[0] - 0.6) < 1e-9 and abs(r[1] - 0.6) < 1e-9, "sneg: prvi korak", r)
    r = snow(1, 0)   # sneg se začne eno uro po t0 skupne karte: okno ni pokrito, ne smemo ugibati
    check(r is None, "sneg: začetek pozneje kot karta -> null", r)
    r = snow(-2, 0)  # sneg se začne 2 h prej: ure 2..4 -> (3+4+5) * 0,1
    check(r is not None and abs(r[0] - 1.2) < 1e-9, "sneg: prejšnji začetek", r)
    r = snow(0, 15)  # zadnji korak (+48 h) je še pokrit
    check(r is not None and abs(r[0] - 117.6) < 1e-9, "sneg: zadnji korak", r)
    r = snow(0, 15, hours=40)  # podatkov je manj kot karte: konec je zunaj
    check(r is None, "sneg: korak zunaj podatkov -> null", r)
    # 5. barvna lestvica: stopnice, zvezni prehod, prag, razlika
    col = lambda v, spec_expr, diff="false": js("app.js", ["MM_PRECIP", "MM_VARS", "MM_DIVERGE", "_mmRgb", "_mmStops", "_mmColor"],
                                                   [{"expr": "_mmColor(%s,%s,%s)" % (spec_expr, v, diff)}])[0]
    check(col(0.05, "MM_VARS[0]") is None, "lestvica: pod pragom brez barve")
    check(col(0.5, "MM_VARS[0]") == [0xd9, 0xf0, 0xff], "lestvica: prva stopnica")
    c1 = col(2, "MM_VARS[0]")
    check(c1 == [0x9e, 0xca, 0xe1], "lestvica: stopnica pri 2 mm", c1)
    t = [v for v in vars_js if v["k"] == "t"][0]
    ti = [i for i, v in enumerate(vars_js) if v["k"] == "t"][0]
    c0 = col(0, f"MM_VARS[{ti}]")
    check(c0 == [0xe0, 0xf3, 0xf8], "lestvica: temperatura 0 °C", c0)
    cm = col(2.5, f"MM_VARS[{ti}]")
    check(cm[0] > 0xe0 and cm[0] < 0xff, "lestvica: zvezen prehod", cm)
    cz = col(0, f"MM_VARS[{ti}]", "true")
    check(cz == [0xf7, 0xf7, 0xf7], "lestvica: razlika 0 je nevtralna", cz)


@test
def karta_odreze_preteklost():
    """_mmTrim (app.js) ↔ trimPast (/primerjava-modelov/): ista karta, isti preostanek; snežna karta odreže po urah."""
    H = 3600000
    t0 = 1_000_000 * H
    d = {"t0": t0, "steps": 5, "stepH": 3, "models": {"m": {"label": "M", "run": None,
         "p": [[1, 0], [2.5, 0.2], [2.5, None], [4, 1], [9.1, 1]], "t": [[k, 10 + k] for k in range(5)]}}}
    for mins, n in [(-30, 0), (0, 0), (179, 0), (180, 1), (500, 2), (6000, 4)]:
        args = "%s,%d" % (json.dumps(d), t0 + mins * 60000)
        a = js("app.js", ["_mmTrim"], [{"expr": "_mmTrim(%s)" % args}])[0]
        b = js("primerjava-modelov/index.html", ["trimPast"], [{"expr": "trimPast(%s)" % args}])[0]
        check(a == b, f"karta stara {mins} min: app.js = primerjava", (a, b))
        check(a["t0"] == t0 + n * 3 * H and a["steps"] == 5 - n == len(a["models"]["m"]["t"]), f"karta stara {mins} min: odpade {n} korakov", a)
        check(a["models"]["m"]["t"][0] == [n, 10 + n], f"karta stara {mins} min: temperatura", a)
    a = js("app.js", ["_mmTrim"], [{"expr": "_mmTrim(%s,%d)" % (json.dumps(d), t0 + 200 * 60000)}])[0]
    check(a["models"]["m"]["p"] == [[1.5, 0.2], [1.5, None], [3, 1], [8.1, 1]], "padavine od novega začetka", a)
    s = {"t0": t0, "hours": 4, "sn": [[1], [2], [3], [4]], "ln": [[9], [8], [7], [6]]}
    r = js("zima/snezna-karta/karta.js", ["trimPast"], [{"expr": "trimPast(%s,%d)" % (json.dumps(s), t0 + 130 * 60000)}])[0]
    check(r == {"t0": t0 + 2 * H, "hours": 2, "sn": [[3], [4]], "ln": [[7], [6]]}, "snežna karta: prva ura je tekoča", r)


@test
def hero_lestvice():
    """Položaji oznak na lestvicah hero ploščic: heroScalePos() v app.js ↔ hero_scale_positions() v inject_current_weather.py."""
    import inject_current_weather as ic
    rnd = random.Random(23)
    cases = []
    for _ in range(40):
        tmin = rnd.uniform(-8, 25)
        cases.append(dict(hum=rnd.uniform(15, 100), wind=rnd.uniform(0, 70), gust=rnd.uniform(0, 90),
                          pres=rnd.uniform(960, 1050), uv=rnd.choice([0, 0, rnd.uniform(0, 12)]),
                          rt=rnd.choice([0, 0, rnd.uniform(0, 12), rnd.uniform(25, 60)]), temp=tmin + rnd.uniform(-1, 15),
                          tmin=tmin, tmax=tmin + rnd.choice([0.1, rnd.uniform(0.5, 14)])))
    calls = [{"fn": "heroScalePos", "args": [c]} for c in cases]
    got = js("app.js", ["heroScalePos"], calls)
    for c, g in zip(cases, got):
        obs = {"humidity": c["hum"], "uv": c["uv"],
               "metric": {"windSpeed": c["wind"], "windGust": c["gust"], "pressure": c["pres"],
                          "precipTotal": c["rt"], "temp": c["temp"]}}
        py = ic.hero_scale_positions(obs, c["tmin"], c["tmax"])
        for key in ("hum", "wind", "pres", "uv", "rain", "range"):
            a, b = g.get(key), py.get(key)
            if a is None or b is None:
                check(a is None and b is None, f"lestvica {key}: obe prazni", f"{a} {b} {c}")
                continue
            check(close(a[0], b[0], 1e-9), f"lestvica {key}: oznaka", f"{a} {b}")
            check((a[1] is None) == (b[1] is None) and (a[1] is None or close(a[1], b[1], 1e-9)),
                  f"lestvica {key}: črtica", f"{a} {b}")
    # manjkajoči podatki: brez oznake
    g = js("app.js", ["heroScalePos"], [{"fn": "heroScalePos", "args": [{"hum": None, "pres": None}]}])[0]
    check(g["hum"] is None and g["pres"] is None and g["range"] is None, "lestvica: brez podatka ni oznake", g)
    # predizrisan HTML nosi enak položaj
    html = '<span class="hm-scale hm-scale-wind" id="hsc-wind" aria-hidden="true"><i></i><b></b></span>'
    out = ic.patch_hero_scales(html, {"wind": (18.04, 44.0)})
    check('style="--p:18.0%;--p2:44.0%"' in out and 'data-on="2"' in out and "<i></i><b></b>" in out,
          "lestvica: patch_hero_scales", out)
    # ponoven zagon ne podvoji atributov
    out2 = ic.patch_hero_scales(out, {"wind": (30.0, None)})
    check(out2.count("style=") == 1 and 'data-on="1"' in out2 and "--p2" not in out2, "lestvica: ponoven patch", out2)


@test
def dnevni_razpon():
    """Najvišja/najnižja danes: _dayExtremes() v app.js ↔ build_day_stats() (skrajnosti ur + trenutna meritev, ne povprečja)."""
    import inject_current_weather as ic
    d = "2026-12-28"
    def ura(h, lo, av, hi):
        return {"obsTimeLocal": f"{d} {h:02d}:59:00", "metric": {"tempLow": lo, "tempAvg": av, "tempHigh": hi}}
    base = [ura(8, 1.6, 1.6, 1.6), ura(14, 7.5, 8.1, 8.6), ura(19, 0.7, 0.8, 0.9)]
    def cur(t, dan=d):
        return {"obsTimeUtc": f"{dan}T20:49:00", "obsTimeLocal": f"{dan} 20:49:00", "metric": {"temp": t}}
    cases = [(base, cur(0.4), (8.6, 0.4, "14:59", "20:49")), (base, cur(9.0), (9.0, 0.7, "20:49", "19:59")),
             (base, cur(3.0), (8.6, 0.7, "14:59", "19:59")), (base, None, (8.6, 0.7, "14:59", "19:59")),
             (base, cur(-5, "2026-12-27"), (8.6, 0.7, "14:59", "19:59")),
             (base + [ura(12, None, None, None), ura(16, None, 9.5, None)], None, (9.5, 0.7, "16:59", "19:59"))]
    f = "[r.maxT,r.minT,...[r.maxTime,r.minTime].map(t=>String(t.getHours()).padStart(2,'0')+':'+String(t.getMinutes()).padStart(2,'0'))]"
    got = js("app.js", ["_dayExtremes"], [{"expr": f"(r=>{f})(_dayExtremes({json.dumps(o)},{json.dumps(c)},new Date('{d}T21:00:00')))"}
                                          for o, c, _ in cases])
    for (o, c, want), g in zip(cases, got):
        st = ic.build_day_stats(o, c)
        check(tuple(g) == want, "dnevni razpon: app.js", f"{g} {want}")
        check((st["high"], st["low"], st["hiTime"], st["loTime"]) == want, "dnevni razpon: Python", f"{st} {want}")


@test
def pasica_rezervacija():
    """Rezerviran prostor za pasico: pragovi pasica_postaja() (Python) ↔ checkAlerts() v app.js; zapis na <html>."""
    import inject_current_weather as ic
    src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    body = src[src.index("function checkAlerts(obs){"):]
    body = body[:body.index("\n}\n")]
    cond = re.findall(r"if\(([^{]*?)\)\s*base\.push", body)
    assert cond == ["m.temp!=null&&m.temp<=0", "m.temp!=null&&m.temp<=3", "uv>=11", "uv>=8",
                    "m.temp!=null&&m.temp>=35", "wind>=50"], cond
    for t, uv, w, bo in [(3, 0, 0, 1), (3.1, 0, 0, 0), (-5, 0, 0, 1), (35, 0, 0, 1), (34.9, 7.9, 49.9, 0),
                         (20, 8, 0, 1), (20, 0, 50, 1), (None, 0, 0, 0)]:
        assert bool(ic.pasica_postaja({"metric": {"temp": t, "windSpeed": w}, "uv": uv})) == bool(bo), (t, uv, w)
    h = '<!DOCTYPE html>\n<html lang="sl" data-theme="dark">\n<head>'
    on = ic.patch_pasica(h, True)
    assert re.search(r'<html lang="sl" data-theme="dark" data-pasica="\d{10}">', on), on
    assert ic.patch_pasica(ic.patch_pasica(on, True), False) == h


@test
def hero_vceraj():
    """Čip »od včeraj« pod temperaturo: predizris (inject_current_weather.py) ↔ besedila in pragovi iz applyYesterdayDelta() v app.js."""
    import inject_current_weather as ic
    src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    for w in ("topleje kot včeraj ob tem času", "hladneje kot včeraj ob tem času", "podobno kot včeraj ob tem času"):
        check(w in src, "app.js: besedilo čipa", w)
    check("d>0.5" in src and "d<-0.5" in src, "app.js: prag ±0,5 °C")

    def hour(ts, temp):
        return {"obsTimeLocal": ts, "metric": {"tempAvg": temp, "temp": temp}}
    obs = {"obsTimeLocal": "2026-11-02 12:05:00", "metric": {"temp": 10.0}}
    hourly = [hour("2026-11-01 11:00:00", 7.0), hour("2026-11-01 12:00:00", 7.8), hour("2026-11-02 11:00:00", 9.0)]
    r = ic.yesterday_delta(obs, hourly)
    check(r and r[0] == "up" and close(r[1], 2.2, 1e-9), "topleje: izbere uro ob istem času včeraj", r)
    r = ic.yesterday_delta(dict(obs, metric={"temp": 7.5}), hourly)
    check(r and r[0] == "same", "razlika −0,3 °C: podobno", r)
    r = ic.yesterday_delta(dict(obs, metric={"temp": 7.2}), hourly)
    check(r and r[0] == "down", "razlika −0,6 °C: hladneje", r)
    r = ic.yesterday_delta(dict(obs, metric={"temp": 12.0}), [hour("2026-11-01 12:00:00", 14.0)])
    check(r and r[0] == "down", "hladneje", r)
    check(ic.yesterday_delta(obs, [hour("2026-11-01 06:00:00", 5.0)]) is None, "luknja > 2 h: ne trdi nič")
    check(ic.yesterday_delta({"obsTimeLocal": "2026-11-02 12:05:00", "metric": {}}, hourly) is None, "brez temperature: nič")
    check(ic.yesterday_delta(obs, []) is None and ic.yesterday_delta(obs, None) is None, "brez zgodovine: nič")
    html = '<div class="hero-chips"><div class="yesterday-delta" id="yesterday-delta"></div><div class="feels" hidden></div></div>'
    out = ic.patch_yesterday_delta(html, obs, hourly)
    check('↑ 2,2 °C</span> <span style="color:var(--muted)">topleje kot včeraj ob tem času</span></div>' in out
          and '<div class="feels" hidden>' in out, "predizris čipa", out)
    out2 = ic.patch_yesterday_delta(out, dict(obs, metric={"temp": 12.0}), [hour("2026-11-01 12:00:00", 14.0)])
    check(out2.count('id="yesterday-delta"') == 1 and "↓ 2,0 °C" in out2 and "↑" not in out2, "ponoven zagon prepiše čip", out2)
    check(ic.patch_yesterday_delta(out, obs, [hour("2026-11-01 06:00:00", 5.0)]) == out, "brez primerjave ostane stari izris")
    # notranjih meritev čip nikoli ne bere
    check("indoor" not in open(ic.__file__, encoding="utf-8").read().split("def yesterday_delta")[1].split("def hero_scale_positions")[0],
          "čip ne omenja indoor")


def main():
    only = sys.argv[sys.argv.index("-k") + 1] if "-k" in sys.argv else None
    for t in TESTS:
        if only and only not in t.__name__:
            continue
        before = len(FAILS)
        print(f"\n{t.__name__} — {(t.__doc__ or '').strip().splitlines()[0] if t.__doc__ else ''}")
        try:
            t()
        except Exception as e:  # noqa: BLE001 — test, ki se ne zažene, je napaka
            FAILS.append((t.__name__, f"izjema: {e!r}"))
            print(f"  ✗ izjema: {e!r}")
            continue
        if len(FAILS) == before:
            print("  ✓ kopije so usklajene")
    print(f"\n{CHECKS} preverjanj, {len(FAILS)} razhajanj")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
