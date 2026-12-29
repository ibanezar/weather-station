#!/usr/bin/env python3
"""Preizkus tools/landmarks.py in dostopnostnih pravil v blog.css (parity.yml)."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from landmarks import add_landmarks  # noqa: E402

errors = 0


def check(ok, name):
    global errors
    if not ok:
        errors += 1
        print("NAPAKA:", name)


CSS = '<link rel="stylesheet" href="/blog/blog.css?v=1">'
FOOT = '<footer class="site-foot">x</footer>'


def page(body):
    return f'<html><head>{CSS}</head>\n<body>\n<div class="wrap">\n<header class="site-head">h</header>\n{body}\n  {FOOT}\n</div></body></html>'


out = add_landmarks(page("<h1>a</h1>"))
check(out.count("<main") == 1 and out.count("</main>") == 1, "stran dobi en <main>")
check(out.index("</header>") < out.index("<main") < out.index("<h1>") < out.index("</main>") < out.index("<footer"), "main med glavo in nogo")
check('href="#main-content"' in out and 'class="skip-link"' in out, "povezava Preskoči na vsebino")
check(add_landmarks(out) == out, "drugi prehod ne spremeni ničesar")

art = add_landmarks(page("<article>\n<h1>a</h1>\n</article>"))
check('<article id="main-content" role="main">' in art and "<main" not in art, "članek: role=main na <article>")
check(add_landmarks(art) == art, "članek: idempotentno")

own = add_landmarks(page("<main><h1>a</h1></main>"))
check('<main id="main-content">' in own and own.count("<main") == 1, "obstoječi <main> dobi id")

stub = '<meta http-equiv="refresh" content="0"><body></body>'
check(add_landmarks(stub) == stub, "preusmeritve ostanejo")

css = open(os.path.join(ROOT, "blog", "blog.css"), encoding="utf-8").read()
check(".skip-link:focus" in css, "blog.css ima slog .skip-link")

# Nobene absolutne velikosti pisave pod 12 px v skupnih slogih (SVG besedilo je v enotah grafa).
for rel in ("style.css", "blog/blog.css", "vreme/vreme.css", "okvir/okvir.css", "okvir/gobe.css", "snegofili/snegofili.css",
            "podjetja/podjetja.css", "weathernext/wn.css", "sola/sola.css"):
    text = re.sub(r"/\*.*?\*/", "", open(os.path.join(ROOT, rel), encoding="utf-8").read(), flags=re.S)
    for sel, body in re.findall(r"([^{}]*)\{([^{}]*)\}", text):
        if re.search(r"\bsvg\b|(?<![-\w])text(?![-\w])|tspan", sel):
            continue
        for num, unit in re.findall(r"font-size:\s*(\d*\.?\d+)(rem|px)\b", body):
            px = float(num) * (16 if unit == "rem" else 1)
            check(px == 0 or px >= 12, f"{rel}: {sel.strip()[:60]} ima {num}{unit} (meja 12 px)")

print("test_landmarks:", "OK" if not errors else f"{errors} napak")
sys.exit(1 if errors else 0)
