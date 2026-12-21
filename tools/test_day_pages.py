#!/usr/bin/env python3
"""Test strani »vreme za …« (day_score_common.py + 5 konfiguracij): pragovi, veto, okno, izris. Brez omrežja."""
import datetime, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_score_common as D  # noqa: E402
import generate_susenje_perila_page as P1  # noqa: E402
import generate_vreme_za_kolesarje_page as P2  # noqa: E402
import generate_vreme_za_cebelarje_page as P3  # noqa: E402
import generate_vreme_za_ribolov_page as P4  # noqa: E402
import generate_vreme_za_pse_page as P5  # noqa: E402
import generate_adhd_page as P6  # noqa: E402
import generate_vreme_za_vrtnarje_page as P7  # noqa: E402
import generate_sklepi_page as P8  # noqa: E402
import generate_vreme_za_sprehod_page as P9  # noqa: E402

P7._MTR = {}   # hermetično: brez prave napoved-modela.json

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


TODAY = datetime.date(2026, 6, 10)
CFGS = [P1.CFG, P2.CFG, P3.CFG, P4.CFG, P5.CFG, P6.CFG, P7.CFG, P8.CFG, P9.CFG]


def synth(**o):
    """Urni podatki za 7 dni (2 pretekla + 5 napovedanih), vsak dan enak; o = vrednosti za ves čas."""
    base = dict(temperature_2m=20, apparent_temperature=20, relative_humidity_2m=50, dew_point_2m=9, wind_speed_10m=12,
                wind_gusts_10m=20, wind_direction_10m=180, precipitation=0, precipitation_probability=0, weather_code=1,
                pressure_msl=1015, shortwave_radiation=450, uv_index=4, cloud_cover=20)
    base.update(o)
    times = []
    for i in range(-2, 5):
        d = TODAY + datetime.timedelta(days=i)
        times += [f"{d.isoformat()}T{h:02d}:00" for h in range(24)]
    return D.Ctx({"time": times, **{k: [v] * len(times) for k, v in base.items()}})


# ── pomočniki ──
check("tocke: sklanjatev", [D.tocke(n) for n in (1, 2, 3, 4, 5, 11, 12, 21, 22, 0)] ==
      ["1 točka", "2 točki", "3 točke", "4 točke", "5 točk", "11 točk", "12 točk", "21 točk", "22 točk", "0 točk"])
check("bands: meje navzgor", [D.bands(v, (10, 20, 30)) for v in (9.9, 10, 19.9, 20, 29.9, 30)] == [0, 1, 1, 2, 2, 3])
check("bands_desc: meje navzdol", [D.bands_desc(v, (18, 10, 3)) for v in (18, 17.9, 10, 9.9, 3, 2.9)] == [0, 1, 1, 2, 2, 3])
check("brez podatka = 0 točk", D.bands(None, (1, 2, 3)) == 0 and D.bands_desc(None, (3, 2, 1)) == 0)
check("raven: meje vsote", [D.level_index(s, 1, (2, 5, 8)) for s in (1, 2, 4, 5, 7, 8)] == [0, 1, 1, 2, 2, 3])
check("veto: 3 točke dajo vsaj raven 2", D.level_index(3, 3, (2, 5, 8)) == 2 and D.level_index(9, 3, (2, 5, 8)) == 3)
check("compass", [D.compass(x) for x in (0, 44, 90, 200, 359)] == ["S", "SV", "V", "J", "S"])
check("prevladujoča smer ob enakih vetrovih", abs(D.mean_dir([90, 90], [10, 10]) - 90) < 1e-6)
check("okno: najdaljše zaporedje, ob izenačenju prvo",
      D.best_window([(8, 0), (9, 1), (10, 3), (11, 0), (12, 0), (13, 0), (14, 3)]) == (11, 13)
      and D.best_window([(8, 0), (9, 0), (10, 3), (11, 0), (12, 0)]) == (8, 9))
