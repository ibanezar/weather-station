#!/usr/bin/env python3
"""
tools/generate_seo_pages.py — Programmatic SEO page generator for Meteorec.si

Generates from history.json:
  /vreme/index.html                     — archive index
  /vreme/YYYY/index.html                — year summary
  /vreme/YYYY/MM/index.html             — month summary
  /vreme/YYYY/MM/DD/index.html          — daily data
  /rekord/index.html                    — all-time records
  /pojavi/index.html                    — phenomena index
  /pojavi/zmrzal/index.html             — frost-day archive
  /pojavi/vroč-dan/index.html           — hot-day archive
  /pojavi/naliv/index.html              — heavy-rain archive
  /pomlad-YYYY/, /poletje-YYYY/ ...     — seasonal summaries
  sitemap-weather.xml                   — sitemap for all generated pages

Generates from app.js (GLOSSARY_TERMS, parsed — not hand-duplicated):
  /slovar/index.html                    — glossary index, grouped by category
  /slovar/<slug>/index.html             — one page per meteorological term

Usage:
  python3 tools/generate_seo_pages.py [--force]
"""
import hashlib, html, json, math, os, sys, re, calendar, datetime, statistics as st, argparse
from collections import defaultdict
from generate_monthly_post import seo_title, PLACE_SAMEAS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asset_version import css_links
import okvir as okvir_strani
from landmarks import add_landmarks
# Klimatološke norme so izpeljane iz ENE funkcije (glej tudi opombo o full_years
# v seo_smart_routine.compute_climate): mesečne in letne arhivske strani tu ter
# hub strani /klima/, /padavine/, /temperatura/ tam morajo primerjati proti isti
# normi. Dva ločena izračuna sta se že enkrat razšla — 1147 mm proti 1377 mm
# povprečnih letnih padavin (popravljeno 20. 8. 2026, SEO audit točka 17).
from seo_smart_routine import compute_climate, wrap_wide_tables
# Ena sama definicija CSS vrstic za vse ovoje strani (glej tools/asset_version.py).
CSS_LINKS = css_links('fonts/fonts.css', 'blog/blog.css', 'vreme/vreme.css')
SITE = "https://meteorec.si"
STATION_ID = "IREICA1"
LAT, LON, ELEV = 46.325779, 14.921137, 366
# Entity-linking za Place-shemo -- register je v generate_monthly_post.py
# (PLACE_SAMEAS), da ga uvozijo tudi generatorji objav brez tveganja krožnega
# uvoza (ta datoteka uvozi seo_title od tam, obratno ne gre).
RECICA_SAMEAS = PLACE_SAMEAS["Rečica ob Savinji"]
RECICA_SAMEAS_JSON = json.dumps(RECICA_SAMEAS, ensure_ascii=False)

# Edini dejanski javni izvoz postajne zgodovine (CC BY 4.0, glej o-postaji.html)
# -- Dataset vozlišča, izpeljana iz iste history.json (rekordi, pojavi, arhiv,
# klimatologija …), naj kažejo distribution sem, ne le tisto na o-postaji.html.
# Strani z drugim virom (crowdsourced prijave, iNaturalist) tega ne dobijo --
# glej klicna mesta.
HISTORY_DISTRIBUTION = {"@type": "DataDownload", "encodingFormat": "application/json",
                         "contentUrl": f"{SITE}/history.json"}
HISTORY_DISTRIBUTION_JSON = json.dumps(HISTORY_DISTRIBUTION, ensure_ascii=False, separators=(",", ":"))
# Dnevni izvoz kot CSV (tools/export_dataset.py): oblika, ki jo razumejo Dataset Search, Zenodo in raziskovalci.
DAILY_CSV_DISTRIBUTION = {"@type": "DataDownload", "encodingFormat": "text/csv",
                          "contentUrl": f"{SITE}/podatki/ireica1-dnevni-podatki.csv"}


def _dataset_doi_url():
    """DOI zapisa na Zenodo iz data/dataset-metadata.json (tools/zenodo_publish.py ga vpiše po objavi); brez njega None."""
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "dataset-metadata.json"), encoding="utf-8") as f:
            d = json.load(f).get("doi")
    except (OSError, ValueError):
        return None
    return f"https://doi.org/{d}" if d else None


_DATASET_DOI_URL = _dataset_doi_url()

MES_NOM = {1:"januar",2:"februar",3:"marec",4:"april",5:"maj",6:"junij",
           7:"julij",8:"avgust",9:"september",10:"oktober",11:"november",12:"december"}
MES_GEN = {1:"januarja",2:"februarja",3:"marca",4:"aprila",5:"maja",6:"junija",
           7:"julija",8:"avgusta",9:"septembra",10:"oktobra",11:"novembra",12:"decembra"}
MES_LOC = {1:"januarju",2:"februarju",3:"marcu",4:"aprilu",5:"maju",6:"juniju",
           7:"juliju",8:"avgustu",9:"septembru",10:"oktobru",11:"novembru",12:"decembru"}

TODAY = datetime.date.today()
CURRENT_YM = TODAY.strftime("%Y-%m")

# ── Formatting helpers ───────────────────────────────────────────────────────

def num(x, d=1):
    if x is None:
        return "—"
    return f"{x:.{d}f}".replace(".", ",")

def fmtd(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{d}. {MES_GEN[m]} {y}"

def load_history():
    return json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))

# ── HTML building blocks ─────────────────────────────────────────────────────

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


# Ikona MeteoZima (sub-brand /zima/ podportala) — gora s snežno mejo + majhna
# snežinka nad drugim vrhom. Isti vizualni jezik kot ic_* spodaj (24×24,
# obris currentColor, ploskev pri nizki prekrivnosti, brez emoji). Uporablja
# jo generate_zima_page.py na svojih treh straneh. NAMENOMA (še) ni med ic_*
# spodaj oz. v app_bottomnav() klicu — vstop v glavno navigacijo je vezan na
# prvi sneg/november (glej CLAUDE.md), ne na datum, ko je bila stran zgrajena.
IC_METEOZIMA = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
                '<path d="M3 19 L9.5 8.5 L12.5 13 L15.5 8 L21 19 Z" fill="currentColor" '
                'fill-opacity=".14" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>'
                '<g stroke="currentColor" stroke-width="1.2" stroke-linecap="round">'
                '<line x1="15.5" y1="4.4" x2="15.5" y2="7.8"/>'
                '<line x1="13.8" y1="5.2" x2="17.2" y2="7"/>'
                '<line x1="17.2" y1="5.2" x2="13.8" y2="7"/></g></svg>')


# Mobile fixed bottom tab bar — same markup as index.html's, kept in sync by
# hand (see blog/blog.css, which every page using this shell loads). `active`
# is derived from the page's own canonical path in page_shell() below, so
# none of this file's 14 page_shell() call sites need to know about it.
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
    # same inconsistency fixed on index.html's own nav (mushroom pages ban
    # emoji icons in their own build notes; this shared component did the
    # opposite). Routed through a() like its siblings, which also means it
    # now picks up active='gobe' correctly — the hand-inlined version never
    # could, since a() is what applies the "active" class.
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
    if canonical == '/rekord/':
        return 'rekord'
    if canonical.startswith('/vreme/') or canonical.startswith('/pojavi/') or canonical.startswith('/slovar/'):
        return 'arhiv'
    return None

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
        item = f'{{"@type":"ListItem","position":{i+1},"name":{json.dumps(name)}'
        if url:
            item += f',"item":"{SITE}{url}"'
        item += "}"
        items.append(item)
    return (f'<script type="application/ld+json">\n'
            f'{{"@context":"https://schema.org","@type":"BreadcrumbList",'
            f'"itemListElement":[{",".join(items)}]}}\n</script>')

def local_date_from_iso(iso):
    """ISO čas (UTC, »…Z« ali »+00:00«) -> lokalni datum (Europe/Ljubljana) kot »YYYY-MM-DD«, sicer None.
    Za `dateModified` strani, ki jo generira cron iz podatkov z lastnim časom nastanka."""
    if not iso:
        return None
    try:
        from zoneinfo import ZoneInfo
        d = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=datetime.timezone.utc)
        return d.astimezone(ZoneInfo("Europe/Ljubljana")).date().isoformat()
    except Exception:
        return None

def webpage_schema(url, title, desc, date_published=None, image=None, speakable=None, date_modified=None):
    """date_modified: datum zadnje vsebinske spremembe (YYYY-MM-DD); samo za strani, kjer je to res znano
    (podatki z lastnim časom nastanka), ne ugibaj ga.
    speakable: seznam CSS selektorjev na strani, ki so kratke, samostojne
    povedi (ne mreža številk/značk) -- glasovni asistent/izvleček jih prebere
    dobesedno. Ne dodajaj je na vsako stran, samo tja, kjer res obstaja tak
    odsek besedila (glej klicna mesta)."""
    full = f"{SITE}{url}"
    img = image or f"{SITE}/og-image.jpg"
    s = (f'{{"@context":"https://schema.org","@type":"WebPage",'
         f'"@id":{json.dumps(full)},"name":{json.dumps(title)},'
         f'"description":{json.dumps(desc)},"url":{json.dumps(full)},'
         f'"image":{json.dumps(img)},'
         f'"inLanguage":"sl","isPartOf":{{"@id":"{SITE}/#website"}},'
         f'"about":{{"@type":"Place","name":"Rečica ob Savinji","sameAs":{RECICA_SAMEAS_JSON},'
         f'"geo":{{"@type":"GeoCoordinates","latitude":{LAT},"longitude":{LON},"elevation":{ELEV}}}}}')
    if date_published:
        s += f',"datePublished":{json.dumps(date_published)}'
    if date_modified:
        s += f',"dateModified":{json.dumps(date_modified)}'
    if speakable:
        s += (f',"speakable":{{"@type":"SpeakableSpecification",'
              f'"cssSelector":{json.dumps(speakable)}}}')
    s += "}"
    return f"<script type=\"application/ld+json\">\n{s}\n</script>"

# Overja slovarskih pojmov na preverjene (ne domnevane) slovenske Wikipedia
# članke -- dodajaj sem šele, ko posamezno povezavo dejansko preveriš.
TERM_SAMEAS = {
    "fen": "https://sl.wikipedia.org/wiki/Fen_(veter)",
}

def defined_term_schema(name, description, url, term_set_url, slug=None):
    full = f"{SITE}{url}"
    data = {
        "@context": "https://schema.org",
        "@type": "DefinedTerm",
        "@id": f"{full}#term",
        "name": name,
        "description": description,
        "url": full,
        "inDefinedTermSet": f"{SITE}{term_set_url}#terms",
        "inLanguage": "sl",
    }
    if slug and slug in TERM_SAMEAS:
        data["sameAs"] = TERM_SAMEAS[slug]
    return (f'<script type="application/ld+json">\n'
            f'{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}\n</script>')


def defined_term_set_schema(name, url, terms):
    """terms: list of (name, description, term_url)"""
    full = f"{SITE}{url}"
    data = {
        "@context": "https://schema.org",
        "@type": "DefinedTermSet",
        "@id": f"{full}#terms",
        "name": name,
        "url": full,
        "inLanguage": "sl",
        "hasDefinedTerm": [
            {"@type": "DefinedTerm", "@id": f"{SITE}{turl}#term", "name": tname, "url": f"{SITE}{turl}"}
            for tname, _, turl in terms
        ],
    }
    return (f'<script type="application/ld+json">\n'
            f'{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}\n</script>')


def faq_schema(qa):
    items = []
    for q, a in qa:
        items.append(
            '{"@type":"Question","name":' + json.dumps(q) +
            ',"acceptedAnswer":{"@type":"Answer","text":' + json.dumps(a) + "}}"
        )
    return ('<script type="application/ld+json">\n'
            '{"@context":"https://schema.org","@type":"FAQPage",'
            '"inLanguage":"sl","mainEntity":[' + ",".join(items) + "]}\n</script>")


def dataset_schema(url, observations):
    """Dataset + nested WeatherObservation nodes for the latest measurements."""
    full = f"{SITE}{url}"
    obs = []
    for o in observations:
        obs.append(
            '{"@type":"PropertyValue","name":' + json.dumps(o["name"]) +
            ',"value":' + json.dumps(o["value"]) +
            (',"unitText":' + json.dumps(o["unit"]) if o.get("unit") else "") + "}"
        )
    return ('<script type="application/ld+json">\n'
            '{"@context":"https://schema.org","@type":"Dataset",'
            f'"@id":"{full}#dataset",'
            '"name":"Vremenske meritve — Rečica ob Savinji (IREICA1)",'
            '"description":"Dnevni arhiv temperature, padavin, vlage in vetra meteorološke '
            'postaje IREICA1 na Rečici ob Savinji od novembra 2019.",'
            '"inLanguage":"sl","keywords":["vreme Rečica ob Savinji",'
            '"vreme Zgornja Savinjska dolina","vremenska postaja Savinjska dolina"],'
            f'"url":"{full}",'
            f'"creator":{{"@id":"{SITE}/#person"}},'
            '"license":"https://creativecommons.org/licenses/by/4.0/",'
            '"isAccessibleForFree":true,'
            f'"distribution":{HISTORY_DISTRIBUTION_JSON},'
            f'"spatialCoverage":{{"@type":"Place","name":"Rečica ob Savinji","sameAs":{RECICA_SAMEAS_JSON},'
            f'"geo":{{"@type":"GeoCoordinates","latitude":{LAT},"longitude":{LON},"elevation":{ELEV}}}}},'
            f'"temporalCoverage":"2019-11-07/..",'
            '"variableMeasured":[' + ",".join(obs) + "]}\n</script>")


def named_dataset_schema(url, name, description, variable_measured=None, temporal_coverage=None,
                          id_suffix="dataset", distribution=None):
    """Compact Dataset node for a derived archive page (records, phenomena …).
    Links back to the Person/DataCatalog entities defined once on the homepage
    via @id reference rather than redefining them, so Google resolves the
    whole site as one connected entity graph (see index.html #person /
    #localbusiness) — feeds Google Dataset Search with minimal duplication.

    includedInDataCatalog carries name+url inline alongside the @id: Google's
    Dataset validator reads each page's JSON-LD on its own and doesn't follow
    an @id back to index.html to find them, so a bare {"@id": ...} reference
    was flagged in Search Console ("Either 'name' or 'url' should be
    specified"). creator doesn't need the same treatment — Person isn't
    checked for required name/url the way DataCatalog is.

    id_suffix: override the "#dataset" @id fragment when a page carries more
    than one distinct Dataset node (e.g. /toca/ has both the crowdsourced
    hail-report archive and the station-based convective-day table) — each
    needs its own @id or they collide.

    distribution: pass HISTORY_DISTRIBUTION when this dataset is genuinely
    derived from history.json (records, phenomena, storm days …). Omit it
    for datasets with no real public export (crowdsourced reports,
    iNaturalist-backed pages) — a distribution claims a downloadable file
    exists; don't assert that where it doesn't."""
    full = f"{SITE}{url}"
    data = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "@id": f"{full}#{id_suffix}",
        "name": name,
        "description": description,
        "url": full,
        "inLanguage": "sl",
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{SITE}/#person"},
        "includedInDataCatalog": {
            "@id": f"{SITE}/#localbusiness",
            "name": "Meteorec — Meteorološka postaja Rečica ob Savinji",
            "url": f"{SITE}/",
        },
        "spatialCoverage": {
            "@type": "Place", "name": "Rečica ob Savinji", "sameAs": RECICA_SAMEAS,
            "geo": {"@type": "GeoCoordinates", "latitude": LAT, "longitude": LON, "elevation": ELEV},
        },
    }
    if temporal_coverage:
        data["temporalCoverage"] = temporal_coverage
    if variable_measured:
        data["variableMeasured"] = variable_measured
    if distribution:
        data["distribution"] = distribution
    return (f'<script type="application/ld+json">\n'
            f'{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}\n</script>')


def archive_dataset_schema(first_date, last_date):
    """Full Dataset node for the /vreme/ archive — same @id used on the homepage
    and /o-postaji.html so Google resolves them as one entity, colocated here
    with the page whose url the other instances already point to."""
    data = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "@id": f"{SITE}/#dataset",
        "name": "Vremenske meritve — Rečica ob Savinji (IREICA1)",
        "alternateName": "Meteorec IREICA1 Weather Dataset",
        "description": ("Dnevni arhiv temperature, padavin, relativne vlage in vetra "
                         f"meteorološke postaje {STATION_ID} na Rečici ob Savinji od {fmtd(first_date)}."),
        "url": f"{SITE}/vreme/",
        "identifier": [STATION_ID] + ([_DATASET_DOI_URL] if _DATASET_DOI_URL else []),
        "inLanguage": "sl",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "isAccessibleForFree": True,
        "keywords": ["vreme Rečica ob Savinji", "vreme Zgornja Savinjska dolina",
                     "vremenska postaja Savinjska dolina"],
        "temporalCoverage": f"{first_date}/..",
        "creator": {"@id": f"{SITE}/#person"},
        "publisher": {"@type": "Organization", "name": "Meteorec", "url": SITE + "/"},
        "spatialCoverage": {
            "@type": "Place",
            "name": "Rečica ob Savinji",
            "sameAs": RECICA_SAMEAS,
            "geo": {"@type": "GeoCoordinates", "latitude": LAT, "longitude": LON, "elevation": ELEV},
        },
        "variableMeasured": [
            {"@type": "PropertyValue", "name": "Temperatura zraka", "unitText": "°C"},
            {"@type": "PropertyValue", "name": "Padavine", "unitText": "mm"},
            {"@type": "PropertyValue", "name": "Relativna vlažnost", "unitText": "%"},
            {"@type": "PropertyValue", "name": "Hitrost vetra", "unitText": "km/h"},
        ],
        # Prej je bil ključ »distribution« v tem slovarju dvakrat (drugi je prepisal prvega): zdaj en seznam, JSON + CSV.
        "distribution": [HISTORY_DISTRIBUTION, DAILY_CSV_DISTRIBUTION],
        "measurementTechnique": "Amaterska vremenska postaja Ecowitt (senzorji na prostem), dnevni povzetek",
    }
    if _DATASET_DOI_URL:
        data["sameAs"] = _DATASET_DOI_URL
    return (f'<script type="application/ld+json">\n'
            f'{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}\n</script>')


def stn_badge():
    return '  <div class="stn-badge"><span></span> IREICA1 · Rečica ob Savinji</div>'

def footer_html(year=None):
    y = year or TODAY.year
    return (f'  <footer class="site-foot">\n'
            f'    <span>© {y} Meteorec · Rečica ob Savinji</span>\n'
            f'    <span><a href="/">Vreme v živo</a> · <a href="/blog/">Blog</a>'
            f' · <a href="/vreme/">Arhiv</a> · <a href="/vreme/mesec/">Po mesecih</a>'
            f' · <a href="/podatki/">Podatki</a>'
            f' · <a href="/vreme-recica-ob-savinji/">Vreme Rečica ob Savinji</a>'
            f' · <a href="/vreme-zgornja-savinjska-dolina/">Vreme Zgornja Savinjska dolina</a>'
            f' · <a href="/tocnost-napovedi/">Točnost napovedi</a></span>\n  </footer>')

def page_shell(title, desc, canonical, head_extras, body_content, year=None, og_image=None, okvir=None, ozko=False, znamka=None):
    """`okvir` je razdelek glavnega menija ("" = noben): stran dobi podobo naslovnice (tools/okvir.py). None pusti staro.
    `znamka` je izdelek z lastnim logotipom in barvami (okvir.ZNAMKE, npr. "gobe")."""
    full_url = f"{SITE}{canonical}"
    y = year or TODAY.year
    img = og_image or f"{SITE}/og-image.jpg"
    # title/desc land inside HTML attributes (content="...") below -- escape
    # so a stray straight quote (e.g. from GLOSSARY_TERMS text) can't break
    # the attribute and truncate the tag (see /slovar/kumulus/ incident).
    body_content = wrap_wide_tables(body_content)
    title_esc = html.escape(seo_title(title))
    og_title_esc = html.escape(title)
    desc_esc = html.escape(desc)
    img_esc = html.escape(img)
    nov = okvir is not None
    slogi = okvir_strani.v_glavi(znamka) if nov else CSS_LINKS
    telo = okvir_strani.telo(body_content, okvir, ozko, znamka) if nov else f"{HEADER}\n{body_content}"
    noga = footer_html(y).replace('<footer class="site-foot"', '<footer class="site-foot" id="noga"') if nov else footer_html(y)
    stran = add_landmarks(f'''<!DOCTYPE html>
{okvir_strani.html_tag(znamka) if nov else '<html lang="sl">'}
<head>
{GTM_HEAD}
<meta charset="UTF-8">
{GA}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_esc}</title>
<link rel="canonical" href="{full_url}">
<link rel="alternate" hreflang="sl" href="{full_url}">
<link rel="alternate" hreflang="x-default" href="{full_url}">
<meta name="description" content="{desc_esc}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="author" content="Filip Eremita">
<meta property="og:type" content="website">
<meta property="og:url" content="{full_url}">
<meta property="og:site_name" content="Meteorec">
<meta property="og:title" content="{og_title_esc}">
<meta property="og:description" content="{desc_esc}">
<meta property="og:image" content="{img_esc}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="sl_SI">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{og_title_esc}">
<meta name="twitter:description" content="{desc_esc}">
<meta name="twitter:image" content="{img_esc}">
{head_extras}
{slogi}
</head>
<body>
{GTM_BODY}
{"" if nov else BLOBS + chr(10)}<div class="wrap">
{telo}
{noga}
</div>
{app_bottomnav(_active_tab_for(canonical))}
{okvir_strani.skripta() + chr(10) if nov else ""}</body>
</html>''')
    if nov:
        return stran
    from strani_okvir import prevleci   # tu, ker strani_okvir prek blog_okvir uvozi to datoteko
    return prevleci(stran, canonical)

def write_page(rel_path, html, force=False):
    full_path = os.path.join(ROOT, rel_path)
    if not force and os.path.exists(full_path):
        return False
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(html)
    return True

# ── Phenomenon detection ─────────────────────────────────────────────────────

# Ti dve sta namenoma zrcalni kopiji istoimenskih funkcij v seo_smart_routine.py
# (od koder uvažamo compute_climate). Pragova morata ostati enaka, sicer bi ista
# stran štela "vroče dni" po enem pravilu, norma zanje pa bi prišla po drugem.
def is_frost(v):
    tl = v.get("tempLow")
    return tl is not None and tl <= 0

def is_hot(v):
    th = v.get("tempHigh")
    ta = v.get("tempAvg")
    if th is not None and th != ta:
        return th >= 30
    return ta is not None and ta >= 25

# Tropska noč: edina definicija na strani je v app.js ("Tropske noči (Tmin ≥ 20 °C)").
def is_tropical_night(v):
    tl = v.get("tempLow")
    return tl is not None and tl >= 20

def is_heavy_rain(v):
    p = v.get("precipTotal")
    return p is not None and p >= 20

def day_badges(v):
    badges = []
    if is_frost(v):
        badges.append(("zmrzal", "❄ Zmrzal", "badge-frost"))
    if is_hot(v):
        badges.append(("vroč-dan", "☀ Vroč dan", "badge-hot"))
    if is_heavy_rain(v):
        badges.append(("naliv", "🌧 Naliv", "badge-rain"))
    return badges

# ── Stats helpers ────────────────────────────────────────────────────────────

def month_stats(entries):
    """entries: list of (date, v) pairs for one month."""
    if not entries:
        return None
    vals = [v for _, v in entries]
    tavg = [v["tempAvg"] for v in vals if v.get("tempAvg") is not None]
    thigh = [v["tempHigh"] for v in vals if v.get("tempHigh") is not None]
    tlow = [v["tempLow"] for v in vals if v.get("tempLow") is not None]
    prec = [v.get("precipTotal", 0) or 0 for v in vals]
    wind = [v["windspeedHigh"] for v in vals if v.get("windspeedHigh") is not None]
    hum = [v["humidityAvg"] for v in vals if v.get("humidityAvg") is not None]
    return {
        "tavg": st.mean(tavg) if tavg else None,
        "tmax": max(thigh) if thigh else (max(tavg) if tavg else None),
        "tmin": min(tlow) if tlow else (min(tavg) if tavg else None),
        "prec_total": sum(prec),
        "prec_days": sum(1 for p in prec if p > 0.2),
        "wind_max": max(wind) if wind else None,
        "hum_avg": st.mean(hum) if hum else None,
        "count": len(entries),
    }

def year_stats(hist, year):
    entries = [(d, v) for d, v in hist.items() if d.startswith(str(year))]
    if not entries:
        return None
    s = month_stats(entries)
    s["months"] = {}
    for m in range(1, 13):
        prefix = f"{year}-{m:02d}"
        me = [(d, v) for d, v in entries if d.startswith(prefix)]
        if me:
            s["months"][m] = month_stats(me)
    return s

# ── Primerjava z normalo ─────────────────────────────────────────────────────
# Besedišče je namenoma isto kot na hub straneh (seo_smart_routine.py):
# temperatura kot predznačeno odstopanje v °C (gen_teden), padavine kot odstotek
# norme s tristopenjskim opisom in pragovoma 105/95 % (gen_padavine). Če se
# jezik razide, ista številka na dveh straneh bere kot dva različna podatka.

def temp_anomaly_txt(actual, normal):
    if actual is None or normal is None:
        return None
    d = actual - normal
    return f"{'+' if d >= 0 else ''}{num(d)} °C"


def precip_anomaly_txt(actual, expected):
    if actual is None or not expected:
        return None
    pct = actual / expected * 100
    if pct >= 105:
        label = "nadpovprečno namočeno"
    elif pct <= 95:
        label = "podpovprečno namočeno"
    else:
        label = "blizu normale"
    return f"{num(pct, 0)} % povprečja — {label}"


# Obe normi se računata iz DEJANSKO POKRITIH DNI, ne iz koledarskega obdobja.
# Brez tega delna obdobja izpadejo kot ekstremi: 2019 ima samo november in
# december, zato bi proti celoletni normi kazalo -6,0 °C in 20 % padavin —
# to ni vreme tistega leta, ampak zima, primerjana s celim letom. Isti razred
# napake kot razhajanje povprečnih padavin, popravljeno v točki 17.

def normal_temp_for_period(entries, normals):
    """Mesečne temperaturne norme, utežene s številom dni z meritvijo v vsakem
    mesecu obdobja."""
    per_month = defaultdict(int)
    for d, v in entries:
        if v.get("tempAvg") is not None:
            per_month[int(d[5:7])] += 1
    tot, cnt = 0.0, 0
    for m, n in per_month.items():
        nm = normals.get(m, {}).get("tempAvg")
        if nm is not None:
            tot += nm * n
            cnt += n
    return tot / cnt if cnt else None


def normal_precip_for_period(entries, normals, year):
    """Mesečne padavinske norme, sorazmerno skrajšane na število dni, ki jih
    obdobje v posameznem mesecu res pokriva."""
    per_month = defaultdict(set)
    for d, _v in entries:
        per_month[int(d[5:7])].add(int(d[8:10]))
    tot, have = 0.0, False
    for m, days in per_month.items():
        pm = normals.get(m, {}).get("precip_monthly")
        if pm is None:
            continue
        tot += pm * (len(days) / calendar.monthrange(year, m)[1])
        have = True
    return tot if have else None


# Mesec se uvrsti samo med ENAKE mesece drugih let, ki so skoraj polni — delni
# mesec (začetek arhiva novembra 2019, tekoči mesec) ni primerljiv. Tekoči mesec
# se zato ne uvršča; njegova stran ima »do zdaj« le odstopanje od norme.
RANK_MIN_DAYS = 25
# Mestnik množine (»med 7 septembri«) — Python nima sklanjatve, zato tabela.
MES_NOM_PL = {1:"januarji",2:"februarji",3:"marci",4:"aprili",5:"maji",6:"juniji",
              7:"juliji",8:"avgusti",9:"septembri",10:"oktobri",11:"novembri",12:"decembri"}
MONTH_SUMMARY_MARK = 'class="archive-intro month-summary"'


def month_rank(by_month, y, m, key):
    """(mesto, število primerljivih let) za mesec y-m po ključu iz month_stats,
    padajoče (1 = najtoplejši/najbolj moker). None, če mesec ni primerljiv ali je
    primerljivih let manj kot tri — »2. od 2« ni podatek."""
    vals = {}
    for ym, entries in by_month.items():
        if int(ym[5:7]) != m or len(entries) < RANK_MIN_DAYS:
            continue
        s = month_stats(sorted(entries))
        if s and s.get(key) is not None:
            vals[int(ym[:4])] = s[key]
    if y not in vals or len(vals) < 3:
        return None
    mine = vals[y]
    return 1 + sum(1 for v in vals.values() if v > mine), len(vals)


def rank_phrase(rank, adj_top, adj_bottom):
    """»najtoplejši«, »3. najtoplejši«, »najhladnejši« … od n let."""
    pos, n = rank
    if n % 2 and pos == (n + 1) // 2:
        return None
    if pos == 1:
        return adj_top
    if pos == n:
        return adj_bottom
    if pos <= n // 2:
        return f"{pos}. {adj_top}"
    return f"{n - pos + 1}. {adj_bottom}"


