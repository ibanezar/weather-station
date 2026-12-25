#!/usr/bin/env python3
"""
tools/generate_medved_page.py -- /medved/ (Medved na svečnico). Brez omrežja, ročno; po spremembi leta.json, medved.js, prizor.js, medved.css, slik ali posnetkov ga poženi (pečat ?v=).

Številke v besedilu računa isti izračun kot stran (medved/medved.js). Podatki: tools/medved_podatki.mjs. Napoved bere stran sama iz /snezak/vreme.bin (snezak-vreme.yml, dnevno). Test: tools/test_medved.mjs.
"""
import hashlib
import html
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402
from generate_kurenti_page import seo_id  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL, DIR = "/medved/", os.path.join(ROOT, "medved")
PUBLISHED = MODIFIED = "2026-12-25"
esc = html.escape
NODE = """const M=require('./medved/medved.js'),D=JSON.parse(require('fs').readFileSync('medved/leta.json'));
console.log(JSON.stringify({leta:M.drzava(D),kraji:D.kraji.map((k,i)=>Object.assign({ime:k[0],m:k[3],preb:k[4]},M.povzetek(D,i)))}))"""


def ver(p):
    with open(os.path.join(ROOT, p.strip("/")), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def graf(leta):
    x, y = (lambda l: 44 + (l - 1950) * 11.8), (lambda p: 250 - p * 2.2)
    s = "".join(f'<line class="m" x1="38" x2="956" y1="{y(p):.0f}" y2="{y(p):.0f}"/><text x="32" y="{y(p) + 5:.0f}" text-anchor="end">{p}</text>' for p in (0, 25, 50, 75, 100))
    s += "".join(f'<text x="{x(l) + 4.5:.0f}" y="292" text-anchor="middle">{l}</text>' for l in range(1950, 2027, 10))
    return s + "".join(f'<a href="{URL}?leto={z["leto"]}" data-leto="{z["leto"]}"><title>{z["leto"]}: senca v {z["delez"]} % krajev, potem {"hladneje" if z["hladno"] else "topleje"} kot v sosednjih letih</title><rect class="p" x="{x(z["leto"]) - 1:.1f}" y="30" width="11.8" height="246"/>'
                       f'<rect class="b" x="{x(z["leto"]):.1f}" y="{y(max(z["delez"], 1)):.1f}" width="9.4" height="{max(z["delez"], 1) * 2.2:.1f}" rx="2"/>'
                       f'<circle class="{"v" if z["hladno"] else "o"}" cx="{x(z["leto"]) + 4.7:.1f}" cy="263" r="{4.1 if z["hladno"] else 1.6}"/></a>' for z in leta)


def main():
    P = json.loads(subprocess.run(["node", "-e", NODE], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    L, kraji = P["leta"], P["kraji"]
    n, kr = len(L), {k["ime"]: k for k in kraji}
    st = lambda a, b: sum(1 for z in L if z["senca"] == a and z["hladno"] == b)                          # noqa: E731
    sh, sto, oh, ot = st(True, True), st(True, False), st(False, True), st(False, False)
    prav, pov = sh + ot, round(sum(k["prav"] for k in kraji) / len(kraji))
    zadnja = L[-1]
    assert n == 77 and 33 <= prav <= 44, "besedilo pravi »kot met kovanca«; ob drugačnem izidu ga popravi"
    naselja = [k for k in kraji if k["preb"] >= 1000 and k["m"] < 1300]
    title = "Medved na svečnico: bo 2. februarja videl senco?"
    desc = "Če medved na svečnico vidi svojo senco, gre nazaj v brlog. Poglejte, ali bi jo videl v vašem kraju, in ali je imel od leta 1950 kdaj prav."
    faq = [
        ("Kdaj je svečnica?", "Svečnica je vsako leto 2. februarja, štirideset dni po božiču. Leta 2027 bo v torek."),
        ("Kaj pravi slovensko izročilo o medvedu na svečnico?", "Izročili sta dve in si nasprotujeta. Po zapisu iz Mengša medved ob lepem vremenu zagleda svojo senco in gre nazaj v brlog, ker zime še ne bo konec. Po koroškem zapisu ob jasnem in toplem vremenu ostane zunaj, v mrazu in pod oblaki pa se vrne."),
        ("Ali vremenski pregovor o medvedu drži?", f"Ne. Po našem izračunu bi imel medved, ki se ustraši sence, prav v {prav} od {n} let, medved s Koroške pa v {n - prav} od {n}. To je kot met kovanca."),
        ("Ali bo medved 2. februarja 2027 videl svojo senco?", "Napoved za svečnico se na strani pokaže približno dva tedna prej. Do takrat stran kaže, kako bi bilo danes."),
        ("Kaj ima medved skupnega z ameriškim svizcem Philom?", "Navada je ista: žival 2. februarja pride iz brloga in po senci napove, ali bo zima še trajala. V Ameriko so jo prinesli nemški priseljenci, pri katerih je vreme napovedoval jazbec. Jazbeca pozna tudi izročilo iz Bele krajine."),
        ("Ali medvedi 2. februarja res pridejo iz brloga?", "Nekateri res. Medvedi pri nas običajno dremljejo od novembra do marca, a se vmes zbujajo, nekateri pa ostanejo dejavni vso zimo. V raziskavi Univerze v Ljubljani je brlog med zimo zapustilo 61 % spremljanih medvedov."),
    ]
    faq = [(q, re.sub(r"(?<=\d) %", "\u00a0%", t)) for q, t in faq]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    s_, b_ = sorted(naselja, key=lambda k: (-k["senc"], k["ime"])), sorted(naselja, key=lambda k: (k["senc"], k["ime"]))
    vecji = sorted(sorted(kraji, key=lambda k: -k["preb"])[:24], key=lambda k: k["ime"])
    vr = lambda T: "".join(f'<tr><th><a href="{URL}?kraj={seo_id(k["ime"])}">{esc(k["ime"])}</a></th><td class="st">{k["senc"]}</td><td class="st">{k["prav"]}</td></tr>' for k in T)   # noqa: E731
    glava = '<thead><tr><th>Kraj</th><th class="st">Senca</th><th class="st">Je imel prav</th></tr></thead>'
    tab = lambda T: f'<div class="md-tab"><table class="stats">{glava}<tbody>{vr(T)}</tbody></table></div>'                                     # noqa: E731
    v = lambda f: f'{URL}{f}?v={ver("medved/" + f)}'                                                    # noqa: E731
    dv = lambda f: f'{URL}{f}$.webp?v={ver(f"medved/{f}.webp")}'                                        # noqa: E731
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1500" style="border:0" title="Medved na svečnico" allow="fullscreen; web-share; geolocation" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Medved na svečnico", None)])}
  <h1 class="page-title">Medved na svečnico</h1>
  <p class="archive-intro">Na svečnico, 2. februarja, medved pogleda iz brloga. Če zagleda svojo senco, se vrne in zime še ne bo konec. Poglejte, ali bi jo videl pri vas.</p>
