#!/usr/bin/env python3
"""
tools/log_wn3.py — dnevni zajem napovedi Google WeatherNext 3 za Rečico (statistična zbirka, Cloud Storage Zarr).

Zakaj: WN3 (3. 9. 2026) prek Open-Meteo ni na voljo, Filip ima dostop do zbirke (CLAUDE.md, razdelek MTR / peti vir).
Prave napovedi se nabirajo sproti v `data/wn3-forward-log.csv`, v isti obliki kot ostali viri na semaforju
(`data/forecast-archive.csv`: model, lead_days, valid_at, issued_at, tmax_c, tmin_c, precip_mm). **Na semafor in na
nobeno stran ta skript ne piše**: Googlovi pogoji za realne podatke (»eksperimentalno, ni validirano za rabo v praksi«,
meja 1 h / 48 h) so odprti, objava je ločena odločitev.

Zbirka (https://developers.google.com/weathernext/guides/gcs):
  gs://weathernext3_statistics_spatial/weathernext_3_0_0_statistics/zarr/2026_to_present/<YYYYMMDD_HHhr_XX_preds>/predictions.zarr
  spremenljivke `<ime>_{mean,p10,p25,p50,p75,p90}`, urni `lead_time`, mreži 0,05° (`station_head_*`) in 0,1°, dolžine 0–360°.
Vsak kos je CELA svetovna slika za eno uro: branje je počasno (avtor notebooka: do 5 min za 24 h), zato beremo samo
potrebne ure in spremenljivke.

Definicija vodilnega časa: init ob 00 UTC (privzeto) na dan I; lead_days = lokalni dan veljavnosti − I (jutri = 1).
`issued_at` je I. Dnevni povzetek velja samo za POPOLN lokalni dan (Europe/Ljubljana, 23/24/25 ur ob menjavi ure).
`tmax_c`/`tmin_c` sta največ/najmanj ENSEMBLSKEGA POVPREČJA urnih vrednosti (ne povprečje dnevnih ekstremov članov: ta je
običajno nekoliko višji/nižji); `tmax_p90_c` = največ urnega p90, `tmin_p10_c` = najmanj urnega p10 (širina razpona, ne p90 dnevnega maksimuma).

Overjanje: servisni račun (GOOGLE_APPLICATION_CREDENTIALS = pot do JSON ključa; v Actions ga zapiše secret GCP_SA_KEY, ključ
se ne izpiše). Račun mora biti na Googlovem seznamu (obrazec WeatherNext Data Request).

Usage:
  python3 tools/log_wn3.py --probe            # izpiše strukturo, najnovejše teke in čas branja enega kosa; nič ne zapiše
  python3 tools/log_wn3.py [--days 2] [--init-hour 0] [--dry-run]
  python3 tools/log_wn3.py --backfill --from 2026-09-03 --to 2026-12-06 [--days 3] [--lite] [--max-minutes 300]

Backfill (8. 12. 2026): pretekli teki 00 UTC iz arhiva zbirke v `data/wn3-backfill.csv` (ločeno od dnevnika naprej). Nadaljuje,
kjer je ostal (že zapisan tek preskoči), in se ustavi pred časovno mejo, da tek Actions shrani, kar ima. **Teki pred izidom WN3
(3. 9. 2026) so naknadno izračunani** in so lahko v Googlovem učnem obdobju (ni objavljeno): pošteno merilo so samo teki od
`RELEASE_DATE` naprej (`tools/ai/eval_wn3.py` jih loči).
"""
import argparse
import csv
import datetime
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "data", "wn3-forward-log.csv")
BACKFILL_PATH = os.path.join(ROOT, "data", "wn3-backfill.csv")
CELLS_PATH = os.path.join(ROOT, "data", "wn3-cells.csv")   # diagnostika: Tmax/Tmin za mrežo celic okoli Rečice
CELL_RADIUS = 2   # 5 × 5 celic po 0,05°; en kos je cela svetovna slika, zato je branje več celic skoraj zastonj
RELEASE_DATE = datetime.date(2026, 9, 3)   # izid WN3; teki pred tem so naknadno izračunani

LAT, LON = 46.325779, 14.921137       # IREICA1, Rečica ob Savinji (isto kot build_forecast_archive.py)
TZ = "Europe/Ljubljana"
MODEL = "wn3_station_head"
BUCKET = "weathernext3_statistics_spatial"
ROOT_PREFIX = "weathernext_3_0_0_statistics/zarr"
BASE = f"{ROOT_PREFIX}/2026_to_present"
FIELDS = ["model", "lead_days", "valid_at", "issued_at", "init_time", "tmax_c", "tmin_c",
          "tmax_p90_c", "tmin_p10_c", "precip_mm", "grid_lat", "grid_lon"]

