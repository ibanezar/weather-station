#!/usr/bin/env python3
"""
tools/verify_forecasts.py — daily forecast verification pipeline

Nobody in Slovenia systematically tracks whether ARSO's or Open-Meteo's
day-ahead forecast for a specific valley actually verifies. This station
has the ground truth (history.json) to do it.

Two-step, once per day (after update-history.yml has written yesterday's
actual measurement):

  1. RESOLVE — any pending prediction whose target_date now has an actual
     measurement in history.json gets its error computed (|predicted -
     actual| for tmax/tmin, and precip for Open-Meteo) and is appended to
     forecast_verification.json (permanent, append-only scoreboard log).
  1b. REFRESH — re-score already-resolved days against the current archive.
     Predictions are never touched; only the measurement they are compared
     against follows history.json, which keeps correcting partial days after
     the fact. Without this the scoreboard freezes whatever the archive
     happened to say the morning after, and publishes errors nobody made.
  2. PREDICT — fetch tomorrow's ARSO forecast (via the Cloudflare Worker,
     which proxies vreme.arso.gov.si — ARSO blocks cloud IPs) and Open-Meteo
     forecast, and log both as a new pending prediction to be resolved
     tomorrow. Our own local MOS model (tools/predict_recica_mos.py, read from
     napoved-modela.json) is logged as a third contestant and scored by exactly
     the same rule — the whole point is that it can lose in public. ECMWF AIFS
     (the AI model Windy shows as its 15-day ECMWF extension) is the fourth,
     fetched from the same Open-Meteo endpoint with models=ecmwf_aifs025_single.
     Google DeepMind WeatherNext 2 is the fifth — the ensemble mean of Google's
     AI model, which Open-Meteo serves from its ensemble endpoint
     (models=google_weathernext2_ensemble_mean), no key or approval needed.
  3. WN3 — Google DeepMind WeatherNext 3 is the sixth. It is not on
     Open-Meteo; tools/log_wn3.py reads Google's statistics collection and
     logs D+1 (run 00 UTC of the day before) to data/wn3-forward-log.csv with
     a delay. fill_wn3() copies those rows onto already-resolved days on every
     run, so the order of the two workflows does not matter.

Za ARSO in Open-Meteo semafor nima zgodovine za nazaj: ARSO ne objavlja arhiva
preteklih napovedi, Open-Meteo pa smo tu začeli beležiti sproti. AIFS je izjema
— Open-Meteo hrani arhiv preteklih napovedi (*_previous_dayN), zato ga je
tools/backfill_aifs_verification.py napolnil za nazaj do prvega dne semaforja.
Isto velja za WeatherNext 2, a njegov arhiv pri Open-Meteo sega le do
5. 9. 2026 (WN2_ARCHIVE_START v istem skriptu).
Ti zapisi imajo src "archive"; sproti zabeleženi imajo "live".

State:
  tools/.forecast_pending.json    — predictions awaiting resolution
  forecast_verification.json      — resolved verification records (public)

Usage:
  python3 tools/verify_forecasts.py
"""
import datetime, json, os, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = seo.ROOT
LAT, LON = seo.LAT, seo.LON
WORKER = "https://weatherireica1.filip-eremita.workers.dev"
UA = {"User-Agent": "Mozilla/5.0 (compatible; Meteorec-ForecastVerify/1.0; +https://meteorec.si)"}

PENDING_PATH = os.path.join(ROOT, "tools", ".forecast_pending.json")
VERIFICATION_PATH = os.path.join(ROOT, "forecast_verification.json")
MODEL_FORECAST_PATH = os.path.join(ROOT, "napoved-modela.json")

WET_DAY_MM = 0.2  # isti prag kot pri učenju modela (train_recica_mos.py)

