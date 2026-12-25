#!/usr/bin/env python3
"""Dnevno vreme od 1950 za 292 krajev strani /rojstnodnevno-vreme/ iz urnih ERA5 in ERA5-Land (tools/era5_arhiv.py). Enkratno, ročno.

  python3 tools/era5_arhiv.py <mapa>
  python3 tools/rojstni_podatki.py <mapa> --preveri <mapa z GHCN .csv>   # napaka proti 14 postajam (samo za preverbo, meritev ne objavljamo)
  python3 tools/rojstni_podatki.py <mapa> --zapisi                       # rojstnodnevno-vreme/v/<celica>.bin in t/<kraj>.bin

Dan je krajevni (z zgodovinskim poletnim časom). Temperatura: štiri sosednje celice ERA5-Land, vsaka preračunana na višino kraja, nato popravek
po mesecih iz tools/rojstni_popravek.json (umerjen na postajah). Ostalo je iz celice ERA5 (25 km). To je izračun, ne meritev.
"""
import argparse, datetime as dt, glob, gzip, json, math, os, re, sys, unicodedata
from zoneinfo import ZoneInfo
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from era5_arhiv import OKNO, fs, VEDRO

TZ = ZoneInfo("Europe/Ljubljana")
POSTAJE = {  # GHCN-Daily: ime, lat, lon, višina (lega dopolnjena, ker jo GHCN zaokroži na 0,1°)
    "SIE00105938": ("Kredarica", 46.379, 13.849, 2514), "SIE00114956": ("Kočevje", 45.645, 14.850, 467),
    "SIE00115066": ("Nova vas", 45.773, 14.507, 722), "SIE00115076": ("Postojna", 45.766, 14.193, 533),
    "SIE00115106": ("Bilje", 45.896, 13.624, 55), "SIE00115126": ("Novo mesto", 45.802, 15.177, 220),
    "SIE00115136": ("Šmartno", 46.490, 15.111, 444), "SIE00115146": ("Brnik", 46.217, 14.473, 364),
    "SIE00115156": ("Maribor letališče", 46.479, 15.686, 264), "SIE00115166": ("Portorož", 45.475, 13.616, 2),
    "SIE00115186": ("Lisca", 46.068, 15.285, 943), "SIE00115196": ("Murska Sobota", 46.652, 16.191, 188),
    "SIE00115206": ("Rateče", 46.497, 13.713, 864), "SIM00014015": ("Ljubljana", 46.066, 14.517, 299)}
GRAD = 0.0065
KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPR = os.path.join(KOREN, "tools", "rojstni_popravek.json")


def visine(mapa):
    """Višina celic obeh mrež (static/HSURF), shranjena v mapi."""
    out = {}
    for k in OKNO:
        f = os.path.join(mapa, f"visina-{k}.npy")
        if not os.path.exists(f):
            from omfiles import OmFileReader
            g, la, ny, lo, nx = OKNO[k]
            i, j = round((la + 90) / g), round((lo + 180) / g)
            r = OmFileReader.from_fsspec(fs(), VEDRO + {"era5": "copernicus_era5", "land": "copernicus_era5_land"}[k] + "/static/HSURF.om")
            np.save(f, np.asarray(r[i:i + ny, j:j + nx]))
        out[k] = np.load(f)
    return out


def cosz(lat, lon, y, ur):
    """Kosinus zenitnega kota sredi ure pred oznako (sevanje je povprečje prejšnje ure)."""
    t = np.arange(ur) - .5
    d = t / 24
    g = 2 * np.pi * d / 365.25
    dek = .006918 - .399912 * np.cos(g) + .070257 * np.sin(g) - .006758 * np.cos(2 * g) + .000907 * np.sin(2 * g)
    eot = 229.18 * (.000075 + .001868 * np.cos(g) - .032077 * np.sin(g) - .014615 * np.cos(2 * g) - .040849 * np.sin(2 * g))
    ha = np.radians(((t % 24) * 60 + eot + 4 * lon) / 4 - 180)
    la = math.radians(lat)
    return np.sin(la) * np.sin(dek) + np.cos(la) * np.cos(dek) * np.cos(ha)