def month_summary(y, m, s, by_month, t_anom, p_anom, partial, hot_d, hot_v, pr_d, pr_v):
    """Odstavek »na kratko« in FAQ za mesečno stran — iste številke kot tabele
    na strani, brez modela (stran mora biti reproducibilna)."""
    label = f"{MES_NOM[m].capitalize()} {y}"
    t_rank = None if partial else month_rank(by_month, y, m, "tavg")
    p_rank = None if partial else month_rank(by_month, y, m, "prec_total")
    bits = [f"povprečna temperatura {num(s['tavg'])} °C"]
    if t_anom and t_anom.lstrip("+-") == "0,0 °C":
        bits[-1] += " (enako kot norma)"
    elif t_anom:
        warmer = not t_anom.startswith("-")
        bits[-1] += f" (<strong>{t_anom.lstrip('+-')}</strong> {'nad' if warmer else 'pod'} normo)"
    bits.append(f"{num(s['prec_total'])} mm padavin v {s['prec_days']} deževnih dneh")
    lead = f"{label} na Rečici ob Savinji {'doslej' if partial else 'na kratko'}"
    text = f"{lead}: " + ", ".join(bits) + "."
    t_ph = t_rank and rank_phrase(t_rank, 'najtoplejši', 'najhladnejši')
    p_ph = p_rank and rank_phrase(p_rank, 'najbolj namočen', 'najbolj suh')
    if t_rank:
        text += (f" Med {t_rank[1]} {MES_NOM_PL[m]}, odkar postaja meri, je bil "
                 + (f"{t_ph}." if t_ph else "po temperaturi točno na sredini."))
    if p_rank:
        text += (f" Po padavinah je bil " + (f"{p_ph}." if p_ph else "točno na sredini."))

    qa = []
    if t_anom and t_anom.lstrip("+-") == "0,0 °C":
        a = (f"Ne, bil je povprečen. Povprečna temperatura {MES_GEN[m]} {y} je bila "
             f"{num(s['tavg'])} °C, enako kot dolgoletno povprečje postaje IREICA1")
    elif t_anom:
        warmer = not t_anom.startswith("-")
        a = (f"{'Da' if warmer else 'Ne'}. Povprečna temperatura {MES_GEN[m]} {y} je bila "
             f"{num(s['tavg'])} °C, kar je {t_anom.lstrip('+-')} {'nad' if warmer else 'pod'} "
             f"dolgoletnim povprečjem postaje IREICA1")
    if t_anom:
        if t_ph:
            a += f"; {t_ph} {MES_NOM[m]} med {t_rank[1]} leti meritev"
        qa.append((f"Ali je bil {MES_NOM[m]} {y} na Rečici ob Savinji toplejši od povprečja?", a + "."))
    a = f"{MES_GEN[m].capitalize()} {y} je {'doslej ' if partial else ''}padlo {num(s['prec_total'])} mm padavin"
    if p_anom:
        a += f" ({p_anom})"
    if pr_d and pr_v:
        a += f"; največ {fmtd(pr_d)}, {num(pr_v)} mm"
    qa.append((f"Koliko padavin je padlo {MES_GEN[m]} {y}?", a + "."))
    if hot_d and hot_v is not None:
        qa.append((f"Kateri je bil najtoplejši dan {MES_GEN[m]} {y}?",
                   f"Najvišja temperatura {MES_GEN[m]} {y} je bila {num(hot_v)} °C, "
                   f"izmerjena {fmtd(hot_d)} na postaji IREICA1 na Rečici ob Savinji."))
    return text, qa


def norm_note(full_years):
    """Norma je iz ~6 let meritev, ne iz 30-letne klimatološke serije — to mora
    biti povedano povsod, kjer se primerja (isto kot /klima/)."""
    if not full_years:
        return ""
    return (f"Norma je povprečje {len(full_years)} polnih let meritev postaje "
            f"({full_years[0]}–{full_years[-1]}), ne 30-letna klimatološka serija.")


# ── Sitemap accumulator ──────────────────────────────────────────────────────

def sitemap_entry(loc, lastmod, changefreq, priority, image=None):
    return (loc, lastmod, changefreq, priority, image)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE GENERATORS
# ═══════════════════════════════════════════════════════════════════════════════

def index_by_mmdd(hist):
    """Indeks MM-DD → [(datum, zapis), …], zgrajen ENKRAT.

    Isto-koledarski-dan logika je v repozitoriju že v štirih skriptih kot vrstica
    `d[5:] == mmdd` (generate_daily_fact.py ×2, inject_record_watch.py,
    seo_smart_routine.py). Peta kopija bi bila napaka — poleg tega bi filtriranje
    celotne zgodovine za vsako od 2464 dnevnih strani posebej pomenilo kvadratno
    delo. Dnevi z `src == "era5"` so modelska ocena, ne meritev, zato jih ta
    indeks izpusti — enako kot to že dela inject_record_watch.py.
    """
    idx = defaultdict(list)
    for d, v in hist.items():
        if v.get("src") == "era5":
            continue
        idx[d[5:]].append((d, v))
    for k in idx:
        idx[k].sort()
    return idx


def same_day_section(mmdd_days, date, m, d):
    """Razdelek »Ta dan v drugih letih« za eno dnevno stran.

    Leta brez meritve se preprosto ne pojavijo — manjkajočega leta ne izpisujemo
    kot 0 ali prazno vrstico, ker bi to bralo kot izmerjena vrednost.
    """
    others = [(dd, vv) for dd, vv in mmdd_days
              if dd != date and vv.get("tempHigh") is not None]
    if len(others) < 2:
        return ""

    rows = []
    for dd, vv in others:
        yy = int(dd[:4])
        prec = vv.get("precipTotal")
        rows.append(
            f'      <tr><td><a href="/vreme/{yy}/{m:02d}/{d:02d}/">{yy}</a></td>'
            f'<td>{num(vv.get("tempHigh"))} °C</td>'
            f'<td>{num(vv.get("tempLow"))} °C</td>'
            f'<td>{num(prec) if prec is not None else "—"} mm</td></tr>')

    warm = max(others, key=lambda x: x[1]["tempHigh"])
    lows = [(dd, vv) for dd, vv in others if vv.get("tempLow") is not None]
    cold = min(lows, key=lambda x: x[1]["tempLow"]) if lows else None
    note = (f'Najtoplejši {d}. {MES_NOM[m]} v arhivu postaje: '
            f'<strong>{num(warm[1]["tempHigh"])} °C</strong> ({warm[0][:4]})')
    if cold:
        note += (f', najhladnejši pa <strong>{num(cold[1]["tempLow"])} °C</strong> '
                 f'({cold[0][:4]})')
    return f'''  <h2>Ta dan v drugih letih</h2>
  <p>{note}.</p>
  <div class="table-scroll" tabindex="0">
  <table class="data-table">
    <caption>Isti koledarski dan ({d}. {MES_NOM[m]}) v drugih letih meritev postaje IREICA1.</caption>
    <thead><tr><th>Leto</th><th>Najvišja</th><th>Najnižja</th><th>Padavine</th></tr></thead>
    <tbody>
{chr(10).join(rows)}
    </tbody>
  </table>
  </div>'''


def gen_daily_pages(hist, force, sitemap_urls):
    dates = sorted(hist.keys())
    mmdd_idx = index_by_mmdd(hist)
    written = skipped = 0
    for i, date in enumerate(dates):
        v = hist[date]
        y, m, d = int(date[:4]), int(date[5:7]), int(date[8:10])
        ym = date[:7]
        url = f"/vreme/{y}/{m:02d}/{d:02d}/"
        rel = f"vreme/{y}/{m:02d}/{d:02d}/index.html"

        # Skip if historical and already exists
        is_current_month = (ym == CURRENT_YM)
        if not force and not is_current_month and os.path.exists(os.path.join(ROOT, rel)):
            skipped += 1
            sitemap_urls.append(sitemap_entry(SITE + url, date, "monthly", "0.4"))
            continue

        prev_d = dates[i - 1] if i > 0 else None
        next_d = dates[i + 1] if i < len(dates) - 1 else None

        # Naslov NE sme posnemati glavne poizvedbe. Prej je bil vzorec
        # "Vreme <datum> — Rečica ob Savinji" na 2 462 dnevnih, 94 mesečnih in
        # 9 letnih straneh — strukturno enak poizvedbi »vreme rečica ob savinji«
        # (1,8K/mes.). Semrush je pokazal ~20 teh strani, kako zanjo tekmujejo na
        # pozicijah 44–93, medtem ko je namenska /vreme-recica-ob-savinji/ obtičala
        # na 18. Kraj ostane v opisu, drobtinicah in vsebini; iz naslova gre ven,
        # da te strani ciljajo svojo poizvedbo (»vreme 8. avgust 2023«), ne tuje.
        title = f"Vreme {d}. {MES_GEN[m]} {y} — arhiv postaje IREICA1"
        desc = (f"Vremenski podatki za {d}. {MES_GEN[m]} {y} na Rečici ob Savinji: "
                f"povp. temperatura {num(v.get('tempAvg'))} °C, "
                f"padavine {num(v.get('precipTotal', 0))} mm. Postaja IREICA1.")

        crumbs = [
            ("Meteorec", "/"),
            ("Vremenski arhiv", "/vreme/"),
            (str(y), f"/vreme/{y}/"),
            (f"{MES_NOM[m].capitalize()} {y}", f"/vreme/{y}/{m:02d}/"),
            (f"{d}. {MES_GEN[m]}", None),
        ]

        # Stats table rows
        rows = []
        if v.get("tempAvg") is not None:
            rows.append(("Povprečna temperatura", f"{num(v['tempAvg'])} °C"))
        if v.get("tempHigh") is not None and v["tempHigh"] != v.get("tempAvg"):
            rows.append(("Najvišja temperatura", f"{num(v['tempHigh'])} °C"))
        if v.get("tempLow") is not None and v["tempLow"] != v.get("tempAvg"):
            rows.append(("Najnižja temperatura", f"{num(v['tempLow'])} °C"))
        rows.append(("Padavine", f"{num(v.get('precipTotal', 0))} mm"))
        # Neogrevan dežemer: sneg/ivje, ki je obležalo v lijaku, se stali pozneje in je zapisano kot dež
        # (tools/melt_precip.py, ocena). Polje manjka za dneve brez izračuna; 0 ne prikažemo.
        if (v.get("precipMelt") or 0) >= 0.1:
            rows.append(("od tega taljenje snega v dežemeru",
                         f"{num(v['precipMelt'])} mm (ocena: sneg ali ivje iz lijaka, ne novih padavin)"))
        # Isti popravek kot na /rekord/: "windgustHigh" (sunek) je pravi vir za
        # oznako "sunek vetra"; "windspeedHigh" (najvišja sprotna hitrost) je
        # samo nadomestek za dneve pred uvedbo tega polja.
        gust_val = v.get("windgustHigh")
        if gust_val is not None:
            rows.append(("Najmočnejši sunek vetra", f"{num(gust_val)} km/h"))
        elif v.get("windspeedHigh") is not None:
            rows.append(("Najvišja izmerjena hitrost vetra", f"{num(v['windspeedHigh'])} km/h"))
        if v.get("windspeedAvg") is not None:
            rows.append(("Povprečna hitrost vetra", f"{num(v['windspeedAvg'])} km/h"))
        if v.get("humidityAvg") is not None:
            rows.append(("Povprečna relativna vlažnost", f"{num(v['humidityAvg'], 0)} %"))
        rows_html = "\n".join(f'      <tr><th>{k}</th><td>{r}</td></tr>' for k, r in rows)

        # Phenomenon badges
        badges = day_badges(v)
        badges_html = ""
        if badges:
            badge_links = " ".join(
                f'<a href="/pojavi/{slug}/" class="{cls}">{label}</a>'
                for slug, label, cls in badges
            )
            badges_html = f'  <div class="badges">{badge_links}</div>\n'

        # Day navigation
        def day_link(dd, label):
            if not dd:
                return f'<span></span>'
            dy, dm, ddd = int(dd[:4]), int(dd[5:7]), int(dd[8:10])
            return f'<a href="/vreme/{dy}/{dm:02d}/{ddd:02d}/">{label}</a>'

        nav_html = (f'  <nav class="day-nav" aria-label="Navigacija po dnevih">\n'
                    f'    {day_link(prev_d, f"← {int(prev_d[8:10])}. {MES_GEN[int(prev_d[5:7])]}" if prev_d else "")}\n'
                    f'    <a href="/vreme/{y}/{m:02d}/">{MES_NOM[m].capitalize()} {y}</a>\n'
                    f'    {day_link(next_d, f"{int(next_d[8:10])}. {MES_GEN[int(next_d[5:7])]} →" if next_d else "")}\n'
                    f'  </nav>')

        same_day_html = same_day_section(mmdd_idx.get(date[5:], []), date, m, d)

        schema = "\n".join([webpage_schema(url, title, desc, date), crumbs_schema(crumbs)])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">{d}. {MES_NOM[m]} {y}</h1>
  <p class="post-meta">Meritve postaje IREICA1 · {ELEV} m n. m. · Rečica ob Savinji</p>
{badges_html}  <h2>Vremenski podatki</h2>
  <table class="stats">
{rows_html}
  </table>
{same_day_html}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.), Savinjska dolina.
  Meritve so dnevni povzetki.</p>
{nav_html}'''

        html = page_shell(title, desc, url, schema, body, y)
        if write_page(rel, html, force=True):
            written += 1
        sitemap_urls.append(sitemap_entry(SITE + url, date, "monthly", "0.4"))

    return written, skipped


def gen_monthly_pages(hist, force, sitemap_urls, normals, full_years):
    # Group by YYYY-MM
    by_month = defaultdict(list)
    for date, v in hist.items():
        by_month[date[:7]].append((date, v))

    written = 0
    for ym in sorted(by_month.keys()):
        y, m = int(ym[:4]), int(ym[5:7])
        entries = sorted(by_month[ym])
        s = month_stats(entries)
        if not s:
            continue

        url = f"/vreme/{y}/{m:02d}/"
        rel = f"vreme/{y}/{m:02d}/index.html"
        lastmod = entries[-1][0]
        is_current = (ym == CURRENT_YM)

        # Stran brez povzetka (pred 1. 10. 2026) se enkrat prepiše; uvrstitev
        # zaključenega meseca se spremeni le, ko pride nov enak mesec, kar je
        # tudi tekoči mesec naslednje leto — zato se prepiše vsakič, ko je
        # tekoči mesec isti kot ta (sicer bi stara stran trdila staro mesto).
        path = os.path.join(ROOT, rel)
        same_month_now = (m == int(CURRENT_YM[5:7]))
        if (not force and not is_current and not same_month_now and os.path.exists(path)
                and MONTH_SUMMARY_MARK in open(path, encoding="utf-8").read()):
            sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.6"))
            continue

        dim = calendar.monthrange(y, m)[1]
        partial = s["count"] < dim
        title = f"Vreme {MES_NOM[m]} {y} — dnevne meritve, padavine"
        desc = (f"{MES_NOM[m].capitalize()} {y} na Rečici ob Savinji: povp. temperatura "
                f"{num(s['tavg'])} °C in {num(s['prec_total'])} mm padavin. "
                f"Mesečni pregled postaje IREICA1.")
        intro = (f'  <p class="archive-intro">Kakšno je bilo vreme {MES_GEN[m]} {y} na Rečici ob Savinji? '
                  f'Spodaj so dnevne meritve temperature, padavin, vetra in vremenskih pojavov s postaje '
                  f'IREICA1 — povprečna temperatura je bila {num(s["tavg"])} °C, skupaj je padlo '
                  f'{num(s["prec_total"])} mm padavin.</p>')

        # ── Primerjava z normalo (SEO audit točka 33) ────────────────────────
        t_anom = temp_anomaly_txt(s["tavg"], normal_temp_for_period(entries, normals))
        p_anom = precip_anomaly_txt(s["prec_total"],
                                     normal_precip_for_period(entries, normals, y))
        anom_rows = []
        if t_anom:
            anom_rows.append(f'    <tr><th>Temperatura glede na normo</th>'
                             f'<td class="record-val">{t_anom}</td></tr>')
        if p_anom:
            anom_rows.append(f'    <tr><th>Padavine glede na normo{" (do zdaj)" if partial else ""}</th>'
                             f'<td class="record-val">{p_anom}</td></tr>')
        anom_html = ""
        if anom_rows:
            anom_html = ('  <h2>Primerjava z dolgoletnim povprečjem</h2>\n'
                         '  <table class="stats">\n' + "\n".join(anom_rows) + '\n  </table>\n'
                         f'  <p class="muted-note">{norm_note(full_years)}</p>')

        # ── Ekstremi meseca (SEO audit točka 32) ─────────────────────────────
        # Snežnih dni tu ni: history.json nima nobenega polja o snegu, zato jih
        # ne izpisujemo niti kot oceno.
        def md_link(d, val_str):
            if not d or val_str is None:
                return "—"
            dd = int(d[8:10])
            return f'{val_str} (<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}. {MES_GEN[m]}</a>)'

        hi_c = [(d, v["tempHigh"]) for d, v in entries if v.get("tempHigh") is not None]
        lo_c = [(d, v["tempLow"]) for d, v in entries if v.get("tempLow") is not None]
        pr_c = [(d, v["precipTotal"]) for d, v in entries if v.get("precipTotal") is not None]
        hi_d, hi_v = max(hi_c, key=lambda x: x[1]) if hi_c else (None, None)
        lo_d, lo_v = min(lo_c, key=lambda x: x[1]) if lo_c else (None, None)
        pr_d, pr_v = max(pr_c, key=lambda x: x[1]) if pr_c else (None, None)
        m_hot = sum(1 for _, v in entries if is_hot(v))
        m_frost = sum(1 for _, v in entries if is_frost(v))
        m_trop = sum(1 for _, v in entries if is_tropical_night(v))

        m_extra = []
        if m_trop:
            m_extra.append(f'    <tr><th>Tropske noči (Tmin ≥ 20 °C)</th>'
                           f'<td class="record-val">{m_trop}</td></tr>')
        # Sunek vetra: windgustHigh manjka za prvih ~490 dni arhiva, zato vrstica
        # odpade, namesto da bi izpisala prazno vrednost.
        if s.get("wind_max") is not None:
            m_extra.append(f'    <tr><th>Najvišja izmerjena hitrost vetra</th>'
                           f'<td class="record-val">{num(s["wind_max"])} km/h</td></tr>')

        month_extremes = f'''  <h2>Ekstremi {MES_GEN[m]} {y}</h2>
  <table class="stats">
    <tr><th>Najtoplejši dan</th><td class="record-val">{md_link(hi_d, f"{num(hi_v)} °C" if hi_v is not None else None)}</td></tr>
    <tr><th>Najhladnejši dan</th><td class="record-val">{md_link(lo_d, f"{num(lo_v)} °C" if lo_v is not None else None)}</td></tr>
    <tr><th>Dan z največ padavinami</th><td class="record-val">{md_link(pr_d, f"{num(pr_v)} mm" if pr_v is not None else None)}</td></tr>
    <tr><th>Vroči dnevi</th><td class="record-val">{m_hot}</td></tr>
    <tr><th>Dnevi z zmrzaljo</th><td class="record-val">{m_frost}</td></tr>
{chr(10).join(m_extra)}
  </table>'''

        summary_txt, qa = month_summary(
            y, m, s, by_month, t_anom, p_anom, partial, hi_d, hi_v, pr_d, pr_v)
        summary_html = f'  <p class="archive-intro month-summary">{summary_txt}</p>'
        faq_html = ("  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
            f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
        ) + "\n  </div>")

        crumbs = [
            ("Meteorec", "/"),
            ("Vremenski arhiv", "/vreme/"),
            (str(y), f"/vreme/{y}/"),
            (f"{MES_NOM[m].capitalize()} {y}", None),
        ]

        # Previous / next month nav
        def prev_next_month(y, m):
            pm = m - 1 if m > 1 else 12
            py = y if m > 1 else y - 1
            nm = m + 1 if m < 12 else 1
            ny = y if m < 12 else y + 1
            pm_key = f"{py}-{pm:02d}"
            nm_key = f"{ny}-{nm:02d}"
            all_months = sorted(by_month.keys())
            prev_url = f"/vreme/{py}/{pm:02d}/" if pm_key in all_months else None
            next_url = f"/vreme/{ny}/{nm:02d}/" if nm_key in all_months else None
            return prev_url, next_url, py, pm, ny, nm

        prev_url, next_url, py, pm, ny, nm = prev_next_month(y, m)

        def mnav(url_p, label_p, url_n, label_n):
            left = f'<a href="{url_p}">{label_p}</a>' if url_p else '<span></span>'
            right = f'<a href="{url_n}">{label_n}</a>' if url_n else '<span></span>'
            return (f'  <nav class="month-nav" aria-label="Navigacija po mesecih">\n'
                    f'    {left}\n'
                    f'    <a href="/vreme/{y}/">{y}</a>\n'
                    f'    {right}\n  </nav>')

        nav_html = mnav(
            prev_url, f"← {MES_NOM[pm].capitalize()} {py}",
            next_url, f"{MES_NOM[nm].capitalize()} {ny} →"
        )

        # Stat cards
        cards = f'''  <div class="stat-grid">
    <div class="stat-card c-temp">
      <div class="sc-label">Povp. temperatura</div>
      <div class="sc-val">{num(s['tavg'])} °C</div>
      <div class="sc-sub">{s['count']} dni meritev</div>
    </div>
    <div class="stat-card c-up">
      <div class="sc-label">Najvišja temp.</div>
      <div class="sc-val">{num(s['tmax'])} °C</div>
    </div>
    <div class="stat-card c-down">
      <div class="sc-label">Najnižja temp.</div>
      <div class="sc-val">{num(s['tmin'])} °C</div>
    </div>
    <div class="stat-card c-rain">
      <div class="sc-label">Padavine skupaj</div>
      <div class="sc-val">{num(s['prec_total'])} mm</div>
      <div class="sc-sub">{s['prec_days']} deževnih dni</div>
    </div>
  </div>'''

        # Day-by-day table
        day_rows = []
        for date, v in entries:
            dd = int(date[8:10])
            badges = day_badges(v)
            row_class = " frost-row" if is_frost(v) else (" hot-row" if is_hot(v) else "")
            badge_str = " ".join(f'<span class="{cls}">{lbl}</span>' for _, lbl, cls in badges)
            day_rows.append(
                f'      <tr class="{row_class}">'
                f'<td><a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}.</a></td>'
                f'<td>{num(v.get("tempAvg"))} °C</td>'
                f'<td>{num(v.get("tempLow"))} °C</td>'
                f'<td>{num(v.get("tempHigh"))} °C</td>'
                f'<td>{num(v.get("precipTotal", 0))} mm</td>'
                f'<td>{num(v.get("windspeedHigh"))} km/h</td>'
                f'<td>{badge_str}</td>'
                f'</tr>'
            )
        day_table = (
            '  <table class="stats day-table">\n'
            '    <thead><tr><th>Dan</th><th>Povp. T</th><th>Min T</th><th>Max T</th>'
            '<th>Padavine</th><th>Sunek</th><th>Pojavi</th></tr></thead>\n'
            '    <tbody>\n' + "\n".join(day_rows) + '\n    </tbody>\n  </table>'
        )

        partial_note = ""
        if partial:
            partial_note = (f'  <div class="partial-note">\n'
                           f'    Podatki do {int(entries[-1][0][8:10])}. {MES_GEN[m]} {y} '
                           f'({s["count"]} od {dim} dni) — mesec še ni zaključen.\n  </div>\n')

        schema = "\n".join([webpage_schema(url, title, desc, entries[0][0]), crumbs_schema(crumbs), faq_schema(qa)])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vreme {MES_NOM[m]} {y} na Rečici ob Savinji</h1>
  <p class="post-meta">Meritve postaje IREICA1 · {ELEV} m n. m. · Savinjska dolina</p>
{intro}
{summary_html}
{partial_note}{cards}
{anom_html}
{month_extremes}
  <h2>Dnevi v mesecu</h2>
{day_table}
  <p class="muted-note">Temperatura je dnevno povprečje. Padavine so dnevna vsota. Prikazana je tudi max. hitrost sunka vetra.</p>
{faq_html}
{nav_html}'''

        html = page_shell(title, desc, url, schema, body, y)
        write_page(rel, html, force=True)
        written += 1
        cf = "weekly" if is_current else "monthly"
        sitemap_urls.append(sitemap_entry(SITE + url, lastmod, cf, "0.6"))

    return written


