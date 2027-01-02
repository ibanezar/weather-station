#!/usr/bin/env python3
"""
tools/generate_zima_page.py — MeteoZima, /zima/ podportal (hub + 6 spoke strani)

"MeteoZima" je ime podportala: logotip in ime v glavi doda okvir (page_shell(…, znamka="zima"), okvir.ZNAMKE).

Bere data/winter-data.json (tools/winter_engine.py) in iz njega sestavi tri
statične strani po istem vzorcu kot ostale spoke strani
(tools/generate_frost_page.py, tools/generate_agrometeo_page.py) — ne kliče
nobenega API-ja sama, izračun je ločen (winter_engine.py), da se strani
lahko prerenderirajo brez ponovnega klica Open-Meteo:

  /zima/                    — hub: povzetek vseh indeksov za danes/jutri + sezonski dnevnik
  /zima/meja-snezenja/      — meja sneženja po višinskih pasovih + 7-dnevni trend
  /zima/snezna-karta/       — karta Slovenije: sneženje po urah, meja, skupni novi sneg (JS + worker)
  /zima/poledica/           — tveganje poledice po krajih v dolini + 7-dnevni pregled
  /zima/zled/               — žled (dež, ki zmrzuje): modelski pokazatelj + sondaža ARSO + razlaga
  /zima/kurilni-semafor/    — ocena prevetrenosti za kurjenje + 7-dnevni graf
  /zima/nad-meglo/          — kateri kraji so nad pričakovano meglo + 7-dnevni trend
  /zima/snezna-odeja/       — tekoča modelirana ocena snežne odeje (degree-day model)
  /zima/prevoznost-prelazov/ — vreme na višini gorskih prelazov (Črnivec, Pavličevo sedlo);
                              PASSES v winter_engine.py je ROČNO vzdrževan seznam (glej
                              opombo tam) — nadmorski višini/povezavi sta preverjeni
                              (Wikipedija), dejansko stanje ceste pa ni samodejno

Ločena stran za kakovost zraka NI tu — bi podvajala obstoječi /kakovost-zraka/
(glej opombo pri heating_index v winter_engine.py).

Usage:
  python3 tools/generate_zima_page.py
"""
import datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402 — shared template helpers
import day_score_common as D  # noqa: E402 — gradnik »Opozorilo na telefon« in zapis ocen (isti kot strani »vreme za …«)
import okvir  # noqa: E402 — vrh strani, kartice in grafi v podobi naslovnice
import sneg_slovenija as sneg  # noqa: E402 — meja sneženja po slovenskih točkah (besedilo in tabela v HTML)

ROOT = seo.ROOT
SITE = seo.SITE
TODAY = seo.TODAY

DATA_PATH = os.path.join(ROOT, "data", "winter-data.json")

# Isto ime in vrstni red kot RANK_ORDER v winter_engine.py (namerna
# podvojitev — ta datoteka podatkov od tam ne uvaža, samo prebere JSON).
RANK_ORDER = ["nizko", "srednje", "visoko"]

# Pogoji žleda — namerna podvojitev FREEZING_RAIN_* iz winter_engine.py (generatorji strani si
# ne delijo knjižnic); besedilo na strani jih navaja, preverja tools/test_freezing_rain.py.
FR_T2M, FR_WARM, FR_PRECIP, FR_HIGH = 0.0, 0.5, 0.1, 0.5
RISK_LABEL = {"nizko": "Nizko tveganje", "srednje": "Srednje tveganje", "visoko": "Visoko tveganje"}
RISK_ICON = {"nizko": "🟢", "srednje": "🟡", "visoko": "🔴"}
RISK_CLASS = {"nizko": "badge-risk-nizko", "srednje": "badge-risk-srednje", "visoko": "badge-risk-visoko"}
CONF_LABEL = {"visoka": "visoka zanesljivost", "srednja": "srednja zanesljivost", "nizka": "nizka zanesljivost"}
SNOW_LINE_TITLE = "Meja sneženja danes in jutri: do katere višine bo snežilo"
HUB_TITLE = "MeteoZima: zimske razmere, meja sneženja, poledica"
HUB_DESC = ("Zimske razmere na enem mestu: meja sneženja, snežna karta, sneg po Alpah in kamere, poledica, žled in "
            "prelazi. Zgornja Savinjska dolina, posodobljeno dnevno.")
# Namerna podvojitev winter_engine.py (SNOW_LEVEL_OFFSET_M, SNOW_BAND_HALFWIDTH_M, CONF_SWING_*): ta datoteka motorja ne
# uvaža, besedilo na strani pa te številke navaja. Usklajenost preverja tools/test_zima_seo.py.
SNOW_OFFSET_M, SNOW_MIX_HALF_M = 250, 100
CONF_SWING_HIGH_M, CONF_SWING_MID_M = 150, 400

# Ročno narisane ikone namesto emoji na kartah/heroj-kartah — isti vizualni
# jezik kot seo.IC_METEOZIMA in app_bottomnav()-jevi ic_* (24×24, obris
# currentColor, ploskev pri nizki prekrivnosti, brez emoji). snow_line
# UPORABI seo.IC_METEOZIMA neposredno (gora + snežinka) namesto lastne
# različice — isti motiv, ne podvojen. Vsaka ostala je zasnovana, da nosi
# pomen svojega indeksa (dimnik s "pokrovom" inverzije, cesta z ledeno
# kepo, vrh nad meglo, snežna odeja z merilno palico, prelaz med vrhovoma).
INDEX_ICONS = {
    "snow_line": None,  # glej icon_html() -- posebna obravnava, uporabi seo.IC_METEOZIMA
    "black_ice": ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
                  '<path d="M2 17 Q12 13 22 17" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
                  '<path d="M2 20.5 Q12 16.5 22 20.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
                  '<path d="M12 4.5 L15.2 10.5 L12 16 L8.8 10.5 Z" fill="currentColor" fill-opacity=".18" '
                  'stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>'),
    "heating_index": ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
                       '<rect x="5" y="13.5" width="6" height="7.5" fill="currentColor" fill-opacity=".15" '
                       'stroke="currentColor" stroke-width="1.6"/>'
                       '<path d="M8 13.5 V9.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
                       '<path d="M8 9.5 Q11 6.8 8 4.8 Q6 3.5 8 1.8" stroke="currentColor" stroke-width="1.4" '
                       'stroke-linecap="round" fill="none"/>'
                       '<line x1="3" y1="8.5" x2="21" y2="8.5" stroke="currentColor" stroke-width="1.6" '
                       'stroke-linecap="round" stroke-dasharray="1 3.2"/></svg>'),
    "fog": ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<circle cx="17.5" cy="5" r="2.1" fill="currentColor" fill-opacity=".3" stroke="currentColor" stroke-width="1.3"/>'
            '<path d="M4 14.5 L10 6 L14 12 L17 8 L21 14.5 Z" fill="currentColor" fill-opacity=".15" '
            'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
            '<path d="M2 17 Q6 15.2 10 17 T18 17 T22 17" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'
            '<path d="M2 20.3 Q6 18.5 10 20.3 T18 20.3 T22 20.3" stroke="currentColor" stroke-width="1.5" '
            'stroke-linecap="round"/></svg>'),
    "snowpack": ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
                 '<path d="M3 18.5 Q7 16.5 11 18.5 T21 18.5" fill="currentColor" fill-opacity=".18" '
                 'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
                 '<path d="M3 14.5 Q7 12.5 11 14.5 T21 14.5" fill="none" stroke="currentColor" stroke-width="1.4" '
                 'stroke-linecap="round"/>'
                 '<line x1="17" y1="3.5" x2="17" y2="18" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
                 '<line x1="14.7" y1="6.5" x2="17" y2="6.5" stroke="currentColor" stroke-width="1.3"/>'
                 '<line x1="14.7" y1="10.5" x2="17" y2="10.5" stroke="currentColor" stroke-width="1.3"/></svg>'),
    "passes": ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
               '<path d="M2 19 L8.5 6 L11.5 12 L14.5 5 L21 19 Z" fill="currentColor" fill-opacity=".13" '
               'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
               '<path d="M9.5 11 Q7 13.3 10 15.3 Q13 17.3 10.5 19.3" stroke="currentColor" stroke-width="1.4" '
               'stroke-linecap="round" fill="none"/></svg>'),
}


# Barvni poudarek ikone po indeksu (žetoni okvirja: berljivi v svetli in temni temi).
ZIMA_ACCENT = {"snow_line": "--blue", "black_ice": "--cyan", "heating_index": "--amber", "fog": "--purple", "snowpack": "--blue", "passes": "--green"}


def snow_map_assets():
    import generate_snezna_karta_page as sk
    sk.write_assets()
    return sk.head_assets()


def icon_html(key, size=26):
    svg = seo.IC_METEOZIMA if key == "snow_line" else INDEX_ICONS[key]
    svg = svg.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)
    return f'<span class="zima-icon" aria-hidden="true" style="--a:var({ZIMA_ACCENT[key]})">{svg}</span>'


ZIMA_CSS = '''<style>
.zima-icon{display:inline-grid;place-items:center;width:2.1rem;height:2.1rem;flex:none;border-radius:50%;color:var(--a);background:color-mix(in srgb,var(--a) 15%,transparent)}
.zima-icon svg{width:1.25rem;height:1.25rem;display:block}
.zi-stanje{margin:.6rem 0 0;padding:0;list-style:none}
.zi-stanje li{display:flex;gap:.8rem;align-items:flex-start;padding:.75rem 0;border-top:1px solid var(--card-border);line-height:1.5}
.zi-stanje li:first-child{border-top:0;padding-top:.2rem}.zi-stanje li:last-child{padding-bottom:0}
.zi-stanje a{display:block;font-weight:600;color:var(--text);text-underline-offset:.2em}
.zi-stanje span span,.zi-stanje p{margin:0;color:var(--muted);font-size:.9375rem}
.zi-teme{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,15.5rem),1fr));gap:.5rem;margin:.8rem 0 0;padding:0;list-style:none}
.okvir main .zi-teme a{display:flex;gap:.7rem;align-items:center;height:100%;min-height:44px;padding:.65rem .8rem;border:1px solid var(--card-border);border-radius:var(--r-md);color:var(--text);font-size:.9375rem;font-weight:600;line-height:1.3;text-decoration:none}
.zi-teme a:hover{border-color:currentColor}.zi-teme small{display:block;margin-top:.1rem;color:var(--muted);font-size:.8125rem;font-weight:400}
.zima-finder{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr));gap:.9rem 1.4rem;margin:.8rem 0 0;padding:0;list-style:none}
.okvir main .ok-k>.zima-finder{max-width:none;padding:0}
.zima-finder li{color:var(--muted);font-size:.875rem;line-height:1.45}.zima-finder li>a:first-child{display:block;min-height:24px;font-size:.9375rem;font-weight:600}
.zima-fog-ladder{margin:.7rem 0 0}
.zima-fog-row{display:flex;justify-content:space-between;gap:.6rem;padding:.5rem .1rem;border-bottom:1px solid var(--card-border);font-size:.9375rem}
.zima-fog-row.below{color:var(--muted)}
.zima-fog-elev{font-size:.875rem;color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}
.zima-fog-line{margin:.35rem 0;padding:.45rem .8rem;border-radius:var(--r-sm);background:color-mix(in srgb,var(--purple) 13%,transparent);color:var(--text);font-size:.875rem;font-weight:600}
.zima-pass-row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.3rem 1rem;padding:.75rem 0;border-top:1px solid var(--card-border)}
.zima-pass-name{font-weight:600}.zima-pass-meta{font-size:.875rem;color:var(--muted);line-height:1.45}
.zima-pass-status{font-size:.875rem;font-weight:600}
</style>'''


