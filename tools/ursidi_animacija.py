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

    rng2 = random.Random(1222)
    bg = []
    for _ in range(170):
        dec = math.degrees(math.asin(rng2.uniform(math.sin(math.radians(18)), 1.0)))
        bg.append([round(rng2.uniform(0, 360), 1), round(dec, 1), round(3.6 + 2.6 * rng2.random() ** 0.8, 2)])

    END = clock(SPAN_MIN)
    ra_lo, ra_hi = float(ra_alt.min()), float(ra_alt[-1])
    ra_start = float(ra_alt[0])
    moon_set = clock(set_min)
    dawn = clock(dark_segs[-1][1])
    dusk = clock(dark_segs[0][0])
    k_pct = int(round(ill * 100))

    scenes = [
        {"a": 0.0, "b": 6.0, "head": "Ursidi: roj pred božičem",
         "sub": ["Vrh 22. 12. ob 23.00 (IMO),", f"do {ZHR} utrinkov na uro ob idealnem nebu."], "result": ""},
        {"a": 6.0, "b": 15.0, "sw0": 7.0, "sw1": 13.5, "head": "Radiant je blizu Kochaba",
         "sub": ["Utrinki se na videz razletijo iz Malega voza.", f"Radiant se dvigne s {nf(ra_start, 0)}° na {nf(ra_hi, 0)}°."],
         "result": f"Luna zaide ob {moon_set}, astronomska noč traja od {dusk} do {dawn}."},
        {"a": 15.0, "b": 25.0, "sw0": 15.6, "sw1": 24.2, "head": f"Ob {clock((WIN_PEAK[0] + WIN_PEAK[1]) // 2)}: luna visoko",
         "sub": [f"Radiant je {nf(wp['ra'], 0)}° visoko, luna {nf(wp['moon'], 0)}°.", "Luna zasenči šibke utrinke."],
         "result": f"Idealno nebo bi dalo okoli {nf(wp['rate'], 0)} na uro, luna jih večino skrije."},
        {"a": 25.0, "b": 35.0, "sw0": 25.6, "sw1": 34.2, "head": f"Ob {clock((WIN_DAWN[0] + WIN_DAWN[1]) // 2)}: luna nizko",
         "sub": [f"Radiant je {nf(wd['ra'], 0)}° visoko, luna le {nf(wd['moon'], 0)}°.", f"Astronomska zora je ob {dawn}."],
         "result": f"Idealno nebo bi dalo okoli {nf(wd['rate'], 0)} na uro; luna je že pri tleh."},
        {"a": 35.0, "b": TOTAL, "sw0": None, "sw1": None, "head": "Na kratko", "sub": [], "result": ""},
    ]
    summary = [
        ["23.00", ["22. 12.: vrh po IMO", "(22 h UT; ura vrha je negotova)."]],
        [f"{k_pct}{NB}%", ["Osvetljenost lune. Nad ravnim", f"obzorjem je do {moon_set}."]],
        [f"{nf(ra_start, 0)}° → {nf(ra_hi, 0)}°", ["Višina radianta od 18.00 do " + END + ";", "gledajte proti severu."]],
        [dur(dark_nomoon), ["Astronomske noči brez lune", "(ravno obzorje, brez hribov)."]],
    ]
    steps = [
        f"Po podatkih IMO bodo Ursidi dosegli vrhunec 22. decembra ob 22.00 UT, to je ob 23.00 po našem času. ZHR je {ZHR}. Radiant je v ozvezdju Malega voza, blizu zvezde Kochab, in se ne spusti pod obzorje.",
        f"Radiant se v noči z 22. na 23. december dvigne s {nf(ra_start, 0)}° ob 18.00 na {nf(ra_hi, 0)}° ob {END}. Ob idealnem nebu bi lahko ob 23.00 videli okoli {nf(wp['rate'], 0)} utrinkov na uro, ob 5.00 pa okoli {nf(wd['rate'], 0)}.",
        f"Luna bo {k_pct}-odstotno osvetljena. Ob 23.00 bo {nf(wp['moon'], 0)}° visoko, ob 5.00 pa le še {nf(wd['moon'], 0)}°. Nad ravnim obzorjem bo zašla ob {moon_set}. Astronomska noč se konča ob {dawn}, zato na območjih z ravnim obzorjem temnega neba brez lune ne bo ({dur(dark_nomoon)}).",
    ]
    return {
        "total": TOTAL, "azHalf": AZ_HALF, "altMax": ALT_MAX, "span": SPAN_MIN, "step": STEP_MIN,
        "lst0": round(float(lst[0]), 4), "lstRate": 0.25068447, "lat": lat, "radiant": [RA_RAD, DEC_RAD],
        "raAlt": arr(ra_alt), "raAz": arr(ra_az), "moonAlt": arr(m_alt), "moonAz": arr(m_az), "sunAlt": arr(s_alt),
        "moonUp": moon_segs, "dark": dark_segs, "peakMin": peak_min, "ill": round(ill, 3), "zhr": ZHR,
        "stars": [[n, r, d, m] for n, r, d, m in STARS], "lines": [list(x) for x in LINES], "bg": bg, "H": H,
        "win": {"peak": wp, "dawn": wd}, "meteors": meteors,
        "scenes": scenes, "summary": summary, "steps": steps,
        "labels": {"clock": "ura", "rate": "idealno nebo, brez lune", "per": "na uro",
                   "radiant": "radiant", "polaris": "Severnica", "kochab": "Kochab", "malivoz": "MALI VOZ", "velikivoz": "VELIKI VOZ", "kasiopeja": "KASIOPEJA",
                   "moonrow": "luna nad obzorjem", "darkrow": "astronomska noč", "peak": "vrh",
                   "place": ["Pogled proti severu · Rečica", "Pogled proti severu · Rečica", "Okoli vrha roja", "Pred zoro", ""],
                   "chipr": "radiant", "chipm": "luna", "illum": f"luna {k_pct}{NB}%",
                   "dirs": [[-60, "SZ"], [0, "S"], [60, "SV"]],
                   "note1": "Ponazoritev: utrinki so naključni, število vidnih ni napoved.",
                   "note2": "Oblačnost: meteorec.si/nebo-nocoj/",
                   "foot": "Shematski izračun, ne meritev · IMO, Copernicus DEM · meteorec.si"},
    }


