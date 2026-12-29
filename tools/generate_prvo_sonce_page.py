#!/usr/bin/env python3
"""
tools/generate_prvo_sonce_page.py -- /prvo-sonce/ (Prvo sonce leta 2027: kdaj sonce 1. januarja doseže vaš kraj).

Ročno, brez omrežja. Ure bere iz prvo-sonce/kraji.json (tools/build_prvo_sonce.py kraji), napoved bere brskalnik iz
prvo-sonce/vreme.json (tools/prvo_sonce_vreme.py), zato na strani ni vtipkanih vremenskih številk. Zapiše tudi
prvo-sonce/ure-po-krajih.csv za medije. Po spremembi prizor.js/sonce.js/sonce.css poženi ta skript (pečat ?v=).
Test: tools/test_prvo_sonce.mjs.
"""
import csv
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "/prvo-sonce/"
DIR = os.path.join(ROOT, "prvo-sonce")
PUBLISHED = MODIFIED = "2026-12-25"
VECJI = ["Murska Sobota", "Ptuj", "Maribor", "Krško", "Kranj", "Jesenice", "Kočevje", "Domžale", "Koper", "Nova Gorica", "Velenje", "Ljubljana", "Slovenj Gradec",
         "Novo mesto", "Celje", "Rečica ob Savinji", "Postojna", "Trbovlje", "Kamnik", "Bovec", "Kranjska Gora", "Tržič"]
esc = html.escape


def ver(name):
    with open(os.path.join(DIR, name), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def ura(m):
    """Isto zaokroževanje kot ura() v sonce.js (test_prvo_sonce.mjs)."""
    m = int(m + .5)
    return f"{m // 60}.{m % 60:02d}"


def main():
    d = json.load(open(os.path.join(DIR, "kraji.json"), encoding="utf-8"))
    vsi, V = d["kraji"], d["vrhovi"]
    K = {k[0]: k for k in vsi}
    n = len(vsi)
    ima = [k for k in vsi if k[5] is not None]
    brez = [k[0] for k in vsi if k[5] is None]
    do8 = sum(k[5] < 480 for k in ima)
    hribi = [k for k in ima if k[5] - k[8] >= 60]
    zadnji = ima[-1]
    U = lambda i: ura(K[i][5])                                                                        # noqa: E731
    title = "Prvo sonce leta 2027: kdaj posije pri vas?"
    desc = f"Ob kateri uri bo 1. januarja 2027 sonce doseglo vaš kraj? Izračun za {n} slovenskih krajev, ki upošteva tudi hribe okoli njih."
    link = lambda k: f'<a href="{URL}?kraj={esc(k.lower())}">{esc(k)}</a>'                             # noqa: E731
    vr = lambda k: f"<tr><th>{link(k[0])}</th><td>{ura(k[5])}</td></tr>"                                # noqa: E731
    tab = lambda r: '<table class="stats"><tr><th>Kraj</th><th>Prvo sonce</th></tr>' + "".join(map(vr, r)) + "</table>"   # noqa: E731
    vse = "".join(f"<tr><th>{link(k[0])}</th><td>{ura(k[5]) if k[5] is not None else 'ga ta dan ne doseže'}</td></tr>" for k in sorted(vsi, key=lambda q: q[0].translate(str.maketrans("ČŠŽčšž", "CSZcsz"))))
    vrh = "".join(f"<tr><th>{esc(v[0])}</th><td>{ura(v[2])}</td></tr>" for v in V)
    assert len(brez) == 1, brez
    faq = [
        ("Kje v Sloveniji sonce leta 2027 posije najprej?", f"Na vrhovih, ki imajo prost pogled proti jugovzhodu. Po izračunu ga med {ura(V[0][2])} in {ura(V[4][2])} skoraj hkrati dobijo {V[0][0]} v Gorjancih, {V[1][0]}, {V[2][0]}, {V[3][0]} in {V[4][0]}. Razlike med njimi so manjše od minute, zato enega samega zmagovalca ne moremo razglasiti. Med {n} kraji na seznamu je prva {ima[0][0]}, ob {ura(ima[0][5])}."),
        ("Zakaj se ura razlikuje od koledarskega vzhoda?", f"Koledar računa z ravnim obzorjem. V resnici mora sonce najprej pogledati čez hrib. V {n} krajih smo našli {len(hribi)} takih, kjer hribi sonce zadržijo za uro ali več."),
        ("Za kateri del kraja velja ura?", "Za polovico naselja. Takrat sonce obsije polovico pozidanih točk v kraju. V dolinah je razlika med prvim in zadnjim delom kraja lahko velika, zato poleg ure napišemo tudi razpon."),
        ("Kako natančen je izračun?", "Na odprtem je običajno natančen na nekaj minut. Pod strmim hribom lahko že majhna razlika v višini grebena uro premakne precej bolj. Dreves, hiš in blokov ob vašem oknu izračun ne pozna. Z meritvami ga še nismo preverili."),
        ("Kaj pa, če bo 1. januarja oblačno?", "Potem ob tej uri sonca ne boste videli. Ura pove, kdaj bi posijalo ob jasnem nebu. Napoved za posamezen kraj na strani objavimo 28. decembra in jo do novega leta osvežujemo."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line = ' class="c"'
    data = " ".join(f'data-{a}="{URL}{f}?v={ver(f)}"' for a, f in [("kraji", "kraji.json"), ("obzorja", "obzorja.json"), ("barva", "barva.webp"), ("barva-m", "barva-m.webp"), ("relief", "relief.webp"), ("relief-m", "relief-m.webp"), ("visine", "visine.webp"), ("luci", "luci.bin"), ("glasba", "glasba.mp3")] if os.path.exists(os.path.join(DIR, f)))
    glasba = ''' Glasba: Edvard Grieg, Jutro (Peer Gynt), izvedba Musopen Symphony Orchestra (Češki narodni simfonični orkester), <a href="https://commons.wikimedia.org/wiki/File:Musopen_-_Morning.ogg" rel="noopener">javna last</a>.''' if os.path.exists(os.path.join(DIR, "glasba.mp3")) else ""
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1150" style="border:0" title="Prvo sonce leta 2027" allow="geolocation; fullscreen; web-share" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Prvo sonce leta 2027", None)])}
  <h1 class="page-title">Prvo sonce leta 2027</h1>
  <p class="archive-intro">Božiček je lučke prižgal, novoletno sonce jih ugasne. Poiščite svoj kraj in preverite, kdaj ga 1. januarja doseže prvi žarek.</p>
