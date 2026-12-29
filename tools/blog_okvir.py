#!/usr/bin/env python3
"""Blog v skupnem okviru podstrani (tools/okvir.py): članek, seznam in strani tem.

Članke piše okoli 40 generatorjev, vsak s svojo kopijo stare glave. Namesto popravka vsakega posebej gre vsak članek na
koncu (wire_all) skozi `prevleci()`: stara glava → glava z menijem naslovnice, naslov na nebo, zapisane barve → barve, ki
sledijo temi. Besedila se ne dotakne. Funkcija je idempotentna, zato jo lahko poženeš kadarkoli.

Barve: grafi in okvirčki v člankih imajo barve zapisane za temno podlago. `barve()` vsako zavije v var(--x-<ključ>, <barva>):
v temni temi spremenljivke ni in velja izvirna barva, za svetlo jo stran izpiše v svojem <style> (izračun `svetla()`).

Poženi: python3 tools/blog_okvir.py [--write]"""
import glob
import html as _html
import math
import os
import re
import sys

import okvir
from asset_version import asset_href

ROOT = okvir.ROOT
SLOGI = ("fonts/fonts.css", "blog/blog.css", "okvir/okvir.css", "okvir/clanek.css")
MES = ["", "januarja", "februarja", "marca", "aprila", "maja", "junija", "julija", "avgusta", "septembra", "oktobra", "novembra", "decembra"]
B_OD, B_DO = "<style id=\"barve\">", "</style>"

# ── barve za svetlo temo ──────────────────────────────────────────────────────
_LIT = re.compile(r"(?<!url\()(?<!&)#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([\d.,\s%/]+\)")
_OVITA = re.compile(r"var\(--x-[0-9a-f-]+,\s*(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\))\)")
# znamke drugih (gumbi za deljenje) in senca: ostanejo, kot so
STALNE = {"25d366", "1877f2", "1466d8", "000000", "00bfae"}


def razcleni(c):
    """»#22d3ee« ali »rgba(34,211,238,.4)« → ((r, g, b), alfa)."""
    c = c.strip().lower()
    if c[0] == "#":
        h = c[1:]
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)), (round(int(h[6:8], 16) / 255, 3) if len(h) == 8 else 1.0)
    d = [x for x in re.split(r"[\s,/]+", c[c.index("(") + 1:-1].strip()) if x]
    a = d[3] if len(d) > 3 else "1"
    return tuple(int(round(float(x))) for x in d[:3]), (float(a[:-1]) / 100 if a.endswith("%") else float(a))


def kljuc(c):
    rgb, a = razcleni(c)
    return "%02x%02x%02x" % rgb + ("" if a >= 1 else f"-{round(a * 1000):d}")