def gen_yearly_pages(hist, force, sitemap_urls, normals, full_years):
    years = sorted({d[:4] for d in hist})
    written = 0

    for yr in years:
        y = int(yr)
        s = year_stats(hist, y)
        if not s:
            continue

        url = f"/vreme/{y}/"
        rel = f"vreme/{y}/index.html"
        lastmod = max(d for d in hist if d.startswith(yr))
        is_current = (y == TODAY.year)

        if not force and not is_current and os.path.exists(os.path.join(ROOT, rel)):
            sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.7"))
            continue

        # Tekoče leto še ni končano — kartice "letna temperatura/padavine" bi
        # brez opombe zavajale (leto še ni odigrano), enako kot smo popravili
        # na /padavine/. Pretekla, zaključena leta ohranijo prvotno oznako.
        temp_label = "Povp. temp. (do zdaj)" if is_current else "Letna povp. temp."
        rain_label = "Padavine (do zdaj)" if is_current else "Letne padavine"

        title = f"Vreme Rečica ob Savinji {y} — temperatura, padavine"
        desc = (f"Vremenski pregled leta {y} na Rečici ob Savinji: {'doslej ' if is_current else ''}povprečna "
                f"temperatura {num(s['tavg'])} °C in {num(s['prec_total'])} mm padavin"
                f"{'' if is_current else ' letno'}. Postaja IREICA1.")
        intro = (f'  <p class="archive-intro">Kakšno je bilo vreme na Rečici ob Savinji leta {y}? Povprečna '
                  f'letna temperatura, padavine, ekstremi in mesečni pregled — vsi izračunani iz '
                  f'{s["count"]} dni meritev postaje IREICA1.</p>')

        # ── Ekstremi leta (dan/mesec, ne le agregat) — glej SEO audit 2026-08,
        # točka 30: year_stats() vrne le agregate (povprečje/min/maks), tu
        # dodamo konkretne dneve/mesece, ki jih audit izrecno zahteva.
        year_entries = [(d, v) for d, v in hist.items() if d.startswith(yr)]

        def yd_link(d, val_str):
            if not d or val_str is None:
                return "—"
            yy, mm, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
            return f'{val_str} (<a href="/vreme/{yy}/{mm:02d}/{dd:02d}/">{dd}. {MES_GEN[mm]}</a>)'

        hot_cands = [(d, v["tempHigh"]) for d, v in year_entries if v.get("tempHigh") is not None]
        cold_cands = [(d, v["tempLow"]) for d, v in year_entries if v.get("tempLow") is not None]
        prec_cands = [(d, v["precipTotal"]) for d, v in year_entries if v.get("precipTotal") is not None]
        hot_d, hot_v = max(hot_cands, key=lambda x: x[1]) if hot_cands else (None, None)
        cold_d, cold_v = min(cold_cands, key=lambda x: x[1]) if cold_cands else (None, None)
        prec_d, prec_v = max(prec_cands, key=lambda x: x[1]) if prec_cands else (None, None)

        hot_days_n = sum(1 for _, v in year_entries if is_hot(v))
        frost_days_n = sum(1 for _, v in year_entries if is_frost(v))
        trop_nights_n = sum(1 for _, v in year_entries if is_tropical_night(v))

        wettest_m = (max(s["months"], key=lambda mm: s["months"][mm]["prec_total"])
                     if s["months"] else None)
        wettest_month_txt = (
            f'<a href="/vreme/{y}/{wettest_m:02d}/">{MES_NOM[wettest_m].capitalize()}</a> '
            f'({num(s["months"][wettest_m]["prec_total"])} mm)'
        ) if wettest_m else "—"

        y_extra = []
        # Tropskih noči postaja doslej ni zabeležila nobene (dno doline se ponoči
        # močno ohladi), zato vrstica pride šele, ko se to zgodi — trajno ničelna
        # vrstica bi brala kot manjkajoč podatek.
        if trop_nights_n:
            y_extra.append(f'    <tr><th>Tropske noči (Tmin ≥ 20 °C)</th>'
                           f'<td class="record-val">{trop_nights_n}</td></tr>')
        if s.get("wind_max") is not None:
            y_extra.append(f'    <tr><th>Najvišja izmerjena hitrost vetra</th>'
                           f'<td class="record-val">{num(s["wind_max"])} km/h</td></tr>')

        extremes_html = f'''  <h2>Ekstremi leta {y}</h2>
  <table class="stats">
    <tr><th>Najtoplejši dan</th><td class="record-val">{yd_link(hot_d, f"{num(hot_v)} °C" if hot_v is not None else None)}</td></tr>
    <tr><th>Najhladnejši dan</th><td class="record-val">{yd_link(cold_d, f"{num(cold_v)} °C" if cold_v is not None else None)}</td></tr>
    <tr><th>Dan z največ padavinami</th><td class="record-val">{yd_link(prec_d, f"{num(prec_v)} mm" if prec_v is not None else None)}</td></tr>
    <tr><th>Najbolj moker mesec</th><td class="record-val">{wettest_month_txt}</td></tr>
    <tr><th>Vroči dnevi (≥30 °C oz. ≥25 °C povp.)</th><td class="record-val">{hot_days_n}</td></tr>
    <tr><th>Dnevi z zmrzaljo</th><td class="record-val">{frost_days_n}</td></tr>
{chr(10).join(y_extra)}
  </table>'''

        # ── Primerjava z normalo (točka 33) ──────────────────────────────────
        # Norma se vzame za natanko tiste mesece/dneve, ki jih leto pokriva —
        # 2019 ima samo november in december, tekoče leto pa se konča sredi meseca.
        y_t_anom = temp_anomaly_txt(s["tavg"], normal_temp_for_period(year_entries, normals))
        y_p_anom = precip_anomaly_txt(s["prec_total"],
                                       normal_precip_for_period(year_entries, normals, y))
        y_anom_rows = []
        if y_t_anom:
            y_anom_rows.append(f'    <tr><th>Temperatura glede na normo</th>'
                               f'<td class="record-val">{y_t_anom}</td></tr>')
        if y_p_anom:
            y_anom_rows.append(f'    <tr><th>Padavine glede na normo{" (do zdaj)" if is_current else ""}</th>'
                               f'<td class="record-val">{y_p_anom}</td></tr>')
        y_anom_html = ""
        if y_anom_rows:
            y_anom_html = ('  <h2>Primerjava z dolgoletnim povprečjem</h2>\n'
                           '  <table class="stats">\n' + "\n".join(y_anom_rows) + '\n  </table>\n'
                           f'  <p class="muted-note">{norm_note(full_years)}</p>')

        # ── Letni "story" odstavek (točka 31) ────────────────────────────────
        # Sestavljen iz že izračunanih številk, brez modela — stran se generira
        # ob vsakem zagonu in mora biti reproducibilna.
        story_bits = []
        if y_t_anom:
            warmer = not y_t_anom.startswith("-")
            story_bits.append(f'povprečna temperatura {num(s["tavg"])} °C, kar je <strong>{y_t_anom}</strong> '
                               f'{"nad" if warmer else "pod"} dolgoletnim povprečjem postaje')
        story_bits.append(f'{hot_days_n} vročih dni')
        if trop_nights_n:
            story_bits.append(f'{trop_nights_n} tropskih noči')
        story_bits.append(f'{frost_days_n} dni z zmrzaljo')
        if s.get("wind_max") is not None:
            story_bits.append(f'najmočnejši izmerjeni veter {num(s["wind_max"])} km/h')
        story_lead = (f"Leto {y} doslej na Rečici ob Savinji" if is_current
                      else f"Leto {y} na Rečici ob Savinji na kratko")
        story_html = f'  <p class="archive-intro">{story_lead}: ' + ", ".join(story_bits) + '.</p>'

        # ── FAQ (točka 34) — isti qa seznam poganja vidni HTML in JSON-LD ────
        qa = []
        if y_t_anom:
            warmer = not y_t_anom.startswith("-")
            qa.append((
                f"Ali je bilo leto {y} na Rečici ob Savinji toplejše od povprečja?",
                f"{'Da' if warmer else 'Ne'}. Povprečna temperatura leta {y} je bila "
                f"{num(s['tavg'])} °C, kar je {y_t_anom} {'nad' if warmer else 'pod'} dolgoletnim "
                f"povprečjem postaje IREICA1. {norm_note(full_years)}"))
        if hot_v is not None and hot_d:
            qa.append((
                f"Kateri je bil najbolj vroč dan leta {y}?",
                f"Najvišja temperatura leta {y} je bila {num(hot_v)} °C, izmerjena {fmtd(hot_d)} "
                f"na postaji IREICA1 na Rečici ob Savinji."))
        if wettest_m:
            qa.append((
                f"Kateri mesec je bil leta {y} najbolj moker?",
                f"Največ padavin je leta {y} padlo {MES_GEN[wettest_m]} — "
                f"{num(s['months'][wettest_m]['prec_total'])} mm. Skupaj je v letu {y} padlo "
                f"{num(s['prec_total'])} mm."))
        qa.append((
            f"Koliko dni z zmrzaljo je bilo leta {y}?",
            f"Postaja IREICA1 je leta {y} zabeležila {frost_days_n} dni z zmrzaljo "
            f"(najnižja dnevna temperatura ≤ 0 °C) in {hot_days_n} vročih dni."))
        faq_html = ("  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
            f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
        ) + "\n  </div>")

        crumbs = [
            ("Meteorec", "/"),
            ("Vremenski arhiv", "/vreme/"),
            (str(y), None),
        ]

        cards = f'''  <div class="stat-grid">
    <div class="stat-card c-temp">
      <div class="sc-label">{temp_label}</div>
      <div class="sc-val">{num(s['tavg'])} °C</div>
    </div>
    <div class="stat-card c-up">
      <div class="sc-label">Letni temp. max.</div>
      <div class="sc-val">{num(s['tmax'])} °C</div>
    </div>
    <div class="stat-card c-down">
      <div class="sc-label">Letni temp. min.</div>
      <div class="sc-val">{num(s['tmin'])} °C</div>
    </div>
    <div class="stat-card c-rain">
      <div class="sc-label">{rain_label}</div>
      <div class="sc-val">{num(s['prec_total'])} mm</div>
    </div>
  </div>'''

        in_progress_note = (
            f'  <p class="muted-note">Leto {y} še ni končano — zgornje vrednosti so izračunane iz '
            f'meritev do {fmtd(lastmod)}, ne iz celega leta. Za pretekla, zaključena leta glej '
            f'<a href="/vreme/{y-1}/">{y-1}</a>.</p>' if is_current else ''
        )

        month_rows = []
        for m in range(1, 13):
            ms = s["months"].get(m)
            if ms:
                month_rows.append(
                    f'      <tr>'
                    f'<td><a href="/vreme/{y}/{m:02d}/">{MES_NOM[m].capitalize()}</a></td>'
                    f'<td>{num(ms["tavg"])} °C</td>'
                    f'<td>{num(ms["tmin"])} °C</td>'
                    f'<td>{num(ms["tmax"])} °C</td>'
                    f'<td>{num(ms["prec_total"])} mm</td>'
                    f'<td>{ms["prec_days"]}</td>'
                    f'</tr>'
                )
            else:
                month_rows.append(
                    f'      <tr><td>{MES_NOM[m].capitalize()}</td>'
                    f'<td colspan="5" style="color:var(--muted);text-align:center">Ni podatkov</td></tr>'
                )

        month_table = (
            '  <table class="stats">\n'
            '    <thead><tr><th>Mesec</th><th>Povp. T</th><th>Min T</th><th>Max T</th>'
            '<th>Padavine</th><th>Dež. dnevi</th></tr></thead>\n'
            '    <tbody>\n' + "\n".join(month_rows) + '\n    </tbody>\n  </table>'
        )

        # Prev/next year
        prev_yr = str(y - 1)
        next_yr = str(y + 1)
        prev_exists = any(d.startswith(prev_yr) for d in hist)
        next_exists = any(d.startswith(next_yr) for d in hist)
        ynav = ('  <nav class="month-nav" aria-label="Navigacija po letih">\n'
                + (f'    <a href="/vreme/{y-1}/">← {y-1}</a>\n' if prev_exists else '    <span></span>\n')
                + f'    <a href="/vreme/">Vsi arhivi</a>\n'
                + (f'    <a href="/vreme/{y+1}/">{y+1} →</a>\n' if next_exists else '    <span></span>\n')
                + '  </nav>')

        schema = "\n".join([webpage_schema(url, title, desc), crumbs_schema(crumbs),
                            faq_schema(qa)])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vreme na Rečici ob Savinji — leto {y}</h1>
  <p class="post-meta">Letni pregled · postaja IREICA1 · {ELEV} m n. m.</p>
{intro}
{cards}
{in_progress_note}
{story_html}
{y_anom_html}
{extremes_html}
  <h2>Mesečni pregled</h2>
{month_table}
{faq_html}
{ynav}'''

        html = page_shell(title, desc, url, schema, body, y)
        write_page(rel, html, force=True)
        written += 1
        cf = "weekly" if is_current else "monthly"
        sitemap_urls.append(sitemap_entry(SITE + url, lastmod, cf, "0.7"))

    return written


def gen_archive_index(hist, sitemap_urls, seasons=None):
    years = sorted({d[:4] for d in hist}, reverse=True)
    url = "/vreme/"
    rel = "vreme/index.html"
    lastmod = TODAY.isoformat()

    # All-time stats
    all_v = list(hist.values())
    tavg_all = [v["tempAvg"] for v in all_v if v.get("tempAvg") is not None]
    tmax_all_v = max((v for v in all_v if v.get("tempHigh") is not None),
                     key=lambda v: v["tempHigh"], default=None)
    tmin_all_v = min((v for v in all_v if v.get("tempLow") is not None),
                     key=lambda v: v["tempLow"], default=None)
    tmax_all = tmax_all_v["tempHigh"] if tmax_all_v else None
    tmin_all = tmin_all_v["tempLow"] if tmin_all_v else None

    first_date = min(hist.keys())
    last_date = max(hist.keys())

    title = "Vremenski arhiv Rečica ob Savinji od 2019"
    desc = (f"Arhiv vremenskih meritev postaje IREICA1 na Rečici ob Savinji od {fmtd(first_date)}. "
            f"Dnevni, mesečni in letni pregledi temperature, padavin in vetra.")

    crumbs = [("Meteorec", "/"), ("Vremenski arhiv", None)]

    # All-time quick stats
    at_cards = f'''  <div class="all-time-grid">
    <div class="at-card">
      <div class="at-label">Absolutni max. T</div>
      <div class="at-val hot">{num(tmax_all)} °C</div>
    </div>
    <div class="at-card">
      <div class="at-label">Absolutni min. T</div>
      <div class="at-val cold">{num(tmin_all)} °C</div>
    </div>
    <div class="at-card">
      <div class="at-label">Skupaj meritev</div>
      <div class="at-val">{len(hist)}</div>
      <div class="at-sub">dni od {fmtd(first_date)}</div>
    </div>
  </div>'''

    # Year cards
    year_cards = []
    for yr in years:
        y = int(yr)
        s = year_stats(hist, y)
        if not s:
            continue
        months_with_data = [k for k, v in s["months"].items() if v]
        if months_with_data:
            m_first = MES_NOM[min(months_with_data)].capitalize()
            m_last = MES_NOM[max(months_with_data)].capitalize()
            range_str = f"{m_first}" if min(months_with_data) == max(months_with_data) else f"{m_first} – {m_last}"
        else:
            range_str = "—"
        year_cards.append(
            f'    <a class="year-card" href="/vreme/{y}/">\n'
            f'      <div class="yc-year">{y}</div>\n'
            f'      <div class="yc-range">{range_str}</div>\n'
            f'      <div class="yc-stats">{num(s["tavg"])} °C · {num(s["prec_total"])} mm</div>\n'
            f'    </a>'
        )

    # Sezonski pregledi (pomlad/poletje/jesen/zima po letih) — generirani v gen_seasonal_pages,
    # tu jih le izlistamo, da /vreme/ nanje kaže vsaj en notranji vhod (drugače so brez povezav).
    season_section = ""
    if seasons:
        season_cards = "\n".join(
            f'    <a class="year-card" href="{url_str}">\n'
            f'      <div class="yc-year">{label}</div>\n'
            f'    </a>'
            for _, label, url_str in seasons
        )
        season_section = f'''  <h2>Po letnih časih</h2>
  <div class="card-grid">
{season_cards}
  </div>
'''

    crumbs_schema_html = crumbs_schema(crumbs)
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema_html,
        archive_dataset_schema(first_date, last_date),
    ])
    body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vremenski arhiv Rečica ob Savinji</h1>
  <p class="archive-intro">Vremenski arhiv Rečice ob Savinji vsebuje dnevne meritve temperature, padavin,
  vetra, vlage in zračnega tlaka meteorološke postaje <strong>IREICA1</strong> (Zgornja Savinjska dolina,
  {ELEV} m n. m.) od {fmtd(first_date)}. Poglej, kakšno je bilo vreme v posameznem dnevu, mesecu ali letu —
  vsak dan ima svojo stran z natančnimi podatki.</p>
{at_cards}
  <h2>Izberi leto</h2>
  <div class="card-grid">
{chr(10).join(year_cards)}
  </div>
{season_section}  <h2>Po mesecih</h2>
  <p class="archive-intro">Dolgoletno povprečje in rekordi za posamezni mesec:
  <a href="/vreme/mesec/">→ Vreme po mesecih</a>.</p>
  <p class="muted-note">Za vse rekorde: <a href="/rekord/">→ Vremenski rekordi</a> ·
  Vremenski pojavi: <a href="/pojavi/">→ Zmrzal, vroči dnevi, nalivi</a></p>
  <p class="muted-note">Zadnja posodobitev: {fmtd(last_date)}.</p>'''

    html = page_shell(title, desc, url, schema, body)
    write_page(rel, html, force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "weekly", "0.8"))


# ── Rekordi po temah: graf "po letih" ──────────────────────────────────────
# Vsaka /rekord/<tema>/ podstran je bila doslej ena sama vrednost + en stavek
# — najbolj suhoparna vsebina na strani. Statičen SVG, izrisan tu v Pythonu
# (ista utemeljitev kot v generate_vodostaj_page.py in ostalih: vsi podatki so
# že v Pythonu, strani nastanejo enkrat dnevno ob generiranju sitemapa, client
# fetch bi zahteval nov javni JSON samo za to).

REC_CHART_CSS = """<style>
.okvir .record-val{font-size:1.0625rem;font-weight:700;white-space:nowrap}.okvir .record-date{font:inherit;color:var(--muted);text-align:right}
.okvir .ok-k .card-grid{grid-template-columns:repeat(auto-fill,minmax(min(15rem,100%),1fr));gap:.6rem;margin-top:.8rem}
.okvir .phenom-card{padding:.85rem 1rem;font-size:.9375rem;text-align:left;border-radius:var(--r-md);animation:none}
.okvir .phenom-card .ph-count{margin-top:.2rem;font-size:1.25rem;font-weight:700;color:var(--strong)}
@container(max-width:430px){.okvir .ok-k .stats :is(th,td){padding-right:.5rem}.okvir .ok-k .stats tr{display:grid;grid-template-columns:1fr auto;border-bottom:1px solid var(--card-border)}
  .okvir .ok-k .stats tr:last-child{border-bottom:0}.okvir .ok-k .stats :is(th,td){border:0;padding:.5rem 0}.okvir .ok-k .stats .record-date{grid-column:1/-1;padding-top:0;text-align:left}}
</style>"""


def yearly_daily_extreme(hist, key, fn, attr=None):
    """Rekord po letih iz dnevnih meritev (npr. najvišja Tmax vsako leto)."""
    by_year = defaultdict(list)
    for d, v in hist.items():
        val = v.get(attr or key)
        if val is not None:
            by_year[d[:4]].append(val)
    return {y: fn(vals) for y, vals in by_year.items() if vals}


def yearly_wind_extreme(hist):
    """Isto pravilo kot skupni rekord vetra zgoraj (sunek, če je na voljo in
    ni manjši od hitrosti, sicer hitrost) — samo po letih."""
    gust, speed = defaultdict(list), defaultdict(list)
    for d, v in hist.items():
        y = d[:4]
        if v.get("windgustHigh") is not None:
            gust[y].append(v["windgustHigh"])
        if v.get("windspeedHigh") is not None:
            speed[y].append(v["windspeedHigh"])
    out = {}
    for y in set(gust) | set(speed):
        g = max(gust[y]) if gust.get(y) else None
        s = max(speed[y]) if speed.get(y) else None
        out[y] = g if (g is not None and (s is None or g >= s)) else s
    return out


def yearly_from_monthly(monthly_dict, fn):
    """Rekord po letih iz že izračunanih mesečnih agregatov (najtoplejši/
    najbolj deževen mesec vsako leto) — isti month_avgs/month_precs kot za
    skupni rekord zgoraj, samo grupirano po letu namesto po vseh letih skupaj."""
    by_year = defaultdict(list)
    for ym, v in monthly_dict.items():
        by_year[ym[:4]].append(v)
    return {y: fn(vals) for y, vals in by_year.items() if vals}


def yearly_extreme_svg(year_vals, record_year, fmt):
    """Stolpčni graf (okvir.graf): vrednost rekorda za vsako leto, rekordno leto poudarjeno."""
    years = sorted(year_vals)
    if len(years) < 2:
        return ""
    v = [year_vals[y] for y in years]
    return okvir_strani.graf(years, v, "", True, ["--amber" if y == record_year else "--blue" for y in years],
                             "Po letih: " + ", ".join(f"{y} {fmt(a)}" for y, a in zip(years, v)), 1 if "°" in fmt(1.0) else 0)


def gen_records_page(hist, sitemap_urls):
    url = "/rekord/"
    rel = "rekord/index.html"
    lastmod = TODAY.isoformat()

    # Compute records
    def find_record(key, fn=max, attr=None):
        candidates = [(d, v) for d, v in hist.items() if v.get(attr or key) is not None]
        if not candidates:
            return None, None
        date, v = fn(candidates, key=lambda dv: dv[1][attr or key])
        return date, v[attr or key]

    tmax_d, tmax_v = find_record("tempHigh", max)
    tmin_d, tmin_v = find_record("tempLow", min)
    prec_d, prec_v = find_record("precipTotal", max)
    # "windgustHigh" (sunek) je bil dodan pozneje v podatkovni sklop; za dneve
    # brez njega pade nazaj na "windspeedHigh" (najvišja sprotna hitrost), ki
    # sicer meri drugo količino — zato gre v tabelo pod ustrezno oznako.
    gust_d, gust_v = find_record("windgustHigh", max)
    speed_d, speed_v = find_record("windspeedHigh", max)
    if gust_v is not None and (speed_v is None or gust_v >= speed_v):
        wind_d, wind_v, wind_label = gust_d, gust_v, "Najmočnejši izmerjeni sunek vetra"
    else:
        wind_d, wind_v, wind_label = speed_d, speed_v, "Najvišja izmerjena hitrost vetra"

    # Monthly records
    by_month = defaultdict(list)
    for d, v in hist.items():
        by_month[d[:7]].append((d, v))

    month_avgs = {}
    month_precs = {}
    for ym, entries in by_month.items():
        ms = month_stats(entries)
        if ms and ms["count"] >= 20:
            month_avgs[ym] = ms["tavg"]
            month_precs[ym] = ms["prec_total"]

    hottest_ym = max(month_avgs, key=month_avgs.get) if month_avgs else None
    coldest_ym = min(month_avgs, key=month_avgs.get) if month_avgs else None
    wettest_ym = max(month_precs, key=month_precs.get) if month_precs else None
    driest_ym = min(month_precs, key=month_precs.get) if month_precs else None

    def ym_link(ym):
        if not ym:
            return "—"
        y, m = int(ym[:4]), int(ym[5:7])
        return f'<a href="/vreme/{y}/{m:02d}/">{MES_NOM[m].capitalize()} {y}</a>'

    def d_link(d, val_str):
        if not d:
            return "—", "—"
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        return f'<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}. {MES_GEN[m]} {y}</a>', val_str

    tmax_link, tmax_str = d_link(tmax_d, f"{num(tmax_v)} °C")
    tmin_link, tmin_str = d_link(tmin_d, f"{num(tmin_v)} °C")
    prec_link, prec_str = d_link(prec_d, f"{num(prec_v)} mm")
    wind_link, wind_str = d_link(wind_d, f"{num(wind_v)} km/h")
    first_year = min(hist.keys())[:4]

    # Naslov/opis oblikovana za CTR (poziciji 2-3, a nizek CTR v GSC): vprašanje +
    # konkretne vrednosti + "od <leto>" kot signal globine/svežine podatkov.
    title = f"Rekordi Rečice ob Savinji: {tmax_str} / {tmin_str}"
    desc = (f"Kdaj je bilo na Rečici ob Savinji najbolj vroče in mrzlo? Rekordi IREICA1 od "
            f"{first_year}: {tmax_str} / {tmin_str}, dež {prec_str}/dan, veter {wind_str}.")

    crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Rekordi", None)]

    rows_temp = (
        f'    <tr><th>Absolutno najvišja temperatura</th><td class="record-val">{tmax_str}</td>'
        f'<td class="record-date">{tmax_link}</td></tr>\n'
        f'    <tr><th>Absolutno najnižja temperatura</th><td class="record-val">{tmin_str}</td>'
        f'<td class="record-date">{tmin_link}</td></tr>\n'
        f'    <tr><th>Najtoplejši mesec (povp.)</th>'
        f'<td class="record-val">{num(month_avgs.get(hottest_ym))} °C</td>'
        f'<td class="record-date">{ym_link(hottest_ym)}</td></tr>\n'
        f'    <tr><th>Najhladnejši mesec (povp.)</th>'
        f'<td class="record-val">{num(month_avgs.get(coldest_ym))} °C</td>'
        f'<td class="record-date">{ym_link(coldest_ym)}</td></tr>'
    )
    rows_prec = (
        f'    <tr><th>Rekord padavin v enem dnevu</th><td class="record-val">{prec_str}</td>'
        f'<td class="record-date">{prec_link}</td></tr>\n'
        f'    <tr><th>Najbogatejši mesec s padavinami</th>'
        f'<td class="record-val">{num(month_precs.get(wettest_ym))} mm</td>'
        f'<td class="record-date">{ym_link(wettest_ym)}</td></tr>\n'
        f'    <tr><th>Najsušnejši mesec (≥20 meritev)</th>'
        f'<td class="record-val">{num(month_precs.get(driest_ym))} mm</td>'
        f'<td class="record-date">{ym_link(driest_ym)}</td></tr>'
    )
    rows_wind = (
        f'    <tr><th>{wind_label}</th>'
        f'<td class="record-val">{wind_str}</td><td class="record-date">{wind_link}</td></tr>'
    )

    # Najdaljše obdobje brez dežja (zaporedni dnevi s precipTotal 0 ali
    # manjkajočim podatkom se ne štejejo kot "brez dežja" — samo izmerjena nič).
    dry_dates = sorted(d for d, v in hist.items() if v.get("precipTotal") is not None)
    best_len, best_start, best_end = 0, None, None
    run_start, run_len = None, 0
    prev_date, prev_dry = None, False
    for d in dry_dates:
        is_dry = hist[d]["precipTotal"] == 0
        contiguous = prev_date is not None and (
            datetime.date.fromisoformat(d) - datetime.date.fromisoformat(prev_date)
        ).days == 1
        if is_dry and contiguous and prev_dry:
            run_len += 1
        elif is_dry:
            run_start, run_len = d, 1
        else:
            run_len = 0
        if is_dry and run_len > best_len:
            best_len, best_start, best_end = run_len, run_start, d
        prev_date, prev_dry = d, is_dry

    if best_len >= 2:
        start_link, _ = d_link(best_start, "")
        end_link, _ = d_link(best_end, "")
        rows_dry = (
            f'    <tr><th>Najdaljše obdobje brez dežja</th>'
            f'<td class="record-val">{best_len} dni</td>'
            f'<td class="record-date">{start_link} – {end_link}</td></tr>'
        )
    else:
        rows_dry = None

    # ── Posamezne tematske podstrani (long-tail iskanja: "najvišja temperatura
    # Rečica ob Savinji" ipd.) — glej SEO audit 2026-08, točka 9. Vsaka podstran
    # je majhna, samostojna stran z eno vrednostjo, ne podvojitev tabel zgoraj.
    def record_subpage(slug, h1, label, value_str, when_html, context_p, year_vals=None, record_year=None, fmt=None):
        r_url, r_rel = f"/rekord/{slug}/", f"rekord/{slug}/index.html"
        r_title = f"{h1} — rekord postaje IREICA1"
        r_desc = f"{label} na Rečici ob Savinji (postaja IREICA1): {value_str}. {context_p}"
        r_crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"),
                    ("Rekordi", "/rekord/"), (h1, None)]
        r_schema = "\n".join([
            webpage_schema(r_url, r_title, r_desc),
            crumbs_schema(r_crumbs),
        ]) + "\n" + REC_CHART_CSS
        r_chart = ""
        if year_vals and record_year:
            svg = yearly_extreme_svg(year_vals, record_year, fmt)
            if svg:
                enota = fmt(1.0).split(" ", 1)[1]
                vrste = "".join(f'<tr><th>{y}</th><td>{fmt(year_vals[y])}{" (rekord)" if y == record_year else ""}</td></tr>' for y in sorted(year_vals, reverse=True))
                r_chart = (f'  <h2>Po letih</h2>\n{svg}\n  <p class="muted-note">{enota}; poudarjeno je leto rekorda. Leto 2019 ima meritve samo od novembra, '
                           f'leto {TODAY.year} se še dopolnjuje.</p>\n'
                           f'  <h2>Vrednosti po letih</h2>\n  <table class="stats">{vrste}</table>')
        r_body = f'''{crumbs_html(r_crumbs)}
{stn_badge()}
  <h1 class="page-title">{h1}</h1>
{r_chart}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.).
  Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/rekord/">← Vsi rekordi Rečice ob Savinji</a>'''
        st_, en_ = value_str.split(" ", 1)
        r_body = okvir_strani.prenovi(r_body, (st_.replace("-", "−"), en_), [("Izmerjeno, postaja IREICA1", None), ("Meritve od novembra 2019", None)],
                                      f'{context_p} V arhivu: {when_html}.', kaj=label)
        write_page(r_rel, page_shell(r_title, r_desc, r_url, r_schema, r_body, okvir="data"), force=True)
        sitemap_urls.append(sitemap_entry(SITE + r_url, lastmod, "weekly", "0.6"))
        return (slug, h1, value_str)

    fmt_c = lambda v: f"{num(v)} °C"
    fmt_mm = lambda v: f"{num(v, 0)} mm"
    fmt_kmh = lambda v: f"{round(v)} km/h"

    record_cards = []
    if tmax_d:
        record_cards.append(record_subpage(
            "najvisja-temperatura", "Najvišja temperatura na Rečici ob Savinji",
            "Absolutno najvišja temperatura", tmax_str, tmax_link,
            f"Postaja IREICA1 je najvišjo temperaturo doslej izmerila {fmtd(tmax_d)}.",
            yearly_daily_extreme(hist, "tempHigh", max), tmax_d[:4], fmt_c))
    if tmin_d:
        record_cards.append(record_subpage(
            "najnizja-temperatura", "Najnižja temperatura na Rečici ob Savinji",
            "Absolutno najnižja temperatura", tmin_str, tmin_link,
            f"Postaja IREICA1 je najnižjo temperaturo doslej izmerila {fmtd(tmin_d)}.",
            yearly_daily_extreme(hist, "tempLow", min), tmin_d[:4], fmt_c))
    if prec_d:
        record_cards.append(record_subpage(
            "najvec-padavin-v-dnevu", "Največ padavin v enem dnevu na Rečici ob Savinji",
            "Dnevni rekord padavin", prec_str, prec_link,
            f"Toliko dežja je v enem dnevu padlo {fmtd(prec_d)} — dnevni rekord postaje IREICA1.",
            yearly_daily_extreme(hist, "precipTotal", max), prec_d[:4], fmt_mm))
    if wind_d:
        record_cards.append(record_subpage(
            "najmocnejsi-veter", "Najmočnejši veter na Rečici ob Savinji",
            wind_label, wind_str, wind_link,
            f"{wind_label} je postaja IREICA1 izmerila {fmtd(wind_d)}.",
            yearly_wind_extreme(hist), wind_d[:4], fmt_kmh))
    if hottest_ym:
        record_cards.append(record_subpage(
            "najbolj-vroc-mesec", "Najbolj vroč mesec na Rečici ob Savinji",
            "Najtoplejši mesec (povprečna temperatura)",
            f"{num(month_avgs.get(hottest_ym))} °C", ym_link(hottest_ym),
            f"{MES_NOM[int(hottest_ym[5:7])].capitalize()} {hottest_ym[:4]} je bil doslej "
            f"najtoplejši mesec po povprečni temperaturi na postaji IREICA1.",
            yearly_from_monthly(month_avgs, max), hottest_ym[:4], fmt_c))
    if coldest_ym:
        record_cards.append(record_subpage(
            "najbolj-hladen-mesec", "Najbolj hladen mesec na Rečici ob Savinji",
            "Najhladnejši mesec (povprečna temperatura)",
            f"{num(month_avgs.get(coldest_ym))} °C", ym_link(coldest_ym),
            f"{MES_NOM[int(coldest_ym[5:7])].capitalize()} {coldest_ym[:4]} je bil doslej "
            f"najhladnejši mesec po povprečni temperaturi na postaji IREICA1.",
            yearly_from_monthly(month_avgs, min), coldest_ym[:4], fmt_c))
    if wettest_ym:
        record_cards.append(record_subpage(
            "najbolj-dezeven-mesec", "Najbolj deževen mesec na Rečici ob Savinji",
            "Mesec z največ padavinami", f"{num(month_precs.get(wettest_ym))} mm", ym_link(wettest_ym),
            f"{MES_NOM[int(wettest_ym[5:7])].capitalize()} {wettest_ym[:4]} je bil doslej mesec "
            f"z največ padavinami na postaji IREICA1.",
            yearly_from_monthly(month_precs, max), wettest_ym[:4], fmt_mm))
    if driest_ym:
        record_cards.append(record_subpage(
            "najbolj-suh-mesec", "Najbolj sušen mesec na Rečici ob Savinji",
            "Mesec z najmanj padavinami (≥20 meritev)",
            f"{num(month_precs.get(driest_ym))} mm", ym_link(driest_ym),
            f"{MES_NOM[int(driest_ym[5:7])].capitalize()} {driest_ym[:4]} je bil doslej najsušnejši "
            f"mesec (z vsaj 20 dnevi meritev) na postaji IREICA1.",
            yearly_from_monthly(month_precs, min), driest_ym[:4], fmt_mm))

    records_hub_html = ('<!--ok:siroko-->  <h2>Rekordi po temah</h2>\n  <div class="card-grid">\n' + "\n".join(
        f'    <a class="phenom-card" href="/rekord/{slug}/">{h1.split(" na Rečici")[0]}'
        f'<div class="ph-count">{val}</div></a>'
        for slug, h1, val in record_cards
    ) + '\n  </div>')

    first_date = min(hist.keys())
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        named_dataset_schema(
            url, "Vremenski rekordi — Rečica ob Savinji (IREICA1)", desc,
            variable_measured=[
                {"@type": "PropertyValue", "name": "Absolutno najvišja temperatura", "value": tmax_v, "unitText": "°C"},
                {"@type": "PropertyValue", "name": "Absolutno najnižja temperatura", "value": tmin_v, "unitText": "°C"},
                {"@type": "PropertyValue", "name": "Dnevni rekord padavin", "value": prec_v, "unitText": "mm"},
                {"@type": "PropertyValue", "name": wind_label, "value": wind_v, "unitText": "km/h"},
            ] + ([{"@type": "PropertyValue", "name": "Najdaljše obdobje brez dežja", "value": best_len, "unitText": "dni"}]
                 if rows_dry else []),
            temporal_coverage=f"{first_date}/..",
            distribution=HISTORY_DISTRIBUTION,
        ),
    ]) + "\n" + REC_CHART_CSS
    rekord_kratko = ""
    if tmax_d and tmin_d and prec_d and wind_d:
        rekord_kratko = (
            f'  <p class="archive-intro"><strong>Na kratko:</strong> od novembra 2019 je postaja IREICA1 na Rečici ob Savinji izmerila '
            f'najvišjo temperaturo {num(tmax_v)} °C ({fmtd(tmax_d)}), najnižjo {num(tmin_v)} °C ({fmtd(tmin_d)}), '
            f'največ padavin v enem dnevu {num(prec_v)} mm ({fmtd(prec_d)}) in {wind_label[0].lower()}{wind_label[1:]} {num(wind_v)} km/h ({fmtd(wind_d)}). '
            f'<span class="muted-note">Posodobljeno: {fmtd(lastmod)}.</span></p>')

    body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vremenski rekordi</h1>
  <p class="post-meta">Postaja IREICA1 · Rečica ob Savinji · meritve od novembra 2019</p>
{rekord_kratko}

  <h2>Temperatura</h2>
  <table class="stats">
{rows_temp}
  </table>

  <h2>Padavine</h2>
  <table class="stats">
{rows_prec}{(chr(10) + rows_dry) if rows_dry else ""}
  </table>

  <h2>Veter</h2>
  <table class="stats">
{rows_wind}
  </table>

