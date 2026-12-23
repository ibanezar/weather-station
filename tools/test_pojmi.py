#!/usr/bin/env python3
"""Preizkus vsebine pojmov na /slovar/ (generate_pojmi_pages.slovar_extras): vsak pojem ima odgovor,
FAQ in številko s postaje (ali jo pošteno izpusti), naslov je znotraj 60 znakov, notranje povezave
obstajajo, committane slovarske strani vsebujejo nov odsek, /pojmi/ so samo preusmeritve."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_pojmi_pages as g  # noqa: E402

ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f"✗ {name} {detail}")


hist = g.load_history()
extras = g.slovar_extras(hist)
check("osemnajst pojmov (6 + 12 iz slovar_razlage)", len(extras) == 18, str(len(extras)))
for slug, p in extras.items():
    check(f"{slug} odgovor", len(p["answer"]) > 40)
    check(f"{slug} FAQ >= 3", len(p["faq"]) >= 3)
    check(f"{slug} naslov <= 60", len(p["title"]) + len(" | Meteorec") <= 60 or len(p["title"]) <= 60, p["title"])
    html = p["body_html"] + " ".join(h for h, _ in p["links"])
    check(f"{slug} brez /pojmi/ povezav", "/pojmi/" not in html)
    check(f"{slug} brez notranjih meritev", "indoor" not in html.lower())
    for href in re.findall(r'href="(/[^"#?]*)"', html):
        if "." in os.path.basename(href) and not href.endswith(".html"):
            continue
        path = os.path.join(g.ROOT, href.lstrip("/")) if href.endswith(".html") \
            else os.path.join(g.ROOT, href.lstrip("/"), "index.html")
        check(f"{slug} povezava {href}", os.path.exists(path))
    disk = os.path.join(g.ROOT, "slovar", slug, "index.html")
    txt = open(disk, encoding="utf-8").read() if os.path.exists(disk) else ""
    check(f"{slug} slovarska stran ima odsek Na kratko", "<strong>Na kratko:</strong>" in txt)
    check(f"{slug} naslov strani iz pojmov", p["title"] in txt)

for slug in [p["slug"] for p in g.pages(hist)] + [""]:
    f = os.path.join(g.ROOT, "pojmi", slug, "index.html")
    t = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
    check(f"pojmi/{slug} je preusmeritev", 'name="robots" content="noindex' in t and "/slovar/" in t)

f = g.fact_barometer(hist)
check("barometer: delež v [0,1]", f is None or (0 <= f["p_drop"] <= 1 and 0 <= f["p_all"] <= 1))
f = g.fact_inverzija(hist)
check("inverzija: razpon pozitiven", f is None or (f["hi"] > 0 and f["lo"] > 0))

# Daljše razlage (22. 12. 2026): številke s postaje, brez preusmeritev /pojmi/ za te pojme.
import slovar_razlage as sr  # noqa: E402
days = g.real_days(hist)
check("sondaža: isti naslov slike ARSO kot na strani Žled", f'"{sr.SOUNDING_IMG}"' in open(os.path.join(g.ROOT, "tools", "generate_zima_page.py"), encoding="utf-8").read())
check("rosišče 20 °C / 60 % ≈ 12 °C", abs(sr.dew_point(20, 60) - 12.0) < 0.1)
check("rosišče pri 100 % = temperatura", abs(sr.dew_point(7, 100) - 7) < 1e-9)
pr = sr.fact_pressure(days)
check("tlak: ob nizkem več padavin kot ob visokem", pr and pr["low"] > pr["all"] > pr["high"])
from update_history import WIND_INVALID, _apply_precip_corrections, correct_pressure  # noqa: E402
# Stopnica v tlaku 5.-6. 8. 2022 (docs/analiza-znaki-jutri.md): surov zajem se popravi, arhiv je popravljen.
_p = {"pressureHigh": 1043.9, "pressureLow": 1043.9, "pressureAvg": 1043.9, "tempAvg": 3.0}
check("tlak pred stopnico se zniža za 8,9 hPa", correct_pressure("2022-08-04", dict(_p)) == {**{k: 1035.0 for k in _p}, "tempAvg": 3.0})
check("prehodna dneva ostaneta brez tlaka", correct_pressure("2022-08-05", dict(_p)) == correct_pressure("2022-08-06", dict(_p)) == {"tempAvg": 3.0})
check("tlak po stopnici ostane, kot je", correct_pressure("2022-08-07", dict(_p)) == _p)
check("history.json ima popravljen tlak", hist["2022-03-20"]["pressureHigh"] == 1035.0 and "pressureAvg" not in hist["2022-08-05"])
check("napačni sunki so v history.json null", all(hist[d]["windgustHigh"] is None and hist[d]["windspeedHigh"] is None for d in WIND_INVALID))
rec = {"windspeedHigh": 115.6, "windgustHigh": 115.6, "precipTotal": 12.9}
_apply_precip_corrections("2024-04-01", rec)
check("ponovni zajem napačnega sunka ne vrne", rec["windgustHigh"] is None and rec["windspeedHigh"] is None and rec["precipTotal"] == 12.9)
few = dict(list(days.items())[:20])
check("premalo dni → brez številke", not any(f(few) for f in (sr.fact_pressure, sr.fact_humid, sr.fact_calm_humid, sr.fact_heavy, sr.fact_gust, sr.fact_rain_rate)))
check("tlak na 366 m ≈ 970 hPa", abs(sr.station_pressure(1013.25, 366) - 970) < 1)
bare = sr.terms(few, g.num, g.fmt_date, g.MES_GEN)
check("razlage brez podatkov nimajo None/nan", not any(re.search(r"\bNone\b|\bnan\b", t["body_html"]) for t in bare))
for t in sr.terms(days, g.num, g.fmt_date, g.MES_GEN):
    check(f"{t['slug']} opis ≤ 160", len(t["desc"]) <= 160, str(len(t["desc"])))
    check(f"{t['slug']} ni v /pojmi/", t["slug"] not in [p["slug"] for p in g.pages(hist)])

# Sorodni pojmi, naslovi »Kaj je X?« in razmejitev biovremena (GSC 14. 11. 2026).
import generate_seo_pages as seo  # noqa: E402
terms = seo.load_glossary_terms()
cats = {}
for t in terms:
    cats.setdefault(t["cat"], []).append(t)
multi = [ts for ts in cats.values() if len(ts) >= 3]
check("slovar: kategorija z ≥ 3 pojmi obstaja", bool(multi))
for ts in multi[:3]:
    h = seo.related_terms_html(terms, ts[0])
    check(f"sorodni pojmi {ts[0]['slug']}", h.count("<li>") == min(5, len(ts) - 1) and ts[0]["slug"] not in h)
check("slovar biovreme: naslov po meri", seo.SLOVAR_TITLE["biovreme"][0].startswith("Biovreme:"))
check("slovar biovreme vodi na /biovreme/", any(h == "/biovreme/" for h, _ in seo.SLOVAR_SEE_ALSO["biovreme"]))

print(f"{ok} preverjanj, {fail} napak")
sys.exit(1 if fail else 0)
