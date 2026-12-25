#!/usr/bin/env python3
"""
tools/generate_kurenti_page.py -- /kurenti/ (Kurenti preganjajo zimo). Brez omrežja, ročno; po spremembi podatkov, kurenti.js, prizor.js ali kurenti.css ga poženi (pečat ?v=).

Številke v besedilu računajo iste funkcije kot stran (kurenti/kurenti.js prek node). Zgodovina: tools/kurenti_podatki.mjs -> leta.json. Napoved: tools/kurenti_zima.py -> zima.json
(kurenti-zima.yml, vsak dan); stran jo bere sama. Test: tools/test_kurenti.mjs.
"""
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL, DIR = "/kurenti/", os.path.join(ROOT, "kurenti")
PUBLISHED = MODIFIED = "2026-12-25"                       # ob objavi popravi na dan objave
esc = html.escape


def seo_id(s):                                              # kot goli() v kurenti.js
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)).replace("đ", "d")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


NODE = """const K=require('./kurenti/kurenti.js'),D=JSON.parse(require('fs').readFileSync('kurenti/leta.json'));const L=[];for(let l=D.od;l<=D.do;l++)L.push([l,K.delez(K.polje(D,l)),K.stevilo(K.polje(D,l)),K.datum(K.pust(l))]);
console.log(JSON.stringify({leta:L,kraji:D.kraji.map((k,i)=>{const q=K.kdaj(K.LETOS,k[7]),z=K.letaZime(D,i);return {ime:k[0],m:k[3],preb:k[4],f:k[7],dan:q.dan,datum:q.datum,ura:q.ura,n:z.length,zad:z[z.length-1]||null}})}))"""


