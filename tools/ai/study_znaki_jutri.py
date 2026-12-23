#!/usr/bin/env python3
"""
Kaj današnji dan na postaji pove o jutrišnjem? (docs/analiza-znaki-jutri.md)

1. ZNAKI: 16 vnaprej določenih znakov dneva D x 6 izidov dneva D+1. Pričakovana pogostost je
   klimatologija istega letnega časa (+-30 dni, ista delitev let), ne letno povprečje.
   Iskanje: dnevi do 31. 12. 2023, popravek za večkratno preizkušanje (Benjamini-Hochberg 5 %).
   Potrditev: samo najdeni znaki na 2024-2026 (isti predznak, p < 0,05).
   Negotovost: bločni bootstrap (14-dnevni bloki), ker so sosednji dnevi odvisni.
2. ALI POSTAJA KAJ DODA MODELU: logistična regresija, učenje samo na preteklosti (mesečni koraki),
   Brier na istih dneh: klimatologija / samo postaja / samo modeli / modeli + postaja.

Uporablja samo zunanje meritve. Dnevi `src=era5` so izločeni. Tlak ima 5.-6. 8. 2022 stopnico
(~8,9 hPa, preverjeno s Celjem), v history.json popravljeno 23. 12. 2026; uporabi se samo SPREMEMBA tlaka, brez teh dveh dni.

usage: study_znaki_jutri.py [--boot N]
"""
import argparse, json, os
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPLIT = pd.Timestamp("2024-01-01")
STEP = ("2022-08-05", "2022-08-06")
MODELS = ["best_match", "ecmwf_ifs025", "gfs_seamless", "icon_seamless"]
rng = np.random.default_rng(42)


def load():
    h = pd.DataFrame(json.load(open(os.path.join(ROOT, "history.json")))).T
    h.index = pd.to_datetime(h.index)
    h = h[h.src != "era5"].drop(columns=["src"]).apply(pd.to_numeric)
    return h.reindex(pd.date_range(h.index.min(), h.index.max()))


def flag(cond, *need):
    """Pogoj kot 0/1; kjer manjka vhod, NaN (ne False)."""
    ok = pd.concat(need, axis=1).notna().all(axis=1)
    return cond.astype(float).where(ok)


def signs(h):
    dp = h.pressureAvg.diff()
    dp[pd.date_range(*STEP)] = np.nan
    dt, dd = h.tempAvg.diff(), h.dewptAvg.diff()
    rng_ = h.tempHigh - h.tempLow
    dry = h.precipTotal < 0.2
    dry7 = h.precipTotal.rolling(7, min_periods=7).max()
    wet3 = h.precipTotal.rolling(3, min_periods=3).min()
    return {
        "tlak padel ≥ 5 hPa": flag(dp <= -5, dp),
        "tlak padel ≥ 10 hPa": flag(dp <= -10, dp),
        "tlak padel ≥ 5 hPa, danes suho": flag((dp <= -5) & dry, dp, h.precipTotal),
        "tlak zrasel ≥ 5 hPa": flag(dp >= 5, dp),
        "tlak zrasel ≥ 10 hPa": flag(dp >= 10, dp),
        "danes dež ≥ 1 mm": flag(h.precipTotal >= 1, h.precipTotal),
        "tretji deževni dan zapored": flag(wet3 >= 1, wet3),
        "suho že 7 dni": flag(dry7 < 0.2, dry7),
        "razpon temperature ≥ 15 °C": flag(rng_ >= 15, rng_),
        "razpon temperature ≤ 5 °C": flag(rng_ <= 5, rng_),
        "dan ≥ 3 °C toplejši od včeraj": flag(dt >= 3, dt),
        "dan ≥ 3 °C hladnejši od včeraj": flag(dt <= -3, dt),
        "rosišče zraslo ≥ 4 °C": flag(dd >= 4, dd),
        "rosišče padlo ≥ 4 °C": flag(dd <= -4, dd),
        "sunek ≥ 40 km/h": flag(h.windgustHigh >= 40, h.windgustHigh),
        "povprečna vlaga ≥ 95 %": flag(h.humidityAvg >= 95, h.humidityAvg),
    }


