#!/usr/bin/env python3
"""
tools/generate_sneg_vikend_post.py -- veter in sneg do nedelje (31. 12. 2026, posodobljeno 1. 1. 2027), z animacijo.

Ročno napisan članek. Številke iz modelov so iz posnetka data/sneg-vikend-0101.json (tools/sneg_vikend_data.py + sunki vetra in opozorilo ARSO).
RAZPONI (ocena po krajih) so avtorjeva presoja iz tega posnetka, ne izračun; assert-i zahtevajo, da se ujemajo
z modeli. Če se napoved obrne, generator pade in je treba članek prenoviti.

Usage:
    python3 tools/sneg_vikend_data.py
    python3 tools/generate_sneg_vikend_post.py [--wire] [--force]
"""
import datetime
import json
import math
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE, num, fig  # noqa: E402
from sneg_nizine_data import q  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "sneg-vikend-0101.json")
SLUG = "koliko-snega-do-nedelje-1231"
NB = "\u00a0"
LINK = 'style="color:var(--blue)"'

# kraj -> (kratko ime za animacijo, spodnja meja, ocena sredine, zgornja meja) v cm
RAZPONI = {
    "Rečica ob Savinji": (["Rečica"], 0, 6, 15),
    "Gornji Grad": (["Gornji Grad"], 0, 7, 15),
    "Luče": (["Luče"], 5, 11, 20),
    "Solčava": (["Solčava"], 5, 15, 25),
    "Logarska dolina": (["Logarska", "dolina"], 10, 20, 35),
    "Golte": (["Golte"], 30, 45, 60),
    "Raduha": (["Raduha"], 40, 65, 100),
}
VETER_OD, VETER_DO = 35, 50  # ure od začetka serije: pet. 1. 1. ob 21h -- sob. 2. 1. ob 12h (opozorilo ARSO)
ANIM = ["Rečica ob Savinji", "Luče", "Solčava", "Logarska dolina", "Golte", "Raduha"]


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def rng(n):
    _, lo, _, hi = RAZPONI[n]
    return f"{lo}–{hi}{NB}cm"


class Snap:
    def __init__(self):
        self.d = d = json.load(open(DATA, encoding="utf-8"))
        self.alt = {p[0]: p[3] for p in d["places"]}
        self.n = len(next(iter(d["det"].values()))["places"]["Golte"]["cm"])
        assert d["start"] == "2026-12-31T10:00" and self.n == 86, (d["start"], self.n)
        assert len(d["det"]) >= 6 and len(d["wind"]) >= 6 and d["arso"]["wind"]["level"] == "orange" and sum(len(e["places"]["Golte"]) for e in d["ens"].values()) == 143
        for name, (_, lo, est, hi) in RAZPONI.items():
            e = self.ens_end(name)
            assert lo <= est <= hi and q(e, .1) <= hi and q(e, .9) >= lo and lo <= q(e, .5) <= hi + 20, (name, e[14], e[71], e[128])

    def members(self, n):
        return [m for e in self.d["ens"].values() for m in e["places"][n]]

    def ens_end(self, n):
        return sorted(m[-1] for m in self.members(n))

    def det_end(self, n):
        return [(v["label"], v["places"][n]["cm"][-1]) for v in self.d["det"].values()]

    def det_med(self, n, key, i):
        return statistics.median(v["places"][n][key][i] for v in self.d["det"].values())


def anim_data(S):
    places = []
    for n in ANIM:
        lab, lo, est, hi = RAZPONI[n]
        mem = S.members(n)
        med = [statistics.median(m[i] for m in mem) for i in range(S.n)]
        end = med[-1]
        places.append({
            "n": lab, "alt": S.alt[n], "lo": lo, "hi": hi,
            "cm": [round(est * v / end, 1) for v in med],
            "t": [round(S.det_med(n, "t", i), 2) for i in range(S.n)],
        })
    mm = [round(S.det_med(ANIM[0], "mm", i), 2) for i in range(S.n)]
    inc = [round(max(0.0, mm[i] - (mm[i - 1] if i else 0)), 2) for i in range(S.n)]
    gust = [0] * S.n
    for i in range(VETER_OD, VETER_DO + 1):
        gust[i] = round(statistics.median(v[ANIM[0]][i - VETER_OD] for v in S.d["wind"].values()))
    return {"places": places, "p": inc, "g": gust, "w": [VETER_OD, VETER_DO], "n": S.n}


ANIM_CSS = (
    ".sv{margin:1.2rem 0 .6rem}.sv[hidden]{display:none}.sv-stage{max-width:540px;margin:0 auto;border-radius:16px;overflow:hidden;border:1px solid rgba(148,163,184,.25);background:#0b1220;line-height:0}"
    ".sv-stage svg{display:block;width:100%;height:auto}"
    ".sv-ctl{max-width:540px;margin:.6rem auto 0;display:flex;align-items:center;gap:.7rem;font-size:.85rem}"
    ".sv-b{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:#93c5fd;color:#0b1220;cursor:pointer;display:grid;place-items:center;padding:0}"
    ".sv-b:focus-visible{outline:3px solid #fff;outline-offset:2px}.sv-b svg{width:20px;height:20px}.sv-b .i-p,.sv-b .i-r{display:none}"
    ".sv-b.is-pause .i-a{display:none}.sv-b.is-pause .i-p{display:block}.sv-b.is-again .i-a{display:none}.sv-b.is-again .i-r{display:block}"
    ".sv-ctl input[type=range]{flex:1;min-width:0;accent-color:#93c5fd;height:44px;margin:0}.sv-time{flex:none;font-variant-numeric:tabular-nums;opacity:.8;font-size:.8rem;min-width:4.6rem;text-align:right}"
    ".sv-cap{max-width:540px;margin:.8rem auto 0;font-size:.85rem;opacity:.85}"
    )