# 0,05° »station head« (samo temperatura in rosišče) in 0,1° (padavine).
TEMP_VARS = {"mean": "station_head_temperature_2m_mean",
             "p10": "station_head_temperature_2m_p10",
             "p90": "station_head_temperature_2m_p90"}
PRECIP_VAR = "total_precipitation_1hr_mean"   # m na uro, mreža 0,1°
MAX_LEAD_H = 360

DOC_EXAMPLE = "20260826_00hr_01_preds"   # mapa iz Googlovega vodnika (obstaja, če je račun na seznamu)
INIT_RE = re.compile(r"^(\d{8})_(\d{2})hr_(\d+)_preds$")


# ── čista logika (preizkušena v tools/test_wn3_log.py) ─────────────────────────────────────────────────────────

def parse_init(name):
    """'20260826_00hr_01_preds' -> (date, hour, idx) ali None."""
    m = INIT_RE.match(name)
    if not m:
        return None
    d = datetime.datetime.strptime(m.group(1), "%Y%m%d").date()
    return d, int(m.group(2)), int(m.group(3))


def rank_inits(names, hour=0, on_or_before=None):
    """Vse mape z dano uro tekа, najnovejša prva (najprej datum, nato najvišji idx). Vrne [(ime, datum, ura, idx), ...]."""
    found = []
    for n in names:
        p = parse_init(n)
        if not p or p[1] != hour:
            continue
        if on_or_before is not None and p[0] > on_or_before:
            continue
        found.append(((p[0], p[2]), n, p))
    found.sort(key=lambda x: x[0], reverse=True)
    return [(n, p[0], p[1], p[2]) for _, n, p in found]


def pick_init(names, hour=0, on_or_before=None):
    """Najnovejša mapa z dano uro tekа (UTC). `names` so zadnji segmenti poti. Vrne (ime, datum, ura, idx) ali None.
    Ob več mapah isti dan in ure (različen idx) zmaga najvišji idx."""
    ranked = rank_inits(names, hour, on_or_before)
    return ranked[0] if ranked else None


def candidate_names(today, hour=0, days_back=2, idxs=(1, 2, 3)):
    """Imena map, ki bi morala obstajati, če izpis (list) ni dovoljen: od najnovejšega dne, po idx. `_01` je iz Googlovega
    primera (20260826_00hr_01_preds); pomen idx ni dokumentiran, zato ga poskusimo več."""
    out = []
    for back in range(0, days_back + 1):
        d = today - datetime.timedelta(days=back)
        for i in idxs:
            out.append(f"{d.strftime('%Y%m%d')}_{hour:02d}hr_{i:02d}_preds")
    return out


def local_day_hours(day, tz=TZ):
    """Seznam UTC časov (naive datetime, začetek ure) vseh ur lokalnega dne `day`. 23/24/25 ur ob menjavi ure."""
    from zoneinfo import ZoneInfo
    z = ZoneInfo(tz)
    start = datetime.datetime(day.year, day.month, day.day, tzinfo=z).astimezone(datetime.timezone.utc)
    nxt = day + datetime.timedelta(days=1)
    end = datetime.datetime(nxt.year, nxt.month, nxt.day, tzinfo=z).astimezone(datetime.timezone.utc)
    out, t = [], start
    while t < end:
        out.append(t.replace(tzinfo=None))
        t += datetime.timedelta(hours=1)
    return out


def plan_days(init_date, init_hour, days, tz=TZ):
    """Za vsak lead_days 1..days: (lead_days, lokalni dan, [(UTC čas, lead v urah)]) samo če so VSE ure v 1..MAX_LEAD_H.
    Urna vrednost z žigom T je napoved za uro T (zbirka ima `datetime` = veljavni čas, lead_time 1 h = prva ura)."""
    init_dt = datetime.datetime(init_date.year, init_date.month, init_date.day, init_hour)
    plan = []
    for k in range(1, days + 1):
        day = init_date + datetime.timedelta(days=k)
        hours = []
        ok = True
        for t in local_day_hours(day, tz):
            lead = int(round((t - init_dt).total_seconds() / 3600))
            if lead < 1 or lead > MAX_LEAD_H:
                ok = False
                break
            hours.append((t, lead))
        if ok and hours:
            plan.append((k, day, hours))
    return plan


