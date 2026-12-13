#!/usr/bin/env python3
"""
Zima za MTR (13. 12. 2026): zakaj je dobitek pozimi manjši in ali ga je mogoče povečati? BREZ OMREŽJA.

Dnevni POSNETEK modela MTR iz `data/forecast-archive.csv` (best_match + IFS/GFS/ICON/ARPEGE, D+1..D+3) in
`history.json` (samo postajni dnevi, brez ERA5): temperatura obeh dni, padavine, letni hod, `--multi` značilke, isti
walk-forward po mesecih (min. 3 mesece učenja, lambda iz notranje validacije) in uparjen 7-dnevni blokovni bootstrap kot
produkcijski evali. **To NI produkcijski model**: nima urnih značilk (oblačnost, veter, tlak, sevanje), ker teh v dnevnem
arhivu ni (urni arhiv napovedi je samo na GitHub runnerju). Meri samo RELATIVNI učinek idej; rezultat, ki bi šel v
produkcijo, je treba ponoviti z urnimi značilkami (eval_mtr3.py + fetch_hourly_cache.py).

  eval_mtr8_winter.py [variants|adaptive|band|all]

variants : zimski naklon, hinge, napake prejšnjih dni (tudi × zima), sezonsko lokalna utež, opazovani režim včerajšnjega dne
adaptive : popravek iz lastnih zadnjih (izven-vzorčnih) napak MTR, okno 7–45 dni
band     : pokritost pasu P10–P90 po sezonah in izven-časovni preizkus sezonskega K (glej train_recica_mos.band_*)
"""
import csv, collections, datetime as dt, json, math, os, random, statistics as st, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = json.load(open(os.path.join(ROOT, "history.json")))
MODELS = ["ecmwf_ifs025", "gfs_seamless", "icon_seamless", "meteofrance_arpege_europe"]
Z80 = 1.2816


def _fl(x):
    return None if x == "" else float(x)


ARCH = collections.defaultdict(dict)       # (lead, dan) -> model -> (tmax, tmin, padavine)
for r in csv.DictReader(open(os.path.join(ROOT, "data", "forecast-archive.csv"))):
    if int(r["lead_days"]) <= 3:
        ARCH[(int(r["lead_days"]), r["valid_at"])][r["model"]] = (_fl(r["tmax_c"]), _fl(r["tmin_c"]), _fl(r["precip_mm"]))


def obs(d):
    e = H.get(d)
    if not e or e.get("src") not in ("station", "wu") or e.get("tempHigh") is None or e.get("tempLow") is None:
        return None
    return e


def doy(d):
    return dt.date.fromisoformat(d).timetuple().tm_yday


def cold(d):
    return int(d[5:7]) in (11, 12, 1, 2)


def winter_w(d):
    """Gladka utež zime: 1 okoli 21. 12., 0 okoli 21. 6."""
    return 0.5 * (1 + math.cos(2 * math.pi * (doy(d) - 355) / 365.25))


ERR = {"tmax": {}, "tmin": {}}              # napaka D+1 best_match (kot build_bias_series)
for (L, d), m in ARCH.items():
    o = obs(d)
    if L == 1 and o and "best_match" in m and m["best_match"][0] is not None and m["best_match"][1] is not None:
        ERR["tmax"][d] = o["tempHigh"] - m["best_match"][0]
        ERR["tmin"][d] = o["tempLow"] - m["best_match"][1]


def err_stats(tgt, day, lead):
    end = dt.date.fromisoformat(day) - dt.timedelta(days=lead + 1)
    w = [ERR[tgt].get((end - dt.timedelta(days=i)).isoformat()) for i in range(7)]
    if any(v is None for v in w):
        known = [v for d, v in ERR[tgt].items() if d < end.isoformat()]
        c = sum(known) / len(known) if known else 0.0
        return c, c, c, 1.0
    return w[0], sum(w[:3]) / 3, sum(w) / 7, 0.0


def build(lead):
    S = []
    for (L, d), m in sorted(ARCH.items()):
        o = obs(d)
        if L != lead or not o or "best_match" not in m:
            continue
        tx, tn, pr = m["best_match"]
        if tx is None or tn is None:
            continue
        s = {"date": d, "om_tmax": tx, "om_tmin": tn, "prec": min(pr or 0.0, 30.0),
             "tmax": o["tempHigh"], "tmin": o["tempLow"]}
        for tgt, idx in (("tmax", 0), ("tmin", 1)):
            have = {mm: m[mm][idx] for mm in MODELS if mm in m and m[mm][idx] is not None}
            om = s["om_" + tgt]
            allv = list(have.values()) + [om]
            mean = sum(allv) / len(allv)
            s["multi_" + tgt] = [(have[mm] - om) if mm in have else 0.0 for mm in MODELS] + [
                mean - om, math.sqrt(sum((x - mean) ** 2 for x in allv) / len(allv))]
            s["err_" + tgt] = err_stats(tgt, d, lead)
        e = H.get((dt.date.fromisoformat(d) - dt.timedelta(days=lead + 1)).isoformat())
        s["last"] = e if e and e.get("src") in ("station", "wu") and e.get("humidityAvg") is not None \
            and e.get("tempHigh") is not None and e.get("tempLow") is not None else None
        S.append(s)
    return S


