#!/usr/bin/env python3
"""Animirana razlaga »Zakaj se je zgodilo?« za članek jug-ogrel-dolino-v-eni-uri-1213.

Ena sama animacija (SVG + JS, funkcija render(t)) se uporabi na dva načina:
  * vdelana v članek (`inline_html()`: predvajalnik z gumbom in drsnikom, brez zvoka),
  * posnetek v MP4 za FB/IG (`--video`: Playwright korak za korakom pokliče render(t), ffmpeg sestavi film).

Vse številke (temperature, veter, napovedi) pridejo iz posnetka `data/jug-ogrel-dolino-1213.json`;
besedilo animacije ne vsebuje vtipkanih meritev. To je SHEMATSKA RAZLAGA, ne meritev: višinskih
meritev za danes nimamo, zato to piše na sliki in pod njo.

Uporaba:
  python3 tools/jug_animacija.py --html OUT.html [--story]    samostojna stran za posnetek
  python3 tools/jug_animacija.py --video                      MP4 (feed 1080x1350 in zgodba 1080x1920)
"""
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "jug-ogrel-dolino-1213.json")
SLUG = "jug-ogrel-dolino-v-eni-uri-1213"
IMG_DIR = os.path.join(ROOT, "img", "blog", SLUG)
NB = " "
TOTAL = 40.0


def nf(x, d=1):
    """Število po slovensko: decimalna vejica, pravi minus."""
    s = f"{abs(x):.{d}f}".replace(".", ",")
    return ("–" if x < 0 and float(f"{abs(x):.{d}f}") != 0 else "") + s


def build_data(S):
    """Podatki za animacijo iz posnetka (slovar, kot ga naloži Snap). Z assert-i varuje trditve v besedilu."""
    day = S["now"]["t_local"][:10]
    rows = {int(r["h"][11:13]): r for r in S["hourly"] if r["h"].startswith(day)}
    assert all(h in rows for h in range(0, 15)), "manjkajo urni zapisi 0-14"
    tavg = [rows[h]["tavg"] for h in range(15)]
    wind = [rows[h]["w"] for h in range(15)]
    gust = [rows[h]["g"] for h in range(15)]
    obs_min = min(r["tlo"] for r in rows.values())
    obs_max = max(r["thi"] for r in rows.values())
    min_h = min(rows, key=lambda h: rows[h]["tlo"])
    gmax = max(r["g"] for r in rows.values())
    assert (min_h, round(obs_min, 1)) == (3, -6.7) and round(obs_max, 1) == 6.7, (min_h, obs_min, obs_max)
    assert round(tavg[12], 1) == 0.5 and round(tavg[13], 1) == 6.5 and round(gmax, 1) == 51.5, (tavg[12], tavg[13], gmax)
    assert max(wind[0:12]) < 2.3 and max(wind[12:15]) > 5, wind    # do 12. ure mirno, potem veter
    fc = dict(S["forecast_13"])
    if fc.get("best_match") == fc.get("icon_seamless"):
        fc.pop("best_match")                                       # isti napoved, v članku ena vrstica
    assert len(fc) == 11, len(fc)
    near = sum(1 for v in fc.values() if abs(v["tmax"] - obs_max) <= 1.0)
    assert near == 5, near
    tmins = sorted(v["tmin"] for v in fc.values())
    assert tmins[0] > obs_min + 2.9, tmins                         # nobena ni bila blizu minimuma
    closest = tmins[0]
    jump = tavg[13] - tavg[12]
    assert round(jump, 1) == 6.0, jump
    d = lambda v: f"{nf(v)}{NB}°C"
    dh = lambda v: f"{nf(v).replace('–', '–' + chr(0x2060))}{NB}°C"      # v besedilu članka: pomišljaj se ne loči od števke
    steps = [
        f"Mirna in jasna noč: mrzel zrak je težji od toplega, zato se zbira na dnu doline. Ob 3.00 je bilo {dh(obs_min)}.",
        f"Do poldneva je pri tleh mirno (veter do {nf(max(wind[0:12]))}{NB}km/h), temperatura pa narašča le počasi. Nad dolino lahko medtem piha toplejši južni veter.",
        f"Ob 12.00 jug prodre do tal in izpodrine mrzli zrak: povprečna temperatura se z ene ure na drugo dvigne z {nf(tavg[12])} na {dh(tavg[13])}, sunki vetra pa dosežejo {nf(gmax)}{NB}km/h.",
        f"Vrh dnevne temperature je pravilno napovedalo {near} od 11 virov, tako mrzle noči pa ni napovedal nobeden.",
    ]
    scenes = [
        {"a": 0.0, "b": 6.5, "head": "Mrzla, mirna noč",
         "sub": [f"Ob 3.00 je bilo na Rečici {d(obs_min)}.", "Veter skoraj ni pihal."]},
        {"a": 6.5, "b": 13.0, "head": "Hladen zrak je težji",
         "sub": ["Zato se useda na dno doline,", "kot voda v skledo."]},
        {"a": 13.0, "b": 20.0, "head": "Do poldneva se nič ne zgane",
         "sub": ["Pri tleh je mirno, nad dolino pa", "lahko piha toplejši južni veter."]},
        {"a": 20.0, "b": 28.0, "head": "Ob 12.00 zapiha jug",
         "sub": ["Veter izpodrine mrzli zrak z dna doline.", f"Povprečna temperatura ure: z {nf(tavg[12])} na {d(tavg[13])}."]},
        {"a": 28.0, "b": 34.5, "head": "Modeli so zgrešili noč",
         "sub": ["Vrh dnevne temperature je pravilno", f"napovedalo {near} od 11 virov, tako mrzle", "noči pa ni napovedal nobeden."]},
        {"a": 34.5, "b": TOTAL, "head": "Na kratko", "sub": []},
    ]
    summary = [
        ["Mrzla noč", ["Mrzel zrak se useda na dno doline."]],
        ["Jug nad dolino", ["Toplejši veter piha više, pri tleh pa je mirno."]],
        ["Jug prodre do tal", ["Izpodrine mrzli zrak.", f"Temperatura se v eni uri dvigne za {nf(jump)}{NB}°C."]],
    ]
    return {
        "total": TOTAL, "tavg": tavg, "wind": wind, "gust": gust,
        "obsMin": obs_min, "forecast": tmins, "closest": closest,
        "scenes": scenes, "summary": summary,
        "labels": {"cold": "hladen zrak", "warm": "toplejši zrak", "calm": "pri tleh: mirno", "south": "JUG",
                   "station": "IREICA1", "measured": f"izmerjeno {d(obs_min)}", "closest": f"najbližja napoved: {d(closest)}",
                   "legend": "napoved najnižje temperature, 11 virov",
                   "cause": ["Verjeten razlog: modeli računajo na mreži točk,", "zato ozke kotanje z mrzlim zrakom težko zaznajo."],
                   "foot": "Shematski prikaz razlage, ne meritev · postaja IREICA1 · meteorec.si",
                   "note": "To je naša razlaga. Višinskih meritev za danes nimamo.",
                   "clock": "ura", "avg": "povprečje ure", "wind": "veter", "gustl": "sunki"},
        "steps": steps,
    }


