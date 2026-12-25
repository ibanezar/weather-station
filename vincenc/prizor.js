/* /vincenc/ -- prizor: kozarec na sodu pred zimskim vinogradom, vanj teče sonce (WebGL 1, brez knjižnic). Čista funkcija stanja: isto rišejo stran, slika za deljenje in video.
   Enota je decimeter; x desno, y gor, z proti gledalcu; kamera gleda proti azimutu 215° (popoldansko sonce 22. januarja je v kadru). */
(function (g) {
  'use strict';
  var VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  var FS = `precision highp float;
uniform vec2 uRes;uniform vec3 uEye,uSun,uSunC,uVin;uniform mat3 uM;uniform float uFov,uObl,uEl,uT,uSn,uNiv,uTok,uDan;uniform sampler2D uN;
float n3(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);vec2 q=(p.xy+vec2(37.,17.)*p.z)+f.xy;vec2 r=texture2D(uN,(q+.5)/256.).yx;return mix(r.x,r.y,f.z);}
float n2(vec2 x){vec2 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);return texture2D(uN,(p+f+.5)/256.).x;}
float h1(float n){return texture2D(uN,(vec2(mod(n,256.),floor(n/256.))+.5)/256.).x;}
float fb(vec2 p){return n2(p)*.5+n2(p*2.03+7.)*.25+n2(p*4.1+3.)*.125+n2(p*8.3+1.)*.0625;}
float cap(vec3 p,vec3 a,vec3 b,float r0,float r1){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*h)-mix(r0,r1,h);}
vec2 mn(vec2 a,vec2 b){return a.x<b.x?a:b;}
// ---- nebo
vec3 nebo(vec3 d,float disk){
  float y=max(d.y,0.),az=dot(normalize(d.xz+1e-4),normalize(uSun.xz))*.5+.5,nz=1.-smoothstep(3.,19.,uEl);
  vec3 zen=mix(vec3(.085,.27,.68),vec3(.085,.26,.64),nz),hor=mix(vec3(.60,.76,.90),mix(vec3(.60,.73,.88),vec3(1.28,.90,.58),pow(az,7.)),nz);
  vec3 c=mix(hor,zen,pow(clamp(y*1.75,0.,1.),.60));
  float m=max(dot(d,uSun),0.),j=1.-smoothstep(.15,.85,uObl);
  c+=j*(vec3(1.,.66,.30)*pow(m,14.)*.30+vec3(1.,.80,.48)*pow(m,140.)*.60+disk*(vec3(1.,.90,.70)*pow(m,1400.)*1.8+vec3(1.,.96,.86)*smoothstep(.99935,.9997,m)*9.));
  vec2 q=d.xz/(d.y+.16)*vec2(1.1,1.5)+vec2(uT*.03,uT*.012);float f=fb(q)+.22*fb(q*3.1+5.),o=smoothstep(.72-uObl*.62,.99-uObl*.50,f+.10);
  vec3 oc=mix(vec3(1.10,1.02,.98),vec3(.56,.60,.66),smoothstep(.25,.95,uObl));oc=mix(oc,vec3(1.5,1.05,.66),pow(az,6.)*nz*(1.-uObl));oc*=.74+.50*fb(q*2.1+1.);
  c=mix(c,oc,o*smoothstep(-.02,.09,d.y+.015));return c*uDan;}
vec3 amb(vec3 n){vec3 up=mix(vec3(.36,.47,.68),vec3(.60,.64,.70),uObl),dn=mix(vec3(.24,.18,.12),vec3(.52,.55,.60),uSn);return mix(dn,up,n.y*.5+.5)*uDan;}
// ---- vinogradniški griči
const vec2 GA=vec2(-1350.,-3000.),GB=vec2(1500.,-4400.);
float gric(vec2 p,vec2 c,float r){vec2 q=(p-c)/r;return exp(-dot(q,q)*1.35);}
float visH(vec2 p){float r=length(p-vec2(0.,8.));
  return -11.-150.*smoothstep(60.,1500.,r)+560.*gric(p,GA,1250.)+860.*gric(p,GB,1650.)+330.*gric(p,vec2(-3600.,-5600.),1900.)+smoothstep(600.,3000.,r)*(70.*(n2(p*.0011)-.5)+26.*(n2(p*.0036+4.)-.5))
    +smoothstep(6500.,13000.,r)*(700.+900.*n2(p*vec2(.00024,.00012)+7.)+260.*n2(p*.0009));}
vec3 teren(vec3 ro,vec3 rd,out float T){
  float t=9.,pt=9.;T=-1.;if(rd.y>.30)return vec3(0.);
  for(int i=0;i<130;i++){vec3 p=ro+rd*t;float h=p.y-visH(p.xz);if(h<.0008*t){T=t;break;}pt=t;t+=max(h*.70,.036*t);if(t>19000.)break;}
  if(T<0.)return vec3(0.);
  float a=pt,b=T;for(int i=0;i<7;i++){float m=(a+b)*.5;vec3 p=ro+rd*m;if(p.y-visH(p.xz)<0.)b=m;else a=m;}T=b;
  vec3 p=ro+rd*T;float e=2.+T*.004;vec3 n=normalize(vec3(visH(p.xz-vec2(e,0.))-visH(p.xz+vec2(e,0.)),2.*e,visH(p.xz-vec2(0.,e))-visH(p.xz+vec2(0.,e))));
  float g=fb(p.xz*.012)*.6+.4*fb(p.xz*.11),bl=smoothstep(300.,30.,T),sn=smoothstep(.36,.50,uSn*1.08-.50*(fb(p.xz*mix(.011,.045,bl)+3.)-.22)+.10*(n2(p.xz*.4)-.5)*bl);
  vec3 tr=mix(vec3(.165,.168,.070),vec3(.35,.29,.15),g)*(.82+.45*n2(p.xz*.7)*bl);vec3 al=mix(tr,mix(vec3(.50,.545,.63),vec3(.86,.89,.94),uObl),sn);
  float da=gric(p.xz,GA,1250.),db=gric(p.xz,GB,1650.),rob=.05*(n2(p.xz*.01)-.5);
  float A=smoothstep(.30,.315,da+rob),B=smoothstep(.36,.375,db+rob)*(1.-A);
  // terase po plastnicah (levi grič) in vrste po strmini (desni)
  float sA=p.y/15.,sB=(p.x*.93+p.z*.36)/24.;
  vec2 cel=floor(vec2(p.x*.0021+.3*n2(p.xz*.002),p.y*.0050));float raz=h1(cel.x*7.+cel.y*13.+90.);
  float fA=abs(fract(sA)-.5),fB=abs(fract(sB)-.5),pas=T*.00055/24.;
  float rA=smoothstep(.24,.10,fA)*A*step(.16,raz),rB=smoothstep(.27+pas,.12,fB)*B*step(.14,h1(floor(p.x*.0016)*5.+floor((p.z+p.x*.4)*.0019)*11.+31.));
  float r=max(rA,rB)*(.72+.28*n2(p.xz*.09));
  al=mix(al,vec3(.150,.088,.050),r*.86);al=mix(al,al*.62,smoothstep(.30,.42,fA)*A*(1.-r)*.55*step(.16,raz));
  float gz=max(smoothstep(.66,.70,n2(p.xz*.0011+vec2(40.,11.))+.05*n2(p.xz*.02))*(1.-A)*(1.-B),smoothstep(.10,.03,db)*smoothstep(1500.,2400.,T)*smoothstep(.40,.5,n2(p.xz*.0016+5.)))*smoothstep(500.,1100.,T);
  float kr=n2(p.xz*.028)*.6+n2(p.xz*.07)*.4;al=mix(al,mix(vec3(.040,.046,.036),vec3(.165,.120,.085),kr)*mix(1.,1.6,sn*.5),gz);n=normalize(n+gz*vec3(n2(p.xz*.03)-.5,0.,n2(p.xz*.03+9.)-.5)*1.3);
  float sh=1.;for(int i=1;i<10;i++){float q=float(i);vec3 c=p+uSun*(q*q*32.+10.);sh=min(sh,clamp(.5+(c.y-visH(c.xz))/(14.+q*14.),0.,1.));}
  float nl=clamp(dot(n,uSun)*1.25+.06,0.,1.);
  vec3 c=al*(uSunC*(nl*sh*1.15+.20+.16*max(dot(n,normalize(vec3(-uSun.z*.6-.5,.75,.6))),0.))+amb(n)*1.02);c+=uSunC*sh*pow(max(dot(normalize(rd.xz),normalize(uSun.xz)),0.),6.)*vec3(.30,.13,.04)*r*.55;
  float d=1.-exp(-T*mix(.000060,.00016,uObl));vec3 md=nebo(normalize(vec3(rd.x,.05,rd.z)),0.)*mix(vec3(.80,.86,1.),vec3(1.),uObl);return mix(c,md*.92,d);}
// vrste trt v ospredju: navpične ravnine, vzporedne s pogledom
vec4 trte(vec3 ro,vec3 rd,float tm){
  vec4 o=vec4(0.);float sg=rd.x>0.?1.:-1.;if(abs(rd.x)<.004)return o;
  for(int i=0;i<11;i++){float x=sg*(13.+21.*float(i))+(sg>0.?6.:-2.),t=(x-ro.x)/rd.x;if(t<0.||t>tm)continue;vec3 p=ro+rd*t;if(p.z>-16.||p.z<-620.)continue;
    float h=p.y-visH(p.xz);if(h<-.5||h>19.)continue;float z=-p.z+float(i)*17.,px=t*.0011/max(abs(rd.x),.05),far=smoothstep(.25,1.4,px),a=0.;
    float k=abs(fract(z/58.)-.5)*58.;a=max(a,smoothstep(.55+px,.40,k)*step(h,17.5));
    float q=z/11.,j=floor(q),f=(fract(q)-.5)*11.+.9*sin(h*.55+j*2.)*smoothstep(0.,6.,h);a=max(a,smoothstep(.46+px,.22,abs(f))*step(h,8.2));
    float y=8.3+2.3*sin(clamp((f+1.)/6.5,0.,1.)*3.14);if(f>-1.)a=max(a,smoothstep(.20+px,.05,abs(h-y))*step(f,5.4));
    a=max(a,max(smoothstep(.07+px,.0,abs(h-9.)),smoothstep(.07+px,.0,abs(h-13.5)))*.55/(1.+px*4.));
    a=mix(a,smoothstep(13.,6.,h)*(.10+.25*n2(vec2(z*.16,h*.4))),far)*smoothstep(-600.,-330.,p.z);
    vec3 c=mix(vec3(.135,.090,.060),vec3(.30,.25,.20),step(k,.6))*(uSunC*.42+amb(vec3(0.,.4,1.))*.9)+uSunC*vec3(.13,.065,.028)*pow(max(dot(rd,uSun),0.),5.);
    o.rgb+=(1.-o.a)*a*c;o.a+=(1.-o.a)*a;if(o.a>.97)break;}
  return o;}
// cerkev in zidanici: ploskve v prostoru, stojijo na griču
vec4 stavba(vec3 ro,vec3 rd,vec2 m,float v,float tm){
  float t=(m.y-ro.z)/rd.z;if(t<0.||t>tm+60.)return vec4(0.);vec3 p=ro+rd*t;float x=p.x-m.x,y=p.y-visH(m)+6.;if(abs(x)>330.||y<0.||y>420.)return vec4(0.);
  vec3 c=vec3(0.);float a=0.,o=0.;vec3 l=uSunC*.55+amb(vec3(0.,.2,1.)),str=mix(vec3(.34,.14,.09),vec3(.88,.91,.96),smoothstep(.4,.7,uSn)*.85),zid=vec3(.80,.77,.70);
  if(v>.5){ // cerkev
    if(abs(x-95.)<82.&&y<92.){c=zid*mix(.55,1.,step(95.-60.,x))*l;a=1.;o=step(abs(abs(x-95.)-34.),7.)*step(abs(y-52.),17.);}
    if(y>=90.&&abs(x-95.)<90.*(1.-(y-90.)/78.)&&y<168.){c=str*l;a=1.;}
    if(abs(x+14.)<29.&&y<205.){c=zid*mix(1.08,.62,step(-14.,x))*l;a=1.;o=step(abs(x+14.),6.)*step(abs(y-172.),12.);}
    float w=31.*(1.-smoothstep(205.,262.,y)*.80)*(1.-step(262.,y)*smoothstep(262.,338.,y));if(y>=205.&&y<338.&&abs(x+14.)<w){c=mix(vec3(.17,.20,.19),str,.25)*l*mix(1.2,.6,step(-14.,x));a=1.;}
  }else{ // zidanica
    if(abs(x)<52.&&y<46.){c=zid*l*.9;a=1.;o=step(abs(x+22.),8.)*step(abs(y-24.),9.);if(abs(x-18.)<9.&&y<34.){c=vec3(.18,.09,.05)*l;}}
    if(y>=44.&&y<96.&&abs(x)<64.*(1.-(y-44.)/54.)){c=str*l;a=1.;}}
  c=mix(c,vec3(.05,.06,.08)*l,o);float d=1.-exp(-t*mix(.000060,.00016,uObl));return vec4(mix(c,nebo(normalize(vec3(rd.x,.05,rd.z)),0.)*.9,d),a);}
// ---- bližnji del: sod, kol, trta, žica, klobasa
const vec3 KOL=vec3(3.15,0.,-3.3);
float sodP(vec3 p){float r=length(p.xz),y=p.y;float R=3.05+.55*(1.-exp(y*.22));
  float d=max(r-R,y-.16);d=max(d,-max(r-2.78,-(y-0.)));return d;}
vec2 blizu(vec3 p){
  vec2 d=vec2(1e3,0.);
  float s=sodP(p);d=mn(d,vec2(s*.85,1.));
  float r=length(p.xz),R=3.05+.55*(1.-exp(p.y*.22));float ob=max(abs(r-R)-.045,abs(p.y+.62)-.30);d=mn(d,vec2(ob*.85-.012,2.));
  vec3 q=p-KOL;
  float bz=length(q.xz)-1.9;if(bz>.9)d=mn(d,vec2(bz,3.));else{
    float kr=.30+.020*sin(atan(q.x,q.z)*7.+q.y*.6)+.016*n3(p*vec3(7.,1.2,7.));float k=max(length(q.xz)-kr,q.y-3.95+.25*q.x);d=mn(d,vec2(k*.8,3.));}
  // trta: deblo in en šparon, privezan na žico
  vec3 A=vec3(1.15,-10.,-3.7),B=vec3(1.45,-3.2,-3.6),C=vec3(1.05,-.2,-3.55),D=vec3(1.25,1.05,-3.5);
  vec3 w=p+.10*vec3(sin(p.y*2.1),0.,cos(p.y*1.7))+.05*vec3(n3(p*4.)-.5);
  float t=min(min(cap(w,A,B,.34,.26),cap(w,B,C,.26,.21)),cap(w,C,D,.21,.17));t+=.045*sin(atan(p.x-1.25,p.z+3.6)*5.+p.y*2.4)+.05*(n3(p*vec3(6.,2.,6.))-.5);t=min(t,length((p-vec3(1.22,.95,-3.55))*vec3(1.,1.2,1.))-.27-.08*n3(p*6.));
  d=mn(d,vec2(t*.72,4.));
  vec3 E=vec3(.3,2.05,-3.45),F=vec3(-1.2,2.25,-3.4),G=vec3(-2.6,1.45,-3.4),H=vec3(-3.4,.55,-3.4);vec3 z=p+.045*vec3(0.,sin(p.x*5.),cos(p.x*4.));
  float c=min(min(cap(z,D,E,.095,.075),cap(z,E,F,.075,.062)),min(cap(z,F,G,.062,.052),cap(z,G,H,.052,.038)));
  float oc=fract(p.x*1.15)-.5;c-=.030*smoothstep(.12,.0,abs(oc))*step(p.x,1.);
  c=min(c,cap(z,D,vec3(1.75,2.0,-3.4),.085,.075));d=mn(d,vec2(c*.8,4.));
  float zi=min(length(vec2(p.y-1.35+.012*(p.x-3.)*(p.x-3.)*.4,p.z+3.32)),length(vec2(p.y-3.05+.010*(p.x-3.)*(p.x-3.)*.4,p.z+3.32)))-.016;d=mn(d,vec2(zi,5.));
  // klobasa na žeblju
  vec3 u=p-vec3(2.92,1.72,-2.86);float bk=length(u)-1.35;if(bk>.4)d=mn(d,vec2(bk,6.));else{
    vec2 uv=vec2(length(u.xy*vec2(1.08,.92))-.80,u.z-.05*sin(u.y*2.));float an=atan(u.x,u.y);float kk=length(uv)-(.205+.012*n3(p*9.)-.02*cos(an*3.));
    float gap=.34-abs(an);kk=max(kk,gap*.8);kk=min(kk,min(length(u-vec3(.27,.82,.0))-.13,length(u-vec3(-.27,.82,0.))-.13));
    float vr=min(cap(u,vec3(.27,.88,0.),vec3(.12,1.42,-.10),.022,.022),cap(u,vec3(-.27,.88,0.),vec3(.12,1.42,-.10),.022,.022));
    d=mn(d,vec2(kk*.82,6.));d=mn(d,vec2(vr,7.));d=mn(d,vec2(length(u-vec3(.12,1.44,-.08))-.05,5.));}
  return d;}
vec3 norB(vec3 p,float e){vec2 k=vec2(1.,-1.);return normalize(k.xyy*blizu(p+k.xyy*e).x+k.yyx*blizu(p+k.yyx*e).x+k.yxy*blizu(p+k.yxy*e).x+k.xxx*blizu(p+k.xxx*e).x);}
// ---- kozarec: čaša je odrezan elipsoid, pecelj in noga sta polno steklo
const vec3 EC=vec3(0.,2.95,0.);const vec3 ER=vec3(1.12,1.38,1.12);const float ROB=3.98;const float DNO=1.62;
float gladina(){return mix(DNO+.04,3.18,uNiv);}
vec2 eli(vec3 o,vec3 d,float s){vec3 r=ER*s,q=(o-EC)/r,e=d/r;float a=dot(e,e),b=dot(q,e),c=dot(q,q)-1.,h=b*b-a*c;if(h<0.)return vec2(1.,-1.);h=sqrt(h);return vec2(-b-h,-b+h)/a;}
float noga(vec3 p){float r=length(p.xz);float f=max(r-1.02,p.y-(.035+.26*exp(-r*5.2)+.010*r));f=max(f,-p.y);float st=r-(.070+.16*exp(-max(p.y-.02,0.)*6.)+.30*smoothstep(1.28,1.72,p.y)*smoothstep(1.28,1.72,p.y));st=max(max(st,p.y-1.70),-p.y);return min(f,st);}
float senKoz(vec3 p,out vec3 bar){       // senca in kavstika kozarca na sodu
  bar=vec3(1.);vec2 e=eli(p,uSun,1.);float s=1.;
  if(e.y>0.){float gl=gladina(),yv=p.y+uSun.y*e.x,yi=p.y+uSun.y*e.y,rob=smoothstep(.0,.9,e.y-e.x);float vin=smoothstep(gl+.03,gl-.03,mix(yv,yi,.5));
    vec3 c=normalize((p+uSun*(e.x+e.y)*.5)-EC);float sr=smoothstep(.85,.0,length((p+uSun*dot(EC-p,uSun)-EC)/ER));
    if(yv<ROB){bar=mix(vec3(.80,.82,.84)*(.65+.35*rob),exp(-uVin*1.5)*(.42+3.4*pow(sr,3.)),vin);s=1.;}}
  vec3 q=p+uSun*.05;float t=.05,m=1.;for(int i=0;i<16;i++){float h=noga(p+uSun*t);m=min(m,h*16./t);t+=clamp(h,.03,.3);if(t>4.)break;}
  bar*=mix(.45,1.,clamp(m,0.,1.));return s;}
float sencaB(vec3 p){float t=.05,r=1.;for(int i=0;i<22;i++){float h=blizu(p+uSun*t).x;r=min(r,11.*h/t);t+=clamp(h,.05,.7);if(r<.005||t>13.)break;}r=clamp(r,0.,1.);return r*r*(3.-2.*r);}
vec3 bliznji(vec3 ro,vec3 rd,float t,float m){
  vec3 p=ro+rd*t,n=norB(p,.0012*t+.002),v=-rd,al;float sp=.0,gl=20.;
  if(m<1.5){
    bool vr=n.y>.6&&length(p.xz)<2.80;float x=vr?p.x*1.32+.3:atan(p.x,p.z)*4.4;float i=floor(x),f=abs(fract(x)-.5);vec2 g=vr?vec2(x*5.,p.z*.55+i*7.):vec2(x*5.,p.y*.6+i*5.);
    float l=n2(g*vec2(3.,1.2))*.5+n2(g*vec2(9.,2.))*.3+n2(g*vec2(24.,5.))*.2;al=mix(vec3(.215,.115,.052),vec3(.50,.315,.165),l)*(.78+.40*h1(i+9.));al*=mix(1.,.28,smoothstep(.465,.492,f));
    if(vr){float ma=length(p.xz-vec2(-1.15,.9));al=mix(al,al*vec3(.52,.20,.22),smoothstep(.055,.02,abs(ma-.98))*(.35+.5*n2(p.xz*6.))*.8);al*=mix(.55,1.,smoothstep(2.78,2.45,length(p.xz)));}
    if(vr)n=normalize(n+.05*vec3(l-.5,0.,n2(g*2.)-.5));sp=.10;gl=26.;
  }else if(m<2.5){al=mix(vec3(.075,.070,.068),vec3(.21,.11,.06),smoothstep(.4,.75,fb(p.xy*3.+p.z)));sp=.5;gl=40.;}
  else if(m<3.5){al=mix(vec3(.17,.125,.09),vec3(.42,.36,.29),n3(p*vec3(9.,.9,9.))*.6+.4*n3(p*vec3(26.,2.5,26.)));}
  else if(m<4.5){al=mix(vec3(.105,.062,.036),vec3(.36,.225,.13),n3(p*vec3(14.,3.,14.))*.7+.3*n3(p*30.));if(p.y>1.15)al=mix(al,vec3(.42,.21,.095),.65);}
  else if(m<5.5){al=vec3(.28,.28,.29);sp=.9;gl=50.;}
  else if(m<6.5){float k=n3(p*17.);al=mix(vec3(.20,.045,.022),vec3(.37,.105,.045),n3(p*vec3(6.)))+vec3(.20,.13,.10)*smoothstep(.70,.86,k)*.55;sp=.55;gl=34.;}
  else al=vec3(.72,.62,.45);
  float ce=smoothstep(.45,.8,n.y+.22*(n3(p*5.)-.5))*smoothstep(.45,.75,uSn)*(m<1.5||(m>2.5&&m<4.5)?1.:0.);if(m<1.5&&length(p.xz)<2.6)ce*=smoothstep(1.7,2.4,length(p.xz)+.5*(fb(p.xz*2.)-.5));al=mix(al,vec3(.88,.91,.96),ce);
  float nl=max(dot(n,uSun),0.),sh=1.;vec3 bar=vec3(1.);if(nl>0.){sh=sencaB(p+n*.02);if(m<1.5&&p.y>-.2)senKoz(p+vec3(0.,.002,0.),bar);}
  float ao=clamp(blizu(p+n*.22).x/.22,0.,1.)*.6+.4;if(m<1.5&&n.y>.6)ao*=mix(.55,1.,smoothstep(.7,1.35,length(p.xz)));
  vec3 c=al*(uSunC*nl*sh*bar*1.25+amb(n)*ao);
  c+=al*uSunC*(m>3.5&&m<4.5||m>5.5?1.:.35)*pow(1.-max(dot(n,v),0.),3.)*pow(max(dot(rd,uSun),0.),2.)*sencaB(p+uSun*.3)*1.5;      // svetel rob proti soncu
  vec3 r=reflect(rd,n);c+=sp*(uSunC*sh*bar*pow(max(dot(r,uSun),0.),gl)*1.1+nebo(normalize(vec3(r.x,abs(r.y)+.04,r.z)),0.)*(.04+.5*pow(1.-max(dot(n,v),0.),4.))*ao);
  return c;}
vec3 scena(vec3 ro,vec3 rd,float disk){
  float t=.02,m=-1.;for(int i=0;i<78;i++){vec2 h=blizu(ro+rd*t);if(h.x<.0012*(t+1.)){m=h.y;break;}t+=h.x*.92;if(t>34.)break;}
  if(m>-.5)return bliznji(ro,rd,t,m);
  float T;vec3 c=teren(ro,rd,T);float tm=T>0.?T:1e6;if(T<0.)c=nebo(rd,disk);
  if(rd.y<.25&&rd.y>-.2&&rd.z<-.2){vec4 b=stavba(ro,rd,vec2(500.,-4100.),1.,tm);c=mix(c,b.rgb,b.a);b=stavba(ro,rd,GA+vec2(330.,330.),0.,tm);c=mix(c,b.rgb,b.a);b=stavba(ro,rd,GB+vec2(250.,700.),0.,tm);c=mix(c,b.rgb,b.a);}
  if(rd.y<.12){vec4 v=trte(ro,rd,tm);c=c*(1.-v.a)+v.rgb;}
  return c;}
vec3 odsev(vec3 r){vec3 c=nebo(normalize(vec3(r.x,abs(r.y)*.9+.06,r.z)),1.);return r.y<0.?mix(c,vec3(.20,.14,.08)*uDan,.65):c;}
void main(){
  vec2 u=(gl_FragCoord.xy*2.-uRes)/uRes.y;vec3 rd=normalize(uM*vec3(u*uFov,-1.)),ro=uEye,col;
  // kaj je spredaj: noga/pecelj ali čaša ali nič
  vec3 so=ro,sd=rd,mul=vec3(1.),add=vec3(0.);float sk=1.;vec2 e=eli(ro,rd,1.);float gl=gladina(),tS=-1.;
  {vec3 o=ro;float b=dot(o.xz,rd.xz)/dot(rd.xz,rd.xz);float md=length(o.xz-rd.xz*b);if(md<1.1){float t=max(-b-1.3,.1);for(int i=0;i<64;i++){float h=noga(ro+rd*t);if(h<.0012){tS=t;break;}t+=h*.8;if(t>-b+1.3)break;}}}
  bool casa=e.y>0.&&ro.y+rd.y*e.x<ROB||e.y>0.&&ro.y+rd.y*e.y<ROB;
  if(casa&&e.y>0.){
    float t0=e.x;vec3 p=ro+rd*t0;bool spr=p.y<ROB;vec3 n=normalize((p-EC)/(ER*ER));float fr=0.;vec3 lesk=vec3(0.),bar=vec3(1.);
    if(spr){float c=max(-dot(n,rd),0.);fr=.035+.965*pow(1.-c,5.);lesk+=odsev(reflect(rd,n))*fr;lesk+=uSunC*pow(max(dot(reflect(rd,n),uSun),0.),260.)*3.;bar*=mix(vec3(.62,.70,.72),vec3(.965,.975,.975),smoothstep(.0,.42,c));}
    vec3 o=p,d=rd;float t1=e.y;vec3 vin=vec3(0.);bool vVinu=false;
    float tg=rd.y<-1e-4?(gl-ro.y)/rd.y:-1.;
    if(spr&&p.y<gl){d=refract(rd,n,1./1.335);o=p+d*.002;vVinu=true;}
    else if(tg>t0&&tg<t1){o=ro+rd*tg;vec3 ng=normalize(vec3((n2(o.xz*5.+uT*.8)-.5)*.05*(1.+3.*uTok),1.,(n2(o.xz*5.+9.-uT*.7)-.5)*.05*(1.+3.*uTok)));float c=max(-dot(rd,ng),0.),f=.03+.97*pow(1.-c,5.);vec3 rr=reflect(rd,ng);
      lesk+=odsev(rr)*f*bar;lesk+=uSunC*pow(max(dot(rr,uSun),0.),180.)*4.;d=refract(rd,ng,1./1.335);bar*=1.-f;vVinu=true;}
    if(vVinu){
      vec2 k=eli(o,d,.985);float tk=max(k.y,.0),tv=d.y>1e-4?(gl-o.y)/d.y:1e4;bool vrh=tv<tk;float L=vrh?tv:tk;vec3 q=o+d*L;
      vec3 nn=vrh?vec3(0.,-1.,0.):-normalize((q-EC)/(ER*ER));vec3 d2=refract(d,nn,1.335);bool tir=dot(d2,d2)<.01;if(tir)d2=reflect(d,nn);
      if(vrh&&!tir){vec2 k2=eli(q,d2,1.);q+=d2*max(k2.y,0.);}
      so=q+d2*.03;sd=d2;sk=.25;vec3 tr=exp(-uVin*(L*.9+.10));
      // sonce, zbrano v vinu: žarilna lisa na strani proti gledalcu
      vec3 m=(o+q)*.5;float gor=pow(max(dot(normalize(d2),uSun),0.),5.);float jd=pow(max(dot(d2,uSun),0.),60.);
      mul=tr*(tir?.75:1.);vin=tr*uSunC*(gor*.20+jd*1.25+.05)+uSunC*exp(-uVin*1.1)*.07*(1.-exp(-L*.8));
      float me=n3(m*26.+vec3(0.,-uT*2.2,0.));vin+=uTok*tr*uSunC*smoothstep(.80,.93,me)*smoothstep(gl-1.4,gl,m.y)*.5;       // mehurčki pod curkom
      float men=smoothstep(.030,.0,abs((spr?p.y:gl+1.)-gl));mul*=mix(1.,.55,men);vin=mix(vin,vin*.55+uSunC*exp(-uVin*.5)*.32,men);
    }else{vec3 q=ro+rd*t1;vec3 nn=normalize((q-EC)/(ER*ER));float c=abs(dot(nn,rd));vec3 dd=normalize(rd+nn*.05*pow(1.-c,3.));so=q+rd*.02;sd=dd;
      if(q.y<ROB){bar*=mix(vec3(.66,.73,.75),vec3(.97,.98,.98),smoothstep(.0,.42,c));vec3 r=reflect(rd,-nn);lesk+=odsev(r)*(.03+.6*pow(1.-c,5.))*.6+uSunC*pow(max(dot(r,uSun),0.),200.)*1.4;}}
    if(!spr){vec3 q=ro+rd*t1;}
    mul*=bar*(1.-fr);add=vin*bar*(1.-fr)+lesk;
  }else if(tS>0.){vec3 p=ro+rd*tS;vec2 k=vec2(1.,-1.);float E=.004;vec3 n=normalize(k.xyy*noga(p+k.xyy*E)+k.yyx*noga(p+k.yyx*E)+k.yxy*noga(p+k.yxy*E)+k.xxx*noga(p+k.xxx*E));float c=max(-dot(n,rd),0.),f=.04+.96*pow(1.-c,5.);
    vec3 d=refract(rd,n,1./1.5);d=normalize(mix(d,rd,p.y<.12?.75:.0));if(p.y>.12){vec3 nn=normalize(vec3(d.x,0.,d.z));d=normalize(d+(d-nn*dot(d,nn))*.55);}
    if(p.y<.12)f*=.35;so=p+d*.2;sd=d;sk=.4;mul=mix(vec3(.60,.68,.70),vec3(.95,.97,.97),smoothstep(0.,.5,c))*(1.-f);add=odsev(reflect(rd,n))*f+uSunC*pow(max(dot(reflect(rd,n),uSun),0.),200.)*3.;
    float zl=smoothstep(1.0,1.7,p.y)*uNiv;add+=uSunC*exp(-uVin*.9)*zl*.28;}
  col=scena(so,sd,sk)*mul+add;
  // rob kozarca
  {float t=(ROB-ro.y)/rd.y;if(t>0.){vec3 p=ro+rd*t;float R=ER.x*sqrt(1.-pow((ROB-EC.y)/ER.y,2.)),r=length(p.xz),w=.0035*abs(t)/max(abs(rd.y)*4.,.35);float k=smoothstep(w+.022,.006,abs(r-R));float s=.5+.5*dot(normalize(p.xz),normalize(uSun.xz));col=mix(col,mix(vec3(.55,.60,.62)*uDan,uSunC*1.5+.4,pow(s,3.)),k*.62);}}
  // curek sonca: krivulja od sonca v čašo
  if(uTok>.002){vec3 A=vec3(.10,gl,.05),B=vec3(.02,4.9,-.1),C=uEye+uSun*60.;float best=1e3,tt=0.;vec3 a=A;
    for(int i=1;i<=18;i++){float s=float(i)/18.;s*=s;vec3 b=mix(mix(A,B,s),mix(B,C,s),s);vec3 u1=b-a,w0=ro-a;float uu=dot(u1,u1),ud=dot(u1,rd),d1=dot(u1,w0),e1=dot(rd,w0),D=uu-ud*ud;float sc=clamp((d1-ud*e1)/max(D,1e-5),0.,1.);vec3 P=a+u1*sc;float tz=dot(P-ro,rd);float dd=length(P-ro-rd*tz)/max(tz,1.)*8.;if(dd<best){best=dd;tt=s;}a=b;}
    float R=mix(.060,.62,tt)*(.9+.25*n2(vec2(tt*30.+uT*3.,3.)));float jd=smoothstep(R,R*.35,best),sij=exp(-best*best/(R*R*9.));vec3 zl=vec3(1.,.70,.20);float bl=1.-smoothstep(.25,.9,tt)*.75;
    col=mix(col,col*.25+zl*1.75+vec3(1.,.95,.7)*smoothstep(R*.5,0.,best)*.9,jd*uTok*bl*.88);col+=zl*sij*uTok*.30*bl;}
  col=max(col,0.);col=col*(1.+col*.10)/(1.+col*.42);col=pow(col*1.10,vec3(1./2.05));col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,1.12);
  vec2 w=gl_FragCoord.xy/uRes-.5;col*=1.-.42*dot(w,w);col+=(texture2D(uN,gl_FragCoord.xy/256.).x-.5)/200.;
  gl_FragColor=vec4(col,1.);}`;
  var U = 'uRes uEye uSun uSunC uVin uM uFov uObl uEl uT uSn uNiv uTok uDan uN'.split(' ');
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function smer(az, v) { var d = (az - 215) * Math.PI / 180, e = v * Math.PI / 180; return [Math.sin(d) * Math.cos(e), Math.sin(e), -Math.cos(d) * Math.cos(e)]; }

  function Prizor(platno) {
    var gl = platno.getContext('webgl', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('WebGL');
    function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }
    var p = gl.createProgram(), v = sh(gl.VERTEX_SHADER, VS), f = sh(gl.FRAGMENT_SHADER, FS); gl.attachShader(p, v); gl.attachShader(p, f); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); this.gl = gl; this.platno = platno; this.p = p; this.f = f; this.vz = gl.getExtension('KHR_parallel_shader_compile');
  }
  Prizor.prototype.nared = function () { return !!this.L || !this.vz || this.gl.getProgramParameter(this.p, this.vz.COMPLETION_STATUS_KHR); };   // vprašanje ne ustavi strani
  Prizor.prototype.pripravi = function () {
    var gl = this.gl, p = this.p; if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getShaderInfoLog(this.f) || gl.getProgramInfoLog(p) || 'shader');
    gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0);
    var a = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    var L = {}; U.forEach(function (n) { L[n] = gl.getUniformLocation(p, n); }); 
    // šum: v kanalu y je isti šum, zamaknjen za eno plast (dvokanalni trik za 3D-šum iz ene teksture)
    var N = 256, r = new Uint8Array(N * N), d = new Uint8Array(N * N * 4), s = 20270122;
    for (var i = 0; i < N * N; i++) { s = (s + 0x6D2B79F5) | 0; var z = Math.imul(s ^ (s >>> 15), 1 | s); z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z; r[i] = (z ^ (z >>> 14)) & 255; }
    for (var y = 0; y < N; y++) for (var x = 0; x < N; x++) { var k = (y * N + x) * 4; d[k] = r[y * N + x]; d[k + 1] = r[((y - 17 + N) % N) * N + (x - 37 + N) % N]; d[k + 3] = 255; }
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
    [[gl.TEXTURE_WRAP_S, gl.REPEAT], [gl.TEXTURE_WRAP_T, gl.REPEAT], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q[0], q[1]); });
    this.L = L;
  };
  /* o: {sonce:{v,az}, dni 0–1 (neposredno sonce), obl 0–1, sneg 0–1, vino 0–1 (napolnjenost), tok 0–1 (curek), t, kam:{az,p,d,fov,x,y}, w, h} */
  Prizor.prototype.render = function (o) {
    if (!this.L) this.pripravi();
    var gl = this.gl, L = this.L, c = this.platno, w = Math.round(o.w), h = Math.round(o.h); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, w, h);
    var k = o.kam, A = k.az * Math.PI / 180, P = k.p * Math.PI / 180, D = k.d, cil = [k.x * Math.cos(A), k.y, -k.x * Math.sin(A)], n = [Math.sin(A) * Math.cos(P), Math.sin(P), Math.cos(A) * Math.cos(P)], oko = [cil[0] + n[0] * D, cil[1] + n[1] * D, cil[2] + n[2] * D];
    var r = [Math.cos(A), 0, -Math.sin(A)], u = [n[1] * r[2] - n[2] * r[1], n[2] * r[0] - n[0] * r[2], n[0] * r[1] - n[1] * r[0]];
    var e = o.sonce.v, T = ss(0, 24, e), moc = o.dni * 2.3, v3 = function (n, v) { gl.uniform3f(L[n], v[0], v[1], v[2]); }, f1 = function (n, v) { gl.uniform1f(L[n], v); };
    gl.uniform2f(L.uRes, w, h); v3('uEye', oko); gl.uniformMatrix3fv(L.uM, false, [r[0], r[1], r[2], u[0], u[1], u[2], n[0], n[1], n[2]]); f1('uFov', Math.tan(k.fov * Math.PI / 360));
    v3('uSun', smer(o.sonce.az, e)); v3('uSunC', [moc, moc * (.70 + .22 * T), moc * (.40 + .42 * T)]); v3('uVin', o.barva || [.10, .40, 1.75]);
    f1('uObl', o.obl); f1('uEl', e); f1('uT', o.t || 0); f1('uSn', o.sneg || 0); f1('uNiv', o.vino); f1('uTok', o.tok || 0); f1('uDan', o.dan === undefined ? 1 : o.dan); gl.uniform1i(L.uN, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  g.VincencPrizor = { Prizor: Prizor, ss: ss };
})(typeof window !== 'undefined' ? window : globalThis);
