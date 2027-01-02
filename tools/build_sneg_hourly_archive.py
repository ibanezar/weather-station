#!/usr/bin/env python3
"""
tools/build_sneg_hourly_archive.py -- arhiv napovedi »koliko padavin pade v mrazu« za MTR sneg.

Za vsako ARSO postajo v dolini (tsm.VALLEY_STATIONS), model in vodilni čas vzame urno temperaturo, padavine in sneženje
(Open-Meteo Previous Runs, `previous_dayN`) in jih sešteje v oknu JUTRANJEGA ODČITKA: od 7. ure dne `valid_at` do 7. ure
naslednjega dne. Okno in značilke so v `tsm.window_sums()` -- ista funkcija teče ob živi napovedi, ne podvajaj je.

Teče v GitHub Actions (sneg-snowfall-eval.yml, ročno); iz razvojnega peskovnika Previous Runs API ni dosegljiv.
Izhod: data/sneg-hourly-archive.csv (cel se prepiše). Notranjih meritev ne bere.
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import train_sneg_mos as tsm  # noqa: E402

API = "https://previous-runs-api.open-meteo.com/v1/forecast"
START = "2024-10-01"
VARS = ("temperature_2m", "precipitation", "snowfall")
UA = {"User-Agent": "Mozilla/5.0 (compatible; Meteorec-MOS/1.0; +https://meteorec.si)"}


def fetch(model, lat, lon, start, end):
    names = ",".join(f"{v}_previous_day{n}" for v in VARS for n in tsm.LEADS)
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "hourly": names, "models": model,
                                "start_date": start, "end_date": end, "timezone": "Europe/Ljubljana"})
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{API}?{q}", headers=UA), timeout=120) as r:
                return json.load(r)["hourly"]
        except Exception as e:      # noqa: BLE001
            print(f"  {model}: poskus {i + 1} ni uspel ({e})", file=sys.stderr)
            time.sleep(20 * (i + 1))
    raise SystemExit(f"✗ {model}: arhiva ni mogoče prebrati")


def main():
    end = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    rows = []
    for sid, st in tsm.VALLEY_STATIONS.items():
        for model in tsm.MODELS:
            h = fetch(model, st["lat"], st["lon"], START, end)
            for lead in tsm.LEADS:
                cols = [h[f"{v}_previous_day{lead}"] for v in VARS]
                for day, s in sorted(tsm.window_sums(h["time"], *cols).items()):
                    if int(day[5:7]) in tsm.SEASON:
                        rows.append([sid, day, lead, model] + [round(s[k], 2) for k in tsm.WINDOW_FIELDS])
            print(sid, model, len(rows))
            time.sleep(1)
    with open(tsm.HOURLY_ARCHIVE_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["station", "valid_at", "lead_days", "model", *tsm.WINDOW_FIELDS])
        w.writerows(sorted(rows))
    print(f"→ {len(rows)} vrstic")


if __name__ == "__main__":
    main()
