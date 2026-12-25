#!/usr/bin/env python3
"""Sličice teka iz tools/kurent_tek.py -> kurenti/kurenti.webp in kurenti-m.webp (8 x 5 celic; 0-19 pernati, 20-39 rogati; po 10 za tek v levo in desno). Enkratno: python3 tools/kurenti_atlas.py <mapa s sličicami>"""
import os
import sys
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kurenti")
F = [f"{t}-{s}-{i:02d}.png" for t in ("pernati", "rogati") for s in "ld" for i in range(10)]
a = Image.new("RGBA", (400 * 8, 440 * 5))
for n, f in enumerate(F):
    a.paste(Image.open(os.path.join(sys.argv[1], f)).convert("RGBA").resize((400, 440), Image.LANCZOS), (n % 8 * 400, n // 8 * 440))
a.save(os.path.join(OUT, "kurenti.webp"), quality=84, method=6, alpha_quality=90)
a.resize((1600, 1100), Image.LANCZOS).save(os.path.join(OUT, "kurenti-m.webp"), quality=80, method=6, alpha_quality=88)
