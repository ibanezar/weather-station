#!/usr/bin/env python3
"""Enkratno: višina snežne odeje 15. februarja 1952 za 292 krajev → sneg-1952/kraji.json.

Vir: ARSO, G. Vertačnik s sod., Vremenske skrajnosti v Sloveniji v obdobju 1948–2018, 3. del (2020):
slika 5 (karta razredov) in preglednici 1 in 4 (meritve postaj). Karto izvleče:
  pdfimages -f 6 -l 6 -all porocilo.pdf m      (slika 1386 × 937)
Raba: python3 tools/build_sneg_1952.py m-xxx.png
Lega karte je umerjena s pikami mest (KONTROLA); preverba so postaje iz preglednice, ki v umeritvi niso uporabljene.
"""
import json, sys
import numpy as np
from PIL import Image
from pathlib import Path
R = Path(__file__).resolve().parents[1]
# legenda: barva → (od, do) cm
MEJE = [(0, 3), (3, 10), (10, 20), (20, 40), (40, 80), (80, 120), (120, 200), (200, 300)]
# meritve postaj: ime, lat, lon, 12. 2., 15. 2. (najvišja v teh dneh; preglednica 4 samo druga vrednost), kraj na strani ali None
POSTAJE = [
    ("Rateče", 46.497, 13.713, 90, 240), ("Bovec", 46.338, 13.552, 66, 188), ("Bled", 46.369, 14.114, 58, 180), ("Idrija", 46.002, 14.028, 72, 201),
    ("Železniki", 46.225, 14.172, 74, 200), ("Kobarid", 46.247, 13.579, 65, 189), ("Ribnica", 45.738, 14.728, 5, 128), ("Vrhnika", 45.966, 14.295, 47, 168),
    ("Rakitna", 45.893, 14.426, 63, 171), ("Žiri", 46.045, 14.107, 71, 176), ("Kočevje", 45.643, 14.863, 39, 141), ("Ljubljana", 46.0655, 14.5124, 48, 146),
    ("Postojna", 45.7722, 14.1973, 10, 94), ("Gornji Grad", 46.296, 14.808, 49, 130), ("Celje", 46.236, 15.226, None, 78), ("Maribor", 46.539, 15.645, 46, 88),
    ("Slovenj Gradec", 46.49, 15.111, None, 100), ("Most na Soči", 46.153, 13.744, 51, 154),
]


DAN16 = ("Celje", "Maribor", "Slovenj Gradec")          # tu je v preglednici 4 najvišja odeja izmerjena 16. 2., ne 15. 2.
KONTROLA = {"Murska Sobota": (1181, 141), "Maribor": (966.7, 207.5), "Ravne na Koroškem": (683, 213.5), "Kranjska Gora": (190, 245.5), "Ptuj": (1061.5, 286.8), "Bled": (327, 317.5), "Kranj": (428.5, 395.9),
            "Celje": (807.5, 402.3), "Kamnik": (534.3, 406.5), "Tolmin": (166.8, 427.5), "Ljubljana": (488.2, 510), "Idrija": (287.5, 538), "Nova Gorica": (128, 565.5), "Krško": (905.3, 566.5), "Grosuplje": (553, 569),
            "Novo mesto": (766.7, 663.5), "Postojna": (365.2, 677.5), "Kočevje": (638.5, 758.3), "Črnomelj": (779, 798.5), "Ilirska Bistrica": (376.5, 802.3), "Koper": (158.5, 810.8)}
BARVE = [(255, 242, 242), (225, 194, 242), (199, 152, 235), (177, 122, 230), (156, 92, 224), (132, 63, 217), (111, 34, 212), (60, 0, 138)]


def tm(lat, lon):   # prečna Mercatorjeva projekcija okoli 15° (kot državna mreža), km
    f, d = np.radians(lat), np.radians(np.asarray(lon) - 15); B = np.cos(f) * np.sin(d)
    return 6378 * np.arctanh(B), 6378 * np.arctan2(np.tan(f), np.cos(d))


def main(pot):
    im = np.asarray(Image.open(pot).convert("RGB")).astype(int); K = json.loads((R / "kurenti/leta.json").read_text())["kraji"]; L = {k[0]: k for k in K}
    im_k = [n for n in KONTROLA if n in L]; X, Y = tm(np.array([L[n][1] for n in im_k]), np.array([L[n][2] for n in im_k])); P = np.array([KONTROLA[n] for n in im_k]); A = np.c_[X, Y, np.ones(len(X))]
    ok = np.ones(len(X), bool)
    for _ in range(3):
        M = np.linalg.lstsq(A[ok], P[ok], rcond=None)[0]; e = np.hypot(*(A @ M - P).T); ok = e < 6
    print("umeritev: px napaka", dict(zip(im_k, e.round(1).tolist())))
    B = np.array(BARVE); raz = np.abs(im[:, :, None, :] - B).sum(3); C = np.where(raz.min(2) < 12, raz.argmin(2), -1)

    def razred(lat, lon):   # razred na mestu kraja; pike, reke in napisi nimajo barve legende, zato velja najbližja obarvana okolica (večina v 7 px)
        x, y = tm(lat, lon); u, v = np.array([x, y, 1]) @ M; u, v = int(round(float(u))), int(round(float(v)))
        for r in (5, 9, 14, 20, 30):
            q = C[max(0, v - r):v + r + 1, max(0, u - r):u + r + 1]; q = q[q >= 0]
            if len(q) > 12: return int(np.bincount(q).argmax())
        return None
    print("preverba s postajami (karta proti meritvi):")
    for n, la, lo, a, b in POSTAJE:
        r = razred(la, lo); o = MEJE[r]; print(f"  {n:15s} {b:4d} cm  karta {o}  {'✓' if o[0] <= b <= o[1] else '✗'}")
    izm = {p[0]: p for p in POSTAJE}; out = []
    for k in K:
        r = razred(k[1], k[2]); m = izm.get(k[0]); out.append([k[0], k[1], k[2], k[3], r, m[4] if m else None, m[3] if m else None] + ([16] if k[0] in DAN16 else []))
    print("brez razreda:", [o[0] for o in out if o[4] is None]); print("razredi:", np.bincount([o[4] for o in out if o[4] is not None]).tolist())
    (R / "sneg-1952").mkdir(exist_ok=True); (R / "sneg-1952/kraji.json").write_text(json.dumps({"dan": "1952-02-15", "meje": MEJE, "kraji": out}, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main(sys.argv[1])
