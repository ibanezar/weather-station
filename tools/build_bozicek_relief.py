#!/usr/bin/env python3
"""
tools/build_bozicek_relief.py -- ENKRATEN (ročen) izračun nočne pokrajine za /bozicek/ (3D let nad Slovenijo).

Iz Copernicus GLO-30 (AWS Open Data) naredi dve sliki v istem okvirju (OKVIR):
  * bozicek/teren.webp   zapečena mesečina: senčenje, sence hribov, odprtost neba, sneg v gorah, vode, meja Slovenije,
  * bozicek/visine.webp  višine za 3D mrežo (brezizgubno, 8 bitov, kodirano s korenom: h = HMAX · (v/255)²).
Izhoda sta commitana. Podlaga je samo prikaz: nobena številka na strani ne izhaja iz nje.

  * Voda: GLO-30 ima jezera in večje reke zravnane, zato je voda tam, kjer je polje v okolici 3 × 3 celic povsem ravno.
  * Sneg: narisan od SNOW_M navzgor po meritvah ARSO 23. 12. 2026 (Uršlja gora 3 cm, Krvavec 12 cm, Vogel 39 cm, nižine 0 cm).
  * Luna sveti od severovzhoda in nizko, da se relief vidi: to je risba, ne položaj Lune.

    pip install --only-binary :all: tifffile imagecodecs numpy scipy pillow
    npm pack world-atlas  (meja: Natural Earth 1 : 10 mio, javna last)
    python3 tools/build_bozicek_relief.py --dem-dir DIR --atlas countries-10m.json
"""
import argparse
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "bozicek")
OKVIR = (12.5, 45.0, 17.5, 47.75)      # lon0, lat0, lon1, lat1 -- isti v bozicek/let.js (test_bozicek.mjs)
HMAX = 3800.0
SNOW_M = (1450.0, 1850.0)              # prehod kopno → sneg
TILES_LAT, TILES_LON = (47, 46, 45), (12, 13, 14, 15, 16, 17)
PX, BLOCK = 3600, 6                    # 1″ → 6″ (~185 × 128 m)
W = 3072
MOON_AZ, MOON_ALT, EXAG = 48.0, 24.0, 1.9


def tile(path):
    import tifffile
    a = tifffile.imread(path).astype("float32")[:PX, :PX]
    if a.shape != (PX, PX):                                  # severneje je stolpcev manj
        a = nd.zoom(a, (PX / a.shape[0], PX / a.shape[1]), order=1)
    flat = (nd.maximum_filter(a, 3) - nd.minimum_filter(a, 3)) < 0.01
    n = PX // BLOCK
    m = lambda q: q.reshape(n, BLOCK, n, BLOCK).mean(axis=(1, 3))      # noqa: E731
    return m(a), m(flat.astype("float32"))


