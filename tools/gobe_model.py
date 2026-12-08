#!/usr/bin/env python3
"""
tools/gobe_model.py — species-level mushroom fruiting-conditions model.

Computes a 0-100 "gobarski indeks" (favourability-of-conditions index, NOT a
promise of finds) per species, per day (today + 6), per location, driven
entirely by species_rules.yaml — no thresholds live in this file.

Which thermometer drives a species depends on where it fruits: soil
temperature for mycorrhizal species and litter saprotrophs, air temperature for
wood decayers, which sit on a branch above ground and never feel the soil. For
the same reason the geological terrain multiplier does not apply to them.

Rain is read through the species' own fruiting lag (`fruiting_lag_days`,
derived per ecological group in species_rules.yaml): the trigger window ends
lag_min days back, not today. Litter saprotrophs answer a shower within days,
wood decayers a little later, mycorrhizal species only after a week and a
half — so the same downpour lifts their indices on different days.

Inputs
  * Open-Meteo forecast API: daily precipitation + T min/max, hourly soil
    temperature at 6 and 18 cm, soil moisture 3-9 cm, relative humidity,
    dew point and air temperature (for dew-point spread).
  * history.json (IREICA1 station daily summaries): overrides Open-Meteo
    precipitation for past days at the home location, where the station is
    the more accurate source.

Outputs
  * free JSON  — today's overall index (max across species) for the home
    location; safe to publish on GitHub Pages.
  * premium JSON — full 7-day, per-species, per-location forecast with
    human-readable explanations; meant for the gated Worker endpoint,
    NOT for the public repo. Zapisan je v "wire" obliki (glej
    premium_wire()), ne v surovi obliki compute_forecast().
  * premium "today" digest — samo današnji dan, brez razlag in komponent;
    iz njega Worker poganja /premium/notify in preverja pravila alarmov,
    ne da bi moral razčleniti cel (danes ~12 MiB) premium payload.

Usage
  python3 tools/gobe_model.py                       # print summary, write free JSON
  python3 tools/gobe_model.py --out-premium out.json
  python3 tools/gobe_model.py --out-premium-today today.json
  python3 tools/gobe_model.py --no-write            # print only
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_PATH = os.path.join(ROOT, "species_rules.yaml")
HISTORY_PATH = os.path.join(ROOT, "history.json")
FREE_JSON_DEFAULT = os.path.join(ROOT, "gobarska-napoved", "index.json")
PICKER_JSON_DEFAULT = os.path.join(ROOT, "gobarska-napoved", "izbirnik.json")

MODEL_VERSION = "1.3"
FORECAST_DAYS = 7

# Padavinski okni se pri vsaki vrsti zamakneta za njen rastni zamik
# (fruiting_lag_days), zato model potrebuje toliko preteklih dni, da najdaljši
# zamik še vidi celo osnovno okno — glej past_days_needed().
BASE_WINDOW_DAYS = 14   # dolžina okna "zaloga vode v tleh"
TRIGGER_NORM_DAYS = 7   # rain_7d_min je izražen kot 7-dnevna kumulativa
MIN_PAST_DAYS = 14

# Locations come from species_rules.yaml (`locations:`); see load_locations().

HOURLY_VARS = [
    "soil_temperature_6cm",
    "soil_temperature_18cm",
    "soil_moisture_3_to_9cm",
    "relative_humidity_2m",
    "dew_point_2m",
    "temperature_2m",
]
DAILY_VARS = ["precipitation_sum", "temperature_2m_max", "temperature_2m_min"]


# ── data fetching ────────────────────────────────────────────────────────────

def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_locations(rules):
    """Forecast spots from the config. Protected areas are returned separately —
    they are never ranked as picking spots."""
    spots, protected = [], []
    for loc in rules.get("locations", []):
        (protected if loc.get("protected") else spots).append(loc)
    return spots, protected


def past_days_needed(rules):
    """Koliko preteklih dni mora zajeti poizvedba, da ima tudi vrsta z
    najdaljšim zamikom polno osnovno okno (zamik + 14 dni pred njim)."""
    lags = [int(sp["fruiting_lag_days"]["max"]) for sp in rules.get("species", [])
            if sp.get("fruiting_lag_days")]
    return max(MIN_PAST_DAYS, (max(lags) if lags else 0) + BASE_WINDOW_DAYS)


# Med poskusi ob prehodni napaki (SSL handshake/read timeout proti
# Open-Meteo) — 19.–20. 9. 2026 je bilo v eni uri sedem zaporednih tekov
# gobe-forecast.yml neuspešnih iz istega razloga, ker en sam spodleteli klic
# takoj sesuje cel tek (97 lokacij v enem klicu je velika, počasna zahteva).
# Ročno ponavljanje celega delovnega toka je počasno in drago v primerjavi s
# tem, da skripta sama počaka in poskusi znova.
FETCH_RETRY_DELAYS_S = (5, 15, 45)


def om_wait_seconds(headers, default, now=None):
    """Čakanje ob 429 po glavah Open-Meteo (8. 12. 2026: X-RateLimit-Reset = epoha v sekundah, okno 60 s;
    Retry-After ima prednost). Brez glav ali s smetjo vrne privzeto. Kopija: worker.js _omWaitMs,
    winter_engine.om_wait_seconds."""
    def num(name):
        try:
            return float(headers.get(name)) if headers is not None and headers.get(name) is not None else None
        except (TypeError, ValueError):
            return None
    sec = num("Retry-After")
    if sec is None:
        reset = num("X-RateLimit-Reset")
        if reset is not None:
            sec = reset - (time.time() if now is None else now) if reset > 1e9 else reset
    if sec is None or sec != sec:
        return default
    return min(60, max(1, sec + 1))


def fetch_forecast(spots, past_days=MIN_PAST_DAYS):
    params = urllib.parse.urlencode({
        "latitude": ",".join(str(s["lat"]) for s in spots),
        "longitude": ",".join(str(s["lon"]) for s in spots),
        "daily": ",".join(DAILY_VARS),
        "hourly": ",".join(HOURLY_VARS),
        "past_days": past_days,
        "forecast_days": FORECAST_DAYS,
        "timezone": "Europe/Ljubljana",
    }, safe=",")
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    delays = [0] + list(FETCH_RETRY_DELAYS_S)
    for i in range(len(delays)):
        delay = delays[i]
        if delay:
            print(f"Open-Meteo poskus {i + 1}/{len(delays)} čez {delay}s …")
            time.sleep(delay)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            return data if isinstance(data, list) else [data]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            if i < len(delays) - 1:
                print(f"✗ Open-Meteo (poskus {i + 1}/{len(delays)}): {e} — poskusim znova")
                if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                    # naslednji poskus počaka do ponastavitve okna, ne le privzetih 5/15/45 s
                    delays[i + 1] = max(delays[i + 1], om_wait_seconds(e.headers, delays[i + 1]))
    raise last_err


def load_station_precip(path=HISTORY_PATH):
    """IREICA1 daily precipitation totals keyed by ISO date, from history.json."""
    try:
        with open(path, encoding="utf-8") as f:
            hist = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    out = {}
    for day, rec in hist.items():
        p = rec.get("precipTotal")
        if isinstance(p, (int, float)):
            out[day] = float(p)
    return out


# ── per-location daily series ────────────────────────────────────────────────

def daily_mean(hourly, var, times):
    """Bucket an hourly variable into daily means keyed by ISO date."""
    vals = hourly.get(var) or []
    buckets = {}
    for i, t in enumerate(times):
        v = vals[i] if i < len(vals) else None
        if v is None:
            continue
        d = t[:10]
        s, n = buckets.get(d, (0.0, 0))
        buckets[d] = (s + v, n + 1)
    return {d: s / n for d, (s, n) in buckets.items() if n}


def build_series(loc, station_precip=None):
    """Normalise one Open-Meteo location block into aligned daily series."""
    daily = loc.get("daily") or {}
    dates = daily.get("time") or []
    precip = [(p if p is not None else 0.0) for p in (daily.get("precipitation_sum") or [])]
    precip += [0.0] * (len(dates) - len(precip))

    today = dt.date.today().isoformat()
    if station_precip:
        # Station rain gauge beats the model grid for days already measured.
        for i, d in enumerate(dates):
            if d < today and d in station_precip:
                precip[i] = station_precip[d]

    hourly = loc.get("hourly") or {}
    htimes = hourly.get("time") or []
    means = {var: daily_mean(hourly, var, htimes) for var in HOURLY_VARS}

    def soil_temp_at(d):
        # "Soil temperature 6-18 cm": mean of both depths, or whichever exists.
        t6 = means["soil_temperature_6cm"].get(d)
        t18 = means["soil_temperature_18cm"].get(d)
        vals = [v for v in (t6, t18) if v is not None]
        return sum(vals) / len(vals) if vals else None

    tmin = daily.get("temperature_2m_min") or []
    return {
        "dates": dates,
        "precip": precip,
        "tmin": [tmin[i] if i < len(tmin) else None for i in range(len(dates))],
        "soil_temp": [soil_temp_at(d) for d in dates],
        "soil_moisture": [means["soil_moisture_3_to_9cm"].get(d) for d in dates],
        "rh": [means["relative_humidity_2m"].get(d) for d in dates],
        "dewpoint": [means["dew_point_2m"].get(d) for d in dates],
        "tair": [means["temperature_2m"].get(d) for d in dates],
    }


def rain_lag_window(series, i, lag_min, lag_max):
    """Cumulative precipitation that fell lag_min..lag_max days before day i.
    Returns 0 when the window lies entirely before the start of the series —
    the caller must fetch enough past days (see past_days_needed()), otherwise
    a truncated window silently under-reports rain."""
    hi = i - lag_min
    if hi < 0:
        return 0.0
    lo = max(0, i - lag_max)
    return sum(series["precip"][lo:hi + 1])


def temp_drop_triggered(series, i, cfg):
    """True if a night-cooling event (per scoring.temp_drop config) occurred
    on day i or within persist_days before it."""
    window = int(cfg["window_days"])
    min_drop = float(cfg["min_drop_c"])
    persist = int(cfg["persist_days"])
    tmin = series["tmin"]

    def drop_at(k):
        prev = [t for t in tmin[max(0, k - window):k] if t is not None]
        if not prev or tmin[k] is None:
            return False
        return (sum(prev) / len(prev)) - tmin[k] >= min_drop

    return any(drop_at(k) for k in range(max(0, i - persist), i + 1))


# ── scoring primitives (all thresholds come from config) ─────────────────────

def trapezoid(x, lo, opt_lo, opt_hi, hi):
    """0 below lo and above hi, 1 between opt_lo and opt_hi, linear ramps between."""
    if x is None or x <= lo or x >= hi:
        return 0.0
    if x < opt_lo:
        return (x - lo) / (opt_lo - lo)
    if x > opt_hi:
        return (hi - x) / (hi - opt_hi)
    return 1.0


def ramp(x, lo, hi):
    """0 at/below lo, 1 at/above hi, linear between."""
    if x is None:
        return None
    if x <= lo:
        return 0.0
    if x >= hi:
        return 1.0
    return (x - lo) / (hi - lo)


def rain_score(cum_mm, min_mm, rain_cfg):
    """Ratio-to-threshold score, capped at 1.0, decaying when oversaturated.
    Returns (score, state) where state ∈ {pod_pragom, nad_pragom, prenamoceno}."""
    if min_mm <= 0:
        return 1.0, "nad_pragom"
    ratio = cum_mm / min_mm
    over_start = float(rain_cfg["oversat_ratio"])
    over_end = float(rain_cfg["oversat_max_ratio"])
    over_floor = float(rain_cfg["oversat_factor"])
    if ratio < 1.0:
        return ratio, "pod_pragom"
    if ratio <= over_start:
        return 1.0, "nad_pragom"
    if ratio >= over_end:
        return over_floor, "prenamoceno"
    frac = (ratio - over_start) / (over_end - over_start)
    return 1.0 - frac * (1.0 - over_floor), "prenamoceno"


def in_season(date, season):
    """True if date falls inside the species' 'MM.DD'..'MM.DD' window
    (window may wrap over New Year)."""
    def md(s):
        m, d = s.split(".")
        return int(m), int(d)
    start, end = md(season["start"]), md(season["end"])
    cur = (date.month, date.day)
    if start <= end:
        return start <= cur <= end
    return cur >= start or cur <= end


# ── opažanja bralcev: že rastoča vrsta na območju (STIKALO, privzeto izklopljeno) ──────
#
# Komentar bralca (9. 10. 2026): »Če so že sedaj rasle, bodo hitro, kjer bo dovolj dežja; če niso, ne bodo,
# ker še ni podgobja.« Model tega ne ve — zamik je privzet za skupino. Javna opažanja (`/gobe/opazovanja`,
# vrsta = točno `name_sl`, območje = ime območja modela) so zato lahko signal, da je vrsta na območju
# ŽE aktivna; takrat se ji zamik skrajša (OBS_LAG) in sprožilni dež šteje prej.
#
# NI VKLOPLJENO samodejno: CLAUDE.md prepoveduje popravljanje indeksa po opažanjih, dokler te odločitve ni.
# Vklop: `--use-observations` ali GOBE_USE_OBSERVATIONS=1. Brez stikala je izhod bit-za-bit enak.
# Opažanja so javen, nepreverjen vnos, zato je signal strog: najmanj OBS_MIN_COUNT opažanj iste vrste
# na istem območju, na najmanj OBS_MIN_DAYS različnih dneh, v zadnjih OBS_ACTIVE_DAYS dneh; velja samo
# za OBS_APPLIES_TO in zamik se nikoli ne podaljša. Vrednosti niso umerjene na terenu.
WORKER = "https://weatherireica1.filip-eremita.workers.dev"
WORKER_UA = "Mozilla/5.0 (compatible; meteorec-bot/1.0; +https://meteorec.si/o-postaji.html)"
OBS_ACTIVE_DAYS = 21
OBS_MIN_COUNT = 3
OBS_MIN_DAYS = 2
OBS_APPLIES_TO = ("mikorizna",)
OBS_LAG = (3, 10)   # enak kot lesne vrste: dež pred 3–10 dnevi


def fetch_observations(timeout=15):
    """Javna opažanja iz workerja. Vrne seznam ali None (nedosegljivo — izračun gre naprej brez njih)."""
    url = f"{WORKER}/gobe/opazovanja?dni={OBS_ACTIVE_DAYS}"
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": WORKER_UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
        print(f"⚠ opažanja nedosegljiva ({e}) — izračun brez njih", file=sys.stderr)
        return None
    obs = data.get("opazovanja") if isinstance(data, dict) else None
    return obs if isinstance(obs, list) else None


def species_aliases(rules):
    """Ime, kot ga bralec vpiše → id vrste. Poleg celotnega `name_sl` še del pred oklepajem, del v
    oklepaju (»Jurček« za »Jesenski goban (Jurček)«) in latinsko ime. Ime, ki bi pripadalo več vrstam, se
    zavrže — raje zgrešiti opažanje kot ga pripisati napačni vrsti."""
    found = {}
    for sp in rules["species"]:
        if not sp.get("gets_index"):
            continue
        names = {sp["name_sl"], sp.get("name_lat") or ""}
        base, _, rest = sp["name_sl"].partition("(")
        names.add(base)
        names.add(rest.rstrip(") "))
        for n in names:
            n = n.strip().casefold()
            if n:
                found.setdefault(n, set()).add(sp["id"])
    return {n: next(iter(ids)) for n, ids in found.items() if len(ids) == 1}


def active_species_areas(observations, rules, today):
    """Množica (id vrste, ime območja), kjer je vrsta po opažanjih že aktivna.
    Neznana vrsta ali območje, pokvarjen vnos in opažanje izven okna se tiho preskočijo."""
    by_name = species_aliases(rules)
    counts = {}
    for o in observations or []:
        try:
            sid = by_name.get(str(o["vrsta"]).strip().casefold())
            area = str(o["obmocje"]).strip()
            day = dt.datetime.fromisoformat(str(o["ts"]).replace("Z", "+00:00")).date()
        except (KeyError, ValueError, TypeError):
            continue
        if o.get("kolicina") == "nic":   # »iskal sem, a nisem našel« ni znak, da je vrsta aktivna
            continue
        if not sid or not area or not (0 <= (today - day).days <= OBS_ACTIVE_DAYS):
            continue
        counts.setdefault((sid, area), []).append(day)
    return {k for k, days in counts.items() if len(days) >= OBS_MIN_COUNT and len(set(days)) >= OBS_MIN_DAYS}


# ── per-species evaluation ───────────────────────────────────────────────────

def eval_species(sp, series, i, date, spot, rules, active=False):
    """Score one species for one day at one location.
    `active`: vrsta je po opažanjih bralcev že aktivna na tem območju (glej OBS_*).
    Returns {index, explanation, components}."""
    weights = rules["weights"]
    scoring = rules["scoring"]

    if not in_season(date, sp["season"]):
        return {
            "index": 0,
            "explanation": f"Izven sezone ({sp['season']['start']}–{sp['season']['end']}).",
            "components": {},
        }

    parts = []       # explanation fragments, most important first
    components = {}

    # Temperature — trapezoid over the species' optimal window. Which
    # thermometer counts depends on where the fungus actually fruits: a wood
    # decayer sits on a branch above ground, so soil temperature at 6-18 cm
    # says nothing about it — for those the air temperature decides.
    if sp.get("ecology") == "lesna":
        shoulder = float(scoring["temperature"]["air_shoulder_c"])
        at = sp["air_temp"]
        lo, hi = float(at["min"]), float(at["max"])
        curve = (lo - shoulder, lo, hi, hi + shoulder)
        temp, temp_label = series["tair"][i], "zračna temp."
    else:
        stc = sp["soil_temp"]
        curve = (stc["min"], stc["opt_low"], stc["opt_high"], stc["max"])
        temp, temp_label = series["soil_temp"][i], "talna temp."
    f_t = trapezoid(temp, *curve)
    components["temperature"] = f_t
    if temp is None:
        parts.append(f"{temp_label} ni na voljo")
    else:
        if f_t >= 1.0:
            state = "optimalna"
        elif f_t <= 0.0:
            state = "izven razpona vrste"
        elif temp < curve[1]:
            state = "pod optimalnim oknom"
        else:
            state = "nad optimalnim oknom"
        parts.append(f"{temp_label} {temp:.1f} °C {state}")

    # Rain — both windows are shifted back by the species' fruiting lag, so what
    # counts is the rain that could have started the fruit body visible today,
    # not the rain that just fell. A litter saprotroph fruits days after a
    # shower; a mycorrhizal bolete needs a week and a half, and until then the
    # same rain must not lift its index.
    rain_cfg = scoring["rain"]
    lag = sp["fruiting_lag_days"]
    lag_min, lag_max = int(lag["min"]), int(lag["max"])
    if active and sp.get("ecology") in OBS_APPLIES_TO:
        new_min, new_max = min(lag_min, OBS_LAG[0]), min(lag_max, OBS_LAG[1])
        if (new_min, new_max) != (lag_min, lag_max):
            lag_min, lag_max = new_min, new_max
            parts.append(f"opažena v zadnjih {OBS_ACTIVE_DAYS} dneh, zamik skrajšan")

    # Trigger: rain inside the species' lag window. Its length differs per
    # ecological group, so the 7-day-equivalent threshold is scaled to the
    # window — groups stay comparable instead of the widest window winning.
    trig_days = lag_max - lag_min + 1
    trig_mm = rain_lag_window(series, i, lag_min, lag_max)
    trig_min = float(sp["rain_7d_min"]) * trig_days / TRIGGER_NORM_DAYS
    f_trig, trig_state = rain_score(trig_mm, trig_min, rain_cfg)

    # Base: soil water reserve the mycelium had going into that trigger — the
    # 14 days up to the most recent edge of the lag window, so it contains the
    # trigger window the way the old 14-day sum contained the 7-day one.
    base_mm = rain_lag_window(series, i, lag_min, lag_min + BASE_WINDOW_DAYS - 1)
    f_base, base_state = rain_score(base_mm, float(sp["rain_14d_min"]), rain_cfg)

    components["rain_trigger"] = f_trig
    components["rain_base"] = f_base
    trig_txt = {"pod_pragom": "pod pragom", "nad_pragom": "nad pragom",
                "prenamoceno": "prenamočeno"}[trig_state]
    parts.append(f"sprožilni dež pred {lag_min}–{lag_max} dnevi "
                 f"{trig_mm:.1f}/{trig_min:.0f} mm ({trig_txt})")
    if base_state == "prenamoceno" and trig_state != "prenamoceno":
        parts.append("zaloga vode v tleh kaže prenamočenost")

    # Soil moisture and air humidity stay on the current day on purpose: the
    # lag windows above ask whether the fruit body was ever started, these ask
    # whether it can swell and not dry out today.
    smc = scoring["soil_moisture"]
    f_sm = ramp(series["soil_moisture"][i], float(smc["dry"]), float(smc["full"]))
    components["soil_moisture"] = 0.0 if f_sm is None else f_sm
    if f_sm is not None and f_sm <= 0.0:
        parts.append("tla suha")

    # Air humidity ramp, lifted to 1.0 when dew-point spread says saturated air
    hc = scoring["humidity"]
    f_h = ramp(series["rh"][i], float(hc["rh_low"]), float(hc["rh_full"]))
    tair, td = series["tair"][i], series["dewpoint"][i]
    if (tair is not None and td is not None
            and tair - td <= float(hc["dewpoint_spread_full"])):
        f_h = 1.0
    components["humidity"] = 0.0 if f_h is None else f_h

    # Night-cooling trigger
    if sp.get("requires_temp_drop"):
        triggered = temp_drop_triggered(series, i, scoring["temp_drop"])
        components["temp_drop"] = 1.0 if triggered else 0.0
        parts.append("nočna ohladitev zaznana" if triggered else "čaka na nočno ohladitev")
    else:
        components["temp_drop"] = 1.0  # species doesn't need the trigger

    # Display copy of components — drops temp_drop for species that don't use
    # it (there it's a fixed 1.0 bypass for the score sum below, not a real
    # per-day signal, so showing it in a "why" breakdown would be misleading).
    display_components = dict(components)
    if not sp.get("requires_temp_drop"):
        display_components.pop("temp_drop", None)

    score = 100.0 * sum(float(weights[k]) * components[k] for k in weights)

    # Soft elevation preference dampener
    ep = sp.get("elevation_pref_m")
    if ep and not (float(ep["min"]) <= spot["elev_m"] <= float(ep["max"])):
        score *= float(scoring["elevation"]["out_of_range_factor"])
        parts.append("lokacija izven višinske preference vrste")

    # Local-presence prior: a weather-favourable but locally rare/absent species
    # must not top the list (scientific honesty — see species 'frequency' text).
    ff = float(sp.get("frequency_factor", 1.0))
    if ff < 1.0:
        score *= ff
        if ff <= 0.4:
            parts.append("lokalno redka/odsotna vrsta")

    # Geological terrain affinity — match/mismatch multiplier. Ne velja za
    # lesne vrste: te rastejo na lesu, ne v tleh, zato jim podlaga gozda ne
    # more dvigniti ali znižati možnosti (bezgovi uhljevki je prej dvigovala).
    gcfg = scoring.get("geology") or {}
    affinity = sp.get("geology_affinity", "nevtralna")
    terrain = spot.get("terrain")
    if sp.get("ecology") == "lesna":
        pass
    elif affinity == "nevtralna" or not terrain:
        pass
    elif affinity == terrain:
        score *= float(gcfg.get("match_factor", 1.0))
        parts.append(f"geološko ugodno ({terrain})")
    else:
        score *= float(gcfg.get("mismatch_factor", 1.0))
        parts.append(f"geološko manj ugodno (vrsta preferira {affinity})")

    explanation = ", ".join(parts[:4])
    explanation = explanation[0].upper() + explanation[1:] + "."
    return {
        "index": max(0, min(100, round(score))),
        "explanation": explanation,
        "components": {k: round(100 * v) for k, v in display_components.items()},
    }


def level(p):
    """Sentence case, not ALL CAPS — 'Zelo neugodno' still lets the reader
    know growth is unlikely without the flat finality of the old "BREZ"
    (the index isn't a presence/absence claim, see build_body's hero note)."""
    if p >= 75: return "Odlično"
    if p >= 55: return "Dobro"
    if p >= 35: return "Zmerno"
    if p >= 18: return "Slabo"
    return "Zelo neugodno"


# ── forecast assembly ────────────────────────────────────────────────────────

def compute_forecast(rules, spots, locs, station_precip, protected=None, active=None):
    today = dt.date.today()
    # Only edible / conditionally-edible species get a foraging index; the rest
    # (poisonous, protected, inedible) live in the config solely as reference and
    # as each edible species' dangerous-double note.
    indexed = [sp for sp in rules["species"] if sp.get("gets_index")]
    # Same dry/full normalisation the per-species scorer uses (ramp()), so the
    # exposed "soil moisture fullness %" reads consistently with why species
    # scored the way they did — not a second, differently-calibrated number.
    smc = rules["scoring"]["soil_moisture"]
    # Static per-species metadata is emitted once, keyed by id; the per-day
    # entries below carry only {id, index, explanation} to keep the payload small.
    species_meta = {sp["id"]: {
        "name_sl": sp["name_sl"],
        "name_lat": sp["name_lat"],
        "edibility": sp.get("edibility"),
        "ecology": sp.get("ecology"),
        # Zamik pove, kateri dež je vrsto sploh lahko sprožil — na kartici stoji
        # ob razlagi, da je vidno, zakaj ista ploha pri dveh vrstah ne šteje enako.
        "lag_days": [int(sp["fruiting_lag_days"]["min"]),
                     int(sp["fruiting_lag_days"]["max"])],
        "doubles": sp.get("doubles") or None,
    } for sp in indexed}
    out_locations = []
    for spot, loc in zip(spots, locs):
        series = build_series(loc, station_precip if spot.get("home") else None)
        dates = series["dates"]
        iso = today.isoformat()
        ti = dates.index(iso) if iso in dates else past_days_needed(rules)

        days = []
        for i in range(ti, min(ti + FORECAST_DAYS, len(dates))):
            date = dt.date.fromisoformat(dates[i])
            species_out = []
            for sp in indexed:
                r = eval_species(sp, series, i, date, spot, rules,
                                 active=bool(active) and (sp["id"], spot["name"]) in active)
                species_out.append({
                    "id": sp["id"],
                    "index": r["index"],
                    "explanation": r["explanation"],
                    "components": r["components"],
                })
            species_out.sort(key=lambda s: s["index"], reverse=True)
            overall = max((s["index"] for s in species_out), default=0)
            sm_full = ramp(series["soil_moisture"][i], float(smc["dry"]), float(smc["full"]))
            days.append({
                "date": dates[i],
                "overall": overall,
                "level": level(overall),
                "soil_moisture_pct": None if sm_full is None else round(100 * sm_full),
                "species": species_out,
            })
        out_locations.append({
            "name": spot["name"],
            "lat": spot["lat"],
            "lon": spot["lon"],
            "elev_m": spot["elev_m"],
            "terrain": spot.get("terrain"),
            "home": bool(spot.get("home")),
            "days": days,
        })
    return {
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "model_version": MODEL_VERSION,
        "species_indexed": len(indexed),
        "species_meta": species_meta,
        "terrains": {t["id"]: t["name_sl"] for t in rules.get("terrains", [])},
        "ecologies": {e["id"]: e["name_sl"] for e in rules.get("ecologies", [])},
        "protected_areas": [p["name"] for p in (protected or [])],
        "locations": out_locations,
    }


def premium_wire(premium):
    """Zapis premium napovedi za prenos in KV — ista vsebina, manjši zapis.

    97 lokacij × 7 dni × 108 vrst = 73k vnosov, in razlaga ("Talna temp.
    20.3 °C optimalna, sprožilni dež …") je pri veliki večini teh vnosov
    dobesedno ista — unikatnih je le ~19k. Zato gredo razlage v skupen
    seznam `explanations`, vnos vrste pa nosi samo kazalec `e`. Skupaj s
    kompaktnim zapisom (brez `indent`) to payload skrči z ~27 MB na ~12 MiB,
    stisnjen pa je ~0,5 MiB (glej gobe-forecast.yml — v Worker gre gzipan).

    Vnos vrste NAMENOMA obdrži `components`: odjemalec iz njih riše stolpce
    faktorjev, kot polje pa bi jih moral razumeti tudi Worker in bi se dva
    zapisa razšla ob vsaki novi komponenti.

    `locations_count` je spredaj zato, da Worker po dekompresiji preveri
    smiselnost payloada že iz prvega odseka toka, brez razčlenjevanja celote
    (glej /premium/data v worker.js).
    """
    pool, index = [], {}

    def eid(text):
        i = index.get(text)
        if i is None:
            i = index[text] = len(pool)
            pool.append(text)
        return i

    locations = []
    for loc in premium["locations"]:
        days = []
        for day in loc["days"]:
            days.append({**day, "species": [
                {"id": s["id"], "index": s["index"], "e": eid(s["explanation"]),
                 "components": s["components"]}
                for s in day["species"]
            ]})
        locations.append({**loc, "days": days})

    return {
        "generated": premium["generated"],
        "model_version": premium["model_version"],
        "locations_count": len(locations),
        "species_indexed": premium["species_indexed"],
        "species_meta": premium["species_meta"],
        "terrains": premium["terrains"],
        "ecologies": premium["ecologies"],
        "protected_areas": premium["protected_areas"],
        "explanations": pool,
        "locations": locations,
    }


def premium_today(premium):
    """Današnji dan brez razlag in komponent — vhod za /premium/notify.

    Alarmi ocenjujejo samo dan 0 (»danes so pogoji za tvojo vrsto ugodni«),
    zato Workerju ni treba razčleniti cele napovedi; ta izvleček je ~0,5 MB
    namesto ~12 MiB, kar je pod pomnilniško mejo Workerja tudi ob nadaljnji
    rasti baze vrst.
    """
    return {
        "generated": premium["generated"],
        "model_version": premium["model_version"],
        "species_meta": {sid: {"name_sl": m["name_sl"]}
                         for sid, m in premium["species_meta"].items()},
        "locations": [{
            "name": loc["name"],
            "elev_m": loc["elev_m"],
            "days": [{
                "date": d0["date"],
                "overall": d0["overall"],
                "level": d0["level"],
                "species": [{"id": s["id"], "index": s["index"]} for s in d0["species"]],
            } for d0 in loc["days"][:1]],
        } for loc in premium["locations"]],
    }


# ── homepage picker (free) ──────────────────────────────────────────────────
# Compact species/day/area picker on the /gobarska-napoved/ hero — a taste of
# the paid 7-day × 97-location × 300-species forecast, not a substitute for
# it. Deliberately capped to 5 well-known edible species and a curated,
# stable list of named locations (not "top N by today's score", which would
# reorder daily and make the picker feel inconsistent) spanning the doline's
# three terrains and its elevation range. If a name below ever stops
# matching species_rules.yaml (renamed/removed location), it is silently
# skipped — same "tiho odpade" principle as VALLEY_DUEL and other optional
# widgets elsewhere in this codebase.
PICKER_SPECIES_IDS = [
    "boletus_edulis",         # Jesenski goban (Jurček)
    "cantharellus_cibarius",  # Navadna lisička
    "macrolepiota_procera",   # Orjaški dežnik (Marela)
    "russula_cyanoxantha",    # Modrikasta (modrozelena) golobica
    "leccinum_versipelle",    # Brezov turek
]
PICKER_LOCATION_NAMES = [
    "Rečica ob Savinji",                  # home, vlažna dolina, 400 m
    "Nazarje – sotočje Drete in Savinje",  # vlažna, 340 m
    "Luče (nad dolino)",                  # vlažna, 600 m
    "Solčava – ob Savinji",               # vlažna, 640 m
    "Radegunda spodaj",                   # kisla, 495 m
    "Gozdovi nad Ljubnim",                # kisla, 700 m
    "Smrekovško pogorje",                 # kisla, 1300 m
    "Dobrovlje – Čreta",                  # bazična, 900 m
    "Mozirska koča – gozd precej nižje",  # bazična, 1100 m
    "Golte",                              # bazična, 1300 m
    "Menina planina",                     # bazična, 1453 m
    "Dleskovška planota",                 # bazična, 1500 m
]


def picker_wire(premium, species_ids=None, location_names=None):
    """Free JSON za interaktivni izbirnik na glavni strani: PICKER_SPECIES_IDS
    × PICKER_LOCATION_NAMES × 7 dni, izluščeno iz iste `premium` izračunane
    napovedi, ki jo build_body() že ima v pomnilniku — brez dodatnega klica
    na Open-Meteo. Zapis je matrika (ne seznam vnosov), da ostane majhen:
    5 × 12 × 7 = 420 celih števil."""
    species_ids = [s for s in (species_ids or PICKER_SPECIES_IDS) if s in premium["species_meta"]]
    by_name = {loc["name"]: loc for loc in premium["locations"]}
    locations = [by_name[n] for n in (location_names or PICKER_LOCATION_NAMES) if n in by_name]
    days = [d["date"] for d in locations[0]["days"]] if locations else []
    index = {}
    for sid in species_ids:
        per_loc = {}
        for loc in locations:
            row = []
            for day in loc["days"]:
                sp = next((s for s in day["species"] if s["id"] == sid), None)
                row.append(sp["index"] if sp else 0)
            per_loc[loc["name"]] = row
        index[sid] = per_loc
    return {
        "generated": premium["generated"],
        "model_version": premium["model_version"],
        "days": days,
        "species": [{"id": sid, "name_sl": premium["species_meta"][sid]["name_sl"],
                      "name_lat": premium["species_meta"][sid]["name_lat"]} for sid in species_ids],
        # lat/lon: središče območja (že javno na zemljevidu), za »najbližje območje« v brskalniku
        "locations": [{"name": loc["name"], "terrain": loc.get("terrain"), "elev_m": loc["elev_m"],
                        "home": bool(loc.get("home")), "lat": round(loc["lat"], 3), "lon": round(loc["lon"], 3)}
                       for loc in locations],
        "index": index,
    }


def free_payload(premium):
    """Public teaser: today's overall index at the home location only."""
    meta = premium["species_meta"]
    home = next((l for l in premium["locations"] if l["home"]), premium["locations"][0])
    today = home["days"][0]
    best = today["species"][0] if today["species"] else {"index": 0, "id": None}
    return {
        "generated": premium["generated"],
        "model_version": premium["model_version"],
        "date": today["date"],
        "location": home["name"],
        "index": today["overall"],
        "level": today["level"],
        "top_species_sl": meta[best["id"]]["name_sl"] if best["index"] > 0 else None,
        "species_count": len(today["species"]),
        "locations_count": len(premium["locations"]),
        "forecast_days": FORECAST_DAYS,
    }


# ── CLI ──────────────────────────────────────────────────────────────────────

def print_summary(premium, top=8):
    meta = premium["species_meta"]
    nm = lambda sid: meta[sid]["name_sl"]
    home = next((l for l in premium["locations"] if l["home"]), premium["locations"][0])
    print(f"\n=== {home['name']} ({home.get('terrain')}) — danes, top {top} vrst (od {premium['species_indexed']}) ===")
    for s in home["days"][0]["species"][:top]:
        m = meta[s["id"]]
        dbl = m.get("doubles")
        dbl = f"  ⚠ {dbl[:60]}" if dbl else ""
        eco = f"[{(m.get('ecology') or '?')[:4]} {'–'.join(str(v) for v in m['lag_days'])}d]"
        print(f"  {s['index']:3d} %  {nm(s['id']):<28} {eco:<12} {s['explanation']}{dbl}")
    print(f"\n=== {home['name']} — 7-dnevni skupni indeks ===")
    for day in home["days"]:
        best = nm(day["species"][0]["id"]) if day["species"] else "-"
        print(f"  {day['date']}  {day['overall']:3d} % ({day['level']:<7}) nosilka: {best}")
    print("\n=== Danes po lokacijah (geo-afiniteta) ===")
    for loc in premium["locations"]:
        d0 = loc["days"][0]
        best = nm(d0["species"][0]["id"]) if d0["species"] else "-"
        print(f"  {d0['overall']:3d} % ({d0['level']:<7}) {loc['name']:<22} {loc.get('terrain') or '-':<8} ({loc['elev_m']} m) — {best}")
    if premium.get("protected_areas"):
        print(f"\n  Zaščitena območja (preveri omejitve nabiranja): {', '.join(premium['protected_areas'])}")


def main():
    ap = argparse.ArgumentParser(description="Species-level gobarski indeks model")
    ap.add_argument("--out-free", default=FREE_JSON_DEFAULT,
                    help="path for the public free-tier JSON")
    ap.add_argument("--out-picker", default=PICKER_JSON_DEFAULT,
                    help="path for the public homepage species/day/area picker JSON")
    ap.add_argument("--out-premium", default=None,
                    help="path for the premium JSON (omit to skip writing)")
    ap.add_argument("--out-premium-today", default=None,
                    help="path for the day-0 digest used by /premium/notify")
    ap.add_argument("--no-write", action="store_true", help="print summary only")
    ap.add_argument("--use-observations", action="store_true",
                    help="skrajšaj zamik vrstam, ki so po javnih opažanjih že aktivne (privzeto izklopljeno)")
    args = ap.parse_args()

    rules = load_rules()
    spots, protected = load_locations(rules)
    past_days = past_days_needed(rules)
    print(f"Pridobivam Open-Meteo napoved za {len(spots)} lokacij "
          f"(+ {len(protected)} zaščitenih), {past_days} preteklih dni …")
    try:
        locs = fetch_forecast(spots, past_days)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        print(f"✗ Open-Meteo: {e}", file=sys.stderr)
        sys.exit(1)
    if len(locs) != len(spots):
        print(f"✗ Pričakoval {len(spots)} lokacij, dobil {len(locs)}", file=sys.stderr)
        sys.exit(1)

    station_precip = load_station_precip()
    print(f"IREICA1 padavine: {len(station_precip)} dni iz history.json")

    active = None
    if args.use_observations or os.environ.get("GOBE_USE_OBSERVATIONS") == "1":
        obs = fetch_observations()
        if obs is not None:
            active = active_species_areas(obs, rules, dt.date.today())
            print(f"Opažanja: {len(obs)}, aktivnih parov vrsta/območje: {len(active)}")
    premium = compute_forecast(rules, spots, locs, station_precip, protected, active)
    free = free_payload(premium)
    print_summary(premium)

    if not args.no_write:
        os.makedirs(os.path.dirname(args.out_free), exist_ok=True)
        with open(args.out_free, "w", encoding="utf-8") as f:
            json.dump(free, f, ensure_ascii=False, indent=1)
        print(f"\n→ free JSON: {args.out_free}")
        if args.out_picker:
            with open(args.out_picker, "w", encoding="utf-8") as f:
                json.dump(picker_wire(premium), f, ensure_ascii=False, indent=1)
            print(f"→ picker JSON: {args.out_picker}")
        if args.out_premium:
            # Kompakten zapis (brez indent) — glej premium_wire(): payload gre
            # v KV in vsak odvečen presledek se pomnoži s 73k vnosi.
            with open(args.out_premium, "w", encoding="utf-8") as f:
                json.dump(premium_wire(premium), f, ensure_ascii=False,
                          separators=(",", ":"))
            print(f"→ premium JSON: {args.out_premium} "
                  f"({os.path.getsize(args.out_premium) / 1048576:.1f} MiB)")
        if args.out_premium_today:
            with open(args.out_premium_today, "w", encoding="utf-8") as f:
                json.dump(premium_today(premium), f, ensure_ascii=False,
                          separators=(",", ":"))
            print(f"→ premium digest: {args.out_premium_today} "
                  f"({os.path.getsize(args.out_premium_today) / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
