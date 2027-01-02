#!/usr/bin/env python3
"""Animacija »Najkrajši dan: kdaj sonce res pride v dolino« (21. 12.) za članek sonce-v-dolini-najkrajsi-dan-1221.

Ena sama animacija (SVG + JS, funkcija render(t)) se uporabi na dva načina:
  * vdelana v članek (`inline_html()`: predvajalnik z gumbom in drsnikom, brez zvoka),
  * posnetek v MP4 za FB/IG (`--video`: Playwright korak za korakom pokliče render(t), ffmpeg sestavi film).

Vse številke (prvi in zadnji žarek, ure sonca, razpon, dnevi brez sonca) so IZRAČUNANE iz data/horizons.json
(Copernicus DEM, `tools/build_horizons.py`) in položaja sonca (`tools/sonce_horizont.py`, NOAA/Meeus); nič ni vtipkano.
Pravilo, kdaj je sonce »vidno«, je isto kot v sonce_horizont.day_profile (zgornji rob diska nad obzorjem).
Risba je panorama proti jugu: vodoravno azimut (vzhod levo, zahod desno), navpično višina nad obzorjem; sonce se
riše pred terenom, zato ga hribi zakrijejo natanko tam, kjer ga zakrije izračun.

To je GEOMETRIJA ob jasnem nebu, ne meritev in ne vremenska napoved (oblačnost, megla niso vključeni).

Uporaba:
  python3 tools/sonce_animacija.py --html OUT.html [--story]    samostojna stran za posnetek
  python3 tools/sonce_animacija.py --video [--poster FILE@t]    MP4 (feed 1080x1350 in zgodba 1080x1920)
"""
import datetime
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonce_horizont as sh  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "sonce-v-dolini-najkrajsi-dan-1221"
IMG_DIR = os.path.join(ROOT, "img", "blog", SLUG)
DATE = datetime.date(2026, 12, 21)           # zimski solsticij 2026 (zamik proti referenčnemu letu 2027 je pod minuto)
OFFSET_DEG = 1.5                             # občutljivost obzorja kot na /sonce-v-dolini/ (površinski model vključuje gozd)
NB = " "
TOTAL = 44.0
AZ0, AZ1 = 85, 275                           # prikazani azimuti (od severa v smeri urnega kazalca)
EMAX = 32                                    # prikazana višina (°)
M0, M1, STEP = 420, 1020, 2                  # 7.00–17.00, korak 2 minuti
SHOW = ["recica", "luce", "solcava"]         # kraji v prizorih; vsi kraji so v povzetku
SHORT = {"recica": "Rečica", "ljubno-ob-savinji": "Ljubno", "gornji-grad": "Gornji Grad"}


def nf(x, d=1):
    return f"{abs(x):.{d}f}".replace(".", ",")


def dur(m):
    m = int(round(m))
    if m < 60:
        return f"{m}{NB}min"
    return f"{m // 60}{NB}h {m % 60}{NB}min"


def dni(n):
    n = int(n)
    return f"{n} dan" if n == 1 else (f"{n} dneva" if n == 2 else f"{n} dni")


def short(p):
    return SHORT.get(p["id"], p["name"])


def _vis_mask(p, date, offset=0.0):
    """Isto pravilo kot sonce_horizont.day_profile: zgornji rob diska nad obzorjem (višina + 0,833° > obzorje)."""
    unix, _ = sh._day_unix(date)
    elev, az = sh.sun_position(p["lat"], p["lon"], unix)
    flat = elev > sh.SUN_RISE_DEG
    vis = (elev - sh.SUN_RISE_DEG) > np.maximum(sh.horizon_at(p["horizon"], az) + offset, 0.0)
    return elev, az, vis & flat


def _segments(mask):
    segs, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append([start, i])
            start = None
    if start is not None:
        segs.append([start, len(mask)])
    return segs


def zero_run_around(p, month=12, day=21, offset=0.0):
    """Obdobje zaporednih dni brez sonca, ki vsebuje dani dan (ciklično čez novo leto): (prvi, zadnji, dolžina) kot datuma."""
    prof = sh.year_profiles(p["lat"], p["lon"], p["horizon"], offset=offset)
    z = [c["sun_min"] == 0 for c in prof]
    n = len(z)
    k = (datetime.date(sh.REFERENCE_YEAR, month, day) - datetime.date(sh.REFERENCE_YEAR, 1, 1)).days
    if not z[k]:
        return None
    a = b = k
    while z[(a - 1) % n] and (k - a) < n:
        a -= 1
    while z[(b + 1) % n] and (b - k) < n:
        b += 1
    ds = lambda i: datetime.date(sh.REFERENCE_YEAR, 1, 1) + datetime.timedelta(days=i % n)  # noqa: E731
    return ds(a), ds(b), b - a + 1