def border(atlas, w, h, ss=2):
    """Maska Slovenije in razdalja do meje iz topojson world-atlas."""
    t = json.load(open(atlas))
    sx, sy = t["transform"]["scale"]
    tx, ty = t["transform"]["translate"]
    arcs = []
    for a in t["arcs"]:
        p = np.cumsum(np.array(a), axis=0)
        arcs.append(p * [sx, sy] + [tx, ty])
    g = next(g for g in t["objects"]["countries"]["geometries"] if g["properties"]["name"] == "Slovenia")
    polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    lon0, lat0, lon1, lat1 = OKVIR
    for poly in polys:
        pts = np.concatenate([arcs[i] if i >= 0 else arcs[~i][::-1] for i in poly[0]])
        d.polygon([((x - lon0) / (lon1 - lon0) * w * ss, (lat1 - y) / (lat1 - lat0) * h * ss) for x, y in pts], fill=255)
    m = np.asarray(im.resize((w, h), Image.LANCZOS), dtype="float32") / 255
    ins = m > .5
    return m, np.where(ins, nd.distance_transform_edt(ins), nd.distance_transform_edt(~ins))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem-dir", required=True)
    ap.add_argument("--atlas", required=True)
    a = ap.parse_args()
    jobs = [os.path.join(a.dem_dir, f"N{la}_E{lo:03d}.tif") for la in TILES_LAT for lo in TILES_LON]
    with ThreadPoolExecutor(4) as ex:
        r = list(ex.map(tile, jobs))
    k = len(TILES_LON)
    big = [np.concatenate([np.concatenate([r[j * k + i][c] for i in range(k)], 1) for j in range(len(TILES_LAT))], 0) for c in (0, 1)]
    lon0, lat0, lon1, lat1 = OKVIR
    n = PX // BLOCK
    sl = (slice(round((48 - lat1) * n), round((48 - lat0) * n)), slice(round((lon0 - 12) * n), round((lon1 - 12) * n)))
    z, wat = (b[sl] for b in big)
    mid = math.radians((lat0 + lat1) / 2)
    H = round(W * (lat1 - lat0) / ((lon1 - lon0) * math.cos(mid)))
    f = lambda q: np.asarray(Image.fromarray(q).resize((W, H), Image.LANCZOS))   # noqa: E731
    z, wat = np.clip(f(z), 0, HMAX), np.clip(f(wat), 0, 1)
    dx = (lon1 - lon0) * 111320 * math.cos(mid) / W                               # m na točko (enako v obe smeri)
    ze = z * EXAG

    gy, gx = np.gradient(ze, dx)
    nx, ny, nz = -gx, gy, np.ones_like(gx)                                         # x vzhod, y sever
    ln = np.sqrt(nx * nx + ny * ny + 1)
    az, al = math.radians(MOON_AZ), math.radians(MOON_ALT)
    L = (math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al))
    dif = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / ln, 0, 1)

    # sence hribov: hoja proti Luni
    occ = np.full_like(z, -1e9)
    s = 1.0
    while s < 170:
        ox, oy = round(math.sin(az) * s), -round(math.cos(az) * s)
        iy, ix = np.clip(np.arange(H) + oy, 0, H - 1), np.clip(np.arange(W) + ox, 0, W - 1)
        q = ze[iy][:, ix] - s * dx * math.tan(al)
        np.maximum(occ, q, out=occ)
        s *= 1.035 if s > 28 else 1
        s += 1
    sh = nd.gaussian_filter(np.clip(1 - (occ - ze) / 90, 0, 1), 0.7)

    ao = np.zeros_like(z)
    for sg, wt in ((3, .30), (10, .34), (34, .36)):
        ao += wt * np.clip(.5 + (ze - nd.gaussian_filter(ze, sg)) / (sg * dx * .55), 0, 1)

    rng = np.random.default_rng(24)
    noise = nd.gaussian_filter(rng.standard_normal(z.shape), 2.2)
    noise /= noise.std()
    slope = 1 / ln
    snow = np.clip((z + 70 * noise - SNOW_M[0]) / (SNOW_M[1] - SNOW_M[0]), 0, 1) * np.clip((slope - .30) / .28, .25, 1)
    fine = nd.gaussian_filter(rng.standard_normal(z.shape), .8)
    fine /= fine.std()
    forest = np.clip((1 - slope) * 3.4 + .1 * noise, 0, 1)                         # strmina ≈ gozd (samo za ton)
    lum = (.062 - .030 * forest) * (1 + .10 * fine * forest)
    alb = np.stack([lum * .62, lum * .92, lum * 1.30], -1) * (1 - snow[..., None]) + np.array([.80, .88, 1.0]) * snow[..., None] * .72
    moon, sky = np.array([.80, .92, 1.20]) * 2.5, np.array([.16, .30, .62]) * .95
    rgb = alb * (moon * (dif * sh)[..., None] + sky * (ao ** 1.25)[..., None])

    sea = nd.gaussian_filter((z < .6).astype("float32"), .6)
    w1 = np.clip(np.maximum(wat * 1.5, 0), 0, 1)
    w1 = np.where(z < .6, 0, w1)
    rgb = rgb * (1 - w1[..., None]) + np.array([.13, .25, .42]) * w1[..., None]
    rgb = rgb * (1 - sea[..., None]) + np.array([.010, .026, .062]) * sea[..., None]

    ins, dist = border(a.atlas, W, H)
    out = 1 - ins
    grey = rgb.mean(-1, keepdims=True)
    rgb = rgb * ins[..., None] + (rgb * .62 + grey * .38 * np.array([.7, .95, 1.4])) * .42 * out[..., None]
    line = np.exp(-(dist / 1.5) ** 2) * .26 + np.exp(-dist / 9) * .03
    rgb += line[..., None] * np.array([.62, .82, 1.0])

    img = 1 - np.exp(-1.55 * rgb)
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    img += (rng.random(img.shape[:2]) - .5)[..., None] / 255
    os.makedirs(OUT, exist_ok=True)
    t = os.path.join(OUT, "teren.webp")
    Image.fromarray((np.clip(img, 0, 1) * 255).round().astype("uint8")).save(t, "WEBP", quality=80, method=6)
    hs = np.asarray(Image.fromarray(nd.gaussian_filter(z, 1.5)).resize((768, round(768 * H / W)), Image.BOX))
    v = np.sqrt(np.clip(hs, 0, HMAX) / HMAX) * 255
    h = os.path.join(OUT, "visine.webp")
    Image.fromarray(v.round().astype("uint8")).convert("RGB").save(h, "WEBP", lossless=True, method=6)
    print(f"✓ {W}×{H}, {dx:.0f} m/točko; teren {os.path.getsize(t) // 1024} kB, višine {os.path.getsize(h) // 1024} kB, z {z.max():.0f} m")


if __name__ == "__main__":
    main()
