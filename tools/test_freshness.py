#!/usr/bin/env python3
"""tools/test_freshness.py — preizkus tools/check_freshness.py.

1. Vsaka vrstica REGISTRA se mora razrešiti (napačna pot ali polje bi sicer tiho
   pomenila »nikoli ne opozori«).
2. Presoja starosti: datumski izdelek se šteje od konca dneva, ts od zapisanega časa.
Zaženi:  python3 tools/test_freshness.py
"""
import datetime
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_freshness as cf  # noqa: E402

CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


print("register")
for name, path, mode, param, max_h, hint in cf.REGISTER:
    t = cf.read_time(path, mode, param)
    check(t is not None, f"vrstica se razreši: {name}", f"{path} ({mode}/{param})")
    check(max_h > 0 and hint, f"prag in namig: {name}")

print("presoja")
tmp = tempfile.mkdtemp()
cf.ROOT = tmp
for fname, content in (("a.json", {"generated_at": "2026-10-01T06:00:00Z"}), ("b.json", {"date": "2026-09-29"}),
                       ("h.json", {"2026-09-30": {}, "2026-09-28": {}, "x": 1}), ("l.json", [{"week_end": "2026-09-27"}, {"week_end": "2026-09-20"}]),
                       ("m.csv", "model,issued_at,x\nicon,2026-09-20,1\nicon,2026-09-30,2\n"), ("i.csv", "issued_at,x\n2026-09-20T01:00:00Z,1\n2026-10-01T06:00:00Z,2\n"),
                       ("r.html", '<div class="daily-fact-card" id="x" data-date="2026-09-29">'), ("c.csv", None)):
    p = os.path.join(tmp, fname)
    with open(p, "w", encoding="utf-8") as f:
        f.write("2026-09-20,a\n2026-09-30,b\n" if content is None else content if isinstance(content, str) else json.dumps(content))
now = datetime.datetime(2026, 10, 1, 12, 0, tzinfo=datetime.timezone.utc)
reg = [("ts sveže", "a.json", "ts", "generated_at", 36, "x"), ("ts zastarelo", "a.json", "ts", "generated_at", 5, "x"),
       ("datum zastarelo", "b.json", "date", "date", 36, "x"), ("datum sveže", "b.json", "date", "date", 72, "x"),
       ("maxkey", "h.json", "maxkey", None, 36, "x"), ("csv", "c.csv", "csvdate", None, 36, "x"),
       ("seznam sveže", "l.json", "firstdate", "week_end", 24 * 6, "x"), ("seznam zastarelo", "l.json", "firstdate", "week_end", 24 * 3, "x"),
       ("csvcol datum", "m.csv", "csvcol", "issued_at", 36, "x"), ("csvcol datum zastarelo", "m.csv", "csvcol", "issued_at", 12, "x"),
       ("csvcol čas", "i.csv", "csvcol", "issued_at", 12, "x"), ("csvcol čas zastarelo", "i.csv", "csvcol", "issued_at", 3, "x"),
       ("regex sveže", "r.html", "regexdate", r'data-date="(\d{4}-\d{2}-\d{2})"', 72, "x"),
       ("regex zastarelo", "r.html", "regexdate", r'data-date="(\d{4}-\d{2}-\d{2})"', 36, "x"),
       ("regex brez zadetka", "r.html", "regexdate", r'nic-takega="(\d+)"', 36, "x"),
       ("manjka", "nikoli.json", "ts", "generated_at", 36, "x")]
res = {r["name"]: r for r in cf.evaluate(now, reg)}
check(res["ts sveže"]["status"] == "ok" and res["ts sveže"]["age_h"] == 6.0, "ts: 6 h star", str(res["ts sveže"]))
check(res["ts zastarelo"]["status"] == "stale", "ts: čez prag")
check(res["datum zastarelo"]["status"] == "stale", "datum 29. 9. je ob 12:00 1. 10. čez 36 h od konca dneva", str(res["datum zastarelo"]))
check(res["datum sveže"]["status"] == "ok", "datum znotraj praga")
check(res["maxkey"]["status"] == "ok", "največji datumski ključ (ne ključa x)", str(res["maxkey"]))
check(res["csv"]["status"] == "ok", "csv: zadnja vrstica", str(res["csv"]))
check(res["seznam sveže"]["status"] == "ok" and res["seznam zastarelo"]["status"] == "stale",
      "firstdate: bere polje prvega zapisa seznama (najnovejši teden)", str(res["seznam sveže"]))
