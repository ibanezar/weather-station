#!/usr/bin/env python3
"""
tools/inject_current_weather.py — Pre-render the latest known measurement into
static, crawlable HTML in index.html.

The homepage hero ("Trenutno vreme") is filled by JavaScript, so search engines
see only "—" placeholders — and browsers can't paint the LCP element (the big
temperature number) until app.js has loaded, run, and fetched live data. This
script injects a real measurement between marker comments in index.html, and
(in --live mode) also patches the hero's number spans directly so the page
paints real values on first render. The live JS hero is untouched code-wise
and still overwrites these numbers with fresh data once it loads.

Two modes:
  (default)  inject the last known daily summary from history.json (value + date)
  --live     fetch the current observation from the Weather Underground PWS API
             (station IREICA1), inject instantaneous values + exact time into the
             WX-STATIC text block, and patch the hero card's number spans;
             falls back to the daily summary (text block only) if the API is
             unreachable.

Wired into:
  .github/workflows/update-history.yml   (daily, default mode)
  .github/workflows/prerender-current.yml (hourly, --live mode)

Usage:
  python3 tools/inject_current_weather.py [--live]
"""
import json
import math, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kraji_okvir  # noqa: E402
import town_blocks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
RECICA = os.path.join(ROOT, "vreme-recica-ob-savinji", "index.html")
HIST = os.path.join(ROOT, "history.json")

# Strani, ki dobijo statično meritev, in sklepni stavek bloka za vsako. Besedilo
# se razlikuje, ker ima naslovna stran nad blokom živo kartico, pristajalna pa ne
# — na njej bi »posodabljajo zgoraj« kazalo na nekaj, česar tam ni.
# Naslovna stran napovedi nima v statičnem HTML (nima markerjev WX-FC7/WX-FCH —
# ta sta samo na pristajalni strani), zato jo pajek brez JS tu ne vidi. Sklepni
# stavek ga zato napoti na statično tabelo napovedi, namesto da bi napoved ostala
# dosegljiva le prek JavaScripta.
TAIL_INDEX = ('Vrednosti v živo se posodabljajo zgoraj; pretekli dnevi so v '
              '<a href="/vreme/">vremenskem arhivu</a>, '
              '<a href="/vreme-recica-ob-savinji/#napoved">napoved za prihodnje dni</a> '
              'pa na strani Vreme Rečica ob Savinji.')
TAIL_RECICA = ('Meritev se osveži vsako uro. Pretekli dnevi so v '
               '<a href="/vreme/">vremenskem arhivu</a>, vrednosti v živo in urna '
               'napoved pa na <a href="/">naslovni strani</a>.')

# Razred bloka. Na naslovni strani je `wx-static` v style.css namenoma vizualno
# skrit — vrednosti tam prikazuje živa kartica, blok je le berljiv dvojnik za
# iskalnike. Na pristajalni strani žive kartice ni, zato mora biti blok viden;
# `wx-now` (vreme/vreme.css) to pove izrecno. Prej je bil viden le zato, ker se
# style.css na tisti strani ne naloži — to ni bila odločitev, ampak naključje.
CLS_INDEX = "wx-static"
CLS_RECICA = "wx-static wx-now"
TARGETS = [(INDEX, TAIL_INDEX, CLS_INDEX), (RECICA, TAIL_RECICA, CLS_RECICA)]

# Krajevne strani (/vreme-mozirje/ ipd.) imajo isti blok, a besedilo pove, da
# je meritev z najbližje postaje, ne iz kraja. Strani se odkrijejo same: generator
# (generate_seo_pages.py) zapiše v odstavek `data-loc` (kraj v mestniku) in
# `data-where` (razdalja, smer, višinska razlika), tu ju preberemo -- podatki o
# kraju so tako samo na enem mestu. Brez teh atributov stran ni krajevna.
TAIL_TOWN = ('Meritev se osveži vsako uro. Urna napoved in napoved za 7 dni sta '
             'na tej strani, pretekli dnevi so v <a href="/vreme/">vremenskem arhivu</a>, '
             'vrednosti v živo pa na <a href="/">naslovni strani</a>.')
PLACE_RE = re.compile(r'data-loc="([^"]*)"\s+data-where="([^"]*)"')


def town_targets():
    """[(pot, TAIL_TOWN, CLS_RECICA)] za vse /vreme-*/ strani z krajevnim blokom."""
    out = []
    for d in sorted(os.listdir(ROOT)):
        path = os.path.join(ROOT, d, "index.html")
        if not d.startswith("vreme-") or not os.path.isfile(path):
            continue
        if PLACE_RE.search(open(path, encoding="utf-8").read()):
            out.append((path, TAIL_TOWN, CLS_RECICA))
    return out

START = "<!-- WX-STATIC:START (auto: tools/inject_current_weather.py) -->"
END = "<!-- WX-STATIC:END -->"

MES_GEN = {1: "januarja", 2: "februarja", 3: "marca", 4: "aprila", 5: "maja",
           6: "junija", 7: "julija", 8: "avgusta", 9: "septembra", 10: "oktobra",
           11: "novembra", 12: "decembra"}


