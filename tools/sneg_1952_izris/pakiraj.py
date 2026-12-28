"""Iz izrisov (scena.py) naredi gradivo strani: sneg-1952/s-<cm>[-m].webp, prag.webp, odrasel.webp, otrok.webp ter KAM in LIKA v prizor.js.
Raba: python3 tools/sneg_1952_izris/pakiraj.py MAPA_IZRISOV"""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import median_filter
R = Path(__file__).resolve().parents[2]; V, IZ = Path(sys.argv[1]), R / "sneg-1952"; LIK = (1.20, -.72); PX, PY = -1.02, -.62
def d_(X, Y):  # enako kot v scena.py
    v = .030 * np.sin(X * 1.3 + .6) * np.cos(Y * .9) + .022 * np.sin(X * 2.9 + Y * 1.7) + .012 * np.sin(X * 6.1 - Y * 4.3 + 1)
    return v + .05 * np.exp(np.minimum(Y, 0) / .35) - .05 * np.exp(-((X - LIK[0]) ** 2 + (Y - LIK[1]) ** 2) / .09) - .03 * np.exp(-((X - PX) ** 2 + (Y - PY) ** 2) / .01)
q = np.load(V / "polozaj.npz"); p, M, (x0, x1, y0, y1, zz) = q["p"], q["M"], q["okvir"]
T = p[..., 2] - d_(p[..., 0], p[..., 1]); T = median_filter(np.where(p[..., 1] > 30, 9, T), 3)
r_ = np.clip((T * 100 + 10) / 320 * 255, 0, 255); g_ = r_.round(); f_ = (r_ - g_ + .5) * 255   # R grobo, G ostanek: vsota se linearno filtrira, sam R bi dal stopnice po 1,25 cm
Image.fromarray(np.dstack([g_, f_.round(), 0 * g_]).astype("uint8")).save(IZ / "prag.webp", lossless=True, exact=True)
Mi = np.linalg.inv(M); a, b = Mi @ np.array([*LIK, 0, 1]), Mi @ np.array([0, 0, 1, 0]); sx, sy = -zz / (x1 - x0), -zz / (y1 - y0)   # točka v prostoru kamere: x' = a + z·b, globina = −z'
KAM = dict(d=-a[2], dz=-b[2], x=a[0] * sx, xz=b[0] * sx, y=a[1] * sy, yz=b[1] * sy, vdol=float(d_(*LIK)))
LIKA = {}
for k in ("odrasel", "otrok"):
    im = Image.open(V / f"{k}.png").convert("RGBA"); A = np.asarray(im)[..., 3] > 6; ys, xs = np.where(A); W, H = im.size; o = (max(0, xs.min() - 3), max(0, ys.min() - 3), min(W, xs.max() + 4), min(H, ys.max() + 4)); im.crop(o).save(IZ / f"{k}.webp", quality=88, method=6, exact=False)
    n = (.5 + KAM["x"] / KAM["d"], .5 - KAM["y"] / KAM["d"]); LIKA[k] = dict(o=[round(float(o[0] / W), 5), round(float(o[1] / H), 5), round(float(o[2] / W), 5), round(float(o[3] / H), 5)], n=[round(float(v), 5) for v in n])
s = (IZ / "prizor.js").read_text()
for ime, vr in (("KAM", {k: round(float(v), 6) for k, v in KAM.items()}), ("LIKA", LIKA)): s = re.sub(rf"/\*{ime}\*/.*?/\*{ime}\*/", lambda _: f"/*{ime}*/{json.dumps(vr)}/*{ime}*/", s)
(IZ / "prizor.js").write_text(s)
vis = json.loads(re.search(r"VIS = (\[.*?\])", s).group(1)); vsota = 0
for i, cm in enumerate(vis):
    f = V / ("s-1.png" if not cm else f"s{cm / 100:.1f}.png")
    if not f.exists(): print("manjka", f.name); continue
    im = Image.open(f).convert("RGB")
    im.save(IZ / f"s-{cm}.webp", quality=80, method=6); im.resize((900, 750), Image.LANCZOS).save(IZ / f"s-{cm}-m.webp", quality=76, method=6); vsota += (IZ / f"s-{cm}.webp").stat().st_size
print("KAM", KAM, "LIKA", LIKA, "sličice", vsota // 1024, "kB")