check(res["csvcol datum"]["status"] == "ok" and res["csvcol datum zastarelo"]["status"] == "stale",
      "csvcol: stolpec po imenu (ne prvi), zadnja vrstica, datum", str(res["csvcol datum"]))
check(res["csvcol čas"]["status"] == "ok" and res["csvcol čas zastarelo"]["status"] == "stale",
      "csvcol: ISO čas zadnje vrstice", str(res["csvcol čas"]))
check(res["regex sveže"]["status"] == "ok" and res["regex zastarelo"]["status"] == "stale",
      "regexdate: datum iz besedilne datoteke (HTML)", str(res["regex sveže"]))
check(res["regex brez zadetka"]["status"] == "unreadable", "regexdate: brez zadetka je napaka, ne tišina")
check(res["manjka"]["status"] == "unreadable", "manjkajoča datoteka je napaka, ne tišina")
text, n = cf.report(list(res.values()))
check(n == 8 and "zastarelo" in text and "ni berljivo" in text, "poročilo šteje zastarele in neberljive", f"n={n}")

print("dvojniki v registru")
seen = {}
for name, path, mode, param, max_h, hint in cf.REGISTER:
    seen.setdefault((path, mode, param), []).append(name)
dups = {k: v for k, v in seen.items() if len(v) > 1}
check(not dups, "isti izdelek je v registru samo enkrat (dvojnik en izpad šteje dvakrat)", str(dups))

print("neuspel tek: napaka v poročilu (refresh_arso_sneg)")
import refresh_arso_sneg as ras  # noqa: E402
ok_t = datetime.datetime(2026, 9, 28, 8, 0, tzinfo=datetime.timezone.utc)
mdir = tempfile.mkdtemp()
with open(os.path.join(mdir, "osvezeno.json"), "w", encoding="utf-8") as f:
    json.dump({"generated_at": "2026-09-28T08:00:00Z", "last_value_date": {"1748": "2026-09-20"}, "source": "x"}, f)
ras.record_failure("ARSO arhiv ni dosegljiv (HTTP 502, 3 poskusi)", directory=mdir, now=datetime.datetime(2026, 10, 1, 6, 0, tzinfo=datetime.timezone.utc))
m = json.load(open(os.path.join(mdir, "osvezeno.json"), encoding="utf-8"))
check(m["generated_at"] == "2026-09-28T08:00:00Z" and m["last_value_date"] == {"1748": "2026-09-20"},
      "neuspel tek ne premakne generated_at (varuh mora videti zastarelost)", str(m))
check(m["napaka"].startswith("ARSO") and m["zadnji_poskus"] == "2026-10-01T06:00:00Z", "neuspel tek zapiše napako in čas poskusa", str(m))
cf.ROOT = mdir
r = cf.evaluate(now, [("arso", "osvezeno.json", "ts", "generated_at", 72, "arso-sneg-refresh.yml")])[0]
check(r["status"] == "stale" and "HTTP 502" in r["hint"] and "zadnji poskus 1. 10. 08:00" in r["hint"],
      "zastarel izdelek z zapisano napako pove vzrok", str(r))
r = cf.evaluate(now, [("arso", "osvezeno.json", "ts", "generated_at", 24 * 5, "x")])[0]
check(r["status"] == "ok" and r["hint"] == "x", "svež izdelek napake ne omenja", str(r))
check(cf.failure_note("osvezeno.json", datetime.datetime(2026, 10, 2, tzinfo=datetime.timezone.utc)) is None,
      "napaka, starejša od zadnje uspešne osvežitve, se ne izpiše")
