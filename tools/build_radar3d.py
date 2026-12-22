#!/usr/bin/env python3
"""
tools/build_radar3d.py — ROČNO: podatki za prototip »Radar v 3D« (lab/radar-3d/).

  teren    → lab/radar-3d/teren.json     Slovenija kot črte stalne zemljepisne širine (Copernicus GLO-90)
  posnetek → lab/radar-3d/posnetek.json  zaporedje radarskih slik: jakost iz kompozita OPERA (največja odbojnost
             v stolpcu), VRH ODBOJA iz prostorskih posnetkov hrvaških radarjev in madžarskega Pogányvára

Vrh odboja je najvišja točka, kjer radar še vidi padavine (≥ TOP_DBZ). NI vrh oblaka. Slovenskih radarjev v odprtem
arhivu ni, zato je nad nami ocena groba: snopi so narazen 1–3 km, najnižji je nad Rečico na ~2,4 km. Kjer kompozit
kaže padavine, snop pa ne vidi ničesar, je višina neznana (0), ne izmišljena.

Arhiv hrani samo zadnjih ~24 ur. Viri: EUMETNET OPERA / Open Radar Data; DEM © DLR e.V. 2010–2014 in © Airbus
Defence and Space GmbH 2014–2018.

Isti izračun višine v živo dela worker (_vrhRadar, _cronRadarVrh); usklajenost preverja tools/test_radar_vrh.py.

Usage:
  pip install numpy h5py tifffile imagecodecs
  python3 tools/build_radar3d.py teren --cache DIR
  python3 tools/build_radar3d.py posnetek --cache DIR --od 20261222T1000 --do 20261222T1100
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import urllib.parse
import urllib.request

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "lab", "radar-3d")
# Mreža prizora: vrstice od severa proti jugu, stolpci od zahoda proti vzhodu.
LON0, LON1, NX = 13.3, 16.7, 240
LAT0, LAT1, NY = 45.35, 46.95, 90
Q_M = 10                       # korak višine terena (m)
Q_KM = 0.25                    # korak vrha odboja (km)
ARHIV = "https://s3.r1.cloud.eumetsat.int/openradar-24h"
DEM = "https://copernicus-dem-90m.s3.amazonaws.com/{t}/{t}.tif"
RADARJI = {"HR": ["hrpun", "hrbil", "hrgol"], "HU": ["hupog"]}
MMH = [0.1, 0.2, 0.5, 1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120]      # lestvica COMP_MMH iz workerja
TOP_DBZ = 7.0                  # prag vrha odboja ≈ 0,1 mm/h, isti kot najnižja barva
MIN_RHO = 0.8                  # pod tem odboj ni padavina (teren, motnje)
AE = 8495.0                    # polmer Zemlje × 4/3 (km), običajen lom snopa
MAX_KM = 200                   # dlje je snop preširok

lons = LON0 + (LON1 - LON0) * np.arange(NX) / (NX - 1)
lats = LAT1 - (LAT1 - LAT0) * np.arange(NY) / (NY - 1)


def prenesi(url, pot):
    if not os.path.exists(pot):
        os.makedirs(os.path.dirname(pot), exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as r, open(pot + ".del", "wb") as f:
            f.write(r.read())
        os.replace(pot + ".del", pot)
    return pot


def zapisi(ime, d):
    os.makedirs(OUT, exist_ok=True)
    s = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
    with open(os.path.join(OUT, ime), "w", encoding="utf-8") as f:
        f.write(s + "\n")
    print(ime, len(s) // 1000, "kB")


# ── Teren ──────────────────────────────────────────────────
def teren(cache):
    import tifffile
    z = np.zeros((NY, NX))
    for la in (45, 46):
        for lo in (13, 14, 15, 16):
            t = f"Copernicus_DSM_COG_30_N{la}_00_E{lo:03d}_00_DEM"
            a = tifffile.imread(prenesi(DEM.format(t=t), os.path.join(cache, f"N{la}_E{lo:03d}.tif"))).astype("float32")
            n = a.shape[0]
            for i, y in enumerate(lats):
                if not la <= y < la + 1:
                    continue
                r = int((la + 1 - y) * n)
                for j, x in enumerate(lons):
                    if lo <= x < lo + 1:
                        c = int((x - lo) * n)
                        # 75. percentil okna ~1 km: ohrani grebene, a ne posameznih konic
                        z[i, j] = np.percentile(a[max(0, r - 6):r + 7, max(0, c - 6):c + 7], 75)
    q = np.maximum(0, np.round(z / Q_M)).astype(int)
    zapisi("teren.json", {"nx": NX, "ny": NY, "lon": [LON0, LON1], "lat": [LAT1, LAT0], "q": Q_M,
                          "z": [[int(r[0])] + [int(v) for v in np.diff(r)] for r in q]})


# ── Kompozit OPERA (LAEA, 1 km) ────────────────────────────
def laea(lat, lon):
    a, f = 6378137.0, 1 / 298.257223563
    e2 = f * (2 - f)
    e = math.sqrt(e2)

    def q(p):
        s = np.sin(p)
        return (1 - e2) * (s / (1 - e2 * s * s) - 1 / (2 * e) * np.log((1 - e * s) / (1 + e * s)))
    p0 = math.radians(55)
    qp = q(math.pi / 2)
    b0 = math.asin(q(p0) / qp)
    rq = a * math.sqrt(qp / 2)
    d = a * (math.cos(p0) / math.sqrt(1 - e2 * math.sin(p0) ** 2)) / (rq * math.cos(b0))
    b = np.arcsin(q(np.radians(lat)) / qp)
    dl = np.radians(lon - 10)
    k = rq * np.sqrt(2 / (1 + math.sin(b0) * np.sin(b) + math.cos(b0) * np.cos(b) * np.cos(dl)))
    x = k * d * np.cos(b) * np.sin(dl) + 1950000
    y = k / d * (math.cos(b0) * np.sin(b) - math.sin(b0) * np.cos(b) * np.cos(dl)) - 2100000
    return x / 1000, -y / 1000                       # stolpec, vrstica


LON, LAT = np.meshgrid(lons, lats)


def jakost(zig, cache):
    import tifffile
    k = f"{zig[:4]}/{zig[4:6]}/{zig[6:8]}/OPERA/COMP/OPERA@{zig}@0@DBZH.tiff"
    a = tifffile.imread(prenesi(f"{ARHIV}/{k}", os.path.join(cache, f"opera-{zig}.tiff")))[..., 0]
    c, r = laea(LAT, LON)
    v = np.nan_to_num(a[np.round(r).astype(int), np.round(c).astype(int)], nan=-99.0)
    mmh = np.where(v > -50, (10 ** (v / 10) / 200) ** (1 / 1.6), 0)     # Marshall-Palmer, kot _dbzMmh v workerju
    return np.searchsorted(MMH, mmh, side="right")                      # 0 = suho, 1..14 = stopnja


def brez_prog(j):
    """Ozka proga (1–2 celici), ki je za ≥ 5 stopenj močnejša od okolice vzhod–zahod, je motnja radarja, ne naliv:
    22. 12. 2026 je taka stala v smeri radarja Goli čez Snežnik (do 120 mm/h). Nadomesti jo mediana 9 celic."""
    p = np.pad(j, ((0, 0), (4, 4)), mode="edge")
    med = np.median(np.stack([p[:, k:k + j.shape[1]] for k in range(9)]), axis=0).astype(int)
    return np.where(j - med >= 5, med, j)


# ── Vrh odboja iz prostorskih posnetkov ────────────────────
def snop(s, el, h0):
    """Poševna razdalja in višina (km) snopa z naklonom `el` (rad) nad točko, ki je po tleh `s` km od radarja."""
    th = s / AE
    return (AE + h0) * np.sin(th) / np.cos(el + th), (AE + h0) * np.cos(el) / np.cos(el + th) - AE


def vrh_stolpca(dbz, h):
    """Najvišja višina, kjer odboj doseže TOP_DBZ. `dbz`, `h`: (snop, …), snopi od najnižjega; NaN = snop tja ne seže.
    Med zadnjim snopom z odbojem in prvim nad njim interpolira; brez odboja vrne NaN. Odboj nad suho vrzeljo ne
    šteje (motnja), zato gre štetje od prvega mokrega snopa navzgor samo do prve vrzeli."""
    top = np.full(dbz.shape[1:], np.nan)
    konec = np.zeros(dbz.shape[1:], bool)
    for i in range(dbz.shape[0]):
        da = (dbz[i] >= TOP_DBZ) & ~konec
        konec |= ~np.isnan(top) & ~da
        t = h[i].copy()
        if i + 1 < dbz.shape[0]:
            g = dbz[i + 1]
            med = da & (g < TOP_DBZ)
            w = np.where(med, (dbz[i] - TOP_DBZ) / np.where(med, dbz[i] - g, 1), 0)
            t = h[i] + np.where(med, w * (h[i + 1] - h[i]), 0)
        top = np.where(da, t, top)
    return top


def beri_pvol(pot):
    import h5py
    skeni = []
    with h5py.File(pot) as f:
        w = f["where"].attrs
        la, lo, h0 = float(w["lat"]), float(w["lon"]), float(w["height"]) / 1000
        dy = (LAT - la) * 111.32
        dx = (LON - lo) * 111.32 * np.cos(np.radians((LAT + la) / 2))
        s, az = np.hypot(dx, dy), np.degrees(np.arctan2(dx, dy)) % 360
        for k in f:
            if not k.startswith("dataset"):
                continue
            g, wh = f[k], f[k]["where"].attrs
            el, nb, rs, nr = (float(wh[x]) for x in ("elangle", "nbins", "rscale", "nrays"))
            r, h = snop(s, math.radians(el), h0)
            b = ((r * 1000 - float(wh.get("rstart", 0)) * 1000) / rs).astype(int)
            ray = (az / 360 * nr).astype(int) % int(nr)
            sega = (b >= 0) & (b < nb) & (s <= MAX_KM)
            b = np.clip(b, 0, int(nb) - 1)
            pol = {}
            for d in g:
                if d.startswith("data"):
                    m = g[d]["what"].attrs
                    a = g[d]["data"][()][ray, b].astype(float)
                    prazno = (a == float(m["undetect"])) | (a == float(m["nodata"]))
                    pol[bytes(m["quantity"]).decode()] = np.where(prazno, np.nan, a * float(m["gain"]) + float(m["offset"]))
            z = np.nan_to_num(pol["DBZH"], nan=-20.0)
            if "RHOHV" in pol:
                z = np.where(np.nan_to_num(pol["RHOHV"], nan=0) >= MIN_RHO, z, -20.0)
            skeni.append((el, np.where(sega, z, np.nan), h))
    skeni.sort(key=lambda t: t[0])
    return s, vrh_stolpca(np.array([t[1] for t in skeni]), np.array([t[2] for t in skeni]))


def seznam(prefix):
    u = f"{ARHIV}?list-type=2&max-keys=400&prefix={urllib.parse.quote(prefix, safe='')}"
    with urllib.request.urlopen(u, timeout=30) as r:
        t = r.read().decode()
    return [p.split("</Key>")[0] for p in t.split("<Key>")[1:]]


def mediana(top):
    """Mediana 3 × 3 pobriše posamezne konice; neznano ostane neznano."""
    p = np.pad(top, 1, constant_values=np.nan)
    okna = np.stack([p[1 + i:NY + 1 + i, 1 + j:NX + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.nanmedian(okna, axis=0)
    return np.where(np.isnan(top), np.nan, med)


def visina(zig, cache):
    """Za vsako točko vzame najbližji radar, ki tam vidi odboj (njegov snop je najožji)."""
    top, naj = np.full((NY, NX), np.nan), np.full((NY, NX), 1e9)
    for drz, imena in RADARJI.items():
        for ime in imena:
            kl = [k for k in seznam(f"{zig[:4]}/{zig[4:6]}/{zig[6:8]}/{drz}/{ime}/PVOL/{ime}@{zig}") if "DBZH" in k and k.count("_") >= 4]
            if not kl:
                print("  brez posnetka:", ime, zig)
                continue
            s, t = beri_pvol(prenesi(f"{ARHIV}/{urllib.parse.quote(kl[0])}", os.path.join(cache, f"{ime}-{zig}.h5")))
            bolje = ~np.isnan(t) & (s < naj)
            top, naj = np.where(bolje, t, top), np.where(bolje, s, naj)
    return mediana(top)


def okvir(zig, cache):
    j = brez_prog(jakost(zig, cache))
    t = visina(zig, cache)
    v = np.where((j > 0) & ~np.isnan(t), np.clip(np.round(t / Q_KM), 1, 80), 0).astype(int)
    mokro = j > 0
    print(zig, "mokrih %d, z višino %.0f %%, vrh: mediana %.1f, 95. %.1f, najvišji %.1f km" % (
        mokro.sum(), 100 * (v > 0).sum() / max(1, mokro.sum()), *(np.percentile(v[v > 0], p) * Q_KM for p in (50, 95, 100))))
    idx = np.flatnonzero(mokro)
    return {"t": f"{zig[:4]}-{zig[4:6]}-{zig[6:8]}T{zig[9:11]}:{zig[11:]}:00Z",
            "i": [int(x) for x in np.diff(idx, prepend=0)], "j": "".join("0123456789abcde"[x] for x in j.flat[idx]),
            "v": [int(x) for x in v.flat[idx]]}


def posnetek(cache, od, do):
    a, b = (dt.datetime.strptime(x, "%Y%m%dT%H%M") for x in (od, do))
    zigi = [(a + dt.timedelta(minutes=5 * k)).strftime("%Y%m%dT%H%M") for k in range(int((b - a).total_seconds() // 300) + 1)]
    with cf.ThreadPoolExecutor(6) as ex:
        ok = list(ex.map(lambda z: okvir(z, cache), zigi))
    zapisi("posnetek.json", {"nx": NX, "ny": NY, "qv": Q_KM, "mmh": MMH, "prag_dbz": TOP_DBZ, "okvirji": ok})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kaj", choices=["teren", "posnetek"])
    ap.add_argument("--cache", required=True)
    ap.add_argument("--od")
    ap.add_argument("--do")
    n = ap.parse_args()
    teren(n.cache) if n.kaj == "teren" else posnetek(n.cache, n.od, n.do)