SVG_CSS = (
    ".ja-t{font-family:Inter,'Helvetica Neue',Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}"
)

STATIC_SVG = """<svg id="ja-svg" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="__ARIA__" preserveAspectRatio="xMidYMid meet">
<defs>
<linearGradient id="ja-skyg" gradientUnits="userSpaceOnUse" x1="0" y1="-400" x2="0" y2="1040"><stop id="ja-sky0" offset="0" stop-color="#060b19"/><stop id="ja-sky1" offset="1" stop-color="#17254a"/></linearGradient>
<linearGradient id="ja-poolg" gradientUnits="userSpaceOnUse" x1="0" y1="690" x2="0" y2="935"><stop offset="0" stop-color="#6aa8ff" stop-opacity=".55"/><stop offset="1" stop-color="#2147c9" stop-opacity=".82"/></linearGradient>
<linearGradient id="ja-warmg" gradientUnits="userSpaceOnUse" x1="0" y1="250" x2="0" y2="1040"><stop offset="0" stop-color="#ff9a3c" stop-opacity="0"/><stop offset=".5" stop-color="#ff9a3c" stop-opacity=".2"/><stop offset="1" stop-color="#ff9a3c" stop-opacity=".12"/></linearGradient>
<marker id="ja-ah" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.2" markerHeight="3.2" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#ffa24d"/></marker>
</defs>
<style>__CSS__</style>
<rect id="ja-sky" x="-10" y="-400" width="1100" height="1440" fill="url(#ja-skyg)"/>
<g id="ja-stars"></g>
<rect id="ja-warm" x="-10" y="-400" width="1100" height="1440" fill="url(#ja-warmg)" opacity="0"/>
<path id="ja-pool" d="" fill="url(#ja-poolg)"/>
<path id="ja-poolline" d="" fill="none" stroke="#bcd8ff" stroke-opacity=".7" stroke-width="3"/>
<g id="ja-parts"></g>
<path id="ja-ground" d="M0,560 C150,540 260,700 360,860 C400,915 440,935 540,935 C640,935 680,915 720,860 C820,700 930,520 1080,500 L1080,1700 L0,1700 Z" fill="#0d1424" stroke="#26385c" stroke-width="3"/>
<g id="ja-scenery"></g>
<g id="ja-arrows" fill="none" stroke="#ffa24d" stroke-width="9" stroke-linecap="round" stroke-dasharray="46 30" marker-end="url(#ja-ah)"></g>
<g id="ja-labels" class="ja-t" font-size="30" font-weight="700" style="paint-order:stroke;stroke:#0b1220;stroke-width:6px;stroke-linejoin:round">
<text id="ja-l-cold" x="540" y="800" text-anchor="middle" fill="#cfe3ff" opacity="0">__COLD__</text>
<text id="ja-l-calm" x="540" y="846" text-anchor="middle" fill="#9fc4ff" font-size="26" font-weight="500" opacity="0">__CALM__</text>
<text id="ja-l-warm" x="540" y="610" text-anchor="middle" fill="#ffc78a" opacity="0">__WARM__</text>
<text id="ja-l-south" x="44" y="362" fill="#ffb066" opacity="0">__SOUTH__</text>
<text x="540" y="985" text-anchor="middle" fill="#8aa0c8" font-size="24" font-weight="600" style="stroke:none">__STATION__</text>
</g>
<g id="ja-hud" class="ja-t" opacity="0">
<rect x="40" y="1060" width="1000" height="230" rx="26" fill="#0f1a31" stroke="#25365a" stroke-width="2"/>
<text x="76" y="1108" font-size="25" fill="#8da2c9">__CLOCKL__</text>
<text id="ja-clock" x="76" y="1180" font-size="68" font-weight="800" fill="#f1f5ff">03.00</text>
<text x="540" y="1108" font-size="25" fill="#8da2c9" text-anchor="middle">__AVGL__</text>
<text id="ja-temp" x="540" y="1186" font-size="96" font-weight="800" text-anchor="middle" fill="#8ab4ff">0</text>
<text x="1004" y="1108" font-size="25" fill="#8da2c9" text-anchor="end">__WINDL__</text>
<text id="ja-wind" x="1004" y="1160" font-size="46" font-weight="800" text-anchor="end" fill="#f1f5ff">0</text>
<text id="ja-gust" x="1004" y="1196" font-size="26" text-anchor="end" fill="#9fb2d6">0</text>
<line x1="76" x2="1004" y1="1250" y2="1250" stroke="#25365a" stroke-width="2" stroke-dasharray="3 7"/>
<path id="ja-spark" d="" fill="none" stroke="#8ab4ff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>
<circle id="ja-sparkdot" r="9" cx="76" cy="1250" fill="#fff"/>
</g>
<rect id="ja-dark" x="-10" y="-400" width="1100" height="2100" fill="#0b1220" opacity="0"/>
<g id="ja-chart" class="ja-t" opacity="0"></g>
<g id="ja-sum" class="ja-t" opacity="0"></g>
<g id="ja-head" class="ja-t">
<text x="40" y="92" font-size="28" font-weight="800" fill="#fb923c" letter-spacing="2.5">ZAKAJ SE JE TO ZGODILO?</text>
<text x="1040" y="92" font-size="28" font-weight="800" fill="#f1f5ff" text-anchor="end" letter-spacing="1">METEOREC</text>
</g>
<g id="ja-foot" class="ja-t"><text x="40" y="1322" font-size="22" fill="#7f93b8">__FOOT__</text>
<rect id="ja-prog" x="0" y="1338" width="0" height="6" fill="#fb923c"/></g>
</svg>"""