def build_data():
    hz = sh.load_horizons()
    by = {p["id"]: p for p in hz["places"]}
    azs = np.arange(AZ0, AZ1 + 1, dtype=float)
    places = []
    for pid in SHOW:
        p = by[pid]
        elev, az, mask = _vis_mask(p, DATE)
        prof = sh.day_profile(p["lat"], p["lon"], p["horizon"], DATE)
        segs = _segments(mask)
        assert sum(b - a for a, b in segs) == prof["sun_min"], (pid, segs, prof)
        if segs:
            assert (segs[0][0], segs[-1][1]) == (prof["first"], prof["last"]), (pid, segs, prof)
        idx = np.arange(M0, M1 + 1, STEP)
        places.append({
            "id": pid, "n": short(p), "e": p["elev"],
            "H": [round(float(v), 1) for v in sh.horizon_at(p["horizon"], azs)],
            "az": [round(float(v), 2) for v in az[idx]], "el": [round(float(v), 2) for v in elev[idx]],
            "segs": segs, "first": prof["first"], "last": prof["last"], "min": prof["sun_min"],
        })
    # koledar (ravno obzorje) je za vse kraje isti do minute: vzamemo Rečico
    rec = by["recica"]
    cal = sh.day_profile(rec["lat"], rec["lon"], None, DATE)
    flat = [cal["flat_rise"], cal["flat_set"]]
    cal_min = cal["flat_min"]
    assert flat[1] - flat[0] == cal_min, cal

    pr, pl, ps = places
    assert len(pr["segs"]) == 1 and len(pl["segs"]) == 1 and not ps["segs"], (pr["segs"], pl["segs"], ps["segs"])
    assert pr["min"] > pl["min"] > ps["min"] == 0, (pr["min"], pl["min"], ps["min"])

    # opoldne v Solčavi: sonce pod grebenom (višina grebena v azimutu sonca)
    sol = by["solcava"]
    elev, az, _ = _vis_mask(sol, DATE)
    k = int(np.argmax(elev))
    noon = {"min": k, "az": round(float(az[k]), 1), "el": round(float(elev[k]), 1),
            "ridge": round(float(sh.horizon_at(sol["horizon"], az[k])), 1)}
    assert noon["ridge"] > noon["el"] + 0.833 + 2, noon
    run = zero_run_around(sol)
    assert run is not None and run[2] > 30, run

    # povzetek: vsi kraji, razpon ±1,5°
    rows = []
    for p in hz["places"]:
        c = sh.day_profile(p["lat"], p["lon"], p["horizon"], DATE)
        f = sh.day_profile(p["lat"], p["lon"], p["horizon"], DATE, offset=-OFFSET_DEG)
        b = sh.day_profile(p["lat"], p["lon"], p["horizon"], DATE, offset=OFFSET_DEG)
        rows.append({"n": short(p), "e": p["elev"], "min": c["sun_min"], "lo": b["sun_min"], "hi": f["sun_min"],
                     "first": c["first"], "last": c["last"], "segments": c["segments"]})
    rows.sort(key=lambda r: -r["min"])
    assert rows[0]["n"] == "Rečica" and rows[-1]["min"] == 0, [(r["n"], r["min"]) for r in rows]

    hh = sh.hhmm
    d = lambda m: dur(m)  # noqa: E731
    scenes = [
        {"a": 0.0, "b": 7.5, "sw0": 1.0, "sw1": 6.0, "head": "Najkrajši dan v letu",
         "sub": [f"Po koledarju sonce vzide ob {hh(flat[0])}", f"in zaide ob {hh(flat[1])}: {d(cal_min)}."],
         "result": f"Koledar: {hh(flat[0])}–{hh(flat[1])}, {d(cal_min)}"},
        {"a": 7.5, "b": 18.5, "sw0": 9.0, "sw1": 14.5, "head": f"Rečica: sonce ob {hh(pr['first'])}",
         "sub": ["Dolina nima ravnega obzorja:", f"hribi zakrijejo sonce do {hh(pr['first'])} in spet po {hh(pr['last'])}."],
         "result": f"Prvi žarek {hh(pr['first'])}, zadnji {hh(pr['last'])}: {d(pr['min'])}"},
        {"a": 18.5, "b": 27.0, "sw0": 19.8, "sw1": 25.3, "head": f"Luče: sonce ob {hh(pl['first'])}",
         "sub": ["Više v dolini je greben na jugu in jugozahodu višji,", f"zato sonce izgine že ob {hh(pl['last'])}."],
         "result": f"Prvi žarek {hh(pl['first'])}, zadnji {hh(pl['last'])}: {d(pl['min'])}"},
        {"a": 27.0, "b": 35.5, "sw0": 28.3, "sw1": 33.8, "head": "Solčava: brez sonca",
         "sub": ["Greben na jugu je višji od sonca.", f"Traja {dni(run[2])}: od {run[0].day}. {run[0].month}. do {run[1].day}. {run[1].month}."],
         "result": "Sonce ves dan ostane za grebenom."},
        {"a": 35.5, "b": TOTAL, "sw0": None, "sw1": None, "head": "Koliko sonca res dobimo",
         "sub": ["Ure sonca 21. decembra,", "če je nebo jasno."], "result": ""},
    ]
    lab_place = [f"Po koledarju · ravno obzorje", f"Rečica ob Savinji · {pr['e']}{NB}m",
                 f"Luče · {pl['e']}{NB}m", f"Solčava · {ps['e']}{NB}m"]
    steps = [
        f"Po koledarju sonce 21. decembra vzide ob {hh(flat[0])} in zaide ob {hh(flat[1])}: dan ima {d(cal_min)} sonca.",
        f"Na Rečici ga zakrivajo hribi. Prvi žarek posije ob {hh(pr['first'])}, zadnji pa ob {hh(pr['last'])}: skupaj {d(pr['min'])}.",
        f"V Lučah sonce posije od {hh(pl['first'])} do {hh(pl['last'])}: skupaj {d(pl['min'])}.",
        f"V Solčavi je greben proti jugu višji od sonca. Po izračunu je kraj brez sonca {dni(run[2])}, od {run[0].day}. {run[0].month}. do {run[1].day}. {run[1].month}.",
    ]
    return {
        "total": TOTAL, "az0": AZ0, "az1": AZ1, "emax": EMAX, "m0": M0, "step": STEP,
        "rise0": 7.6, "rise1": 8.6, "flat": flat, "flatMin": cal_min,
        "places": places, "noon": noon, "rows": rows, "scenes": scenes, "steps": steps,
        "labels": {"place": lab_place, "clock": "ura", "acc": "sonce je sijalo",
                   "chip": {"sun": "SONCE SIJE", "hid": "ZA HRIBOM", "pre": "SONCA ŠE NI", "post": "SONCE JE ZAŠLO"},
                   "cal": "črtkano: po koledarju", "noon": f"Opoldne: sonce {nf(noon['el'], 0)}°,",
                   "noon2": f"greben {nf(noon['ridge'], 0)}°", "calrow": f"koledar {d(cal_min)}",
                   "range": f"Črta: razpon, če je obzorje {nf(OFFSET_DEG)}° nižje ali višje.",
                   "note": "Izračun iz terena ob jasnem nebu, ne meritev.", "none": "brez sonca",
                   "dirs": [[90, "V"], [135, "JV"], [180, "J"], [225, "JZ"], [270, "Z"]],
                   "foot": "Shematski izračun, ne meritev · obzorje iz modela terena · meteorec.si"},
        "steps": steps,
    }


