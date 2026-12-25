#!/usr/bin/env python3
"""
tools/check_freshness.py — ali dnevni izdelki sploh nastajajo?

Od 31. 8. (nevihtna karta) oz. 11. 9. (padavinska karta) nobena nova karta ni
nastala, a je workflow vsak dan »uspel«: časovna vrata (tools/*_gate.py) so tek
tiho zavrnila, ker GitHubov cron zamuja 5-7 ur. Nihče ni bil obveščen — odkrito
je bilo šele po mesecu dni naključno. Zeleno kljukico workflowa zato ne štejemo
za dokaz; ta skript gleda IZDELEK: kdaj je bil zadnjič zapisan.

REGISTER spodaj navaja datoteko, polje s časom in največjo dovoljeno starost.
Praga sta zavestno radodarna (cron zamuja ure); namen je ujeti okvare, ki trajajo
dneve, ne zamude. Datumski izdelek (`date`) se šteje od konca tistega dne.

Piše poročilo v Markdown (stdout, $GITHUB_STEP_SUMMARY, --report FILE) in
v $GITHUB_OUTPUT `stale=<število>`. Izhod je vedno 0 — opozorilo odpre workflow
(.github/workflows/freshness-watch.yml) kot GitHub issue z oznako `stale-output`.

Nov dnevni izdelek = nova vrstica v REGISTER (test_freshness.py preveri, da se
vsaka vrstica res razreši).

Usage:
  python3 tools/check_freshness.py [--report FILE]

To vključuje tudi zdravje Cloudflare cron opravil (`worker_health()`, workerjev /health).
"""
import csv
import datetime
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = ZoneInfo("Europe/Ljubljana")
UTC = datetime.timezone.utc

