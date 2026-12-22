#!/usr/bin/env python3
"""
tools/build_relief_napoved.py — modelska temperatura po višini za »Živi relief« (/zivi-relief/ in kartica na naslovnici).

Zapiše urne vozle profila (višina, temperatura) in sklepe, ki jih stran samo nariše. Inverzija in meja sneženja
prideta iz tools/winter_engine.py (isti izračun kot /zima/meja-snezenja/ in /zima/nad-meglo/); JS ničesar od tega ne
računa znova, le linearno interpolira med vozli. Meritve postaje tu NI, razen pri arhivskih primerih, kjer je
označena kot `izm` (data/hourly-observations.csv, samo zunanja temperatura).

Megla je SKLEP, ne meritev: `megla_do()` jo pokaže samo, če je zrak pri tleh po modelu skoraj nasičen, skoraj brez
vetra in je hkrati inverzija. Pragovi so presoja, niso umerjeni.

Drugi kraji (tools/relief_kraji.py) so v napoved-kraji.json: isti izračun s temperaturo pri tleh na višini kraja.

Teče dnevno v zima-forecast.yml, za njim tools/generate_zivi_relief_page.py.

Usage:
  python3 tools/build_relief_napoved.py                         # napoved.json in napoved-kraji.json (Open-Meteo, ~54 ur)
  python3 tools/build_relief_napoved.py --from-file om.json     # iz shranjenega odgovora
  python3 tools/build_relief_napoved.py --from-file om.json --primeri   # primeri.json (arhivska dneva iz PRIMERI)
"""
import argparse
import csv
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relief_kraji as rk  # noqa: E402
import winter_engine as we  # noqa: E402

DIR = os.path.join(we.ROOT, "zivi-relief")
OBS = os.path.join(we.ROOT, "data", "hourly-observations.csv")

FOG_SPREAD_C = 1.0      # razlika med temperaturo in rosiščem pri tleh, pod katero je zrak skoraj nasičen
FOG_WIND_KMH = 8.0      # enako kot »mirno« v winter_engine.hour_heating_category
FOG_INV_MIN_C = 0.5     # najmanjša moč inverzije
SNOW_PRECIP_MM = 0.1    # od tod naprej je smiselna meja sneženja, sicer stran kaže ničto izotermo
HOURS_AHEAD = 54        # datoteka se osveži enkrat na dan: 24 h drsnika + do 24 h starosti + rezerva

# id, naslov, prva ura (lokalno), začetni položaj drsnika
PRIMERI = [
    ("inverzija", "2026-12-02T20:00", 12),
    ("obicajen", "2026-11-22T18:00", 20),
]


def profil(h, i, elev=we.ELEV):
    """Vozli (višina, temperatura): postaja (2 m) in nivoji 925/850/700 hPa, isti kot compute_inversion_profile()."""
    t2 = we.hval(h, "temperature_2m", i)
    if t2 is None:
        return None
    pts = [(elev, t2)]
    for p in we.INVERSION_LEVELS_HPA:
        z, t = we.hval(h, f"geopotential_height_{p}hPa", i), we.hval(h, f"temperature_{p}hPa", i)
        if z is not None and t is not None and z > pts[-1][0]:
            pts.append((round(z), t))
    return pts if len(pts) >= 3 else None


def megla_do(h, i, pts, inv_top, inv_c):
    """Zgornja meja sklepane megle (m) ali None. Megla je hladna plast, zato ne more segati v zrak, ki je toplejši od
    dna: meja je prvi vozel, toplejši od tal, in nikoli nad vrhom inverzije iz winter_engine (/zima/nad-meglo/)."""
    td, wind = we.hval(h, "dew_point_2m", i), we.hval(h, "wind_speed_10m", i)
    if td is None or wind is None or inv_c is None or inv_c < FOG_INV_MIN_C:
        return None
    if pts[0][1] - td > FOG_SPREAD_C or wind > FOG_WIND_KMH:
        return None
    warm = next((z for z, t in pts[1:] if t > pts[0][1]), None)
    return min(warm, inv_top) if warm else None


def ura(h, i, elev=we.ELEV):
    pts = profil(h, i, elev)
    if not pts:
        return None
    top, inv = we.compute_inversion_profile(h, i, elev)
    fl = we.hval(h, "freezing_level_height", i)
    line = we.snow_line_from_freezing_level(fl)
    p = we.hval(h, "precipitation", i) or 0
    return {
        "t": h["time"][i], "z": [z for z, _ in pts], "c": [round(t, 1) for _, t in pts],
        "izoterma": round(fl) if fl is not None else None,
        "sneg": round(line) if line is not None and p >= SNOW_PRECIP_MM else None,
        "inv": inv, "megla": megla_do(h, i, pts, top, inv),
    }


def okno(h, start, n, elev=we.ELEV):
    k = h["time"].index(start)
    out = [ura(h, i, elev) for i in range(k, min(k + n, len(h["time"])))]
    if any(u is None for u in out):
        raise SystemExit(f"Vrzel v profilu po {start}: datoteke ne zapišem.")
    return out


PRAVILA = {"rosisce_c": FOG_SPREAD_C, "veter_kmh": FOG_WIND_KMH, "inverzija_c": FOG_INV_MIN_C}


def zapisi(name, data):
    path = os.path.join(DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-file")
    ap.add_argument("--primeri", action="store_true")
    a = ap.parse_args()
    if a.primeri and not a.from_file:
        raise SystemExit("--primeri rabi --from-file (arhiv z dovolj past_days).")
    if a.from_file:
        with open(a.from_file, encoding="utf-8") as f:
            om = json.load(f)
        izdano = datetime.datetime.fromtimestamp(os.path.getmtime(a.from_file), datetime.timezone.utc)
    else:
        om, izdano = we.fetch_open_meteo_retry(), datetime.datetime.now(datetime.timezone.utc)
    h = om["hourly"]
    if a.primeri:
        with open(OBS, encoding="utf-8") as f:
            izm = {r["valid_at_local"]: float(r["temp_c"]) for r in csv.DictReader(f) if r["temp_c"]}
        out = {}
        for pid, start, zacetek in PRIMERI:
            ure = okno(h, start, 25)
            for u in ure:
                u["izm"] = izm.get(u["t"])
            out[pid] = {"zacetek": zacetek, "ure": ure}
        return zapisi("primeri.json", {"pravila": PRAVILA, "primeri": out})
    local = izdano.astimezone(we.LOCAL_TZ)
    start = local.strftime("%Y-%m-%dT%H:00")
    glava = {"izdano": izdano.isoformat(timespec="minutes"), "pravila": PRAVILA}
    zapisi("napoved.json", {**glava, "ure": okno(h, start, HOURS_AHEAD)})
    if a.from_file:
        return
    # Izpad drugih krajev ne sme ustaviti Rečice in naslovnice: ostane stara datoteka, stran pove, da je zastarela.
    try:
        kraji = rk.kraji()
        odg = we.fetch_open_meteo_retry(kraji=kraji)
        if len(odg) != len(kraji):
            raise ValueError(f"{len(odg)} odgovorov za {len(kraji)} krajev")
        zapisi("napoved-kraji.json", {**glava, "kraji": {k["id"]: okno(o["hourly"], start, HOURS_AHEAD, k["elev"])
                                                         for k, o in zip(kraji, odg)}})
    except (Exception, SystemExit) as e:
        print(f"::warning::Živi relief: napoved za druge kraje ni osvežena ({e})")


if __name__ == "__main__":
    main()