ANIM_JS = r"""
(function(){
'use strict';
var D=window.SV_D,NS='http://www.w3.org/2000/svg',TOT=38;
var svg=document.getElementById('sv-svg'); if(!svg) return;
function el(n,at,p){var e=document.createElementNS(NS,n);for(var k in at)e.setAttribute(k,at[k]);(p||svg).appendChild(e);return e}
function tx(p,x,y,s,at){var e=el('text',{x:x,y:y},p);for(var k in at)e.setAttribute(k,at[k]);e.textContent=s;return e}
function cl(v,a,b){return v<a?a:v>b?b:v}
function sm(x){x=cl(x,0,1);return x*x*(3-2*x)}
function seg(t,a,b){return sm((t-a)/(b-a))}
function at(A,h){var i=Math.floor(h),f=h-i;return i>=A.length-1?A[A.length-1]:A[i]+(A[i+1]-A[i])*f}
function ya(m){return 1000-(m-200)/2100*640}
function rnd(s){return function(){s|=0;s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
var R=rnd(20261231),P=D.places,X=[110,268,426,590,765,955];

el('rect',{x:0,y:0,width:1080,height:1350,fill:'#0b1220'});
/* tla: shematski prerez skozi kraje (višine prave, razdalje niso) */
var pts=[[0,ya(345)],[60,ya(366)],[150,ya(366)],[190,ya(560)],[228,ya(520)],[308,ya(520)],[348,ya(720)],[386,ya(644)],[466,ya(644)],[508,ya(830)],[550,ya(760)],[630,ya(760)],[680,ya(1150)],[735,ya(1400)],[800,ya(1400)],[850,ya(1180)],[900,ya(1750)],[955,ya(2062)],[1000,ya(1960)],[1080,ya(1700)]];
var gnd='M'+pts.map(function(p){return p[0]+','+p[1].toFixed(0)}).join(' L');
function gy(x){for(var i=1;i<pts.length;i++)if(x<=pts[i][0]){var a=pts[i-1],b=pts[i];return a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])}return pts[pts.length-1][1]}
var flakes=el('g',{fill:'#f1f5f9'}),drops=el('g',{stroke:'#60a5fa','stroke-width':3,'stroke-linecap':'round'});
el('path',{d:gnd+' L1080,1085 L0,1085 Z',fill:'#16233a',stroke:'#33486e','stroke-width':3});
var fl=[],dr=[],i;
for(i=0;i<190;i++)fl.push({x:R()*1080,y:R()*720,v:55+R()*45,ph:R()*6.28,e:el('circle',{r:(2.6+R()*3).toFixed(1),opacity:0},flakes)});
for(i=0;i<190;i++)dr.push({x:R()*1080,y:R()*720,v:380+R()*180,e:el('line',{opacity:0},drops)});

var sl=el('line',{x1:0,x2:1080,stroke:'#c4b5fd','stroke-width':3,'stroke-dasharray':'14 10'});
var slt=tx(svg,40,256,'',{fill:'#c4b5fd','font-size':32,'font-weight':700,class:'sv-f',style:'paint-order:stroke;stroke:#0b1220;stroke-width:8px'});

var bars=P.map(function(p,k){
  var y=ya(p.alt),g=el('g',{});
  var r=el('rect',{x:X[k]-30,y:y,width:60,height:0,rx:6,fill:'#e8eefc',stroke:'#93c5fd','stroke-width':2},g);
  var v=tx(g,X[k],y-14,'0',{fill:'#fff','font-size':34,'font-weight':800,'text-anchor':'middle',class:'sv-f',style:'paint-order:stroke;stroke:#0b1220;stroke-width:8px'});
  p.n.forEach(function(s,j){tx(g,X[k],y+36+j*27,s,{fill:'#dbe7ff','font-size':23,'font-weight':700,'text-anchor':'middle',class:'sv-f',style:'paint-order:stroke;stroke:#16233a;stroke-width:6px'})});
  tx(g,X[k],y+36+p.n.length*27,p.alt+' m',{fill:'#8da2c9','font-size':20,'text-anchor':'middle',class:'sv-f'});
  return {r:r,v:v,y:y};
});

/* glava */
tx(svg,40,66,'VETER IN SNEG DO NEDELJE',{fill:'#93c5fd','font-size':28,'font-weight':800,'letter-spacing':2.5,class:'sv-f'});
tx(svg,1040,66,'METEOREC',{fill:'#f1f5ff','font-size':28,'font-weight':800,'text-anchor':'end',class:'sv-f'});
var day=tx(svg,40,150,'',{fill:'#f1f5ff','font-size':66,'font-weight':800,class:'sv-f'});
var clk=tx(svg,1040,150,'',{fill:'#f1f5ff','font-size':66,'font-weight':800,'text-anchor':'end',class:'sv-f'});
var sub=tx(svg,40,204,'',{fill:'#cbd7ee','font-size':34,class:'sv-f'});

/* časovnica z urnimi padavinami v Rečici */
el('rect',{x:0,y:1085,width:1080,height:265,fill:'#0f1a31'});
var x0=60,x1=1020,cw=(x1-x0)/D.n;
tx(svg,x0,1118,'Padavine v Rečici: modro – dež, belo – sneg',{fill:'#8da2c9','font-size':22,class:'sv-f'});
el('rect',{x:x0+D.w[0]*cw,y:1135,width:(D.w[1]-D.w[0])*cw,height:98,fill:'#fb923c',opacity:.22});
tx(svg,x0+(D.w[0]+D.w[1])/2*cw,1160,'veter',{fill:'#fdba74','font-size':22,'font-weight':700,'text-anchor':'middle',class:'sv-f'});
var mx=Math.max.apply(null,D.p);
D.p.forEach(function(v,i){var hh=v/mx*90,snow=P[0].t[i]<=1.5;
  if(v>0.05)el('rect',{x:(x0+i*cw).toFixed(1),y:(1232-hh).toFixed(1),width:(cw-1.5).toFixed(1),height:hh.toFixed(1),fill:snow?'#f1f5f9':'#2f6fd6'});});
el('line',{x1:x0,x2:x1,y1:1233,y2:1233,stroke:'#33486e','stroke-width':2});
[[0,14,'čet 31.'],[14,38,'pet 1.'],[38,62,'sob 2.'],[62,86,'ned 3.']].forEach(function(d){
  if(d[0])el('line',{x1:x0+d[0]*cw,x2:x0+d[0]*cw,y1:1135,y2:1250,stroke:'#33486e','stroke-width':2});
  tx(svg,x0+(d[0]+d[1])/2*cw,1264,d[2],{fill:'#cbd7ee','font-size':24,'text-anchor':'middle',class:'sv-f'});});
var cur=el('line',{y1:1135,y2:1240,stroke:'#fbbf24','stroke-width':4});
tx(svg,40,1316,'Modelska ocena z 1. 1., ne meritev. Novi sneg, ne višina snežne odeje.',{fill:'#7f93b8','font-size':23,class:'sv-f'});
var prog=el('rect',{x:0,y:1342,width:0,height:8,fill:'#93c5fd'});

/* veter: črte in oranžni pas med veljavnostjo opozorila ARSO */
var wg=el('g',{stroke:'#fdba74','stroke-width':4,'stroke-linecap':'round'}),ws=[],ban=el('g',{opacity:0});
for(i=0;i<46;i++)ws.push({x:R()*1200,y:360+R()*640,v:620+R()*420,l:50+R()*90,e:el('line',{opacity:0},wg)});
el('rect',{x:40,y:278,width:760,height:92,rx:16,fill:'#c2410c'},ban);
tx(ban,64,318,'ARSO: oranžno opozorilo za veter',{fill:'#fff','font-size':34,'font-weight':800,class:'sv-f'});
tx(ban,64,354,'po nižinah sunki ponekod nad 70 km/h',{fill:'#ffedd5','font-size':28,class:'sv-f'});

/* povzetek */
var sum=el('g',{opacity:0});
el('rect',{x:0,y:0,width:1080,height:1350,fill:'#0b1220'},sum);
tx(sum,60,110,'Do nedelje do 24. ure',{fill:'#f1f5ff','font-size':68,'font-weight':800,class:'sv-f'});
el('rect',{x:60,y:148,width:960,height:150,rx:20,fill:'#c2410c'},sum);
tx(sum,92,210,'Najprej veter v noči na soboto',{fill:'#fff','font-size':46,'font-weight':800,class:'sv-f'});
tx(sum,92,264,'po nižinah sunki ponekod nad 70 km/h (ARSO)',{fill:'#ffedd5','font-size':34,class:'sv-f'});
tx(sum,60,362,'nato sneg: moja ocena novega snega',{fill:'#93c5fd','font-size':36,class:'sv-f'});
P.slice().reverse().forEach(function(p,k){var y=450+k*132;
  el('line',{x1:60,x2:1020,y1:y+55,y2:y+55,stroke:'#25365a','stroke-width':2},sum);
  tx(sum,60,y,p.n.join(' '),{fill:'#f1f5ff','font-size':46,'font-weight':700,class:'sv-f'});
  tx(sum,60,y+36,p.alt+' m',{fill:'#8da2c9','font-size':28,class:'sv-f'});
  tx(sum,1020,y+18,p.lo+'–'+p.hi+' cm',{fill:'#fff','font-size':64,'font-weight':800,'text-anchor':'end',class:'sv-f'});});
tx(sum,540,1250,'meteorec.si',{fill:'#93c5fd','font-size':40,'font-weight':800,'text-anchor':'middle',class:'sv-f'});

var DAYS=['četrtek','petek','sobota','nedelja'];
function hourAt(t){if(t<1.5)return 0;if(t<7)return 33*(t-1.5)/5.5;if(t<15)return 33+19*(t-7)/8;if(t<27)return 52+22*(t-15)/12;if(t<30)return 74+12*(t-27)/3;return 85}
function snowline(h){ /* najnižja višina, kjer je T <= 1,5 °C (isti prag kot v izračunu) */
  var T=P.map(function(p){return at(p.t,h)}),i;
  if(T[0]<=1.5)return Math.max(200,P[0].alt-(1.5-T[0])*150);
  for(i=1;i<P.length;i++)if(T[i]<=1.5){var f=(T[i-1]-1.5)/(T[i-1]-T[i]);return P[i-1].alt+f*(P[i].alt-P[i-1].alt)}
  return 2300}
function render(t){
  t=cl(t,0,TOT);var h=cl(hourAt(t),0,D.n-1),abs=10+h,dn=Math.min(3,Math.floor(abs/24)),hr=Math.floor(abs-dn*24);
  day.textContent=DAYS[dn];clk.textContent=(hr<10?'0':'')+hr+'.00';
  var line=snowline(h),mm=at(D.p,h),ys=ya(line);
  sl.setAttribute('y1',ys);sl.setAttribute('y2',ys);
  slt.textContent='- - -  '+(line<=P[0].alt?'meja sneženja: dno doline':(line>=2250?'meja sneženja: nad gorami':'meja sneženja ≈ '+(Math.round(line/50)*50)+' m'));
  var windy=h>=D.w[0]&&h<=D.w[1]+0.5,gk=windy?cl(at(D.g,h)/70,0.35,1):0;
  ban.setAttribute('opacity',windy?1:0);
  ws.forEach(function(w,i){var x=((w.x+w.v*t)%1200)-80,y=w.y,on=windy&&i<Math.round(gk*46)&&y<gy(x+w.l)-12&&y<gy(x)-12;
    w.e.setAttribute('x1',x.toFixed(1));w.e.setAttribute('x2',(x+w.l).toFixed(1));w.e.setAttribute('y1',y.toFixed(1));w.e.setAttribute('y2',(y-w.l*0.12).toFixed(1));w.e.setAttribute('opacity',on?0.7:0)});
  var k=mm<0.05?0:cl(0.2+mm/3,0,1),nshow=Math.round(k*190);
  sub.textContent=windy?'močan jugozahodni veter':(mm<0.05?'večinoma suho':(mm>2?'močne padavine':'rahle do zmerne padavine'));
  fl.forEach(function(f,i){var y=280+((f.y+f.v*t)%690),x=(f.x+22*Math.sin(t*1.4+f.ph)+1080)%1080;
    var on=i<nshow&&y<ys&&y<gy(x)-4;f.e.setAttribute('cx',x.toFixed(1));f.e.setAttribute('cy',y.toFixed(1));f.e.setAttribute('opacity',on?0.95:0)});
  dr.forEach(function(d,i){var y=280+((d.y+d.v*t)%690),x=d.x;
    var on=i<nshow&&y>=ys&&y<gy(x)-16;d.e.setAttribute('x1',x.toFixed(1));d.e.setAttribute('x2',(x-4).toFixed(1));d.e.setAttribute('y1',y.toFixed(1));d.e.setAttribute('y2',(y+15).toFixed(1));d.e.setAttribute('opacity',on?0.85:0)});
  P.forEach(function(p,i){var v=at(p.cm,h),hh=v*1.7,b=bars[i];
    b.r.setAttribute('y',(b.y-hh).toFixed(1));b.r.setAttribute('height',hh.toFixed(1));b.r.setAttribute('opacity',v<0.3?0:1);
    b.v.setAttribute('y',(b.y-hh-14).toFixed(1));b.v.textContent=Math.round(v)+' cm'});
  cur.setAttribute('x1',x0+h*cw);cur.setAttribute('x2',x0+h*cw);
  sum.setAttribute('opacity',seg(t,30.3,31.3).toFixed(3));
  prog.setAttribute('width',(1080*t/TOT).toFixed(1));
}
window.svSeek=render;
var btn=document.getElementById('sv-play'),scr=document.getElementById('sv-scrub'),tim=document.getElementById('sv-time'),figEl=document.getElementById('sv-fig');
var playing=false,c=0,last=0,started=false,userPaused=false;
function mmss(s){s=Math.floor(s);return '0:'+(s<10?'0':'')+s}
function ui(){btn.setAttribute('aria-label',playing?'Premor':(c>=TOT?'Še enkrat':'Predvajaj'));btn.className=playing?'sv-b is-pause':(c>=TOT?'sv-b is-again':'sv-b');
  scr.value=String(Math.round(c*10));tim.textContent=mmss(c)+' / '+mmss(TOT)}
function tick(ts){if(!playing)return;c+=cl((ts-last)/1000,0,0.1);last=ts;if(c>=TOT){c=TOT;playing=false}render(c);ui();if(playing)requestAnimationFrame(tick)}
function play(){if(c>=TOT)c=0;playing=true;started=true;last=performance.now();ui();requestAnimationFrame(tick)}
function pause(){playing=false;ui()}
btn.addEventListener('click',function(){if(playing){userPaused=true;pause()}else{userPaused=false;play()}});
scr.addEventListener('input',function(){playing=false;started=true;userPaused=true;c=scr.value/10;render(c);ui()});
var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
c=TOT;render(c);ui();figEl.hidden=false;
if('IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(e){
  if(e.isIntersecting){if(!started&&!reduce){c=0;play()}else if(started&&!userPaused&&!playing&&c<TOT&&!reduce){play()}}else if(playing){pause()}})},{threshold:0.6}).observe(figEl);}
})();
"""