def num(x, d=1):
    if x is None:
        return "—"
    return f"{x:.{d}f}".replace(".", ",")


def fmtd(iso):
    y, m, dd = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{dd}. {MES_GEN[m]} {y}"


# Meritve v obliki WU prek našega workerja (brez ključa v kodi). Neposredni WU API od 2. 11. 2026
# vrača 401; worker sam vzame Ecowitt in vrne enako obliko zapisa. /hourly je urna zgodovina zadnjih
# 7 dni (7-dnevna tabela in dnevni min/max/povprečje). Privzeti User-Agent Pythona dobi 403.
def _obs_request(path):
    return urllib.request.Request("https://api.meteorec.si/" + path, headers={"User-Agent": "meteorec-inject/1.0"})


WU_URL = _obs_request("current")
WU_HOURLY_URL = _obs_request("hourly")

MES_ABBR = {1: "jan.", 2: "feb.", 3: "mar.", 4: "apr.", 5: "maj", 6: "jun.",
            7: "jul.", 8: "avg.", 9: "sep.", 10: "okt.", 11: "nov.", 12: "dec."}

# Enkraten popravek živega prikaza: 16,5 mm je bilo 9. 9. 2026 ročno zalitih v
# dežemer za preverjanje delovanja senzorja, ne pravi dež — isti dogodek kot
# PRECIP_OVERRIDES["2026-09-09"] v tools/update_history.py (ta popravi jutrišnji
# zapis v history.json; to tukaj popravi ISTI dan v ŽIVIH WU odčitkih, ki bi
# sicer ves dan kazali lažen dež na hero kartici, v WX-STATIC besedilu in v
# 7-dnevni tabeli — vse to bere WU API neposredno, ne history.json). Odšteje
# se, ne postavi na 0, da se pravi dež, če pade še isti dan, prišteje na vrh
# in ne izgine.
RAIN_TEST_OFFSET_DATE = "2026-09-09"
RAIN_TEST_OFFSET_MM = 16.5


def _strip_rain_test_offset(precip_total, day_iso):
    if precip_total is None or day_iso != RAIN_TEST_OFFSET_DATE:
        return precip_total
    return max(0.0, precip_total - RAIN_TEST_OFFSET_MM)


def wrap(text, cls=CLS_INDEX, place=None):
    attrs = (f' data-loc="{place[0]}" data-where="{place[1]}"' if place else "")
    return f'{START}\n  <p class="{cls}" id="wx-static"{attrs}>{text}</p>\n  {END}'


def build_block_history(tail=TAIL_INDEX, cls=CLS_INDEX, place=None):
    hist = json.load(open(HIST, encoding="utf-8"))
    # Zadnji dan s PRAVO meritvijo: modelske (ERA5) ocene preskočimo, da uvod ne
    # prikazuje rezervnih podatkov kot "meritev postaje IREICA1".
    real = [k for k in hist if hist[k].get("src") != "era5"]
    last = max(real) if real else max(hist)
    v = hist[last]

    parts = [f"povprečna temperatura {num(v.get('tempAvg'))} °C"]
    if v.get("tempHigh") is not None and v.get("tempLow") is not None:
        parts.append(f"najvišja {num(v['tempHigh'])} °C, najnižja {num(v['tempLow'])} °C")
    parts.append(f"{num(v.get('precipTotal', 0))} mm padavin")
    if v.get("humidityAvg") is not None:
        parts.append(f"relativna vlažnost {num(v['humidityAvg'], 0)} %")
    if v.get("windspeedHigh") is not None:
        parts.append(f"najmočnejši sunek vetra {num(v['windspeedHigh'])} km/h")
    summary = ", ".join(parts[:2]) + " — " + ", ".join(parts[2:]) + "."

    if place:
        text = (f'Vreme v {place[0]}: zadnja znana dnevna meritev najbližje postaje IREICA1 v '
                f'Rečici ob Savinji ({place[1]}), <time datetime="{last}">{fmtd(last)}</time>: '
                f'{summary} {tail}')
    else:
        text = (f'Zadnja znana dnevna meritev meteorološke postaje IREICA1 na Rečici ob Savinji '
                f'(<time datetime="{last}">{fmtd(last)}</time>): {summary} {tail}')
    return wrap(text, cls, place)


def fetch_live_wu():
    """Return the current WU observation for IREICA1, or None on any failure."""
    try:
        with urllib.request.urlopen(WU_URL, timeout=15) as r:
            obs = json.loads(r.read())["observations"][0]
        age_min = (datetime.now(timezone.utc)
                   - datetime.fromisoformat(obs["obsTimeUtc"].replace("Z", "+00:00"))
                   ).total_seconds() / 60
        if age_min > 180:        # stale (station offline) → fall back to history
            return None
        return obs
    except Exception as e:
        print(f"WU API ni dosegljiv ({e}) — fallback na history.json.", file=sys.stderr)
        return None


