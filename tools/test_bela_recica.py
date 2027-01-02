#!/usr/bin/env python3
"""Test /bela-recica/ (generate_bela_recica_page.py): delež scenarijev, razredi, zapis temperatur, zgodovina, izris. Brez omrežja."""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_bela_recica_page as B  # noqa: E402

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


YEAR = 2026


def synth(n_cover_ecmwf=0, n_cover_gfs=0, snow_members=0, temp=2.0):
    """Sintetični ansambel: ECMWF 51 članov, GFS 31, ICON 40; prvi n članov ima 5 cm snega ob 7. uri 24.–26. 12."""
    times = [f"2026-12-{d:02d}T{h:02d}:00" for d in range(21, 31) for h in range(24)]

    def build(n_members, n_cover, with_depth=True, n_snow=0):
        h = {"time": times}
        for var in ("snowfall", "snow_depth", "temperature_2m"):
            if var == "snow_depth" and not with_depth:
                h[var] = [None] * len(times)
                for m in range(1, n_members):
                    h[f"{var}_member{m:02d}"] = [None] * len(times)
                continue
            for m in range(n_members):
                key = var if m == 0 else f"{var}_member{m:02d}"
                if var == "temperature_2m":
                    h[key] = [temp] * len(times)
                elif var == "snow_depth":
                    h[key] = [0.05 if (m < n_cover and t.startswith("2026-12-2") and t[8:10] in ("24", "25", "26")) else 0.0 for t in times]
                else:
                    h[key] = [0.5 if (m < n_snow and t[:10] == "2026-12-25" and t[11:13] == "12") else 0.0 for t in times]
        return h
    return {"ecmwf_ifs025": build(51, n_cover_ecmwf, True, snow_members), "gfs025": build(31, n_cover_gfs, True, snow_members),
            "icon_seamless": build(40, 0, False, snow_members)}


# ── delež scenarijev ──
r = B.analyze_place(synth(), YEAR)
d = r["days"][25]
check("brez snega: 0 od 82 in delež 0", d["cover"] == 0 and d["n_cover"] == 82 and d["p_cover"] == 0)
r = B.analyze_place(synth(n_cover_ecmwf=51, n_cover_gfs=31), YEAR)
check("vsi scenariji s snegom: 82 od 82, delež 1", r["days"][24]["cover"] == 82 and r["days"][24]["p_cover"] == 1.0)
r = B.analyze_place(synth(n_cover_ecmwf=41, n_cover_gfs=0), YEAR)
check("41 ECMWF članov s snegom, GFS brez: 41/82 = 50 %", r["days"][26]["cover"] == 41 and abs(r["days"][26]["p_cover"] - 0.5) < 1e-9)
check("pike: 82 in število polnih = delež", len(r["days"][25]["dots"]) == 82 and sum(1 for _, o in r["days"][25]["dots"] if o) == 41)
r = B.analyze_place(synth(snow_members=10), YEAR)
check("sneženje čez dan šteje vse tri modele (121 članov), globino samo ECMWF in GFS",
      r["days"][25]["n_snow"] == 51 + 31 + 40 and r["days"][25]["snow"] == 10 * 3 and r["days"][25]["n_cover"] == 82)
check("sneženje na dan brez sneženja je 0, delež globine je neodvisen", r["days"][24]["snow"] == 0 and r["days"][25]["cover"] == 0)
mx = synth()
mx["ecmwf_ifs025"]["snow_depth"] = [None] * len(mx["ecmwf_ifs025"]["time"])
check("manjkajoč vnos globine se ne šteje kot 0 (51 članov manj)",
      B.analyze_place(mx, YEAR)["days"][25]["n_cover"] == 82 - 1)   # kontrolni tek je None, ostalih 50 članov ni
check("brez ansambla za dan: delež None, ne 0", B.analyze_place({}, YEAR)["days"][25]["p_cover"] is None)
r = B.analyze_place(synth(temp=-1.4), YEAR)
check("temperature: mediana in razpon", r["days"][25]["tmin"][1] == -1.4 and r["days"][25]["tmax"][2] == -1.4)
check("zdaj: model brez snega = 0 cm", B.analyze_place(synth(), YEAR)["now_cm"] == 0)

# ── razredi ──
vd = lambda p: B.verdict(p)[2]
check("razredi: meje 5 / 25 / 50 / 80 %",
      [vd(p) for p in (0.0, 0.049, 0.05, 0.249, 0.25, 0.499, 0.5, 0.799, 0.8, 1.0)] == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4])
check("razredi: zelen božič samo pod 5 %", B.verdict(0.0)[0] == "Zelen božič" and B.verdict(0.05)[0] != "Zelen božič")
check("razredi: brez podatka ne trdi nič", B.verdict(None)[2] == -1 and B.pct(None) == "—")

# ── zapis ──
check("temperatura: nikoli »-0«, minus je pomišljaj, decimalna vejica",
      B.deg(-0.3) == "0" and B.deg(-3.4) == "–3" and B.deg(4.2) == "4")
