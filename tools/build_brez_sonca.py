#!/usr/bin/env python3
"""
tools/build_brez_sonca.py -- ENKRATEN (ročen) izračun za /brez-sonca/: katere hiše v Sloveniji so pozimi brez neposrednega sonca.

Koraki (vse je geometrija ob jasnem nebu, ne napoved in ne meritev):
  hise   <delo>/hise.npz             za vsako hišno številko: dnevi brez sonca pred obratom in po njem ter minute sonca 21. decembra
  karta  <delo>/karta.npz            enako (samo dnevi) za vsako točko pokrajine, po ploščicah makete
  naselja brez-sonca/naselja.json in kraji-brez-sonca.csv (vsote po naseljih)
  izvoz  brez-sonca/p/<i>_<j>.bin    ploščice makete (relief, dan vrnitve sonca, gozd, barva, hiše)

Vhodi: <delo>/dem.npy iz tools/build_prvo_sonce.py (Copernicus GLO-30 brez stavb; gozd je vključen) in NASLOVI_HS.csv
(Register prostorskih enot, GURS, CC BY 4.0; https://github.com/stefanb/gurs-rpe). Posameznih naslovov ne objavljamo, samo vsote po naseljih.

Metoda: obzorje po azimutih 90–270° do 60 km, z ukrivljenostjo Zemlje in lomom (0,13); prvih 150 m je preskočenih (sosednje hiše, drevesa).
Sonce je vidno, ko je zgornji rob diska nad obzorjem. Dan brez sonca = noben azimut ne seže nad obzorje.

    pip install --only-binary :all: numba numpy
    python3 tools/build_brez_sonca.py hise|karta --delo DIR --naslovi NASLOVI_HS.csv
"""
import argparse
import csv
import datetime
import math
import os
import sys
import time

import numpy as np
from numba import njit, prange

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PX, R, K = 3600, 6371000.0, .13
AZ = np.arange(90, 271, 1.)
OBRAT = datetime.date(2026, 12, 21)
DNI = 92                                       # pred obratom in po njem
SIR = np.arange(45.4, 46.95, .1)


def lom(e):
    e = np.maximum(e, -1.2)
    return 1.02 / np.tan(np.radians(e + 10.3 / (e + 5.11))) / 60


def poti():
    """[širina, dan −92..92, azimut] → navidezna višina zgornjega roba sonca; za 21. 12. še minute na stopinjo azimuta."""
    P = np.full((SIR.size, 2 * DNI + 1, AZ.size), -9., "float32")
    M = np.zeros((SIR.size, AZ.size), "float32")
    for i, la in enumerate(SIR):
        for k in range(-DNI, DNI + 1):
            d = OBRAT + datetime.timedelta(k)
            t0 = datetime.datetime(d.year, d.month, d.day, 4, tzinfo=datetime.timezone.utc).timestamp()
            t = t0 + np.arange(0, 14 * 3600, 60)
            e, a = sh.sun_position(la, 14.8, t)
            e, a = np.asarray(e), np.asarray(a)
            P[i, k + DNI] = np.interp(AZ, a, e + lom(e) + .267, left=-9, right=-9)
            if k == 0:
                M[i] = np.interp(AZ + .5, a, t / 60) - np.interp(AZ - .5, a, t / 60)
    return P, M


def razdalje(do=60000., mn=28., rast=.012):
    r, s = [], 150.
    while s < do:
        r.append(s)
        s += max(mn, rast * s)
    return np.array(r)


