#!/usr/bin/env python3
"""
tools/vincenc_podatki.py -- podatki za /vincenc/ -> vincenc/podatki.json. Ročno, enkrat na leto (po 22. januarju in po objavi zbornika »Vinski letnik«).

- Sonce, najvišja temperatura, padavine in sneg na 22. januar od 1950: ponovna analiza ERA5 prek arhiva Open-Meteo (IZRAČUN, ne meritev; megle v dolini pogosto ne vidi).
- Rastna doba (april–september) v Mariboru od 1966: isti vir.
- Ocene letnikov: KGZS – Zavod Maribor, zbornik »Vinski letnik 2025«, preglednica 1 (šolska lestvica 2–5, vinorodna dežela Podravje).

Odgovori se shranjujejo v mapo --predpomnilnik, zato prekinjen prenos nadaljuje. Ob porabljeni dnevni kvoti (429) se skript ustavi; poženi ga naslednji dan, ne drugje.
Manjkajoča leta ostanejo null. Z --delno zapiše tudi nepopolno datoteko.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZHOD = os.path.join(ROOT, "vincenc", "podatki.json")
B = "https://archive-api.open-meteo.com/v1/archive?timezone=Europe%2FLjubljana&"
OD, DO = 1950, 2026                                    # 22. januar
# kraj, širina, dolžina, dežela
KRAJI = [("Maribor", 46.56, 15.65, "Podravje"), ("Ljutomer", 46.52, 16.20, "Podravje"), ("Lendava", 46.56, 16.45, "Podravje"), ("Ptuj", 46.42, 15.87, "Podravje"),
         ("Brežice", 45.90, 15.59, "Posavje"), ("Trebnje", 45.91, 15.01, "Posavje"), ("Metlika", 45.65, 15.31, "Posavje"),
         ("Dobrovo", 45.996, 13.526, "Primorska"), ("Ajdovščina", 45.886, 13.91, "Primorska"), ("Sežana", 45.709, 13.873, "Primorska"), ("Koper", 45.548, 13.73, "Primorska")]
O = {2: "zadosten", 2.5: "zadosten do dober", 3: "dober", 3.5: "dober do prav dober", 4: "prav dober", 4.5: "prav dober do odličen", 5: "odličen"}
OCENE = dict(zip(range(1966, 2006), [3, 3, 4, 3, 3, 4, 2.5, 3.5, 2.5, 3.5, 4, 4, 3, 4, 2, 4, 3.5, 5, 2.5, 4, 4, 4, 4, 4, 4.5, 4, 5, 5, 4, 4, 4, 5, 4, 4.5, 5, 5, 4.5, 5, 4, 4.5]))
OCENE = {l: (v, O[v]) for l, v in OCENE.items()}
OCENE[2005] = (4.5, "prav dober plus")
P, Z, M = "prav dober plus", "minus odličen", "prav dober"
OCENE.update({2006: (4.6, Z), 2007: (5, "odličen"), 2008: (4.2, P), 2009: (4.3, P), 2010: (3.8, "minus prav dober"), 2011: (4.8, Z), 2012: (4.4, P), 2013: (4, M), 2014: (3.4, "dober plus"), 2015: (4.8, Z),
              2016: (4.3, P), 2017: (4.4, P), 2018: (4, M), 2019: (4, M), 2020: (4.4, P), 2021: (5, "odličen"), 2022: (4.8, Z), 2023: (4.3, P), 2024: (4.3, P), 2025: (4.4, P)})
DESETLETJA = [round(sum(OCENE[y][0] for y in range(a, a + 10)) / 10, 2) for a in range(1966, 2026, 10)]      # zbornik ima 3,20 3,60 4,25 4,50 4,33 4,39


def dobi(ime, q, pred):
    p = os.path.join(pred, ime + ".json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(B + q, headers={"User-Agent": "vincenc"}), timeout=60) as r:
                d = json.load(r)
            json.dump(d, open(p, "w", encoding="utf-8"))
            time.sleep(1)
            return d
        except urllib.error.HTTPError as e:
            t = e.read()[:200].decode("utf-8", "replace")
            if "aily" in t or n == 2:                   # dnevna kvota: ne vztrajaj
                raise SystemExit(f"✗ {ime}: {e.code} {t}")
            time.sleep(65)
        except OSError as e:
            if n == 2:
                raise SystemExit(f"✗ {ime}: {e}")
            time.sleep(10)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--predpomnilnik", required=True)
    a.add_argument("--delno", action="store_true", help="brez omrežja, samo iz predpomnilnika")
    a = a.parse_args()
    os.makedirs(a.predpomnilnik, exist_ok=True)
    la, lo = (",".join(str(k[i]) for k in KRAJI) for i in (1, 2))
    beri = lambda ime, q: dobi(ime, q, a.predpomnilnik) if not a.delno or os.path.exists(os.path.join(a.predpomnilnik, ime + ".json")) else None      # noqa: E731
    jan = [beri(f"j{y}", f"latitude={la}&longitude={lo}&start_date={y}-01-22&end_date={y}-01-22&daily=sunshine_duration,daylight_duration,temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum&hourly=snow_depth") for y in range(OD, DO + 1)]
    rast = [beri(f"r{y}", f"latitude=46.56&longitude=15.65&start_date={y}-04-01&end_date={y}-09-30&daily=temperature_2m_mean,sunshine_duration,precipitation_sum") for y in range(1966, 2026)]
    imena = [k[0] for k in json.load(open(os.path.join(ROOT, "snezak", "kraji.json"), encoding="utf-8"))["kraji"]]          # i: vrstica v /snezak/vreme.bin

    def dan(i, f):
        return [None if d is None else f(d[i]) for d in jan]
    kraji = [{"ime": n, "dezela": dz, "i": imena.index(n), "lat": x, "lon": y, "dan": 8.4,
              "sonce": dan(i, lambda d: round((d["daily"]["sunshine_duration"][0] or 0) / 360)),             # desetinke ure
              "tx": dan(i, lambda d: round(d["daily"]["temperature_2m_max"][0], 1)),
              "pad": dan(i, lambda d: round((d["daily"]["precipitation_sum"][0] or 0) * 10)),               # desetinke mm
              "sneg": dan(i, lambda d: round((d["hourly"]["snow_depth"][12] or 0) * 100))} for i, (n, x, y, dz) in enumerate(KRAJI)]
    r = {"t": [None if d is None else round(sum(d["daily"]["temperature_2m_mean"]) / len(d["daily"]["time"]), 2) for d in rast],
         "sonce": [None if d is None else round(sum(d["daily"]["sunshine_duration"]) / 3600) for d in rast],
         "pad": [None if d is None else round(sum(d["daily"]["precipitation_sum"])) for d in rast]}
    out = {"opis": "22. januar po vinorodnih krajih (sonce v desetinkah ure, izračun ERA5) in ocene vinskih letnikov za Podravje (KGZS – Zavod Maribor, Vinski letnik 2025).", "od": OD,
           "ocene": {str(k): list(v) for k, v in OCENE.items()}, "desetletja": DESETLETJA, "rast": r, "kraji": kraji}
    json.dump(out, open(IZHOD, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {IZHOD}: manjka {sum(d is None for d in jan)} januarjev in {sum(d is None for d in rast)} rastnih dob, {os.path.getsize(IZHOD) // 1024} kB")


if __name__ == "__main__":
    sys.exit(main())
