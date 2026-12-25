#!/usr/bin/env python3
"""
tools/build_prvo_sonce.py -- ENKRATEN (ročen) izračun za /prvo-sonce/: kdaj 1. januarja 2027 sonce prvič posije v vsak kraj.

Koraki (vsak zapiše svoj izhod; vse je geometrija ob jasnem nebu, ne napoved):
  dem     <delo>/dem.npy             višine brez stavb: v naseljih in na ravnem je iz površinskega modela izločeno vse, kar je ožje od ~200 m
  kraji   prvo-sonce/kraji.json      ura prvega žarka za vsak kraj, razpon po naselju in obzorje v treh plasteh
  cas     <delo>/cas.npy             minuta prvega žarka za vsako točko pokrajine (~105 m)
  slike   prvo-sonce/*.webp, luci.bin podlage za 3D prizor (barva, relief, čas, višine) in lučke

Metoda: obzorje iz Copernicus GLO-30 (površinski model: gozd in stavbe so vključeni) do 160 km, z ukrivljenostjo Zemlje in
lomom svetlobe (koeficient 0,13); položaj sonca je tools/sonce_horizont.py. Prvi žarek = zgornji rob sonca nad obzorjem,
lom ob obzorju po Sæmundssonu (pri višjem obzorju je manjši kot koledarskih 34′). Najbližjih 150 m je preskočenih.
Ura kraja je čas, ko sonce doseže POLOVICO naselja (mediana do 40 pozidanih točk, ESA WorldCover 2021), razpon je 10.–90. percentil.
Ena sama točka ne zadošča: v Ljubljani se deli mesta razlikujejo za več kot uro. Prvi preizkus (24. 12. 2026) je z eno točko in s
stavbami v modelu za Ljubljano dal 9.11.

    pip install --only-binary :all: tifffile imagecodecs numpy scipy pillow
    python3 tools/build_prvo_sonce.py kraji|cas|slike --dem DIR --sat DIR --delo DIR [--atlas countries-10m.json]
"""
import argparse
import datetime
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "prvo-sonce")
OKVIR = (12.9, 45.05, 17.1, 47.15)            # lon0, lat0, lon1, lat1 -- isti v prvo-sonce/prizor.js (test)
DAN = datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc).timestamp() - 3600   # polnoč po našem času
PX, SKIP_M, MAX_M, R, K = 3600, 150, 160000, 6371000.0, 0.13
AZ = np.arange(112, 226, .5)                  # azimuti sonca od vzhoda do ~14.30
T = np.arange(435, 880, .25)                  # minute dneva
PLASTI = (3000, 12000)                        # bližnji, srednji in daljni hribi (m)
W = 3072
H = round(W * (OKVIR[3] - OKVIR[1]) / ((OKVIR[2] - OKVIR[0]) * math.cos(math.radians((OKVIR[1] + OKVIR[3]) / 2))))
NIKOLI = 9999


def lom(e):
    """Lom svetlobe (°) za geometrično višino e (°), Sæmundsson."""
    e = np.maximum(e, -1.2)
    return 1.02 / np.tan(np.radians(e + 10.3 / (e + 5.11))) / 60


def rob(lat, lon, t):
    """Navidezna višina zgornjega roba sonca (°) in azimut za minute dneva t."""
    e, a = sh.sun_position(lat, lon, DAN + np.asarray(t) * 60)
    return e + lom(e) + .267, a


