#!/usr/bin/env python3
"""
tools/generate_weathernext_cards.py -- kartice za FB/IG ob objavi strani /weathernext/ (8. 12. 2026).

  kartica-1  NOVO: 15 dni po urah (pahljača temperature današnjega teka, Danes/Jutri)
  kartica-2  razpon članov po dnevih (koliko daleč naprej se napovedi da verjeti)
  kartica-3  preverba: tek izpred 15 dni proti meritvi IREICA1
  kartica-4  napaka napovedi dan prej proti ostalim AI modelom (data/test-napovedi.json, isti dnevi)
  zgodba     1080 × 1920, isto kot kartica 1

Številke so iz ISTIH funkcij kot stran (`generate_weathernext_page`: build_forward, daily, coverage,
load_verification) in iz `data/test-napovedi.json`; nič ni vtipkano. Kartice 1 in 2 nosita napoved današnjega
teka, zato veljata samo za dan objave: generator pade, če je tek starejši od 30 ur (poženi ga znova po novem
teku `wn3-log.yml`). Vsaka kartica ima oznako »eksperimentalno« in navedbo © Google LLC (docs/wn3-pogoji.md).
Notranjih meritev ne bere (samo zunanja temperatura postaje). Na FB/IG ne objavlja.

Izris: HTML + SVG, posnetek s Chromium (Playwright, globalni `require('playwright')`), pisava Inter (sistemska).

Usage:
    python3 tools/generate_weathernext_cards.py [--out-dir og] [--keep-html DIR]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_weathernext_page as g  # noqa: E402

ROOT = g.ROOT
TESTN = os.path.join(ROOT, "data", "test-napovedi.json")
PREFIX = "weathernext"
MAX_RUN_AGE_H = 30
NB = " "
MINUS = "−"

C_TEMP, C_PR, C_OBS = g.C_TEMP, g.C_PRECIP, g.C_OBS
C_MUTED = "#a9b6cc"
C_DIM = "#7f8ca3"


def num(x, d=1):
    """Decimalna vejica in pravi minus."""
    s = f"{x:.{d}f}".replace(".", ",")
    if s.startswith("-"):
        s = MINUS + s[1:]
    if s in (MINUS + "0", MINUS + "0,0"):
        s = s[1:]
    return s


def deg(x, d=0):
    return f"{num(x, d)}{NB}°C"


def dstr(d):
    return f"{d.day}.{NB}{d.month}."


# ── podatki ──────────────────────────────────────────────────────────────────────────────────────────────

def collect(now_utc=None):
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    today = now_utc.astimezone(g.TZ).date()
    d = json.load(open(g.DATA_PATH, encoding="utf-8"))
    if not g.wn3log.public_forecast():
        raise SystemExit("✗ javni prikaz napovedi WN3 je izklopljen (WN3_PUBLIC_FORECAST): kartic z napovedjo ni")
    f = d.get("forward")
    if not f:
        raise SystemExit("✗ data/wn3-page.json nima napovedi naprej")
    init = g.parse_utc(f["init"])
    age = (now_utc - init).total_seconds() / 3600
    if age > MAX_RUN_AGE_H:
        raise SystemExit(f"✗ tek {f['run']} je star {age:.0f} h (meja {MAX_RUN_AGE_H} h): kartice z napovedjo ne bi "
                         "veljale; počakaj na nov tek wn3-log.yml")
    fh, fs3, fdays, now_k = g.build_forward(f, today, now_utc)
    if len(fdays) < 14:
        raise SystemExit("✗ premalo dni napovedi naprej")

    hours = [h for h in g.build_hours(d) if h.get("t") is not None]
    s3 = g.build_step3(d)
    g.assert_past(hours, s3, d, today)
    hours, s3 = g.attach_obs(hours, s3, g.load_hourly_obs())
    pdays = [x for x in g.daily(hours, s3, g.load_daily_obs()) if x["obs_max"] is not None]
    cov, ncov = g.coverage(hours)
    if cov is None or ncov < 100:
        raise SystemExit("✗ premalo ur z meritvijo za preverbo")

    tn = json.load(open(TESTN, encoding="utf-8"))
    names = dict(tn["ai_models"], **tn["ai_reference"])
    r1 = tn["ai_results"]["1"]
    if "wn3_station_head" not in r1["models"]:
        raise SystemExit("✗ WN3 ni v primerjavi AI modelov (test-napovedi.json)")
    names["best_match"] = "Open-Meteo Best Match"
    ai = [(names[k], v["tmax"]["mae"], v["tmin"]["mae"], k == "wn3_station_head") for k, v in r1["models"].items()]
    return {
        "today": today, "init": init.astimezone(g.TZ), "run": f["run"], "fh": fh, "fdays": fdays, "now_k": now_k,
        "pinit": g.parse_utc(d["init"]).astimezone(g.TZ), "pdays": pdays, "cov": cov, "ncov": ncov,
        "ai": ai, "ai_n": r1["n"], "ai_first": tn["ai_first_date"],
    }


# ── grafi (SVG) ──────────────────────────────────────────────────────────────────────────────────────────

def _path(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def _band(xs, lo, hi):
    return _path(list(zip(xs, hi)) + list(zip(reversed(xs), reversed(lo)))) + " Z"


def fan_svg(S, w=940, h=430):
    """Pahljača temperature 15 dni: povprečje članov, pas 50 % in 80 %, ločnice dni, oznaka »zdaj«."""
    fh = S["fh"]
    pl, pr, pt, pb = 58, 14, 16, 44
    ts = [x for h in fh for x in (h["t10"], h["t90"]) if x is not None]
    lo, hi = min(ts) - 1, max(ts) + 1
    step = 5 if hi - lo > 14 else 2
    lo, hi = step * (lo // step), step * (-(-hi // step))
    n = len(fh)
    X = lambda k: pl + (w - pl - pr) * k / (n - 1)
    Y = lambda t: pt + (h - pt - pb) * (hi - t) / (hi - lo)
    xs = [X(k) for k in range(n)]
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">']
    t = lo
    while t <= hi + 1e-9:
        y = Y(t)
        strong = abs(t) < 1e-9
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="rgba(160,185,225,{.42 if strong else .13})" '
                   f'stroke-width="{2 if strong else 1}"/>')
        out.append(f'<text x="{pl - 12}" y="{y + 7:.1f}" text-anchor="end" class="ax">{num(t, 0)}°</text>')
        t += step
    # ločnice dni (polnoč) in oznake vsak drugi dan
    for k, hh in enumerate(fh):
        if hh["loc"].hour == 0 and k > 0:
            out.append(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{pt}" y2="{h - pb}" stroke="rgba(160,185,225,.09)"/>')
    seen = 0
    for k, hh in enumerate(fh):
        if hh["loc"].hour == 12:
            day = hh["loc"].date()
            rel = (day - S["today"]).days
            if rel % 2 == 0:
                lab = "danes" if rel == 0 else f"{day.day}.{day.month}."
                out.append(f'<text x="{X(k):.1f}" y="{h - 12}" text-anchor="middle" class="ax">{lab}</text>')
            seen += 1
    t10 = [hh["t10"] for hh in fh]
    t90 = [hh["t90"] for hh in fh]
    t25 = [hh.get("t25", hh["t10"]) for hh in fh]
    t75 = [hh.get("t75", hh["t90"]) for hh in fh]
    out.append(f'<path d="{_band(xs, [Y(v) for v in t10], [Y(v) for v in t90])}" fill="{C_TEMP}" fill-opacity=".17"/>')
    out.append(f'<path d="{_band(xs, [Y(v) for v in t25], [Y(v) for v in t75])}" fill="{C_TEMP}" fill-opacity=".3"/>')
    out.append(f'<path d="{_path([(x, Y(hh["t"])) for x, hh in zip(xs, fh)])}" fill="none" stroke="{C_TEMP}" '
               f'stroke-width="3" stroke-linejoin="round"/>')
    if S["now_k"] is not None:
        x = X(S["now_k"])
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{pt}" y2="{h - pb}" stroke="#fff" stroke-opacity=".55" '
                   f'stroke-dasharray="4 5" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def spread_svg(S, w=940, h=560):
    """Dnevni razpon: tanek stolpec = najnižja do najvišja ura pri 80 % članov, debel = povprečje članov."""
    days = S["fdays"]
    pl, pr, pt, pb = 58, 14, 18, 70
    lo = min(x["tlo"] for x in days) - 1
    hi = max(x["thi"] for x in days) + 1
    lo, hi = 5 * (lo // 5), 5 * (-(-hi // 5))
    n = len(days)
    cw = (w - pl - pr) / n
    X = lambda k: pl + cw * (k + .5)
    Y = lambda t: pt + (h - pt - pb) * (hi - t) / (hi - lo)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">']
    t = lo
    while t <= hi + 1e-9:
        y = Y(t)
        strong = abs(t) < 1e-9
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="rgba(160,185,225,{.42 if strong else .13})" '
                   f'stroke-width="{2 if strong else 1}"/>')
        out.append(f'<text x="{pl - 12}" y="{y + 7:.1f}" text-anchor="end" class="ax">{num(t, 0)}°</text>')
        t += 5
    for k, x in enumerate(days):
        cx = X(k)
        out.append(f'<rect x="{cx - 9:.1f}" y="{Y(x["thi"]):.1f}" width="18" height="{Y(x["tlo"]) - Y(x["thi"]):.1f}" '
                   f'rx="9" fill="{C_TEMP}" fill-opacity=".22"/>')
        out.append(f'<rect x="{cx - 5:.1f}" y="{Y(x["tmax"]):.1f}" width="10" height="{max(4, Y(x["tmin"]) - Y(x["tmax"])):.1f}" '
                   f'rx="5" fill="{C_TEMP}"/>')
        day = x["date"]
        lab = "danes" if x["rel"] == 0 else g.DNI[day.weekday()]
        out.append(f'<text x="{cx:.1f}" y="{h - 40}" text-anchor="middle" class="ax{" hi" if x["rel"] in (1, 9) else ""}">{lab}</text>')
        out.append(f'<text x="{cx:.1f}" y="{h - 12}" text-anchor="middle" class="ax sm">{day.day}.</text>')
    out.append("</svg>")
    return "".join(out)


def verif_svg(S, w=940, h=520):
    """Tek izpred 15 dni (dnevna najvišja in najnižja, povprečje članov) proti meritvi IREICA1 (bele pike)."""
    days = S["pdays"]
    pl, pr, pt, pb = 58, 14, 18, 52
    vals = [v for x in days for v in (x["thi"], x["tlo"], x["obs_max"], x["obs_min"])]
    lo, hi = min(vals) - 1, max(vals) + 1
    lo, hi = 2 * (lo // 2), 2 * (-(-hi // 2))
    n = len(days)
    cw = (w - pl - pr) / n
    X = lambda k: pl + cw * (k + .5)
    Y = lambda t: pt + (h - pt - pb) * (hi - t) / (hi - lo)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">']
    t = lo
    while t <= hi + 1e-9:
        y = Y(t)
        strong = abs(t) < 1e-9
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="rgba(160,185,225,{.42 if strong else .13})" '
                   f'stroke-width="{2 if strong else 1}"/>')
        out.append(f'<text x="{pl - 12}" y="{y + 7:.1f}" text-anchor="end" class="ax">{num(t, 0)}°</text>')
        t += 2
    for k, x in enumerate(days):
        cx = X(k)
        out.append(f'<rect x="{cx - 17:.1f}" y="{Y(x["thi"]):.1f}" width="34" height="{Y(x["tlo"]) - Y(x["thi"]):.1f}" '
                   f'rx="8" fill="{C_TEMP}" fill-opacity=".2"/>')
        out.append(f'<rect x="{cx - 9:.1f}" y="{Y(x["tmax"]):.1f}" width="18" height="{max(4, Y(x["tmin"]) - Y(x["tmax"])):.1f}" '
                   f'rx="6" fill="{C_TEMP}" fill-opacity=".85"/>')
        for v in (x["obs_max"], x["obs_min"]):
            out.append(f'<circle cx="{cx:.1f}" cy="{Y(v):.1f}" r="8" fill="{C_OBS}" stroke="#0b1424" stroke-width="3"/>')
        if k % 2 == 0:
            out.append(f'<text x="{cx:.1f}" y="{h - 14}" text-anchor="middle" class="ax">{x["date"].day}.{x["date"].month}.</text>')
    out.append("</svg>")
    return "".join(out)


def ai_bars(S):
    """Napaka dan prej po modelih (Tmax, razvrščeno), HTML vrstice; WN3 poudarjen."""
    rows = sorted(S["ai"], key=lambda r: r[1])
    top = max(r[1] for r in rows)
    out = []
    for name, mx, mn, me in rows:
        out.append(f'<div class="ab{" me" if me else ""}"><span class="an">{name}</span>'
                   f'<span class="at"><i style="width:{100 * mx / top:.1f}%"></i></span>'
                   f'<b>±{num(mx)}{NB}°C</b><em>{num(mn)}{NB}°C</em></div>')
    return "".join(out)


# ── HTML ─────────────────────────────────────────────────────────────────────────────────────────────────

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(W)dpx;height:%(H)dpx;overflow:hidden}
body{font-family:Inter,sans-serif;color:#eef2f8;font-variant-numeric:tabular-nums;
  background:radial-gradient(900px 520px at 8%% -6%%,rgba(51,140,237,.38),transparent 70%%),
   radial-gradient(700px 460px at 100%% 8%%,rgba(152,135,239,.30),transparent 70%%),
   radial-gradient(900px 500px at 55%% 112%%,rgba(231,102,36,.22),transparent 70%%),
   linear-gradient(180deg,#0e1a33,#0b1424 60%%);
  padding:56px 70px 52px;display:flex;flex-direction:column;position:relative}
body:after{content:"";position:absolute;inset:0;pointer-events:none;opacity:.55;
  background-image:radial-gradient(rgba(255,255,255,.09) 1.5px,transparent 1.5px);background-size:30px 30px;
  -webkit-mask-image:linear-gradient(180deg,#000,transparent 55%%)}
body>*{position:relative;z-index:1}
.top{display:flex;align-items:center;gap:20px}
.top img{width:76px;height:76px;border-radius:18px}
.brand b{display:block;font-size:36px;font-weight:800;letter-spacing:.02em}
.brand span{font-size:24px;color:#a9b6cc}
.new{margin-left:auto;background:linear-gradient(135deg,#ffd75e,#f5a524);color:#2a1a00;font-weight:900;font-size:26px;
  letter-spacing:.14em;padding:12px 24px;border-radius:999px;box-shadow:0 0 0 6px rgba(245,165,36,.18)}
.kick{margin-top:34px;font-size:26px;font-weight:600;color:#a9b6cc;letter-spacing:.04em;display:flex;align-items:center;gap:14px}
.gdot{display:inline-flex;gap:6px}.gdot i{width:12px;height:12px;border-radius:50%%;display:block}
h1{font-size:62px;line-height:1.04;font-weight:800;letter-spacing:-.02em;margin-top:16px}
h1 em{font-style:normal;color:#ff9a5c}
.lead{font-size:29px;line-height:1.35;color:#c9d3e4;margin-top:20px}
.pills{display:flex;gap:12px;margin-top:26px;flex-wrap:wrap}
.pills span{border:2px solid rgba(160,185,225,.26);border-radius:999px;padding:9px 20px;font-size:24px;font-weight:600;color:#dfe6f2}
.panel{margin-top:24px;background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:28px;padding:26px 24px 18px}
.ph{display:flex;justify-content:space-between;align-items:baseline;font-size:24px;color:#a9b6cc;margin:0 6px 12px}
.ph b{color:#eef2f8;font-weight:700}
.ax{font:500 22px Inter,sans-serif;fill:#a9b6cc}.ax.sm{font-size:19px;fill:#7f8ca3}.ax.hi{fill:#fff;font-weight:800}
.leg{display:flex;gap:26px;font-size:22px;color:#a9b6cc;margin:10px 6px 0;flex-wrap:wrap}
.leg i{display:inline-block;vertical-align:-3px;margin-right:9px}
.ln{width:30px;height:5px;border-radius:3px;background:%(T)s;vertical-align:5px!important}
.bd{width:26px;height:18px;border-radius:5px;background:%(T)s;opacity:.35}
.dt{width:18px;height:18px;border-radius:50%%;background:#eef2f8}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:22px}
.card{background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:24px;padding:20px 24px}
.card p{font-size:23px;color:#a9b6cc}.card p b{color:#fff;font-size:26px;margin-right:10px}
.card .t{font-size:54px;font-weight:800;margin-top:6px}.card .t span{color:#9fc6ff;font-weight:700;font-size:40px;margin-left:12px}
.big{display:flex;gap:56px;margin-top:22px}
.big div b{display:block;font-size:74px;font-weight:800;line-height:1;letter-spacing:-.02em}
.big div span{display:block;font-size:24px;color:#a9b6cc;margin-top:10px;line-height:1.3}
.c-or{color:#ff9a5c}.c-bl{color:#9fc6ff}
.ab{display:grid;grid-template-columns:310px 1fr 128px 92px;align-items:center;gap:16px;padding:13px 10px;border-radius:16px;font-size:25px}
.ab .an{color:#c9d3e4}.ab .at{height:18px;background:rgba(160,185,225,.10);border-radius:9px;overflow:hidden}
.ab .at i{display:block;height:100%%;background:#6b7a95;border-radius:9px}
.ab b{text-align:right;font-weight:700}.ab em{font-style:normal;text-align:right;color:#a9b6cc;font-size:23px}
.ab.me{background:rgba(231,102,36,.14);outline:2px solid rgba(231,102,36,.55)}
.ab.me .an{color:#fff;font-weight:800}.ab.me .at i{background:%(T)s}
.abh{display:grid;grid-template-columns:310px 1fr 128px 92px;gap:16px;padding:0 10px 8px;font-size:21px;color:#7f8ca3}
.abh span:nth-child(3),.abh span:nth-child(4){text-align:right}
.spacer{flex:1}
.verd{font-size:25px;line-height:1.4;color:#dfe6f2;margin:14px 10px 6px;padding-top:16px;border-top:2px solid rgba(160,185,225,.12)}
.an,.url,.kick,h1,.lead{font-variant-numeric:normal}
.foot{border-top:2px solid rgba(160,185,225,.14);padding-top:18px;margin-top:20px;display:flex;justify-content:space-between;align-items:flex-end;gap:24px}
.foot p{font-size:21px;line-height:1.4;color:#8f9cb3}
.foot p b{color:#ffcf70;font-weight:700}
.url{font-size:30px;font-weight:800;color:#fff;white-space:nowrap;background:rgba(51,140,237,.22);border:2px solid rgba(51,140,237,.6);
  padding:12px 22px;border-radius:16px}
"""

