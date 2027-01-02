#!/usr/bin/env python3
"""Animacija »Ursidi 22. 12.: kje iskati in kaj naredi luna« (noč 22. → 23. 12. 2026), pogled proti severu iz Rečice.

Ena sama animacija (SVG + JS, funkcija render(t)) se uporabi na dva načina:
  * vdelana v članek (`inline_html()`: predvajalnik z gumbom in drsnikom, brez zvoka),
  * posnetek v MP4 za FB/IG (`--video`: Playwright korak za korakom pokliče render(t), ffmpeg sestavi film).

Številke so IZRAČUNANE, nič ni vtipkano (razen podatkov o roju, ki so iz IMO):
  - radiant (IMO, koledar 2026): rektascenzija 217°, deklinacija +76°, ZHR 10, vrh 22. 12. ob 22 h UT (= 23.00 po našem času),
  - višina radianta in zvezd: pretvorba ekvatorskih koordinat v višino/azimut za Rečico (tools/nebo_efemeride.py),
  - luna (višina, osvetljenost) in sonce (višina): tools/nebo_efemeride.py in sonce_horizont.py; astronomska noč = sonce pod −18°,
  - obzorje na severu: data/horizons.json (Copernicus DEM, isto kot /sonce-v-dolini/).
Idealna frekvenca = ZHR × sin(višina radianta) (poenostavitev: brez omejitve zaradi lune, svetlobe in mejne magnitude).

Utrinki v animaciji so PONAZORITEV (naključni, a z isto porazdelitvijo sijaja kot pri roju, r = 2,8): število vidnih utrinkov ni napoved.
Luna je v animaciji ravna ploskev (brez faze), osvetljenost je izpisana. Položaj zvezd je iz kataloga, ki ga poznam po spominu (natančnost okoli
0,1°, dovolj za ponazoritev): oznake na sliki so Severnica, Kochab, Mali voz, Veliki voz, Kasiopeja.

Uporaba:
  python3 tools/ursidi_animacija.py --html OUT.html [--story]    samostojna stran za posnetek
  python3 tools/ursidi_animacija.py --video [--poster FILE@t]    MP4 (feed 1080x1350 in zgodba 1080x1920)
"""
import datetime
import json
import math
import os
import random
import subprocess
import sys
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nebo_efemeride as ne  # noqa: E402
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "ursidi-1222"
IMG_DIR = os.path.join(ROOT, "img", SLUG)
TZ = ZoneInfo("Europe/Ljubljana")
NB = " "
TOTAL = 44.0
DAY = datetime.date(2026, 12, 22)                 # večer noči 22. → 23. 12. 2026
START_H = 18                                      # začetek časovnega traku (lokalno)
SPAN_MIN = 14 * 60                                # do 8.00
STEP_MIN = 5
RA_RAD, DEC_RAD = 217.0, 76.0                     # radiant (IMO 2026)
ZHR = 10
R_IDX = 2.8                                       # populacijski indeks (IMO, Ursidi)
PEAK_UT = (22, 0)                                 # vrh po IMO: 22. 12. ob 22 h UT
AZ_HALF = 75                                      # prikazani azimuti: sever ± 75°
ALT_MAX = 72
# Windows za primerjavo (minute od 18.00): okoli vrha (23.00) in pred zoro (5.00)
WIN_PEAK, WIN_DAWN = (270, 330), (630, 690)
PAN_DEG = 28                                      # v zadnji sceni se pogled premakne proti zahodu (luna zaide za hrib)
HW0, HW1 = -140, 96                               # azimuti obzorja za premik pogleda (glede na sever)
N_BG = 600                                        # šibkejše zvezde v ozadju

# ime, rektascenzija (°), deklinacija (°), sijaj (mag) -- zvezde Malega in Velikega voza ter Kasiopeje
STARS = [
    ("Severnica", 37.95, 89.26, 2.0), ("Yildun", 263.05, 86.59, 4.35), ("ε Mali voz", 251.49, 82.04, 4.2), ("ζ Mali voz", 236.01, 77.79, 4.3),
    ("η Mali voz", 244.38, 75.76, 4.95), ("Pherkad", 230.18, 71.83, 3.0), ("Kochab", 222.68, 74.16, 2.1),
    ("Dubhe", 165.93, 61.75, 1.8), ("Merak", 165.46, 56.38, 2.4), ("Phecda", 178.46, 53.69, 2.4), ("Megrez", 183.86, 57.03, 3.3),
    ("Alioth", 193.51, 55.96, 1.8), ("Mizar", 200.98, 54.93, 2.2), ("Alkaid", 206.89, 49.31, 1.9),
    ("Caph", 2.29, 59.15, 2.3), ("Schedar", 10.13, 56.54, 2.2), ("γ Kasiopeja", 14.18, 60.72, 2.5), ("Ruchbah", 21.45, 60.24, 2.7), ("ε Kasiopeja", 28.60, 63.67, 3.4),
]
LINES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3),            # Mali voz
         (7, 8), (8, 9), (9, 10), (10, 7), (10, 11), (11, 12), (12, 13),   # Veliki voz
         (14, 15), (15, 16), (16, 17), (17, 18)]                           # Kasiopeja


def nf(x, d=1):
    return f"{abs(x):.{d}f}".replace(".", ",")


def dur(m):
    m = int(round(m))
    if m < 60:
        return f"{m}{NB}min"
    return f"{m // 60}{NB}h {m % 60}{NB}min"


def clock(minute_from_start):
    m = (START_H * 60 + int(round(minute_from_start))) % 1440
    return f"{m // 60}.{m % 60:02d}"


def galactic_to_eq(l_deg, b_deg):
    """Galaktične (l, b) -> ekvatorialne (RA, Dec) J2000; severni galaktični pol RA 192,85948°, Dec 27,12825°, l(NCP) 122,93192°."""
    a_g, d_g, l_n = math.radians(192.85948), math.radians(27.12825), math.radians(122.93192)
    l, b = math.radians(l_deg), math.radians(b_deg)
    sd = math.sin(b) * math.sin(d_g) + math.cos(b) * math.cos(d_g) * math.cos(l_n - l)
    dec = math.asin(max(-1, min(1, sd)))
    y = math.cos(b) * math.sin(l_n - l)
    x = math.sin(b) * math.cos(d_g) - math.cos(b) * math.sin(d_g) * math.cos(l_n - l)
    ra = (math.degrees(math.atan2(y, x)) + math.degrees(a_g)) % 360
    return ra, math.degrees(dec)


def eq_to_galactic_b(ra_deg, dec_deg):
    """Galaktična širina b (°) iz ekvatorialnih koordinat (preverjanje: Kasiopeja in Labod ležita v ravnini Rimske ceste)."""
    a_g, d_g = math.radians(192.85948), math.radians(27.12825)
    ra, dec = math.radians(ra_deg), math.radians(dec_deg)
    sb = math.sin(dec) * math.sin(d_g) + math.cos(dec) * math.cos(d_g) * math.cos(ra - a_g)
    return math.degrees(math.asin(max(-1, min(1, sb))))


