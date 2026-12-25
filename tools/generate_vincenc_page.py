#!/usr/bin/env python3
"""
tools/generate_vincenc_page.py -- /vincenc/ (Bo na Vincenca sijalo sonce?). Brez omrežja, ročno; po spremembi podatkov, vincenc.js, prizor.js ali vincenc.css ga poženi (pečat ?v=).

Številke v besedilu računa isti izračun kot stran: node tools/vincenc_povzetek.mjs. Podatke pripravi tools/vincenc_podatki.py. Test: tools/test_vincenc.mjs.
Napoved za 22. januar bere stran sama iz /snezak/vreme.bin (snezak-vreme.yml, vsak dan).
"""
import hashlib
import html
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL, DIR = "/vincenc/", os.path.join(ROOT, "vincenc")
PUBLISHED = MODIFIED = "2026-12-25"
ZBORNIK = "https://www.kmetijski-zavod.si/Portals/0/Zbornik%20Vinski%20letnik%202025%20vinorodne%20de%C5%BEele%20Podravje.pdf"
esc = html.escape


def ver(p):
    with open(os.path.join(ROOT, p.strip("/")), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def st(v, n=1):
    return f"{v:.{n}f}".replace(".", ",").replace("-", "−")


def nastej(L):
    return ", ".join(L[:-1]) + " in " + L[-1]


def graf(leta):
    """Letniki 1966–2025: višina = ocena, zlata pika = sončen Vincenc, modra = oblačen, votla = ni podatka."""
    x, y = (lambda l: 46 + (l - 1966) * 14.9), (lambda o: 262 - (o - 2) * 78)
    s = "".join(f'<line class="m" x1="34" x2="940" y1="{y(o)}" y2="{y(o)}"/><text x="26" y="{y(o) + 5}" text-anchor="end">{o}</text>' for o in (2, 3, 4, 5))
    s += "".join(f'<text x="{x(l):.0f}" y="292" text-anchor="middle">{l}</text>' for l in range(1970, 2026, 10))
    for z in leta:
        c = "n" if z["h"] is None else "s" if z["h"] >= 4.5 else "o"
        s += f'<a href="{URL}?letnik={z["leto"]}" data-letnik="{z["leto"]}"><circle class="{c}" cx="{x(z["leto"]):.1f}" cy="{y(z["ocena"]):.1f}" r="6.6"><title>{z["leto"]}: {z["opis"]}, {z["ur"]}</title></circle></a>'
    return s


def main():
    P = json.loads(subprocess.run(["node", os.path.join(ROOT, "tools", "vincenc_povzetek.mjs")], check=True, capture_output=True, text=True).stdout)
    mb = P["kraji"][0]
    delni = P["manjka"] > 0
    ds, do = mb["soncnihDobrih"] / mb["soncnih"], mb["oblacnihDobrih"] / mb["oblacnih"]
    pod = [k for k in P["kraji"] if k["dezela"] == "Podravje"]
    velja = mb["p"] < .05 and ds > do
    title = "Bo na Vincenca sijalo sonce? Pregovor in 60 letnikov"
    desc = "Če na Vincenca sonce sije, se dobro vino v čaše vlije. Pregovor smo preverili na 60 vinskih letnikih. Poiščite svojega in napoved za 22. januar."
    sodba = "Pregovor se je v teh letih obnesel" if velja else "Ne. Dobri letniki so prihajali po sončnem in po oblačnem Vincencu"
    kratko = (f'V Mariboru je bilo od leta 1966 na Vincenca sončno v {mb["soncnih"]} od {mb["let"]} let. Po sončnem Vincencu je bil letnik boljši od povprečja svojega desetletja v {mb["soncnihDobrih"]} od {mb["soncnih"]} primerov, '
              f'po oblačnem v {mb["oblacnihDobrih"]} od {mb["oblacnih"]}.')
    slucaj = (f'Tolikšna razlika bi po naključju nastala redko, v približno {round(mb["p"] * 100)} od 100 primerov. Vzroka to ne dokazuje.' if velja else
              f'Tolikšno ali večjo razliko bi po naključju dobili v približno {round(mb["p"] * 100)} od 100 primerov, zato je ne moremo pripisati soncu.' if mb["p"] < .98 else 'Razlika je tako majhna, da jo naključje zlahka naredi samo.')
    rast = P["rast"]
    vpliv = ""
    if rast:
        ime = {"t": "temperaturo", "sonce": "številom sončnih ur", "pad": "količino padavin"}
        moc = lambda r: "skoraj ni povezave" if abs(r) < .15 else "je šibka povezava" if abs(r) < .35 else "je zmerna povezava" if abs(r) < .6 else "je močna povezava"        # noqa: E731
        vpliv = ('<h2>Kaj pa res vpliva na letnik?</h2>\n  <p class="archive-intro">Vino nastaja od aprila do septembra. Zato smo ocene letnikov primerjali še z vremenom v tej dobi, spet znotraj posameznega desetletja. '
                 + " ".join(f'Med oceno in {ime[k]} {moc(rast[k])} (r = {st(rast[k], 2)}).' for k in ("t", "sonce", "pad") if k in rast)
                 + f' Za sonce na Vincenca je r = {st(mb["r"], 2)}. Številka r pove, kako tesno gresta dve stvari skupaj: 0 pomeni, da povezave ni, 1 ali −1 pa popolno povezavo.</p>')
    faq = [
        ("Kdaj je sveti Vincenc?", "22. januarja. Vincenc je zavetnik vinogradnikov. V Beli krajini prazniku pravijo vinceče, na Hrvaškem Vincekovo."),
        ("Kaj pravi pregovor o Vincencu?", "»Če na Vincenca sonce sije, se dobro vino v čaše vlije.« Znana je tudi različica: »Če na Vinka sonce sveti, bo dosti rujnega vinca v kleti.«"),
        ("Ali pregovor drži?", f"{sodba}. {kratko}"),
        ("Kateri letniki so bili v Podravju najboljši?", "Najvišjo oceno, odlično ali 5, so po ocenjevanju Kmetijsko gozdarskega zavoda Maribor dobili letniki " + nastej([str(z["leto"]) for z in P["najboljsi"] if z["ocena"] == 5]) + "."),
        ("Zakaj na Vincenca na trto obesijo klobaso?", "Klobasa na trti naj bi naznanjala, da bo vse leto dovolj mesa in vina. Vinogradniki na ta dan simbolično obrežejo nekaj trt, odrezane rozge pa dajo doma v vodo in po brstih ugibajo, kako je trta prezimila."),
        ("Od kod podatki o soncu?", "Iz ponovne analize vremena ERA5. To je izračun modela na podlagi preteklih meritev, ne zapis postaje v vinogradu. Jutranjo meglo v dolini lahko zgreši, zato je v resnici sonca kdaj manj."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    krajsi = "".join(f'<option value="{i}">{esc(k["ime"])}</option>' for i, k in enumerate(P["kraji"]))
    gumbi_let = "".join(f'<button type="button" data-letnik="{l}">{l}</button>' for l in (1980, 1983, 1993, 2003, 2014, 2021))
    vr = lambda L: "".join(f'<tr><th><a href="{URL}?letnik={z["leto"]}" data-letnik="{z["leto"]}">{z["leto"]}</a></th><td>{esc(z["opis"])}</td><td class="st">{z["ur"] if z["h"] is not None else "ni podatka"}</td></tr>' for z in L)   # noqa: E731
    po_krajih = "".join(f'<tr><th>{esc(k["ime"])}</th><td>{k["dezela"]}</td><td class="st">{round(k["delezSoncnih"] * k["letVseh"])} od {k["letVseh"]}</td><td class="st">{st(k["povprecje"])}</td></tr>' for k in sorted(P["kraji"], key=lambda k: -k["delezSoncnih"]))
    bk = next(k for k in P["kraji"] if k["ime"] == "Metlika")
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1250" style="border:0" title="Kakšen letnik ste?" allow="fullscreen; web-share" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Bo na Vincenca sijalo sonce?", None)])}
  <h1 class="page-title">Bo na Vincenca sijalo sonce?</h1>
  <p class="archive-intro">»Če na Vincenca sonce sije, se dobro vino v čaše vlije.« Pregovor smo preverili na 60 vinskih letnikih. Spodaj sonce s 22. januarja teče v kozarec: višje ko je vino, boljši je bil letnik.</p>
