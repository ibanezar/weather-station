#!/usr/bin/env python3
"""Skupni okvir podstrani v podobi naslovnice: edini vir glave, vrha strani in kartic za vse generatorje.

Stran ga dobi z razredom `okvir` na <html> (page_shell(..., okvir="razdelek")); brez njega ostane pri stari podobi.
Slog je v okvir/okvir.css, meni in nebo pa prepiše z naslovnice tools/okvir_build.mjs. V HTML je samo osem povezav menija
(GLAVNI), podmenije doda okvir/okvir.js: sprememba podmenija na naslovnici zato ne zahteva prepisa ~3000 strani.
Ujemanje z naslovnico preverja tools/test_okvir.py.

    vrh(drobtine, "Naslov h1", velika=("12,3", "m³/s"), cipi=[("Običajni pretok", "--s0")], odgovor="…", merilo=merilo(…))
    kartice(kartica("Napoved", "model GloFAS", svg), ploscica("thermometer", "--green", "Temperatura vode", "5,3", "°C", "Nazarje"))
"""
import os
import re

from asset_version import asset_href, css_links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (razdelek, ime, povezava brez JS). Imena in vrstni red so z naslovnice; povezava je rezerva, če se okvir.js ne naloži.
GLAVNI = (("current", "Zdaj", "/"), ("fc", "Napoved", "/#tab-forecast2"), ("mtr", "MTR", "/#tab-mtr"), ("nevihte", "Nevihte", "/nevihte/"),
          ("kraji", "Kraji", "/vreme-zgornja-savinjska-dolina/"), ("okolje", "Okolje", "/sezona/"), ("data", "Podatki", "/podatki/"), ("skupnost", "Skupnost", "/sola/"))
KAPSULA = (("current", "Zdaj", "/"), ("fc", "Napoved", "/#tab-forecast2"), ("nevihte", "Nevihte", "/#tab-storm"))
IZDELKI = (("/gobarska-napoved/", "MeteoGobar: gobarska napoved", "/gobarska-napoved/logo-gobar.svg"), ("https://crnivec.si/", "Črnivec: razmere na prelazu", "/crnivec-brand/favicon.svg"),
           ("/zima/", "MeteoZima: zimsko vreme", "/zima/logo-zima.svg"), ("/snegofili/", "Snegofili: sneg po Alpah", "/snegofili/brand/favicon.svg"))

# Izdelek z lastno znamko: (povezava, ime, HTML imena, logotip, dodatni slogi). Razred znamke je na <html> (`okvir gobe`).
ZNAMKE = {"gobe": ("/gobarska-napoved/", "MeteoGobar", "Meteo<em>Gobar</em>", "/gobarska-napoved/logo-gobar.svg", "okvir/gobe.css"),
          "zima": ("/zima/", "MeteoZima", "Meteo<em>Zima</em>", "/zima/logo-zima.svg", None),
          "gasilec": ("/meteogasilec/", "MeteoGasilec", "Meteo<em>Gasilec</em>", "/meteogasilec/logo-gasilec.svg", None)}

HTML_TAG = '<html lang="sl" class="okvir" data-theme="dark">'
_CH = '<svg class="tab-ch" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.75 6 7.75 9 4.75"/></svg>'
_SKLAD = {}


def ikona(ime, razred="ok-ic"):
    """Ikona iz sklada naslovnice (index.html, `i-<ime>`), vpisana v stran: podstrani sklada nimajo."""
    if not _SKLAD:
        with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
            _SKLAD.update({k: re.sub(r"\s*/>\s*", "/>", v).strip() for k, v in
                           re.findall(r'<symbol[^>]*\bid="i-([\w-]+)"[^>]*>(.*?)</symbol>', f.read(), re.S)})
    return f'<svg class="{razred}" viewBox="0 0 24 24" aria-hidden="true">{_SKLAD[ime]}</svg>'


def html_tag(znamka=None):
    return HTML_TAG.replace('"okvir"', f'"okvir {znamka}"') if znamka else HTML_TAG


