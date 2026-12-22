#!/usr/bin/env python3
"""
tools/inject_forecast.py — Pre-render the forecast into static, crawlable HTML
on /vreme-recica-ob-savinji/ and, since 27. 8. 2026, the six vreme-* village
pages that have their own real coordinates (NEARBY_TOWNS in
tools/generate_seo_pages.py — Mozirje, Nazarje, Ljubno ob Savinji, Gornji
Grad, Luče, Solčava).

Zakaj: »vreme rečica ob savinji po urah« (42 prikazov, poz. 10,0) in »… 14 dni«
(20 prikazov, poz. 9,1) sta poizvedbi, na kateri je stran doslej odgovarjala
samo z besedilom »napoved je na naslovni strani«. Napovedi na strani ni bilo, in
tisto, česar na strani ni, ne more rangirati. Skupaj s krovno poizvedbo
(~1 950 prikazov na poz. ~9,5) je to največja neizkoriščena lokalna vrzel.
Enak razlog velja za vaška imena v poizvedbah ("vreme mozirje", "vreme nazarje"
…) — te strani so doslej obiskovalca (in iskalnik) pošiljale nazaj na naslovno.

Dva bloka med markerji na vsaki strani:
  WX-FC7   — 7-dnevna napoved (tabela)
  WX-FCH   — napoved po urah za naslednjih ~24 ur (tabela)

Postaja (Rečica ob Savinji) dobi svoj MTR stolpec — svoj model, naučen na
meritvah te postaje (glej build_fc7_station). Vaške strani ga NE dobijo: MTR
popravlja pristranskost te postaje, ne bi bilo pošteno trditi enako natančnost
za kraj nekaj km stran, ki ga model sploh ne pozna (isto načelo kot povsod v
repozitoriju — "IREICA1 ostaja edina referenca"). Vaške strani zato dobijo
čisto Open-Meteo napoved za SVOJE koordinate — to je resnična, ne izpeljana
vrednost, in se razlikuje stran od strani.

Koordinate vasi so podvojene iz NEARBY_TOWNS v tools/generate_seo_pages.py, ne
uvožene — ta modul že uvaža inject_forecast (za daylabel/num/markerje), uvoz v
obratno smer bi naredil krožno odvisnost. Če se koordinate kraja kdaj
spremenijo, popravi na obeh mestih.

Ob nedosegljivem API-ju skript za posamezno stran pusti obstoječo vsebino pri
miru (raje malo stara napoved kot prazna stran); manjkajoči markerji na
posamezni strani javijo napako za TO stran in ne ustavijo ostalih — isti vzorec
kot TARGETS v tools/inject_current_weather.py.

Wired into:
  .github/workflows/prerender-current.yml (urno) — PATHS v tistem workflowu
  mora vsebovati vse ciljne strani, sicer se napoved lokalno posodobi, a nikoli
  ne commita (ista napaka kot pri novosti.json, glej CLAUDE.md).

Usage:
  python3 tools/inject_forecast.py [--dry-run]
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_blocks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATION_PAGE = os.path.join(ROOT, "vreme-recica-ob-savinji", "index.html")
MOS = os.path.join(ROOT, "napoved-modela.json")
# Pregled doline (poizvedba »vreme savinjska«): napoved za koordinate postaje, a brez
# MTR stolpca in z drugim naslovom, da dve strani ne kažeta iste tabele pod istim imenom.
HUB_PAGE = os.path.join(ROOT, "vreme-zgornja-savinjska-dolina", "index.html")
HUB_NAME = "Zgornja Savinjska dolina"

LAT, LON = 46.325779, 14.921137  # IREICA1

# (slug, ime kraja v imenovalniku, lat, lon) — glej opombo o podvojitvi zgoraj.
# Premori po neuspelem poskusu (s): 1. poskus, nato 3 s, nato 10 s, po tretjem brez premora.
FETCH_RETRY_WAITS_S = (3, 10, 0)
INTER_TOWN_PAUSE_S = 1.5

TOWNS = [
    ("vreme-mozirje", "Mozirje", 46.338050, 14.957203),
    ("vreme-nazarje", "Nazarje", 46.320208, 14.953128),
    ("vreme-ljubno-ob-savinji", "Ljubno ob Savinji", 46.349700, 14.834347),
    ("vreme-gornji-grad", "Gornji Grad", 46.296042, 14.807663),
    ("vreme-luce", "Luče", 46.356461, 14.743625),
    ("vreme-solcava", "Solčava", 46.420125, 14.691811),
    # Kampi: lastne koordinate (podvojitev CAMP_MENINA_LAT/LON in VALLEY_CAMPS v
    # generate_seo_pages.py -- ista opomba kot zgoraj).
    ("vreme-kamp-menina", "Kamp Menina", 46.3119, 14.9085),
    ("vreme-forest-camping-mozirje", "Forest Camping Mozirje", 46.330360, 14.992459),
    ("vreme-glamping-savinja", "Glamping Savinja", 46.339006, 14.848857),
    ("vreme-herbal-glamping-ljubno", "Herbal Glamping Resort Ljubno", 46.3713, 14.8424),
    # Logarska dolina: LOGARSKA_LAT/LON v generate_seo_pages.py (podvojitev). Napoved je Open-Meteo za
    # koordinate doline (modelska), stran sama pove, da postaje tam ni.
    ("vreme-logarska-dolina", "Logarska dolina", 46.419924, 14.645536),
]

# Kraji v primerjavi (WX-CMP) z nadmorsko višino. Podvojitev NEARBY_TOWNS/ELEV iz
# generate_seo_pages.py (ta uvaža ta modul); usklajenost preverja test_town_pages.py.
STATION_SLUG = "vreme-recica-ob-savinji"
STATION_ELEV = 366
CMP_ELEV = {"vreme-mozirje": 340, "vreme-nazarje": 387, "vreme-ljubno-ob-savinji": 434,
            "vreme-gornji-grad": 431, "vreme-luce": 522, "vreme-solcava": 644}

FC7_START = "<!-- WX-FC7:START (auto: tools/inject_forecast.py) -->"
FC7_END = "<!-- WX-FC7:END -->"
FCH_START = "<!-- WX-FCH:START (auto: tools/inject_forecast.py) -->"
FCH_END = "<!-- WX-FCH:END -->"

DAYS_SHORT = ["pon.", "tor.", "sre.", "čet.", "pet.", "sob.", "ned."]
MES_ABBR = {1: "jan.", 2: "feb.", 3: "mar.", 4: "apr.", 5: "maj", 6: "jun.",
            7: "jul.", 8: "avg.", 9: "sep.", 10: "okt.", 11: "nov.", 12: "dec."}


def num(x, d=1):
    if x is None:
        return "—"
    return f"{x:.{d}f}".replace(".", ",")


def daylabel(iso):
    d = datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{DAYS_SHORT[d.weekday()]} {d.day}. {MES_ABBR[d.month]}"


def fetch_open_meteo(lat=LAT, lon=LON, elevation=None):
    """7 dni dnevne napovedi + urna napoved za dano koordinato. None ob napaki."""
    params = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "daily": ("temperature_2m_max,temperature_2m_min,precipitation_sum,"
                  "precipitation_probability_max,wind_speed_10m_max"),
        "hourly": "temperature_2m,precipitation,precipitation_probability,wind_speed_10m,snowfall",
        "timezone": "Europe/Ljubljana",
        "forecast_days": 7,
        **({"elevation": elevation} if elevation is not None else {}),
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    # 14. 11. 2026: en sam poskus je pri prehodni napaki (SSL handshake timeout, 429) pustil 10 krajevnih strani
    # na rezervnem besedilu »napoved se osveži vsako uro«, ker jih je generate-seo-pages.yml tik prej prepisal.
    # Zato do 3 poskusov s premorom; po izčrpanih ostane stara napoved (kot prej).
    err = None
    for attempt, wait in enumerate(FETCH_RETRY_WAITS_S, start=1):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e
            if wait:
                time.sleep(wait)
    print(f"Open-Meteo ni dosegljiv za {lat},{lon} ({err}) — napoved ostane nespremenjena.",
          file=sys.stderr)
    return None


def load_mos():
    """MTR napoved po datumih + prikazno ime različice. ({}, None) če je ni."""
    try:
        d = json.load(open(MOS, encoding="utf-8"))
    except Exception:
        return {}, None
    by_date = {x["date"]: x for x in d.get("days", []) if x.get("date")}
    ver = d.get("model_version")
    label = f"MTR v{ver.split('.')[0]}" if ver else "MTR"
    return by_date, label


def _svg_esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Grafa (temperatura + padavine) sta statičen SVG, izrisan tu v Pythonu ob
# vsakem urnem teku — ista utemeljitev kot v generate_vodostaj_page.py in
# ostalih: podatki so že tu, stran se tako ali tako prepiše vsako uro, JS-graf
# bi bil brez JS prazen na strani, ki je namenoma JS-neodvisna (crawlable, glej
# docstring na vrhu datoteke). Ker ta skript samo vbrizga BODY med markerja in
# ne ureja <head>, graf uporablja izključno CSS spremenljivke, ki jih blog.css
# že postavi globalno (--muted, --cyan …) — brez lastnega <style> bloka.
def temp_chart_svg(days, tmax, tmin, mos=None):
    n = len(days)
    if n < 2:
        return ""
    W, H = 640, 190
    pad_l, pad_r, pad_t, pad_b = 28, 14, 16, 24
    plot_w, plot_h = W - pad_l - pad_r, H - pad_t - pad_b
    vals = [v for v in tmax + tmin if v is not None]
    if mos:
        vals += [v for m in mos if m for v in (m.get("tmax"), m.get("tmin")) if v is not None]
    lo, hi = min(vals), max(vals)
    span = hi - lo or 1
    lo -= span * 0.1
    hi += span * 0.15

    def x(i):
        return pad_l + plot_w * (i / (n - 1))

    def y(v):
        return pad_t + plot_h * (1 - (v - lo) / (hi - lo))

    parts = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block" preserveAspectRatio="xMidYMid meet">']
    for f in (0, .5, 1):
        v = lo + (hi - lo) * f
        parts.append(f'<line x1="{pad_l}" y1="{y(v):.1f}" x2="{W - pad_r}" y2="{y(v):.1f}" stroke="rgba(255,255,255,.08)"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{y(v) + 3:.1f}" text-anchor="end" font-size="9" fill="var(--muted)">{round(v)}°</text>')

    def series(vals_i, color, label_fmt):
        pts = [(i, v) for i, v in enumerate(vals_i) if v is not None]
        if len(pts) < 2:
            return
        poly = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in pts)
        parts.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.2" '
                     f'stroke-linecap="round" stroke-linejoin="round"/>')
        for i, v in pts:
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="2.6" fill="{color}"/>')
            parts.append(f'<text x="{x(i):.1f}" y="{label_fmt(y(v)):.1f}" text-anchor="middle" font-size="8.5" '
                         f'font-weight="700" fill="{color}">{round(v)}°</text>')

    series(tmax, "#fb923c", lambda y_: y_ - 7)
    series(tmin, "#60a5fa", lambda y_: y_ + 13)
    if mos:
        mos_tmax = [m.get("tmax") if m else None for m in mos]
        mos_tmin = [m.get("tmin") if m else None for m in mos]
        for vals_i in (mos_tmax, mos_tmin):
            pts = [(i, v) for i, v in enumerate(vals_i) if v is not None]
            if len(pts) < 2:
                continue
            poly = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in pts)
            parts.append(f'<polyline points="{poly}" fill="none" stroke="#059669" stroke-width="1.6" '
                         f'stroke-dasharray="4,3" stroke-linecap="round"/>')
    for i, day in enumerate(days):
        parts.append(f'<text x="{x(i):.1f}" y="{H - 6}" text-anchor="middle" font-size="9" fill="var(--muted)">{_svg_esc(day)}</text>')
    parts.append("</svg>")

    legend = ('<div style="display:flex;flex-wrap:wrap;gap:.8rem;margin-top:.4rem;font-size:.78rem;color:var(--muted)">'
              '<span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:.3rem;'
              'vertical-align:middle;background:#fb923c"></i>Maks. T</span>'
              '<span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:.3rem;'
              'vertical-align:middle;background:#60a5fa"></i>Min. T</span>')
    if mos:
        legend += ('<span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:.3rem;'
                   'vertical-align:middle;background:#059669"></i>MTR (črtkano)</span>')
    legend += '</div>'
    return f'  <div style="margin:1rem 0">{"".join(parts)}{legend}</div>'


def precip_chart_svg(days, precip, pop):
    n = len(days)
    if n < 2:
        return ""
    W, H = 640, 170
    pad_l, pad_r, pad_t, pad_b = 24, 14, 22, 24
    plot_w, plot_h = W - pad_l - pad_r, H - pad_t - pad_b
    max_v = max([v for v in precip if v is not None] + [1]) * 1.3
    bar_w = plot_w / n * 0.5

    def y(v):
        return pad_t + plot_h * (1 - v / max_v)

    parts = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block" preserveAspectRatio="xMidYMid meet">']
    for i, (day, v, p) in enumerate(zip(days, precip, pop)):
        gx = pad_l + (plot_w / n) * i + (plot_w / n - bar_w) / 2
        v = v or 0
        by = y(v)
        parts.append(f'<rect x="{gx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{max(y(0) - by, 1):.1f}" fill="#60a5fa" rx="2"/>')
        if p is not None:
            parts.append(f'<text x="{gx + bar_w / 2:.1f}" y="{pad_t - 6}" text-anchor="middle" font-size="8.5" fill="var(--muted)">{round(p)} %</text>')
        parts.append(f'<text x="{gx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="#60a5fa">{num(v, 1)}</text>')
        parts.append(f'<text x="{gx + bar_w / 2:.1f}" y="{H - 6}" text-anchor="middle" font-size="9" fill="var(--muted)">{_svg_esc(day)}</text>')
    parts.append("</svg>")
    return (f'  <div style="margin:1rem 0">{"".join(parts)}'
            f'<div style="font-size:.78rem;color:var(--muted);margin-top:.3rem">Stolpec: napovedana '
            f'količina (mm) · številka zgoraj: verjetnost padavin — vira se ne zlivata v eno število.</div></div>')


def build_fc7_station(om, mos, mos_label):
    """7-dnevna tabela za postajo. MTR ima svoj stolpec in se z Open-Meteo ne zliva."""
    d = om["daily"]
    rows = []
    have_mos = False
    for i, day in enumerate(d["time"]):
        m = mos.get(day)
        if m:
            have_mos = True
        mos_cell = (f"{num(m['tmax'])} / {num(m['tmin'])}" if m else
                    '<span class="muted">—</span>')
        pop = d["precipitation_probability_max"][i]
        rows.append(
            f"      <tr><td>{daylabel(day)}</td>"
            f"<td>{mos_cell}</td>"
            f"<td>{num(d['temperature_2m_max'][i])} / {num(d['temperature_2m_min'][i])}</td>"
            f"<td>{num(d['precipitation_sum'][i])}</td>"
            f"<td>{num(pop, 0) if pop is not None else '—'} %</td>"
            f"<td>{num(d['wind_speed_10m_max'][i], 0)}</td></tr>")

    mos_note = (f"Stolpec {mos_label} je lastni model Meteorec s popravkom za dno doline; "
                f"pokriva prve dni, za katere je naučen. Vira sta navedena ločeno in se "
                f"ne zlivata v eno številko."
                if have_mos else
                f"{mos_label} za te dni trenutno nima napovedi, zato je stolpec prazen.")

    days = [daylabel(day) for day in d["time"]]
    mos_days = [mos.get(day) for day in d["time"]]
    temp_chart = temp_chart_svg(days, d["temperature_2m_max"], d["temperature_2m_min"], mos_days if have_mos else None)
    precip_chart = precip_chart_svg(days, d["precipitation_sum"], d["precipitation_probability_max"])

    return (f'{FC7_START}\n'
            f'  <h2 id="napoved">Napoved za Rečico ob Savinji, 7 dni</h2>\n'
            f'{temp_chart}\n'
            f'{precip_chart}\n'
            f'  <div class="table-scroll" tabindex="0">\n'
            f'  <table class="data-table">\n'
            f'    <caption>Najvišja / najnižja temperatura (°C), padavine (mm), verjetnost '
            f'padavin in najmočnejši veter (km/h). {mos_note} '
            f'Osveženo vsako uro.</caption>\n'
            f'    <thead><tr><th>Dan</th><th>{mos_label} (°C)</th><th>Open-Meteo (°C)</th>'
            f'<th>Padavine (mm)</th><th>Verjetnost</th><th>Veter (km/h)</th></tr></thead>\n'
            f'    <tbody>\n' + "\n".join(rows) + f'\n    </tbody>\n  </table>\n  </div>\n'
            f'  {FC7_END}')


def build_fc7_town(om, town, subject=None):
    """7-dnevna tabela za vaško stran — samo Open-Meteo, za koordinate kraja
    samega (ne postaje), zato brez MTR stolpca (glej opombo na vrhu datoteke)."""
    d = om["daily"]
    rows = []
    for i, day in enumerate(d["time"]):
        pop = d["precipitation_probability_max"][i]
        rows.append(
            f"      <tr><td>{daylabel(day)}</td>"
            f"<td>{num(d['temperature_2m_max'][i])} / {num(d['temperature_2m_min'][i])}</td>"
            f"<td>{num(d['precipitation_sum'][i])}</td>"
            f"<td>{num(pop, 0) if pop is not None else '—'} %</td>"
            f"<td>{num(d['wind_speed_10m_max'][i], 0)}</td></tr>")

    days = [daylabel(day) for day in d["time"]]
    temp_chart = temp_chart_svg(days, d["temperature_2m_max"], d["temperature_2m_min"])
    precip_chart = precip_chart_svg(days, d["precipitation_sum"], d["precipitation_probability_max"])

    return (f'{FC7_START}\n'
            f'  <h2 id="napoved">Napoved, {town} — 7 dni</h2>\n'
            f'{temp_chart}\n'
            f'{precip_chart}\n'
            f'  <div class="table-scroll" tabindex="0">\n'
            f'  <table class="data-table">\n'
            f'    <caption>Open-Meteo napoved za {subject or "koordinate kraja " + town} — modelska ocena, '
            f'ne meritev postaje IREICA1. Najvišja/najnižja temperatura (°C), padavine (mm), '
            f'verjetnost padavin in najmočnejši veter (km/h). Osveženo vsako uro.</caption>\n'
            f'    <thead><tr><th>Dan</th><th>Temperatura (°C)</th>'
            f'<th>Padavine (mm)</th><th>Verjetnost</th><th>Veter (km/h)</th></tr></thead>\n'
            f'    <tbody>\n' + "\n".join(rows) + f'\n    </tbody>\n  </table>\n  </div>\n'
            f'  {FC7_END}')


def build_fch(om, heading, caption_tail):
    """Napoved po urah za naslednjih ~24 ur, v 3-urnih korakih. Skupna za
    postajo in vaške strani — le naslov in opomba v napisu se razlikujeta."""
    h = om["hourly"]
    now = datetime.now(timezone.utc).astimezone()
    idx = [i for i, t in enumerate(h["time"])
           if datetime.fromisoformat(t).astimezone(now.tzinfo) >= now.replace(minute=0, second=0, microsecond=0)]
    if not idx:
        idx = list(range(len(h["time"])))
    pick = idx[:24:3]

    rows = []
    for i in pick:
        t = datetime.fromisoformat(h["time"][i])
        pop = h["precipitation_probability"][i]
        rows.append(
            f"      <tr><td>{daylabel(h['time'][i])}, {t.strftime('%H:%M')}</td>"
            f"<td>{num(h['temperature_2m'][i])}</td>"
            f"<td>{num(h['precipitation'][i])}</td>"
            f"<td>{num(pop, 0) if pop is not None else '—'} %</td>"
            f"<td>{num(h['wind_speed_10m'][i], 0)}</td></tr>")

    return (f'{FCH_START}\n'
            f'  <h2 id="po-urah">{heading}</h2>\n'
            f'  <div class="table-scroll" tabindex="0">\n'
            f'  <table class="data-table">\n'
            f'    <caption>Naslednjih 24 ur v 3-urnih korakih (Open-Meteo, časovni pas '
            f'Europe/Ljubljana). {caption_tail}</caption>\n'
            f'    <thead><tr><th>Ura</th><th>Temperatura (°C)</th><th>Padavine (mm)</th>'
            f'<th>Verjetnost</th><th>Veter (km/h)</th></tr></thead>\n'
            f'    <tbody>\n' + "\n".join(rows) + f'\n    </tbody>\n  </table>\n  </div>\n'
            f'  {FCH_END}')


def replace_block(html, start, end, block):
    return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: block,
                  html, flags=re.S)


def inject_page(page_path, fc7_html, fch_html):
    """Vbrizga oba bloka v eno stran. Vrne 'ok' | 'no-markers' | 'unchanged' | 'updated'."""
    if not os.path.exists(page_path):
        print(f"ERROR: {page_path} ne obstaja.", file=sys.stderr)
        return "no-markers"
    html = open(page_path, encoding="utf-8").read()
    missing = [n for n, s, e in (("WX-FC7", FC7_START, FC7_END), ("WX-FCH", FCH_START, FCH_END))
               if s not in html or e not in html]
    if missing:
        print(f"ERROR: markerjev ni v strani {page_path}: {', '.join(missing)} — "
              f"poženi najprej tools/generate_seo_pages.py.", file=sys.stderr)
        return "no-markers"
    new = replace_block(html, FC7_START, FC7_END, fc7_html)
    new = replace_block(new, FCH_START, FCH_END, fch_html)
    if new == html:
        print(f"{page_path}: napoved brez sprememb.")
        return "unchanged"
    open(page_path, "w", encoding="utf-8").write(new)
    print(f"{page_path}: posodobljena napoved.")
    return "updated"


def inject_comparison(station_om, town_oms, now=None):
    """Primerjava krajev iz že prenesenih napovedi, na straneh z markerjema WX-CMP.
    Brez napovedi za Rečico ali z manj kot tremi kraji ostane prejšnja tabela."""
    now = now or datetime.now(ZoneInfo("Europe/Ljubljana"))
    places = [(STATION_SLUG, "Rečica ob Savinji", STATION_ELEV, station_om)]
    places += [(slug, town, CMP_ELEV[slug], town_oms.get(slug))
               for slug, town, _lat, _lon in TOWNS if slug in CMP_ELEV]
    for slug, *_ in places:
        path = os.path.join(ROOT, slug, "index.html")
        if not os.path.exists(path):
            continue
        html = open(path, encoding="utf-8").read()
        block = town_blocks.build_cmp(places, slug, now) if town_blocks.CMP_START in html else None
        if not block:
            continue
        new = town_blocks.replace_block(html, town_blocks.CMP_START, town_blocks.CMP_END, block)
        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            print(f"{path}: posodobljena primerjava krajev.")


def inject_summaries(station_om, town_oms, now=None):
    """Napoved v stavkih (WX-SUM) na straneh, ki imajo markerja; brez napovedi ostane prejšnja."""
    now = now or datetime.now(ZoneInfo("Europe/Ljubljana"))
    for slug, om in town_oms.items():
        path = os.path.join(ROOT, slug, "index.html")
        html = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        kraj = town_blocks.sum_place(html)
        block = town_blocks.build_sum(om, kraj, station_om, now) if kraj else None
        if not block:
            continue
        new = town_blocks.replace_block(html, town_blocks.SUM_START, town_blocks.SUM_END, block)
        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            print(f"{path}: posodobljen povzetek napovedi.")


OKR_PAGE = os.path.join(ROOT, "vreme-logarska-dolina", "index.html")
OKR_LAT, OKR_LON = 46.3708, 14.5913     # Frischaufov dom na Okrešlju


def inject_okreselj(om, now=None):
    """Napoved za Okrešelj (WX-OKR) na strani Logarska dolina; brez napovedi ostane prejšnja."""
    html = open(OKR_PAGE, encoding="utf-8").read() if os.path.exists(OKR_PAGE) else ""
    block = town_blocks.build_okr(om, now or datetime.now(ZoneInfo("Europe/Ljubljana"))) if om else None
    if not block:
        return
    new = town_blocks.replace_block(html, town_blocks.OKR_START, town_blocks.OKR_END, block)
    if new != html:
        open(OKR_PAGE, "w", encoding="utf-8").write(new)
        print(f"{OKR_PAGE}: posodobljena napoved za Okrešelj.")


def main():
    dry = "--dry-run" in sys.argv[1:]
    exit_code = 0

    # ── Postaja: nespremenjeno vedenje (MTR stolpec, lastne koordinate) ──
    station_om = om = fetch_open_meteo(LAT, LON)
    if om is not None:
        # Pregled doline dobi isto Open-Meteo napoved za dno doline (postajne koordinate).
        hub_fc7 = build_fc7_town(om, HUB_NAME, "dno doline pri Rečici ob Savinji")
        hub_fch = build_fch(om, f"Vreme po urah, {HUB_NAME}",
                            "Za dno doline pri Rečici ob Savinji (koordinate postaje IREICA1), "
                            "modelska ocena, ne meritev.")
        if dry:
            print(f"--dry-run: {HUB_PAGE} bi se posodobil.")
        elif inject_page(HUB_PAGE, hub_fc7, hub_fch) == "no-markers":
            exit_code = 1
        mos, mos_label = load_mos()
        fc7 = build_fc7_station(om, mos, mos_label)
        fch = build_fch(om, "Vreme po urah za Rečico ob Savinji",
                         'Podrobnejši urni prikaz je na <a href="/">naslovni strani</a>.')
        if dry:
            print(f"--dry-run: {STATION_PAGE} bi se posodobil.")
        else:
            if inject_page(STATION_PAGE, fc7, fch) == "no-markers":
                exit_code = 1
    # Nedosegljiv Open-Meteo za postajo ni napaka — pusti staro napoved (glej docstring).

    # ── Vaške strani: Open-Meteo za svoje koordinate, brez MTR stolpca ──
    town_oms = {}
    for i, (slug, town, lat, lon) in enumerate(TOWNS):
        page_path = os.path.join(ROOT, slug, "index.html")
        if i:
            time.sleep(INTER_TOWN_PAUSE_S)   # 11 zaporednih klicev brez premora sproži 429
        om = fetch_open_meteo(lat, lon)
        if om is None:
            continue
        town_oms[slug] = om
        fc7 = build_fc7_town(om, town)
        fch = build_fch(om, f"Vreme po urah, {town}",
                         f'Za koordinate kraja {town}, ne za postajo IREICA1.')
        if dry:
            print(f"--dry-run: {page_path} bi se posodobil.")
            continue
        if inject_page(page_path, fc7, fch) == "no-markers":
            exit_code = 1

    if not dry:
        inject_comparison(station_om, town_oms)
        inject_summaries(station_om, town_oms)
        time.sleep(INTER_TOWN_PAUSE_S)
        inject_okreselj(fetch_open_meteo(OKR_LAT, OKR_LON, town_blocks.OKR_ELEV))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
