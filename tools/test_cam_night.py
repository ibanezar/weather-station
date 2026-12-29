#!/usr/bin/env python3
"""
Test nočnega skrivanja kamere (cam/cam.js): izračun višine sonca v JS proti Python referenci.

cam.js izračuna višino sonca za postajo, da ponoči kartica izgine (zjutraj, ko se sonce dviga, pod −3°; zvečer, ko zahaja, pod −12°, da je ob mraku še vidna). Ta izračun je namerna
kopija `sun_position()` iz tools/sonce_horizont.py (NOAA/Meeus); test ju primerja na mreži časov skozi
vse leto in preveri mejne primere (vzhod/zahod pozimi in poleti, polnoč, pravilo praga). Node je potreben
samo za zagon cam.js (ni brskalnika).
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sonce_horizont as sh  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
fails = 0


def check(cond, msg):
    global fails
    if cond:
        print("✓", msg)
    else:
        fails += 1
        print("✗", msg)


def node_json(code):
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise SystemExit("node: " + out.stderr[-600:])
    return json.loads(out.stdout)


if not shutil.which("node"):
    raise SystemExit("node ni nameščen")

# Mreža: vsak 10. dan v letu, vsake 37 min (da se ne ujame s polnimi urami), skupaj ~1400 točk.
times = []
t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
for day in range(0, 365, 10):
    for k in range(0, 24 * 60, 37):
        times.append(int((t0 + timedelta(days=day, minutes=k)).timestamp() * 1000))

lat_lon = node_json("const c=require('./cam/cam.js');console.log(JSON.stringify([c.LAT,c.LON,c.DAWN_ALT_DEG,c.DUSK_ALT_DEG]))")
LAT, LON, DAWN, DUSK = lat_lon
check(abs(LAT - 46.3258) < 0.01 and abs(LON - 14.9211) < 0.01, f"koordinate postaje v cam.js so Rečica ({LAT}, {LON})")
check(DAWN == -3 and DUSK == -12, f"meja zjutraj −3°, zvečer −12° (je {DAWN}, {DUSK})")

# Brskalniški test (test_cam_ui.mjs) ne teče v CI: prazen predvajalnik po zaprtju zdrsa ne sme ostati nad sliko.
koda = (ROOT / "cam" / "cam.js").read_text(encoding="utf-8")
zapri = koda[koda.index("function closeVideo()"):]
check("video.remove(); video = null;" in zapri[:zapri.index("\n    }\n")], "zaprtje časovnega zdrsa odstrani <video> (sicer siva ploskev čez sliko)")

js_alt = node_json(
    "const c=require('./cam/cam.js');const t=%s;console.log(JSON.stringify(t.map(ms=>c.sunAltitudeDeg(c.LAT,c.LON,ms))))"
    % json.dumps(times)
)
py_alt, _az = sh.sun_position(LAT, LON, [ms / 1000 for ms in times])
worst = max(abs(a - b) for a, b in zip(js_alt, py_alt))
check(worst < 1e-6, f"JS in Python izračun višine sonca se ujemata na {len(times)} točkah (največja razlika {worst:.2e}°)")

# Pravilo praga: isNight je res samo pod mejo
nights = node_json(
    "const c=require('./cam/cam.js');const t=%s;console.log(JSON.stringify(t.map(ms=>c.isNight(ms))))" % json.dumps(times)
)
# zjutraj (sonce se dviga) velja −3°, zvečer (zahaja) −12°; smer pove višina čez 5 min
py_alt_later, _ = sh.sun_position(LAT, LON, [ms / 1000 + 300 for ms in times])
want = [a < (DAWN if later > a else DUSK) for a, later in zip(py_alt, py_alt_later)]
check(all(n == w for n, w in zip(nights, want)), "isNight(): zjutraj pod −3°, zvečer pod −12°")
check(any(a < DAWN and a >= DUSK for a in py_alt) and any(w != (a < DAWN) for w, a in zip(want, py_alt)),
      "mreža vsebuje točke, kjer meji dawn in dusk dasta različen izid")
check(any(nights) and not all(nights), "čez leto je del točk dan in del noč")


def local(y, mo, d, h, mi):
    """Ljubljanski čas -> ms UTC (zimski čas +1, poletni +2; datuma sta izbrana sredi sezone)."""
    off = 1 if mo in (12, 1, 2) else 2
    return int(datetime(y, mo, d, h, mi, tzinfo=timezone(timedelta(hours=off))).timestamp() * 1000)


cases = [
    ("pozimi opoldne je dan", local(2026, 12, 12, 12, 0), False),
    ("pozimi ob 16:45 je kartica še vidna (sonce zašlo ob 16:20, mrak)", local(2026, 12, 12, 16, 45), False),
    ("pozimi ob 17:20 je še vidna (Filip: do 17:30)", local(2026, 12, 12, 17, 20), False),
    ("pozimi ob 17:40 je že noč", local(2026, 12, 12, 17, 40), True),
    ("pozimi ob 6:30 je še noč", local(2026, 12, 12, 6, 30), True),
    ("pozimi ob 8:00 je dan", local(2026, 12, 12, 8, 0), False),
    ("poleti ob 5:00 je dan", local(2026, 6, 21, 5, 0), False),
    ("poleti ob 21:30 je še vidna (mrak)", local(2026, 6, 21, 21, 30), False),
    ("poleti ob 23:00 je noč", local(2026, 6, 21, 23, 0), True),
    ("poleti ob 20:00 je še dan", local(2026, 6, 21, 20, 0), False),
    ("polnoč je noč", local(2026, 6, 21, 0, 30), True),
]
res = node_json(
    "const c=require('./cam/cam.js');const t=%s;console.log(JSON.stringify(t.map(ms=>c.isNight(ms))))"
    % json.dumps([c[1] for c in cases])
)
for (name, _ms, want), got in zip(cases, res):
    check(got == want, name)

# Drug prag prek parametra (data-night-alt): z mejo −12° je poleti ob 22:00 še »dan«
ms = local(2026, 6, 21, 22, 0)
a = node_json("const c=require('./cam/cam.js');console.log(JSON.stringify([c.isNight(%d,-3),c.isNight(%d,-12)]))" % (ms, ms))
check(a == [True, False], "drug prag (−12°) premakne mejo noči")

# Pogodba app.js ↔ cam.js za temperaturo na sliki: app.js objavi window.__wxObs = {temp, t} in dogodek wx:obs, cam.js ju bere.
import os
import re
_R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = open(os.path.join(_R, "app.js"), encoding="utf-8").read()
CAM = open(os.path.join(_R, "cam", "cam.js"), encoding="utf-8").read()
m = re.search(r"window\.__wxObs=\{([^}]*)\}", APP)
check(m is not None, "app.js objavi window.__wxObs")
check(m is not None and set(re.findall(r"(\w+):", m.group(1))) == {"temp", "t"}, "window.__wxObs nosi samo temp in t (nobenih drugih polj)")
check("'wx:obs'" in APP and "'wx:obs'" in CAM, "oba uporabljata dogodek wx:obs")
check("window.__wxObs" in CAM, "cam.js bere window.__wxObs")
sig = re.search(r"window\.__wxObs=.*?\n", APP)
check(sig is not None and "indoor" not in sig.group(0).lower() and "tempinf" not in sig.group(0).lower(), "objava temperature ne omenja notranjih meritev")
check("_lastObsTime" in (sig.group(0) if sig else ""), "čas meritve je čas postaje (_lastObsTime), ne čas klica")

if fails:
    print(f"\n{fails} napak")
    sys.exit(1)
print("\nvse v redu")