def outcomes(h):
    n = h.shift(-1)
    cold = pd.Series(h.index.month, h.index).isin([10, 11, 12, 1, 2, 3, 4])
    return {
        "dež ≥ 1 mm": flag(n.precipTotal >= 1, n.precipTotal),
        "dež ≥ 10 mm": flag(n.precipTotal >= 10, n.precipTotal),
        "zmrzal (okt–apr)": flag(n.tempLow <= 0, n.tempLow).where(cold),
        "sunek ≥ 30 km/h": flag(n.windgustHigh >= 30, n.windgustHigh),
        "ohladitev ≥ 5 °C": flag(n.tempHigh - h.tempHigh <= -5, n.tempHigh, h.tempHigh),
        "otoplitev ≥ 5 °C": flag(n.tempHigh - h.tempHigh >= 5, n.tempHigh, h.tempHigh),
    }


def climatology(y, half=30):
    """Pogostost izida v +-half dneh letnega časa, brez istega leta (leto se ne oceni samo s sabo)."""
    doy, yr, v = y.index.dayofyear.values, y.index.year.values, y.values
    out = np.full(len(y), np.nan)
    for i in range(len(y)):
        d = np.abs(doy - doy[i]); d = np.minimum(d, 365 - d)
        m = (d <= half) & (yr != yr[i]) & ~np.isnan(v)
        if m.sum() >= 30:
            out[i] = v[m].mean()
    return pd.Series(out, y.index)


def block_boot(num, den, boot, block=14):
    """Bootstrap razmerja vsot (num/den) po blokih dni."""
    k = len(num) // block
    a = np.add.reduceat(num[:k * block], np.arange(0, k * block, block))
    b = np.add.reduceat(den[:k * block], np.arange(0, k * block, block))
    ix = rng.integers(0, k, (boot, k))
    bs = b[ix].sum(1)
    return a[ix].sum(1)[bs > 0] / bs[bs > 0]


def test_pair(s, y, clim, mask, boot):
    ok = (mask & s.notna() & y.notna() & clim.notna()).values
    on = ok & (s.values == 1)
    n = int(on.sum())
    if n < 20:
        return None
    ex = np.where(on, np.nan_to_num(y.values - clim.values), 0.0)
    eff = ex.sum() / n
    b = block_boot(ex, on.astype(float), boot)
    p = min(1.0, 2 * max(1 / len(b), min((b <= 0).mean(), (b >= 0).mean())))
    return dict(n=n, freq=y.values[on].mean(), clim=clim.values[on].mean(), eff=eff,
                lo=np.quantile(b, .025), hi=np.quantile(b, .975), p=p)


def part1(h, boot):
    S, Y = signs(h), outcomes(h)
    early = pd.Series(h.index < SPLIT, h.index)
    rows = []
    for yn, y in Y.items():
        ce, cl = climatology(y.where(early)), climatology(y.where(~early))
        for sn, s in S.items():
            a = test_pair(s, y, ce, early, boot)
            if a:
                rows.append(dict(znak=sn, izid=yn, a=a, b=test_pair(s, y, cl, ~early, boot)))
    rows.sort(key=lambda r: r["a"]["p"])
    m, cut = len(rows), -1
    for i, r in enumerate(rows):
        if r["a"]["p"] <= 0.05 * (i + 1) / m:
            cut = i
    found = rows[:cut + 1]
    for r in found:
        b = r["b"]
        r["ok"] = bool(b and b["p"] < 0.05 and np.sign(b["eff"]) == np.sign(r["a"]["eff"]))
    print(f"\n## 1. Znaki\npreizkušenih {m}, najdenih {len(found)}, potrjenih {sum(r['ok'] for r in found)}\n")
    print("| znak danes | izid jutri | do 2023: n, pogostost (običajno) | 2024–26: n, pogostost (običajno) | razlika 2024–26 [95 %] | potrjen |")
    print("|---|---|---|---|---|---|")
    for r in sorted(found, key=lambda r: (not r["ok"], r["izid"], -abs(r["b"]["eff"]) if r["b"] else 0)):
        a, b = r["a"], r["b"]
        late = f"{b['n']}, {b['freq']:.0%} ({b['clim']:.0%}) | {b['eff']*100:+.0f} [{b['lo']*100:+.0f}, {b['hi']*100:+.0f}]" if b else "premalo dni | "
        print(f"| {r['znak']} | {r['izid']} | {a['n']}, {a['freq']:.0%} ({a['clim']:.0%}) | {late} | {'da' if r['ok'] else 'ne'} |")
    print("\nPadec tlaka in jutrišnji dež (vsa leta skupaj, opisno):\n")
    dry, y, c = h.precipTotal < 0.2, Y["dež ≥ 1 mm"], climatology(Y["dež ≥ 1 mm"])
    dp = h.pressureAvg.diff(); dp[pd.date_range(*STEP)] = np.nan
    for lab, mask in (("danes suho", dry), ("danes moker dan", h.precipTotal >= 1)):
        for nm, k in (("padec ≥ 5", dp <= -5), ("sprememba < 5", dp.abs() < 5), ("rast ≥ 5", dp >= 5)):
            on = mask & k & y.notna()
            print(f"  {lab}, {nm} hPa: n={on.sum()}, dež jutri {y[on].mean():.0%} (običajno {c[on].mean():.0%})")
    return S, Y