ras.write_manifest(directory=mdir, now=datetime.datetime(2026, 10, 1, 9, 0, tzinfo=datetime.timezone.utc))
m = json.load(open(os.path.join(mdir, "osvezeno.json"), encoding="utf-8"))
check("napaka" not in m and m["generated_at"] == "2026-10-01T09:00:00Z", "uspešen tek napako pobriše", str(m))
calls, sleeps = [], []
seq = iter([(502, ""), (502, ""), (200, "<xml/>")])
st_, tx_ = ras.fetch_with_retry(lambda: calls.append(1) or next(seq), delays=(1, 2), sleep=sleeps.append)
check((st_, tx_) == (200, "<xml/>") and len(calls) == 3 and sleeps == [1, 2], "ponovni poskus po 502", f"{st_} {len(calls)} {sleeps}")
calls, sleeps = [], []
st_, tx_ = ras.fetch_with_retry(lambda: calls.append(1) or (200, "ok"), delays=(1, 2), sleep=sleeps.append)
check(len(calls) == 1 and not sleeps, "uspeh v prvem poskusu ne čaka")
calls = []
st_, tx_ = ras.fetch_with_retry(lambda: calls.append(1) or (502, ""), delays=(1, 2), sleep=lambda d: None)
check(st_ == 502 and len(calls) == 3, "po izčrpanih poskusih vrne zadnjo napako")
print("cron throughput")
import measure_cron_throughput as mc  # noqa: E402
for cron, want in {"*/15 * * * *": 96, "*/20 * * * *": 72, "0 * * * *": 24, "15 1 * * *": 1, "30 6-7 * * *": 2,
                   "10,40 4-5 * * *": 4, "2-59/5 * * * *": 288}.items():
    check(abs(mc.runs_per_day(cron) - want) < 0.01, f"pričakovani tek/dan: {cron}", str(mc.runs_per_day(cron)))
check(abs(mc.runs_per_day("30 5 * * 1") - 1 / 7) < 0.01, "tedenski cron")
check("storm-map.yml" in mc.scheduled_workflows(), "urniki workflowov se preberejo")

print("zdravje workerja")
import json as _json
import subprocess as _sp
health = {"jobs": {"a": {"ok": True, "err": None, "age_min": 3, "max_min": 20, "stale": False},
                   "b": {"ok": False, "err": "manjka GH_DISPATCH_TOKEN", "age_min": 60, "max_min": 1800, "stale": False},
                   "c": {"ok": True, "err": None, "age_min": 90, "max_min": 20, "stale": True},
                   "d": {"ok": False, "err": "ni zapisa", "age_min": None, "max_min": 20, "stale": True}}}
wh = {r["name"]: r for r in cf.worker_health(lambda: health)}
check(wh["Worker cron: a"]["status"] == "ok", "cron v redu")
check(wh["Worker cron: b"]["status"] == "failing" and "GH_DISPATCH_TOKEN" in wh["Worker cron: b"]["hint"], "javil napako: razlog je viden")
check(wh["Worker cron: c"]["status"] == "stale", "cron je predolgo brez teka")
check(wh["Worker cron: d"]["status"] == "stale", "cron brez zapisa je zastarel")
bad = cf.worker_health(lambda: (_ for _ in ()).throw(OSError("x")))
check(len(bad) == 1 and bad[0]["status"] == "unreadable", "nedosegljiv /health je napaka, ne tišina")
text, n = cf.report(list(wh.values()))
check(n == 3 and "napaka" in text, "poročilo šteje napake", f"n={n}")

# prava koda workerja: _cronBeat + _cronHealth nad lažnim KV (tools/_cron_beat_test.mjs)
ROOT = os.path.dirname(HERE)
_p = _sp.run(["node", os.path.join(HERE, "_cron_beat_test.mjs")], capture_output=True, text=True, cwd=ROOT, timeout=60)
try:
    r = _json.loads(_p.stdout)
except ValueError:
    r = None
    check(False, "_cronBeat se požene", (_p.stdout + _p.stderr)[:300])
