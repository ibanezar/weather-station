#!/usr/bin/env python3
"""
tools/generate_sonce_ursidi_cards.py -- kartice 1080×1350 za FB/IG objavi člankov (isti slog kot ostale kartice, ROČNO orodje, ni v workflowu):

  Sonce v dolini (blog/sonce-v-dolini-najkrajsi-dan-1221.html, 21. 12. 2026)
    1 ure     -- ure sonca po krajih proti koledarju (7 krajev)
    2 kdaj    -- kdaj sije: prvi in zadnji žarek na časovni osi (z odseki)
    3 solcava -- 60 dni brez sonca: sonce opoldne proti grebenu in obdobje na koledarju
  Ursidi (blog/ursidi-luna-radiant-1222.html, 22. 12. 2026)
    1 vrh     -- višina lune in radianta čez noč, vrh ob 23.00 in ura pred zoro
    2 primerjava -- 23.00 proti 5.00 (radiant, luna, idealna frekvenca)
    3 temno   -- koliko neba je brez lune: ravno obzorje proti hribu na Rečici

Vse številke so iz ISTEGA izračuna kot članka (generate_*_post.build_article se zažene, zato veljajo iste varovalke).
Izračun ob jasnem nebu, ne meritev. Notranjih meritev ne uporablja. Na FB/IG ne objavlja.

Usage:
    python3 tools/generate_sonce_ursidi_cards.py [--out-dir DIR] [--only sonce|ursidi]
"""
import datetime
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_vrh_sezone_card_variants as cv  # noqa: E402   (pisave, platno, glava, panel)
import generate_sonce_solsticij_post as gs  # noqa: E402
import generate_ursidi_post as gu  # noqa: E402
import nebo_efemeride as ne  # noqa: E402
import sonce_animacija as sa  # noqa: E402
import sonce_horizont as sh  # noqa: E402
import ursidi_animacija as ua  # noqa: E402

ROOT = cv.ROOT
W, H, PAD = cv.W, cv.H, cv.PAD
font, text_w, canvas, header, panel = cv.font, cv.text_w, cv.canvas, cv.header, cv.panel
B, R = cv.B, cv.R
WHITE, MUTED, DIM, PANEL, LINE, GREY = cv.WHITE, cv.MUTED, cv.DIM, cv.PANEL, cv.LINE, cv.GREY
SUN, ORG, MOON, NIGHT = (251, 191, 36), (251, 146, 60), (226, 232, 240), (79, 108, 190)
SUN_SLUG, UR_SLUG = "sonce-v-dolini-najkrajsi-dan-1221", "ursidi-luna-radiant-1222"
NB = " "


def nb(s):
    return s.replace(" h ", f"{NB}h ").replace(" min", f"{NB}min").replace(" °", f"°")


def badge(d, text, col, ink, y=196):
    f = font(B, 24)
    w = text_w(d, text, f) + 40
    d.rounded_rectangle((PAD, y, PAD + w, y + 46), radius=23, fill=col)
    d.text((PAD + 20, y + 9), text, font=f, fill=ink)


def footer(d, line1, line2, y=1214):
    d.text((PAD, y), line1, font=font(B, 30), fill=WHITE)
    d.text((PAD, y + 46), line2, font=font(R, 27), fill=DIM)
    d.text((PAD, y + 84), "Grafi in podatki: meteorec.si/blog", font=font(R, 27), fill=DIM)


def head(d, l1, l2, col, big, sub1, sub2, big_size=170):
    d.text((PAD, 268), l1, font=font(B, 76), fill=WHITE)
    d.text((PAD, 360), l2, font=font(B, 76), fill=col)
    d.text((PAD, 470), big, font=font(B, big_size), fill=WHITE)
    d.text((PAD, 676), sub1, font=font(R, 34), fill=MUTED)
    d.text((PAD, 722), sub2, font=font(R, 34), fill=MUTED)


def hm(m):
    m = int(m) % 1440
    return f"{m // 60}.{m % 60:02d}"


def sun_segments(p):
    """Odseki sonca (minute od polnoči) 21. 12. v kraju p: ista maska kot sonce_horizont.day_profile (vidno sonce nad obzorjem)."""
    unix, _ = sh._day_unix(sa.DATE)
    elev, az = sh.sun_position(p["lat"], p["lon"], unix)
    flat = elev > sh.SUN_RISE_DEG
    vis = ((elev - sh.SUN_RISE_DEG) > np.maximum(sh.horizon_at(p["horizon"], az), 0.0)) & flat
    return [(int(a), int(b)) for a, b in ne.segments(vis)]