def build_block_live(obs, tail=TAIL_INDEX, cls=CLS_INDEX, place=None):
    m = obs.get("metric", {})
    # obsTimeLocal e.g. "2026-06-27 14:35:00"
    local = obs.get("obsTimeLocal", "")
    dt = datetime.strptime(local, "%Y-%m-%d %H:%M:%S") if local else datetime.now()
    iso, hhmm = dt.strftime("%Y-%m-%dT%H:%M"), f"{dt.hour}.{dt.minute:02d}"

    parts = [f"temperatura {num(m.get('temp'))} °C"]
    if m.get("dewpt") is not None:
        parts.append(f"rosišče {num(m['dewpt'])} °C")
    if obs.get("humidity") is not None:
        parts.append(f"relativna vlažnost {num(obs['humidity'], 0)} %")
    if m.get("windSpeed") is not None:
        gust = f" (sunki {num(m.get('windGust'))} km/h)" if m.get("windGust") is not None else ""
        parts.append(f"veter {num(m['windSpeed'])} km/h{gust}")
    if m.get("pressure") is not None:
        parts.append(f"zračni tlak {num(m['pressure'], 0)} hPa")
    rain_today = _strip_rain_test_offset(m.get("precipTotal"), iso[:10])
    if rain_today is not None:
        parts.append(f"padavine danes {num(rain_today)} mm")

    if place:
        text = (f'Vreme v {place[0]}: najbližja meritev je s postaje IREICA1 na Rečici ob Savinji '
                f'({place[1]}), ob <time datetime="{iso}">{hhmm}</time>, {fmtd(iso)}: '
                f'{", ".join(parts)}. {tail}')
    else:
        text = (f'Trenutno vreme na Rečici ob Savinji '
                f'(meritev postaje IREICA1 ob <time datetime="{iso}">{hhmm}</time>, {fmtd(iso)}): '
                f'{", ".join(parts)}. {tail}')
    return wrap(text, cls, place)


def js_num(x):
    """Mimic JS Number→string coercion (5.0 → '5', 5.3 → '5.3'), dot decimal."""
    f = float(x)
    return str(int(f)) if f == int(f) else str(f)


def _patch_span(html, elem_id, value_text, drop_shimmer=True):
    """Replace the text right after `id="elem_id"...>` up to the next '<',
    optionally dropping a `skel-shimmer` class so the pre-rendered value
    doesn't show the loading animation before JS hydrates it."""
    pattern = re.compile(
        r'(<[a-z]+\b[^>]*\bid="' + re.escape(elem_id) + r'"[^>]*>)([^<]*)'
    )

    def repl(m):
        tag = m.group(1)
        if drop_shimmer:
            tag = re.sub(r'\s*\bskel-shimmer\b', '', tag)
            tag = re.sub(r'\s+class=""', '', tag)
        return tag + value_text

    return pattern.subn(repl, html, count=1)


TZ_LJ = ZoneInfo("Europe/Ljubljana")


# Ikona stanja na junaški kartici je LCP element. JS jo je vstavil šele na koncu
# applyObs() (2,4 s po dokumentu), zato jo zapišemo tudi v statični HTML.
# Pravilo je kopija getCondition() + _COND_ICON v app.js (brez _wxCond, ki ga
# JS doda pozneje: sneg/megla/vročina/nevihta). Če se ikona razlikuje, jo JS zamenja.
HERO_ICON_BY_LABEL = {
    "Jasno sončno": "clear-day", "Pretežno sončno": "partly-cloudy-day",
    "Delno oblačno": "partly-cloudy-day", "Pretežno oblačno": "overcast-day",
    "Oblačno": "overcast", "Jasna noč": "clear-night",
    "Oblačna noč": "overcast-night", "Rahel dež": "drizzle", "Dež": "rain",
    "Močan dež": "overcast-rain",
    "Sneženje": "snow", "Dež s snegom": "sleet",
}


def precip_kind(t):
    """Vrsta padavin po temperaturi zraka: do 0,5 °C sneg, od 2,5 °C dež, vmes dež s snegom (kopija precipKind() v app.js)."""
    if t is None:
        return "rain"
    return "snow" if t <= 0.5 else "sleet" if t < 2.5 else "rain"


