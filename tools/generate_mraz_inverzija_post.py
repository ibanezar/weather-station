#!/usr/bin/env python3
"""
tools/generate_mraz_inverzija_post.py -- »Mraz do –8 °C in inverzija: dolina bo hladnejša od hribov« (1. 12. 2026).

Ročno napisan podatkovni članek, tri grafi (SVG) + ploščice + dve Filipovi fotografiji. Številke pridejo iz:
  - history.json                      (postaja IREICA1, SAMO zunanja najnižja/najvišja dnevna temperatura; vzeti so dnevi do 30. 11.),
  - data/mraz-inverzija-1201.json     (posnetek 1. 12. 2026: živa napoved MTR, Open-Meteo/WeatherNext 2, jakost inverzije iz
                                       winter-data.json, meritev DRSI Črnivec/Gornji Grad, ročna meritev snega, zračni tlak).
Posnetek se osveži z `--fetch` (en klic workerja /crnivec-drsi; ostalo so committane datoteke).
Trditve varujejo assert-i: če se podatki spremenijo, generator pade -- članek je treba prenoviti, ne zaobiti asserta.

Članek je posnetek na dan objave in se ne prepisuje samodejno. Lektura prek workflowa je od 2. 10. 2026 izklopljena;
do ponovnega vklopa ostane slogovni pregled po docs/slog-pisanja.md (`--text` zapiše besedilo za branje).
Notranjih meritev postaje članek ne uporablja (samo zunanji senzor).

Usage:
    python3 tools/generate_mraz_inverzija_post.py --fetch                  # osveži posnetek podatkov
    python3 tools/generate_mraz_inverzija_post.py --photos DIR             # iz izvirnikov (DSC_0027/0031.jpg) naredi 2 spletni sliki
    python3 tools/generate_mraz_inverzija_post.py [--dry-run] [--text] [--wire] [--force] [--og-photo FILE]
"""
import datetime
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
HISTORY = os.path.join(ROOT, "history.json")
SNAP = os.path.join(ROOT, "data", "mraz-inverzija-1201.json")
SLUG = "mraz-in-inverzija-ta-teden-1201"
IMG_DIR = os.path.join(ROOT, "img", "blog", SLUG)
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-mraz-inverzija.txt")
ARTICLE_DATE = datetime.date(2026, 12, 1)
WORKER = "https://weatherireica1.filip-eremita.workers.dev"
WORKER_UA = "Mozilla/5.0 (compatible; meteorec-bot/1.0; +https://meteorec.si/o-postaji.html)"
NBSP = " "
# barve virov so preverjene za temno podlago (CLAUDE.md, »Izgled /tocnost-napovedi/«): ne menjaj na oko
C_MTR, C_OM, C_WN2 = "#199e70", "#3987e5", "#9085e9"
CYAN, AMBER, GREY = "#22d3ee", "#fbbf24", "#8aa0bd"
INK, MUTED, GRID = "#e8edf8", "#adc0d8", "rgba(255,255,255,.10)"
SURFACE = "#0a0f1c"
LAST_DAY = "2026-11-30"                       # zadnji dan v history.json, ki ga članek uporablja
YEARS = [2020, 2021, 2022, 2023, 2024, 2025]

_MES = ["", "januarja", "februarja", "marca", "aprila", "maja", "junija", "julija", "avgusta", "septembra", "oktobra",
        "novembra", "decembra"]
_DAN_KR = ["pon", "tor", "sre", "čet", "pet", "sob", "ned"]
_DAN_IM = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]


# ───────────────────────── zapis ─────────────────────────

def rnd(x):
    """Zaokrožitev navzgor od 0,5 stran od ničle (napoved je v članku vedno celo število)."""
    return int(abs(x) + 0.5) * (1 if x >= 0 else -1)


def num(x, d=1):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "–")


def temp(x, d=1):
    return f"{num(x, d)}{NBSP}°C"


def ti(x):
    """Napovedana temperatura: celo število (pravilo iz docs/slog-pisanja.md, razdelek 8)."""
    return f"{num(rnd(x), 0)}{NBSP}°C"


def dm(d):
    return f"{d.day}. {d.month}."


def dlong(d):
    return f"{d.day}. {_MES[d.month]}"


# ───────────────────────── posnetek podatkov ─────────────────────────

def _station_now():
    """Zunanji senzor iz zadnjega urnega izrisa na naslovnici (ura meritve, temperatura, tlak). Notranjih polj ni."""
    h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.search(r"<!-- WX-STATIC:START.*?<!-- WX-STATIC:END -->", h, re.S)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(0))) if m else ""
    ts = re.search(r"ob (\d\d:\d\d) ?, (\d+)\. decembra 2026", t)
    tp = re.search(r"temperatura (-?\d+,\d) °C", t)
    pr = re.search(r"zračni tlak (\d+) hPa", t)
    assert ts and tp and pr, "urni izris naslovnice nima pričakovanih polj"
    return {"cas": ts.group(1), "dan": int(ts.group(2)), "temp_c": float(tp.group(1).replace(",", ".")),
            "tlak_hpa": int(pr.group(1))}


