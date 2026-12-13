#!/usr/bin/env python3
"""
tools/generate_story_card.py — dnevna kartica za Instagram/Facebook zgodbo.

Zjutraj pogleda napoved, trenutne meritve, kakovost zraka, cvetni prah,
gobarski indeks in zgodovino postaje (history.json) za Rečico ob Savinji,
nato izmed ~27 tipov kartic ("tem") izbere tisto, ki je danes najbolj
aktualna -- vsaka tema ima več besedilnih različic (skupaj prek 100), da se
kartica čez čas ne ponavlja.

Teme (razvrščene po prioriteti, višja zmaga, če je več hkrati aktualnih):
  FROST, SNOW              — zmrzal / sneg
  STORM_RISK                — nevihta v napovedi
  HEAT_EXTREME               — vročinski ekstrem (>=33 °C)
  UV_EXTREME                  — zelo visok UV (>=9)
  WINDY                        — močni sunki vetra
  AIR_QUALITY_POOR              — slab zrak
  RAIN_HEAVY, RAIN_TIMING         — izdaten dež / kdaj se začne
  HEAT                              — vroč dan (28-33 °C)
  COLD_MORNING                       — hladno jutro
  FOG_MORNING                         — megla
  UV_HIGH                              — visok UV (7-9)
  HUMID_MUGGY                           — soparno
  POLLEN_HIGH                            — visok cvetni prah
  RECORD_WATCH                            — blizu/nad rekordom za ta dan
  VALLEY_DUEL                              — velika razlika do sosednje postaje
  TROPICAL_NIGHT                            — tropska noč za nami
  DROUGHT_DRY_STREAK                         — dolg suh niz
  MUSHROOM                                    — gobarski pogoji
  CRNIVEC                                      — nosilno (nevarno) stanje na prelazu Črnivec
  AIR_QUALITY_GOOD                             — čist zrak
  IGRA                                          — nosilen termični dan (igra Termika)
  VS_YESTERDAY                                   — velika sprememba od včeraj
  PRESSURE_TREND                                  — hiter padec/dvig tlaka
  SUNRISE_SUNSET                                   — dolžina dneva
  MTR_FORECAST                                      — napoved lastnega modela MTR za jutri
  GENERAL                                           — splošni povzetek (fallback)

Zapiše og/story/<YYYY-MM-DD>.jpg (1080x1920) + og/story/latest.json.
Objavita jo tools/post_story_to_facebook.py in post_story_to_instagram.py
prek .github/workflows/daily-story.yml.

POZOR — notranje meritve: fetch_current() spodaj IZBRIŠE blok `indoor` iz
odgovora postaje (glej CLAUDE.md). Na kartico gre samo zunanja temperatura.

Usage:
  python3 tools/generate_story_card.py             # zapiše kartico za danes
  python3 tools/generate_story_card.py --dry-run   # samo izpiše izbrano temo
  python3 tools/generate_story_card.py --list-topics  # izpiše vse teme + št. različic
"""
import datetime
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story_gate  # noqa: E402 — stanje večerne kartice (evening_posted_for)
from crnivec_zones import fetch_drsi_crnivec, pick_zone, with_measurement  # noqa: E402 — deljeno z generate_crnivec_page.py, glej opombo tam

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "og", "story")
BG_DIR = os.path.join(ROOT, "og", "bg")
SITE = "https://meteorec.si"
WORKER = "https://weatherireica1.filip-eremita.workers.dev"
HISTORY = os.path.join(ROOT, "history.json")
GOBE_JSON = os.path.join(ROOT, "gobarska-napoved", "index.json")
MTR_JSON = os.path.join(ROOT, "napoved-modela.json")
MTR_PENDING = os.path.join(ROOT, "tools", ".forecast_pending.json")
IGRA_JSON = os.path.join(ROOT, "igra", "nivo.json")
CRNIVEC_JSON = os.path.join(ROOT, "data", "winter-data.json")

LAT, LON = 46.325779, 14.921137
TZ = ZoneInfo("Europe/Ljubljana")

# Kartico gledajo ljudje zjutraj -- zanima jih preostanek dneva, ne noč za nami.
DAY_START_HOUR = 6

# Koliko starih kartic obdržimo v repozitoriju.
KEEP_DAYS = 14

W, H = 1080, 1920
FONT_DIR = "/usr/share/fonts/truetype/liberation/"

WHITE = (255, 255, 255)
MUTED = (208, 219, 235)
DIM = (168, 182, 203)

# Barvna paleta poudarkov, deljena med temami.
C_BLUE = (96, 165, 250)     # dež
C_ORANGE = (249, 115, 22)   # vročina
C_RED = (244, 63, 94)       # ekstremi/opozorila
C_CYAN = (34, 211, 238)     # splošno/hladno
C_PURPLE = (167, 139, 250)  # nevihta
C_GREEN = (52, 211, 153)    # dober zrak/gobe
C_AMBER = (245, 158, 11)    # UV/cvetni prah/suša

# WMO kode -> kratek slovenski opis (samo tiste, ki jih pri nas res srečamo)
WMO = {
    0: "jasno", 1: "pretežno jasno", 2: "delno oblačno", 3: "oblačno",
    45: "megla", 48: "megla z ivjem",
    51: "rosenje", 53: "rosenje", 55: "močno rosenje",
    61: "rahel dež", 63: "dež", 65: "močan dež",
    71: "rahlo sneženje", 73: "sneženje", 75: "močno sneženje",
    77: "snežna zrna",
    80: "plohe", 81: "plohe", 82: "močne plohe",
    85: "snežne plohe", 86: "močne snežne plohe",
    95: "nevihta", 96: "nevihta s točo", 99: "nevihta s točo",
}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
STORM_CODES = {95, 96, 99}
FOG_CODES = {45, 48}

MES_NOM = {1: "januar", 2: "februar", 3: "marec", 4: "april", 5: "maj",
           6: "junij", 7: "julij", 8: "avgust", 9: "september", 10: "oktober",
           11: "november", 12: "december"}
DNI = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]

# Cvetni prah -- isti pragovi kot na /kakovost-zraka/ (tools/generate_kakovost_zraka_page.py),
# da se izraz "visok cvetni prah" na kartici in na strani ne razideta.
POLLEN_SPECIES = [
    ("grass_pollen", "trave"), ("birch_pollen", "breza"), ("alder_pollen", "jelša"),
    ("mugwort_pollen", "pelin"), ("ragweed_pollen", "ambrozija"),
]
POLLEN_TH = {
    "grass_pollen": (10, 50, 200), "birch_pollen": (10, 100, 1000),
    "alder_pollen": (10, 100, 1000), "mugwort_pollen": (10, 100, 300),
    "ragweed_pollen": (10, 50, 200),
}


# ────────────────────────── pridobivanje podatkov ──────────────────────────

def fetch_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "meteorec-story/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def fetch_forecast():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&hourly=precipitation,precipitation_probability,temperature_2m"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code,"
        "sunrise,sunset,uv_index_max,wind_speed_10m_max,wind_gusts_10m_max,"
        "apparent_temperature_max"
        "&timezone=Europe%2FLjubljana&forecast_days=1&past_days=1"
    )
    return fetch_json(url)


def fetch_air_quality():
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={LAT}&longitude={LON}"
        "&current=european_aqi,pm2_5,pm10"
        "&hourly=grass_pollen,birch_pollen,alder_pollen,mugwort_pollen,ragweed_pollen"
        "&timezone=Europe%2FLjubljana&forecast_days=1"
    )
    try:
        return fetch_json(url)
    except Exception as e:
        print(f"⚠ Kakovost zraka ni dosegljiva: {e}", file=sys.stderr)
        return None


def fetch_arso():
    """Uradna napoved ARSO za Ljubno ob Savinji (najbližji kraj na njihovem seznamu)."""
    try:
        data = fetch_json(f"{WORKER}/arso-forecast")
        today = datetime.datetime.now(TZ).date().isoformat()
        for day in data.get("days", []):
            if day.get("valid_date") == today:
                return day
    except Exception as e:
        print(f"⚠ ARSO napoved ni dosegljiva: {e}", file=sys.stderr)
    return None


def fetch_current():
    """Trenutne meritve postaje.

    Blok `indoor` se IZBRIŠE takoj ob prevzemu -- notranja temperatura in vlaga
    sta Filipova zasebna stvar in ne smeta iz hiše (CLAUDE.md). Kartica gre na
    FB/IG, zato tu ne sme ostati niti sled notranjih meritev.
    """
    try:
        data = fetch_json(f"{WORKER}/ecowitt-current")
        payload = data.get("data") or {}
        payload.pop("indoor", None)
        return payload
    except Exception as e:
        print(f"⚠ Trenutne meritve niso dosegljive: {e}", file=sys.stderr)
        return {}


def fetch_varpolje():
    """Sosednja postaja IREICA7 v Varpolju (~1,6 km jugozahodno), last prijatelja,
    ki jo javno objavlja na varpolje.si.

    Bere se prek workerja (/varpolje-current) in ne neposredno, ker worker
    odgovor tudi počisti. Postaja je gost: sem pride samo kot primerjava, v
    history.json in v učenje modela MTR pa ne gre nikoli (CLAUDE.md).
    """
    try:
        data = fetch_json(f"{WORKER}/varpolje-current")
        temp = (data.get("current") or {}).get("temp_c")
        if temp is None:
            return None
        age_min = None
        upd = data.get("updated_utc")
        if upd:
            stamp = datetime.datetime.fromisoformat(upd.replace("Z", "+00:00"))
            age_min = (datetime.datetime.now(datetime.timezone.utc) - stamp).total_seconds() / 60
        return {"temp": temp, "age_min": age_min}
    except Exception as e:
        print(f"⚠ Sosednja postaja Varpolje ni dosegljiva: {e}", file=sys.stderr)
        return None