check("okno: premalo zaporednih ur / vrzel / brez podatka",
      D.best_window([(8, 0), (10, 0)]) is None and D.best_window([(8, 0), (9, None), (10, 0)]) is None
      and D.best_window([(8, 3), (9, 2)]) is None)
check("zapis okna", D.fmt_hours(11, 13) == "11.00–14.00")

# ── dobri in slabi dnevi po straneh ──
good = {c["slug"]: D.build_days(c, synth(), TODAY)[0] for c in CFGS}
check("suh topel dan: perilo ≤ dobro", good["susenje-perila"]["lvl"] <= 1)
check("suh topel dan: kolesarji odlično/dobro", good["vreme-za-kolesarje"]["lvl"] <= 1)
check("suh topel dan: čebelarji odlično/dobro", good["vreme-za-cebelarje"]["lvl"] <= 1)
check("stabilno brez dežja: ribolov ugodno/povprečno", good["vreme-za-ribolov"]["lvl"] <= 1)
check("topel dan: pes odlično/dobro", good["vreme-za-pse"]["lvl"] <= 1)

storm = dict(precipitation=2, precipitation_probability=95, weather_code=95, relative_humidity_2m=97, wind_speed_10m=35,
             wind_gusts_10m=70, temperature_2m=9, apparent_temperature=6, shortwave_radiation=20)
for c in CFGS:
    d = D.build_days(c, synth(**storm), TODAY)[0]
    check(f"nevihta in dež: {c['slug']} vsaj raven 2", d["lvl"] >= 2)

check("perilo: dež ≥ 0,5 mm = veto", D.build_days(P1.CFG, synth(precipitation=0.6, precipitation_probability=0), TODAY)[0]["pts"]["dez"] == 3)
# meja vsote: 10 ur × 0,06 mm = 0,6 mm >= 0,5 (veto), 10 × 0,04 = 0,4 mm < 0,5 (brez vetoja); verjetnost 0, da odloča samo vsota
check("perilo: vsota dežja 0,6 mm = veto (privzeti prag)", D.build_days(P1.CFG, synth(precipitation=0.06, precipitation_probability=0), TODAY)[0]["pts"]["dez"] == 3)
check("perilo: vsota dežja 0,4 mm brez vetoja", D.build_days(P1.CFG, synth(precipitation=0.04, precipitation_probability=0), TODAY)[0]["pts"]["dez"] < 3)
check("kolesarji: vsota dežja 0,6 mm = veto, 0,4 mm ne",
      D.build_days(P2.CFG, synth(precipitation=0.05, precipitation_probability=0), TODAY)[0]["pts"]["dez"] == 3
      and D.build_days(P2.CFG, synth(precipitation=0.03, precipitation_probability=0), TODAY)[0]["pts"]["dez"] < 3)
check("perilo: premalo vetra je slabo", D.build_days(P1.CFG, synth(wind_speed_10m=2), TODAY)[0]["pts"]["veter"] == 2)
check("perilo: sonce največ 2", max(D.build_days(P1.CFG, synth(shortwave_radiation=0), TODAY)[0]["pts"]["sonce"], 0) == 2)
check("perilo: zmrzal = 3 za temperaturo", D.build_days(P1.CFG, synth(temperature_2m=-3), TODAY)[0]["pts"]["temp"] == 3)
check("kolesarji: poledica zjutraj −3 °C = 3", D.build_days(P2.CFG, synth(temperature_2m=-3), TODAY)[0]["pts"]["poledica"] == 3)
check("kolesarji: UV največ 2", D.build_days(P2.CFG, synth(uv_index=12), TODAY)[0]["pts"]["uv"] == 2)
check("čebelarji: pod 8 °C = 3 točke", D.build_days(P3.CFG, synth(temperature_2m=5), TODAY)[0]["pts"]["temp"] == 3)
check("ribolov: tlak in dež največ 2 točki",
      D.build_days(P4.CFG, synth(pressure_msl=900, precipitation=5), TODAY)[0]["pts"]["dez"] <= 2
      and max(D.build_days(P4.CFG, synth(), TODAY)[0]["pts"]["tlak"], 0) <= 2)