JS = r"""
(function(){
'use strict';
var D=window.JA_DATA, TOT=D.total, NS='http://www.w3.org/2000/svg';
var svg=document.getElementById('ja-svg');
if(window.JA_STORY) svg.setAttribute('viewBox','0 -285 1080 1920');
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function $(i){return document.getElementById(i)}
function cl(x,a,b){return x<a?a:x>b?b:x}
function sm(x){x=cl(x,0,1);return x*x*(3-2*x)}
function seg(t,a,b){return sm((t-a)/(b-a))}
function lerp(a,b,x){return a+(b-a)*x}
function fmt(v,d){var a=Math.abs(v).toFixed(d);return ((v<0&&parseFloat(a)!==0)?'\u2013':'')+a.replace('.',',')}
function hex(c){return [parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)]}
function mix(a,b,x){a=hex(a);b=hex(b);return 'rgb('+Math.round(lerp(a[0],b[0],x))+','+Math.round(lerp(a[1],b[1],x))+','+Math.round(lerp(a[2],b[2],x))+')'}
function rng(s){return function(){s|=0;s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}

/* tla: ista Bezierova krivulja kot v SVG poti */
var SEG=[[0,560,150,540,260,700,360,860],[360,860,400,915,440,935,540,935],[540,935,640,935,680,915,720,860],[720,860,820,700,930,520,1080,500]];
var gyT=new Float32Array(1081);
(function(){var px=[],py=[];SEG.forEach(function(s){for(var i=0;i<=120;i++){var u=i/120,v=1-u;
 px.push(v*v*v*s[0]+3*v*v*u*s[2]+3*v*u*u*s[4]+u*u*u*s[6]);py.push(v*v*v*s[1]+3*v*v*u*s[3]+3*v*u*u*s[5]+u*u*u*s[7]);}});
 var j=0;for(var x=0;x<=1080;x++){while(j<px.length-2&&px[j+1]<x)j++;var dx=px[j+1]-px[j];var f=dx>0?(x-px[j])/dx:0;gyT[x]=py[j]+(py[j+1]-py[j])*cl(f,0,1);}})();
function gy(x){return gyT[cl(Math.round(x),0,1080)]}

var LV0=690, FLOOR=935;
var R=rng(20261213);

/* zvezde */
var starsG=$('ja-stars'),stars=[];
for(var i=0;i<42;i++){var sx=R()*1080,sy=330+R()*300;if(sy>gy(sx)-30){sy=330+R()*120}
 stars.push({e:el('circle',{cx:sx.toFixed(1),cy:sy.toFixed(1),r:(1.2+R()*1.6).toFixed(1),fill:'#dbe7ff'},starsG),ph:R()*6.28});}

/* okolica */
var sc=$('ja-scenery');
[[70],[130],[196],[262],[320],[836],[896],[960],[1024],[1060]].forEach(function(a){var x=a[0],y=gy(x)+6,hh=44+((x*7)%24);
 el('path',{d:'M'+(x-15)+','+y+' L'+x+','+(y-hh)+' L'+(x+15)+','+y+' Z',fill:'#101a2d'},sc);});
[[455,0],[502,1],[596,0],[650,1]].forEach(function(a){var x=a[0],y=FLOOR+2;
 el('rect',{x:x-17,y:y-24,width:34,height:24,fill:'#16233a'},sc);el('path',{d:'M'+(x-22)+','+(y-24)+' L'+x+','+(y-44)+' L'+(x+22)+','+(y-24)+' Z',fill:'#1d2c47'},sc);
 if(a[1])el('rect',{x:x-5,y:y-17,width:9,height:9,fill:'#ffcf7a',opacity:'.0'},sc);});
el('rect',{x:539,y:FLOOR-36,width:3,height:38,fill:'#9fb2d6'},sc);
el('rect',{x:529,y:FLOOR-44,width:23,height:11,rx:2,fill:'#fb923c'},sc);

/* delci */
var partG=$('ja-parts'),cold=[],warm=[];
var tries=0;
while(cold.length<58&&tries++<4000){var hx=250+R()*580,hy=LV0+14+R()*(FLOOR-LV0-26),lim=gy(hx)-10;
 if(hy>lim)continue;cold.push({hx:hx,hy:hy,sy:hy-(160+R()*340),t0:0.15+R()*2.4,r:3.6+R()*3.4,ph:R()*6.28,e:el('circle',{r:3,fill:'#7db3ff',opacity:0},partG)});}
tries=0;
while(warm.length<44&&tries++<4000){var wx=R()*1080,wy=350+R()*300;if(wy>gy(wx)-16)continue;
 warm.push({hx:wx,hy:wy,r:3+R()*3,ph:R()*6.28,e:el('circle',{r:3,fill:'#ffb066',opacity:0},partG)});}
function wOff(t){var a=12,b=14,T=b-a,I=0;if(t>=b)I=T*0.5+(t-b);else if(t>a){var u=(t-a)/T;I=T*(u*u*u-u*u*u*u/2);}return 8*t+60*I}

/* puščice */
var arrG=$('ja-arrows'),arr=[];
[[380,720],[428,790],[476,860]].forEach(function(p){arr.push({hi:p[0],lo:p[1],e:el('path',{d:''},arrG)});});

/* graf napovedi (prizor 5) */
var chart=$('ja-chart');
function cx(T){return 90+(T+8)/10*900}
var CY0=470,CY1=790;
for(var tk=-8;tk<=2;tk+=2){el('line',{x1:cx(tk),x2:cx(tk),y1:CY0+30,y2:CY1,stroke:'#1d2c47','stroke-width':2},chart);
 var tx=el('text',{x:cx(tk),y:CY1+42,'font-size':26,fill:'#8da2c9','text-anchor':'middle'},chart);tx.textContent=fmt(tk,0);}
var tu=el('text',{x:540,y:CY1+80,'font-size':24,fill:'#6f84ab','text-anchor':'middle'},chart);tu.textContent='°C';
var mL=el('line',{x1:cx(D.obsMin),x2:cx(D.obsMin),y1:CY0+30,y2:CY1,stroke:'#fff','stroke-width':5},chart);
var mT=el('text',{x:cx(D.obsMin)-6,y:CY0+10,'font-size':32,'font-weight':800,fill:'#fff','text-anchor':'start'},chart);mT.textContent=D.labels.measured;
var fd=[];
D.forecast.forEach(function(v,i){var y=CY0+62+i*23;
 var ln=el('line',{x1:cx(D.obsMin),x2:cx(D.obsMin),y1:y,y2:y,stroke:'#5b6f98','stroke-width':3},chart);
 var dt=el('circle',{cx:cx(D.obsMin),cy:y,r:8.5,fill:'#fb923c',opacity:0},chart);fd.push({v:v,ln:ln,dt:dt,t:29.2+i*0.27});});
var cLab=el('text',{x:cx(D.forecast[0])+22,y:CY0+62+6,'font-size':27,'font-weight':700,fill:'#ffcf9a',opacity:0},chart);cLab.textContent=D.labels.closest;
var leg=el('text',{x:540,y:CY1+128,'font-size':26,fill:'#fb923c','text-anchor':'middle'},chart);leg.textContent='● '+D.labels.legend;
var cause=el('text',{x:540,y:CY1+190,'font-size':30,fill:'#a9bbdc','text-anchor':'middle',opacity:0},chart);
D.labels.cause.forEach(function(s,i){var ts=el('tspan',{x:540,dy:i?42:0},cause);ts.textContent=s;});

/* povzetek (prizor 6) */
var sumG=$('ja-sum'),sumI=[];
D.summary.forEach(function(s,i){var y=430+i*200,g=el('g',{opacity:0},sumG);
 el('circle',{cx:100,cy:y,r:42,fill:'#fb923c'},g);var n=el('text',{x:100,y:y+17,'font-size':50,'font-weight':800,fill:'#0b1220','text-anchor':'middle'},g);n.textContent=String(i+1);
 var a=el('text',{x:170,y:y-4,'font-size':48,'font-weight':800,fill:'#f1f5ff'},g);a.textContent=s[0];
 s[1].forEach(function(l,k){var b=el('text',{x:170,y:y+44+k*40,'font-size':32,fill:'#a9bbdc'},g);b.textContent=l;});sumI.push({g:g,t:35.0+i*0.9});});
var note=el('text',{x:540,y:1080,'font-size':28,fill:'#8da2c9','text-anchor':'middle',opacity:0},sumG);note.textContent=D.labels.note;

/* naslovi prizorov */
var headG=$('ja-head'),scn=[];
D.scenes.forEach(function(s){var g=el('g',{opacity:0},headG);
 var h=el('text',{x:40,y:170,'font-size':64,'font-weight':800,fill:'#f1f5ff'},g);h.textContent=s.head;
 s.sub.forEach(function(l,i){var t=el('text',{x:40,y:232+i*50,'font-size':40,fill:'#cbd7ee'},g);t.textContent=l;});
 scn.push({a:s.a,b:s.b,g:g});});

/* ura in meritve */
function hour(t){if(t<13)return 3;if(t<20)return 3+9*(t-13)/7;if(t<23.5)return 12+(t-20)/3.5;if(t<28)return 13+(t-23.5)/4.5;return 14}
function lin(A,h){var i=Math.floor(h),f=h-i;if(i>=A.length-1)return A[A.length-1];return lerp(A[i],A[i+1],f)}
function tempAt(h){if(h>=12&&h<13)return lerp(D.tavg[12],D.tavg[13],sm((h-12.35)/0.45));return lin(D.tavg,h)}
function tcol(T){return T<=0?mix('#7cb0ff','#e8f1ff',cl((T+7)/7,0,1)):mix('#e8f1ff','#ffa24d',cl(T/6.5,0,1))}
function pad(n){return (n<10?'0':'')+n}

var cold0='#7db3ff',warm0='#ffb066';
function render(t){
 t=cl(t,0,TOT);var h=hour(t),L=seg(h,7,10);
 /* nebo, zvezde */
 $('ja-sky0').setAttribute('stop-color',mix('#060b19','#1f3a63',L));$('ja-sky1').setAttribute('stop-color',mix('#17254a','#6a8db8',L));
 stars.forEach(function(s){s.e.setAttribute('opacity',((1-L)*(0.55+0.45*Math.sin(t*1.7+s.ph))).toFixed(3))});
 $('ja-warm').setAttribute('opacity',seg(t,5.2,7.2).toFixed(3));
 /* mlaka mrzlega zraka */
 var lvl=lerp(990,LV0,seg(t,0.4,5.8)),front=lerp(-300,1400,seg(t,20.2,23.8));
 var d='M0,1700 ',pl='';
 for(var x=0;x<=1080;x+=15){var s=sm((front-x)/260),y=lerp(lvl,1010,s)+Math.sin(x*0.02+t*1.5)*5*(1-s);
  d+='L'+x+','+y.toFixed(1)+' ';pl+=(x?'L':'M')+x+','+y.toFixed(1)+' ';}
 $('ja-pool').setAttribute('d',d+'L1080,1700 Z');
 var plo=cl(seg(t,0.6,2)*(1-seg(t,23.5,24.5)),0,1);$('ja-poolline').setAttribute('d',pl);$('ja-poolline').setAttribute('opacity',plo.toFixed(3));
 /* delci */
 var fallEnd=5.8;
 cold.forEach(function(p){var f=seg(t,p.t0,p.t0+3.2),yy=lerp(p.sy,p.hy,1-Math.pow(1-f,2)),xx=p.hx;
  xx+=3*Math.sin(t*0.9+p.ph);yy+=2.2*Math.cos(t*0.7+p.ph);
  var sw=sm((front-p.hx)/320);
  if(sw>0){var A=16*sw*(1-seg(t,26,28));xx+=120*sw+A*Math.sin(t*3.1+p.ph);yy+=-50*sw*(0.5+0.5*Math.sin(p.ph))+A*Math.cos(t*2.7+p.ph);}
  var a=cl((t-p.t0)/0.6,0,1)*0.9;if(yy>gy(xx)-3)a=0;
  p.e.setAttribute('cx',xx.toFixed(1));p.e.setAttribute('cy',yy.toFixed(1));p.e.setAttribute('r',p.r.toFixed(1));
  p.e.setAttribute('fill',mix(cold0,warm0,sw));p.e.setAttribute('opacity',a.toFixed(2));});
 var wo=wOff(t),wa=seg(t,4.5,7)*0.75;
 warm.forEach(function(p){var xx=(((p.hx+wo)%1080)+1080)%1080,yy=p.hy+6*Math.sin(t*0.8+p.ph);
  p.e.setAttribute('cx',xx.toFixed(1));p.e.setAttribute('cy',yy.toFixed(1));p.e.setAttribute('r',p.r.toFixed(1));p.e.setAttribute('opacity',(yy>gy(xx)-4?0:wa).toFixed(2));});
 /* puščice (jug) */
 var aA=seg(t,12.6,14)*(1-seg(t,27.4,28.4)),dd=seg(t,19.4,21.2);
 arr.forEach(function(a,k){var pts='';for(var x=30;x<=1010;x+=10){var b=Math.exp(-Math.pow((x-560)/260,2)),y=a.hi+(a.lo-a.hi)*dd*b;pts+=(x===30?'M':'L')+x+','+y.toFixed(1)+' ';}
  a.e.setAttribute('d',pts);a.e.setAttribute('stroke-dashoffset',(-(t*170+k*23)).toFixed(1));a.e.setAttribute('opacity',aA.toFixed(3));});
 /* oznake */
 var fo=1-seg(t,20.2,21.4);
 $('ja-l-cold').setAttribute('opacity',(seg(t,3.2,4.4)*fo*(1-seg(t,27.5,28.2))).toFixed(3));
 $('ja-l-calm').setAttribute('opacity',(seg(t,13.3,14.4)*fo).toFixed(3));
 $('ja-l-warm').setAttribute('opacity',(seg(t,5.6,6.8)*(1-seg(t,27.5,28.2))).toFixed(3));
 $('ja-l-south').setAttribute('opacity',aA.toFixed(3));
 /* HUD */
 var ho=seg(t,0.3,1.2)*(1-seg(t,27.8,28.5));$('ja-hud').setAttribute('opacity',ho.toFixed(3));
 var T=tempAt(h),hh=Math.floor(h),mm=Math.floor((h-hh)*60);
 $('ja-clock').textContent=pad(hh)+'.'+pad(mm);
 var te=$('ja-temp');te.textContent=fmt(T,1)+' °C';te.setAttribute('fill',tcol(T));
 $('ja-wind').textContent=fmt(lin(D.wind,h),1)+' km/h';$('ja-gust').textContent=D.labels.gustl+' '+fmt(lin(D.gust,h),1);
 var sp='',N=Math.max(1,Math.round(h/0.1)),ex=76,ey=1250;
 for(var i=0;i<=N;i++){var hv=Math.min(h,i*0.1),X=76+hv/14*928,Y=1272-(tempAt(hv)+7)/15*50;sp+=(i?'L':'M')+X.toFixed(1)+','+Y.toFixed(1)+' ';ex=X;ey=Y;}
 $('ja-spark').setAttribute('d',sp);$('ja-spark').setAttribute('stroke',tcol(T));$('ja-sparkdot').setAttribute('cx',ex.toFixed(1));$('ja-sparkdot').setAttribute('cy',ey.toFixed(1));
 /* naslovi */
 scn.forEach(function(s,i){var o=seg(t,s.a,s.a+0.5);if(i<scn.length-1)o*=1-seg(t,s.b-0.5,s.b);s.g.setAttribute('opacity',(i===0?(t<s.a+0.5?cl(t/0.5,0,1):o):o).toFixed(3));});
 /* temni prizor: graf in povzetek */
 $('ja-dark').setAttribute('opacity',(0.95*seg(t,28,28.7)).toFixed(3));
 var co=seg(t,28.4,29.1)*(1-seg(t,34,34.5));chart.setAttribute('opacity',co.toFixed(3));
 fd.forEach(function(f){var u=seg(t,f.t,f.t+0.55),X=lerp(cx(D.obsMin),cx(f.v),u);
  f.ln.setAttribute('x2',X.toFixed(1));f.dt.setAttribute('cx',X.toFixed(1));f.dt.setAttribute('opacity',cl(u*3,0,1).toFixed(2));});
 cLab.setAttribute('opacity',seg(t,32.5,33.2).toFixed(3));cause.setAttribute('opacity',seg(t,33,33.8).toFixed(3));
 sumG.setAttribute('opacity',seg(t,34.6,35.2).toFixed(3));
 sumI.forEach(function(s){s.g.setAttribute('opacity',seg(t,s.t,s.t+0.6).toFixed(3));});
 note.setAttribute('opacity',seg(t,38,38.8).toFixed(3));
 $('ja-prog').setAttribute('width',(1080*t/TOT).toFixed(1));
}
window.jaSeek=render;

if(!window.JA_STANDALONE){
 var btn=$('ja-play'),scr=$('ja-scrub'),tim=$('ja-time'),fig=$('ja-fig');
 var playing=false,cur=0,last=0,started=false,userPaused=false;
 function mmss(s){s=Math.floor(s);return Math.floor(s/60)+':'+pad(s%60)}
 function ui(){btn.setAttribute('aria-label',playing?'Premor':(cur>=TOT?'Še enkrat':'Predvajaj'));btn.className=playing?'ja-b is-pause':(cur>=TOT?'ja-b is-again':'ja-b');
  scr.value=String(Math.round(cur*10));tim.textContent=mmss(cur)+' / '+mmss(TOT)}
 function tick(ts){if(!playing)return;cur+=Math.min(0.1,(ts-last)/1000);last=ts;if(cur>=TOT){cur=TOT;playing=false}render(cur);ui();if(playing)requestAnimationFrame(tick)}
 function play(){if(cur>=TOT)cur=0;playing=true;started=true;last=performance.now();ui();requestAnimationFrame(tick)}
 function pause(){playing=false;ui()}
 btn.addEventListener('click',function(){if(playing){userPaused=true;pause()}else{userPaused=false;play()}});
 scr.addEventListener('input',function(){playing=false;started=true;userPaused=true;cur=scr.value/10;render(cur);ui()});
 var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 cur=22.8;render(cur);ui();fig.hidden=false;
 if('IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(e){
   if(e.isIntersecting){if(!started&&!reduce){cur=0;play()}else if(started&&!userPaused&&!playing&&cur<TOT&&!reduce){play()}}else if(playing){pause()}});},{threshold:0.6}).observe(fig);}
}
})();
"""