def logit(X, y, lam=1.0):
    w = np.zeros(X.shape[1]); R = lam * np.eye(X.shape[1]); R[0, 0] = 1e-6
    for _ in range(40):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - y) + R @ w
        st = np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + R, g)
        w -= st
        if np.abs(st).max() < 1e-7:
            break
    return w


def walk(X, y, start):
    """Učenje samo na dneh pred mesecem, ki ga napovedujemo."""
    out = pd.Series(np.nan, X.index)
    for m in pd.date_range(start, X.index.max(), freq="MS"):
        # izid dneva D je znan šele dan pozneje, zato zadnji dan pred mesecem ne gre v učenje
        tr, te = X.index < m - pd.Timedelta(days=1), (X.index >= m) & (X.index < m + pd.offsets.MonthBegin(1))
        if te.sum() == 0:
            continue
        mu, sd = X[tr].mean(), X[tr].std().replace(0, 1)
        f = lambda Z: np.c_[np.ones(len(Z)), ((Z - mu) / sd).values]
        out[te] = 1 / (1 + np.exp(-np.clip(f(X[te]) @ logit(f(X[tr]), y[tr].values), -30, 30)))
    return out


def part2(h, Y, boot):
    f = pd.read_csv(os.path.join(ROOT, "data", "forecast-archive.csv"), parse_dates=["valid_at"])
    f = f[(f.lead_days == 1) & f.model.isin(MODELS)]
    F = pd.DataFrame(index=h.index)
    for v in ("tmax_c", "tmin_c", "precip_mm"):
        p = f.pivot_table(index="valid_at", columns="model", values=v)
        p.index = p.index - pd.Timedelta(days=1)          # napoved za D+1 pripišemo dnevu D
        for m in MODELS:
            F[f"{v}_{m}"] = np.sqrt(p[m].clip(lower=0)) if v == "precip_mm" else p[m]
    dp = h.pressureAvg.diff(); dp[pd.date_range(*STEP)] = np.nan
    a = 2 * np.pi * h.index.dayofyear / 365.25
    Z = pd.DataFrame({"sin": np.sin(a), "cos": np.cos(a)}, h.index)
    P = pd.DataFrame({"tl": h.tempLow, "th": h.tempHigh, "ta": h.tempAvg, "td": h.dewptAvg, "rh": h.humidityAvg,
                      "sr": np.sqrt(h.precipTotal), "dp": dp, "swing": h.pressureHigh - h.pressureLow,
                      "g": h.windgustHigh, "sun": h.solarHigh, "dt": h.tempAvg.diff(), "dd": h.dewptAvg.diff()})
    print("\n## 2. Ali postaja kaj doda modelu?\n")
    print("| izid jutri | dni (izidov) | klimatologija | samo postaja | samo modeli | modeli + postaja | dobitek postaje [95 %] |")
    print("|---|---|---|---|---|---|---|")
    for yn, pre in (("dež ≥ 1 mm", "precip"), ("dež ≥ 10 mm", "precip"), ("zmrzal (okt–apr)", "tmin"),
                    ("ohladitev ≥ 5 °C", "tmax"), ("sunek ≥ 30 km/h", "")):
        y = Y[yn]
        FM = F[[c for c in F if c.startswith(pre)]]
        if yn.startswith("ohl"):
            FM = FM.sub(h.tempHigh, axis=0)               # napovedana sprememba proti današnjemu maksimumu
        ok = y.notna() & Z.notna().all(axis=1) & P.notna().all(axis=1) & FM.notna().all(axis=1)
        y0, start = y[ok], "2025-06-01"
        # postaja sama ima daljši niz; klimatologija iz let pred testnim obdobjem
        oks = y.notna() & P.notna().all(axis=1)
        pr = {"s": walk(pd.concat([Z, P], axis=1)[oks], y[oks], start).reindex(y0.index),
              "m": walk(pd.concat([Z, FM], axis=1)[ok], y0, start),
              "ms": walk(pd.concat([Z, FM, P], axis=1)[ok], y0, start),
              "c": walk(Z[y.notna()], y[y.notna()], start).reindex(y0.index)}
        t = pd.DataFrame(pr).dropna(); yy = y0[t.index]
        br = {k: (t[k] - yy) ** 2 for k in t}
        b = block_boot((br["m"] - br["ms"]).values, np.ones(len(yy)), boot)
        q = [f"{br[k].mean():.3f}" for k in ("c", "s", "m", "ms")]
        if not pre:                                       # arhiv napovedi nima vetra: modela ni s čim primerjati
            b = block_boot((br["c"] - br["s"]).values, np.ones(len(yy)), boot)
            print(f"| {yn} | {len(yy)} ({int(yy.sum())}) | {q[0]} | {q[1]} | – | – | proti klimatologiji {(br['c']-br['s']).mean():+.4f} "
                  f"[{np.quantile(b,.025):+.4f}, {np.quantile(b,.975):+.4f}] |")
            continue
        gain = (br["m"] - br["ms"]).mean()
        print(f"| {yn} | {len(yy)} ({int(yy.sum())}) | {' | '.join(q)} | {gain:+.4f} [{np.quantile(b,.025):+.4f}, {np.quantile(b,.975):+.4f}] |")


