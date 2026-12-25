#!/usr/bin/env python3
"""
tools/generate_rojstni_page.py — /rojstnodnevno-vreme/ »Vreme na dan, ko ste se rodili« (18. 11. 2026, prenova 25. 12. 2026)

Stran: datum in kraj (292 krajev) -> vreme tistega dne in vseh rojstnih dni od 1950, prizor (prizor.js), koledar vseh datumov, slika za deljenje.
Podatki (enkratno, ročno): tools/era5_arhiv.py -> tools/rojstni_podatki.py --preveri/--zapisi -> v/, t/, kraji.json; tools/rojstni_izid.mjs -> izid.json.
To so izračuni ERA5, umerjeni na postajah, ne meritve; stran to pove. Za Rečico od novembra 2019 doda še meritev postaje IREICA1 (postaja.json, samo zunanja
polja, brez dni src == "era5"). Ta skript teče dnevno (seo-smart-routine.yml) zaradi postaja.json; numpy ne rabi. Vnos ostane v brskalniku.
"""
import datetime
import hashlib
import html as _html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "rojstnodnevno-vreme")
URL = "/rojstnodnevno-vreme/"
PUBLISHED, MODIFIED = "2026-11-18", "2026-12-26"
PRIMER = ("1991-06-25", "ljubljana")
MESR = "januarja februarja marca aprila maja junija julija avgusta septembra oktobra novembra decembra".split()
esc = _html.escape


def postaja():
    H = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8")); H = H.get("days", H)
    days = {datetime.date.fromisoformat(k): v for k, v in H.items() if v.get("src") != "era5"}
    a, b = min(days), max(days)
    t, n, p = [], [], []
    d = a
    while d <= b:
        v = days.get(d) or {}
        ok = all(v.get(k) is not None for k in ("tempHigh", "tempLow", "precipTotal"))
        for L, k in ((t, "tempHigh"), (n, "tempLow"), (p, "precipTotal")):
            L.append(round(v[k], 1) if ok else None)
        d += datetime.timedelta(1)
    return {"start": a.isoformat(), "t": t, "n": n, "p": p}


def ver(f):
    return hashlib.md5(open(os.path.join(M, f), "rb").read()).hexdigest()[:8]


def dat(x):  # "7-12" -> 12. julija
    m, d = x.split("-")[-2:]
    return f"{int(d)}. {MESR[int(m) - 1]}"


def dl(x):
    y, m, d = x.split("-")
    return f"{int(d)}. {int(m)}. {y}"


def st(v, n=0):
    return f"{v:.{n}f}".replace(".", ",").replace("-", "−")