CSS_INLINE = (
    ".ja{margin:1.2rem 0 .6rem}.ja[hidden]{display:none}.ja-stage{max-width:540px;margin:0 auto;border-radius:16px;overflow:hidden;border:1px solid rgba(148,163,184,.25);background:#0b1220;line-height:0}"
    ".ja-stage svg{display:block;width:100%;height:auto}"
    ".ja-ctl{max-width:540px;margin:.6rem auto 0;display:flex;align-items:center;gap:.7rem;font-size:.85rem}"
    ".ja-b{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:#fb923c;color:#0b1220;cursor:pointer;display:grid;place-items:center;padding:0}"
    ".ja-b:focus-visible{outline:3px solid #fff;outline-offset:2px}.ja-b svg{width:20px;height:20px}.ja-b .i-p,.ja-b .i-r{display:none}"
    ".ja-b.is-pause .i-a{display:none}.ja-b.is-pause .i-p{display:block}.ja-b.is-again .i-a{display:none}.ja-b.is-again .i-r{display:block}"
    ".ja-ctl input[type=range]{flex:1;min-width:0;accent-color:#fb923c;height:44px;margin:0}.ja-time{flex:none;font-variant-numeric:tabular-nums;opacity:.8;font-size:.8rem;min-width:4.6rem;text-align:right}"
    ".ja-steps{max-width:540px;margin:1rem auto 0;padding-left:1.3rem}.ja-steps li{margin:.35rem 0}.ja-cap{max-width:540px;margin:.8rem auto 0;font-size:.85rem;opacity:.85}"
)