GDOTS = ('<span class="gdot"><i style="background:#4285f4"></i><i style="background:#ea4335"></i>'
         '<i style="background:#fbbc05"></i><i style="background:#34a853"></i></span>')
FOOT_EXP = ("<b>Eksperimentalni podatki</b>, niso validirani za rabo v praksi. Za opozorila velja ARSO.<br>"
            "Podatki: © Google LLC, WeatherNext 3. Izris in preverba: Meteorec, postaja IREICA1.")


def page(body, w=1080, h=1350, extra_css="", new=False):
    logo = "file://" + os.path.join(ROOT, "icon-512.png")
    css = CSS % {"W": w, "H": h, "T": C_TEMP}
    top = (f'<div class="top"><img src="{logo}" alt=""><div class="brand"><b>METEOREC</b>'
           f'<span>Rečica ob Savinji</span></div>'
           + ('<span class="new">NOVO</span>' if new else "") + "</div>")
    return (f'<!DOCTYPE html><html lang="sl"><head><meta charset="utf-8"><style>{css}{extra_css}</style></head>'
            f'<body>{body.replace("%%TOP%%", top)}</body></html>')


def foot(url="meteorec.si/weathernext"):
    return f'<div class="spacer"></div><div class="foot"><p>{FOOT_EXP}</p><span class="url">{url}</span></div>'


