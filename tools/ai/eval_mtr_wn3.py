#!/usr/bin/env python3
"""
tools/ai/eval_mtr_wn3.py — ali WeatherNext 3 doda informacijo k MTR (interno, nič ne gre na stran).

Vprašanje: če dejanski zamrznjeni napovedi MTR za jutri (forecast_verification.json, `meteorec`) dodamo napoved WN3
(data/wn3-forward-log.csv, D+1, celica na dnu doline), ali se napaka proti IREICA1 zmanjša?

Primerja tri linearne kombinacije, vse z navzkrižnim preverjanjem po tednih (cel teden izpuščen, da sosednji dnevi ne
uhajajo v učenje):
  A  meritev ≈ a·MTR + c                 (MTR s popravkom odmika; pošten primerjalni osnovni model)
  B  meritev ≈ a·MTR + b·WN3 + c         (MTR + WN3)
  C  meritev ≈ (MTR + WN3)/2 + c         (povprečje z enim parametrom, robustno ob malo dneh)
Razlika B − A in C − A: povprečje parnih razlik |napaka| in 95-% interval iz bootstrapa po tednih.

Samo teki WN3 od izida (RELEASE_DATE), samo D+1 (MTR je zamrznjen le za D+1). Ob < 60 dneh poročilo ne sklepa.
To je predpreizkus: pravi vhod v MTR (train_recica_mos.py) potrebuje walk-forward po mesecih na daljšem nizu.

Usage: python3 tools/ai/eval_mtr_wn3.py [--md docs/analiza-wn3-mtr.md]
"""
import argparse
import csv
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from log_wn3 import RELEASE_DATE  # noqa: E402

MIN_DAYS = 60
BOOT = 2000


def load():
    h = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    v = json.load(open(os.path.join(ROOT, "forecast_verification.json"), encoding="utf-8"))
    wn3 = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "wn3-forward-log.csv"), encoding="utf-8")):
        if r["lead_days"] == "1" and r["issued_at"] >= RELEASE_DATE.isoformat():
            wn3[r["valid_at"]] = (float(r["tmax_c"]), float(r["tmin_c"]))
    rows = []
    for d, e in sorted(v.items()):
        m = e.get("meteorec") or {}
        o = h.get(d) or {}
        if d not in wn3 or m.get("tmax") is None or m.get("tmin") is None or o.get("src") == "era5":
            continue
        if o.get("tempHigh") is None or o.get("tempLow") is None:
            continue
        rows.append({"d": d, "mtr": (m["tmax"], m["tmin"]), "wn3": wn3[d], "obs": (o["tempHigh"], o["tempLow"])})
    return rows


def lstsq(X, y):
    """Najmanjši kvadrati z rahlim grebenom (λ = 1e-6), brez numpy."""
    n = len(X[0])
    A = [[sum(x[i] * x[j] for x in X) + (1e-6 if i == j else 0.0) for j in range(n)] for i in range(n)]
    b = [sum(x[i] * yy for x, yy in zip(X, y)) for i in range(n)]
    for i in range(n):  # Gauss
        p = max(range(i, n), key=lambda r: abs(A[r][i]))
        A[i], A[p], b[i], b[p] = A[p], A[i], b[p], b[i]
        for r in range(i + 1, n):
            f = A[r][i] / A[i][i]
            for c in range(i, n):
                A[r][c] -= f * A[i][c]
            b[r] -= f * b[i]
    w = [0.0] * n
    for i in reversed(range(n)):
        w[i] = (b[i] - sum(A[i][c] * w[c] for c in range(i + 1, n))) / A[i][i]
    return w


def feats(r, k, kind):
    m, w = r["mtr"][k], r["wn3"][k]
    if kind == "A":
        return [m, 1.0], 0.0
    if kind == "B":
        return [m, w, 1.0], 0.0
    return [1.0], (m + w) / 2.0       # C: samo odmik okoli povprečja


def week(d):
    import datetime
    y, wk, _ = datetime.date.fromisoformat(d).isocalendar()
    return f"{y}-{wk:02d}"