class Arhiv:
    """Vsa leta naenkrat: niz ur UTC od 1. 1. od_ 00 h in meje krajevnih dni (z zgodovinskim poletnim časom)."""

    def __init__(s, mapa):
        s.m, s.v = mapa, visine(mapa)
        s.leta = sorted(int(f[-8:-4]) for f in glob.glob(os.path.join(mapa, "t-????.npy")))
        assert s.leta == list(range(s.leta[0], s.leta[-1] + 1)), "manjka leto"
        s.od, z = dt.date(s.leta[0], 1, 1), dt.datetime(s.leta[0], 1, 1, tzinfo=dt.timezone.utc)
        n = (dt.date(s.leta[-1] + 1, 1, 1) - s.od).days
        s.dan = [s.od + dt.timedelta(i) for i in range(n)]
        g = [round((dt.datetime(d.year, d.month, d.day, tzinfo=TZ) - z).total_seconds() / 3600) for d in s.dan + [s.dan[-1] + dt.timedelta(1)]]
        s.g = np.array(g) + 2                                   # nizi imajo spredaj dve prazni uri
        s.mes = np.array([d.month - 1 for d in s.dan]); s.kdan = np.array([d.strftime("%Y%m%d") for d in s.dan])
        s.ok = {}
        for j in OKNO:
            sp = "t" if j == "land" else "rr"
            s.ok[j] = np.isfinite(np.load(os.path.join(mapa, f"{sp}-{s.leta[1]}.npy"), mmap_mode="r")[:, :, 100])

    def niz(s, v, i, j):
        r = [np.full(2, np.nan, "float32")]
        for y in s.leta:
            f = os.path.join(s.m, f"{v}-{y}.npy")
            ur = 8784 if y % 4 == 0 else 8760
            a = np.asarray(np.load(f, mmap_mode="r")[i, j]) if os.path.exists(f) else np.full(ur, np.nan, "float32")
            r.append(np.concatenate([a, np.full(ur - len(a), np.nan, "float32")]) if len(a) < ur else a[:ur])
        return np.concatenate(r)

    def celice(s, lat, lon, n=4):
        """Najbližje veljavne celice ERA5-Land: [(i, j, utež, višina)]."""
        g, la, ny, lo, nx = OKNO["land"]
        y, x, out = (lat - la) / g, (lon - lo) / g, []
        for i in range(max(0, int(y) - 1), min(ny, int(y) + 3)):
            for j in range(max(0, int(x) - 1), min(nx, int(x) + 3)):
                z = s.v["land"][i, j]
                if s.ok["land"][i, j] and np.isfinite(z) and z > -50:
                    out.append((math.hypot(i - y, (j - x) * math.cos(math.radians(lat))), i, j, float(z)))
        out = sorted(out)[:n]
        w = [1 / (r + .15) ** 2 for r, *_ in out]
        return [(i, j, a / sum(w), z) for a, (r, i, j, z) in zip(w, out)]

    def temp(s, lat, lon, h):
        """Urna temperatura na višini kraja in utežena višina uporabljenih celic."""
        C = s.celice(lat, lon)
        return sum(w * (s.niz("t", i, j) + GRAD * (z - h)) for i, j, w, z in C), sum(w * z for i, j, w, z in C)

    def skrajni(s, t):
        """Najnižja in najvišja krajevnega dne; dan z manjkajočo uro je NaN (prvi dan leta 1950 sme biti nepopoln)."""
        q = t.copy(); e = s.g[1] + 0; q[:e] = np.where(np.isnan(q[:e]), np.nanmean(q[e - 12:e + 12]), q[:e])
        g, k = s.g[:-1], s.g[-1]
        return np.minimum.reduceat(q[:k], g), np.maximum.reduceat(q[:k], g)

    def vsota(s, x, zamik=0):
        return np.add.reduceat(np.append(x, np.zeros(24))[:s.g[-1] + zamik], np.minimum(s.g[:-1] + zamik, s.g[-1]))

    def era(s, lat, lon):
        g, la, ny, lo, nx = OKNO["era5"]
        return round((lat - la) / g), round((lon - lo) / g)

    def deli(s, x, kaj="sum"):
        """4 deli krajevnega dne (0-6, 6-12, 12-18, 18-24); ob prestopu ure je prvi del uro krajši ali daljši."""
        g = s.g[:-1]; k = s.g[1:]
        m = np.stack([g, k - 18, k - 12, k - 6], 1).ravel()
        r = np.add.reduceat(np.nan_to_num(x[:s.g[-1]]), m).reshape(-1, 4)
        if kaj == "mean":
            r = r / np.diff(np.append(m, s.g[-1])).reshape(-1, 4)
        return r


