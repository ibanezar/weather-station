#!/usr/bin/env python3
"""
tools/generate_ursidi_post.py -- »Ursidi: vrh ob 23.00, luna pa sveti do 7.20« (noč 22. → 23. 12. 2026).

Ročni podatkovni članek, ne del nobenega workflowa. Vse številke so izračunane iz iste kode kot animacija (tools/ursidi_animacija.py):
  - radiant in ZHR: IMO, koledar 2026 (217°, +76°, ZHR 10, vrh 22. 12. ob 22 h UT) -- vtipkano v ursidi_animacija.py z navedbo vira,
  - višine radianta in lune, osvetljenost: tools/nebo_efemeride.py (skrajšana Meeusova teorija; test proti IMO v test_ursidi_animacija.py),
  - sonce: tools/sonce_horizont.py (astronomska noč = sonce pod −18°),
  - obzorje: data/horizons.json (Copernicus DEM, isto kot /sonce-v-dolini/); z njim izračunam, kdaj luno v Rečici zakrije hrib.
Članek je izračun in ponazoritev, ne meritev in ne napoved števila utrinkov. Oblačnosti ne vsebuje (spreminja se): napoti na /nebo-nocoj/.
Notranjih meritev ne uporablja.

Datum objave: `--date YYYY-MM-DD` (privzeto 22. 12. 2026). Brez `--wire` članek NI v blog.json (samo datoteka za pregled).

Usage:
    python3 tools/generate_ursidi_post.py --dry-run          # besedilo na zaslon
    python3 tools/generate_ursidi_post.py --text             # besedilo za lekturo (docs/)
    python3 tools/generate_ursidi_post.py [--date D] [--wire] [--force] [--og]
"""
import datetime
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE as BASE_STYLE  # noqa: E402  (skupni slog člankov, ne podvojen)
import nebo_efemeride as ne  # noqa: E402
import sonce_horizont as sh  # noqa: E402
import ursidi_animacija as ua  # noqa: E402  (animirana razlaga; isti izračun za članek in video)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "ursidi-luna-radiant-1222"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-ursidi.txt")
NBSP = " "
LINK = 'style="color:var(--blue)"'
DEFAULT_DATE = "2026-12-22"
DIRS = ["S", "SV", "V", "JV", "J", "JZ", "Z", "SZ"]

STYLE = BASE_STYLE.replace("</style>", ".ur-tw{overflow-x:auto;margin:1.2rem 0}.ur-tbl{border-collapse:collapse;width:100%;min-width:32rem;font-size:.92rem}"
                           ".ur-tbl th,.ur-tbl td{padding:.5rem .6rem;border-bottom:1px solid var(--card-border);text-align:right;white-space:nowrap}"
                           ".ur-tbl th:first-child,.ur-tbl td:first-child{text-align:left}.ur-tbl small{color:var(--muted);font-weight:400}"
                           ".ur-tbl tr.ur-pk td,.ur-tbl tr.ur-pk th{background:rgba(251,146,60,.10)}"
                           "</style>")


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def nbsp(s):
    s = re.sub(r"(\d) (°C|%|mm|cm|m\b|km/h|hPa|W/m²|min|h\b)", lambda m: m.group(1) + NBSP + m.group(2), s)
    return re.sub(r"–(?=\d)", "–⁠", s)


def r0(x):
    return ua.nf(x, 0)       # isto zaokroževanje kot v animaciji (da se številke v članku in videu ujemajo)