{records_hub_html}

  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji, Savinjska dolina ({ELEV} m n. m.).
  Rekordi so izračunani iz vseh razpoložljivih dnevnih meritev. Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/vreme/">← Vremenski arhiv</a>'''

    P = okvir_strani.ploscica
    dan = lambda d: fmtd(d) if d else ""  # noqa: E731
    plos = okvir_strani.kartice(*[k for k in (
        P("snowflake", "--blue", "Najnižja temperatura", num(tmin_v), "°C", dan(tmin_d)) if tmin_d else "",
        P("cloud-rain", "--blue", "Največ padavin v dnevu", num(prec_v), "mm", dan(prec_d)) if prec_d else "",
        P("wind", "--cyan", wind_label.replace("Najmočnejši izmerjeni sunek vetra", "Najmočnejši sunek vetra"), num(wind_v), "km/h", dan(wind_d)) if wind_d else "",
        P("sun", "--amber", "Najdlje brez dežja", str(best_len), "dni", f"do {fmtd(best_end)}") if rows_dry else "") if k])
    if tmax_d and tmin_d:
        body = okvir_strani.prenovi(body, (num(tmax_v), "°C"), [("Izmerjeno, postaja IREICA1", None), ("Meritve od novembra 2019", None)],
                                    f'Najtopleje je bilo {fmtd(tmax_d)}, najhladneje pa {fmtd(tmin_d)}, ko je postaja izmerila <b>{num(tmin_v)} °C</b>.',
                                    kaj="Najvišja izmerjena temperatura", ploscice=plos)
    html = page_shell(title, desc, url, schema, body, okvir="data")
    write_page(rel, html, force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "weekly", "0.7"))


def gen_phenomena_pages(hist, sitemap_urls):
    written = 0
    lastmod = TODAY.isoformat()

    # Classify days
    frost_days = [(d, v) for d, v in sorted(hist.items()) if is_frost(v)]
    hot_days = [(d, v) for d, v in sorted(hist.items()) if is_hot(v)]
    rain_days = [(d, v) for d, v in sorted(hist.items()) if is_heavy_rain(v)]

    def phenomenon_page(url, rel, title, desc, intro, term_name, definition, icon, days, value_fn, value_label, crumbs):
        rows = []
        for date, v in sorted(days, reverse=True):
            y, m, d = int(date[:4]), int(date[5:7]), int(date[8:10])
            val = value_fn(v)
            rows.append(
                f'      <tr>'
                f'<td><a href="/vreme/{y}/{m:02d}/{d:02d}/">{d}. {MES_GEN[m]} {y}</a></td>'
                f'<td>{num(v.get("tempAvg"))} °C</td>'
                f'<td>{num(v.get("tempLow"))} °C / {num(v.get("tempHigh"))} °C</td>'
                f'<td>{val}</td>'
                f'</tr>'
            )
        table = (
            '  <table class="stats">\n'
            '    <thead><tr><th>Datum</th><th>Povp. T</th><th>Min / Max T</th>'
            f'<th>{value_label}</th></tr></thead>\n'
            '    <tbody>\n' + "\n".join(rows[:500]) + '\n    </tbody>\n  </table>'
        )
        first_date = min(d for d, _ in days) if days else min(hist.keys())
        schema = "\n".join([
            webpage_schema(url, title, desc),
            crumbs_schema(crumbs),
            defined_term_schema(term_name, definition, url, "/pojavi/"),
            named_dataset_schema(
                url, title, desc,
                variable_measured=[{"@type": "PropertyValue", "name": value_label, "value": len(days), "unitText": "dni"}],
                temporal_coverage=f"{first_date}/..",
                distribution=HISTORY_DISTRIBUTION,
            ),
        ])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">{icon} {title.split(" —")[0]}</h1>
  <p class="post-meta">Postaja IREICA1 · Rečica ob Savinji · {len(days)} dni od novembra 2019</p>
  <p class="archive-intro">{intro}</p>
{table}
  <p class="muted-note">Prikazanih je do 500 najnovejših dni. Vir: postaja IREICA1, Rečica ob Savinji.</p>
  <a class="back-link" href="/pojavi/">← Vremenski pojavi</a>'''
        html = page_shell(title, desc, url, schema, body)
        write_page(rel, html, force=True)

    # Frost page
    phenomenon_page(
        "/pojavi/zmrzal/", "pojavi/zmrzal/index.html",
        "Zmrzal — Rečica ob Savinji",
        f"Dnevi z najnižjo temperaturo ≤ 0 °C na Rečici ob Savinji. Postaja IREICA1 je zabeležila {len(frost_days)} zmrzalnih dni od novembra 2019.",
        f"Zmrzal nastopi, ko dnevna najnižja temperatura pade na 0 °C ali nižje. Postaja IREICA1 je od novembra 2019 zabeležila skupaj <strong>{len(frost_days)} dni z zmrzaljo</strong> na Rečici ob Savinji.",
        "Zmrzal",
        "Zmrzal je vremenski pojav, pri katerem dnevna najnižja temperatura zraka pade na 0 °C ali manj.",
        "❄",
        frost_days,
        lambda v: f"{num(v.get('tempLow'))} °C",
        "Najnižja T",
        [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Pojavi", "/pojavi/"), ("Zmrzal", None)],
    )
    sitemap_urls.append(sitemap_entry(f"{SITE}/pojavi/zmrzal/", lastmod, "monthly", "0.6"))

    # Hot day page
    phenomenon_page(
        "/pojavi/vroč-dan/", "pojavi/vroč-dan/index.html",
        "Vroč dan — Rečica ob Savinji",
        f"Dnevi z najvišjo temperaturo ≥ 30 °C na Rečici ob Savinji. Postaja IREICA1 je zabeležila {len(hot_days)} vročih dni od novembra 2019.",
        f"Vroč dan nastopi, ko dnevna najvišja temperatura doseže ali preseže 30 °C. Postaja IREICA1 je od novembra 2019 zabeležila skupaj <strong>{len(hot_days)} vročih dni</strong> na Rečici ob Savinji.",
        "Vroč dan",
        "Vroč dan je dan, na katerega dnevna najvišja temperatura zraka doseže ali preseže 30 °C.",
        "☀",
        hot_days,
        lambda v: f"{num(v.get('tempHigh') or v.get('tempAvg'))} °C",
        "Nejvišja T",
        [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Pojavi", "/pojavi/"), ("Vroč dan", None)],
    )
    sitemap_urls.append(sitemap_entry(f"{SITE}/pojavi/vroč-dan/", lastmod, "monthly", "0.6"))

    # Heavy rain page
    phenomenon_page(
        "/pojavi/naliv/", "pojavi/naliv/index.html",
        "Nalivi — Rečica ob Savinji",
        f"Dnevi z dnevno količino padavin ≥ 20 mm na Rečici ob Savinji. Postaja IREICA1 je zabeležila {len(rain_days)} nalivov od novembra 2019.",
        f"Naliv opredelimo kot dan z vsaj 20 mm padavin. Postaja IREICA1 je od novembra 2019 zabeležila skupaj <strong>{len(rain_days)} nalivov</strong> na Rečici ob Savinji.",
        "Naliv",
        "Naliv je dan z vsaj 20 mm padavin v 24 urah.",
        "🌧",
        rain_days,
        lambda v: f"{num(v.get('precipTotal'))} mm",
        "Padavine",
        [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Pojavi", "/pojavi/"), ("Nalivi", None)],
    )
    sitemap_urls.append(sitemap_entry(f"{SITE}/pojavi/naliv/", lastmod, "monthly", "0.6"))

    # Phenomena index
    url = "/pojavi/"
    rel = "pojavi/index.html"
    title = "Vremenski pojavi — Rečica ob Savinji"
    desc = ("Arhiv vremenskih pojavov na Rečici ob Savinji: zmrzal, vroči dnevi in nalivi. "
            "Meritve postaje IREICA1 od novembra 2019.")
    crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Pojavi", None)]

    terms = [
        ("Zmrzal", "Zmrzal je vremenski pojav, pri katerem dnevna najnižja temperatura zraka pade na 0 °C ali manj.", "/pojavi/zmrzal/"),
        ("Vroč dan", "Vroč dan je dan, na katerega dnevna najvišja temperatura zraka doseže ali preseže 30 °C.", "/pojavi/vroč-dan/"),
        ("Naliv", "Naliv je dan z vsaj 20 mm padavin v 24 urah.", "/pojavi/naliv/"),
    ]
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        defined_term_set_schema(title, url, terms),
        named_dataset_schema(
            url, title, desc,
            variable_measured=[
                {"@type": "PropertyValue", "name": "Zmrzal", "value": len(frost_days), "unitText": "dni"},
                {"@type": "PropertyValue", "name": "Vroč dan", "value": len(hot_days), "unitText": "dni"},
                {"@type": "PropertyValue", "name": "Naliv", "value": len(rain_days), "unitText": "dni"},
            ],
            temporal_coverage=f"{min(hist.keys())}/..",
            distribution=HISTORY_DISTRIBUTION,
        ),
    ])
    body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vremenski pojavi</h1>
  <p class="archive-intro">Arhiv posebnih vremenskih pojavov na <strong>Rečici ob Savinji</strong>,
  zabeleženih na postaji IREICA1 od novembra 2019.</p>
  <div class="card-grid">
    <a class="phenom-card" href="/pojavi/zmrzal/">
      <span class="ph-icon">❄</span>
      Zmrzal
      <div class="ph-count">{len(frost_days)} dni</div>
    </a>
    <a class="phenom-card" href="/pojavi/vroč-dan/">
      <span class="ph-icon">☀</span>
      Vroč dan
      <div class="ph-count">{len(hot_days)} dni</div>
    </a>
    <a class="phenom-card" href="/pojavi/naliv/">
      <span class="ph-icon">🌧</span>
      Naliv
      <div class="ph-count">{len(rain_days)} dni</div>
    </a>
  </div>
  <a class="back-link" href="/vreme/">← Vremenski arhiv</a>'''

    html = page_shell(title, desc, url, schema, body)
    write_page(rel, html, force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.7"))


def gen_seasonal_pages(hist, sitemap_urls):
    # Seasons: pomlad=Mar-May, poletje=Jun-Aug, jesen=Sep-Nov, zima=Dec-Feb
    seasons = {
        "pomlad": {"months": [3, 4, 5], "label": "Pomlad", "color": "season-pomlad",
                   "desc": "Pomladni meseci (marec, april, maj)"},
        "poletje": {"months": [6, 7, 8], "label": "Poletje", "color": "season-poletje",
                    "desc": "Poletni meseci (junij, julij, avgust)"},
        "jesen": {"months": [9, 10, 11], "label": "Jesen", "color": "season-jesen",
                  "desc": "Jesenski meseci (september, oktober, november)"},
        "zima": {"months": [12, 1, 2], "label": "Zima", "color": "season-zima",
                 "desc": "Zimski meseci (december, januar, februar)"},
    }

    # Find all years with data
    years_with_data = sorted({int(d[:4]) for d in hist})
    written = 0
    generated = []  # (season_key, sort_key, season_label, url_str) for gen_archive_index cross-links

    for season_key, sinfo in seasons.items():
        for y in years_with_data:
            if season_key == "zima":
                # Winter spans two calendar years: Dec(y-1) + Jan,Feb(y)
                months_dates = (
                    [(d, v) for d, v in hist.items() if d.startswith(f"{y-1}-12")] +
                    [(d, v) for d, v in hist.items() if d.startswith(f"{y}-01")] +
                    [(d, v) for d, v in hist.items() if d.startswith(f"{y}-02")]
                )
                season_label = f"Zima {y-1}–{y}"
                url_slug = f"zima-{y-1}-{y}"
                url_str = f"/zima-{y-1}-{y}/"
                rel = f"zima-{y-1}-{y}/index.html"
            else:
                months_dates = []
                for m in sinfo["months"]:
                    prefix = f"{y}-{m:02d}"
                    months_dates += [(d, v) for d, v in hist.items() if d.startswith(prefix)]
                season_label = f"{sinfo['label']} {y}"
                url_str = f"/{season_key}-{y}/"
                rel = f"{season_key}-{y}/index.html"

            if len(months_dates) < 60:
                continue

            s = month_stats(months_dates)
            if not s:
                continue

            # Only generate for complete or mostly complete seasons (≥80% of days)
            expected = 92  # ~3 months
            if s["count"] < int(expected * 0.7):
                continue

            lastmod = max(d for d, _ in months_dates)
            is_past = lastmod < TODAY.isoformat()

            title = f"{season_label} — Rečica ob Savinji"
            desc = (f"Vremenski pregled za {season_label.lower()} na Rečici ob Savinji: "
                    f"povp. temperatura {num(s['tavg'])} °C, padavine {num(s['prec_total'])} mm. "
                    f"Postaja IREICA1.")

            crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), (season_label, None)]

            cards = f'''  <div class="stat-grid">
    <div class="stat-card c-temp">
      <div class="sc-label">Povp. temperatura</div>
      <div class="sc-val {sinfo['color']}">{num(s['tavg'])} °C</div>
      <div class="sc-sub">{s['count']} dni meritev</div>
    </div>
    <div class="stat-card c-up">
      <div class="sc-label">Sezonski max.</div>
      <div class="sc-val">{num(s['tmax'])} °C</div>
    </div>
    <div class="stat-card c-down">
      <div class="sc-label">Sezonski min.</div>
      <div class="sc-val">{num(s['tmin'])} °C</div>
    </div>
    <div class="stat-card c-rain">
      <div class="sc-label">Padavine skupaj</div>
      <div class="sc-val">{num(s['prec_total'])} mm</div>
    </div>
  </div>'''

            schema = "\n".join([webpage_schema(url_str, title, desc), crumbs_schema(crumbs)])
            body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">{season_label}</h1>
  <p class="post-meta">Rečica ob Savinji · postaja IREICA1 · {sinfo["desc"]}</p>
{cards}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.).</p>
  <a class="back-link" href="/vreme/">← Vremenski arhiv</a>'''

            html = page_shell(title, desc, url_str, schema, body)
            write_page(rel, html, force=True)
            written += 1
            generated.append((lastmod, season_label, url_str))
            sitemap_urls.append(sitemap_entry(SITE + url_str, lastmod, "yearly" if is_past else "monthly", "0.6"))

    generated.sort(reverse=True)  # najnovejše sezone najprej
    return written, generated


def climate_facts(hist):
    """Compute the climate summary used by landing + nearby-town pages."""
    vals = list(hist.values())
    tavg_all = [v["tempAvg"] for v in vals if v.get("tempAvg") is not None]
    hum_all = [v["humidityAvg"] for v in vals if v.get("humidityAvg") is not None]

    tmax_d, tmax_v = max(((d, v["tempHigh"]) for d, v in hist.items()
                          if v.get("tempHigh") is not None), key=lambda x: x[1])
    tmin_d, tmin_v = min(((d, v["tempLow"]) for d, v in hist.items()
                          if v.get("tempLow") is not None), key=lambda x: x[1])
    prec_d, prec_v = max(((d, v["precipTotal"]) for d, v in hist.items()
                          if v.get("precipTotal") is not None), key=lambda x: x[1])
    # Isti popravek kot na /rekord/ in dnevnih straneh: "windgustHigh" (sunek)
    # je pravi vir za "najmočnejši sunek", "windspeedHigh" pa le nadomestek za
    # dneve pred uvedbo tega polja — brez tega bi ta funkcija (deljena z
    # /vreme-recica-ob-savinji/ in stranmi sosednjih krajev) tiho podcenjevala
    # rekord sunka enako, kot ga je prej /rekord/.
    gust_cands = [(d, v["windgustHigh"]) for d, v in hist.items() if v.get("windgustHigh") is not None]
    speed_cands = [(d, v["windspeedHigh"]) for d, v in hist.items() if v.get("windspeedHigh") is not None]
    gust_best = max(gust_cands, key=lambda x: x[1]) if gust_cands else (None, None)
    speed_best = max(speed_cands, key=lambda x: x[1]) if speed_cands else (None, None)
    if gust_best[1] is not None and (speed_best[1] is None or gust_best[1] >= speed_best[1]):
        wind_d, wind_v = gust_best
    else:
        wind_d, wind_v = speed_best

    yr = defaultdict(list)
    for d, v in hist.items():
        if v.get("tempAvg") is not None:
            yr[int(d[:4])].append(v["tempAvg"])
    full_years = sorted(y for y in yr if len(yr[y]) >= 350)
    trend = None
    if len(full_years) >= 3:
        ys = [st.mean(yr[y]) for y in full_years]
        mx, my = st.mean(full_years), st.mean(ys)
        denom = sum((x - mx) ** 2 for x in full_years)
        if denom:
            trend = sum((full_years[i] - mx) * (ys[i] - my)
                        for i in range(len(full_years))) / denom

    ymp = defaultdict(float)
    for d, v in hist.items():
        ymp[d[:7]] += v.get("precipTotal", 0) or 0
    permonth = defaultdict(list)
    for ym, t in ymp.items():
        permonth[int(ym[5:7])].append(t)
    wettest_m = max(permonth, key=lambda m: st.mean(permonth[m]))

    return {
        "mean_t": st.mean(tavg_all) if tavg_all else None,
        "mean_hum": st.mean(hum_all) if hum_all else None,
        "frost_days": sum(1 for v in vals if v.get("tempLow") is not None and v["tempLow"] <= 0),
        "tmax_d": tmax_d, "tmax_v": tmax_v, "tmin_d": tmin_d, "tmin_v": tmin_v,
        "prec_d": prec_d, "prec_v": prec_v, "wind_d": wind_d, "wind_v": wind_v,
        "trend": trend, "full_years": full_years, "wettest_m": wettest_m,
        "first_date": min(hist.keys()), "n_days": len(hist),
        "annual_precip": st.mean([sum(v.get("precipTotal", 0) or 0
                                  for d, v in hist.items() if d.startswith(str(y)))
                                  for y in full_years]) if full_years else None,
    }


# Nearby towns without an official ARSO station. Coordinates and elevations
# are sourced from Slovenian Wikipedia infoboxes (verified individually —
# NOT estimated); km/bearing from IREICA1 are computed (haversine), not
# hand-typed, so they stay correct if the station's own coordinates ever
# change. Each town also gets a lapse-rate-adjusted temperature estimate
# (standard 0.65 °C/100 m environmental lapse rate applied to the station's
# own measured stats) and a geography-grounded microclimate note — real
# differentiation per page, not a template with the name swapped.
NEARBY_TOWNS = [
    {"slug": "vreme-mozirje", "town": "Mozirje", "loc": "Mozirju", "gen": "Mozirja",
     "lat": 46.338050, "lon": 14.957203, "elev": 340,
     # Postaja je 3 km stran in skoraj na isti višini, zato sta tu tudi izmerjenih
     # zadnjih 24 ur in primerjava krajev (tools/town_blocks.py).
     "blocks": True,
     "short": "spodnji del doline",
     "note": ("največji kraj in upravno središče spodnjega dela Zgornje Savinjske doline, "
              "na najširšem in najbolj odprtem delu dolinskega dna (Mozirsko polje), znan tudi "
              "po botaničnem parku Mozirski gaj"),
     "microclimate": ("Mozirje leži nekoliko niže in na širšem, bolj odprtem delu doline kot "
                       "postaja IREICA1, zato je manj podvrženo nočnemu zbiranju hladnega zraka "
                       "kot ožji, više ležeči kraji gorvodno — jutranje temperaturne inverzije so "
                       "tu praviloma šibkejše.")},
    {"slug": "vreme-nazarje", "town": "Nazarje", "loc": "Nazarjah", "gen": "Nazarij",
     "lat": 46.320208, "lon": 14.953128, "elev": 387,
     "short": "sotočje Drete in Savinje",
     "note": "kraj ob sotočju Drete in Savinje, na vhodu v Zadrečko dolino",
     "microclimate": ("Nazarje leži na sotočju dveh rek (Drete in Savinje), kjer se stikata dve "
                       "dolinski veji — to lokalno poveča vlažnost zraka in pogostost jutranje "
                       "megle glede na bolj enodolinsko lego postaje IREICA1.")},
    {"slug": "vreme-ljubno-ob-savinji", "town": "Ljubno ob Savinji", "loc": "Ljubnem ob Savinji",
     "gen": "Ljubnega ob Savinji", "lat": 46.349700, "lon": 14.834347, "elev": 434,
     "short": "zgornji del doline",
     "note": "kraj v ožjem, više ležečem zahodnem delu Zgornje Savinjske doline, gorvodno ob Savinji",
     "microclimate": ("Dolina se pri Ljubnem opazno zoži in strmi pobočji senčita dno doline dlje "
                       "v jutro kot pri postaji — v kombinaciji z višjo nadmorsko višino to pomeni "
                       "hladnejša zimska jutra in izrazitejšo temperaturno inverzijo.")},
    {"slug": "vreme-gornji-grad", "town": "Gornji Grad", "loc": "Gornjem Gradu", "gen": "Gornjega Grada",
     "lat": 46.296042, "lon": 14.807663, "elev": 431,
     "short": "Zadrečka dolina",
     "note": "središče Zadrečke doline — stranske, bolj zaprte rečne doline reke Drete, ločene od glavne Savinjske doline",
     "microclimate": ("Gornji Grad leži v Zadrečki dolini, ki je ožja in bolj zaprta stranska dolina "
                       "kot glavna dolina Savinje pri postaji IREICA1. Take zaprte stranske doline "
                       "so klasično bolj nagnjene k nabiranju hladnega zraka — pričakuj izrazitejše "
                       "in dlje trajajoče jutranje temperaturne inverzije, zlasti pozimi.")},
    {"slug": "vreme-luce", "town": "Luče", "loc": "Lučah", "gen": "Luč",
     "lat": 46.356461, "lon": 14.743625, "elev": 522,
     "short": "sotočje Savinje in Lučnice, vznožje Raduhe",
     "note": "kraj na sotočju Savinje in Lučnice, med Raduho (2062 m) in Dleskovško planoto",
     "microclimate": ("Luče ležijo bistveno više in globlje v dolini kot postaja IREICA1, tik pod "
                       "visokogorjem (Raduha, Dleskovška planota). Bližina visokih gora praviloma "
                       "pomeni več orografskih padavin in hladnejše razmere, kot jih kaže postaja — "
                       "glej temperaturno oceno spodaj.")},
    {"slug": "vreme-solcava", "town": "Solčava", "loc": "Solčavi", "gen": "Solčave",
     "lat": 46.420125, "lon": 14.691811, "elev": 644,
     "short": "vhod v Logarsko dolino, Kamniško-Savinjske Alpe",
     "note": "najvišje ležeč in najbolj alpski kraj v Zgornji Savinjski dolini, na vhodu v Logarsko dolino",
     "microclimate": ("Solčava leži skoraj 280 m više kot postaja IREICA1, globoko v ozki alpski "
                       "dolini na robu Kamniško-Savinjskih Alp. To je klimatsko najbolj različen kraj "
                       "v tem pregledu: pričakuj precej hladnejše in bolj namočeno vreme ter močne, "
                       "dolgotrajne zimske inverzije — v mrzlih jasnih nočeh se lahko dno doline "
                       "ohladi bistveno bolj kot pri postaji.")},
]


def relief_link(town, slug=None):
    """Odstavek s povezavo na »Živi relief« tega kraja (slug krajevne strani; brez njega Rečica)."""
    from relief_kraji import POGLEDI   # uvaža ta modul, zato šele ob klicu
    kid = slug.replace("vreme-", "") if slug else None
    if kid and kid not in POGLEDI:
        return ""
    href = f"/zivi-relief/?kraj={kid}" if kid else "/zivi-relief/"
    return (f'  <p id="relief">Je zdaj topleje v dolini ali na pobočjih? <a href="{href}">Živi relief: {town}</a> pokaže '
            f'temperaturo po višini za 24 ur naprej, po modelu.</p>')


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _bearing_compass(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlmb = math.radians(lon2 - lon1)
    x = math.sin(dlmb) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dlmb)
    deg = (math.degrees(math.atan2(x, y)) + 360) % 360
    dirs = ["severno", "severovzhodno", "vzhodno", "jugovzhodno",
            "južno", "jugozahodno", "zahodno", "severozahodno"]
    return dirs[int((deg + 22.5) // 45) % 8]


_OPPOSITE_COMPASS = {"severno": "južno", "južno": "severno",
                     "vzhodno": "zahodno", "zahodno": "vzhodno",
                     "severovzhodno": "jugozahodno", "jugozahodno": "severovzhodno",
                     "jugovzhodno": "severozahodno", "severozahodno": "jugovzhodno"}


def _opposite_compass(d):
    """_bearing_compass(postaja → kraj) pove, kje je KRAJ glede na postajo. Besedilo,
    ki opisuje POSTAJO glede na kraj (»postaja je 3 km jugozahodno od Mozirja«),
    mora uporabiti nasprotno smer -- prej je stalo obratno, na 6 krajevnih straneh,
    3 kampih in Logarski dolini."""
    return _OPPOSITE_COMPASS[d]


LAPSE_RATE_C_PER_100M = 0.65  # standard environmental lapse rate


def _forecast_markers(name):
    """Markerja WX-FCH/WX-FC7 z rezervnim besedilom; urni tools/inject_forecast.py ju napolni."""
    import inject_forecast as IF
    fc7 = (f'{IF.FC7_START}\n  <h2 id="napoved">Napoved, {name} — 7 dni</h2>\n'
           f'  <p>Napoved se osveži vsako uro.</p>\n  {IF.FC7_END}')
    fch = (f'{IF.FCH_START}\n  <h2 id="po-urah">Vreme po urah, {name}</h2>\n'
           f'  <p>Napoved po urah se osveži vsako uro.</p>\n  {IF.FCH_END}')
    return fch, fc7


def kraj_vrh(crumbs, h1, vir, kje=""):
    """Vrh krajevne strani; vsebino med markerji urno polnita injektorja (tools/kraji_okvir.py). `vir`: »postaja« ali »model«."""
    import kraji_okvir as KO
    import okvir as ok
    return ok.vrh_dela(crumbs_html(crumbs), h1, "\n" + KO.vrh_brez(vir, kje) + "\n", "\n" + KO.odgovor_brez() + "\n")


def kraj_kartice(fch, fc7, *druge):
    """Urna napoved s ploščicami, 7 dni, nato `druge` [(blok, širina)] kot kartice iste mreže."""
    import kraji_okvir as KO
    k = lambda blok, sir: f'<section class="ok-k v1 {sir}">\n{blok}\n</section>'  # noqa: E731
    return ('<div class="ok-mr kraj">\n' + k(fch, "ok-2 ok-v2") + "\n" + KO.ploscice_brez() + "\n" + k(fc7, "ok-2") + "\n"
            + "\n".join(k(b, w) for b, w in druge if b) + "\n</div>")


def kraj_telo(besedilo, podatki):
    """Daljše besedilo (levo, berljiva širina) in tabele z grafi (desno); na telefonu drugo pod drugim."""
    besedilo, podatki = (re.sub(r"(?<=[>\s(])-(?=\d)", "−", x) for x in (besedilo, podatki))   # pravi minus
    return f'<div class="ok-dvoje">\n<div class="ok-bes">\n{besedilo}\n</div>\n<div class="kraj-pod">\n{podatki}\n</div>\n</div>'


def monthly_climate(hist):
    """Mesečno podnebje postaje IREICA1 (samo meritve, brez ERA5): povprečna temperatura in
    povprečna mesečna vsota padavin. Mesec brez dovolj dni (< 20 na temperaturo; < 25 dni
    v posameznem mesecu za vsoto padavin) se ne šteje, tekoči mesec zato izpade."""
    temps, precs = defaultdict(list), defaultdict(float)
    days = defaultdict(int)
    for d, v in hist.items():
        if v.get("src") == "era5":
            continue
        m = int(d[5:7])
        if v.get("tempAvg") is not None:
            temps[m].append(v["tempAvg"])
        if v.get("precipTotal") is not None:
            precs[d[:7]] += v["precipTotal"]
            days[d[:7]] += 1
    per_month = defaultdict(list)
    for ym, tot in precs.items():
        if days[ym] >= 25:
            per_month[int(ym[5:7])].append(tot)
    out = {}
    for m in range(1, 13):
        if len(temps[m]) >= 20 and per_month[m]:
            out[m] = {"t": st.mean(temps[m]), "p": st.mean(per_month[m]), "n_p": len(per_month[m])}
    return out if len(out) == 12 else {}


def _month_bars_svg(vals, fmt, color, label):
    """Stolpčni graf 12 mesecev v dveh risbah (telefon, računalnik); številke so nad stolpci in v aria-label.
    `color` je žeton okvirja (»--blue«)."""
    aria = html.escape(label + ": " + ", ".join(f"{MES_NOM[m]} {fmt(vals[m])}" for m in range(1, 13)))
    lo, hi = min(list(vals.values()) + [0]), max(list(vals.values()) + [0])
    span = (hi - lo) or 1

    def risba(W, H, razred):
        zg, dno = 20, H - 24 - (18 if lo < 0 else 0)
        y = lambda v: zg + (dno - zg) * (1 - (v - lo) / span)  # noqa: E731
        sir = (W - 8) / 12
        p = [f'<path d="M4 {y(0):.1f}H{W - 4}" stroke="var(--mreza)"/>']
        for m in range(1, 13):
            v, c = vals[m], 4 + sir * (m - .5)
            p.append(f'<rect x="{c - sir * .32:.1f}" y="{min(y(v), y(0)):.1f}" width="{sir * .64:.1f}" height="{max(abs(y(v) - y(0)), 1.5):.1f}" rx="3" fill="var({color})"/>'
                     f'<text class="m" x="{c:.1f}" y="{y(v) - 6 if v >= 0 else y(v) + 15:.1f}" text-anchor="middle">{html.escape(fmt(v))}</text>'
                     f'<text x="{c:.1f}" y="{H - 6}" text-anchor="middle">{MES_NOM[m][:3]}</text>')
        return f'<svg viewBox="0 0 {W} {H}" class="ok-gr {razred}" role="img" aria-label="{aria}">{"".join(p)}</svg>'
    return risba(340, 180, "ok-tel") + risba(600, 200, "ok-pc")


def day_normal(hist, d, half=7):
    """Običajna povprečna dnevna temperatura za koledarski dan d: povprečje tempAvg istega dne ±half
    dni v ostalih letih (samo meritve postaje). None, če je primerjalnih dni premalo."""
    import datetime as _dt
    base = _dt.date.fromisoformat(d)
    vals = []
    for y in range(base.year - 8, base.year):
        try:
            c = base.replace(year=y)
        except ValueError:
            continue
        for k in range(-half, half + 1):
            v = hist.get((c + _dt.timedelta(days=k)).isoformat())
            if v and v.get("src") != "era5" and v.get("tempAvg") is not None:
                vals.append(v["tempAvg"])
    return st.mean(vals) if len(vals) >= 30 else None


def recent_days_block(hist, n=14):
    """Zadnjih n izmerjenih dni postaje: stolpec = najnižja–najvišja, pika = povprečje, črtica = običajno
    povprečje za ta čas. Vrne (stavek, svg). Osveži ga dnevni tek (history.json zaostaja za dan ali več)."""
    days = [d for d in sorted(hist) if hist[d].get("src") != "era5"
            and hist[d].get("tempHigh") is not None and hist[d].get("tempLow") is not None
            and hist[d].get("tempAvg") is not None][-n:]
    if len(days) < 7:
        return "", ""
    norm = {d: day_normal(hist, d) for d in days}
    lo, hi = min(hist[d]["tempLow"] for d in days), max(hist[d]["tempHigh"] for d in days)
    span = (hi - lo) or 1
    mn = lambda v, k=1: num(v, k).replace("-0", "0").replace("-", "−") if k == 0 else num(v).replace("-", "−")  # noqa: E731
    aria = html.escape("Izmerjena najnižja in najvišja temperatura po dnevih: " + ", ".join(
        f"{int(d[8:10])}. {int(d[5:7])}. {mn(hist[d]['tempLow'])} do {mn(hist[d]['tempHigh'])} °C" for d in days))

    def risba(W, H, razred):
        zg, dno = 22, H - 44
        y = lambda v: zg + (dno - zg) * (1 - (v - lo) / span)  # noqa: E731
        sir = (W - 8) / len(days)
        b = sir * .44
        p = [f'<path d="M4 {y(0):.1f}H{W - 4}" stroke="var(--mreza)" stroke-dasharray="3 3"/>'] if lo < 0 < hi else []
        for k, d in enumerate(days):
            v, c = hist[d], 4 + sir * (k + .5)
            top, bot = y(v["tempHigh"]), y(v["tempLow"])
            p.append(f'<rect x="{c - b / 2:.1f}" y="{top:.1f}" width="{b:.1f}" height="{max(bot - top, 2):.1f}" rx="{b / 2:.1f}" fill="var(--blue)" opacity=".5"/>')
            if norm[d] is not None:
                p.append(f'<path d="M{c - b / 2 - 3:.1f} {y(norm[d]):.1f}h{b + 6:.1f}" stroke="var(--muted)" stroke-width="2"/>')
            p.append(f'<circle cx="{c:.1f}" cy="{y(v["tempAvg"]):.1f}" r="3.6" fill="var(--amber)"/>'
                     f'<text class="m" x="{c:.1f}" y="{top - 6:.1f}" text-anchor="middle">{html.escape(mn(v["tempHigh"], 0))}</text>'
                     f'<text x="{c:.1f}" y="{bot + 14:.1f}" text-anchor="middle">{html.escape(mn(v["tempLow"], 0))}</text>'
                     f'<text x="{c:.1f}" y="{H - 6}" text-anchor="middle">{int(d[8:10])}.</text>')
        return f'<svg viewBox="0 0 {W} {H}" class="ok-gr {razred}" role="img" aria-label="{aria}">{"".join(p)}</svg>'
    svg = risba(340, 210, "ok-tel") + risba(600, 230, "ok-pc")
    dev = [hist[d]["tempAvg"] - norm[d] for d in days if norm[d] is not None]
    last = days[-1]
    sent = ""
    if dev and norm[last] is not None:
        avg_dev = st.mean(dev)
        dl_ = hist[last]["tempAvg"] - norm[last]

        def rel(x):
            return ("toplejši" if x > 0 else "hladnejši")
        sent = (f'Zadnjih {len(days)} izmerjenih dni je bilo v povprečju {num(abs(avg_dev))} °C '
                f'{"topleje" if avg_dev > 0 else "hladneje"} kot običajno za ta čas; zadnji izmerjeni dan '
                f'({int(last[8:10])}. {MES_GEN[int(last[5:7])]}) je bil s povprečjem {mn(hist[last]["tempAvg"])} °C '
                f'za {num(abs(dl_))} °C {"nad" if dl_ > 0 else "pod"} običajnim '
                f'({mn(norm[last])} °C, povprečje istega dne ±7 dni v prejšnjih letih).')
    return sent, svg


def town_climate_blocks(hist, t, lapse_corr, f, station=False):
    """Za krajevno stran: odgovor »Na kratko« + grafa temperature in padavin po mesecih.
    Temperatura je ocena (meritev postaje + višinski popravek, kot drugje na strani);
    padavine so meritev postaje in niso prilagojene kraju. Vse številke so izračunane."""
    mc = monthly_climate(hist)
    if not mc:
        return "", "", []
    town, loc = t["town"], t["loc"]
    tm = {m: mc[m]["t"] + lapse_corr for m in mc}
    pm = {m: mc[m]["p"] for m in mc}
    cold, warm = min(tm, key=tm.get), max(tm, key=tm.get)
    wet, dry = max(pm, key=pm.get), min(pm, key=pm.get)
    ann = sum(pm.values())
    def mn(v):
        return num(v).replace("-", "−")

    if station:
        kratko = (f'  <p class="archive-intro tnc-answer"><strong>Na kratko:</strong> v {loc} je po meritvah postaje '
                  f'IREICA1 (od {fmtd(f["first_date"])}) najhladnejši {MES_NOM[cold]} (povprečno {mn(tm[cold])} °C) '
                  f'in najtoplejši {MES_NOM[warm]} ({mn(tm[warm])} °C). Padavin pade povprečno {num(ann, 0)} mm na '
                  f'leto: največ v {MES_LOC[wet]} ({num(pm[wet], 0)} mm), najmanj v {MES_LOC[dry]} '
                  f'({num(pm[dry], 0)} mm). Vse vrednosti so izmerjene na postaji.</p>')
        chart = (f'  <h2 id="po-mesecih">Temperatura in padavine po mesecih</h2>\n'
                 f'  <p class="muted-note">Povprečja meritev postaje IREICA1 po koledarskih mesecih '
                 f'(brez ERA5, brez tekočega meseca).</p>\n'
                 f'  <h3>Povprečna temperatura (°C)</h3>\n  '
                 + _month_bars_svg(tm, lambda v: mn(v), "--amber", "Povprečna temperatura po mesecih, postaja IREICA1")
                 + f'\n  <h3>Povprečne padavine na mesec (mm)</h3>\n  '
                 + _month_bars_svg(pm, lambda v: num(v, 0), "--blue", "Povprečne padavine po mesecih, postaja IREICA1")
                 + '\n')
        qa = [
            (f"Kateri mesec je v {loc} najtoplejši in kateri najhladnejši?",
             f"Po meritvah postaje IREICA1 je najtoplejši {MES_NOM[warm]} (povprečno {mn(tm[warm])} °C), "
             f"najhladnejši pa {MES_NOM[cold]} ({mn(tm[cold])} °C)."),
            (f"Kdaj v {loc} pade največ padavin?",
             f"Največ padavin pade v {MES_LOC[wet]} (povprečno {num(pm[wet], 0)} mm), najmanj v "
             f"{MES_LOC[dry]} ({num(pm[dry], 0)} mm); letno povprečno {num(ann, 0)} mm."),
        ]
        return kratko, chart, qa
    kratko = (f'  <p class="archive-intro tnc-answer"><strong>Na kratko:</strong> v {loc} je po meritvah postaje '
              f'IREICA1 (od {fmtd(f["first_date"])}), preračunanih na {t["elev"]} m n. m., najhladnejši '
              f'{MES_NOM[cold]} (okrog {mn(tm[cold])} °C) in najtoplejši {MES_NOM[warm]} (okrog {mn(tm[warm])} °C). '
              f'Padavin pade povprečno {num(ann, 0)} mm na leto: največ v {MES_LOC[wet]} ({num(pm[wet], 0)} mm), '
              f'najmanj v {MES_LOC[dry]} ({num(pm[dry], 0)} mm). Temperatura je ocena, padavine so izmerjene '
              f'na Rečici ob Savinji.</p>')
    chart = (f'  <h2 id="po-mesecih">Temperatura in padavine po mesecih, {town}</h2>\n'
             f'  <p class="muted-note">Povprečja meritev postaje IREICA1 po koledarskih mesecih. Temperatura je '
             f'prilagojena nadmorski višini {t["gen"]} ({"+" if lapse_corr >= 0 else "−"}{num(abs(lapse_corr), 1)} °C), '
             f'padavine so izmerjene na postaji in niso prilagojene kraju (v {t["loc"]} jih je lahko več ali manj).</p>\n'
             f'  <h3>Povprečna temperatura (ocena, °C)</h3>\n  '
             + _month_bars_svg(tm, lambda v: mn(v), "--amber", f"Ocenjena povprečna temperatura po mesecih, {town}")
             + f'\n  <h3>Povprečne padavine na mesec (mm, postaja)</h3>\n  '
             + _month_bars_svg(pm, lambda v: num(v, 0), "--blue", "Povprečne padavine po mesecih, postaja IREICA1")
             + '\n')
    qa = [
        (f"Kateri mesec je v {loc} najtoplejši in kateri najhladnejši?",
         f"Po meritvah postaje IREICA1, preračunanih na {t['elev']} m n. m., je najtoplejši {MES_NOM[warm]} "
         f"(okrog {mn(tm[warm])} °C), najhladnejši pa {MES_NOM[cold]} (okrog {mn(tm[cold])} °C). "
         f"To je ocena, ne meritev v {loc}."),
        (f"Kdaj v {loc} pade največ padavin?",
         f"Na najbližji postaji pade največ padavin v {MES_LOC[wet]} (povprečno {num(pm[wet], 0)} mm), "
         f"najmanj v {MES_LOC[dry]} ({num(pm[dry], 0)} mm); letno povprečno {num(ann, 0)} mm. "
         f"Vrednosti so izmerjene na Rečici ob Savinji."),
    ]
    return kratko, chart, qa


def gen_nearby_town_pages(hist, sitemap_urls):
    """Honest 'nearest station' pages for neighbouring towns without a station —
    each with a real distance/bearing/elevation computed from its own
    coordinates, a lapse-rate-adjusted temperature estimate, and a
    geography-specific microclimate note, so pages are genuinely
    differentiated rather than a template with the town name swapped."""
    import kraji_okvir as KO
    import okvir as ok
    from town_blocks import _acc
    f = climate_facts(hist)
    lastmod = max(hist.keys())

    def dl(d):
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        return f'<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}. {MES_GEN[m]} {y}</a>'

    trend = f["trend"]
    trend_txt = (f"+{num(trend, 2)} °C na leto" if trend and trend > 0
                 else f"{num(trend, 2)} °C na leto")

    for t in NEARBY_TOWNS:
        town = t["town"]
        km = _haversine_km(LAT, LON, t["lat"], t["lon"])
        dirn = _bearing_compass(LAT, LON, t["lat"], t["lon"])
        dirn_st = _opposite_compass(dirn)
        elev_diff = t["elev"] - ELEV
        lapse_corr = -LAPSE_RATE_C_PER_100M * elev_diff / 100
        est_mean_t = f["mean_t"] + lapse_corr if f["mean_t"] is not None else None

        url = f"/{t['slug']}/"
        rel = f"{t['slug']}/index.html"
        kratko, month_charts, month_qa = town_climate_blocks(hist, t, lapse_corr, f)

        # Poizvedba je »vreme {kraj}« (+ »po urah«): naslov mora obljubiti prav to, kar
        # stran ima (trenutna meritev, urna napoved, 7 dni). Pojasnilo, da kraj nima
        # lastne postaje, je v opisu in v vidnem bloku.
        title = f"Vreme {town} danes, po urah in 7 dni"
        # Opis začne s tem, kar bralec dobi (meritev, urna napoved, 7 dni); pojasnilo o postaji
        # je na koncu: prej je snippet odprl z »nima lastne postaje«.
        desc = (f"Vreme {town}: izmerjena temperatura, veter in padavine ter napoved po urah in za "
                f"7 dni. Najbližja meritev: IREICA1 na Rečici, {num(km,0)} km {dirn_st}, "
                f"{abs(elev_diff):.0f} m {'niže' if elev_diff > 0 else 'više'}.")

        crumbs = [("Meteorec", "/"), ("Vreme Zgornja Savinjska dolina", "/vreme-zgornja-savinjska-dolina/"),
                  (f"Vreme {town}", None)]

        disclaimer = (f'  <div class="partial-note">Pomembno: {town} nima lastne uradne '
                      f'meteorološke postaje. Napoved na tej strani je izračunana za koordinate kraja, meritve pa so s postaje '
                      f'<strong>IREICA1 na Rečici ob Savinji</strong> ({ELEV} m n. m.): to so najbližje '
                      f'neprekinjene meritve, približno <strong>{num(km,0)} km {dirn_st}</strong> od {t["gen"]}. '
                      f'{town} leži na {t["elev"]} m n. m., '
                      f'kar je <strong>{abs(elev_diff):.0f} m {"više" if elev_diff > 0 else "niže"}</strong> '
                      f'od postaje — ocene spodaj to upoštevajo, a niso izmerjene v samem kraju.</div>'
                      .replace("\n", " "))

        intro = f'''  <p class="archive-intro">
  <strong>{town}</strong> je {t["note"]}. Postaja IREICA1 ({num(km,0)} km {dirn_st}, {t["elev"]} m n. m. v {t["loc"]}
  proti {ELEV} m pri postaji) ponuja {f["n_days"]} dni realnih meritev — za razliko od splošnih napovedi,
  ki za to območje računajo le iz modela. {t["microclimate"]}</p>'''

        est_row = (f'    <tr><th>Ocenjena povprečna letna temperatura</th>'
                   f'<td>{num(est_mean_t)} °C <span class="muted-note" style="display:inline">'
                   f'(postaja {num(f["mean_t"])} °C {"−" if lapse_corr < 0 else "+"}{num(abs(lapse_corr),2)} °C '
                   f'zaradi {abs(elev_diff):.0f} m višinske razlike)</span></td></tr>'
                   if est_mean_t is not None else "")

        facts = f'''  <h2>Ocenjeno podnebje v {t["loc"]} (izpeljano iz meritev IREICA1)</h2>
  <p class="muted-note">Temperaturna ocena uporablja standardni vertikalni temperaturni gradient
  ({num(LAPSE_RATE_C_PER_100M,2)} °C/100 m) za prilagoditev dejanskih meritev postaje IREICA1 nadmorski višini
  {t["gen"]}. To je fizikalno utemeljena ocena, ne meritev na kraju samem.</p>
  <table class="stats">
{est_row}
    <tr><th>Nadmorska višina</th><td>{t["elev"]} m ({"+" if elev_diff >= 0 else ""}{elev_diff:.0f} m glede na postajo)</td></tr>
    <tr><th>Razdalja in smer od postaje</th><td>{num(km,1)} km {dirn}</td></tr>
    <tr><th>Absolutni temperaturni razpon (postaja)</th><td>{num(f["tmin_v"])} °C … {num(f["tmax_v"])} °C</td></tr>
    <tr><th>Dni z zmrzaljo pri postaji (od 2019)</th><td>{f["frost_days"]}</td></tr>
    <tr><th>Povprečna relativna vlažnost (postaja)</th><td>{num(f["mean_hum"], 0)} %</td></tr>
    <tr><th>Povprečne letne padavine (postaja)</th><td>{num(f["annual_precip"], 0)} mm</td></tr>
    <tr><th>Dnevni rekord padavin (postaja)</th><td>{num(f["prec_v"])} mm ({dl(f["prec_d"])})</td></tr>
    <tr><th>Trend segrevanja (postaja)</th><td>{trend_txt}</td></tr>
  </table>'''

        if est_mean_t is not None:
            comparison = f'''  <h2>Primerjava z Rečico ob Savinji</h2>
  <p>{town} leži {abs(elev_diff):.0f} m {"više" if elev_diff > 0 else "niže"} in {num(km,0)} km
  {dirn} od postaje IREICA1. Ob taki višinski razliki ocena kaže povprečno letno
  temperaturo okrog {num(est_mean_t)} °C, torej približno {num(abs(lapse_corr),1)} °C
  {"hladneje" if lapse_corr < 0 else "topleje"} kot na sami postaji na Rečici ob Savinji.
  Razlika je največja ob jasnih, mirnih nočeh, ko se po dnu doline nabira hladen zrak — takrat
  lahko dejansko odstopanje preseže samo višinsko oceno (glej mikroklimo zgoraj); ob vetrovnem
  ali oblačnem vremenu je razlika praviloma manjša.</p>'''
        else:
            comparison = ""

        cta = ok.povezave(("/", "thermometer", "Trenutno vreme v živo"), ("/vreme-recica-ob-savinji/", "cloud-fog", "Mikroklima doline: megla, inverzija, veter"),
                          ("/vreme/", "calendar", "Vremenski arhiv po dnevih od 2019"))

        # Napoved: markerja + preprost rezervni zapis. Za razliko od postaje
        # (ki ima MTR kot rezervo iz committanega napoved-modela.json) vaške
        # strani nimajo lastnega committanega napovednega vira, zato je
        # rezerva samo besedilo — pravo Open-Meteo napoved za koordinate
        # kraja (ne postaje) vsako uro napolni tools/inject_forecast.py.
        import inject_forecast as IF
        fc7 = (f'{IF.FC7_START}\n  <h2 id="napoved">Napoved, {town} — 7 dni</h2>\n'
               f'  <p>Napoved se osveži vsako uro.</p>\n  {IF.FC7_END}')
        fch = (f'{IF.FCH_START}\n  <h2 id="po-urah">Vreme po urah, {town}</h2>\n'
               f'  <p>Napoved po urah se osveži vsako uro.</p>\n  {IF.FCH_END}')

        # Statična meritev takoj pod naslovom (isti blok kot na /vreme-recica-ob-savinji/).
        # Kraj in »kje je postaja« zapišemo kot atributa, da urni
        # tools/inject_current_weather.py ve, katera stran je krajevna -- podatki o kraju
        # so tako samo tu. Besedilo gradi ista funkcija kot drugod, ne podvajaj je.
        from inject_current_weather import build_block_history as _bbh, TAIL_TOWN, CLS_RECICA
        wx_now = _bbh(TAIL_TOWN, CLS_RECICA, (
            t["loc"],
            f"{num(km,0)} km {dirn_st} od {t['gen']}, {abs(elev_diff):.0f} m "
            f"{'niže' if elev_diff > 0 else 'više'}"))

        import town_blocks as TB
        h24 = f'{TB.fallback_24h(t["loc"])}\n' if t.get("blocks") else ""
        cmp_block = f"{TB.fallback_cmp()}\n" if t.get("blocks") else ""
        sum_block = "" if t.get("blocks") else f'{TB.fallback_sum("v " + t["loc"])}\n'

        others = [o for o in NEARBY_TOWNS if o["slug"] != t["slug"]]
        nearby_links = ('  <h2>Vreme po krajih v dolini</h2>\n'
                         '  <p>Pregled vseh krajev na enem mestu: '
                         '<a href="/vreme-zgornja-savinjska-dolina/">Vreme Zgornja Savinjska '
                         'dolina</a>.</p>\n'
                         '  <div class="card-grid">\n' + "\n".join(
            f'    <a class="phenom-card" href="/{o["slug"]}/">{o["town"]}<div class="ph-count">'
            f'{num(_haversine_km(LAT, LON, o["lat"], o["lon"]), 0)} km, {o["elev"]} m n. m.</div></a>'
            for o in others
        ) + "\n  </div>")

        own_camps = [c for c in VALLEY_CAMPS if c["anchor_slug"] == t["slug"]]
        if own_camps:
            nearby_links += ('\n  <p>Kampiranje v okolici: ' + " · ".join(
                f'<a href="/{c["slug"]}/">Vreme {c["name"]}</a>' for c in own_camps
            ) + '</p>')
        if t["slug"] == "vreme-solcava":
            nearby_links += ('\n  <p>Naprej po dolini: '
                              '<a href="/vreme-logarska-dolina/">Vreme Logarska dolina</a></p>')

        qa = [
            (f"Ima {town} svojo vremensko postajo?",
             f"{town} nima lastne uradne postaje ARSO. Najbližje neprekinjene meritve vremena "
             f"prihajajo s postaje IREICA1 na Rečici ob Savinji, približno {num(km,0)} km {dirn_st}."),
            (f"Kako daleč od postaje IREICA1 je {town} in na kateri višini leži?",
             f"Postaja IREICA1 na Rečici ob Savinji je približno {num(km,0)} km {dirn_st} od {t['gen']}, "
             f"{town} pa leži na {t['elev']} m n. m. — {abs(elev_diff):.0f} m "
             f"{'više' if elev_diff > 0 else 'niže'} od postaje ({ELEV} m)."),
            (f"So meritve IREICA1 reprezentativne za {town}?",
             f"{t['microclimate']} Temperaturna ocena zgoraj upošteva višinsko razliko, a ostaja ocena, "
             f"ne meritev na kraju samem — dejanske lokalne razlike (osončenost, veter, megla) so mogoče."),
            (f"Kje najdem trenutno vreme za {town}?",
             ("Na vrhu te strani je" if km <= KO.NAJDLJE_KM else f"Na vrhu te strani je napoved za {_acc(town)} za tekočo uro, nižje pa") +
             f" zadnja meritev postaje IREICA1, osvežena vsako uro; vrednosti iz "
             f"minute v minuto so na naslovni strani Meteorec (meteorec.si). Meritev je z najbližje "
             f"postaje, {num(km,0)} km {dirn_st} od {t['gen']}, ne iz kraja samega."),
        ]
        if est_mean_t is not None:
            qa.append((
                f"Kako se po temperaturi razlikujeta {town} in Rečica ob Savinji?",
                f"Po oceni iz višinske razlike je v {t['loc']} povprečno okrog {num(abs(lapse_corr),1)} °C "
                f"{'hladneje' if lapse_corr < 0 else 'topleje'} kot na postaji IREICA1 na Rečici ob "
                f"Savinji, zaradi {abs(elev_diff):.0f} m višinske razlike. Razlika je največja ob "
                f"jasnih, mirnih nočeh."
            ))
        qa += month_qa
        faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
            f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
        ) + "\n  </div>"

        place_about = (f'<script type="application/ld+json">\n'
                       f'{{"@context":"https://schema.org","@type":"Place",'
                       f'"name":{json.dumps(town)},"address":{{"@type":"PostalAddress",'
                       f'"addressLocality":{json.dumps(town)},'
                       f'"addressRegion":"Zgornja Savinjska dolina","addressCountry":"SI"}},'
                       f'"geo":{{"@type":"GeoCoordinates","latitude":{t["lat"]},"longitude":{t["lon"]},'
                       f'"elevation":{t["elev"]}}}}}\n</script>')
        schema = "\n".join([
            webpage_schema(url, title, desc),
            crumbs_schema(crumbs),
            faq_schema(qa),
            place_about,
        ])

        blizu = km <= KO.NAJDLJE_KM
        vrh = kraj_vrh(crumbs, f"Vreme {town}", "postaja" if blizu else "model", f"{num(km,0)} km stran")
        zdaj = f'  <h2 id="meritev">Zadnja meritev najbližje postaje</h2>\n{wx_now}'
        kart = (kraj_kartice(fch, fc7, (h24, "ok-2"), (cmp_block, "ok-2"), (zdaj + chr(10) + kratko + chr(10) + cta, "ok-2")) if t.get("blocks")
                else kraj_kartice(fch, fc7, (sum_block, "ok-2"), (zdaj, "ok-sir")))
        blok = bool(t.get("blocks"))
        levo = f'''{"" if blok else kratko}
{disclaimer}
{intro}
  <p class="muted-note">Najbližja postaja IREICA1 · {num(km,1)} km {dirn_st} · {t["elev"]} m n. m. · Zgornja Savinjska dolina</p>
{relief_link(town, t["slug"])}
{"" if blok else cta}
{comparison}
{faq_html}'''
        body = f'''{vrh}
{kart}
{kraj_telo(levo, facts + chr(10) + month_charts)}
{nearby_links}
  <p class="muted-note">Vir meritev: postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.).
  Vrednosti niso izmerjene v {t["loc"]}, temveč na najbližji postaji in po potrebi višinsko prilagojene.
  Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/vreme-recica-ob-savinji/">← Vreme Rečica ob Savinji</a>'''

        html = page_shell(title, desc, url, schema, body, okvir="kraji")
        write_page(rel, html, force=True)
        # V CORE (tools/seo_audit.py) — core_sitemap_entries() jo doda v sitemap.xml.
        # Tu je NAMENOMA ne dodajamo v sitemap_urls (sitemap-weather.xml): če je URL
        # v obeh, core_sitemap_entries() jo izpusti ("covered"), stran pa potem obtiči
        # v sitemap-weather.xml med 2000+ dnevnimi arhivskimi stranmi namesto v
        # sitemap.xml, kjer iskalniki pričakujejo evergreen strani po krajih.


