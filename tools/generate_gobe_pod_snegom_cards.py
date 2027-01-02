#!/usr/bin/env python3
"""
tools/generate_gobe_pod_snegom_cards.py -- štiri kartice 1080×1350 za FB/IG objavo članka
»Zakaj gobe najdemo pod snegom, čeprav je že zmrzal« (7. 12. 2026):

  1 kavelj      -- fotografija mlade gobe pod snegom: »Ta goba ni zrasla v snegu.«
  2 odeja       -- zrak –2,8 °C, tla pod snegom nad 1 °C (fotografija gob z lističi)
  3 zaporedje   -- dež 82,5 mm → okno jurčka 20.–29. 11. → sneg 26. 11. (17 cm)
  4 previdno    -- »Videti je sveža. To še ne pomeni, da je užitna.« in trije znaki
  5 vprašanje   -- »Kako je ta goba prišla pod sneg?« (fotografija gob z lističi)
  6 številka    -- 82,5 mm dežja, dva tedna pozneje jurčki pod snegom
  7 mit         -- »Gobe rastejo v snegu« prečrtano, spodaj resnica
  8 termometra  -- zrak –2,8 °C proti tla nad 1 °C
  9 Bled        -- prvi sneg na gobah (Simon Wa, CC BY 2.0: navedba na kartici je obvezna)
 10 marela      -- »Takšne ne nabiramo« (Kieran Roy Powell, CC BY 4.0: navedba na kartici je obvezna)

Številke pridejo iz istega izračuna kot članek (`generate_gobe_pod_snegom_post.build_article` se zažene, zato veljajo
iste varovalke). Fotografiji sta s Pexels (licenca Pexels, navedba ni obvezna). Na FB/IG ne objavlja.

Usage:
    python3 tools/generate_gobe_pod_snegom_cards.py [--out-dir DIR]
"""
import datetime
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_gobe_pod_snegom_post as post  # noqa: E402
import generate_vrh_sezone_card_variants as cv  # noqa: E402   (pisave)

ROOT = post.ROOT
W, H, PAD = 1080, 1350, 70
font, text_w = cv.font, cv.text_w
B, R = cv.B, cv.R
WHITE, MUTED, DIM = (255, 255, 255), (214, 226, 240), (170, 186, 206)
ICE, AMBER, GREEN, BLUE = (125, 211, 252), (251, 191, 36), (52, 211, 153), (96, 165, 250)
NAVY = (8, 16, 30)
IMG_DIR = os.path.join(ROOT, "img", "blog", post.SLUG)


def photo_canvas(name, top_dark=110, bottom_dark=235, focus_y=0.5, blur=0, start=0.36):
    bg = Image.open(os.path.join(IMG_DIR, name)).convert("RGB")
    s = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * s) + 1, int(bg.height * s) + 1), Image.LANCZOS)
    x = (bg.width - W) // 2
    y = int((bg.height - H) * focus_y)
    img = bg.crop((x, y, x + W, y + H))
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    ov = Image.new("RGBA", (W, H))
    od = ImageDraw.Draw(ov)
    for yy in range(H):                      # temno zgoraj (glava), svetlo v sredini, temno spodaj (besedilo)
        t = yy / H
        k = min(1, max(0, (t - start) / 0.32))
        a = top_dark * max(0, 1 - t / 0.22) + bottom_dark * k * k * (3 - 2 * k)
        od.line((0, yy, W, yy), fill=(4, 10, 20, int(min(240, a))))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    return img, ImageDraw.Draw(img)


def plain_canvas():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for yy in range(H):                      # rahel preliv, kot zimsko nebo
        k = yy / H
        d.line((0, yy, W, yy), fill=(int(8 + 10 * k), int(16 + 14 * k), int(30 + 22 * k)))
    return img, d


def brand(img, d, sub="Rečica ob Savinji · IREICA1"):
    logo = Image.open(os.path.join(ROOT, "icon-512.png")).convert("RGBA").resize((72, 72), Image.LANCZOS)
    img.paste(logo, (PAD, 56), logo)
    d.text((PAD + 92, 58), "METEOREC", font=font(B, 34), fill=WHITE)
    d.text((PAD + 94, 98), sub, font=font(R, 24), fill=MUTED)