def build_data():
    hz = sh.load_horizons()
    rec = next(p for p in hz["places"] if p["id"] == "recica")
    lat, lon = rec["lat"], rec["lon"]
    t0 = datetime.datetime(DAY.year, DAY.month, DAY.day, START_H, tzinfo=TZ)
    unix = np.array([t0.timestamp() + 60.0 * k for k in range(SPAN_MIN + 1)])     # 1-minutni
    jd = ne.jd_from_unix(unix)
    lst = ne.lst_deg(jd, lon)
    ra_alt, ra_az = ne.altaz(RA_RAD, DEC_RAD, lst, lat)
    m_alt, m_az, m_ill, _ = ne.moon_state(unix, lat, lon)
    s_alt, _ = sh.sun_position(lat, lon, unix)
    up = m_alt > ne.RISE_DEG
    dark = s_alt < -18
    moon_segs = ne.segments(up)
    dark_segs = ne.segments(dark)
    dark_nomoon = int((dark & ~up).sum())
    assert up[0] and not up[-1], "luna mora biti ob 18.00 nad obzorjem in ob 7.00 že pod njim (sicer je besedilo napačno)"
    set_min = moon_segs[0][1]
    assert len(moon_segs) == 1 and 6 * 60 <= set_min - 0 <= SPAN_MIN, moon_segs
    assert dark_segs and dark_segs[0][0] < 60 and dark_segs[-1][1] < SPAN_MIN, dark_segs
    hor_m = sh.horizon_at(rec["horizon"], m_az)
    hidden = m_alt < hor_m
    hill_min = next((i for i in range(120, len(hidden)) if hidden[i]), None)
    assert hill_min is not None and up[hill_min], "luna naj bi bila ob zakritju še nad ravnim obzorjem"
    dark_end = dark_segs[-1][1]
    gap = int((dark & (~up | hidden)).sum())
    assert 8 <= gap <= 40 and hill_min < dark_end, (hill_min, dark_end, gap)
    WIN_HILL = (WIN_DAWN[1], dark_end + 10)
    ill = float(m_ill[WIN_PEAK[0] + 30])
    assert 0.93 <= ill <= 0.995, ill
    peak_local = (datetime.datetime(DAY.year, DAY.month, DAY.day, PEAK_UT[0], PEAK_UT[1], tzinfo=datetime.timezone.utc)).astimezone(TZ)
    peak_min = int((peak_local - t0).total_seconds() // 60)
    assert peak_local.hour == 23 and 0 < peak_min < SPAN_MIN, peak_local

    idx = list(range(0, SPAN_MIN + 1, STEP_MIN))
    def arr(a, d=1):
        return [round(float(a[i]), d) for i in idx]

    def win(w):
        a, b = w
        mid = (a + b) // 2
        return {"a": a, "b": b, "ra": round(float(ra_alt[mid]), 1), "moon": round(float(m_alt[mid]), 1),
                "rate": ZHR * math.sin(math.radians(float(ra_alt[mid])))}
    wp, wd = win(WIN_PEAK), win(WIN_DAWN)
    assert wp["moon"] > 45 and wd["moon"] < 20 and wd["ra"] > wp["ra"] + 10, (wp, wd)   # zgodba: ob vrhu luna visoko, pred zoro nizko, radiant višje

    # obzorje proti severu (azimut -75..+75 okoli severa)
    az_list = [(a % 360) for a in range(-AZ_HALF, AZ_HALF + 1)]
    H = [round(float(sh.horizon_at(rec["horizon"], float(a))), 1) for a in az_list]

    Hw = [round(float(sh.horizon_at(rec["horizon"], float(a % 360))), 1) for a in range(HW0, HW1 + 1)]

    # ponazoritev utrinkov: naključni, s porazdelitvijo sijaja po populacijskem indeksu; število = idealna frekvenca × 1 h
    rng = random.Random(122212)
    meteors = {}
    for key, w in (("peak", wp), ("dawn", wd)):
        n = int(round(w["rate"]))
        lst_ = []
        us = [(i + 0.5) / n for i in range(n)]                   # stratificirani kvantili: reprezentativna porazdelitev sijaja
        rng.shuffle(us)
        for i in range(n):
            mag = 6.5 + math.log(us[i]) / math.log(R_IDX)         # P(m < M) = r^(M − 6,5)
            lst_.append({"t": round(0.07 + 0.86 * (i + rng.random() * 0.7) / n, 3), "th": round(rng.uniform(0, 360), 1),
                         "d0": round(rng.uniform(70, 230), 0), "len": round(rng.uniform(110, 230), 0), "mag": round(mag, 2)})
        meteors[key] = lst_

    # zadnji prizor: v temnem oknu (od zakritja lune do astronomske zore) ob idealnem nebu pričakujemo ZHR·sin(h)·trajanje utrinkov
    w_h = (WIN_HILL[0], WIN_HILL[1])
    a_f, b_f = (hill_min - w_h[0]) / (w_h[1] - w_h[0]), (dark_end - w_h[0]) / (w_h[1] - w_h[0])
    n_late = max(1, int(round(ZHR * math.sin(math.radians(float(ra_alt[(hill_min + dark_end) // 2]))) * gap / 60)))
    late = []
    for i in range(n_late):
        late.append({"t": round(a_f + (b_f - a_f) * (0.15 + 0.7 * (i + 0.5) / n_late), 3), "th": round(rng.uniform(0, 360), 1),
                     "d0": round(rng.uniform(80, 200), 0), "len": round(rng.uniform(140, 230), 0), "mag": 4.4})
    meteors["late"] = late
    # razlaga radianta: deset utrinkov, katerih poti se nazaj stikajo v radiantu (naklonski koti enakomerno po krogu)
    ths = [i * 36 + rng.uniform(-9, 9) for i in range(10)]
    rng.shuffle(ths)
    meteors["demo"] = [{"ts": round(1.5 + 0.43 * i, 2), "th": round(th % 360, 1), "d0": round(rng.uniform(55, 120), 0),
                        "len": round(rng.uniform(150, 260), 0), "mag": 2.0} for i, th in enumerate(ths)]

    rng2 = random.Random(1222)
    bg = []
    for _ in range(N_BG):
        dec = math.degrees(math.asin(rng2.uniform(math.sin(math.radians(-6)), 1.0)))
        bg.append([round(rng2.uniform(0, 360), 1), round(dec, 1), round(3.6 + 2.7 * rng2.random() ** 0.55, 2), rng2.randrange(4)])
    # Rimska cesta: mehke lise vzdolž galaktične ravnine (shematsko, brez podrobnosti); širina ~ ±5°
    rng3 = random.Random(2026)
    mw = []
    for _ in range(420):
        l = rng3.uniform(0, 360)
        b = max(-14, min(14, rng3.gauss(0, 4.2)))
        ra_, dec_ = galactic_to_eq(l, b)
        mw.append([round(ra_, 1), round(dec_, 1), round(rng3.uniform(4.5, 8.5), 1), round(rng3.uniform(0.025, 0.06), 3)])

    END = clock(SPAN_MIN)
    ra_lo, ra_hi = float(ra_alt.min()), float(ra_alt[-1])
    ra_start = float(ra_alt[0])
    moon_set = clock(set_min)
    dawn = clock(dark_segs[-1][1])
    dusk = clock(dark_segs[0][0])
    k_pct = int(round(ill * 100))

    sc = {"intro": (0.0, 6.0), "idea": (6.0, 15.0), "peak": (15.0, 23.2), "dawn": (23.2, 31.2), "hill": (31.2, 37.4), "sum": (37.4, TOTAL)}
    scenes = [
        {"a": sc["intro"][0], "b": sc["intro"][1], "head": "Ursidi: meteorski roj pred božičem",
         "sub": ["Vrh roja bo 22. 12. ob 23.00 (IMO).", f"Ob idealnem nebu do {ZHR} utrinkov na uro."], "result": []},
        {"a": sc["idea"][0], "b": sc["idea"][1], "sw0": 7.7, "sw1": 14.3, "head": "Radiant je blizu Kochaba",
         "sub": ["Zdi se, da utrinki izhajajo iz Malega voza.", f"Od {clock(0)} do {END} se radiant dvigne s {nf(ra_start, 0)}° na {nf(ra_hi, 0)}°."],
         "result": [f"Luna nad ravnim obzorjem zaide ob {moon_set},", f"astronomska noč pa traja od {dusk} do {dawn}."]},
        {"a": sc["peak"][0], "b": sc["peak"][1], "sw0": 15.6, "sw1": 22.4, "head": f"Ob {clock((WIN_PEAK[0] + WIN_PEAK[1]) // 2)}: luna je visoko",
         "sub": [f"Radiant je {nf(wp['ra'], 0)}° visoko, luna pa {nf(wp['moon'], 0)}°.", "Mesečina zasenči šibkejše utrinke."],
         "result": [f"Ob idealnem nebu brez lune bi jih bilo okoli {nf(wp['rate'], 0)} na uro,", "luna pa jih večino zasenči."]},
        {"a": sc["dawn"][0], "b": sc["dawn"][1], "sw0": 23.8, "sw1": 30.4, "head": f"Ob {clock((WIN_DAWN[0] + WIN_DAWN[1]) // 2)}: luna je nizko",
         "sub": [f"Radiant je {nf(wd['ra'], 0)}° visoko, luna pa le {nf(wd['moon'], 0)}°.", f"Astronomska zora se začne ob {dawn}."],
         "result": [f"Ob idealnem nebu brez lune bi jih bilo okoli {nf(wd['rate'], 0)} na uro,", "luna pa je že nizko nad obzorjem."]},
        {"a": sc["hill"][0], "b": sc["hill"][1], "sw0": 31.8, "sw1": 36.4, "head": f"Ob {clock(hill_min)}: luna za hribom",
         "sub": [f"Na Rečici hrib zakrije luno okoli {clock(hill_min)}.", f"Do astronomske zore ob {dawn} ostane", f"{dur(gap)} temnega neba brez lune."],
         "result": []},
        {"a": sc["sum"][0], "b": sc["sum"][1], "sw0": None, "sw1": None, "head": "Na kratko", "sub": [], "result": []},
    ]
    summary = [
        ["23.00", ["22. 12.: vrh po IMO", "(22 h UT; čas vrha je negotov)."]],
        [f"{k_pct}{NB}%", ["Osvetljenost lune. Nad ravnim", f"obzorjem zaide ob {moon_set}."]],
        [f"{nf(ra_start, 0)}° → {nf(ra_hi, 0)}°", [f"Višina radianta od {clock(0)} do {END}.", "Opazujte proti severu."]],
        [dur(gap), ["Temno nebo brez lune na Rečici.", "Na ravnem obzorju: " + dur(dark_nomoon) + "."]],
    ]
    steps = [
        f"Po podatkih IMO bodo Ursidi dosegli vrhunec 22. decembra ob 22.00 UT, to je ob 23.00 po našem času. ZHR je {ZHR}. Radiant je v ozvezdju Malega voza, blizu zvezde Kochab, in se ne spusti pod obzorje.",
        f"Radiant se v noči z 22. na 23. december dvigne s {nf(ra_start, 0)}° ob 18.00 na {nf(ra_hi, 0)}° ob {END}. Ob idealnem nebu bi lahko ob 23.00 videli okoli {nf(wp['rate'], 0)} utrinkov na uro, ob 5.00 pa okoli {nf(wd['rate'], 0)}.",
        f"Luna bo {k_pct}-odstotno osvetljena. Ob 23.00 bo {nf(wp['moon'], 0)}° visoko, ob 5.00 pa le še {nf(wd['moon'], 0)}°. Nad ravnim obzorjem bo zašla ob {moon_set}. Astronomska noč se konča ob {dawn}, zato na območjih z ravnim obzorjem temnega neba brez lune ne bo ({dur(dark_nomoon)}).",
        f"Na Rečici luno okoli {clock(hill_min)} zakrije hrib. Astronomska noč se konča ob {dawn}, zato bo po izračunu na voljo približno {dur(gap)} temnega neba brez lune.",
    ]
    return {
        "total": TOTAL, "azHalf": AZ_HALF, "altMax": ALT_MAX, "span": SPAN_MIN, "step": STEP_MIN,
        "lst0": round(float(lst[0]), 4), "lstRate": 0.25068447, "lat": lat, "radiant": [RA_RAD, DEC_RAD],
        "raAlt": arr(ra_alt), "raAz": arr(ra_az), "moonAlt": arr(m_alt), "moonAz": arr(m_az), "sunAlt": arr(s_alt),
        "moonUp": moon_segs, "dark": dark_segs, "peakMin": peak_min, "ill": round(ill, 3), "zhr": ZHR,
        "stars": [[n, r, d, m] for n, r, d, m in STARS], "lines": [list(x) for x in LINES], "bg": bg, "H": H,
        "win": {"peak": wp, "dawn": wd, "hill": {"a": WIN_HILL[0], "b": WIN_HILL[1]}}, "meteors": meteors,
        "moonSet": moon_set, "hillMin": hill_min, "darkEnd": dark_end, "hillAlt": arr(hor_m), "zoomA": hill_min - 38, "zoomB": dark_end + 18, "gap": gap, "pan": PAN_DEG, "Hw": Hw, "hw0": HW0, "mw": mw,
        "sumT": {"dark": [37.0, 37.7], "items": [38.2, 38.75, 39.3, 39.85], "n1": 41.0, "n2": 42.0},
        "scenes": scenes, "summary": summary, "steps": steps, "poster": 34.6,
        "labels": {"clock": "ura", "rate": "idealno nebo brez lune", "per": "na uro",
                   "radiant": "radiant", "polaris": "Severnica", "kochab": "Kochab", "malivoz": "MALI VOZ", "velikivoz": "VELIKI VOZ", "kasiopeja": "KASIOPEJA",
                   "moonrow": "luna nad obzorjem", "darkrow": "astronomska noč", "peak": "vrh",
                   "place": ["Pogled proti severu · Rečica", "Pogled proti severu · Rečica", "Okoli vrha roja", "Pred zoro", "Luna zaide za hrib", ""],
                   "dark14": dur(gap), "leg": ["radiant", "luna", "hrib v smeri lune", "astronomska noč"],
                   "chipr": "radiant", "chipm": "luna", "illum": f"luna {k_pct}{NB}%",
                   "dirs": [[-60, "SZ"], [0, "S"], [60, "SV"]],
                   "note1": "Ponazoritev: utrinki so prikazani naključno; njihovo število ni napoved.",
                   "note2": "Oblačnost: meteorec.si/nebo-nocoj/",
                   "foot": "Shematski prikaz izračuna, ne meritev · IMO, Copernicus DEM · meteorec.si"},
    }


SVG_CSS = ".ur-t{font-family:Inter,'Helvetica Neue',Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}"

STATIC_SVG = """<svg id="ur-svg" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="__ARIA__" preserveAspectRatio="xMidYMid meet">
<defs>
<clipPath id="ur-cc"><rect x="66" y="1098" width="948" height="140"/></clipPath>
<linearGradient id="ur-skyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="900"><stop id="ur-sky0" offset="0" stop-color="#050913"/><stop id="ur-sky1" offset="1" stop-color="#0e1a33"/></linearGradient>
<radialGradient id="ur-mglow"><stop offset="0" stop-color="#fff3c4" stop-opacity=".62"/><stop offset=".35" stop-color="#fff3c4" stop-opacity=".22"/><stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></radialGradient>
<linearGradient id="ur-mskyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="900"><stop offset="0" stop-color="#6a7fa8" stop-opacity=".25"/><stop offset="1" stop-color="#9fb0cf" stop-opacity=".85"/></linearGradient>
<radialGradient id="ur-sg"><stop offset="0" stop-color="#d7e4ff" stop-opacity=".55"/><stop offset=".4" stop-color="#bcd0ff" stop-opacity=".14"/><stop offset="1" stop-color="#bcd0ff" stop-opacity="0"/></radialGradient>
<radialGradient id="ur-mwg"><stop offset="0" stop-color="#b9c9f0" stop-opacity="1"/><stop offset=".55" stop-color="#9fb4e6" stop-opacity=".45"/><stop offset="1" stop-color="#9fb4e6" stop-opacity="0"/></radialGradient>
<radialGradient id="ur-rglow"><stop offset="0" stop-color="#fb923c" stop-opacity=".55"/><stop offset=".45" stop-color="#fb923c" stop-opacity=".16"/><stop offset="1" stop-color="#fb923c" stop-opacity="0"/></radialGradient>
<linearGradient id="ur-hazeg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6f8cc4" stop-opacity="0"/><stop offset="1" stop-color="#6f8cc4" stop-opacity=".55"/></linearGradient>
<linearGradient id="ur-areag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fb923c" stop-opacity=".42"/><stop offset="1" stop-color="#fb923c" stop-opacity="0"/></linearGradient>
<linearGradient id="ur-areag2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dbe4f5" stop-opacity=".26"/><stop offset="1" stop-color="#dbe4f5" stop-opacity="0"/></linearGradient>
<linearGradient id="ur-bandg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7aa7ff" stop-opacity=".38"/><stop offset="1" stop-color="#7aa7ff" stop-opacity=".1"/></linearGradient>
</defs>
<style>__CSS__</style>
<rect id="ur-sky" x="-10" y="-400" width="1100" height="1300" fill="url(#ur-skyg)"/>
<rect id="ur-mglowsky" x="-10" y="-400" width="1100" height="1300" fill="url(#ur-mskyg)" opacity="0"/>
<g id="ur-mw"></g>
<g id="ur-bgstars"></g>
<g id="ur-trails" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0"></g>
<g id="ur-lines" stroke="#7f94c0" stroke-width="2" stroke-linecap="round" opacity="0"></g>
<g id="ur-stars"></g>
<g id="ur-moon" opacity="0"><circle id="ur-mg" r="150" fill="url(#ur-mglow)"/><circle id="ur-mh" r="46" fill="none" stroke="#fff3c4" stroke-width="2" opacity=".18"/><circle id="ur-md" r="24" fill="#fff0c0"/>
<circle id="ur-m1" r="6" fill="#d9c98f" opacity=".5"/><circle id="ur-m2" r="4.5" fill="#d9c98f" opacity=".42"/><circle id="ur-m3" r="3.5" fill="#d9c98f" opacity=".4"/></g>
<g id="ur-spokes" fill="none" stroke="#fb923c" stroke-width="2" stroke-dasharray="3 9" stroke-linecap="round"></g>
<g id="ur-meteors" stroke-linecap="round"></g>
<g id="ur-radiant" opacity="0"><circle id="ur-rg" r="90" fill="url(#ur-rglow)"/><circle id="ur-rc" r="19" fill="none" stroke="#fb923c" stroke-width="3"/><circle id="ur-rd" r="4" fill="#fb923c"/>
<line id="ur-rh" stroke="#fb923c" stroke-width="3" stroke-linecap="round"/><line id="ur-rv" stroke="#fb923c" stroke-width="3" stroke-linecap="round"/>
<rect id="ur-rb" rx="13" height="38" fill="#0b1220" fill-opacity=".72" stroke="#fb923c" stroke-opacity=".55" stroke-width="1.5"/>
<text id="ur-rt" class="ur-t" font-size="24" font-weight="800" fill="#fdba74"></text></g>
<g id="ur-names" class="ur-t" font-size="22" font-weight="700" fill="#b8c7e6" style="paint-order:stroke;stroke:#050913;stroke-width:5px;stroke-linejoin:round" opacity="0"></g>
<rect id="ur-haze" x="-10" y="700" width="1100" height="220" fill="url(#ur-hazeg)" opacity=".4"/>
<path id="ur-far" d="" fill="#0b1527" stroke="#2a3d66" stroke-width="3" stroke-linejoin="round"/>
<path id="ur-near" d="" fill="#060b17"/>
<path id="ur-trees" d="" fill="#03060d"/>
<g id="ur-dirs" class="ur-t" font-size="24" font-weight="700" fill="#8da2c9" text-anchor="middle"></g>
<g id="ur-resg" class="ur-t" opacity="0"><rect id="ur-resb" x="40" y="302" rx="16" height="46" width="10" fill="#0b1220" fill-opacity=".74" stroke="#fb923c" stroke-opacity=".5" stroke-width="1.5"/>
<text id="ur-res" x="62" y="334" font-size="25" font-weight="700" fill="#fdba74"></text>
<text id="ur-res2" x="62" y="372" font-size="25" font-weight="700" fill="#fdba74"></text></g>
<g id="ur-hud" class="ur-t" opacity="0">
<rect x="40" y="942" width="1000" height="360" rx="26" fill="#0f1a31" stroke="#25365a" stroke-width="2"/>
<text id="ur-place" x="76" y="988" font-size="29" font-weight="700" fill="#cbd7ee"></text>
<text id="ur-chip" x="1004" y="988" font-size="25" font-weight="800" text-anchor="end" fill="#fdba74"></text>
<text x="76" y="1030" font-size="22" fill="#8da2c9">__CLOCKL__</text>
<text id="ur-clock" x="76" y="1098" font-size="76" font-weight="800" fill="#f1f5ff">18.00</text>
<text x="1004" y="1030" font-size="22" fill="#8da2c9" text-anchor="end">__RATEL__</text>
<text id="ur-rate" x="1004" y="1088" font-size="54" font-weight="800" fill="#fb923c" text-anchor="end">0</text>
<g id="ur-grid" stroke="#233459" stroke-width="1.5"></g>
<g id="ur-gridl" font-size="16" fill="#5b6f98" text-anchor="end"></g>
<g id="ur-chart" clip-path="url(#ur-cc)">
<rect id="ur-hband" x="0" y="1108" width="0" height="116" rx="6" fill="url(#ur-bandg)" opacity="0"/>
<path id="ur-ma" d="" fill="url(#ur-areag2)"/><path id="ur-ra" d="" fill="url(#ur-areag)"/>
<path id="ur-hl" d="" fill="none" stroke="#9fb4dc" stroke-width="2.5" stroke-dasharray="2 7" stroke-linecap="round" opacity=".9"/>
<path id="ur-ml" d="" fill="none" stroke="#e6edfb" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
<path id="ur-rl" d="" fill="none" stroke="#fb923c" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
<g id="ur-darkbars"></g>
<line id="ur-peakl" x1="0" x2="0" y1="1110" y2="1224" stroke="#fb923c" stroke-width="2" stroke-dasharray="4 5" opacity=".8"/>
<line id="ur-cur" x1="76" x2="76" y1="1106" y2="1226" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
<circle id="ur-dm" r="8" fill="#e6edfb" stroke="#0f1a31" stroke-width="3"/><circle id="ur-dr" r="8.5" fill="#fb923c" stroke="#0f1a31" stroke-width="3"/>
</g>
<text id="ur-hlab" x="0" y="1104" font-size="21" font-weight="800" fill="#cfe0ff" text-anchor="middle" opacity="0"></text>
<g id="ur-ticks" font-size="21" fill="#8da2c9" text-anchor="middle"></g>
<text x="540" y="1287" font-size="18" text-anchor="middle" fill="#8da2c9"><tspan fill="#fdba74" font-weight="700">__LEG0__</tspan><tspan dx="20" fill="#e6edfb" font-weight="700">__LEG1__</tspan><tspan dx="20" fill="#b9c9ea" font-weight="700">__LEG2__</tspan><tspan dx="20" fill="#8fb0f5" font-weight="700">__LEG3__</tspan></text>
</g>
<rect id="ur-dark" x="-10" y="-400" width="1100" height="2100" fill="#0b1220" opacity="0"/>
<g id="ur-sum" class="ur-t" opacity="0"></g>
<g id="ur-head" class="ur-t">
<text x="40" y="92" font-size="28" font-weight="800" fill="#fb923c" letter-spacing="2.5">URSIDI · NOČ 22. → 23. 12.</text>
<text x="1040" y="92" font-size="28" font-weight="800" fill="#f1f5ff" text-anchor="end" letter-spacing="1">METEOREC</text>
</g>
<g id="ur-foot" class="ur-t"><text x="40" y="1326" font-size="22" fill="#7f93b8">__FOOT__</text>
<rect id="ur-prog" x="0" y="1340" width="0" height="6" fill="#fb923c"/></g>
</svg>"""


JS = r"""
(function(){
'use strict';
var D=window.UR_DATA, TOT=D.total, NS='http://www.w3.org/2000/svg';
var svg=document.getElementById('ur-svg');
if(window.UR_STORY) svg.setAttribute('viewBox','0 -285 1080 1920');
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function $(i){return document.getElementById(i)}
function cl(x,a,b){return x<a?a:x>b?b:x}
function sm(x){x=cl(x,0,1);return x*x*(3-2*x)}
function seg(t,a,b){return sm((t-a)/(b-a))}
function lerp(a,b,x){return a+(b-a)*x}
function pad(n){return (n<10?'0':'')+n}
function hex(c){return [parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)]}
function hx(a,b,x){var A=hex(a),B=hex(b);return '#'+[0,1,2].map(function(i){return ('0'+Math.round(lerp(A[i],B[i],x)).toString(16)).slice(-2)}).join('')}
function rd(x){return Math.round(x)}
function dg(a){return a*Math.PI/180}
function fx(x){return x.toFixed(1)}

var AH=D.azHalf, XPD=1000/(2*AH), HB=900, YPD=520/D.altMax, PAN=0;
function X(azp){return 540+(azp-PAN)*XPD}           /* azp: azimut glede na sever, −180..180 */
function Y(a){return HB-a*YPD}
function norm(az){az=((az%360)+360)%360;return az>180?az-360:az}
function interp(A,m){var f=cl(m/D.step,0,A.length-1.0001),i=Math.floor(f);return lerp(A[i],A[i+1],f-i)}
function altaz(ra,dec,lst){
 var ha=dg(lst-ra),la=dg(D.lat),de=dg(dec);
 var sa=Math.sin(la)*Math.sin(de)+Math.cos(la)*Math.cos(de)*Math.cos(ha);
 var alt=Math.asin(cl(sa,-1,1))*180/Math.PI;
 var az=(Math.atan2(Math.sin(ha),Math.cos(ha)*Math.sin(la)-Math.tan(de)*Math.cos(la))*180/Math.PI+180)%360;
 return [alt,az];}
function rnd(i){var s=Math.sin(i*12.9898+78.233)*43758.5453;return s-Math.floor(s)}

var SC=D.scenes, S_IDEA=SC[1], S_PEAK=SC[2], S_DAWN=SC[3], S_HILL=SC[4], S_SUM=SC[5], T=D.sumT;

/* ---------- obzorje: dva sloja hribov + drevesa (zgornja črta je DEM) ---------- */
var HW=D.Hw, HW0=D.hw0;
function hwAt(azp){var f=cl(azp-HW0,0,HW.length-1.001),i=Math.floor(f);return lerp(HW[i],HW[i+1],f-i)}
function nearOff(azp){return 34+14*Math.sin(azp*0.31+1.3)+8*Math.sin(azp*0.83)}   /* px pod DEM-črto */
var gKey='';
function buildGround(){
 var k=PAN.toFixed(2);if(k===gKey)return;gKey=k;
 var far='',near='',trees='',first=true,x,y,i,xf=0,yf0=0,yn0=0,xl=0,yl=0,yln=0;
 var a0=PAN-84,a1=PAN+84;
 for(i=0;i<HW.length;i++){var azp=HW0+i;if(azp<a0||azp>a1)continue;
  x=X(azp);y=HB-HW[i]*YPD;
  if(first){xf=x;yf0=y;yn0=y+nearOff(azp);far+='M'+fx(x-60)+','+fx(y);near+='M'+fx(x-60)+','+fx(yn0)}
  far+='L'+fx(x)+','+fx(y);near+='L'+fx(x)+','+fx(y+nearOff(azp));xl=x;yl=y;yln=y+nearOff(azp);first=false}
 far+='L'+fx(xl+60)+','+fx(yl)+'L'+fx(xl+60)+',1700L'+fx(xf-60)+',1700Z';near+='L'+fx(xl+60)+','+fx(yln)+'L'+fx(xl+60)+',1700L'+fx(xf-60)+',1700Z';
 for(var az=a0;az<a1;az+=0.55+0.9*rnd(az*3.1)){
  var yn=HB-hwAt(az)*YPD+nearOff(az),h=15+19*rnd(az*7.7),w=0.34*h,yf=HB-hwAt(az)*YPD;
  var tip=Math.max(yn-h,yf+3);x=X(az);
  trees+='M'+fx(x-w)+','+fx(yn+2)+'L'+fx(x)+','+fx(tip)+'L'+fx(x+w)+','+fx(yn+2)+'Z'}
 $('ur-far').setAttribute('d',far);$('ur-near').setAttribute('d',near);$('ur-trees').setAttribute('d',trees);
 var dG=$('ur-dirs');while(dG.firstChild)dG.removeChild(dG.firstChild);
 D.labels.dirs.forEach(function(d){var xx=X(d[0]);if(xx<30||xx>1050)return;
  el('line',{x1:xx,x2:xx,y1:HB+4,y2:HB+16,stroke:'#5b6f98','stroke-width':3},dG);var t=el('text',{x:xx,y:HB+38},dG);t.textContent=d[1]})}

/* ---------- Rimska cesta (shematsko) ---------- */
var mwG=$('ur-mw'),mw=D.mw.map(function(s){var r=s[2]*XPD;return {ra:s[0],dec:s[1],r:r,a:s[3],op:-1,e:el('circle',{r:fx(r),fill:'url(#ur-mwg)',opacity:0},mwG)}});
/* ---------- zvezde ---------- */
var TINT=['#dbe7ff','#fff1da','#cddfff','#ffe4c8'];
var SCOL={'Kochab':'#ffcf9c','Dubhe':'#ffd7a6','Schedar':'#ffd9b0','Severnica':'#fff3d6','Pherkad':'#e6efff','Alkaid':'#cfe0ff','Mizar':'#e8f0ff','Alioth':'#eaf1ff','Merak':'#e6eeff','Megrez':'#f2f6ff','Phecda':'#eaf1ff','Caph':'#fff6e0'};
var bgG=$('ur-bgstars'),bg=D.bg.map(function(s,i){var r=Math.max(0.9,2.7-0.3*(s[2]-3.6));return {ra:s[0],dec:s[1],m:s[2],tw:(i%11===0),ph:i*1.7,op:-1,base:0,e:el('circle',{r:r.toFixed(2),fill:TINT[s[3]%4],opacity:0},bgG)}});
var stG=$('ur-stars'),st=D.stars.map(function(s,i){var r=Math.max(2.4,5.6-0.95*s[3]);
 var g=s[3]<3.2?el('circle',{r:(r*6).toFixed(1),fill:'url(#ur-sg)',opacity:0},stG):null;
 return {n:s[0],ra:s[1],dec:s[2],m:s[3],r:r,g:g,ph:i*2.3,e:el('circle',{r:r,fill:SCOL[s[0]]||'#f4f8ff',opacity:0},stG)}});
var lnG=$('ur-lines'),ln=D.lines.map(function(p){return {a:p[0],b:p[1],e:el('line',{x1:0,y1:0,x2:0,y2:0},lnG)}});
var nmG=$('ur-names');
function nameEl(txt,dx,dy,anc){var t=el('text',{x:0,y:0,'text-anchor':anc||'middle'},nmG);t.textContent=txt;return {e:t,dx:dx,dy:dy}}
var nPol=nameEl(D.labels.polaris,-16,8,'end'),nKoc=nameEl(D.labels.kochab,16,38,'start'),nMali=nameEl(D.labels.malivoz,-34,52,'end'),nVel=nameEl(D.labels.velikivoz,0,-30),nKas=nameEl(D.labels.kasiopeja,0,-30);
var trG=$('ur-trails'),TRI=[1,5,6,7,12,13,14,15,17],trails=TRI.map(function(i){return {i:i,e:el('path',{d:'',stroke:'#aebfe6','stroke-width':2,opacity:.36},trG)}});
var rTrail=el('path',{d:'',stroke:'#fb923c','stroke-width':3,'stroke-dasharray':'2 9',opacity:.95},trG);

/* ---------- radiant ---------- */
var rt=$('ur-rt');rt.textContent=D.labels.radiant;

/* ---------- utrinki ---------- */
var metG=$('ur-meteors'),spG=$('ur-spokes');
function mkMet(s,abs){s.abs=abs;s.core=el('line',{x1:0,y1:0,x2:0,y2:0,opacity:0},metG);s.glow=el('line',{x1:0,y1:0,x2:0,y2:0,opacity:0,stroke:'#ffe9b8'},metG);s.tail=el('line',{x1:0,y1:0,x2:0,y2:0,opacity:0,stroke:'#ffd9a0'},metG);s.head=el('circle',{r:3,fill:'#fffbe8',opacity:0},metG);return s}
var mets={peak:D.meteors.peak.map(function(s){return mkMet(s,false)}),dawn:D.meteors.dawn.map(function(s){return mkMet(s,false)}),late:D.meteors.late.map(function(s){return mkMet(s,false)}),demo:D.meteors.demo.map(function(s){var m=mkMet(s,true);m.sp=el('line',{x1:0,y1:0,x2:0,y2:0,opacity:0},spG);return m})};
function drawMet(s,u,q,rx,ry){
 var vis=u>0&&u<1;
 if(!vis){s.core.setAttribute('opacity',0);s.glow.setAttribute('opacity',0);s.tail.setAttribute('opacity',0);s.head.setAttribute('opacity',0);return}
 var th=dg(s.th),cx=Math.cos(th),cy=Math.sin(th),e=sm(u);
 var head=s.d0+e*s.len,mid=s.d0+Math.max(0,e-0.18)*s.len,tl=s.d0+Math.max(0,e-0.5)*s.len;
 var hx_=rx+cx*head,hy_=ry+cy*head,mx=rx+cx*mid,my=ry+cy*mid,tx=rx+cx*tl,ty=ry+cy*tl;
 var fade=Math.sin(Math.PI*Math.pow(u,0.8));
 var w=1.8+2.6*q;
 s.tail.setAttribute('x1',fx(tx));s.tail.setAttribute('y1',fx(ty));s.tail.setAttribute('x2',fx(mx));s.tail.setAttribute('y2',fx(my));s.tail.setAttribute('stroke-width',fx(w*0.7));s.tail.setAttribute('opacity',(0.5*q*fade).toFixed(3));
 s.glow.setAttribute('x1',fx(mx));s.glow.setAttribute('y1',fx(my));s.glow.setAttribute('x2',fx(hx_));s.glow.setAttribute('y2',fx(hy_));s.glow.setAttribute('stroke-width',fx(w*3.1));s.glow.setAttribute('opacity',(0.22*q*fade).toFixed(3));
 s.core.setAttribute('x1',fx(mx));s.core.setAttribute('y1',fx(my));s.core.setAttribute('x2',fx(hx_));s.core.setAttribute('y2',fx(hy_));s.core.setAttribute('stroke-width',fx(w));s.core.setAttribute('stroke',q>0.7?'#fffaf0':'#b8c9ee');s.core.setAttribute('opacity',(q*fade).toFixed(3));
 s.head.setAttribute('cx',fx(hx_));s.head.setAttribute('cy',fx(hy_));s.head.setAttribute('r',fx(1.6+2.2*q));s.head.setAttribute('opacity',(q*fade).toFixed(3))}

/* ---------- HUD: grafikon višine radianta in lune ---------- */
var CX0=76,CXW=928,CT=1114,CB=1216,ZV={a:0,b:D.span,y:75};
function BX(m){return CX0+(m-ZV.a)/(ZV.b-ZV.a)*CXW}
function CY(a){return CB-cl(a,0,ZV.y)/ZV.y*(CB-CT)}
var hud=$('ur-hud');
function pth(A,close,minAlt){var d='',st_=true,i,last=-1;
 for(i=0;i<A.length;i++){if(A[i]<minAlt){if(!st_&&!close)break;continue}d+=(st_?'M':'L')+fx(BX(i*D.step))+','+fx(CY(A[i]));st_=false;last=i}
 if(close&&last>=0){var f=0;while(f<A.length&&A[f]<minAlt)f++;d+='L'+fx(BX(last*D.step))+','+CB+'L'+fx(BX(f*D.step))+','+CB+'Z'}return d}
var pk=el('text',{x:0,y:1104,'font-size':18,'font-weight':700,fill:'#fdba74','text-anchor':'middle'},hud);pk.textContent=D.labels.peak;
var zKey='',gridKey='';
function hmm(m){var c=(18*60+Math.round(m))%1440;return Math.floor(c/60)+'.'+pad(c%60)}
function buildChart(z){
 var k=z.toFixed(3);if(k===zKey)return;zKey=k;
 ZV.a=lerp(0,D.zoomA,z);ZV.b=lerp(D.span,D.zoomB,z);ZV.y=lerp(75,26,z);
 /* mreža višin */
 var gk=ZV.y>50?'a':'b';
 if(gk!==gridKey||z>0&&z<1){gridKey=gk;var g=$('ur-grid'),gl=$('ur-gridl');while(g.firstChild)g.removeChild(g.firstChild);while(gl.firstChild)gl.removeChild(gl.firstChild);
  (ZV.y>50?[30,60]:[10,20]).forEach(function(a){el('line',{x1:CX0,x2:CX0+CXW,y1:CY(a),y2:CY(a)},g);var t=el('text',{x:CX0-8,y:CY(a)+6},gl);t.textContent=a+'°'});
  el('line',{x1:CX0,x2:CX0+CXW,y1:CB,y2:CB,stroke:'#3a4f7d','stroke-width':2},g)}
 $('ur-rl').setAttribute('d',pth(D.raAlt,false,-99));$('ur-ra').setAttribute('d',pth(D.raAlt,true,-99));
 $('ur-ml').setAttribute('d',pth(D.moonAlt,false,0));$('ur-ma').setAttribute('d',pth(D.moonAlt,true,0));
 $('ur-hl').setAttribute('d',pth(D.hillAlt,false,0));
 var db=$('ur-darkbars');while(db.firstChild)db.removeChild(db.firstChild);
 D.dark.forEach(function(s){var x0=BX(s[0]),x1=BX(Math.min(s[1],D.span));el('rect',{x:fx(x0),y:1224,width:fx(Math.max(0,x1-x0)),height:9,rx:4,fill:'#5b82e6'},db)});
 $('ur-peakl').setAttribute('x1',fx(BX(D.peakMin)));$('ur-peakl').setAttribute('x2',fx(BX(D.peakMin)));
 pk.setAttribute('x',fx(BX(D.peakMin)));pk.setAttribute('opacity',(1-z).toFixed(2));
 var tk=$('ur-ticks');while(tk.firstChild)tk.removeChild(tk.firstChild);
 var step=z<0.5?120:10,m0=Math.ceil(ZV.a/step)*step;
 for(var m=m0;m<=ZV.b+0.01;m+=step){var xx=BX(m);if(xx<CX0-6||xx>CX0+CXW+6)continue;var t=el('text',{x:fx(xx),y:1262},tk);t.textContent=hmm(m).replace(/^(\d+)\.(\d)$/,'$1.0$2')}
 $('ur-rl').setAttribute('opacity',(1-z).toFixed(2));$('ur-ra').setAttribute('opacity',(1-z).toFixed(2));$('ur-dr').setAttribute('opacity',(1-z).toFixed(2))}
$('ur-hlab').textContent=D.labels.dark14;

/* ---------- povzetek ---------- */
var sumG=$('ur-sum'),sumI=[];
D.summary.forEach(function(s,i){var y=430+i*196,g=el('g',{opacity:0},sumG);
 var a=el('text',{x:40,y:y+40,'font-size':76,'font-weight':800,fill:'#fb923c'},g);a.textContent=s[0];
 s[1].forEach(function(l,k){var b=el('text',{x:480,y:y+14+k*40,'font-size':30,fill:'#cbd7ee'},g);b.textContent=l});
 el('line',{x1:40,x2:1040,y1:y+88,y2:y+88,stroke:'#1d2c47','stroke-width':2},g);
 sumI.push({g:g,t:T.items[i]})});
var n1=el('text',{x:540,y:1230,'font-size':26,fill:'#a9bbdc','text-anchor':'middle',opacity:0},sumG);n1.textContent=D.labels.note1;
var n2=el('text',{x:540,y:1272,'font-size':28,'font-weight':700,fill:'#cbd7ee','text-anchor':'middle',opacity:0},sumG);n2.textContent=D.labels.note2;

/* ---------- naslovi prizorov ---------- */
var titEls=[],subEls=[];
var headG=$('ur-head'),scn=[];
SC.forEach(function(s){var g=el('g',{opacity:0},headG);
 var h=el('text',{x:40,y:170,'font-size':60,'font-weight':800,fill:'#f1f5ff'},g);h.textContent=s.head;titEls.push(h);
 s.sub.forEach(function(l,i){var t=el('text',{x:40,y:228+i*46,'font-size':34,fill:'#cbd7ee'},g);t.textContent=l;subEls.push(t)});
 scn.push({a:s.a,b:s.b,g:g})});

/* naslovi in podnaslovi morajo v širino pogleda: ena skupna velikost za vse prizore */
function fitTexts(){
 var wt=0,ws=0;titEls.forEach(function(e){e.setAttribute('font-size',60);wt=Math.max(wt,e.getComputedTextLength())});
 subEls.forEach(function(e){e.setAttribute('font-size',34);ws=Math.max(ws,e.getComputedTextLength())});
 if(wt>0){var f=Math.min(1,1000/wt);titEls.forEach(function(e){e.setAttribute('font-size',(60*f).toFixed(1))})}
 if(ws>0){var g=Math.min(1,1000/ws);subEls.forEach(function(e){e.setAttribute('font-size',(34*g).toFixed(1))})}}
function sceneIdx(t){for(var i=SC.length-1;i>=0;i--){if(t>=SC[i].a)return i}return 0}
function limMag(sunAlt,moonB){var tw=cl((sunAlt+18)/18,0,1);return 6.0-2.2*moonB-4.2*tw}
function moonBright(mAlt){return mAlt>0?D.ill*Math.pow(Math.sin(dg(mAlt)),0.6):0}
function sweepMin(t){
 if(t<S_IDEA.sw0)return D.peakMin;
 var r=0.5;if(t<S_IDEA.sw0+r)return lerp(D.peakMin,0,sm((t-S_IDEA.sw0)/r));
 return D.span*cl((t-S_IDEA.sw0-r)/(S_IDEA.sw1-S_IDEA.sw0-r),0,1)}
function lin(S,w,t){return lerp(w.a,w.b,cl((t-S.sw0)/(S.sw1-S.sw0),0,1))}
function pathOf(ra,dec,m0,m1){var d='',prev=null,mm;
 for(mm=m0;mm<=m1;mm+=10){var aa=altaz(ra,dec,D.lst0+D.lstRate*mm),az=norm(aa[1]);
  var xx=X(az),yy=Y(aa[0]);
  if(prev===null||Math.abs(az-prev)>60||aa[0]<-3){d+='M'+fx(xx)+','+fx(yy)}else d+='L'+fx(xx)+','+fx(yy);prev=(aa[0]<-3)?null:az}
 return d}

var lastKey='',lastLit='',pos=[],dirty=true;
function render(t){
 t=cl(t,0,TOT);
 var si=sceneIdx(t),S=SC[si];
 PAN=-D.pan*seg(t,S_HILL.a,S_HILL.a+1.5);
 var minute;
 if(si===0)minute=D.peakMin;else if(si===1)minute=sweepMin(t);
 else if(si===2)minute=lin(S_PEAK,D.win.peak,t);else if(si===3)minute=lin(S_DAWN,D.win.dawn,t);
 else minute=lin(S_HILL,D.win.hill,t);
 var lst=D.lst0+D.lstRate*minute;
 var sunAlt=interp(D.sunAlt,minute),mAlt=interp(D.moonAlt,minute),mAz=interp(D.moonAz,minute),raAlt=interp(D.raAlt,minute);
 var hillFade=seg(minute,D.hillMin-1,D.hillMin+4);
 var intro=lerp(0.35,1,seg(t,5.6,7.0));
 var mb=moonBright(mAlt)*(1-hillFade)*intro,lim=limMag(sunAlt,mb),tw=cl((sunAlt+18)/18,0,1);
 var mwA=cl((lim-4.9)/1.1,0,1);
 /* nebo */
 $('ur-sky0').setAttribute('stop-color',hx(hx('#050913','#1e3a68',tw),'#33466b',mb*0.55));
 $('ur-sky1').setAttribute('stop-color',hx(hx('#0e1a33','#b08768',tw*tw),'#52668d',mb*0.7));
 $('ur-mglowsky').setAttribute('opacity',(mb*0.55).toFixed(3));
 $('ur-haze').setAttribute('opacity',(0.28+0.5*mb+0.5*tw).toFixed(3));
 $('ur-far').setAttribute('stroke',hx('#1b2a49','#7b93c4',cl(mb*1.1,0,1)));
 buildGround();
 /* zvezde in Rimska cesta: premik le, če se je nebo zavrtelo/premaknilo ali spremenila svetlost */
 var key=lst.toFixed(2)+'|'+PAN.toFixed(1),lit=lim.toFixed(2),moved=(key!==lastKey||dirty),brighter=(lit!==lastLit||dirty);
 if(moved||brighter){
  mw.forEach(function(o){var aa=altaz(o.ra,o.dec,lst),x=X(norm(aa[1])),y=Y(aa[0]);
   var op=(x>-120&&x<1200&&aa[0]>-6&&aa[0]<D.altMax+30)?o.a*mwA*cl((aa[0]+4)/16,0,1):0;
   if(op<0.002){if(o.op!==0){o.e.setAttribute('opacity',0);o.op=0}return}
   o.e.setAttribute('cx',fx(x));o.e.setAttribute('cy',fx(y));o.e.setAttribute('opacity',op.toFixed(3));o.op=op});
  bg.forEach(function(o){var aa=altaz(o.ra,o.dec,lst),x=X(norm(aa[1])),y=Y(aa[0]);
   var inV=x>-20&&x<1100&&aa[0]>-2&&aa[0]<D.altMax+4,op=inV?cl(lim-o.m+0.5,0,1)*0.8:0;o.base=op;
   if(op<0.003){if(o.op!==0){o.e.setAttribute('opacity',0);o.op=0}return}
   o.e.setAttribute('cx',fx(x));o.e.setAttribute('cy',fx(y));o.op=op;if(!o.tw)o.e.setAttribute('opacity',op.toFixed(3))});
  pos=st.map(function(s){return altaz(s.ra,s.dec,lst)});
  lastKey=key;lastLit=lit;dirty=false}
 bg.forEach(function(o){if(o.tw&&o.base>0)o.e.setAttribute('opacity',(o.base*(1-0.2*Math.sin(t*2.3+o.ph))).toFixed(3))});
 $('ur-mw').setAttribute('opacity',1);
 st.forEach(function(s,i){var aa=pos[i],azp=norm(aa[1]),x=X(azp),y=Y(aa[0]);
  var inV=x>-30&&x<1110&&aa[0]>-2&&aa[0]<D.altMax+4,o=inV?cl(lim-s.m+0.5,0,1)*(1-0.1*Math.sin(t*1.9+s.ph)):0;
  s.e.setAttribute('cx',fx(x));s.e.setAttribute('cy',fx(y));s.e.setAttribute('opacity',o.toFixed(3));
  if(s.g){s.g.setAttribute('cx',fx(x));s.g.setAttribute('cy',fx(y));s.g.setAttribute('opacity',(o*0.9).toFixed(3))}});
 var lo=(si===0)?seg(t,0.4,1.6):1;
 ln.forEach(function(l){var a=pos[l.a],b=pos[l.b],pa=norm(a[1]),pb=norm(b[1]);
  var ok=Math.abs(pa-pb)<60&&a[0]>0&&b[0]>0&&a[0]<D.altMax&&b[0]<D.altMax;
  l.e.setAttribute('x1',fx(X(pa)));l.e.setAttribute('y1',fx(Y(a[0])));l.e.setAttribute('x2',fx(X(pb)));l.e.setAttribute('y2',fx(Y(b[0])));
  l.e.setAttribute('opacity',ok?1:0)});
 $('ur-lines').setAttribute('opacity',(0.5*lo*(1-0.55*mb)).toFixed(3));
 /* imena ozvezdij: samo, dokler nebo miruje (uvod in začetek razlage) */
 var nmOp=seg(t,1.0,2.0)*(1-seg(t,S_IDEA.sw0-0.5,S_IDEA.sw0+0.1));
 $('ur-names').setAttribute('opacity',nmOp.toFixed(3));
 function put(n,i){var aa=pos[i],azp=norm(aa[1]);n.e.setAttribute('x',fx(X(azp)+n.dx));n.e.setAttribute('y',fx(Y(aa[0])+n.dy))}
 put(nPol,0);put(nKoc,6);put(nMali,4);put(nVel,10);put(nKas,16);
 /* sledi zvezd med vrtenjem neba */
 var trOp=(si===1)?seg(t,S_IDEA.sw0+0.6,S_IDEA.sw0+1.4)*(1-seg(t,S_IDEA.sw1+0.2,S_IDEA.sw1+0.8)):0;
 $('ur-trails').setAttribute('opacity',trOp.toFixed(3));
 if(trOp>0.001){trails.forEach(function(o){o.e.setAttribute('d',pathOf(st[o.i].ra,st[o.i].dec,0,minute))});
  rTrail.setAttribute('d',pathOf(D.radiant[0],D.radiant[1],0,minute))}
 /* radiant */
 var ra=altaz(D.radiant[0],D.radiant[1],lst),rx=X(norm(ra[1])),ry=Y(ra[0]);
 var rOp=seg(t,2.4,3.2)*(si<5?1:0)*(1-seg(t,S_SUM.a-0.4,S_SUM.a+0.2));
 $('ur-rc').setAttribute('cx',fx(rx));$('ur-rc').setAttribute('cy',fx(ry));$('ur-rd').setAttribute('cx',fx(rx));$('ur-rd').setAttribute('cy',fx(ry));
 $('ur-rg').setAttribute('cx',fx(rx));$('ur-rg').setAttribute('cy',fx(ry));$('ur-rg').setAttribute('r',fx(80+14*Math.sin(t*3.1)));
 $('ur-rh').setAttribute('x1',fx(rx-34));$('ur-rh').setAttribute('x2',fx(rx+34));$('ur-rh').setAttribute('y1',fx(ry));$('ur-rh').setAttribute('y2',fx(ry));
 $('ur-rv').setAttribute('x1',fx(rx));$('ur-rv').setAttribute('x2',fx(rx));$('ur-rv').setAttribute('y1',fx(ry-34));$('ur-rv').setAttribute('y2',fx(ry+34));
 rt.setAttribute('x',fx(rx+42));rt.setAttribute('y',fx(ry-35));
 $('ur-rb').setAttribute('x',fx(rx+30));$('ur-rb').setAttribute('y',fx(ry-62));$('ur-rb').setAttribute('width',108);
 $('ur-radiant').setAttribute('opacity',rOp.toFixed(3));
 /* luna */
 var mazp=norm(mAz),mx=X(mazp),my=Y(mAlt),mIn=mx>-60&&mx<1140&&mAlt>-6&&si>=1&&si<5;
 var mOp=mIn?1-hillFade:0;
 ['ur-mg','ur-md','ur-mh'].forEach(function(id){$(id).setAttribute('cx',fx(mx));$(id).setAttribute('cy',fx(my))});
 $('ur-mg').setAttribute('r',fx(110+90*mb));$('ur-mg').setAttribute('opacity',cl(0.35+mb,0,1).toFixed(3));
 [['ur-m1',-7,-5],['ur-m2',8,-8],['ur-m3',3,9]].forEach(function(c){$(c[0]).setAttribute('cx',fx(mx+c[1]));$(c[0]).setAttribute('cy',fx(my+c[2]))});
 $('ur-moon').setAttribute('opacity',mOp.toFixed(3));
 /* utrinki */
 var key2=si===2?'peak':(si===3?'dawn':(si===4?'late':null));
 ['peak','dawn','late'].forEach(function(k){mets[k].forEach(function(s){
  var on=(k===key2),W=k==='peak'?S_PEAK:(k==='dawn'?S_DAWN:S_HILL),prog=on?cl((t-W.sw0)/(W.sw1-W.sw0),0,1):0,u=(prog-s.t)/0.06;
  var q=cl((lim-s.mag)/1.4+0.35,0.1,1);drawMet(s,on?u:-1,q,rx,ry)})});
 mets.demo.forEach(function(s){
  var u=(t-s.ts)/0.75,q=1;drawMet(s,u,q,rx,ry);
  var grow=seg(t,s.ts,s.ts+0.7),fadeAll=1-seg(t,S_IDEA.sw0-0.3,S_IDEA.sw0+0.3),th=dg(s.th);
  var L=s.d0+s.len,a=(t>=s.ts)?grow:0;
  s.sp.setAttribute('x1',fx(rx));s.sp.setAttribute('y1',fx(ry));s.sp.setAttribute('x2',fx(rx+Math.cos(th)*L*a));s.sp.setAttribute('y2',fx(ry+Math.sin(th)*L*a));
  s.sp.setAttribute('opacity',(0.7*fadeAll*(t>=s.ts?1:0)).toFixed(3))});
 /* HUD */
 buildChart(seg(t,S_HILL.a+0.3,S_HILL.a+1.7));
 var hudOn=seg(t,0.3,1.0)*(1-seg(t,T.dark[0],T.dark[1]-0.2));
 hud.setAttribute('opacity',hudOn.toFixed(3));
 var cm=(18*60+Math.round(minute))%1440;$('ur-clock').textContent=Math.floor(cm/60)+'.'+pad(cm%60);
 $('ur-place').textContent=D.labels.place[Math.min(si,5)]||D.labels.place[0];
 $('ur-chip').textContent=D.labels.chipr+' '+rd(raAlt)+'° · '+D.labels.chipm+' '+rd(Math.max(mAlt,0))+'°';
 $('ur-rate').textContent=rd(D.zhr*Math.sin(dg(raAlt)))+' '+D.labels.per;
 var cx=BX(minute);
 $('ur-cur').setAttribute('x1',fx(cx));$('ur-cur').setAttribute('x2',fx(cx));
 $('ur-dr').setAttribute('cx',fx(cx));$('ur-dr').setAttribute('cy',fx(CY(raAlt)));
 $('ur-dm').setAttribute('cx',fx(cx));$('ur-dm').setAttribute('cy',fx(CY(Math.max(mAlt,0))));$('ur-dm').setAttribute('opacity',mAlt>0?1:0);
 var bx0=BX(D.hillMin),bx1=BX(D.darkEnd),bw=cl(cx,bx0,bx1)-bx0;
 var bandOn=(si===4)?1:0;     /* pas temnega neba samo v zadnjem prizoru (pri pospešenem prizoru minute presežejo 5.38 že na koncu) */
 $('ur-hband').setAttribute('x',fx(bx0));$('ur-hband').setAttribute('width',fx(bw));$('ur-hband').setAttribute('opacity',(bw>0?bandOn:0));
 $('ur-hlab').setAttribute('x',fx((bx0+bx1)/2));$('ur-hlab').setAttribute('opacity',(bandOn*seg(minute,D.darkEnd-1,D.darkEnd+1)).toFixed(3));
 var rg=$('ur-resg'),RL=S.result||[];
 $('ur-res').textContent=RL[0]||'';$('ur-res2').textContent=RL[1]||'';
 if(RL.length){var mx_=0;RL.forEach(function(l){mx_=Math.max(mx_,l.length)});
  $('ur-resb').setAttribute('width',fx(mx_*13.6+44));$('ur-resb').setAttribute('height',46+38*(RL.length-1));
  rg.setAttribute('opacity',(S.sw1!=null?seg(t,S.sw1+0.1,S.sw1+0.7):0).toFixed(3))}else rg.setAttribute('opacity',0);
 /* naslovi */
 scn.forEach(function(s,i){var o=seg(t,s.a,s.a+0.5);if(i<scn.length-1)o*=1-seg(t,s.b-0.5,s.b);s.g.setAttribute('opacity',(i===0?(t<s.a+0.5?cl(t/0.5,0,1):o):o).toFixed(3))});
 /* povzetek */
 $('ur-dark').setAttribute('opacity',seg(t,T.dark[0],T.dark[1]).toFixed(3));
 sumG.setAttribute('opacity',seg(t,T.dark[1]-0.1,T.dark[1]+0.4).toFixed(3));
 sumI.forEach(function(s){s.g.setAttribute('opacity',seg(t,s.t,s.t+0.5).toFixed(3))});
 n1.setAttribute('opacity',seg(t,T.n1,T.n1+0.6).toFixed(3));n2.setAttribute('opacity',seg(t,T.n2,T.n2+0.6).toFixed(3));
 $('ur-prog').setAttribute('width',fx(1080*t/TOT));
}
fitTexts();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitTexts);
window.urSeek=render;window.jaSeek=render;

if(!window.UR_STANDALONE){
 var btn=$('ur-play'),scr=$('ur-scrub'),tim=$('ur-time'),fig=$('ur-fig');
 var playing=false,cur=0,last=0,started=false,userPaused=false;
 function mmss(s){s=Math.floor(s);return Math.floor(s/60)+':'+pad(s%60)}
 function ui(){btn.setAttribute('aria-label',playing?'Premor':(cur>=TOT?'Še enkrat':'Predvajaj'));btn.className=playing?'ur-b is-pause':(cur>=TOT?'ur-b is-again':'ur-b');
  scr.value=String(Math.round(cur*10));tim.textContent=mmss(cur)+' / '+mmss(TOT)}
 function tick(ts){if(!playing)return;cur+=Math.min(0.1,(ts-last)/1000);last=ts;if(cur>=TOT){cur=TOT;playing=false}render(cur);ui();if(playing)requestAnimationFrame(tick)}
 function play(){if(cur>=TOT)cur=0;playing=true;started=true;last=performance.now();ui();requestAnimationFrame(tick)}
 function pause(){playing=false;ui()}
 btn.addEventListener('click',function(){if(playing){userPaused=true;pause()}else{userPaused=false;play()}});
 scr.addEventListener('input',function(){playing=false;started=true;userPaused=true;cur=scr.value/10;render(cur);ui()});
 var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 cur=D.poster;render(cur);ui();fig.hidden=false;fitTexts();
 if('IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(en){
   if(en.isIntersecting){if(!started&&!reduce){cur=0;play()}else if(started&&!userPaused&&!playing&&cur<TOT&&!reduce){play()}}else if(playing){pause()}});},{threshold:0.6}).observe(fig);}
}
})();
"""


CSS_INLINE = (
    ".ur{margin:1.2rem 0 .6rem}.ur[hidden]{display:none}.ur-stage{max-width:540px;margin:0 auto;border-radius:16px;overflow:hidden;border:1px solid rgba(148,163,184,.25);background:#0b1220;line-height:0}"
    ".ur-stage svg{display:block;width:100%;height:auto}"
    ".ur-ctl{max-width:540px;margin:.6rem auto 0;display:flex;align-items:center;gap:.7rem;font-size:.85rem}"
    ".ur-b{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:#fb923c;color:#0b1220;cursor:pointer;display:grid;place-items:center;padding:0}"
    ".ur-b:focus-visible{outline:3px solid #fff;outline-offset:2px}.ur-b svg{width:20px;height:20px}.ur-b .i-p,.ur-b .i-r{display:none}"
    ".ur-b.is-pause .i-a{display:none}.ur-b.is-pause .i-p{display:block}.ur-b.is-again .i-a{display:none}.ur-b.is-again .i-r{display:block}"
    ".ur-ctl input[type=range]{flex:1;min-width:0;accent-color:#fb923c;height:44px;margin:0}.ur-time{flex:none;font-variant-numeric:tabular-nums;opacity:.8;font-size:.8rem;min-width:4.6rem;text-align:right}"
    ".ur-steps{max-width:540px;margin:1rem auto 0;padding-left:1.3rem}.ur-steps li{margin:.35rem 0}.ur-cap{max-width:540px;margin:.8rem auto 0;font-size:.85rem;opacity:.85}"
)


def _svg(d, css):
    s = STATIC_SVG
    for k, v in {"__ARIA__": "Animacija v šestih korakih: pogled proti severu, radiant Ursidov blizu zvezde Kochab v Malem vozu; grafikon višine radianta in lune od 18.00 do 8.00; primerjava ob 23.00, ko je luna visoko, in ob 5.00, ko je luna nizko; ob 5.38 luna zaide za hrib, do astronomske zore ostane približno 14 minut temnega neba; povzetek.",
                 "__CSS__": css, "__CLOCKL__": d["labels"]["clock"], "__RATEL__": d["labels"]["rate"],
                 "__FOOT__": d["labels"]["foot"], "__LEG0__": "● " + d["labels"]["leg"][0], "__LEG1__": "● " + d["labels"]["leg"][1],
                 "__LEG2__": "┄ " + d["labels"]["leg"][2], "__LEG3__": "▬ " + d["labels"]["leg"][3]}.items():
        s = s.replace(k, v)
    return s


def inline_html(d):
    """Predvajalnik za vdelavo v članek: figure + gumbi + besedilni povzetek korakov (ostane vidno tudi brez JS)."""
    steps = "".join(f"<li>{x}</li>" for x in d["steps"])
    icons = ('<svg viewBox="0 0 24 24" aria-hidden="true" class="i-a"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-p"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-r"><path d="M12 5V2L7 6l5 4V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z" fill="currentColor"/></svg>')
    return (
        f"<style>{CSS_INLINE}</style>"
        '<figure class="ur" id="ur-fig" hidden aria-label="Animacija: Ursidi v noči 22. → 23. decembra">'
        f'<div class="ur-stage">{_svg(d, SVG_CSS)}</div>'
        f'<div class="ur-ctl"><button type="button" class="ur-b" id="ur-play" aria-label="Predvajaj">{icons}</button>'
        f'<input type="range" id="ur-scrub" min="0" max="{int(d["total"] * 10)}" value="0" step="1" aria-label="Premik po animaciji">'
        '<span class="ur-time" id="ur-time" aria-hidden="true"></span></div>'
        '<figcaption class="ur-cap">Izračun in ponazoritev, ne meritev: položaj radianta po podatkih IMO, njegove višine na podlagi koordinat za Rečico ter položaj lune po skrajšani Meeusovi teoriji. '
        'Utrinki so prikazani naključno, njihovo število ni napoved. Rimska cesta in drevesa so shematska. Brez zvoka.</figcaption></figure>'
        f'<ol class="ur-steps">{steps}</ol>'
        f"<script>window.UR_DATA={json.dumps(d, ensure_ascii=False, separators=(',', ':'))};{JS}</script>"
    )


def standalone_html(d, story=False):
    flag = "window.UR_STORY=true;" if story else ""
    w, h = (1080, 1920) if story else (1080, 1350)
    return (f'<!doctype html><html lang="sl"><head><meta charset="utf-8"><title>ursidi</title><style>html,body{{margin:0;background:#0b1220}}svg{{display:block;width:{w}px;height:{h}px}}</style></head>'
            f"<body>{_svg(d, SVG_CSS)}<script>window.UR_STANDALONE=true;{flag}window.UR_DATA={json.dumps(d, ensure_ascii=False)};{JS}</script></body></html>")


def main():
    d = build_data()
    if "--html" in sys.argv:
        out = sys.argv[sys.argv.index("--html") + 1]
        open(out, "w", encoding="utf-8").write(standalone_html(d, "--story" in sys.argv))
        print("✓", out)
        return
    if "--video" in sys.argv:
        tmp = os.environ.get("UR_TMP", "/tmp")
        os.makedirs(IMG_DIR, exist_ok=True)
        poster = sys.argv[sys.argv.index("--poster") + 1] if "--poster" in sys.argv else None
        for story in (False, True):
            html = os.path.join(tmp, f"ur-{'story' if story else 'feed'}.html")
            open(html, "w", encoding="utf-8").write(standalone_html(d, story))
            out = os.path.join(IMG_DIR, "razlaga-zgodba.mp4" if story else "razlaga.mp4")
            cmd = ["node", os.path.join(ROOT, "tools", "render_jug_animacija.mjs"), html, out, "1080", "1920" if story else "1350", str(d["total"])]
            if poster and not story:
                cmd += ["30", poster]
            subprocess.run(cmd, check=True)
            print("✓", os.path.relpath(out, ROOT), round(os.path.getsize(out) / 1024), "kB")
        return
    print(__doc__)


if __name__ == "__main__":
    main()