SVG_CSS = ".ur-t{font-family:Inter,'Helvetica Neue',Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}"

STATIC_SVG = """<svg id="ur-svg" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="__ARIA__" preserveAspectRatio="xMidYMid meet">
<defs>
<linearGradient id="ur-skyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="900"><stop id="ur-sky0" offset="0" stop-color="#050913"/><stop id="ur-sky1" offset="1" stop-color="#0e1a33"/></linearGradient>
<radialGradient id="ur-mglow"><stop offset="0" stop-color="#fff3c4" stop-opacity=".6"/><stop offset=".5" stop-color="#fff3c4" stop-opacity=".16"/><stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></radialGradient>
<linearGradient id="ur-mskyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="900"><stop offset="0" stop-color="#6a7fa8" stop-opacity=".25"/><stop offset="1" stop-color="#9fb0cf" stop-opacity=".85"/></linearGradient>
</defs>
<style>__CSS__</style>
<rect id="ur-sky" x="-10" y="-400" width="1100" height="1300" fill="url(#ur-skyg)"/>
<rect id="ur-mglowsky" x="-10" y="-400" width="1100" height="1300" fill="url(#ur-mskyg)" opacity="0"/>
<g id="ur-bgstars"></g>
<g id="ur-lines" stroke="#7f94c0" stroke-width="2" stroke-linecap="round" opacity="0"></g>
<g id="ur-stars"></g>
<g id="ur-moon" opacity="0"><circle id="ur-mg" r="90" fill="url(#ur-mglow)"/><circle id="ur-md" r="26" fill="#fff0c0"/></g>
<g id="ur-meteors" stroke-linecap="round"></g>
<g id="ur-radiant" opacity="0"><circle id="ur-rc" r="20" fill="none" stroke="#fb923c" stroke-width="3"/><line id="ur-rh" stroke="#fb923c" stroke-width="3"/><line id="ur-rv" stroke="#fb923c" stroke-width="3"/>
<text id="ur-rt" class="ur-t" font-size="26" font-weight="800" fill="#fdba74" style="paint-order:stroke;stroke:#050913;stroke-width:5px;stroke-linejoin:round"></text></g>
<g id="ur-names" class="ur-t" font-size="22" font-weight="700" fill="#b8c7e6" style="paint-order:stroke;stroke:#050913;stroke-width:5px;stroke-linejoin:round" opacity="0"></g>
<path id="ur-ground" d="" fill="#070b14" stroke="#24365a" stroke-width="3" stroke-linejoin="round"/>
<g id="ur-dirs" class="ur-t" font-size="26" font-weight="700" fill="#8da2c9" text-anchor="middle"></g>
<g id="ur-hud" class="ur-t" opacity="0">
<rect x="40" y="956" width="1000" height="340" rx="26" fill="#0f1a31" stroke="#25365a" stroke-width="2"/>
<text id="ur-place" x="76" y="1008" font-size="30" font-weight="700" fill="#cbd7ee"></text>
<text id="ur-chip" x="1004" y="1008" font-size="26" font-weight="800" text-anchor="end" fill="#fdba74"></text>
<text x="76" y="1058" font-size="24" fill="#8da2c9">__CLOCKL__</text>
<text id="ur-clock" x="76" y="1136" font-size="84" font-weight="800" fill="#f1f5ff">18.00</text>
<text x="1004" y="1058" font-size="24" fill="#8da2c9" text-anchor="end">__RATEL__</text>
<text id="ur-rate" x="1004" y="1128" font-size="58" font-weight="800" fill="#fb923c" text-anchor="end">0</text>
<text x="1004" y="1162" font-size="19" fill="#8da2c9" text-anchor="end" id="ur-barl">__BARL__</text>
<rect x="76" y="1170" width="928" height="16" rx="5" fill="#1a2744"/>
<rect x="76" y="1190" width="928" height="16" rx="5" fill="#1a2744"/>
<g id="ur-moonbars"></g><g id="ur-darkbars"></g>
<line id="ur-peakl" x1="0" x2="0" y1="1166" y2="1210" stroke="#fb923c" stroke-width="3" stroke-dasharray="4 4"/>
<line id="ur-cur" x1="76" x2="76" y1="1162" y2="1214" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
<g id="ur-ticks" font-size="22" fill="#8da2c9" text-anchor="middle"></g>
<text id="ur-res" x="540" y="1278" font-size="25" font-weight="700" fill="#fdba74" text-anchor="middle" opacity="0"></text>
</g>
<rect id="ur-dark" x="-10" y="-400" width="1100" height="2100" fill="#0b1220" opacity="0"/>
<g id="ur-sum" class="ur-t" opacity="0"></g>
<g id="ur-head" class="ur-t">
<text x="40" y="92" font-size="28" font-weight="800" fill="#fb923c" letter-spacing="2.5">URSIDI · NOČ 22. → 23. 12.</text>
<text x="1040" y="92" font-size="28" font-weight="800" fill="#f1f5ff" text-anchor="end" letter-spacing="1">METEOREC</text>
</g>
<g id="ur-foot" class="ur-t"><text x="40" y="1322" font-size="22" fill="#7f93b8">__FOOT__</text>
<rect id="ur-prog" x="0" y="1338" width="0" height="6" fill="#fb923c"/></g>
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

var AH=D.azHalf, PX0=40, PXW=1000, XPD=PXW/(2*AH), HB=900, YPD=520/D.altMax;
function X(azp){return 540+azp*XPD}           /* azp: azimut glede na sever, −180..180 */
function Y(a){return HB-a*YPD}
function norm(az){az=((az%360)+360)%360;return az>180?az-360:az}
function interp(A,m){var f=cl(m/D.step,0,A.length-1.0001),i=Math.floor(f);return lerp(A[i],A[i+1],f-i)}
function altaz(ra,dec,lst){
 var ha=dg(lst-ra),la=dg(D.lat),de=dg(dec);
 var sa=Math.sin(la)*Math.sin(de)+Math.cos(la)*Math.cos(de)*Math.cos(ha);
 var alt=Math.asin(cl(sa,-1,1))*180/Math.PI;
 var az=(Math.atan2(Math.sin(ha),Math.cos(ha)*Math.sin(la)-Math.tan(de)*Math.cos(la))*180/Math.PI+180)%360;
 return [alt,az];}

/* obzorje (iz DEM) */
function groundPath(){var d='M-10,1700 L-10,'+(HB-D.H[0]*YPD).toFixed(1);
 for(var i=0;i<D.H.length;i++){d+=' L'+X(i-AH).toFixed(1)+','+(HB-D.H[i]*YPD).toFixed(1)}
 return d+' L1090,'+(HB-D.H[D.H.length-1]*YPD).toFixed(1)+' L1090,1700 Z'}
$('ur-ground').setAttribute('d',groundPath());
/* smeri */
var dgG=$('ur-dirs');D.labels.dirs.forEach(function(d){var x=X(d[0]);el('line',{x1:x,x2:x,y1:HB+3,y2:HB+16,stroke:'#5b6f98','stroke-width':3},dgG);var t=el('text',{x:x,y:HB+46},dgG);t.textContent=d[1]});

/* zvezde */
var bgG=$('ur-bgstars'),bg=D.bg.map(function(s,i){return {ra:s[0],dec:s[1],m:s[2],e:el('circle',{r:1.3,fill:'#dbe7ff',opacity:0},bgG),ph:i*1.7}});
var stG=$('ur-stars'),st=D.stars.map(function(s,i){var r=Math.max(2.2,5.2-0.9*s[3]);return {n:s[0],ra:s[1],dec:s[2],m:s[3],r:r,e:el('circle',{r:r,fill:'#f4f8ff',opacity:0},stG),ph:i*2.3}});
var lnG=$('ur-lines'),ln=D.lines.map(function(p){return {a:p[0],b:p[1],e:el('line',{x1:0,y1:0,x2:0,y2:0},lnG)}});
var nmG=$('ur-names');
function nameEl(txt,dx,dy){var t=el('text',{x:0,y:0,'text-anchor':'middle'},nmG);t.textContent=txt;return {e:t,dx:dx,dy:dy}}
var nPol=nameEl(D.labels.polaris,0,-26),nKoc=nameEl(D.labels.kochab,-4,34),nMali=nameEl(D.labels.malivoz,0,-34),nVel=nameEl(D.labels.velikivoz,0,-30),nKas=nameEl(D.labels.kasiopeja,0,-30);
var radG=$('ur-radiant'),rt=$('ur-rt');rt.textContent=D.labels.radiant;

/* ura na traku */
var BX0=76,BXW=928;function BX(m){return BX0+m/D.span*BXW}
var tkG=$('ur-ticks');for(var m=0;m<=840;m+=120){var hh=(18+m/60)%24;var t=el('text',{x:BX(m),y:1240},tkG);t.textContent=hh+'.00'}
function bars(g,segs,y,c){segs.forEach(function(s){el('rect',{x:BX(s[0]),y:y,width:Math.max(0,BX(Math.min(s[1],D.span))-BX(s[0])),height:16,rx:5,fill:c},g)})}
bars($('ur-moonbars'),D.moonUp,1170,'#cfd8e8');bars($('ur-darkbars'),D.dark,1190,'#3b5ba8');
$('ur-peakl').setAttribute('x1',BX(D.peakMin));$('ur-peakl').setAttribute('x2',BX(D.peakMin));
var pk=el('text',{x:BX(D.peakMin),y:1162,'font-size':19,fill:'#fdba74','text-anchor':'middle'},$('ur-hud'));pk.textContent=D.labels.peak;

/* utrinki */
var metG=$('ur-meteors'),mets={peak:[],dawn:[]};
['peak','dawn'].forEach(function(k){D.meteors[k].forEach(function(s){s.e=el('line',{x1:0,y1:0,x2:0,y2:0,'stroke-width':4,opacity:0},metG);mets[k].push(s)})});

/* povzetek */
var sumG=$('ur-sum'),sumI=[];
D.summary.forEach(function(s,i){var y=430+i*196,g=el('g',{opacity:0},sumG);
 var a=el('text',{x:40,y:y+40,'font-size':76,'font-weight':800,fill:'#fb923c'},g);a.textContent=s[0];
 s[1].forEach(function(l,k){var b=el('text',{x:480,y:y+14+k*40,'font-size':30,fill:'#cbd7ee'},g);b.textContent=l});
 el('line',{x1:40,x2:1040,y1:y+88,y2:y+88,stroke:'#1d2c47','stroke-width':2},g);
 sumI.push({g:g,t:36.0+i*0.8})});
var n1=el('text',{x:540,y:1230,'font-size':26,fill:'#a9bbdc','text-anchor':'middle',opacity:0},sumG);n1.textContent=D.labels.note1;
var n2=el('text',{x:540,y:1272,'font-size':28,'font-weight':700,fill:'#cbd7ee','text-anchor':'middle',opacity:0},sumG);n2.textContent=D.labels.note2;

/* naslovi */
var headG=$('ur-head'),scn=[];
D.scenes.forEach(function(s){var g=el('g',{opacity:0},headG);
 var h=el('text',{x:40,y:170,'font-size':60,'font-weight':800,fill:'#f1f5ff'},g);h.textContent=s.head;
 s.sub.forEach(function(l,i){var t=el('text',{x:40,y:228+i*46,'font-size':34,fill:'#cbd7ee'},g);t.textContent=l});
 scn.push({a:s.a,b:s.b,g:g})});

function sceneIdx(t){for(var i=D.scenes.length-1;i>=0;i--){if(t>=D.scenes[i].a)return i}return 0}
function limMag(sunAlt,moonB){var tw=cl((sunAlt+18)/18,0,1);return 6.0-2.2*moonB-4.2*tw}
function moonBright(mAlt){return mAlt>0?D.ill*Math.pow(Math.sin(dg(mAlt)),0.6):0}

function render(t){
 t=cl(t,0,TOT);
 var si=sceneIdx(t),S=D.scenes[si],hudOn=seg(t,0.3,1.0)*(1-seg(t,35.0,35.6));
 /* minuta od 18.00 */
 var minute;
 if(si===0)minute=D.peakMin;
 else if(si===1)minute=D.span*cl((t-S.sw0)/(S.sw1-S.sw0),0,1);
 else if(si===2||si===3){var w=si===2?D.win.peak:D.win.dawn;minute=lerp(w.a,w.b,cl((t-S.sw0)/(S.sw1-S.sw0),0,1))}
 else minute=D.peakMin;
 var lst=D.lst0+D.lstRate*minute;
 var sunAlt=interp(D.sunAlt,minute),mAlt=interp(D.moonAlt,minute),mAz=interp(D.moonAz,minute);
 var raAlt=interp(D.raAlt,minute);
 var mOn=si===0?seg(t,0.5,2.5)*0:1;     /* luna v uvodu ni poudarjena, od 2. prizora naprej deluje */
 var mb=moonBright(mAlt)*(si===0?0.35:1),lim=limMag(sunAlt,mb);
 /* nebo */
 var tw=cl((sunAlt+18)/18,0,1);
 $('ur-sky0').setAttribute('stop-color',hx(hx('#050913','#1e3a68',tw),'#33466b',mb*0.55));
 $('ur-sky1').setAttribute('stop-color',hx(hx('#0e1a33','#b08768',tw*tw),'#52668d',mb*0.7));
 $('ur-mglowsky').setAttribute('opacity',(mb*0.55).toFixed(3));
 /* zvezde */
 function place(e,ra,dec,r,m,ph,faint){var aa=altaz(ra,dec,lst),azp=norm(aa[1]);
  var inV=Math.abs(azp)<=AH+4&&aa[0]>-2&&aa[0]<D.altMax+4;
  var o=inV?cl(lim-m+0.5,0,1)*(1-0.12*Math.sin(t*1.9+ph)):0;
  e.setAttribute('cx',X(azp).toFixed(1));e.setAttribute('cy',Y(aa[0]).toFixed(1));e.setAttribute('opacity',(o*(faint?0.75:1)).toFixed(3));return aa}
 bg.forEach(function(s){var r=Math.max(1.1,2.5-0.25*(s.m-3.6));s.e.setAttribute('r',r.toFixed(2));place(s.e,s.ra,s.dec,r,s.m,s.ph,true)});
 var pos=[];st.forEach(function(s){pos.push(place(s.e,s.ra,s.dec,s.r,s.m,s.ph,false))});
 var lo=(si===0)?seg(t,0.4,1.6):1;
 ln.forEach(function(l){var a=pos[l.a],b=pos[l.b],pa=norm(a[1]),pb=norm(b[1]);
  var ok=Math.abs(pa)<AH&&Math.abs(pb)<AH&&a[0]>0&&b[0]>0&&a[0]<D.altMax&&b[0]<D.altMax;
  l.e.setAttribute('x1',X(pa).toFixed(1));l.e.setAttribute('y1',Y(a[0]).toFixed(1));l.e.setAttribute('x2',X(pb).toFixed(1));l.e.setAttribute('y2',Y(b[0]).toFixed(1));
  l.e.setAttribute('opacity',ok?1:0)});
 $('ur-lines').setAttribute('opacity',(0.5*lo*(1-0.55*mb)).toFixed(3));
 /* oznake */
 var nmOp=(si<=1)?lo*(1-seg(t,13.5,14.5)*(si===1?1:0)):0;
 if(si===1)nmOp=seg(t,6.3,7.1)*(1-seg(t,13.8,14.6));if(si===0)nmOp=seg(t,1.2,2.2);
 $('ur-names').setAttribute('opacity',nmOp.toFixed(3));
 function put(n,p,i){var aa=pos[i],azp=norm(aa[1]);n.e.setAttribute('x',(X(azp)+n.dx).toFixed(1));n.e.setAttribute('y',(Y(aa[0])+n.dy).toFixed(1))}
 put(nPol,0,0);put(nKoc,0,6);put(nMali,0,2);put(nVel,0,10);put(nKas,0,16);
 /* radiant */
 var ra=altaz(D.radiant[0],D.radiant[1],lst),rx=X(norm(ra[1])),ry=Y(ra[0]);
 $('ur-rc').setAttribute('cx',rx.toFixed(1));$('ur-rc').setAttribute('cy',ry.toFixed(1));
 $('ur-rh').setAttribute('x1',rx-34);$('ur-rh').setAttribute('x2',rx+34);$('ur-rh').setAttribute('y1',ry);$('ur-rh').setAttribute('y2',ry);
 $('ur-rv').setAttribute('x1',rx);$('ur-rv').setAttribute('x2',rx);$('ur-rv').setAttribute('y1',ry-34);$('ur-rv').setAttribute('y2',ry+34);
 rt.setAttribute('text-anchor','end');rt.setAttribute('x',(rx-44).toFixed(1));rt.setAttribute('y',(ry+10).toFixed(1));
 $('ur-radiant').setAttribute('opacity',(seg(t,2.2,3.2)*(si<4?1:0)*(1-seg(t,35.0,35.6))).toFixed(3));
 /* luna v pogledu */
 var mazp=norm(mAz),mIn=Math.abs(mazp)<AH+10&&mAlt>-3;
 $('ur-mg').setAttribute('cx',X(mazp).toFixed(1));$('ur-mg').setAttribute('cy',Y(mAlt).toFixed(1));
 $('ur-md').setAttribute('cx',X(mazp).toFixed(1));$('ur-md').setAttribute('cy',Y(mAlt).toFixed(1));
 $('ur-moon').setAttribute('opacity',(mIn&&si>=1&&si<4?1:0).toFixed(1));
 /* utrinki */
 var key=si===2?'peak':(si===3?'dawn':null);
 ['peak','dawn'].forEach(function(k){mets[k].forEach(function(s){
  var on=(k===key),prog=on?cl((t-S.sw0)/(S.sw1-S.sw0),0,1):0,dtp=0.06,u=(prog-s.t)/dtp,vis=on&&u>0&&u<1;
  if(!vis){s.e.setAttribute('opacity',0);return}
  var th=dg(s.th),cx=Math.cos(th),cy=Math.sin(th);
  var head=s.d0+u*s.len,tail=s.d0+Math.max(0,u-0.45)*s.len;
  s.e.setAttribute('x1',(rx+cx*tail).toFixed(1));s.e.setAttribute('y1',(ry+cy*tail).toFixed(1));s.e.setAttribute('x2',(rx+cx*head).toFixed(1));s.e.setAttribute('y2',(ry+cy*head).toFixed(1));
  var q=cl((lim-s.mag)/1.4+0.35,0.1,1),fade=Math.sin(Math.PI*u);
  s.e.setAttribute('stroke',q>0.7?'#fff5d6':'#9fb4dc');s.e.setAttribute('stroke-width',(1.8+2.6*q).toFixed(1));s.e.setAttribute('opacity',(q*fade).toFixed(3))})});
 /* HUD */
 $('ur-hud').setAttribute('opacity',hudOn.toFixed(3));
 var cm=(18*60+Math.round(minute))%1440;$('ur-clock').textContent=Math.floor(cm/60)+'.'+pad(cm%60);
 $('ur-place').textContent=D.labels.place[Math.min(si,3)]||D.labels.place[0];
 $('ur-chip').textContent=D.labels.chipr+' '+rd(raAlt)+'° · '+D.labels.chipm+' '+rd(Math.max(mAlt,0))+'°';
 $('ur-rate').textContent=rd(D.zhr*Math.sin(dg(raAlt)))+' '+D.labels.per;
 $('ur-cur').setAttribute('x1',BX(minute).toFixed(1));$('ur-cur').setAttribute('x2',BX(minute).toFixed(1));
 var rs=$('ur-res');rs.textContent=S.result||'';rs.setAttribute('opacity',(S.sw1!=null?seg(t,S.sw1+0.1,S.sw1+0.7):0).toFixed(3));
 /* naslovi */
 scn.forEach(function(s,i){var o=seg(t,s.a,s.a+0.5);if(i<scn.length-1)o*=1-seg(t,s.b-0.5,s.b);s.g.setAttribute('opacity',(i===0?(t<s.a+0.5?cl(t/0.5,0,1):o):o).toFixed(3))});
 /* povzetek */
 $('ur-dark').setAttribute('opacity',seg(t,34.8,35.5).toFixed(3));
 sumG.setAttribute('opacity',seg(t,35.4,35.9).toFixed(3));
 sumI.forEach(function(s){s.g.setAttribute('opacity',seg(t,s.t,s.t+0.5).toFixed(3))});
 n1.setAttribute('opacity',seg(t,39.8,40.5).toFixed(3));n2.setAttribute('opacity',seg(t,40.8,41.5).toFixed(3));
 $('ur-prog').setAttribute('width',(1080*t/TOT).toFixed(1));
}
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
 cur=29.0;render(cur);ui();fig.hidden=false;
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
    for k, v in {"__ARIA__": "Animirana shema v petih korakih: pogled proti severu, radiant Ursidov blizu zvezde Kochab v Malem vozu; časovni trak noči od 18.00 do 7.00; primerjava ob 23.00, ko je luna visoko, in ob 5.00, ko je luna že nizko; povzetek.",
                 "__CSS__": css, "__CLOCKL__": d["labels"]["clock"], "__RATEL__": d["labels"]["rate"],
                 "__BARL__": "luna (zgoraj) · astronomska noč (spodaj)", "__FOOT__": d["labels"]["foot"]}.items():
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
        'Utrinki so prikazani naključno, njihovo število ni napoved. Brez zvoka.</figcaption></figure>'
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
