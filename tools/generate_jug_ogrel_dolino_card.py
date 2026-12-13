#!/usr/bin/env python3
"""
tools/generate_jug_ogrel_dolino_card.py -- kartice za FB/IG objavo članka »Jug je dolino v eni uri ogrel z –1 na 6 °C« (13. 12. 2026).

Dve kartici 1080×1350 (feed) in ista dva v 1080×1920 (zgodba, z `--story`):
  1 -- preskok: fotografija 1 (zlato osvetljen lečast oblak, izrez), +7,5 °C v urnem zapisu in sunek 51,5 km/h;
  2 -- napovedi: fotografija 4 (rdeče nebo nad smrekami, izrez), izmerjeni min/max proti napovedi MTR in delež virov, ki so zadeli vrh.
Številke so iz ISTEGA izračuna kot članek (`build_article` se zažene, zato veljajo iste varovalke). Notranjih meritev ne uporablja.

Usage:
    python3 tools/generate_jug_ogrel_dolino_card.py [--story] [--out-dir DIR]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_jug_ogrel_dolino_post as post  # noqa: E402

ROOT = post.ROOT
STORY = "--story" in sys.argv
W, H, PAD = 1080, (1920 if STORY else 1350), 64
Y0 = 330 if STORY else 0                   # zgornji rob fotografije (zgodba: pod prekritim pasom)
PH = 810                                   # izrez 4:3 → 1080×810
FONT_DIR = "/usr/share/fonts/truetype/liberation/"
B, R = "LiberationSans-Bold.ttf", "LiberationSans-Regular.ttf"
BG, WHITE, MUTED, DIM = (8, 11, 20), (255, 255, 255), (200, 210, 228), (150, 160, 182)
ORANGE = (251, 146, 60)


def font(name, size):
    return ImageFont.truetype(FONT_DIR + name, size)


def fit(path, cy):
    """Izrez 4:3 iz fotografije (pokončno: navpično središče `cy` v 0–1), pomanjšan na 1080×810."""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    ch = min(h, round(w * PH / W))
    top = max(0, min(h - ch, round(cy * h - ch / 2)))
    return im.crop((0, top, w, top + ch)).resize((W, PH), Image.LANCZOS)


def card(n, photo, title, sub, items, out, cy=0.5):
    img = Image.new("RGB", (W, H), BG)
    ph = fit(os.path.join(ROOT, "img", "blog", post.SLUG, photo), cy)
    img.paste(ph, (0, Y0))
    d = ImageDraw.Draw(img)
    logo = Image.open(os.path.join(ROOT, "icon-512.png")).convert("RGBA").resize((64, 64), Image.LANCZOS)
    ly = 250 if STORY else 40
    img.paste(logo, (PAD, ly), logo)
    d.text((PAD + 80, ly + 12), "METEOREC", font=font(B, 34), fill=WHITE)
    T = Y0 + PH
    d.text((PAD, T + 36), title, font=font(B, 62), fill=WHITE)
    d.text((PAD, T + 116), sub, font=font(R, 32), fill=MUTED)
    cw = (W - 2 * PAD - 28) // 2
    for i, (big, small) in enumerate(items):
        x = PAD + i * (cw + 28)
        d.rounded_rectangle((x, T + 178, x + cw, T + 178 + 150), radius=22, fill=(18, 23, 38), outline=(44, 52, 74), width=2)
        d.text((x + 24, T + 190), big, font=font(B, 52), fill=ORANGE)
        for j, line in enumerate(small.split("\n")):
            d.text((x + 24, T + 258 + j * 30), line, font=font(R, 24), fill=MUTED)
    d.text((PAD, T + 356 if STORY else H - 40), "Postaja IREICA1 · meteorec.si/blog", font=font(R, 24), fill=DIM)
    img.save(out, quality=92)
    print("✓ kartica:", os.path.relpath(out, ROOT), img.size)


def main():
    S = post.Snap()
    post.build_article(S)                   # varovalke: pade, če trditve ne držijo
    at = lambda h: S.H[post.datetime.datetime(2026, 12, 13, h)]
    b12 = at(12)
    jump = round(b12["thi"] - b12["tlo"], 1)
    gmax = max(at(h)["g"] for h in range(12, 18))
    d13 = [r for t, r in S.H.items() if t.date() == post.TODAY]
    tmin, tmax = min(r["tlo"] for r in d13), max(r["thi"] for r in d13)
    mtr = S.S["forecast_13"]["mtr"]
    nums = lambda x: post.num(x).replace("-", "–")
    t_now = post.hm(S.t_now)
    suffix = "zgodba" if STORY else "kartica"
    out_dir = sys.argv[sys.argv.index("--out-dir") + 1] if "--out-dir" in sys.argv else os.path.join(ROOT, "og")
    card(1, "foto-3.jpg", "Jug je dolino v eni uri ogrel",
         f"Z {nums(b12['tlo'])} na {nums(b12['thi'])} °C, veter s sunki do {nums(gmax)} km/h.",
         [(f"{nums(jump)} °C", "razlika v urnem zapisu\n12.00–13.00"),
          (f"{nums(gmax)} km/h", "najmočnejši sunek (decembra\npovprečje vetra: 1,6 km/h)")],
         os.path.join(out_dir, f"{post.SLUG}-{suffix}-1.jpg"), cy=0.5)
    card(2, "foto-4.jpg", "Napovedi: vrh da, noč ne",
         "Najvišjo temperaturo je zadelo 5 od 11 virov, minimuma noben.",
         [(f"{nums(tmin)} °C", f"izmerjeni minimum do {t_now}\n(napoved MTR: {nums(mtr['tmin'])} °C)"),
          (f"{nums(tmax)} °C", f"izmerjeni vrh do {t_now}\n(napoved MTR: {nums(mtr['tmax'])} °C)")],
         os.path.join(out_dir, f"{post.SLUG}-{suffix}-2.jpg"), cy=0.52)


if __name__ == "__main__":
    main()