def gen_extreme_weather_hub(hist, sitemap_urls):
    """/ekstremno-vreme/ — razdelilnik po TIPU NEVARNOSTI (SEO audit točka 49).

    Namenoma NE našteva posameznih dogodkov: to že delajo /pojavi/ (arhivi po
    pragovih), /rekord/ (superlativi) in /novosti/ (zaznani dogodki). Četrti
    seznam istih dogodkov bi bil podvojitev. Kar ni obstajalo, je skupen vstop
    po nevarnostih — toča, poplave in veter doslej niso imeli nadrejene strani,
    /toca/ in /vodostaj-savinje/ pa v ta sklop nista bila povezana od nikoder.
    """
    url = "/ekstremno-vreme/"
    rel = "ekstremno-vreme/index.html"
    lastmod = max(hist.keys())
    f = climate_facts(hist)

    n_frost = sum(1 for v in hist.values() if is_frost(v))
    n_hot = sum(1 for v in hist.values() if is_hot(v))
    n_rain = sum(1 for v in hist.values() if is_heavy_rain(v))

    title = "Ekstremno vreme v Zgornji Savinjski dolini"
    desc = (f"Vročina, mraz, nalivi, toča, poplave, veter in suša v Zgornji Savinjski "
            f"dolini — arhivi, rekordi in opozorila, izmerjeni na postaji IREICA1 od "
            f"{fmtd(f['first_date'])}.")
    crumbs = [("Meteorec", "/"), ("Ekstremno vreme", None)]

    intro = f'''  <p class="archive-intro">
  Ta stran je razdelilnik: po posameznih vrstah izrednega vremena vodi do arhivov,
  rekordov in opozoril, ki jih Meteorec že vodi. Podatki izhajajo iz
  <strong>{f["n_days"]} dni</strong> meritev postaje <strong>IREICA1</strong> na Rečici ob
  Savinji od {fmtd(f["first_date"])}, opozorila in vodostaj pa iz uradnih virov.</p>'''

    # (naslov, opis, [(besedilo povezave, url), …]) — vsi cilji obstajajo že prej;
    # hub ne uvaja nobene nove vsebine, samo pot do nje.
    hazards = [
        ("Vročina in vročinski valovi",
         f"Postaja je doslej zabeležila <strong>{n_hot} vročih dni</strong>. Absolutni "
         f"rekord znaša {num(f['tmax_v'])} °C.",
         [("Arhiv vročih dni", "/pojavi/vroč-dan/"),
          ("Najvišja izmerjena temperatura", "/rekord/najvisja-temperatura/"),
          ("Najbolj vroč mesec", "/rekord/najbolj-vroc-mesec/")]),
        ("Mraz in zmrzal",
         f"<strong>{n_frost} dni z zmrzaljo</strong> (najnižja dnevna temperatura ≤ 0 °C); "
         f"najnižja izmerjena temperatura je {num(f['tmin_v'])} °C. Dno doline se ponoči "
         f"ohladi bolj kot okoliška pobočja.",
         [("Arhiv dni z zmrzaljo", "/pojavi/zmrzal/"),
          ("Najnižja izmerjena temperatura", "/rekord/najnizja-temperatura/"),
          ("Mikroklima in inverzije", "/vreme-recica-ob-savinji/")]),
        ("Nalivi in obilne padavine",
         f"<strong>{n_rain} dni</strong> z vsaj 20 mm padavin; dnevni rekord je "
         f"{num(f['prec_v'])} mm.",
         [("Arhiv nalivov", "/pojavi/naliv/"),
          ("Največ padavin v enem dnevu", "/rekord/najvec-padavin-v-dnevu/"),
          ("Padavine — klimatologija", "/padavine/")]),
        ("Nevihte in toča",
         "Nevihtno napoved (CAPE, strižni veter, verjetnost toče) in sledilnik toče s "
         "prijavami iz doline vodita ločeni strani.",
         [("Nevihtna napoved", "/nevihte/"),
          ("Toča — sledilnik in arhiv prijav", "/toca/")]),
        ("Poplave in vodostaj Savinje",
         "Pretok in vodostaj Savinje s 7-dnevno napovedjo ter zgodovino poplav, vključno "
         "z avgustom 2023.",
         [("Vodostaj in pretok Savinje", "/vodostaj-savinje/")]),
        ("Veter",
         f"Najmočnejši izmerjeni sunek doslej: {num(f['wind_v'])} km/h. Vetrovi v dolini "
         f"so večinoma šibki in kanalizirani po njeni osi.",
         [("Najmočnejši veter", "/rekord/najmocnejsi-veter/")]),
        ("Suša",
         "Daljša sušna obdobja zaznava samodejni pregled dogodkov; najbolj suhi meseci so "
         "zbrani med rekordi.",
         [("Zaznani vremenski dogodki", "/novosti/"),
          ("Najbolj sušen mesec", "/rekord/najbolj-suh-mesec/"),
          ("Vodna bilanca in kmetijstvo", "/agrometeo/")]),
    ]

    cards = []
    for h2, lead, links in hazards:
        ls = " · ".join(f'<a href="{u}">{t}</a>' for t, u in links)
        cards.append(f'  <h2>{h2}</h2>\n  <p>{lead}</p>\n  <p>{ls}</p>')
    hazards_html = "\n".join(cards)

    # Poštenost: česa postaja ne meri, povemo, namesto da bi vrzel zapolnili z
    # izpeljano vrednostjo (isto načelo kot pri snegu v batch 6).
    gaps = ('  <h2>Česa tu ni</h2>\n'
            '  <p>Postaja IREICA1 <strong>ne meri snežne odeje</strong>, zato Meteorec nima '
            'arhiva snežnih dni — take vrednosti bi bile ocena, ne meritev. Prav tako ni '
            'ločenega arhiva pozebe: zabeleženi so dnevi z zmrzaljo, ne pa škoda na '
            'rastlinah, ki je odvisna od faze rasti.</p>')

    qa = [
        ("Katero izredno vreme je v Zgornji Savinjski dolini najpogostejše?",
         f"Po meritvah postaje IREICA1 so daleč najpogostejši dnevi z zmrzaljo "
         f"({n_frost} dni), sledijo vroči dnevi ({n_hot}) in dnevi z vsaj 20 mm padavin "
         f"({n_rain})."),
        ("Kje najdem opozorila za nevihte in točo?",
         "Nevihtna napoved z indeksi nestabilnosti je na strani /nevihte/, aktivna "
         "opozorila ARSO in prijave toče iz doline pa na strani /toca/."),
        ("Ali Meteorec spremlja poplave?",
         "Da — vodostaj in pretok Savinje s 7-dnevno napovedjo ter pregled preteklih "
         "poplav, vključno s katastrofalno poplavo avgusta 2023, so na strani "
         "/vodostaj-savinje/."),
    ]
    faq_html = ("  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>")

    schema = "\n".join([webpage_schema(url, title, desc), crumbs_schema(crumbs),
                        faq_schema(qa)])
    body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Ekstremno vreme v Zgornji Savinjski dolini</h1>
  <p class="post-meta">Vročina · mraz · nalivi · toča · poplave · veter · suša</p>
{intro}
{hazards_html}
{gaps}
{faq_html}
  <p class="muted-note">Vir meritev: postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.).
  Opozorila in vodostaj so iz uradnih virov (ARSO), kar je navedeno na posameznih straneh.
  Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/vreme-zgornja-savinjska-dolina/">← Vreme Zgornja Savinjska dolina</a>'''

    write_page(rel, page_shell(title, desc, url, schema, body), force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "weekly", "0.7"))


