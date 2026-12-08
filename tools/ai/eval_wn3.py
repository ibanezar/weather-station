#!/usr/bin/env python3
"""
tools/ai/eval_wn3.py — WeatherNext 3 proti meritvi IREICA1 in ostalim modelom (interno, nič ne gre na stran).

Viri:
  data/wn3-forward-log.csv, data/wn3-archive.csv  — WN3 (arhiv: teki pred izidom, 2024 …) (tek 00 UTC; dnevni ekstremi ensemblskega povprečja urnih vrednosti)
  data/forecast-archive.csv                         — Open-Meteo modeli (previous_dayN, isti lead_days)
  forecast_verification.json                        — MTR (samo D+1, zamrznjena napoved izpred dneva)
  history.json                                      — meritev (samo zunanja polja, brez dni src == era5)

Primerja se SAMO na dnevih, ko imajo napoved vsi primerjani viri in meritev (parno). Razlika WN3 − vir je »izstopa«, če
interval ±1,96 SE parnih razlik ne vključuje ničle (optimistično: sosednji dnevi so soodvisni). Teki pred izidom WN3
(RELEASE_DATE, 3. 9. 2026) so naknadno izračunani in so lahko v učnem obdobju; poročilo jih vedno loči.

Opombi pri primerjavi:
  - WN3 lead_days = lokalni dan − dan teka 00 UTC; Open-Meteo previous_dayN je tek ~N dni prej (ne nujno 00 UTC).
  - WN3 tmax/tmin sta iz ensemblskega POVPREČJA (gladko), zato je pri ekstremih pričakovan rahel odmik proti sredini.
  - p10/p90 sta najmanj urnega p10 / največ urnega p90: to NI 10./90. percentil dnevnega ekstrema, pokritost je približek.

Usage: python3 tools/ai/eval_wn3.py [--lead 1] [--md docs/analiza-wn3.md]
       python3 tools/ai/eval_wn3.py --cells [--lead 1]   # katera celica 0,05° okoli Rečice se najbolje ujema z meritvijo
"""
import argparse
import csv
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from log_wn3 import CELL_0P05, RELEASE_DATE  # noqa: E402

WN3 = "wn3"
OM_MODELS = {"ecmwf_ifs025": "ECMWF IFS", "icon_seamless": "ICON", "best_match": "Open-Meteo",
             "ecmwf_aifs025_single": "AIFS", "google_weathernext2_ensemble_mean": "WN2"}
WET_MM = 0.2   # isti prag mokrega dne kot WET_DAY_MM v verify_forecasts.py


def load_obs():
    h = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    out = {}
    for d, r in h.items():
        if r.get("src") == "era5":
            continue
        if r.get("tempHigh") is None or r.get("tempLow") is None:
            continue
        out[d] = {"tmax": r["tempHigh"], "tmin": r["tempLow"], "precip": r.get("precipTotal")}
    return out


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_wn3(lead):
    """{valid_at: {tmax, tmin, precip, p90, p10, issued}}; dnevnik naprej ima prednost pred backfillom za isti dan."""
    out = {}
    for name in ("wn3-archive.csv", "wn3-forward-log.csv"):   # arhiv = teki pred izidom (ločen razdelek poročila)
        p = os.path.join(ROOT, "data", name)
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r["lead_days"] != str(lead):
                continue
            out[r["valid_at"]] = {"tmax": _f(r["tmax_c"]), "tmin": _f(r["tmin_c"]), "precip": _f(r["precip_mm"]),
                                  "p90": _f(r.get("tmax_p90_c")), "p10": _f(r.get("tmin_p10_c")),
                                  "issued": r["issued_at"]}
    return out


def load_om(lead):
    out = {}
    p = os.path.join(ROOT, "data", "forecast-archive.csv")
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r["lead_days"] != str(lead) or r["model"] not in OM_MODELS:
            continue
        out.setdefault(r["model"], {})[r["valid_at"]] = {"tmax": _f(r["tmax_c"]), "tmin": _f(r["tmin_c"]),
                                                         "precip": _f(r["precip_mm"])}
    return out


def load_mtr():
    v = json.load(open(os.path.join(ROOT, "forecast_verification.json"), encoding="utf-8"))
    out = {}
    for d, e in v.items():
        m = e.get("meteorec") or {}
        if m.get("tmax") is not None and m.get("tmin") is not None:
            out[d] = {"tmax": m["tmax"], "tmin": m["tmin"], "precip": None}
    return out


