#!/usr/bin/env python3
"""Preizkus kartic za FB/IG (tools/generate_sonce_ursidi_cards.py): vseh šest nastane v 1080×1350, varovalke člankov držijo,
odseki sonca se ujemajo s tabelo članka, številke na karticah so iz istega izračuna kot članek. Notranjih meritev ni."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_sonce_ursidi_cards as gc  # noqa: E402

FAILS = []


def check(ok, msg):
    if not ok:
        FAILS.append(msg)
        print("✗", msg)


def main():
    S = gc.stats_sun()
    U = gc.stats_ur()
    for name, fn, st in (("s1", gc.s1, S), ("s2", gc.s2, S), ("s3", gc.s3, S), ("u1", gc.u1, U), ("u2", gc.u2, U), ("u3", gc.u3, U)):
        img = fn(st)
        check(img.size == (1080, 1350), f"{name}: velikost {img.size}")
    rows = {r["n"]: r for r in S["D"]["rows"]}
    check(len(S["segs"]["Gornji Grad"]) == 2 and S["segs"]["Solčava"] == [], "odseki: Gornji Grad 2, Solčava 0")
    check(abs(sum(b - a for a, b in S["segs"]["Rečica"]) - rows["Rečica"]["min"]) <= 2, "Rečica: odseki = minute")
    check(S["run"][2] == 60, f"Solčava: 60 dni, dobil {S['run'][2]}")
    X = U["X"]
    check(X["dark_flat"] == 0 and 0 < X["dark_hills"] < 60, f"Ursidi: temno nebo {X}")
    src = open(gc.__file__, encoding="utf-8").read().lower()
    check("indoor" not in src and "tempinf" not in src, "notranje meritve")
    if FAILS:
        print(f"\n{len(FAILS)} napak")
        sys.exit(1)
    print("✓ test_sonce_ursidi_cards: vse v redu")


if __name__ == "__main__":
    main()