def stats_sun():
    art = gs.build_article()                          # varovalke: pade, če trditve ne držijo
    D = sa.build_data()
    hz = sh.load_horizons()
    by = {p["id"]: p for p in hz["places"]}
    ids = {"Rečica": "recica", "Nazarje": "nazarje", "Mozirje": "mozirje", "Ljubno": "ljubno-ob-savinji", "Luče": "luce", "Gornji Grad": "gornji-grad", "Solčava": "solcava"}
    segs = {}
    for r in D["rows"]:
        p = by.get(ids.get(r["n"]))
        assert p, r["n"]
        s = sun_segments(p) if r["min"] else []
        assert abs(sum(b - a for a, b in s) - r["min"]) <= 2, (r["n"], s, r["min"])      # isti izračun kot v članku
        segs[r["n"]] = s
    run = sa.zero_run_around(by["solcava"])
    back = run[1] + datetime.timedelta(days=1)
    fd = sh.day_profile(by["solcava"]["lat"], by["solcava"]["lon"], by["solcava"]["horizon"], datetime.date(sa.DATE.year, back.month, back.day))
    return {"art": art, "D": D, "segs": segs, "run": run, "back": back, "fd": fd, "noon": D["noon"]}


def s1(S):
    D, rows = S["D"], S["D"]["rows"]
    rec = next(r for r in rows if r["n"] == "Rečica")
    img, d = canvas()
    header(img, d, "sonce v dolini, 21. december", thumb=False)
    badge(d, "IZRAČUN ZA JASNO NEBO", SUN, (40, 28, 0))
    head(d, "Koledar obljublja več,", "dolina da manj.", SUN, nb(sa.dur(rec["min"])),
         "sonca na Rečici na najkrajši dan v letu", f"Po koledarju bi ga bilo {nb(sa.dur(D['flatMin']))} (ravno obzorje)")
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    items = [("Koledar", D["flatMin"], GREY, None)] + [(r["n"], r["min"], SUN if r["n"] == "Rečica" else (200, 150, 40), r) for r in rows]
    gx0, gx1, gy0, gy1 = PAD + 250, W - PAD - 200, y0 + 28, y1 - 28
    X = lambda v: gx0 + (gx1 - gx0) * v / D["flatMin"]
    rh = (gy1 - gy0) / len(items)
    for i, (nm, v, col, r) in enumerate(items):
        cy = gy0 + rh * i + rh / 2
        d.text((PAD + 30, cy - 14), nm, font=font(B, 26), fill=WHITE)
        if v:
            d.rounded_rectangle((gx0, cy - 15, max(X(v), gx0 + 4), cy + 15), radius=7, fill=col)
        d.text((X(v) + 12, cy - 14), nb(sa.dur(v)) if v else "0", font=font(B, 26), fill=WHITE if v else SUN)
    footer(d, "Ure sonca 21. decembra, izračun za jasno nebo", "Teren: Copernicus DEM, sonce: NOAA. Ni meritev in ne napoved.")
    return img