def anim_html(S):
    icons = ('<svg viewBox="0 0 24 24" aria-hidden="true" class="i-a"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-p"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>'
             '<svg viewBox="0 0 24 24" aria-hidden="true" class="i-r"><path d="M12 5V2L7 6l5 4V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z" fill="currentColor"/></svg>')
    aria = ("Animacija od četrtka do nedelje: v noči na soboto zapiha močan veter, meja sneženja se dviga in spušča, v krajih od Rečice do Raduhe pa raste kupček novega snega. "
            "Na koncu so prikazane naslednje količine: " + "; ".join(f"{n} {rng(n)}" for n in ANIM) + ".")
    data = json.dumps(anim_data(S), ensure_ascii=False, separators=(",", ":"))
    return (
        f"<div><style>{ANIM_CSS}</style>"
        '<figure class="sv" id="sv-fig" hidden><div class="sv-stage">'
        f'<svg id="sv-svg" viewBox="0 0 1080 1350" role="img" aria-label="{aria}"><style>.sv-f{{font-family:Inter,Arial,sans-serif;font-variant-numeric:tabular-nums}}</style></svg></div>'
        f'<div class="sv-ctl"><button type="button" class="sv-b" id="sv-play" aria-label="Predvajaj">{icons}</button>'
        '<input type="range" id="sv-scrub" min="0" max="380" value="0" step="1" aria-label="Premik po animaciji">'
        '<span class="sv-time" id="sv-time" aria-hidden="true"></span></div>'
        '<figcaption class="sv-cap">Shematski prerez: nadmorske višine krajev so prikazane pravilno, razdalje med njimi pa ne. Časovni potek temelji na modelih, '
        'količine snega ob koncu animacije pa so sredina moje ocene. Brez zvoka.</figcaption></figure>'
        f"<script>window.SV_D={data};{ANIM_JS}</script></div>"
    )


