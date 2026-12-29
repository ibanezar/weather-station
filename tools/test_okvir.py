#!/usr/bin/env python3
"""Skupni okvir podstrani (tools/okvir.py, okvir/) mora ostati isti kot naslovnica.

Zakaj: podstrani imajo svojo glavo. Če se razdelek na naslovnici preimenuje ali premakne, podstrani pa ne, ima stran dva
različna menija. Preverja: osem razdelkov in kapsulo proti index.html, zgrajene dele proti virom (okvir_build.mjs --preveri),
cilje povezav, berljivost besedila na nebu ob vsaki višini sonca, barve obeh tem in to, da stara podoba ostane nedotaknjena.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import okvir  # noqa: E402
from generate_seo_pages import page_shell  # noqa: E402

napake = []


def beri(f):
    with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
        return fh.read()


def ok(pogoj, sporocilo):
    if not pogoj:
        napake.append(sporocilo)


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def kontrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def mesaj(a, b, f):
    return "".join(f"{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * f):02x}" for i in (0, 2, 4))


# ── 1. glavni meni in kapsula ──
def meni_naslovnice(html):
    n = html[html.index('id="tab-nav">'):html.index('id="ticker-wrap"')]
    out = []
    for m in re.finditer(r'<button class="tab-btn(?P<dd> tab-dd-trigger)?[^"]*"[^>]*\bid="tab-(?:btn-(?P<a>[\w-]+)|dd-(?P<b>[\w-]+)-btn)"[^>]*>(?P<t>.*?)</button>'
                         r'|<button class="tab-btn[^>]*?id="tab-(?:btn-(?P<c>[\w-]+)|dd-(?P<d>[\w-]+)-btn)"[^>]*>(?P<u>.*?)</button>', n, re.S):
        g = m["a"] or m["b"] or m["c"] or m["d"]
        out.append((g, re.sub(r"<[^>]+>", "", m["t"] or m["u"]).strip()))
    return out


def preveri_meni(html, glavni):
    return [(g, t) for g, t, _ in glavni] == meni_naslovnice(html)


index = beri("index.html")
ok(len(meni_naslovnice(index)) == 8, f"na naslovnici pričakujem 8 razdelkov, našel {meni_naslovnice(index)}")
ok(preveri_meni(index, okvir.GLAVNI), f"glavni meni se razlikuje: naslovnica {meni_naslovnice(index)}, okvir.GLAVNI {[x[:2] for x in okvir.GLAVNI]}")
ok(not preveri_meni(index.replace(">MTR</button>", ">Model</button>", 1), okvir.GLAVNI), "test ne opazi preimenovanega razdelka")
ok(not preveri_meni(index, okvir.GLAVNI[1:]), "test ne opazi manjkajočega razdelka")

kap = index[index.index('class="tab-cap"'):index.index('id="tab-nav"')]
imena = [re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r"<button[^>]*>(.*?)</button>", kap, re.S)]
ok(imena == [t for _, t, _ in okvir.KAPSULA] + ["Vse"], f"kapsula na telefonu se razlikuje: naslovnica {imena}")

r = subprocess.run(["node", os.path.join(ROOT, "tools", "okvir_build.mjs"), "--preveri"], capture_output=True, text=True)
ok(r.returncode == 0, (r.stdout + r.stderr).strip())

# ── 2. cilji povezav ──
js = beri("okvir/okvir.js")
seznam = js[js.index("/* MENI:START */"):js.index("/* MENI:END */")]
cilji = set(re.findall(r'"(/(?:[#\w][^"]*)?)"', seznam)) | {h for *_, h in okvir.GLAVNI + okvir.KAPSULA} | {h for h, *_ in okvir.IZDELKI} | {s for *_, s in okvir.IZDELKI}
zavihki = set(re.findall(r'<div id="tab-([\w-]+)" class="tab-pane', index))
for c in sorted(cilji):
    if c.startswith("/#tab-"):
        ok(c[6:] in zavihki, f"{c}: tega zavihka na naslovnici ni")
    elif c.startswith("/") and c != "/":
        p = os.path.join(ROOT, c.lstrip("/"), "index.html" if c.endswith("/") else "")
        ok(os.path.exists(p.rstrip("/")), f"{c}: te strani ni")
app = beri("app.js")
ok("addEventListener('hashchange',_tabIzNaslova)" in app and re.search(r"init\(\);_tabIzNaslova\(\)", app), "app.js ne odpre zavihka iz naslova (/#tab-…), povezave v meniju podstrani ne delujejo")

# ── 3. nebo: besedilo ≥ 4,5 : 1, tudi čez najgostejši oblak ──
zacni, css = beri("okvir/zacni.js"), beri("okvir/okvir.css")
tabela = re.search(r"N='([0-9a-ftb]+)'", zacni)[1]
ok(len(tabela) == 86 * 19, f"tabela neba ima {len(tabela)} znakov")
alfa = float("0" + re.search(r"\.ok-vrh::after\{[^}]*opacity:calc\((\.\d+)\*", css)[1])
ok(alfa <= float(re.search(r"OBLAK = ([\d.]+)", beri("tools/okvir_build.mjs"))[1]), "oblaki v okvir.css so gostejši od vrednosti, s katero je izračunan kontrast (OBLAK)")
najmanj = 99
for i in range(0, len(tabela), 19):
    v = tabela[i:i + 19]
    ink = "0d231f" if v[18] == "t" else "ffffff"
    for c in (v[:6], v[6:12]):
        najmanj = min(najmanj, kontrast(ink, c), kontrast(ink, mesaj(c, "ffffff", alfa)))
ok(najmanj >= 4.5, f"besedilo na nebu ima samo {najmanj:.2f} : 1")

# ── 4. barve tem: besedilo, tiho besedilo in povezave na podlagi strani in kartice ──
osn = dict(re.findall(r"--([\w-]+):(#[0-9a-fA-F]{3,6})\b", css[css.index("html.okvir{"):css.index("html.okvir[data-theme=dark]{")]))
tem = {**osn, **dict(re.findall(r"--([\w-]+):(#[0-9a-fA-F]{3,6})\b", css[css.index("html.okvir[data-theme=dark]{"):css.index(".okvir body{")]))}
poln = lambda h: "".join(x * 2 for x in h[1:]) if len(h) == 4 else h[1:]  # noqa: E731
for ime, t in (("svetla", osn), ("temna", tem)):
    for b in ("text", "muted", "strong", "blue", "cyan", "purple", "green", "amber", "red", "c-accent"):
        for p in ("bg", "card-bg", "k1-bg", "c-surface"):
            k = kontrast(poln(t[b]), poln(t[p]))
            ok(k >= 4.5, f"{ime} tema: --{b} na --{p} ima {k:.2f} : 1")

# ── 5. HTML ──
vz = dict(title="T", desc="D", canonical="/x/", head_extras="", body_content='<nav class="crumbs"><a href="/">Meteorec</a></nav>\n<h1 class="page-title">Naslov</h1>\n<p>Besedilo.</p>')
staro, novo = page_shell(**vz), page_shell(**vz, okvir="okolje")
ok("okvir" not in staro and 'class="site-head"' in staro and '<html lang="sl">' in staro, "stran brez okvirja se je spremenila")
ok('<html lang="sl" class="okvir" data-theme="dark">' in novo and "site-head" not in novo and 'class="blob' not in novo, "stran z okvirjem nima nove glave")
ok(novo.count("<main") == 1 and novo.count("<h1") == 1 and "Preskoči na vsebino" in novo and novo.count("<p>Besedilo.</p>") == 1, "stran z okvirjem mora imeti en <main>, en h1, preskok in vso vsebino")
ok(novo.index("okvir/zacni.js") < novo.index("fonts/fonts.css") and not re.search(r"zacni\.js[^>]*(defer|async)", novo), "zacni.js mora teči pred slogi in brez defer/async (sicer stran utripne)")
ok('id="noga"' in novo, "»Vse« brez JS kaže na #noga, ki je ni")
ok(all(f'href="{h}"' in novo for *_, h in okvir.GLAVNI), "brez JS mora ostati osem povezav menija")
try:
    okvir.glava("vreme")
    ok(False, "neznan razdelek mora vreči napako")
except ValueError:
    pass
m = okvir.merilo([("1. prag", 310), ("2. prag", 420)], 500, "500", "m³/s")
ok(m.count("<u ") == 3 and "--p:99.0%" in m, "merilo: trije odseki, oznaka ostane na lestvici")

# stolpci negativnih vrednosti visijo od ničle: najhladnejše leto ima najdaljši stolpec (29. 12. 2026 je imelo najkrajšega)
vis = [float(x) for x in re.findall(r'<rect[^>]* height="([\d.]+)"', okvir._graf(600, "ok-pc", ["a", "b", "c"], [-8.8, -16.5, -10], "", True, "--blue", "", 1, None, 1, (), None))]
ok(len(vis) == 3 and vis[1] == max(vis) and vis[0] == min(vis), f"negativni stolpci: višine {vis}")

# ── 6. znamka MeteoGobar (razred `gobe`, okvir/gobe.css) ──
gcss = beri("okvir/gobe.css")
g = page_shell(**vz, okvir="okolje", znamka="gobe")
ok('class="okvir gobe"' in g and "/okvir/gobe.css" in g and re.search(r'class="ok-znak"[^>]*href="/gobarska-napoved/"', g) and "Meteo<em>Gobar</em>" in g,
   "gobarska stran nima svoje znamke (razred gobe, gobe.css, logotip s povezavo na /gobarska-napoved/)")
ok("gobe" not in re.sub(r"/gobarska-napoved/", "", novo.split("</head>")[0]), "znamka gobe je na strani, ki je ne zahteva")
zmes = {k: (float(d) / 100, h) for k, d, h in re.findall(r"--(g\d):color-mix\(in srgb,var\(--nb-c\d\) (\d+)%,#([0-9a-f]{6})\)", gcss)}
ok(set(zmes) == {"g0", "g1", "g2"}, f"zeleno nebo: našel sem samo {sorted(zmes)}")
galfa = float("0" + re.search(r"html\.gobe \.ok-vrh::after\{opacity:calc\((\.\d+)\*", gcss)[1])
gnajmanj = 99
for i in range(0, len(tabela), 19):
    for k, c in (("g0", tabela[i:i + 6]), ("g1", tabela[i + 6:i + 12])):
        nebo = mesaj(zmes[k][1], c, zmes[k][0])
        gnajmanj = min(gnajmanj, kontrast("ffffff", nebo), kontrast("ffffff", mesaj(nebo, "ffffff", galfa)))
ok(gnajmanj >= 4.5, f"belo besedilo na zelenem nebu ima samo {gnajmanj:.2f} : 1")
with open(os.path.join(ROOT, "tools", "generate_gobe_page.py"), encoding="utf-8") as fh:
    gsrc = fh.read()
raba = {"gi-" + x for x in re.findall(r': "([a-z]+)"', re.search(r"^IKONE = \{(.*?)\}", gsrc, re.S | re.M)[1])} | set(re.findall(r'class="?(gi-[a-z]+)', gsrc))
slike = set(re.findall(r"\.(gi-[a-z]+)\{--gi:", gcss))
ok(len(raba) > 10 and raba <= slike, f"ikone brez slike v gobe.css: {sorted(raba - slike)}")

for n in napake:
    print("✗", n)
print("okvir:", "v redu" if not napake else f"{len(napake)} napak", f"(najmanjši kontrast na nebu {najmanj:.2f} : 1, na zelenem {gnajmanj:.2f} : 1, {len(cilji)} povezav)")
sys.exit(1 if napake else 0)