def _oklab(rgb):
    r, g, b = ((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (v / 255 for v in rgb))
    l_, m, s = (x ** (1 / 3) for x in (.4122214708 * r + .5363325363 * g + .0514459929 * b, .2119034982 * r + .6806995451 * g + .1073969566 * b, .0883024619 * r + .2817188376 * g + .6299787005 * b))
    return .2104542553 * l_ + .793617785 * m - .0040720468 * s, 1.9779984951 * l_ - 2.428592205 * m + .4505937099 * s, .0259040371 * l_ + .7827717662 * m - .808675766 * s


def _rgb(L, a, b):
    l_, m, s = ((L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3)
    lin = (4.0767416621 * l_ - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l_ + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l_ - .7034186147 * m + 1.707614701 * s)
    return [12.92 * x if x <= .0031308 else 1.055 * max(x, 0) ** (1 / 2.4) - .055 for x in lin]


def _svetlost(rgb):
    r, g, b = ((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (v / 255 for v in rgb))
    return .2126 * r + .7152 * g + .0722 * b


def svetla(c):
    """Barva iste odtenčne smeri za belo podlago: sivine se obrnejo, žive barve potemnijo do kontrasta 4,6 : 1 na papirju in rahlo obarvanih podlagah, temne podlage postanejo svetle."""
    rgb, alfa = razcleni(c)
    L, a, b = _oklab(rgb)
    C = math.hypot(a, b)
    if C < .035 and L > .5:              # besedilo, črte mreže
        n = (15, 27, 21) if L > .985 else (28, 42, 34) if L > .9 else (79, 95, 85)
        if alfa < 1:                     # bela pri 5–20 % je mreža ali okvir
            return f"rgba(28,42,34,{min(1, round(alfa * 1.15, 3)):g})"
        return "#%02x%02x%02x" % n
    if L < .32:                          # temna podlaga ali obroba pike
        novi, C2 = min(.985, 1.2 - L), min(C, .02)
    else:
        novi, C2 = min(L, .56), C
    k = C2 / C if C else 0
    while True:
        out = _rgb(novi, a * k, b * k)
        while max(out) > 1.0005 or min(out) < -.0005:   # iz obsega sRGB: zmanjšaj nasičenost
            k *= .97
            out = _rgb(novi, a * k, b * k)
            if k < .02:
                break
        r8 = tuple(max(0, min(255, round(x * 255))) for x in out)
        if L < .32 or .8 / (_svetlost(r8) + .05) >= 4.6 or novi < .3:
            break
        novi -= .01
    return "#%02x%02x%02x" % r8 if alfa >= 1 else f"rgba({r8[0]},{r8[1]},{r8[2]},{alfa:g})"


def _ovij(besedilo, uporabljene):
    def z(m):
        k = kljuc(m.group(0))
        if k.split("-")[0] in STALNE:
            return m.group(0)
        uporabljene[k] = m.group(0)
        return f"var(--x-{k},{m.group(0)})"
    return _LIT.sub(z, besedilo)


def _najmanj12(t):
    """Nič pod 12 px (skill naslovnica-podoba). Enote v SVG (pravila s fill) ostanejo."""
    if re.search(r"(?<![-\w])fill\s*:", t):
        return t
    return re.sub(r"(font-size\s*:\s*)(0?\.\d+rem|\d+(?:\.\d+)?px)", lambda m: m.group(1) + ("12px" if float(m.group(2)[:-3 if m.group(2).endswith("rem") else -2]) * (16 if m.group(2).endswith("rem") else 1) < 12 else m.group(2)), t)


BELA = re.compile(r"((?<![-\w])color\s*:\s*)(#fff(?:fff)?|white)\b", re.I)


def _gumb(t):
    """Bel napis na živi barvi v isti izjavi: podlaga potemni v obeh temah, napis ostane bel."""
    p = re.search(r"(background(?:-color)?\s*:\s*)(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})(?=\s*[;}\"]|\s*$)", t)
    if not p or not BELA.search(t):
        return t, []
    L, a, b = _oklab(razcleni(p.group(2))[0])
    if L < .32 or math.hypot(a, b) < .035:
        return t, []
    return t.replace(p.group(0), p.group(1) + svetla(p.group(2))), [svetla(p.group(2)), BELA.search(t).group(2)]


POLNA = re.compile(r"(background(?:-color)?\s*:\s*)(#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgb\([^)]*\))(?=\s*[;\"]|\s*$)")
NAPIS = re.compile(r"(?<![-\w])color\s*:\s*(#[0-9a-fA-F]{3,6}|rgb\([^)]*\))")


def _celica(t):
    """Celica toplotne tabele ali odsek stolpca: barva podlage je podatek, zato je v obeh temah ista, napis pa ima boljši kontrast od obeh."""
    p, n = POLNA.search(t), NAPIS.search(t)
    if not p or not n:
        return None
    s = _svetlost(razcleni(p.group(2))[0])
    return t.replace(n.group(0), "color:" + ("#fff" if 1.05 / (s + .05) >= (s + .05) / .0545 else "#0a1020")), p.group(2)


def _izjave(t, u):
    t, pusti = _gumb(_najmanj12(t))
    for i, c in enumerate(pusti):
        t = t.replace(c, f"\1{i}\1")
    t = _pisave(re.sub(r"(:\s*)([^;{}]+)", lambda d: d.group(1) + _ovij(d.group(2), u), t))
    for i, c in enumerate(pusti):
        t = t.replace(f"\1{i}\1", c)
    return t


def _pisave(t):
    return re.sub(r"""(['"]?)(?:JetBrains Mono|Space Grotesk)\1\s*(?:,\s*(?:monospace|sans-serif))?""", "var(--pisava,Inter,sans-serif)", t)


def _slog(css, u):
    """Izjave v <style>; pravila za gumbe deljenja in prizore (razredi z lastno podlago) pusti."""
    def pravilo(m):
        if re.search(r"share-|-stage", m.group(1)):
            return m.group(0)
        return m.group(1) + "{" + _izjave(m.group(2), u) + "}"
    return re.sub(r"([^{}]*)\{([^{}]*)\}", pravilo, css)


def barve(h):
    """Zapisane barve v telesu članka zavije v spremenljivke in v glavo zapiše njihovo svetlo različico."""
    h = re.sub(re.escape(B_OD) + r".*?" + re.escape(B_DO) + r"\n?", "", h, flags=re.S)
    h = _OVITA.sub(r"\1", h)
    u = {}
    i = h.find("<body")
    glava, telo = h[:i], h[i:]
    glava = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + _slog(m.group(2), u) + m.group(3), glava, flags=re.S)
    skripte = []

    def spravi(m):
        skripte.append(m.group(0))
        return f"\0{len(skripte) - 1}\0"
    telo = re.sub(r"<script\b.*?</script>|<header class=\"ok-glava\">.*?</header>|<nav class=\"app-bottomnav\".*?</nav>|<footer.*?</footer>|<div class=\"share-bar\".*?</div>|<div class=\"[a-z]+-stage\".*?</svg>", spravi, telo, flags=re.S)
    telo = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + _slog(m.group(2), u) + m.group(3), telo, flags=re.S)

    podatkovne = {c[1] for c in map(_celica, re.findall(r'\sstyle="([^"]*)"', telo)) if c}

    def znacka(m):
        t = m.group(0)
        def st(x):
            c = _celica(x.group(2))
            if c:
                return x.group(1) + _pisave(_najmanj12(c[0])) + x.group(3)
            p = POLNA.search(x.group(2))
            if p and p.group(2) in podatkovne:   # legenda ob takih celicah mora imeti isto barvo
                return x.group(1) + x.group(2) + x.group(3)
            return x.group(1) + _izjave(x.group(2), u) + x.group(3)
        t = re.sub(r'(\sstyle=")([^"]*)(")', st, t)
        t = re.sub(r'(\sfont-family=")[^"]*(")', r"\1var(--pisava,Inter,sans-serif)\2", t)
        return re.sub(r'(\s(?:fill|stroke|stop-color|flood-color)=")([^"]*)(")', lambda x: x.group(1) + _ovij(x.group(2), u) + x.group(3), t)
    telo = re.sub(r"<[a-zA-Z][^<>]*>", znacka, telo)
    for s in skripte:
        if "new Chart" in s or "okBarva(" in s:   # Chart.js ne pozna var(): barve zamenja okvir/clanek.js, svetlo različico prebere iz iste tabele
            for c in _LIT.findall(s):
                if kljuc(c).split("-")[0] not in STALNE:
                    u[kljuc(c)] = c
    # skripte, ki same rišejo SVG, vpisujejo barve kot atribute: tam var() deluje. Prizori (-stage) so v obeh temah temni, zato ostanejo.
    if not any("-stage" in x[:40] for x in skripte):
        for n, s in enumerate(skripte):
            if s.startswith("<script") and "new Chart" not in s and "getContext" not in s and "ld+json" not in s:
                skripte[n] = re.sub(r"""(["'])((?:(?!\1)[^\\\n]){0,400}?)\1""", lambda m: m.group(1) + _ovij(m.group(2), u) + m.group(1) if "#" in m.group(2) or "rgba(" in m.group(2) else m.group(0), s)
    telo = re.sub(r"\0(\d+)\0", lambda m: skripte[int(m.group(1))], telo)
    if u:
        v = "".join(f"--x-{k}:{svetla(c)};" for k, c in sorted(u.items()))
        otok = ".ok-temno{" + ";".join(f"--x-{k}:initial" for k in sorted(u)) + "}" if "ok-temno" in telo else ""   # initial = velja zapisana barva
        glava = glava.replace("</head>", f"{B_OD}html.okvir:not([data-theme=dark]){{{v[:-1]}}}{otok}{B_DO}\n</head>", 1)
    return glava + telo


# ── ovoj strani ───────────────────────────────────────────────────────────────
def _vrh(h):
    """Drobtine, <h1> in .post-meta članka na nebo; znotraj <article>, da ostane naslov del članka."""
    m = re.search(r'\s*<nav class="crumbs".*?</nav>', h, re.S)
    nav = m.group(0).strip()
    h = h.replace(m.group(0), "", 1)
    a = re.search(r"<article\b[^>]*>", h)
    zac, tel = h[:a.end()], h[a.end():]
    # naslov v drobtinah je hkrati <h1>: ostane za bralnike in iskalnike, na zaslonu se ne ponovi
    nav = re.sub(r"›\s*([^<›]+?)\s*</nav>", r'<span class="ok-zd">› \1</span>\n</nav>', nav)
    zn = re.search(r'\s*<div class="stn-badge">(.*?)</div>', tel, re.S)
    if zn:
        tel = tel.replace(zn.group(0), "", 1)
    n = re.search(r"\s*<h1[^>]*>.*?</h1>", tel, re.S)
    tel = tel.replace(n.group(0), "", 1)
    mt = re.search(r'\s*<p class="post-meta">.*?</p>', tel, re.S)
    if mt:
        tel = tel.replace(mt.group(0), "", 1)
    if mt and "post-readtime" not in mt.group(0):
        golo = re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", tel[:tel.find("</article>")], flags=re.S)
        cas = max(1, round(len(golo.split()) / 200))
        meta = mt.group(0).strip()[:-4].rstrip() + f'<span class="post-readtime"> · {cas}\u00a0min branja</span></p>'
    else:
        meta = mt.group(0).strip() if mt else ""
    if len(re.findall(r"<h2\b", tel[:tel.find("</article>")])) >= 3:   # kazalo doda article-enhance.js; prostor zanj je v slogu že prej
        zac = re.sub(r"<article\b", "<article data-kazalo", zac)
    znak = re.sub(r"<span></span>\s*", "", zn.group(1)).strip() if zn else ""
    besede = re.sub(r"<[^>]+>", "", mt.group(0)).lower() if mt else ""
    znak = f'<p class="ok-vrsta">{znak}</p>\n' if znak and znak.lower() not in besede else ""   # vrsta članka je pogosto že v vrstici z datumom
    return (f'{zac}\n<div class="ok-vrh sam">\n{nav}\n{znak}{n.group(0).strip()}\n{meta}\n<div class="top-engage" id="top-engage"></div>\n</div>\n' + tel.lstrip("\n"))


def _skripte(h):
    """Barve, ki jih skripta članka vpiše v slog elementa, gredo skozi okBarva() (okvir/clanek.js), da sledijo temi."""
    def s(m):
        t = re.sub(r"(\.style\.(?:color|background|backgroundColor|borderColor)\s*=(?!=)\s*)(?!okBarva)([^;\n]+?)\s*;", r"\1okBarva(\2);", m.group(0))
        return re.sub(r"(\.style\.cssText\s*=\s*'color:)(#[0-9a-f]{6})", lambda x: f"{x.group(1)}var(--c-accent)", t)
    return re.sub(r"<script>.*?</script>", s, h, flags=re.S)


# posamezni članki: samo vloge, imena in prosojnost v skriptah, besedila ostanejo
POPRAVKI = (
    ("title.style.opacity = st.tone === 'on' ? '1' : '.55'", "title.style.opacity = st.tone === 'on' ? '1' : '.85'"),
    ("""border-color:'+cols[i]+';color:'+cols[i]+'">""", """border-color:'+okBarva(cols[i])+';color:'+okBarva(cols[i])+'">"""),
    ('id="pm-daybar" role="tablist"', 'id="pm-daybar" role="group"'),
    ("""preserveAspectRatio="xMidYMid meet" role="img">'""", """preserveAspectRatio="xMidYMid meet" role="group" aria-label="Graf po dnevih ali letih">'"""),
    ("""        'aria-label="' + ""","""        'role="img" aria-label="' + """),
    ('<span class="ei-seg-b" ', '<span class="ei-seg-b" role="img" '),
    *((f'data-r="{r}" tabindex="0" role="img">', f'data-r="{r}" tabindex="0" role="img" aria-label="{i}">') for r, i in (("n4", "Niño 4"), ("n34", "Niño 3.4"), ("n3", "Niño 3"), ("n12", "Niño 1+2"))),
    ("tip.setAttribute('role','tooltip');", "tip.setAttribute('aria-hidden','true');"),
    ("role:'img','aria-label':'Ura za ur", "role:'group','aria-label':'Ura za ur"), ("role:'img','aria-label':'Zemljevid", "role:'group','aria-label':'Zemljevid"),
)


OPIS = re.compile(r"\b[Bb]el[aio]\w* (?:črt|oznak|krog)\w*|\(belo\)|\b[Ss]vetl(?:i|ejši) (?:pas|del)\b")


def _temni_otoki(h):
    """Graf, ki ga besedilo opiše z belo ali svetlejšo barvo (»bela črta«, »sneži (belo)«), ostane temen v obeh temah, sicer opis ne drži."""
    def f(m):
        return re.sub(r'class="', 'class="ok-temno ', m.group(1), count=1) + m.group(2) if OPIS.search(re.sub(r"<[^>]+>", "", m.group(2))) else m.group(0)
    h = re.sub(r'(<figure class="[^"]*"[^>]*>)(.*?</figure>)', f, h, flags=re.S)
    return re.sub(r'(<div class="chart-card[^"]*"[^>]*>)((?:(?!<div class="chart-card|<figure|<h2).)*)', f, h, flags=re.S)


def _dolge(h):
    """Vrednost kartice z dolgo besedo (»najhladnejši«) dobi manjšo pisavo, da se beseda ne prelomi."""
    return re.sub(r'(<div class="(?:ms-val|sc-val)[^"]*)("[^>]*>)([^<]*[^\W\d_]{9,}[^<]*<)', r"\1 dolga\2\3", h)


def _popravki(h):
    for a, b in POPRAVKI:
        h = h.replace(a, b)
    # graf z elementi, ki jih doseže tipkovnica, ni ena sama slika
    return re.sub(r'(<svg\b[^>]*) role="img"([^>]*>)(?=(?:(?!</svg>).)*tabindex="0")', r'\1 role="group"\2', h, flags=re.S)


def _tabele(h):
    """Vsaka tabela se na ozkem zaslonu pomika v svojem ovoju in je dosegljiva s tipkovnico."""
    kosi, i = [], 0
    for m in re.finditer(r"<table\b.*?</table>", h, re.S):
        prej = h[i:m.start()]
        nasl = re.findall(r"<h[23][^>]*>(.*?)</h[23]>", h[:m.start()], re.S)
        ime = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", nasl[-1])).strip().replace('"', "&quot;") if nasl else "podatki"
        opis = f'tabindex="0" role="region" aria-label="Tabela: {ime}"'
        ovoj = re.search(r"<div([^>]*)>(\s*)$", prej)
        if ovoj:
            if "tabindex" not in ovoj.group(1) or "aria-label" not in ovoj.group(1):
                atr = re.sub(r'\s*tabindex="0"', "", ovoj.group(1))
                prej = prej[:ovoj.start()] + f"<div{atr} {opis}>" + ovoj.group(2)
            kosi += [prej, m.group(0)]
        else:
            kosi += [prej, f'<div class="ok-tab" {opis}>', m.group(0), "</div>"]
        i = m.end()
    h = "".join(kosi) + h[i:]
    # drsni ovoji grafov (npr. .pad-scroll) imajo isto dolžnost: tipkovnica in ime
    h = re.sub(r'<div (style="overflow-x:auto[^"]*")>', r'<div \1 tabindex="0" role="region" aria-label="Graf, pomik vstran">', h)
    return re.sub(r'<div class="([a-z]+-scroll(?: wide)?)">', r'<div class="\1" tabindex="0" role="region" aria-label="Graf, pomik vstran">', h)


def prevleci(h):
    """Stran bloga v okvir. Že pretvorjeni samo osveži barve (npr. po vstavljenem bloku)."""
    if 'http-equiv="refresh"' in h.lower() or "<body" not in h:
        return h
    if 'class="okvir' not in h[:h.find("<head")]:
        h = re.sub(r"<html[^>]*>", okvir.HTML_TAG, h, count=1)
        h = re.sub(r'[ \t]*<link[^>]+href="[^"]*(?:fonts|blog|vreme)\.css[^"]*"[^>]*>\n?', "", h)
        k = h.find("<style") if 0 <= h.find("<style") < h.find("</head>") else h.find("</head>")
        h = h[:k] + okvir.v_glavi(slogi=SLOGI) + "\n" + h[k:]
        h = re.sub(r'<div id="bg".*?</div></div>\s*', "", h, count=1, flags=re.S)
        if "<article" in h:
            h = _skripte(_dolge(_temni_otoki(_popravki(_tabele(_vrh(h))))))
            h = h.replace('<div class="wrap">', '<div class="wrap ok-blog">', 1)
        h = re.sub(r'[ \t]*<header class="site-head">.*?</header>', lambda _: okvir.glava(""), h, count=1, flags=re.S)
        h = h.replace('<footer class="site-foot">', '<footer class="site-foot" id="noga">', 1)
        if 'class="app-bottomnav"' not in h:
            from generate_seo_pages import app_bottomnav
            h = h.replace("</body>", app_bottomnav("blog") + "\n</body>", 1)
        if "<article" in h and "article-enhance.js" not in h:   # kazalo in čas branja je imela le večina člankov
            h = re.sub(r'(<script[^>]+src="[^"]*(?:likes|share-bar)\.js)', lambda m: f'<script src="{asset_href("blog/article-enhance.js")}" defer></script>\n' + m.group(1), h, count=1)
        h = h.replace("</body>", okvir.skripta() + "\n</body>", 1)
        if "new Chart" in h or "okBarva(" in h:
            p = re.search(r"<script(?:[^>]+chart\.umd|>(?:(?!</script>).)*(?:okBarva\(|new Chart|chart\.umd))", h, re.S)
            h = h[:p.start()] + f'<script src="{asset_href("okvir/clanek.js")}"></script>\n' + h[p.start():]
    return barve(h)


# ── kartica članka na seznamu ─────────────────────────────────────────────────
# prva tema, ki se ujema z začetkom oznake, določi ikono; samo okras, zato je skrita bralnikom
TEME = (("rekord", "trophy", "--amber"), ("poplav", "waves", "--blue"), ("vodostaj", "waves", "--blue"), ("gob", "sprout", "--green"), ("jurc", "sprout", "--green"),
        ("sneg", "snowflake", "--cyan"), ("zled", "snowflake", "--cyan"), ("poledic", "snowflake", "--cyan"), ("zmrzal", "snowflake", "--cyan"), ("slan", "snowflake", "--cyan"), ("mraz", "thermometer", "--cyan"),
        ("megl", "cloud-fog", "--muted"), ("inverzij", "cloud-fog", "--muted"), ("neviht", "cloud-lightning", "--purple"), ("toca", "cloud-lightning", "--purple"),
        ("susa", "sun", "--amber"), ("vrocin", "sun", "--amber"), ("dez", "cloud-rain", "--blue"), ("padavin", "cloud-rain", "--blue"), ("naliv", "cloud-rain", "--blue"),
        ("veter", "wind", "--cyan"), ("test-napovedi", "target", "--c-accent"), ("napoved", "target", "--c-accent"), ("nebo", "moon", "--purple"), ("lun", "moon", "--purple"),
        ("povzet", "chart-column", "--blue"), ("podneb", "trending-up", "--red"), ("klim", "trending-up", "--red"), ("temperatur", "thermometer", "--red"))


def _brez(s):
    return str(s).lower().translate(str.maketrans("čšžćđ ", "cszcd-"))


def tema(p):
    t = [_brez(x) for x in [*p.get("tags", []), *p["slug"].split("-")]]
    for zac, ik, b in TEME:
        if any(x.startswith(zac) for x in t):
            return ik, b
    return "cloud-sun", "--blue"


def fotografija(slug):
    """Izrez prve prave fotografije članka (480 × 360) v og/t/; None, če je članek nima. OG slika ima besedilo, ki se v izrezu odreže."""
    for ime in (f"og/thumb/{slug}.jpg", f"og/t/f-{slug}.webp"):
        if os.path.exists(os.path.join(ROOT, ime)):
            return "/" + ime
    pot = os.path.join(ROOT, "blog", slug + ".html")
    if not os.path.exists(pot):
        return None
    with open(pot, encoding="utf-8") as f:
        s = f.read()
    a = s[s.find("<article"):s.find("</article>")]
    for src in re.findall(r'<img[^>]*\ssrc="(/[^"?]+\.(?:jpe?g|webp|png))', a):
        vir = os.path.join(ROOT, src.lstrip("/"))
        if not os.path.exists(vir) or "/og/" in src or "logo" in src:
            continue
        try:
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(vir)).convert("RGB")
            if min(im.size) < 240:
                continue
            os.makedirs(os.path.join(ROOT, "og", "t"), exist_ok=True)
            ImageOps.fit(im, (480, 360), Image.LANCZOS, centering=(.5, .42)).save(os.path.join(ROOT, "og", "t", f"f-{slug}.webp"), "WEBP", quality=74, method=6)
            return f"/og/t/f-{slug}.webp"
        except Exception:
            return None
    return None


