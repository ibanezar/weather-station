#!/usr/bin/env python3
"""
tools/pocitnice_napoved.py -- vreme med letošnjimi zimskimi počitnicami za 292 krajev strani /zimske-pocitnice/ -> zimske-pocitnice/napoved.json
(Open-Meteo, brez ključa; poganja pocitnice-napoved.yml vsak dan v februarju).

Prvi dan je ponedeljek prvega tedna, zadnji petek drugega; pretekli dnevi so iz istega modela. Zapis: generated_at (za check_freshness.py), osvezeno (minuta od 1970), leto, dnevi (datumi),
z (po krajih, znak na dan: 48 + ure sonca × 2 + 32 ob vsaj 1 mm padavin + 64 ob snegu na tleh opoldne). Enak zapis kot v leta.json; bere ga dan() v zimske-pocitnice/pocitnice.js.
Pred 31. januarjem napoved do počitnic ne seže: skript konča brez zapisa in brez napake. --od/--do sta za preizkus na poljubnih datumih (izpiše, ne shrani).
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZHOD = os.path.join(ROOT, "zimske-pocitnice", "napoved.json")
API = "https://api.open-meteo.com/v1/forecast?"
OD, DO = "2027-02-15", "2027-02-26"                         # ponedeljek prvega in petek drugega tedna (test ju primerja s teden() v pocitnice.js)


def znak(ure, mm, sneg):
    return chr(48 + min(31, int(ure * 2 + .5)) + (32 if mm >= 1 else 0) + (64 if sneg else 0))


def stisni(d):
    """Odgovor za en kraj -> (dnevi, z); dan brez podatka zaključi niz, sobota in nedelja se izpustita."""
    q, sn, dnevi, z = d["daily"], d["hourly"]["snow_depth"], [], ""
    for i, dan in enumerate(q["time"]):
        s, r, h = q["sunshine_duration"][i], q["precipitation_sum"][i], sn[i * 24 + 12] if i * 24 + 12 < len(sn) else None
        if s is None or r is None or h is None:
            break
        if dt.date.fromisoformat(dan).weekday() < 5:
            dnevi.append(dan)
            z += znak(s / 3600, r, h >= .01)
    return dnevi, z


def dobi(kraji, od, do):
    out = []
    for i in range(0, len(kraji), 73):
        p = kraji[i:i + 73]
        q = urllib.parse.urlencode({"latitude": ",".join(str(k[1]) for k in p), "longitude": ",".join(str(k[2]) for k in p), "elevation": ",".join(str(k[3]) for k in p),
                                    "daily": "sunshine_duration,precipitation_sum", "hourly": "snow_depth", "start_date": od, "end_date": do, "timezone": "Europe/Ljubljana"}, safe=",")
        for n in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(API + q, headers={"User-Agent": "zimske-pocitnice"}), timeout=90) as r:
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
    a = argparse.ArgumentParser()
    a.add_argument("--od")
    a.add_argument("--do")
    a = a.parse_args()
    od, do = a.od or OD, a.do or min(DO, (dt.date.today() + dt.timedelta(days=15)).isoformat())
    if do < od:
        print(f"Napoved do {od} še ne seže.")
        return
    kraji = json.load(open(os.path.join(ROOT, "zimske-pocitnice", "leta.json"), encoding="utf-8"))["kraji"]
    v = [stisni(d) for d in dobi(kraji, od, do)]
    n = min(len(x[0]) for x in v)
    if not n:
        raise SystemExit("✗ v odgovoru ni nobenega celega dne")
    d = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "osvezeno": int(time.time() // 60), "leto": int(OD[:4]), "dnevi": v[0][0][:n], "z": [x[1][:n] for x in v]}
    if a.od:
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return
    with open(IZHOD, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {IZHOD}: {len(v)} krajev, {n} dni do {d['dnevi'][-1]}")


if __name__ == "__main__":
    sys.exit(main())