<div class="md" id="md" data-leta="{v("leta.json")}" data-vreme="/snezak/vreme.bin" data-sonce="{dv("sonce")}" data-oblak="{dv("oblak")}" data-medo="{v("medo.webp")}" data-vizhod="{v("izhod.mp4")}" data-vmir="{v("mir.mp4")}" data-vumik="{v("umik.mp4")}" data-relief="/prvo-sonce/relief-m.webp" data-visine="/prvo-sonce/visine.webp" data-barva="/prvo-sonce/barva-m.webp" data-ikona-senca="{v("ikona-senca.webp")}" data-ikona-brez="{v("ikona-brez.webp")}"{f' data-glasba="{v("glasba.mp3")}"' if glasba else ""}>
  <section class="md-oder" id="md-oder" aria-label="Medved pred brlogom">
    <canvas id="md-gl" role="img" aria-label="Rjavi medved stopi iz zasneženega brloga in pogleda, ali ima na snegu senco"></canvas>
    <div class="md-zg"><div><b class="md-kje" id="md-kje">Slovenija</b><span class="md-kdaj" id="md-kdaj">Svečnica</span></div><div class="md-st"><b id="md-n"></b><small id="md-n-k"></small></div></div>
    <div class="md-nal">Medved še spi</div>
  </section>
  <section class="md-nad" aria-label="Izid in upravljanje">
    <p class="md-izid" id="md-izid" role="status">Medved še spi.</p>
    <input class="md-cas" id="md-cas" type="range" min="1950" max="2026" value="2026" step="1" aria-label="Leto svečnice"><div class="md-meje" aria-hidden="true"><span>1950</span><span>leto svečnice</span><span id="md-meja">2026</span></div>
    <div class="md-gumbi"><button type="button" id="md-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Zbudi medveda</span></button>
      <button type="button" id="md-danes" aria-pressed="false" hidden>Danes</button><button type="button" id="md-letos" aria-pressed="false" hidden>2. februar 2027</button><button type="button" id="md-slo" hidden>Vsa Slovenija</button>
      <button type="button" class="r" id="md-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
      <button type="button" id="md-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div>
    <div class="md-izr" role="group" aria-label="Izročilo"><p>Ko vidi senco:</p><button type="button" id="md-i-brlog" aria-pressed="true">gre nazaj v brlog (Mengeš)</button><button type="button" id="md-i-zunaj" aria-pressed="false">ostane zunaj (Koroška)</button></div>
  </section>
  <section class="md-kart">
    <div>
      <h2>Bi jo videl pri vas?</h2>
      <p>Izberite kraj ali se dotaknite zemljevida.</p>
      <form class="md-form" id="md-form" novalidate><input id="md-kraj" list="md-kraji" autocomplete="off" aria-label="Kraj" placeholder="npr. Kočevje"><datalist id="md-kraji"></datalist><button type="submit">Poišči</button></form>
      <button type="button" class="md-moja" id="md-moja">{ic('<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0113 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>', line)}Moja lokacija</button>
      <p id="md-say" role="status"></p>
      <p class="muted-note">Lokacija ostane v vaši napravi.</p>
    </div>
    <div class="md-desno">
      <div class="md-res" id="md-res" aria-live="polite" hidden>
        <p class="md-r-kraj" id="md-r-kraj"></p><div class="md-r-vel" id="md-r-vel"></div><p class="md-r-pod" id="md-r-pod"></p><div id="md-r-opis"></div>
        <div class="md-trak" id="md-trak" role="group" aria-label="Svečnice od leta 1950"></div><div class="md-leg"><span><i class="s"></i>senca</span><span><i></i>brez sence</span><span class="d">1950–2026</span></div>
        <div class="md-akc"><button type="button" id="md-deli">Deli</button><button type="button" id="md-shrani">Shrani sliko</button></div>
      </div>
      <p>Medved vidi senco, če sonce ta dan sije vsaj štiri ure in pol. Toliko ga je bilo na približno dveh od treh svečnic.</p>
    </div>
  </section>
  <section class="md-zem"><h2>Kje bi videl svojo senco?</h2><p>Kjer sije sonce, imajo hribi in medvedi sence. Kjer je oblačno, jih ni.</p><div class="md-karta" id="md-karta" role="img" aria-label="Zemljevid Slovenije z medvedi: v sončnih krajih imajo senco, v oblačnih je nimajo"><canvas id="md-k-gl"></canvas><canvas id="md-k-ov"></canvas></div></section>