def load_history():
    try:
        with open(HISTORY, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠ history.json ni dosegljiv: {e}", file=sys.stderr)
        return {}


def load_gobe_index(today_iso):
    try:
        with open(GOBE_JSON, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("date") == today_iso:
            return data
    except Exception as e:
        print(f"⚠ gobarski indeks ni dosegljiv: {e}", file=sys.stderr)
    return None


def load_igra_level(today_iso):
    """Nivo dneva igre »Termika« -- bere že zapisan igra/nivo.json (piše ga
    tools/generate_igra_page.py), ne sestavlja ga na novo (isto načelo kot pri
    gobarskem indeksu in napovedi MTR).

    Sprejme SAMO današnji nivo iz žive napovedi: kartica ne sme oglaševati
    stropa in dvigov, ki so od včeraj. Zgodba in nivo nastaneta v ločenih
    delavnih tokovih, zato se lahko zgodi, da nivo še ni osvežen -- takrat tema
    preprosto ne pride v poštev in zgodbo dobi druga."""
    try:
        with open(IGRA_JSON, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("datum") == today_iso and data.get("vir") == "open-meteo":
            return data
    except Exception as e:
        print(f"⚠ nivo igre ni dosegljiv: {e}", file=sys.stderr)
    return None


def load_crnivec_weather():
    """Vreme na prelazu Črnivec iz že izračunanega data/winter-data.json (piše
    ga tools/winter_engine.py prek zima-forecast.yml) -- ne preračunava znova,
    isto načelo kot pri gobarskem indeksu/nivoju igre.

    Za razliko od load_igra_level() tu NI strogega "samo današnji datum"
    pogoja: zima-forecast.yml teče ob 5:50 UTC, ta skript pa ob 04:00/05:00
    UTC (dvojni cron, glej CLAUDE.md) -- vrstni red teka ni zagotovljen, zato
    bi strog pogoj temo pogosto izpustil brez pravega razloga. Namesto tega
    samo groba svežina (<20 ur)."""
    try:
        with open(CRNIVEC_JSON, encoding="utf-8") as f:
            data = json.load(f)
        gen = datetime.datetime.fromisoformat(data["generated_at"])
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=datetime.timezone.utc)
        age_h = (datetime.datetime.now(datetime.timezone.utc) - gen).total_seconds() / 3600
        if age_h > 20:
            return None
        crnivec = next((p for p in data.get("passes", []) if p.get("id") == "crnivec"), None)
        weather = (crnivec or {}).get("weather")
        # Isti indeks kot na strani: izmerjena temperatura DRSI, kadar je sveža.
        return with_measurement(weather, fetch_drsi_crnivec()) if weather else None
    except Exception as e:
        print(f"⚠ vreme za Črnivec ni dosegljivo: {e}", file=sys.stderr)
        return None


def load_mtr_forecast(date_iso):
    """Napoved lastnega modela MTR za dan `date_iso` -- bere lokalni napoved-modela.json
    (piše ga tools/predict_recica_mos.py), ne uvaža modela samega (isto načelo kot
    pri gobarskem indeksu).

    Dan se izbere po DATUMU, ne po `lead == 1`: lead je glede na dan nastanka
    datoteke, forecast-verify.yml pa zdaj zamuja ure, zato je ob zagonu zgodbe
    datoteka lahko še včerajšnja — njen lead 1 je potem DANES in bi kartica
    »Jutri po našem modelu« pokazala napačen dan (revizija 1. 10. 2026).

    Za DANES `days` datoteke tmax/tmin nimata (začnejo se jutri); zamrznjena
    jutranja napoved za danes je v čakalni vrsti semaforja (.forecast_pending.json,
    ključ `meteorec`) -- ista, ki jo bo ocenila meritev, ne nova."""
    try:
        with open(MTR_JSON, encoding="utf-8") as f:
            data = json.load(f)
        day = next((d for d in data.get("days", []) if d.get("date") == date_iso), None)
        if day:
            return day
    except Exception as e:
        print(f"⚠ napoved-modela.json ni dosegljiv: {e}", file=sys.stderr)
    try:
        with open(MTR_PENDING, encoding="utf-8") as f:
            for e in json.load(f):
                m = e.get("meteorec") or {}
                if e.get("target_date") == date_iso and m.get("tmax") is not None and m.get("tmin") is not None:
                    return dict(m, date=date_iso, om_tmax=(e.get("open_meteo") or {}).get("tmax"),
                                om_tmin=(e.get("open_meteo") or {}).get("tmin"))
    except Exception as e:
        print(f"⚠ .forecast_pending.json ni dosegljiv: {e}", file=sys.stderr)
    return None


# ────────────────────────── pomožne funkcije ──────────────────────────

def num_sl(x, d=0):
    if x is None:
        return "–"
    return f"{x:.{d}f}".replace(".", ",")


def variant_index(ctx, name, n):
    """Deterministična (a navidez naključna) izbira besedilne različice --
    isti dan in ista tema vedno dasta isto številko, drug dan drugo."""
    h = hashlib.sha256(f"{ctx['date_iso']}|{name}".encode()).hexdigest()
    return int(h[:8], 16) % n


def pick(ctx, name, variants):
    return variants[variant_index(ctx, name, len(variants))]


def dry_streak(hist, end_date):
    """Št. zaporednih dni s <0,2 mm dežja, ki se konča na `end_date` (vključno)."""
    n = 0
    d = end_date
    while True:
        key = d.isoformat()
        entry = hist.get(key)
        if entry is None or (entry.get("precipTotal") or 0) >= 0.2:
            break
        n += 1
        d -= datetime.timedelta(days=1)
    return n


def calendar_day_record(hist, month, day, exclude_year):
    """Najvišja izmerjena tempHigh za ta koledarski dan (katerokoli leto)."""
    best = None
    for key, entry in hist.items():
        try:
            y, m, d = int(key[:4]), int(key[5:7]), int(key[8:10])
        except ValueError:
            continue
        if m == month and d == day and y != exclude_year:
            th = entry.get("tempHigh")
            if th is not None and (best is None or th > best):
                best = th
    return best


# ────────────────────────── kontekst ──────────────────────────

def build_ctx():
    now = datetime.datetime.now(TZ)
    today = now.date()
    fc = fetch_forecast()
    daily = fc.get("daily", {})
    hourly = fc.get("hourly", {})

    # past_days=1 pomeni 2 vnosa v daily: [0]=včeraj, [1]=danes
    i_today = len(daily.get("time", [])) - 1
    i_yday = i_today - 1

    def d(field, i=i_today):
        arr = daily.get(field) or []
        return arr[i] if 0 <= i < len(arr) else None

    times = hourly.get("time", [])
    precip = hourly.get("precipitation", [])
    prob = hourly.get("precipitation_probability", [])
    # samo ure današnjega dne, od DAY_START_HOUR naprej
    idx_today = [i for i, t in enumerate(times)
                 if t.startswith(today.isoformat()) and int(t[11:13]) >= DAY_START_HOUR]

    arso = fetch_arso()
    current = fetch_current()
    varpolje = fetch_varpolje()
    aq = fetch_air_quality()
    hist = load_history()
    gobe = load_gobe_index(today.isoformat())
    igra = load_igra_level(today.isoformat())
    crnivec = load_crnivec_weather()

    yday_key = (today - datetime.timedelta(days=1)).isoformat()
    hist_yesterday = hist.get(yday_key)
    mtr = load_mtr_forecast((today + datetime.timedelta(days=1)).isoformat())
    mtr_today = load_mtr_forecast(today.isoformat())

    ctx = dict(
        now=now, today=today, date_iso=today.isoformat(),
        fc=fc, daily=daily, hourly=hourly, mtr=mtr,
        tmax=d("temperature_2m_max"), tmin=d("temperature_2m_min"),
        code=d("weather_code"), cond=WMO.get(d("weather_code"), ""),
        sunrise=d("sunrise"), sunset=d("sunset"),
        sunrise_y=d("sunrise", i_yday), sunset_y=d("sunset", i_yday),
        uv_max=d("uv_index_max"), wind_max=d("wind_speed_10m_max"),
        gust_max=d("wind_gusts_10m_max"), apparent_max=d("apparent_temperature_max"),
        times=times, precip=precip, prob=prob, idx_today=idx_today,
        rain_total=sum((precip[i] or 0) for i in idx_today),
        max_prob=max([(prob[i] or 0) for i in idx_today], default=0),
        arso=arso, arso_precip=(arso or {}).get("precip") or 0,
        current=current,
        current_temp=((current.get("outdoor") or {}).get("temperature") or {}).get("value"),
        varpolje=varpolje,
        aq=aq, hist=hist, hist_yesterday=hist_yesterday, gobe=gobe, igra=igra,
        crnivec=crnivec,
        evening_done=story_gate.evening_posted_for(today.isoformat()),
    )
    # Temperature kartic so MTR (popravek za dno doline, boljši od surovega Open-Meteo),
    # kadar ima model dan; sicer ostane Open-Meteo. Vsi viri se ne mešajo na isti kartici:
    # `temp_src` pove, kateri je dejansko na njej.
    ctx["om_tmax"], ctx["om_tmin"], ctx["temp_src"] = ctx["tmax"], ctx["tmin"], "Open-Meteo"
    if mtr_today and mtr_today.get("tmax") is not None and mtr_today.get("tmin") is not None:
        ctx["tmax"], ctx["tmin"], ctx["temp_src"] = mtr_today["tmax"], mtr_today["tmin"], "MTR"
    return ctx


# ────────────────────────── registrator tem ──────────────────────────

TOPICS = []


def topic(name, priority):
    def deco(fn):
        TOPICS.append((name, priority, fn))
        return fn
    return deco


TEMP_TOPICS = {"FROST", "HEAT_EXTREME", "HEAT", "COLD_MORNING", "RECORD_WATCH", "GENERAL",
               "FROST_TOMORROW", "COLD_TOMORROW"}


def card(ctx, name, headline, big, big_sub, stats, accent, photo, eyebrow="DANES V REČICI"):
    # Veliko številko teh kartic je temperatura: povej, od kod je (MTR ali Open-Meteo).
    if name in TEMP_TOPICS and ctx.get("temp_src") and "·" not in big_sub:
        big_sub = f"{big_sub} · {ctx['temp_src']}"
    return dict(topic=name, eyebrow=eyebrow, headline=headline, big=big,
                big_sub=big_sub, stats=stats[:3], accent=accent, photo=photo)


# ── FROST ──
@topic("FROST", 95)
def t_frost(ctx):
    if ctx["tmin"] is None or ctx["tmin"] > 0:
        return None
    variants = [
        ("Bo danes\nzmrzovalo?", "pod ničlo ponoči/zjutraj"),
        ("Pozor,\nzmrzal!", "najnižja napovedana temperatura"),
        ("Danes pod\nničlo", "najnižja napovedana temperatura"),
        ("Jutranja\nzmrzal", "termometer pade pod 0 °C"),
        ("Hladna past\nza rastline", "najnižja napovedana temperatura"),
    ]
    headline, big_sub = pick(ctx, "FROST", variants)
    return card(ctx, "FROST", headline, f"{num_sl(ctx['tmin'], 1)} °C", big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_CYAN, "night-fog-valley", eyebrow="POZOR DANES")


# ── SNOW ──
@topic("SNOW", 95)
def t_snow(ctx):
    if ctx["code"] not in SNOW_CODES:
        return None
    variants = [
        ("Danes bo\nzapadel sneg", "napovedano sneženje"),
        ("Bel dan\nv dolini?", "napovedano sneženje"),
        ("Pripravi\nlopato", "napovedano sneženje"),
        ("Zima ni\nrekla zadnje", "napovedano sneženje"),
        ("Sneg se\nvrača", "napovedano sneženje"),
    ]
    headline, big_sub = pick(ctx, "SNOW", variants)
    return card(ctx, "SNOW", headline, ctx["cond"].capitalize(), big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Najnižja temp.", f"{num_sl(ctx['tmin'], 1)} °C"),
                 ("Padavine", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_CYAN, "misty-valley", eyebrow="POZOR DANES")


# ── STORM_RISK ──
@topic("STORM_RISK", 92)
def t_storm(ctx):
    # Sam dnevni WMO kod (95/96/99) ni dovolj -- Open-Meteo z njim včasih
    # označi dan, tudi če je urna verjetnost/količina čez dan nizka (npr. en
    # sam šibek konvektivni signal). Brez te potrditve je kartica že dobila
    # alarmni okvir "POZOR DANES" ob komaj 20-% verjetnosti, kar je zavajajoče.
    if ctx["code"] not in STORM_CODES:
        return None
    if ctx["max_prob"] < 30 and ctx["arso_precip"] < 5 and ctx["rain_total"] < 3:
        return None
    start = None
    for i in ctx["idx_today"]:
        if (ctx["precip"][i] or 0) >= 0.2 or (ctx["prob"][i] or 0) >= 50:
            start = int(ctx["times"][i][11:13])
            break
    # Naslov ne sme trditi konkretnega dela dneva (npr. "popoldne"), ker to
    # ni nujno tisto, kar dejansko pove `big` spodaj -- če ura ni znana, se
    # `big` umakne v splošno "čez dan" in bi bil naslov v nasprotju z njim.
    variants = [
        ("Bo danes\ngrmelo?", "možnost neviht po napovedi"),
        ("Nevihtni dan\nv dolini", "najvišja verjetnost danes"),
        ("Pazi na\nnebo danes", "možnost neviht po napovedi"),
        ("Danes lahko\nzagrmi", "možnost neviht po napovedi"),
        ("Nevihtni\nobeti", "možnost neviht po napovedi"),
    ]
    headline, big_sub = pick(ctx, "STORM_RISK", variants)
    photo = "storm-clouds" if variant_index(ctx, "STORM_RISK", 2) == 0 else "nevihta-2019"
    return card(ctx, "STORM_RISK", headline,
                f"ob {start}. uri" if start is not None else "čez dan", big_sub,
                [("Verjetnost", f"{int(ctx['max_prob'])} %"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Količina dežja", f"{num_sl(max(ctx['rain_total'], ctx['arso_precip']), 1)} mm")],
                C_PURPLE, photo, eyebrow="POZOR DANES")


# ── HEAT_EXTREME ──
@topic("HEAT_EXTREME", 90)
def t_heat_extreme(ctx):
    if ctx["tmax"] is None or ctx["tmax"] < 33:
        return None
    variants = [
        ("Danes bo\npeklensko vroče", "najvišja napovedana temperatura"),
        ("Vročinski\nvrh danes", "najvišja napovedana temperatura"),
        ("Termometer\nponori", "najvišja napovedana temperatura"),
        ("Ekstremna\nvročina", "najvišja napovedana temperatura"),
        ("Danes se\nkuhamo", "najvišja napovedana temperatura"),
    ]
    headline, big_sub = pick(ctx, "HEAT_EXTREME", variants)
    return card(ctx, "HEAT_EXTREME", headline, f"{num_sl(ctx['tmax'], 1)} °C", big_sub,
                [("Najnižja temp.", f"{num_sl(ctx['tmin'], 1)} °C"),
                 ("UV indeks", f"{num_sl(ctx['uv_max'], 1)}" if ctx["uv_max"] is not None else "–"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_RED, "drought", eyebrow="POZOR DANES")


# ── UV_EXTREME ──
@topic("UV_EXTREME", 88)
def t_uv_extreme(ctx):
    if ctx["uv_max"] is None or ctx["uv_max"] < 9:
        return None
    variants = [
        ("UV je danes\nzelo visok", "vrh UV indeksa"),
        ("Sonce danes\nne odpušča", "vrh UV indeksa"),
        ("Zaščita\nobvezna", "vrh UV indeksa"),
        ("Koža v\nnevarnosti", "vrh UV indeksa"),
        ("Ekstremen\nUV danes", "vrh UV indeksa"),
    ]
    headline, big_sub = pick(ctx, "UV_EXTREME", variants)
    return card(ctx, "UV_EXTREME", headline, num_sl(ctx["uv_max"], 1), big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno"),
                 ("Krema+", "obvezna od 11h do 16h")],
                C_AMBER, "spring", eyebrow="POZOR DANES")


# ── WINDY ──
@topic("WINDY", 85)
def t_windy(ctx):
    if ctx["gust_max"] is None or ctx["gust_max"] < 45:
        return None
    variants = [
        ("Danes bo\npihalo", "najmočnejši napovedan sunek"),
        ("Veter se\nkrepi", "najmočnejši napovedan sunek"),
        ("Pridrži\nklobuk", "najmočnejši napovedan sunek"),
        ("Sunkovit\ndan", "najmočnejši napovedan sunek"),
        ("Veter danes\nnagaja", "najmočnejši napovedan sunek"),
    ]
    headline, big_sub = pick(ctx, "WINDY", variants)
    return card(ctx, "WINDY", headline, f"{num_sl(ctx['gust_max'])} km/h", big_sub,
                [("Povprečna hitrost vetra", f"{num_sl(ctx['wind_max'])} km/h"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "spremenljivo")],
                C_PURPLE, "storm-clouds", eyebrow="POZOR DANES")


# ── AIR_QUALITY_POOR ──
@topic("AIR_QUALITY_POOR", 82)
def t_aq_poor(ctx):
    aqi = ((ctx["aq"] or {}).get("current") or {}).get("european_aqi")
    if aqi is None or aqi < 60:
        return None
    variants = [
        ("Zrak danes\nni najboljši", "evropski indeks kakovosti zraka"),
        ("Danes raje\nokna zaprta", "evropski indeks kakovosti zraka"),
        ("Slab zrak\nv dolini", "evropski indeks kakovosti zraka"),
        ("Pozor,\nonesnaženost", "evropski indeks kakovosti zraka"),
        ("Danes zunaj\nne vdihuj globoko", "evropski indeks kakovosti zraka"),
    ]
    headline, big_sub = pick(ctx, "AIR_QUALITY_POOR", variants)
    cur = ctx["aq"]["current"]
    return card(ctx, "AIR_QUALITY_POOR", headline, f"EAQI {int(aqi)}", big_sub,
                [("PM2,5", f"{num_sl(cur.get('pm2_5'), 1)} µg/m³"),
                 ("PM10", f"{num_sl(cur.get('pm10'), 0)} µg/m³"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C")],
                C_AMBER, "drought", eyebrow="POZOR DANES")


# ── RAIN_HEAVY ──
@topic("RAIN_HEAVY", 75)
def t_rain_heavy(ctx):
    if ctx["code"] in STORM_CODES:
        return None
    total = max(ctx["rain_total"], ctx["arso_precip"])
    is_rain = ctx["rain_total"] >= 1.0 or ctx["max_prob"] >= 55 or ctx["arso_precip"] >= 5
    if not is_rain or total < 12:
        return None
    variants = [
        ("Danes bo\nzalilo", "napovedana skupna količina"),
        ("Pripravi\ndežnik", "napovedana skupna količina"),
        ("Izdaten dež\nv napovedi", "napovedana skupna količina"),
        ("Danes bo\nmoker dan", "napovedana skupna količina"),
        ("Veliko dežja\ndanes", "napovedana skupna količina"),
    ]
    headline, big_sub = pick(ctx, "RAIN_HEAVY", variants)
    if ctx["arso_precip"]:
        amount_label = "Skupaj · ARSO"
        amount_val = f"{num_sl(ctx['arso_precip'], 1)} mm"
    else:
        amount_label = "Skupaj · Open-Meteo"
        amount_val = f"{num_sl(ctx['rain_total'], 1)} mm"
    return card(ctx, "RAIN_HEAVY", headline, f"{num_sl(total, 1)} mm", big_sub,
                [(amount_label, amount_val),
                 ("Verjetnost · Open-Meteo", f"{int(ctx['max_prob'])} %"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C")],
                C_BLUE, "rain-overcast")


# ── RAIN_TIMING ──
@topic("RAIN_TIMING", 70)
def t_rain_timing(ctx):
    if ctx["code"] in STORM_CODES:
        return None
    total = max(ctx["rain_total"], ctx["arso_precip"])
    is_rain = ctx["rain_total"] >= 1.0 or ctx["max_prob"] >= 55 or ctx["arso_precip"] >= 5
    if not is_rain or total >= 12:
        return None
    start = None
    for i in ctx["idx_today"]:
        if (ctx["precip"][i] or 0) >= 0.2 or (ctx["prob"][i] or 0) >= 50:
            start = int(ctx["times"][i][11:13])
            break
    if start is None and ctx["idx_today"]:
        start = int(ctx["times"][max(ctx["idx_today"], key=lambda i: ctx["precip"][i] or 0)][11:13])
    variants = [
        ("Kdaj bo danes\nzačelo deževati?", "prvi dež po urni napovedi Open-Meteo"),
        ("Kdaj pride\ndanes dež?", "prvi dež po urni napovedi Open-Meteo"),
        ("Kdaj vzeti\ndežnik?", "prvi dež po urni napovedi Open-Meteo"),
        ("Ura, ko se\nzačne mokro", "prvi dež po urni napovedi Open-Meteo"),
        ("Dež danes\nprihaja", "prvi dež po urni napovedi Open-Meteo"),
    ]
    headline, big_sub = pick(ctx, "RAIN_TIMING", variants)
    if ctx["arso_precip"]:
        amount = ("Dež · ARSO", f"{num_sl(ctx['arso_precip'], 1)} mm")
    else:
        amount = ("Dež · Open-Meteo", f"{num_sl(ctx['rain_total'], 1)} mm")
    return card(ctx, "RAIN_TIMING", headline,
                f"ob {start}. uri" if start is not None else "čez dan", big_sub,
                [amount,
                 ("Verjetnost · Open-Meteo", f"{int(ctx['max_prob'])} %"),
                 ("Najvišja temperatura", f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–")],
                C_BLUE, "rain-overcast")


# ── HEAT ──
@topic("HEAT", 68)
def t_heat(ctx):
    if ctx["tmax"] is None or not (28 <= ctx["tmax"] < 33):
        return None
    variants = [
        ("Kako vroče\nbo danes?", "najvišja napovedana temperatura"),
        ("Danes bo\nvroče", "najvišja napovedana temperatura"),
        ("Poletje\nkaže mišice", "najvišja napovedana temperatura"),
        ("Vroč dan\npred nami", "najvišja napovedana temperatura"),
        ("Danes se\nsegreje", "najvišja napovedana temperatura"),
    ]
    headline, big_sub = pick(ctx, "HEAT", variants)
    return card(ctx, "HEAT", headline, f"{num_sl(ctx['tmax'], 1)} °C", big_sub,
                [("Najnižja temp.", f"{num_sl(ctx['tmin'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_ORANGE, "drought")


# ── COLD_MORNING ──
@topic("COLD_MORNING", 65)
def t_cold_morning(ctx):
    if ctx["tmin"] is None or not (0 < ctx["tmin"] <= 5):
        return None
    variants = [
        ("Hladno jutro\ndanes", "najnižja napovedana temperatura"),
        ("Danes zjutraj\nmrzlo", "najnižja napovedana temperatura"),
        ("Obleci se\ntopleje", "najnižja napovedana temperatura"),
        ("Prvi mraz\nv zraku", "najnižja napovedana temperatura"),
        ("Hladen\nstart dneva", "najnižja napovedana temperatura"),
    ]
    headline, big_sub = pick(ctx, "COLD_MORNING", variants)
    return card(ctx, "COLD_MORNING", headline, f"{num_sl(ctx['tmin'], 1)} °C", big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_CYAN, "misty-valley")


# ── FOG_MORNING ──
@topic("FOG_MORNING", 63)
def t_fog(ctx):
    if ctx["code"] not in FOG_CODES:
        return None
    variants = [
        ("Megla nad\ndolino danes", "vremenska napoved za danes"),
        ("Danes je\ndolina pod odejo", "vremenska napoved za danes"),
        ("Vidljivost\nzjutraj nizka", "vremenska napoved za danes"),
        ("Megleno\njutro", "vremenska napoved za danes"),
        ("Dolina v\nmegli", "vremenska napoved za danes"),
    ]
    headline, big_sub = pick(ctx, "FOG_MORNING", variants)
    return card(ctx, "FOG_MORNING", headline, ctx["cond"].capitalize(), big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Najnižja temp.", f"{num_sl(ctx['tmin'], 1)} °C"),
                 ("Veter", f"{num_sl(ctx['wind_max'])} km/h")],
                C_CYAN, "megla-recica-lastna")


# ── UV_HIGH ──
@topic("UV_HIGH", 60)
def t_uv_high(ctx):
    if ctx["uv_max"] is None or not (7 <= ctx["uv_max"] < 9):
        return None
    variants = [
        ("Visok UV\ndanes", "vrh UV indeksa"),
        ("Sonce danes\npeče močno", "vrh UV indeksa"),
        ("Ne pozabi\nna kremo", "vrh UV indeksa"),
        ("UV indeks\nv rdečem", "vrh UV indeksa"),
        ("Danes previdno\nna soncu", "vrh UV indeksa"),
    ]
    headline, big_sub = pick(ctx, "UV_HIGH", variants)
    return card(ctx, "UV_HIGH", headline, num_sl(ctx["uv_max"], 1), big_sub,
                [("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_AMBER, "spring")


# ── HUMID_MUGGY ──
@topic("HUMID_MUGGY", 58)
def t_muggy(ctx):
    if ctx["tmax"] is None or ctx["apparent_max"] is None or ctx["tmax"] < 22:
        return None
    if ctx["apparent_max"] - ctx["tmax"] < 3.0:
        return None
    variants = [
        ("Danes bo\nsoparno", "občutena temperatura"),
        ("Vlaga danes\nteži", "občutena temperatura"),
        ("Zrak je\nlepljiv", "občutena temperatura"),
        ("Sparen\ndan", "občutena temperatura"),
        ("Danes se\nobčuti huje", "občutena temperatura"),
    ]
    headline, big_sub = pick(ctx, "HUMID_MUGGY", variants)
    return card(ctx, "HUMID_MUGGY", headline, f"{num_sl(ctx['apparent_max'], 1)} °C", big_sub,
                [("Dejanska temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Razlika", f"+{num_sl(ctx['apparent_max'] - ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "soparno")],
                C_ORANGE, "rain-overcast")


# ── POLLEN_HIGH ──
@topic("POLLEN_HIGH", 55)
def t_pollen(ctx):
    hourly = (ctx["aq"] or {}).get("hourly")
    if not hourly:
        return None
    best_key, best_ratio, best_val = None, 0, 0
    for key, label in POLLEN_SPECIES:
        vals = hourly.get(key) or []
        if not vals:
            continue
        v = max(vals)
        th = POLLEN_TH[key]
        ratio = v / th[1] if th[1] else 0  # razmerje proti "zmerni" meji
        if ratio > best_ratio:
            best_key, best_ratio, best_val = key, ratio, v
    if best_key is None or best_ratio < 1.0:
        return None
    label = dict(POLLEN_SPECIES)[best_key]
    variants = [
        ("Danes veliko\ncvetnega prahu", "prevladujoča rastlina danes"),
        ("Alergiki,\npozor danes", "prevladujoča rastlina danes"),
        ("Cvetni prah\nv zraku", "prevladujoča rastlina danes"),
        ("Danes se bo\nkihalo", "prevladujoča rastlina danes"),
        ("Visok pelod\ndanes", "prevladujoča rastlina danes"),
    ]
    headline, big_sub = pick(ctx, "POLLEN_HIGH", variants)
    return card(ctx, "POLLEN_HIGH", headline, label.capitalize(), big_sub,
                [("Vrednost", f"{num_sl(best_val, 1)} zrn/m³"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Vreme", ctx["cond"] or "jasno")],
                C_AMBER, "spring")


# ── RECORD_WATCH ──
@topic("RECORD_WATCH", 48)
def t_record(ctx):
    if ctx["tmax"] is None or not ctx["hist"]:
        return None
    record = calendar_day_record(ctx["hist"], ctx["today"].month, ctx["today"].day, ctx["today"].year)
    if record is None or ctx["tmax"] < record - 1.0:
        return None
    variants = [
        ("Danes lahko\npade rekord", "rekord za ta koledarski dan"),
        ("Zgodovinsko\nvroč dan?", "rekord za ta koledarski dan"),
        ("Danes blizu\nrekorda", "rekord za ta koledarski dan"),
        ("Morda nov\nrekord danes", "rekord za ta koledarski dan"),
        ("Rekord na\nvidiku", "rekord za ta koledarski dan"),
    ]
    headline, big_sub = pick(ctx, "RECORD_WATCH", variants)
    return card(ctx, "RECORD_WATCH", headline, f"{num_sl(ctx['tmax'], 1)} °C", big_sub,
                [("Dosedanji rekord", f"{num_sl(record, 1)} °C"),
                 ("Postaja", "IREICA1"),
                 ("Vreme", ctx["cond"] or "jasno")],
                C_RED, "weather-station")


# ── VALLEY_DUEL ──
# Edina tema, ki primerja dve postaji. Zjutraj je razlika največja: hladen
# zrak se ponoči nabira na dnu doline in dve točki 1,6 km narazen se lahko
# razideta za več stopinj. Meritev Meteoreca je vedno navedena prva -- sosed
# je gost, ne enakovreden vir.
@topic("VALLEY_DUEL", 47)
def t_valley_duel(ctx):
    vp = ctx["varpolje"]
    mine = ctx["current_temp"]
    if not vp or mine is None:
        return None
    # Zastarel posnetek sosedove postaje ni primerjava, ampak dve različni uri.
    if vp["age_min"] is not None and vp["age_min"] > 45:
        return None
    try:
        mine_t = float(mine)
        vp_t = float(vp["temp"])
    except (TypeError, ValueError):
        return None
    diff = mine_t - vp_t
    if abs(diff) < 2.0:
        return None
    variants = [
        ("Dve postaji,\nena dolina", "razlika med Rečico in Varpoljem"),
        ("Dolina ni\npovsod enaka", "razlika med Rečico in Varpoljem"),
        ("Kilometer in pol\nrazlike", "razlika med Rečico in Varpoljem"),
        ("Dolinski\ndvoboj", "razlika med Rečico in Varpoljem"),
        ("Sosedov termometer\nkaže drugače", "razlika med Rečico in Varpoljem"),
    ]
    headline, big_sub = pick(ctx, "VALLEY_DUEL", variants)
    sign = "+" if diff > 0 else "−"
    return card(ctx, "VALLEY_DUEL", headline, f"{sign}{num_sl(abs(diff), 1)} °C", big_sub,
                # Zgodbe nimajo podpisa, zato gre navedba prijatelja na sliko.
                [("Rečica (IREICA1)", f"{num_sl(mine_t, 1)} °C"),
                 ("Varpolje (IREICA7)", f"{num_sl(vp_t, 1)} °C"),
                 ("Postajo deli", "Jaka Robnik")],
                C_CYAN, "misty-valley", eyebrow="REČICA IN VARPOLJE")


# ── TROPICAL_NIGHT ──
@topic("TROPICAL_NIGHT", 46)
def t_tropical_night(ctx):
    hy = ctx["hist_yesterday"]
    if not hy or (hy.get("tempLow") or 0) < 20:
        return None
    variants = [
        ("Ponoči ni\nshladilo", "najnižja temperatura sinoči"),
        ("Tropska noč\nza nami", "najnižja temperatura sinoči"),
        ("Termometer\nni padel", "najnižja temperatura sinoči"),
        ("Vroča noč\nna postaji", "najnižja temperatura sinoči"),
        ("Brez hladu\nponoči", "najnižja temperatura sinoči"),
    ]
    headline, big_sub = pick(ctx, "TROPICAL_NIGHT", variants)
    return card(ctx, "TROPICAL_NIGHT", headline, f"{num_sl(hy['tempLow'], 1)} °C", big_sub,
                [("Najvišja temp. danes", f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–"),
                 ("Postaja", "IREICA1"),
                 ("Vreme", ctx["cond"] or "jasno")],
                C_ORANGE, "night-fog-valley")


# ── DROUGHT_DRY_STREAK ──
@topic("DROUGHT_DRY_STREAK", 44)
def t_drought(ctx):
    if not ctx["hist"]:
        return None
    streak = dry_streak(ctx["hist"], ctx["today"] - datetime.timedelta(days=1))
    if streak < 10:
        return None
    variants = [
        ("Že dolgo\nbrez dežja", "zaporednih suhih dni do včeraj"),
        ("Suša se\nvleče", "zaporednih suhih dni do včeraj"),
        ("Tla so\nžejna", "zaporednih suhih dni do včeraj"),
        ("Dolg suh\nniz", "zaporednih suhih dni do včeraj"),
        ("Dežja že\ndolgo ni", "zaporednih suhih dni do včeraj"),
    ]
    headline, big_sub = pick(ctx, "DROUGHT_DRY_STREAK", variants)
    return card(ctx, "DROUGHT_DRY_STREAK", headline, f"{streak} dni", big_sub,
                [("Današnje padavine", f"{num_sl(ctx['rain_total'], 1)} mm"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–"),
                 ("Postaja", "IREICA1")],
                C_AMBER, "drought")


# ── MUSHROOM ──
@topic("MUSHROOM", 42)
def t_mushroom(ctx):
    g = ctx["gobe"]
    if not g or (g.get("index") or 0) < 55:
        return None
    variants = [
        ("Danes dobri\npogoji za gobe", "gobarski indeks za Rečico"),
        ("Čas za v\ngozd po gobe", "gobarski indeks za Rečico"),
        ("Gobe danes\nrastejo", "gobarski indeks za Rečico"),
        ("Gobarski dan\nv dolini", "gobarski indeks za Rečico"),
        ("Pojdi po\ngobe danes", "gobarski indeks za Rečico"),
    ]
    headline, big_sub = pick(ctx, "MUSHROOM", variants)
    photo = "gobe-lastna" if variant_index(ctx, "MUSHROOM", 2) == 0 else "gobe-inverzija"
    return card(ctx, "MUSHROOM", headline, str(g.get("index")), big_sub,
                [("Ocena", g.get("level", "–")),
                 ("Najobetavnejša", g.get("top_species_sl", "–")),
                 ("Vreme danes", ctx["cond"] or "spremenljivo")],
                C_GREEN, photo)


# ── CRNIVEC ──
# Namig na humorno stran /crnivec/, SAMO ob dejansko nosilnem (nevarnem)
# stanju na prelazu -- vsakodnevna kartica "danes je suho" bi imela isto
# usodo kot stare ARSO objave (glej CLAUDE.md), zato tema pride v poštev
# samo pri conah verige/spolzko. Cono izbere ISTA pick_zone() kot merilnik na
# strani (uvožena iz crnivec_zones, ne podvojena).
@topic("CRNIVEC", 41)
def t_crnivec(ctx):
    weather = ctx["crnivec"]
    if not weather:
        return None
    zone = pick_zone(weather)
    if zone["id"] not in ("verige", "spolzko"):
        return None
    variants = [
        ("Črnivec danes\nzahteva verige", "razmere na prelazu"),
        ("Prelaz Črnivec:\nne kar tako", "razmere na prelazu"),
        ("Čez Črnivec\nsamo previdno", "razmere na prelazu"),
        ("Črnivec: verige\npriporočene", "razmere na prelazu"),
        ("Gor na Črnivec?\nRazmisli", "razmere na prelazu"),
    ]
    headline, big_sub = pick(ctx, "CRNIVEC", variants)
    return card(ctx, "CRNIVEC", headline, zone["label"], big_sub,
                # Zgodbe nimajo podpisa -- vir številke mora biti na sliki.
                [("Izmerjeno (DRSI)" if weather.get("temp_src") == "izmerjeno" else "Temperatura",
                  f"{num_sl(weather.get('temp_c'), 1)} °C"),
                 ("Sneg / 24 h", f"{num_sl(weather.get('expected_snow_cm_24h'), 1)} cm"),
                 ("Neuradna ocena", "crnivec.si")],
                C_CYAN, "misty-valley")


# ── AIR_QUALITY_GOOD ──
@topic("AIR_QUALITY_GOOD", 40)
def t_aq_good(ctx):
    aqi = ((ctx["aq"] or {}).get("current") or {}).get("european_aqi")
    if aqi is None or aqi > 25:
        return None
    variants = [
        ("Zrak danes\nodličen", "evropski indeks kakovosti zraka"),
        ("Globoko\nvdihni", "evropski indeks kakovosti zraka"),
        ("Čist zrak\nv dolini", "evropski indeks kakovosti zraka"),
        ("Danes se\ndiha lepo", "evropski indeks kakovosti zraka"),
        ("Zrak v\nnajboljšem redu", "evropski indeks kakovosti zraka"),
    ]
    headline, big_sub = pick(ctx, "AIR_QUALITY_GOOD", variants)
    cur = ctx["aq"]["current"]
    return card(ctx, "AIR_QUALITY_GOOD", headline, f"EAQI {int(aqi)}", big_sub,
                [("PM2,5", f"{num_sl(cur.get('pm2_5'), 1)} µg/m³"),
                 ("PM10", f"{num_sl(cur.get('pm10'), 0)} µg/m³"),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–")],
                C_GREEN, "spring")


# ── IGRA ──
# Edina tema, ki ne poroča o vremenu, ampak o tem, kaj se z njim danes da
# početi. Uvrsti se SAMO ob res nosilnem dnevu: vsakodnevna kartica o igri bi
# bila oglas in bi imela isto usodo kot stare ARSO objave (glej CLAUDE.md).
# Zgodbe nimajo podpisa in povezave, zato gre naslov strani na sliko samo -- v
# tretjo vrstico statistike, isto kot navedba prijatelja pri VALLEY_DUEL.
@topic("IGRA", 39)
def t_igra(ctx):
    l = ctx["igra"]
    if not l:
        return None
    strop = l.get("strop_m") or 0
    # 1,28 m/s je spuščanje padala med kroženjem -- razlika do dviga v jedru je
    # to, kar igralec res vidi na variu (isto izhodišče kot opis_dneva()
    # v generate_igra_page.py).
    dvig = (l.get("termika_ms") or 0) - 1.28
    # Strop pod vzletiščem na Goltah (~1400 m) pomeni, da se z njih samo
    # spustiš -- to ni dan, s katerim bi kdo vabil v dolino.
    if dvig < 1.7 or strop < 1600:
        return None
    if l.get("koda_vremena") in (45, 48) or (l.get("padavine_mm") or 0) > 0.5:
        return None
    variants = [
        ("Danes\nnosi visoko", "strop termike nad dolino"),
        ("Termika\ndanes dela", "strop termike nad dolino"),
        ("Dan za\nkrila", "strop termike nad dolino"),
        ("Zrak danes\ndviga", "strop termike nad dolino"),
        ("Danes bi\nletel daleč", "strop termike nad dolino"),
        ("Dolina danes\nnosi", "strop termike nad dolino"),
    ]
    headline, big_sub = pick(ctx, "IGRA", variants)
    kor = (l.get("koridor") or {}).get("kratko") or "po dolini"
    return card(ctx, "IGRA", headline, f"{num_sl(strop)} m", big_sub,
                [("Dvigi v jedru", f"{num_sl(l.get('termika_ms'), 1)} m/s"),
                 ("Smer dneva", kor),
                 ("Preleti jo v igri", "meteorec.si/igra")],
                C_CYAN, "misty-valley")


# ── VS_YESTERDAY ──
VS_YESTERDAY_LAST_HOUR = 7

@topic("VS_YESTERDAY", 38)
def t_vs_yesterday(ctx):
    # Samo zjutraj (do 7:00): cron zamuja ure in kartica »danes bo hladneje«
    # opoldne ni novica (19. 10. 2026: šla ven ob 11:44, ohladitev šele popoldne).
    if ctx["now"].hour >= VS_YESTERDAY_LAST_HOUR:
        return None
    hy = ctx["hist_yesterday"]
    if not hy or ctx["tmax"] is None or hy.get("tempHigh") is None:
        return None
    diff = ctx["tmax"] - hy["tempHigh"]
    if abs(diff) < 4.0:
        return None
    # Headline mora ostati napoved, ne trditev o že znanem dnevu: ctx["tmax"]
    # je Open-Meteo napoved za CEL današnji dan, ne dosedanji izmerjeni vrh, in
    # kartica lahko izide že ob 6h zjutraj (glej okno v daily-story.yml) --
    # sedanjiški naslovi ("Danes manj kot včeraj") so pred popoldanskim vrhom
    # zavajajoči, kot je pravilno opozoril bralec.
    if diff > 0:
        variants = [
            ("Danes bo\ntopleje kot včeraj", "napoved proti včerajšnjemu vrhu"),
            ("Segreva\nse", "napoved proti včerajšnjemu vrhu"),
            ("Toplejši dan\nse obeta", "napoved proti včerajšnjemu vrhu"),
            ("Termometer\ngre gor", "napoved proti včerajšnjemu vrhu"),
            ("Danes bo\nvišje kot včeraj", "napoved proti včerajšnjemu vrhu"),
        ]
    else:
        variants = [
            ("Danes bo\nhladneje kot včeraj", "napoved proti včerajšnjemu vrhu"),
            ("Ohladitev\nje tu", "napoved proti včerajšnjemu vrhu"),
            ("Hladnejši dan\nse obeta", "napoved proti včerajšnjemu vrhu"),
            ("Termometer\ngre dol", "napoved proti včerajšnjemu vrhu"),
            ("Danes bo\nmanj kot včeraj", "napoved proti včerajšnjemu vrhu"),
        ]
    headline, big_sub = pick(ctx, "VS_YESTERDAY", variants)
    sign = "+" if diff > 0 else "−"
    return card(ctx, "VS_YESTERDAY", headline, f"{sign}{num_sl(abs(diff), 1)} °C", big_sub,
                [("Napoved danes", f"{num_sl(ctx['tmax'], 1)} °C"),
                 ("Včeraj", f"{num_sl(hy['tempHigh'], 1)} °C"),
                 ("Vreme danes", ctx["cond"] or "spremenljivo")],
                C_ORANGE if diff > 0 else C_CYAN, "weather-station")


# ── PRESSURE_TREND ──
@topic("PRESSURE_TREND", 36)
def t_pressure(ctx):
    hy = ctx["hist_yesterday"]
    pres = ((ctx["current"].get("pressure") or {}).get("relative") or {}).get("value")
    if not hy or pres is None or hy.get("pressureAvg") is None:
        return None
    try:
        pres = float(pres)
    except (TypeError, ValueError):
        return None
    diff = pres - hy["pressureAvg"]
    if abs(diff) < 4.0:
        return None
    if diff < 0:
        variants = [
            ("Tlak danes\nhitro pada", "sprememba od včerajšnjega povprečja"),
            ("Sprememba\nvremena prihaja", "sprememba od včerajšnjega povprečja"),
            ("Barometer\npada", "sprememba od včerajšnjega povprečja"),
            ("Zrak se\npremika", "sprememba od včerajšnjega povprečja"),
            ("Tlak v\nupadu", "sprememba od včerajšnjega povprečja"),
        ]
    else:
        variants = [
            ("Tlak danes\nhitro raste", "sprememba od včerajšnjega povprečja"),
            ("Vreme se\numirja", "sprememba od včerajšnjega povprečja"),
            ("Barometer\nraste", "sprememba od včerajšnjega povprečja"),
            ("Stabilnejše\nvreme prihaja", "sprememba od včerajšnjega povprečja"),
            ("Tlak v\nporastu", "sprememba od včerajšnjega povprečja"),
        ]
    headline, big_sub = pick(ctx, "PRESSURE_TREND", variants)
    sign = "+" if diff > 0 else "−"
    return card(ctx, "PRESSURE_TREND", headline, f"{sign}{num_sl(abs(diff), 1)} hPa", big_sub,
                [("Zdaj", f"{num_sl(pres, 1)} hPa"),
                 ("Povprečje včeraj", f"{num_sl(hy['pressureAvg'], 1)} hPa"),
                 ("Vreme danes", ctx["cond"] or "spremenljivo")],
                C_PURPLE, "dusk-storm")


# ── SUNRISE_SUNSET ──
@topic("SUNRISE_SUNSET", 34)
def t_daylength(ctx):
    if not (ctx["sunrise"] and ctx["sunset"] and ctx["sunrise_y"] and ctx["sunset_y"]):
        return None

    def to_dt(s):
        return datetime.datetime.fromisoformat(s)

    length_today = (to_dt(ctx["sunset"]) - to_dt(ctx["sunrise"])).total_seconds() / 60
    length_yday = (to_dt(ctx["sunset_y"]) - to_dt(ctx["sunrise_y"])).total_seconds() / 60
    delta = length_today - length_yday
    growing = delta >= 0
    variants = [
        ("Dan se danes\ndaljša" if growing else "Dan se danes\nkrajša", "razlika glede na včeraj"),
        ("Svetlobe je\nvse več" if growing else "Svetlobe je\nvse manj", "razlika glede na včeraj"),
        ("Sonce vstaja\nprej" if growing else "Sonce vstaja\npozneje", "razlika glede na včeraj"),
        ("Dnevi se\npodaljšujejo" if growing else "Dnevi se\nkrajšajo", "razlika glede na včeraj"),
        ("Malo več\nsvetlobe danes" if growing else "Malo manj\nsvetlobe danes", "razlika glede na včeraj"),
    ]
    headline, big_sub = pick(ctx, "SUNRISE_SUNSET", variants)
    sign = "+" if delta >= 0 else "−"
    h, m = divmod(int(abs(delta)), 60)
    delta_str = f"{sign}{m} min" if h == 0 else f"{sign}{h} h {m} min"
    return card(ctx, "SUNRISE_SUNSET", headline, delta_str, big_sub,
                [("Sončni vzhod", to_dt(ctx["sunrise"]).strftime("%H:%M")),
                 ("Sončni zahod", to_dt(ctx["sunset"]).strftime("%H:%M")),
                 ("Najvišja temp.", f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–")],
                C_AMBER, "spring")


# ── MTR (naš poskusni model, napoved za jutri) ──
@topic("MTR_FORECAST", 33)
def t_mtr(ctx):
    mtr = ctx.get("mtr")
    if not mtr or mtr.get("tmax") is None or mtr.get("tmin") is None:
        return None
    om_tmax = mtr.get("om_tmax")
    variants = [
        ("Jutri po\nnašem modelu", "MTR — napoved za dno doline"),
        ("Kaj pravi\nMTR za jutri?", "naš poskusni lokalni model"),
        ("MTR napoveduje\nza jutri", "popravek za dno doline"),
        ("Jutrišnja\nnapoved MTR", "naš poskusni model za Rečico"),
        ("Naš model za\njutri pravi", "MTR — poskusna napoved"),
    ]
    headline, big_sub = pick(ctx, "MTR_FORECAST", variants)
    return card(ctx, "MTR_FORECAST", headline, f"{num_sl(mtr['tmax'], 1)} °C", big_sub,
                [("Open-Meteo za jutri", f"{num_sl(om_tmax, 1)} °C" if om_tmax is not None else "–"),
                 ("Najnižja (MTR)", f"{num_sl(mtr['tmin'], 1)} °C"),
                 ("Verjetnost dežja", f"{int(round((mtr.get('pop') or 0) * 100))} %")],
                C_GREEN, "weather-station", eyebrow="MTR — NAŠ MODEL")


# ── GENERAL (fallback, vedno na voljo) ──
@topic("GENERAL", 10)
def t_general(ctx):
    variants = [
        ("Kakšno bo\ndanes vreme?", "najvišja napovedana temperatura"),
        ("Vreme za\ndanes", "najvišja napovedana temperatura"),
        ("Kaj prinaša\ndanašnji dan?", "najvišja napovedana temperatura"),
        ("Napoved za\ndanes", "najvišja napovedana temperatura"),
        ("Danes v\nRečici", "najvišja napovedana temperatura"),
        ("Kakšen dan\nnas čaka?", "najvišja napovedana temperatura"),
        ("Vremenski\npregled", "najvišja napovedana temperatura"),
        ("Danes pri\nnas", "najvišja napovedana temperatura"),
    ]
    headline, big_sub = pick(ctx, "GENERAL", variants)
    photo = "misty-valley" if variant_index(ctx, "GENERAL", 2) == 0 else "weather-station"
    return card(ctx, "GENERAL", headline,
                f"{num_sl(ctx['tmax'], 1)} °C" if ctx["tmax"] is not None else "–", big_sub,
                [("Najnižja temp.", f"{num_sl(ctx['tmin'], 1)} °C" if ctx["tmin"] is not None else "–"),
                 ("Vreme", ctx["cond"] or "spremenljivo"),
                 ("Količina dežja", f"{num_sl(ctx['rain_total'], 1)} mm")],
                C_CYAN, photo)


# Teme, ki govorijo o jutru. Opoldne »kako hladno bo jutro« pove nekaj, kar je
# že mimo (cron zamuja ure, okno objave sega do 18:00). Take teme gredo ven
# samo zjutraj; njihovo mesto je VEČERNA kartica dan prej (evening_card()).
MORNING_TOPICS = {"FROST", "COLD_MORNING", "FOG_MORNING"}
MORNING_LAST_HOUR = 10


def morning_topics_allowed(now, evening_done):
    """Jutranje teme: samo pred MORNING_LAST_HOUR in samo, če jih večerna
    kartica za današnje jutro še ni povedala (dvakrat isto ni novica)."""
    return now.hour < MORNING_LAST_HOUR and not evening_done


def pick_topic(ctx):
    eligible = []
    allow_morning = morning_topics_allowed(ctx["now"], ctx.get("evening_done", False))
    for name, priority, fn in TOPICS:
        if name in MORNING_TOPICS and not allow_morning:
            continue
        try:
            result = fn(ctx)
        except Exception as e:
            print(f"⚠ tema {name} je odpovedala: {e}", file=sys.stderr)
            continue
        if result is not None:
            eligible.append((priority, name, result))
    eligible.sort(key=lambda x: -x[0])
    _, name, result = eligible[0]
    variant = variant_index(ctx, name, 5)
    return result, variant, [n for _, n, _ in eligible]


# ────────────────────────── izris ──────────────────────────

def font(name, size):
    return ImageFont.truetype(FONT_DIR + name, size)


def fit_crop(im, w, h):
    ratio = im.width / im.height
    target = w / h
    if ratio > target:
        new_h, new_w = h, int(ratio * h)
    else:
        new_w, new_h = w, int(w / ratio)
    im = im.resize((new_w, new_h), Image.LANCZOS)
    x = (new_w - w) // 2
    y = (new_h - h) // 3
    return im.crop((x, y, x + w, y + h))


def fit_value_text(draw, text, avail_w):
    """Vrne (besedilo, pisava, širina), ki se prilega `avail_w` -- najprej
    poskusi veliko krepko pisavo (40 pt), nato manjšo (30 pt), nazadnje
    besedilo tudi obreže z » …«. Uporabljeno za desni stolpec v panelu s
    statistiko, kjer vrednost (npr. ime gobje vrste) sicer lahko pade čez
    oznako na levi (glej git zgodovino -- MUSHROOM z dolgim imenom vrste)."""
    for size in (40, 30):
        f = font("LiberationSans-Bold.ttf", size)
        bb = draw.textbbox((0, 0), text, font=f)
        w = bb[2] - bb[0]
        if w <= avail_w:
            return text, f, w
    f = font("LiberationSans-Bold.ttf", 30)
    trimmed = text
    while len(trimmed) > 1:
        trimmed = trimmed[:-1]
        candidate = trimmed.rstrip() + "…"
        bb = draw.textbbox((0, 0), candidate, font=f)
        w = bb[2] - bb[0]
        if w <= avail_w:
            return candidate, f, w
    return "…", f, draw.textbbox((0, 0), "…", font=f)[2]


def render(topic_card, now, current_temp):
    accent = topic_card["accent"]

    bg = Image.open(os.path.join(BG_DIR, topic_card["photo"] + ".jpg")).convert("RGB")
    bg = fit_crop(bg, W, H)
    bg = ImageEnhance.Contrast(bg).enhance(1.1)
    bg = ImageEnhance.Color(bg).enhance(1.1)
    img = bg.convert("RGBA")

    # Gradient: zgoraj rahlo, spodaj skoraj neprozorno -- da je besedilo berljivo
    # tudi na svetli fotografiji.
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for row in range(H):
        t = row / H
        if t < 0.22:
            a = 90 + (t / 0.22) * 30
        elif t < 0.45:
            a = 120 + (t - 0.22) / 0.23 * 70
        else:
            a = 190 + (t - 0.45) / 0.55 * 55
        gd.line([(0, row), (W, row)], fill=(3, 6, 14, int(min(a, 246))))
    img = Image.alpha_composite(img, grad)
    d = ImageDraw.Draw(img)

    f_brand = font("LiberationSans-Bold.ttf", 44)
    f_date = font("LiberationSans-Regular.ttf", 30)
    f_eyebrow = font("LiberationSans-Bold.ttf", 28)
    f_head = font("LiberationSans-Bold.ttf", 84)
    f_big = font("LiberationSans-Bold.ttf", 140)
    f_bigsub = font("LiberationSans-Regular.ttf", 34)
    f_stat_l = font("LiberationSans-Regular.ttf", 27)
    f_cta = font("LiberationSans-Bold.ttf", 34)
    f_foot = font("LiberationSans-Regular.ttf", 26)

    pad = 80
    # Instagram čez zgodbo riše svoj vmesnik: zgoraj profil in napredek,
    # spodaj polje "pošlji sporočilo". Vsebina mora ostati med tema pasovoma,
    # sicer jo aplikacija prekrije.
    safe_top, safe_bot = 200, 1700

    d.rectangle([0, 0, 10, H], fill=accent)

    # ── glava: logo + znamka + datum ──
    logo = Image.open(os.path.join(ROOT, "icon-512.png")).convert("RGBA")
    ls = 96
    logo = logo.resize((ls, ls), Image.LANCZOS)
    img.paste(logo, (pad, safe_top), logo)
    d = ImageDraw.Draw(img)
    d.text((pad + ls + 24, safe_top + 4), "METEOREC", font=f_brand, fill=WHITE)
    datum = f"{DNI[now.weekday()]}, {now.day}. {MES_NOM[now.month]}"
    d.text((pad + ls + 26, safe_top + 56), datum, font=f_date, fill=MUTED)

    # ── eyebrow ──
    y = safe_top + ls + 60
    eb = topic_card["eyebrow"]
    tb = d.textbbox((0, 0), eb, font=f_eyebrow)
    d.rounded_rectangle([pad, y, pad + (tb[2] - tb[0]) + 40, y + 52], radius=26, fill=accent)
    d.text((pad + 20, y + 12), eb, font=f_eyebrow, fill=(6, 10, 18))

    # ── glavno vprašanje ──
    y += 110
    for line in topic_card["headline"].split("\n"):
        d.text((pad, y), line, font=f_head, fill=WHITE)
        y += 98

    # ── velika številka ──
    y += 40
    d.text((pad, y), topic_card["big"], font=f_big, fill=accent)
    y += 168
    d.text((pad, y), topic_card["big_sub"], font=f_bigsub, fill=MUTED)

    # ── panel s tremi podatki, zasidran na dno varnega območja ──
    rows = topic_card["stats"]
    row_h = 104
    panel_h = row_h * len(rows) + 48
    foot_h = 108
    panel_top = safe_bot - foot_h - panel_h

    # Prosojne ploskve morajo iti prek alpha_composite na svoji plasti -- če
    # jih rišemo naravnost na RGBA sliko, PIL obstoječe piksle prepiše namesto
    # zmeša in ob pretvorbi v RGB panel postane povsem bel.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([pad, panel_top, W - pad, panel_top + panel_h],
                         radius=24, fill=(255, 255, 255, 20),
                         outline=(255, 255, 255, 48), width=2)
    ry = panel_top + 24
    for i in range(1, len(rows)):
        dy = ry + row_h * i
        od.line([(pad + 28, dy), (W - pad - 28, dy)], fill=(255, 255, 255, 34), width=1)
    img = Image.alpha_composite(img, overlay)
    d = ImageDraw.Draw(img)

    for label, val in rows:
        d.text((pad + 32, ry + 34), label, font=f_stat_l, fill=DIM)
        lb = d.textbbox((0, 0), label, font=f_stat_l)
        # Vrednost sme segati samo do konca vrstice minus prostor, ki ga že
        # zaseda oznaka (+ presledek) -- prej se je merilo proti celotni
        # širini vrstice, zato je dolga vrednost (npr. ime gobje vrste) padla
        # čez oznako namesto da bi se skrajšala.
        avail_w = (W - pad - 32) - (pad + 32 + (lb[2] - lb[0]) + 24)
        text, vf, vw = fit_value_text(d, val, avail_w)
        # Navpično centriranje glede na dejanski bbox izbrane pisave -- ne
        # more biti fiksen zamik, ker fit_value_text lahko vrne 40pt ali 30pt
        # pisavo in bi bil sicer krajši niz videti poravnan drugače od daljšega.
        vb2 = d.textbbox((0, 0), text, font=vf)
        y_off = row_h // 2 - (vb2[3] - vb2[1]) // 2 - vb2[1]
        d.text((W - pad - 32 - vw, ry + y_off), text, font=vf, fill=WHITE)
        ry += row_h

    # ── noga: trenutno stanje na postaji + CTA ──
    foot_y = panel_top + panel_h + 22
    if current_temp is not None:
        d.text((pad, foot_y), f"Zdaj na postaji IREICA1: {str(current_temp).replace('.', ',')} °C",
               font=f_foot, fill=DIM)
    d.text((pad, foot_y + 44), "Vse meritve v živo na meteorec.si", font=f_cta, fill=accent)

    return img.convert("RGB")


def prune_old(today):
    """Pobriše kartice, starejše od KEEP_DAYS -- repozitorij naj ne raste v nedogled."""
    if not os.path.isdir(OUT_DIR):
        return []
    cutoff = today - datetime.timedelta(days=KEEP_DAYS)
    removed = []
    for name in os.listdir(OUT_DIR):
        if not name.endswith(".jpg"):
            continue
        try:
            d = datetime.date.fromisoformat(name[:10])  # tudi »<datum>-vecer.jpg«
        except ValueError:
            continue
        if d < cutoff:
            os.remove(os.path.join(OUT_DIR, name))
            removed.append(name)
    return removed


def count_variants_by_ast():
    """Prešteje `variants = [...]` sezname v izvorni kodi te datoteke -- za
    --list-topics in za teste (preverjajo, da jih je >=100).

    Statična analiza namesto klica vsake funkcije, ker so mnoge teme
    pogojno upravičene (npr. FROST rabi tmin<=0) in bi jih bilo brez
    pravih podatkov za vsak pogoj težko vse poklicati."""
    import ast
    tree = ast.parse(open(__file__, encoding="utf-8").read())
    counts = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("t_"):
            # Nekatere teme (VS_YESTERDAY, PRESSURE_TREND) imajo dva ločena
            # `variants = [...]` (topleje/hladneje, raste/pada) v if/else vejah
            # -- oba dejansko pridejo na vrsto ob različnih dnevih, zato ju
            # SEŠTEJEMO namesto da bi drugi tiho prepisal prvega.
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Assign) and isinstance(sub.value, ast.List)
                        and len(sub.targets) == 1
                        and getattr(sub.targets[0], "id", None) == "variants"):
                    counts[node.name] = counts.get(node.name, 0) + len(sub.value.elts)
    return counts


# ────────────────────────── večerna kartica (jutri zjutraj) ──────────────────────────

EVENING_LATEST = os.path.join(OUT_DIR, "latest-evening.json")
MORNING_END_HOUR = 9  # »jutro« = ure 0:00-9:00 jutrišnjega dne


def fetch_tomorrow():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&hourly=temperature_2m"
        "&daily=temperature_2m_max,precipitation_sum,weather_code"
        "&timezone=Europe%2FLjubljana&forecast_days=2"
    )
    return fetch_json(url)


def build_evening_ctx():
    """Kontekst za kartico o JUTRIŠNJEM jutru. Min. temperatura je najnižja
    urna vrednost med 0:00 in 9:00 jutri (dnevni minimum bi lahko padel na
    23:59 ob prehodu fronte, kar ni jutro)."""
    now = datetime.datetime.now(TZ)
    tomorrow = now.date() + datetime.timedelta(days=1)
    fc = fetch_tomorrow()
    hourly = fc.get("hourly", {})
    daily = fc.get("daily", {})
    temps = [t for ts, t in zip(hourly.get("time", []), hourly.get("temperature_2m", []))
             if t is not None and ts.startswith(tomorrow.isoformat())
             and int(ts[11:13]) <= MORNING_END_HOUR]
    try:
        i = daily["time"].index(tomorrow.isoformat())
    except (KeyError, ValueError):
        i = None

    def d(field):
        arr = daily.get(field) or []
        return arr[i] if i is not None and i < len(arr) else None

    current = fetch_current()
    ctx = dict(
        now=now, tomorrow=tomorrow, date_iso=tomorrow.isoformat(),
        tmin=min(temps) if temps else None,
        tmax=d("temperature_2m_max"), rain=d("precipitation_sum") or 0,
        code=d("weather_code"), cond=WMO.get(d("weather_code"), ""),
        current_temp=((current.get("outdoor") or {}).get("temperature") or {}).get("value"),
        temp_src="Open-Meteo",
    )
    # MTR je za dno doline boljši od Open-Meteo (ta zmrzal pogosto zgreši za več stopinj).
    # Njegov tmin je nočni minimum dneva; ob zmrzali ravno to zanima bralca.
    mtr = load_mtr_forecast(tomorrow.isoformat())
    if mtr and mtr.get("tmin") is not None and mtr.get("tmax") is not None:
        ctx["om_tmin"] = ctx["tmin"]
        ctx["tmin"], ctx["tmax"], ctx["temp_src"] = mtr["tmin"], mtr["tmax"], "MTR"
    return ctx


def evening_card(ctx):
    """Kartica za jutri zjutraj ali None, če ni nič, kar bi bilo vredno večerne
    objave (samo zmrzal in izrazito hladno jutro, kot pri jutranjih temah)."""
    tmin = ctx["tmin"]
    if tmin is None:
        return None
    stats = [("Najvišja jutri", f"{num_sl(ctx['tmax'], 1)} °C"),
             ("Vreme jutri", ctx["cond"] or "jasno"),
             ("Dež jutri", f"{num_sl(ctx['rain'], 1)} mm")]
    if tmin <= 0:
        name = "FROST_TOMORROW"
        variants = [
            ("Jutri zjutraj\nzmrzal", "napovedan minimum jutri zjutraj"),
            ("Pokrij rastline,\njutri zmrzuje", "napovedan minimum jutri zjutraj"),
            ("Noč pod ničlo", "napovedan minimum jutri zjutraj"),
            ("Jutri bo\nzmrzovalo", "napovedan minimum jutri zjutraj"),
            ("Hladna past\nza rastline", "napovedan minimum jutri zjutraj"),
        ]
        headline, big_sub = pick(ctx, name, variants)
        return card(ctx, name, headline, f"{num_sl(tmin, 1)} °C", big_sub, stats,
                    C_CYAN, "night-fog-valley", eyebrow="POZOR JUTRI ZJUTRAJ")
    if tmin <= 5:
        name = "COLD_TOMORROW"
        variants = [
            ("Jutri zjutraj\nmrzlo", "napovedan minimum jutri zjutraj"),
            ("Jutri zjutraj\nhladen start", "napovedan minimum jutri zjutraj"),
            ("Jutri obleci\ntopleje", "napovedan minimum jutri zjutraj"),
            ("Hladen\nstart jutrišnjega dne", "napovedan minimum jutri zjutraj"),
            ("Jutri zjutraj\nbo sveže", "napovedan minimum jutri zjutraj"),
        ]
        headline, big_sub = pick(ctx, name, variants)
        return card(ctx, name, headline, f"{num_sl(tmin, 1)} °C", big_sub, stats,
                    C_CYAN, "misty-valley", eyebrow="JUTRI ZJUTRAJ")
    return None


def set_output(key, value):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def main_evening(dry):
    ctx = build_evening_ctx()
    result = evening_card(ctx)
    tmin = ctx["tmin"]
    print(f"jutranji minimum za {ctx['date_iso']}: "
          f"{'–' if tmin is None else num_sl(tmin, 1) + ' °C'} ({ctx['temp_src']})")
    if result is None:
        print("večerna kartica: ni potrebna (jutro ni zmrzal ali izrazito hladno)")
        set_output("card", "false")
        return 0
    print(f"predlog: {result['topic']} — {result['headline'].replace(chr(10), ' ')} [{result['big']}]")
    if dry:
        print("(--dry-run: nič ni zapisano)")
        set_output("card", "false")
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    # Na kartici je datum JUTRIŠNJEGA dne: bralec zvečer vidi, za kdaj velja.
    img = render(result, datetime.datetime.combine(ctx["tomorrow"], datetime.time(6, 0), TZ),
                 ctx["current_temp"])
    name = f"{ctx['date_iso']}-vecer.jpg"
    img.save(os.path.join(OUT_DIR, name), "JPEG", quality=90)
    print(f"✓ zapisano: og/story/{name}")
    prune_old(ctx["now"].date())
    meta = {"date": ctx["date_iso"], "topic": result["topic"],
            "image": f"{SITE}/og/story/{name}", "generated_at": ctx["now"].isoformat()}
    with open(EVENING_LATEST, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"✓ zapisano: og/story/latest-evening.json ({meta['image']})")
    set_output("card", "true")
    return 0


def main():
    dry = "--dry-run" in sys.argv
    list_topics = "--list-topics" in sys.argv

    if "--evening" in sys.argv:
        return main_evening(dry)

    if list_topics:
        counts = count_variants_by_ast()
        total = 0
        for name, priority, fn in sorted(TOPICS, key=lambda x: -x[1]):
            n = counts.get(fn.__name__, 0)
            total += n
            print(f"{priority:>3}  {name:<20} {n:>2} različic")
        print(f"\nSkupno tem: {len(TOPICS)}   skupno besedilnih različic: {total}")
        return 0

    ctx = build_ctx()
    result, variant, eligible = pick_topic(ctx)

    print(f"predlog: {result['topic']}#{variant} — {result['headline'].replace(chr(10), ' ')} "
          f"[{result['big']}]")
    print(f"   (upravičene teme danes: {', '.join(eligible)})")
    for label, val in result["stats"]:
        print(f"   {label}: {val}")
    if dry:
        print("(--dry-run: nič ni zapisano)")
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    img = render(result, ctx["now"], ctx["current_temp"])

    name = f"{ctx['today'].isoformat()}.jpg"
    out = os.path.join(OUT_DIR, name)
    img.save(out, "JPEG", quality=90)
    print(f"✓ zapisano: og/story/{name}")

    removed = prune_old(ctx["today"])
    if removed:
        print(f"✓ pobrisane stare kartice: {', '.join(sorted(removed))}")

    meta = {
        "date": ctx["date_iso"],
        "topic": result["topic"],
        "variant": variant,
        "image": f"{SITE}/og/story/{name}",
        "generated_at": ctx["now"].isoformat(),
    }
    with open(os.path.join(OUT_DIR, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"✓ zapisano: og/story/latest.json ({meta['image']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
