#!/usr/bin/env python3
"""Urni ERA5/ERA5-Land za Slovenijo od 1950 iz odprtega arhiva Open-Meteo na AWS (CC BY 4.0, github.com/open-meteo/open-data).

  python3 tools/era5_arhiv.py <mapa> [--od 1950] [--do 2026]

Enkraten, ročen prenos za strani, ki rabijo dolgo zgodovino (rojstni dan, Vincenc ...). Iz vsake svetovne datoteke prebere samo izsek nad Slovenijo
in ga shrani v <mapa>/<spremenljivka>-<leto>.npy (vrstice j->s, stolpci z->v, ure UTC; float32). Že prenesenega ne prenaša znova; zadnje leto vedno.
Potrebuje: pip install omfiles s3fs numpy
"""
import argparse, calendar, concurrent.futures as cf, datetime as dt, os
import numpy as np

VEDRO = "openmeteo/data/"
KOS = 504  # ur v tekočih datotekah chunk_<n>.om
# ime: (pot, korak mreže, prva vrstica, vrstic, prvi stolpec, stolpcev)
OKNO = {"era5": (.25, 45.25, 8, 13.25, 15), "land": (.1, 45.3, 17, 13.2, 36)}
SPR = {"t": ("copernicus_era5_land/temperature_2m", "land"), "sd": ("copernicus_era5_land/snow_depth", "land"),
       "rr": ("copernicus_era5/precipitation", "era5"), "sn": ("copernicus_era5/snowfall_water_equivalent", "era5"),
       "dr": ("copernicus_era5/direct_radiation", "era5"), "cc": ("copernicus_era5/cloud_cover", "era5"),
       "wg": ("copernicus_era5/wind_gusts_10m", "era5"), "t0": ("copernicus_era5/temperature_2m", "era5")}


def okno(v):
    g, la, ny, lo, nx = OKNO[SPR[v][1]]
    i, j = round((la + 90) / g), round((lo + 180) / g)
    return slice(i, i + ny), slice(j, j + nx)


def fs():
    import s3fs
    return s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-west-2"})


def beri(F, kljuc, v):
    from omfiles import OmFileReader
    y, x = okno(v)

    def vrstica(i):  # datoteke so razrezane po vrsticah, zato se berejo neodvisno
        r = OmFileReader.from_fsspec(F, VEDRO + kljuc)
        return np.asarray(r[i:i + 1, x, 0:r.shape[2]], dtype="float32")
    with cf.ThreadPoolExecutor(9) as E:
        return np.concatenate(list(E.map(vrstica, range(y.start, y.stop))))


def leto(v, y, mapa, imena):
    cilj = os.path.join(mapa, f"{v}-{y}.npy")
    ur = 8784 if calendar.isleap(y) else 8760
    zdaj = dt.datetime.now(dt.timezone.utc).year
    if os.path.exists(cilj) and y < zdaj:
        return f"{v} {y} že"
    F, pot = fs(), SPR[v][0]
    if f"year_{y}.om" in imena[v]:
        a = beri(F, f"{pot}/year_{y}.om", v)
    else:
        t0 = int(dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 3600
        g = OKNO[SPR[v][1]]
        a = np.full((g[2], g[4], ur), np.nan, "float32")
        for n in range(t0 // KOS, (t0 + ur - 1) // KOS + 1):
            if f"chunk_{n}.om" not in imena[v]:
                continue
            z = n * KOS - t0
            d = beri(F, f"{pot}/chunk_{n}.om", v)
            od, do = max(0, z), min(ur, z + d.shape[2])
            a[:, :, od:do] = d[:, :, od - z:do - z]
    assert a.shape[2] == ur, (v, y, a.shape)
    np.save(cilj + ".tmp.npy", a); os.replace(cilj + ".tmp.npy", cilj)
    return f"{v} {y} manjka {np.isnan(a).mean():.2f}"


def main():
    p = argparse.ArgumentParser(); p.add_argument("mapa"); p.add_argument("--od", type=int, default=1950)
    p.add_argument("--do", type=int, default=dt.date.today().year); p.add_argument("--spr", default=",".join(SPR))
    o = p.parse_args(); os.makedirs(o.mapa, exist_ok=True)
    S = o.spr.split(","); F = fs()
    imena = {v: {k.split("/")[-1] for k in F.ls(VEDRO + SPR[v][0])} for v in S}
    slabo = 0
    with cf.ThreadPoolExecutor(8) as E:
        posli = {E.submit(leto, v, y, o.mapa, imena): (v, y) for y in range(o.od, o.do + 1) for v in S}
        for f in cf.as_completed(posli):
            try:
                print(f.result(), flush=True)
            except Exception as e:  # noqa: BLE001
                slabo += 1; print("NAPAKA", posli[f], type(e).__name__, str(e)[:160], flush=True)
    raise SystemExit(1 if slabo else 0)


if __name__ == "__main__":
    main()
