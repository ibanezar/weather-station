#!/usr/bin/env python3
"""
tools/generate_bela_recica_page.py — /bela-recica/ »Bel božič na Rečici?« (21. 12. 2026)

Verjetnost snežne odeje na božično jutro (24., 25., 26. 12., ura 7) kot DELEŽ SCENARIJEV napovednih ansamblov Open-Meteo (ECMWF IFS 51 članov, GFS 31;
snow_depth ≥ 1 cm), za Rečico ob Savinji in štiri nižinske kraje; rahlo sneženje v zraku šteje tudi ICON (40 članov). Delež članov je približek verjetnosti, NI
umerjena verjetnost (ansambel ni preverjen na naših božičih) in NI uradna napoved. Mreža 0,25° ne razloči dolin in gora: za višine stran napoti na /vreme-v-gorah/,
/snegofili/ in crnivec.si. Zgodovina: ARSO arhiv snežne odeje (Gornji Grad 428 m, Luče) 2019–2025 in meritve postaje IREICA1 (samo zunanje; notranjih tu ni in ne smejo priti).

NAMENOMA NE UPORABLJA data/winter-snowpack.json: to je degree-day ocena, ki brez senzorja zaide (21. 12. 2026 je kazala 16 cm pri 366 m, ročna meritev 11. 12. pa 0 cm
in 18.–20. 12. je bilo +8 °C in 38 mm dežja). Stanje »zdaj« je zato prvi urni vnos ansambla.

Okno napovedi: od 14. do 26. 12. (potem 8-dnevni ansambel ne zajema več božiča); ostalo leto stran kaže samo arhiv (zgodovina božičev), brez klicev API-ja.
Teče v zima-forecast.yml (korak po /vreme-v-gorah/). Test: tools/test_bela_recica.py (brez omrežja).
"""
import datetime
import html as _html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "/bela-recica/"
ENSEMBLE = "https://ensemble-api.open-meteo.com/v1/ensemble"
UA = {"User-Agent": "meteorec-bela-recica", "Accept": "application/json"}

# (ime, širina, dolžina, višina m); Rečica = postaja IREICA1, ostali so nižinski kraji (mreža 0,25° ne razloči dolin)
PLACES = [("Rečica ob Savinji", seo.LAT, seo.LON), ("Velenje", 46.3592, 15.1100), ("Celje", 46.2364, 15.2675),
          ("Ljubljana", 46.0569, 14.5058), ("Maribor", 46.5547, 15.6459)]
DEPTH_MODELS = ("ecmwf_ifs025", "gfs025")           # imata snow_depth
SNOW_MODELS = ("ecmwf_ifs025", "gfs025", "icon_seamless")
MODEL_NAME = {"ecmwf_ifs025": "ECMWF", "gfs025": "GFS", "icon_seamless": "ICON"}
COVER_M = 0.01          # 1 cm snežne odeje
COVER_HOUR = 7          # »božično jutro«: ura 7 po lokalnem času
SNOWFALL_CM = 0.1       # dan s sneženjem: vsota ≥ 0,1 cm
WINDOW = (14, 26)       # dnevi decembra, ko stran kaže napoved
ARSO = [("1748", "Gornji Grad", 428), ("1749", "Luče", None)]
DAN = ["pon", "tor", "sre", "čet", "pet", "sob", "ned"]
DAN_PUN = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]
DAYS = (24, 25, 26)

# razredi verjetnosti: (zgornja meja, naslov, kratek opis, barva)
VERDICTS = [
    (0.05, "Zelen božič", "Skoraj noben scenarij ne napoveduje snežne odeje."),
    (0.25, "Bel božič malo verjeten", "Le manjši del scenarijev ima snežno odejo."),
    (0.50, "Bel božič možen", "Približno vsak tretji ali drugi scenarij ima snežno odejo."),
    (0.80, "Bel božič verjeten", "Večina scenarijev ima snežno odejo."),
    (1.01, "Bel božič skoraj gotov", "Skoraj vsi scenariji imajo snežno odejo."),
]


def esc(s):
    return _html.escape(str(s))


def mn(n, a, b, c, d):
    """Slovenski sklon po številu: 1 a, 2 b, 3–4 c, ostalo d."""
    r = int(n) % 100
    return a if r == 1 else b if r == 2 else c if r in (3, 4) else d


def today_lj():
    return datetime.datetime.now(ZoneInfo("Europe/Ljubljana")).date()


def pct(p):
    return "—" if p is None else f"{round(p * 100)} %"


def deg(v, d=0):
    """Temperatura po slogovnem vodniku: decimalna vejica, negativna z pomišljajem (–3), nikoli »-0«."""
    if v is None:
        return "—"
    r = round(v, d)
    s = f"{abs(r):.{d}f}".replace(".", ",")
    return ("–" + s) if r < 0 else s


def verdict(p):
    """(naslov, opis, indeks) za delež scenarijev; None = ni podatka."""
    if p is None:
        return ("Ni še v napovedi", "Ansambel ta dan še ne zajema.", -1)
    for i, (top, title, desc) in enumerate(VERDICTS):
        if p < top:
            return (title, desc, i)
    return (VERDICTS[-1][1], VERDICTS[-1][2], len(VERDICTS) - 1)


# ── Ansambel ─────────────────────────────────────────────────────────────────