def aggregate_day(temp_mean_c, temp_p10_c, temp_p90_c, precip_mm):
    """Dnevni povzetek iz urnih serij popolnega dne (seznami enake dolžine). Brez kvantilov (None, način --lite) sta
    polji p10/p90 prazni."""
    return {
        "tmax_c": round(max(temp_mean_c), 1),
        "tmin_c": round(min(temp_mean_c), 1),
        "tmax_p90_c": round(max(temp_p90_c), 1) if temp_p90_c else "",
        "tmin_p10_c": round(min(temp_p10_c), 1) if temp_p10_c else "",
        "precip_mm": round(sum(precip_mm), 1),
    }


def backfill_dates(start, end):
    """Datumi tekov od start do end (vključno), najstarejši prvi."""
    out, d = [], start
    while d <= end:
        out.append(d)
        d += datetime.timedelta(days=1)
    return out


def index_inits(listing, hour=0):
    """{datum: (base, ime)} iz {base: [imena]}; ob več mapah za isti datum zmaga najvišji idx (in novejša zbirka)."""
    best = {}
    for base, names in listing.items():
        for n in names:
            p = parse_init(n)
            if not p or p[1] != hour:
                continue
            key = (p[2], base)
            if p[0] not in best or key > best[p[0]][0]:
                best[p[0]] = (key, base, n)
    return {d: (b, n) for d, (_, b, n) in best.items()}


def cell_model(lat, lon):
    """Ime »modela« za celico mreže v CELLS_PATH (zemljepisna dolžina v -180..180)."""
    lon = lon - 360 if lon > 180 else lon
    return f"wn3_cell_{lat:.2f}_{lon:.2f}"


def parse_cell_model(name):
    """'wn3_cell_46.35_14.90' -> (46.35, 14.9) ali None."""
    m = re.match(r"^wn3_cell_(-?\d+\.\d+)_(-?\d+\.\d+)$", name)
    return (float(m.group(1)), float(m.group(2))) if m else None


def window(values, target, radius):
    """Indeksi [i0-radius, i0+radius] okoli najbližje vrednosti (ne čez rob)."""
    i0 = min(range(len(values)), key=lambda i: abs(values[i] - target))
    return list(range(max(0, i0 - radius), min(len(values), i0 + radius + 1)))


def todo_days(plan, seen, init_iso, model=MODEL):
    """Dnevi načrta, ki za ta tek še niso zapisani."""
    return [p for p in plan if (model, str(p[0]), p[1].isoformat(), init_iso) not in seen]


def k_to_c(v):
    return float(v) - 273.15


def load_existing(path=OUT_PATH):
    rows, seen = [], set()
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows.append(r)
                seen.add((r["model"], r["lead_days"], r["valid_at"], r["init_time"]))
    return rows, seen


def save_rows(rows, path=OUT_PATH):
    rows = sorted(rows, key=lambda r: (r["model"], r["init_time"], int(r["lead_days"])))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


# ── dostop do Cloud Storage ──────────────────────────────────────────────────────────────────────────────────

def make_store(prefix):
    import obstore
    kw = {}
    cred = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if cred and os.path.exists(cred):
        kw["service_account_path"] = cred
    return obstore.store.GCSStore(bucket=BUCKET, prefix=prefix, **kw)


def list_dirs(prefix):
    """Imena podmap (zadnji segment) pod `prefix` ("" = koren bucketa)."""
    import obstore
    store = make_store(prefix) if prefix else make_store_root()
    res = obstore.list_with_delimiter(store)
    return [str(p).rstrip("/").split("/")[-1] for p in res["common_prefixes"]]


def make_store_root():
    import obstore
    kw = {}
    cred = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if cred and os.path.exists(cred):
        kw["service_account_path"] = cred
    return obstore.store.GCSStore(bucket=BUCKET, **kw)


def list_inits(base=BASE):
    """Imena map tekov v zbirki `base` (zadnji segment)."""
    return list_dirs(base)


def list_all_inits():
    """{base: [imena map]} za vse zbirke pod ROOT_PREFIX (2026_to_present in morebitni arhiv 2024–2025)."""
    out = {}
    for sub in list_dirs(ROOT_PREFIX):
        base = f"{ROOT_PREFIX}/{sub}"
        try:
            out[base] = list_inits(base)
        except Exception as e:
            print(f"  izpis {base}: {type(e).__name__}: {str(e)[:120]}")
    return out


MAX_TRY = 4  # koliko najnovejših map preverimo, preden obupamo