<div class="ps" id="ps" {data} data-vreme="{URL}vreme.json">
  <section class="ps-oder" id="ps-oder" aria-label="Animacija prvega jutra leta nad Slovenijo">
    <div class="ps-zg"><div><div class="ps-ura" id="ps-ura">7.22</div><div class="ps-stanje" id="ps-stanje">1. januar 2027</div></div>
      <div class="ps-st"><b><span id="ps-n">0</span> od {n}</b>krajev že ima sonce<strong id="ps-kdo"></strong></div></div>
    <div class="ps-slika" id="ps-slika"><canvas id="ps-gl" aria-hidden="true"></canvas><canvas id="ps-ov" role="img" aria-label="Pokrajina Slovenije ob sončnem vzhodu: svetloba se širi z vrhov v doline, lučke krajev ugašajo"></canvas></div>
    <div class="ps-sp"><input class="ps-cas" id="ps-cas" type="range" min="442" max="780" value="442" step="1" aria-label="Ura">
      <div class="ps-gumbi"><button type="button" id="ps-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj</span></button><button type="button" id="ps-zivo" hidden>V živo</button>
        <button type="button" id="ps-vsa" hidden>{ic('<path d="M9 4 3 6.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5zM9 4v13.5M15 6.5V20"/>', line)}<span>Vsa Slovenija</span></button>
        <button type="button" class="r" id="ps-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="ps-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="ps-kart">
    <div>
      <h2>Kdaj posije pri vas?</h2>
      <p>Vpišite kraj ali ga izberite s seznama.</p>
      <form class="ps-form" id="ps-form"><input id="ps-kraj" list="ps-list" autocomplete="off" enterkeyhint="search" aria-label="Vaš kraj" placeholder="npr. Celje"><datalist id="ps-list"></datalist><button type="submit">Poišči</button></form>
      <button type="button" class="ps-moja" id="ps-moja" hidden>{ic('<circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>')}Uporabi mojo lokacijo</button>
      <p id="ps-say" role="status"></p>
      <p class="ps-op">Izračun na podlagi reliefa ob jasnem nebu, ni napoved vremena.</p>
    </div>
    <div class="ps-res" id="ps-res" aria-live="polite" hidden>
      <p class="ps-r-kraj" id="ps-r-kraj"></p>
      <div class="ps-r-ura" id="ps-r-ura"></div>
      <p id="ps-r-opis"></p><p id="ps-r-kam"></p><p id="ps-r-vr" hidden></p>
      <div class="ps-akc"><button type="button" id="ps-glej">Poglej jutro</button><button type="button" id="ps-deli">Deli</button><button type="button" id="ps-shrani">Shrani sliko</button></div>
    </div>
    <figure class="ps-pano" id="ps-pano-o" hidden><canvas id="ps-pano" role="img" aria-label="Obzorje proti jugovzhodu in pot sonca 1. januarja"></canvas>
      <figcaption>Obzorje, kot ga vidi vaš kraj, in pot sonca 1. januarja. Hribi so izračunani iz modela višin, po višini so raztegnjeni.</figcaption></figure>
  </section>
  <noscript><p>Animacija potrebuje JavaScript. Ure za vse kraje so v tabelah spodaj.</p></noscript>