def ver(p):
    with open(os.path.join(ROOT, p.strip("/")), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def graf(leta):
    x, y = (lambda l: 44 + (l - 1950) * 11.8), (lambda p: 250 - p * 2.2)
    s = "".join(f'<line class="m" x1="38" x2="956" y1="{y(p):.0f}" y2="{y(p):.0f}"/><text x="32" y="{y(p) + 5:.0f}" text-anchor="end">{p}</text>' for p in (0, 25, 50, 75, 100))
    s += "".join(f'<text x="{x(l) + 4.5:.0f}" y="274" text-anchor="middle">{l}</text>' for l in range(1950, 2027, 10))
    return s + "".join(f'<a href="{URL}?leto={l}" data-leto="{l}"><title>{l}: zima v {p} % krajev</title><rect class="p" x="{x(l) - 1:.1f}" y="30" width="11.8" height="220"/>'
                       f'<rect class="b" x="{x(l):.1f}" y="{y(max(p, 1)):.1f}" width="9.4" height="{max(p, 1) * 2.2:.1f}" rx="2"/></a>' for l, p, *_ in leta)


def main():
    P = json.loads(subprocess.run(["node", "-e", NODE], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    leta, kraji = P["leta"], P["kraji"]
    dl = {l: p for l, p, *_ in leta}
    pov = lambda a, b: round(sum(dl[l] for l in range(a, b + 1)) / (b - a + 1))                         # noqa: E731
    prej, zdaj = pov(1950, 1989), pov(1990, 2026)
    od19 = [dl[l] for l in range(2019, 2027) if l != 2021]
    kr = {k["ime"]: k for k in kraji}
    naselja = [k for k in kraji if k["preb"] >= 1000 and k["m"] < 1300]
    title = "Kurenti preganjajo zimo: kdaj pridejo k vam?"
    desc = f"Kurenti od pustne sobote do torka tečejo s Ptuja čez Slovenijo. Poiščite, kdaj pridejo k vam in kolikokrat od leta 1950 jih je tam čakala zima."
    faq = [
        ("Kdaj je pust leta 2027?", "Pustna sobota je 6. februarja, pustni torek 9. februarja, pepelnična sreda 10. februarja 2027."),
        ("Kdaj pridejo kurenti v moj kraj?", f'Vpišite kraj na vrhu strani. Tek se začne na Ptuju v soboto ob 8.00 in konča na Obali v torek ob 18.30. V Celju so {("v " + kr["Celje"]["dan"])} ob {kr["Celje"]["ura"]}, v Ljubljani v {kr["Ljubljana"]["dan"]} ob {kr["Ljubljana"]["ura"]}. To je igra na zemljevidu, ne urnik pravih obhodov.'),
        ("Ali bodo kurenti leta 2027 našli zimo?", f"Napoved za pustni torek se na strani pokaže približno dva tedna prej. V zadnjih letih je bila zima na pustni torek redka: od leta 2019 jo je imelo največ {max(od19)} % krajev, izjema je leto 2021 s {dl[2021]} %."),
        ("Kdaj je bila na pustni torek zadnja prava zima?", f"Leta 2018, 13. februarja. Po izračunu je vztrajala v {dl[2018]} % krajev."),
        ("Kaj na tej strani pomeni zima?", "Zima je v kraju, kjer je na tleh vsaj centimeter snega ali kjer se čez dan ne ogreje do 5 °C."),
        ("Kurent ali korant?", "V okolici Ptuja domačini večinoma rečejo korant, drugod po Sloveniji se je prijelo ime kurent. Na strani uporabljamo ime kurent, ker ga pozna več ljudi."),
    ]
    faq = [(q, re.sub(r"(?<=\d) %", "\u00a0%", t)) for q, t in faq]                                  # enako kot v telesu strani, da se shema in vidno besedilo ujemata
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    vrstni = sorted(kraji, key=lambda k: k["f"])
    vecji = sorted(sorted(kraji, key=lambda k: -k["preb"])[:32], key=lambda k: k["f"])
    vr = lambda L: "".join(f'<tr><th><a href="{URL}?kraj={seo_id(k["ime"])}">{esc(k["ime"])}</a></th><td class="st">{k["ura"]}</td><td class="st">{k["n"]}</td></tr>' for k in L)   # noqa: E731
    dnevi = [("Sobota, 6. februarja", "soboto"), ("Nedelja, 7. februarja", "nedeljo"), ("Ponedeljek, 8. februarja", "ponedeljek"), ("Torek, 9. februarja", "torek")]
    glava = '<thead><tr><th>Kraj</th><th class="st">Ura</th><th class="st">Zim od 1950</th></tr></thead>'
    tab = lambda L: "".join(f'<div><h3>{n}</h3><div class="ku-tab"><table class="stats">{glava}<tbody>{vr([k for k in L if k["dan"] == d])}</tbody></table></div></div>' for n, d in dnevi)   # noqa: E731
    naj = sorted(naselja, key=lambda k: (-k["n"], k["ime"]))
    ena = lambda L: "".join(f'<tr><th><a href="{URL}?kraj={seo_id(k["ime"])}">{esc(k["ime"])}</a></th><td class="st">{k["n"]} od 77</td><td class="st">{k["zad"]}</td></tr>' for k in L)   # noqa: E731
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1200" style="border:0" title="Kurenti preganjajo zimo" allow="fullscreen; web-share; geolocation" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Kurenti preganjajo zimo", None)])}
  <h1 class="page-title">Kurenti preganjajo zimo</h1>
  <p class="archive-intro">Od pustne sobote do pustnega torka kurenti tečejo s Ptuja čez Slovenijo. Pred njimi je vse belo, za njimi ostane sneg samo tam, kjer zima res vztraja. Poglejte, kdaj pridejo k vam.</p>