<div class="vi" id="vi" data-kraj="Maribor" data-podatki="{URL}podatki.json?v={ver("vincenc/podatki.json")}"{f' data-glasba="{URL}glasba.mp3?v={ver("vincenc/glasba.mp3")}"' if glasba else ""}>
  <section class="vi-oder" id="vi-oder" aria-label="Letniki od 1966 do 2025: sonce na Vincenca in kakovost vina">
    <canvas id="vi-gl" aria-hidden="true"></canvas><canvas id="vi-ov" role="img" aria-label="Kozarec vina na sodu pred zimskim vinogradom, ob njem trta s klobaso"></canvas>
    <div class="vi-zg"><div><div class="vi-dat" id="vi-dat">1966</div><div class="vi-stanje" id="vi-stanje"></div><span class="vi-vr" id="vi-vr"></span></div>
      <div class="vi-st"><b id="vi-n">5</b><small id="vi-n-k">ocena letnika</small></div></div>
    <div class="vi-nal">Natakam</div><div class="vi-izid" id="vi-izid"></div>
    <div class="vi-sp"><input class="vi-cas" id="vi-cas" type="range" min="1966" max="2025" value="1966" step="0.01" aria-label="Letnik">
      <div class="vi-gumbi"><button type="button" id="vi-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj</span></button>
        <button type="button" class="r" id="vi-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="vi-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="vi-kart">
    <div>
      <h2>Kakšen letnik ste?</h2>
      <p>Vpišite leto rojstva, poroke ali steklenice iz kleti.</p>
      <form class="vi-form" id="vi-form" novalidate><input id="vi-leto" type="number" inputmode="numeric" min="1950" max="2026" aria-label="Letnica" placeholder="npr. 1983"><button type="submit">Natoči</button></form>
      <div class="vi-izbor" role="group" aria-label="Znani letniki">{gumbi_let}</div>
      <p id="vi-say" role="status"></p>
      <div class="vi-polja">
        <div><label for="vi-kraj">Sonce za kraj</label><select id="vi-kraj">{krajsi}</select></div>
        <div><label for="vi-ime">Ime za sliko (neobvezno)</label><input type="text" id="vi-ime" maxlength="24" autocomplete="off" placeholder="npr. Marta"></div>
      </div>
    </div>
    <div class="vi-desno">
      <div class="vi-res" id="vi-res" aria-live="polite" hidden>
        <p class="vi-r-kraj" id="vi-r-kraj"></p><div class="vi-r-vel" id="vi-r-vel"></div><p class="vi-r-pod" id="vi-r-pod"></p><div id="vi-r-opis"></div>
        <div class="vi-akc"><button type="button" id="vi-deli">Deli</button><button type="button" id="vi-shrani">Shrani sliko</button></div>
      </div>
      <div class="vi-napoved"><h2>Napoved za 22. januar</h2><p id="vi-nap" role="status">Nalagam napoved.</p>
        <details class="vi-vsi" id="vi-nap-o" hidden><summary>Vsi vinorodni kraji</summary><table class="stats"><tbody id="vi-nap-t"></tbody></table></details></div>
    </div>
  </section>