def pill(d, text, y, fill=ICE, ink=(3, 22, 38), x=PAD, size=26):
    f = font(B, size)
    w = text_w(d, text, f) + 44
    d.rounded_rectangle((x, y, x + w, y + size + 24), radius=(size + 24) // 2, fill=fill)
    d.text((x + 22, y + 10), text, font=f, fill=ink)
    return w


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if text_w(d, t, f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def para(d, text, y, size, fill=WHITE, bold=False, maxw=W - 2 * PAD, lh=1.22, img=None):
    """img: če je podan, dobi besedilo mehko (zamegljeno) senco za berljivost na fotografiji."""
    f = font(B if bold else R, size)
    lines = text.split("\n") if "\n" in text else wrap(d, text, f, maxw)
    if img is not None:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        yy = y
        for line in lines:
            sd.text((PAD, yy + 2), line, font=f, fill=(0, 0, 0, 200))
            yy += int(size * lh)
        sh = sh.filter(ImageFilter.GaussianBlur(max(4, size // 10)))
        img.paste(Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB"))
    for line in lines:
        d.text((PAD, y), line, font=f, fill=fill)
        y += int(size * lh)
    return y


def foot(d, text="Celoten članek in grafi: meteorec.si/blog", y=H - 78):
    d.text((PAD, y), text, font=font(R, 26), fill=DIM)


def thumb(img, name, box, radius=22):
    ph = Image.open(os.path.join(IMG_DIR, name)).convert("RGB")
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = max(bw / ph.width, bh / ph.height)
    ph = ph.resize((int(ph.width * s) + 1, int(ph.height * s) + 1), Image.LANCZOS)
    ph = ph.crop(((ph.width - bw) // 2, (ph.height - bh) // 2, (ph.width - bw) // 2 + bw, (ph.height - bh) // 2 + bh))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)
    img.paste(ph, box[:2], mask)


# ───────────────────────── številke ─────────────────────────

def stats():
    H_, S, M, sp = post.load()
    post.build_article(H_, S, M, sp)                          # varovalke članka
    D = lambda m, d: datetime.date(2026, m, d)
    st = lambda d, k: H_[d.isoformat()][k]
    r1 = st(D(11, 12), "precipTotal") + st(D(11, 13), "precipTotal")
    air = min(st(D(11, d), "tempLow") for d in range(26, 31))
    soil = min(v for t, v in zip(S["cas"], S["tla_0_7"]) if D(11, 26) <= post.ds(t) <= D(11, 30))
    smax = max(c for _, c in post.manual_local(M))
    assert round(r1, 1) == 82.5 and round(air, 1) == -2.8 and soil >= 1.0 and smax == 17
    return {"r1": r1, "air": air, "smax": smax}


# ───────────────────────── kartice ─────────────────────────

def c1(S):
    img, d = photo_canvas("mlada-goba-sneg.jpg", focus_y=0.35, start=0.40)
    brand(img, d)
    pill(d, "GOBE POD SNEGOM", 846)
    y = para(d, "Ta goba ni\nzrasla v snegu.", 920, 92, bold=True, lh=1.08, img=img)
    y = para(d, "Začela je rasti teden ali dva pred sneženjem. Sneg jo je samo ujel.", y + 18, 38, fill=MUTED, img=img)
    foot(d, "Zakaj jo vseeno najdemo? meteorec.si/blog · foto: Pexels")
    return img


def c2(S):
    img, d = photo_canvas("gobe-listici-sneg.jpg", top_dark=120, bottom_dark=245, focus_y=0.42, start=0.34)
    brand(img, d)
    y = para(d, "Sneg je gobam odeja.", 700, 80, bold=True, lh=1.12, img=img)
    y0 = y + 30
    bw = (W - 2 * PAD - 30) // 2
    for i, (lab, val, col, note) in enumerate((
            ("zrak ponoči", f"{post.num(S['air'])} °C", ICE, "najnižja izmerjena, 26.–30. 11."),
            ("tla pod snegom", "nad 1 °C", GREEN, "zgornjih 7 cm, model"))):
        x = PAD + i * (bw + 30)
        d.rounded_rectangle((x, y0, x + bw, y0 + 270), radius=28, fill=(10, 20, 36), outline=col, width=3)
        d.text((x + 30, y0 + 28), lab.upper(), font=font(B, 26), fill=col)
        d.text((x + 30, y0 + 74), val, font=font(B, 86), fill=WHITE)
        d.text((x + 30, y0 + 196), note, font=font(R, 24), fill=DIM)
    para(d, f"Pod {S['smax']} cm snega na Rečici.", y0 + 300, 36, fill=MUTED)
    foot(d, "Postaja IREICA1 in model Open-Meteo · foto: Pexels")
    return img


def c3(S):
    img, d = plain_canvas()
    brand(img, d)
    thumb(img, "mlada-goba-sneg.jpg", (W - PAD - 200, 50, W - PAD, 250))
    y = para(d, "Jurčki pod snegom?", 320, 80, bold=True, lh=1.1)
    y = para(d, "Vse se je začelo\nz dežjem.", y + 6, 80, bold=True, fill=ICE, lh=1.1)
    steps = [("12.–13. 11.", f"{post.num(S['r1'])} mm dežja", "sproži rast", BLUE),
             ("20.–29. 11.", "okno za jurčke", "8–16 dni po dežju", AMBER),
             ("26. 11.", f"sneg, do {S['smax']} cm", "zapade sredi vala", WHITE)]
    y0 = y + 60
    for i, (date, what, why, col) in enumerate(steps):
        cy = y0 + i * 205
        d.ellipse((PAD, cy, PAD + 40, cy + 40), fill=col)
        if i < len(steps) - 1:
            d.line((PAD + 20, cy + 48, PAD + 20, cy + 197), fill=(70, 90, 120), width=5)
        d.text((PAD + 74, cy - 6), date, font=font(B, 34), fill=col)
        d.text((PAD + 74, cy + 40), what, font=font(B, 56), fill=WHITE)
        d.text((PAD + 74, cy + 112), why, font=font(R, 30), fill=DIM)
    foot(d, "Postaja IREICA1 · gobarski model Meteorec · meteorec.si/blog")
    return img


def c4(S):
    img, d = photo_canvas("mlada-goba-sneg.jpg", top_dark=120, bottom_dark=248, focus_y=0.1, blur=2, start=0.22)
    brand(img, d)
    y = para(d, "Videti je sveža.", 520, 92, bold=True, lh=1.1, img=img)
    y = para(d, "To še ne pomeni,\nda je užitna.", y + 4, 68, bold=True, fill=AMBER, lh=1.1, img=img)
    y += 38
    for t in ("Kiselkast ali zatohel vonj", "Razmočeno meso", "Sivi lističi"):
        d.rounded_rectangle((PAD, y, W - PAD, y + 92), radius=22, fill=(10, 20, 36))
        cx, cy, r = PAD + 46, y + 46, 15
        d.line((cx - r, cy - r, cx + r, cy + r), fill=AMBER, width=7)
        d.line((cx - r, cy + r, cx + r, cy - r), fill=AMBER, width=7)
        d.text((PAD + 96, y + 24), t, font=font(B, 40), fill=WHITE)
        y += 108
    para(d, "Takšno gobo pustite v gozdu.", y + 14, 40, bold=True, fill=WHITE)
    foot(d, "Ni nasvet o užitnosti · meteorec.si/blog · foto: Pexels")
    return img

def c5(S):
    """Vprašanje čez fotografijo."""
    img, d = photo_canvas("gobe-listici-sneg.jpg", top_dark=120, bottom_dark=245, focus_y=0.45, start=0.45)
    brand(img, d)
    y = para(d, "Kako je ta goba\nprišla pod sneg?", 970, 86, bold=True, lh=1.08, img=img)
    para(d, "Odgovor ni mraz. Odgovor je dež.", y + 18, 44, bold=True, fill=ICE, img=img)
    foot(d, "meteorec.si/blog · foto: Pexels")
    return img


def c6(S):
    """Ena velika številka."""
    img, d = plain_canvas()
    brand(img, d)
    d.text((PAD, 300), "12. in 13. novembra je na Rečici padlo", font=font(R, 40), fill=MUTED)
    f = font(B, 250)
    num = post.num(S["r1"])
    d.text((PAD - 8, 360), num, font=f, fill=WHITE)
    d.text((PAD + text_w(d, num, f) + 20, 520), "mm", font=font(B, 90), fill=BLUE)
    d.line((PAD, 690, W - PAD, 690), fill=(60, 80, 110), width=3)
    y = para(d, "Dva tedna pozneje so jurčki\nkukali iz snega.", 740, 64, bold=True, fill=ICE, lh=1.12)
    thumb(img, "mlada-goba-sneg.jpg", (PAD, y + 40, W - PAD, y + 40 + 300), radius=28)
    foot(d, "Postaja IREICA1 · meteorec.si/blog · foto: Pexels")
    return img


def strike(d, x, y, text, f, fill, col):
    d.text((x, y), text, font=f, fill=fill)
    tw = text_w(d, text, f)
    bb = d.textbbox((x, y), text, font=f)
    cy = (bb[1] + bb[3]) / 2
    d.line((x - 6, cy, x + tw + 6, cy), fill=col, width=8)


def c7(S):
    """Mit proti resnici."""
    img, d = plain_canvas()
    brand(img, d)
    pill(d, "MIT", 300, fill=(248, 113, 113), ink=(40, 6, 6))
    strike(d, PAD, 380, "Gobe rastejo v snegu.", font(B, 76), (150, 160, 178), (248, 113, 113))
    pill(d, "RESNICA", 560, fill=GREEN, ink=(4, 30, 20))
    y = para(d, "Začele so rasti teden ali dva pred snegom. Sneg jih je pokril, tla pod njim pa ohranil nad ničlo.",
             640, 58, bold=True, lh=1.15)
    thumb(img, "gobe-listici-sneg.jpg", (PAD, y + 50, W - PAD, min(y + 50 + 320, H - 120)), radius=28)
    foot(d, "meteorec.si/blog · foto: Pexels")
    return img


def thermo(d, x, top, bot, frac, col, label, value, note):
    w = 64
    d.rounded_rectangle((x, top, x + w, bot), radius=w // 2, fill=(22, 34, 54), outline=(70, 90, 120), width=3)
    d.ellipse((x - 22, bot - 40, x + w + 22, bot + 68), fill=col)
    lvl = bot - (bot - top - 40) * frac
    d.rounded_rectangle((x + 14, lvl, x + w - 14, bot + 10), radius=18, fill=col)
    d.text((x + w + 50, top + 10), label.upper(), font=font(B, 30), fill=col)
    d.text((x + w + 50, top + 56), value, font=font(B, 96), fill=WHITE)
    d.text((x + w + 50, top + 172), note, font=font(R, 28), fill=DIM)


def c8(S):
    """Dva termometra."""
    img, d = plain_canvas()
    brand(img, d)
    para(d, "Isti dan, ista dolina.", 260, 72, bold=True, lh=1.1)
    thermo(d, PAD + 30, 400, 650, 0.18, ICE, "zrak ponoči", f"{post.num(S['air'])} °C", "najnižja izmerjena, 26.–30. 11.")
    thermo(d, PAD + 30, 770, 1020, 0.42, GREEN, "tla pod snegom", "nad 1 °C", "zgornjih 7 cm, model")
    para(d, f"Vmes: {S['smax']} cm snega.", 1140, 44, bold=True, fill=MUTED)
    foot(d, "Postaja IREICA1 in model Open-Meteo · meteorec.si/blog")
    return img


def c9(S):
    """Fotografija z Bleda (CC BY 2.0, navedba na kartici)."""
    img, d = photo_canvas("prvi-sneg-bled.jpg", top_dark=120, bottom_dark=240, focus_y=0.5, start=0.40)
    brand(img, d)
    pill(d, "BLED, 22. 11. 2013", 840)
    y = para(d, "Prvi sneg na gobah\nni nič novega.", 916, 82, bold=True, lh=1.08, img=img)
    para(d, "Nova je razlaga, zakaj so pod njim še sveže.", y + 14, 38, fill=MUTED, img=img)
    foot(d, "foto: Simon Wa, CC BY 2.0, Wikimedia Commons · meteorec.si/blog")
    return img


def c10(S):
    """Marela z ivjem (CC BY 4.0, navedba na kartici)."""
    img, d = photo_canvas("marela-ivje.jpg", top_dark=170, bottom_dark=245, focus_y=0.3, start=0.42)
    brand(img, d)
    y = para(d, "Takšne ne nabiramo.", 900, 90, bold=True, lh=1.08, img=img)
    para(d, "Ivje na klobuku: goba je bila na mrazu. Pustite jo v gozdu.", y + 16, 40, fill=MUTED, img=img)
    foot(d, "foto: Kieran Roy Powell, CC BY 4.0, Wikimedia Commons · meteorec.si/blog")
    return img


def main():
    out = sys.argv[sys.argv.index("--out-dir") + 1] if "--out-dir" in sys.argv else os.path.join(ROOT, "og")
    S = stats()
    for i, fn in enumerate((c1, c2, c3, c4, c5, c6, c7, c8, c9, c10), 1):
        p = os.path.join(out, f"{post.SLUG}-kartica-{i}.jpg")
        fn(S).save(p, "JPEG", quality=86, optimize=True, progressive=True)
        print("✓", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