def v_glavi(znamka=None, slogi=("fonts/fonts.css", "blog/blog.css", "vreme/vreme.css", "okvir/okvir.css")):
    """Vrstice za <head>: tema in nebo pred prvim izrisom, nato slogi. Skripta namenoma ni `defer` (sicer stran utripne)."""
    # pisavi kot na naslovnici: brez prednaložitve se gumbi in stavek ob njenem prihodu prelomijo na novo (CLS do 0,10 pri 1280 px)
    pisavi = "".join(f'<link rel="preload" href="/fonts/Inter-{x}-normal-400.woff2" as="font" type="font/woff2" crossorigin>\n' for x in ("latin", "sl"))
    return f'<script src="{asset_href("okvir/zacni.js")}"></script>\n' + pisavi + css_links(*slogi, *([ZNAMKE[znamka][4]] if znamka and ZNAMKE[znamka][4] else []))


def skripta():
    return f'<script src="{asset_href("okvir/okvir.js")}" defer></script>'


def glava(razdelek="", znamka=None):
    """Z `znamka` je v glavi logotip izdelka (vodi na njegovo prvo stran), Meteorec pa stopi na njegovo mesto med izdelke."""
    if razdelek and razdelek not in {g for g, _, _ in GLAVNI}:
        raise ValueError(f"okvir: razdelka »{razdelek}« ni v glavnem meniju")
    v_kapsuli = {g for g, _, _ in KAPSULA}
    kap = "".join(f'<a href="{h}"{" class=\"active\"" if g == razdelek else ""}>{t}</a>' for g, t, h in KAPSULA)
    vse = "" if razdelek in v_kapsuli else ' class="active"'
    nav = "".join(f'<a class="tab-btn{" dd-active" if g == razdelek else ""}" href="{h}">{t}{"" if g in ("current", "mtr") else _CH}</a>' for g, t, h in GLAVNI)
    znak, izdelki = ("/", "Meteorec", "/logo.svg"), IZDELKI
    if znamka:
        h, _, ime, logo, _ = ZNAMKE[znamka]
        znak, izdelki = (h, ime, logo), tuple(("/", "Meteorec: vreme v Rečici ob Savinji", "/logo.svg") if x[0] == h else x for x in IZDELKI)
        if h not in {x[0] for x in IZDELKI}:   # vrsta ima prostor za štiri logotipe: Meteorec stopi na mesto zadnjega
            izdelki = (("/", "Meteorec: vreme v Rečici ob Savinji", "/logo.svg"),) + IZDELKI[:-1]
    izd = "".join(f'<a class="ok-gumb o ok-izd" href="{h}" title="{t}" aria-label="{t}"><img src="{s}" alt="" width="24" height="24"></a>' for h, t, s in izdelki)
    return f'''  <header class="ok-glava">
    <div class="ok-gl1">
      <a class="ok-znak" href="{znak[0]}"><img src="{znak[2]}" alt="" width="46" height="46"><span>{znak[1]}</span></a>
      <details class="ok-meni"><summary>{ikona("menu")}<span>Meni</span></summary><div class="ok-meni-s"><a href="/blog/">Blog</a><a href="/vreme/">Arhiv</a><a href="/o-postaji.html">O postaji</a></div></details>
      {izd}
      <button type="button" class="ok-gumb o" id="theme-btn" title="Preklopi temo" aria-label="Preklopi temo">{ikona("sun", "ok-ic ok-sonce")}{ikona("moon", "ok-ic ok-luna")}</button>
    </div>
    <nav class="tab-nav-wrap" aria-label="Razdelki strani" data-razdelek="{razdelek}"><div class="tab-cap">{kap}<a id="tab-vse"{vse} href="#noga">Vse{_CH}</a></div><div class="tab-nav" id="tab-nav">{nav}</div></nav>
  </header>'''


def vrh(drobtine, naslov, velika=None, cipi=(), odgovor="", merilo="", kaj="", razred=""):
    """Vrh strani na nebu. `drobtine` je HTML iz crumbs_html(), `odgovor` HTML enega stavka, `velika` (vrednost, enota).

    Brez `velika` je vrh samo naslov (besedilne strani); z njo za njim sledijo kartice. `kaj` nad številko pove, kaj kaže."""
    if not velika:
        return f'<div class="ok-vrh sam">\n{drobtine}\n<h1>{naslov}</h1>\n{f"<p class=\"ok-odg\">{odgovor}</p>" if odgovor else ""}</div>'
    desno = f'{f"<p class=\"ok-odg\">{odgovor}</p>" if odgovor else ""}{merilo}'
    return vrh_dela(drobtine, naslov, (f'<p class="ok-kaj">{kaj}</p>' if kaj else "") + velika_html(velika, cipi), desno, razred)


