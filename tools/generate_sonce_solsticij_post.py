#!/usr/bin/env python3
"""
tools/generate_sonce_solsticij_post.py -- »Najkrajši dan: Rečica 7 h 16 min sonca, Solčava nič« (21. 12. 2026).

Ročni podatkovni članek, ne del nobenega workflowa. Vse številke so izračunane:
  - obzorje za sedem krajev: data/horizons.json (Copernicus DEM GLO-30; `tools/build_horizons.py`, enkratno),
  - položaj sonca: tools/sonce_horizont.py (NOAA/Meeus),
  - animacija: tools/sonce_animacija.py (isti izračun kot v članku; posnetek za FB/IG: `--video` tam),
  - preverjanje s postajo: data/sonce-preverjanje.json (IREICA1) in data/sonce-varpolje.json (IREICA7, sosednja postaja).
Preverjanje s postajo se NE ujema z modelom obzorja (glej CLAUDE.md, »Sonce v dolini«): članek to pove, številke bere iz
JSON-a ob vsakem zagonu, zato ostanejo sveže do objave. Zgradbo zgodbe varujejo assert-i v sonce_animacija.build_data().
Članek je izračun (geometrija ob jasnem nebu), ne meritev in ne napoved vremena. Notranjih meritev ne uporablja.

Datum objave: `--date YYYY-MM-DD` (privzeto 21. 12. 2026). Brez `--wire` članek NI v blog.json (samo datoteka za pregled).

Usage:
    python3 tools/generate_sonce_solsticij_post.py --dry-run          # besedilo na zaslon
    python3 tools/generate_sonce_solsticij_post.py --text             # besedilo za lekturo (docs/)
    python3 tools/generate_sonce_solsticij_post.py [--date D] [--wire] [--force]
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE as BASE_STYLE, num, tiles  # noqa: E402  (skupni pomočniki, ne podvojeni)
import sonce_animacija as sa  # noqa: E402  (animirana razlaga; isti izračun za članek in video)
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = sa.SLUG
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-sonce-solsticij.txt")
OG_BG = os.path.join(ROOT, "og", "bg", "sonce-v-dolini-1221.jpg")
PREVERJANJE = os.path.join(ROOT, "data", "sonce-preverjanje.json")
VARPOLJE = os.path.join(ROOT, "data", "sonce-varpolje.json")
NBSP = " "
LINK = 'style="color:var(--blue)"'
DEFAULT_DATE = "2026-12-21"

STYLE = BASE_STYLE.replace("</style>", ".sd-tw{overflow-x:auto;margin:1.2rem 0}.sd-tbl{border-collapse:collapse;width:100%;min-width:30rem;font-size:.92rem}"
                           ".sd-tbl th,.sd-tbl td{padding:.5rem .6rem;border-bottom:1px solid var(--card-border);text-align:right;white-space:nowrap}"
                           ".sd-tbl th:first-child,.sd-tbl td:first-child{text-align:left}.sd-tbl small{color:var(--muted);font-weight:400}"
                           ".sd-tbl tr.sd-cal td,.sd-tbl tr.sd-cal th{color:var(--muted)}.sd-tbl tr.sd-zero td{color:var(--muted)}"
                           "</style>")


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def nbsp(s):
    s = re.sub(r"(\d) (°C|%|mm|cm|m\b|km/h|hPa|W/m²|min|h\b)", lambda m: m.group(1) + NBSP + m.group(2), s)
    return re.sub(r"–(?=\d)", "–⁠", s)


def r0(x):
    """Zaokrožitev na celo število (x,5 navzgor, ne k sodemu)."""
    return str(int(x + 0.5))


def hh(m):
    return sh.hhmm(m)


def dm(d):
    return f"{d.day}. {d.month}."


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def table(D):
    """Tabela za sedem krajev + vrstica koledarja. Razpon = obzorje 1,5° nižje/višje (kot na /sonce-v-dolini/)."""
    rows = []
    for r in D["rows"]:
        if r["min"] == 0:
            rows.append(f'<tr class="sd-zero"><th scope="row">{r["n"]} <small>{r["e"]}{NBSP}m</small></th><td colspan="2">sonce ne preseže grebena</td>'
                        f'<td>0{NBSP}min</td><td>{sa.dur(r["lo"]) if r["lo"] == r["hi"] else sa.dur(r["lo"]) + "–" + sa.dur(r["hi"])}</td></tr>')
            continue
        extra = " <small>dva odseka</small>" if r["segments"] > 1 else ""
        rows.append(f'<tr><th scope="row">{r["n"]} <small>{r["e"]}{NBSP}m</small></th><td>{hh(r["first"])}</td><td>{hh(r["last"])}</td>'
                    f'<td><strong>{sa.dur(r["min"])}</strong>{extra}</td><td>{sa.dur(r["lo"])}–{sa.dur(r["hi"])}</td></tr>')
    rows.append(f'<tr class="sd-cal"><th scope="row">Koledar <small>ravno obzorje</small></th><td>{hh(D["flat"][0])}</td><td>{hh(D["flat"][1])}</td>'
                f'<td>{sa.dur(D["flatMin"])}</td><td>—</td></tr>')
    return ('<div class="sd-tw"><table class="sd-tbl"><caption class="sr-only" style="position:absolute;left:-9999px">Sonce 21. decembra po krajih: izračun za jasno nebo</caption>'
            '<thead><tr><th scope="col">Kraj</th><th scope="col">Prvi žarek</th><th scope="col">Zadnji žarek</th><th scope="col">Ure sonca</th>'
            f'<th scope="col">Razpon ±{sa.nf(sa.OFFSET_DEG)}°</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def build_article():
    D = sa.build_data()
    hz = sh.load_horizons()
    by = {p["id"]: p for p in hz["places"]}
    rec, luc, sol = D["places"]
    rows = {r["n"]: r for r in D["rows"]}
    cal = sa.dur(D["flatMin"])
    # sonce opoldne: 21. 12. in 21. 6. na Rečici
    p_rec = by["recica"]
    el_dec = sh.day_profile(p_rec["lat"], p_rec["lon"], p_rec["horizon"], sa.DATE)["noon_elev"]
    el_jun = sh.day_profile(p_rec["lat"], p_rec["lon"], p_rec["horizon"], datetime.date(sa.DATE.year, 6, 21))["noon_elev"]
    assert el_jun > el_dec + 40, (el_dec, el_jun)
    H = rec["H"]                                     # obzorje Rečice v azimutih 85..275
    hmin, hmax = min(H[5:186]), max(H[5:186])        # azimuti 90..270
    # Solčava: obdobje brez sonca in njegov razpon pri obzorju 1,5° nižje/višje
    run = sa.zero_run_around(by["solcava"])
    run_lo = sa.zero_run_around(by["solcava"], offset=-sa.OFFSET_DEG)
    run_hi = sa.zero_run_around(by["solcava"], offset=sa.OFFSET_DEG)
    assert run and run_lo and run_hi and run_lo[2] < run[2] < run_hi[2], (run, run_lo, run_hi)
    back = run[1] + datetime.timedelta(days=1)
    first_day = sh.day_profile(by["solcava"]["lat"], by["solcava"]["lon"], by["solcava"]["horizon"], datetime.date(sa.DATE.year, back.month, back.day))
    assert first_day["sun_min"] > 0, first_day
    gg = rows["Gornji Grad"]
    assert gg["segments"] == 2 and gg["hi"] - gg["lo"] >= 120, gg      # tabelarična opomba o dveh odsekih in širokem razponu
    diff = D["flatMin"] - rec["min"]

    # ── preverjanje s postajo (iz JSON-a ob vsakem zagonu) ──
    pv = load_json(PREVERJANJE)
    vp = load_json(VARPOLJE)
    mj, mv = pv["jutro"], pv["vecer"]
    assert mj["n"] >= 15 and mv["n"] >= 15 and mj["mediana_min"] > 30 and mv["mediana_min"] < -30, pv   # »se ne ujema« mora držati
    pv_dates = f'{pv["generated"][8:10].lstrip("0")}. {pv["generated"][5:7].lstrip("0")}. {pv["generated"][:4]}'

    lead = (f"Po koledarju ima 21. december {cal} sonca. Na Rečici ga je po mojem izračunu ob jasnem nebu {sa.dur(rec['min'])}, v Lučah {sa.dur(luc['min'])}, "
            "v Solčavi pa nič – tam je južni greben višji od sonca. Koledar namreč predpostavlja ravno obzorje, dolina pa ga nima.")

    p1 = [
        "Kratek odgovor: koledarski vzhod in zahod veljata za ravno obzorje, v Zgornji Savinjski dolini pa sonce ob vzhodu in zahodu zakrivajo hribi. "
        f"Na najkrajši dan v letu je to še posebej opazno, saj je sonce opoldne na Rečici le {sa.nf(el_dec, 0)}° nad obzorjem (21. junija pa {sa.nf(el_jun, 0)}°).",
        f"Tabela prikazuje izračun za sedem krajev: čas prvega in zadnjega žarka, skupno trajanje sončnega obsevanja ter razpon, če bi bilo obzorje {sa.nf(sa.OFFSET_DEG)}° nižje ali višje od izračunanega.",
        table(D),
        f"Najbolje jo odnese dno doline: na Rečici je sonca {sa.dur(rec['min'])}, kar je {sa.dur(diff)} manj kot po koledarju. "
        f"V Gornjem Gradu po izračunu posije v dveh ločenih obdobjih. Razpon je tam zelo velik (od {sa.dur(gg['lo'])} do {sa.dur(gg['hi'])}), zato je ta ocena najmanj zanesljiva.",
    ]

    p2 = [
        "Animacija prikazuje pogled proti jugu. Vodoravno je prikazana smer neba (vzhod je levo, zahod desno), navpično pa višina nad obzorjem. "
        "Temna silhueta prikazuje obzorje, kot ga vidi opazovalec z dna doline, sonce pa se giblje po izračunani poti. Rumeni trak na dnu kaže, kdaj sonce sije.",
        sa.inline_html(D),
    ]

    p3 = [
        f"Pozimi je sonce nizko, zato ga lahko zakrije že razmeroma nizek hrib. Obzorje na Rečici je v različnih smereh med vzhodom in zahodom visoko od {sa.nf(hmin, 0)}° do {sa.nf(hmax, 0)}°, "
        f"sonce pa 21. decembra opoldne doseže le {sa.nf(el_dec, 0)}° višine.",
        "Obzorje sem izračunal iz digitalnega modela površja Copernicus DEM (ločljivost 30 m). Model vključuje teren in gozd. Najbližjih 150 m žarka sem izpustil, "
        "da hiše in bližnja drevesa ne bi zakrila celotnega pogleda. Zato je pri vsaki številki naveden razpon. Gre za mojo oceno občutljivosti, ne za statistični interval.",
    ]

    p4 = [
        f"Po izračunu sonce v Solčavi ne posije od {dm(run[0])} do {dm(run[1])}, skupaj {sa.dni(run[2])}. "
        f"Opoldne je sonce {sa.nf(D['noon']['el'], 0)}° nad obzorjem, greben v isti smeri pa sega do višine {sa.nf(D['noon']['ridge'], 0)}°. "
        f"Če bi bilo obzorje {sa.nf(sa.OFFSET_DEG)}° nižje, bi to obdobje trajalo {sa.dni(run_lo[2])}, če bi bilo {sa.nf(sa.OFFSET_DEG)}° višje, pa {sa.dni(run_hi[2])}.",
        f"Prvi dan, ko sonce znova posije, je po izračunu {dm(back)}. Takrat je nad grebenom od {hh(first_day['first'])} do {hh(first_day['last'])}, skupaj {sa.dur(first_day['sun_min'])}. "
        f"Izračun velja za izbrano točko v Solčavi ({by['solcava']['elev']}{NBSP}m). Posamezne domačije višje na pobočju imajo drugačno obzorje, zato se ta številka ne nanaša nanje.",
    ]

    vp_text = (
        f"Sosednja postaja Varpolje (IREICA7) naj bi pomagala ugotoviti, ali je senca lokalna. Za zdaj imam {vp['jutro']['n']} juter z zapisi obeh postaj, za zanesljivejšo primerjavo pa jih potrebujem {vp['min_dni']}."
        if vp.get("razsodba") is None else
        f"Primerjava s sosednjo postajo Varpolje (IREICA7), ki kaže, ali je senca lokalna, je končana. Rezultat je na strani {a('/sonce-v-dolini/', 'Sonce v dolini')}.")
    omej = [
        "<ul>"
        "<li><strong>Jasno nebo.</strong> Izračun predpostavlja, da ni oblakov. Oblačnost in jutranja megla lahko število sončnih ur zmanjšata. Meglo obravnavata strani "
        f"{a('/jutro-v-dolini/', 'Jutro v dolini')} in {a('/zima/', 'Zima')}.</li>"
        f"<li><strong>Razpon ni interval zaupanja.</strong> Model površja vključuje tudi gozd, zato obzorje ni določeno povsem natančno. Razpon ±{sa.nf(sa.OFFSET_DEG)}° je moja ocena občutljivosti.</li>"
        f"<li><strong>Meritve s postaje se ne ujemajo z izračunom.</strong> Na postaji IREICA1 se zaznani skok sončnega sevanja (to je moja hevristika, ne uradna meritev) zjutraj pojavi z mediano {r0(mj['mediana_min'])} minut "
        f"po izračunanem prvem žarku ({mj['n']} juter), zvečer pa z mediano {r0(-mv['mediana_min'])} minut pred izračunanim zadnjim žarkom ({mv['n']} večerov; stanje {pv_dates}). "
        "Vzroka ne poznam. Domnevam, da gre za senco bližnjega objekta ali drevesa ob senzorju, vendar tega nisem dokazal. Zato obzorja na podlagi te razlike ne popravljam.</li>"
        f"<li><strong>Neodvisna primerjava še ni končana.</strong> {vp_text}</li>"
        "<li><strong>Ena točka na kraj.</strong> Izračun velja za izbrano točko v kraju. Obzorje na pobočju ali ob grebenu je lahko drugačno.</li>"
        f"<li><strong>Obzorje je posnetek.</strong> Podatke o terenu sem izračunal {hz['generated'][8:10].lstrip('0')}. {hz['generated'][5:7].lstrip('0')}. {hz['generated'][:4]}. "
        "Sprememb gozda, na primer zaradi poseka ali rasti dreves, model površja ne zajame sproti.</li>"
        "</ul>",
    ]

    p6 = [
        "V orodju " + a("/sonce-v-dolini/", "Sonce v dolini") + " izberite svoj kraj in dan. Orodje prikazuje prvi in zadnji žarek, število sončnih ur ter dneve brez sonca za vseh sedem krajev. "
        "Koliko sonca je v dolini dejansko posijalo glede na dolžino dneva in oblačnost, sem poleti analiziral v članku " + a("/blog/koliko-sonca-smo-dejansko-ujeli-v-zgornji-savinjski-dolini-t-0722.html", "Koliko sonca smo dejansko ujeli v Zgornji Savinjski dolini ta teden") + ".",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave do tega članka. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]

    title = f"Najkrajši dan: na Rečici {sa.dur(rec['min'])} sonca, v Solčavi nič".replace(NBSP, " ")
    assert len(title) <= 60, (len(title), title)
    desc = (f"Koledar pravi {cal} sonca, dolina ga dobi manj: na Rečici {sa.dur(rec['min'])}, v Lučah {sa.dur(luc['min'])}, v Solčavi nič. "
            "Izračun za jasno nebo in animacija.").replace(NBSP, " ")
    assert len(desc) <= 160, (len(desc), desc)

    sections = [
        {"label": "01 — odgovor", "heading": f"Na Rečici {sa.dur(rec['min'])} sonca, v Solčavi nič", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — animacija", "heading": "Kako hribi zakrijejo sonce: 44 sekund", "id": "animacija", "paragraphs": p2},
        {"label": "03 — vzrok", "heading": "Zakaj ga zakrije že nizek hrib", "id": "vzrok", "paragraphs": p3},
        {"label": "04 — Solčava", "heading": f"V Solčavi sonca ni {sa.dni(run[2])}", "id": "solcava", "paragraphs": p4},
        {"label": "05 — omejitve", "heading": "Česa izračun ne pove?", "id": "omejitve", "paragraphs": omej},
        {"label": "06 — praktično", "heading": "Kdaj sonce pride do vas?", "id": "prakticno", "paragraphs": p6},
    ]
    lead = nbsp(lead)
    for sec in sections:
        sec["paragraphs"] = [x if ("<svg" in x or "<script" in x or "<figure" in x or "<table" in x or "<div" in x or "vs-note" in x) else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["sonce", "solsticij", "december", "dolina", "obzorje", "Solčava", "Luče"],
        "section_label": "Sonce v dolini", "og_photo": "sonce-v-dolini-1221", "og_accent_hex": "#fbbf24",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Položaj sonca: algoritem NOAA/Meeus. Obzorje: Copernicus DEM GLO-30 (© DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, "
                         "na voljo prek Evropske komisije), izračun v data/horizons.json. Preverjanje s postajo: IREICA1 (data/sonce-preverjanje.json) in IREICA7, Varpolje (data/sonce-varpolje.json). "
                         "Izračun velja za jasno nebo in ni meritev ali vremenska napoved."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<(script|svg|style|video).*?</\1>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|h4|figcaption|li|p|div|b|tr|table|figure|ol|ul)[^>]*>", "\n", h)
        h = re.sub(r"</t[dh]>", " | ", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace("&shy;", "").replace("&lt;", "<").replace(NBSP, " ").replace("⁠", "")
        h = re.sub(r"[ \t]+\n", "\n", h)
        return re.sub(r"\n{3,}", "\n\n", h).strip()
    out = [article["title"], "", "META OPIS: " + article["meta_description"], "", "UVOD", clean(article["lead"]), ""]
    for s in article["sections"]:
        out += [f'{s["label"].upper()} -- {s["heading"]}', ""]
        for p in s["paragraphs"]:
            c = clean(p)
            if c:
                out += [c, ""]
    out += ["VIRI", clean(article["sources_note"])]
    return "\n".join(out) + "\n"


def main():
    pub = DEFAULT_DATE
    if "--date" in sys.argv:
        pub = sys.argv[sys.argv.index("--date") + 1]
    dry, wire, force = "--dry-run" in sys.argv, "--wire" in sys.argv, "--force" in sys.argv
    article = build_article()
    if "--text" in sys.argv:
        open(TEXT_OUT, "w", encoding="utf-8").write(plain_text(article))
        print("✓ besedilo za lekturo:", os.path.relpath(TEXT_OUT, ROOT))
    if dry:
        print(plain_text(article))
        return
    path = os.path.join(ROOT, "blog", f"{SLUG}.html")
    if os.path.exists(path) and not force:
        print(f"blog/{SLUG}.html že obstaja -- brez ponovne objave (--force za prepis).")
        return
    import generate_forecast_test_post as ftp
    day = datetime.date.fromisoformat(pub)
    now_utc = datetime.datetime(day.year, day.month, day.day, 6, 0, tzinfo=datetime.timezone.utc)
    ftp.TODAY = day.isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, day.year, day.month, now_utc, slug=SLUG, back=("/blog/", "← Vsi članki"),
        og_title="Najkrajši dan:\nsonce v dolini", meta_note="izračun",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html ({round(len(html) / 1024)} kB)")
    if wire or "--og" in sys.argv:
        try:
            from generate_og_images import make_og
            make_og({"slug": slug, **og_meta})
            print(f"✓ OG slika: og/{slug}.jpg")
        except Exception as e:  # noqa: BLE001
            print(f"⚠ OG slika preskočena: {e}")
    if wire:
        from generate_monthly_post import wire_all
        wire_all(entry, entry["url"])
        print("✓ blog.json, blog/index.html, sitemap.xml, blog/rss.xml, teme in sorodni članki osveženi.")


if __name__ == "__main__":
    main()
