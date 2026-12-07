#!/usr/bin/env python3
"""
tools/generate_mrzel_december_card.py -- kartica 1080×1350 (4:5, FB/IG feed) za članek
»Mrzel začetek decembra in obeti za naslednji teden« (6. 12. 2026; isti slog kot kartice »16 noči pod 5 °C«).

Številke so iz ISTEGA izračuna kot članek (`generate_mrzel_december_post.build_article` se zažene, zato veljajo iste
varovalke: če podatki trditve »najhladnejši začetek decembra« ne podpirajo več, kartica ne nastane).
Na FB/IG ne objavlja. Notranjih meritev ne uporablja (samo zunanji `tempAvg`/`tempLow`).

Usage:
    python3 tools/generate_mrzel_december_card.py [--out FILE]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_mrzel_december_post as post  # noqa: E402
import generate_vrh_sezone_card_variants as cv  # noqa: E402   (pisave, platno, glava, panel)

ROOT = post.ROOT
W, H, PAD = cv.W, cv.H, cv.PAD
font, text_w, canvas, header, panel = cv.font, cv.text_w, cv.canvas, cv.header, cv.panel
B, R = cv.B, cv.R
WHITE, MUTED, DIM, PANEL, LINE, GREY = cv.WHITE, cv.MUTED, cv.DIM, cv.PANEL, cv.LINE, cv.GREY
CYAN, AMBER = (34, 211, 238), (251, 191, 36)
OUT = os.path.join(ROOT, "og", f"{post.SLUG}-kartica.jpg")


def stats():
    Hh = post.load_history()
    post.build_article(Hh, post.load_snapshot())            # varovalke: pade, če trditve ne držijo
    avgs = []
    for y in post.YEARS + [2026]:
        ds = [f"{y}-12-{i:02d}" for i in range(1, 6)]
        avgs.append((y, sum(Hh[d]["tempAvg"] for d in ds) / 5))
    prev = [v for y, v in avgs if y < 2026]
    return {"avgs": avgs, "prev": sum(prev) / len(prev), "tmin": Hh["2026-12-02"]["tempLow"]}


def main():
    S = stats()
    avgs, prev, tmin = S["avgs"], S["prev"], S["tmin"]
    num = post.num
    img, d = canvas()
    header(img, d, "začetek decembra v Rečici", thumb=False)
    f = font(B, 24)
    w = text_w(d, "POSTAJA IREICA1", f) + 40
    d.rounded_rectangle((PAD, 196, PAD + w, 242), radius=23, fill=CYAN)
    d.text((PAD + 20, 205), "POSTAJA IREICA1", font=f, fill=(2, 24, 32))

    d.text((PAD, 268), "Najhladnejši začetek", font=font(B, 80), fill=WHITE)
    d.text((PAD, 360), "decembra od 2019.", font=font(B, 80), fill=CYAN)
    d.text((PAD, 470), f"{num(avgs[-1][1])} °C", font=font(B, 170), fill=WHITE)
    d.text((PAD, 676), "povprečna temperatura od 1. do 5. decembra", font=font(R, 34), fill=MUTED)
    d.text((PAD, 722), f"Prejšnjih sedem let: {num(prev)} °C. Najnižja: {num(tmin)} °C", font=font(R, 34), fill=MUTED)

    y0, y1 = 790, 1190
    panel(d, y0, y1)
    lo, hi = -3.0, 3.5
    gx0, gx1, gy0, gy1 = PAD + 130, W - PAD - 70, y0 + 36, y1 - 40
    X = lambda v: gx0 + (gx1 - gx0) * (v - lo) / (hi - lo)
    rh = (gy1 - gy0) / len(avgs)
    d.line((X(0), gy0 - 8, X(0), gy1 + 4), fill=(120, 130, 150), width=3)
    d.line((X(prev), gy0 - 8, X(prev), gy1 + 4), fill=AMBER, width=2)
    for i, (y, v) in enumerate(avgs):
        cy = gy0 + rh * i + rh / 2
        cur = y == 2026
        d.text((PAD + 34, cy - 15), str(y), font=font(B, 28), fill=WHITE)
        a, b = sorted((X(0), X(v)))
        d.rounded_rectangle((a, cy - 17, max(b, a + 4), cy + 17), radius=8, fill=CYAN if cur else GREY)
        lab = num(v)
        if v >= 0:
            d.text((b + 12, cy - 15), lab, font=font(B, 28), fill=WHITE)
        else:
            d.text((X(0) + 12, cy - 15), lab, font=font(B, 28), fill=WHITE)
    d.text((gx1 - text_w(d, f"povprečje 2019–2025: {num(prev)} °C", font(R, 22)), y1 - 34 + 6), f"povprečje 2019–2025: {num(prev)} °C", font=font(R, 22), fill=AMBER)

    d.text((PAD, 1214), "Povprečna dnevna temperatura od 1. do 5. decembra", font=font(B, 30), fill=WHITE)
    d.text((PAD, 1260), "Postaja IREICA1, zunanji senzor, meri od novembra 2019.", font=font(R, 27), fill=DIM)
    d.text((PAD, 1298), "Grafi in podatki: meteorec.si/blog", font=font(R, 27), fill=DIM)

    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    img.save(out, quality=92)
    print("✓ kartica:", os.path.relpath(out, ROOT), img.size)


if __name__ == "__main__":
    main()