def velika_html(velika, cipi=()):
    """Velika številka z enoto in oznake pod njo; `cipi` [(besedilo ali <span>, žeton barve pike | None)]."""
    v, enota = velika
    beseda = " b" if not re.search(r"\d", str(v)) else ""
    c = "".join(f'<span class="ok-cip{" st" if b else ""}">{f"<i style=\"--c:var({b})\"></i>" if b else ""}{t if t.startswith("<span") and t.count("<span") == 1 else f"<span>{t}</span>"}</span>' for t, b in cipi)
    return f'<div class="ok-velika{beseda}">{v}{f"<small>{enota}</small>" if enota else ""}</div>{f"<div class=\"ok-cipi\">{c}</div>" if c else ""}'


def vrh_dela(drobtine, naslov, levo, desno, razred=""):
    """Vrh iz že sestavljenih delov: krajevne strani imajo v obeh markerje urnih injektorjev (kraji_okvir.py).

    `razred="kratek"`: pod vrhom ni kartic, zato se nebo konča pred vsebino (kot pri `sam`)."""
    return f'<div class="ok-vrh pod{" " + razred if razred else ""}">\n{drobtine}\n<h1>{naslov}</h1>\n<div>{levo}</div>\n<div>{desno}</div>\n</div>'


def povezave(*p):
    """Vrstica povezav z ikonami: (naslov, ikona, besedilo)."""
    return '<ul class="ok-gumbi">' + "".join(
        f'<li><a href="{h}"{" target=\"_blank\" rel=\"noopener\"" if h.startswith("http") else ""}>{ikona(i)}{t}</a></li>' for h, i, t in p) + "</ul>"


def merilo(meje, zdaj, zdaj_txt, enota="", vrh_=None, barve=(0, 1, 2, 3)):
    """Lestvica s pragovi: `meje` [(ime, vrednost)] naraščajoče, `zdaj` trenutna vrednost (samo položaj oznake).

    `barve` so stopnje --s0 … --s3 po odsekih od leve; kjer je več bolje (gobarski indeks), se obrnejo. None: nevtralna os
    (npr. nadmorska višina), pri kateri meje niso stopnje nevarnosti."""
    top = vrh_ or meje[-1][1] * 1.15
    rob = [0] + [v for _, v in meje] + [top]
    os_ = "".join(f'<u style="{f"--b:var(--s{barve[min(i, len(barve) - 1)]});" if barve else ""}width:{100 * (b - a) / top:.1f}%"></u>' for i, (a, b) in enumerate(zip(rob, rob[1:])))
    st = lambda v: f"{v:g}".replace(".", ",")  # noqa: E731
    oz = "".join(f'<span style="--p:{100 * v / top:.1f}%">{ime}<em>{st(v)}{" " + enota if enota and i == len(meje) - 1 else ""}</em></span>' for i, (ime, v) in enumerate(meje))
    p = max(1, min(99, 100 * zdaj / top))
    return (f'<div class="ok-mer{"" if barve else " nv"}"><div class="ok-mer-os" aria-hidden="true">{os_}<b style="--p:{p:.1f}%"></b></div>'
            f'<div class="ok-mer-oz">{f"<span>zdaj<em>{zdaj_txt}</em></span>" if barve and meje[0][1] / top > .2 else ""}{oz}</div></div>')


def kartica(naslov, vir, vsebina, sirina="", raven=1, h="h2"):
    return (f'<section class="ok-k{" v1" if raven == 1 else ""}{" " + sirina if sirina else ""}"><div class="ok-kn"><{h}>{naslov}</{h}>'
            f'{f"<span>{vir}</span>" if vir else ""}</div>{vsebina}</section>')


def ploscica(ik, barva, oznaka, vrednost, enota="", pojasnilo="", delez=None):
    """Ena meritev. `delez` 0–100 je položaj na nevtralni lestvici; njen razpon mora pisati v pojasnilu."""
    lt = "" if delez is None else f'<div class="ok-lt" style="--p:{max(0, min(100, delez)):.0f}%" aria-hidden="true"><i></i></div>'
    return (f'<div class="ok-k"><div class="ok-oz"><i style="--a:var({barva})">{ikona(ik)}</i>{oznaka}</div><div class="ok-vr">{vrednost}'
            f'{f"<small>{enota}</small>" if enota else ""}</div>{lt}{f"<p class=\"ok-pj\">{pojasnilo}</p>" if pojasnilo else ""}</div>')


