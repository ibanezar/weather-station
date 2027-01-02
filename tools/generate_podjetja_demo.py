#!/usr/bin/env python3
"""
Predogled nadzorne plošče za stranke (/podjetja/demo/). Kliče ga generate_podjetja_page.py (main).

Moduli (MODULES) pokrivajo VSE postavke paketov: DEMO_COVER preslika vsako postavko iz PACKAGES v modul,
test_podjetja.py pade, če nova postavka nima modula. Živo je samo, kar res meri IREICA1 (zunanje meritve,
napoved MTR, primerjava napovedi); senzorji, ki jih IREICA1 nima (strele, vlaga tal, višina vode, druge
postaje), so VZOREC in tako označeni na kartici. Logika in besedila po dejavnostih: podjetja/demo/demo.js.
"""
import json
import os

import generate_podjetja_page as G

e = G.e
URL = "/podjetja/demo/"
TITLE = "Demo nadzorne plošče za podjetja"
DESC = ("Preizkusite nadzorno ploščo Meteorec: meritve v živo, grafi, opozorila, napoved in dodatni senzorji. "
        "Izberite paket in dejavnost.")
NAMES = {p["id"]: p["name"] for p in G.PACKAGES}
MESECI = ["januar", "februar", "marec", "april", "maj", "junij", "julij", "avgust", "september", "oktober", "november", "december"]

# postavka paketa → moduli, ki jo pokažejo (»Vse iz paketa …« se deduje, zato je ni)
DEMO_COVER = {
    "Vremenska postaja in namestitev": ["zdaj", "stanje"],
    "Osnovne nastavitve": ["stanje"],
    "Javna stran ali vtičnik za vašo spletno stran": ["vticnik"],
    "Nadzorna plošča ali aplikacija": ["graf"],
    "Opozorila na telefon (pozeba, veter, nevihta)": ["opozorila"],
    "Senzor strel in dva senzorja vlage tal": ["strele", "tla"],
    "Lokalna napoved, popravljena z vašimi podatki": ["napoved"],
    "Mesečno poročilo o natančnosti": ["porocilo"],
    "Prednostna podpora": ["stanje"],
    "Dodatni senzorji": ["voda"],
    "Več postaj na več lokacijah": ["postaje"],
    "Nadzorna plošča in opozorila po vaših pravilih": ["pravila"],
}


def monthly_report():
    """Povprečna absolutna napaka najnižje temperature po zaključenih mesecih (≥ 20 noči z vsemi tremi podatki).
    Vrne zadnje tri mesece, tudi kadar je popravek slabši od splošne napovedi."""
    with open(os.path.join(G.ROOT, "forecast_verification.json"), encoding="utf-8") as f:
        v = json.load(f)
    zadnji = max(v)[:7]
    by = {}
    for d, r in v.items():
        a, o, m = ((r.get(k) or {}).get("tmin") for k in ("actual", "open_meteo", "meteorec"))
        if d[:7] < zadnji and None not in (a, o, m):
            by.setdefault(d[:7], []).append((abs(o - a), abs(m - a)))
    return [dict(m=k, n=len(x), om=sum(i for i, _ in x) / len(x), mtr=sum(j for _, j in x) / len(x))
            for k, x in sorted(by.items()) if len(x) >= 20][-3:]


def porocilo_html():
    rep = monthly_report()
    if not rep:
        return '<p class="dm-p">Za poročilo še ni dovolj primerjav.</p>'
    rows = ""
    for r in rep:
        o, m = round(r["om"], 1), round(r["mtr"], 1)
        izid = "popravek boljši" if m < o else ("popravek slabši" if m > o else "enako")
        rows += (f'<tr><th scope="row">{MESECI[int(r["m"][5:]) - 1]} {r["m"][:4]}</th><td>{G.sl(o)} °C</td><td>{G.sl(m)} °C</td>'
                 f'<td>{izid}</td></tr>')
    z = rep[-1]
    slabse = round(z["mtr"], 1) > round(z["om"], 1)
    kom = ("V zadnjem mesecu je bil popravek slabši od splošne napovedi. Poročilo pokaže tudi to." if slabse else
           "Poročilo pokaže vsak mesec, tudi kadar popravek ne pomaga.")
    return (f'<table class="dm-tab"><caption>Povprečna napaka najnižje nočne temperature</caption><thead><tr><th scope="col">Mesec</th>'
            f'<th scope="col">Splošna</th><th scope="col">Popravljena</th><th scope="col">Izid</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="dm-p">{kom} Splošna napoved: Open-Meteo, izdana dan prej.</p>')


