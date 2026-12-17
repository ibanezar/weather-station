#!/usr/bin/env python3
"""Test animacije Ursidov (tools/ursidi_animacija.py) in efemerid (tools/nebo_efemeride.py).

Varuje: (1) fazo lune proti IMO (mlaj 9. 12., ščip 24. 12. ob 01.28 UT, osvetljenost ob vrhu 96–98 %),
(2) da JS pretvorba koordinat v animaciji da isto višino/azimut kot Python (noden, ista formula), (3) radiant blizu Kochaba in Severnico na višini
zemljepisne širine, (4) zgodbo (ob vrhu luna visoko, pred zoro nizko, luna ob 18.00 nad obzorjem in ob 8.00 pod njim), (5) zapis besedil.
Poženi: python3 tools/test_ursidi_animacija.py
"""
import datetime
import json
import math
import os
import re
import subprocess
import tempfile
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nebo_efemeride as ne  # noqa: E402
import ursidi_animacija as ua  # noqa: E402

FAILS = []
UTC = datetime.timezone.utc


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("✗", msg)


def unix(y, m, d, h=0, mi=0):
    return datetime.datetime(y, m, d, h, mi, tzinfo=UTC).timestamp()


def main():
    D = ua.build_data()
    lat, lon = D["lat"], 14.921137

    # 1) luna proti IMO (koledar 2026: mlaj 9. 12., ščip 24. 12. ob 01.28 UT po EarthSky/IMO)
    ts = np.arange(unix(2026, 12, 22), unix(2026, 12, 26), 60.0)
    _, _, _, el = ne.moon_state(ts, lat, lon)
    full = datetime.datetime.fromtimestamp(ts[int(np.argmax(el))], UTC)
    check(abs((full - datetime.datetime(2026, 12, 24, 1, 28, tzinfo=UTC)).total_seconds()) < 1.5 * 3600, f"ščip {full}")
    ts = np.arange(unix(2026, 12, 8), unix(2026, 12, 11), 60.0)
    _, _, _, el = ne.moon_state(ts, lat, lon)
    new = datetime.datetime.fromtimestamp(ts[int(np.argmin(el))], UTC)
    check(new.date() == datetime.date(2026, 12, 9), f"mlaj {new}")
    _, _, ill, _ = ne.moon_state(np.array([unix(2026, 12, 22, 22)]), lat, lon)
    check(0.95 <= float(ill[0]) <= 0.99, f"osvetljenost ob vrhu {float(ill[0]):.3f} (IMO 96 %, drugi viri 98 %)")

    # 2) JS pretvorba koordinat = Python
    js = ua.JS
    m = re.search(r"function altaz\(ra,dec,lst\)\{.*?return \[alt,az\];\}", js, re.S)
    check(bool(m), "JS altaz ni najden")
    if m:
        script = "var D={lat:%s};function dg(a){return a*Math.PI/180}function cl(x,a,b){return x<a?a:x>b?b:x}%s\n" % (lat, m.group(0))
        pts = [(217, 76, 20.0), (37.95, 89.26, 140.0), (165.9, 61.7, 280.5), (10.1, 56.5, 5.0), (222.7, 74.2, 359.0)]
        script += "var P=%s;console.log(JSON.stringify(P.map(function(p){return altaz(p[0],p[1],p[2])})))" % json.dumps([list(p) for p in pts])
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
        got = json.loads(out)
        for (ra, dec, lst_), (a, z) in zip(pts, got):
            pa, pz = ne.altaz(ra, dec, np.array([lst_]), lat)
            check(abs(a - float(pa[0])) < 1e-6 and abs(((z - float(pz[0]) + 180) % 360) - 180) < 1e-6, f"altaz JS≠Python za {ra},{dec},{lst_}")

    # 3) zvezde: radiant blizu Kochaba, Severnica na višini širine
    names = {s[0]: s for s in ua.STARS}
    kochab = names["Kochab"]
    cosd = (math.sin(math.radians(kochab[2])) * math.sin(math.radians(ua.DEC_RAD))
            + math.cos(math.radians(kochab[2])) * math.cos(math.radians(ua.DEC_RAD)) * math.cos(math.radians(kochab[1] - ua.RA_RAD)))
    sep = math.degrees(math.acos(cosd))
    check(sep < 4.0, f"radiant {sep:.1f}° od Kochaba")
    pol = names["Severnica"]
    pa, _ = ne.altaz(pol[1], pol[2], np.array([0.0, 90.0, 180.0, 270.0]), lat)
    check(float(pa.min()) > lat - 1.5 and float(pa.max()) < lat + 1.5, f"Severnica mora biti na višini ≈ širine ({pa.min():.1f}..{pa.max():.1f})")
    check(min(D["raAlt"]) > 30, "radiant se mora ves čas držati nad 30° (cirkumpolaren)")

    # 4) zgodba in zapisi
    wp, wd = D["win"]["peak"], D["win"]["dawn"]
    check(wp["moon"] > 45 and wd["moon"] < 20 and wd["ra"] > wp["ra"], f"zgodba oken {wp} {wd}")
    check(D["moonAlt"][0] > 0 and D["moonAlt"][-1] < 0, "luna ob 18.00 nad, ob koncu pod obzorjem")
    check(len(D["H"]) == 2 * ua.AZ_HALF + 1, "dolžina obzorja")
    check(len(D["moonAlt"]) == len(D["raAlt"]) == D["span"] // D["step"] + 1, "dolžine nizov")
    for k, w in (("peak", wp), ("dawn", wd)):
        check(len(D["meteors"][k]) == round(w["rate"]), f"število ponazorjenih utrinkov {k}")
    blob = json.dumps(D["scenes"] + D["summary"] + D["steps"], ensure_ascii=False)
    check(not re.search(r"\d:\d\d", blob), "ura z dvopičjem")
    check("0 h" not in blob.replace("10 h", "").replace("20 h", ""), "besedilo vsebuje »0 h«")
    check("indoor" not in blob.lower() and "indoor" not in ua.standalone_html(D).lower(), "notranje meritve")
    html = ua.inline_html(D)
    check("ur-play" in html and "UR_DATA" in html and html.count("<svg id=\"ur-svg\"") == 1, "vdelan predvajalnik")

    # 5) članek: meje, skladnost številk z animacijo, brez notranjih meritev
    import generate_ursidi_post as gp
    art = gp.build_article()
    check(len(art["title"]) <= 60, f"naslov {len(art['title'])} znakov")
    check(len(art["meta_description"]) <= 160, f"opis {len(art['meta_description'])} znakov")
    txt = gp.plain_text(art)
    check(f"{ua.nf(wp['ra'], 0)}° visoko, luna pa {ua.nf(wp['moon'], 0)}°" in txt, "številke vrha v članku se ujemajo z animacijo")
    check(f"s {ua.nf(D['raAlt'][0], 0)}° ob 18.00" in txt, "višina radianta ob 18.00 enaka kot v animaciji")
    check("Uporaba vsebine" in txt and "negotov" in txt and "ravno obzorje" in txt, "obvezne opombe v članku")
    check(not re.search(r"\d:\d\d", txt) and "indoor" not in txt.lower() and "uštap" not in txt, "slogovne/zasebnostne napake v članku")
    X = gp.hills_extra(D)
    check(X["dark_flat"] == 0 and 0 < X["dark_hills"] < 60, f"temno nebo brez lune {X}")

    # 6) zadnji prizor (luna za hribom), Rimska cesta, prizori in sintaksa JS
    check(D["hillMin"] == X["hidden_from"] and D["gap"] == X["dark_hills"], f"zakritje lune in temno okno enaka kot v članku: {D['hillMin']} {D['gap']} {X}")
    check(D["hillMin"] < D["darkEnd"] <= D["win"]["hill"]["b"] and D["win"]["hill"]["a"] == wd["b"], "okno zadnjega prizora")
    check(f"{ua.clock(D['hillMin'])}" in txt and f"{ua.dur(D['gap'])}" in txt, "zakritje in trajanje temnega neba tudi v članku")
    check(len(D["steps"]) == 4 and ua.dur(D["gap"]) in D["steps"][-1], "četrti korak (hrib) v besedilu pod animacijo")
    sc = D["scenes"]
    check(all(sc[i]["b"] == sc[i + 1]["a"] for i in range(len(sc) - 1)) and sc[-1]["b"] == D["total"], "prizori si sledijo brez vrzeli")
    for s_ in sc[1:5]:
        check(s_["a"] < s_["sw0"] < s_["sw1"] <= s_["b"] - 0.5, f"pometanje znotraj prizora {s_['head']}")
    check(all(x < D["total"] - 1.0 for x in D["sumT"]["items"]) and D["sumT"]["n2"] + 1 < D["total"], "povzetek se konča pred koncem")
    for n_, ra_, de_ in (("Deneb", 310.36, 45.28), ("Schedar", 10.13, 56.54), ("Caph", 2.29, 59.15)):
        check(abs(ua.eq_to_galactic_b(ra_, de_)) < 8, f"{n_} ne leži v ravnini Rimske ceste")
    check(abs(ua.eq_to_galactic_b(*ua.galactic_to_eq(77.0, 5.0)) - 5.0) < 1e-6, "galaktične koordinate: obrat l,b -> RA,Dec -> b")
    check(all(abs(ua.eq_to_galactic_b(r_, d_)) < 15.5 for r_, d_, _, _ in D["mw"]), "točke Rimske ceste so blizu galaktične ravnine")
    check(len(D["Hw"]) == ua.HW1 - ua.HW0 + 1 and len(D["hillAlt"]) == len(D["moonAlt"]), "dolžine obzorja za premik pogleda")
    check(D["moonAlt"][D["hillMin"] // D["step"] - 1] > D["hillAlt"][D["hillMin"] // D["step"] - 1] - 0.5, "luna je pred zakritjem nad hribom")
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write("window={};" + "var document;" + ua.JS)
        jsf = f.name
    chk = subprocess.run(["node", "--check", jsf], capture_output=True, text=True)
    check(chk.returncode == 0, f"JS sintaksa: {chk.stderr[:200]}")
    os.unlink(jsf)

    if FAILS:
        print(f"\n{len(FAILS)} napak")
        sys.exit(1)
    print("✓ test_ursidi_animacija: vse v redu")


if __name__ == "__main__":
    main()