def kartice(*k, razred=""):
    return f'<div class="ok-mr{" " + razred if razred else ""}">' + "\n".join(k) + "</div>"


def razdelki(vsebina, siroko=(), levo=0):
    """Vsebino z <h2> razdeli v kartice: vsak razdelek je svoja kartica v stolpcih, ki se polnijo po vrsti (brez lukenj v mreži).

    `siroko` so začetki naslovov (besedilo brez značk), ki gredo čez vso širino: karte, široke tabele in vse, kar skripta šele
    napolni (v stolpcih bi ob prihodu podatkov premaknilo sosede). Razdelek z <div class="faq"> gre na konec levo, kar je za
    njim (opombe, obrazec, povezava nazaj), pa desno. Komentar <!-- X:START --> tik pred <h2> ostane pri svojem razdelku.
    Kartica brez naslova se začne z <!--ok-->, čez vso širino z <!--ok:siroko-->. `levo` = koliko kartic stoji v levem stolpcu:
    za orodja, ki rezultat izpišejo šele v brskalniku (CSS stolpci bi se ob tem prerazporedili). Terka številk = natanko te
    kartice (od 0) levo; na telefonu ostanejo vse v vrstnem redu iz `vsebina`."""
    meje = [m.start() for m in re.finditer(r"(?:<!--[^>]*:START[^>]*-->\s*)?<h2[\s>]|<!--ok(?::siroko)?-->", vsebina)]
    meje = [b for a, b in zip([None, *meje], meje) if a is None or not vsebina.startswith("<!--ok", a) or re.sub(r"<[^>]*>", "", vsebina[a:b]).strip()]   # <!--ok--><div><h2>
    kosi = [vsebina[a:b] for a, b in zip([0, *meje], [*meje, len(vsebina)])]
    uvod, o, niz, konec = kosi[0].strip(), [], [], ""
    if "<p" in uvod:   # uvodno besedilo je prva kartica
        niz.append(f'<section class="ok-k">{uvod}</section>')
        uvod = ""

    def izpis():
        if niz and isinstance(levo, tuple):
            k = [x.replace("<section ", f'<section style="order:{i}" ', 1) for i, x in enumerate(niz)]
            o.append('<div class="ok-dva red">' + "\n".join('<div class="ok-st ena">' + "\n".join(x for i, x in enumerate(k) if (i in levo) == s) + "</div>" for s in (True, False)) + "</div>")
            niz.clear()
        elif niz and levo and len(niz) > levo:
            o.append('<div class="ok-dva">' + "\n".join('<div class="ok-st ena">' + "\n".join(d) + "</div>" for d in (niz[:levo], niz[levo:])) + "</div>")
            niz.clear()
        elif niz:
            o.append(f'<div class="ok-st{" ena" if len(niz) == 1 else ""}">' + "\n".join(niz) + "</div>")
            niz.clear()
    for k in kosi[1:]:
        if not re.sub(r"<!--.*?-->", "", k, flags=re.S).strip():
            continue
        if k.count("<div") != k.count("</div>") and "faq" not in k:
            raise ValueError(f"okvir.razdelki: razdelek reže ovoj <div>: {k.strip()[:90]!r}")
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", k, re.S)
        naslov = re.sub(r"<[^>]+>", "", h2.group(1)).strip() if h2 else ""
        naslov = re.sub(r"^[^\w»]+", "", naslov)   # emoji pred naslovom
        m = re.search(r'(.*?<div class="faq">.*?\n\s*</div>)(.*)', k, re.S) if naslov.startswith("Pogosta") else None
        if m:
            konec = m.group(1).strip(), m.group(2).strip()
            continue
        if k.startswith("<!--ok:siroko-->") or any(naslov.startswith(x) for x in siroko):
            izpis()
            o.append(f'<section class="ok-k ok-sam">{k.strip()}</section>')
        else:
            niz.append(f'<section class="ok-k">{k.strip()}</section>')
    if konec and not o and len(niz) == 1:   # en sam razdelek: kartica levo, vprašanja desno (čez vso širino bi bila skoraj prazna)
        return "\n".join(x for x in (uvod, f'<div class="ok-dvoje ok-par"><div class="ok-st ena">{niz[0]}</div>\n<div>{konec[0]}</div></div>\n<div class="ok-bes">{konec[1]}</div>') if x)
    izpis()
    if konec:
        o.append(f'<div class="ok-dvoje ok-konec"><div>{konec[0]}</div>\n<div>{konec[1]}</div></div>')
    return "\n".join(x for x in (uvod, *o) if x)


