#!/usr/bin/env python3
"""
tools/prvo_sonce_vreme.py -- napoved za jutro 1. januarja 2027 za kraje na /prvo-sonce/ -> prvo-sonce/vreme.json.

Open-Meteo (brez ključa), 7.–13. ura po našem času. Piše šele od OD naprej: napoved oblačnosti za teden dni vnaprej je
preslaba, da bi z njo komu povedali, ali bo videl sonce (stran brez datoteke napovedi preprosto ne pokaže).
Po KONCU ne naredi ničesar. Poganja prvo-sonce-vreme.yml.   --vseeno prezre začetni datum (samo za preizkus).
"""
import argparse
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KRAJI, IZHOD = (os.path.join(ROOT, "prvo-sonce", n) for n in ("kraji.json", "vreme.json"))
OD = datetime.datetime(2026, 12, 28, tzinfo=datetime.timezone.utc)
KONEC = datetime.datetime(2027, 1, 1, 12, tzinfo=datetime.timezone.utc)
POLJA = ["cloud_cover", "cloud_cover_low", "weather_code", "precipitation", "temperature_2m"]
PRVA, URE = 7, 7


def fetch(kraji):
    out = []
    for i in range(0, len(kraji), 100):
        p = kraji[i:i + 100]
        q = urllib.parse.urlencode({"latitude": ",".join(str(k[1]) for k in p), "longitude": ",".join(str(k[2]) for k in p), "elevation": ",".join(str(k[4]) for k in p),
                                    "hourly": ",".join(POLJA), "timezone": "Europe/Ljubljana", "start_hour": "2027-01-01T07:00", "end_hour": "2027-01-01T13:00"}, safe=",:/")
        for n in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request("https://api.open-meteo.com/v1/forecast?" + q, headers={"User-Agent": "prvo-sonce"}), timeout=60) as r:
                    out += json.load(r)
                break
            except OSError as e:
                if n == 3:
                    raise SystemExit(f"✗ Open-Meteo: {e}")
                time.sleep(20 * (n + 1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vseeno", action="store_true")
    a = ap.parse_args()
    zdaj = datetime.datetime.now(datetime.timezone.utc)
    if not a.vseeno and not OD <= zdaj < KONEC:
        print("Zunaj okna 28. 12.–1. 1.: napoved ostane, kot je bila.")
        return
    kraji = json.load(open(KRAJI, encoding="utf-8"))["kraji"]
    d = {"vir": "Open-Meteo (CC BY 4.0)", "osvezeno": zdaj.strftime("%Y-%m-%dT%H:%MZ"), "prva_ura": PRVA, "polja": ["oblaki", "nizki", "koda", "mm", "t"], "kraji": {}}
    for k, x in zip(kraji, fetch(kraji), strict=True):
        h = x["hourly"]
        if len(h["time"]) != URE or h["time"][0] != "2027-01-01T07:00" or any(v is None for p in POLJA for v in h[p]):
            raise SystemExit(f"✗ nepopolna napoved: {k[0]}")
        d["kraji"][k[0]] = [[round(v, 1) if p in ("precipitation", "temperature_2m") else round(v) for v in h[p]] for p in POLJA]
    with open(IZHOD, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {IZHOD}: {len(kraji)} krajev, {os.path.getsize(IZHOD) // 1024} kB")


if __name__ == "__main__":
    sys.exit(main())
