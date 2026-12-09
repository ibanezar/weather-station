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
  python3 tools/log_wn3.py [--days 3] [--init-hour 0] [--dry-run]   # dnevni zajem z zamikom (teki, ki so v celoti mimo)
  python3 tools/log_wn3.py --backfill-from 2026-09-01 [--backfill-to 2026-12-06] [--days 3]   # za nazaj iz arhiva zbirke
  python3 tools/log_wn3.py --hourly [--backfill-from 2026-07-01]   # URNI dnevnik (ocena po vodilnih urah), z zamikom 6 dni

Urni dnevnik (`data/wn3-hourly-log.csv`, 9. 12. 2026): temperatura v celici Rečice (0,05°, ensemblsko povprečje + p10/p90) za
VSAKO uro vodilnih časov 1–24, vsake 3 h do 72 in vsakih 6 h do 120, iz tekov 00/06/12/18 UTC. Namen: ocena po vodilnih časih
v URAH (+6 … +120 h) proti urnim meritvam IREICA1 (tools/ai/eval_wn3_hourly.py); dnevni dnevnik tega ne omogoča. Tudi tu samo z
zamikom: tek se zapiše šele, ko je njegova zadnja vodilna ura (120 h) že mimo (Googlovi pogoji: realni podatki se ne delijo javno).
Samo temperatura (padavine in veter v urah ne gredo v dnevnik). Notranjih meritev ni.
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

LAT, LON = 46.325779, 14.921137       # IREICA1, Rečica ob Savinji (isto kot build_forecast_archive.py)
STATION_ELEV_M = 366
# Celica 0,05° (»station head«) za Rečico NI najbližje vozlišče (8. 12. 2026): Rečica leži skoraj na sredini med vozliščema
# 46,30 in 46,35, najbližje (46,35 / 14,90) je na pobočju (~955 m po DEM) in je dalo Tmax ~3,5 °C prenizek. Pravilo, izbrano
# vnaprej in ne po rezultatu: najbližje vozlišče z višino DEM največ CELL_MAX_ABOVE_M nad postajo (`pick_cell`, višine v
# data/wn3-cells-elev.json). Diagnostika 25 celic: docs/analiza-wn3.md. Padavine (0,1°) ostanejo na najbližjem vozlišču.
CELL_MAX_ABOVE_M = 100
ELEV_PATH = os.path.join(ROOT, "data", "wn3-cells-elev.json")
CELL_0P05 = (46.30, 14.90)            # = pick_cell(…) z višinami iz ELEV_PATH; test_wn3_log.py preverja enakost
RELEASE_DATE = datetime.date(2026, 9, 3)   # izid WN3; teki pred tem so naknadno izračunani (lahko učno obdobje)
TZ = "Europe/Ljubljana"
MODEL = "wn3_station_head"
BUCKET = "weathernext3_statistics_spatial"
BASE = "weathernext_3_0_0_statistics/zarr/2026_to_present"
ARCHIVE_PATH = os.path.join(ROOT, "data", "wn3-archive.csv")   # teki PRED izidom (2024 … 2026-09-02), ločeno od dnevnika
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


# Javni prikaz realnih podatkov (napoved za danes in naprej). Filip je 8. 12. 2026 odločil, da napoved naprej na /weathernext/
# ostane (docs/wn3-pogoji.md), zato je privzeto vklopljeno. Izklop brez spremembe kode: repozitorijska spremenljivka
# WN3_PUBLIC_FORECAST=false (Settings → Secrets and variables → Actions → Variables); wn3-log.yml jo poda skriptam.
# Spoštujejo jo fetch_wn3_page.py (ne prebere in ne ohrani `forward`), generate_weathernext_page.py (`forward_ok`) in
# generate_weathernext_cards.py (kartic z napovedjo ne izriše). Dnevnik in semafor sta vedno samo pretekla (CC BY 4.0).
PUBLIC_FORECAST_DEFAULT = True


