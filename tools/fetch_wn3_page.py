#!/usr/bin/env python3
"""
tools/fetch_wn3_page.py — podatki za stran /weathernext/ (8. 12. 2026)

Iz Googlove statistične zbirke WeatherNext 3 (Cloud Storage Zarr, `gs://weathernext3_statistics_spatial/…`, glej
tools/log_wn3.py) prebere ZADNJI POPOLN tek z obzorjem 15 dni (00, 06, 12 ali 18 UTC) in zapiše `data/wn3-page.json`:

- celica Rečice, urno do +360 h: temperatura 2 m in rosišče na mreži 0,05° (»station head«, celica `CELL_0P05` iz
  log_wn3.py, NE najbližje vozlišče: to je na pobočju), z ansamblskimi kvantili p10/p25/p75/p90; padavine 0,1° (povprečje,
  p50, p75, p90);
- celica Rečice, vsake 3 ure: veter 10 m (hitrost, povprečje in p90, smer iz povprečnih komponent), oblačnost (skupna, nizka,
  srednja, visoka), tlak na morski gladini (povprečje, p10, p90), sončno obsevanje;
- zemljevid Slovenije za jutrišnji lokalni dan: najnižja in najvišja temperatura (0,05°, iz urnih povprečij ansambla) in
  vsota padavin (0,1°, vsota urnih povprečij).

Vse so ansamblske statistike 64 članov, ki jih objavi Google; skripta jih ne preračunava (razen enot in dnevnih vsot na
zemljevidu). Kvantilov dnevnega ekstrema iz urnih kvantilov ni mogoče dobiti; zato jih stran ne trdi.
Overjanje in dostop: isto kot log_wn3.py (servisni račun, GOOGLE_APPLICATION_CREDENTIALS). Brez dostopa ostane stara
datoteka in skripta konča z 1.

Usage:
  python3 tools/fetch_wn3_page.py [--out data/wn3-page.json] [--hours 360]
"""
import argparse
import datetime
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import log_wn3 as W  # noqa: E402

OUT_PATH = os.path.join(W.ROOT, "data", "wn3-page.json")
RUN_HOURS = (18, 12, 6, 0)          # teki s 15-dnevnim obzorjem (vmesni imajo samo 48 h)
MAX_LEAD = 360
STEP3 = 3

# Slovenija z robom (zemljevid; pokrije okvir reliefa zima/snezna-karta/relief.webp): lat 45,35–46,95, lon 13,25–16,75
MAP_BBOX = (45.35, 46.95, 13.25, 16.75)

HOURLY_05 = {"t": "station_head_temperature_2m_mean", "t10": "station_head_temperature_2m_p10",
             "t25": "station_head_temperature_2m_p25", "t75": "station_head_temperature_2m_p75",
             "t90": "station_head_temperature_2m_p90", "td": "station_head_dewpoint_temperature_2m_mean"}
HOURLY_01 = {"pr": "total_precipitation_1hr_mean", "pr50": "total_precipitation_1hr_p50",
             "pr75": "total_precipitation_1hr_p75", "pr90": "total_precipitation_1hr_p90"}
STEP3_01 = {"ws": "wind_speed_10m_mean", "ws90": "wind_speed_10m_p90",
            "u": "u_component_of_wind_10m_mean", "v": "v_component_of_wind_10m_mean",
            "tcc": "total_cloud_cover_mean", "lcc": "low_cloud_cover_mean",
            "mcc": "medium_cloud_cover_mean", "hcc": "high_cloud_cover_mean",
            "msl": "mean_sea_level_pressure_mean", "msl10": "mean_sea_level_pressure_p10",
            "msl90": "mean_sea_level_pressure_p90",
            "ssr": "surface_solar_radiation_downwards_1hr_mean"}

TEMP_KEYS = set(HOURLY_05)


# ── čista logika (preizkušena v tools/test_weathernext_page.py) ─────────────────────────────────────────────

def convert(key, v):
    """Enote zbirke → enote strani. Temperatura K → °C, padavine m → mm, tlak Pa → hPa, obsevanje J/m² v uri → W/m²,
    oblačnost delež → %, veter ostane m/s (stran ga pretvori). NaN → None."""
    if v is None:
        return None
    v = float(v)
    if not math.isfinite(v):
        return None
    if key in TEMP_KEYS:
        return round(v - 273.15, 2)
    if key.startswith("pr"):
        return round(max(v, 0.0) * 1000.0, 2)
    if key.startswith("msl"):
        return round(v / 100.0, 1)
    if key == "ssr":
        return round(max(v, 0.0) / 3600.0, 0)
    if key in ("tcc", "lcc", "mcc", "hcc"):
        return round(min(max(v, 0.0), 1.0) * 100.0, 0)
    return round(v, 2)