def day_card(x):
    lab = "Danes" if x["rel"] == 0 else "Jutri"
    return (f'<div class="card"><p><b>{lab}</b>{g.DNI[x["date"].weekday()]} {dstr(x["date"])}</p>'
            f'<div class="t">{num(x["tmax"], 0)}°<span>{num(x["tmin"], 0)}°</span></div></div>')


def card1(S, story=False):
    init = S["init"]
    cards = "".join(day_card(x) for x in S["fdays"] if x["rel"] in (0, 1))
    body = ('%%TOP%%'
            + f'<p class="kick">{GDOTS} Google DeepMind · WeatherNext 3</p>'
            + '<h1>Googlova AI napoved, <em>samo za Rečico</em></h1>'
            + f'<p class="lead">64 različic vremena za 15 dni naprej, po urah, na mreži 5 km. '
              f'Z{NB}razponom, ki pove, kako gotova je napoved.</p>'
            + (f'<div class="pills"><span>64 članov</span><span>15 dni</span><span>po urah</span><span>5 km</span></div>'
               if story else "")
            + f'<div class="panel"><div class="ph"><span><b>Temperatura, 15 dni</b> · tek {init.day}.{NB}{init.month}. '
              f'ob {init.hour}.{init.minute:02d}</span></div>{fan_svg(S, 940, 520 if story else 380)}'
              f'<div class="leg"><span><i class="ln"></i>povprečje članov</span><span><i class="bd"></i>80{NB}% članov</span>'
              f'<span><i class="ln" style="background:#fff;opacity:.6;height:3px"></i>zdaj</span></div></div>'
            + f'<div class="cards">{cards}</div>' + foot())
    return page(body, 1080, 1920 if story else 1350,
                (".kick{margin-top:60px}h1{font-size:80px}body{padding:190px 70px 250px}" if story
                 else ".kick{margin-top:40px}h1{font-size:72px}"), new=True)


