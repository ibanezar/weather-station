#!/usr/bin/env python3
"""
tools/generate_mrzel_december_post.py -- »Mrzel začetek decembra in obeti za naslednji teden« (6. 12. 2026).

Ročni podatkovni članek, nadaljevanje članka z 1. 12. (mraz-in-inverzija-ta-teden-1201). Številke pridejo iz:
  - history.json                      (postaja IREICA1, SAMO zunanja najnižja/najvišja/povprečna temperatura in tlak; dnevi do 5. 12.),
  - data/mrzel-december-1206.json     (posnetek 6. 12. 2026: današnji potek na postaji prek workerja /hourly (samo zunanja polja),
                                       napoved Open-Meteo prek /napoved-om, DRSI, ARSO sneg, MTR, ansambli ECMWF ENS / GEFS / ICON-EPS
                                       iz data/ensemble-forward-log.csv, AO/NAO, stratosfera, izračuni za zimo),
  - data/mraz-inverzija-1201.json     (napoved z 1. 12., ki jo članek preverja),
  - forecast_verification.json        (semafor točnosti: MTR D+1 za 3. 12.).
Posnetek se osveži z `--fetch` (trije klici workerja; ostalo so committane datoteke).
Trditve varujejo assert-i: če se podatki spremenijo, generator pade -- članek je treba prenoviti, ne zaobiti asserta.

Članek je posnetek na dan objave in se ne prepisuje samodejno. Lektura prek workflowa je od 2. 10. 2026 izklopljena;
do ponovnega vklopa ostane slogovni pregled po docs/slog-pisanja.md (`--text` zapiše besedilo za branje).
Notranjih meritev postaje članek ne uporablja (samo zunanji senzor; `/hourly` ima zunanja polja, drugih ne beremo).

Usage:
    python3 tools/generate_mrzel_december_post.py --fetch                  # osveži posnetek podatkov
    python3 tools/generate_mrzel_december_post.py [--dry-run] [--text] [--wire] [--force]
"""
import csv
import datetime
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# skupni pomočniki (ne podvojeni): zapis števil, ploščice, legenda, slog
from generate_mraz_inverzija_post import (  # noqa: E402
    num, temp, ti, rnd, dm, dlong, fig, tiles, legend, STYLE,
    _DAN_IM, _DAN_KR, NBSP, INK, MUTED, GRID, SURFACE, CYAN, AMBER, GREY, C_MTR, C_OM, C_WN2, WORKER, WORKER_UA)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
HISTORY = os.path.join(ROOT, "history.json")
SNAP = os.path.join(ROOT, "data", "mrzel-december-1206.json")
PREV_SNAP = os.path.join(ROOT, "data", "mraz-inverzija-1201.json")
SLUG = "mrzel-zacetek-decembra-obeti-1206"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-mrzel-december.txt")
ARTICLE_DATE = datetime.date(2026, 12, 6)
LAST_DAY = "2026-12-05"                       # zadnji dan v history.json, ki ga članek uporablja
YEARS = list(range(2019, 2026))
# barve ansamblov: modra, oranžna, vijolična + zelena (MTR) -- v tem vrstnem redu preverjene z validate_palette.js
# (dataviz, temna podlaga #0a0f1c: vse PASS, najslabši sosednji par CVD ΔE 17,3). Barve ne menjaj na oko.
C_ECMWF, C_GEFS, C_ICON = "#3987e5", "#d95926", "#9085e9"
ENS = [("ecmwf", "ECMWF ENS", C_ECMWF, "ecmwf_ifs025"), ("gefs", "GEFS", C_GEFS, "gfs025"), ("icon", "ICON-EPS", C_ICON, "icon_seamless")]
ENS_DAYS = [datetime.date(2026, 12, d) for d in range(7, 14)]
ARSO_IDS = {"RADEG-NDA_": "radegunda", "LOGAR-DOL_": "logarska", "ROGLA_": "rogla", "KRVAVEC_": "krvavec"}
ARSO_T1, ARSO_T2 = "2026-12-03T13:20Z", "2026-12-06T14:20Z"


# ───────────────────────── posnetek podatkov ─────────────────────────

def _get(path):
    req = urllib.request.Request(WORKER + path, headers={"User-Agent": WORKER_UA})
    return json.load(urllib.request.urlopen(req, timeout=40))


