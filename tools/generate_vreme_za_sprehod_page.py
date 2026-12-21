#!/usr/bin/env python3
"""tools/generate_vreme_za_sprehod_page.py — /vreme-za-sprehod/: sprehod po Savinjski dolini (5 dni + najboljše okno po urah, 21. 12. 2026).

Stran po vzorcu »vreme za …« (day_score_common.py). Razmejitev: /vreme-za-pse/ je sprehod S PSOM (vroč asfalt, tačke), /vreme-za-kolesarje/ je kolo;
tu je PEŠ, za ljudi: dež, veter, občutena temperatura, spolzka tla (slana, žled), megla in tema. Ni zdravniški nasvet.

Poseben del: namesto navadnega urnega traku (`no_strips`) je grafikon po urah za danes in jutri (barva ure = raven, občutena temperatura, padavine,
veter, noč zasenčena, najboljše okno obrobljeno). Okno je najdaljše zaporedje ur z oceno do »dobro« (vsaj 2 uri); ločljivost je ura, zato stran ne
obljublja minut. Samo zunanja modelska napoved Open-Meteo, brez meritev postaje (notranjih tu ni in ne smejo priti).
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_score_common as D  # noqa: E402
from day_score_common import bands, esc, mean, rain_pts, storm_pts, wind_pts  # noqa: E402
import generate_seo_pages as seo  # noqa: E402

H0, H1 = 6, 21              # ure na grafikonu (isto kot urni trak drugih strani)
DARK_W = 5                  # sevanje pod tem (W/m²) = tema
FOG_RH, FOG_WIND = 97, 5    # megla: vlaga ≥ 97 % in veter < 5 km/h


def temp_pts(t):
    """Občutena temperatura za hojo: prijetno območje je približno 3–25 °C."""
    if t is None:
        return 0
    if t < -8 or t >= 33:
        return 3
    if t < -3 or t >= 29:
        return 2
    if t < 3 or t >= 25:
        return 1
    return 0


def is_icy(c, d):
    """Najhujša past za pešca: padavine pri ledišču (žled, poledica na mokrem) v jutranjih urah ali čez dan."""
    for hr in range(0, 18):
        t = c.at("temperature_2m", f"{d}T{hr:02d}:00")
        p = c.at("precipitation", f"{d}T{hr:02d}:00")
        if t is not None and p is not None and t <= 0.5 and p >= 0.1:
            return True
    return False


def fog_hours(c, d):
    n = 0
    for hr in range(7, 12):
        i = f"{d}T{hr:02d}:00"
        rh, w = c.at("relative_humidity_2m", i), c.at("wind_speed_10m", i)
        if rh is not None and w is not None and rh >= FOG_RH and w < FOG_WIND:
            n += 1
    return n


def day_fn(c, d):
    pts, det = {}, {}
    pts["dez"], det["dez"] = rain_pts(c, d, 9, 17)
    pts["nevihta"], det["nevihta"] = storm_pts(c, d, 8, 18)
    pts["veter"], det["veter"] = wind_pts(c, d, (15, 25, 35), (40, 55, 70), 9, 17)
    t = mean(c.vals("apparent_temperature", d, 10, 16))
    pts["temp"] = temp_pts(t)
    det["temp"] = f"občutena temperatura povprečno {seo.num(t, 0)} °C" if t is not None else "model ne vrača podatka"
    tm = min(c.vals("temperature_2m", d, 6, 11), default=None)
    if is_icy(c, d):
        pts["tla"], det["tla"] = 3, "padavine pri ledišču: možna poledica ali žled"
    elif tm is None:
        pts["tla"], det["tla"] = 0, "model ne vrača podatka"
    elif tm <= 0.5:
        pts["tla"], det["tla"] = 1, f"jutro najnižje {seo.num(tm, 0)} °C: slana in zmrznjena tla, senčni odseki so lahko spolzki"
    else:
        pts["tla"], det["tla"] = 0, f"jutro najnižje {seo.num(tm, 0)} °C"
    fh = fog_hours(c, d)
    pts["megla"] = 0 if fh == 0 else 1 if fh <= 2 else 2
    det["megla"] = "dopoldne verjetno megla" if fh >= 3 else "jutranja megla je možna" if fh else "brez megle"
    return pts, det


def hour_fn(c, h):
    prob = c.at("precipitation_probability", h) or 0
    pr = c.at("precipitation", h) or 0
    g = c.at("wind_speed_10m", h) or 0
    ta = c.at("apparent_temperature", h)
    t = c.at("temperature_2m", h)
    s = 3 if (prob >= 60 or pr >= 0.3) else 2 if prob >= 40 else 1 if prob >= 20 else 0
    s = max(s, 3 if g >= 40 else 2 if g >= 28 else 1 if g >= 18 else 0)
    if ta is not None:
        s = max(s, temp_pts(ta))
    if t is not None and t <= 0.5 and pr >= 0.1:
        s = 3
    if (c.at("weather_code", h) or 0) >= 95:
        s = 3
    rh = c.at("relative_humidity_2m", h)
    if rh is not None and rh >= FOG_RH and g < FOG_WIND:
        s = max(s, 1)
    sw = c.at("shortwave_radiation", h)
    if sw is not None and sw < DARK_W:
        s = max(s, 2)          # tema ni vreme, a hoja po temi je slabša: ura ne more biti v oknu za sprehod
    return s


# ── Grafikon po urah ─────────────────────────────────────────────────────────

CSS = """<style>
.wk-card{border:1px solid var(--dv-grid);border-radius:14px;padding:1rem 1.1rem;background:var(--dv-surface);margin:1rem 0 1.4rem}
.wk-card h3{margin:0 0 .15rem;font-size:1rem;color:var(--dv-ink)}
.wk-win{font-size:1.25rem;font-weight:800;color:var(--dv-ink);margin:.1rem 0 .15rem}
.wk-win.none{color:var(--dv-ink2);font-weight:600}
.wk-sub{font-size:.84rem;color:var(--dv-ink2);margin:0 0 .6rem}
.wk-svg{width:100%;height:auto;display:block}
.wk-svg text{font-family:inherit}
.wk-leg{display:flex;flex-wrap:wrap;gap:.5rem 1rem;margin-top:.5rem;font-size:.78rem;color:var(--dv-ink2)}
.wk-leg span{display:inline-flex;align-items:center;gap:.35rem}
.wk-leg i{display:inline-block;width:14px;height:8px;border-radius:2px}
</style>"""


def _series(c, iso, key):
    return [c.at(key, f"{iso}T{h:02d}:00") for h in range(H0, H1 + 1)]


def chart_svg(cfg, c, iso, label, scores, win):
    """Urni grafikon: barva stolpca = raven ure, črta = občutena temperatura, spodaj padavine in veter."""
    W, Ht = 680, 236
    L, R, T = 40, 12, 30
    n = H1 - H0 + 1
    cw = (W - L - R) / n
    app = _series(c, iso, "apparent_temperature")
    prc = _series(c, iso, "precipitation")
    wnd = _series(c, iso, "wind_speed_10m")
    sw = _series(c, iso, "shortwave_radiation")
    tv = [v for v in app if v is not None]
    tlo, thi = (min(tv) - 1, max(tv) + 1) if tv else (0, 10)
    if thi - tlo < 6:
        mid = (thi + tlo) / 2
        tlo, thi = mid - 3, mid + 3
    y_top, y_bot = T + 22, T + 92        # pas temperature
    def ty(v):
        return y_bot - (v - tlo) / (thi - tlo) * (y_bot - y_top)
    out = [f'<svg class="wk-svg" viewBox="0 0 {W} {Ht}" role="img" aria-label="{esc(label)}: ura za uro raven pogojev za sprehod, '
           f'občutena temperatura, padavine in veter">']
    # barve ur
    for k, (hr, sc) in enumerate(scores):
        x = L + k * cw
        col = f"var(--l-{sc})" if sc is not None else "var(--dv-grid)"
        out.append(f'<rect x="{x + 1:.1f}" y="{T}" width="{cw - 2:.1f}" height="{Ht - T - 28}" rx="5" fill="{col}" opacity=".17"/>')
        if sw[k] is not None and sw[k] < DARK_W:
            out.append(f'<rect x="{x + 1:.1f}" y="{T}" width="{cw - 2:.1f}" height="{Ht - T - 28}" rx="5" fill="#0b1220" opacity=".42"/>')
        out.append(f'<rect x="{x + 1:.1f}" y="{T}" width="{cw - 2:.1f}" height="5" rx="2.5" fill="{col}"/>')
    # temperatura
    pts = [(L + (k + .5) * cw, ty(v)) for k, v in enumerate(app) if v is not None]
    if len(pts) >= 2:
        out.append('<polyline fill="none" stroke="var(--g-2)" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" points="'
                   + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
    for k, v in enumerate(app):
        if v is None:
            continue
        x, y = L + (k + .5) * cw, ty(v)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="var(--dv-surface)" stroke="var(--g-2)" stroke-width="2"/>')
        if (H0 + k) % 3 == 0:
            out.append(f'<text x="{x:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--dv-ink)">{seo.num(v, 0)}°</text>')
    # padavine (stolpci, 3 mm = polna višina)
    base, hmax = T + 134, 30
    out.append(f'<line x1="{L}" y1="{base}" x2="{W - R}" y2="{base}" stroke="var(--dv-grid)"/>')
    for k, v in enumerate(prc):
        if v is None or v <= 0:
            continue
        h = max(2.5, min(v, 3) / 3 * hmax)
        out.append(f'<rect x="{L + k * cw + cw * .22:.1f}" y="{base - h:.1f}" width="{cw * .56:.1f}" height="{h:.1f}" rx="2" fill="var(--g-1)"/>')
    out.append(f'<text x="{L - 6}" y="{base - 4}" text-anchor="end" font-size="9" fill="var(--dv-ink2)">dež</text>')
    # veter
    wy = T + 156
    out.append(f'<text x="{L - 6}" y="{wy + 3}" text-anchor="end" font-size="9" fill="var(--dv-ink2)">veter</text>')
    for k, v in enumerate(wnd):
        if v is None or (H0 + k) % 3:
            continue
        out.append(f'<text x="{L + (k + .5) * cw:.1f}" y="{wy + 3}" text-anchor="middle" font-size="10" fill="var(--dv-ink2)">{seo.num(v, 0)}</text>')
    # ure
    for k in range(n):
        hr = H0 + k
        if hr % 3 == 0:
            out.append(f'<text x="{L + (k + .5) * cw:.1f}" y="{Ht - 8}" text-anchor="middle" font-size="10.5" fill="var(--dv-ink2)">{hr}.00</text>')
    # najboljše okno
    if win:
        x0 = L + (win[0] - H0) * cw
        x1 = L + (win[1] - H0 + 1) * cw
        out.append(f'<rect x="{x0:.1f}" y="{T - 2}" width="{x1 - x0:.1f}" height="{Ht - T - 24}" rx="8" fill="none" stroke="var(--dv-ink)" stroke-width="2.2"/>')
        out.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{T - 9}" text-anchor="middle" font-size="11.5" font-weight="800" fill="var(--dv-ink)">'
                   f'{esc(D.fmt_hours(*win))}</text>')
    out.append("</svg>")
    return "".join(out)


def window_facts(c, iso, win):
    hrs = range(win[0], win[1] + 1)
    ta = [c.at("apparent_temperature", f"{iso}T{h:02d}:00") for h in hrs]
    ta = [v for v in ta if v is not None]
    wd = [c.at("wind_speed_10m", f"{iso}T{h:02d}:00") for h in hrs]
    wd = [v for v in wd if v is not None]
    pr = sum(c.at("precipitation", f"{iso}T{h:02d}:00") or 0 for h in hrs)
    bits = []
    if ta:
        bits.append(f"občutena temperatura {seo.num(min(ta), 0)} do {seo.num(max(ta), 0)} °C" if round(min(ta)) != round(max(ta))
                    else f"občutena temperatura {seo.num(ta[0], 0)} °C")
    if wd:
        bits.append(f"veter do {seo.num(max(wd), 0)} km/h")
    bits.append("brez padavin" if pr < 0.05 else f"padavine {seo.num(pr, 1)} mm")
    return ", ".join(bits)


def sections(cfg, c, days, today):
    cards = []
    for off, label in ((0, "Danes"), (1, "Jutri")):
        d = today + datetime.timedelta(days=off)
        iso = d.isoformat()
        scores = D.hour_scores(cfg, c, iso, H0, H1)
        win = D.best_window(scores)
        title = f"{label}, {d.day}. {d.month}."
        if win:
            head = f'<div class="wk-win">{esc(cfg["window_label"])}: {esc(D.fmt_hours(*win))}</div>'
            sub = esc(window_facts(c, iso, win).capitalize() + ".")
        else:
            head = f'<div class="wk-win none">{esc(cfg["window_none"])}</div>'
            sub = "Nobena zaporedna dvouri ni v razredu »odlično« ali »dobro«; če morate ven, izberite najsvetlejši del dneva in počasi."
        cards.append(f'  <div class="wk-card"><h3>{esc(title)}</h3>{head}<p class="wk-sub">{sub}</p>'
                     f'{chart_svg(cfg, c, iso, label, scores, win)}</div>')
    legend = ('<div class="wk-leg"><span><i style="background:var(--l-0)"></i>odlično</span><span><i style="background:var(--l-1)"></i>dobro</span>'
              '<span><i style="background:var(--l-2)"></i>zahtevno</span><span><i style="background:var(--l-3)"></i>neprimerno</span>'
              '<span><i style="background:var(--g-2)"></i>občutena temperatura</span><span><i style="background:var(--g-1)"></i>padavine</span>'
              '<span><i style="background:#0b1220;opacity:.6"></i>tema</span><span>veter v km/h · stolpec padavin do 3 mm na uro</span></div>')
    html = (CSS + '\n  <h2>Najboljše okno za sprehod</h2>\n'
            '  <p class="archive-intro">Okno je najdaljše zaporedje ur (vsaj dveh), ki so »odlične« ali »dobre«. Ločljivost je ura: stran ne trdi, '
            'da je prava minuta ob 11.20. Zasenčeni stolpci so ure po sončnem zahodu in pred vzhodom.</p>\n'
            + "\n".join(cards) + "\n  " + legend)
    return {"after_hero": html}


CFG = {
    "url": "/vreme-za-sprehod/", "slug": "vreme-za-sprehod", "crumb": "Vreme za sprehod",
    "short": "Vreme za sprehod",
    "title": "Vreme za sprehod: najboljša ura za pot",
    "h1": "Vreme za sprehod: kdaj je najlepše iti ven",
    "meta": "Dež, veter, občutena temperatura, spolzka tla in megla",
    "kicker": "Sprehod danes · Zgornja Savinjska dolina",
    "levels": ["odlično", "dobro", "zahtevno", "neprimerno"],
    "advice": [
        "Odličen dan za pot na prostem.",
        "Dober dan; oblecite se po občutni temperaturi.",
        "Zahtevno; izberite najboljše okno spodaj, krajšo pot ali drug dan.",
        "Neprimerno za daljši sprehod; počakajte na boljše okno ali izberite drug dan.",
    ],
    "th": (2, 4, 7), "day_fn": day_fn, "hour_fn": hour_fn, "no_strips": True, "sections": sections,
    "groups": [("Padavine", "Padavine in nevihte", ["dez", "nevihta"]), ("Veter", "Veter", ["veter"]),
               ("Temperatura", "Temperatura in tla", ["temp", "tla"]), ("Vidljivost", "Vidljivost", ["megla"])],
    "group_icons": ["b", "a", "d", "c"],
    "factors": [
        ("dez", "Dež", "Moker sprehod je hitro neprijeten, mokra tla so spolzka."),
        ("nevihta", "Nevihta", "Strela in veje, ki padajo, so nevarne; nevihta je takoj izrazita ovira."),
        ("veter", "Veter", "Pri 25 km/h in več je hoja po odprtem neprijetna, sunki nad 55 km/h so nevarni v gozdu."),
        ("temp", "Občutena temperatura", "Prijetno območje za hojo je približno 3–25 °C; mraz in vročina skrajšata smiselno pot."),
        ("tla", "Spolzka tla", "Padavine pri ledišču dajo poledico ali žled; slana naredi senčne odseke in mostove spolzke."),
        ("megla", "Megla", "Ob gosti megli je slabša vidljivost, zlasti na poteh ob cesti."),
    ],
    "rules": [
        ("Dež (9.–17. ure)", "verjetnost 20 / 40 / 60 % ali ≥ 0,5 mm = 3", "najvišja verjetnost in vsota"),
        ("Nevihta", "napovedana = 3", "koda vremena ≥ 95"),
        ("Veter", "15 / 25 / 35 km/h; sunki 40 / 55 / 70 km/h", "povprečje in sunki"),
        ("Občutena temperatura", "pod 3 ali nad 25 = 1, pod −3 ali nad 29 = 2, pod −8 ali nad 33 = 3", "povprečje 10.–16. ure"),
        ("Spolzka tla", "najnižja do 0,5 °C = 1; padavine pri ≤ 0,5 °C = 3", "najnižja 6.–11. ure; padavine do 18. ure"),
        ("Megla", "1–2 uri = 1, 3 ali več = 2", "vlaga ≥ 97 % in veter pod 5 km/h, 7.–11. ura"),
    ],
    "method_intro": ("Ocena sešteje točke šestih dejavnikov (0–3 na dejavnik, manj je bolje). Raven: do 1 točke odlično, 2–3 dobro, 4–6 zahtevno, "
                     "7 ali več neprimerno; izrazit dejavnik (3 točke) da vsaj »zahtevno«. Pri urah velja še tema: ura brez dnevne svetlobe je najmanj »zahtevna«, zato najboljše okno vedno leži v svetlem delu dneva. Pragovi so naša splošna ocena in niso prilagojeni vaši kondiciji, obutvi ali poti."),
    "limits": ["<strong>Terenske razlike:</strong> v ozki dolini veter in mraz sledita terenu; hladen zrak se zbira na dnu doline, na pobočjih in grebenih je lahko drugače.",
               "<strong>Gozdne poti</strong> so po dežju in ob odjugi blatne tudi takrat, ko model dežja za ta dan ne napove."],
    "intro_q": "Kdaj je dobro iti na sprehod po Savinjski dolini?",
    "intro_a": "Najboljši so suhi dnevi z blagim vetrom in občuteno temperaturo med približno 3 in 25 °C; dež, poledica, močan veter in megla sprehod otežijo.",
    "disclaimer_lead": "Ocena je pripomoček, ne varnostna garancija.",
    "disclaimer": "Za gorske poti upoštevajte še uradne napovedi in opozorila ARSO ter svojo izkušnjo. Za sprehod s psom je posebna stran.",
    "window_label": "Najboljše okno za sprehod", "window_none": "Danes ni dobrega okna za sprehod.",
    "strip_title": "Okno za sprehod po urah", "strip_intro": "Ocena po urah od 6.00 do 22.00.",
    "faq": [
        ("Kaj je »najboljše okno«?", "Najdaljše zaporedje vsaj dveh ur, ko so pogoji »odlični« ali »dobri«. Ločljivost je ura, ker je tolikšna tudi modelska napoved."),
        ("Zakaj stran ocenjuje tudi spolzka tla?", "Najnevarnejše za pešca je dež ali sneg pri ledišču in slana na senčnih odsekih; zato to šteje več kot nekaj stopinj manj ali več."),
        ("Ali je ura po sončnem zahodu slabša?", "Da, zasenčene ure imajo najmanj oceno »zahtevno«, zato ne pridejo v najboljše okno. Pogoji so lahko sicer mirni, a hoja po temi je slabše vidna in manj varna."),
        ("Kakšna je razlika od strani za sprehod s psom?", "Tu je poudarek na človeku (občutena temperatura, poledica, megla); pri psu štejejo še vroč asfalt in tačke, zato je ločena stran."),
        ("Ali ocena velja za gore?", "Ne. Podatki so za dno doline. Za višine glejte stran Vreme v gorah."),
    ],
    "links": [("/vreme-recica-ob-savinji/", "Vreme Rečica ob Savinji →"), ("/vreme-za-pse/", "Sprehod s psom →"),
              ("/vreme-za-kolesarje/", "Vreme za kolesarje →"), ("/vreme-v-gorah/", "Vreme v gorah →"),
              ("https://www.arso.gov.si/", "ARSO")],
    "desc": lambda lvl: f"Sprehod po Savinjski dolini danes: {lvl}. Dež, veter, občutena temperatura, spolzka tla in megla za 5 dni ter najboljše okno po urah.",
}

if __name__ == "__main__":
    D.main(CFG)