def public_forecast(env=None):
    """True, če sme realna napoved WN3 na javno stran. Neznana vrednost šteje za izklop (strožje)."""
    v = (os.environ if env is None else env).get("WN3_PUBLIC_FORECAST")
    if v is None or not v.strip():
        return PUBLIC_FORECAST_DEFAULT
    return v.strip().lower() in ("true", "1", "da", "yes")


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
    """Dnevni povzetek iz urnih serij popolnega dne (seznami enake dolžine)."""
    return {
        "tmax_c": round(max(temp_mean_c), 1),
        "tmin_c": round(min(temp_mean_c), 1),
        "tmax_p90_c": round(max(temp_p90_c), 1),
        "tmin_p10_c": round(min(temp_p10_c), 1),
        "precip_mm": round(sum(precip_mm), 1),
    }


def pick_cell(elev, lat=LAT, lon=LON, station_m=STATION_ELEV_M, max_above=CELL_MAX_ABOVE_M):
    """Najbližje vozlišče {"46.30_14.90": višina_m} z višino ≤ postaja + max_above; vrne (lat, lon) ali None."""
    best = None
    for key, h in elev.items():
        if h is None or h > station_m + max_above:
            continue
        a, b = (float(x) for x in key.split("_"))
        d = ((a - lat) ** 2 + (b - lon) ** 2) ** 0.5
        if best is None or d < best[0]:
            best = (d, a, b)
    return (best[1], best[2]) if best else None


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


def local_today(tz=TZ):
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo(tz)).date()


def drop_realtime(rows, today):
    """Samo vrstice za lokalne dneve, ki so se KONČALI (valid_at < današnji lokalni datum). Pogoji Googla (8. 12. 2026):
    podatki, ki se nanašajo na čas pred manj kot 1 uro ali na prihodnost, so »Real-Time Experimental Data« in se nespremenjeni
    ne smejo javno deliti; starejši so CC BY 4.0. Repozitorij je javen, zato napoved za danes ali naprej ne gre v CSV."""
    t = today.isoformat()
    return [r for r in rows if r["valid_at"] < t]


def save_rows(rows, path=OUT_PATH, today=None):
    rows = drop_realtime(rows, today or local_today())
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
    """Imena podmap (zadnji segment) pod `prefix`."""
    import obstore
    res = obstore.list_with_delimiter(make_store(prefix))
    return [str(p).rstrip("/").split("/")[-1] for p in res["common_prefixes"]]


def list_inits():
    """Imena map tekov v `2026_to_present` (zadnji segment)."""
    import obstore
    store = make_store(BASE)
    res = obstore.list_with_delimiter(store)
    names = []
    for p in res["common_prefixes"]:
        names.append(str(p).rstrip("/").split("/")[-1])
    return names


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


def open_init(name):
    import xarray as xr
    import zarr
    store = make_store(f"{BASE}/{name}/predictions.zarr")
    return xr.open_zarr(zarr.storage.ObjectStore(store), chunks={})


def point(ds, var, lat_dim, lon_dim, leads):
    """Vrednosti spremenljivke v najbližji celici za dane vodilne ure; vrne (np.array, grid_lat, grid_lon)."""
    import numpy as np
    lat, lon = CELL_0P05 if lat_dim == "lat_0p05" else (LAT, LON)
    da = ds[var].sel({lat_dim: lat, lon_dim: lon % 360}, method="nearest")
    g_lat, g_lon = float(da[lat_dim]), float(da[lon_dim])
    if lat_dim == "lat_0p05" and (abs(g_lat - CELL_0P05[0]) > 0.01 or abs(g_lon - CELL_0P05[1] % 360) > 0.01):
        raise RuntimeError(f"{var}: izbrana celica ({g_lat}, {g_lon}) ni {CELL_0P05}")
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

