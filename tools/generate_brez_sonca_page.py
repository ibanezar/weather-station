#!/usr/bin/env python3
"""
tools/generate_brez_sonca_page.py -- /brez-sonca/ (Kraji brez sonca: katere hiše so pozimi brez neposrednega sonca in kdaj se vrne).

Ročno, brez omrežja. Vse številke bere iz brez-sonca/naselja.json (tools/build_brez_sonca.py naselja). Po spremembi maketa.js,
brezsonca.js, brezsonca.css ali ploščic p/ poženi ta skript (pečat ?v=). Test: tools/test_brez_sonca.mjs.
"""
import datetime
import hashlib
import html
import json
import math
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "/brez-sonca/"
DIR = os.path.join(ROOT, "brez-sonca")
PUBLISHED = MODIFIED = "2026-12-25"
PRIVZETO = "cezsoca"
IZBOR = ["cezsoca", "solcava", "jesenice", "ukanc", "kropa", "robic", "trenta"]
MESR = ["januarja", "februarja", "marca", "aprila", "maja", "junija", "julija", "avgusta", "septembra", "oktobra", "novembra", "decembra"]
esc = html.escape


def ver(*names):
    h = hashlib.md5()
    for n in names:
        with open(os.path.join(DIR, n), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:8]


def goli(s):
    """Isto kot goli() v brezsonca.js."""
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)).replace("đ", "d")
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s))


def datum(d, kratko=False):
    t = datetime.date(2026, 12, 21) + datetime.timedelta(math.floor(d + .5))
    return f"{t.day}. {t.month}." if kratko else f"{t.day}. {MESR[t.month - 1]}"


