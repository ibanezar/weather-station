#!/usr/bin/env python3
"""tools/test_wn3_semafor.py — WeatherNext 3 na semaforju /tocnost-napovedi/ (brez omrežja).

Preveri: iz dnevnika log_wn3.py gre na semafor samo D+1 iz teka 00 UTC od izida naprej; fill_wn3() doda WN3 samo
razrešenim dnevom, ki ga še nimajo, in ne spremeni ostalih virov; refresh_actuals() in backfill AIFS ga ne izgubita;
stran ima barvo, navedbo licence in oznako »eksperimentalno«.
"""
import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_forecasts as vf  # noqa: E402
import log_wn3 as W  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("  ✗", msg)


# meja izida in model sta ista kot v log_wn3.py
check(vf.WN3_RELEASE == W.RELEASE_DATE.isoformat(), "WN3_RELEASE = log_wn3.RELEASE_DATE")
check(vf.WN3_MODEL == W.MODEL, "WN3_MODEL = log_wn3.MODEL")

# ── load_wn3_d1 ──
rows = [
    # (model, lead, valid, issued, init, tmax, tmin, precip)
    ("wn3_station_head", "1", "2026-10-02", "2026-10-01", "2026-10-01T00", "15.0", "5.0", "1.2"),   # vzame
    ("wn3_station_head", "2", "2026-10-03", "2026-10-01", "2026-10-01T00", "16.0", "6.0", "0.0"),   # D+2: ne
    ("wn3_station_head", "1", "2026-10-03", "2026-10-02", "2026-10-02T06", "17.0", "7.0", "0.0"),   # tek 06: ne
    ("wn3_station_head", "1", "2026-09-03", "2026-09-02", "2026-09-02T00", "18.0", "8.0", "0.0"),   # pred izidom: ne
    ("wn3_station_head", "1", "2026-09-04", "2026-09-03", "2026-09-03T00", "19.0", "9.0", ""),      # dan izida: da
    ("drug_model", "1", "2026-10-05", "2026-10-04", "2026-10-04T00", "20.0", "10.0", "0.0"),         # drug model: ne
    ("wn3_station_head", "1", "2026-10-06", "2026-10-05", "2026-10-05T00", "", "10.0", "0.0"),       # brez tmax: ne
]
with tempfile.TemporaryDirectory() as td:
    path = os.path.join(td, "wn3.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "lead_days", "valid_at", "issued_at", "init_time", "tmax_c", "tmin_c", "precip_mm"])
        w.writerows(rows)
    got = vf.load_wn3_d1(path)
    check(vf.load_wn3_d1(os.path.join(td, "ni.csv")) == {}, "load_wn3_d1: brez datoteke prazno")
check(sorted(got) == ["2026-09-04", "2026-10-02"], f"load_wn3_d1: samo D+1, tek 00, od izida ({sorted(got)})")
e = got.get("2026-10-02") or {}
check(e.get("tmax") == 15.0 and e.get("tmin") == 5.0 and e.get("precip") == 1.2, "load_wn3_d1: vrednosti")
check(e.get("init") == "2026-10-01T00" and e.get("src") == "log" and e.get("model") == vf.WN3_MODEL, "load_wn3_d1: init/src/model")
check((got.get("2026-09-04") or {}).get("precip") is None, "load_wn3_d1: prazne padavine = None")

# ── fill_wn3 ──
hist = {"2026-10-02": {"tempHigh": 16.0, "tempLow": 4.0, "precipTotal": 0.0},
        "2026-09-04": {"tempHigh": 20.0, "tempLow": 9.5, "precipTotal": 0.0}}
om = {"tmax": 15.5, "tmin": 5.5, "precip": 0.0}
ver = {
    "2026-10-02": vf.build_record("2026-10-02", "2026-10-01", hist["2026-10-02"], None, om),
    "2026-09-04": vf.build_record("2026-09-04", "2026-09-03", hist["2026-09-04"], None, om,
                                  wn3={"tmax": 1.0, "tmin": 1.0, "precip": 0.0, "src": "log", "init": "x"}),
    "2026-10-09": vf.build_record("2026-10-09", "2026-10-08", {"tempHigh": 1, "tempLow": 0, "precipTotal": 0}, None, om),
}
before_om = dict(ver["2026-10-02"]["open_meteo"])
n = vf.fill_wn3(ver, hist, got)
check(n == 1, f"fill_wn3: dopolni samo dan brez WN3 ({n})")
w3 = ver["2026-10-02"].get("wn3") or {}
check(w3.get("err_tmax") == 1.0 and w3.get("err_tmin") == 1.0, f"fill_wn3: napaka proti meritvi ({w3})")
check(w3.get("init") == "2026-10-01T00", "fill_wn3: init ostane v zapisu")
check(ver["2026-10-02"]["open_meteo"] == before_om, "fill_wn3: ostali viri nespremenjeni")
check(ver["2026-09-04"]["wn3"]["tmax"] == 1.0, "fill_wn3: obstoječega zapisa ne prepiše (zamrznjena napoved)")
check("wn3" not in ver["2026-10-09"], "fill_wn3: dan brez vrstice v dnevniku ostane brez WN3")
check(vf.fill_wn3(ver, hist, got) == 0, "fill_wn3: ponovni zagon nič ne doda")

# ── refresh_actuals ne izgubi WN3 ──
hist2 = dict(hist)
hist2["2026-10-02"] = {"tempHigh": 17.0, "tempLow": 4.0, "precipTotal": 0.0}
vf.refresh_actuals(ver, hist2)
check((ver["2026-10-02"].get("wn3") or {}).get("err_tmax") == 2.0, "refresh_actuals: WN3 ostane in se preračuna")

# ── backfill AIFS pošlje WN3 naprej (sicer bi ga zbrisal) ──
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "backfill_aifs_verification.py"), encoding="utf-8").read()
check('record.get("wn3")' in src, "backfill_aifs_verification: build_record dobi wn3")
vsrc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_forecasts.py"), encoding="utf-8").read()
check("fill_wn3(verification, hist, load_wn3_d1())" in vsrc, "verify_forecasts.main kliče fill_wn3")

# ── stran ──
import generate_tocnost_page as g  # noqa: E402
keys = [k for k, _, _ in g.SRC_DEFS]
check(keys[-1] == "wn3", "SRC_DEFS: WN3 je zadnji (sosednji pari palete ostanejo)")
check("--s-wn3:#d95926" in g.CHART_CSS, "barva WN3 v CSS (preverjena z validate_palette.js)")
body = g.build_body(ver)
check("WeatherNext 3" in body, "stran: WN3 je na strani")
check("ni validiral za rabo v praksi" in body, "stran: oznaka eksperimentalno")
check("Google LLC" in body and "creativecommons.org/licenses/by/4.0" in body, "stran: navedba © Google LLC in CC BY 4.0")
check("Spremenjeno:" in body, "stran: opis sprememb (CC BY 4.0)")
body_no = g.build_body({d: {k: v for k, v in r.items() if k != "wn3"} for d, r in ver.items()})
check("Šesti tekmovalec" not in body_no, "stran: brez WN3 ni uvoda o WN3")

if FAILS:
    print(f"✗ {len(FAILS)} napak")
    sys.exit(1)
print("✓ test_wn3_semafor: vse v redu")
