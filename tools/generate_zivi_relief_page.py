#!/usr/bin/env python3
"""
tools/generate_zivi_relief_page.py — /zivi-relief/: osenčen relief doline, obarvan po temperaturi na višini.

Risbo, drsnik in žive meritve vodi ročno pisani zivi-relief/relief.js (podatki: relief.json, napoved.json, primeri.json).
Ta skript zapiše HTML: povzetek napovedi za iskalnike, dateModified (čas prenosa napovedi) in pečate ?v= za JS/CSS
(Cloudflare ju hrani leto dni). Iste pečate vpiše v kartico na naslovnici (index.html, #relief-card).

Teče v zima-forecast.yml takoj za tools/build_relief_napoved.py. Po spremembi relief.js/stage.css ga poženi ročno.

Usage:  python3 tools/generate_zivi_relief_page.py
"""
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_relief_napoved as rn  # noqa: E402
import generate_seo_pages as seo  # noqa: E402
import relief_kraji as rk  # noqa: E402
from winter_engine import LOCAL_TZ  # noqa: E402

URL = "/zivi-relief/"
PUBLISHED = "2026-12-22"
TITLE = "Živi relief doline: inverzija in temperatura po višini"
DESC = ("Relief Zgornje Savinjske doline, obarvan po temperaturi na višini: inverzija, ničta izoterma, meja sneženja "
        "in megla za 24 ur, tudi za Mozirje, Ljubno, Luče in Solčavo.")
OG = f"{seo.SITE}/og/zivi-relief.jpg"
HOME = os.path.join(seo.ROOT, "index.html")


def ver(name):
    with open(os.path.join(rn.DIR, name), "rb") as f:
        return f"{URL}{name}?v={hashlib.md5(f.read()).hexdigest()[:8]}"


def st(v):
    return str(round(v)).replace("-", "–")


def dan_ura(t):
    d = datetime.datetime.fromisoformat(t)
    return f"{d.day}. {d.month}. ob {d.hour}. uri"


def na_visini(u, z):
    """Linearno med vozli profila, kot tempAt() v relief.js."""
    pts = list(zip(u["z"], u["c"]))
    for (z0, c0), (z1, c1) in zip(pts, pts[1:]):
        if z <= z1:
            return c0 + (c1 - c0) * (z - z0) / (z1 - z0)
    return pts[-1][1]


def razpon(vals, enota):
    lo, hi = min(vals), max(vals)
    return f"približno {st(lo)} {enota}" if round(lo) == round(hi) else f"od {st(lo)} do {st(hi)} {enota}"


def kratko(nap):
    ure = nap["ure"][:25]
    izd = datetime.datetime.fromisoformat(nap["izdano"]).astimezone(LOCAL_TZ)
    s = [f"Po napovedi modela, preneseni {izd.day}. {izd.month}. ob {izd.hour}.{izd.minute:02d}, bo v 24 urah na dnu "
         f"doline {razpon([u['c'][0] for u in ure], '°C')}, na višini 1500 m pa "
         f"{razpon([na_visini(u, 1500) for u in ure], '°C')}."]
    m = max(ure, key=lambda u: u["inv"] or 0)
    if (m["inv"] or 0) >= 1:
        s.append(f"Inverzija bo najizrazitejša {dan_ura(m['t'])}, ko bo zrak nad dolino do {st(m['inv'])} °C toplejši kot na dnu.")
    else:
        s.append("Izrazite inverzije model ne napoveduje.")
    iz = [round(u["izoterma"], -1) for u in ure if u["izoterma"] is not None]
    if iz:
        s.append(f"Ničta izoterma bo {razpon(iz, 'm')}.")
    return " ".join(s).replace(" °C", "\u00a0°C").replace(" m ", "\u00a0m ").replace(" m.", "\u00a0m.")