def fetch_snapshot():
    req = urllib.request.Request(WORKER + "/crnivec-drsi", headers={"User-Agent": WORKER_UA})
    drsi = json.load(urllib.request.urlopen(req, timeout=30))
    assert drsi.get("ok"), drsi
    live = json.load(open(os.path.join(ROOT, "napoved-modela-live.json"), encoding="utf-8"))
    frozen = json.load(open(os.path.join(ROOT, "napoved-modela.json"), encoding="utf-8"))
    W = json.load(open(os.path.join(ROOT, "data", "winter-data.json"), encoding="utf-8"))
    R = json.load(open(os.path.join(ROOT, "data", "snegofili-recica.json"), encoding="utf-8"))
    keep = ("date", "tmin", "tmax", "tmin_sd", "p_frost", "night_regime", "om_tmin", "om_tmax", "om_precip", "wn2")
    snap = {
        "posnetek": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "drsi": {"vir": drsi["vir"], "postaje": {k: drsi["postaje"][k] for k in ("crnivec", "gornji_grad")}},
        "postaja_zdaj": _station_now(),
        "mtr_live": {"generated_at": live["generated_at"], "days": [{k: d.get(k) for k in keep} for d in live["days"]]},
        "mtr_zamrznjena": {"generated_at": frozen["generated_at"], "days": [{k: d.get(k) for k in keep} for d in frozen["days"]]},
        "inverzija_dnevno": W["heating_index"]["daily"],
        "inverzija_posodobljeno": W["generated_at"],
        "poledica_dnevno": W["black_ice_outlook"]["daily"],
        "zagon_jutra": W["warmup"]["mornings"],
        "sneg_rocno": R["meritve"][-5:],
    }
    json.dump(snap, open(SNAP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("✓ posnetek:", os.path.relpath(SNAP, ROOT))


def load_snapshot():
    s = json.load(open(SNAP, encoding="utf-8"))
    assert s["posnetek"][:10] == ARTICLE_DATE.isoformat(), s["posnetek"]
    return s


def load_history():
    H = json.load(open(HISTORY, encoding="utf-8"))
    H = H.get("days", H)
    return {d: v for d, v in H.items() if d <= LAST_DAY and v.get("src") != "era5"}


# ───────────────────────── fotografije ─────────────────────────

PHOTOS = [   # (datoteka, izvirnik, širina v px, alt)
    ("foto-1.jpg", "DSC_0027.jpg", 1280,
     "Zasnežen in osirel gozd v dolini, nad njim sonce, ki osvetli meglo v oranžnih odtenkih."),
    ("foto-2.jpg", "DSC_0031.jpg", 800,
     "Pogled z višine na zaporedje hribov, med njimi se drži megla, v ospredju osirel gozd, na pobočjih zasnežene njive in kmetije, nebo je oranžno."),
]


def make_photos(src_dir):
    """Iz izvirnikov naredi spletni sliki (zmanjšani, brez EXIF). Izvirniki (4–7 MB) ne gredo v repozitorij."""
    from PIL import Image, ImageOps
    os.makedirs(IMG_DIR, exist_ok=True)
    for name, src, w, _ in PHOTOS:
        im = ImageOps.exif_transpose(Image.open(os.path.join(src_dir, src))).convert("RGB")
        h = round(im.height * w / im.width)
        im = im.resize((w, h), Image.LANCZOS)
        out = os.path.join(IMG_DIR, name)
        im.save(out, "JPEG", quality=82, optimize=True, progressive=True)       # brez exif=: metapodatkov ni
        print(f"✓ {os.path.relpath(out, ROOT)}  {w}×{h}  {os.path.getsize(out) // 1024} kB")


def photo_html(i, caption, tall=False):
    name, _, w, alt = PHOTOS[i]
    from PIL import Image
    iw, ih = Image.open(os.path.join(IMG_DIR, name)).size
    return (f'<figure class="mi-photo{" mi-tall" if tall else ""}"><img src="/img/blog/{SLUG}/{name}" alt="{alt}" '
            f'width="{iw}" height="{ih}" loading="lazy" decoding="async"><figcaption>{caption}</figcaption></figure>')


# ───────────────────────── grafi (inline SVG) ─────────────────────────

def nights_chart(ns, fc, ref, w=460):
    """Stolpci: najnižja temperatura noči od 17. 11. do 30. 11., 1. 12. prazen (dan teče), napoved MTR za 2.–4. 12."""
    pl, pr, pt, pb = 34, 10, 22, 30
    h = 260
    ih = h - pt - pb
    iw = w - pl - pr
    d0 = ns[0][0]
    d_end = fc[-1][0]
    slots = (d_end - d0).days + 1
    lo, hi = -10.0, 4.0
    Y = lambda t: pt + ih * (hi - t) / (hi - lo)
    X = lambda d: pl + iw * (d - d0).days / slots
    bw = iw / slots * 0.74
    base = Y(0)
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Najnižja temperatura vsake noči od 17. novembra do 30. novembra in napoved modela MTR za 2., 3. in 4. december" '
         'xmlns="http://www.w3.org/2000/svg">']
    for t in (-10, -5, 0):
        y = Y(t)
        zero = t == 0
        p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{CYAN if zero else GRID}" stroke-width="{1.5 if zero else 1}"'
                 f'{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(f'<text x="{pl - 6}" y="{y + 3.5:.1f}" text-anchor="end" font-size="10.5" fill="{MUTED}">{num(t, 0)}</text>')
    # najhladnejša noč 1. 11.–7. 12. v letih 2019–2025
    yr = Y(ref[0])
    p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{yr:.1f}" y2="{yr:.1f}" stroke="{AMBER}" stroke-width="1.3" stroke-dasharray="5 3"/>')
    p.append(f'<text x="{pl + 4}" y="{yr - 5:.1f}" font-size="10" fill="{AMBER}">{num(ref[0])} °C: najhladnejša noč med 1. 11. in 7. 12. v letih 2019–2025</text>')
    for lab in (datetime.date(2026, 11, 17), datetime.date(2026, 11, 24), datetime.date(2026, 12, 1)):
        x = X(lab) + bw / 2
        p.append(f'<text x="{x:.1f}" y="{h - 10}" text-anchor="middle" font-size="10.5" fill="{MUTED}">{dm(lab)}</text>')
    for d, t in ns:
        y = Y(t)
        col, op = (CYAN, 1) if t <= 0 else (GREY, .38)
        p.append(f'<rect x="{X(d):.1f}" y="{min(y, base):.1f}" width="{bw:.1f}" height="{max(abs(y - base), 1.5):.1f}" rx="1.5" fill="{col}" fill-opacity="{op}">'
                 f'<title>{dm(d)}: najnižja {temp(t)}</title></rect>')
    mn = min(ns, key=lambda r: r[1])
    p.append(f'<text x="{X(mn[0]) + bw / 2:.1f}" y="{Y(mn[1]) + 13:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{INK}" '
             f'stroke="{SURFACE}" stroke-width="3" paint-order="stroke">{num(mn[1])}</text>')
    today = ARTICLE_DATE
    p.append(f'<text x="{X(today) + bw / 2:.1f}" y="{base - 6:.1f}" text-anchor="middle" font-size="9" fill="{MUTED}">danes</text>')
    for d, t in fc:
        y = Y(t)
        p.append(f'<rect x="{X(d):.1f}" y="{min(y, base):.1f}" width="{bw:.1f}" height="{max(abs(y - base), 1.5):.1f}" rx="1.5" fill="{C_MTR}" fill-opacity=".22" '
                 f'stroke="{C_MTR}" stroke-width="1.4" stroke-dasharray="3 2"><title>{dm(d)}: napoved MTR {ti(t)}</title></rect>')
    thu = next(r for r in fc if r[0].weekday() == 3)
    p.append(f'<text x="{X(thu[0]) + bw / 2:.1f}" y="{Y(thu[1]) + 13:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{INK}" '
             f'stroke="{SURFACE}" stroke-width="3" paint-order="stroke">{num(rnd(thu[1]), 0)}</text>')
    p.append("</svg>")
    return "".join(p)


def spread_chart(days, w=460):
    """Za vsako od treh noči: MTR (pas P10–P90), Open-Meteo (točka), WeatherNext 2 (mediana in pas P10–P90)."""
    pl, pr, pt, pb = 74, 24, 8, 30
    rows_per, rh, gap, head = 3, 15, 12, 17
    block = head + rows_per * rh + gap
    h = pt + block * len(days) + pb
    lo, hi = -12.0, 0.0
    iw = w - pl - pr
    X = lambda t: pl + iw * (t - lo) / (hi - lo)
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Napovedana najnižja temperatura za jutro 2., 3. in 4. decembra po treh virih: model MTR, Open-Meteo in WeatherNext 2" '
         'xmlns="http://www.w3.org/2000/svg">']
    base = h - pb + 4
    for t in range(-12, 1, 2):
        x = X(t)
        zero = t == 0
        p.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{pt}" y2="{base - 4}" stroke="{CYAN if zero else GRID}" stroke-width="1"{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(f'<text x="{x:.1f}" y="{base + 11}" text-anchor="middle" font-size="10.5" fill="{MUTED}">{num(t, 0)}</text>')
    p.append(f'<text x="{pl + iw / 2:.1f}" y="{base + 24}" text-anchor="middle" font-size="10" fill="{MUTED}">najnižja temperatura (°C)</text>')
    regime = {"overcast": "pretežno oblačna noč", "clear_calm": "jasna in mirna noč", "mixed": "delno oblačna noč"}
    for i, d in enumerate(days):
        y0 = pt + block * i
        dd = datetime.date.fromisoformat(d["date"])
        p.append(f'<text x="2" y="{y0 + 11}" font-size="11" font-weight="700" fill="{INK}">{_DAN_IM[dd.weekday()]}, {dm(dd)}</text>'
                 f'<text x="{pl + 22}" y="{y0 + 11}" font-size="10.5" fill="{MUTED}">{regime[d["night_regime"]]}</text>')
        rows = [
            ("MTR", C_MTR, d["tmin"], d["tmin"] - 1.2816 * d["tmin_sd"], d["tmin"] + 1.2816 * d["tmin_sd"]),
            ("Open-Meteo", C_OM, d["om_tmin"], None, None),
            ("WN2", C_WN2, d["wn2"]["tmin"]["p50"], d["wn2"]["tmin"]["p10"], d["wn2"]["tmin"]["p90"]),
        ]
        for j, (nm, col, mid, a, b) in enumerate(rows):
            cy = y0 + head + rh * j + rh / 2
            p.append(f'<text x="{pl - 8}" y="{cy + 3.5:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{nm}</text>')
            if a is not None:
                p.append(f'<line x1="{X(a):.1f}" x2="{X(b):.1f}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="{col}" stroke-opacity=".5" stroke-width="5" stroke-linecap="round">'
                         f'<title>{nm}: pas od {ti(a)} do {ti(b)}</title></line>')
            p.append(f'<circle cx="{X(mid):.1f}" cy="{cy:.1f}" r="5" fill="{col}" stroke="{SURFACE}" stroke-width="1.6"><title>{nm}: {ti(mid)}</title></circle>')
            right = X(b if b is not None else mid) + 9
            p.append(f'<text x="{right:.1f}" y="{cy + 3.5:.1f}" font-size="10.5" font-weight="700" fill="{INK}" stroke="{SURFACE}" stroke-width="3" paint-order="stroke">{num(rnd(mid), 0)}</text>')
    p.append("</svg>")
    return "".join(p)