def sun_times_utc(lat, lon, d):
    """Vzhod in zahod sonca (UTC) za lokalni datum `d` -- kopija sunTimes() v app.js (NOAA poenostavljeno; razlika do minute)."""
    rad, deg = math.pi / 180, 180 / math.pi
    leap = d.year % 4 == 0 and (d.year % 100 != 0 or d.year % 400 == 0)
    g = 2 * math.pi / (366 if leap else 365) * (d.timetuple().tm_yday - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.04089 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    cos_ha = (math.cos(90.833 * rad) - math.sin(lat * rad) * math.sin(decl)) / (math.cos(lat * rad) * math.cos(decl))
    if abs(cos_ha) > 1:
        return None
    ha, noon = deg * math.acos(cos_ha), 720 - 4 * lon - eqtime
    base = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return (base + timedelta(minutes=math.floor(noon - 4 * ha + 0.5)),
            base + timedelta(minutes=math.floor(noon + 4 * ha + 0.5)))


def hero_is_night(obs):
    """Noč na postaji ob času meritve: pod sončnim vzhodom ali nad zahodom (kopija _isNightAt() v app.js), ne ura 23-5.
    Brez koordinat ali časa meritve rezerva po uri, kot v JS."""
    try:
        local = datetime.strptime((obs.get("obsTimeLocal") or "")[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ_LJ)
    except ValueError:
        return False  # brez časa meritve ni ocene (prej je rezerva h = 12 pomenila dan)
    lat, lon = obs.get("lat"), obs.get("lon")
    if lat is not None and lon is not None:
        st = sun_times_utc(lat, lon, local.date())
        if st:
            return local < st[0] or local > st[1]
    return local.hour < 5 or local.hour > 22


def hero_condition_label(obs):
    m = obs.get("metric", {})
    pr = m.get("precipRate") or 0
    sr = m.get("solarRadiation") or obs.get("solarRadiation") or 0
    night = hero_is_night(obs)
    pk = precip_kind(m.get("temp"))
    if pk != "rain" and pr > 0:   # radar nad postajo (radarWet) tu ni znan: JS po nalaganju oznako po potrebi popravi
        return "Sneženje" if pk == "snow" else "Dež s snegom"
    if pr > 7: return "Močan dež"
    if pr > 2.5: return "Dež"
    if pr > 0: return "Rahel dež"
    if night and sr < 10: return "Jasna noč"
    if night: return "Oblačna noč"
    if sr > 700: return "Jasno sončno"
    if sr > 300: return "Pretežno sončno"
    if sr > 80: return "Delno oblačno"
    if sr > 10: return "Pretežno oblačno"
    return "Oblačno"


def patch_hero_icon(html, obs):
    label = hero_condition_label(obs)
    img = (f'<img src="icons/weather/{HERO_ICON_BY_LABEL[label]}.svg" width="108" '
           f'height="108" class="wx-icon" alt="{label}" fetchpriority="high">')
    return re.sub(r'(<div class="hero-icon" id="hero-icon">)(?:<img [^>]*>)?(</div>)',
                  lambda mo: mo.group(1) + img + mo.group(2), html, count=1)


def patch_hero(html, obs):
    """Fill the hero card's number spans with the live observation so the
    LCP element (the big temperature) paints from static HTML instead of
    waiting on the client-side fetch. Condition icon/label are left as-is —
    they need app.js's fuller condition classification.

    If the observation itself is missing temp (seen in practice: a station
    telemetry gap where WU returns pressure but nulls everything else), skip
    patching entirely rather than showing a bare "—" with the loading
    shimmer removed — that would look more broken than the skeleton state."""
    m = obs.get("metric", {})
    if m.get("temp") is None:
        print("OPOZORILO: WU obs brez temp — hero ni popravljen, ostane skelet.", file=sys.stderr)
        return html
    humidity = obs.get("humidity")
    uv = obs.get("uv") or 0
    feels = m.get("heatIndex")
    if feels is None:
        feels = m.get("windChill")
    if feels is None:
        feels = m.get("temp")
    gust = m.get("windGust")
    if gust is None:
        gust = m.get("windSpeed")

    day_iso = (obs.get("obsTimeLocal") or "")[:10]
    rain_today = _strip_rain_test_offset(m.get("precipTotal", 0), day_iso)
    patches = [
        ("temp-val", num(m.get("temp"), 1)),
        ("feels-val", num(feels, 1)),
        ("dewpt-hero", num(m.get("dewpt"), 1)),
        ("hs-humidity", num(humidity, 0)),
        ("hs-pressure", num(m.get("pressure"), 1)),
        ("hs-wind", num(m.get("windSpeed"), 1)),
        ("hs-gust", num(gust, 1)),
        ("hs-rain-today", num(rain_today, 1)),
        ("hs-uv", js_num(uv) if uv else "—"),
    ]
    for elem_id, value_text in patches:
        html, n = _patch_span(html, elem_id, value_text)
        if n == 0:
            print(f"OPOZORILO: hero element #{elem_id} ni najden — preskočeno.", file=sys.stderr)

    rr = m.get("precipRate", 0) or 0
    html = re.sub(
        r'(<span id="hs-rain-rate"[^>]*>)[^<]*(</span>)',
        lambda mo: mo.group(1) + f"trenutno {num(rr, 1)} mm/h" + mo.group(2),
        html, count=1,
    )
    html = patch_hero_icon(html, obs)
    return html


def yesterday_delta(obs, hourly):
    """Primerjava z včerajšnjo uro (čip »od včeraj« pod temperaturo) -- Python kopija applyYesterdayDelta() v app.js.
    Vrne (smer, razlika, besedilo) ali None. Čas primerjave je čas MERITVE (ne ure izvajanja skripte): predizris mora
    ostati skladen s številko, ki stoji nad njim. Notranjih meritev ne bere (samo metric.temp / tempAvg).
    Preverja jo tools/test_parity.py (hero_vceraj)."""
    from datetime import datetime, timedelta
    t_now = (obs.get("metric") or {}).get("temp")
    if t_now is None or not hourly:
        return None
    try:
        target = datetime.fromisoformat((obs.get("obsTimeLocal") or "").replace(" ", "T")) - timedelta(hours=24)
    except ValueError:
        return None
    best, best_diff = None, None
    for o in hourly:
        try:
            t = datetime.fromisoformat((o.get("obsTimeLocal") or "").replace(" ", "T"))
        except ValueError:
            continue
        diff = abs((t - target).total_seconds())
        if best_diff is None or diff < best_diff:
            best, best_diff = o, diff
    if best is None or best_diff > 2 * 3600:
        return None
    bm = best.get("metric") or {}
    ty = bm.get("tempAvg") if bm.get("tempAvg") is not None else bm.get("temp")
    if ty is None:
        return None
    d = t_now - ty
    if d > 0.5:
        return ("up", d, "topleje kot včeraj ob tem času")
    if d < -0.5:
        return ("down", d, "hladneje kot včeraj ob tem času")
    return ("same", d, "podobno kot včeraj ob tem času")


def patch_yesterday_delta(html, obs, hourly):
    """Zapiše čip »od včeraj« v statični HTML, da je viden takoj, ne šele po prihodu /hourly v brskalniku.
    Isti znaki in razredi kot v applyYesterdayDelta(), da JS ob hidraciji ne spremeni videza."""
    res = yesterday_delta(obs, hourly)
    if res is None:
        return html
    kind, d, word = res
    arrow = {"up": "↑", "down": "↓", "same": "→"}[kind]
    col = {"up": "var(--red)", "down": "var(--blue)", "same": "var(--muted)"}[kind]
    chip = (f'<span class="dv" style="color:{col}">{arrow} {num(abs(d), 1)} °C</span> '
            f'<span style="color:var(--muted)">{word}</span>')
    new, n = re.subn(r'(<div class="yesterday-delta" id="yesterday-delta">)[^<]*(?:<(?!/div>)[^>]*>[^<]*)*(</div>)',
                     lambda mo: mo.group(1) + chip + mo.group(2), html, count=1)
    if n == 0:
        print("OPOZORILO: #yesterday-delta ni najden — preskočeno.", file=sys.stderr)
    return new


HERO_SNOW_MAX_H = 72  # = HERO_SNOW_MAX_H v app.js = RECICA_STALE_H v snegofili.js (test_parity.hero_sneg_cip)
SNEG_RECICA = os.path.join(ROOT, "data", "snegofili-recica.json")


def hero_snow_chip_html(meritve, now_utc):
    """Čip »Sneg na tleh« v glavni ploščici -- Python kopija heroSnowChipHtml() v app.js. Vrne notranji HTML ali None (čip skrit).
    Zadnja veljavna ročna meritev (data/snegofili-recica.json), mlajša od 72 h in > 0; izmerjena ničla na naslovnici ni prikazana.
    Preverja jo tools/test_parity.py (hero_sneg_cip)."""
    best = None
    for m in meritve if isinstance(meritve, list) else []:
        cm = m.get("cm") if isinstance(m, dict) else None
        if isinstance(cm, bool) or not isinstance(cm, (int, float)) or not 0 <= cm <= 500:
            continue
        try:
            t = datetime.strptime(m.get("cas", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if t > now_utc + timedelta(hours=1):
            continue
        if best is None or t > best[0]:
            novi = m.get("novi")
            novi = novi if (isinstance(novi, (int, float)) and not isinstance(novi, bool) and novi >= 0) else None
            best = (t, cm, novi)
    if best is None or (now_utc - best[0]).total_seconds() / 3600 > HERO_SNOW_MAX_H or not best[1] > 0:
        return None
    t, cm, novi = best

    def cm_txt(v):
        return num(v, 0 if v == round(v) else 1) + "\u00A0cm"
    lt, ln = t.astimezone(TZ_LJ), now_utc.astimezone(TZ_LJ)
    if lt.date() == ln.date():
        dan = "danes"
    elif lt.date() == (ln - timedelta(days=1)).date():
        dan = "včeraj"
    else:
        dan = f"{lt.day}. {lt.month}."
    nov = f" · nov sneg {cm_txt(novi)}" if novi is not None and novi != cm else ""
    mx = next(v for v in (10, 20, 50, 100, 200, 500) if cm <= v)
    p = int(cm * 100 / mx + 0.5)
    return (f'<span class="hs-ruler" aria-hidden="true" style="--p:{p}%"></span>'
            f'<span class="hs-txt">Sneg na tleh <strong id="hs-snow-cm">{cm_txt(cm)}</strong>'
            f'<span class="hs-meta">ročna meritev, {dan} ob\u00A0{lt.hour}:{lt.minute:02d}{nov}</span>'
            '<span class="hs-meta hs-rate">Sneženje <b id="hs-rate">—</b> · ocena iz radarja</span></span>')


PASICA_VELJA_MIN = 150     # urni tek sproži Cloudflare ob :18; en izpadel tek še prenese, nato velja kot brez podatka


def pasica_postaja(obs):
    """Ali bo app.js iz te meritve pokazal pasico: isti pragovi kot checkAlerts() (varuje test_parity)."""
    m = (obs or {}).get("metric") or {}
    t, uv, wind = m.get("temp"), (obs or {}).get("uv") or 0, m.get("windSpeed") or 0
    return (t is not None and (t <= 3 or t >= 35)) or uv >= 8 or wind >= 50


def fetch_arso_aktivna():
    """True, če /arso-warning vrne kakšno opozorilo; ob napaki False (brez rezervacije, kot prej)."""
    try:
        req = urllib.request.Request("https://api.meteorec.si/arso-warning?region=SLOVENIA_NORTH-EAST",
                                     headers={"User-Agent": "meteorec-prerender/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return bool(json.loads(r.read()).get("alerts"))
    except Exception as e:
        print(f"ARSO opozorila niso dosegljiva ({e}).", file=sys.stderr)
        return False


def patch_pasica(html, bo, now_utc=None):
    """Na <html> zapiše, do kdaj (s) naj stran pred prvim izrisom rezervira prostor za pasico opozoril (CLS)."""
    html = re.sub(r'(<html\b[^>]*?) data-pasica="\d+"', r"\1", html, count=1)
    if not bo:
        return html
    do = int(((now_utc or datetime.now(timezone.utc)) + timedelta(minutes=PASICA_VELJA_MIN)).timestamp())
    return re.sub(r"<html\b[^>]*", lambda mo: f'{mo.group(0)} data-pasica="{do}"', html, count=1)


def patch_hero_snow(html, now_utc=None):
    """Zapiše čip meritve snega v statični HTML (ali ga skrije), da ga JS ne odkrije šele po nalaganju (CLS)."""
    try:
        with open(SNEG_RECICA, encoding="utf-8") as f:
            meritve = json.load(f).get("meritve", [])
    except (OSError, ValueError):
        return html  # brez datoteke ostane stanje, kot je
    inner = hero_snow_chip_html(meritve, now_utc or datetime.now(timezone.utc))
    attrs = ' hidden' if inner is None else ''
    new, n = re.subn(r'(<div class="hero-snow" id="hero-snow" title="[^"]*")(?: hidden)?>.*?(</div>)',
                     lambda mo: mo.group(1) + attrs + ">" + (inner or "") + mo.group(2), html, count=1, flags=re.S)
    if n == 0:
        print("OPOZORILO: #hero-snow ni najden — preskočeno.", file=sys.stderr)
    return new


def hero_scale_positions(obs, tmin=None, tmax=None):
    """Položaji oznak na lestvicah hero ploščic v % — Python kopija heroScalePos() v app.js.
    Vrne {id: (p, p2|None)}; ključ manjka, če vrednosti ni. Preverja ga tools/test_parity.py (hero_lestvice)."""
    m = obs.get("metric", {})
    def ok(v):
        return v is not None and isinstance(v, (int, float)) and math.isfinite(v)
    out = {}
    hum = obs.get("humidity")
    if ok(hum):
        out["hum"] = (hum, None)
    wind, gust = m.get("windSpeed"), m.get("windGust")
    if gust is None:
        gust = wind
    if ok(wind):
        out["wind"] = (wind / 50 * 100, gust / 50 * 100 if ok(gust) else None)
    pres = m.get("pressure")
    if ok(pres):
        out["pres"] = ((pres - 980) / 60 * 100, None)
    uv = obs.get("uv") or 0
    if ok(uv):
        out["uv"] = (uv / 11 * 100, None)
    # Dež: polnilo = količina danes (isto kot številka nad lestvico), polno = 30 mm; kopija heroScalePos() v app.js.
    rt = _strip_rain_test_offset(m.get("precipTotal") or 0, (obs.get("obsTimeLocal") or "")[:10]) or 0
    if ok(rt):
        out["rain"] = (math.sqrt(min(30, max(0, rt)) / 30) * 100, None)
    temp = m.get("temp")
    if ok(temp) and ok(tmin) and ok(tmax) and tmax - tmin > 0.2:
        out["range"] = ((temp - tmin) / (tmax - tmin) * 100, None)
    return out


def patch_hero_scales(html, pos):
    """V predizrisanem HTML zapiše položaj oznak (`--p`, `--p2`, `data-on`), da se ne pojavijo šele po JS-ju."""
    for key in ("hum", "wind", "pres", "uv", "rain", "range"):
        tag_re = re.compile(r'<span class="hm-scale hm-scale-%s"[^>]*id="hsc-%s"[^>]*>' % (key, key))
        if key not in pos:
            continue
        p, p2 = pos[key]
        clamp = lambda v: max(0.0, min(100.0, v))
        style = "--p:%.1f%%" % clamp(p)
        if p2 is not None:
            style += ";--p2:%.1f%%" % clamp(p2)
        tag = '<span class="hm-scale hm-scale-%s" id="hsc-%s" aria-hidden="true" style="%s" data-on="%s">' % (
            key, key, style, "2" if p2 is not None else "1")
        html, n = tag_re.subn(tag, html, count=1)
        if n == 0:
            print(f"OPOZORILO: lestvica #hsc-{key} ni najdena — preskočeno.", file=sys.stderr)
    return html


def fetch_hourly_wu():
    """Return the last 7 days of hourly WU observations for IREICA1, or None
    on any failure (network error, malformed response)."""
    try:
        with urllib.request.urlopen(WU_HOURLY_URL, timeout=20) as r:
            data = json.loads(r.read())
        obs = data.get("observations") or []
        return obs or None
    except Exception as e:
        print(f"WU hourly API ni dosegljiv ({e}) — 7-dnevna tabela in dnevni "
              f"min/max ostaneta nespremenjena.", file=sys.stderr)
        return None


def fmt_hist_date(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{d}. {MES_ABBR[m]} {y}"


def build_daily_summaries(observations):
    """Group hourly WU observations into daily min/max/avg summaries — the
    Python equivalent of buildDailySummaries() in app.js, applied to the same
    hourly/7day endpoint the client fetches once JS hydrates. Note: in this
    WU API humidityAvg lives on the observation itself, not under `metric`
    (unlike tempAvg/windspeedAvg/precipTotal) — read it from there."""
    by_day = {}
    for o in observations:
        day = (o.get("obsTimeLocal") or "")[:10]
        if not day:
            continue
        m = o.get("metric", {})
        d = by_day.setdefault(day, {"highs": [], "lows": [], "temps": [],
                                     "rains": [], "winds": [], "gusts": [], "hums": []})
        if m.get("tempHigh") is not None:
            d["highs"].append(m["tempHigh"])
        elif m.get("tempAvg") is not None:
            d["highs"].append(m["tempAvg"])
        if m.get("tempLow") is not None:
            d["lows"].append(m["tempLow"])
        elif m.get("tempAvg") is not None:
            d["lows"].append(m["tempAvg"])
        if m.get("tempAvg") is not None:
            d["temps"].append(m["tempAvg"])
        if m.get("precipTotal") is not None:
            d["rains"].append(_strip_rain_test_offset(m["precipTotal"], day))
        if m.get("windspeedAvg") is not None:
            d["winds"].append(m["windspeedAvg"])
        if m.get("windspeedHigh") is not None:
            d["gusts"].append(m["windspeedHigh"])
        hum = o.get("humidityAvg", m.get("humidityAvg"))
        if hum is not None:
            d["hums"].append(hum)

    out = []
    for day, d in by_day.items():
        out.append({
            "date": day,
            "tempHigh": max(d["highs"]) if d["highs"] else None,
            "tempLow": min(d["lows"]) if d["lows"] else None,
            "tempAvg": (sum(d["temps"]) / len(d["temps"])) if d["temps"] else None,
            "precipTotal": max(d["rains"]) if d["rains"] else 0,
            "windspeedAvg": (sum(d["winds"]) / len(d["winds"])) if d["winds"] else None,
            "windspeedHigh": max(d["gusts"]) if d["gusts"] else None,
            "humidityAvg": round(sum(d["hums"]) / len(d["hums"])) if d["hums"] else None,
        })
    out.sort(key=lambda x: x["date"])
    return out


def build_day_stats(observations, obs=None):
    """Today's high/low/avg temperature + times — Python equivalent of
    applyDayStats() in app.js. "Today" is taken as the most recent
    observation's own local date rather than the build machine's date, so a
    build running just after local midnight doesn't misclassify."""
    if not observations:
        return None
    today = max((o.get("obsTimeLocal") or "")[:10] for o in observations if o.get("obsTimeLocal"))
    today_obs = [o for o in observations if (o.get("obsTimeLocal") or "").startswith(today)]
    max_t = min_t = max_time = min_time = None
    temp_sum, count, total_rain = 0.0, 0, 0.0
    for o in today_obs:
        m = o.get("metric", {})
        t = m.get("tempAvg")
        if t is None:
            continue
        local = o.get("obsTimeLocal", "")
        hhmm = local[11:16] if len(local) >= 16 else ""
        # skrajnosti ure, ne urno povprečje (28. 12. 2026: 8,1 namesto izmerjenih 8,6 °C); isto kot history.json
        hi = m["tempHigh"] if m.get("tempHigh") is not None else t
        lo = m["tempLow"] if m.get("tempLow") is not None else t
        if max_t is None or hi > max_t:
            max_t, max_time = hi, hhmm
        if min_t is None or lo < min_t:
            min_t, min_time = lo, hhmm
        temp_sum += t
        count += 1
        total_rain = max(total_rain, _strip_rain_test_offset(m.get("precipTotal") or 0, today))
    if count == 0:
        return None
    # trenutna meritev je lahko že zunaj razpona zaključenih ur (kopija _dayExtremes() v app.js)
    cur, when = ((obs or {}).get("metric") or {}).get("temp"), (obs or {}).get("obsTimeLocal") or ""
    if cur is not None and when.startswith(today):
        if cur > max_t:
            max_t, max_time = cur, when[11:16]
        if cur < min_t:
            min_t, min_time = cur, when[11:16]
    return {"high": max_t, "low": min_t, "avg": temp_sum / count,
            "hiTime": max_time, "loTime": min_time, "rain": total_rain}


def build_history_rows(daily):
    """Mirror applyHistory()'s row markup in app.js exactly (same classes,
    same inline unit-span style) so JS hydration doesn't cause a visible
    style flash when it overwrites these rows with fresh data."""
    u = '<span style="font-size:.74rem;color:var(--muted);margin-left:1px">'
    rows = []
    for d in list(reversed(daily))[:7]:
        rows.append(
            "<tr>"
            f"<td>{fmt_hist_date(d['date'])}</td>"
            f"<td class=\"td-high\">{num(d['tempHigh'], 1)}{u}°C</span></td>"
            f"<td class=\"td-low\">{num(d['tempLow'], 1)}{u}°C</span></td>"
            f"<td>{num(d['tempAvg'], 1)}{u}°C</span></td>"
            f"<td class=\"td-rain\">{num(d['precipTotal'], 1)}{u}mm</span></td>"
            f"<td>{num(d['windspeedAvg'], 1)}{u}km/h</span></td>"
            f"<td style=\"color:var(--purple)\">{num(d['windspeedHigh'], 1)}{u}km/h</span></td>"
            f"<td>{num(d['humidityAvg'], 0)}{u}%</span></td>"
            "</tr>"
        )
    return "\n".join(rows)


def patch_history_table(html, daily):
    rows_html = build_history_rows(daily)
    pattern = re.compile(r'(<tbody id="history-tbody">).*?(</tbody>)', re.S)
    new_html, n = pattern.subn(lambda m: m.group(1) + "\n" + rows_html + "\n          " + m.group(2), html, count=1)
    if n == 0:
        print("OPOZORILO: #history-tbody ni najden — 7-dnevna tabela preskočena.", file=sys.stderr)
        return html
    return new_html


def patch_day_summary(html, stats):
    """Fill the day-high/day-low/day-avg block (and their times) — kept to
    exactly the three items named for pre-rendering; "Dež danes" (day-rain)
    is left as-is."""
    patches = [
        ("day-high", num(stats["high"], 1)),
        ("day-low", num(stats["low"], 1)),
        ("day-avg", num(stats["avg"], 1)),
    ]
    if stats.get("hiTime"):
        patches.append(("day-hi-time", stats["hiTime"]))
    if stats.get("loTime"):
        patches.append(("day-lo-time", stats["loTime"]))
    for elem_id, value_text in patches:
        html, n = _patch_span(html, elem_id, value_text)
        if n == 0:
            print(f"OPOZORILO: dnevni element #{elem_id} ni najden — preskočeno.", file=sys.stderr)
    return html


def main():
    live = "--live" in sys.argv[1:]
    obs = fetch_live_wu() if live else None

    # Urne podatke poberemo enkrat: za naslovno stran (tabela zadnjih 7 dni in dnevni
    # povzetek) in za blok zadnjih 24 ur na straneh, ki imajo markerja WX-24H.
    hourly = fetch_hourly_wu() if live else None

    rc = 0
    for path, tail, cls in TARGETS + town_targets():
        rel = os.path.relpath(path, ROOT)
        if not os.path.exists(path):
            print(f"OPOZORILO: {rel} ne obstaja — preskočeno.", file=sys.stderr)
            continue
        html = open(path, encoding="utf-8").read()
        pm = PLACE_RE.search(html)
        place = (pm.group(1), pm.group(2)) if pm else None

        has_temp = obs and obs.get("metric", {}).get("temp") is not None
        if obs and not has_temp:
            print("OPOZORILO: WU obs brez temp — WX-STATIC pade nazaj na "
                  "dnevni povzetek namesto »temperatura — °C«.", file=sys.stderr)
        block = (build_block_live(obs, tail, cls, place) if has_temp
                 else build_block_history(tail, cls, place))

        if START not in html or END not in html:
            print(f"ERROR: markerjev ni v {rel} — dodaj jih enkrat.", file=sys.stderr)
            rc = 1
            continue
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), block, html, flags=re.S)

        if live and kraji_okvir.je_okvir(new):     # krajevne strani; naslovna stran teh blokov nima
            new = town_blocks.patch_24h(new, hourly, place)
            dez = _strip_rain_test_offset(obs["metric"].get("precipTotal"), (obs.get("obsTimeLocal") or "")[:10]) if has_temp else None
            new = kraji_okvir.napolni_izmerjeno(new, obs if has_temp else None, dez)

        if path == INDEX:
            new = patch_hero_snow(new)
            if live:
                new = patch_pasica(new, pasica_postaja(obs) or fetch_arso_aktivna())
            stats = build_day_stats(hourly, obs) if hourly else None
            if obs:
                new = patch_hero(new, obs)
                if obs.get("metric", {}).get("temp") is not None:
                    new = patch_hero_scales(new, hero_scale_positions(
                        obs, stats["low"] if stats else None, stats["high"] if stats else None))
            if obs and hourly:
                new = patch_yesterday_delta(new, obs, hourly)
            if hourly:
                daily = build_daily_summaries(hourly)
                if daily:
                    new = patch_history_table(new, daily)
                if stats:
                    new = patch_day_summary(new, stats)

        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            print(f"{rel}: posodobljena statična meritev.")
        else:
            print(f"{rel}: brez sprememb.")
    return rc


if __name__ == "__main__":
    sys.exit(main())
