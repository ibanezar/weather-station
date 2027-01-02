#!/usr/bin/env python3
"""
tools/generate_biovreme_page.py — Biovreme pillar page

Generates /biovreme/index.html: a daily, non-diagnostic assessment of how
the weather may affect wellbeing, combining four factors —
zračni tlak (front passages), toplotna obremenitev, UV indeks in kakovost
zraka + cvetni prah. Reuses the existing /kakovost-zraka/ fetch/thresholds
for the air-quality factor instead of reforking the Open-Meteo Air Quality
call (see tools/generate_kakovost_zraka_page.py).

Od 22. 12. 2026 stran oceni tri koledarske dni (danes, jutri, pojutrišnjem) za Rečico in sedem mest. Vse ocene na strani
računa ena funkcija, assess(): dnevni razpon tlaka, najvišji AQI in cvetni prah dneva, občutena temperatura in UV.

This is informational only, not medical advice — see the disclaimer in
build_body() before editing the "Priporočila" copy.

Usage:
  python3 tools/generate_biovreme_page.py
"""
import datetime, json, os, sys, urllib.request, urllib.parse, urllib.error
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402 — shared template helpers
from generate_kakovost_zraka_page import aqi_level  # noqa: E402 — don't refork

ROOT = seo.ROOT
SITE = seo.SITE
TODAY = seo.TODAY
LAT, LON = seo.LAT, seo.LON

LEVEL_RANK = {"ugodno": 0, "zmerno": 1, "obremenjujoče": 2}
LEVEL_ORDER = ["ugodno", "zmerno", "obremenjujoče"]


# Prvi kraj je Rečica: zanjo stran izpiše tudi razčlenitev po dejavnikih.
PLACES = [
    ("Rečica ob Savinji", LAT, LON),
    ("Ljubljana", 46.056, 14.506), ("Maribor", 46.557, 15.646), ("Celje", 46.231, 15.260), ("Kranj", 46.239, 14.356),
    ("Novo mesto", 45.804, 15.169), ("Koper", 45.548, 13.730), ("Murska Sobota", 46.662, 16.166),
]
N_DAYS = 3
POLLEN = {"grass_pollen": "Trave", "birch_pollen": "Breza", "alder_pollen": "Jelša",
          "mugwort_pollen": "Pelin", "ragweed_pollen": "Ambrozija"}
DAN = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]