def stats(errs):
    n = len(errs)
    if not n:
        return None
    mae = sum(abs(e) for e in errs) / n
    bias = sum(errs) / n
    return {"n": n, "mae": mae, "bias": bias}


def paired(a, b):
    """Parna razlika |a| − |b| absolutnih napak: povprečje in 1,96 SE."""
    d = [abs(x) - abs(y) for x, y in zip(a, b)]
    n = len(d)
    if n < 2:
        return None
    m = sum(d) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
    return m, 1.96 * sd / math.sqrt(n)


def compare(obs, wn3, others, var, days):
    """Za vsak drugi vir: parni dnevi, MAE WN3 / vir, razlika. Vrne seznam vrstic."""
    rows = []
    for key, label, src in others:
        common = [d for d in days if d in src and src[d].get(var) is not None and wn3[d].get(var) is not None]
        if len(common) < 5:
            continue
        ew = [wn3[d][var] - obs[d][var] for d in common]
        eo = [src[d][var] - obs[d][var] for d in common]
        sw, so, pd = stats(ew), stats(eo), paired(ew, eo)
        rows.append({"label": label, "n": len(common), "wn3": sw, "other": so, "diff": pd})
    return rows


def coverage(obs, wn3, days):
    """Delež dni, ko je meritev Tmax ≤ p90 in Tmin ≥ p10 (približek, glej docstring)."""
    hi = [obs[d]["tmax"] <= wn3[d]["p90"] for d in days if wn3[d]["p90"] is not None]
    lo = [obs[d]["tmin"] >= wn3[d]["p10"] for d in days if wn3[d]["p10"] is not None]
    return (sum(hi) / len(hi) if hi else None, len(hi), sum(lo) / len(lo) if lo else None, len(lo))


def wet_table(obs, wn3, days):
    tp = fp = fn = tn = 0
    for d in days:
        o, f = obs[d].get("precip"), wn3[d].get("precip")
        if o is None or f is None:
            continue
        ow, fw = o >= WET_MM, f >= WET_MM
        tp += ow and fw
        fp += (not ow) and fw
        fn += ow and not fw
        tn += (not ow) and (not fw)
    return tp, fp, fn, tn


