#!/usr/bin/env python3
"""
tools/build_relief_lines.py — ROČNO, enkratno: relief za »Živi relief«: Rečica (zivi-relief/relief.json) in drugi kraji
(zivi-relief/relief-<id>.json; smeri pogleda so v tools/relief_kraji.py).

Geometrija (kamera, črte, vrhovi) je UVOŽENA iz tools/build_meteorec_cover.py, da sta slika za Facebook in stran
isti relief. Brskalnik DEM-a ne prenaša: dobi višine 180 prerezov, zaokrožene na 1 m in zapisane kot razlike med
sosednjima točkama. Izhod je commitan; znova ga poženi samo, če se spremeni kamera.

Vir: Copernicus GLO-30 DEM, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018.

Usage:
  pip install numpy tifffile imagecodecs
  python3 tools/build_relief_lines.py --dem-dir DIR     # DIR vsebuje N46_E014.tif in N46_E015.tif (build_horizons.py --download)
"""
import argparse
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_meteorec_cover as cover  # noqa: E402
import relief_kraji as rk  # noqa: E402

DIR = os.path.join(cover.ROOT, "zivi-relief")
KEEP = 2       # vsaka druga točka (4 px pri širini 1640)
Q = 1          # korak višine v metrih (grobejši korak se pri senčenju pozna kot stopnice)
STEP = 1.01    # razmerje razdalj sosednjih prerezov; stran iz njih senči ploskev, slika za Facebook riše redkejše črte
MAX_GZ = 150_000


def encode(zs):
    q = [round(z / Q) for z in zs]
    return [q[0]] + [b - a for a, b in zip(q, q[1:])]


def build(dem, kraj=None):
    v = cover.Pogled(kraj["lat"], kraj["lon"], kraj["elev"], kraj["az"]) if kraj else cover.RECICA
    lines = cover.build_lines(dem, STEP, v)
    found = cover.find_peaks(dem, lines, v, rk.VRHOVI if kraj else cover.PEAKS)
    peaks = [{k: p[k] for k in ("name", "h", "x", "y")} for p in found if 0 < p["x"] < cover.W]
    meta = {k: kraj[k] for k in ("ime", "loc", "pogled", "fx")} if kraj else {}
    return {
        **meta,
        "w": cover.W, "h": cover.HGT, "x0": -20, "dx": 2 * KEEP, "q": Q,
        "elev": v.elev, "horizon": cover.HORIZON, "focal": cover.FOCAL, "cam": cover.CAM_H, "ve": cover.VE,
        "sx": cover.CX, "sd": cover.BACK, "peaks": peaks,
        "d": [l["d"] for l in lines], "z": [encode(l["z"][::KEEP]) for l in lines],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem-dir", required=True)
    ap.add_argument("--out-dir", default=DIR)
    a = ap.parse_args()
    dem = cover.load(a.dem_dir)
    os.makedirs(a.out_dir, exist_ok=True)
    for kraj in [None] + rk.kraji():
        name = f"relief-{kraj['id']}.json" if kraj else "relief.json"
        raw = json.dumps(build(dem, kraj), separators=(",", ":"), ensure_ascii=False)
        gz = len(gzip.compress(raw.encode()))
        print(f"{name}: {len(raw) / 1000:.0f} kB, stisnjeno {gz / 1000:.0f} kB")
        if gz > MAX_GZ:
            sys.exit("Prevelika datoteka: povečaj KEEP ali Q.")
        with open(os.path.join(a.out_dir, name), "w", encoding="utf-8") as f:
            f.write(raw + "\n")


if __name__ == "__main__":
    main()
