#!/usr/bin/env python3
"""
tools/generate_primerjava_modelov_page.py — /primerjava-modelov/

Napoved več modelov za Rečico ob Savinji drugo nad drugo: ICON-D2, ICON-EU,
ECMWF IFS (Open-Meteo) in C-LAEF AlpeAdria z ansamblom (GeoSphere, 1 km).
Zamisel je Neurje.si-jeva primerjava modelov (ICON-D2, ICON-EU, ALADIN/SI,
C-LAEF), le da je tu ena točka — naša dolina — in ne karta Slovenije.
Od 4. 11. 2026 je GeoSphere ugasnil AROME 2,5 km (`nwp-v1-1h-2500m`); nadomešča ga
C-LAEF AlpeAdria 1 km (`nwp-v2-1h-1km`, `ensemble-v2-1h-1km`).

Podatki se nalagajo **v brskalniku** (oba vira imata CORS), ker se modelski
teki menjajo čez dan: statičen posnetek ob 7:00 bi do popoldneva kazal stari
tek (GitHubov cron zamuja ure, glej CLAUDE.md). Generator zato piše samo
besedilo, metodologijo in FAQ; dinamično je le tabela »kdo je bil doslej
najbližje« iz data/test-napovedi.json, ki jo osveži test-napovedi-daily.yml.

Notranjih meritev tu ni (stran sploh ne bere postaje).

Usage:
  python3 tools/generate_primerjava_modelov_page.py
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402
import okvir  # noqa: E402

ROOT = seo.ROOT
TODAY = seo.TODAY
LAT, LON = 46.325779, 14.921137  # IREICA1 (isto kot inject_forecast.py)
TEST_JSON = os.path.join(ROOT, "data", "test-napovedi.json")
PROXY = "https://api.meteorec.si"  # isti worker kot povsod drugje


def slo_poly_js():
    """Obris Slovenije vzamemo iz app.js (en vir; JS in Python ne moreta deliti kode, a
    obris je podatek). Če ga ni več, generator pade — raje to kot karta brez obrisa."""
    import re
    m = re.search(r"const SLO_POLY=(\[\[.*?\]\]);", open(os.path.join(ROOT, "app.js"), encoding="utf-8").read(), re.S)
    if not m:
        sys.exit("SLO_POLY ni v app.js — karta modelov potrebuje obris Slovenije")
    return m.group(1)

URL = "/primerjava-modelov/"

# Modeli, ki jih stran kaže, in njihov razločljiv par v arhivu /test-napovedi/
# (ICON-D2 in C-LAEF tam nista: arhiv za njiju ne obstaja, zato sta brez ocene).
VERIFIED = [("ecmwf_ifs025", "ECMWF IFS"), ("icon_seamless", "ICON (best_match na ICON)")]


def verified_table():
    try:
        d = json.load(open(TEST_JSON, encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return ""
    rows = []
    for key, label in VERIFIED:
        r = ((d.get("results") or {}).get(key) or {}).get("1") or {}
        tx, tn = (r.get("tmax") or {}), (r.get("tmin") or {})
        if tx.get("mae") is None or tn.get("mae") is None:
            continue
        rows.append(f'    <tr><th>{label}</th><td>±{seo.num(tx["mae"])} °C</td>'
                    f'<td>±{seo.num(tn["mae"])} °C</td></tr>')
    if not rows:
        return ""
    n = d.get("n_compared_days") or d.get("n_obs_days", 0)
    return f'''  <h2 id="kdo-drzi">Kateri model je doslej držal v dolini?</h2>
  <p class="archive-intro">Povprečna napaka napovedi za jutri (D+1) proti meritvi postaje IREICA1,
  {n} razrešenih dni. ICON-D2 in C-LAEF v tem arhivu še nista, zato za njiju ocene ni, dokler je ne naberemo sproti.
  Celotna lestvica: <a href="/test-napovedi/">test napovedi</a>.</p>
  <div class="table-scroll" tabindex="0"><table class="stats st">
    <tr><th>Model</th><th>Najvišja</th><th>Najnižja</th></tr>
{chr(10).join(rows)}
  </table></div>'''


FAQ = [
    ("Zakaj primerjava modelov za eno točko, ne karta?",
     "Karta pokaže, kje bo kaj padlo, ne pove pa, kateremu modelu verjeti v naši ozki dolini. Zato tu "
     "primerjamo modele za eno točko — Rečico ob Savinji — po urah. Kjer se modeli razhajajo, je napoved "
     "negotova; kjer se ujemajo, je zaupanje večje."),
    ("Kaj je C-LAEF AlpeAdria?",
     "C-LAEF AlpeAdria je model avstrijske službe GeoSphere Austria, ki ga skupaj upravljajo še ARSO in "
     "hrvaški DHMZ. Ima mrežo 1 km, deluje od junija 2026 in pokriva tudi Slovenijo. Prikazujemo njegov "
     "kontrolni tek; ansambel (16 članov) rišemo kot pas negotovosti (10.–90. percentil). Prej smo kazali "
     "AROME z mrežo 2,5 km, ki ga je GeoSphere 4. 11. 2026 ugasnil. Ocene v arhivu naših preverjanj "
     "še nima, zato ne trdimo, da je v dolini boljši od drugih: ocena sledi, ko naberemo dovolj razrešenih dni."),
    ("Zakaj se modeli razlikujejo?",
     "Imajo različno ločljivost mreže (ECMWF ~25 km, ICON-EU ~6,5 km, ICON-D2 ~2 km, C-LAEF 1 km), različne "
     "začetne pogoje in različne fizikalne parametrizacije. Dno ozke doline je pod mrežno celico skoraj "
     "neviden detajl, zato je razlika največja pri nočni temperaturi in pri padavinah."),
    ("Je to uradna napoved?",
     "Ne. Gre za neposredne izhode modelov, ne za napoved forecasterja; za ukrepanje veljata ARSO in "
     "opozorila URSZR."),
    ("Kako pogosto se podatki osvežijo?",
     "Ob vsakem nalaganju strani se prenese zadnji dostopni tek vsakega modela. Modeli se osvežujejo "
     "na nekaj ur (C-LAEF na 3 ure, ICON-D2 pogosteje, ICON-EU in ECMWF redkeje). Ura teka C-LAEF je izpisana pod grafom."),
]

CSS = """<style>
html.okvir{--pm1:#0369a1;--pm2:#b45309;--pm3:#a21caf;--pm4:#5b4bc4;--pm5:#047857}
html.okvir[data-theme=dark]{--pm1:#38bdf8;--pm2:#f59e0b;--pm3:#e879f9;--pm4:#a78bfa;--pm5:#34d399}
#pm-app{min-height:44rem}#pm-maps{min-height:70rem}
.pm-tabs,.pm-ctrl{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;margin:.7rem 0}
.okvir .ok-k :is(.pm-tabs,.pm-ctrl) button{min-height:44px;padding:0 1rem;border:1px solid var(--proga);border-radius:var(--r-pill);background:none;color:var(--text);font:600 .875rem/1 'Inter','Inter Fallback',sans-serif;cursor:pointer}
.okvir .ok-k .pm-tabs button[aria-pressed="true"]{background:var(--text);border-color:var(--text);color:var(--bg)}
.pm-tabs .pm-sep{width:1px;height:1.6rem;margin:0 .3rem;background:var(--proga)}
.pm-svg{display:block;width:100%;height:auto;touch-action:pan-y;color:var(--text)}.pm-svg text{font:500 12px 'Inter','Inter Fallback',sans-serif}
.pm-legend{display:flex;flex-wrap:wrap;gap:.2rem 1rem;margin:.5rem 0;font-size:.8125rem;color:var(--muted)}
.pm-legend i{display:inline-block;width:16px;height:0;margin-right:.4rem;border-top:3px solid var(--c);vertical-align:middle}.pm-legend i.crt{border-top-style:dashed}
.pm-legend i.band{height:10px;border:0;border-radius:2px;background:var(--c);opacity:.35}
.pm-read{display:flex;flex-wrap:wrap;gap:.1rem .9rem;min-height:4.6em;margin:.3rem 0;font-size:.875rem;line-height:1.5;color:var(--muted);align-content:flex-start}.pm-read>*{flex:none}.pm-read b{color:var(--text)}
.okvir main .ok-k .pm-note{margin:.4rem 0 0;font-size:.8125rem;line-height:1.5;color:var(--muted)}
.pm-g{display:grid;grid-template-columns:minmax(0,1fr);gap:1rem 2rem}.pm-pika{display:inline-block;width:.7em;height:.7em;margin-right:.4em;border-radius:50%;background:var(--c)}
.pm-g .stats th{font-weight:500}.okvir .ok-k .stats.st :is(th,td)+:is(th,td){padding-left:.6rem;padding-right:0;text-align:right;white-space:nowrap}
.okvir .ok-k .stats.st th:first-child{min-width:5.3rem;overflow-wrap:normal}
.okvir .ok-k .stats.bes :is(th,td){padding-right:1rem;text-align:left;vertical-align:top;font-weight:400}.okvir .ok-k .stats.bes tr:first-child th,.okvir .ok-k .stats.bes th:first-child{font-weight:600;color:var(--text)}
.pm-maps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}.pm-map{position:relative;min-width:0}
.pm-map canvas{display:block;width:100%;height:auto;border-radius:var(--r-sm);background:#3b4a57;touch-action:pan-y}
.okvir main .ok-k .pm-map-t{margin:0 0 .3rem;font-size:.8125rem;font-weight:600;line-height:1.3;color:var(--text)}
.pm-ctrl input[type=range]{flex:1;min-width:9rem;height:44px;accent-color:var(--c-accent)}.pm-ctrl button svg{display:block;width:16px;height:16px;fill:currentColor}.pm-ctrl strong{min-width:12.5rem;font-size:.9375rem}
.pm-scale{display:flex;height:12px;margin:.8rem 0 .25rem;overflow:hidden;border-radius:4px}.pm-scale i{flex:1}
.pm-scale-l{display:flex;justify-content:space-between;font-size:.8125rem;color:var(--muted)}
@media (max-width:600px){.pm-maps{grid-template-columns:minmax(0,1fr)}#pm-maps{min-height:86rem}#pm-app{min-height:60rem}.pm-read{min-height:9.2em;flex-direction:column}.pm-tabs .pm-sep{width:100%;height:0;margin:0}.okvir .ok-k .pm-tabs button{padding:0 .85rem}
  .okvir .stats.bes tr{display:block;padding:.6rem 0;border-bottom:1px solid var(--card-border)}.okvir .stats.bes tr:first-child{display:none}.okvir .ok-k .stats.bes :is(th,td){display:inline;padding:0;border:0}.okvir .ok-k .stats.bes th:first-child{display:block}.okvir .stats.bes :is(th,td)+:is(th,td):not(:last-child)::after{content:" · "}
  .pm-g .stats{font-size:.8125rem}.okvir .ok-k .pm-g .stats :is(th,td){padding:.5rem 0}.okvir .ok-k .pm-g .stats.st :is(th,td)+:is(th,td){padding-left:.4rem}.okvir .ok-k .pm-g .stats :is(th,td):first-child{padding-left:0}}
@media (min-width:1100px){.pm-g{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr)}.pm-maps{grid-template-columns:repeat(4,minmax(0,1fr))}#pm-app{min-height:33rem}#pm-maps{min-height:29rem}}
</style>"""

JS = r"""<script>
(function(){
  var LAT=%LAT%, LON=%LON%;
  var root=document.getElementById("pm-app"); if(!root) return;
  var MODELS=[
    {id:"icon_d2",label:"ICON-D2",col:"var(--pm1)"},
    {id:"icon_eu",label:"ICON-EU",col:"var(--pm2)"},
    {id:"ecmwf_ifs",label:"ECMWF IFS 9 km",col:"var(--pm3)"},
    {id:"ecmwf_ifs025",label:"ECMWF IFS 25 km",col:"var(--pm4)",crt:1},
    {id:"claef",label:"C-LAEF 1 km (GeoSphere)",col:"var(--pm5)"}
  ];
  var VARS={
    temp:{label:"Temperatura",unit:"°C",d:1},
    rain:{label:"Padavine (skupaj)",unit:"mm",d:1},
    gust:{label:"Sunki vetra",unit:"km/h",d:0},
    cloud:{label:"Oblačnost",unit:"%",d:0}
  };
  var state={v:"temp",h:48,data:null,info:{}};
  var TZ="Europe/Ljubljana";
  var HOURF=new Intl.DateTimeFormat("en-GB",{timeZone:TZ,hour:"2-digit",hourCycle:"h23"});

  function fmtT(ms,o){ return new Date(ms).toLocaleString("sl-SI",Object.assign({timeZone:TZ},o)); }
  function hhmm(ms){ return fmtT(ms,{hour:"numeric",minute:"2-digit"}).replace(":","."); }
  function dayLbl(ms){ return fmtT(ms,{weekday:"short",day:"numeric",month:"numeric"}); }
  function f(x,d){ return x==null||isNaN(x)?"—":x.toFixed(d).replace(".",",").replace("-","−"); }
  function pad(n){ return (n<10?"0":"")+n; }
  function get(url){
    return fetch(url,{cache:"no-store"}).then(function(r){ if(!r.ok) throw new Error(r.status); return r.json(); });
  }

  // ── viri ────────────────────────────────────────────────────────────────
  // Skupna oblika: data[id] = {t:[ms], temp:[], rain:[], gust:[], cloud:[], lo:[], hi:[]}
  function loadOpenMeteo(){
    var u="https://api.open-meteo.com/v1/forecast?latitude="+LAT+"&longitude="+LON+
      "&hourly=temperature_2m,precipitation,wind_gusts_10m,cloud_cover"+
      "&models=icon_d2,icon_eu,ecmwf_ifs,ecmwf_ifs025&forecast_days=3&timezone=UTC";
    return get(u).then(function(j){
      var H=j.hourly, t=H.time.map(function(s){ return Date.parse(s+":00Z"); }), out={};
      ["icon_d2","icon_eu","ecmwf_ifs","ecmwf_ifs025"].forEach(function(m){
        out[m]={t:t,temp:H["temperature_2m_"+m],rain:H["precipitation_"+m],
                gust:H["wind_gusts_10m_"+m],cloud:H["cloud_cover_"+m]};
      });
      return out;
    });
  }
  // C-LAEF AlpeAdria 1 km (GeoSphere). Parametri v2: tp = padavine v zadnji uri (mm, ne kumulativa),
  // 2t, 10fg = sunek v m/s, tcc v %. Ansambel: 2t_p10/2t_p90. Prva ura teka je pri tp NaN (null).
  function loadClaef(){
    var base="https://dataset.api.hub.geosphere.at/v1/timeseries/forecast/";
    var ll="?lat_lon="+LAT+","+LON+"&output_format=geojson&parameters=";
    function par(j){ return j.features[0].properties.parameters; }
    var res={};
    return get(base+"nwp-v2-1h-1km"+ll+"2t,tp,10fg,tcc").then(function(j){
      var P=par(j), t=j.timestamps.map(Date.parse);
      var rain=P.tp.data.map(function(v){ return v==null?null:Math.max(0,v); });
      var gust=P["10fg"].data.map(function(v){ return v==null?null:v*3.6; });
      res={t:t,temp:P["2t"].data,rain:rain,gust:gust,cloud:P.tcc.data};
      state.info.claefRun=Date.parse(j.reference_time);
      // ansambel: pas negotovosti za temperaturo (drugi, zaporedni klic)
      return get(base+"ensemble-v2-1h-1km"+ll+"2t_p10,2t_p90").then(function(e){
        var Q=par(e), m={};
        e.timestamps.forEach(function(s,i){ m[Date.parse(s)]=[Q["2t_p10"].data[i],Q["2t_p90"].data[i]]; });
        res.lo=res.t.map(function(x){ return m[x]?m[x][0]:null; });
        res.hi=res.t.map(function(x){ return m[x]?m[x][1]:null; });
        return res;
      }).catch(function(){ return res; });
    });
  }

  // ── izračuni ────────────────────────────────────────────────────────────
  function windowIdx(s){ // indeksi ur v oknu [naslednja polna ura, +h]
    var start=Math.ceil(Date.now()/3600000)*3600000, end=start+state.h*3600000, ix=[];
    s.t.forEach(function(x,i){ if(x>=start&&x<=end) ix.push(i); });
    return ix;
  }
  function series(m,v){
    var s=state.data[m]; if(!s) return null;
    var ix=windowIdx(s), pts=[], run=0;
    ix.forEach(function(i){
      var y=s[v][i]; if(y==null||isNaN(y)){ return; }
      if(v==="rain"){ run+=y; y=run; }
      pts.push({t:s.t[i],y:y,lo:s.lo?s.lo[i]:null,hi:s.hi?s.hi[i]:null});
    });
    return pts.length>1?pts:null;
  }
  function stats(m){
    var s=state.data[m]; if(!s) return null;
    var ix=windowIdx(s); if(!ix.length) return null;
    function col(k){ return ix.map(function(i){ return s[k][i]; }).filter(function(x){ return x!=null&&!isNaN(x); }); }
    var T=col("temp"),R=col("rain"),G=col("gust"),C=col("cloud");
    return {tmax:T.length?Math.max.apply(null,T):null, tmin:T.length?Math.min.apply(null,T):null,
      rain:R.length?R.reduce(function(a,b){return a+b;},0):null,
      gust:G.length?Math.max.apply(null,G):null,
      cloud:C.length?C.reduce(function(a,b){return a+b;},0)/C.length:null,
      n:ix.length};
  }

  function sirina(){ var g=root.querySelector(".pm-gr"); return g?g.clientWidth:(matchMedia("(min-width:1100px)").matches?(root.clientWidth-32)*.59:root.clientWidth); }   // 1 enota = 1 px, sicer so napisi na telefonu pod 12 px

  // ── izris ───────────────────────────────────────────────────────────────
  function chart(){
    var v=state.v, all=[], hasBand=false;
    MODELS.forEach(function(m){
      var p=series(m.id,v); if(!p) return;
      all.push({m:m,p:p});
      if(v==="temp"&&m.id==="claef"&&p[0].lo!=null) hasBand=true;
    });
    if(!all.length) return '<p class="pm-note">Ni podatkov za izbrano okno.</p>';
    var W=Math.max(280,Math.round(sirina())),H=W<500?270:340,L=38,R=8,T=12,B=38, pw=W-L-R, ph=H-T-B;
    var t0=Infinity,t1=-Infinity,lo=Infinity,hi=-Infinity;
    all.forEach(function(a){ a.p.forEach(function(q){
      t0=Math.min(t0,q.t); t1=Math.max(t1,q.t);
      lo=Math.min(lo,q.y); hi=Math.max(hi,q.y);
      if(hasBand&&a.m.id==="claef"&&q.lo!=null){ lo=Math.min(lo,q.lo); hi=Math.max(hi,q.hi); }
    }); });
    if(v==="rain"||v==="gust") lo=0;
    if(v==="cloud"){ lo=0; hi=100; }
    if(hi-lo<(v==="rain"?1:2)) hi=lo+(v==="rain"?1:2);
    var kor=v==="cloud"?25:[.2,.5,1,2,5,10,20,50].filter(function(k){ return (hi-lo)/k<=5; })[0]||100;   // okrogle oznake osi
    if(v==="temp") lo=Math.floor(lo/kor)*kor; hi=Math.ceil((hi-lo)/kor-1e-6)*kor+lo;
    function X(t){ return L+pw*(t-t0)/(t1-t0); }
    function Y(y){ return T+ph*(1-(y-lo)/(hi-lo)); }
    var svg='<svg class="pm-svg" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+VARS[v].label+
      ' po modelih za naslednjih '+state.h+' ur" id="pm-svg">';
    for(var i=0;lo+i*kor<=hi+1e-6;i++){
      var yv=lo+i*kor;
      svg+='<line x1="'+L+'" y1="'+Y(yv)+'" x2="'+(W-R)+'" y2="'+Y(yv)+'" stroke="currentColor" stroke-opacity=".1"/>'+
        '<text x="'+(L-6)+'" y="'+(Y(yv)+4)+'" text-anchor="end" fill="currentColor" fill-opacity=".65">'+
        f(yv,kor<1?1:0)+'</text>';
    }
    if(v==="temp"&&lo<0&&hi>0) svg+='<line x1="'+L+'" y1="'+Y(0)+'" x2="'+(W-R)+'" y2="'+Y(0)+'" stroke="currentColor" stroke-opacity=".35" stroke-dasharray="3,3"/>';
    // oznake časa: vsakih 6 ur (lokalni čas), ob polnoči dan
    var step=state.h>24?(W<500?12:6):(W<500?6:3);
    for(var tt=Math.ceil(t0/3600000)*3600000;tt<=t1;tt+=3600000){
      var h=+HOURF.format(new Date(tt));
      if(h%step) continue;
      svg+='<line x1="'+X(tt)+'" y1="'+T+'" x2="'+X(tt)+'" y2="'+(T+ph)+'" stroke="currentColor" stroke-opacity="'+(h===0?.22:.06)+'"/>'+
        '<text x="'+X(tt)+'" y="'+(H-22)+'" text-anchor="middle" fill="currentColor" fill-opacity=".65">'+pad(h)+'</text>';
      if(h===0&&X(tt)>34&&X(tt)<W-34) svg+='<text x="'+X(tt)+'" y="'+(H-5)+'" text-anchor="middle" fill="currentColor" fill-opacity=".8">'+dayLbl(tt)+'</text>';
    }
    all.forEach(function(a){
      if(hasBand&&a.m.id==="claef"){
        var up=[],dn=[];
        a.p.forEach(function(q){ if(q.lo!=null){ up.push(X(q.t)+","+Y(q.hi)); dn.unshift(X(q.t)+","+Y(q.lo)); } });
        if(up.length>1) svg+='<polygon points="'+up.concat(dn).join(" ")+'" fill="'+a.m.col+'" fill-opacity=".16"/>';
      }
      var d=a.p.map(function(q){ return X(q.t)+","+Y(q.y); }).join(" ");
      svg+='<polyline points="'+d+'" fill="none" stroke="'+a.m.col+'" stroke-width="2.4"'+(a.m.crt?' stroke-dasharray="7 5"':'')+' stroke-linejoin="round" stroke-linecap="round"/>';
    });
    svg+='<line id="pm-cur" x1="0" y1="'+T+'" x2="0" y2="'+(T+ph)+'" stroke="currentColor" stroke-opacity=".5" visibility="hidden"/></svg>';
    var leg='<div class="pm-legend">'+all.map(function(a){
      return '<span><i'+(a.m.crt?' class="crt"':'')+' style="--c:'+a.m.col+'"></i>'+a.m.label+'</span>'; }).join("")+
      (hasBand?'<span><i class="band" style="--c:var(--pm5)"></i>razpon ansambla C-LAEF (10.–90. percentil)</span>':'')+'</div>';
    root._geo={all:all,X:X,t0:t0,t1:t1,L:L,pw:pw,W:W};
    return svg+leg+'<div class="pm-read" id="pm-read"></div>';
  }
  function attachHover(){
    var svg=document.getElementById("pm-svg"); if(!svg||!root._geo) return;
    var g=root._geo, cur=document.getElementById("pm-cur"), rd=document.getElementById("pm-read");
    function move(e){
      var r=svg.getBoundingClientRect(), px=(e.clientX-r.left)/r.width*g.W;
      var t=g.t0+(px-g.L)/g.pw*(g.t1-g.t0);
      kazi(Math.round(t/3600000)*3600000);
    }
    function kazi(t){
      if(t<g.t0||t>g.t1) return;
      cur.setAttribute("x1",g.X(t)); cur.setAttribute("x2",g.X(t)); cur.setAttribute("visibility","visible");
      var parts=g.all.map(function(a){
        var q=a.p.filter(function(z){ return z.t===t; })[0];
        return '<span><i class="pm-pika" style="--c:'+a.m.col+'"></i>'+a.m.label+' <b>'+(q?f(q.y,VARS[state.v].d)+"\u00a0"+VARS[state.v].unit:"—")+'</b></span>';
      });
      rd.innerHTML='<span>'+dayLbl(t)+' ob '+hhmm(t)+'</span>'+parts.join('');
    }
    kazi(g.t0); svg.addEventListener("pointermove",move); svg.addEventListener("pointerdown",move);
  }

  function table(){
    var rows="", S={}, ids=[];
    MODELS.forEach(function(m){ var s=stats(m.id); if(s){ S[m.id]=s; ids.push(m.id); } });
    if(!ids.length) return "";
    function cell(x,d,u){ return '<td>'+(x==null?"—":f(x,d)+"\u00a0"+u)+'</td>'; }
    MODELS.forEach(function(m){
      var s=S[m.id]; if(!s) return;
      rows+='<tr><th><i class="pm-pika" style="--c:'+m.col+'"></i>'+m.label+'</th>'+
        cell(s.tmin,1,"°C")+cell(s.tmax,1,"°C")+cell(s.rain,1,"mm")+cell(s.gust,0,"km/h")+cell(s.cloud,0,"%")+'</tr>';
    });
    function spread(k){
      var a=ids.map(function(i){ return S[i][k]; }).filter(function(x){ return x!=null; });
      return a.length>1?Math.max.apply(null,a)-Math.min.apply(null,a):null;
    }
    var st=spread("tmax"), sn=spread("tmin"), sr=spread("rain");
    rows+='<tr><th>Razpon med modeli</th>'+cell(sn,1,"°C")+cell(st,1,"°C")+cell(sr,1,"mm")+cell(spread("gust"),0,"km/h")+cell(spread("cloud"),0,"%")+'</tr>';
    if(st!=null&&sr!=null){
      var tw=st<=1?"se ujemajo":(st<=2.5?"se zmerno razhajajo":"se močno razhajajo");
      var rr=Math.max.apply(null,ids.map(function(i){ return S[i].rain||0; }));
      var rw=rr<0.5?"Noben model ne napoveduje pomembnih padavin."
        :(sr<=Math.max(1,rr*0.35)?"Modeli se pri padavinah v glavnem strinjajo ("+f(rr,1)+" mm najvišja vsota)."
        :"Pri padavinah se modeli razhajajo ("+f(Math.min.apply(null,ids.map(function(i){return S[i].rain||0;})),1)+"–"+f(rr,1)+" mm): količina in čas sta negotova.");
document.getElementById("pm-odg").innerHTML='Pri najvišji temperaturi modeli <b>'+tw+'</b>. '+rw;
      document.getElementById("pm-raz1").textContent=f(st,1);
      document.getElementById("pm-ur").textContent=state.h;
    }
    return '<div class="table-scroll" tabindex="0" role="region" aria-label="Povzetek po modelih"><table class="stats st"><tr><th>Naslednjih '+state.h+' ur</th><th>Najnižja</th><th>Najvišja</th><th>Padavine</th><th>Sunek</th><th>Oblačnost</th></tr>'+rows+'</table></div>';
  }

  function render(){
    var tabs='<div class="pm-tabs" role="group" aria-label="Spremenljivka">'+
      Object.keys(VARS).map(function(k){ return '<button type="button" data-v="'+k+'" aria-pressed="'+(state.v===k)+'">'+VARS[k].label+'</button>'; }).join("")+
      '<span class="pm-sep"></span>'+
      [24,48].map(function(h){ return '<button type="button" data-h="'+h+'" aria-pressed="'+(state.h===h)+'">'+h+' ur</button>'; }).join("")+'</div>';
    var inf=[], fails=state.info.fail||[];
    if(state.info.claefRun) inf.push("Tek C-LAEF: "+dayLbl(state.info.claefRun)+" "+hhmm(state.info.claefRun)+".");
    inf.push("Ure so po slovenskem času.");
    if(fails.length) inf.push("Ni dosegljivo: "+fails.join(", ")+".");
    root.innerHTML=tabs+'<div class="pm-g"><div class="pm-gr">'+chart()+'</div><div>'+table()+'<p class="pm-note">Pod grafom so vrednosti za uro, označeno z navpično črto; premaknete jo z dotikom ali kazalcem. '+inf.join(" ")+' Pri oblačnosti je povprečje obdobja, pri sunku najvišja vrednost.</p></div></div>';
    attachHover();
    Array.prototype.forEach.call(root.querySelectorAll("button"),function(b){
      b.addEventListener("click",function(){
        if(b.dataset.v) state.v=b.dataset.v; if(b.dataset.h) state.h=+b.dataset.h; render();
        var n=root.querySelector(b.dataset.v?'[data-v="'+b.dataset.v+'"]':'[data-h="'+b.dataset.h+'"]'); if(n) n.focus();
      });
    });
  }

  root.textContent="Nalagam napovedi modelov …";
  state.data={}; state.info.fail=[];
  var jobs=[
    loadOpenMeteo().then(function(o){ Object.keys(o).forEach(function(k){ state.data[k]=o[k]; }); })
      .catch(function(){ state.info.fail.push("ICON-D2, ICON-EU, ECMWF (Open-Meteo)"); }),
    loadClaef().then(function(o){ state.data.claef=o; })
      .catch(function(){ state.info.fail.push("C-LAEF (GeoSphere)"); })
  ];
  Promise.all(jobs).then(function(){
    if(!Object.keys(state.data).length){ root.textContent=document.getElementById("pm-odg").textContent="Napovedi modelov trenutno niso dosegljive. Poskusite znova čez nekaj minut."; return; }
    render();
    var cas, sir=innerWidth; addEventListener("resize",function(){ clearTimeout(cas); cas=setTimeout(function(){ if(innerWidth!==sir){ sir=innerWidth; render(); } },150); });
  });
})();
</script>""".replace("%LAT%", str(LAT)).replace("%LON%", str(LON))


MAP_JS = r"""<script>
(function(){
  var root=document.getElementById("pm-maps"); if(!root) return;
  var SLO=%SLO%;
  var PROXY="%PROXY%", TZ="Europe/Ljubljana";
  var ORDER=["icon_d2","icon_eu","ecmwf_ifs025","claef"];
  var CITIES=[["Ljubljana",14.506,46.056],["Maribor",15.646,46.554],["Celje",15.26,46.231],["Koper",13.73,45.548],
              ["Murska Sobota",16.166,46.658],["Rečica",14.921,46.326]];
  // Lestvice: ColorBrewer YlGnBu (padavine), RdYlBu obrnjen (temperatura), YlOrRd (sunki).
  var PAL={
    p:{lbl:"Skupne padavine",unit:"mm",d:1,bins:[0.2,1,2,5,10,20,40,80,150],
       cols:["#ffffcc","#c7e9b4","#7fcdbb","#41b6c4","#1d91c0","#225ea8","#253494","#081d58","#4a1486"]},
    g:{lbl:"Najvišji sunek",unit:"km/h",d:0,bins:[20,30,40,50,60,80,100,120],
       cols:["#ffffb2","#fed976","#feb24c","#fd8d3c","#fc4e2a","#e31a1c","#bd0026","#800026","#4d004b"]},
    t:{lbl:"Temperatura",unit:"°C",d:1,stops:["#4575b4","#91bfdb","#e0f3f8","#ffffbf","#fee090","#fc8d59","#d73027"]}
  };
  var S={tocka:[14.921,46.326],v:"p",k:0,data:null,play:null,cv:{}};
  function f(x,d){ return x==null||isNaN(x)?"—":x.toFixed(d).replace(".",",").replace("-","−"); }
  function hex(c){ return [parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)]; }
  function lerp(a,b,u){ return [a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u]; }
  function colorFor(v,range){
    var P=PAL[S.v];
    if(S.v==="t"){
      var u=Math.max(0,Math.min(1,(v-range[0])/(range[1]-range[0])))*(P.stops.length-1), i=Math.min(P.stops.length-2,Math.floor(u));
      return lerp(hex(P.stops[i]),hex(P.stops[i+1]),u-i);
    }
    var n=0; while(n<P.bins.length&&v>=P.bins[n]) n++;
    if(S.v==="p") return n===0?null:hex(P.cols[n-1]);   // pod 0,2 mm = suho, brez barve
    return hex(P.cols[n]);
  }
  function tempRange(){
    var lo=1e9,hi=-1e9;
    ORDER.forEach(function(id){ var m=S.data.models[id]; if(!m) return; m.t[S.k].forEach(function(x){ if(x!=null){ lo=Math.min(lo,x); hi=Math.max(hi,x);} }); });
    lo=Math.floor(lo/2)*2; hi=Math.ceil(hi/2)*2; if(hi-lo<6) hi=lo+6; return [lo,hi];
  }
  function inSlo(lon,lat){
    var ins=false; for(var i=0,j=SLO.length-1;i<SLO.length;j=i++){
      var xi=SLO[i][0],yi=SLO[i][1],xj=SLO[j][0],yj=SLO[j][1];
      if(((yi>lat)!==(yj>lat))&&(lon<(xj-xi)*(lat-yi)/(yj-yi)+xi)) ins=!ins; }
    return ins;
  }
  function trimPast(d,now){   // pretekli koraki odpadejo, padavine se štejejo od novega začetka (kopija _mmTrim v app.js)
    var n=Math.max(0,Math.min(d.steps-1,Math.floor((now-d.t0)/(d.stepH*3600000))));
    if(!n) return d;
    Object.keys(d.models).forEach(function(id){ var m=d.models[id];
      Object.keys(m).forEach(function(f){ if(!Array.isArray(m[f])) return;
        var base=f==="p"?m.p[n-1]:null;
        m[f]=m[f].slice(n).map(function(row){ return base&&row?row.map(function(v,i){ return v==null||base[i]==null?null:Math.max(0,+(v-base[i]).toFixed(1)); }):row; }); }); });
    d.t0+=n*d.stepH*3600000; d.steps-=n; return d;
  }
  function geo(){
    var D=S.data, W=D.nx, H=D.ny, lon1=D.lon0+(W-1)*D.d, lat1=D.lat0+(H-1)*D.d;
    var cs=Math.cos(46.2*Math.PI/180), wpx=360, hpx=Math.round(wpx*(lat1-D.lat0)/((lon1-D.lon0)*cs));
    return {W:W,H:H,lon0:D.lon0,lat0:D.lat0,lon1:lon1,lat1:lat1,w:wpx,h:hpx};
  }
  function sample(arr,G,lon,lat){      // bilinearno; null, če manjka kateri koli kot
    var D=S.data, fx=(lon-D.lon0)/D.d, fy=(lat-D.lat0)/D.d;
    var x0=Math.max(0,Math.min(G.W-2,Math.floor(fx))), y0=Math.max(0,Math.min(G.H-2,Math.floor(fy)));
    var u=fx-x0, w=fy-y0, a=arr[y0*G.W+x0], b=arr[y0*G.W+x0+1], c=arr[(y0+1)*G.W+x0], d=arr[(y0+1)*G.W+x0+1];
    if(a==null||b==null||c==null||d==null) return null;
    return (a*(1-u)+b*u)*(1-w)+(c*(1-u)+d*u)*w;
  }
  function draw(id){
    var m=S.data.models[id], cv=S.cv[id]; if(!cv) return;
    var G=geo(), dpr=Math.min(2,window.devicePixelRatio||1);
    cv.width=G.w*dpr; cv.height=G.h*dpr;
    var ctx=cv.getContext("2d"); ctx.setTransform(dpr,0,0,dpr,0,0);
    var arr=m[S.v][S.k], rng=S.v==="t"?tempRange():null;
    var img=ctx.createImageData(G.w*dpr,G.h*dpr);
    for(var y=0;y<G.h*dpr;y++) for(var x=0;x<G.w*dpr;x++){
      var lon=G.lon0+(x/(G.w*dpr-1))*(G.lon1-G.lon0), lat=G.lat1-(y/(G.h*dpr-1))*(G.lat1-G.lat0);
      var v=sample(arr,G,lon,lat), i=(y*G.w*dpr+x)*4;
      if(v==null) continue;
      var c=colorFor(v,rng); if(!c) continue;
      var out=!inSlo(lon,lat);
      img.data[i]=c[0]; img.data[i+1]=c[1]; img.data[i+2]=c[2]; img.data[i+3]=out?110:235;
    }
    ctx.putImageData(img,0,0);
    function px(lon,lat){ return [(lon-G.lon0)/(G.lon1-G.lon0)*G.w,(G.lat1-lat)/(G.lat1-G.lat0)*G.h]; }
    ctx.beginPath(); SLO.forEach(function(p,i){ var q=px(p[0],p[1]); i?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1]); });
    ctx.closePath(); ctx.strokeStyle="rgba(15,23,42,.7)"; ctx.lineWidth=2.6; ctx.stroke();
    ctx.strokeStyle="rgba(255,255,255,.9)"; ctx.lineWidth=1; ctx.stroke();
    ctx.font="600 12px Inter, sans-serif"; ctx.textBaseline="middle";
    CITIES.forEach(function(c){ var q=px(c[1],c[2]); ctx.beginPath(); ctx.arc(q[0],q[1],c[0]==="Rečica"?3.4:2,0,6.3);
      ctx.fillStyle=c[0]==="Rečica"?"#fff":"rgba(255,255,255,.8)"; ctx.fill(); ctx.strokeStyle="#0f172a"; ctx.lineWidth=1; ctx.stroke();
      ctx.fillStyle="#fff"; ctx.shadowColor="#000"; ctx.shadowBlur=3; var des=q[0]>G.w-90; ctx.textAlign=des?"end":"start"; ctx.fillText(c[0],q[0]+(des?-6:6),q[1]); ctx.textAlign="start"; ctx.shadowBlur=0; });
    if(cv._cur){ var q=px(cv._cur[0],cv._cur[1]); ctx.beginPath(); ctx.arc(q[0],q[1],5,0,6.3); ctx.strokeStyle="#fff"; ctx.lineWidth=1.5; ctx.stroke(); }
    var nn=arr.filter(function(x){ return x!=null; }).length;
    cv.setAttribute("aria-label",m.label+": "+PAL[S.v].lbl+", "+(nn?"podatki na voljo":"ni podatkov za to uro"));
    cv._nodata=!nn;
    if(!nn){ ctx.fillStyle="rgba(15,23,42,.7)"; ctx.fillRect(0,0,G.w,G.h); ctx.fillStyle="#fff"; ctx.font="13px Inter, sans-serif"; ctx.textAlign="center";
      ctx.fillText("ni podatkov za to uro (model sega krajše)",G.w/2,G.h/2); ctx.textAlign="start"; }
  }
  function scaleHtml(){
    var P=PAL[S.v], cols, labs;
    if(S.v==="t"){ var r=tempRange(); cols=P.stops; labs=[r[0],r[1]].map(function(x){ return f(x,0)+"\u00a0°C"; }); }
    else { cols=P.cols; labs=[0,P.bins[P.bins.length-1]+"+"]; }
    return '<div class="pm-scale">'+cols.map(function(c){ return '<i style="background:'+c+'"></i>'; }).join("")+'</div>'+
      '<div class="pm-scale-l"><span>'+(S.v==="t"?labs[0]:(S.v==="p"?"0,2":"0"))+'</span><span>'+PAL[S.v].lbl+' ('+P.unit+')</span><span>'+labs[1]+'</span></div>';
  }
  function when(k){ var t=S.data.t0+(k+1)*S.data.stepH*3600000;
    return new Date(t).toLocaleString("sl-SI",{timeZone:TZ,weekday:"short",hour:"numeric",minute:"2-digit"}).replace(":","."); }
  function readout(lon,lat){
    var G=geo(), parts=ORDER.map(function(id){ var m=S.data.models[id]; if(!m) return null;
      var v=sample(m[S.v][S.k],G,lon,lat); return '<span>'+m.label+' <b>'+(v==null?"—":f(v,PAL[S.v].d)+"\u00a0"+PAL[S.v].unit)+'</b></span>'; }).filter(Boolean);
    document.getElementById("pm-map-read").innerHTML="<span>"+lat.toFixed(2).replace(".",",")+"° s. š., "+lon.toFixed(2).replace(".",",")+"° v. d.</span>"+parts.join("");
  }
  function drawAll(){
    ORDER.forEach(draw);
    document.getElementById("pm-map-when").textContent=(S.v==="p"?"od "+when(-1)+" do ":"")+when(S.k);
    document.getElementById("pm-map-scale").innerHTML=scaleHtml();
    readout(S.tocka[0],S.tocka[1]);
  }
  var IGRAJ='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg>', STOJ='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg>';
  function build(){
    var D=S.data;
    var run=D.models.claef&&D.models.claef.run?" Tek C-LAEF: "+new Date(D.models.claef.run).toLocaleString("sl-SI",{timeZone:TZ,hour:"numeric",minute:"2-digit"}).replace(":",".")+".":"";
    var fail=(D.failed&&D.failed.length)?" Ni dosegljivo: "+D.failed.join(", ")+".":"";
    root.innerHTML=
      '<div class="pm-tabs" role="group" aria-label="Spremenljivka na karti">'+
        ["p","t","g"].map(function(k){ return '<button type="button" data-mv="'+k+'" aria-pressed="'+(S.v===k)+'">'+PAL[k].lbl+'</button>'; }).join("")+'</div>'+
      '<div class="pm-ctrl"><button type="button" id="pm-play" aria-label="Predvajaj">'+(S.play?STOJ:IGRAJ)+'</button>'+
        '<input type="range" id="pm-slider" min="0" max="'+(D.steps-1)+'" value="'+S.k+'" aria-label="Ura napovedi">'+
        '<strong id="pm-map-when"></strong></div>'+
      '<div class="pm-maps">'+ORDER.filter(function(id){ return D.models[id]; }).map(function(id){
        return '<div class="pm-map"><p class="pm-map-t">'+D.models[id].label+'</p><canvas id="pm-cv-'+id+'" role="img"></canvas></div>'; }).join("")+'</div>'+
      '<div id="pm-map-scale"></div>'+
      '<div class="pm-read" id="pm-map-read"></div>'+
      '<p class="pm-note">Pod lestvico so vrednosti za izbrano točko (na začetku Rečica); drugo izberete z dotikom karte. Mreža 0,1° (okoli 8 × 11 km), korak 3 ure. Prikaz je pregled vzorca, ne zamenjava za modele v polni ločljivosti (ICON-D2 2 km, C-LAEF 1 km).'+run+fail+' Nastalo '+
      new Date(D.generated).toLocaleString("sl-SI",{timeZone:TZ,hour:"numeric",minute:"2-digit"}).replace(":",".")+'.</p>';
    ORDER.forEach(function(id){
      var cv=document.getElementById("pm-cv-"+id); if(!cv) return; S.cv[id]=cv;
      function mv(e){
        var r=cv.getBoundingClientRect(), G=geo(),
            lon=G.lon0+(e.clientX-r.left)/r.width*(G.lon1-G.lon0), lat=G.lat1-(e.clientY-r.top)/r.height*(G.lat1-G.lat0);
        ORDER.forEach(function(o){ if(S.cv[o]) S.cv[o]._cur=[lon,lat]; }); S.tocka=[lon,lat]; drawAll();
      }
      cv.addEventListener("pointermove",mv); cv.addEventListener("pointerdown",mv);
    });
    Array.prototype.forEach.call(root.querySelectorAll("button[data-mv]"),function(b){
      b.addEventListener("click",function(){ S.v=b.dataset.mv; build(); root.querySelector('[data-mv="'+S.v+'"]').focus(); }); });
    var sl=document.getElementById("pm-slider");
    sl.addEventListener("input",function(){ S.k=+sl.value; drawAll(); });
    document.getElementById("pm-play").addEventListener("click",function(){
      if(S.play){ clearInterval(S.play); S.play=null; this.innerHTML=IGRAJ; this.setAttribute("aria-label","Predvajaj"); return; }
      var btn=this; btn.innerHTML=STOJ; btn.setAttribute("aria-label","Ustavi");
      S.play=setInterval(function(){ S.k=(S.k+1)%S.data.steps; document.getElementById("pm-slider").value=S.k; drawAll(); },700);
    });
    drawAll();
  }

  fetch(PROXY+"/modeli-karta.json").then(function(r){ if(!r.ok) throw new Error(r.status); return r.json(); })
    .then(function(d){ if(!d.models||!Object.keys(d.models).length) throw new Error("prazno"); S.data=trimPast(d,Date.now()); build(); })
    .catch(function(){ root.textContent="Karte modelov trenutno niso dosegljive. Primerjava za Rečico zgoraj deluje neodvisno."; });
})();
</script>""".replace("%SLO%", slo_poly_js()).replace("%PROXY%", PROXY)


def build_body():
    faq = ("  <h2>Pogosta vprašanja</h2>\n  <div class=\"faq\">\n" + "\n".join(
        f'    <details><summary>{q}</summary><p>{a}</p></details>' for q, a in FAQ) + "\n  </div>")
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Primerjava modelov", None)])}
{seo.stn_badge()}
  <h1 class="page-title">Primerjava vremenskih modelov za Rečico ob Savinji</h1>
  <p class="post-meta">ICON-D2 · ICON-EU · ECMWF IFS (9 in 25 km) · C-LAEF 1 km (GeoSphere) — zadnji tek vsakega modela, v živo</p>
  <h2 id="ure">Napoved po urah, pet izhodov modelov</h2>
  <div id="pm-app" aria-live="polite">Nalagam napovedi modelov …</div>
  <h2 id="karte">Karte modelov za Slovenijo</h2>
  <p class="archive-intro">Isti trenutek na štirih kartah hkrati: povlecite drsnik, preklopite spremenljivko ali se dotaknite karte
  in preberite vrednost vseh modelov na isti točki. Padavine so skupne od začetka karte (ura je izpisana ob drsniku) do izbrane ure.</p>
  <div id="pm-maps">Nalagam karte modelov …</div>
{verified_table()}
  <h2>Kako brati primerjavo</h2>
  <p class="archive-intro">Isti kraj, isti čas, pet izhodov modelov. Kjer se črte ujemajo, je napoved zanesljiva;
  kjer se razhajajo, je negotova. Takrat se splača pogledati, kateri model je doslej v naši dolini
  držal bolje. Gre za neposredne izhode modelov, ne za uradno napoved.</p>
  <h2>Modeli v primerjavi</h2>
  <div class="table-scroll" tabindex="0"><table class="stats bes">
    <tr><th>Model</th><th>Izdajatelj</th><th>Mreža</th><th>Doseg</th></tr>
    <tr><th>ICON-D2</th><th>DWD (Nemčija)</th><td>~2 km</td><td>48 ur, Srednja Evropa</td></tr>
    <tr><th>ICON-EU</th><th>DWD (Nemčija)</th><td>~6,5 km</td><td>120 ur, Evropa</td></tr>
    <tr><th>ECMWF IFS 9 km</th><th>ECMWF</th><td>~9 km</td><td>10 dni, svet; prosti podatki z 2-urnim zamikom (od 20. 10. 2026)</td></tr>
    <tr><th>ECMWF IFS 25 km</th><th>ECMWF</th><td>~25 km</td><td>10 dni, svet</td></tr>
    <tr><th>C-LAEF AlpeAdria + ansambel</th><th>GeoSphere Austria, ARSO, DHMZ</th><td>1 km</td><td>60 ur, Alpe in okolica; nov tek vsake 3 ure</td></tr>
  </table></div>
  <p class="archive-intro">Vrednosti so za najbližjo mrežno celico točke postaje IREICA1 (Open-Meteo) oziroma
  za celico C-LAEF (1 km), ki ji leži najbliže. Nobena celica ne razloči dna ozke doline, zato modelska temperatura ponoči
  praviloma ni enaka izmerjeni — to meri <a href="/test-napovedi/">test napovedi</a>.
  Viri: Open-Meteo (open-meteo.com), ECMWF (podatke je treba navesti: ECMWF), GeoSphere Austria (data.hub.geosphere.at, licenca CC BY 4.0).</p>
{faq}
  <a class="back-link" href="/">← Nazaj na trenutno vreme</a>'''
    # število in stavek izračuna skripta iz živih napovedi; do takrat (in brez nje) stoji splošno pravilo
    return okvir.prenovi(body, ('<span id="pm-raz1">—</span>', "°C"), [("Napoved, ne meritev", None)],
                         '<span id="pm-odg">Kjer se modeli ujemajo, je napoved zanesljiva; kjer se razhajajo, je negotova.</span>',
                         kaj='Razlika med modeli pri najvišji temperaturi, naslednjih <span id="pm-ur">48</span> ur', siroko=("Napoved po urah", "Karte modelov"))


def main():
    title = "Primerjava vremenskih modelov za Rečico"
    desc = ("Napoved ICON-D2, ICON-EU, ECMWF in C-LAEF 1 km (GeoSphere) za Rečico ob Savinji drugo nad drugo: "
            "temperatura, padavine, sunki in oblačnost po urah, razpon med modeli in ocena, kateri model "
            "je v dolini doslej držal bolje.")
    schema = "\n".join([
        seo.webpage_schema(URL, title, desc, date_published=TODAY.isoformat()),
        seo.crumbs_schema([("Meteorec", "/"), ("Primerjava modelov", None)]),
        seo.faq_schema(FAQ),
    ])
    html_out = seo.page_shell(title, desc, URL, schema + "\n" + CSS, build_body() + "\n" + JS + "\n" + MAP_JS, okvir="fc")
    seo.write_page("primerjava-modelov/index.html", html_out, force=True)
    print("  → primerjava-modelov/index.html")


if __name__ == "__main__":
    main()
