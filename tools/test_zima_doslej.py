#!/usr/bin/env python3
"""Test bloka »Zima doslej« (primerjava istih dni, brez ERA5, brez izmišljenih številk)."""
import datetime, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_zima_doslej as Z  # noqa: E402

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def hist(n=21, now=3.0, prev=1.0, src="station"):
    h = {}
    for y in range(2019, 2027):
        for i in range(n if y == 2026 else 90):
            d = (datetime.date(y, 12, 1) + datetime.timedelta(days=i)).isoformat()
            # po 21. dnevu so stare zime ledene: ujame primerjavo celih zim namesto istih dni
            t = now if y == 2026 else prev if i < 21 else -20
            h[d] = {"tempAvg": t, "tempLow": t - 2, "precipTotal": 2.0, "src": src if y == 2026 else "station"}
    return h


b, end = Z.build(hist())
check("primerja iste dni", "za 2,0 °C toplejša od povprečja" in b and "zim pa 1,0 °C" in b)
check("uvrstitev", "najtoplejši začetek od 8" in b)
check("datum in dolžina", end == datetime.date(2026, 12, 21) and "Prvih 21 dni<" in b and "do 21. 12. 2026" in b)
check("dnevi z zmrzaljo", "ohladilo 0 dni" in b)
check("hladnejša", "za 3,0 °C hladnejša" in Z.build(hist(now=-2.0))[0] and "najhladnejši začetek" in Z.build(hist(now=-2.0))[0])
check("podobna povprečju", "podobna povprečju" in Z.build(hist(now=1.1))[0])
check("ERA5 ni meritev", Z.build(hist(src="era5")) is None)
check("premalo dni", Z.build(hist(n=3)) is None)
check("po februarju ne raste", Z.build(hist(n=120))[1] == datetime.date(2027, 2, 28))
art = open(Z.ARTICLE, encoding="utf-8").read()
check("članek ima oznaki", bool(Z.RE.search(art)))
p = Z.patch(art, b, end)
check("ponovitev ne spremeni ničesar", Z.patch(p, b, end) == p)
check("dateModified ne gre nazaj", '"dateModified": "2026-12-22"' in p or '"dateModified": "2027' in p or '"dateModified": "2026-12-' in p)

if fails:
    print(f"\n{len(fails)} napak")
    sys.exit(1)
print("vse v redu")
