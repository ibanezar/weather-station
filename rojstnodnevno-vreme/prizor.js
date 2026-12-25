/* /rojstnodnevno-vreme/ -- prizor: medvedek na okenski polici gleda vreme izbranega dne (WebGL 1, brez knjižnic). Čista funkcija stanja: isto rišejo stran,
   slika za deljenje in video. Enota je decimeter; x desno (zahod), y gor, z v sobo; okno gleda proti jugu, zato gre sonce čez dan z leve na desno. */
(function (g) {
  'use strict';
  var VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  var FS = `precision highp float;
uniform vec2 uRes;uniform vec3 uEye,uSun,uSunC,uAmb,uLun,uTer;uniform mat3 uM;uniform float uFov,uObl,uEl,uT,uSn,uDez,uSnezi,uVet,uMraz,uZel,uJes,uFaza,uNoc,uTem,uSal,uLuc;uniform sampler2D uN,uK;
float n3(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);vec2 q=(p.xy+vec2(37.,17.)*p.z)+f.xy;vec2 r=texture2D(uN,(q+.5)/256.).yx;return mix(r.x,r.y,f.z);}
float n2(vec2 x){vec2 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);return texture2D(uN,(p+f+.5)/256.).x;}
float h1(float n){return texture2D(uN,(vec2(mod(n,256.),floor(n/256.))+.5)/256.).x;}
float fb(vec2 p){return n2(p)*.5+n2(p*2.03+7.)*.25+n2(p*4.1+3.)*.125+n2(p*8.3+1.)*.0625;}
float cap(vec3 p,vec3 a,vec3 b,float r0,float r1){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*h)-mix(r0,r1,h);}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float eli(vec3 p,vec3 r){float k=length(p/r);return k*(k-1.)/max(length(p/(r*r)),1e-4);}
float sm(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
vec2 mn(vec2 a,vec2 b){return a.x<b.x?a:b;}
// ---- nebo: dan, mrak, noč z zvezdami in luno v pravi meni
vec3 nebo(vec3 d,float disk){
  float y=max(d.y,0.),az=dot(normalize(d.xz+1e-4),normalize(uSun.xz+1e-4))*.5+.5,dan=smoothstep(-7.,7.,uEl),nz=smoothstep(-11.,-1.,uEl)*(1.-smoothstep(4.,20.,uEl));
  vec3 zen=mix(vec3(.010,.018,.050),vec3(.10,.29,.68),dan),hor=mix(vec3(.026,.040,.085),vec3(.60,.76,.92),dan);
  zen=mix(zen,vec3(.10,.14,.34)*(.35+.65*dan),nz*.7);hor=mix(hor,mix(vec3(.52,.42,.52),vec3(1.25,.62,.26),pow(az,5.))*(.30+.70*dan),nz*.85);
  vec3 c=mix(hor,zen,pow(clamp(y*1.55,0.,1.),.58));
  float m=max(dot(d,uSun),0.),j=1.-smoothstep(.2,.9,uObl);
  c+=j*dan*(vec3(1.,.66,.32)*pow(m,12.)*.26+disk*(vec3(1.,.88,.66)*pow(m,900.)*1.4+vec3(1.,.96,.86)*smoothstep(.99935,.9997,m)*9.));
  if(uNoc>.01){vec3 g=d*190.;vec3 k=floor(g);float s=h1(mod(k.x*7.+k.y*131.+k.z*37.,65000.)),r=length(fract(g)-.5);c+=uNoc*(1.-uObl)*step(.984,s)*smoothstep(.34,.0,r)*(.35+1.6*h1(s*9000.))*(.8+.2*sin(uT*3.+s*900.));
    float ml=max(dot(d,uLun),0.);if(uLun.y>-.05){vec3 u=normalize(cross(uLun,vec3(0.,1.,0.))),w=cross(u,uLun);vec2 q=vec2(dot(d,u),dot(d,w))/.040;float r2=dot(q,q);
      float osv=0.;if(r2<1.){float z=sqrt(1.-r2),f=uFaza*6.2832;osv=smoothstep(-.05,.12,dot(vec3(q.x,q.y,z),vec3(sin(f),0.,-cos(f))));float mo=.72+.35*fb(q*2.2+4.);c=mix(c,vec3(1.05,1.02,.92)*mo*(osv*1.35+.035),smoothstep(1.,.93,r2)*(1.-.85*uObl));}
      float kf=.5-.5*cos(uFaza*6.2832);c+=vec3(.50,.58,.78)*pow(ml,60.)*.16*kf*uNoc;}}
  vec2 q=d.xz/(d.y+.17)*vec2(1.1,1.5)+vec2(uT*(.02+.05*uVet),uT*.012);float f=fb(q)+.22*fb(q*3.1+5.),o=smoothstep(.76-uObl*.72,1.02-uObl*.60,f+.08);
  vec3 oc=mix(vec3(1.06,1.03,1.02),vec3(.55,.59,.66),smoothstep(.35,1.,uObl));oc=mix(oc,vec3(1.5,.86,.52),pow(az,4.)*nz*(1.-uObl*.8));oc*=(.72+.50*fb(q*2.1+1.))*mix(.045,1.,dan);oc=mix(oc,vec3(.060,.068,.095)*(.6+.8*fb(q*2.1+1.)),uNoc*.8);
  c=mix(c,oc,o*smoothstep(-.02,.09,d.y+.015)*mix(.95,.90,uNoc));return c;}
vec3 amb(vec3 n){return uAmb*mix(mix(.46,.90,uSn),1.+.25*uSn,n.y*.5+.5);}
// ---- pokrajina
float gric(vec2 p,vec2 c,float r){vec2 q=(p-c)/r;return exp(-dot(q,q)*1.35);}
float visH(vec2 p){float r=length(p);return -34.+4.*(n2(p*.012)-.5)*smoothstep(40.,200.,r)-28.*smoothstep(120.,900.,r)+470.*gric(p,vec2(-2700.,-5200.),1700.)+300.*gric(p,vec2(2500.,-3900.),1300.)
    +smoothstep(1500.,4200.,r)*(110.*(n2(p*.0010)-.4)+40.*(n2(p*.0034+4.)-.5))+smoothstep(6000.,13000.,r)*(900.+1500.*n2(p*vec2(.00026,.00012)+7.2)+320.*n2(p*.0009));}
vec3 drevje(vec2 q){float k=n2(q*.055)*.6+n2(q*.13)*.4;vec3 l=mix(mix(vec3(.10,.075,.055),vec3(.24,.18,.13),k),mix(vec3(.030,.075,.022),vec3(.13,.23,.055),k),uZel);l=mix(l,mix(vec3(.30,.11,.025),vec3(.62,.36,.06),k),uJes);return mix(l,vec3(.020,.045,.028)+.05*k,smoothstep(.45,.60,n2(q*.012+20.)));}
vec3 teren(vec3 ro,vec3 rd,out float T){
  float t=20.,pt=20.;T=-1.;if(rd.y>.24)return vec3(0.);
  for(int i=0;i<110;i++){vec3 p=ro+rd*t;float h=p.y-visH(p.xz);if(h<.0008*t){T=t;break;}pt=t;t+=max(h*.70,.040*t);if(t>17000.)break;}
  if(T<0.)return vec3(0.);
  float a=pt,b=T;for(int i=0;i<7;i++){float m=(a+b)*.5;vec3 p=ro+rd*m;if(p.y-visH(p.xz)<0.)b=m;else a=m;}T=b;
  vec3 p=ro+rd*T;float e=2.+T*.004;vec3 n=normalize(vec3(visH(p.xz-vec2(e,0.))-visH(p.xz+vec2(e,0.)),2.*e,visH(p.xz-vec2(0.,e))-visH(p.xz+vec2(0.,e))));
  float g=fb(p.xz*.012)*.6+.4*fb(p.xz*.11),bl=smoothstep(900.,90.,T),sn=smoothstep(.36,.50,uSn*1.12-.50*(fb(p.xz*mix(.011,.045,bl)+3.)-.22)+.10*(n2(p.xz*.4)-.5)*bl);
  vec3 tr=mix(mix(vec3(.17,.165,.075),vec3(.33,.28,.15),g),mix(vec3(.085,.19,.030),vec3(.24,.36,.075),g),max(uZel,.55*uJes))*(.80+.45*n2(p.xz*.5)*bl);
  vec2 f=floor(p.xz*vec2(.0021,.0032)+.25*n2(p.xz*.002));float nj=smoothstep(700.,1500.,T)*step(.45,h1(f.x*7.+f.y*13.+90.));tr=mix(tr,mix(vec3(.26,.18,.10),mix(vec3(.22,.33,.07),vec3(.52,.43,.14),h1(f.x*3.+f.y*5.+7.)),uZel),nj*.6);
  vec3 al=mix(tr,vec3(.84,.88,.94),sn);
  float hb=smoothstep(8.,90.,p.y+60.*(n2(p.xz*.0022)-.5)),gz=max(smoothstep(.50,.56,n2(p.xz*.0013+vec2(40.,11.))+.08*n2(p.xz*.02)+.20*hb),smoothstep(.62,.66,n2(p.xz*.0060+3.)))*smoothstep(700.,1500.,T);
  float ce=smoothstep(900.,1800.,p.y)*0.;al=mix(al,mix(drevje(p.xz),vec3(.62,.67,.74),sn*.42),gz);al=mix(al,mix(vec3(.30,.30,.30),vec3(.88,.91,.96),max(sn,smoothstep(1500.,1900.,p.y)*(1.-uZel))),smoothstep(1250.,1700.,p.y));n=normalize(n+gz*vec3(n2(p.xz*.03)-.5,0.,n2(p.xz*.03+9.)-.5)*1.3);
  float sh=1.;if(uEl>0.)for(int i=1;i<8;i++){float q=float(i);vec3 c=p+uSun*(q*q*40.+12.);sh=min(sh,clamp(.5+(c.y-visH(c.xz))/(14.+q*14.),0.,1.));}
  // cesta skozi vas
  float cx=p.x-60.-55.*sin(p.z*.0042+.4)-.05*p.z,w=11.;al=mix(al,mix(vec3(.20,.19,.18),vec3(.55,.58,.62),sn*.75),smoothstep(w+2.,w-2.,abs(cx))*smoothstep(1500.,1100.,T));
  vec3 c=al*(uSunC*max(dot(n,uSun),0.)*sh+amb(n));
  float d=1.-exp(-T*mix(.000060,.00020,max(uObl*.7,max(uDez,uSnezi))));return mix(c,nebo(normalize(vec3(rd.x,.05,rd.z)),0.)*.94,d);}
// hiše: konveksno telo iz osmih ravnin; vrne razdaljo, normalo in lokalno točko
bool hisa(vec3 ro,vec3 rd,vec3 c,vec3 s,float st,float yaw,out float t,out vec3 n,out vec3 q){
  float ca=cos(yaw),sa=sin(yaw);vec3 o=ro-c;o=vec3(ca*o.x-sa*o.z,o.y,sa*o.x+ca*o.z);vec3 d=vec3(ca*rd.x-sa*rd.z,rd.y,sa*rd.x+ca*rd.z);float a=-1e6,b=1e6;n=vec3(0.);
  vec2 rf=normalize(vec2(st,s.x));for(int i=0;i<6;i++){vec3 m=i==0?vec3(1.,0.,0.):i==1?vec3(-1.,0.,0.):i==2?vec3(0.,0.,1.):i==3?vec3(0.,0.,-1.):i==4?vec3(rf,0.):vec3(-rf.x,rf.y,0.);
    float h=i<2?s.x:i<4?s.z:rf.y*(s.y+st),dn=dot(m,d),k=h-dot(m,o);if(abs(dn)<1e-5){if(k<0.)return false;}else{float u=k/dn;if(dn<0.){if(u>a){a=u;n=m;}}else b=min(b,u);}}
  if(a>b||a<0.)return false;t=a;q=o+d*a;if(q.y<-14.)return false;n=vec3(ca*n.x+sa*n.z,n.y,-sa*n.x+ca*n.z);return true;}
vec3 fasada(vec3 q,vec3 s,vec3 n,float id,float t,vec3 rd){
  float r=h1(id*17.+3.);vec3 zid=mix(vec3(.86,.83,.75),mix(vec3(.90,.76,.50),vec3(.80,.84,.86),step(.5,h1(id*5.+1.))),step(.45,r)*.7),al=zid,em=vec3(0.);
  if(n.y>.3){al=mix(vec3(.42,.155,.085),vec3(.30,.20,.16),step(.6,h1(id+50.)))*(.75+.4*n2(vec2(q.z*1.1,q.y*1.4)));al=mix(al,vec3(.86,.89,.95),smoothstep(.30,.42,uSn+.1*(n2(q.xz*.2)-.5)));}
  else{bool ce=abs(abs(q.z)-s.z)<.2;float u=ce?q.x:q.z,w=ce?s.x:s.z;float k=(u+w)/(w*2.)*max(1.,floor(w/13.)),ix=floor(k),iy=floor((q.y+6.)/19.);vec2 f=vec2((fract(k)-.5)*(w*2./max(1.,floor(w/13.))),fract((q.y+6.)/19.)*19.-10.);
    float na=step(-6.,q.y)*step(q.y,s.y-1.),ok=step(abs(f.x),4.2)*step(abs(f.y),5.6)*na,ro=step(abs(f.x),5.4)*step(abs(f.y),6.8)*na,po=step(5.4,abs(f.x))*step(abs(f.x),9.4)*step(abs(f.y),6.)*na;al=mix(al,mix(vec3(.16,.26,.17),vec3(.33,.17,.09),step(.5,h1(id*7.))),po);ok*=step(.45,abs(f.x))*step(.35,abs(f.y+1.2));
    al=mix(al,vec3(.95),ro*.8);vec3 st=vec3(.07,.09,.12);float lu=step(.42,h1(id*31.+ix*7.+iy*3.+(ce?0.:11.)));al=mix(al,st,ok);em=ok*lu*uLuc*vec3(1.5,.82,.32)*(.75+.5*h1(id+ix));al*=mix(.62,1.,smoothstep(-13.,-4.,q.y));}
  vec3 c=al*(uSunC*max(dot(n,uSun),0.)+amb(n))+em;float d=1.-exp(-t*mix(.000060,.00020,max(uObl*.7,max(uDez,uSnezi))));return mix(c,nebo(normalize(vec3(rd.x,.05,rd.z)),0.)*.94,d);}
void vas(vec3 ro,vec3 rd,inout vec3 c,inout float tm){
  float t;vec3 n,q;
  for(int i=0;i<8;i++){float f=float(i);vec2 m=i==0?vec2(-138.,-560.):i==1?vec2(-30.,-940.):i==2?vec2(-265.,-900.):i==3?vec2(168.,-720.):i==4?vec2(70.,-1330.):i==5?vec2(-190.,-1420.):i==6?vec2(420.,-1240.):vec2(-420.,-1500.);
    vec3 s=vec3(38.+14.*h1(f*9.),30.+13.*step(.5,h1(f*3.+2.)),50.+20.*h1(f+4.));if(hisa(ro,rd,vec3(m.x,visH(m)+12.,m.y),s,28.+8.*h1(f+8.),.5+f*1.9,t,n,q)&&t<tm){tm=t;c=fasada(q,s,n,f+1.,t,rd);}}
  // cerkev: ladja, zvonik in kapa
  vec2 m=vec2(215.,-1650.);vec3 b=vec3(m.x,visH(m)+16.,m.y);vec3 s=vec3(48.,52.,100.);if(hisa(ro,rd,b+vec3(70.,0.,-20.),s,48.,1.25,t,n,q)&&t<tm){tm=t;c=fasada(q,s,n,20.,t,rd);}
  if(hisa(ro,rd,b-vec3(40.,0.,0.),vec3(26.,170.,26.),1.,.32,t,n,q)&&t<tm){tm=t;vec3 al=vec3(.90,.87,.80);float ok=step(abs(abs(q.z)-26.)<.2?abs(q.x):abs(q.z),7.)*step(abs(q.y-140.),15.);al=mix(al,vec3(.06,.07,.09),ok);c=al*(uSunC*max(dot(n,uSun),0.)+amb(n))+ok*uLuc*vec3(.5,.28,.1);}
  float tk=(b.z-ro.z)/rd.z;vec3 p=ro+rd*tk;float x=p.x-b.x+40.,y=p.y-b.y-170.;if(tk>0.&&tk<tm&&y>0.&&y<150.){float w=y<34.?30.+10.*sin(y/34.*3.14):y<54.?mix(20.,15.,(y-34.)/20.):15.*max(0.,1.-(y-54.)/70.)+1.;if(abs(x)<w){tm=tk;vec3 nn=normalize(vec3(x/w,.35,.8));c=mix(vec3(.17,.27,.24),vec3(.85,.89,.95),smoothstep(.4,.6,uSn)*.7)*(uSunC*max(dot(nn,uSun),.05)+amb(nn));}}}
// drevesi pred hišo: ploskvi s krošnjo iz šuma, letni čas odloča o listju
void krosnja(vec3 ro,vec3 rd,vec2 m,float R,float sd,inout vec3 c,inout float tm){
  float t=(m.y-ro.z)/rd.z;if(t<0.||t>tm)return;vec3 p=ro+rd*t;float y0=visH(m);vec2 q=p.xy-vec2(m.x,y0+R*1.75);q.x-=uVet*(sin(uT*1.7+sd)*.035+.03)*(q.y+R*1.7);
  if(abs(q.x)>R*1.4||abs(q.y)>R*1.9)return;float r=length(q*vec2(1.,.88))/R,a=0.;vec3 al;float listi=max(uZel,uJes);
  float an=atan(q.x,q.y+R*.95),ra=length(q+vec2(0.,R*.95))/R;
  float veje=smoothstep(.05+.05*ra,.0,abs(fract(an*3.2+.35*n2(q/R*3.+sd)+.22*n2(q/R*9.))-.5)*.30)*smoothstep(1.02,.8,r+.15*n2(q/R*6.))*step(-.95*R,q.y);
  veje=max(veje,smoothstep(.80,.92,1.-abs(n2(q/R*vec2(15.,11.)+sd)-.5)*2.)*smoothstep(1.02,.72,r+.2*n2(q/R*5.))*.75);
  float deb=step(abs(q.x+.03*R*sin(q.y/R*4.)),R*.085*(1.1-.25*q.y/R))*step(q.y,-.35*R);a=max(veje,deb);al=mix(vec3(.13,.095,.07),vec3(.30,.24,.19),n2(q/R*20.));al=mix(al,vec3(.86,.89,.95),smoothstep(.35,.6,uSn)*.62*(1.-deb));
  vec3 n=vec3(0.,.3,1.);if(listi>.02){float f=fb(q/R*4.+sd)+.55*fb(q/R*13.+sd),rr=9.;for(int i=0;i<7;i++){float g=float(i)+sd;vec2 b=vec2((h1(g*3.)-.5)*1.25,(h1(g*7.+2.)-.45)*1.45)*(i==0?0.:1.);rr=min(rr,length(q/R-b)/(i==0?.72:.34+.22*h1(g*5.)));}float k=smoothstep(1.06,.90,rr+.62*(.62-f));float kos=smoothstep(.02,.35,listi*1.25-.55*n2(q/R*17.+3.));k*=kos;
    float vs=.55+.45*smoothstep(-1.,.7,q.y/R);vec3 l=mix(vec3(.035,.085,.018),vec3(.20,.33,.06),smoothstep(.42,.95,f))*vs;l=mix(l,mix(vec3(.36,.13,.02),vec3(.86,.52,.08),smoothstep(.45,.95,f)),uJes);l=mix(l,vec3(.86,.89,.95),smoothstep(.4,.7,uSn)*.5);al=mix(al,l,k);a=max(a,k);n=normalize(vec3(q/R*1.1+.8*(vec2(n2(q/R*6.+sd),n2(q/R*6.+sd+9.))-.5),.55));}
  if(a<.01)return;vec3 d=al*(uSunC*(max(dot(n,uSun),0.)*.8+.22)+amb(n));c=mix(c,d,a);if(a>.6)tm=t;}
vec3 zunaj(vec3 ro,vec3 rd){
  float T;vec3 c=teren(ro,rd,T);float tm=T>0.?T:1e6;if(T<0.)c=nebo(rd,1.);
  if(rd.y<.16&&rd.y>-.3)vas(ro,rd,c,tm);
  krosnja(ro,rd,vec2(80.,-330.),38.,3.,c,tm);krosnja(ro,rd,vec2(-70.,-470.),27.,11.,c,tm);krosnja(ro,rd,vec2(8.,-860.),46.,23.,c,tm);
  {float t=(-196.-ro.z)/rd.z;if(t>0.&&t<tm){vec3 p=ro+rd*t;float y=p.y-visH(vec2(p.x,-196.)),k=fract(p.x/3.4)-.5,a=step(abs(k),.32)*step(y,11.5-abs(k)*5.);a=max(a,step(abs(y-3.),.7)+step(abs(y-8.),.7));if(y<13.5&&a>.5&&abs(p.x-34.)>9.){vec3 al=vec3(.66,.63,.57)*(.75+.35*n2(vec2(p.x*3.,y*.4)));c=al*(uSunC*.22+amb(vec3(0.,.3,1.)));}
    if(uSn>.3&&abs(p.x-34.)>9.&&abs(y-12.+abs(k)*5.*step(abs(k),.32))<.2+1.1*uSn*step(abs(k),.34))c=vec3(.88,.92,.98)*(uSunC*.4+amb(vec3(0.,1.,0.)));}}
  // padavine: plasti v prostoru
  vec2 a=vec2(atan(rd.x,-rd.z),rd.y);
  if(uDez>.01){float s=0.;for(int i=0;i<4;i++){float f=float(i),m=15.+f*11.;vec2 q=a*m*vec2(3.2,.42);q.x+=a.y*m*uVet*1.5;q.y+=uT*(9.-f*1.2);vec2 k=floor(q);float r=h1(mod(k.x*17.+k.y*61.+f*300.,65000.));vec2 w=fract(q)-vec2(.2+.6*h1(r*999.),.5);s+=step(1.-uDez*.62,r)*smoothstep(.055+.02*f,.0,abs(w.x))*smoothstep(.48,.1,abs(w.y))*(.40-.06*f);}
    c=mix(c,(uAmb*.9+.05)*1.15,min(s*.55,.6));}
  if(uSnezi>.01){float s=0.;for(int i=0;i<7;i++){float f=float(i),m=7.+f*6.5;vec2 q=a*m+vec2(uT*uVet*(.9+.1*f)+.35*sin(uT*.6+f*2.+a.y*m*.5),uT*(1.5+.2*f)+f*3.7);vec2 k=floor(q);float r=h1(mod(k.x*17.+k.y*61.+f*300.,65000.));vec2 w=fract(q)-.5-.32*vec2(h1(r*999.)-.5,h1(r*777.+9.)-.5)*2.;float R=mix(.09,.20,h1(r*555.));s=max(s,step(1.-uSnezi*.85,r)*smoothstep(R,R*.35,length(w))*(.98-.07*f));}
    c=mix(c,uSunC*.3+uAmb*1.35+.02,s*.92);}
  return c;}
// ---- soba: okno, polica, medvedek, koledar, zavesi, vrtiljak
const float SIR=7.4;const float VIS=15.;const vec3 MED=vec3(-3.35,.12,.65);const vec3 KOL=vec3(4.15,1.92,1.15);
vec3 vMed(vec3 p){p-=MED;float a=2.42,c=cos(a),s=sin(a);return vec3(c*p.x-s*p.z,p.y,s*p.x+c*p.z);}
vec2 medved(vec3 p){
  float d=eli(p-vec3(0.,1.36,0.),vec3(1.14,1.36,1.02));vec3 h=p-vec3(0.,3.32,.12);d=sm(d,eli(h,vec3(1.06,.96,.97)),.16);
  vec3 q=vec3(abs(p.x),p.yz);d=sm(d,cap(q,vec3(.92,2.05,.15),vec3(1.22,1.05,.92),.36,.42),.12);d=sm(d,cap(q,vec3(.55,.48,.45),vec3(.88,.46,1.72),.50,.44),.14);
  float us=eli(q-vec3(.82,4.12,.0),vec3(.42,.42,.24));d=sm(d,us,.10);d=sm(d,length(p-vec3(0.,.55,-1.0))-.30,.08);
  float fur=(n3(p*13.)-.5)*.055+(n3(p*31.)-.5)*.035;vec2 r=vec2(d+fur,1.);
  float gb=eli(p-vec3(0.,3.06,.98),vec3(.47,.38,.42));gb=min(gb,eli(q-vec3(.82,4.12,.17),vec3(.25,.25,.12)));gb=min(gb,eli(q-vec3(.90,.47,2.10),vec3(.32,.34,.12)));r=mn(r,vec2(gb+fur*.6,2.));
  r=mn(r,vec2(min(eli(p-vec3(0.,3.27,1.36),vec3(.17,.12,.10)),length(q-vec3(.40,3.52,.98))-.105),3.));
  if(uSal>.01){vec3 s=p-vec3(0.,2.42,.04);float t=length(vec2(length(s.xz*vec2(1.,1.06))-.80,s.y*.80-.10*sin(atan(s.x,s.z)*2.)))-.255*uSal;t=min(t,box(p-vec3(-.62,1.66,1.06),vec3(.27,.72*uSal,.085),.07));t+=.018*sin(p.y*26.+p.x*9.);r=mn(r,vec2(t,4.));}
  return r;}
float zvezda(vec2 p,float r){vec2 a=vec2(.809,-.588),b=vec2(-a.x,a.y);p.x=abs(p.x);p-=2.*max(dot(a,p),0.)*a;p-=2.*max(dot(b,p),0.)*b;p.x=abs(p.x);p.y-=r;vec2 e=.48*vec2(.588,.809)-vec2(0.,1.);float h=clamp(dot(p,e)/dot(e,e),0.,r);return length(p-e*h)*sign(p.y*e.x-p.x*e.y);}
vec3 nih(float i){return vec3(sin(uT*.5+i*2.1)*.22,0.,cos(uT*.43+i*1.7)*.22)*(1.+uVet*.3);}
vec2 vrtiljak(vec3 p){
  vec2 r=vec2(1e3,0.);float b=box(p-vec3(-3.1,13.2,1.5),vec3(2.9,2.6,1.),0.);if(b>.6)return vec2(b,10.);
  for(int i=0;i<4;i++){float f=float(i);vec3 c=(i==0?vec3(-4.75,13.3,1.5):i==1?vec3(-3.7,12.0,1.7):i==2?vec3(-2.45,13.0,1.3):vec3(-1.15,12.2,1.6))+nih(f);vec3 q=(p-c)*1.45;float a=sin(uT*.37+f*2.)*.35;q.xz=vec2(cos(a)*q.x-sin(a)*q.z,sin(a)*q.x+cos(a)*q.z);
    float k=i==0?max(length(q.xy)-.72,-(length(q.xy-vec2(.38,.16))-.60)):i==1?zvezda(q.xy,.72):i==2?sm(sm(length(q.xy-vec2(-.42,-.08))-.36,length(q.xy-vec2(.10,.12))-.50,.10),length(q.xy-vec2(.56,-.10))-.33,.10):length(q.xy)-.52;
    vec2 e=vec2(k,abs(q.z)-.10);r=mn(r,vec2(min(max(e.x,e.y),0.)+length(max(e,0.))-.10,20.+f).xy*vec2(.69,1.));
    r=mn(r,vec2(max(length((p-c).xz-vec2(0.))-.018,max(c.y+.28-p.y,p.y-16.)),11.));}
  return r;}
float zavesa(vec3 p){float x=abs(p.x),k=1.+.10*sin(uT*.6+p.x)*uVet;float rob=5.9+.9*smoothstep(2.,14.,p.y)*0.+1.1*cos(p.y*.16+.4);float z=p.z-1.55-.34*sin(x*4.6+.5*sin(p.y*.22))*k-.14*sin(x*10.3+1.);return max(max(abs(z)*.52-.03,rob-x),x-12.);}
vec2 soba(vec3 p){
  float o=max(abs(p.x)-SIR,abs(p.y-VIS*.5)-VIS*.5);vec2 r=vec2(max(p.z*1.-.0,-o),9.);if(p.z<-1.4)r.x=1e3;r.x=max(p.z,-o);r.x=max(r.x,-p.z-1.6);
  vec3 q=vec3(p.x,p.y-VIS*.5,p.z+.75);float f=max(max(abs(q.x)-SIR,abs(q.y)-VIS*.5),-max(abs(q.x)-SIR+.62,abs(q.y)-VIS*.5+.62));f=min(f,max(abs(q.x)-.40,abs(q.y)-VIS*.5));f=min(f,max(abs(q.y-3.4)-.24,abs(q.x)-SIR));f=length(max(vec2(f,abs(q.z)-.34),0.))+min(max(f,abs(q.z)-.34),0.)-.06;r=mn(r,vec2(f,5.));
  r=mn(r,vec2(box(p-vec3(0.,-.32,1.05),vec3(8.9,.42,2.15),.12),6.));
  vec3 z=p-vec3(6.05,8.2,-1.62);r=mn(r,vec2(box(z,vec3(.46,2.7,.10),.08),12.));
  vec3 k=p-KOL;float ka=-.24,kb=.20;k.xz=vec2(cos(ka)*k.x-sin(ka)*k.z,sin(ka)*k.x+cos(ka)*k.z);k.yz=vec2(cos(kb)*k.y-sin(kb)*k.z,sin(kb)*k.y+cos(kb)*k.z);r=mn(r,vec2(box(k,vec3(1.55,1.90,.26),.05),7.));
  vec3 m=vMed(p);float mb=length(m-vec3(0.,2.1,.4))-3.1;if(mb>.6)r=mn(r,vec2(mb,1.));else{vec2 e=medved(m);e.x*=.8;r=mn(r,e);}
  r=mn(r,vec2(zavesa(p)*.75,8.));vec2 v=vrtiljak(p);v.x*=.85;r=mn(r,v);
  if(uSn>.05){float s=box(p-vec3(0.,-.15,-2.6),vec3(8.6,.15+.75*uSn,1.2),.14)-.10*uSn*n3(p*vec3(1.1,1.,2.));r=mn(r,vec2(s*.8,13.));}
  return r;}
vec3 norS(vec3 p,float e){vec2 k=vec2(1.,-1.);return normalize(k.xyy*soba(p+k.xyy*e).x+k.yyx*soba(p+k.yyx*e).x+k.yxy*soba(p+k.yxy*e).x+k.xxx*soba(p+k.xxx*e).x);}
float senca(vec3 o,vec3 d,float mx,float k){float t=.08,r=1.;for(int i=0;i<26;i++){vec2 h=soba(o+d*t);if(h.y<8.5&&h.y>7.5)h.x=max(h.x,.25);r=min(r,k*h.x/t);t+=clamp(h.x,.09,1.1);if(r<.005||t>mx)break;}r=clamp(r,0.,1.);return r*r*(3.-2.*r);}
vec3 notri(vec3 ro,vec3 rd,float t,float m){
  vec3 p=ro+rd*t,n=norS(p,.0012*t+.003),al=vec3(.5);float sp=.05,gl=20.,krz=0.,skoz=0.;
  if(m<1.5){vec3 q=vMed(p);al=mix(vec3(.30,.155,.065),vec3(.52,.300,.140),n3(q*9.)*.5+.5*n3(q*26.));krz=1.;}
  else if(m<2.5){al=vec3(.80,.62,.42)*(.85+.3*n3(vMed(p)*24.));krz=.7;}
  else if(m<3.5){al=vec3(.025,.02,.02);sp=1.2;gl=60.;}
  else if(m<4.5){vec3 q=vMed(p);float s=step(.5,fract((abs(q.y-2.42)<.45&&length(q.xz)<1.3&&q.y>2.2?atan(q.x,q.z)*1.6:q.y*1.9)));al=mix(vec3(.62,.050,.045),vec3(.88,.84,.76),s*.85);krz=.5;}
  else if(m<5.5){al=vec3(.86,.85,.81)*(.93+.10*n2(vec2(p.x*7.,p.y*.7)));sp=.16;}
  else if(m<6.5){float l=n2(vec2(p.x*.55,p.z*6.))*.6+n2(vec2(p.x*1.4,p.z*22.))*.4;al=mix(vec3(.36,.205,.10),vec3(.60,.39,.21),l);sp=.22;gl=34.;}
  else if(m<7.5){vec3 k=p-KOL;float ka=-.24,kb=.20;k.xz=vec2(cos(ka)*k.x-sin(ka)*k.z,sin(ka)*k.x+cos(ka)*k.z);k.yz=vec2(cos(kb)*k.y-sin(kb)*k.z,sin(kb)*k.y+cos(kb)*k.z);al=vec3(.93,.91,.86);if(k.z>.2){vec3 x=texture2D(uK,vec2(k.x/3.1+.5,k.y/3.8+.5)).rgb;al=x*x;}else al*=.75+.25*step(.5,fract(k.z*16.));}
  else if(m<8.5){al=vec3(.93,.92,.89)*(.94+.06*step(.5,fract(p.y*3.)));skoz=.75;}
  else if(m<9.5){al=vec3(.70,.63,.52)*(.95+.08*fb(p.xy*1.5));}
  else if(m<11.5)al=vec3(.75,.70,.62);
  else if(m<12.5){vec3 z=p-vec3(6.05,8.2,-1.62);al=vec3(.94);float y=z.y/2.15,h=mix(-1.,1.,clamp((uTem+25.)/65.,0.,1.));float ce=abs(z.x);float tk=step(.13,ce)*step(ce,.32)*smoothstep(.10,.03,abs(fract((y*.5+.5)*13.)-.5)-.0*ce);al=mix(al,vec3(.25),tk*step(abs(y),1.)*.8);al=mix(al,vec3(.80,.03,.03),max(step(ce,.075)*step(y,h)*step(-1.1,y),smoothstep(.20,.17,length(z.xy-vec2(0.,-2.38)))));}
  else if(m<13.5)al=vec3(.88,.92,.98);
  else{al=m<20.5?vec3(1.,.86,.46):m<21.5?vec3(.95,.52,.40):m<22.5?vec3(.90,.93,.97):vec3(.98,.72,.22);al*=.9+.2*n3(p*22.);krz=.4;}
  float v=max(-dot(n,rd),0.),ao=clamp(soba(p+n*.35).x/.35,0.,1.)*.55+.45;
  float okno=m>11.5&&m<13.5?1.:smoothstep(-.35,.9,dot(n,normalize(vec3(-p.x*.10,(6.5-p.y)*.09,-1.))))*1.25/(1.+.018*max(p.z,0.)*max(p.z,0.))+.30;
  vec3 c=al*uAmb*okno*ao*1.05+al*dot(uAmb,vec3(.33))*vec3(.56,.47,.37)*(m>11.5&&m<13.5?.0:1.)*(.45+.55*max(dot(n,normalize(vec3(-.3,.45,.85))),0.))*ao;
  if(uSunC.r>.002&&uSun.y>.0){float nl=mix(max(dot(n,uSun),0.),1.,skoz*.45);if(nl>0.)c+=al*uSunC*nl*senca(p+n*.06,uSun,26.,9.)*1.15;}
  vec3 L=vec3(-13.,15.,17.)-p;float lr=dot(L,L);L=normalize(L);float ls=m>11.5&&m<13.5?.35:senca(p+n*.06,L,14.,7.);c+=al*vec3(1.25,.70,.34)*uLuc*(max(dot(n,L),0.)*ls*320./lr+.10)*(.65+.35*ao);
  c+=al*krz*pow(1.-v,2.6)*(uAmb*1.2+uSunC*.35*senca(p+n*.1,uSun,26.,6.)*step(.0,uSun.y)+uLuc*vec3(.30,.17,.08))*1.1;
  if(skoz>.0)c+=al*(uAmb*.42+uSunC*.10);
  vec3 r=reflect(rd,n);c+=sp*(uSunC*pow(max(dot(r,uSun),0.),gl)*.8+vec3(1.,.6,.3)*uLuc*pow(max(dot(r,L),0.),gl)*.8+uAmb*pow(1.-v,4.)*.8*step(r.z,0.));
  return c;}
void main(){
  vec2 u=(gl_FragCoord.xy*2.-uRes)/uRes.y;vec3 rd=normalize(uM*vec3(u*uFov,-1.)),ro=uEye,c;
  float t=.5,m=-1.;for(int i=0;i<110;i++){vec3 p=ro+rd*t;vec2 h=soba(p);if(h.x<.0011*t){m=h.y;break;}t+=h.x*.95;if(p.z<-4.2)break;}
  if(m>-.5&&m<11.5||m>19.)c=notri(ro,rd,t,m);
  else{
    // steklo: kaplje lomijo pogled, mraz raste iz kotov
    float tg=(-.75-ro.z)/rd.z;vec3 q=ro+rd*tg;vec3 d=rd;float ka=0.;
    if(uDez>.02)for(int i=0;i<2;i++){float f=float(i),s=1.9+f*2.3;vec2 k=q.xy*s;float st=floor(k.x);k.y+=uT*.16*h1(st+f*40.)*(1.-f)+h1(st*3.+f)*9.;vec2 g=floor(k);float r=h1(mod(g.x*13.+g.y*57.+f*400.,65000.));vec2 w=fract(k)-.5-.45*(vec2(h1(r*999.),h1(r*555.+7.))-.5);float R=.08+.16*h1(r*333.);w.y*=.82;float l=length(w);if(r<uDez*.85+.08&&l<R){d=normalize(rd-vec3(w/R*.40*l/R,0.));ka=pow(max(0.,1.-length(w-vec2(-R*.35,R*.35))/(R*.35)),2.);}}
    if(m>11.5&&m<13.5)c=notri(ro,rd,t,m);else c=zunaj(ro,d);
    c+=ka*(uAmb*.7+uSunC*.3+uLuc*vec3(.35,.2,.1));
    vec2 e=vec2(SIR-.62-abs(q.x),min(q.y-.62,VIS-.62-q.y));vec2 pan=vec2(min(abs(q.x)-.4,SIR-.62-abs(q.x)),q.y>10.9?min(q.y-11.14,VIS-.62-q.y):min(q.y-.62,10.66-q.y));
    float rob=min(pan.x,pan.y),kot=exp(-pan.x*.8)+exp(-pan.y*.55),led=0.;{vec2 z=q.xy*1.3+1.6*vec2(n2(q.xy*1.7),n2(q.xy*1.7+9.));float a1=1.-abs(n2(z*2.1)-.5)*2.,a2=1.-abs(n2(z*5.3+3.)-.5)*2.,a3=1.-abs(n2(z*12.+5.)-.5)*2.;led=a1*a1*.40+a2*a2*a2*.35+a3*a3*.25;}float f=smoothstep(.62,1.05,kot*uMraz*1.05+led*.62)*uMraz;c=mix(c,(uAmb*1.05+uSunC*.22+uLuc*vec3(.20,.13,.08))*(.65+.6*led),f*.86);
    c+=(uLuc*vec3(.020,.012,.006)+uAmb*.010)*smoothstep(0.,2.5,rob);}
  c=max(c,0.)*1.12;c=c*(1.+c*.10)/(1.+c*.42);c=pow(c*1.10,vec3(1./2.05));c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.10);
  vec2 w=gl_FragCoord.xy/uRes-.5;c*=1.-.45*dot(w,w);c+=(texture2D(uN,gl_FragCoord.xy/256.).x-.5)/180.;gl_FragColor=vec4(c,1.);}`;
  var U = 'uRes uEye uSun uSunC uAmb uLun uM uFov uObl uEl uT uSn uDez uSnezi uVet uMraz uZel uJes uFaza uNoc uTem uSal uLuc uN uK'.split(' ');
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function smer(az, v) { var d = (az - 180) * Math.PI / 180, e = v * Math.PI / 180; return [Math.sin(d) * Math.cos(e), Math.sin(e), -Math.cos(d) * Math.cos(e)]; }
  function mes(a, b, f) { return a.map(function (v, i) { return v + (b[i] - v) * f; }); }

  function Prizor(platno) {
    var gl = platno.getContext('webgl', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('WebGL');
    function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }
    var p = gl.createProgram(), v = sh(gl.VERTEX_SHADER, VS), f = sh(gl.FRAGMENT_SHADER, FS); gl.attachShader(p, v); gl.attachShader(p, f); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); this.gl = gl; this.platno = platno; this.p = p; this.f = f; this.vz = gl.getExtension('KHR_parallel_shader_compile');
  }
  Prizor.prototype.nared = function () { return !!this.L || !this.vz || this.gl.getProgramParameter(this.p, this.vz.COMPLETION_STATUS_KHR); };   // vprašanje ne ustavi strani
  function tekstura(gl, enota, ovij) {
    gl.activeTexture(gl.TEXTURE0 + enota); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    [[gl.TEXTURE_WRAP_S, ovij], [gl.TEXTURE_WRAP_T, ovij], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q[0], q[1]); });
  }
  Prizor.prototype.pripravi = function () {
    var gl = this.gl, p = this.p; if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getShaderInfoLog(this.f) || gl.getProgramInfoLog(p) || 'shader');
    gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    var L = {}; U.forEach(function (n) { L[n] = gl.getUniformLocation(p, n); });
    // šum: v kanalu y je isti šum, zamaknjen za eno plast (dvokanalni trik za 3D-šum iz ene teksture)
    var N = 256, r = new Uint8Array(N * N), d = new Uint8Array(N * N * 4), s = 20270127;
    for (var i = 0; i < N * N; i++) { s = (s + 0x6D2B79F5) | 0; var z = Math.imul(s ^ (s >>> 15), 1 | s); z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z; r[i] = (z ^ (z >>> 14)) & 255; }
    for (var y = 0; y < N; y++) for (var x = 0; x < N; x++) { var k = (y * N + x) * 4; d[k] = r[y * N + x]; d[k + 1] = r[((y - 17 + N) % N) * N + (x - 37 + N) % N]; d[k + 3] = 255; }
    tekstura(gl, 0, gl.REPEAT); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
    tekstura(gl, 1, gl.CLAMP_TO_EDGE); this.kc = document.createElement('canvas'); this.kc.width = 420; this.kc.height = 512; this.kn = null; this.L = L;
  };
  /* list trgalnega koledarja: k = {mesec, dan, leto, dvt, rdec (nedelja)} */
  Prizor.prototype.koledar = function (k) {
    var n = JSON.stringify(k); if (n === this.kn) return; this.kn = n;
    var c = this.kc.getContext('2d'), W = 420, H = 512, F = '"Bricolage Grotesque","Space Grotesk",Inter,system-ui,sans-serif', b = k.rdec ? '#b3261e' : '#1d1a17';
    c.fillStyle = '#f8f4ea'; c.fillRect(0, 0, W, H); c.fillStyle = '#b3261e'; c.fillRect(0, 0, W, 104); c.textAlign = 'center'; c.fillStyle = '#fff'; c.textBaseline = 'middle';
    c.font = '700 50px ' + F; c.fillText(k.mesec, W / 2, 56, W - 30); c.fillStyle = b; c.font = '800 250px ' + F; c.fillText(k.dan, W / 2, 252, W - 40); c.font = '600 42px ' + F; c.fillText(k.dvt, W / 2, 396, W - 30); c.fillStyle = '#1d1a17'; c.font = '700 54px ' + F; c.fillText(k.leto, W / 2, 458, W - 30);
    var gl = this.gl; gl.activeTexture(gl.TEXTURE1); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.kc); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  };
  /* o: {sonce:{v,az}, luna:{v,az,faza 0–1 (0,5 polna)}, dni 0–1, obl 0–1, sneg 0–1 (odeja), dez 0–1, snezi 0–1, veter 0–1, mraz 0–1 (ledene rože), zel 0–1, jes 0–1, tem °C, sal 0–1, kol, t, kam:{x,y,z,cx,cy,fov}, w, h} */
  Prizor.prototype.render = function (o) {
    if (!this.L) this.pripravi();
    var gl = this.gl, L = this.L, c = this.platno, w = Math.round(o.w), h = Math.round(o.h); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, w, h); if (o.kol) this.koledar(o.kol);
    var k = o.kam, oko = [k.x, k.y, k.z], n = [k.x - k.cx, k.y - k.cy, k.z], l = Math.hypot(n[0], n[1], n[2]); n = n.map(function (v) { return v / l; });
    l = Math.hypot(n[2], n[0]); var r = [n[2] / l, 0, -n[0] / l], u = [n[1] * r[2] - n[2] * r[1], n[2] * r[0] - n[0] * r[2], n[0] * r[1] - n[1] * r[0]];
    var e = o.sonce.v, dan = ss(-7, 9, e), T = ss(0, 24, e), moc = o.dni * 2.35 * ss(-.6, 5, e), kf = .5 - .5 * Math.cos(o.luna.faza * 2 * Math.PI), noc = 1 - ss(-12, -3, e), lj = noc * ss(0, 15, o.luna.v) * kf * (1 - .8 * o.obl);
    var am = mes(mes([.46, .60, .86], [.60, .64, .71], o.obl), [.62, .50, .52], ss(-8, 0, e) * (1 - ss(3, 14, e)) * (1 - o.obl) * .7).map(function (v, i) { return v * (.012 + .95 * Math.pow(dan, 1.4) * (1 - .30 * Math.max(o.dez, o.snezi * .4))) + [.030, .040, .068][i] * noc * (.45 + 1.5 * o.sneg) + [.05, .065, .10][i] * lj * (1 + o.sneg); });
    var v3 = function (n, v) { gl.uniform3f(L[n], v[0], v[1], v[2]); }, f1 = function (n, v) { gl.uniform1f(L[n], v); };
    gl.uniform2f(L.uRes, w, h); v3('uEye', oko); gl.uniformMatrix3fv(L.uM, false, [r[0], r[1], r[2], u[0], u[1], u[2], n[0], n[1], n[2]]); f1('uFov', Math.tan(k.fov * Math.PI / 360));
    v3('uSun', smer(o.sonce.az, e)); v3('uSunC', [moc, moc * (.62 + .31 * T), moc * (.30 + .54 * T)]); v3('uAmb', am); v3('uLun', smer(o.luna.az, o.luna.v)); f1('uFaza', o.luna.faza); f1('uNoc', noc); f1('uLuc', 1 - ss(-5, 4, e));
    f1('uObl', o.obl); f1('uEl', e); f1('uT', o.t || 0); f1('uSn', o.sneg); f1('uDez', o.dez); f1('uSnezi', o.snezi); f1('uVet', o.veter); f1('uMraz', o.mraz); f1('uZel', o.zel); f1('uJes', o.jes); f1('uTem', o.tem); f1('uSal', o.sal); gl.uniform1i(L.uN, 0); gl.uniform1i(L.uK, 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  g.RojstniPrizor = { Prizor: Prizor, ss: ss };
})(typeof window !== 'undefined' ? window : globalThis);