def sredina(s):
    v = [ord(c) - 35 for c in s]
    n = len(v)
    return (v[(n - 1) // 2] + v[n // 2]) / 2


def tis(n):
    return f"{n:,}".replace(",", ".") if n >= 10000 else str(n)


def pl(n, a, b, c, d):
    m = n % 100
    return a if m == 1 else b if m == 2 else c if m in (3, 4) else d


def main():
    P = json.load(open(os.path.join(DIR, "naselja.json"), encoding="utf-8"))
    st = {}
    for v in P["n"]:
        st[goli(v[0])] = st.get(goli(v[0]), 0) + 1
    N = []
    for v in P["n"]:
        k = dict(ime=v[0], obcina=P["obcine"][v[1]], his=v[4], med=v[5], brez=0)
        k["dvoj"] = st[goli(v[0])] > 1 and k["ime"] != k["obcina"]
        k["slug"] = goli(f"{v[0]} ({k['obcina']})") if k["dvoj"] else goli(v[0])
        if len(v) > 8 and v[8]:
            k.update(brez=v[8], r0=v[9], r1=v[10], dni=v[11], maks=v[12], vrne=sredina(v[13]), zadnja=ord(v[13][-1]) - 35, gre=1 - math.floor(sredina(v[14]) + .5))
        N.append(k)
    S = [k for k in N if k["brez"]]
    po = {k["slug"]: k for k in N}
    vsaj10 = sorted((k for k in S if k["brez"] >= 10 and k["brez"] * 2 >= k["his"]), key=lambda k: -k["dni"])
    najvec = sorted(S, key=lambda k: -k["brez"])
    maks = max(S, key=lambda k: k["maks"])
    pol = sum(k["brez"] * 2 >= k["his"] for k in S)
    cz, so = po["cezsoca"], po["solcava"]
    ime = lambda k: esc(k["ime"]) + (f" ({esc(k['obcina'])})" if k["dvoj"] else "")                      # noqa: E731
    link = lambda k: f'<a href="{URL}?kraj={k["slug"]}" data-kraj="{k["slug"]}">{ime(k)}</a>'             # noqa: E731
    title = "Kraji brez sonca: kje ga pozimi ni in kdaj se vrne"
    desc = f"V Sloveniji je na najkrajši dan brez neposrednega sonca {P['brez']} hiš. Poiščite svoje naselje in preverite, kdaj se sonce vrne."
    faq = [
        ("Kje v Sloveniji pozimi sonca ni najdlje?", f"Med naselji, kjer je brez sonca vsaj deset hiš in vsaj polovica vseh, je po izračunu na prvem mestu {vsaj10[0]['ime']}: pri polovici takih hiš sonca ni {vsaj10[0]['dni']} dni ali več. Sledita {vsaj10[1]['ime']} ({vsaj10[1]['dni']} dni) in {vsaj10[2]['ime']} ({vsaj10[2]['dni']} dni). Najdaljša senca pri posamezni hiši traja {maks['maks']} dni, v naselju {maks['ime']}."),
        ("Koliko hiš v Sloveniji je pozimi brez sonca?", f"Na najkrajši dan, 21. decembra, po izračunu {P['brez']} od {tis(P['his'])} hišnih številk, torej manj kot ena od sto. Če je obzorje v resnici za stopinjo nižje ali višje, kot ga izračuna model, je takih hiš od {P['razpon'][0]} do {P['razpon'][1]}. Raztresene so po {len(S)} naseljih."),
        ("Zakaj nekatere vasi pozimi nimajo sonca?", "Opoldne 21. decembra je sonce v Sloveniji le okoli 20 stopinj nad obzorjem. Če je južno od hiše strm hrib, ga sonce ne preseže. Z daljšanjem dneva se dviga in sčasoma pokuka čez greben."),
        ("Sonce pri nas izgine prej ali se vrne pozneje. Zakaj?", "Izračun pozna hribe in gozd, ne pa sosednje hiše, smreke za plotom in nadstropja. Prvih 150 metrov okoli hiše je izpuščenih. V pritličju ali za visokim drevjem je lahko sonca precej manj, v zgornjem nadstropju več."),
        ("Ali je upoštevana megla?", "Ne. Izračun velja za jasno nebo in pove le, ali je sonce sploh nad hribom. Megle in oblakov ne pozna."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line = ' class="c"'
    glasba = os.path.exists(os.path.join(DIR, "glasba.mp3"))
    pl_v = hashlib.md5("".join(f"{n}{os.path.getsize(os.path.join(DIR, 'p', n))}" for n in sorted(os.listdir(os.path.join(DIR, "p")))).encode()).hexdigest()[:8]
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1250" style="border:0" title="Kraji brez sonca" allow="geolocation; fullscreen; web-share" loading="lazy"></iframe>'
    vr1 = "".join(f'<tr><th>{link(k)}</th><td class="st">{k["dni"]}</td><td class="st">{datum(k["vrne"], True)}</td></tr>' for k in vsaj10[:15])
    vr2 = "".join(f'<tr><th>{link(k)}</th><td class="st">{k["brez"]} od {k["his"]}</td><td class="st">{datum(k["zadnja"], True)}</td></tr>' for k in najvec[:15])
    red = str.maketrans("ČŠŽčšž", "CSZcsz")
    vse = "".join(f'<tr><th>{link(k)}</th><td class="st">{k["brez"]} od {k["his"]}</td><td class="st">{k["dni"]}</td><td class="st">{datum(k["zadnja"], True)}</td></tr>' for k in sorted(S, key=lambda k: k["ime"].translate(red)))
    izbor = "".join(f'<button type="button" data-kraj="{s}" aria-pressed="{"true" if s == PRIVZETO else "false"}">{ime(po[s])}</button>' for s in IZBOR)
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Kraji brez sonca", None)])}
  <h1 class="page-title">Kraji brez sonca</h1>
  <p class="archive-intro"><span data-bs-danes>21. decembra je v Sloveniji brez neposrednega sonca {P["brez"]} hiš.</span> Poiščite svoje naselje in preverite, kdaj sonce spet pogleda čez hrib.</p>
<div class="bs" id="bs" data-kraj="{PRIVZETO}" data-naselja="{URL}naselja.json?v={ver("naselja.json")}" data-ploscice="{URL}p/" data-v="?v={pl_v}"{f' data-glasba="{URL}glasba.mp3?v={ver("glasba.mp3")}"' if glasba else ""}>
  <section class="bs-oder" id="bs-oder" aria-label="Maketa doline: kje je sonce in kje senca">
    <canvas id="bs-gl" aria-hidden="true"></canvas><canvas id="bs-ov" role="img" aria-label="Maketa doline z hišami: modri deli so ta dan brez sonca, zlati ga ravno dobivajo"></canvas>
    <div class="bs-zg"><div><div class="bs-dat" id="bs-dat">21. december</div><div class="bs-stanje" id="bs-stanje">Zimski obrat, najnižje sonce</div></div>
      <div class="bs-st"><b id="bs-n">{cz["brez"]}</b><strong id="bs-n-e">hiš brez sonca</strong><small id="bs-n-k">Čezsoča, od {cz["his"]}</small></div></div>
    <div class="bs-nal">Nalagam dolino</div><div class="bs-tocka" id="bs-tocka" hidden></div>
    <div class="bs-sp"><input class="bs-cas" id="bs-cas" type="range" min="-50" max="79" value="0" step="1" aria-label="Datum">
      <div class="bs-gumbi"><button type="button" id="bs-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj</span></button><button type="button" id="bs-danes" hidden>Danes</button>
        <button type="button" id="bs-pog">{ic('<path d="M3 19 9 7l4 7 2.5-4L21 19z"/>', line)}<span>Vsa dolina</span></button>
        <button type="button" class="r" id="bs-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="bs-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <div class="bs-izbor" id="bs-izbor" role="group" aria-label="Izbrana naselja">{izbor}</div>
  <section class="bs-kart">
    <div>
      <h2>Kako je pri vas?</h2>
      <p>Vpišite naselje. Na maketi lahko kliknete tudi posamezno točko.</p>
      <form class="bs-form" id="bs-form"><input id="bs-kraj" list="bs-list" autocomplete="off" enterkeyhint="search" aria-label="Vaše naselje" placeholder="npr. Kropa"><datalist id="bs-list"></datalist><button type="submit">Poišči</button></form>
      <button type="button" class="bs-moja" id="bs-moja" hidden>{ic('<circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>')}Uporabi mojo lokacijo</button>
      <p id="bs-say" role="status"></p>
      <p class="bs-op">Izračun na podlagi reliefa ob jasnem nebu, ni meritev. Datumi so lahko pod strmim hribom napačni za nekaj dni.</p>
    </div>
    <div class="bs-res" id="bs-res" aria-live="polite" hidden>
      <p class="bs-r-kraj" id="bs-r-kraj"></p><div class="bs-r-vel" id="bs-r-vel"></div><p class="bs-r-pod" id="bs-r-pod"></p><div id="bs-r-opis"></div>
      <figure class="bs-kriv" id="bs-r-kriv-o" hidden><svg id="bs-r-kriv" viewBox="0 0 460 170" role="img" aria-label="Število hiš brez sonca od novembra do marca"></svg><figcaption>Hiše brez sonca od novembra do marca</figcaption></figure>
      <div class="bs-akc"><button type="button" id="bs-deli">Deli</button><button type="button" id="bs-shrani">Shrani sliko</button></div>
    </div>
  </section>
  <noscript><p>Maketa potrebuje JavaScript. Naselja so v tabelah spodaj.</p></noscript>
</div>
<p class="bs-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Kraji brez sonca, Meteorec</a></p>
  <h2>Koliko hiš še čaka na sonce</h2>
  <p class="archive-intro">Senca se od novembra širi po dolinah in je največja okoli 21. decembra. Potem sonce vsak dan doseže nekaj novih hiš. Konec februarja jih je v senci le še peščica.</p>
  <figure class="bs-kriv"><svg id="bs-slo" viewBox="0 0 640 230" role="img" aria-label="Število hiš brez sonca v Sloveniji od novembra do marca, vrh {P["brez"]} hiš 21. decembra"></svg><figcaption>Hiše brez neposrednega sonca v Sloveniji</figcaption></figure>
  <div class="bs-dve"><div><h2>Kjer sonca ni najdlje</h2>
  <p class="archive-intro">Naselja, kjer je 21. decembra brez sonca vsaj polovica hiš in vsaj deset. Dnevi in vrnitev veljajo za polovico teh hiš.</p>
  <div class="bs-tab"><table class="stats"><tr><th>Naselje</th><th class="st">Dni</th><th class="st">Vrnitev</th></tr>{vr1}</table></div></div>
  <div><h2>Kjer je takih hiš največ</h2>
  <p class="archive-intro">Število hiš brez sonca 21. decembra in dan, ko sonce doseže zadnjo med njimi.</p>
  <div class="bs-tab"><table class="stats"><tr><th>Naselje</th><th class="st">Hiš</th><th class="st">Zadnja</th></tr>{vr2}</table></div></div></div>
  <details class="bs-vsi"><summary>Vseh {len(S)} naselij po abecedi</summary><div class="bs-tab"><table class="stats"><tr><th>Naselje</th><th class="st">Hiš brez sonca</th><th class="st">Dni</th><th class="st">Zadnja hiša dobi sonce</th></tr>{vse}</table></div></details>
  <h2>Kako je izračunano</h2>
  <p class="archive-intro">Za vsako od {tis(P["his"])} hišnih številk smo iz modela višin izračunali obzorje do 60 kilometrov daleč in ga primerjali s potjo sonca za vsak dan zime. Hiša je brez sonca, če ta dan niti zgornji rob sonca ne pride nad hrib. Najbližjih 150 metrov je izpuščenih, zato sosednje hiše in posamezna drevesa niso upoštevani, gozd na pobočju pa je.</p>
  <p class="archive-intro">Rezultatov nismo izmerili na terenu. Primerjali smo jih s tem, kar je že zapisano. Za Čezsočo Krajevni leksikon Slovenije navaja, da je <a href="https://en.wikipedia.org/wiki/%C4%8Cezso%C4%8Da" rel="noopener">brez sonca od srede novembra do konca februarja</a>. Po našem izračunu značilna senčna hiša sonce izgubi okoli {datum(cz["gre"])} in ga dobi nazaj okoli {datum(cz["vrne"])}, zadnja pa šele okoli {datum(cz["zadnja"])}. Naša stran <a href="/sonce-v-dolini/">Sonce v dolini</a> za Solčavo navaja 60 dni. Ta številka velja za eno točko v središču, tu pa štejemo vse hiše: brez sonca jih je {so["brez"]} od {so["his"]}, polovica teh {so["dni"]} dni ali več.</p>
  <p class="archive-intro">Hribi na maketi so za četrtino višji kot v resnici. Hiše stojijo na pravih mestih, njihova oblika in drevesa pa so ponazorjeni.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Za medije</h2>
  <p class="archive-intro">Podatke lahko objavite z navedbo »Meteorec« in povezavo na to stran. Vsa naselja so v <a href="{URL}kraji-brez-sonca.csv" download>preglednici CSV</a>. Maketo z iskalnikom vdelate s to kodo:</p>
  <code class="bs-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Relief: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, zagotavljata EU in ESA; vse pravice pridržane. Hišne številke in naselja: Geodetska uprava Republike Slovenije, Register prostorskih enot (CC BY 4.0), prek <a href="https://github.com/stefanb/gurs-rpe" rel="noopener">gurs-rpe</a>. Raba tal in barve: © ESA WorldCover 2021, vsebuje spremenjene podatke Copernicus Sentinel (CC BY 4.0).{' Glasba: Antonio Vivaldi, Zima, 2. stavek (Largo), John Harrison in Wichita State University Chamber Players, <a href="https://commons.wikimedia.org/wiki/File:11_-_Vivaldi_Winter_mvt_2_Largo_-_John_Harrison_violin.ogg" rel="noopener">posnetek</a> je <a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="noopener">CC BY-SA 4.0</a>, glasnost je prilagojena.' if glasba else ""}</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/sonce-v-dolini/" class="mtn-avk-link">Koliko sonca dobi dolina? →</a>
      <a href="/prvo-sonce/" class="mtn-avk-link">Prvo sonce leta 2027 →</a>
      <a href="/dolzina-dneva/" class="mtn-avk-link">Dolžina dneva →</a>
      <a href="/jutro-v-dolini/" class="mtn-avk-link">Jutro v dolini →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}maketa.js?v={ver("maketa.js")}" defer></script>
<script src="{URL}brezsonca.js?v={ver("brezsonca.js")}" defer></script>'''
    img = f"{seo.SITE}/og/brez-sonca.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Kraji brez sonca", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}brezsonca.css?v={ver("brezsonca.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("brez-sonca/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: {P['brez']} hiš, {len(S)} naselij, vsaj polovica v {pol}, najdlje {vsaj10[0]['ime']} {vsaj10[0]['dni']}, posamezno {maks['ime']} {maks['maks']}")


if __name__ == "__main__":
    main()