def fmt(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def report(lead):
    obs = load_obs()
    wn3 = load_wn3(lead)
    om = load_om(lead)
    others = [(k, OM_MODELS[k], om.get(k, {})) for k in OM_MODELS]
    if lead == 1:
        others.append(("mtr", "MTR", load_mtr()))
    lines = [f"## WeatherNext 3 proti IREICA1, D+{lead}", ""]
    rel = RELEASE_DATE.isoformat()
    periods = [("po izidu (teki od %s, pošteno merilo)" % rel, lambda d, w: w["issued"] >= rel),
               ("pred izidom (naknadno izračunani teki, lahko učno obdobje)", lambda d, w: w["issued"] < rel)]
    for title, pred in periods:
        days = sorted(d for d, w in wn3.items() if d in obs and pred(d, w))
        lines.append(f"### {title}: {len(days)} dni z meritvijo")
        if len(days) < 5:
            lines += ["", "Premalo dni za oceno.", ""]
            continue
        lines.append(f"Obdobje {days[0]} – {days[-1]}.")
        for var, name in (("tmax", "Tmax"), ("tmin", "Tmin")):
            ew = stats([wn3[d][var] - obs[d][var] for d in days])
            lines += ["", f"**{name}** — WN3 sam: MAE {fmt(ew['mae'])} °C, pristranskost {fmt(ew['bias'])} °C (n = {ew['n']})", "",
                      "| vir | dni | MAE WN3 | MAE vira | pristr. WN3 | pristr. vira | WN3 − vir (±1,96 SE) |",
                      "|---|---|---|---|---|---|---|"]
            for r in compare(obs, wn3, others, var, days):
                m, ci = r["diff"]
                flag = " **izstopa**" if abs(m) > ci else ""
                lines.append(f"| {r['label']} | {r['n']} | {fmt(r['wn3']['mae'])} | {fmt(r['other']['mae'])} | "
                             f"{fmt(r['wn3']['bias'])} | {fmt(r['other']['bias'])} | {fmt(m)} ± {fmt(ci)}{flag} |")
        hi, nhi, lo, nlo = coverage(obs, wn3, days)
        if nhi:
            lines += ["", f"Razpon: Tmax ≤ največ urnega p90 v {fmt(100 * hi, 0)} % dni (n = {nhi}), "
                          f"Tmin ≥ najmanj urnega p10 v {fmt(100 * lo, 0)} % dni (n = {nlo}). Pričakovano bi bilo ~90 %, "
                          "a to ni pravi percentil dnevnega ekstrema."]
        tp, fp, fn, tn = wet_table(obs, wn3, days)
        n = tp + fp + fn + tn
        if n:
            lines += ["", f"Moker dan (≥ {fmt(WET_MM, 1)} mm): zadetih {tp}, lažnih alarmov {fp}, zgrešenih {fn}, "
                          f"pravilno suhih {tn} (pravilnih {fmt(100 * (tp + tn) / n, 0)} %)."]
        lines.append("")
    lines += ["Parna primerjava samo na skupnih dnevih; razlika »izstopa«, če interval ne vključuje ničle "
              "(optimistično, sosednji dnevi so soodvisni). Negativna razlika = WN3 je bil bližje meritvi.", ""]
    return "\n".join(lines)


def cells_report(lead):
    """MAE in pristranskost Tmax/Tmin po celicah mreže iz data/wn3-cells.csv (samo teki po izidu)."""
    import re

    def parse_cell_model(name):
        m = re.match(r"^wn3_cell_(-?\d+\.\d+)_(-?\d+\.\d+)$", name)
        return (float(m.group(1)), float(m.group(2))) if m else None
    obs = load_obs()
    p = os.path.join(ROOT, "data", "wn3-cells.csv")
    if not os.path.exists(p):
        return "data/wn3-cells.csv ne obstaja (poženi backfill --cells)."
    ep = os.path.join(ROOT, "data", "wn3-cells-elev.json")
    elev = json.load(open(ep, encoding="utf-8"))["celice"] if os.path.exists(ep) else {}
    rel = RELEASE_DATE.isoformat()
    per = {}
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r["lead_days"] != str(lead) or r["issued_at"] < rel or r["valid_at"] not in obs:
            continue
        o = obs[r["valid_at"]]
        per.setdefault(r["model"], []).append((_f(r["tmax_c"]) - o["tmax"], _f(r["tmin_c"]) - o["tmin"]))
    rows = []
    for m, e in per.items():
        ll = parse_cell_model(m)
        if not ll or len(e) < 5:
            continue
        sx, sn = stats([x for x, _ in e]), stats([y for _, y in e])
        rows.append((sx["mae"] + sn["mae"], ll, len(e), sx, sn, elev.get(f"{ll[0]:.2f}_{ll[1]:.2f}")))
    rows.sort(key=lambda r: r[0])
    out = [f"## Celice 0,05° okoli Rečice, D+{lead} (teki od {rel})", "",
           "Višina je DEM v točki vozlišča (ne povprečje celice in ne višina, ki jo uporablja model).", "",
           "| celica | višina | dni | MAE Tmax | pristr. Tmax | MAE Tmin | pristr. Tmin |", "|---|---|---|---|---|---|---|"]
    for _, ll, n, sx, sn, el in rows:
        tag = (" ← prej (pobočje)" if (round(ll[0], 2), round(ll[1], 2)) == (46.35, 14.90) else
               " ← zdaj (CELL_0P05)" if (round(ll[0], 2), round(ll[1], 2)) == tuple(CELL_0P05) else "")
        out.append(f"| {fmt(ll[0])} / {fmt(ll[1])}{tag} | {'' if el is None else int(el)} m | {n} | {fmt(sx['mae'])} | "
                   f"{fmt(sx['bias'])} | {fmt(sn['mae'])} | {fmt(sn['bias'])} |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lead", type=int, nargs="*", default=[1, 2, 3])
    ap.add_argument("--md")
    ap.add_argument("--cells", action="store_true")
    a = ap.parse_args()
    if a.cells:
        text = "\n".join(cells_report(l) for l in a.lead)
        print(text)
        return 0
    text = "\n".join(report(l) for l in a.lead)
    print(text)
    if a.md:
        hdr = (f"# Analiza WeatherNext 3 za Rečico (interno)\n\nIzdelano {datetime.date.today().isoformat()} z "
               "`python3 tools/ai/eval_wn3.py`. **Ni za objavo**, dokler Googlov pisni odgovor o pogojih ni v `docs/` "
               "(CLAUDE.md, razdelek MTR).\n\n")
        open(os.path.join(ROOT, a.md), "w", encoding="utf-8").write(hdr + text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