def vec(s, tgt, variant):
    om, d = s["om_" + tgt], s["date"]
    sn, cs = math.sin(2 * math.pi * doy(d) / 365.25), math.cos(2 * math.pi * doy(d) / 365.25)
    W, mu = winter_w(d), s["multi_" + tgt]
    v = [1.0, s["om_tmax"], s["om_tmin"], s["prec"], sn, cs, sn * om, cs * om] + mu
    if "hinge" in variant:
        v += [max(0.0, 5.0 - om), max(0.0, om - 18.0)]
    if "wint" in variant:
        v += [W, W * om, W * mu[4], W * mu[5], W * s["prec"]]
    if "errw" in variant:
        e = s["err_" + tgt]
        v += [W * e[0], W * e[1], W * e[2]]
    elif "err" in variant:
        v += list(s["err_" + tgt])
    if "obs" in variant:
        lo = s["last"]
        dtr, hum = ((lo["tempHigh"] - lo["tempLow"]) / 10, lo["humidityAvg"] / 100) if lo else (0.0, 0.0)
        omdtr = (s["om_tmax"] - s["om_tmin"]) / 10
        v += [0.0 if lo else 1.0, dtr, hum, W * dtr, W * hum, W * dtr * omdtr, W * hum * omdtr]
    return v


def ridge(X, y, lam, w=None):
    X, y = np.asarray(X, float), np.asarray(y, float)
    w = np.ones(len(y)) if w is None else w
    Xw = X * w[:, None]
    A = X.T @ Xw + lam * np.eye(X.shape[1])
    A[0, 0] -= lam
    return np.linalg.solve(A, Xw.T @ y)


LAMS = [0.5, 1, 2, 4, 8, 16]


def pick_lambda(tr, tgt, variant, inner=3):
    months = sorted({s["date"][:7] for s in tr})
    if len(months) <= inner:
        return 2.0
    best, bl = None, 2.0
    for lam in LAMS:
        errs = []
        for tm in months[-inner:]:
            a = [s for s in tr if s["date"][:7] < tm]
            b = [s for s in tr if s["date"][:7] == tm]
            if a and b:
                c = ridge([vec(s, tgt, variant) for s in a], [s[tgt] for s in a], lam)
                errs += [abs(float(np.dot(c, vec(s, tgt, variant))) - s[tgt]) for s in b]
        if errs and (best is None or sum(errs) / len(errs) < best):
            best, bl = sum(errs) / len(errs), lam
    return bl


def walkforward(S, tgt, variant, local_tau=None, with_sd=False):
    """{dan: napoved}; z with_sd tudi {dan: v-vzorčna sd učne množice rezine}."""
    months = sorted({s["date"][:7] for s in S})
    out, sds = {}, {}
    for tm in months[3:]:
        tr = [s for s in S if s["date"][:7] < tm]
        te = [s for s in S if s["date"][:7] == tm]
        if len(tr) < 100 or not te:
            continue
        lam = pick_lambda(tr, tgt, variant)
        X = np.asarray([vec(s, tgt, variant) for s in tr], float)
        y = np.asarray([s[tgt] for s in tr], float)
        c = ridge(X, y, lam)
        sd = float(np.std(X @ c - y, ddof=1))
        tdoy = np.array([doy(s["date"]) for s in tr])
        for s in te:
            if local_tau is None:
                cc = c
            else:
                dd = np.abs(tdoy - doy(s["date"]))
                cc = ridge(X, y, lam, np.exp(-np.minimum(dd, 365 - dd) / local_tau) + 0.05)
            out[s["date"]] = float(np.dot(cc, vec(s, tgt, variant)))
            sds[s["date"]] = sd
    return (out, sds) if with_sd else out


def boot(a, b, days, block=7, n=2000, seed=1):
    """Razlika povprečnih absolutnih napak b − a (pozitivno = a je boljši), uparjen blokovni bootstrap."""
    ds = sorted(d for d in days if d in a and d in b)
    diffs = [b[d] - a[d] for d in ds]
    nb = math.ceil(len(ds) / block)
    blocks = [diffs[i * block:(i + 1) * block] for i in range(nb)]
    rnd = random.Random(seed)
    ms = sorted(sum(x for _ in range(nb) for x in blocks[rnd.randrange(nb)]) / len(diffs) for _ in range(n))
    return st.mean(diffs), ms[int(.025 * n)], ms[int(.975 * n)]