def s2(S):
    D, rows, segs = S["D"], S["D"]["rows"], S["segs"]
    rec = next(r for r in rows if r["n"] == "Rečica")
    luc = next(r for r in rows if r["n"] == "Luče")
    img, d = canvas()
    header(img, d, "sonce v dolini, 21. december", thumb=False)
    badge(d, "IZRAČUN ZA JASNO NEBO", SUN, (40, 28, 0))
    head(d, "Kdaj sonce", "pride do vas?", SUN, f"{hm(rec['first'])}–{hm(rec['last'])}",
         "prvi in zadnji žarek na Rečici", f"V Lučah le {hm(luc['first'])}–{hm(luc['last'])}, v Solčavi sonca ni", big_size=150)
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    t0, t1 = 7 * 60, 16 * 60 + 30
    gx0, gx1, gy0, gy1 = PAD + 250, W - PAD - 40, y0 + 34, y1 - 70
    X = lambda m: gx0 + (gx1 - gx0) * (m - t0) / (t1 - t0)
    for h in range(8, 17, 2):
        d.line((X(h * 60), gy0 - 6, X(h * 60), gy1), fill=LINE, width=1)
        t = str(h)
        d.text((X(h * 60) - text_w(d, t, font(R, 22)) / 2, gy1 + 14), t, font=font(R, 22), fill=DIM)
    items = [("Koledar", [(D["flat"][0] * 60 if D["flat"][0] < 24 else D["flat"][0], D["flat"][1] * 60 if D["flat"][1] < 24 else D["flat"][1])], GREY)]
    items = [("Koledar", [(int(round(D["flat"][0])), int(round(D["flat"][1])))], GREY)] + [(r["n"], segs[r["n"]], SUN if r["n"] == "Rečica" else (200, 150, 40)) for r in rows]
    rh = (gy1 - gy0) / len(items)
    for i, (nm, ss, col) in enumerate(items):
        cy = gy0 + rh * i + rh / 2
        d.text((PAD + 30, cy - 14), nm, font=font(B, 26), fill=WHITE)
        d.rounded_rectangle((gx0, cy - 2, gx1, cy + 2), radius=2, fill=(30, 36, 54))
        for a, b in ss:
            d.rounded_rectangle((X(a), cy - 15, X(b), cy + 15), radius=7, fill=col)
        if not ss:
            d.text((gx0 + 10, cy - 14), "sonce ne preseže grebena", font=font(R, 24), fill=SUN)
    footer(d, "Prvi in zadnji žarek 21. decembra (ura)", "Gornji Grad: dva odseka. Izračun za jasno nebo, ni meritev.")
    return img


def s3(S):
    run, noon, back, fd = S["run"], S["noon"], S["back"], S["fd"]
    n = run[2]
    img, d = canvas()
    header(img, d, "sonce v dolini, Solčava", thumb=False)
    badge(d, "IZRAČUN ZA JASNO NEBO", SUN, (40, 28, 0))
    head(d, "V Solčavi sonce", "dva meseca ne posije.", SUN, f"{n} dni",
         f"od {gs.dm(run[0])} do {gs.dm(run[1])} je greben na jugu višji od sonca",
         f"Prvi dan s soncem: {gs.dm(back)}, {gs.hh(fd['first'])}–{gs.hh(fd['last'])} ({nb(sa.dur(fd['sun_min']))})")
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    d.text((PAD + 34, y0 + 26), "Opoldne 21. decembra, višina nad obzorjem", font=font(R, 24), fill=MUTED)
    gx0, gx1 = PAD + 190, W - PAD - 120
    X = lambda v: gx0 + (gx1 - gx0) * v / 30
    for i, (nm, v, col) in enumerate((("Sonce", noon["el"], SUN), ("Greben", noon["ridge"], GREY))):
        cy = y0 + 92 + i * 56
        d.text((PAD + 34, cy - 14), nm, font=font(B, 26), fill=WHITE)
        d.rounded_rectangle((gx0, cy - 16, X(v), cy + 16), radius=7, fill=col)
        d.text((X(v) + 12, cy - 14), f"{sa.nf(v, 0)}°", font=font(B, 26), fill=WHITE)
    d.text((PAD + 34, y0 + 228), "Dnevi brez sonca na koledarju", font=font(R, 24), fill=MUTED)
    start = datetime.date(sa.DATE.year, 11, 1)
    span = (datetime.date(sa.DATE.year + 1, 3, 1) - start).days
    sx0, sx1, sy = PAD + 34, W - PAD - 34, y0 + 300
    SX = lambda dt: sx0 + (sx1 - sx0) * ((dt - start).days) / span
    d.rounded_rectangle((sx0, sy - 22, sx1, sy + 22), radius=10, fill=(30, 36, 54))
    r0 = run[0]
    r0 = datetime.date(sa.DATE.year if r0.month >= 11 else sa.DATE.year + 1, r0.month, r0.day)
    r1 = run[1]
    r1 = datetime.date(sa.DATE.year if r1.month >= 11 else sa.DATE.year + 1, r1.month, r1.day)
    d.rounded_rectangle((SX(r0), sy - 22, SX(r1 + datetime.timedelta(days=1)), sy + 22), radius=10, fill=SUN)
    for mm, lab in ((11, "nov."), (12, "dec."), (1, "jan."), (2, "feb.")):
        dt = datetime.date(sa.DATE.year + (1 if mm < 3 else 0), mm, 1)
        d.line((SX(dt), sy + 28, SX(dt), sy + 44), fill=DIM, width=2)
        d.text((SX(dt) + 6, sy + 48), lab, font=font(R, 22), fill=DIM)
    xs = SX(datetime.date(sa.DATE.year, 12, 21))
    d.line((xs, sy - 22, xs, sy + 22), fill=(40, 28, 0), width=4)
    d.text((xs + 10, sy - 14), "21. 12.", font=font(B, 26), fill=(40, 28, 0))
    footer(d, "Obdobje brez sonca v Solčavi (točka na 644 m)", "Izračun za jasno nebo. Domačije više na pobočju imajo drugačno obzorje.")
    return img