SVG_CSS = ".sd-t{font-family:Inter,'Helvetica Neue',Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}"

STATIC_SVG = """<svg id="sd-svg" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="__ARIA__" preserveAspectRatio="xMidYMid meet">
<defs>
<linearGradient id="sd-skyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="900"><stop id="sd-sky0" offset="0" stop-color="#060b19"/><stop id="sd-sky1" offset="1" stop-color="#17254a"/></linearGradient>
<radialGradient id="sd-glowg"><stop offset="0" stop-color="#ffd166" stop-opacity=".75"/><stop offset=".45" stop-color="#ffb347" stop-opacity=".25"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>
</defs>
<style>__CSS__</style>
<rect id="sd-sky" x="-10" y="-400" width="1100" height="1300" fill="url(#sd-skyg)"/>
<g id="sd-guides" class="sd-t" font-size="22" fill="#cfe0f5"></g>
<g id="sd-trail"></g>
<g id="sd-sun"><circle id="sd-glow" r="78" fill="url(#sd-glowg)" opacity="0"/><circle id="sd-disc" r="20" fill="#ffd166" opacity="0"/></g>
<path id="sd-ground" d="" fill="#0d1424" stroke="#2b4068" stroke-width="3" stroke-linejoin="round"/>
<circle id="sd-ghost" r="20" fill="none" stroke="#ffd166" stroke-width="3" stroke-dasharray="6 6" opacity="0"/>
<g id="sd-gap" opacity="0"><line id="sd-gapl" stroke="#ffb066" stroke-width="5" stroke-linecap="round"/><line id="sd-gapt" stroke="#ffb066" stroke-width="5" stroke-linecap="round"/><line id="sd-gapb" stroke="#ffb066" stroke-width="5" stroke-linecap="round"/>
<text id="sd-gapx" class="sd-t" font-size="30" font-weight="700" fill="#ffc78a" style="paint-order:stroke;stroke:#0b1220;stroke-width:6px;stroke-linejoin:round"><tspan id="sd-gap1"></tspan><tspan id="sd-gap2" dy="38"></tspan></text></g>
<text id="sd-flatl" class="sd-t" x="1032" y="888" font-size="22" fill="#cfe0f5" text-anchor="end" opacity="0">ravno obzorje (koledar)</text>
<g id="sd-dirs" class="sd-t" font-size="26" font-weight="700" fill="#8da2c9" text-anchor="middle"></g>
<g id="sd-hud" class="sd-t" opacity="0">
<rect x="40" y="956" width="1000" height="340" rx="26" fill="#0f1a31" stroke="#25365a" stroke-width="2"/>
<text id="sd-place" x="76" y="1008" font-size="32" font-weight="700" fill="#cbd7ee"></text>
<text id="sd-chip" x="1004" y="1008" font-size="28" font-weight="800" text-anchor="end" letter-spacing="1.5" fill="#8da2c9"></text>
<text x="76" y="1058" font-size="24" fill="#8da2c9">__CLOCKL__</text>
<text id="sd-clock" x="76" y="1136" font-size="84" font-weight="800" fill="#f1f5ff">07.00</text>
<text x="1004" y="1058" font-size="24" fill="#8da2c9" text-anchor="end">__ACCL__</text>
<text id="sd-acc" x="1004" y="1128" font-size="58" font-weight="800" fill="#ffd166" text-anchor="end">0</text>
<text id="sd-callbl" x="76" y="1162" font-size="20" fill="#8da2c9" opacity="0">__CALL__</text>
<rect x="76" y="1172" width="928" height="34" rx="8" fill="#1a2744"/>
<rect id="sd-cal" x="0" y="1172" width="0" height="34" rx="8" fill="none" stroke="#8da2c9" stroke-width="3" stroke-dasharray="7 6" opacity="0"/>
<rect id="sd-lit0" x="76" y="1172" width="0" height="34" rx="8" fill="#ffd166"/>
<rect id="sd-lit1" x="76" y="1172" width="0" height="34" rx="8" fill="#ffd166"/>
<line id="sd-cur" x1="76" x2="76" y1="1164" y2="1214" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
<g id="sd-ticks" font-size="22" fill="#8da2c9" text-anchor="middle"></g>
<text id="sd-res" x="540" y="1276" font-size="28" font-weight="700" fill="#ffd166" text-anchor="middle" opacity="0"></text>
</g>
<rect id="sd-dark" x="-10" y="-400" width="1100" height="2100" fill="#0b1220" opacity="0"/>
<g id="sd-sum" class="sd-t" opacity="0"></g>
<g id="sd-head" class="sd-t">
<text x="40" y="92" font-size="28" font-weight="800" fill="#fbbf24" letter-spacing="2.5">SONCE V DOLINI · 21. 12.</text>
<text x="1040" y="92" font-size="28" font-weight="800" fill="#f1f5ff" text-anchor="end" letter-spacing="1">METEOREC</text>
</g>
<g id="sd-foot" class="sd-t"><text x="40" y="1322" font-size="22" fill="#7f93b8">__FOOT__</text>
<rect id="sd-prog" x="0" y="1338" width="0" height="6" fill="#fbbf24"/></g>
</svg>"""


