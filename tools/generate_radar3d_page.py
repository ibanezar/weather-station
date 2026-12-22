#!/usr/bin/env python3
"""
tools/generate_radar3d_page.py — /radar-3d/: padavine zadnje ure kot zavese nad reliefom Slovenije.

ROČNO: risbo in žive podatke vodi radar-3d/radar3d.js (api.meteorec.si/radar-composite in /radar-vrh.json), stran sama je
statična. Skript zapiše HTML in pečate ?v= za JS/CSS (Cloudflare ju hrani leto dni), iste pečate pa tudi v kartico na
naslovnici (index.html, #radar3d-card). Poženi ga po vsaki spremembi radar3d.js, stage.css ali radar3d.css
(pečate preverja tools/test_radar3d.py).

Usage:  python3 tools/generate_radar3d_page.py
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

URL = "/radar-3d/"
PUBLISHED = MODIFIED = "2026-12-22"          # MODIFIED popravi ob spremembi vsebine
TITLE = "Radar padavin v 3D: kako visoko segajo padavine"
DESC = ("Padavine nad Slovenijo zadnjo uro v 3D: barva pove, kako močno pada, višina zavese pa, kako visoko sega "
        "radarski odboj. Nova slika vsakih 5 minut.")
OG = f"{seo.SITE}/og/radar-3d.jpg"
HOME = os.path.join(seo.ROOT, "index.html")
# Barve lestvice padavin (COMP_RGB v workerju, BARVE v radar3d.js; ujemanje preverja test_radar3d.py).
BARVE = ["#5a96ff", "#3278ff", "#005aeb", "#00a0e6", "#00c8b4", "#28cd46", "#82dc00", "#d2e600", "#ffc800", "#ff9600",
         "#ff5a00", "#e11414", "#af003c", "#be00be"]


def ver(pot):
    with open(os.path.join(seo.ROOT, pot.lstrip("/")), "rb") as f:
        return f"{pot}?v={hashlib.md5(f.read()).hexdigest()[:8]}"


MAIN = """<main>
  <div class="head">
    <nav class="crumbs" aria-label="Drobtine"><a href="/">Meteorec</a> › <span aria-current="page">Radar v 3D</span></nav>
    <h1>Radar v 3D</h1>
    <p class="verdict" id="r3-opis" role="status">Nalagam radarske slike.</p>
  </div>

  <div class="r3-oder" id="r3-oder" tabindex="0" role="img" aria-label="Slovenija iz črt, padavine kot barvne zavese. S puščicama levo in desno zavrtite pogled.">
    <canvas id="r3-cv"></canvas>
    <span id="r3-izmisljeno" hidden>Izmišljena nevihta</span>
  </div>

  <div class="panel">
    <div class="time">
      <button class="play r3-play" id="r3-play" type="button" aria-label="Predvajaj" disabled><svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path class="p" d="M5 2.5v15l12-7.5z"/><path class="s" d="M4 3h4.5v14H4zM11.5 3H16v14h-4.5z"/></svg></button>
      <div class="track"><label for="r3-cas" id="r3-ura">&nbsp;</label><input type="range" id="r3-cas" min="0" max="12" step="any" value="12" disabled></div>
    </div>
    <div class="legend">
      <span class="lg-name">Jakost padavin (mm/h, ocena)</span>
      <div class="r3-lg" aria-hidden="true">@LESTVICA@</div>
      <div class="lg-num"><span style="left:0">0,1</span><span style="left:21.4%">1</span><span style="left:42.9%">5</span><span style="left:64.3%">20</span><span style="left:100%">120</span></div>
    </div>
    <div class="modes" role="group" aria-label="Kaj prikaže">
      <button type="button" data-nacin="zivo" aria-pressed="true">Zadnja ura v živo</button>
      <button type="button" data-nacin="posnetek" aria-pressed="false">Dež 22. decembra</button>
      <button type="button" data-nacin="nevihta" aria-pressed="false">Izmišljena nevihta</button>
    </div>
    <p class="note" id="r3-op"></p>
  </div>

  <section class="about">
    <h2>Kaj pomeni višina</h2>
    <p>Zavesa sega od tal do najvišje točke, kjer radar še vidi padavine. To <strong>ni vrh oblaka</strong>: nad njo je lahko še oblak, iz katerega nič ne pada. Pozimi padavine navadno segajo le nekaj kilometrov visoko, poletna nevihta pa lahko preseže 10 km. Rumeni drog nad Rečico ob Savinji kaže 5 in 10 km.</p>
    <p>Višina je groba. Radarski snopi so nad Rečico 1 do 3 km narazen, najnižji je približno 2,4 km visoko, zato nizkih padavin pod njim radar ne izmeri. Kjer višine ni, je obarvana samo črta terena. Višine terena in zaves so petkrat poudarjene.</p>
    <h2>Od kod so podatki</h2>
    <p>Lego in jakost da isti radar kot na <a href="/">naslovnici</a>: ARSO nad Slovenijo in evropski kompozit OPERA okrog nje. Višino izračunam iz posnetkov treh hrvaških radarjev in madžarskega radarja Pogányvár, ker slovenskih prostorskih posnetkov v evropskem odprtem arhivu ni.</p>
    <p>Radar snega in dežja ne loči, jakost v mm/h pa je ocena za dež. Včasih vidi tudi motnjo, ki ni padavina.</p>
    <p class="src">Vir: ARSO in EUMETNET OPERA / Open Radar Data (CC BY 4.0), obdelava Meteorec. Relief: Copernicus GLO-90 DEM, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018. To ni uradno opozorilo; za ukrepanje veljata ARSO in URSZR.</p>
    <noscript><p>Za prikaz je potreben JavaScript. Trenutno vreme je na <a href="/">naslovnici</a>.</p></noscript>
    <p>Sorodno: <a href="/nevihte/">nevihte</a>, <a href="/padavine-karta/">padavinska karta</a>, <a href="/zivi-relief/">živi relief doline</a>.</p>
  </section>