def is_complete(ds):
    """Zbirka objavi mapo teka, preden so podatki zapisani (8. 12. 2026: tek 00 UTC je imel mapo, a same NaN). Tek šteje za
    popoln, če ima zadnja vodilna ura vrednost v celici Rečice (zadnja se zapiše zadnja)."""
    import numpy as np
    last = ds["lead_time"].values.max()
    v = ds["temperature_2m_mean"].sel({"lat_0p1": LAT, "lon_0p1": LON % 360}, method="nearest").sel(lead_time=last).load().values
    return bool(np.isfinite(float(v)))


def find_init(hour, today):
    """(ds, ime, datum, ura, idx) najnovejšega POPOLNEGA teka z dano uro. Najprej izpis map; če ni dovoljen (403 ob list),
    poskusi kandidate po imenu (račun na seznamu lahko bere znane poti, ne pa izpisuje bucketa). Nepopolne teke (mapa je,
    podatkov še ni) preskoči in to izpiše."""
    errs = []
    ranked = []
    try:
        ranked = rank_inits(list_inits(), hour, today)
        if not ranked:
            errs.append("izpis map je uspel, a ni mape z uro %02d UTC" % hour)
    except Exception as e:
        errs.append(f"izpis map: {type(e).__name__}: {str(e)[:160]}")
    if not ranked:
        ranked = [(n, *parse_init(n)) for n in candidate_names(today, hour)]
    tried = 0
    for name, d, h, i in ranked:
        if tried >= MAX_TRY:
            break
        tried += 1
        try:
            ds = open_init(name)
            if is_complete(ds):
                return ds, name, d, h, i
            print(f"preskočen {name}: podatki še niso zapisani (zadnja vodilna ura je prazna)")
        except Exception as e:
            errs.append(f"{name}: {type(e).__name__}: {str(e)[:120]}")
    raise RuntimeError("ne najdem popolnega teka. " + " | ".join(errs[:6]))


def open_init(name, base=BASE):
    import xarray as xr
    import zarr
    store = make_store(f"{base}/{name}/predictions.zarr")
    return xr.open_zarr(zarr.storage.ObjectStore(store), chunks={})


def point(ds, var, lat_dim, lon_dim, leads):
    """Vrednosti spremenljivke v najbližji celici za dane vodilne ure; vrne (np.array, grid_lat, grid_lon)."""
    import numpy as np
    da = ds[var].sel({lat_dim: LAT, lon_dim: LON % 360}, method="nearest")
    g_lat, g_lon = float(da[lat_dim]), float(da[lon_dim])
    sel = da.sel(lead_time=[np.timedelta64(h, "h") for h in leads]).load()
    vals = np.asarray(sel.values, dtype="float64")
    if not np.isfinite(vals).all():
        raise RuntimeError(f"{var}: v celici ({g_lat}, {g_lon}) so manjkajoče vrednosti (NaN)")
    return vals, g_lat, g_lon


def neighbourhood(ds, var, lat_dim, lon_dim, lead_h=24, radius=0.3):
    """Diagnostika: koliko celic v okolici točke ima vrednost in katera je najbližja (razdalja v stopinjah)."""
    import numpy as np
    sub = ds[var].sel({
        lat_dim: slice(LAT - radius, LAT + radius),
        lon_dim: slice((LON - radius) % 360, (LON + radius) % 360),
        "lead_time": np.timedelta64(lead_h, "h"),
    }).load()
    a = np.asarray(sub.values, dtype="float64")
    lats = np.asarray(sub[lat_dim].values, dtype="float64")
    lons = np.asarray(sub[lon_dim].values, dtype="float64")
    fin = np.isfinite(a)
    print(f"  okolica ±{radius}° ({a.shape[0]}×{a.shape[1]} celic, vodilna ura {lead_h}): {int(fin.sum())} z vrednostjo")
    if fin.any():
        best = None
        for i in range(a.shape[0]):
            for j in range(a.shape[1]):
                if fin[i, j]:
                    d = ((lats[i] - LAT) ** 2 + (lons[j] - LON % 360) ** 2) ** 0.5
                    if best is None or d < best[0]:
                        best = (d, float(lats[i]), float(lons[j]), float(a[i, j]))
        print(f"  najbližja s vrednostjo: ({best[1]:.3f}, {best[2]:.3f}), razdalja {best[0]:.3f}°, {k_to_c(best[3]):.2f} °C")
    return a, lats, lons


