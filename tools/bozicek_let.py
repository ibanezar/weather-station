#!/usr/bin/env python3
"""
tools/bozicek_let.py -- pot in vreme za /bozicek/ (igra: Božiček leti nad Slovenijo na sveti večer).

  --pot     ENKRATNO: vrstni red krajev, ure preleta in bozicek/let.json. Ur po objavi NE spreminjaj (ljudje jih delijo).
  (brez)    osveži samo napoved v bozicek/vreme.json (Open-Meteo, 292 krajev, ure 17–1); poganja ga bozicek-vreme.yml.

Kaj je kaj: pot in ure so IGRA, vreme je NAPOVED modela (Open-Meteo, best_match), ne meritev.
Ure preleta upoštevajo napovedani veter na 700 hPa (okoli 3 km) ob izdelavi poti: vstric gre hitreje, proti vetru počasneje.
Ob izpadu vira ostane stara vreme.json, izhod je 1 (tek je rdeč, stran pokaže čas zadnje osvežitve).
"""
import argparse
import datetime
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "bozicek")
LET, VREME = os.path.join(DIR, "let.json"), os.path.join(DIR, "vreme.json")
LETO = 2026
START, KONEC = 18 * 60, 24 * 60                    # minute 24. 12. po našem času
URE = 9                                            # 17., 18., … 1. ura
PRVI, ZADNJI = "Hodoš", "Kredarica"
UA = "meteorec.si bozicek (+https://meteorec.si)"
API = "https://api.open-meteo.com/v1/forecast"
POLJA = ["temperature_2m", "precipitation", "snowfall", "cloud_cover", "weather_code", "wind_speed_700hPa", "wind_direction_700hPa"]


def get(url):
    for wait in (5, 15, 45, 0):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 -- 429, časovna omejitev: počakaj in poskusi znova
            err = e
            if wait:
                time.sleep(wait)
    raise SystemExit(f"✗ Open-Meteo ni dosegljiv: {err}")


def fetch(kraji):
    out = []
    for i in range(0, len(kraji), 73):
        b = kraji[i:i + 73]
        q = dict(latitude=",".join(str(k["lat"]) for k in b), longitude=",".join(str(k["lon"]) for k in b), hourly=",".join(POLJA),
                 timezone="Europe/Ljubljana", start_hour=f"{LETO}-12-24T17:00", end_hour=f"{LETO}-12-25T01:00")
        r = get(API + "?" + urllib.parse.urlencode(q, safe=","))
        assert len(r) == len(b), "število krajev v odgovoru"
        out += r
        time.sleep(1)
    return out


def rnd(v, n=0):
    return None if v is None else (round(v, n) if n else round(v))


