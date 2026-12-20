#!/usr/bin/env python3
"""Animacija »Božič v dolini 2019–2025« (24.–26. 12.) za članek bozic-v-dolini-2019-2025-1223.

Ena animacija (SVG + JS, funkcija render(t)) se uporabi na dva načina:
  * vdelana v članek (`inline_html()`: predvajalnik z gumbom in drsnikom, brez zvoka),
  * posnetek v MP4 za FB/IG (`--video`: Playwright korak za korakom pokliče render(t), ffmpeg sestavi film).

Podatki (nič ni vtipkano, vse je iz committanih datotek):
  * Rečica (IREICA1, 366 m): najvišja/najnižja temperatura in padavine v dežemerju iz history.json (samo ZUNANJA polja;
    dnevi z `src == "era5"` so reanaliza in se ne štejejo),
  * Gornji Grad (ARSO, 428 m, ~9 km): višina snežne odeje in novi sneg iz data/arso-sneg-postaje/daily-1748.json (arhiv ARSO;
    datum je datum arhiva, odčitek ob 7. uri).
Postaja IREICA1 snega NE meri, zato je sneg vedno z ARSO Gornji Grad in tako označen (14. člen ZDMHS: vir ARSO).
Dežemer je neogrevan: pri ledišču sneg v njem obleži in padavine so zato nezanesljive. To je povedano v članku.

Uporaba:
  python3 tools/bozic_animacija.py --html OUT.html [--story]    samostojna stran za posnetek
  python3 tools/bozic_animacija.py --video [--poster FILE@t]    MP4 (feed 1080x1350 in zgodba 1080x1920)
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "bozic-v-dolini-2019-2025-1223"
IMG_DIR = os.path.join(ROOT, "img", "blog", SLUG)
YEARS = list(range(2019, 2026))
DAYS = [24, 25, 26]
DAY_NAMES = ["sveti večer", "božič", "Štefanovo"]
NB = " "
TOTAL = 40.0
T_INTRO = 4.5
T_YEAR = 3.3
T_SUM0 = T_INTRO + T_YEAR * len(YEARS)       # 27.6
T_SUM = 3.0
SCALE_LO, SCALE_HI = -9, 15


def nf(x, d=1):
    s = f"{x:.{d}f}".replace(".", ",")
    return s.replace("-", "−") if x < 0 or s.startswith("-") else s


def _load():
    hist = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    hist = hist.get("days", hist) if isinstance(hist, dict) and "days" in hist else hist
    gg = json.load(open(os.path.join(ROOT, "data", "arso-sneg-postaje", "daily-1748.json"), encoding="utf-8"))
    f = gg["fields"]
    gi = {k: f.index(k) for k in ("snow_depth_cm", "new_snow_cm", "precip_mm")}
    ggd = {r[0]: r for r in gg["days"]}
    return hist, ggd, gi


def build_data():
    hist, ggd, gi = _load()
    cells = []
    for y in YEARS:
        row = []
        for d in DAYS:
            k = f"{y}-12-{d}"
            h = hist[k]
            assert h.get("src") != "era5", k            # reanaliza ni meritev
            tmax, tmin, pr = h["tempHigh"], h["tempLow"], h["precipTotal"]
            assert None not in (tmax, tmin, pr), k
            avg = h.get("tempAvg")
            if avg is None:
                avg = (tmax + tmin) / 2
            g = ggd.get(k)
            assert g is not None and g[gi["snow_depth_cm"]] is not None, k
            row.append({"tmax": tmax, "tmin": tmin, "avg": avg, "pr": pr,
                        "snow": g[gi["snow_depth_cm"]], "new": g[gi["new_snow_cm"]]})
        cells.append(row)

    allc = [(yi, di, c) for yi, r in enumerate(cells) for di, c in enumerate(r)]
    mn = min(allc, key=lambda x: x[2]["tmin"])
    mx = max(allc, key=lambda x: x[2]["tmax"])
    snow_any = [yi for yi, r in enumerate(cells) if any(c["snow"] >= 1 for c in r)]
    snow_cells = [[yi, di] for yi, di, c in allc if c["snow"] >= 1]
    xmas = [(yi, c["snow"]) for yi, r in enumerate(cells) for c in [r[1]] if c["snow"] >= 1]
    big = max(allc, key=lambda x: x[2]["snow"])
    # varovalke: številke v besedilu so izpeljane, a ob osvežitvi podatkov mora pasti, če trditev ne drži več
    assert abs(mn[2]["tmin"] + 7.3) < 1e-6 and YEARS[mn[0]] == 2024 and DAYS[mn[1]] == 26, mn
    assert abs(mx[2]["tmax"] - 14.2) < 1e-6 and YEARS[mx[0]] == 2023 and DAYS[mx[1]] == 25, mx
    assert [YEARS[i] for i in snow_any] == [2021, 2024, 2025], snow_any
    assert [(YEARS[i], s) for i, s in xmas] == [(2024, 1.0), (2025, 6.0)], xmas
    assert big[2]["snow"] == 6.0 and YEARS[big[0]] == 2025 and DAYS[big[1]] == 25, big

    def facts(yi):
        r = cells[yi]
        out = []
        sn = [(DAYS[i], c["snow"]) for i, c in enumerate(r) if c["snow"] >= 1]
        if sn:
            out.append("Odeja v Gornjem Gradu: " + ", ".join(f"{nf(s, 0)}{NB}cm ({d}. 12.)" for d, s in sn))
        rain = [(c["pr"], i) for i, c in enumerate(r) if c["pr"] >= 5 and c["avg"] > 2]
        if rain:
            p, i = max(rain)
            out.append(f"Dež {nf(p)}{NB}mm ({DAYS[i]}. 12.) pri {nf(r[i]['tmax'])}{NB}°C")
        cp = [(c["pr"], i) for i, c in enumerate(r) if c["pr"] >= 0.2 and c["avg"] <= 2]
        if cp:
            p, i = max(cp)
            out.append(f"Hladne padavine: {nf(p)}{NB}mm ({DAYS[i]}. 12.)")
        lo = min((c["tmin"], i) for i, c in enumerate(r))
        if lo[0] <= -5:
            out.append(f"Najnižja {nf(lo[0])}{NB}°C ({DAYS[lo[1]]}. 12.)")
        hi = max((c["tmax"], i) for i, c in enumerate(r))
        if hi[0] >= 12:
            out.append(f"Najtoplejše: {nf(hi[0])}{NB}°C ({DAYS[hi[1]]}. 12.)")
        if all(c["tmin"] <= 0 for c in r):
            out.append("Ponoči zmrzal vse tri dni")
        if all(c["pr"] < 0.2 for c in r):
            out.append("Brez padavin")
        if not sn:
            out.append("Odeje v Gornjem Gradu ni")
        return out[:2]

    scenes = [{"a": 0.0, "b": T_INTRO, "head": "Bel božič ali dež?",
               "sub": ["Sedem let, 24.–26. 12.:", "temperatura iz Rečice, sneg iz Gornjega Grada."], "kind": "intro"}]
    rowT = []
    for yi, y in enumerate(YEARS):
        a = T_INTRO + T_YEAR * yi
        rowT.append(a)
        f = facts(yi)
        scenes.append({"a": a, "b": a + T_YEAR, "head": str(y), "sub": f, "kind": "year", "yi": yi})
    s1 = [f"Najnižja {DAYS[mn[1]]}. 12. {YEARS[mn[0]]}, najvišja {DAYS[mx[1]]}. 12. {YEARS[mx[0]]}", f"(od {len(YEARS) * len(DAYS)} dni v Rečici)."]
    n_snow = len(snow_any)
    scenes += [
        {"a": T_SUM0, "b": T_SUM0 + T_SUM, "head": f"Od {nf(mn[2]['tmin'])}{NB}°C do {nf(mx[2]['tmax'])}{NB}°C", "sub": s1, "kind": "sum1"},
        {"a": T_SUM0 + T_SUM, "b": T_SUM0 + 2 * T_SUM, "head": f"Odeja ≥{NB}1{NB}cm: {n_snow} od {len(YEARS)} let",
         "sub": ["V Gornjem Gradu vsaj en dan od 24. do 26. 12.:", ", ".join(str(YEARS[i]) for i in snow_any[:-1]) + " in " + str(YEARS[snow_any[-1]]) + "."], "kind": "sum2"},
        {"a": T_SUM0 + 2 * T_SUM, "b": T_SUM0 + 3 * T_SUM, "head": f"Na božični dan: {len(xmas)} od {len(YEARS)} let",
         "sub": ["Odeja 25. 12. v Gornjem Gradu:", f"{nf(big[2]['snow'], 0)}{NB}cm ({YEARS[big[0]]}), {nf(xmas[0][1], 0)}{NB}cm ({YEARS[xmas[0][0]]})."], "kind": "sum3"},
        {"a": T_SUM0 + 3 * T_SUM, "b": TOTAL, "head": "Kakšen božič ste imeli vi?",
         "sub": ["Vzorec sedmih let je majhen,", "to ni napoved."], "kind": "outro"},
    ]
    xm_cells = [[yi, 1] for yi, _ in xmas]
    return {
        "total": TOTAL, "years": YEARS, "days": [[f"{d}. 12.", n] for d, n in zip(DAYS, DAY_NAMES)],
        "cells": cells, "lo": SCALE_LO, "hi": SCALE_HI, "scenes": scenes, "rowT": rowT,
        "sum": {"min": [mn[0], mn[1]], "max": [mx[0], mx[1]], "snow": snow_cells, "xmas": xm_cells, "big": [big[0], big[1]],
                "t": [T_SUM0, T_SUM0 + T_SUM, T_SUM0 + 2 * T_SUM, T_SUM0 + 3 * T_SUM]},
        "stats": {"tmin": mn[2]["tmin"], "tmin_y": YEARS[mn[0]], "tmin_d": DAYS[mn[1]], "tmax": mx[2]["tmax"], "tmax_y": YEARS[mx[0]],
                  "tmax_d": DAYS[mx[1]], "n_snow": n_snow, "n_xmas": len(xmas), "big": big[2]["snow"], "big_y": YEARS[big[0]]},
        "labels": {"foot": "Meritve: IREICA1 (Rečica) · sneg: ARSO Gornji Grad · meteorec.si",
                   "ledT": ["pod 0 °C", "nad 0 °C"], "ledR": "padavine v dežemerju (Rečica)", "ledS": "višina odeje (ARSO, Gornji Grad)"},
        "steps": [
            "Za vsako leto od 2019 do 2025 prikazujem tri dni: sveti večer, božič in Štefanovo. Vsaka kartica kaže razpon temperature v Rečici (od najnižje do najvišje), padavine v dežemerju in višino snežne odeje v Gornjem Gradu.",
            f"Najnižja temperatura je bila {nf(mn[2]['tmin'])}{NB}°C ({DAYS[mn[1]]}. 12. {YEARS[mn[0]]}), najvišja {nf(mx[2]['tmax'])}{NB}°C ({DAYS[mx[1]]}. 12. {YEARS[mx[0]]}).",
            f"Vsaj {nf(1, 0)}{NB}cm odeje je bilo v Gornjem Gradu vsaj en dan od 24. do 26. 12. v {n_snow} od {len(YEARS)} let ({', '.join(str(YEARS[i]) for i in snow_any)}), na božični dan pa v {len(xmas)} ({', '.join(str(YEARS[i]) for i, _ in xmas)}).",
            f"Največ snega je bilo {nf(big[2]['snow'], 0)}{NB}cm, 25. 12. {YEARS[big[0]]}.",
        ],
    }


SVG_CSS = ".bz-t{font-family:Inter,'Helvetica Neue',Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}"

STATIC_SVG = """<svg id="bz-svg" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="__ARIA__" preserveAspectRatio="xMidYMid meet">
<defs>
<linearGradient id="bz-skyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="1700"><stop offset="0" stop-color="#0a1226"/><stop offset=".55" stop-color="#101d3a"/><stop offset="1" stop-color="#162747"/></linearGradient>
<clipPath id="bz-clipc"><rect id="bz-clipr" x="0" y="0" width="10" height="10" rx="14"/></clipPath>
</defs>
<style>__CSS__</style>
<rect x="-10" y="-400" width="1100" height="2200" fill="url(#bz-skyg)"/>
<g id="bz-snow"></g>
<g id="bz-grid" class="bz-t"></g>
<g id="bz-leg" class="bz-t"></g>
<g id="bz-head" class="bz-t"></g>
<g id="bz-top" class="bz-t">
<text x="40" y="92" font-size="28" font-weight="800" fill="#fbbf24" letter-spacing="2.5">BOŽIČ V DOLINI · 2019–2025</text>
<text x="1040" y="92" font-size="28" font-weight="800" fill="#f1f5ff" text-anchor="end" letter-spacing="1">METEOREC</text>
</g>
<g id="bz-foot" class="bz-t"><text x="40" y="1322" font-size="22" fill="#7f93b8">__FOOT__</text>
<rect id="bz-prog" x="0" y="1338" width="0" height="6" fill="#fbbf24"/></g>
</svg>"""

JS = r"""
(function(){
'use strict';
var D=window.BZ_DATA, TOT=D.total, NS='http://www.w3.org/2000/svg';
var svg=document.getElementById('bz-svg');
if(window.BZ_STORY) svg.setAttribute('viewBox','0 -285 1080 1920');
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function $(i){return document.getElementById(i)}
function cl(x,a,b){return x<a?a:x>b?b:x}
function sm(x){x=cl(x,0,1);return x*x*(3-2*x)}
function seg(t,a,b){return sm((t-a)/(b-a))}
function nf(x,d){var s=x.toFixed(d).replace('.',',');return (x<0&&parseFloat(s.replace(',','.'))!==0)?s.replace('-','\u2212'):s}
var NB='\u00a0';

var CX=[160,455,750],CW=285,RY0=392,RH=106,S=10.8,LO=D.lo,HI=D.hi;
function zx(c){return CX[c]+14-LO*S}
/* nebo: snežinke v ozadju (shematsko, naključno) */
var snow=$('bz-snow'),flakes=[],seed=1223;
function rnd(){seed=(seed*1664525+1013904223)%4294967296;return seed/4294967296}
for(var i=0;i<70;i++){flakes.push({x:rnd()*1080,y0:rnd()*1700-300,r:1.2+rnd()*2.6,v:14+rnd()*34,ph:rnd()*6.28,o:.12+rnd()*.28,e:el('circle',{r:1,fill:'#fff'},snow)});}
/* mreža */
var gr=$('bz-grid');
D.days.forEach(function(d,c){
 var h=el('text',{x:CX[c]+CW/2,y:344,'text-anchor':'middle','font-size':30,'font-weight':800,fill:'#f1f5ff'},gr);h.textContent=d[0];
 var h2=el('text',{x:CX[c]+CW/2,y:372,'text-anchor':'middle','font-size':22,fill:'#8da2c9'},gr);h2.textContent=d[1];});
var cellsG=[],rowHi=[],yearT=[];
D.years.forEach(function(y,r){
 var y0=RY0+RH*r;
 rowHi.push(el('rect',{x:30,y:y0-4,width:1020,height:RH,rx:18,fill:'#fff',opacity:0},gr));
 var yt=el('text',{x:40,y:y0+60,'font-size':44,'font-weight':800,fill:'#5b6f98'},gr);yt.textContent=y;yearT.push(yt);
 cellsG.push([]);
 for(var c=0;c<3;c++){
  var cell=D.cells[r][c];
  var fr=el('rect',{x:CX[c],y:y0,width:CW,height:RH-8,rx:14,fill:'#0f1a31',stroke:'#1d2d52','stroke-width':2,opacity:.55},gr);
  var g=el('g',{opacity:0},gr);
  var z=zx(c),xa=z+cell.tmin*S,xb=z+cell.tmax*S,by=y0+9,bh=20;
  var o={neg:null,pos:null};
  if(cell.tmin<0){o.neg=el('rect',{x:xa,y:by,width:Math.max(0,Math.min(0,cell.tmax)*S-cell.tmin*S),height:bh,rx:6,fill:'#a5b4fc'},g);}
  if(cell.tmax>0){o.pos=el('rect',{x:z+Math.max(0,cell.tmin)*S,y:by,width:Math.max(0,(cell.tmax-Math.max(0,cell.tmin))*S),height:bh,rx:6,fill:'#fbbf24'},g);}
  el('line',{x1:z,x2:z,y1:by-6,y2:by+bh+6,stroke:'#cfe0f5','stroke-width':2,'stroke-dasharray':'3 4',opacity:.8},g);
  var tt=el('text',{x:CX[c]+12,y:y0+54,'font-size':22,'font-weight':600,fill:'#cbd7ee'},g);
  tt.textContent=nf(cell.tmin,1)+' … '+nf(cell.tmax,1)+NB+'°C';
  /* padavine */
  var wet=cell.pr>=0.2,pc=wet?'#38bdf8':'#52688f';
  el('path',{d:'M'+(CX[c]+19)+','+(y0+64)+' q-8,11 -8,16 a8,8 0 0 0 16,0 q0,-5 -8,-16z',fill:pc,opacity:wet?1:.6},g);
  var pt=el('text',{x:CX[c]+34,y:y0+81,'font-size':22,'font-weight':wet?700:500,fill:wet?'#bde9ff':'#6f84ab'},g);pt.textContent=nf(cell.pr,1)+NB+'mm';
  /* sneg v Gornjem Gradu */
  var sn=cell.snow>=1,sx=CX[c]+176,sy=y0+72;
  [0,60,120].forEach(function(a){var r=a*Math.PI/180;el('line',{x1:sx-9*Math.cos(r),x2:sx+9*Math.cos(r),y1:sy-9*Math.sin(r),y2:sy+9*Math.sin(r),stroke:sn?'#fff':'#52688f','stroke-width':2.4,'stroke-linecap':'round',opacity:sn?1:.6},g);});
  var st=el('text',{x:CX[c]+194,y:y0+81,'font-size':22,'font-weight':sn?800:500,fill:sn?'#fff':'#6f84ab'},g);st.textContent=nf(cell.snow,0)+NB+'cm';
  /* sloj snega na dnu kartice */
  var sh=sn?Math.min(9,3+cell.snow*1.2):0;
  var layer=el('rect',{x:CX[c]+3,y:y0+RH-8-3-sh,width:CW-6,height:sh,rx:4,fill:'#f4f8ff',opacity:0},g);
  var ring=el('rect',{x:CX[c]-3,y:y0-3,width:CW+6,height:RH-2,rx:17,fill:'none','stroke-width':4,opacity:0},gr);
  cellsG[r].push({g:g,fr:fr,layer:layer,ring:ring,neg:o.neg,pos:o.pos,z:z,cell:cell,sh:sh,sn:sn,
   negW:o.neg?parseFloat(o.neg.getAttribute('width')):0,posW:o.pos?parseFloat(o.pos.getAttribute('width')):0,
   negX:o.neg?parseFloat(o.neg.getAttribute('x')):0,posX:o.pos?parseFloat(o.pos.getAttribute('x')):0});
 }});
/* os temperature pod mrežo */
var axY=RY0+RH*D.years.length+22;
for(var c=0;c<3;c++){[-5,0,5,10,15].forEach(function(v){var x=zx(c)+v*S;
 el('line',{x1:x,x2:x,y1:axY-14,y2:axY-6,stroke:'#5b6f98','stroke-width':2},gr);
 var t=el('text',{x:x,y:axY+12,'text-anchor':'middle','font-size':20,fill:'#8da2c9'},gr);t.textContent=nf(v,0);});}
/* legenda */
var lg=$('bz-leg'),LY=axY+62;
el('rect',{x:40,y:LY-17,width:34,height:18,rx:5,fill:'#a5b4fc'},lg);var l1=el('text',{x:82,y:LY,'font-size':22,fill:'#cbd7ee'},lg);l1.textContent=D.labels.ledT[0];
el('rect',{x:220,y:LY-17,width:34,height:18,rx:5,fill:'#fbbf24'},lg);var l2=el('text',{x:262,y:LY,'font-size':22,fill:'#cbd7ee'},lg);l2.textContent=D.labels.ledT[1];
var l0=el('text',{x:410,y:LY,'font-size':22,fill:'#8da2c9'},lg);l0.textContent='razpon: najnižja do najvišja temperatura dneva';
el('path',{d:'M52,'+(LY+22)+' q-8,11 -8,16 a8,8 0 0 0 16,0 q0,-5 -8,-16z',fill:'#38bdf8'},lg);
var l3=el('text',{x:82,y:LY+46,'font-size':22,fill:'#cbd7ee'},lg);l3.textContent=D.labels.ledR;
[0,60,120].forEach(function(a){var r=a*Math.PI/180;el('line',{x1:600-9*Math.cos(r),x2:600+9*Math.cos(r),y1:LY+36-9*Math.sin(r),y2:LY+36+9*Math.sin(r),stroke:'#fff','stroke-width':2.4,'stroke-linecap':'round'},lg);});
var l4=el('text',{x:620,y:LY+46,'font-size':22,fill:'#cbd7ee'},lg);l4.textContent=D.labels.ledS;
/* naslovi prizorov */
var headG=$('bz-head'),scn=[];
D.scenes.forEach(function(s){var g=el('g',{opacity:0},headG);
 var h=el('text',{x:40,y:170,'font-size':64,'font-weight':800,fill:s.kind==='year'?'#fbbf24':'#f1f5ff'},g);h.textContent=s.head;
 var lines=[];s.sub.forEach(function(l,i){var t=el('text',{x:40,y:222+i*44,'font-size':34,fill:'#dbe6f8'},g);t.textContent=l;lines.push(t);});
 scn.push({a:s.a,b:s.b,g:g,h:h,lines:lines,kind:s.kind});});
function fitTexts(){scn.forEach(function(s){[s.h].concat(s.lines).forEach(function(t){
  var fs=parseFloat(t.getAttribute('font-size'));t.setAttribute('font-size',fs);var w=t.getBBox().width;
  if(w>1000){t.setAttribute('font-size',(fs*1000/w).toFixed(1))}});});}
fitTexts();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){scn.forEach(function(s){s.h.setAttribute('font-size',64);s.lines.forEach(function(t){t.setAttribute('font-size',34)})});fitTexts()});

