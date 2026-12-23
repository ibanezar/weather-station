#!/usr/bin/env python3
"""
tools/generate_bozicek_page.py -- /bozicek/ (Božiček nad Slovenijo: igra z 3D letom in napovedjo za sveti večer).

Ročno, brez omrežja. Pot in ure prebere iz bozicek/let.json (tools/bozicek_let.py --pot), napoved bere brskalnik iz
bozicek/vreme.json, zato na strani ni vtipkanih vremenskih številk. Po spremembi prizor.js/let.js/let.css poženi
ta skript (pečat ?v=). Luna: tools/nebo_efemeride.py. Test: tools/test_bozicek.mjs.
"""
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "/bozicek/"
DIR = os.path.join(ROOT, "bozicek")
PUBLISHED = MODIFIED = "2026-12-23"
KRAJI = ["Murska Sobota", "Ptuj", "Krško", "Kočevje", "Novo mesto", "Postojna", "Koper", "Nova Gorica", "Kranjska Gora", "Jesenice", "Ravne na Koroškem", "Maribor",
         "Slovenj Gradec", "Velenje", "Celje", "Mozirje", "Rečica ob Savinji", "Trbovlje", "Ljubljana", "Domžale", "Kranj", "Kredarica"]
esc = html.escape


def ver(name):
    with open(os.path.join(DIR, name), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def ura(m):
    m = int(m + 1e-6)
    return f"{m // 60}.{m % 60:02d}"


def main():
    d = json.load(open(os.path.join(DIR, "let.json"), encoding="utf-8"))
    K = {k[0]: k for k in d["kraji"]}
    n = len(d["kraji"])
    km = f"{d['km'] // 1000}.{d['km'] % 1000:03d}" if d["km"] >= 10000 else str(d["km"])
    title = "Božiček nad Slovenijo: kdaj pride k vam?"
    desc = f"Spremljajte let Božička nad {n} slovenskimi kraji 24. decembra od 18. ure do polnoči. Poiščite svoj kraj, uro preleta in napoved za takrat."
    rows = "".join(f'<tr><th><a href="{URL}?kraj={esc(k.lower())}">{esc(k)}</a></th><td>{ura(K[k][5])}</td></tr>' for k in sorted(KRAJI, key=lambda q: K[q][5]))
    faq = [
        ("Kdaj Božiček leti nad Slovenijo?", f"24. decembra 2026 vzleti ob 18. uri v Hodošu in ob polnoči konča na Kredarici. Vmes obišče {n} krajev. Uro za svoj kraj poiščete v iskalniku na tej strani."),
        ("Ali gre za pravo vreme?", "Da, vreme je prava napoved. Za vsak kraj in uro preleta pokažemo temperaturo, oblačnost, padavine in veter okoli 3 km visoko po modelu, ki ga objavlja Open-Meteo. To je napoved, ne meritev. Pot, ure preleta in lučke so igra."),
        ("Kaj pa, če otroci ob uri preleta še ne spijo?", "Potem gre Božiček najprej k sosedom in se vrne pozneje. Ura pove, kdaj leti mimo, ne kdaj pusti darila."),
        ("Mojega kraja ni na seznamu. Kaj naj naredim?", f"Izberite najbližjega. Na poti je {n} krajev, od katerih je nekaj planinskih, na primer Rogla, Kanin in Velika planina."),
        ("Zakaj leti ravno po tej poti?", f"Pot dolgo {km} km smo izračunali tako, da ne zapravlja časa z ovinki. Hitrost smo popravili za napovedani veter na višini okoli 3 km."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'   # noqa: E731
    line = ' class="c"'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Božiček nad Slovenijo", None)])}
  <h1 class="page-title">Božiček nad Slovenijo</h1>
  <p class="archive-intro">Na sveti večer obišče {n} krajev, od Hodoša do Kredarice. Poiščite svojega in preverite, ob kateri uri leti mimo in kakšno vreme ga čaka.</p>
<div class="bz" id="bz" data-let="{URL}let.json?v={ver("let.json")}" data-vreme="{URL}vreme.json" data-teren="{URL}teren.webp?v={ver("teren.webp")}" data-visine="{URL}visine.webp?v={ver("visine.webp")}" data-glasba="{URL}glasba.mp3?v={ver("glasba.mp3")}" data-jeleni="{URL}jeleni.webp?v={ver("jeleni.webp")}" data-sani="{URL}sani.webp?v={ver("sani.webp")}">
  <section class="bz-oder" id="bz-oder" aria-label="Animacija leta nad Slovenijo">
    <canvas id="bz-gl" aria-hidden="true"></canvas><canvas id="bz-ov" role="img" aria-label="Božiček s sanmi leti nad nočno Slovenijo, za njim se prižigajo lučke krajev"></canvas>
    <div class="bz-zg"><div><div class="bz-ura" id="bz-ura">18.00</div><div class="bz-stanje" id="bz-stanje">24. december</div></div>
      <div class="bz-zdaj"><b id="bz-kje">Pripravljamo sani …</b><span id="bz-vr"></span><span id="bz-stevec"></span></div></div>
    <div class="bz-sp"><input class="bz-cas" id="bz-cas" type="range" min="{d["start"]}" max="{d["konec"]}" value="{d["start"]}" step="1" aria-label="Ura leta">
      <div class="bz-gumbi"><button type="button" id="bz-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj</span></button><button type="button" id="bz-zivo" hidden>V živo</button>
        <button type="button" id="bz-pogled" aria-pressed="false" aria-label="Pogled na vso Slovenijo">{ic('<path d="M9 4 3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500zM9 4v13.500M15 6.500V20"/>'.replace("500", "5"), line)}<span>Vsa Slovenija</span></button>
        <button type="button" class="r" id="bz-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="bz-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="bz-kart">
    <div>
      <h2>Kdaj pride k vam?</h2>
      <p>Vpišite kraj ali ga izberite s seznama.</p>
      <form class="bz-form" id="bz-form"><input id="bz-kraj" list="bz-list" autocomplete="off" enterkeyhint="search" aria-label="Vaš kraj" placeholder="npr. Celje"><datalist id="bz-list"></datalist><button type="submit">Poišči</button></form>
      <p id="bz-say" role="status"></p>
      <p class="bz-op">Pot in ure so igra, vreme pa prava napoved modela za 24. december (Open-Meteo). <span id="bz-osv"></span></p>
    </div>
    <div class="bz-res" id="bz-res" aria-live="polite" hidden>
      <p class="bz-r-kraj" id="bz-r-kraj"></p>
      <div class="bz-r-ura" id="bz-r-ura"></div>
      <div class="bz-r-red" id="bz-r-red"></div>
      <div class="bz-r-vr" id="bz-r-vr"><div class="i"><svg viewBox="0 0 24 24" id="bz-r-ik" aria-hidden="true"></svg><b id="bz-r-t"></b><span id="bz-r-nebo"></span></div><div><b id="bz-r-v"></b><span id="bz-r-vs"></span></div></div>
      <p id="bz-r-misel"></p>
      <div class="bz-akc"><button type="button" id="bz-glej">Poglej prelet</button><button type="button" id="bz-deli">Deli</button><button type="button" id="bz-shrani">Shrani sliko</button></div>
    </div>
  </section>
  <noscript><p>Animacija potrebuje JavaScript. Ure za večje kraje so v tabeli spodaj.</p></noscript>
</div>
  <h2>Ure preleta za večje kraje</h2>
  <p class="archive-intro">Božiček vzleti 24. decembra ob 18. uri v Hodošu. Čez Koper leti ob {ura(K["Koper"][5])}, čez Maribor ob {ura(K["Maribor"][5])}, čez Celje ob {ura(K["Celje"][5])} in čez Ljubljano ob {ura(K["Ljubljana"][5])}. Ob polnoči je na Kredarici.</p>
  <table class="stats"><tr><th>Kraj</th><th>Ura preleta</th></tr>{rows}</table>
  <h2>Kaj je res in kaj je igra</h2>
  <p class="archive-intro">Relief je pravi: narisan je iz satelitskega modela višin, sneg v gorah pa je približno tam, kjer so ga 23. decembra izmerile postaje ARSO. Oblaki v animaciji sledijo napovedi in se čez večer spreminjajo. Lučke stojijo tam, kjer so kraji, njihova razporeditev okoli središča je izmišljena. Luna bo v resnici stala više in bolj proti vzhodu kot na sliki, skoraj polna pa bo zares.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <p class="muted-note">Napoved: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0). Relief: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, zagotavljata EU in ESA; vse pravice pridržane. Kraji: GeoNames (CC BY 4.0). 3D-modeli Božička, sani in jelena: Grab3D (CC0). Glasba: P. I. Čajkovski, Ples sladkorne vile, izvedba <a href="https://incompetech.com/" rel="noopener">Kevin MacLeod (incompetech.com)</a>, <a href="https://creativecommons.org/licenses/by/3.0/deed.sl" rel="license noopener">CC BY 3.0</a>, skrajšan uvod. Meja: Natural Earth. Višina snega: Vir: ARSO. Senčenje, vprega in izris so naši.</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Beli božiči od leta 1961 →</a>
      <a href="/bela-recica/" class="mtn-avk-link">Bo letos bel božič? →</a>
      <a href="/zivi-relief/" class="mtn-avk-link">Živi relief doline →</a>
      <a href="/nebo-nocoj/" class="mtn-avk-link">Nebo nocoj →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}prizor.js?v={ver("prizor.js")}" defer></script>
<script src="{URL}let.js?v={ver("let.js")}" defer></script>'''
    img = f"{seo.SITE}/og/bozicek-sani.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Božiček nad Slovenijo", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}let.css?v={ver("let.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    page = seo.page_shell(title, desc, URL, head, body, og_image=img)
    assert page.count('src="/logo.svg"') == 1
    # kapa je v svoji datoteki: /logo.svg si brskalniki zapomnijo za leto dni
    seo.write_page("bozicek/index.html", page.replace('src="/logo.svg"', f'src="{URL}logo-kapa.svg?v={ver("logo-kapa.svg")}"'), force=True)
    print(f"✓ {URL}: {n} krajev, {km} km")


if __name__ == "__main__":
    main()