def stats_ur():
    gu.build_article()                                # varovalke
    D = ua.build_data()
    X = gu.hills_extra(D)
    return {"D": D, "X": X}


def u1(S):
    D = S["D"]
    k = int(round(D["ill"] * 100))
    img, d = canvas()
    header(img, d, "Ursidi, noč 22. → 23. december", thumb=False)
    badge(d, "IZRAČUN, NE MERITEV", ORG, (40, 20, 0))
    head(d, "Vrh ob 23.00,", "luna pa skoraj do zore.", ORG, f"{k}{NB}%", "osvetljenost lune (IMO navaja 96 %)",
         f"Radiant ob 23.00: {ua.nf(D['win']['peak']['ra'], 0)}° visoko, luna {ua.nf(D['win']['peak']['moon'], 0)}°", big_size=190)
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    gx0, gx1, gy0, gy1 = PAD + 70, W - PAD - 30, y0 + 70, y1 - 70
    X = lambda m: gx0 + (gx1 - gx0) * m / D["span"]
    Y = lambda a: gy0 + (gy1 - gy0) * (90 - a) / 90
    for a in (0, 30, 60, 90):
        d.line((gx0, Y(a), gx1, Y(a)), fill=LINE, width=1)
        d.text((PAD + 22, Y(a) - 12), str(a), font=font(R, 22), fill=DIM)
    for m in (0, 120, 240, 360, 480, 600, 720):
        t = hm(18 * 60 + m)
        d.text((X(m) - text_w(d, t, font(R, 22)) / 2, gy1 + 16), t, font=font(R, 22), fill=DIM)
    for key, col in (("moonAlt", MOON), ("raAlt", ORG)):
        pts = [(X(i * D["step"]), Y(max(v, 0))) for i, v in enumerate(D[key])]
        d.line(pts, fill=col, width=6, joint="curve")
    for m, lab in ((D["peakMin"], "vrh 23.00"), (660, "5.00")):
        d.line((X(m), gy0 - 14, X(m), gy1), fill=WHITE, width=2)
        d.text((X(m) - text_w(d, lab, font(B, 22)) / 2, gy0 - 44), lab, font=font(B, 22), fill=WHITE)
    d.text((gx0 + 10, y0 + 20), "višina nad obzorjem (°)", font=font(R, 22), fill=MUTED)
    d.text((gx0 + 24, gy1 - 78), "luna", font=font(B, 26), fill=MOON)
    d.text((gx0 + 24, gy1 - 44), "radiant", font=font(B, 26), fill=ORG)
    footer(d, "Višina lune in radianta na Rečici, 18.00–8.00", "Ravno obzorje. Roj: IMO (ZHR 10, vrh 22. 12. ob 22 h UT).")
    return img


def u2(S):
    D = S["D"]
    wp, wd = D["win"]["peak"], D["win"]["dawn"]
    img, d = canvas()
    header(img, d, "Ursidi, noč 22. → 23. december", thumb=False)
    badge(d, "IZRAČUN, NE MERITEV", ORG, (40, 20, 0))
    head(d, "Pred zoro je", "boljše kot ob vrhu.", ORG, f"{ua.nf(wp['moon'], 0)}° → {ua.nf(wd['moon'], 0)}°",
         "višina lune ob 23.00 in ob 5.00", f"Radiant se v tem času dvigne z {ua.nf(wp['ra'], 0)}° na {ua.nf(wd['ra'], 0)}°", big_size=150)
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    cx = [PAD + 330, PAD + 650]
    d.text((cx[0], y0 + 26), "ob 23.00", font=font(B, 30), fill=WHITE)
    d.text((cx[1], y0 + 26), "ob 5.00", font=font(B, 30), fill=ORG)
    rows = [("Radiant", f"{ua.nf(wp['ra'], 0)}°", f"{ua.nf(wd['ra'], 0)}°"),
            ("Luna", f"{ua.nf(wp['moon'], 0)}°", f"{ua.nf(wd['moon'], 0)}°"),
            ("Idealno na uro", f"{ua.nf(wp['rate'], 0)}", f"{ua.nf(wd['rate'], 0)}")]
    for i, (nm, a, b) in enumerate(rows):
        cy = y0 + 130 + i * 112
        d.line((PAD + 30, cy - 46, W - PAD - 30, cy - 46), fill=LINE, width=1)
        d.text((PAD + 34, cy - 18), nm, font=font(B, 30), fill=WHITE)
        d.text((cx[0], cy - 28), a, font=font(B, 56), fill=WHITE)
        d.text((cx[1], cy - 28), b, font=font(B, 56), fill=ORG)
    footer(d, "Radiant, luna in idealna frekvenca ob dveh urah", "Idealno = ZHR × sin(višina radianta): ne upošteva lune. Ni napoved.")
    return img