if r:
    check(r["r1"] is True and r["r2"] is False and r["r3"] is False and r["r4"] is False,
          "_cronBeat: uspeh, {ok:false}, izjema, false", str(r))
    check(r["rewrite"] == 0, "_cronBeat: enako stanje ne piše znova v KV", str(r["rewrite"]))
    jobs = r["health"]["jobs"]
    check(jobs["thresholds"]["ok"] and not jobs["thresholds"]["stale"], "/health: opravilo v redu")
    check(not jobs["dispatch"]["ok"] and "GH_DISPATCH_TOKEN" in jobs["dispatch"]["err"],
          "/health: razlog neuspeha je viden", str(jobs["dispatch"]))
    check(jobs["aurora"]["err"] == "boom", "/health: izjema je zabeležena")
    check(jobs["crnivec"]["waiting"] and not jobs["crnivec"]["stale"] and jobs["crnivec"]["ok"],
          "/health: opravilo brez zapisa znotraj roka od prvega zapisa čaka (ni lažnega izpada)", str(jobs["crnivec"]))
    check(r["long_missing"]["stale"] and not r["long_missing"]["waiting"] and r["long_missing"]["err"] == "ni zapisa",
          "/health: opravilo, ki ga ni > rok od prvega zapisa, je zastarelo", str(r["long_missing"]))
    check(r["novo"]["waiting"] and not r["novo"]["stale"] and r["novo_zamuja"]["stale"] and not r["novo_zamuja"]["waiting"],
          "/health: novo opravilo do CRON_PRVIC čaka, potem je zastarelo", str((r["novo"], r["novo_zamuja"])))
    check(r["since_set"] and r["waiting"]["waiting"] and not r["waiting"]["stale"], "/health: dnevno opravilo po deployu čaka na prvi tek")
    check(r["health"]["ok"] is False, "/health: celota ni ok, če je eno opravilo slabo")

print("zdravje kamere")
H = 3600
cam = lambda d: {r["name"]: r for r in cf.camera_health(lambda: d)}  # noqa: E731
# živ telefon, svetla slika pred 5 min
c = cam({"updated": "x", "size": 1, "age_s": 300, "seen_age_s": 300, "dark": None})
check(c["Kamera: telefon pošilja"]["status"] == "ok" and c["Kamera: svetla slika"]["status"] == "ok", "kamera: vse v redu")
# pozimi ponoči: zadnja svetla slika pred 15 h, a telefon javlja temen signal pred 10 min -> NI alarma
c = cam({"age_s": 15 * H, "seen_age_s": 600, "dark": 2})
check(c["Kamera: telefon pošilja"]["status"] == "ok" and c["Kamera: svetla slika"]["status"] == "ok",
      "kamera: noč (slika pred 15 h, temen signal pred 10 min) ne sproži alarma", str(c))
# telefon molči: ni ne slike ne temnega signala 5 h
c = cam({"age_s": 5 * H, "seen_age_s": 5 * H, "dark": None})
check(c["Kamera: telefon pošilja"]["status"] == "stale", "kamera: telefon molči 5 h -> alarm", str(c["Kamera: telefon pošilja"]))
check(c["Kamera: svetla slika"]["status"] == "ok", "kamera: svetla slika pred 5 h je še v mejah")
# živ telefon, a ves dan temne slike (zakrita leča)
c = cam({"age_s": 31 * H, "seen_age_s": 600, "dark": 1})
check(c["Kamera: telefon pošilja"]["status"] == "ok" and c["Kamera: svetla slika"]["status"] == "stale", "kamera: ves dan temno -> alarm samo pri svetli sliki", str(c))
check("svetlost 1/255" in c["Kamera: svetla slika"]["hint"], "kamera: v namigu je zadnja svetlost")
# starejši worker brez `seen_age_s`: zadnji stik je kar starost slike
c = cam({"age_s": 4 * H})
check(c["Kamera: telefon pošilja"]["status"] == "stale" and c["Kamera: telefon pošilja"]["age_h"] == 4.0, "kamera: brez seen_age_s velja age_s", str(c))
# nedosegljiv worker je napaka, ne tišina
bad = cf.camera_health(lambda: (_ for _ in ()).throw(OSError("x")))
check(len(bad) == 1 and bad[0]["status"] == "unreadable", "kamera: nedosegljiv latest.json je napaka, ne tišina")
bad = cf.camera_health(lambda: {"error": "no_image"})
check(len(bad) == 1 and bad[0]["status"] == "unreadable", "kamera: odgovor brez age_s (404 no_image) je napaka")
text, n = cf.report(list(cam({"age_s": 31 * H, "seen_age_s": 5 * H, "dark": None}).values()))
check(n == 2 and "zastarelo" in text, "kamera: poročilo šteje obe vrstici", f"n={n}")
check(cf.CAM_SEEN_MAX_H <= 6 and cf.CAM_IMAGE_MAX_H >= 24, "kamera: meji (telefon ≤ 6 h, svetla slika ≥ 24 h, sicer zima ponoči alarmira)")