check("ribolov: padavine 3 dni se seštevajo", D.build_days(P4.CFG, synth(precipitation=1), TODAY)[0]["pts"]["dez48"] >= 2)
check("pes: vročina 33 °C občutena = 3", D.build_days(P5.CFG, synth(apparent_temperature=33), TODAY)[0]["pts"]["vrocina"] == 3)
check("pes: vroč asfalt ob 31 °C in 700 W/m²",
      D.build_days(P5.CFG, synth(temperature_2m=31, shortwave_radiation=700), TODAY)[0]["pts"]["asfalt"] == 3)
check("pes: mraz −12 °C občutena = 2", D.build_days(P5.CFG, synth(apparent_temperature=-12), TODAY)[0]["pts"]["mraz"] == 2)

# ── ADHD: ocena meri pogoje za navade, ne simptomov ──
A = lambda **o: D.build_days(P6.CFG, synth(**o), TODAY)
# sintetičnih 20 °C čez noč je tropska noč, zato topel suh dan s hladno nočjo
check("adhd: topel suh dan s hladno nočjo ugodno/dobro", A(temperature_2m=14)[0]["lvl"] <= 1)
check("adhd: tropska noč (22 °C) = 3 točke za spanje", A(temperature_2m=22)[0]["pts"]["noc"] == 3)
check("adhd: tropska noč da vsaj raven »zahtevno« (veto)", A(temperature_2m=22)[0]["lvl"] >= 2)
check("adhd: hladna noč (10 °C) brez ovire", A(temperature_2m=10)[0]["pts"]["noc"] == 0)
check("adhd: noč 17 °C = 1, 19 °C = 2",
      A(temperature_2m=17)[0]["pts"]["noc"] == 1 and A(temperature_2m=19)[0]["pts"]["noc"] == 2)
last = A(temperature_2m=22)[4]
check("adhd: zadnji dan nima noči v napovedi, ocena je 0 in to piše", last["pts"]["noc"] == 0 and "še ni na voljo" in last["detail"]["noc"])
check("adhd: noč danes uporabi jutro jutri",
      P6.night_min(synth(temperature_2m=12), "2026-06-10") == 12 and P6.night_min(synth(temperature_2m=12), "2026-06-14") is None)
check("adhd: mraz −12 °C občutena = 3", A(apparent_temperature=-12)[0]["pts"]["mraz"] == 3)
check("adhd: občutena 33 °C = 2 točki za vročino", A(apparent_temperature=33)[0]["pts"]["vrocina"] == 2)
check("adhd: veter največ 2 točki", A(wind_speed_10m=60, wind_gusts_10m=100)[0]["pts"]["veter"] == 2)
check("adhd: dež največ 2 točki", A(precipitation=3, precipitation_probability=100)[0]["pts"]["dez"] == 2)
check("adhd: nevihta = 3", A(weather_code=95)[0]["pts"]["nevihta"] == 3)
check("adhd: temen dan = 1 točka, svetel 0 in največ 1",
      A(shortwave_radiation=20)[0]["pts"]["svetloba"] == 1 and A(shortwave_radiation=450)[0]["pts"]["svetloba"] == 0)
check("adhd: ura v temi je zmerna ovira, ura na svetlem brez ovir",
      P6.hour_fn(synth(shortwave_radiation=0), "2026-06-10T07:00") == 2 and P6.hour_fn(synth(), "2026-06-10T12:00") == 0)
check("adhd: nevihta ob uri = 3", P6.hour_fn(synth(weather_code=96), "2026-06-10T12:00") == 3)
_pg, _dy = D.build_page(P6.CFG, synth(), TODAY)
_body = _pg.split("</head>")[1]
check("adhd: stran ne trdi, da vreme sproži simptome",
      "Trdnih dokazov" in _body and "ne napoveduje simptomov" in _body
      and not re.search(r"sproži\w*\s+(simptom|napad|nemir)", _body.lower()))