def card2(S):
    fd = S["fdays"]
    d1 = next(x for x in fd if x["rel"] == 1)
    late = [x for x in fd if x["rel"] >= 7]
    wide = max(late, key=lambda x: x["spread"])
    body = ('%%TOP%%'
            + f'<p class="kick">{GDOTS} WeatherNext 3 · 64 različic</p>'
            + '<h1>Kako daleč <em>se napovedi da verjeti?</em></h1>'
            + '<p class="lead">Vsak član modela je svoja različica vremena. Ko se začnejo razhajati, je napoved manj gotova.</p>'
            + f'<div class="big"><div><b class="c-bl">{num(d1["spread"])}{NB}°C</b><span>razpon 80{NB}% članov jutri<br>'
              f'({g.DNI_DOLGO[d1["date"].weekday()]}, {dstr(d1["date"])})</span></div>'
              f'<div><b class="c-or">{num(wide["spread"])}{NB}°C</b><span>čez {wide["rel"]} dni<br>'
              f'({g.DNI_DOLGO[wide["date"].weekday()]}, {dstr(wide["date"])})</span></div></div>'
            + f'<div class="panel"><div class="ph"><span><b>Najnižja in najvišja po dnevih</b></span></div>{spread_svg(S, 940, 400)}'
              f'<div class="leg"><span><i class="bd" style="height:22px;width:16px;border-radius:8px"></i>80{NB}% članov</span>'
              f'<span><i class="ln" style="width:10px;height:22px;vertical-align:-4px!important"></i>povprečje članov</span></div></div>'
            + foot())
    return page(body)