def compass(az):
    return DIRS[int((az % 360 + 22.5) // 45) % 8]


def compass_name(az):
    return {"S": "sever", "SV": "severovzhod", "V": "vzhod", "JV": "jugovzhod", "J": "jug", "JZ": "jugozahod", "Z": "zahod", "SZ": "severozahod"}[compass(az)]


def sky_state(sun_alt):
    if sun_alt <= -18:
        return "astronomska noč"
    if sun_alt <= -12:
        return "astronomski mrak"
    if sun_alt <= -6:
        return "nautični mrak"
    if sun_alt <= 0:
        return "civilni mrak"
    return "dan"


def hills_extra(D):
    """Minute (1-minutni korak od 18.00): kdaj je luna zakrita s hribom v Rečici (središče diska pod DEM-obzorjem v azimutu lune)
    in koliko minut astronomske noči je brez lune (ravno obzorje proti z DEM-obzorjem)."""
    hz = sh.load_horizons()
    rec = next(p for p in hz["places"] if p["id"] == "recica")
    t0 = datetime.datetime(ua.DAY.year, ua.DAY.month, ua.DAY.day, ua.START_H, tzinfo=ua.TZ)
    unix = np.array([t0.timestamp() + 60.0 * k for k in range(ua.SPAN_MIN + 1)])
    m_alt, m_az, _, _ = ne.moon_state(unix, rec["lat"], rec["lon"])
    s_alt, _ = sh.sun_position(rec["lat"], rec["lon"], unix)
    hor = sh.horizon_at(rec["horizon"], m_az)
    up_flat = m_alt > ne.RISE_DEG
    hidden = m_alt < hor
    dark = s_alt < -18
    first_hidden = next((i for i in range(120, len(hidden)) if hidden[i]), None)
    assert first_hidden is not None and up_flat[first_hidden], "luna naj bi bila ob zakritju še nad ravnim obzorjem"
    return {"dark_flat": int((dark & ~up_flat).sum()), "dark_hills": int((dark & (~up_flat | hidden)).sum()),
            "hidden_from": first_hidden, "hor_at_hidden": float(hor[first_hidden]), "az_at_hidden": float(m_az[first_hidden]),
            "H_north_max": max(D["H"])}


def table(D):
    rows = []
    for m in (0, 120, 300, 480, 660, 780, 840):
        i = m // D["step"]
        ra, ma, maz, sa = D["raAlt"][i], D["moonAlt"][i], D["moonAz"][i], D["sunAlt"][i]
        up = ma > ne.RISE_DEG
        moon_txt = f"{r0(ma)}° <small>{compass(maz)}</small>" if up else "pod obzorjem"
        rate = ua.ZHR * math.sin(math.radians(ra))
        pk = ' class="ur-pk"' if m == D["peakMin"] + 0 or abs(m - D["peakMin"]) < 5 else ""
        rows.append(f'<tr{pk}><th scope="row">{ua.clock(m)}</th><td>{r0(ra)}°</td><td>{moon_txt}</td><td>{r0(rate)}</td><td>{sky_state(sa)}</td></tr>')
    return ('<div class="ur-tw"><table class="ur-tbl"><caption class="sr-only" style="position:absolute;left:-9999px">Radiant, luna in nebo v noči z 22. na 23. december</caption>'
            '<thead><tr><th scope="col">Ura</th><th scope="col">Radiant</th><th scope="col">Luna</th><th scope="col">Idealno na uro</th><th scope="col">Nebo</th></tr></thead>'
            "<tbody>" + "".join(rows) + "</tbody></table></div>")


def build_article():
    D = ua.build_data()
    X = hills_extra(D)
    k = int(round(D["ill"] * 100))
    wp, wd = D["win"]["peak"], D["win"]["dawn"]
    moon_set = D["scenes"][1]["result"].split("ob ")[1].split(",")[0]
    dawn = ua.clock(D["dark"][-1][1])
    dusk = ua.clock(D["dark"][0][0])
    ra_lo, ra_hi = min(D["raAlt"]), D["raAlt"][-1]
    ra_start = D["raAlt"][0]
    az_n = [((z + 180) % 360) - 180 for z in D["raAz"]]
    # razdalja radianta od Kochaba
    kochab = next(s for s in ua.STARS if s[0] == "Kochab")
    cosd = (math.sin(math.radians(kochab[2])) * math.sin(math.radians(ua.DEC_RAD))
            + math.cos(math.radians(kochab[2])) * math.cos(math.radians(ua.DEC_RAD)) * math.cos(math.radians(kochab[1] - ua.RA_RAD)))
    sep = math.degrees(math.acos(max(-1, min(1, cosd))))
    assert sep < 4 and ra_lo > 30 and min(az_n) > -20 and max(az_n) < 40, (sep, ra_lo, min(az_n), max(az_n))
    hidden_clock = ua.clock(X["hidden_from"])
    assert X["hidden_from"] < D["dark"][-1][1] and X["dark_hills"] > X["dark_flat"] == 0, X       # luno zakrije hrib pred zoro
    i23, i05 = D["peakMin"] // D["step"], 660 // D["step"]
    moon_az23 = D["moonAz"][i23]

    lead = (f"Po podatkih IMO bodo Ursidi dosegli vrhunec v torek, 22. decembra, ob 22.00 po univerzalnem času (UT), kar je ob 23.00 po našem času. Ob idealnih opazovalnih razmerah bi lahko videli do {D['zhr']} utrinkov na uro, "
            f"vendar bo luna {k}-odstotno osvetljena. Nad ravnim obzorjem bo do {moon_set}, v Rečici pa jo bo hrib zakril okoli {hidden_clock}. Po mojem izračunu bo zato ugodnejši čas za opazovanje pred zoro, ko bo radiant višje, luna pa že nizko.")

    p1 = [
        f"Kratek odgovor: Ursidi so šibek meteorski roj, letos pa jih bo motila luna, ki bo svetila skoraj vso noč. Ob 23.00 bo radiant {r0(wp['ra'])}° visoko, luna pa {r0(wp['moon'])}°. "
        f"Ob 5.00 bo radiant že {r0(wd['ra'])}° visoko, luna pa le še {r0(wd['moon'])}°.",
        "Spodnja tabela prikazuje, kako se razmere spreminjajo čez noč. Idealna frekvenca je izračunana kot ZHR × sin(višina radianta). Gre za poenostavljen izračun, ki ne upošteva lune, svetlobnega onesnaženja in mejne magnitude. "
        "To ni napoved dejanskega števila vidnih utrinkov.",
        table(D),
        "IMO navaja, da opazovalci običajno vidijo od 5 do 10 Ursidov na uro, občasno pa se pojavijo tudi izbruhi z več kot 25 utrinki na uro. Takšnih izbruhov ni mogoče napovedati, mesečina pa opazovalne razmere poslabša.",
    ]

    p2 = [
        "Animacija prikazuje pogled proti severu iz Rečice. Vodoravno je prikazana smer neba, navpično pa višina nad obzorjem. Temna silhueta prikazuje obzorje, kot ga vidi opazovalec z dna doline. "
        "Najprej pokažem, kako se poti utrinkov nazaj stekajo v radiantu, nato se nebo zavrti okoli Severnice. Grafikon pod pogledom prikazuje višino radianta in lune čez noč, črtkana črta v njem pa višino hriba v smeri lune. "
        "Nazadnje primerjam razmere ob vrhuncu roja in uro pred zoro ter pokažem, kdaj luno zakrije hrib.",
        ua.inline_html(D),
    ]

    p3 = [
        f"Radiant je točka na nebu, iz katere se zdi, da se utrinki razletijo. Pri Ursidih leži v ozvezdju Malega voza, približno {r0(sep)}° od zvezde Kochab (po podatkih IMO ima koordinati 217° in +76°). "
        "Utrinki se lahko pojavijo kjer koli na nebu. Če njihove poti podaljšamo nazaj, se stikajo v radiantu.",
        f"Radiant ne zaide. V noči, ki jo obravnavam, se nad Rečico dvigne s {r0(ra_start)}° ob 18.00 na {r0(ra_hi)}° ob {ua.clock(D['span'])}. Ves čas je na severnem delu neba (azimut se giblje med {r0(-min(az_n))}° zahodno in {r0(max(az_n))}° vzhodno od severa). "
        "Zvečer je zato nizko nad severnim obzorjem, proti jutru pa precej višje.",
    ]

    p4 = [
        f"Po mojem izračunu bo luna {k}-odstotno osvetljena. Ob 23.00 bo {r0(wp['moon'])}° visoko na južnem nebu (azimut {r0(moon_az23)}°), ob 5.00 pa {r0(wd['moon'])}° visoko (smer: {compass_name(D['moonAz'][i05])}). "
        f"Nad ravnim obzorjem bo do {moon_set}. IMO v koledarju ob vrhuncu roja navaja 96-odstotno osvetljenost. Razloga za razliko ne poznam.",
        f"V Rečici bo luno prej zakril hrib. V smeri lune je obzorje visoko okoli {r0(X['hor_at_hidden'])}°, zato bo luna za hribom izginila okoli {hidden_clock}. "
        f"Astronomska noč se konča ob {dawn}, zato bo po izračunu na voljo približno {ua.dur(X['dark_hills'])} temnega neba brez lune. Na ravnem obzorju takega obdobja ne bi bilo.",
        "IMO opozarja, da luna opazovanje opazno moti, dokler je nad obzorjem, vendar je svetlejše utrinke še vedno mogoče videti.",
    ]

    p5 = [
        "Napovedi oblačnosti v tem članku ni, saj se razmere spreminjajo. Na strani " + a("/nebo-nocoj/", "Nebo nocoj") + " je prikazana napoved Open-Meteo za Rečico (povprečna oblačnost med 20. in 5. uro) ter naslednji meteorski roj. "
        "Tam lahko vklopite tudi obvestilo na telefon o vrhuncu roja. Obvestilo pride zvečer, in sicer le, kadar napovedana nočna oblačnost ni velika (pod 70 %).",
    ]

    omej = [
        "<ul>"
        "<li><strong>Čas vrha je negotov.</strong> IMO navaja vrhunec 22. decembra ob 22.00 UT, EarthSky ocenjuje čas na 20.59 UT, WhatTheStar pa na 22.03 UT. Navedeni časi se torej razlikujejo za približno eno uro.</li>"
        "<li><strong>Luna je izračun.</strong> Uporabil sem skrajšano Meeusovo teorijo (napaka okoli 0,3°). Osvetljenost in čas zahoda sta zato približna. Preverjanje primerja izračunane vrednosti ob ščipu in mlaju s podatki IMO.</li>"
        f"<li><strong>Hrib in ravno obzorje.</strong> Čas zahoda lune ob {moon_set} velja za ravno obzorje. V Rečici bo luno hrib zakril prej, vendar je ta čas moja ocena na podlagi modela terena (Copernicus DEM, ki vključuje tudi gozd).</li>"
        "<li><strong>Utrinki v animaciji so naključni.</strong> Število prikazanih utrinkov ni napoved. Njihova svetlost je izbrana glede na porazdelitev roja (populacijski indeks 2,8), svetlost neba in lune pa je ponazorjena.</li>"
        "<li><strong>Položaji zvezd.</strong> Koordinate zvezd Malega in Velikega voza ter Kasiopeje sem vnesel po spominu (odstopanje okoli 0,1°). Namenjene so ponazoritvi. Šibkejše zvezde v ozadju so naključne, Rimska cesta je narisana vzdolž galaktične ravnine brez podrobnosti, drevesa na obzorju pa so okras. Črta obzorja je iz modela terena.</li>"
        "<li><strong>Oblačnost ni vključena.</strong> Če je nebo oblačno, utrinkov ni mogoče videti, ne glede na položaj radianta in lune.</li>"
        "</ul>",
    ]

    p7 = [
        "Napoved oblačnosti za nocoj in možnost vklopa obvestila na telefon najdete na strani " + a("/nebo-nocoj/", "Nebo nocoj") + ".",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave do tega članka. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]

    title = "Ursidi 22. 12.: vrh ob 23.00, luna pa skoraj do zore"
    assert len(title) <= 60, (len(title), title)
    desc = (f"Ursidi 22. decembra: do {D['zhr']} utrinkov na uro, a luna je {k}-odstotno osvetljena. Radiant, luna in nebo v Rečici od 18.00 do 8.00, animacija in izračun.")
    assert len(desc) <= 160, (len(desc), desc)
    sections = [
        {"label": "01 — odgovor", "heading": "Ugodneje bo pred zoro, ko luna že zahaja", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — animacija", "heading": "Noč v 44 sekundah: radiant se dviga, luna zahaja", "id": "animacija", "paragraphs": p2},
        {"label": "03 — radiant", "heading": "Radiant je v Malem vozu, blizu Kochaba", "id": "radiant", "paragraphs": p3},
        {"label": "04 — luna", "heading": f"Luna je {k} % osvetljena, hrib jo zakrije okoli {hidden_clock}", "id": "luna", "paragraphs": p4},
        {"label": "05 — oblačnost", "heading": "Preverite nebo za nocoj", "id": "oblacnost", "paragraphs": p5},
        {"label": "06 — omejitve", "heading": "Česa izračun ne pove?", "id": "omejitve", "paragraphs": omej},
        {"label": "07 — praktično", "heading": "Kje najdete napoved?", "id": "prakticno", "paragraphs": p7},
    ]
    lead = nbsp(lead)
    for sec in sections:
        sec["paragraphs"] = [x if ("<svg" in x or "<script" in x or "<figure" in x or "<table" in x or "<div" in x or "vs-note" in x or x.startswith("<ul")) else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["Ursidi", "utrinki", "luna", "radiant", "december", "nebo"],
        "section_label": "Nebo nocoj", "og_photo": "ursidi-1222", "og_accent_hex": "#fb923c",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Meteorski roj: Mednarodna meteorska organizacija (IMO), Meteor Shower Calendar 2026 (radiant 217°, +76°, ZHR 10, vrhunec 22. 12. ob 22.00 UT, lunine faze). "
                         "Čas vrhunca po drugih virih: EarthSky, WhatTheStar. Luna: skrajšana Meeusova teorija (Astronomical Algorithms, pogl. 47); sonce: NOAA/Meeus; "
                         "obzorje: Copernicus DEM GLO-30 (© DLR e.V. 2010–2014 in © Airbus Defence and Space GmbH 2014–2018, na voljo prek Evropske komisije). "
                         "Izračun in ponazoritev veljata za jasno nebo ter nista meritev ali napoved števila utrinkov."),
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
        og_title="Ursidi 22. 12.:\nluna in radiant", meta_note="izračun",
        nav_label="Nebo nocoj", nav_href="/nebo-nocoj/")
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
