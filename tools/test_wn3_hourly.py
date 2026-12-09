#!/usr/bin/env python3
"""tools/test_wn3_hourly.py — urni dnevnik WN3 (log_wn3.py --hourly) in ocena po vodilnih urah (brez omrežja)."""
import datetime
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai"))
import log_wn3 as W  # noqa: E402
import eval_wn3_hourly as E  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("  ✗", msg)


# vodilne ure: 24 urnih + 16 tritnih + 8 šesturnih, do 120
check(len(W.HOURLY_LEADS) == 48 and W.HOURLY_LEADS[0] == 1 and W.HOURLY_LEADS[-1] == 120, f"HOURLY_LEADS: {len(W.HOURLY_LEADS)}")
check(W.HOURLY_LEADS[23] == 24 and W.HOURLY_LEADS[24] == 27 and W.HOURLY_LEADS[39] == 72 and W.HOURLY_LEADS[40] == 78, "HOURLY_LEADS: prehodi 24/27, 72/78")
check(W.HOURLY_LEADS == tuple(sorted(set(W.HOURLY_LEADS))), "HOURLY_LEADS: strogo naraščajoče")
check(set(W.HOURLY_INIT_HOURS) == {0, 6, 12, 18}, "štirje teki z 360 h")

# vrstice: veljavni čas = tek + vodilna ura
rows = W.hourly_rows(datetime.date(2026, 11, 30), 18, [1, 6, 120], [1.234, 2.0, 3.0], [0.0, 1.0, 2.0], [2.0, 3.0, 4.0])
check([r["valid_at"] for r in rows] == ["2026-11-30T19", "2026-12-01T00", "2026-12-05T18"], f"valid_at: {[r['valid_at'] for r in rows]}")
check(rows[0]["init_time"] == "2026-11-30T18" and rows[0]["issued_at"] == "2026-11-30" and rows[0]["temp_c"] == "1.23", "init, issued, zaokrožitev")
check(rows[0]["model"] == W.HOURLY_MODEL, "model")

# okno z zamikom: zadnja vodilna ura (120 h) vseh tekov okna je pred današnjo lokalno polnočjo
today = datetime.date(2026, 12, 9)
s, e = W.hourly_window(today)
check(e == datetime.date(2026, 12, 3) and s < e, f"hourly_window: {s} … {e}")
for h in W.HOURLY_INIT_HOURS:
    last = datetime.datetime(e.year, e.month, e.day, h) + datetime.timedelta(hours=W.HOURLY_MAX_LEAD)
    check(W.valid_local_date(last.strftime("%Y-%m-%dT%H")) < today.isoformat(), f"okno: tek {h} UTC, zadnja ura {last} je že mimo")
# poleti (CEST) velja isto
sj, ej = W.hourly_window(datetime.date(2026, 7, 20))
for h in W.HOURLY_INIT_HOURS:
    last = datetime.datetime(ej.year, ej.month, ej.day, h) + datetime.timedelta(hours=W.HOURLY_MAX_LEAD)
    check(W.valid_local_date(last.strftime("%Y-%m-%dT%H")) < "2026-07-20", f"poletno okno: tek {h} UTC mimo")

# lokalni datum: 23 UTC pozimi je že naslednji dan, 22 UTC poleti prav tako
check(W.valid_local_date("2026-12-08T23") == "2026-12-09", "valid_local_date pozimi")
check(W.valid_local_date("2026-07-08T22") == "2026-07-09", "valid_local_date poleti")

# drop_realtime_hourly: ura, ki je po lokalnem datumu danes ali pozneje, ne sme v dnevnik
mix = [{"valid_at": "2026-12-08T22"}, {"valid_at": "2026-12-08T23"}, {"valid_at": "2026-12-10T05"}]
kept = W.drop_realtime_hourly(mix, datetime.date(2026, 12, 9))
check([r["valid_at"] for r in kept] == ["2026-12-08T22"], f"drop_realtime_hourly: {kept}")

# shranjevanje, ponovno branje in preskok že zapisanih tekov
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, "h.csv")
    full = W.hourly_rows(datetime.date(2026, 12, 1), 0, W.HOURLY_LEADS, [1.0] * 48, [0.0] * 48, [2.0] * 48)
    W.save_hourly(full, p, today=datetime.date(2026, 12, 9))
    back, inits = W.load_hourly(p)
    check(len(back) == 48 and inits == {"2026-12-01T00"}, f"load_hourly: {len(back)} {inits}")
    todo = W.hourly_todo(datetime.date(2026, 12, 1), datetime.date(2026, 12, 1), inits)
    check(todo == [(datetime.date(2026, 12, 1), 6), (datetime.date(2026, 12, 1), 12), (datetime.date(2026, 12, 1), 18)],
          f"hourly_todo preskoči zapisani tek: {todo}")
    check(W.hourly_todo(datetime.date(2026, 6, 1), datetime.date(2026, 6, 1), set()) != [], "hourly_todo brez omejitve začetka")

