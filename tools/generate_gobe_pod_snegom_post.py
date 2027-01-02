#!/usr/bin/env python3
"""
tools/generate_gobe_pod_snegom_post.py -- »Zakaj gobe rastejo še, ko zapade sneg in pride zmrzal« (7. 12. 2026).

Ročno napisan članek ob fotografijah jurčkov in marel pod snegom (konec novembra 2026). Številke pridejo iz
committanih virov:
  - history.json                          (postaja IREICA1: padavine in najnižja dnevna temperatura, samo zunanja polja),
  - data/snegofili-recica.json            (ročna meritev snežne odeje na Rečici),
  - data/gobe-pod-snegom-1207.json        (Open-Meteo archive, temperatura tal 0-7 in 7-28 cm in modelska snežna
                                           odeja, 6-urni koraki; posnetek z dne 7. 12. 2026, `--fetch` ga osveži),
  - species_rules.yaml                    (zamiki po dežju in pragovi temperature tal v gobarskem modelu).
Trditve v besedilu varujejo assert-i: če se podatki spremenijo, generator pade -- besedilo je treba pregledati,
ne zaobiti asserta. Članek je posnetek na dan objave.

Notranjih meritev postaje članek ne uporablja. Lektura (`lektura.yml`) je od 2. 10. 2026 izklopljena; besedilo za
ročni pregled zapiše `--text`.

Usage:
    python3 tools/generate_gobe_pod_snegom_post.py [--fetch] [--dry-run] [--text] [--wire] [--force]
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
HISTORY = os.path.join(ROOT, "history.json")
SNOW_MAN = os.path.join(ROOT, "data", "snegofili-recica.json")
SOIL = os.path.join(ROOT, "data", "gobe-pod-snegom-1207.json")
RULES = os.path.join(ROOT, "species_rules.yaml")
SLUG = "gobe-pod-snegom-zakaj-rastejo-1207"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-gobe-pod-snegom.txt")
NBSP = " "
LAT, LON = 46.3167, 14.9167
USER_AGENT = "meteorec.si analiza"
GREEN, AMBER, CYAN, GREY = "#34d399", "#fbbf24", "#22d3ee", "#8aa0bd"
VIOLET, BLUE, WHITE = "#a78bfa", "#60a5fa", "#e8edf8"
INK, MUTED, GRID = "#e8edf8", "#adc0d8", "rgba(255,255,255,.10)"
SURFACE = "#0a0f1c"
D0, D1 = datetime.date(2026, 11, 10), datetime.date(2026, 12, 6)      # prikazano obdobje


def num(x, d=1):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "–")


def temp(x, d=1):
    return f"{num(x, d)}{NBSP}°C"


def mm(x):
    return f"{num(x)}{NBSP}mm"


def dm(d):
    return f"{d.day}. {d.month}."


_MES = ["", "januarja", "februarja", "marca", "aprila", "maja", "junija", "julija", "avgusta", "septembra",
        "oktobra", "novembra", "decembra"]


def dlong(d):
    return f"{d.day}. {_MES[d.month]}"


def drange(a, b):
    return f"{a.day}.–{b.day}. {b.month}." if a.month == b.month else f"{dm(a)}–{dm(b)}"


def fromto(a, b):
    return f"od {a.day}. do {dlong(b)}" if a.month == b.month else f"od {dlong(a)} do {dlong(b)}"


def ds(s):
    return datetime.date.fromisoformat(s[:10])


# ───────────────────────── podatki ─────────────────────────

def fetch_soil():
    """Ponovni zajem posnetka (6-urni koraki). Iz razvojnega okolja Open-Meteo ni vedno dosegljiv."""
    import urllib.request
    url = ("https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s&start_date=2026-11-12&end_date=2026-12-06"
           "&hourly=soil_temperature_0_to_7cm,soil_temperature_7_to_28cm,snow_depth&temporal_resolution=hourly_6"
           "&timezone=Europe%%2FLjubljana" % (LAT, LON))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    h = json.load(urllib.request.urlopen(req, timeout=90))["hourly"]
    old = json.load(open(SOIL, encoding="utf-8"))
    old["_meta"]["pridobljeno"] = datetime.date.today().isoformat()
    old.update({"cas": h["time"], "tla_0_7": h["soil_temperature_0_to_7cm"],
                "tla_7_28": h["soil_temperature_7_to_28cm"], "sneg_m": h["snow_depth"]})
    with open(SOIL, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {os.path.relpath(SOIL, ROOT)}: {len(h['time'])} točk")


def load():
    H = json.load(open(HISTORY, encoding="utf-8"))
    H = H.get("days", H)
    S = json.load(open(SOIL, encoding="utf-8"))
    M = json.load(open(SNOW_MAN, encoding="utf-8"))["meritve"]
    import yaml
    sp = {s["id"]: s for s in yaml.safe_load(open(RULES, encoding="utf-8"))["species"]}
    return H, S, M, sp


def station(H, d, key):
    r = H.get(d.isoformat())
    assert r and r.get("src") != "era5", d
    return r.get(key)


def manual_local(M):
    """Ročne meritve snega: (lokalni datum, cm). Pozimi je naša ura UTC+1."""
    out = []
    for m in M:
        t = datetime.datetime.fromisoformat(m["cas"].replace("Z", "+00:00")) + datetime.timedelta(hours=1)
        out.append((t, m["cm"]))
    return out


def daily_soil(S, key):
    day = {}
    for t, v in zip(S["cas"], S[key]):
        if v is not None:
            day.setdefault(ds(t), []).append(v)
    return {d: sum(v) / len(v) for d, v in day.items() if len(v) == 4}


# ───────────────────────── grafi (inline SVG) ─────────────────────────

def x_of(d, pl, iw):
    return pl + iw * (d - D0).days / ((D1 - D0).days + 1)


def date_axis(p, pl, iw, top, base):
    for d in (datetime.date(2026, 11, 12), datetime.date(2026, 11, 19), datetime.date(2026, 11, 26), datetime.date(2026, 12, 3)):
        x = x_of(d, pl, iw) + iw / ((D1 - D0).days + 1) / 2
        p.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{base}" stroke="{GRID}" stroke-width="1"/>')
        p.append(f'<text x="{x:.1f}" y="{base + 16}" text-anchor="middle" font-size="10.5" fill="{MUTED}">{dm(d)}</text>')


def timeline_chart(rain, windows, snow_pts, w=460):
    """Zgoraj padavine po dnevih, v sredini okna rasti po dežju, spodaj ročna meritev snežne odeje."""
    pl, pr, pt, pb = 64, 12, 12, 30
    rain_h, win_h, snow_h = 70, 22, 44
    h = pt + rain_h + 8 + win_h * len(windows) + 8 + snow_h + pb
    iw = w - pl - pr
    cw = iw / ((D1 - D0).days + 1)
    base = h - pb
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Padavine na postaji, okna rasti jurčka in marele po dežju in ročno izmerjena snežna odeja na Rečici, 10. 11.–6. 12. 2026" '
         'xmlns="http://www.w3.org/2000/svg">']
    date_axis(p, pl, iw, pt, base)
    top = max(v for v in rain.values())
    # padavine
    y0 = pt + rain_h
    p.append(f'<text x="{pl - 8}" y="{pt + 12}" text-anchor="end" font-size="11" fill="{INK}">dež</text>')
    p.append(f'<text x="{pl - 8}" y="{pt + 25}" text-anchor="end" font-size="9.5" fill="{MUTED}">mm/dan</text>')
    for d, v in rain.items():
        if v < 0.2:
            continue
        x = x_of(d, pl, iw)
        bh = max(rain_h * v / top, 1.5)
        p.append(f'<rect x="{x + 1:.1f}" y="{y0 - bh:.1f}" width="{cw - 2:.1f}" height="{bh:.1f}" rx="1.5" fill="{BLUE}">'
                 f'<title>{dm(d)}: {mm(v)}</title></rect>')
        if v >= 10:
            p.append(f'<text x="{x + cw / 2:.1f}" y="{y0 - bh - 3:.1f}" text-anchor="middle" font-size="9.5" fill="{INK}">{num(v)}</text>')
    p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y0}" y2="{y0}" stroke="{MUTED}" stroke-opacity=".5"/>')
    # okna rasti
    yw = y0 + 8
    for i, (name, col, spans) in enumerate(windows):
        cy = yw + win_h * i + win_h / 2
        p.append(f'<text x="{pl - 8}" y="{cy + 4:.1f}" text-anchor="end" font-size="11" fill="{INK}">{name}</text>')
        for k, (a, b, lab) in enumerate(spans):
            xa, xb = x_of(a, pl, iw) + (1.5 if k else 0), x_of(b, pl, iw) + cw - (1.5 if k + 1 < len(spans) else 0)
            p.append(f'<rect x="{xa:.1f}" y="{cy - 6:.1f}" width="{xb - xa:.1f}" height="12" rx="6" fill="{col}" fill-opacity="{.75 if k == 0 else .45}" stroke="{col}" stroke-width="1.2">'
                     f'<title>{name}: okno rasti {dm(a)}–{dm(b)} ({lab})</title></rect>')
    # sneg
    ys = yw + win_h * len(windows) + 8 + snow_h
    p.append(f'<text x="{pl - 8}" y="{ys - snow_h + 14:.1f}" text-anchor="end" font-size="11" fill="{INK}">sneg</text>')
    p.append(f'<text x="{pl - 8}" y="{ys - snow_h + 27:.1f}" text-anchor="end" font-size="9.5" fill="{MUTED}">cm, ročno</text>')
    smax = max(c for _, c in snow_pts)
    shown = set()
    for t, c in snow_pts:
        x = x_of(t.date(), pl, iw) + cw * (t.hour + t.minute / 60) / 24
        y = ys - (snow_h - 6) * c / smax
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{WHITE}" stroke="{SURFACE}" stroke-width="1.5"><title>{dm(t.date())}: {c} cm</title></circle>')
        if t.date() not in shown and (c in (0, smax) or t.date().month == 12):
            shown.add(t.date())
            p.append(f'<text x="{x + 6:.1f}" y="{y + 3.5:.1f}" font-size="9.5" fill="{INK}">{c}</text>')
    p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{ys}" y2="{ys}" stroke="{MUTED}" stroke-opacity=".5"/>')
    p.append("</svg>")
    return "".join(p)


def temp_chart(H, S, w=460):
    """Najnižja dnevna temperatura zraka (postaja) in temperatura tal po modelu; senčeno: modelska snežna odeja >= 4 cm."""
    pl, pr, pt, pb = 34, 12, 12, 30
    ih = 210
    h = pt + ih + pb
    iw = w - pl - pr
    lo, hi = -9, 13
    Y = lambda v: pt + ih * (hi - v) / (hi - lo)
    base = pt + ih
    tx = lambda t: x_of(ds(t), pl, iw) + iw / ((D1 - D0).days + 1) * int(t[11:13]) / 24
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Najnižja dnevna temperatura zraka na postaji in temperatura tal po modelu, 10. 11.–6. 12. 2026" '
         'xmlns="http://www.w3.org/2000/svg">']
    # sneg
    run, labelled = None, False
    for t, s in zip(S["cas"] + [None], S["sneg_m"] + [0]):
        if t and s >= 0.04 and run is None:
            run = t
        elif run and (t is None or s < 0.04):
            xa, xb = tx(run), tx(t) if t else w - pr
            p.append(f'<rect x="{xa:.1f}" y="{pt}" width="{xb - xa:.1f}" height="{ih}" fill="{WHITE}" fill-opacity=".07"/>')
            if not labelled:
                p.append(f'<text x="{xa + 4:.1f}" y="{pt + 12}" font-size="9.5" fill="{MUTED}">snežna odeja ≥ 4 cm (model)</text>')
                labelled = True
            run = None
    for v in (-8, -4, 0, 4, 8, 12):
        y = Y(v)
        p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{MUTED if v == 0 else GRID}" '
                 f'stroke-width="{1.4 if v == 0 else 1}"{" stroke-dasharray=\"4 3\"" if v == 0 else ""}/>')
        p.append(f'<text x="{pl - 6}" y="{y + 3.5:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{num(v, 0)}</text>')
    date_axis(p, pl, iw, pt, base)
    for key, col, name in (("tla_7_28", VIOLET, "tla 7–28 cm"), ("tla_0_7", GREEN, "tla 0–7 cm")):
        pts = " ".join(f"{tx(t):.1f},{Y(v):.1f}" for t, v in zip(S["cas"], S[key]) if v is not None)
        p.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round"><title>{name}, model</title></polyline>')
    cw = iw / ((D1 - D0).days + 1)
    d = ds(S["cas"][0])
    while d <= D1:
        v = station(H, d, "tempLow")
        x = x_of(d, pl, iw) + cw / 2
        p.append(f'<circle cx="{x:.1f}" cy="{Y(v):.1f}" r="3.6" fill="{CYAN}" stroke="{SURFACE}" stroke-width="1.3"><title>{dm(d)}: najnižja temperatura zraka {temp(v)}</title></circle>')
        d += datetime.timedelta(1)
    p.append("</svg>")
    return "".join(p)


def legend(entries):
    out = []
    for n, kind, c in entries:
        if kind == "dot":
            sw = f'<i class="vs-dot" style="background:{c}"></i>'
        elif kind == "line":
            sw = f'<i class="vs-line" style="background:{c}"></i>'
        else:
            sw = f'<i style="background:{c}"></i>'
        out.append(f"<span>{sw}{n}</span>")
    return '<p class="vs-leg">' + " ".join(out) + "</p>"


STYLE = """<style>
.vs-fig{margin:1.4rem 0;padding:1rem 1rem .8rem;background:var(--card-bg);border:1px solid var(--card-border);border-radius:16px}
.vs-fig figcaption{color:var(--muted);font-size:.88rem;line-height:1.55;margin-top:.6rem}
.vs-fig h3{font-family:'Space Grotesk',sans-serif;font-size:.95rem;margin:0 0 .4rem;color:var(--text)}
.vs-fig svg{display:block;width:100%;height:auto;max-width:560px;margin:0 auto}
.vs-leg{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;font-size:.85rem;color:var(--muted);margin:.2rem 0 .6rem}
.vs-leg i{display:inline-block;width:.8rem;height:.8rem;border-radius:3px;margin-right:.4rem;vertical-align:-.1rem}
.vs-leg i.vs-dot{border-radius:50%}
.vs-leg i.vs-line{height:.22rem;border-radius:2px;vertical-align:.15rem}
.vs-note{color:var(--muted);font-size:.82rem;line-height:1.5;margin:-.4rem 0 1.2rem}
.vs-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:.6rem;margin:1.2rem 0}
.vs-tile{background:var(--card-bg);border:1px solid var(--card-border);border-radius:14px;padding:.7rem .8rem}
.vs-tile b{display:block;font-family:'Space Grotesk',sans-serif;font-size:1.35rem;color:var(--text);font-variant-numeric:tabular-nums}
.vs-tile span{display:block;font-size:.8rem;line-height:1.35;color:var(--muted);margin-top:.2rem}
.vs-photo{margin:1.4rem 0}
.vs-photo img{display:block;width:100%;height:auto;border-radius:14px}
.vs-photo:has(img[height="960"]) img{max-width:420px;margin:0 auto}
.vs-photo figcaption{color:var(--muted);font-size:.86rem;line-height:1.5;margin-top:.5rem}
.post-body h3{font-family:'Space Grotesk',sans-serif;font-size:1.05rem;margin:1.6rem 0 .4rem}
</style>"""


def fig(title, inner, caption):
    return f'<figure class="vs-fig"><h3>{title}</h3>{inner}<figcaption>{caption}</figcaption></figure>'


def tiles(items):
    return '<div class="vs-tiles">' + "".join(f'<div class="vs-tile"><b>{v}</b><span>{t}</span></div>' for v, t in items) + "</div>"


# Fotografije: Pexels (licenca Pexels, navedba ni obvezna, avtor ni znan) in Wikimedia Commons (CC BY, navedba
# obvezna, izvirnik v `src`). Vse so zmanjšane in brez EXIF. Vrste na fotografijah niso določene.
PEXELS_LIC = "https://www.pexels.com/license/"
PHOTOS = {
    "mlada": {"file": "mlada-goba-sneg.jpg", "w": 1200, "h": 966,
              "alt": "Mlada goba z rjavim luskastim klobukom, ki jo napol prekriva svež sneg.",
              "cap": "Mlada goba pod svežim snegom. Vrsta ni določena.",
              "credit": "Pexels", "lic": "licenca Pexels", "lic_url": PEXELS_LIC, "src": None},
    "listici": {"file": "gobe-listici-sneg.jpg", "w": 1200, "h": 799,
                "alt": "Šop svetlo rjavih gob z lističi, ki gledajo iz snega; na vrhnjem klobuku leži plast snega.",
                "cap": "Gobe z lističi sredi snega. Vrsta ni določena.",
                "credit": "Pexels", "lic": "licenca Pexels", "lic_url": PEXELS_LIC, "src": None},
    "bled": {"file": "prvi-sneg-bled.jpg", "w": 1200, "h": 900,
             "alt": "Šop rjavih gob s klobuki, prekritimi s svežim snegom, ob tleh v snegu.",
             "cap": "Prvi sneg na gobah, Bled, 22. novembra 2013. Vrsta ni določena.",
             "credit": "Simon Wa", "lic": "CC BY 2.0", "lic_url": "https://creativecommons.org/licenses/by/2.0/",
             "src": "https://commons.wikimedia.org/wiki/File:Bled_(10990341415).jpg"},
    "marela": {"file": "marela-ivje.jpg", "w": 720, "h": 960,
               "alt": "Stara goba iz rodu dežnikov z zgubanimi lističi, klobuk in trava okoli sta pokrita z ivjem.",
               "cap": "Goba iz rodu dežnikov (<i>Macrolepiota</i>, vrsta ni določena) z ivjem, Wales, 27. decembra 2025. "
                      "Gobarji svetujejo, da takšno gobo pustimo v gozdu.",
               "credit": "Kieran Roy Powell", "lic": "CC BY 4.0", "lic_url": "https://creativecommons.org/licenses/by/4.0/",
               "src": "https://commons.wikimedia.org/wiki/File:Macrolepiota_Trefdraeth_with_frost.jpg"},
}


def photo(key):
    ph = PHOTOS[key]
    assert os.path.exists(os.path.join(ROOT, "img", "blog", SLUG, ph["file"])), ph["file"]
    return (f'<figure class="vs-photo"><img src="/img/blog/{SLUG}/{ph["file"]}" alt="{ph["alt"]}" width="{ph["w"]}" '
            f'height="{ph["h"]}" loading="{"eager" if key == "mlada" else "lazy"}" decoding="async"><figcaption>{ph["cap"]} '
            f'Foto: {ph["credit"]}, <a href="{ph["lic_url"]}" style="color:var(--blue)" rel="noopener license">{ph["lic"]}</a>'
            + (f', <a href="{ph["src"]}" style="color:var(--blue)" rel="noopener">Wikimedia Commons</a>' if ph["src"] else "")
            + '.</figcaption></figure>')


def a(href, text):
    return f'<a href="{href}" style="color:var(--blue)" rel="noopener">{text}</a>'


# ───────────────────────── članek ─────────────────────────

def build_article(H, S, M, sp):
    D = lambda m, d: datetime.date(2026, m, d)
    rain = {}
    d = D0
    while d <= D1:
        rain[d] = station(H, d, "precipTotal") or 0.0
        d += datetime.timedelta(1)
    r1 = rain[D(11, 12)] + rain[D(11, 13)]
    r2 = rain[D(11, 19)]
    assert round(r1, 1) == 82.5 and round(r2, 1) == 21.9, (r1, r2)
    big = [d for d, v in rain.items() if v >= 10]
    assert big == [D(11, 12), D(11, 13), D(11, 19)], big

    jur, mar = sp["boletus_edulis"], sp["macrolepiota_procera"]
    jl, ml = jur["fruiting_lag_days"], mar["fruiting_lag_days"]
    assert (jl["min"], jl["max"], ml["min"], ml["max"]) == (8, 16, 2, 8)
    j_soil, m_soil = jur["soil_temp"]["min"], mar["soil_temp"]["min"]
    assert (j_soil, m_soil) == (3.5, 7.5)
    td = datetime.timedelta
    jw = (D(11, 12) + td(jl["min"]), D(11, 13) + td(jl["max"]))          # 20.–29. 11.
    mw1 = (D(11, 12) + td(ml["min"]), D(11, 13) + td(ml["max"]))         # 14.–21. 11.
    mw2 = (D(11, 19) + td(ml["min"]), D(11, 19) + td(ml["max"]))         # 21.–27. 11.
    jw2 = (D(11, 19) + td(jl["min"]), D(11, 19) + td(jl["max"]))         # 27. 11.–5. 12.
    assert jw == (D(11, 20), D(11, 29)) and mw2 == (D(11, 21), D(11, 27)), (jw, mw2)

    snow = manual_local(M)
    first_snow = next(t for t, c in snow if c > 0)
    smax = max(c for _, c in snow)
    assert first_snow.date() == D(11, 26) and smax == 17
    assert jw[0] < first_snow.date() <= jw[1] and mw2[0] <= first_snow.date() <= mw2[1]
    dec1 = [c for t, c in snow if t.date() == D(12, 1)]
    dec6 = [c for t, c in snow if t.date() == D(12, 6)]
    assert dec1 == [5] and dec6 == [2], (dec1, dec6)

    # tla pod snegom
    pairs = list(zip(S["cas"], S["tla_0_7"], S["tla_7_28"], S["sneg_m"]))
    under = [(t, a7, b) for t, a7, b, s in pairs if s >= 0.08]               # debelejša odeja (8–10 cm po modelu)
    assert under and ds(under[0][0]) == D(11, 26) and ds(under[-1][0]) == D(11, 28), (under[0][0], under[-1][0])
    u_min = min(x[1] for x in under)
    snowy = [(t, a7, b) for t, a7, b, s in pairs if D(11, 26) <= ds(t) <= D(11, 30)]
    s_min07 = min(x[1] for x in snowy)
    s_min728 = min(x[2] for x in snowy)
    air_snowy = min(station(H, D(11, d), "tempLow") for d in range(26, 31))
    assert s_min07 >= 1.0 and s_min728 >= 2.0 and round(air_snowy, 1) == -2.8, (s_min07, s_min728, air_snowy)
    air_dec2 = station(H, D(12, 2), "tempLow")
    cold = [(a7, t, s) for t, a7, b, s in pairs if D(12, 1) <= ds(t) <= D(12, 4)]
    soil_dec2, soil_dec2_t, snow_dec2 = min(cold)
    deep_dec = min(b for t, a7, b, s in pairs if ds(t) >= D(12, 1))
    assert round(air_dec2, 1) == -8.5 and min(station(H, D(12, d), "tempLow") for d in range(1, 7)) == air_dec2
    assert round(soil_dec2, 1) == -3.4 and ds(soil_dec2_t) == D(12, 3) and deep_dec >= 1.1 and snow_dec2 <= 0.05, (soil_dec2, soil_dec2_t)
    air15 = station(H, D(11, 15), "tempLow")
    soil15 = min(a7 for t, a7, b, s in pairs if ds(t) == D(11, 15))
    assert round(air15, 1) == -2.7 and soil15 >= 1.5

    # povprečje obeh plasti (kot v gobarskem modelu) proti pragu jurčka
    da, db = daily_soil(S, "tla_0_7"), daily_soil(S, "tla_7_28")
    avg = {d: (da[d] + db[d]) / 2 for d in da if d in db}
    warm_until = max(d for d in avg if d < D(11, 26) and avg[d] >= j_soil)
    cold_from = min(d for d in avg if d >= D(11, 24) and avg[d] < j_soil)
    assert warm_until == D(11, 23) and cold_from == D(11, 24), (warm_until, cold_from)
    assert all(avg[d] < j_soil for d in avg if d >= D(11, 24))
    m_last = max(d for d in avg if avg[d] >= m_soil)
    assert m_last == D(11, 19) and not any(avg[d] >= m_soil for d in avg if mw2[0] <= d <= mw2[1]), m_last

    # ───── besedilo (lektorirano 7. 12. 2026) ─────
    lead = (f"Konec novembra so po spletu krožile fotografije jurčkov in marel, ki so kukali iz snega. Med njimi so bili tudi "
            f"povsem mladi primerki. Gobe niso zrasle v snegu. Začele so rasti teden ali dva prej, po obilnem dežju 12. in "
            f"{dlong(D(11, 13))}, ko je na Rečici padlo {mm(r1)} padavin. Sneg jih je torej ujel sredi rastnega vala. "
            "Pod njim so bila tla še vedno nad ničlo.")

    f_time = fig("Dež, časovna okna rasti po dežju in sneg na Rečici",
                 legend([("padavine na postaji", "sq", BLUE), ("jurček: 8–16 dni po dežju", "sq", AMBER),
                         ("marela: 2–8 dni po dežju", "sq", GREEN), ("snežna odeja, ročna meritev", "dot", WHITE)])
                 + timeline_chart(rain, [("jurček", AMBER, [(jw[0], jw[1], "po dežju 12.–13. 11.")]),
                                         ("marela", GREEN, [(mw1[0], mw1[1], "po dežju 12.–13. 11."),
                                                            (mw2[0], mw2[1], "po dežju 19. 11.")])], snow),
                 "Okna predstavljajo časovne zamike iz baze vrst gobarskega modela Meteorec, štete od dneva, ko je padlo vsaj "
                 "10 mm dežja. Marela ima dve časovni okni, ker je dovolj dežja padlo dvakrat. Višino snežne odeje sem izmeril "
                 "ročno; postaja IREICA1 snega ne meri.")

    f_temp = fig("Zrak se je ohladil pod ničlo, tla pod snegom pa ne",
                 legend([("najnižja temperatura zraka, postaja", "dot", CYAN), ("tla 0–7 cm, model", "line", GREEN),
                         ("tla 7–28 cm, model", "line", VIOLET)])
                 + temp_chart(H, S),
                 "Temperatura zraka je meritev postaje IREICA1 (najnižja dnevna vrednost). Temperatura tal in višina snežne "
                 "odeje sta modelski oceni Open-Meteo za celico, ki pokriva območje Rečice. Podatki o temperaturi tal so na voljo "
                 "v šesturnih korakih. Ne gre za meritve v gozdu.")

    p1 = [
        photo("mlada"),
        "<strong>Kratek odgovor:</strong> goba, ki jo najdete pod snegom, je skoraj vedno začela rasti, še preden je sneg "
        "zapadel. Trosnjak ne zraste v enem dnevu. Njegova zasnova nastane v tleh, nato pa se v nekaj dneh poveča. "
        f"To sem podrobneje razložil v članku »{a('/blog/goba-zraste-cez-noc-odlocilo-se-je-pred-tedni.html', 'Goba zraste čez noč? Odločilo se je pred tedni')}«. "
        "Enako velja tudi pozimi.",
        f"Letos so se razmere še posebej dobro ujele. 12. in {dlong(D(11, 13))} je na Rečici padlo {mm(r1)} dežja, "
        f"{dlong(D(11, 19))} pa še {mm(r2)}. Gobarski model za jurčka predvideva od 8 do 16 dni od dežja do pojava "
        f"trosnjaka. Po prvem dežju je bilo to časovno okno med {jw[0].day}. in {jw[1].day}. novembrom. Prvi sneg je zapadel "
        "v noči na 26. november, torej sredi obdobja, ko so se po modelu lahko razvijali jurčki.",
        f"Marela se razvija hitreje: njen časovni zamik je od 2 do 8 dni. Po dežju {dlong(D(11, 19))} je bilo njeno rastno "
        f"okno med {mw2[0].day}. in {mw2[1].day}. novembrom. Tudi marele je torej sneg ujel sredi rasti.",
        f_time,
        tiles([(mm(r1), f"dež, ki je na Rečici padel 12. in {dlong(D(11, 13))}"),
               (drange(jw[0], jw[1]), "časovno okno pojava jurčka po prvem deževnem dogodku"),
               (dm(first_snow.date()), "prvi sneg v dolini"),
               (f"{smax}{NBSP}cm", f"največja izmerjena višina snežne odeje {dlong(first_snow.date())}")]),
    ]

    p2 = [
        "Drugi del odgovora se skriva v tleh. Sneg je dober toplotni izolator, saj vsebuje veliko zraka. Pod snežno odejo "
        "se tla ohlajajo počasi, medtem ko se lahko zrak nad njo ponoči močno ohladi.",
        f"Na postaji je bila {fromto(D(11, 26), D(11, 30))} najnižja temperatura zraka {temp(air_snowy)}. Po modelu so tla "
        f"v zgornjih 7 cm v tem obdobju ostala nad {temp(1, 0)}, globlje, v plasti od 7 do 28 cm, pa nad {temp(2, 0)}. "
        "Tla so še ohranjala toploto, nabrano jeseni, sneg pa je preprečil, da bi jo hitro izgubila. "
        f"Že {dlong(D(11, 15))}, še preden je zapadel sneg, je bila zjutraj temperatura zraka {temp(air15)}, tla pa so po "
        f"modelu ostala nad {temp(1, 0)}.",
        f_temp,
        f"Graf pokaže tudi meje zaščite, ki jo zagotavlja sneg. V začetku decembra je bilo snežne odeje le še okoli 5 cm "
        f"(ročna meritev {dlong(D(12, 1))}), postaja pa je {dlong(D(12, 2))} zjutraj izmerila {temp(air_dec2)}. "
        f"Zgornja plast tal je po modelu zmrznila in se do {dlong(ds(soil_dec2_t))} ohladila na {temp(soil_dec2)}, globlja "
        f"plast pa je ostala nad {temp(1, 0)}. Tanek snežni pokrov torej ne zadrži vsega mraza.",
        "To se ujema tudi z ugotovitvami raziskav. V gozdovih Vermonta so raziskovalci pod snežno odejo izmerili povprečne "
        "dnevne temperature tal nad 0 °C, na površinah, kjer so sneg odstranili, pa so bile pogosto nižje od –3 °C "
        "(Decker in sod., 2003). Na območju Hubbard Brook je bilo potrebnih približno 22–35 cm snega, da je snežna odeja "
        "plitva tla povsem ločila od temperature zraka (Wilson in sod., 2020). Jesenska snežna odeja je navadno tanka in "
        "zato slabo izolira (Grundstein in sod., 2005). Letošnjih 17 cm je torej pomagalo, vendar tal ni povsem zaščitilo.",
        photo("listici"),
    ]

    p3 = [
        "Gobe ne rastejo povsem enako kot rastline. Ko je zasnova trosnjaka že oblikovana, se njegova velikost večinoma "
        "povečuje z napihovanjem: obstoječe celice vsrkavajo vodo in se podaljšujejo. Novih celic pri tem nastaja zelo malo "
        "(Kües, 2000; Moore, 1996). Pregled raziskav o gojenih gobah ugotavlja, da se trosnjak povečuje predvsem zato, ker "
        "celice vsrkavajo vodo, ki jo dobijo iz micelija (Herman in Bleichrodt, 2021).",
        "Za takšno povečevanje trosnjaka je pomembna voda, ki je pod mokrim snegom praviloma ne manjka. Raziskovalci tako "
        "imenovanih »snežnih« gob v Severni Ameriki so opisali, kako se trosnjaki razvijejo pod snegom in rastejo ob vodi, "
        "ki se cedi iz talečega se snega (Pendleton, 2009; Cooke, 1955).",
        f"Mraz rast upočasni. Gobarski model za jurčka upošteva spodnjo mejo temperature tal {temp(j_soil)}, za marelo pa "
        f"{temp(m_soil)}. Pri tem se uporablja povprečna temperatura obeh plasti tal. Po modelu so bila tla nad spodnjo "
        f"temperaturno mejo za jurčka nazadnje {dlong(warm_until)}. Od {dlong(cold_from)} naprej so bila pod njo, torej dva "
        "dni pred sneženjem. Jurčki, ki so se do takrat že začeli razvijati, so ostali, novih pa po modelu ni bilo več. "
        "Mlada goba pod snegom je torej najverjetneje obstala: ni več rasla, vendar tudi ni razpadla. Mraz jo ohranja, "
        "podobno kot bi jo hranili v hladilniku.",
        "Tudi zato je lahko goba, ki jo najdemo v snegu, videti »sveža«. Toda njen videz ne pove, ali je že zmrznila.",
        photo("bled"),
        f"Pri mareli pa se pokaže zanimivo neskladje, ki ga je vredno omeniti. Po modelu so bila tla nad njeno temperaturno "
        f"mejo nazadnje {dlong(m_last)}, v celotnem časovnem oknu po dežju {dlong(D(11, 19))} pa so bila že pod njo. "
        "Marele so kljub temu konec novembra rasle. Dušan Nolimal jih je nabiral pod Toškim čelom.",
        "Na podlagi teh podatkov ne morem ugotoviti, ali je temperaturna meja v modelu za pozno jesen prestroga ali pa so "
        "bila tla pod listjem toplejša od povprečja v modelski celici. Zapisal sem si, da moram to še preveriti.",
    ]

    p4 = [
        "Gobe so po besedah Luke Šparla iz Gobarsko mikološkega društva Ljubljana sestavljene iz 85–95 % vode. Ko voda v "
        "njih zmrzne, ledeni kristali poškodujejo celične stene. Po odtajanju je meso razmočeno, v njem pa se hitro "
        "razmnožijo bakterije in plesni.",
        photo("marela"),
        "Nekatere vrste mraz oziroma zmrzovanje prenesejo. Zimska panjevka lahko zmrzne, po odjugi pa raste naprej in "
        "sprošča trose tudi pri temperaturah pod ničlo (Ingold, 1978 in 1981). Bukov ostrigar po besedah Bojana Dobrotiča "
        "iz Gobarskega društva Lisička Maribor pri temperaturah pod lediščem ne raste, ampak zamrzne. Po otoplitvi pa ga "
        "lahko naberemo. Zimska kolobarnica oziroma sivka po besedah Dušana Nolimala vztraja tudi po prvi zmrzali.",
        "Jurček in marela nista med vrstami, ki bi takšne razmere dobro prenašale. Šparl je za N1 povedal, da gobe z "
        "lističi ali cevkami, med katere spadajo tudi gobani, niso primerne za uživanje, če ne vemo, kolikokrat so že "
        "zmrznile in se odtajale. Dr. Katja Rebolj je opozorila na primere zastrupitev z užitnimi gobami, ki so več noči "
        "zapored zmrznile in se nato odtajale. Pri zmrznjenih in odtajanih mušnicah se lahko zmotijo tudi izkušeni gobarji.",
        "<ul>"
        "<li>Goba, ki je bila pod debelejšo snežno odejo in je še vedno čvrsta, ni nujno zmrznila. Vendar tega ne morete "
        "vedeti z gotovostjo.</li>"
        "<li>Če ima goba kiselkast ali zatohel vonj, razmočeno meso ali sive lističe, jo pustite v gozdu.</li>"
        "<li>Po nočeh z močnim mrazom in tanko snežno odejo, kakršne so bile v začetku decembra, lahko zmrzne tudi "
        "zgornja plast tal. Gobe nad njo so bile zato verjetno izpostavljene zmrzali.</li>"
        "<li>Gobo, ki jo kljub temu naberete, pripravite takoj. Zmrznjene gobe se hitro pokvarijo.</li>"
        "</ul>",
    ]

    p5 = [
        "Fotografije gob pod snegom niso bile naključje. Slavko Šerod iz Gobarskega društva Lisička Maribor je sredi "
        "novembra povedal, da se je po njihovih popisih v Kozjanskem parku rast gob letos zamaknila za približno mesec dni, "
        "saj je poletna suša zavrla njihovo rast. Dušan Nolimal je za Slovenske novice povedal, da se gobarji konec "
        "novembra vračajo iz gozda s sivkami, črnimi trobentami in marelami.",
        "Podobno je bilo tudi v dolini. Novembra je padlo dovolj dežja za močan rastni val, tla pa so bila na začetku "
        f"meseca hladnejša kot v prejšnjih letih ({a('/blog/temperature-za-gobe-se-ustrezajo-1109.html', 'članek z dne 9. novembra')}). "
        "Ko je zapadel sneg, je bil rastni val mikoriznih vrst še v teku.",
        f"O tem, kdaj se gobarska sezona sploh konča, sem pisal {a('/blog/slana-gobarska-sezona-1018.html', 'v članku o prvi slani')}. "
        "Sezona se namreč ne konča nujno ob prvi slani, ampak praviloma že v začetku novembra. Letos je bilo drugače.",
    ]

    omejitve = [
        "<ul>"
        "<li><strong>Temperatura tal je modelska ocena.</strong> Open-Meteo izračunava povprečje za modelsko celico, veliko "
        "nekaj kilometrov. V gozdu pod listjem in mahom so tla lahko toplejša, na odprtem pa hladnejša. Meritev v gozdu nimam.</li>"
        "<li><strong>Časovna okna po dežju izhajajo iz modela.</strong> Zamiki v bazi vrst so ocena, ne neposredna meritev "
        "biologije posamezne gobe. Časovno okno pove, kdaj je rast verjetna, ne pa, da je goba v tem obdobju zagotovo zrasla.</li>"
        "<li><strong>Izvora fotografij s spleta nisem preveril.</strong> Zato ne vem, kje in kdaj so nastale. Razlaga velja "
        "za Rečico in podobne nižinske gozdove; v višjih legah so bile razmere drugačne.</li>"
        "<li><strong>Raziskave o snegu izhajajo iz tujih gozdov.</strong> Navedene količine snega (22–35 cm) niso neposredno "
        "prenosljive na naše razmere, smer učinka pa je primerljiva.</li>"
        "<li><strong>To ni nasvet o užitnosti gob.</strong> Nabirajte samo gobe, ki jih zanesljivo prepoznate. Ob sumu "
        "zastrupitve poiščite nujno medicinsko pomoč.</li>"
        "</ul>",
    ]

    p7 = [
        "Ko najdete gobo pod snegom, pomislite, da je najverjetneje začela rasti teden ali dva prej, ko je bilo še toplo in "
        "mokro. Sneg jo je pokril in zaščitil tla pod njo, vendar to še ne pomeni, da je primerna za uživanje.",
        "Pozimi lahko v gozdu najdete tudi vrste, ki mraz bolje prenašajo: zimsko panjevko ob potokih, bukovega ostrigarja "
        f"na bukvah in v zgodnji pomladi marčno polževko. Za aktualne razmere preverite {a(SITE + '/gobarska-napoved/danes/', 'gobarsko napoved')} "
        f"in {a(SITE + '/gobarska-napoved/valovi/', 'kalkulator rasti po dežju')}. Več o nevarnih zamenjavah si lahko "
        f"preberete na strani {a(SITE + '/gobarska-napoved/strupene-gobe/', 'Strupene gobe')}.",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le z '
        'navedbo avtorja (Filip Eremita, Meteorec) in neposredno povezavo na ta članek. Za prepis ali vdelavo grafov in izračunov se '
        'predhodno dogovorite z avtorjem.</p>',
    ]

    viri = [
        "<ul>"
        f"<li>Decker, K. L. M. in sod. (2003): Snow removal and ambient air temperature effects on forest soil temperatures in northern Vermont. {a('https://doi.org/10.2136/sssaj2003.1234', 'Soil Science Society of America Journal')}.</li>"
        f"<li>Wilson, G. in sod. (2020): Snowpack affects soil microclimate throughout the year. {a('https://research.fs.usda.gov/download/treesearch/61706.pdf', 'Climatic Change (PDF, USDA)')}.</li>"
        f"<li>Grundstein, A. in sod. (2005): Snowpack control over the thermal offset of air and soil temperatures. {a('https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2005GL022532', 'Geophysical Research Letters')}.</li>"
        f"<li>Kües, U. (2000): Life history and developmental processes in the basidiomycete Coprinus cinereus. {a('https://doi.org/10.1128/mmbr.64.2.316-353.2000', 'Microbiology and Molecular Biology Reviews')}.</li>"
        f"<li>Moore, D. (1996): Inside the developing mushroom. {a('https://www.davidmoore.org.uk/Assets/Printed_documents/my_reprints/1996_Moore_inside_developing_mushroom.pdf', 'PDF')}.</li>"
        f"<li>Herman, K. C., Bleichrodt, R.-J. (2021): Go with the flow: mechanisms driving water transport during vegetative growth and fruiting. {a('https://doi.org/10.1016/j.fbr.2021.10.002', 'Fungal Biology Reviews')}.</li>"
        f"<li>Pendleton, J. (2009): Snowbank fungi revisited. {a('https://www.fungimag.com/spring-09-articles/13_Snow.pdf', 'Fungi Magazine (PDF)')}; Cooke, W. B.: Subalpine fungi and snowbanks. {a('https://www.mykoweb.com/articles/PDF/Subalpine%20Fungi%20and%20Snowbanks.pdf', 'MykoWeb (PDF)')}.</li>"
        f"<li>Ingold, C. T. (1978, 1981): Survival of Flammulina velutipes in severe frost; Flammulina velutipes in relation to drying and freezing. {a('https://doi.org/10.1016/s0007-1528(78)80027-3', 'Bulletin of the British Mycological Society')}.</li>"
        f"<li>N1 (7. 10. 2025): {a('https://n1info.si/zanimivosti/previdno-zaradi-zmrzali-lahko-tudi-uzitne-gobe-postanejo-neuzitne/', 'Previdno: zaradi zmrzali lahko tudi užitne gobe postanejo neužitne')} (Luka Šparl, dr. Katja Rebolj, Bojan Arzenšek).</li>"
        f"<li>Maribor24 (9. 1. 2026): {a('https://maribor24.si/lokalno/gobarimo-lahko-tudi-v-snegu-strokovnjak-pojasnil-katere-gobe-uspevajo-v-mrazu/', 'Gobarimo lahko tudi v snegu')} (Bojan Dobrotič); "
        f"Maribor24 (14. 11. 2026): {a('https://maribor24.si/lokalno/gobarska-sezona-se-ni-koncana-zdaj-so-v-ospredju-snezke-decembra-prihajajo-nove-vrste/', 'Gobarska sezona še ni končana')} (Slavko Šerod).</li>"
        f"<li>Slovenske novice (2. 12. 2026): {a('https://slovenskenovice.delo.si/novice/slovenija/podnebne-spremembe-narekujejo-gobarsko-sezono', 'Podnebne spremembe narekujejo gobarsko sezono')} (Dušan Nolimal).</li>"
        f"<li>Fotografije: Pexels (dve, {a(PEXELS_LIC, 'licenca Pexels')}); {a(PHOTOS['bled']['src'], 'Simon Wa, Bled 2013 (CC BY 2.0)')}; "
        f"{a(PHOTOS['marela']['src'], 'Kieran Roy Powell, Wales 2025 (CC BY 4.0)')}, obe prek Wikimedia Commons.</li>"
        "</ul>",
    ]

    title = "Zakaj gobe najdemo pod snegom, čeprav je že zmrzal"
    assert len(title) <= 60, len(title)
    desc = (f"Jurčki in marele pod snegom so začeli rasti že pred sneženjem, po {mm(r1)} dežja sredi novembra. "
            "Sneg je ohranil toploto tal. Kdaj zmrzal poškoduje gobo?")
    assert len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — odgovor", "heading": "Goba je začela rasti pred snegom", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — tla", "heading": "Sneg deluje kot odeja za tla", "id": "tla", "paragraphs": p2},
        {"label": "03 — mlade gobe", "heading": "Zakaj so pod snegom tudi mlade gobe?", "id": "mlade", "paragraphs": p3},
        {"label": "04 — zmrzal", "heading": "Kaj zmrzal naredi gobi?", "id": "zmrzal", "paragraphs": p4},
        {"label": "05 — letos", "heading": "Letos je sezona zamujala", "id": "letos", "paragraphs": p5},
        {"label": "06 — omejitve", "heading": "Česa podatki ne povedo?", "id": "omejitve", "paragraphs": omejitve},
        {"label": "07 — za gobarje", "heading": "Kaj to pomeni za nabiranje?", "id": "nabiranje", "paragraphs": p7},
        {"label": "08 — viri", "heading": "Viri", "id": "viri", "paragraphs": viri},
    ]

    def nb(h):
        return re.sub(r"(\d) (°C|%|mm|cm)", lambda m: m.group(1) + NBSP + m.group(2), h)
    lead = nb(lead)
    for sec in sections:
        sec["paragraphs"] = [nb(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["gobe", "sneg", "zmrzal", "jurček", "november"],
        "section_label": "Podatkovna analiza", "og_photo": "gobe-lastna", "og_accent_hex": "#34d399",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Viri: postaja IREICA1 (padavine in najnižja dnevna temperatura, zunanji senzor); ročna meritev snežne "
                         "odeje na Rečici; Open-Meteo (temperatura tal in snežna odeja, model, točka Rečica ob Savinji, zajem 7. 12. 2026); "
                         "baza vrst gobarskega modela Meteorec. Podatki: data/gobe-pod-snegom-1207.json, data/snegofili-recica.json."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|figcaption|li|p)[^>]*>", "\n", h)
        h = re.sub(r"</div>", "\n", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace(NBSP, " ")
        h = re.sub(r"[ \t]+\n", "\n", h)
        return re.sub(r"\n{3,}", "\n\n", h).strip()
    out = [article["title"], "", "META OPIS: " + article["meta_description"], "", "UVOD", clean(article["lead"]), ""]
    for s in article["sections"]:
        out += [f'{s["label"].upper()} -- {s["heading"]}', ""]
        for p in s["paragraphs"]:
            out.append(clean(p))
            out.append("")
    out += ["VIRI", clean(article["sources_note"])]
    return "\n".join(out) + "\n"


def main():
    if "--fetch" in sys.argv:
        fetch_soil()
    dry, wire, force = "--dry-run" in sys.argv, "--wire" in sys.argv, "--force" in sys.argv
    article = build_article(*load())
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
        og_title="Zakaj najdemo\ngobe pod snegom?", meta_note="podatkovna analiza",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html")
    if wire or "--og" in sys.argv:
        # ozadje OG slike: mlada goba pod snegom (Pexels), ne splošna slika gob
        os.environ.setdefault("DRIVE_PHOTO_PATH", os.path.join(ROOT, "img", "blog", SLUG, PHOTOS["mlada"]["file"]))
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