# pasovi doline za pregled po krajih
PASOVI = [
    ("Dolina", ["Rečica ob Savinji", "Gornji Grad", "Luče"]),
    ("Proti Logarski dolini", ["Solčava", "Logarska dolina"]),
    ("Gore", ["Golte", "Raduha"]),
]
LESTVICA = 100  # cm, skupna linearna lestvica vseh črt

KRAJI_CSS = (
    ".sk{margin:1.4rem 0;padding:0}.sk-h{margin:0 0 .15rem;font-weight:700;font-size:1.05rem}"
    ".sk-s{margin:0 0 .9rem;color:var(--muted);font-size:.85rem}"
    ".sk-z{margin:1.1rem 0 .45rem;font-family:'JetBrains Mono',monospace;font-size:.75rem;letter-spacing:.14em;text-transform:uppercase;color:var(--cyan)}"
    ".sk ul{list-style:none;margin:0;padding:0;border:1px solid var(--card-border);border-radius:14px;background:var(--card-bg)}"
    ".sk li{margin:0;padding:.8rem .9rem .75rem}.sk li+li{border-top:1px solid var(--border)}"
    ".sk-top{display:flex;justify-content:space-between;align-items:baseline;gap:.8rem}"
    ".sk-n{font-weight:600;line-height:1.3}.sk-n small{display:block;font-weight:400;font-size:.78rem;color:var(--muted)}"
    ".sk-v{font-weight:800;font-size:1.55rem;line-height:1.1;white-space:nowrap}.sk-v small{font-size:.85rem;font-weight:600;color:var(--muted);margin-left:.2rem}"
    ".sk-b{position:relative;height:10px;margin:.55rem 0 .4rem;border-radius:5px;background:rgba(255,255,255,.08)}"
    ".sk-b i{position:absolute;top:0;bottom:0;border-radius:5px;background:#93c5fd}"
    ".sk-w{margin:0;font-size:.82rem;line-height:1.45;color:var(--muted)}"
    ".sk-x{display:flex;justify-content:space-between;margin:.4rem .9rem 0;font-size:.75rem;color:var(--muted)}"
)


