#!/usr/bin/env python3
"""
tools/generate_pocitnice_page.py -- /zimske-pocitnice/ (Kdo je zadel boljše počitnice?). Brez omrežja, ročno; po spremembi podatkov, pocitnice.js, prizor.js ali pocitnice.css ga poženi (pečat ?v=).

Številke v besedilu računajo iste funkcije kot stran (zimske-pocitnice/pocitnice.js prek node). Zgodovina: tools/pocitnice_podatki.mjs -> leta.json. Letos: tools/pocitnice_napoved.py -> napoved.json
(pocitnice-napoved.yml, vsak dan v februarju); stran jo bere sama. Test: tools/test_pocitnice.mjs.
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
URL, DIR = "/zimske-pocitnice/", os.path.join(ROOT, "zimske-pocitnice")
PUBLISHED = MODIFIED = "2027-02-10"                       # ob objavi popravi na dan objave
esc = html.escape


def seo_id(s):                                              # kot goli() v pocitnice.js
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)).replace("đ", "d")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


NODE = """const K=require('./zimske-pocitnice/pocitnice.js'),D=JSON.parse(require('fs').readFileSync('zimske-pocitnice/leta.json'));const L=[];for(let y=D.od;y<=D.do;y++){const I=K.izid(D,y);L.push({leto:y,ur:I.ur.map(K.st1),u:I.ur,sneg:I.sneg.map(v=>Math.round(v*100)),zmaga:I.zmaga,termin:[0,1].map(t=>K.termin(y,t)),prvi:K.teden(y,0)<K.teden(y,1)?0:1})}
console.log(JSON.stringify({L,rez:K.rezultat(D),drugi:D.drugi,letos:[0,1].map(t=>K.termin(K.LETOS,t)),kraji:D.kraji.map((k,i)=>({ime:k[0],m:k[3],preb:k[4],s:k[5],n:K.zadetki(D,i).length}))}))"""


def ver(p):
    with open(os.path.join(ROOT, p.strip("/")), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def graf(L):
    x, y = (lambda i: 46 + i * 65), (lambda v: 250 - v * 4.1)
    s = "".join(f'<line class="m" x1="38" x2="956" y1="{y(v):.0f}" y2="{y(v):.0f}"/><text x="32" y="{y(v) + 5:.0f}" text-anchor="end">{v}</text>' for v in (0, 10, 20, 30, 40, 50))
    for i, o in enumerate(L):
        st = "".join(f'<rect class="r{t}{"" if o["zmaga"] == t else " o"}" x="{x(i) + 8 + t * 24:.0f}" y="{y(o["u"][t]):.1f}" width="22" height="{o["u"][t] * 4.1:.1f}" rx="3"/>' for t in (0, 1))
        s += f'<a href="{URL}?leto={o["leto"]}" data-leto="{o["leto"]}"><title>{o["leto"]}: vzhod {o["ur"][0]}, zahod {o["ur"][1]} ure sonca</title><rect class="p" x="{x(i)}" y="30" width="62" height="248" rx="6"/>{st}<text x="{x(i) + 31}" y="271" text-anchor="middle">{o["leto"]}</text></a>'
    return s


def main():
    P = json.loads(subprocess.run(["node", "-e", NODE], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    L, rez, kraji, letos = P["L"], P["rez"], P["kraji"], P["letos"]
    n, v = len(L), {o["leto"]: o for o in L}
    drugi = sum(o["zmaga"] != o["prvi"] for o in L)
    naj = max(L, key=lambda o: abs(o["u"][0] - o["u"][1]))
    tes = min(L, key=lambda o: abs(o["u"][0] - o["u"][1]))
    ime = ("vzhod", "zahod")
    title = "Zimske počitnice: kdo bo zadel več sonca?"
    desc = f"Vzhod ali zahod Slovenije? Od leta 2013 je izid {rez[0]} : {rez[1]}. Poglejte dvoboj vremena med zimskimi počitnicami in kolikokrat je imel srečo vaš kraj."
    faq = [
        ("Kdaj so zimske počitnice leta 2027?", f"Vzhod ima počitnice od {letos[0].replace('–', '. do ')}, zahod od {letos[1].replace('–', '. do ')} 2027."),
        ("Kdo spada v vzhod in kdo v zahod?", "V zahodu so gorenjska, goriška, primorsko-notranjska, obalno-kraška, osrednjeslovenska in zasavska regija ter občine Ribnica, Sodražica, Loški Potok, Kočevje, Osilnica in Kostel. V vzhodu so koroška, podravska, pomurska, savinjska, posavska in preostala jugovzhodna Slovenija."),
        ("Kdo ima letos več sonca?", "Prva napoved za ponedeljek, 15. februarja, je mogoča 31. januarja, za cel drugi teden pa šele 11. februarja. Napoved za več kot teden naprej je negotova in se še spreminja."),
        ("Kdo je do zdaj zmagal večkrat?", f"Izenačeno je. V {n} letih od 2013 do 2026 je imel vzhod več sonca {rez[0]}-krat in zahod {rez[1]}-krat."),
        ("Je bolje imeti prvi ali drugi teden?", f"Od leta 2013 je bil drugi teden bolj sončen {drugi}-krat od {n}. Na daljši rok razlike skoraj ni: če gledamo ista tedna od leta 1950, je bil drugi bolj sončen {P['drugi'][0]}-krat od {P['drugi'][1]}."),
        ("Zakaj zimske počitnice niso povsod isti teden?", "Prvi teden ima eno leto vzhod, drugo leto zahod. V letih 2011 in 2012 so bile počitnice enotne za vso državo. Družine so to podpirale, turistični kraji pa so nasprotovali, ker se jim je sezona z dveh tednov skrčila na enega."),
    ]
    faq = [(q, re.sub(r"(?<=\d) %", "\u00a0%", t)) for q, t in faq]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    w = lambda o, t: ' w' if o["zmaga"] == t else ''                                                      # noqa: E731
    vrste = "".join(f'<tr><th><a href="{URL}?leto={o["leto"]}" data-leto="{o["leto"]}">{o["leto"]}</a></th><td class="st{w(o, 0)}">{o["ur"][0]}</td><td class="st{w(o, 1)}">{o["ur"][1]}</td><td>{ime[o["zmaga"]]}</td><td class="st">{o["sneg"][0]} %</td><td class="st">{o["sneg"][1]} %</td></tr>' for o in L[::-1])
    vecji = [k for k in kraji if k["preb"] >= 1000 and k["m"] < 1300]
    vr = lambda Q: "".join(f'<tr><th><a href="{URL}?kraj={seo_id(k["ime"])}">{esc(k["ime"])}</a></th><td>{ime[k["s"]]}</td><td class="st">{k["n"]} od {n}</td></tr>' for k in Q)   # noqa: E731
    tab = lambda Q: f'<div class="zp-tab"><table class="stats"><thead><tr><th>Kraj</th><th>Stran</th><th class="st">Zadetkov</th></tr></thead><tbody>{vr(Q)}</tbody></table></div>'   # noqa: E731
    po = sorted(vecji, key=lambda k: (-k["n"], -k["preb"]))
    vsi = sorted(kraji, key=lambda k: seo_id(k["ime"]))
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1200" style="border:0" title="Kdo je zadel boljše počitnice?" allow="fullscreen; web-share; geolocation" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zimske počitnice", None)])}
  <h1 class="page-title">Kdo bo zadel boljše počitnice?</h1>
  <p class="archive-intro">Zimske počitnice ima Slovenija v dveh delih. Vsako leto ima zato en del države več sonca kot drugi. Od leta 2013 je izid {rez[0]} : {rez[1]}, letos pade odločitev.</p>
<div class="zp" id="zp" data-leta="{URL}leta.json?v={ver("zimske-pocitnice/leta.json")}" data-napoved="{URL}napoved.json" data-barva="/prvo-sonce/barva$.webp" data-relief="/prvo-sonce/relief$.webp" data-visine="/prvo-sonce/visine.webp" data-strani="{URL}strani.webp?v={ver("zimske-pocitnice/strani.webp")}" data-rob="{URL}rob.json?v={ver("zimske-pocitnice/rob.json")}"{f' data-glasba="{URL}glasba.mp3?v={ver("zimske-pocitnice/glasba.mp3")}"' if glasba else ""}>
  <section class="zp-oder" id="zp-oder" aria-label="Slovenija, prelomljena na vzhod in zahod, z vremenom med zimskimi počitnicami">
    <canvas id="zp-gl" aria-hidden="true"></canvas><canvas id="zp-ov" role="img" aria-label="Vzhodna in zahodna Slovenija lebdita vsaka s svojim vremenom, bolj sončna je višje"></canvas>
    <div class="zp-zg"><div><b class="zp-dat" id="zp-leto"></b><span class="zp-dan zp-ter" id="zp-ter"></span></div><div class="zp-st"><b id="zp-rez"></b><small>vzhod : zahod<br>od leta 2013</small></div></div>
    <div class="zp-nal">Lomim Slovenijo</div>
    <div class="zp-sp"><p class="zp-izid" id="zp-izid" role="status"></p>
      <input class="zp-cas" id="zp-cas" type="range" min="2013" max="2026" value="2026" step="1" aria-label="Leto počitnic"><div class="zp-meje" aria-hidden="true"><span>2013</span><span>leto počitnic</span></div>
      <div class="zp-gumbi"><button type="button" id="zp-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj<span class="d"> teden</span></span></button>
        <button type="button" id="zp-letos" aria-pressed="false" hidden>Letos</button>
        <button type="button" id="zp-slo" hidden><span><span class="d">Vsa </span>Slovenija</span></button>
        <button type="button" class="r" id="zp-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="zp-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="zp-kart">
    <div>
      <h2>Kolikokrat ste zadeli vi?</h2>
      <p>Izberite kraj ali se dotaknite zemljevida.</p>
      <form class="zp-form" id="zp-form" novalidate><input id="zp-kraj" list="zp-kraji" autocomplete="off" aria-label="Kraj" placeholder="npr. Celje"><datalist id="zp-kraji"></datalist><button type="submit">Poišči</button></form>
      <button type="button" class="zp-moja" id="zp-moja">{ic('<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0113 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>', line)}Moja lokacija</button>
      <p id="zp-say" role="status"></p>
      <p class="muted-note">Lokacija ostane v vaši napravi.</p>
    </div>
    <div class="zp-desno">
      <div class="zp-res" id="zp-res" aria-live="polite" hidden>
        <p class="zp-r-kraj" id="zp-r-kraj"></p><div class="zp-r-vel" id="zp-r-vel"></div><p class="zp-r-pod" id="zp-r-pod"></p><div id="zp-r-opis"></div>
        <div class="zp-trak" id="zp-trak" role="group" aria-label="Počitnice po letih"></div><div class="zp-leg"><span><i class="z"></i>vaš teden bolj sončen</span><span><i></i>bolj sončen drugi</span></div>
        <div class="zp-akc"><button type="button" id="zp-deli">Deli</button><button type="button" id="zp-shrani">Shrani sliko</button></div>
      </div>
      <p>Vsak del države kaže vreme svojega tedna, od ponedeljka do petka. Zmaga tisti, ki ima v povprečju več ur sonca. Večja ko je razlika, višje se dvigne.</p>
    </div>
  </section>
</div>
<p class="zp-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Kdo bo zadel boljše počitnice? Meteorec</a></p>

  <h2>Letos: vzhod prvi, zahod drugi</h2>
  <div class="zp-vir"><div><h3>Vzhod, {letos[0]} 2027</h3><p>Koroška, podravska, pomurska, savinjska, posavska in jugovzhodna Slovenija brez šestih občin na Kočevskem in Ribniškem.</p></div>
  <div><h3>Zahod, {letos[1]} 2027</h3><p>Gorenjska, goriška, obalno-kraška, primorsko-notranjska, osrednjeslovenska in zasavska regija ter občine Ribnica, Sodražica, Loški Potok, Kočevje, Osilnica in Kostel.</p></div></div>
  <h2>Izid po letih</h2>
  <p class="archive-intro">Največja razlika je bila leta {naj["leto"]}: {ime[naj["zmaga"]]} {naj["ur"][naj["zmaga"]]} ure sonca, {ime[1 - naj["zmaga"]]} {naj["ur"][1 - naj["zmaga"]]}. Najbolj tesno je bilo leta {tes["leto"]}, ko je bilo {tes["ur"][0]} proti {tes["ur"][1]}.</p>
  <figure class="zp-graf"><svg viewBox="0 0 960 284" role="group" aria-label="Ure sonca med zimskimi počitnicami na vzhodu in zahodu od leta 2013 do 2026"><text x="2" y="18">ur sonca v petih dneh</text><rect class="r0" x="748" y="7" width="13" height="13" rx="3"/><text x="767" y="18">vzhod</text><rect class="r1" x="838" y="7" width="13" height="13" rx="3"/><text x="857" y="18">zahod</text>{graf(L)}</svg><figcaption>Izberite leto in zgoraj se pokaže vreme tistih počitnic. Poražena stran je bledejša.</figcaption></figure>
  <div class="zp-tab"><table class="stats"><thead><tr><th>Leto</th><th class="st">Vzhod, ur</th><th class="st">Zahod, ur</th><th>Več sonca</th><th class="st">Sneg, vzhod</th><th class="st">Sneg, zahod</th></tr></thead><tbody>{vrste}</tbody></table></div>
  <p class="muted-note">Stolpca o snegu povesta, v kolikšnem deležu krajev in dni je bil na tleh sneg.</p>
  <h2>Kdo ima največ sreče</h2>
  <p class="archive-intro">Kolikokrat v {n} letih je imel kraj med svojimi počitnicami več sonca kot v tednu, ko je počitnikoval drugi del države.</p>
  <div class="zp-dve"><div><h3>Srečneži</h3>{tab(po[:8])}</div><div><h3>Smola</h3>{tab(po[::-1][:8])}</div></div>
  <p class="muted-note">Kraji z vsaj tisoč prebivalci.</p>
  <details class="zp-vsi"><summary>Vseh {len(kraji)} krajev</summary><div class="zp-dve">{tab(vsi[:len(vsi) // 2])}{tab(vsi[len(vsi) // 2:])}</div></details>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Kako računamo</h2>
  <p class="archive-intro">Za vsakega od 292 krajev seštejemo ure sonca od ponedeljka do petka v njegovem tednu počitnic in izračunamo povprečje za vsako stran. Izid ostane {rez[0]} : {rez[1]} tudi, če kraje utežimo po številu prebivalcev.</p>
  <p class="archive-intro">Vreme za pretekla leta je izračun iz arhiva ERA5, ne meritev. Jutranjo meglo v kotlinah lahko zgreši. V letih {", ".join(str(o["leto"]) for o in L if abs(o["u"][0] - o["u"][1]) < 1) or "—"} je bila razlika manjša od ene ure, zato bi po meritvah lahko zmagal tudi drugi.</p>
  <p class="archive-intro">Termine določa <a href="https://pisrs.si/pregledPredpisa?id=PRAV11347" rel="noopener">pravilnik o šolskem koledarju</a>, letošnje objavlja <a href="https://www.gov.si/teme/solski-koledar-za-osnovne-sole/" rel="noopener">ministrstvo</a>. Dvoboj se začne leta 2013, ko je začela veljati današnja delitev.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Številke in slike lahko objavite z navedbo »Meteorec« in povezavo na to stran. Dvoboj vdelate s to kodo:</p>
  <code class="zp-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Vreme: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), ponovna analiza ERA5 (Copernicus Climate Change Service). Relief: Copernicus DEM GLO-30, © DLR in Airbus. Satelitska podlaga: Copernicus Sentinel-2.@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/snezak/" class="mtn-avk-link">Koliko časa bo stal vaš snežak? →</a>
      <a href="/kurenti/" class="mtn-avk-link">Kurenti preganjajo zimo →</a>
      <a href="/vreme-v-gorah/" class="mtn-avk-link">Vreme v gorah →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}prizor.js?v={ver("zimske-pocitnice/prizor.js")}" defer></script>
<script src="{URL}pocitnice.js?v={ver("zimske-pocitnice/pocitnice.js")}" defer></script>'''
    body = re.sub(r"(?<=\d) %", "\u00a0%", body).replace("@@GLASBA@@", GLASBA if glasba else "")
    img = f"{seo.SITE}/og/zimske-pocitnice.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zimske počitnice", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}pocitnice.css?v={ver("zimske-pocitnice/pocitnice.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("zimske-pocitnice/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: {rez[0]} : {rez[1]}, drugi teden {drugi} od {n}, od 1950 {P['drugi']}")


GLASBA = ' Glasba: Felix Mendelssohn, Simfonija št. 4, »Italijanska«, izvaja <a href="https://archive.org/details/MusopenCollectionAsFlac" rel="noopener">Musopen Symphony Orchestra</a>, javna last.'


if __name__ == "__main__":
    main()
