#!/usr/bin/env python3
"""
tools/fetch_wn3_page.py — podatki za stran /weathernext/ (8. 12. 2026)

Dva dela v `data/wn3-page.json`:

1. NAPOVED ZA NAPREJ (`forward`, od 8. 12. 2026): najnovejši popoln tek ob 00/06/12/18 UTC (ti segajo +360 h; vmesni teki
   samo 48 h), urno od lokalne polnoči danes do konca teka, in zemljevid Slovenije za JUTRI. To so »Real-Time Experimental
   Data«; Filip je 8. 12. 2026 odločil, da jih stran prikaže (pravi, da ima Googlovo dovoljenje; pisnega v pošti ni, glej
   docs/wn3-pogoji.md). Ob napaki ostane prejšnji `forward` iz datoteke (generator ga ne prikaže, če je prestar).
2. PRETEKLO (ključi na vrhu, kot prej): tek 00 UTC izpred `RUN_AGE_DAYS` dni, iz katerega se zavrže vsaka ura z lokalnim
   datumom od danes naprej (`drop_future()`), in zemljevid za VČERAJ iz teka dan prej (D+1). Ta del je CC BY 4.0 in služi
   primerjavi z meritvami IREICA1.

Iz Googlove statistične zbirke WeatherNext 3 (Cloud Storage Zarr, `gs://weathernext3_statistics_spatial/…`, glej
tools/log_wn3.py) vsak del vsebuje:

- celica Rečice, urno: temperatura 2 m in rosišče na mreži 0,05° (»station head«, celica `CELL_0P05` iz
  log_wn3.py, NE najbližje vozlišče: to je na pobočju), z ansamblskimi kvantili p10/p25/p75/p90; padavine 0,1° (povprečje,
  p50, p75, p90);
- celica Rečice, vsake 3 ure: veter 10 m (hitrost, povprečje in p90, smer iz povprečnih komponent), oblačnost (skupna, nizka,
  srednja, visoka), tlak na morski gladini (povprečje, p10, p90), sončno obsevanje;
- zemljevid Slovenije za en lokalni dan: najnižja in najvišja temperatura (0,05°, iz urnih povprečij ansambla) in vsota
  padavin (0,1°, vsota urnih povprečij).

Vse so ansamblske statistike 64 članov, ki jih objavi Google; skripta jih ne preračunava (razen enot in dnevnih vsot na
zemljevidu). Kvantilov dnevnega ekstrema iz urnih kvantilov ni mogoče dobiti; zato jih stran ne trdi.
Overjanje in dostop: isto kot log_wn3.py (servisni račun, GOOGLE_APPLICATION_CREDENTIALS). Brez dostopa ostane stara
datoteka in skripta konča z 1.

Usage:
  python3 tools/fetch_wn3_page.py [--out data/wn3-page.json]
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
RUN_AGE_DAYS = 15                   # init 00 UTC pred 15 dnevi: +360 h = danes 00 UTC; ure od danes naprej se zavržejo
MAX_LEAD = 360
STEP3 = 3
FULL_HOURS = (0, 6, 12, 18)         # teki s +360 h (vmesni teki imajo samo 48 h)
MAX_TRY_FWD = 6                     # koliko najnovejših tekov preverimo za napoved naprej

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


def past_run_date(today_local, age=RUN_AGE_DAYS):
    """Datum teka 00 UTC, katerega 15 dni je mimo do današnjega lokalnega dne."""
    return today_local - datetime.timedelta(days=age)


def rank_full_runs(names, today):
    """Teki ob 00/06/12/18 UTC (do vključno `today`), najnovejši prvi: [(ime, datum, ura, idx)]. Ob več mapah istega teka
    zmaga najvišji idx."""
    found = []
    for n in names:
        p = W.parse_init(n)
        if not p or p[1] not in FULL_HOURS or p[0] > today:
            continue
        found.append(((p[0], p[1], p[2]), n, p))
    found.sort(key=lambda x: x[0], reverse=True)
    return [(n, p[0], p[1], p[2]) for _, n, p in found]


def forward_leads(init_dt, today_local, tz=W.TZ, max_lead=MAX_LEAD):
    """Vodilne ure od lokalne polnoči današnjega dne (ali +1 h, če je tek poznejši) do konca teka."""
    from zoneinfo import ZoneInfo
    z = ZoneInfo(tz)
    midnight = datetime.datetime(today_local.year, today_local.month, today_local.day, tzinfo=z)
    start = (midnight.astimezone(datetime.timezone.utc).replace(tzinfo=None) - init_dt).total_seconds() / 3600
    return list(range(max(1, int(math.ceil(start))), max_lead + 1))


def drop_future(valid_utc, today_local, tz=W.TZ):
    """True za ure, ki jih SMEMO objaviti: lokalni datum veljavnosti je pred današnjim (dan se je končal) IN čas je vsaj
    1 h v preteklosti. Drugo so po Googlovih pogojih realni podatki (docs/wn3-pogoji.md)."""
    from zoneinfo import ZoneInfo
    now = datetime.datetime.now(datetime.timezone.utc)
    v = valid_utc.replace(tzinfo=datetime.timezone.utc) if valid_utc.tzinfo is None else valid_utc
    return v.astimezone(ZoneInfo(tz)).date() < today_local and v <= now - datetime.timedelta(hours=1)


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

def open_run(d, hour=0):
    """Popoln tek danega datuma (00 UTC); poskusi idx 01–03. Vrne (ds, ime) ali vrže napako."""
    errs = []
    for i in (1, 2, 3):
        name = f"{d.strftime('%Y%m%d')}_{hour:02d}hr_{i:02d}_preds"
        try:
            ds = W.open_init(name)
            if W.is_complete(ds):
                return ds, name
            errs.append(f"{name}: nepopoln")
        except Exception as e:
            errs.append(f"{name}: {type(e).__name__}: {str(e)[:100]}")
    raise RuntimeError(" | ".join(errs))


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


def latest_full_run(today):
    """(ds, ime, init_dt) najnovejšega popolnega teka s +360 h. Najprej izpis map, sicer kandidati po imenu."""
    try:
        ranked = rank_full_runs(W.list_inits(), today)
    except Exception as e:
        print(f"  izpis map: {type(e).__name__}: {str(e)[:120]}", file=sys.stderr)
        ranked = []
    if not ranked:
        names = [n for h in FULL_HOURS for n in W.candidate_names(today, h)]
        ranked = rank_full_runs(names, today)
    errs = []
    for name, d, h, _ in ranked[:MAX_TRY_FWD]:
        try:
            ds = W.open_init(name)
            import numpy as np
            last = int(ds["lead_time"].values.max() / np.timedelta64(1, "h"))
            if last < MAX_LEAD:
                errs.append(f"{name}: samo +{last} h")
                continue
            if W.is_complete(ds):
                return ds, name, datetime.datetime(d.year, d.month, d.day, h)
            print(f"  preskočen {name}: podatki še niso zapisani")
        except Exception as e:
            errs.append(f"{name}: {type(e).__name__}: {str(e)[:100]}")
    raise RuntimeError("ni popolnega teka za napoved naprej: " + " | ".join(errs[:4]))


def fetch_part(ds, name, init_dt, leads1):
    """Urne in 3-urne vrednosti v celici Rečice za dane vodilne ure (skupna oblika za oba dela strani)."""
    leads3 = [h for h in leads1 if h % STEP3 == 0]
    t = time.time()
    h05, glat05, glon05 = read_point(ds, HOURLY_05, "lat_0p05", "lon_0p05", W.CELL_0P05, leads1)
    if abs(glat05 - W.CELL_0P05[0]) > 0.01 or abs(glon05 - W.CELL_0P05[1] % 360) > 0.01:
        raise RuntimeError(f"celica 0,05° ({glat05}, {glon05}) ni {W.CELL_0P05}")
    h01, glat01, glon01 = read_point(ds, HOURLY_01, "lat_0p1", "lon_0p1", (W.LAT, W.LON), leads1)
    s3, _, _ = read_point(ds, STEP3_01, "lat_0p1", "lon_0p1", (W.LAT, W.LON), leads3)
    filled = sum(v is not None for v in h05["t"])
    if filled < len(leads1) * 0.9:
        raise RuntimeError(f"temperatura ima samo {filled}/{len(leads1)} vrednosti")
    print(f"  {name}: {len(leads1)} ur, {time.time() - t:.0f} s")
    return {
        "run": name,
        "init": init_dt.strftime("%Y-%m-%dT%H:00Z"),
        "cell_t": [round(glat05, 3), round(((glon05 + 180) % 360) - 180, 3)],
        "cell_p": [round(glat01, 3), round(((glon01 + 180) % 360) - 180, 3)],
        "first_valid": (init_dt + datetime.timedelta(hours=leads1[0])).strftime("%Y-%m-%dT%H:00Z"),
        "hourly": {**h05, **h01},
        "step3": s3,
        "step3_first_lead": leads3[0],
    }


def day_map(ds, name, init_dt, day):
    ml = map_day_leads(init_dt, day)
    if not ml:
        return None
    tmap = read_map(ds, HOURLY_05["t"], "lat_0p05", "lon_0p05", ml, "minmax")
    pmap = read_map(ds, HOURLY_01["pr"], "lat_0p1", "lon_0p1", ml, "sum")
    return {"day": day.isoformat(), "run": name, "t": tmap, "p": pmap}


def fetch_forward(today):
    ds, name, init_dt = latest_full_run(today)
    leads = forward_leads(init_dt, today)
    part = fetch_part(ds, name, init_dt, leads)
    try:
        part["map"] = day_map(ds, name, init_dt, today + datetime.timedelta(days=1))
    except Exception as e:
        print(f"  zemljevid za jutri: {type(e).__name__}: {str(e)[:160]}", file=sys.stderr)
        part["map"] = None
    part["fetched"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return part


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_PATH)
    args = ap.parse_args()
    W.preload_libs()
    try:
        import dask
        dask.config.set(scheduler="threads", num_workers=16)
    except Exception:
        pass
    today = W.local_today()
    t0 = time.time()
    run_date = past_run_date(today)
    try:
        ds, name = open_run(run_date)
    except Exception as e:
        print(f"✗ tek {run_date}: {e}", file=sys.stderr)
        return 1
    init_dt = datetime.datetime(run_date.year, run_date.month, run_date.day, 0)
    leads1 = [h for h in range(1, MAX_LEAD + 1) if drop_future(init_dt + datetime.timedelta(hours=h), today)]
    leads3 = [h for h in leads1 if h % STEP3 == 0]
    print(f"uporabljam {name}: {len(leads1)} preteklih ur (do {init_dt + datetime.timedelta(hours=leads1[-1])} UTC)")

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

    maps = None
    yday = today - datetime.timedelta(days=1)
    mrun = yday - datetime.timedelta(days=1)
    try:
        mds, mname = open_run(mrun)
        minit = datetime.datetime(mrun.year, mrun.month, mrun.day, 0)
        ml = map_day_leads(minit, yday)
        if ml and all(drop_future(minit + datetime.timedelta(hours=h), today) for h in ml):
            t = time.time()
            tmap = read_map(mds, HOURLY_05["t"], "lat_0p05", "lon_0p05", ml, "minmax")
            pmap = read_map(mds, HOURLY_01["pr"], "lat_0p1", "lon_0p1", ml, "sum")
            maps = {"day": yday.isoformat(), "run": mname, "t": tmap, "p": pmap}
            print(f"  zemljevid {yday} (tek {mname}): {tmap['ny']}×{tmap['nx']} (0,05°), {pmap['ny']}×{pmap['nx']} (0,1°), "
                  f"{time.time() - t:.0f} s")
    except Exception as e:
        print(f"  zemljevid {yday}: {type(e).__name__}: {str(e)[:160]}", file=sys.stderr)

    forward = None
    if not W.public_forecast():
        print("  napoved naprej: izklopljena (WN3_PUBLIC_FORECAST), prejšnja se ne ohrani")
    else:
        try:
            t = time.time()
            forward = fetch_forward(today)
            print(f"  napoved naprej {forward['run']}: {time.time() - t:.0f} s")
        except Exception as e:
            print(f"✗ napoved naprej: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
            try:
                forward = (json.load(open(args.out, encoding="utf-8")) or {}).get("forward")
                if forward:
                    print(f"  ostane prejšnja napoved naprej ({forward.get('run')})", file=sys.stderr)
            except (OSError, ValueError):
                forward = None

    out = {
        "source": "Google DeepMind / Google Research WeatherNext 3 (statistična zbirka, 64 članov)",
        "license": "Pretekli podatki CC BY 4.0 (© Google LLC); napoved naprej: GDM Real-Time Weather Forecasting "
                   "Experimental Data Terms of Use",
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run": name,
        "init": init_dt.strftime("%Y-%m-%dT%H:00Z"),
        "cell_t": [round(glat05, 3), round(((glon05 + 180) % 360) - 180, 3)],
        "cell_p": [round(glat01, 3), round(((glon01 + 180) % 360) - 180, 3)],
        "first_valid": (init_dt + datetime.timedelta(hours=leads1[0])).strftime("%Y-%m-%dT%H:00Z"),
        "hourly": {**h05, **h01},
        "step3": s3,
        "step3_first_lead": leads3[0],
        "map": maps,
        "forward": forward,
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