</div>
<p class="md-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Medved na svečnico, Meteorec</a></p>

  <h2>Ali ima medved prav?</h2>
  <p class="archive-intro">Preverili smo {n} svečnic. Kot nadaljevanje zime štejemo leta, ko je bilo naslednjih štirideset dni hladneje kot v sosednjih letih.</p>
  <div class="md-kov"><div><b>{prav} od {n}</b><span>let bi imel prav medved, ki se ob soncu ustraši sence in se vrne v brlog</span></div><div><b>{n - prav} od {n}</b><span>let bi imel prav koroški medved, ki ob soncu ostane zunaj</span></div></div>
  <p class="archive-intro">Razlika je tako majhna, da nastane po naključju. Medved ugiba kot met kovanca. Po sončni svečnici je bila zima še hladna v {sh} od {sh + sto} let, po oblačni v {oh} od {oh + ot}.</p>
  <figure class="md-graf"><svg viewBox="0 0 960 300" role="group" aria-label="Delež krajev, v katerih bi medved videl svojo senco, od leta 1950 do 2026"><text x="2" y="18">% krajev s senco</text>{graf(L)}</svg><figcaption>Izberite stolpec in zgoraj se pokaže tista svečnica. Velika modra pika pomeni, da je bilo naslednjih štirideset dni hladnejših kot v sosednjih letih.</figcaption></figure>
  <h2>Dva medveda, dve napovedi</h2>
  <p class="archive-intro">Na Koroškem je Niko Kuret zapisal: <a href="https://sensa.metropolitan.si/za-navdih/svecnica-2-feburar-praznik/" rel="noopener">»Na svečnico pride medved iz brloga. Če je vreme toplo in jasno, ostane zunaj.«</a> Ob mračnem in mrzlem vremenu se vrne, ker zime še ne bo konec.</p>
  <p class="archive-intro">V Mengšu pravijo nasprotno: <a href="https://www.kdfjm.si/?page_id=253" rel="noopener">»Če je na svečnico lepo, jo medved nazaj v brlog pomakne.«</a> V Beli krajini je imel isto vlogo jazbec. Če je bil <a href="https://www.etno-muzej.si/files/etnolog/pdf/Etnolog_10_11_1937_1939_saselj_svetniki.pdf" rel="noopener">pred luknjo na soncu, je šel še za štiri tedne nazaj</a>.</p>
  <p class="archive-intro">Sorodnik obeh je ameriški svizec Phil iz Pensilvanije. Navado so v Ameriko <a href="https://www.loc.gov/everyday-mysteries/categories/meteorology-climatology/item/groundhog-shadow/" rel="noopener">prinesli priseljenci iz Nemčije</a>, kjer je vreme napovedoval jazbec. Tudi Phil se ob senci vrne pod zemljo.</p>
  <h2>Pravi medvedi se februarja res zbujajo</h2>
  <p class="archive-intro">Rjavi medvedi pri nas <a href="https://www.zgs.si/assets/uploads/files/vsebine/1/7/3/brosura-rjavi-medved-slovenski-web-compressed.pdf" rel="noopener">zimo običajno preživijo v brlogu, a se občasno predramijo in ga zapustijo</a>. V <a href="https://onlinelibrary.wiley.com/doi/10.1111/jzo.12421/epdf" rel="noopener">raziskavi Univerze v Ljubljani</a> so samice v brlogu v povprečju preživele 82 dni, samci 57. Med zimo je brlog zapustilo 61 % spremljanih medvedov. Brlogov ne iščite in se jim ne približujte.</p>
  <h2>Kje ima medved največ senc</h2>
  <p class="archive-intro">Na svečnico je bilo največkrat sončno v Mislinjski in Dravski dolini, najmanjkrat na Ljubljanskem barju, kjer se pogosto zadrži megla. Številke veljajo za {n} let.</p>
  <div class="md-dve"><div><h3>Največkrat</h3>{tab(s_[:8])}</div><div><h3>Najmanjkrat</h3>{tab(b_[:8])}</div></div>
  <details class="md-vsi"><summary>Večji kraji</summary><div class="md-dve"><div>{tab(vecji[:12])}</div><div>{tab(vecji[12:])}</div></div></details>
  <p class="muted-note">Kraji z vsaj tisoč prebivalci. »Je imel prav« velja za medveda, ki se ustraši sence.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Kako računamo</h2>
  <p class="archive-intro">Sončne ure in temperature za pretekla leta so izračun iz arhiva ERA5, ne meritev. Arhiv ne vidi hriba za vasjo in lahko zgreši meglo v dolini, zato je senca v posamezni vasi lahko drugačna.</p>
  <p class="archive-intro">Meja štirih ur in pol je naša. Leto primerjamo s sedmimi leti prej in sedmimi pozneje, da izida ne določa segrevanje podnebja. Napoved osvežimo vsak dan in sega največ šestnajst dni naprej.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Številke in slike lahko objavite z navedbo »Meteorec« in povezavo na to stran. Medveda z zemljevidom vdelate s to kodo:</p>
  <code class="md-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Vreme: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), ponovna analiza ERA5 (Copernicus Climate Change Service). Relief: Copernicus DEM GLO-30, © DLR in Airbus. Satelitska podlaga: Copernicus Sentinel-2. Prizor je narisan v 3D: medved <a href="https://grab3d.com/" rel="noopener">Grab3D</a>, gozd in skale <a href="https://polyhaven.com/" rel="noopener">Poly Haven</a> (CC0).@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/kurenti/" class="mtn-avk-link">Kurenti preganjajo zimo →</a>
      <a href="/snezak/" class="mtn-avk-link">Koliko časa bo stal vaš snežak? →</a>
      <a href="/zima/" class="mtn-avk-link">Zima v dolini →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="/snezak/model.js?v={ver("snezak/model.js")}" defer></script>
<script src="{v("prizor.js")}" defer></script>
<script src="{v("medved.js")}" defer></script>'''
    body = re.sub(r"(?<=\d) %", "\u00a0%", body).replace("@@GLASBA@@", GLASBA if glasba else "")
    img = f"{seo.SITE}/og/medved.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Medved na svečnico", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{v("medved.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("medved/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: prav {prav}/{n} (po krajih povprečno {pov}), senca+hladno {sh}/{sh + sto}, oblačno+hladno {oh}/{oh + ot}, 2026 {zadnja['delez']} %, Rečica {kr['Rečica ob Savinji']['senc']}")


GLASBA = ' Glasba: Wolfgang Amadeus Mozart, uvertura k operi Figarova svatba, izvaja <a href="https://archive.org/details/MusopenCollectionAsFlac" rel="noopener">Češki narodni simfonični orkester</a> (Musopen), javna last.'


if __name__ == "__main__":
    main()
