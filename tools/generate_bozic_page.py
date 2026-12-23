#!/usr/bin/env python3
"""
tools/generate_bozic_page.py — /bozicni-casovni-stroj/ (karta snega na božič po letih od 1961, vir ARSO).

Ročno, enkrat na leto po tools/build_bozic_karte.py (ta prenese karte ARSO in zapiše karte.json); brez omrežja.
Interaktivni del je v bozicni-casovni-stroj/stroj.js in stroj.css (ročno pisana, generator ju samo poveže),
tu nastanejo besedilo, tabeli in pogosta vprašanja. Vse številke so izračunane iz karte.json.

Dve pasti, ki ju stran pove:
 - Karte do 2013 so gladke med postajami, od 2014 upoštevajo relief. Površin pred in po 2014 se NE primerja.
 - Gladke karte v dolinah kažejo preveč snega (Bovec, Rečica). Ob kraju je zato ARSO-va verjetnost 1981–2010 in opozorilo.
Test: tools/test_bozic.mjs.
"""
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "/bozicni-casovni-stroj/"
DIR = os.path.join(ROOT, "bozicni-casovni-stroj")
NEW_METHOD = 2014
OVER = 10
PUBLISHED = "2026-12-22"
MODIFIED = "2026-12-22"        # ob novi karti ali spremembi besedila popravi ročno
KRAJI = ["Ljubljana", "Maribor", "Celje", "Kranj", "Velenje", "Murska Sobota", "Novo mesto", "Kočevje", "Koper", "Kranjska Gora", "Rečica ob Savinji", "Solčava"]
esc = html.escape