def rank_runs(names, today, hours=RUN_HOURS):
    """Mape tekov z danimi urami, najnovejše prve (datum, ura, idx). Vrne [(ime, datum, ura, idx)]."""
    found = []
    for n in names:
        p = W.parse_init(n)
        if not p or p[1] not in hours or p[0] > today:
            continue
        found.append(((p[0], p[1], p[2]), n, p))
    found.sort(key=lambda x: x[0], reverse=True)
    return [(n, p[0], p[1], p[2]) for _, n, p in found]


def candidates(today, hours=RUN_HOURS, days_back=2):
    out = []
    for back in range(days_back + 1):
        d = today - datetime.timedelta(days=back)
        for h in hours:
            for i in (1, 2, 3):
                out.append(f"{d.strftime('%Y%m%d')}_{h:02d}hr_{i:02d}_preds")
    return out


def map_day_leads(init_dt, day, tz=W.TZ):
    """Vodilne ure (1..MAX_LEAD) vseh ur lokalnega dne `day` glede na init (naive UTC). None, če dan ni v celoti v dosegu."""
    leads = []
    for t in W.local_day_hours(day, tz):
        lead = int(round((t - init_dt).total_seconds() / 3600))
        if lead < 1 or lead > MAX_LEAD:
            return None
        leads.append(lead)
    return leads


def grid_meta(lats, lons):
    """Mreža kot (lat0, lon0, d, ny, nx); lat0/lon0 = jugozahodno vozlišče, vrstice od juga proti severu."""
    d = round(abs(float(lons[1]) - float(lons[0])), 4)
    return round(min(float(x) for x in lats), 4), round(min(float(x) for x in lons), 4), d, len(lats), len(lons)


# ── branje zbirke ──────────────────────────────────────────────────────────────────────────────────────────

def find_run(today):
    errs, ranked = [], []
    try:
        ranked = rank_runs(W.list_inits(), today)
    except Exception as e:
        errs.append(f"izpis map: {type(e).__name__}: {str(e)[:160]}")
    if not ranked:
        ranked = [(n, *W.parse_init(n)) for n in candidates(today)]
    tried = 0
    for name, d, h, i in ranked:
        if tried >= 8:
            break
        tried += 1
        try:
            ds = W.open_init(name)
            if W.is_complete(ds):
                return ds, name, d, h
            print(f"preskočen {name}: podatki še niso zapisani")
        except Exception as e:
            errs.append(f"{name}: {type(e).__name__}: {str(e)[:120]}")
    raise RuntimeError("ne najdem popolnega 15-dnevnega teka. " + " | ".join(errs[:6]))


def read_point(ds, names, lat_dim, lon_dim, cell, leads):
    """Več spremenljivk naenkrat v eni celici (dask bere kose vzporedno). Vrne {ključ: [vrednosti]}, grid lat/lon."""
    import numpy as np
    lat, lon = cell
    sub = ds[list(names.values())].sel({lat_dim: lat, lon_dim: lon % 360}, method="nearest")
    g_lat, g_lon = float(sub[lat_dim]), float(sub[lon_dim])
    sub = sub.sel(lead_time=[np.timedelta64(h, "h") for h in leads]).load()
    out = {}
    for key, var in names.items():
        out[key] = [convert(key, v) for v in np.asarray(sub[var].values, dtype="float64")]
    return out, g_lat, g_lon


def _slice(ds, dim, lo, hi):
    vals = ds[dim].values
    return slice(lo, hi) if float(vals[0]) <= float(vals[-1]) else slice(hi, lo)