def prenovi(body, velika=None, cipi=(), odgovor="", merilo="", kaj="", siroko=(), levo=0, ploscice=""):
    """Telo stare predloge (drobtine, značka postaje, <h1>, .post-meta, razdelki z <h2>) prestavi v okvir.

    Brez `velika` je vrh naslov z enim stavkom (`odgovor`, sicer .post-meta). Pri strani s številko .post-meta ostane pod uvodom.
    `ploscice` = kartice(…) z meritvami tik pod vrhom."""
    def vzemi(r):
        nonlocal body
        m = re.search(r, body, re.S)
        if m:
            body = body[:m.start()] + body[m.end():]
        return m
    vzemi(r'\s*<div class="stn-badge">.*?</div>')
    nav = vzemi(r'<nav class="crumbs".*?</nav>').group(0)
    h1 = vzemi(r"<h1[^>]*>(.*?)</h1>").group(1)
    meta = vzemi(r'<p class="post-meta">(.*?)</p>')
    meta = meta.group(1) if meta else ""
    if meta and velika:
        cipi = [*cipi]
        body = body.rstrip() + f'\n  <p class="muted-note">{meta}</p>'
    glava_ = vrh(nav, h1, velika, cipi, odgovor or ("" if velika else meta), merilo, kaj, razred="" if ploscice else "kratek")
    return brez_emoji(glava_ + "\n" + (ploscice + "\n" if ploscice else "") + razdelki(body, siroko, levo))


def seo_datum(iso):
    """»28. oktobra 2026«; injektorji zaradi enega datuma ne uvažajo generatorja vseh strani."""
    mes = "januarja februarja marca aprila maja junija julija avgusta septembra oktobra novembra decembra".split()
    return f"{int(iso[8:10])}. {mes[int(iso[5:7]) - 1]} {iso[:4]}"


def podrobno(povzetek, html):
    """Tabela ali daljša razlaga, zložena pod grafom (besedilo ostane v HTML)."""
    return f'<details class="ok-tab"><summary>{povzetek}</summary>{html}</details>'


def dnevi(d):
    """Pas dni s stopnjo: [(oznaka dneva, stopnja 0–3 ali None, beseda)]. Barvo spremlja beseda."""
    return '<div class="ok-dnevi">' + "".join(f'<div class="ok-dan" style="--c:var({"--muted" if s is None else f"--s{s}"})"><b>{o}</b><i></i><span>{t}</span></div>' for o, s, t in d) + "</div>"