# ECMWF AIFS — AI model, ki ga ECMWF operativno poganja od 25. 2. 2025 in ga
# Windy prikazuje kot 15-dnevni podaljšek modela ECMWF. Prek Open-Meteo je
# dostopen brez ključa. Ločljivost 0,25° (~28 km), 6-urni koraki: doline ne
# razreši, zato je tu predvsem merilo, koliko sinoptična veščina zaleže brez
# lokalne ločljivosti.
AIFS_MODEL = "ecmwf_aifs025_single"

# Google DeepMind WeatherNext 2 — AI ansambel s 64 člani. Open-Meteo ga streže
# na ensemble endpointu (ne na /v1/forecast) in sam izračuna povprečje članov.
# Ločljivost 0,25°, 6-urni koraki: dnevni Tmax/Tmin je zato vzet iz štirih
# vrednosti na dan in vrh popoldneva ter jutranji minimum praviloma zgreši —
# na strani je to povedano. WeatherNext 3 (5 km, učen na postajah) prek
# Open-Meteo ni na voljo; ta vir je WN2.
WN2_MODEL = "google_weathernext2_ensemble_mean"
ENSEMBLE_API = "https://ensemble-api.open-meteo.com/v1/ensemble"

# Google DeepMind WeatherNext 3 — ni na Open-Meteo. tools/log_wn3.py ga z zamikom zapiše v
# data/wn3-forward-log.csv (ansamblsko povprečje urnih vrednosti, celica 0,05° na dnu doline).
# Na semafor gre samo D+1 iz teka 00 UTC dan prej in samo teki od izida (3. 9. 2026; prej so
# naknadno izračunani, lahko učno obdobje). Meja je ista kot RELEASE_DATE v log_wn3.py (test).
WN3_MODEL = "wn3_station_head"
WN3_LOG_PATH = os.path.join(ROOT, "data", "wn3-forward-log.csv")
WN3_RELEASE = "2026-09-03"


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def fetch_arso_tomorrow(target_date):
    """ARSO day-ahead tmax/tmin, plus the place the forecast is actually for.

    ARSO has no forecast point for Rečica ob Savinji, so the Worker falls back
    to the nearest place on its list (Ljubno ob Savinji, ~9 km up the same
    valley). We record which one answered so the public page can say so
    instead of implying the forecast was issued for Rečica itself.
    """
    req = urllib.request.Request(f"{WORKER}/arso-forecast", headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    loc = (data.get("location") or {}).get("title")
    for day in data.get("days", []):
        if day.get("valid_date") == target_date:
            return {"tmax": day.get("tmax"), "tmin": day.get("tmin"), "loc": loc}
    return None


def fetch_open_meteo_tomorrow(target_date, model=None, endpoint=None):
    """Open-Meteo napoved za `target_date`. Brez `model` je to privzeti seamless
    (pri nas ICON-D2 ~2 km); z `model` je to en sam imenovan model — tako gre po
    isti poti tudi AIFS in se meri po povsem istem pravilu. `endpoint` je za
    modele, ki jih Open-Meteo streže drugje (WeatherNext 2: ENSEMBLE_API)."""
    q = {
        "latitude": LAT, "longitude": LON,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Europe/Ljubljana",
        "forecast_days": 3,
    }
    if model:
        q["models"] = model
    params = urllib.parse.urlencode(q)
    base = endpoint or "https://api.open-meteo.com/v1/forecast"
    req = urllib.request.Request(f"{base}?{params}", headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    d = data.get("daily", {})
    times = d.get("time", [])
    if target_date not in times:
        return None
    i = times.index(target_date)
    tmax = (d.get("temperature_2m_max") or [None] * len(times))[i]
    tmin = (d.get("temperature_2m_min") or [None] * len(times))[i]
    precip = (d.get("precipitation_sum") or [None] * len(times))[i]
    return {"tmax": tmax, "tmin": tmin, "precip": precip}


def err(pred, actual):
    if pred is None or actual is None:
        return None
    return round(abs(pred - actual), 1)


def fetch_model_tomorrow(target_date):
    """Napoved lastnega modela za `target_date` iz napoved-modela.json.

    Datoteko zapiše tools/predict_recica_mos.py v istem zagonu workflowa, malo
    pred tem skriptom. Če je ni (model še ni naučen, Open-Meteo je odpovedal),
    se preprosto ne zabeleži nič — semafor teče naprej z ostalima dvema viroma.
    """
    data = load_json(MODEL_FORECAST_PATH, None)
    if not data:
        return None

    # Datoteka mora biti od danes. Če je predvčerajšnja, je jutrišnji datum v njej
    # še vedno — a kot napoved za dva dni vnaprej. Zabeležili bi jo kot enodnevno
    # in model bi na semaforju tekmoval pod napačnim pogojem.
    stamp = (data.get("generated_at") or "")[:10]
    if stamp != datetime.date.today().isoformat():
        print(f"  ⚠ napoved-modela.json je z dne {stamp or '?'}, ne od danes — preskočeno.",
              file=sys.stderr)
        return None

    for day in data.get("days", []):
        if day.get("date") == target_date and day.get("lead") == 1:
            return {"tmax": day.get("tmax"), "tmin": day.get("tmin"),
                    "pop": day.get("pop"), "lead": day.get("lead"),
                    "model_version": data.get("model_version")}
    return None


def _model_entry(src, actual_tmax, actual_tmin, actual_precip, default_model):
    """Zapis za AI model (AIFS, WeatherNext 2 prek Open-Meteo; WeatherNext 3 iz dnevnika) — po istem kalupu."""
    out = {
        "tmax": src.get("tmax"), "tmin": src.get("tmin"), "precip": src.get("precip"),
        "model": src.get("model") or default_model,
        # "live" = zabeleženo dan prej kot vsi ostali viri; "archive" =
        # napolnjeno za nazaj iz arhiva napovedi. Razlika je majhna, a jo
        # zapišemo, da je na strani lahko povedana.
        "src": src.get("src") or "live",
        "err_tmax": err(src.get("tmax"), actual_tmax),
        "err_tmin": err(src.get("tmin"), actual_tmin),
        "err_precip": err(src.get("precip"), actual_precip),
    }
    if src.get("init"):
        out["init"] = src["init"]
    return out


def build_record(target, made_at, actual, arso, om, meteorec=None, aifs=None, wn2=None, wn3=None):
    """Assemble one verification record from a prediction + the measurement."""
    actual_tmax = actual.get("tempHigh")
    actual_tmin = actual.get("tempLow")
    actual_precip = actual.get("precipTotal")

    record = {
        "date": target,
        "made_at": made_at,
        "actual": {"tmax": actual_tmax, "tmin": actual_tmin, "precip": actual_precip},
    }
    if arso:
        record["arso"] = {
            "tmax": arso.get("tmax"), "tmin": arso.get("tmin"),
            "loc": arso.get("loc"),
            "err_tmax": err(arso.get("tmax"), actual_tmax),
            "err_tmin": err(arso.get("tmin"), actual_tmin),
        }
    if om:
        record["open_meteo"] = {
            "tmax": om.get("tmax"), "tmin": om.get("tmin"), "precip": om.get("precip"),
            "err_tmax": err(om.get("tmax"), actual_tmax),
            "err_tmin": err(om.get("tmin"), actual_tmin),
            "err_precip": err(om.get("precip"), actual_precip),
        }
    if aifs:
        record["aifs"] = _model_entry(aifs, actual_tmax, actual_tmin, actual_precip, AIFS_MODEL)
    if wn2:
        record["wn2"] = _model_entry(wn2, actual_tmax, actual_tmin, actual_precip, WN2_MODEL)
    if wn3:
        record["wn3"] = _model_entry(wn3, actual_tmax, actual_tmin, actual_precip, WN3_MODEL)
    if meteorec:
        wet = None if actual_precip is None else (1.0 if actual_precip >= WET_DAY_MM else 0.0)
        pop = meteorec.get("pop")
        record["meteorec"] = {
            "tmax": meteorec.get("tmax"), "tmin": meteorec.get("tmin"),
            "pop": pop, "lead": meteorec.get("lead"),
            "model_version": meteorec.get("model_version"),
            "err_tmax": err(meteorec.get("tmax"), actual_tmax),
            "err_tmin": err(meteorec.get("tmin"), actual_tmin),
            "wet": wet,
            # Brierjeva ocena za verjetnostno napoved padavin: (p − dejansko)².
            # Manjše je bolje; klimatologija doline je ~0,25.
            "brier": None if (pop is None or wet is None) else round((pop - wet) ** 2, 3),
        }
    return record


def refresh_actuals(verification, hist):
    """Re-sync resolved records against the station archive.

    A record is resolved the morning after its target date, but history.json
    keeps filling in: a day whose measurement was still partial when we read
    it gets corrected later by update_history.py. The prediction is frozen —
    that is the whole point of the scoreboard — but the measurement it is
    scored against must track the archive, or we publish an error that was
    never made. Missing archive days are left untouched.
    """
    changed = []
    for date, record in verification.items():
        actual = hist.get(date)
        if actual is None:
            continue
        fresh = build_record(
            date, record.get("made_at"), actual,
            record.get("arso"), record.get("open_meteo"), record.get("meteorec"),
            record.get("aifs"), record.get("wn2"), record.get("wn3"),
        )
        if fresh != record:
            old = (record.get("actual") or {}).get("tmax")
            new = (fresh.get("actual") or {}).get("tmax")
            verification[date] = fresh
            changed.append((date, old, new))
    return changed


def resolve_pending(pending, hist, verification):
    still_pending = []
    resolved = 0
    for entry in pending:
        target = entry["target_date"]
        actual = hist.get(target)
        if actual is None:
            # Not measured yet (or station gap) — keep waiting, but drop if
            # it's more than 5 days stale to avoid an ever-growing queue.
            made = entry.get("made_at", target)
            try:
                age = (datetime.date.today() - datetime.date.fromisoformat(made)).days
            except ValueError:
                age = 0
            if age <= 5:
                still_pending.append(entry)
            continue

        verification[target] = build_record(
            target, entry.get("made_at"), actual,
            entry.get("arso"), entry.get("open_meteo"), entry.get("meteorec"),
            entry.get("aifs"), entry.get("wn2"), entry.get("wn3"),
        )
        resolved += 1
    return still_pending, resolved


def load_wn3_d1(path=WN3_LOG_PATH, release=WN3_RELEASE):
    """{datum: zapis} napovedi WN3 za jutri iz dnevnika log_wn3.py: lead_days == 1, tek 00 UTC, izdan od izida naprej.
    Ob več tekih za isti dan (ne bi smelo biti) zmaga najnovejši init_time."""
    import csv
    out = {}
    if not os.path.exists(path):
        return out

    def num(v):
        try:
            return round(float(v), 1)
        except (TypeError, ValueError):
            return None
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("model") != WN3_MODEL or r.get("lead_days") != "1":
                continue
            init = r.get("init_time") or ""
            if not init.endswith("T00") or r.get("issued_at", "") < release:
                continue
            tmax, tmin = num(r.get("tmax_c")), num(r.get("tmin_c"))
            if tmax is None or tmin is None:
                continue
            day = r["valid_at"]
            if day in out and out[day]["init"] >= init:
                continue
            out[day] = {"tmax": tmax, "tmin": tmin, "precip": num(r.get("precip_mm")),
                        "model": WN3_MODEL, "src": "log", "init": init}
    return out


def fill_wn3(verification, hist, wn3_rows):
    """Doda WN3 razrešenim dnevom, ki ga še nimajo. Napoved je zamrznjena: obstoječega zapisa ne prepiše
    (dnevnik se lahko za nazaj dopolni, semafor pa ostane, kot je bil). Vrne število dopolnjenih dni."""
    filled = 0
    for day, record in verification.items():
        if record.get("wn3") or day not in wn3_rows:
            continue
        actual = hist.get(day)
        if actual is None:
            continue
        verification[day] = build_record(
            day, record.get("made_at"), actual,
            record.get("arso"), record.get("open_meteo"), record.get("meteorec"),
            record.get("aifs"), record.get("wn2"), wn3_rows[day],
        )
        filled += 1
    return filled


def main():
    today = datetime.date.today()
    tomorrow = (today + datetime.timedelta(days=1)).isoformat()

    hist = seo.load_history()
    pending = load_json(PENDING_PATH, [])
    verification = load_json(VERIFICATION_PATH, {})

    still_pending, resolved = resolve_pending(pending, hist, verification)
    print(f"[{today}] Razrešenih napovedi: {resolved}, v čakalni vrsti: {len(still_pending)}")

    changed = refresh_actuals(verification, hist)
    if changed:
        print(f"  Uskladitev z arhivom: popravljenih dni {len(changed)}")
        for date, old, new in changed:
            print(f"    {date}: dejanski maks. {old} → {new} °C")

    n_wn3 = fill_wn3(verification, hist, load_wn3_d1())
    print(f"  WeatherNext 3 (iz dnevnika, D+1): dopolnjenih dni {n_wn3}")

    if any(e["target_date"] == tomorrow for e in still_pending):
        print(f"  Napoved za {tomorrow} je že zabeležena, preskačem.")
    else:
        arso = om = aifs = wn2 = None
        try:
            arso = fetch_arso_tomorrow(tomorrow)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  ⚠ ARSO napoved nedosegljiva: {e}", file=sys.stderr)
        try:
            om = fetch_open_meteo_tomorrow(tomorrow)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  ⚠ Open-Meteo napoved nedosegljiva: {e}", file=sys.stderr)
        try:
            aifs = fetch_open_meteo_tomorrow(tomorrow, model=AIFS_MODEL)
            if aifs:
                aifs["model"] = AIFS_MODEL
                aifs["src"] = "live"
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  ⚠ AIFS napoved nedosegljiva: {e}", file=sys.stderr)
        try:
            wn2 = fetch_open_meteo_tomorrow(tomorrow, model=WN2_MODEL, endpoint=ENSEMBLE_API)
            if wn2:
                wn2["model"] = WN2_MODEL
                wn2["src"] = "live"
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  ⚠ WeatherNext 2 napoved nedosegljiva: {e}", file=sys.stderr)
        meteorec = fetch_model_tomorrow(tomorrow)
        if meteorec is None:
            print("  ⚠ Napovedi lastnega modela ni — napoved-modela.json manjka ali je stara.",
                  file=sys.stderr)

        if arso or om or meteorec or aifs or wn2:
            still_pending.append({
                "target_date": tomorrow,
                "made_at": today.isoformat(),
                "arso": arso,
                "open_meteo": om,
                "meteorec": meteorec,
                "aifs": aifs,
                "wn2": wn2,
            })
            print(f"  Zabeležena napoved za {tomorrow}: ARSO={'da' if arso else 'ne'}, "
                  f"Open-Meteo={'da' if om else 'ne'}, AIFS={'da' if aifs else 'ne'}, "
                  f"WN2={'da' if wn2 else 'ne'}, "
                  f"naš model={'da' if meteorec else 'ne'}")
        else:
            print("  ✗ Nobenega vira napovedi ni bilo mogoče pridobiti.", file=sys.stderr)

    save_json(PENDING_PATH, still_pending)
    save_json(VERIFICATION_PATH, verification)
    print(f"  → forecast_verification.json: {len(verification)} razrešenih dni")


if __name__ == "__main__":
    main()