check("adhd: navedek raziskave in nobenih zdravil z odmerki",
      "Journal of Attention Disorders" in _body and not re.search(r"\bmg\b|odmer", _body))
# starši: pot v šolo in okno po pouku
_d = "2026-06-10"
w = P6.school_walk(synth(), _d)
check("adhd/starši: pot v šolo v lepem vremenu", w and w[0] == 0 and "občutena 20 °C" in w[1] and "temno" not in w[1])
w = P6.school_walk(synth(shortwave_radiation=0), _d)
check("adhd/starši: tema na poti v šolo je opomba, ne dvig ravni", w and w[0] == 0 and "še temno" in w[1])
check("adhd/starši: tema v oknu po urah ostane zmerna ovira, na poti v šolo ne",
      P6.hour_fn(synth(shortwave_radiation=0), "2026-06-10T07:00") == 2 and P6.hour_fn(synth(shortwave_radiation=0), "2026-06-10T07:00", dark_counts=False) == 0)
check("adhd/starši: dež na poti v šolo še vedno dvigne raven",
      P6.school_walk(synth(precipitation=0.6, precipitation_probability=90), _d)[0] >= 2)
w = P6.school_walk(synth(precipitation_probability=80), _d)
check("adhd/starši: verjeten dež na poti v šolo", w and "dež verjeten (80 %)" in w[1])
check("adhd/starši: po 8. uri je pot v šolo že mimo, ob 8. uri šteje samo ura 8",
      P6.school_walk(synth(), _d, 9) is None and P6.school_walk(synth(), _d, 8) is not None)
check("adhd/starši: okno po pouku v lepem vremenu 13.00–20.00", P6.after_school(synth(), _d) == "13.00–20.00")
check("adhd/starši: ob močnem dežju po pouku ni dobrega okna", P6.after_school(synth(precipitation=2, precipitation_probability=90), _d) == "ni dobrega okna")
check("adhd/starši: po 19. uri je okno že mimo, okno se začne ob trenutni uri",
      P6.after_school(synth(), _d, 20) is None and P6.after_school(synth(), _d, 16) == "16.00–20.00")
_pgp, _ = D.build_page(P6.CFG, synth(), TODAY)
check("adhd/starši: razdelek v strani, brez NaN", "Pot v šolo" in _pgp and "Najboljše okno po pouku" in _pgp and "Za starše" in _pgp)
check("adhd: opis ≤ 160 znakov", all(len(P6.CFG["desc"](l)) <= 160 for l in P6.CFG["levels"]))

# ── vrtnarji: zmrzal po datumu iz MTR, rezerva Open-Meteo, suša, toča ──
DAY0 = "2026-06-10"
V = lambda c_, d=DAY0: P7.day_fn(c_, d)
P7._MTR = {"2026-06-11": {"date": "2026-06-11", "p_frost": 0.80, "tmin": -1.0, "night_regime": "clear_calm"}}
pv, dv = V(synth())
check("vrtnarji: MTR zmrzal 80 % = 3 točke, vir naveden", pv["zmrzal"] == 3 and "MTR" in dv["zmrzal"] and "80" in dv["zmrzal"])
check("vrtnarji: zmrzal da vsaj raven »ukrepajte«", D.build_days(P7.CFG, synth(), TODAY)[0]["lvl"] >= 2)
for pf, exp in ((0.05, 0), (0.15, 1), (0.39, 1), (0.40, 2), (0.69, 2), (0.70, 3)):
    P7._MTR = {"2026-06-11": {"date": "2026-06-11", "p_frost": pf, "tmin": 4.0, "night_regime": "mixed"}}
    check(f"vrtnarji: MTR p_frost {pf} → {exp} točk", V(synth())[0]["zmrzal"] == exp)