# ocena: sintetični podatki, kjer je napoved premaknjena za +1 °C pri vodilnih urah ≤ 24 in +3 °C pri daljših
obs, rws = {}, []
d0 = datetime.date(2026, 10, 1)
for k in range(30):
    day = d0 + datetime.timedelta(days=k)
    for hh in range(24):
        obs[f"{day.isoformat()}T{hh:02d}"] = 10.0 + hh % 12
for k in range(2, 28):
    day = d0 + datetime.timedelta(days=k)
    init_dt = datetime.datetime(day.year, day.month, day.day, 0)
    for lead in (6, 24, 48, 100):
        valid = init_dt + datetime.timedelta(hours=lead)
        key, hr = E.local_hour(valid.strftime("%Y-%m-%dT%H"))
        y = obs.get(key)
        if y is None:
            continue
        bias = 1.0 if lead <= 24 else 3.0
        rws.append({"lead_h": str(lead), "valid_at": valid.strftime("%Y-%m-%dT%H"), "init_time": f"{day.isoformat()}T00",
                    "temp_c": str(y + bias), "temp_p10_c": str(y + bias - 1), "temp_p90_c": str(y + bias + 1)})
pairs = E.build_pairs(rws, obs)
ev = {r["bin"]: r for r in E.evaluate(pairs, min_days=5)}
check(abs(ev["+1…6 h"]["bias"] - 1.0) < 1e-9 and abs(ev["+13…24 h"]["bias"] - 1.0) < 1e-9, "ocena: pristranskost ≤ 24 h")
check(abs(ev["+25…48 h"]["bias"] - 3.0) < 1e-9 and abs(ev["+73…120 h"]["bias"] - 3.0) < 1e-9, "ocena: pristranskost > 24 h")
check(abs(ev["+1…6 h"]["mae"] - 1.0) < 1e-9 and abs(ev["+1…6 h"]["rmse"] - 1.0) < 1e-9, "ocena: MAE in RMSE")
check(ev["+1…6 h"]["cover"] == 0.0 or ev["+1…6 h"]["cover"] == 1.0, "ocena: pokritost pasu je 0 ali 1 pri konstantni pristranskosti")
check(ev["+1…6 h"]["cover"] == 1.0 and ev["+25…48 h"]["cover"] == 0.0, "ocena: pas ±1 zajame pristranskost 1, ne pa 3")
check(ev["+7…12 h"]["n"] == 0, "ocena: brez parov v razredu 7–12")
check(ev["+1…6 h"]["ok"] and not E.evaluate(pairs, min_days=99)[0]["ok"], "ocena: meja dni")
# izhodišče dnevni hod ima napako 0 (meritev je periodična) → WN3 je slabši, razlika = MAE WN3
check(abs(ev["+1…6 h"]["clim"]["diff"] - 1.0) < 1e-9, f"ocena: razlika proti dnevnemu hodu ({ev['+1…6 h']['clim']['diff']})")
check("brez sklepa" in E.report(E.evaluate(pairs, min_days=99), 10, "a", "b"), "poročilo: pod mejo dni pove, da sklepa ni")

# meritve: samo kakovost ok
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, "o.csv")
    open(p, "w", encoding="utf-8").write("valid_at_local,temp_c,quality_flag\n2026-10-01T00:00,5.0,ok\n2026-10-01T01:00,6.0,partial\n2026-10-01T02:00,,ok\n")
    check(E.load_obs(p) == {"2026-10-01T00": 5.0}, f"load_obs: {E.load_obs(p)}")

# workflow in preverjanje svežine
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
wf = open(os.path.join(root, ".github", "workflows", "wn3-log.yml"), encoding="utf-8").read()
check("--hourly" in wf and "hourly" in wf.split("options:")[1].split("]")[0], "wn3-log.yml: način hourly")
check("data/wn3-hourly-log.csv" in wf, "wn3-log.yml: urni dnevnik v commitu")
# nobenih notranjih meritev
src = (open(os.path.join(root, "tools", "ai", "eval_wn3_hourly.py"), encoding="utf-8").read()
       + open(os.path.join(root, "tools", "log_wn3.py"), encoding="utf-8").read()).lower()
check("indoor" not in src and "tempinf" not in src, "brez notranjih meritev")

print(f"\n{'OK' if not FAILS else 'NAPAKE: ' + str(len(FAILS))}")
sys.exit(1 if FAILS else 0)
