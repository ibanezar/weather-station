#!/usr/bin/env python3
"""
Višine padavin v živo: worker (bralnik HDF5 + vrh odboja) proti tools/build_radar3d.py (h5py + numpy) na ISTIH datotekah.
Datoteki sta sintetični, v obliki, kot jo piše arhiv; s potmi do pravih posnetkov primerja te:
  python3 tools/test_radar_vrh.py [hrpun.h5 hrbil.h5 …]
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import h5py
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_radar3d as r3  # noqa: E402

TU = os.path.dirname(os.path.abspath(__file__))
napake = []


def ok(p, ime, vec=""):
    print(("ok     " if p else "NAPAKA ") + ime + (f"  ({vec})" if vec != "" else ""))
    if not p:
        napake.append(ime)


def node(*a):
    r = subprocess.run(["node", os.path.join(TU, "_radar_vrh_test.mjs"), *a], capture_output=True, text=True, timeout=120)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return json.loads(r.stdout)


def sinteticen(pot, la, lo, h, nakloni, nrays, nbins, rscale, seme, rho, velik):
    """PVOL z nekaj oblaki različnih višin, šumom, `undetect`/`nodata` in (po želji) RHOHV v 16 bitih."""
    rng = np.random.default_rng(seme)
    f8 = ">f8" if velik else "<f8"
    jedra = [(rng.uniform(0, 360), rng.uniform(20, 180), rng.uniform(3, 12), rng.uniform(25, 50)) for _ in range(9)]
    with h5py.File(pot, "w") as f:
        f.attrs["Conventions"] = np.bytes_("ODIM_H5/V2_3")
        w = f.create_group("where")
        for k, v in (("lat", la), ("lon", lo), ("height", h)):
            w.attrs.create(k, v, dtype=f8)
        az = (np.arange(nrays) + .5) * 360 / nrays
        rk = (np.arange(nbins) + .5) * rscale / 1000
        A, R = np.meshgrid(az, rk, indexing="ij")
        for n, el in enumerate(nakloni, 1):
            g = f.create_group(f"dataset{n}")
            wh = g.create_group("where")
            for k, v in (("elangle", el), ("rscale", rscale), ("rstart", .6 if rho else 0.)):
                wh.attrs.create(k, v, dtype=f8)
            for k, v in (("nbins", nbins), ("nrays", nrays), ("a1gate", 7)):
                wh.attrs.create(k, v, dtype=">i8" if velik else "<i8")
            H = h / 1000 + R * math.sin(math.radians(el)) + R ** 2 / (2 * r3.AE)
            z = np.full(A.shape, -25.0)
            for a0, r0, vrh, moc in jedra:
                da = (A - a0 + 180) % 360 - 180
                d2 = (R * np.radians(da)) ** 2 + (R - r0) ** 2
                z = np.maximum(z, moc * np.exp(-d2 / 500) - np.maximum(0, H - vrh) * 15)
            q = np.clip(np.round((z + rng.normal(0, 2, z.shape) + 32) * 2), 1, 254)
            q[z < -5] = 0
            q[rng.random(z.shape) < .002] = 255
            polja = [("TH", q, "u1", .5, -32., 255., 0.), ("DBZH", q, "u1", .5, -32., 255., 0.)]
            if rho:
                r16 = np.clip(np.round((np.where(rng.random(z.shape) < .1, .5, .97) + 1.5e-5) * 65535), 1, 65534)
                polja.append(("RHOHV", np.where(q == 0, 0, r16), "u2", 1 / 65535, -1 / 65535, 65535., 0.))
            for i, (ime, p, tip, gain, off, nod, und) in enumerate(polja, 1):
                d = g.create_group(f"data{i}")
                d.create_dataset("data", data=p.astype((">" if velik else "<") + tip), chunks=(nrays, nbins) if not velik else (100, 128), compression=6)
                wt = d.create_group("what")
                wt.attrs["quantity"] = np.bytes_(ime)
                for k, v in (("gain", gain), ("offset", off), ("nodata", nod), ("undetect", und)):
                    wt.attrs.create(k, v, dtype=f8)


def python_visina(poti):
    """Enako kot r3.visina(), le da so datoteke podane."""
    top, naj = np.full((r3.NY, r3.NX), np.nan), np.full((r3.NY, r3.NX), 1e9)
    for p in poti:
        s, t = r3.beri_pvol(p)
        b = ~np.isnan(t) & (s < naj)
        top, naj = np.where(b, t, top), np.where(b, s, naj)
    return r3.mediana(top)


with tempfile.TemporaryDirectory() as td:
    poti = sys.argv[1:]
    if not poti:
        poti = [os.path.join(td, x) for x in ("a.h5", "b.h5")]
        sinteticen(poti[0], 45.9078, 15.9684, 1030., [.5, 1.3, 3.2, 4.8, 6.0, 7.5, 11.5, 17.5, 25.0], 360, 623, 400., 1, True, False)
        sinteticen(poti[1], 46.6604, 17.0624, 311., [3.0, 0.01, .5, 1.09, 1.9, 4.7, 7.0, 10.0, 14.2, 20.0], 334, 1920, 125., 2, False, True)
    js = node("datoteke", *poti)
    py = python_visina(poti)
    pq = np.where(np.isnan(py), 0, np.clip(np.round(py / r3.Q_KM), 1, 80)).astype(int).ravel()
    jq = np.array(js["v"])
    ok(js["mreza"] == {"lon0": r3.LON0, "lon1": r3.LON1, "nx": r3.NX, "lat0": r3.LAT1, "lat1": r3.LAT0, "ny": r3.NY} and js["qv"] == r3.Q_KM, "ista mreža in korak")
    t = json.load(open(os.path.join(r3.OUT, "teren.json"), encoding="utf-8"))
    ok([t["nx"], t["ny"], t["lon"], t["lat"]] == [r3.NX, r3.NY, [r3.LON0, r3.LON1], [r3.LAT1, r3.LAT0]], "mreža terena je ista kot mreža višin")
    ok((pq > 0).sum() > 200, "primer ima dovolj točk z višino", int((pq > 0).sum()))
    ok(((pq > 0) != (jq > 0)).sum() == 0, "worker in Python vidita odboj na istih točkah", int(((pq > 0) != (jq > 0)).sum()))
    ok(np.abs(pq - jq).max() <= 1 and (pq != jq).mean() < .01, "višine se ujemajo (zaokrožitev ±1 korak)", f"razlik {(pq != jq).sum()}, največ {np.abs(pq - jq).max()}, {js['ms']} ms")

    if not sys.argv[1:]:
        c = node("cron", poti[0])
        ok(c["prazno"]["ok"] is False, "prazen arhiv = opravilo javi izpad", c["prazno"]["reason"])
        ok(c["prvi"][0] is True and len(c["prvi"][1]) == 3, "prvi tik izračuna največ tri termine")
        ok(len(c["drugi"][1]) == 4 and c["drugi"][1] == sorted(c["drugi"][1]), "drugi tik dopolni okno, urejeno po času")
        ok(all(x[2] == r3.NX * r3.NY for x in c["drugi"][1]), "okvir ima en bajt na točko")
        ok(c["brezNovega"] == 0, "brez novih posnetkov ni prenosov")
        ok(sum(x[1] == 2 for x in c["dopolnjen"]) == 3, "termin se izračuna znova, ko pride še en radar")
        ok(c["pokvarjen"][0]["ok"] is False and c["pokvarjen"][1] == 4, "pokvarjena datoteka: javljena, okvirji ostanejo", c["pokvarjen"][0]["reason"])
        ok(c["tocka"] == [200, "*", 4], "javna točka vrne okvirje")

print("\nVse v redu" if not napake else f"\n{len(napake)} napak")
sys.exit(1 if napake else 0)