def tile(i, lbl, cls=""):
    return f'<div class="dm-tile {cls}"><span>{lbl}</span><b id="d-{i}">–</b></div>'


ZDAJ = ('<div class="dm-tiles">' + tile("temp", "Temperatura", "big") + tile("hum", "Vlaga") + tile("dew", "Rosišče") + tile("wind", "Veter")
        + tile("gust", "Sunki") + tile("rain", "Dež danes") + tile("pres", "Tlak") + "</div>")
STANJE = '''<dl class="dm-dl"><div><dt>Zadnji stik</dt><dd id="d-stik">Nalagam</dd></div>
<div><dt>Postaja</dt><dd id="d-stanje">–</dd></div>
<div><dt>Meritve v 7 dneh</dt><dd id="d-popolnost">–</dd></div>
<div><dt>Podpora</dt><dd id="d-podpora">Vključena v naročnino</dd></div></dl>'''
GRAF = '''<div class="dm-ctl"><div class="dm-seg" role="group" aria-label="Količina" id="g-kol">
<button type="button" data-v="temp" aria-pressed="true">Temperatura</button><button type="button" data-v="gust" aria-pressed="false">Sunki</button><button type="button" data-v="rain" aria-pressed="false">Dež</button><button type="button" data-v="hum" aria-pressed="false">Vlaga</button></div>
<div class="dm-seg" role="group" aria-label="Obdobje" id="g-obd"><button type="button" data-v="24" aria-pressed="true">24 ur</button><button type="button" data-v="168" aria-pressed="false">7 dni</button></div></div>
<div class="dm-chart" id="g-svg"><p class="dm-p">Nalagam meritve.</p></div><p class="dm-p" id="g-opis" aria-live="polite"></p>
<details class="dm-det"><summary>Tabela po dnevih</summary><div class="dm-scroll" id="g-tab"></div></details>'''
OPOZORILA = '''<div class="dm-sl"><label for="o-temp">Mraz: opozori pri</label><output id="o-temp-v" for="o-temp">0 °C</output><input type="range" id="o-temp" min="-10" max="5" step="1" value="0"></div>
<div class="dm-sl"><label for="o-gust">Veter: opozori pri sunkih</label><output id="o-gust-v" for="o-gust">30 km/h</output><input type="range" id="o-gust" min="10" max="80" step="5" value="30"></div>
<p class="dm-p" id="o-izid" aria-live="polite">Nalagam meritve.</p><ul class="dm-list" id="o-log"></ul>
<p class="dm-p">Opozorilo na nevihto nastavimo ob postavitvi.</p>
<button class="btn btn-sm" type="button" id="o-test">Pokaži primer opozorila</button>
<div class="notif dm-notif" id="o-notif" role="status" hidden></div>'''
STRELE = '<div class="dm-chart" id="s-svg"></div><p class="dm-p" id="s-opis"></p>'
TLA = '<div id="t-telo"></div>'
NAPOVED = '<div id="n-telo"><p class="dm-p">Nalagam napoved.</p></div>'
VODA = '<div class="dm-chart" id="v-svg"></div><p class="dm-p" id="v-opis"></p>'
VTICNIK = '''<div class="dm-web"><div class="dm-web-bar" aria-hidden="true"><i></i><i></i><i></i><span>www.vasa-stran.si</span></div>
<div class="dm-web-in"><div class="dm-web-txt" aria-hidden="true"><i></i><i></i><i></i></div>
<div class="dm-wid"><span id="w-ime">Vreme pri nas</span><b id="w-temp">–</b><small id="w-vec">–</small><small id="w-cas"></small></div></div></div>
<p class="dm-p">Obiskovalci vaše spletne strani vidijo vreme na vaši lokaciji.</p>'''
POSTAJE = '<ul class="dm-list dm-st" id="p-telo"></ul>'


def _opts(sel):
    return "".join(f'<option value="{v}"{" selected" if v == sel else ""}>{t}</option>' for v, t in
                   (("temp", "temperatura (°C)"), ("gust", "sunki vetra (km/h)"), ("rain", "dež na uro (mm)"), ("hum", "vlaga (%)")))


