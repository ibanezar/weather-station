#!/usr/bin/env python3
"""Rečica ob Savinji: vedno »na Rečici«, nikoli »v Rečici« (CLAUDE.md).

Pregleda vse datoteke v repozitoriju, tudi zapise z ubežnimi znaki (JSON-LD,
URL) in z oznakami HTML med predlogom in imenom. Ujame tudi naštevanje, kjer je
drugi kraj ostal brez svojega predloga (»na Rečici in v Mozirju«).

    python3 tools/test_na_recici.py            # preveri
    python3 tools/test_na_recici.py --write    # popravi

Dovoljeno: navedek napačne oblike v narekovajih »v Rečici« (pravilo samo) in
druge Rečice (»v Rečici pri Laškem«).
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_C = r"(?:č|\\u010[dD]|&#269;|&ccaron;|%C4%8D)"
_R = r"Re" + _C + r"ici\b"
_RU = r"RE(?:Č|\\u010[cC])ICI\b"
_SEP = r"(?:\s|&nbsp;|&#160;|\\u00a0|\\n|\{NB\}|\+|%20|<[^>]{0,200}>)+"
PREDLOG = re.compile(r"(?:(?<!\w)|(?<=\\n)|(?<=\\t))([vV])(?=" + _SEP + r"(?:" + _R + r"|" + _RU + r"))")

_NA = (r"((?<![a-z])[nN]a" + _SEP + _R + r"(?:</[a-z]+>)*(?:\s+ob\s+Savinji)?(?:</[a-z]+>)*")
NASTEVANJA = [
    (re.compile(_NA + r"\s+(?:in|ter|ali)\s+)(?=(?:Zgornji|Gornjem|Mozirju|Nazarjah|Ljubnem|Lu" + _C + r"ah|Sol" + _C + r"avi)\b)"), r"\1v "),
    (re.compile(_NA + r",\s+)(?=(?:Mozirju|Nazarjah|Ljubnem|Lu" + _C + r"ah|Sol" + _C + r"avi|Ljubljani)\b)"), r"\1v "),
]


def _predlog(m):
    text, start, end = m.string, m.start(), m.end()
    rest = text[end:end + 260]
    ime = re.match(_SEP + r"(?:" + _R + r"|" + _RU + r")", rest)
    after = rest[ime.end():]
    navedek = text[start - 1:start] == "»" and after.startswith("«")
    if navedek or re.match(r"\s+pri\s+La", after):
        return m.group(1)
    if m.group(1) == "v":
        return "na"
    return "NA" if re.match(_SEP + _RU, rest) else "Na"


def popravi(text):
    text = PREDLOG.sub(_predlog, text)
    for pattern, repl in NASTEVANJA:
        text = pattern.sub(repl, text)
    return text


def samopreizkus():
    # Napačne oblike so sestavljene iz kosov, da jih pregled te datoteke ne ujame.
    v, V, r = "v" + " ", "V" + " ", "Rečici"
    primeri = [
        (v + r, "na " + r),
        (V + r + " ob Savinji", "Na " + r + " ob Savinji"),
        (V + r.upper(), "NA " + r.upper()),
        (v + "<strong>" + r, "na <strong>" + r),
        (v + "Re\\u010dici", "na Re\\u010dici"),
        ("»" + v + r + "«", "»" + v + r + "«"),
        (v + r + " pri Laškem", v + r + " pri Laškem"),
        (v + r + " in Mozirju", "na " + r + " in v Mozirju"),
        (v + r + ", Lučah in Solčavi", "na " + r + ", v Lučah in Solčavi"),
        ("na " + r + " in na Črnivcu", "na " + r + " in na Črnivcu"),
        ("blog/vroce-" + v.strip() + "-recici.html", "blog/vroce-" + v.strip() + "-recici.html"),
    ]
    slabi = [(a, popravi(a), b) for a, b in primeri if popravi(a) != b]
    assert not slabi, "samopreizkus: %r" % slabi


def main():
    samopreizkus()
    write = "--write" in sys.argv
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    napake = []
    for name in filter(None, files):
        path = os.path.join(ROOT, name)
        try:
            with open(path, encoding="utf-8", newline="") as f:
                old = f.read()
        except (UnicodeDecodeError, OSError):
            continue  # binarne datoteke in izbrisane, še ne commitane
        if "ici" not in old and "ICI" not in old:
            continue
        new = popravi(old)
        if new == old:
            continue
        vrstice = [i for i, (a, b) in enumerate(zip(old.split("\n"), new.split("\n")), 1) if a != b]
        napake.append((name, vrstice))
        if write:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
    if not napake:
        print("OK: povsod »na Rečici«")
        return 0
    for name, vrstice in napake[:50]:
        print(f"{name}: vrstice {', '.join(map(str, vrstice[:10])) or '?'}")
    print(f"{'Popravljeno' if write else 'Napačna raba'}: {len(napake)} datotek."
          + ("" if write else " Popravi: python3 tools/test_na_recici.py --write"))
    return 0 if write else 1


if __name__ == "__main__":
    sys.exit(main())