def popravek(P, dz, mes, lat=None, lon=None, h=None):
    """Popravek (min, max) po mesecih: a + b * (višina kraja - višina celic) / 100; ob postaji še njen ostanek (okoli 6 km in 150 m višine)."""
    dz = max(-700., min(1500., dz)) / 100
    o = [np.array(P["min"]) @ [1, dz], np.array(P["max"]) @ [1, dz]]
    if lat is not None and P.get("ostanek"):
        w = [(math.exp(-((lat - q[0]) * 111 / 6) ** 2 / 2 - ((lon - q[1]) * 77 / 6) ** 2 / 2 - ((h - q[2]) / 150) ** 2 / 2), q) for q in P["ostanek"]]
        for k in (0, 1):
            o[k] = o[k] + sum(a * np.array(q[3 + k]) for a, q in w) / (.15 + sum(a for a, _ in w))
    return o[0][mes], o[1][mes]


def rep(tn, h):
    """Hud mraz model pretirava (na postajah pod 1500 m: pri -14 za 1,4, pri -18 za 2, pri -26 za 4 stopinje): dodatek k popravku najnižje."""
    return np.interp(tn, [-32, -26, -22, -18, -14, -10, -6], [6., 4.2, 2.6, 2., 1.4, .7, 0]) if h < 1500 else np.zeros(len(tn))


POLOVICI = (np.isin(np.arange(12), (3, 4, 5, 6, 7, 8)),)        # april-september proti ostalim


def dez(rr, A, P):
    """Dnevne padavine modela preslika na izmerjeno porazdelitev (model prepogosto rosi); ure dneva se pomnožijo z istim razmerjem."""
    r = np.nan_to_num(rr).copy(); d = A.vsota(r); f = np.ones(len(d))
    for pol in (0, 1):
        m = POLOVICI[0][A.mes] == bool(pol); x, y = P["dez"][pol]
        f[m] = np.interp(d[m], x, y, right=None) / np.maximum(d[m], 1e-6)
        v = m & (d > x[-1]); f[v] = y[-1] / x[-1]
    r[A.g[0]:A.g[-1]] *= np.repeat(np.minimum(f, 3), np.diff(A.g)); return r


def popravi(A, t, tn, tx, on, ox):
    """Popravljena urna temperatura: odmik prehaja od najnižje k najvišji uri dneva."""
    d = np.repeat(np.arange(len(tn)), np.diff(A.g)); q = t[A.g[0]:A.g[-1]]
    f = np.clip((q - tn[d]) / np.maximum(tx - tn, .5)[d], 0, 1)
    r = t.copy(); r[A.g[0]:A.g[-1]] = q + on[d] + (ox - on)[d] * f
    return r


def delez_snega(t):
    return np.clip((1.9 - t) / 1.4, 0, 1)


