#!/usr/bin/env python3
"""tools/test_cam_sh.py — skripta telefona (cam-worker/termux/cam.sh) z lažnima termux-camera-photo in curl.

Preverja zaznavo temnih slik (12. 12. 2026: prva stran je kazala črn kvadrat):
  - svetla slika gre ven kot običajno (image/jpeg, brez glave X-Cam-Dark), žeton se ne zapiše v dnevnik,
  - temna slika se po DARK_RETRIES ponovnih poskusih NE pošlje; namesto nje gre klic z glavo X-Cam-Dark in brez telesa,
  - ponovni poskus zavrže prvi posnetek (kamera iz ozadja ob prvem kadru nima osvetlitve): 1 + 2 klica kamere na poskus,
  - temna slika, ki se na ponovnem poskusu osvetli, gre ven; ne preostane nobena glava X-Cam-Dark,
  - meja DARK_MIN: svetlost == meja je še svetla, meja − 1 je temna; DARK_MIN=0 preverjanje izklopi,
  - brez ImageMagicka se svetlost ne more izmeriti: slika gre ven in v dnevniku je opozorilo.
Potrebuje ImageMagick (convert/magick) in Pillow. Zaženi:  python3 tools/test_cam_sh.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "cam-worker", "termux", "cam.sh")

try:
    from PIL import Image
except ImportError:
    print("preskočeno: ni Pillow")
    sys.exit(0)
if not (shutil.which("convert") or shutil.which("magick")):
    print("preskočeno: ni ImageMagicka")
    sys.exit(0)

CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


TOKEN = "tajni-zeton-" + "x" * 40

FAKE_CAMERA = r"""#!/bin/bash
# lažen termux-camera-photo: n-ti klic prekopira n-to sliko iz $FAKE_IMAGES (zadnja se ponavlja)
out="${@: -1}"
n=$(cat "$FAKE_DIR/n" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$FAKE_DIR/n"
IFS=: read -ra imgs <<< "$FAKE_IMAGES"
i=$((n - 1)); [ "$i" -ge "${#imgs[@]}" ] && i=$(( ${#imgs[@]} - 1 ))
cp "${imgs[$i]}" "$out"
"""

FAKE_CURL = r"""#!/bin/bash
# lažen curl: zapiše vse argumente v $FAKE_DIR/curl.log, v -o datoteko odgovor, na stdout kodo -w
args=("$@"); out=""
for ((i = 0; i < ${#args[@]}; i++)); do [ "${args[$i]}" = "-o" ] && out="${args[$((i + 1))]}"; done
printf '%s\n' "$*" >> "$FAKE_DIR/curl.log"
if [ -n "${FAKE_SRC_IMG:-}" ] && [[ "$*" == *"$FAKE_SRC_URL"* ]]; then cp "$FAKE_SRC_IMG" "$out"; printf '200'; exit 0; fi
[ -n "$out" ] && echo '{"ok":true}' > "$out"
# poslano telo (--data-binary @datoteka) shrani za preverjanje zasuka
for ((i = 0; i < ${#args[@]}; i++)); do [ "${args[$i]}" = "--data-binary" ] && cp "${args[$((i + 1))]#@}" "$FAKE_DIR/sent.jpg"; done
printf '%s' "${FAKE_HTTP:-200}"
"""


def make_img(path, grey):
    Image.new("RGB", (64, 64), (grey, grey, grey)).save(path, quality=95)


def setup(grey_list, *, with_im=True, conf=""):
    """Pripravi domov, lažne ukaze in slike; vrne (home, bin, fake_dir, env)."""
    tmp = tempfile.mkdtemp(prefix="camsh-")
    home, binp, fake = (os.path.join(tmp, d) for d in ("home", "bin", "fake"))
    for d in (home, binp, fake):
        os.makedirs(d)
    imgs = []
    for i, g in enumerate(grey_list):
        p = os.path.join(fake, f"i{i}.jpg")
        make_img(p, g)
        imgs.append(p)
    for name, body in (("termux-camera-photo", FAKE_CAMERA), ("curl", FAKE_CURL)):
        p = os.path.join(binp, name)
        with open(p, "w") as f:
            f.write(body)
        os.chmod(p, 0o755)
    # Minimalen PATH: brez ImageMagicka, če ga ne želimo (pot do orodij prek simboličnih povezav).
    tools = ["bash", "tr", "stat", "date", "head", "cp", "rm", "sleep", "timeout", "grep", "cat", "mv", "tail", "uname", "dirname", "env"]
    if with_im:
        tools += [t for t in ("convert", "magick", "identify") if shutil.which(t)]
    for t in tools:
        src = shutil.which(t)
        if src and not os.path.exists(os.path.join(binp, t)):
            os.symlink(src, os.path.join(binp, t))
    with open(os.path.join(home, ".cam_token"), "w") as f:
        f.write(TOKEN + "\n")
    with open(os.path.join(home, ".cam.conf"), "w") as f:
        f.write(conf)
    env = {"HOME": home, "PATH": binp, "FAKE_DIR": fake, "FAKE_IMAGES": ":".join(imgs),
           "CAM_URL": "https://cam.test/upload", "DARK_WAIT": "0", "LANG": "C"}
    return home, binp, fake, env


def run(grey_list, **kw):
    home, binp, fake, env = setup(grey_list, **kw)
    r = subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
    def rd(p):
        try:
            with open(p, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""
    calls = int(rd(os.path.join(fake, "n")).strip() or 0)
    return {"rc": r.returncode, "calls": calls, "curl": rd(os.path.join(fake, "curl.log")),
            "log": rd(os.path.join(home, "cam.log")), "err": r.stderr}


print("svetla slika")
r = run([130])
check(r["rc"] == 0 and r["calls"] == 1, "svetla slika: ena posnetek, izhod 0", str(r))
check("Content-Type: image/jpeg" in r["curl"] and "--data-binary" in r["curl"] and "X-Cam-Dark" not in r["curl"], "gre ven kot slika, brez X-Cam-Dark", r["curl"])
check(" OK " in r["log"], "dnevnik: OK")
check(TOKEN not in r["log"] and TOKEN not in r["err"], "žeton ni v dnevniku")

print("temna slika, vse poskuse")
r = run([0])
check(r["calls"] == 1 + 2 * 2, "1 + 2 ponovna poskusa po 2 klica kamere (prvi zavržen) = 5 klicev", str(r["calls"]))
check(r["curl"].count("\n") == 1 and "X-Cam-Dark: 0" in r["curl"], "en sam klic curl, z X-Cam-Dark: 0", r["curl"])
check("--data-binary" not in r["curl"] and "image/jpeg" not in r["curl"], "temne slike NE pošlje (brez telesa in tipa)", r["curl"])
check("TEMNA slika" in r["log"] and "ponovni poskus 2/2" in r["log"], "dnevnik: poskusi in TEMNA slika", r["log"])
check(r["rc"] != 0, "izhod ni 0 (slika ni šla ven)")
check(TOKEN not in r["log"], "žeton ni v dnevniku (temna pot)")

print("temna, na ponovnem poskusu svetla")
# klic 1: temna; klic 2 (zavržen prvi kader ponovnega poskusa): temna; klic 3: svetla
r = run([0, 0, 140])
check(r["calls"] == 3, "3 klici kamere (1 + zavržen + svetla)", str(r["calls"]))
check("--data-binary" in r["curl"] and "X-Cam-Dark" not in r["curl"] and r["curl"].count("\n") == 1, "gre ven svetla slika, brez temnega signala", r["curl"])
check("ponovni poskus 1/2" in r["log"] and "TEMNA" not in r["log"] and r["rc"] == 0, "dnevnik: en ponovni poskus, uspeh")

print("meja DARK_MIN")
# siva 12 -> svetlost 12 (>= 12): svetla; siva 11 -> 11: temna
r = run([12])
check("X-Cam-Dark" not in r["curl"] and "--data-binary" in r["curl"], "svetlost 12 (meja) je še svetla", r["curl"] + r["log"])
r = run([11])
check("X-Cam-Dark: 11" in r["curl"], "svetlost 11 je temna (signal z vrednostjo 11)", r["curl"] + r["log"])
r = run([0], conf="DARK_MIN=0\n")
check(r["calls"] == 1 and "--data-binary" in r["curl"] and "X-Cam-Dark" not in r["curl"], "DARK_MIN=0: črna slika gre ven (preverjanje izklopljeno)", r["curl"])
r = run([0], conf="DARK_RETRIES=0\n")
check(r["calls"] == 1 and "X-Cam-Dark: 0" in r["curl"], "DARK_RETRIES=0: brez ponovnih poskusov", str(r["calls"]))

print("brez ImageMagicka")
r = run([0], with_im=False)
check("--data-binary" in r["curl"] and "X-Cam-Dark" not in r["curl"], "brez ImageMagicka slika gre ven (ni mogoče izmeriti)", r["curl"])
check("brez ImageMagicka" in r["log"] or "ImageMagicka" in r["log"], "dnevnik opozori na manjkajoči ImageMagick", r["log"])

print("zasuk slike (ROTATE)")
def rot_run(rotate, size=(80, 40)):
    home, binp, fake, env = setup([130], conf=f"ROTATE={rotate}\n" if rotate is not None else "")
    img = Image.new("RGB", size, (130, 130, 130))
    img.putpixel((size[0] - 1, 0), (255, 0, 0))          # rdeča točka zgoraj desno
    for dx in range(-3, 1):
        for dy in range(0, 4):
            img.putpixel((size[0] - 1 + dx, dy), (255, 0, 0))
    img.save(os.path.join(fake, "i0.jpg"), quality=98)
    subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
    try:
        sent = Image.open(os.path.join(fake, "sent.jpg")).convert("RGB")
    except OSError:
        return None, ""
    log = open(os.path.join(home, "cam.log"), encoding="utf-8").read()
    return sent, log


def corner_red(im):
    w, h = im.size
    pts = {"zgoraj levo": (1, 1), "zgoraj desno": (w - 2, 1), "spodaj levo": (1, h - 2), "spodaj desno": (w - 2, h - 2)}
    return [k for k, xy in pts.items() if im.getpixel(xy)[0] > 200 and im.getpixel(xy)[1] < 80]


im, log = rot_run(None)
check(im is not None and im.size == (80, 40) and corner_red(im) == ["zgoraj desno"], "brez ROTATE: slika nespremenjena", str(im and (im.size, corner_red(im))))
im, log = rot_run(-90)
check(im is not None and im.size == (40, 80), "ROTATE=-90: mere 80×40 → 40×80", str(im and im.size))
check(im is not None and corner_red(im) == ["zgoraj levo"], "ROTATE=-90: zasuk v LEVO (zgoraj desno → zgoraj levo)", str(im and corner_red(im)))
im, log = rot_run(90)
check(im is not None and corner_red(im) == ["spodaj desno"], "ROTATE=90: zasuk v desno (zgoraj desno → spodaj desno)", str(im and corner_red(im)))
im, log = rot_run(180)
check(im is not None and im.size == (80, 40) and corner_red(im) == ["spodaj levo"], "ROTATE=180: na glavo", str(im and corner_red(im)))
im, log = rot_run("45")
check(im is not None and im.size == (80, 40) and corner_red(im) == ["zgoraj desno"] and "ni dovoljen" in log, "ROTATE=45: slika se ne zasuka, dnevnik opozori", log)
im, log = rot_run("'-90 -draw x'")
check(im is not None and im.size == (80, 40) and "ni dovoljen" in log, "ROTATE z dodatnimi argumenti ImageMagicku se zavrne", log)

print("ostrenje (FOCUS_SHOTS)")
from PIL import ImageFilter, ImageStat


def checker(blur):
    im = Image.new("RGB", (400, 300))
    px = im.load()
    for x in range(400):
        for y in range(300):
            v = 200 if ((x // 8) + (y // 8)) % 2 else 40
            px[x, y] = (v, v, v)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def focus_run(order, conf, **kw):
    """order: seznam 'o' (ostra) / 'm' (megla) slik, ki jih lažna kamera vrača po vrsti."""
    home, binp, fake, env = setup([130] * len(order), conf=conf, **kw)
    for i, k in enumerate(order):
        checker(0 if k == "o" else 3).save(os.path.join(fake, f"i{i}.jpg"), quality=95)
    subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
    calls = int((open(os.path.join(fake, "n")).read().strip() or 0)) if os.path.exists(os.path.join(fake, "n")) else 0
    log = open(os.path.join(home, "cam.log"), encoding="utf-8").read()
    try:
        sent = Image.open(os.path.join(fake, "sent.jpg")).convert("L")
        std = ImageStat.Stat(sent).stddev[0]
    except OSError:
        std = None
    return calls, std, log


calls, std, log = focus_run(["m", "o", "m"], "FOCUS_SHOTS=3\nFOCUS_WAIT=0\n")
check(calls == 3 and std is not None and std > 70, "FOCUS_SHOTS=3: poslana je najostrejša (druga) slika", f"calls={calls} std={std}\n{log}")
check("ostrina:" in log and "obdržim" in log, "dnevnik pove ostrine in izbrano", log)
calls, std, log = focus_run(["o", "m", "m"], "FOCUS_SHOTS=3\nFOCUS_WAIT=0\n")
check(calls == 3 and std is not None and std > 70, "FOCUS_SHOTS=3: prva ostra slika ostane", f"calls={calls} std={std}")
calls, std, log = focus_run(["m", "m", "o"], "FOCUS_SHOTS=3\nFOCUS_WAIT=0\n")
check(calls == 3 and std is not None and std > 70, "FOCUS_SHOTS=3: ostra slika je tretja", f"calls={calls} std={std}")
calls, std, log = focus_run(["m", "o", "m"], "FOCUS_WAIT=0\n")
check(calls == 1 and std is not None and std < 70 and "ostrina" not in log, "privzeto (FOCUS_SHOTS=1): ena slika, brez izbire", f"calls={calls} std={std}")
calls, std, log = focus_run(["m", "o"], "FOCUS_SHOTS=abc\nFOCUS_WAIT=0\n")
check(calls == 1 and std is not None, "neveljaven FOCUS_SHOTS: ena slika", f"calls={calls}")
calls, std, log = focus_run(["m", "o", "m"], "FOCUS_SHOTS=3\nFOCUS_WAIT=0\n", with_im=False)
check(calls == 1 and std is not None and "FOCUS_SHOTS" in log, "brez ImageMagicka: ena slika in opozorilo", f"calls={calls}\n{log}")

print("posvetlitev (GAMMA, AUTO_LEVEL)")
def mean_sent(grey, conf):
    home, binp, fake, env = setup([grey], conf=conf)
    subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
    log = open(os.path.join(home, "cam.log"), encoding="utf-8").read()
    try:
        m = ImageStat.Stat(Image.open(os.path.join(fake, "sent.jpg")).convert("L")).mean[0]
    except OSError:
        m = None
    curl = open(os.path.join(fake, "curl.log"), encoding="utf-8").read() if os.path.exists(os.path.join(fake, "curl.log")) else ""
    return m, log, curl


m0, log0, _ = mean_sent(60, "")
m1, log1, _ = mean_sent(60, "GAMMA=1.5\n")
check(m0 is not None and m1 is not None and abs(m0 - 60) < 3 and m1 > m0 + 25, "GAMMA=1.5 posvetli sliko (60 → več kot 85)", f"{m0} {m1}")
m2, log2, _ = mean_sent(60, "GAMMA=0.7\n")
check(m2 is not None and m2 < m0 - 8, "GAMMA=0.7 potemni sliko", f"{m0} {m2}")
for bad in ("5", "abc", "0.1", "1.5;x", "-1"):
    mb, logb, _ = mean_sent(60, f"GAMMA='{bad}'\n")
    check(mb is not None and abs(mb - m0) < 2 and "ni dovoljen" in logb, f"GAMMA={bad} se zavrne, slika nespremenjena", f"{mb} {logb}")
# AUTO_LEVEL: slika z majhnim kontrastom (sivina 60-80) se raztegne
home, binp, fake, env = setup([130], conf="AUTO_LEVEL=1\n")
lowc = Image.new("RGB", (64, 64), (60, 60, 60))
for x in range(32, 64):
    for y in range(64):
        lowc.putpixel((x, y), (80, 80, 80))
lowc.save(os.path.join(fake, "i0.jpg"), quality=98)
subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
sd = ImageStat.Stat(Image.open(os.path.join(fake, "sent.jpg")).convert("L")).stddev[0]
check(sd > 60, "AUTO_LEVEL=1 raztegne kontrast", str(sd))
# temna slika ostane temna tudi z GAMMA: posvetlitev je PO preverjanju (brez tega bi gamma črn šum »osvetlila« čez mejo)
home, binp, fake, env = setup([10], conf="GAMMA=3\nDARK_RETRIES=0\n")
subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
curl = open(os.path.join(fake, "curl.log"), encoding="utf-8").read()
check("X-Cam-Dark" in curl and "--data-binary" not in curl, "temna slika se ne pošlje, tudi če bi jo GAMMA posvetlil", curl)
m3, log3, _ = mean_sent(130, "")
check("svetlost 130/255" in log3 or "svetlost 129/255" in log3 or "svetlost 131/255" in log3, "dnevnik zapiše svetlost", log3)

print("samodejna svetlost (AUTO_BRIGHT)")
mA, logA, _ = mean_sent(60, "AUTO_BRIGHT=110\n")
check(mA is not None and abs(mA - 110) < 12, "AUTO_BRIGHT=110: temna slika (60) se posvetli proti 110", f"{mA}")
mB, logB, _ = mean_sent(130, "AUTO_BRIGHT=110\n")
check(mB is not None and abs(mB - 110) < 12, "AUTO_BRIGHT=110: svetlejša slika (130) se potemni proti 110", f"{mB}")
mC, logC, _ = mean_sent(13, "AUTO_BRIGHT=110\n")
check(mC is not None and 50 < mC < 100, "AUTO_BRIGHT: posvetlitev je omejena (gamma največ 2,5: 13 ne doseže 110)", f"{mC}")
mD, logD, _ = mean_sent(60, "AUTO_BRIGHT=110\nGAMMA=3\n")
check(mD is not None and abs(mD - mA) < 3, "AUTO_BRIGHT nadomesti GAMMA", f"{mD} {mA}")
for bad in ("300", "abc", "-5", "1;x"):
    mb, logb, _ = mean_sent(60, f"AUTO_BRIGHT='{bad}'\n")
    check(mb is not None and abs(mb - 60) < 3 and "AUTO_BRIGHT" in logb, f"AUTO_BRIGHT={bad} se zavrne, slika nespremenjena", f"{mb} {logb}")
home, binp, fake, env = setup([10], conf="AUTO_BRIGHT=110\nDARK_RETRIES=0\n")
subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
curl = open(os.path.join(fake, "curl.log"), encoding="utf-8").read()
check("X-Cam-Dark" in curl and "--data-binary" not in curl, "AUTO_BRIGHT ne posvetli temne slike pred preverjanjem", curl)

print("vir slike (SOURCE_URL)")
src = "http://127.0.0.1:8080/shot.jpg"
home, binp, fake, env = setup([130], conf=f"SOURCE_URL={src}\nWARMUP=1\n")
checker(0).save(os.path.join(fake, "src.jpg"), quality=95)
env.update({"FAKE_SRC_IMG": os.path.join(fake, "src.jpg"), "FAKE_SRC_URL": src})
r2 = subprocess.run([shutil.which("bash"), SCRIPT, "--once"], env=env, capture_output=True, text=True, timeout=120)
n_cam = int(open(os.path.join(fake, "n")).read().strip()) if os.path.exists(os.path.join(fake, "n")) else 0
sent = ImageStat.Stat(Image.open(os.path.join(fake, "sent.jpg")).convert("L")).stddev[0]
curl = open(os.path.join(fake, "curl.log"), encoding="utf-8").read()
check(n_cam == 0, "SOURCE_URL: termux-camera-photo se ne pokliče (tudi z WARMUP=1)", str(n_cam))
check(sent > 70 and src in curl and "--data-binary" in curl, "SOURCE_URL: poslana je slika z naslova", f"{sent}\n{curl}")
check(any(src in ln for ln in curl.splitlines()) and not any(src in ln and TOKEN in ln for ln in curl.splitlines()), "SOURCE_URL: žeton ne gre na naslov vira", curl)
check(r2.returncode == 0, "SOURCE_URL: izhod 0")

print()
if FAILS:
    print(f"NAPAKE: {len(FAILS)} od {CHECKS}")
    sys.exit(1)
print(f"vse v redu ({CHECKS} preverjanj)")
