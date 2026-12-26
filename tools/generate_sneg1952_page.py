#!/usr/bin/env python3
"""
tools/generate_sneg1952_page.py -- /sneg-1952/ (Sneg leta 1952 pred vašimi vrati). Brez omrežja, ročno; po spremembi podatkov, skript, sloga ali sličic ga poženi (pečat ?v=).

Podatki: tools/build_sneg_1952.py (karta in meritve ARSO), karta: tools/build_sneg_1952_karta.py, prizor: tools/sneg_1952_izris/. Številke krajev računa isti izračun kot stran (sneg-1952/sneg.js). Test: tools/test_sneg1952.mjs.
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL, DIR = "/sneg-1952/", os.path.join(ROOT, "sneg-1952")
PUBLISHED = MODIFIED = "2026-12-25"
OKVIR = (13.33, 45.38, 16.65, 46.92)          # isti kot KARTA_OKVIR v build_sneg_1952_karta.py
PALETA = ["#c4bb96", "#dee9f3", "#bcd7ee", "#92bfe5", "#629ed7", "#3a77be", "#24529e", "#162c6c"]
PORO = "https://meteo.arso.gov.si/uploads/probase/www/climate/text/sl/weather_events/vremenske-skrajnosti-slovenija-10dni-nekaj-mesecev.pdf"
NAPISI = [("Ljubljana", "d"), ("Maribor", "l"), ("Celje", "d"), ("Kranj", "d"), ("Koper", "d"), ("Nova Gorica", "d"), ("Novo mesto", "d"), ("Murska Sobota", "l"), ("Postojna", "d"), ("Kočevje", "d"), ("Bovec", "d"), ("Slovenj Gradec", "d")]
# preglednica 1 poročila ARSO: kraj, 12. 2., 15. 2., ime kraja na strani (če obstaja)
MERITVE = [("Dom na Komni", 218, 400, None), ("Mrzli Studenec na Pokljuki", 138, 304, None), ("Stara Fužina", 95, 263, None), ("Rateče", 90, 240, None), ("Šentjošt nad Horjulom", 70, 205, None), ("Idrija", 72, 201, "Idrija"), ("Železniki", 74, 200, "Železniki"), ("Kobarid", 65, 189, "Kobarid"), ("Bovec", 66, 188, "Bovec"), ("Bled", 58, 180, "Bled"),
           ("Žiri", 71, 176, "Žiri"), ("Vrhnika", 47, 168, "Vrhnika"), ("Ljubljana", 48, 146, "Ljubljana"), ("Kočevje", 39, 141, "Kočevje"), ("Gornji Grad", 49, 130, "Gornji Grad"), ("Ribnica", 5, 128, "Ribnica"), ("Postojna", 10, 94, "Postojna"), ("Morsko pri Kanalu", 0, 70, None)]
esc = html.escape
NODE = """const S=require('./sneg-1952/sneg.js'),P=require('./sneg-1952/prizor.js'),D=JSON.parse(require('fs').readFileSync('sneg-1952/kraji.json'));
console.log(JSON.stringify({vis:P.VIS,kraji:D.kraji.map((k,i)=>Object.assign(S.kraj(D,i),{sneg:S.sneg(S.kraj(D,i)),segal:S.segal(S.kraj(D,i),170),lat:k[1],lon:k[2]}))}))"""


def ver(p):
    with open(os.path.join(ROOT, p.strip("/")), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def main():
    P = json.loads(subprocess.run(["node", "-e", NODE], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    kr = {k["ime"]: k for k in P["kraji"]}
    for ime, a, b, k in MERITVE:
        assert not k or (kr[k]["prej"], kr[k]["izm"]) == (a, b), ime
    title = "Sneg leta 1952: do kod bi segal vam?"
    desc = "Februarja 1952 je bilo v Ljubljani 146 cm snega. Vpišite kraj in svojo višino in poglejte, do kod bi vam segal pred domačimi vrati."
    faq = [
        ("Koliko snega je bilo leta 1952 v Ljubljani?", "15. februarja 1952 je bila snežna odeja v Ljubljani debela 146 cm. Tri dni prej je bilo snega 48 cm."),
        ("Kje je bilo februarja 1952 največ snega?", "Med postajami v poročilu ARSO ga je bilo največ pri Domu na Komni, 400 cm. V dolinah izstopata Stara Fužina v Bohinju z 263 cm in Rateče z 240 cm."),
        ("Je bil to najvišji sneg povsod po Sloveniji?", "Ne. V precejšnjem delu Slovenije je bil takrat dosežen rekord, ne pa povsod. V Kočevju je bila odeja februarja 1969 debela 148 cm, leta 1952 pa 141 cm. Na Obali snega skoraj ni bilo."),
        ("Zakaj je takrat zapadlo toliko snega?", "Ciklon je od 12. do 16. februarja vztrajal v bližini Slovenije in dovajal vlažen zrak, hkrati pa se je v noči na 13. februar občutno ohladilo. Novi sneg je padel na že debelo odejo od konca januarja."),
        ("Kdaj se je sneg stalil?", "Počasi. Po sneženju je bilo približno štirideset dni pretežno suho. Kjer je bilo snega najmanj, je skopnel do začetka marca, v alpskih dolinah pa je ležal do aprila."),
        ("Od kod podatek za moj kraj?", "Za petnajst krajev je na strani meritev postaje. Za druge smo razpon prebrali s karte ARSO, zato je natančen toliko kot karta."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    v = lambda f: f'{URL}{f}?v={ver("sneg-1952/" + f)}'                                                 # noqa: E731
    slike = {str(cm): f'{URL}s-{cm}$.webp?v={ver(f"sneg-1952/s-{cm}.webp")}' for cm in P["vis"]}
    slike.update({k: v(f"{k}.webp") for k in ("prag", "odrasel", "otrok")})
    lega = lambda k: f'left:{(k["lon"] - OKVIR[0]) / (OKVIR[2] - OKVIR[0]) * 100:.2f}%;top:{(OKVIR[3] - k["lat"]) / (OKVIR[3] - OKVIR[1]) * 100:.2f}%'   # noqa: E731
    mesta = "".join(f'<span class="sn-m {s}" style="{lega(kr[n])}">{esc(n)}</span>' for n, s in NAPISI)
    razp = ["pod 3", "3–10", "10–20", "20–40", "40–80", "80–120", "120–200", "nad 200"]
    leg = "".join(f'<span><i style="background:{b}"></i>{r}</span>' for b, r in zip(PALETA, razp))
    vrst = "".join(f'<tr><th>{f"""<a href="{URL}?kraj={seo.html.escape(k.lower())}" data-kraj="{esc(k)}">{esc(n)}</a>""" if k else esc(n)}</th><td class="st">{a}</td><td class="st"><b>{b}</b></td><td class="st">{b - a}</td></tr>' for n, a, b, k in MERITVE)
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1150" style="border:0" title="Sneg leta 1952 pred vašimi vrati" allow="fullscreen; web-share; geolocation" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Sneg leta 1952", None)])}
  <h1 class="page-title">Sneg leta 1952 pred vašimi vrati</h1>
  <p class="archive-intro">15. februarja 1952 je bilo v Ljubljani 146 cm snega. Nastavite svojo višino in poglejte, do kod bi segal vam.</p>
<div class="sn" id="sn" data-kraji="{v("kraji.json")}" data-slike="{esc(json.dumps(slike, separators=(",", ":")))}" data-okvir="{list(OKVIR)}"{f' data-glasba="{v("glasba.mp3")}"' if glasba else ""}>
  <div class="sn-dva">
  <section class="sn-oder" id="sn-oder" aria-label="Sneg pred hišnimi vrati">
    <canvas id="sn-gl" role="img" aria-label="Hiša zvečer, merilna palica in človek vaše višine, ob njih narašča sneg"></canvas>
    <div class="sn-zg"><div><b class="sn-kje" id="sn-kje">Ljubljana</b><span class="sn-kdaj" id="sn-kdaj">15. februarja 1952</span></div><b class="sn-n" id="sn-n">146 cm</b></div>
    <div class="sn-nal">Sneži</div>
  </section>
  <section class="sn-plosca" aria-label="Kraj in višina">
    <p class="sn-izid" id="sn-izid" role="status">Sneg bi vam segal do brade.</p>
    <p class="sn-pod" id="sn-pod">Izmerjeno. 12. februarja ga je bilo 48&nbsp;cm.</p>
    <label class="sn-l" for="sn-visina">Vaša višina <b id="sn-vis">170 cm</b></label>
    <input class="sn-cas" id="sn-visina" type="range" min="60" max="210" value="170" step="1">
    <label class="sn-l" for="sn-kraj">Vaš kraj</label>
    <form class="sn-form" id="sn-form" novalidate><input id="sn-kraj" list="sn-kraji" autocomplete="off" placeholder="npr. Kranj"><datalist id="sn-kraji"></datalist><button type="submit">Poišči</button></form>
    <button type="button" class="sn-moja" id="sn-moja">{ic('<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0113 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>', line)}Moja lokacija</button>
    <p id="sn-say" role="status"></p>
    <div class="sn-gumbi"><button type="button" id="sn-play">{ic('<path d="M5 12a7 7 0 1 0 2.3-5.2M7 3v4h4"/>', line)}<span>Naj spet sneži</span></button><button type="button" id="sn-shrani">Shrani sliko</button><button type="button" id="sn-deli">Deli</button>
      <button type="button" id="sn-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
      <button type="button" id="sn-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div>
    <p class="muted-note">Višina in lokacija ostaneta v vaši napravi.</p>
  </section>
  </div>
  <section class="sn-zem"><h2>Kje je bilo snega največ?</h2><p>Približno polovica Slovenije je imela 15. februarja 1952 vsaj meter snega. Dotaknite se kraja na zemljevidu.</p>
    <div class="sn-karta" id="sn-karta"><img src="{v("karta.webp")}" width="1280" height="857" loading="lazy" alt="Zemljevid višine snega 15. februarja 1952: v Julijskih Alpah nad dva metra, v Ljubljani med 120 in 200 cm, v Pomurju 40 do 80 cm, na Obali skoraj nič">{mesta}<span class="sn-pika" id="sn-pika" hidden><em></em></span></div>
    <div class="sn-leg" aria-label="Višina snega v centimetrih"><b>Sneg (cm)</b>{leg}</div>
    <p class="muted-note">Vir: ARSO, karta višine snežne odeje 15. februarja 1952, prerisana na naš relief.</p>
  </section>
</div>
<p class="sn-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Sneg leta 1952 pred vašimi vrati, Meteorec</a></p>

  <h2>Mesec dni, ki je zasul Slovenijo</h2>
  <ol class="sn-potek">
    <li><b>17. januarja</b><span>Zima je bila do takrat mila in po nižinah skoraj brez snega. Ta dan se vreme obrne.</span></li>
    <li><b>28. januarja</b><span>Sneži z nevihtami. V Kočevju zapade 58 cm, v Ljubljani 53 cm snega.</span></li>
    <li><b>2. februarja</b><span>V Bovcu leži 169 cm snega, v Kranjski Gori 137 cm. Naslednjih deset dni je mrzlo in suho.</span></li>
    <li><b>12. februarja</b><span>Prihaja nov ciklon. Najprej marsikje dežuje, v noči na 13. februar pa se občutno ohladi.</span></li>
    <li><b>15. februarja</b><span>Ponekod je v 48 urah zapadlo več kot meter in pol snega. V precejšnjem delu Slovenije je odeja rekordna.</span></li>
  </ol>
  <h2>Trije dnevi v številkah</h2>
  <p class="archive-intro">V Ribnici je bilo 12. februarja 5 cm snega, tri dni pozneje pa 128 cm.</p>
  <div class="sn-tab"><table class="stats"><thead><tr><th>Postaja</th><th class="st">12. februarja</th><th class="st">15. februarja</th><th class="st">Razlika</th></tr></thead><tbody>{vrst}</tbody></table></div>
  <p class="muted-note">Višina snega v centimetrih. Vir: ARSO. Vse postaje so v <a href="{PORO}" rel="noopener">poročilu o vremenskih skrajnostih</a>.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Kako smo to naredili</h2>
  <p class="archive-intro">Višine snega so iz poročila ARSO o vremenskih skrajnostih v letih 1948–2018. Kjer je merila postaja, pokažemo meritev. V Celju, Mariboru in Slovenj Gradcu je bila odeja najvišja dan pozneje, 16. februarja. Za druge kraje smo razpon prebrali s karte in ga preverili na osemnajstih postajah. Pri sedemnajstih se je ujemal, v Bovcu je karta kazala več kot 200 cm, izmerili pa so jih 188.</p>
  <p class="archive-intro">Kjer poznamo samo razpon, je sneg v prizoru narisan približno na sredini. Hiša in človek sta ponazorjena, merilna palica pa je v pravem razmerju. Zameti, sneg s streh in zasneženo dvorišče so lahko segali precej višje.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Slike lahko objavite z navedbo »Meteorec« in povezavo na to stran, podatke z navedbo »Vir: ARSO«. Prizor vdelate s to kodo:</p>
  <code class="sn-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Podatki o snegu: Agencija Republike Slovenije za okolje, <a href="{PORO}" rel="noopener">Vremenske skrajnosti v Sloveniji v obdobju 1948–2018, 3. del</a>. Relief: Copernicus DEM GLO-30, © DLR in Airbus. Prizor je narisan v 3D: človek in otrok <a href="https://grab3d.com/" rel="noopener">Grab3D</a>, omet, kamen in les <a href="https://polyhaven.com/" rel="noopener">Poly Haven</a> (CC0).@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Božični sneg od leta 1961 →</a>
      <a href="/rojstnodnevno-vreme/" class="mtn-avk-link">Vreme na dan vašega rojstva →</a>
      <a href="/snezak/" class="mtn-avk-link">Koliko časa bo stal vaš snežak? →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{v("prizor.js")}" defer></script>
<script src="{v("sneg.js")}" defer></script>'''
    body = body.replace("@@GLASBA@@", GLASBA if glasba else "")
    img = f"{seo.SITE}/og/sneg-1952.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Sneg leta 1952", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{v("sneg.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    izm = sum(1 for k in P["kraji"] if k["izm"]); assert izm == 15, izm
    seo.write_page("sneg-1952/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: {len(P['kraji'])} krajev, {izm} z meritvijo; Rečica {kr['Rečica ob Savinji']['sneg']}, Ljubljana {kr['Ljubljana']['sneg']}")


GLASBA = ' Glasba: Johannes Brahms, 3. simfonija, 3. stavek, izvaja <a href="https://archive.org/details/MusopenCollectionAsFlac" rel="noopener">Češki narodni simfonični orkester</a> (Musopen), javna last.'


if __name__ == "__main__":
    main()
