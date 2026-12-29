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
ZNAMKE = {"gobe": ("/gobarska-napoved/", "MeteoGobar", "Meteo<em>Gobar</em>", "/gobarska-napoved/logo-gobar.svg", "okvir/gobe.css")}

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


def v_glavi(znamka=None):
    """Vrstice za <head>: tema in nebo pred prvim izrisom, nato slogi. Skripta namenoma ni `defer` (sicer stran utripne)."""
    # pisavi kot na naslovnici: brez prednaložitve se gumbi in stavek ob njenem prihodu prelomijo na novo (CLS do 0,10 pri 1280 px)
    pisavi = "".join(f'<link rel="preload" href="/fonts/Inter-{x}-normal-400.woff2" as="font" type="font/woff2" crossorigin>\n' for x in ("latin", "sl"))
    return f'<script src="{asset_href("okvir/zacni.js")}"></script>\n' + pisavi + css_links("fonts/fonts.css", "blog/blog.css", "vreme/vreme.css", "okvir/okvir.css", *([ZNAMKE[znamka][4]] if znamka else []))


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


def vrh(drobtine, naslov, velika=None, cipi=(), odgovor="", merilo=""):
    """Vrh strani na nebu. `drobtine` je HTML iz crumbs_html(), `odgovor` HTML enega stavka, `velika` (vrednost, enota).

    Brez `velika` je vrh samo naslov (besedilne strani); z njo za njim sledijo kartice."""
    if not velika:
        return f'<div class="ok-vrh sam">\n{drobtine}\n<h1>{naslov}</h1>\n{f"<p class=\"ok-odg\">{odgovor}</p>" if odgovor else ""}</div>'
    desno = f'{f"<p class=\"ok-odg\">{odgovor}</p>" if odgovor else ""}{merilo}'
    return vrh_dela(drobtine, naslov, velika_html(velika, cipi), desno)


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

    `barve` so stopnje --s0 … --s3 po odsekih od leve; kjer je več bolje (gobarski indeks), se obrnejo."""
    top = vrh_ or meje[-1][1] * 1.15
    rob = [0] + [v for _, v in meje] + [top]
    os_ = "".join(f'<u style="--b:var(--s{barve[min(i, len(barve) - 1)]});width:{100 * (b - a) / top:.1f}%"></u>' for i, (a, b) in enumerate(zip(rob, rob[1:])))
    st = lambda v: f"{v:g}".replace(".", ",")  # noqa: E731
    oz = "".join(f'<span style="--p:{100 * v / top:.1f}%">{ime}<em>{st(v)}{" " + enota if enota and i == len(meje) - 1 else ""}</em></span>' for i, (ime, v) in enumerate(meje))
    p = max(1, min(99, 100 * zdaj / top))
    return (f'<div class="ok-mer"><div class="ok-mer-os" aria-hidden="true">{os_}<b style="--p:{p:.1f}%"></b></div>'
            f'<div class="ok-mer-oz"><span>zdaj<em>{zdaj_txt}</em></span>{oz}</div></div>')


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
