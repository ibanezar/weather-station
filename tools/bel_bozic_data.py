#!/usr/bin/env python3
"""
tools/bel_bozic_data.py -- prenos in izračun podatkov za članek »Božič bo letos bel?« (15. 12. 2026).

Namenjen je samo temu članku (tools/generate_bel_bozic_post.py). Vir so ODPRTI PODATKI ECMWF (CC BY 4.0) na zrcalu
Google Cloud Storage (isto zrcalo kot za AIFS ENS na /stratosfera/; zrcalo AWS je rezerva):
  - IFS ENS, 0,25°, kontrola + 50 članov (`enfo`, datoteke `-ef`/`-cf`),
  - IFS HRES, 0,25° (`oper`), to je »ECMWF« na večini zemljevidov.
Iz vsakega polja se vzame samo bajtno območje iz `.index`, vrednost pa se z bilinearno interpolacijo prebere v točki
postaje IREICA1. Open-Meteo se NE uporablja (ensemble-api je 15. 12. 2026 vrnil »Daily API request limit exceeded«).

Kaj se zapiše (data/bel-bozic-1215.json), za vsak tek: padavine v 6-urnih oknih (razlika kumulative `tp`), najnižja in
najvišja temperatura okna (`mn2t6`, `mx2t6`) po popravku na višino postaje, ter iz tega naš sneg:
  sneg_cm = padavine_mm * delež_snega(temperatura okna) * 1 cm/mm       (isto pravilo kot v člankih 9., 12. in 21. 11.:
  tools/sneg_nizine_data.frac_snow, uvoženo, ne podvojeno).

POPRAVEK NA VIŠINO: mreža 0,25° ima za dolino previsok relief (celica je mešanica doline in grebenov Kamniško-Savinjskih
Alp), zato je 2 m temperatura v modelu prehladna. Višino modelskega površja izračunamo iz polj tlaka (`sp`, `msl`) in
temperature (z = 29,27 m/K * T * ln(msl/sp)) in temperaturo premaknemo za 0,65 °C na 100 m do višine postaje (366 m).
To je poenostavitev: ob temperaturni inverziji (hladna dolina pod toplejšimi grebeni) je prava razlika drugačna.
Notranjih meritev postaje skript ne uporablja (postaje sploh ne bere).

Usage:
    python3 tools/bel_bozic_data.py                 # prenese in zapiše data/bel-bozic-1215.json
    python3 tools/bel_bozic_data.py --runs 3        # manj zadnjih tekov
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sneg_nizine_data import frac_snow, PADAVINA_MIN, CM_NA_MM  # noqa: E402  (pravilo dež/sneg, ne podvojeno)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "bel-bozic-1215.json")
UA = "meteorec.si article generator (+https://meteorec.si)"
LAT, LON, ELEV = 46.325779, 14.921137, 366          # postaja IREICA1
MIRRORS = ["https://storage.googleapis.com/ecmwf-open-data", "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com"]
LAPSE = 0.65                                       # °C na 100 m (isto kot LAPSE_RATE na straneh)
R_G = 29.27                                        # R/g v m/K
WINDOW_H = 6
# okna od 24. 12. 0.00 do 27. 12. 0.00 UTC (lokalni čas = UTC + 1 h): tri polni dnevi po UTC
FIRST_VALID = datetime.datetime(2026, 12, 24, 0)
N_WINDOWS = 12
DAYS = ["2026-12-24", "2026-12-25", "2026-12-26"]  # dan po UTC (00-24 UTC = 1.00-1.00 po lokalnem času)
THREADS = 8
TARGETS = ["valley", "model", "1000"]     # 366 m (postaja), višina modelskega površja (brez popravka), 1000 m


def _open(url, headers=None, tries=5, timeout=90):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=dict({"User-Agent": UA}, **(headers or {})))
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url}: {last}")


_mirror = [MIRRORS[0]]


def url_for(init, step, stream, typ):
    """stream: enfo ali oper; typ: ef/cf ali fc."""
    sub = "enfo" if stream == "enfo" else "oper"
    return (f"{_mirror[0]}/{init:%Y%m%d}/{init.hour:02d}z/ifs/0p25/{sub}/"
            f"{init:%Y%m%d}{init.hour:02d}0000-{step}h-{sub}-{typ}")


def have_step(init, step, stream="enfo", typ="ef"):
    for base in MIRRORS:
        _mirror[0] = base
        try:
            _open(url_for(init, step, stream, typ) + ".index", tries=2, timeout=40)
            return True
        except urllib.error.HTTPError:
            return False
        except Exception:  # noqa: BLE001
            continue
    _mirror[0] = MIRRORS[0]
    return False


def find_runs(n_runs, now=None):
    """Zadnji teki ob 00 in 12 UTC, ki že imajo zadnji potrebni korak (00 UTC 27. 12.)."""
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    t = datetime.datetime(now.year, now.month, now.day, 12 if now.hour >= 12 else 0)
    last_valid = FIRST_VALID + datetime.timedelta(hours=WINDOW_H * N_WINDOWS)
    runs = []
    while len(runs) < n_runs and (now - t).days < 6:
        step = int((last_valid - t).total_seconds() // 3600)
        if have_step(t, step):
            runs.append(t)
        t -= datetime.timedelta(hours=12)
    return runs


def read_index(init, step, stream, typ):
    txt = _open(url_for(init, step, stream, typ) + ".index").decode()
    return [json.loads(ln) for ln in txt.splitlines() if ln.strip()]


def point_value(blob, lat=LAT, lon=LON):
    """Bilinearna vrednost polja GRIB (bajti) v točki."""
    from eccodes import codes_new_from_message, codes_get, codes_get_values, codes_release
    gid = codes_new_from_message(blob)
    try:
        ni, nj = codes_get(gid, "Ni"), codes_get(gid, "Nj")
        la1 = codes_get(gid, "latitudeOfFirstGridPointInDegrees")
        lo1 = codes_get(gid, "longitudeOfFirstGridPointInDegrees")
        di, dj = codes_get(gid, "iDirectionIncrementInDegrees"), codes_get(gid, "jDirectionIncrementInDegrees")
        scan_ns = codes_get(gid, "jScansPositively") == 0           # od severa proti jugu
        vals = codes_get_values(gid).reshape(nj, ni)
    finally:
        codes_release(gid)
    fy = ((la1 - lat) / dj) if scan_ns else ((lat - la1) / dj)
    fx = ((lon - lo1) / di) % ni
    y0, x0 = int(math.floor(fy)), int(math.floor(fx))
    wy, wx = fy - y0, fx - x0
    v = lambda y, x: float(vals[y, x % ni])  # noqa: E731
    return (v(y0, x0) * (1 - wx) * (1 - wy) + v(y0, x0 + 1) * wx * (1 - wy)
            + v(y0 + 1, x0) * (1 - wx) * wy + v(y0 + 1, x0 + 1) * wx * wy)


def fetch_field(init, step, stream, typ, rec):
    off, ln = int(rec["_offset"]), int(rec["_length"])
    blob = _open(url_for(init, step, stream, typ) + ".grib2", headers={"Range": f"bytes={off}-{off + ln - 1}"})
    return point_value(blob)


def valid_steps(init):
    """[(korak, čas veljavnosti)] za tp (od začetka prvega okna) in okna (konec)."""
    out = []
    for k in range(N_WINDOWS + 1):
        v = FIRST_VALID + datetime.timedelta(hours=WINDOW_H * k)
        out.append((int((v - init).total_seconds() // 3600), v))
    return out


def collect(init, stream, typ, params):
    """{(število člana ali 0, param, korak): vrednost} za vse korake oken. params: tp na vseh korakih, mn2t6/mx2t6 od drugega."""
    steps = valid_steps(init)
    tasks, results = [], {}
    for i, (st, _v) in enumerate(steps):
        idx = read_index(init, st, stream, typ)
        for rec in idx:
            if rec.get("levtype") != "sfc":
                continue
            p = rec.get("param")
            if p not in params:
                continue
            if p in ("mn2t6", "mx2t6") and i == 0:
                continue                       # min/max okna velja za 6 h PRED korakom
            num = int(rec["number"]) if rec.get("type") == "pf" else 0      # 0 = kontrola ali HRES
            tasks.append((st, p, num, rec))
    with cf.ThreadPoolExecutor(THREADS) as ex:
        futs = {ex.submit(fetch_field, init, st, stream, typ, rec): (num, p, st) for st, p, num, rec in tasks}
        for f in cf.as_completed(futs):
            results[futs[f]] = f.result()
    return results


def model_elevation(init, stream="oper", typ="fc"):
    """Višina modelskega površja pod postajo iz sp, msl, 2t (en korak, HRES)."""
    st = valid_steps(init)[4][0]       # 25. 12. 0 UTC
    idx = read_index(init, st, stream, typ)
    got = {}
    for rec in idx:
        if rec.get("levtype") == "sfc" and rec.get("param") in ("sp", "msl", "2t"):
            got[rec["param"]] = fetch_field(init, st, stream, typ, rec)
    z = R_G * got["2t"] * math.log(got["msl"] / got["sp"])
    return z, got


def target_elev(name, z_model):
    return {"valley": ELEV, "model": z_model, "1000": 1000}[name]


def to_elev(t_c, z_model, target):
    """Temperatura modela (°C) na ciljno višino: +0,65 °C za vsakih 100 m, ki jih model leži više."""
    return t_c + LAPSE * (z_model - target) / 100.0


def derive(res, init, z_model, members, target=ELEV):
    """Iz surovih vrednosti sestavi okna po članih."""
    steps = [st for st, _ in valid_steps(init)]
    out = {}
    for m in members:
        wins = []
        for k in range(N_WINDOWS):
            s0, s1 = steps[k], steps[k + 1]
            tp0, tp1 = res.get((m, "tp", s0)), res.get((m, "tp", s1))
            mn, mx = res.get((m, "mn2t6", s1)), res.get((m, "mx2t6", s1))
            if None in (tp0, tp1, mn, mx):
                wins.append(None)
                continue
            mm = max(0.0, (tp1 - tp0) * 1000.0)        # tp je v m kumulativno od začetka
            tmin = to_elev(mn - 273.15, z_model, target)
            tmax = to_elev(mx - 273.15, z_model, target)
            tmean = (tmin + tmax) / 2
            wet = mm >= PADAVINA_MIN * WINDOW_H
            cm = mm * frac_snow(tmean) * CM_NA_MM if wet else 0.0
            wins.append({"mm": round(mm, 2), "tmin": round(tmin, 2), "tmax": round(tmax, 2), "cm": round(cm, 2), "wet": wet})
        out[m] = wins
    return out


def q(sorted_vals, p):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * p
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def day_of(k):
    """Okno k (konec = FIRST_VALID + 6h*(k+1)) -> dan po UTC (po začetku okna)."""
    start = FIRST_VALID + datetime.timedelta(hours=WINDOW_H * k)
    return start.date().isoformat()


def per_member_days(wins):
    """Za enega člana: {dan: {cm, mm, tmin, tmax, snow_h}} + skupaj 24.-26. (cm in mm)."""
    d = {}
    for k, w in enumerate(wins):
        if w is None:
            continue
        day = day_of(k)
        e = d.setdefault(day, {"cm": 0.0, "mm": 0.0, "tmin": None, "tmax": None, "snow_win": 0, "n": 0, "tsum": 0.0})
        e["tsum"] += (w["tmin"] + w["tmax"]) / 2
        e["cm"] += w["cm"]
        e["mm"] += w["mm"]
        e["tmin"] = w["tmin"] if e["tmin"] is None else min(e["tmin"], w["tmin"])
        e["tmax"] = w["tmax"] if e["tmax"] is None else max(e["tmax"], w["tmax"])
        e["snow_win"] += 1 if (w["wet"] and frac_snow((w["tmin"] + w["tmax"]) / 2) >= 0.5) else 0
        e["n"] += 1
    return d


def pct(k, n):
    return round(100.0 * k / n) if n else None


def summarize(member_wins):
    """Povzetek ansambla po dnevih: delež članov s snegom, mediana, razpon, temperatura."""
    ms = [per_member_days(w) for w in member_wins.values()]
    res = {"n": len(ms), "days": {}}
    for day in DAYS:
        rows = [m[day] for m in ms if day in m and m[day]["n"] == 4]
        n = len(rows)
        if not n:
            res["days"][day] = None
            continue
        cms = sorted(r["cm"] for r in rows)
        mms = sorted(r["mm"] for r in rows)
        tx = sorted(r["tmax"] for r in rows)
        tn = sorted(r["tmin"] for r in rows)
        res["days"][day] = {
            "n": n, "snow_any": pct(sum(1 for r in rows if r["snow_win"] >= 1), n),
            "cm1": pct(sum(1 for r in rows if r["cm"] >= 1), n), "cm3": pct(sum(1 for r in rows if r["cm"] >= 3), n),
            "cm5": pct(sum(1 for r in rows if r["cm"] >= 5), n), "cm10": pct(sum(1 for r in rows if r["cm"] >= 10), n),
            "wet": pct(sum(1 for r in rows if r["mm"] >= 0.5), n),
            "cm50": round(q(cms, .5), 1), "cm10p": round(q(cms, .1), 1), "cm90": round(q(cms, .9), 1),
            "mm50": round(q(mms, .5), 1), "mm90": round(q(mms, .9), 1),
            "tmax10": round(q(tx, .1), 1), "tmax50": round(q(tx, .5), 1), "tmax90": round(q(tx, .9), 1),
            "tmin10": round(q(tn, .1), 1), "tmin50": round(q(tn, .5), 1), "tmin90": round(q(tn, .9), 1),
            "icy": pct(sum(1 for r in rows if r["tmax"] <= 0), n),
            # »hladen padavinski dan« kot v članku o beli božiču (27. 10.): padavine >= 0,2 mm in povprečna temperatura <= 1 °C
            "cold": pct(sum(1 for r in rows if r["mm"] >= 0.2 and r["tsum"] / r["n"] <= 1.0), n),
        }
    full = [m for m in ms if all(d in m and m[d]["n"] == 4 for d in DAYS)]
    tot = [(sum(m[d]["cm"] for d in DAYS), sum(m[d]["mm"] for d in DAYS)) for m in full]
    n = len(tot)
    if n:
        cms = sorted(t[0] for t in tot)
        res["tri_dni"] = {"n": n, "cm1": pct(sum(1 for t in tot if t[0] >= 1), n), "cm3": pct(sum(1 for t in tot if t[0] >= 3), n),
                          "cm5": pct(sum(1 for t in tot if t[0] >= 5), n), "cm10": pct(sum(1 for t in tot if t[0] >= 10), n),
                          "cm50": round(q(cms, .5), 1), "cm90": round(q(cms, .9), 1),
                          "cold_any": pct(sum(1 for m in full if any(m[d]["mm"] >= 0.2 and m[d]["tsum"] / m[d]["n"] <= 1.0 for d in DAYS)), n),
                          "wet_any": pct(sum(1 for m in full if any(m[d]["mm"] >= 0.5 for d in DAYS)), n)}
    return res


def fetch(n_runs):
    runs = find_runs(n_runs)
    if not runs:
        raise SystemExit("ni tekov ECMWF s potrebnimi koraki")
    print("teki:", [r.isoformat() for r in runs])
    out = {"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "station": {"lat": LAT, "lon": LON, "elev": ELEV}, "lapse": LAPSE, "windows": N_WINDOWS,
           "first_valid": FIRST_VALID.isoformat(), "runs": []}
    z_model, raw = model_elevation(runs[0])
    out["model_elev_m"] = round(z_model)
    out["elevs"] = {"valley": ELEV, "model": round(z_model), "1000": 1000}
    out["model_raw"] = {k: round(v, 1) for k, v in raw.items()}
    print(f"višina modela pod postajo: {z_model:.0f} m (postaja {ELEV} m) -> popravek {LAPSE * (z_model - ELEV) / 100:+.1f} °C")
    for init in runs:
        t0 = time.time()
        row = {"init": init.isoformat(timespec="hours")}
        # HRES
        h = collect(init, "oper", "fc", ("tp", "mn2t6", "mx2t6"))
        row["hres"], row["ens"] = {}, {}
        for tg in TARGETS:
            hw = derive(h, init, z_model, [0], target_elev(tg, z_model))
            row["hres"][tg] = {"windows": hw[0] if init == runs[0] else None, "days": summarize(hw)["days"]}
        # ENS: kontrola + 50 članov
        e, members = {}, set()
        for typ in ("ef", "cf"):
            try:
                part = collect(init, "enfo", typ, ("tp", "mn2t6", "mx2t6"))
            except urllib.error.HTTPError:
                continue
            e.update(part)
        members = sorted({k[0] for k in e})
        row["ens_n"] = len(members)
        for tg in TARGETS:
            ew = derive(e, init, z_model, members, target_elev(tg, z_model))
            row["ens"][tg] = summarize(ew)
            if init == runs[0] and tg == "valley":
                row["ens_members"] = {str(m): ew[m] for m in members}
        out["runs"].append(row)
        print(f"  {init:%d. 12. %H} UTC: {len(members)} članov, {time.time() - t0:.0f} s")
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("✓", os.path.relpath(OUT, ROOT), os.path.getsize(OUT) // 1024, "kB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    fetch(ap.parse_args().runs)