def probe():
    import numpy as np
    print(f"WN3 probe: {BUCKET}/{BASE}")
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
    print("\narhiv pred 2026:")
    for root in ARCHIVE_ROOTS:
        try:
            for n in list_dirs(f"weathernext_3_0_0_statistics/zarr/{root}"):
                describe_archive(f"weathernext_3_0_0_statistics/zarr/{root}/{n}")
        except Exception as e:  # noqa: BLE001
            print(f"  {root}: {type(e).__name__}: {str(e)[:160]}")
    print("OK: dostop deluje")
    return 0


def delayed_window(today, days, lookback=10):
    """Teki, katerih VSI dnevi D+1..D+days so se že končali: od today−lookback do today−(days+1). Googlov arhiv hrani teke
    (2026_to_present), zato jih ni treba brati sproti; brani z zamikom so CC BY 4.0, ne realni podatki."""
    return today - datetime.timedelta(days=lookback), today - datetime.timedelta(days=days + 1)


def log(days, init_hour, dry_run):
    """Dnevni zajem z zamikom (8. 12. 2026): prebere teke, ki so v celoti mimo, prek backfilla (ponovni zagon je varen)."""
    start, end = delayed_window(local_today(), days)
    print(f"zajem z zamikom: teki {start} … {end} (vsi dnevi D+1..D+{days} že mimo)")
    if dry_run:
        print("--dry-run: nič ni zapisano")
        return 0
    return backfill(start, end, days, init_hour)


def date_range(start, end):
    """Datumi od `start` do `end` vključno (date objekti); prazno, če je start > end."""
    n = (end - start).days
    return [start + datetime.timedelta(days=i) for i in range(n + 1)]


def preload_libs():
    """Uvozi dask/xarray/zarr v glavni niti PRED vzporednim branjem. Brez tega niti hkrati uvažajo dask in ena dobi
    »cannot import name 'annotate' from partially initialized module 'dask.base'« (8. 12. 2026: 2. in 3. 9. izpadla)."""
    import dask  # noqa: F401
    import dask.array  # noqa: F401
    import dask.base  # noqa: F401
    import xarray  # noqa: F401
    import zarr  # noqa: F401


ARCHIVE_ROOTS = ("2024", "2025")   # arhiv pred 2026: en zarr za več tekov (6hr_inits.zarr, interim_inits.zarr)


def describe_archive(prefix):
    """Diagnostika arhiva (en zarr za več tekov): dimenzije, koordinate tekov, kosi, vrednost v celici Rečice."""
    import numpy as np
    import xarray as xr
    import zarr
    try:
        ds = xr.open_zarr(zarr.storage.ObjectStore(make_store(prefix)), chunks={})
    except Exception as e:  # noqa: BLE001
        print(f"  {prefix}: NE ({type(e).__name__}: {str(e)[:200]})")
        return
    print(f"  {prefix}: dimenzije {dict(ds.sizes)}, spremenljivk {len(ds.data_vars)}")
    for c in ds.coords:
        v = ds[c].values
        if v.ndim == 1 and v.size and c not in ("lat_0p05", "lon_0p05", "lat_0p1", "lon_0p1"):
            print(f"    koord. {c}: {v.size} vrednosti, {v[0]} … {v[-1]}; prvih 5: {list(v[:5])}")
    var = TEMP_VARS["mean"]
    if var not in ds.data_vars:
        print(f"    {var}: MANJKA; spremenljivke: {sorted(ds.data_vars)[:15]}")
        return
    da = ds[var]
    print(f"    {var}: dims={tuple(da.dims)}, chunks={da.encoding.get('chunks')}")
    try:
        sel = da.sel({"lat_0p05": CELL_0P05[0], "lon_0p05": CELL_0P05[1] % 360}, method="nearest")
        idx = {d: 0 for d in sel.dims if d != "lead_time"}
        t0 = time.time()
        x = float(sel.isel(idx).sel(lead_time=np.timedelta64(24, "h")).load().values)
        print(f"    prvi tek, lead 24 h, celica {CELL_0P05}: {k_to_c(x):.2f} °C; branje {time.time() - t0:.1f} s")
    except Exception as e:  # noqa: BLE001
        print(f"    branje: {type(e).__name__}: {str(e)[:200]}")


