#!/usr/bin/env python3
"""
tools/geo_audit.py — GEO (Generative Engine Optimization) pregled za meteorec.si

seo_audit.py preverja pokritost sitemapa in osnovne on-page elemente. Ta
skript preverja tisto, kar je specifično za citiranje s strani AI odgovorljivih
sistemov (ChatGPT, Perplexity, Google AI Overviews):

  1. Veljavnost JSON-LD — nerazveljaven blok je za strukturirano branje
     nekega orodja, kot da ga sploh ni.
  2. Ujemanje FAQPage sheme z vidno vsebino — shema, ki obljublja vprašanje
     ali odgovor, ki ga na strani dejansko ni, je natanko tisto, zaradi
     česar Google in AI sistemi shemi prenehajo zaupati.
  3. Doslednost avtorske entitete na blog objavah — ali `author` v
     BlogPosting/NewsArticle kaže nazaj na isto, prepoznavno osebo
     (`sameAs`/`url`/`@id`), ali je le gola vrstica z imenom brez vezave na
     entiteto z index.html/o-postaji.html.
  4. Mrtve povezave v llms.txt — če AI orodje prebere llms.txt in mu prva
     povezava vrne 404, je zaupanje v preostanek datoteke vprašljivo.
  5. Zastarelost dateModified na ključnih, redno osveženih straneh —
     zastarel datum je napačen signal svežosti za vsak sistem, ki bere
     samo shemo, ne dejanske vsebine.
  6. Skoraj podvojena vsebina med kraji v dolini (vreme-*) — predlogi
     istega generatorja se lahko razlikujejo samo po imenu kraja, kar je
     ravno vzorec, ki ga Google in AI sistemi kaznujejo kot tanko/podvojeno
     vsebino.
  7. Neveljavne @id reference — {"@id": "..."} brez ustrezne definicije
     tega @id kjerkoli na strani je pokvarjena povezava znotraj grafa
     entitet, enako resno kot mrtva <a href>.
  8. Vsebina spremenjena brez dateModified — obratno od 5: stran, ki jo je
     kdo ročno popravil (ali generator, ki dateModified ne piše), shema pa
     še trdi datum objave. Iz git zgodovine (zadnjih nekaj commitov strani),
     samo vidno besedilo brez samodejnih blokov (sorodni, teme, podatki,
     WX-*), z mejo MIN_CHANGED_CHARS, da dodana povezava ni »sprememba«.

Preverjanja 5, 6 in 8 so opozorila (ne blokirata izhodne kode) — gre za mehka
signala, ne za zlomljeno shemo. Preverjanje 7 je napaka.

Samo pregled — nič ne popravlja. Izhodni status 1, če najde napake.

Zaženi:
  python3 tools/geo_audit.py
"""
import html as html_lib
import difflib, json, os, re, sys, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
TODAY = datetime.date.today().isoformat()

LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
# 365-0: ločen projekt (Vite aplikacija, ne del strani meteorec.si).
SKIP_DIRS = {".git", "node_modules", "tools", ".github", "365-0", "365-0-game", "jezkov-kviz", "izakov-kviz", "izakov-posodobi"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def local_path(page):
    if page == "" or page.endswith("/"):
        return os.path.join(ROOT, page, "index.html")
    return os.path.join(ROOT, page)


def all_html_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.endswith(".html"):
                yield os.path.join(dirpath, fn)


def ldjson_nodes(block):
    """Razpakira en JSON-LD blok v seznam vozlišč (podpre @graph)."""
    try:
        data = json.loads(block)
    except json.JSONDecodeError:
        return None  # neveljaven — poroča ga check_jsonld_validity
    if isinstance(data, dict) and isinstance(data.get("@graph"), list):
        return data["@graph"]
    if isinstance(data, list):
        return data
    return [data]


def has_type(node, type_name):
    t = node.get("@type")
    if isinstance(t, list):
        return type_name in t
    return t == type_name


def rel(path):
    return os.path.relpath(path, ROOT)


# 1) Veljavnost JSON-LD ------------------------------------------------------

def check_jsonld_validity(problems):
    for path in all_html_files():
        html = read(path)
        for i, block in enumerate(LDJSON_RE.findall(html), start=1):
            try:
                json.loads(block)
            except json.JSONDecodeError as e:
                problems.append(f"NEVELJAVEN JSON-LD: {rel(path)} (blok #{i}): {e}")


# 2) FAQPage shema proti vidni vsebini ---------------------------------------

def check_faq_consistency(problems):
    for path in all_html_files():
        html = read(path)
        vidno = html.replace("\u2212", "-")   # pravi minus na strani in vezaj v shemi sta isto besedilo
        for block in LDJSON_RE.findall(html):
            if '"FAQPage"' not in block:
                continue
            nodes = ldjson_nodes(block)
            if nodes is None:
                continue
            for node in nodes:
                if not (isinstance(node, dict) and has_type(node, "FAQPage")):
                    continue
                for q in node.get("mainEntity", []):
                    qname = (q.get("name") or "").strip()
                    answer = q.get("acceptedAnswer") or {}
                    atext = (answer.get("text") or "").strip()
                    if qname and qname.replace("\u2212", "-") not in vidno:
                        problems.append(
                            f"FAQ SHEMA BREZ VIDNE VSEBINE: {rel(path)} — "
                            f"vprašanje ni v vidnem HTML: \"{qname[:70]}\"")
                    if atext and atext.replace("\u2212", "-") not in vidno:
                        problems.append(
                            f"FAQ SHEMA BREZ VIDNE VSEBINE: {rel(path)} — "
                            f"odgovor ni v vidnem HTML (vprašanje: \"{qname[:40]}\")")


# 3) Doslednost avtorske entitete na blog objavah ----------------------------

def check_author_entities(notes):
    bare, linked = [], []
    for path in sorted(glob.glob(os.path.join(ROOT, "blog", "*.html"))):
        html = read(path)
        for block in LDJSON_RE.findall(html):
            if '"BlogPosting"' not in block and '"NewsArticle"' not in block:
                continue
            nodes = ldjson_nodes(block)
            if nodes is None:
                continue
            for node in nodes:
                if not (isinstance(node, dict) and
                        (has_type(node, "BlogPosting") or has_type(node, "NewsArticle"))):
                    continue
                author = node.get("author")
                if not isinstance(author, dict):
                    continue
                if author.get("sameAs") or author.get("url") or author.get("@id"):
                    linked.append(rel(path))
                else:
                    bare.append(rel(path))
    if bare:
        examples = ", ".join(bare[:3])
        more = f" (+{len(bare) - 3} drugih)" if len(bare) > 3 else ""
        notes.append(
            f"AVTOR BREZ POVEZANE ENTITETE: {len(bare)} blog objav ima "
            f"\"author\": {{ \"@type\": \"Person\", \"name\": \"Filip Eremita\" }} "
            f"brez sameAs/url nazaj na isto osebo, ki jo pozna index.html "
            f"(#person) — npr. {examples}{more}. AI sistem, ki bere eno "
            f"objavo samo zase, avtorja ne more povezati z znano entiteto.")


# 4) llms.txt — mrtve povezave ------------------------------------------------

def check_llms_txt(problems):
    p = os.path.join(ROOT, "llms.txt")
    if not os.path.exists(p):
        problems.append("MANJKA llms.txt")
        return
    text = read(p)
    for url in re.findall(r"\((https://meteorec\.si/[^\s)]+)\)", text):
        page = url[len(SITE) + 1:]
        if page.endswith((".json",)):
            exists = os.path.exists(os.path.join(ROOT, page))
        else:
            exists = os.path.exists(local_path(page))
        if not exists:
            problems.append(f"llms.txt KAŽE NA MANJKAJOČO STRAN: {url}")


# 5) Zastarelost dateModified na ključnih straneh ----------------------------

# Prag = največ dovoljenih dni med dateModified in danes, preden stran
# postane opozorilo. Grobo po dejanski frekvenci osveževanja (dnevni cron
# dobi tesen prag, mesečni širšega) — namenoma velikodušno, da en sam
# zamujen tek crona še ne sproži lažnega alarma (isto načelo kot 🟡/🔴 prag
# v meteogasilec/gasilec.js).
FRESHNESS_PAGES = {
    "klima/index.html": 2, "padavine/index.html": 2, "temperatura/index.html": 2,
    "teden/index.html": 8, "trendi/index.html": 8,
    "tocnost-napovedi/index.html": 2, "gobarska-napoved/index.html": 2,
    "meteogasilec/index.html": 2, "nevihte/index.html": 1,
    "dolzina-dneva/index.html": 3, "agrometeo/index.html": 2, "test-napovedi/index.html": 32,
    # zima (zima-forecast.yml, dnevno; Open-Meteo izpad ali zamujen cron pustita stare številke, 26. 11. 2026 sta bili
    # strani 2 dni stari brez opozorila): prag 2 dni, kot pri drugih dnevnih straneh
    "zima/index.html": 2, "zima/meja-snezenja/index.html": 2, "zima/poledica/index.html": 2,
    "zima/zled/index.html": 2, "zima/kurilni-semafor/index.html": 2, "zima/nad-meglo/index.html": 2,
    "zima/snezna-odeja/index.html": 2, "zima/prevoznost-prelazov/index.html": 2,
    "snegofili/index.html": 2, "vreme-v-gorah/index.html": 2, "jutro-v-dolini/index.html": 2, "zivi-relief/index.html": 2,
    "zima/poraba-drv/index.html": 3,
}
DATE_MOD_RE = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})')