def fig_kraji(S, when):
    out = [f'<figure class="sk"><style>{KRAJI_CSS}</style>'
           '<p class="sk-h">Novi sneg do nedelje do 24. ure</p>'
           '<p class="sk-s">Moja ocena z 1. januarja. Modra črta kaže razpon od najmanj do največ, na isti lestvici za vse kraje.</p>']
    for pas, kraji in PASOVI:
        out.append(f'<p class="sk-z">{pas}</p><ul>')
        for n in kraji:
            _, lo, _, hi = RAZPONI[n]
            out.append(
                f'<li><div class="sk-top"><span class="sk-n">{n}<small>{S.alt[n]}{NB}m</small></span>'
                f'<span class="sk-v">{lo}–{hi}<small>cm</small></span></div>'
                f'<div class="sk-b" aria-hidden="true"><i style="left:{100 * lo / LESTVICA:.1f}%;width:{100 * (hi - lo) / LESTVICA:.1f}%"></i></div>'
                f'<p class="sk-w">{when[n]}</p></li>')
        out.append("</ul>")
    out.append(f'<div class="sk-x" aria-hidden="true"><span>0{NB}cm</span><span>{LESTVICA // 2}{NB}cm</span><span>{LESTVICA}{NB}cm</span></div></figure>')
    return "".join(out)


def fig_veter(S):
    """Najmočnejši sunek v času opozorila po modelih: razpon in sredina za vsak kraj."""
    top = 130
    out = [f'<figure class="sk sk-veter"><style>{KRAJI_CSS}.sk-veter .sk-b i{{background:#fb923c;opacity:.65}}'
           '.sk-veter .sk-b b{position:absolute;top:-3px;width:3px;height:16px;background:#fff;border-radius:2px}</style>'
           '<p class="sk-h">Najmočnejši sunki po modelih</p>'
           f'<p class="sk-s">Od petka ob 21. uri do sobote do 12. ure, {len(S.d["wind"])} modelov. Oranžna črta kaže razpon med modeli, bela črtica sredino.</p><ul>']
    for n in RAZPONI:
        v = sorted(max(m[n]) for m in S.d["wind"].values())
        lo, mid, hi = v[0], round(statistics.median(v)), v[-1]
        out.append(f'<li><div class="sk-top"><span class="sk-n">{n}<small>sredina {mid}{NB}km/h</small></span>'
                   f'<span class="sk-v">{lo}–{hi}<small>km/h</small></span></div>'
                   f'<div class="sk-b" aria-hidden="true"><i style="left:{100 * lo / top:.1f}%;width:{100 * (min(hi, top) - lo) / top:.1f}%"></i>'
                   f'<b style="left:{100 * mid / top:.1f}%"></b></div></li>')
    out.append(f'</ul><div class="sk-x" aria-hidden="true"><span>0{NB}km/h</span><span>{top // 2}{NB}km/h</span><span>{top}{NB}km/h</span></div></figure>')
    return "".join(out)