<div class="ku" id="ku" data-leta="{URL}leta.json?v={ver("kurenti/leta.json")}" data-zima="{URL}zima.json" data-barva="/prvo-sonce/barva$.webp" data-relief="/prvo-sonce/relief$.webp" data-visine="/prvo-sonce/visine.webp" data-kurenti="{URL}kurenti$.webp?v={ver("kurenti/kurenti.webp")}"{f' data-glasba="{URL}glasba.mp3?v={ver("kurenti/glasba.mp3")}"' if glasba else ""}>
  <section class="ku-oder" id="ku-oder" aria-label="Kurenti tečejo čez Slovenijo in preganjajo zimo">
    <canvas id="ku-gl" aria-hidden="true"></canvas><canvas id="ku-ov" role="img" aria-label="Zemljevid Slovenije: bela so območja z zimo, zelena območja brez nje"></canvas>
    <div class="ku-zg"><div><b class="ku-dat" id="ku-dat">Pust</b><span class="ku-dan" id="ku-dan"></span></div><div class="ku-st"><b id="ku-n"></b><small id="ku-n-k"></small></div></div>
    <div class="ku-nal">Zbiram kurente</div>
    <div class="ku-sp"><p class="ku-izid" id="ku-izid" role="status"></p>
      <input class="ku-cas" id="ku-cas" type="range" min="1950" max="2026" value="2026" step="1" aria-label="Leto pustnega torka"><div class="ku-meje" aria-hidden="true"><span>1950</span><span>leto pusta</span></div>
      <div class="ku-gumbi"><button type="button" id="ku-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Poženi<span class="d"> kurente</span></span></button>
        <button type="button" id="ku-zivo" aria-pressed="false" hidden>V živo</button><button type="button" id="ku-danes" aria-pressed="false" hidden>Danes</button><button type="button" id="ku-letos" aria-pressed="false" hidden>Pust 2027</button>
        <button type="button" id="ku-slo" hidden><span><span class="d">Vsa </span>Slovenija</span></button>
        <button type="button" class="r" id="ku-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="ku-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="ku-kart">
    <div>
      <h2>Kdaj pridejo k vam?</h2>
      <p>Izberite kraj ali se dotaknite zemljevida.</p>
      <form class="ku-form" id="ku-form" novalidate><input id="ku-kraj" list="ku-kraji" autocomplete="off" aria-label="Kraj" placeholder="npr. Kranj"><datalist id="ku-kraji"></datalist><button type="submit">Poišči</button></form>
      <button type="button" class="ku-moja" id="ku-moja">{ic('<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0113 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>', line)}Moja lokacija</button>
      <p id="ku-say" role="status"></p>
      <p class="muted-note">Lokacija ostane v vaši napravi.</p>
    </div>
    <div class="ku-desno">
      <div class="ku-res" id="ku-res" aria-live="polite" hidden>
        <p class="ku-r-kraj" id="ku-r-kraj"></p><div class="ku-r-vel" id="ku-r-vel"></div><p class="ku-r-pod" id="ku-r-pod"></p><div id="ku-r-opis"></div>
        <div class="ku-trak" id="ku-trak" role="group" aria-label="Pustni torki od leta 1950"></div><div class="ku-leg"><span><i class="z"></i>zima</span><span><i></i>brez zime</span><span class="d">1950–2026</span></div>
        <div class="ku-akc"><button type="button" id="ku-deli">Deli</button><button type="button" id="ku-shrani">Shrani sliko</button></div>
      </div>
      <p>Belo pred kurenti pomeni samo, da jih kraj še čaka. Ko stečejo mimo, se pokaže pravo stanje: modra pika je kraj z zimo, zelena kraj brez nje.</p>
    </div>
  </section>
