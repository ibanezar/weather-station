#!/usr/bin/env python3
"""
tools/generate_jug_ogrel_dolino_post.py -- »Jug je dolino v eni uri ogrel z –1 na 6 °C« (13. 12. 2026).

Ročni podatkovni članek, ne del nobenega workflowa. Številke so izračunane iz posnetka data/jug-ogrel-dolino-1213.json (`--fetch`):
  - urni povzetki postaje IREICA1 od 11. 12. 12.00 (zunanja polja; endpoint /hourly prek meteorec.si/tv-api/), trenutna meritev,
  - napovedi za 13. 12., izdane 12. 12.: arhiv Open-Meteo (data/forecast-archive.csv), ARSO in Yr (data/forecast-forward-log.csv),
    zamrznjeni MTR (napoved-modela.json iz zadnjega commita 12. 12.), semafor (forecast_verification.json) za 12. 12.,
  - uradno opozorilo ARSO (endpoint /arso-warning) in napovedi za naslednje dni.
Primerjava z zgodovino: data/hourly-observations.csv (urna povprečja od 13. 7. 2026) in history.json (brez ERA5).

Strukturo zgodbe varujejo assert-i: če se podatki ne ujemajo z besedilom, generator pade -- članek je treba prenoviti, ne zaobiti asserta.
Članek je posnetek na dan objave. Notranjih meritev postaje članek ne uporablja (glej CLAUDE.md).

Usage:
    python3 tools/generate_jug_ogrel_dolino_post.py --fetch
    python3 tools/generate_jug_ogrel_dolino_post.py [--dry-run] [--text] [--wire] [--force]
"""
import csv
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE as BASE_STYLE, num, fig, tiles, legend  # noqa: E402  (skupni pomočniki, ne podvojeni)
import jug_animacija as ja  # noqa: E402  (animirana razlaga; isti vir za članek in video)

STYLE = BASE_STYLE.replace("</style>", ".jz-m{fill:var(--muted)}.jz-g{stroke:var(--card-border)}.jz-k{fill:var(--text)}"
                           ".jz-q{background:var(--card-bg);border:1px solid var(--card-border);border-radius:14px;padding:.8rem 1rem;margin:1.2rem 0}"
                           ".jz-q p{margin:.3rem 0}"
                           ".jz-ph{margin:1.4rem 0}.jz-ph img{display:block;width:100%;height:auto;border-radius:14px;background:#0a0f1c}"
                           ".jz-ph figcaption{color:var(--muted);font-size:.88rem;line-height:1.55;margin-top:.5rem}"
                           ".jz-pair{display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin:1.4rem 0}.jz-pair .jz-ph{margin:0}"
                           "@media(max-width:560px){.jz-pair{grid-template-columns:1fr}}"
                           "</style>")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
API = SITE + "/tv-api"              # isti worker prek lastne domene (TV_API_PATHS v worker.js)
UA = "Mozilla/5.0 (compatible; MeteorecArticle/1.0)"
DATA = os.path.join(ROOT, "data", "jug-ogrel-dolino-1213.json")
HISTORY = os.path.join(ROOT, "history.json")
HOURLY_CSV = os.path.join(ROOT, "data", "hourly-observations.csv")
ARCHIVE = os.path.join(ROOT, "data", "forecast-archive.csv")
FORWARD = os.path.join(ROOT, "data", "forecast-forward-log.csv")
VERIF = os.path.join(ROOT, "forecast_verification.json")
MODEL = os.path.join(ROOT, "napoved-modela.json")
SLUG = "jug-ogrel-dolino-v-eni-uri-1213"
IMG = f"/img/blog/{SLUG}"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-jug-ogrel-dolino.txt")
NBSP = " "
LINK = 'style="color:var(--blue)"'
TODAY = datetime.date(2026, 12, 13)
FIRST_HOUR = datetime.datetime(2026, 12, 11, 12)      # začetek grafa
C_TEMP, C_WIND = "#d95926", "#3987e5"                 # barve iz preverjenih palet semaforja (temperatura, veter)
C_TMIN, C_TMAX = "#9085e9", "#d95926"
OBS_TMAX, OBS_TMIN = 6.7, -6.7                        # dnevni skrajnosti do posnetka (preveri build_article)

# virov napovedi za 13. 12. (izdane 12. 12.): (oznaka, ključ, vir)
FC_SOURCES = [
    ("ARSO (Ljubno)", "arso"), ("Yr (MET Norway)", "yr"), ("MTR (Meteorec)", "mtr"),
    ("Open-Meteo = ICON", "best_match"), ("ECMWF IFS", "ecmwf_ifs025"), ("ARPEGE", "meteofrance_arpege_europe"),
    ("GFS", "gfs_seamless"), ("ECMWF AIFS", "ecmwf_aifs025_single"), ("AIFS ENS", "ecmwf_aifs025_ensemble_mean"),
    ("AIFS Europe ENS", "ecmwf_aifs_europe_ensemble_mean"), ("WeatherNext 2", "google_weathernext2_ensemble_mean"),
]


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def nbsp(s):
    s = re.sub(r"(\d) (°C|%|mm|cm|m\b|km/h|hPa|W/m²)", lambda m: m.group(1) + NBSP + m.group(2), s)
    return re.sub(r"–(?=\d)", "–\u2060", s)       # negativna števila se ne lomijo za pomišljajem


def temp(x, d=1):
    return f"{num(x, d)}{NBSP}°C".replace("-", "–")


_NUMW = ["nič", "ena", "dva", "tri", "štiri", "pet", "šest", "sedem", "osem", "devet", "deset", "enajst", "dvanajst"]


def numw(n):
    """Števila do 12 z besedo (v imenovalniku, za rabo pred rodilnikom množine), večja s števko."""
    return _NUMW[n] if 0 <= n <= 12 else str(n)


def tint(x):
    """Cela temperatura (napoved ARSO) z ločilom po pravopisu."""
    return f"{x:.0f}".replace("-", "–")


def magnus_rh(t, td):
    """Relativna vlažnost (%) pri temperaturi t in rosišču td (Magnus)."""
    import math
    es = lambda x: math.exp(17.62 * x / (243.12 + x))
    return 100 * es(td) / es(t)


def sgn(x, d=1):
    return f"{x:+.{d}f}".replace(".", ",").replace("-", "–")


def photo(n, w, h, alt, cap):
    return f'<figure class="jz-ph"><img src="{IMG}/foto-{n}.jpg" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async"><figcaption>{cap}</figcaption></figure>'


def hm(dt):
    return f"{dt.hour}.{dt.minute:02d}"


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


# ───────────────────────── posnetek ─────────────────────────