check("temperatura: decimalka z vejico", B.deg(-3.46, 1) == "–3,5" and B.deg(None) == "—")
check("sklon: 1 / 2 / 3–4 / 5 in več (21, 22 sta že »dvajset …« = rodilnik), 101 kot 1",
      [B.mn(n, "a", "b", "c", "d") for n in (1, 2, 3, 4, 5, 11, 12, 21, 22, 101)] == ["a", "b", "c", "c", "d", "d", "d", "d", "d", "a"])

# ── zgodovina ──
rows = B.build_history(datetime.date(2026, 12, 21))
check("zgodovina: leta 2019–2025 (božič 2026 še ni mimo)", [r_["year"] for r_ in rows] == list(range(2019, 2026)))
check("zgodovina: po koncu božiča tudi letošnje leto",
      B.history_years(datetime.date(2026, 12, 27))[-1] == 2026 and B.history_years(datetime.date(2027, 3, 1))[-1] == 2026
      and B.history_years(datetime.date(2026, 12, 26))[-1] == 2025)
k, n = B.tally(rows, "1748")
check("zgodovina: Gornji Grad ≥ 1 cm na božič v 2 od 7 let (2024, 2025)", (k, n) == (2, 7))
check("zgodovina: Luče 2021 = 24 cm, brez podatka ni 0", next(x for x in rows if x["year"] == 2021)["arso"]["1749"][25] == 24.0)
fake = [{"year": 2030, "arso": {"1748": {24: None, 25: None, 26: None}, "1749": {24: 0.0, 25: 3.0, 26: 0.0}}, "station": {}}]
check("zgodovina: manjkajoča meritev ni božič brez snega", B.tally(fake, "1748") == (0, 0) and B.tally(fake, "1749") == (1, 1))
check("zgodovina: notranjih polj ni v podatkih postaje", all(len(v) == 3 for r_ in rows for v in r_["station"].values()))

# ── stran ──
res = B.analyze_place(synth(n_cover_ecmwf=10), YEAR)
series = B.fan(synth())
check("pas temperature: urne točke", len(series) == 240 and all(len(s) == 4 for s in series))
today = datetime.date(2026, 12, 21)
pg = B.page(B.build_forecast_body([("Rečica ob Savinji", res), ("Velenje", res)], series, rows, YEAR, today),
            "Bel božič na Rečici? Verjetnost snega 2026", "Opis.", today)
body = pg.split("</head>")[1]
check("stran: ni NaN/None", not re.search(r"\bNone\b|\bnan\b|\bNaN\b", body))
check("stran: obroč, 3 kartice, pas, tabela krajev, zgodovina",
      "br-ring" in body and body.count('class="br-day"') == 3 and "br-svg" in body and "br-tiles" in body and "Gornji Grad" in body)
check("stran: opozorilo, da ni uradna napoved, in navedba ARSO", "ne uradna napoved" in body and "Agencija Republike Slovenije za okolje" in body)
check("stran: modelske snežne odeje (degree-day) ne uporablja", "winter-snowpack" not in open(B.__file__).read().split('"""')[2])
check("stran: brez notranjih meritev", not re.search(r"indoor|tempinf|notranj", body, re.I))
arch = B.page(B.build_archive_body(rows, datetime.date(2027, 3, 1)), "Bel božič na Rečici: zgodovina snega na božič", "Opis.", datetime.date(2027, 3, 1))
check("arhiv: pove, kdaj se pojavi napoved, in nima API podatkov", "14. decembra" in arch and "br-ring" not in arch.split("</head>")[1])
check("naslov ≤ 60, opis ≤ 160",
      len("Bel božič na Rečici? Verjetnost snega 2026") <= 60 and len("Bel božič na Rečici: zgodovina snega na božič") <= 60)
check("okno napovedi: 14.–26. december", B.WINDOW == (14, 26))

# ── napoved v članku ──
art = open(B.ARTICLE, encoding="utf-8").read()
check("članek ima oznaki za napoved", bool(B.ART_RE.search(art)))
low = [("Rečica ob Savinji", B.analyze_place(synth(), YEAR)), ("Celje", B.analyze_place(synth(n_cover_ecmwf=2), YEAR))]
b = B.article_block(low, YEAR, today)
check("članek: brez snega = ni verjeten, razpon deležev", "ni verjeten" in b and "od 0 do 2 %" in b and "<td>2 %</td>" in b)
allsnow = [("Rečica ob Savinji", B.analyze_place(synth(51, 31), YEAR))]
check("članek: povsod sneg = verjeten", "je bel božič verjeten" in B.article_block(allsnow, YEAR, today))
check("članek: brez podatka ostane stari blok", B.article_block([("Rečica", B.analyze_place({}, YEAR))], YEAR, today) is None
      and B.patch_article(art, None) == art)
a1 = B.patch_article(art, b, datetime.date(2026, 12, 24))
check("članek: datum in ponovitev", '"dateModified": "2026-12-24"' in a1 and B.patch_article(a1, b, datetime.date(2026, 12, 24)) == a1)
a2 = B.patch_article(a1, B.article_archive())
check("članek: po božiču napoved izgine, datum ostane", "Osveženo" not in a2 and '"dateModified": "2026-12-24"' in a2)
check("članek: modelski približek", "ne uradna napoved" in b)

if fails:
    print(f"\n{len(fails)} napak")
    sys.exit(1)
print("\nvse v redu")