def odeja(A, rr, t):
    """Snežna odeja (cm) ob 7. uri: vodna vrednost z dnevnim taljenjem po stopinjah, posedanje snega. Preprost model, preverjen proti postajam."""
    r = np.nan_to_num(rr[:A.g[-1]]); q = np.nan_to_num(t[:A.g[-1]], nan=5.)
    sn = r * delez_snega(q); de = r - sn
    m7 = A.g[:-1] + 7
    S = np.add.reduceat(sn, m7 - 0)[:-1]; T = np.add.reduceat(np.maximum(q + .3, 0) * (.115 + .012 * de), m7)[:-1]
    out = np.zeros(len(m7)); w = h = 0.
    for i in range(len(S)):                                     # od 7. ure dneva i do 7. ure dneva i+1
        h = h * .93 + S[i] * .95; w += S[i]
        ta = min(w, T[i]); 
        if w > 0: h *= (w - ta) / w
        w -= ta; h = min(h, w * 1.0 if w < 5 else w * .8 + 1) if w > .3 else 0.
        out[i + 1] = max(h, w * .22)
    return out


def ghcn(pot, postaja, elementi=("TMAX", "TMIN", "PRCP", "SNWD")):
    out = {e: {} for e in elementi}
    for v in open(os.path.join(pot, postaja + ".csv")):
        p = v.rstrip("\n").split(",")
        if p[2] in out and not p[5]:
            out[p[2]][p[1]] = int(p[3])
    return out


def meritve(A, pot, id_):
    G = ghcn(pot, id_)
    v = lambda e, d: np.array([G[e].get(k, np.nan) for k in A.kdan], dtype=float) / d
    return {"tx": v("TMAX", 10), "tn": v("TMIN", 10), "rr": v("PRCP", 10), "sd": v("SNWD", 10)}


def prilagodi(V, brez=None):
    """Linearna prilagoditev odmika po mesecih na višinsko razliko; vsaka postaja šteje enako."""
    P = {}
    for k in ("min", "max"):
        P[k] = []
        for m in range(12):
            q = [(v["dz"] / 100, v["o" + k][m]) for i, v in V.items() if i != brez and np.isfinite(v["o" + k][m])]
            X = np.array([[1, a] for a, _ in q]); y = np.array([b for _, b in q])
            P[k].append([round(float(c), 3) for c in np.linalg.solve(X.T @ X + np.diag([0, 4.]), X.T @ y)])
    return P


def ostanki(P, V):
    """Kar po višinski premici na vsaki postaji še ostane (mesto, kotlina)."""
    return [[*POSTAJE[i][1:3], v["h"], *[[round(float(v["o" + k][m] - np.dot(P[k][m], [1, max(-7., min(15., v["dz"] / 100))])), 2) if np.isfinite(v["o" + k][m]) else 0. for m in range(12)] for k in ("min", "max")]] for i, v in V.items()]


def preslikava(A, V, brez=None):
    out = []
    for pol in (0, 1):
        a, b = [], []
        for i, v in V.items():
            if i == brez: continue
            ok = np.isfinite(v["M"]["rr"]) & (POLOVICI[0][A.mes] == bool(pol)) & np.isfinite(v["d7"]); a.append(v["d7"][ok]); b.append(v["M"]["rr"][ok])
        q = np.array([.3, .4, .5, .55, .6, .65, .7, .75, .8, .85, .9, .94, .97, .985, .995, .999]); x, y = np.quantile(np.concatenate(a), q), np.quantile(np.concatenate(b), q)
        x, y = np.append(0, x), np.append(0, y); k = np.append(True, np.diff(x) > 1e-3); out.append([[round(float(c), 2) for c in x[k]], [round(float(c), 2) for c in y[k]]])
    return out


def umeri(A, pot):
    V = {}
    for id_, (ime, la, lo, h) in POSTAJE.items():
        t, z = A.temp(la, lo, h); tn, tx = A.skrajni(t); M = meritve(A, pot, id_)
        rr = np.nan_to_num(A.niz("rr", *A.era(la, lo)))
        V[id_] = {"ime": ime, "h": h, "rr": rr, "d7": A.vsota(rr, 7), "dz": h - z, "t": t, "tn": tn, "tx": tx, "M": M,
                  "omin": np.array([np.nanmean((M["tn"] - tn)[A.mes == m]) for m in range(12)]),
                  "omax": np.array([np.nanmean((M["tx"] - tx)[A.mes == m]) for m in range(12)])}
    return V


