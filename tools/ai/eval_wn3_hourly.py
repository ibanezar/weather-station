#!/usr/bin/env python3
"""
tools/ai/eval_wn3_hourly.py — WeatherNext 3: napaka temperature po vodilnih časih v URAH proti urnim meritvam IREICA1.

Viri:
  data/wn3-hourly-log.csv      — urni dnevnik WN3 (tools/log_wn3.py --hourly): ensemblsko povprečje + p10/p90, tek 00/06/12/18 UTC
  data/hourly-observations.csv — urne meritve IREICA1 (samo zunanja temperatura; notranjih polj se ne bere)

Ocena po razredih vodilnega časa (ure): 1–6, 7–12, 13–24, 25–48, 49–72, 73–120. Za vsak razred: število parov, MAE, pristranskost
(napoved − meritev), RMSE, pokritost pasu p10–p90 (pri dobro umerjenem pasu ~80 %) in primerjava z dvema izhodiščema:
  - persistenca: zadnja izmerjena ura ob izidu teka (nič ne pozna dnevnega hoda: pri dolgih vodilnih časih slaba);
  - dnevni hod: povprečna meritev IZ CELOTNEGA vzorca za isto lokalno uro (v vzorcu, torej je izhodišče rahlo ugodno).
Parna razlika MAE (WN3 − izhodišče) ima interval ±1,96 SE; je optimističen (sosednje ure so soodvisne), zato razlike, ki jih interval
ne vključuje, štejejo za »nakazano«, ne dokazano. Ocena je smiselna šele z dovolj dnevi (privzeto vsaj `MIN_DAYS` različnih dni
veljavnosti na razred); pod mejo poročilo to pove in številk ne tolmači.

Primerjava z Open-Meteo/MTR po urah NI mogoča: urnih napovedi teh virov za nazaj nimamo (glej docs/weathernext3.md).

Čas meritve: vrstica `valid_at_local` = HH:00 se primerja z napovedjo, veljavno ob tej uri (UTC → Europe/Ljubljana). Ali je meritev
trenutna vrednost ali povprečje ure, iz zapisa ni razvidno; razlika je znotraj ±0,5 h in je pri nočni/dnevni spremembi nekaj desetink °C.

Usage: python3 tools/ai/eval_wn3_hourly.py [--md docs/analiza-wn3-urno.md]
"""
import argparse
import csv
import datetime
import math
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import log_wn3 as W  # noqa: E402

BINS = [(1, 6), (7, 12), (13, 24), (25, 48), (49, 72), (73, 120)]
MIN_DAYS = 20
TZL = ZoneInfo(W.TZ)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_obs(path=os.path.join(ROOT, "data", "hourly-observations.csv")):
    """{'YYYY-MM-DDTHH' lokalno: temp_c}; samo vrstice s kakovostjo `ok` (»partial« = ura z manjkajočimi 5-min zapisi)."""
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            t = _f(r.get("temp_c"))
            if t is None or r.get("quality_flag") != "ok":
                continue
            out[r["valid_at_local"][:13]] = t
    return out


def local_hour(valid_utc):
    """'YYYY-MM-DDTHH' (UTC) → 'YYYY-MM-DDTHH' (lokalno) in lokalna ura (int)."""
    t = datetime.datetime.strptime(valid_utc, "%Y-%m-%dT%H").replace(tzinfo=datetime.timezone.utc).astimezone(TZL)
    return t.strftime("%Y-%m-%dT%H"), t.hour


def diurnal_mean(obs):
    acc = {}
    for k, v in obs.items():
        acc.setdefault(int(k[11:13]), []).append(v)
    return {h: sum(v) / len(v) for h, v in acc.items()}


def build_pairs(rows, obs):
    """Pari (napoved, meritev) z izhodišči. rows = vrstice urnega dnevnika; vrne seznam slovarjev."""
    dm = diurnal_mean(obs)
    pairs = []
    for r in rows:
        lead = int(r["lead_h"])
        key, hr = local_hour(r["valid_at"])
        y = obs.get(key)
        if y is None:
            continue
        init_key, _ = local_hour(r["init_time"])
        pers = obs.get(init_key)
        pairs.append({"lead": lead, "day": key[:10], "fc": float(r["temp_c"]), "p10": float(r["temp_p10_c"]),
                      "p90": float(r["temp_p90_c"]), "obs": y, "pers": pers, "clim": dm.get(hr)})
    return pairs


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _se(xs):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1) / n)