var RING=[ '#a5b4fc','#fbbf24','#ffffff' ];
function ringSet(list,col,op){list.forEach(function(p){var c=cellsG[p[0]][p[1]];c.ring.setAttribute('stroke',col);c.ring.setAttribute('opacity',op.toFixed(3))})}
function render(t){
 t=cl(t,0,TOT);
 /* snežinke */
 flakes.forEach(function(f){var y=((f.y0+f.v*t)%2000)-300,x=f.x+Math.sin(t*0.7+f.ph)*18;
  f.e.setAttribute('cx',x.toFixed(1));f.e.setAttribute('cy',y.toFixed(1));f.e.setAttribute('r',f.r);f.e.setAttribute('opacity',f.o);});
 var sumOn=seg(t,D.sum.t[0]-0.3,D.sum.t[0]+0.3);
 var phase=t<D.sum.t[0]?0:(t<D.sum.t[1]?1:(t<D.sum.t[2]?2:(t<D.sum.t[3]?3:4)));
 D.years.forEach(function(y,r){
  var t0=D.rowT[r],gr0=seg(t,t0,t0+0.8),tx=seg(t,t0+0.45,t0+1.05),sl=seg(t,t0+1.0,t0+1.6);
  var cur=seg(t,t0,t0+0.3)*(1-seg(t,t0+D.scenes[1].b-D.scenes[1].a-0.2,t0+D.scenes[1].b-D.scenes[1].a));
  rowHi[r].setAttribute('opacity',(cur*.08).toFixed(3));
  yearT[r].setAttribute('fill',tx>0.5?(cur>0.5?'#fbbf24':'#f1f5ff'):'#5b6f98');
  for(var c=0;c<3;c++){var C=cellsG[r][c],cd=C.cell;
   C.g.setAttribute('opacity',(tx>0?1:0).toFixed(2));
   var dim=1;
   if(phase===1){dim=(cd.tmin===D.stats.tmin&&D.years[r]===D.stats.tmin_y&&D.days[c][0]===D.stats.tmin_d+'. 12.')||(D.years[r]===D.stats.tmax_y&&D.days[c][0]===D.stats.tmax_d+'. 12.')?1:.3;}
   else if(phase===2){dim=cd.snow>=1?1:.3}
   else if(phase===3){dim=(c===1&&cd.snow>=1)?1:.3}
   C.g.setAttribute('opacity',(tx*(1-sumOn*(1-dim))).toFixed(3));
   C.fr.setAttribute('opacity',(0.55+0.3*tx*(sumOn?dim:1)).toFixed(3));
   if(C.neg){C.neg.setAttribute('width',(C.negW*gr0).toFixed(1));C.neg.setAttribute('x',(C.z-(C.z-C.negX)*gr0).toFixed(1));}
   if(C.pos){C.pos.setAttribute('width',(C.posW*gr0).toFixed(1));C.pos.setAttribute('x',(C.z+(C.posX-C.z)*gr0).toFixed(1));}
   C.layer.setAttribute('opacity',(C.sn?sl:0).toFixed(3));
   C.layer.setAttribute('transform','translate(0,'+((1-sl)*6).toFixed(1)+')');
  }});
 /* obroči v povzetku */
 var sc=D.scenes,all=[];
 for(var r=0;r<7;r++)for(var c=0;c<3;c++)cellsG[r][c].ring.setAttribute('opacity',0);
 if(phase===1){var o=seg(t,D.sum.t[0]+0.2,D.sum.t[0]+0.8);ringSet([D.sum.min],'#a5b4fc',o);ringSet([D.sum.max],'#fbbf24',o);}
 if(phase===2){ringSet(D.sum.snow,'#ffffff',seg(t,D.sum.t[1]+0.2,D.sum.t[1]+0.8));}
 if(phase===3){ringSet(D.sum.xmas,'#ffffff',seg(t,D.sum.t[2]+0.2,D.sum.t[2]+0.8));}
 /* naslovi */
 scn.forEach(function(s,i){var o=seg(t,s.a,s.a+0.45);if(i<scn.length-1)o*=1-seg(t,s.b-0.4,s.b);s.g.setAttribute('opacity',(i===0&&t<0.45?cl(t/0.45,0,1):o).toFixed(3));});
 $('bz-prog').setAttribute('width',(1080*t/TOT).toFixed(1));
}
window.bzSeek=render;window.jaSeek=render;

