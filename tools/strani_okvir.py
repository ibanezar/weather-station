#!/usr/bin/env python3
"""Preostale podstrani (arhiv /vreme/, dogodki, slovar, »vreme za …« in posamezne strani) v podobi naslovnice.

Generatorji teh strani ostanejo pri svoji predlogi (glava .site-head, <h1>, razdelki z <h2>); page_shell() na koncu pokliče
prevleci(), ki stran prestavi v skupni okvir (tools/okvir.py). Katere strani in v kateri razdelek menija, pove STRANI: stran,
ki je v tem seznamu ni, ostane, kakršna je (praznične strani in igre). Pretvorba je ponovljiva: že prestavljena stran samo
osveži barve. Barve za temno podlago dobijo svetlo različico iz blog_okvir.barve(), zato jih v predloge ne vpisuj dvakrat.

    python3 tools/strani_okvir.py --write [pot …]   # objavljene strani (vse ali samo naštete)
"""
import glob
import html as _html
import os
import re
import sys

import blog_okvir
import okvir

ROOT = okvir.ROOT
SLOGI = ("fonts/fonts.css", "blog/blog.css", "vreme/vreme.css", "okvir/okvir.css")
SLOG_STRANI = "okvir/strani.css"

# (vzorec poti, razdelek menija, nastavitve). `arhiv`: stran je del arhiva in ne nalaga okvir/strani.css (2700 strani).
# `siroko` in `levo` sta argumenta okvir.razdelki().
STRANI = (
    (r"/vreme/(?:\d{4}/.*|mesec/.*)?", "data", {"arhiv": True}),
    (r"/(?:zima|pomlad|poletje|jesen)-\d{4}(?:-\d{4})?/", "data", {"arhiv": True}),
    (r"/pojavi/.*", "data", {"arhiv": True}),
    (r"/novosti/.*", "data", {}),
    (r"/slovar/.*", "skupnost", {}),
    (r"/(?:astma|migrena|sklepi|adhd|susenje-perila|vreme-za-(?:kolesarje|cebelarje|ribolov|pse|sprehod|vrtnarje))/", "okolje", {"siroko": ("Naslednjih 5 dni", "Vsi dnevi in dejavniki")}),
    (r"/vreme-za-padalce/", "okolje", {"ikone": ("clock", "trending-up", "wind")}),
    (r"/agrometeo/", "okolje", {"ikone": ("sun", "cloud-rain", "droplets")}),
    (r"/kakovost-zraka/", "okolje", {"ikone": ("cloud-fog", "cloud-fog", "flower")}),
    (r"/invazivke/", "okolje", {"ikone": ("map-pin", "map-pin")}),
    (r"/test-napovedi/", "data", {"ikone": ("target",) * 9, "kaj": "Najmanjša povprečna napaka za jutri: {}"}),
    (r"/(?:agrometeo|biovreme|kakovost-zraka|opozorilo-pred-pozebo|dolzina-dneva|sonce-v-dolini|jutro-v-dolini|sonce-elektrarna|elektrika|nebo-nocoj|sezona|invazivke|prah)/", "okolje", {}),
    (r"/vreme-v-gorah/", "kraji", {}),
    (r"/(?:ekstremno-vreme|podatki|test-napovedi|vreme-2026|zgresitve|dolina-v-tednu)/", "data", {}),
    (r"/mtr/", "mtr", {}),
    (r"/(?:makro/|o-postaji\.html|zasebnost\.html)", "data", {"clanek": True}),
    (r"/(?:sinopticna|stratosfera|indeksi)/", "fc", {}),
    (r"/(?:vreme-na-fotografiji|vreme-za-prireditev|ugibalnik-zmrzal)/", "skupnost", {}),
)


def nastavitve(pot):
    for vz, razdelek, n in STRANI:
        if re.fullmatch(vz, pot):
            return razdelek, n
    return None


