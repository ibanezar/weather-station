#!/usr/bin/env python3
"""tools/test_wn3_log.py — čista logika log_wn3.py (brez omrežja): imena map, izbira teka, lokalni dnevi, agregacija, CSV."""
import datetime
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import log_wn3 as W  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("  ✗", msg)


# imena map
check(W.parse_init("20260826_00hr_01_preds") == (datetime.date(2026, 8, 26), 0, 1), "parse_init osnovno")
check(W.parse_init("20260826_00hr_preds") is None, "parse_init brez idx")
check(W.parse_init("foo") is None, "parse_init neznano")
names = ["20261128_00hr_01_preds", "20261129_00hr_01_preds", "20261129_06hr_01_preds", "20261130_00hr_01_preds",
         "20261130_00hr_02_preds", "junk"]
check(W.pick_init(names, 0)[0] == "20261130_00hr_02_preds", "pick_init: najnovejši datum, najvišji idx")
check(W.pick_init(names, 6)[0] == "20261129_06hr_01_preds", "pick_init: ura 06")
check(W.pick_init(names, 0, on_or_before=datetime.date(2026, 11, 29))[0] == "20261129_00hr_01_preds", "pick_init: on_or_before")
check(W.pick_init(names, 12) is None, "pick_init: brez ure 12")

# vrstni red map: najnovejša prva; pick_init = prva
r = W.rank_inits(names, 0)
check([x[0] for x in r] == ["20261130_00hr_02_preds", "20261130_00hr_01_preds", "20261129_00hr_01_preds",
                            "20261128_00hr_01_preds"], f"rank_inits vrstni red: {[x[0] for x in r]}")
check(W.pick_init(names, 0) == r[0], "pick_init je prvi iz rank_inits")
check(W.rank_inits(names, 12) == [], "rank_inits brez ure 12")
check([x[0] for x in W.rank_inits(names, 0, datetime.date(2026, 11, 29))][0] == "20261129_00hr_01_preds", "rank_inits on_or_before")

# kandidati po imenu, ko izpis map ni dovoljen
cn = W.candidate_names(datetime.date(2026, 11, 30), 0, days_back=1, idxs=(1, 2))
check(cn == ["20261130_00hr_01_preds", "20261130_00hr_02_preds", "20261129_00hr_01_preds", "20261129_00hr_02_preds"],
      f"candidate_names: {cn}")
check(all(W.parse_init(n) for n in cn), "vsak kandidat je veljavno ime teka")
check(W.parse_init(W.DOC_EXAMPLE) == (datetime.date(2026, 8, 26), 0, 1), "DOC_EXAMPLE je veljavno ime")

# lokalni dnevi
check(len(W.local_day_hours(datetime.date(2026, 11, 30))) == 24, "navaden dan = 24 ur")
check(len(W.local_day_hours(datetime.date(2027, 3, 28))) == 23, "pomladanska menjava = 23 ur")
check(len(W.local_day_hours(datetime.date(2026, 10, 25))) == 25, "jesenska menjava = 25 ur")
h = W.local_day_hours(datetime.date(2026, 11, 30))
check(h[0] == datetime.datetime(2026, 11, 29, 23), "zimski lokalni dan se začne 23 UTC prejšnji dan")
check(h[-1] == datetime.datetime(2026, 11, 30, 22), "in konča 22 UTC")

# načrt: init 00 UTC 30. 11. -> jutri (1. 12.) = leads 23..46
plan = W.plan_days(datetime.date(2026, 11, 30), 0, 2)
check([p[0] for p in plan] == [1, 2], "plan: D+1 in D+2")
check(plan[0][2][0][1] == 23 and plan[0][2][-1][1] == 46, "plan D+1: vodilne ure 23..46 (lokalna polnoč = 23 UTC)")
check(plan[1][2][0][1] == 47 and plan[1][2][-1][1] == 70, "plan D+2: 47..70")
check(len(plan[0][2]) == 24, "plan D+1: 24 ur")
# nepopoln dan zunaj dosega
p360 = W.plan_days(datetime.date(2026, 11, 30), 0, 20)
check(max(p[0] for p in p360) < 20, "dan, ki preseže 360 h, ni v načrtu")
check(all(len(p[2]) >= 23 for p in p360), "samo popolni dnevi")
# init 12 UTC: jutri se začne pri 11 h
plan12 = W.plan_days(datetime.date(2026, 11, 30), 12, 1)
check(plan12[0][2][0][1] == 11, "init 12 UTC: D+1 se začne pri vodilni uri 11")

# agregacija
a = W.aggregate_day([1.04, 5.0, 3.0], [0.0, 2.0, -1.26], [2.0, 8.04, 4.0], [0.0, 0.14, 0.2])
check(a == {"tmax_c": 5.0, "tmin_c": 1.0, "tmax_p90_c": 8.0, "tmin_p10_c": -1.3, "precip_mm": 0.3}, f"aggregate_day: {a}")
check(abs(W.k_to_c(273.15)) < 1e-9, "K v °C")