def _cond(n, sel, op, val):
    ops = "".join(f'<option value="{v}"{" selected" if v == op else ""}>{t}</option>' for v, t in (("lt", "največ"), ("gt", "najmanj")))
    return (f'<div class="dm-cond"><select id="r{n}-k" aria-label="Pogoj {n}: količina">{_opts(sel)}</select><select id="r{n}-o" aria-label="Pogoj {n}: smer">{ops}</select>'
            f'<input id="r{n}-v" type="number" step="0.5" value="{val}" aria-label="Pogoj {n}: vrednost"></div>')


PRAVILA = (_cond(1, "temp", "lt", 1) + '<label class="dm-in"><input type="checkbox" id="r-in" checked> in hkrati</label>' + _cond(2, "hum", "gt", 90)
           + '<p class="dm-p" id="r-izid" aria-live="polite">Nalagam meritve.</p>')

# id, naslov, najnižji paket, širina (od 12), vir (live = IREICA1, sample = vzorec, mix = oboje), opis, telo
MODULES = [
    ("zdaj", "Zdaj na postaji", "osnovni", 8, "live", "Trenutne meritve na vaši lokaciji.", ZDAJ),
    ("stanje", "Stanje postaje", "osnovni", 4, "live", "Postavimo, nastavimo in spremljamo delovanje.", STANJE),
    ("graf", "Potek meritev", "pro", 8, "live", "Kaj se je dogajalo in kdaj.", GRAF),
    ("opozorila", "Opozorila na telefon", "pro", 4, "live", "Premaknite mejo in poglejte, kaj bi v zadnjih 7 dneh sprožila.", OPOZORILA),
    ("strele", "Strele v okolici", "premium", 4, "sample", "Oddaljenost zaznanih strel v zadnji uri.", STRELE),
    ("tla", "Vlaga tal", "premium", 4, "sample", "Dva senzorja na mestih, ki jih izberete.", TLA),
    ("napoved", "Lokalna napoved", "premium", 4, "live", "Napoved, popravljena z meritvami postaje.", NAPOVED),
    ("porocilo", "Mesečno poročilo o natančnosti", "premium", 6, "live", "Koliko je napoved zgrešila in ali popravek pomaga.", None),
    ("vticnik", "Vtičnik za spletno stran", "osnovni", 6, "live", "Vreme za vaše goste, stranke ali prebivalce.", VTICNIK),
    ("postaje", "Več postaj", "po-meri", 4, "mix", "Vse lokacije na enem mestu.", POSTAJE),
    ("voda", "Višina vode", "po-meri", 4, "sample", "Primer dodatnega senzorja po dogovoru.", VODA),
    ("pravila", "Opozorila po vaših pravilih", "po-meri", 4, "live", "Sestavite pravilo in ga preizkusite na zadnjih 7 dneh.", PRAVILA),
]
BADGE = {"live": ("zivo", "IREICA1"), "sample": ("sample", "Vzorec"), "mix": ("sample", "Delno vzorec")}


def module_html(m):
    mid, title, tier, span, src, desc, body = m
    cls, txt = BADGE[src]
    body = porocilo_html() if mid == "porocilo" else body
    return f'''<section class="dm s{span}" id="m-{mid}" data-tier="{tier}" data-src="{src}" aria-labelledby="mh-{mid}">
<div class="dm-head"><h3 id="mh-{mid}">{e(title)}</h3><span class="dm-src {cls}">{txt}</span></div>
<p class="dm-sub">{e(desc)} <span class="dm-za" hidden>Pomembno za vas</span></p>
<div class="dm-body">{body}</div>
<div class="dm-lock" hidden><p>Na voljo v paketu <strong>{e(NAMES[tier])}</strong></p><button class="btn btn-sm" type="button" data-pokazi="{tier}">Pokaži paket {e(NAMES[tier])}</button></div>
</section>'''


PREDOGLED_DATUM = "25. 12. 2026"   # datum posnetka v podjetja/demo/predogled*.webp; ob novem posnetku popravi