JS = r"""
(function(){
'use strict';
var D=window.SD_DATA, TOT=D.total, NS='http://www.w3.org/2000/svg';
var svg=document.getElementById('sd-svg');
if(window.SD_STORY) svg.setAttribute('viewBox','0 -285 1080 1920');
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function $(i){return document.getElementById(i)}
function cl(x,a,b){return x<a?a:x>b?b:x}
function sm(x){x=cl(x,0,1);return x*x*(3-2*x)}
function seg(t,a,b){return sm((t-a)/(b-a))}
function lerp(a,b,x){return a+(b-a)*x}
function pad(n){return (n<10?'0':'')+n}
function hex(c){return [parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)]}
function mix(a,b,x){a=hex(a);b=hex(b);return 'rgb('+Math.round(lerp(a[0],b[0],x))+','+Math.round(lerp(a[1],b[1],x))+','+Math.round(lerp(a[2],b[2],x))+')'}
function dm(v){v=Math.floor(v);return v<60?v+' min':Math.floor(v/60)+' h '+(v%60)+' min'}
function hmm(m){m=Math.round(m);return Math.floor(m/60)+'.'+pad(m%60)}

var AZ0=D.az0, AZ1=D.az1, N=AZ1-AZ0, PX0=40, PXW=1000, HB=900, EMAX=D.emax, PPD=520/EMAX, RS=20, REFR=0.833;
function X(az){return PX0+(az-AZ0)*PXW/N}
function Y(e){return HB-e*PPD}
var BX0=76, BXW=928;
function BX(m){return BX0+(m-420)/600*BXW}

/* vodila višine */
var gd=$('sd-guides');
[10,20,30].forEach(function(e){el('line',{x1:PX0,x2:PX0+PXW,y1:Y(e),y2:Y(e),stroke:'#ffffff','stroke-opacity':.16,'stroke-width':2,'stroke-dasharray':'3 9'},gd);});
/* smeri neba */
var dg=$('sd-dirs');
[10,20,30].forEach(function(e){var tx=el('text',{x:PX0+PXW-6,y:Y(e)-8,'text-anchor':'end','font-size':22,'font-weight':400,fill:'#cfe0f5',opacity:.8},dg);tx.textContent=e+'°';});
D.labels.dirs.forEach(function(d){var x=X(d[0]);el('line',{x1:x,x2:x,y1:HB+3,y2:HB+16,stroke:'#5b6f98','stroke-width':3},dg);
 var t=el('text',{x:x,y:HB+46},dg);t.textContent=d[1];});
/* ure na traku */
var tk=$('sd-ticks');
[8,10,12,14,16].forEach(function(h){var x=BX(h*60);var t=el('text',{x:x,y:1238},tk);t.textContent=h+'.00';
 el('line',{x1:x,x2:x,y1:1172,y2:1206,stroke:'#0f1a31','stroke-width':2,'stroke-opacity':.55},tk);});
$('sd-cal').setAttribute('x',BX(D.flat[0]));$('sd-cal').setAttribute('width',BX(D.flat[1])-BX(D.flat[0]));

/* pot sonca: pike na 20 minut */
var trail=$('sd-trail'),dots=[];
for(var m=450;m<=990;m+=20){dots.push({m:m,e:el('circle',{r:3.6,fill:'#ffd166',opacity:0},trail)});}

/* povzetek (prizor 5) */
var sumG=$('sd-sum'),RK=0.852,RX0=300,RY0=480,RP=98,sumI=[];
var calX=RX0+D.flatMin*RK;
el('line',{x1:calX,x2:calX,y1:RY0-48,y2:RY0+RP*(D.rows.length-1)+46,stroke:'#8da2c9','stroke-width':3,'stroke-dasharray':'7 7'},sumG);
var cLbl=el('text',{x:calX,y:RY0-62,'font-size':26,fill:'#a9bbdc','text-anchor':'middle'},sumG);cLbl.textContent=D.labels.calrow;
D.rows.forEach(function(r,i){var y=RY0+i*RP,g=el('g',{opacity:0},sumG);
 var nm=el('text',{x:40,y:y+6,'font-size':36,'font-weight':800,fill:'#f1f5ff'},g);nm.textContent=r.n;
 var ev=el('text',{x:40,y:y+36,'font-size':22,fill:'#8da2c9'},g);ev.textContent=r.e+' m';
 el('rect',{x:RX0,y:y-14,width:540*RK,height:28,rx:6,fill:'#1a2744'},g);
 var bw=Math.max(0,r.min*RK),bar=el('rect',{x:RX0,y:y-14,width:bw,height:28,rx:6,fill:'#fbbf24'},g);
 if(r.hi>r.lo){var x1=RX0+r.lo*RK,x2=RX0+r.hi*RK;
  el('line',{x1:x1,x2:x2,y1:y,y2:y,stroke:'#fff','stroke-width':4},g);el('line',{x1:x1,x2:x1,y1:y-12,y2:y+12,stroke:'#fff','stroke-width':4},g);el('line',{x1:x2,x2:x2,y1:y-12,y2:y+12,stroke:'#fff','stroke-width':4},g);}
 var vt=el('text',{x:1040,y:y+12,'font-size':34,'font-weight':800,fill:r.min?'#fbbf24':'#8ab4ff','text-anchor':'end'},g);vt.textContent=r.min?dm(r.min):D.labels.none;
 sumI.push({g:g,t:36.3+i*0.32});});
var rangeT=el('text',{x:540,y:RY0+RP*(D.rows.length-1)+104,'font-size':26,fill:'#a9bbdc','text-anchor':'middle',opacity:0},sumG);rangeT.textContent=D.labels.range;
var noteT=el('text',{x:540,y:RY0+RP*(D.rows.length-1)+148,'font-size':28,'font-weight':700,fill:'#cbd7ee','text-anchor':'middle',opacity:0},sumG);noteT.textContent=D.labels.note;

/* naslovi prizorov */
var headG=$('sd-head'),scn=[];
D.scenes.forEach(function(s){var g=el('g',{opacity:0},headG);
 var h=el('text',{x:40,y:170,'font-size':64,'font-weight':800,fill:'#f1f5ff'},g);h.textContent=s.head;
 s.sub.forEach(function(l,i){var t=el('text',{x:40,y:232+i*50,'font-size':38,fill:'#dbe6f8'},g);t.textContent=l;});
 scn.push({a:s.a,b:s.b,g:g});});

var PI=[0,0,1,2,2];
function sceneIdx(t){for(var i=D.scenes.length-1;i>=0;i--){if(t>=D.scenes[i].a)return i}return 0}
function inSegs(segs,m){for(var i=0;i<segs.length;i++){if(m>=segs[i][0]&&m<segs[i][1])return true}return false}
function hx(a,b,x){var A=hex(a),B=hex(b);return '#'+[0,1,2].map(function(i){return ('0'+Math.round(lerp(A[i],B[i],x)).toString(16)).slice(-2)}).join('')}
function skyAt(e){var day=sm((e+6)/14),w=Math.exp(-Math.pow((e-1)/4,2))*0.5;
 return [hx('#060b19','#1d3a68',day),hx(hx('#17254a','#79a2d2',day),'#e8955a',w)]}

function render(t){
 t=cl(t,0,TOT);
 var si=sceneIdx(t),S=D.scenes[si],pi=PI[si],flat=(si===0),P=D.places[pi];
 var minute=(S.sw0!=null)?420+600*cl((t-S.sw0)/(S.sw1-S.sw0),0,1):420;
 var lift=si===0?0:(si===1?sm((t-D.rise0)/(D.rise1-D.rise0)):1);
 var mph=si<=1?0:(si===2?sm((t-D.scenes[2].a)/0.9):(si===3?1+sm((t-D.scenes[3].a)/0.9):2));
 /* položaj sonca */
 var f=(minute-420)/D.step,i0=Math.min(Math.floor(f),P.az.length-2),fr=f-i0;
 var az=lerp(P.az[i0],P.az[i0+1],fr),e=lerp(P.el[i0],P.el[i0+1],fr);
 var segs=flat?[D.flat]:P.segs,vis=inSegs(segs,minute),day=e>-REFR;
 var cx=X(az),cy=Y(e+REFR-RS/PPD);
 /* nebo */
 var sk=skyAt(e);$('sd-sky0').setAttribute('stop-color',sk[0]);$('sd-sky1').setAttribute('stop-color',sk[1]);
 /* teren */
 var m0=Math.floor(mph),m1=Math.min(m0+1,2),mf=mph-m0,Ha=D.places[m0].H,Hb=D.places[m1].H,pts=[];
 for(var k=0;k<=N;k++){pts.push([X(AZ0+k),HB-lift*lerp(Ha[k],Hb[k],mf)*PPD]);}
 var d='M-10,1700 L-10,'+pts[0][1].toFixed(1);
 for(k=0;k<pts.length;k++)d+=' L'+pts[k][0].toFixed(1)+','+pts[k][1].toFixed(1);
 d+=' L1090,'+pts[pts.length-1][1].toFixed(1)+' L1090,1700 Z';
 $('sd-ground').setAttribute('d',d);
 $('sd-flatl').setAttribute('opacity',(flat?seg(t,0.4,1.0)*(1-seg(t,6.8,7.4)):0).toFixed(3));
 /* sonce, sled, duh */
 var sunOp=(si<4&&e>-6)?1:0;
 $('sd-disc').setAttribute('cx',cx.toFixed(1));$('sd-disc').setAttribute('cy',cy.toFixed(1));$('sd-disc').setAttribute('opacity',sunOp);
 $('sd-glow').setAttribute('cx',cx.toFixed(1));$('sd-glow').setAttribute('cy',cy.toFixed(1));$('sd-glow').setAttribute('opacity',(sunOp*(vis?1:0.5)).toFixed(2));
 var gh=$('sd-ghost');gh.setAttribute('cx',cx.toFixed(1));gh.setAttribute('cy',cy.toFixed(1));gh.setAttribute('opacity',(sunOp&&day&&!vis&&!flat&&lift>0.95?0.7:0).toFixed(2));
 dots.forEach(function(q){var ff=(q.m-420)/D.step,j=Math.min(Math.floor(ff),P.az.length-2),u=ff-j;
  var a2=lerp(P.az[j],P.az[j+1],u),e2=lerp(P.el[j],P.el[j+1],u);
  q.e.setAttribute('cx',X(a2).toFixed(1));q.e.setAttribute('cy',Y(e2+REFR-RS/PPD).toFixed(1));q.e.setAttribute('opacity',(si<4&&e2>-0.5?0.5:0).toFixed(2));});
 /* opoldne v Solčavi: razlika med sonce in grebenom */
 var gapOn=(si===3)?seg(minute,D.noon.min-6,D.noon.min+10)*(1-seg(t,35.0,35.5)):0;
 var gx=X(D.noon.az),gt=Y(D.noon.ridge),gb=Y(D.noon.el+REFR);
 var gl=$('sd-gapl');gl.setAttribute('x1',gx);gl.setAttribute('x2',gx);gl.setAttribute('y1',gt);gl.setAttribute('y2',gb);
 var gtp=$('sd-gapt');gtp.setAttribute('x1',gx-14);gtp.setAttribute('x2',gx+14);gtp.setAttribute('y1',gt);gtp.setAttribute('y2',gt);
 var gbt=$('sd-gapb');gbt.setAttribute('x1',gx-14);gbt.setAttribute('x2',gx+14);gbt.setAttribute('y1',gb);gbt.setAttribute('y2',gb);
 var gx2=$('sd-gapx');gx2.setAttribute('x',gx+24);gx2.setAttribute('y',(gt+gb)/2-6);
 $('sd-gap1').textContent=D.labels.noon;$('sd-gap1').setAttribute('x',gx+24);$('sd-gap2').textContent=D.labels.noon2;$('sd-gap2').setAttribute('x',gx+24);
 $('sd-gap').setAttribute('opacity',gapOn.toFixed(3));
 /* HUD */
 var hudOp=seg(t,0.3,1.0)*(1-seg(t,35.2,35.8));$('sd-hud').setAttribute('opacity',hudOp.toFixed(3));
 $('sd-place').textContent=D.labels.place[Math.min(si,3)];
 var cm=Math.round(minute);$('sd-clock').textContent=pad(Math.floor(cm/60))+'.'+pad(cm%60);
 var acc=0;segs.forEach(function(s){acc+=cl(minute-s[0],0,s[1]-s[0])});$('sd-acc').textContent=dm(acc);
 var chip=$('sd-chip'),ct;
 if(vis){ct=D.labels.chip.sun;chip.setAttribute('fill','#ffd166')}
 else if(!day&&minute<720){ct=D.labels.chip.pre;chip.setAttribute('fill','#8da2c9')}
 else if(!day){ct=D.labels.chip.post;chip.setAttribute('fill','#8da2c9')}
 else{ct=D.labels.chip.hid;chip.setAttribute('fill','#8ab4ff')}
 chip.textContent=minute<=420&&si!==0?'':ct;
 var segEls=[$('sd-lit0'),$('sd-lit1')];
 segEls.forEach(function(r,i){var s=segs[i];if(!s){r.setAttribute('width',0);return}
  var x1=BX(s[0]),x2=BX(Math.min(minute,s[1]));r.setAttribute('x',x1.toFixed(1));r.setAttribute('width',Math.max(0,x2-x1).toFixed(1));});
 $('sd-cur').setAttribute('x1',BX(minute).toFixed(1));$('sd-cur').setAttribute('x2',BX(minute).toFixed(1));
 var calOn=si>=1?seg(t,D.scenes[1].a+0.3,D.scenes[1].a+1.0):0;
 $('sd-cal').setAttribute('opacity',(calOn*0.9).toFixed(3));$('sd-callbl').setAttribute('opacity',calOn.toFixed(3));
 var rs=$('sd-res');rs.textContent=S.result;rs.setAttribute('opacity',(S.sw1!=null?seg(t,S.sw1+0.1,S.sw1+0.7):0).toFixed(3));
 /* naslovi */
 scn.forEach(function(s,i){var o=seg(t,s.a,s.a+0.5);if(i<scn.length-1)o*=1-seg(t,s.b-0.5,s.b);s.g.setAttribute('opacity',(i===0?(t<s.a+0.5?cl(t/0.5,0,1):o):o).toFixed(3));});
 /* povzetek */
 $('sd-dark').setAttribute('opacity',seg(t,35.2,35.9).toFixed(3));
 sumG.setAttribute('opacity',seg(t,35.8,36.3).toFixed(3));
 sumI.forEach(function(s){s.g.setAttribute('opacity',seg(t,s.t,s.t+0.5).toFixed(3));});
 rangeT.setAttribute('opacity',seg(t,39.2,39.9).toFixed(3));noteT.setAttribute('opacity',seg(t,40.2,40.9).toFixed(3));
 $('sd-prog').setAttribute('width',(1080*t/TOT).toFixed(1));
}
window.sdSeek=render;window.jaSeek=render;

if(!window.SD_STANDALONE){
 var btn=$('sd-play'),scr=$('sd-scrub'),tim=$('sd-time'),fig=$('sd-fig');
 var playing=false,cur=0,last=0,started=false,userPaused=false;
 function mmss(s){s=Math.floor(s);return Math.floor(s/60)+':'+pad(s%60)}
 function ui(){btn.setAttribute('aria-label',playing?'Premor':(cur>=TOT?'Še enkrat':'Predvajaj'));btn.className=playing?'sd-b is-pause':(cur>=TOT?'sd-b is-again':'sd-b');
  scr.value=String(Math.round(cur*10));tim.textContent=mmss(cur)+' / '+mmss(TOT)}
 function tick(ts){if(!playing)return;cur+=Math.min(0.1,(ts-last)/1000);last=ts;if(cur>=TOT){cur=TOT;playing=false}render(cur);ui();if(playing)requestAnimationFrame(tick)}
 function play(){if(cur>=TOT)cur=0;playing=true;started=true;last=performance.now();ui();requestAnimationFrame(tick)}
 function pause(){playing=false;ui()}
 btn.addEventListener('click',function(){if(playing){userPaused=true;pause()}else{userPaused=false;play()}});
 scr.addEventListener('input',function(){playing=false;started=true;userPaused=true;cur=scr.value/10;render(cur);ui()});
 var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 cur=12.0;render(cur);ui();fig.hidden=false;
 if('IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(en){
   if(en.isIntersecting){if(!started&&!reduce){cur=0;play()}else if(started&&!userPaused&&!playing&&cur<TOT&&!reduce){play()}}else if(playing){pause()}});},{threshold:0.6}).observe(fig);}
}
})();
"""