def card3(S):
    p = S["pinit"]
    pd = S["pdays"]
    body = ('%%TOP%%'
            + f'<p class="kick">{GDOTS} Preverba · postaja IREICA1</p>'
            + f'<h1>Kaj je napovedal <em>pred 15{NB}dnevi</em></h1>'
            + f'<p class="lead">Tek z dne {dstr(p.date())} proti meritvam naše postaje, '
              f'od {dstr(pd[0]["date"])} do {dstr(pd[-1]["date"])}</p>'
            + f'<div class="big"><div><b class="c-or">{num(100 * S["cov"], 0)}{NB}%</b><span>ur je bila izmerjena temperatura<br>'
              f'v pasu 80{NB}% članov ({S["ncov"]} ur z meritvijo)</span></div></div>'
            + f'<div class="panel"><div class="ph"><span><b>Najvišja in najnižja po dnevih</b></span></div>{verif_svg(S, 940, 500)}'
              f'<div class="leg"><span><i class="bd" style="opacity:1;width:12px;height:24px"></i>povprečje članov</span>'
              f'<span><i class="bd" style="width:22px;height:24px"></i>80{NB}% članov</span>'
              f'<span><i class="dt"></i>izmerjeno na IREICA1</span></div></div>'
            + foot())
    return page(body)