if(!window.BZ_STANDALONE){
 var btn=$('bz-play'),scr=$('bz-scrub'),tim=$('bz-time'),fig=$('bz-fig');
 var playing=false,cur=0,last=0,started=false,userPaused=false;
 function pad(n){return (n<10?'0':'')+n}
 function mmss(s){s=Math.floor(s);return Math.floor(s/60)+':'+pad(s%60)}
 function ui(){btn.setAttribute('aria-label',playing?'Premor':(cur>=TOT?'Še enkrat':'Predvajaj'));btn.className=playing?'bz-b is-pause':(cur>=TOT?'bz-b is-again':'bz-b');
  scr.value=String(Math.round(cur*10));tim.textContent=mmss(cur)+' / '+mmss(TOT)}
 function tick(ts){if(!playing)return;cur+=Math.min(0.1,(ts-last)/1000);last=ts;if(cur>=TOT){cur=TOT;playing=false}render(cur);ui();if(playing)requestAnimationFrame(tick)}
 function play(){if(cur>=TOT)cur=0;playing=true;started=true;last=performance.now();ui();requestAnimationFrame(tick)}
 function pause(){playing=false;ui()}
 btn.addEventListener('click',function(){if(playing){userPaused=true;pause()}else{userPaused=false;play()}});
 scr.addEventListener('input',function(){playing=false;started=true;userPaused=true;cur=scr.value/10;render(cur);ui()});
 var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 cur=D.sum.t[3]-0.4;render(cur);ui();fig.hidden=false;
 if('IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(en){
   if(en.isIntersecting){if(!started&&!reduce){cur=0;play()}else if(started&&!userPaused&&!playing&&cur<TOT&&!reduce){play()}}else if(playing){pause()}});},{threshold:0.6}).observe(fig);}
}
})();
"""

CSS_INLINE = (
    ".bz{margin:1.2rem 0 .6rem}.bz[hidden]{display:none}.bz-stage{max-width:540px;margin:0 auto;border-radius:16px;overflow:hidden;border:1px solid rgba(148,163,184,.25);background:#0a1226;line-height:0}"
    ".bz-stage svg{display:block;width:100%;height:auto}"
    ".bz-ctl{max-width:540px;margin:.6rem auto 0;display:flex;align-items:center;gap:.7rem;font-size:.85rem}"
    ".bz-b{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:#fbbf24;color:#0a1226;cursor:pointer;display:grid;place-items:center;padding:0}"
    ".bz-b:focus-visible{outline:3px solid #fff;outline-offset:2px}.bz-b svg{width:20px;height:20px}.bz-b .i-p,.bz-b .i-r{display:none}"
    ".bz-b.is-pause .i-a{display:none}.bz-b.is-pause .i-p{display:block}.bz-b.is-again .i-a{display:none}.bz-b.is-again .i-r{display:block}"
    ".bz-ctl input[type=range]{flex:1;min-width:0;accent-color:#fbbf24;height:44px;margin:0}.bz-time{flex:none;font-variant-numeric:tabular-nums;opacity:.8;font-size:.8rem;min-width:4.6rem;text-align:right}"
    ".bz-steps{max-width:540px;margin:1rem auto 0;padding-left:1.3rem}.bz-steps li{margin:.35rem 0}.bz-cap{max-width:540px;margin:.8rem auto 0;font-size:.85rem;opacity:.85}"
)

ARIA = ("Animirana preglednica božiča v dolini od 2019 do 2025: za vsako leto trije dnevi (24., 25. in 26. decembra) z razponom temperature v Rečici, "
        "padavinami v dežemerju in višino snežne odeje v Gornjem Gradu; povzetek: najnižja −7,3 °C, najvišja 14,2 °C, odeja vsaj 1 cm v treh od sedmih let.")


def _svg(d, css):
    s = STATIC_SVG
    for k, v in {"__ARIA__": ARIA, "__CSS__": css, "__FOOT__": d["labels"]["foot"]}.items():
        s = s.replace(k, v)
    return s


def inline_html(d):
    steps = "".join(f"<li>{x}</li>" for x in d["steps"])
    icons = ('<svg viewBox="0 0 24 24" aria-hidden="true" class="i-a"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-p"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-r"><path d="M12 5V2L7 6l5 4V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z" fill="currentColor"/></svg>')
    return (
        f"<style>{CSS_INLINE}</style>"
        '<figure class="bz" id="bz-fig" hidden aria-label="Animacija: božič v dolini 2019–2025">'
        f'<div class="bz-stage">{_svg(d, SVG_CSS)}</div>'
        f'<div class="bz-ctl"><button type="button" class="bz-b" id="bz-play" aria-label="Predvajaj">{icons}</button>'
        f'<input type="range" id="bz-scrub" min="0" max="{int(d["total"] * 10)}" value="0" step="1" aria-label="Premik po animaciji">'
        '<span class="bz-time" id="bz-time" aria-hidden="true"></span></div>'
        '<figcaption class="bz-cap">Meritve: temperatura in padavine IREICA1 (Rečica ob Savinji), višina odeje ARSO (Gornji Grad, arhiv). '
        'Dežemer je neogrevan, zato so padavine pri ledišču nezanesljive. Snežinke v ozadju so okras. Brez zvoka.</figcaption></figure>'
        f'<ol class="bz-steps">{steps}</ol>'
        f"<script>window.BZ_DATA={json.dumps(d, ensure_ascii=False, separators=(',', ':'))};{JS}</script>"
    )


def standalone_html(d, story=False):
    flag = "window.BZ_STORY=true;" if story else ""
    w, h = (1080, 1920) if story else (1080, 1350)
    return (f'<!doctype html><html lang="sl"><head><meta charset="utf-8"><title>bozic</title><style>html,body{{margin:0;background:#0a1226}}svg{{display:block;width:{w}px;height:{h}px}}</style></head>'
            f"<body>{_svg(d, SVG_CSS)}<script>window.BZ_STANDALONE=true;{flag}window.BZ_DATA={json.dumps(d, ensure_ascii=False)};{JS}</script></body></html>")


def main():
    d = build_data()
    if "--html" in sys.argv:
        out = sys.argv[sys.argv.index("--html") + 1]
        open(out, "w", encoding="utf-8").write(standalone_html(d, "--story" in sys.argv))
        print("✓", out)
        return
    if "--video" in sys.argv:
        tmp = os.environ.get("BZ_TMP", "/tmp")
        os.makedirs(IMG_DIR, exist_ok=True)
        poster = sys.argv[sys.argv.index("--poster") + 1] if "--poster" in sys.argv else None
        for story in (False, True):
            html = os.path.join(tmp, f"bz-{'story' if story else 'feed'}.html")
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