def _csv_rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fetch():
    hourly = []
    for o in get("/hourly")["observations"]:
        t = o["obsTimeLocal"]
        if t[14:16] != "59" or t < FIRST_HOUR.strftime("%Y-%m-%d %H"):   # samo polni urni zapisi (zadnji, nepopolni, odpade)
            continue
        m = o["metric"]
        hourly.append({"h": t[:13].replace(" ", "T"), "tavg": m["tempAvg"], "thi": m["tempHigh"], "tlo": m["tempLow"],
                       "dew": m["dewptAvg"], "rh": o["humidityAvg"], "w": m["windspeedAvg"], "g": m["windgustHigh"],
                       "dir": o["winddirAvg"], "p": m["pressureMax"], "sol": o["solarRadiationHigh"]})
    cur = get("/")["observations"][0]
    m = cur["metric"]
    now = {"t_local": cur["obsTimeLocal"], "temp": m["temp"], "dew": m["dewpt"], "wind": m["windSpeed"], "gust": m["windGust"],
           "dir": cur["winddir"], "rh": cur["humidity"], "pressure": m["pressure"]}
    warn = get("/arso-warning")
    alerts = [x for x in warn.get("alerts", []) if x.get("type") == "WarningWind"]
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    arso_warning = {"issued": warn.get("issued"), "alerts": alerts} if alerts else old.get("arso_warning")   # opozorilo po izteku izgine iz vira

    fc = {}
    for r in _csv_rows(ARCHIVE):
        if r["valid_at"] == "2026-12-13" and r["lead_days"] == "1":
            assert r["issued_at"] == "2026-12-12", r
            fc[r["model"]] = {"tmax": float(r["tmax_c"]), "tmin": float(r["tmin_c"])}
    for r in _csv_rows(FORWARD):
        if r["model"] in ("arso", "yr") and r["valid_at"] == "2026-12-13" and r["lead_days"] == "1" and r["issued_at"] == "2026-12-12":
            fc[r["model"]] = {"tmax": float(r["tmax_c"]), "tmin": float(r["tmin_c"])}
    sha = subprocess.check_output(["git", "log", "--until=2026-12-12T23:59:59Z", "-1", "--format=%H", "--", "napoved-modela.json"], cwd=ROOT, text=True).strip()
    mj = json.loads(subprocess.check_output(["git", "show", f"{sha}:napoved-modela.json"], cwd=ROOT, text=True))
    assert mj["generated_at"].startswith("2026-12-12"), mj["generated_at"]
    md = next(d for d in mj["days"] if d["date"] == "2026-12-13")
    fc["mtr"] = {"tmax": md["tmax"], "tmin": md["tmin"], "wind": md["wind"], "gust": md["gust"], "generated_at": mj["generated_at"]}

    ver = json.load(open(VERIF, encoding="utf-8"))["2026-12-12"]
    ver_out = {"actual": ver["actual"], "fc": {k: {"tmax": ver[k]["tmax"], "tmin": ver[k]["tmin"]} for k in ("arso", "open_meteo", "aifs", "wn2", "meteorec")}}
    cur_mtr = json.load(open(MODEL, encoding="utf-8"))
    d14 = next(d for d in cur_mtr["days"] if d["date"] == "2026-12-14")
    outlook = {"mtr_14": {k: d14[k] for k in ("tmax", "tmin", "pop", "p_frost")}, "mtr_generated_at": cur_mtr["generated_at"], "arso": {}}
    for r in _csv_rows(FORWARD):
        if r["model"] == "arso" and r["issued_at"] == "2026-12-13":
            outlook["arso"][r["valid_at"]] = {"tmax": float(r["tmax_c"]), "tmin": float(r["tmin_c"]), "precip": float(r["precip_mm"])}
    out = {"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "hourly": hourly, "now": now, "arso_warning": arso_warning, "forecast_13": fc, "verif_12": ver_out, "outlook": outlook}
    json.dump(out, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("✓ posnetek:", os.path.relpath(DATA, ROOT), f"({len(hourly)} urnih zapisov, zadnji {hourly[-1]['h']})")


# ───────────────────────── podatki ─────────────────────────

class Snap:
    def __init__(self):
        self.S = S = json.load(open(DATA, encoding="utf-8"))
        self.fetched = datetime.datetime.fromisoformat(S["fetched_at"])
        assert self.fetched.astimezone(datetime.timezone(datetime.timedelta(hours=1))).date() == TODAY, f"posnetek je z dne {self.fetched}; poženi z --fetch"
        self.H = {datetime.datetime.fromisoformat(r["h"] + ":00"): dict(r, rh=int(round(r["rh"]))) for r in S["hourly"]}   # vlažnost v celih odstotkih
        self.now = S["now"]
        self.t_now = datetime.datetime.strptime(self.now["t_local"], "%Y-%m-%d %H:%M:%S")
        assert self.t_now.date() == TODAY and self.t_now.hour >= 18, self.t_now     # članek je večerni posnetek


def hist_ok():
    H = json.load(open(HISTORY))
    return {k: v for k, v in H.items() if v.get("src") != "era5"}


def hour_series(S):
    """Urna povprečna temperatura: CSV do vključno 12. 12. + posnetek za 13. 12. (isti vir, isto pravilo: ura XX = zapis XX.00-XX.59)."""
    T = {}
    for r in _csv_rows(HOURLY_CSV):
        try:
            t = datetime.datetime.fromisoformat(r["valid_at_local"])
            if t.date() >= TODAY:
                continue
            T[t] = {"temp": float(r["temp_c"]), "wind": float(r["wind_kmh"]), "sol": float(r["solar_wm2"]), "gust": float(r["gust_kmh"])}
        except (ValueError, KeyError):
            continue
    for t, r in S.H.items():
        if t.date() == TODAY:
            T[t] = {"temp": r["tavg"], "wind": r["w"], "sol": r["sol"], "gust": r["g"]}
    return T


def rises(T):
    ks = sorted(T)
    return sorted(((T[b]["temp"] - T[a]["temp"], b) for a, b in zip(ks, ks[1:]) if b - a == datetime.timedelta(hours=1)), reverse=True)


# ───────────────────────── grafa ─────────────────────────

def fig_timeline(S, hours, aria):
    """Zgoraj: urna povprečna temperatura (črta) in razpon najnižja-najvišja v uri 12.-13. 12. (palica); spodaj: veter (povprečje) in sunki."""
    W, Hh = 460, 356
    x0, x1 = 40, 452
    t0 = FIRST_HOUR
    span = (hours[-1][0] - t0).total_seconds() / 3600 + 1
    X = lambda t: x0 + (x1 - x0) * (((t - t0).total_seconds() / 3600) + 0.5) / span
    yt0, yt1 = 40, 200
    tlo, thi = -8.0, 12.0
    YT = lambda v: yt0 + (thi - v) / (thi - tlo) * (yt1 - yt0)
    yw0, yw1 = 258, 332
    wmax = 55.0
    YW = lambda v: yw1 - min(v, wmax) / wmax * (yw1 - yw0)
    bw = (x1 - x0) / span * 0.72
    o = [f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="{aria}" font-family="Inter,sans-serif" xmlns="http://www.w3.org/2000/svg">']
    o.append(f'<text x="{x0}" y="14" font-size="14" class="jz-m">temperatura (°C): urno povprečje</text>')
    for v in (-5, 0, 5, 10):
        y = YT(v)
        o.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" class="jz-g" stroke-width="1"{" stroke-dasharray=\"4 3\"" if v == 0 else ""}/>')
        o.append(f'<text x="{x0 - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="13" class="jz-m">{str(v).replace("-", "–")}</text>')
    # dnevne meje in oznake
    d = datetime.datetime(2026, 12, 12)
    names = {datetime.date(2026, 12, 11): "pet 11. 12.", datetime.date(2026, 12, 12): "sob 12. 12.", datetime.date(2026, 12, 13): "ned 13. 12."}
    o.append(f'<text x="{x0 + 2}" y="{yt0 - 8}" font-size="13" class="jz-m">{names[datetime.date(2026, 12, 11)]}</text>')
    for day in (datetime.datetime(2026, 12, 12), datetime.datetime(2026, 12, 13)):
        xm = X(day) - (x1 - x0) / span * 0.5
        o.append(f'<line x1="{xm:.1f}" y1="{yt0 - 14}" x2="{xm:.1f}" y2="{yw1}" class="jz-g" stroke-width="1"/>')
        o.append(f'<text x="{xm + 4:.1f}" y="{yt0 - 8}" font-size="13" class="jz-m">{names[day.date()]}</text>')
    # črta povprečja
    pts = " ".join(f"{X(t):.1f},{YT(r['tavg']):.1f}" for t, r in hours)
    o.append(f'<polyline points="{pts}" fill="none" stroke="{C_TEMP}" stroke-width="2" stroke-linejoin="round"/>')
    # razpon v uri preskoka
    jt = datetime.datetime(2026, 12, 13, 12)
    r = S.H[jt]
    o.append(f'<line x1="{X(jt):.1f}" y1="{YT(r["thi"]):.1f}" x2="{X(jt):.1f}" y2="{YT(r["tlo"]):.1f}" stroke="{C_TEMP}" stroke-width="5" stroke-linecap="round" stroke-opacity=".55"/>')
    lab = f'{num(r["tlo"]).replace("-", "–")} → {num(r["thi"])} °C'
    o.append(f'<text x="{X(jt) - 8:.1f}" y="{YT(r["thi"]) - 6:.1f}" text-anchor="end" font-size="13" class="jz-k">{lab}</text>')
    # veter
    o.append(f'<text x="{x0}" y="{yw0 - 14}" font-size="14" class="jz-m">veter (km/h): povprečje v uri in najmočnejši sunek</text>')
    o.append(f'<line x1="{x0}" y1="{yw1}" x2="{x1}" y2="{yw1}" class="jz-g" stroke-width="1"/>')
    for v in (0, 25, 50):
        y = YW(v)
        if v:
            o.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" class="jz-g" stroke-width="1"/>')
        o.append(f'<text x="{x0 - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="13" class="jz-m">{v}</text>')
    for t, r in hours:
        o.append(f'<rect x="{X(t) - bw / 2:.1f}" y="{YW(r["g"]):.1f}" width="{bw:.1f}" height="{yw1 - YW(r["g"]):.1f}" fill="{C_WIND}" fill-opacity=".38"/>')
        o.append(f'<rect x="{X(t) - bw / 2:.1f}" y="{YW(r["w"]):.1f}" width="{bw:.1f}" height="{yw1 - YW(r["w"]):.1f}" fill="{C_WIND}"/>')
    for day in (11, 12, 13):
        for hh in (0, 6, 12, 18):
            t = datetime.datetime(2026, 12, day, hh)
            if hours[0][0] <= t <= hours[-1][0]:
                o.append(f'<text x="{X(t) - (x1 - x0) / span * 0.5:.1f}" y="{yw1 + 15}" text-anchor="middle" font-size="12" class="jz-m">{hh}</text>')
    gmax = max(hours, key=lambda h: h[1]["g"])
    o.append(f'<text x="{X(gmax[0]) - 6:.1f}" y="{YW(gmax[1]["g"]) - 4:.1f}" text-anchor="end" font-size="13" class="jz-k">sunek {num(gmax[1]["g"])} km/h</text>')
    o.append("</svg>")
    return "".join(o)


def fig_errors(rows):
    """Napaka napovedi (napoved minus meritev) za najvišjo in najnižjo temperaturo 13. 12.; ničla = izmerjeno."""
    W = 460
    lx, x0, x1 = 4, 128, 448
    lo, hi = -5.0, 8.0
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    top, rh = 46, 24
    ybot = top + rh * len(rows) + 6
    H = ybot + 30
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{{ARIA}}" font-family="Inter,sans-serif" xmlns="http://www.w3.org/2000/svg">']
    o.append(f'<text x="{X(0) - 6:.1f}" y="18" text-anchor="end" font-size="13" class="jz-m">prenizka napoved</text>')
    o.append(f'<text x="{X(0) + 6:.1f}" y="18" font-size="13" class="jz-m">pretopla napoved</text>')
    for v in (-4, 0, 4, 8):
        x = X(v)
        o.append(f'<line x1="{x:.1f}" y1="{top - 10}" x2="{x:.1f}" y2="{ybot}" class="jz-g" stroke-width="{1.6 if v == 0 else 1}"{"" if v == 0 else " stroke-dasharray=\"3 3\""}/>')
        lab = "0" if v == 0 else sgn(v, 0)
        o.append(f'<text x="{x:.1f}" y="{ybot + 16}" text-anchor="middle" font-size="13" class="jz-m">{lab}</text>')
    o.append(f'<text x="{X(0):.1f}" y="{ybot + 30}" text-anchor="middle" font-size="13" class="jz-m">napoved minus meritev (°C); 0 = izmerjeno</text>')
    for k, (name, tmax_e, tmin_e) in enumerate(rows):
        y = top + rh * k + rh / 2
        o.append(f'<text x="{lx}" y="{y + 4:.1f}" font-size="13" class="jz-k">{name}</text>')
        for v, c, right in ((tmax_e, C_TMAX, False), (tmin_e, C_TMIN, True)):
            o.append(f'<circle cx="{X(v):.1f}" cy="{y:.1f}" r="5.5" fill="{c}"/>')
            tx, anc = (X(v) + 9, "start") if right else (X(v) - 9, "end")
            o.append(f'<text x="{tx:.1f}" y="{y + 4:.1f}" text-anchor="{anc}" font-size="12" class="jz-m">{sgn(v)}</text>')
    o.append("</svg>")
    return "".join(o)


# ───────────────────────── članek ─────────────────────────

def build_article(S):
    H, now, SS = S.H, S.now, S.S
    d13 = {t: r for t, r in H.items() if t.date() == TODAY}
    d12 = {t: r for t, r in H.items() if t.date() == datetime.date(2026, 12, 12)}
    d11 = {t: r for t, r in H.items() if t.date() == datetime.date(2026, 12, 11)}
    t_now = hm(S.t_now)
    last_full = max(d13)
    assert last_full.hour >= 17, last_full
    at = lambda day, h: H[datetime.datetime(2026, 12, day, h)]

    # ── dnevni skrajnosti do posnetka ──
    tmin = min(r["tlo"] for r in d13.values())
    tmax = max(r["thi"] for r in d13.values())
    assert (tmin, tmax) == (OBS_TMIN, OBS_TMAX), (tmin, tmax)
    h_tmin = min(d13, key=lambda t: d13[t]["tlo"]).hour
    assert h_tmin == 3, h_tmin
    now_t = now["temp"]
    assert tmin <= now_t <= tmax

    # ── mirna noč do 12. ure ──
    nightH = [r for t, r in d13.items() if t.hour <= 11]
    night_w, night_g = max(r["w"] for r in nightH), max(r["g"] for r in nightH)
    night_rh_lo, night_rh_hi = min(r["rh"] for r in nightH), max(r["rh"] for r in nightH)
    assert night_w <= 2.3 and night_g <= 9.4 and night_rh_lo >= 92 and night_rh_hi == 97, (night_w, night_g, night_rh_lo, night_rh_hi)
    dew_night = min(r["dew"] for r in nightH)
    assert dew_night == -6.5, dew_night

    # ── preskok ──
    b12, b13, b14 = at(13, 12), at(13, 13), at(13, 14)
    lo12, hi12 = b12["tlo"], b12["thi"]
    jump = round(hi12 - lo12, 1)
    assert (lo12, hi12, jump) == (-1.2, 6.3, 7.5), (lo12, hi12, jump)
    a11, a12, a13 = at(13, 11)["tavg"], b12["tavg"], b13["tavg"]
    assert (a11, a12, a13) == (-1.6, 0.5, 6.5), (a11, a12, a13)
    assert b12["dir"] == 210 and b13["dir"] == 221 and b14["dir"] == 212
    dirs = [at(13, h)["dir"] for h in range(12, 17)]
    assert (min(dirs), max(dirs)) == (210, 225), dirs
    assert b12["w"] == 5.3 and b12["g"] == 36.7 and b13["w"] == 13.4 and b14["w"] == 13.4
    g_hour = max(range(12, 18), key=lambda h: at(13, h)["g"])
    gmax = at(13, g_hour)["g"]
    assert (g_hour, gmax) == (14, 51.5), (g_hour, gmax)
    dew_pm = max(at(13, h)["dew"] for h in range(12, 18))
    rh_pm = min(at(13, h)["rh"] for h in range(13, 18))
    assert dew_pm == 1.1 and rh_pm == 66, (dew_pm, rh_pm)
    sol12_13, sol13_13 = b12["sol"], b13["sol"]
    sol12_12, sol13_12 = at(12, 12)["sol"], at(12, 13)["sol"]
    assert round(sol12_13) == 94 and round(sol13_13) == 102 and round(sol13_12) == 148 and round(sol12_12) == 175

    # ── tlak ──
    p_mid, p_now = at(13, 0)["p"], now["pressure"]
    dp = round(p_mid - p_now, 1)
    assert 5.0 <= dp <= 6.5, dp

    # ── včeraj in petek ──
    ys = sorted(d12)
    y_rise = max(d12[b]["tavg"] - d12[a]["tavg"] for a, b in zip(ys, ys[1:]) if b - a == datetime.timedelta(hours=1))
    assert round(y_rise, 1) == 2.9, y_rise
    y_wmax = max(r["w"] for r in d12.values())
    assert y_wmax == 3.2, y_wmax
    y17, t17 = at(12, 17)["tavg"], at(13, 17)["tavg"]
    assert (y17, t17) == (-0.9, 6.0), (y17, t17)
    f19 = at(11, 18)      # zapis 18.00-18.59
    f_gmax = max(r["g"] for r in d11.values() if r["g"])
    assert f19["tavg"] == 7.5 and f19["dir"] <= 15 and f_gmax == 43.9 and at(11, 20)["rh"] == 38, (f19, f_gmax)
    f_midnight = at(11, 23)["tavg"]
    assert f_midnight == 0.8 and at(11, 16)["tavg"] == 4.2

    # ── zgodovina: urni dvigi ──
    T = hour_series(S)
    R = rises(T)
    n_pairs = len(R)
    best, best_t = R[0]
    assert best_t == datetime.datetime(2026, 12, 13, 13) and round(best, 1) == 6.0, (best, best_t)
    others = [(d, t) for d, t in R[1:] if d >= 5.0]
    assert len(others) == 12, len(others)
    assert all(t.month in (8, 9, 10) and t.hour in (9, 10) and T[t]["wind"] <= 5.0 and T[t]["sol"] >= 120 for _, t in others), others
    assert round(R[1][0], 1) == 5.9
    nd = [(d, t) for d, t in R if t.month in (11, 12) and t != best_t][0]
    assert round(nd[0], 1) == 4.3 and nd[1] == datetime.datetime(2026, 12, 10, 19), nd
    first_h = min(T)
    assert first_h == datetime.datetime(2026, 7, 13, 0)

    # ── zgodovina: veter in sunki (history.json, brez ERA5) ──
    HI = hist_ok()
    dec = [v["windspeedAvg"] for k, v in HI.items() if k[5:7] == "12" and v.get("windspeedAvg") is not None and k < "2026-12-10"]
    dec_w = sum(dec) / len(dec)
    assert 1.5 <= dec_w <= 1.7, dec_w
    gusts = {k: v["windgustHigh"] for k, v in HI.items() if v.get("windgustHigh") is not None}
    n_g = len(gusts)
    n_ge = sum(1 for x in gusts.values() if x >= gmax)
    assert (n_g, n_ge) == (2089, 20) and min(gusts) == "2021-03-17", (n_g, n_ge, min(gusts))
    assert HI["2026-12-11"]["windgustHigh"] == 40.4

    # ── povprečni veter dneva do posnetka ──
    w_day = sum(r["w"] for r in d13.values()) / len(d13)
    assert 3.5 <= w_day <= 4.0, w_day

    # ── napovedi za 13. 12. ──
    FC = SS["forecast_13"]
    rows = []
    for label, key in FC_SOURCES:
        f = FC[key]
        rows.append((label, key, round(f["tmax"] - tmax, 1), round(f["tmin"] - tmin, 1), f["tmax"], f["tmin"]))
    assert FC["best_match"]["tmax"] == FC["icon_seamless"]["tmax"] and FC["best_match"]["tmin"] == FC["icon_seamless"]["tmin"]   # Open-Meteo in ICON dasta isto številko
    n_src = len(rows)
    near = [r for r in rows if abs(r[2]) <= 1.0]
    low = [r for r in rows if r[2] <= -2.5]
    mid = [r for r in rows if r not in near and r not in low]
    assert (n_src, len(near), len(low), len(mid)) == (11, 5, 5, 1), (n_src, len(near), len(low), len(mid))
    assert [r[0] for r in mid] == ["GFS"] and abs(mid[0][2] + 1.8) < 1e-9
    near_lo, near_hi = min(r[4] for r in near), max(r[4] for r in near)
    low_lo, low_hi = min(abs(r[2]) for r in low), max(abs(r[2]) for r in low)
    assert (near_lo, near_hi) == (6.0, 6.5) and (low_lo, low_hi) == (2.8, 3.7), (near_lo, near_hi, low_lo, low_hi)
    assert all(r[3] > 0 for r in rows)
    err_lo, err_hi = min(r[3] for r in rows), max(r[3] for r in rows)
    assert (err_lo, err_hi) == (3.0, 6.7), (err_lo, err_hi)
    mtr = FC["mtr"]
    assert (mtr["tmax"], mtr["tmin"], mtr["wind"], mtr["gust"]) == (6.5, -3.6, 1.7, 22.1)
    assert mtr["generated_at"].startswith("2026-12-12T16")

    V = SS["verif_12"]
    assert V["actual"]["tmax"] == 10.3 and V["actual"]["tmin"] == -5.6
    e_hi = [round(f["tmax"] - V["actual"]["tmax"], 1) for f in V["fc"].values()]
    e_lo = [round(f["tmin"] - V["actual"]["tmin"], 1) for f in V["fc"].values()]
    assert len(e_hi) == 5 and all(e < 0 for e in e_hi) and all(e > 0 for e in e_lo), (e_hi, e_lo)     # vseh pet virov: vrh prenizek, noč pretopla
    v_hi = [abs(e) for e in e_hi]
    v_lo = e_lo
    assert (min(v_hi), max(v_hi)) == (2.9, 7.3) and (min(v_lo), max(v_lo)) == (0.6, 4.4), (v_hi, v_lo)

    # ── opozorilo ARSO ──
    AW = SS["arso_warning"]
    assert AW and AW["alerts"] and AW["alerts"][0]["level"] == "yellow" and AW["alerts"][0]["type"] == "WarningWind", AW
    al = AW["alerts"][0]
    iss = datetime.datetime.fromisoformat(AW["issued"]) + datetime.timedelta(hours=1)
    assert iss.date() == TODAY and (iss.hour, iss.minute) == (9, 27), iss
    vs = datetime.datetime.fromisoformat(al["validStart"]) + datetime.timedelta(hours=1)
    ve = datetime.datetime.fromisoformat(al["validEnd"]) + datetime.timedelta(hours=1)
    assert (vs.hour, vs.minute, ve.hour, ve.minute) == (17, 0, 19, 59), (vs, ve)

    # ── trenutno stanje ──
    assert 5.0 <= now_t <= 7.0 and now["gust"] >= now["wind"] and 0 <= now["dir"] <= 360, now

    # ── napoved naprej ──
    OL = SS["outlook"]
    a14 = OL["arso"]["2026-12-14"]
    m14 = OL["mtr_14"]
    assert (a14["tmax"], a14["tmin"]) == (5, -4) and (m14["tmax"], m14["tmin"]) == (7.1, -2.5) and m14["p_frost"] >= 0.9, (a14, m14)
    rain = [OL["arso"][d]["precip"] for d in ("2026-12-18", "2026-12-19", "2026-12-20")]
    assert rain == [12.0, 17.1, 16.7], rain

    # ── grafi ──
    hours = sorted((t, r) for t, r in H.items() if t <= last_full)
    aria1 = (f"Urna povprečna temperatura, veter in sunki na Rečici od petka 11. decembra do nedelje 13. decembra 2026. V soboto ponoči temperatura pade na {num(at(12, 23)['tavg']).replace('-', '–')} °C, "
             f"nedeljo začne pri {num(at(13, 0)['tavg']).replace('-', '–')} °C in jo konča pri {num(t17)} °C. Med 12. in 13. uro v nedeljo se temperatura dvigne z {num(lo12).replace('-', '–')} na {num(hi12)} °C, "
             f"veter v povprečju doseže {num(b13['w'])} km/h, najmočnejši sunek je {num(gmax)} km/h.")
    fig1 = fig("Temperatura in veter na Rečici, 11.–13. december",
               fig_timeline(S, hours, aria1),
               "Meritve postaje IREICA1. Urni zapis z oznako XX.00 predstavlja obdobje od XX.00 do XX.59. Navpična črta prikazuje razpon temperature (od najnižje do najvišje vrednosti) v zapisu od 12.00 do 12.59 v nedeljo. "
               "Zadnji prikazani zapis zajema obdobje od 17.00 do 17.59.")
    leg1 = legend([("Urno povprečje temperature", C_TEMP, ""), ("Povprečni veter v uri", C_WIND, ""), ("Najmočnejši sunek v uri", C_WIND, "op")])
    err_rows = [(r[0], r[2], r[3]) for r in rows]
    aria2 = (f"Napaka enajstih napovedi za 13. december, izdanih 12. decembra, glede na meritev. Najvišja temperatura: pet napovedi je od meritve oddaljenih do 1 °C, pet je prenizkih za {num(low_lo)} do {num(low_hi)} °C, "
             f"ena za {num(abs(mid[0][2]))} °C. Najnižja temperatura: vseh enajst napovedi je pretoplih, za {num(err_lo)} do {num(err_hi)} °C.")
    fig2 = fig("Napake napovedi za 13. december (izdane 12. decembra)",
               fig_errors(err_rows).replace("{ARIA}", aria2),
               f"Napaka je izračunana kot napoved minus meritev. Izmerjeni vrednosti do {t_now}: najvišja {temp(tmax)}, najnižja {temp(tmin)}. Napoved ARSO velja za Ljubno ob Savinji, preostale napovedi pa za koordinate postaje. "
               "Open-Meteo (best match) in ICON sta podala enako napoved, zato sta prikazana v eni vrstici.")
    leg2 = legend([("Najvišja temperatura", C_TMAX, ""), ("Najnižja temperatura", C_TMIN, "")])

    # ── dodatni izračuni za besedilo ──
    n48 = sum(1 for x in gusts.values() if x >= 48.0)
    assert n48 == 40, n48
    dew11, dew13 = at(13, 11)["dew"], b13["dew"]
    assert (dew11, dew13) == (-2.8, 0.8), (dew11, dew13)
    rh_if_sun = magnus_rh(a13, dew11)       # relativna vlažnost ob 6,5 °C, če bi se rosišče ne spremenilo
    assert 48 <= rh_if_sun <= 55 and b13["rh"] == 67, (rh_if_sun, b13["rh"])
    y13 = at(12, 13)["tavg"]
    pm = [at(13, h)["tavg"] for h in range(13, 18)]
    assert (min(pm), max(pm)) == (6.0, 6.6) and y13 == 9.2, pm
    gust_nd = T[nd[1]]["gust"]
    assert round(gust_nd) == 20, gust_nd
    assert {r[0] for r in near} == {"MTR (Meteorec)", "Yr (MET Norway)", "Open-Meteo = ICON", "ECMWF IFS", "ARPEGE"}, near
    assert {r[0] for r in low} == {"ARSO (Ljubno)", "ECMWF AIFS", "AIFS ENS", "AIFS Europe ENS", "WeatherNext 2"}, low
    calm_now = now["wind"] < 8 and now["gust"] < 15
    ratio_w = round(a13 - a12, 1)

    # ── besedilo: lektorirana različica (Filip, 13. 12. 2026); številke ostajajo izračunane ──
    lead = (f"Na Rečici je bilo v nedeljo v urnem zapisu od 12.00 do 13.00 najprej {temp(lo12)}, nato pa {temp(hi12)}. Razlika med najnižjo in najvišjo vrednostjo je torej znašala {num(jump)} °C. "
            f"Ob tem je zapihal južni do jugozahodni veter s sunki do {num(gmax)} km/h. To je precejšen preobrat v dolini, kjer povprečna dnevna hitrost vetra decembra znaša le {num(dec_w)} km/h. "
            f"Najvišjo temperaturo dneva je z odstopanjem največ 1 °C napovedalo {numw(len(near))} od {numw(n_src)}ih virov, jutranjega minimuma {temp(tmin)} pa ni zadel nobeden.")

    p1 = [
        "<strong>Kratek odgovor:</strong> Po meritvah je v dolino zapihal toplejši zrak z juga in izpodrinil mrzlega, ki se je tam nabral čez noč. "
        "Sonce samo takšnega skoka verjetno ne bi moglo povzročiti: sončno sevanje je bilo opoldne šibkejše kot dan prej, dvig urnega povprečja temperature pa več kot dvakrat večji.",
        "<h3>Razlaga v 40 sekundah</h3>Za vse, ki vremena ne spremljate podrobno: kratka animacija pojasni, zakaj se je dolina tako hitro ogrela. Brez zvoka. Predvajanje lahko ustavite ali premikate z drsnikom.",
        ja.inline_html(ja.build_data(S.S)),
        f"Do 12. ure je bilo v dolini mirno. Povprečna hitrost vetra v posamezni uri ni presegla {num(night_w)} km/h, relativna vlažnost pa je bila med {night_rh_lo} in {night_rh_hi} %. "
        f"Najnižjo temperaturo, {temp(tmin)}, je postaja izmerila ob {h_tmin}. uri zjutraj. Nato so se v eni uri spremenili veter, temperatura in vlažnost.",
        tiles([
            (num(jump), "°C", f"razlika med najnižjo ({temp(lo12)}) in najvišjo ({temp(hi12)}) temperaturo v urnem zapisu od 12.00 do 13.00.", True),
            (num(gmax), "km/h", f"najmočnejši sunek vetra do {t_now}, zabeležen v urnem zapisu od {g_hour}.00 do {g_hour}.59 (urni povzetek postaje).", False),
            (num(b13["w"]), "km/h", f"povprečna hitrost vetra v urnih zapisih ob 13.00 in 14.00. Povprečje dnevnih povprečnih hitrosti vetra decembra znaša {num(dec_w)} km/h.", False),
            (num(tmin).replace("-", "–"), "°C", f"najnižja temperatura do {t_now}, izmerjena ob {h_tmin}. uri zjutraj.", False),
            (num(dp), "hPa", f"padec zračnega tlaka od polnoči ({num(p_mid)} hPa) do {t_now} ({num(p_now)} hPa).", False),
        ]),
    ]

    p2 = [
        leg1 + fig1,
        f"V urnem zapisu od 12.00 do 12.59 se je veter obrnil na {b12['dir']}° (jugojugozahod). Povprečna hitrost je poskočila na {num(b12['w'])} km/h, sunki pa na {num(b12['g'])} km/h. "
        f"Povprečna temperatura v naslednji uri, od 13.00 do 13.59, je bila za {num(ratio_w)} °C višja od povprečja predhodne ure: {temp(a13)} v primerjavi z {temp(a12)}. "
        f"Veter je nato do 16. ure ostal med {min(dirs)}° in {max(dirs)}°, popoldne pa je oslabel. V zapisu od 17.00 do 17.59 je bila njegova povprečna hitrost {num(at(13, 17)['w'])} km/h.",
        f"Zvečer je zanimiva primerjava z včerajšnjim dnem. Včeraj je temperatura popoldne hitro padla: z {temp(y13)} v zapisu ob 13.00 na {temp(y17)} v zapisu ob 17.00. "
        f"Danes je med 13. in 18. uro ostala med {num(min(pm))} in {temp(max(pm))}.",
        f"To ni bil prvi vetrovni preobrat v tem tednu. V petek zvečer je pihal suh severni veter s sunki do {num(f_gmax)} km/h, relativna vlažnost pa je padla na {at(11, 20)['rh']} %. "
        f"Temperatura je v urnem zapisu od 18.00 do 18.59 dosegla {temp(f19['tavg'])}, a se je do polnoči spustila na {temp(f_midnight)}. "
        f"V soboto povprečna urna hitrost vetra ni presegla {num(y_wmax)} km/h, zato se je mrzel zrak ponoči v dolini znova nabral.",
    ]

    p3 = [
        f"Za primerjavo imam na voljo urna povprečja temperature od 13. julija: skupaj {n_pairs} parov zaporednih ur. Današnji dvig za {num(best)} °C med urama 12.00–12.59 in 13.00–13.59 je največji v tem obdobju. "
        f"Naslednji največji je znašal {num(R[1][0])} °C in se je zgodil 7. oktobra. Še {numw(len(others))} dvigov je bilo vsaj 5 °C.",
        f"Teh {numw(len(others))} dvigov se je zgodilo avgusta, septembra in oktobra, zjutraj med 9. in 11. uro, ko sonce po hladni noči začne segrevati ozračje. "
        "Veter je takrat pihal s hitrostjo do 5 km/h, sončno sevanje pa je bilo v arhivu urnih zapisov vedno nad 120 W/m².",
        f"Današnji dvig je med njimi edini, ki se je zgodil ob vetru s povprečno hitrostjo nad 5 km/h ({num(b13['w'])} km/h) in ob tako šibkem sončnem sevanju. "
        f"V urnih zapisih ob 12.00 in 13.00 je največje izmerjeno sevanje znašalo {num(sol12_13, 0)} oziroma {num(sol13_13, 0)} W/m². Včeraj je bilo ob istih urah precej močnejše: {num(sol12_12, 0)} in {num(sol13_12, 0)} W/m². "
        f"Največji urni dvig temperature je bil včeraj {num(y_rise)} °C.",
        f"Največji primerljiv dvig v novembru in decembru pred današnjim dnem se je zgodil 10. decembra zvečer, v urnem zapisu od 19.00 do 19.59. Znašal je {num(nd[0])} °C, ob sunkih vetra do {num(gust_nd, 0)} km/h.",
    ]

    p4 = [
        "Primerjal sem napovedi za 13. december, izdane 12. decembra (en dan vnaprej). "
        f"V arhivu hranimo napovedi {numw(n_src)}ih virov, med njimi tudi naš napovedni model MTR.",
        f"Najvišjo temperaturo dneva, ki je do {t_now} znašala {temp(tmax)}, je z odstopanjem največ 1 °C napovedalo {numw(len(near))} virov: MTR, Yr, ICON, ECMWF IFS in ARPEGE. Njihove napovedi so bile med {num(near_lo)} in {temp(near_hi)}. "
        f"GFS je bil za {num(abs(mid[0][2]))} °C prenizek, ARSO, AIFS, AIFS ENS, AIFS Europe ENS in WeatherNext 2 pa so temperaturo podcenili za {num(low_lo)}–{num(low_hi)} °C.",
        f"Pri najnižji temperaturi so bile vse napovedi pretople. Najbližja je zgrešila za {num(err_lo)} °C, najbolj oddaljena pa za {num(err_hi)} °C. MTR je napovedal {temp(mtr['tmin'])}, izmerjena vrednost pa je bila {temp(tmin)}.",
        leg2 + fig2,
        f"MTR ni zaznal niti današnje okrepljene vetrovnosti. Za današnji dan je napovedal povprečno hitrost vetra {num(mtr['wind'])} km/h in sunke do {num(mtr['gust'], 0)} km/h. "
        f"Do {t_now} pa je povprečje urnih povprečnih hitrosti znašalo {num(w_day)} km/h, najmočnejši sunek pa {num(gmax)} km/h. "
        "Napovedi vetra drugih modelov nimamo shranjene, zato jih ne morem oceniti. Prav tako nimamo shranjenih urnih napovedi, izdanih dan prej, zato ne vem, ali je kateri od modelov predvidel čas nenadnega temperaturnega skoka. "
        "Primerjava je omejena na dnevne napovedi.",
        f"Podoben zgrešek smo imeli že v soboto. Najvišja temperatura je bila {temp(V['actual']['tmax'])}, napovedi vseh petih virov na semaforju pa so bile za {num(min(v_hi))}–{num(max(v_hi))} °C prenizke. "
        f"Tudi najnižja temperatura, {temp(V['actual']['tmin'])}, je bila v vseh napovedih previsoka, in sicer za {num(min(v_lo))}–{num(max(v_lo))} °C. "
        "Dva dni zapored so torej napovedi podcenile temperaturni razpon, ki se lahko pojavi v dolini. Stalno pristranskost napovednih virov za našo postajo spremljamo na strani " + a("/tocnost-napovedi/", "Točnost napovedi") + ".",
    ]

    p5 = [
        "To je moja razlaga, ne neposredna meritev. Po mirni noči se v dolini nabere plast hladnega zraka, nad njo pa lahko piha toplejši zrak z juga. Dokler je veter nad dolino šibek, spodnja plast ostaja na mestu. "
        "Ko se plasti premešata ali veter spodnjo plast izpodrine, toplejši zrak z juga doseže tudi tla. Temperatura poskoči, veter se okrepi, spremeni pa se tudi vlažnost.",
        f"Meritve takšno razlago podpirajo, vendar je ne dokazujejo. Rosišče se je med urnima zapisoma ob 11.00 in 13.00 dvignilo z {temp(dew11)} na {temp(dew13)}. "
        f"Če bi zrak segrelo samo sonce, bi relativna vlažnost pri temperaturi {temp(a13)} in nespremenjenem rosišču {temp(dew11)} padla na približno {num(rh_if_sun, 0)} % (izračun po Magnusovi formuli). "
        f"Izmerjena je bila {b13['rh']}-odstotna relativna vlažnost, kar kaže, da je dotekal tudi vlažnejši zrak.",
        "Zračni tlak je od polnoči padal. Višinskih meritev za danes, kot sta radiosondaža ali meritev na grebenu, nimam, zato ne morem pokazati, kje se je toplejši zrak nahajal pred opoldnevom.",
        "Podoben pojav smo opisali že novembra v članku »" + a("/blog/juzni-veter-ze-drugi-dan-1118.html", "Južni veter že drugi dan") + "«.",
    ]

    p5b = [
        "Zvečer so se robovi oblakov nad grebeni razčlenili. Po videzu spominjajo na lečaste ali valovne oblake, ki pogosto nastanejo, ko močan veter povzroča valovanje zraka ob prehajanju čez gore. "
        "Vrsto oblakov sem določil na podlagi njihovega videza, ne z meritvami, zato gre za oceno. Rdečo in oranžno barvo oblakom daje nizko sonce, ki osvetljuje njihove spodnje strani.",
        photo(2, 1600, 1200, "Rdeče osvetljen lečast oblak nad gorskim grebenom, v ospredju veje brez listja", "Rdeče osvetljen oblak z razčlenjenim robom nad grebenom."),
        '<div class="jz-pair">'
        + photo(1, 1200, 1600, "Lečast oblak z razčlenjenim robom, osvetljen z zlato svetlobo, nad temnim grebenom", "Oblak z razčlenjenim robom, osvetljen z zahajajočim soncem.")
        + photo(4, 1200, 1600, "Rdeče nebo z dolgimi oblaki nad silhuetami smrek", "Rdeče nebo nad smrekami.")
        + "</div>",
        photo(3, 1600, 1200, "Oranžno in vijoličasto večerno nebo nad drevesi in cesto z ostanki snega", "Večerno nebo nad dolino. Na tleh so še ostanki snega."),
        "Oblaki sami ne povedo, ali veter doseže tudi dno doline. Danes ga je, kot kažejo meritve v razdelku 02. Fotografije: Filip Eremita.",
    ]

    p6 = [
        f"Ob {t_now} je bilo na Rečici {temp(now_t)}. Veter je pihal s hitrostjo {num(now['wind'], 0)} km/h iz smeri {now['dir']}°, sunki pa so dosegali {num(now['gust'])} km/h. "
        "To so trenutne vrednosti, ne povprečja."
        + (" Veter je torej do takrat že oslabel." if calm_now else " Veter torej še ni povsem pojenjal."),
        f"ARSO je za nedeljo, 13. decembra, izdal rumeno opozorilo za veter, ki je veljalo od {hm(vs)} do {hm(ve)}: »{al['desc']}« "
        f"Vir: Agencija Republike Slovenije za okolje, opozorilo izdano {iss.day}. decembra ob {hm(iss)}. "
        "Naš vir opozoril ne navaja območja, za katero opozorilo velja, zato ga ne morem neposredno povezati z razmerami v dolini. Na Rečici so bili najmočnejši sunki izmerjeni med 12. in 17. uro.",
        f"ARSO za Ljubno jutri napoveduje najvišjo dnevno temperaturo {tint(a14['tmax'])} °C in najnižjo nočno {tint(a14['tmin'])} °C. MTR napoveduje {temp(m14['tmax'])} in {temp(m14['tmin'])}, verjetnost zmrzali pa ocenjuje na {round(m14['p_frost'] * 100)} %. "
        "Današnja izkušnja opozarja, da se lahko ob umiritvi vetra in jasnem vremenu ponoči v dolino znova vrne mrzel zrak. Napovedi najnižje temperature so bile zadnji dve noči pretople.",
        f"Za naslednji teden ARSO od 18. decembra napoveduje dež, in sicer {num(rain[0], 0)}, {num(rain[1], 0)} in {num(rain[2], 0)} mm na dan. Vendar je ta napoved še precej oddaljena.",
    ]

    assert round(n_g / n_ge) == 104 and round(n_g / n48) == 52, (n_g / n_ge, n_g / n48)    # »vsak stoti«, »vsak dvainpetdeseti«
    omej = [
        "<ul>"
        f"<li><strong>Dan še ni končan.</strong> Podatki segajo do {t_now}. Najnižja ({temp(tmin)}) in najvišja ({temp(tmax)}) temperatura sta začasni. Končni dnevni povzetek bo znan jutri.</li>"
        f"<li><strong>Urni zapisi niso minutni.</strong> Ne vem, ali je temperaturni skok trajal 20 ali 50 minut. Razlika {num(jump)} °C je razlika med najnižjo in najvišjo vrednostjo v posameznem urnem zapisu, ne izmerjeni dvig v natančno eni uri.</li>"
        "<li><strong>Zgodovina urnih zapisov je kratka.</strong> Urna povprečja so na voljo od 13. julija 2026, zato primerjava ne vključuje drugih zim. Primerjava sončnega sevanja z arhivom je okvirna, saj arhiv urnih zapisov hrani drugačen statistični podatek kot današnji povzetek.</li>"
        f"<li><strong>Sunki so povzeti iz urnih zapisov.</strong> Dnevni povzetek se lahko razlikuje. Za 11. december je urni povzetek kazal sunek {num(f_gmax)} km/h, dnevni zapis pa {num(HI['2026-12-11']['windgustHigh'])} km/h. "
        f"Zato primerjava z zgodovino dnevnih sunkov ni povsem natančna. Sunek vsaj {num(gmax)} km/h je od 17. marca 2021 doseglo {n_ge} od {n_g} dni (približno vsak stoti dan), sunek vsaj 48 km/h pa {n48} dni (približno vsak dvainpetdeseti dan).</li>"
        "<li><strong>Napovedi so dnevne.</strong> Urnih napovedi, izdanih dan prej, nimamo shranjenih. Napovedi vetra imamo samo za MTR. Napoved ARSO velja za Ljubno ob Savinji, ne za Rečico.</li>"
        "<li><strong>Razlaga vzroka ni neposredno izmerjena.</strong> Višinskih meritev za danes nimam; meritve pri tleh pojav le podpirajo.</li>"
        "<li><strong>Fotografije niso meritev.</strong> Vrsto oblakov sem določil na podlagi njihovega videza, ne z meritvami.</li>"
        "<li><strong>Opozorilo ARSO.</strong> Naš vir ne navaja območja opozorila, zato ga ne morem neposredno povezati z razmerami v dolini.</li>"
        "</ul>",
    ]

    p8 = [
        "Veter s sunki okoli 50 km/h premika predmete na prostem, v gozdu pa lahko lomi veje. Pri ukrepanju ob močnem vetru upoštevajte uradna opozorila ARSO. "
        "Opozorila najdete tudi na strani " + a("/nevihte/", "Nevihte") + ", meritve v živo pa na " + a("/vreme-recica-ob-savinji/", "strani za Rečico ob Savinji") + ".",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave na ta članek. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]

    title = "Jug je dolino v eni uri ogrel z –1 na 6 °C"
    assert len(title) <= 60, len(title)
    desc = f"Z {num(lo12).replace('-', '–')} na {num(hi12)} °C v eni uri in sunki do {num(gmax)} km/h: kako je južni veter prepihal dolino in kaj so napovedali vremenski modeli."
    assert len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — odgovor", "heading": "Toplejši zrak z juga je izpodrinil mrzlega", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — ura za uro", "heading": "Do opoldneva mirno in mrzlo, nato je zapihalo", "id": "ura", "paragraphs": p2},
        {"label": "03 — zgodovina", "heading": f"Največji urni dvig od julija: {num(best)} °C", "id": "dvig", "paragraphs": p3},
        {"label": "04 — napovedi", "heading": "Dnevni vrh je zadela skoraj polovica napovedi, nočnega minimuma nobena", "id": "napovedi", "paragraphs": p4},
        {"label": "05 — vzrok", "heading": "Zakaj je jug prišel do dna doline? Moja razlaga", "id": "vzrok", "paragraphs": p5},
        {"label": "06 — nebo", "heading": "Zvečer so oblaki nad grebeni kazali na veter v višjih plasteh ozračja", "id": "nebo", "paragraphs": p5b},
        {"label": "07 — kaj sledi", "heading": "Opozorilo, jutrišnja noč in naslednji teden", "id": "naprej", "paragraphs": p6},
        {"label": "08 — omejitve", "heading": "Česa podatki ne povedo?", "id": "omejitve", "paragraphs": omej},
        {"label": "09 — praktično", "heading": "Kaj lahko naredite?", "id": "prakticno", "paragraphs": p8},
    ]
    lead = nbsp(lead)
    for sec in sections:
        sec["paragraphs"] = [x if ("<svg" in x or "<script" in x or "<figure" in x or "jz-pair" in x or "vs-note" in x) else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["veter", "jug", "otoplitev", "december", "napoved", "dolina"],
        "section_label": "Vremenski dogodek", "og_photo": "jug-ogrel-dolino-1213", "og_accent_hex": "#fb923c",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Meritve postaje IREICA1 (urni povzetki, trenutna meritev in urna povprečja od 13. 7. 2026); napovedi za 13. 12., izdane 12. 12.: Open-Meteo Previous Runs (ICON, ECMWF IFS, GFS, ARPEGE, AIFS, WeatherNext 2, "
                         "CC BY 4.0), MET Norway (Yr), ARSO (Ljubno ob Savinji), model MTR (Meteorec); uradno opozorilo ARSO (vir: Agencija Republike Slovenije za okolje). "
                         f"Fotografije: Filip Eremita. Podatki so bili preneseni {S.fetched.day}. {S.fetched.month}. {S.fetched.year}. Podatki za članek: data/jug-ogrel-dolino-1213.json."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<(script|svg|style|video).*?</\1>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|h4|figcaption|li|p|div|b)[^>]*>", "\n", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace("&shy;", "").replace("&lt;", "<").replace(NBSP, " ").replace("\u2060", "")
        h = re.sub(r"[ \t]+\n", "\n", h)
        return re.sub(r"\n{3,}", "\n\n", h).strip()
    out = [article["title"], "", "META OPIS: " + article["meta_description"], "", "UVOD", clean(article["lead"]), ""]
    for s in article["sections"]:
        out += [f'{s["label"].upper()} -- {s["heading"]}', ""]
        for p in s["paragraphs"]:
            c = clean(p)
            if c:
                out += [c, ""]
    out += ["VIRI", clean(article["sources_note"])]
    return "\n".join(out) + "\n"


def main():
    if "--fetch" in sys.argv:
        fetch()
        return
    dry, wire, force = "--dry-run" in sys.argv, "--wire" in sys.argv, "--force" in sys.argv
    S = Snap()
    article = build_article(S)
    if "--text" in sys.argv:
        open(TEXT_OUT, "w", encoding="utf-8").write(plain_text(article))
        print("✓ besedilo za lekturo:", os.path.relpath(TEXT_OUT, ROOT))
    if dry:
        print(plain_text(article))
        return
    path = os.path.join(ROOT, "blog", f"{SLUG}.html")
    if os.path.exists(path) and not force:
        print(f"blog/{SLUG}.html že obstaja -- brez ponovne objave (--force za prepis).")
        return
    import generate_forecast_test_post as ftp
    today = datetime.date.today()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ftp.TODAY = today.isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, today.year, today.month, now_utc, slug=SLUG, back=("/blog/", "← Vsi članki"),
        og_title="Jug ogrel dolino\nv eni uri", meta_note="vremenski dogodek",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html ({round(len(html) / 1024)} kB)")
    if wire or "--og" in sys.argv:
        try:
            from generate_og_images import make_og
            make_og({"slug": slug, **og_meta})
            print(f"✓ OG slika: og/{slug}.jpg")
        except Exception as e:  # noqa: BLE001
            print(f"⚠ OG slika preskočena: {e}")
    if wire:
        from generate_monthly_post import wire_all
        wire_all(entry, entry["url"])
        print("✓ blog.json, blog/index.html, sitemap.xml, blog/rss.xml, teme in sorodni članki osveženi.")


if __name__ == "__main__":
    main()
