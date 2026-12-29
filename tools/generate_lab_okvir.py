#!/usr/bin/env python3
"""/lab/okvir/ in /lab/okvir/besedilo/: vzorčni strani skupnega okvira (tools/okvir.py), noindex.

Kažeta vse gradnike v obeh temah, preden okvir dobi prva prava stran. Številke so zapis z 29. 12. 2026 ob 12.30, ne žive.
Poženi po spremembi okvirja: python3 tools/generate_lab_okvir.py"""
import os

import okvir as o
from generate_seo_pages import ROOT, crumbs_html, page_shell

NAP = (("danes", "", 4.1), ("sre", "30. 12.", 3.9), ("čet", "31. 12.", 3.7), ("pet", "1. 1.", 21.9), ("sob", "2. 1.", 18.5), ("ned", "3. 1.", 33.8), ("pon", "4. 1.", 23.1))


def graf(w, h, razred):
    top = max(v for *_, v in NAP) * 1.12
    pt = [(30 + (w - 60) * i / 6, 26 + (h - 66) * (1 - v / top)) for i, (*_, v) in enumerate(NAP)]
    crta = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pt)
    s = (f'<svg class="ok-gr {razred}" viewBox="0 0 {w} {h}" role="img" aria-label="Primer grafa: napoved pretoka za 7 dni"><path d="M8 {h - 40}H{w - 8}" stroke="var(--mreza)"/>'
         f'<path d="{crta}L{pt[-1][0]:.1f} {h - 40}L{pt[0][0]:.1f} {h - 40}Z" fill="var(--blue)" opacity=".16"/><path d="{crta}" fill="none" stroke="var(--blue)" stroke-width="2.6" stroke-linejoin="round"/>')
    for (x, y), (d, dat, v) in zip(pt, NAP):
        s += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="var(--blue)"/><text class="m" x="{x:.1f}" y="{y - 11:.1f}" text-anchor="middle">{str(v).replace(".", ",")}</text>'
              f'<text x="{x:.1f}" y="{h - 22}" text-anchor="middle">{d}</text><text x="{x:.1f}" y="{h - 6}" text-anchor="middle">{dat}</text>')
    return s + "</svg>"


STARI = '''<h2>Gradniki obstoječih strani</h2>
<p class="ok-uv">Razredi iz blog.css in vreme.css: v novem okviru dobijo nove barve brez posega v HTML.</p>
<div class="stat-grid"><div class="stat-card c-temp"><div class="sc-label">Povprečje</div><div class="sc-val">3,4°</div><div class="sc-sub">decembra</div></div>
<div class="stat-card c-up"><div class="sc-label">Najvišja</div><div class="sc-val">12,1°</div><div class="sc-sub">5. decembra</div></div>
<div class="stat-card c-down"><div class="sc-label">Najnižja</div><div class="sc-val">−7,2°</div><div class="sc-sub">22. decembra</div></div>
<div class="stat-card c-rain"><div class="sc-label">Padavine</div><div class="sc-val">64 mm</div><div class="sc-sub">v 11 dneh</div></div></div>
<table class="stats"><tbody><tr><th>Najvišja temperatura</th><td>6,3 °C</td></tr><tr><th>Najnižja temperatura</th><td>−2,1 °C</td></tr><tr><th>Padavine</th><td>0,0 mm</td></tr></tbody></table>
<div class="callout"><strong>Opomba.</strong> Primer okvirčka z <a href="/slovar/">povezavo v slovar</a>.</div>
<div class="badges"><span class="badge-frost">Zmrzal</span><span class="badge-hot">Vroč dan</span><span class="badge-rain">Naliv</span></div>
<div class="faq-block"><h2>Pogosta vprašanja</h2><div class="faq-item"><h3>Ali so številke na tej strani žive?</h3><p>Ne. Stran je vzorec za preverjanje podobe.</p></div></div>
'''


def strani():
    d = crumbs_html([("Meteorec", "/"), ("Laboratorij", "/lab/"), ("Skupni okvir", None)])
    podatki = o.vrh(d, "Vzorec podatkovne strani v novem okviru", velika=("12,3", "m³/s"),
                    cipi=[("Običajni pretok", "--s0"), ("primer: ARSO Nazarje, 29. 12. ob 12.30", None)],
                    odgovor="<b>Savinja teče običajno.</b> Prvi opozorilni prag pri Nazarjah je šele pri 310 m³/s.",
                    merilo=o.merilo([("1. prag", 310), ("2. prag", 420), ("3. prag", 530)], 12.3, "12,3", "m³/s"))
    podatki += "\n" + o.kartice(
        o.kartica("Napoved pretoka, 7 dni", "model GloFAS", graf(340, 210, "ok-tel") + graf(600, 300, "ok-pc"), "ok-2 ok-v2"),
        o.ploscica("ruler", "--blue", "Vodostaj", "66", "cm", "Savinja, Nazarje"),
        o.ploscica("thermometer", "--green", "Temperatura vode", "5,3", "°C", "Nazarje · lestvica 0–25\u00a0°C", 21),
        o.ploscica("waves", "--cyan", "Dreta", "2,4", "m³/s", "Kraše · od 0 do prvega praga, 110\u00a0m³/s", 2),
        o.ploscica("trending-up", "--purple", "Največ v 7 dneh", "33,8", "m³/s", "nedelja · model GloFAS")) + "\n" + STARI
    b = d.replace("Skupni okvir", "Besedilo")
    bes = b + '''\n<h1 class="page-title">Vzorec besedilne strani v novem okviru</h1>
<p>Besedilna stran nima velikega podatka: naslov stoji na nebu, besedilo pa pod njim v berljivi širini. Drobtine in naslov okvir vzame iz obstoječe vsebine, zato generatorja ni treba spreminjati.</p>
<h2>Kaj se zgodi z obstoječo vsebino</h2><p>Odstavki, seznami in tabele ostanejo, kakršni so. Spremenijo se glava, naslov, barve in obrobe.</p>\n''' + STARI
    return {"": page_shell("Skupni okvir · Laboratorij", "Vzorec skupnega okvira podstrani.", "/lab/okvir/", "", podatki, okvir="okolje"),
            "besedilo/": page_shell("Besedilna stran · Laboratorij", "Vzorec besedilne strani v skupnem okviru.", "/lab/okvir/besedilo/", "", bes, okvir="", ozko=True)}


if __name__ == "__main__":
    for pot, h in strani().items():
        h = h.replace('content="index, follow, max-image-preview:large"', 'content="noindex,nofollow"')
        cilj = os.path.join(ROOT, "lab", "okvir", pot)
        os.makedirs(cilj, exist_ok=True)
        with open(os.path.join(cilj, "index.html"), "w", encoding="utf-8") as f:
            f.write(h)
        print("zapisano lab/okvir/" + pot)