def preveri(A, pot):
    """Napaka na postaji, ki pri umeritvi ni sodelovala (izpuščena ena)."""
    V = umeri(A, pot); E = {"min": [], "max": []}; R = []
    for i, v in V.items():
        if not np.isfinite(v["omin"]).any(): continue
        B = prilagodi(V, i); B["dez"] = preslikava(A, V, i); B["ostanek"] = ostanki(B, {k: q for k, q in V.items() if k != i})
        on, ox = popravek(B, v["dz"], A.mes, *POSTAJE[i][1:3], v["h"]); on = on + rep(v["tn"] + on, v["h"]); M = v["M"]
        a, b = v["tn"] + on - M["tn"], v["tx"] + ox - M["tx"]
        E["min"].append(np.nanmean(abs(a))); E["max"].append(np.nanmean(abs(b)))
        rr = dez(v["rr"], A, B); t = popravi(A, v["t"], v["tn"], v["tx"], on, ox)
        d7 = A.vsota(rr, 7)                                     # izmerjen dan padavin teče od 7. do 7. ure
        ok = np.isfinite(M["rr"]); w, W = d7[ok] >= 1, M["rr"][ok] >= 1
        sd = odeja(A, rr, t); ks = np.isfinite(M["sd"]); zim = np.isin(A.mes, (11, 0, 1, 2))
        s, S = sd[ks & zim], M["sd"][ks & zim]
        ujem = np.mean((s >= 1) == (S >= 1)) if len(S) else np.nan
        print(f"{v['ime']:18s}{v['h']:5d} m dz {v['dz']:+5.0f} | min {np.nanmean(a):+4.1f} MAE {E['min'][-1]:.1f} | max {np.nanmean(b):+4.1f} MAE {E['max'][-1]:.1f} | "
              f"mokri dan: ujema {np.mean(w == W) * 100:3.0f} %, delež {w.mean():.2f}/{W.mean():.2f}, vsota {d7[ok].sum() / M['rr'][ok].sum():.2f} | "
              f"odeja XII-III ujema {ujem * 100:3.0f} %, delež {np.mean(s >= 1) if len(S) else 0:.2f}/{np.mean(S >= 1) if len(S) else 0:.2f}, povpr. {np.mean(s) if len(S) else 0:.0f}/{np.mean(S) if len(S) else 0:.0f} cm")
        R.append((np.mean(w == W), ujem))
    r = np.array(R)
    I = {"maeMin": round(float(np.mean(E["min"])), 1), "maeMax": round(float(np.mean(E["max"])), 1), "moker": round(float(np.nanmean(r[:, 0])), 3), "odeja": round(float(np.nanmean(r[:, 1])), 3), "postaj": len(V)}
    print(I)
    P = prilagodi(V); P["ostanek"] = ostanki(P, V); P["dez"] = preslikava(A, V)
    return P, I


