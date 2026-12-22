#!/usr/bin/env python3
"""
tools/build_bozic_karte.py — podatki za /bozicni-casovni-stroj/ (ROČNO, enkrat na leto, ko ARSO objavi novo karto).

ARSO objavlja karte višine snežne odeje 25. 12. ob 7. uri od leta 1961 kot slike PNG
(meteo.arso.gov.si/met/sl/climate/interesting-topics/christmas-maps/). Ta skripta iz barv prebere razred
(0–2, 2–5, 5–10, 10–20, 20–50, > 50 cm) v mreži 1 km (ista mreža je v slikah) in zapiše bozicni-casovni-stroj/karte.json.

  python3 tools/build_bozic_karte.py            # prenese manjkajoče slike v začasno mapo in zgradi JSON
  python3 tools/build_bozic_karte.py --cache X  # slike bere/shranjuje v X

Umestitev: sliki do 2018 in od 2019 imata različen okvir. Mreža (korak in zamik v pikslih) je določena iz robov barv,
povezava z lat/lon (Gauss-Krügerjeva projekcija) pa iz 9 mest, narisanih na karti; odstopanje je do približno 1 km.
Napisi, reke in mesta prekrivajo barvo: celica vzame večinsko barvo, povsem prekrita pa najbližjo sosednjo.
Neznana velikost slike ali neznana barva = napaka, ne ugibanje (nova karta ima lahko nov okvir ali paleto).
"""
import argparse
import json
import math
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "bozicni-casovni-stroj", "karte.json")
KRAJI = os.path.join(ROOT, "data", "bozic-kraji.json")
PAGE = "https://meteo.arso.gov.si/met/sl/climate/interesting-topics/christmas-maps/"
IMG = "https://meteo.arso.gov.si/uploads/probase/www/climate/image/sl/by_variable/snow/christmas-maps/v{}.png"

# barva → razred; ARSO je paleto med leti rahlo menjal, sredine razredov so iste
PAL = {
    (76, 230, 0): 0,
    (201, 207, 255): 1, (186, 207, 255): 1, (194, 212, 255): 1,
    (117, 176, 255): 2, (128, 176, 255): 2, (133, 180, 255): 2,
    (69, 120, 255): 3, (44, 118, 230): 3, (37, 120, 245): 3,
    (18, 92, 194): 4, (0, 88, 189): 4, (7, 91, 186): 4,
    (0, 38, 115): 5,
}
# okvir slike → korak mreže (px), zamik x, zamik y, premik v skupno mrežo (celice)
FRAMES = {
    (787, 552): (2.9695, 0.479, 1.0374, 0, 0),
    (776, 544): (2.9250, 0.881, 0.4026, 0, 0),
}
# TM (km) → piksel v okvirju 787 × 552 (linearno, iz mest na karti)
GEO_X = (2.94973504, -1072.42715132)
GEO_Y = (-2.94402612, 626.01412822)
TOP = 45            # naslov nad karto

# Druga karta ARSO: verjetnost snežne odeje ≥ 1 cm na božično jutro, 1981–2010 (upošteva relief). Karte po letih so do 2013
# gladke in ne ločijo dolin od hribov (Bovec je po njih bel vsak božič, tu pa 30–40 %); stran zato ob kraju pokaže obe
# številki in opozori na razkorak. Umestitev iz 11 mest na karti, odstopanje do približno 1 km.
PROB_IMG = "https://meteo.arso.gov.si/uploads/probase/www/climate/image/sl/by_variable/snow/christmas-snowcover-1cm.png"
PROB_SIZE = (2333, 1523)
PROB_X, PROB_Y = (8.7973676, -3206.53535), (-8.7413173, 1742.27152)
PROB_PAL = [(255, 229, 0), (232, 255, 140), (98, 235, 0), (0, 176, 29), (20, 255, 189),
            (0, 157, 214), (0, 51, 235), (94, 94, 255), (179, 180, 255), (222, 222, 255)]


