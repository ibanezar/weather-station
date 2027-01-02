#!/usr/bin/env python3
"""
tools/seo_audit.py — SEO health check + sitemap vzdrževanje za meteorec.si

Dva načina delovanja:
  (privzeto)  samo pregled — poroča o vrzelih v pokritosti sitemapa in
              o manjkajočih on-page elementih; vrne izhodni status 1, če najde napake.
  --fix       aditivno popravi sitemap.xml — doda manjkajoče ključne strani in
              blog objave ter osveži <lastmod> za domačo stran in /blog/.
              Nikoli ne odstrani ali prerazporedi obstoječih vnosov.

Namen: samodejno ujeti napake tipa "stran obstaja, a je ni v nobenem sitemapu"
(npr. /trendi/), in odpraviti ročno delo pri dodajanju novih blog objav v sitemap.

Zaženi:
  python3 tools/seo_audit.py            # pregled; ne-nič izhod ob napakah
  python3 tools/seo_audit.py --fix      # popravi sitemap.xml na mestu
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://meteorec.si"
TODAY = datetime.date.today().isoformat()
SITEMAPS = ["sitemap.xml", "sitemap-seo.xml", "sitemap-weather.xml", "sitemap-makro.xml"]

# Ključne strani, ki MORAJO biti pokrite v vsaj enem sitemapu.
# Metapodatki (changefreq, priority) se uporabijo le, ko stran dodajamo v sitemap.xml.
CORE = {
    "":                          ("hourly",  "1.0"),
    "blog/":                     ("weekly",  "0.8"),
    "o-postaji.html":            ("monthly", "0.6"),
    "gobarska-napoved/":         ("daily",   "0.8"),
    # Referenčne podstrani gobarske napovedi. Imajo svoj canonical, opis in
    # JSON-LD, v nobenem sitemapu pa jih ni bilo — baza vrst in dvojnice sta
    # ravno strani, ki iskanju največ povesta.
    "gobarska-napoved/baza-vrst/":  ("weekly",  "0.7"),
    # Baza po skupinah užitnosti — vsaka skupina je svoj iskalni cilj
    # ("užitne gobe", "strupene gobe") in svoja, precej manjša stran.
    "gobarska-napoved/baza-vrst/uzitne/":          ("weekly",  "0.7"),
    "gobarska-napoved/baza-vrst/pogojno-uzitne/":  ("weekly",  "0.6"),
    "gobarska-napoved/baza-vrst/strupene/":        ("weekly",  "0.7"),
    "gobarska-napoved/baza-vrst/neuzitne/":        ("weekly",  "0.5"),
    "gobarska-napoved/dvojnice/":   ("weekly",  "0.7"),
    "gobarska-napoved/strupene-gobe/": ("weekly", "0.7"),
    "gobarska-napoved/koledar/":    ("monthly", "0.6"),
    "gobarska-napoved/trend/":      ("weekly",  "0.5"),
    "gobarska-napoved/valovi/":     ("monthly", "0.5"),
    "gobarska-napoved/zemljevid/":  ("daily",   "0.6"),
    # Razdelki, ki so se z glavne strani preselili na svoje strani — glavna je
    # od zdaj pristajalna (indeks, mreža zmožnosti, premium, cenik, FAQ).
    # "danes" nosi dnevno sveže indekse po območjih, zato daily.
    "gobarska-napoved/danes/":      ("daily",   "0.7"),
    "gobarska-napoved/tereni/":     ("monthly", "0.5"),
    "gobarska-napoved/nasveti/":    ("monthly", "0.5"),
    "gobarska-napoved/metodologija/": ("monthly", "0.5"),
    "gobarska-napoved/dnevnik/":    ("monthly", "0.4"),
    "meteogasilec/":                    ("daily",   "0.7"),
    "meteogasilec/intervencija/":       ("daily",   "0.7"),
    "meteogasilec/karta/":              ("daily",   "0.7"),
    "meteogasilec/kalkulator/":         ("monthly", "0.5"),
    "meteogasilec/vodotoki/":           ("daily",   "0.6"),
    "meteogasilec/vreme-intervencije/": ("daily",   "0.6"),
    "meteogasilec/nasveti/":            ("monthly", "0.5"),
    "meteogasilec/metodologija/":       ("monthly", "0.5"),
    "vodostaj-savinje/":         ("daily",   "0.8"),
    "nevihte/":                  ("daily",   "0.8"),
    # Moderirana poročila bralcev o neurjih (tools/generate_nevihte_porocila_page.py).
    "nevihte/porocila/":         ("daily",   "0.6"),
    # Dnevna karta izmerjenih padavin na samodejnih postajah ARSO (glej
    # tools/generate_precip_map.py) — ločena od /nevihte/ (izmerjeno, ne
    # napovedano), zato samostojen vpis.
    "padavine-karta/":           ("daily",   "0.7"),
    # /toca/ je obstajala in bila povezana, a je ni bilo v nobenem sitemapu —
    # ista napaka kot pri /tocnost-napovedi/ (popravljena 20. 8. 2026).
    "toca/":                     ("daily",   "0.7"),
    # Razdelilnik po tipu nevarnosti; ne našteva dogodkov (to delajo /pojavi/,
    # /rekord/ in /novosti/), ampak jih poveže v en vstop.
    "ekstremno-vreme/":          ("weekly",  "0.7"),
    "agrometeo/":                ("daily",   "0.7"),
    "opozorilo-pred-pozebo/":    ("daily",   "0.7"),
    # /zima/ (MeteoZima) podportal — glej tools/winter_engine.py: hub + 4 spoke strani.
    "zima/":                     ("daily",   "0.7"),
    "zima/meja-snezenja/":       ("daily",   "0.7"),
    "zima/poledica/":            ("daily",   "0.7"),
    "zima/zled/":                ("daily",   "0.7"),
    "zima/snezna-karta/":        ("daily",   "0.7"),
    # Poročila bralcev o snegu in snežni ugibalnik (tools/generate_sneg_{porocila,ugibalnik}_page.py, ročno; podatki na workerju).
    "zima/sneg-porocila/":       ("weekly",  "0.6"),
    "zima/sneg-ugibalnik/":      ("weekly",  "0.6"),
    "ugibalnik-zmrzal/":         ("weekly",  "0.6"),   # igra se odpre 1. avgusta (tools/generate_zmrzal_ugibalnik_page.py)
    # Kalkulator drv po stopinjskih dneh (tools/generate_drva_page.py, dnevno v seo-smart-routine.yml).
    "zima/poraba-drv/":          ("daily",   "0.6"),
    "vreme-v-gorah/":            ("daily",   "0.7"),
    "snegofili/":                ("daily",   "0.7"),
    "snegofili/svet-snega/":     ("monthly", "0.6"),
    "sonce-v-dolini/":           ("monthly", "0.7"),
    "dolzina-dneva/":            ("daily", "0.7"),
    "jutro-v-dolini/":           ("daily",   "0.7"),
    "zivi-relief/":              ("daily",   "0.7"),   # tools/generate_zivi_relief_page.py (zima-forecast.yml)
    "radar-3d/":                 ("weekly",  "0.7"),   # tools/generate_radar3d_page.py (ročno; slike so žive)
    # /mtr/ »Kako nastaja MTR«: kuhinja modela (tools/generate_mtr_page.py, ročno; vsebina je tam).
    "mtr/":                      ("weekly",  "0.6"),
    # Širša slika ozračja (tools/generate_{sinopticna,stratosfera,indeksi,prah}_page.py, atmos-forecast.yml).
    "sinopticna/":               ("daily",   "0.7"),
    "stratosfera/":              ("daily",   "0.6"),
    "indeksi/":                  ("daily",   "0.6"),
    "prah/":                     ("daily",   "0.6"),
    "zima/kurilni-semafor/":     ("daily",   "0.7"),
    "zima/nad-meglo/":           ("daily",   "0.7"),
    # Bel božič: verjetnost snežne odeje 24.–26. 12. (tools/generate_bela_recica_page.py, zima-forecast.yml); napoved 14.–26. 12., sicer arhiv.
    "bela-recica/":              ("daily",   "0.6"),
    # Božični časovni stroj: karte ARSO 25. 12. od 1961 (tools/build_bozic_karte.py + generate_bozic_page.py, ročno, enkrat na leto).
    "bozicni-casovni-stroj/":    ("yearly",  "0.6"),
    # Božiček nad Slovenijo: igra z napovedjo za sveti večer (tools/generate_bozicek_page.py, ročno; napoved bozicek-vreme.yml).
    "bozicek/":                  ("yearly",  "0.6"),
    # Prvo sonce leta 2027: ura prvega žarka po krajih (tools/build_prvo_sonce.py + generate_prvo_sonce_page.py, ročno; napoved prvo-sonce-vreme.yml).
    "prvo-sonce/":               ("yearly",  "0.6"),
    # Kraji brez sonca: hiše brez neposrednega sonca pozimi po naseljih (tools/build_brez_sonca.py + generate_brez_sonca_page.py, ročno).
    "brez-sonca/":               ("yearly",  "0.7"),
    # Snežak: koliko časa stoji po napovedi (tools/snezak_vreme.py + generate_snezak_page.py, snezak-vreme.yml, november–marec).
    "snezak/":                   ("daily",   "0.7"),
    # Vincenc (22. 1.): pregovor o soncu in 60 letnikov Podravja (tools/vincenc_podatki.py --arhiv, generate_vincenc_page.py, ročno).
    "vincenc/":                  ("yearly",  "0.6"),
    # Kurenti preganjajo zimo: zima na pustni torek od 1950 in letos po krajih (tools/kurenti_podatki.mjs + generate_kurenti_page.py, ročno; stanje kurenti-zima.yml, december–marec).
    "kurenti/":                 ("yearly",  "0.7"),
    # Medved na svečnico: senca 2. februarja od 1950 in napoved po krajih (tools/medved_podatki.mjs + generate_medved_page.py, ročno; napoved iz snezak/vreme.bin).
    "medved/":                  ("yearly",  "0.7"),
    # Sneg leta 1952 pred vašimi vrati: višina snega 15. 2. 1952 po krajih (tools/build_sneg_1952.py + generate_sneg1952_page.py, ročno; vir ARSO).
    "sneg-1952/":               ("yearly",  "0.7"),
    # Zimske počitnice: vzhod proti zahodu po urah sonca od 2013 (tools/pocitnice_podatki.mjs + generate_pocitnice_page.py, ročno; napoved pocitnice-napoved.yml, februarja).
    "zimske-pocitnice/":        ("yearly",  "0.7"),
    "zima/snezna-odeja/":        ("daily",   "0.7"),
    "zima/prevoznost-prelazov/": ("daily",   "0.7"),
    # crnivec/ tu NI namenoma: od 25. 9. 2026 stran živi na crnivec.si (svoj
    # sitemap.xml v crnivec-site/), na meteorec.si pa je samo preusmeritev.
    "kakovost-zraka/":           ("daily",   "0.7"),
    "biovreme/":                 ("daily",   "0.7"),
    # Tveganje za astmatike po dnevih (tools/generate_astma_page.py, vsakdan-forecast.yml).
    "astma/":                    ("daily",   "0.7"),
    # Strani »vreme za …« (tools/day_score_common.py + generate_{susenje_perila,vreme_za_*}_page.py, vsakdan-forecast.yml).
    "susenje-perila/":           ("daily",   "0.6"),
    "vreme-za-kolesarje/":       ("daily",   "0.6"),
    "vreme-za-cebelarje/":       ("daily",   "0.6"),
    "vreme-za-ribolov/":         ("daily",   "0.6"),
    "vreme-za-sprehod/":         ("daily",   "0.6"),
    "vreme-za-pse/":             ("daily",   "0.6"),
    # Vreme in migrena: napoved sprožilcev + dnevnik napadov v brskalniku (tools/generate_migrena_page.py).
    "migrena/":                  ("daily",   "0.7"),
    # Vreme in sklepi: dejavniki + dnevnik bolečine v brskalniku (tools/generate_sklepi_page.py).
    "sklepi/":                   ("daily",   "0.7"),
    # Vreme za vrtnarje: zmrzal (MTR), vročina, suša, veter, toča (tools/generate_vreme_za_vrtnarje_page.py).
    "vreme-za-vrtnarje/":        ("daily",   "0.6"),
    # Klimatologija po datumih za poroke in prireditve (tools/generate_prireditev_page.py, ročno).
    "vreme-za-prireditev/":      ("monthly", "0.6"),
    # Tedenski povzetek meritev + prijava na e-pošto (tools/generate_dolina_v_tednu.py, dolina-v-tednu.yml, ponedeljki).
    "dolina-v-tednu/":           ("weekly",  "0.6"),
    # Strani po zamisli 18. 11. 2026 (generatorji tools/generate_{advent,wrapped,zgresitve,rojstni}_page.py).
    "adventni-koledar/":         ("monthly", "0.6"),
    "vreme-2026/":               ("monthly", "0.6"),
    "zgresitve/":                ("monthly", "0.6"),
    "rojstnodnevno-vreme/":      ("monthly", "0.6"),
    "nebo-nocoj/":               ("monthly", "0.6"),
    "sonce-elektrarna/":         ("monthly", "0.6"),
    "elektrika/":                ("monthly", "0.7"),
    "vreme-na-fotografiji/":     ("monthly", "0.5"),
    # Vreme in ADHD: pogoji za gibanje, spanje, vročino (tools/generate_adhd_page.py; ne trdi vpliva na simptome).
    "adhd/":                     ("daily",   "0.6"),
    "vreme-za-padalce/":         ("daily",   "0.6"),
    # Igra jadralnega padalca; nivo in strežniško izrisan opis razmer se
    # spremenita vsak dan (glej tools/generate_igra_page.py), zato daily.
    "igra/":                     ("daily",   "0.6"),
    # »Gobarski detektiv« — statična poučna igra (generate_gobarski_detektiv_page.py).
    "igra/gobarski-detektiv/":   ("monthly", "0.6"),
    # »Prehiti model« — igra napovedovanja proti štirim modelom s semaforja.
    # Krog, namigi in tabela zadnjih dni se sestavijo vsak dan, zato daily.
    "napovej/":                  ("daily",   "0.6"),
    # Sezonski vodič — klimatologija letnega časa + povezave (generate_sezona_page.py).
    "sezona/":                   ("daily",   "0.6"),
    "trendi/":                   ("weekly",  "0.7"),
    # Stran je obstajala in bila povezana iz index.html, a je ni bilo v nobenem
    # sitemapu — natanko primer, pred katerim svari CLAUDE.md. Dodano 20. 8. 2026.
    "tocnost-napovedi/":         ("daily",   "0.8"),
    "test-napovedi/":            ("daily",   "0.8"),
    # Napoved ICON-D2/ICON-EU/ECMWF/C-LAEF za Rečico drugo nad drugo; podatki v brskalniku,
    # tabela »kdo je držal« se osveži z test-napovedi-daily.yml.
    "primerjava-modelov/":       ("weekly",  "0.7"),
    "weathernext/":              ("daily",   "0.6"),  # WN3 pod drobnogledom: samo pretekle napovedi (wn3-log.yml)
    "klima/":                    ("weekly",  "0.8"),
    "padavine/":                 ("weekly",  "0.8"),
    "temperatura/":              ("weekly",  "0.8"),
    "teden/":                    ("weekly",  "0.7"),
    "rekord/":                   ("weekly",  "0.7"),
    "pojavi/":                   ("weekly",  "0.7"),
    "novosti/":                  ("weekly",  "0.7"),
    "vreme/":                    ("daily",   "0.7"),
    "slovar/":                   ("monthly", "0.6"),
    "vreme-recica-ob-savinji/":  ("daily",   "0.7"),
    "vreme-kamp-menina/":        ("daily",   "0.6"),
    "vreme-forest-camping-mozirje/": ("daily", "0.5"),
    "vreme-glamping-savinja/":   ("daily",   "0.5"),
    "vreme-herbal-glamping-ljubno/": ("daily", "0.5"),
    "vreme-logarska-dolina/":    ("daily",   "0.6"),
    "vreme-mozirje/":            ("daily",   "0.6"),
    "vreme-nazarje/":            ("daily",   "0.6"),
    "vreme-ljubno-ob-savinji/":  ("daily",   "0.6"),
    # Bile so na disku in povezane (NEARBY_TOWNS/valley-hub v
    # generate_seo_pages.py), a manjkale so tu v CORE — zato jih
    # core_sitemap_entries() ni nikoli štel za "pokrite drugje" in so
    # obtičale v sitemap-weather.xml med dnevnimi arhivskimi stranmi.
    "vreme-luce/":                ("daily",   "0.6"),
    "vreme-solcava/":             ("daily",   "0.6"),
    "vreme-gornji-grad/":         ("daily",   "0.6"),
    "vreme-zgornja-savinjska-dolina/": ("daily", "0.7"),
    # Interaktivna karta hmeljišč (MKGP RABA) — vsa parcelna vsebina je
    # klientsko izračunana ob kliku (glej meteohmeljar/hmeljar.js), zato je
    # samo ena statična stran, ne seznam podstrani kot pri /meteogasilec/.
    "meteohmeljar/":              ("weekly",  "0.7"),
    # Osebni makro-fotografski arhiv (glej tools/generate_makro_post.py) —
    # ni SEO-gonjen, a hub stran mora vseeno obstajati in biti pokrita, sicer
    # jo ta pregled prijavi kot manjkajočo. Lasten sitemap-makro.xml, ne ta
    # seznam, nosi posamezne strani po vrstah (glej SITEMAPS spodaj).
    "makro/":                     ("weekly",  "0.4"),
    # Meteorec Šola — gradiva o vremenu za osnovno šolo, glej CLAUDE.md.
    # Meteorec za podjetja: pristajalna stran za oglase (tools/generate_podjetja_page.py). /podjetja/hvala/ je noindex.
    "podjetja/":                          ("monthly", "0.7"),
    # Podstrani po dejavnostih (generate_podjetja_page.py: SEG_PAGES): vsaka je svoj iskalni cilj.
    "podjetja/demo/":                     ("monthly", "0.6"),
    "podjetja/kmetije/":                  ("monthly", "0.6"),
    "podjetja/turizem/":                  ("monthly", "0.6"),
    "podjetja/gradbenistvo/":             ("monthly", "0.6"),
    "podjetja/obcine/":                   ("monthly", "0.6"),
    "podjetja/hmeljarji/":                ("monthly", "0.6"),
    "podjetja/komunala/":                 ("monthly", "0.6"),
    "podjetja/zimska-sluzba/":            ("monthly", "0.6"),
    "sola/":                              ("weekly",  "0.7"),
    "sola/naravoslovni-dan-vreme/":       ("monthly", "0.6"),
    "sola/dezni-dnevnik/":                ("monthly", "0.6"),
    "sola/kljuc-oblakov/":                ("monthly", "0.6"),
    "sola/veter-vetrnica/":               ("monthly", "0.6"),
    "sola/termometer-temperatura/":       ("monthly", "0.6"),
    "sola/zuzelka-tedna/":                ("monthly", "0.6"),
    "sola/gozd-in-vreme/":                ("monthly", "0.6"),
    "sola/sneg-in-zmrzal/":               ("monthly", "0.6"),
}

# Strani, na katerih preverimo osnovne on-page SEO elemente.
ONPAGE_SAMPLE = [
    "index.html", "o-postaji.html",
    "trendi/index.html", "klima/index.html", "padavine/index.html",
    "temperatura/index.html", "gobarska-napoved/index.html",
    "nevihte/index.html", "vreme-recica-ob-savinji/index.html",
]
ONPAGE_CHECKS = {
    "<title>":          re.compile(r"<title>.+?</title>", re.I | re.S),
    "meta description": re.compile(r'<meta[^>]+name=["\']description["\']', re.I),
    "canonical":        re.compile(r'<link[^>]+rel=["\']canonical["\']', re.I),
    "og:image":         re.compile(r'<meta[^>]+property=["\']og:image["\']', re.I),
    "JSON-LD":          re.compile(r'application/ld\+json', re.I),
}


def local_path(page):
    """Preslikaj javno pot v lokalno datoteko."""
    if page == "":
        return os.path.join(ROOT, "index.html")
    if page.endswith("/"):
        return os.path.join(ROOT, page, "index.html")
    return os.path.join(ROOT, page)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sitemap_locs(text):
    return set(re.findall(r"<loc>(.*?)</loc>", text))


def all_sitemap_urls():
    urls = set()
    for sm in SITEMAPS:
        p = os.path.join(ROOT, sm)
        if os.path.exists(p):
            urls |= sitemap_locs(read(p))
    return urls


def url_block(url, lastmod, changefreq, priority):
    return (f"  <url>\n"
            f"    <loc>{url}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            f"  </url>\n")


def set_lastmod(text, url, date):
    """Osveži <lastmod> znotraj bloka <url> za dani loc."""
    pat = re.compile(
        r"(<url>\s*<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)(.*?)(</lastmod>)",
        re.S)
    return pat.sub(lambda m: m.group(1) + date + m.group(3), text, count=1)


def audit(fix=False):
    problems, notes, additions = [], [], []
    union = all_sitemap_urls()

    # 1) Pokritost ključnih strani ------------------------------------------
    to_add = []  # (page, changefreq, priority) — samo tiste z obstoječo datoteko
    for page, (cf, prio) in CORE.items():
        url = f"{SITE}/{page}"
        exists = os.path.exists(local_path(page))
        if not exists:
            problems.append(f"KLJUČNA STRAN NE OBSTAJA: /{page} (v CORE seznamu, a ni datoteke)")
            continue
        if url not in union:
            problems.append(f"NI V SITEMAPU: {url}")
            to_add.append((page, cf, prio))

    # 2) Blog objave morajo biti v sitemap.xml ------------------------------
    blog = json.load(open(os.path.join(ROOT, "blog.json"), encoding="utf-8"))
    blog_urls = []  # (url, date)
    for post in blog:
        slug = post.get("slug")
        rel = post.get("url") or f"/blog/{slug}.html"
        if not rel.startswith("/"):
            rel = "/" + rel
        url = SITE + rel
        date = (post.get("date") or TODAY)[:10]
        blog_urls.append((url, date))
        if url not in union:
            problems.append(f"BLOG NI V SITEMAPU: {url}")

    # 3) Nobene mrtve povezave v sitemap.xml (loc → obstoječa datoteka) ------
    main = read(os.path.join(ROOT, "sitemap.xml"))
    for loc in sorted(sitemap_locs(main)):
        if not loc.startswith(SITE):
            continue
        page = loc[len(SITE) + 1:]  # odstrani "https://meteorec.si/"
        if not os.path.exists(local_path(page)):
            problems.append(f"MRTVA POVEZAVA v sitemap.xml: {loc} (ni datoteke {local_path(page)})")

    # 4) On-page osnovni elementi -------------------------------------------
    for rel in ONPAGE_SAMPLE:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        html = read(p)
        for name, pat in ONPAGE_CHECKS.items():
            if not pat.search(html):
                notes.append(f"ON-PAGE: /{rel} nima elementa '{name}'")

    # ── FIX -----------------------------------------------------------------
    if fix:
        changed = main
        insert = ""
        for page, cf, prio in to_add:
            url = f"{SITE}/{page}"
            insert += url_block(url, TODAY, cf, prio)
            additions.append(url)
        for url, date in blog_urls:
            if f"<loc>{url}</loc>" not in changed and f"<loc>{url}</loc>" not in insert:
                insert += url_block(url, date, "monthly", "0.7")
                additions.append(url)
        if insert:
            changed = changed.replace("</urlset>", insert + "</urlset>", 1)
        # Osveži lastmod domače strani in /blog/ na najnovejši datum objave.
        latest = max((d for _, d in blog_urls), default=TODAY)
        changed = set_lastmod(changed, f"{SITE}/", latest)
        changed = set_lastmod(changed, f"{SITE}/blog/", latest)
        if changed != main:
            with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
                f.write(changed)

    # ── Poročilo ------------------------------------------------------------
    lines = []
    lines.append(f"# SEO audit — {TODAY}")
    lines.append("")
    lines.append(f"- Sitemap URL-ov skupaj: **{len(union)}**")
    lines.append(f"- Ključnih strani (CORE): **{len(CORE)}**")
    lines.append(f"- Blog objav: **{len(blog_urls)}**")
    if fix and additions:
        lines.append("")
        lines.append(f"## Dodano v sitemap.xml ({len(additions)})")
        lines += [f"- {u}" for u in additions]
    if problems:
        lines.append("")
        lines.append(f"## Napake ({len(problems)})")
        lines += [f"- ❌ {p}" for p in problems]
    if notes:
        lines.append("")
        lines.append(f"## Opozorila ({len(notes)})")
        lines += [f"- ⚠️ {n}" for n in notes]
    if not problems and not notes:
        lines.append("")
        lines.append("✅ Brez napak — pokritost in on-page osnove so v redu.")

    report = "\n".join(lines)
    print(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")

    # Po --fix so pokritostne napake odpravljene; vrni 0.
    # Brez --fix: ne-nič izhod, če ostajajo strukturne napake.
    remaining = 0 if fix else len(problems)
    return 1 if remaining else 0


if __name__ == "__main__":
    sys.exit(audit(fix="--fix" in sys.argv))