def datum(iso, leto=True):
    y, m, d = iso[:10].split("-")
    return f"{int(d)}. {MES[int(m)]}{' ' + y if leto else ''}"


def kartica(p, i=1, h="h2"):
    """<li> s kartico članka; razredi (post-card, date, h2) ostanejo, ker jih bere blog/list-enhance.js."""
    foto = fotografija(p["slug"])
    if foto:
        nal = 'loading="eager" fetchpriority="high"' if i == 0 else 'loading="lazy"'
        slika = f'<img class="post-thumb" src="{foto}" alt="" width="480" height="360" {nal}>'
    else:
        ik, b = tema(p)
        slika = f'<span class="post-thumb ikona" style="--a:var({b})" aria-hidden="true">{okvir.ikona(ik)}</span>'
    pos = p.get("updated")
    cas = datum(p["date"]) + (f' <span class="post-updated">· posodobljeno {datum(pos, pos[:4] != p["date"][:4])}</span>' if pos and pos != p["date"] else "")
    e = lambda t: _html.escape(_html.unescape(t), quote=False)  # noqa: E731
    return (f'    <li>\n      <a class="post-card" href="/blog/{p["slug"]}.html">\n        {slika}\n        <div class="post-card-body">\n'
            f'          <div class="date">{cas}</div>\n          <{h}>{e(p["title"])}</{h}>\n          <p>{e(p["summary"])}</p>\n        </div>\n      </a>\n    </li>')


