#!/usr/bin/env python3
"""
tools/seo_smart_routine.py — Pametna SEO rutina za meteorec.si

Ustvari/posodobi:
  /klima/index.html        — Klimatološki povzetek (cilja "klima Rečica ob Savinji")
  /padavine/index.html     — Klimatologija padavin (cilja "padavine Rečica ob Savinji")
  /temperatura/index.html  — Klimatologija temperature (cilja "temperatura Rečica ob Savinji")
  /teden/index.html        — Zadnjih 7 dni (osveži vsak ponedeljek)
  /novosti/{slug}.html     — Strani za rekorde in sezonska prva (generirano enkrat)
  sitemap-seo.xml          — Sitemap za vse hub in event strani
  Obvesti IndexNow za vse nove/spremenjene strani

Zaženi:
  python3 tools/seo_smart_routine.py [--force-events]
"""
import json, os, sys, datetime, calendar, statistics as st, argparse, urllib.request
from collections import defaultdict
from generate_monthly_post import seo_title, PLACE_SAMEAS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asset_version import css_links
from landmarks import add_landmarks
import okvir
from strani_okvir import prevleci
CSS_LINKS = css_links('fonts/fonts.css', 'blog/blog.css', 'vreme/vreme.css')
SITE = "https://meteorec.si"
LAT, LON, ELEV = 46.325779, 14.921137, 366
TODAY = datetime.date.today()
INDEXNOW_KEY = "d4e7a1b3c9f2e5d8a0b6c3f7e2d1a4b9"
# Entity-linking za Place-shemo -- register je v generate_monthly_post.py.
RECICA_SAMEAS = PLACE_SAMEAS["Rečica ob Savinji"]
RECICA_SAMEAS_JSON = json.dumps(RECICA_SAMEAS, ensure_ascii=False)

MES_NOM = {1:"januar",2:"februar",3:"marec",4:"april",5:"maj",6:"junij",
           7:"julij",8:"avgust",9:"september",10:"oktober",11:"november",12:"december"}
MES_GEN = {1:"januarja",2:"februarja",3:"marca",4:"aprila",5:"maja",6:"junija",
           7:"julija",8:"avgusta",9:"septembra",10:"oktobra",11:"novembra",12:"decembra"}
MES_LOC = {1:"januarju",2:"februarju",3:"marcu",4:"aprilu",5:"maju",6:"juniju",
           7:"juliju",8:"avgustu",9:"septembru",10:"oktobru",11:"novembru",12:"decembru"}

# ── HTML gradniki (enaki vzorci kot generate_seo_pages.py) ─────────────────

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-LE8PJ1HR8B"></script>\n'
      '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
      "gtag('js',new Date());gtag('config','G-LE8PJ1HR8B');</script>")

GTM_HEAD = ("<!-- Google Tag Manager -->\n"
            "<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':"
            "new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],"
            "j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src="
            "'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
            "})(window,document,'script','dataLayer','GTM-N2B38HHG');</script>\n"
            "<!-- End Google Tag Manager -->")
GTM_BODY = ('<!-- Google Tag Manager (noscript) -->\n'
            '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-N2B38HHG"\n'
            'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n'
            '<!-- End Google Tag Manager (noscript) -->')

BLOBS = ('<div id="bg" aria-hidden="true">'
         '<div class="blob b1"></div><div class="blob b2"></div>'
         '<div class="blob b3"></div><div class="blob b4"></div>'
         '<div class="blob b5"></div></div>')

HEADER = '''  <header class="site-head">
    <a class="brand" href="/">
      <img class="brand-logo" src="/logo.svg" alt="" width="42" height="42">
      <span class="brand-name">Meteo<em>rec</em></span>
    </a>
    <nav class="site-nav">
      <a href="/">Vreme v živo</a>
      <a href="/blog/">Blog</a>
      <a href="/vreme/">Arhiv</a>
    </nav>
  </header>'''


# Mobile fixed bottom tab bar — same markup as index.html's / generate_seo_pages.py's,
# kept in sync by hand (see blog/blog.css, which this shell also loads).
def app_bottomnav(active=None):
    def a(key, href, icon, label):
        cls = ' class="active"' if key == active else ''
        return f'<a href="{href}"{cls}><span class="ic">{icon}</span>{label}</a>'
    ic_home = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M4 11 12 4l8 7v7a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1v-7Z" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>'
    ic_klima = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M13 4.5a1.5 1.5 0 0 0-3 0v9.6a3.5 3.5 0 1 0 3 0V4.5Z" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><circle cx="11.5" cy="17.5" r="1.3" fill="currentColor"/></svg>'
    ic_rekord = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M7 4h10v4a5 5 0 0 1-5 5 5 5 0 0 1-5-5V4Z" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M5 5H3v2a3 3 0 0 0 3 3M19 5h2v2a3 3 0 0 1-3 3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><path d="M10 13.5v2.5h4v-2.5M8.5 20h7l-1-2.5h-5L8.5 20Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>'
    ic_trend = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M4 16.5 10 10l3.5 3.5L20 6.5" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M14.5 6.5H20v5.5" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ic_blog = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H17a2 2 0 0 1 2 2v14.5a.5.5 0 0 1-.7.46L15 18.5H6.5A1.5 1.5 0 0 1 5 17V4.5Z" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><line x1="8" y1="8" x2="15" y2="8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><line x1="8" y1="11.5" x2="13" y2="11.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>'
    ic_arhiv = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="3.5" y="5" width="17" height="4" rx="1" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.6"/><path d="M4.5 9.5V18a1.5 1.5 0 0 0 1.5 1.5h12a1.5 1.5 0 0 0 1.5-1.5V9.5" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><line x1="10" y1="13" x2="14" y2="13" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
    ic_info = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="12" r="8.25" fill="currentColor" fill-opacity=".12" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="8.3" r="1" fill="currentColor"/><line x1="12" y1="11" x2="12" y2="16.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
    # Was a raw 🍄 emoji, the only one of 7 icons here not built as an SVG —
    # same fix as index.html's own nav and generate_seo_pages.py's copy of
    # this function. Routed through a() like its siblings.
    ic_gobe = '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M4 11.5C4 7.36 7.58 4 12 4s8 3.36 8 7.5c0 .83-.9 1.5-2 1.5H6c-1.1 0-2-.67-2-1.5Z" fill="currentColor" fill-opacity=".15" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9.5 13v3.7a2.5 2.5 0 0 0 5 0V13" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    items = (
        a('domov', '/', ic_home, 'Domov')
        + a('klima', '/klima/', ic_klima, 'Klima')
        + a('rekord', '/rekord/', ic_rekord, 'Rekordi')
        + a('trendi', '/trendi/', ic_trend, 'Trendi')
        + a('blog', '/blog/', ic_blog, 'Blog')
        + a('arhiv', '/vreme/', ic_arhiv, 'Arhiv')
        + a('gobe', '/gobarska-napoved/', ic_gobe, 'Gobe')
        + a('o-postaji', '/o-postaji.html', ic_info, 'O postaji')
    )
    return f'<nav class="app-bottomnav" aria-label="Glavna navigacija">{items}</nav>'

def _active_tab_for(canonical):
    if canonical == '/klima/':
        return 'klima'
    if canonical.startswith('/novosti/'):
        return None
    return 'arhiv'

HUB_CSS = '''<style>
.hub-intro{color:var(--muted);font-size:.97rem;line-height:1.7;margin-bottom:1.8rem}
.hub-intro a{color:var(--cyan);text-decoration:none}
.hub-intro a:hover{text-decoration:underline}
.hub-table{width:100%;border-collapse:collapse;font-size:.9rem;margin:1.2rem 0 2rem}
.hub-table th{font-size:.72rem;text-transform:uppercase;letter-spacing:.07em;
  color:var(--muted);font-family:'JetBrains Mono',monospace;padding:.55rem .7rem;
  border-bottom:1px solid var(--card-border);text-align:right;white-space:nowrap}
.hub-table th:first-child{text-align:left}
.hub-table td{padding:.5rem .7rem;border-bottom:1px solid rgba(255,255,255,.04);
  text-align:right;color:var(--text)}
.hub-table td:first-child{text-align:left;font-weight:600;color:#fff}
.hub-table tr:hover td{background:var(--card-bg)}
.hub-table .cold{color:#93c5fd}.hub-table .hot{color:var(--amber)}
.hub-table .rain{color:#60a5fa}.hub-table .muted{color:var(--muted);font-size:.85rem}
.hub-table a{color:var(--cyan);text-decoration:none;font-family:'JetBrains Mono',monospace;font-size:.82rem}
.hub-table a:hover{text-decoration:underline}
.hub-section{margin:2.4rem 0}
.hub-section h2{font-family:'Space Grotesk',sans-serif;font-size:1.25rem;
  font-weight:800;color:#fff;margin:0 0 .8rem}
.hub-section h3{font-size:1rem;font-weight:700;color:var(--cyan);margin:1.5rem 0 .4rem}
.bar-chart{margin:1rem 0 2rem}
.bar-row{display:flex;align-items:center;gap:.7rem;margin:.25rem 0}
.bar-row .br-label{font-family:'JetBrains Mono',monospace;font-size:.8rem;
  color:var(--muted);min-width:52px;text-align:right}
.bar-row .br-fill{height:11px;border-radius:4px;background:var(--cyan);
  min-width:2px;transition:width .3s}
.bar-row .br-fill.rain-fill{background:#60a5fa}
.bar-row .br-fill.frost-fill{background:#93c5fd}
.bar-row .br-fill.hot-fill{background:var(--amber)}
.bar-row .br-val{font-size:.88rem;color:#fff;font-weight:600}
.bar-row .br-sub{font-size:.78rem;color:var(--muted);margin-left:.2rem}
.novosti-card{display:block;text-decoration:none;color:inherit;
  background:var(--card-bg);border:1px solid var(--card-border);border-radius:14px;
  padding:.9rem 1.2rem;margin:.5rem 0;
  transition:border-color .2s;
  -webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px)}
.novosti-card:hover{border-color:rgba(34,211,238,.45)}
.novosti-card .nc-title{font-weight:700;color:#fff;font-size:.97rem;margin-bottom:.25rem}
.novosti-card .nc-meta{font-size:.78rem;color:var(--muted);font-family:'JetBrains Mono',monospace}
.event-hero{background:var(--card-bg);border:1px solid var(--card-border);
  border-radius:16px;padding:1.4rem 1.6rem;margin:1.4rem 0 2rem;
  -webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px)}
.event-hero .ev-label{font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;
  color:var(--muted);font-family:'JetBrains Mono',monospace;margin-bottom:.4rem}
.event-hero .ev-value{font-family:'Space Grotesk',sans-serif;font-weight:900;
  font-size:3rem;line-height:1;color:#fff;margin-bottom:.3rem}
.event-hero .ev-value.cold{color:#93c5fd}
.event-hero .ev-value.hot{color:var(--amber)}
.event-hero .ev-value.rain{color:#60a5fa}
.event-hero .ev-date{font-size:.88rem;color:var(--muted)}
.back-link{display:inline-block;margin-top:2rem;color:var(--cyan);text-decoration:none;
  font-size:.9rem;font-weight:600}
.back-link:hover{text-decoration:underline}
</style>'''


def num(x, d=1):
    if x is None:
        return "—"
    return f"{x:.{d}f}".replace(".", ",")