def cv_errors(rows, k, kind):
    """Absolutne napake po dnevih ob izpuščenem tednu."""
    weeks = sorted({week(r["d"]) for r in rows})
    err = {}
    for wk in weeks:
        tr = [r for r in rows if week(r["d"]) != wk]
        te = [r for r in rows if week(r["d"]) == wk]
        X, y = [], []
        for r in tr:
            x, off = feats(r, k, kind)
            X.append(x)
            y.append(r["obs"][k] - off)
        w = lstsq(X, y)
        for r in te:
            x, off = feats(r, k, kind)
            err[r["d"]] = abs(sum(a * b for a, b in zip(w, x)) + off - r["obs"][k])
    return err


def boot_diff(rows, ea, eb, seed=1):
    """Povprečje parnih razlik eb − ea in 95-% interval (bootstrap po tednih)."""
    byw = {}
    for r in rows:
        byw.setdefault(week(r["d"]), []).append(eb[r["d"]] - ea[r["d"]])
    weeks = list(byw)
    allv = [x for v in byw.values() for x in v]
    mean = sum(allv) / len(allv)
    rnd = random.Random(seed)
    ms = []
    for _ in range(BOOT):
        s = [x for _ in weeks for x in byw[rnd.choice(weeks)]]
        ms.append(sum(s) / len(s))
    ms.sort()
    return mean, ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT)]


def fmt(x):
    return f"{x:.2f}".replace(".", ",").replace("-", "−")


def report():
    rows = load()
    out = [f"## MTR + WeatherNext 3, D+1 ({len(rows)} dni, teki WN3 od {RELEASE_DATE.isoformat()})", ""]
    if not rows:
        return "\n".join(out + ["Ni skupnih dni."])
    out.append(f"Obdobje {rows[0]['d']} – {rows[-1]['d']}; navzkrižno preverjanje po tednih, bootstrap po tednih ({BOOT}×).")
    if len(rows) < MIN_DAYS:
        out += ["", f"**Premalo dni za sklep** (< {MIN_DAYS}); številke so samo usmeritev."]
    for k, name in ((0, "Tmax"), (1, "Tmin")):
        raw_mtr = sum(abs(r["mtr"][k] - r["obs"][k]) for r in rows) / len(rows)
        raw_wn3 = sum(abs(r["wn3"][k] - r["obs"][k]) for r in rows) / len(rows)
        e = {kind: cv_errors(rows, k, kind) for kind in "ABC"}
        mae = {kind: sum(v.values()) / len(v) for kind, v in e.items()}
        out += ["", f"**{name}** — surovo: MTR {fmt(raw_mtr)} °C, WN3 {fmt(raw_wn3)} °C", "",
                "| kombinacija | MAE (navzkrižno) | razlika do A (95 % interval) |", "|---|---|---|",
                f"| A: MTR s popravkom odmika | {fmt(mae['A'])} | — |"]
        for kind, label in (("B", "B: a·MTR + b·WN3 + c"), ("C", "C: (MTR + WN3)/2 + c")):
            m, lo, hi = boot_diff(rows, e["A"], e[kind])
            flag = " **izboljša**" if hi < 0 else (" **poslabša**" if lo > 0 else " (ni ločljivo od šuma)")
            out.append(f"| {label} | {fmt(mae[kind])} | {fmt(m)} ({fmt(lo)} … {fmt(hi)}){flag} |")
    out += ["", "Negativna razlika = kombinacija je bližje meritvi kot MTR sam. Bootstrap po tednih upošteva, da so sosednji "
                "dnevi soodvisni, a je pri ~14 tednih še vedno grob. Ni dokaz za vgradnjo v MTR; ta zahteva walk-forward po "
                "mesecih v `train_recica_mos.py` na daljšem nizu (realni teki WN3 rastejo vsak dan)."]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md")
    a = ap.parse_args()
    text = report()
    print(text)
    if a.md:
        open(os.path.join(ROOT, a.md), "w", encoding="utf-8").write(
            "# WeatherNext 3 kot dodatek k MTR (interno, predpreizkus)\n\nIzdelano z `python3 tools/ai/eval_mtr_wn3.py`.\n\n" + text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
