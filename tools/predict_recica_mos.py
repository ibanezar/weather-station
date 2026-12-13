#!/usr/bin/env python3
"""
tools/predict_recica_mos.py — dnevna napoved MTR, lastnega modela za Rečico.

Vzame koeficiente iz model/recica-mos.json (nauči jih tools/train_recica_mos.py),
pobere živo napoved Open-Meteo in jo prevede v napoved za dno doline: Tmax, Tmin
in verjetnost padavin za D+1 do D+3.

Količine padavin namenoma ne popravljamo — poskus je pokazal ~5 % izboljšave, kar
je v okviru šuma. Količina, ki jo zapišemo, je surova vrednost Open-Meteo in je
tako tudi označena.

Značilke gradi ista funkcija kot učenje (`train_recica_mos.daily_features`).
Dva ločena prepisa bi se prej ali slej razšla in model bi tiho dobival druge
vhode, kot jih pozna — zato uvoz in ne kopija.

Ob vsakem dnevu je še »drugo mnenje«: razpon Googlovega AI ansambla WeatherNext 2
(64 članov, P10/P50/P90, prek Open-Meteo). Na napoved MTR ne vpliva in ni
značilka — samo prikaz ob njej. Ansambel teče na mreži 0,25° brez popravka za
dolino, zato je kartica tako tudi označi. Ob nedosegljivem viru ključa ni.

Izhod: napoved-modela.json v korenu (javna, bere jo kartica v app.js in
tools/verify_forecasts.py, ki napoved vpiše na semafor točnosti).

Uporaba:
  python3 tools/predict_recica_mos.py
  python3 tools/predict_recica_mos.py --no-write
  python3 tools/predict_recica_mos.py --live

`--live` (mtr-live.yml, večkrat na dan) piše SAMO napoved-modela-live.json. Zamrznjena
dnevna napoved (napoved-modela.json) ostane nedotaknjena: to je tista, ki jo
verify_forecasts.py vpiše na semafor, in če bi jo čez dan prepisovali, bi MTR ocenjevali
po napovedi, nastali bližje dogodku, ARSO in Open-Meteo pa po jutranji. Živa datoteka
nosi `today` iz zamrznjene (junaška ploščica ostane »včerajšnja napoved za danes«).

Vsaka živa osvežitev se poleg tega doda v data/mtr-live-log.csv (`append_live_log`). Samo za
preverjanje, na strani se ne prikazuje in na semafor ne gre: model je naučen na jutranjem zajemu
D+1, točnosti poznejših osvežitev pa prej ni bilo mogoče meriti. Dnevnik to omogoči
(tools/ai/eval_live_refresh.py).
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_recica_mos as mos  # noqa: E402

ROOT = mos.ROOT
OUT_PATH = os.path.join(ROOT, "napoved-modela.json")
LIVE_PATH = os.path.join(ROOT, "napoved-modela-live.json")
LIVE_LOG_PATH = os.path.join(ROOT, "data", "mtr-live-log.csv")
LIVE_LOG_FIELDS = ["issued_at", "valid_at", "lead_days", "hours_before", "tmax", "tmin", "pop",
                   "p_frost", "mm", "om_tmax", "om_tmin"]
LJ = ZoneInfo("Europe/Ljubljana")
UA = mos.UA


WN2_ENSEMBLE = "google_weathernext2_ensemble"
ENSEMBLE_API = "https://ensemble-api.open-meteo.com/v1/ensemble"


def _quantile(vals, q):
    """Linearna interpolacija med urejenimi vrednostmi (kot numpy privzeto)."""
    v = sorted(vals)
    pos = (len(v) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def fetch_wn2_spread():
    """{datum: {"tmax": {p10,p50,p90}, "tmin": {…}, "n"}} iz 64 članov
    WeatherNext 2. Člane bere iz dnevnih ključev temperature_2m_max(_memberNN);
    dan z manj kot polovico članov se izpusti. Vsaka napaka vrne {} — drugo
    mnenje ni pogoj za napoved MTR."""
    q = urllib.parse.urlencode({
        "latitude": mos.LAT, "longitude": mos.LON, "timezone": mos.TZ,
        "forecast_days": 4, "daily": "temperature_2m_max,temperature_2m_min",
        "models": WN2_ENSEMBLE,
    })
    try:
        req = urllib.request.Request(f"{ENSEMBLE_API}?{q}", headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            daily = json.load(r).get("daily") or {}
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
            json.JSONDecodeError, OSError) as e:
        print(f"  ⚠ WeatherNext 2 ansambel ni dosegljiv ({e}) — brez drugega mnenja", file=sys.stderr)
        return {}

    out = {}
    for i, day in enumerate(daily.get("time") or []):
        entry = {}
        n = 0
        for var, key in (("temperature_2m_max", "tmax"), ("temperature_2m_min", "tmin")):
            vals = [daily[k][i] for k in daily
                    if (k == var or k.startswith(var + "_member"))
                    and i < len(daily[k]) and daily[k][i] is not None]
            if len(vals) < 32:
                break
            n = len(vals)
            entry[key] = {p: round(_quantile(vals, q_), 1)
                          for p, q_ in (("p10", .1), ("p50", .5), ("p90", .9))}
        else:
            entry["n"] = n
            out[day] = entry
    return out


def fetch_live_forecast(model_id=None, variables=None, forecast_days=4):
    """Živa napoved Open-Meteo, urno, za danes + 3 dni naprej. Brez `model_id`
    je to privzeti seamless; z njim en sam imenovan model (AIFS), kadar se je
    model učil z drugim vhodom. `variables` (privzeto HOURLY_VARS) doda dodatne
    spremenljivke (veter: WIND_EXTRA_VARS) samo za klic, ki jih rabi."""
    variables = variables or mos.HOURLY_VARS
    params = {
        "latitude": mos.LAT, "longitude": mos.LON,
        "hourly": ",".join(variables),
        "timezone": mos.TZ,
        "forecast_days": forecast_days,
    }
    if model_id:
        params["models"] = model_id
    q = urllib.parse.urlencode(params)
    req = urllib.request.Request("https://api.open-meteo.com/v1/forecast?" + q, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)

    rows = {}
    h = data.get("hourly") or {}
    times = h.get("time") or []
    for i, ts in enumerate(times):
        day, hour = ts[:10], int(ts[11:13])
        rec = rows.setdefault(day, {v: [] for v in variables})
        for v in variables:
            series = h.get(v) or []
            val = series[i] if i < len(series) else None
            if val is not None:
                rec[v].append((hour, val))
    return rows


# Frost-night probability: P(Tmin <= 0 C) = Phi(-tmin / (K * sd)). The card's sd is the
# in-sample residual sd, ~5-15 % below the out-of-sample one, hence K. Walk-forward check
# (tools/ai/eval_frost.py, 366 days, 99 frost nights): Brier 0.066-0.077 vs 0.197 climatology.
FROST_SD_K = 1.15
# The band on the card is pred +- 1.2816 * sd, labelled P10-P90. With the in-sample sd it
# covered 76-81 % of unseen days (366-day walk-forward, tools/ai/eval_mtr_calibration.py);
# x1.05 gives 78-84 %, closest to the nominal 80 %. Applied here, not in training, so the
# model file keeps the raw residual sd. p_frost uses the raw sd with its own factor above.
SD_OOS_K = 1.05
# Night regime (backtest: MTR minus Open-Meteo Tmin was -1.5 C on clear calm nights,
# -0.5 C on overcast ones; observed minus Open-Meteo agreed: -1.5 / -0.8). Defined in
# train_recica_mos.py (the same classes give the per-regime residual sd).
CLEAR_CLOUD_N, CALM_WIND_N, OVERCAST_CLOUD_N = mos.CLEAR_CLOUD_N, mos.CALM_WIND_N, mos.OVERCAST_CLOUD_N
night_regime = mos.night_regime


def frost_probability(tmin, sd, k=FROST_SD_K):
    """Probability that the night minimum is <= 0 C, from the normal approximation."""
    if tmin is None or not sd or sd <= 0:
        return None
    return 0.5 * (1 + math.erf((0.0 - tmin) / (k * sd) / math.sqrt(2)))


def fetch_live_multi(models, forecast_days=4):
    """{day: {"tmax": {model: v}, "tmin": {model: v}}} iz žive napovedi drugih modelov.
    Dnevni ekstrem iz urnih vrednosti po lokalnem času (kot arhiv napovedi); model, ki
    ga ni mogoče prebrati, preprosto manjka (multi_vector ga obravnava kot nevtralnega)."""
    out = {}
    for m in models:
        try:
            rows = fetch_live_forecast(m, forecast_days=forecast_days)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
                json.JSONDecodeError, OSError) as e:
            print(f"  ⚠ model {m} ni dosegljiv ({e}) — izpuščen", file=sys.stderr)
            continue
        for day, series in rows.items():
            temp = [v for _, v in (series.get("temperature_2m") or [])]
            if len(temp) < 20:
                continue
            e = out.setdefault(day, {"tmax": {}, "tmin": {}, "prec": {}})
            e["tmax"][m] = max(temp)
            e["tmin"][m] = min(temp)
            prec = [v for _, v in (series.get("precipitation") or []) if v is not None]
            if len(prec) >= 20:
                e["prec"][m] = sum(prec)
    return out


def load_model():
    with open(mos.MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


def predict_day(model, lead, feats):
    """Napoved enega dne. Vrne None, kadar model tega vodilnega časa nima —
    train_recica_mos.py vodilni čas izpusti, če ni prestal preverjanja."""
    entry = (model.get("leads") or {}).get(str(lead))
    if not entry:
        return None

    with_aifs = bool(model.get("uses_aifs"))
    # Slovar po cilju, ne en sam bool — model se lahko za tmax/tmin uči z
    # različnimi zastavicami (glej --use-bias-tmax/--use-bias-tmin v
    # train_recica_mos.py).
    uses_bias = model.get("uses_bias_features") or {}
    uses_cond = model.get("uses_cond_features") or {}
    out = {}
    raw_sds = {}
    for target in ("tmax", "tmin"):
        coefs = entry["coefficients"].get(target)
        if not coefs:
            return None
        tvec = mos.temp_vector(feats, target, with_aifs,
                               bool(uses_bias.get(target)), bool(uses_cond.get(target)),
                               bool((model.get("uses_multi_features") or {}).get(target)))
        out[target] = round(mos.predict_linear(coefs, tvec), 1)
        raw_sd = entry["residual_sd"].get(target)
        # sd po režimu noči (samo tmax, glej train_recica_mos.residual_sd_by_regime); brez razreda velja globalna.
        regime_sd = ((entry.get("residual_sd_regime") or {}).get(target) or {}).get(
            night_regime(feats["cloud_n"], feats["wind_n"]))
        if regime_sd:
            raw_sd = regime_sd
        # Pas je pozimi širši (train_recica_mos.band_k_at); brez naučenega K (stari model) velja SD_OOS_K kot prej.
        band_k = mos.band_k_at((entry.get("band_k") or {}).get(target), feats["sin_doy"], feats["cos_doy"], SD_OOS_K)
        out[f"{target}_sd"] = round(raw_sd * band_k, 2) if raw_sd else raw_sd
        raw_sds[target] = raw_sd
        skill = (entry.get("skill") or {}).get(target) or {}
        out[f"{target}_mae"] = skill.get("mae_meteorec")
        out[f"{target}_improvement_pct"] = skill.get("improvement_pct")

    pop_coefs = entry["coefficients"].get("pop")
    out["pop"] = round(mos.predict_prob(pop_coefs, mos.pop_vector(feats, with_aifs)), 2) if pop_coefs else None

    # P(dnevna vsota ≥ 1 / 5 mm): ločena logistična modela; ju v model/recica-mos.json ni (stari
    # model ali brez veščine), ostane None in kartica vrstice ne pokaže.
    for key in mos.POP_THRESHOLDS:
        kc = entry["coefficients"].get(key)
        out[key] = round(mos.predict_prob(kc, mos.pop_vector(feats, with_aifs)), 2) if kc else None

    # Veter in sunki (od 24. 10. 2026, glej train_recica_mos.WIND_EXTRA_VARS): povprečni veter = Open-Meteo × skala,
    # sunki = ridge v log1p. Brez vetra v modelu ali brez sunkov v živi napovedi ostanejo None in kartica
    # vrstice ne pokaže. `om_*` je surov Open-Meteo: kartica mora povedati, da je prikazan veter umerjen na postajo.
    wc = feats.get("wind_c")
    wind = entry.get("wind") or {}
    out["wind"] = out["gust"] = out["om_wind"] = out["om_gust"] = out["gust_mae"] = out["gust_mae_om"] = None
    if wc and wind:
        out["om_wind"] = round(wc["wmean"], 1)
        out["om_gust"] = round(wc["gmax"], 1)
        wm = wind.get("mean")
        if wm and wm.get("ratio"):
            out["wind"] = round(wm["ratio"] * wc["wmean"], 1)
        wg = wind.get("gust")
        if wg and wg.get("coefficients"):
            out["gust"] = round(mos.predict_wind_gust(wg["coefficients"], wc, feats), 1)
            gsk = wg.get("skill") or {}
            out["gust_mae"], out["gust_mae_om"] = gsk.get("mae_meteorec"), gsk.get("mae_open_meteo")

    p_frost = frost_probability(out["tmin"], raw_sds.get("tmin"))
    out["p_frost"] = round(p_frost, 2) if p_frost is not None else None
    out["night_regime"] = night_regime(feats["cloud_n"], feats["wind_n"])

    # Surovi Open-Meteo za primerjavo — kartica prikaže razliko, ker je prav ta
    # razlika tisto, kar je model prispeval.
    out["om_tmax"] = round(feats["om_tmax"], 1)
    out["om_tmin"] = round(feats["om_tmin"], 1)
    out["om_precip"] = round(feats["om_prec"], 1)
    out["d_tmax"] = round(out["tmax"] - out["om_tmax"], 1)
    out["d_tmin"] = round(out["tmin"] - out["om_tmin"], 1)
    return out


TODAY_KEYS = ("date", "lead", "pop", "pop1", "pop5", "mm", "mm_n")
MM_MIN_MODELS = 4   # najmanj virov (od 5: best_match + MULTI_MODELS), sicer količine ne objavimo


def mean_precip(om_prec, multi_prec):
    """Grobo pričakovana dnevna količina padavin (mm): povprečje Open-Meteo best_match in
    drugih modelov. NI naučen popravek: na 875 dneh (izpuščanje leta) je regresija na teh
    vhodih dala enako kot navadno povprečje, povprečje pa je boljše od surovega best_match
    (MAE D+1 1,96 proti 2,30 mm, D+2 2,26 proti 2,40, D+3 2,49 proti 2,62;
    tools/ai/eval_precip_amount.py). Vrne (mm, n) ali (None, n), kadar je virov premalo."""
    vals = [v for v in [om_prec] + list((multi_prec or {}).values()) if v is not None]
    if len(vals) < MM_MIN_MODELS:
        return None, len(vals)
    return round(sum(vals) / len(vals), 1), len(vals)


def frozen_today(path, today):
    """Včerajšnja (zamrznjena) napoved MTR za današnji dan. Datoteka vsebuje samo D+1..D+3, zato
    današnji dan ob jutranjem prepisu izpade; vzamemo ga iz prejšnje datoteke po DATUMU (ne po
    `lead`), bodisi iz `days` bodisi iz njenega `today` (drugi tek istega dne). Napovedi za danes
    ne preračunavamo: bila bi že narejena z včerajšnjimi vhodi, ki so zdaj stari."""
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None
    cands = list(old.get("days") or []) + ([old["today"]] if isinstance(old.get("today"), dict) else [])
    for d in cands:
        if d.get("date") == today.isoformat() and d.get("pop") is not None:
            out = {k: d.get(k) for k in TODAY_KEYS}
            out["frozen_at"] = (old.get("today") or {}).get("frozen_at") if d is old.get("today") \
                else old.get("generated_at")
            return out
    return None


def append_live_log(payload, path=None, now=None):
    """Doda vrstico na (osvežitev, dan) v dnevnik živih napovedi. `hours_before` = ure od izdaje do
    začetka ciljnega dne po lokalnem času (negativno: dan že teče; pri terminu 22:40 UTC je
    `today` še UTC-jev datum, zato je lahko »lead 1« že lokalni danes). Napaka pri zapisu
    dnevnika ne sme ovreti osvežitve strani: klicatelj jo ujame."""
    path = path or LIVE_LOG_PATH
    issued = payload["generated_at"]
    now = now or dt.datetime.strptime(issued, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    seen = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            seen = {(r["issued_at"], r["valid_at"]) for r in csv.DictReader(f)}
    rows = []
    for d in payload.get("days") or []:
        if (issued, d["date"]) in seen:
            continue
        start = dt.datetime.combine(dt.date.fromisoformat(d["date"]), dt.time(0, 0), tzinfo=LJ)
        rows.append({
            "issued_at": issued, "valid_at": d["date"], "lead_days": d.get("lead"),
            "hours_before": round((start - now).total_seconds() / 3600, 1),
            "tmax": d.get("tmax"), "tmin": d.get("tmin"), "pop": d.get("pop"),
            "p_frost": d.get("p_frost"), "mm": d.get("mm"),
            "om_tmax": d.get("om_tmax"), "om_tmin": d.get("om_tmin"),
        })
    if not rows:
        return 0
    new_file = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LIVE_LOG_FIELDS)
        if new_file:
            w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r[k] is None else r[k]) for k in LIVE_LOG_FIELDS})
    return len(rows)


def main():
    ap = argparse.ArgumentParser(description="Napoved lokalnega MOS modela.")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--live", action="store_true",
                    help="osveži samo napoved-modela-live.json (zamrznjene dnevne ne dotakne)")
    args = ap.parse_args()
    out_path = LIVE_PATH if args.live else OUT_PATH

    try:
        model = load_model()
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"✗ Modela ni mogoče prebrati ({e}) — najprej poženi "
              f"tools/train_recica_mos.py", file=sys.stderr)
        return 0  # CI naj zaradi tega ne pade; prejšnja napoved ostane

    # Dodatne spremenljivke vetra samo, kadar jih model rabi (isti klic, brez nove zahteve).
    wind_on = any((e or {}).get("wind") for e in (model.get("leads") or {}).values())
    try:
        rows = (fetch_live_forecast(variables=mos.HOURLY_VARS + mos.WIND_EXTRA_VARS) if wind_on
                else fetch_live_forecast())
        # Model, naučen z drugim vhodom, ga mora dobiti tudi v napovedi — sicer
        # bi mu manjkale značilke, ki jih ima v koeficientih.
        aifs_rows = fetch_live_forecast(model.get("aifs_model") or mos.AIFS_MODEL) \
            if model.get("uses_aifs") else None
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
            json.JSONDecodeError, OSError) as e:
        print(f"✗ Open-Meteo ni dosegljiv ({e}) — napoved ni osvežena", file=sys.stderr)
        return 0

    today = dt.date.today()

    # Avtokorelirana pristranskost (err_lag1/ma3/ma7, glej train_recica_mos.
    # build_bias_series/err_stats): pri živi napovedi je "danes" izdaja za VSE
    # vodilne čase hkrati, zato zadošča en majhen izsek D+1 arhiva za zadnjih
    # ~10 dni (dovolj za ma7 + varnostna rezerva), ne glede na to, koliko
    # vodilnih časov napovedujemo.
    bias_series = None
    if any((model.get("uses_bias_features") or {}).values()):
        try:
            hist = mos.load_history()
            b_start = (today - dt.timedelta(days=10)).isoformat()
            b_end = (today - dt.timedelta(days=1)).isoformat()
            lead1_rows = mos.fetch_archived_forecasts(1, b_start, b_end)
            bias_series = mos.build_bias_series(lead1_rows, hist)
        except (RuntimeError, urllib.error.URLError, urllib.error.HTTPError,
                TimeoutError, json.JSONDecodeError, OSError, FileNotFoundError) as e:
            print(f"✗ Arhiv za pristranskost ni dosegljiv ({e}) — napoved ni osvežena",
                  file=sys.stderr)
            return 0

    multi_live = None
    if any((model.get("uses_multi_features") or {}).values()):
        multi_live = fetch_live_multi(model.get("multi_models") or mos.MULTI_MODELS)
        if not any(len(v["tmax"]) >= 2 for v in multi_live.values()):
            print("✗ Drugi modeli niso dosegljivi (model je naučen z njimi) — napoved ni osvežena",
                  file=sys.stderr)
            return 0

    days = []
    for lead in mos.LEADS:
        target = (today + dt.timedelta(days=lead)).isoformat()
        series = rows.get(target)
        if not series:
            continue
        feats = mos.daily_features(series, target)
        if feats is None:
            continue
        feats["wind_c"] = mos.wind_columns(series) if wind_on else None
        if aifs_rows is not None:
            feats = mos.merge_aifs(feats, mos.daily_features(aifs_rows.get(target) or {}, target))
            if feats is None:
                continue
        if bias_series is not None:
            for t in ("tmax", "tmin"):
                lag1, ma3, ma7, missing = mos.err_stats(bias_series[t], target, lead)
                feats[f"err_lag1_{t}"] = lag1
                feats[f"err_ma3_{t}"] = ma3
                feats[f"err_ma7_{t}"] = ma7
                feats[f"is_err_missing_{t}"] = missing
        if multi_live is not None:
            feats["mm"] = multi_live.get(target)
            if not feats["mm"] or len(feats["mm"]["tmax"]) < 2:
                continue    # premalo drugih modelov za ta dan
        pred = predict_day(model, lead, feats)
        if pred is None:
            continue
        mm, mm_n = mean_precip(feats.get("om_prec"), ((multi_live or {}).get(target) or {}).get("prec"))
        pred["mm"], pred["mm_n"] = mm, mm_n
        pred["date"] = target
        pred["lead"] = lead
        days.append(pred)

    if not days:
        print("✗ Ni bilo mogoče izračunati nobenega dne.", file=sys.stderr)
        return 0

    wn2 = fetch_wn2_spread()
    for d in days:
        if d["date"] in wn2:
            d["wn2"] = wn2[d["date"]]

    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": model.get("model_version"),
        "trained_at": model.get("trained_at"),
        "train_range": model.get("train_range"),
        "station": model.get("station"),
        "note": ("MTR (Meteorec) — poskusni lokalni model (MOS): Open-Meteo kot vhod, "
                 "popravek za dno doline naučen na meritvah postaje. Količina padavin je "
                 "surova vrednost Open-Meteo — te MTR ne popravlja."),
        "days": days,
        "wn2_source": ("Google DeepMind WeatherNext 2 (64 članov, prek Open-Meteo, CC BY 4.0) — "
                       "surova mreža 0,25°, brez popravka za dolino"),
    }

    # Pri živi osvežitvi je `today` še vedno zamrznjena JUTRANJA napoved (OUT_PATH), ne prejšnja živa.
    fz = frozen_today(OUT_PATH, today)
    if fz:
        payload["today"] = fz
        print(f"  danes ({fz['date']}): zamrznjena napoved, dež {int((fz['pop'] or 0) * 100)} %")

    for d in days:
        print(f"  {d['date']} (D+{d['lead']}): {d['tmax']} / {d['tmin']} °C "
              f"(Open-Meteo {d['om_tmax']} / {d['om_tmin']}, razlika "
              f"{d['d_tmax']:+.1f} / {d['d_tmin']:+.1f}), dež {int((d['pop'] or 0) * 100)} %")

    if args.no_write:
        print("(--no-write: datoteka ni zapisana)")
        return 0

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"→ {os.path.relpath(out_path, ROOT)}: {len(days)} dni")
    if args.live:
        try:
            n = append_live_log(payload)
            print(f"→ {os.path.relpath(LIVE_LOG_PATH, ROOT)}: {n} vrstic")
        except (OSError, ValueError, KeyError) as e:       # dnevnik je dodatek, ne pogoj
            print(f"⚠ dnevnik živih napovedi ni zapisan ({e})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