def fig_models(S):
    W, L, R, top, rh = 360, 100, 14, 16, 40
    H = top + rh * len(RAZPONI) + 44
    mx = 230.0
    x = lambda v: L + (W - L - R) * math.sqrt(min(v, mx) / mx)
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Novi sneg po krajih: posamezni modeli, ansambel in moja ocena.">']
    for v in (0, 5, 10, 20, 40, 80, 160):
        g.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{top - 6}" y2="{H - 36}" stroke="rgba(255,255,255,.1)"/>'
                 f'<text x="{x(v):.1f}" y="{H - 20}" fill="#adc0d8" font-size="11" text-anchor="middle">{v}</text>')
    g.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 4}" fill="#adc0d8" font-size="11" text-anchor="middle">cm novega snega (korenska lestvica)</text>')
    for i, (n, (_, lo, _, hi)) in enumerate(RAZPONI.items()):
        y = top + i * rh + rh / 2
        e = S.ens_end(n)
        g.append(f'<text x="{L - 10}" y="{y + 4}" fill="#e8edf8" font-size="12" text-anchor="end">{n.replace(" ob Savinji", "")}</text>')
        g.append(f'<rect x="{x(lo):.1f}" y="{y - 13}" width="{x(hi) - x(lo):.1f}" height="26" rx="6" fill="#fbbf24" fill-opacity=".22" stroke="#fbbf24" stroke-opacity=".55"/>')
        g.append(f'<line x1="{x(q(e, .1)):.1f}" x2="{x(q(e, .9)):.1f}" y1="{y + 7}" y2="{y + 7}" stroke="#93c5fd" stroke-width="3"/>')
        g.append(f'<rect x="{x(q(e, .5)) - 1.5:.1f}" y="{y + 1}" width="3" height="12" fill="#fff"/>')
        for _, v in S.det_end(n):
            g.append(f'<circle cx="{x(v):.1f}" cy="{y - 4}" r="3.5" fill="#e8edf8" stroke="#0a0f1c"/>')
    g.append("</svg>")
    names = ", ".join(v["label"] for v in S.d["det"].values())
    leg = ('<p class="vs-leg"><span><i style="background:#e8edf8;border-radius:50%"></i>posamezen model</span>'
           '<span><i style="background:#93c5fd"></i>ansambel: razpon 8 od 10 izračunov, črtica označuje mediano</span>'
           '<span><i style="background:#fbbf24;opacity:.5"></i>moja ocena</span></p>')
    return fig("Koliko snega kažejo modeli od četrtka ob 10. uri do nedelje ob 24. uri?", leg + "".join(g),
               f"Modeli: {names}. Ansambel: 143 izračunov (ECMWF, ICON, GEFS, GEM). Količina snega je izračunana na podlagi padavin in temperature "
               "na nadmorski višini posameznega kraja: vse padavine so upoštevane kot sneg pri temperaturi 0,5 °C ali manj, vse kot dež pri 2,5 °C ali več. "
               "Pri preračunu velja razmerje 1 mm padavin = 1 cm snega. To je poenostavitev tega izračuna, ne splošno pravilo: "
               "iz mokrega snega ga nastane manj, iz suhega in mrzlega več.")