def seznam(posts, h="h2"):
    return '<ul class="post-list">\n' + "\n".join(kartica(p, i, h) for i, p in enumerate(posts)) + "\n  </ul>"


ISKANJE = """<form class="blog-filter" role="search" action="/blog/">
    <div class="bf-search">{ik}<input type="search" id="bf-input" name="q" placeholder="Išči po člankih" aria-label="Išči po člankih" autocomplete="off" enterkeyhint="search"></div>
    <label class="bf-sort" style="visibility:hidden"><span>Razvrsti</span> <select id="bf-sort"><option value="new">najnovejše</option><option value="rating">najbolje ocenjeno</option><option value="comments">največ komentarjev</option><option value="likes">največ všečkov</option></select></label>
  </form>"""


# oznake, ki veljajo za skoraj vsak članek ali povedo samo čas: v seznamu vseh tem ostanejo, med najpogostejše ne sodijo
SPLOSNE = {"ireica1", "zgornja-savinjska-dolina", "savinjska-dolina", "savinja", "recica-ob-savinji", "recica", "analiza", "podatki", "slovenija", "napoved", *map(_brez, "januar februar marec april maj junij julij avgust september oktober november december".split())}


def _tema_li(t):
    slug, ime, n = t
    return f'<a class="bf-tag" href="/blog/tema/{slug}/">{ime} <span class="bf-count">{n}</span></a>'