CSS_INLINE = (
    ".sd{margin:1.2rem 0 .6rem}.sd[hidden]{display:none}.sd-stage{max-width:540px;margin:0 auto;border-radius:16px;overflow:hidden;border:1px solid rgba(148,163,184,.25);background:#0b1220;line-height:0}"
    ".sd-stage svg{display:block;width:100%;height:auto}"
    ".sd-ctl{max-width:540px;margin:.6rem auto 0;display:flex;align-items:center;gap:.7rem;font-size:.85rem}"
    ".sd-b{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:#fbbf24;color:#0b1220;cursor:pointer;display:grid;place-items:center;padding:0}"
    ".sd-b:focus-visible{outline:3px solid #fff;outline-offset:2px}.sd-b svg{width:20px;height:20px}.sd-b .i-p,.sd-b .i-r{display:none}"
    ".sd-b.is-pause .i-a{display:none}.sd-b.is-pause .i-p{display:block}.sd-b.is-again .i-a{display:none}.sd-b.is-again .i-r{display:block}"
    ".sd-ctl input[type=range]{flex:1;min-width:0;accent-color:#fbbf24;height:44px;margin:0}.sd-time{flex:none;font-variant-numeric:tabular-nums;opacity:.8;font-size:.8rem;min-width:4.6rem;text-align:right}"
    ".sd-steps{max-width:540px;margin:1rem auto 0;padding-left:1.3rem}.sd-steps li{margin:.35rem 0}.sd-cap{max-width:540px;margin:.8rem auto 0;font-size:.85rem;opacity:.85}"
)