def build(S):
    d = S.d
    det_rec = dict(S.det_end("Rečica ob Savinji"))
    e_rec = S.ens_end("Rečica ob Savinji")
    native = {k: v["Rečica ob Savinji"] for k, v in d["native"].items() if v["Rečica ob Savinji"] is not None}
    zero = [k for k, v in native.items() if v < 0.5]
    small = [k for k, v in native.items() if 0.5 <= v < 5]
    big = [k for k, v in native.items() if v >= 5]
    assert len(native) == 8 and len(zero) == 4 and small == ["ICON", "ICON-2I"] and big == ["ECMWF IFS", "ECMWF AIFS"], native
    mtr = d["mtr"]["2027-01-03"]
    mm = {n: S.det_med(n, "mm", S.n - 1) for n in ("Rečica ob Savinji", "Luče")}
    golte_med = statistics.median(v for _, v in S.det_end("Golte"))
    assert golte_med > RAZPONI["Golte"][2]
    raduha_ze = statistics.median(m[23] for m in S.members("Raduha"))
    pct = lambda v: f"{round(v * 100)}{NB}%"
    when = {"Rečica ob Savinji": "Začne snežiti v soboto zvečer", "Gornji Grad": "Začne snežiti v soboto zvečer",
            "Luče": "Začne snežiti v soboto zvečer", "Solčava": "Začne snežiti v soboto proti večeru",
            "Logarska dolina": "Začne snežiti v soboto popoldne",
            "Golte": "Sneži že v soboto čez dan, največ od popoldneva", "Raduha": "Sneži že v soboto čez dan, nekaj ga je padlo že prej"}
    assert [n for _, k in PASOVI for n in k] == list(RAZPONI)

    lead = (f"Najprej bo težava veter: od petka, 1. januarja, ob 21. uri do sobote do 12. ure velja oranžno opozorilo ARSO. "
            f"Po nižinah so ponekod možni sunki nad 70{NB}km/h, v nekoliko višjih legah okoli 100{NB}km/h. "
            f"Sneg pride v soboto zvečer: do nedelje do 24. ure ga bo po moji oceni v Rečici ob Savinji od 0 do 15{NB}cm, "
            f"v Logarski dolini od 10 do 35{NB}cm, na Golteh od 30 do 60{NB}cm.")

    opozorilo = (
        '<div style="margin:1.2rem 0;padding:1rem 1.1rem;border:2px solid #fb923c;border-radius:14px;background:rgba(251,146,60,.12)">'
        '<p style="margin:0 0 .3rem;font-weight:800;font-size:1.05rem;color:#fdba74">Oranžno opozorilo ARSO za veter</p>'
        '<p style="margin:0 0 .3rem;font-weight:700">Od petka, 1. 1., ob 21. uri do sobote, 2. 1., do 12. ure</p>'
        f'<p style="margin:0 0 .5rem">»Sunki vetra bodo nevarno močni. Možna je škoda na objektih. Ne hodite v gozd.«</p>'
        '<p style="margin:0;font-size:.8rem;color:var(--muted)">Vir: Agencija Republike Slovenije za okolje, opozorilo izdano 1. 1. 2027 ob 9.20. '
        f'Veljavno stanje preverite na {a("https://meteo.arso.gov.si/met/sl/warning/", "strani opozoril ARSO")}.</p></div>')

    posod = ('<p class="vs-note"><strong>Posodobljeno 1. januarja 2027 dopoldne:</strong> dodan je veter, razponi za Solčavo, Logarsko dolino, '
             'Golte in Raduho so nižji, sneg v dolini pa po novih izračunih pride nekoliko pozneje.</p>')

    p0 = [
        posod,
        "<strong>Po moji presoji zna biti veter ta konec tedna večja težava kot sneg.</strong> Sneg v dolini lahko izostane, "
        "veter pa napovedujejo že za noč na soboto.",
        opozorilo,
        f"ARSO v napovedi z dne 1. januarja piše, da bo v noči na soboto in v soboto zjutraj pihal močan jugozahodnik. Po nižinah bo ponekod "
        f"v sunkih presegel 70{NB}km/h, v nekoliko višjih legah okoli 100{NB}km/h. Dopoldne bo slabel, popoldne zapiha veter vzhodnih smeri, "
        "v noči na nedeljo pa severni.",
        fig_veter(S),
        "Za Rečico, Solčavo in Logarsko dolino je sredina modelov nižja od 70" + NB + "km/h, ki jih navaja ARSO. Ozke doline modeli slabo zajamejo, "
        "posamezni pa tudi za Rečico kažejo sunke nad 80" + NB + "km/h. Zato se ravnajte po opozorilu ARSO.",
        '<ul style="padding-left:1.2rem">'
        "<li><strong>Še danes pospravite</strong> vse, kar lahko odnese: kante, vrtno pohištvo, cerade, okraske.</li>"
        "<li><strong>Ne hodite v gozd</strong> in ne parkirajte pod drevesi.</li>"
        "<li><strong>Napolnite telefon</strong> in pripravite svetilko, če bi zmanjkalo elektrike.</li>"
        "<li><strong>Na cesti</strong> računajte na veje na vozišču, predvsem v soboto zjutraj.</li>"
        "</ul>",
    ]
    p1 = [
        f"<strong>Kratek odgovor:</strong> v dolini lahko zapade nekaj centimetrov snega, ob neugodnem razpletu pa nič ali do 15{NB}cm. "
        "Višje ob Savinji ga bo precej več. Navedene količine pomenijo novi sneg, ne višine snežne odeje. "
        "Pred prehodom dežja v sneg bo v dolini deževalo, zato se bo na mokrih tleh obdržal le del.",
        fig_kraji(S, when),
        f"Seštevek teče od četrtka ob 10. uri, zato je v številkah za gore tudi sneg, ki je že padel (na Raduhi po ansamblu okoli {num(raduha_ze, 0)}{NB}cm).",
    ]
    p2 = [
        "Animacija prikazuje, kdaj zapiha, kako se meja sneženja dviga in spušča ter kje se nabira sneg. Lahko jo ustavite ali premikate z drsnikom.",
        anim_html(S),
    ]
    p3 = [
        "<strong>Petek:</strong> čez dan se bo ponekod delno razjasnilo, popoldne se bo začel krepiti južni veter.",
        "<strong>Noč na soboto:</strong> močan jugozahodni veter in padavine. Meja sneženja bo po napovedi ARSO v severni Sloveniji sprva "
        "okoli 700" + NB + "m, nato se bo dvignila nad 1200" + NB + "m.",
        "<strong>Sobota:</strong> dopoldne veter slabi, čez dan se padavine od juga znova krepijo. Proti večeru se bo meja sneženja hitro spuščala.",
        "<strong>Noč na nedeljo:</strong> dež bo tudi po nižinah prešel v sneg. Večina modelov prehod v Rečici postavlja med 19. in 22. uro v soboto, "
        "v Lučah okoli 18. ali 19. ure.",
        "<strong>Nedelja:</strong> padavine bodo zjutraj oslabele in čez dan večinoma ponehale. Hladneje bo.",
        f"Padavin bo v Rečici od četrtka do nedelje okoli {num(mm['Rečica ob Savinji'], 0)}{NB}mm, v Lučah okoli {num(mm['Luče'], 0)}{NB}mm. "
        f"ARSO je za soboto in nedeljo izdal tudi rumeno opozorilo za dež. Spremljajte {a('/vodostaj-savinje/', 'vodostaj Savinje')}.",
    ]
    p4 = [
        "V dolini lahko odloča že stopinja ali dve. Če se bo zrak v soboto zvečer dovolj zgodaj ohladil, padavine pa bodo še trajale, bo snega več. "
        "Če bo hladen zrak prišel prepozno, bo večina padavin padla v obliki dežja.",
        fig_models(S),
        f"Za Rečico posamezni modeli po uporabljenem pragu kažejo od {num(min(det_rec.values()), 0)} do {num(max(det_rec.values()), 0)}{NB}cm snega. "
        f"Pri ansamblu je mediana {num(q(e_rec, .5), 0)}{NB}cm, 8 od 10 izračunov pa se giblje med {num(q(e_rec, .1), 0)} in {num(q(e_rec, .9), 0)}{NB}cm.",
        f"Sredino svoje ocene sem postavil nižje od mediane. Od osmih modelov z lastnim izračunom snega štirje ({', '.join(zero[:-1])} in {zero[-1]}) "
        f"za Rečico kažejo 0{NB}cm, ICON in ICON-2I od {num(min(native[k] for k in small), 0)} do {num(max(native[k] for k in small), 0)}{NB}cm, "
        f"ECMWF IFS in ECMWF AIFS pa od {num(min(native[k] for k in big), 0)} do {num(max(native[k] for k in big), 0)}{NB}cm. Od tod tudi spodnja meja 0{NB}cm.",
        f"Previden je tudi naš poskusni model MTR sneg. Možnost, da bo ob nedeljskem jutranjem merjenju vsaj 1{NB}cm novega snega, "
        f"ocenjuje na {pct(mtr['Gornji Grad'])} v Gornjem Gradu, {pct(mtr['Luče'])} v Lučah in {pct(mtr['Solčava'])} v Solčavi. "
        "Ta verjetnost velja samo za sneg, ki ga pokaže nedeljsko jutranje merjenje, moja ocena in graf pa za ves sneg do nedelje do 24. ure.",
        f"Za Golte sem ocenil nekoliko manj, kot kaže sredina posameznih modelov (okoli {num(golte_med, 0)}{NB}cm), "
        "ker bo meja sneženja po napovedi ARSO del noči na soboto nad 1200" + NB + "m.",
    ]
    p5 = [
        '<ul style="padding-left:1.2rem">'
        f"<li><strong>Vozniki:</strong> računajte na moker in težek sneg od sobote zvečer. Zimsko opremo imejte pripravljeno, še posebej za vožnjo proti Solčavi, v Logarsko dolino in čez {a('https://crnivec.si/', 'Črnivec')}.</li>"
        f"<li><strong>Nedelja zvečer:</strong> ohladilo se bo, zato lahko mokre ceste in sneg pomrznejo. Spremljajte razmere na cestah zaradi {a('/zima/poledica/', 'nevarnosti poledice')}.</li>"
        "<li><strong>Gorniki:</strong> ARSO za petek in soboto opozarja z oranžno stopnjo na snežne plazove. Ob močnem vetru in novem snegu odložite turo.</li>"
        f"<li><strong>V soboto:</strong> znova preverite napoved. {a('/zima/meja-snezenja/', 'Meja sneženja')} in {a('/zima/snezna-karta/', 'ocena količine snega')} se lahko še spremenita.</li>"
        "</ul>",
    ]
    p6 = [
        '<ul style="padding-left:1.2rem">'
        "<li>Razponi po krajih so moja presoja na podlagi modelov, ne neposreden izračun in ne uradna napoved. Uradna opozorila izdaja ARSO.</li>"
        "<li>Postaja IREICA1 snega ne meri.</li>"
        "<li>Modeli ozkih dolin in senčnih leg ne zajamejo dovolj dobro, to velja za sneg in za veter.</li>"
        "<li>Napoved temelji na podatkih iz petka dopoldne, sneg pa naj bi prišel šele v soboto zvečer. Do takrat se lahko napoved še spremeni.</li>"
        "</ul>",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate le ob navedbi avtorja (Filip Eremita, Meteorec) in neposredne povezave na ta članek. '
        'Za prepis ali vdelavo grafov in izračunov se predhodno dogovorite z avtorjem.</p>',
    ]
    title = "Najprej močan veter, nato sneg: kaj čaka našo dolino"
    desc = "V noči na soboto oranžno opozorilo za veter, sunki ponekod nad 70 km/h. Nato sneg: Rečica 0–15 cm, Logarska dolina 10–35 cm, Golte 30–60 cm."
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    sec = lambda lab, head, i, ps: {"label": lab, "heading": head, "id": i, "paragraphs": ps}
    return {
        "title": title, "meta_description": desc,
        "tags": ["veter", "sneg", "napoved", "opozorilo ARSO", "Golte", "Logarska dolina", "januar"],
        "section_label": "Napoved", "og_photo": "misty-valley", "og_accent_hex": "#fb923c",
        "lead": lead, "callout": None,
        "sections": [
            sec("01 — veter", "Najprej veter v noči na soboto", "veter", p0),
            sec("02 — sneg", "Koliko snega bo padlo?", "odgovor", p1),
            sec("03 — animacija", "Od vetra do snega v 38 sekundah", "animacija", p2),
            sec("04 — kdaj", "Kako se bo vreme razvijalo", "kdaj", p3),
            sec("05 — razpon", "Zakaj je v dolini razpon tako velik?", "razpon", p4),
            sec("06 — praktično", "Na kaj se pripraviti pri snegu?", "prakticno", p5),
            sec("07 — omejitve", "Česa napoved ne pove?", "omejitve", p6),
        ],
        "sources_note": ("Viri: napovedi modelov prek Open-Meteo (CC BY 4.0), pripravljene 1. 1. 2027 dopoldne; napoved in opozorila ARSO "
                         "(Vir: Agencija Republike Slovenije za okolje); poskusni model MTR sneg (Meteorec). Podatki za članek: data/sneg-vikend-0101.json."),
    }


