#!/usr/bin/env python3
"""Enkratno: sneg-1952/karta.webp -- razredi višine snega 15. 2. 1952 (karta ARSO, kot build_sneg_1952.py) na našem reliefu. Okvir (lon, lat) je KARTA_OKVIR, isti kot v generate_sneg1952_page.py.
Raba: python3 tools/build_sneg_1952_karta.py m-xxx.png   (Pillow, numpy, scipy)"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sneg_1952 import BARVE, KONTROLA, R, tm  # noqa: E402

KARTA_OKVIR = (13.33, 45.38, 16.65, 46.92)
SVETLOBA = 1         # sonce s severozahoda, kot je na kartah običaj
PALETA = [(196, 187, 150), (222, 233, 243), (188, 215, 238), (146, 191, 229), (98, 158, 215), (58, 119, 190), (36, 82, 158), (22, 44, 108)]


def main(pot, W=1280):
    lo0, la0, lo1, la1 = KARTA_OKVIR
    H = round(W * (la1 - la0) / (lo1 - lo0) / np.cos(np.radians(46.15)))
    im = np.asarray(Image.open(pot).convert("RGB")).astype(int)
    K = {k[0]: k for k in json.loads((R / "kurenti/leta.json").read_text())["kraji"]}
    n = [i for i in KONTROLA if i in K]; X, Y = tm(np.array([K[i][1] for i in n]), np.array([K[i][2] for i in n])); P = np.array([KONTROLA[i] for i in n]); A = np.c_[X, Y, np.ones(len(X))]; ok = np.ones(len(X), bool)
    for _ in range(3): M = np.linalg.lstsq(A[ok], P[ok], rcond=None)[0]; ok = np.hypot(*(A @ M - P).T) < 6
    raz = np.abs(im[:, :, None, :] - np.array(BARVE)).sum(3); C = np.where(raz.min(2) < 12, raz.argmin(2), -1); C[555:890, 1140:] = -1      # brez legende
    nic = nd.distance_transform_edt(C < 0, return_indices=True, return_distances=False); C = C[nic[0], nic[1]]                               # reke, pike in napisi dobijo najbližji razred
    glas = np.stack([nd.gaussian_filter((C == i).astype(np.float32), 2.2) for i in range(8)])
    lon, lat = np.meshgrid(np.linspace(lo0, lo1, W), np.linspace(la1, la0, H)); x, y = tm(lat, lon); u = x * M[0, 0] + y * M[1, 0] + M[2, 0]; v = x * M[0, 1] + y * M[1, 1] + M[2, 1]
    G = np.stack([nd.map_coordinates(g, [v, u], order=1, mode="nearest") for g in glas]); G = G ** 3; G /= G.sum(0); barva = np.tensordot(np.array(PALETA, np.float32), G, axes=([0], [0])) / 255
    O = (12.9, 45.05, 17.1, 47.15); vis = np.asarray(Image.open(R / "prvo-sonce/visine.webp").convert("RGB")).astype(np.float32); h, w = vis.shape[:2]
    p = [(O[3] - lat) / (O[3] - O[1]) * h - .5, (lon - O[0]) / (O[2] - O[0]) * w - .5]; slo = nd.map_coordinates(nd.gaussian_filter(vis[..., 2], .8), p, order=1) / 255
    rel = np.asarray(Image.open(R / "prvo-sonce/relief.webp").convert("RGB"))[..., 0].astype(np.float32); rh, rw = rel.shape   # zgornji četrtini slike: naklon vzhod–zahod in sever–jug
    q = [p[0] / h * rh / 2, p[1] / w * rw / 2]; gx, gy = (nd.map_coordinates(d, q, order=1) / 255 - .5 for d in (rel[:rh // 2, :rw // 2], rel[:rh // 2, rw // 2:])); return barva, slo, gx, gy, H, W


if __name__ == "__main__":
    b, s, gx, gy, H, W = main(sys.argv[1]); print(H, W, "naklon", gx.std(), gy.std(), "slo", s.min(), s.max())
    sen = np.clip(1 + 1.15 * (gx - gy) * np.sign(SVETLOBA), .5, 1.5)[..., None]; a = np.clip((s - .35) / .3, 0, 1)
    out = np.dstack([np.clip(np.moveaxis(b, 0, -1) * sen, 0, 1), a]); Image.fromarray((out * 255).astype("uint8"), "RGBA").save(R / "sneg-1952/karta.webp", quality=80, method=6)
