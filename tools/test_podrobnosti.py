#!/usr/bin/env python3
"""Podrobnosti na naslovnici (#more-wrap): trije stolpci po temah, brez raztegnjenih parov, in napake kartic iz 28. 12. 2026.

Kartice so prej stale v parih .g2 (enaka višina, prazen spodnji del), grafi so bili fiksnih 880 px sredi 1820 px kartice.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "style.css").read_text(encoding="utf-8")
MIN = (ROOT / "style.min.css").read_text(encoding="utf-8")
JS = (ROOT / "app.js").read_text(encoding="utf-8")
napake = []


def zahtevaj(pogoj, opis):
    if not pogoj:
        napake.append(opis)


inner = HTML[HTML.index('<div class="more-inner"'):HTML.index("<!-- /more-inner -->")]
stolpci = re.split(r'<section class="more-col"', inner)
zahtevaj(len(stolpci) == 4, "v .more-inner morajo biti trije stolpci .more-col")
zahtevaj(not re.sub(r"<!--.*?-->", "", stolpci[0].split(">", 1)[1], flags=re.S).strip(), "kartica zunaj .more-col")
for s in stolpci[1:]:
    s = s[:s.rindex("</section>") + 10]
    zahtevaj('class="more-h"' in s, "stolpec brez naslova")
    zahtevaj(s.count("<div") + s.count("<section") == s.count("</div>") + s.count("</section>") - 1, "neuravnotežene oznake v stolpcu")
for m in re.finditer(r'<div class="(g2|g3|g4|insights-row)([^"]*)"', inner):
    skrit = "hidden" in inner[m.start():inner.index(">", m.start())]
    zahtevaj("pheno-chart-grid" in m[2] or skrit, f"raztegnjen par .{m[1]} v podrobnostih; kartica sodi v .more-col")

for css, ime in ((CSS, "style.css"), (MIN, "style.min.css")):
    zahtevaj(re.search(r"\.more-inner\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)", css), f"{ime}: trije stolpci")
    zahtevaj("container-type:inline-size" in css and "@container (max-width:480px)" in css, f"{ime}: ozke kartice")

for ime in ("drawTempChart", "drawRainChart", "drawHourlyProfile"):
    telo = JS[JS.index(f"function {ime}("):][:2600]
    zahtevaj("VW=_chartW(svg," in telo, f"{ime}: graf mora uporabiti širino kartice")
zahtevaj("d.temp.toFixed(1)+'°C" not in JS and "d.rain.toFixed(2)+' mm" not in JS, "oblaček grafa 24 h: decimalna vejica")
telo = JS[JS.index("function updateSunArc("):][:1800]
zahtevaj("A 115 115 0 0 1 '" in telo and "lg" not in re.findall(r"setAttribute\('d'.*", telo)[0], "lok sonca: zastavica velikega loka mora biti 0")
telo = JS[JS.index("function renderStationMood("):][:1500]
for polje in ("tempAvg", "pressureMax", "windgustHigh"):
    zahtevaj(polje in telo, f"Značaj postaje: manjka polje urnih meritev {polje}")
telo = JS[JS.index("function calcPhotoTimes("):][:1500]
zahtevaj("Math.round((l%1)*60)" not in telo, "fotografski pomočnik: ura »05:60«")
telo = JS[JS.index("async function buildSunshineNormals("):][:2600]
zahtevaj("throw new Error('ni podatkov')" in telo, "sončne ure: izpad vira ne sme biti »0 h«")

if napake:
    print("\n".join("NAPAKA: " + n for n in napake))
    sys.exit(1)
print("Podrobnosti: vse v redu.")