def check_freshness(notes):
    today = datetime.date.today()
    for page, max_days in FRESHNESS_PAGES.items():
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        m = DATE_MOD_RE.search(read(path))
        if not m:
            continue
        age = (today - datetime.date.fromisoformat(m.group(1))).days
        if age > max_days:
            notes.append(f"ZASTAREL dateModified: {page} — {m.group(1)} ({age} dni nazaj, prag {max_days})")


# 8) Vsebina spremenjena, dateModified pa ne -------------------------------

# Samodejni bloki, ki jih piše wire_all()/injektorji (<!-- x:start … --> …
# <!-- x:end -->, WX-…:START/END) — njihova sprememba ni sprememba članka.
AUTO_BLOCK_RE = re.compile(r"<!--\s*([\w-]+):start\b.*?-->.*?<!--\s*\1:end\s*-->", re.S | re.I)
MIN_CHANGED_CHARS = 200
CONTENT_LOG_DEPTH = 6


def _git(*args):
    import subprocess
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def content_text(html):
    return main_content_text(AUTO_BLOCK_RE.sub(" ", html or "")) or ""


def changed_chars(a, b):
    # po besedah: po znakih je primerjava celega članka trajala več sekund
    a, b = a.split(), b.split()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(max(len(" ".join(a[i1:i2])), len(" ".join(b[j1:j2]))) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")


def last_content_change(rel):
    """Datum zadnjega commita, ki je vidno besedilo strani spremenil za vsaj
    MIN_CHANGED_CHARS znakov, ali None (plitev klon, brez take spremembe)."""
    log = _git("log", "-n", str(CONTENT_LOG_DEPTH), "--format=%H %cs", "--", rel) or ""
    for line in log.splitlines():
        sha, day = line.split()
        new, old = _git("show", f"{sha}:{rel}"), _git("show", f"{sha}^:{rel}")
        if old is None:
            return None
        a, b = content_text(old), content_text(new)
        if a != b and changed_chars(a, b) >= MIN_CHANGED_CHARS:
            return day
    return None


def check_content_vs_date_modified(notes):
    # V plitvem klonu (CI, fetch-depth 1) starša ni in last_content_change vrne
    # None — preverjanje je tam tiho, smiselno je lokalno ali z globljim klonom.
    for path in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        rel = os.path.relpath(path, ROOT)
        if rel.startswith(("vreme" + os.sep + "20", "i" + os.sep, "node_modules", "365-0" + os.sep, "365-0-game" + os.sep, "jezkov-kviz" + os.sep)):
            continue
        m = DATE_MOD_RE.search(read(path))
        if not m:
            continue
        day = last_content_change(rel)
        if day and (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(m.group(1))).days > 1:
            notes.append(f"VSEBINA SPREMENJENA {day}, dateModified pa {m.group(1)}: {rel}")


# 6) Skoraj podvojena vsebina med kraji v dolini -----------------------------

NEARBY_TOWN_PAGES = [
    "vreme-mozirje/index.html", "vreme-nazarje/index.html",
    "vreme-ljubno-ob-savinji/index.html", "vreme-gornji-grad/index.html",
    "vreme-luce/index.html", "vreme-solcava/index.html",
    "vreme-kamp-menina/index.html", "vreme-logarska-dolina/index.html",
    "vreme-forest-camping-mozirje/index.html", "vreme-glamping-savinja/index.html",
    "vreme-herbal-glamping-ljubno/index.html",
]
TAG_STRIP_RE = re.compile(r"<[^>]+>")
NEAR_DUP_THRESHOLD = 0.85


def main_content_text(html):
    """Besedilo med <h1> in footerjem -- izloči skupno glavo/nogo, ki bi
    podobnost med KATERIMA KOLI dvema stranema strani napihnila umetno."""
    start = html.find("<h1")
    end = html.find('<footer class="site-foot"')   # v skupnem okviru ima še id="noga"
    if start == -1 or end == -1 or end <= start:
        return None
    body = html[start:end]
    body = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", body)
    return re.sub(r"\s+", " ", TAG_STRIP_RE.sub(" ", body)).strip()


def check_near_duplicate_towns(notes):
    texts = {}
    for page in NEARBY_TOWN_PAGES:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        text = main_content_text(read(path))
        if text:
            texts[page] = text
    pages = list(texts.items())
    for i in range(len(pages)):
        for j in range(i + 1, len(pages)):
            page_a, text_a = pages[i]
            page_b, text_b = pages[j]
            ratio = difflib.SequenceMatcher(None, text_a, text_b).ratio()
            if ratio >= NEAR_DUP_THRESHOLD:
                notes.append(
                    f"SKORAJ PODVOJENA VSEBINA: {page_a} ↔ {page_b} — "
                    f"{ratio:.0%} podobnosti glavnega besedila")


# 7) Neveljavne @id reference -------------------------------------------------

ID_DEF_RE = re.compile(r'"@id"\s*:\s*"([^"]+)"')
BARE_ID_REF_RE = re.compile(r'\{\s*"@id"\s*:\s*"([^"]+)"\s*\}')


def check_id_references(problems):
    all_ids = set()
    all_refs = []  # (path, id)
    for path in all_html_files():
        html = read(path)
        for block in LDJSON_RE.findall(html):
            if '"@id"' not in block:
                continue
            refs_here = [(path, m.group(1)) for m in BARE_ID_REF_RE.finditer(block)]
            # Definicije = "@id" ki NI del gole {"@id": "..."} reference --
            # zamaskiraj reference, preden štejemo definicije, sicer bi
            # referenca sama sebe "potrdila" kot veljavno.
            masked = BARE_ID_REF_RE.sub("", block)
            for m in ID_DEF_RE.finditer(masked):
                all_ids.add(m.group(1))
            all_refs.extend(refs_here)
    for path, ref_id in all_refs:
        if ref_id not in all_ids:
            problems.append(f"NEVELJAVNA @id REFERENCA: {rel(path)} → {ref_id} (ni definirana nikjer na strani)")


# 8) crnivec.si -- samostojna domena iz crnivec-site/ -------------------------
# Splošni pregledi zgoraj (JSON-LD, FAQ, @id) jo že zajamejo, ker hodijo po vseh
# .html. Tu je samo tisto, kar je specifično za ločeno domeno: brez tega bi
# se stran lahko tiho vrnila na meteorec.si (canonical) ali izgubila datoteke,
# ki jih na tuji domeni nihče drug ne streže.

CRN_DIR = os.path.join(ROOT, "crnivec-site")
CRN_SITE = "https://crnivec.si/"


# Strani na crnivec.si: (pot, datoteka v crnivec-site/). /lipa/ je podstran
# »Kako je čez Lipo?« (26. 9. 2026, build_lipa_body v generate_crnivec_page.py).
CRN_PAGES = (("", "index.html"), ("lipa/", "lipa/index.html"), ("igra/", "igra/index.html"))


def check_crnivec_site(problems):
    for pot, fn in CRN_PAGES:
        url = CRN_SITE + pot
        idx = os.path.join(CRN_DIR, fn)
        if not os.path.exists(idx):
            problems.append(f"crnivec.si: MANJKA crnivec-site/{fn}")
            continue
        page = read(idx)
        if f'<link rel="canonical" href="{url}">' not in page:
            problems.append(f"crnivec.si/{pot}: canonical ne kaže na {url}")
        m = re.search(r"<title>(.*?)</title>", page, re.S)
        title = html_lib.unescape(m.group(1)).strip() if m else ""
        if not title or len(title) > 60:
            problems.append(f"crnivec.si/{pot}: <title> manjka ali je daljši od 60 znakov ({len(title)})")
        if '"FAQPage"' not in page:
            problems.append(f"crnivec.si/{pot}: stran nima FAQPage sheme")
    for fn in ("robots.txt", "sitemap.xml", "llms.txt", "manifest.json", "404.html"):
        if not os.path.exists(os.path.join(CRN_DIR, fn)):
            problems.append(f"crnivec.si: MANJKA crnivec-site/{fn}")
    llms = os.path.join(CRN_DIR, "llms.txt")
    if os.path.exists(llms):
        for url in re.findall(r"\((https://crnivec\.si/[^\s)#]*)", read(llms)):
            pot = url[len(CRN_SITE):].strip("/")
            fn = os.path.join(pot, "index.html") if pot else "index.html"
            if not os.path.exists(os.path.join(CRN_DIR, fn)):
                problems.append(f"crnivec.si llms.txt KAŽE NA MANJKAJOČO STRAN: {url}")


def audit():
    problems, notes = [], []

    check_jsonld_validity(problems)
    check_faq_consistency(problems)
    check_author_entities(notes)
    check_llms_txt(problems)
    check_freshness(notes)
    check_near_duplicate_towns(notes)
    check_id_references(problems)
    check_crnivec_site(problems)
    check_content_vs_date_modified(notes)

    lines = [f"# GEO audit — {TODAY}", ""]
    if problems:
        lines.append(f"## Napake ({len(problems)})")
        lines += [f"- ❌ {p}" for p in problems]
    if notes:
        lines.append("")
        lines.append(f"## Opozorila ({len(notes)})")
        lines += [f"- ⚠️ {n}" for n in notes]
    if not problems and not notes:
        lines.append("✅ Brez napak — JSON-LD velja, FAQ shema se ujema z vsebino, llms.txt kaže na obstoječe strani.")

    report = "\n".join(lines)
    print(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")

    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(audit())