def _get(base, **params):
    params.update(latitude=",".join(str(p[1]) for p in PLACES), longitude=",".join(str(p[2]) for p in PLACES),
                  timezone="Europe/Ljubljana")
    req = urllib.request.Request(f"{base}?{urllib.parse.urlencode(params)}", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if not isinstance(d, list) or len(d) != len(PLACES):
        raise ValueError("odgovor nima vseh krajev")
    return d


def fetch_forecast():
    return _get("https://api.open-meteo.com/v1/forecast", hourly="pressure_msl",
                daily="apparent_temperature_max,apparent_temperature_min,uv_index_max", forecast_days=N_DAYS)


def fetch_air():
    return _get("https://air-quality-api.open-meteo.com/v1/air-quality", hourly=",".join(["european_aqi", *POLLEN]),
                forecast_days=N_DAYS, domains="cams_europe")


def day_vals(hourly, key, day):
    """Urne vrednosti koledarskega dneva (ISO datum) brez manjkajočih."""
    return [v for t, v in zip(hourly.get("time") or [], hourly.get(key) or []) if t[:10] == day and v is not None]


def pressure_level(vals):
    if len(vals) < 12:
        return "—", "ni podatka"
    swing = max(vals) - min(vals)
    diff = vals[-1] - vals[0]
    trend = "pada" if diff <= -2 else "raste" if diff >= 2 else "brez izrazite smeri"
    detail = f"{seo.num(swing, 1)} hPa razlike čez dan, {trend}"
    if swing < 4:
        return "ugodno", detail
    if swing < 8:
        return "zmerno", detail
    return "obremenjujoče", detail


def deg(v):
    return str(round(v)).replace("-", "−")


def thermal_level(amax, amin):
    if amax is None and amin is None:
        return "—", "ni podatka", None, None
    hot = amax is not None and amax >= 32
    cold = amin is not None and amin <= -10
    warm = amax is not None and amax >= 28
    cool = amin is not None and amin <= -5
    if hot or cold:
        lvl = "obremenjujoče"
    elif warm or cool:
        lvl = "zmerno"
    else:
        lvl = "ugodno"
    parts = []
    if amax is not None:
        parts.append(f"najvišja {deg(amax)} °C")
    if amin is not None:
        parts.append(f"najnižja {deg(amin)} °C")
    return lvl, "občutena temperatura: " + ", ".join(parts) if parts else "ni podatka", amax, amin


def uv_level(uv):
    if uv is None:
        return "—", "ni podatka"
    if uv >= 8:
        return "obremenjujoče", f"UV indeks {seo.num(uv, 0)} (zelo visok)"
    if uv >= 6:
        return "zmerno", f"UV indeks {seo.num(uv, 0)} (visok)"
    return "ugodno", f"UV indeks {seo.num(uv, 0)} (nizek ali zmeren)"


def air_level(aqi, dom_val, dom_pollen):
    if aqi is None:
        return "—", "ni podatka"
    lvl_label, _ = aqi_level(aqi)
    if lvl_label in ("ODLIČNO", "DOBRO"):
        air_bucket = 0
    elif lvl_label == "ZMERNO":
        air_bucket = 1
    else:
        air_bucket = 2
    pollen_bucket = 0 if dom_val <= 50 else (1 if dom_val <= 200 else 2)
    bucket = max(air_bucket, pollen_bucket)
    lvl = LEVEL_ORDER[bucket]
    detail = f"evropski indeks do {round(aqi)} ({lvl_label.lower()})"
    if dom_val > 10:
        detail += f" · cvetni prah ({dom_pollen.lower()}): {'visok' if dom_val > 50 else 'zmeren'}"
    return lvl, detail


def assess(fc, air, i):
    """Ocena enega kraja za i-ti dan: {day, level, factors: [(ključ, oznaka, raven, podrobnost)]}."""
    daily = fc.get("daily") or {}
    day = daily["time"][i]

    def dv(key):
        arr = daily.get(key) or []
        return arr[i] if i < len(arr) else None
    t_lvl, t_detail, _, _ = thermal_level(dv("apparent_temperature_max"), dv("apparent_temperature_min"))
    ah = (air or {}).get("hourly") or {}
    aqi = max(day_vals(ah, "european_aqi", day), default=None)
    dom_val, dom = max(((max(day_vals(ah, k, day), default=0), lbl) for k, lbl in POLLEN.items()), key=lambda x: x[0])
    factors = [
        ("tlak", "Zračni tlak", *pressure_level(day_vals(fc.get("hourly") or {}, "pressure_msl", day))),
        ("toplota", "Toplotna obremenitev", t_lvl, t_detail),
        ("uv", "UV-indeks", *uv_level(dv("uv_index_max"))),
        ("zrak", "Kakovost zraka in cvetni prah", *air_level(aqi, dom_val, dom)),
    ]
    ranked = [LEVEL_RANK[f[2]] for f in factors if f[2] in LEVEL_RANK]
    return {"day": day, "level": LEVEL_ORDER[max(ranked)] if ranked else "—", "factors": factors}


VZROK = {"tlak": "sprememba zračnega tlaka", "toplota": "občutena temperatura", "uv": "UV-sevanje", "zrak": "kakovost zraka ali cvetni prah"}


def vzroki(a):
    """Dejavniki, ki določijo skupno oceno (pri ugodno in brez podatka prazno)."""
    if a["level"] not in ("zmerno", "obremenjujoče"):
        return []
    return [VZROK[k] for k, _, lvl, _ in a["factors"] if lvl == a["level"]]


def day_label(iso, i):
    d = datetime.date.fromisoformat(iso)
    return f"{['Danes', 'Jutri', DAN[d.weekday()].capitalize()][min(i, 2)]}, {d.day}. {d.month}."


def summary(res):
    """Izračunan odgovor za vrh strani: Rečica danes in jutri, nato kraji."""
    rec = res[0][1]

    def one(a):
        v = vzroki(a)
        return a["level"] + (f" ({' in '.join(v) if len(v) < 3 else ', '.join(v[:-1]) + ' in ' + v[-1]})" if v else "")
    out = f"<strong>Biovreme danes na Rečici ob Savinji: {one(rec[0])}.</strong> Jutri: {one(rec[1])}."
    worst = [n for n, d in res if d[0]["level"] == "obremenjujoče"]
    if len(worst) == len(res):
        out += " Danes je obremenjujoče v vseh osmih krajih v tabeli."
    elif worst:
        out += f" Danes je obremenjujoče v {len(worst)} od {len(res)} krajev v tabeli: {', '.join(worst)}."
    else:
        out += " Obremenjujoče danes ni v nobenem od osmih krajev v tabeli."
    return out


COLOR = {"ugodno": "var(--green,#34d399)", "zmerno": "#fbbf24", "obremenjujoče": "#fb7185", "—": "var(--muted)"}


def lvl_html(lvl):
    return f'<span style="color:{COLOR[lvl]};font-weight:600">{lvl if lvl != "—" else "ni podatka"}</span>'


def build_body(fc_data, aq_data, now):
    aq_data = aq_data or [None] * len(PLACES)
    res = [(p[0], [assess(f, a, i) for i in range(N_DAYS)]) for p, f, a in zip(PLACES, fc_data, aq_data)]
    rec = res[0][1]
    p_lvl, t_lvl, u_lvl, a_lvl = (f[2] for f in rec[0]["factors"])
    cas = f"{now.day}. {now.month}. {now.year} ob {now.hour}.{now.minute:02d}"

    answer = f'  <p class="archive-intro" id="na-kratko">{summary(res)}</p>'

    heads = "".join(f"<th>{day_label(a['day'], i)}</th>" for i, a in enumerate(rec))
    place_rows = "\n".join(f"      <tr><th>{n}</th>" + "".join(f"<td>{lvl_html(a['level'])}</td>" for a in days) + "</tr>" for n, days in res)
    places = f'''  <h2>Biovreme po Sloveniji: danes, jutri in pojutrišnjem</h2>
  <div style="overflow-x:auto" tabindex="0" role="region" aria-label="Biovreme po krajih"><table class="stats bio-t">
    <thead><tr><th>Kraj</th>{heads}</tr></thead>
    <tbody>
{place_rows}
    </tbody></table></div>
  <p class="muted-note">Skupna ocena je enaka najslabšemu od štirih dejavnikov. Modelska napoved, osveženo {cas}.</p>'''

    fac_rows = "\n".join(
        f"      <tr><th>{rec[0]['factors'][k][1]}</th>" + "".join(
            f"<td>{lvl_html(a['factors'][k][2])}<br><small>{a['factors'][k][3] if a['factors'][k][2] != '—' else ''}</small></td>" for a in rec) + "</tr>"
        for k in range(4))
    factor_table = f'''  <h2>Zakaj taka ocena: Rečica ob Savinji po dejavnikih</h2>
  <div style="overflow-x:auto" tabindex="0" role="region" aria-label="Dejavniki biovremena"><table class="stats bio-t">
    <thead><tr><th>Dejavnik</th>{heads}</tr></thead>
    <tbody>
{fac_rows}
    </tbody></table></div>
  <h2>Kako računamo oceno</h2>
  <ul class="bio-ul">
    <li><strong>Zračni tlak:</strong> razlika med najvišjo in najnižjo vrednostjo dneva. Pod 4 hPa je ugodno, od 8 hPa obremenjujoče.</li>
    <li><strong>Toplotna obremenitev:</strong> obremenjujoče je pri občuteni temperaturi od 32 °C navzgor ali od −10 °C navzdol, zmerno od 28 °C ali od −5 °C.</li>
    <li><strong>UV-indeks:</strong> od 6 zmerno, od 8 obremenjujoče.</li>
    <li><strong>Zrak in cvetni prah:</strong> najvišji evropski indeks kakovosti zraka in najvišja koncentracija cvetnega prahu v dnevu.</li>
  </ul>
  <p class="muted-note">Meje so naša izbira, zato se ocena lahko razlikuje od biovremenske napovedi ARSO.</p>'''

    about = '''  <div class="card" style="margin-bottom:1rem">
    <div class="clabel">📖 O biovremenu</div>
    <p class="archive-intro" style="margin:.4rem 0 0">Biovreme je uveljavljen pojem slovenske meteorologije — dnevna
    ocena, kako lahko vreme vpliva na počutje. Med prvimi je podnebne razlike na Slovenskem opisal Janez Vajkard
    Valvasor že leta 1689, zdraviliški turizem s poudarkom na podnebju pa je v drugi polovici 19. stoletja na Bledu
    utemeljil Arnold Rikli. Danes tovrstne napovedi (toplotna obremenitev, kakovost zraka, cvetni prah, UV indeks od
    leta 2001) redno objavlja ARSO; Slovenija je leta 1996 gostila tudi mednarodni kongres biometeorologov (ISB).</p>
  </div>'''

    rec_items = []
    if p_lvl == "obremenjujoče":
        rec_items.append("🌬 Nekateri ljudje ob hitrih spremembah zračnega tlaka poročajo o glavobolu, utrujenosti ali težji koncentraciji — če ste občutljivi, si danes vzemite počasnejši dan in bodite previdni za volanom.")
    if t_lvl == "obremenjujoče":
        rec_items.append("🌡 Izrazita toplotna obremenitev — pijte dovolj tekočine, izogibajte se naporu opoldan in poskrbite za senco oz. gretje po potrebi.")
    elif t_lvl == "zmerno":
        rec_items.append("🌡 Zmerna toplotna obremenitev — poslušajte telo pri fizičnem naporu na prostem.")
    if u_lvl == "obremenjujoče":
        rec_items.append("☀️ Visok UV indeks — uporabite zaščito pred soncem (krema, klobuk, senca) med 11. in 16. uro.")
    if a_lvl != "ugodno":
        rec_items.append(f'🌫 Kakovost zraka ali cvetni prah danes nista optimalna — podrobnosti in priporočila za astmatike/alergike na <a href="/kakovost-zraka/">strani o kakovosti zraka</a>.')
    if not rec_items:
        rec_items.append("😊 Noben dejavnik danes ne izstopa. Uživajte na prostem!")
    rec_html = "  <ul class=\"bio-ul\">\n" + "\n".join(f"    <li>{i}</li>" for i in rec_items) + "\n  </ul>"
    disclaimer = ('  <p class="muted-note"><strong>To ni zdravniško priporočilo.</strong> Biovreme je splošna, '
                  'informativna ocena na podlagi vremenskih podatkov — ne nadomešča nasveta zdravnika. Če imate '
                  'zdravstvene težave, ki jih povezujete z vremenom, se posvetujte z zdravnikom.</p>')

    qa = [
        ("Kaj je biovreme?",
         "Biovreme je dnevna ocena, kako lahko vreme vpliva na počutje — združuje zračni tlak (prehode front), "
         "toplotno obremenitev, UV sevanje in kakovost zraka. Ni medicinska diagnoza, temveč informativen povzetek."),
        ("Kakšno bo biovreme jutri?",
         f"Na Rečici ob Savinji bo jutri po modelski napovedi {rec[1]['level']}. Ocene za druge kraje so v tabeli zgoraj." if rec[1]["level"] != "—"
         else "Za jutri ni dovolj podatkov."),
        ("Ali sprememba zračnega tlaka res vpliva na počutje?",
         "Raziskave v Sloveniji so v preteklosti povezovale prehode front in razvoj ciklonov s pogostejšimi glavoboli, "
         "nekaterimi možganskožilnimi dogodki in več prometnimi nesrečami (zaradi slabše koncentracije in reakcijskega "
         "časa). Gre za statistične povezave na ravni populacije, ne za zanesljivo napoved za posameznika."),
        ("Od kod prihajajo podatki za to stran?",
         "Zračni tlak, toplotna obremenitev in UV indeks: Open-Meteo napoved. Kakovost zraka in cvetni prah: "
         "Open-Meteo Air Quality API (CAMS Europe), isti vir kot na strani o kakovosti zraka."),
    ]
    faq_html = "  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    ) + "\n  </div>"

    sources = '''  <div class="card" style="margin-bottom:1rem">
    <div class="clabel">🔗 Viri in sorodne strani</div>
    <div style="display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.65rem">
      <a href="https://meteo.arso.gov.si/met/sl/weather/fproduct/text/" target="_blank" rel="noopener" class="mtn-avk-link">🇸🇮 ARSO — biovreme</a>
      <a href="/kakovost-zraka/" class="mtn-avk-link">🌫️ Kakovost zraka in cvetni prah</a>
      <a href="/slovar/uv-indeks/" class="mtn-avk-link">☀️ UV indeks — slovar</a>
      <a href="/slovar/hladna-fronta/" class="mtn-avk-link">🌬 Hladna fronta — slovar</a>
      <a href="/slovar/biovreme/" class="mtn-avk-link">📖 Biovreme — slovar</a>
      <a href="/astma/" class="mtn-avk-link">🫁 Vreme in astma</a>
      <a href="/migrena/" class="mtn-avk-link">🧠 Vreme in migrena</a>
      <a href="/adhd/" class="mtn-avk-link">🧭 Vreme in ADHD</a>
      <a href="/sklepi/" class="mtn-avk-link">🦴 Vreme in sklepi</a>
      <a href="/vreme-za-pse/" class="mtn-avk-link">🐕 Vreme za sprehod s psom</a>
      <a href="/vreme-za-kolesarje/" class="mtn-avk-link">🚴 Vreme za kolesarje</a>
    </div>
  </div>'''

    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Biovreme", None)])}
{seo.stn_badge()}
  <h1 class="page-title">Biovreme danes in jutri</h1>
  <p class="post-meta">Rečica ob Savinji in sedem slovenskih mest · osveženo {cas}</p>
{answer}
{places}
  <h2>Priporočila za danes</h2>
{rec_html}
{disclaimer}
{factor_table}
{about}
{sources}
{faq_html}
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>'''

    return body, res, qa


def main():
    print(f"[{TODAY}] Pridobivam podatke za biovreme …")
    try:
        fc_data = fetch_forecast()
    except (OSError, ValueError) as e:
        print(f"✗ Napaka pri pridobivanju napovedi: {e}", file=sys.stderr)
        sys.exit(1)
    try:
        aq_data = fetch_air()
    except (OSError, ValueError) as e:
        print(f"::warning::Kakovost zraka ni na voljo, ocena je brez nje: {e}")
        aq_data = None

    now = datetime.datetime.now(ZoneInfo("Europe/Ljubljana"))
    body, res, qa = build_body(fc_data, aq_data, now)

    url = "/biovreme/"
    title = "Biovreme danes in jutri: napoved po Sloveniji"
    desc = ("Biovreme danes, jutri in pojutrišnjem za Ljubljano, Maribor, Celje, Koper in druge kraje: "
            "zračni tlak, toplotna obremenitev, UV in kakovost zraka.")
    schema = "\n".join([
        seo.webpage_schema(url, title, desc, date_published="2026-08-09", date_modified=now.date().isoformat()),
        seo.crumbs_schema([("Meteorec", "/"), ("Biovreme", None)]),
        seo.faq_schema(qa),
        "<style>.bio-ul{padding-left:1.2rem}table.stats.bio-t th,table.stats.bio-t td{padding:.5rem .4rem;font-size:.82rem;width:auto;vertical-align:top;text-align:left}.bio-t small{color:var(--muted)}</style>",
    ])
    html = seo.page_shell(title, desc, url, schema, body)
    seo.write_page("biovreme/index.html", html, force=True)
    print("  → biovreme/index.html: " + "; ".join(f"{n} {'/'.join(a['level'] for a in d)}" for n, d in res))


if __name__ == "__main__":
    main()