def main():
    json.dump(postaja(), open(os.path.join(M, "postaja.json"), "w", encoding="utf-8"), separators=(",", ":"))
    K = json.load(open(os.path.join(M, "kraji.json"), encoding="utf-8")); I = json.load(open(os.path.join(M, "izid.json"), encoding="utf-8"))
    N = json.load(open(os.path.join(ROOT, "tools", "rojstni_popravek.json"), encoding="utf-8"))["napaka"]
    do = dl(K["do"])
    title = "Vreme na dan, ko ste se rodili: 292 krajev od 1950"
    desc = "Vpišite datum in kraj rojstva: kakšno vreme je bilo takrat, kakšno na vse vaše rojstne dneve in kdaj je pri vas rojstni dan najbolj sončen."
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    lj = next(k for k in I["kraji"] if k["ime"] == "Ljubljana")
    faq = [
        ("Kako izvem, kakšno vreme je bilo na dan, ko sem se rodil?", f"Vpišite dan, mesec, leto in kraj rojstva. Stran pokaže temperaturo, padavine, sneg, sonce in veter za vsak dan od 1. januarja 1950 do {do} v 292 slovenskih krajih."),
        ("Kako natančni so podatki?", f"To je izračun ponovne analize ERA5, ne meritev v vašem kraju. Na {N['postaj']} slovenskih postajah, ki jih pri vsakokratni umeritvi nismo uporabili, se je najvišja dnevna temperatura od izmerjene v povprečju razlikovala za {st(N['maeMax'], 1)} °C, najnižja za {st(N['maeMin'], 1)} °C. Ali je bil dan moker ali suh, se je ujemalo v {st(N['moker'] * 100)} % dni. Poletna ploha v vaši ulici lahko manjka."),
        ("Kateri rojstni dan je v Ljubljani najbolj sončen?", f"Okoli {dat(lj['sonce'][0])}: takrat je bilo sončno v {st(lj['sonce'][1] * 100)} % let od 1950. Sneženje je najpogostejše okoli {dat(lj['sneg'][0])}, v {st(lj['sneg'][1] * 100)} % let."),
        ("Zakaj se podatki začnejo leta 1950?", "Toliko nazaj sega vir z urnimi vrednostmi za vso Slovenijo na mreži približno 9 kilometrov."),
        ("Ali se moj datum rojstva kam pošlje?", "Ne. Izračun poteka v vašem brskalniku, datuma ne shranimo in ga ne vidimo. Tudi ime na sliki ostane pri vas."),
    ]
    vrst = "".join(f'<tr><th>{esc(k["ime"])}</th><td>{dat(k["sonce"][0])}</td><td>{dat(k["dez"][0])}</td><td>{dat(k["sneg"][0])}</td><td class="st">{st(k["mraz"][1])} °C<br><small>{dl(k["mraz"][0])}</small></td><td class="st">{st(k["vroc"][1])} °C<br><small>{dl(k["vroc"][0])}</small></td></tr>' for k in I["kraji"])
    mes = "".join(f'<option value="{i + 1}">{m}</option>' for i, m in enumerate("januar februar marec april maj junij julij avgust september oktober november december".split()))
    pecat = hashlib.md5("".join(ver(os.path.join(a, f)) for a in "vt" for f in sorted(os.listdir(os.path.join(M, a)))).encode()).hexdigest()[:8]
    ic = lambda p, c="": f'<svg viewBox="0 0 24 24" aria-hidden="true"{c}>{p}</svg>'
    line = ' class="c"'
    vd = f'<iframe src="{seo.SITE}{URL}?vdelava=1" width="100%" height="900" style="border:0" loading="lazy" title="Vreme na dan, ko ste se rodili"></iframe>'
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Vreme na dan, ko ste se rodili", None)])}
  <h1 class="page-title">Vreme na dan, ko ste se rodili</h1>
  <p class="archive-intro">Vpišite datum in kraj. Okno pokaže, kakšno vreme je bilo takrat in na vse vaše rojstne dneve od leta 1950.</p>