</main>"""


def page():
    schema = "\n".join([
        seo.webpage_schema(URL, TITLE, DESC, date_published=PUBLISHED, image=OG, date_modified=MODIFIED),
        seo.crumbs_schema([("Meteorec", "/"), ("Radar v 3D", None)]),
    ])
    full = seo.SITE + URL
    main = MAIN.replace("@" + "LESTVICA@", "".join(f'<i style="background:{b}"></i>' for b in BARVE))
    return f"""<!DOCTYPE html>
<html lang="sl">
<head>
{seo.GTM_HEAD}
<meta charset="UTF-8">
{seo.GA}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{seo.seo_title(TITLE)}</title>
<link rel="canonical" href="{full}">
<link rel="alternate" hreflang="sl" href="{full}">
<link rel="alternate" hreflang="x-default" href="{full}">
<meta name="description" content="{DESC}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="author" content="Filip Eremita">
<meta name="theme-color" content="#081428">
<meta property="og:type" content="website">
<meta property="og:url" content="{full}">
<meta property="og:site_name" content="Meteorec">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESC}">
<meta property="og:image" content="{OG}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="sl_SI">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{TITLE}">
<meta name="twitter:description" content="{DESC}">
<meta name="twitter:image" content="{OG}">
{schema}
<link rel="stylesheet" href="/fonts/fonts.css?v=c490d62a">
<link rel="stylesheet" href="{ver('/zivi-relief/relief.css')}">
<link rel="stylesheet" href="{ver('/radar-3d/stage.css')}">
<link rel="stylesheet" href="{ver('/radar-3d/radar3d.css')}">
<script src="{ver('/radar-3d/radar3d.js')}" defer></script>
</head>
<body>
{seo.GTM_BODY}
<header class="top">
  <a class="logo" href="/"><img src="/logo.svg" width="30" height="30" alt=""><span>Meteo<b>rec</b></span></a>
  <nav aria-label="Glavna navigacija"><a href="/">Vreme v živo</a><a href="/nevihte/">Nevihte</a></nav>
</header>
{main}
{seo.footer_html()}
</body>
</html>
"""


def stamp_home(text):
    for attr, name in (("data-js", "radar3d.js"), ("data-css", "stage.css")):
        text, n = re.subn(rf'{attr}="{URL}{re.escape(name)}[^"]*"', f'{attr}="{ver(URL + name)}"', text)
        if n != 1:
            raise SystemExit(f"index.html: {attr} za {name} najden {n}-krat.")
    return text


def main():
    seo.write_page("radar-3d/index.html", page(), force=True)
    with open(HOME, encoding="utf-8") as f:
        old = f.read()
    new = stamp_home(old)
    if new != old:
        with open(HOME, "w", encoding="utf-8") as f:
            f.write(new)
    print("  → radar-3d/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