def _svg(d, css):
    s = STATIC_SVG
    for k, v in {"__ARIA__": "Animirana shema v petih korakih: po koledarju ima najkrajši dan 8 ur in 36 minut sonca; na Rečici hribi zakrijejo sonce do prvega žarka; v Lučah sonce izgine že pred 14. uro; v Solčavi ga greben zakrije ves dan; povzetek za sedem krajev.",
                 "__CSS__": css, "__CLOCKL__": d["labels"]["clock"], "__ACCL__": d["labels"]["acc"], "__CALL__": d["labels"]["cal"],
                 "__FOOT__": d["labels"]["foot"]}.items():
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
        '<figure class="sd" id="sd-fig" hidden aria-label="Animacija: kdaj sonce 21. decembra pride v dolino">'
        f'<div class="sd-stage">{_svg(d, SVG_CSS)}</div>'
        f'<div class="sd-ctl"><button type="button" class="sd-b" id="sd-play" aria-label="Predvajaj">{icons}</button>'
        f'<input type="range" id="sd-scrub" min="0" max="{int(d["total"] * 10)}" value="0" step="1" aria-label="Premik po animaciji">'
        '<span class="sd-time" id="sd-time" aria-hidden="true"></span></div>'
        '<figcaption class="sd-cap">Izračun, ne meritev: položaj sonca (NOAA) in obzorje iz modela terena (Copernicus DEM) za jasno nebo. '
        'Oblačnost in megla nista vključeni. Brez zvoka.</figcaption></figure>'
        f'<ol class="sd-steps">{steps}</ol>'
        f"<script>window.SD_DATA={json.dumps(d, ensure_ascii=False, separators=(',', ':'))};{JS}</script>"
    )


def standalone_html(d, story=False):
    flag = "window.SD_STORY=true;" if story else ""
    w, h = (1080, 1920) if story else (1080, 1350)
    return (f'<!doctype html><html lang="sl"><head><meta charset="utf-8"><title>sonce</title><style>html,body{{margin:0;background:#0b1220}}svg{{display:block;width:{w}px;height:{h}px}}</style></head>'
            f"<body>{_svg(d, SVG_CSS)}<script>window.SD_STANDALONE=true;{flag}window.SD_DATA={json.dumps(d, ensure_ascii=False)};{JS}</script></body></html>")


def main():
    d = build_data()
    if "--html" in sys.argv:
        out = sys.argv[sys.argv.index("--html") + 1]
        open(out, "w", encoding="utf-8").write(standalone_html(d, "--story" in sys.argv))
        print("✓", out)
        return
    if "--video" in sys.argv:
        tmp = os.environ.get("SD_TMP", "/tmp")
        os.makedirs(IMG_DIR, exist_ok=True)
        poster = sys.argv[sys.argv.index("--poster") + 1] if "--poster" in sys.argv else None
        for story in (False, True):
            html = os.path.join(tmp, f"sd-{'story' if story else 'feed'}.html")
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