<div class="ro" id="ro" data-datum="{PRIMER[0]}" data-kraj="{PRIMER[1]}" data-osnova="{URL}" data-pecat="?v={pecat}" data-postaja="{URL}postaja.json" data-glasba="{URL}glasba.mp3?v={ver("glasba.mp3")}">
  <section class="ro-oder" id="ro-oder" aria-label="Pogled skozi okno na izbrani dan">
    <canvas id="ro-gl" aria-hidden="true"></canvas><canvas id="ro-ov" role="img" aria-label="Medvedek na okenski polici gleda vreme izbranega dne, na steni visi koledar z datumom"></canvas>
    <div class="ro-zg"><div><div class="ro-dat" id="ro-dat">25. 6. 1991</div><div class="ro-stanje"><span id="ro-kj">Ljubljana</span>, <span id="ro-let">rojstvo Slovenije</span></div></div>
      <div class="ro-st"><b id="ro-tmp"></b><small id="ro-tmn"></small></div></div>
    <div class="ro-nal">Odgrinjam zavese</div>
    <div class="ro-sp"><div class="ro-potek"><b id="ro-ura">7.00</b><span id="ro-zdaj"></span></div>
      <input class="ro-cas" id="ro-cas" type="range" min="0" max="24" value="7" step="0.02" aria-label="Ura dneva">
      <div class="ro-gumbi"><button type="button" id="ro-play">{ic('<path d="M8 5l11 7-11 7z"/>')}<span>Ves dan</span></button>
        <button type="button" id="ro-vsi">{ic('<path d="M4 6h16M4 12h16M4 18h10"/>', line)}<span>Vsa leta</span></button>
        <button type="button" class="r" id="ro-zvok" aria-label="Glasba">{ic('<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>', line)}<span>Glasba</span></button>
        <button type="button" id="ro-cel" aria-label="Celozaslonski način">{ic('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', line)}</button></div></div>
  </section>
  <section class="ro-kart">
    <form class="ro-form" id="ro-form" novalidate>
      <h2>Kdaj in kje ste se rodili?</h2>
      <div class="ro-polja">
        <fieldset><legend>Datum rojstva</legend><div class="ro-datum"><input id="ro-d" type="number" inputmode="numeric" min="1" max="31" aria-label="Dan" placeholder="dan"><select id="ro-m" aria-label="Mesec">{mes}</select><input id="ro-l" type="number" inputmode="numeric" min="1950" max="2026" aria-label="Leto" placeholder="leto"></div></fieldset>
        <div><label for="ro-kraj">Kraj</label><input id="ro-kraj" list="ro-seznam" autocomplete="off" placeholder="npr. Celje"><datalist id="ro-seznam">{"".join(f'<option value="{esc(k[0])}">' for k in sorted(K["kraji"], key=lambda k: k[0]))}</datalist></div>
        <div><label for="ro-ime">Ime za sliko (neobvezno)</label><input type="text" id="ro-ime" maxlength="24" autocomplete="off" placeholder="npr. Marta"></div>
      </div>
      <button type="submit">Pokaži moj dan</button>
      <p id="ro-say" role="status"></p>
      <p class="muted-note">Datum in ime ostaneta v vašem brskalniku.</p>
    </form>
    <div class="ro-res" aria-live="polite">
      <p class="ro-r-kraj" id="ro-r-kdaj"></p><div class="ro-r-vel" id="ro-r-nas"></div>
      <dl class="ro-dej" id="ro-r-dej"></dl>
      <p id="ro-r-rang"></p><p class="ro-post" id="ro-post" hidden></p>
      <p style="font-weight:600;margin-top:1rem">Kateri del dneva ste prišli na svet?</p>
      <div class="ro-del" id="ro-deli" role="group" aria-label="Del dneva"><button type="button" data-h="3">Ponoči</button><button type="button" data-h="9">Dopoldne</button><button type="button" data-h="15">Popoldne</button><button type="button" data-h="20.5">Zvečer</button></div>
      <div class="ro-akc"><button type="button" id="ro-poslji">Deli</button><button type="button" id="ro-shrani">Shrani sliko</button></div>
    </div>
  </section>
  <section class="ro-pod">
  <h2>Vsi rojstni dnevi</h2>
  <p class="archive-intro" id="ro-vsi-t"></p>
  <div class="ro-kor"><button type="button" id="ro-nazaj" aria-label="Leto nazaj">‹</button><span id="ro-leto"></span><button type="button" id="ro-naprej" aria-label="Leto naprej">›</button></div>
  <div class="ro-sl"><svg id="ro-graf" viewBox="0 0 960 300" role="img" aria-label="Najnižja in najvišja temperatura na vsak rojstni dan"></svg></div>
  <div class="ro-kljuc"><span><i style="background:#f0a800"></i>sončno</span><span><i style="background:#e6c983"></i>delno sončno</span><span><i style="background:#94a0b0"></i>oblačno</span><span><i style="background:#2f74c8"></i>dež</span><span><i style="background:#8fd3f4"></i>sneg</span></div>
  <p class="muted-note">Stolpec sega od najnižje do najvišje temperature dneva. <span id="ro-vsi-s"></span></p>
  <h2>Kdaj je rojstni dan najlepši?</h2>
  <div class="ro-kaj" id="ro-kaj" role="group" aria-label="Kaj pokaže koledar"><button type="button" data-kaj="sonce" aria-pressed="true">Sonce</button><button type="button" data-kaj="dez" aria-pressed="false">Dež ali sneg</button><button type="button" data-kaj="sneg" aria-pressed="false">Samo sneženje</button></div>
  <p class="archive-intro" id="ro-kol-t"></p>
  <div class="ro-sl"><svg id="ro-kol" viewBox="0 0 960 324" role="img" aria-label="Koledar: delež let z izbranim vremenom za vsak datum"></svg></div>
  <p class="muted-note">Močnejša ko je barva, pogosteje je bilo na ta datum tako vreme. Dan je sončen, če je sonce sijalo vsaj 55 % časa, ko je nad obzorjem. Delež je zglajen čez teden dni.</p>
  </section>