def mae(x, days):
    v = [x[d] for d in days if d in x]
    return st.mean(v)


def run_variants():
    names = [("osnova", ""), ("hinge", "hinge"), ("zimski naklon", "wint"), ("napake prejšnjih dni", "err"),
             ("napake × zima", "err errw"), ("opazovani režim", "obs"), ("naklon + režim", "wint obs")]
    for lead in (1, 2, 3):
        S = build(lead)
        for tgt in ("tmax", "tmin"):
            truth = {s["date"]: s[tgt] for s in S}
            res = {n: walkforward(S, tgt, v) for n, v in names}
            res["sezonsko lokalno τ=60"] = walkforward(S, tgt, "", local_tau=60)
            A = {n: {d: abs(p - truth[d]) for d, p in r.items()} for n, r in res.items()}
            om = {s["date"]: abs(s["om_" + tgt] - s[tgt]) for s in S}
            dall = list(A["osnova"])
            dc = [d for d in dall if cold(d) and d >= "2025-11-01"]
            print(f"\n=== D+{lead} {tgt}: hladno obdobje (nov–feb) od 2025-11, n={len(dc)}; surov OM {mae(om, dc):.3f}")
            for n in A:
                g = boot(A[n], A["osnova"], dc) if n != "osnova" else None
                ex = f"  Δ {g[0]:+.3f} [{g[1]:+.3f}, {g[2]:+.3f}]" if g else ""
                print(f"  {n:24s} vse {mae(A[n], dall):.3f}  hladno {mae(A[n], dc):.3f}{ex}")


def run_adaptive():
    for lead in (1, 2, 3):
        S = build(lead)
        for tgt in ("tmax", "tmin"):
            truth = {s["date"]: s[tgt] for s in S}
            base = walkforward(S, tgt, "")
            A0 = {d: abs(p - truth[d]) for d, p in base.items()}
            dc = [d for d in A0 if cold(d) and d >= "2025-11-01"]
            print(f"\n=== D+{lead} {tgt}: popravek iz lastnih zadnjih napak (Δ MAE hladno; pozitivno = boljše)")
            for W in (7, 14, 30, 45):
                row = []
                for a in (0.3, 0.5, 0.8):
                    adj = {}
                    for d, p in base.items():
                        end = dt.date.fromisoformat(d) - dt.timedelta(days=lead + 1)
                        rs = [truth[x] - base[x] for i in range(W)
                              for x in [(end - dt.timedelta(days=i)).isoformat()] if x in base]
                        adj[d] = p + (a * st.mean(rs) if len(rs) >= 7 else 0.0)
                    A = {d: abs(p - truth[d]) for d, p in adj.items()}
                    g = boot(A, A0, dc)
                    row.append(f"α={a}: {g[0]:+.3f} [{g[1]:+.2f},{g[2]:+.2f}]")
                print(f"  okno {W:2d} d  " + " | ".join(row))


def run_band():
    def q80(zs):
        s = sorted(zs)
        return s[min(len(s) - 1, int(math.ceil(0.8 * len(s))) - 1)]
    for lead in (1, 2, 3):
        S = build(lead)
        for tgt in ("tmax", "tmin"):
            truth = {s["date"]: s[tgt] for s in S}
            P, SD = walkforward(S, tgt, "", with_sd=True)
            z = {d: abs(truth[d] - P[d]) / SD[d] for d in P}
            fit = [d for d in z if "2025-06-01" <= d < "2026-06-01"]
            test = [d for d in z if d >= "2026-11-01"]
            kc = q80([z[d] for d in fit if cold(d)]) / Z80
            kw = q80([z[d] for d in fit if not cold(d)]) / Z80
            cov = lambda K, ds: 100 * st.mean(z[d] <= Z80 * K for d in ds)
            allc = [d for d in z if cold(d)]
            allw = [d for d in z if not cold(d)]
            print(f"D+{lead} {tgt}: pokritost pri K=1,05: hladno {cov(1.05, allc):.0f} % (n={len(allc)}), toplo {cov(1.05, allw):.0f} % "
                  f"(n={len(allw)}) | K za 80 %: hladno {kc:.2f}, toplo {kw:.2f} | nov–dec 2026 (n={len(test)}): "
                  f"K=1,05 {cov(1.05, test):.0f} % → hladni K {cov(max(1.05, kc), test):.0f} %")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("variants", "all"):
        run_variants()
    if what in ("adaptive", "all"):
        run_adaptive()
    if what in ("band", "all"):
        run_band()