P7._MTR = {"2026-06-11": {"date": "2026-06-11", "p_frost": 0.05, "tmin": 2.0, "night_regime": "clear_calm"}}
pv, dv = V(synth())
check("vrtnarji: jasna mirna noč ≤ 3 °C = vsaj 1 točka (slana), pod 10 % brez številke",
      pv["zmrzal"] == 1 and "slana" in dv["zmrzal"] and "pod 10 %" in dv["zmrzal"])
P7._MTR = {"2026-06-10": {"date": "2026-06-10", "p_frost": 0.95, "tmin": -3.0, "night_regime": "clear_calm"}}
check("vrtnarji: MTR dan se izbere po datumu JUTRA po noči (d+1), ne po datumu dneva", V(synth())[0]["zmrzal"] != 3)
P7._MTR = {}
for t, exp in ((-1, 3), (1, 2), (3, 1), (10, 0)):
    pv, dv = V(synth(temperature_2m=t))
    check(f"vrtnarji: brez MTR Open-Meteo najnižja {t} °C → {exp}", pv["zmrzal"] == exp and "Open-Meteo" in dv["zmrzal"])
pv, dv = V(synth(temperature_2m=-5), "2026-06-14")
check("vrtnarji: zadnji dan noči ni v napovedi (0 točk in piše)", pv["zmrzal"] == 0 and "še ni na voljo" in dv["zmrzal"])
LAST = "2026-06-14"
check("vrtnarji: suša (7 suhih dni, 28 °C) = 3", V(synth(temperature_2m=28), LAST)[0]["susa"] == 3)
check("vrtnarji: hladno (10 °C) ni suše, dež odpravi sušo",
      V(synth(temperature_2m=10), LAST)[0]["susa"] == 0 and V(synth(temperature_2m=28, precipitation=1), LAST)[0]["susa"] == 0)
check("vrtnarji: premalo dni zgodovine = brez ocene suše", V(synth(temperature_2m=28))[0]["susa"] == 0)
check("vrtnarji: vročina 36 °C = 3", V(synth(temperature_2m=36))[0]["vrocina"] == 3)
check("vrtnarji: toča = 3, nevihta = 2", V(synth(weather_code=96))[0]["nevihta"] == 3 and V(synth(weather_code=95))[0]["nevihta"] == 2)
check("vrtnarji: dež 24 mm = 2, 9,6 mm = 1, 0 = 0",
      [V(synth(precipitation=x))[0]["dez"] for x in (1.0, 0.4, 0.0)] == [2, 1, 0])
check("vrtnarji: močan veter = 3", V(synth(wind_speed_10m=50, wind_gusts_10m=90))[0]["veter"] == 3)
check("vrtnarji: okno po urah (dež, hlad, tema, vročina)",
      P7.hour_fn(synth(precipitation=1), "2026-06-10T12:00") == 3
      and P7.hour_fn(synth(apparent_temperature=2), "2026-06-10T12:00") == 2
      and P7.hour_fn(synth(shortwave_radiation=0), "2026-06-10T12:00") == 2
      and P7.hour_fn(synth(apparent_temperature=33), "2026-06-10T12:00") == 2 and P7.hour_fn(synth(), "2026-06-10T12:00") == 0)
check("vrtnarji: zahteva 7 dni zgodovine za sušo", P7.CFG.get("past_days") == 7)
_pg7, _ = D.build_page(P7.CFG, synth(), TODAY)
check("vrtnarji: stran pove vir zmrzali, ni agronomski nasvet, FITO-INFO", "MTR" in _pg7 and "Ocena je pripomoček, ne agronomski nasvet." in _pg7 and "FITO-INFO" in _pg7)