def fmtd(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{d}. {MES_GEN[m]} {y}"

def fmtd_short(iso):
    """D. Mes. YYYY"""
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{d}. {MES_NOM[m][:3]}. {y}"

def crumbs_html(crumbs):
    parts = []
    for i, (name, url) in enumerate(crumbs):
        if url and i < len(crumbs) - 1:
            parts.append(f'<a href="{url}">{name}</a>')
        else:
            parts.append(f'<span aria-current="page">{name}</span>')
    return ('  <nav class="crumbs" aria-label="Drobtine">\n    '
            + " › ".join(parts) + "\n  </nav>")

def crumbs_schema(crumbs):
    items = []
    for i, (name, url) in enumerate(crumbs):
        item = (f'{{"@type":"ListItem","position":{i+1},"name":{json.dumps(name)}'
                + (f',"item":"{SITE}{url}"' if url else "") + "}")
        items.append(item)
    return ('<script type="application/ld+json">\n'
            '{"@context":"https://schema.org","@type":"BreadcrumbList",'
            '"itemListElement":[' + ",".join(items) + "]}\n</script>")

def webpage_schema(url, title, desc, date_mod=None):
    full = f"{SITE}{url}"
    s = (f'{{"@context":"https://schema.org","@type":"WebPage",'
         f'"@id":{json.dumps(full)},"name":{json.dumps(title)},'
         f'"description":{json.dumps(desc)},"url":{json.dumps(full)},'
         f'"inLanguage":"sl","isPartOf":{{"@id":"{SITE}/#website"}},'
         f'"about":{{"@type":"Place","name":"Rečica ob Savinji","sameAs":{RECICA_SAMEAS_JSON},'
         f'"geo":{{"@type":"GeoCoordinates","latitude":{LAT},"longitude":{LON},"elevation":{ELEV}}}}}')
    if date_mod:
        s += f',"dateModified":{json.dumps(date_mod)}'
    s += "}"
    return f"<script type=\"application/ld+json\">\n{s}\n</script>"

def faq_schema(qa):
    items = []
    for q, a in qa:
        items.append(
            '{"@type":"Question","name":' + json.dumps(q) +
            ',"acceptedAnswer":{"@type":"Answer","text":' + json.dumps(okvir.minus(a)) + "}}"   # isto besedilo kot na strani (pravi minus)
        )
    return ('<script type="application/ld+json">\n'
            '{"@context":"https://schema.org","@type":"FAQPage",'
            '"inLanguage":"sl","mainEntity":[' + ",".join(items) + "]}\n</script>")

def jd(v):
    """json.dumps with readable Slovenian characters."""
    return json.dumps(v, ensure_ascii=False)

def dataset_schema(url, name, desc, keywords):
    full = f"{SITE}{url}"
    return (f'<script type="application/ld+json">\n'
            f'{{"@context":"https://schema.org","@type":"Dataset",'
            f'"@id":"{full}#dataset","name":{jd(name)},'
            f'"description":{jd(desc)},'
            f'"inLanguage":"sl","keywords":{jd(keywords)},'
            f'"url":{jd(full)},'
            f'"creator":{{"@type":"Person","name":"Filip Eremita","url":"{SITE}/o-postaji.html","sameAs":["https://ibanezar.github.io","https://www.wunderground.com/dashboard/pws/IREICA1"]}},'
            f'"isAccessibleForFree":true,'
            f'"distribution":{{"@type":"DataDownload","encodingFormat":"application/json","contentUrl":"{SITE}/history.json"}},'
            f'"spatialCoverage":{{"@type":"Place","name":"Rečica ob Savinji","sameAs":{RECICA_SAMEAS_JSON},'
            f'"geo":{{"@type":"GeoCoordinates","latitude":{LAT},"longitude":{LON}}}}},'
            f'"temporalCoverage":"2019-11-07/..",'
            f'"variableMeasured":[]}}\n</script>')

def article_schema(url, title, desc, date_pub, date_mod=None):
    full = f"{SITE}{url}"
    dm = date_mod or date_pub
    return (f'<script type="application/ld+json">\n'
            f'{{"@context":"https://schema.org","@type":"NewsArticle",'
            f'"@id":{json.dumps(full)},"headline":{json.dumps(title)},'
            f'"description":{json.dumps(desc)},"url":{json.dumps(full)},'
            f'"inLanguage":"sl","datePublished":{json.dumps(date_pub)},'
            f'"dateModified":{json.dumps(dm)},'
            f'"author":{{"@type":"Person","name":"Filip Eremita","url":"{SITE}/o-postaji.html","sameAs":["https://ibanezar.github.io","https://www.wunderground.com/dashboard/pws/IREICA1"]}},'
            f'"publisher":{{"@type":"Organization","name":"Meteorec",'
            f'"url":"{SITE}"}},'
            f'"about":{{"@type":"Place","name":"Rečica ob Savinji","sameAs":{RECICA_SAMEAS_JSON},'
            f'"geo":{{"@type":"GeoCoordinates","latitude":{LAT},"longitude":{LON}}}}}}}\n</script>')

def footer_html():
    return (f'  <footer class="site-foot">\n'
            f'    <span>© {TODAY.year} Meteorec · Rečica ob Savinji</span>\n'
            f'    <span><a href="/">Vreme v živo</a> · <a href="/blog/">Blog</a>'
            f' · <a href="/vreme/">Arhiv</a> · <a href="/trendi/">Trendi</a></span>\n  </footer>')

# Tabele razredov stats/hub-table so na telefonu širše od zaslona (tabela dni
# meseca 555 px na 360 px — vsa stran se je premikala vstran, najdeno 1. 10. 2026
# z mobilnim pregledom). Ovoj .tbl-x (vreme.css) tabelo pomika sam zase; ožje
# tabele ostanejo enake, ker ovoj nima robov ne širine. Uporabljata ga oba
# page_shell (tu in v generate_seo_pages), zato ga nobena nova stran ne pozabi.
import re as _re
_WIDE_TABLE_RE = _re.compile(r'<table\b[^>]*class="[^"]*\b(?:stats|hub-table)\b[^"]*"[^>]*>.*?</table>', _re.S)


def wrap_wide_tables(body):
    out, pos = [], 0
    for m in _WIDE_TABLE_RE.finditer(body):
        before = body[max(0, m.start() - 60):m.start()]
        if 'class="table-scroll"' in before or 'class="tbl-x"' in before:
            continue
        out.append(body[pos:m.start()])
        out.append(f'<div class="tbl-x" tabindex="0">{m.group(0)}</div>')
        pos = m.end()
    out.append(body[pos:])
    return "".join(out)


def page_shell(title, desc, canonical, head_extras, body_content):
    full_url = f"{SITE}{canonical}"
    body_content = wrap_wide_tables(body_content)
    return prevleci(add_landmarks(f'''<!DOCTYPE html>
<html lang="sl">
<head>
{GTM_HEAD}
<meta charset="UTF-8">
{GA}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{seo_title(title)}</title>
<link rel="canonical" href="{full_url}">
<link rel="alternate" hreflang="sl" href="{full_url}">
<link rel="alternate" hreflang="x-default" href="{full_url}">
<meta name="description" content="{desc}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="author" content="Filip Eremita">
<meta property="og:type" content="website">
<meta property="og:url" content="{full_url}">
<meta property="og:site_name" content="Meteorec">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE}/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="sl_SI">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{SITE}/og-image.jpg">
{head_extras}
{HUB_CSS}
{CSS_LINKS}
</head>
<body>
{GTM_BODY}
{BLOBS}
<div class="wrap">
{HEADER}
{body_content}
{footer_html()}
</div>
{app_bottomnav(_active_tab_for(canonical))}
</body>
</html>'''), canonical)

OKVIR_CSS = '''<style>
.hub-table{width:100%;border-collapse:collapse;font-size:.875rem;font-variant-numeric:tabular-nums}
.hub-table :is(th,td){padding:.5rem .6rem;border-bottom:1px solid var(--card-border);text-align:right;white-space:nowrap}
.hub-table th{font-size:.8125rem;font-weight:600;color:var(--muted)}
.hub-table :is(th,td):first-child{text-align:left;padding-left:0}.hub-table :is(th,td):last-child{padding-right:0}
.hub-table td:first-child{font-weight:600}.hub-table tbody tr:last-child td{border-bottom:0}
.hub-table .cold,.hub-table .rain{color:var(--blue)}.hub-table .hot{color:var(--amber)}.hub-table .muted{color:var(--muted)}
.okvir .hub-table td:first-child{font-family:inherit;font-size:inherit}.okvir .hub-table tr{background:none}
@container(max-width:430px){.hub-table{font-size:.8125rem}.hub-table :is(th,td){padding:.5rem .22rem}.hub-table thead th{font-size:.75rem}.hub-table td>span+a{display:block}}
.okvir main .ok-k h3{margin:1.1rem 0 0;font-size:.9375rem}
</style>'''


def okvir_shell(title, desc, canonical, schema, body, **vrh):
    """Stran v podobi naslovnice; `vrh` so argumenti okvir.prenovi()."""
    import generate_seo_pages as gsp  # uvoz tu: generate_seo_pages uvaža ta modul
    return gsp.page_shell(title, desc, canonical, schema + "\n" + OKVIR_CSS, okvir.prenovi(body, **vrh), okvir="data")


def faq_okvir(faq_qa):
    return '  <div class="faq">\n' + "\n".join(f"    <details><summary>{q}</summary><p>{a}</p></details>" for q, a in faq_qa) + "\n  </div>"


MES3 = [MES_NOM[m][:3] for m in range(1, 13)]


def graf_mesecev(v, enota, aria, stolpci=True, barve="--blue", dec=0):
    """Graf dvanajstih mesecev z oznako vira v opisu."""
    return okvir.graf(MES3, v, enota, stolpci, barve, aria + ": " + ", ".join(f"{MES_NOM[i + 1]} {num(x, dec)}" for i, x in enumerate(v)), dec, vsaka=(2, 1))


def write_page(rel_path, html, force=True):
    full_path = os.path.join(ROOT, rel_path)
    if not force and os.path.exists(full_path):
        return False
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(html)
    return True

# ── Pojav-pomočniki ────────────────────────────────────────────────────────

def is_frost(v):
    tl = v.get("tempLow")
    return tl is not None and tl <= 0

def is_hot(v):
    th = v.get("tempHigh")
    ta = v.get("tempAvg")
    if th is not None and th != ta:
        return th >= 30
    return ta is not None and ta >= 25

# ── Klimatska statistika ───────────────────────────────────────────────────

def compute_climate(history):
    """
    Izračuna mesečne klimatološke norme in ekstreme iz celotne historije.

    Vrne:
        normals[m] = {tempAvg, tempHigh, tempLow, precip_monthly,
                      frost_days_avg, hot_days_avg, abs_max, abs_min, years_count}
        annual_precip = {year: total_mm}
        annual_frost  = {year: count}
        annual_hot    = {year: count}
    """
    month_tavg   = defaultdict(list)
    month_thigh  = defaultdict(list)
    month_tlow   = defaultdict(list)
    month_precip = defaultdict(lambda: defaultdict(float))   # m -> year -> mm
    month_frost  = defaultdict(lambda: defaultdict(int))     # m -> year -> count
    month_hot    = defaultdict(lambda: defaultdict(int))     # m -> year -> count
    monthly_abs_max = {}  # m -> (date_str, value)
    monthly_abs_min = {}  # m -> (date_str, value)
    annual_precip = defaultdict(float)
    annual_frost  = defaultdict(int)
    annual_hot    = defaultdict(int)
    year_tavg_count = defaultdict(int)

    for ds, v in history.items():
        yr = int(ds[:4])
        mo = int(ds[5:7])

        if v.get("tempAvg") is not None:
            month_tavg[mo].append(v["tempAvg"])
            year_tavg_count[yr] += 1
        if v.get("tempHigh") is not None:
            month_thigh[mo].append(v["tempHigh"])
            if mo not in monthly_abs_max or v["tempHigh"] > monthly_abs_max[mo][1]:
                monthly_abs_max[mo] = (ds, v["tempHigh"])
        if v.get("tempLow") is not None:
            month_tlow[mo].append(v["tempLow"])
            if mo not in monthly_abs_min or v["tempLow"] < monthly_abs_min[mo][1]:
                monthly_abs_min[mo] = (ds, v["tempLow"])
        if v.get("precipTotal") is not None:
            month_precip[mo][yr] += v["precipTotal"]
            annual_precip[yr] += v["precipTotal"]
        if is_frost(v):
            month_frost[mo][yr] += 1
            annual_frost[yr] += 1
        if is_hot(v):
            month_hot[mo][yr] += 1
            annual_hot[yr] += 1

    normals = {}
    for mo in range(1, 13):
        py = month_precip[mo]
        fy = month_frost[mo]
        hy = month_hot[mo]
        all_years = sorted(set(list(py) + list(fy) + list(hy)))

        normals[mo] = {
            "tempAvg":        st.mean(month_tavg[mo])   if month_tavg[mo]  else None,
            "tempHigh":       st.mean(month_thigh[mo])  if month_thigh[mo] else None,
            "tempLow":        st.mean(month_tlow[mo])   if month_tlow[mo]  else None,
            "precip_monthly": st.mean(py.values())       if py              else None,
            "frost_days_avg": st.mean(fy.get(y, 0) for y in all_years) if all_years else 0,
            "hot_days_avg":   st.mean(hy.get(y, 0) for y in all_years) if all_years else 0,
            "abs_max":        monthly_abs_max.get(mo),
            "abs_min":        monthly_abs_min.get(mo),
            "years_count":    len(all_years),
        }

    # Polna leta (≥350 dni s tempAvg) -- isti prag kot climate_facts() v
    # generate_seo_pages.py. Brez tega bi povprečje "letno pade X mm" zajelo
    # tudi 2019 (samo nov.-dec.) in tekoče leto (samo do avgusta) kot polni
    # leti, kar je dalo 1147 mm namesto pravih 1377 mm -- glej SEO audit
    # 2026-08, točka 17 (isti podatek, dve različni številki na dveh straneh).
    full_years = sorted(y for y, n in year_tavg_count.items() if n >= 350)

    return normals, dict(annual_precip), dict(annual_frost), dict(annual_hot), full_years

# ── Detekcija dogodkov ─────────────────────────────────────────────────────

def detect_events(history, lookback_days=14):
    """
    Poišče notable vremenske dogodke v zadnjih lookback_days dneh:
    - Novi absolutni rekordi (tempHigh, tempLow, precipTotal, windgustHigh)
    - Sezonska prva (prva zmrzal jeseni, prvi vroči dan pomladi/poletja)

    Vrne seznam event-diktov.
    """
    cutoff = TODAY - datetime.timedelta(days=lookback_days)
    sorted_dates = sorted(history)
    if not sorted_dates:
        return []

    pre_dates    = [d for d in sorted_dates if datetime.date.fromisoformat(d) < cutoff]
    recent_dates = [d for d in sorted_dates if datetime.date.fromisoformat(d) >= cutoff]
    if not recent_dates:
        return []

    events = []

    # ── Absolutni rekordi ──────────────────────────────────────────────────
    params = [
        ("tempHigh",     "max", "rekord-vrocina",  "Rekordna vročina"),
        ("tempLow",      "min", "rekord-mraz",     "Rekordni mraz"),
        ("precipTotal",  "max", "rekord-padavine", "Rekordne padavine v enem dnevu"),
        ("windgustHigh", "max", "rekord-sunki",    "Rekordni sunki vetra"),
    ]
    for param, direction, slug_prefix, label in params:
        pre_vals = [history[d][param] for d in pre_dates if history[d].get(param) is not None]
        if not pre_vals:
            continue
        prev_rec = max(pre_vals) if direction == "max" else min(pre_vals)

        for ds in recent_dates:
            v = history[ds].get(param)
            if v is None:
                continue
            is_new = (direction == "max" and v > prev_rec) or (direction == "min" and v < prev_rec)
            if is_new:
                events.append({
                    "type":   slug_prefix,
                    "date":   ds,
                    "value":  v,
                    "param":  param,
                    "label":  label,
                    "slug":   f"{slug_prefix}-{ds}",
                })
                prev_rec = v

    # ── Rekord za koledarski dan (npr. "najtoplejši 14. julij doslej") ──────
    # Ožji, pogosteje sprožen pojem kot absolutni rekord: primerja vrednost z
    # vsemi preteklimi leti na isti koledarski dan (mesec-dan), ne s celotno
    # zgodovino. Preskoči, če je datum že zajet kot absolutni rekord zgoraj
    # (da ne objavimo dveh skoraj identičnih novic za isti dan).
    all_time_hits = {(ev["date"], ev["param"]) for ev in events}
    for param, direction, slug_prefix, label in [
        ("tempHigh", "max", "rekord-dneva-vrocina", "Rekord za ta koledarski dan — vročina"),
        ("tempLow",  "min", "rekord-dneva-mraz",     "Rekord za ta koledarski dan — mraz"),
    ]:
        for ds in recent_dates:
            if (ds, param) in all_time_hits:
                continue
            v = history[ds].get(param)
            if v is None:
                continue
            mmdd = ds[5:]
            same_day_prior = [history[d][param] for d in pre_dates + recent_dates
                               if d != ds and d[5:] == mmdd and history[d].get(param) is not None]
            if len(same_day_prior) < 2:  # premalo predhodnih let za smiseln "rekord dneva"
                continue
            prev_best = max(same_day_prior) if direction == "max" else min(same_day_prior)
            is_new = (direction == "max" and v > prev_best) or (direction == "min" and v < prev_best)
            if is_new:
                events.append({
                    "type":         slug_prefix,
                    "date":         ds,
                    "value":        v,
                    "prev_value":   prev_best,
                    "param":        param,
                    "label":        label,
                    "slug":         f"{slug_prefix}-{ds}",
                    "years_covered": len({d[:4] for d in pre_dates + recent_dates if d[5:] == mmdd and d != ds}),
                })

    # ── Sezonska prva ──────────────────────────────────────────────────────
    year = TODAY.year

    # Prva zmrzal jeseni (od 1. septembra)
    if TODAY >= datetime.date(year, 9, 1):
        season_dates = [d for d in sorted_dates if f"{year}-09-01" <= d <= TODAY.isoformat()]
        first_frost = next((d for d in season_dates if is_frost(history[d])), None)
        if first_frost and datetime.date.fromisoformat(first_frost) >= cutoff:
            # Preverimo, da to res ni bila prva zmrzal sezone: zmrzal poleti (julij, avgust) bi pomenila, da je jesenska »prva« že pozna.
            # NE od 1. januarja: zimske in zgodnje spomladanske zmrzali istega leta so vedno ob strani sezone, zaradi njih dogodek
            # ni nastal nikoli (19. 11. 2026: v novosti.json ni bilo nobenega `prva-zmrzal`, čeprav je bila prva zmrzal 23. 10.).
            prev_frosts = [d for d in sorted_dates
                           if f"{year}-07-01" <= d < f"{year}-09-01" and is_frost(history[d])]
            if not prev_frosts:
                events.append({
                    "type":  "prva-zmrzal",
                    "date":  first_frost,
                    "value": history[first_frost].get("tempLow"),
                    "param": "tempLow",
                    "label": "Prva zmrzal sezone",
                    "slug":  f"prva-zmrzal-{year}",
                })

    # Prva zmrzal spomladi (od 1. marca — pozna zmrzal)
    if datetime.date(year, 3, 1) <= TODAY <= datetime.date(year, 6, 30):
        spring_dates = [d for d in sorted_dates if f"{year}-03-01" <= d <= TODAY.isoformat()]
        first_spring_frost = next((d for d in spring_dates if is_frost(history[d])), None)
        if first_spring_frost and datetime.date.fromisoformat(first_spring_frost) >= cutoff:
            events.append({
                "type":  "pozna-zmrzal",
                "date":  first_spring_frost,
                "value": history[first_spring_frost].get("tempLow"),
                "param": "tempLow",
                "label": "Pozna spomladanska zmrzal",
                "slug":  f"pozna-zmrzal-{year}",
            })

    # Prvi vroči dan leta (od 1. aprila)
    if TODAY >= datetime.date(year, 4, 1):
        hot_dates = [d for d in sorted_dates if f"{year}-04-01" <= d <= TODAY.isoformat()]
        first_hot = next((d for d in hot_dates if is_hot(history[d])), None)
        if first_hot and datetime.date.fromisoformat(first_hot) >= cutoff:
            events.append({
                "type":  "prvi-vrocinski-dan",
                "date":  first_hot,
                "value": history[first_hot].get("tempHigh"),
                "param": "tempHigh",
                "label": "Prvi vroči dan leta",
                "slug":  f"prvi-vrocinski-dan-{year}",
            })

    return events


WORKER_BASE = "https://api.meteorec.si"
# Cloudflare privzeti Python-urllib zavrne s 403 (glej CLAUDE.md).
WORKER_UA = "Mozilla/5.0 (compatible; meteorec-bot/1.0; +https://meteorec.si/o-postaji.html)"

# Nevihta, ki res doseže dolino: strele zabeleži LightningLogger v radiju 200 km, zato
# SAMO število ne pove nič (daljna nevihta nad Jadranom da tisoče strel). Zato pogoj
# vključuje najbližjo strelo.
STORM_MIN_STRIKES = 300
STORM_MAX_CLOSEST_KM = 15


def fetch_lightning_daily():
    """Dnevni povzetki strel iz workerja (`/strele-zgodovina.json`) — {datum UTC: {count, closest_km}}.
    Ob napaki vrne {} (nevihtni dogodki se ta dan samo ne zaznajo)."""
    try:
        req = urllib.request.Request(f"{WORKER_BASE}/strele-zgodovina.json?ur=1&dni=30",
                                     headers={"User-Agent": WORKER_UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        return {d["date"]: d for d in data.get("daily", []) if d.get("date")}
    except Exception as e:
        print(f"  ! strele-zgodovina nedosegljivo: {e}", file=sys.stderr)
        return {}


def detect_storms(history, lightning, lookback_days=14):
    """Nevihtni dnevi: veliko strel IN najbližja strela blizu doline. Vir strel je LightningLogger
    (dan po UTC), meritve so dnevni povzetek postaje (lokalni dan) — razlika je do dve uri in je
    na strani povedana. Dan brez meritve postaje se preskoči (history.json zaostaja)."""
    cutoff = (TODAY - datetime.timedelta(days=lookback_days)).isoformat()
    events = []
    for ds, ltg in sorted(lightning.items()):
        if ds < cutoff or ds not in history:
            continue
        if (ltg.get("count") or 0) < STORM_MIN_STRIKES:
            continue
        closest = ltg.get("closest_km")
        if closest is None or closest > STORM_MAX_CLOSEST_KM:
            continue
        h = history[ds]
        events.append({
            "type": "nevihta",
            "date": ds,
            "value": ltg["count"],
            "param": "strele",
            "closest_km": round(closest, 1),
            "precip": h.get("precipTotal"),
            "gust": h.get("windgustHigh"),
            "label": "Nevihta s streli",
            "slug": f"nevihta-{ds}",
        })
    return events


def detect_heat_waves(history, lookback_days=30):
    """
    Poišče toplotne valove (3+ zaporedni dnevi z max ≥ 30 °C).
    Upošteva valove, ki so se zaključili v zadnjih lookback_days dneh.
    """
    cutoff = TODAY - datetime.timedelta(days=lookback_days)
    sorted_dates = sorted(history)
    hot_days = [d for d in sorted_dates if (history[d].get("tempHigh") or 0) >= 30]

    events = []
    i = 0
    while i < len(hot_days):
        wave = [hot_days[i]]
        j = i + 1
        while j < len(hot_days):
            prev = datetime.date.fromisoformat(hot_days[j - 1])
            curr = datetime.date.fromisoformat(hot_days[j])
            if (curr - prev).days == 1:
                wave.append(hot_days[j])
                j += 1
            else:
                break
        if len(wave) >= 3:
            wave_end = datetime.date.fromisoformat(wave[-1])
            if wave_end >= cutoff:
                max_temp = max(history[d].get("tempHigh", 0) for d in wave)
                events.append({
                    "type":     "toplotni-val",
                    "date":     wave[0],
                    "end_date": wave[-1],
                    "value":    max_temp,
                    "param":    "tempHigh",
                    "label":    f"Toplotni val ({len(wave)} dni)",
                    "slug":     f"toplotni-val-{wave[0]}",
                    "duration": len(wave),
                })
            i = j
        else:
            i += 1
    return events


def detect_droughts(history, lookback_days=30):
    """
    Poišče sušna obdobja (7+ zaporednih dni z < 1 mm padavin).
    Upošteva obdobja, ki so se zaključila v zadnjih lookback_days dneh.
    """
    cutoff = TODAY - datetime.timedelta(days=lookback_days)
    sorted_dates = sorted(history)

    events = []
    i = 0
    while i < len(sorted_dates):
        d0 = sorted_dates[i]
        if (history[d0].get("precipTotal") or 0) >= 1.0:
            i += 1
            continue
        run = [d0]
        j = i + 1
        while j < len(sorted_dates):
            prev = datetime.date.fromisoformat(sorted_dates[j - 1])
            curr = datetime.date.fromisoformat(sorted_dates[j])
            if (curr - prev).days == 1 and (history[sorted_dates[j]].get("precipTotal") or 0) < 1.0:
                run.append(sorted_dates[j])
                j += 1
            else:
                break
        if len(run) >= 7:
            run_end = datetime.date.fromisoformat(run[-1])
            if run_end >= cutoff:
                events.append({
                    "type":     "susa",
                    "date":     run[0],
                    "end_date": run[-1],
                    "value":    float(len(run)),
                    "param":    "precipTotal",
                    "label":    f"Sušno obdobje ({len(run)} dni)",
                    "slug":     f"susa-{run[0]}",
                    "duration": len(run),
                })
        i = j if j > i + 1 else i + 1
    return events


# ── Persistenca novosti ────────────────────────────────────────────────────

NOVOSTI_CATALOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "novosti.json")


# Prva snežna odeja sezone (14. 11. 2026). Postaja IREICA1 snega ne meri, zato je vir višina odeje
# ARSO za Gornji Grad (428 m, 9 km od Rečice, glavna postaja snežnega modela MTR). Dva vira, ki
# se ne zlivata: dnevni arhiv ARSO (zaostaja ~9 dni) in naši odčitki živega vira (od 9. 11. 2026,
# `tools/log_arso_snow_live.py`). Med njima je lahko luknja; ob njej dogodek ne trdi več, kot ve.
SNOW_STATION_ID = "GORNJ-GRA_"
SNOW_ARCHIVE_ID = "1748"
SNOW_MIN_CM = 1.0
SNOW_LIVE_CSV = os.path.join(ROOT, "data", "arso-snow-live.csv")
SNOW_ARCHIVE = os.path.join(ROOT, "data", "arso-sneg-postaje", f"daily-{SNOW_ARCHIVE_ID}.json")
SNOW_ARCHIVE_META = os.path.join(ROOT, "data", "arso-sneg-postaje", "osvezeno.json")


def _snow_clock(t):
    """Ura po slogovnem vodniku: »ob 7.30«, cela ura »ob 8. uri«."""
    return f"ob {t.hour}. uri" if t.minute == 0 else f"ob {t.hour}.{t.minute:02d}"


def detect_first_snow(lookback_days=30, live_csv=SNOW_LIVE_CSV, archive=SNOW_ARCHIVE,
                      meta=SNOW_ARCHIVE_META, today=None):
    """Prva snežna odeja (>= SNOW_MIN_CM) sezone, ki se začne 1. oktobra, na ARSO postaji Gornji Grad.

    Vrne [] ali en dogodek. Dogodek ima `gap` (od, do), če med koncem arhiva in prvim našim
    odčitkom manjkajo dnevi: takrat sneg morda ni bil prvi in stran to pove. Brez meta zapisa
    arhiva pri živem odčitku pokritosti ne poznamo, zato dogodka ne trdimo."""
    import csv
    from zoneinfo import ZoneInfo
    today = today or TODAY
    season = today.year if today.month >= 7 else today.year - 1
    start = datetime.date(season, 10, 1)
    cutoff = today - datetime.timedelta(days=lookback_days)
    tz = ZoneInfo("Europe/Ljubljana")

    def _f(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    first = None   # (datum, cm, vir, čas)
    try:
        days = json.load(open(archive, encoding="utf-8"))["days"]
        for row in days:
            if row[0] >= start.isoformat() and row[1] is not None and row[1] >= SNOW_MIN_CM:
                first = (row[0], float(row[1]), "arhiv", None)
                break
    except (OSError, ValueError, KeyError, IndexError):
        pass

    live = []
    try:
        with open(live_csv, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    t = (datetime.datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%MZ")
                         .replace(tzinfo=datetime.timezone.utc).astimezone(tz))
                except (ValueError, KeyError):
                    continue
                if t.date() >= start:
                    live.append((t, r))
    except OSError:
        pass
    live.sort(key=lambda x: x[0])
    own = [(t, r) for t, r in live if r.get("id") == SNOW_STATION_ID]
    live_first = own[0][0].date() if own else None
    for t, r in own:
        cm = _f(r.get("snow_cm"))
        if cm is not None and cm >= SNOW_MIN_CM:
            if first is None or t.date().isoformat() < first[0]:
                first = (t.date().isoformat(), cm, "odčitek", t)
            break
    if first is None or datetime.date.fromisoformat(first[0]) < cutoff:
        return []

    gap = None
    if first[2] == "odčitek":
        try:
            last = json.load(open(meta, encoding="utf-8"))["last_value_date"][SNOW_ARCHIVE_ID]
            arch_end = datetime.date.fromisoformat(last)
        except (OSError, ValueError, KeyError):
            return []
        if (live_first - arch_end).days > 1:
            gap = [(arch_end + datetime.timedelta(days=1)).isoformat(),
                   (live_first - datetime.timedelta(days=1)).isoformat()]

    others = {}
    for t, r in live:
        if t.date().isoformat() != first[0] or r.get("id") == SNOW_STATION_ID:
            continue
        cm = _f(r.get("snow_cm"))
        alt = _f(r.get("alt_m"))
        if cm is not None and cm >= SNOW_MIN_CM and alt is not None:
            name = r.get("name") or r.get("id")
            if name not in others or cm > others[name][1]:
                others[name] = (alt, cm)
    others = [{"name": n, "alt_m": a, "cm": c}
              for n, (a, c) in sorted(others.items(), key=lambda kv: kv[1][0])][:8]

    t0 = first[3]
    alt_m = next((_f(r.get("alt_m")) for _, r in own if _f(r.get("alt_m")) is not None), 428.0)
    return [{
        "type":   "prvi-sneg",
        "date":   first[0],
        "value":  first[1],
        "param":  "snow",
        "label":  "Prva snežna odeja sezone",
        "slug":   f"prvi-sneg-{season}",
        "where":  "ARSO · Gornji Grad",
        "source": first[2],
        "alt_m":  int(alt_m),
        "clock":  _snow_clock(t0) if t0 else None,
        "gap":    gap,
        "others": others,
    }]


def load_novosti_catalog():
    """Naloži shranjeni katalog vseh zaznanih dogodkov."""
    if os.path.exists(NOVOSTI_CATALOG_PATH):
        try:
            return json.load(open(NOVOSTI_CATALOG_PATH, encoding="utf-8"))
        except Exception:
            return []
    return []


def save_novosti_catalog(events):
    """Shrani katalog dogodkov v novosti.json (brez duplikatov, sortirano po datumu)."""
    seen = set()
    unique = []
    for ev in sorted(events, key=lambda e: e["date"], reverse=True):
        if ev["slug"] not in seen:
            seen.add(ev["slug"])
            unique.append(ev)
    with open(NOVOSTI_CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)


# ── Generatorji strani ─────────────────────────────────────────────────────

def kratko_html(text, lastmod):
    """Odgovor v prvih stavkih strani (GEO, načrt 27. 10. 2026): izračunano iz meritev, z vidnim datumom osvežitve."""
    return (f'  <p class="archive-intro"><strong>Na kratko:</strong> {text}\n'
            f'  <span class="muted-note">Posodobljeno: {fmtd(lastmod)}.</span></p>')


def gen_klima(normals, annual_precip, annual_frost, annual_hot, full_years, last_date, sitemap_urls):
    """Generiraj /klima/index.html — mesečne klimatološke norme."""
    url = "/klima/"
    lastmod = TODAY.isoformat()
    years_span = len(full_years)

    # Letno povprečje samo iz polnih let (glej compute_climate()) -- 2019 (samo
    # nov.-dec.) in tekoče leto (samo do zadnjega datuma) bi drugače potisnila
    # povprečje navzdol, kot se je zgodilo pred popravkom SEO audita 2026-08,
    # točka 17.
    ann_prec_full  = {y: v for y, v in annual_precip.items() if y in full_years}
    ann_frost_full = {y: v for y, v in annual_frost.items()  if y in full_years}
    ann_hot_full   = {y: v for y, v in annual_hot.items()    if y in full_years}
    avg_ann_prec  = st.mean(ann_prec_full.values())  if ann_prec_full  else None
    avg_ann_frost = st.mean(ann_frost_full.values()) if ann_frost_full else None
    avg_ann_hot   = st.mean(ann_hot_full.values())   if ann_hot_full   else None

    # Mesečna tabela
    rows = []
    for mo in range(1, 13):
        nm = normals.get(mo, {})
        rows.append(
            f'    <tr>'
            f'<td>{MES_NOM[mo].capitalize()}</td>'
            f'<td class="cold">{num(nm.get("tempLow"))} °C</td>'
            f'<td>{num(nm.get("tempAvg"))} °C</td>'
            f'<td class="hot">{num(nm.get("tempHigh"))} °C</td>'
            f'<td class="rain">{num(nm.get("precip_monthly"), 0)} mm</td>'
            f'<td class="muted">{num(nm.get("frost_days_avg"), 0)}</td>'
            f'<td class="muted">{num(nm.get("hot_days_avg"), 0)}</td>'
            f'</tr>'
        )

    table_html = (
        f'    <h2 id="mesecna-klimatoloska-norma">Mesečna klimatološka norma ({years_span} let meritev)</h2>\n'
        '@@GRAFA@@\n    <table class="hub-table">\n'
        '      <thead><tr>'
        '<th>Mesec</th><th>Najnižja</th><th>Povprečna</th><th>Najvišja</th>'
        '<th>Padavine</th><th>Mrzli dni</th><th>Vroči dni</th>'
        '</tr></thead>\n'
        '      <tbody>\n' + "\n".join(rows) + '\n      </tbody>\n'
        '    </table>'
    )

    # Absolutni mesečni rekordi
    rec_rows = []
    for mo in range(1, 13):
        nm = normals.get(mo, {})
        mx = nm.get("abs_max")
        mn = nm.get("abs_min")
        mx_str = (f'<span class="hot">{num(mx[1])} °C</span> '
                  f'<a href="/vreme/{mx[0][:4]}/{mx[0][5:7]}/{mx[0][8:10]}/">'
                  f'{fmtd_short(mx[0])}</a>') if mx else "—"
        mn_str = (f'<span class="cold">{num(mn[1])} °C</span> '
                  f'<a href="/vreme/{mn[0][:4]}/{mn[0][5:7]}/{mn[0][8:10]}/">'
                  f'{fmtd_short(mn[0])}</a>') if mn else "—"
        rec_rows.append(
            f'    <tr><td>{MES_NOM[mo].capitalize()}</td>'
            f'<td>{mx_str}</td><td>{mn_str}</td></tr>'
        )

    records_html = (
        '    <h2 id="absolutni-mesecni-rekordi">Absolutni mesečni rekordi</h2>\n'
        '    <table class="hub-table">\n'
        '      <thead><tr><th>Mesec</th><th>Rekordni maks.</th><th>Rekordni min.</th></tr></thead>\n'
        '      <tbody>\n' + "\n".join(rec_rows) + '\n      </tbody>\n'
        '    </table>'
    )

    warmest = max(range(1, 13), key=lambda m: normals.get(m, {}).get("tempAvg") or -99)
    coldest = min(range(1, 13), key=lambda m: normals.get(m, {}).get("tempAvg") or 99)
    wettest = max(range(1, 13), key=lambda m: normals.get(m, {}).get("precip_monthly") or -1)

    kratko_klima = kratko_html(
        f"v {years_span} polnih letih meritev ({full_years[0]}–{full_years[-1]}) pade na Rečici ob Savinji povprečno "
        f"{num(avg_ann_prec, 0)} mm padavin na leto; dni z mrazom (najnižja ≤ 0 °C) je povprečno {num(avg_ann_frost, 0)}, "
        f"vročih dni (najvišja ≥ 30 °C) {num(avg_ann_hot, 0)}. Najtopleje je v {MES_LOC[warmest]} "
        f"(povprečna dnevna temperatura {num(normals[warmest].get('tempAvg'))} °C), najhladneje v {MES_LOC[coldest]} "
        f"({num(normals[coldest].get('tempAvg'))} °C). Meritev postaje IREICA1, ne modelska ocena.",
        lastmod) if (full_years and avg_ann_prec is not None) else ""

    faq_qa = [
        (
            "Kakšna je klima na Rečici ob Savinji?",
            f"Rečica ob Savinji ({ELEV} m n. m., Zgornja Savinjska dolina) ima zmerno celinsko klimo. "
            f"Najtoplejši mesec je {MES_NOM[warmest]} s povprečno temperaturo {num(normals[warmest].get('tempAvg'))} °C, "
            f"najhladnejši pa {MES_NOM[coldest]} s {num(normals[coldest].get('tempAvg'))} °C. "
            f"Letno pade povprečno {num(avg_ann_prec, 0)} mm padavin."
        ),
        (
            "Kdaj je na Rečici ob Savinji najtopleje?",
            f"Najtopleje je v {MES_LOC[warmest]}, ko dnevni maksimumi v povprečju dosežejo "
            f"{num(normals[warmest].get('tempHigh'))} °C, povprečna dnevna temperatura pa je "
            f"{num(normals[warmest].get('tempAvg'))} °C."
        ),
        (
            "Kdaj na Rečici ob Savinji zmrzuje?",
            f"Zmrzal (min. temperatura ≤ 0 °C) je najpogostejša od novembra do marca. "
            f"Največ mrzlih dni je v januarju, ko jih je v povprečju "
            f"{num(normals.get(1, {}).get('frost_days_avg'), 0)} na mesec. "
            f"Na leto postaja IREICA1 zabeleži povprečno {num(avg_ann_frost, 0)} dni z mrazom."
        ),
        (
            "Koliko dežja pade na Rečici ob Savinji?",
            f"Letno pade povprečno {num(avg_ann_prec, 0)} mm padavin. "
            f"Najdeževnejši mesec je {MES_NOM[wettest]} s povprečno "
            f"{num(normals[wettest].get('precip_monthly'), 0)} mm. "
            f"Podatki postaje IREICA1 zajemajo obdobje od novembra 2019."
        ),
        (
            "Koliko vročih dni je na Rečici ob Savinji?",
            f"Vroči dan je definiran kot dan, ko temperature preseže 30 °C. "
            f"Na Rečici ob Savinji je takih dni povprečno {num(avg_ann_hot, 0)} na leto, "
            f"večinoma v juliju in avgustu."
        ),
    ]

    faq_html = faq_okvir(faq_qa)
    obdobje = f"povprečje {full_years[0]}–{full_years[-1]}" if full_years else ""
    summary_html = okvir.kartice(
        okvir.ploscica("cloud-rain", "--blue", "Padavine na leto", num(avg_ann_prec, 0), "mm", obdobje),
        okvir.ploscica("snowflake", "--cyan", "Mrzli dnevi na leto", num(avg_ann_frost, 0), "", "najnižja temperatura ≤ 0 °C"),
        okvir.ploscica("sun", "--amber", "Vroči dnevi na leto", num(avg_ann_hot, 0), "", "najvišja temperatura ≥ 30 °C"),
        okvir.ploscica("thermometer", "--red", "Najtoplejši mesec", MES_NOM[warmest], "", f"povprečna dnevna temperatura {num(normals[warmest].get('tempAvg'))} °C"))
    t_mes = [normals[m].get("tempAvg") for m in range(1, 13)]
    graf_t = "<h3>Povprečna temperatura po mesecih, °C</h3>" + graf_mesecev(t_mes, "°", "Povprečna temperatura po mesecih v °C", False, "--red", 1)
    graf_p = graf_mesecev([normals[m].get("precip_monthly") for m in range(1, 13)], "", "Povprečne padavine po mesecih v mm") + '<p class="muted-note">Milimetri na mesec; po letih so na strani <a href="/padavine/">padavine</a>.</p>'

    # Usklajeno s H1 (»Klima in podnebje«) — »podnebje« je samostojna poizvedba.
    title = "Klima in podnebje Rečice ob Savinji — norme in rekordi"
    desc  = (f"Klimatološke norme za Rečico ob Savinji ({ELEV} m n. m.): mesečna povprečja temperature "
             f"in padavin, absolutni rekordi, mrzli in vroči dnevi — podatki postaje IREICA1 od 2019.")

    schema = (crumbs_schema([("Meteorec", "/"), ("Klima", None)])
              + webpage_schema(url, title, desc, lastmod)
              + dataset_schema(url, "Klimatološke norme — Rečica ob Savinji", desc,
                               ["klima Rečica ob Savinji", "temperatura Rečica ob Savinji",
                                "padavine Rečica ob Savinji", "klimatologija Savinjska dolina",
                                "podnebje Zgornja Savinjska dolina"])
              + faq_schema(faq_qa))

    body = f'''{crumbs_html([("Meteorec", "/"), ("Klima", None)])}
  <h1 class="page-title">Klima in podnebje Rečice ob Savinji</h1>
  <p class="archive-intro">Klimatološki povzetek meteorološke postaje IREICA1 na Rečici ob Savinji
  ({ELEV} m n. m., Zgornja Savinjska dolina) na osnovi {years_span} let meritev (2019–{TODAY.year}).
  Mesečna povprečja temperature in padavin, absolutni rekordi ter fenološki kazalniki.
  <span class="muted-note">Posodobljeno: {fmtd(lastmod)}.</span></p>
{kratko_klima}
{table_html.replace("@@GRAFA@@", graf_t)}
  <h2 id="padavine-po-mesecih">Povprečne padavine po mesecih</h2>
{graf_p}
{records_html}

    <h2 id="pogosta-vprasanja-klima">Pogosta vprašanja o klimi Rečice ob Savinji</h2>
{faq_html}

  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji, Zgornja Savinjska dolina.
  Vrednosti so izračunane iz meritev od 7. 11. 2019 do {fmtd(last_date)}.
  Strani se osvežujejo samodejno ob novih podatkih.</p>
  <p class="muted-note">Podrobneje: <a href="/padavine/">padavine po mesecih</a> ·
  <a href="/temperatura/">temperatura po mesecih</a> · <a href="/teden/">vreme ta teden</a>.</p>
  <a class="back-link" href="/rekord/">→ Vsi absolutni rekordi postaje IREICA1</a>'''

    vrh = {}
    if None not in t_mes and avg_ann_prec is not None:
        vrh = {"velika": (num(st.mean(t_mes)), "°C"), "kaj": "Povprečna letna temperatura, Rečica ob Savinji",
               "cipi": [(f"{years_span} polnih let meritev", None), ("Postaja IREICA1, " + str(ELEV) + " m", None)],
               "odgovor": f"Na leto pade povprečno <b>{num(avg_ann_prec, 0)} mm</b> padavin. Najtopleje je v {MES_LOC[warmest]}, najhladneje v {MES_LOC[coldest]}."}
    html = okvir_shell(title, desc, url, schema, body, ploscice=summary_html, **vrh)
    write_page("klima/index.html", html, force=True)
    sitemap_urls.append((f"{SITE}{url}", lastmod, "weekly", "0.8"))
    print("  → /klima/index.html")


def gen_padavine(normals, annual_precip, full_years, last_date, sitemap_urls):
    """Generiraj /padavine/index.html — hub stran za padavine."""
    url = "/padavine/"
    lastmod = TODAY.isoformat()

    # Povprečje in "najbolj moker/suh leto" samo iz polnih let -- glej opombo v
    # gen_klima() / compute_climate(). Brez filtra bi lahko 2019 (2 meseca) ali
    # tekoče leto (do zadnjega datuma) tiho "zmagala" primerjavo, čeprav gre za
    # nedokončano leto.
    ann_prec_full = {y: v for y, v in annual_precip.items() if y in full_years}
    avg_ann = st.mean(ann_prec_full.values()) if ann_prec_full else None
    sorted_years = sorted(annual_precip)
    max_year = max(ann_prec_full, key=ann_prec_full.get) if ann_prec_full else None
    min_year = min(ann_prec_full, key=ann_prec_full.get) if ann_prec_full else None

    # Letna skupna tabela (vse leto, brez tekočega)
    complete_years = {y: v for y, v in annual_precip.items() if y < TODAY.year}
    if not complete_years:
        complete_years = annual_precip

    # "Koliko je letos deževalo" — tekoče leto ni v letnem grafu (nepošteno bi
    # ga primerjalo s polnimi leti), a je najbolj iskan lokalni long-tail
    # (glej SEO raziskavo §4/§12 P1). Namesto tega dobi svojo kartico, primerjano
    # s pričakovano količino do istega koledarskega dne (mesečne norme, zadnji
    # mesec prorated glede na potekle dni — ne s polnoletnim povprečjem).
    ytd_year = int(last_date[:4])
    ytd_month = int(last_date[5:7])
    ytd_day = int(last_date[8:10])
    ytd_total = annual_precip.get(ytd_year)
    pct = None
    vrh, pct_txt = {}, ""
    if ytd_total is not None:
        days_in_month = calendar.monthrange(ytd_year, ytd_month)[1]
        expected = sum((normals.get(m, {}).get("precip_monthly") or 0) for m in range(1, ytd_month))
        expected += (normals.get(ytd_month, {}).get("precip_monthly") or 0) * (ytd_day / days_in_month)
        pct = (ytd_total / expected * 100) if expected else None
        if pct is not None:
            if pct >= 105:
                pct_txt = f"To je <b>{num(pct, 0)} %</b> povprečja za to obdobje leta: nadpovprečno namočeno."
            elif pct <= 95:
                pct_txt = f"To je <b>{num(pct, 0)} %</b> povprečja za to obdobje leta: podpovprečno namočeno."
            else:
                pct_txt = f"To je <b>{num(pct, 0)} %</b> povprečja za to obdobje leta: blizu normale."
        vrh = {"velika": (num(ytd_total, 0), "mm"), "kaj": f"Padlo letos, do {fmtd(last_date)}"}

    leta = sorted(complete_years)
    # leto 2019 ima meritve samo od novembra: v grafu bi bilo videti kot sušno leto, zato je samo v tabeli
    polna = [y for y in leta if y in full_years]
    vrstice = "\n".join(
        f'<tr><td>{yr}{"" if yr in full_years else " (nepopolno)"}</td><td>{num(complete_years[yr], 0)} mm</td>'
        f'<td>{("+" if complete_years[yr] > avg_ann else "−") + num(abs(complete_years[yr] - avg_ann), 0) + " mm" if avg_ann and yr in full_years else "—"}</td></tr>'
        for yr in reversed(leta))
    bars_html = (
        '    <h2 id="letna-kolicina-padavin">Letna skupna količina padavin</h2>\n'
        f'    <p>Povprečje polnih let: <strong>{num(avg_ann, 0)} mm na leto</strong>.</p>\n'
        + okvir.graf([str(y) for y in polna], [complete_years[y] for y in polna], "", True, "--blue",
                     "Letne padavine v mm: " + ", ".join(f"{y} {num(complete_years[y], 0)}" for y in polna))
        + '\n    <table class="hub-table"><thead><tr><th>Leto</th><th>Padavine</th><th>Od povprečja</th></tr></thead><tbody>\n'
        + vrstice + '\n    </tbody></table>')

    mp = [normals.get(m, {}).get("precip_monthly") for m in range(1, 13)]
    month_bars_html = (
        '    <h2 id="povprecne-mesecne-padavine">Povprečne mesečne padavine</h2>\n'
        + graf_mesecev(mp, "", "Povprečne mesečne padavine v mm")
        + '\n    <table class="hub-table"><thead><tr><th>Mesec</th><th>Povprečno</th></tr></thead><tbody>\n'
        + "\n".join(f'<tr><td>{MES_NOM[m].capitalize()}</td><td>{num(mp[m - 1], 0)} mm</td></tr>' for m in range(1, 13))
        + '\n    </tbody></table>')

    faq_qa = [
        (
            f"Koliko je letos ({ytd_year}) deževalo na Rečici ob Savinji?",
            f"Do {fmtd(last_date)} je postaja IREICA1 letos zabeležila {num(ytd_total, 0)} mm padavin."
            + (f" To je {num(pct, 0)} % povprečne količine za to obdobje leta." if ytd_total is not None and pct is not None else "")
        ) if ytd_total is not None else (
            "Koliko dežja pade na Rečici ob Savinji na leto?",
            f"Postaja IREICA1 beleži povprečno {num(avg_ann, 0)} mm padavin na leto."
        ),
        (
            "Koliko dežja pade na Rečici ob Savinji na leto?",
            f"Postaja IREICA1 na Rečici ob Savinji ({ELEV} m n. m.) beleži povprečno "
            f"{num(avg_ann, 0)} mm padavin na leto (povprečje polnih let {full_years[0]}–{full_years[-1]}). "
            f"Največ je padlo leta {max_year} ({num(annual_precip.get(max_year), 0)} mm), "
            f"najmanj pa leta {min_year} ({num(annual_precip.get(min_year), 0)} mm)."
        ) if max_year and min_year else (
            "Koliko dežja pade na Rečici ob Savinji na leto?",
            f"Postaja IREICA1 beleži povprečno {num(avg_ann, 0)} mm padavin na leto."
        ),
        (
            "Kdaj je na Rečici ob Savinji največ dežja?",
            f"Padavine so precej enakomerno razporejene skozi celo leto, z rahlim viškom "
            f"v toplejši polovici leta. Julij in avgust sta meseca z intenzivnimi plohami in nevihtami, "
            f"jesen pa prinaša dolgotrajnejše deževje."
        ),
        (
            "Kdaj je na Rečici ob Savinji najmanj dežja?",
            f"Najsuše obdobje je pozimi, od januarja do februarja, ko padavine padejo pretežno kot sneg. "
            f"Poletne suše so redke, saj dolino Savinje pogosto dosežejo nevihte iz Alp."
        ),
        (
            "Kaj so rekordne dnevne padavine na Rečici ob Savinji?",
            f"Vse rekordne vrednosti za posamezne dni so objavljene na strani z absolutnimi rekordi postaje IREICA1."
        ),
    ]

    wettest_p = max(range(1, 13), key=lambda m: normals.get(m, {}).get("precip_monthly") or -1)
    kratko_padavine = ""
    if avg_ann is not None and max_year is not None:
        ytd_txt = ""
        if ytd_total is not None and pct is not None:
            ytd_txt = f" Letos je do {fmtd(last_date)} padlo {num(ytd_total, 0)} mm, to je {num(pct, 0)} % povprečja za to obdobje leta."
        kratko_padavine = kratko_html(
            f"na Rečici ob Savinji pade povprečno {num(avg_ann, 0)} mm padavin na leto (najbolj mokro {max_year}: "
            f"{num(ann_prec_full[max_year], 0)} mm, najbolj suho {min_year}: {num(ann_prec_full[min_year], 0)} mm). "
            f"Najdeževnejši mesec je {MES_NOM[wettest_p]} (povprečno {num(normals[wettest_p].get('precip_monthly'), 0)} mm)."
            + ytd_txt, lastmod)

    faq_html = faq_okvir(faq_qa)

    title = "Padavine Rečica ob Savinji — letni in mesečni podatki"
    desc  = (f"Koliko je letos deževalo na Rečici ob Savinji? {num(ytd_total, 0)} mm do {fmtd_short(last_date)}. "
             f"Letne in mesečne količine, rekordi — podatki postaje IREICA1 od 2019."
             if ytd_total is not None else
             f"Klimatologija padavin za Rečico ob Savinji: letne in mesečne količine, "
             f"rekordi in trendi — podatki meteorološke postaje IREICA1 od 2019.")

    schema = (crumbs_schema([("Meteorec", "/"), ("Padavine", None)])
              + webpage_schema(url, title, desc, lastmod)
              + dataset_schema(url, "Klimatologija padavin — Rečica ob Savinji", desc,
                               ["padavine Rečica ob Savinji", "letne padavine Savinjska dolina",
                                "dež Rečica ob Savinji", "padavine Zgornja Savinjska dolina"])
              + faq_schema(faq_qa))

    body = f'''{crumbs_html([("Meteorec", "/"), ("Padavine", None)])}
  <h1 class="page-title">Padavine na Rečici ob Savinji</h1>
  <p class="archive-intro">Klimatološki pregled padavin meteorološke postaje IREICA1
  na Rečici ob Savinji ({ELEV} m n. m.). Letne skupne vrednosti, mesečne norme in rekordi
  na osnovi meritev od novembra 2019.</p>
{kratko_padavine}
{bars_html}
{month_bars_html}

    <h2 id="pogosta-vprasanja-padavine">Pogosta vprašanja o padavinah na Rečici ob Savinji</h2>
{faq_html}

  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji.
  Zadnja posodobitev: {fmtd(last_date)}. Dnevi z nalivom (&gt; 20 mm):
  <a href="/pojavi/naliv/">arhiv nalivov</a>.</p>
  <a class="back-link" href="/rekord/">→ Absolutni rekordi postaje</a>'''

    vrh = vrh or ({"velika": (num(avg_ann, 0), "mm"), "kaj": "Povprečne letne padavine"} if avg_ann is not None else {})
    na_leto = f" Na leto pade povprečno {num(avg_ann, 0)} mm." if avg_ann is not None else ""
    html = okvir_shell(title, desc, url, schema, body, odgovor=(pct_txt + na_leto).strip(), cipi=[("Izmerjeno, postaja IREICA1", None)], **vrh)
    write_page("padavine/index.html", html, force=True)
    sitemap_urls.append((f"{SITE}{url}", lastmod, "weekly", "0.8"))
    print("  → /padavine/index.html")


def gen_temperatura(normals, annual_frost, annual_hot, full_years, last_date, sitemap_urls):
    """Generiraj /temperatura/index.html — hub stran za temperature."""
    url = "/temperatura/"
    lastmod = TODAY.isoformat()

    # Povprečje samo iz polnih let -- glej opombo v gen_klima() / compute_climate().
    ann_frost_full = {y: v for y, v in annual_frost.items() if y in full_years}
    ann_hot_full   = {y: v for y, v in annual_hot.items()   if y in full_years}
    avg_ann_frost = st.mean(ann_frost_full.values()) if ann_frost_full else None
    avg_ann_hot   = st.mean(ann_hot_full.values())   if ann_hot_full   else None

    # Mesečni temperaturni profil
    rows = []
    for mo in range(1, 13):
        nm = normals.get(mo, {})
        rows.append(
            f'    <tr>'
            f'<td>{MES_NOM[mo].capitalize()}</td>'
            f'<td class="cold">{num(nm.get("tempLow"))} °C</td>'
            f'<td>{num(nm.get("tempAvg"))} °C</td>'
            f'<td class="hot">{num(nm.get("tempHigh"))} °C</td>'
            f'<td class="muted">{num(nm.get("frost_days_avg"), 0)}</td>'
            f'<td class="muted">{num(nm.get("hot_days_avg"), 0)}</td>'
            f'</tr>'
        )

    profile_html = (
        '    <h2 id="mesecni-temperaturni-profil">Mesečni temperaturni profil</h2>\n'
        '@@GRAF@@\n    <table class="hub-table">\n'
        '      <thead><tr>'
        '<th>Mesec</th><th>Povp. najnižja</th><th>Povprečna</th>'
        '<th>Povp. najvišja</th><th>Mrzli dni</th><th>Vroči dni</th>'
        '</tr></thead>\n'
        '      <tbody>\n' + "\n".join(rows) + '\n      </tbody>\n'
        '    </table>'
    )

    # tekoče leto in 2019 nista polni: v grafu ju označi zvezdica, da se ne berejo kot trend
    sorted_years = sorted(annual_frost)
    ozn = [f"{y}{'' if y in full_years else '*'}" for y in sorted_years]
    mrz, vro = [annual_frost.get(y, 0) for y in sorted_years], [annual_hot.get(y, 0) for y in sorted_years]
    zvezda = '\n    <p class="muted-note">* Leto še ni končano ali nima vseh meritev, zato ni v povprečju.</p>' if any("*" in o for o in ozn) else ""

    def po_letih(v, barva, kaj):
        return okvir.graf(ozn, v, "", True, barva, f"{kaj} po letih: " + ", ".join(f"{o} {x}" for o, x in zip(ozn, v))) + zvezda
    trends_html = (
        '    <h2 id="mrzli-dnevi-po-letih">Mrzli dnevi (min. ≤ 0 °C) po letih</h2>\n'
        f'    <p>Povprečje: <strong>{num(avg_ann_frost, 0)} dni na leto</strong>.</p>\n' + po_letih(mrz, "--blue", "Mrzli dnevi") + "\n"
        '    <h2 id="vroci-dnevi-po-letih">Vroči dnevi (maks. ≥ 30 °C) po letih</h2>\n'
        f'    <p>Povprečje: <strong>{num(avg_ann_hot, 0)} dni na leto</strong>.</p>\n' + po_letih(vro, "--amber", "Vroči dnevi"))

    faq_qa = [
        (
            "Kakšne so povprečne temperature na Rečici ob Savinji?",
            f"Na Rečici ob Savinji ({ELEV} m n. m., Zgornja Savinjska dolina) so povprečne "
            f"dnevne temperature od {num(normals.get(1, {}).get('tempAvg'))} °C v januarju "
            f"do {num(normals.get(7, {}).get('tempAvg'))} °C v juliju. "
            f"Letno povprečje znaša ok. {num(st.mean(normals[m]['tempAvg'] for m in range(1,13) if normals.get(m, {}).get('tempAvg') is not None))} °C."
        ),
        (
            "Kdaj je na Rečici ob Savinji najtopleje?",
            f"Najtopleje je v juliju in avgustu. Julijski dnevni maksimumi v povprečju dosežejo "
            f"{num(normals.get(7, {}).get('tempHigh'))} °C, absolutni rekord pa je "
            f"{num(normals.get(7, {}).get('abs_max', (None, None))[1])} °C."
        ) if normals.get(7) else (
            "Kdaj je na Rečici ob Savinji najtopleje?",
            "Najtopleje je v juliju in avgustu."
        ),
        (
            "Kdaj na Rečici ob Savinji zmrzuje?",
            f"Temperature pod 0 °C se pojavljajo pretežno od novembra do marca. "
            f"Na leto postaja IREICA1 zabeleži povprečno {num(avg_ann_frost, 0)} dni z mrazom, "
            f"največ v januarju ({num(normals.get(1, {}).get('frost_days_avg'), 0)} dni)."
        ),
        (
            "Koliko vročih dni je na Rečici ob Savinji?",
            f"Vroči dan (maks. ≥ 30 °C) nastopi povprečno {num(avg_ann_hot, 0)}-krat na leto, "
            f"večinoma julija in avgusta. Število vročih dni je v zadnjih letih v porastu."
        ),
    ]

    faq_html = faq_okvir(faq_qa)

    warm_t = max(range(1, 13), key=lambda m: normals.get(m, {}).get("tempAvg") or -99)
    cold_t = min(range(1, 13), key=lambda m: normals.get(m, {}).get("tempAvg") or 99)
    abs_max = max((normals[m]["abs_max"] for m in range(1, 13) if normals.get(m, {}).get("abs_max")), key=lambda t: t[1], default=None)
    abs_min = min((normals[m]["abs_min"] for m in range(1, 13) if normals.get(m, {}).get("abs_min")), key=lambda t: t[1], default=None)
    kratko_temperatura = ""
    if avg_ann_frost is not None and abs_max and abs_min:
        kratko_temperatura = kratko_html(
            f"najtopleje je na Rečici ob Savinji v {MES_LOC[warm_t]} (povprečni dnevni maksimum {num(normals[warm_t].get('tempHigh'))} °C), "
            f"najhladneje v {MES_LOC[cold_t]} (povprečni dnevni minimum {num(normals[cold_t].get('tempLow'))} °C). "
            f"Na leto je povprečno {num(avg_ann_frost, 0)} dni z mrazom (najnižja ≤ 0 °C) in {num(avg_ann_hot, 0)} vročih dni (najvišja ≥ 30 °C). "
            f"Rekordi postaje: {num(abs_max[1])} °C ({fmtd(abs_max[0])}) in {num(abs_min[1])} °C ({fmtd(abs_min[0])}).", lastmod)

    title = "Temperatura Rečica ob Savinji — mesečna povprečja in trendi"
    desc  = (f"Klimatologija temperature za Rečico ob Savinji: mesečna povprečja in ekstremi, "
             f"trend mrzlih in vročih dni — podatki meteorološke postaje IREICA1 od 2019.")

    schema = (crumbs_schema([("Meteorec", "/"), ("Temperatura", None)])
              + webpage_schema(url, title, desc, lastmod)
              + dataset_schema(url, "Klimatologija temperature — Rečica ob Savinji", desc,
                               ["temperatura Rečica ob Savinji", "povprečna temperatura Savinjska dolina",
                                "vroči dnevi Rečica ob Savinji", "mrzli dnevi Savinjska dolina"])
              + faq_schema(faq_qa))

    body = f'''{crumbs_html([("Meteorec", "/"), ("Temperatura", None)])}
  <h1 class="page-title">Temperature na Rečici ob Savinji</h1>
  <p class="archive-intro">Klimatološki pregled temperature meteorološke postaje IREICA1
  na Rečici ob Savinji ({ELEV} m n. m., Zgornja Savinjska dolina).
  Mesečni profili, trend mrzlih in vročih dni ter absolutni rekordi od novembra 2019.</p>
{kratko_temperatura}

{profile_html.replace("@@GRAF@@", graf_mesecev([normals.get(m, {}).get("tempAvg") for m in range(1, 13)], "°", "Povprečna temperatura po mesecih v °C", False, "--red", 1))}
{trends_html}

    <h2 id="pogosta-vprasanja-temperatura">Pogosta vprašanja o temperaturi na Rečici ob Savinji</h2>
{faq_html}

  <p class="muted-note">Vir: postaja IREICA1, Rečica ob Savinji. Zadnji podatek: {fmtd(last_date)}.
  Absoluten temperaturni rekord: <a href="/rekord/">stran rekordov</a>.</p>
  <a class="back-link" href="/rekord/">→ Absolutni rekordi postaje IREICA1</a>'''

    vrh, plos = {}, ""
    if kratko_temperatura:
        vrh = {"velika": (num(normals[warm_t].get("tempHigh")), "°C"), "kaj": f"Povprečna najvišja dnevna temperatura, {MES_NOM[warm_t]}", "cipi": [("Izmerjeno, postaja IREICA1", None)],
               "odgovor": f"Najtopleje je v {MES_LOC[warm_t]}, najhladneje v {MES_LOC[cold_t]}, ko je najnižja dnevna temperatura povprečno <b>{num(normals[cold_t].get('tempLow'))} °C</b>."}
        plos = okvir.kartice(okvir.ploscica("trending-up", "--red", "Najvišja izmerjena", num(abs_max[1]), "°C", fmtd(abs_max[0])),
                             okvir.ploscica("snowflake", "--blue", "Najnižja izmerjena", num(abs_min[1]), "°C", fmtd(abs_min[0])),
                             okvir.ploscica("thermometer", "--cyan", "Mrzli dnevi na leto", num(avg_ann_frost, 0), "", "najnižja temperatura ≤ 0 °C"),
                             okvir.ploscica("sun", "--amber", "Vroči dnevi na leto", num(avg_ann_hot, 0), "", "najvišja temperatura ≥ 30 °C"))
    html = okvir_shell(title, desc, url, schema, body, ploscice=plos, **vrh)
    write_page("temperatura/index.html", html, force=True)
    sitemap_urls.append((f"{SITE}{url}", lastmod, "weekly", "0.8"))
    print("  → /temperatura/index.html")


def gen_teden(history, normals, sitemap_urls):
    """Generiraj /teden/index.html — vremenski povzetek zadnjih 7 dni (vedno osveži)."""
    url = "/teden/"
    lastmod = TODAY.isoformat()

    sorted_dates = sorted(history)
    # Zadnjih 7 polnih dni (ne vključuj danes, če ni vpisano)
    recent = sorted_dates[-7:]
    if not recent:
        return

    start_date = recent[0]
    end_date   = recent[-1]

    # Tdenski povzetek
    t_highs = [history[d]["tempHigh"] for d in recent if history[d].get("tempHigh") is not None]
    t_lows  = [history[d]["tempLow"]  for d in recent if history[d].get("tempLow")  is not None]
    t_avgs  = [history[d]["tempAvg"]  for d in recent if history[d].get("tempAvg")  is not None]
    precips = [history[d]["precipTotal"] for d in recent if history[d].get("precipTotal") is not None]

    week_max   = max(t_highs) if t_highs else None
    week_min   = min(t_lows)  if t_lows  else None
    week_tavg  = st.mean(t_avgs) if t_avgs else None
    week_prec  = sum(precips)    if precips else None

    # Primerjava s klimatološkim povprečjem istih mesecev
    months_in_week = {int(d[5:7]) for d in recent}
    clim_temps = [normals.get(m, {}).get("tempAvg") for m in months_in_week if normals.get(m, {}).get("tempAvg")]
    clim_tavg  = st.mean(clim_temps) if clim_temps else None
    anom = f"{'+' if week_tavg - clim_tavg >= 0 else ''}{num(week_tavg - clim_tavg)} °C" \
           if week_tavg is not None and clim_tavg is not None else None

    # Dnevna tabela
    rows = []
    for ds in recent:
        v = history[ds]
        d = datetime.date.fromisoformat(ds)
        day_name = ["pon","tor","sre","čet","pet","sob","ned"][d.weekday()]
        frost_cls = ' class="frost-row"' if is_frost(v) else (' class="hot-row"' if is_hot(v) else "")
        rows.append(
            f'    <tr{frost_cls}>'
            f'<td><a href="/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:10]}/">'
            f'{day_name}, {d.day}. {MES_NOM[d.month][:3]}.</a></td>'
            f'<td class="cold">{num(v.get("tempLow"))} °C</td>'
            f'<td>{num(v.get("tempAvg"))} °C</td>'
            f'<td class="hot">{num(v.get("tempHigh"))} °C</td>'
            f'<td class="rain">{num(v.get("precipTotal"), 1)} mm</td>'
            f'</tr>'
        )

    table_html = (
        '    <h2 id="po-dnevih">Zadnjih 7 dni po dnevih</h2>\n@@GRAF@@\n    <table class="hub-table day-table">\n'
        '      <thead><tr><th>Dan</th><th>Najnižja</th><th>Povprečna</th>'
        '<th>Najvišja</th><th>Padavine</th></tr></thead>\n'
        '      <tbody>\n' + "\n".join(rows) + '\n      </tbody>\n'
        '    </table>'
    )

    plos = okvir.kartice(*[k for k in (
        okvir.ploscica("trending-up", "--red", "Najvišja temperatura", num(week_max), "°C", "zadnjih 7 dni") if week_max is not None else "",
        okvir.ploscica("snowflake", "--blue", "Najnižja temperatura", num(week_min), "°C", "zadnjih 7 dni") if week_min is not None else "",
        okvir.ploscica("cloud-rain", "--blue", "Skupne padavine", num(week_prec, 1), "mm", "zadnjih 7 dni") if week_prec is not None else "",
        okvir.ploscica("thermometer", "--amber", "Odstopanje temperature", anom.replace(" °C", ""), "°C", "od povprečja meseca") if anom else "") if k])

    title = f"Vreme ta teden na Rečici ob Savinji — {fmtd_short(start_date)} do {fmtd_short(end_date)}"
    desc  = (f"Vremenski povzetek zadnjih 7 dni na Rečici ob Savinji: "
             f"temp. {num(week_min)}–{num(week_max)} °C, padavine {num(week_prec, 1)} mm "
             f"({fmtd_short(start_date)} – {fmtd_short(end_date)}).")

    faq_qa = [
        (
            "Kakšno je bilo vreme ta teden na Rečici ob Savinji?",
            f"Med {fmtd(start_date)} in {fmtd(end_date)} je temperatura na postaji IREICA1 nihala med "
            f"{num(week_min)} in {num(week_max)} °C, padavin je skupaj padlo {num(week_prec, 1)} mm."
        ),
    ]
    if anom:
        faq_qa.append((
            "Je bil ta teden toplejši ali hladnejši od povprečja?",
            f"Povprečna temperatura tega tedna je od klimatološke normale za ta del leta odstopala za {anom}."
        ))
    faq_qa.append((
        "Kako pogosto se ta stran posodobi?",
        "Povzetek zadnjih sedmih dni se osveži vsak dan na podlagi meritev postaje IREICA1."
    ))

    faq_html = "  <h2>Pogosta vprašanja</h2>\n" + faq_okvir(faq_qa)
    visoke = [history[d].get("tempHigh") for d in recent]
    dan7 = [["pon", "tor", "sre", "čet", "pet", "sob", "ned"][datetime.date.fromisoformat(d).weekday()] for d in recent]
    graf7 = "<h3>Najvišja temperatura po dnevih, °C</h3>" + okvir.graf(dan7, visoke, "°", False, "--red", "Najvišja temperatura po dnevih: " + ", ".join(f"{a} {num(b)} °C" for a, b in zip(dan7, visoke)), 1)

    schema = (crumbs_schema([("Meteorec", "/"), ("Ta teden", None)])
              + webpage_schema(url, title, desc, lastmod)
              + faq_schema(faq_qa))

    body = f'''{crumbs_html([("Meteorec", "/"), ("Ta teden", None)])}
  <h1 class="page-title">Vreme ta teden na Rečici ob Savinji</h1>
  <p class="post-meta">{fmtd(start_date)} — {fmtd(end_date)} · postaja IREICA1 · {ELEV} m n. m.</p>

{table_html.replace("@@GRAF@@", graf7)}
{faq_html}

  <p class="muted-note">Povzetek se osveži vsak dan. Vse dnevne meritve so dostopne v
  <a href="/vreme/">arhivu vremena</a>. Klimatološka norma za primerjavo: <a href="/klima/">klima Rečice ob Savinji</a>.
  Zadnja posodobitev: {fmtd(end_date)}.</p>
  <a class="back-link" href="/vreme/">→ Celoten vremenski arhiv</a>'''

    vrh = {}
    if week_tavg is not None:
        raz = week_tavg - clim_tavg if clim_tavg is not None else None
        vrh = {"velika": (num(week_tavg).replace("-", "−"), "°C"), "kaj": f"Povprečna temperatura, {fmtd(start_date)} do {fmtd(end_date)}", "cipi": [("Izmerjeno, postaja IREICA1", None)],
               "odgovor": (f"To je <b>{num(abs(raz))} °C</b> {'nad' if raz >= 0 else 'pod'} povprečjem meseca. " if raz is not None else "") + (f"V sedmih dneh je padlo {num(week_prec, 1)} mm padavin." if week_prec is not None else "")}
    html = okvir_shell(title, desc, url, schema, body, ploscice=plos, **vrh)
    write_page("teden/index.html", html, force=True)
    sitemap_urls.append((f"{SITE}{url}", lastmod, "weekly", "0.7"))
    print("  → /teden/index.html")


def gen_event_page(event, history, sitemap_urls, force=False):
    """Generiraj stran za posamezni vremenski dogodek v /novosti/."""
    slug = event["slug"]
    url  = f"/novosti/{slug}/"
    rel  = f"novosti/{slug}/index.html"
    ds   = event["date"]
    val  = event["value"]
    ev_type = event["type"]
    label   = event["label"]
    extra_html = ""
    # Kdo je izmeril: pri vseh tipih naša postaja, pri snegu ARSO (IREICA1 snega ne meri).
    hero_where  = "IREICA1 · REČICA OB SAVINJI"
    post_meta   = f"Meteorec · postaja IREICA1 · {fmtd(ds)}"
    source_para = (f'Podatki so zajeti iz meritev meteorološke postaje IREICA1 na Rečici ob '
                   f'Savinji ({ELEV} m n. m., Zgornja Savinjska dolina). Vse zgodovinske meritve so dostopne '
                   f'v <a href="/vreme/">arhivu vremena</a> in na <a href="/klima/">strani klimatoloških norm</a>.')

    # Določimo vsebino glede na tip
    if ev_type == "prvi-sneg":
        season     = int(event["slug"].rsplit("-", 1)[1])
        alt        = event.get("alt_m", 428)
        cm         = num(val, 0) if float(val).is_integer() else num(val)
        title      = f"Prva snežna odeja sezone {season}/{season + 1} v Gornjem Gradu"
        desc       = (f"Postaja ARSO v Gornjem Gradu ({alt} m) je {fmtd(ds)} izmerila {cm} cm snežne odeje: "
                      f"prva v {'podatkih sezone' if event.get('gap') else 'sezoni'} {season}/{season + 1}. Vir: ARSO.")
        val_class  = "cold"
        val_unit   = "cm"
        hero_where = f"ARSO · GORNJI GRAD · {alt} M"
        post_meta  = f"Meteorec · vir: ARSO · {fmtd(ds)}"
        if event.get("source") == "odčitek":
            intro_text = (f"Merilnik na postaji ARSO Gornji Grad ({alt} m n. m., 9 km od Rečice) je {fmtd(ds)} "
                          f"{event.get('clock') or ''} pokazal {cm} cm snežne odeje. To je prva snežna odeja (vsaj "
                          f"{num(SNOW_MIN_CM, 0)} cm) na tej postaji "
                          + (f"v podatkih, ki jih imamo od 1. oktobra {season} (glej luknjo spodaj)."
                             if event.get("gap") else f"od 1. oktobra {season}."))
        else:
            intro_text = (f"Dnevni arhiv ARSO za postajo Gornji Grad ({alt} m n. m., 9 km od Rečice) kaže za "
                          f"{fmtd(ds)} {cm} cm snežne odeje. To je prvi dan s snežno odejo (vsaj "
                          f"{num(SNOW_MIN_CM, 0)} cm) na tej postaji od 1. oktobra {season}.")
        gap = event.get("gap")
        gap_html = ""
        if gap:
            live_from = (datetime.date.fromisoformat(gap[1]) + datetime.timedelta(days=1)).isoformat()
            gap_html = (f'    <p class="hub-intro"><b>Luknja v podatkih:</b> za dneve od {fmtd(gap[0])} do {fmtd(gap[1])} '
                        f'nimamo dnevnih podatkov (arhiv ARSO zaostaja, naši odčitki so šele od {fmtd(live_from)}). '
                        f'Ne moremo torej izključiti, da je sneg na tej postaji ležal že prej.</p>\n')
        rows = [(f"Gornji Grad ({alt} m)", f"{cm} cm")]
        for o in event.get("others") or []:
            rows.append((f"{o['name']} ({int(o['alt_m'])} m)", f"{num(o['cm'], 0) if float(o['cm']).is_integer() else num(o['cm'])} cm"))
        extra_html = (
            '  <div class="hub-section">\n'
            '    <table class="stats"><thead><tr><th scope="col">Postaja ARSO</th>'
            '<th scope="col">Višina snežne odeje</th></tr></thead><tbody>\n'
            + "\n".join(f'      <tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in rows)
            + '\n    </tbody></table>\n'
            + gap_html +
            '    <p class="hub-intro">To je višina snežne odeje, ne količina novega snega. Postaja IREICA1 v '
            'Rečici snega ne meri, zato je podatek ARSO, ne naš. Vir: Agencija Republike Slovenije za okolje '
            '(<a href="https://meteo.arso.gov.si/" rel="noopener">ARSO</a>), odčitek za dan '
            f'{fmtd(ds)}. Za razmere glej <a href="/zima/">zimo v dolini</a> in '
            '<a href="/zima/snezna-karta/">snežno karto</a>; to ni uradno opozorilo.</p>\n'
            '  </div>')
        source_para = (f'Višino snežne odeje meri ARSO; postaja IREICA1 ({ELEV} m n. m.) na Rečici ob Savinji snega ne '
                       f'meri. Meritve naše postaje so v <a href="/vreme/">arhivu vremena</a> in na '
                       f'<a href="/klima/">strani klimatoloških norm</a>.')
        link_label = "→ Zima v dolini: sneg, poledica, žled"
        link_url   = "/zima/"

    elif ev_type == "rekord-vrocina":
        title      = f"Rekordna vročina na Rečici ob Savinji — {num(val)} °C ({fmtd(ds)})"
        desc       = (f"Meteorološka postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila novo rekordno temperaturo: {num(val)} °C.")
        val_class  = "hot"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila rekordno visoko temperaturo {num(val)} °C. "
                      f"S tem je bil postavljen nov absolutni temperaturni rekord postaje.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "rekord-mraz":
        title      = f"Rekordni mraz na Rečici ob Savinji — {num(val)} °C ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"rekordno nizko temperaturo: {num(val)} °C.")
        val_class  = "cold"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila rekordno nizko temperaturo {num(val)} °C. "
                      f"S tem je bil dosežen nov temperaturni minimum v zgodovini meritev od novembra 2019.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "rekord-padavine":
        title      = f"Rekordne dnevne padavine na Rečici ob Savinji — {num(val, 1)} mm ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"rekordne dnevne padavine: {num(val, 1)} mm.")
        val_class  = "rain"
        val_unit   = "mm"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila rekordno dnevno količino padavin: {num(val, 1)} mm. "
                      f"To je nova absolutna vrednost v zgodovini meritev.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "rekord-sunki":
        title      = f"Rekordni sunki vetra na Rečici ob Savinji — {num(val, 1)} km/h ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"rekordni sunek vetra: {num(val, 1)} km/h.")
        val_class  = ""
        val_unit   = "km/h"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila rekordni sunek vetra {num(val, 1)} km/h — "
                      f"nov absolutni vetrovni rekord v zgodovini meritev.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type in ("rekord-dneva-vrocina", "rekord-dneva-mraz"):
        prev_val   = event.get("prev_value")
        years      = event.get("years_covered", 0)
        dm_label   = f"{int(ds[8:10])}. {MES_NOM[int(ds[5:7])]}"
        hot        = ev_type == "rekord-dneva-vrocina"
        word       = "najtoplejši" if hot else "najhladnejši"
        title      = f"Rekord za {dm_label} — {'vročina' if hot else 'mraz'} na Rečici ob Savinji, {num(val)} °C ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 je {fmtd(ds)} zabeležila {num(val)} °C — {word} {dm_label} "
                      f"v {years}-letni zgodovini meritev na tem koledarskem dnevu.")
        val_class  = "hot" if hot else "cold"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} izmerila {num(val)} °C — "
                      f"{word} {dm_label} v {years} letih meritev na ta koledarski dan doslej "
                      f"(prejšnji rekord: {num(prev_val)} °C). To ni nujno absolutni rekord postaje, "
                      f"temveč rekord za ta konkretni dan v koledarskem letu.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "prva-zmrzal":
        year       = int(ds[:4])
        title      = f"Prva zmrzal sezone {year}/{year+1} na Rečici ob Savinji ({fmtd(ds)})"
        desc       = (f"Meteorološka postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila prvo zmrzal sezone {year}/{year+1}: {num(val)} °C.")
        val_class  = "cold"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"prvo zmrzal jesensko-zimske sezone {year}/{year+1}. "
                      f"Minimalna temperatura je padla na {num(val)} °C.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "pozna-zmrzal":
        title      = f"Pozna spomladanska zmrzal na Rečici ob Savinji ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} "
                      f"zabeležila pozno spomladansko zmrzal: {num(val)} °C.")
        val_class  = "cold"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"pozno spomladansko zmrzal (min. {num(val)} °C). "
                      f"Pozne zmrzali so po aprilu redke, a ne izjema za Zgornjo Savinjsko dolino.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "prvi-vrocinski-dan":
        year       = int(ds[:4])
        title      = f"Prvič 30 °C v letu {year} na Rečici ob Savinji ({fmtd(ds)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"prvi vroči dan leta {year}: maksimum {num(val)} °C.")
        val_class  = "hot"
        val_unit   = "°C"
        intro_text = (f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila "
                      f"prvi dan leta {year} z maksimalno temperaturo nad 30 °C "
                      f"(doseženo: {num(val)} °C).")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    elif ev_type == "toplotni-val":
        end_d      = event.get("end_date", ds)
        dur        = event.get("duration", 1)
        year       = int(ds[:4])
        title      = f"Toplotni val na Rečici ob Savinji — {dur} dni ({fmtd(ds)}–{fmtd(end_d)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je zabeležila {dur}-dnevni toplotni val "
                      f"({fmtd(ds)}–{fmtd(end_d)}) z maksimalno temperaturo {num(val)} °C.")
        val_class  = "hot"
        val_unit   = "°C"
        intro_text = (f"Od {fmtd(ds)} do {fmtd(end_d)} je meteorološka postaja IREICA1 na Rečici ob Savinji "
                      f"zabeležila {dur} zaporednih vročih dni (maks. temperatura ≥ 30 °C). "
                      f"Koničná temperatura vala je dosegla {num(val)} °C. "
                      f"Toplotni valovi so za kotlino Zgornje Savinjske doline redek, a vedno pogostejši pojav "
                      f"v kontekstu podnebnih sprememb.")
        link_label = "→ Dnevni podatki za začetni dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:10]}/"

    elif ev_type == "susa":
        end_d      = event.get("end_date", ds)
        dur        = int(event.get("duration", event.get("value", 7)))
        title      = f"Sušno obdobje na Rečici ob Savinji — {dur} dni ({fmtd(ds)}–{fmtd(end_d)})"
        desc       = (f"Postaja IREICA1 na Rečici ob Savinji je zabeležila sušno obdobje "
                      f"{dur} zaporednih dni brez padavin ({fmtd(ds)}–{fmtd(end_d)}).")
        val_class  = ""
        val_unit   = "dni"
        intro_text = (f"Od {fmtd(ds)} do {fmtd(end_d)} je Rečica ob Savinji doživela sušno obdobje: "
                      f"{dur} zaporednih dni z manj kot 1 mm padavin. "
                      f"Sušna obdobja poleti so v Zgornji Savinjski dolini redka, "
                      f"saj območje pogosto dosežejo nevihte s Karavank. Daljša sušna obdobja so "
                      f"navadno tesno povezana s toplotnimi valovi in anticiklonskim vremenom.")
        link_label = "→ Dnevni podatki za začetni dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:10]}/"

    elif ev_type == "nevihta":
        title      = f"Nevihta na Rečici ob Savinji — {num(val, 0)} strel ({fmtd(ds)})"
        desc       = (f"Nevihta {fmtd(ds)}: {num(val, 0)} strel v radiju 200 km, najbližja {num(event['closest_km'])} km "
                      f"od postaje IREICA1; izmerjene padavine in sunki vetra.")
        val_class  = ""
        val_unit   = "strel"
        intro_text = (f"Dne {fmtd(ds)} je sistem za beleženje strel (Blitzortung) v radiju 200 km od postaje "
                      f"zabeležil {num(val, 0)} strel, najbližja je udarila {num(event['closest_km'])} km stran.")
        link_label = "→ Dnevni podatki za ta dan"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")
        _h = history.get(ds, {})
        _rows = [("Strele v radiju 200 km", f"{num(val, 0)}"),
                 ("Najbližja strela", f"{num(event['closest_km'])} km")]
        if _h.get("precipTotal") is not None:
            _rows.append(("Padavine (postaja)", f"{num(_h['precipTotal'])} mm"))
        if _h.get("windgustHigh") is not None:
            _rows.append(("Najmočnejši sunek (postaja)", f"{num(_h['windgustHigh'])} km/h"))
        if _h.get("tempHigh") is not None and _h.get("tempLow") is not None:
            _rows.append(("Temperatura dneva", f"{num(_h['tempLow'])} … {num(_h['tempHigh'])} °C"))
        if _h.get("pressureHigh") is not None and _h.get("pressureLow") is not None:
            _rows.append(("Razpon tlaka", f"{num(_h['pressureHigh'] - _h['pressureLow'])} hPa"))
        extra_html = (
            '  <div class="hub-section">\n'
            '    <table class="stats"><tbody>\n'
            + "\n".join(f'      <tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in _rows)
            + '\n    </tbody></table>\n'
            '    <p class="hub-intro">Strele so zbrane v radiju 200 km in štete po <b>dnevih po UTC</b>, '
            'meritve postaje po lokalnem dnevu — razlika je do dve uri. Podatki o strelah so iz omrežja '
            '<a href="https://www.blitzortung.org/" rel="noopener">Blitzortung</a>; število ni popolno, '
            'ker omrežje ne zazna vseh strel. To ni uradno opozorilo; za razmere glej '
            '<a href="/nevihte/">nevihtno napoved</a>.</p>\n'
            '  </div>')

    else:
        title      = f"{label} na Rečici ob Savinji ({fmtd(ds)})"
        desc       = f"Meteorološka postaja IREICA1 je {fmtd(ds)} zabeležila: {label}."
        val_class  = ""
        val_unit   = ""
        intro_text = f"Postaja IREICA1 na Rečici ob Savinji je {fmtd(ds)} zabeležila: {label}."
        link_label = "→ Dnevni podatki"
        link_url   = f"/vreme/{ds[:4]}/{ds[5:7]}/{ds[8:]}/".replace("//", "/")

    _val_d = 0 if val_unit in ("dni", "strel", "cm") else 1
    _hero_date = (f"{fmtd(ds)} – {fmtd(event.get('end_date', ds))}"
                  if event.get("end_date") and event["end_date"] != ds else fmtd(ds))
    hero_html = (
        '  <div class="event-hero">\n'
        f'    <div class="ev-label">{label.upper()} · {hero_where}</div>\n'
        f'    <div class="ev-value {val_class}">{num(val, _val_d)} {val_unit}</div>\n'
        f'    <div class="ev-date">{_hero_date}</div>\n'
        '  </div>'
    )

    # Drobtina: en sam vir za vidni HTML in za BreadcrumbList. Prej je schema
    # uporabljala title[:60], HTML pa label — poleg neujemanja s tem, kar vidi
    # bralec, je rez pri 60 znakih ime odrezal sredi besede ("… 9,3 °C (4. ju").
    novosti_crumbs = [("Meteorec", "/"), ("Novosti", "/novosti/"), (label, None)]
    schema = (crumbs_schema(novosti_crumbs)
              + article_schema(url, title, desc, ds))

    body = f'''{crumbs_html(novosti_crumbs)}
  <h1 class="page-title">{title}</h1>
  <p class="post-meta">{post_meta}</p>

{hero_html}

  <div class="hub-section">
    <p class="hub-intro">{intro_text}</p>
    <p class="hub-intro">{source_para}</p>
  </div>
{extra_html}
  <a class="back-link" href="{link_url}">{link_label}</a>
  <br><a class="back-link" href="/rekord/">→ Absolutni rekordi postaje</a>
  <br><a class="back-link" href="/novosti/">→ Vse novosti</a>'''

    html = page_shell(title, desc, url, schema, body)
    changed = write_page(rel, html, force=force)
    sitemap_urls.append((f"{SITE}{url}", ds, "never", "0.6"))
    return changed


def gen_novosti_index(events_so_far, sitemap_urls):
    """Generiraj /novosti/index.html — seznam vseh event strani."""
    url     = "/novosti/"
    lastmod = TODAY.isoformat()

    # Preberi obstoječe novosti iz sitemap-seo.xml (če obstaja)
    existing_slugs = set(ev["slug"] for ev in events_so_far)

    def _ev_unit(ev):
        t = ev.get("type", "")
        if t == "susa":
            return "dni"
        if t == "toplotni-val":
            return "°C"
        if t == "nevihta":
            return "strel"
        if t == "prvi-sneg":
            return "cm"
        if ev["param"] in ("tempHigh", "tempLow"):
            return "°C"
        if ev["param"] == "precipTotal":
            return "mm"
        return "km/h"

    def _ev_val_d(ev):
        unit = _ev_unit(ev)
        return 0 if unit in ("dni", "strel", "cm") else 1

    cards = []
    for ev in sorted(events_so_far, key=lambda e: e["date"], reverse=True):
        slug   = ev["slug"]
        ev_url = f"/novosti/{slug}/"
        unit   = _ev_unit(ev)
        val_d = _ev_val_d(ev)
        date_str = fmtd(ev["date"])
        if ev.get("end_date") and ev["end_date"] != ev["date"]:
            date_str = f'{fmtd(ev["date"])} – {fmtd(ev["end_date"])}'
        cards.append(
            f'  <a class="novosti-card" href="{ev_url}">\n'
            f'    <div class="nc-title">{ev["label"]} — {num(ev["value"], val_d)} {unit}</div>\n'
            f'    <div class="nc-meta">{date_str} · {ev.get("where") or "IREICA1 · Rečica ob Savinji"}</div>\n'
            f'  </a>'
        )

    cards_html = "\n".join(cards) if cards else '  <p class="muted-note">Ni zabeleženih posebnih vremenskih dogodkov.</p>'

    title = "Vremenski dogodki — Rečica ob Savinji"
    desc  = "Zabeleženi posebni vremenski dogodki meteorološke postaje IREICA1 na Rečici ob Savinji: rekordi, sezonska prva in ekstremni pojavi."

    schema = (crumbs_schema([("Meteorec", "/"), ("Novosti", None)])
              + webpage_schema(url, title, desc, lastmod))

    body = f'''{crumbs_html([("Meteorec", "/"), ("Novosti", None)])}
  <h1 class="page-title">Vremenski dogodki na Rečici ob Savinji</h1>
  <p class="archive-intro">Posebni vremenski dogodki, rekordi in sezonska prva postaje IREICA1
  na Rečici ob Savinji ({ELEV} m n. m.). Samodejno zaznano iz dnevnih meritev.</p>

{cards_html}

  <p class="muted-note">Strani se samodejno ustvarijo ob novih rekordih ali sezonskih prvih.
  Celoten vremenski arhiv: <a href="/vreme/">arhiv vremena</a>.</p>
  <a class="back-link" href="/klima/">→ Klimatološke norme postaje</a>'''

    html = page_shell(title, desc, url, schema, body)
    write_page("novosti/index.html", html, force=True)
    sitemap_urls.append((f"{SITE}{url}", lastmod, "weekly", "0.7"))
    print("  → /novosti/index.html")


# ── Sitemap ────────────────────────────────────────────────────────────────

def write_sitemap(sitemap_urls):
    entries = []
    for loc, lastmod, cf, priority in sitemap_urls:
        entries.append(
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>{cf}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            f"  </url>"
        )
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(entries) + "\n</urlset>\n")
    out = os.path.join(ROOT, "sitemap-seo.xml")
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    return len(entries)


# ── IndexNow ───────────────────────────────────────────────────────────────

def ping_indexnow(urls):
    if not urls:
        return
    payload = json.dumps({
        "host":        "meteorec.si",
        "key":         INDEXNOW_KEY,
        "keyLocation": f"{SITE}/{INDEXNOW_KEY}.txt",
        "urlList":     urls,
    }).encode()
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            print(f"IndexNow: {r.status} — {len(urls)} URL-jev poslano")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        print(f"IndexNow napaka {e.code}: {body}", file=sys.stderr)
    except Exception as e:
        print(f"IndexNow neuspeh: {e}", file=sys.stderr)


# ── Vstopna točka ──────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Pametna SEO rutina za meteorec.si")
    parser.add_argument("--force-events", action="store_true",
                        help="Ustvari event strani, tudi če že obstajajo")
    parser.add_argument("--skip-indexnow", action="store_true",
                        help="Ne pošiljaj obvestila IndexNow")
    args = parser.parse_args()

    print(f"[{TODAY}] Nalagam history.json …")
    history = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    print(f"  → {len(history)} dni podatkov")

    last_date = sorted(history)[-1]
    print(f"  → Zadnji datum: {last_date}")

    print("\nIzračunavam klimatološke norme …")
    normals, annual_precip, annual_frost, annual_hot, full_years = compute_climate(history)

    sitemap_urls = []
    changed_urls = []

    print("\nGeneriram hub strani …")
    gen_klima(normals, annual_precip, annual_frost, annual_hot, full_years, last_date, sitemap_urls)
    changed_urls.append(f"{SITE}/klima/")

    gen_padavine(normals, annual_precip, full_years, last_date, sitemap_urls)
    changed_urls.append(f"{SITE}/padavine/")

    gen_temperatura(normals, annual_frost, annual_hot, full_years, last_date, sitemap_urls)
    changed_urls.append(f"{SITE}/temperatura/")

    print("\nGeneriram tedenski povzetek …")
    gen_teden(history, normals, sitemap_urls)
    changed_urls.append(f"{SITE}/teden/")

    print("\nNalagam katalog novosti …")
    catalog = load_novosti_catalog()
    catalog_by_slug = {ev["slug"]: ev for ev in catalog}

    print("\nIščem nedavne vremenske dogodke …")
    detected = detect_events(history, lookback_days=30)
    detected += detect_heat_waves(history, lookback_days=30)
    detected += detect_droughts(history, lookback_days=30)
    detected += detect_first_snow(lookback_days=30)
    detected += detect_storms(history, fetch_lightning_daily(), lookback_days=int(os.environ.get("STORM_LOOKBACK_DAYS", "14")))
    print(f"  → {len(detected)} zaznanh dogodkov")

    # Združi v katalog (brez duplikatov)
    for ev in detected:
        if ev["slug"] not in catalog_by_slug:
            catalog.append(ev)
            catalog_by_slug[ev["slug"]] = ev
            print(f"  + nov dogodek: {ev['slug']}")

    # Generiraj strani za vse zaznane dogodke (fix: os.path.exists namesto write_page)
    for ev in detected:
        slug = ev["slug"]
        full_path = os.path.join(ROOT, f"novosti/{slug}/index.html")
        if not os.path.exists(full_path) or args.force_events:
            changed = gen_event_page(ev, history, sitemap_urls, force=True)
            if changed:
                changed_urls.append(f"{SITE}/novosti/{slug}/")
                print(f"  → /novosti/{slug}/index.html")
        else:
            # Stran obstaja — dodaj le v sitemap
            sitemap_urls.append((f"{SITE}/novosti/{slug}/", ev["date"], "never", "0.6"))
            print(f"  → /novosti/{slug}/ že obstaja, preskočena")

    # Za vse kataložne dogodke (ne samo zadnjih 30 dni) dodaj sitemap vnose
    detected_slugs = {ev["slug"] for ev in detected}
    for ev in catalog:
        if ev["slug"] not in detected_slugs:
            full_path = os.path.join(ROOT, f"novosti/{ev['slug']}/index.html")
            if os.path.exists(full_path):
                sitemap_urls.append((f"{SITE}/novosti/{ev['slug']}/", ev["date"], "never", "0.6"))

    # Shrani posodobljeni katalog
    save_novosti_catalog(catalog)

    gen_novosti_index(catalog, sitemap_urls)
    changed_urls.append(f"{SITE}/novosti/")

    print("\nPišem sitemap-seo.xml …")
    n = write_sitemap(sitemap_urls)
    print(f"  → {n} URL-jev")
    changed_urls.append(f"{SITE}/sitemap-seo.xml")

    if not args.skip_indexnow:
        print(f"\nObveščam IndexNow ({len(changed_urls)} URL-jev) …")
        ping_indexnow(changed_urls)

    print(f"\n✓ Dokončano. {len(sitemap_urls)} strani v sitemap-seo.xml.")


if __name__ == "__main__":
    main()
