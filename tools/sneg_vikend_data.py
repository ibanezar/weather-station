#!/usr/bin/env python3
"""
tools/sneg_vikend_data.py -- posnetek za članek »Koliko snega do nedelje« (31. 12. 2026).

Prenese urne napovedi Open-Meteo (8 determinističnih modelov in 4 ansambli) za kraje in višine v Zgornji
Savinjski dolini ter za vsak model in člana izračuna nov sneg od ISSUE_HOUR do nedelje, 3. 1. 2027, do 24. ure.
Meja dež/sneg in razmerje 10 : 1 sta ista kot v tools/sneg_nizine_data.py. To je sneg, ki pade, ne višina
snežne odeje. Notranjih meritev skript ne uporablja (postaje sploh ne bere).

Usage:
    python3 tools/sneg_vikend_data.py      # prenese in zapiše data/sneg-vikend-1231.json
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sneg_nizine_data import _get, frac_snow, q, CM_NA_MM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "sneg-vikend-1231.json")

START = datetime.datetime(2026, 12, 31, 10)   # od tu seštevamo (čas priprave)
END = datetime.datetime(2027, 1, 4, 0)        # nedelja, 3. 1., ob 24. uri
HOURS = [(START + datetime.timedelta(hours=i)).strftime("%Y-%m-%dT%H:00")
         for i in range(int((END - START).total_seconds() // 3600))]

# (ime, lat, lon, višina m)
PLACES = [
    ("Rečica ob Savinji", 46.3258, 14.9211, 366),
    ("Gornji Grad", 46.2960, 14.8080, 431),
    ("Luče", 46.3564, 14.7436, 520),
    ("Solčava", 46.4200, 14.6920, 644),
    ("Logarska dolina", 46.3931, 14.6236, 760),
    ("Golte", 46.3720, 14.9290, 1400),
    ("Raduha", 46.4100, 14.7440, 2062),
]

DET = [("ecmwf_ifs025", "ECMWF IFS"), ("ecmwf_aifs025_single", "ECMWF AIFS"), ("icon_seamless", "ICON"),
       ("italia_meteo_arpae_icon_2i", "ICON-2I"), ("meteofrance_seamless", "ARPEGE/AROME"),
       ("ukmo_seamless", "UKMO"), ("gfs_seamless", "GFS"), ("gem_seamless", "GEM")]
ENS = [("ecmwf_ifs025", "ECMWF ENS"), ("icon_seamless", "ICON-EPS"), ("gfs025", "GEFS"), ("gem_global", "GEM ENS")]


def _locs(url, model, hourly):
    r = _get(url, {"latitude": ",".join(str(p[1]) for p in PLACES), "longitude": ",".join(str(p[2]) for p in PLACES),
                   "elevation": ",".join(str(p[3]) for p in PLACES), "models": model, "hourly": hourly,
                   "start_date": "2026-12-31", "end_date": "2027-01-03", "timezone": "Europe/Ljubljana"})
    return r if isinstance(r, list) else [r]


def _take(h, key):
    pos = {t: i for i, t in enumerate(h["time"])}
    a = h[key]
    return [a[pos[t]] if t in pos else None for t in HOURS]


def series(ts, ps):
    """Kumulativni nov sneg (cm) in padavine (mm) po urah; None, če serija ne pokrije celega obdobja."""
    if any(t is None or p is None for t, p in zip(ts, ps)):
        return None
    cm, mm, c, m = [], [], 0.0, 0.0
    for t, p in zip(ts, ps):
        c += p * frac_snow(t) * CM_NA_MM
        m += p
        cm.append(round(c, 2))
        mm.append(round(m, 2))
    return {"cm": cm, "mm": mm}


def main():
    out = {"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "start": HOURS[0], "end": END.isoformat(timespec="minutes"), "places": PLACES, "det": {}, "ens": {}}
    for mid, label in DET:
        try:
            locs = _locs("https://api.open-meteo.com/v1/forecast", mid, "temperature_2m,precipitation")
        except Exception as e:  # noqa: BLE001
            print("  ! det", label, e, flush=True)
            continue
        per = {}
        for place, loc in zip(PLACES, locs):
            h = loc["hourly"]
            s = series(_take(h, "temperature_2m"), _take(h, "precipitation"))
            if s:
                s["t"] = _take(h, "temperature_2m")
                per[place[0]] = s
        if per:
            out["det"][mid] = {"label": label, "places": per}
        print("  det", label, len(per), "krajev", flush=True)
    for mid, label in ENS:
        try:
            locs = _locs("https://ensemble-api.open-meteo.com/v1/ensemble", mid, "temperature_2m,precipitation")
        except Exception as e:  # noqa: BLE001
            print("  ! ens", label, e, flush=True)
            continue
        per = {}
        for place, loc in zip(PLACES, locs):
            h = loc["hourly"]
            members = []
            for k in sorted(k for k in h if k == "temperature_2m" or k.startswith("temperature_2m_member")):
                pk = k.replace("temperature_2m", "precipitation")
                s = series(_take(h, k), _take(h, pk))
                if s:
                    members.append(s["cm"])
            per[place[0]] = members
        out["ens"][mid] = {"label": label, "places": per}
        print("  ens", label, len(per[PLACES[0][0]]), "članov", flush=True)

    # lasten izračun snega v modelih (snowfall, cm) -- za primerjavo z našim pragom po temperaturi
    out["native"] = {}
    for mid, label in DET:
        try:
            locs = _locs("https://api.open-meteo.com/v1/forecast", mid, "snowfall")
        except Exception as e:  # noqa: BLE001
            print("  ! native", label, e, flush=True)
            continue
        row = {}
        for place, loc in zip(PLACES, locs):
            v = _take(loc["hourly"], "snowfall")
            row[place[0]] = None if any(x is None for x in v) else round(sum(v), 1)
        if any(x is not None for x in row.values()):
            out["native"][label] = row
    mtr = json.load(open(os.path.join(ROOT, "napoved-snega.json"), encoding="utf-8"))
    out["mtr"] = {"generated_at": mtr["generated_at"],
                  **{x["date"]: x["stations"] for x in mtr["days"] if x["date"] == "2027-01-03"}}

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print(f"\n{'kraj':20s} {'modeli (cm)':60s} ansambel 10/50/90, delež >=1, >=5, >=20")
    for place in PLACES:
        n = place[0]
        det = [(d["label"], d["places"][n]["cm"][-1]) for d in out["det"].values() if n in d["places"]]
        allm = [m[-1] for e in out["ens"].values() for m in e["places"].get(n, [])]
        print(f"{n:20s} " + " ".join(f"{a}={b:.1f}" for a, b in det))
        if allm:
            share = lambda x: round(100 * sum(v >= x for v in allm) / len(allm))  # noqa: E731
            print(f"{'':20s} N={len(allm)} {q(sorted(allm), .1):.1f}/{q(sorted(allm), .5):.1f}/{q(sorted(allm), .9):.1f}  "
                  f"{share(1)} % {share(5)} % {share(20)} %")


if __name__ == "__main__":
    main()