# ── pomožno ───────────────────────────────────────────────────────────────────
def _golo(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def _uravnan(t):
    return all(len(re.findall(rf"<{z}\b", t)) == t.count(f"</{z}>") for z in ("a", "strong", "b", "em", "span", "i", "small")) and t.count("(") == t.count(")") and t.count("»") == t.count("«")


def prvi_stavek(p, meja=210):
    """Prvi stavek odstavka (HTML) in preostanek; (None, p), če je predolg ali ga ni mogoče varno odrezati.

    Pika za kratico ali številom (»366 m n. m.«, »1. septembra«) stavka ne konča."""
    p = p.strip()
    for m in re.finditer(r"(?<=[^\s.\d(]{3})[.!?](?:</(?:strong|b|em)>)?(?=\s+(?:<[^>]+>)*[A-ZČŠŽ»0-9]|\s*$)", p):
        s = p[:m.end()]
        if _uravnan(s):
            return (s, p[m.end():].strip()) if 25 < len(_golo(s)) <= meja else (None, p)
    return None, p


def _blok(h, zac):
    """Konec elementa <div …>, ki se začne pri `zac`."""
    g = 0
    for m in re.finditer(r"<(/?)div\b[^>]*>", h[zac:]):
        g += -1 if m.group(1) else 1
        if g == 0:
            return zac + m.end()
    raise ValueError("strani_okvir: neuravnan <div>")


def _vzemi(h, vzorec):
    """Iz `h` vzame <div>, katerega začetna značka ustreza vzorcu: (vsebina, h brez njega)."""
    m = re.search(vzorec, h)
    if not m:
        return None, h
    k = _blok(h, m.start())
    return h[m.end():k - len("</div>")], h[:m.start()].rstrip() + "\n" + h[k:].lstrip("\n")


VREDNOST = re.compile(r"^\s*([−+-]?[\d.,]+(?:\s*[–…]\s*[−+-]?[\d.,]+)?)[\s\u00a0]*([^\d\s][^\d]{0,12})?\s*$")


def _stevilka(v):
    """»31,9 °C« → (»31,9«, »°C«); kar ni ena številka z enoto, ostane beseda."""
    m = VREDNOST.match(_html.unescape(_golo(v)))
    return (okvir.minus(m.group(1)), (m.group(2) or "").strip()) if m else (_golo(v), "")


POLNO = {"Povp. temperatura": "Povprečna temperatura", "Povpr. temperatura": "Povprečna temperatura", "Letna povp. temp.": "Povprečna temperatura leta", "Povpr. padavine": "Povprečne padavine",
         "Najvišja temp.": "Najvišja temperatura", "Najnižja temp.": "Najnižja temperatura", "Letni temp. max.": "Najvišja temperatura", "Letni temp. min.": "Najnižja temperatura",
         "Sezonski max.": "Najvišja temperatura", "Sezonski min.": "Najnižja temperatura", "Absolutni max. T": "Najvišja doslej", "Absolutni min. T": "Najnižja doslej"}
IKONE = {"c-temp": ("thermometer", "--amber"), "c-up": ("trending-up", "--red"), "c-down": ("snowflake", "--blue"), "c-rain": ("cloud-rain", "--blue"),
         "c-wind": ("wind", "--cyan"), "c-dry": ("sun", "--amber"), "c-green": ("sprout", "--green")}


def _ploscice(mreza):
    """.stat-grid → [(razred, oznaka, vrednost, enota, pojasnilo)]"""
    o = []
    for m in re.finditer(r'<div class="stat-card ?([\w -]*)"[^>]*>', mreza):
        k = mreza[m.end():_blok(mreza, m.start()) - 6]
        d = {}
        for c in ("sc-label", "sc-val", "sc-sub"):
            x = re.search(rf'<div class="{c}\b[^"]*"[^>]*>(.*?)</div>', k, re.S)
            d[c] = x.group(1).strip() if x else ""
        v, e = _stevilka(d["sc-val"])
        en = re.match(r"(°C|%|mm/dan|mm|µg/m³|km/h|m|h)(?:\s*[,·]\s*|\s+|$)", d["sc-sub"])
        if en and not e:         # enota v pojasnilu gre k številki
            e, d["sc-sub"] = en.group(1), d["sc-sub"][en.end():]
        d["sc-label"] = POLNO.get(d["sc-label"], d["sc-label"])
        o.append((m.group(1).split()[0] if m.group(1) else "", d["sc-label"], v if e or re.search(r"\d", v) and "<" not in d["sc-val"] else d["sc-val"], e, d["sc-sub"]))
    return o


def _kartice(p, ikone=()):
    k = [okvir.ploscica(*([ikone[i], "--c-accent"] if i < len(ikone) else IKONE.get(r, ("chart-column", "--blue"))), o, v, e, s) for i, (r, o, v, e, s) in enumerate(p)]
    return okvir.kartice(*k, razred=f"n{len(k)}") if k else ""


# ── vrh po vrstah strani ──────────────────────────────────────────────────────
def _dan(b):
    """Dan v arhivu: najvišja temperatura je velika številka, najnižja in padavine sta oznaki, ostalo je v tabeli."""
    v = {_golo(a): _golo(c) for a, c in re.findall(r"<tr><th>(.*?)</th><td>(.*?)</td></tr>", b)}
    m = re.search(r'\s*<div class="badges">(.*?)</div>', b, re.S)
    znacke = re.findall(r'<a href="([^"]+)" class="badge-\w+">(.*?)</a>', m.group(1)) if m else []
    if m:
        b = b.replace(m.group(0), "", 1)
    d = "".join(f'<a class="ok-cip" href="{h}">{t}</a>' for h, t in znacke)
    if not re.search(r"\d", v.get("Najvišja temperatura", "")):
        return b, {"odgovor": f'<span class="ok-cipi">{d}</span>' if d else ""}
    st, en = _stevilka(v["Najvišja temperatura"])
    cipi = [(f"{o} {okvir.minus(v[k])}", None) for k, o in (("Najnižja temperatura", "Najnižja"), ("Padavine", "Padavine")) if re.search(r"\d", v.get(k, ""))]
    povp, sunek = (okvir.minus(v.get(k, "")) for k in ("Povprečna temperatura", "Najmočnejši sunek vetra"))
    s = [x for x in (f"povprečna temperatura je bila {povp}" if re.search(r"\d", povp) else "", f"najmočnejši sunek vetra {sunek}" if re.search(r"\d", sunek) else "") if x]
    odg = (lambda t: t[:1].upper() + t[1:] + ".")(", ".join(s)) if s else ""
    return b, {"velika": (st, en), "kaj": "Najvišja temperatura dneva", "cipi": cipi, "odgovor": odg + (f'<span class="ok-cipi">{d}</span>' if d else "")}


def _mreza(b, n):
    """Strani s ploščicami .stat-grid: prva je velika številka, ostale so kartice pod vrhom."""
    g, b2 = _vzemi(b, r'[ \t]*<div class="stat-grid"[^>]*>')
    p = _ploscice(g) if g else []
    if not p:
        return b, {}
    r, o, v, e, s = p[0]
    if len(_golo(v)) > 9:        # beseda ali razpon: ostane ploščica
        return b2, {"ploscice": _kartice(p, n.get("ikone", ()))}
    return b2, {"velika": (v, e), "kaj": n.get("kaj", "{}").format(o), "cipi": [(s, None)] if s else [], "ploscice": _kartice(p[1:], n.get("ikone", ()))}


def _dogodek(b):
    g, b = _vzemi(b, r'[ \t]*<div class="event-hero[^"]*"[^>]*>')
    if not g:
        return b, {}
    x = {c: re.search(rf'<div class="{c}[^"]*">(.*?)</div>', g, re.S).group(1).strip() for c in ("ev-label", "ev-value", "ev-date")}
    v = _golo(x["ev-value"])
    m = re.match(r"^([−+-]?[\d.,]+)[\s\u00a0]*(.*)$", v)
    vel = (okvir.minus(m.group(1)), m.group(2)) if m and len(m.group(2)) < 14 else (v, "")
    lab = _html.unescape(x["ev-label"]).split(" · ")
    ime = lab[0][:1] + lab[0][1:].lower()
    b = re.sub(r'<a class="back-link" href="([^"]+)">→\s*(.*?)</a>', r'<a class="ev-pov" href="\1">\2</a>', b)
    b = re.sub(r'((?:\s*(?:<br>)?\s*<a class="ev-pov".*?</a>)+)', lambda m: '\n<ul class="ok-gumbi">' + "".join(f"<li>{a}</li>" for a in re.findall(r"<a .*?</a>", m.group(1))) + "</ul>", b, count=1, flags=re.S).replace(' class="ev-pov"', "")
    return b, {"velika": vel, "kaj": ime, "cipi": [(x["ev-date"], None), *[(_velike(t), None) for t in lab[1:]]]}


def _velike(t):
    return {"IREICA1": "Postaja IREICA1", "REČICA OB SAVINJI": "Rečica ob Savinji", "ARSO": "ARSO", "GORNJI GRAD": "Gornji Grad"}.get(t, re.sub(r"^(\d+) M$", "\\1\u00a0m", t))


def _ocena(b):
    """»Vreme za …«: beseda današnje ocene je velik podatek (id ostane, ker jo skripta spremeni), merilnik in razlaga sta prva kartica."""
    m = re.search(r'<div class="(dv|as)-viz">', b)
    if not m:
        return b, {}
    p = m.group(1)
    k = _blok(b, m.start())
    znotraj, za = b[m.end():k - 6], b[k:]
    pred = b[:m.start()]
    g = re.search(rf'<div class="{p}-hero" id="{p}-hero" style="([^"]*)">', znotraj)
    hero = znotraj[g.end():_blok(znotraj, g.start()) - 6]
    ost = znotraj[_blok(znotraj, g.start()):]
    nad = re.search(rf'<div class="(?:dv-k|as-hero-k)">(.*?)</div>', hero, re.S)
    raven = re.search(rf'<div class="(?:dv-l|as-hero-l)" id="([\w-]+)">(.*?)</div>', hero, re.S)
    vsota = re.search(rf'<p class="(?:dv-sum|as-hero-sum)">(.*?)</p>', hero, re.S)
    for x in (nad, raven, vsota):
        if x:
            hero = hero.replace(x.group(0), "", 1)
    b = (f'{pred}{ost[:0]}<!--ok--><div class="{p}-hero" id="{p}-hero" style="{g.group(1)}">{hero}</div>\n{ost}\n{za}')
    return b, {"velika": (f'<span id="{raven.group(1)}">{raven.group(2)}</span>', ""), "kaj": nad.group(1), "odgovor": vsota.group(1) if vsota else "", "ovoj": f"{p}-viz"}


def _dolzina(b):
    g, b = _vzemi(b, r'[ \t]*<div class="dd-now-card">')
    p = re.findall(r"<p[^>]*>(.*?)</p>", g, re.S)
    return b.replace("<h2", f"<p>{p[3]}</p>\n  <h2", 1), {"velika": (p[1], ""), "beseda": True, "kaj": p[0], "odgovor": p[2]}


def grafi(b):
    """Širok SVG z drobnim besedilom se na telefonu ne skrči pod 12 px: ovoj se pomika vstran."""
    def z(m):
        w = float(m.group(1))
        f = [float(x) for x in re.findall(r'font-size[=:]\s*"?([\d.]+)', m.group(0))]
        if w < 480 or not f or "ok-gr" in m.group(0)[:200]:
            return m.group(0)
        ime = re.search(r'aria-label="([^"]{0,90})', m.group(0)[:400])
        return f'<div class="ok-graf" tabindex="0" role="region" aria-label="{ime.group(1) if ime else "Graf"}" style="--gw:{min(1100, w * 12 / min(f)):.0f}px">{m.group(0)}</div>'
    return re.sub(r'<svg\b[^>]*viewBox="0 0 ([\d.]+) [\d.]+"[^>]*>.*?</svg>', z, b, flags=re.S)


def vrsta(pot, b, n):
    if re.fullmatch(r"/vreme/\d{4}/\d\d/\d\d/", pot):
        return _dan(b)
    if 'class="event-hero' in b:
        return _dogodek(b)
    if 'id="dv-hero"' in b or 'id="as-hero"' in b:
        return _ocena(b)
    if 'class="stat-grid"' in b:
        return _mreza(b, n)
    if 'class="dd-now-card"' in b:
        return _dolzina(b)
    return b, {}


def drobno(b):
    """Lom besedila: datum v oklepaju ostane skupaj, dolgi imeni v slovarju se delita s pravim vezajem."""
    b = re.sub(r'(?<!nl">)\((<a [^>]*>[^<]*</a>)\)', r'<span class="nl">(\1)</span>', b)
    b = re.sub(r"(?<=>)([^<>]*)Evapotranspiracija(?=\s*</a>)", r"\1Evapo&shy;transpiracija", b)
    b = re.sub(r"\(Cumulonimbus\)(?=\s*</a>)", "(Cumulo&shy;nimbus)", b)
    b = re.sub(r"<li>[^<]*</li>", lambda m: re.sub(r"(?<=\d) (?=°C|%|km/h|mm|hPa|h\b)", "\u00a0", m.group(0)), b) if 'id="dv-hero"' in b or 'id="as-hero"' in b else b
    return re.sub(r'(class="ph-icon">)↕\ufe0f?', r"\1📈", b)


# ── telo ──────────────────────────────────────────────────────────────────────
def _razveji(b):
    """Ovoji, ki bi jih razdelek prerezal (<section>, kartica opozoril, orodje), in seznami, ki dobijo svojo mrežo."""
    b = re.sub(r"\s*<section>\s*(?=<h2)", "\n", b)
    b = re.sub(r'(<div (?:class="ov-alert[^"]*"|id="mig-alarm")[^>]*>)(?=(?:\s*<[^>]+>)*?\s*<h2)', r"<!--ok-->\1", b)   # kartica opozoril ima <h2> znotraj ovoja
    b = re.sub(r'<div class="hub-section">', r'<!--ok--><div class="hub-section">', b)
    b = re.sub(r'<a class="novosti-card".*</a>', lambda m: f'<div class="ok-dogodki">\n  {m.group(0)}\n  </div>', b, count=1, flags=re.S) if 'class="novosti-card"' in b else b
    b = drobno(b)
    m = re.search(r'<div class="all-time-grid">', b)
    if m:                        # skrajnosti arhiva v ploščice
        k = _blok(b, m.start())
        p = re.findall(r'at-label">(.*?)</div>\s*<div class="at-val ?(\w*)">(.*?)</div>(?:\s*<div class="at-sub">(.*?)</div>)?', b[m.start():k], re.S)
        b = b[:m.start()] + _kartice([({"hot": "c-up", "cold": "c-down"}.get(r, ""), POLNO.get(o, o), *_stevilka(v), s) for o, r, v, s in p]) + b[k:]
    m = re.search(r'<div id="ug-app"[^>]*>', b)
    if m:                        # orodje, ki ga skripta išče kot celoto: ena kartica čez vso širino
        k = _blok(b, m.start())
        b = b[:m.start()] + "<!--ok:siroko-->" + b[m.start():k].replace("<h2", "<h2\0") + "\n<!--ok-->" + b[k:]
    return b.replace("</section>", "") if "<section" not in b else b


def telo(b, pot, n):
    nav = re.search(r'\s*<nav class="crumbs" aria-label="Drobtine".*?</nav>|\s*<nav class="crumbs".*?</nav>', b, re.S)
    b = b.replace(nav.group(0), "", 1)
    b = re.sub(r'\s*<div class="stn-badge">.*?</div>', "", b, count=1, flags=re.S)
    b = re.sub(r'\s*<p aria-hidden="true" style="font-size:2rem[^"]*">.*?</p>', "", b, count=1, flags=re.S)
    h1 = re.search(r"\s*<h1[^>]*>(.*?)</h1>", b, re.S)
    b = b.replace(h1.group(0), "", 1)
    naslov = re.sub(r"^[^\w»<]+", "", h1.group(1).strip())
    meta = re.search(r'\s*<p class="post-meta">(.*?)</p>', b, re.S)
    if meta:
        b = b.replace(meta.group(0), "", 1)
    b, v = vrsta(pot, _razveji(b), n)
    odg = v.get("odgovor", "")
    if not odg or "</span>" in odg and "ok-cipi" in odg and not _golo(re.sub(r'<span class="ok-cipi">.*', "", odg, flags=re.S)):
        uvod = b[:b.find("<h2")] if "<h2" in b else b
        for vz in (r'<p class="archive-intro month-summary">(.*?)</p>', r'<p class="(?:archive-intro|lead|hub-intro)"[^>]*>(.*?)</p>', r"<p>(.*?)</p>"):
            m = re.search(vz, uvod, re.S)
            s, ost = prvi_stavek(m.group(1)) if m else (None, "")
            if s:
                nov = m.group(0).replace(m.group(1), ost) if ost else ""
                b = b.replace(m.group(0), nov, 1)
                odg = s + odg
                break
    if meta:
        if odg or v.get("velika"):
            b = b.rstrip() + f'\n  <p class="muted-note">{meta.group(1)}</p>'
        else:
            odg = meta.group(1)
    vr = okvir.vrh(nav.group(0).strip(), naslov, v.get("velika"), v.get("cipi", ()), odg, kaj=v.get("kaj", ""), razred="" if v.get("ploscice") else "kratek")
    if v.get("beseda"):
        vr = vr.replace('class="ok-velika"', 'class="ok-velika b"', 1)
    b = grafi(b)
    skr = "".join(re.findall(r"<script\b.*?</script>", b, re.S))
    b = re.sub(r"\s*<script\b.*?</script>", "", b, flags=re.S)
    noga = []
    def dol(m):
        noga.append(re.sub(r'<nav class="crumbs"', '<nav class="month-nav"', m.group(0).strip()).replace(" ·", "") if m.group(0).lstrip().startswith("<nav") else m.group(0).strip())
        return ""
    b = re.sub(r'\s*<nav class="(?:day-nav|month-nav|crumbs)".*?</nav>', dol, b, flags=re.S)
    if b.count("</a>\n  </div>") and 'class="ok-dogodki"' in b:
        k = _blok(b, b.find('<div class="ok-dogodki"'))
        noga.append(b[k:].strip())
        b = b[:k]
    rep = re.search(r'(?:\s*<p class="muted-note">(?:(?!</p>).)*</p>|\s*<a class="back-link"(?:(?!</a>).)*</a>)+\s*$', b, re.S)
    if rep and 'class="faq"' not in b:
        b = b[:rep.start()]
        noga.append(rep.group(0).strip())
    b = okvir.razdelki(b.strip(), n.get("siroko", ()), n.get("levo", 0)).replace("\0", "")
    if v.get("ovoj"):
        b = f'<div class="{v["ovoj"]}">\n{b}\n</div>'
    return okvir.brez_emoji(vr + "\n" + (v["ploscice"] + "\n" if v.get("ploscice") else "") + b + ('\n<div class="ok-dno">' + "\n".join(noga) + "</div>" if noga else "")) + (f"\n{skr}" if skr else "")


def prevleci(h, pot=None):
    """Izhod page_shell() v okvir. Stran zunaj seznama STRANI in preusmeritev ostaneta nespremenjeni."""
    if pot is None:
        m = re.search(r'<link rel="canonical" href="https?://[^/"]+(/[^"]*)"', h)
        pot = m.group(1) if m else ""
    n = nastavitve(pot)
    if not n or 'http-equiv="refresh"' in h.lower():
        return h
    razdelek, n = n
    if n.get("clanek"):          # besedilna stran z <article>: podoba članka
        h = re.sub(r'\s*<(span|div) class="stn-badge">.*?</\1>(?=\s*<h1)', "", h, count=1, flags=re.S)
        return blog_okvir.prevleci(h).replace('<a href="/blog/" class="on"', '<a href="/blog/"')
    if 'class="okvir' in h[:h.find("<head")]:
        return blog_okvir.barve(h) if "<style" in h or 'style="' in h else h
    g = re.search(r'<header class="site-head">.*?</header>', h, re.S)
    z, k = re.search(r'<main id="main-content">', h), h.rfind("</main>")
    if not g or not z or k < 0:
        raise ValueError(f"strani_okvir: {pot} nima glave .site-head ali <main>")
    ozko = ""
    novo = okvir.glava(razdelek).strip() + f'\n<main id="main-content"{ozko}>\n' + telo(h[z.end():k], pot, n) + "\n"
    h = h[:g.start()] + novo + h[k:]
    h = re.sub(r"<html[^>]*>", okvir.HTML_TAG, h, count=1)
    h = re.sub(r'[ \t]*<link[^>]+href="[^"]*(?:fonts|blog|vreme)\.css[^"]*"[^>]*>\n?', "", h)
    i = h.find("</head>")
    st = h.find("<style")
    i = st if 0 <= st < i else i
    h = h[:i] + okvir.v_glavi(slogi=SLOGI if n.get("arhiv") else (*SLOGI, SLOG_STRANI)) + "\n" + h[i:]
    h = re.sub(r'<div id="bg".*?</div></div>\s*', "", h, count=1, flags=re.S)
    h = h.replace('<footer class="site-foot">', '<footer class="site-foot" id="noga">', 1)
    h = h.replace("</body>", okvir.skripta() + "\n</body>", 1)
    return blog_okvir.barve(h)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    pisi, n, sprem = "--write" in sys.argv, 0, 0
    for f in a or [*sorted(glob.glob(os.path.join(ROOT, "**", "index.html"), recursive=True)), "o-postaji.html", "zasebnost.html"]:
        pot = "/" + re.sub(r"(^|/)index\.html$", r"\1", os.path.relpath(os.path.join(ROOT, f), ROOT).replace(os.sep, "/"))
        if not nastavitve(pot):
            continue
        with open(os.path.join(ROOT, f), encoding="utf-8") as x:
            s = x.read()
        n += 1
        try:
            t = prevleci(s, pot)
        except Exception as e:
            print("NAPAKA", pot, type(e).__name__, str(e)[:160])
            continue
        if t != s:
            sprem += 1
            if pisi:
                with open(os.path.join(ROOT, f), "w", encoding="utf-8") as x:
                    x.write(t)
    print(f"{'pretvorjenih' if pisi else 'za pretvorbo'}: {sprem} od {n}")


if __name__ == "__main__":
    main()