def tm_km(lat, lon):
    """WGS84 → Gauss-Krüger (Slovenija), km; severna koordinata brez 5000 km."""
    a, f = 6378137.0, 1 / 298.257223563
    e2 = f * (2 - f)
    ep = e2 / (1 - e2)
    p, d = math.radians(lat), math.radians(lon - 15)
    n = a / math.sqrt(1 - e2 * math.sin(p) ** 2)
    t, c, q = math.tan(p) ** 2, ep * math.cos(p) ** 2, d * math.cos(p)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64) * p - (3 * e2 / 8 + 3 * e2 ** 2 / 32) * math.sin(2 * p)
             + 15 * e2 ** 2 / 256 * math.sin(4 * p))
    e = 500000 + .9999 * n * (q + (1 - t + c) * q ** 3 / 6)
    nn = .9999 * (m + n * math.tan(p) * (q * q / 2 + (5 - t + 9 * c) * q ** 4 / 24)) - 5e6
    return e / 1000, nn / 1000


def cell_of(lat, lon):
    """Kraj → (vrstica, stolpec) v polni mreži okvirja 787 × 552."""
    e, n = tm_km(lat, lon)
    p, ox, oy, _, _ = FRAMES[(787, 552)]
    return math.floor((GEO_Y[0] * n + GEO_Y[1] - oy) / p), math.floor((GEO_X[0] * e + GEO_X[1] - ox) / p)


def read_grid(path):
    """Slika → števci pikslov (vrstice, stolpci, razred)."""
    im = Image.open(path).convert("RGB")
    if im.size not in FRAMES:
        raise SystemExit(f"✗ {path}: neznan okvir {im.size}; določi mrežo in jo dodaj v FRAMES")
    p, ox, oy, dr, dc = FRAMES[im.size]
    a = np.asarray(im).astype(np.int32)
    key = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    cnt = np.zeros((190, 270, 6), int)
    known = 0
    for (r, g, b), cls in PAL.items():
        yy, xx = np.where(key == ((r << 16) | (g << 8) | b))
        ok = yy >= TOP
        yy, xx = yy[ok], xx[ok]
        known += len(yy)
        rr = np.floor((yy + .5 - oy) / p).astype(int) + dr
        cc = np.floor((xx + .5 - ox) / p).astype(int) + dc
        np.add.at(cnt, (rr, cc, cls), 1)
    if known < 150000:
        raise SystemExit(f"✗ {path}: prepoznanih je samo {known} pikslov; nova paleta? Dopolni PAL")
    return cnt


def fill_holes(mask):
    """Luknje (napisi, mesta) v notranjosti = država."""
    out = np.zeros_like(mask)
    st = [(0, 0)]
    out[0, 0] = True
    h, w = mask.shape
    while st:
        r, c = st.pop()
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < h and 0 <= b < w and not mask[a, b] and not out[a, b]:
                out[a, b] = True
                st.append((a, b))
    return ~out


def nearest_fill(g, mask):
    """Celice brez barve dobijo najbližjo znano (širjenje po korakih)."""
    g = g.copy()
    while True:
        miss = np.argwhere(mask & (g < 0))
        if not len(miss):
            return g
        new = []
        for r, c in miss:
            v = [g[a, b] for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1),
                                      (r + 1, c + 1), (r - 1, c - 1), (r + 1, c - 1), (r - 1, c + 1))
                 if 0 <= a < g.shape[0] and 0 <= b < g.shape[1] and mask[a, b] and g[a, b] >= 0]
            if v:
                new.append((r, c, max(set(v), key=v.count)))
        if not new:
            raise SystemExit("✗ celice brez sosede z barvo")
        for r, c, v in new:
            g[r, c] = v


def encode(vals, base=6):
    """RLE, en znak na niz enakih: 35 + razred + base · (dolžina − 1); znak ostane pod 126. Isto bere stroj.js."""
    longest = 90 // base
    out, i = [], 0
    while i < len(vals):
        j = i
        while j < len(vals) and vals[j] == vals[i] and j - i < longest:
            j += 1
        out.append(chr(35 + int(vals[i]) + base * (j - i - 1)))
        i = j
    return "".join(out)