def availability(ds, label, leads=(1, 6, 24, 48, 72, 168, 360)):
    """Diagnostika: za vsako vodilno uro pove, ali ima najbližja celica Rečice vrednost (0,05° station head in 0,1° temperatura)."""
    import numpy as np
    out = []
    for h in leads:
        row = []
        for var, la, lo in (("station_head_temperature_2m_mean", "lat_0p05", "lon_0p05"),
                            ("temperature_2m_mean", "lat_0p1", "lon_0p1")):
            try:
                v = ds[var].sel({la: LAT, lo: LON % 360}, method="nearest").sel(lead_time=np.timedelta64(h, "h")).load().values
                row.append("DA" if np.isfinite(float(v)) else "NaN")
            except Exception as e:
                row.append(type(e).__name__)
        out.append(f"{h}h:{row[0]}/{row[1]}")
    print(f"  {label}: " + "  ".join(out) + "   (station_head 0,05° / temperatura 0,1°)")


# ── načina dela ──────────────────────────────────────────────────────────────────────────────────────────────

def layout():
    """Diagnostika: struktura bucketa (koren, statistika, zbirke zarr) in obseg tekov v vsaki zbirki."""
    for pref in ("", "weathernext_3_0_0_statistics", ROOT_PREFIX):
        try:
            print(f"mape pod '{pref or '/'}': {list_dirs(pref)}")
        except Exception as e:
            print(f"mape pod '{pref or '/'}': NE ({type(e).__name__}: {str(e)[:160]})")
    try:
        listing = list_all_inits()
    except Exception as e:
        print(f"izpis zbirk: NE ({type(e).__name__}: {str(e)[:160]})")
        return {}
    for base, names in sorted(listing.items()):
        parsed = sorted(p for p in (parse_init(n) for n in names) if p)
        hours = sorted({p[1] for p in parsed})
        if parsed:
            print(f"  {base}: {len(names)} map, od {parsed[0][0]} do {parsed[-1][0]}, ure teka {hours}")
        else:
            print(f"  {base}: {len(names)} map (nobena ni razpoznana kot tek), primeri: {names[:3]}")
            for n in names:
                if n.endswith(".zarr"):
                    describe_archive(f"{base}/{n}")
    return listing


def describe_archive(prefix):
    """Diagnostika arhiva 2024/2025 (en zarr za več tekov): dimenzije, obseg init_time, kosi in vrednost v celici Rečice."""
    import numpy as np
    import xarray as xr
    import zarr
    try:
        ds = xr.open_zarr(zarr.storage.ObjectStore(make_store(prefix)), chunks={})
    except Exception as e:
        print(f"    {prefix}: NE ({type(e).__name__}: {str(e)[:160]})")
        return
    print(f"    {prefix}: dimenzije {dict(ds.sizes)}, spremenljivk {len(ds.data_vars)}")
    for c in ("init_time", "time"):
        if c in ds.coords:
            v = ds[c].values
            hrs = sorted({int(str(x)[11:13]) for x in v[:200]}) if v.size else []
            print(f"      {c}: {v.size} vrednosti, od {v.min()} do {v.max()}, ure (prvih 200) {hrs}")
    var = TEMP_VARS["mean"]
    if var in ds.data_vars:
        print(f"      {var}: dims={tuple(ds[var].dims)}, chunks={ds[var].encoding.get('chunks')}")
        try:
            sel = {"lat_0p05": LAT, "lon_0p05": LON % 360}
            da = ds[var].sel(sel, method="nearest")
            idx = {d: 0 for d in da.dims if d != "lead_time"}
            t0 = time.time()
            x = float(da.isel(idx).sel(lead_time=np.timedelta64(24, "h")).load().values)
            print(f"      prvi tek, lead 24 h: {k_to_c(x):.2f} °C; branje {time.time() - t0:.1f} s")
        except Exception as e:
            print(f"      branje: {type(e).__name__}: {str(e)[:160]}")
    else:
        print(f"      {var}: MANJKA; spremenljivke: {sorted(ds.data_vars)[:12]}")