</div>
<p class="ro-podpis"><a href="{seo.SITE}{URL}" target="_blank" rel="noopener">Vreme na dan, ko ste se rodili, Meteorec</a></p>

  <h2>Rojstni dnevi po krajih</h2>
  <div class="ro-tab"><table class="stats"><thead><tr><th>Kraj</th><th>Največkrat sončen</th><th>Največkrat moker</th><th>Največkrat sneži</th><th class="st">Najhladnejše jutro</th><th class="st">Najbolj vroč dan</th></tr></thead><tbody>{vrst}</tbody></table></div>
  <p class="muted-note">Izračun od leta 1950 do {do}. Uradni rekordi meteoroloških postaj so lahko drugačni.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <h2>Od kod so podatki</h2>
  <p class="archive-intro">Vreme je izračun ponovne analize ERA5 in ERA5-Land: računalniški model atmosfere, ki upošteva takratne meritve postaj, balonov in satelitov. Temperaturo smo preračunali na višino kraja in jo po mesecih umerili z meritvami {N["postaj"]} slovenskih postaj. Padavine, sonce in veter veljajo za okolico, široko približno 25 kilometrov. Snežna odeja v oknu je približek.</p>
  <p class="archive-intro">Za Rečico ob Savinji od novembra 2019 dodamo tudi meritev postaje Meteorec.</p>
  <h2>Za medije</h2>
  <p class="archive-intro">Izračun in slike lahko objavite z navedbo »Meteorec« in povezavo na to stran. Okno z obrazcem vdelate s to kodo:</p>
  <code class="ro-koda" tabindex="0">{esc(vd)}</code>
  <p class="muted-note">Vreme: <a href="https://open-meteo.com/" rel="noopener">Open-Meteo</a> (CC BY 4.0), ERA5 in ERA5-Land, Copernicus Climate Change Service. Umeritev: GHCN-Daily (NOAA) in ECA&amp;D. Glasba: Johannes Brahms, Uspavanka, priredba za glasbeno skrinjico <a href="https://opengameart.org/content/classical-music-box-collection" rel="noopener">Gregor Quendel</a> (<a href="https://creativecommons.org/licenses/by/4.0/" rel="noopener">CC BY 4.0</a>), skrajšana in tišja.</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/prvo-sonce/" class="mtn-avk-link">Prvo sonce leta →</a>
      <a href="/bozicni-casovni-stroj/" class="mtn-avk-link">Božični časovni stroj →</a>
      <a href="/vreme-za-prireditev/" class="mtn-avk-link">Vreme za prireditev →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script type="application/json" id="ro-kraji">{json.dumps(K["kraji"], ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>
<script src="{URL}prizor.js?v={ver("prizor.js")}" defer></script>
<script src="{URL}rojstni.js?v={ver("rojstni.js")}" defer></script>'''
    img = f"{seo.SITE}/og/rojstnodnevno-vreme.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Vreme na dan, ko ste se rodili", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}rojstni.css?v={ver("rojstni.css")}">'])
    seo.write_page("rojstnodnevno-vreme/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL}: {len(K['kraji'])} krajev, do {K['do']}")


if __name__ == "__main__":
    main()