print("časovni zdrs kamere")
import datetime as _dt
from zoneinfo import ZoneInfo as _Z
_tz = _Z("Europe/Ljubljana")
_now = _dt.datetime(2026, 12, 14, 8, 40, tzinfo=_tz)   # ponedeljek zjutraj
_live = {"age_s": 300, "seen_age_s": 300, "dark": None}
def tlrow(days, now=_now, **kw):
    rows = {r["name"]: r for r in cf.camera_health(lambda: _live, (lambda: days) if days is not None else (lambda: None), now)}
    return rows.get("Kamera: časovni zdrs")
r = tlrow({"days": [{"date": "2026-12-13"}, {"date": "2026-12-12"}]})
check(r and r["status"] == "ok" and 8 < r["age_h"] < 9, "zdrs: včerajšnji posnetek je svež (starost od konca dneva ~8,7 h)", str(r))
r = tlrow({"days": [{"date": "2026-12-11"}]})
check(r and r["status"] == "ok", "zdrs: najnovejši posnetek za pred-predvčerajšnji dan je še v mejah (dva dneva brez posnetka ne sprožita alarma)", str(r))
r = tlrow({"days": [{"date": "2026-12-10"}]})
check(r and r["status"] == "stale" and "cam-timelapse.yml" in r["hint"] and "2026-12-10" in r["hint"], "zdrs: tretji dan brez posnetka (zadnji je 10. 12., zdaj 14. 12.) -> alarm z namigom", str(r))
check(tlrow({"days": []}) is None and tlrow({"days": None}) is None and tlrow({}) is None, "zdrs: brez posnetkov vrstice ni (funkcija še ni nastavljena)")
check(tlrow(None) is None, "zdrs: neberljiv seznam ni okvara kamere (vrstice ni)")
check(tlrow({"days": [{"date": "ne-datum"}, {"nodate": 1}, "x"]}) is None, "zdrs: neveljavni zapisi se prezrejo")
r = tlrow({"days": [{"nodate": 1}, "x", None, {"date": 5}, {"date": "2026-12-13"}]})
check(r and r["status"] == "ok" and r["updated"] == "dan 2026-12-13", "zdrs: neveljaven zapis med veljavnimi ne izbriše vrstice (veljavni dan se še vedno šteje)", str(r))
r = tlrow({"days": [{"date": "2026-12-12"}, {"date": "2026-12-13"}]})
check(r and r["updated"] == "dan 2026-12-13", "zdrs: šteje najnovejši dan, ne vrstni red seznama", str(r))
# prehod poletni -> zimski čas (25. 10. 2026 ob 3:00): dan 24. 10. se konča ob 22:00 UTC; 72 h pozneje je 27. 10. ob 22:00 UTC
r = tlrow({"days": [{"date": "2026-10-24"}]}, now=_dt.datetime(2026, 10, 27, 22, 30, tzinfo=_tz))   # 21:30 UTC: 71,5 h
check(r and r["status"] == "ok", "zdrs: pred mejo 72 h (čez prehod na zimski čas) še ni alarma", str(r))
r = tlrow({"days": [{"date": "2026-10-24"}]}, now=_dt.datetime(2026, 10, 27, 23, 30, tzinfo=_tz))   # 22:30 UTC: 72,5 h
check(r and r["status"] == "stale", "zdrs: za mejo 72 h je alarm; ura prehoda ne zamakne meje (odštevanje v UTC)", str(r))
# brez podanega fetch_timelapse (stari klici) se vrstica ne pojavi: obstoječe vedenje se ne spremeni
check(len(cf.camera_health(lambda: _live)) == 2, "zdrs: klic brez fetch_timelapse ostane pri dveh vrsticah")
text, n = cf.report([tlrow({"days": [{"date": "2026-12-10"}]})])
check(n == 1 and "Kamera: časovni zdrs" in text, "zdrs: poročilo vsebuje vrstico", text[:120])
check(cf.CAM_TIMELAPSE_MAX_H >= 72, "zdrs: meja ni ožja od treh dni (GitHubov cron zamuja ure)")

print(f"\n{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
