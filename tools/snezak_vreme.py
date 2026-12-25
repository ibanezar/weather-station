#!/usr/bin/env python3
"""
tools/snezak_vreme.py -- 16-dnevna napoved za 292 krajev na /snezak/ -> snezak/vreme.bin (Open-Meteo, brez ključa; poganja snezak-vreme.yml).

Oblika (little-endian): glava 16 B = [ura prvega koraka od 1970 (u32), minuta osvežitve od 1970 (u32), korakov (u16), krajev (u16), ur na korak (u8), različica (u8), 0, 0],
nato osem polj po (kraj × korak) bajtov, vrstni red krajev iz snezak/kraji.json (polja skupaj, ker se tako v gitu stisnejo na 90 namesto 163 kB): T (0,25 °C od −35), T − rosišče (0,1), veter (km/h), neposredno sonce (4 W/m²),
razpršeno (3 W/m²), oblačnost (%), dež (0,1 mm), sneg (0,1 cm). Bere jo beri() v snezak/model.js.
Ob izpadu vira ostane stara datoteka in izhod je 1 (tek je rdeč, stran pokaže čas zadnje osvežitve).
"""
import datetime
import json
import os
import struct
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KRAJI, IZHOD = (os.path.join(ROOT, "snezak", n) for n in ("kraji.json", "vreme.bin"))
DT, DNI, RAZLICICA = 3, 16, 2
POLJA = ["temperature_2m", "dew_point_2m", "wind_speed_10m", "direct_normal_irradiance", "diffuse_radiation", "cloud_cover", "rain", "showers", "snowfall"]
TRENUTNO = {"temperature_2m", "dew_point_2m", "wind_speed_10m", "cloud_cover"}   # ostala polja so povprečje ali vsota PRETEKLE ure
API = "https://api.open-meteo.com/v1/forecast?"


def u8(v):
    return min(255, max(0, int(v + .5)))


def zapakiraj(kraji, prva_ura, zdaj_min):
    """kraji: seznam {polje: [urne vrednosti]}."""
    n = (min(len(k["temperature_2m"]) for k in kraji) - 1) // DT
    while n and any(k[p][(n - 1) * DT + i] is None for k in kraji for p in POLJA for i in range(DT + 1)):
        n -= 1                                          # rep napovedi, ki ga model še nima
    polja = [bytearray() for _ in range(8)]
    glava = bytes(struct.pack("<IIHHBBBB", prva_ura, zdaj_min, n, len(kraji), DT, RAZLICICA, 0, 0))
    for k in kraji:
        for s in range(n):
            g = {p: k[p][s * DT + (p not in TRENUTNO):s * DT + DT + (p not in TRENUTNO)] for p in POLJA}
            m = {p: sum(v) / DT for p, v in g.items()}
            for o, v in zip(polja, [u8((m["temperature_2m"] + 35) * 4), u8((m["temperature_2m"] - m["dew_point_2m"]) * 10), u8(m["wind_speed_10m"]), u8(m["direct_normal_irradiance"] / 4),
                        u8(m["diffuse_radiation"] / 3), u8(m["cloud_cover"]), u8((m["rain"] + m["showers"]) * DT * 10), u8(m["snowfall"] * DT * 10)]):
                o.append(v)
    return glava + b''.join(polja), n


def dobi(kraji):
    out = []
    for i in range(0, len(kraji), 73):
        p = kraji[i:i + 73]
        q = urllib.parse.urlencode({"latitude": ",".join(str(k[1]) for k in p), "longitude": ",".join(str(k[2]) for k in p), "elevation": ",".join(str(k[4]) for k in p),
                                    "hourly": ",".join(POLJA), "forecast_days": DNI, "timezone": "UTC"}, safe=",")
        for n in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(API + q, headers={"User-Agent": "snezak"}), timeout=90) as r:
                    d = json.load(r)
                break
            except OSError as e:
                if n == 3:
                    raise SystemExit(f"✗ Open-Meteo: {e}")
                time.sleep(25 * (n + 1))
        assert len(d) == len(p), "število krajev v odgovoru"
        out += d
        time.sleep(1)
    return out


def main():
    kraji = json.load(open(KRAJI, encoding="utf-8"))["kraji"]
    d = dobi(kraji)
    t0 = datetime.datetime.fromisoformat(d[0]["hourly"]["time"][0]).replace(tzinfo=datetime.timezone.utc)
    b, n = zapakiraj([x["hourly"] for x in d], int(t0.timestamp() // 3600), int(time.time() // 60))
    if n * DT < 7 * 24:
        raise SystemExit(f"✗ napoved sega samo {n * DT} ur naprej")
    with open(IZHOD, "wb") as f:
        f.write(b)
    print(f"✓ {IZHOD}: {len(kraji)} krajev, {n * DT / 24:.1f} dni, {len(b) // 1024} kB")


if __name__ == "__main__":
    sys.exit(main())
