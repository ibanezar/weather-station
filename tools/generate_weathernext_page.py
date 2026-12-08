#!/usr/bin/env python3
"""
tools/generate_weathernext_page.py — /weathernext/ (8. 12. 2026)

»WeatherNext 3 pod drobnogledom«: stran samo s podatki Google DeepMind / Google Research WeatherNext 3 za Rečico ob
Savinji, postavljenimi ob meritve postaje IREICA1. Pokaže 15-dnevni tek ansambla (64 članov) IZPRED 15 DNI s kvantili
in kaj se je potem res zgodilo: temperatura, dnevi, padavine, oblaki in sonce, veter, tlak, razpon proti dejanski napaki,
zemljevid Slovenije za včeraj in preverjanje napovedi za naslednji dan od izida modela.

ZAKAJ PRETEKLO IN NE NAPOVED ZA NAPREJ: Googlovi pogoji (docs/wn3-pogoji.md, 8. 12. 2026) javnega prikaza nespremenjene
napovedi WN3 za danes in naprej ne dovoljujejo (tudi ne kot graf, izrez ali izbor ur); podatki za čas pred več kot 1 uro so
CC BY 4.0. Stran zato prikaže samo ure z lokalnim datumom pred dnem generiranja (`assert_past()` pade, če pride kaj
drugega) in nosi navedbo © Google LLC, povezavo na licenco in opis sprememb (`ATTRIBUTION`).

Viri:
- `data/wn3-page.json` (piše tools/fetch_wn3_page.py v wn3-log.yml; samo pretekle ure),
- `data/hourly-observations.csv` (urne meritve IREICA1, samo zunanja polja) in `history.json` (zunanji `tempHigh`,
  `tempLow`, `precipTotal`; brez ERA5),
- `data/wn3-forward-log.csv` (D+1..D+3 od izida, tools/log_wn3.py) za razdelek »Kako se je odrezal od septembra«.
Drugih modelov stran ne kaže (Filip, 8. 12. 2026: »samo s podatki iz weathernext«); meritev postaje je samo merilo.

Kar stran ne trdi:
- Googlovi podatki so EKSPERIMENTALNI in NISO validirani za rabo v praksi; to je vidno pod herom.
- Kvantili so URNI: dnevni »razpon« (najnižji p10, najvišji p90) ni kvantil dnevnega ekstrema. Delež članov s padavinami
  je razred iz kvantilov (p50/p75/p90 ≥ 0,1 mm → vsaj 50/25/10 %), ne natančna verjetnost.
- Vrsta padavin je ocena iz temperature celice (do 0,5 °C sneg, od 2,5 °C dež), ne izhod modela.
- Celica 0,05° je 46,30 / 14,90 (dno doline, 413 m), ne najbližje vozlišče (pobočje); glej log_wn3.py.
- Urna meritev in napoved se ujemata po žigu ure; meritev je urno povprečje postaje, napoved urna vrednost.

Usage:
  python3 tools/generate_weathernext_page.py [--data data/wn3-page.json] [--today YYYY-MM-DD]
"""
import argparse
import csv
import datetime
import hashlib
import html as _html
import json
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atmos_common as ac  # noqa: E402

ROOT = ac.ROOT
DATA_PATH = os.path.join(ROOT, "data", "wn3-page.json")
LOG_PATH = os.path.join(ROOT, "data", "wn3-forward-log.csv")
HOURLY_OBS_PATH = os.path.join(ROOT, "data", "hourly-observations.csv")
HISTORY_PATH = os.path.join(ROOT, "history.json")
REL = "/weathernext/"
OUT_DIR = os.path.join(ROOT, "weathernext")
TZ = ZoneInfo("Europe/Ljubljana")
LAT, LON = 46.325779, 14.921137
RELEASE_DATE = datetime.date(2026, 9, 3)
PUBLISHED = "2026-12-08"
VERIF_DAYS = 60

# Barve (validate_palette.js, temna podlaga #0b1424: vse prestanejo; vrstni red je preverjen kot sosednji par).
# Meritev je vedno bela (#eef2f8): ni serija modela, ampak merilo.
C_PRECIP, C_TEMP, C_DEW, C_WIND = "#338ced", "#e76624", "#00a888", "#9887ef"
C_PRESS = C_DEW      # tlak: turkizna (rosišča stran ne kaže), ločena od bele meritve
C_SUN = "#d28e05"
C_OBS = "#eef2f8"

TITLE = "WeatherNext 3 pod drobnogledom: AI napoved in Rečica"
DESC = ("Kaj je Googlov AI model WeatherNext 3 pred 15 dnevi napovedal za Rečico ob Savinji in kaj je izmerila postaja: "
        "razpon 64 članov, padavine, oblaki, veter, tlak in natančnost.")
EXPERIMENTAL = ("Googlovi podatki WeatherNext 3 so eksperimentalni in niso validirani za rabo v praksi. "
                "Stran kaže samo pretekle napovedi; za odločitve veljajo uradne napovedi in opozorila ARSO.")
ATTRIBUTION = ("© Google LLC, WeatherNext 3 (Google DeepMind in Google Research), licenca "
               '<a href="https://creativecommons.org/licenses/by/4.0/deed.sl" rel="license">CC BY 4.0</a>. '
               "Spremembe: izbor celice za Rečico (0,05° in 0,1°) in izreza Slovenije, pretvorba enot, dnevni povzetki "
               "(najnižja, najvišja, vsota padavin), razredi deleža članov s padavinami, primerjava z meritvami postaje "
               "IREICA1 in izris. Prikazane so samo pretekle napovedi (veljavne pred dnevom objave).")

DNI = ["pon", "tor", "sre", "čet", "pet", "sob", "ned"]
DNI_DOLGO = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]
DNI_TOZ = ["ponedeljek", "torek", "sredo", "četrtek", "petek", "soboto", "nedeljo"]
COMPASS = ["S", "SSV", "SV", "VSV", "V", "VJV", "JV", "JJV", "J", "JJZ", "JZ", "ZJZ", "Z", "ZSZ", "SZ", "SSZ"]
WET_LABEL = {3: "verjetne", 2: "možne", 1: "malo verjetne", 0: "suho"}


# ── oblikovanje ────────────────────────────────────────────────────────────────────────────────────────────

def esc(s):
    return _html.escape(str(s))


def n1(x, d=1):
    """Število z decimalno vejico in pravim minusom."""
    if x is None:
        return "–"
    s = f"{x:.{d}f}".replace(".", ",")
    if s.startswith("-"):
        s = "−" + s[1:]
    if re.fullmatch("−0(,0+)?", s):
        s = s[1:]
    return s


def deg(x, d=0):
    return f"{n1(x, d)} °C"


def dstr(d):
    return f"{d.day}. {d.month}."


def hstr(dt):
    return f"{dt.hour}.{dt.minute:02d}"


