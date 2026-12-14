#!/usr/bin/env python3
"""Test animacije »Najkrajši dan« (tools/sonce_animacija.py) in članka (generate_sonce_solsticij_post.py).

Varuje, da so številke v animaciji ISTE kot na strani /sonce-v-dolini/ (sonce-v-dolini/dnevi.json, referenčno leto 2027):
prvi in zadnji žarek, ure sonca in razpon ±1,5° za 21. 12. po vseh sedmih krajih; da so odseki vidnega sonca skladni
z izračunom, da so besedila brez »0 h« in da članek ostane v mejah (naslov ≤ 60, opis ≤ 160 znakov, brez notranjih meritev).
Poženi: python3 tools/test_sonce_animacija.py
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonce_animacija as sa  # noqa: E402
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("✗", msg)


def main():
    D = sa.build_data()
    page = json.load(open(os.path.join(ROOT, "sonce-v-dolini", "dnevi.json"), encoding="utf-8"))
    i = (datetime.date(page["leto"], 12, 21) - datetime.date(page["leto"], 1, 1)).days
    hz = {p["name"]: p["id"] for p in sh.load_horizons()["places"]}

    # 1) animacija proti strani: ista številka (±1 min; stran računa za 2027, animacija za 21. 12. 2026)
    for r in D["rows"]:
        pid = next(v for k, v in hz.items() if sa.short({"id": v, "name": k}) == r["n"])
        fl, fs, first, last, c, f, b = page["p"][pid]["d"][i]
        for got, exp, what in ((r["min"], c, "ure sonca"), (r["hi"], f, "razpon navzgor"), (r["lo"], b, "razpon navzdol")):
            check(abs(got - exp) <= 1, f"{r['n']}: {what} {got} proti strani {exp}")
        if c:
            check(abs(r["first"] - first) <= 1 and abs(r["last"] - last) <= 1, f"{r['n']}: žarka {r['first']}-{r['last']} proti strani {first}-{last}")
        else:
            check(first == -1, f"{r['n']}: stran ima žarek, animacija ne")
    check(abs(D["flat"][0] - page["p"]["recica"]["d"][i][0]) <= 1 and abs(D["flat"][1] - page["p"]["recica"]["d"][i][1]) <= 1, "koledarski vzhod/zahod")

    # 2) odseki vidnega sonca: vsota in robovi se ujemajo s prikazanimi številkami
    for p in D["places"]:
        check(sum(b - a for a, b in p["segs"]) == p["min"], f"{p['n']}: vsota odsekov")
        check(len(p["az"]) == len(p["el"]) == (sa.M1 - sa.M0) // sa.STEP + 1, f"{p['n']}: dolžina poti sonca")
        check(len(p["H"]) == sa.AZ1 - sa.AZ0 + 1, f"{p['n']}: dolžina obzorja")

    # 3) besedila: brez »0 h«, vse številke ure s piko
    blob = json.dumps(D["scenes"] + D["steps"], ensure_ascii=False)
    check("0 h" not in blob.replace("10 h", "").replace("20 h", ""), "besedilo vsebuje »0 h«")
    import re
    check(not re.search(r"\d:\d\d", blob), "ura z dvopičjem (pravopis: pika)")

    # 4) HTML za video in članek se sestavi; ni notranjih meritev
    h = sa.standalone_html(D, story=True)
    check("window.SD_STORY=true" in h and "sdSeek" in h, "samostojna stran")
    check("indoor" not in h.lower() and "tempinf" not in h.lower(), "notranje meritve")
    import generate_sonce_solsticij_post as gp
    art = gp.build_article()
    check(len(art["title"]) <= 60 and len(art["meta_description"]) <= 160, "naslov/opis predolga")
    check("indoor" not in json.dumps(art).lower(), "notranje meritve v članku")
    check(sum(1 for s in art["sections"] if "<svg" in "".join(s["paragraphs"])) == 1, "animacija mora biti vdelana enkrat")

    if FAILS:
        print(f"\n{len(FAILS)} napak")
        sys.exit(1)
    print("✓ test_sonce_animacija: vse v redu")


if __name__ == "__main__":
    main()
