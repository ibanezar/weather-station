#!/usr/bin/env python3
"""
tools/generate_mraz_inverzija_card.py -- štiri kartice 1080×1350 za FB/IG objavo članka
»Mraz do –8 °C in inverzija: dolina bo hladnejša od hribov« (1. 12. 2026).

Fotografija (Filip Eremita) je glavna, spodaj naslov in dve številki -- isti slog kot kartice »Nevihta za gorami, nebo v ognju«.
Številke so iz ISTEGA izračuna kot članek (`generate_mraz_inverzija_post.build_article` se zažene, zato veljajo iste varovalke:
če podatki trditev ne podpirajo več, kartica ne nastane). Notranjih meritev ne uporablja.
Z `--story` nastanejo kartice 1080×1920 (9:16): zgoraj ~250 px in spodaj ~340 px prekrije vmesnik aplikacije.

Fotografiji sta arhivski (EXIF 28. 2. 2020), zato je na vsaki kartici oznaka »Arhivski posnetek«.
Izreza 4:3 (`img/blog/<slug>/kartica-foto-N.jpg`, 1080×810) sta narejena iz izvirnikov (4–7 MB, ne gredo v repozitorij):
    python3 tools/generate_mraz_inverzija_card.py --crops DIR      # DIR vsebuje DSC_0027.jpg in DSC_0031.jpg

Usage:
    python3 tools/generate_mraz_inverzija_card.py [--story] [--variant N]     (privzeto vse štiri)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_mraz_inverzija_post as post  # noqa: E402

ROOT = post.ROOT
STORY = "--story" in sys.argv
W, H, PAD = 1080, (1920 if STORY else 1350), 64
Y0 = 330 if STORY else 0
PH = 810
FONT_DIR = "/usr/share/fonts/truetype/liberation/"
B, R = "LiberationSans-Bold.ttf", "LiberationSans-Regular.ttf"
BG, WHITE, MUTED, DIM = (8, 11, 20), (255, 255, 255), (200, 210, 228), (150, 160, 182)
CYAN, AMBER = (34, 211, 238), (251, 191, 36)
FOTO = {1: "kartica-foto-1.jpg", 2: "kartica-foto-2.jpg"}


def font(name, size):
    return ImageFont.truetype(FONT_DIR + name, size)


def make_crops(src_dir):
    """Izreza 4:3 iz izvirnikov: 1 = sončna megla nad osirelim gozdom (ležeča), 2 = plasti hribov nad meglo (pokončna, višji izrez)."""
    os.makedirs(post.IMG_DIR, exist_ok=True)
    a = ImageOps.exif_transpose(Image.open(os.path.join(src_dir, "DSC_0027.jpg"))).convert("RGB")
    x0, cw = 60, round(a.height * 4 / 3)
    a.crop((x0, 0, x0 + cw, a.height)).resize((W, PH), Image.LANCZOS).save(os.path.join(post.IMG_DIR, FOTO[1]), quality=88, optimize=True)
    b = ImageOps.exif_transpose(Image.open(os.path.join(src_dir, "DSC_0031.jpg"))).convert("RGB")
    y0 = 450
    b.crop((0, y0, b.width, y0 + round(b.width * 3 / 4))).resize((W, PH), Image.LANCZOS).save(os.path.join(post.IMG_DIR, FOTO[2]), quality=88, optimize=True)
    print("✓ izreza:", os.path.relpath(post.IMG_DIR, ROOT))


def numbers():
    H_, S = post.load_history(), post.load_snapshot()
    post.build_article(H_, S)                       # varovalke: pade, če trditve ne držijo
    low = lambda d: H_[d]["tempLow"]
    thu = next(r for r in S["mtr_live"]["days"] if r["date"] == "2026-12-03")
    ref = min((low(d), d) for d in H_ if "2019" <= d[:4] <= "2025" and (d[5:7] == "11" or "12-01" <= d[5:] <= "12-07") and low(d) is not None)
    cr, gg = S["drsi"]["postaje"]["crnivec"], S["drsi"]["postaje"]["gornji_grad"]
    inv = next(r for r in S["inverzija_dnevno"] if r["date"] == "2026-12-03")
    return dict(thu=thu, ref=ref[0], d_t=cr["temp_c"] - gg["temp_c"], inv=inv["inversion_strength_c"],
                gap=thu["om_tmin"] - thu["tmin"], low_autumn=low("2026-11-30"))


def variants(N):
    t = lambda x: post.num(post.rnd(x), 0)
    thu = N["thu"]
    assert N["low_autumn"] == -2.8
    return {
        1: (1, "Četrtek zjutraj:\ndo –8 °C", "Najhladnejša noč od januarja, če se napoved uresniči.",
            [(f"{t(thu['tmin'])} °C", "napoved MTR za četrtek, 3. 12.\n(poskusni model)", AMBER),
             (f"{post.num(N['low_autumn'])} °C", "najnižja izmerjena temperatura\nletošnje jeseni (30. 11.)", CYAN)],
            "Napoved MTR, poskusni model. Ni uradno opozorilo. · meteorec.si/blog"),
        2: (2, "Trije modeli,\ntri številke", "Za isto jutro: MTR –8 °C, Open-Meteo –5 °C, WN2 –6 °C.",
            [(f"{post.num(N['gap'])} °C", "razlika MTR proti Open-Meteo\nv četrtek zjutraj", AMBER),
             (f"{t(thu['wn2']['tmin']['p50'])} °C", "mediana WeatherNext 2 (WN2)\n(razpon –8 do –3 °C)", CYAN)],
            "Modelska napoved, ni meritev. · meteorec.si/blog"),
        3: (2, "Dolina hladnejša\nod hribov", "Po modelu bo v četrtek nad dolino topleje kot v njej.",
            [(f"{t(N['inv'])} °C", "modelska jakost inverzije\nv četrtek, 3. 12.", AMBER),
             (f"{post.num(N['d_t'])} °C", "danes ob 14.06: Črnivec proti\nGornjemu Gradu, še brez inverzije", CYAN)],
            "Modelska ocena in meritev DRSI. · meteorec.si/blog"),
        4: (1, "Osem noči zapored\nz mrazom", "A najhladnejša med njimi je bila le –2,8 °C.",
            [("8 noči", "zapored z 0 °C ali manj\n(od 23. do 30. 11.)", CYAN),
             (f"{post.num(N['ref'])} °C", "najhladnejša noč 1. 11.–7. 12.\nv letih 2019–2025", CYAN)],
            "Postaja IREICA1, zunanji senzor. · meteorec.si/blog"),
    }


def render(n, spec):
    foto, title, sub, items, foot = spec
    img = Image.new("RGB", (W, H), BG)
    ph = Image.open(os.path.join(post.IMG_DIR, FOTO[foto])).convert("RGB")
    assert ph.size == (W, PH), ph.size
    img.paste(ph, (0, Y0))
    d = ImageDraw.Draw(img)
    logo = Image.open(os.path.join(ROOT, "icon-512.png")).convert("RGBA").resize((64, 64), Image.LANCZOS)
    ly = 250 if STORY else 40
    img.paste(logo, (PAD, ly), logo)
    d.text((PAD + 80, ly + 12), "METEOREC", font=font(B, 34), fill=WHITE)
    # oznaka arhivske fotografije (spodaj levo na sliki)
    lab = "Arhivski posnetek · foto: Filip Eremita"
    lf = font(R, 22)
    lw = d.textlength(lab, font=lf)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle((PAD - 14, Y0 + PH - 58, PAD + lw + 14, Y0 + PH - 16), radius=14, fill=(8, 11, 20, 175))
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"))
    d = ImageDraw.Draw(img)
    d.text((PAD, Y0 + PH - 50), lab, font=lf, fill=MUTED)

    T = Y0 + PH
    lines = title.split("\n")
    tf = font(B, 60 if len(lines) > 1 else 66)
    for k, ln in enumerate(lines):
        d.text((PAD, T + 28 + k * 66), ln, font=tf, fill=WHITE)
        assert d.textlength(ln, font=tf) < W - 2 * PAD, ln
    T += 66 * (len(lines) - 1)
    d.text((PAD, T + 118), sub, font=font(R, 32), fill=MUTED)
    assert d.textlength(sub, font=font(R, 32)) < W - 2 * PAD, (sub, d.textlength(sub, font=font(R, 32)))
    cw = (W - 2 * PAD - 28) // 2
    for i, (big, small, col) in enumerate(items):
        x = PAD + i * (cw + 28)
        d.rounded_rectangle((x, T + 178, x + cw, T + 178 + 150), radius=22, fill=(18, 23, 38), outline=(44, 52, 74), width=2)
        d.text((x + 24, T + 190), big, font=font(B, 52), fill=col)
        assert d.textlength(big, font=font(B, 52)) < cw - 40, big
        for j, line in enumerate(small.split("\n")):
            d.text((x + 24, T + 258 + j * 30), line, font=font(R, 24), fill=MUTED)
            assert d.textlength(line, font=font(R, 24)) < cw - 40, (line, d.textlength(line, font=font(R, 24)))
    assert d.textlength(foot, font=font(R, 24)) < W - 2 * PAD, foot
    d.text((PAD, T + 356 if STORY else H - 40), foot, font=font(R, 24), fill=DIM)
    out = os.path.join(ROOT, "og", f"{post.SLUG}-{'zgodba' if STORY else 'kartica'}-{n}.jpg")
    img.save(out, quality=92)
    print("✓", os.path.relpath(out, ROOT), img.size)


def main():
    if "--crops" in sys.argv:
        make_crops(sys.argv[sys.argv.index("--crops") + 1])
        return
    V = variants(numbers())
    only = int(sys.argv[sys.argv.index("--variant") + 1]) if "--variant" in sys.argv else None
    for n, spec in V.items():
        if only in (None, n):
            render(n, spec)


if __name__ == "__main__":
    main()