</div>
<p class="ku-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Kurenti preganjajo zimo, Meteorec</a></p>

  <h2>Kurenti imajo vse manj dela</h2>
  <p class="archive-intro">V letih 1950–1989 je bila zima na pustni torek v povprečju še v {prej} % krajev, od leta 1990 v {zdaj} %. Zadnja prava pustna zima je bila leta 2018, ko je vztrajala v {dl[2018]} % krajev. Od takrat je presegla desetino krajev samo še leta 2021, ko jih je zajela {dl[2021]} %.</p>
  <figure class="ku-graf"><svg viewBox="0 0 960 284" role="group" aria-label="Delež krajev z zimo na pustni torek od leta 1950 do 2026"><text x="2" y="18">% krajev z zimo</text>{graf(leta)}</svg><figcaption>Izberite stolpec in zgoraj se pokaže tisti pust. Pustni torek je med 3. februarjem in 9. marcem, zato so poznejši pusti pogosteje brez zime.</figcaption></figure>
  <h2>Kdaj pridejo v večje kraje</h2>
  <p class="archive-intro">Vsak dan tečejo od 8.00 do 18.30, ponoči počivajo. Zadnji stolpec pove, kolikokrat jih je v 77 letih na pustni torek čakala zima.</p>
  <div class="ku-dve">{tab(vecji)}</div>
  <details class="ku-vsi"><summary>Vseh {len(kraji)} krajev</summary><div class="ku-dve">{tab(vrstni)}</div></details>
  <h2>Kje imajo največ dela</h2>
  <div class="ku-dve"><div><h3>Zima jih najpogosteje čaka</h3><div class="ku-tab"><table class="stats"><thead><tr><th>Kraj</th><th class="st">Zim</th><th class="st">Nazadnje</th></tr></thead><tbody>{ena(naj[:8])}</tbody></table></div></div>
  <div><h3>Skoraj nikoli</h3><div class="ku-tab"><table class="stats"><thead><tr><th>Kraj</th><th class="st">Zim</th><th class="st">Nazadnje</th></tr></thead><tbody>{ena(naj[::-1][:8])}</tbody></table></div></div></div>
  <p class="muted-note">Kraji z vsaj tisoč prebivalci.</p>
  @@KDO@@
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Kako računamo</h2>
  <p class="archive-intro">Ure prihoda so igra: kurenti v vsako smer tečejo enakomerno, tako da v torek zvečer pridejo do meje. Pravi obhodi in prireditve imajo svoj urnik.</p>
  <p class="archive-intro">Vreme za pretekla leta je izračun iz arhiva ERA5, ne meritev. Sneg na tleh smo dopolnili z računom iz padavin in temperature, ker ga arhiv v alpskih dolinah pogosto zgreši. Februarske dni s snegom in brez njega izračun zadene v 84 do 92 % primerov, kar smo preverili na postajah Kočevje, Postojna, Novo mesto in Rateče. Vaša ulica ima lahko kakšen centimeter več ali manj.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Ure, številke in slike lahko objavite z navedbo »Meteorec« in povezavo na to stran. Zemljevid s kurenti vdelate s to kodo:</p>
  <code class="ku-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Vreme: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), ponovna analiza ERA5 (Copernicus Climate Change Service). Relief: Copernicus DEM GLO-30, © DLR in Airbus. Satelitska podlaga: Copernicus Sentinel-2.@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/snezak/" class="mtn-avk-link">Koliko časa bo stal vaš snežak? →</a>
      <a href="/brez-sonca/" class="mtn-avk-link">Kraji brez sonca →</a>
      <a href="/zima/" class="mtn-avk-link">Zima v dolini →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}prizor.js?v={ver("kurenti/prizor.js")}" defer></script>
<script src="{URL}kurenti.js?v={ver("kurenti/kurenti.js")}" defer></script>'''
    body = re.sub(r"(?<=\d) %", "\u00a0%", body).replace("@@KDO@@", KDO).replace("@@GLASBA@@", GLASBA if glasba else "")
    img = f"{seo.SITE}/og/kurenti.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Kurenti preganjajo zimo", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}kurenti.css?v={ver("kurenti/kurenti.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("kurenti/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: 1950–1989 {prej} %, 1990–2026 {zdaj} %, od 2019 {min(od19)}–{max(od19)} %")


KDO = '''<h2>Kdo so kurenti</h2>
  <p class="archive-intro">Kurent je najbolj znan pustni lik Ptujskega in Dravskega polja, Haloz in Slovenskih goric. Po starem verovanju <a href="https://www.kamra.si/digitalne-zbirke/kurent-ali-korant/" rel="noopener">preganja zimo, vabi pomlad in k hiši prinaša dobro letino</a>. Pernati kurenti imajo na kapi peruti, trakove in rože, rogati goveje rogove. Oba nosita ovčji kožuh, verigo s petimi velikimi kravjimi zvonci in ježevko, palico, oblečeno v ježevo kožo. Držita jo v levi roki, da z desno lahko voščita srečo. Robčke jim podarijo dekleta in žene.</p>
  <p class="archive-intro">Obhodi kurentov so od leta 2017 <a href="https://www.etno-muzej.si/sl/obhodi-kurentov" rel="noopener">na Unescovem seznamu nesnovne kulturne dediščine</a>. Na ptujskem območju je zdaj več kot tisoč kurentov. Prave boste videli na <a href="https://visitptuj.eu/dozivite-ptuj/aktualni-dogodki/kurentovanje-na-ptuju-2027/" rel="noopener">67. kurentovanju na Ptuju</a>, od 3. do 9. februarja 2027. Velika povorka je v nedeljo, 7. februarja, ob 12. uri.</p>
  <p class="archive-intro">Kurenta na tej strani sta narisana v 3D po muzejskih opisih oprave.</p>'''
GLASBA = ' Glasba: Edvard Grieg, V dvorani gorskega kralja iz Peera Gynta, izvaja <a href="https://archive.org/details/MusopenCollectionAsFlac" rel="noopener">Musopen Symphony Orchestra</a>, javna last.'


if __name__ == "__main__":
    main()