def teaser_html(seg=None):
    """Vabilo na demo za glavno stran in podstrani dejavnosti: posnetek prave demo plošče, označen z datumom."""
    q = f"?segment={seg}" if seg else ""
    return f'''  <section class="band band-alt"><div class="wrap sec" id="demo" aria-labelledby="h-demo">
    <h2 class="rz" id="h-demo">Preizkusite nadzorno ploščo, preden se odločite</h2>
    <p>V demu so meritve naše postaje v živo. Premaknite mejo in poglejte, kdaj bi vas opozorila.</p>
    <figure class="demo-fig rz"><a href="{URL}{q}" data-cta="demo-slika" aria-label="Odprite demo nadzorne plošče"><picture>
      <source media="(max-width:640px)" srcset="/podjetja/demo/predogled-m.webp" width="764" height="996">
      <img src="/podjetja/demo/predogled.webp" alt="Demo nadzorne plošče: trenutne meritve, potek temperature v zadnjih 24 urah in nastavitev opozoril" width="1758" height="1394" loading="lazy" decoding="async"></picture></a>
      <figcaption>Posnetek dema s podatki postaje IREICA1, {PREDOGLED_DATUM}</figcaption></figure>
    <div class="row"><a class="btn" href="{URL}{q}" data-cta="demo">Odprite demo {G.ARROW}</a></div>
  </div></section>

'''


def build_demo():
    schema = [
        {"@context": "https://schema.org", "@type": "WebPage", "@id": G.SITE + URL, "name": TITLE, "description": DESC,
         "url": G.SITE + URL, "inLanguage": "sl", "isPartOf": {"@id": G.SITE + "/#website"}, "image": G.SITE + "/og/podjetja.jpg"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Meteorec", "item": G.SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Za podjetja", "item": G.SITE + G.URL},
            {"@type": "ListItem", "position": 3, "name": "Demo"}]}]
    css = f'<link rel="stylesheet" href="/podjetja/demo/demo.css?v={G.ver("podjetja/demo/demo.css")}">\n'
    head = G.page_head(TITLE, DESC, URL, "index, follow, max-image-preview:large", extra=css + "".join(G.ld(s) for s in schema))
    nav = [(G.URL, "Za podjetja"), (G.URL + "#paketi", "Paketi in cene")]
    pak = "".join(f'<button type="button" data-v="{p["id"]}" aria-pressed="{"true" if p["id"] == "po-meri" else "false"}">{e(p["name"])}</button>' for p in G.PACKAGES)
    seg = "".join(f'<option value="{c["id"]}">{e(c["title"])}</option>' for c in G.CASES)
    bottom = G.bottom_html(G.cfg_json()).replace(
        "</body>", f'<script src="/podjetja/demo/demo.js?v={G.ver("podjetja/demo/demo.js")}" defer></script>\n</body>')
    return head + "<body>\n" + G.top_html(nav, nav) + f'''<main id="vsebina">
<section class="hero demo-hero" aria-labelledby="h1"><div class="wrap">
  <p class="crumbs"><a href="{G.URL}">Za podjetja</a> <span aria-hidden="true">/</span> Demo</p>
  <h1 id="h1">Vaša nadzorna plošča</h1>
  <p class="lead">Izberite dejavnost in paket. Kartice z oznako IREICA1 kažejo prave podatke naše postaje na Rečici ob Savinji, kartice z oznako Vzorec pa senzorje, ki jih dodamo po vaši izbiri.</p>
</div></section>
<div class="demo-bar"><div class="wrap demo-bar-in">
  <div class="demo-f"><label for="d-seg">Dejavnost</label><select id="d-seg">{seg}</select></div>
  <div class="demo-f grow"><span id="d-pak-l">Paket</span><div class="dm-seg" role="group" aria-labelledby="d-pak-l" id="d-pak">{pak}</div></div>
</div></div>
<div class="wrap demo-wrap">
  <h2 class="demo-ime"><span id="d-ime">Vaše podjetje</span></h2>
  <p class="demo-namig" id="d-namig" aria-live="polite"></p>
  <noscript><p class="err">Za demo potrebujete vklopljen JavaScript.</p></noscript>
  <div class="demo-grid">
{chr(10).join(module_html(m) for m in MODULES)}
  </div>
  <div class="demo-cta"><div><strong id="d-cta-t">Ogledujete si paket Po meri.</strong><span>Mesto postaje, senzorje in meje opozoril določimo skupaj ob ogledu.</span></div>
    <div class="row"><a class="btn" id="d-cta" href="#povprasevanje" data-cta="demo-paket">Želim ponudbo za ta paket</a><a class="btn btn-ghost" href="{G.URL}#paketi">Primerjajte pakete</a></div></div>
  <p class="fine">Demo je ponazoritev; razporeditev in senzorje prilagodimo vaši lokaciji. Postaja toče ne zazna. Opozorila so pomoč pri odločanju in ne nadomeščajo uradnih opozoril ARSO.</p>
</div>
''' + G.form_html() + "</main>\n" + bottom