def read_map(ds, var, lat_dim, lon_dim, leads, how):
    """Izrez Slovenije za dane vodilne ure; `how` = 'minmax' (°C) ali 'sum' (mm). Vrstice od juga proti severu."""
    import numpy as np
    la0, la1, lo0, lo1 = MAP_BBOX
    da = ds[var].sel({lat_dim: _slice(ds, lat_dim, la0, la1), lon_dim: _slice(ds, lon_dim, lo0, lo1)})
    da = da.sel(lead_time=[np.timedelta64(h, "h") for h in leads]).load()
    lats = np.asarray(da[lat_dim].values, dtype="float64")
    lons = np.asarray(da[lon_dim].values, dtype="float64")
    arr = np.asarray(da.transpose("lead_time", lat_dim, lon_dim).values, dtype="float64")
    if lats[0] > lats[-1]:
        lats = lats[::-1]
        arr = arr[:, ::-1, :]
    lat0, lon0, d, ny, nx = grid_meta(lats, lons)
    meta = {"lat0": lat0, "lon0": round(((lon0 + 180) % 360) - 180, 4), "d": d, "ny": ny, "nx": nx}

    def flat(a2, conv):
        return [conv(v) if math.isfinite(v) else None for v in a2.reshape(-1)]
    with np.errstate(all="ignore"):
        if how == "minmax":
            meta["tmin"] = flat(np.nanmin(arr, axis=0), lambda v: round(v - 273.15, 1))
            meta["tmax"] = flat(np.nanmax(arr, axis=0), lambda v: round(v - 273.15, 1))
        else:
            s = np.nansum(np.clip(arr, 0, None), axis=0) * 1000.0
            s[~np.isfinite(arr).any(axis=0)] = np.nan
            meta["sum"] = flat(s, lambda v: round(v, 1))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_PATH)
    ap.add_argument("--hours", type=int, default=MAX_LEAD)
    args = ap.parse_args()
    try:
        import dask
        dask.config.set(scheduler="threads", num_workers=16)
    except Exception:
        pass
    today = datetime.datetime.now(datetime.timezone.utc).date()
    t0 = time.time()
    try:
        ds, name, init_date, hour = find_run(today)
    except Exception as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    init_dt = datetime.datetime(init_date.year, init_date.month, init_date.day, hour)
    print(f"uporabljam {name} (init {init_date} {hour:02d} UTC)")
    hours = max(3, min(args.hours, MAX_LEAD))
    leads1 = list(range(1, hours + 1))
    leads3 = list(range(STEP3, hours + 1, STEP3))

    t = time.time()
    h05, glat05, glon05 = read_point(ds, HOURLY_05, "lat_0p05", "lon_0p05", W.CELL_0P05, leads1)
    if abs(glat05 - W.CELL_0P05[0]) > 0.01 or abs(glon05 - W.CELL_0P05[1] % 360) > 0.01:
        print(f"✗ celica 0,05° ({glat05}, {glon05}) ni {W.CELL_0P05}", file=sys.stderr)
        return 1
    print(f"  temperatura in rosišče 0,05°: {len(leads1)} ur, {time.time() - t:.0f} s")
    t = time.time()
    h01, glat01, glon01 = read_point(ds, HOURLY_01, "lat_0p1", "lon_0p1", (W.LAT, W.LON), leads1)
    print(f"  padavine 0,1°: {time.time() - t:.0f} s")
    t = time.time()
    s3, _, _ = read_point(ds, STEP3_01, "lat_0p1", "lon_0p1", (W.LAT, W.LON), leads3)
    print(f"  veter, oblaki, tlak, sonce (3 h): {time.time() - t:.0f} s")

    filled = sum(v is not None for v in h05["t"])
    if filled < len(leads1) * 0.9:
        print(f"✗ temperatura ima samo {filled}/{len(leads1)} vrednosti", file=sys.stderr)
        return 1

    from zoneinfo import ZoneInfo
    local_today = datetime.datetime.now(ZoneInfo(W.TZ)).date()
    maps = None
    for k in (1, 0):
        day = local_today + datetime.timedelta(days=k)
        ml = map_day_leads(init_dt, day)
        if ml:
            try:
                t = time.time()
                tmap = read_map(ds, HOURLY_05["t"], "lat_0p05", "lon_0p05", ml, "minmax")
                pmap = read_map(ds, HOURLY_01["pr"], "lat_0p1", "lon_0p1", ml, "sum")
                maps = {"day": day.isoformat(), "t": tmap, "p": pmap}
                print(f"  zemljevid {day}: {tmap['ny']}×{tmap['nx']} (0,05°), {pmap['ny']}×{pmap['nx']} (0,1°), "
                      f"{time.time() - t:.0f} s")
            except Exception as e:
                print(f"  zemljevid {day}: {type(e).__name__}: {str(e)[:160]}", file=sys.stderr)
            break

    out = {
        "source": "Google DeepMind / Google Research WeatherNext 3 (statistična zbirka, 64 članov)",
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run": name,
        "init": init_dt.strftime("%Y-%m-%dT%H:00Z"),
        "cell_t": [round(glat05, 3), round(((glon05 + 180) % 360) - 180, 3)],
        "cell_p": [round(glat01, 3), round(((glon01 + 180) % 360) - 180, 3)],
        "first_valid": (init_dt + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:00Z"),
        "hourly": {**h05, **h01},
        "step3": s3,
        "map": maps,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, args.out)
    print(f"zapisano {args.out} ({os.path.getsize(args.out) // 1024} kB, skupaj {time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