# CSV: zapis, branje, dedup ključ
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "x", "log.csv")
    rows = [{"model": W.MODEL, "lead_days": "2", "valid_at": "2026-12-02", "issued_at": "2026-11-30", "init_time": "2026-11-30T00",
             "tmax_c": "5.0", "tmin_c": "1.0", "tmax_p90_c": "8.0", "tmin_p10_c": "-1.3", "precip_mm": "0.3",
             "grid_lat": "46.350", "grid_lon": "14.900"},
            {"model": W.MODEL, "lead_days": "1", "valid_at": "2026-12-01", "issued_at": "2026-11-30", "init_time": "2026-11-30T00",
             "tmax_c": "4.0", "tmin_c": "0.0", "tmax_p90_c": "7.0", "tmin_p10_c": "-2.0", "precip_mm": "0.0",
             "grid_lat": "46.350", "grid_lon": "14.900"}]
    W.save_rows(rows, p)
    back, seen = W.load_existing(p)
    check(len(back) == 2, "CSV: 2 vrstici")
    check([r["lead_days"] for r in back] == ["1", "2"], "CSV: urejeno po lead_days")
    check((W.MODEL, "1", "2026-12-01", "2026-11-30T00") in seen, "CSV: ključ za dedup")
    check(open(p, encoding="utf-8").readline().strip().split(",") == W.FIELDS, "CSV: glava = FIELDS")

# committana datoteka ima pravilno glavo
here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "wn3-forward-log.csv")
check(os.path.exists(here), "data/wn3-forward-log.csv obstaja (git add v workflowu)")
if os.path.exists(here):
    check(open(here, encoding="utf-8").readline().strip().split(",") == W.FIELDS, "committana CSV ima glavo FIELDS")

# backfill: razpon datumov
import datetime as _dt
check(W.date_range(_dt.date(2026, 12, 1), _dt.date(2026, 12, 3)) == [_dt.date(2026, 12, 1), _dt.date(2026, 12, 2), _dt.date(2026, 12, 3)],
      "date_range vključuje oba konca")
check(W.date_range(_dt.date(2026, 12, 3), _dt.date(2026, 12, 1)) == [], "date_range: start > end je prazno")

# celica 0,05°: pravilo (najbližje vozlišče do 100 m nad postajo) na shranjenih višinah da CELL_0P05
import json  # noqa: E402
_el = json.load(open(W.ELEV_PATH, encoding="utf-8"))["celice"]
check(W.pick_cell(_el) == W.CELL_0P05, f"pick_cell na data/wn3-cells-elev.json = CELL_0P05: {W.pick_cell(_el)}")
check(W.CELL_0P05 != (46.35, 14.90), "celica ni vozlišče na pobočju (46,35 / 14,90, ~955 m)")
check(W.pick_cell({"46.35_14.90": 955, "46.30_14.90": 413, "46.35_14.95": 383}) == (46.30, 14.90), "pick_cell: višina izloči bližje vozlišče")
check(W.pick_cell({"46.35_14.90": 955}) is None, "pick_cell: brez primernega vozlišča None")
check(W.RELEASE_DATE == datetime.date(2026, 9, 3), "RELEASE_DATE = izid WN3")
if os.path.exists(os.path.join(os.path.dirname(W.OUT_PATH), "wn3-forward-log.csv")):
    import csv as _csv  # noqa: E402
    _bad = [r for r in _csv.DictReader(open(W.OUT_PATH, encoding="utf-8")) if r["grid_lat"] and
            (abs(float(r["grid_lat"]) - W.CELL_0P05[0]) > 0.01 or abs(float(r["grid_lon"]) - W.CELL_0P05[1]) > 0.01)]
    check(not _bad, f"dnevnik nima vrstic z drugo celico ({len(_bad)})")

# vzporedni backfill: knjižnice se naložijo v glavni niti pred ThreadPoolExecutor (tekma ob uvozu dask, 8. 12. 2026)
_bsrc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log_wn3.py"), encoding="utf-8").read()
_bf = _bsrc[_bsrc.index("def backfill("):]
check("preload_libs()" in _bf and _bf.index("preload_libs()") < _bf.index("ThreadPoolExecutor(max_workers"),
      "backfill pokliče preload_libs() pred zagonom niti")

import csv as _csv  # noqa: E402

