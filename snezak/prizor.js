/* /snezak/ -- prizor: snežak, ki se tali (WebGL 1, žarki skozi razdaljna polja, brez knjižnic). Čista funkcija stanja: isto rišejo stran, slika za deljenje in video.
   Osi: x desno, y gor, z proti gledalcu; pogled naravnost gleda proti azimutu 250° (zimski zahod sonca je v kadru). */
(function (g) {
  'use strict';
  var VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  var FS = `precision highp float;
uniform vec2 uRes;uniform vec3 uEye,uSun,uSunC,uR,uR0,uCov,uLuc;uniform mat3 uM;uniform float uFov,uObl,uEl,uT,uS,uPot;uniform vec3 uC0,uC1,uC2,uHat,uHatU,uNos,uNosD,uSal,uSalU,uRL,uRLd,uRR,uRRd,uMet,uMetD;uniform vec3 uOg[10];uniform sampler2D uN;
float n3(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);vec2 q=(p.xy+vec2(37.,17.)*p.z)+f.xy;vec2 r=texture2D(uN,(q+.5)/256.).yx;return mix(r.x,r.y,f.z);}
float n2(vec2 x){vec2 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);return texture2D(uN,(p+f+.5)/256.).x;}
float h1(float n){return texture2D(uN,(vec2(mod(n,256.),floor(n/256.))+.5)/256.).x;}
float fb(vec2 p){return n2(p)*.5+n2(p*2.03+7.)*.25+n2(p*4.1+3.)*.125+n2(p*8.3+1.)*.0625;}
float sm(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float cap(vec3 p,vec3 a,vec3 b,float r0,float r1){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*h)-mix(r0,r1,h);}
float telo(vec3 p){
  float s=uR0.x,w=1.-uCov.y,d=1e3;
  if(uR.x>0.){vec3 q=p-uC0;q.y*=1.+.10*w;d=length(q)-uR.x;}
  if(uR.y>0.)d=sm(d,length(p-uC1)-uR.y,.09*s);
  if(uR.z>0.)d=sm(d,length(p-uC2)-uR.z,.07*s);
  if(d<.3*s){vec3 q=p/s;d+=s*((n3(q*4.2)-.5)*(.075+.10*w)+(n3(q*11.)-.5)*.026+(n3(q*31.)-.5)*.010+(n3(vec3(q.x*14.,q.y*3.,q.z*14.))-.5)*.05*w);}
  float t=p.y-uCov.x*.05*s;
  if(uR.x>0.)d=sm(d,t+.02*s,.20*s*(.35+.65*uCov.x)+.10*s*w);
  return d;}
vec3 osi(vec3 p,vec3 u){vec3 z=normalize(vec3(0.,0.,1.)-u*u.z),x=cross(u,z);return vec3(dot(p,x),dot(p,u),dot(p,z));}
vec2 mn(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec2 stvari(vec3 p){
  float s=uR0.x,h=uR0.z;vec2 d=vec2(1e3,0.);
  vec3 q=osi(p-uHat,uHatU);float b=length(q)-1.35*h;
  if(b>.25*s)d=vec2(b,4.);else{
    float r=length(q.xz),R=.80*h+.05*q.y*0.,H=.52*h;vec2 e=abs(vec2(r,q.y))-vec2(R,H);
    float k=min(max(e.x,e.y),0.)+length(max(e,0.))-.05*h;
    k=max(k,-max(r-(R-.0*h),-(H-.10*h)+0.-(-q.y-H*0.)*1.)*0.-1e3);
    float ro=length(vec2(r-R-.05*h,q.y+H))-.055*h;k=min(k,ro);
    vec3 y=vec3(abs(q.x)-R-.10*h,q.y+.10*h,q.z);float u=length(vec2(length(y.xz*vec2(1.,.62))-.15*h,y.y))-.042*h;k=min(k,u);
    d=vec2(k,4.);}
  float cn=cap(p,uNos,uNos+uNosD*.98*h,.155*h,.028*h);if(cn<.05*s)cn+=.010*h*sin(dot(p-uNos,uNosD)/h*46.);d=mn(d,vec2(cn,2.));
  float o=1e3;for(int i=0;i<10;i++)o=min(o,length((p-uOg[i])*vec3(1.,1.12,1.))-(i<2?.115:i<7?.068:.10)*h);d=mn(d,vec2(o*.9,1.));
  q=osi(p-uSal,uSalU);float a=length(q)-uSal.x*0.-1.95*h;
  if(a>.3*s)d=mn(d,vec2(a,3.));else{
    float w=.92*h*uPot;vec2 e=vec2(length(q.xz)-w,q.y);float k=length(max(abs(e)-vec2(.035,.13)*h,0.))-.085*h;
    vec3 t=q-vec3(.40*h,-.66*h,0.);t.xy=vec2(t.x*.98-t.y*.16,t.y*.98+t.x*.16);
    float ob=uR.y>.75*h?length(p-uC1)-uR.y-.055*h:q.z-w-.08*h;
    k=sm(k,length(max(vec3(abs(t.x)-.20*h,abs(t.y)-.70*h,max(abs(ob)-.02*h,-q.z)),0.))-.045*h,.06*h);
    k+=.012*h*sin(atan(q.x,q.z)*44.+q.y/h*8.)*.4;d=mn(d,vec2(k*.8,3.));}
  vec3 e0=uRL+uRLd*1.75*uR0.y,e1=uRR+uRRd*1.75*uR0.y,c=uRL+uRLd*uR0.y,c1=uRR+uRRd*uR0.y;
  float v=min(cap(p,uRL,e0,.030*s,.014*s),cap(p,uRR,e1,.030*s,.014*s));
  vec3 u1=vec3(-.55,.62,.25),u2=vec3(.45,.66,-.2);
  v=min(v,min(cap(p,c,c+(uRLd*.7+u1*.6)*.55*uR0.y,.018*s,.008*s),cap(p,c+uRLd*.35*uR0.y,c+uRLd*.35*uR0.y+(uRLd*.8+vec3(0.,-.7,.2))*.4*uR0.y,.015*s,.007*s)));
  v=min(v,min(cap(p,c1,c1+(uRRd*.7+u2*.6)*.55*uR0.y,.018*s,.008*s),cap(p,c1+uRRd*.35*uR0.y,c1+uRRd*.35*uR0.y+(uRRd*.8+vec3(0.,-.7,.1))*.4*uR0.y,.015*s,.007*s)));
  if(v<.06*s)v+=.004*s*sin(p.x*170./s*.4+p.y*90./s);
  d=mn(d,vec2(v*.92,5.));
  vec3 mt=uMet+uMetD*1.55*s;float st=cap(p,uMet-uMetD*1.75*s,mt,.030*s,.028*s);
  vec3 q2=osi(p-mt,uMetD);float hh=q2.y/s,wd=mix(.07,.27,smoothstep(-.05,.85,hh))*s;
  vec2 ee=vec2(length(q2.xz*vec2(1.,1.7))-wd,abs(q2.y-.40*s)-.42*s);float me=min(max(ee.x,ee.y),0.)+length(max(ee,0.))-.02*s;
  if(me<.08*s)me+=.020*s*(texture2D(uN,vec2(atan(q2.x,q2.z*1.7)*.35,.3)).x-.5)+.006*s*sin(q2.x/s*160.);
  d=mn(d,vec2(st,5.));d=mn(d,vec2(me*.7,6.));
  return d;}
vec2 mapa(vec3 p){return mn(vec2(telo(p),0.),stvari(p));}
vec3 nor(vec3 p,float e){vec2 k=vec2(1.,-1.);return normalize(k.xyy*mapa(p+k.xyy*e).x+k.yyx*mapa(p+k.yyx*e).x+k.yxy*mapa(p+k.yxy*e).x+k.xxx*mapa(p+k.xxx*e).x);}
vec2 krog(vec3 o,vec3 d,vec3 c,float r){vec3 q=o-c;float b=dot(q,d),h=b*b-dot(q,q)+r*r;if(h<0.)return vec2(1.,-1.);h=sqrt(h);return vec2(-b-h,-b+h);}
float senca(vec3 o,vec3 d,float k){
  float s=uR0.x,H=(uR0.x+uR0.y+uR0.z)*2.;vec2 b=krog(o,d,vec3(0.,H*.42,0.),H*.78);if(b.y<0.)return 1.;
  float t=max(b.x,.03*s),r=1.;for(int i=0;i<26;i++){float h=mapa(o+d*t).x;r=min(r,k*h/t);t+=clamp(h,.035*s,.45*s);if(r<.004||t>b.y)break;}
  r=clamp(r,0.,1.);return r*r*(3.-2.*r);}
float gS=1.;
vec3 nebo(vec3 d){
  float e=uEl,dan=smoothstep(-7.,9.,e),zar=smoothstep(-9.,0.,e)*(1.-smoothstep(2.,11.,e)),y=max(d.y,0.);
  vec3 zen=mix(vec3(.012,.022,.060),vec3(.13,.33,.74),dan),hor=mix(vec3(.040,.065,.135),vec3(.62,.78,.92),dan);
  float az=dot(normalize(d.xz+1e-4),normalize(uSun.xz+1e-4))*.5+.5;
  hor=mix(hor,mix(vec3(.58,.34,.42),vec3(1.35,.60,.20),pow(az,3.)),zar*.96);zen=mix(zen,vec3(.17,.20,.42),zar*.55);
  vec3 c=mix(hor,zen,pow(clamp(y*1.9,0.,1.),.62));
  float m=max(dot(d,uSun),0.);c+=(1.-uObl*.95)*smoothstep(-6.,2.,e)*(vec3(1.,.62,.30)*pow(m,18.)*.40+gS*(vec3(1.,.85,.6)*pow(m,220.)*.9+vec3(1.,.95,.85)*smoothstep(.99955,.9998,m)*6.));
  vec2 q=d.xz/(d.y+.22)*vec2(1.5,1.9)+vec2(uT*.05,uT*.02);float f=fb(q)+.30*fb(q*3.1+5.)*.6,ob=smoothstep(.70-uObl*.62,.98-uObl*.50,f+.12);
  vec3 oc=mix(vec3(.055,.070,.115),mix(vec3(.86,.90,.96),vec3(.60,.65,.72),smoothstep(.45,1.,uObl)),dan);
  oc=mix(oc,mix(vec3(.55,.36,.42),vec3(1.05,.55,.36),az),zar*(1.-uObl*.75)*.85);oc*=.82+.36*fb(q*2.+1.);
  float zv=(1.-dan)*(1.-ob);if(zv>.02){vec2 z=vec2(atan(d.x,-d.z)*60.,d.y*70.);vec2 i=floor(z);float r=texture2D(uN,(i+.5)/256.).x;vec2 k=fract(z)-.5-.6*(vec2(r,texture2D(uN,(i+9.5)/256.).x)-.5);c+=zv*step(.80,r)*vec3(.9,.95,1.)*smoothstep(.11,.0,length(k))*(r-.72)*3.4*smoothstep(0.,.25,y);}
  return mix(c,oc,ob*smoothstep(-.02,.10,d.y+.02));}
float drevo(float x,float y,float g,float v,float z){float i=floor(x*g),f=fract(x*g)-.5,b=h1(i+z);v*=.45+.75*b;f-=(h1(i+z+60.)-.5)*.35;float k=y/max(v,.001);if(k>1.||k<0.||v<.05)return 0.;float t=1.-fract(k*5.+b),w=(1.-k)*(.30+.16*t);return abs(f)<w?.02+.5*abs(f)/w+.48*(1.-abs(t-.45)*1.6):0.;}
float greben(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*(1.-abs(n2(p)*2.-1.));p=p*2.07+vec2(3.7,1.9);a*=.5;}return s;}
float vrh(float a){return 1.6+5.4*pow(greben(vec2(a*.052+2.3,1.7)),1.7);}
float pob(vec2 q){return greben(vec2(q.x*.115+q.y*.035,q.y*.085+3.));}
vec4 hribi(vec3 d,vec3 c){
  float a=atan(d.x,-d.z)*57.2958,e=d.y*57.2958,dan=smoothstep(-7.,9.,uEl),zar=smoothstep(-9.,0.,uEl)*(1.-smoothstep(3.,14.,uEl));float al=0.;vec3 o=c;
  vec3 amb=mix(vec3(.030,.045,.095),vec3(.42,.52,.68),dan)*(1.-.25*uObl);
  float s=max(dot(normalize(uSun.xz+1e-4),vec2(.35,-.3)),0.);
  // zasneženi vrhovi daleč zadaj
  float h=vrh(a);
  if(e<h){float D=.22,gx=pob(vec2(a+D,e))-pob(vec2(a-D,e)),gy=pob(vec2(a,e+D))-pob(vec2(a,e-D));vec3 n=normalize(vec3(-gx*2.6,.55-gy*1.2,1.));vec3 S=normalize(vec3(uSun.x,max(uSun.y,.06)+.12,-uSun.z*.35+.42));
    float osv=smoothstep(.05,.85,dot(n,S)),sk=smoothstep(.50,.66,pob(vec2(a*1.9+4.,e*1.1))+.10*n2(vec2(a*7.,e*5.))+.05*(h-e)-.02*e);vec3 k=mix(vec3(.95,.97,1.),vec3(.27,.30,.37),sk*.85);
    vec3 l=amb*vec3(.86,.96,1.16)+uSunC*osv*1.05+vec3(.95,.30,.22)*zar*(1.-uObl)*osv*.75*smoothstep(1.5,h,e);o=mix(k*l,c,.26+.45*uObl+.22*smoothstep(4.,.5,e));al=1.;}
  // gozdnat hrib: vrste smrek ena pred drugo
  float h2=1.5+3.1*n2(vec2(a*.045+9.,3.))+.4*n2(vec2(a*.4,6.));
  for(int i=0;i<6;i++){float q=float(i),bz=h2*(1.-q*.17),g=2.5-q*.17;float m=max(drevo(a+q*3.7,e-bz+.25,g,.62+q*.07,q*37.),drevo(a+q*5.1+.2,e-bz+.25,g*1.18,.50+q*.06,q*53.+9.));if(e<bz-.05)m=max(m,.35+.45*n2(vec2(a*2.6+q*9.,e*2.2)));
    if(m>0.){float z=h1(floor((a+q*3.7)*g)+q*91.),sn=smoothstep(.52,.92,m+.30*(n2(vec2(a*5.,e*4.+q*5.))-.5)+.10*z)*uCov.x;vec3 k=mix(vec3(.036,.062,.058)*(.7+.7*z)*(1.+.12*q),vec3(.60,.68,.79),sn*.75);o=mix(k*(amb*1.5+uSunC*(.22+.30*z)),c,(.34-.035*q)+.25*uObl);}}
  // cerkev in hiše na griču
  float ax=a-10.5,hg=1.25+1.1*exp(-ax*ax*.018);
  float z=min(max(abs(ax)-.26,e-hg-1.25),1e3);z=min(z,max(abs(ax)-.30*(1.-clamp((e-hg-1.25)/1.3,0.,1.)),abs(e-hg-1.85)-.65));z=min(z,max(abs(ax-.85)-.62,e-hg-.62));z=min(z,max(abs(ax-.85)-.70*(1.-clamp((e-hg-.58)/.55,0.,1.)),abs(e-hg-.85)-.28));
  if(z<0.&&e<hg+3.2){bool st=e>hg+1.25||(ax>.24&&e>hg+.60);vec3 k=st?mix(vec3(.30,.13,.10),vec3(.86,.9,.96),uCov.x*.75):vec3(.80,.76,.68);o=mix(k*(amb*1.1+uSunC*.7*(ax<.1?1.:.6)),c,.10+.15*uObl);
    float ok=step(abs(abs(ax-.85)-.28),.06)*step(abs(e-hg-.32),.13)+step(abs(ax),.05)*step(abs(e-hg-.95),.12);o=mix(o,vec3(1.5,.86,.34),ok*(1.-dan)*.95);}
  for(int i=0;i<4;i++){float q=float(i),x=a-(-15.+q*3.1+q*q*.9+(q>2.?19.:0.)),g=1.05+.25*h1(q+51.);float b=max(abs(x)-.55,e-g-.46),r=max(abs(x)-.70*(1.-clamp((e-g-.42)/.52,0.,1.)),abs(e-g-.68)-.27);
    if(min(b,r)<0.){vec3 k=r<b||e>g+.46?mix(vec3(.32,.14,.11),vec3(.86,.9,.96),uCov.x*.75):vec3(.72,.66,.58);o=mix(k*(amb*1.1+uSunC*.6),c,.12+.15*uObl);float ok=step(abs(abs(x)-.25),.085)*step(abs(e-g-.22),.085);o=mix(o,vec3(1.6,.92,.38),ok*(1.-dan)*.95);}}
  float t3=hg*.92+.12*n2(vec2(a*1.4,2.));if(e<t3){vec3 k=mix(vec3(.20,.22,.12),vec3(.86,.90,.97),smoothstep(.30,.55,uCov.x*1.1-.35*(n2(vec2(a*2.,e*7.))-.2)));o=mix(k*(amb*1.05+uSunC*.42),c,.10+.12*uObl);}
  for(int i=0;i<2;i++){float q=float(i),gg=smoothstep(.42,.60,n2(vec2(a*.10+5.+q*9.,7.)));float m=max(drevo(a+q*11.,e-.60,.62+.12*q,2.5*gg,q*71.+200.),drevo(a+q*7.+.9,e-.60,.95,1.7*gg,q*31.+330.));
    if(m>0.){float z=h1(floor((a+q*11.)*.62)+q*71.),sn=smoothstep(.55,.88,m+.34*(n2(vec2(a*4.,e*5.))-.5))*uCov.x;o=mix(mix(vec3(.030,.055,.048)*(.8+.5*z),vec3(.70,.77,.86),sn*.8)*(amb*1.35+uSunC*.42),c,.05+.12*uObl);}}
  return vec4(o,al);}
vec3 ozadje(vec3 d){vec3 c=nebo(d);if(d.y<.42){gS=0.;vec4 q=hribi(d,nebo(normalize(vec3(d.x,max(d.y,.03),d.z)))*.92);gS=1.;c=mix(c,q.rgb,q.a);}return c;}
vec3 ambient(vec3 n){float dan=smoothstep(-7.,9.,uEl),zar=smoothstep(-9.,0.,uEl)*(1.-smoothstep(3.,14.,uEl));
  vec3 up=mix(vec3(.050,.075,.150),mix(vec3(.40,.54,.80),vec3(.60,.65,.72),uObl),dan)+vec3(.13,.07,.09)*zar*(1.-uObl);vec3 dn=mix(vec3(.045,.060,.10),mix(vec3(.30,.27,.20),vec3(.60,.66,.76),uCov.x),dan);return mix(dn,up,n.y*.5+.5);}
vec3 bisere(vec3 p,vec3 n,vec3 v){float r=n3(p*210./uS);float q=n3(p*97./uS+11.);return vec3(smoothstep(.80,.93,r)*smoothstep(.5,.8,q))*pow(max(dot(n,normalize(uSun+v)),0.),2.)*uSunC;}
void main(){
  vec2 u=(gl_FragCoord.xy*2.-uRes)/uRes.y;vec3 rd=normalize(uM*vec3(u*uFov,-1.)),ro=uEye;
  float s=uR0.x,H=(uR0.x+uR0.y+uR0.z)*2.;vec3 col;
  float yt=uCov.x*.05*s,tp=rd.y<-.002?(yt-ro.y)/rd.y:1e4;vec2 b=krog(ro,rd,vec3(0.,H*.36,0.),H*.80);
  float t=max(b.x,.02),m=-1.;
  if(b.y>0.&&b.x<tp){float tm=min(b.y,tp);for(int i=0;i<92;i++){vec2 h=mapa(ro+rd*t);if(h.x<.0011*t){m=h.y;break;}t+=h.x*.86;if(t>tm)break;}}
  vec3 L=uSun;
  if(m>-.5){
    vec3 p=ro+rd*t,n=nor(p,.0016*s+.0007*t),v=-rd;float gb=m<.5?1.-smoothstep(.0,.07*s,p.y-yt):0.;bool gr=gb>0.;
    float nl=dot(n,L),sh=nl>-.25?senca(p+n*.012*s,L,13.):0.,ao=1.;{float a=0.,k=1.;for(int i=1;i<5;i++){float h=float(i)*.055*s;a+=(h-mapa(p+n*h).x)*k;k*=.62;}ao=clamp(1.-1.9*a/s*1.6,0.,1.);}
    vec3 al=vec3(.93,.95,.98);float sp=0.,gl=30.;
    float gk=0.;
    if(m<.5){float k=n3(p*7./s);al*=.95+.07*k;if(gr){float ko=smoothstep(-.10,.16,uCov.x*1.25-.10-fb(p.xz/uS*1.9)*1.05+smoothstep(uR0.x*1.7,uR0.x*.8,length(p.xz))*.7*step(.001,uR.x));gk=(1.-ko)*gb;}
      al=mix(al,vec3(.72,.80,.88),.35*(1.-uCov.y)*smoothstep(.35,.8,n3(p*vec3(9.,3.,9.)/s)));}
    else if(m<1.5){al=vec3(.028,.027,.030);sp=.5;}
    else if(m<2.5){float k=dot(p-uNos,uNosD)/uR0.z;al=mix(vec3(.86,.27,.035),vec3(.93,.40,.07),n3(p*vec3(30.)/s))*(1.-.35*smoothstep(.93,1.,sin(k*46.)));sp=.25;}
    else if(m<3.5){vec3 q=osi(p-uSal,uSalU);float w=abs(q.y)<.24*uR0.z&&length(q.xz)<1.12*uR0.z*max(uPot,.6)?atan(q.x,q.z)*4.2:q.y/uR0.z*8.5;al=mix(vec3(.92,.60,.06),vec3(.055,.12,.34),step(.10,sin(w)));al*=.78+.40*n3(p*60./s);if(abs(n.y)>.92&&q.y<-1.1*uR0.z)al=vec3(.92,.60,.06);}
    else if(m<4.5){vec3 q=osi(p-uHat,uHatU)/uR0.z;float a=atan(q.x,q.z);vec2 g=vec2(a*11./3.14159,q.y*4.6+.35);g.x+=.5*mod(floor(g.y),2.);vec2 f=fract(g)-.5;al=mix(vec3(.66,.022,.028),vec3(.95,.93,.90),smoothstep(.27,.23,length(f*vec2(.95,1.)))*step(length(q.xz),.93)*step(-.50,q.y)*step(q.y,.52));if(q.y<-.47&&length(q.xz)<.95&&q.y>-.62)al=vec3(.04,.045,.06);if(length(q.xz)>.94)al=vec3(.045,.05,.065);sp=1.2;gl=90.;}
    else if(m<5.5)al=mix(vec3(.13,.078,.045),vec3(.27,.17,.10),n3(p*vec3(40.,14.,40.)/s));
    else al=mix(vec3(.42,.28,.12),vec3(.68,.49,.24),n3(p*vec3(60.,8.,60.)/s));
    vec3 lu=uLuc*max(dot(n,normalize(vec3(.75,.42,.62))),0.)*(m<.5?.95:1.);
    if(m<.5){float wr=clamp((nl+.28)/1.28,0.,1.);vec3 ss=mix(vec3(.36,.56,.95),vec3(1.),smoothstep(.0,.55,wr*mix(.6,1.,sh)));
      col=al*(uSunC*(wr*mix(sh,1.,.06))*ss*1.02+ambient(n)*(.50+.50*ao)*mix(vec3(.74,.88,1.12),vec3(1.),ao)+lu);
      col+=pow(1.-max(dot(n,v),0.),3.)*ambient(vec3(0.,1.,0.))*.22*ao;col+=bisere(p,n,v)*sh*2.2*uCov.y;
      float mk=(1.-uCov.y);col+=mk*uSunC*sh*pow(max(dot(n,normalize(L+v)),0.),40.)*.35;
      if(gk>0.){vec3 tr=mix(vec3(.105,.115,.045),vec3(.24,.21,.10),fb(p.xz/uS*9.))*(.75+.6*n2(p.xz/uS*60.));col=mix(col,tr*(uSunC*max(L.y+.12,0.)*1.5*sh+ambient(vec3(0.,1.,0.))*(.35+.65*ao)+uLuc*.4),gk);}
    }else{float di=max(nl,0.)*sh;col=al*(uSunC*di*.80+ambient(n)*ao*.9+lu);vec3 r=reflect(rd,n);col+=sp*(uSunC*sh*pow(max(dot(r,L),0.),gl)*.5+uLuc*pow(max(dot(r,normalize(vec3(.75,.42,.62))),0.),gl)*.6);if(sp>1.){float fr=.05+.6*pow(1.-max(dot(n,v),0.),4.);col+=fr*nebo(normalize(vec3(r.x,abs(r.y)+.05,r.z)))*ao*.8;}}
  }else if(tp<1e3){
    vec3 p=ro+rd*tp;p.y=yt;float dl=tp,fd=exp(-dl*.018/uS);vec2 q=p.xz/uS;
    vec2 e=vec2(.03,0.);float a=n2(q*1.3)*.05+n2(q*5.)*.012+n2(q*19.)*.0035;vec3 n=normalize(vec3(a-n2((q+e)*1.3)*.05-n2((q+e)*5.)*.012-n2((q+e)*19.)*.0035,.03,a-n2((q+e.yx)*1.3)*.05-n2((q+e.yx)*5.)*.012-n2((q+e.yx)*19.)*.0035));n=normalize(mix(vec3(0.,1.,0.),n,fd));
    float r=length(p.xz),ko=smoothstep(-.10,.16,uCov.x*1.25-.10-fb(q*1.9)*1.05+smoothstep(uR0.x*1.7,uR0.x*.8,r)*.7*step(.001,uR.x));
    float sh=senca(p+vec3(0.,.01*s,0.),L,11.),ao=mix(1.,smoothstep(.2,1.5,r/s),.35*step(.001,uR.x)),nl=max(dot(n,L)+.05,0.);
    vec3 tr=mix(vec3(.105,.115,.045),vec3(.24,.21,.10),fb(q*9.))*(.75+.6*n2(q*60.));
    vec3 al=mix(tr,vec3(.93,.95,.985),ko);col=al*(uSunC*nl*(sh*.98+.02)*mix(1.5,1.12,ko)+ambient(n)*ao*mix(.95,.92,ko)+uLuc*(.35+.5*max(dot(n,normalize(vec3(.75,.42,.62))),0.))*exp(-r*.10/uS));
    col+=bisere(vec3(p.x,0.,p.z),n,-rd)*sh*ko*fd*1.6;
    float mp=uCov.z*(1.+.45*(n2(q*3.+3.)-.5)+.5*(n2(q*1.1+8.)-.5)),lu=smoothstep(mp,mp*.80-.02,r)*step(.01,uCov.z)*(1.-ko*.75);
    if(lu>0.){vec3 rf=reflect(rd,normalize(vec3((n2(q*7.+uT)-.5)*.05,1.,(n2(q*7.+4.+uT)-.5)*.05)));float fr=.10+.9*pow(1.-max(-rd.y,0.),4.);vec3 od=ozadje(rf);vec2 bb=krog(p,rf,vec3(0.,H*.36,0.),H*.80);
      if(bb.y>0.){float tt=max(bb.x,.05*s);for(int i=0;i<34;i++){vec2 h=mapa(p+rf*tt);if(h.x<.006*s){vec3 w=p+rf*tt;od=h.y<.5?vec3(.80,.86,.95)*(uSunC*.45+ambient(vec3(0.,.3,1.))):h.y<4.5&&h.y>3.5?vec3(.5,.03,.03)*(uSunC*.5+ambient(vec3(0.,1.,0.))):h.y<3.5&&h.y>2.5?vec3(.6,.4,.1)*(uSunC*.5+ambient(vec3(0.,1.,0.))):vec3(.12,.08,.05)*(uSunC*.5+ambient(vec3(0.,1.,0.)));break;}tt+=h.x;if(tt>bb.y)break;}}
      col=mix(col,col*.42+od*fr,lu);col+=lu*uSunC*sh*pow(max(dot(rf,L),0.),300.)*2.;}
    float dan=smoothstep(-7.,9.,uEl);vec3 amb=mix(vec3(.030,.045,.095),vec3(.42,.52,.68),dan)*(1.-.25*uObl);
    vec3 dl2=mix(vec3(.20,.22,.12),vec3(.86,.90,.97),smoothstep(.30,.55,uCov.x*1.1-.06))*(amb*1.05+uSunC*.42);gS=0.;dl2=mix(dl2,nebo(normalize(vec3(rd.x,.03,rd.z)))*.92,.10+.12*uObl);col=mix(dl2,col,exp(-dl*.022/uS));
  }else col=ozadje(rd);
  col=max(col,0.);col=col*(1.+col*.10)/(1.+col*.42);col=pow(col*1.08,vec3(1./2.05));col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,1.10);
  vec2 w=gl_FragCoord.xy/uRes-.5;col*=1.-.26*dot(w,w)*1.6;col+=(texture2D(uN,gl_FragCoord.xy/256.).x-.5)/200.;
  gl_FragColor=vec4(col,1.);}`;
  var U = 'uRes uEye uSun uSunC uR uR0 uCov uLuc uM uFov uObl uEl uT uS uPot uC0 uC1 uC2 uHat uHatU uNos uNosD uSal uSalU uRL uRLd uRR uRRd uMet uMetD uN'.split(' ');
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function mix(a, b, f) { return a.map ? a.map(function (v, i) { return v + (b[i] - v) * f; }) : a + (b - a) * f; }
  function nrm(v) { var l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }
  function smer(az, v) { var d = (az - 250) * Math.PI / 180, e = v * Math.PI / 180; return [Math.sin(d) * Math.cos(e), Math.sin(e), -Math.cos(d) * Math.cos(e)]; }

  function Prizor(platno) {
    var gl = platno.getContext('webgl', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('WebGL');
    function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }
    var p = gl.createProgram(), v = sh(gl.VERTEX_SHADER, VS), f = sh(gl.FRAGMENT_SHADER, FS); gl.attachShader(p, v); gl.attachShader(p, f); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getShaderInfoLog(f) || gl.getProgramInfoLog(p) || 'shader');
    gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(p, 0, 'a');
    var a = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    var L = {}; U.forEach(function (n) { L[n] = gl.getUniformLocation(p, n); }); L.uOg = gl.getUniformLocation(p, 'uOg[0]') || gl.getUniformLocation(p, 'uOg');
    // šum: v kanalu y je isti šum, zamaknjen za eno plast (dvokanalni trik za 3D-šum iz ene teksture)
    var N = 256, r = new Uint8Array(N * N), d = new Uint8Array(N * N * 4), s = 20270118;
    for (var i = 0; i < N * N; i++) { s = (s + 0x6D2B79F5) | 0; var z = Math.imul(s ^ (s >>> 15), 1 | s); z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z; r[i] = (z ^ (z >>> 14)) & 255; }
    for (var y = 0; y < N; y++) for (var x = 0; x < N; x++) { var k = (y * N + x) * 4; d[k] = r[y * N + x]; d[k + 1] = r[((y - 17 + N) % N) * N + (x - 37 + N) % N]; d[k + 3] = 255; }
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
    [[gl.TEXTURE_WRAP_S, gl.REPEAT], [gl.TEXTURE_WRAP_T, gl.REPEAT], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q[0], q[1]); });
    this.gl = gl; this.L = L; this.platno = platno;
  }
  /* lega delov: snežak se nagiba proti jugu (levo), lonec leze navzdol z glavo, korenček, oglje, roki in metla popadajo, ko njihova kepa izgine */
  function lega(R0, R, cover) {
    var h0 = R0[2], q = R[2] / R0[2], q1 = R[1] / R0[1], q0 = R[0] / R0[0], m = (Math.pow(R[0], 3) + Math.pow(R[1], 3) + Math.pow(R[2], 3)) / (Math.pow(R0[0], 3) + Math.pow(R0[1], 3) + Math.pow(R0[2], 3));
    var nag = .20 * ss(0, 1, 1 - q) * (1 - .3 * ss(.3, 0, q1)), t = cover * .05 * R0[0], u = nrm([-nag, 1, .10 * nag]);
    var c0 = [0, t + R[0] * .80, 0], c1 = mix(c0, c0.map(function (v, i) { return v + u[i] * 10; }), (R[0] + R[1]) * .080), c2 = c1.map(function (v, i) { return v + u[i] * (R[1] + R[2]) * .82; });
    var vrh = R[2] > 0 ? c2.map(function (v, i) { return v + u[i] * R[2]; }) : R[1] > 0 ? c1.map(function (v, i) { return v + u[i] * R[1]; }) : [0, t + (R[0] > 0 ? R[0] * 1.72 : 0), 0];
    var o = { c0: c0, c1: c1, c2: c2, m: m };
    // lonec: dno kape sedi na temenu, ko je glava manjša od lonca, zdrsne čeznjo
    var gz = ss(.72, .25, q), up = nrm(mix(u, [-.42, 1, .22], gz * .75)), na = vrh.map(function (v, i) { return v + up[i] * h0 * (.30 - .36 * gz * (R[2] > 0 ? 1 : .3)); }), pd = ss(.34, .10, q0);
    o.hat = mix(na, [-.62 * R0[0], t + .60 * h0, .95 * R0[0]], pd); if (R[2] <= 0) o.hat[1] = Math.max(o.hat[1], t + .58 * h0); o.hatU = nrm(mix(up, [-.80, .52, .34], pd));
    // obraz
    var f = nrm([-.16, .02, 1]), des = nrm([1, 0, .16]), kn = ss(.62, .50, q), g = function (x, y) { var z = Math.sqrt(Math.max(0, 1 - x * x - y * y)); return c2.map(function (v, i) { return v + (des[i] * x + u[i] * y + f[i] * z) * R[2] * .985; }); };
    var na2 = [.10 * R0[0], t + .13 * h0, 1.42 * R0[0]]; o.nos = mix(g(0, .02).map(function (v, i) { return v - f[i] * .18 * h0; }), na2, kn); o.nosD = nrm(mix(nrm([f[0], -.10 - .5 * ss(.95, .62, q), f[2]]), nrm([.86, -.05, .48]), kn));
    o.og = []; var e = ss(.66, .54, q), n = 0, daj = function (P, k, x, z, r) { o.og.push(mix(P, [x * R0[0], t + r * h0, z * R0[0]], k)); };
    daj(g(-.34, .30), e, -.34, 1.30, .10); daj(g(.34, .30), e, .42, 1.18, .10);
    for (n = 0; n < 5; n++) { var x = (n - 2) * .20; daj(g(x, -.46 + .75 * x * x), ss(.70 - n * .03, .58 - n * .03, q), -.62 + n * .27, 1.24 + .13 * Math.sin(n * 2.4), .06); }
    for (n = 0; n < 3; n++) { var a = .42 - n * .36, zz = Math.sqrt(1 - a * a); daj(c1.map(function (v, i) { return v + (u[i] * a + f[i] * zz) * R[1] * .985; }), ss(.62 - n * .06, .48 - n * .06, q1), -.12 + n * .30, 1.02 + .10 * (n % 2), .09); }
    // šal: okoli vratu, nato zdrsne na spodnjo kepo in na tla
    var vr = R[2] > 0 ? c2.map(function (v, i) { return v - u[i] * R[2] * .80; }) : c1.map(function (v, i) { return v + u[i] * R[1] * .92; }); if (R[1] <= 0) vr = [0, t + R[0] * 1.55, 0];
    var ps = ss(.45, .08, q0); o.sal = mix(vr, [.55 * R0[0], t + .14 * h0, .75 * R0[0]], ps); o.sal[1] = Math.max(o.sal[1], t + .14 * h0); o.salU = nrm(mix(u, [.10, 1, .18], ps)); o.pot = 1 + .12 * ss(.9, .4, q);
    // roki (veji) in metla
    var pr = ss(.52, .40, q1), pl = ss(.60, .47, q1), l = nrm([-.86, .42, .16]), d = nrm([.88, .20, .30]), rr = R0[1];
    o.rl = mix(c1.map(function (v, i) { return v + l[i] * R[1] * .55; }), [-1.75 * R0[0], t + .035 * R0[0], .75 * R0[0]], pl); o.rld = nrm(mix(l, [-.62, .02, .78], pl));
    o.rr = mix(c1.map(function (v, i) { return v + d[i] * R[1] * .55; }), [1.05 * R0[0], t + .035 * R0[0], .92 * R0[0]], pr); o.rrd = nrm(mix(d, [.90, .02, .30], pr));
    var rok = c1.map(function (v, i) { return v + d[i] * (R[1] * .55 + 1.22 * rr); }), stoj = [rok[0], t + 1.72 * R0[0], rok[2] + .06 * R0[0]], pm = ss(.56, .42, q1);
    o.met = mix(stoj, [1.55 * R0[0], t + .10 * R0[0], .10 * R0[0]], pm); o.metD = nrm(mix([.07, 1, -.05], [.93, .055, -.36], pm));
    return o;
  }
  /* o: {R0, R, sonce:{v,az}, dni 0–1, obl 0–1, kritje 0–1, luza (m), t, kam:{az, p, d, fov, y}, w, h} */
  Prizor.prototype.render = function (o) {
    var gl = this.gl, L = this.L, c = this.platno, w = Math.round(o.w), h = Math.round(o.h); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, w, h);
    var R0 = o.R0, R = o.R.map(function (r) { return r <= .012 ? 0 : r; }), l = lega(R0, R, o.kritje), k = o.kam, A = k.az * Math.PI / 180, P = k.p * Math.PI / 180, vis = (R0[0] + R0[1] + R0[2]) * 2 * .9, D = k.d * vis;
    var cil = [k.x ? k.x * vis * Math.cos(A) : 0, k.y * vis, k.x ? -k.x * vis * Math.sin(A) : 0], n = [Math.sin(A) * Math.cos(P), Math.sin(P), Math.cos(A) * Math.cos(P)], oko = [cil[0] + n[0] * D, cil[1] + n[1] * D, cil[2] + n[2] * D], r = [Math.cos(A), 0, -Math.sin(A)], u = [n[1] * r[2] - n[2] * r[1], n[2] * r[0] - n[0] * r[2], n[0] * r[1] - n[1] * r[0]];
    var e = o.sonce.v, S = smer(o.sonce.az, Math.max(e, -12)), T = ss(-.8, 12, e), moc = ss(-1.4, 5, e) * o.dni * 1.75, sc = [moc * 1.0, moc * (.52 + .42 * T), moc * (.24 + .62 * T)], noc = 1 - ss(-7, 2, e);
    if (e < -5) { S = smer(215, 34); var me = .16 * noc * (1 - o.obl * .85); sc = [me * .62, me * .78, me * 1.15]; }                     // mesečina
    var v3 = function (n, v) { gl.uniform3f(L[n], v[0], v[1], v[2]); }, f1 = function (n, v) { gl.uniform1f(L[n], v); };
    gl.uniform2f(L.uRes, w, h); v3('uEye', oko); gl.uniformMatrix3fv(L.uM, false, [r[0], r[1], r[2], u[0], u[1], u[2], n[0], n[1], n[2]]); f1('uFov', Math.tan(k.fov * Math.PI / 360)); f1('uObl', o.obl); f1('uEl', e); f1('uT', o.t || 0); f1('uS', vis / 1.5); f1('uPot', l.pot);
    v3('uSun', S); v3('uSunC', sc); v3('uR', R); v3('uR0', R0); v3('uCov', [o.kritje, Math.min(1, l.m), o.luza || 0]); var lu = .62 * noc; v3('uLuc', [lu * 1.0, lu * .60, lu * .27]);
    v3('uC0', l.c0); v3('uC1', l.c1); v3('uC2', l.c2); v3('uHat', l.hat); v3('uHatU', l.hatU); v3('uNos', l.nos); v3('uNosD', l.nosD); v3('uSal', l.sal); v3('uSalU', l.salU); v3('uRL', l.rl); v3('uRLd', l.rld); v3('uRR', l.rr); v3('uRRd', l.rrd); v3('uMet', l.met); v3('uMetD', l.metD);
    gl.uniform3fv(L.uOg, new Float32Array([].concat.apply([], l.og))); gl.uniform1i(L.uN, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  g.SnezakPrizor = { Prizor: Prizor, lega: lega, ss: ss };
})(typeof window !== 'undefined' ? window : globalThis);