@njit(parallel=True, fastmath=True, cache=False)
def racun(z, lat, lon, vis, SA, CA, RAZ, PAD, P, M, off, DNI):
    n, nd = lat.size, P.shape[1]
    out = np.zeros((n, off.size, 2), np.int16)
    mi = np.zeros((n, off.size), np.float32)
    ny, nx = z.shape
    for i in prange(n):
        hz = np.empty(SA.size, np.float32)
        y0, x0 = (47 - lat[i]) * 3600 - .5, (lon[i] - 13) * 3600 - .5
        a, b = int(y0), int(x0)
        fy, fx = y0 - a, x0 - b
        g = ((z[a, b] * (1 - fx) + z[a, b + 1] * fx) * (1 - fy) + (z[a + 1, b] * (1 - fx) + z[a + 1, b + 1] * fx) * fy) * .25 + vis
        kx = 3600 / 111195. / math.cos(math.radians(lat[i]))
        ky = 3600 / 111195.
        for k in range(SA.size):
            best = -.2
            dx, dy = SA[k] * kx, -CA[k] * ky
            for j in range(RAZ.size):
                r = RAZ[j]
                # majhen popravek: pot velikega kroga (ukrivljenost vzporednika) je do 60 km zanemarljiva v širini kx
                y, x = y0 + dy * r, x0 + dx * r
                a, b = int(y), int(x)
                if a < 0 or b < 0 or a >= ny - 1 or b >= nx - 1 or x < 0 or y < 0:
                    break
                fy, fx = y - a, x - b
                h = ((z[a, b] * (1 - fx) + z[a, b + 1] * fx) * (1 - fy) + (z[a + 1, b] * (1 - fx) + z[a + 1, b + 1] * fx) * fy) * .25
                q = (h - g - PAD[j]) / r
                if q > best:
                    best = q
            hz[k] = math.degrees(math.atan(best))
        la = min(max(int(round((lat[i] - 45.4) * 10)), 0), P.shape[0] - 1)
        for o in range(off.size):
            for s in range(2):
                c = 0
                for d in range(0, DNI + 1):
                    vid = False
                    p = P[la, DNI + (d if s else -d)]
                    for k in range(SA.size):
                        if p[k] > hz[k] + off[o]:
                            vid = True
                            break
                    if vid:
                        break
                    c += 1
                out[i, o, s] = c
            m = 0.
            for k in range(SA.size):
                if P[la, DNI, k] > hz[k] + off[o]:
                    m += M[la, k]
            mi[i, o] = m
    return out, mi


def zazeni(delo, lat, lon, off, vis=1.5, az=slice(None), kos=60000, r=razdalje()):
    z = np.load(os.path.join(delo, "dem.npy"))
    P, M = poti()
    P, M, A = P[:, :, az].copy(), M[:, az].copy(), np.radians(AZ[az])
    O, I, t0 = [], [], time.time()
    for i in range(0, lat.size, kos):
        o, m = racun(z, lat[i:i + kos], lon[i:i + kos], vis, np.sin(A), np.cos(A), r, r ** 2 / (2 * R) * (1 - K), P, M, np.array(off, "float64"), DNI)
        O.append(o)
        I.append(m)
        print(f"{min(i + kos, lat.size)}/{lat.size} {time.time() - t0:.0f} s", flush=True)
    return np.concatenate(O), np.concatenate(I)


def hise(a):
    lat, lon, nas = [], [], []
    with open(a.naslovi, encoding="utf-8-sig") as f:
        for q in csv.DictReader(f):
            if q["X"]:
                lon.append(float(q["X"]))
                lat.append(float(q["Y"]))
                nas.append(int(q["EID_NASELJE"]))
    lat, lon, nas = np.array(lat), np.array(lon), np.array(nas)
    if a.del_:
        lat, lon, nas = lat[::a.del_], lon[::a.del_], nas[::a.del_]
    o, m = zazeni(a.delo, lat, lon, (0., -1., 1.))
    np.savez(os.path.join(a.delo, "hise.npz"), lat=lat, lon=lon, nas=nas, dni=o, min=m)


# ploščice za 3D maketo: 0,1° × 0,07° (~7,7 × 7,8 km), 170 × 174 točk (~45 m)
TLO, TLA, NX, NY = .1, .07, 170, 174


def ploscice(lat, lon):
    """Ploščice z vsaj enim naslovom in njihove sosede (rob makete)."""
    i, j = np.floor(lon / TLO + 1e-9).astype(int), np.floor(lat / TLA + 1e-9).astype(int)
    s = {(a + u, b + v) for a, b in set(zip(i.tolist(), j.tolist())) for u in (-1, 0, 1) for v in (-1, 0, 1)}
    return sorted(t for t in s if t[0] * TLO >= 13.001 and (t[1] + 1) * TLA < 46.999)