# emoji v predlogah → ikona iz sklada ali barvna pika (med napravami se emoji razlikujejo in se ne dajo prebarvati)
EMOJI = {"❄": "snowflake", "🌡": "thermometer", "🚗": "map", "📚": "book-open", "📊": "chart-column", "☁": "cloud", "🌫": "cloud-fog", "☀": "sun", "⚠": "triangle-alert",
         "🔥": "flame", "🏛": "shield", "🚨": "bell", "📍": "map-pin", "🧭": "compass", "🛰": "satellite", "🌩": "cloud-lightning", "🌬": "wind", "⚡": "zap", "🗺": "map",
         "📋": "clipboard-list", "📤": "share-2", "🏔": "mountain", "💧": "droplet", "🚒": "droplets", "🧯": "flask-conical", "⬆": "trending-up", "⏱": "timer", "📞": "smartphone",
         "🧮": "scale", "🛟": "shield", "📷": "camera", "👇": None, "✅": "circle-check", "🚫": "circle-x", "ℹ": "info", "🌧": "cloud-rain", "💨": "wind", "🏆": "trophy", "📈": "trending-up",
         "🔴": "--s3", "🟠": "--s2", "🟡": "--s1", "🟢": "--s0", "⚪": "--muted", "🔵": "--blue", "🌪": "tornado", "🎯": "target", "📅": "calendar", "🔎": "search", "📝": "clipboard-list",
         "💡": "lightbulb", "↕": "trending-up", "🌿": "leaf", "🔗": "link", "📖": "book-open", "🌾": "wheat", "🫁": "heart-pulse", "🌦": "cloud-drizzle", "🌱": "sprout", "⛅": "cloud-sun", "🌤": "cloud-sun",
         "🌀": "refresh-cw", "🪂": "plane", "🌳": "tree-palm", "🌲": "tree-pine", "🌺": "flower", "🌍": "globe", "🏥": "pill", "🎉": "sprout", "🌽": "wheat", "🥔": "leafy-green", "💦": "droplets",
         "🫧": "droplets", "🌊": "waves", "⛈": "cloud-lightning", "🚿": "cloud-rain", "🫚": "droplet", "🧊": "snowflake", "🌨": "snowflake", "🌥": "cloud-sun", "💥": "cloud-lightning", "✂": "wind",
         "🦅": "wind", "📏": "ruler", "🤔": "thermometer", "🔄": "rotate-cw", "🎈": "trending-up", "📉": "trending-down", "🥶": "thermometer-snowflake", "🕶": "sun", "🌅": "sunrise", "🪞": "sun",
         "🏙": "house", "🩺": "heart-pulse", "🔭": "telescope", "🧠": "brain", "🦴": "users", "🐕": "footprints", "🚴": "compass", "🇸🇮": None, "🇸": None, "🇮": None}
_MINUS = re.compile(r"(^|[\s(~>])-(?=\d)")
_EMO = re.compile("([\U0001F000-\U0001FAFF\u2139\u23f1\u2600-\u27bf\u2b06])\ufe0f?( ?)")


def minus(t):
    """Vezaj pred številom v pravi minus; enako kot brez_emoji(), za besedilo v shemi FAQ."""
    return _MINUS.sub(r"\1−", t)


def brez_emoji(h):
    """Zamenja emoji v vidnem besedilu (in vezaj pred številom v minus); značk, <script>, <style>, <title>, <option> in komentarjev se ne dotakne."""
    def z(m):
        e, razmik = m.group(1), m.group(2)
        if e not in EMOJI:
            return m.group(0)
        i = EMOJI[e]
        return "" if i is None else (f'<i class="ok-pika" style="--c:var({i})"></i>' if i.startswith("--") else ikona(i, "ok-ic vr")) + razmik
    return "".join(k if j % 2 else _MINUS.sub(r"\1−", _EMO.sub(z, k)) for j, k in enumerate(re.split(r"(<script.*?</script>|<style.*?</style>|<title.*?</title>|<option.*?</option>|<!--.*?-->|<[^>]+>)", h, flags=re.S)))


