#!/usr/bin/env python3
"""
tools/generate_poplave_savinja_post.py -- »Ali bo Savinja poplavila? Napoved za 18.–21. decembra« (18. 12. 2026).

Ročni podatkovni članek. Vse številke so iz posnetka data/poplave-savinja-1218.json (zbrano 18. 12. 2026 zvečer:
pretoki in pragovi ARSO prek workerja /arso-water, padavinska mreža 0,1° iz /modeli-karta.json, točkovne napovedi
za Rečico, višina snežne odeje ARSO, primerjava s septembrom 2026). Strukturo zgodbe varujejo assert-i: če se
podatki posnetka spremenijo, generator pade -- besedilo je treba prenoviti, ne zaobiti asserta.

Članek je posnetek na dan objave. NI uradna napoved: ocena poplavne nevarnosti je moja presoja iz padavinskih
napovedi in trenutnih pretokov, lastnega hidrološkega modela ni. Notranjih meritev članek ne uporablja (CLAUDE.md).

Usage:
    python3 tools/generate_poplave_savinja_post.py [--dry-run] [--text] [--wire] [--force]
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE as BASE_STYLE, num, fig, tiles  # noqa: E402  (skupni pomočniki, ne podvojeni)

STYLE = BASE_STYLE.replace("</style>", ".sg-m{fill:var(--muted)}.sg-i{fill:var(--text)}"
    ".tn-wrap{overflow-x:auto;margin:.2rem 0 .6rem}.tn-tbl{border-collapse:collapse;width:100%;min-width:420px;font-size:.9rem;font-variant-numeric:tabular-nums}"
    ".tn-tbl th,.tn-tbl td{padding:.45rem .6rem;border-bottom:1px solid var(--card-border);text-align:right;color:var(--text)}"
    ".tn-tbl th:first-child,.tn-tbl td:first-child{text-align:left}.tn-tbl th{font-weight:600;color:var(--muted);font-size:.8rem}</style>")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "poplave-savinja-1218.json")
SLUG = "poplave-savinja-napoved-18-21-december-1218"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-poplave-savinja.txt")
NBSP = " "
LINK = 'style="color:var(--blue)"'
# barve iz preverjene palete semaforja (isti kot v člankih o snegu)
MODELS = [("icon_d2", "ICON-D2", "#3987e5"), ("icon_eu", "ICON-EU", "#9085e9"), ("claef", "C-LAEF", "#199e70"), ("ifs", "ECMWF IFS", "#d55181")]


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def ext(href, text):
    return f'<a href="{href}" target="_blank" rel="noopener" {LINK}>{text}</a>'


def nbsp(s):
    return re.sub(r"(\d) (mm|m³/s|%|cm|m|°C)(?![\w³])", rf"\1{NBSP}\2", s)


def load():
    return json.load(open(DATA, encoding="utf-8"))


def fig_bars(D):
    areas = [("vse", "Celotno območje"), ("zgornji", "Zgornji del: Solčava, Logarska, Luče"),
             ("srednji", "Srednji del: Gornji Grad, Mozirje, Nazarje"), ("vzhod", "Vzhod: Šaleška dolina, Paka")]
    W, X0, BW, BH, GAP = 420, 4, 300, 13, 3
    top = 30
    y = top
    out = []
    mx = max(D["mreza"]["obmocja"][k][m] for k, _ in areas for m, _, _ in MODELS)
    scale = BW / mx
    label = []
    for k, name in areas:
        out.append(f'<text x="{X0}" y="{y + 11}" class="sg-i" font-size="12.5" font-weight="600">{name}</text>')
        y += 17
        for m, mname, col in MODELS:
            v = D["mreza"]["obmocja"][k][m]
            w = max(2, v * scale)
            out.append(f'<rect x="{X0}" y="{y}" width="{w:.1f}" height="{BH}" rx="2" fill="{col}"/>')
            out.append(f'<text x="{X0 + w + 5:.1f}" y="{y + 11}" class="sg-i" font-size="12">{v}</text>')
            label.append(f"{name}, {mname}: {v} mm")
            y += BH + GAP
        y += 12
    H = y
    lx = X0
    leg = []
    for _, mname, col in MODELS:
        leg.append(f'<rect x="{lx}" y="4" width="10" height="10" rx="2" fill="{col}"/><text x="{lx + 14}" y="13" class="sg-m" font-size="11.5">{mname}</text>')
        lx += 14 + 7 * len(mname) + 14
    svg = (f'<svg viewBox="0 0 {W} {H:.0f}" role="img" aria-label="Napovedana količina dežja do nedelje zvečer v mm: ' + "; ".join(label) + '" '
           f'style="width:100%;height:auto;max-width:520px;display:block">' + "".join(leg) + "".join(out) + "</svg>")
    return svg


def table_rivers(D):
    rows = []
    for p in D["reke"]["postaje"]:
        share = 100 * p["q"] / p["vv1"]
        rows.append(f'<tr><td>{p["ime"]}</td><td>{num(p["q"], 2 if p["q"] < 10 else 1)}</td><td>{p["vv1"]}</td><td>{num(share, 1)}{NBSP}%</td></tr>')
    return ('<div class="tn-wrap"><table class="tn-tbl"><thead><tr><th>Postaja</th><th>Pretok zdaj (m³/s)</th><th>1. prag ARSO (m³/s)</th><th>Delež praga</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def table_recica(D):
    days = ["2026-12-19", "2026-12-20", "2026-12-21"]
    heads = "".join(f"<th>{['sob.', 'ned.', 'pon.'][i]} {int(d[8:])}. 12.</th>" for i, d in enumerate(days))
    src = [("Open-Meteo (Rečica)", "open_meteo"), ("Model MTR (Rečica)", "mtr_live"), ("ARSO (Ljubno ob Savinji)", "arso_ljubno")]
    body = ""
    for name, k in src:
        body += f"<tr><td>{name}</td>" + "".join(f'<td>{"manj kot 1" if D["recica"][k][d] < 1 else round(D["recica"][k][d] + 0.001)}</td>' for d in days) + "</tr>"
    return f'<div class="tn-wrap"><table class="tn-tbl"><thead><tr><th>Vir</th>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def build_article(D):
    O = D["mreza"]["obmocja"]
    up = [O["zgornji"][m] for m, _, _ in MODELS]
    assert O["zgornji"]["ifs"] == min(up) == 33 and max(up) == O["zgornji"]["icon_d2"] == 126, up
    assert sorted(up)[1] == 84, up                       # C-LAEF je tretji po vrsti: »od 84 do 126 mm po treh modelih«
    assert O["srednji"]["ifs"] == 33 and O["vzhod"]["icon_d2"] <= 25
    reke = {p["ime"]: p for p in D["reke"]["postaje"]}
    naz, let = reke["Savinja – Nazarje"], reke["Savinja – Letuš I"]
    assert 100 * naz["q"] / naz["vv1"] < 3.0 and 100 * let["q"] / let["vv1"] < 3.0
    shares = [100 * p["q"] / p["vv1"] for p in D["reke"]["postaje"]]
    assert 2 <= min(shares) and max(shares) < 7, shares
    R = D["recica"]
    assert max(R["open_meteo"]["2026-12-20"], R["mtr_live"]["2026-12-20"], R["arso_ljubno"]["2026-12-20"]) < 32
    S = D["sept_2026"]
    ratio = S["recica_dan_mm"] / R["arso_ljubno"]["2026-12-20"]
    assert 2.5 < ratio < 4, ratio
    assert S["savinja_celje_m3s"] / S["celje_vv1"] < 0.4

    # december v Rečici: iz history.json (zunanja polja, brez ERA5)
    H = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    dec = [H[d] for d in sorted(H) if d.startswith("2026-12") and H[d].get("src") != "era5"]
    dec_mm = sum(x.get("precipTotal") or 0 for x in dec)
    assert len(dec) == 17 and dec_mm < 1.5, (len(dec), dec_mm)
    nov = sum(H[d].get("precipTotal") or 0 for d in H if d.startswith("2026-11") and H[d].get("src") != "era5")
    assert 140 < nov < 165, nov
    aug = 253.2   # 3.–4. 8. 2023, docs/analiza-poplave-avgust-2023.md (iz kumulativnih števcev IREICA1)

    lead = (f"Do nedelje zvečer lahko v zgornjem delu Savinjske doline pade od {sorted(up)[1]} do {max(up)} mm dežja po treh modelih, po četrtem pa le {min(up)} mm. "
            f"Savinja je zdaj pri Nazarjah na {num(naz['q'], 1)} m³/s, kar je {num(100 * naz['q'] / naz['vv1'], 1)} % prvega praga ARSO za visoke vode. "
            "Večje poplave v dolini zato ne pričakujem, hitro naraščanje potokov in zgornje Savinje pa je zelo verjetno.")

    p1 = [
        "Kratek odgovor: po moji presoji je večja poplava Savinje pri Nazarjah in Letušu v naslednjih treh dneh malo verjetna, razlitje potokov in hudournikov v zgornjem delu doline pa možno. "
        "To je ocena iz padavinskih napovedi in meritev ARSO, ne uradna napoved in ne izračun odtoka.",
        tiles([
            (f"{sorted(up)[1]}–{max(up)}", "mm", "dežja do nedelje zvečer v zgornjem delu doline po treh modelih; ECMWF IFS jih napoveduje " + str(min(up)), True),
            (num(100 * naz["q"] / naz["vv1"], 1), "%", "praga: pretok Savinje pri Nazarjah zdaj, glede na 1. prag ARSO za visoke vode", False),
            (num(dec_mm, 1), "mm", "dežja v Rečici od 1. do 17. decembra (IREICA1): reke imajo malo vode", False),
            ("ned.", "20. 12.", "dan najmočnejših padavin; do ponedeljka zjutraj dež ponehuje", True),
        ]),
        "<strong>Zelo verjetno:</strong> hitro naraščanje Savinje, Lučnice, Drete in potokov v nedeljo čez dan in zvečer, motna voda in plavje.",
        "<strong>Možno:</strong> razlitje potokov, poplavljanje kmetijskih površin in cest ob zgornji Savinji ter zemeljski plazovi, zlasti če se uresničijo bolj namočeni modeli (ICON, C-LAEF).",
        f"<strong>Ni videti:</strong> razmer iz avgusta 2023. Takrat je v Rečici v dveh dneh padlo {num(aug, 0)} mm dežja (izračunano iz števcev postaje), v nedeljo pa zdaj napovedujejo okoli 25–30 mm.",
    ]

    p2 = [
        "ARSO pravi, da bodo padavine danes na zahodu Slovenije obilne, v soboto popoldne oslabele in se v nedeljo znova okrepile. Ob močnem južnem do jugozahodnem toku dotekata zelo vlažen in vse toplejši zrak.",
        fig("Napovedan dež do nedelje zvečer, po območjih in modelih",
            fig_bars(D),
            "Kumulativa padavin od petka ob 22. uri do nedelje (ICON-D2 do 16. ure, ostali do 19. ure), povprečje celic mreže 0,1° (približno 8 × 11 km) v območju; vir: modeli ICON-D2, ICON-EU, C-LAEF in ECMWF IFS prek našega workerja. "
            "Mreža ne razloči dolin in pobočij, zato so vrednosti v gorah ocena."),
        "Razlike med modeli so velike. V zgornjem delu doline ICON-D2 napoveduje več kot 100 mm dežja v 15 urah nedelje (od 1. do 16. ure), ECMWF IFS pa v tem času okoli 22 mm. "
        "Kateri ima prav, ne vem; zato v naslovu govorim o možnosti, ne o napovedi poplave. Proti vzhodu, v Šaleško dolino, količine hitro upadejo (20–24 mm).",
        "Dež v dolini je lažje primerjati po točkovnih napovedih. Za nedeljo se vsi trije viri strinjajo v velikostnem redu, za soboto pa ARSO napoveduje več kot modela:",
        table_recica(D),
        "Količine so dnevne vsote v mm. Za ponedeljek se viri razhajajo (od manj kot 1 do 12 mm); ARSO v besedilni napovedi pravi, da bodo padavine občasne, v torek pa povečini suho. "
        "V sredo ARSO za Ljubno napoveduje dež s snegom (2 mm), nato do 28. decembra praktično suho.",
        "Vršne pretoke na zgornjih pritokih pričakujem v nedeljo popoldne in zvečer, na Savinji pri Nazarjah in Letušu nekaj ur pozneje, v noči na ponedeljek. Časovni zamik je moja ocena; arhiva pretokov, iz katerega bi ga izmeril, nimam.",
    ]

    p3 = [
        "Pretok sam po sebi ni nevaren, nevarno je, kako blizu je pragu. ARSO za vsako postajo objavlja svoje pragove visokih vod. Prvi prag je pri Solčavi 56 m³/s, pri Letušu pa 360 m³/s, ker se prispevni območji zelo razlikujeta.",
        table_rivers(D),
        "Meritve ARSO, 18. 12. ob 20.30 (Vir: Agencija Republike Slovenije za okolje). Vse postaje imajo po oznaki ARSO običajen ali mali pretok, najbližje pragu je Lučnica v Lučah (6 %).",
        f"Pred dežjem so razmere suhe: v Rečici je od 1. do 17. decembra padel {num(dec_mm, 1)} mm dežja, reke imajo malo vode. November pa je bil moker ({num(nov, 0)} mm), zato tla niso presuha. "
        "Meritve na ARSO postajah kažejo malo snega: 6 cm na Rogli (1495 m), po 2 cm na Uršlji gori in na Jezerskem, v Gornjem Gradu nič. "
        "Taljenje snega zato v dolini ne bo pomembno prispevalo, v visokogorju Kamniško-Savinjskih Alp pa meritev nimam. ARSO opozarja, da se bo meja sneženja v nedeljo prehodno dvignila nad 2000 m, torej bo deževalo tudi na morebitni sneg.",
        "Ob petkovem jutranjem hidrološkem poročilu je ARSO zapisal, da lahko v nedeljo in v noči na ponedeljek posamezne reke v Posočju, na Gorenjskem in v osrednji Sloveniji tudi poplavijo, vodnatost rek v preostali državi pa naj bi se povečala. Savinja v poročilu ni posebej omenjena.",
    ]

    p4 = [
        f"Najboljše merilo, ki ga imam, je september. Takrat je v Rečici 10. 9. padlo {num(S['recica_dan_mm'], 1)} mm dežja v enem dnevu in {num(S['recica_2dni_mm'], 1)} mm v dveh dneh, torej približno trikrat več kot zdaj napovedana nedelja. "
        f"Po poročanju {ext('https://neurje.si/po-obilnem-dezevju-so-reke-mocno-narasle/', 'Neurje.si')} (povzema ARSO) je imela Savinja naslednje jutro v Celju {S['savinja_celje_m3s']} m³/s, v Laškem {S['savinja_lasko_m3s']} m³/s in je v spodnjem toku še naraščala. "
        f"Prva praga na teh postajah sta {S['celje_vv1']} in {S['lasko_vv1']} m³/s: pretok je bil torej okoli tretjine praga.",
        "Primerjava ima omejitve. Pretokov Zgornje Savinjske doline za tisti dan v arhivu nimam, glavnina septembrskega dežja je padla na zahodu in v osrednji Sloveniji, kolikšen je bil vršni pretok v Celju, pa v viru ni napisano. "
        "Služi kot opozorilo, da se ob 85 mm v dnevu Savinja ni približala poplavnim pragom, ne kot dokaz za zgornji del doline.",
    ]

    omej = [
        "<ul>"
        "<li><strong>Odtoka ne računam.</strong> Nimam hidrološkega modela, ki bi dež pretvoril v pretok, zato ne morem povedati, ali bo Solčava dosegla prvi prag (56 m³/s). To je najbolj izpostavljeno mesto zaradi majhnega prispevnega območja in največ dežja.</li>"
        "<li><strong>Modeli se razhajajo skoraj štirikrat.</strong> Od 33 do 126 mm v zgornjem delu doline. Verjetnostnih napovedi (ansamblov) in modela GloFAS ta večer nisem mogel pridobiti, zato razpon ni izmerjen z ansamblom.</li>"
        "<li><strong>Mreža 0,1° ne vidi gora.</strong> Zgornji del doline predstavljajo samo tri celice, orografsko ojačanje padavin (hribi, ki dvignejo zrak) je v njih le približno upoštevano.</li>"
        "<li><strong>Opozorilo ARSO.</strong> Oranžno opozorilo za nedeljo (100–125 mm v 24 urah) uradno velja za severozahodno Slovenijo, za osrednjo je rumeno (25–50 mm). Naš sistem za Rečico oranžno opozorilo kaže; v katero regijo ARSO uvršča Zgornjo Savinjsko dolino, v virih nisem mogel potrditi. Poglejte na " + ext("https://meteo.arso.gov.si/met/sl/warning/", "ARSO") + ".</li>"
        "<li><strong>To ni uradno opozorilo.</strong> Za ukrepanje veljajo ARSO in URSZR.</li>"
        "</ul>",
    ]

    p6 = [
        "Spremljajte merjene pretoke na " + ext("https://www.arso.gov.si/vode/podatki/stanje_voda_samodejne.html", "straneh ARSO") + " in na naši strani " + a("/vodostaj-savinje/", "Vodostaj Savinje") + ", ki pragove vsake postaje kaže na merilu. "
        "Opozorila ARSO za dež so zbrana na " + a("/nevihte/", "strani o neurjih") + ", napoved meje sneženja pa na " + a("/zima/meja-snezenja/", "strani Meja sneženja") + ".",
        "ARSO ob obilnem dežju svetuje: iz nižjih prostorov in kleti umaknite premičnine in dragocenosti, ne poskušajte prečkati vodnega toka in spremljajte trend vodostaja. Vozila parkirajte stran od struge. V nujnem primeru pokličite 112.",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate samo z '
        'navedbo avtorja (Filip Eremita, Meteorec) in neposredno povezavo na ta članek. Za prepis ali vdelavo grafov in izračunov se '
        'predhodno dogovorite z avtorjem.</p>',
    ]

    title = "Ali bo Savinja poplavila? Napoved za 18.–21. decembra"
    assert len(title) <= 60, len(title)
    desc = (f"V zgornjem delu Savinjske doline lahko do nedelje pade {sorted(up)[1]}–{max(up)} mm dežja. Pretoki so zdaj nizki, večja poplava je malo verjetna; ocena po virih ARSO in modelih.")
    assert len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — odgovor", "heading": "Hitro naraščanje da, večja poplava malo verjetna", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — dež", "heading": "Najmočneje v nedeljo, modeli se razhajajo", "id": "dez", "paragraphs": p2},
        {"label": "03 — reke", "heading": "Reke so zdaj pri 2–6 % praga", "id": "reke", "paragraphs": p3},
        {"label": "04 — primerjava", "heading": "September: 85 mm dežja, pretok pod tretjino praga", "id": "september", "paragraphs": p4},
        {"label": "05 — omejitve", "heading": "Česa ocena ne pove?", "id": "omejitve", "paragraphs": omej},
        {"label": "06 — praktično", "heading": "Kaj lahko naredite?", "id": "prakticno", "paragraphs": p6},
    ]
    lead = nbsp(lead)
    for sec in sections:
        sec["paragraphs"] = [x if ("<svg" in x or "<table" in x or "sn-tiles" in x) else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc,
        "tags": ["poplave", "Savinja", "vodostaj", "napoved", "december"],
        "section_label": "Podatkovna analiza", "og_photo": "misty-valley", "og_accent_hex": "#93c5fd",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Viri: ARSO (meritve pretokov in pragovi visokih vod 18. 12. ob 20.30, hidrološka napoved 18. 12. ob 9. uri, besedilna napoved 18. 12. ob 17h, opozorila, "
                         "višina snežne odeje; Vir: Agencija Republike Slovenije za okolje), modeli ICON-D2, ICON-EU, C-LAEF in ECMWF IFS (mreža 0,1°, Meteorec worker), "
                         "Open-Meteo (točkovna napoved za Rečico, CC BY 4.0), model MTR (Meteorec), postaja IREICA1, Neurje.si (11. 9. 2026). "
                         "Podatki posnetka: data/poplave-savinja-1218.json."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
        h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
        h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|h4|figcaption|li|p|div|b|tr)[^>]*>", "\n", h)
        h = re.sub(r"</t[dh]>", " | ", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace("&shy;", "").replace("&lt;", "<").replace(NBSP, " ")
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
    dry, wire, force = "--dry-run" in sys.argv, "--wire" in sys.argv, "--force" in sys.argv
    article = build_article(load())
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
    today = datetime.date.today()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ftp.TODAY = today.isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, today.year, today.month, now_utc, slug=SLUG, back=("/blog/", "← Vsi članki"),
        og_title="Ali bo Savinja\npoplavila?", meta_note="podatkovna analiza",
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