# pogoji Googla: v javni CSV gredo samo dnevi, ki so se končali (realni podatki se nespremenjeni ne smejo deliti)
_rows = [{"valid_at": "2026-12-07"}, {"valid_at": "2026-12-08"}, {"valid_at": "2026-12-09"}]
check([r["valid_at"] for r in W.drop_realtime(_rows, datetime.date(2026, 12, 8))] == ["2026-12-07"], "drop_realtime: danes in naprej ne")
with tempfile.TemporaryDirectory() as _d:
    _p = os.path.join(_d, "x.csv")
    _r = dict(rows[0]); _r["valid_at"] = "2099-01-01"
    W.save_rows(rows + [_r], _p, today=datetime.date(2026, 12, 8))
    check(all(r["valid_at"] < "2026-12-08" for r in W.load_existing(_p)[0]), "save_rows ne zapiše prihodnjih dni")
_s, _e = W.delayed_window(datetime.date(2026, 12, 8), 3)
check(_e == datetime.date(2026, 12, 4) and _s < _e, f"delayed_window: zadnji tek 4. 12. (D+3 = 7. 12.): {_s} … {_e}")
for _k, _day, _hrs in W.plan_days(_e, 0, 3):
    check(_day < datetime.date(2026, 12, 8), f"zadnji tek okna: dan {_day} je že mimo")
if os.path.exists(W.OUT_PATH):
    _future = [r for r in _csv.DictReader(open(W.OUT_PATH, encoding="utf-8")) if r["valid_at"] >= W.local_today().isoformat()]
    check(not _future, f"committani dnevnik nima dni od danes naprej ({len(_future)})")
_gen = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "generate_test_napovedi_page.py"), encoding="utf-8").read()
check("Google LLC" in _gen and "creativecommons.org/licenses/by/4.0" in _gen, "test-napovedi: navedba © Google LLC in CC BY 4.0 za WN3")

# tabela AI na /test-napovedi/: teki pred izidom ne gredo v primerjavo (ista meja kot RELEASE_DATE)
import compute_forecast_test_metrics as _M  # noqa: E402
check(_M.WN3_RELEASE == W.RELEASE_DATE.isoformat() and _M.WN3_MODEL == W.MODEL,
      "compute_forecast_test_metrics: WN3_RELEASE/WN3_MODEL = log_wn3.RELEASE_DATE/MODEL")
check(all(r["issued_at"] >= _M.WN3_RELEASE for rs in _M.load_forecasts().values() for r in rs if r["model"] == _M.WN3_MODEL),
      "load_forecasts izpusti teke WN3 pred izidom")

# zastavica javnega prikaza napovedi naprej (Filip 8. 12. 2026: privzeto vklopljena; neznana vrednost = izklop)
check(W.public_forecast({}) is True, "public_forecast: brez spremenljivke = privzeto vklopljeno")
check(W.public_forecast({"WN3_PUBLIC_FORECAST": " "}) is True, "public_forecast: prazna (neobstoječa vars v Actions) = privzeto")
check(W.public_forecast({"WN3_PUBLIC_FORECAST": "false"}) is False, "public_forecast: false")
check(W.public_forecast({"WN3_PUBLIC_FORECAST": "TRUE"}) is True, "public_forecast: TRUE")
check(W.public_forecast({"WN3_PUBLIC_FORECAST": "morda"}) is False, "public_forecast: neznano = izklop")
import generate_weathernext_page as GP  # noqa: E402
_f = {"init": "2026-12-08T00:00Z", "hourly": {"t": [1.0]}}
_now = datetime.datetime(2026, 12, 8, 12, tzinfo=datetime.timezone.utc)
_old = os.environ.get("WN3_PUBLIC_FORECAST")
os.environ["WN3_PUBLIC_FORECAST"] = "false"
check(GP.forward_ok(_f, _now) is False, "stran: ob WN3_PUBLIC_FORECAST=false napovedi naprej ni")
os.environ["WN3_PUBLIC_FORECAST"] = "true"
check(GP.forward_ok(_f, _now) is True, "stran: ob vklopu je sveža napoved naprej prikazana")
if _old is None:
    os.environ.pop("WN3_PUBLIC_FORECAST")
else:
    os.environ["WN3_PUBLIC_FORECAST"] = _old
for _fn in ("fetch_wn3_page.py", "generate_weathernext_cards.py"):
    _s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), _fn), encoding="utf-8").read()
    check("public_forecast()" in _s, f"{_fn} spoštuje WN3_PUBLIC_FORECAST")
_wf = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "wn3-log.yml"),
           encoding="utf-8").read()
check("WN3_PUBLIC_FORECAST: ${{ vars.WN3_PUBLIC_FORECAST" in _wf, "wn3-log.yml poda WN3_PUBLIC_FORECAST")

# nobenih notranjih meritev
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log_wn3.py"), encoding="utf-8").read().lower()
check("indoor" not in src and "tempinf" not in src, "skript ne omenja notranjih meritev")

print(f"\n{'OK' if not FAILS else 'NAPAKE: ' + str(len(FAILS))}")
sys.exit(1 if FAILS else 0)