def karta(a):
    h = np.load(os.path.join(a.delo, "hise.npz"))
    T = ploscice(h["lat"], h["lon"])
    if a.okoli:                                                            # preizkus: samo 3 × 3 ploščice okoli točke
        la, lo = map(float, a.okoli.split(","))
        T = [t for t in T if abs(t[0] - lo // TLO) <= 1 and abs(t[1] - la // TLA) <= 1]
    print(len(T), "ploščic", flush=True)
    x, y = (np.arange(NX) + .5) / NX * TLO, (np.arange(NY) + .5) / NY * TLA
    lon = np.concatenate([np.tile(i * TLO + x, NY) for i, j in T])
    lat = np.concatenate([np.repeat((j + 1) * TLA - y, NX) for i, j in T])          # vrstica 0 je severna
    o, _ = zazeni(a.delo, lat, lon, (0.,), az=slice(None, None, 2), kos=400000, r=razdalje(mn=42., rast=.02))
    np.savez_compressed(os.path.join(a.delo, "karta-okoli.npz" if a.okoli else "karta.npz"), T=np.array(T), b=o[:, 0, 1].astype("uint8").reshape(len(T), NY, NX), a=o[:, 0, 0].astype("uint8").reshape(len(T), NY, NX))


def izvoz(a):
    """brez-sonca/p/<i>_<j>.bin: [dolžina reliefa, dolžina barve, število hiš] (u32), relief.webp (brez izgub: R,G = višina v m, B = dan vrnitve + 128 za gozd),
    barva.webp in hiše po 4 bajte (x, y po 12 bitov znotraj ploščice, dan vrnitve; 0 = nikoli brez sonca)."""
    import io

    from PIL import Image
    from scipy import ndimage as nd
    import build_prvo_sonce as bp
    k = np.load(os.path.join(a.delo, "karta-okoli.npz" if a.okoli else "karta.npz"))
    h = np.load(os.path.join(a.delo, "hise.npz"))
    z = np.load(os.path.join(a.delo, "dem.npy"), mmap_mode="r")
    wc = bp.pozidano(a.sat)                                               # 1/3000°, od 48° S in 12° V
    sat = {}
    hi, hj = np.floor(h["lon"] / TLO + 1e-9).astype(int), np.floor(h["lat"] / TLA + 1e-9).astype(int)
    out = os.path.join(ROOT, "brez-sonca", "p")
    os.makedirs(out, exist_ok=True)
    vsota = np.zeros(4, int)
    BX, BY = 256, 261
    for n, (i, j) in enumerate(k["T"].tolist()):
        if n % a.kosov != a.kos:                                          # vzporedno: --kosov 4 --kos 0…3
            continue
        rng = np.random.default_rng(n)
        lo0, la1 = i * TLO, (j + 1) * TLA
        lon, lat = lo0 + (np.arange(NX) + .5) / NX * TLO, la1 - (np.arange(NY) + .5) / NY * TLA
        y0, y1, x0, x1 = int((47 - la1) * PX) - 12, int((47 - la1 + TLA) * PX) + 12, int((lo0 - 13) * PX) - 12, int((lo0 + TLO - 13) * PX) + 12
        y0, x0 = max(y0, 0), max(x0, 0)
        c = nd.gaussian_filter(np.asarray(z[y0:y1, x0:x1], "float32") / 4, .8)
        yy, xx = np.meshgrid((47 - lat) * PX - .5 - y0, (lon - 13) * PX - .5 - x0, indexing="ij")
        v = np.clip(np.round(nd.map_coordinates(c, [yy, xx], order=1, mode="nearest")), 0, 4000).astype("uint16")
        wy, wx = int((48 - la1) * 3000), int((lo0 - 12) * 3000)
        w = wc[wy:wy + 210, wx:wx + 300]
        gozd = np.asarray(Image.fromarray((w == 10).astype("float32")).resize((NX, NY), Image.BOX)) > .5
        gozd = nd.binary_closing(nd.binary_opening(gozd))
        rel = np.stack([v >> 8, v & 255, np.minimum(k["b"][n], 93) + 128 * gozd], -1).astype("uint8")
        # barva: tla makete po rabi tal, svetlost iz satelitske slike
        key = (int(math.floor(la1 - 1e-6)), int(math.floor(lo0 + 1e-6)))
        if key not in sat:
            sat[key] = np.load(os.path.join(a.sat, f"s{key[0]}_{key[1]}.npy")).astype("float32") / 10000
        S = sat[key]
        bl, bL = la1 - (np.arange(BY) + .5) / BY * TLA, lo0 + (np.arange(BX) + .5) / BX * TLO
        sy, sx = np.meshgrid(np.clip((key[0] + 1 - bl) * 1500 - .5, 0, 1499), np.clip((bL - key[1]) * 1500 - .5, 0, 1499), indexing="ij")
        rgb = np.stack([nd.map_coordinates(S[..., q], [sy, sx], order=1) for q in range(4)], -1)
        lum = np.clip(rgb[..., :3].mean(-1) / .075, .45, 1.9) ** .55
        f = lambda c_: np.asarray(Image.fromarray(nd.uniform_filter(np.isin(w, c_).astype("float32"), 2)).resize((BX, BY), Image.BILINEAR))[..., None]   # noqa: E731
        ndvi = np.clip(((rgb[..., 3] - rgb[..., 0]) / (rgb[..., 3] + rgb[..., 0] + 1e-4) - .45) / .35, 0, 1)[..., None]
        trava = np.array([.63, .57, .37]) * (1 - ndvi) + np.array([.47, .57, .29]) * ndvi
        t = trava * 1
        for raz, b in (((40,), (.60, .50, .36)), ((10, 20), (.30, .31, .20)), ((50,), (.66, .62, .57)), ((60, 100), (.66, .65, .63))):
            u = np.clip(f(raz), 0, 1)
            t = t * (1 - u) + np.array(b) * u
        t = t * lum[..., None]
        vb = np.asarray(Image.fromarray(v.astype("float32")).resize((BX, BY), Image.BICUBIC))
        gy, gx = np.gradient(vb, 30.)
        sn = (np.clip((vb + 60 * nd.gaussian_filter(rng.standard_normal(vb.shape), 3) * 6 - 1250) / 500, 0, 1) * np.clip((1.5 - np.hypot(gx, gy)) / .6, .2, 1))[..., None]
        t = t * (1 - sn) + np.array([.93, .95, .98]) * sn
        u = np.clip(f((80,)) * 1.5, 0, 1)
        t = t * (1 - u) + np.array([.16, .33, .36]) * u
        bar = Image.fromarray((np.clip(t, 0, 1) * 255).astype("uint8"))
        B1, B2 = io.BytesIO(), io.BytesIO()
        Image.fromarray(rel).save(B1, "WEBP", lossless=True, method=6, quality=80)
        bar.save(B2, "WEBP", quality=72, method=6)
        q = np.flatnonzero((hi == i) & (hj == j))
        hx, hy = np.clip((h["lon"][q] - lo0) / TLO * 4096, 0, 4095).astype("uint32"), np.clip((la1 - h["lat"][q]) / TLA * 4096, 0, 4095).astype("uint32")
        hs = np.unique(hx | hy << 12 | np.minimum(h["dni"][q, 0, 1], 93).astype("uint32") << 24)
        B1, B2 = B1.getvalue(), B2.getvalue()
        B1, B2 = B1 + bytes(-len(B1) % 4), B2 + bytes(-len(B2) % 4)
        with open(os.path.join(out, f"{i}_{j}.bin"), "wb") as f_:
            f_.write(np.array([len(B1), len(B2), hs.size], "<u4").tobytes() + B1 + B2 + hs.astype("<u4").tobytes())
        vsota += [len(B1), len(B2), hs.size * 4, 1]
    print("ploščic", vsota[3], "relief/barva/hiše kB", vsota[:3] // 1024)


def naselja(a):
    """brez-sonca/naselja.json: vsa naselja z naslovi; brez-sonca/kraji-brez-sonca.csv: naselja z vsaj eno hišo brez sonca. Samo vsote po naseljih."""
    import json
    beri = lambda f: list(csv.DictReader(open(os.path.join(a.gurs, f + ".csv"), encoding="utf-8-sig")))   # noqa: E731
    h = np.load(os.path.join(a.delo, "hise.npz"))
    obc = {r["EID_OBCINA"]: r["NAZIV"].split("/")[0].strip() for r in beri("OBCINE")}
    vrsta = np.argsort(h["nas"], kind="stable")
    ids, od = np.unique(h["nas"][vrsta], return_index=True)
    deli = dict(zip(ids.tolist(), np.split(vrsta, od[1:])))
    ob, out, tab = sorted(set(obc.values())), [], []
    da = lambda b, n: (OBRAT + datetime.timedelta(math.floor(n + .5) if b else 1 - math.floor(n + .5))).isoformat()              # noqa: E731
    for r in beri("NASELJA"):
        q = deli.get(int(r["EID_NASELJE"]))
        if q is None:
            continue
        d, m = h["dni"][q], h["min"][q, 0]
        la, lo = h["lat"][q], h["lon"][q]
        vz = np.arange(q.size)[::max(1, q.size // 500)]                                                    # najgostejši del naselja, iz vzorca
        k = np.hypot((la[vz][:, None] - la[vz]) * 111.2, (lo[vz][:, None] - lo[vz]) * 77)
        c = int(vz[(k < .35).sum(1).argmax()])
        b, z = d[:, 0, 1], d[:, 0, 0]
        s = b > 0
        o = ob.index(obc[r["EID_OBCINA"]])
        v = [r["NAZIV"].split("/")[0].strip(), o, round(float(la[c]), 4), round(float(lo[c]), 4), int(q.size), int(np.median(m)), int(m.min()), int(m.max())]
        if s.any() or (d[:, 1:, 1] > 0).any():
            dni = np.sort((z + b - 1)[s])
            ks = np.flatnonzero(s)
            if s.any():
                # pogled makete: najgostejši del med hišami brez sonca
                k = np.hypot((la[ks][:, None] - la[ks]) * 111.2, (lo[ks][:, None] - lo[ks]) * 77)
                c = int(ks[(k < .4).sum(1).argmax()])
            raz = sorted([int((d[:, 1, 1] > 0).sum()), int((d[:, 2, 1] > 0).sum())])
            v += [int(s.sum()), raz[0], raz[1], int(np.median(dni)) if s.any() else 0, int(dni.max()) if s.any() else 0,
                  "".join(chr(35 + x) for x in np.sort(b[s]).clip(0, 90)), "".join(chr(35 + x) for x in np.sort(z[s]).clip(0, 90)),
                  round(float(la[c]), 4), round(float(lo[c]), 4)]
            if s.any():
                tab.append([v[0], obc[r["EID_OBCINA"]], v[4], v[8], v[9], v[10], v[11], v[12], da(0, np.median(z[s])), da(1, np.median(b[s])), da(1, b[s].max()), v[5]])
        out.append(v)
    s = h["dni"][:, 0, 1] > 0
    kriv = lambda x: np.bincount(x, minlength=95)[:95].tolist()                                           # noqa: E731
    P = {"obcine": ob, "n": out, "his": int(s.size), "brez": int(s.sum()), "razpon": sorted(int((h["dni"][:, k, 1] > 0).sum()) for k in (1, 2)),
         "vrnitev": kriv(h["dni"][s, 0, 1]), "slovo": kriv(h["dni"][s, 0, 0])}
    os.makedirs(os.path.join(ROOT, "brez-sonca"), exist_ok=True)
    json.dump(P, open(os.path.join(ROOT, "brez-sonca", "naselja.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tab.sort(key=lambda t: (-t[3], -t[6]))
    with open(os.path.join(ROOT, "brez-sonca", "kraji-brez-sonca.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["naselje", "obcina", "hisnih_stevilk", "brez_sonca_21_12", "brez_sonca_najmanj", "brez_sonca_najvec", "dni_brez_sonca_mediana", "dni_brez_sonca_najvec",
                    "sonce_izgine_mediana", "sonce_se_vrne_mediana", "sonce_se_vrne_zadnji_hisi", "minut_sonca_21_12_mediana_vseh"])
        w.writerows(tab)
    print(len(out), "naselij,", len(tab), "s hišo brez sonca, vsota", sum(t[3] for t in tab), "/", P["brez"], os.path.getsize(os.path.join(ROOT, "brez-sonca", "naselja.json")) // 1024, "kB")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("korak", choices=["hise", "karta", "izvoz", "naselja"])
    p.add_argument("--delo", required=True)
    p.add_argument("--naslovi")
    p.add_argument("--sat")
    p.add_argument("--gurs")
    p.add_argument("--kosov", type=int, default=1)
    p.add_argument("--kos", type=int, default=0)
    p.add_argument("--del", dest="del_", type=int, default=0, help="samo vsaka N-ta hiša (hiter preizkus)")
    p.add_argument("--okoli", help="lat,lon: samo okolica (preizkus)")
    a = p.parse_args()
    {"hise": hise, "karta": karta, "izvoz": izvoz, "naselja": naselja}[a.korak](a)