</div>
<p class="vi-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Bo na Vincenca sijalo sonce, Meteorec</a></p>

  <h2>Ali pregovor drži?</h2>
  <p class="archive-intro"><b>{sodba}.</b> {kratko} {slucaj}</p>
  <figure class="vi-graf"><svg viewBox="0 0 960 300" role="group" aria-label="Ocene letnikov od 1966 do 2025 in sonce na Vincenca">{graf(P["leta"])}</svg>
    <figcaption><span><i class="s"></i>sončen Vincenc</span><span><i class="o"></i>oblačen Vincenc</span>{'<span><i class="n"></i>ni podatka</span>' if delni else ''}<span>višje = boljša ocena</span></figcaption></figure>
  <p class="archive-intro">Letnike primerjamo znotraj desetletja, ker so ocene od šestdesetih let precej zrasle: povprečje prvega desetletja je bilo 3,2, zadnjega 4,4. Sončen je dan z vsaj 4,5 ure sonca, kar je dobra polovica največjega možnega.</p>
  <div class="vi-dve"><div><h2>Najboljši letniki</h2><div class="vi-tab"><table class="stats"><thead><tr><th>Letnik</th><th>Ocena</th><th class="st">Vincenc</th></tr></thead><tbody>{vr(P["najboljsi"])}</tbody></table></div></div>
  <div><h2>Najslabši za svoj čas</h2><div class="vi-tab"><table class="stats"><thead><tr><th>Letnik</th><th>Ocena</th><th class="st">Vincenc</th></tr></thead><tbody>{vr(P["najslabsi"])}</tbody></table></div></div></div>
  {vpliv}
  <h2>Konja osedlati</h2>
  <p class="archive-intro">V Adlešičih v Beli krajini so bili s soncem skromnejši. Po starem pregovoru zadošča, <a href="https://glasdezele.si/zanimivosti/god-sv-vincenca-ali-vincece/" rel="noopener">da se ga pokaže toliko, da bi lahko osedlali konja</a>, pa bo leto za vino dobro. Za Metliko smo to šteli kot vsaj 20 minut sonca: pogoj je bil izpolnjen v {bk["konj"]} od {bk["letVseh"]} let. S takim pregovorom vinogradnik redko obupa.</p>
  <h2>Kje je na Vincenca največ sonca?</h2>
  <div class="vi-tab"><table class="stats"><thead><tr><th>Kraj</th><th>Dežela</th><th class="st">Sončnih let</th><th class="st">Ur v povprečju</th></tr></thead><tbody>{po_krajih}</tbody></table></div>
  <p class="muted-note">Vincencevo od leta 1950 do 2026. Bližnji kraji imajo lahko enake številke, ker izračun ne loči razdalj pod približno 25 kilometrov.</p>
  <h2>Zakaj klobasa na trti?</h2>
  <p class="archive-intro">Vincenc velja za začetek vinogradniškega leta. Vinogradniki simbolično obrežejo nekaj trt in nanje <a href="https://slovenskenovice.delo.si/novice/slovenija/novo-leto-se-zacne-na-vincenca" rel="noopener">obesijo klobase, ki naj bi napovedovale leto z dovolj mesa in vina</a>. Odrezano vejico postavijo doma v vodo in na toplo. Ko ozeleni, pokaže, kako je trta prestala zimo. V Beli krajini je gospodar včasih v vinograd vzel tudi <a href="https://glasdezele.si/zanimivosti/god-sv-vincenca-ali-vincece/" rel="noopener">božičnik, praznični kruh, prihranjen od božiča</a>.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Od kod so podatki</h2>
  <p class="archive-intro">Ocene letnikov so iz zbornika <a href="{ZBORNIK}" rel="noopener">Vinski letnik 2025</a> Kmetijsko gozdarskega zavoda Maribor. Veljajo za vinorodno deželo Podravje, do leta 1998 so na istem ocenjevanju sodelovala tudi vina iz Posavja. Za Primorsko tako dolge vrste ocen nismo našli, zato tam pokažemo samo sonce. Opisane ocene po letu 2005 imajo decimalke, starejše so zaokrožene na pol ocene.</p>
  <p class="archive-intro">Ure sonca in temperature so izračun ERA5, ne meritev postaj.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Izračun in graf lahko objavite z navedbo »Meteorec« in povezavo na to stran, pri ocenah letnikov navedite še Kmetijsko gozdarski zavod Maribor. Kozarec z letniki vdelate s to kodo:</p>
  <code class="vi-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Vreme: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), ponovna analiza ERA5 (Copernicus Climate Change Service).@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/prvo-sonce/" class="mtn-avk-link">Prvo sonce leta →</a>
      <a href="/brez-sonca/" class="mtn-avk-link">Kraji brez sonca →</a>
      <a href="/snezak/" class="mtn-avk-link">Koliko časa bo stal vaš snežak? →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="/snezak/model.js?v={ver("snezak/model.js")}" defer></script>
<script src="{URL}prizor.js?v={ver("vincenc/prizor.js")}" defer></script>
<script src="{URL}vincenc.js?v={ver("vincenc/vincenc.js")}" defer></script>'''
    body = body.replace("@@GLASBA@@", ' Glasba: Antonio Vivaldi, Jesen iz Štirih letnih časov, prvi stavek, priredba za godala <a href="https://opengameart.org/content/vivaldi-the-four-seasons-arranged-for-strings" rel="noopener">Gregor Quendel</a>, <a href="https://creativecommons.org/licenses/by/4.0/deed.sl" rel="noopener">CC BY 4.0</a>, skrajšano in glasnostno izravnano.' if glasba else "")
    img = f"{seo.SITE}/og/vincenc.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Bo na Vincenca sijalo sonce?", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}vincenc.css?v={ver("vincenc/vincenc.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("vincenc/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: p = {mb['p']:.2f}, sončnih {mb['soncnih']}/{mb['let']}" + (f"; ⚠ MANJKA {P['manjka']} let, NI ZA OBJAVO" if delni else ""), [f"{k['ime']} {k['p']:.2f}" for k in pod])


if __name__ == "__main__":
    main()