def gen_valley_hub_page(hist, sitemap_urls):
    """Topical hub stran /vreme-zgornja-savinjska-dolina/, ki poveže postajo
    IREICA1 (edina referenca za vso dolino) z vsemi sedmimi kraji doline na
    enem mestu — glej SEO audit 2026-08, točka 4: dolina kot celota doslej ni
    imela svojega vstopnega URL-ja, samo omembe znotraj drugih strani."""
    url = "/vreme-zgornja-savinjska-dolina/"
    rel = "vreme-zgornja-savinjska-dolina/index.html"
    lastmod = max(hist.keys())
    import okvir as ok
    f = climate_facts(hist)
    trend, full_years = f["trend"], f["full_years"]
    trend_txt = (f"+{num(trend, 2)} °C na leto" if trend and trend > 0
                 else f"{num(trend, 2)} °C na leto")

    title = "Vreme Savinjska: Zgornja Savinjska dolina, danes in 7 dni"
    desc = (f"Vreme Savinjska (Zgornja Savinjska dolina): meritev v živo, napoved po urah in "
             f"za 7 dni. Rečica ob Savinji, Mozirje, Nazarje, Ljubno, Gornji Grad, Luče in "
             f"Solčava. Postaja IREICA1.")

    crumbs = [("Meteorec", "/"), ("Vreme Zgornja Savinjska dolina", None)]

    intro = f'''  <p class="archive-intro">
  <strong>Zgornja Savinjska dolina</strong> se razteza od Nazarij in Mozirja na vzhodu do
  Solčave in Logarske doline na zahodu, ob reki Savinji pod Kamniško-Savinjskimi Alpami.
  Če iščeš <em>vreme Savinjska</em>, je to stran za zgornji del doline: na vrhu sta meritev in
  napoved, nižje pa pojasnilo, katere dele Savinjske regije pokrivamo in katerih ne.
  Edina postaja z neprekinjenimi meritvami v dolini je <strong>IREICA1</strong> na Rečici ob
  Savinji ({ELEV} m n. m.), ki od {fmtd(f["first_date"])} meri temperaturo, padavine, vlago
  in veter — skupaj že <strong>{f["n_days"]} dni</strong> podatkov. Na tej strani so povezave
  do vremena v vseh sedmih krajih doline.</p>'''

    climate = f'''  <h2>Podnebje doline v številkah</h2>
  <p>Povprečna letna temperatura na postaji IREICA1 znaša <strong>{num(f["mean_t"])} °C</strong>,
  povprečno pade <strong>{num(f["annual_precip"], 0)} mm</strong> padavin na leto, dolina pa se
  po podatkih postaje segreva za približno <strong>{trend_txt}</strong>
  (obdobje {full_years[0]}–{full_years[-1]}). Absolutni temperaturni razpon sega od
  {num(f["tmin_v"])} °C do {num(f["tmax_v"])} °C. Podrobneje: <a href="/klima/">klima Rečice ob
  Savinji</a>, <a href="/rekord/">vsi rekordi postaje</a>.</p>'''

    def card(href, label, sub):
        return (f'    <a class="phenom-card" href="{href}">{label}'
                f'<div class="ph-count">{sub}</div></a>')

    cards = [card("/vreme-recica-ob-savinji/", "Rečica ob Savinji",
                   f"postaja IREICA1 · {ELEV} m n. m.")]
    for t in NEARBY_TOWNS:
        km = _haversine_km(LAT, LON, t["lat"], t["lon"])
        cards.append(card(f"/{t['slug']}/", t["town"],
                           f"{num(km, 0)} km od postaje · {t['elev']} m n. m. · {t['short']}"))
    towns_html = ('  <h2>Vreme po krajih v dolini</h2>\n'
                  '  <p>Vsak kraj ima svojo stran z lokalno mikroklimo, izpeljano iz meritev '
                  'edine postaje v dolini.</p>\n'
                  '  <div class="card-grid">\n' + "\n".join(cards) + '\n  </div>\n'
                  '  <p>Naprej proti Kamniško-Savinjskim Alpam: '
                  '<a href="/vreme-logarska-dolina/">Vreme Logarska dolina</a>.</p>')

    # Meritev v živo in napoved sta glavni odgovor na poizvedbo »vreme …«. Podatki so s
    # postaje na dolinskem dnu (Rečica), kraj/»kje je postaja« pa zapišemo kot atributa,
    # da ju urni tools/inject_current_weather.py prepozna (isti vzorec kot krajevne strani).
    from inject_current_weather import build_block_history as _bbh, TAIL_TOWN, CLS_RECICA
    wx_now = _bbh(TAIL_TOWN, CLS_RECICA, (
        "Zgornji Savinjski dolini", "edina postaja v dolini, na dolinskem dnu"))
    fch_m, fc7_m = _forecast_markers("Zgornja Savinjska dolina")

    regija = '''  <h2>Savinjska: katera Savinjska je mišljena?</h2>
  <p>»Savinjska« je v vsakdanjem govoru lahko Zgornja Savinjska dolina (od Nazarij do Solčave),
  Spodnja Savinjska dolina (Žalec, Polzela, Prebold) ali cela Savinjska statistična regija
  (z Velenjem in Celjem). <strong>Meteorec pokriva zgornji del doline</strong>: edina postaja,
  IREICA1, stoji na Rečici ob Savinji, zato meritev in napoved na tej strani veljata za dno
  Zgornje Savinjske doline. Za Žalec, Celje ali Velenje te postaje ne smeš jemati kot meritve
  v njihovem kraju: razdalje so deset do trideset kilometrov in lege so drugačne. Za tiste kraje
  uporabi uradno napoved <a href="https://meteo.arso.gov.si/" rel="noopener">Agencije
  Republike Slovenije za okolje (ARSO)</a>.</p>'''

    cta = ok.povezave(("/vreme-recica-ob-savinji/", "thermometer", "Trenutno vreme na Rečici ob Savinji"), ("/vreme/", "calendar", "Vremenski arhiv po dnevih od novembra 2019"),
                      ("/rekord/", "trophy", "Rekordi doline: temperatura, padavine, veter"))

    qa = [
        ("Kakšno je vreme v Savinjski dolini danes?",
         "Trenutno vreme za zgornji del Savinjske doline je na vrhu te strani: meritev postaje "
         "IREICA1 na Rečici ob Savinji, ki se osveži vsako uro, ter napoved po urah in za 7 dni. "
         "Za Spodnjo Savinjsko dolino (Žalec, Celje) te postaje ne uporabljaj kot meritve v "
         "kraju; za tiste kraje je pravi vir ARSO."),
        ("Kateri kraji sodijo v Zgornjo Savinjsko dolino?",
         "Zgornja Savinjska dolina zajema Rečico ob Savinji, Mozirje, Nazarje, Ljubno ob "
         "Savinji, Gornji Grad, Luče in Solčavo, ob reki Savinji pod Kamniško-Savinjskimi "
         "Alpami."),
        ("Kje je edina vremenska postaja v dolini?",
         f"Edina postaja z neprekinjenimi meritvami je IREICA1 na Rečici ob Savinji "
         f"({ELEV} m n. m.), v obratovanju od {fmtd(f['first_date'])}. Za druge kraje so na "
         f"voljo ocene, prilagojene njihovi nadmorski višini in legi."),
        ("Zakaj se vreme med kraji v dolini razlikuje?",
         "Dolina je ozka alpska dolina z veliko višinsko razliko med kraji (od 366 m pri "
         "Rečici do 644 m pri Solčavi) in različnimi legami — nekateri kraji ležijo na "
         "sotočjih rek, drugi v stranskih dolinah, kar vpliva na meglo, inverzije in "
         "padavine."),
        ("Se podnebje v Zgornji Savinjski dolini segreva?",
         f"Da. Iz arhiva postaje IREICA1 je razviden trend naraščanja povprečne letne "
         f"temperature za približno {trend_txt} v obdobju {full_years[0]}–{full_years[-1]}."),
    ]
    faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>"

    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        faq_schema(qa),
    ])

    levo = f'''{intro}
  <p class="muted-note">Rečica ob Savinji · Mozirje · Nazarje · Ljubno ob Savinji · Gornji Grad · Luče · Solčava</p>
{climate}
{regija}'''
    zdaj = f'  <h2 id="meritev">Zadnja meritev v dolini</h2>\n{wx_now}'
    body = f'''{kraj_vrh(crumbs, "Vreme Zgornja Savinjska dolina", "postaja")}
{kraj_kartice(fch_m, fc7_m, (zdaj + chr(10) + cta, "ok-2"))}
{towns_html}
{kraj_telo(levo, faq_html)}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.).
  Za kraje brez lastne postaje so vrednosti ocene, izpeljane iz meritev IREICA1.
  Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/vreme-recica-ob-savinji/">← Vreme Rečica ob Savinji</a>'''

    html = page_shell(title, desc, url, schema, body, okvir="kraji")
    write_page(rel, html, force=True)
    # V CORE (tools/seo_audit.py) — core_sitemap_entries() jo doda v sitemap.xml.
    # Tu je NAMENOMA ne dodajamo v sitemap_urls (sitemap-weather.xml): če je URL
    # v obeh, core_sitemap_entries() jo izpusti ("covered"), stran pa potem obtiči
    # v sitemap-weather.xml med 2000+ dnevnimi arhivskimi stranmi namesto v
    # sitemap.xml, kjer iskalniki pričakujejo evergreen strani po krajih.


# Kamp Menina (Varpolje 105, Rečica ob Savinji) — NOT a NEARBY_TOWNS entry:
# it's a specific point of interest, not a separate settlement without a
# station, and it sits only ~1.8 km from IREICA1 on the same valley floor
# along the Savinja — a lapse-rate elevation correction would be spurious
# noise at that distance, so this page states measurements directly instead
# of estimating them like the nearby-town pages do. Coordinates from the
# camp's own published GPS point (N 46.3119, E 14.9085), not guessed.
CAMP_MENINA_LAT, CAMP_MENINA_LON = 46.3119, 14.9085


def gen_camp_menina_page(hist, sitemap_urls):
    """Hand-curated POI landing page: /vreme-kamp-menina/.

    Targets 'vreme kamp menina' search intent (campers checking conditions
    before/during a stay) — not affiliated with the campsite, purely a
    weather reference page using the station's own measurements."""
    url = "/vreme-kamp-menina/"
    rel = "vreme-kamp-menina/index.html"
    lastmod = max(hist.keys())

    f = climate_facts(hist)
    mean_t, mean_hum, frost_days = f["mean_t"], f["mean_hum"], f["frost_days"]
    tmax_d, tmax_v = f["tmax_d"], f["tmax_v"]
    tmin_d, tmin_v = f["tmin_d"], f["tmin_v"]
    prec_d, prec_v = f["prec_d"], f["prec_v"]
    trend, full_years = f["trend"], f["full_years"]
    n_days, annual_precip = f["n_days"], f["annual_precip"]

    km = _haversine_km(LAT, LON, CAMP_MENINA_LAT, CAMP_MENINA_LON)
    dirn = _bearing_compass(LAT, LON, CAMP_MENINA_LAT, CAMP_MENINA_LON)
    dirn_st = _opposite_compass(dirn)

    def dl(d):
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        return f'<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}. {MES_GEN[m]} {y}</a>'

    trend_txt = (f"+{num(trend, 2)} °C na leto" if trend and trend > 0
                 else f"{num(trend, 2)} °C na leto")

    import okvir as ok
    import town_blocks as TB
    title = "Vreme Kamp Menina danes, po urah in 7 dni"
    desc = (f"Vreme za Kamp Menina: napoved po urah in za 7 dni ter meritve postaje IREICA1, "
            f"{num(km,1)} km {dirn_st}. Nočne temperature, padavine in Savinja.")

    crumbs = [("Meteorec", "/"), ("Vreme Zgornja Savinjska dolina", "/vreme-zgornja-savinjska-dolina/"),
              ("Vreme Kamp Menina", None)]

    intro = f'''  <p class="archive-intro">
  <strong>Kamp Menina</strong> leži ob reki Savinji na Rečici ob Savinji, na istem dolinskem
  dnu Zgornje Savinjske doline kot meteorološka postaja <strong>IREICA1</strong> — le
  {num(km,1)} km {dirn_st}. Ker gre za isto nadmorsko višino iste doline, tukajšnje meritve
  ne potrebujejo višinske korekcije, kot jo uporabljamo za oddaljenejše kraje: spodaj so
  <strong>dejanske meritve</strong>, ne ocena. Postaja meri neprekinjeno od {fmtd(f["first_date"])} —
  skupaj {n_days} dni podatkov o temperaturi, padavinah, vlagi in vetru.</p>'''

    camping = f'''  <h2>Kaj pomeni za kampiranje</h2>
  <p>Dno doline ima izrazito <strong>kotlinsko mikroklimo</strong>: hladen zrak se ob jasnih nočeh
  nabira na dnu doline, zato so lahko jutra v šotoru ali prikolici opazno hladnejša, kot bi
  pričakoval glede na dnevno temperaturo. Postaja je doslej zabeležila <strong>{frost_days} dni
  z zmrzaljo</strong> (najnižja dnevna temperatura ≤ 0 °C) — večina teh je zunaj sezone kampiranja,
  a zgodnja pomlad in pozna jesen lahko presenetita. Povprečna letna temperatura na postaji znaša
  <strong>{num(mean_t)} °C</strong>, absolutni razpon pa od {num(tmin_v)} °C ({dl(tmin_d)}) do
  {num(tmax_v)} °C ({dl(tmax_d)}).</p>
  <p>Območje je razmeroma namočeno (povprečno okrog <strong>{num(annual_precip, 0)} mm padavin na
  leto</strong>), poletni nalivi in nevihte pa znajo priti hitro — dnevni rekord padavin postaje
  znaša <strong>{num(prec_v)} mm</strong> ({dl(prec_d)}). Za kopanje, kajak ali SUP v Savinji ob
  kampu je poleg vremena smiseln tudi pogled na vodostaj reke.</p>'''

    cta = ok.povezave(("/", "thermometer", "Trenutno vreme v živo"), ("/vodostaj-savinje/", "waves", "Vodostaj Savinje: kopanje, kajak, SUP"),
                      ("/vreme/", "calendar", "Vremenski arhiv po dnevih od 2019"))

    from inject_current_weather import build_block_history as _bbh, TAIL_TOWN, CLS_RECICA
    wx_now = _bbh(TAIL_TOWN, CLS_RECICA, (
        "Kampu Menina", f"{num(km,1)} km {dirn_st} od kampa, na istem dolinskem dnu"))
    _menina = {"town": "Kamp Menina", "loc": "Kampu Menina", "gen": "Kampa Menina", "elev": ELEV}
    kratko, month_charts, month_qa = town_climate_blocks(hist, _menina, 0, f, station=True)

    qa = [
        ("Ima Kamp Menina svojo vremensko postajo?",
         f"Kamp Menina nima lastne uradne postaje ARSO, a leži le {num(km,1)} km {dirn} od "
         f"meteorološke postaje IREICA1 na Rečici ob Savinji, na istem dolinskem dnu ob Savinji "
         f"— to je najbližji vir dejanskih meritev za to lokacijo."),
        ("Je treba meritve postaje višinsko prilagoditi za Kamp Menina?",
         "Ne. Za razliko od bolj oddaljenih krajev v dolini (npr. Gornji Grad, Solčava) Kamp "
         "Menina leži praktično na isti nadmorski višini kot postaja, zato spodnji podatki "
         "veljajo neposredno, brez korekcije."),
        ("Kako mrzlo je lahko ponoči v Kampu Menina?",
         f"Dno Zgornje Savinjske doline se ob jasnih nočeh rado ohladi zaradi nabiranja hladnega "
         f"zraka. Postaja IREICA1 je od {fmtd(f['first_date'])} zabeležila {frost_days} dni z "
         f"zmrzaljo — največ pozno jeseni, pozimi in zgodaj spomladi, izven glavne sezone "
         f"kampiranja, a april in oktober znata še presenetiti."),
        ("Kje preverim vodostaj Savinje pri kampu?",
         "Na strani /vodostaj-savinje/ Meteorec objavlja vodostaj reke Savinje, uporaben za "
         "presojo primernosti za kopanje, kajak ali SUP v bližini kampa."),
    ]
    qa += month_qa
    faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>"

    place_about = (f'<script type="application/ld+json">\n'
                   f'{{"@context":"https://schema.org","@type":"Campground",'
                   f'"name":"Kamp Menina","address":{{"@type":"PostalAddress",'
                   f'"addressLocality":"Rečica ob Savinji","addressRegion":"Zgornja Savinjska dolina",'
                   f'"addressCountry":"SI"}},'
                   f'"geo":{{"@type":"GeoCoordinates","latitude":{CAMP_MENINA_LAT},'
                   f'"longitude":{CAMP_MENINA_LON}}}}}\n</script>')
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        faq_schema(qa),
        place_about,
    ])

    fch_m, fc7_m = _forecast_markers("Kamp Menina")
    levo = f'''{kratko}
  <div class="partial-note">Ta stran ni uradna stran kampa, temveč vremenski pregled Meteorec za
  okolico Kampa Menina, izpeljan iz meritev postaje IREICA1 ({num(km,1)} km {dirn_st}). Za rezervacije
  in informacije o kampu se obrni neposredno na Kamp Menina.</div>
{intro}
  <p class="muted-note">Postaja IREICA1 · {num(km,1)} km {dirn_st} · isto dolinsko dno · Rečica ob Savinji</p>
{cta}
{camping}
  <h2>Podnebje se segreva</h2>
  <p>Iz arhiva postaje je razviden trend naraščanja povprečne letne temperature za približno
  <strong>{trend_txt}</strong> (obdobje {full_years[0]}–{full_years[-1]}), kar velja tudi za okolico
  Kampa Menina.</p>
  <p>Vreme za druge kraje v dolini: <a href="/vreme-zgornja-savinjska-dolina/">pregled vseh krajev</a>.</p>'''
    zdaj = f'  <h2 id="meritev">Zadnja meritev najbližje postaje</h2>\n{wx_now}'
    body = f'''{kraj_vrh(crumbs, "Vreme Kamp Menina", "postaja", f"{num(km,0)} km stran")}
{kraj_kartice(fch_m, fc7_m, (TB.fallback_sum("v Kampu Menina"), "ok-2"), (zdaj, "ok-sir"))}
{kraj_telo(levo, month_charts + faq_html)}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.), Zgornja
  Savinjska dolina. Vrednosti so dnevni povzetki, izračunani iz {n_days} dni meritev.</p>
  <a class="back-link" href="/vreme-recica-ob-savinji/">← Vreme Rečica ob Savinji</a>'''

    html = page_shell(title, desc, url, schema, body, okvir="kraji")
    write_page(rel, html, force=True)
    # V CORE (tools/seo_audit.py) — core_sitemap_entries() jo doda v sitemap.xml.
    # Tu je NAMENOMA ne dodajamo v sitemap_urls (sitemap-weather.xml): če je URL
    # v obeh, core_sitemap_entries() jo izpusti ("covered"), stran pa potem obtiči
    # v sitemap-weather.xml med 2000+ dnevnimi arhivskimi stranmi namesto v
    # sitemap.xml, kjer iskalniki pričakujejo evergreen strani po krajih.


# Camps/glamping sites that are too close to an existing NEARBY_TOWNS entry
# to justify their own separate lapse-rate estimate (a few km within the same
# stretch of valley is noise, not signal) — anchor_slug points at the
# NEARBY_TOWNS town whose already-computed estimate this page reuses instead
# of re-deriving. Coordinates from each site's own published GPS point.
VALLEY_CAMPS = [
    {"slug": "vreme-forest-camping-mozirje", "name": "Forest Camping Mozirje",
     "addr": "Loke pri Mozirju 14 C, Mozirje", "lat": 46.330360, "lon": 14.992459,
     "anchor_slug": "vreme-mozirje", "activity": "kopanje in ribolov v Savinji"},
    {"slug": "vreme-glamping-savinja", "name": "Glamping Savinja",
     "addr": "Juvanje 27a, Ljubno ob Savinji", "lat": 46.339006, "lon": 14.848857,
     "anchor_slug": "vreme-ljubno-ob-savinji", "activity": "rafting in kopanje v Savinji"},
    {"slug": "vreme-herbal-glamping-ljubno", "name": "Herbal Glamping Resort Ljubno",
     "addr": "Ter 42, Ljubno ob Savinji", "lat": 46.3713, "lon": 14.8424,
     "anchor_slug": "vreme-ljubno-ob-savinji", "activity": "sprehodi in oddih v naravi"},
]


def _camp_variant(slug, name, n):
    """Deterministic per-page pick, same convention as generate_story_card.py's
    `variant_index()` — keyed by slug (not date, these pages are evergreen) so
    two camps sharing an anchor town don't end up with near-identical wording
    around otherwise-identical anchor-derived numbers (geo_audit.py near-dup
    check, found 86% similarity between vreme-glamping-savinja and
    vreme-herbal-glamping-ljubno — both anchor to Ljubno ob Savinji)."""
    h = hashlib.sha256(f"{slug}|{name}".encode()).hexdigest()
    return int(h[:8], 16) % n


def gen_valley_camp_pages(hist, sitemap_urls):
    """Short companion landing pages for VALLEY_CAMPS — each reuses its
    anchor town's lapse-rate estimate (recomputed identically here) rather
    than deriving a second, spuriously more precise number for a site a few
    km away on the same valley floor."""
    import kraji_okvir as KO
    import okvir as ok
    f = climate_facts(hist)
    lastmod = max(hist.keys())
    anchors = {t["slug"]: t for t in NEARBY_TOWNS}

    for c in VALLEY_CAMPS:
        t = anchors[c["anchor_slug"]]
        km_station = _haversine_km(LAT, LON, c["lat"], c["lon"])
        dir_station = _bearing_compass(LAT, LON, c["lat"], c["lon"])
        dir_station_st = _opposite_compass(dir_station)
        km_anchor = _haversine_km(t["lat"], t["lon"], c["lat"], c["lon"])
        elev_diff = t["elev"] - ELEV
        lapse_corr = -LAPSE_RATE_C_PER_100M * elev_diff / 100
        est_mean_t = f["mean_t"] + lapse_corr if f["mean_t"] is not None else None

        url = f"/{c['slug']}/"
        rel = f"{c['slug']}/index.html"
        name = c["name"]

        title = f"Vreme {name} — najbližja meritev (postaja IREICA1)"
        desc = (f"Vreme za {name} ({c['addr']}): {num(km_station,0)} km od postaje IREICA1, "
                f"{num(km_anchor,1)} km od {t['town']}, na podobni nadmorski višini. "
                f"Ocena temperature, padavine in vodostaj Savinje.")

        crumbs = [("Meteorec", "/"), ("Vreme Zgornja Savinjska dolina", "/vreme-zgornja-savinjska-dolina/"),
                  (f"Vreme {name}", None)]

        intro_variants = [
            f'''  <p class="archive-intro">
  <strong>{name}</strong> ({c["addr"]}) leži v Zgornji Savinjski dolini, {num(km_anchor,1)} km od
  {t["gen"]} — dovolj blizu, da velja ista ocena podnebja kot za <a href="/{t['slug']}/">{t['town']}</a>,
  brez dodatne (in nezanesljive) korekcije za tako majhno razdaljo. Ta ocena izhaja iz meritev postaje
  <strong>IREICA1</strong> na Rečici ob Savinji, {num(km_station,0)} km {dir_station_st}, prilagojenih
  nadmorski višini {t["gen"]} ({t["elev"]} m).</p>''',
            f'''  <p class="archive-intro">
  Na naslovu {c["addr"]} leži <strong>{name}</strong>, {num(km_anchor,1)} km od {t["gen"]} v Zgornji
  Savinjski dolini. Razdalja je premajhna za lastno korekcijo, zato tu velja ocena podnebja za
  <a href="/{t['slug']}/">{t['town']}</a> — izpeljana iz meritev postaje <strong>IREICA1</strong> na
  Rečici ob Savinji ({num(km_station,0)} km {dir_station_st}) in prilagojena nadmorski višini {t["gen"]}
  ({t["elev"]} m).</p>''',
        ]
        intro = intro_variants[_camp_variant(c["slug"], "intro", len(intro_variants))]

        est_row = (f'    <tr><th>Ocenjena povprečna letna temperatura</th>'
                   f'<td>{num(est_mean_t)} °C <span class="muted-note" style="display:inline">'
                   f'(enako kot ocena za {t["town"]})</span></td></tr>'
                   if est_mean_t is not None else "")

        facts = f'''  <h2>Ocenjeno podnebje pri {name}</h2>
  <table class="stats">
{est_row}
    <tr><th>Razdalja od postaje IREICA1</th><td>{num(km_station,1)} km {dir_station}</td></tr>
    <tr><th>Razdalja od {t["gen"]}</th><td>{num(km_anchor,1)} km</td></tr>
  </table>
  <p class="muted-note">Zmrzal, padavine in drugi arhivski podatki za to podnebje so na strani
  <a href="/{t['slug']}/">vreme {t["town"]}</a> — enaki kot tukaj, ker gre za isto oceno.</p>'''

        cta = ok.povezave(("/", "thermometer", "Trenutno vreme v živo"), ("/vodostaj-savinje/", "waves", f"Vodostaj Savinje: {c['activity']}"),
                          (f"/{t['slug']}/", "map-pin", f"Vreme {t['town']}, polna ocena ({num(km_anchor,1)} km stran)"))

        qa1_variants = [
            (f"Ima {name} svojo vremensko postajo?",
             f"Ne. Najbližje neprekinjene meritve so s postaje IREICA1 na Rečici ob Savinji, "
             f"{num(km_station,0)} km {dir_station_st}. {name} leži {num(km_anchor,1)} km od {t['gen']}, "
             f"zato zanj velja ista ocena podnebja kot za {t['town']}."),
            (f"Od kod prihajajo vremenski podatki za {name}?",
             f"{name} nima lastne postaje. Uporabljena je ocena za {t['town']} "
             f"({num(km_anchor,1)} km stran), izpeljana iz meritev postaje IREICA1 na Rečici ob Savinji "
             f"({num(km_station,0)} km {dir_station_st})."),
        ]
        qa = [
            qa1_variants[_camp_variant(c["slug"], "qa1", len(qa1_variants))],
            ("Kje preverim vodostaj Savinje pri kampu?",
             f"Na strani /vodostaj-savinje/ Meteorec objavlja vodostaj reke Savinje — uporabno za "
             f"{c['activity']}."),
        ]
        faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
            f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
        ) + "\n  </div>"

        place_about = (f'<script type="application/ld+json">\n'
                       f'{{"@context":"https://schema.org","@type":"LodgingBusiness",'
                       f'"name":{json.dumps(name)},"address":{{"@type":"PostalAddress",'
                       f'"streetAddress":{json.dumps(c["addr"])},"addressCountry":"SI"}},'
                       f'"geo":{{"@type":"GeoCoordinates","latitude":{c["lat"]},"longitude":{c["lon"]}}}}}\n</script>')
        schema = "\n".join([
            webpage_schema(url, title, desc),
            crumbs_schema(crumbs),
            faq_schema(qa),
            place_about,
        ])

        disclaimer_variants = [
            f'''Ta stran ni uradna stran namestitve, temveč vremenski pregled Meteorec,
  izpeljan iz meritev postaje IREICA1. Za rezervacije se obrni neposredno na {name}.''',
            f'''Stran ni uradna stran ponudnika {name} — gre za neodvisen vremenski pregled Meteorec
  na podlagi meritev postaje IREICA1. Rezervacije uredi neposredno pri ponudniku.''',
        ]
        disclaimer = disclaimer_variants[_camp_variant(c["slug"], "disclaimer", len(disclaimer_variants))]

        from inject_current_weather import build_block_history as _bbh, TAIL_TOWN, CLS_RECICA
        wx_now = _bbh(TAIL_TOWN, CLS_RECICA, (
            f"okolici {name}", f"{num(km_station,0)} km {dir_station_st} od {name}"))

        fch_m, fc7_m = _forecast_markers(name)
        levo = f'''{intro}
  <p class="muted-note">Postaja IREICA1 · {num(km_station,1)} km {dir_station_st} · {c["addr"]}</p>
  <div class="partial-note">{disclaimer}</div>'''
        zdaj = f'  <h2 id="meritev">Zadnja meritev najbližje postaje</h2>\n{wx_now}'
        body = f'''{kraj_vrh(crumbs, f"Vreme {name}", "postaja" if km_station <= KO.NAJDLJE_KM else "model", f"{num(km_station,0)} km stran")}
{kraj_kartice(fch_m, fc7_m, (zdaj + chr(10) + cta, "ok-2"))}
{kraj_telo(levo, facts + chr(10) + faq_html)}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.), Zgornja
  Savinjska dolina.</p>
  <a class="back-link" href="/{t['slug']}/">← Vreme {t['town']}</a>'''

        html = page_shell(title, desc, url, schema, body, okvir="kraji")
        write_page(rel, html, force=True)
        # V CORE (tools/seo_audit.py) — core_sitemap_entries() jo doda v sitemap.xml.
        # Tu je NAMENOMA ne dodajamo v sitemap_urls (sitemap-weather.xml): če je URL
        # v obeh, core_sitemap_entries() jo izpusti ("covered"), stran pa potem obtiči
        # v sitemap-weather.xml med 2000+ dnevnimi arhivskimi stranmi namesto v
        # sitemap.xml, kjer iskalniki pričakujejo evergreen strani po krajih.


