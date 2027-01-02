#!/usr/bin/env python3
"""Preizkus krajevnih strani (/vreme-mozirje/ ipd.): vsaka ima statično meritev z
atributoma data-loc/data-where (po njiju jo najde inject_current_weather.py),
smer postaje glede na kraj je nasprotna smeri kraja glede na postajo (prej je
stala obratno), naslov je znotraj 60 znakov in omenja »po urah«."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as g  # noqa: E402
import inject_current_weather as inj  # noqa: E402

ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f"✗ {name} {detail}")


# 1) Nasprotna smer: vsaka osem kompasnih smeri je sebi nasprotna dvakrat.
for d in g._OPPOSITE_COMPASS:
    check(f"nasprotje {d}", g._OPPOSITE_COMPASS[g._opposite_compass(d)] == d)
check("severovzhodno → jugozahodno", g._opposite_compass("severovzhodno") == "jugozahodno")

# 2) Krajevne strani so v odkritih ciljih injektorja in imajo markerja.
found = {os.path.basename(os.path.dirname(p)) for p, _t, _c in inj.town_targets()}
for t in g.NEARBY_TOWNS:
    check(f"{t['slug']} odkrita", t["slug"] in found)
    path = os.path.join(g.ROOT, t["slug"], "index.html")
    html = open(path, encoding="utf-8").read()
    check(f"{t['slug']} markerja", inj.START in html and inj.END in html)
    m = re.search(r"<title>([^<]*)</title>", html)
    check(f"{t['slug']} naslov ≤ 60", m and len(m.group(1)) <= 60, m.group(1) if m else "")
    check(f"{t['slug']} naslov »po urah«", m and "po urah" in m.group(1))
    # Postaja je v nasprotni smeri kot kraj: kraj Mozirje je severovzhodno od postaje,
    # postaja pa jugozahodno od Mozirja.
    dirn = g._bearing_compass(g.LAT, g.LON, t["lat"], t["lon"])
    where = re.search(r'data-where="([^"]*)"', html)
    check(f"{t['slug']} smer postaje", where and g._opposite_compass(dirn) in where.group(1),
          where.group(1) if where else "")

# 2b) Kampi in Menina imajo markerja napovedi in so v injektorju napovedi (sicer bi ostali prazni).
import inject_forecast as IF  # noqa: E402
tw = {t[0] for t in IF.TOWNS}
for slug in ["vreme-kamp-menina"] + [c["slug"] for c in g.VALLEY_CAMPS]:
    html = open(os.path.join(g.ROOT, slug, "index.html"), encoding="utf-8").read()
    check(f"{slug} markerja napovedi", IF.FC7_START in html and IF.FCH_START in html)
    check(f"{slug} v TOWNS", slug in tw)

# 3) Blok z `place` ima kraj v besedilu in v atributih; brez `place` je kot prej.
b = inj.build_block_history(inj.TAIL_TOWN, inj.CLS_RECICA, ("Mozirju", "3 km jugozahodno od Mozirja, 26 m više"))
check("blok kraj", "Vreme v Mozirju" in b and 'data-loc="Mozirju"' in b)
b0 = inj.build_block_history(inj.TAIL_RECICA, inj.CLS_RECICA)
check("blok brez kraja", "data-loc" not in b0 and "Zadnja znana dnevna meritev" in b0)

# 4) »Na kratko« + grafa po mesecih (računano iz history.json, ne vtipkano; HTML se zgradi v delovnem toku).
hist = g.load_history()
mc = g.monthly_climate(hist)
check("mesečno podnebje ima 12 mesecev", len(mc) == 12)
for t in g.NEARBY_TOWNS:
    lapse = -g.LAPSE_RATE_C_PER_100M * (t["elev"] - g.ELEV) / 100
    kratko, chart, qa = g.town_climate_blocks(hist, t, lapse, g.climate_facts(hist))
    check(f"{t['slug']} Na kratko", "Na kratko:" in kratko and t["loc"] in kratko)
    check(f"{t['slug']} grafa", chart.count("<svg") == 4 and chart.count('role="img"') == 4)   # vsak graf ima risbo za telefon in za računalnik
    check(f"{t['slug']} FAQ", len(qa) == 2 and all(q.strip() and a.strip() for q, a in qa))
    check(f"{t['slug']} pravi minus", "okrog -" not in kratko and "okrog -" not in qa[0][1])
    check(f"{t['slug']} brez notranjih meritev", "indoor" not in (kratko + chart).lower())

# 5) Logarska dolina ima napoved (koordinate doline), »zadnjih 14 dni« računa po meritvah, ne po ERA5.
check("Logarska v TOWNS", "vreme-logarska-dolina" in tw)
import datetime as _dt
syn = {}
d0 = _dt.date(2024, 1, 1)
for i in range(900):
    d = (d0 + _dt.timedelta(days=i)).isoformat()
    syn[d] = {"tempAvg": 10.0, "tempHigh": 14.0, "tempLow": 6.0, "precipTotal": 0.0, "src": "station"}
last = max(syn)
syn[last]["tempAvg"] = 15.0
syn[(_dt.date.fromisoformat(last) - _dt.timedelta(days=1)).isoformat()]["src"] = "era5"
sent, svg = g.recent_days_block(syn)
check("zadnjih dni: stavek in SVG", sent and "<svg" in svg and "nad običajnim" in sent)
check("zadnjih dni: ERA5 izpuščen", svg.count("<circle") == 28)   # 14 dni × dve risbi
check("običajno ≈ 10", abs(g.day_normal(syn, last) - 10.0) < 0.5)

# 6) Zadnjih 24 ur (WX-24H): dež je razlika kumulative, ki se ob polnoči ponastavi; stara meritev,
#    premalo ur ali luknja čez polnoč ne smejo dati napačne številke.
import town_blocks as TB  # noqa: E402
_utc = _dt.timezone.utc
NOW = _dt.datetime(2026, 12, 21, 19, 10, tzinfo=_utc)          # 20.10 po lokalnem času


def _obs(skip=(), rain_h=(22, 23, 0, 1)):
    out, total = [], 0.0
    t = _dt.datetime(2026, 12, 20, 0, 59, 58)
    while t <= _dt.datetime(2026, 12, 21, 19, 59, 58):
        if t.hour == 0:
            total = 0.0
        if t.hour in rain_h:
            total += 1.5
        if (t.day, t.hour) not in skip:
            out.append({"obsTimeLocal": t.strftime("%Y-%m-%d %H:%M:%S"),
                        "obsTimeUtc": (t - _dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "humidityAvg": 80,
                        "metric": {"tempAvg": float(t.hour), "tempHigh": t.hour + 0.5, "tempLow": t.hour - 0.5,
                                   "precipTotal": total, "windspeedHigh": 10.0 + t.hour}})
        t += _dt.timedelta(hours=1)
    return out


d24 = TB.last_24h(_obs(), NOW)
check("24 ur: 24 vrstic", d24 and len(d24["rows"]) == 24)
check("24 ur: dež čez polnoč 6,0 mm", abs(sum(r["rain"] for r in d24["rows"]) - 6.0) < 1e-6)
b24 = TB.build_24h(d24, "Mozirju", "3 km jugozahodno od Mozirja")
check("24 ur: najvišja in najnižja", "23,5 °C" in b24 and "−0,5 °C" in b24 and "6,0 mm" in b24)
check("24 ur: obdobje", "Od 20. decembra ob 20.00 do 21. decembra ob 20.00" in b24, b24[:400])
check("24 ur: pove, da je meritev iz Rečice", "v Mozirju meritev nimamo" in b24)
check("24 ur: osem vrstic in graf", b24.count("<tr><td>") == 8 and 'role="img"' in b24)
check("24 ur: brez dežja", "padavin ni izmeril" in TB.build_24h(TB.last_24h(_obs(rain_h=()), NOW)))
gap = TB.last_24h(_obs(skip={(20, 23)}), NOW)
check("24 ur: luknja pred polnočjo -> dež neznan", gap and "Dežemer je izmeril" not in TB.build_24h(gap)
      and "23 od 24 ur" in TB.build_24h(gap))
check("24 ur: premalo ur", TB.last_24h(_obs(skip={(21, h) for h in range(2, 9)}), NOW) is None)
check("24 ur: stara meritev", TB.last_24h(_obs(), NOW + _dt.timedelta(hours=4)) is None)
page = f"a{b24}b"
check("24 ur: neuspel prenos obdrži svež blok", TB.patch_24h(page, None, now=NOW) == page)
check("24 ur: neuspel prenos odstrani star blok",
      "trenutno ni na voljo" in TB.patch_24h(page, None, now=NOW + _dt.timedelta(hours=8)))
check("24 ur: stran brez markerjev nespremenjena", TB.patch_24h("x", _obs(), now=NOW) == "x")

# 7) Primerjava krajev (WX-CMP): višine usklajene z generatorjem, popoldne govori o jutri, napoved ni meritev.
check("višine krajev", IF.CMP_ELEV == {t["slug"]: t["elev"] for t in g.NEARBY_TOWNS})
check("višina postaje", IF.STATION_ELEV == g.ELEV)


def _om(hi, p=0.0):
    return {"daily": {"time": ["2026-12-21", "2026-12-22"], "temperature_2m_max": [hi, hi + 2],
                      "temperature_2m_min": [hi - 6, hi - 5], "precipitation_sum": [p, p]}}


pl = [("vreme-recica-ob-savinji", "Rečica ob Savinji", 366, _om(4.0)),
      ("vreme-mozirje", "Mozirje", 340, _om(5.2)), ("vreme-solcava", "Solčava", 644, _om(0.1, 7.0))]
c = TB.build_cmp(pl, "vreme-mozirje", _dt.datetime(2026, 12, 21, 9, 5))
check("primerjava dopoldne", "Danes bo po napovedi najtopleje v kraju Mozirje (do 5 °C)" in c
      and "1,2 °C več kot za Rečico" in c and "za Solčavo: 7 mm" in c, c[:500])
check("primerjava: lasten kraj ni povezava", "<strong>Mozirje</strong>" in c and 'href="/vreme-mozirje/"' not in c)
check("primerjava: napoved, ne meritve", "ne meritve" in c and "21. decembra ob 9.05" in c)
check("primerjava popoldne govori o jutri", "Jutri bo" in TB.build_cmp(pl, "vreme-mozirje", _dt.datetime(2026, 12, 21, 16, 0)))
check("primerjava brez Rečice", TB.build_cmp([(*pl[0][:3], None)] + pl[1:] + pl[1:], "vreme-mozirje", _dt.datetime(2026, 12, 21, 9)) is None)
check("primerjava: enake padavine brez »največ«", "povsod približno enako" in TB.build_cmp(
    [(*x[:3], _om(3.0, 4.0)) for x in pl], "vreme-mozirje", _dt.datetime(2026, 12, 21, 9)))
check("primerjava s premalo kraji", TB.build_cmp(pl[:2], "vreme-mozirje", _dt.datetime(2026, 12, 21, 9)) is None)

# 8) Napoved v stavkih (WX-SUM): okna padavin, sneg, zvečer brez »danes«, premalo ur -> None, krog z markerji.
def _omh(hi=6.0, wet=None, snow=0.0, n=168):
    t0 = _dt.datetime(2026, 12, 22)
    ts = [t0 + _dt.timedelta(hours=i) for i in range(n)]
    dn = [t0 + _dt.timedelta(days=i) for i in range(n // 24)]
    return {"hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in ts],
                       "temperature_2m": [hi if t.hour == 14 else hi - 7 if t.hour == 6 else hi - 4 for t in ts],
                       "precipitation": [1.0 if t in (wet or ()) else 0.0 for t in ts],
                       "precipitation_probability": [10] * n, "snowfall": [snow if t in (wet or ()) else 0 for t in ts]},
            "daily": {"time": [d.strftime("%Y-%m-%d") for d in dn], "temperature_2m_max": [hi + i for i in range(len(dn))],
                      "temperature_2m_min": [-float(i) for i in range(len(dn))], "precipitation_sum": [0.0] * len(dn)}}


_w = [_dt.datetime(2026, 12, 23, h) for h in (16, 17, 18)]
n10 = _dt.datetime(2026, 12, 22, 10, 5)
z = TB.build_sum(_omh(wet=_w), "v Nazarjah", _omh(hi=7.5), n10)
check("povzetek: danes, ponoči, jutri", all(x in z for x in ("Danes</strong> do večera bo do 6 °C", "ohladi na −1 °C",
      "najtopleje okrog 14. ure, 6 °C")), z)
check("povzetek: okno padavin", "padavine med 15. in 18. uro, skupaj 3,0 mm" in z and "snega" not in z, z)
check("povzetek: razlika do Rečice", "za 1,5 °C nižja kot na Rečici" in z, z)
check("povzetek: naslednji dnevi", "najtopleje bo v ponedeljek (12 °C)" in z and "najhladneje pa v ponedeljek (−6 °C)" in z, z)
check("povzetek: napoved, ne meritev", "ne meritev" in z and "22. decembra ob 10.05" in z)
check("povzetek: sneg", "približno 3 cm snega" in TB.build_sum(_omh(wet=_w, snow=1.0), "v Lučah", None, n10))
zv = TB.build_sum(_omh(), "v Lučah", None, _dt.datetime(2026, 12, 22, 21, 5))
check("povzetek: zvečer brez »danes do večera«", "Danes</strong>" not in zv and "Nocoj" in zv and "Rečici" not in zv)
check("povzetek: polnoč je 24. ura", "med 23. in 24. uro" in TB.build_sum(_omh(wet=[_dt.datetime(2026, 12, 23)]), "v Lučah", None, n10))
check("povzetek: premalo ur", TB.build_sum(_omh(n=30), "v Lučah", None, n10) is None)

# Okrešelj (WX-OKR): napoved na višini koče, samo na strani Logarska dolina.
okr = TB.build_okr(_omh(n=168), n10)
check("Okrešelj: pet dni in višina", okr.count("<tr><th") == 6 and "1378 m" in okr and "ne meritev" in okr and "ARSO" in okr)
check("Okrešelj: sneg v tabeli", "24 cm" in TB.build_okr(_omh(n=168, wet=[_dt.datetime(2026, 12, 23, h) for h in range(1, 24)] + [_dt.datetime(2026, 12, 24)], snow=1.0), n10))
check("Okrešelj: premalo ur", TB.build_okr(_omh(n=40), n10) is None)
check("Okrešelj: rezervni blok ima oznaki", TB.OKR_START in TB.fallback_okr() and TB.OKR_END in TB.fallback_okr())
check("povzetek: kraj se ohrani", TB.sum_place(TB.fallback_sum("v Nazarjah")) == TB.sum_place(z) == "v Nazarjah"
      and TB.sum_place("<p>brez</p>") is None)

# Povezava na Živi relief: vsaka krajevna stran kaže na svoj kraj, ki ga izbirnik na /zivi-relief/ res ima.
relief = open(os.path.join(g.ROOT, "zivi-relief", "index.html"), encoding="utf-8").read()
for t in g.NEARBY_TOWNS:
    m = re.search(r'href="/zivi-relief/\?kraj=([a-z-]+)"', g.relief_link(t["town"], t["slug"]))
    check(f"{t['slug']} povezava na relief", m and f'data-kraj="{m.group(1)}"' in relief)
check("Rečica: povezava na relief brez kraja", 'href="/zivi-relief/"' in g.relief_link("Rečica ob Savinji"))
check("neznan kraj nima povezave", g.relief_link("X", "vreme-x") == "")

# 9) Vrh strani v okvirju (kraji_okvir.py): izmerjeno in napoved se ne zlivata, kraj daleč od postaje meritve ne dobi.
import kraji_okvir as KO  # noqa: E402


def _vrh(vir="postaja", kje="3 km stran"):
    return "\n".join([KO.vrh_brez(vir, kje), KO.odgovor_brez(), KO.ploscice_brez()])


def _omv():
    om = _omh(wet=_w)
    n = len(om["daily"]["time"])
    om["daily"].update(precipitation_probability_max=[30] * n, wind_speed_10m_max=[12.0] * n, weather_code=[3] * n)
    om["hourly"]["wind_speed_10m"] = [5.0] * len(om["hourly"]["time"])
    return om


OBS = {"obsTimeLocal": "2026-12-22 10:05:12", "humidity": 88, "metric": {"temp": -1.6, "dewpt": -3.0, "windSpeed": 2, "windGust": 5, "pressure": 1019.2}}
iz = KO.napolni_izmerjeno(_vrh(), OBS, 0.4)
check("vrh: izmerjeno, z razdaljo in uro", KO.stanje_vrha(iz)[2] == "izmerjeno" and "−1,6" in iz and "izmerjeno na Rečici, 3 km stran" in iz and "22. 12. ob 10.05" in iz)
check("vrh: ob mrazu dežemer ne obljublja snega", "snega dežemer skoraj ne zazna" in iz)
oba = KO.napolni_model(iz, _omv(), n10)
check("vrh: napoved izmerjene številke in ploščic ne prepiše", KO.stanje_vrha(oba)[2] == "izmerjeno" and "Padlo danes" in oba and "napoved za cel dan" not in oba)
check("stavek: danes in jutri", "Danes do 6\u00a0°C, brez padavin." in oba and "Jutri do 6\u00a0°C, dež med 15. in 18. uro." in oba, oba)
vroce = KO.napolni_izmerjeno(_vrh(), {**OBS, "metric": {**OBS["metric"], "temp": 9.6}}, 0)
check("stavek: višek ni pod izmerjeno temperaturo", "Danes do 10\u00a0°C" in KO.napolni_model(vroce, _omv(), n10))
check("stavek: od 15. ure govori o noči", "Ponoči se ohladi na −1\u00a0°C" in KO.odgovor(_omv(), _dt.datetime(2026, 12, 22, KO.VECER_H, 0))
      and "Danes do" in KO.odgovor(_omv(), _dt.datetime(2026, 12, 22, KO.VECER_H - 1, 59)))
check("stavek: MTR samo, če ga dobi", "temperatura MTR" not in oba and "temperatura MTR" in KO.odgovor(_omv(), n10, {"2026-12-23": 8.0}))
check("stavek: premalo ur", KO.odgovor(_omh(n=30), n10) is None)
mo = KO.napolni_model(_vrh("model", ""), _omv(), n10)
check("vrh: daleč od postaje je napoved, ne meritev", KO.stanje_vrha(mo)[2] == "model" and "napoved za 22. 12. ob 10.00" in mo and "ni meritev" in mo and "izmerjeno" not in mo)
check("vrh: meritev iz Rečice ne pride na daljno stran", KO.napolni_izmerjeno(mo, OBS, 0.4) == mo)
izp = KO.napolni_model(KO.napolni_izmerjeno(iz, None, None), _omv(), n10)
check("vrh: ob izpadu postaje označena napoved", KO.stanje_vrha(izp)[2] == "model" and "postaja trenutno ne oddaja" in izp and "−1,6" not in izp)
check("vrh: ko se postaja vrne, spet meritev", KO.stanje_vrha(KO.napolni_izmerjeno(izp, OBS, 0.4))[2] == "izmerjeno")
check("vrh: stran brez okvirja nespremenjena", KO.napolni_model("x", _omv(), n10) == "x" and KO.napolni_izmerjeno("x", OBS, 0) == "x")
for t in g.NEARBY_TOWNS:
    km = g._haversine_km(g.LAT, g.LON, t["lat"], t["lon"]) if hasattr(g, "_haversine_km") else None
    if km is not None:
        check(f"{t['slug']} vir vrha", (km <= KO.NAJDLJE_KM) == (t["slug"] in ("vreme-mozirje", "vreme-nazarje")), str(km))
gd = KO.graf_dni(_omv(), n10)
check("graf dni: dve risbi z opisom, brez MTR legende", gd.count("<svg") == 2 and gd.count('role="img"') == 2 and "MTR" not in gd and "danes" in gd)
check("graf dni: MTR z legendo", "MTR, naš model za Rečico" in KO.graf_dni(_omv(), n10, {"2026-12-22": {"tmax": 5.0, "tmin": -4.0}}))
check("grafi: pravi minus in vejica", not re.search(r">-\d|\d\.\d+(?:°| mm)", re.sub(r"\d+\. \d+\.", "", gd + KO.graf_ur([(n10 + _dt.timedelta(hours=i), -2.5 + i, 0.2) for i in range(12)], "x", 1))))

# 9b) Sneg ob ledišču, ki ga model šteje za dež (sneg_napoved.py; enako kot na naslovnici)
def _oms():
    """Jutri (23. 12.) do 15. ure 12 mm dežja pri 5 °C, zvečer 12 mm pri 1,2 °C; model snega nima."""
    om = _omv()
    h = om["hourly"]
    h["weather_code"] = [3] * len(h["time"])
    for i, iso in enumerate(h["time"]):
        ura = int(iso[11:13])
        if iso.startswith("2026-12-23") and 10 <= ura:
            h["precipitation"][i], h["weather_code"][i] = (2.0, 61) if ura < 16 else (1.5, 63)
            h["temperature_2m"][i] = 5.0 if ura < 16 else 1.2
        elif iso.startswith("2026-12-23"):
            h["precipitation"][i] = 0.0
    om["daily"]["weather_code"][1] = 80
    return om


ARSO = {"2026-12-23": {"shortFcst_sl": "sneženje"}, "2026-12-24": {"shortFcst_sl": "snežne plohe"}}
sm = KO.napolni_model(_vrh("model", ""), _oms(), n10, None, ARSO)
check("sneg: stavek na vrhu", "dež, nato verjetno sneg med 9. in 23. uro" in sm, sm)
check("sneg: ploščica jutri", "sneg 3–10\u00a0cm" in sm, sm)
gs = KO.graf_dni(_oms(), n10, None, ARSO)
check("sneg: graf pove vrstni red in nariše svojo ikono", "dež, nato sneg od" in gs and gs.count(KO.DEZ_SNEG) == 2)
os_ = KO.sneg_odstavek(_oms(), n10, ARSO, "Ljubno ob Savinji")
check("sneg: odstavek loči našo oceno in ARSO", "sre. 23. 12. popoldne 3–10\u00a0cm" in os_ and "naša ocena" in os_
      and "ARSO</b> (Ljubno ob Savinji) napoveduje sneg: sre. 23. 12., čet. 24. 12." in os_, os_)
check("sneg: brez snega ni odstavka", KO.sneg_odstavek(_omv(), n10) == "" and "sneg" not in KO.napolni_model(_vrh("model", ""), _omv(), n10))
check("sneg: povzetek v stavkih", "od tega verjetno 3–10\u00a0cm snega" in TB.build_sum(_oms(), "v Lučah", None, n10))
fh_ = KO.graf_ur([(n10 + _dt.timedelta(hours=i), 1.0, 1.0) for i in range(6)], "x", sneg={2, 3})
check("sneg: graf po urah ima svojo barvo in legendo", fh_.count('fill="var(--cyan)"') == 4 and "verjetno sneg" in fh_)
check("sneg: toplo ali zmrzujoč dež ni sneg", IF.SN.oceni([(n10, 2.1, 9, 63)]) is None and IF.SN.oceni([(n10, -1, 9, 66)]) is None)

# 10) Ura injektorja je ljubljanska tudi na strežniku v UTC (prej se je napoved po urah začela uro ali dve prezgodaj).
_pas = os.environ.get("TZ")
os.environ["TZ"] = "UTC"
import time as _time  # noqa: E402
_time.tzset()
raz = (IF._zdaj().replace(tzinfo=None) - _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)).total_seconds() / 3600
check("injektor: ljubljanski čas", 0.99 < raz < 2.01, f"{raz:.2f} h")
os.environ.pop("TZ") if _pas is None else os.environ.__setitem__("TZ", _pas)
_time.tzset()

print(f"{ok} preverjanj, {fail} napak")
sys.exit(1 if fail else 0)
