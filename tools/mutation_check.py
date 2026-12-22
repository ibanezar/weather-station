#!/usr/bin/env python3
"""
tools/mutation_check.py — ali test_parity.py res ujame razhajanje?

Test je koristen le, če pade, ko se koda pokvari. Ta skript po vrsti vnese po eno majhno
napako (MUTACIJE: sprememba praga, konstante, oznake, obrnjen pogoj, odstranjena
varovalka), požene PRIPADAJOČI test (privzeto `tools/test_parity.py`, sicer peti element
vnosa) in pričakuje padec. Mutant, ki preživi (test kljub napaki prehaja), je koda, ki je
test NE pokriva.

Datoteke se po vsaki mutaciji povrnejo z `git checkout` — zato mora biti drevo
čisto za datoteke v tabeli (skript sicer odkloni). Ne zaženi ga vzporedno z delom.

Usage:  python3 tools/mutation_check.py [-k podniz]       (traja ~6 s na mutacijo; vse ~6 min)
Izhod:  1, če kak mutant preživi.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (opis, datoteka, staro, novo[, test])  — `staro` se mora v datoteki pojaviti natanko enkrat;
# `test` je skripta v tools/ (privzeto test_parity.py)
MUTACIJE = [
    ("mtr pas: napovedovalnik ne uporabi sezonskega K", "tools/predict_recica_mos.py", 'band_k = mos.band_k_at((entry.get("band_k") or {}).get(target), feats["sin_doy"], feats["cos_doy"], SD_OOS_K)', 'band_k = SD_OOS_K', "test_mtr_extras.py"),
    ("mtr pas: pozimi se pas lahko zoži", "tools/train_recica_mos.py", "    if not cold or cold <= base:\n        return base", "    if not cold:\n        return base", "test_mtr_extras.py"),
    ("mtr pas: premajhen vzorec se objavi", "tools/train_recica_mos.py", 'cold["n"] < BAND_MIN_COLD or cold["k"] <= BAND_BASE_K', 'cold["k"] <= BAND_BASE_K', "test_mtr_extras.py"),
    ("mtr pas: K pod osnovnim se objavi", "tools/train_recica_mos.py", 'cold["n"] < BAND_MIN_COLD or cold["k"] <= BAND_BASE_K', 'cold["n"] < BAND_MIN_COLD', "test_mtr_extras.py"),
    ("mtr pas: kvantil 50 % namesto 80 %", "tools/train_recica_mos.py", "int(math.ceil(0.8 * len(s))) - 1", "int(math.ceil(0.5 * len(s))) - 1", "test_mtr_extras.py"),
    ("mtr pas: zima se začne prepozno", "tools/train_recica_mos.py", "BAND_COLD_FULL_DAYS = 62 ", "BAND_COLD_FULL_DAYS = 30 ", "test_mtr_extras.py"),
    ("mtr pas: osnovni K razhajan", "tools/train_recica_mos.py", "BAND_BASE_K = 1.05 ", "BAND_BASE_K = 1.10 ", "test_mtr_extras.py"),
    ("mtr pas: walk-forward ne meri pasu", "tools/train_recica_mos.py", '    out["band"] = band_summary(band_z)\n', '    out["band"] = band_summary([])\n', "test_mtr_extras.py"),
    ("wn3 zastavica: stran ne spoštuje izklopa", "tools/generate_weathernext_page.py", "    if not wn3log.public_forecast():\n        return False\n", "", "test_wn3_log.py"),
    ("wn3 zastavica: neznana vrednost vklopi", "tools/log_wn3.py", 'return v.strip().lower() in ("true", "1", "da", "yes")', 'return v.strip().lower() not in ("false", "0", "ne", "no")', "test_wn3_log.py"),
    ("wn3 semafor: tudi D+2", "tools/verify_forecasts.py", 'r.get("lead_days") != "1"', 'r.get("lead_days") not in ("1", "2")', "test_wn3_semafor.py"),
    ("wn3 semafor: tudi teki pred izidom", "tools/verify_forecasts.py", 'or r.get("issued_at", "") < release:', 'or False:', "test_wn3_semafor.py"),
    ("wn3 semafor: prepiše zamrznjeno napoved", "tools/verify_forecasts.py", 'if record.get("wn3") or day not in wn3_rows:', 'if day not in wn3_rows:', "test_wn3_semafor.py"),
    ("wn3 semafor: refresh izgubi WN3", "tools/verify_forecasts.py", 'record.get("aifs"), record.get("wn2"), record.get("wn3"),\n        )\n        if fresh', 'record.get("aifs"), record.get("wn2"),\n        )\n        if fresh', "test_wn3_semafor.py"),
    ("toča: živi prikaz razhajan (nevihte)", "tools/generate_nevihte_page.py", 'id="toca-live" style="margin-bottom:1rem"', 'id="toca-live" style="margin-bottom:2rem"'),
    ("svežina: regexdate brez zadetka ni več napaka", "tools/check_freshness.py", "return end_of_day(m.group(1)) if m else None", 'return end_of_day(m.group(1)) if m else end_of_day("2099-01-01")', "test_freshness.py"),
    ("svežina: regexdate bere napačno skupino", "tools/check_freshness.py", "end_of_day(m.group(1)) if m else None", "end_of_day(m.group(0)[-10:]) if m else None", "test_freshness.py"),
    ("workflow: git add z manjkajočo potjo", ".github/workflows/toca-tracker.yml", "git add toca/ || true", "git add toca/ nic-takega.csv || true", "test_workflow_git_add.py"),
    ("nebo.js: NOAA objekti (time_tag)", "nebo-nocoj/nebo.js", "else if (r && typeof r === 'object') { t = r.time_tag; v = r.kp; }", "else if (r && typeof r === 'object') { t = r.time; v = r.kp; }", "test_nebo.mjs"),
    ("nebo.js: okno Kp +24 h", "nebo-nocoj/nebo.js", "ts <= now + 24 * 3600e3 && (mx == null || k > mx)) mx = k;", "ts <= now + 48 * 3600e3 && (mx == null || k > mx)) mx = k;", "test_nebo.mjs"),
    ("dispatch: padalci brez force false", "worker.js", '"padalci-forecast.yml", { force: "false" })', '"padalci-forecast.yml")', "test_dispatch_force.py"),
    ("dispatch: zima brez force false", "worker.js", '"zima-forecast.yml", { force: "false" })', '"zima-forecast.yml")', "test_dispatch_force.py"),
    ("zima vrata: UTC namesto lokalnega datuma", "tools/zima_gate.py", "gen_local.date() == now.astimezone(TZ).date()", "generated.date() == now.date()", "test_zima_gate.py"),
    ("zima vrata: današnja osvežitev ne preskoči", "tools/zima_gate.py", 'return False, f"podatki so bili danes', 'return True, f"podatki so bili danes', "test_zima_gate.py"),
    ("zima svežina: meja 30 h", "tools/zima_gate.py", "if age_h > max_h:", "if age_h > max_h + 24:", "test_zima_gate.py"),
    ("zima: Open-Meteo brez ponovnih poskusov", "tools/winter_engine.py", "OM_RETRY_DELAYS_S = (5, 15, 45)", "OM_RETRY_DELAYS_S = ()", "test_zima_gate.py"),
    ("zima: main ne uporablja ponovnih poskusov", "tools/winter_engine.py", "om = fetch_open_meteo_retry()", "om = fetch_open_meteo()", "test_zima_gate.py"),
    ("zima workflow: zadnji korak ni require-fresh", ".github/workflows/zima-forecast.yml", "run: python3 tools/zima_gate.py require-fresh 30", "run: python3 tools/zima_gate.py check", "test_zima_gate.py"),
    ("FWI razred (app.js)", "app.js", "if(v<5.2)return{label:'Nizka'", "if(v<5.3)return{label:'Nizka'"),
    ("FWI razred (gasilec.js)", "meteogasilec/gasilec.js", "if (v < 11.2) return { label: 'Zmerna'", "if (v < 11.3) return { label: 'Zmerna'"),
    ("FWI razred (Python)", "tools/gasilec_model.py", '("Zelo visoka", "#ef4444", 21.3, 38.0)', '("Zelo visoka", "#ef4444", 21.3, 39.0)'),
    ("FWI formula (app.js): DC", "app.js", "0.36*(T+2.8)+Lf", "0.36*(T+2.9)+Lf"),
    ("vodostaj: približni prag (app.js)", "app.js", "const _RIVER_THRESHOLDS={normal:30,raised:80", "const _RIVER_THRESHOLDS={normal:30,raised:81"),
    ("vodostaj: približni prag (Python)", "tools/generate_vodostaj_page.py", 'THRESHOLDS = {"raised": 80', 'THRESHOLDS = {"raised": 81'),
    ("poledica: sevalni primanjkljaj (Python)", "tools/winter_engine.py", "GROUND_OFFSET_MAX_C = 3.0", "GROUND_OFFSET_MAX_C = 2.9"),
    ("poledica: sevalni primanjkljaj (JS na strani)", "crnivec-site/index.html", "var off = 3.0;", "var off = 2.9;"),
    ("poledica: prag rosišča (Python)", "tools/winter_engine.py", "near_saturated = d is not None and d >= g - 1.0", "near_saturated = d is not None and d >= g - 1.1"),
    ("vozišče: padavine 3 h (Python)", "tools/generate_crnivec_page.py", '(precip_3h or 0) >= 0.2:', '(precip_3h or 0) >= 0.3:'),
    ("vozišče: padavine 3 h (JS na strani)", "crnivec-site/index.html", '(p3 || 0) >= 0.2', '(p3 || 0) >= 0.3'),
    ("izzvenevanje popravka (Python)", "tools/generate_crnivec_page.py", "NEXT_BIAS_HOURS = 6\n", "NEXT_BIAS_HOURS = 5\n"),
    ("meja sneženja: odmik (Python)", "tools/winter_engine.py", "SNOW_LEVEL_OFFSET_M = 250", "SNOW_LEVEL_OFFSET_M = 260"),
    ("FNV-1a: praštevilo (JS na strani)", "crnivec-site/index.html", "0x01000193", "0x01000194"),
    ("zbor: zaklep po IP (10 poskusov)", "worker.js", "const ZB_FAIL_MAX = 10;", "const ZB_FAIL_MAX = 11;", "test_zbor.mjs"),
    ("zbor: brez skrivnosti ni več zaprto", "worker.js", 'if (!zbGeslo) return _json({ error: "Geslo zbora še ni nastavljeno na strežniku" }, 503);', 'if (false) return _json({ error: "Geslo zbora še ni nastavljeno na strežniku" }, 503);', "test_zbor.mjs"),
    ("zbor: preverjanje gesla ne primerja", "worker.js", 'if (_safeEq(zbAuth, "Bearer " + zbGeslo)) { if (fails)', 'if (zbAuth.startsWith("Bearer ")) { if (fails)', "test_zbor.mjs"),
    ("zbor: zgornja meja minut", "worker.js", "minute >= 1 && minute <= 240", "minute >= 1 && minute <= 241", "test_zbor.mjs"),
    ("zbor: brisanje odstrani zapis", "worker.js", 'const rest = all.filter(i => i.id !== id);\n          if (!id || rest.length === all.length) return _json({ error: "Zapisa ni" }, 404);', 'const rest = all.filter(i => i.id === id);\n          if (!id || rest.length === all.length) return _json({ error: "Zapisa ni" }, 404);', "test_zbor.mjs"),
    ("zbor: brisanje termina", "worker.js", 'const rest = all.filter(i => i.id !== id);\n          if (!id || rest.length === all.length) return _json({ error: "Termina ni" }, 404);', 'const rest = all.filter(i => i.id === id);\n          if (!id || rest.length === all.length) return _json({ error: "Termina ni" }, 404);', "test_zbor.mjs"),
    ("zbor: termin ne more biti v preteklosti", "worker.js", "if (datum < _ljDatum()) return", "if (false) return", "test_zbor.mjs"),
    ("zbor: ura termina (zgornja meja)", "worker.js", "^([01]\\d|2[0-3]):[0-5]\\d$/.test(ura)", "^([01]\\d|2[0-4]):[0-5]\\d$/.test(ura)", "test_zbor.mjs"),
    ("zbor: pretekli termini se odrežejo", "worker.js", "const meja = new Date(Date.now() - 14 * 86400000)", "const meja = new Date(Date.now() - 140 * 86400000)", "test_zbor.mjs"),
    ("zbor: termin brez podvojitve", "worker.js", "i.datum === datum && i.dogodek === body.dogodek && i.ura === ura)) return _json({ ok: true });", "i.datum === datum && i.dogodek === body.dogodek && i.ura === ura && false)) return _json({ ok: true });", "test_zbor.mjs"),
    ("zbor: današnji termin še šteje (stran)", "reciskipobi/index.html", "return dog.filter(function(d){return d.datum>=danes;})", "return dog.filter(function(d){return d.datum>danes;})", "test_zbor.mjs"),
    ("zbor: kazen v pivih, sklanjatev (stran)", "reciskipobi/index.html", '(m>=2&&m<=4)?"piva":"pivov"', '(m>=2&&m<=3)?"piva":"pivov"', "test_zbor.mjs"),
    ("zbor: pol piva (stran)", "reciskipobi/index.html", 'if(c===50)return "pol"+NBSP+"piva";', 'if(c===50)return "0,5"+NBSP+"piva";', "test_zbor.mjs"),
    ("zbor: jutri (stran)","reciskipobi/index.html", 'n===1?"jutri":"čez "', 'n===1?"danes":"čez "', "test_zbor.mjs"),
    ("zbor: pohvala ne more biti plačana", "worker.js", 'if (!set.has(i.id) || i.tip === "pravocasen") continue;', 'if (!set.has(i.id)) continue;', "test_zbor.mjs"),
    ("zbor: plačilo največ 50 id-jev", "worker.js", "ids.length > 50", "ids.length > 51", "test_zbor.mjs"),
    ("zbor: pohvala ima svoj tip", "worker.js", 'if (pravocasen) { entry.tip = "pravocasen"; entry.zakaj = ""; }', 'if (pravocasen) { entry.zakaj = ""; }', "test_zbor.mjs"),
    ("zbor: pohvala brez minut", "worker.js", "const minute = (izostal || pravocasen) ? 0", "const minute = (izostal) ? 0", "test_zbor.mjs"),
    ("zbor: cenik kazni (stran)", "reciskipobi/index.html", "var CENIK_C=[50,100,200,300,500];", "var CENIK_C=[50,100,200,300,600];", "test_zbor.mjs"),
    ("zbor: serija pravočasnosti (stran)", "reciskipobi/index.html", 'for(var i=0;i<ds.length&&a.d[ds[i]]==="p";i++)n++;', 'for(var i=0;i<ds.length;i++)n++;', "test_zbor.mjs"),
    ("zbor: tedni od ponedeljka (stran)", "reciskipobi/index.html", "x.setDate(x.getDate()-((x.getDay()+6)%7));", "x.setDate(x.getDate()-x.getDay());", "test_zbor.mjs"),
    ("napovej: toleranca (worker)", "worker.js", "const NAPOVEJ_TOL_T = 5;", "const NAPOVEJ_TOL_T = 6;"),
    ("napovej: toleranca (napovej.js)", "napovej/napovej.js", "var TOL_T = 5;", "var TOL_T = 6;"),
    ("push vnaprej: meje pragov (worker)", "worker.js", "const FC_THR_LIMITS = { wind: [10, 200]", "const FC_THR_LIMITS = { wind: [10, 201]"),
    ("push vnaprej: meje pragov (app.js)", "app.js", "const FC_THR_LIMITS={wind:[10,200]", "const FC_THR_LIMITS={wind:[10,199]"),
    ("igra Črnivec: najkrajši čas (worker)", "worker.js", "const CRN_IGRA_MIN_S = 130;", "const CRN_IGRA_MIN_S = 30;"),
    ("Termika: dolžina koridorja (worker)", "worker.js", "celje: 44.57", "celje: 44.0"),
    ("opažanja gob: količine (worker)", "worker.js", 'const KOLICINE = ["posamezno", "nekaj", "obilo", "nic"]; // "nic" = iskal sem, a nisem našel (negativen podatek)', 'const KOLICINE = ["posamezno", "nekaj", "obilo", "nic", "veliko"]; // "nic" = iskal sem, a nisem našel (negativen podatek)'),
    ("gobarski prag (JS na strani)", "gobarska-napoved/index.html", 'if(p>=75)return"Odlično"', 'if(p>=76)return"Odlično"'),
    ("nevihtna karta: stopnja (app.js)", "app.js", "if(s>=60)return'Ekstremno'", "if(s>=61)return'Ekstremno'"),
    ("nevihtna karta: mesto (app.js)", "app.js", "const SLO_CITIES=[\n  {n:'Ljubljana',la:46.056", "const SLO_CITIES=[\n  {n:'Ljubljana',la:46.057"),
    ("nevihtna karta: stopnja (Python)", "tools/generate_storm_map.py", "    if s >= 40:\n        return \"VISOKO\"", "    if s >= 41:\n        return \"VISOKO\""),
    ("smeri vetra (worker)", "worker.js", 'const d = ["S", "SSV",', 'const d = ["S", "SNV",'),
    ("smeri vetra (gasilec.js)", "meteogasilec/gasilec.js", "'S', 'SSV', 'SV'", "'S', 'SNV', 'SV'"),
    ("ocena dneva Termika (Python)", "tools/generate_igra_page.py", "elif dvig < 1.0:", "elif dvig < 1.1:"),
    ("ocena dneva Termika (igra.js)", "igra/igra.js", "if (climb < 1.0) return { title: 'Šibek dan'", "if (climb < 1.1) return { title: 'Šibek dan'"),
    ("hmelj: stopnja (app.js)", "app.js", "{min:150, max:400,", "{min:150, max:410,"),
    ("bolezni: oznaka (Python)", "tools/generate_agrometeo_page.py", 'return "nizka" if pct < 30', 'return "nizka" if pct < 31'),
    ("starost meritve DRSI (worker)", "worker.js", "/ 60000 <= 40) ? st : null", "/ 60000 <= 41) ? st : null"),
    ("prag sunkov (worker)", "worker.js", "CRN_SUNKI_KMH = 70", "CRN_SUNKI_KMH = 71"),
    ("značka: konstanta (worker)", "worker.js", "const SNOW_OFFSET = 250, SNOW_HALFWIDTH = 100;", "const SNOW_OFFSET = 260, SNOW_HALFWIDTH = 100;"),
    ("značka: cona (worker)", "worker.js", 'else if (tempC != null && tempC > 5) {\n              // Ob megli', 'else if (tempC != null && tempC > 6) {\n              // Ob megli'),
    ("prag mokrega dne (napovej.js)", "napovej/napovej.js", "var MOKER_MM = 0.2;", "var MOKER_MM = 0.3;"),
    # ── časovna vrata kart (test_gates.py) ────────────────────────────────────
    ("vrata: konec okna (nevihtna)", "tools/storm_map_gate.py", "WINDOW_END = 8 ", "WINDOW_END = 9 ", "test_gates.py"),
    ("vrata: pozni tek odstranjen (nevihtna)", "tools/storm_map_gate.py", "if WINDOW_END <= now.hour < LATE_END:", "if False:", "test_gates.py"),
    ("vrata: pozni tek brez zgornje meje (padavinska)", "tools/precip_map_gate.py", "LATE_END = 20", "LATE_END = 24", "test_gates.py"),
    ("vrata: okno pred meritvijo ARSO (padavinska)", "tools/precip_map_gate.py", "WINDOW_START = 7 ", "WINDOW_START = 6 ", "test_gates.py"),
    # ── zastareli vhodi (test_stale_inputs.py) ────────────────────────────────
    ("zastareli vhod: zgodba po lead", "tools/generate_story_card.py", 'if d.get("date") == date_iso), None)', 'if d.get("lead") == 1), None)', "test_stale_inputs.py"),
    ("zastareli vhod: članek po lead", "tools/generate_daily_post.py", 'if d.get("date") == tomorrow), None)', 'if d.get("lead") == 1), None)', "test_stale_inputs.py"),
    ("zastareli vhod: gasilska karta brez datuma", "tools/generate_gasilec_page.py", 'storm.get("date") != TODAY.isoformat()', 'False', "test_stale_inputs.py"),
    ("zastareli vhod: povzetek po lead", "tools/send_morning_digest.py", 'if d.get("date") == today), None)', 'if d.get("lead") == 1), None)', "test_stale_inputs.py"),
    ("zastareli vhod: povzetek pending brez datuma", "tools/send_morning_digest.py", 'if e.get("target_date") == today and', 'if True and', "test_stale_inputs.py"),
    # ── preverjanje karte proti strelam (test_storm_verify.py) ────────────────
    ("preverjanje: pokritost", "tools/verify_storm_map.py", "MIN_COVERAGE = 0.90", "MIN_COVERAGE = 0.30", "test_storm_verify.py"),
    ("preverjanje: začetek zapisa pokritosti", "tools/verify_storm_map.py", "since > od + 600000", "False", "test_storm_verify.py"),
    ("preverjanje: kontingenca (zadetek)", "tools/verify_storm_map.py", 'key = "a" if (score >= t and obs) else', 'key = "a" if (score > t and obs) else', "test_storm_verify.py"),
    ("preverjanje: stopnja ZMERNO", "tools/verify_storm_map.py", "    if s >= 22:\n        return \"ZMERNO\"", "    if s >= 23:\n        return \"ZMERNO\"", "test_storm_verify.py"),
    ("preverjanje: SQL celice (izhodišče mreže)", "worker.js", "(lat - 45.45) / 0.18", "(lat - 45.40) / 0.18", "test_storm_verify.py"),
    # ── LightningLogger (test_lightning_logger.py) ────────────────────────────
    ("strele: zombi prag", "worker.js", "const LTG_STALE_MS = 180000;", "const LTG_STALE_MS = 9999999;", "test_lightning_logger.py"),
    ("strele: odpiranje se nikoli ne zamenja", "worker.js", "const LTG_CONNECT_TIMEOUT_MS = 20000;", "const LTG_CONNECT_TIMEOUT_MS = 99999999;", "test_lightning_logger.py"),
    ("strele: alarm ob prekinitvi", "worker.js", "const dropped = () => { if (this.ws === ws) { this.ws = null; this._scheduleReconnect(LTG_RECONNECT_MS); } };", "const dropped = () => { if (this.ws === ws) { this.ws = null; } };", "test_lightning_logger.py"),
    ("strele: stara vtičnica se ne zapre", "worker.js", "try { this.ws.close(); } catch (_) {}\n      this.ws = null;", "this.ws = null;", "test_lightning_logger.py"),
    ("strele: stari close pobriše novo vtičnico", "worker.js", "const dropped = () => { if (this.ws === ws) {", "const dropped = () => { if (true) {", "test_lightning_logger.py"),
    # ── varuh svežine / zdravje workerja (test_freshness.py) ──────────────────
    ("svežina: seznam bere prvi zapis", "tools/check_freshness.py", 'end_of_day(data[0][param])', 'end_of_day(data[-1][param])', "test_freshness.py"),
    ("svežina: csvcol bere zadnjo vrstico", "tools/check_freshness.py", 'v = rows[-1][param].strip()', 'v = rows[0][param].strip()', "test_freshness.py"),
    ("svežina: napaka iz osvezeno.json se ne izpiše", "tools/check_freshness.py", 'note = failure_note(path, t) if stale and mode == "ts" else None', 'note = None', "test_freshness.py"),
    ("svežina: stara napaka se izpiše", "tools/check_freshness.py", "    if t <= last_ok:\n        return None", "    if False:\n        return None", "test_freshness.py"),
    ("ARSO sneg: neuspel tek premakne generated_at", "tools/refresh_arso_sneg.py", 'data["zadnji_poskus"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")', 'data["zadnji_poskus"] = data["generated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")', "test_freshness.py"),
    ("dogodek v živo: pozimi spet 0 °C", "app.js", "return(month===11||month<=1)?-10:0;", "return 0;", "test_live_event.py"),
    ("dogodek v živo: zima brez decembra", "app.js", "return(month===11||month<=1)?-10:0;", "return(month<=1)?-10:0;", "test_live_event.py"),
    ("povezave: blokator po podnizu", "tools/check_links.py", 'host == h or host.endswith("." + h)', "h in host", "test_check_links.py"),
    ("povezave: blokator ne gre med mrtve", "tools/check_links.py", "and not bot_blocker(u)}", "}", "test_check_links.py"),
    ("dogodek v živo: meja se ne uporabi", "app.js", "frostNow=m.temp<=frostLim,", "frostNow=m.temp<=0,", "test_live_event.py"),
    ("ARSO sneg: brez ponovnega poskusa", "tools/refresh_arso_sneg.py", "        if st == 200 and text:\n            break", "        break", "test_freshness.py"),
    ("svežina: csvcol loči datum od ISO časa", "tools/check_freshness.py", 'return end_of_day(v) if len(v) == 10 else parse_ts(v)', 'return end_of_day(v[:10])', "test_freshness.py"),
    ("svežina: prag starosti", "tools/check_freshness.py", '"stale" if age > max_h else "ok"', '"stale" if age > max_h * 100 else "ok"', "test_freshness.py"),
    ("zdravje: čakanje na prvi tek", "worker.js", "const waiting = !rec && since != null && (now - since) / 60000 <= maxMin;", "const waiting = false;", "test_freshness.py"),
    ("zdravje: zapis prvega časa", "worker.js", 'if (!(await kv.get("cron:health:_since"))) await kv.put("cron:health:_since", String(t0));', "", "test_freshness.py"),
    # ── posnetek rr24h (test_precip_snapshot.py) ──────────────────────────────
    ("rr24h: neberljivo število ni postaja", "worker.js", "if (!isFinite(mm)) continue;", "", "test_precip_snapshot.py"),
    # ── dolinski profil (test_valley_profile.py) ──────────────────────────────
    ("profil: prag inverzije", "app.js", "if(lapse>0){kind='inversion'", "if(lapse>0.5){kind='inversion'", "test_valley_profile.py"),
    ("profil: prag običajnega gradienta", "app.js", "else if(lapse>-0.9){kind='normal'", "else if(lapse>-1.2){kind='normal'", "test_valley_profile.py"),
    # ── napoved ur zasidrana na meritev (test_anchor.py) ──────────────────────
    ("sidro: izzvenevanje", "app.js", "const w=Math.max(0,1-(h.t.getTime()-nowMs)/(ANCHOR_HOURS*3600000));", "const w=1;", "test_anchor.py"),
    ("sidro: omejitev popravka", "app.js", "Math.max(-ANCHOR_MAX_C,Math.min(ANCHOR_MAX_C,obsT-modelNow))", "obsT-modelNow", "test_anchor.py"),
    ("sidro: starost meritve", "app.js", "!(obsAgeMin<=ANCHOR_MAX_AGE_MIN)", "false", "test_anchor.py"),
    ("sidro: interpolacija modela", "app.js", "modelNow+=(nx.temp-modelNow)*(nowMs-ti)/(tn-ti);", "", "test_anchor.py"),
    # ── zasebnost (test_privacy.py) ───────────────────────────────────────────
    ("zasebnost: worker /ecowitt-current", "worker.js", "if (ewData && ewData.data) delete ewData.data.indoor;", "", "test_privacy.py"),
    ("zasebnost: worker /varpolje-current", "worker.js", "          delete vpData.indoor;\n", "", "test_privacy.py"),
    ("zasebnost: kartica zgodbe", "tools/generate_story_card.py", 'payload.pop("indoor", None)', "pass", "test_privacy.py"),
    ("zasebnost: dnevni članek", "tools/generate_daily_post.py", 'current["data"].pop("indoor", None)', "pass", "test_privacy.py"),
    ("zasebnost: zmrzal", "tools/calculate_frost_risk.py", 'current["data"].pop("indoor", None)', "pass", "test_privacy.py"),
    ("zasebnost: korenska kopija članka", "generate_daily_post.py", 'current["data"].pop("indoor", None)', "pass", "test_privacy.py"),
    # ── varovalke javnih vnosov in zimski cevovod (29. 10. 2026) ──────────────
    ("push: dovoljeni naslovi [29.10.]", "worker.js", 'return u.protocol === "https:" && !u.port && PUSH_HOST_OK.some(r => r.test(u.hostname));', 'return u.protocol === "https:";', "test_worker_abuse.mjs"),
    ("push: omejitev prijav [29.10.]", "worker.js", '"push_sub_rl", 30, 3600', '"push_sub_rl", 3000, 3600', "test_worker_abuse.mjs"),
    ("push: telo ni objekt [29.10.]", "worker.js", 'if (!body || typeof body !== "object") return pj({ error: "Napačni podatki" }, 400);', "", "test_worker_abuse.mjs"),
    ("365-0 štetje: omejitev po IP [8.11.]", "worker.js", '"g365_rl", 120, 3600', '"g365_rl", 120000, 3600', "test_g365_stat.mjs"),
    ("365-0 štetje: preverjanje teme [8.11.]", "worker.js", '(!mystery && !G365_CHASES.includes(chase))) {', '(!mystery && false)) {', "test_g365_stat.mjs"),
    ("365-0 štetje: točke uganke [8.11.]", "worker.js", "if (Number.isInteger(pts) && pts >= 0 && pts <= 4)", "if (true)", "test_g365_stat.mjs"),
    ("365-0 štetje: preverjanje ocene [8.11.]", "worker.js", 'if (G365_GRADES.includes(body.grade))', 'if (body.grade)', "test_g365_stat.mjs"),
    ("sneg: omejitev poročil po IP [18.11.]", "worker.js", '"sneg_porocilo_rl", 30, 3600', '"sneg_porocilo_rl", 30000, 3600', "test_sneg.mjs"),
    ("sneg: ista celica enkrat na 2 uri [18.11.]", "worker.js", "if (await kv.get(cellKey)) return _sj(", "if (false) return _sj(", "test_sneg.mjs"),
    ("sneg: najmanj poročil za sodbo [18.11.]", "worker.js", "const SNEG_MIN_N = 3;", "const SNEG_MIN_N = 2;", "test_sneg.mjs"),
    ("sneg: delež soglasja za sodbo [18.11.]", "worker.js", "const SNEG_MIN_SHARE = 0.6;", "const SNEG_MIN_SHARE = 0.5;", "test_sneg.mjs"),
    ("ugibalnik: en ugib na igralca [18.11.]", "worker.js", 'if (ex) return _sj({ error: "Že si ugibal.", datum: ex.datum }, 409);', "", "test_sneg.mjs"),
    ("ugibalnik: obseg datuma [18.11.]", "worker.js", "if (datum < _danesLj() || datum >", "if (false || datum >", "test_sneg.mjs"),
    ("ugibalnik: ugib na dan snega se ne šteje [18.11.]", "zima/sneg-ugibalnik/ugibalnik.js", "return ljDate(g[2]) < resolved;", "return ljDate(g[2]) <= resolved;", "test_sneg.mjs"),
    ("MTR sneg: shrink po Brierju preslikave na sneg [25.11.]", "tools/train_sneg_mos.py", "tot / n < best_b - 1e-9", "tot / n > best_b - 1e-9", "test_sneg_mos.py"),
    ("ugibalnik: izenačenje po času oddaje [18.11.]", "zima/sneg-ugibalnik/ugibalnik.js", "a.razlika - b.razlika || (a.ts", "b.razlika - a.razlika || (a.ts", "test_sneg.mjs"),
    ("drva: način B (energija v prm) [18.11.]", "zima/poraba-drv/drva.js", "return area * q / eff * (hdd / refTotal) / kwhPrm;", "return area * q * eff * (hdd / refTotal) / kwhPrm;", "test_drva.mjs"),
    ("drva: način A (stalni del) [18.11.]", "zima/poraba-drv/drva.js", "return lastPrm * (fixed * (frac == null ? 1 : frac) + (1 - fixed) * hdd / baseTotal);", "return lastPrm * (fixed + (1 - fixed) * hdd / baseTotal);", "test_drva.mjs"),
    ("drva: preostanek sezone [18.11.]", "zima/poraba-drv/drva.js", "return Math.max(0, total - curve[idx - 1]);", "return Math.max(0, total - curve[idx]);", "test_drva.mjs"),
    ("prireditev: prag padavin strogo pod [18.11.]", "vreme-za-prireditev/prireditev.js", "return d.p < c.rain &&", "return d.p <= c.rain &&", "test_prireditev.mjs"),
    ("prireditev: okno ±w [18.11.]", "vreme-za-prireditev/prireditev.js", "for (var o = -w; o <= w; o++) {", "for (var o = -w; o < w; o++) {", "test_prireditev.mjs"),
    ("prireditev: manjkajoč podatek [18.11.]", "vreme-za-prireditev/prireditev.js", "if (data.t[i] == null || data.n[i]", "if (data.n[i]", "test_prireditev.mjs"),
    ("advent: januar je po sezoni [18.11.]", "adventni-koledar/advent.js", "if (dt.m === 1) return 24;", "if (dt.m === 1) return 0;", "test_advent.mjs"),
    ("advent: 24. 12. odpre zadnja vrata [18.11.]", "adventni-koledar/advent.js", "return Math.min(24, dt.d);", "return Math.min(23, dt.d);", "test_advent.mjs"),
    ("rojstni: manjkajoče polje odpade [18.11.]", "rojstnodnevno-vreme/rojstni.js", "if (data.t[i] == null || data.n[i] == null || data.p[i] == null) continue;", "if (data.t[i] == null) continue;", "test_rojstni.mjs"),
    ("rojstni: najhladneje je najnižja [18.11.]", "rojstnodnevno-vreme/rojstni.js", "if (rows[j].n < cold.n) cold = rows[j];", "if (rows[j].n > cold.n) cold = rows[j];", "test_rojstni.mjs"),
    ("zgrešitve: mesec z dovolj dnevi [18.11.]", "tools/generate_zgresitve_page.py", "if len(rows) >= MIN_DAYS:", "if len(rows) >= 1:", "test_zgresitve.py"),
    ("zgrešitve: največja napaka najprej [18.11.]", "tools/generate_zgresitve_page.py", "key=lambda r: (-r[0][0], r[1]))[:TOP]", "key=lambda r: (r[0][0], r[1]))[:TOP]", "test_zgresitve.py"),
    ("wrapped: zmrzal ≤ 0 [18.11.]", "tools/generate_wrapped_page.py", "frost=sum(1 for _, x in lows if x <= 0)", "frost=sum(1 for _, x in lows if x < 0)", "test_wrapped.py"),
    ("nebo: prag Kp 7 [18.11.]", "nebo-nocoj/nebo.js", "var KP_LIMIT = 7, KP_EDGE = 6;", "var KP_LIMIT = 6, KP_EDGE = 5;", "test_nebo.mjs"),
    ("nebo: oblačno od 70 % [18.11.]", "nebo-nocoj/nebo.js", "if (c < 70) return", "if (c < 80) return", "test_nebo.mjs"),
    ("nebo: sij brez Kp ne trdi možnosti [18.11.]", "nebo-nocoj/nebo.js", "var go = (k.lvl === 'go') && c.lvl !== 'no';", "var go = (k.lvl === 'go' || k.lvl === 'edge') && c.lvl !== 'no';", "test_nebo.mjs"),
    ("nebo: luna moti nad 50 % [18.11.]", "nebo-nocoj/nebo.js", "bad: m > 0.5", "bad: m > 0.9", "test_nebo.mjs"),
    ("elektrarna: PR množi energijo [18.11.]", "sonce-elektrarna/elektrarna.js", "days[d].kwh += Math.max(0, gti[i]) / 1000 * kwp * pr;", "days[d].kwh += Math.max(0, gti[i]) / 1000 * kwp;", "test_elektrarna.mjs"),
    ("elektrarna: negativno sevanje je 0 [18.11.]", "sonce-elektrarna/elektrarna.js", "else days[d].kwh += Math.max(0, gti[i])", "else days[d].kwh += (gti[i])", "test_elektrarna.mjs"),
    ("elektrarna: manjkajoča ura označi dan [18.11.]", "sonce-elektrarna/elektrarna.js", "if (gti[i] == null) days[d].missing++;", "if (gti[i] == null) days[d].missing += 0;", "test_elektrarna.mjs"),
    ("elektrarna: zgornja meja kWp [18.11.]", "sonce-elektrarna/elektrarna.js", "clamp(num(o.kwp, DEF.kwp), 0.1, 1000)", "clamp(num(o.kwp, DEF.kwp), 0.1, 100000)", "test_elektrarna.mjs"),
    ("zig: padavine pod 0,2 mm so brez [18.11.]", "vreme-na-fotografiji/zig.js", "(d.p >= 0.2 ?", "(d.p > 0 ?", "test_zig.mjs"),
    ("zig: manjkajoč dan brez žiga [18.11.]", "vreme-na-fotografiji/zig.js", "data.t[i] == null || data.n[i] == null || data.p[i] == null) return null;", "data.t[i] == null) return null;", "test_zig.mjs"),
    ("prireditev: izenačenje po bližini [18.11.]", "vreme-za-prireditev/prireditev.js", "b.p - a.p || Math.abs(a.off) - Math.abs(b.off);", "b.p - a.p || Math.abs(b.off) - Math.abs(a.off);", "test_prireditev.mjs"),
    ("tedenski: prag odstopanja temperature [18.11.]", "tools/generate_dolina_v_tednu.py", "elif anom is not None and abs(anom) >= 2:", "elif anom is not None and abs(anom) >= 4:", "test_dolina_v_tednu.py"),
    ("tedenski: prag mokrega tedna [18.11.]", "tools/generate_dolina_v_tednu.py", "rain >= 20 and rain >= 2 * r_norm", "rain >= 30 and rain >= 2 * r_norm", "test_dolina_v_tednu.py"),
    ("tedenski: najmanj dni meritev [18.11.]", "tools/generate_dolina_v_tednu.py", "MIN_DAYS = 6 ", "MIN_DAYS = 7 ", "test_dolina_v_tednu.py"),
    ("tedenski: najmanj prejšnjih let [18.11.]", "tools/generate_dolina_v_tednu.py", "MIN_PRIOR_YEARS = 3\n", "MIN_PRIOR_YEARS = 2\n", "test_dolina_v_tednu.py"),
    ("tedenski: prag zmrzali [18.11.]", "tools/generate_dolina_v_tednu.py", "elif frost >= 4:", "elif frost >= 5:", "test_dolina_v_tednu.py"),
    ("tedenski: omejitev prijav po IP [18.11.]", "worker.js", '"tedenski_rl", 5, 3600', '"tedenski_rl", 5000, 3600', "test_tedenski.mjs"),
    ("tedenski: povezava za odjavo obvezna [18.11.]", "worker.js", '|| !html.includes("{{ODJAVA}}"))', ')', "test_tedenski.mjs"),
    ("tedenski: en teden samo enkrat [18.11.]", "worker.js", "if (kv && !body.force && await kv.get(key))", "if (false)", "test_tedenski.mjs"),
    ("tedenski: samo potrjeni prejmejo [18.11.]", "worker.js", "const confirmed = await _rd(CONF);\n          if (!confirmed.length) return _js({ ok: true, sent: 0 });", "const confirmed = (await _rd(CONF)).concat(await _rd(PEND));\n          if (!confirmed.length) return _js({ ok: true, sent: 0 });", "test_tedenski.mjs"),
    ("drva: indeks dneva po novem letu [18.11.]", "zima/poraba-drv/drva.js", "Date.UTC(y - 1, 9, 1)) / 86400000);", "Date.UTC(y, 9, 1)) / 86400000);", "test_drva.mjs"),
    ("napovej: omejitev po IP [29.10.]", "worker.js", '"napovej_vnos_rl", 10, 86400', '"napovej_vnos_rl", 10000, 86400', "test_worker_abuse.mjs"),
    ("igra: omejitev po IP [29.10.]", "worker.js", '"igra_rez_rl", 60, 3600', '"igra_rez_rl", 6000, 3600', "test_worker_abuse.mjs"),
    ("igra: zgornja meja slovarja [29.10.]", "worker.js", "obstojeci = _capPlayers(obstojeci, 1000, (a, b) => b.km - a.km);", "", "test_worker_abuse.mjs"),
    ("črnivec igra: omejitev po IP [29.10.]", "worker.js", '"crn_igra_rl", 60, 3600', '"crn_igra_rl", 6000, 3600', "test_worker_abuse.mjs"),
    ("komentarji: omejitev po IP [29.10.]", "worker.js", '"blog_comment_rl", 15, 3600', '"blog_comment_rl", 1500, 3600', "test_worker_abuse.mjs"),
    ("opažanja vremena: omejitev po IP [29.10.]", "worker.js", '"obs_rl", 10, 3600', '"obs_rl", 1000, 3600', "test_worker_abuse.mjs"),
    ("snežna karta: ura brez podatkov [29.10.]", "zima/snezna-karta/karta.js", "if(!arr.some(function(x){ return x!=null; })){", "if(false){", "test_snezna_karta.mjs"),
    ("točnost: zanesljivost razlike [29.10.]", "tools/generate_tocnost_page.py", "reliable = st.mean(diff) - 1.96 * se > 0", "reliable = True", "test_tocnost_answer.py"),
    ("točnost: stalna pristranskost [29.10.]", "tools/generate_tocnost_page.py", "if m >= 2 and abs(b) >= 0.8 * m:", "if False:", "test_tocnost_answer.py"),
    ("točnost: najmanj skupnih dni [29.10.]", "tools/generate_tocnost_page.py", "if len(days_all) < 10 or len(keys) < 2:", "if False:", "test_tocnost_answer.py"),
    ("llms-full: brez praznih vnosov [29.10.]", "tools/generate_llms_full.py", "    if not paras and not desc:\n        return None", "    pass", "test_llms_full.py"),
    ("zimski scenarij: topla plast žleda [29.10.]", "tools/winter_engine.py", "FREEZING_RAIN_WARM_MIN_C = 0.5 ", "FREEZING_RAIN_WARM_MIN_C = 3.0 ", "test_winter_scenario.py"),
    ("zimski scenarij: mraz pri tleh [29.10.]", "tools/winter_engine.py", "FREEZING_RAIN_T2M_MAX_C = 0.0 ", "FREEZING_RAIN_T2M_MAX_C = -5.0 ", "test_winter_scenario.py"),
    ("zimski scenarij: padavine žleda [29.10.]", "tools/winter_engine.py", "FREEZING_RAIN_PRECIP_MIN_MM = 0.1 ", "FREEZING_RAIN_PRECIP_MIN_MM = 1.0 ", "test_winter_scenario.py"),
    ("zimski scenarij: meja sneženja [29.10.]", "tools/winter_engine.py", "    effective = freezing_level_m - SNOW_LEVEL_OFFSET_M\n", "    effective = freezing_level_m + SNOW_LEVEL_OFFSET_M\n", "test_winter_scenario.py"),
    ("zimski scenarij: razmerje snega [29.10.]", "tools/winter_engine.py", "SNOW_RATIO_CM_PER_MM = 1", "SNOW_RATIO_CM_PER_MM = 0", "test_winter_scenario.py"),
    ("stratosfera: SSW samo pozimi [29.10.]", "tools/generate_stratosfera_page.py", "if winter and u < 0:", "if u < 0:", "test_atmos.py"),
    ("dnevne strani: veto vsote dežja [29.10.]", "tools/day_score_common.py", "def rain_pts(c, d, h0=8, h1=18, cap=3, sum_veto=0.5):", "def rain_pts(c, d, h0=8, h1=18, cap=3, sum_veto=5.0):", "test_day_pages.py"),
    ("zasebnost: članek z notranjo meritvijo [29.10.]", "blog/vroc-julijski-dan-v-zgornji-savinjski-dolini-kaj-pravijo-ste-0712.html", "<p>Sončno obsevanje", "<p>Notranji senzor kaže 25,1 °C. Sončno obsevanje", "test_privacy.py"),
    ("zasebnost: zapisan MAC postaje [22.12.]", "tools/update_history.py", 'os.environ.get("EW_MAC", "")', 'os.environ.get("EW_MAC", "%s")' % ":".join(["AA"] * 6), "test_privacy.py"),
    ("zasebnost: ecowitt-history [29.10.]", "worker.js", 'call_back: "outdoor.temperature,outdoor.humidity,wind.wind_speed,rainfall.daily,pressure.relative",', 'call_back: "outdoor.temperature,indoor.temperature,outdoor.humidity,wind.wind_speed,rainfall.daily,pressure.relative",', "test_privacy.py"),
    ("avtorizacija: podpis Paddle [30.10.]", "worker.js", "if (!_tsEqual(expected, sig.h1)) return _json({ error: \"Neveljaven podpis\" }, 401);", "", "test_worker_auth.mjs"),
    ("zimska opozorila: svežina po strani [29.10.]", "worker.js", "if (!page || !fresh(page)) continue;", "if (!page) continue;", "test_ocene.mjs"),
    ("meja sneženja: odmik od izoterme [25.11.]", "tools/winter_engine.py", "return max(0.0, freezing_level_m - SNOW_LEVEL_OFFSET_M)", "return max(0.0, freezing_level_m)", "test_zima_seo.py"),
    ("meja sneženja: 0 m kot »pri 0 m« [28.11.]", "tools/generate_zima_page.py", "if line_m is not None and line_m <= 0:\n        return \"v nižinah", "if line_m is not None and line_m < -9999:\n        return \"v nižinah", "test_zima_seo.py"),
    ("zima: dateModified iz časa podatkov [28.11.]", "tools/generate_zima_page.py", 'return seo.local_date_from_iso((data or {}).get("generated_at"))', 'return None', "test_zima_seo.py"),
    ("sitemap lastmod: ne le naprej [28.11.]", "tools/sitemap_lastmod.py", "if not dm or dm <= cur.group(1) or dm > today:", "if not dm or dm > today:", "test_sitemap_lastmod.py"),
    ("sitemap lastmod: prihodnost [28.11.]", "tools/sitemap_lastmod.py", "dm <= cur.group(1) or dm > today:", "dm <= cur.group(1):", "test_sitemap_lastmod.py"),
    ("meja sneženja: pas mešanega v tabeli krajev [25.11.]", "tools/generate_zima_page.py", "if e >= line_m + SNOW_MIX_HALF_M:", "if e >= line_m:", "test_zima_seo.py"),
    ("vreme v gorah: svežina snega na Golteh [25.11.]", "tools/generate_gore_page.py", "SNEG_MAX_AGE_H = 36", "SNEG_MAX_AGE_H = 3600", "test_zima_seo.py"),
    ("zimska opozorila: meja novega snega [29.10.]", "tools/generate_zima_page.py", "SNEG_CM_BANDS = (0.2, 1.0, 5.0)", "SNEG_CM_BANDS = (0.2, 1.0, 50.0)", "test_zima_alarm.py"),
    ("zimska opozorila: meja inverzije [29.10.]", "tools/generate_zima_page.py", "MEGLA_TOP_BANDS = (500, 900)", "MEGLA_TOP_BANDS = (500, 9000)", "test_zima_alarm.py"),
    ("zimska opozorila: vrhovi nad meglo [29.10.]", "tools/generate_zima_page.py", 'l["elevation_m"] >= 1000 and l["elevation_m"] > top]', 'l["elevation_m"] >= 1000]', "test_zima_alarm.py"),
    ("avtorizacija: ključ premium/data [30.10.]", "worker.js", "if (!syncKey || !_tsEqual(auth, `Bearer ${syncKey}`)) return _json({ error: \"Nedovoljeno\" }, 401);", "", "test_worker_auth.mjs"),
    ("avtorizacija: potek naročnine [30.10.]", "worker.js", "if (!sub?.expires || new Date(sub.expires) < new Date()) return null;", "if (!sub?.expires) return null;", "test_worker_auth.mjs"),
    ("avtorizacija: zaklep admin [30.10.]", "worker.js", "if (fails >= GALLERY_ADMIN_LOCKOUT_MAX) {", "if (false) {", "test_worker_auth.mjs"),
    ("avtorizacija: moderacija [30.10.]", "worker.js", "if (path === \"/nevihte/porocila/moderacija\" && request.method === \"POST\") {\n          if (!(await _npAdmin())) return _json({ error: \"Nepooblaščen dostop\" }, 401);", "if (path === \"/nevihte/porocila/moderacija\" && request.method === \"POST\") {", "test_worker_auth.mjs"),
    ("avtorizacija: push/send skrivnost [30.10.]", "worker.js", "if (!secret || !_safeEq(body.secret, secret)) return pj({ error: \"Nedovoljeno\" }, 401);", "", "test_worker_auth.mjs"),
    ("avtorizacija: gobe/alarm-notify [30.10.]", "worker.js", "if (!secret || !_safeEq(auth, `Bearer ${secret}`)) return j({ error: \"Nedovoljeno\" }, 401);", "", "test_worker_auth.mjs"),
    ("avtorizacija: premium/subscribers [30.10.]", "worker.js", "const auth = await _galleryAdminAuthed(request, env);\n          if (!auth.ok) return _json({ error: auth.error }, auth.status);\n          const cursor", "const cursor", "test_worker_auth.mjs"),
    ("lektura_scan: odstotek [30.10.]", "tools/lektura_scan.py", 'r"(?<![\\w.,])\\d+(?:,\\d+)?%"', 'r"(?<![\\w.,])\\d+(?:,\\d+)?%%"', "test_lektura_scan.py"),
    ("lektura_scan: izrez skript [30.10.]", "tools/lektura_scan.py", 'body = re.sub(r"<(script|style|svg|noscript|template|code|pre)\\b.*?</\\1>", " ", body, flags=re.S | re.I)', 'pass', "test_lektura_scan.py"),
    ("vrata pozebe: sezona [30.10.]", "tools/frost_gate.py", "SEASON_MONTHS = (3, 4, 5)", "SEASON_MONTHS = (3, 4, 5, 6)", "test_gates_daily.py"),
    ("vrata pozebe: popoldansko okno [30.10.]", "tools/frost_gate.py", '"afternoon": (14, 17)', '"afternoon": (14, 18)', "test_gates_daily.py"),
    ("vrata pozebe: stanje po terminu [30.10.]", "tools/frost_gate.py", "if state.get(slot, {}).get(\"lastRun\") == today and not force:", "if state.get(\"lastRun\") == today and not force:", "test_gates_daily.py"),
    ("vrata igre: konec okna [30.10.]", "tools/igra_gate.py", "WINDOW_END = 12 ", "WINDOW_END = 13 ", "test_gates_daily.py"),
    ("vrata igre: začetek okna [30.10.]", "tools/igra_gate.py", "WINDOW_START = 5 ", "WINDOW_START = 4 ", "test_gates_daily.py"),
    ("vrata povzetka: konec okna [30.10.]", "tools/digest_gate.py", "WINDOW_END = 18 ", "WINDOW_END = 19 ", "test_gates_daily.py"),
    ("vrata povzetka: že poslan [30.10.]", "tools/digest_gate.py", 'if state.get("lastSent") == today and not force:', 'if False:', "test_gates_daily.py"),
    ("vrata zgodovine: era5 ni meritev [30.10.]", "tools/update_history_gate.py", '.get("src") == "station":', '.get("src") in ("station", "era5"):', "test_gates_daily.py"),
    ("hub Na kratko: povprečne padavine [29.10.]", "tools/seo_smart_routine.py", 'f"{num(avg_ann_prec, 0)} mm padavin na leto; dni z mrazom', 'f"{num(avg_ann_prec, 1)} mm padavin na leto; dni z mrazom', "test_hub_kratko.py"),
    ("hub Na kratko: najbolj suho leto [29.10.]", "tools/seo_smart_routine.py", "najbolj suho {min_year}: {num(ann_prec_full[min_year], 0)} mm", "najbolj suho {min_year}: {num(ann_prec_full[max_year], 0)} mm", "test_hub_kratko.py"),
    ("hub Na kratko: rekord temperature [29.10.]", "tools/seo_smart_routine.py", "Rekordi postaje: {num(abs_max[1])} °C", "Rekordi postaje: {num(abs_min[1])} °C", "test_hub_kratko.py"),
    ("hero lestvice: veter (app.js) [31.10.]", "app.js", "wind:n(s.wind)!=null?[s.wind/50*100", "wind:n(s.wind)!=null?[s.wind/60*100"),
    ("hero lestvice: tlak (Python) [31.10.]", "tools/inject_current_weather.py", "((pres - 980) / 60 * 100, None)", "((pres - 990) / 60 * 100, None)"),
    ("hero lestvice: dež (app.js) [31.10., od 4.11. količina]", "app.js", "Math.sqrt(Math.min(30,Math.max(0,s.rt))/30)*100", "Math.sqrt(Math.min(30,Math.max(0,s.rt))/32)*100"),
    # ── hero ikona: noč po sončnem zahodu, ikona pretekle ure, barva grafa (5. 11. 2026) ──
    ("hero noč: zahod namesto ure (app.js)", "app.js", "const night=_isNightAt(when,obs);", "const night=(when||new Date()).getHours()>22;"),
    ("hero noč: zahod namesto ure (Python)", "tools/inject_current_weather.py", "return local < st[0] or local > st[1]", "return local.hour < 5 or local.hour > 22"),
    ("hero ikona: pretekla ura prevzame _wxCond", "app.js", "const wc=(!past&&typeof _wxCond==='string')?_wxCond:'';", "const wc=typeof _wxCond==='string'?_wxCond:'';"),
    ("hero graf: pas 15–22 °C ni barva besedila", "app.js", "if(t>=15&&t<22)return isDark()?'#bef264':'#4d7c0f';", "if(false)return '';", "test_temp_barve.py"),
    ("sevanje soseda: starost posnetka", "worker.js", "const VPS_MAX_AGE_MS = 15 * 60000;", "const VPS_MAX_AGE_MS = 150 * 60000;", "test_varpolje_solar.py"),
    ("sevanje soseda: zadrževanje", "worker.js", "const VPS_HOLD_MS = 72 * 3600000;", "const VPS_HOLD_MS = 720 * 3600000;", "test_varpolje_solar.py"),
    ("sevanje soseda: prag razlike", "tools/eval_sonce_varpolje.py", "BIG_DIFF_MIN = 30.0", "BIG_DIFF_MIN = 130.0", "test_varpolje_solar.py"),
    ("izvoz podatkov: dnevi iz reanalize", "tools/export_dataset.py", 'EXCLUDE_SRC = {"era5"}', 'EXCLUDE_SRC = set()', "test_dataset_export.py"),
    ("zenodo: osnutek brez --publish", "tools/zenodo_publish.py", "    if do_publish:\n", "    if True:\n", "test_dataset_export.py"),
    ("čuvaj videza: meja CLS", "tools/visual_watch.mjs", "export const CLS_MAX = 0.10;", "export const CLS_MAX = 0.60;", "test_visual_watch.mjs"),
    ("čuvaj videza: mediana teh tekov", "tools/visual_watch.mjs", "const m = median(v);\n    if (!(m <= CLS_MAX))", "const m = Math.max(...v);\n    if (!(m <= CLS_MAX))", "test_visual_watch.mjs"),
    ("čuvaj videza: meja INP", "tools/visual_watch.mjs", "export const INP_MAX = 800;", "export const INP_MAX = 5000;", "test_visual_watch.mjs"),
    ("čuvaj videza: dotik šteje največji dogodek", "tools/visual_watch.mjs", "Math.max(by.get(e.id) || 0, e.d)", "e.d", "test_visual_watch.mjs"),
    ("čuvaj videza: dogodki brez interactionId", "tools/visual_watch.mjs", "if (e && e.id) by.set", "if (e) by.set", "test_visual_watch.mjs"),
    ("hero stavek: vrh jutri (24 ur)", "app.js", "const tomorrowPeak=Math.round(nMax)>Math.round(tMaxToday)&&", "const tomorrowPeak=false&&"),
    # ── Snegofili (test_snegofili.py, 19. 11. 2026) ──
    ("snegofili: lata je korenska", "tools/generate_snegofili_page.py", "math.sqrt(max(0.0, float(v)) / GAUGE_MAX)", "max(0.0, float(v)) / GAUGE_MAX", "test_snegofili.py"),
    ("snegofili: izmerjena ničla je krožec", "tools/generate_snegofili_page.py", 'if meas and v == 0 else ""', 'if meas and v == 99 else ""', "test_snegofili.py"),
    ("snegofili: JS lata nad 60 cm je polna", "snegofili/snegofili.js", "Math.min(1, Math.sqrt(Math.max(0, +v || 0) / GAUGE_MAX))", "Math.sqrt(Math.max(0, +v || 0) / GAUGE_MAX)", "test_snegofili.py"),
    ("snegofili: zacetek okna naprej ne šteje ure, ki teče", "tools/snegofili_data.py", '("next24", idx_now + 1, idx_now + 24)', '("next24", idx_now, idx_now + 24)', "test_snegofili.py"),
    ("snegofili: okno nazaj 24 ur", "tools/snegofili_data.py", '("past24", idx_now - 23, idx_now)', '("past24", idx_now - 24, idx_now)', "test_snegofili.py"),
    ("snegofili: premalo ur nazaj: točka odpade", "tools/snegofili_data.py", 'idx_now < 71 or', 'idx_now < 40 or', "test_snegofili.py"),
    ("snegofili: izmerjeno ARSO starejše od 24 h ne velja", "tools/snegofili_data.py", 'if 0 <= age_h <= ARSO_MAX_AGE_H:', 'if 0 <= age_h:', "test_snegofili.py"),
    ("snegofili sezona: dan, ki se še ni iztekel, ne sme v dnevnik", "tools/log_snegofili_sezona.py", 'if i1 > now_index - 1:', 'if i1 > now_index + 1:', "test_snegofili.py"),
    ("snegofili sezona: nepopoln dan (vrzel v seriji) se ne zapiše", "tools/log_snegofili_sezona.py", 'if len(seg) != 24 or any(v is None for v in seg):', 'if len(seg) != 24:', "test_snegofili.py"),
    ("snegofili sezona: dnevnik samo oktober–april", "tools/log_snegofili_sezona.py", 'SEASON_MONTHS = (10, 11, 12, 1, 2, 3, 4)', 'SEASON_MONTHS = (10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9)', "test_snegofili.py"),
    ("snegofili regije: ura, ki teče, se ne šteje v napoved naprej", "tools/generate_snegofili_page.py", 'sn[now_index + 1: now_index + 1 + n]', 'sn[now_index: now_index + n]', "test_snegofili.py"),
    ("snegofili sezona: sezona se začne 1. oktobra", "tools/generate_snegofili_page.py", 'return y if m >= 10 else y - 1', 'return y if m >= 11 else y - 1', "test_snegofili.py"),
    ("snegofili ARSO zime: dan brez meritve ni ničla", "tools/generate_snegofili_page.py", '        if depth is None:\n            continue\n        y = int(d[:4])', '        y = int(d[:4])\n        depth = depth or 0.0', "test_snegofili.py"),
    ("snegofili dogodki: vrzel v dnevniku prekine dogodek", "tools/generate_snegofili_page.py", '_days_between(prev, d) == 1', '_days_between(prev, d) <= 2', "test_snegofili.py"),
    ("snegofili dogodki: prag točk na dan", "tools/generate_snegofili_page.py", 'ok = len(hit) >= min_pts', 'ok = len(hit) >= 1', "test_snegofili.py"),
    ("snegofili južna polobla: skupina območja", "tools/generate_snegofili_page.py", '("juzna" if r["drzava"] in SOUTH_CODES else "amerika")', '"amerika"', "test_snegofili.py"),
    ("snegofili južna polobla: opomba o sezoni samo zunaj junija–septembra", "tools/generate_snegofili_page.py", 'SOUTH_OFF_MONTHS = (10, 11, 12, 1, 2, 3, 4, 5)', 'SOUTH_OFF_MONTHS = (10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9)', "test_snegofili.py"),
    ("svet snega: odmik meje sneženja usklajen z winter_engine", "tools/generate_svet_snega_page.py", 'SNOW_LINE_OFFSET_M = 250', 'SNOW_LINE_OFFSET_M = 300', "test_svet_snega.py"),
    ("snegofili: meja sneženja: ±100 m do sneg", "tools/generate_snegofili_page.py", '"snow" if d >= 100 else', '"snow" if d >= 0 else', "test_snegofili.py"),
    ("snegofili: stopnje snega: prag 5 cm", "tools/generate_snegofili_page.py", '0 if cm < 5 else', '0 if cm < 6 else', "test_snegofili.py"),
    ("snegofili powder: sunki ne znižajo powder alerta", "tools/generate_snegofili_page.py", 'and not (g is not None and g >= PW_GUST_KMH)', 'and not (g is not None and g > 999)', "test_snegofili.py"),
    ("snegofili powder: temperatura nad 0 °C ni powder alert", "tools/generate_snegofili_page.py", 't is not None and t <= PW_POWDER_T', 't is not None and t <= PW_POWDER_T + 5', "test_snegofili.py"),
    ("snegofili powder: svež sneg ima prednost pred napovedjo", "tools/generate_snegofili_page.py", 'if p24 >= PW_FRESH_CM or p72 >= PW_FRESH72_CM:', 'if p24 >= PW_FRESH_CM and p72 >= PW_FRESH72_CM:', "test_snegofili.py"),
    ("snegofili powder: razvrstitev po kategoriji", "tools/generate_snegofili_page.py", 'return (PW_CAT_RANK[cat], -first,', 'return (-first, PW_CAT_RANK[cat],', "test_snegofili.py"),
    ("snegofili powder: veter v zahtevi Open-Meteo", "tools/snegofili_data.py", 'freezing_level_height,wind_speed_10m,wind_gusts_10m"', 'freezing_level_height"', "test_snegofili.py"),
    ("snegofili: vdelava: potrdilo pogojev in datum", "tools/generate_snegofili_page.py", 'not c.get("embed_terms") or not c.get("checked")', 'not c.get("checked")', "test_snegofili.py"),
    ("snegofili: vdelava: samo https", "tools/generate_snegofili_page.py", 'if u.scheme != "https" or u.hostname not in EMBED_HOSTS[kind]:', 'if u.hostname not in EMBED_HOSTS[kind]:', "test_snegofili.py"),
    ("snegofili: vdelava: dovoljen gostitelj", "tools/generate_snegofili_page.py", 'if u.scheme != "https" or u.hostname not in EMBED_HOSTS[kind]:', 'if u.scheme != "https":', "test_snegofili.py"),
    ("snegofili: povzetek: doseg izleta TRIP_KM", "tools/generate_snegofili_page.py", 'r["km_od_recice"] <= TRIP_KM and', 'r["km_od_recice"] >= TRIP_KM and', "test_snegofili.py"),
    ("snegofili: tuja kamera: samo https povezava", "tools/generate_snegofili_page.py", 'if str(c.get("url", "")).startswith("https://"):', 'if str(c.get("url", "")):', "test_snegofili.py"),
    ("snegofili: JS prag »sneži« 0,1 cm/h", "snegofili/snegofili.js", "var SNOWING_MIN = 1;", "var SNOWING_MIN = 3;", "test_snegofili.py"),
    ("snegofili: JS toplotna karta: prag 0,5 cm/h", "snegofili/snegofili.js", "c < 0.1 ? -1 : c < 0.5 ? 0", "c < 0.1 ? -1 : c < 0.6 ? 0", "test_snegofili.py"),
    ("snegofili: JS Kam peljem: okno naprej začne po uri »zdaj«", "snegofili/snegofili.js", "n24: [NOW + 1, NOW + 24]", "n24: [NOW, NOW + 24]", "test_snegofili.py"),
    ("snegofili: JS Kam peljem: izenačenje po razdalji", "snegofili/snegofili.js", "b.cm - a.cm || a.p.k - b.p.k", "b.cm - a.cm", "test_snegofili.py"),
    ("snegofili: JS Kam peljem: omejitev razdalje", "snegofili/snegofili.js", "if (o.km && p.k > o.km) return;", "if (false) return;", "test_snegofili.py"),
    ("snegofili: status pod mejo sneženja: prag 0,1 mm/h (Python)", "tools/generate_snegofili_page.py", 'r["precip_now_mm"] >= 0.1', 'r["precip_now_mm"] >= 1.0', "test_snegofili.py"),
    ("snegofili: status pod mejo sneženja: prag 0,1 mm/h (JS)", "snegofili/snegofili.js", "return h.p[i] >= 1 ? 'Dež' : 'Brez padavin';", "return h.p[i] >= 10 ? 'Dež' : 'Brez padavin';", "test_snegofili.py"),
    ("snegofili: Rečica: meritev je stara po 72 h", "snegofili/snegofili.js", "var RECICA_STALE_H = 72,", "var RECICA_STALE_H = 720,", "test_snegofili.py"),
    ("snegofili: Rečica: po 30 dneh se skrije", "snegofili/snegofili.js", "RECICA_HIDE_D = 30;", "RECICA_HIDE_D = 3000;", "test_snegofili.py"),
    ("snegofili: Rečica: meritev iz prihodnosti se zavrne", "snegofili/snegofili.js", "if (!isFinite(t) || t > nowMs + 36e5) return;", "if (!isFinite(t)) return;", "test_snegofili.py"),
    ("snegofili: Rečica: negativna višina se zavrne", "snegofili/snegofili.js", "|| m.cm < 0 || m.cm > 500) return;", "|| m.cm > 500) return;", "test_snegofili.py"),
    ("snegofili: Rečica CLI: čas v UTC", "tools/snegofili_recica.py", "t = t.astimezone(timezone.utc).replace(second=0, microsecond=0)", "t = t.replace(second=0, microsecond=0)", "test_snegofili.py"),
    ("snegofili: Rečica CLI: meritev iz prihodnosti", "tools/snegofili_recica.py", "raise ValueError(\"čas meritve je v prihodnosti\")", "pass", "test_snegofili.py"),
    ("snegofili: kamera brez potrdila pogojev ne gre v sg-pts", "tools/generate_snegofili_page.py", "ok = valid_embed(cam)\n        if ok:\n            e = {", "ok = (cam.get(\"embed_kind\"), cam.get(\"embed\"))\n        if ok:\n            e = {", "test_snegofili.py"),
    # ── ugibalnik zmrzali (test_zmrzal_ugibalnik.mjs, test_zmrzal_resolve.py, 19. 11. 2026) ──
    ("zmrzal ugibalnik: sezona od avgusta (worker)", "worker.js", 'const _zSezona = () => { const d = new Date(); return d.getUTCMonth() >= 7 ?', 'const _zSezona = () => { const d = new Date(); return d.getUTCMonth() >= 6 ?', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: najzgodnejši datum 1. 9.", "worker.js", 'const lo = danes > sezona + "-09-01" ? danes : sezona + "-09-01";', 'const lo = danes;', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: zadnji dan 31. 12.", "worker.js", 'datum < lo || datum > sezona + "-12-31")', 'datum < lo || datum > (sezona + 1) + "-12-31")', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: sezona mimo po 31. 12.", "worker.js", 'if (danes > sezona + "-12-31") return _zj(', 'if (false) return _zj(', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: zaprtje po zmrzali", "worker.js", 'if (st && st.sezona === sezona && st.prva_zmrzal) return _zj(', 'if (st && st.prva_zmrzal) return _zj(', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: omejitev po IP", "worker.js", '"zmrzal_ugib_rl", 10, 86400', '"zmrzal_ugib_rl", 10000, 86400', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: en ugib na igralca", "worker.js", 'const ex = all.find(i => i.id === id);\n          if (ex) return _zj(', 'const ex = null;\n          if (ex) return _zj(', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: honeypot", "worker.js", 'if (body.website) return _zj({ ok: true }); // honeypot', '', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: seznam brez id-jev", "worker.js", 'ugibi: all.slice(0, 2000).map(i => [i.datum, i.ime || "", i.ts]),\n            moj: moj ? { datum: moj.datum, ts: moj.ts } : null }, 200, "public, max-age=60");\n        }\n\n        if (path === "/zmrzal/ugibanje"', 'ugibi: all.slice(0, 2000).map(i => [i.datum, i.ime || "", i.ts, i.id]),\n            moj: moj ? { datum: moj.datum, ts: moj.ts } : null }, 200, "public, max-age=60");\n        }\n\n        if (path === "/zmrzal/ugibanje"', "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: maksimalni datum v nastavitvah", "zima/sneg-ugibalnik/ugibalnik.js", "maxDate: (get('data-max-next') === '0' ? sez : sez + 1)", "maxDate: (sez + 1)", "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: sezona iz datuma (JS)", "zima/sneg-ugibalnik/ugibalnik.js", "if (isNaN(sez)) sez = m >= sm ? y : y - 1;", "if (isNaN(sez)) sez = y;", "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: okno ugibanja (JS)", "zima/sneg-ugibalnik/ugibalnik.js", "cfg.open = today <= cfg.maxDate;", "cfg.open = true;", "test_zmrzal_ugibalnik.mjs"),
    ("zmrzal ugibalnik: razreševalnik, začetek sezone", "tools/zmrzal_ugibalnik_resolve.py", "SEASON_MONTH = 8 ", "SEASON_MONTH = 9 ", "test_zmrzal_resolve.py"),
    ("zmrzal ugibalnik: razreševalnik, tip dogodka", "tools/zmrzal_ugibalnik_resolve.py", 'e.get("type") == "prva-zmrzal" and e.get("slug")', 'e.get("slug")', "test_zmrzal_resolve.py"),
    ("zmrzal ugibalnik: razreševalnik, brez zmrzali", "tools/zmrzal_ugibalnik_resolve.py", "elif today > datetime.date(s, *END_MD):", "elif today > datetime.date(s + 1, *END_MD):", "test_zmrzal_resolve.py"),
    # ── prva zmrzal jeseni (test_first_frost.py, 19. 11. 2026: dogodek ni nastal nikoli) ──
    ("prva zmrzal: poletna zmrzal, ne zimska", "tools/seo_smart_routine.py", 'if f"{year}-07-01" <= d < f"{year}-09-01" and is_frost(history[d])]', 'if d >= f"{year}-01-01" and is_frost(history[d])]', "test_first_frost.py"),
    ("prva zmrzal: prag 0 °C", "tools/seo_smart_routine.py", 'return tl is not None and tl <= 0', 'return tl is not None and tl < 0', "test_first_frost.py"),
    # ── Snegofili alarm (test_snegofili_alarm.mjs, 19. 11. 2026) ──
    ("snegofili alarm: prag 15 cm v dovoljenih", "worker.js", 'const SG_CM_ALLOWED = [5, 15, 30];', 'const SG_CM_ALLOWED = [5, 10, 30];', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: največ pravil", "worker.js", 'const SG_MAX_RULES = 3;', 'const SG_MAX_RULES = 30;', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: starost podatkov", "worker.js", 'if (!(now - Date.parse(data.generated_at) <= SG_MAX_AGE_H * 3600 * 1000))', 'if (false)', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: histereza", "worker.js", '} else if (s.over && pt.next24_cm < rule.cm * SG_RESET_FRAC) { s.over = false; changed = true; }', '} else if (s.over) { s.over = false; changed = true; }', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: hladilna doba", "worker.js", 'if (now - (s.last || 0) > SG_COOLDOWN_MS) hits.push', 'if (true) hits.push', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: prehod čez prag, ne vsak tik", "worker.js", 'if (!s.over) { s.over = true; changed = true;', 'if (true) { s.over = true; changed = true;', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: potekla naročnina", "worker.js", 'if (code === 404 || code === 410) dead.push(sub.endpoint);\n      else { sent++; for (const x of hits) x.s.last = now;', 'if (false) dead.push(sub.endpoint);\n      else { sent++; for (const x of hits) x.s.last = now;', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: dvojina opozoril", "worker.js", '" tvoje opozorilo." : " tvoji opozorili.")', '" tvoje opozorilo." : " tvoja opozorila.")', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: neznana točka", "worker.js", 'if (!ids.has(id) || SG_CM_ALLOWED.indexOf(cm) < 0) return null;', 'if (SG_CM_ALLOWED.indexOf(cm) < 0) return null;', "test_snegofili_alarm.mjs"),
    ("snegofili alarm: točka brez vrednosti", "worker.js", 'if (!pt || typeof pt.next24_cm !== "number") continue;', 'if (!pt) continue;', "test_snegofili_alarm.mjs"),
    # ── Nebo alarm (test_nebo_alarm.mjs, 19. 11. 2026) ──
    ("nebo alarm: prag oblačnosti 70 %", "worker.js", 'const NEBO_CLOUD_NO = 70;', 'const NEBO_CLOUD_NO = 700;', "test_nebo_alarm.mjs"),
    ("nebo alarm: prag Kp 7", "worker.js", 'const NEBO_KP_LIMIT = 7;', 'const NEBO_KP_LIMIT = 1;', "test_nebo_alarm.mjs"),
    ("nebo alarm: enkrat na večer", "worker.js", '!sub[key] || !payloads[key] || st[key] === date', '!sub[key] || !payloads[key]', "test_nebo_alarm.mjs"),
    ("nebo alarm: potekla naročnina (404/410)", "worker.js", 'if (code === 404 || code === 410) { dead.push(sub.endpoint); break; }', 'if (false) { dead.push(sub.endpoint); break; }', "test_nebo_alarm.mjs"),
    ("nebo alarm: brez oblačnosti ne trdi nič", "worker.js", 'if (cloud == null) return { checked: subs.length, sent: 0, skipped: "ni napovedi oblačnosti" };', 'if (false) return { checked: subs.length, sent: 0, skipped: "ni napovedi oblačnosti" };', "test_nebo_alarm.mjs"),
    ("nebo alarm: okno Kp +24 h", "worker.js", 'ts <= now + 24 * 3600e3 && (mx == null', 'ts <= now + 240 * 3600e3 && (mx == null', "test_nebo_alarm.mjs"),
    ("nebo alarm: nočne ure 20–5", "worker.js", '(day === localDate && hr >= 20) || (day === next && hr <= 5)', '(day === localDate && hr >= 12) || (day === next && hr <= 5)', "test_nebo_alarm.mjs"),
    ("nebo alarm: isti tag kot splošni alarm", "worker.js", 'tag: "wx-aurora", icon: "/icon-192.png" };\n  if (showerGo)', 'tag: "nebo-sij", icon: "/icon-192.png" };\n  if (showerGo)', "test_nebo_alarm.mjs"),
    ("nebo alarm: dan vrha roja", "worker.js", 's.peak[0] === mo && s.peak[1] === d', 's.peak[1] === d', "test_nebo_alarm.mjs"),
    ("nebo alarm: NOAA objekti time_tag", "worker.js", 't = r.time_tag; v = r.kp;', 't = r.time; v = r.kp;', "test_nebo_alarm.mjs"),
    ('kamera: brez žetona ni zaščite [11.12.]', 'cam-worker/worker.js', "if (!(await tokenOk(request.headers.get('X-Cam-Token'), env.CAM_TOKEN))) return json({ error: 'unauthorized' }, 401);", "if (false) return json({ error: 'unauthorized' }, 401);", "test_cam_worker.mjs"),
    ('kamera: brez secreta ni več zaprto [11.12.]', 'cam-worker/worker.js', "if (!env.CAM_TOKEN) return json({ error: 'upload_disabled' }, 503);", "if (false) return json({ error: 'upload_disabled' }, 503);", "test_cam_worker.mjs"),
    ('kamera: meja 2 MB [11.12.]', 'cam-worker/worker.js', 'const MAX_BYTES = 2 * 1024 * 1024;', 'const MAX_BYTES = 3 * 1024 * 1024;', "test_cam_worker.mjs"),
    ('kamera: meja velja tudi brez Content-Length [11.12.]', 'cam-worker/worker.js', 'if (total > max) {', 'if (total > max * 2) {', "test_cam_worker.mjs"),
    ('kamera: samo JPEG (začetni bajti) [11.12.]', 'cam-worker/worker.js', 'const isJpeg = body.length >= MIN_BYTES && body[0] === 0xff && body[1] === 0xd8 && body[2] === 0xff;', 'const isJpeg = true;', "test_cam_worker.mjs"),
    ('kamera: tip image/jpeg [11.12.]', 'cam-worker/worker.js', "if (ct !== 'image/jpeg') return", 'if (false) return', "test_cam_worker.mjs"),
    ('kamera: arhiv po ljubljanskem času [11.12.]', 'cam-worker/worker.js', "const TZ = 'Europe/Ljubljana';", "const TZ = 'UTC';", "test_cam_worker.mjs"),
    ('kamera: polnoč ni 24 [11.12.]', 'cam-worker/worker.js', "hour: '2-digit', minute: '2-digit', hourCycle: 'h23',", "hour: '2-digit', minute: '2-digit', hourCycle: 'h24',", "test_cam_worker.mjs"),
    ('kamera: Cache-Control slike 60 s [11.12.]', 'cam-worker/worker.js', "headers.set('Cache-Control', 'public, max-age=60');", "headers.set('Cache-Control', 'public, max-age=600');", "test_cam_worker.mjs"),
    ('kamera: pogojni zahtevek (304) [11.12.]', 'cam-worker/worker.js', '{ onlyIf: request.headers }', '{}', "test_cam_worker.mjs"),
    ('kamera: CORS samo za dovoljene izvore [11.12.]', 'cam-worker/worker.js', 'if (origin && allowed.includes(origin)) {', 'if (origin) {', "test_cam_worker.mjs"),
    ('kamera: neuspel arhiv ne podre nalaganja [11.12.]', 'cam-worker/worker.js', "if (latest.status !== 'fulfilled') return", "if (latest.status !== 'fulfilled' || archive.status !== 'fulfilled') return", "test_cam_worker.mjs"),
    ('kamera: meja zjutraj −3° [12.12.]', 'cam/cam.js', 'const DAWN_ALT_DEG = -3;', 'const DAWN_ALT_DEG = -30;', "test_cam_night.py"),
    ('kamera: meja zvečer −12° (do 17:30) [12.12.]', 'cam/cam.js', 'const DUSK_ALT_DEG = -12;', 'const DUSK_ALT_DEG = -3;', "test_cam_night.py"),
    ('kamera: noč je sonce POD mejo [12.12.]', 'cam/cam.js', 'return alt < (rising ? DAWN_ALT_DEG : DUSK_ALT_DEG);', 'return alt > (rising ? DAWN_ALT_DEG : DUSK_ALT_DEG);', "test_cam_night.py"),
    ('kamera: ena meja prek data-night-alt [12.12.]', 'cam/cam.js', 'if (Number.isFinite(limitDeg)) return alt < limitDeg;', 'if (Number.isFinite(limitDeg)) return alt > limitDeg;', "test_cam_night.py"),
    ('kamera: smer sonca (zjutraj dviga) [12.12.]', 'cam/cam.js', 'const rising = sunAltitudeDeg(LAT, LON, ms + RISING_PROBE_MS) > alt;', 'const rising = sunAltitudeDeg(LAT, LON, ms + RISING_PROBE_MS) < alt;', "test_cam_night.py"),
    ('kamera: sonce po dolžini postaje [12.12.]', 'cam/cam.js', 'const tst = (((utcMin + eqt + 4 * lon) % 1440) + 1440) % 1440;', 'const tst = (((utcMin + eqt) % 1440) + 1440) % 1440;', "test_cam_night.py"),
    ('kamera: ponoči se kartica skrije [12.12.]', 'cam/cam.js', "if (night) root.dataset.wxcamNight = '1';", "if (night) root.dataset.wxcamNightX = '1';", "test_cam_ui.mjs"),
    ('kamera: data-always izklopi skrivanje [12.12.]', 'cam/cam.js', 'const night = root.dataset.always === undefined && isNight(Date.now(), nightLimit);', 'const night = isNight(Date.now(), nightLimit);', "test_cam_ui.mjs"),
    ('kamera: temen signal sploh deluje [12.12.]', 'cam-worker/worker.js', "if (darkHdr !== null) {", "if (false) {", "test_cam_worker.mjs"),
    ('kamera: temen signal ima veljaven razpon [12.12.]', 'cam-worker/worker.js', "if (!(mean >= 0 && mean <= 255)) return", "if (false) return", "test_cam_worker.mjs"),
    ('kamera: novejša prava slika izniči temen signal [12.12.]', 'cam-worker/worker.js', "if (Number.isFinite(t) && t > seenMs) {", "if (Number.isFinite(t)) {", "test_cam_worker.mjs"),
    ('kamera: telefon: meja svetlosti 12 [12.12.]', 'cam-worker/termux/cam.sh', 'DARK_MIN="${DARK_MIN:-12}"', 'DARK_MIN="${DARK_MIN:-3}"', "test_cam_sh.py"),
    ('kamera: telefon: svetlost na meji je še svetla [12.12.]', 'cam-worker/termux/cam.sh', '[ "$bright" -ge "$DARK_MIN" ]', '[ "$bright" -gt "$DARK_MIN" ]', "test_cam_sh.py"),
    ('kamera: telefon: ostrina izbere ostrejšo [13.12.]', 'cam-worker/termux/cam.sh', 'if [ "$cur" -gt "$best" ]; then mv -f "$SHOT2" "$SHOT"', 'if [ "$cur" -lt "$best" ]; then mv -f "$SHOT2" "$SHOT"', "test_cam_sh.py"),
    ('kamera: telefon: število slik za ostrino [13.12.]', 'cam-worker/termux/cam.sh', 'while [ "$n" -lt "$FOCUS_SHOTS" ]; do', 'while [ "$n" -lt $((FOCUS_SHOTS - 1)) ]; do', "test_cam_sh.py"),
    ('kamera: telefon: privzeto ena slika [13.12.]', 'cam-worker/termux/cam.sh', '[ "$FOCUS_SHOTS" -gt 1 ] || return 0', '[ "$FOCUS_SHOTS" -gt 0 ] || return 0', "test_cam_sh.py"),
    ('kamera: telefon: auto svetlost cilj [13.12.]', 'cam-worker/termux/cam.sh', 'log(max(mean,0.0001))/log($AUTO_BRIGHT/255)', 'log(max(mean,0.0001))/log(($AUTO_BRIGHT+40)/255)', "test_cam_sh.py"),
    ('kamera: telefon: auto svetlost meja gamme [13.12.]', 'cam-worker/termux/cam.sh', 'min(2.5,max(0.8,', 'min(25,max(0.8,', "test_cam_sh.py"),
    ('kamera: telefon: auto svetlost nadomesti gamo [13.12.]', 'cam-worker/termux/cam.sh', '[ -n "$g" ] && GAMMA=1', '[ -n "$g" ] && GAMMA="$GAMMA"', "test_cam_sh.py"),
    ('kamera: telefon: vir slike prebere SOURCE_URL [13.12.]', 'cam-worker/termux/cam.sh', 'curl -sS -m 30 -o "$1" "$SOURCE_URL"', 'curl -sS -m 30 -o "$1" "http://127.0.0.1:9/x"', "test_cam_sh.py"),
    ('kamera: telefon: SOURCE_URL brez ogrevalnega posnetka [13.12.]', 'cam-worker/termux/cam.sh', '[ -z "$SOURCE_URL" ] && { [ "$WARMUP" = "1" ]', 'true && { [ "$WARMUP" = "1" ]', "test_cam_sh.py"),
    ('kamera: temperatura na sliki: najstarejša meritev [13.12.]', 'cam/cam.js', 'const TEMP_MAX_AGE_MS = 30 * 60 * 1000;', 'const TEMP_MAX_AGE_MS = 300 * 60 * 1000;', "test_cam_ui.mjs"),
    ('kamera: temperatura na sliki: pravi minus [13.12.]', 'cam/cam.js', ".replace('-', '\\u2212')", ".replace('-', '-')", "test_cam_ui.mjs"),
    ('kamera: temperatura na sliki: iz prihodnosti ne [13.12.]', 'cam/cam.js', 'age < -5 * 60 * 1000', 'age < -500 * 60 * 1000', "test_cam_ui.mjs"),
    ('kamera: temperatura na sliki: app.js objavi čas postaje [13.12.]', 'app.js', 'window.__wxObs={temp:m.temp,t:_lastObsTime.getTime()}', 'window.__wxObs={temp:m.temp,t:Date.now()}', "test_cam_night.py"),
    ('kamera: smer JZ: žig ni v video načinu [13.12.]', 'cam/cam.css', '.wxcam:not([data-wxcam-video]) .wxcam-frame:has(', '.wxcam .wxcam-frame:has(', "test_cam_ui.mjs"),
    ('kamera: telefon: gamma se uporabi [13.12.]', 'cam-worker/termux/cam.sh', 'args+=(-gamma "$GAMMA")', 'args+=(-gamma 1)', "test_cam_sh.py"),
    ('kamera: telefon: gamma samo dovoljene vrednosti [13.12.]', 'cam-worker/termux/cam.sh', "grep -Eq '^(0[.][5-9][0-9]?|", "grep -Eq '^(.*|", "test_cam_sh.py"),
    ('kamera: telefon: auto-level [13.12.]', 'cam-worker/termux/cam.sh', '[ "$AUTO_LEVEL" = "1" ] && args+=(-auto-level)', '[ "$AUTO_LEVEL" = "0" ] && args+=(-auto-level)', "test_cam_sh.py"),
    ('kamera: telefon: posvetlitev po preverjanju temnih slik [13.12.]', 'cam-worker/termux/cam.sh', '  enhance\n  size=$(stat -c %s "$OUT")', '  size=$(stat -c %s "$OUT")', "test_cam_sh.py"),
    ('kamera: telefon: zasuk -90 je v levo [13.12.]', 'cam-worker/termux/cam.sh', '90|180|270|-90|-180|-270) rot=(-rotate "$ROTATE") ;;', '90|180|270|-90|-180|-270) rot=(-rotate "${ROTATE#-}") ;;', "test_cam_sh.py"),
    ('kamera: telefon: zasuk samo dovoljene vrednosti [13.12.]', 'cam-worker/termux/cam.sh', '90|180|270|-90|-180|-270) rot=(-rotate "$ROTATE") ;;', '*) rot=(-rotate "$ROTATE") ;;', "test_cam_sh.py"),
    ('kamera: telefon: število ponovnih poskusov [12.12.]', 'cam-worker/termux/cam.sh', 'if [ "$attempt" -ge "$DARK_RETRIES" ]; then', 'if [ "$attempt" -gt "$DARK_RETRIES" ]; then', "test_cam_sh.py"),
    ('kamera: telefon: ponovni poskus zavrže prvi kader [12.12.]', 'cam-worker/termux/cam.sh', 'attempt=$((attempt + 1)); warm=1', 'attempt=$((attempt + 1)); warm=0', "test_cam_sh.py"),
    ('kamera: telefon: temen signal gre ven [12.12.]', 'cam-worker/termux/cam.sh', '      ping_dark "$bright"\n', '      :\n', "test_cam_sh.py"),
    ('kamera: varuh: telefon molči po 3 h [12.12.]', 'tools/check_freshness.py', 'CAM_SEEN_MAX_H = 3 ', 'CAM_SEEN_MAX_H = 300 ', "test_freshness.py"),
    ('kamera: varuh: zadnji stik, ne zadnja slika [12.12.]', 'tools/check_freshness.py', 'seen_age = float(data["seen_age_s"]) / 3600 if data.get("seen_age_s") is not None else image_age', 'seen_age = image_age', "test_freshness.py"),
    ('kamera: varuh: svetla slika vsaj enkrat na dan [12.12.]', 'tools/check_freshness.py', 'CAM_IMAGE_MAX_H = 30 ', 'CAM_IMAGE_MAX_H = 3000 ', "test_freshness.py"),
    ('kamera: zdrs: admin brez secreta ni več zaprt [13.12.]', 'cam-worker/worker.js', "if (!env.CAM_ADMIN_TOKEN) return json({ error: 'admin_disabled' }, 503);", "if (false) return json({ error: 'admin_disabled' }, 503);", 'test_cam_worker.mjs'),
    ('kamera: zdrs: admin brez žetona ni zaščite [13.12.]', 'cam-worker/worker.js', "if (!(await tokenOk(request.headers.get('X-Cam-Admin-Token'), env.CAM_ADMIN_TOKEN))) return json({ error: 'unauthorized' }, 401);", "if (false) return json({ error: 'unauthorized' }, 401);", 'test_cam_worker.mjs'),
    ('kamera: zdrs: admin sprejme žeton telefona [13.12.]', 'cam-worker/worker.js', "request.headers.get('X-Cam-Admin-Token'), env.CAM_ADMIN_TOKEN)", "request.headers.get('X-Cam-Admin-Token'), env.CAM_TOKEN)", 'test_cam_worker.mjs'),
    ('kamera: zdrs: admin bere samo slike iz arhiva [13.12.]', 'cam-worker/worker.js', "if (!key || !ARCHIVE_KEY_RE.test(key)) return json({ error: 'bad_key' }, 400);", "if (!key) return json({ error: 'bad_key' }, 400);", 'test_cam_worker.mjs'),
    ('kamera: zdrs: razumno obdobje datuma [13.12.]', 'cam-worker/worker.js', "s >= '2020-01-01' && s <= '2100-01-01'", "s >= '0000-01-01'", 'test_cam_worker.mjs'),
    ('kamera: zdrs: datum res obstaja [13.12.]', 'cam-worker/worker.js', 'd.toISOString().slice(0, 10) === s &&', 'true &&', 'test_cam_worker.mjs'),
    ('kamera: zdrs: samo MP4 [13.12.]', 'cam-worker/worker.js', 'const isMp4 = body.length >= MIN_VIDEO_BYTES && body[4] === 0x66 && body[5] === 0x74 && body[6] === 0x79 && body[7] === 0x70;', 'const isMp4 = true;', 'test_cam_worker.mjs'),
    ('kamera: zdrs: meja velikosti posnetka [13.12.]', 'cam-worker/worker.js', 'const MAX_VIDEO_BYTES = 25 * 1024 * 1024;', 'const MAX_VIDEO_BYTES = 250 * 1024 * 1024;', 'test_cam_worker.mjs'),
    ('kamera: zdrs: seznam dneva samo slike [13.12.]', 'cam-worker/worker.js', '.filter(o => ARCHIVE_KEY_RE.test(o.key))', '.filter(o => true)', 'test_cam_worker.mjs'),
    ('kamera: zdrs: seznam prebere vse strani R2 [13.12.]', 'cam-worker/worker.js', 'if (!res.truncated) break;', 'break;', 'test_cam_worker.mjs'),
    ('kamera: zdrs: najnovejši dan prvi [13.12.]', 'cam-worker/worker.js', '.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0))', '.sort((a, b) => (a.date > b.date ? 1 : a.date < b.date ? -1 : 0))', 'test_cam_worker.mjs'),
    ('kamera: zdrs: predpomnilnik seznama 5 min [13.12.]', 'cam-worker/worker.js', "{ ...cors, 'Cache-Control': 'public, max-age=300' }", "{ ...cors, 'Cache-Control': 'public, max-age=30000' }", 'test_cam_worker.mjs'),
    ('kamera: zdrs: Range za koncem je 416 [13.12.]', 'cam-worker/worker.js', "if (start >= size) return 'unsat';", "if (start > size) return 'unsat';", 'test_cam_worker.mjs'),
    ('kamera: zdrs: Range zadnjih bajtov [13.12.]', 'cam-worker/worker.js', 'return { start: Math.max(0, size - n), end: size - 1 };', 'return { start: Math.max(0, size - n), end: size };', 'test_cam_worker.mjs'),
    ('kamera: zdrs: dolžina delnega odgovora [13.12.]', 'cam-worker/worker.js', "headers.set('Content-Length', String(range.end - range.start + 1));", "headers.set('Content-Length', String(range.end - range.start));", 'test_cam_worker.mjs'),
    ('kamera: zdrs: obrnjeno območje se prezre [13.12.]', 'cam-worker/worker.js', 'if (end < start) return null;', "if (end < start) return 'unsat';", 'test_cam_worker.mjs'),
    ('kamera: zdrs: CORS dovoli Range [13.12.]', 'cam-worker/worker.js', "h['Access-Control-Allow-Headers'] = 'If-None-Match, If-Modified-Since, Range';", "h['Access-Control-Allow-Headers'] = 'If-None-Match, If-Modified-Since';", 'test_cam_worker.mjs'),
    ('kamera: zdrs: največ 7 dni [13.12.]', 'cam/cam.js', 'const TL_MAX_DAYS = 7;', 'const TL_MAX_DAYS = 70;', 'test_cam_ui.mjs'),
    ('kamera: zdrs: neveljaven datum se zavrže [13.12.]', 'cam/cam.js', ".filter((d) => d && typeof d.date === 'string' && DATE_RE.test(d.date))", ".filter((d) => d && typeof d.date === 'string')", 'test_cam_ui.mjs'),
    ('kamera: zdrs: naslov videa iz datuma [13.12.]', 'cam/cam.js', 'video.src = `${base}/timelapse/${day.date}.mp4`;', "video.src = base + (day.url || '');", 'test_cam_ui.mjs'),
    ('kamera: zdrs: ponoči se video zapre [13.12.]', 'cam/cam.js', "if (night) { closeVideo(); root.dataset.wxcamNight = '1'; }", "if (night) { root.dataset.wxcamNight = '1'; }", 'test_cam_ui.mjs'),
    ('kamera: zdrs: skrit zavihek ustavi video [13.12.]', 'cam/cam.js', 'if (video && !video.paused) video.pause();', '/* ne ustavi */', 'test_cam_ui.mjs'),
    ('kamera: zdrs: reduced-motion ne zažene videa [13.12.]', 'cam/cam.js', 'if (!reduced) {', 'if (true) {', 'test_cam_ui.mjs'),
    ('kamera: zdrs: seznam največ na 6 h [13.12.]', 'cam/cam.js', 'if (tl.days && now - tl.at < TL_REFRESH_MS) return;', '', 'test_cam_ui.mjs'),
    ('kamera: zdrs: ponovni poskus po napaki šele čez 10 min [13.12.]', 'cam/cam.js', 'if (tl.failedAt && now - tl.failedAt < TL_RETRY_MS) return;', '', 'test_cam_ui.mjs'),
    ('kamera: zdrs: Esc zapre video [13.12.]', 'cam/cam.js', "if (e.key === 'Escape' && tl.open) closeVideo();", 'if (false) closeVideo();', 'test_cam_ui.mjs'),
    ('kamera: zdrs: temne slike se zavržejo [13.12.]', 'tools/build_cam_timelapse.py', 'DARK_MIN = 12 ', 'DARK_MIN = 0 ', 'test_cam_timelapse.py'),
    ('kamera: zdrs: najmanj kadrov [13.12.]', 'tools/build_cam_timelapse.py', 'MIN_FRAMES = 12 ', 'MIN_FRAMES = 2 ', 'test_cam_timelapse.py'),
    ('kamera: zdrs: današnji dan še teče [13.12.]', 'tools/build_cam_timelapse.py', 'for k in range(n, 0, -1)]', 'for k in range(n, -1, -1)]', 'test_cam_timelapse.py'),
    ('kamera: zdrs: slike drugega dne [13.12.]', 'tools/build_cam_timelapse.py', 'if t is None or t.date() != want or t in seen:', 'if t is None or t in seen:', 'test_cam_timelapse.py'),
    ('kamera: zdrs: soda višina [13.12.]', 'tools/build_cam_timelapse.py', 'th += th % 2', 'th += 0', 'test_cam_timelapse.py'),
    ('kamera: zdrs: yuv420p za iPhone [13.12.]', 'tools/build_cam_timelapse.py', '"-pix_fmt", "yuv420p"', '"-pix_fmt", "yuv444p"', 'test_cam_timelapse.py'),
    ('kamera: zdrs: faststart [13.12.]', 'tools/build_cam_timelapse.py', '"+faststart"', '"+nofaststart"', 'test_cam_timelapse.py'),
    ('kamera: zdrs: javni seznam ne dobi admin žetona [13.12.]', 'tools/build_cam_timelapse.py', '        if admin:\n            h["X-Cam-Admin-Token"] = self.token', '        if True:\n            h["X-Cam-Admin-Token"] = self.token', 'test_cam_timelapse.py'),
    ('kamera: zdrs: 4xx se ne ponavlja [13.12.]', 'tools/build_cam_timelapse.py', 'if e.code in (400, 401, 403, 404, 413, 415, 503):', 'if e.code in (400, 403, 404, 413, 415, 503):', 'test_cam_timelapse.py'),
    ('kamera: zdrs: napaka dneva pobarva tek rdeče [13.12.]', 'tools/build_cam_timelapse.py', 'return 1 if failed else 0', 'return 0', 'test_cam_timelapse.py'),
    ('kamera: zdrs: ključ je zakodiran [13.12.]', 'tools/build_cam_timelapse.py', 'urllib.parse.quote(key, safe="")', 'urllib.parse.quote(key, safe="/")', 'test_cam_timelapse.py'),
    ('kamera: zdrs: današnji dan ni dovoljen [13.12.]', 'tools/build_cam_timelapse.py', 'if dt.date.fromisoformat(args.datum) >= today:', 'if dt.date.fromisoformat(args.datum) > today:', 'test_cam_timelapse.py'),
    ('kamera: zdrs: že narejeni dnevi se preskočijo [13.12.]', 'tools/build_cam_timelapse.py', 'return list(candidates) if force else [d for d in candidates if d not in set(existing)]', 'return list(candidates)', 'test_cam_timelapse.py'),
    ('kamera: zdrs: varuh javi zastarel posnetek [13.12.]', 'tools/check_freshness.py', 'CAM_TIMELAPSE_MAX_H = 72', 'CAM_TIMELAPSE_MAX_H = 7200', 'test_freshness.py'),
    ('kamera: zdrs: varuh odšteva v UTC [13.12.]', 'tools/check_freshness.py', 'age = round(((now or datetime.datetime.now(tz)).astimezone(datetime.timezone.utc) - end.astimezone(datetime.timezone.utc)).total_seconds() / 3600, 1)', 'age = round(((now or datetime.datetime.now(tz)) - end).total_seconds() / 3600, 1)', 'test_freshness.py'),
    ('kamera: zdrs: varuh prezre neveljavne zapise [13.12.]', 'tools/check_freshness.py', 'dates = sorted(d["date"] for d in (data or {}).get("days", []) if isinstance(d, dict) and isinstance(d.get("date"), str))', 'dates = sorted(d["date"] for d in (data or {}).get("days", []))', 'test_freshness.py'),
]


def clear_bytecode():
    """Mutacija enake dolžine v isti sekundi bi pustila veljaven (mutiran) .pyc — zato ga povozimo."""
    for dirpath, dirs, _ in os.walk(os.path.join(ROOT, "tools")):
        for d in list(dirs):
            if d == "__pycache__":
                subprocess.run(["rm", "-rf", os.path.join(dirpath, d)])
                dirs.remove(d)


def pw_path():
    """Pot do Playwright za preizkuse v brskalniku (test_snezna_karta.mjs); PW iz okolja ima prednost."""
    if os.environ.get("PW"):
        return os.environ["PW"]
    try:
        return os.path.join(subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip(), "playwright")
    except OSError:
        return "playwright"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def main():
    only = sys.argv[sys.argv.index("-k") + 1] if "-k" in sys.argv else None
    dirty = git("status", "--porcelain", "--", *sorted({m[1] for m in MUTACIJE})).stdout.strip()
    if dirty:
        print("Datoteke iz tabele imajo neshranjene spremembe — najprej jih shrani ali povrni:\n" + dirty)
        return 2
    survived, skipped, ran = [], [], 0
    for opis, rel, old, new, *rest in MUTACIJE:
        test = rest[0] if rest else "test_parity.py"
        if only and only not in opis:
            continue
        path = os.path.join(ROOT, rel)
        src = open(path, encoding="utf-8").read()
        if src.count(old) != 1:
            skipped.append((opis, f"vzorec se v {rel} pojavi {src.count(old)}×, pričakovan 1×"))
            continue
        try:
            open(path, "w", encoding="utf-8").write(src.replace(old, new, 1))
            cmd = (["node", os.path.join(ROOT, "tools", test)] if test.endswith(".mjs")
                   else [sys.executable, "-B", os.path.join(ROOT, "tools", test)])
            r = subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PW": pw_path()},
                               capture_output=True, text=True, timeout=300)
        finally:
            git("checkout", "--", rel)
            clear_bytecode()
        killed = r.returncode != 0
        ran += 1
        print(f"{'✓ ujet   ' if killed else '✗ PREŽIVEL'} {opis}")
        if not killed:
            survived.append(opis)
    print(f"\n{ran - len(survived)} ujetih, {len(survived)} preživelih, {len(skipped)} preskočenih")
    for opis, why in skipped:
        print(f"  preskočeno: {opis} — {why}")
    for opis in survived:
        print(f"  PREŽIVEL: {opis}")
    return 1 if survived or skipped else 0


if __name__ == "__main__":
    sys.exit(main())