# Entrance/parking to Logarska dolina — coordinates from the valley's own
# published GPS point (N 46.419924, E 14.645536), not guessed.
LOGARSKA_LAT, LOGARSKA_LON = 46.419924, 14.645536
ARSO_MOUNTAIN_FORECAST = "https://meteo.arso.gov.si/met/sl/weather/bulletin/mountain/"


def gen_logarska_dolina_page(hist, sitemap_urls):
    """Honest 'nearest real source' hub for /vreme-logarska-dolina/ — deliberately
    does NOT extrapolate a station estimate this far: Logarska dolina is ~24 km
    from IREICA1 and several hundred metres higher (valley floor ~740 m, Rinka
    1120 m, source of the Savinja 1280-1380 m in the Okrešelj cirque), well
    beyond the elevation range (60-280 m) the lapse-rate correction on the
    NEARBY_TOWNS pages was built to cover. Instead this page states plainly
    what we do and don't have, and routes to ARSO's own mountain forecast for
    the numbers that actually matter for a trip up there."""
    url = "/vreme-logarska-dolina/"
    rel = "vreme-logarska-dolina/index.html"
    lastmod = max(hist.keys())

    f = climate_facts(hist)
    solcava = next(t for t in NEARBY_TOWNS if t["slug"] == "vreme-solcava")
    km_station = _haversine_km(LAT, LON, LOGARSKA_LAT, LOGARSKA_LON)
    dir_station = _bearing_compass(LAT, LON, LOGARSKA_LAT, LOGARSKA_LON)
    dir_station_st = _opposite_compass(dir_station)
    km_solcava = _haversine_km(solcava["lat"], solcava["lon"], LOGARSKA_LAT, LOGARSKA_LON)

    import okvir as ok
    import town_blocks as TB
    title = "Vreme Logarska dolina danes, po urah in 7 dni"
    desc = ("Napoved za Logarsko dolino po urah in za 7 dni ter vreme na Okrešlju po dnevih: temperatura, padavine in sneg. "
            "Modelska napoved, ne meritev.")

    crumbs = [("Meteorec", "/"), ("Vreme Zgornja Savinjska dolina", "/vreme-zgornja-savinjska-dolina/"),
              ("Vreme Logarska dolina", None)]

    disclaimer = (f'  <div class="partial-note">Napoved na tej strani je modelska, za dno doline. '
                  f'<strong>Meritev iz Logarske doline nimamo</strong> in jih ne ocenjujemo iz Rečice: dolina je '
                  f'{num(km_station,0)} km {dir_station} od postaje IREICA1 in bistveno više (dno doline '
                  f'~740 m, slap Rinka 1120 m, izvir Savinje 1280–1380 m) — razlika je prevelika za '
                  f'pošteno višinsko korekcijo, ki jo uporabljamo za bližnje kraje (do ~280 m razlike). '
                  f'Za dejanske gorske razmere glej <a href="{ARSO_MOUNTAIN_FORECAST}" rel="nofollow">'
                  f'uradno gorsko napoved ARSO</a>.</div>')

    intro = f'''  <p class="archive-intro">
  <strong>Logarska dolina</strong> je 7 km dolga ledeniška dolina v Kamniško-Savinjskih Alpah, zavarovana
  kot krajinski park, na zgornjem koncu Zgornje Savinjske doline. Postaja <strong>IREICA1</strong> na Rečici
  ob Savinji je od nje {num(km_station,0)} km {dir_station_st} — predaleč in prenizko za zanesljivo oceno
  razmer v visokogorju, kjer se veter, sneg in nevihte pogosto močno razlikujejo od dolinskega dna.</p>'''

    nearest = f'''  <h2>Kar dejansko vemo</h2>
  <p><strong>Solčava</strong>, vhod v Logarsko dolino, je najbližji kraj z našo stranjo — le
  {num(km_solcava,1)} km od doline, a še vedno {num(_haversine_km(LAT, LON, solcava["lat"], solcava["lon"]),0)} km
  od same postaje IREICA1 in klimatsko najbolj različen kraj v naši oceni. Glej
  <a href="/vreme-solcava/">Vreme Solčava</a> za polno oceno in njene omejitve.</p>
  <p>Slap <strong>Rinka</strong> na koncu doline je hkrati eden od izvirov reke <strong>Savinje</strong>
  (spodnja stopnja slapu je na 1120 m, sam izvir pod krnico Okrešelj na 1280–1380 m) — ista reka, ki jo
  Meteorec spremlja dolvodno pri postaji. Vodostaj naprej po toku: <a href="/vodostaj-savinje/">Vodostaj Savinje</a>.</p>
  <p>Dolgoletni padavinski vzorci širšega območja Zgornje Savinjske doline (postaja IREICA1, povprečno
  {num(f["annual_precip"], 0)} mm padavin na leto) kažejo, da je poletje čas najpogostejših neviht v celi
  dolini, vključno z visokogorjem — a natančne količine v samem visokogorju presegajo, kar lahko pošteno
  ocenimo iz dolinske postaje.</p>'''

    cta = ok.povezave((ARSO_MOUNTAIN_FORECAST, "mountain", "Uradna gorska napoved ARSO"), ("/vreme-solcava/", "map-pin", f"Vreme Solčava, najbližji kraj ({num(km_solcava,1)} km od doline)"),
                      ("/vodostaj-savinje/", "waves", "Vodostaj Savinje dolvodno"))

    qa = [
        ("Ima Meteorec meritve za Logarsko dolino?",
         f"Ne neposredno. Logarska dolina je {num(km_station,0)} km {dir_station} od postaje IREICA1 in "
         f"bistveno više (dno doline ~740 m proti {ELEV} m pri postaji) — prevelika razlika za zanesljivo "
         f"oceno. Napoved na tej strani je modelska (Open-Meteo) za dno doline."),
        ("Kje dobim zanesljivo napoved za pohod v Logarski dolini ali na Rinko?",
         f'Za gorske razmere (veter, sneg, nevihte, meja sneženja) je pravi vir '
         f'<a href="{ARSO_MOUNTAIN_FORECAST}" rel="nofollow">uradna gorska napoved ARSO</a>, ne dolinska ocena.'),
        ("Kakšno je vreme na Okrešlju?",
         "Na Okrešlju (krnica nad Logarsko dolino, 1280–1380 m) nimamo vremenske postaje, zato je na tej strani "
         "modelska napoved po dnevih za višino Frischaufovega doma. Splošno pravilo: temperatura pade za približno 0,6 °C na vsakih 100 m višine, torej "
         "je tam okvirno 5–6 °C hladneje kot na Rečici (366 m), veter in sneg pa sta lahko povsem drugačna. "
         "Za pohod glej uradno gorsko napoved ARSO."),
        ("Kje izvira reka Savinja?",
         "V zatrepu Logarske doline, pod krnico Okrešelj, na približno 1280–1380 m nadmorske višine. "
         "Slap Rinka, ena od znamenitosti doline, leži nekoliko niže, na 1120 m."),
    ]
    faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>"

    place_about = (f'<script type="application/ld+json">\n'
                   f'{{"@context":"https://schema.org","@type":"Place",'
                   f'"name":"Logarska dolina","address":{{"@type":"PostalAddress",'
                   f'"addressLocality":"Solčava","addressRegion":"Zgornja Savinjska dolina",'
                   f'"addressCountry":"SI"}},'
                   f'"geo":{{"@type":"GeoCoordinates","latitude":{LOGARSKA_LAT},"longitude":{LOGARSKA_LON}}}}}\n</script>')
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        faq_schema(qa),
        place_about,
    ])

    fch_m, fc7_m = _forecast_markers("Logarska dolina")
    levo = f'''{disclaimer}
{intro}
  <p class="muted-note">Postaja IREICA1 · {num(km_station,1)} km {dir_station_st} · Kamniško-Savinjske Alpe</p>
{cta}
{nearest}'''
    body = f'''{kraj_vrh(crumbs, "Vreme Logarska dolina", "model", f"{num(km_station,0)} km stran")}
{kraj_kartice(fch_m, fc7_m, (TB.fallback_sum('v Logarski dolini'), "ok-2"), (TB.fallback_okr(), "ok-sir"))}
{kraj_telo(levo, faq_html)}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.). Za gorske
  razmere v Logarski dolini glej uradno gorsko napoved ARSO (povezava zgoraj).</p>
  <a class="back-link" href="/vreme-solcava/">← Vreme Solčava</a>'''

    html = page_shell(title, desc, url, schema, body, okvir="kraji")
    write_page(rel, html, force=True)
    # V CORE (tools/seo_audit.py) — core_sitemap_entries() jo doda v sitemap.xml.
    # Tu je NAMENOMA ne dodajamo v sitemap_urls (sitemap-weather.xml): če je URL
    # v obeh, core_sitemap_entries() jo izpusti ("covered"), stran pa potem obtiči
    # v sitemap-weather.xml med 2000+ dnevnimi arhivskimi stranmi namesto v
    # sitemap.xml, kjer iskalniki pričakujejo evergreen strani po krajih.


