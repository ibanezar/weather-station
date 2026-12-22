#!/usr/bin/env python3
"""Test /dolzina-dneva/: izračun proti znanim vrednostim, besedila po dnevih, zgrajena stran."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_dolzina_dneva_page as g  # noqa: E402

D = datetime.date
napake = []


def ok(pogoj, opis):
    if not pogoj:
        napake.append(opis)
        print("✗", opis)


# Referenca: knjižnica astral 3 (Rečica ob Savinji), minute lokalnega časa.
REF = {
    "2026-12-22": (461.2, 976.5),
    "2027-03-28": (408.8, 1162.9),
    "2027-06-21": (308.4, 1255.8),
    "2027-09-23": (408.2, 1136.5),
    "2027-10-31": (399.7, 1007.4),
}
for iso, (r, s) in REF.items():
    a, b = g.sun_minutes(D.fromisoformat(iso))
    ok(abs(a - r) <= 1 and abs(b - s) <= 1, f"{iso}: {a:.1f}/{b:.1f} namesto {r}/{s}")

# Solsticija sta znana astronomska datuma (UTC 21. 12. 2026 20.50; 21. 6. 2027 14.11).
ok(g.year_facts(2026)["short"] == D(2026, 12, 21), "najkrajši dan 2026")
ok(g.year_facts(2027)["long"] == D(2027, 6, 21), "najdaljši dan 2027")
ok(g.year_facts(2027)["dst"] == [D(2027, 3, 28), D(2027, 10, 31)], "premik ure 2027")

# Premik ure ne sme spremeniti dolžine dneva za več kot običajno.
ok(abs(g.dur(D(2027, 3, 28)) - g.dur(D(2027, 3, 27))) < 4, "dolžina ob premiku ure")

# Besedila čez vse leto: brez ničelnih razlik in brez napačne smeri.
for d in g.year_days(2027):
    f = g.fields(d)
    ok(not re.search(r"za 0 (s|min)", f["diff"] + f["since"]), f"{d}: ničelna razlika")
    razlika = round((g.dur(d) - g.dur(d - g.DAY)) * 60)
    beseda = "enako" if razlika == 0 else "daljši" if razlika > 0 else "krajši"
    ok(beseda in f["diff"], f"{d}: smer spremembe")

ok("Danes je najkrajši" in g.fields(D(2026, 12, 21))["since"], "besedilo na solsticij")
ok(g.fields(D(2026, 12, 22))["since"].startswith("Najkrajši dan v letu je bil 21. decembra"), "besedilo dan po solsticiju")
ok("Najkrajši dan bo" in g.fields(D(2027, 7, 1))["next"], "naslednji solsticij poleti")

# Stran ob različnih datumih: polja v HTML so enaka vgrajenim za ta dan, tabela je za pravo leto.
for dan, leto in ((D(2026, 12, 22), 2027), (D(2027, 1, 1), 2027), (D(2027, 6, 21), 2027), (D(2028, 2, 29), 2028)):
    h = g.build(dan)
    data = json.loads(re.search(r'id="dd-data">(.*?)</script>', h, re.S).group(1))
    ok(len(data) == g.SPAN and dan.isoformat() in data, f"{dan}: vgrajeni dnevi")
    polja = re.findall(r'<span data-f="(\w+)">(.*?)</span>', h)
    ok(len(polja) == 8 and all(data[dan.isoformat()][k] == v for k, v in polja), f"{dan}: statično besedilo = JS")
    ok(f"Dolžina dneva po mesecih {leto}" in h, f"{dan}: leto tabele")
    ok(h.count("<tr><td>") == len(g.year_days(leto)), f"{dan}: vsi dnevi v tabeli")
    title = re.search(r"<title>(.*?)</title>", h).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)"', h).group(1)
    ok(len(title) <= 60 and len(desc) <= 160, f"{dan}: dolžina naslova ({len(title)}) in opisa ({len(desc)})")
    ok("None" not in h and "nan" not in re.findall(r"\w+", h), f"{dan}: None/nan")

print(f"{'NAPAKE: ' + str(len(napake)) if napake else 'OK'}")
sys.exit(1 if napake else 0)