def fetch_ens(lat, lon, model, tries=(0, 10, 30)):
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "models": model, "forecast_days": 10,
                                "hourly": "snowfall,snow_depth,temperature_2m", "timezone": "Europe/Ljubljana"})
    last = None
    for delay in tries:
        if delay:
            time.sleep(delay)
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{ENSEMBLE}?{q}", headers=UA), timeout=60) as r:
                return json.load(r)["hourly"]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as e:
            last = e
    raise last


def members(h, var):
    """Vse vrste člena: kontrolni tek (var) + var_memberNN."""
    out = []
    for k, v in h.items():
        if k == var or k.startswith(var + "_member"):
            out.append(v)
    return out


def pctile(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def day_idx(times, iso):
    return [i for i, t in enumerate(times) if t.startswith(iso)]


def analyze_place(by_model, year):
    """by_model = {model: hourly}. Vrne slovar po božičnih dnevih + stanje zdaj."""
    out = {"days": {}, "n_depth": 0, "n_snow": 0, "now_cm": None}
    for dd in DAYS:
        iso = f"{year}-12-{dd:02d}"
        cover, covered_n = 0, 0
        snow_any, snow_n = 0, 0
        tmin, tmax = [], []
        dots = []
        for model in SNOW_MODELS:
            h = by_model.get(model)
            if not h:
                continue
            times = h["time"]
            idx = day_idx(times, iso)
            if not idx:
                continue
            for arr in members(h, "snowfall"):
                vals = [arr[i] for i in idx if i < len(arr) and arr[i] is not None]
                if vals:
                    snow_n += 1
                    if sum(vals) >= SNOWFALL_CM:
                        snow_any += 1
            if model in DEPTH_MODELS:
                try:
                    i7 = times.index(f"{iso}T{COVER_HOUR:02d}:00")
                except ValueError:
                    i7 = None
                for arr in members(h, "snow_depth"):
                    v = arr[i7] if i7 is not None and i7 < len(arr) else None
                    if v is None:
                        continue
                    covered_n += 1
                    on = v >= COVER_M
                    cover += on
                    dots.append((model, on))
            if model == "ecmwf_ifs025":
                for arr in members(h, "temperature_2m"):
                    vals = [arr[i] for i in idx if i < len(arr) and arr[i] is not None]
                    if vals:
                        tmin.append(min(vals))
                        tmax.append(max(vals))
        out["days"][dd] = {
            "date": iso, "n_cover": covered_n, "cover": cover, "p_cover": (cover / covered_n) if covered_n else None,
            "n_snow": snow_n, "snow": snow_any, "p_snow": (snow_any / snow_n) if snow_n else None,
            "tmin": [pctile(tmin, .1), pctile(tmin, .5), pctile(tmin, .9)] if tmin else None,
            "tmax": [pctile(tmax, .1), pctile(tmax, .5), pctile(tmax, .9)] if tmax else None,
            "dots": dots,
        }
    # stanje zdaj: največja globina prvega urnega vnosa med člani (0 = brez snega)
    nows = []
    for model in DEPTH_MODELS:
        h = by_model.get(model)
        if h:
            for arr in members(h, "snow_depth"):
                if arr and arr[0] is not None:
                    nows.append(arr[0] * 100)
    if nows:
        out["now_cm"] = pctile(nows, .5)
    return out


def fan(by_model):
    """Percentili 10/50/90 temperature čez člane ECMWF po urah: [(čas, p10, p50, p90)]."""
    h = by_model.get("ecmwf_ifs025")
    if not h:
        return []
    arrs = members(h, "temperature_2m")
    out = []
    for i, t in enumerate(h["time"]):
        vals = [a[i] for a in arrs if i < len(a) and a[i] is not None]
        if vals:
            out.append((t, pctile(vals, .1), pctile(vals, .5), pctile(vals, .9)))
    return out


# ── Zgodovina ────────────────────────────────────────────────────────────────

def load_arso(station_id):
    p = os.path.join(ROOT, "data", "arso-sneg-postaje", f"daily-{station_id}.json")
    try:
        rows = json.load(open(p, encoding="utf-8"))["days"]
    except (OSError, json.JSONDecodeError, KeyError):
        return {}
    return {r[0]: r[1] for r in rows}


def history_years(today):
    """Leta, katerih božič je mimo in imajo podatke ARSO (od 2019)."""
    last = today.year if (today.month, today.day) > (12, 26) else today.year - 1
    return list(range(2019, last + 1))


def build_history(today):
    """[{year, arso:{id:{24,25,26}}, station:{24,25,26: (tmin,tmax,dez)}}] od najnovejšega."""
    arso = {sid: load_arso(sid) for sid, _, _ in ARSO}
    try:
        hist = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        hist = {}
    rows = []
    for y in history_years(today):
        r = {"year": y, "arso": {}, "station": {}}
        for sid, _, _ in ARSO:
            r["arso"][sid] = {dd: arso[sid].get(f"{y}-12-{dd:02d}") for dd in DAYS}
        for dd in DAYS:
            d = hist.get(f"{y}-12-{dd:02d}")
            if d:
                r["station"][dd] = (d.get("tempLow"), d.get("tempHigh"), d.get("precipTotal"))
        rows.append(r)
    return rows


def tally(rows, sid, dd=25):
    """(božiči s ≥ 1 cm, božiči z vsaj eno meritvijo)."""
    vals = [r["arso"][sid].get(dd) for r in rows]
    vals = [v for v in vals if v is not None]
    return sum(1 for v in vals if v >= 1), len(vals)


# ── Izris ────────────────────────────────────────────────────────────────────

CSS = """<style>
.br-viz{--br-surface:#0e1624;--br-ink:var(--text,#e8edf5);--br-ink2:var(--muted,#9aa7bb);--br-grid:rgba(255,255,255,.1);
  --br-snow:#7dd3fc;--br-snow2:#38bdf8;--br-green:#34d399;--br-warm:#fb923c;--br-off:rgba(255,255,255,.13)}
[data-theme="light"] .br-viz{--br-surface:#ffffff;--br-grid:rgba(0,0,0,.12);--br-snow:#0284c7;--br-snow2:#0369a1;--br-green:#059669;--br-warm:#ea580c;--br-off:rgba(0,0,0,.12)}
.br-hero{display:grid;grid-template-columns:minmax(210px,290px) 1fr;gap:1.4rem;align-items:center;margin:1rem 0 1.4rem;padding:1.3rem 1.4rem;
  border:1px solid var(--br-grid);border-radius:18px;
  background:radial-gradient(120% 140% at 0% 0%,color-mix(in srgb,var(--c) 22%,transparent),transparent 62%),var(--br-surface)}
.br-ring{width:100%;height:auto;display:block}
.br-k{font-family:'JetBrains Mono',monospace;font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;color:var(--br-ink2)}
.br-v{font-size:2.2rem;font-weight:800;line-height:1.1;color:var(--c);margin:.15rem 0 .35rem}
.br-p{margin:.25rem 0;color:var(--br-ink);font-size:1rem}
.br-chips{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.7rem}
.br-chip{padding:.3rem .65rem;border-radius:999px;font-size:.8rem;border:1px solid var(--br-grid);color:var(--br-ink)}
.br-days{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.8rem;margin:1rem 0 1.4rem}
.br-day{border:1px solid var(--br-grid);border-top:4px solid var(--c);border-radius:14px;padding:.85rem .95rem;background:var(--br-surface)}
.br-day h3{margin:0;font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;color:var(--br-ink2)}
.br-day .br-big{font-size:2.1rem;font-weight:800;color:var(--c);line-height:1.1;margin:.2rem 0}
.br-day .br-sm{font-size:.82rem;color:var(--br-ink2);margin:.15rem 0}
.br-dots{width:100%;height:auto;display:block;margin:.5rem 0 .2rem}
.br-card{border:1px solid var(--br-grid);border-radius:14px;padding:1rem 1.1rem;background:var(--br-surface);margin:1rem 0 1.6rem}
.br-svg{width:100%;height:auto;display:block}
.br-svg text{font-family:inherit}
.br-leg{display:flex;flex-wrap:wrap;gap:.5rem 1rem;margin-top:.5rem;font-size:.78rem;color:var(--br-ink2)}
.br-leg span{display:inline-flex;align-items:center;gap:.35rem}
.br-leg i{display:inline-block;width:14px;height:8px;border-radius:2px}
.br-tiles{display:grid;grid-template-columns:minmax(120px,1.4fr) repeat(3,minmax(0,1fr));gap:4px;font-size:.88rem}
.br-tiles div{padding:.5rem .6rem;border-radius:8px;background:var(--br-off);color:var(--br-ink);text-align:center;font-weight:700}
.br-tiles .br-h{background:none;color:var(--br-ink2);font-weight:600;font-size:.78rem}
.br-tiles .br-n{text-align:left;font-weight:600;background:none}
@media (max-width:640px){.br-hero{grid-template-columns:1fr}.br-days{grid-template-columns:1fr}.br-v{font-size:1.8rem}}
</style>"""


def ring_svg(p, color, label):
    """Obroč 0–100 %: delež scenarijev s snežno odejo; sredina = odstotek."""
    r, cx, cy = 80, 110, 110
    circ = 2 * math.pi * r
    val = 0 if p is None else max(0, min(1, p))
    arc = circ * val
    # snežinka v središču
    fy = cy - 40
    flake = "".join(f'<line x1="{cx}" y1="{fy - 13}" x2="{cx}" y2="{fy + 13}" stroke="{color}" stroke-width="2.6" stroke-linecap="round" '
                    f'transform="rotate({a} {cx} {fy})"/>' for a in (0, 60, 120))
    return (f'<svg class="br-ring" viewBox="0 0 220 220" role="img" aria-label="{esc(label)}">'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="var(--br-off)" stroke-width="16"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="16" stroke-linecap="round" '
            f'stroke-dasharray="{arc:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>'
            f'{flake}'
            f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" font-size="40" font-weight="800" fill="var(--br-ink)">{esc(pct(p))}</text>'
            f'<text x="{cx}" y="{cy + 38}" text-anchor="middle" font-size="11" fill="var(--br-ink2)">snežna odeja ≥ 1 cm</text>'
            f'</svg>')


def dots_svg(dots, color):
    """Matrika 82 pik: ena pika = en scenarij; polna = ima snežno odejo ≥ 1 cm ob 7. uri."""
    cols = 10
    n = len(dots)
    rows = max(1, math.ceil(n / cols))
    w, step = 200, 20
    h = rows * step
    out = [f'<svg class="br-dots" viewBox="0 0 {w} {h}" role="img" aria-label="{sum(1 for _, o in dots if o)} od {n} scenarijev ima snežno odejo">']
    for i, (_, on) in enumerate(dots):
        x, y = (i % cols) * step + 10, (i // cols) * step + 10
        if on:
            out.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="{color}"/>')
        else:
            out.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="none" stroke="var(--br-off)" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def fan_svg(series, year):
    """Temperatura 10.–90. percentil in mediana (ECMWF), 24.–26. 12. poudarjeni, črta 0 °C."""
    if len(series) < 24:
        return ""
    W, H, L, R, T, B = 680, 270, 40, 14, 22, 34
    vals = [v for _, a, _, c in series for v in (a, c)]
    lo, hi = math.floor(min(vals + [0]) - 1), math.ceil(max(vals + [0]) + 1)
    n = len(series)

    def x(i):
        return L + i / (n - 1) * (W - L - R)

    def y(v):
        return T + (hi - v) / (hi - lo) * (H - T - B)

    out = [f'<svg class="br-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Temperatura zraka na Rečici v prihodnjih dneh: razpon in mediana ansambla ECMWF">']
    # poudarjeni božični dnevi
    day_first = {}
    for i, (t, *_) in enumerate(series):
        day_first.setdefault(t[:10], i)
    isos = list(day_first)
    for k, iso in enumerate(isos):
        i0 = day_first[iso]
        i1 = day_first[isos[k + 1]] if k + 1 < len(isos) else n - 1
        d = datetime.date.fromisoformat(iso)
        xmid = (x(i0) + x(i1)) / 2
        if d.month == 12 and d.day in DAYS and d.year == year:
            out.append(f'<rect x="{x(i0):.1f}" y="{T}" width="{x(i1) - x(i0):.1f}" height="{H - T - B}" fill="var(--br-snow)" opacity=".13"/>')
        weight = ' font-weight="800"' if (d.day in DAYS and d.month == 12) else ""
        out.append(f'<text x="{xmid:.1f}" y="{H - 10}" text-anchor="middle" font-size="10.5" fill="var(--br-ink2)"{weight}>{DAN[d.weekday()]} {d.day}.</text>')
    # mreža
    for v in range(lo, hi + 1):
        if v % 5 == 0 and v != 0:
            out.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{W - R}" y2="{y(v):.1f}" stroke="var(--br-grid)" stroke-width=".7"/>')
            out.append(f'<text x="{L - 6}" y="{y(v) + 3:.1f}" text-anchor="end" font-size="10" fill="var(--br-ink2)">{v}°</text>')
    out.append(f'<line x1="{L}" y1="{y(0):.1f}" x2="{W - R}" y2="{y(0):.1f}" stroke="var(--br-snow)" stroke-width="1.4" stroke-dasharray="5 4"/>')
    out.append(f'<text x="{L - 6}" y="{y(0) + 3:.1f}" text-anchor="end" font-size="10.5" font-weight="700" fill="var(--br-snow)">0°</text>')
    # pas in mediana
    top = " ".join(f"{x(i):.1f},{y(c):.1f}" for i, (_, a, b, c) in enumerate(series))
    bot = " ".join(f"{x(i):.1f},{y(a):.1f}" for i, (_, a, b, c) in reversed(list(enumerate(series))))
    out.append(f'<polygon points="{top} {bot}" fill="var(--br-warm)" opacity=".22"/>')
    out.append('<polyline fill="none" stroke="var(--br-warm)" stroke-width="2.4" stroke-linejoin="round" points="'
               + " ".join(f"{x(i):.1f},{y(b):.1f}" for i, (_, a, b, c) in enumerate(series)) + '"/>')
    out.append("</svg>")
    return "".join(out)


def history_svg(rows, now_cm):
    """Višina snežne odeje na božič (25. 12.) po letih: Gornji Grad in Luče; zadnji stolpec = napoved za letos
    (now_cm je tu delež scenarijev s snežno odejo 25. 12., ne centimetri; None = arhiv brez napovedi)."""
    if not rows:
        return ""
    cats = [r["year"] for r in sorted(rows, key=lambda r: r["year"])]
    series = {sid: [next(r for r in rows if r["year"] == y)["arso"][sid].get(25) for y in cats] for sid, _, _ in ARSO}
    vmax = max([v for s in series.values() for v in s if v is not None] + [5])
    W, H, L, R, T, B = 680, 250, 40, 14, 22, 34
    nn = len(cats) + 1
    cw = (W - L - R) / nn

    def y(v):
        return T + (1 - v / vmax) * (H - T - B)

    out = [f'<svg class="br-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Višina snežne odeje na božič po letih v Gornjem Gradu in Lučah">']
    for v in range(0, int(vmax) + 1):
        if v % max(1, round(vmax / 4)) == 0:
            out.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{W - R}" y2="{y(v):.1f}" stroke="var(--br-grid)" stroke-width=".7"/>'
                       f'<text x="{L - 6}" y="{y(v) + 3:.1f}" text-anchor="end" font-size="10" fill="var(--br-ink2)">{v}</text>')
    cols = ["var(--br-snow2)", "var(--br-warm)"]
    for k, cat in enumerate(cats + ["letos"]):
        x0 = L + k * cw
        for j, (sid, _, _) in enumerate(ARSO):
            if cat == "letos":
                continue
            v = series[sid][k]
            bx = x0 + cw * (.16 + .34 * j)
            bw = cw * .3
            if v is None:
                out.append(f'<text x="{bx + bw / 2:.1f}" y="{y(0) - 4:.1f}" text-anchor="middle" font-size="9" fill="var(--br-ink2)">?</text>')
                continue
            h = max(2, y(0) - y(v)) if v > 0 else 2
            out.append(f'<rect x="{bx:.1f}" y="{y(0) - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{cols[j]}" opacity="{1 if v > 0 else .35}"/>')
            if v > 0:
                out.append(f'<text x="{bx + bw / 2:.1f}" y="{y(0) - h - 4:.1f}" text-anchor="middle" font-size="10" font-weight="700" '
                           f'fill="var(--br-ink)">{seo.num(v, 0)}</text>')
        if cat == "letos":
            if now_cm is not None:
                out.append(f'<text x="{x0 + cw / 2:.1f}" y="{y(0) - 28:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--br-ink)">{esc(pct(now_cm))}</text>'
                           f'<text x="{x0 + cw / 2:.1f}" y="{y(0) - 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--br-ink2)">napoved</text>')
        out.append(f'<text x="{x0 + cw / 2:.1f}" y="{H - 10}" text-anchor="middle" font-size="11" fill="var(--br-ink2)">{cat}</text>')
    out.append("</svg>")
    return "".join(out)


def hist_table(rows):
    head = "<tr><th>Leto</th>" + "".join(f"<th>{n} 25. 12.</th>" for _, n, _ in ARSO) + "<th>Rečica 24.–26. 12.</th></tr>"
    body = []
    for r in sorted(rows, key=lambda r: -r["year"]):
        cells = [f"<th>{r['year']}</th>"]
        for sid, _, _ in ARSO:
            v = r["arso"][sid].get(25)
            cells.append(f"<td>{'ni podatka' if v is None else seo.num(v, 0) + ' cm'}</td>")
        st = r["station"]
        if st:
            lows = [s[0] for s in st.values() if s[0] is not None]
            highs = [s[1] for s in st.values() if s[1] is not None]
            rain = sum(s[2] or 0 for s in st.values())
            txt = (f"od {deg(min(lows))} do {deg(max(highs))} °C, padavine {seo.num(rain, 1)} mm" if lows and highs else "ni podatka")
        else:
            txt = "ni podatka"
        cells.append(f"<td>{txt}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return ('<div class="table-scroll" tabindex="0"><table class="stats">' + head + "".join(body) + "</table></div>")


# ── Stran ────────────────────────────────────────────────────────────────────

FAQ = [
    ("Kaj pomeni »bel božič«?", "Pri nas ga štejemo kot vsaj 1 cm snežne odeje zjutraj ob 7. uri na božični dan ali dan pred njim in po njem. Natančne uradne definicije za Rečico ni; ARSO ima svojo klimatologijo za večje kraje."),
    ("Od kod je verjetnost?", "Open-Meteo objavlja napovedne ansamble: isti model se požene večkrat z rahlo spremenjenimi začetnimi pogoji. Štejemo, v koliko od 82 scenarijev (ECMWF 51, GFS 31) je ob 7. uri vsaj 1 cm snega. Ta delež je približek verjetnosti, ni umerjena verjetnost in ni uradna napoved."),
    ("Zakaj se napoved spreminja?", "Do božiča je še nekaj dni; ansambli se osvežijo vsakih nekaj ur. Manjša kot je razlika med scenariji, bolj zanesljiv je izid. Za dneve čez pet do šest dni naprej je negotovost velika."),
    ("Ali bo sneg v hribih, če ga v dolini ni?", "Pogosto da. Mreža modela je 0,25° (približno 20 km) in ne loči dolin od gora, zato ta stran velja za nižine. Za Golte in vrhove glejte Vreme v gorah, za Alpe Snegofili, za Črnivec crnivec.si."),
    ("Zakaj niste uporabili lastne ocene snežne odeje?", "Postaja IREICA1 snega ne meri. Lastna računska ocena brez senzorja čez zimo zaide; 11. 12. je ročna meritev na Rečici kazala 0 cm, zato jo za to stran ne uporabljamo. Stanje zdaj je prvi urni vnos ansambla."),
    ("Zakaj so v zgodovini podatki iz Gornjega Grada in Luč?", "Ti postaji ARSO imata arhiv višine snežne odeje in sta najbližji dolinski postaji. Gornji Grad leži na 428 m, Rečica na 366 m; sedem božičev je premalo za klimatologijo, zato je to vzorec, ne pravilo."),
]


def day_label(year, dd):
    d = datetime.date(year, 12, dd)
    return f"{DAN_PUN[d.weekday()].capitalize()}, {dd}. 12."


def hero_forecast(res, year):
    d25 = res["days"][25]
    title, desc, i = verdict(d25["p_cover"])
    color = "var(--br-green)" if i <= 0 else "var(--br-snow)"
    if d25["tmin"] and d25["tmax"]:
        tt = (f"Pričakovana temperatura na božič: najnižja {deg(d25['tmin'][1])} °C, najvišja {deg(d25['tmax'][1])} °C "
              f"(razpon scenarijev od {deg(d25['tmin'][0])} do {deg(d25['tmax'][2])} °C).")
    else:
        tt = ""
    n = d25["n_cover"]
    scen = (f"{d25['cover']} od {n} {mn(n, 'scenarija', 'scenarijev', 'scenarijev', 'scenarijev')} ima ob 7. uri snežno odejo.") if n else "Ansambel božiča še ne zajema."
    now = res["now_cm"]
    now_txt = ("Zdaj model na Rečici snežne odeje ne vidi." if (now is not None and now < 1) else
               f"Zdaj ima model na Rečici približno {seo.num(now, 0)} cm snega." if now is not None else "")
    now_chip = "ni" if (now is not None and now < 1) else (seo.num(now, 0) + " cm") if now is not None else "ni podatka"
    chips = [f"snežna odeja zdaj: {now_chip}", f"rahlo sneženje 25. 12.: {pct(d25['p_snow'])} scenarijev"]
    return (f'  <div class="br-hero" style="--c:{color}">\n    {ring_svg(d25["p_cover"], color, f"Verjetnost snežne odeje na božič: {pct(d25['p_cover'])}")}\n'
            f'    <div><div class="br-k">Božič {year} · Rečica ob Savinji</div><div class="br-v">{esc(title)}</div>'
            f'<p class="br-p">{esc(scen)} {esc(desc)}</p><p class="br-p">{esc(tt)} {esc(now_txt)}</p>'
            f'<div class="br-chips">' + "".join(f'<span class="br-chip">{esc(c)}</span>' for c in chips[:2]) + '</div></div>\n  </div>')


def day_cards(res, year):
    out = []
    for dd in DAYS:
        d = res["days"][dd]
        title, _, i = verdict(d["p_cover"])
        color = "var(--br-green)" if i <= 0 else "var(--br-snow)"
        tt = (f'<p class="br-sm">Najnižja {deg(d["tmin"][1])} °C, najvišja {deg(d["tmax"][1])} °C</p>' if d["tmin"] and d["tmax"] else "")
        n = d["n_cover"]
        out.append(f'    <div class="br-day" style="--c:{color}"><h3>{esc(day_label(year, dd))}</h3>'
                   f'<div class="br-big">{esc(pct(d["p_cover"]))}</div><p class="br-sm">{esc(title)}</p>'
                   f'{dots_svg(d["dots"], color) if d["dots"] else ""}'
                   f'<p class="br-sm">{d["cover"]} od {n} scenarijev ima snežno odejo ob 7. uri.</p>{tt}'
                   f'<p class="br-sm">Rahlo sneženje čez dan: {esc(pct(d["p_snow"]))} scenarijev.</p></div>')
    return '  <div class="br-days">\n' + "\n".join(out) + "\n  </div>"


def places_tiles(places_res):
    head = '<div class="br-tiles"><div class="br-h"></div>' + "".join(f'<div class="br-h">{dd}. 12.</div>' for dd in DAYS)
    rows = []
    for name, res in places_res:
        cells = [f'<div class="br-n">{esc(name)}</div>']
        for dd in DAYS:
            p = res["days"][dd]["p_cover"]
            a = 0 if p is None else round(p * 70)
            cells.append(f'<div style="background:color-mix(in srgb,var(--br-snow) {a}%,var(--br-off))" title="{esc(name)}, {dd}. 12.: {esc(pct(p))}">{esc(pct(p))}</div>')
        rows.append("".join(cells))
    return head + "".join(rows) + "</div>"


def build_forecast_body(places_res, series, rows, year, today):
    res = places_res[0][1]
    hist_note = []
    for sid, name, alt in ARSO:
        k, n = tally(rows, sid)
        if n:
            hist_note.append(f"{name}{' (' + str(alt) + ' m)' if alt else ''}: {k} od {n} {mn(n, 'božiča', 'božičev', 'božičev', 'božičev')}")
    hist_line = ("Na božič (25. 12.) je bilo vsaj 1 cm snežne odeje: " + "; ".join(hist_note) + ".") if hist_note else ""
    return f'''{seo.crumbs_html([("Meteorec", "/"), ("Bel božič", None)])}
{seo.stn_badge()}
  <h1 class="page-title">Bel božič na Rečici?</h1>
  <p class="post-meta">Verjetnost snežne odeje 24., 25. in 26. 12. · ansambli ECMWF in GFS (Open-Meteo) · posodobljeno {today.day}. {today.month}. {today.year}</p>
<div class="br-viz">
{hero_forecast(res, year)}
  <p class="muted-note"><strong>Modelski približek, ne uradna napoved.</strong> Delež scenarijev ni umerjena verjetnost; ansambel ni preverjen na naših božičih. Za Golte in vrhove glejte <a href="/vreme-v-gorah/">Vreme v gorah</a>.</p>
  <h2>Tri božične jutra</h2>
  <p class="archive-intro">Vsaka pika je en napovedni scenarij (51 ECMWF + 31 GFS). Polna pika pomeni, da ima ob 7. uri na Rečici vsaj 1 cm snežne odeje.</p>
{day_cards(res, year)}
  <h2>Temperatura v prihodnjih dneh</h2>
  <p class="archive-intro">Mediana in razpon 10.–90. percentila ansambla ECMWF za Rečico. Pod črto 0 °C lahko sneg obleži, nad njo se tali.</p>
  <div class="br-card">{fan_svg(series, year)}
    <div class="br-leg"><span><i style="background:var(--br-warm)"></i>mediana</span><span><i style="background:var(--br-warm);opacity:.4"></i>razpon 10.–90. percentila</span><span><i style="background:var(--br-snow);opacity:.4"></i>24., 25. in 26. december</span></div>
  </div>
  <h2>Po nižinah Slovenije</h2>
  <p class="archive-intro">Isti izračun za nekaj krajev. Mreža modela je gruba, zato so razlike med bližnjimi kraji majhne.</p>
  <div class="br-card">{places_tiles(places_res)}</div>
  <h2>Kako je bilo prejšnja leta</h2>
  <p class="archive-intro">{esc(hist_line)} Rečica snega ne meri, zato sta prikazani najbližji dolinski postaji ARSO; spodaj je še, kakšno vreme je izmerila postaja IREICA1.</p>
  <div class="br-card">{history_svg(rows, res["days"][25]["p_cover"])}
    <div class="br-leg"><span><i style="background:var(--br-snow2)"></i>Gornji Grad (428 m)</span><span><i style="background:var(--br-warm)"></i>Luče</span><span>višina snežne odeje 25. 12. v cm</span></div>
  </div>
  {hist_table(rows)}
  <p class="muted-note">Vir snežne odeje: Agencija Republike Slovenije za okolje (ARSO), arhiv meritev. Vir napovedi: Open-Meteo, ansambli ECMWF IFS, NCEP GFS in DWD ICON. Postaja IREICA1: samo zunanje meritve.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
''' + "\n".join(f"    <details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in FAQ) + '''
  </div>
  <div class="card" style="margin-bottom:1rem">
    <div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/bozicek/" class="mtn-avk-link">Božiček nad Slovenijo →</a><a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Božični časovni stroj (od 1961) →</a>
      <a href="/zima/meja-snezenja/" class="mtn-avk-link">Meja sneženja →</a>
      <a href="/zima/snezna-karta/" class="mtn-avk-link">Snežna karta →</a>
      <a href="/vreme-v-gorah/" class="mtn-avk-link">Vreme v gorah →</a>
      <a href="/snegofili/" class="mtn-avk-link">Snegofili →</a>
      <a href="https://crnivec.si/" class="mtn-avk-link" target="_blank" rel="noopener">Črnivec →</a>
    </div>
  </div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
</div>'''


def build_archive_body(rows, today):
    notes = []
    for sid, name, alt in ARSO:
        k, n = tally(rows, sid)
        if n:
            notes.append(f"{name}: {k} od {n}")
    line = ("Na božič (25. 12.) je bilo vsaj 1 cm snežne odeje (" + "; ".join(notes) + " božičev).") if notes else ""
    return f'''{seo.crumbs_html([("Meteorec", "/"), ("Bel božič", None)])}
{seo.stn_badge()}
  <h1 class="page-title">Bel božič na Rečici?</h1>
  <p class="post-meta">Zgodovina božičev v Zgornji Savinjski dolini · napoved verjetnosti snega je tu od 14. do 26. decembra</p>
<div class="br-viz">
  <p class="archive-intro"><strong>Napoved za božič se na tej strani pojavi 14. decembra.</strong> Do takrat je tu pregled preteklih božičev. {esc(line)}</p>
  <div class="br-card">{history_svg(rows, None)}
    <div class="br-leg"><span><i style="background:var(--br-snow2)"></i>Gornji Grad (428 m)</span><span><i style="background:var(--br-warm)"></i>Luče</span><span>višina snežne odeje 25. 12. v cm</span></div>
  </div>
  {hist_table(rows)}
  <p class="muted-note">Vir snežne odeje: Agencija Republike Slovenije za okolje (ARSO), arhiv meritev. Postaja IREICA1: samo zunanje meritve; sneg na Rečici ne merimo.</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/bozicek/" class="mtn-avk-link">Božiček nad Slovenijo →</a><a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Božični časovni stroj (od 1961) →</a><a href="/zima/" class="mtn-avk-link">Zima →</a><a href="/zima/snezna-karta/" class="mtn-avk-link">Snežna karta →</a>
      <a href="/vreme-v-gorah/" class="mtn-avk-link">Vreme v gorah →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
</div>'''


def page(body, title, desc, today):
    schema = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published="2026-12-21", date_modified=today.isoformat()),
        seo.crumbs_schema([("Meteorec", "/"), ("Bel božič", None)]),
        seo.faq_schema(FAQ),
    ]) + "\n" + CSS
    return seo.page_shell(title, desc, URL, schema, body)


# ── Napoved v članku o belem božiču ──────────────────────────────────────────

ARTICLE = os.path.join(ROOT, "blog", "bela-bozic-zgornja-savinjska-dolina-1027.html")
ART_RE = re.compile(r"(<!-- bozic-napoved:start[^>]*-->\n).*?([ \t]*<!-- bozic-napoved:end -->)", re.S)


def article_block(places_res, year, today):
    """Napoved za vrh članka: poved in tabela po krajih. Brez podatka za 25. 12. vrne None."""
    p25 = [(n, r["days"][25]["p_cover"]) for n, r in places_res if r["days"][25]["p_cover"] is not None]
    if not p25:
        return None
    lo, hi = min(p for _, p in p25), max(p for _, p in p25)
    if hi < 0.05:
        s = "Po nižinah bel božič ni verjeten."
    elif lo >= 0.5:
        s = "Po nižinah je bel božič verjeten."
    elif hi < 0.25:
        s = "Po nižinah je bel božič malo verjeten."
    else:
        s = "Po nižinah je bel božič možen, ni pa zanesljiv."
    rng = pct(hi) if pct(lo) == pct(hi) else f"od {round(lo * 100)} do {pct(hi)}"
    d = places_res[0][1]["days"][25]
    temp = (f" Na Rečici ob Savinji kaže na božič od {deg(d['tmin'][1])} do {deg(d['tmax'][1])} °C." if d["tmin"] and d["tmax"] else "")
    rows = "".join(f"<tr><td>{esc(n)}</td>" + "".join(f"<td>{esc(pct(r['days'][dd]['p_cover']))}</td>" for dd in DAYS) + "</tr>"
                   for n, r in places_res)
    return (f'    <h2 id="napoved">Bo na božič {year} sneg?</h2>\n'
            f"    <p><strong>{s}</strong> Vsaj 1 cm snežne odeje ima na božično jutro {rng} napovednih scenarijev v petih krajih spodaj.{temp}</p>\n"
            '<div class="zt" tabindex="0" role="region" aria-label="Verjetnost snežne odeje po krajih"><table style="min-width:0"><thead><tr><th>Kraj</th>'
            + "".join(f"<th>{dd}. 12.</th>" for dd in DAYS) + f"</tr></thead><tbody>{rows}</tbody></table></div>\n"
            f'<p class="zt-note">V tabeli je delež scenarijev s snežno odejo ob 7. uri. Osveženo {today.day}. {today.month}. {today.year}. Ansambla ECMWF in GFS (Open-Meteo). To je modelski približek za nižine, ne uradna napoved. '
            'Podrobno za Rečico: <a href="/bela-recica/" style="color:var(--blue)">Bel božič na Rečici</a>. Za gore: <a href="/snegofili/" style="color:var(--blue)">Snegofili</a>.</p>\n')


def article_archive():
    return ('    <p id="napoved"><strong>Napoved za božič je tu od 14. do 26. decembra.</strong> Zunaj tega obdobja ostane pregled prejšnjih let; '
            'za sneg v vašem kraju od leta 1961 glejte <a href="/bozicni-casovni-stroj/" style="color:var(--blue)">Božični časovni stroj</a>.</p>\n')


def patch_article(html, block, today=None):
    """Zamenja blok; `today` (samo ob napovedi) osveži tudi dateModified."""
    if not block or not ART_RE.search(html):
        return html
    out = ART_RE.sub(lambda m: m.group(1) + block + m.group(2), html, count=1)
    if today and out != html:
        out = re.sub(r'("dateModified": *")[^"]*', lambda m: m.group(1) + today.isoformat(), out, count=1)
    return out


def update_article(block, today=None):
    if not os.path.exists(ARTICLE):
        return
    old = open(ARTICLE, encoding="utf-8").read()
    new = patch_article(old, block, today)
    if new != old:
        with open(ARTICLE, "w", encoding="utf-8") as f:
            f.write(new)
        print("  → članek o belem božiču: napoved osvežena")


def main():
    today = today_lj()
    rows = build_history(today)
    in_window = today.month == 12 and WINDOW[0] <= today.day <= WINDOW[1]
    if in_window:
        year = today.year
        title = "Bel božič na Rečici? Verjetnost snega 2026"[:60]
        desc = ("Bo na Rečici ob Savinji na božič sneg? Verjetnost snežne odeje 24., 25. in 26. decembra iz napovednih ansamblov ECMWF in GFS, "
                "primerjava s prejšnjimi božiči.")
        by_place = []
        for name, lat, lon in PLACES:
            by_model = {}
            for model in SNOW_MODELS:
                try:
                    by_model[model] = fetch_ens(lat, lon, model)
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as e:
                    print(f"  ! {name}/{model}: {e}", file=sys.stderr)
            by_place.append((name, by_model))
        # Rečica mora imeti vsaj en model z globino; sicer stara stran ostane
        rec = by_place[0][1]
        if not any(m in rec for m in DEPTH_MODELS):
            print("✗ ansambel za Rečico ni dosegljiv, stran ostane kot je", file=sys.stderr)
            sys.exit(1)
        places_res = [(n, analyze_place(bm, year)) for n, bm in by_place if any(m in bm for m in DEPTH_MODELS)]
        series = fan(rec)
        body = build_forecast_body(places_res, series, rows, year, today)
        update_article(article_block(places_res, year, today), today)
    else:
        update_article(article_archive())
        title = "Bel božič na Rečici: zgodovina snega na božič"
        desc = "Kolikokrat je bilo na božič v Zgornji Savinjski dolini sneg? Višina snežne odeje po letih (ARSO) in vreme, ki ga je izmerila postaja na Rečici."
        body = build_archive_body(rows, today)
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("bela-recica/index.html", page(body, title, desc, today), force=True)
    print(f"  → bela-recica/index.html ({'napoved' if in_window else 'arhiv'})")


if __name__ == "__main__":
    main()