MAIN = """<main>
  <div class="head">
    <nav class="crumbs" aria-label="Drobtine"><a href="/">Meteorec</a> › <span aria-current="page">Živi relief</span></nav>
    <h1>Tu spodaj je drugače.</h1>
    <p class="verdict" id="zr-verdict" aria-live="polite">Nalagam podatke …</p>
  </div>

  <div class="places" role="group" aria-label="Kraj">
@KRAJI@
  </div>

  <div class="zr-stage" id="zr-stage">
    <canvas id="zr-cv" role="img" aria-label="Relief Zgornje Savinjske doline proti severozahodu, obarvan po temperaturi na višini."></canvas>
    <div class="zr-peak" id="zr-pk0" hidden></div>
    <div class="zr-peak" id="zr-pk1" hidden></div>
    <div class="zr-peak" id="zr-pk2" hidden></div>
    <div class="zr-peak" id="zr-pk3" hidden></div>
    <div class="zr-edge" id="zr-edge" hidden></div>
    <div class="zr-st" id="zr-st" hidden><i class="zr-dot"></i><span class="zr-chip"><b id="zr-st-t"></b><small id="zr-st-s"></small></span></div>
  </div>

  <div class="panel">
    <div class="time">
      <button type="button" class="play" id="zr-play" aria-label="Predvajaj 24 ur" disabled>
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path id="zr-play-ic" d="M7 4.5v15l12-7.5z" fill="currentColor"/></svg>
      </button>
      <div class="track">
        <label for="zr-hr" id="zr-when">&nbsp;</label>
        <input type="range" id="zr-hr" min="0" max="24" step="1" value="0" disabled>
        <div class="ticks" id="zr-ticks" aria-hidden="true"></div>
      </div>
    </div>

    <div class="legend">
      <span class="lg-name">Barva pobočij: temperatura na tej višini (model)</span>
      <div class="lg-bar" id="zr-lg-bar"></div>
      <div class="lg-num" id="zr-lg-num"></div>
    </div>

    <div class="modes" id="zr-modes" role="group" aria-label="Prikazani podatki">
      <button type="button" data-mode="zivo" aria-pressed="true">Zdaj in 24 ur</button>
      <button type="button" data-mode="inverzija" aria-pressed="false">Inverzija, 3. 12. 2026</button>
      <button type="button" data-mode="obicajen" aria-pressed="false">Običajen dan, 23. 11. 2026</button>
    </div>
    <p class="note" id="zr-note"></p>
  </div>

  <div class="facts">
    <section><h2>Izmerjeno</h2><dl id="zr-f-meas"></dl><p id="zr-f-meas-n"></p></section>
    <section><h2>Po modelu</h2><dl id="zr-f-mod"></dl><p id="zr-f-mod-n"></p></section>
    <section><h2>Megla je sklep</h2><p id="zr-f-fog"></p></section>
  </div>

  <section class="about">
    <h2>Naslednjih 24 ur na kratko: Rečica ob Savinji</h2>
    <p>@KRATKO@</p>
    <h2>Kaj gledate</h2>
    <p><span id="zr-view">Pogled čez Rečico ob Savinji proti severozahodu.</span> Oblika hribov je resnična, <strong>višine so poudarjene 1,5-krat</strong>. Izmerjena je samo polna svetla točka na dnu, in to v dveh krajih: temperatura zunanjega zraka na Rečici (postaja IREICA1) in v Gornjem Gradu (cestna postaja DRSI). Drugod je točka votla in kaže model. Barve pobočij so <strong>model</strong> (Open-Meteo): temperatura pri tleh in na treh višinah v prostem zraku, vmes je prehod enakomeren. Tik ob pobočju je lahko drugače.</p>
    <p id="zr-rules"></p>
    <p>Ničta izoterma je višina, nad katero je po modelu pod lediščem. Ko so napovedane padavine, je namesto nje narisana <a href="/zima/meja-snezenja/">meja sneženja</a>.</p>
    <p class="src">Relief: Copernicus GLO-30 DEM, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018. Napoved: Open-Meteo. Meritvi v Gornjem Gradu in na Črnivcu: DRSI. To ni uradna napoved.</p>
    <noscript><p>Za prikaz reliefa je potreben JavaScript. Trenutno vreme je na <a href="/">naslovnici</a>.</p></noscript>
    <p>Sorodno: <a href="/zima/nad-meglo/">nad meglo</a>, <a href="/jutro-v-dolini/">jutro v dolini</a>, <a href="/vreme-v-gorah/">vreme v gorah</a>.</p>
  </section>
</main>"""


def gumbi():
    return "\n".join(f'    <button type="button" data-kraj="{i}" aria-pressed="{"true" if i == "recica" else "false"}">{n}</button>'
                     for i, n in [("recica", "Rečica")] + [(k["id"], k["ime"].replace(" ob Savinji", "")) for k in rk.kraji()])


def page(nap):
    dm = datetime.datetime.fromisoformat(nap["izdano"]).astimezone(LOCAL_TZ).date().isoformat()
    schema = "\n".join([
        seo.webpage_schema(URL, TITLE, DESC, date_published=PUBLISHED, image=OG, date_modified=dm),
        seo.crumbs_schema([("Meteorec", "/"), ("Živi relief", None)]),
    ])
    full = seo.SITE + URL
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
<link rel="stylesheet" href="{ver('stage.css')}">
<link rel="stylesheet" href="{ver('relief.css')}">
<link rel="preload" href="{URL}relief.json" as="fetch" crossorigin>
<script src="{ver('relief.js')}" defer></script>
</head>
<body>
{seo.GTM_BODY}
<header class="top">
  <a class="logo" href="/"><img src="/logo.svg" width="30" height="30" alt=""><span>Meteo<b>rec</b></span></a>
  <nav aria-label="Glavna navigacija"><a href="/">Vreme v živo</a><a href="/zima/">Zima</a></nav>
</header>
{MAIN.replace('@' + 'KRATKO@', kratko(nap)).replace('@' + 'KRAJI@', gumbi())}
{seo.footer_html()}
</body>
</html>
"""


def stamp_home(text):
    """Pečata v kartici na naslovnici (data-js, data-css)."""
    for attr, name in (("data-js", "relief.js"), ("data-css", "stage.css")):
        text, n = re.subn(rf'{attr}="{URL}{re.escape(name)}[^"]*"', f'{attr}="{ver(name)}"', text)
        if n != 1:
            raise SystemExit(f"index.html: {attr} za {name} najden {n}-krat.")
    return text


def main():
    with open(os.path.join(rn.DIR, "napoved.json"), encoding="utf-8") as f:
        nap = json.load(f)
    seo.write_page("zivi-relief/index.html", page(nap), force=True)
    with open(HOME, encoding="utf-8") as f:
        old = f.read()
    new = stamp_home(old)
    if new != old:
        with open(HOME, "w", encoding="utf-8") as f:
            f.write(new)
    print("  → zivi-relief/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