def _jload(*p):
    return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def fetch_snapshot():
    # 1) današnji potek na postaji (samo zunanja polja)
    obs = [o for o in _get("/hourly")["observations"] if o["obsTimeLocal"].startswith(ARTICLE_DATE.isoformat())]
    assert len(obs) >= 18, len(obs)
    m = [o["metric"] for o in obs]
    danes = {"do": obs[-1]["obsTimeLocal"][11:16], "tmin": min(x["tempLow"] for x in m), "tmax": max(x["tempHigh"] for x in m),
             "vlaga_min": round(min(o["humidityAvg"] for o in obs)), "vlaga_max": round(max(o["humidityAvg"] for o in obs)),
             "tlak_max_hpa": max(x["pressureMax"] for x in m)}
    # 2) napoved Open-Meteo po urah (worker /napoved-om), združena po lokalnih dnevih
    h = _get("/napoved-om")["hourly"]
    days = {}
    for t, tt, pp, p in zip(h["time"], h["temperature_2m"], h["precipitation_probability"], h["precipitation"]):
        d = days.setdefault(t[:10], {"t": [], "mm": 0.0, "pop": 0})
        d["t"].append(tt)
        d["mm"] += p or 0
        d["pop"] = max(d["pop"], pp or 0)
    om = {k: {"tmin": min(v["t"]), "tmax": max(v["t"]), "mm": round(v["mm"], 1), "pop": v["pop"], "n": len(v["t"])} for k, v in days.items()}
    # 3) DRSI
    drsi = _get("/crnivec-drsi")
    assert drsi.get("ok"), drsi
    keep = ("ime", "ts", "temp_c", "vlaga_pct", "veter_kmh", "sunki_kmh", "tmin_c", "tmax_c")
    # 4) ARSO sneg (data/arso-snow-live.csv, Vir: ARSO)
    arso = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "arso-snow-live.csv"), encoding="utf-8")):
        k = ARSO_IDS.get(r["id"])
        if k and r["valid_utc"] in (ARSO_T1, ARSO_T2):
            arso.setdefault(k, {})[r["valid_utc"]] = {"ime": r["name"], "alt_m": float(r["alt_m"]), "t": float(r["t"]), "snow_cm": float(r["snow_cm"])}
    # 5) ansambli (zajem 6. 12.)
    ens = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "ensemble-forward-log.csv"), encoding="utf-8")):
        if r["issued_at"] == ARTICLE_DATE.isoformat() and "2026-12-07" <= r["valid_at"] <= "2026-12-13":
            ens.setdefault(r["model"], {})[r["valid_at"]] = {k: float(r[k]) for k in
                ("n_members", "tmax_p10", "tmax_p50", "tmax_p90", "tmin_p10", "tmin_p50", "tmin_p90", "precip_mean", "p_wet", "p_frost")}
    # 6) ostalo iz committanih datotek
    live = _jload("napoved-modela-live.json")
    kk = ("date", "tmin", "tmax", "tmin_sd", "p_frost", "night_regime", "om_tmin", "om_tmax", "om_precip", "wn2")
    W = _jload("data", "winter-data.json")
    I = _jload("data", "indeksi.json")
    S = _jload("data", "stratosfera.json")
    sn = _jload("napoved-snega.json")
    V = _jload("forecast_verification.json")
    R = _jload("data", "snegofili-recica.json")
    snap = {
        "posnetek": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "danes": danes,
        "open_meteo": om,
        "drsi": {k: {f: drsi["postaje"][k][f] for f in keep} for k in ("crnivec", "gornji_grad")},
        "arso": arso,
        "ansambli": ens,
        "mtr_live": {"generated_at": live["generated_at"], "days": [{k: d.get(k) for k in kk} for d in live["days"]]},
        "mtr_sneg": {"generated_at": sn["generated_at"], "days": [{k: d.get(k) for k in ("date", "p_snow", "tavg", "prec_mm")} for d in sn["days"]]},
        "zima": {"generated_at": W["generated_at"], "inverzija": W["heating_index"]["daily"], "poledica": W["black_ice_outlook"]["daily"],
                 "meja_snezenja": W["snow_line"]["daily"], "zled": W["freezing_rain"]["daily"]},
        "indeksi": {"generated_at": I["generated_at"],
                    "ao_obs": [x for x in I["ao"]["obs"] if x[0] >= "2026-11-22"], "ao_fc": I["ao"]["fc"],
                    "nao_obs": [x for x in I["nao"]["obs"] if x[0] >= "2026-11-22"], "nao_fc": I["nao"]["fc"]},
        "stratosfera": {"generated_at": S["generated_at"], "u60": {d: v["u60"] for d, v in S["history"].items() if d >= "2026-11-01"},
                        "napoved": S["forecast"]},
        "semafor_mtr": {d: V[d]["meteorec"] for d in ("2026-12-02", "2026-12-03")},
        "sneg_rocno": R["meritve"][-3:],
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


# ───────────────────────── grafi (inline SVG) ─────────────────────────

def svg_open(w, h, label):
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">'


def txt(x, y, s, size=10.5, fill=MUTED, anchor="middle", weight=None, halo=False):
    extra = f' font-weight="{weight}"' if weight else ""
    if halo:
        extra += f' stroke="{SURFACE}" stroke-width="3" paint-order="stroke"'
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" fill="{fill}"{extra}>{s}</text>'


def days_chart(rows, w=460):
    """Plavajoči stolpci najnižja–najvišja temperatura po dnevih. rows: (datum, najnižja, najvišja, vrsta: ice|normal|partial)."""
    pl, pr, pt, pb = 32, 10, 22, 34
    h = 270
    ih, iw = h - pt - pb, w - pl - pr
    lo, hi = -10.0, 6.0
    Y = lambda t: pt + ih * (hi - t) / (hi - lo)
    n = len(rows)
    slot = iw / n
    bw = slot * 0.58
    p = [svg_open(w, h, "Najnižja in najvišja temperatura vsakega dne od 26. novembra do 6. decembra; dnevi z najvišjo pod ničlo so označeni")]
    for t in (-10, -5, 0, 5):
        zero = t == 0
        p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{CYAN if zero else GRID}" stroke-width="{1.5 if zero else 1}"'
                 f'{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(txt(pl - 6, Y(t) + 3.5, num(t, 0), anchor="end"))
    for i, (d, a, b, kind) in enumerate(rows):
        x = pl + slot * i + (slot - bw) / 2
        if kind == "ice":
            fill, op, extra = CYAN, 1, ""
        elif kind == "partial":
            fill, op, extra = GREY, .25, f' stroke="{GREY}" stroke-width="1.4" stroke-dasharray="3 2"'
        else:
            fill, op, extra = GREY, .55, ""
        p.append(f'<rect x="{x:.1f}" y="{Y(b):.1f}" width="{bw:.1f}" height="{max(Y(a) - Y(b), 2):.1f}" rx="3" fill="{fill}" fill-opacity="{op}"{extra}>'
                 f'<title>{dm(d)}: od {temp(a)} do {temp(b)}{" (do 20. ure)" if kind == "partial" else ""}</title></rect>')
        if i % 2 == 0 or i == n - 1:
            p.append(txt(x + bw / 2, h - 16, dm(d), size=10))
        p.append(txt(x + bw / 2, Y(a) + 12, num(a, 1), size=9.5, fill=INK, weight=700 if a == min(r[1] for r in rows) else None, halo=True)
                 if a == min(r[1] for r in rows) or kind == "partial" else "")
    p.append(txt(pl + iw / n * (n - 0.5), pt - 8, "danes", size=9.5))
    p.append("</svg>")
    return "".join(p)


def years_chart(avgs, w=460):
    """Vodoravni stolpci: povprečna dnevna temperatura 1.–5. decembra po letih."""
    pl, pr, pt, pb = 40, 44, 14, 30
    rh = 25
    h = pt + rh * len(avgs) + pb
    lo, hi = -3.0, 3.5
    iw = w - pl - pr
    X = lambda t: pl + iw * (t - lo) / (hi - lo)
    p = [svg_open(w, h, "Povprečna dnevna temperatura od 1. do 5. decembra v letih od 2019 do 2026")]
    for t in (-2, 0, 2):
        zero = t == 0
        p.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{pt - 4}" y2="{h - pb + 2}" stroke="{CYAN if zero else GRID}" stroke-width="{1.5 if zero else 1}"'
                 f'{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(txt(X(t), h - 12, num(t, 0)))
    mean_prev = sum(v for y, v in avgs if y < 2026) / sum(1 for y, v in avgs if y < 2026)
    p.append(f'<line x1="{X(mean_prev):.1f}" x2="{X(mean_prev):.1f}" y1="{pt - 4}" y2="{h - pb + 2}" stroke="{AMBER}" stroke-width="1.3" stroke-dasharray="5 3"/>')
    for i, (y, v) in enumerate(avgs):
        cy = pt + rh * i
        cur = y == 2026
        x0, x1 = sorted((X(0), X(v)))
        p.append(txt(pl - 8, cy + rh / 2 + 3.5, str(y), anchor="end", fill=INK if cur else MUTED, weight=700 if cur else None))
        p.append(f'<rect x="{x0:.1f}" y="{cy + 3:.1f}" width="{max(x1 - x0, 1.5):.1f}" height="{rh - 8}" rx="3" fill="{CYAN if cur else GREY}" fill-opacity="{1 if cur else .5}">'
                 f'<title>{y}: povprečje 1.–5. decembra {temp(v)}</title></rect>')
        lx = (x1 + 6) if v >= 0 else (x0 - 6)
        p.append(txt(lx, cy + rh / 2 + 3.5, num(v), anchor="start" if v >= 0 else "end", fill=INK, weight=700 if cur else None))
    p.append("</svg>")
    return "".join(p), mean_prev


def check_chart(nights, w=460):
    """Za vsako od treh noči: MTR (pas ±1,28 SD), Open-Meteo (točka), WN2 (mediana, pas P10–P90) in izmerjena vrednost (navpična črta)."""
    pl, pr, pt, pb = 74, 24, 8, 30
    rows_per, rh, gap, head = 3, 15, 12, 17
    block = head + rows_per * rh + gap
    h = pt + block * len(nights) + pb
    lo, hi = -12.0, 0.0
    iw = w - pl - pr
    X = lambda t: pl + iw * (t - lo) / (hi - lo)
    base = h - pb + 4
    p = [svg_open(w, h, "Napoved z 1. decembra za jutra 2., 3. in 4. decembra po treh virih in izmerjena najnižja temperatura")]
    for t in range(-12, 1, 2):
        zero = t == 0
        p.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{pt}" y2="{base - 4}" stroke="{CYAN if zero else GRID}" stroke-width="1"{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(txt(X(t), base + 11, num(t, 0)))
    p.append(txt(pl + iw / 2, base + 24, "najnižja temperatura (°C)", size=10))
    for i, nt in enumerate(nights):
        y0 = pt + block * i
        dd = nt["date"]
        p.append(txt(2, y0 + 11, f'{_DAN_IM[dd.weekday()]}, {dm(dd)}', size=11, fill=INK, anchor="start", weight=700))
        p.append(txt(pl + 22, y0 + 11, f'izmerjeno {temp(nt["obs"])}', size=10.5, fill=INK, anchor="start"))
        rows = [("MTR", C_MTR, nt["mtr"], nt["mtr"] - nt["mtr_k"], nt["mtr"] + nt["mtr_k"]),
                ("Open-Meteo", C_OM, nt["om"], None, None),
                ("WN2", C_WN2, nt["wn2"], nt["wn2_lo"], nt["wn2_hi"])]
        for j, (nm, col, mid, a, b) in enumerate(rows):
            cy = y0 + head + rh * j + rh / 2
            p.append(txt(pl - 8, cy + 3.5, nm, size=10, anchor="end"))
            if a is not None:
                p.append(f'<line x1="{X(a):.1f}" x2="{X(b):.1f}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="{col}" stroke-opacity=".5" stroke-width="5" stroke-linecap="round">'
                         f'<title>{nm}: pas od {ti(a)} do {ti(b)}</title></line>')
            p.append(f'<circle cx="{X(mid):.1f}" cy="{cy:.1f}" r="5" fill="{col}" stroke="{SURFACE}" stroke-width="1.6"><title>{nm}: {ti(mid)}</title></circle>')
            right = X(b if b is not None else mid) + 9
            p.append(txt(right, cy + 3.5, num(rnd(mid), 0), anchor="start", fill=INK, weight=700, halo=True))
        xo = X(nt["obs"])
        p.append(f'<line x1="{xo:.1f}" x2="{xo:.1f}" y1="{y0 + head - 2}" y2="{y0 + head + rows_per * rh + 2}" stroke="{INK}" stroke-width="2"><title>izmerjeno: {temp(nt["obs"])}</title></line>')
    p.append("</svg>")
    return "".join(p)


def ens_chart(E, mtr, w=460):
    """Dve plošči (najvišja zgoraj, najnižja spodaj): za vsak dan mediana in pas P10–P90 treh ansamblov + MTR (do 9. 12.)."""
    pl, pr = 34, 8
    iw = w - pl - pr
    n = len(ENS_DAYS)
    slot = iw / n
    panels = [("Najvišja temperatura", "tmax", -4.0, 10.0, 142), ("Najnižja temperatura", "tmin", -10.0, 4.0, 142)]
    pt0, gap, pb = 18, 34, 36
    h = pt0 + sum(p[4] for p in panels) + gap + pb
    p = [svg_open(w, h, "Napoved najvišje in najnižje temperature od 7. do 13. decembra: mediana in pas P10–P90 ansamblov ECMWF ENS, GEFS in ICON-EPS ter model MTR")]
    sub = [-0.3, -0.1, 0.1, 0.3]       # odmik stolpca znotraj dneva (delež širine reže)
    y_top = pt0
    for title, key, lo, hi, ph in panels:
        Y = lambda t, y_top=y_top, lo=lo, hi=hi, ph=ph: y_top + ph * (hi - t) / (hi - lo)
        p.append(txt(2, y_top - 6, title, size=11, fill=INK, anchor="start", weight=700))
        for t in range(int(lo), int(hi) + 1, 2 if key == "tmin" else 2):
            if (t - int(lo)) % (4 if key == "tmax" else 2):
                continue
            zero = t == 0
            p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{CYAN if zero else GRID}" stroke-width="{1.5 if zero else 1}"'
                     f'{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
            p.append(txt(pl - 5, Y(t) + 3.5, num(t, 0), anchor="end"))
        for i, d in enumerate(ENS_DAYS):
            cx = pl + slot * (i + 0.5)
            for k, (mk, name, col, _) in enumerate(ENS):
                r = E.get(mk, {}).get(d.isoformat())
                if not r:
                    continue
                x = cx + sub[k] * slot
                a, m, b = r[f"{key}_p10"], r[f"{key}_p50"], r[f"{key}_p90"]
                p.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(b):.1f}" y2="{Y(a):.1f}" stroke="{col}" stroke-opacity=".55" stroke-width="4.5" stroke-linecap="round">'
                         f'<title>{name}, {dm(d)}: pas od {ti(a)} do {ti(b)}</title></line>')
                p.append(f'<circle cx="{x:.1f}" cy="{Y(m):.1f}" r="3.6" fill="{col}" stroke="{SURFACE}" stroke-width="1.4"><title>{name}, {dm(d)}: mediana {ti(m)}</title></circle>')
            mr = mtr.get(d.isoformat())
            if mr:
                x = cx + sub[3] * slot
                v = mr[key]
                p.append(f'<rect x="{x - 3.4:.1f}" y="{Y(v) - 3.4:.1f}" width="6.8" height="6.8" transform="rotate(45 {x:.1f} {Y(v):.1f})" fill="{C_MTR}" stroke="{SURFACE}" stroke-width="1.4">'
                         f'<title>MTR, {dm(d)}: {ti(v)}</title></rect>')
        y_top += ph + gap
    base = h - pb + 14
    for i, d in enumerate(ENS_DAYS):
        cx = pl + slot * (i + 0.5)
        p.append(txt(cx, base, _DAN_KR[d.weekday()], fill=INK))
        p.append(txt(cx, base + 12, dm(d), size=9.5))
    p.append("</svg>")
    return "".join(p)