_ARCHIVE_DS = {}


def archive_store(year):
    """Letni arhiv (2024, 2025): en zarr za vse teke ob 00/06/12/18 UTC (`6hr_inits.zarr`, dimenzija init_time)."""
    return f"weathernext_3_0_0_statistics/zarr/{year}/6hr_inits.zarr"


def open_archive_init(d, hour=0):
    """Tek `d hour` UTC iz letnega arhiva kot ds z dimenzijami (lead_time, lat, lon), enako kot open_init za 2026."""
    import numpy as np
    import xarray as xr
    import zarr
    if d.year not in _ARCHIVE_DS:
        _ARCHIVE_DS[d.year] = xr.open_zarr(zarr.storage.ObjectStore(make_store(archive_store(d.year))), chunks={})
    ds = _ARCHIVE_DS[d.year]
    t = np.datetime64(f"{d.isoformat()}T{hour:02d}:00:00")
    if t not in ds["init_time"].values:
        raise KeyError(f"tek {t} ni v {archive_store(d.year)}")
    return ds.sel(init_time=t)


def backfill(start, end, days, init_hour=0, workers=3, path=OUT_PATH, max_minutes=None, step=1):
    """Za nazaj (8. 12. 2026): iz arhiva zbirke vzame tek `init_hour` UTC vsakega dne med `start` in `end` in doda manjkajoče
    vrstice. Že zapisane (isti model, vodilni čas, veljavni dan, tek) preskoči, zato je ponovni zagon varen. Dan brez popolnega
    teka se izpusti in izpiše. Datoteka se zapiše na koncu in po vsakih 20 dnevih (prekinitev ne izgubi vsega).
    `step` > 1 vzame vsak step-ti dan od `start` (vzorec za oceno arhiva: branje dneva traja ~2,5 min)."""
    from concurrent.futures import ThreadPoolExecutor
    try:
        names = list_inits()
    except Exception as e:  # noqa: BLE001  račun lahko bere znane poti, ne pa izpisuje bucketa
        print(f"izpis map ni uspel ({type(e).__name__}); poskušam po imenih", file=sys.stderr)
        names = []
    t_start = time.time()
    existing, seen = load_existing(path)
    rows = list(existing)
    preload_libs()

    def one(d):
        cands = [n for n, dd, _h, _i in rank_inits(names, init_hour) if dd == d] or \
                [f"{d.strftime('%Y%m%d')}_{init_hour:02d}hr_{i:02d}_preds" for i in (3, 2, 1)]
        init_iso = f"{d.isoformat()}T{init_hour:02d}"
        plan = plan_days(d, init_hour, days)
        todo = [p for p in plan if (MODEL, str(p[0]), p[1].isoformat(), init_iso) not in seen]
        if not todo:
            return d, [], "že zapisano"
        last = "ni mape"
        if d.year < 2026:
            cands = [f"arhiv {d.year}"]
        for name in cands:
            try:
                ds = open_archive_init(d, init_hour) if d.year < 2026 else open_init(name)
                if not is_complete(ds):
                    last = f"{name}: nepopoln"
                    continue
                out = []
                for k, day, hours in todo:
                    leads = [h for _, h in hours]
                    t_mean, glat, glon = point(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05", leads)
                    t_p10, _, _ = point(ds, TEMP_VARS["p10"], "lat_0p05", "lon_0p05", leads)
                    t_p90, _, _ = point(ds, TEMP_VARS["p90"], "lat_0p05", "lon_0p05", leads)
                    pr, _, _ = point(ds, PRECIP_VAR, "lat_0p1", "lon_0p1", leads)
                    agg = aggregate_day([k_to_c(x) for x in t_mean], [k_to_c(x) for x in t_p10],
                                        [k_to_c(x) for x in t_p90], [float(x) * 1000.0 for x in pr])
                    row = {"model": MODEL, "lead_days": str(k), "valid_at": day.isoformat(), "issued_at": d.isoformat(),
                           "init_time": init_iso, "grid_lat": f"{glat:.3f}", "grid_lon": f"{glon:.3f}"}
                    row.update({kk: str(vv) for kk, vv in agg.items()})
                    out.append(row)
                return d, out, name
            except Exception as e:  # noqa: BLE001
                last = f"{name}: {type(e).__name__}: {str(e)[:100]}"
        return d, [], last

    dates = date_range(start, end)[::max(1, step)]
    done = 0
    added = 0
    for i in range(0, len(dates), 20):
        if max_minutes and (time.time() - t_start) / 60.0 > max_minutes:
            print(f"časovna meja {max_minutes} min: ustavljeno pred {dates[i]} (ponovni zagon nadaljuje)", flush=True)
            break
        chunk = dates[i:i + 20]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for d, out, info in ex.map(one, chunk):
                done += 1
                if out:
                    rows += out
                    added += len(out)
                    print(f"  {d}: +{len(out)} ({info})", flush=True)
                else:
                    print(f"  {d}: preskočeno ({info})", flush=True)
        save_rows(rows, path)
        print(f"-- {done}/{len(dates)} dni, zapisanih novih vrstic: {added}", flush=True)
    return 0


# ── urni dnevnik (9. 12. 2026) ───────────────────────────────────────────────────────────────────────────────

HOURLY_PATH = os.path.join(ROOT, "data", "wn3-hourly-log.csv")
HOURLY_FIELDS = ["model", "lead_h", "valid_at", "issued_at", "init_time", "temp_c", "temp_p10_c", "temp_p90_c"]
HOURLY_MODEL = "wn3_station_head_hourly"
HOURLY_LEADS = tuple(range(1, 25)) + tuple(range(27, 73, 3)) + tuple(range(78, 121, 6))   # 24 + 16 + 8 = 48 vodilnih ur
HOURLY_MAX_LEAD = HOURLY_LEADS[-1]
HOURLY_INIT_HOURS = (0, 6, 12, 18)    # vsi štirje imajo 360 h; kratki vodilni časi bi iz enega samega teka padli vedno na isto uro dneva
HOURLY_FIRST_DAY = datetime.date(2026, 7, 1)   # urne meritve IREICA1 so od 13. 7. 2026 (hourly-observations.csv)


def hourly_rows(init_date, init_hour, leads, t_mean_c, t_p10_c, t_p90_c):
    """Vrstice urnega dnevnika za en tek: valid_at je UTC ura veljavnosti (`YYYY-MM-DDTHH`), temperature v °C na 2 decimalki."""
    init_dt = datetime.datetime(init_date.year, init_date.month, init_date.day, init_hour)
    init_iso = f"{init_date.isoformat()}T{init_hour:02d}"
    rows = []
    for h, m, lo, hi in zip(leads, t_mean_c, t_p10_c, t_p90_c):
        valid = init_dt + datetime.timedelta(hours=h)
        rows.append({"model": HOURLY_MODEL, "lead_h": str(h), "valid_at": valid.strftime("%Y-%m-%dT%H"),
                     "issued_at": init_date.isoformat(), "init_time": init_iso,
                     "temp_c": f"{m:.2f}", "temp_p10_c": f"{lo:.2f}", "temp_p90_c": f"{hi:.2f}"})
    return rows


def hourly_window(today, lookback=14):
    """Teki, katerih VSE vodilne ure (do 120 h) so že mimo: zadnji tek ob 18 UTC dne today−6 doseže najpozneje
    today−1 18 UTC, kar je še pred lokalno polnočjo današnjega dne (tudi poleti)."""
    return today - datetime.timedelta(days=lookback), today - datetime.timedelta(days=HOURLY_MAX_LEAD // 24 + 1)


def valid_local_date(valid_at, tz=TZ):
    """Lokalni datum (ISO) veljavnosti `YYYY-MM-DDTHH` (UTC)."""
    from zoneinfo import ZoneInfo
    t = datetime.datetime.strptime(valid_at, "%Y-%m-%dT%H").replace(tzinfo=datetime.timezone.utc)
    return t.astimezone(ZoneInfo(tz)).date().isoformat()


def drop_realtime_hourly(rows, today):
    """Kot drop_realtime(): samo ure, ki so se po lokalnem datumu že končale (valid_at < današnji lokalni datum)."""
    t = today.isoformat()
    return [r for r in rows if valid_local_date(r["valid_at"]) < t]


def load_hourly(path=HOURLY_PATH):
    rows, inits = [], set()
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows.append(r)
                inits.add(r["init_time"])
    return rows, inits


def save_hourly(rows, path=HOURLY_PATH, today=None):
    rows = drop_realtime_hourly(rows, today or local_today())
    rows = sorted(rows, key=lambda r: (r["init_time"], int(r["lead_h"])))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HOURLY_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HOURLY_FIELDS})


