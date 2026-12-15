/* Skupna logika strani za televizor (/tv/ in variante). Vsaka varianta ima svojo postavitev in slog; ID-ji elementov so skupna pogodba.
   Pisano v ES5 (brez async/await, puščic, const/let, Intl.hourCycle, AbortController): starejši televizijski brskalniki (Tizen, webOS) novejše skripte sploh ne razčlenijo. */
(function(){
'use strict';
window.__tv=1;
/* Zaščita pred zanko ponovnih zagonov (15. 12. 2026): če se stran v eni minuti zažene 8-krat ali več (televizor, ki se sam znova
   nalaga), ne kličemo vira in čez 10 min poskusimo znova. Zahteva localStorage; brez njega zaščita ne deluje. */
try{
  var _n=new Date().getTime(),_a=JSON.parse(localStorage.getItem('wx-tv-starts')||'[]').filter(function(t){return _n-t<60000;});
  _a.push(_n);localStorage.setItem('wx-tv-starts',JSON.stringify(_a.slice(-20)));
  var _u=+localStorage.getItem('wx-tv-loop-until')||0;
  if(_a.length>=8&&_n>=_u){_u=_n+10*60000;localStorage.setItem('wx-tv-loop-until',String(_u));}
  if(_n<_u){
    var _m=document.createElement('div');
    _m.style.cssText='position:fixed;left:0;top:0;right:0;bottom:0;z-index:99999;background:#0b1424;color:#fff;font:2rem/1.4 sans-serif;display:flex;align-items:center;justify-content:center;text-align:center;padding:2rem';
    _m.appendChild(document.createTextNode('Stran se je prehitro znova nalagala. Osveževanje je začasno ustavljeno; ponoven poskus čez nekaj minut.'));
    document.body.appendChild(_m);
    setTimeout(function(){location.reload();},Math.max(60000,_u-_n));
    return;
  }
}catch(_e){}
/* Viri podatkov po vrsti: najprej lastna domena (meteorec.si/tv-api/, worker route), nato workers.dev. Nekateri televizorji ali omrežja
   workers.dev ne dosežejo; ko prvi vir ne deluje (npr. pot še ni objavljena), skripta preklopi na drugega in si zapomni, kateri dela. */
var VER='v4';
var BASES=[],BERR=[];
function addBase(b){if(BASES.indexOf(b)<0)BASES.push(b);}
if(/(^|\.)meteorec\.si$/.test(location.hostname))addBase(location.origin+'/tv-api');
addBase('https://meteorec.si/tv-api');          // tudi ko je stran odprta z drugega naslova (npr. ibanezar.github.io)
addBase('https://weatherireica1.filip-eremita.workers.dev');
var bi=0;
function base(){return BASES[bi];}
function baseName(b){return b.indexOf('/tv-api')>0?'tv-api':'workers';}
function api(path,ms){
  function at(k){
    var j=(bi+k)%BASES.length;
    return jget(BASES[j]+path,ms).then(function(d){bi=j;BERR[j]='';return d;},function(e){BERR[j]=String((e&&e.message)||e).slice(0,24);if(k+1<BASES.length)return at(k+1);throw e;});
  }
  return at(0);
}
/* Diagnostika za zaslon (noga), dokler ni prve meritve: različica skripte, naslov strani in zadnja napaka po virih. */
function diagText(){
  var t=VER+' · '+location.host;
  for(var j=0;j<BASES.length;j++)t+=' · '+baseName(BASES[j])+': '+(BERR[j]||'čaka');
  return t;
}
var LAT=46.325779,LON=14.921137;
/* Varianta strani lahko izpusti poljuben element: manjkajoči id dobi odklopljen div, da pisanje vanj ne naredi nič. */
var NIL={};
function $(id){return document.getElementById(id)||(NIL[id]||(NIL[id]=document.createElement('div')));}
var B=document.body.dataset||{};
var lastErr='';
function noteErr(e){lastErr=String((e&&e.message)||e||'').slice(0,60);}
/* Velikost rem: 1920 × 1080 = 16 px. Nastavi jo skripta (CSS min() starejši brskalniki ne poznajo). */
function fixRem(){var w=window.innerWidth||document.documentElement.clientWidth||1920,h=window.innerHeight||document.documentElement.clientHeight||1080;
  document.documentElement.style.fontSize=Math.min(w/120,h/67.5)+'px';}
fixRem();
function REM(){return parseFloat(getComputedStyle(document.documentElement).fontSize)||16;}
function clamp(v,a,b){return Math.max(a,Math.min(b,v));}
var ESC={'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return ESC[c];});}
function firstIdx(a,fn){for(var i=0;i<a.length;i++)if(fn(a[i]))return i;return -1;}
function pad2(v){return(v<10?'0':'')+v;}

/* ── čas po ljubljanski uri (TV ima lahko drug časovni pas; pravila poletnega časa EU, brez Intl) ── */
function lastSunUTC(y,m){var d=new Date(Date.UTC(y,m+1,0,1,0,0));return d.getTime()-d.getUTCDay()*864e5;}
function ljOff(ms){var y=new Date(ms).getUTCFullYear();return(ms>=lastSunUTC(y,2)&&ms<lastSunUTC(y,9))?120:60;}
function lj(ms){ms=ms==null?Date.now():ms;var d=new Date(ms+ljOff(ms)*60000);
  var y=d.getUTCFullYear(),mo=d.getUTCMonth()+1,da=d.getUTCDate(),h=d.getUTCHours(),m=d.getUTCMinutes();
  return{y:y,mo:mo,da:da,h:h,m:m,d:y+'-'+pad2(mo)+'-'+pad2(da),hm:pad2(h)+':'+pad2(m),iso:y+'-'+pad2(mo)+'-'+pad2(da)+'T'+pad2(h)+':'+pad2(m)};}
function fmtT(ms){var t=lj(ms);return t.h+':'+pad2(t.m);}
var DAYS=['nedelja','ponedeljek','torek','sreda','četrtek','petek','sobota'];
var MON=['januar','februar','marec','april','maj','junij','julij','avgust','september','oktober','november','december'];
function wdOf(y,mo,da){return new Date(Date.UTC(y,mo-1,da)).getUTCDay();}
function cap(s){return s.charAt(0).toUpperCase()+s.slice(1);}

/* ── številke: vejica, pravi minus, nelomljiv presledek pred enoto ── */
function n(v,d){if(v==null||isNaN(v))return'–';var s=(+v).toFixed(d==null?1:d).replace('.',',');return s.replace(/^-(?=0[,]?0*$)/,'').replace('-','−');}
var NB=' ';

/* ── barva temperature (temna tema glavne strani) ── */
function tcol(t){if(t<0)return'#bae6fd';if(t<8)return'#8ab4ff';if(t<15)return'#6ee7b7';if(t<22)return'#f1f5f9';if(t<28)return'#fcd34d';if(t<35)return'#fb923c';return'#f87171';}

/* ── WMO: ikone in besedila (isto kot app.js) ── */
var IC_D={0:'clear-day',1:'partly-cloudy-day',2:'partly-cloudy-day',3:'overcast',45:'fog-day',48:'fog-day',51:'drizzle',53:'drizzle',55:'overcast-drizzle',56:'sleet',57:'sleet',61:'rain',63:'overcast-rain',65:'overcast-rain',66:'sleet',67:'sleet',71:'overcast-day-snow',73:'overcast-snow',75:'overcast-snow',77:'snow',80:'partly-cloudy-day-rain',81:'partly-cloudy-day-rain',82:'overcast-rain',85:'partly-cloudy-day-snow',86:'overcast-snow',95:'thunderstorms-day-rain',96:'thunderstorms-day-hail',99:'thunderstorms-day-hail'};
var IC_N={0:'clear-night',1:'partly-cloudy-night',2:'partly-cloudy-night',3:'overcast-night',45:'fog-night',48:'fog-night',71:'overcast-night-snow',80:'partly-cloudy-night-rain',81:'partly-cloudy-night-rain',85:'partly-cloudy-night-snow',95:'thunderstorms-night-rain',96:'thunderstorms-night-hail',99:'thunderstorms-night-hail'};
var SL={0:'Jasno',1:'Pretežno jasno',2:'Delno oblačno',3:'Oblačno',45:'Možna megla',48:'Možna megla',51:'Rahlo rosenje',53:'Rosenje',55:'Močno rosenje',56:'Zmrzujoče rosenje',57:'Zmrzujoče rosenje',61:'Lahek dež',63:'Zmeren dež',65:'Močan dež',66:'Zmrzujoč dež',67:'Zmrzujoč dež',71:'Lahek sneg',73:'Zmeren sneg',75:'Močan sneg',77:'Sneg',80:'Plohe',81:'Plohe',82:'Močne plohe',85:'Snežne plohe',86:'Snežne plohe',95:'Nevihta',96:'Nevihta s točo',99:'Nevihta s točo'};
function wicon(c,night){if(night&&IC_N[c])return IC_N[c];return IC_D[c]||IC_D[Math.floor((c||0)/10)*10]||'partly-cloudy-day';}
function wtxt(c){return SL[c]||SL[Math.floor((c||0)/10)*10]||'';}
function iconImg(name){return'/icons/weather/'+name+'.svg';}

/* ── sončni vzhod/zahod (kopija sunTimes iz app.js; datum iz ljubljanskih delov) ── */
function sunTimes(lat,lon,date){
  var rad=Math.PI/180,deg=180/Math.PI;
  var start=new Date(date.getFullYear(),0,0),doy=Math.floor((date-start)/864e5);
  var leap=(date.getFullYear()%4===0&&(date.getFullYear()%100!==0||date.getFullYear()%400===0));
  var g=2*Math.PI/(leap?366:365)*(doy-1);
  var eq=229.18*(0.000075+0.001868*Math.cos(g)-0.032077*Math.sin(g)-0.014615*Math.cos(2*g)-0.04089*Math.sin(2*g));
  var dc=0.006918-0.399912*Math.cos(g)+0.070257*Math.sin(g)-0.006758*Math.cos(2*g)+0.000907*Math.sin(2*g)-0.002697*Math.cos(3*g)+0.00148*Math.sin(3*g);
  var cosHA=(Math.cos(90.833*rad)-(Math.sin(lat*rad)*Math.sin(dc)))/(Math.cos(lat*rad)*Math.cos(dc));
  if(Math.abs(cosHA)>1)return null;
  var ha=deg*Math.acos(cosHA),noon=720-4*lon-eq;
  return{sunrise:new Date(Date.UTC(date.getFullYear(),date.getMonth(),date.getDate(),0,Math.round(noon-4*ha))),
         sunset:new Date(Date.UTC(date.getFullYear(),date.getMonth(),date.getDate(),0,Math.round(noon+4*ha)))};
}
function sunToday(){var t=lj();return sunTimes(LAT,LON,new Date(t.y,t.mo-1,t.da,12));}
function isNight(){var s=sunToday();if(!s)return false;var now=Date.now();return now<s.sunrise.getTime()||now>s.sunset.getTime();}

/* ── omrežje: rok, ponovitev z zamikom ── */
function jget(url,ms){
  return new Promise(function(res,rej){
    var x=new XMLHttpRequest();
    x.open('GET',url,true);x.timeout=ms||12000;
    if(url.charAt(0)==='/'){try{x.setRequestHeader('Cache-Control','no-cache');}catch(e){}}
    x.onload=function(){
      if(x.status>=200&&x.status<300){try{res(JSON.parse(x.responseText));}catch(e){rej(new Error('neveljaven odgovor'));}}
      else rej(new Error('HTTP '+x.status));};
    x.onerror=function(){rej(new Error('omrežje'));};
    x.ontimeout=function(){rej(new Error('časovna omejitev'));};
    x.send();
  });
}
// Redni zamik je tak, kot ga dovoljujejo meje (meritev 5 min, ostalo počasneje); ob napaki prej, a z zamikom do rednega.
function every(fn,okMs){
  var fails=0;
  function run(){
    var p;try{p=Promise.resolve(fn());}catch(e){p=Promise.reject(e);}
    p.then(function(r){return r!==false;},function(e){noteErr(e);try{console.warn(e&&e.message);}catch(x){}return false;})
     .then(function(ok){fails=ok?0:fails+1;setTimeout(run,ok?okMs:Math.min(okMs,60000*Math.pow(2,fails-1)));});
  }
  run();
}

var T0=Date.now();
var S={obs:null,obsAt:0,hobs:[],fc:null,fcAt:0,mtr:null,warn:null,warnAt:0,warnOk:null};

/* ══ ura in datum ══ */
function tick(){var t=lj();$('clock').textContent=t.hm;
  $('date').textContent=cap(DAYS[wdOf(t.y,t.mo,t.da)])+', '+t.da+'. '+MON[t.mo-1];}
setInterval(tick,10000);tick();

/* ══ meritve ══ */
function uvInfo(u){u=u||0;if(u<3)return['nizek','#22c55e'];if(u<6)return['zmeren','#d97706'];if(u<8)return['visok','#ea580c'];if(u<11)return['zelo visok','#ef4444'];return['skrajen','#c084fc'];}
var DIR=['S','SSV','SV','VSV','V','VJV','JV','JJV','J','JJZ','JZ','ZJZ','Z','ZSZ','SZ','SSZ'];
function dirName(d){return DIR[Math.round(d/22.5)%16];}

function loadObs(){
  return api('/',12000).then(function(d){
    var o=d&&d.observations&&d.observations[0];
    if(!o||!o.metric)throw new Error('ni meritve');
    S.obs=o;S.obsAt=Date.now();renderObs();renderLive();
  });
}
function loadHourly(){
  return api('/hourly',15000).then(function(d){
    if(!d||!d.observations||!d.observations.length)throw new Error('ni urnih meritev');
    S.hobs=d.observations;renderObs();
  });
}
function obsMs(o){return new Date(o.obsTimeUtc).getTime();}
function dayStats(){
  var t=lj().d,o=S.obs,lo=Infinity,hi=-Infinity,loT=null,hiT=null;
  function add(v,ms){if(v==null||isNaN(v))return;if(v<lo){lo=v;loT=ms;}if(v>hi){hi=v;hiT=ms;}}
  S.hobs.forEach(function(h){if(!h.obsTimeLocal||h.obsTimeLocal.slice(0,10)!==t||!h.metric)return;
    add(h.metric.tempAvg!=null?h.metric.tempAvg:h.metric.temp,h.obsTimeUtc?obsMs(h):null);});
  if(o&&o.metric&&lj(obsMs(o)).d===t)add(o.metric.temp,obsMs(o));
  return lo===Infinity?null:{lo:lo,hi:hi,loT:loT,hiT:hiT};
}
function pressTrend(){
  var o=S.obs;if(!o||o.metric.pressure==null||!S.hobs.length)return null;
  var want=obsMs(o)-3*3600e3,best=null,bd=Infinity;
  S.hobs.forEach(function(h){if(!h.metric||!h.obsTimeUtc)return;var p=(h.metric.pressureMax!=null&&h.metric.pressureMin!=null)?(h.metric.pressureMax+h.metric.pressureMin)/2:h.metric.pressure;
    if(p==null)return;var dd=Math.abs(obsMs(h)-want);if(dd<bd){bd=dd;best=p;}});
  if(best==null||bd>75*60000)return null;return o.metric.pressure-best;
}
/* Deleži 0–1 za merilnike (varianta jih nariše z conic-gradient / širino); so samo prikaz, ne podatek. */
function setVars(o){
  var m=o.metric,s=document.documentElement.style,uv=o.uv||0;
  function f(k,v){s.setProperty(k,String(Math.round(clamp(v,0,1)*1000)/1000));}
  f('--f-hum',(o.humidity||0)/100);f('--f-wind',(m.windSpeed||0)/50);f('--f-pres',((m.pressure||1013)-980)/60);
  f('--f-uv',uv/11);f('--f-rain',Math.sqrt(clamp((m.precipTotal||0)/30,0,1)));f('--f-temp',((m.temp==null?0:m.temp)+15)/50);
  s.setProperty('--dir',(((o.winddir||0)+180)%360)+'deg');s.setProperty('--tcol',tcol(m.temp));s.setProperty('--uvcol',uv>0?uvInfo(uv)[1]:'#64748b');
}
function renderObs(){
  var o=S.obs;if(!o)return;var m=o.metric,t=m.temp;
  var el=$('temp');el.innerHTML=n(t,1)+'<small>°C</small>';el.style.color=tcol(t);
  $('obs-t').textContent='meritev ob '+fmtT(obsMs(o));
  var feel=m.heatIndex!=null?m.heatIndex:(m.windChill!=null?m.windChill:t);
  $('v-feel').innerHTML=n(feel,1)+'<small>°C</small>';
  $('s-feel').textContent=Math.abs(feel-t)<1?'kot izmerjeno':(feel<t?'čuti se hladneje':'čuti se topleje');
  $('v-hum').innerHTML=n(o.humidity,0)+'<small>%</small>';
  $('s-hum').textContent=o.humidity>=95?'zrak je nasičen':o.humidity>=80?'vlažno':o.humidity<=35?'suho':'običajno';
  $('v-wind').innerHTML=n(m.windSpeed,0)+'<small>km/h</small>';
  $('arrow').style.transform='rotate('+(((o.winddir||0)+180)%360)+'deg)';
  $('s-wind').textContent=(o.winddir!=null?dirName(o.winddir)+' · ':'')+'sunki '+n(m.windGust!=null?m.windGust:m.windSpeed,0)+' km/h';
  $('v-pres').innerHTML=n(m.pressure,0)+'<small>hPa</small>';
  var pt=pressTrend();
  $('s-pres').textContent=pt==null?(m.pressure>1020?'visok tlak':m.pressure<1005?'nizek tlak':'običajen tlak'):
    (Math.abs(pt)<0.5?'→ stabilen':(pt>0?'↑ +':'↓ −')+n(Math.abs(pt),1)+' v 3 h');
  var rr=m.precipRate||0;
  $('v-rain').innerHTML=n(m.precipTotal||0,1)+'<small>mm</small>';
  $('s-rain').textContent=rr>0.05?'zdaj '+n(rr,1)+' mm/h':'zdaj brez dežja';
  $('v-dew').innerHTML=n(m.dewpt,1)+'<small>°C</small>';
  $('s-dew').textContent=t!=null&&m.dewpt!=null?'razlika '+n(t-m.dewpt,1)+' °C':'';
  var uv=o.uv||0,ui=uvInfo(uv);$('v-uv').innerHTML=n(uv,0);$('v-uv').style.color=uv>0?ui[1]:'';
  $('s-uv').textContent=uv>0?ui[0]:(isNight()?'ponoči ni UV':'nizko ali zakrito');
  var st=dayStats();
  if(st){$('tmin').textContent=n(st.lo,1)+' °C';$('tmax').textContent=n(st.hi,1)+' °C';
    $('tmin-t').textContent=st.loT?'ob '+fmtT(st.loT):'';$('tmax-t').textContent=st.hiT?'ob '+fmtT(st.hiT):'';}
  var sun=sunToday();
  if(sun){var dur=sun.sunset-sun.sunrise,dh=Math.floor(dur/36e5),dm=Math.round((dur%36e5)/6e4);
    $('v-sun').textContent=fmtT(sun.sunrise.getTime())+' – '+fmtT(sun.sunset.getTime());$('s-sun').textContent='dan traja '+dh+' h '+dm+' min';}
  setVars(o);
  renderCond();
}
/* stanje: padavine, ki jih postaja meri, imajo prednost; sicer ura iz napovedi (z opozorilom, da je model) */
function renderCond(){
  var o=S.obs;if(!o)return;var m=o.metric,t=m.temp,rr=m.precipRate||0,night=isNight();
  var icon=null,label='',sub='';
  if(rr>0.05&&t!=null){
    if(t<=0.5){icon='snow';label='Sneženje';}
    else if(t<=2.5){icon='sleet';label='Dež s snegom';}
    else if(rr<0.5){icon='drizzle';label='Rahel dež';}
    else if(rr<4){icon='rain';label='Dež';}
    else{icon='overcast-rain';label='Močan dež';}
    sub='po meritvi postaje';
  }else if(S.fc){
    var h=S.fc.hourly,now=lj(Date.now()-30*60000).iso;var i=firstIdx(h.time,function(x){return x>=now;});if(i<0)i=0;
    var c=h.weather_code[i];
    if(c>=51&&c<95&&!(c>=71&&c<=77)){c=3;}       // model napoveduje padavine, postaja jih ne meri: ne trdimo dežja
    if(c>=71&&c<=77){c=3;}
    icon=wicon(c,night);label=wtxt(c);sub='po modelski napovedi za to uro';
  }
  var im=$('cond-i');
  if(icon){im.src=iconImg(icon);im.hidden=false;}else im.hidden=true;
  $('cond-t').textContent=label||' ';$('cond-s').textContent=label?sub:'';
}

/* ── značka »V živo« ── */
function renderLive(){
  var p=$('live');
  if(!S.obs){var el=Date.now()-T0,lost=el>45000;p.setAttribute('data-s',lost?'bad':'load');p.textContent=lost?('Ni povezave z virom'+(lastErr?' ('+lastErr+')':'')):'Nalaganje';
    if(el>8000)$('foot-r').textContent=diagText();return;}
  var age=Math.round((Date.now()-obsMs(S.obs))/60000);
  if(age<=20){p.setAttribute('data-s','ok');p.textContent='V živo';}
  else if(age<=90){p.setAttribute('data-s','old');p.textContent='Meritev stara '+age+' min';}
  else{p.setAttribute('data-s','bad');p.textContent='Ni svežih meritev';}
}
setInterval(renderLive,5000);

/* ══ napoved ══ */
function loadForecast(){
  return api('/napoved-om',15000).then(function(d){
    if(!d||!d.hourly||!d.daily)throw new Error('prazna napoved');
    S.fc=d;S.fcAt=Date.now();renderHours();renderDays();renderCond();renderFoot();
  });
}
function loadMtr(){
  var urls=['/napoved-modela-live.json','/napoved-modela.json'];
  function tryAt(i){
    if(i>=urls.length)return Promise.reject(new Error('ni MTR'));
    return jget(urls[i],10000).then(function(d){if(d&&d.days)return d;return tryAt(i+1);},function(){return tryAt(i+1);});
  }
  return tryAt(0).then(function(d){S.mtr=d;renderDays();renderFoot();});
}
var SAMPLE=2,COLS=+B.cols||12;
function renderHours(){
  var f=S.fc;if(!f)return;var h=f.hourly;
  var now=lj(Date.now()-30*60000).iso;var si=firstIdx(h.time,function(x){return x>=now;});if(si<0)si=0;
  var cols=[];
  for(var k=0;k<COLS;k++){var i=si+k*SAMPLE;if(i>=h.time.length)break;
    var mm=0,pp=0;for(var j=i;j<i+SAMPLE&&j<h.time.length;j++){mm+=h.precipitation[j]||0;pp=Math.max(pp,h.precipitation_probability[j]||0);}
    cols.push({time:h.time[i],t:h.temperature_2m[i],code:h.weather_code[i],day:h.is_day[i],mm:mm,pp:pp});}
  if(!cols.length)return;
  var ts=cols.map(function(c){return c.t;}),lo=Math.min.apply(null,ts),hi=Math.max.apply(null,ts),span=Math.max(hi-lo,4);
  function Y(t){return 8+((t-lo)/span)*40;}           // % višine srednjega pasu; pusti prostor za številko nad pikami
  var prevD=cols[0].time.slice(0,10),html='',pts=[];
  cols.forEach(function(c,k){
    var dnew=c.time.slice(0,10)!==prevD;prevD=c.time.slice(0,10);
    var y=Y(c.t);pts.push(((k+0.5)).toFixed(2)+','+(100-y).toFixed(1));
    var barH=c.mm>0.04?Math.min(1.9,0.25+Math.sqrt(c.mm/3)*1.65):0,sn=c.t<=0.5;
    var wd=dnew?DAYS[wdOf(+c.time.slice(0,4),+c.time.slice(5,7),+c.time.slice(8,10))].slice(0,3):'';
    html+='<div class="hcol'+(dnew?' nd':'')+'">'+(dnew?'<span class="df">'+esc(wd)+'</span>':'')
      +'<img src="'+iconImg(wicon(c.code,!c.day))+'" alt="">'
      +'<div class="mid"><span class="tt" style="bottom:calc('+y.toFixed(1)+'% + .7rem);color:'+tcol(c.t)+'">'+n(c.t,0)+'°</span>'
      +'<span class="dot" style="bottom:'+y.toFixed(1)+'%"></span></div>'
      +'<div class="rn">'+(barH?'<i'+(sn?' data-sn':'')+' style="height:'+barH.toFixed(2)+'rem"></i>':'')+'</div>'
      +'<div class="pp">'+(c.mm>=0.1?n(c.mm,1)+NB+'mm':(c.pp>=30?c.pp+NB+'%':''))+'</div>'
      +'<div class="hh">'+c.time.slice(11,13)+':00</div></div>';});
  var box=$('hchart');
  box.innerHTML=html+'<svg class="hcurve" id="hcurve" viewBox="0 0 '+cols.length+' 100" preserveAspectRatio="none" aria-hidden="true"><polyline points="'+pts.join(' ')+'"/></svg>';
  fitCurve();
}
// Krivulja leži nad srednjim pasom vsakega stolpca: poravnamo jo po dejanski postavitvi (višine v rem, zato izmerimo).
function fitCurve(){
  var box=$('hchart'),svg=$('hcurve'),mid=box&&box.querySelector('.mid');if(!svg||!mid)return;
  var b=box.getBoundingClientRect(),m=mid.getBoundingClientRect();
  svg.style.top=(m.top-b.top)+'px';svg.style.height=m.height+'px';
}
window.addEventListener('resize',function(){fixRem();fitCurve();sizeMap();});
// Višina kartice se spremeni, ko se pojavi ali izgine pas opozoril: krivulja in zemljevid se poravnata znova.
if(window.ResizeObserver){new ResizeObserver(function(){fitCurve();}).observe($('hchart'));
  new ResizeObserver(function(){if(map){map.invalidateSize();}}).observe($('map'));}

function renderDays(){
  var f=S.fc;if(!f)return;var d=f.daily,t0=lj().d;var s=d.time.indexOf(t0);if(s<0)s=0;
  var mtr={};if(S.mtr&&S.mtr.days)S.mtr.days.forEach(function(x){if(x&&x.date&&x.tmax!=null&&x.tmin!=null)mtr[x.date]=x;});   // po datumu, nikoli po lead
  var html='';
  for(var k=0;k<7;k++){var i=s+k;if(i>=d.time.length)break;
    var ds=d.time[i],y=+ds.slice(0,4),mo=+ds.slice(5,7),da=+ds.slice(8,10);
    var name=k===0?'Danes':k===1?'Jutri':cap(DAYS[wdOf(y,mo,da)]);
    var mm=d.precipitation_sum[i]||0,pp=d.precipitation_probability_max[i];
    var x=mtr[ds];
    html+='<div class="card day'+(k===0?' today':'')+'"><div class="dn">'+esc(name)+'</div>'
      +'<img src="'+iconImg(wicon(d.weather_code[i],false))+'" alt="'+esc(wtxt(d.weather_code[i]))+'">'
      +'<div class="tx"><b style="color:'+tcol(d.temperature_2m_max[i])+'">'+n(d.temperature_2m_max[i],0)+'°</b><span>'+n(d.temperature_2m_min[i],0)+'°</span></div>'
      +'<div class="pr">'+(mm>=0.1?'<b>'+n(mm,1)+NB+'mm</b>':'brez padavin')+(pp!=null?' · '+Math.round(pp)+NB+'%':'')+'</div>'
      +'<div class="mt">'+(x?'<em>MTR</em>'+n(x.tmax,0)+'° / '+n(x.tmin,0)+'°':'&nbsp;')+'</div></div>';}
  $('days').innerHTML=html;
}

/* ══ opozorila ARSO ══ */
var LV={red:'Rdeče',orange:'Oranžno',yellow:'Rumeno'};
function loadWarn(){
  return api('/arso-warning?region=SLOVENIA_NORTH-EAST',9000).then(function(d){
    S.warn=d;S.warnAt=Date.now();S.warnOk=true;renderWarn();renderFoot();
  },function(e){S.warnOk=false;renderFoot();throw e;});   // ob napaki stari prikaz ostane; nikoli ne trdimo »ni opozoril«
}
function issuedTxt(v){if(!v)return'';var t=new Date(v);if(isNaN(t.getTime()))return String(v);
  var p=lj(t.getTime());return p.da+'. '+p.mo+'. ob '+fmtT(t.getTime());}
function renderWarn(){
  var box=$('warn'),al=(S.warn&&S.warn.alerts)||[];
  if(!al.length){box.hidden=true;box.innerHTML='';return;}
  var iss=issuedTxt(S.warn.issued);
  box.innerHTML=al.slice(0,2).map(function(a){var lv=LV[a.level]?a.level:'yellow';
    return'<div class="wchip" data-l="'+lv+'"><b>'+LV[lv]+'</b><div>'+esc(a.desc||a.text||'Vremensko opozorilo')
      +'<small>Vir: ARSO'+(iss?' · izdano '+esc(iss):'')+(a.timeStr?' · '+esc(a.timeStr):'')+'</small></div></div>';}).join('')
    +(al.length>2?'<div class="wchip" data-more="1">in še '+(al.length-2)+'</div>':'');
  box.hidden=false;
}
function renderFoot(){
  var bits=[];
  if(S.warnOk===true)bits.push('Opozorila ARSO: '+((S.warn&&S.warn.alerts&&S.warn.alerts.length)?'<b>'+S.warn.alerts.length+' aktivno</b>':'ni aktivnih')+' ('+fmtT(S.warnAt)+')');
  else if(S.warnOk===false)bits.push('<span class="w">Opozorila ARSO: ni podatka'+(S.warnAt?' (zadnje branje '+fmtT(S.warnAt)+')':'')+'</span>');
  if(S.fcAt)bits.push('Napoved '+fmtT(S.fcAt));
  if(S.mtr&&S.mtr.generated_at){var g=new Date(S.mtr.generated_at);if(!isNaN(g.getTime())){var p=lj(g.getTime());bits.push('MTR '+p.da+'. '+p.mo+'. '+fmtT(g.getTime()));}}
  bits.push(VER);
  $('foot-r').innerHTML=bits.join(' · ');
}

/* ══ radar (ARSO + OPERA, kompozit workerja, okvir na 5 min, zadnja ura) ══ */
var map=null,frames=[],bounds=null,idx=-1,animT=null,lastZig='';
// Zoom: pri širini zemljevida data-zoomw (rem; privzeto 41 = 656 px pri 1920 × 1080) je prikaz zoom 7,5; širši zemljevid zoomira toliko, da kaže isto območje.
function mapZoom(){var w=($('map').clientWidth||656)/REM(),ref=+B.zoomw||41;return clamp(7.5+Math.log(w/ref)/Math.LN2,6.2,9.5);}
function sizeMap(){if(!map)return;map.invalidateSize();map.setView([46.12,14.85],mapZoom(),{animate:false});
  if(B.shift){var s=B.shift.split(',').map(Number),r=REM();map.panBy([s[0]*r,s[1]*r],{animate:false});}}
function initMap(){
  if(!document.getElementById('map'))return false;
  if(typeof L==='undefined'){$('rmsg').textContent='Zemljevid ni dosegljiv';return false;}
  map=L.map('map',{zoomControl:false,attributionControl:false,dragging:false,scrollWheelZoom:false,doubleClickZoom:false,boxZoom:false,keyboard:false,touchZoom:false,tap:false,zoomSnap:0.1,fadeAnimation:false,zoomAnimation:false});
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:11,maxNativeZoom:19,subdomains:'abc',className:'dark-tiles'}).addTo(map);
  L.circleMarker([LAT,LON],{radius:7,color:'#fff',weight:3,fillColor:'#38bdf8',fillOpacity:1}).addTo(map)
    .bindTooltip('Rečica',{permanent:true,direction:'right',offset:[10,0],className:'mlbl'});
  sizeMap();return true;
}
function legend(leg){
  var bar=$('rsc'),tk=$('rtk');if(!leg||!leg.length||bar.childElementCount)return;
  bar.innerHTML=leg.map(function(l){return'<i style="background:'+esc(l.barva)+'"></i>';}).join('');bar.style.gridTemplateColumns='repeat('+leg.length+',1fr)';
  var lab=leg.filter(function(_,i){return i%2===0;});tk.innerHTML=lab.map(function(l){return'<span>'+esc(String(l.mmh).replace('.',','))+'</span>';}).join('');
  tk.style.gridTemplateColumns='repeat('+lab.length+',1fr)';
}
function loadFrame(f){
  if(f.ready||f.layer||(f.err||0)>=3)return Promise.resolve();
  return new Promise(function(res){
    var layer=L.imageOverlay(base()+'/radar-composite?pogled=sirok&t='+encodeURIComponent(f.zig),bounds,{opacity:0,interactive:false});
    layer.once('load',function(){f.ready=true;res();});
    layer.once('error',function(){f.err=(f.err||0)+1;try{map.removeLayer(layer);}catch(e){}f.layer=null;res();});
    f.layer=layer;layer.addTo(map);
  });
}
function showFrame(i){
  var f=frames[i];if(!f||!f.ready)return;
  frames.forEach(function(x){if(x.layer)x.layer.setOpacity(x===f?0.85:0);});idx=i;
  $('rt').textContent=fmtT(new Date(f.cas).getTime());
  var rb=$('rb'),last=i===frames.length-1,age=Math.round((Date.now()-new Date(f.cas).getTime())/60000);
  if(last){rb.hidden=false;rb.setAttribute('data-s',age>20?'old':'ok');rb.textContent=age>20?'pred '+age+' min':'zdaj';}else rb.hidden=true;
}
function animate(){
  clearTimeout(animT);
  var ready=[];frames.forEach(function(f,i){if(f.ready)ready.push(i);});
  if(ready.length<2){if(ready.length)showFrame(ready[0]);return;}
  var pos=ready.indexOf(idx),next=ready[(pos+1)%ready.length];
  showFrame(next);
  animT=setTimeout(animate,next===ready[ready.length-1]?2600:650);
}
function readyCount(){var c=0;frames.forEach(function(f){if(f.ready)c++;});return c;}
function loadRadar(){
  if(!map&&!initMap())return false;
  return api('/radar-composite.json?pogled=sirok',15000).then(null,function(e){
    if(idx<0){$('rmsg').hidden=false;$('rmsg').textContent='Radar trenutno ni dosegljiv';}
    else{var rb=$('rb');rb.hidden=false;rb.setAttribute('data-s','err');rb.textContent='ni osvežitve';}
    throw e;
  }).then(function(m){
    var list=(m.okvirji||[]).filter(function(f){return f&&f.zig;}).map(function(f){return{zig:f.zig,cas:f.cas};});
    if(!list.length||!m.meje)throw new Error('ni okvirjev');
    bounds=m.meje;legend(m.legenda);
    if(list[list.length-1].zig===lastZig&&!frames.some(function(f){return!f.ready&&(f.err||0)<3;}))return true;
    lastZig=list[list.length-1].zig;
    var live={};list.forEach(function(f){live[f.zig]=1;});
    frames.filter(function(f){return!live[f.zig]&&f.layer;}).forEach(function(f){map.removeLayer(f.layer);});
    var old={};frames.forEach(function(f){old[f.zig]=f;});
    frames=list.map(function(f){return old[f.zig]||{zig:f.zig,cas:f.cas,layer:null,ready:false,err:0};});
    return loadFrame(frames[frames.length-1]).then(function(){
      showFrame(frames.length-1);$('rmsg').hidden=true;
      var p=Promise.resolve();
      frames.slice(0,-1).forEach(function(f){p=p.then(function(){return loadFrame(f);}).then(function(){if(readyCount()===3)animate();});});
      return p;
    }).then(function(){
      var p=Promise.resolve();
      frames.forEach(function(f){p=p.then(function(){if(!f.ready&&(f.err||0)<3)return loadFrame(f);});});
      return p;
    }).then(function(){animate();return true;});
  });
}

/* ══ zagon ══ */
every(loadObs,5*60e3);
every(loadHourly,15*60e3);
every(loadForecast,30*60e3);
every(loadMtr,30*60e3);
every(loadWarn,10*60e3);
every(loadRadar,5*60e3);

/* ══ delovanje TV-ja ══ */
// Zaslon ostane prižgan (če ga brskalnik podpira).
function wake(){try{if(navigator.wakeLock&&document.visibilityState==='visible')navigator.wakeLock.request('screen').then(function(){},function(){});}catch(e){}}
wake();document.addEventListener('visibilitychange',wake);
// Celozaslonski način: tipka F ali dvojni klik.
function fs(){try{
  if(document.fullscreenElement){document.exitFullscreen();}
  else if(document.documentElement.requestFullscreen){var r=document.documentElement.requestFullscreen();if(r&&r.catch)r.catch(function(){});}
  else if(document.documentElement.webkitRequestFullscreen){document.documentElement.webkitRequestFullscreen();}
}catch(e){}}
document.addEventListener('keydown',function(e){if(e.key==='f'||e.key==='F')fs();});document.addEventListener('dblclick',fs);
// Zaščita pred vžigom slike (OLED): vsebina se na 3 minute premakne za četrt rem po krogu.
var PATH=[[0,0],[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]],pi=0;
setInterval(function(){pi=(pi+1)%PATH.length;var s=$('stage').style;s.setProperty('--sx',PATH[pi][0]*0.25+'rem');s.setProperty('--sy',PATH[pi][1]*0.25+'rem');},3*60e3);
// Ponovno nalaganje na 6 ur (nova različica strani), samo če je omrežje na voljo.
setTimeout(function rl(){if(navigator.onLine)location.reload();else setTimeout(rl,5*60e3);},6*3600e3+Math.floor(Math.random()*600e3));
})();