def _svg(d, css):
    s = STATIC_SVG
    for k, v in {"__ARIA__": "Animirana shema v šestih korakih: mrzla mirna noč, hladen zrak se useda v dolino, do poldneva se nič ne zgane, opoldne zapiha jug in izpodrine mrzli zrak, modeli so zgrešili noč, povzetek.",
                 "__CSS__": css, "__COLD__": d["labels"]["cold"], "__CALM__": d["labels"]["calm"], "__WARM__": d["labels"]["warm"],
                 "__SOUTH__": d["labels"]["south"], "__STATION__": d["labels"]["station"], "__CLOCKL__": d["labels"]["clock"],
                 "__AVGL__": d["labels"]["avg"], "__WINDL__": d["labels"]["wind"], "__FOOT__": d["labels"]["foot"]}.items():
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
        '<figure class="ja" id="ja-fig" hidden aria-label="Animirana razlaga: zakaj se je dolina tako hitro ogrela">'
        f'<div class="ja-stage">{_svg(d, SVG_CSS)}</div>'
        f'<div class="ja-ctl"><button type="button" class="ja-b" id="ja-play" aria-label="Predvajaj">{icons}</button>'
        f'<input type="range" id="ja-scrub" min="0" max="{int(d["total"] * 10)}" value="0" step="1" aria-label="Premik po animaciji">'
        '<span class="ja-time" id="ja-time" aria-hidden="true"></span></div>'
        '<figcaption class="ja-cap">Shematski prikaz moje razlage, ne meritev. Temperature in povprečna hitrost vetra v prikazu so urna povprečja postaje IREICA1; '
        'sunki vetra so izmerjene najvišje vrednosti. Višinskih meritev za danes nimamo. Brez zvoka.</figcaption></figure>'
        f'<ol class="ja-steps">{steps}</ol>'
        f"<script>window.JA_DATA={json.dumps(d, ensure_ascii=False, separators=(',', ':'))};{JS}</script>"
    )