</div>
<p class="ps-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Prvo sonce leta 2027, Meteorec</a></p>
  <h2>Ure za večje kraje</h2>
  <p class="archive-intro">Do 8. ure ima sonce {do8} od {n} krajev. Maribor ga dobi ob {U("Maribor")}, Ljubljana ob {U("Ljubljana")}, Koper ob {U("Koper")} in Celje ob {U("Celje")}. Med zadnjimi je {zadnji[0]}, ob {ura(zadnji[5])}. Polovica Solčave je po izračunu ta dan brez sonca.</p>
  {tab(sorted((K[k] for k in VECJI), key=lambda q: q[5]))}
  <details class="ps-vsi"><summary>Vsi kraji po abecedi</summary><table class="stats"><tr><th>Kraj</th><th>Prvo sonce</th></tr>{vse}</table></details>
  <div class="ps-dve"><div><h2>Najprej na vrhovih</h2>
  <p class="archive-intro">Prvi žarek je najprej na vrhovih s prostim pogledom proti jugovzhodu.</p>
  <table class="stats"><tr><th>Vrh</th><th>Prvo sonce</th></tr>{vrh}</table></div>
  <div><h2>Kje bodo čakali najdlje</h2>
  <p class="archive-intro">Sonce je 1. januarja nizko, zato hrib na jugu zadrži jutro tudi do poldneva.</p>
  {tab(ima[-12:][::-1])}</div></div>
  <h2>Kaj je izračunano in kaj ponazorjeno</h2>
  <p class="archive-intro">Ure, relief, sence in lega sonca so izračunani. Lučke stojijo na mestih, kjer so v resnici hiše. Megla v kotlinah je ponazorjena in ni napoved. Barve so plakatne: modra je senca, rumena in krem sta osončeni deli, rdeč rob pa kaže, kje je sonce posijalo pred nekaj minutami. Snežna meja v gorah je približno tam, kjer so sneg 23. decembra izmerile postaje ARSO. Hribi so v animaciji {"2,2"}-krat višji kot v resnici, sonce pa je temu prilagojeno, zato vzide za pravim grebenom.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Za medije</h2>
  <p class="archive-intro">Ure lahko objavite z navedbo »Meteorec« in povezavo na to stran. Vse so v <a href="{URL}ure-po-krajih.csv" download>preglednici CSV</a>. Animacijo z iskalnikom vdelate s to kodo:</p>
  <code class="ps-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Relief: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, zagotavljata EU in ESA; vse pravice pridržane. Pozidava in satelitska slika: © ESA WorldCover 2021, vsebuje spremenjene podatke Copernicus Sentinel (CC BY 4.0). Kraji: GeoNames (CC BY 4.0), nekaj leg je popravljenih. Napoved: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0). Meja: Natural Earth. Višina snega: Vir: ARSO.{glasba} Izračun in izris sta naša.</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/sonce-v-dolini/" class="mtn-avk-link">Koliko sonca dobi dolina? →</a>
      <a href="/brez-sonca/" class="mtn-avk-link">Kraji brez sonca →</a>
      <a href="/dolzina-dneva/" class="mtn-avk-link">Dolžina dneva →</a>
      <a href="/bozicek/" class="mtn-avk-link">Božiček nad Slovenijo →</a>
      <a href="/nebo-nocoj/" class="mtn-avk-link">Nebo nocoj →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}prizor.js?v={ver("prizor.js")}" defer></script>
<script src="{URL}sonce.js?v={ver("sonce.js")}" defer></script>'''
    img = f"{seo.SITE}/og/prvo-sonce-2027.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Prvo sonce leta 2027", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}sonce.css?v={ver("sonce.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("prvo-sonce/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    with open(os.path.join(DIR, "ure-po-krajih.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(["kraj", "prvo sonce (polovica naselja)", "prvi deli naselja", "zadnji deli naselja", "vzhod na ravnem obzorju", "nadmorska višina (m)"])
        for k in vsi:
            w.writerow([k[0], *(ura(t) if t is not None else "do 14. ure ne" for t in (k[5], k[6], k[7], k[8])), k[4]])
    print(f"✓ {URL}: {n} krajev, do 8. ure {do8}, ura ali več zaradi hribov {len(hribi)}, zadnji {zadnji[0]} {ura(zadnji[5])}, brez {brez}")


if __name__ == "__main__":
    main()