def load_json(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def num(x, d=1):
    t = seo.num(x, d).replace("-", "−")
    return t[1:] if t[:1] == "−" and not t.strip("−0,") else t   # brez »−0,0«


def risk_badge(level):
    if level is None:
        return '<span class="badge-risk badge-risk-none">ni podatka</span>'
    return f'<span class="badge-risk {RISK_CLASS[level]}">{RISK_ICON[level]} {RISK_LABEL[level]}</span>'


def fmt_day(date_iso):
    """'2026-11-16' -> 'jutri' / 'danes' glede na TODAY, sicer 'D. M.'."""
    y, m, d = int(date_iso[:4]), int(date_iso[5:7]), int(date_iso[8:10])
    date_obj = datetime.date(y, m, d)
    if date_obj == TODAY:
        return "danes"
    if date_obj == TODAY + datetime.timedelta(days=1):
        return "jutri"
    return f"{d}. {m}."


def fmt_ure(ure):
    """['2026-12-29T05:00', '…T06:00', '2026-12-30T01:00'] -> 'danes ob 5.00 in 6.00, jutri ob 1.00'."""
    dnevi = {}
    for h in ure:
        dnevi.setdefault(fmt_day(h[:10]), []).append(f"{int(h[11:13])}.{h[14:16]}")
    return ", ".join(f"{d} ob {', '.join(u[:-1]) + ' in ' if len(u) > 1 else ''}{u[-1]}" for d, u in dnevi.items())


def fmt_day_short(date_iso):
    d, m = int(date_iso[8:10]), int(date_iso[5:7])
    return "danes" if date_iso == TODAY.isoformat() else f"{d}.\u00a0{m}."


# ── Grafi ────────────────────────────────────────────────────────────────
# Strežniško izrisan SVG prek okvir.graf() (dve risbi, izbere ju širina kartice). Barva stolpca je stopnja, ob njem je številka.
STOPNJA = {"nizko": 0, "srednje": 1, "visoko": 3}
BESEDA = {"nizko": "Nizko", "srednje": "Srednje", "visoko": "Visoko"}


def daily_bar_chart_svg(days, values, levels, unit="", aria="Sedemdnevni pregled po dnevih"):
    return okvir.graf([fmt_day_short(d) for d in days], values, unit, True, [f"--s{STOPNJA[lv]}" if lv in STOPNJA else "--muted" for lv in levels], aria, 1) or None


def daily_line_chart_svg(days, values, unit="", aria="Sedemdnevni trend"):
    """Dan brez vrednosti (npr. jutro brez inverzije) prekine črto, da je ne poveže čez prazen dan."""
    return okvir.graf([fmt_day_short(d) for d in days], values, unit, aria=aria) or None


def hourly_temp_chart_svg(hourly_48h):
    """Temperatura na postaji za naslednjih ~48 ur (+ 6 ur nazaj), s črto pri trenutni uri (now_idx iz winter_engine.py)."""
    h = hourly_48h or {}
    times, temps, now_idx = h.get("times") or [], h.get("temp_c") or [], h.get("now_idx")
    if now_idx is None or sum(t is not None for t in temps) < 2:
        return None
    return okvir.graf([f"{int(t[11:13])}h" for t in times], temps, "°", barve="--amber", aria="Temperatura naslednjih 48 ur", zdaj=now_idx, vsaka=(12, 6),
                      meje=[i for i, t in enumerate(times) if t[11:13] == "00"]) or None


def dnevi_tveganja(outlook):
    return okvir.dnevi([(fmt_day_short(d["date"]), STOPNJA.get(d["level"]), BESEDA.get(d["level"], "ni podatka")) for d in outlook])


def visine_os(line_m):
    """Meja sneženja med znanimi višinami; os je nevtralna, ker višina ni stopnja nevarnosti."""
    if line_m is None:
        return ""
    return okvir.merilo([("Rečica", seo.ELEV), ("Golte", 1411), ("Raduha", 2062)], min(line_m, 2600), f"{line_m} m" if line_m > 0 else "do dna", "m", 2700, None)


def stran(data, pot, h1, kaj, velika, cipi, odgovor, vsebina, merilo="", siroko=(), cas=None):
    """Zimska stran v okviru: vrh s številko, pod njim razdelki kot kartice (okvir.razdelki)."""
    cas = cas or (data or {}).get("generated_at_local") or "—"
    vrh = okvir.vrh(seo.crumbs_html([("Meteorec", "/"), ("MeteoZima", "/zima/" if pot else None), *([(pot, None)] if pot else [])]), h1, velika,
                    [*cipi, (f"Posodobljeno {cas}", None)], odgovor, merilo, kaj, razred="kratek")
    return okvir.brez_emoji(ZIMA_CSS + "\n" + vrh + "\n" + okvir.razdelki(vsebina, siroko))


# ── /zima/ hub ────────────────────────────────────────────────────────────

def _dm(data):
    """dateModified strani: lokalni datum nastanka podatkov (winter-data.json), ne datum zagona generatorja."""
    return seo.local_date_from_iso((data or {}).get("generated_at"))


def line_phrase(line_m, html=False):
    """Besedilo o meji sneženja. `current_line_m` je omejen navzdol pri 0 m (ničta izoterma − 250 m, ne pod 0 m),
    zato »pri 0 m« bralcu in iskalniku pove napačno (kot da je meja na morski gladini): 0 pomeni, da sneži
    do dna doline in nižje."""
    if line_m is not None and line_m <= 0:
        return "v nižinah (0 m n. m. ali nižje)"
    v = f"<strong>{line_m} m n. m.</strong>" if html else f"{line_m} m"
    return f"pri {v}"


def build_hub_body(data):
    snow = data["snow_line"]
    locations = data["locations"]
    worst_loc = max(locations, key=lambda l: RANK_ORDER.index(l["indices"]["black_ice"]["risk_level"]))
    worst_level = worst_loc["indices"]["black_ice"]["risk_level"]

    line_m = snow.get("current_line_m")
    if line_m is None:
        snow_verdict = "Meja sneženja trenutno ni na voljo."
    elif line_m > 1700:
        snow_verdict = f"Meja sneženja je danes {line_phrase(line_m)} — nad vsemi spremljanimi višinami v dolini, sneg ni pričakovan."
    else:
        below = [b for b in snow["expected_cm_by_elevation"] if b["cm"] > 0]
        if below:
            snow_verdict = (f"Meja sneženja je {line_phrase(line_m)} — nad {below[0]['elevation_m']} m n. m. "
                             f"je v naslednjih 24 h pričakovanih do {num(max(b['cm'] for b in below), 1)} cm snega.")
        else:
            snow_verdict = f"Meja sneženja je {line_phrase(line_m)}, a v naslednjih 24 h ni pričakovanih pomembnejših padavin."

    ice_verdict = (f"V naslednjih 36 h ni povečanega tveganja poledice v dolini."
                   if worst_level == "nizko" else
                   f"V naslednjih 36 h je najbolj izpostavljen kraj {worst_loc['name']} — {risk_badge(worst_level)}.")

    heating = data.get("heating_index") or {}
    heating_level = heating.get("level")
    zled_level = (data.get("freezing_rain") or {}).get("level")
    heating_verdict = (f"Zrak se dobro prevetri, posebnih omejitev za kurjenje ni."
                        if heating_level == "nizko" else
                        f"{heating.get('advice', '')}" if heating.get("advice")
                        else "Ocena kurilnega semaforja trenutno ni na voljo.")

    fog = data.get("fog")
    if not fog:
        fog_verdict = "Ocena megle trenutno ni na voljo."
    elif not fog.get("has_inversion"):
        fog_verdict = "Jutri zjutraj ni pričakovane pomembne inverzije — megla v dolini ni verjetna."
    else:
        above = [l["name"] for l in fog["locations"] if l["above"]]
        fog_verdict = (f"Jutri zjutraj pričakovana megla/nizka oblačnost do ~{fog['top_m']} m — "
                        + (f"nad njo bi lahko bili: {', '.join(above)}." if above
                           else "noben spremljan kraj v dolini danes ne bi bil nad njo."))

    snowpack = data.get("snowpack") or {}
    station_depth = next((b["depth_cm"] for b in snowpack.get("by_elevation", []) if b["elevation_m"] == seo.ELEV), None)

    passes = data.get("passes") or []

    # ── Hero: en glavni status namesto pet enakovrednih kartic druga pod
    # drugo (glej uporabnikov predlog) — snežna odeja je edino stanje, ki
    # upravičeno prevlada nad tveganji (fizično dejstvo, ne ocena), sicer
    # zmaga najslabši od poledice/kurjenja. hero_verdict je NAMENOMA isto
    # besedilo kot snow_verdict v "brez razmer" primeru -- eno besedilo o
    # trenutni meji sneženja, ne dve različici, ki bi se sčasoma razšli.
    ice_rank = RANK_ORDER.index(worst_level)
    heat_rank = RANK_ORDER.index(heating_level) if heating_level in RANK_ORDER else -1
    overall_rank = max(ice_rank, heat_rank)
    overall_level = RANK_ORDER[overall_rank] if overall_rank >= 0 else None
    # Kurilni semafor meri prevetrenost/inverzijo -- pojav, ki ni vezan na
    # sneg/led/zimo (jasna mirna noč ga sproži tudi sredi jeseni, glej opombo
    # uporabnika 22. 9. 2026: hero je javil "POVEČANO ZIMSKO TVEGANJE", ker je
    # bil edini presežen indeks kurilni semafor, poledica pa je bila le
    # srednja). Zato, kadar kurilni semafor edini preseže poledico, hero
    # poroča o PREVETRENOSTI, ne o "zimskem tveganju" -- isto načelo kot
    # "primernost, ne tveganje %" pri agrometeo (glej CLAUDE.md).
    heating_only = heat_rank > ice_rank
    has_snow = station_depth is not None and station_depth >= 0.5   # pod tem se izpiše 0 cm, »snežna odeja« pa ne sme biti 0 cm
    if has_snow:
        hero_icon, hero_label, status_cls = "⚪", "SNEŽNA ODEJA V DOLINI", "snow"
        hero_verdict = (f"V dolini trenutno po oceni leži <strong>{num(station_depth, 0)} cm</strong> "
                         f"snežne odeje (modelirano, ni meritev).")
    elif heating_only and overall_level in ("visoko", "srednje"):
        hero_icon = "🔴" if overall_level == "visoko" else "🟡"
        hero_label = ("KURILNI SEMAFOR: SLABA PREVETRENOST" if overall_level == "visoko"
                       else "KURILNI SEMAFOR: ZMERNA PREVETRENOST")
        status_cls = overall_level
        hero_verdict = heating.get("advice") or "Ocena kurilnega semaforja trenutno ni na voljo."
    elif overall_level == "visoko":
        hero_icon, hero_label, status_cls = "🔴", "POVEČANO ZIMSKO TVEGANJE", "visoko"
        hero_verdict = "Danes je vsaj eden od zimskih indeksov na visoki stopnji — poglej razmere spodaj."
    elif overall_level == "srednje":
        hero_icon, hero_label, status_cls = "🟡", "DELNO ZIMSKO TVEGANJE", "srednje"
        hero_verdict = "Danes je vsaj eden od zimskih indeksov na srednji stopnji — poglej razmere spodaj."
    else:
        hero_icon, hero_label, status_cls = "🟢", "BREZ ZIMSKIH RAZMER", "nizko"
        hero_verdict = snow_verdict

    # ── 48-urni graf temperature (glej compute_hourly_48h v winter_engine.py) ──
    hourly_svg = hourly_temp_chart_svg(data.get("hourly_48h"))
    chart_html = f'''  <h2>Naslednjih 48 ur</h2>
  {hourly_svg}
  <p class="muted-note">Temperatura na postaji IREICA1, urna napoved Open-Meteo. Navpična črta označuje trenutno uro.</p>''' if hourly_svg else ""

    # ── Zimski pogoji: vsako stanje je vrstica s povezavo na svojo stran ──
    odeja = (f"Tekoča ocena na postaji: <strong>{num(station_depth, 0)} cm</strong> (modelirano, ni meritev)."
             if station_depth is not None else "Ocena trenutno ni na voljo.")
    stanja = "\n".join(f'''    <li>{icon_html(k)}<span><a href="{h}">{n}</a><span>{t}</span></span></li>''' for k, h, n, t in (
        ("snow_line", "/zima/meja-snezenja/", "Meja sneženja", snow_verdict), ("black_ice", "/zima/poledica/", "Poledica", ice_verdict),
        ("heating_index", "/zima/kurilni-semafor/", "Kurilni semafor", heating_verdict), ("fog", "/zima/nad-meglo/", "Nad meglo", fog_verdict),
        ("snowpack", "/zima/snezna-odeja/", "Snežna odeja", odeja)))
    conditions_html = f'''  <h2 id="zimski-pogoji">Zimski pogoji</h2>
  <ul class="zi-stanje">
{stanja}
  </ul>'''

    # ── Zimske ceste: bivša ena vrstica ("2 prelaza") postane pravi seznam s
    # stanjem — glej uporabnikov predlog za povečan modul prelazov. ──
    def pass_status_chip(p):
        status = p.get("status")
        if not status:
            return '<span class="zima-pass-status" style="color:var(--muted)">⚪ ni ročno preverjeno</span>'
        low = status.lower()
        if any(k in low for k in ("zaprt", "sneg", "zimsk")):
            return f'<span class="zima-pass-status">🔴 {status}</span>'
        if any(k in low for k in ("previd", "delno", "omej")):
            return f'<span class="zima-pass-status">🟡 {status}</span>'
        return f'<span class="zima-pass-status">🟢 {status}</span>'

    pass_rows = []
    for p in passes:
        w = p.get("weather") or {}
        weather_txt = (f'{num(w.get("temp_c"), 1)} °C · do {num(w.get("expected_snow_cm_24h"), 1)} cm snega/24h'
                       if w.get("temp_c") is not None else "vreme na tej višini ni na voljo")
        # Črnivec ima svojo stran s kamero in meritvami DRSI (crnivec.si) --
        # povezava s huba je tudi notranja povezava za SEO nove domene.
        name_html = (f'<a href="https://crnivec.si/">{p["name"]} ({p["elevation_m"]} m)</a>'
                     if p["id"] == "crnivec" else f'{p["name"]} ({p["elevation_m"]} m)')
        pass_rows.append(f'''    <div class="zima-pass-row">
      <div><div class="zima-pass-name">{name_html}</div>
      <div class="zima-pass-meta">{p["connects"]} · {weather_txt}</div></div>
      {pass_status_chip(p)}
    </div>''')
    passes_html = f'''  <h2 id="zimske-ceste">🚗 Zimske ceste</h2>
  <div class="zima-passes-list">
{chr(10).join(pass_rows)}
  </div>
  <p class="muted-note">Stanje je ročno vzdrževano polje, NI uradna prometna informacija. Pred vožnjo
  preveri tudi promet.si, AMZS ali DARS.</p>
  <p><a href="/zima/prevoznost-prelazov/">Vse podrobnosti o prelazih</a></p>'''

    finder_html = '''  <h2>Zimske razmere: kaj iščete?</h2>
  <ul class="zima-finder">
    <li><a href="/zima/meja-snezenja/">Do katere višine bo snežilo?</a> Meja sneženja in napoved za dolino.</li>
    <li><a href="/zima/snezna-karta/">Kje sneži po Sloveniji?</a> Snežna karta po urah, do 48 ur naprej.</li>
    <li><a href="/snegofili/">Koliko snega je zapadlo in kje je največ?</a> Snegofili: Alpe, kamere, izmerjena odeja ARSO.</li>
    <li><a href="/bozicni-casovni-stroj/">Kje je bil sneg na božič?</a> Božični časovni stroj: karte ARSO od leta 1961, po krajih.</li>
    <li><a href="/prvo-sonce/">Kdaj 1. januarja posije pri vas?</a> Prvo sonce leta 2027 za 292 krajev, z upoštevanimi hribi.</li>
    <li><a href="/kurenti/">Kurenti preganjajo zimo</a> Kdaj pridejo v vaš kraj in kolikokrat jih je na pustni torek tam čakala zima.</li>
    <li><a href="/medved/">Medved na svečnico</a> Bi 2. februarja pri vas videl svojo senco?</li>
    <li><a href="/sneg-1952/">Sneg leta 1952</a> Do kod bi vam segal pred domačimi vrati?</li>
    <li><a href="/zimske-pocitnice/">Kdo bo zadel boljše počitnice?</a> Vzhod proti zahodu po urah sonca od leta 2013.</li>
    <li><a href="/snezak/">Koliko časa bo stal vaš snežak?</a> Izračun po napovedi za vaš kraj in višino.</li>
    <li><a href="/brez-sonca/">Kje pozimi ni sonca?</a> Kraji brez sonca: maketa doline in dan, ko se sonce vrne.</li>
    <li><a href="/bozicek/">Kdaj pride Božiček?</a> Let nad Slovenijo na sveti večer: ura in napoved za vaš kraj.</li>
    <li><a href="/vreme-v-gorah/">Kakšno je vreme na Golteh?</a> Golte, Menina planina, Smrekovec, Raduha.</li>
    <li><a href="/zima/poledica/">Je cesta spolzka?</a> Poledica, žled in <a href="/zima/prevoznost-prelazov/">prevoznost prelazov</a>.</li>
  </ul>'''

    snow_map_html = '''  <h2>❄️ Snežna karta Slovenije</h2>
  <p class="muted-note">Sneženje, meja sneženja in skupni novi sneg do +48 ur (model ICON-D2, ne uradna napoved).</p>
  <div class="sk-ovoj"><div id="sk-app" data-compact="1" data-view="s" data-hours="24" data-caka aria-live="polite">Nalagam snežno karto …</div></div>'''

    tveg = lambda lv: f'{RISK_ICON.get(lv, "⚪")} {RISK_LABEL.get(lv, "ni podatka")}'  # noqa: E731
    teme = (("/zima/meja-snezenja/", "snow_line", "Meja sneženja", f'{num(line_m, 0) if line_m is not None else "—"} m n. m.'),
            ("/zima/snezna-karta/", "snow_line", "Snežna karta", "sneženje in meja, +48 h"),
            ("/zima/poledica/", "black_ice", "Tveganje poledice", tveg(worst_level)),
            ("/zima/zled/", "black_ice", "Žled", tveg(zled_level)),
            ("/blog/zima-2026-2027-el-nino-napoved.html", "snow_line", "Zima 2026/27", "El Niño: kaj čaka dolino"),
            ("/zima/kurilni-semafor/", "heating_index", "Kurilni semafor", tveg(heating_level)),
            ("/zima/nad-meglo/", "fog", "Nad meglo", f"~{fog['top_m']} m" if fog and fog.get("has_inversion") else "brez megle"),
            ("/zima/snezna-odeja/", "snowpack", "Snežna odeja", num(station_depth, 0) + " cm" if station_depth is not None else "—"),
            ("/zima/sneg-porocila/", "snowpack", "Ali je pri vas sneg?", "poročila bralcev"),
            ("/zima/poraba-drv/", "heating_index", "Koliko drv?", "kalkulator po stopinjskih dneh"),
            ("/zima/sneg-ugibalnik/", "snow_line", "Snežni ugibalnik", "kdaj bo prvi sneg?"),
            ("/ugibalnik-zmrzal/", "black_ice", "Ugibalnik zmrzali", "kdaj bo prva zmrzal?"),
            ("/dolina-v-tednu/", "fog", "Dolina v tednu", "tedenski povzetek in e-pošta"),
            ("/vreme-v-gorah/", "passes", "Vreme v gorah", "Golte, Menina, Smrekovec, Raduha"),
            ("/snegofili/", "snowpack", "Snegofili", "sneg in kamere po Alpah"),
            ("/sonce-v-dolini/", "fog", "Sonce v dolini", "kdaj res posije"),
            ("/zivi-relief/", "fog", "Živi relief", "inverzija na pobočjih"),
            ("/jutro-v-dolini/", "fog", "Jutro v dolini", "kdaj se ogreje"),
            ("/zima/prevoznost-prelazov/", "passes", "Prevoznost prelazov", prelazi_n(len(passes))))
    nav_cards = "  <h2>Podrobno po temah</h2>\n  <ul class=\"zi-teme\">\n" + "\n".join(
        f'    <li><a href="{h}">{icon_html(k)}<span>{n}<small>{t}</small></span></a></li>' for h, k, n, t in teme) + "\n  </ul>"

    season = data.get("season") or {}
    season_html = ""
    if season.get("days_logged"):
        y, m, d = season["start_date"][:4], int(season["start_date"][5:7]), int(season["start_date"][8:10])
        start_fmt = f"{d}. {m}. {y}"
        # "Zima v številkah" -- glej uporabnikov predlog: štiri velike kartice
        # namesto enega stavka, isti .stat-grid/.stat-card/sc-* vzorec kot
        # black_ice_outlook zgoraj v tej datoteki in stat-card v blog.css, ne
        # nov razred. Vsi štirje šteti so DEJANSKI dnevi iz zabeleženega
        # dnevnika (glej compute_season_stats), ne modelirana ocena.
        season_html = f'''  <h2>📊 Zima v številkah</h2>
  <p class="muted-note">Od {start_fmt}, {season["days_logged"]} zabeleženih dni.</p>
  <div class="stat-grid">
    <div class="stat-card"><div class="sc-label">Dni z visoko inverzijo</div>
      <div class="sc-val">{season["heating_high_days"]}</div>
      <div class="sc-sub">kurilni semafor 🔴</div></div>
    <div class="stat-card"><div class="sc-label">Dni z visokim tveganjem poledice</div>
      <div class="sc-val">{season["black_ice_high_days"]}</div>
      <div class="sc-sub">vsaj en kraj v dolini</div></div>
    <div class="stat-card"><div class="sc-label">Dni s snegom na postaji</div>
      <div class="sc-val">{season["snow_days"]}</div>
      <div class="sc-sub">pričakovan sneg, IREICA1</div></div>
    <div class="stat-card"><div class="sc-label">Zabeleženih dni</div>
      <div class="sc-val">{season["days_logged"]}</div>
      <div class="sc-sub">od {start_fmt}</div></div>
  </div>'''

    faq = [
        ("Katere kraje pokriva MeteoZima?", "Rečico ob Savinji (postaja IREICA1), Mozirje, Nazarje, Ljubno ob "
         "Savinji, Gornji Grad, Luče in Solčavo — ista naselja kot na straneh »Vreme po krajih v dolini«."),
        ("Kje vidim, kje trenutno sneži v Sloveniji?", "Na <a href=\"/zima/snezna-karta/\">snežni karti</a>: sneženje po urah "
         "do 48 ur naprej, po modelu ICON-D2. Sneg po Alpah z izmerjeno višino odeje ARSO in kamerami kaže "
         "<a href=\"/snegofili/\">Snegofili</a>."),
        ("Kaj je razlika med mejo sneženja, snežno karto in Snegofili?", "<a href=\"/zima/meja-snezenja/\">Meja sneženja</a> pove, "
         "do katere višine bo snežilo v naši dolini. <a href=\"/zima/snezna-karta/\">Snežna karta</a> kaže, kje po Sloveniji "
         "in kdaj sneži. <a href=\"/snegofili/\">Snegofili</a> primerjajo smučišča in gorske točke od Golt do Alp: "
         "nov sneg, izmerjena odeja in kamere. Vse tri strani so modelska ocena, razen izmerjene odeje ARSO."),
        ("Ali je to uradno opozorilo?", "Ne. Vsi indeksi so ocena Meteoreca iz javnih napovednih virov "
         "(Open-Meteo), ne uradno opozorilo ARSO. Za uradna opozorila glej "
         "<a href=\"/nevihte/\">stran opozoril</a>, za dejansko kakovost zraka pa "
         "<a href=\"/kakovost-zraka/\">/kakovost-zraka/</a>."),
    ]

    oznaka = hero_label[0] + hero_label[1:].lower()
    body = stran(data, "", "Zimski nadzorni center", "Meja sneženja zdaj, Zgornja Savinjska dolina",
                 (num(line_m, 0), "m") if line_m is not None else ("Ni podatka", ""),
                 [(f"Sneg v dolini: {num(station_depth, 0)} cm (ocena)" if station_depth is not None else "Sneg v dolini: ni podatka", None),
                  (f"Poledica: {RISK_LABEL[worst_level].lower()}", f"--s{STOPNJA[worst_level]}")],
                 f"<b>{oznaka}.</b> {hero_verdict}",
                 "\n".join(x for x in (snow_map_html, conditions_html, chart_html, passes_html, season_html, hub_alerts_html(), finder_html, nav_cards) if x)
                 + f'''
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Podatki izhajajo iz javne napovedi Open-Meteo za postajo IREICA1 in okoliška
  naselja, brez notranjih meritev. Dejansko stanje prelazov je ročno vzdrževano polje — preveri tudi
  promet.si, AMZS ali DARS pred vožnjo.</p>
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>''', visine_os(line_m), ("Snežna karta", "Zimske razmere", "Podrobno po temah"))
    return body, faq


# ── Zimska opozorila na telefon ───────────────────────────────────────────
# Isti mehanizem kot »Opozorila po ocenah« na straneh »vreme za …« (worker.js, _cronCheckOcene): obiskovalec si sam nastavi
# raven in dan, worker pa dnevne ocene prebere iz datoteke, ki jo piše Python. Ločena datoteka (ne data/vsakdan-ocene.json),
# ker jo piše zima-forecast.yml, vsakdan-forecast.yml pa svojo -- dva workflowa v isti datoteki sta se že enkrat tepla
# (astma-forecast.yml). Ocene računa Python, worker jih samo bere. Modelska napoved, ne uradno opozorilo.
ZIMA_OCENE_FILE = os.path.join(seo.ROOT, "data", "zima-ocene.json")
SNEG_LEVELS = ["brez snega", "do 1 cm", "1–5 cm", "več kot 5 cm"]
SNEG_CM_BANDS = (0.2, 1.0, 5.0)           # spodnje meje ravni 1, 2, 3 (cm novega snega v dolini v enem dnevu)
MEGLA_LEVELS = ["brez inverzije", "nizka (do 500 m)", "srednja (500–900 m)", "visoka (nad 900 m)"]
MEGLA_TOP_BANDS = (500, 900)              # zgornja meja inverzije: pod 500 m, 500–900 m, nad 900 m
HAZARD_LEVELS = ["nizko", "srednje", "visoko"]
ZIMA_ALERTS = {
    "zima-poledica": {"short": "Poledica", "url": "/zima/poledica/", "levels": HAZARD_LEVELS,
                       "opts": [("ge1", "srednje ali visoko"), ("ge2", "visoko")]},
    "zima-sneg": {"short": "Sneg v dolini", "url": "/zima/meja-snezenja/", "levels": SNEG_LEVELS,
                   "opts": [("ge1", "kakršen koli sneg (od 0,2 cm)"), ("ge2", "1 cm ali več"), ("ge3", "več kot 5 cm")]},
    "zima-zled": {"short": "Žled", "url": "/zima/zled/", "levels": HAZARD_LEVELS,
                   "opts": [("ge1", "srednje ali visoko"), ("ge2", "visoko")]},
    "zima-megla": {"short": "Nad meglo", "url": "/zima/nad-meglo/", "levels": MEGLA_LEVELS,
                    "opts": [("ge1", "inverzija (dolina v megli, vrhovi na soncu)"), ("ge2", "megla seže nad 500 m"),
                             ("ge3", "megla seže nad 900 m")]},
}


def _rank(level):
    return RANK_ORDER.index(level) if level in RANK_ORDER else 0


def sneg_level(cm):
    """Raven novega snega v dolini po dnevni količini (cm); None = ni podatka."""
    if cm is None:
        return None
    return sum(1 for b in SNEG_CM_BANDS if cm >= b)


def megla_level(top_m, has_inversion):
    """Raven jutranje inverzije po zgornji meji megle; brez inverzije 0."""
    if not has_inversion or top_m is None:
        return 0
    return 1 + sum(1 for b in MEGLA_TOP_BANDS if top_m >= b)


def _oklepaj(names):
    return ", ".join(names[:-1]) + " in " + names[-1] if len(names) > 1 else (names[0] if names else "")


def zima_ocene(data):
    """{slug: [{date, lvl, reasons}]} za štiri zimska opozorila iz data/winter-data.json (čista funkcija, preizkusi jo
    test_zima_alarm.py). Dan brez podatka izpustimo -- worker ga ne more oceniti in obvestila ne pošlje."""
    out = {k: [] for k in ZIMA_ALERTS}
    for d in (data.get("black_ice_outlook") or {}).get("daily") or []:
        out["zima-poledica"].append({"date": d["date"], "lvl": _rank(d["level"]), "reasons": []})
    for d in (data.get("freezing_rain") or {}).get("daily") or []:
        out["zima-zled"].append({"date": d["date"], "lvl": _rank(d["level"]), "reasons": []})
    for d in (data.get("snow_line") or {}).get("daily") or []:
        lvl = sneg_level(d.get("cm_at_station"))
        if lvl is None:
            continue
        why = []
        if lvl:
            why.append(f"v dolini po oceni {num(d['cm_at_station'], 1)} cm novega snega")
            if d.get("line_m") is not None:
                why.append(f"meja sneženja do {d['line_m']} m")
        out["zima-sneg"].append({"date": d["date"], "lvl": lvl, "reasons": why})
    fog = data.get("fog") or {}
    locs = fog.get("locations") or []
    for d in fog.get("daily") or []:
        top = d.get("top_m")
        lvl = megla_level(top, d.get("has_inversion"))
        why = []
        if lvl:
            above = [l["name"] for l in locs if l["elevation_m"] >= 1000 and l["elevation_m"] > top]
            why.append(f"megla do približno {top} m")
            if above:
                why.append(f"nad njo: {_oklepaj(above)}")
        out["zima-megla"].append({"date": d["date"], "lvl": lvl, "reasons": why})
    return out


def write_zima_ocene(data, path=None):
    """Zapiše data/zima-ocene.json, ki ga bere worker; vrne število zapisanih strani."""
    path = path or ZIMA_OCENE_FILE
    try:
        os.remove(path)                    # datoteka je izpeljana v celoti iz winter-data.json, ostanki starih strani nimajo smisla
    except OSError:
        pass
    n = 0
    for slug, days in zima_ocene(data).items():
        if not days:
            continue
        c = ZIMA_ALERTS[slug]
        D.write_summary(slug, c["short"], c["url"], c["levels"], days, path=path)
        n += 1
    return n


def alert_block(slug):
    """CSS + gradnik + skript opozorila za eno od zimskih strani."""
    c = ZIMA_ALERTS[slug]
    return D.ALERT_CSS + "\n" + D.alert_html(slug, c["short"], c["levels"], c["opts"]) + "\n" + D.alert_script(slug)


def with_alert(body, slug):
    """Gradnik opozorila vstavi tik pred povezavo »Nazaj« (ob nezanesljivih podatkih strani ne podira)."""
    marker = '  <a class="back-link"'
    i = body.rfind(marker)
    return body if i < 0 else body[:i] + alert_block(slug) + "\n" + body[i:]


def hub_alerts_html():
    items = "".join(f'<li><a href="{c["url"]}#ov-alert">{c["short"]}</a></li>' for c in ZIMA_ALERTS.values())
    return ('  <h2>Opozorila na telefon</h2>\n'
            '  <p class="archive-intro">Sami nastavite, kdaj želite obvestilo: na straneh spodaj izberete raven in dan, '
            'mi pa vam ga pošljemo, ko ocena ustreza. Modelska napoved, ne uradno opozorilo.</p>\n'
            f'  <ul>{items}</ul>')


# ── /zima/meja-snezenja/ ─────────────────────────────────────────────────

def snow_line_kratko(data):
    """»Na kratko« (Zgornja Savinjska dolina) za /zima/meja-snezenja/: številke so iz data/winter-data.json (isti vir kot stran),
    nič ni vtipkano. Brez meje sneženja bloka ni."""
    snow = data["snow_line"]
    line_m, fc_m = snow.get("current_line_m"), snow.get("forecast_24h_m")
    if line_m is None:
        return ""
    st_elev = seo.ELEV
    parts = [f'meja sneženja v Zgornji Savinjski dolini je zdaj {line_phrase(line_m, html=True)}']
    if fc_m is not None and abs(fc_m - line_m) >= 100:
        parts[0] += f', v naslednjih 24 h {"naraste" if fc_m > line_m else "se spusti"} na {fc_m} m'
    if st_elev <= line_m - SNOW_MIX_HALF_M:
        parts.append(f'na Rečici ob Savinji ({st_elev} m) zato pada dež, ne sneg')
    elif st_elev >= line_m + SNOW_MIX_HALF_M:
        parts.append(f'sneži tudi na Rečici ob Savinji ({st_elev} m)')
    else:
        parts.append(f'na Rečici ob Savinji ({st_elev} m) pada dež s snegom')
    by = {b["elevation_m"]: b["cm"] for b in snow.get("expected_cm_by_elevation", [])}
    snowy = [(e, c) for e, c in sorted(by.items()) if c and c >= 0.5]
    if snowy:
        e, c = snowy[0]
        parts.append(f'prvi višinski pas z vsaj 0,5 cm novega snega v 24 h je {e} m ({num(c, 1)} cm)')
    else:
        parts.append('v nobenem od spremljanih višinskih pasov ni pričakovanega novega snega (≥ 0,5 cm v 24 h)')
    return ('  <p class="archive-intro tnc-answer"><strong>Na kratko:</strong> ' + '; '.join(parts) +
            '. Modelska ocena iz napovedi Open-Meteo, ne uradno opozorilo ARSO.</p>')


def snow_line_days_html(snow):
    """Tabela za naslednje 3 dni (besedilo, ki ga vidijo tudi iskalniki; graf je samo SVG). Najnižja meja dneva je
    tista, ki odloča, ali sneži v dolini; nov sneg je modelska ocena za postajo."""
    days = [d for d in (snow.get("daily") or []) if d.get("line_m") is not None][:3]
    if len(days) < 2:
        return ""
    rows = "\n".join(
        f'      <tr><th>{fmt_day(d["date"])}</th><td>najnižja meja {d["line_m"]} m · nov sneg na Rečici '
        f'({seo.ELEV} m) {num(d["cm_at_station"], 1)} cm</td></tr>' for d in days)
    return f'''  <h2>Napoved meje sneženja za naslednje dni, Zgornja Savinjska dolina</h2>
  <table class="stats">
{rows}
  </table>
  <p class="muted-note">Najnižja meja sneženja tistega dne (ura z najhladnejšim zrakom na višini). Nov sneg je
  modelska ocena za postajo; brez padavin ga ni, ne glede na mejo.</p>'''


def snow_line_places_html(data):
    """Kje v dolini bi ob trenutni meji padal sneg in kje dež (samo, če padavine so)."""
    line_m = data["snow_line"].get("current_line_m")
    locs = [l for l in (data.get("locations") or []) if l.get("elevation_m") is not None]
    if line_m is None or not locs:
        return ""

    def what(e):
        if e >= line_m + SNOW_MIX_HALF_M:
            return "sneg"
        if e <= line_m - SNOW_MIX_HALF_M:
            return "dež"
        return "dež s snegom"

    rows = "\n".join(f'      <tr><th>{l["name"]} ({l["elevation_m"]} m)</th><td>{what(l["elevation_m"])}</td></tr>'
                     for l in sorted(locs, key=lambda l: l["elevation_m"]))
    return f'''  <h2>Kje v dolini sneži in kje dežuje</h2>
  <p class="archive-intro">Ob trenutni meji sneženja ({line_m} m{' = do dna doline in nižje' if line_m is not None and line_m <= 0 else ''}), če bi padavine bile zdaj:</p>
  <table class="stats">
{rows}
  </table>'''


def build_snow_line_body(data):
    snow = data["snow_line"]
    line_m = snow.get("current_line_m")
    fc_m = snow.get("forecast_24h_m")
    conf = snow.get("confidence")

    if line_m is None:
        hero_sub, cipi = "Meja sneženja trenutno ni na voljo — poskusi znova pozneje.", []
    else:
        trend = ""
        if fc_m is not None and line_m is not None:
            diff = fc_m - line_m
            if abs(diff) >= 100:
                trend = f" V naslednjih 24 h se pričakuje premik na {fc_m} m ({'dvig' if diff > 0 else 'spust'})."
        # Zanesljivost prikažemo samo, kadar je meja dovolj nizko, da je sploh
        # relevantna za spremljane pasove (do 1600 m) — nad tem je "nizka
        # zanesljivost" pri 4000+ m samo zmedla bi bralca brez razloga.
        conf_txt = f" ({CONF_LABEL.get(conf, 'ocena')})" if conf and line_m <= 2000 else ""
        if conf_txt and line_m <= 0:
            conf_txt = f", {CONF_LABEL.get(conf, 'ocena')}"  # fraza za 0 m je že v oklepaju
        hero_sub = f'Trenutna meja sneženja je {line_phrase(line_m, html=True).rstrip()}.{trend}'.replace('m.</strong>.', 'm.</strong>').replace('m..', 'm.')
        cipi = [(conf_txt.strip(" (),"), None)] if conf_txt else []

    kratko = snow_line_kratko(data)
    rows = []
    for b in snow["expected_cm_by_elevation"]:
        rows.append(f'      <tr><th>{b["elevation_m"]} m n. m.</th><td>{num(b["cm"], 1)} cm v naslednjih 24 h</td></tr>')
    table = '  <table class="stats">\n' + "\n".join(rows) + "\n  </table>"

    daily = snow.get("daily") or []
    chart = daily_line_chart_svg([d["date"] for d in daily], [d["line_m"] for d in daily], unit=" m")
    chart_html = (f'  <h2>Trend meje sneženja (7 dni)</h2>\n  {chart}'
                   '<p class="muted-note">Nižja črta = meja sneženja se spusti niže = '
                   'sneg je verjetnejši na nižjih legah tisti dan.</p>' if chart else "")

    st_elev = seo.ELEV
    slo_pts, slo_stamp = sneg.load_points()
    faq = sneg.snow_line_faq(slo_pts, slo_stamp) + [
        ("Do katere višine bo snežilo?",
         "Meja sneženja za Zgornjo Savinjsko dolino je na vrhu te strani, napoved za naslednje dni pa v tabeli. "
         f"Nad mejo padavine padajo kot sneg, pod njo kot dež, v pasu približno {SNOW_MIX_HALF_M} m okoli "
         "nje pa kot dež s snegom. Sneg pa pade samo, če so padavine: meja sama po sebi ni napoved sneženja."),
        ("Kdaj sneži tudi v dolini, na Rečici ob Savinji?",
         f"Takrat, ko meja sneženja pade na višino dna doline ({st_elev} m) ali pod njo in so padavine. Dokler je meja "
         f"nad dolino, pada na Rečici dež, nad mejo pa sneg; v pasu približno {SNOW_MIX_HALF_M} m okoli meje "
         f"pada mešano. To je modelska ocena in ne uradna napoved."),
        ("Kaj pomeni »meja sneženja«?", "To je nadmorska višina, nad katero padavine padajo kot sneg. "
         "Izračunamo jo iz ničte izoterme (višina, kjer je zrak 0 °C; Open-Meteo), znižane za "
         f"{SNOW_OFFSET_M} m. Pod to mejo pada dež, tik ob njej pa mešano."),
        ("Zakaj meja sneženja ni enaka višini, kjer je 0 °C?",
         "Snežinke se ob padanju skozi zrak nad 0 °C topijo, pri tem pa zrak okoli sebe ohladijo, zato lahko "
         "sneg pade tudi nekaj sto metrov pod višino ničte izoterme. Koliko natanko, je odvisno od vlage in "
         f"jakosti padavin. Mi uporabljamo poenostavitev, stalnih {SNOW_OFFSET_M} m; v resnici je razlika lahko "
         "manjša ali večja."),
        ("Kako se meja sneženja spreminja čez dan?",
         "Spreminja se z zračno maso: ob prehodu hladne fronte se lahko spusti, ob dotoku toplega zraka dvigne, "
         "v nekaj urah tudi za več sto metrov. Zato tabela po dnevih kaže najnižjo mejo tistega dne, ta pa je "
         "za sneg v dolini odločilna."),
        ("Kako zanesljiva je napoved meje sneženja?",
         "Uporabljamo en model (Open-Meteo) in poenostavljen približek (razmerje padavine : sneg približno 1 mm : 1 cm, "
         f"meja {SNOW_OFFSET_M} m pod ničto izotermo), ne uradne mikrofizike padavin. Oznaka zanesljivosti na vrhu "
         "pove samo, kako se meja v 24 urah spremeni; podrobnosti so v razdelku »Kako zanesljiva je ocena meje sneženja«. "
         "Za odločitve z visokim tveganjem (gorske ture, prevoznost) preveri tudi uradno napoved ARSO."),
        ("Kje lahko vidim, kje trenutno sneži?",
         "Sneženje po vsej Sloveniji, po urah in do 48 ur naprej, kaže <a href=\"/zima/snezna-karta/\">snežna karta</a>. "
         "Sneg po Alpah, kamere in izmerjeno višino odeje ARSO kaže <a href=\"/snegofili/\">Snegofili</a>, "
         "opažanja bralcev pa <a href=\"/zima/sneg-porocila/\">Ali je pri vas sneg?</a>."),
        ("Kakšna je meja sneženja na Golteh ali Menini planini?",
         "Meja sneženja je ena vrednost za vso dolino: če je pod višino gore, na vrhu sneži. Tabela pokaže pričakovan "
         "sneg po višinskih pasovih (pasova 1200 m in 1600 m obkrožata Golte in Menino planino). Temperaturo, veter in "
         "ničto izotermo na višini vrha pokaže stran <a href=\"/vreme-v-gorah/\">Vreme v gorah</a>, "
         "novi sneg na smučiščih pa <a href=\"/snegofili/\">Snegofili</a>."),
    ]
    if conf:
        conf_note = (f"Oznaka zanesljivosti ({CONF_LABEL.get(conf, 'ocena')}) je naša preprosta ocena: koliko se meja "
                     f"v naslednjih 24 urah spremeni. Premik do {CONF_SWING_HIGH_M} m pomeni visoko zanesljivost, do "
                     f"{CONF_SWING_MID_M} m srednjo, več kot to nizko. Hiter premik pomeni, da se razmere spreminjajo in je "
                     "čas prehoda iz dežja v sneg manj gotov. To ni statistična verjetnost.")
    else:
        conf_note = "Oznake zanesljivosti trenutno ni, ker napoved meje za naslednjih 24 ur ni na voljo."
    days_html = snow_line_days_html(snow)
    places_html = snow_line_places_html(data)

    return stran(data, "Meja sneženja", "Meja sneženja danes in jutri", "Zgornja Savinjska dolina, zdaj", (num(line_m, 0), "m") if line_m is not None else ("Ni podatka", ""), cipi,
                 hero_sub, f'''{kratko}
  <p class="archive-intro">Do katere višine bo snežilo in kdaj sneži tudi v dolini: meja sneženja po Sloveniji,
  za Zgornjo Savinjsko dolino pa tudi napoved za naslednje dni in pričakovan sneg po višinskih pasovih. Za sneženje po vsej Sloveniji po urah je
  <a href="/zima/snezna-karta/">snežna karta</a>, za sneg po Alpah, kamere in izmerjeno odejo
  <a href="/snegofili/">Snegofili</a>, za vrhove nad dolino pa <a href="/vreme-v-gorah/">Vreme v gorah</a>
  (Golte, Menina planina, Smrekovec, Raduha).</p>
{sneg.snow_line_html(slo_pts, slo_stamp)}
{days_html}
{places_html}
  <h2>Pričakovan sneg po višinskih pasovih (naslednjih 24 h)</h2>
{table}
{chart_html}
  <h2>Kako zanesljiva je ocena meje sneženja</h2>
  <p class="archive-intro">{conf_note} Meja je izpeljana iz enega modela, zato je napoved toliko zanesljiva kot ta model.
  Kako se modeli razlikujejo pri temperaturi in padavinah, pokaže stran
  <a href="/primerjava-modelov/">Primerjava modelov</a>; uradna opozorila so na strani
  <a href="/nevihte/">Opozorila ARSO</a>.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Ocena Meteoreca iz javne napovedi Open-Meteo, ne uradno opozorilo ARSO. Meja
  sneženja je regionalna vrednost in se znotraj dolinskega dna Zgornje Savinjske doline ne razlikuje
  pomembno med kraji — razlika je v nadmorski višini, ne v legi.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', visine_os(line_m), ()), faq


# ── /zima/poledica/ ──────────────────────────────────────────────────────

def build_black_ice_body(data):
    locations = data["locations"]
    worst_loc = max(locations, key=lambda l: ["nizko", "srednje", "visoko"].index(l["indices"]["black_ice"]["risk_level"]))
    worst_level = worst_loc["indices"]["black_ice"]["risk_level"]
    hero_sub = (f"V naslednjih 36 h ni povečanega tveganja poledice v dolini."
                if worst_level == "nizko" else
                f"V naslednjih 36 h je najbolj izpostavljen kraj <b>{worst_loc['name']}</b>.")
    rows = []
    for loc in locations:
        bi = loc["indices"]["black_ice"]
        hours = fmt_ure(bi["risk_hours"][:4]) if bi["risk_hours"] else "—"
        detail = (f'{risk_badge(bi["risk_level"])} — cestišče ~{num(bi["ground_temp_c"], 1)} °C, '
                   f'rosišče {num(bi["dew_point_c"], 1)} °C. Ure tveganja: {hours}.'
                   if bi["ground_temp_c"] is not None else risk_badge(bi["risk_level"]))
        rows.append(f'      <tr><th>{loc["name"]} ({loc["elevation_m"]} m)</th><td>{detail}</td></tr>')
    table = '  <table class="stats">\n' + "\n".join(rows) + "\n  </table>"

    micro_items = "\n".join(f'    <li><strong>{l["name"]}:</strong> {l["microclimate"]}</li>' for l in locations)

    outlook = (data.get("black_ice_outlook") or {}).get("daily") or []
    outlook_html = ""
    if outlook:
        outlook_html = f'  <h2>7-dnevni pregled (najslabši kraj tisti dan)</h2>\n  {dnevi_tveganja(outlook)}'

    faq = [
        ("Je to uradno opozorilo ARSO?", "Ne. To je Meteorecov lasten kriterij (ocenjena temperatura cestišča "
         "proti rosišču, iz javne napovedi Open-Meteo) — enako poimenovana previdnostna opomba kot pri "
         "MeteoGasilcu, ne uradna prometna informacija. Za uradna opozorila in stanje cest preveri ARSO in "
         "promet.si."),
        ("Zakaj se ocena razlikuje po krajih, čeprav so si blizu?", "Ker uporablja dokumentirane mikroklimatske "
         "razlike med kraji v dolini (glej spodaj) in nadmorsko višino — ne isto številko za vso dolino."),
        ("Zakaj so mostovi posebej omenjeni?", "Mostovi in nadvozi se ohlajajo z obeh strani (zgoraj in "
         "spodaj) in zato zmrznejo prej kot cestišče na tleh — splošno znano pravilo cestne meteorologije, ne "
         "izračunano posebej za vsak most."),
    ]

    return stran(data, "Poledica", "Tveganje poledice — Zgornja Savinjska dolina", "Tveganje poledice, naslednjih 36 ur", (BESEDA[worst_level], ""), [("Ocena, ne uradno opozorilo", f"--s{STOPNJA[worst_level]}")],
                 hero_sub, f'''  <h2>Ocena po krajih (naslednjih 36 h)</h2>
{table}
{outlook_html}
  <h2>Mikroklima po krajih</h2>
  <ul>
{micro_items}
  </ul>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Ocena upošteva samo sevalno ohlajanje cestišča (oblačnost, veter, temperatura,
  rosišče) — ne posipa, prometne obremenitve ali dejanskega stanja vozišča. Vedno preveri tudi uradna
  opozorila ARSO na <a href="/nevihte/">strani opozoril</a>.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', "", ()), faq


# ── /zima/zled/ ──────────────────────────────────────────────────────────

ARSO_SOUNDING_IMG = "https://meteo.arso.gov.si/uploads/probase/www/aviation/observ/upper/graphic/sigps_ljubljana-bezigrad.png"


def build_zled_body(data):
    fr = data.get("freezing_rain") or {}
    level = fr.get("level", "nizko")
    hours = fr.get("hours") or []
    if level == "nizko":
        hero_sub = "V naslednjih 48 h model ne kaže pogojev za žled (dež pri tleh pod ničlo, nad njimi pa topla plast)."
    else:
        hero_sub = (f"V naslednjih 48 h so po modelu možni pogoji za žled. "
                    f"Ure: {fmt_ure(hours[:6])}"
                    f"{' …' if len(hours) > 6 else ''}. Največ {num(fr.get('peak_precip_mm', 0), 1)} mm na uro.")
    outlook = fr.get("daily") or []
    outlook_html = ""
    if outlook:
        outlook_html = f'  <h2>7-dnevni pregled</h2>\n  {dnevi_tveganja(outlook)}'

    faq = [
        ("Kaj je žled in kako se razlikuje od poledice?",
         "Žled nastane, ko dež ali pršeč dež pade na podhlajena tla in drevesa ter takoj zmrzne v plast ledu. "
         "Poledica je širši pojem: zmrznjena površina po vseh poteh, tudi po sevalnem ohlajanju ob jasni noči "
         "(to ocenjuje stran Poledica). Žled je redkejši, a veliko bolj nevaren — v žledolomu 2014 je ob "
         "prelomu januarja in februarja prizadel več kot polovico površine slovenskih gozdov."),
        ("Kako beremo, ali bo žled, na vertikalni sondaži?",
         "Iščemo tri stvari: pri tleh temperatura pod 0 °C, nad njo plast s temperaturo nad 0 °C (tam se "
         "sneg stopi v dež) in vlažen zrak, ki dež vzdržuje. Če je pod ničlo vsa višina, pada sneg; če je nad "
         "ničlo že pri tleh, pada navaden dež."),
        ("Ali je ta ocena uradno opozorilo?",
         "Ne. To je modelski pokazatelj iz javne napovedi Open-Meteo za Rečico ob Savinji. Ne napove "
         "debeline ledu in ne zajame lokalnih razlik v dolini. Uradna opozorila izdaja ARSO — preveri jih "
         "pred potjo."),
        ("Zakaj vidim ob dežju pod ničlo včasih nizko tveganje?",
         "Ker model potrebuje hkrati mraz pri tleh, toplo plast nad njimi in vsaj 0,1 mm padavin na uro. "
         "Če nobenega pogoja ni, je tveganje nizko, tudi če je zunaj mrzlo."),
    ]

    return stran(data, "Žled", "Žled — nevarnost dežja, ki zmrzuje", "Tveganje žledu, naslednjih 48 ur", (BESEDA.get(level, "Ni podatka"), ""), [("Modelski pokazatelj, ne uradno opozorilo", f"--s{STOPNJA.get(level, 0)}")],
                 hero_sub, f'''{outlook_html}
  <h2>Vertikalna sondaža nad Ljubljano</h2>
  <p class="archive-intro">Balon se spusti iz Ljubljane (Bežigrad) in izmeri temperaturo, vlago ter veter po
  višini (<a href="/slovar/vertikalna-sondaza/">kako beremo vertikalno sondažo</a>). Na sliki spodaj poglej, ali je pri tleh pod ničlo, nad tem pa topla plast — to je tipična
  »recepta« za žled. Sondaža je za Ljubljano, ne za Rečico, zato je lahko v naši dolini ob jasni noči pri tleh
  hladneje.</p>
  <p><img src="{ARSO_SOUNDING_IMG}" alt="Vertikalna sondaža atmosfere nad Ljubljano (ARSO)" loading="lazy"
    width="800" height="800" style="max-width:100%;height:auto;border-radius:8px;background:#fff"></p>
  <p class="muted-note">Vir: <a href="https://meteo.arso.gov.si/met/sl/aviation/" target="_blank" rel="noopener">ARSO — Agencija RS za okolje</a>,
  radiosondaža Ljubljana. Čas meritve je izpisan na sliki.</p>
  <h2>Kako nastane žled</h2>
  <p class="archive-intro">Pri nas ga najpogosteje povzroči <strong>temperaturna inverzija</strong>: ob tleh se
  zadržuje hladen zrak pod lediščem, z jugozahoda pa nad njim priteka toplejši in zelo vlažen zrak. Padavine
  nastanejo kot sneg, v topli plasti se stalijo v dež, v hladni plasti tik nad tlemi pa se dežne kapljice podhladijo
  in ob stiku s tlemi, cestami, vejami ali žicami zmrznejo. Kjer je hladna plast debelejša, kapljice zmrznejo že
  v zraku in padejo kot ledena zrna.</p>
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Pogoji za oceno: temperatura pri tleh ≤ {num(FR_T2M, 0)} °C, topla plast
  (≥ {num(FR_WARM)} °C na 925 ali 850 hPa) in vsaj {num(FR_PRECIP)} mm padavin na uro; od {num(FR_HIGH)} mm na uro je tveganje
  »visoko«. Ni uradno opozorilo — preveri <a href="https://meteo.arso.gov.si/met/sl/warning/" target="_blank"
  rel="noopener">opozorila ARSO</a> in <a href="/nevihte/">stran opozoril</a>. Za poledico po sevalnem
  ohlajanju glej <a href="/zima/poledica/">Poledica</a>.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', "", (), cas=fr.get("generated_at_local")), faq


# ── /zima/kurilni-semafor/ ────────────────────────────────────────────────

def build_heating_index_body(data):
    heating = data.get("heating_index") or {}
    level = heating.get("level")
    strength = heating.get("inversion_strength_c")
    wind = heating.get("wind_kmh")
    hours = fmt_ure(heating["risk_hours"][:4]) if heating.get("risk_hours") else "—"

    if level is None:
        hero_sub = "Ocena trenutno ni na voljo — poskusi znova pozneje."
    else:
        hero_sub = (f'{heating.get("advice", "")} '
                    f'Najslabše je {hours}: ocenjena jakost inverzije {num(strength, 1)} °C, veter {num(wind, 1)} km/h.')

    daily = heating.get("daily") or []
    chart = daily_bar_chart_svg([d["date"] for d in daily], [d["inversion_strength_c"] for d in daily],
                                 [d["level"] for d in daily], unit=" °C")
    chart_html = (f'  <h2>7-dnevni pregled jakosti inverzije</h2>\n  {chart}'
                   '<p class="muted-note">Višji stolpec = močnejša inverzija tisti dan '
                   '(izven poldanskih ur) — 🟢 nizko · 🟡 srednje · 🔴 visoko tveganje.</p>' if chart else "")

    faq = [
        ("Kaj je temperaturna inverzija?", "Stanje, ko je zrak više toplejši kot pri tleh — obrnjeno od "
         "običajnega. Topel zrak deluje kot pokrov in prepreči mešanje: dim iz dimnikov in izpušni plini "
         "ostanejo ujeti v dolini namesto da bi se razredčili navzgor."),
        ("Zakaj je pomembna za kurjenje?", "Ob močni inverziji in mirnem vetru se dim iz kurjenja slabo "
         "razprši in se v dolini kopiči — to poslabša kakovost zraka za vse. Ocena zato svetuje previdnost "
         "ali odlog kurjenja, ne prepoveduje ga."),
        ("Kako je izračunano?", "Iz primerjave temperature na postaji s temperaturo na 925/850/700 hPa "
         "(Open-Meteo) — če je više topleje, gre za inverzijo. Ta izračun je nov (v repozitoriju ni obstajal "
         "prej) in je ocena, ne uradna meritev prevetrenosti."),
        ("Ali to pove, kako onesnažen je zrak zdaj?", "Ne — za dejanske koncentracije delcev (PM10, PM2,5) "
         "in cvetni prah glej <a href=\"/kakovost-zraka/\">/kakovost-zraka/</a>. Ta stran meri samo, kako "
         "dobro se zrak giblje, ne kaj je trenutno v njem."),
    ]

    return stran(data, "Kurilni semafor", "Kurilni semafor — Zgornja Savinjska dolina", "Tveganje slabe prevetrenosti", (BESEDA.get(level, "Ni podatka"), ""), [("Prevetrenost za kurjenje", f"--s{STOPNJA[level]}")] if level in STOPNJA else [],
                 hero_sub, f'''{chart_html}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Ocena Meteoreca iz javne napovedi Open-Meteo, ne uradno opozorilo ali predpis o
  kurjenju. Za dejansko kakovost zraka glej <a href="/kakovost-zraka/">/kakovost-zraka/</a>, za uradna
  opozorila ARSO <a href="/nevihte/">stran opozoril</a>.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', "", ()), faq


# ── /zima/nad-meglo/ ──────────────────────────────────────────────────────

def fog_ladder_html(fog):
    """Kraji, razvrščeni po nadmorski višini, s prelomno črto pri pričakovani
    meji megle — grafičen odgovor na "kje bo jutri sonce?" namesto gole
    tabele (glej uporabnikov predlog: "Nad meglo je super feature, daj mu
    več prostora"). Uporabi fog["locations"] tak, kot ga vrne compute_fog
    (postaja + NEARBY_TOWNS + HIGH_POINTS, glej winter_engine.py) — brez
    lastnega, ožjega izbora krajev."""
    if not fog or not fog.get("has_inversion"):
        return ""
    locs = sorted(fog["locations"], key=lambda l: l["elevation_m"], reverse=True)
    top = fog["top_m"]
    rows, divider_done = [], False
    for l in locs:
        if not divider_done and l["elevation_m"] <= top:
            rows.append(f'<div class="zima-fog-line">☁️ zgornja meja megle/oblačnosti — ~{top} m n. m.</div>')
            divider_done = True
        icon = "☀️" if l["above"] else "🌫️"
        cls = "" if l["above"] else " below"
        rows.append(f'<div class="zima-fog-row{cls}"><span>{icon} {l["name"]}</span>'
                     f'<span class="zima-fog-elev">{l["elevation_m"]} m</span></div>')
    if not divider_done:
        rows.append(f'<div class="zima-fog-line">☁️ zgornja meja megle/oblačnosti — ~{top} m n. m.</div>')
    return '  <div class="zima-fog-ladder">' + "".join(rows) + '</div>'


def build_fog_body(data):
    fog = data.get("fog")
    ladder = ""

    if not fog:
        hero_sub = "Ocena trenutno ni na voljo — poskusi znova pozneje."
    elif not fog.get("has_inversion"):
        hero_sub = ("Jutri zjutraj ni pričakovane pomembne temperaturne inverzije — "
                     "megla v dolini ni verjetna.")
    else:
        hero_sub = (f'{fmt_day(fog["morning_date"]).capitalize()} zjutraj je pričakovana zgornja meja '
                     f'megle/nizke oblačnosti pri približno <strong>{fog["top_m"]} m n. m.</strong>')
        ladder = ('  <h2>Kje bo jutri sonce?</h2>\n' + fog_ladder_html(fog)
                   + f'\n  <p class="muted-note">Za dejanske razmere v gorah preveri tudi '
                     f'<a href="{seo.ARSO_MOUNTAIN_FORECAST}" rel="nofollow">uradno gorsko napoved ARSO</a>.</p>')

    daily = fog.get("daily") if fog else []
    chart = daily_line_chart_svg([d["date"] for d in (daily or [])], [d["top_m"] for d in (daily or [])], unit=" m")
    chart_html = (f'  <h2>Trend jutranje meje megle (7 dni)</h2>\n  {chart}'
                   '<p class="muted-note">Prekinjena črta = tisto jutro ni pričakovane '
                   'pomembne inverzije, megla torej ni verjetna.</p>'
                   if chart else "")

    faq = [
        ("Kaj pomeni »nad meglo«?", "Da je kraj po oceni više od pričakovane zgornje meje jutranje "
         "temperaturne inverzije — v resnični megli/nizki oblačnosti torej morda ne bi bil, ampak nad njo, "
         "na soncu."),
        ("Od kod nadmorske višine za Golte, Menino, Smrekovec in Raduho?", "Iz objavljenih/preverjenih "
         "podatkov, ki jih na strani že uporablja igra Termika (koridorji jadralnega letenja) — ne iz "
         "surovega Elevation API-ja, ki gorske vrhove napačno splošči (npr. Golte na 705 m namesto pravih "
         "~1400 m). Za dejanski pogled uporabi tudi spletno kamero na naslovni strani (napredni pogled → "
         "Zgornja Savinjska/Logarska dolina)."),
        ("Kako natančna je ocena?", "Meri temperaturno inverzijo iz regionalnega profila (Open-Meteo), ne "
         "dejanske megle — resnična megla je odvisna tudi od vlage in se lahko krajevno razlikuje. Vzemi jo "
         "kot grobo usmeritev, ne zagotovilo."),
    ]

    return stran(data, "Nad meglo", "Nad meglo — Zgornja Savinjska dolina", "Zgornja meja jutranje megle", (num(fog["top_m"], 0), "m") if fog and fog.get("has_inversion") else ("Brez megle" if fog else "Ni podatka", ""), [],
                 hero_sub, f'''{ladder}
{chart_html}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Ocena Meteoreca iz javne napovedi Open-Meteo (temperaturni profil), ne meritev
  megle. Za živo sliko preveri spletne kamere na naslovni strani.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', visine_os(fog["top_m"]) if fog and fog.get("has_inversion") else "", ()), faq


# ── /zima/snezna-odeja/ ───────────────────────────────────────────────────

def build_snowpack_body(data):
    snowpack = data.get("snowpack") or {}
    by_elev = snowpack.get("by_elevation") or []
    station_row = next((b for b in by_elev if b["elevation_m"] == seo.ELEV), None)

    if station_row is None:
        hero_sub = "Ocena trenutno ni na voljo — poskusi znova pozneje."
    else:
        hero_sub = (f'Tekoča ocena na postaji: <strong>{num(station_row["depth_cm"], 0)} cm</strong>. '
                    f'V naslednjih 7 dneh je pričakovanih še do {num(station_row["new_snow_7d_cm"], 1)} cm '
                    f'novega snega (brez upoštevanega taljenja).')

    rows = []
    for b in by_elev:
        rows.append(f'      <tr><th>{b["elevation_m"]} m n. m.</th>'
                     f'<td>{num(b["depth_cm"], 0)} cm zdaj · +{num(b["new_snow_7d_cm"], 1)} cm v 7 dneh</td></tr>')
    table = '  <table class="stats">\n' + "\n".join(rows) + "\n  </table>"

    faq = [
        ("Ali je to izmerjena snežna odeja?", "Ne — postaja IREICA1 nima senzorja za sneg ali tla. To je "
         "TEKOČA OCENA iz poenostavljenega modela: vsak dan prišteje pričakovan nov sneg in odšteje taljenje "
         "(degree-day model — vsaka stopinja nad 0 °C stopi približno 0,6 cm snega), izračunano iz javne "
         "napovedi Open-Meteo."),
        ("Zakaj se lahko ocena čez sezono zmoti?", "Ker nima kontrolne točke (meritve), s katero bi se "
         "vsakič znova umerila — majhne napake se dan za dnem seštevajo. Najbolj zanesljiva je kmalu po "
         "sveže zapadlem snegu, manj proti koncu dolge zime brez padavin."),
        ("Zakaj je »novi sneg v 7 dneh« ločeno število od trenutne odeje?", "Ker prvo NE upošteva "
         "vmesnega taljenja (bruto pričakovana količina), drugo pa je tekoča neto ocena — sešteti v eno "
         "število bi bilo zavajajoče, če vmes pride otoplitev."),
    ]

    return stran(data, "Snežna odeja", "Snežna odeja — Zgornja Savinjska dolina", f"Ocena snežne odeje na Rečici ({seo.ELEV} m)", (num(station_row["depth_cm"], 0), "cm") if station_row else ("Ni podatka", ""), [("Modelirano, ni meritev", None)],
                 hero_sub, f'''  <h2>Po višinskih pasovih</h2>
{table}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Modelirana ocena Meteoreca (degree-day model iz javne napovedi Open-Meteo), NI
  meritev — postaja nima senzorja za sneg/tla. Vzemi kot grobo usmeritev, ne natančno število.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', "", ()), faq


# ── /zima/prevoznost-prelazov/ ────────────────────────────────────────────

def prelazi_n(n, spremljan=False):
    """»2 prelaza«, »3 prelazi«, »5 prelazov« (dvojina/množina)."""
    oblika = {1: ("prelaz", "spremljan"), 2: ("prelaza", "spremljana"),
              3: ("prelazi", "spremljani"), 4: ("prelazi", "spremljani")}.get(n % 100 if n % 100 < 5 else 0,
                                                                            ("prelazov", "spremljanih"))
    return f"{n} {oblika[1] + ' ' if spremljan else ''}{oblika[0]}"


def build_passes_body(data):
    passes = data.get("passes") or []

    known = [(p, p["weather"]) for p in passes if (p.get("weather") or {}).get("expected_snow_cm_24h") is not None]
    if known:
        worst_pass, worst_w = max(known, key=lambda pw: pw[1]["expected_snow_cm_24h"])
        hero_sub = (f'{prelazi_n(len(passes), True)}. Največ snega v naslednjih 24 h je pričakovanih na '
                    f'{worst_pass["name"]} ({worst_pass["elevation_m"]} m) — do '
                    f'{num(worst_w["expected_snow_cm_24h"], 1)} cm.')
    else:
        hero_sub = f'{prelazi_n(len(passes), True)} — vreme na višini trenutno ni na voljo.'

    rows = []
    for p in passes:
        w = p.get("weather") or {}
        weather_txt = (f'{num(w.get("temp_c"), 1)} °C, pričakovanih {num(w.get("expected_snow_cm_24h"), 1)} '
                        'cm snega v 24 h' if w.get("temp_c") is not None else "ni podatka")
        if p.get("status"):
            status_txt = f'{p["status"]} (preverjeno {fmt_day(p["status_checked"])})' if p.get("status_checked") else p["status"]
        else:
            status_txt = f'ni ročno preverjeno — glej <a href="{p["source"]}">vir</a>'
        joke_link = (' · <a href="https://crnivec.si/">(neuradna varianta: kako je čez Črnivec?)</a>'
                      if p["id"] == "crnivec" else "")
        rows.append(
            f'      <tr><th>{p["name"]} ({p["elevation_m"]} m)</th>'
            f'<td>{p["connects"]}<br>Vreme na tej višini: {weather_txt}.<br>Stanje: {status_txt}.{joke_link}</td></tr>'
        )
    table = '  <table class="stats">\n' + "\n".join(rows) + "\n  </table>" if rows else ""

    faq = [
        ("Je »stanje« uradna prometna informacija?", "Ne. Stanje je ročno vzdrževano polje (kot pri "
         "hidrantih v MeteoGasilcu) — dokler ga nihče ne preveri in vnese, stran to jasno pove, namesto da "
         "bi si izmislila »prevozno«. Za uradno stanje cest pred vožnjo preveri promet.si, AMZS ali DARS."),
        ("Kaj pomeni »vreme na tej višini«?", "Izračunana ocena (isti gradient in metoda za sneg kot na "
         "/zima/meja-snezenja/ in /zima/poledica/) — NE meritev na prelazu, ker tam ni postaje. Pove, kakšno "
         "vreme lahko pričakuješ, ne ali je cesta dejansko prevozna (sneg lahko počisti plug, poledica pa "
         "ostane kljub plusu na termometru)."),
        ("Od kod nadmorski višini in povezavi?", "S slovenske Wikipedije (Črnivec, Pavličevo sedlo) — "
         "preverjeni podatki, ne ocena. Viri so navedeni ob vsakem prelazu v tabeli."),
    ]

    return stran(data, "Prevoznost prelazov", "Prevoznost prelazov — Zgornja Savinjska dolina", "Največ novega snega na prelazih v 24 urah", (num(worst_w["expected_snow_cm_24h"], 1), "cm") if known else ("Ni podatka", ""), [("Vreme na višini, ne stanje ceste", None)],
                 hero_sub, f'''  <h2>Prelazi zdaj</h2>
{table}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{chr(10).join(f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)}
  </div>
  <p class="muted-note">Vreme na višini prelaza je ocena Meteoreca iz javne napovedi Open-Meteo — NI
  uradna prometna informacija in ne pove, ali je cesta dejansko odprta. Pred vožnjo čez prelaz vedno
  preveri promet.si, AMZS ali DARS.</p>
  <a class="back-link" href="/zima/">← Nazaj na Zimski nadzorni center</a>''', "", ()), faq


def main():
    data = load_json(DATA_PATH)
    if not data:
        print("✗ data/winter-data.json manjka -- najprej poženi tools/winter_engine.py.", file=sys.stderr)
        return 1

    # ── hub ──
    body, faq = build_hub_body(data)
    schema = "\n".join([
        seo.webpage_schema("/zima/", "MeteoZima — Zgornja Savinjska dolina",
                            "MeteoZima — zimski nadzorni center: meja sneženja in tveganje poledice za "
                            "Zgornjo Savinjsko dolino, iz meritev IREICA1 in javne napovedi.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell(HUB_TITLE, HUB_DESC,
                           "/zima/", schema + "\n" + snow_map_assets(), body, okvir="okolje", znamka="zima")
    seo.write_page("zima/index.html", html, force=True)
    print("  → zima/index.html")

    # ── meja-snezenja ──
    body, faq = build_snow_line_body(data)
    body = with_alert(body, "zima-sneg")
    _sl = data["snow_line"]
    _desc = ("Do katere višine bo snežilo? Meja sneženja za Zgornjo Savinjsko dolino: napoved za naslednje dni, "
             "sneg po višinskih pasovih in kje v dolini sneži. Modelska ocena.")
    if _sl.get("current_line_m") is not None:
        _lm = _sl["current_line_m"]
        if _lm <= 0:
            # 0 = spodnja omejitev (glej line_phrase): sneži do dna doline, ne »pri 0 m«
            _desc = ("Meja sneženja je zdaj v nižinah (do dna doline). Napoved po dneh in krajih, sneg po višinskih "
                     "pasovih: do katere višine bo snežilo. Modelska ocena.")
        else:
            _desc = (f"Meja sneženja je v Zgornji Savinjski dolini pri {_lm} m. Do katere višine bo snežilo po "
                     f"Sloveniji, napoved za naslednje dni in sneg po višinah. Modelska ocena.")
    assert len(_desc) <= 160, (len(_desc), _desc)
    schema = "\n".join([
        seo.webpage_schema("/zima/meja-snezenja/", SNOW_LINE_TITLE, _desc, date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Meja sneženja", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell(SNOW_LINE_TITLE, _desc, "/zima/meja-snezenja/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/meja-snezenja/index.html", html, force=True)
    print("  → zima/meja-snezenja/index.html")

    # ── poledica ──
    body, faq = build_black_ice_body(data)
    body = with_alert(body, "zima-poledica")
    schema = "\n".join([
        seo.webpage_schema("/zima/poledica/", "Tveganje poledice — Zgornja Savinjska dolina",
                            "Ocena tveganja poledice po krajih Zgornje Savinjske doline, iz meritev "
                            "IREICA1 in javne napovedi.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Poledica", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Poledica v Savinjski dolini: tveganje po krajih",
                           "Tveganje poledice za naslednjih 36 ur po krajih Zgornje Savinjske doline (Rečica, Mozirje, "
                           "Ljubno, Gornji Grad, Luče, Solčava) in 7-dnevni pregled. Modelska ocena, posodobljeno dnevno.",
                           "/zima/poledica/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/poledica/index.html", html, force=True)
    print("  → zima/poledica/index.html")

    # ── zled ──
    body, faq = build_zled_body(data)
    body = with_alert(body, "zima-zled")
    schema = "\n".join([
        seo.webpage_schema("/zima/zled/", "Žled: kdaj dež zmrzuje in ali ga bo v dolini",
                            "Modelski pokazatelj žleda za Rečico ob Savinji, vertikalna sondaža Ljubljana "
                            "(ARSO) in razlaga, kako nastane žled.",
                            date_published="2026-10-07", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Žled", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Žled: kdaj dež zmrzuje in ali ga bo v dolini",
                           "Modelski pokazatelj žleda za Rečico ob Savinji, vertikalna sondaža Ljubljana in "
                           "razlaga, kako nastane žled.",
                           "/zima/zled/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/zled/index.html", html, force=True)
    print("  → zima/zled/index.html")

    # ── kurilni-semafor ──
    body, faq = build_heating_index_body(data)
    schema = "\n".join([
        seo.webpage_schema("/zima/kurilni-semafor/", "Kurilni semafor — Zgornja Savinjska dolina",
                            "Ocena prevetrenosti za kurjenje na podlagi temperaturne inverzije v Zgornji "
                            "Savinjski dolini.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Kurilni semafor", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Kurilni semafor — Zgornja Savinjska dolina",
                           "Ocena prevetrenosti za kurjenje (temperaturna inverzija) za Zgornjo Savinjsko "
                           "dolino, posodobljeno dnevno.",
                           "/zima/kurilni-semafor/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/kurilni-semafor/index.html", html, force=True)
    print("  → zima/kurilni-semafor/index.html")

    # ── nad-meglo ──
    body, faq = build_fog_body(data)
    body = with_alert(body, "zima-megla")
    schema = "\n".join([
        seo.webpage_schema("/zima/nad-meglo/", "Nad meglo — Zgornja Savinjska dolina",
                            "Kateri kraji v Zgornji Savinjski dolini bodo jutri zjutraj po oceni nad "
                            "pričakovano meglo/nizko oblačnostjo.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Nad meglo", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Nad meglo — Zgornja Savinjska dolina",
                           "Ocena, kateri kraji v Zgornji Savinjski dolini bodo jutri zjutraj nad pričakovano "
                           "meglo, posodobljeno dnevno.",
                           "/zima/nad-meglo/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/nad-meglo/index.html", html, force=True)
    print("  → zima/nad-meglo/index.html")

    # ── snezna-odeja ──
    body, faq = build_snowpack_body(data)
    schema = "\n".join([
        seo.webpage_schema("/zima/snezna-odeja/", "Snežna odeja — Zgornja Savinjska dolina",
                            "Tekoča modelirana ocena snežne odeje po višinskih pasovih za Zgornjo Savinjsko "
                            "dolino.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Snežna odeja", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Snežna odeja v Savinjski dolini po višinah",
                           "Modelirana ocena snežne odeje v Zgornji Savinjski dolini po višinskih pasovih. "
                           "Postaja snega ne meri; ocena je iz padavin in temperature, posodobljeno dnevno.",
                           "/zima/snezna-odeja/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/snezna-odeja/index.html", html, force=True)
    print("  → zima/snezna-odeja/index.html")

    # ── prevoznost-prelazov ──
    body, faq = build_passes_body(data)
    schema = "\n".join([
        seo.webpage_schema("/zima/prevoznost-prelazov/", "Prevoznost prelazov — Zgornja Savinjska dolina",
                            "Vreme na višini gorskih prelazov (Črnivec, Pavličevo sedlo) okoli Zgornje "
                            "Savinjske doline.",
                            date_published="2026-09-20", date_modified=_dm(data)),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoZima", "/zima/"), ("Prevoznost prelazov", None)]),
        seo.faq_schema(faq),
    ])
    html = seo.page_shell("Prevoznost prelazov — Zgornja Savinjska dolina",
                           "Vreme na višini gorskih prelazov okoli Zgornje Savinjske doline, posodobljeno "
                           "dnevno.",
                           "/zima/prevoznost-prelazov/", schema, body, okvir="okolje", znamka="zima")
    seo.write_page("zima/prevoznost-prelazov/index.html", html, force=True)
    print("  → zima/prevoznost-prelazov/index.html")

    print(f"  → data/zima-ocene.json ({write_zima_ocene(data)} strani)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