def ao_chart(obs, fc, today, w=460):
    """AO: izmerjeno (do 4. 12.) in napoved ansambla GEFS (povprečje + pas P10–P90) do 21. 12."""
    pl, pr, pt, pb = 30, 10, 18, 30
    h = 230
    ih, iw = h - pt - pb, w - pl - pr
    d0 = datetime.date.fromisoformat(obs[0][0])
    d1 = datetime.date.fromisoformat(fc[-1]["date"])
    span = (d1 - d0).days
    lo, hi = -3.0, 4.0
    X = lambda d: pl + iw * (d - d0).days / span
    Y = lambda v: pt + ih * (hi - v) / (hi - lo)
    p = [svg_open(w, h, "Arktična oscilacija: izmerjeno od 22. novembra do 4. decembra in napoved ansambla GEFS do 21. decembra")]
    for v in (-2, 0, 2, 4):
        zero = v == 0
        p.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{CYAN if zero else GRID}" stroke-width="{1.5 if zero else 1}"'
                 f'{" stroke-dasharray=\"4 3\"" if zero else ""}/>')
        p.append(txt(pl - 5, Y(v) + 3.5, num(v, 0), anchor="end"))
    band_hi = " ".join(f"{X(datetime.date.fromisoformat(r['date'])):.1f},{Y(r['p90']):.1f}" for r in fc)
    band_lo = " ".join(f"{X(datetime.date.fromisoformat(r['date'])):.1f},{Y(r['p10']):.1f}" for r in reversed(fc))
    p.append(f'<polygon points="{band_hi} {band_lo}" fill="{C_OM}" fill-opacity=".2"><title>pas P10–P90 ansambla GEFS</title></polygon>')
    p.append('<polyline fill="none" stroke="%s" stroke-width="2.2" stroke-linejoin="round" points="%s"/>' % (
        INK, " ".join(f"{X(datetime.date.fromisoformat(d)):.1f},{Y(v):.1f}" for d, v in obs)))
    p.append('<polyline fill="none" stroke="%s" stroke-width="2.2" stroke-dasharray="5 3" stroke-linejoin="round" points="%s"/>' % (
        C_OM, " ".join(f"{X(datetime.date.fromisoformat(r['date'])):.1f},{Y(r['mean']):.1f}" for r in fc)))
    xt = X(today)
    p.append(f'<line x1="{xt:.1f}" x2="{xt:.1f}" y1="{pt - 6}" y2="{h - pb}" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="3 3"/>')
    p.append(txt(xt, pt - 8, "danes", size=9.5, fill=AMBER))
    for d in (datetime.date(2026, 11, 24), datetime.date(2026, 12, 1), datetime.date(2026, 12, 8), datetime.date(2026, 12, 15), datetime.date(2026, 12, 21)):
        p.append(txt(X(d), h - 12, dm(d), size=10))
    p.append("</svg>")
    return "".join(p)


# ───────────────────────── članek ─────────────────────────

def rng(vals, d=0, unit=" °C"):
    """»od –4 do –3 °C« ali »–4 °C«, če se zaokrožena vrednosta ujemata."""
    a, b = rnd(min(vals)), rnd(max(vals))
    if a == b:
        return f"{num(a, 0)}{NBSP}°C"
    return f"od {num(a, 0)} do {num(b, 0)}{NBSP}°C"