def u3(S):
    D, X_ = S["D"], S["X"]
    dark_hills = X_["dark_hills"]
    dawn = ua.clock(D["dark"][-1][1])
    hidden = ua.clock(X_["hidden_from"])
    dusk = D["dark"][0][0]
    img, d = canvas()
    header(img, d, "Ursidi, noč 22. → 23. december", thumb=False)
    badge(d, "IZRAČUN, NE MERITEV", ORG, (40, 20, 0))
    head(d, "Temnega neba brez", "lune skoraj ni.", ORG, f"{dark_hills}{NB}min", "astronomske noči brez lune na Rečici",
         f"Hrib zakrije luno ob {hidden}, astronomska zora je ob {dawn}")
    y0, y1 = 790, 1190
    panel(d, y0, y1)
    gx0, gx1, gy0 = PAD + 310, W - PAD - 40, y0 + 80
    X = lambda m: gx0 + (gx1 - gx0) * m / D["span"]
    moon_up = [(a * D["step"], b * D["step"]) for a, b in ne.segments(np.array(D["moonAlt"]) > ne.RISE_DEG)]
    dark = [(a, b) for a, b in D["dark"]]
    rows = [("Astronomska noč", dark, NIGHT), ("Luna, ravno obzorje", moon_up, MOON),
            ("Luna na Rečici", [(a, min(b, X_["hidden_from"])) for a, b in moon_up if a < X_["hidden_from"]], MOON)]
    for m in (0, 120, 240, 360, 480, 600, 720, 840):
        t = hm(18 * 60 + m)
        d.line((X(m), gy0 - 12, X(m), gy0 + 3 * 80 - 10), fill=LINE, width=1)
        d.text((X(m) - text_w(d, t, font(R, 20)) / 2, gy0 + 3 * 80 + 4), t, font=font(R, 20), fill=DIM)
    for i, (nm, segs, col) in enumerate(rows):
        cy = gy0 + 30 + i * 80
        d.text((PAD + 30, cy - 14), nm, font=font(B, 24), fill=WHITE)
        for a, b in segs:
            d.rounded_rectangle((X(a), cy - 18, X(b), cy + 18), radius=8, fill=col)
    a, b = X_["hidden_from"], D["dark"][-1][1]
    d.rounded_rectangle((X(a), gy0 - 6, X(b), gy0 + 3 * 80 - 16), radius=8, outline=ORG, width=4)
    d.text((X(a) - 150, gy0 + 3 * 80 + 40), f"{dark_hills}{NB}min", font=font(B, 30), fill=ORG)
    footer(d, "Astronomska noč (sonce pod −18°) in luna nad obzorjem", "Obzorje na Rečici iz modela terena (Copernicus DEM, vključuje gozd).")
    return img


def main():
    out = sys.argv[sys.argv.index("--out-dir") + 1] if "--out-dir" in sys.argv else os.path.join(ROOT, "og")
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    jobs = []
    if only in (None, "sonce"):
        S = stats_sun()
        jobs += [(SUN_SLUG, n, fn, S) for n, fn in enumerate((s1, s2, s3), 1)]
    if only in (None, "ursidi"):
        U = stats_ur()
        jobs += [(UR_SLUG, n, fn, U) for n, fn in enumerate((u1, u2, u3), 1)]
    for slug, n, fn, S in jobs:
        p = os.path.join(out, f"{slug}-kartica-{n}.jpg")
        fn(S).save(p, quality=92)
        print("✓", p)


if __name__ == "__main__":
    main()