# ── sprehod: pešec, tla, megla, tema, okno samo na svetlem ──
W = lambda **o: D.build_days(P9.CFG, synth(**o), TODAY)[0]
check("sprehod: suh topel dan odlično/dobro", W(temperature_2m=14, apparent_temperature=14)["lvl"] <= 1)
check("sprehod: občutena temperatura po pasovih",
      [P9.temp_pts(t) for t in (10, 2.9, 25, -3.1, 29, -8.1, 33)] == [0, 1, 1, 2, 2, 3, 3])
check("sprehod: padavine pri ledišču = 3 točke in vsaj raven »zahtevno« (veto)",
      W(temperature_2m=0, precipitation=0.2)["pts"]["tla"] == 3 and W(temperature_2m=0, precipitation=0.2)["lvl"] >= 2)
check("sprehod: suha slana = 1 točka, toplo 0", W(temperature_2m=-1)["pts"]["tla"] == 1 and W(temperature_2m=4)["pts"]["tla"] == 0)
check("sprehod: megla (vlaga 98 %, veter 2 km/h) 5 ur = 2 točki, brez vetra pa ne",
      W(relative_humidity_2m=98, wind_speed_10m=2)["pts"]["megla"] == 2 and W(relative_humidity_2m=98, wind_speed_10m=12)["pts"]["megla"] == 0)
check("sprehod: ura v temi je najmanj »zahtevna«, ura na svetlem brez ovir",
      P9.hour_fn(synth(shortwave_radiation=0), "2026-06-10T07:00") >= 2 and P9.hour_fn(synth(), "2026-06-10T12:00") == 0)
check("sprehod: dež ob uri = 3, nevihta = 3",
      P9.hour_fn(synth(precipitation=1), "2026-06-10T12:00") == 3 and P9.hour_fn(synth(weather_code=95), "2026-06-10T12:00") == 3)
# okno nikoli ne sega v temo: sevanje samo od 8. do 16. ure
_cs = synth()
_cs.h["shortwave_radiation"] = [200 if 8 <= int(t[11:13]) <= 16 else 0 for t in _cs.times]
_sc = D.hour_scores(P9.CFG, _cs, "2026-06-10", P9.H0, P9.H1)
_win = D.best_window(_sc)
check("sprehod: najboljše okno leži v svetlem delu dneva (8.–16. ura)", _win == (8, 16))
_cs2 = synth(shortwave_radiation=0)
check("sprehod: cel dan v temi = ni okna", D.best_window(D.hour_scores(P9.CFG, _cs2, "2026-06-10", P9.H0, P9.H1)) is None)
_svg = P9.chart_svg(P9.CFG, _cs, "2026-06-10", "Danes", _sc, _win)
check("sprehod: grafikon ima okno, 16 stolpcev in opis za bralnik",
      D.fmt_hours(8, 16) in _svg and _svg.count('rx="5"') >= 16 and 'role="img"' in _svg and "<svg" in _svg and _svg.rstrip().endswith("</svg>"))
_pg9, _ = D.build_page(P9.CFG, _cs, TODAY)
_b9 = _pg9.split("</head>")[1]
check("sprehod: stran ima grafikon za danes in jutri, brez podvojenega urnega traku",
      "Najboljše okno za sprehod" in _b9 and _b9.count('class="wk-card"') == 2 and "dv-strip" not in _b9.replace(".dv-strip", ""))
check("sprehod: naslov ≤ 60 in opis ≤ 160 znakov", len(P9.CFG["title"]) <= 60 and all(len(P9.CFG["desc"](l)) <= 160 for l in P9.CFG["levels"]))

