#!/usr/bin/env python3
"""
tools/generate_fen_sneg_post.py -- »Kako fen vpliva na sneg na Rečici« (2. 1. 2027).

Ročni podatkovni članek, ne del nobenega workflowa. Vse številke računa iz posnetka data/fen-sneg-0102.json (opis virov je v polju `opis`:
IREICA1 in ARSO, višinski veter ERA5 1,5° do 10. 1. 2023 in ICON-EU od 3. 12. 2023) in ročnih meritev snega data/snegofili-recica.json.
Trditve varujejo assert-i: če se podatki zamenjajo in trditev ne drži, prenovi besedilo, asserta ne zaobidi.

  --wire (blog.json, sitemap ..., OG slika) | --force (prepis; vedno skupaj z --wire, ker wire_all() doda okvir strani in sorodne članke) | --text (besedilo za lekturo)
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import num, fig, tiles, legend  # noqa: E402
from generate_jug_ogrel_dolino_post import STYLE, a, nbsp, plain_text  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "fen-sneg-0102.json")
ROCNO = os.path.join(ROOT, "data", "snegofili-recica.json")
SLUG = "fen-in-sneg-na-recici-0102"
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-fen-sneg.txt")
C_REC, C_GG, C_BRN = "#d95926", "#3987e5", "#9085e9"
JUG = "J-JZ (150-250)"
T = datetime.datetime.fromisoformat


def svg(w, h, aria, body):
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{aria}" font-family="Inter,sans-serif" xmlns="http://www.w3.org/2000/svg">{"".join(body)}</svg>'


def txt(x, y, s, cls="jz-m", size=13, anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" class="{cls}"{extra}>{s}</text>'


def fig_temp(rec, gg, brn):
    x0, x1, y0, y1 = 34, 450, 34, 214
    t0, t1 = T("2027-01-01T12:00"), T("2027-01-02T18:00")
    X = lambda t: x0 + (x1 - x0) * (t - t0).total_seconds() / (t1 - t0).total_seconds()
    Y = lambda v: y1 - (v + 1) / 9 * (y1 - y0)
    o = []
    xo = X(T("2027-01-02T09:00"))
    o.append(f'<rect x="{X(T("2027-01-01T20:00")):.1f}" y="{y0}" width="{xo - X(T("2027-01-01T20:00")):.1f}" height="{y1 - y0}" fill="{C_REC}" fill-opacity=".10"/>')
    o.append(txt((X(T("2027-01-01T20:00")) + xo) / 2, y0 - 8, "južni veter", anchor="middle"))
    o.append(txt((xo + x1) / 2, y0 - 8, "obrat vetra", anchor="middle"))
    for v in (0, 2, 4, 6, 8):
        o.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" class="jz-g" stroke-width="{2 if v == 0 else 1}"/>')
        o.append(txt(x0 - 6, Y(v) + 4, str(v), anchor="end"))
    for t, lab in (("2027-01-01T12:00", "12"), ("2027-01-01T18:00", "18"), ("2027-01-02T00:00", "0"), ("2027-01-02T06:00", "6"), ("2027-01-02T12:00", "12"), ("2027-01-02T18:00", "18")):
        o.append(txt(X(T(t)), y1 + 17, lab, size=12, anchor="middle"))
    o.append(txt(X(T("2027-01-01T18:00")), y1 + 34, "petek, 1. 1.", size=12, anchor="middle"))
    o.append(txt(X(T("2027-01-02T09:00")), y1 + 34, "sobota, 2. 1.", size=12, anchor="middle"))
    for s, c, dash in ((brn, C_BRN, "2 4"), (gg, C_GG, "7 4"), (rec, C_REC, "")):
        p = " ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v in s if t0 <= t <= t1)
        o.append(f'<polyline points="{p}" fill="none" stroke="{c}" stroke-width="2.5" stroke-linejoin="round"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
    return svg(460, 252, "Temperatura na Rečici, v Gornjem Gradu in na letališču Brnik od 1. januarja ob 12. uri do 2. januarja ob 18. uri", o)


def fig_rain(rows):
    """rows: (kraj, mm med južnim vetrom, mm po obratu)"""
    o, y = [], 18
    k = 230 / 32
    for n, j, ob in rows:
        cls = "jz-k"
        o.append(txt(4, y + 16, n, cls, 14, extra=' font-weight="700"' if n == "Rečica" else ""))
        for v, c, dy in ((j, C_REC, 0), (ob, C_GG, 17)):
            o.append(f'<rect x="158" y="{y + dy}" width="{v * k:.1f}" height="14" rx="3" fill="{c}"/>')
            o.append(txt(158 + v * k + 6, y + dy + 12, num(v), "jz-k", 13))
        y += 46
    return svg(460, y, "Padavine med južnim vetrom in po obratu vetra po krajih", o)


def build_article():
    D = json.load(open(DATA, encoding="utf-8"))
    P = D["dogodek"]["postaje"]

    # ── senca padavin ──
    ev = D["dogodki"]
    r = lambda q: sum(e["recica_mm"] for e in q) / sum(e["gornji_grad_mm"] for e in q)
    ju, se = [e for e in ev if e["v850"] >= 2], [e for e in ev if e["v850"] <= -2]
    pj, ps = round(100 * r(ju)), round(100 * r(se))
    assert (len(ju), len(se), pj, ps) == (32, 41, 69, 86) and D["p_senca"] < .01, (len(ju), len(se), pj, ps, D["p_senca"])
    topli = [round(100 * r([e for e in q if e["t_recica"] > 4])) for q in (ju, se)]
    assert topli == [70, 88], topli

    # ── padavine in sneg ob južnem toku ──
    W = D["mokri_dnevi"]
    js = [w for w in W if w["razred"] == JUG]
    s = lambda q, k: sum(w["sneg"][k] or 0 for w in q)
    dmm = round(100 * sum(w["mm"] for w in js) / sum(w["mm"] for w in W))
    dsn = round(100 * s(js, "GG") / s(W, "GG"))
    assert (len(W), len(js), dmm, dsn, s(js, "Gom")) == (267, 84, 39, 10, 0) and s(W, "Gom") > 150, (len(W), len(js), dmm, dsn)

    # ── hladno dno ──
    tt = lambda c: [x[2] for x in D["t_minus_t850"] if x[1] == c]
    dj, ds = (sum(q) / len(q) for q in (tt(JUG), tt("S (300-60)")))
    assert (round(dj, 1), round(ds, 1)) == (3.7, 5.6), (dj, ds)
    bl = [w for w in W if -1 <= w["t850"] < 1]
    lj, ls = [w for w in bl if w["v850"] >= 2], [w for w in bl if w["v850"] <= -2]
    luce = [sum((w["sneg"]["Luce"] or 0) >= 1 for w in q) for q in (lj, ls)]
    assert (luce, len(lj), len(ls)) == ([6, 2], 19, 22), (luce, len(lj), len(ls))
    dec = next(w for w in W if w["d"] == "2020-12-29")["sneg"]
    assert (dec["Luce"], dec["GG"], dec["Gom"]) == (18, 16, 0)

    # ── dogodek 1.–2. 1. ──
    R = {x["do"]: x for x in D["dogodek"]["recica"]}
    r_j = round(R["2027-01-01T23:59"]["rr"] - R["2027-01-01T20:59"]["rr"] + R["2027-01-02T08:59"]["rr"], 1)
    r_o = round(R["2027-01-02T15:59"]["rr"] - R["2027-01-02T08:59"]["rr"], 1)
    gg, kb, ve = P["Gornji Grad"], P["Kamniška Bistrica"], P["Velenje"]
    assert (r_j, r_o) == (9.1, 23.1) and (gg["rr_jug"], gg["rr_obrat"], kb["rr_jug"], ve["rr_jug"]) == (21.6, 22.3, 29.4, 4.9), (r_j, r_o)
    at = lambda n, t: P[n]["ure"][t]
    r20, b20, u20 = R["2027-01-01T19:59"], at("Letališče Brnik", "2027-01-01T20:00"), at("Uršlja gora", "2027-01-01T20:00")
    assert (r20["t"], r20["rh"], b20["t"], b20["rh"], round(u20["ff"])) == (5.5, 79.5, 1, 98, 57) and 200 <= u20["dd"] <= 250, (r20, b20, u20)
    l19 = at("Logarska dolina", "2027-01-01T19:00")
    assert (l19["t"], l19["rh"]) == (4.4, 41)
    r13, r18 = R["2027-01-02T12:59"]["t"], R["2027-01-02T17:59"]["t"]
    assert (r13, r18) == (5.6, 0.1) and at("Gornji Grad", "2027-01-02T16:00")["t"] == .4 and R["2027-01-02T15:59"]["t"] == 2.7 and R["2027-01-02T16:59"]["t"] == .4
    assert at("Lisca", "2027-01-02T16:00")["dd"] < 60 and at("Uršlja gora", "2027-01-02T16:00")["dd"] < 60
    sn = {n: P[n]["sneg_1730"] for n in ("Gornji Grad", "Radegunda", "Logarska dolina")}
    assert sn == {"Gornji Grad": 4, "Radegunda": 8, "Logarska dolina": 17}, sn
    roc = {m["cas"]: m["cm"] for m in json.load(open(ROCNO, encoding="utf-8"))["meritve"]}
    assert roc["2027-01-02T16:23:00Z"] == 5

    ser = lambda n: sorted((T(k), v["t"]) for k, v in P[n]["ure"].items() if v["t"] is not None)
    rec_s = sorted((T(k) - datetime.timedelta(minutes=29), v["t"]) for k, v in R.items())   # urno povprečje sodi v sredino ure
    rows = [(n, P[n]["rr_jug"], P[n]["rr_obrat"]) for n in ("Kamniška Bistrica", "Gornji Grad", "Radegunda")] + [("Rečica", r_j, r_o), ("Velenje", ve["rr_jug"], ve["rr_obrat"])]

    N = D["severni_tok"]
    sev, vsi = round(100 * N["mokrih"] / N["n"]), round(100 * N["vsi_mokrih"] / N["vsi"])
    assert (sev, vsi, N["n"]) == (22, 23, 101), (sev, vsi)

    lead = (f"V noči na soboto je v Kamniški Bistrici padlo {num(kb['rr_jug'])} mm padavin, na Rečici pa le okoli {r_j:.0f} mm. Pihal je južni veter in bilo je okoli 6 °C. "
            "Ko se je veter čez dan obrnil, se je dolina ohladila in začelo je snežiti.")
    p1 = [
        "<strong>Kratek odgovor: južni fen sneg na Rečici praviloma zavira.</strong> Prinese manj padavin in toplejši zrak, zato navadno dežuje. "
        "Izjema so dnevi, ko na dnu doline obstane hladen zrak. Takrat lahko sneži tudi ob južnem vetru.",
        f"Fen je veter, ki se na zavetrni strani gora spušča in pri tem segreje ter osuši ({a('/slovar/fen/', 'več v slovarju')}). "
        "Ob jugu in jugozahodniku je za nas taka pregrada predvsem Menina. Primerjal sem meritve od novembra do aprila v letih 2019–2026 z vetrom na višini okoli 1500 m.",
        tiles([(f"{pj} %", "", "padavin Gornjega Grada dobi Rečica ob južnem toku.", False),
               (f"{ps} %", "", "padavin Gornjega Grada dobi Rečica ob severnem toku.", False),
               (f"{dsn} %", "", f"novega snega v Gornjem Gradu je padlo ob južnem toku, čeprav takrat pade {dmm} % padavin.", False)]),
    ]
    p2 = [
        f"V petek ob 20. uri je bilo na Rečici {num(r20['t'])} °C, na letališču Brnik, ki leži na skoraj enaki višini, pa {num(b20['t'])} °C. "
        f"Zrak je bil pri nas bolj suh: vlaga je bila okoli {r20['rh']:.0f} %, na Brniku {b20['rh']:.0f} %. Na Uršlji gori je takrat pihal jugozahodnik s hitrostjo {u20['ff']:.0f} km/h. "
        "To razumem kot šibek južni fen.",
        fig("Temperatura med fenom in po obratu vetra (°C)",
            legend([("Rečica", C_REC, ""), ("Gornji Grad (črtkano)", C_GG, ""), ("letališče Brnik (pikčasto)", C_BRN, "")]) + fig_temp(rec_s, ser("Gornji Grad"), ser("Letališče Brnik")),
            "Rečica: urna povprečja postaje IREICA1. Gornji Grad in Brnik: meritve ob polni uri (vir: Agencija Republike Slovenije za okolje). Obarvano je obdobje najizrazitejšega južnega vetra."),
        f"Med 21. uro in sobotnim jutrom ob 9. uri je Rečica dobila približno {num(r_j)} mm, Gornji Grad {num(gg['rr_jug'])} mm. Nato je jug popustil, na Lisci in Uršlji gori pa se je veter čez dan obrnil na severovzhod. "
        f"Do 16. ure je na Rečici padlo {num(r_o)} mm in v Gornjem Gradu {num(gg['rr_obrat'])} mm. <strong>Padavinska senca je izginila.</strong>",
        fig("Padavine med jugom in po obratu (mm)",
            legend([("petek 21.00 – sobota 9.00, južni veter", C_REC, ""), ("sobota 9.00–16.00, po obratu", C_GG, "")]) + fig_rain(rows),
            "Približno od zahoda proti vzhodu. Rečica: postaja IREICA1, drugi kraji: ARSO (vir: Agencija Republike Slovenije za okolje). Pozneje Rečice ne primerjam, ker neogrevan dežemer snega ne izmeri sproti."),
        f"Med 13. in 18. uro se je Rečica ohladila s {num(r13)} na {num(r18)} °C. Gornji Grad je bil pri 0,4 °C že ob 16. uri, Rečica približno uro pozneje. "
        f"Ob 17.23 sem na Rečici ročno izmeril 5 cm snega. Ob 17.30 je bilo v Gornjem Gradu {sn['Gornji Grad']:.0f} cm, na Radegundi {sn['Radegunda']:.0f} cm in v Logarski dolini {sn['Logarska dolina']:.0f} cm. "
        "Ko južnega vetra ni več, Rečica pri snegu torej ne zaostaja nujno.",
    ]
    p3 = [
        f"<strong>Manj padavin.</strong> V {len(ju)} dogodkih z južno komponento vetra je Rečica dobila {pj} % padavin Gornjega Grada, v {len(se)} dogodkih s severno pa {ps} %. "
        f"Razlika verjetno ni naključna (p = {num(D['p_senca'], 3)}). Podobna je tudi, če upoštevam samo toplejše dogodke: {topli[0]} proti {topli[1]} %. Najverjetnejša razlaga je zavetrje Menine.",
        "Pojav ni nov. Že klimatolog Danilo Furlan je pisal, da je padavinski pas na zavetrni strani gorovja zaradi »fenizacije« ožji (" + a("https://ojs.zrc-sazu.si/ags/article/download/14667/12581/44307", "Padavine v Sloveniji") + ").",
        f"<strong>Topel zrak.</strong> Ob vetru z juga do jugozahoda je v Gornjem Gradu padlo {dmm} % padavin, a le {dsn} % novega snega. V Gomilskem v spodnjem delu Savinjske doline v teh dneh niso zabeležili niti centimetra novega snega.",
    ]
    p4 = [
        f"Topel veter pogosto teče nad hladnim zrakom v dolini. Ob južnem toku je bila Rečica v mokrih dneh povprečno le {num(dj)} °C toplejša od zraka na 1500 m, ob severnem pa {num(ds)} °C.",
        f"To se pozna pri snegu. Kadar je bilo na 1500 m med –1 in 1 °C, je v Lučah snežilo v {luce[0]} od {len(lj)} dni z južnim tokom in v {luce[1]} od {len(ls)} dni s severnim. Primerov je malo, zato je to namig, ne dokaz.",
        f"Lep primer je odčitek 29. decembra 2020: v Lučah {dec['Luce']:.0f} cm novega snega, v Gornjem Gradu {dec['GG']:.0f} cm, v Gomilskem nič.",
        "Pomaga tudi taljenje snežink. Zanj se porablja toplota, zato močne padavine dolino ohlajajo in mejo sneženja spuščajo. "
        "Če veter stalno dovaja topel zrak, " + a("https://doi.org/10.1256/qj.05.158", "ohlajanje ne uspe") + ". Zaprte doline so za tak pojav " + a("https://doi.org/10.1007/s11629-020-6237-6", "bolj dovzetne") + ", kar sta na primeru Julijskih Alp opisala Danijela Strle in Matej Ogrin.",
    ]
    p5 = [
        "Ob severnem vetru se zrak spušča čez Karavanke in Kamniško-Savinjske Alpe. ARSO karavanški fen opisuje kot " + a("https://meteo.arso.gov.si/uploads/probase/www/climate/text/sl/weather_events/karavanski-fen_16feb12.pdf", "padajoč in sunkovit veter") + ", ki v Ljubljanski kotlini praviloma prinese lepo vreme.",
        f"Pri nas močan severni tok ni vedno suh. Vsaj 2 mm padavin je v Gornjem Gradu padlo v {sev} % takih dni, v vseh dneh skupaj pa v {vsi} %. Po sneženju lahko suh in vetroven zrak sneg hitreje pobere, vendar tega nisem meril.",
    ]
    p6 = [
        "<ul><li><strong>Jug ali jugozahodnik na Uršlji gori in Lisci:</strong> na Rečici pričakujte manj padavin kot v Gornjem Gradu in večinoma dež.</li>"
        "<li><strong>Obrat na sever ali vzhod, ko še močno pada:</strong> to je najboljša priložnost za sneg.</li>"
        f"<li><strong>Suh zrak pred padavinami:</strong> del ohladitve prinese že izhlapevanje. V Logarski dolini je bilo v petek ob 19. uri {num(l19['t'])} °C in {l19['rh']:.0f} % vlage. Po mojem izračunu bi izhlapevanje tak zrak lahko ohladilo na približno 0 °C.</li>"
        "<li><strong>Hladno in mirno jutro pred jugom:</strong> na začetku lahko sneži, prej v zgornjih dolinah kot na Rečici.</li></ul>",
        "Spremljate lahko " + a("/zima/meja-snezenja/", "mejo sneženja v dolini") + ", za nocojšnje sneženje pa preberite " + a("/blog/koliko-snega-do-nedelje-1231.html", "napoved snega do nedelje") + ".",
    ]
    p7 = [
        "<ul><li><strong>Snega na Rečici ne merimo samodejno.</strong> Ročnih meritev je malo, zato za pretekle zime sklepam po Gornjem Gradu, Lučah in Gomilskem.</li>"
        "<li><strong>Dežemer ni ogrevan</strong> in ob snegu kaže premalo. Razlika med jugom in severom je zato lahko v resnici še večja.</li>"
        "<li><strong>Dneve sem razvrstil po vetru na višini.</strong> Vsak južni tok ni fen, ki bi segel do tal.</li>"
        "<li><strong>Višinski veter je iz modelov</strong> (ERA5 in ICON-EU), ne iz meritev nad dolino. Za večino leta 2023 podatkov nimam.</li>"
        "<li><strong>Podatki za 1. in 2. januar so začasni.</strong> Sneženje ob pisanju članka še traja.</li></ul>",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave na ta članek. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]
    title = "Kako fen vpliva na sneg na Rečici"
    desc = f"Ob južnem vetru dobi Rečica {pj} % padavin Gornjega Grada in večinoma dež. Kaj pokažejo zime 2019–2026 in obrat vetra 2. januarja 2027."
    assert len(title) <= 60 and len(desc) <= 160, len(desc)
    sections = [
        {"label": "01 — odgovor", "heading": "Jug navadno prinese dež, ne snega", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — ta vikend", "heading": "Ko je jug popustil, je začelo snežiti", "id": "dogodek", "paragraphs": p2},
        {"label": "03 — zakaj", "heading": "Fen vzame del padavin in ogreje zrak", "id": "zakaj", "paragraphs": p3},
        {"label": "04 — izjema", "heading": "Zakaj včasih kljub jugu sneži?", "id": "izjema", "paragraphs": p4},
        {"label": "05 — severni fen", "heading": "Kaj pa severni veter?", "id": "severni", "paragraphs": p5},
        {"label": "06 — napoved", "heading": "Na kaj bodite pozorni pri napovedi snega?", "id": "napoved", "paragraphs": p6},
        {"label": "07 — omejitve", "heading": "Česa podatki ne povedo?", "id": "omejitve", "paragraphs": p7},
    ]
    for sec in sections:
        sec["paragraphs"] = [x if "<svg" in x else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": title, "meta_description": desc, "tags": ["sneg", "fen", "veter", "jug", "padavine", "januar"],
        "section_label": "Analiza", "og_photo": "menina-veter-1118", "og_accent_hex": "#60a5fa",
        "lead": nbsp(lead), "sections": sections, "callout": None,
        "sources_note": ("Viri: meritve postaje IREICA1 in ročne meritve snega na Rečici; meritve padavin, snega, temperature in vetra ARSO (vir: Agencija Republike Slovenije za okolje); "
                         "višinski veter ERA5 (Copernicus/ECMWF, prek WeatherBench2) in ICON-EU (DWD, prek Open-Meteo, CC BY 4.0). Podatki za članek: data/fen-sneg-0102.json."),
    }


def main():
    art = build_article()
    if "--text" in sys.argv:
        open(TEXT_OUT, "w", encoding="utf-8").write(plain_text(art))
        return
    path = os.path.join(ROOT, "blog", f"{SLUG}.html")
    if os.path.exists(path) and "--force" not in sys.argv:
        print(f"blog/{SLUG}.html že obstaja (--force za prepis).")
        return
    assert "--wire" in sys.argv, "brez --wire stran nima okvira (test_blog_okvir.py pade)"
    import generate_forecast_test_post as ftp
    today = datetime.date.today()
    ftp.TODAY = today.isoformat()
    slug, html, entry, og = ftp.build_html(art, today.year, today.month, datetime.datetime.now(datetime.timezone.utc), slug=SLUG, back=("/blog/", "← Vsi članki"),
                                           og_title="Kako fen vpliva\nna sneg na Rečici", meta_note="analiza", nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{art["lead"]}</p>'
    assert html.count(lead) == 1
    open(path, "w", encoding="utf-8").write(html.replace(lead, STYLE + "\n" + lead, 1))
    from generate_og_images import make_og
    make_og({"slug": slug, **og})
    from generate_monthly_post import wire_all
    wire_all(entry, entry["url"])
    print("✓", slug)


if __name__ == "__main__":
    main()