# (ime, datoteka, način, parameter, največja starost v urah, kaj preveriti)
#   način "ts"        — polje z ISO časom (parameter = ime polja)
#   način "date"      — polje z datumom YYYY-MM-DD (starost od konca tistega dne)
#   način "maxkey"    — največji datumski ključ v objektu (history.json …)
#   način "csvdate"   — datum v prvem stolpcu zadnje vrstice CSV
#   način "csvcol"    — CSV z glavo: stolpec (parameter) zadnje vrstice, datum YYYY-MM-DD ali ISO čas
#   način "firstdate" — datoteka je seznam, polje z datumom prvega (najnovejšega) zapisa
#   način "regexdate" — besedilna datoteka (HTML), parameter = regex, ki v prvi skupini zajame datum YYYY-MM-DD
REGISTER = [
    # Nevihtna karta in njeno preverjanje sta na pavzi do aprila 2027 (28. 10. 2026) -- vrstici vrni ob vklopu:
    #   ("Nevihtna karta Slovenije", "og/storm-map/latest.json", "date", "date", 36,
    #    "storm-map.yml + tools/storm_map_gate.py (okno, GH_DISPATCH_TOKEN)"),
    #   ("Preverjanje nevihtne karte", "data/storm-map-verification.json", "ts", "generated_at", 36, "storm-verify.yml"),
    ("Padavinska karta Slovenije", "og/precip-map/latest.json", "date", "date", 36,
     "precip-map.yml: vrata + jutranji posnetek rr24h v workerju (/arso-rr24h, cron 06:30 UTC)"),
    # 168 h (22. 10. 2026, Filip): okno 6:00-7:00 (story_gate.py) + zamujanje GitHubovega crona
    # brez GH_DISPATCH_TOKEN pomenita, da zgodbe pogosto ni -- to je znana posledica odločitve,
    # ne okvara. Alarm šele, ko je ni teden dni.
    ("Dnevna zgodba (FB/IG)", "og/story/latest.json", "ts", "generated_at", 168,
     "daily-story.yml + tools/story_gate.py"),
    ("Termika: nivo igre", "igra/nivo.json", "ts", "generated", 36,
     "padalci-forecast.yml + tools/igra_gate.py (okno 5:00–12:00)"),
    ("Napoved MTR", "napoved-modela.json", "ts", "generated_at", 36,
     "forecast-verify.yml → predict_recica_mos.py"),
    # Živa osvežitev za kartice (mtr-live.yml, 4 termini/dan); radodaren prag zaradi zamud crona.
    ("Napoved MTR (živa)", "napoved-modela-live.json", "ts", "generated_at", 36,
     "mtr-live.yml → predict_recica_mos.py --live"),
    # MTR sneg (proksi): zunaj sezone (maj-sept) se datoteka zapiše enkrat na dan s praznim seznamom (utrip).
    ("MTR sneg (proksi)", "napoved-snega.json", "ts", "generated_at", 36,
     "sneg-forecast.yml → predict_sneg_mos.py"),
    # Resnica za MTR sneg: dnevne serije ARSO postaj v dolini (arhiv zaostaja nekaj dni). generated_at je zadnja USPEŠNA
    # osvežitev; neuspel tek zapiše napaka/zadnji_poskus (glej failure_note).
    ("ARSO sneg - serije postaj v dolini", "data/arso-sneg-postaje/osvezeno.json", "ts", "generated_at", 72,
     "arso-sneg-refresh.yml → refresh_arso_sneg.py"),
    ("MTR: števci odprtih poskusov", "data/mtr-pending.json", "ts", "generated_at", 36,
     "mtr-live.yml → tools/mtr_pending.py"),
    ("Točnost MTR", "data/mtr-accuracy.json", "ts", "generated_at", 36,
     "forecast-verify.yml"),
    ("Test napovedi", "data/test-napovedi.json", "ts", "generated_at", 36,
     "test-napovedi-daily.yml"),
    ("Sevanje soseda (primerjava prvega žarka)", "data/sonce-varpolje.json", "date", "generated", 72,
     "test-napovedi-daily.yml → log_varpolje_solar.py (vir: worker cron varpolje_solar)"),
    ("Gobarska napoved", "gobarska-napoved/index.json", "ts", "generated", 36,
     "gobe-forecast.yml"),
    ("MeteoGasilec", "meteogasilec/index.json", "ts", "generated", 36,
     "gasilec-forecast.yml"),
    ("Zima / Črnivec", "data/winter-data.json", "ts", "generated_at", 36,
     "zima-forecast.yml"),
    ("Zimska opozorila (ocene za push)", "data/zima-ocene.json", "ts", "generated", 36,
     "zima-forecast.yml"),
    # Snegofili: korak v zima-forecast.yml je continue-on-error (Open-Meteo 429), zato 48 h (en izpadel tek ni napaka).
    ("Snegofili (sneg po alpskem loku)", "data/snegofili.json", "ts", "generated_at", 48,
     "zima-forecast.yml → tools/snegofili_data.py (korak je continue-on-error)"),
    ("Snegofili: Po svetu (Japonska, Severna Amerika)", "data/snegofili-svet.json", "ts", "generated_at", 72,
     "zima-forecast.yml → tools/snegofili_data.py (ločen klic Open-Meteo, ob izpadu ostane stari posnetek)"),
    ("Jutro v dolini (zamik prvi žarek → ogrevanje)", "data/jutro-zamik.json", "date", "generated", 60,
     "zima-forecast.yml (korak je continue-on-error)"),
    ("Živi relief (napoved po višini)", "zivi-relief/napoved.json", "ts", "izdano", 36,
     "zima-forecast.yml → tools/build_relief_napoved.py (korak je continue-on-error; datoteka zadošča za ~30 h)"),
    ("Živi relief (napoved za druge kraje)", "zivi-relief/napoved-kraji.json", "ts", "izdano", 36,
     "zima-forecast.yml → tools/build_relief_napoved.py (ločen klic Open-Meteo, ob izpadu ostane stara datoteka)"),
    # 19. 11. 2026: squash PR-ja je povozil botov commit in kartica »Včeraj rekord za …« je ostala dan za zgodovino; izdelek je v index.html, ne v JSON.
    ("Dnevno dejstvo na naslovnici", "index.html", "regexdate", r'daily-fact-card" data-date="(\d{4}-\d{2}-\d{2})"', 60,
     "update-history.yml (generate_daily_fact.py); če zaostaja za history.json, glej commit bota"),
    # 19. 11. 2026: seo-smart-routine se je od 18. 11. tiho ni commital (manjkajoč pathspec v git add). Dogodki so redki, zato je prag za katalog 21 dni
    # (loči izpad od tihega obdobja); občutljivejši znak, da dnevni tek commita, je dateModified hub strani.
    ("Katalog dogodkov (novosti.json)", "novosti.json", "firstdate", "date", 24 * 21,
     "seo-smart-routine.yml (detect_events); ob zaostanku preveri korak git add in commit »seo: posodobi hub strani«"),
    ("Hub /klima/ (dnevni tek SEO rutine)", "klima/index.html", "regexdate", r'"dateModified":"(\d{4}-\d{2}-\d{2})"', 60,
     "seo-smart-routine.yml: korak »Commit in push« (git add po posameznih poteh)"),
    ("Zgodovina meritev (history.json)", "history.json", "maxkey", None, 60,
     "update-history.yml (Ecowitt)"),
    ("Verifikacija napovedi", "forecast_verification.json", "maxkey", None, 72,
     "forecast-verify.yml"),
    # Tedenski povzetek: ponedeljki 04:40 UTC (cron zamuja ure), zadnji teden se konča v nedeljo -> 9 dni + rezerva za izpad enega teka.
    ("Dolina v tednu (tedenski povzetek)", "data/dolina-v-tednu.json", "firstdate", "week_end", 24 * 11,
     "dolina-v-tednu.yml → generate_dolina_v_tednu.py"),
    # Dnevniki, ki se nabirajo samo s tekočim zajemom (izpad dneva je nepovraten, glej razdelek Test napovedi): zato jih spremljamo.
    ("Dnevnik: napovedi profila (zajem naprej)", "data/profile-forward-log.csv", "csvcol", "issued_at", 60,
     "test-napovedi-daily.yml → log_profile_forecasts.py"),
    ("Dnevnik: sneg C-LAEF/ICON-D2 (zajem naprej)", "data/claef-snow-log.csv", "csvcol", "issued_at", 60,
     "test-napovedi-daily.yml → log_claef_snow.py"),
    ("Dnevnik: WeatherNext 3 (zajem z zamikom 4 dni)", "data/wn3-forward-log.csv", "csvcol", "issued_at", 168,
     "wn3-log.yml → log_wn3.py"),
    ("Stran /weathernext/ (WN3, napoved in preverba)", "data/wn3-page.json", "ts", "generated", 60,
     "wn3-log.yml → fetch_wn3_page.py, generate_weathernext_page.py"),
    ("Dnevnik: ansambli (zajem naprej)", "data/ensemble-forward-log.csv", "csvcol", "issued_at", 60,
     "test-napovedi-daily.yml → log_ensemble_forecasts.py"),
    ("Dnevnik: ARSO in Yr (zajem naprej)", "data/forecast-forward-log.csv", "csvcol", "issued_at", 60,
     "test-napovedi-daily.yml → log_forward_forecasts.py"),
    ("Dnevnik: urne meritve IREICA1", "data/hourly-observations.csv", "csvcol", "valid_at_local", 60,
     "test-napovedi-daily.yml → log_hourly_observations.py (Ecowitt podvzorči starejše od ~90 dni)"),
    ("Dnevnik: 5-min sevanje IREICA1", "data/solar-5min.csv", "csvcol", "date", 60,
     "test-napovedi-daily.yml → log_solar_5min.py (backfill: hourly-backfill.yml)"),
    ("Dnevnik: 5-min sevanje Varpolje", "data/varpolje-solar-5min.csv", "csvcol", "date", 60,
     "test-napovedi-daily.yml → log_varpolje_solar.py (vir: worker cron varpolje_solar, hrani 72 h)"),
    ("Dnevnik: osvežitve MTR (živa)", "data/mtr-live-log.csv", "csvcol", "issued_at", 36,
     "mtr-live.yml → predict_recica_mos.py --live"),
    ("Odčitki snega ARSO (živo)", "data/arso-snow-live.csv", "csvcol", "valid_utc", 48,
     "arso-snow-live.yml (4×/dan)"),
    ("Preverjanje MTR snega", "data/sneg-verification.json", "ts", "generated_at", 48,
     "sneg-forecast.yml → verify_sneg.py"),
    ("Preverjanje prvega žarka (IREICA1)", "data/sonce-preverjanje.json", "date", "generated", 72,
     "test-napovedi-daily.yml → eval_sonce.py"),
    ("Dolinski dvoboj", "data/valley-duel-log.csv", "csvdate", None, 60,
     "valley-duel-log.yml"),
    ("Model MTR (mesečno učenje)", "model/recica-mos.json", "ts", "trained_at", 24 * 40,
     "mos-train.yml"),
    ("Indeksi AO/NAO/ENSO", "data/indeksi.json", "ts", "generated_at", 36,
     "atmos-forecast.yml → generate_indeksi_page.py (NOAA CPC)"),
    ("Stratosfera (GFS)", "data/stratosfera.json", "ts", "generated_at", 36,
     "atmos-forecast.yml → generate_stratosfera_page.py (GFS na AWS)"),
    ("Saharski prah (CAMS)", "data/prah.json", "ts", "generated_at", 36,
     "atmos-forecast.yml → generate_prah_page.py (Open-Meteo)"),
    ("Sinoptična karta (ECMWF)", "data/sinopticna.json", "ts", "generated_at", 48,
     "atmos-forecast.yml → generate_sinopticna_page.py (ECMWF open data, 00 UTC tek)"),
]
# Snežak se osvežuje samo od novembra do marca (snezak-vreme.yml); prvi in drugi november sta rezerva za zamujen cron.
if datetime.datetime.now(datetime.timezone.utc).strftime("%m-%d") >= "11-03" or datetime.datetime.now(datetime.timezone.utc).month <= 3:
    REGISTER.append(("Snežak (napoved za 292 krajev)", "snezak/danes.json", "ts", "generated_at", 48, "snezak-vreme.yml"))