def decode(s, base):
    """Isto kot v build_bozic_karte.py in stroj.js (tu brez numpy)."""
    out = []
    for ch in s:
        k = ord(ch) - 35
        out += [k % base] * (k // base + 1)
    return out


def ver(name):
    with open(os.path.join(DIR, name), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def prob_txt(p):
    return "manj kot 10 %" if p == 0 else "več kot 90 %" if p == 9 else f"{p * 10}–{p * 10 + 10} %"


def pct(v):
    return "manj kot 1 %" if 0 < v < 1 else f"{round(v)} %"


def main():
    d = json.load(open(os.path.join(DIR, "karte.json"), encoding="utf-8"))
    od, do = d["od"], d["do"]
    maps = [decode(s, 6) for s in d["karte"]]
    prob = decode(d["verjetnost"], 10)
    share = {od + i: 100 * sum(v > 0 for v in g) / len(g) for i, g in enumerate(maps)}
    old = [y for y in share if y < NEW_METHOD]
    top = sorted(old, key=lambda y: -share[y])[:5]
    low = sorted(old, key=lambda y: share[y])[:5]
    a, b = range(1961, 1987), range(1988, 2014)        # po 26 božičev, ista metoda
    ma, mb = (sum(share[y] for y in r) / len(r) for r in (a, b))
    idx = dict(map(tuple, d["kraji"]))

    rows, flagged = [], 0
    for n in KRAJI:
        i = idx[n]
        s = [g[i] > 0 for g in maps]
        ref = 100 * sum(s[1981 - od:2011 - od]) / 30
        over = ref > prob[i] * 10 + 10 + OVER
        flagged += over
        last = max((od + k for k, w in enumerate(s) if w), default=None)
        rows.append(f"<tr><th>{esc(n)}</th><td>{prob_txt(prob[i])}</td><td>{sum(s)} od {len(s)}{' *' if over else ''}</td><td>{last or 'nikoli'}</td></tr>")
    li = lambda ys: "".join(f'<tr><th><a href="{URL}?leto={y}">{y}</a></th><td>{pct(share[y])}</td></tr>' for y in ys)  # noqa: E731

    title = f"Bel božič po letih od {od}: karta snega v Sloveniji"
    desc = f"Kje v Sloveniji je bil na božič sneg? Karte za {len(maps)} božičev od {od} do {do}, pregled za vaš kraj, verjetnost belega božiča in kratek kviz."
    faq = [
        ("Kaj tukaj šteje za bel božič?", "Vsaj 2 cm snežne odeje 25. decembra ob 7. uri. Karte ARSO kopna tla in odejo do 2 cm barvajo enako, zato tanjšega snega iz njih ni mogoče razbrati. Verjetnost ob kraju je ločen podatek ARSO in velja za vsaj 1 cm."),
        ("Kateri božič je bil v Sloveniji najbolj bel?", f"Po kartah do leta 2013 je bilo snega največ na božič {top[0]}: vsaj 2 cm ga je imelo {pct(share[top[0]])} površine Slovenije. Sledita leti {top[1]} in {top[2]}."),
        ("Je belih božičev vse manj?", f"Karte kažejo manj snega: v letih 1961–1986 je imelo na božič vsaj 2 cm snega povprečno {pct(ma)} površine, v letih 1988–2013 pa {pct(mb)}. Primerjava zajema samo karte, narisane na enak način. Od leta 2014 ARSO upošteva relief, zato novejših deležev s starejšimi ne primerjamo."),
        ("Zakaj se podatek za moj kraj ne ujema z mojim spominom?", "Karte do leta 2013 so gladko narisane med merilnimi postajami. Ozke doline na njih pogosto dobijo sneg z okoliških hribov. Kjer je razlika velika, stran to napiše in pokaže verjetnost ARSO, ki relief upošteva. Lega kraja na karti je natančna na približno 1 km."),
        (f"Zakaj ni karte za leto {do + 1}?", f"ARSO do 22. decembra 2026 karte za božič {do + 1} še ni objavil. Dodali jo bomo, ko bo na voljo."),
    ]
    leg = "".join(f'<span><i style="--k:var(--c{i})"></i>{t}</span>' for i, t in enumerate(["0–2 cm", "2–5", "5–10", "10–20", "20–50", "več kot 50 cm"]))
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Zima", "/zima/"), ("Božični časovni stroj", None)])}
  <h1 class="page-title">Božični časovni stroj</h1>
  <p class="archive-intro">Kje v Sloveniji je na božično jutro ležal sneg? Izberite leto od {od} do {do}, poiščite svoj kraj in preverite, koliko belih božičev je imel.</p>
<div class="cs" id="cs" data-src="{URL}karte.json?v={ver("karte.json")}">
  <section class="cs-stage" aria-label="Karta snega na božič">
    <div class="cs-head"><div class="cs-year" id="cs-year">1969</div><div class="cs-pct" id="cs-pct" aria-live="off">Nalagam karte …</div></div>
    <div class="cs-map"><canvas id="cs-map" role="img" aria-label="Karta višine snežne odeje v Sloveniji za izbrano leto; dotik izbere kraj"></canvas></div>
    <div class="cs-leg">{leg}</div>
    <div class="cs-time"><canvas class="cs-bars" id="cs-bars" tabindex="0" role="slider" aria-label="Leto" aria-valuemin="{od}" aria-valuemax="{do}" aria-valuenow="1969"></canvas></div>
    <p class="cs-note">Stolpec je delež Slovenije z vsaj 2 cm snega. Desno od črtkane črte (od {NEW_METHOD}) so karte narisane podrobneje, zato deleži niso primerljivi s starejšimi.</p>
    <div class="cs-ctl"><button type="button" class="cs-play" id="cs-play">▶ Predvajaj</button><button type="button" id="cs-prev" aria-label="Prejšnje leto">◀</button><button type="button" id="cs-nxt" aria-label="Naslednje leto">▶</button><span class="cs-sp"></span><button type="button" id="cs-share">Deli</button><button type="button" id="cs-img">Shrani sliko</button></div>
  </section>
  <section class="cs-card">
    <h2>Beli božiči: <span id="cs-name">vaš kraj</span></h2>
    <p>Izberite kraj s seznama ali ga tapnite na karti. Z letnico rojstva preštejete samo svoje božiče.</p>
    <div class="cs-form"><label>Kraj<input id="cs-place" list="cs-list" autocomplete="off" placeholder="npr. Celje"></label><datalist id="cs-list"></datalist>
      <label>Leto rojstva<select id="cs-born"><option value="">vsi božiči od {od}</option></select></label></div>
    <p id="cs-say" role="status"></p>
    <div class="cs-res" id="cs-res" aria-live="polite"></div>
    <p class="cs-warn" id="cs-warn" hidden></p>
    <div class="cs-dec" id="cs-dec"></div>
  </section>
  <section class="cs-card">
    <h2>Kviz: bel ali zelen?</h2>
    <p>Osem naključnih božičev. Po odgovoru se zgoraj odpre karta tistega leta.</p>
    <div class="cs-dots" id="cs-dots" aria-hidden="true"></div>
    <p class="cs-q" id="cs-q"></p>
    <div class="cs-ans" id="cs-ans" hidden><button type="button" data-a="1">Bel</button><button type="button" data-a="0">Zelen</button></div>
    <p id="cs-fb" role="status"></p>
    <button type="button" class="cs-go" id="cs-next" hidden>Naslednje vprašanje</button>
  </section>
  <noscript><p>Interaktivna karta potrebuje JavaScript. Glavne številke so v tabelah spodaj, izvirne karte pa na <a href="{esc(d["vir_url"])}">strani ARSO</a>.</p></noscript>
</div>
  <h2>Kako pogost je bel božič</h2>
  <p class="archive-intro">Po oceni ARSO za obdobje 1981–2010 je na božično jutro v Ljubljani, Celju in Mariboru vsaj 1 cm snega v 30–40 % let, v Kranjski Gori v 80–90 % let, na Obali pa v manj kot 10 % let. Tretji stolpec šteje karte od {od} do {do}.</p>
  <table class="stats"><tr><th>Kraj</th><th>Po ARSO (≥ 1 cm)</th><th>Na kartah (≥ 2 cm)</th><th>Nazadnje</th></tr>{"".join(rows)}</table>
  <p class="muted-note">* Karte do leta 2013 tukaj kažejo preveč snega, ker doline ne ločijo od hribov. Zanesljivejša je verjetnost v drugem stolpcu.</p>
  <h2>Najbolj beli in najbolj zeleni božiči</h2>
  <p class="archive-intro">Delež površine Slovenije z vsaj 2 cm snega. Razvrščena so leta {od}–2013, ko so karte narisane na enak način.</p>
  <table class="stats"><tr><th>Najbolj bel</th><th>Delež</th></tr>{li(top)}</table>
  <table class="stats"><tr><th>Najbolj zelen</th><th>Delež</th></tr>{li(low)}</table>
  <p class="archive-intro">Od leta 2014 sta bila skoraj povsem brez snega božiča 2015 in 2016: vsaj 2 cm ga je imelo {pct(max(share[2015], share[2016]))} površine.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f"    <details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>" for q, t in faq)}
  </div>
  <p class="muted-note">Vir: Agencija Republike Slovenije za okolje, <a href="{esc(d["vir_url"])}" rel="noopener">časovni trak višine snega na božično jutro</a> in karta verjetnosti snežne odeje 1981–2010. Višinske razrede smo prebrali iz barv na kartah (mreža 1 km); barve in izris so naši. To ni uradni izdelek ARSO. Lega krajev: GeoNames (CC BY 4.0).</p>
  <div class="card" style="margin-bottom:1rem"><div class="clabel">Povezave</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="/bozicek/" class="mtn-avk-link">Božiček nad Slovenijo →</a>
      <a href="/bela-recica/" class="mtn-avk-link">Bo letos bel božič? →</a>
      <a href="/zima/snezna-karta/" class="mtn-avk-link">Snežna karta →</a>
      <a href="/snegofili/" class="mtn-avk-link">Snegofili →</a>
      <a href="/adventni-koledar/" class="mtn-avk-link">Adventni koledar →</a>
    </div></div>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>
<script src="{URL}stroj.js?v={ver("stroj.js")}" defer></script>'''
    img = f"{seo.SITE}/og/bozicni-casovni-stroj.jpg"
    head = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=PUBLISHED, date_modified=MODIFIED, image=img),
        seo.crumbs_schema([("Meteorec", "/"), ("Zima", "/zima/"), ("Božični časovni stroj", None)]),
        seo.faq_schema(faq), f'<link rel="stylesheet" href="{URL}stroj.css?v={ver("stroj.css")}">'])
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    seo.write_page("bozicni-casovni-stroj/index.html", seo.page_shell(title, desc, URL, head, body, og_image=img), force=True)
    print(f"✓ {URL} {od}–{do}; 1961–1986 {ma:.1f} %, 1988–2013 {mb:.1f} %; najbolj bel {[(y, round(share[y], 1)) for y in top]}, zelen {[(y, round(share[y], 1)) for y in low]}; 2015/16 {share[2015]:.2f}/{share[2016]:.2f}")


if __name__ == "__main__":
    main()