def hourly_todo(start, end, inits, hours=HOURLY_INIT_HOURS):
    """Teki (datum, ura), ki jih urni dnevnik še nima (tek je zapisan celoten ali nič)."""
    return [(d, h) for d in date_range(start, end) for h in hours if f"{d.isoformat()}T{h:02d}" not in inits]


def hourly_one(d, hour, names):
    """Preberi en tek: vrne (vrstice, info). Nepopoln ali manjkajoč tek da prazen seznam in razlog."""
    cands = [n for n, dd, _h, _i in rank_inits(names, hour) if dd == d] or \
            [f"{d.strftime('%Y%m%d')}_{hour:02d}hr_{i:02d}_preds" for i in (3, 2, 1)]
    last = "ni mape"
    for name in cands:
        try:
            ds = open_init(name)
            if not is_complete(ds):
                last = f"{name}: nepopoln"
                continue
            t_mean, _, _ = point(ds, TEMP_VARS["mean"], "lat_0p05", "lon_0p05", HOURLY_LEADS)
            t_p10, _, _ = point(ds, TEMP_VARS["p10"], "lat_0p05", "lon_0p05", HOURLY_LEADS)
            t_p90, _, _ = point(ds, TEMP_VARS["p90"], "lat_0p05", "lon_0p05", HOURLY_LEADS)
            return hourly_rows(d, hour, HOURLY_LEADS, [k_to_c(x) for x in t_mean], [k_to_c(x) for x in t_p10],
                               [k_to_c(x) for x in t_p90]), name
        except Exception as e:  # noqa: BLE001
            last = f"{name}: {type(e).__name__}: {str(e)[:100]}"
    return [], last


