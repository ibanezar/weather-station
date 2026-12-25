#!/usr/bin/env python3
"""
tools/kurenti_zima.py -- dnevno stanje zime za 292 krajev strani /kurenti/ -> kurenti/zima.json (Open-Meteo, brez ključa; poganja kurenti-zima.yml).

Zapis: generated_at (za check_freshness.py), osvezeno (minuta od 1970), dnevi (krajevni datumi), t (najvišja temperatura po krajih, znak s kodo 300 + pol stopinje na dan, navzdol), s (višina snega ob 12. uri v cm, znak s kodo 48 + cm, največ 60).
Vrstni red krajev je iz kurenti/leta.json. Merilo za zimo (pod 5 °C ali vsaj 1 cm snega) uporabi zima() v kurenti/kurenti.js. Ob izpadu vira ostane stara datoteka in izhod je 1.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZHOD = os.path.join(ROOT, "kurenti", "zima.json")
API = "https://api.open-meteo.com/v1/forecast?"
DNI = 16
PUST = "2027-02-09"                                         # pustni torek letošnjega teka (LETOS v kurenti/kurenti.js); njegov dan se shrani v polje pust


def stisni(d):
    """Odgovor za en kraj -> (dnevi, t, s); dan brez podatka zaključi niz."""
    t, s, sn = "", "", d["hourly"]["snow_depth"]
    for i, v in enumerate(d["daily"]["temperature_2m_max"]):
        h = sn[i * 24 + 12] if i * 24 + 12 < len(sn) else None
        if v is None or h is None:
            break
        t += chr(300 + int(v * 2 // 1))
        s += chr(48 + min(60, int(h * 100 + .5)))
    return d["daily"]["time"][:len(t)], t, s


def dobi(kraji):
    out = []
    for i in range(0, len(kraji), 73):
        p = kraji[i:i + 73]
        q = urllib.parse.urlencode({"latitude": ",".join(str(k[1]) for k in p), "longitude": ",".join(str(k[2]) for k in p), "elevation": ",".join(str(k[3]) for k in p),
                                    "daily": "temperature_2m_max", "hourly": "snow_depth", "forecast_days": DNI, "timezone": "Europe/Ljubljana"}, safe=",")
        for n in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(API + q, headers={"User-Agent": "kurenti"}), timeout=90) as r:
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
    kraji = json.load(open(os.path.join(ROOT, "kurenti", "leta.json"), encoding="utf-8"))["kraji"]
    v = [stisni(d) for d in dobi(kraji)]
    n = min(len(x[0]) for x in v)
    if n < 5:
        raise SystemExit(f"✗ napoved sega samo {n} dni")
    d = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "osvezeno": int(time.time() // 60), "dnevi": v[0][0][:n], "t": [x[1][:n] for x in v], "s": [x[2][:n] for x in v]}
    if PUST in d["dnevi"]:
        i = d["dnevi"].index(PUST)
        d["pust"] = {"dan": PUST, "t": [t[i] for t in d["t"]], "s": [s[i] for s in d["s"]]}
    elif os.path.exists(IZHOD):                             # po prazniku ostane zadnje stanje pustnega torka
        star = json.load(open(IZHOD, encoding="utf-8")).get("pust")
        if star and star["dan"] == PUST < d["dnevi"][0]:
            d["pust"] = star
    with open(IZHOD, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {IZHOD}: {len(v)} krajev, {n} dni od {v[0][0][0]}")


if __name__ == "__main__":
    sys.exit(main())