def standalone_html(d, story=False):
    flag = "window.JA_STORY=true;" if story else ""
    w, h = (1080, 1920) if story else (1080, 1350)
    return (f'<!doctype html><html lang="sl"><head><meta charset="utf-8"><title>jug</title><style>html,body{{margin:0;background:#0b1220}}svg{{display:block;width:{w}px;height:{h}px}}</style></head>'
            f"<body>{_svg(d, SVG_CSS)}<script>window.JA_STANDALONE=true;{flag}window.JA_DATA={json.dumps(d, ensure_ascii=False)};{JS}</script></body></html>")


def load():
    return build_data(json.load(open(DATA, encoding="utf-8")))


def main():
    d = load()
    if "--html" in sys.argv:
        out = sys.argv[sys.argv.index("--html") + 1]
        open(out, "w", encoding="utf-8").write(standalone_html(d, "--story" in sys.argv))
        print("✓", out)
        return
    if "--video" in sys.argv:
        tmp = os.environ.get("JA_TMP", "/tmp")
        os.makedirs(IMG_DIR, exist_ok=True)
        for story in (False, True):
            html = os.path.join(tmp, f"ja-{'story' if story else 'feed'}.html")
            open(html, "w", encoding="utf-8").write(standalone_html(d, story))
            out = os.path.join(IMG_DIR, "razlaga-zgodba.mp4" if story else "razlaga.mp4")
            subprocess.run(["node", os.path.join(ROOT, "tools", "render_jug_animacija.mjs"), html, out, "1080", "1920" if story else "1350", str(d["total"])], check=True)
            print("✓", os.path.relpath(out, ROOT), round(os.path.getsize(out) / 1024), "kB")
        return
    print(__doc__)


if __name__ == "__main__":
    main()