def hourly_log(start, end, workers=3, path=HOURLY_PATH, max_minutes=None):
    """Urni dnevnik za teke 00/06/12/18 UTC med `start` in `end` (vključno); že zapisane preskoči (ponovni zagon je varen).
    Datoteka se zapiše po vsakih 12 tekih (prekinitev ne izgubi vsega)."""
    from concurrent.futures import ThreadPoolExecutor
    start = max(start, HOURLY_FIRST_DAY)
    try:
        names = list_inits()
    except Exception as e:  # noqa: BLE001
        print(f"izpis map ni uspel ({type(e).__name__}); poskušam po imenih", file=sys.stderr)
        names = []
    existing, inits = load_hourly(path)
    rows = list(existing)
    todo = hourly_todo(start, end, inits)
    print(f"urni dnevnik: teki {start} … {end}, za zapis {len(todo)} (že zapisanih {len(inits)})", flush=True)
    if not todo:
        return 0
    preload_libs()
    t_start = time.time()
    added = 0
    for i in range(0, len(todo), 12):
        if max_minutes and (time.time() - t_start) / 60.0 > max_minutes:
            print(f"časovna meja {max_minutes} min: ustavljeno (ponovni zagon nadaljuje)", flush=True)
            break
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for (d, h), (out, info) in zip(todo[i:i + 12], ex.map(lambda t: hourly_one(t[0], t[1], names), todo[i:i + 12])):
                if out:
                    rows += out
                    added += len(out)
                    print(f"  {d} {h:02d} UTC: +{len(out)} ({info})", flush=True)
                else:
                    print(f"  {d} {h:02d} UTC: preskočeno ({info})", flush=True)
        save_hourly(rows, path)
        print(f"-- zapisanih novih vrstic: {added}", flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--backfill-from", help="YYYY-MM-DD: za nazaj od tega dne (tek 00 UTC)")
    ap.add_argument("--backfill-to", help="YYYY-MM-DD: do tega dne vključno (privzeto včeraj)")
    ap.add_argument("--archive", action="store_true",
                    help="teki pred izidom (od 2024) v data/wn3-archive.csv namesto v dnevnik")
    ap.add_argument("--max-minutes", type=float, help="ustavi backfill pred to mejo (ponovni zagon nadaljuje)")
    ap.add_argument("--step", type=int, default=1, help="backfill: vsak N-ti dan (vzorec)")
    ap.add_argument("--workers", type=int, default=3, help="backfill: vzporedne niti (1–8)")
    ap.add_argument("--hourly", action="store_true",
                    help="urni dnevnik (data/wn3-hourly-log.csv): z zamikom 6 dni; skupaj z --backfill-from za nazaj")
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--init-hour", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    try:
        if a.probe:
            return probe()
        if a.hourly:
            if not 1 <= a.workers <= 8:
                print("--workers 1–8", file=sys.stderr)
                return 2
            w_start, w_end = hourly_window(local_today())
            if a.backfill_from:
                w_start = datetime.date.fromisoformat(a.backfill_from)
                if a.backfill_to:
                    w_end = min(w_end, datetime.date.fromisoformat(a.backfill_to))
            if a.dry_run:
                print(f"--dry-run: teki {w_start} … {w_end}, nič ni zapisano")
                return 0
            return hourly_log(w_start, w_end, workers=a.workers, max_minutes=a.max_minutes)
        if not 1 <= a.days <= 14:
            print("--days mora biti 1–14", file=sys.stderr)
            return 2
        if not 1 <= a.step <= 14 or not 1 <= a.workers <= 8:
            print("--step 1–14, --workers 1–8", file=sys.stderr)
            return 2
        if a.backfill_from:
            start = datetime.date.fromisoformat(a.backfill_from)
            end = (datetime.date.fromisoformat(a.backfill_to) if a.backfill_to
                   else datetime.datetime.now(datetime.timezone.utc).date() - datetime.timedelta(days=1))
            if a.archive:
                if start < datetime.date(2024, 1, 1) or end >= RELEASE_DATE or end < start:
                    print(f"--archive: od 2024-01-01 do dneva pred izidom ({RELEASE_DATE})", file=sys.stderr)
                    return 2
                return backfill(start, end, a.days, a.init_hour, workers=a.workers, path=ARCHIVE_PATH,
                                max_minutes=a.max_minutes, step=a.step)
            if start < datetime.date(2026, 1, 1) or end < start or (end - start).days > 400:
                print("--backfill-from/to: od 2026-01-01, največ 400 dni", file=sys.stderr)
                return 2
            return backfill(start, end, a.days, a.init_hour, workers=a.workers, max_minutes=a.max_minutes, step=a.step)
        return log(a.days, a.init_hour, a.dry_run)
    except Exception as e:  # dostop zavrnjen, omrežje, struktura: jasno sporočilo in izhod 1 (brez ključa v izpisu)
        print(f"NAPAKA: {type(e).__name__}: {str(e)[:400]}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