def decode(s, base=6):
    out = []
    for ch in s:
        k = ord(ch) - 35
        out += [k % base] * (k // base + 1)
    return out


def prob_grid(path, shape):
    """Verjetnostna karta → razred 0–9 (desetine odstotka) po celicah skupne mreže; −1, kjer barve ni."""
    im = Image.open(path).convert("RGB")
    if im.size != PROB_SIZE:
        raise SystemExit(f"✗ {path}: neznana velikost {im.size}")
    a = np.asarray(im).astype(np.int32)
    p, ox, oy, _, _ = FRAMES[(787, 552)]
    cnt = np.zeros(shape + (10,), int)
    for cls, rgb in enumerate(PROB_PAL):
        yy, xx = np.where((a == rgb).all(-1))
        ok = ~((xx > 1860) & (yy > 700))            # legenda
        yy, xx = yy[ok], xx[ok]
        e, n = (xx + .5 - PROB_X[1]) / PROB_X[0], (yy + .5 - PROB_Y[1]) / PROB_Y[0]
        cc = np.floor((GEO_X[0] * e + GEO_X[1] - ox) / p).astype(int)
        rr = np.floor((GEO_Y[0] * n + GEO_Y[1] - oy) / p).astype(int)
        np.add.at(cnt, (rr, cc, cls), 1)
    return np.where(cnt.sum(-1) > 0, cnt.argmax(-1), -1)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (snow-maps)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(tempfile.gettempdir(), "arso-bozic"))
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    years = sorted({int(y) for y in re.findall(r"christmas-maps/v(\d{4})\.png", fetch(PAGE).decode("utf-8", "replace"))})
    if years != list(range(1961, years[-1] + 1)):
        raise SystemExit(f"✗ niz let ni sklenjen: {years}")
    cnts = {}
    for y in years:
        p = os.path.join(a.cache, f"v{y}.png")
        if not os.path.exists(p):
            data = fetch(IMG.format(y))
            with open(p, "wb") as f:
                f.write(data)
        cnts[y] = read_grid(p)

    # maska: celica je v državi, če ima v prvem okvirju barvo na vsaj 40 % površine v vsaj enem letu
    old = [y for y in years if y <= 2018]
    mask = fill_holes(np.max([cnts[y].sum(-1) for y in old], axis=0) >= 3.5)
    rows, cols = np.where(mask)
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    m = mask[r0:r1, c0:c1]
    maps, whole = [], {}
    for y in years:
        c = cnts[y]
        g = np.where(c.sum(-1) > 0, c.argmax(-1), -1)
        g = nearest_fill(np.where(mask, g, -1), mask)[r0:r1, c0:c1]
        whole[y] = g
        s = encode(g[m])
        assert decode(s) == g[m].tolist()
        maps.append(s)
    flat = m.ravel().astype(int)
    runs, cur, n = [], 0, 0
    for v in flat:
        if v == cur:
            n += 1
        else:
            runs.append(n)
            cur, n = v, 1
    runs.append(n)

    idx = np.full(m.shape, -1)
    idx[m] = np.arange(m.sum())
    places = []
    for name, lat, lon in json.load(open(KRAJI, encoding="utf-8"))["kraji"]:
        r, c = cell_of(lat, lon)
        r, c = r - r0, c - c0
        if not (0 <= r < m.shape[0] and 0 <= c < m.shape[1]) or not m[r, c]:
            near = np.argwhere(m)
            d = ((near - (r, c)) ** 2).sum(1)
            if d.min() > 8:
                raise SystemExit(f"✗ {name} je izven karte ({math.sqrt(d.min()):.1f} km)")
            r, c = near[d.argmin()]
        places.append([name, int(idx[r, c])])
    pp = os.path.join(a.cache, "verjetnost.png")
    if not os.path.exists(pp):
        with open(pp, "wb") as f:
            f.write(fetch(PROB_IMG))
    prob = nearest_fill(np.where(mask, prob_grid(pp, mask.shape), -1), mask)[r0:r1, c0:c1]
    ps = encode(prob[m], 10)
    assert decode(ps, 10) == prob[m].tolist()
    out = {"vir": "Agencija Republike Slovenije za okolje", "vir_url": PAGE, "od": years[0], "do": years[-1],
           "w": int(m.shape[1]), "h": int(m.shape[0]), "n": int(m.sum()), "maska": runs, "karte": maps, "verjetnost": ps, "kraji": places}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ {OUT}: {years[0]}–{years[-1]}, mreža {out['w']} × {out['h']}, {out['n']} celic, {len(places)} krajev, {os.path.getsize(OUT) // 1024} kB")


if __name__ == "__main__":
    main()