def inversion_chart(days, w=460):
    """Stolpci: modelska jakost inverzije po dnevih (največja razlika toplejše plasti nad dolino in temperature na 2 m)."""
    pl, pr, pt, pb = 30, 10, 22, 36
    h = 220
    ih = h - pt - pb
    iw = w - pl - pr
    n = len(days)
    hi = 10.0
    Y = lambda v: pt + ih * (hi - v) / hi
    slot = iw / n
    bw = slot * 0.56
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Modelska jakost temperaturne inverzije za vsak dan od torka 1. decembra do nedelje 6. decembra" '
         'xmlns="http://www.w3.org/2000/svg">']
    for v in (0, 5, 10):
        p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(f'<text x="{pl - 6}" y="{Y(v) + 3.5:.1f}" text-anchor="end" font-size="10.5" fill="{MUTED}">{v}</text>')
    p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(3):.1f}" y2="{Y(3):.1f}" stroke="{CYAN}" stroke-width="1.3" stroke-dasharray="4 3"/>')
    top = max(days, key=lambda d: d["inversion_strength_c"])
    for i, d in enumerate(days):
        dd = datetime.date.fromisoformat(d["date"])
        v = d["inversion_strength_c"]
        x = pl + slot * i + (slot - bw) / 2
        y = Y(v)
        hot = d is top
        p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{Y(0) - y:.1f}" rx="2" fill="{AMBER}" fill-opacity="{1 if hot else .45}">'
                 f'<title>{_DAN_IM[dd.weekday()]}, {dm(dd)}: jakost inverzije po modelu {num(rnd(v), 0)} °C</title></rect>')
        p.append(f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{INK}">{num(rnd(v), 0)}</text>')
        p.append(f'<text x="{x + bw / 2:.1f}" y="{h - 18}" text-anchor="middle" font-size="10.5" fill="{INK if hot else MUTED}" font-weight="{700 if hot else 400}">{_DAN_KR[dd.weekday()]}</text>')
        p.append(f'<text x="{x + bw / 2:.1f}" y="{h - 6}" text-anchor="middle" font-size="10" fill="{MUTED}">{dm(dd)}</text>')
    p.append("</svg>")
    return "".join(p)


def legend(entries):
    out = []
    for n, c, style in entries:
        if style == "dash":
            sw = f'<i style="background:none;border:1.5px dashed {c}"></i>'
        else:
            sw = f'<i style="background:{c};{"opacity:.5" if style == "op" else ""}"></i>'
        out.append(f"<span>{sw}{n}</span>")
    return '<p class="vs-leg">' + " ".join(out) + "</p>"


STYLE = """<style>
.vs-fig{margin:1.4rem 0;padding:1rem 1rem .8rem;background:var(--card-bg);border:1px solid var(--card-border);border-radius:16px}
.vs-fig figcaption{color:var(--muted);font-size:.88rem;line-height:1.55;margin-top:.6rem}
.vs-fig h3{font-family:'Space Grotesk',sans-serif;font-size:.95rem;margin:0 0 .4rem;color:var(--text)}
.vs-fig svg{display:block;width:100%;height:auto;max-width:560px;margin:0 auto}
.vs-leg{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;font-size:.85rem;color:var(--muted);margin:.2rem 0 .6rem}
.vs-leg i{display:inline-block;width:.8rem;height:.8rem;border-radius:3px;margin-right:.4rem;vertical-align:-.1rem}
.sn-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.6rem;margin:1.3rem 0}
.sn-tile{background:var(--card-bg);border:1px solid var(--card-border);border-radius:14px;padding:.8rem .9rem}
.sn-tile b{display:block;font-family:'Space Grotesk',sans-serif;font-size:2rem;line-height:1.05;color:var(--text)}
.sn-tile b small{font-size:1rem;font-weight:600;color:var(--muted)}
.sn-tile span{display:block;margin-top:.35rem;font-size:.82rem;line-height:1.4;color:var(--muted)}
.sn-tile.sn-warn b{color:#fbbf24}
.vs-note{color:var(--muted);font-size:.82rem;line-height:1.5;margin:-.4rem 0 1.2rem}
.mi-photo{margin:1.5rem 0}
.mi-photo img{display:block;width:100%;height:auto;border-radius:16px}
.mi-photo.mi-tall img{max-width:480px;margin:0 auto}
.mi-photo.mi-tall figcaption{max-width:480px;margin-left:auto;margin-right:auto}
.mi-photo figcaption{color:var(--muted);font-size:.86rem;line-height:1.55;margin-top:.55rem}
</style>"""


def fig(title, inner, caption):
    return f'<figure class="vs-fig"><h3>{title}</h3>{inner}<figcaption>{caption}</figcaption></figure>'


def tiles(items):
    out = []
    for big, small, text, warn in items:
        out.append(f'<div class="sn-tile{" sn-warn" if warn else ""}"><b>{big}{(" <small>" + small + "</small>") if small else ""}</b><span>{text}</span></div>')
    return '<div class="sn-tiles">' + "".join(out) + "</div>"


# ───────────────────────── članek ─────────────────────────

def build_article(H, S):
    last = max(H)
    assert last == LAST_DAY, f"zadnji dan v history.json je {last}"
    ks = sorted(H)
    low = lambda d: H[d].get("tempLow")

    # --- zaporedne zmrzalne noči do 30. 11. ---
    run = 0
    for d in reversed(ks):
        if low(d) is not None and low(d) <= 0:
            run += 1
        else:
            break
    assert run == 8, run
    run_from = datetime.date.fromisoformat(LAST_DAY) - datetime.timedelta(days=run - 1)
    assert run_from == datetime.date(2026, 11, 23), run_from

    # --- jesen (1. 9.–30. 11.): najhladnejša noč po letih ---
    def autumn_min(y):
        ds = [d for d in ks if f"{y}-09-01" <= d <= f"{y}-11-30" and low(d) is not None]
        return min(low(d) for d in ds), min(ds, key=low)
    am = {y: autumn_min(y) for y in YEARS + [2026]}
    assert am[2026][1] == LAST_DAY and am[2026][0] == -2.8, am[2026]
    milder = [y for y in YEARS if am[y][0] > am[2026][0]]
    assert milder == [2022] and am[2022][0] == -2.5, (milder, am)

    # --- najhladnejša noč med 1. 11. in 7. 12. v letih 2019–2025 ---
    win = [(low(d), d) for d in ks if "2019" <= d[:4] <= "2025" and (d[5:7] == "11" or "12-01" <= d[5:] <= "12-07") and low(d) is not None]
    ref = min(win)
    assert ref == (-7.5, "2020-12-01"), ref

    # --- napoved ---
    live = {r["date"]: r for r in S["mtr_live"]["days"]}
    assert sorted(live) == ["2026-12-02", "2026-12-03", "2026-12-04"], sorted(live)
    wed, thu, fri = live["2026-12-02"], live["2026-12-03"], live["2026-12-04"]
    assert datetime.date(2026, 12, 3).weekday() == 3
    assert wed["night_regime"] == "overcast" and thu["night_regime"] == "clear_calm" and fri["night_regime"] == "clear_calm"
    assert rnd(wed["tmin"]) == rnd(wed["om_tmin"]) == -7, (wed["tmin"], wed["om_tmin"])
    assert rnd(thu["tmin"]) == -8 and rnd(thu["om_tmin"]) == -5 and rnd(thu["wn2"]["tmin"]["p50"]) == -6, thu
    assert rnd(thu["wn2"]["tmin"]["p10"]) == -8 and rnd(thu["wn2"]["tmin"]["p90"]) == -3, thu["wn2"]
    assert thu["tmin"] < ref[0], "napoved za četrtek ni več pod najhladnejšo dosedanjo nočjo -- besedilo je treba prenoviti"
    gap_thu = thu["om_tmin"] - thu["tmin"]
    assert abs(gap_thu - 2.9) < .06, gap_thu
    band_lo, band_hi = thu["tmin"] - 1.2816 * thu["tmin_sd"], thu["tmin"] + 1.2816 * thu["tmin_sd"]
    assert (rnd(band_lo), rnd(band_hi)) == (-10, -6), (band_lo, band_hi)
    assert [rnd(r["tmax"]) for r in (wed, thu, fri)] == [2, 5, 6], [r["tmax"] for r in (wed, thu, fri)]
    colder = [d for d in ks if low(d) is not None and low(d) <= -8.0]
    last_cold = colder[-1]
    assert last_cold == "2026-01-12" and low(last_cold) == -14.2, (last_cold, low(last_cold))

    # --- inverzija po modelu ---
    inv = [r for r in S["inverzija_dnevno"] if r["date"] <= "2026-12-06"]
    assert [r["date"][8:] for r in inv] == ["01", "02", "03", "04", "05", "06"]
    assert [rnd(r["inversion_strength_c"]) for r in inv] == [3, 6, 9, 5, 1, 5], [r["inversion_strength_c"] for r in inv]
    assert all(r["level"] == "visoko" for r in S["poledica_dnevno"][:6]), S["poledica_dnevno"]
    heat_high = [r["date"] for r in S["inverzija_dnevno"] if r["level"] == "visoko"][:4]
    assert heat_high == ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"], heat_high

    # --- oblačnost po modelu (jutra) ---
    cl = {m["date"]: m["cloud_pct"] for m in S["zagon_jutra"]}
    assert cl["2026-12-01"] == 100 and cl["2026-12-02"] >= 90 and cl["2026-12-03"] <= 10, cl

    # --- DRSI danes ---
    cr, gg = S["drsi"]["postaje"]["crnivec"], S["drsi"]["postaje"]["gornji_grad"]
    assert cr["ts"] == "2026-12-01T13:06:04.000Z" and gg["ts"][:13] == "2026-12-01T13", (cr["ts"], gg["ts"])
    d_t = cr["temp_c"] - gg["temp_c"]
    assert cr["temp_c"] == -5 and gg["temp_c"] == -2.9 and abs(d_t + 2.1) < .01, (cr["temp_c"], gg["temp_c"])
    assert -4.6 <= d_t <= -1.6                                  # znotraj običajnega razpona za 475 m (−3,1 ± 1,5 °C)
    now = S["postaja_zdaj"]
    assert now["cas"] == "05:48" and now["temp_c"] == -3.0 and now["tlak_hpa"] == 1034, now

    # --- sneg (ročna meritev lastnika) ---
    snow = {m["cas"][:10]: m["cm"] for m in S["sneg_rocno"]}
    assert [m["cas"] for m in S["sneg_rocno"]][-1] == "2026-12-01T06:00:00Z"          # 7.00 po naši uri
    assert snow["2026-12-01"] == 5 and snow["2026-11-28"] == 11, snow

    # --- grafi ---
    ns = [(datetime.date.fromisoformat(d), low(d)) for d in ks if "2026-11-17" <= d <= LAST_DAY]
    assert len(ns) == 14
    fc = [(datetime.date.fromisoformat(r["date"]), r["tmin"]) for r in (wed, thu, fri)]
    f_nights = fig("Najnižja temperatura vsake noči od 17. novembra in napoved MTR",
                   legend([("0 °C ali manj", CYAN, ""), ("nad 0 °C", GREY, "op"), ("napoved MTR (izdana 1. 12.)", C_MTR, "dash"),
                           ("najhladnejša noč 1. 11.–7. 12., 2019–2025", AMBER, "dash")])
                   + nights_chart(ns, fc, ref),
                   "Vsak stolpec je ena noč: najnižja temperatura zraka, ki jo je izmerila postaja IREICA1 (zunanji senzor). "
                   "Črtkani zeleni stolpci so napoved modela MTR za sredo, četrtek in petek. Podatka za današnji dan še ni.")
    spread_days = [wed, thu, fri]
    f_spread = fig("Najnižja temperatura po virih: kje se napovedi razhajajo",
                   legend([("MTR: točka in pas P10–P90", C_MTR, ""), ("Open-Meteo: surov izračun", C_OM, ""),
                           ("WN2: ansambel WeatherNext 2, mediana in pas P10–P90", C_WN2, "")])
                   + spread_chart(spread_days),
                   "Pasovi kažejo, kako negotova je napoved: pri MTR je to ±1,28 standardnega odklona napake modela, pri WeatherNext 2 pa razpon med 10. in 90. percentilom "
                   "64 članov ansambla. Vse vrednosti so napovedi, izdane 1. decembra. Open-Meteo je surov izračun brez popravka za dno doline.")
    f_inv = fig("Jakost inverzije po modelu, od torka do nedelje",
                legend([("jakost inverzije po modelu", AMBER, "op"), ("3 °C: »visoko« ob mirnem vetru (kurilni semafor)", CYAN, "dash")])
                + inversion_chart(inv),
                "Stolpec je največja razlika med najtoplejšo plastjo nad dolino (do približno 1500 m) in temperaturo na 2 m v Rečici, izven poldanskih ur (11.–16.), "
                "ko sonce dolino prevetri. Vir: Open-Meteo, izračun za <a href=\"/zima/kurilni-semafor/\" style=\"color:var(--blue)\">kurilni semafor</a>. "
                "Gre za modelsko oceno, ne za meritev.")

    t_tiles = tiles([
        (str(run), "noči", f"zapored je postaja izmerila 0 °C ali manj, od {run_from.day}. do 30. novembra.", False),
        (num(am[2026][0]), "°C", f"najhladnejša noč letošnje jeseni (30. novembra). Med jesenmi 2020–2025 je bila milejša samo leta 2022 ({temp(am[2022][0])}).", False),
        (num(rnd(thu["tmin"]), 0), "°C", "napoved modela MTR za četrtek, 3. decembra. To bi bila najhladnejša noč od januarja.", True),
    ])
    i_tiles = tiles([
        (num(rnd(inv[2]["inversion_strength_c"]), 0), "°C", "modelska jakost inverzije v četrtek, 3. decembra: najtoplejša plast nad dolino naj bi bila za 9 stopinj toplejša od zraka pri tleh.", True),
        (num(d_t), "°C", "razlika temperature med Črnivcem (903 m) in Gornjim Gradom (428 m) danes ob 14.06. To je običajno ohlajanje z višino, torej inverzije takrat ni bilo.", False),
    ])

    lead = (f"Včeraj zjutraj je postaja v Rečici izmerila <strong>{temp(am[2026][0])}</strong>, najhladnejšo noč letošnje jeseni. "
            f"Model MTR pa za jutro v četrtek, 3. decembra, napoveduje okoli <strong>{ti(thu['tmin'])}</strong>. To bi bila najhladnejša noč od januarja. "
            f"Zanesljivo pa ni: surov izračun Open-Meteo za isto jutro kaže le {ti(thu['om_tmin'])}. "
            "Razliko pojasni <strong>temperaturna inverzija</strong>: ob jasni in mirni noči se hladen zrak zbere na dnu doline, nad njim pa je topleje.")

    p1 = [
        "<strong>Kratek odgovor: mraz se bo ta teden še okrepil, najhladneje pa bo po napovedi v noči na četrtek.</strong> "
        f"Postaja IREICA1 je od {dlong(run_from)} vsako noč izmerila 0 °C ali manj, vendar so bile te noči še blage. "
        f"Najhladnejša je bila 30. novembra ({temp(am[2026][0])}); med jesenmi od 2020 je bila najhladnejša noč milejša samo leta 2022 ({temp(am[2022][0])}).",
        photo_html(0, "Osirel gozd in sonce, ki osvetli meglo nad zasneženo dolino. Foto: Filip Eremita. Arhivski posnetek, ne iz tega tedna."),
        t_tiles,
        f_nights,
        f"Če se napoved uresniči, bo četrtkovo jutro <strong>hladnejše od vseh noči med 1. novembrom in 7. decembrom</strong> v zadnjih šestih letih. "
        f"Doslej najhladneje je bilo 1. decembra 2020 ({temp(ref[0])}). Tako hladno ali hladneje je bilo nazadnje {dlong(datetime.date.fromisoformat(last_cold))} 2026 "
        f"({temp(low(last_cold))}).",
        f"Čez dan bo blizu ničle: MTR napoveduje najvišjo temperaturo okoli {ti(wed['tmax'])} v sredo, {ti(thu['tmax'])} v četrtek in {ti(fri['tmax'])} v petek. "
        "Surov izračun Open-Meteo ne napoveduje padavin. "
        f"Po moji ročni meritvi je v Rečici 1. decembra ob 7.00 ležalo {snow['2026-12-01']} cm snega (28. novembra še {snow['2026-11-28']} cm). "
        "Tanka snežna odeja ob jasni noči običajno še okrepi ohlajanje.",
    ]
    p2 = [
        "Za jutra v sredo, četrtek in petek imamo tri izračune: model MTR (naučen na meritvah postaje), surov Open-Meteo in ansambel Google WeatherNext 2, "
        "pri katerem je prikazana mediana 64 članov in pas od 10. do 90. percentila.",
        f_spread,
        f"V sredo se modela ujemata: MTR in Open-Meteo napovedujeta {ti(wed['tmin'])}. Nebo naj bi bilo takrat pretežno oblačno, kar zadrži toploto ob tleh. "
        f"Razhajanje se pojavi v četrtek, ko MTR pričakuje jasno in mirno noč: <strong>{ti(thu['tmin'])} proti {ti(thu['om_tmin'])} pri Open-Meteo</strong>. "
        f"Mediana WeatherNext 2 je {ti(thu['wn2']['tmin']['p50'])}, razpon pa od {num(rnd(thu['wn2']['tmin']['p10']), 0)} do {ti(thu['wn2']['tmin']['p90'])}.",
        "Zakaj bi bila postaja na dnu doline hladnejša od splošnega modela? Open-Meteo računa na mreži, ki ozke doline ne razloči. "
        "Ob jasni in mirni noči se hladen zrak steka na dno doline in tam obleži. "
        "Po naših podatkih je postaja ob takih nočeh v povprečju za 1,6 °C hladnejša od surovega modela (192 noči). MTR ta popravek pozna.",
        f"Za četrtek je razlika {num(gap_thu)} °C, skoraj dvakrat večja od običajne, zato je ta številka bolj negotova, kot je videti: "
        f"pas negotovosti MTR sega od {num(rnd(band_lo), 0)} do {ti(band_hi)}. "
        "MTR je poskusni model, postaja pa meri šele od novembra 2019, zato je zimskih noči za učenje malo. Zmotiti se je mogoče v obe smeri.",
    ]
    p3 = [
        "Običajno se zrak z višino ohlaja, približno za 0,65 °C na vsakih 100 m. Pri inverziji je obratno: hladen zrak leži na dnu doline, nad njim pa je toplejše. "
        "Nastane, ko se ob jasni noči tla ohladijo s sevanjem, težak hladen zrak pa steče po pobočjih na dno kotline, kjer ga nič ne premeša. "
        'V naši dolini je to pogost pojav; več o njem sem pisal v članku <a href="/blog/reke-megle-temperaturna-inverzija-recica-savinji.html" style="color:var(--blue)">Reke megle nad dolino</a>.',
        photo_html(1, "Plasti hribov nad meglo, ki se drži dolin. Foto: Filip Eremita. Arhivski posnetek, ne iz tega tedna.", tall=True),
        f"<strong>Danes popoldne inverzije ni.</strong> Ob 14.06 je merilna postaja DRSI na Črnivcu (903 m) kazala {temp(cr['temp_c'])}, v Gornjem Gradu (428 m) pa {temp(gg['temp_c'])}. "
        f"Razlika {temp(d_t)} pomeni, da se zrak z višino še ohlaja, približno tako, kot je običajno (za 475 m višinske razlike pričakujemo okoli –3 °C, ±1,5 °C). "
        "Po modelu je bilo nebo danes zjutraj pokrito z oblaki. Podatek je trenutni posnetek in se bo čez dan spreminjal; vir: DRSI.",
        i_tiles,
        "Model Open-Meteo kaže, da se bo to spremenilo. Največja razlika med toplejšo plastjo nad dolino in zrakom pri tleh naj bi bila "
        f"v torek {ti(inv[0]['inversion_strength_c'])}, v sredo {ti(inv[1]['inversion_strength_c'])}, <strong>v četrtek {ti(inv[2]['inversion_strength_c'])}</strong>, "
        f"v petek {ti(inv[3]['inversion_strength_c'])}, v soboto {ti(inv[4]['inversion_strength_c'])} in v nedeljo {ti(inv[5]['inversion_strength_c'])}.",
        f_inv,
        "Model temperaturo po višini pozna samo na nekaj tlačnih nivojih (približno 750, 1500 in 3000 m), zato je to groba ocena. "
        "Najmočnejša inverzija se v četrtek ujema z jasno in mirno nočjo, ko MTR napoveduje najnižjo temperaturo. "
        f"Zato lahko na višinah, kot so Črnivec, Golte ali Menina planina, tiste dni postane topleje kot v Rečici. Ali to drži, bo pokazala meritev: "
        '<a href="https://crnivec.si/" style="color:var(--blue)">crnivec.si</a> kaže Črnivec v primerjavi z dolino v živo.',
    ]
    p4 = [
        "<ul>"
        "<li><strong>Vrt in balkon:</strong> občutljive rastline pokrijte ali prenesite v zavetje pred jutrom v sredo in četrtek. "
        "V mrazišču je lahko hladneje kot pri postaji.</li>"
        "<li><strong>Cesta:</strong> model poledice za Rečico kaže »visoko« za vsak dan do nedelje. Gre za ohlajanje cestišča, ne za dež, "
        'in za modelsko oceno (postaja temperature cestišča ne meri). Več na <a href="/zima/poledica/" style="color:var(--blue)">strani o poledici</a>; '
        'stanje cest preverite na <a href="https://www.promet.si/" style="color:var(--blue)">promet.si</a>.</li>'
        '<li><strong>Kurjenje:</strong> <a href="/zima/kurilni-semafor/" style="color:var(--blue)">kurilni semafor</a> kaže »visoko« od torka do petka. Ob inverziji in brez vetra dim ostane v dolini, '
        'zato po možnosti odložite kurjenje na poznejši čas ali dan z boljšim prevetrenjem.</li>'
        "<li><strong>Nad meglo:</strong> kdor želi sonce, naj poišče višino nad inverzijsko plastjo. "
        'Stran <a href="/zima/nad-meglo/" style="color:var(--blue)">Nad meglo</a> pokaže, do kod seže megla in kateri vrhovi so nad njo.</li>'
        f'<li><strong>Preizkusite sami:</strong> v sredo v igri <a href="{SITE}/napovej/" style="color:var(--blue)">Prehiti model</a> napovejte četrtkovo najnižjo temperaturo. '
        "V četrtek zjutraj bo postaja povedala, kdo je imel prav: MTR, Open-Meteo ali WeatherNext 2.</li>"
        "</ul>",
    ]
    omejitve = [
        "<ul>"
        "<li><strong>Napoved ni meritev.</strong> Podatki o napovedi so z dne 1. decembra (MTR: izdaja ob 8.15). Do četrtka se lahko še precej spremenijo. "
        "MTR je poskusni model, Open-Meteo in WeatherNext 2 sta tuja vira. Nobeden od teh podatkov ni uradno vremensko opozorilo. "
        'Za uradna opozorila spremljajte <a href="https://vreme.arso.gov.si/napoved" style="color:var(--blue)">ARSO</a>.</li>'
        "<li><strong>Jakost inverzije je modelska ocena.</strong> Izračunana je iz temperature na štirih višinah (2 m ter tlačni nivoji 925, 850 in 700 hPa), ne iz meritve. "
        "Višine plasti ne jemljem dobesedno.</li>"
        "<li><strong>Meritev DRSI je posnetek.</strong> Črnivec in Gornji Grad sem prebral 1. decembra ob 14.06; ob drugem času je razlika lahko drugačna, "
        "tudi ob močni inverziji se zrak čez dan pogosto premeša.</li>"
        "<li><strong>Ena postaja, šest zim.</strong> Postaja stoji na dnu doline v Rečici ob Savinji in meri od novembra 2019. Primerjave s prejšnjimi zimami (2019–2025) "
        "so zato omejene, na travi ali v mrazišču je lahko hladneje.</li>"
        "<li><strong>Fotografiji sta arhivski.</strong> Prikazujeta zimsko jutro z meglo v dolinah, ne razmer te dni.</li>"
        "<li><strong>Članek je posnetek stanja na dan objave.</strong> Po četrtku se besedilo ne posodobi samodejno.</li>"
        "</ul>",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate samo z '
        'navedbo avtorja (Filip Eremita, Meteorec) in neposredno povezavo na ta članek. Za prepis ali vdelavo grafov in izračunov se '
        'predhodno dogovorite z avtorjem.</p>',
    ]
    title = "Mraz do –8 °C in inverzija: dolina bo hladnejša od hribov"
    assert len(title) <= 60, len(title)
    desc = ("V noči na četrtek MTR napoveduje do –8 °C, Open-Meteo le –5 °C. Razliko razloži inverzija: v dolini hladno, nad njo topleje. Podatki postaje in modelov.")
    assert len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — mraz", "heading": "Osem zmrzalnih noči zapored, naslednje bodo hladnejše", "id": "mraz", "paragraphs": p1},
        {"label": "02 — napoved", "heading": "Zakaj se modeli razhajajo za tri stopinje", "id": "napoved", "paragraphs": p2},
        {"label": "03 — inverzija", "heading": "Inverzija: danes popoldne je ni, v četrtek bo najmočnejša", "id": "inverzija", "paragraphs": p3},
        {"label": "04 — praktično", "heading": "Kaj lahko naredite?", "id": "prakticno", "paragraphs": p4},
        {"label": "05 — omejitve", "heading": "Česa podatki ne povedo", "id": "omejitve", "paragraphs": omejitve},
    ]

    def nb(h):                                    # »0 °C«, »48 %« se ne smeta prelomiti čez vrstico
        return re.sub(r"(\d) (°C|%|mm|m)\b", lambda m: m.group(1) + NBSP + m.group(2), h)
    lead = nb(lead)
    for sec in sections:
        sec["paragraphs"] = [nb(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["mraz", "inverzija", "zmrzal", "napoved", "podatki"],
        "section_label": "Podatkovna analiza", "og_photo": "night-fog-valley", "og_accent_hex": "#22d3ee",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Viri: postaja IREICA1 (najnižja in najvišja dnevna temperatura od 7. 11. 2019 do 30. 11. 2026, zunanji senzor; ročna meritev snega v Rečici); "
                         "model MTR (živa napoved, izdana 1. 12. 2026 ob 8.15); Open-Meteo (napoved in temperatura na tlačnih nivojih za izračun jakosti inverzije); "
                         "Google WeatherNext 2 (ansambelska napoved prek Open-Meteo); DRSI (ceste.si: Črnivec in Gornji Grad, 1. 12. 2026 ob 14.06)."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
        h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|figcaption|li|p|div)[^>]*>", "\n", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace("&shy;", "").replace(NBSP, " ")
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
    argv = sys.argv
    if "--fetch" in argv:
        fetch_snapshot()
        return
    if "--photos" in argv:
        make_photos(argv[argv.index("--photos") + 1])
        return
    dry, wire, force = "--dry-run" in argv, "--wire" in argv, "--force" in argv
    article = build_article(load_history(), load_snapshot())
    if "--text" in argv:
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
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ftp.TODAY = ARTICLE_DATE.isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, ARTICLE_DATE.year, ARTICLE_DATE.month, now_utc, slug=SLUG, back=("/blog/", "← Vsi članki"),
        og_title="Mraz do –8 °C\nin inverzija", meta_note="podatkovna analiza",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html")
    if wire or "--og" in argv:
        if "--og-photo" in argv:                   # izvirnik v polni ločljivosti; v repozitorij ne gre
            os.environ["DRIVE_PHOTO_PATH"] = argv[argv.index("--og-photo") + 1]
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