def stran_seznama(h, posts, teme):
    """Vsebina /blog/ znotraj <main>: naslov na nebu, iskanje, teme kot povezave in vsi članki v HTML. `teme` [(slug, ime, število)]."""
    pog = [t for t in sorted(teme, key=lambda t: (-t[2], t[1])) if t[0] not in SPLOSNE and not t[0].isdigit()][:12]
    uvod = re.search(r'<p class="page-intro[^"]*">(.*?)</p>', h, re.S).group(1)
    telo = f"""<main id="main-content">
  <div class="ok-vrh sam">
  <nav class="crumbs" aria-label="Drobtine"><a href="/">Meteorec</a> › Blog</nav>
  <h1 class="page-title">Blog</h1>
  <p class="page-intro ok-odg">{uvod}</p>
  </div>
  {ISKANJE.format(ik=okvir.ikona("search"))}
  <nav class="bf-tags" aria-label="Najpogostejše teme">{"".join(map(_tema_li, pog))}<a class="bf-tag" href="#teme">Vse teme <span class="bf-count">{len(teme)}</span></a></nav>
  <p class="bf-empty" id="bf-empty" hidden>Ni zadetkov. Poskusite s krajšo besedo.</p>
  {seznam(posts)}
  <section class="bf-vse"><h2 id="teme">Vse teme</h2><p>{"".join(map(_tema_li, sorted(teme, key=lambda t: _brez(t[1]))))}</p></section>
  </main>"""
    return prevleci(re.sub(r'<main id="main-content"[^>]*>.*?</main>', lambda _: telo, h, count=1, flags=re.S))


def main():
    import subprocess
    n = 0
    dat = [f for f in subprocess.check_output(["git", "ls-files", "blog/*.html"], cwd=ROOT).decode().split("\n") if f] or glob.glob("blog/**/*.html", recursive=True)
    for f in dat:
        pot = os.path.join(ROOT, f)
        with open(pot, encoding="utf-8", newline="") as d:
            star = d.read()
        nov = prevleci(star)
        if nov != star:
            n += 1
            if "--write" in sys.argv:
                with open(pot, "w", encoding="utf-8", newline="") as d:
                    d.write(nov)
    print(f"{'pretvorjenih' if '--write' in sys.argv else 'za pretvorbo'}: {n} od {len(dat)}")


if __name__ == "__main__":
    main()
