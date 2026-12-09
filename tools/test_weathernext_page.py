#!/usr/bin/env python3
"""
tools/test_weathernext_page.py — stran /weathernext/ (fetch_wn3_page.py + generate_weathernext_page.py).

Stran ima dva dela: napoved naprej (`forward`, Filipova odločitev 8. 12. 2026, docs/wn3-pogoji.md) in preverbo izpred
15 dni, ki mora ostati SAMO pretekla (lokalni datum pred današnjim in vsaj 1 h nazaj). Test preveri obe varovalki
preteklega dela (`drop_future`, `assert_past`), izbiro teka in ur za napoved naprej, izris obeh delov, committano stran
(če obstaja), navedbo © Google LLC + CC BY 4.0 + opis sprememb, oznako »eksperimentalno«, pretvorbo enot, dnevne
povzetke, razrede deleža članov s padavinami in sintakso ročno pisanega JS.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_wn3_page as F  # noqa: E402
import generate_weathernext_page as G  # noqa: E402

ROOT = G.ROOT
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("✗", msg)


def synthetic(init="2026-11-23T00:00Z", hours=200, map_day="2026-12-07", forward=False):
    t = [2.0 + 3 * ((h % 24) / 24) for h in range(hours)]
    hr = {"t": t, "t10": [x - 2 for x in t], "t25": [x - 1 for x in t], "t75": [x + 1 for x in t],
          "t90": [x + 2 for x in t], "td": [x - 3 for x in t],
          "pr": [0.4 if 30 <= h < 40 else 0.0 for h in range(hours)],
          "pr50": [0.2 if 30 <= h < 35 else 0.0 for h in range(hours)],
          "pr75": [0.3 if 30 <= h < 38 else 0.0 for h in range(hours)],
          "pr90": [0.8 if 28 <= h < 40 else 0.0 for h in range(hours)]}
    n3 = hours // 3
    s3 = {k: [1.0] * n3 for k in ("ws", "ws90", "u", "v")}
    s3.update({k: [50.0] * n3 for k in ("tcc", "lcc", "mcc", "hcc")})
    s3.update({"msl": [1015.0] * n3, "msl10": [1012.0] * n3, "msl90": [1018.0] * n3, "ssr": [100.0] * n3})
    first = (G.parse_utc(init) + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:00Z")
    grid = {"lat0": 45.4, "lon0": 13.3, "d": 0.1, "ny": 2, "nx": 2}
    out = {"generated": "2026-12-08T10:00:00Z", "init": init, "first_valid": first, "run": "x",
           "hourly": hr, "step3": s3, "step3_first_lead": 3,
           "map": {"day": map_day, "t": dict(grid, tmin=[1, 2, 3, 4], tmax=[5, 6, 7, 8]), "p": dict(grid, sum=[0, 1, 2, 3])}}
    if forward:
        f = synthetic(init="2026-12-07T18:00Z", hours=300, map_day="2026-12-09")
        f["first_valid"] = "2026-12-07T23:00Z"
        f["fetched"] = "2026-12-08T09:00:00Z"
        out["forward"] = {k: f[k] for k in ("run", "init", "first_valid", "hourly", "step3", "step3_first_lead", "map",
                                            "fetched")}
    return out


def test_drop_future():
    today = datetime.date(2026, 12, 8)
    # 7. 12. 22:00 UTC = 23:00 lokalno 7. 12. → sme; 7. 12. 23:00 UTC = 0:00 lokalno 8. 12. → ne sme
    check(F.drop_future(datetime.datetime(2026, 12, 7, 22), today), "drop_future: včerajšnja ura mora biti dovoljena")
    check(not F.drop_future(datetime.datetime(2026, 12, 7, 23), today), "drop_future: lokalna polnoč danes ni dovoljena")
    check(not F.drop_future(datetime.datetime(2030, 1, 1, 0), datetime.date(2030, 1, 5)),
          "drop_future: prihodnost (proti uri) ni dovoljena, tudi če je datum pred »today«")
    check(F.past_run_date(today) == datetime.date(2026, 11, 23), "past_run_date: 15 dni nazaj")
    init = datetime.datetime(2026, 11, 23, 0)
    allowed = [h for h in range(1, 361) if F.drop_future(init + datetime.timedelta(hours=h), today)]
    check(allowed and max(allowed) == 358, f"tek izpred 15 dni: zadnja dovoljena ura je +358 h, ne {max(allowed or [0])}")


def test_forward_fetch():
    names = ["20261208_00hr_01_preds", "20261208_03hr_01_preds", "20261207_18hr_01_preds", "20261208_06hr_01_preds",
             "20261208_06hr_02_preds", "20261209_00hr_01_preds", "x"]
    r = F.rank_full_runs(names, datetime.date(2026, 12, 8))
    check([n for n, *_ in r] == ["20261208_06hr_02_preds", "20261208_06hr_01_preds", "20261208_00hr_01_preds",
                                 "20261207_18hr_01_preds"],
          f"rank_full_runs: samo 00/06/12/18, najnovejši prvi, ne prihodnji ({[n for n, *_ in r]})")
    # tek 18 UTC prejšnji dan: lokalna polnoč 8. 12. = 23 UTC 7. 12. → +5 h
    lf = F.forward_leads(datetime.datetime(2026, 12, 7, 18), datetime.date(2026, 12, 8))
    check(lf[0] == 5 and lf[-1] == 360, f"forward_leads: od lokalne polnoči (+5) do +360 ({lf[0]}, {lf[-1]})")
    lf = F.forward_leads(datetime.datetime(2026, 12, 8, 6), datetime.date(2026, 12, 8))
    check(lf[0] == 1, "forward_leads: tek po polnoči začne pri +1")
    now = datetime.datetime(2026, 12, 8, 10, tzinfo=datetime.timezone.utc)
    check(G.forward_ok({"init": "2026-12-08T00:00Z", "hourly": {"t": [1]}}, now), "forward_ok: svež tek")
    check(not G.forward_ok({"init": "2026-12-05T00:00Z", "hourly": {"t": [1]}}, now), "forward_ok: star tek ne")
    check(not G.forward_ok(None, now), "forward_ok: brez napovedi")


def test_convert():
    check(F.convert("t", 273.15) == 0.0, "K → °C")
    check(F.convert("pr", 0.0012) == 1.2, "m → mm")
    check(F.convert("pr90", -1e-6) == 0.0, "negativne padavine → 0")
    check(F.convert("msl", 101325) == 1013.2, "Pa → hPa")
    check(F.convert("ssr", 3600 * 250) == 250, "J/m² v uri → W/m²")
    check(F.convert("tcc", 0.5) == 50, "delež → %")
    check(F.convert("ws", float("nan")) is None, "NaN → None")


def test_assert_past():
    d = synthetic()
    hours, s3 = G.build_hours(d), G.build_step3(d)
    try:
        G.assert_past(hours, s3, d, datetime.date(2026, 12, 8))
    except SystemExit:
        check(False, "assert_past: pretekli podatki ne smejo pasti")
    for bad_today in (datetime.date(2026, 11, 30),):
        try:
            G.assert_past(hours, s3, d, bad_today)
            check(False, "assert_past: ure z datumom ≥ danes morajo pasti")
        except SystemExit:
            pass
    d2 = synthetic(map_day="2026-12-08")
    try:
        G.assert_past(G.build_hours(d2), G.build_step3(d2), d2, datetime.date(2026, 12, 8))
        check(False, "assert_past: zemljevid za danes mora pasti")
    except SystemExit:
        pass


def test_logic():
    check(G.wet_class({"pr50": 0.1, "pr75": 1, "pr90": 2}) == 3, "wet_class p50")
    check(G.wet_class({"pr50": 0.0, "pr75": 0.1, "pr90": 2}) == 2, "wet_class p75")
    check(G.wet_class({"pr50": 0.0, "pr75": 0.05, "pr90": 0.1}) == 1, "wet_class p90")
    check(G.wet_class({"pr50": 0, "pr75": 0, "pr90": 0.09}) == 0, "wet_class suho")
    check(G.precip_kind(0.5) == "sneg" and G.precip_kind(2.0) == "dež s snegom" and G.precip_kind(2.5) == "dež",
          "precip_kind: meje 0,5 in 2,5 °C (kot precipKind na naslovnici)")
    check(G.n1(-0.04) == "0,0" and G.n1(-1.25, 1) == "−1,2" and G.n1(3.0, 0) == "3", "n1: vejica, minus, brez −0")
    check(G.compass(0, -5) == "S" and G.compass(-5, 0) == "V", "compass: iz katere smeri piha")
    check(G.cover_ticks(-11.3, 10.2, 6)[0] <= -11.3 and G.cover_ticks(-11.3, 10.2, 6)[-1] >= 10.2, "cover_ticks pokrije razpon")
    d = synthetic()
    hours = G.build_hours(d)
    obs = {h["loc"].strftime("%Y-%m-%dT%H"): {"t": h["t"] + 1.0, "pr": 0.0, "ws": 1, "msl": 1015, "ssr": 50, "td": 0}
           for h in hours}
    hours, s3 = G.attach_obs(hours, G.build_step3(d), obs)
    days = G.daily(hours, s3, {})
    check(len(days) >= 7, f"daily: premalo dni ({len(days)})")
    check(days[0]["partial"] and not days[1]["partial"], "daily: prvi dan je delen, drugi poln")
    check(abs(days[1]["mae"] - 1.0) < 1e-9, "daily: napaka 1 °C pri meritvi +1 °C")
    check(days[1]["inside"] == 1.0, "daily: meritev +1 °C je v pasu ±2 °C")
    cov, n = G.coverage(hours)
    check(cov == 1.0 and n == len(hours), "coverage")


def test_page_build():
    d = synthetic()
    tmp = tempfile.mkdtemp()
    try:
        body, ctx = G.build_body(d, {1: [], 2: [], 3: []}, {}, {}, datetime.date(2026, 12, 8))
        check(ctx["f"] is None and "Sveža napoved trenutno ni na voljo" in body, "stran brez napovedi naprej: samo preverba")
        check(G.EXPERIMENTAL.split(".")[0] in body, "stran: manjka oznaka »eksperimentalno, ni validirano«")
        check("© Google LLC" in body and "creativecommons.org/licenses/by/4.0" in body and "Spremembe:" in body,
              "stran: manjka navedba © Google LLC, CC BY 4.0 ali opis sprememb")
        check("indoor" not in body.lower(), "stran: notranje meritve")
        data = G.client_data(ctx, {1: [], 2: [], 3: []})
        check(data["mpoly"] and data["mcities"] and data["maps"]["vceraj"], "client_data: obris, kraji, zemljevid včeraj")
        df = synthetic(forward=True)
        now = datetime.datetime(2026, 12, 8, 10, tzinfo=datetime.timezone.utc)
        body, ctx = G.build_body(df, {1: [], 2: [], 3: []}, {}, {}, datetime.date(2026, 12, 8), now)
        check(ctx["f"] and ctx["f"]["days"][0]["date"] == datetime.date(2026, 12, 8), "napoved naprej: prvi dan je danes")
        check(">Danes<" in body and ">Jutri<" in body, "napoved naprej: kartici Danes in Jutri")
        check('class="wn-nowl"' in body and 'data-set="f"' in body, "napoved naprej: oznaka zdaj in nabor f v grafih")
        check('id="preverba"' in body and "izmerjeno" in body, "napoved naprej: preverba izpred 15 dni ostane")
        data = G.client_data(ctx, {1: [], 2: [], 3: []})
        check(data.get("f") and set(data["maps"]) == {"jutri", "vceraj"}, "client_data: nabor f in zemljevida jutri/včeraj")
        check(len(G.TITLE) <= 60, f"naslov > 60 znakov ({len(G.TITLE)})")
        # Večerni tek strani: najnovejši popoln tek je ob 12 UTC, današnji dan ima po njem < 12 ur (daily() ga zavrže).
        # Napoved naprej mora ostati (prvi dan = jutri), ne pasti na »sveža napoved ni na voljo«.
        de = synthetic(forward=True)
        fe = synthetic(init="2026-12-08T12:00Z", hours=300, map_day="2026-12-09")
        de["forward"] = {k: fe[k] for k in ("run", "init", "first_valid", "hourly", "step3", "step3_first_lead", "map")}
        de["forward"]["fetched"] = "2026-12-08T21:53:24Z"
        evening = datetime.datetime(2026, 12, 8, 21, 53, tzinfo=datetime.timezone.utc)
        body, ctx = G.build_body(de, {1: [], 2: [], 3: []}, {}, {}, datetime.date(2026, 12, 8), evening)
        check(ctx["f"] and ctx["f"]["days"][0]["date"] == datetime.date(2026, 12, 9),
              "večerni tek (tek ob 12 UTC): napoved naprej ostane, prvi dan je jutri")
        check("Sveža napoved trenutno ni na voljo" not in body and ">Jutri<" in body and ">Danes<" not in body,
              "večerni tek: kartica Jutri brez Danes")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_committed_page():
    path = os.path.join(ROOT, "weathernext", "index.html")
    if not os.path.exists(path):
        print("  (weathernext/index.html še ne obstaja: preskočeno)")
        return
    html = open(path, encoding="utf-8").read()
    m = re.search(r'"dateModified":"(\d{4}-\d{2}-\d{2})"', html)
    published = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})"', html)
    day = datetime.date.fromisoformat((m or published).group(1))
    j = re.search(r'<script type="application/json" id="wn-data">(.*?)</script>', html, re.S)
    check(j, "committana stran: manjka wn-data")
    if not j:
        return
    data = json.loads(j.group(1).replace("<\\/", "</"))
    t0 = G.parse_utc(data["t0"])
    last = (t0 + datetime.timedelta(hours=len(data["h"]["t"]) - 1)).astimezone(G.TZ).date()
    check(last < day, f"committana stran: zadnja ura napovedi ({last}) ni pred dnem objave ({day})")
    if (data.get("maps") or {}).get("vceraj"):
        check(datetime.date.fromisoformat(data["maps"]["vceraj"]["day"]) < day, "committana stran: včerajšnji zemljevid")
    check("© Google LLC" in html and "CC BY 4.0" in html, "committana stran: navedba licence")
    check("eksperimentalni" in html, "committana stran: oznaka eksperimentalno")
    dp = os.path.join(ROOT, "data", "wn3-page.json")
    if os.path.exists(dp):
        raw = json.load(open(dp, encoding="utf-8"))
        gen = G.parse_utc(raw["generated"]).astimezone(G.TZ).date()
        first = G.parse_utc(raw["first_valid"])
        lastv = (first + datetime.timedelta(hours=len(raw["hourly"]["t"]) - 1)).astimezone(G.TZ).date()
        check(lastv < gen, f"data/wn3-page.json: ura {lastv} ni pred dnem zajema {gen} (realni podatki v repozitoriju)")
        if raw.get("map"):
            check(datetime.date.fromisoformat(raw["map"]["day"]) < gen, "data/wn3-page.json: zemljevid ni za preteklost")


def test_js():
    node = shutil.which("node")
    if not node:
        return
    r = subprocess.run([node, "-e", "new Function(require('fs').readFileSync(process.argv[1],'utf8'))",
                        os.path.join(ROOT, "weathernext", "wn.js")], capture_output=True, text=True)
    check(r.returncode == 0, f"wn.js: sintaksa ({r.stderr.strip()[:200]})")


if __name__ == "__main__":
    for fn in (test_drop_future, test_forward_fetch, test_convert, test_assert_past, test_logic, test_page_build, test_committed_page, test_js):
        fn()
    if FAILS:
        print(f"✗ {len(FAILS)} napak")
        sys.exit(1)
    print("✓ test_weathernext_page: vse v redu")