def ai_verdict(S):
    """Izračunan povzetek: kje je WN3 po napaki (zaokroženo na 0,1 °C, kot na kartici)."""
    me = next(r for r in S["ai"] if r[3])
    others = [r for r in S["ai"] if not r[3]]
    bx = sum(1 for r in others if round(r[1], 1) < round(me[1], 1))
    tx = sum(1 for r in others if round(r[1], 1) == round(me[1], 1))
    bn = sum(1 for r in others if round(r[2], 1) < round(me[2], 1))
    if bx == 0 and tx == 0:
        a = "Pri najvišji temperaturi je imel WeatherNext 3 najmanjšo napako"
    elif bx == 0:
        a = "Pri najvišji temperaturi je WeatherNext 3 izenačen z najboljšim"
    else:
        a = f"Pri najvišji temperaturi je bilo boljših {bx}"
    if bn == 0:
        b = "pri najnižji ravno tako."
    else:
        word = {1: "model", 2: "modela", 3: "modeli", 4: "modeli"}.get(bn, "modelov")
        b = f"pri najnižji {'je bil' if bn == 1 else ('sta bila' if bn == 2 else 'so bili')} boljši {bn} {word}."
    return f"{a}, {b}"


def card4(S):
    me = next(r for r in S["ai"] if r[3])
    body = ('%%TOP%%'
            + f'<p class="kick">{GDOTS} Napoved dan prej · {S["ai_n"]} dni</p>'
            + '<h1>AI modeli proti <em>meritvi na{NB}Rečici</em></h1>'.replace("{NB}", NB)
            + f'<p class="lead">Za koliko se je napoved najvišje in najnižje temperature za naslednji dan v povprečju '
              f'zmotila. Isti {S["ai_n"]} dni za vse modele.</p>'
            + f'<div class="big"><div><b class="c-or">±{num(me[1])}{NB}°C</b><span>WeatherNext 3, najvišja temperatura</span></div>'
              f'<div><b class="c-bl">±{num(me[2])}{NB}°C</b><span>WeatherNext 3, najnižja temperatura</span></div></div>'
            + '<div class="panel"><div class="abh"><span>model</span><span></span><span>najvišja</span><span>najnižja</span></div>'
            + ai_bars(S) + f'<p class="verd">{ai_verdict(S)}</p></div>'
            + foot("meteorec.si/test-napovedi"))
    return page(body)