def compass(u, v):
    """Smer, IZ katere piha veter (meteorološka), iz komponent (u proti vzhodu, v proti severu)."""
    if u is None or v is None or (abs(u) < 1e-6 and abs(v) < 1e-6):
        return None
    ang = (math.degrees(math.atan2(-u, -v)) + 360) % 360
    return COMPASS[int((ang + 11.25) // 22.5) % 16]


def kmh(ms):
    return None if ms is None else ms * 3.6


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


# ── model podatkov ─────────────────────────────────────────────────────────────────────────────────────────

def parse_utc(s):
    s = s.rstrip("Z")
    fmt = "%Y-%m-%dT%H:%M:%S" if s.count(":") == 2 else "%Y-%m-%dT%H:%M"
    return datetime.datetime.strptime(s, fmt).replace(tzinfo=datetime.timezone.utc)


def build_hours(d):
    """Urni zapisi: utc, lokalni čas in vrednosti (zaporedne ure od `first_valid`)."""
    first = parse_utc(d["first_valid"])
    hr = d["hourly"]
    out = []
    for i in range(len(hr["t"])):
        u = first + datetime.timedelta(hours=i)
        row = {"i": i, "utc": u, "loc": u.astimezone(TZ)}
        for k, arr in hr.items():
            row[k] = arr[i] if i < len(arr) else None
        out.append(row)
    return out


def build_step3(d):
    init = parse_utc(d["init"])
    first = int(d.get("step3_first_lead", 3))
    s = d.get("step3") or {}
    out = []
    for i in range(len(s.get("ws", []))):
        u = init + datetime.timedelta(hours=first + 3 * i)
        row = {"utc": u, "loc": u.astimezone(TZ)}
        for k, arr in s.items():
            row[k] = arr[i] if i < len(arr) else None
        out.append(row)
    return out


def assert_past(hours, s3, d, today):
    """Pogoji Googla: nič, kar velja danes ali pozneje (lokalni datum), ne sme na stran. Pade z napako."""
    late = [h["loc"] for h in hours if h["loc"].date() >= today] + [r["loc"] for r in s3 if r["loc"].date() >= today]
    m = d.get("map")
    if m and datetime.date.fromisoformat(m["day"]) >= today:
        late.append(m["day"])
    if late:
        raise SystemExit(f"✗ podatki za danes ali naprej ({late[0]}): stran jih ne sme prikazati (docs/wn3-pogoji.md)")


def wet_class(h):
    """Razred deleža članov s ≥ 0,1 mm v uri iz kvantilov: p50 → vsaj 50 %, p75 → 25 %, p90 → 10 %."""
    for lvl, k in ((3, "pr50"), (2, "pr75"), (1, "pr90")):
        v = h.get(k)
        if v is not None and v >= 0.1:
            return lvl
    return 0


def precip_kind(t):
    """Vrsta padavin iz temperature (isto pravilo kot precipKind() na naslovnici)."""
    if t is None:
        return "dež"
    if t <= 0.5:
        return "sneg"
    if t < 2.5:
        return "dež s snegom"
    return "dež"


def load_hourly_obs(path=HOURLY_OBS_PATH):
    """{lokalni čas 'YYYY-MM-DDTHH': {t, pr, ws, msl, ssr, td}} iz urnih meritev (samo zunanja polja)."""
    out = {}
    if not os.path.exists(path):
        return out

    def f(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("quality_flag", "ok") not in ("ok", ""):
                continue
            out[r["valid_at_local"][:13]] = {"t": f(r.get("temp_c")), "pr": f(r.get("precip_mm")),
                                              "ws": f(r.get("wind_kmh")), "msl": f(r.get("pressure_hpa")),
                                              "ssr": f(r.get("solar_wm2")), "td": f(r.get("dewpoint_c"))}
    return out


def load_daily_obs(path=HISTORY_PATH):
    """{date: (tmax, tmin, padavine)} iz history.json, brez dni ERA5."""
    try:
        hist = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for k, r in (hist.items() if isinstance(hist, dict) else []):
        if not isinstance(r, dict) or r.get("src") == "era5":
            continue
        try:
            d = datetime.date.fromisoformat(str(k)[:10])
        except ValueError:
            continue
        hi, lo = r.get("tempHigh"), r.get("tempLow")
        if hi is None or lo is None:
            continue
        out[d] = (float(hi), float(lo), r.get("precipTotal"))
    return out


def attach_obs(hours, s3, obs):
    for h in hours + s3:
        h["obs"] = obs.get(h["loc"].strftime("%Y-%m-%dT%H"))
    return hours, s3


def daily(hours, s3, dobs=None):
    """Dnevni povzetki po lokalnih dnevih (prvi dan sme biti delen, ≥ 12 ur; ostali ≥ 23 ur) z meritvijo, kjer je."""
    dobs = dobs or {}
    by, s3by = {}, {}
    for h in hours:
        by.setdefault(h["loc"].date(), []).append(h)
    for r in s3:
        s3by.setdefault(r["loc"].date(), []).append(r)
    out = []
    for k, day in enumerate(sorted(by)):
        hs = by[day]
        partial = len(hs) < 23
        if len(hs) < (12 if k == 0 else 23):
            continue
        ts = [h["t"] for h in hs if h.get("t") is not None]
        if not ts:
            continue
        wet = [wet_class(h) for h in hs]
        wmax = max(wet)
        wet_hours = [h for h, w in zip(hs, wet) if w >= 2] or [h for h, w in zip(hs, wet) if w >= 1]
        kind = precip_kind(_mean([h["t"] for h in wet_hours])) if wmax >= 1 and wet_hours else None
        rows = s3by.get(day, [])
        dayrows = [r for r in rows if 8 <= r["loc"].hour <= 16] or rows
        tcc = _mean([r.get("tcc") for r in dayrows])
        ws = [r.get("ws") for r in rows if r.get("ws") is not None]
        gust = [r.get("ws90") for r in rows if r.get("ws90") is not None]
        errs = [abs(h["t"] - h["obs"]["t"]) for h in hs if h.get("obs") and h["obs"].get("t") is not None]
        inside = [h["t10"] <= h["obs"]["t"] <= h["t90"] for h in hs
                  if h.get("obs") and h["obs"].get("t") is not None and h.get("t10") is not None]
        o = None if partial else dobs.get(day)
        out.append({
            "date": day, "hours": len(hs), "partial": partial,
            "tmin": min(ts), "tmax": max(ts),
            "tlo": min(h["t10"] for h in hs if h.get("t10") is not None),
            "thi": max(h["t90"] for h in hs if h.get("t90") is not None),
            "spread": _mean([h["t90"] - h["t10"] for h in hs if h.get("t90") is not None and h.get("t10") is not None]),
            "pr": round(sum(h.get("pr") or 0 for h in hs), 1),
            "wet": wmax, "kind": kind, "tcc": tcc,
            "ws": kmh(max(ws)) if ws else None, "gust": kmh(max(gust)) if gust else None,
            "dir": compass(_mean([r.get("u") for r in dayrows]), _mean([r.get("v") for r in dayrows])),
            "icon": day_icon(wmax, kind, tcc),
            "mae": _mean(errs), "inside": (sum(inside) / len(inside)) if len(inside) >= 12 else None,
            "obs_max": o[0] if o else None, "obs_min": o[1] if o else None,
            "obs_pr": float(o[2]) if o and o[2] is not None else None,
        })
    return out


def day_icon(wet, kind, tcc):
    """Ime ikone (icons/weather/*.svg) iz razreda padavin, vrste in dnevne oblačnosti."""
    k = {"sneg": "snow", "dež s snegom": "sleet", "dež": "rain"}.get(kind or "dež")
    if wet >= 3:
        return "sleet" if k == "sleet" else ("overcast-" + k if (tcc or 100) >= 60 else "partly-cloudy-day-" + k)
    if wet == 2:
        return "sleet" if k == "sleet" else "partly-cloudy-day-" + k
    if tcc is None:
        return "partly-cloudy-day"
    if tcc < 25:
        return "clear-day"
    if tcc < 65:
        return "partly-cloudy-day"
    return "overcast-day"


def sky_word(tcc):
    if tcc is None:
        return ""
    if tcc < 25:
        return "jasno"
    if tcc < 65:
        return "delno oblačno"
    return "oblačno"


def coverage(hours):
    """Delež ur z meritvijo, ko je bila izmerjena temperatura v pasu p10–p90 (pri dobro umerjenem ansamblu ~80 %)."""
    pairs = [(h["t10"] <= h["obs"]["t"] <= h["t90"]) for h in hours
             if h.get("obs") and h["obs"].get("t") is not None and h.get("t10") is not None and h.get("t90") is not None]
    return (sum(pairs) / len(pairs), len(pairs)) if pairs else (None, 0)


# ── preverjanje D+1..D+3 (dnevnik) ─────────────────────────────────────────────────────────────────────────

def load_verification(log_path=LOG_PATH, history_path=HISTORY_PATH):
    """{lead: [(date, tmax_fc, tmin_fc, tmax_obs, tmin_obs)]} samo za teke od izida (RELEASE_DATE) in dneve z meritvijo."""
    obs = load_daily_obs(history_path)
    out = {1: [], 2: [], 3: []}
    if not os.path.exists(log_path):
        return out
    best = {}
    with open(log_path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            try:
                lead = int(r["lead_days"])
                vd = datetime.date.fromisoformat(r["valid_at"])
                idate = datetime.date.fromisoformat(r["issued_at"])
                tx, tn = float(r["tmax_c"]), float(r["tmin_c"])
            except (KeyError, ValueError):
                continue
            if lead not in out or idate < RELEASE_DATE or vd not in obs:
                continue
            key = (lead, vd)
            if key not in best or r.get("init_time", "") > best[key][0]:
                best[key] = (r.get("init_time", ""), tx, tn)
    for (lead, vd), (_, tx, tn) in sorted(best.items()):
        out[lead].append((vd, tx, tn, obs[vd][0], obs[vd][1]))
    return out


def verif_stats(rows):
    """MAE in pristranskost (napoved − meritev) za Tmax in Tmin."""
    if not rows:
        return None
    ex = [r[1] - r[3] for r in rows]
    en = [r[2] - r[4] for r in rows]
    return {"n": len(rows), "mae_x": sum(abs(e) for e in ex) / len(ex), "bias_x": sum(ex) / len(ex),
            "mae_n": sum(abs(e) for e in en) / len(en), "bias_n": sum(en) / len(en),
            "first": rows[0][0], "last": rows[-1][0]}


# ── risanje (strežniški SVG; JS doda samo kazalec in oblačke) ─────────────────────────────────────────────

W, PADL, PADR = 1000, 46, 14


def xscale(n):
    span = W - PADL - PADR
    return lambda i: PADL + span * (i / max(n - 1, 1))


def yscale(lo, hi, top, bottom):
    return lambda v: bottom - (v - lo) / (hi - lo) * (bottom - top)


def path(points):
    out, pen = [], False
    for x, y in points:
        if y is None:
            pen = False
            continue
        out.append(("L" if pen else "M") + f"{x:.1f},{y:.1f}")
        pen = True
    return "".join(out)


def band(xs, lo, hi):
    pts = [(x, a, b) for x, a, b in zip(xs, lo, hi) if a is not None and b is not None]
    if not pts:
        return ""
    up = "".join(("M" if k == 0 else "L") + f"{x:.1f},{b:.1f}" for k, (x, a, b) in enumerate(pts))
    down = "".join(f"L{x:.1f},{a:.1f}" for x, a, b in reversed(pts))
    return up + down + "Z"


def cover_ticks(lo, hi, n):
    """Lepe oznake osi, ki zagotovo pokrijejo [lo, hi] (ac.nice_ticks lahko konča malo znotraj)."""
    t = list(ac.nice_ticks(lo, hi, n))
    if len(t) < 2:
        t = [math.floor(lo), math.ceil(hi)]
    step = t[1] - t[0]
    while t[0] > lo + 1e-9:
        t.insert(0, round(t[0] - step, 6))
    while t[-1] < hi - 1e-9:
        t.append(round(t[-1] + step, 6))
    return t


def y_axis(ticks, Y, fmt, x0=PADL, x1=W - PADR, zero_strong=False):
    out = []
    for t in ticks:
        cls = "wn-g0" if (zero_strong and abs(t) < 1e-9) else "wn-g"
        out.append(f'<line class="{cls}" x1="{x0}" x2="{x1}" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/>'
                   f'<text class="wn-ax" x="{x0 - 6}" y="{Y(t) + 4:.1f}" text-anchor="end">{fmt(t)}</text>')
    return "".join(out)


def day_grid(win, X, top, bottom, labels=True):
    """Navpične črte ob polnoči in oznake dni (sredi dneva)."""
    parts, seen = [], {}
    for k, h in enumerate(win):
        seen.setdefault(h["loc"].date(), []).append(k)
    for j, (day, ks) in enumerate(sorted(seen.items())):
        x0 = X(ks[0])
        if j > 0:
            parts.append(f'<line class="wn-gd" x1="{x0:.1f}" x2="{x0:.1f}" y1="{top}" y2="{bottom}"/>')
        if labels and len(ks) >= 8:
            xm = (X(ks[0]) + X(ks[-1])) / 2
            parts.append(f'<text class="wn-dl{" we" if day.weekday() >= 5 else ""}" x="{xm:.1f}" y="{bottom + 16}" '
                         f'text-anchor="middle">{DNI[day.weekday()]}</text>'
                         f'<text class="wn-dl2" x="{xm:.1f}" y="{bottom + 29}" text-anchor="middle">{day.day}.</text>')
    return "".join(parts)


def night_flags(win):
    try:
        import sonce_horizont as sh
        alts, _ = sh.sun_position(LAT, LON, [h["utc"].timestamp() for h in win])
        return [float(a) < -0.833 for a in alts]
    except Exception:
        return [h["loc"].hour < 7 or h["loc"].hour >= 17 for h in win]


def night_bands(win, X, top, bottom):
    """Temni pasovi za ure, ko je sonce pod obzorjem (NOAA, sonce_horizont.sun_position)."""
    night = night_flags(win)
    parts, start = [], None
    step = (X(1) - X(0)) if len(win) > 1 else 0
    for k, isn in enumerate(night + [False]):
        if isn and start is None:
            start = k
        elif not isn and start is not None:
            x0 = max(PADL, X(start) - step / 2)
            x1 = min(W - PADR, X(k - 1) + step / 2)
            parts.append(f'<rect class="wn-night" x="{x0:.1f}" y="{top}" width="{x1 - x0:.1f}" height="{bottom - top}"/>')
            start = None
    return "".join(parts)


def chart(kind, n, H, aria, inner, hit_bottom):
    return (f'<svg class="wn-chart" viewBox="0 0 {W} {H}" role="img" data-wn="{kind}" data-x0="{PADL}" '
            f'data-x1="{W - PADR}" data-n="{n}" aria-label="{esc(aria)}">{inner}'
            f'<g class="wn-cross" aria-hidden="true"><line y1="8" y2="{hit_bottom}"/></g>'
            f'<rect class="wn-hit" x="{PADL}" y="0" width="{W - PADL - PADR}" height="{hit_bottom}"/></svg>')


def obs_path(win, X, Y, key):
    return path([(X(k), Y(h["obs"][key]) if h.get("obs") and h["obs"].get(key) is not None else None)
                 for k, h in enumerate(win)])


def fan_svg(win):
    n = len(win)
    X = xscale(n)
    top, bottom, H = 18, 300, 340
    obs_t = [h["obs"]["t"] for h in win if h.get("obs") and h["obs"].get("t") is not None]
    lo = min([h["t10"] for h in win] + obs_t)
    hi = max([h["t90"] for h in win] + obs_t)
    ticks = cover_ticks(lo - 0.5, hi + 0.5, 6)
    Y = yscale(ticks[0], ticks[-1], top, bottom)
    xs = [X(k) for k in range(n)]
    b90 = band(xs, [Y(h["t10"]) for h in win], [Y(h["t90"]) for h in win])
    b50 = band(xs, [Y(h["t25"]) for h in win], [Y(h["t75"]) for h in win])
    mean = path([(X(k), Y(h["t"])) for k, h in enumerate(win)])
    obs = obs_path(win, X, Y, "t")
    kmin = min(range(n), key=lambda k: win[k]["t"])
    kmax = max(range(n), key=lambda k: win[k]["t"])
    ann = ""
    for k, cls, dy in ((kmax, "hi", -10), (kmin, "lo", 18)):
        h = win[k]
        x = X(k)
        anchor = "end" if x > W - 140 else ("start" if x < 140 else "middle")
        ann += (f'<circle class="wn-pt" cx="{x:.1f}" cy="{Y(h["t"]):.1f}" r="4" fill="{C_TEMP}"/>'
                f'<text class="wn-ann {cls}" x="{x:.1f}" y="{Y(h["t"]) + dy:.1f}" text-anchor="{anchor}">'
                f'napoved {deg(h["t"], 1)} · {DNI[h["loc"].weekday()]} {hstr(h["loc"])}</text>')
    inner = (f'{night_bands(win, X, top, bottom)}{y_axis(ticks, Y, lambda t: n1(t, 0) + "°", zero_strong=True)}'
             f'{day_grid(win, X, top, bottom)}<path class="wn-b90" d="{b90}" fill="{C_TEMP}"/>'
             f'<path class="wn-b50" d="{b50}" fill="{C_TEMP}"/>'
             f'<path class="wn-mean" d="{mean}" stroke="{C_TEMP}"/><path class="wn-obs" d="{obs}"/>{ann}')
    return chart("fan", n, H, f"Temperatura v Rečici po urah, napoved WeatherNext 3 izpred {n // 24} dni s pasovoma 50 in "
                 f"80 odstotkov članov in izmerjena temperatura na postaji IREICA1.", inner, bottom)


def precip_svg(win):
    n = len(win)
    X = xscale(n)
    top, bottom, H = 14, 190, 262
    ymax = max([h.get("pr90") or 0 for h in win] + [h.get("pr") or 0 for h in win]
               + [(h["obs"].get("pr") or 0) for h in win if h.get("obs")] + [0.5])
    ticks = cover_ticks(0, ymax, 4)
    Y = yscale(0, ticks[-1], top, bottom)
    bw = max(1.0, (W - PADL - PADR) / n - 0.6)
    bars, whis, strip, obs = [], [], [], []
    sy, sh = bottom + 38, 12
    for k, h in enumerate(win):
        x = X(k) - bw / 2
        p = h.get("pr") or 0
        if p >= 0.05:
            bars.append(f'<rect x="{x:.1f}" y="{Y(p):.1f}" width="{bw:.1f}" height="{bottom - Y(p):.1f}"/>')
        p9 = h.get("pr90") or 0
        if p9 >= 0.1 and p9 > p:
            whis.append(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{Y(p9):.1f}" y2="{Y(p):.1f}"/>')
        o = (h.get("obs") or {}).get("pr")
        if o is not None and o >= 0.1:
            obs.append(f'<rect x="{X(k) - 3:.1f}" y="{Y(o) - 1.2:.1f}" width="6" height="2.4" rx="1"/>')
        w = wet_class(h)
        if w:
            strip.append(f'<rect class="wc{w}" x="{x:.1f}" y="{sy}" width="{bw + 0.6:.1f}" height="{sh}"/>')
    inner = (f'{night_bands(win, X, top, bottom)}{y_axis(ticks, Y, lambda t: n1(t, 1 if ticks[-1] < 2 else 0))}'
             f'{day_grid(win, X, top, bottom, labels=False)}'
             f'<g class="wn-pw" stroke="{C_PRECIP}">{"".join(whis)}</g><g fill="{C_PRECIP}">{"".join(bars)}</g>'
             f'<g class="wn-obsp" fill="{C_OBS}">{"".join(obs)}</g>'
             f'<text class="wn-ax" x="{PADL - 6}" y="{sy + 10}" text-anchor="end">člani</text>'
             f'<rect class="wn-strip0" x="{PADL}" y="{sy}" width="{W - PADL - PADR}" height="{sh}"/>'
             f'<g class="wn-strip">{"".join(strip)}</g>{day_grid(win, X, sy - 2, sy + sh + 2, labels=True)}')
    return chart("precip", n, H + 10, "Padavine po urah: povprečje ansambla WeatherNext 3, zgornji rob p90 in izmerjene "
                 "padavine na postaji, spodaj delež članov, ki so napovedali padavine.", inner, sy + sh)


def sky_svg(win, s3):
    """Oblačnost po slojih (3-urne celice), napovedano in izmerjeno sončno obsevanje."""
    if not s3 or not win:
        return ""
    t0, t1 = win[0]["utc"], win[-1]["utc"]
    rows = [r for r in s3 if t0 <= r["utc"] <= t1]
    n = len(win)
    X = xscale(n)
    top, rh, gap = 8, 26, 4
    ssr_y = top + 3 * (rh + gap) + 8
    sh = 56
    parts = []
    w3 = (X(3) - X(0)) if n > 3 else 6
    hrs = {h["utc"]: k for k, h in enumerate(win)}
    for li, (key, name) in enumerate((("hcc", "visoki"), ("mcc", "srednji"), ("lcc", "nizki"))):
        y = top + li * (rh + gap)
        parts.append(f'<text class="wn-ax" x="{PADL - 6}" y="{y + rh / 2 + 4}" text-anchor="end">{name}</text>'
                     f'<rect class="wn-skybg" x="{PADL}" y="{y}" width="{W - PADL - PADR}" height="{rh}" rx="4"/>')
        for r in rows:
            v, k = r.get(key), hrs.get(r["utc"])
            if v is None or v < 3 or k is None:
                continue
            x0 = max(PADL, X(k) - w3 + 0.5)
            ww = min(X(k) + 0.5, W - PADR) - x0
            if ww > 0:
                parts.append(f'<rect class="wn-cl" x="{x0:.1f}" y="{y}" width="{ww:.1f}" height="{rh}" '
                             f'fill-opacity="{0.08 + 0.85 * v / 100:.2f}"/>')
    obs_ssr = [h["obs"]["ssr"] for h in win if h.get("obs") and h["obs"].get("ssr") is not None]
    smax = max([r.get("ssr") or 0 for r in rows] + obs_ssr + [100])

    def Ys(v):
        return ssr_y + sh - (v or 0) / smax * sh
    pts = [(X(hrs[r["utc"]]), Ys(r.get("ssr"))) for r in rows if r["utc"] in hrs]
    if pts:
        area = path(pts) + f"L{pts[-1][0]:.1f},{ssr_y + sh}L{pts[0][0]:.1f},{ssr_y + sh}Z"
        parts.append(f'<path class="wn-sun" d="{area}" fill="{C_SUN}"/>')
    parts.append(f'<path class="wn-obs thin" d="{obs_path(win, X, Ys, "ssr")}"/>')
    parts.append(f'<text class="wn-ax" x="{PADL - 6}" y="{ssr_y + sh - 6}" text-anchor="end">sonce</text>'
                 f'<line class="wn-g" x1="{PADL}" x2="{W - PADR}" y1="{ssr_y + sh}" y2="{ssr_y + sh}"/>')
    inner = "".join(parts) + day_grid(win, X, top, ssr_y + sh, labels=True)
    return chart("sky", n, ssr_y + sh + 36, "Oblačnost po slojih (visoki, srednji, nizki oblaki) na tri ure, napovedano "
                 "sončno obsevanje in izmerjeno na postaji; svetlejša celica pomeni več oblakov.", inner, ssr_y + sh)


def wind_svg(win, s3):
    t0, t1 = win[0]["utc"], win[-1]["utc"]
    rows = [r for r in s3 if t0 <= r["utc"] <= t1 and r.get("ws") is not None]
    if not rows:
        return ""
    n = len(win)
    X = xscale(n)
    hrs = {h["utc"]: k for k, h in enumerate(win)}
    pts = [(X(hrs[r["utc"]]), r) for r in rows if r["utc"] in hrs]
    top, bottom, H = 34, 170, 214
    obs_w = [h["obs"]["ws"] for h in win if h.get("obs") and h["obs"].get("ws") is not None]
    ymax = max([kmh(r.get("ws90") or r["ws"]) for _, r in pts] + obs_w)
    ticks = cover_ticks(0, max(ymax, 10), 4)
    Y = yscale(0, ticks[-1], top, bottom)
    b = band([x for x, _ in pts], [Y(kmh(r["ws"])) for _, r in pts], [Y(kmh(r.get("ws90") or r["ws"])) for _, r in pts])
    line = path([(x, Y(kmh(r["ws"]))) for x, r in pts])
    arrows = []
    for j, (x, r) in enumerate(pts):
        if j % 2 or r.get("u") is None or r.get("v") is None or math.hypot(r["u"], r["v"]) < 0.3:
            continue
        ang = math.degrees(math.atan2(r["u"], r["v"]))   # smer toka (kam piha), od severa v smeri urnega kazalca
        arrows.append(f'<path transform="translate({x:.1f},16) rotate({ang:.0f})" d="M0,-7L4,3L0,1L-4,3Z"/>')
    inner = (f'{night_bands(win, X, top, bottom)}{y_axis(ticks, Y, lambda t: n1(t, 0))}{day_grid(win, X, top, bottom)}'
             f'<g class="wn-arrows" fill="{C_WIND}">{"".join(arrows)}</g>'
             f'<path class="wn-b90" d="{b}" fill="{C_WIND}"/><path class="wn-mean" d="{line}" stroke="{C_WIND}"/>'
             f'<path class="wn-obs thin" d="{obs_path(win, X, Y, "ws")}"/>')
    return chart("wind", n, H + 18, "Veter na 10 m v kilometrih na uro: povprečje ansambla in p90, puščice kažejo, kam "
                 "piha; bela črta je izmerjeni veter na postaji.", inner, bottom)


def pressure_svg(win, s3):
    t0, t1 = win[0]["utc"], win[-1]["utc"]
    rows = [r for r in s3 if t0 <= r["utc"] <= t1 and r.get("msl") is not None]
    if not rows:
        return ""
    n = len(win)
    X = xscale(n)
    hrs = {h["utc"]: k for k, h in enumerate(win)}
    pts = [(X(hrs[r["utc"]]), r) for r in rows if r["utc"] in hrs]
    top, bottom, H = 14, 170, 214
    obs_p = [h["obs"]["msl"] for h in win if h.get("obs") and h["obs"].get("msl") is not None]
    lo = min([r.get("msl10") or r["msl"] for _, r in pts] + obs_p)
    hi = max([r.get("msl90") or r["msl"] for _, r in pts] + obs_p)
    ticks = cover_ticks(lo - 1, hi + 1, 4)
    Y = yscale(ticks[0], ticks[-1], top, bottom)
    b = band([x for x, _ in pts], [Y(r.get("msl10") or r["msl"]) for _, r in pts],
             [Y(r.get("msl90") or r["msl"]) for _, r in pts])
    line = path([(x, Y(r["msl"])) for x, r in pts])
    inner = (f'{y_axis(ticks, Y, lambda t: n1(t, 0))}{day_grid(win, X, top, bottom)}'
             f'<path class="wn-b90" d="{b}" fill="{C_PRESS}"/><path class="wn-mean" d="{line}" stroke="{C_PRESS}"/>'
             f'<path class="wn-obs thin" d="{obs_path(win, X, Y, "msl")}"/>')
    return chart("press", n, H + 18, "Zračni tlak na morski gladini v hektopaskalih: povprečje ansambla s pasom od p10 do "
                 "p90 in izmerjeni tlak na postaji.", inner, bottom)


def spread_svg(days):
    """Pol širine pasu 80 % članov (stolpec) proti dejanski povprečni napaki urne temperature (bela pika) po dnevih."""
    days = [d for d in days if d.get("spread") is not None]
    if not days:
        return ""
    n = len(days)
    top, bottom, H = 22, 170, 214
    bw = (W - PADL - PADR) / n
    ymax = max([d["spread"] / 2 for d in days] + [d["mae"] or 0 for d in days])
    ticks = cover_ticks(0, max(ymax, 2), 4)
    Y = yscale(0, ticks[-1], top, bottom)
    parts = []
    for k, d in enumerate(days):
        x = PADL + k * bw + 4
        y = Y(d["spread"] / 2)
        cx = x + (bw - 8) / 2
        tip = (f'{DNI[d["date"].weekday()]} {dstr(d["date"])}: pol širine pasu 80 % članov {n1(d["spread"] / 2)} °C'
               + (f', dejanska povprečna napaka {n1(d["mae"])} °C' if d["mae"] is not None else ""))
        parts.append(f'<g class="wn-sb"><rect x="{x:.1f}" y="{y:.1f}" width="{bw - 8:.1f}" height="{bottom - y:.1f}" rx="4"/>'
                     + (f'<circle class="wn-err" cx="{cx:.1f}" cy="{Y(d["mae"]):.1f}" r="5"/>' if d["mae"] is not None else "")
                     + f'<title>{tip}</title></g>'
                     f'<text class="wn-dl{" we" if d["date"].weekday() >= 5 else ""}" x="{cx:.1f}" y="{bottom + 16}" '
                     f'text-anchor="middle">{DNI[d["date"].weekday()]}</text>'
                     f'<text class="wn-dl2" x="{cx:.1f}" y="{bottom + 29}" text-anchor="middle">{d["date"].day}.</text>')
    return (f'<svg class="wn-chart" viewBox="0 0 {W} {H}" role="img" aria-label="Po dnevih: pol širine pasu 80 odstotkov '
            f'članov in dejanska povprečna napaka urne temperature.">'
            f'{y_axis(ticks, Y, lambda t: n1(t, 0) + "°")}<g class="wn-sbars" fill="{C_TEMP}">{"".join(parts)}</g></svg>')


def verif_svg(rows, which):
    """D+1: napoved WN3 (oranžna) proti meritvi IREICA1 (bela), zadnjih VERIF_DAYS dni."""
    rows = rows[-VERIF_DAYS:]
    if len(rows) < 5:
        return ""
    fi, oi = (1, 3) if which == "x" else (2, 4)
    n = len(rows)
    X = xscale(n)
    top, bottom, H = 14, 200, 246
    vals = [r[fi] for r in rows] + [r[oi] for r in rows]
    ticks = cover_ticks(min(vals) - 1, max(vals) + 1, 5)
    Y = yscale(ticks[0], ticks[-1], top, bottom)
    gaps = "".join(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{Y(r[fi]):.1f}" y2="{Y(r[oi]):.1f}"/>'
                   for k, r in enumerate(rows))
    months = "".join(f'<text class="wn-dl" x="{X(k):.1f}" y="{bottom + 18}" text-anchor="start">'
                     f'{ac.MESECI[r[0].month - 1][:3]}</text>'
                     for k, r in enumerate(rows) if k == 0 or r[0].month != rows[k - 1][0].month)
    fc = path([(X(k), Y(r[fi])) for k, r in enumerate(rows)])
    ob = path([(X(k), Y(r[oi])) for k, r in enumerate(rows)])
    dots = "".join(f'<circle cx="{X(k):.1f}" cy="{Y(r[oi]):.1f}" r="2.6"/>' for k, r in enumerate(rows))
    name = "najvišja" if which == "x" else "najnižja"
    inner = (f'{y_axis(ticks, Y, lambda t: n1(t, 0) + "°", zero_strong=True)}{months}'
             f'<g class="wn-vgap">{gaps}</g><path class="wn-mean" d="{fc}" stroke="{C_TEMP}"/>'
             f'<path class="wn-obs" d="{ob}"/><g class="wn-obsd">{dots}</g>')
    return chart("verif" + which, n, H, f"{name.capitalize()} dnevna temperatura: napoved WeatherNext 3 dan prej proti "
                 f"meritvi postaje IREICA1, zadnjih {n} dni.", inner, bottom)


# ── HTML ───────────────────────────────────────────────────────────────────────────────────────────────────

TEMP_STOPS = [(-15, (111, 176, 255)), (0, (159, 199, 255)), (8, (214, 205, 190)), (16, (240, 139, 74)), (28, (231, 82, 36))]


def temp_color(t):
    """Barva za razpon v dnevni vrstici (okras; vrednost je vedno izpisana). Modra pod ničlo, oranžna v toplem."""
    if t <= TEMP_STOPS[0][0]:
        c = TEMP_STOPS[0][1]
    elif t >= TEMP_STOPS[-1][0]:
        c = TEMP_STOPS[-1][1]
    else:
        for (a, ca), (b, cb) in zip(TEMP_STOPS, TEMP_STOPS[1:]):
            if a <= t <= b:
                f = (t - a) / (b - a)
                c = tuple(round(x + (y - x) * f) for x, y in zip(ca, cb))
                break
    return "#%02x%02x%02x" % c


def temp_pos(t, lo, hi):
    return max(0.0, min(100.0, (t - lo) / (hi - lo) * 100)) if hi > lo else 50.0


def icon(name, size=44, alt=""):
    return f'<img src="/icons/weather/{name}.svg" width="{size}" height="{size}" alt="{esc(alt)}" loading="lazy">'


def scroller(svg, label):
    """Na ozkem zaslonu se graf ne skrči pod berljivo velikost, ampak drsi vodoravno (dostopna drsna regija)."""
    if not svg:
        return ""
    return f'<div class="wn-scroll" tabindex="0" role="region" aria-label="{esc(label)}">{svg}</div>'


def cwrap(svg, label):
    return f'<div class="wn-cwrap">{scroller(svg, label)}<div class="wn-tip" hidden></div></div>' if svg else ""


def legend(items):
    return '<div class="wn-legend">' + "".join(
        f'<span><i class="{cls}" style="--c:{c}"></i>{esc(t)}</span>' for cls, c, t in items) + "</div>"


def section(sid, num, title, lead, inner, note=""):
    return (f'<section class="wn-sec" id="{sid}"><div class="wn-sh"><span class="wn-num">{num}</span>'
            f'<div><h2>{esc(title)}</h2><p>{lead}</p></div></div>{inner}'
            f'{"<p class=wn-note>" + note + "</p>" if note else ""}</section>')


def days_html(days):
    vals = [d["tlo"] for d in days] + [d["thi"] for d in days]
    vals += [d["obs_min"] for d in days if d["obs_min"] is not None] + [d["obs_max"] for d in days if d["obs_max"] is not None]
    lo, hi = math.floor(min(vals)) - 1, math.ceil(max(vals)) + 1
    rows = []
    for d in days:
        dd = d["date"]
        p_lo, p_hi = temp_pos(d["tlo"], lo, hi), temp_pos(d["thi"], lo, hi)
        m_lo, m_hi = temp_pos(d["tmin"], lo, hi), temp_pos(d["tmax"], lo, hi)
        ticks = ""
        if d["obs_min"] is not None:
            ticks = (f'<b class="t" style="left:{temp_pos(d["obs_min"], lo, hi):.1f}%"></b>'
                     f'<b class="t" style="left:{temp_pos(d["obs_max"], lo, hi):.1f}%"></b>')
        meas = (f'<span class="ob">izmerjeno {deg(d["obs_min"], 1)} in {deg(d["obs_max"], 1)}</span>'
                if d["obs_min"] is not None else '<span class="ob">delni dan, brez dnevne meritve</span>')
        kind = f" ({d['kind']})" if d["kind"] and d["wet"] >= 1 else ""
        pr_txt = f'{n1(d["pr"])} mm' if d["pr"] >= 0.1 else ("sledi" if d["wet"] else "0 mm")
        opr = f'izmerjeno {n1(d["obs_pr"])} mm' if d["obs_pr"] is not None else ""
        inside = f'{d["inside"] * 100:.0f} %' if d["inside"] is not None else "–"
        aria = (f'napoved od {deg(d["tmin"], 1)} do {deg(d["tmax"], 1)}, širše od {deg(d["tlo"], 1)} do {deg(d["thi"], 1)}'
                + (f'; izmerjeno od {deg(d["obs_min"], 1)} do {deg(d["obs_max"], 1)}' if d["obs_min"] is not None else ""))
        rows.append(
            f'<li class="wn-day{" we" if dd.weekday() >= 5 else ""}">'
            f'<div class="wn-dname"><b>{DNI_DOLGO[dd.weekday()].capitalize()}</b><span>{dstr(dd)}</span></div>'
            f'<div class="wn-dicon">{icon(d["icon"], 40, sky_word(d["tcc"]))}</div>'
            f'<div class="wn-dtemp"><span class="lo">{deg(d["tmin"])}</span>'
            f'<span class="wn-rbar" style="--a:{p_lo:.1f}%;--b:{p_hi:.1f}%;--c:{m_lo:.1f}%;--d:{m_hi:.1f}%;'
            f'--g1:{temp_color(d["tmin"])};--g2:{temp_color(d["tmax"])}" role="img" aria-label="{esc(aria)}">'
            f'<i class="o"></i><i class="m"></i>{ticks}</span>'
            f'<span class="hi">{deg(d["tmax"])}</span>{meas}</div>'
            f'<div class="wn-dpr"><b class="w{d["wet"]}">{pr_txt}</b><span>{WET_LABEL[d["wet"]]}{esc(kind)}</span>'
            f'<span class="ob">{opr}</span></div>'
            f'<div class="wn-dwind"><b>{n1(d["ws"], 0) if d["ws"] is not None else "–"} km/h'
            f'{" " + d["dir"] if d["dir"] else ""}</b><span>sunki do {n1(d["gust"], 0) if d["gust"] is not None else "–"}</span></div>'
            f'<div class="wn-dconf"><b>{inside}</b><span>ur v pasu 80 %</span></div>'
            f'</li>')
    return ('<div class="wn-dhead" aria-hidden="true"><span>dan</span><span></span><span>napoved (najnižja – najvišja), '
            'bela črtica = izmerjeno</span><span>padavine</span><span>veter</span><span>zadetek</span></div>'
            f'<ol class="wn-days">{"".join(rows)}</ol>')


def hero_html(d, days, win):
    init = parse_utc(d["init"]).astimezone(TZ)
    cov, ncov = coverage(win)
    full = [x for x in days if x["mae"] is not None]
    first3 = _mean([x["mae"] for x in full[:3]])
    last3 = _mean([x["mae"] for x in full[-3:]])
    cold_f = min(days, key=lambda x: x["tmin"])
    measured = [x for x in days if x["obs_min"] is not None]
    cold_o = min(measured, key=lambda x: x["obs_min"]) if measured else None
    tot_f = sum(x["pr"] for x in measured if x["obs_pr"] is not None)
    tot_o = sum(x["obs_pr"] for x in measured if x["obs_pr"] is not None)
    facts = []
    if cov is not None:
        facts.append(f'<li><span>Meritev v pasu 80 % članov</span><b>{cov * 100:.0f} %</b><em>{ncov} ur; dobro umerjen '
                     f'ansambel ~80 %</em></li>')
    if first3 is not None and last3 is not None:
        facts.append(f'<li><span>Napaka temperature</span><b>±{n1(first3)}° → ±{n1(last3)}°</b><em>prvi in zadnji trije dnevi'
                     f'</em></li>')
    if cold_o:
        facts.append(f'<li><span>Najhladnejša noč</span><b>{deg(cold_o["obs_min"], 1)}</b><em>izmerjeno {DNI[cold_o["date"].weekday()]} '
                     f'{dstr(cold_o["date"])}; napovedana najnižja {deg(cold_f["tmin"], 1)} za {DNI_TOZ[cold_f["date"].weekday()]} '
                     f'{dstr(cold_f["date"])}</em></li>')
    if measured:
        facts.append(f'<li><span>Padavine</span><b>{n1(tot_f, 0)} / {n1(tot_o, 0)} mm</b><em>napovedano (povprečje '
                     f'članov) / izmerjeno, celi dnevi</em></li>')
    first_day, last_day = days[0]["date"], days[-1]["date"]
    return (f'<header class="wn-hero">'
            f'<div class="wn-hero-l"><p class="wn-kick"><span class="wn-dot"></span>Google DeepMind · WeatherNext 3</p>'
            f'<h1>Kaj je umetna inteligenca videla pred 15 dnevi</h1>'
            f'<p class="wn-lead">Googlov model WeatherNext 3 je {init.day}. {init.month}. izračunal 64 različic vremena v '
            f'Rečici za 15 dni naprej. Zdaj so vsi ti dnevi mimo: tu je njegova napoved ob tistem, kar je izmerila naša '
            f'postaja.</p>'
            f'<p class="wn-run">Tek {init.day}. {init.month}. ob {hstr(init)} · obdobje {dstr(first_day)} – {dstr(last_day)}'
            f' · celica 5 km na dnu doline</p>'
            f'<div class="wn-pills"><span>64 članov</span><span>15 dni</span><span>po urah</span><span>5 km</span>'
            f'<span>meritev IREICA1</span></div></div>'
            f'<div class="wn-hero-r"><ul class="wn-facts">{"".join(facts)}</ul></div></header>'
            f'<p class="wn-exp" role="note"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path '
            f'd="M12 3 2 21h20L12 3Zm0 6v6m0 3v.5" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>{esc(EXPERIMENTAL)}</p>')


def verif_html(ver):
    st = {k: verif_stats(v) for k, v in ver.items()}
    s1 = st.get(1)
    if not s1 or s1["n"] < 10:
        return ""
    tiles = []
    for lead, name in ((1, "dan prej"), (2, "dva dni prej"), (3, "tri dni prej")):
        s = st.get(lead)
        if not s:
            continue
        tiles.append(f'<li><span>napoved {name} · {s["n"]} dni</span>'
                     f'<b>±{n1(s["mae_x"])}°</b><em>najvišja · pristranskost {n1(s["bias_x"])} °C</em>'
                     f'<b>±{n1(s["mae_n"])}°</b><em>najnižja · pristranskost {n1(s["bias_n"])} °C</em></li>')
    lead = (f'Napoved za naslednji dan proti meritvi naše postaje IREICA1, {s1["n"]} dni od {dstr(s1["first"])} do '
            f'{dstr(s1["last"])} Najvišja je v povprečju za {n1(abs(s1["bias_x"]))} °C '
            f'{"prenizka" if s1["bias_x"] < 0 else "previsoka"}, najnižja za {n1(abs(s1["bias_n"]))} °C '
            f'{"previsoka" if s1["bias_n"] > 0 else "prenizka"}: tudi Googlov model ne ujame vsega razpona dna doline.')
    inner = (f'<ul class="wn-vt">{"".join(tiles)}</ul>'
             '<div class="wn-tabs" role="group" aria-label="Izbira meritve"><button type="button" class="on" data-v="x" '
             'aria-pressed="true">Najvišja</button><button type="button" data-v="n" aria-pressed="false">Najnižja</button></div>'
             + legend([("ln", C_TEMP, "napoved WeatherNext 3 dan prej"), ("dt", C_OBS, "izmerjeno na IREICA1")])
             + '<div class="wn-cwrap">'
             + f'<div class="wn-vbox" data-v="x">{scroller(verif_svg(ver[1], "x"), "Najvišja temperatura: napoved in meritev")}</div>'
             + f'<div class="wn-vbox" data-v="n" hidden>{scroller(verif_svg(ver[1], "n"), "Najnižja temperatura: napoved in meritev")}</div>'
             + '<div class="wn-tip" hidden></div></div>')
    note = ('Povprečna absolutna napaka (±) in pristranskost (napoved − meritev). Dnevna najvišja in najnižja napovedi sta '
            'ekstrema povprečja članov po urah. Samo teki po izidu modela (3. 9. 2026). Primerjava z drugimi modeli na '
            'istih dneh: <a href="/test-napovedi/">Test napovedi</a>.')
    return section("doslej", "08", "Kako se je odrezal od septembra", lead, inner, note)


def map_html(d):
    m = d.get("map")
    if not m or not m.get("t"):
        return ""
    day = datetime.date.fromisoformat(m["day"])
    t = m["t"]
    vmax = [v for v in t.get("tmax", []) if v is not None]
    vmin = [v for v in t.get("tmin", []) if v is not None]
    if not vmax or not vmin:
        return ""
    lead = (f'Kako je WeatherNext 3 dan prej videl {DNI_TOZ[day.weekday()]}, {dstr(day)}, po vsej Sloveniji: najnižja in '
            f'najvišja temperatura na mreži 5 km in padavine na mreži 10 km, iz povprečja vseh članov. Najnižja od '
            f'{deg(min(vmin))} do {deg(max(vmin))}, najvišja od {deg(min(vmax))} do {deg(max(vmax))}.')
    inner = ('<div class="wn-maptabs wn-tabs" role="group" aria-label="Izbira zemljevida">'
             '<button type="button" class="on" data-m="tmin" aria-pressed="true">Najnižja</button>'
             '<button type="button" data-m="tmax" aria-pressed="false">Najvišja</button>'
             '<button type="button" data-m="sum" aria-pressed="false">Padavine</button></div>'
             '<div class="wn-mapwrap"><canvas id="wn-map" width="1100" height="485" role="img" '
             f'aria-label="Zemljevid Slovenije: napoved WeatherNext 3 za {dstr(day)}"></canvas>'
             '<div class="wn-maptip" hidden></div></div>'
             '<div class="wn-scale" id="wn-scale" aria-hidden="true"></div>'
             '<noscript><p class="wn-note">Zemljevid potrebuje JavaScript.</p></noscript>')
    note = ('Podlaga: relief Copernicus DEM (© DLR, Airbus). Mreža 5 km ločuje dolino od pobočja grobo; ob jasnih nočeh je '
            'v ozkih dolinah lahko hladneje, kot kaže zemljevid.')
    return section("slovenija", "07", "Slovenija včeraj", lead, inner, note)


def faq_items():
    return [
        ("Kaj je WeatherNext 3?",
         "Globalni vremenski model Google DeepMind in Google Research, ki temelji na strojnem učenju. Objavljen je bil "
         "3. septembra 2026. Vsak tek ima 64 članov (različic) za 15 dni naprej po urah; temperaturo in rosišče računa "
         "na mreži 0,05° (okoli 5 km), ki je učena tudi na meritvah postaj, ostalo na mreži 0,1°."),
        ("Zakaj stran kaže napoved izpred 15 dni in ne za naprej?",
         "Googlovi pogoji za realne podatke WeatherNext 3 (napoved za čas, ki še ni mimo) ne dovoljujejo javnega prikaza "
         "nespremenjene napovedi, tudi ne kot grafa. Pretekle napovedi so objavljene pod licenco CC BY 4.0. Zato stran "
         "kaže tek, katerega vseh 15 dni je že mimo, in ga primerja z meritvami."),
        ("Kaj pomenita pasova okoli črte?",
         "Kvantila ansambla za vsako uro: v temnejšem pasu je polovica članov, v svetlejšem 80 %. Če je ansambel dobro "
         "umerjen, je izmerjena temperatura v svetlejšem pasu približno 80 % ur. Pri padavinah stran pove razred deleža "
         "članov (vsaj polovica, četrtina ali desetina), ne natančne verjetnosti."),
        ("Zakaj celica 46,30 / 14,90 in ne najbližja točka?",
         "Rečica leži skoraj na sredini med dvema vozliščema mreže 5 km. Najbližje vozlišče je na pobočju (okoli 955 m) in "
         "je napovedovalo do 3,5 °C prenizko najvišjo temperaturo. Pravilo, izbrano vnaprej: najbližje vozlišče, ki ni "
         "več kot 100 m višje od postaje; to je 46,30 / 14,90 na dnu doline (413 m)."),
        ("Kako natančen je za Rečico?",
         "Od septembra 2026 je pri najvišji temperaturi za naslednji dan približno tako natančen kot model ICON in "
         "natančnejši od ECMWF IFS, AIFS in WeatherNext 2; pri najnižji je slabši od ICON in našega modela MTR. Najvišjo "
         "praviloma napove nekoliko prenizko, najnižjo previsoko. Primerjava na istih dneh je na strani Test napovedi."),
        ("Kako pogosto se stran osveži?",
         "Dvakrat na dan: vsak dan pride na vrsto tek, ki je bil izračunan 15 dni prej, in zemljevid za včeraj."),
    ]


def build_body(d, ver, obs, dobs, today):
    hours = [h for h in build_hours(d) if h.get("t") is not None]
    s3 = build_step3(d)
    assert_past(hours, s3, d, today)
    hours, s3 = attach_obs(hours, s3, obs)
    days = daily(hours, s3, dobs)
    if len(hours) < 48 or len(days) < 3:
        raise ValueError("premalo ur ali dni za stran")
    win = hours
    nd = len(days)
    fan = section("15-dni", "01", f"{nd} dni temperature: napovedano in izmerjeno",
                  "Oranžna črta je povprečje vseh 64 članov, temnejši pas zajame polovico članov, svetlejši 80 %. Bela "
                  "črta je temperatura, ki jo je potem izmerila postaja. Kjer se pas razširi, model ni bil prepričan.",
                  legend([("ln", C_TEMP, "napoved (povprečje)"), ("bd2", C_TEMP, "50 % članov"),
                          ("bd1", C_TEMP, "80 % članov"), ("ln", C_OBS, "izmerjeno")])
                  + cwrap(fan_svg(win), "Graf temperature, drsi vodoravno"))
    dl = section("dnevi", "02", "Dan za dnem",
                 "Svetla črta je razpon napovedi čez dan, bleda širši razpon članov (najnižji p10 do najvišji p90), beli "
                 "črtici sta izmerjena najnižja in najvišja. »Zadetek« je delež ur, ko je bila meritev v pasu 80 % članov.",
                 days_html(days))
    pr = section("padavine", "03", "Padavine po urah",
                 "Modri stolpec je povprečje članov, tanka črta nad njim zgornji rob (p90), bela črtica izmerjene padavine "
                 "v tisti uri. Trak spodaj pove, koliko članov je napovedalo vsaj 0,1 mm.",
                 legend([("bx", C_PRECIP, "napoved, povprečje (mm/h)"), ("ln thin", C_PRECIP, "p90"),
                         ("dt", C_OBS, "izmerjeno")])
                 + '<div class="wn-wcl" aria-hidden="true"><span><i class="wc3"></i>vsaj pol članov</span>'
                   '<span><i class="wc2"></i>vsaj četrtina</span><span><i class="wc1"></i>vsaj desetina</span></div>'
                 + cwrap(precip_svg(win), "Graf padavin, drsi vodoravno"),
                 "Vrsta padavin (dež, sneg) je ocena iz temperature celice, ne izhod modela. Dežemer postaje ni ogrevan: "
                 "sneg zapiše pozneje, ko se stali.")
    sky = section("nebo", "04", "Oblaki po slojih in sonce",
                  "Svetlejša celica pomeni več oblakov v sloju (povprečje članov, na tri ure). Rumena ploskev je napovedano "
                  "sončno obsevanje, bela črta izmerjeno: kjer je bela pod rumeno, je bilo v resnici bolj oblačno ali megleno.",
                  cwrap(sky_svg(win, s3), "Oblačnost in sonce, drsi vodoravno"),
                  "Senzor sevanja na postaji je del dneva verjetno v senci (glej Sonce v dolini), zato je izmerjeno zjutraj "
                  "in zvečer nižje.")
    wp = section("veter", "05", "Veter in tlak",
                 "Veter na 10 m (povprečje in p90 članov), puščice kažejo, kam piha. Tlak na morski gladini s pasom 80 % "
                 "članov. Bela črta je meritev postaje.",
                 f'<div class="wn-stack"><div><h3>Veter, km/h</h3>{cwrap(wind_svg(win, s3), "Graf vetra, drsi vodoravno")}</div>'
                 f'<div><h3>Tlak, hPa</h3>{cwrap(pressure_svg(win, s3), "Graf tlaka, drsi vodoravno")}</div></div>',
                 "Veter modela velja za mrežo 10 km; v zavetrni dolini je pri tleh praviloma šibkejši, zato bela črta "
                 "običajno leži pod pasom.")
    sp = section("negotovost", "06", "Razpon proti dejanski napaki",
                 "Stolpec je pol širine pasu 80 % članov (koliko si je model dovolil zgrešiti), bela pika dejanska povprečna "
                 "napaka urne temperature tisti dan. Pika pod vrhom stolpca pomeni, da je bil model dovolj previden.",
                 legend([("bx", C_TEMP, "pol širine pasu 80 %"), ("dt", C_OBS, "dejanska napaka")])
                 + f'<div class="wn-cwrap">{scroller(spread_svg(days), "Razpon in napaka po dnevih, drsi vodoravno")}</div>')
    nav = ('<nav class="wn-nav" aria-label="Razdelki"><a href="#15-dni">15 dni</a><a href="#dnevi">Dnevi</a>'
           '<a href="#padavine">Padavine</a><a href="#nebo">Nebo</a><a href="#veter">Veter</a>'
           '<a href="#negotovost">Razpon</a><a href="#slovenija">Slovenija</a><a href="#doslej">Doslej</a></nav>')
    attr = (f'<section class="wn-sec wn-attr" id="vir"><h2>Vir in licenca</h2><p>{ATTRIBUTION}</p>'
            f'<p>{esc(EXPERIMENTAL)} Meritve: postaja IREICA1, Rečica ob Savinji (366 m).</p></section>')
    body = hero_html(d, days, win) + nav + fan + dl + pr + sky + wp + sp + map_html(d) + verif_html(ver) + attr
    return body, win, days, s3


def client_data(d, win, s3, ver):
    """Kompaktni podatki za JS (oblački, zemljevid)."""
    hrs = {h["utc"]: k for k, h in enumerate(win)}
    rows3 = [r for r in s3 if r["utc"] in hrs]

    def col(key, nd=1):
        return [None if h.get(key) is None else round(h[key], nd) for h in win]

    def ocol(key):
        return [None if not h.get("obs") or h["obs"].get(key) is None else round(h["obs"][key], 1) for h in win]
    out = {
        "t0": win[0]["utc"].strftime("%Y-%m-%dT%H:%MZ"),
        "h": {k: col(k, 2 if k.startswith("pr") else 1)
              for k in ("t", "t10", "t25", "t75", "t90", "td", "pr", "pr50", "pr75", "pr90")},
        "o": {k: ocol(k) for k in ("t", "pr", "ws", "msl", "ssr")},
        "s3": {"k": [hrs[r["utc"]] for r in rows3],
               **{k: [r.get(k) for r in rows3]
                  for k in ("ws", "ws90", "u", "v", "tcc", "lcc", "mcc", "hcc", "msl", "msl10", "msl90", "ssr")}},
        "v": {w: [[r[0].isoformat(), r[1 if w == "x" else 2], r[3 if w == "x" else 4]] for r in ver[1][-VERIF_DAYS:]]
              for w in ("x", "n")},
    }
    m = d.get("map")
    if m:
        out["map"] = {"day": m["day"], "t": m["t"], "p": m.get("p"), "poly": slo_poly(), "cities": slo_cities()}
    return out


def slo_poly():
    m = re.search(r"const SLO_POLY=(\[\[.*?\]\]);", open(os.path.join(ROOT, "app.js"), encoding="utf-8").read(), re.S)
    if not m:
        raise SystemExit("SLO_POLY ni v app.js")
    return json.loads(m.group(1))


def slo_cities():
    m = re.search(r"const SLO_CITIES=\[(.*?)\];", open(os.path.join(ROOT, "app.js"), encoding="utf-8").read(), re.S)
    if not m:
        return []
    return [[n, float(la), float(lo)] for n, la, lo in re.findall(r"\{n:'([^']+)',la:([\d.]+),lo:([\d.]+)\}", m.group(1))]


def ver_hash(*paths):
    h = hashlib.md5()
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DATA_PATH)
    ap.add_argument("--today", help="lokalni datum objave (privzeto danes); samo za preizkus")
    args = ap.parse_args()
    d = ac.read_json(args.data)
    if not d or not d.get("hourly"):
        print(f"✗ ni podatkov ({args.data}); stran ostane, kot je", file=sys.stderr)
        return 1
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.datetime.now(TZ).date()
    ver = load_verification()
    body, win, days, s3 = build_body(d, ver, load_hourly_obs(), load_daily_obs(), today)
    data = client_data(d, win, s3, ver)
    v = ver_hash(os.path.join(OUT_DIR, "wn.css"), os.path.join(OUT_DIR, "wn.js"))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    inner = (f'<div class="wn" id="wn">{body}<script type="application/json" id="wn-data">{payload}</script></div>'
             f'<script src="/weathernext/wn.js?v={v}" defer></script>')
    extra = f'<link rel="stylesheet" href="/weathernext/wn.css?v={v}">'
    modified = parse_utc(d["generated"]).astimezone(TZ).date().isoformat()
    ac.write_site_page("weathernext/index.html", REL, TITLE, DESC, inner, faq_items(), "WeatherNext 3",
                       PUBLISHED, modified=max(modified, PUBLISHED), extra_head=extra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
