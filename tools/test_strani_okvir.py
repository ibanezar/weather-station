#!/usr/bin/env python3
"""Preostale podstrani v okviru (tools/strani_okvir.py): pretvorba je ponovljiva, ničesar ne izgubi in velja za vse strani s seznama."""
import glob
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo
import seo_smart_routine as smart
import strani_okvir as so

ROOT = so.ROOT
napake = []


def ok(p, t):
    if not p:
        napake.append(t)


def besede(h):
    h = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", h[h.find("<main"):h.find("</main>")], flags=re.S)
    return set(re.findall(r"\w+", html.unescape(re.sub(r"<[^>]+>", " ", h)).lower()))


NAV = '<nav class="crumbs" aria-label="Drobtine"><a href="/">Meteorec</a> › X</nav>\n<div class="stn-badge">IREICA1</div>\n<h1 class="page-title">Naslov strani</h1>\n'
TELESA = {
    "/vreme/2024/07/15/": NAV + '<p class="post-meta">Meritve postaje</p><h2>Vremenski podatki</h2><table class="stats"><tr><th>Povprečna temperatura</th><td>23,5 °C</td></tr><tr><th>Najvišja temperatura</th><td>31,9 °C</td></tr>'
                          '<tr><th>Najnižja temperatura</th><td>-1,6 °C</td></tr><tr><th>Padavine</th><td>0,0 mm</td></tr></table><nav class="day-nav" aria-label="Dnevi"><a href="/a/">prej</a></nav>',
    "/poletje-2024/": NAV + '<div class="stat-grid"><div class="stat-card c-temp"><div class="sc-label">Povp. temperatura</div><div class="sc-val season-poletje">21,3 °C</div><div class="sc-sub">92 dni</div></div>'
                      '<div class="stat-card c-rain"><div class="sc-label">Padavine</div><div class="sc-val">360,7 mm</div></div></div><h2>Vir</h2><p>Besedilo o viru podatkov.</p>',
    "/novosti/nekaj/": NAV + '<div class="event-hero hot"><div class="ev-label">REKORD · IREICA1</div><div class="ev-value">-16,5 °C</div><div class="ev-date">8. januarja 2026</div></div><div class="hub-section"><p>Opis dogodka je dolg vsaj toliko.</p></div>',
    "/vreme-za-pse/": NAV + '<div class="dv-viz"><div class="dv-hero" id="dv-hero" style="--c:#fff"><div class="dv-k">Danes</div><div class="dv-l" id="dv-lvl">dobro</div><p class="dv-sum">Glavne ovire: mraz.</p></div><p>Razlaga ocene.</p></div><h2>Naslednjih 5 dni</h2><p>Dnevi.</p>',
    "/slovar/": NAV + '<p class="archive-intro">Razlaga pojmov s postaje za bralce.</p><h2>Vlaga</h2><p>Rosišče in vlaga.</p>',
}
for pot, telo in TELESA.items():
    novo = seo.page_shell("Naslov", "Opis", pot, "", telo)
    ok('class="okvir' in novo and 'class="ok-glava"' in novo and "site-head" not in novo, f"{pot}: page_shell() ne naredi okvira")
    ok(so.prevleci(novo, pot) == novo, f"{pot}: druga pretvorba spremeni stran")
    ok(novo.count("<h1") == 1, f"{pot}: ne en h1")
    m = besede("<main>" + telo + "</main>") - besede(novo) - {"ireica1", "povp"}
    ok(not m, f"{pot}: izginilo besedilo {m}")
    ok(("strani.css" in novo) == (not so.nastavitve(pot)[1].get("arhiv")), f"{pot}: arhiv ne sme nalagati strani.css, druge strani jo morajo")
dan = seo.page_shell("N", "O", "/vreme/2024/07/15/", "", TELESA["/vreme/2024/07/15/"])
ok(re.search(r'ok-velika[^>]*>\s*31,9', dan) is not None, "dan v arhivu: velika številka ni najvišja temperatura")
ok("Najnižja −1,6" in dan.replace("\u00a0", " "), "dan v arhivu: manjka najnižja s pravim minusom")
ok(re.search(r'ok-velika[^>]*>\s*21,3', seo.page_shell("N", "O", "/poletje-2024/", "", TELESA["/poletje-2024/"])) is not None, "letni čas: velika številka je prazna")
ok('id="dv-lvl"' in seo.page_shell("N", "O", "/vreme-za-pse/", "", TELESA["/vreme-za-pse/"]), "vreme za …: izgubljen id ocene, ki ga bere skripta")

# praznične strani, igre in preusmeritve ostanejo
for pot in ("/bozicek/", "/igra/", "/napovej/", "/snegofili/"):
    ok(so.nastavitve(pot) is None, f"{pot}: ne sodi v okvir")
ok("ok-glava" not in seo.page_shell("N", "O", "/bozicek/", "", TELESA["/slovar/"]), "stran zunaj seznama je dobila okvir")
pre = '<html><head><meta http-equiv="refresh" content="0;url=/x/"></head></html>'
ok(so.prevleci(pre, "/slovar/x/") == pre, "preusmeritev se je spremenila")
ok("ok-glava" in smart.page_shell("N", "O", "/novosti/", "", TELESA["/novosti/nekaj/"]), "seo_smart_routine: dogodki brez okvira")

# objavljene strani: vsaka s seznama je pretvorjena
n = 0
for f in [*glob.glob(os.path.join(ROOT, "**", "index.html"), recursive=True), os.path.join(ROOT, "o-postaji.html"), os.path.join(ROOT, "zasebnost.html")]:
    pot = "/" + re.sub(r"(^|/)index\.html$", r"\1", os.path.relpath(f, ROOT).replace(os.sep, "/"))
    if not so.nastavitve(pot):
        continue
    with open(f, encoding="utf-8") as x:
        h = x.read()
    if 'http-equiv="refresh"' in h.lower():
        continue
    n += 1
    ok('class="okvir' in h[:600] and "ok-glava" in h and 'id="noga"' in h, f"{pot}: ni v okviru (python3 tools/strani_okvir.py --write)")
ok(n > 2800, f"pretvorjenih je samo {n} strani")

for t in napake[:25]:
    print("NAPAKA:", t)
print(f"test_strani_okvir: {'OK' if not napake else str(len(napake)) + ' napak'} ({n} strani)")
sys.exit(1 if napake else 0)
