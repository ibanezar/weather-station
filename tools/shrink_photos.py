#!/usr/bin/env python3
"""Fotografije člankov (img/blog/) za splet: širina največ 1600 px, JPEG kakovost 80, brez metapodatkov.

Zakaj (22. 12. 2026): fotografije s telefona so bile velike do 2,2 MB (na telefonu > 10 s prenosa), tri pa so v EXIF
nosile koordinate GPS. Ime datoteke ostane, zato se članki ne spremenijo; razmerje stranic ostane enako.

  python3 tools/shrink_photos.py           predela fotografije nad MAX_KB ali s podatki GPS (drugod samo odstrani GPS)
  python3 tools/shrink_photos.py --check   samo preveri (izhod 1, če kakšna čaka)
"""
import glob
import os
import sys

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_KB, MAX_W, QUALITY = 450, 1600, 80
GPS_IFD = 0x8825


def reason(path):
    with Image.open(path) as im:
        if im.getexif().get_ifd(GPS_IFD):
            return "GPS"
    return "velikost" if os.path.getsize(path) > MAX_KB * 1024 else None


def shrink(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        icc = im.info.get("icc_profile")
        if im.width > MAX_W:
            im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
        q = QUALITY
        while True:
            im.save(path, "JPEG", quality=q, progressive=True, optimize=True, icc_profile=icc, exif=b"")
            if os.path.getsize(path) <= MAX_KB * 1024 or q <= 50:
                return
            q -= 5


def strip_gps(path):
    """Druge fotografije (viri kartic, makro-inbox): odstrani samo koordinate, slika ostane enaka."""
    with Image.open(path) as im:
        exif = im.getexif()
        del exif[GPS_IFD]
        im.save(path, "JPEG", quality="keep", exif=exif, icc_profile=im.info.get("icc_profile"))


def other_photos():
    return [p for d in ("og", "makro-inbox", "gobarska-napoved/img", "snegofili/img", "psilocybe-serbica/img")
            for p in sorted(glob.glob(os.path.join(ROOT, d, "**", "*.jp*g"), recursive=True))]


def main():
    todo = [(p, r) for p in sorted(glob.glob(os.path.join(ROOT, "img", "blog", "**", "*.jp*g"), recursive=True))
            if (r := reason(p))]
    todo += [(p, "GPS") for p in other_photos() if reason(p) == "GPS"]
    for p, r in todo:
        before = os.path.getsize(p)
        if "--check" not in sys.argv:
            (shrink if os.sep + os.path.join("img", "blog") + os.sep in p else strip_gps)(p)
        print(f"{r}: {os.path.relpath(p, ROOT)} {before // 1024} → {os.path.getsize(p) // 1024} KB")
    print(f"{len(todo)} fotografij")
    return 1 if todo and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
