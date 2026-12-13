#!/usr/bin/env python3
"""tools/test_mtr_extras.py — verjetnost zmrzali in režim noči pri napovedi MTR."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict_recica_mos as p  # noqa: E402

FAILS = []
def check(ok, name):
    if not ok:
        FAILS.append(name); print("  ✗", name)

check(abs(p.frost_probability(0.0, 1.5) - 0.5) < 1e-9, "p=0.5 at tmin=0")
check(p.frost_probability(5.0, 1.5) < 0.01, "warm night ~0")
check(p.frost_probability(-5.0, 1.5) > 0.99, "hard frost ~1")
check(p.frost_probability(-1.0, 1.5) > p.frost_probability(1.0, 1.5), "monotone in tmin")
check(p.frost_probability(1.0, 3.0) > p.frost_probability(1.0, 1.0), "wider sd -> more uncertainty above 0")
check(p.frost_probability(None, 1.5) is None and p.frost_probability(1.0, 0) is None, "missing inputs -> None")
check(p.night_regime(10, 2) == "clear_calm", "clear+calm")
check(p.night_regime(10, 8) == "mixed", "clear but windy (>=8) is not calm")
check(p.night_regime(80, 2) == "overcast", "overcast")
check(p.night_regime(50, 2) == "mixed", "partly cloudy")
# predict_day: card sd = raw sd * SD_OOS_K; p_frost keeps using the RAW sd (own factor)
feats = {"om_tmax": 10.0, "om_tmin": 1.0, "om_prec": 0.0, "wet_hours": 0, "cloud": 20.0, "cloud_n": 10.0,
         "wind": 2.0, "wind_n": 1.0, "rh": 60.0, "pres": 1013.0, "rad": 100.0, "windmax": 3.0,
         "radsum": 1000.0, "sin_doy": 0.0, "cos_doy": 1.0}
c = [0.0] * 16; c[2] = 1.0     # tmin prediction = om_tmin
model = {"leads": {"1": {"coefficients": {"tmax": c[:], "tmin": c[:], "pop": [0.0] * 9},
                         "residual_sd": {"tmax": 2.0, "tmin": 2.0}, "skill": {}}}}
r = p.predict_day(model, 1, feats)
check(r["tmin_sd"] == round(2.0 * p.SD_OOS_K, 2), f"card sd inflated ({r['tmin_sd']})")
check(r["p_frost"] == round(p.frost_probability(r["tmin"], 2.0), 2), "p_frost from raw sd")
check(r["night_regime"] == "clear_calm", "regime in output")
# sd po režimu noči (samo tmax): za razred velja njegova sd, brez razreda globalna, tmin ostane globalen
model["leads"]["1"]["residual_sd_regime"] = {"tmax": {"clear_calm": 3.0, "overcast": 1.0}}
r = p.predict_day(model, 1, feats)
check(r["tmax_sd"] == round(3.0 * p.SD_OOS_K, 2), f"tmax sd from clear_calm regime ({r['tmax_sd']})")
check(r["tmin_sd"] == round(2.0 * p.SD_OOS_K, 2), "tmin keeps the global sd")
f2 = dict(feats); f2["cloud_n"] = 50.0
check(p.predict_day(model, 1, f2)["tmax_sd"] == round(2.0 * p.SD_OOS_K, 2), "regime without own sd -> global")
check(p.mos.REGIME_MIN_N == 40 and p.night_regime is p.mos.night_regime, "one night_regime definition")
# multi-model features (--multi-tmax)
mos = p.mos
f = {"om_tmax": 10.0, "mm": {"tmax": {"ecmwf_ifs025": 12.0, "gfs_seamless": 8.0}, "tmin": {}}}
v = mos.multi_vector(f, "tmax")
check(len(v) == len(mos.MULTI_FEATURES), "multi_vector length matches MULTI_FEATURES")
check(v[:4] == [2.0, -2.0, 0.0, 0.0], f"missing models are neutral ({v[:4]})")
check(abs(v[4]) < 1e-9 and abs(v[5] - 1.633) < 1e-3, f"mean diff / spread ({v[4:]})")
check(mos.multi_vector({"om_tmin": 3.0}, "tmin") == [0.0] * 5 + [0.0], "no archive -> neutral zeros")
base = dict(feats); base["mm"] = f["mm"]
n0 = len(mos.temp_vector(base, "tmax")); n1 = len(mos.temp_vector(base, "tmax", use_multi=True))
check(n1 - n0 == len(mos.MULTI_FEATURES), "temp_vector appends exactly MULTI_FEATURES")

# ── sezonski pas negotovosti (13. 12. 2026) ─────────────────────────────────────────────────────────────────
import datetime as _dt, math as _m, random as _r
def _sc(date):
    d = _dt.date.fromisoformat(date).timetuple().tm_yday
    return _m.sin(2 * _m.pi * d / 365.25), _m.cos(2 * _m.pi * d / 365.25)
cw = lambda date: mos.cold_weight_doy(*_sc(date))
check(mos.BAND_BASE_K == p.SD_OOS_K, "osnovni K v učenju in napovedovalniku je isti")
check(all(cw(d) == 1.0 for d in ("2026-12-15", "2026-01-01", "2026-11-01", "2026-02-28")), "polna zima: utež 1")
check(all(cw(d) == 0.0 for d in ("2026-04-15", "2026-07-01", "2026-09-30")), "poletje: utež 0")
check(0.0 < cw("2026-10-25") < 1.0 and 0.0 < cw("2026-03-10") < 1.0, "prehod jeseni in spomladi je linearen")
check(cw("2026-10-25") < cw("2026-11-01") and cw("2026-03-10") > cw("2026-03-18"), "utež monotono raste v zimo")
check(abs(cw("2026-12-31") - cw("2027-01-01")) < 1e-9, "prelom leta brez skoka")
sn, cs = _sc("2026-12-20")
check(mos.band_k_at(None, sn, cs) == mos.BAND_BASE_K and mos.band_k_at({}, sn, cs) == mos.BAND_BASE_K,
      "brez naučenega K velja osnovni")
check(mos.band_k_at({"cold": 1.4}, sn, cs) == 1.4, "pozimi velja hladni K")
sj, cj = _sc("2026-07-01")
check(mos.band_k_at({"cold": 1.4}, sj, cj) == mos.BAND_BASE_K, "poleti velja osnovni K")
check(mos.BAND_BASE_K < mos.band_k_at({"cold": 1.4}, *_sc("2026-10-25")) < 1.4, "v prehodu je vmes")
check(mos.band_k_at({"cold": 0.9}, sn, cs) == mos.BAND_BASE_K, "pas se pozimi nikoli ne zoži pod osnovni K")
# napovedovalnik: pozimi širši pas, poleti enak; p_frost in točkovna napoved nespremenjena; stari model nespremenjen
mw = {"leads": {"1": {"coefficients": {"tmax": c[:], "tmin": c[:], "pop": [0.0] * 9},
                      "residual_sd": {"tmax": 2.0, "tmin": 2.0}, "skill": {},
                      "band_k": {"tmax": {"cold": 1.5}, "tmin": {"cold": 1.3}}}}}
fw = dict(feats); fw["sin_doy"], fw["cos_doy"] = _sc("2026-12-20")
fs = dict(feats); fs["sin_doy"], fs["cos_doy"] = _sc("2026-07-01")
rw, rs, r0 = p.predict_day(mw, 1, fw), p.predict_day(mw, 1, fs), p.predict_day(model, 1, fw)
check(rw["tmax_sd"] == round(2.0 * 1.5, 2) and rw["tmin_sd"] == round(2.0 * 1.3, 2), f"zimski pas širši ({rw['tmax_sd']}, {rw['tmin_sd']})")
check(rs["tmax_sd"] == round(2.0 * p.SD_OOS_K, 2), "poleti osnovni K")
check(r0["tmin_sd"] == round(2.0 * p.SD_OOS_K, 2), "model brez band_k: zimski pas kot prej")
check(rw["tmax"] == r0["tmax"] and rw["tmin"] == r0["tmin"], "točkovna napoved se ne spremeni")
check(rw["p_frost"] == r0["p_frost"], "p_frost uporablja surovo sd, ne pasu")
# band_summary / band_k_fit na znanih vrednostih
zs = [(*_sc("2026-01-10"), z) for z in [0.5] * 50 + [1.0] * 30 + [2.0] * 20]       # hladno: 100 dni; q50 = 0,5, q80 = 1,0, q90 = 2,0
zs += [(*_sc("2026-07-10"), z) for z in [0.4] * 150 + [0.9] * 50]                  # toplo: 200 dni
b = mos.band_summary(zs)
check(b["cold"]["n"] == 100 and b["warm"]["n"] == 200, f"n po sezonah ({b['cold']['n']}, {b['warm']['n']})")
check(b["cold"]["k"] == round(1.0 / mos.BAND_Z80, 2), f"K iz kvantila 80 % ({b['cold']['k']})")
check(b["cold"]["coverage_base"] == 0.8, f"pokritost pri osnovnem K ({b['cold']['coverage_base']})")
check(mos.band_summary([(*_sc("2026-04-05"), 5.0)] * 3)["cold"] is None, "tranzicijski dnevi niso ne hladni ne topli")
check(mos.band_k_fit({"cold": {"n": 59, "k": 1.5}}) is None, "premalo hladnih dni: ostane osnovni K")
check(mos.band_k_fit({"cold": {"n": 80, "k": 1.0}}) is None, "K pod osnovnim se ne objavi")
check(mos.band_k_fit({"cold": {"n": 80, "k": 1.4}}) == 1.4 and mos.band_k_fit(None) is None, "K nad osnovnim se objavi")
# celoten walk_forward_cv na sintetičnih podatkih: zimski šum je 2,5× večji → hladni K > topli K in pokritost pri 1,05 pada pozimi
rng = _r.Random(11)
S = []
day = _dt.date(2024, 6, 1)
while day <= _dt.date(2026, 6, 30):
    ds = day.isoformat(); sn_, cs_ = _sc(ds)
    cold = cw(ds) == 1.0
    omx = 11 + 13 * (-cs_) + rng.gauss(0, 2.0)
    omn = omx - 8 + rng.gauss(0, 1.0)
    f_ = {"om_tmax": omx, "om_tmin": omn, "cloud": rng.uniform(0, 100), "cloud_n": rng.uniform(0, 100),
          "wind": rng.uniform(0, 8), "wind_n": rng.uniform(0, 8), "rh": rng.uniform(40, 95), "pres": 1013 + rng.gauss(0, 8),
          "rad": rng.uniform(20, 300), "om_prec": max(0.0, rng.gauss(0, 2)), "sin_doy": sn_, "cos_doy": cs_,
          "wet_hours": 0, "windmax": 3.0, "radsum": 1000.0}
    S.append({"date": ds, "f": f_, "tmax": omx + 0.8 + rng.gauss(0, 2.5 if cold else 1.0),
              "tmin": omn - 0.9 + rng.gauss(0, 1.0), "wet": 0.0, "mm": 0.0})
    day += _dt.timedelta(days=1)
sk = mos.walk_forward_cv(S, "tmax", "om_tmax")
bw = sk["band"]
check(bw["cold"] and bw["warm"] and bw["cold"]["n"] >= mos.BAND_MIN_COLD and bw["warm"]["n"] >= mos.BAND_MIN_WARM, f"band ima obe sezoni ({bw})")
check(bw["cold"]["k"] > bw["warm"]["k"] * 1.4, f"hladni K občutno večji od toplega ({bw['cold']['k']} proti {bw['warm']['k']})")
check(bw["cold"]["coverage_base"] < 0.72 < 0.78 < bw["warm"]["coverage_base"] + 0.1 and bw["cold"]["coverage_base"] < bw["warm"]["coverage_base"],
      f"pri osnovnem K je pozimi pokritost pod nominalno ({bw['cold']['coverage_base']} proti {bw['warm']['coverage_base']})")
check(mos.band_k_fit(bw) is not None and mos.band_k_fit(bw) > mos.BAND_BASE_K, "iz walk-forward se objavi hladni K")
check(len(json.dumps(sk)) < 20000, "skill z bandom ostane majhen (v model gre samo povzetek)")
print("  sintetični walk-forward: hladno", bw["cold"], "toplo", bw["warm"])
print("OK" if not FAILS else f"{len(FAILS)} FAIL"); sys.exit(1 if FAILS else 0)