RENDER_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(process.argv[1]);
  const b = await chromium.launch();
  for (const [src, out, w, h] of jobs) {
    const pg = await b.newPage({ viewport: { width: w, height: h } });
    await pg.goto('file://' + src);
    await pg.evaluate(() => document.fonts.ready);
    const over = await pg.evaluate(() => {
      const f = document.querySelector('.foot');
      return f ? Math.ceil(f.getBoundingClientRect().bottom) - innerHeight + 40 : 0;
    });
    if (over > 0) { console.error(`${src}: vsebina sega ${over} px čez rob`); process.exit(2); }
    await pg.screenshot({ path: out, type: 'jpeg', quality: 90 });
    await pg.close();
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "og"))
    ap.add_argument("--keep-html", help="mapa, kamor se shranijo HTML viri (za pregled)")
    a = ap.parse_args()
    S = collect()
    src = a.keep_html or tempfile.mkdtemp(prefix="wn-cards-")
    os.makedirs(src, exist_ok=True)
    os.makedirs(a.out_dir, exist_ok=True)
    jobs = []
    for name, html, w, h in (("kartica-1", card1(S), 1080, 1350), ("kartica-2", card2(S), 1080, 1350),
                             ("kartica-3", card3(S), 1080, 1350), ("kartica-4", card4(S), 1080, 1350),
                             ("zgodba", card1(S, story=True), 1080, 1920)):
        p = os.path.join(src, name + ".html")
        open(p, "w", encoding="utf-8").write(html)
        jobs.append([p, os.path.join(os.path.abspath(a.out_dir), f"{PREFIX}-{name}.jpg"), w, h])
    env = dict(os.environ)
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        env["NODE_PATH"] = root + (os.pathsep + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    except OSError:
        pass
    subprocess.run(["node", "-e", RENDER_JS, json.dumps(jobs)], check=True, env=env)
    for j in jobs:
        print("✓", os.path.relpath(j[1], ROOT))


if __name__ == "__main__":
    main()