# ── izris ──
for c in CFGS:
    page, days = D.build_page(c, synth(**storm), TODAY)
    check(f"{c['slug']}: pet dni", len(days) == 5)
    check(f"{c['slug']}: canonical", f'rel="canonical" href="https://meteorec.si{c["url"]}"' in page)
    check(f"{c['slug']}: opozorilo in metodologija", c["disclaimer_lead"] in page and 'id="metodologija"' in page)
    check(f"{c['slug']}: brez notranjih meritev", "indoor" not in page.lower())
    check(f"{c['slug']}: naslov ≤ 60 znakov", len(c["title"]) <= 60)
    body = page.split("</head>")[1]
    check(f"{c['slug']}: ni NaN/None v besedilu", not re.search(r"\bNone\b|\bnan\b|\bNaN\b", body))
    check(f"{c['slug']}: trak po urah le tam, kjer je hour_fn (brez no_strips)",
          ('class="dv-strip"' in body) == (bool(c.get("hour_fn")) and not c.get("no_strips")))
    check(f"{c['slug']}: konfiguracija usklajena",
          {k for _, _, ks in c["groups"] for k in ks} == {k for k, _, _ in c["factors"]}
          and set(c["day_fn"](synth(), "2026-06-10")[0]) == {k for k, _, _ in c["factors"]}
          and len(c["groups"]) <= 4 and len(c["levels"]) == 4 == len(c["advice"]))
# ── opozorila po ocenah ──
import json as _json, subprocess, tempfile
with tempfile.TemporaryDirectory() as td:
    pth = os.path.join(td, "ocene.json")
    D.write_summary("a-stran", "A stran", "/a/", ["x", "y", "z", "w"], [{"date": "2026-06-10", "lvl": 2, "reasons": ["r1", "r2", "r3"]}], path=pth)
    D.write_summary("b-stran", "B stran", "/b/", ["x", "y", "z", "w"], [{"date": "2026-06-11", "lvl": 0}], path=pth)
    D.write_summary("a-stran", "A stran", "/a/", ["x", "y", "z", "w"], [{"date": "2026-06-12", "lvl": 3, "reasons": []}], path=pth)
    o = _json.load(open(pth, encoding="utf-8"))
    check("write_summary: strani se ohranijo, posamezna se prepiše", set(o["pages"]) == {"a-stran", "b-stran"} and o["pages"]["a-stran"]["days"][0]["lvl"] == 3)
    check("write_summary: razlogov največ 2 in časovni žig UTC", len(_json.loads(_json.dumps(o))["pages"]["b-stran"]["days"][0]["reasons"]) == 0 and o["generated"].endswith("Z"))
    D.write_summary("a-stran", "A stran", "/a/", ["x", "y", "z", "w"], [{"date": "d", "lvl": 1, "reasons": ["1", "2", "3"]}], path=pth)
    check("write_summary: največ 2 razloga", len(_json.load(open(pth))["pages"]["a-stran"]["days"][0]["reasons"]) == 2)
wsrc = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "worker.js"), encoding="utf-8").read()
m = re.search(r"const OCENE_MAX_RULES = (\d+);", wsrc)
check("opozorila: največ pravil ↔ OCENE_MAX_RULES v worker.js", m and int(m.group(1)) == D.ALERT_MAX_RULES)
check("opozorila: možnosti ravni (le0, le1, ge2, ge3)", [v for v, _ in D.alert_options(["a", "b", "c", "d"])] == ["le0", "le1", "ge2", "ge3"])
for c in CFGS:
    page, _days = D.build_page(c, synth(), TODAY)
    body = page.split("</head>")[1]
    check(f"{c['slug']}: gradnik opozorila in skript", 'id="ov-alert"' in body and 'id="ov-op"' in body and "site:'ocene'" in body and c["short"] in body)
    check(f"{c['slug']}: ima kratko ime za obvestila", bool(c.get("short")))
    m2 = re.search(r"<script>\n(\(function\(\)\{\n  var SLUG=.*?)</script>", body, re.S)
    ok2 = False
    if m2:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(m2.group(1))
        ok2 = subprocess.run(["node", "--check", f.name], capture_output=True).returncode == 0
        os.unlink(f.name)
    check(f"{c['slug']}: skript opozoril je veljaven JS", ok2)
check("barve skupin: največ 4", all(len(c["groups"]) <= 4 for c in CFGS))
sys.exit(1 if fails else 0)