def dem(a):
    """GLO-30, 44–47° S, 13–18° V v četrtinah metra (sonce pride z jugovzhoda, severnejših ploščic ni treba), brez stavb."""
    import tifffile
    rows = []
    d = a.dem
    if True:
        for la in (46, 45, 44):
            r = []
            for lo in (13, 14, 15, 16, 17):
                p = os.path.join(d, f"N{la}_E{lo:03d}.tif")
                r.append(np.round(tifffile.imread(p) * 4).astype("int16") if os.path.exists(p) else np.zeros((PX, PX), "int16"))
            rows.append(np.concatenate(r, 1))
    z = np.concatenate(rows, 0)
    o = nd.minimum_filter(z, (7, 9))                                      # odpiranje ~210 m: stavbe in ozki nasadi izginejo, hribi ostanejo
    o = nd.maximum_filter(o, (7, 9))
    c = nd.gaussian_filter(o[::4, ::4].astype("float32") / 4, 2)          # naklon zglajenega terena
    gy, gx = np.gradient(c, 4 * 30.9, 4 * 21.4)
    ravno_ = np.kron(np.hypot(gx, gy) < .08, np.ones((4, 4), bool))
    hise = nd.maximum_filter(pozidano(a.sat)[3000:9000, 3000:] == 50, 3)    # 45–47° S, 13–18° V
    iy, ix = (np.arange(7200) * 3000 // PX), (np.arange(z.shape[1]) * 3000 // PX)
    ravno_[:7200] |= hise[iy][:, ix]
    z[ravno_] = o[ravno_]
    np.save(os.path.join(a.delo, "dem.npy"), z)
    print("dem", z.shape, f"zravnano {ravno_.mean():.0%}")


class Dem:
    def __init__(self, delo):
        self.a = np.load(os.path.join(delo, "dem.npy"), mmap_mode="r")

    def __call__(self, lat, lon):
        a = self.a
        x, y = (lon - 13) * PX - .5, (47 - lat) * PX - .5
        x0, y0 = np.clip(x.astype("int32"), 0, a.shape[1] - 2), np.clip(y.astype("int32"), 0, a.shape[0] - 2)
        fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
        return ((a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy) / 4


RAZ = np.concatenate([np.arange(SKIP_M, 3000, 30.), np.arange(3000, 30000, 90.), np.arange(30000, MAX_M + 1, 300.)])
PADEC = RAZ ** 2 / (2 * R) * (1 - K)


def obzorje(dem, lat, lon, plasti=False):
    """Višina obzorja (°) po azimutih AZ (sme biti negativna); po želji še po plasteh razdalj."""
    g = float(dem(np.array([lat]), np.array([lon]))[0]) + 1.5
    a, d = np.radians(AZ)[:, None], (RAZ / R)[None]
    la = math.radians(lat)
    sla = np.sin(la) * np.cos(d) + np.cos(la) * np.sin(d) * np.cos(a)
    lo = lon + np.degrees(np.arctan2(np.sin(a) * np.sin(d) * np.cos(la), np.cos(d) - np.sin(la) * sla))
    h = np.degrees(np.arctan2(dem(np.degrees(np.arcsin(sla)), lo) - g - PADEC, RAZ))
    if not plasti:
        return g - 1.5, h.max(1)
    m = [RAZ < PLASTI[0], (RAZ >= PLASTI[0]) & (RAZ < PLASTI[1]), RAZ >= PLASTI[1]]
    return g - 1.5, h.max(1), [h[:, q].max(1) for q in m]


def prvi(lat, lon, hz):
    """Minuta prvega žarka (NIKOLI, če ga do 14.40 ni) in azimut sonca takrat."""
    e, a = rob(lat, lon, T)
    ok = np.flatnonzero(e > np.interp(a, AZ, hz))
    if not ok.size:
        return NIKOLI, 0.
    return float(T[ok[0]]), float(a[ok[0]])


def ravno(lat, lon):
    return prvi(lat, lon, np.zeros(AZ.size))[0]


DEM = None


def _kraj(q):
    ime, lat, lon, preb, prem, pts = q
    s = sorted((prvi(a, b, obzorje(DEM, a, b)[1])[0], a, b) for a, b in pts)
    t, a, b = s[len(s) // 2]                                               # točka, ki sonce dobi ob uri polovice naselja: iz nje je tudi obzorje
    s = [q[0] for q in s]
    g, hz, pl = obzorje(DEM, a, b, True)
    az = prvi(a, b, hz)[1]
    return dict(ime=ime, lat=lat, lon=lon, preb=preb, m=round(g), t=t, az=az, r=ravno(lat, lon), prem=prem, deli=s, med=t,
                hz=[[round(float(v), 1) for v in p[::2]] for p in pl])


def pozidano(sat):
    """ESA WorldCover (razred 50) na 1/3000°, okvir 12–18° V, 45–48° S."""
    return np.concatenate([np.load(os.path.join(sat, f"map{e}.npy")) for e in (12, 15)], 1)


def tocke(sat):
    """Premakni točko kraja v najgosteje pozidani del in izberi do 40 točk po naselju (razpon ur)."""
    m = pozidano(sat) == 50
    g = nd.gaussian_filter(m.astype("float32"), (9, 6.5))                 # ~250 m
    rng = np.random.default_rng(1)
    out = []
    for ime, lat, lon, preb in json.load(open(os.path.join(ROOT, "data", "bozicek-kraji.json"), encoding="utf-8"))["kraji"]:
        lat, lon = POPRAVKI.get(ime, (lat, lon))
        y, x = (48 - lat) * 3000, (lon - 12) * 3000
        rkm = 1.1 if ime not in POPRAVKI else .6
        ry, rx = int(rkm / 111.32 * 3000), int(rkm / 77.2 * 3000)
        y0, x0 = int(y) - ry, int(x) - rx
        yy, xx = np.mgrid[y0:y0 + 2 * ry, x0:x0 + 2 * rx]
        dkm = np.hypot((yy - y) / 3000 * 111.32, (xx - x) / 3000 * 77.2)
        w = g[y0:y0 + 2 * ry, x0:x0 + 2 * rx] * np.exp(-(dkm / .7) ** 2)
        prem, pts, nl, no = 0., [], lat, lon
        if ime in GORE:                                                    # koča ali prelaz: okolica 250 m
            pts = [(lat + .00225 * u, lon + .00323 * v) for u in (-1, -.5, 0, .5, 1) for v in (-1, -.5, 0, .5, 1) if u * u + v * v <= 1]
        elif w.max() > .02:
            i = np.unravel_index(w.argmax(), w.shape)
            nl, no, prem = 48 - (yy[i] + .5) / 3000, 12 + (xx[i] + .5) / 3000, float(dkm[i])
            rr = min(2.2, .35 + (preb or 200) ** .42 * .017)
            d2 = np.hypot((yy - (48 - nl) * 3000) / 3000 * 111.32, (xx - (no - 12) * 3000) / 3000 * 77.2)
            c = np.argwhere(m[y0:y0 + 2 * ry, x0:x0 + 2 * rx] & (d2 < rr))
            c = c[rng.permutation(len(c))[:40]]
            pts = [(48 - (y0 + a + .5) / 3000, 12 + (x0 + b + .5) / 3000) for a, b in c]
        out.append((ime, float(nl), float(no), preb, round(prem, 2), pts))
    return out


# v data/bozicek-kraji.json so te točke v hribu ali v sosednjem zaselku (za let Božička to ni bilo pomembno)
POPRAVKI = {"Mojstrana": (46.4606, 13.9378), "Kranjska Gora": (46.4846, 13.7886), "Koroška Bela": (46.4287, 14.0983), "Dobrova": (46.0553, 14.4147),
            "Žetale": (46.2747, 15.7942), "Golte": (46.375, 14.915), "Menina planina": (46.2594, 14.8031), "Velika planina": (46.2958, 14.6417), "Vršič": (46.4331, 13.7436),
            "Črnivec": (46.2607, 14.7023)}
# vrhovi: približna lega, računa se najvišja točka modela v krogu ~600 m
VRHOVI = {"Trdinov vrh": (45.7602, 15.3195), "Bohor": (46.068, 15.4287), "Grintovec": (46.3575, 14.5358), "Boč": (46.2892, 15.6002), "Kum": (46.0875, 15.0725), "Mirna gora": (45.6313, 15.0949),
          "Donačka gora": (46.2612, 15.7446), "Triglav": (46.3783, 13.8367), "Snežnik": (45.5886, 14.4475), "Lisca": (46.0680, 15.2845), "Krn": (46.2661, 13.6586), "Uršlja gora": (46.4847, 14.9639), "Nanos": (45.7715, 14.0537), "Slavnik": (45.5336, 13.9756)}
GORE = {"Kredarica", "Črnivec", "Kanin", "Krvavec", "Golte", "Vogel", "Vršič", "Velika planina", "Menina planina", "Pokljuka (Rudno polje)", "Logarska dolina", "Rogla", "Kostel"}


GX, GY = 2048, 1464                          # mreža časa prvega žarka (~158 m)
AZK = np.arange(114, 220, 2.)


def mreza(a, GX=GX, GY=GY):
    """Višine na mreži GX×GY z enakim korakom podaljšane do 44° S in 18° V (od tam pride senca)."""
    import tifffile
    dlo, dla = (OKVIR[2] - OKVIR[0]) / GX, (OKVIR[3] - OKVIR[1]) / GY
    nx, ny = int((18 - OKVIR[0]) / dlo), int((OKVIR[3] - 44) / dla)
    lon, lat = OKVIR[0] + (np.arange(nx) + .5) * dlo, OKVIR[3] - (np.arange(ny) + .5) * dla
    c = np.load(os.path.join(a.delo, "dem.npy"), mmap_mode="r")
    z = np.zeros((ny, nx), "float32")
    n = 3                                                                 # povprečje n × n vzorcev v celici
    for i in range(n):
        for j in range(n):
            la, lo = lat + ((i + .5) / n - .5) * dla, lon + ((j + .5) / n - .5) * dlo
            y, x = np.clip(((47 - la) * PX).astype(int), 0, c.shape[0] - 1), np.clip(((lo - 13) * PX).astype(int), 0, c.shape[1] - 1)
            z += np.asarray(c[y][:, x], "float32") / 4 / n / n
    for t in [(47, e) for e in range(12, 18)] + [(46, 12), (45, 12)]:       # rob okvirja severno od 47° in zahodno od 13°
        q = tifffile.imread(os.path.join(a.dem, f"N{t[0]}_E{t[1]:03d}.tif")) if os.path.exists(os.path.join(a.dem, f"N{t[0]}_E{t[1]:03d}.tif")) else None
        iy, ix = np.flatnonzero((lat >= t[0]) & (lat < t[0] + 1)), np.flatnonzero((lon >= t[1]) & (lon < t[1] + 1))
        if q is not None and iy.size and ix.size:
            z[np.ix_(iy, ix)] = nd.uniform_filter(q.astype("float32"), 5)[((t[0] + 1 - lat[iy]) * q.shape[0]).astype(int)][:, ((lon[ix] - t[1]) * q.shape[1]).astype(int)]
    return np.maximum(z, 0), lat, lon, dla * 111.195, dlo * 111.195


def _obz(q):
    k, az, delo = q
    z = np.load(os.path.join(delo, "mreza.npy"), mmap_mode="r")
    z = np.asarray(z)
    dy = (OKVIR[3] - OKVIR[1]) / GY * 111.195
    o = np.full((GY, GX), -9., "float32")
    dlo = (OKVIR[2] - OKVIR[0]) / GX * 111.195
    r, s = math.radians(az), .16
    base = z[:GY, :GX] + 1.5
    last = None
    cosl = math.cos(math.radians(46.1))
    while s < 140:
        i, j = -math.cos(r) * s / dy, math.sin(r) * s / (dlo * cosl)
        ii, jj = int(round(i)), int(round(j))
        if (ii, jj) != last and (ii or jj):
            last = (ii, jj)
            y1, x0, x1 = min(z.shape[0], GY + ii), max(0, jj), min(z.shape[1], GX + jj)
            ds = math.hypot(ii * dy, jj * dlo * cosl) * 1000
            q_ = (z[ii:y1, x0:x1] - base[:y1 - ii, x0 - jj:x1 - jj] - ds * ds / (2 * R) * (1 - K)) / ds
            t = o[:y1 - ii, x0 - jj:x1 - jj]
            np.maximum(t, q_, out=t)
        s = s * 1.022 + .06
    np.save(os.path.join(delo, f"obz{k}.npy"), np.degrees(np.arctan(o)).astype("float16"))


def cas(a):
    z, lat, lon, dy, dx = mreza(a)
    np.save(os.path.join(a.delo, "mreza.npy"), z)
    with Pool(4) as p:
        p.map(_obz, [(k, az, a.delo) for k, az in enumerate(AZK)], chunksize=1)
    hz = np.stack([np.load(os.path.join(a.delo, f"obz{k}.npy")) for k in range(AZK.size)])
    cy, cx = np.linspace(0, GY - 1, 8), np.linspace(0, GX - 1, 12)
    la, lo = np.meshgrid(lat[:GY][cy.astype(int)], lon[:GX][cx.astype(int)], indexing="ij")
    yy, xx = np.meshgrid(np.linspace(0, 7, GY), np.linspace(0, 11, GX), indexing="ij")
    prej, out = np.full((GY, GX), -1., "float32"), np.full((GY, GX), float(NIKOLI), "float32")
    iy, ix = np.ogrid[:GY, :GX]
    for t in range(436, 880, 2):
        e, az = rob(la, lo, float(t))
        e, az = (nd.map_coordinates(q.astype("float32"), [yy, xx], order=1) for q in (e, az))
        k = np.clip((az - AZK[0]) / 2, 0, AZK.size - 1.001)
        k0 = k.astype("int32")
        f = k - k0
        m = e - (hz[k0, iy, ix] * (1 - f) + hz[k0 + 1, iy, ix] * f)
        n = (m > 0) & (out > 9000)
        out[n] = t - 2 * np.clip(m[n] / (m[n] - prej[n] + 1e-6), 0, 1)
        prej = np.minimum(m, -1e-3)
    np.save(os.path.join(a.delo, "cas.npy"), out)
    print("cas", out.shape, f"najprej {out.min():.1f}, brez sonca do 14.40: {(out > 9000).mean():.1%}")


def koda(t):
    """Minuta → 8 bitov: do 8.55 korak pol minute, potem redkeje; 255 = do 14.05 brez sonca. Obrat je v prvo-sonce/prizor.js (test)."""
    x = t - T0
    return np.where(x <= 90, x * 2, np.where(t > 845, 255, 180 + (-.5 + np.sqrt(np.maximum(.25 + .2 * (x - 90), 0))) / .1)).clip(0, 255)


T0 = 445
HMAX = 3800.0
SNEG_M = (1400.0, 1800.0)                     # prehod kopno → sneg po meritvah ARSO 23. 12. 2026 (kot /bozicek/)


def meja(atlas, w, h, ss=2):
    """Maska Slovenije iz topojson world-atlas (Natural Earth 1 : 10 mio)."""
    from PIL import Image, ImageDraw
    t = json.load(open(atlas))
    arcs = [np.cumsum(np.array(q), axis=0) * t["transform"]["scale"] + t["transform"]["translate"] for q in t["arcs"]]
    g = next(g for g in t["objects"]["countries"]["geometries"] if g["properties"]["name"] == "Slovenia")
    im = Image.new("L", (w * ss, h * ss), 0)
    for poly in ([g["arcs"]] if g["type"] == "Polygon" else g["arcs"]):
        pts = np.concatenate([arcs[i] if i >= 0 else arcs[~i][::-1] for i in poly[0]])
        ImageDraw.Draw(im).polygon([((x - OKVIR[0]) / (OKVIR[2] - OKVIR[0]) * w * ss, (OKVIR[3] - y) / (OKVIR[3] - OKVIR[1]) * h * ss) for x, y in pts], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), "float32") / 255


def satelit(a):
    """Sentinel-2 (letna mediana 2021) in razredi WorldCover na mreži W × H."""
    lon, lat = OKVIR[0] + (np.arange(W) + .5) * (OKVIR[2] - OKVIR[0]) / W, OKVIR[3] - (np.arange(H) + .5) * (OKVIR[3] - OKVIR[1]) / H
    m = np.zeros((3 * 1500, 6 * 1500, 4), "uint16")
    for j, n in enumerate((47, 46, 45)):
        for i in range(6):
            m[j * 1500:j * 1500 + 1500, i * 1500:i * 1500 + 1500] = np.load(os.path.join(a.sat, f"s{n}_{12 + i}.npy"))
    y, x = np.meshgrid((48 - lat) * 1500 - .5, (lon - 12) * 1500 - .5, indexing="ij")
    rgb = np.stack([nd.map_coordinates(m[..., c].astype("float32"), [y, x], order=1) for c in range(4)], -1) / 10000
    c = pozidano(a.sat)
    f = lambda k: nd.zoom(nd.uniform_filter((c == k).astype("float32"), 3), 1, order=0)[((48 - lat) * 3000).astype(int)][:, ((lon - 12) * 3000).astype(int)]   # noqa: E731
    return rgb, {k: f(v) for k, v in dict(gozd=10, trava=30, njiva=40, hise=50, voda=80).items()}


def slike(a):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    z, _, _, dla, dlo = mreza(a, W, H)
    z = z[:H, :W]
    dx, dy = dlo * math.cos(math.radians(46.1)) * 1000, dla * 1000
    gy, gx = np.gradient(z, dy, dx)
    rng = np.random.default_rng(1)
    noise = nd.gaussian_filter(rng.standard_normal(z.shape), 2.5)
    noise /= noise.std()
    # ── barva: satelitska slika, prebarvana v zimo ──
    s, k = satelit(a)
    rgb = np.clip(s[..., :3] / np.array([.155, .150, .140]), 0, 4) ** .92
    ndvi = (s[..., 3] - s[..., 0]) / (s[..., 3] + s[..., 0] + 1e-4)
    lum = rgb.mean(-1, keepdims=True)
    iglavci = np.clip((.085 - s[..., 1]) / .03, 0, 1) * np.clip((.30 - s[..., 3]) / .08, 0, 1)      # temni v zeleni in bližnji infrardeči
    g = k["gozd"][..., None]
    zima = lum * np.array([1.08, .93, .70])                                                          # suha trava in njive
    listav = lum * np.array([1.16, .95, .78]) * 1.12                                                 # gozd brez listja
    smreke = rgb * np.array([.66, .79, .70])
    ig = iglavci[..., None]
    zel = (np.clip(ndvi - .35, 0, .4) / .4)[..., None] * k["trava"][..., None]
    out = zima * (1 - zel * .55) + rgb * np.array([.80, .98, .62]) * zel * .32
    out = out * (1 - g) + (listav * (1 - ig) + smreke * ig) * g
    out *= 1 + .05 * noise[..., None] * g
    sn = np.clip((z + 60 * noise - SNEG_M[0]) / (SNEG_M[1] - SNEG_M[0]), 0, 1) * np.clip((1.25 - np.hypot(gx, gy)) / .5, .15, 1)
    sn = np.clip(sn * (1 - .55 * k["gozd"] * (z < 1750)), 0, 1)[..., None]
    out = out * .42 * (1 - sn) + np.array([.90, .93, .98]) * sn
    v = np.clip(k["voda"] * 1.6, 0, 1)[..., None]
    morje = (nd.gaussian_filter((z < .5).astype("float32"), 1) > .5)[..., None]
    out = out * (1 - v) + np.array([.10, .15, .19]) * v
    out = np.where(morje, np.array([.055, .10, .15]), out)
    out = np.sqrt(np.clip(out, 0, 1))
    barva = Image.fromarray((out * 255 + rng.random(z.shape)[..., None]).clip(0, 255).astype("uint8"))
    # ── relief: naklona, odprtost neba in čas prvega žarka v štirih četrtinah sive slike ──
    q = lambda b, w, h: np.asarray(Image.fromarray(b.astype("float32")).resize((w, h), Image.BOX))   # noqa: E731
    ao = np.zeros_like(z)
    for sg, wt in ((4, .30), (12, .36), (36, .34)):
        ao += wt * np.clip(.5 + (z - nd.gaussian_filter(z, sg)) / (sg * dx * .34), 0, 1)
    nag = lambda b: np.sign(b) * np.sqrt(np.abs(np.clip(b, -1.2, 1.2)) / 1.2) * .5 + .5              # noqa: E731 -- koren: ravnine dobijo več stopenj
    c = np.load(os.path.join(a.delo, "cas.npy"))
    # ── višine, megla v kotlinah, maska Slovenije ──
    VX, VY = 1024, 732
    h = nd.gaussian_filter(q(z, VX, VY), .5)
    lo = nd.gaussian_filter(nd.minimum_filter(h, 26), 10)
    n2 = sum(nd.gaussian_filter(rng.standard_normal((VY, VX)), g_) * g_ * w for g_, w in ((30, 1), (9, .6), (3, .3)))
    n2 /= n2.std()
    F = np.minimum(lo + 80 + 16 * n2, 545 + 14 * n2)
    lon = OKVIR[0] + (np.arange(VX) + .5) * (OKVIR[2] - OKVIR[0]) / VX
    megla = np.clip((F - h) / 70, 0, 1) * np.clip((lo - 115) / 40, 0, 1) * np.clip((lon - 13.95) / .25, 0, 1)
    slo = meja(a.atlas, VX, VY)
    # zunaj Slovenije (+10 km) je pokrajina samo ozadje: zglajena, da se datoteki ne napihneta
    zun = np.clip((nd.distance_transform_edt(slo < .5) * (OKVIR[2] - OKVIR[0]) / VX * 77 - 10) / 18, 0, 1)
    med = lambda b, sg: b + (nd.gaussian_filter(b, sg) - b) * np.asarray(Image.fromarray(zun.astype("float32")).resize(b.shape[::-1], Image.BILINEAR))   # noqa: E731
    barva = Image.fromarray(np.stack([med(np.asarray(barva, "float32")[..., i], 1.6) for i in range(3)], -1).clip(0, 255).astype("uint8"))
    vis = np.stack([np.sqrt(np.clip(h, 0, HMAX) / HMAX), nd.gaussian_filter(megla, .8), slo], -1)
    vis = Image.fromarray((vis * 255).round().astype("uint8"))
    vis.save(os.path.join(OUT, "visine.webp"), "WEBP", lossless=True, method=6)
    for pri, w1, w2 in (("", W, GX), ("-m", 1536, GX // 2)):
        barva.resize((w1, round(H * w1 / W)), Image.LANCZOS).save(os.path.join(OUT, f"barva{pri}.webp"), "WEBP", quality=68, method=6)
        h2 = round(GY * w2 / GX)
        ct = np.where(c > 9000, 2000., c)
        ct = np.asarray(Image.fromarray(koda(ct).astype("float32")).resize((w2, h2), Image.BILINEAR if pri else Image.NEAREST))
        qd = np.block([[med(nag(q(gx, w2, h2)) * 255, 1.8), med(nag(q(-gy, w2, h2)) * 255, 1.8)], [med(q(ao, w2, h2) * 255, 1.5), med(ct, 1.5)]])
        Image.fromarray(qd.round().clip(0, 255).astype("uint8")).save(os.path.join(OUT, f"relief{pri}.webp"), "WEBP", quality=62, method=6)
    # ── lučke: tam, kjer so v resnici pozidane površine ──
    p = pozidano(a.sat) == 50
    d = nd.gaussian_filter(p.astype("float32"), 8)
    yy, xx = np.nonzero(p)
    la, lo_ = 48 - (yy + .5) / 3000, 12 + (xx + .5) / 3000
    ok = (la > OKVIR[1] + .02) & (la < OKVIR[3] - .02) & (lo_ > OKVIR[0] + .02) & (lo_ < OKVIR[2] - .02)
    yy, xx, la, lo_ = yy[ok], xx[ok], la[ok], lo_[ok]
    cel = lambda n, m: (((OKVIR[3] - la) / (OKVIR[3] - OKVIR[1]) * n).astype(int), ((lo_ - OKVIR[0]) / (OKVIR[2] - OKVIR[0]) * m).astype(int))   # noqa: E731
    vS = slo[cel(VY, VX)] > .5
    w = d[yy, xx] ** .35 * np.where(vS, 1, .22)
    i = rng.choice(w.size, 22000, replace=False, p=w / w.sum())
    cc = koda(np.where(c > 9000, 2000., c))[cel(GY, GX)][i]
    b = np.zeros(i.size, dtype=[("x", "<u2"), ("y", "<u2"), ("t", "u1"), ("s", "u1")])
    b["x"], b["y"] = (lo_[i] - OKVIR[0]) / (OKVIR[2] - OKVIR[0]) * 65535, (OKVIR[3] - la[i]) / (OKVIR[3] - OKVIR[1]) * 65535
    b["t"], b["s"] = cc, np.clip(70 + 150 * d[yy, xx][i] * rng.random(i.size) ** .5, 0, 255) * np.where(vS[i], 1, .6)
    b[np.argsort(b["t"], kind="stable")].tofile(os.path.join(OUT, "luci.bin"))
    print("lučk", i.size, "v Sloveniji", int(vS[i].sum()))
    for n in sorted(os.listdir(OUT)):
        print(f"  {n:16} {os.path.getsize(os.path.join(OUT, n)) // 1024} kB")


def kraji(a):
    global DEM
    DEM = Dem(a.delo)
    q = tocke(a.sat)
    with Pool(4) as p:
        r = p.map(_kraj, q, chunksize=6)
    v = []
    for ime, (la, lo) in VRHOVI.items():
        gy, gx = np.mgrid[-20:21, -20:21] * .00027
        h = DEM(la + gy, lo + gx * 1.4)
        k = np.unravel_index(h.argmax(), h.shape)
        la, lo = la + gy[k], lo + gx[k] * 1.4
        v.append((ime, round(float(h.max())), prvi(la, lo, obzorje(DEM, la, lo)[1])[0], round(float(la), 4), round(float(lo), 4)))
    v.sort(key=lambda q: q[2])
    json.dump(r, open(os.path.join(a.delo, "kraji.json"), "w"), ensure_ascii=False)
    # kratki zapis za stran: ime, širina, dolžina, prebivalci, višina, polovica, 10. in 90. percentil (minute; null = do 14.40 ga ni), ravno obzorje, azimut sonca
    p = lambda q, x: q["deli"][min(len(q["deli"]) - 1, int(len(q["deli"]) * x))]                      # noqa: E731
    n = lambda t: None if t >= NIKOLI else round(t, 2)                                                 # noqa: E731
    r.sort(key=lambda q: (q["med"], q["ime"]))
    os.makedirs(OUT, exist_ok=True)
    json.dump({"dan": "2027-01-01", "polja": ["ime", "lat", "lon", "preb", "m", "polovica", "p10", "p90", "ravno", "az"],
               "kraji": [[q["ime"], round(q["lat"], 4), round(q["lon"], 4), q["preb"], q["m"], n(q["med"]), n(p(q, .1)), n(p(q, .9)), n(q["r"]), round(q["az"], 1)] for q in r],
               "vrhovi": [[i, m, n(t), la, lo] for i, m, t, la, lo in v]}, open(os.path.join(OUT, "kraji.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # obzorje v desetinkah stopinje po 1° od AZ[0], po plasteh blizu, srednje, daleč
    json.dump({"az0": float(AZ[0]), "plasti_m": PLASTI, "kraji": {q["ime"]: [[max(-9, round(x * 10)) for x in pl] for pl in q["hz"]] for q in r}},
              open(os.path.join(OUT, "obzorja.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("vrhovi", [(i, m, f"{int(t // 60)}.{t % 60:05.2f}") for i, m, t, _, _ in v])
    print(len(r), "krajev", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("korak", choices=["dem", "kraji", "cas", "slike"])
    ap.add_argument("--dem", required=True)
    ap.add_argument("--sat", required=True)
    ap.add_argument("--delo", required=True)
    ap.add_argument("--atlas")
    a = ap.parse_args()
    globals()[a.korak](a)