def probe():
    import numpy as np
    print(f"WN3 probe: {BUCKET}/{BASE}")
    print("\n── struktura bucketa ──")
    listing = layout()
    print()
    # 1) znana pot iz Googlove dokumentacije: ločuje »račun ni na seznamu« od »izpis map ni dovoljen«
    try:
        open_init(DOC_EXAMPLE)
        print(f"branje znane poti {DOC_EXAMPLE}: DA (račun sme brati)")
    except Exception as e:
        print(f"branje znane poti {DOC_EXAMPLE}: NE ({type(e).__name__}: {str(e)[:200]})")
    # 2) izpis map
    try:
        names = list_inits()
        parsed = sorted((parse_init(n), n) for n in names if parse_init(n))
        print(f"izpis map: DA, {len(names)} map (razpoznanih {len(parsed)}); zadnjih 6:")
        for p, n in parsed[-6:]:
            print(f"  {n}  (datum {p[0]}, ura {p[1]:02d}, idx {p[2]})")
    except Exception as e:
        print(f"izpis map: NE ({type(e).__name__}: {str(e)[:200]})")
    # 3) najnovejši tek (izpis ali ugibanje po imenu)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    ds, name, _, _, _ = find_init(0, today)
    print(f"\nodpiram {name}")
    print("dimenzije:", dict(ds.sizes))
    print("spremenljivk:", len(ds.data_vars))
    need = list(TEMP_VARS.values()) + [PRECIP_VAR]
    for v in need:
        print(f"  {v}: {'DA' if v in ds.data_vars else 'MANJKA'}"
              + (f", dims={tuple(ds[v].dims)}, chunks={ds[v].encoding.get('chunks')}" if v in ds.data_vars else ""))
    if any(v not in ds.data_vars for v in need):
        return 1
    print("init_time:", ds["init_time"].values)
    print("vse spremenljivke (brez kvantilov):")
    stems = sorted({v.rsplit("_", 1)[0] for v in ds.data_vars})
    for st in stems:
        sample = next(v for v in ds.data_vars if v.rsplit("_", 1)[0] == st)
        print(f"  {st}  dims={tuple(ds[sample].dims)}  units={ds[sample].attrs.get('units', '?')}")
    # najstarejši tek v vsaki zbirki: ali ima podatke v celici Rečice
    for base, names in sorted(listing.items()):
        ranked = rank_inits(names, 0)
        if not ranked:
            continue
        oldest = ranked[-1][0]
        try:
            availability(open_init(oldest, base), f"{base.split('/')[-1]}/{oldest}")
        except Exception as e:
            print(f"  {oldest}: {type(e).__name__}: {str(e)[:120]}")
    t0 = time.time()
    try:
        v05, glat, glon = point(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05", [24])
        dt05 = time.time() - t0
        print(f"\nstation_head_temperature_2m_mean, lead 24 h: {k_to_c(v05[0]):.2f} °C v celici ({glat}, {glon}); branje {dt05:.1f} s")
    except RuntimeError as e:
        dt05 = time.time() - t0
        print(f"\nstation_head_temperature_2m_mean: {e} (branje {dt05:.1f} s)")
        print("razpoložljivost po vodilnih urah (celica Rečice):")
        availability(ds, name)
        for other in (f"{(datetime.datetime.strptime(name[:8], '%Y%m%d') - datetime.timedelta(days=d)):%Y%m%d}_00hr_01_preds"
                      for d in (1, 2, 7)):
            try:
                availability(open_init(other), other)
            except Exception as e2:
                print(f"  {other}: {type(e2).__name__}: {str(e2)[:100]}")
        try:
            availability(open_init(DOC_EXAMPLE), DOC_EXAMPLE)
        except Exception as e2:
            print(f"  {DOC_EXAMPLE}: {type(e2).__name__}: {str(e2)[:100]}")
        print("okolica (lead 24):")
        neighbourhood(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05")
    t0 = time.time()
    v01, glat1, glon1 = point(ds, "temperature_2m_mean", "lat_0p1", "lon_0p1", [24])
    dt01 = time.time() - t0
    print(f"temperature_2m_mean (0,1°), lead 24 h: {k_to_c(v01[0]):.2f} °C v celici ({glat1}, {glon1}); branje {dt01:.1f} s")
    n_chunks = 3 * 24 * 2 + 24 * 1
    est = (dt05 * 3 * 48 + dt01 * 48) / 60.0
    print(f"\nocena za --days 2 ({n_chunks} kosov, enako zaporedno branje): ~{est:.0f} min (dask bere vzporedno, zato manj)")
    print("OK: dostop deluje")
    return 0


def log(days, init_hour, dry_run):
    today = datetime.datetime.now(datetime.timezone.utc).date()
    ds, name, init_date, hour, _ = find_init(init_hour, today)
    print(f"uporabljam {name} (init {init_date} {hour:02d} UTC, star {(today - init_date).days} d)")
    age_days = (today - init_date).days
    if age_days > 2:
        print("opozorilo: najnovejši tek je star več kot 2 dni", file=sys.stderr)
    plan = plan_days(init_date, hour, days)
    if not plan:
        print("noben popoln lokalni dan ni v dosegu vodilnih ur", file=sys.stderr)
        return 1
    existing, seen = load_existing()
    init_iso = f"{init_date.isoformat()}T{hour:02d}"
    todo = [p for p in plan if (MODEL, str(p[0]), p[1].isoformat(), init_iso) not in seen]
    if not todo:
        print("vse že zapisano")
        return 0
    new_rows = []
    for k, day, hours in todo:
        leads = [h for _, h in hours]
        t_mean, glat, glon = point(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05", leads)
        t_p10, _, _ = point(ds, TEMP_VARS["p10"], "lat_0p05", "lon_0p05", leads)
        t_p90, _, _ = point(ds, TEMP_VARS["p90"], "lat_0p05", "lon_0p05", leads)
        pr, _, _ = point(ds, PRECIP_VAR, "lat_0p1", "lon_0p1", leads)
        agg = aggregate_day([k_to_c(x) for x in t_mean], [k_to_c(x) for x in t_p10],
                            [k_to_c(x) for x in t_p90], [float(x) * 1000.0 for x in pr])
        row = {"model": MODEL, "lead_days": str(k), "valid_at": day.isoformat(), "issued_at": init_date.isoformat(),
               "init_time": init_iso, "grid_lat": f"{glat:.3f}", "grid_lon": f"{glon:.3f}"}
        row.update({kk: str(vv) for kk, vv in agg.items()})
        new_rows.append(row)
        print(f"  D+{k} {day}: Tmax {agg['tmax_c']} (p90 {agg['tmax_p90_c']}), Tmin {agg['tmin_c']} (p10 {agg['tmin_p10_c']}), "
              f"padavine {agg['precip_mm']} mm")
    if dry_run:
        print("--dry-run: nič ni zapisano")
        return 0
    save_rows(existing + new_rows)
    print(f"zapisano {len(new_rows)} vrstic v {os.path.relpath(OUT_PATH, ROOT)}")
    return 0


def read_init(ds, plan, lite):
    """Prebere urne vrednosti za vse dneve načrta naenkrat (dask bere kose vzporedno) in vrne vrstice brez glave teka."""
    leads = sorted({h for _, _, hours in plan for _, h in hours})
    pos = {h: i for i, h in enumerate(leads)}
    t_mean, glat, glon = point(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05", leads)
    t_p10 = t_p90 = None
    if not lite:
        t_p10, _, _ = point(ds, TEMP_VARS["p10"], "lat_0p05", "lon_0p05", leads)
        t_p90, _, _ = point(ds, TEMP_VARS["p90"], "lat_0p05", "lon_0p05", leads)
    pr, _, _ = point(ds, PRECIP_VAR, "lat_0p1", "lon_0p1", leads)
    out = []
    for k, day, hours in plan:
        ix = [pos[h] for _, h in hours]
        agg = aggregate_day([k_to_c(t_mean[i]) for i in ix],
                            [k_to_c(t_p10[i]) for i in ix] if t_p10 is not None else None,
                            [k_to_c(t_p90[i]) for i in ix] if t_p90 is not None else None,
                            [float(pr[i]) * 1000.0 for i in ix])
        row = {"model": MODEL, "lead_days": str(k), "valid_at": day.isoformat(),
               "grid_lat": f"{glat:.3f}", "grid_lon": f"{glon:.3f}"}
        row.update({kk: str(vv) for kk, vv in agg.items()})
        out.append(row)
    return out


def read_cells(ds, plan):
    """Tmax/Tmin ensemblskega povprečja (0,05°) za mrežo (2·CELL_RADIUS+1)² celic okoli Rečice, za vse dneve načrta."""
    import numpy as np
    leads = sorted({h for _, _, hours in plan for _, h in hours})
    pos = {h: i for i, h in enumerate(leads)}
    da = ds[TEMP_VARS["mean"]]
    lats = np.asarray(da["lat_0p05"].values, dtype="float64")
    lons = np.asarray(da["lon_0p05"].values, dtype="float64")
    ii, jj = window(list(lats), LAT, CELL_RADIUS), window(list(lons), LON % 360, CELL_RADIUS)
    block = da.isel(lat_0p05=ii, lon_0p05=jj).sel(lead_time=[np.timedelta64(h, "h") for h in leads]).load()
    a = np.asarray(block.values, dtype="float64")   # (lead, lat, lon)
    out = []
    for bi, i in enumerate(ii):
        for bj, j in enumerate(jj):
            name = cell_model(float(lats[i]), float(lons[j]))
            for k, day, hours in plan:
                ser = [a[pos[h], bi, bj] for _, h in hours]
                if not all(np.isfinite(ser)):
                    continue
                out.append({"model": name, "lead_days": str(k), "valid_at": day.isoformat(),
                            "tmax_c": str(round(k_to_c(max(ser)), 1)), "tmin_c": str(round(k_to_c(min(ser)), 1)),
                            "tmax_p90_c": "", "tmin_p10_c": "", "precip_mm": "",
                            "grid_lat": f"{float(lats[i]):.3f}", "grid_lon": f"{float(lons[j]):.3f}"})
    return out


def backfill(start, end, days, lite, max_minutes, dry_run, cells=False):
    """Pretekli teki 00 UTC od start do end v BACKFILL_PATH. Že zapisane teke preskoči, shrani po vsakem teku in se ustavi,
    ko bi naslednji tek presegel časovno mejo (ocena = najdaljši dosedanji tek)."""
    t_start = time.time()
    listing = list_all_inits()
    index = index_inits(listing, 0)
    path = CELLS_PATH if cells else BACKFILL_PATH
    existing, seen = load_existing(path)
    done_inits = {r["init_time"] for r in existing}
    done = skipped = 0
    missing, failed = [], []
    slowest = 0.0
    for d in backfill_dates(start, end):
        if d not in index:
            missing.append(d)
            continue
        base, name = index[d]
        init_iso = f"{d.isoformat()}T00"
        plan = plan_days(d, 0, days)
        if cells:
            plan = [] if init_iso in done_inits else plan
        else:
            plan = todo_days(plan, seen, init_iso)
        if not plan:
            skipped += 1
            continue
        elapsed = (time.time() - t_start) / 60.0
        if elapsed + max(slowest, 1.0) * 1.3 > max_minutes:
            print(f"časovna meja: ustavljam pred {d} (porabljeno {elapsed:.0f} min, najdaljši tek {slowest:.1f} min)")
            break
        t0 = time.time()
        try:
            ds = open_init(name, base)
            rows = read_cells(ds, plan) if cells else read_init(ds, plan, lite)
        except Exception as e:
            failed.append(f"{d}: {type(e).__name__}: {str(e)[:100]}")
            print(f"  {d}: NAPAKA {failed[-1]}")
            continue
        for r in rows:
            r.update({"issued_at": d.isoformat(), "init_time": init_iso})
            seen.add((r["model"], r["lead_days"], r["valid_at"], init_iso))
        existing += rows
        dt = (time.time() - t0) / 60.0
        slowest = max(slowest, dt)
        done += 1
        if not rows:
            failed.append(f"{d}: ni vrednosti")
            continue
        d1 = next((r for r in rows if r["lead_days"] == "1"), rows[0])
        print(f"  {name} ({base.split('/')[-1]}): {len(rows)} vrstic, D+{d1['lead_days']} Tmax {d1['tmax_c']} Tmin {d1['tmin_c']}"
              f" pad. {d1['precip_mm']} mm; {dt:.1f} min")
        if not dry_run:
            save_rows(existing, path)
    print(f"\nzapisanih tekov {done}, že prej zapisanih {skipped}, brez mape {len(missing)}, napak {len(failed)}")
    if missing:
        print("  brez teka 00 UTC: " + ", ".join(str(x) for x in missing[:20]) + (" …" if len(missing) > 20 else ""))
    for f in failed[:10]:
        print("  " + f)
    if dry_run:
        print("--dry-run: nič ni zapisano")
    return 1 if failed and not done else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--init-hour", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--lite", action="store_true", help="brez p10/p90 (trikrat manj branja)")
    ap.add_argument("--cells", action="store_true", help="diagnostika: mreža 5 × 5 celic v data/wn3-cells.csv")
    ap.add_argument("--max-minutes", type=float, default=50.0)
    a = ap.parse_args()
    try:
        workers = int(os.environ.get("WN3_WORKERS", "16"))
        try:
            import dask
            dask.config.set(scheduler="threads", num_workers=workers)
        except ImportError:
            pass
        if a.probe:
            return probe()
        if a.backfill:
            if not (a.date_from and a.date_to):
                print("--backfill potrebuje --from in --to (YYYY-MM-DD)", file=sys.stderr)
                return 2
            d0 = datetime.date.fromisoformat(a.date_from)
            d1 = datetime.date.fromisoformat(a.date_to)
            if d1 < d0 or not 1 <= a.days <= 15:
                print("--to mora biti ≥ --from, --days 1–15", file=sys.stderr)
                return 2
            return backfill(d0, d1, a.days, a.lite, a.max_minutes, a.dry_run, a.cells)
        if not 1 <= a.days <= 14:
            print("--days mora biti 1–14", file=sys.stderr)
            return 2
        return log(a.days, a.init_hour, a.dry_run)
    except Exception as e:  # dostop zavrnjen, omrežje, struktura: jasno sporočilo in izhod 1 (brez ključa v izpisu)
        print(f"NAPAKA: {type(e).__name__}: {str(e)[:400]}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
