#!/usr/bin/env python3
"""
tools/build_razgled.py — ENKRATNO: razgled od postaje IREICA1 za ozadje naslovnice (`hod-sonca.js`).

Iz istega vira kot obzorje (`build_horizons.py`, Copernicus GLO-30, licenca Copernicus) izračuna, kaj se s postaje vidi v
vsaki smeri neba: za vsako točko pobočja razdaljo in naklon. Stran iz tega nariše prave planine in jih osvetli z
dejansko lego sonca. DEM v repozitoriju ni; izhoda sta committana.

  hod-sonca/razgled.webp   sivinska, 3600 × (4 · 320): štiri plasti druga pod drugo, vsaka azimut po 0,1° in višina od 14,5° (zgoraj)
                           do −1,5° po 0,05°: razdalja (255·ln(d/150)/ln(200)), normala proti vzhodu, normala proti severu
                           (127,5 + 127,5·n), delež gozda (ESA WorldCover 2021, CC BY 4.0). Nad grebenom je ponovljena najvišja točka terena; rob izreže `greben.json`.
  hod-sonca/greben.json    vrh terena po azimutih na 0,25° (razlike v stotinkah stopinje) in obzorje iz data/horizons.json
                           (`h`, desetinke stopinje), vidni vrhovi (`v`: ime, višina, azimut)

Za sonce (kdaj ga greben zakrije) ostaja merodajen `data/horizons.json`; ta slika je samo za prikaz.

Usage: python3 tools/build_razgled.py --dem-dir DIR --gozd gozd.npy
  gozd.npy: razred 10 (drevje) iz WorldCover v200, okno 14,52–15,32 °E in 46,05–46,60 °N, 12000 celic na stopinjo, sever zgoraj
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_horizons import K_REFRACT, MAX_M, PLACES, PX, R_EARTH, SKIP_M, load_dem, sample  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AZ, E0, DE, ROWS = 0.1, -1.5, 0.05, 320
# Vrhovi, podpisani na grebenu (viri: hribi.net, visitsavinjska.com; lega in višina preverjeni na DEM). Skript zavrne vrh, ki ga
# bližnji hrib zakrije: preval Lipa, Črnivec, Vivodnik, Boskovec in Veliki Rogatec se s postaje ne vidijo.
VRHOVI = [("Tolsti vrh", 1077, 46.27319, 14.92915), ("Goli vrh", 1427, 46.2479, 14.8588), ("Špic", 1499, 46.2640, 14.8210)]


def peak(dem, lat, lon, obs, la, lo):
    """Azimut vrha, njegova višina v DEM in za koliko stopinj gleda čez vse, kar je pred njim."""
    dy, dx = (la - lat) * 111320.0, (lo - lon) * 111320.0 * np.cos(np.radians(lat))
    dist, q = np.hypot(dx, dy), np.arange(-3, 4) / PX
    ang = lambda h, d: np.degrees(np.arctan2(h - obs - d * d / (2 * R_EARTH) * (1 - K_REFRACT), d))  # noqa: E731
    d = np.arange(SKIP_M, dist - 120, 15.0)
    h = sample(dem, la + q[:, None], lo + q[None, :]).max()
    return np.degrees(np.arctan2(dx, dy)) % 360, h, ang(h, dist) - ang(sample(dem, lat + (la - lat) * d / dist, lon + (lo - lon) * d / dist), d).max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem-dir", required=True)
    ap.add_argument("--gozd", required=True)
    arg = ap.parse_args()
    dem, wood = load_dem(arg.dem_dir), gaussian_filter(np.load(arg.gozd).astype("float32"), 1.2)
    p = PLACES[0]
    lat, lon, obs = p["lat"], p["lon"], p["elev"] + 8.0   # nekaj metrov nad tlemi, da ravnina pred postajo ne zapre pogleda
    mx = 111320.0 * np.cos(np.radians(lat))
    cy, cx = (47.0 - lat) * PX - 0.5, (lon - 14.0) * PX - 0.5
    r = int(MAX_M / 21) + 40
    y0, y1, x0, x1 = max(0, int(cy) - r), int(cy) + r, max(0, int(cx) - r), int(cx) + r
    win = dem[y0:y1, x0:x1]
    soft = gaussian_filter(win, 1.0)   # površinski model ima drevesa in strehe: rahlo zgladi
    slopes = []
    for s in (4.5, 2.2, 1.1):          # blizu bolj zglajeno (celica 30 m je tam velika), daleč ostro
        gy, gx = np.gradient(gaussian_filter(win, s))
        slopes.append((gx / (mx / PX), -gy / (111320.0 / PX)))
    d = np.concatenate([np.arange(SKIP_M, 3000, 10.0), np.arange(3000, 10000, 20.0), np.arange(10000, MAX_M + 1, 40.0)])
    drop = d ** 2 / (2 * R_EARTH) * (1 - K_REFRACT)
    elev = E0 + DE * np.arange(ROWS)
    n = int(round(360 / AZ))
    img, ridge = np.zeros((4, ROWS, n), np.uint8), np.zeros(n)
    for i in range(n):
        a = np.radians(i * AZ)
        yy = (47.0 - lat - d * np.cos(a) / 111320.0) * PX - 0.5 - y0
        xx = (lon + d * np.sin(a) / mx - 14.0) * PX - 0.5 - x0
        h = map_coordinates(soft, [yy, xx], order=1, mode="nearest")
        ang = np.maximum.accumulate(np.degrees(np.arctan2(h - obs - drop, d)))
        ridge[i] = ang[-1]
        k = np.searchsorted(ang, elev)
        k = np.minimum(k, np.searchsorted(ang, ang[-1]))   # nad grebenom ponovi njegovo točko
        w, u = np.clip((d[k] - 1500) / 3000, 0, 1), np.clip((d[k] - 400) / 900, 0, 1)
        e, m = [sum(f * map_coordinates(g[q], [yy[k], xx[k]], order=1, mode="nearest") for f, g in zip((1 - u, u * (1 - w), u * w), slopes)) for q in (0, 1)]
        z = 1 / np.sqrt(1 + e * e + m * m)
        img[:, :, i] = np.round([255 * np.log(d[k] / SKIP_M) / np.log(MAX_M / SKIP_M), 127.5 - 127.5 * e * z, 127.5 - 127.5 * m * z,
                                 255 * map_coordinates(wood, [(46.60 - lat - d[k] * np.cos(a) / 111320.0) * 12000, (lon + d[k] * np.sin(a) / mx - 14.52) * 12000], order=1, mode="nearest")])
    out = os.path.join(ROOT, "hod-sonca")
    os.makedirs(out, exist_ok=True)
    Image.fromarray(img[:, ::-1].reshape(4 * ROWS, n)).save(os.path.join(out, "razgled.webp"), quality=80, method=6)
    r2 = [int(round(100 * np.interp(j * 2.5, np.arange(n + 1), np.append(ridge, ridge[0])))) for j in range(1440)]
    hz = json.load(open(os.path.join(ROOT, "data", "horizons.json")))["places"][0]["horizon"]
    dif = np.array([hz[a] - r2[4 * a] / 100 for a in range(360)])
    names = []
    for ime, m, la, lo in VRHOVI:
        az, h, over = peak(dem, lat, lon, obs, la, lo)
        print(f"{ime}: azimut {az:.1f}°, DEM {h:.0f} m, nad ovirami {over:+.2f}°")
        assert over > -0.05 and abs(h - m) < 25, ime
        names.append([ime, m, round(float(az), 1)])
    with open(os.path.join(out, "greben.json"), "w") as f:
        json.dump({"g": [r2[0]] + [b - a for a, b in zip(r2, r2[1:])], "h": [round(10 * v) for v in hz], "v": names}, f, ensure_ascii=False, separators=(",", ":"))
    print("greben", min(r2), max(r2), "| obzorje − greben: mediana %.2f, razpon %.2f…%.2f" % (np.median(dif), dif.min(), dif.max()))


if __name__ == "__main__":
    main()