def build_article(H, S):
    ks = sorted(H)
    assert max(ks) == LAST_DAY, max(ks)
    low = lambda d: H[d]["tempLow"]
    high = lambda d: H[d]["tempHigh"]

    # --- 1.–5. december po letih ---
    def avg15(y):
        ds = [f"{y}-12-{i:02d}" for i in range(1, 6)]
        assert all(d in H and H[d].get("tempAvg") is not None for d in ds), y
        return sum(H[d]["tempAvg"] for d in ds) / 5
    avgs = [(y, avg15(y)) for y in YEARS + [2026]]
    a26 = avgs[-1][1]
    prev = [v for y, v in avgs if y < 2026]
    mean_prev = sum(prev) / len(prev)
    assert a26 == min(v for _, v in avgs), "letos ni več najhladnejši začetek decembra -- besedilo je treba prenoviti"
    second = min((v, y) for y, v in avgs if y < 2026)
    assert second[1] == 2020 and abs(second[0] - (-1.46)) < .01, second
    warmest = max((v, y) for y, v in avgs if y < 2026)
    assert warmest[1] == 2022 and abs(warmest[0] - 2.5) < .01, warmest
    assert abs(a26 - (-2.16)) < .01 and abs(mean_prev - 0.99) < .01, (a26, mean_prev)

    # --- najhladnejša noč ---
    assert low("2026-12-02") == -8.5
    win = [(low(d), d) for d in ks if "2019" <= d[:4] <= "2025" and (d[5:7] == "11" or "12-01" <= d[5:] <= "12-05") and low(d) is not None]
    ref = min(win)
    assert ref == (-7.5, "2020-12-01"), ref
    assert all(low(d) >= -8.5 for d in ks if d >= "2026-11-01"), "po 1. 11. je bila noč hladnejša od –8,5 °C"
    colder = [d for d in ks if d < "2026-12-02" and low(d) <= -8.5]
    assert colder[-1] == "2026-01-12" and low("2026-01-12") == -14.2, colder[-3:]

    # --- zaporedne zmrzalne noči do 5. 12. ---
    run = 0
    for d in reversed(ks):
        if low(d) <= 0:
            run += 1
        else:
            break
    assert run == 13, run
    run_from = datetime.date.fromisoformat(LAST_DAY) - datetime.timedelta(days=run - 1)
    assert run_from == datetime.date(2026, 11, 23), run_from

    # --- dnevi, ko je ostalo pod ničlo tudi čez dan ---
    ice = [d for d in ks if d >= "2026-11-26" and high(d) < 0]
    assert ice == ["2026-12-01"], ice
    dan = S["danes"]
    assert dan["do"] >= "20:00" and dan["tmin"] == -2.8 and dan["tmax"] == -1.1, dan
    assert (dan["vlaga_min"], dan["vlaga_max"]) == (93, 96), dan
    assert dan["tlak_max_hpa"] > 1037
    higher = [d for d, v in H.items() if v.get("pressureHigh") and v["pressureHigh"] > dan["tlak_max_hpa"]]
    n_p = sum(1 for v in H.values() if v.get("pressureHigh"))
    assert 8 <= len(higher) <= 30 and n_p > 2000, (len(higher), n_p)
    assert all(v["pressureAvg"] >= 1033 for d, v in H.items() if "2026-12-01" <= d <= LAST_DAY)

    # --- ARSO sneg in višinske postaje ---
    A = S["arso"]
    r3 = {k: v[ARSO_T1] for k, v in A.items()}
    r6 = {k: v[ARSO_T2] for k, v in A.items()}
    assert (r3["radegunda"]["snow_cm"], r6["radegunda"]["snow_cm"]) == (8, 6) and (r3["logarska"]["snow_cm"], r6["logarska"]["snow_cm"]) == (11, 12), (r3, r6)
    assert (r6["krvavec"]["t"], r6["rogla"]["t"], r6["radegunda"]["t"], r6["logarska"]["t"]) == (-0.7, -3.8, -4.9, -7.5), r6
    d_kv = r6["krvavec"]["t"] - r6["radegunda"]["t"]
    assert abs(d_kv - 4.2) < .01
    snow_r = {m["cas"][:10]: m["cm"] for m in S["sneg_rocno"]}
    assert snow_r["2026-12-01"] == 5, snow_r
    cr, gg = S["drsi"]["crnivec"], S["drsi"]["gornji_grad"]
    assert cr["ts"][:10] == gg["ts"][:10] == "2026-12-06" and (cr["tmin_c"], cr["tmax_c"], gg["tmin_c"], gg["tmax_c"]) == (-5.4, -4.2, -2.8, -1.5), (cr, gg)

    # --- preverjanje napovedi z 1. 12. ---
    P = json.load(open(PREV_SNAP, encoding="utf-8"))
    pl_days = {r["date"]: r for r in P["mtr_live"]["days"]}
    obs_n = {"2026-12-02": low("2026-12-02"), "2026-12-03": low("2026-12-03"), "2026-12-04": low("2026-12-04")}
    assert list(obs_n.values()) == [-8.5, -5.4, -4.3], obs_n
    nights = []
    for ds, ob in obs_n.items():
        r = pl_days[ds]
        nights.append({"date": datetime.date.fromisoformat(ds), "obs": ob, "mtr": r["tmin"], "mtr_k": 1.2816 * r["tmin_sd"], "om": r["om_tmin"],
                       "wn2": r["wn2"]["tmin"]["p50"], "wn2_lo": r["wn2"]["tmin"]["p10"], "wn2_hi": r["wn2"]["tmin"]["p90"]})
    err = {k: [n[k] - n["obs"] for n in nights] for k in ("mtr", "om", "wn2")}
    mae = {k: sum(abs(x) for x in v) / 3 for k, v in err.items()}
    assert [round(x, 1) for x in err["mtr"]] == [1.5, -2.9, -1.8], err["mtr"]
    assert [round(x, 1) for x in err["om"]] == [1.6, 0.0, 2.0], err["om"]
    assert [round(x, 1) for x in err["wn2"]] == [1.9, -0.3, 0.8], err["wn2"]
    assert mae["mtr"] > mae["om"] > mae["wn2"], mae
    thu = nights[1]
    assert not (thu["mtr"] - thu["mtr_k"] <= thu["obs"] <= thu["mtr"] + thu["mtr_k"]), "meritev je v pasu MTR -- besedilo ne drži več"
    assert nights[0]["wn2_lo"] <= nights[0]["obs"] and thu["wn2_lo"] <= thu["obs"] <= thu["wn2_hi"]
    assert nights[0]["mtr"] - nights[0]["mtr_k"] <= nights[0]["obs"] <= nights[0]["mtr"] + nights[0]["mtr_k"]
    sf = S["semafor_mtr"]["2026-12-03"]
    assert sf["tmin"] == -6.3 and sf["err_tmin"] == 0.9, sf

    # --- ansambli in MTR za obete ---
    E = S["ansambli"]
    em = {mk: E[csvk] for mk, _, _, csvk in ENS}
    assert {k: len(v) for k, v in em.items()} == {"ecmwf": 7, "gefs": 7, "icon": 6}, {k: len(v) for k, v in em.items()}
    mtr = {r["date"]: r for r in S["mtr_live"]["days"]}
    assert sorted(mtr) == ["2026-12-07", "2026-12-08", "2026-12-09"], sorted(mtr)
    om = S["open_meteo"]

    def med(d, key):
        return [em[mk][d][f"{key}_p50"] for mk in em if d in em[mk]]
    # faze vremena (varovala zgodbe)
    assert all(v <= -2.5 for v in med("2026-12-07", "tmin")) and all(v <= -1 for v in med("2026-12-08", "tmin")), (med("2026-12-07", "tmin"), med("2026-12-08", "tmin"))
    assert all(v >= -1 for v in med("2026-12-10", "tmin")) and all(v >= 3 for v in med("2026-12-10", "tmax")), (med("2026-12-10", "tmin"), med("2026-12-10", "tmax"))
    assert all(em[mk]["2026-12-11"]["p_wet"] >= .45 for mk in em), [em[mk]["2026-12-11"]["p_wet"] for mk in em]
    assert all(v <= -1.5 for v in med("2026-12-12", "tmin")) and all(v <= -3 for v in (em["ecmwf"]["2026-12-13"]["tmin_p50"], em["gefs"]["2026-12-13"]["tmin_p50"])), "ohladitev ob koncu tedna ni več v ansamblih"
    assert all(em[mk][d]["p_frost"] >= .7 for mk in ("ecmwf", "gefs") for d in ("2026-12-12", "2026-12-13"))
    assert em["ecmwf"]["2026-12-13"]["tmin_p10"] <= -9
    assert rnd(mtr["2026-12-08"]["tmin"]) == -6 and rnd(mtr["2026-12-08"]["om_tmin"]) == -4 and mtr["2026-12-08"]["night_regime"] == "mixed", mtr["2026-12-08"]
    assert rnd(om["2026-12-08"]["tmin"]) == -5 and rnd(mtr["2026-12-07"]["tmin"]) == -4 and rnd(mtr["2026-12-09"]["tmin"]) == -1
    assert om["2026-12-11"]["mm"] < 1 and om["2026-12-11"]["n"] == 24
    ms = {r["date"]: r for r in S["mtr_sneg"]["days"]}
    assert all(ms[d]["p_snow"] < .03 for d in ("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11")), ms
    Z = S["zima"]
    inv = {r["date"]: r for r in Z["inverzija"]}
    assert [inv[d]["level"] for d in ("2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12")] == ["visoko", "visoko", "visoko", "visoko", "nizko"], inv
    assert [rnd(inv[d]["inversion_strength_c"]) for d in ("2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11")] == [4, 6, 4, 3], inv
    bi = {r["date"]: r["level"] for r in Z["poledica"]}
    assert all(bi[f"2026-12-{d:02d}"] == "visoko" for d in range(6, 11)) and bi["2026-12-11"] == "srednje" and bi["2026-12-12"] == "srednje", bi
    assert all(r["level"] == "nizko" for r in Z["zled"]), Z["zled"]

    # --- indeksi in stratosfera ---
    Ix = S["indeksi"]
    ao_fc = [r for r in Ix["ao_fc"] if r["date"] <= "2026-12-21"]
    ao_obs = Ix["ao_obs"]
    assert ao_obs[0][0] == "2026-11-22" and ao_obs[-1][0] == "2026-12-04", (ao_obs[0], ao_obs[-1])
    aof = {r["date"]: r for r in ao_fc}
    nf = {r["date"]: r for r in Ix["nao_fc"]}
    assert aof["2026-12-06"]["mean"] < -.9 and abs(aof["2026-12-09"]["mean"]) < .2 and aof["2026-12-18"]["mean"] > .8, (aof["2026-12-06"], aof["2026-12-09"], aof["2026-12-18"])
    assert aof["2026-12-18"]["p10"] < -.9 and aof["2026-12-18"]["p90"] > 2.9
    assert nf["2026-12-06"]["mean"] > .8 and abs(nf["2026-12-12"]["mean"]) < .2 and nf["2026-12-21"]["mean"] > .4
    St = S["stratosfera"]
    u_now = St["u60"]["2026-12-05"]
    fcs = {s["date"][:10]: s["u60"] for s in St["napoved"]["steps"]}
    assert St["napoved"]["init"][:10] == "2026-12-06" and fcs["2026-12-16"] > 43 and abs(u_now - 31.43) < .01, (St["napoved"]["init"], fcs.get("2026-12-16"))
    u_min = min(St["u60"].items(), key=lambda t: t[1])
    assert u_min == ("2026-11-12", -3.34), u_min
    assert not any(v < 0 for v in fcs.values())

    # --- grafi ---
    rows = []
    for d in [x for x in ks if "2026-11-26" <= x <= LAST_DAY]:
        rows.append((datetime.date.fromisoformat(d), low(d), high(d), "ice" if high(d) < 0 else "normal"))
    rows.append((ARTICLE_DATE, dan["tmin"], dan["tmax"], "partial"))
    assert len(rows) == 11
    f_days = fig("Najnižja in najvišja temperatura posameznega dne od 26. novembra",
                 legend([("dnevi z najvišjo temperaturo pod 0 °C", CYAN, ""), ("preostali dnevi", GREY, "op"), ("danes, do 20. ure", GREY, "dash")])
                 + days_chart(rows),
                 "Vsak stolpec sega od najnižje do najvišje temperature posameznega dne, izmerjene z zunanjim senzorjem postaje IREICA1. "
                 "Današnji dan še ni končan, črtkana oznaka pa prikazuje podatke do 20. ure.")
    yc, _ = years_chart(avgs)
    f_years = fig("Povprečna dnevna temperatura od 1. do 5. decembra po posameznih letih",
                  legend([("2026", CYAN, ""), ("2019–2025", GREY, "op"), (f"povprečje 2019–2025: {num(mean_prev)} °C", AMBER, "dash")]) + yc,
                  "Postaja meri od novembra 2019, zato je v evidenci sedem predhodnih decembrov. Vsak stolpec prikazuje povprečje petih dnevnih povprečnih temperatur.")
    f_check = fig("Napoved z 1. decembra in izmerjena najnižja temperatura",
                  legend([("MTR: osrednja vrednost in pas ±1,28 SD", C_MTR, ""), ("Open-Meteo: surovi izračun", C_OM, ""), ("WeatherNext 2: mediana in pas P10–P90", C_WN2, ""),
                          ("izmerjeno: postaja IREICA1", INK, "")]) + check_chart(nights),
                  "Navpična bela črta označuje izmerjeno vrednost. Pasovi prikazujejo negotovost napovedi: pri MTR gre za ±1,28 standardnega odklona napake modela, pri WeatherNext 2 pa za razpon med 10. in 90. percentilom 64 članov ansambla. "
                  "Vse napovedi so bile izdane 1. decembra, MTR ob 8.15, za obdobje od enega do treh dni vnaprej.")
    f_ens = fig("Napoved za 7.–13. december: trije ansambli in model MTR",
                legend([("ECMWF ENS (51 članov)", C_ECMWF, ""), ("GEFS (31 članov)", C_GEFS, ""), ("ICON-EPS (40 članov)", C_ICON, ""), ("MTR (do 9. 12.)", C_MTR, "")]) + ens_chart(em, mtr),
                "Pike prikazujejo mediano članov ansambla, črte pa razpon med 10. in 90. percentilom. Za 13. december je napoved ICON-EPS že zunaj njegovega časovnega dosega. "
                "Ansambli računajo na grobi mreži z ločljivostjo 0,25°, zato njihove napovedi za dno ozke doline ob jasnih in mirnih nočeh niso brez napake. "
                "V takšnih razmerah je pri nas temperatura običajno nižja od modelske napovedi.")
    f_ao = fig("Arktična oscilacija: izmerjene vrednosti in napoved GEFS do 21. decembra",
               legend([("izmerjeno (NOAA CPC)", INK, ""), ("napoved GEFS: povprečje članov", C_OM, "dash"), ("pas P10–P90", C_OM, "op")]) + ao_chart(ao_obs, ao_fc, ARTICLE_DATE),
               "Negativen indeks pomeni večjo možnost prodorov hladnega zraka proti jugu, pozitiven pa je povezan z močnejšim zahodnim tokom in pogosto milejšim vremenom v srednji Evropi. "
               "Pas P10–P90 se po 13. decembru močno razširi, zato ansambel ne kaže jasne smeri razvoja.")

    # --- ploščice ---
    t_tiles = tiles([
        (num(a26), "°C", f"povprečna temperatura od 1. do 5. decembra. V enakem obdobju prejšnjih sedmih let je bila povprečna temperatura {num(mean_prev)} °C.", True),
        (num(low("2026-12-02")), "°C", f"najnižja temperatura, izmerjena 2. decembra. Nižja je bila nazadnje 12. januarja, ko je postaja izmerila {temp(low('2026-01-12'))}.", False),
        (str(run), "noči", f"toliko noči zapored je bila najnižja temperatura 0 °C ali manj, in sicer od {run_from.day}. novembra do 5. decembra.", False),
        (num(dan["tlak_max_hpa"], 0), "hPa", f"najvišji zračni tlak, izmerjen danes. Višji tlak je bil zabeležen le v {len(higher)} od {n_p} dni meritev.", False),
    ])

    # --- besedilo (lektorirano 6. 12. 2026) ---
    def dnc(date_str):
        d = datetime.date.fromisoformat(date_str)
        return f"{_DAN_IM[d.weekday()].capitalize()}, {d.day}. {d.month}."

    lead = (f"V prvih petih dneh decembra je postaja na Rečici izmerila povprečno temperaturo <strong>{temp(a26)}</strong>. "
            "To je najhladnejši začetek decembra, odkar postaja meri (od novembra 2019). "
            f"V enakem obdobju prejšnjih sedmih let je bila povprečna temperatura {num(mean_prev)} °C. "
            f"Najnižja temperatura je bila izmerjena v sredo, 2. decembra, in sicer <strong>{temp(low('2026-12-02'))}</strong>. "
            "Mraz bo vztrajal še do srede, nato bo nekoliko mileje. V petek kaže na padavine, ob koncu tedna pa se obeta nova ohladitev.")

    p1 = [
        "<strong>Kratek odgovor: da, tako mrzlega začetka decembra naša postaja še ni izmerila.</strong> "
        f"Povprečna dnevna temperatura od 1. do 5. decembra je znašala {temp(a26)}. Drugi najhladnejši začetek decembra je bil leta 2020, ko je povprečje znašalo {temp(second[0])}, najtoplejši pa leta 2022 z {temp(warmest[0])}. "
        f"Vseh pet noči je bila najnižja temperatura 0 °C ali manj. Najhladneje je bilo 2. decembra, ko se je temperatura spustila na {temp(low('2026-12-02'))}. "
        f"Tako nizke temperature v obdobju od 1. novembra do 5. decembra med letoma 2019 in 2026 še ni bilo. Prejšnji rekord je znašal {temp(ref[0])}, izmerjen pa je bil {ref[1][8:].lstrip('0')}. decembra 2020.",
        t_tiles,
        f_days,
        f"Mraz ni prišel čez noč. Od {run_from.day}. novembra je bila vsaka noč 0 °C ali hladnejša, kar pomeni {run} zaporednih noči. "
        f"Od 26. novembra se je čez dan temperatura nad ničlo dvignila vse dni, razen 1. decembra, ko je bila najvišja temperatura {temp(high('2026-12-01'))}, in danes. "
        f"Do 20. ure je bila današnja najvišja temperatura le {temp(dan['tmax'])}.",
        f_years,
        f"<strong>Danes se temperatura skoraj ni spreminjala.</strong> Od polnoči do 20. ure se je gibala med {temp(dan['tmin'])} in {temp(dan['tmax'])}, relativna vlažnost je bila med {dan['vlaga_min']} in {dan['vlaga_max']} %, "
        f"zračni tlak pa je dosegel {num(dan['tlak_max_hpa'], 0)} hPa. Takšna kombinacija (visok tlak, vlažen zrak in skoraj nespremenjena temperatura) običajno kaže, "
        "da se hladen zrak zadržuje pri dnu doline in se ne premeša.",
        f"Meritve ARSO ob 15.20 to razlago podpirajo. Na Krvavcu (1740 m) je bilo {temp(r6['krvavec']['t'])}, na Rogli (1495 m) {temp(r6['rogla']['t'])}, v Radegundi (794 m) {temp(r6['radegunda']['t'])}, "
        f"v Logarski dolini (776 m) pa {temp(r6['logarska']['t'])}. Na Krvavcu je bil torej zrak za {num(d_kv)} °C toplejši kot v Radegundi, čeprav leži skoraj 950 m višje. "
        "Običajno bi na takšni višinski razliki pričakovali približno 6 °C nižjo temperaturo. To kaže na temperaturno inverzijo, vendar so postaje med seboj oddaljene približno 30 km, zato ne gre za natančno meritev inverzije.",
        f"Na Črnivcu (903 m) danes inverzije ni bilo. DRSI je tam izmeril najnižjo temperaturo {temp(cr['tmin_c'])} in najvišjo {temp(cr['tmax_c'])}, medtem ko je bilo v Gornjem Gradu (428 m) med {num(gg['tmin_c'])} in {temp(gg['tmax_c'])}. "
        "Vir: ARSO, DRSI.",
        f"<strong>Snežna odeja:</strong> Po moji ročni meritvi je na Rečici 1. decembra ob 7.00 ležalo {snow_r['2026-12-01']} cm snega. Od takrat meritve še nisem posodobil. "
        f"Po podatkih ARSO se je snežna odeja v Radegundi med 3. in 6. decembrom zmanjšala z {num(r3['radegunda']['snow_cm'], 0)} na {num(r6['radegunda']['snow_cm'], 0)} cm, v Logarski dolini pa je ostala med "
        f"{num(r3['logarska']['snow_cm'], 0)} in {num(r6['logarska']['snow_cm'], 0)} cm. Mraz torej sneg še ohranja, vendar se snežna odeja počasi zmanjšuje.",
    ]

    p2 = [
        "V prejšnjem članku, objavljenem 1. decembra, sem kot najhladnejše jutro napovedal četrtek, 3. decembra. "
        "Model MTR je takrat kazal –8 °C, surovi izračun Open-Meteo pa –5 °C. Zdaj lahko napovedi primerjamo z dejanskimi meritvami.",
        f_check,
        f"<strong>Najhladneje je bilo že v sredo, 2. decembra ({temp(obs_n['2026-12-02'])}), v četrtek pa je bilo precej mileje ({temp(obs_n['2026-12-03'])}).</strong> "
        f"Vsi trije viri so za sredo napovedali previsoko temperaturo: MTR {ti(nights[0]['mtr'])}, Open-Meteo {ti(nights[0]['om'])}, mediana WeatherNext 2 pa prav tako {ti(nights[0]['wn2'])}. "
        "Izmerjena temperatura je bila še znotraj napovedanega pasu MTR in WeatherNext 2, vendar blizu spodnje meje pasu.",
        f"Za četrtek se je najbolje odrezal surovi izračun Open-Meteo z napovedjo {ti(thu['om'])}. Mediana WeatherNext 2 je bila {ti(thu['wn2'])}, MTR pa je napovedal {ti(thu['mtr'])} "
        f"(nezaokroženo {temp(thu['mtr'])}), zato je bila njegova napoved za {num(abs(err['mtr'][1]))} °C prehladna. "
        f"Izmerjena temperatura je bila zunaj napovedanega pasu MTR, ki je segal od {num(rnd(thu['mtr'] - thu['mtr_k']), 0)} do {ti(thu['mtr'] + thu['mtr_k'])}.",
        f"Povprečna absolutna napaka v teh treh nočeh je bila pri WeatherNext 2 {num(mae['wn2'])} °C, pri Open-Meteo {num(mae['om'])} °C in pri MTR {num(mae['mtr'])} °C. "
        "Za MTR je to slab rezultat, vendar tri noči še zdaleč niso dovolj za oceno kakovosti modela. O njegovi uspešnosti odločajo meritve skozi več mesecev, ki jih lahko spremljate na "
        '<a href="/tocnost-napovedi/" style="color:var(--blue)">semaforju točnosti</a>.',
        f"Poleg tega je šlo za napoved, izdano dva dni vnaprej. Dan pozneje, 2. decembra, je MTR za isto jutro napovedal že {temp(sf['tmin'])}, kar je pomenilo napako {num(sf['err_tmin'])} °C.",
        "Prejšnji članek je napovedal tudi, da bo inverzija najmočnejša v četrtek. Ali je bila napoved pravilna, ne morem preveriti. Višinskih meritev za pretekle dni ne hranim, zato ta del napovedi ostaja brez ocene.",
    ]

    def lo_hi(d, key):
        return rng(med(d, key))
    ew = {mk: em[mk]["2026-12-11"] for mk in em}
    ps = ms['2026-12-11']['p_snow']
    snow_pct = 'manj kot 1 %' if ps < .01 else f"{round(ps * 100)} %"
    pm = [w['precip_mean'] for w in ew.values()]
    p3 = [
        "<strong>Kratek odgovor: do srede bo še mrzlo, od četrtka bo mileje, v petek kaže na padavine, ob koncu tedna pa na novo ohladitev.</strong>",
        "Za sedem dni naprej imam na voljo tri ansamble (ECMWF ENS, GEFS in ICON-EPS) ter model MTR, katerega napoved sega samo do srede. "
        "Ansambel je skupina več izračunov z nekoliko spremenjenimi začetnimi pogoji. Kjer se člani strinjajo, je napoved zanesljivejša, kjer se razhajajo, pa je negotovost večja.",
        f_ens,
        "<ul>"
        f"<li><strong>{dnc('2026-12-07')}, in {_DAN_IM[1]}, 8. 12.: še mrzla jutra.</strong> Mediane ansamblov kažejo najnižje temperature {lo_hi('2026-12-07', 'tmin')} v ponedeljek in {lo_hi('2026-12-08', 'tmin')} v torek. "
        f"MTR napoveduje {ti(mtr['2026-12-07']['tmin'])} in {ti(mtr['2026-12-08']['tmin'])}. Za torek se napoved MTR ({ti(mtr['2026-12-08']['tmin'])}) in surovi izračun Open-Meteo ({ti(mtr['2026-12-08']['om_tmin'])}) razlikujeta za dve stopinji, "
        f"podobno kot v četrtek. Mediane ansamblov so bližje surovemu izračunu, zato bi bil pri napovedi {ti(mtr['2026-12-08']['tmin'])} previden. "
        f"Najvišje dnevne temperature bodo po medianah ansamblov med {num(rnd(min(med('2026-12-07', 'tmax') + med('2026-12-08', 'tmax'))), 0)} in {ti(max(med('2026-12-07', 'tmax') + med('2026-12-08', 'tmax')))}.</li>"
        f"<li><strong>{dnc('2026-12-09')}, in {_DAN_IM[3]}, 10. 12.: mileje, jutra okoli ničle.</strong> Mediana najnižje temperature se bo v sredo dvignila na {lo_hi('2026-12-09', 'tmin')}, v četrtek pa bo {lo_hi('2026-12-10', 'tmin').replace('od ', 'med ').replace(' do ', ' in ')}. "
        f"Najvišje temperature bodo dosegle {lo_hi('2026-12-10', 'tmax')}. Toplejši zrak bo najprej pritekal v višje plasti nad dolino. Model napoveduje <strong>močno temperaturno inverzijo</strong>, najizrazitejšo v sredo. "
        "Zato bo lahko v dolini oblačno ali megleno, drugod po višjih legah pa topleje.</li>"
        f"<li><strong>{dnc('2026-12-11')}: padavine.</strong> Vsaj 0,2 mm padavin napoveduje {num(round(ew['ecmwf']['p_wet'] * 100), 0)} % članov ECMWF ENS, {num(round(ew['gefs']['p_wet'] * 100), 0)} % članov GEFS "
        f"in {num(round(ew['icon']['p_wet'] * 100), 0)} % članov ICON-EPS. Povprečna napovedana količina znaša od {num(min(pm))} do {num(max(pm))} mm. "
        f"Glede na mediane najvišjih temperatur (od {num(min(w['tmax_p50'] for w in ew.values()))} do {num(max(w['tmax_p50'] for w in ew.values()))} °C) bo večinoma deževalo. "
        f"Mediana najnižje temperature pri ECMWF ENS je {ti(ew['ecmwf']['tmin_p50'])}, zato v hladnejšem delu ansambla mokri sneg ni izključen. "
        f"Model MTR sneženja ne pričakuje: verjetnost novega snega v količini vsaj 1 cm v Gornjem Gradu ocenjuje na {snow_pct}. Postaja IREICA1 snežne odeje ne meri.</li>"
        f"<li><strong>{dnc('2026-12-12')}, in {_DAN_IM[6]}, 13. 12.: nova ohladitev.</strong> Mediane najnižjih temperatur bodo v soboto {lo_hi('2026-12-12', 'tmin').replace('od ', 'od ')}. "
        f"V nedeljo bo mediana pri ECMWF ENS {ti(em['ecmwf']['2026-12-13']['tmin_p50'])}, pri GEFS pa {ti(em['gefs']['2026-12-13']['tmin_p50'])}. "
        f"Delež članov z napovedano zmrzaljo bo od {num(round(min(em['ecmwf']['2026-12-12']['p_frost'], em['gefs']['2026-12-12']['p_frost']) * 100), 0)} do "
        f"{num(round(max(em['ecmwf']['2026-12-13']['p_frost'], em['gefs']['2026-12-13']['p_frost']) * 100), 0)} %. "
        f"Razpon med napovedmi je velik: pri ECMWF ENS sega pas za nedeljo vse do {ti(em['ecmwf']['2026-12-13']['tmin_p10'])}.</li>"
        "</ul>",
    ]

    p4 = [
        "V teh dneh vztraja visok zračni tlak. Dnevno povprečje na postaji je od 1. decembra vsak dan preseglo 1033 hPa. "
        "Ob jasnih in mirnih nočeh ali pod nizko oblačnostjo takšne razmere spodbujajo kopičenje hladnega zraka v dolini.",
        "Za obdobje po 13. decembru spremljam še tri širše kazalnike. "
        'Podrobneje jih razlagata strani <a href="/indeksi/" style="color:var(--blue)">Indeksi AO, NAO in ENSO</a> ter <a href="/stratosfera/" style="color:var(--blue)">Stratosfera</a>.',
        f_ao,
        f"<strong>Arktična oscilacija (AO)</strong> je danes približno {num(aof['2026-12-06']['mean'])}, torej negativna. Do 9. decembra naj bi se približala ničli, okoli 18. decembra pa naj bi povprečje ansambla GEFS znašalo približno +{num(aof['2026-12-18']['mean'])}. "
        f"Pas P10–P90 je takrat širok: od {num(aof['2026-12-18']['p10'])} do +{num(aof['2026-12-18']['p90'])}. "
        "Izmerjena vrednost AO (NOAA CPC) in napoved GEFS izhajata iz različnih virov, zato skok med 4. in 6. decembrom (z +0,8 na –1,0) berite previdno.",
        f"<strong>Severnoatlantska oscilacija (NAO)</strong> je danes +{num(nf['2026-12-06']['mean'])}, torej pozitivna. Okoli 12. decembra naj bi se približala ničli, do 21. decembra pa naj bi se vrnila na približno +{num(nf['2026-12-21']['mean'])}.",
        f"<strong>Polarni vrtinec</strong> se je po zelo šibkem novembru, ko je hitrost zahodnega zonalnega vetra na višini 10 hPa pri 60° severne zemljepisne širine 12. novembra padla na {num(u_min[1], 1)} m/s, močno okrepil. "
        f"Petega decembra je znašala {num(u_now, 1)} m/s, model GFS pa do 16. decembra napoveduje povečanje na {num(fcs['2026-12-16'], 1)} m/s. Nenadne stratosferske otoplitve (SSW) v napovedi ni.",
        "Iz teh podatkov ne bi sklepal, da nas čaka dolgotrajen mraz vse do božiča. Prav tako ni jasnega signala za dolgotrajno otoplitev. "
        "Po splošnem pravilu pozitivna AO in NAO ter močan polarni vrtinec pomenijo močnejši zahodni zračni tok in pogosto milejše, vlažnejše vreme, negativna AO pa je povezana z večjo možnostjo prodorov hladnega zraka proti jugu. "
        "Za dolino na Rečici teh povezav nismo posebej preverjali, ansambel pa se po 13. decembru močno razhaja. Zato naj vam ti kazalniki služijo kot širši namig, ne kot konkretna napoved za našo dolino.",
    ]

    p5 = [
        "<ul>"
        "<li><strong>Cesta:</strong> Model poledice za Rečico kaže visoko stopnjo tveganja od danes do četrtka ter srednjo v petek in soboto. Gre za oceno ohlajanja cestišča, ne za žled, katerega tveganje model vse dni ocenjuje kot nizko. "
        'Postaja temperature cestišča ne meri. Več informacij najdete na <a href="/zima/poledica/" style="color:var(--blue)">strani o poledici</a>, stanje cest pa spremljajte na <a href="https://www.promet.si/" style="color:var(--blue)">promet.si</a>. '
        "V petek bodite posebej pozorni, saj bodo padavine nastopile ob temperaturah okoli ničle.</li>"
        "<li><strong>Kurjenje:</strong> <a href=\"/zima/kurilni-semafor/\" style=\"color:var(--blue)\">Kurilni semafor</a> kaže srednjo stopnjo danes in jutri, od torka do petka pa visoko. "
        f"Modelirana jakost temperaturne inverzije znaša od torka do petka {num(rnd(inv['2026-12-08']['inversion_strength_c']), 0)}, {num(rnd(inv['2026-12-09']['inversion_strength_c']), 0)}, {num(rnd(inv['2026-12-10']['inversion_strength_c']), 0)} in {num(rnd(inv['2026-12-11']['inversion_strength_c']), 0)} °C. "
        "Ob inverziji in brezvetrju se dim zadržuje v dolini. Kurite s suhimi drvmi in ne več, kot je nujno.</li>"
        "<li><strong>Nad meglo:</strong> Če pogrešate sonce, poiščite višje lege nad inverzijsko plastjo. "
        'Stran <a href="/zima/nad-meglo/" style="color:var(--blue)">Nad meglo</a> prikazuje, do katere višine sega megla.</li>'
        "<li><strong>Vrt in balkon:</strong> V ponedeljek in torek še zaščitite občutljive rastline. Mraz se vrača ob koncu tedna.</li>"
        f'<li><strong>Preizkusite se:</strong> V ponedeljek v igri <a href="{SITE}/napovej/" style="color:var(--blue)">Prehiti model</a> napovejte najnižjo temperaturo za torkovo jutro. '
        f"MTR napoveduje {ti(mtr['2026-12-08']['tmin'])}, Open-Meteo pa {ti(mtr['2026-12-08']['om_tmin'])}. Zjutraj bo postaja pokazala, kdo je imel prav.</li>"
        "</ul>",
    ]
    omejitve = [
        "<ul>"
        "<li><strong>Napoved ni meritev.</strong> Vse napovedi so z dne 6. decembra (MTR: izdaja ob 14.55). Napoved za sedem dni vnaprej se lahko še precej spremeni. "
        "MTR je poskusni model, Open-Meteo, ECMWF, NOAA in DWD pa so tuji viri. Nobeden od teh podatkov ni uradno vremensko opozorilo. Za uradna opozorila spremljajte "
        '<a href="https://vreme.arso.gov.si/napoved" style="color:var(--blue)">ARSO</a>.</li>'
        "<li><strong>Ansambli niso prilagojeni razmeram v dolini.</strong> Računajo na mreži z ločljivostjo 0,25°, zato so ob jasnih in mirnih nočeh njihove napovedi za našo dolino običajno previsoke. "
        "MTR takšen popravek upošteva, vendar je v treh preverjenih nočeh naredil večjo napako kot surovi izračun.</li>"
        "<li><strong>Današnji dan še ni končan.</strong> Najnižja in najvišja temperatura za danes veljata do 20. ure. Arhiv postaje dan zaključi jutri. Povprečja za obdobje od 1. do 5. decembra so izračunana samo iz zaključenih dni.</li>"
        "<li><strong>Višinske postaje niso na isti lokaciji.</strong> Krvavec, Rogla, Radegunda in Logarska dolina so različni kraji, oddaljeni do 30 km. Njihove temperaturne razlike kažejo splošno sliko, ne pa natančne vrednosti inverzije.</li>"
        "<li><strong>Kazalniki AO, NAO in stratosferske razmere so širše ozadje.</strong> Njihove napovedne moči za Rečico nismo izmerili.</li>"
        "<li><strong>Ena postaja, sedem decembrov.</strong> Postaja stoji na dnu doline in meri od novembra 2019. Trditev o najhladnejšem začetku decembra velja za to obdobje meritev, ne za dolgo podnebno obdobje.</li>"
        "<li><strong>Članek je posnetek stanja na dan objave.</strong> Besedilo se ne posodablja samodejno.</li>"
        "</ul>",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave na ta članek. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]
    title = "Mrzel začetek decembra in obeti za naslednji teden"
    assert len(title) <= 60, len(title)
    desc = (f"Prvih pet dni decembra je bilo na Rečici najhladnejših od leta 2019: povprečno {num(a26)} °C, najnižja {num(low('2026-12-02'))} °C. "
            "Kaj za naslednji teden kažejo ansambli?")
    assert len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — izmerjeno", "heading": "Najhladnejši začetek decembra, odkar postaja meri", "id": "izmerjeno", "paragraphs": p1},
        {"label": "02 — preverjanje", "heading": "Napoved z 1. decembra: sreda je bila hladnejša, četrtek milejši", "id": "preverjanje", "paragraphs": p2},
        {"label": "03 — naslednji teden", "heading": "Do srede še mraz, v petek padavine, ob koncu tedna spet hladneje", "id": "teden", "paragraphs": p3},
        {"label": "04 — širša slika", "heading": "Za dolgotrajen mraz do božiča v kazalnikih ni jasnega signala", "id": "sirsa-slika", "paragraphs": p4},
        {"label": "05 — praktično", "heading": "Kaj lahko naredite?", "id": "prakticno", "paragraphs": p5},
        {"label": "06 — omejitve", "heading": "Česa podatki ne povedo?", "id": "omejitve", "paragraphs": omejitve},
    ]

    def nb(h):                                    # »0 °C«, »48 %« se ne smeta prelomiti čez vrstico
        return re.sub(r"(\d) (°C|%|mm|cm|hPa|m/s|m\b)", lambda m: m.group(1) + NBSP + m.group(2), h)
    lead = nb(lead)
    for sec in sections:
        sec["paragraphs"] = [nb(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["mraz", "december", "zmrzal", "napoved", "podatki"],
        "section_label": "Podatkovna analiza", "og_photo": "night-fog-valley", "og_accent_hex": "#22d3ee",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Viri: postaja IREICA1 (najnižja, najvišja in povprečna dnevna temperatura ter zračni tlak od 7. 11. 2019 do 5. 12. 2026; potek meritev 6. 12. do 20. ure, samo zunanji senzor; ročna meritev snega na Rečici); "
                         "model MTR (živa napoved, izdana 6. 12. 2026); Open-Meteo (napoved in ansambli ECMWF ENS, GEFS in ICON-EPS, zajem 6. 12.); Google WeatherNext 2 (prek Open-Meteo); "
                         "ARSO (višina snežne odeje in temperatura na postajah Krvavec, Rogla, Radegunda in Logarska dolina, 3. in 6. 12.); DRSI (ceste.si: Črnivec in Gornji Grad, 6. 12. 2026); "
                         "NOAA CPC in GEFS (AO, NAO); NOAA GFS (zonalni veter na 10 hPa pri 60° severne zemljepisne širine); izračuni za zimo (inverzija, poledica, žled) po Open-Meteo."),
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
        og_title="Mrzel začetek\ndecembra", meta_note="podatkovna analiza",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html")
    if wire or "--og" in argv:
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
