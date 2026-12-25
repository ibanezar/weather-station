#!/usr/bin/env python3
"""
tools/generate_snezak_page.py -- /snezak/ (Koliko časa bo stal vaš snežak?). Brez omrežja; poganja ga snezak-vreme.yml takoj za tools/snezak_vreme.py.

Številke v besedilu računa isti model kot stran: node tools/snezak_povzetek.mjs (bere snezak/vreme.bin). Po spremembi model.js, prizor.js,
snezak.js ali snezak.css poženi ta skript (pečat ?v=). Test: tools/test_snezak.mjs.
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
URL, DIR = "/snezak/", os.path.join(ROOT, "snezak")
PUBLISHED = "2026-12-25"
PRIVZETO = "recica-ob-savinji"
IZBOR = ["ljubljana", "maribor", "celje", "kranjska-gora", "novo-mesto", "koper", "recica-ob-savinji", "kredarica"]
esc = html.escape


def ver(n):
    with open(os.path.join(DIR, n), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def main():
    P = json.loads(subprocess.run(["node", os.path.join(ROOT, "tools", "snezak_povzetek.mjs")], check=True, capture_output=True, text=True).stdout)
    T = json.load(open(os.path.join(DIR, "preizkus.json"), encoding="utf-8"))
    obr = json.load(open(os.path.join(DIR, "kraji.json"), encoding="utf-8"))["obris"]
    po = {k["slug"]: k for k in P["kraji"]}
    title = "Koliko časa bo stal vaš snežak? Izračun za vaš kraj"
    desc = "Vpišite kraj in višino snežaka. Po napovedi izračunamo, kdaj mu pade glava in kdaj ostane samo lužica. Za 292 krajev po Sloveniji."
    faq = [
        ("Koliko časa zdrži snežak?", f"Odvisno od vremena in velikosti. Meter in pol visok snežak pri 5 °C, šibkem vetru in oblačnem nebu po našem modelu izgubi glavo v približno treh dneh, zadnji sneg pa se stopi po slabih dveh tednih. Pri 10 °C in vetru glava pade že prej kot v enem dnevu. Pod ničlo lahko stoji tedne."),
        ("Kaj snežaka stopi najhitreje?", "Topel, vlažen in vetroven zrak. Ko se vlaga iz zraka zgosti na mrzlem snegu, odda veliko toplote, veter pa ves čas dovaja svež topel zrak. Decembrsko sonce je nizko in šibko, bel sneg pa večino svetlobe odbije."),
        ("Ali šal in lonec snežaka grejeta?", "Ne, ker snežak ne proizvaja toplote. Suha tkanina ga celo ščiti pred toplim zrakom in soncem. V izračunu oblačila niso upoštevana."),
        ("Zakaj večji snežak zdrži dlje?", "Toplota prihaja skozi površino, stopiti pa mora vso prostornino. Dvakrat višji snežak ima štirikrat večjo površino in osemkrat več snega, zato po našem izračunu zdrži približno dvainpolkrat dlje."),
        ("Kdaj se sneg najbolje prijema?", "Okoli ničle, ko je sneg rahlo vlažen. Pri hudem mrazu je suh in se kepe ne držijo skupaj. Najbolje je, če po gradnji spet zmrzne, saj se površina strdi."),
        ("Kako zanesljiv je izračun?", "To je ocena. Napoved za prve tri do štiri dni je dobra, za drugi teden precej slabša, zato je ob datumu razpon. Izračun ne pozna otrok, psov in žoge."),
    ]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'                   # noqa: E731
    line, glasba = ' class="c"', os.path.exists(os.path.join(DIR, "glasba.mp3"))
    xy = lambda lo, la: f"{(lo - 13.33) * 640 / 3.3:.1f} {(46.9 - la) * 640 / 3.3 / .69340:.1f}"         # noqa: E731  (isto kot xy() v snezak.js, cos 46,1°)
    obris = "M" + "L".join(xy(*p) for p in obr) + "Z"
    vr = lambda L: "".join(f'<tr><th><a href="{URL}?kraj={k["slug"]}" data-kraj="{k["slug"]}">{esc(k["ime"])}</a></th><td class="st">{k["dni"]}</td><td class="st">{k["do"]}</td></tr>' for k in L)   # noqa: E731
    izbor = "".join(f'<button type="button" data-kraj="{s}" aria-pressed="{"true" if s == PRIVZETO else "false"}">{esc(po[s]["ime"])}</button>' for s in IZBOR)
    meje = P["meje"]
    leg = [f"manj kot {meje[0]} dan"] + [f"{a} do {b}" for a, b in zip(meje, meje[1:])] + [f"več kot {meje[-1]} dni"]
    legenda = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in zip(P["barve"], leg))
    veliki = ", ".join(f'{po[s]["ime"]} {po[s]["kratko"]}' for s in ("ljubljana", "maribor", "celje", "kranj", "koper", "novo-mesto"))
    vdelava = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="1400" style="border:0" title="Koliko časa bo stal vaš snežak?" allow="geolocation; fullscreen; web-share" loading="lazy"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Snežak", None)])}
  <h1 class="page-title">Koliko časa bo stal vaš snežak?</h1>
  <p class="archive-intro">Izberite kraj in višino. Po vremenski napovedi izračunamo, kdaj snežaku pade glava in kdaj ostane samo še lužica z loncem.</p>
<div class="sn" id="sn" data-kraj="{PRIVZETO}" data-kraji="{URL}kraji.json?v={ver("kraji.json")}" data-vreme="{URL}vreme.bin?v={ver("vreme.bin")}"{f' data-glasba="{URL}glasba.mp3?v={ver("glasba.mp3")}"' if glasba else ""}>
  <section class="sn-oder" id="sn-oder" aria-label="Snežak, ki se tali po napovedi za izbrani kraj">
    <canvas id="sn-gl" aria-hidden="true"></canvas><canvas id="sn-ov" role="img" aria-label="Snežak z loncem na glavi, šalom in metlo na zasneženem travniku"></canvas>
    <div class="sn-zg"><div><div class="sn-dat" id="sn-dat">Snežak</div><div class="sn-stanje" id="sn-stanje"></div><span class="sn-vr" id="sn-vr"></span></div>
      <div class="sn-st"><b id="sn-n">1,50 m</b><small id="sn-n-k"></small></div></div>
    <div class="sn-nal">Valjam kepe</div><div class="sn-dog" id="sn-dog" role="status"></div>
    <div class="sn-sp"><input class="sn-cas" id="sn-cas" type="range" min="0" max="100" value="0" step="1" aria-label="Čas od postavitve snežaka">
      <div class="sn-gumbi"><button type="button" id="sn-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Predvajaj</span></button>
        <button type="button" class="r" id="sn-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="sn-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <div class="sn-izbor" id="sn-izbor" role="group" aria-label="Izbrani kraji">{izbor}</div>
  <section class="sn-kart">
    <div>
      <h2>Vaš snežak</h2>
      <form class="sn-form" id="sn-form"><input id="sn-kraj" list="sn-list" autocomplete="off" enterkeyhint="search" aria-label="Kraj" placeholder="Kraj, npr. Mozirje"><datalist id="sn-list"></datalist><button type="submit">Izračunaj</button></form>
      <button type="button" class="sn-moja" id="sn-moja" hidden>{ic('<circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>')}Uporabi mojo lokacijo</button>
      <p id="sn-say" role="status"></p>
      <div class="sn-polja">
        <div><label for="sn-vis">Višina <output id="sn-vis-o" for="sn-vis">1,5 m</output></label><input class="sn-vis" id="sn-vis" type="range" min="0.4" max="4" step="0.1" value="1.5"></div>
        <fieldset><legend>Kje stoji?</legend><div class="sn-seg"><label><input type="radio" name="lega" id="sn-sonce" checked><span>Na soncu</span></label><label><input type="radio" name="lega" id="sn-senca"><span>V senci</span></label></div></fieldset>
        <div><label for="sn-kdaj">Kdaj ga postavite?</label><select id="sn-kdaj"><option>zdaj</option></select></div>
        <div><label for="sn-ime">Ime za sliko (neobvezno)</label><input type="text" id="sn-ime" maxlength="24" autocomplete="off" placeholder="npr. Bine"></div>
      </div>
    </div>
    <div class="sn-res" id="sn-res" aria-live="polite" hidden>
      <p class="sn-r-kraj" id="sn-r-kraj"></p><div class="sn-r-vel" id="sn-r-vel"></div><p class="sn-r-pod" id="sn-r-pod"></p><div id="sn-r-opis"></div>
      <figure class="sn-kriv"><svg id="sn-r-kriv" viewBox="0 0 460 190" role="img" aria-label="Višina snežaka in temperatura zraka do konca"></svg><figcaption>Modro: višina snežaka. Oranžno: temperatura zraka.</figcaption></figure>
      <div class="sn-akc"><button type="button" id="sn-deli">Deli</button><button type="button" id="sn-shrani">Shrani sliko</button></div>
      <p class="sn-op">Izračun po napovedi, ni zagotovilo. Ali je pri vas sploh kaj snega, ne preverja: <a href="/snegofili/">kje je zdaj sneg</a>. <span id="sn-osv"></span></p>
    </div>
  </section>
  <noscript><p>Izračun za izbrani kraj potrebuje JavaScript. Lestvica za danes je spodaj.</p></noscript>

  <h2>Kje bi stal najdlje?</h2>
  <p class="archive-intro">Snežak, visok meter in pol, postavljen {P["danes"]}: {veliki}. Karta in lestvici se prilagodijo višini, legi in dnevu, ki jih izberete zgoraj.</p>
  <figure class="sn-karta"><svg viewBox="0 0 640 428" role="group" aria-label="Koliko dni bi snežak obdržal glavo po krajih"><path class="o" d="{obris}"/><g id="sn-tocke"></g></svg>
    <div class="sn-leg">{legenda}</div><figcaption class="muted-note" id="sn-karta-o">Dnevi do padca glave</figcaption></figure>
  <div class="sn-dve"><div><h2>Najdlje</h2><div class="sn-tab"><table class="stats"><thead><tr><th>Kraj</th><th class="st">Dni</th><th class="st">Do</th></tr></thead><tbody id="sn-naj">{vr(P["naj"])}</tbody></table></div></div>
  <div><h2>Najmanj časa</h2><div class="sn-tab"><table class="stats"><thead><tr><th>Kraj</th><th class="st">Dni</th><th class="st">Do</th></tr></thead><tbody id="sn-najm">{vr(P["najm"])}</tbody></table></div></div></div>
</div>
<p class="sn-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Koliko časa bo stal vaš snežak, Meteorec</a></p>
  <h2>Snežak iz novembrskega snega</h2>
  <p class="archive-intro">{esc(T["besedilo"])}</p>
  <h2>Kako je izračunano</h2>
  <p class="archive-intro">Snežak je v računu iz treh kep v razmerju 4 : 3 : 2 in gostoto 420 kilogramov na kubični meter, kolikor ima dobro zvaljan sneg. Meter in pol visok tako tehta okoli 130 kilogramov. Za vsako kepo vsako uro izračunamo, koliko toplote dobi od sonca, toplega zraka in vetra, vlage, dežja in neba, koliko je odda ponoči in koliko snega se zato stopi.</p>
  <p class="archive-intro">Glava pade, ko izgubi polovico premera. Pravi snežak se lahko prevrne prej, ker se na sončni strani tali hitreje in se nagne. Razpon ob datumu pove, kaj se zgodi, če je za stopinjo do tri topleje ali hladneje od napovedi, veter močnejši ali šibkejši in sneg bolj ali manj zbit.</p>
  <p class="archive-intro"><b>Izračuna še nismo preverili na pravem snežaku.</b> Če ga postavite, nam na <a href="https://www.facebook.com/meteorec.si" rel="noopener">Facebooku</a> pošljite sliko, višino, kraj in uro, nato pa še sliko, ko izgubi glavo. S temi podatki bomo model popravili.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Svetovni dan snežaka</h2>
  <p class="archive-intro">Praznuje se 18. januarja, ker je osmica podobna snežaku, enica pa njegovi metli. Leta 2010 si ga je <a href="https://www.ardalpha.de/wissen/geschichte/kulturgeschichte/schneemann-bauen-tipps-anleitung-bedeutung-erfunden-welttag-schnee-100.html" rel="noopener">izmislil nemški zbiralec snežakov Cornelius Grätz</a>. Najvišji snežak na svetu je stal leta 2020 v Avstriji in je meril <a href="https://www.rtvslo.si/zabava-in-slog/zanimivosti/avstrijci-proslavljajo-rekord-imajo-najvisjega-snezaka-na-svetu/513360" rel="noopener">38,04 metra</a>.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Izračun lahko objavite z navedbo »Meteorec« in povezavo na to stran. Snežaka z iskalnikom vdelate s to kodo:</p>
  <code class="sn-koda" tabindex="0">{esc(vdelava)}</code>
  <p class="muted-note">Napoved: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), osvežena vsak dan. Višina hribov, ki zakrivajo sonce: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, zagotavljata EU in ESA; vse pravice pridržane.@@GLASBA@@</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/zima/snezna-karta/" class="mtn-avk-link">Kje bo snežilo? →</a>
      <a href="/zima/meja-snezenja/" class="mtn-avk-link">Meja sneženja →</a>
      <a href="/brez-sonca/" class="mtn-avk-link">Kraji brez sonca →</a>
      <a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Božični časovni stroj →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}model.js?v={ver("model.js")}" defer></script>
<script src="{URL}prizor.js?v={ver("prizor.js")}" defer></script>
<script src="{URL}snezak.js?v={ver("snezak.js")}" defer></script>'''
    body = body.replace("@@GLASBA@@", ' Glasba: Erik Satie, Gymnopédie št. 1, klavir Robin Alciatore, <a href="https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg" rel="noopener">posnetek Musopen</a> v javni lasti, glasnost je prilagojena.' if glasba else "")
    img, sprem = f"{seo.SITE}/og/snezak.jpg", max(PUBLISHED, P["datum"])
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=sprem, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Snežak", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}snezak.css?v={ver("snezak.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("snezak/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    with open(os.path.join(DIR, "danes.json"), "w", encoding="utf-8") as f:      # za varuh svežine (check_freshness.py) in medije
        json.dump({"opis": "Koliko dni bi 1,5 m visok snežak na soncu obdržal glavo, po napovedi (izračun, ne meritev). Vir: Meteorec, meteorec.si/snezak", "generated_at": P["osvezeno"],
                   "kraji": [{"kraj": k["ime"], "visina_m": k["m"], "dni": k["dni"], "do": k["do"]} for k in P["kraji"]]}, f, ensure_ascii=False, indent=0)
    print(f"✓ {URL}: napoved {P['datum']}, najdlje {P['naj'][0]['ime']}, najmanj {P['najm'][0]['ime']} {P['najm'][0]['dni']}")


if __name__ == "__main__":
    main()
