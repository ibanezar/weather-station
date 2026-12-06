#!/usr/bin/env python3
"""tools/test_check_links.py — razvrščanje zunanjih povezav v tools/check_links.py (brez omrežja).

Host iz BOT_BLOCKERS (preverjeno živ z drugega omrežja) se ne šteje med mrtve, vse ostalo pa še vedno.
Zaženi:  python3 tools/test_check_links.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_links as cl  # noqa: E402

CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


check(cl.bot_blocker("https://www.promet.si/sl/kamere") == "promet.si", "poddomena se ujema s končnico")
check(cl.bot_blocker("https://www.facebook.com/meteorec.si") == "facebook.com", "facebook")
check(cl.bot_blocker("https://notpromet.si/") is None, "drug host z isto končnico niza ni blokator")
check(cl.bot_blocker("https://promet.si.example.com/") is None, "host, ki samo vsebuje ime, ni blokator")
check(cl.bot_blocker("https://www.zermatt.ch/en/webcams") is None, "neznan host ni blokator")

# main() z lažnimi rezultati: blokator ni mrtev, prava mrtva povezava pa je
fake = {"https://www.promet.si/": None, "https://www.facebook.com/x": 400, "https://dead.example/": 404,
        "https://gone.example/": None, "https://ok.example/": 200, "https://robot.example/": 403}
cl.scan = lambda: ({}, {u: {"index.html"} for u in fake})
cl.check_external = lambda u: fake[u]
import io  # noqa: E402
import contextlib  # noqa: E402
sys.argv = ["check_links.py", "--external"]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    cl.main()
out = buf.getvalue()
check("## Zunanje (2 od 6)" in out, "mrtvi sta samo 404 in nedosegljiv neznan host", out)
check("dead.example" in out and "gone.example" in out, "prava mrtva povezava ostane v poročilu")
check("promet.si" not in out and "facebook.com" not in out, "blokator ni v seznamu mrtvih")
check("ni nujno mrtvo): 3" in out, "blokatorja in 403 so med »zavrnili robota«", out)

print(f"{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
