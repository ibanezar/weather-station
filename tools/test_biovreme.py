#!/usr/bin/env python3
"""Test strani /biovreme/: ena funkcija ocene za vse kraje in dni, brez mreže."""
import datetime, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_biovreme_page as B  # noqa: E402

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


D = ["2026-12-22", "2026-12-23", "2026-12-24"]
T = [f"{d}T{h:02d}:00" for d in D for h in range(24)]


def fc(drop=(0, 0, 0), amax=5, amin=-1, uv=1):
    p = [1020 - drop[i] * h / 23 for i in range(3) for h in range(24)]
    return {"hourly": {"time": T, "pressure_msl": p},
            "daily": {"time": D, "apparent_temperature_max": [amax] * 3, "apparent_temperature_min": [amin] * 3, "uv_index_max": [uv] * 3}}


def air(aqi=25, birch=None):
    return {"hourly": {"time": T, "european_aqi": [aqi] * 72, "birch_pollen": [birch] * 72}}


lv = lambda f, a=None, i=0: B.assess(f, a or air(), i)["level"]
check("miren dan je ugoden", lv(fc()) == "ugodno")
check("tlak: 3,9 / 4 / 8 hPa", [lv(fc((x, 0, 0))) for x in (3.9, 4, 8)] == ["ugodno", "zmerno", "obremenjujoče"])
check("tlak velja za svoj dan", lv(fc((0, 9, 0)), i=0) == "ugodno" and lv(fc((0, 9, 0)), i=1) == "obremenjujoče")
check("toplota, mraz, UV", lv(fc(amax=32)) == lv(fc(amin=-10)) == lv(fc(uv=8)) == "obremenjujoče" and lv(fc(uv=6)) == "zmerno")
check("zrak in cvetni prah", lv(fc(), air(61)) == "obremenjujoče" and lv(fc(), air(41)) == "zmerno" and lv(fc(), air(20, 60)) == "zmerno")
a = B.assess(fc(), None, 0)
check("brez podatkov o zraku ni izmišljene ocene", a["factors"][3][2:] == ("—", "ni podatka") and a["level"] == "ugodno")
check("vzrok ocene", B.vzroki(B.assess(fc((9, 0, 0)), air(), 0)) == ["sprememba zračnega tlaka"])

now = datetime.datetime(2026, 12, 22, 7, 41)
n = len(B.PLACES)
body, res, qa = B.build_body([fc((9, 5, 0))] + [fc()] * (n - 1), [air()] * n, now)
check("povzetek: danes in jutri", "na Rečici ob Savinji: obremenjujoče (sprememba zračnega tlaka)" in body and "Jutri: zmerno" in body)
check("vsi kraji v tabeli", all(f"<th>{p[0]}</th>" in body for p in B.PLACES))
check("oznake dni", "Danes, 22. 12." in body and "Jutri, 23. 12." in body and "Četrtek, 24. 12." in body)
check("vsaj 1 od 8 krajev", f"v 1 od {n} krajev" in body)
check("opozorilo in vir ostaneta", "To ni zdravniško priporočilo" in body and "modelski napovedi" in body)
check("brez None in nan", "None" not in body and "nan " not in body)
body2, _, _ = B.build_body([fc()] * n, None, now)
check("izpad kakovosti zraka strani ne podre", "ni podatka" in body2)
check("osem krajev, kot piše v besedilu", n == 8)

if fails:
    print(f"\n{len(fails)} napak")
    sys.exit(1)
print("vse v redu")