def gen_month_climatology(hist, sitemap_urls):
    """12 zimzelenih klimatoloških strani po koledarskem mesecu: /vreme/mesec/<ime>/.

    Zapolni vrzel v programatičnem SEO-ju: generator doslej pokriva posamezna
    leta/mesece/dneve, ne pa dolgoletnega povprečja za mesec (npr. "vreme julija").
    To so iskane, zimzelene poizvedbe (ime meseca + vreme), podprte z meritvami.
    """
    lastmod = max(hist.keys())
    by_month = defaultdict(list)          # m -> [(date, v)]
    for d, v in hist.items():
        by_month[int(d[5:7])].append((d, v))

    def dl(d):
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        return f'<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{fmtd(d)}</a>'

    index_cards = []
    written = 0
    for m in range(1, 13):
        entries = sorted(by_month.get(m, []))
        if len(entries) < 20:             # premalo podatkov za smiselno klimatologijo
            continue
        slug = MES_NOM[m]                  # samo ASCII: januar … december
        url = f"/vreme/mesec/{slug}/"
        rel = f"vreme/mesec/{slug}/index.html"

        years = sorted({int(d[:4]) for d, _ in entries})
        per_year = {}
        for y in years:
            ye = [(d, v) for d, v in entries if int(d[:4]) == y]
            per_year[y] = month_stats(ye)

        yr_tavg = [s["tavg"] for s in per_year.values() if s and s["tavg"] is not None]
        yr_prec = [s["prec_total"] for s in per_year.values() if s]
        yr_tmax = [s["tmax"] for s in per_year.values() if s and s["tmax"] is not None]
        yr_tmin = [s["tmin"] for s in per_year.values() if s and s["tmin"] is not None]
        norm_tavg = st.mean(yr_tavg) if yr_tavg else None
        norm_prec = st.mean(yr_prec) if yr_prec else None
        norm_tmax = st.mean(yr_tmax) if yr_tmax else None
        norm_tmin = st.mean(yr_tmin) if yr_tmin else None

        rec_hi_v, rec_hi_d = max(((v["tempHigh"], d) for d, v in entries
                                  if v.get("tempHigh") is not None), default=(None, None))
        rec_lo_v, rec_lo_d = min(((v["tempLow"], d) for d, v in entries
                                  if v.get("tempLow") is not None), default=(None, None))
        rec_rain_v, rec_rain_d = max(((v.get("precipTotal", 0) or 0, d) for d, v in entries),
                                     default=(0, None))

        def _ykey(kv, field, worst):
            return kv[1][field] if kv[1] and kv[1].get(field) is not None else worst
        warm_y = max(per_year.items(), key=lambda kv: _ykey(kv, "tavg", -999))
        cold_y = min(per_year.items(), key=lambda kv: _ykey(kv, "tavg", 999))
        wet_y = max(per_year.items(), key=lambda kv: _ykey(kv, "prec_total", -1))
        dry_y = min(per_year.items(), key=lambda kv: _ykey(kv, "prec_total", 1e9))

        nyears = len(years)
        avg_frost = sum(1 for _, v in entries if is_frost(v)) / nyears
        avg_hot = sum(1 for _, v in entries if is_hot(v)) / nyears

        title = f"Vreme {MES_GEN[m]} na Rečici ob Savinji — povprečje in rekordi"
        desc = (f"Kakšno je vreme {MES_GEN[m]} v Zgornji Savinjski dolini? Dolgoletno povprečje "
                f"temperature ({num(norm_tavg)} °C) in padavin ({num(norm_prec, 0)} mm) ter rekordi "
                f"za {MES_NOM[m]} iz meritev postaje IREICA1 ({years[0]}–{years[-1]}).")
        crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"),
                  (f"Vreme {MES_GEN[m]}", None)]

        prev_m = m - 1 or 12
        next_m = m + 1 if m < 12 else 1

        cards = f'''  <div class="stat-grid" style="margin-top:1rem">
    <div class="stat-card c-temp">
      <div class="sc-label">Povpr. temperatura</div>
      <div class="sc-val">{num(norm_tavg)} °C</div>
      <div class="sc-sub">dnevni razpon od {num(norm_tmin, 0)} do {num(norm_tmax, 0)} °C</div>
    </div>
    <div class="stat-card c-rain">
      <div class="sc-label">Povpr. padavine</div>
      <div class="sc-val">{num(norm_prec, 0)} mm</div>
      <div class="sc-sub">na mesec ({nyears} let)</div>
    </div>
    <div class="stat-card c-up">
      <div class="sc-label">Rekord toplote</div>
      <div class="sc-val">{num(rec_hi_v)} °C</div>
      <div class="sc-sub">{fmtd(rec_hi_d) if rec_hi_d else "—"}</div>
    </div>
    <div class="stat-card c-down">
      <div class="sc-label">Rekord mraza</div>
      <div class="sc-val">{num(rec_lo_v)} °C</div>
      <div class="sc-sub">{fmtd(rec_lo_d) if rec_lo_d else "—"}</div>
    </div>
  </div>'''

        rows = []
        for y in sorted(years, reverse=True):
            s = per_year[y]
            if not s:
                continue
            rows.append(
                f'      <tr><td><a href="/vreme/{y}/{m:02d}/">{y}</a></td>'
                f'<td>{num(s["tavg"])}</td><td class="hot">{num(s["tmax"])}</td>'
                f'<td class="cold">{num(s["tmin"])}</td><td>{num(s["prec_total"], 0)}</td>'
                f'<td>{s["prec_days"]}</td></tr>'
            )
        table = f'''  <h2>{MES_NOM[m].capitalize()} po letih</h2>
  <div class="table-scroll" tabindex="0">
  <table class="data-table">
    <thead><tr><th>Leto</th><th>Povpr. T (°C)</th><th>Najvišja (°C)</th>
    <th>Najnižja (°C)</th><th>Padavine (mm)</th><th>Dni s padavinami</th></tr></thead>
    <tbody>
{chr(10).join(rows)}
    </tbody>
  </table>
  </div>'''

        frost_line = (f" Povprečno je v tem mesecu <strong>{f"{avg_frost:.1f}".replace(".", ",")} dni z zmrzaljo</strong>."
                      if avg_frost >= 0.3 else "")
        hot_line = (f" Vročih dni (nad 30 °C) je povprečno <strong>{f"{avg_hot:.1f}".replace(".", ",")}</strong>."
                    if avg_hot >= 0.3 else "")

        intro = f'''  <p class="archive-intro"><strong>{MES_NOM[m].capitalize()}</strong> na
  <strong>Rečici ob Savinji</strong> (Zgornja Savinjska dolina, {ELEV} m n. m.) ima po meritvah
  postaje <strong>IREICA1</strong> za obdobje {years[0]}–{years[-1]} povprečno temperaturo
  <strong>{num(norm_tavg)} °C</strong> in približno <strong>{num(norm_prec, 0)} mm padavin</strong>.
  Spodnji podatki so <strong>dejanske meritve</strong> z dna doline, ne napoved iz modela.</p>'''

        prose = f'''  <h2>Temperatura {MES_GEN[m]}</h2>
  <p>Povprečna temperatura {MES_GEN[m]} znaša <strong>{num(norm_tavg)} °C</strong>, tipičen dnevni
  razpon pa sega od okoli {num(norm_tmin, 0)} °C zjutraj do {num(norm_tmax, 0)} °C popoldne. Najtoplejši
  {MES_NOM[m]} doslej je bil <strong>{warm_y[0]}</strong> (povpr. {num(warm_y[1]["tavg"])} °C),
  najhladnejši pa <strong>{cold_y[0]}</strong> ({num(cold_y[1]["tavg"])} °C). Absolutni rekord toplote
  za ta mesec je <strong>{num(rec_hi_v)} °C</strong> ({dl(rec_hi_d)}), rekord mraza pa
  <strong>{num(rec_lo_v)} °C</strong> ({dl(rec_lo_d)}).{frost_line}{hot_line}</p>

  <h2>Padavine {MES_GEN[m]}</h2>
  <p>V povprečju pade {MES_GEN[m]} okrog <strong>{num(norm_prec, 0)} mm</strong> padavin. Najbolj moker
  je bil <strong>{wet_y[0]}</strong> ({num(wet_y[1]["prec_total"], 0)} mm), najbolj suh pa
  <strong>{dry_y[0]}</strong> ({num(dry_y[1]["prec_total"], 0)} mm). Največ dežja v enem dnevu tega meseca
  je postaja izmerila <strong>{num(rec_rain_v, 0)} mm</strong> ({dl(rec_rain_d)}).</p>'''

        qa = [
            (f"Kakšno je povprečno vreme {MES_GEN[m]} na Rečici ob Savinji?",
             f"Po meritvah postaje IREICA1 ({years[0]}–{years[-1]}) je povprečna temperatura {MES_GEN[m]} "
             f"{num(norm_tavg)} °C, mesečne padavine pa okrog {num(norm_prec, 0)} mm. Tipičen dnevni "
             f"razpon je od {num(norm_tmin, 0)} do {num(norm_tmax, 0)} °C."),
            (f"Kakšna sta temperaturna rekorda za {MES_NOM[m]}?",
             f"Najvišja izmerjena temperatura {MES_GEN[m]} je {num(rec_hi_v)} °C ({fmtd(rec_hi_d)}), "
             f"najnižja pa {num(rec_lo_v)} °C ({fmtd(rec_lo_d)})."),
            (f"Koliko dežja pade {MES_GEN[m]}?",
             f"V povprečju okrog {num(norm_prec, 0)} mm na mesec. Najbolj moker je bil {wet_y[0]} "
             f"({num(wet_y[1]['prec_total'], 0)} mm), najbolj suh {dry_y[0]} ({num(dry_y[1]['prec_total'], 0)} mm)."),
        ]
        faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
            f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
        ) + "\n  </div>"

        nav = f'''  <nav class="crumbs" aria-label="Meseci" style="margin-top:1.5rem">
    <a href="/vreme/mesec/{MES_NOM[prev_m]}/">← Vreme {MES_GEN[prev_m]}</a> ·
    <a href="/vreme/mesec/">Vsi meseci</a> ·
    <a href="/vreme/mesec/{MES_NOM[next_m]}/">Vreme {MES_GEN[next_m]} →</a>
  </nav>'''
        links = ('  <p class="muted-note">Glej tudi: <a href="/klima/">→ Podnebne normale</a> · '
                 '<a href="/rekord/">→ Vsi rekordi</a> · '
                 '<a href="/vreme/">→ Vremenski arhiv po dnevih</a></p>')

        month_img = f"{SITE}/og/mesec-{slug}.jpg"
        schema = "\n".join([
            webpage_schema(url, title, desc, image=month_img),
            crumbs_schema(crumbs),
            faq_schema(qa),
        ])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vreme {MES_GEN[m]} na Rečici ob Savinji</h1>
{intro}
{cards}
{prose}
{table}
{faq_html}
{nav}
{links}'''
        html = page_shell(title, desc, url, schema, body, og_image=month_img)
        write_page(rel, html, force=True)
        sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.6", image=month_img))
        written += 1
        index_cards.append(
            f'    <a class="year-card" href="{url}">\n'
            f'      <div class="yc-year">{MES_NOM[m].capitalize()}</div>\n'
            f'      <div class="yc-stats">{num(norm_tavg)} °C · {num(norm_prec, 0)} mm</div>\n'
            f'    </a>'
        )

    # Kazalo /vreme/mesec/ — notranji vhod do vseh 12 mesecev.
    idx_url, idx_rel = "/vreme/mesec/", "vreme/mesec/index.html"
    idx_title = "Vreme po mesecih — Rečica ob Savinji in Zgornja Savinjska dolina"
    idx_desc = ("Dolgoletno povprečje temperature in padavin ter rekordi za vsak mesec v letu "
                "na Rečici ob Savinji, po meritvah postaje IREICA1.")
    idx_crumbs = [("Meteorec", "/"), ("Vremenski arhiv", "/vreme/"), ("Po mesecih", None)]
    idx_body = f'''{crumbs_html(idx_crumbs)}
{stn_badge()}
  <h1 class="page-title">Vreme po mesecih</h1>
  <p class="archive-intro">Kakšno je vreme v posameznem mesecu na <strong>Rečici ob Savinji</strong>?
  Za vsak mesec dolgoletno povprečje temperature in padavin ter rekordi, izračunani iz meritev
  postaje <strong>IREICA1</strong>.</p>
  <div class="card-grid">
{chr(10).join(index_cards)}
  </div>
  <p class="muted-note"><a href="/vreme/">→ Vremenski arhiv po dnevih</a> ·
  <a href="/klima/">→ Podnebne normale</a> · <a href="/rekord/">→ Rekordi</a></p>'''
    idx_schema = "\n".join([webpage_schema(idx_url, idx_title, idx_desc), crumbs_schema(idx_crumbs)])
    write_page(idx_rel, page_shell(idx_title, idx_desc, idx_url, idx_schema, idx_body), force=True)
    sitemap_urls.append(sitemap_entry(SITE + idx_url, lastmod, "monthly", "0.7"))
    return written


def gen_landing_page(hist, sitemap_urls):
    """Hand-curated exact-match landing page: /vreme-recica-ob-savinji/."""
    url = "/vreme-recica-ob-savinji/"
    rel = "vreme-recica-ob-savinji/index.html"
    lastmod = max(hist.keys())

    # ── Climate facts (shared with nearby-town pages) ────────────────────────
    import okvir as ok
    f = climate_facts(hist)
    mean_t, mean_hum, frost_days = f["mean_t"], f["mean_hum"], f["frost_days"]
    tmax_d, tmax_v = f["tmax_d"], f["tmax_v"]
    tmin_d, tmin_v = f["tmin_d"], f["tmin_v"]
    prec_d, prec_v = f["prec_d"], f["prec_v"]
    wind_d, wind_v = f["wind_d"], f["wind_v"]
    trend, full_years = f["trend"], f["full_years"]
    wettest_m, first_date = f["wettest_m"], f["first_date"]
    n_days, annual_precip = f["n_days"], f["annual_precip"]

    def dl(d):
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        return f'<a href="/vreme/{y}/{m:02d}/{dd:02d}/">{dd}. {MES_GEN[m]} {y}</a>'

    trend_txt = (f"+{num(trend, 2)} °C na leto" if trend and trend > 0
                 else f"{num(trend, 2)} °C na leto")

    # 53 znakov: seo_title() ga pusti celega, a brez priponke » | Meteorec« (64 > 60).
    # Prejšnji 68-znakovni naslov se je tiho razbil po » — « nazaj na »Vreme Rečica ob
    # Savinji zdaj« in ključni rep se je izgubil — na glavni money strani.
    # 22. 10. 2026: »po urah« v naslov (GSC: »vreme rečica ob savinji po urah« 202 prikazov,
    # položaj 9,4, noben naslov te besede ne vsebuje); 48 znakov, s priponko 58.
    title = "Vreme Rečica ob Savinji: v živo, po urah, 7 dni"
    # Krajši opis (152 znakov): prejšnji (198 znakov, arhivsko/statistično usmerjen)
    # se je na mobilnem odrezal, glavna poizvedba »vreme rečica ob savinji« pa je imela
    # kljub poziciji ~9 CTR 0,2% — opis ni odgovarjal na takojšnjo namero (trenutno vreme).
    desc = ("Trenutno vreme na Rečici ob Savinji: temperatura, padavine in veter v živo "
            "(IREICA1). Napoved po urah, 7 dni naprej in radar za Zgornjo Savinjsko dolino.")

    crumbs = [("Meteorec", "/"), ("Vreme Rečica ob Savinji", None)]

    # ── Curated prose (uses computed figures) ────────────────────────────────
    intro = f'''  <p class="archive-intro">
  <strong>Rečica ob Savinji</strong> leži na dnu <strong>Zgornje Savinjske doline</strong> na
  približno {ELEV} m nadmorske višine. Meteorološka postaja <strong>IREICA1</strong> tu neprekinjeno
  meri vreme od {fmtd(first_date)} — skupaj že <strong>{n_days} dni</strong> podatkov o temperaturi,
  padavinah, vlagi in vetru. Za razliko od splošnih napovedi, ki za to območje ponujajo le model,
  so spodnji podatki <strong>dejanske meritve</strong> z lokacije — prav zato lahko vsak dan
  <a href="/tocnost-napovedi/">preverimo, kako točna je bila napoved</a> ARSO, Open-Meteo in
  drugih virov za našo dolino.</p>'''

    micro = f'''  <h2>Mikroklima Rečice ob Savinji</h2>
  <p>Dno alpske doline ima izrazito <strong>kotlinsko mikroklimo</strong>. Hladen zrak se ob jasnih
  nočeh nabira na dnu doline, zato so jutra pogosto hladnejša od okoliških pobočij. Postaja IREICA1
  je doslej zabeležila <strong>{frost_days} dni z zmrzaljo</strong> (najnižja dnevna temperatura ≤ 0 °C),
  povprečna letna temperatura pa znaša <strong>{num(mean_t)} °C</strong>. Absolutni temperaturni razpon
  sega od {num(tmin_v)} °C ({dl(tmin_d)}) do {num(tmax_v)} °C ({dl(tmax_d)}).</p>

  <h2>Megla in temperaturna inverzija</h2>
  <p>Visoka povprečna relativna vlažnost (<strong>{num(mean_hum, 0)} %</strong>) in zaprta lega doline
  pomenita pogosto <strong>radiacijsko meglo</strong> ter <strong>temperaturne inverzije</strong>,
  predvsem pozno jeseni in pozimi. V takih razmerah je na dnu doline mrzlo in megleno, nekaj sto metrov
  višje pa sončno in toplo — klasičen savinjski inverzijski vzorec
  (<a href="/slovar/temperaturna-inverzija/">kaj je temperaturna inverzija</a>).
  Radiacijska megla nastane, ko se ob jasni noči zrak ob tleh ohladi do rosišča (<a href="/slovar/megla/">kaj je megla in kako nastane</a>); ko se zrak ohlaja, se vodna para začne zgoščati (<a href="/slovar/kondenzacija/">kaj je kondenzacija</a>). Zračni tlak in vlaga vplivata tudi na počutje: <a href="/biovreme/">današnja ocena biovremena za Savinjsko dolino</a> je na posebni strani.</p>

  <h2>Padavine in veter</h2>
  <p>Območje je razmeroma namočeno: povprečno okrog <strong>{num(annual_precip, 0)} mm padavin na leto</strong>,
  z viškom v {MES_LOC[wettest_m]} zaradi poletnih neviht. Dnevni rekord padavin postaje znaša
  <strong>{num(prec_v)} mm</strong> ({dl(prec_d)}). Vetrovi so večinoma šibki in kanalizirani po osi doline,
  najmočnejši zabeleženi sunek pa je dosegel <strong>{num(wind_v)} km/h</strong> ({dl(wind_d)}).
  Avgusta 2023 je širše območje Zgornje Savinjske doline prizadela <a href="/blog/poplave-2023.html">katastrofalna
  poplava</a>.</p>

  <h2>Podnebje se segreva</h2>
  <p>Iz arhiva postaje je razviden jasen trend: povprečna letna temperatura na Rečici ob Savinji narašča za
  približno <strong>{trend_txt}</strong> (obdobje {full_years[0]}–{full_years[-1]}). Najtoplejše leto doslej je
  bilo 2024 s povprečjem nad 11 °C.</p>'''

    cta = ok.povezave(("/", "thermometer", "Trenutno vreme v živo"), ("/vreme/", "calendar", "Vremenski arhiv po dnevih od novembra 2019"),
                      ("/rekord/", "trophy", "Rekordi: temperatura, padavine, veter"))

    # »Na kratko«, graf zadnjih 14 izmerjenih dni proti običajnemu in grafa po mesecih (vse iz history.json).
    _rec = {"town": "Rečica ob Savinji", "loc": "Rečici ob Savinji", "gen": "Rečice ob Savinji", "elev": ELEV}
    kratko, month_charts, month_qa = town_climate_blocks(hist, _rec, 0, f, station=True)
    recent_sent, recent_svg = recent_days_block(hist)
    recent_html = ""
    if recent_svg:
        recent_html = (f'  <h2 id="zadnji-dnevi">Zadnjih 14 izmerjenih dni na Rečici</h2>\n'
                       f'  <p>{recent_sent}</p>\n  {recent_svg}\n'
                       f'  <p class="muted-note">Stolpec: najnižja do najvišja dnevna temperatura, pika: '
                       f'povprečje dneva, siva črtica: običajno povprečje za ta čas. Meritve postaje IREICA1; '
                       f'dnevni arhiv zaostaja za največ nekaj ur, zadnja znana meritev je zgoraj. '
                       f'Podrobneje po dnevih: <a href="/vreme/">vremenski arhiv</a>.</p>\n')

    # ── FAQ (visible + schema) ───────────────────────────────────────────────
    qa = [
        ("Kakšno je trenutno vreme na Rečici ob Savinji?",
         "Zadnja meritev temperature, vlage, vetra in padavin je na vrhu te strani in se "
         "osveži vsako uro; vrednosti v živo iz minute v minuto so na naslovni strani Meteorec "
         "(meteorec.si). Podatki so dejanske meritve postaje IREICA1 z lokacije na Rečici ob "
         "Savinji, ne napoved iz modela."),
        ("Ali ta stran pokriva vreme za celotno Zgornjo Savinjsko dolino?",
         "Da. Postaja IREICA1 na Rečici ob Savinji je edina z neprekinjenimi meritvami v Zgornji "
         "Savinjski dolini, zato služi kot referenčna postaja za vso dolino. Za sosednje kraje "
         "(Mozirje, Nazarje, Ljubno ob Savinji, Gornji Grad, Luče, Solčava) so na voljo ločene "
         "ocene, prilagojene njihovi nadmorski višini in legi."),
        # 27. 10. 2026: GSC »vreme recica ob savinji« (299 prikazov, poz. 9,1, 0 klikov) -- iskalci
        # brez šumnikov; vprašanje je vidno in odgovarja z isto besedo, kot jo iščejo.
        ("Kje najdem vreme Recica ob Savinji (brez šumnikov)?",
         "Na tej strani: vreme Recica ob Savinji (Rečica ob Savinji) v živo iz postaje IREICA1, "
         "napoved po urah in za 7 dni ter radar."),
        ("Kje stoji vremenska postaja na Rečici ob Savinji?",
         f"Postaja IREICA1 stoji na Rečici ob Savinji na dnu Zgornje Savinjske doline, na približno "
         f"{ELEV} m nadmorske višine. Meritve so na voljo od novembra 2019."),
        ("Zakaj je v Savinjski dolini tako pogosto megleno?",
         "Zaradi zaprte lege doline in visoke vlažnosti se hladen zrak ob jasnih nočeh nabira na dnu "
         "doline, kar povzroča radiacijsko meglo in temperaturne inverzije, zlasti jeseni in pozimi."),
        ("Se podnebje na Rečici ob Savinji segreva?",
         f"Da. Iz arhiva postaje IREICA1 je razviden trend naraščanja povprečne letne temperature za "
         f"približno {num(trend, 2)} °C na leto v obdobju {full_years[0]}–{full_years[-1]}."),
        ("Je na voljo napoved po urah za Rečico ob Savinji?",
         "Da, na tej strani je napoved za naslednjih 24 ur po tri ure (temperatura, padavine, veter), "
         "podrobnejša urna napoved za naslednje dni pa je na naslovni strani Meteorec (meteorec.si)."),
        ("Kako daleč vnaprej sega napoved za Rečico ob Savinji?",
         "Meteorec na naslovni strani prikazuje srednjeročno napoved do 16 dni vnaprej, poleg "
         "podrobnejše 7-dnevne napovedi in urne napovedi za bližnje dni."),
    ]
    qa += month_qa
    faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>"

    # ── Nearby towns (internal-linking hub) ──────────────────────────────────
    town_links = " · ".join(
        f'<a href="/{t["slug"]}/">Vreme {t["town"]}</a>' for t in NEARBY_TOWNS
    )
    nearby_html = (f'  <h2>Vreme v bližnjih krajih</h2>\n'
                   f'  <p>Sosednji kraji v Zgornji Savinjski dolini nimajo lastne postaje ARSO — '
                   f'meritve IREICA1 so zanje najbližji realni vir: {town_links}. Pregled vseh '
                   f'krajev na enem mestu: <a href="/vreme-zgornja-savinjska-dolina/">Vreme '
                   f'Zgornja Savinjska dolina</a>.</p>\n'
                   f'  <p>Načrtuješ kampiranje? → <a href="/vreme-kamp-menina/">Vreme Kamp Menina</a></p>')

    # ── Schema ───────────────────────────────────────────────────────────────
    latest = hist[lastmod]
    observations = [
        {"name": "Povprečna temperatura", "value": latest.get("tempAvg"), "unit": "°C"},
        {"name": "Najvišja temperatura", "value": latest.get("tempHigh"), "unit": "°C"},
        {"name": "Najnižja temperatura", "value": latest.get("tempLow"), "unit": "°C"},
        {"name": "Padavine", "value": latest.get("precipTotal"), "unit": "mm"},
        {"name": "Relativna vlažnost", "value": latest.get("humidityAvg"), "unit": "%"},
        {"name": "Najmočnejši sunek vetra",
         "value": latest.get("windgustHigh") if latest.get("windgustHigh") is not None else latest.get("windspeedHigh"),
         "unit": "km/h"},
    ]
    observations = [o for o in observations if o["value"] is not None]
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        faq_schema(qa),
        dataset_schema(url, observations),
    ])

    # Statična meritev takoj pod naslovom. Kdor išče »vreme rečica ob savinji«,
    # hoče najprej vedeti, koliko je stopinj — doslej ga je stran poslala na
    # naslovno. Blok med markerjema vsako uro osveži tools/inject_current_weather.py;
    # tu se zapiše zadnja znana dnevna meritev, da stran nikoli ni prazna.
    # Besedilo gradi ista funkcija kot za naslovno stran — ne podvajaj je, sicer
    # se zapisa razideta.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from inject_current_weather import build_block_history, TAIL_RECICA, CLS_RECICA
    wx_now = build_block_history(TAIL_RECICA, CLS_RECICA)

    # Napoved: markerja + rezervni zapis iz committanega napoved-modela.json (MTR,
    # 3 dni). Urni tools/inject_forecast.py ju napolni s 7-dnevno in urno napovedjo.
    # Rezerva obstaja zato, da stran med generiranjem in prvim urnim zagonom ni
    # prazna; MTR je edini napovedni vir, ki je v repozitoriju.
    import inject_forecast as IF
    import town_blocks as TB
    fc_rows = []
    try:
        _mos = json.load(open(os.path.join(ROOT, "napoved-modela.json"), encoding="utf-8"))
        for d in _mos.get("days", []):
            fc_rows.append(
                f"      <tr><td>{IF.daylabel(d['date'])}</td>"
                f"<td>{IF.num(d.get('tmax'))} / {IF.num(d.get('tmin'))}</td>"
                f"<td>{IF.num((d.get('pop') or 0) * 100, 0)} %</td></tr>")
    except Exception:
        pass
    if fc_rows:
        _ver = _mos.get("model_version")
        _lbl = f"MTR v{_ver.split('.')[0]}" if _ver else "MTR"
        fc_fallback = (f'  <h2 id="napoved">Napoved za Rečico ob Savinji</h2>\n'
                       f'  <div class="table-scroll" tabindex="0">\n  <table class="data-table">\n'
                       f'    <caption>Napoved modela {_lbl} (lastni model Meteorec s popravkom '
                       f'za dno doline). Daljša, 7-dnevna napoved se osveži vsako uro.</caption>\n'
                       f'    <thead><tr><th>Dan</th><th>Najvišja / najnižja (°C)</th>'
                       f'<th>Verjetnost padavin</th></tr></thead>\n    <tbody>\n'
                       + "\n".join(fc_rows) + '\n    </tbody>\n  </table>\n  </div>')
    else:
        fc_fallback = ('  <h2 id="napoved">Napoved za Rečico ob Savinji</h2>\n'
                       '  <p>Napoved se osveži vsako uro.</p>')
    fc7 = f"{IF.FC7_START}\n{fc_fallback}\n  {IF.FC7_END}"
    fch = (f'{IF.FCH_START}\n  <h2 id="po-urah">Vreme po urah za Rečico ob Savinji</h2>\n'
           f'  <p>Napoved po urah se osveži vsako uro; podrobnejši urni prikaz je na '
           f'<a href="/">naslovni strani</a>.</p>\n  {IF.FCH_END}')

    levo = f'''{kratko}
{intro}
  <p class="muted-note">Meritve v živo · postaja IREICA1 · Zgornja Savinjska dolina · {ELEV} m n. m.</p>
{relief_link("Rečica ob Savinji")}
{cta}
{micro}'''
    zdaj = f'  <h2 id="zdaj">Trenutno vreme na Rečici ob Savinji</h2>\n{wx_now}'
    body = f'''{kraj_vrh(crumbs, "Vreme Rečica ob Savinji", "postaja")}
{kraj_kartice(fch, fc7, (TB.fallback_24h(), "ok-2"), (TB.fallback_cmp(), "ok-2"), (recent_html, "ok-2"), (zdaj, "ok-sir"))}
{kraj_telo(levo, month_charts + faq_html)}
{nearby_html}
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji ({ELEV} m n. m.), Zgornja
  Savinjska dolina. Vrednosti so dnevni povzetki, izračunani iz {n_days} dni meritev.
  Zadnja posodobitev: {fmtd(lastmod)}.</p>
  <a class="back-link" href="/">← Trenutno vreme v živo</a>'''

    html = page_shell(title, desc, url, schema, body, okvir="kraji")
    write_page(rel, html, force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "weekly", "0.9"))


GLOSS_CAT_LABELS = {
    "vlaga": "Vlaga", "padavine": "Padavine", "oblaki": "Oblaki", "veter": "Veter",
    "tlak": "Zračni tlak", "temperatura": "Temperatura", "sevanje": "Sevanje",
    "zdravje": "Zdravje in počutje",
}
GLOSS_CATS = ["vlaga", "padavine", "oblaki", "veter", "tlak", "temperatura", "sevanje", "zdravje"]


def slovar_slug(term):
    """URL slug from a glossary term name — strips a trailing parenthetical
    synonym/translation (e.g. 'Fen (Föhn)' -> 'fen') and transliterates
    Slovenian diacritics."""
    base = re.sub(r"\s*\([^)]*\)\s*$", "", term).strip() or term
    base = base.replace("(", "").replace(")", "")
    base = base.translate(str.maketrans("čšžćđČŠŽĆĐ", "cszcdCSZCD"))
    base = base.lower()
    return re.sub(r"[^a-z0-9]+", "-", base).strip("-")


def load_glossary_terms():
    """Parse GLOSSARY_TERMS straight out of app.js so the slovarček pages
    can never drift from the live glossary tab — this is the one source of
    truth for term text."""
    src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    m = re.search(r"const GLOSSARY_TERMS=\[(.*?)\n\];", src, re.S)
    block = m.group(1)
    raw = re.findall(
        r"\{term:'((?:[^'\\]|\\.)*)',icon:'([^']*)',cat:'([^']*)',\s*"
        r"def:'((?:[^'\\]|\\.)*)',\s*"
        r"fun:'((?:[^'\\]|\\.)*)',",
        block,
    )
    def unescape(s):
        return s.replace("\\'", "'").replace('\\"', '"')

    terms = []
    for term, icon, cat, definition, fun in raw:
        terms.append({
            "term": unescape(term), "icon": icon, "cat": cat,
            "def": unescape(definition), "fun": unescape(fun),
            "slug": slovar_slug(unescape(term)),
        })
    return terms


def station_facts(hist):
    """Izmerjena dejstva postaje IREICA1 po slovarskih pojmih.

    Slovarske strani so bile doslej definicija + zanimivost, torej isto, kar o
    pojmu pove vsak drug vir — in generični pojmi so zato rangirali na 32.–73.
    mestu (kondenzacija 52, ciklon 40, nevihta 40, megla 35, burja 35). Edino,
    česar drugi nimajo, so meritve te postaje, zato jih pripnemo pojmu.

    Vrne {slug: besedilo}. Pojem dobi vnos SAMO, če postaja to res meri:
    megle, snega, toče in smeri vetra `history.json` ne vsebuje, zato zanje tu
    ni ničesar — raje brez odstavka kot z izpeljanim približkom, ki bi bral kot
    meritev. Dnevi z modelsko oceno (`src == "era5"`) se ne štejejo.
    """
    d = {k: v for k, v in hist.items() if v.get("src") != "era5"}
    if not d:
        return {}
    days = sorted(d)
    n = len(days)
    span = f"{fmtd(days[0])} – {fmtd(days[-1])}"
    head = f"Postaja IREICA1 na Rečici ob Savinji ({n} dni meritev, {span})"

    def vals(key):
        return [(k, v[key]) for k, v in d.items() if v.get(key) is not None]

    def top(key, biggest=True):
        xs = vals(key)
        if not xs:
            return None, None
        return (max(xs, key=lambda x: x[1]) if biggest else min(xs, key=lambda x: x[1]))

    def count(key, pred):
        return sum(1 for _, v in d.items() if v.get(key) is not None and pred(v[key]))

    def mean(key):
        xs = [v for _, v in vals(key)]
        return sum(xs) / len(xs) if xs else None

    def longest_run(pred):
        best = cur = 0
        prev = None
        for k in days:
            ok = pred(d[k])
            if ok and (prev is None or (datetime.date.fromisoformat(k)
                                        - datetime.date.fromisoformat(prev)).days == 1):
                cur += 1
            elif ok:
                cur = 1
            else:
                cur = 0
            prev = k
            best = max(best, cur)
        return best

    f = {}

    # ── Rosišče in vlaga ────────────────────────────────────────────────────
    dk, dv = top("dewptHigh")
    if dk:
        sultry = count("dewptHigh", lambda x: x >= 18)
        f["rosisce"] = (f"{head} je najvišje rosišče izmerila {num(dv)} °C ({fmtd(dk)}). "
                        f"Rosišče je bilo vsaj 18 °C — meja, pri kateri zrak občutimo kot "
                        f"soparen — na {sultry} dneh.")
    mh = mean("humidityAvg")
    if mh is not None:
        f["relativna-vlaznost"] = (
            f"{head} beleži povprečno relativno vlažnost {num(mh, 0)} %. "
            f"Dni s povprečno vlažnostjo nad 90 % je bilo "
            f"{count('humidityAvg', lambda x: x >= 90)} — dno doline je vlažno, "
            f"kar je za kotlinsko lego značilno.")

    # ── Padavine ────────────────────────────────────────────────────────────
    pk, pv = top("precipTotal")
    if pk:
        wet = count("precipTotal", lambda x: x > 0)
        heavy = count("precipTotal", lambda x: x >= 20)
        f["intenziteta-padavin"] = (
            f"{head} je največ dežja v enem dnevu izmerila {num(pv)} mm ({fmtd(pk)}). "
            f"Dni z vsaj 20 mm je bilo {heavy}.")
        f["ploha"] = (f"{head} je padavine zabeležila na {wet} dneh "
                      f"({100 * wet / n:.0f} % vseh dni); največ v enem dnevu "
                      f"{num(pv)} mm ({fmtd(pk)}).")

    # ── Veter ───────────────────────────────────────────────────────────────
    gk, gv = top("windgustHigh")
    if gk:
        f["sunek-vetra"] = (
            f"{head} je najmočnejši sunek vetra izmerila {num(gv)} km/h ({fmtd(gk)}). "
            f"Dolina veter kanalizira po svoji osi, zato so sunki tu redkeje "
            f"ekstremni kot na odprtem.")
        f["beaufortova-lestvica"] = (
            f"{head} je najmočnejši sunek dosegel {num(gv)} km/h ({fmtd(gk)}), kar je "
            f"na Beaufortovi lestvici stopnja {beaufort(gv)}.")

    # ── Zračni tlak ─────────────────────────────────────────────────────────
    lk, lv = top("pressureLow", biggest=False)
    hk, hv = top("pressureHigh")
    if lk and hk:
        f["atmosferski-zracni-tlak"] = (
            f"{head} je izmerila razpon zračnega tlaka od {num(lv, 0)} hPa ({fmtd(lk)}) "
            f"do {num(hv, 0)} hPa ({fmtd(hk)}) — razlika {num(hv - lv, 0)} hPa.")
        f["barometer"] = f["atmosferski-zracni-tlak"]

    # ── Temperatura ─────────────────────────────────────────────────────────
    hot = longest_run(lambda v: (v.get("tempHigh") or -99) >= 30)
    if hot:
        f["toplotni-val"] = (
            f"{head} je najdaljše zaporedje dni z najvišjo temperaturo vsaj 30 °C "
            f"trajalo {hot} dni. Vročih dni (≥ 30 °C) je bilo skupaj "
            f"{count('tempHigh', lambda x: x >= 30)}.")
    cold = longest_run(lambda v: (v.get("tempHigh") or 99) <= 0)
    if cold:
        f["hladni-val"] = (
            f"{head} je najdaljše zaporedje ledenih dni (najvišja temperatura pod 0 °C) "
            f"trajalo {cold} dni; skupaj jih je bilo "
            f"{count('tempHigh', lambda x: x <= 0)}.")
    amps = [(k, v["tempHigh"] - v["tempLow"]) for k, v in d.items()
            if v.get("tempHigh") is not None and v.get("tempLow") is not None]
    if amps:
        ak, av = max(amps, key=lambda x: x[1])
        f["dnevna-amplituda-temperature"] = (
            f"{head} je največjo dnevno amplitudo izmerila {num(av)} °C ({fmtd(ak)}); "
            f"povprečna dnevna amplituda je {num(sum(a for _, a in amps) / len(amps))} °C. "
            f"Na dnu doline je razlika med dnevom in nočjo večja kot na pobočjih.")

    # ── Sevanje: NAMENOMA brez vnosa ────────────────────────────────────────
    # `uviHigh` in `solarHigh` sta nezanesljiva in ju tu ne objavljamo:
    #   - UV-indeks doseže 15 tudi 18. 2. 2022 in 24. 9. 2024; na 46° širine je
    #     realni vrh ~8–9 in februarja tega ni mogoče doseči. 293 dni trdi ≥ 10.
    #   - sončno obsevanje doseže 1 478 W/m², kar je nad zgornjo mejo pri tleh
    #     (~1 100 W/m²) in celo nad solarno konstanto.
    # Dokler senzorja nista umerjena, bi bila objavljena maksimuma napaka,
    # predstavljena kot meritev. Pojmi uv-indeks, soncno-sevanje in insolacija
    # zato ostanejo brez tega bloka.

    return f


def beaufort(kmh):
    """Stopnja Beaufortove lestvice za hitrost v km/h."""
    for lim, deg in ((1, 0), (5, 1), (11, 2), (19, 3), (28, 4), (38, 5), (49, 6),
                     (61, 7), (74, 8), (88, 9), (102, 10), (117, 11)):
        if kmh < lim:
            return deg
    return 12


# Slovarski pojem -> stran z živimi podatki ali daljšo razlago (GSC: /slovar/zled/ poz. 30).
SLOVAR_SEE_ALSO = {
    "zled": [("/zima/zled/", "Žled: ali dež zmrzuje in ali ga bo v dolini (modelski pokazatelj)"),
             ("/zima/poledica/", "Poledica: ko zmrzuje vlaga na cesti")],
    # Razmejitev dvojnika (GSC 14. 11. 2026: »biovreme« se je delilo med /biovreme/ in /slovar/biovreme/):
    # slovar odgovarja na »kaj je«, /biovreme/ na »biovreme danes«.
    "biovreme": [("/biovreme/", "Biovreme danes in jutri po Sloveniji")],
}

# Naslov slovarske strani po meri, kjer bi splošna oblika tekmovala z drugo stranjo.
SLOVAR_TITLE = {
    "biovreme": ("Biovreme: kaj je in kako vpliva na počutje", None),
}


def related_terms_html(terms, current, n=5):
    """»Sorodni pojmi«: do n drugih pojmov iste kategorije (po vrstnem redu v slovarju, ciklično od
    trenutnega), za notranje povezovanje med 36 stranmi slovarja."""
    same = [t for t in terms if t["cat"] == current["cat"]]
    if len(same) < 2:
        return ""
    i = next(k for k, t in enumerate(same) if t["slug"] == current["slug"])
    pick = [same[(i + k) % len(same)] for k in range(1, len(same))][:n]
    return ("  <h2>Sorodni pojmi</h2>\n  <ul>\n" + "\n".join(
        f'    <li><a href="/slovar/{t["slug"]}/">{t["term"]}</a></li>' for t in pick) + "\n  </ul>\n")


def gen_slovar_pages(sitemap_urls):
    terms = load_glossary_terms()
    lastmod = TODAY.isoformat()
    hist = load_history()
    facts = station_facts(hist)
    # 27. 10. 2026: vsebina nekdanjih /pojmi/ strani (odgovor, razlaga, številka s postaje, FAQ).
    import generate_pojmi_pages as _pojmi
    extras = _pojmi.slovar_extras(hist)

    for t in terms:
        url = f"/slovar/{t['slug']}/"
        rel = f"slovar/{t['slug']}/index.html"
        short_name = re.sub(r"\s*\([^)]*\)\s*$", "", t["term"]).strip() or t["term"]
        # GSC (14. 11. 2026): poizvedbe so »kaj je X« in »X«; naslov obljubi prav to.
        title = f"Kaj je {short_name.lower()}? Razlaga pojma"
        desc = t["def"] if len(t["def"]) <= 155 else t["def"][:152].rsplit(" ", 1)[0] + "…"
        ex = extras.get(t["slug"])
        if ex:
            title, desc = ex["title"], ex["desc"]
        if t["slug"] in SLOVAR_TITLE:
            title = SLOVAR_TITLE[t["slug"]][0]
        crumbs = [("Meteorec", "/"), ("Slovar", "/slovar/"), (t["term"], None)]

        q0 = f"Kaj je {short_name.lower()}?"
        qa = [(q0, t["def"])]
        fact = None if ex else facts.get(t["slug"])
        if ex:
            qa += [(q, a) for q, a in ex["faq"] if q.lower() != q0.lower()]
        if fact:
            # Vprašanje se ujema z vidnim h2 v fact_html spodaj — FAQPage shema
            # sme obljubljati samo besedilo, ki je res prikazano (glej geo_audit.py).
            qa.append(("Kaj o tem pove postaja IREICA1", fact))
        fact_html = (f'''  <h2>Kaj o tem pove postaja IREICA1</h2>
  <p class="archive-intro">{fact}</p>
  <p class="muted-note">Vir: meritve postaje IREICA1 na Rečici ob Savinji (366 m n. m.).
  Celoten arhiv po dnevih je v <a href="/vreme/">vremenskem arhivu</a>.</p>
''' if fact else "")
        see = SLOVAR_SEE_ALSO.get(t["slug"])
        see_html = ("  <h2>Več o tem</h2>\n  <ul>\n" + "\n".join(
            f'    <li><a href="{h}">{tt}</a></li>' for h, tt in see) + "\n  </ul>\n") if see else ""
        ex_html = ""
        if ex:
            faq_vis = "\n".join(f'    <details><summary>{q}</summary><p>{a}</p></details>'
                                for q, a in qa[1:])
            more = "\n".join(f'    <li><a href="{h}">{tt}</a></li>' for h, tt in ex["links"])
            ex_html = f'''  <p class="archive-intro"><strong>Na kratko:</strong> {ex["answer"]}</p>{ex["body_html"]}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{faq_vis}
  </div>
  <h2>Naprej</h2>
  <ul>
{more}
    <li><a href="/slovar/">Vremenski slovar</a></li>
  </ul>
  <p class="muted-note">Številke so izračunane iz meritev postaje IREICA1 na Rečici ob Savinji.
  Besedilo je splošna razlaga pojma, ne uradna napoved.</p>
'''
        schema = "\n".join([
            webpage_schema(url, title, desc),
            crumbs_schema(crumbs),
            defined_term_schema(t["term"], t["def"], url, "/slovar/", slug=t["slug"]),
            faq_schema(qa),
        ])
        cat_label = GLOSS_CAT_LABELS.get(t["cat"], t["cat"])
        body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <p aria-hidden="true" style="font-size:2rem;line-height:1;margin:0 0 .3rem">{t["icon"]}</p>
  <h1 class="page-title">{t["term"]}</h1>
  <p class="post-meta">Vremenski slovar · <a href="/slovar/#{t["cat"]}">{cat_label}</a></p>
  <h2>{q0}</h2>
  <p class="archive-intro">{t["def"]}</p>
  <div class="card" style="margin-bottom:1rem">
    <div class="clabel">💡 Zanimivost</div>
    <p class="archive-intro" style="margin:.4rem 0 0">{t["fun"]}</p>
  </div>
{fact_html}{ex_html}{see_html}{related_terms_html(terms, t)}  <p class="muted-note">Poglej tudi <a href="/slovar/">celoten vremenski slovar</a> ali
  <a href="/">trenutne meritve v živo</a> iz Rečice ob Savinji.</p>
  <a class="back-link" href="/slovar/">← Vremenski slovar</a>'''

        html = page_shell(title, desc, url, schema, body)
        write_page(rel, html, force=True)
        sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.5"))

    # ── /slovar/ index ────────────────────────────────────────────────────
    url = "/slovar/"
    rel = "slovar/index.html"
    title = "Vremenski slovar — meteorološki pojmi razloženi"
    desc = (f"Slovar {len(terms)} meteoroloških pojmov (rosišče, CAPE, burja, temperaturna inverzija …) "
            "z razlago in zanimivostjo za vsak izraz.")
    crumbs = [("Meteorec", "/"), ("Slovar", None)]

    by_cat = {}
    for t in terms:
        by_cat.setdefault(t["cat"], []).append(t)

    sections = []
    for cat in GLOSS_CATS:
        cat_terms = by_cat.get(cat, [])
        if not cat_terms:
            continue
        cards = "\n".join(
            f'    <a class="phenom-card" href="/slovar/{t["slug"]}/">\n'
            f'      <span class="ph-icon">{t["icon"]}</span>\n'
            f'      {t["term"]}\n'
            f'    </a>' for t in cat_terms
        )
        sections.append(f'  <h2 id="{cat}">{GLOSS_CAT_LABELS[cat]}</h2>\n  <div class="card-grid">\n{cards}\n  </div>')

    term_set = [(t["term"], t["def"], f"/slovar/{t['slug']}/") for t in terms]
    schema = "\n".join([
        webpage_schema(url, title, desc),
        crumbs_schema(crumbs),
        defined_term_set_schema(title, url, term_set),
    ])
    body = f'''{crumbs_html(crumbs)}
{stn_badge()}
  <h1 class="page-title">Vremenski slovar</h1>
  <p class="archive-intro">Razlaga {len(terms)} meteoroloških pojmov, od osnovnih (rosišče, vlažnost) do
  naprednejših (CAPE-sorodni indeksi nestabilnosti, adiabatski gradient). Vsak pojem ima kratko razlago in
  zanimivost, pogosto vezano na Zgornjo Savinjsko dolino.</p>
{chr(10).join(sections)}
  <a class="back-link" href="/">← Trenutno vreme v živo</a>'''

    html = page_shell(title, desc, url, schema, body)
    write_page(rel, html, force=True)
    sitemap_urls.append(sitemap_entry(SITE + url, lastmod, "monthly", "0.6"))


def gen_sitemap(sitemap_urls):
    entries = []
    for loc, lastmod, cf, priority, *rest in sitemap_urls:
        image = rest[0] if rest else None
        image_xml = f"\n    <image:image><image:loc>{image}</image:loc></image:image>" if image else ""
        entries.append(
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>{cf}</changefreq>\n"
            f"    <priority>{priority}</priority>{image_xml}\n"
            f"  </url>"
        )
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
           + "\n".join(entries) + "\n</urlset>\n")
    out = os.path.join(ROOT, "sitemap-weather.xml")
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    return len(entries)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Generate Meteorec SEO pages")
    parser.add_argument("--force", action="store_true",
                        help="Regenerate all pages, even if they already exist")
    args = parser.parse_args()

    print(f"[{TODAY}] Nalagam history.json …")
    hist = load_history()
    print(f"  → {len(hist)} dni podatkov")

    sitemap_urls = []

    # Norme izračunamo ENKRAT in jih podamo naprej — compute_climate() prehodi
    # celotno zgodovino, mesečnih strani pa je čez 80.
    print("Izračunavam klimatološke norme …")
    normals, _ann_prec, _ann_frost, _ann_hot, full_years = compute_climate(hist)
    print(f"  → norme iz {len(full_years)} polnih let")

    print("Generiram dnevne strani …")
    w, s = gen_daily_pages(hist, args.force, sitemap_urls)
    print(f"  → {w} novih, {s} preskočenih")

    print("Generiram mesečne strani …")
    w = gen_monthly_pages(hist, args.force, sitemap_urls, normals, full_years)
    print(f"  → {w} strani")

    print("Generiram letne strani …")
    w = gen_yearly_pages(hist, args.force, sitemap_urls, normals, full_years)
    print(f"  → {w} strani")

    print("Generiram sezonske strani …")
    w, season_list = gen_seasonal_pages(hist, sitemap_urls)
    print(f"  → {w} sezonskih strani")

    print("Generiram arhivski indeks …")
    gen_archive_index(hist, sitemap_urls, seasons=season_list)
    print("  → /vreme/index.html")

    print("Generiram stran rekordov …")
    gen_records_page(hist, sitemap_urls)
    print("  → /rekord/index.html")

    print("Generiram strani pojavov …")
    gen_phenomena_pages(hist, sitemap_urls)
    print("  → /pojavi/ + 3 podstrani")

    print("Generiram klimatološke strani po mesecih …")
    w = gen_month_climatology(hist, sitemap_urls)
    print(f"  → {w} mesečnih strani + /vreme/mesec/")

    print("Generiram pristajalno stran /vreme-recica-ob-savinji/ …")
    gen_landing_page(hist, sitemap_urls)
    print("  → /vreme-recica-ob-savinji/index.html")

    print("Generiram strani za sosednje kraje …")
    gen_nearby_town_pages(hist, sitemap_urls)
    print(f"  → {len(NEARBY_TOWNS)} strani ({', '.join(t['town'] for t in NEARBY_TOWNS)})")

    print("Generiram stran /vreme-zgornja-savinjska-dolina/ …")
    gen_valley_hub_page(hist, sitemap_urls)
    print("  → /vreme-zgornja-savinjska-dolina/index.html")

    print("Generiram stran /ekstremno-vreme/ …")
    gen_extreme_weather_hub(hist, sitemap_urls)
    print("  → /ekstremno-vreme/index.html")

    print("Generiram stran /vreme-kamp-menina/ …")
    gen_camp_menina_page(hist, sitemap_urls)
    print("  → /vreme-kamp-menina/index.html")

    print("Generiram strani kampov/glampingov v dolini …")
    gen_valley_camp_pages(hist, sitemap_urls)
    print(f"  → {len(VALLEY_CAMPS)} strani ({', '.join(c['name'] for c in VALLEY_CAMPS)})")

    print("Generiram stran /vreme-logarska-dolina/ …")
    gen_logarska_dolina_page(hist, sitemap_urls)
    print("  → /vreme-logarska-dolina/index.html")

    print("Generiram vremenski slovar …")
    n_terms = len(load_glossary_terms())
    gen_slovar_pages(sitemap_urls)
    print(f"  → /slovar/ + {n_terms} pojmov")

    print("Generiram sitemap-weather.xml …")
    n = gen_sitemap(sitemap_urls)
    print(f"  → {n} URL-jev")

    print(f"\n✓ Skupaj {len(sitemap_urls)} strani generirano/posodobljeno.")


if __name__ == "__main__":
    main()