def _graf(w, razred, oznake, v, enota, stolpci, barve, aria, dec, zdaj, vsaka, meje, polno):
    """Ena risba grafa(); 1 enota ≈ 1 px."""
    n, H, zg, sp = len(v), 200, 30, 168
    zn = [x for x in v if x is not None]
    lo, hi = (min(0, min(zn)) if stolpci else min(zn)), max(max(zn), polno or max(zn), *([0] if stolpci else []))
    sp = 150 if stolpci and lo < 0 else sp   # napis pod negativnim stolpcem ne sme v oznake osi
    raz = (hi - lo) or 1
    rob = 26 if n <= 10 else 12
    x = lambda i: rob + (w - 2 * rob) * i / max(1, n - 1)  # noqa: E731
    if stolpci:
        x = lambda i: 6 + (w - 12) * (i + .5) / n  # noqa: E731
    y = lambda a: zg + (sp - zg - (0 if stolpci else 14)) * (1 - (a - lo) / raz)  # noqa: E731
    b = lambda i: barve[i] if isinstance(barve, (list, tuple)) else barve  # noqa: E731
    st = lambda a: f"{round(a, dec) + 0:.{dec}f}".replace(".", ",").replace("-", "−")  # noqa: E731  (+ 0: brez »−0«)
    t = lambda a, c, s, m=False, sid="middle": f'<text{" class=\"m\"" if m else ""} x="{a:.1f}" y="{c:.1f}" text-anchor="{sid}">{s}</text>'  # noqa: E731
    p = [f'<path d="M4 {y(0) if stolpci else sp:g}H{w - 4}" stroke="var(--mreza)"/>']
    p += [f'<path d="M{x(i):.1f} {zg - 8}V{sp}" stroke="var(--mreza)"/>' for i in meje]
    if zdaj is not None:
        p += [f'<path d="M{x(zdaj):.1f} {zg - 8}V{sp}" stroke="var(--muted)" stroke-dasharray="3 3"/>', t(max(x(zdaj), 16), 14, "zdaj")]
    if stolpci:
        for i, a in enumerate(v):
            if a is not None:
                s = min((w - 12) / n * .5, 46)
                p.append(f'<rect x="{x(i) - s / 2:.1f}" y="{min(y(a), y(0)):.1f}" width="{s:.1f}" height="{max(abs(y(0) - y(a)), 3):.1f}" rx="4" fill="var({b(i)})"/>')
    else:
        deli, d = [], []
        for i, a in enumerate(v):
            if a is None:
                deli.append(d)
                d = []
            else:
                d.append((x(i), y(a)))
        p += [f'<path d="M{"L".join(f"{a:.1f} {c:.1f}" for a, c in d)}" fill="none" stroke="var({b(0)})" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>' for d in (*deli, d) if len(d) > 1]
    for i, a in enumerate(v):
        sid = "start" if x(i) < 22 else "end" if x(i) > w - 22 else "middle"
        xx = min(max(x(i), 4), w - 4) if sid != "middle" else x(i)
        if i % vsaka == 0 and oznake[i]:
            p.append(t(xx, H - 12, oznake[i], False, sid))
        if a is not None and i % vsaka == 0:
            if not stolpci:
                p.append(f'<circle cx="{x(i):.1f}" cy="{y(a):.1f}" r="3.6" fill="var({b(i)})"/>')
            p.append(t(xx, y(a) + (17 if stolpci and a < 0 else -9), st(a) + (enota if n <= 10 and w > 400 or enota == "°" else ""), True, sid))
    return f'<svg viewBox="0 0 {w} {H}" class="ok-gr {razred}" role="img" aria-label="{aria}">{"".join(p)}</svg>'


def graf(oznake, vrednosti, enota="", stolpci=False, barve="--blue", aria="", dec=0, zdaj=None, vsaka=(1, 1), meje=(), polno=None):
    """Graf po dnevih ali urah (črta ali stolpci) v dveh risbah; izbere ju širina kartice. None v vrednostih prekine črto.

    `vsaka` = (na telefonu, na računalniku): na koliko točk stojita oznaka in vrednost. `zdaj` je indeks navpične črte,
    `polno` vrh osi (pri odstotkih 100, da 11 % ni videti kot poln stolpec)."""
    if sum(a is not None for a in vrednosti) < 2:
        return ""
    return "".join(_graf(w, r, oznake, vrednosti, enota, stolpci, barve, aria, dec, zdaj, k, meje, polno) for w, r, k in ((340, "ok-tel", vsaka[0]), (600, "ok-pc", vsaka[1])))


def zdaj_lj():
    """Krajevni čas brez pasu: gradnja teče v UTC, ure iz Open-Meteo pa so ljubljanske (z now() bi bila »zdaj« ura ali dve prezgodnja)."""
    import datetime
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("Europe/Ljubljana")).replace(tzinfo=None)


def telo(vsebina, razdelek="", ozko=False, znamka=None):
    """Glava in <main> za že sestavljeno vsebino. Stran, ki vrh() ne kliče sama, dobi vrh iz svojih drobtin in h1."""
    if "ok-vrh" not in vsebina:
        d = re.search(r'\s*<nav class="crumbs".*?</nav>', vsebina, re.S)
        n = re.search(r"\s*<h1[^>]*>(.*?)</h1>", vsebina, re.S)
        if not n:
            raise ValueError("okvir: stran nima <h1>, glava bi ostala brez neba")
        for m in filter(None, (d, n)):
            vsebina = vsebina.replace(m.group(0), "", 1)
        vsebina = vrh(d.group(0).strip() if d else "", n.group(1).strip()) + "\n" + vsebina.lstrip("\n")
    return f'{glava(razdelek, znamka)}\n<main id="main-content"{" class=\"ok-ozko\"" if ozko else ""}>\n{vsebina}\n</main>'