def write_vreme(kraji):
    r = fetch(kraji)
    d = {"vir": "Open-Meteo (CC BY 4.0)", "osvezeno": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
         "prva_ura": 17, "polja": ["t", "mm", "sneg_cm", "oblaki", "koda", "veter", "smer"], "kraji": {}}
    for k, x in zip(kraji, r):
        h = x["hourly"]
        assert len(h["time"]) == URE and h["time"][0] == f"{LETO}-12-24T17:00", h["time"]
        if any(v is None for v in h["temperature_2m"] + h["cloud_cover"]):
            raise SystemExit(f"✗ manjkajo vrednosti: {k['ime']}")
        d["kraji"][k["ime"]] = [[rnd(v, 1 if j < 3 else 0) for v in h[p]] for j, p in enumerate(POLJA)]
    with open(VREME, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {VREME}: {len(kraji)} krajev, {os.path.getsize(VREME) // 1024} kB")
    return d, r


def xy(k):
    return (k["lon"] - 15) * 77.2, (k["lat"] - 46.1) * 111.2


def order(kraji):
    """Odprta pot od PRVI do ZADNJI: najbližji sosed, nato 2-opt in premiki odsekov (prečni premiki so dražji: pot gre raje V–Z)."""
    p = [xy(k) for k in kraji]
    n = len(p)
    D = [[math.hypot(a[0] - b[0], 1.35 * (a[1] - b[1])) for b in p] for a in p]
    names = [k["ime"] for k in kraji]
    a, z = names.index(PRVI), names.index(ZADNJI)
    left, t = set(range(n)) - {a, z}, [a]
    while left:
        j = min(left, key=lambda q: D[t[-1]][q])
        t.append(j)
        left.remove(j)
    t.append(z)
    better = True
    while better:
        better = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                if D[t[i - 1]][t[j]] + D[t[i]][t[j + 1]] < D[t[i - 1]][t[i]] + D[t[j]][t[j + 1]] - 1e-9:
                    t[i:j + 1] = t[i:j + 1][::-1]
                    better = True
        for ln in (1, 2, 3):
            i = 1
            while i + ln < n:
                seg = t[i:i + ln]
                gain = D[t[i - 1]][seg[0]] + D[seg[-1]][t[i + ln]] - D[t[i - 1]][t[i + ln]]
                rest = t[:i] + t[i + ln:]
                best = min(((min(D[rest[q]][seg[0]] + D[seg[-1]][rest[q + 1]], D[rest[q]][seg[-1]] + D[seg[0]][rest[q + 1]]) - D[rest[q]][rest[q + 1]], q)
                            for q in range(len(rest) - 1)))
                if best[0] < gain - 1e-9:
                    q = best[1]
                    if D[rest[q]][seg[-1]] + D[seg[0]][rest[q + 1]] < D[rest[q]][seg[0]] + D[seg[-1]][rest[q + 1]]:
                        seg = seg[::-1]
                    t = rest[:q + 1] + seg + rest[q + 1:]
                    better = True
                i += 1
    return t


def postanek(pop):
    """Minute postanka: večji kraj, več hiš."""
    return 0.12 + 0.22 * math.log10(1 + pop / 300)


def fly(kraji, wx, v):
    t, out = float(START), [float(START)]
    for i in range(1, len(kraji)):
        a, b = xy(kraji[i - 1]), xy(kraji[i])
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        t += postanek(kraji[i - 1]["pop"])
        h = wx[kraji[i]["ime"]]
        u = min(URE - 1, max(0, round(t / 60 - 17)))
        s, w = h[5][u] or 0, math.radians(h[6][u] or 0)
        tail = (-math.sin(w) * dx - math.cos(w) * dy) / max(d, 1e-6) * s
        t += d / (v + tail) * 60
        out.append(t)
    return out


def write_pot(src):
    kraji = [{"ime": k[0], "lat": k[1], "lon": k[2], "pop": k[3]} for k in json.load(open(src, encoding="utf-8"))["kraji"]]
    d, r = write_vreme(kraji)
    for k, x in zip(kraji, r):
        k["m"] = round(x["elevation"])
    for k in kraji:                                             # Kredarica: koča in postaja ARSO
        if k["ime"] == "Kredarica":
            k["m"] = 2515
    kraji = [kraji[i] for i in order(kraji)]
    lo, hi = 120.0, 3000.0
    for _ in range(60):
        v = (lo + hi) / 2
        if fly(kraji, d["kraji"], v)[-1] > KONEC:
            lo = v
        else:
            hi = v
    ure = fly(kraji, d["kraji"], v)
    brez = fly(kraji, {k: [None] * 5 + [[0] * URE] * 2 for k in d["kraji"]}, v)
    km = sum(math.dist(xy(a), xy(b)) for a, b in zip(kraji, kraji[1:]))
    out = {"leto": LETO, "start": START, "konec": KONEC, "km": round(km), "kmh": round(v), "veter_min": round(ure[-1] - brez[-1], 1),
           "kraji": [[k["ime"], k["lat"], k["lon"], k["m"], k["pop"], round(t, 2)] for k, t in zip(kraji, ure)]}
    with open(LET, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {LET}: {km:.0f} km, {v:.0f} km/h, veter {out['veter_min']} min")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pot", action="store_true")
    a = ap.parse_args()
    if a.pot:
        return write_pot(os.path.join(ROOT, "data", "bozicek-kraji.json"))
    if datetime.datetime.now(datetime.timezone.utc) > datetime.datetime(LETO, 12, 25, 1, tzinfo=datetime.timezone.utc):
        print("Let je mimo: napoved ostane, kot je bila.")
        return None
    kraji = [{"ime": k[0], "lat": k[1], "lon": k[2]} for k in json.load(open(LET, encoding="utf-8"))["kraji"]]
    write_vreme(kraji)
    return None


if __name__ == "__main__":
    sys.exit(main())