def main():
    wire, force = "--wire" in sys.argv, "--force" in sys.argv
    article = build(Snap())
    path = os.path.join(ROOT, "blog", f"{SLUG}.html")
    if os.path.exists(path) and not force:
        print(f"blog/{SLUG}.html že obstaja (--force za prepis).")
        return
    import generate_forecast_test_post as ftp
    now = datetime.datetime.now(datetime.timezone.utc)
    published = now
    if os.path.exists(path):  # ponovna gradnja ohrani prvotni čas objave
        m = re.search(r'"datePublished": "([^"]+)"', open(path, encoding="utf-8").read())
        if m:
            published = datetime.datetime.fromisoformat(m.group(1))
    ftp.TODAY = published.date().isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, published.year, published.month, published, slug=SLUG,
        back=("/blog/", "← Vsi članki"), og_title="Najprej veter,\nnato sneg", meta_note="napoved",
        nav_label="O postaji", nav_href="/o-postaji.html")
    html = html.replace(f'"dateModified": "{published.isoformat()}"', f'"dateModified": "{now.isoformat()}"')
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ blog/{slug}.html ({round(len(html) / 1024)} kB)")
    if wire:
        try:
            from generate_og_images import make_og
            make_og({"slug": slug, **og_meta})
            print(f"✓ og/{slug}.jpg")
        except Exception as e:  # noqa: BLE001
            print(f"⚠ OG slika preskočena: {e}")
        from generate_monthly_post import wire_all
        wire_all(entry, entry["url"])
        print("✓ wire_all")
        if published.date() != now.date():
            from generate_monthly_post import touch_existing
            touch_existing(slug)


if __name__ == "__main__":
    main()
