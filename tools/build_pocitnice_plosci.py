#!/usr/bin/env python3
"""Plošči za /zimske-pocitnice/: meja med vzhodno in zahodno skupino počitnic -> strani.webp (razdalje do robov) in rob.json (obrisa). Enkratno, ročno.
pip install numpy pillow scipy contourpy. Meja teče po naseljih (brez-sonca/naselja.json, občine iz data/pocitnice-obcine.json) in je zglajena, zato na nekaj km natančna."""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from contourpy import contour_generator
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); OKVIR = (12.9, 45.05, 17.1, 47.15); W, H = 1024, 732
KX, KY = 111.32 * np.cos(np.radians(46.1)), 111.32; sx = (OKVIR[2] - OKVIR[0]) * KX / (W - 1)
wx = lambda lon: (np.asarray(lon) - 14.85) * KX
wy = lambda lat: (np.asarray(lat) - 46.12) * KY
slo = np.asarray(Image.open(f"{K}/prvo-sonce/visine.webp").convert("RGB"))[:, :, 2] / 255.
N = json.load(open(f"{K}/brez-sonca/naselja.json")); z = {o for v in json.load(open(f"{K}/data/pocitnice-obcine.json"))["zahod"].values() for o in v}
P = np.array([[wx(n[3]), wy(n[2])] for n in N["n"]]); S = np.array([N["obcine"][n[1]] in z for n in N["n"]], float)
X, Y = np.meshgrid(wx(np.linspace(OKVIR[0], OKVIR[2], W)), wy(np.linspace(OKVIR[3], OKVIR[1], H)))
d, i = cKDTree(P).query(np.stack([X.ravel(), Y.ravel()], 1), k=1); zah = nd.gaussian_filter(S[i].reshape(H, W), 5.5)
lab, n = nd.label(zah > .5)                                                             # brez otočkov: največji kos vsake strani
if n > 1: v = nd.sum(np.ones_like(lab), lab, range(1, n + 1)); zah = np.where((zah > .5) & (lab != 1 + int(np.argmax(v))), .0, zah)
sm = nd.gaussian_filter(slo, 1.6); dist = lambda m: (nd.distance_transform_edt(m) - nd.distance_transform_edt(~m)) * sx
ds, dz = nd.gaussian_filter(dist(sm > .5), 1), nd.gaussian_filter(dist(zah > .5), 1); notri = np.minimum(ds, np.abs(dz)).clip(0, 50)
kod = lambda a, m: np.clip((a / m * .5 + .5) * 255, 0, 255)
im = np.stack([kod(ds, 8), kod(dz, 8), notri / 50 * 255], 2).round().astype("uint8"); Image.fromarray(im).resize((768, 549), Image.LANCZOS).save(f"{K}/zimske-pocitnice/strani.webp", lossless=True, method=6)
rob = []
for s in (-1, 1):                                                                       # 0 vzhod, 1 zahod; samo največji obris
    c = max(contour_generator(X[0], Y[:, 0], np.minimum(ds, s * dz)).lines(0.), key=len); L = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.linspace(0, L[-1], int(L[-1] / .8))
    q = np.stack([np.interp(t, L, c[:, 0]), np.interp(t, L, c[:, 1])], 1); a = np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) / 2
    if a < 0: q = q[::-1]
    rob.append([round(float(v), 2) for v in q.ravel()]); print("obris", ["vzhod", "zahod"][s > 0], len(q), "točk,", round(abs(a)), "km²")
json.dump(rob, open(f"{K}/zimske-pocitnice/rob.json", "w"), separators=(",", ":")); print(os.path.getsize(f"{K}/zimske-pocitnice/strani.webp"), os.path.getsize(f"{K}/zimske-pocitnice/rob.json"))