if datetime.datetime.now(datetime.timezone.utc).strftime("%m-%d") >= "12-03" or datetime.datetime.now(datetime.timezone.utc).month <= 3:   # kurenti-zima.yml, december–marec
    REGISTER.append(("Kurenti (stanje zime za 292 krajev)", "kurenti/zima.json", "ts", "generated_at", 48, "kurenti-zima.yml"))
if "02-02" <= datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")[5:] <= "02-27" and datetime.datetime.now(datetime.timezone.utc).year == 2027:   # pocitnice-napoved.yml, samo februarja 2027
    REGISTER.append(("Zimske počitnice (napoved za 292 krajev)", "zimske-pocitnice/napoved.json", "ts", "generated_at", 48, "pocitnice-napoved.yml"))


def parse_ts(v):
    t = datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t.replace(tzinfo=UTC) if t.tzinfo is None else t


def end_of_day(d):
    day = datetime.date.fromisoformat(d)
    return datetime.datetime.combine(day + datetime.timedelta(days=1), datetime.time(0, 0), tzinfo=TZ)


def read_time(path, mode, param):
    """Čas zadnje osvežitve izdelka (aware datetime) ali None, če ga ni mogoče prebrati."""
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return None
    try:
        if mode == "regexdate":
            with open(full, encoding="utf-8") as f:
                m = re.search(param, f.read())
            return end_of_day(m.group(1)) if m else None
        if mode == "csvdate":
            with open(full, encoding="utf-8") as f:
                rows = [r for r in csv.reader(f) if r]
            return end_of_day(rows[-1][0])
        if mode == "csvcol":
            with open(full, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            v = rows[-1][param].strip()
            return end_of_day(v) if len(v) == 10 else parse_ts(v)
        with open(full, encoding="utf-8") as f:
            data = json.load(f)
        if mode == "firstdate":
            return end_of_day(data[0][param])
        if mode == "ts":
            return parse_ts(data[param])
        if mode == "date":
            return end_of_day(data[param])
        if mode == "maxkey":
            return end_of_day(max(k for k in data if len(k) == 10 and k[4] == "-"))
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    return None


def evaluate(now=None, register=None):
    now = now or datetime.datetime.now(UTC)
    out = []
    for name, path, mode, param, max_h, hint in (register or REGISTER):
        t = read_time(path, mode, param)
        if t is None:
            out.append({"name": name, "path": path, "status": "unreadable", "age_h": None, "max_h": max_h, "hint": hint})
            continue
        age = max(0.0, (now - t).total_seconds() / 3600)
        # datumski izdelki merijo od konca dneva, zato jim ura (00:00) nič ne pove
        stamp = t.astimezone(TZ) - datetime.timedelta(seconds=1) if mode in ("date", "maxkey", "csvdate", "csvcol", "regexdate", "firstdate") else t.astimezone(TZ)
        label = stamp.strftime("%-d. %-m. %Y") + ("" if mode in ("date", "maxkey", "csvdate", "csvcol", "regexdate", "firstdate") else stamp.strftime(" %H:%M"))
        stale = age > max_h
        note = failure_note(path, t) if stale and mode == "ts" else None
        out.append({"name": name, "path": path, "status": "stale" if stale else "ok",
                    "age_h": round(age, 1), "max_h": max_h, "hint": f"{hint} — {note}" if note else hint, "updated": label})
    return out


def failure_note(path, last_ok):
    """Izdelek, ki ob izpadu vira obdrži stari generated_at, lahko zapiše `napaka` in `zadnji_poskus` (npr. refresh_arso_sneg.py).
    Vrne kratko pojasnilo za poročilo, kadar je poskus novejši od zadnje uspešne osvežitve; sicer None."""
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            data = json.load(f)
        err, tried = data.get("napaka"), data.get("zadnji_poskus")
        if not err or not tried:
            return None
        t = datetime.datetime.fromisoformat(tried.replace("Z", "+00:00"))
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    if t <= last_ok:
        return None
    return f"zadnji poskus {t.astimezone(TZ).strftime('%-d. %-m. %H:%M')}: {err}"


WORKER = "https://api.meteorec.si"
# Cloudflare zavrne privzeti »Python-urllib« User-Agent s 403 (glej tools/test_worker_ua.py).
WORKER_UA = "Mozilla/5.0 (compatible; meteorec-bot/1.0; +https://meteorec.si/o-postaji.html)"


def worker_health(fetch=None):
    """Zdravje Cloudflare cron opravil iz workerjevega /health (glej _cronBeat v worker.js).
    Opravilo je »neuspešno«, če je zadnji tek javil napako, in »zastarelo«, če ni teklo
    dlje, kot dovoljuje CRON_JOBS. `fetch` je za teste."""
    try:
        if fetch is None:
            import urllib.request
            with urllib.request.urlopen(urllib.request.Request(f"{WORKER}/health", headers={"User-Agent": WORKER_UA}), timeout=20) as r:
                data = json.load(r)
        else:
            data = fetch()
        jobs = data["jobs"]
    except Exception as e:  # noqa: BLE001
        return [{"name": "Worker: cron opravila", "path": "/health", "status": "unreadable", "age_h": None,
                 "max_h": None, "hint": f"/health ni dosegljiv ali ni veljaven ({type(e).__name__}) — deploy-worker.yml, Cloudflare"}]
    out = []
    for name, j in sorted(jobs.items()):
        age_h = None if j.get("age_min") is None else round(j["age_min"] / 60, 1)
        status = "ok"
        if j.get("stale"):
            status = "stale"
        elif not j.get("ok"):
            status = "failing"
        out.append({"name": f"Worker cron: {name}", "path": "/health", "status": status, "age_h": age_h,
                    "max_h": round(j["max_min"] / 60, 1) if j.get("max_min") else None,
                    "hint": (j.get("err") or "zadnji tek je uspel") if status != "ok" else "ok",
                    "updated": "—" if age_h is None else f"pred {fmt_age(age_h)}"})
    return out


# Vremenska kamera (cam-worker/, telefon + Termux). Naslov je podvojen v cam/cam.js (DEFAULT_BASE) in cam.sh (CAM_URL).
CAM = "https://cam-upload.filip-eremita.workers.dev"
CAM_SEEN_MAX_H = 3     # telefon pošlje sliko ali temen signal vsaj na 20 min (noč) / 5 min (dan)
CAM_IMAGE_MAX_H = 30   # prava (svetla) slika vsaj enkrat na dan; pozimi je zadnja ~16:00, prva ~8:00 (16 h)
# Časovni zdrs (cam-timelapse.yml, vsak dan ~02:20 UTC, poskusi zadnje tri zaključene dneve): od KONCA najnovejšega dneva
# s posnetkom sme preteči največ 72 h. Normalno je najnovejši dan včerajšnji (starost ob pregledu 7-18 h) ali, če je cron
# zamudil, predvčerajšnji (do ~32 h); en ali dva dneva brez posnetka (padel tek, dan brez svetlih slik) ne sprožita
# alarma, tretji zaporedni dan brez posnetka pa.
CAM_TIMELAPSE_MAX_H = 72


def camera_health(fetch=None, fetch_timelapse=False, now=None):
    """Zdravje vremenske kamere iz cam-upload /latest.json (glej cam-worker/worker.js). Do tri vrstice:
      - »telefon pošilja«: starost zadnjega STIKA (`seen`: slika ali temen signal X-Cam-Dark). Telefon ob temni
        sliki ne pošlje slike, a javi, da je živ, zato to vrstico ponoči in ob zakriti leči ne zbudi.
      - »svetla slika«: starost zadnje prave slike (`age_s`). Ujame zakrito lečo ali kamero brez osvetlitve, ki traja dan.
      - »časovni zdrs« (samo če je funkcija v uporabi, torej javni /timelapse.json vrne vsaj en dan): starost najnovejšega
        dneva s posnetkom. Brez posnetkov (funkcija še ni nastavljena, secret CAM_ADMIN_TOKEN) vrstice ni: tedaj tek
        cam-timelapse.yml pade (rdeč) in to je opozorilo; nastavitev se ne šteje za okvaro kamere.
    Starejši worker (brez `seen`) javi samo `age_s`, ki je tedaj tudi zadnji stik.
    `fetch` in `fetch_timelapse` (funkcija, ki vrne slovar /timelapse.json, ali None) sta za teste; ob `fetch=None` se
    oba prebereta z omrežja, ob podanem `fetch` brez `fetch_timelapse` časovnega zdrsa ne preverja. `now`: za teste."""
    try:
        if fetch is None:
            import urllib.request
            with urllib.request.urlopen(urllib.request.Request(f"{CAM}/latest.json", headers={"User-Agent": WORKER_UA}), timeout=20) as r:
                data = json.load(r)
        else:
            data = fetch()
        image_age = float(data["age_s"]) / 3600
        seen_age = float(data["seen_age_s"]) / 3600 if data.get("seen_age_s") is not None else image_age
    except Exception as e:  # noqa: BLE001
        return [{"name": "Kamera: telefon pošilja", "path": "/latest.json (cam-upload)", "status": "unreadable", "age_h": None,
                 "max_h": CAM_SEEN_MAX_H, "hint": f"latest.json ni dosegljiv ali ni veljaven ({type(e).__name__}) — worker cam-upload, README cam-worker/"}]
    dark = data.get("dark")
    out = []
    for name, age, max_h, hint in (
        ("Kamera: telefon pošilja", seen_age, CAM_SEEN_MAX_H,
         "telefon ne javi nič (ne slike ne temnega signala): baterija, wifi, Termux uspavan? `tail ~/cam.log`, README cam-worker/"),
        ("Kamera: svetla slika", image_age, CAM_IMAGE_MAX_H,
         "telefon je živ, a ves dan ne pošlje svetle slike: leča zakrita ali kamera brez osvetlitve (WARMUP=1, DARK_MIN)" +
         (f"; zadnji temen signal: svetlost {dark}/255" if dark is not None else "")),
    ):
        age = round(age, 1)
        out.append({"name": name, "path": "/latest.json (cam-upload)", "status": "stale" if age > max_h else "ok",
                    "age_h": age, "max_h": max_h, "hint": hint if age > max_h else "ok", "updated": f"pred {fmt_age(age)}"})
    tl = _timelapse_row(fetch, fetch_timelapse, now)
    if tl:
        out.append(tl)
    return out


def _timelapse_row(fetch, fetch_timelapse, now):
    """Vrstica »časovni zdrs« ali None (ni posnetkov / ni bilo mogoče prebrati: to ni okvara kamere)."""
    try:
        if fetch_timelapse is False:
            if fetch is not None:
                return None
            import urllib.request
            with urllib.request.urlopen(urllib.request.Request(f"{CAM}/timelapse.json", headers={"User-Agent": WORKER_UA}), timeout=20) as r:
                data = json.load(r)
        else:
            data = fetch_timelapse() if fetch_timelapse else None
        dates = sorted(d["date"] for d in (data or {}).get("days", []) if isinstance(d, dict) and isinstance(d.get("date"), str))
        if not dates:
            return None
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Ljubljana")
        newest = datetime.date.fromisoformat(dates[-1])
        end = datetime.datetime.combine(newest + datetime.timedelta(days=1), datetime.time(0, 0), tz)
        # v UTC: odštevanje dveh časov z istim tzinfo je »stensko« in ob prehodu na zimski/poletni čas zamakne uro
        age = round(((now or datetime.datetime.now(tz)).astimezone(datetime.timezone.utc) - end.astimezone(datetime.timezone.utc)).total_seconds() / 3600, 1)
    except Exception:  # noqa: BLE001
        return None
    stale = age > CAM_TIMELAPSE_MAX_H
    return {"name": "Kamera: časovni zdrs", "path": "/timelapse.json (cam-upload)", "status": "stale" if stale else "ok",
            "age_h": max(age, 0.0), "max_h": CAM_TIMELAPSE_MAX_H,
            "hint": ("zadnji posnetek je za dan " + dates[-1] + ": poglej tek »Časovni zdrs kamere« (cam-timelapse.yml), secret CAM_ADMIN_TOKEN; "
                     "ali telefon ta dva dni ni pošiljal svetlih slik?") if stale else "ok",
            "updated": f"dan {dates[-1]}"}


def fmt_age(h):
    if h is None:
        return "—"
    return f"{h:.0f} h" if h < 72 else f"{h / 24:.0f} dni"


def report(results):
    bad = [r for r in results if r["status"] != "ok"]
    lines = []
    if bad:
        lines.append(f"**{len(bad)} od {len(results)} izdelkov ne nastaja ali je zastarelo.** Zelena kljukica "
                     "workflowa ni dokaz — preveri izdelek in kar je ob njem (vrata, cron, secret).\n")
    else:
        lines.append(f"Vseh {len(results)} izdelkov je svežih.\n")
    lines.append("| Izdelek | Stanje | Starost | Dovoljeno | Zadnja osvežitev | Kje iskati |")
    lines.append("|---|---|---|---|---|---|")
    for r in sorted(results, key=lambda r: (r["status"] == "ok", r["name"])):
        icon = {"ok": "✅", "stale": "⚠️ zastarelo", "unreadable": "❌ ni berljivo", "failing": "❌ napaka"}[r["status"]]
        lines.append(f"| {r['name']} (`{r['path']}`) | {icon} | {fmt_age(r['age_h'])} | {fmt_age(r['max_h'])} | "
                     f"{r.get('updated', '—')} | {r['hint']} |")
    return "\n".join(lines) + "\n", len(bad)


def main():
    results = evaluate() + worker_health() + camera_health()
    text, n_bad = report(results)
    print(text)
    if "--report" in sys.argv:
        with open(sys.argv[sys.argv.index("--report") + 1], "w", encoding="utf-8") as f:
            f.write(text)
    for env, content in (("GITHUB_STEP_SUMMARY", text), ("GITHUB_OUTPUT", f"stale={n_bad}\n")):
        p = os.environ.get(env)
        if p:
            with open(p, "a", encoding="utf-8") as f:
                f.write(content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