def auc(x, y):
    r = pd.Series(x).rank().values
    n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def part3(h):
    """Zmrzal iz večernega (dnevnega povprečnega) rosišča: preprosta tabela, okt–apr."""
    n = h.shift(-1)
    s = h.index.month.isin([10, 11, 3, 4]) & h.dewptAvg.notna() & n.tempLow.notna()
    d = pd.DataFrame({"td": h.dewptAvg, "f": (n.tempLow <= 0).astype(float), "late": h.index >= SPLIT})[s]
    d["b"] = pd.cut(d.td, [-20, -4, -2, 0, 2, 4, 6, 30])
    print("\n## 3. Rosišče danes in zmrzal naslednje jutro (samo okt, nov, mar, apr)\n")
    t = d.pivot_table(index="b", columns="late", values="f", aggfunc=["mean", "count"], observed=True).round(2)
    print(t.to_string())
    # AUC: kako dobro ena sama številka loči noči z zmrzaljo (nižja vrednost -> zmrzal)
    q = pd.DataFrame({"rosišče danes": h.dewptAvg, "najnižja danes": h.tempLow, "povprečna danes": h.tempAvg,
                      "najvišja danes": h.tempHigh})[s]
    for lab, m in (("do 2023", ~d.late), ("2024-26", d.late)):
        y = d.f[m].values
        print(lab, {c: round(auc(-q[c][m].values, y), 3) for c in q}, "n =", len(y))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    H = load()
    print(f"Dni: {H.tempAvg.notna().sum()} ({H.index.min():%Y-%m-%d} – {H.index.max():%Y-%m-%d}), s tlakom {H.pressureAvg.notna().sum()}")
    _, Y = part1(H, a.boot)
    part2(H, Y, a.boot)
    part3(H)