def evaluate(pairs, bins=BINS, min_days=MIN_DAYS):
    out = []
    for lo, hi in bins:
        ps = [p for p in pairs if lo <= p["lead"] <= hi]
        days = {p["day"] for p in ps}
        row = {"bin": f"+{lo}…{hi} h", "n": len(ps), "days": len(days), "ok": len(days) >= min_days}
        if ps:
            e = [p["fc"] - p["obs"] for p in ps]
            row["mae"] = _mean([abs(x) for x in e])
            row["bias"] = _mean(e)
            row["rmse"] = math.sqrt(_mean([x * x for x in e]))
            row["cover"] = _mean([1.0 if p["p10"] <= p["obs"] <= p["p90"] else 0.0 for p in ps])
            for name in ("pers", "clim"):
                sub = [p for p in ps if p[name] is not None]
                d = [abs(p["fc"] - p["obs"]) - abs(p[name] - p["obs"]) for p in sub]
                row[name] = {"n": len(sub), "mae_base": _mean([abs(p[name] - p["obs"]) for p in sub]) if sub else None,
                             "diff": _mean(d), "se": _se(d)}
        out.append(row)
    return out


def fmt(x, nd=2):
    return "–" if x is None else f"{x:.{nd}f}".replace(".", ",")


def report(rows_eval, n_inits, first, last):
    L = [f"WeatherNext 3: napaka temperature po vodilnih časih v urah ({n_inits} tekov, veljavnost {first} … {last})", ""]
    L.append(f"{'razred':<12}{'n':>7}{'dnevi':>7}{'MAE':>7}{'bias':>7}{'RMSE':>7}{'p10–p90':>9}   {'proti persistenci':<26}{'proti dnevnemu hodu':<26}")
    for r in rows_eval:
        if not r["n"]:
            L.append(f"{r['bin']:<12}{0:>7}")
            continue

        def cmp(k):
            c = r[k]
            if c["diff"] is None:
                return "–"
            s = f"{fmt(c['diff'])} ± {fmt(1.96 * c['se']) if c['se'] is not None else '–'}"
            return s

        L.append(f"{r['bin']:<12}{r['n']:>7}{r['days']:>7}{fmt(r['mae']):>7}{fmt(r['bias']):>7}{fmt(r['rmse']):>7}"
                 f"{fmt(100 * r['cover'], 0) + ' %':>9}   {cmp('pers'):<26}{cmp('clim'):<26}"
                 + ("" if r["ok"] else f"  (< {MIN_DAYS} dni: brez sklepa)"))
    L += ["", "Razlika = MAE WN3 − MAE izhodišča (negativno = WN3 bolje), ± 1,96 SE parnih razlik (optimistično: sosednje ure so soodvisne).",
          "Dnevni hod je povprečje celotnega vzorca za isto lokalno uro (izhodišče v vzorcu, torej rahlo ugodno).",
          "Pas p10–p90 bi pri umerjenem ansamblu zajel ~80 % meritev; ansambel ima običajno preozek pas."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", help="zapiši poročilo kot markdown (docs/…)")
    a = ap.parse_args()
    rows, inits = W.load_hourly()
    if not rows:
        print("data/wn3-hourly-log.csv je prazen ali ga ni: najprej poženi wn3-log.yml (mode=hourly)")
        return 1
    obs = load_obs()
    pairs = build_pairs(rows, obs)
    if not pairs:
        print("ni parov napoved–meritev (obdobji se ne prekrivata)")
        return 1
    ev = evaluate(pairs)
    days = sorted({p["day"] for p in pairs})
    txt = report(ev, len(inits), days[0], days[-1])
    print(txt)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("# WeatherNext 3 po vodilnih časih v urah\n\nSamodejno: `python3 tools/ai/eval_wn3_hourly.py --md …`\n\n```\n" + txt + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
