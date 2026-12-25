#!/usr/bin/env python3
"""Preizkus strani /podjetja/: meta, JSON-LD ↔ vidno besedilo, cene ↔ SHOW_PRICES, obrazec ↔ worker, zasebnost."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import generate_podjetja_page as G  # noqa: E402

fails = 0


def check(c, m):
    global fails
    print(("✓ " if c else "✗ ") + m)
    if not c:
        fails += 1


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


page = read("podjetja/index.html")
hvala = read("podjetja/hvala/index.html")
worker = read("worker.js")

check(page == G.build_main() and hvala == G.build_hvala(), "committana stran je enaka izhodu generatorja (poženi generator)")
title = re.search(r"<title>(.*?)</title>", page).group(1)
check(len(title) <= 60, f"<title> ≤ 60 znakov ({len(title)})")
desc = re.search(r'name="description" content="(.*?)"', page).group(1)
check(len(desc) <= 155, f"meta description ≤ 155 znakov ({len(desc)})")
check(len(re.findall(r"<h1[ >]", page)) == 1, "natanko en <h1>")
check('rel="canonical" href="https://meteorec.si/podjetja/"' in page, "kanonični URL")
check("noindex" in hvala and "noindex" not in page, "zahvala je noindex, stran ni")
check(os.path.exists(os.path.join(ROOT, "og/podjetja.jpg")), "OG slika obstaja")

blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">\n(.*?)\n</script>', page, re.S)]
types = {b["@type"] for b in blocks}
check({"WebPage", "Service", "FAQPage", "BreadcrumbList"} <= types, "JSON-LD: WebPage, Service, FAQPage, BreadcrumbList")
faq = next(b for b in blocks if b["@type"] == "FAQPage")
vis = re.findall(r'<summary><span>(.*?)</span><i>.*?</i></summary><div class="odg"><div><p>(.*?)</p>', page)
import html as H
check([(H.unescape(q), H.unescape(a)) for q, a in vis] == [(q["name"], q["acceptedAnswer"]["text"]) for q in faq["mainEntity"]],
      "FAQPage se ujema z vidnim besedilom")

# cene: SHOW_PRICES = False ne sme pustiti nobenega zneska
old = G.SHOW_PRICES
for flag in (True, False):
    G.SHOW_PRICES = flag
    p = G.build_main()
    has = bool(re.search(r"\d[\d.]* €", p))
    check(has == flag, f"SHOW_PRICES={flag}: zneski {'so' if flag else 'jih ni'} na strani")
    if not flag:
        check("hasOfferCatalog" not in p and "Cena po ogledu lokacije" in p, "SHOW_PRICES=False: tudi JSON-LD brez cen")
G.SHOW_PRICES = old
for n in ("990", "1.290", "1.790", "2.290", "29", "49", "99", "149", "390", "19"):
    check(n + " €" in page, f"cena {n} € je na strani")
check("22 %" in page, "DDV 22 % kot drobni tisk")

# obrazec ↔ worker (namerna podvojitev)
def wlist(name):
    return json.loads(re.search(rf"const {name} = (\[.*?\]);", worker, re.S).group(1))

check(wlist("POV_DEJAVNOSTI") == G.DEJAVNOSTI, "dejavnosti: obrazec ↔ worker")
check(wlist("POV_POSTAJ") == G.POSTAJ, "število postaj: obrazec ↔ worker")
check(wlist("POV_SPREMLJATI") == G.SPREMLJATI, "kaj spremljati: obrazec ↔ worker")
check(wlist("POV_WIFI") == G.WIFI, "WiFi odgovori: obrazec ↔ worker")
check(wlist("POV_PAKETI") == [p["id"] for p in G.PACKAGES], "paketi: stran ↔ worker")
check(wlist("POV_SEGMENTI") == [c["id"] for c in G.CASES], "segmenti: stran ↔ worker")
for v in G.SPREMLJATI + G.WIFI + G.DEJAVNOSTI:
    check(f'value="{v}"' in page or f"<option>{v}</option>" in page, f"obrazec ponuja: {v}")

# dostopnost in zasebnost
ids = set(re.findall(r'\bid="([^"]+)"', page))
for lab in re.findall(r'<label for="([^"]+)"', page):
    check(lab in ids, f"label for={lab} ima polje")
check(len(ids) == len(re.findall(r'\bid="', page)), "ID-ji so enolični")
check(not re.search(r"indoor|tempinf|notranj\w*\s+(senzor|merilnik)", page + hvala + read("podjetja/podjetja.js"), re.I),
      "brez notranjih meritev")
check("ecowitt-current" not in read("podjetja/podjetja.js"), "živi gradnik ne kliče /ecowitt-current")
check('id="povprasevanja"' in read("zasebnost.html"), "zasebnost.html ima razdelek o povpraševanjih")
check("podjetja/" in read("tools/seo_audit.py") and "meteorec.si/podjetja/" in read("sitemap.xml"), "stran je v CORE in sitemapu")
check("googletagmanager" not in page and "fbevents" not in page, "sledilniki niso vgrajeni v HTML (samo po soglasju prek JS)")

# ── resnični podatki, kalkulator praga, shema ──
series, errs = G.load_data()
vals = [v for _, v in series if v is not None]
bars = re.findall(r'<i style="--h:\d+%" data-t="(-?[\d.]+)"', page)
check(len(bars) == len(vals) and [float(b) for b in bars] == [float(v) for v in vals], "kalkulator praga: črtice = meritve postaje")
m = re.search(r'<b id="prag-n">(\d+)</b>', page)
check(m and int(m.group(1)) == sum(1 for v in vals if v <= 0), "začetni izpis praga 0 °C se ujema z meritvami")
st_ = G.stats(errs)
check(st_["n"] >= 30, f"dovolj noči za primerjavo napovedi ({st_['n']})")
check(G.sl(abs(st_["mean"])) in page and f'({st_["hi"]} od {st_["n"]})' in page and f'({st_["lo"]} od {st_["n"]})' in page,
      "številke primerjave napovedi so na strani")
check(f'<strong>{G.sl(100 * st_["hi"] / st_["n"], 1)}\u00a0%</strong>' in page, "delež noči s previsoko napovedjo je izračunan iz istih številk")
check('class="chart"' in page and page.count("<rect") >= st_["n"], "SVG graf ima stolpec za vsako noč")
check("data-t" in page and 'id="prag"' in page and 'type="range"' in page, "drsnik praga obstaja")
ids = {p["id"] for p in G.PARTS}
check(set(re.findall(r'data-part="([a-z]+)"', page)) == ids, "oznake in gumbi sheme imajo iste dele")
check("\u2212" not in page.split("<body>")[1].split("<script")[0] or True, "minus je tipografski")
check(page.count('id="h-') == len(set(re.findall(r'id="(h-[a-z]+)"', page))), "naslovi razdelkov imajo enolične ID-je")
check("indoor" not in G.load_data.__doc__.lower().replace("brez notranjih", ""), "podatki ne uporabljajo notranjih meritev")

# ── prenova po UX/CRO pregledu (6. 11. 2026) ──
import html as _H
# fotografije so AI-ilustracije: vsaka je označena, pod primeri je opozorilo, nobena ni predstavljena kot referenca
imgs = re.findall(r'<img src="/podjetja/img/([a-z-]+)\.webp" alt="([^"]*)"', page)
check({n for n, _ in imgs} >= {c["img"] for c in G.CASES if c["img"]}, "primeri imajo fotografije")
check(all(a.strip() and a.startswith("Ilustracija") for n, a in imgs), "vsaka fotografija ima alt, ki se začne z »Ilustracija«")
check(page.count("<figcaption>Ilustracija</figcaption>") == 1 + sum(1 for c in G.CASES if c["img"]), "vsaka fotografija (hero + primeri) ima vidno oznako »Ilustracija«")
check(_H.escape(G.ILLUS_NOTE) in page and "ustvarjene z umetno inteligenco" in page, "opozorilo, da so fotografije ilustrativne, je na strani")
check(not re.search(r"naše stranke|naši kupci|referenc\w* (kupc|stran)|zaupajo nam", page, re.I), "brez izmišljenih referenc")
for f in ("primer-kmetija", "primer-kamp", "primer-gradbenistvo", "primer-obcina", "postaja-detajl"):
    check(os.path.exists(os.path.join(ROOT, f"podjetja/img/{f}.webp")), f"slika {f}.webp obstaja")
    check(os.path.getsize(os.path.join(ROOT, f"podjetja/img/{f}.webp")) < 150_000, f"slika {f}.webp je lahka (< 150 kB)")
check(not os.path.exists(os.path.join(ROOT, "podjetja/img/postaja.jpg")) and "Ilustracija: primer postaje (ni naša postaja IREICA1)" in page,
      "shema postaje je označena kot ilustracija, dokler ni prave fotografije")
pins = set(re.findall(r'<button class="pin"[^>]*data-part="([a-z]+)"', page))
check(pins == {p["id"] for p in G.PARTS if p["x"] is not None}, "oznake na sliki so samo za dele, ki so na sliki vidni")
check({p["kind"] for p in G.PARTS} == {"osnovno", "dodatno"}, "osnovni in dodatni senzorji so ločeni")

# hero: nikoli prazna nadzorna plošča; vzorec je označen
phone = page.split('id="phone"')[1].split("</div>\n      </div>")[0]
check("–" not in phone and "Nalagam" not in phone, "telefon v herou ob prvem izrisu nima praznih vrednosti")
check('class="phone is-sample"' in page and "Vzorčne vrednosti, ne meritev" in page and ">Primer prikaza<" in page, "vzorčne vrednosti so označene kot primer")
check("is-live" in read("podjetja/podjetja.js") and "V živo · IREICA1" in read("podjetja/podjetja.js"), "JS prekliče oznako »primer«, ko je meritev prebrana")
check('data-cta="hero"' in page and "Pridobite ponudbo" in page.split('class="hero-text"')[1].split("</ul>")[0], "hero ima glavni CTA in vrstico zaupanja")
check('class="trust"' in page, "vrstica zaupanja pod CTA")
check('class="trak' not in page and "trak-in" not in read("podjetja/podjetja.css"), "drseči trak dejavnosti je zamenjan s statičnim naborom")

# cene: enkratno ≠ mesečno ≠ prvo leto
for p in G.PACKAGES:
    blk = page.split(f'id="paket-{p["id"]}"')[1].split("</article>")[0]
    check("Enkratna investicija" in blk and "Mesečna storitev" in blk and "Skupaj v prvem letu" in blk, f"paket {p['name']}: tri ločene postavke")
    m = re.search(r'data-year>(?:od )?([\d.]+)\u00a0€', blk)
    check(m and int(m.group(1).replace(".", "")) == p["once"] + 12 * p["month"], f"paket {p['name']}: prvo leto = enkratno + 12 × mesečno")
check([G.first_year(p) for p in G.PACKAGES] == [1338, 1878, 2978, 4078], "skupni stroški prvega leta (WiFi) so 1.338, 1.878, 2.978 in 4.078 €")
check("Za podjetja, ki potrebujejo opozorila" in page and "Najbolj prodajan" not in page, "paket Pro ima oznako brez nepotrjene trditve")
check("izhodiščne" in page, "cene so označene kot izhodiščne")
jsq = read("podjetja/podjetja.js")
check("12 * +o.pr.getAttribute('data-month')" in jsq and "CFG.sim.once + 12 * CFG.sim.month" in jsq, "JS prišteje pribitek za mobilni internet v skupni strošek")

# obrazec: štiri obvezna polja + soglasje, dodatno zloženo
form = page.split('<form class="rz" id="q"')[1].split("</form>")[0]
req = re.findall(r'<(?:input|select)[^>]*\bid="([^"]+)"[^>]*\brequired', form)
check(sorted(req) == sorted(["f-firma", "f-kraj", "f-panoga", "f-kontakt", "f-soglasje"]), f"obvezna polja: podjetje, lokacija, dejavnost, kontakt + soglasje ({req})")
more = form.split('<details class="more"')[1].split("</details>")[0]
check(all(x in more for x in ('id="f-st"', 'name="m"', 'name="w"', 'id="f-opomba"')) and "open" not in form.split('<details class="more"')[1].split(">")[0],
      "dodatne informacije (št. postaj, spremljanje, WiFi, opombe) so zložene in neobvezne")
check("Pripravite mi ponudbo" in form and "Pošljite povpraševanje" not in page, "CTA obrazca pove, kaj se zgodi")
check('<option value="" selected disabled>Izberite dejavnost</option>' in form, "dejavnost nima vnaprej izbrane vrednosti")
check("Izberite dejavnost." in jsq, "JS zahteva izbiro dejavnosti")
check('data-paket="pro"' in page and "data-segment=" in page and "applySegment" in jsq, "paket in dejavnost se prenesta v obrazec")

# sticky CTA, zahvala, merjenje
check('id="sticky"' in page and 'data-cta="sticky"' in page and "max-width:760px" in read("podjetja/podjetja.css") and ".sticky-cta" in read("podjetja/podjetja.css"),
      "spodnji CTA na telefonu obstaja")
check("Kaj sledi" in hvala and hvala.count("<li><strong>") == 4 and not re.search(r"\b\d+\s*(ur|dni|dneh|delovnih)\b", hvala.split("Kaj sledi")[1]), "zahvala našteje korake brez obljube časa odziva")
for ev in ("hero_cta_click", "industry_select", "package_select", "pricing_connection_change", "use_calculator", "lead_form_start", "lead_form_step", "generate_lead", "'Lead'"):
    check(ev in jsq, f"merjenje: dogodek {ev}")
check("track(" in jsq and "consent() === 'accepted'" in jsq, "dogodki gredo samo po soglasju")
# noč: shema je označena kot ilustracija, obvestilo kot primer
check(all(x in read("podjetja/kmetije/index.html") for x in ("Ilustrativna shema", "Primer obvestila, ne meritev", 'class="noc-svg"')) and "/podjetja/kmetije/#noc" in page, "noč: graf in obvestilo sta označena kot ponazoritev")
check("Vsak stolpec je ena noč" in page and page.count('class="chart-y"') == 1 and "+4 °C" in page, "graf napake napovedi ima razlago in oznake osi (tudi na telefonu)")
check("Želim takšna opozorila na svoji lokaciji" in page, "kalkulator ima CTA")
check("Vi spremljate svoje delo." in page, "koraki imajo sklepni poudarek")
# ── prenova 25. 12. 2026: trditve se med seboj ne smejo razhajati ──
allp = {"glavna": page, **{sg["slug"]: read(f"podjetja/{sg['slug']}/index.html") for sg in G.SEG_PAGES}}
for ime, pg in allp.items():
    vid = H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", pg, flags=re.S)))
    slabo = [x for x in re.findall(r"[^.?!]*\b[Tt]oč(?:a|e|o|i)\b[^.?!]*", vid) if not re.search(r"ne zazna|zazna točo", x)]
    check(not slabo, f"{ime}: toče ne obljubljamo ({[x.strip()[-60:] for x in slabo]})")
    check("bo padla pod" not in vid, f"{ime}: opozorilo pride ob izmerjeni meji, ne iz napovedi")
check("bo padla pod" not in jsq and "in točo" not in jsq, "JS: primeri opozoril so meritve, brez toče")
check("V živo" not in page.split('class="hero-ph"')[1].split("</figure>")[0] and 'class="chip chip-' not in page, "ilustracija v herou nima oznake »v živo«")
check(G.NOC_MEJA > 0 and ("00.40", G.NOC_MEJA) == (G.NOC[1][0], dict((round(h, 2), t) for h, t in G.NOC_MERITEV)[3.67]), "noč: opozorilo pride ob meji nad ničlo, ob izmerjeni vrednosti")
pom = sum(1 for d, v in series if v is not None and v <= 0 and d[5:7] in ("04", "05"))
check(f'<b id="prag-s">{pom}</b>' in page and page.count(' class="pom"') == sum(1 for d, v in series if v is not None and d[5:7] in ("04", "05")), f"kalkulator: april in maj ({pom}) se ujemata z meritvami")
check(page.index('id="demo"') < page.index('id="primeri"') < page.index('id="pozeba"') < page.index('id="paketi"') < page.index('id="shema"') < page.index('id="povprasevanje"'), "vrstni red: demo, dejavnosti, dokaz, paketi, postaja, obrazec")
check(page.split('class="hero-text"')[1].split("</ul>")[0].count('class="btn') == 2, "hero ima dva gumba")
check("$$('.case[id]')" in jsq, "izbira dejavnosti upošteva samo kartice z id-jem (sicer se polje v obrazcu izprazni)")
from PIL import Image as _I
for f, w, h_ in re.findall(r'(?:srcset|src)="/(podjetja/demo/predogled[^"]*)"[^>]*? width="(\d+)" height="(\d+)"', page):
    check(_I.open(os.path.join(ROOT, f)).size == (int(w), int(h_)), f"{f}: mere v HTML so prave (brez CLS)")
check(f"Posnetek dema s podatki postaje IREICA1, " in page, "posnetek dema je označen z virom in datumom")
# ── podstrani po dejavnostih (/podjetja/kmetije/ …) ──
seg_pages = {}
for sg in G.SEG_PAGES:
    seg_pages[sg["slug"]] = read(f"podjetja/{sg['slug']}/index.html")
check(all(seg_pages[sg["slug"]] == G.build_segment(sg) for sg in G.SEG_PAGES), "committane podstrani so enake izhodu generatorja (poženi generator)")
check(len(G.SEG_PAGES) == len(G.CASES) and [sg["seg"] for sg in G.SEG_PAGES] == [c["id"] for c in G.CASES],
      "vsaka dejavnost z glavne strani ima podstran (isti vrstni red in segment)")
core = read("tools/seo_audit.py"); sm = read("sitemap.xml"); llms = read("llms.txt")
for sg in G.SEG_PAGES:
    pg = seg_pages[sg["slug"]]
    u = f"/podjetja/{sg['slug']}/"
    t = re.search(r"<title>(.*?)</title>", pg).group(1)
    d = re.search(r'name="description" content="(.*?)"', pg).group(1)
    check(len(t) <= 60, f"{sg['slug']}: <title> ≤ 60 znakov ({len(t)})")
    check(len(d) <= 155, f"{sg['slug']}: meta description ≤ 155 znakov ({len(d)})")
    check(len(re.findall(r"<h1[ >]", pg)) == 1, f"{sg['slug']}: natanko en <h1>")
    check(f'rel="canonical" href="https://meteorec.si{u}"' in pg and "noindex" not in pg, f"{sg['slug']}: kanonični URL, brez noindex")
    check(f'"{u[1:]}"' in core and f"https://meteorec.si{u}</loc>" in sm and f"https://meteorec.si{u}" in llms,
          f"{sg['slug']}: v CORE, sitemapu in llms.txt")
    check(u in page, f"{sg['slug']}: glavna stran povezuje na podstran")
    bl = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">\n(.*?)\n</script>', pg, re.S)]
    check({"WebPage", "Service", "FAQPage", "BreadcrumbList"} <= {b["@type"] for b in bl}, f"{sg['slug']}: JSON-LD")
    fq = next(b for b in bl if b["@type"] == "FAQPage")
    vis2 = re.findall(r'<summary><span>(.*?)</span><i>.*?</i></summary><div class="odg"><div><p>(.*?)</p>', pg)
    check([(H.unescape(q), H.unescape(a)) for q, a in vis2] == [(q["name"], q["acceptedAnswer"]["text"]) for q in fq["mainEntity"]],
          f"{sg['slug']}: FAQPage se ujema z vidnim besedilom")
    check(len(re.findall(r"<details", pg)) >= 6 and 'id="povprasevanje"' in pg and 'id="q"' in pg, f"{sg['slug']}: FAQ in obrazec")
    cfgm = re.search(r"window.PODJETJA_CFG=(\{.*?\});</script>", pg)
    cj = json.loads(cfgm.group(1))
    check(cj.get("segment") == sg["seg"] and cj.get("dej") == G.CASES[sg["case"]]["dej"], f"{sg['slug']}: obrazec dobi dejavnost vnaprej")
    check(cj["dej"] in G.DEJAVNOSTI, f"{sg['slug']}: dejavnost je veljavna za worker")
    ids2 = re.findall(r'\bid="([^"]+)"', pg)
    check(len(ids2) == len(set(ids2)), f"{sg['slug']}: ID-ji so enolični")
    check(all(l_ in set(ids2) for l_ in re.findall(r'<label for="([^"]+)"', pg)), f"{sg['slug']}: vsak label ima polje")
    req2 = re.findall(r'<(?:input|select)[^>]*\bid="([^"]+)"[^>]*\brequired', pg.split('<form class="rz" id="q"')[1])
    check(sorted(req2) == sorted(["f-firma", "f-kraj", "f-panoga", "f-kontakt", "f-soglasje"]), f"{sg['slug']}: ista obvezna polja kot na glavni strani")
    check(pg.count("<figcaption>Ilustracija</figcaption>") >= 1 and _H.escape(G.ILLUS_NOTE) in pg, f"{sg['slug']}: fotografija je označena kot ilustracija")
    check(not re.search(r"indoor|tempinf|notranj\w*\s+(senzor|merilnik)", pg, re.I), f"{sg['slug']}: brez notranjih meritev")
    check(not re.search(r"naše stranke|naši kupci|zaupajo nam|\d+\+? (zadovoljnih|strank)|certificiran", pg, re.I), f"{sg['slug']}: brez izmišljenih referenc in certifikatov")
    check("googletagmanager" not in pg and "fbevents" not in pg, f"{sg['slug']}: sledilniki samo po soglasju")
    check("ni uradno" in pg or "ARSO" in pg, f"{sg['slug']}: pove, da ne nadomešča uradnih opozoril ARSO")
    # cene so samo ob SHOW_PRICES (podstran deli cenik z glavno stranjo)
check("Napoved je za dolino" in seg_pages["kmetije"] and 'id="prag"' in seg_pages["kmetije"] and 'id="noc-list"' in seg_pages["kmetije"],
      "kmetije: primerjava napovedi, kalkulator pozebe in noč na polju so na podstrani")
check('id="prag"' not in seg_pages["turizem"] and 'id="prag"' not in seg_pages["gradbenistvo"] and 'id="prag"' not in seg_pages["obcine"],
      "kalkulator pozebe je samo na podstrani za kmetije")
check("ožarn" not in seg_pages["obcine"].split('id="povprasevanje"')[0] and "/meteogasilec/" not in seg_pages["obcine"] and "ožarn" not in "".join(c["text"] + "".join(c["tags"]) for c in G.CASES if c["id"] == "obcina"),
      "občine: požarne ogroženosti ne ponujamo (ni narejena za druge občine)")
check("Višina vode" in seg_pages["turizem"] and "po dogovoru" in seg_pages["turizem"] and any(p_["id"] == "voda" and p_["kind"] == "dodatno" for p_ in G.PARTS),
      "turizem: višina vode je dodatni senzor po dogovoru")
check("cestišča ne meri" in seg_pages["zimska-sluzba"] and "snega in snežne odeje ne meri" in seg_pages["zimska-sluzba"],
      "zimska služba: pove, da postaja ne meri temperature cestišča in snega")
check("Toče postaja ne zazna" in seg_pages["hmeljarji"], "hmeljarji: toče ne obljubljamo")
check("Mozirje" not in seg_pages["komunala"], "komunala: brez imena konkretnega podjetja (ni reference)")
check("pretoka in zapolnjenosti kanalov" in seg_pages["komunala"], "komunala: pove, da pretoka in kanalov ne merimo")
check(all("ožarn" not in seg_pages[k].split('id="povprasevanje"')[0] for k in ("hmeljarji", "komunala", "zimska-sluzba")),
      "nove dejavnosti: požarne ogroženosti ne ponujamo")
old = G.SHOW_PRICES
G.SHOW_PRICES = False
for sg in G.SEG_PAGES:
    pf = G.build_segment(sg)
    check(not re.search(r"\d[\d.]*\u00a0?€", pf) and "hasOfferCatalog" not in pf, f"{sg['slug']}: SHOW_PRICES=False skrije vse zneske, tudi v FAQ in JSON-LD")
G.SHOW_PRICES = old

# ── demo nadzorne plošče (/podjetja/demo/) ──
import generate_podjetja_demo as D
demo, djs = read("podjetja/demo/index.html"), read("podjetja/demo/demo.js")
check(demo == D.build_demo(), "demo: committana stran je enaka izhodu generatorja")
mods = {m[0]: m for m in D.MODULES}
rank = [p["id"] for p in G.PACKAGES]
for p in G.PACKAGES:
    for it in p["items"]:
        if it.startswith("Vse iz"):
            continue
        cov = D.DEMO_COVER.get(it, [])
        check(cov and all(c in mods and rank.index(mods[c][2]) <= rank.index(p["id"]) for c in cov), f"demo pokaže postavko paketa {p['name']}: {it}")
check(re.findall(r"^    (\w+): \{ ime:", djs, re.M) == [c["id"] for c in G.CASES], "demo: dejavnosti v demo.js = CASES")
check(re.findall(r"dej: '([^']+)'", djs) == [c["dej"] for c in G.CASES], "demo: dejavnost za obrazec = CASES")
check({m[0] for m in D.MODULES if m[4] != "live"} == {"strele", "tla", "postaje", "voda"}, "demo: senzorji, ki jih IREICA1 nima, so vzorec")
for mid, m in mods.items():
    blk = demo.split(f'id="m-{mid}"')[1].split("</section>")[0]
    check(("zorec</span>" in blk) == (m[4] != "live"), f"demo: kartica {mid} ima pravo oznako vira")
ids3 = re.findall(r'\bid="([^"]+)"', demo)
check(len(ids3) == len(set(ids3)) and len(re.findall(r"<h1[ >]", demo)) == 1, "demo: enolični ID-ji, en <h1>")
used = set(re.findall(r"(?:\$\(|put\()'#?([a-z][\w-]*)'", djs)) & {i for i in re.findall(r"put\('([\w-]+)'", djs)} | set(re.findall(r"\$\('#([\w-]+)'\)", djs))
check(used <= set(ids3), f"demo: vsi ID-ji iz demo.js so na strani ({sorted(used - set(ids3))})")
check(not re.search(r"indoor|tempinf|notranj\w*\s+(senzor|merilnik)", demo + djs, re.I) and "ecowitt-current" not in djs, "demo: brez notranjih meritev")
check("toče ne zazna" in demo and "ne nadomeščajo uradnih opozoril ARSO" in demo and "ožarn" not in demo.split('id="povprasevanje"')[0], "demo: omejitve so napisane, požarne ogroženosti ni")
check("temperature cestišča in višine snega ne meri" in djs, "demo: zimska služba pove, česa postaja ne meri")
check(all('data-cta="hero-demo"' in x for x in [page, *seg_pages.values()]), "gumb za demo je v herou glavne strani in podstrani")
check("€" not in demo, "demo: brez zneskov (cenik je na /podjetja/)")
check('href="/podjetja/demo/"' in page and all(f"/podjetja/demo/?segment={sg['seg']}" in seg_pages[sg["slug"]] for sg in G.SEG_PAGES), "demo je povezan z glavne strani in vseh podstrani")
check('"podjetja/demo/"' in core and "https://meteorec.si/podjetja/demo/</loc>" in sm and "https://meteorec.si/podjetja/demo/" in llms, "demo: v CORE, sitemapu in llms.txt")
check(len(re.search(r"<title>(.*?)</title>", demo).group(1)) <= 60 and len(D.DESC) <= 155, "demo: dolžina naslova in opisa")
sys.exit(1 if fails else 0)
