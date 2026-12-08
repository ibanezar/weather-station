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

# --lite: brez kvantilov sta polji prazni
al = W.aggregate_day([1.0, 3.0], None, None, [0.0, 0.1])
check(al["tmax_p90_c"] == "" and al["tmin_p10_c"] == "" and al["tmax_c"] == 3.0, f"aggregate_day --lite: {al}")

# backfill: datumi, indeks map po datumu (najvišji idx, ura 00), preskok zapisanih dni
bd = W.backfill_dates(datetime.date(2026, 9, 1), datetime.date(2026, 9, 3))
check(bd == [datetime.date(2026, 9, d) for d in (1, 2, 3)], f"backfill_dates: {bd}")
check(W.backfill_dates(datetime.date(2026, 9, 3), datetime.date(2026, 9, 1)) == [], "backfill_dates: prazno ob obrnjenem obsegu")
lst = {"z/2024_to_2025": ["20251231_00hr_01_preds", "20251231_03hr_01_preds"],
       "z/2026_to_present": ["20260101_00hr_01_preds", "20260101_00hr_02_preds", "20260101_01hr_01_preds", "junk"]}
ix = W.index_inits(lst, 0)
check(ix[datetime.date(2025, 12, 31)] == ("z/2024_to_2025", "20251231_00hr_01_preds"), f"index_inits arhiv: {ix}")
check(ix[datetime.date(2026, 1, 1)] == ("z/2026_to_present", "20260101_00hr_02_preds"), "index_inits: najvišji idx")
check(len(ix) == 2, "index_inits: samo teki ob 00 UTC")
pl = W.plan_days(datetime.date(2026, 11, 30), 0, 3)
seen1 = {(W.MODEL, "1", "2026-12-01", "2026-11-30T00")}
check([p[0] for p in W.todo_days(pl, seen1, "2026-11-30T00")] == [2, 3], "todo_days preskoči zapisan D+1")
check([p[0] for p in W.todo_days(pl, seen1, "2026-11-29T00")] == [1, 2, 3], "todo_days: drug tek ni zapisan")
check(W.RELEASE_DATE == datetime.date(2026, 9, 3), "RELEASE_DATE = izid WN3")
check(W.BACKFILL_PATH != W.OUT_PATH, "backfill gre v ločeno datoteko od dnevnika naprej")

# mreža celic: ime, razčlenitev, okno indeksov
check(W.cell_model(46.35, 14.9) == "wn3_cell_46.35_14.90", "cell_model")
check(W.cell_model(46.35, 359.95) == "wn3_cell_46.35_-0.05", "cell_model: dolžina 0–360 → −180..180")
check(W.parse_cell_model("wn3_cell_46.35_14.90") == (46.35, 14.9), "parse_cell_model")
check(W.parse_cell_model(W.MODEL) is None, "parse_cell_model: glavni model ni celica")
grid = [46.20 + 0.05 * i for i in range(7)]
check(W.window(grid, 46.3258, 2) == [1, 2, 3, 4, 5], f"window 5 celic: {W.window(grid, 46.3258, 2)}")
check(W.window(grid, 46.19, 2) == [0, 1, 2], "window na robu")
check(W.CELLS_PATH not in (W.OUT_PATH, W.BACKFILL_PATH), "celice v ločeni datoteki")

# committana datoteka ima pravilno glavo
here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "wn3-forward-log.csv")
check(os.path.exists(here), "data/wn3-forward-log.csv obstaja (git add v workflowu)")
if os.path.exists(here):
    check(open(here, encoding="utf-8").readline().strip().split(",") == W.FIELDS, "committana CSV ima glavo FIELDS")

# nobenih notranjih meritev
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log_wn3.py"), encoding="utf-8").read().lower()
check("indoor" not in src and "tempinf" not in src, "skript ne omenja notranjih meritev")

print(f"\n{'OK' if not FAILS else 'NAPAKE: ' + str(len(FAILS))}")
sys.exit(1 if FAILS else 0)