def zapisi(A, P, cilj):
    kraji = json.load(open(os.path.join(KOREN, "prvo-sonce", "kraji.json"), encoding="utf-8")); kraji = [{"ime": k[0], "lat": k[1], "lon": k[2], "m": k[4]} for k in kraji.get("kraji", kraji)]
    for m in ("v", "t"):
        os.makedirs(os.path.join(cilj, m), exist_ok=True)
    pisi = lambda ime, L: open(os.path.join(cilj, ime), "wb").write(gzip.compress(np.concatenate(L).astype("uint8").tobytes(), 9, mtime=0))
    V, Q, REF, vir, bajtov, seznam = {}, {}, {}, None, 0, []
    for q in kraji:
        c = A.era(q["lat"], q["lon"])
        if c not in V:
            g, la, ny, lo, nx = OKNO["era5"]; su = A.niz("rr", *c); rr = dez(su, A, P); V[c] = rr
            n = len(rr); mu = cosz(la + g * c[0], lo + g * c[1], A.leta[0], n - 2)
            dn = np.where(mu > .035, np.nan_to_num(A.niz("dr", *c)[2:]) / np.maximum(mu, .035), 0); so = np.concatenate([[0, 0], (dn > 120).astype(float)])
            ds = A.vsota(su); velja = np.isfinite(ds) & np.isfinite(A.vsota(A.niz("cc", *c)))
            velja[0] = True
            wg = np.nan_to_num(A.niz("wg", *c)); sun = np.maximum.reduceat(wg[:A.g[-1]], A.g[:-1])
            o = np.clip(np.round(A.deli(A.niz("cc", *c), "mean") / 100 * 7), 0, 7); p = np.digitize(A.deli(rr), [.2, 2, 6, 15])
            f = lambda x: np.where(velja, np.clip(np.round(x), 0, 254), 255)
            Q[c] = [f(16 * np.sqrt(np.nan_to_num(np.nansum(A.deli(rr), 1)))), f(4 * A.vsota(so)), f(sun / 3)] + [f(o[:, k] + 8 * p[:, k]) for k in range(4)]
            konec = int(np.nonzero(velja)[0][-1]) + 1; vir = konec if vir is None else min(vir, konec)
        rr = V[c]; t, z = A.temp(q["lat"], q["lon"], q["m"]); tn, tx = A.skrajni(t); on, ox = popravek(P, q["m"] - z, A.mes, q["lat"], q["lon"], q["m"]); on = on + rep(tn + on, q["m"]); u = popravi(A, t, tn, tx, on, ox)
        sn = np.nan_to_num(rr) * delez_snega(np.nan_to_num(u, nan=9.)); sd4, pd4 = A.deli(sn), A.deli(rr); zast = ((sd4 > pd4 * .5) & (sd4 >= .1)) @ np.array([1, 2, 4, 8])
        vel = np.isfinite(tn) & np.isfinite(tx); f = lambda x: np.where(vel, np.clip(np.round(np.nan_to_num(x)), 0, 254), 255)
        ime = goli(q["ime"])
        if c not in REF:                                       # prvi kraj celice je osnova, ostali zapišejo razliko (0,5 °C)
            REF[c] = [f(np.round((x + 45) * 2)) for x in (tn + on, tx + ox)]
        raz = [np.where(vel, np.clip(np.round((np.nan_to_num(x) + 45) * 2 - q0) + 127, 0, 254), 255) for x, q0 in zip((tn + on, tx + ox), REF[c])]
        od = odeja(A, rr, u)
        bajtov += pisi(f"t/{ime}.bin", raz + [f(24 * np.sqrt(sd4.sum(1))), f(np.digitize(od, [.5, 2, 5, 10, 20])), f(zast)])
        seznam.append([q["ime"], ime, round(q["lat"], 3), round(q["lon"], 3), round(q["m"]), f"{c[0]}-{c[1]}"])
    for c, L in Q.items():
        bajtov += pisi(f"v/{c[0]}-{c[1]}.bin", L + REF[c])
    json.dump({"od": str(A.od), "dni": len(A.dan), "do": str(A.dan[vir - 1]), "kraji": seznam}, open(os.path.join(cilj, "kraji.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(seznam)} krajev, {len(V)} celic, {bajtov / 1e6:.1f} MB, do {A.dan[vir - 1]}")


def goli(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", s.lower().replace("đ", "d")).encode("ascii", "ignore").decode()).strip("-")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("mapa"); p.add_argument("--preveri"); p.add_argument("--zapisi", action="store_true")
    o = p.parse_args(); A = Arhiv(o.mapa)
    if o.preveri:
        P, I = preveri(A, o.preveri)
        json.dump({"_": "Umerjeno na 14 postajah (rojstni_podatki.py --preveri): [a, b] po mesecih, popravek = a + b * (višina kraja - višina celic) / 100 m.", "napaka": I, **P}, open(POPR, "w", encoding="utf-8"), ensure_ascii=False)
    if o.zapisi:
        zapisi(A, json.load(open(POPR, encoding="utf-8")), os.path.join(KOREN, "rojstnodnevno-vreme"))
