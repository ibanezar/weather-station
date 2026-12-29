#!/usr/bin/env python3
"""Blog v skupnem okviru (tools/blog_okvir.py): vsak članek ima glavo naslovnice, svetlo različico vsake zapisane barve in nespremenjeno vsebino."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import blog_okvir as b  # noqa: E402

napake = []


def ok(p, s):
    if not p:
        napake.append(s)


def beri(f):
    with open(f, encoding="utf-8") as h:
        return h.read()


# ── 1. objavljene strani ──
strani = sorted(glob.glob("blog/*.html") + glob.glob("blog/tema/*/index.html"))
n = 0
for f in strani:
    h = beri(f)
    if 'http-equiv="refresh"' in h.lower():
        ok("ok-glava" not in h, f"{f}: preusmeritev ne sme dobiti glave")
        continue
    n += 1
    ok('class="ok-glava"' in h and 'class="site-head"' not in h, f"{f}: nima glave okvira")
    ok(h.count("<h1") == 1, f"{f}: {h.count('<h1')} naslovov h1")
    ok(b.prevleci(h) == h, f"{f}: ponovna pretvorba spremeni stran (python3 tools/blog_okvir.py --write)")
    # vsaka spremenljivka --x- v strani ima svetlo različico v tabeli
    raba = set(re.findall(r"var\(--x-([0-9a-f-]+),", h))
    tabela = set(re.findall(r"--x-([0-9a-f-]+):(?!initial)", h[:h.find("<body")]))
    ok(raba <= tabela, f"{f}: barve brez svetle različice {sorted(raba - tabela)[:3]}")
    if "new Chart" in h or "okBarva(" in h:
        i, j = h.find("okvir/clanek.js"), h.find("chart.umd")
        ok(0 < i and (j < 0 or i < j), f"{f}: okvir/clanek.js mora biti pred Chart.js")
    if "<article" in h:
        ok(h.find("<article") < h.find("<h1") < h.find("</article>"), f"{f}: h1 mora ostati v <article>")
ok(n > 200, f"premalo strani: {n}")

# ── 2. seznam: vsi članki, iskanje in teme so v HTML ──
s = beri("blog/index.html")
posts = json.load(open("blog.json", encoding="utf-8"))
ok(s.count('class="post-card"') == len(posts), f"na seznamu {s.count(chr(34) + 'post-card' + chr(34))} kartic, v blog.json {len(posts)} člankov")
ok('role="search"' in s and 'id="teme"' in s, "seznam nima iskanja ali tem")
for t in set(re.findall(r'href="(/blog/tema/[^"]+/)"', s)):
    ok(os.path.exists(t[1:] + "index.html"), f"tema {t} ne obstaja")
for t in set(re.findall(r'<img class="post-thumb"[^>]*src="/([^"?]+)', s)):
    ok(os.path.exists(t), f"sličica {t} ne obstaja")

# ── 3. barve ──
for c in ("#4d9ff8", "#22d3ee", "#fbbf24", "#f87171", "#34d399", "#a78bfa", "#fca5a5", "#ffffff", "#94a3b8"):
    r = b.razcleni(b.svetla(c))[0]
    k = 1.05 / (b._svetlost(r) + .05)
    ok(k >= 5.5 or c == "#94a3b8", f"svetla({c}) ima na belem samo {k:.1f} : 1")
ok(b.svetla("rgba(255,255,255,.1)").startswith("rgba(28,42,34"), "bela mreža mora na papirju postati temna")
ok(b._ovij("#25d366", {}) == "#25d366", "barva znamke WhatsApp se ne sme spremeniti")

# ── 4. pretvorba na poskusnem članku ──
V = """<!DOCTYPE html><html lang="sl"><head><title>T</title><link rel="stylesheet" href="/blog/blog.css"><style>.a{color:#fff;font-size:.6rem}.g{background:#2563eb;color:#fff}</style></head><body>
<div id="bg" aria-hidden="true"><div></div></div><div class="wrap"><header class="site-head">stara</header>
<nav class="crumbs" aria-label="Drobtine"><a href="/">Meteorec</a> › <a href="/blog/">Blog</a> › Naslov</nav>
<article id="main-content" role="main"><h1>Naslov</h1><p class="post-meta">1. januarja 2027</p><p class="lead">Uvod.</p><h2>Prvi</h2>
<table><tr><td style="background:rgb(75,140,245);color:#fff">1</td></tr></table>
<figure class="vs-fig"><svg role="img"><path stroke="#fff"/></svg><figcaption>Bela črta je meritev.</figcaption></figure>
<div class="x-stage"><svg><rect fill="#0a0f1c"/></svg></div></article><footer class="site-foot">n</footer></div>
<script>el.style.color = c;</script></body></html>"""
p = b.prevleci(V)
ok(b.prevleci(p) == p, "pretvorba ni ponovljiva")
ok('aria-label="Tabela: Prvi"' in p, "tabela nima ovoja z imenom")
ok("background:rgb(75,140,245);color:#0a1020" in p or "background:rgb(75,140,245);color:#fff" in p, "celica toplotne tabele mora ohraniti podatkovno barvo")
ok('class="ok-temno vs-fig"' in p and "initial" in p, "graf z »belo črto« mora ostati temen")
ok('<rect fill="#0a0f1c"/>' in p, "prizor (-stage) mora ohraniti svoje barve")
ok("okBarva(c)" in p and "okvir/clanek.js" in p, "barva iz skripte mora skozi okBarva()")
ok("font-size:12px" in p, "pisava pod 12 px ni povečana")
ok("min branja" in p and "Naslov</h1>" in p, "manjka čas branja ali naslov")
ok(b.prevleci('<html><head><meta http-equiv="refresh" content="0"></head><body></body></html>').count("ok-") == 0, "preusmeritev se ne pretvori")

if napake:
    print(f"✗ {len(napake)} napak:")
    print("\n".join("  - " + x for x in napake[:25]))
    sys.exit(1)
print(f"✓ blog v okviru: {n} strani, seznam {len(posts)} člankov, barve in pretvorba")
