/* /prvo-sonce/ — prizor: jutro 1. januarja nad pravo Slovenijo (WebGL brez knjižnic) in napisi na 2D platnu.
   Izris je deterministična funkcija stanja: isti `render(s)` poganja stran, sliko za deljenje in posnetek MP4.
   Podlage: tools/build_prvo_sonce.py (relief, satelitska barva, minuta prvega žarka za vsako točko). Logika strani je v sonce.js. */
(function (root) {
  'use strict';
  var OKVIR = [12.9, 45.05, 17.1, 47.15], HMAX = 3800, EX = 2.2, T0 = 445;   // isti kot v build_prvo_sonce.py (test)
  var KX = 111.32 * Math.cos(46.1 * Math.PI / 180), KY = 111.32, LON = 14.85, LAT = 46.12, UKR = EX / (2 * 6371), RD = Math.PI / 180;
  var B = [wx(OKVIR[0]), wy(OKVIR[1]), wx(OKVIR[2]), wy(OKVIR[3])];
  function wx(lon) { return (lon - LON) * KX; }
  function wy(lat) { return (lat - LAT) * KY; }
  function mix(a, b, t) { return a + (b - a) * t; }
  function mix3(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function sst(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function rnd(i, s) { var x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); }
  function norm(v) { var l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function f(x) { return x.toFixed(6); }
  function koda2min(v) { return T0 + (v <= 180 ? v * .5 : 90 + (v - 180) * .5 + .05 * (v - 180) * (v - 180)); }   // obrat funkcije koda() v build_prvo_sonce.py

  /* položaj sonca 1. 1. 2027 za minuto dneva po našem času (središče Slovenije ali poljubna točka); okrajšan NOAA, napaka pod 0,02° */
  function sonce(min, lat, lon) {
    lat = lat == null ? LAT : lat; lon = lon == null ? LON : lon;
    var jd = 2461406.5 + (min - 60) / 1440, t = (jd - 2451545) / 36525, L = (280.46646 + t * 36000.76983) % 360, M = (357.52911 + t * 35999.05029) * RD;
    var c = Math.sin(M) * (1.914602 - t * .004817) + Math.sin(2 * M) * (.019993 - .000101 * t) + Math.sin(3 * M) * .000289, om = (125.04 - 1934.136 * t) * RD;
    var l = (L + c - .00569 - .00478 * Math.sin(om)) * RD, ep = (23.439291 - .0130042 * t + .00256 * Math.cos(om)) * RD, de = Math.asin(Math.sin(ep) * Math.sin(l)), y = Math.pow(Math.tan(ep / 2), 2), e = .016708634 - t * .000042037, L2 = 2 * L * RD;
    var eq = 4 / RD * (y * Math.sin(L2) - 2 * e * Math.sin(M) + 4 * e * y * Math.sin(M) * Math.cos(L2) - .5 * y * y * Math.sin(2 * L2) - 1.25 * e * e * Math.sin(2 * M));
    var ha = ((min - 60 + eq + 4 * lon) / 4 - 180) * RD, la = lat * RD, sa = Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(ha), al = Math.asin(sa) / RD;
    var az = (Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(la) - Math.tan(de) * Math.cos(la)) / RD + 540) % 360, q = Math.max(al, -1.2);
    return { alt: al, vid: al + 1.02 / Math.tan((q + 10.3 / (q + 5.11)) * RD) / 60, az: az };   // vid = z lomom svetlobe
  }

  /* paleta jutra po višini sonca: [višina, zenit, obzorje pri soncu, obzorje nasproti, svetloba neba, svetloba sonca, zvezde] */
  var PAL = [
    [-7, [.004, .009, .036], [.34, .11, .06], [.012, .020, .062], [.030, .050, .125], [0, 0, 0], 1],
    [-3, [.012, .030, .098], [.92, .30, .10], [.040, .044, .120], [.058, .086, .190], [0, 0, 0], .75],
    [-1, [.022, .058, .175], [1.35, .50, .16], [.095, .080, .165], [.085, .115, .230], [1.2, .22, .06], .3],
    [.6, [.034, .092, .255], [1.55, .68, .25], [.150, .125, .215], [.105, .140, .265], [4.6, 1.45, .40], .08],
    [3, [.050, .140, .360], [1.45, .82, .42], [.190, .195, .300], [.130, .175, .300], [5.8, 2.60, 1.02], 0],
    [8, [.075, .205, .480], [1.02, .80, .60], [.200, .290, .440], [.135, .195, .330], [4.3, 2.75, 1.55], 0],
    [21, [.105, .270, .590], [.66, .74, .80], [.240, .390, .600], [.165, .235, .360], [3.7, 2.95, 2.10], 0]];
  function paleta(a) { var i = 0; while (i < PAL.length - 2 && PAL[i + 1][0] <= a) i++; var p = PAL[i], q = PAL[i + 1], t = cl((a - p[0]) / (q[0] - p[0]), 0, 1); return { zen: mix3(p[1], q[1], t), hs: mix3(p[2], q[2], t), ha: mix3(p[3], q[3], t), amb: mix3(p[4], q[4], t), sun: mix3(p[5], q[5], t), zv: mix(p[6], q[6], t) }; }

  /* ── senčilniki ── */
  var P = 'precision highp float;\n';
  var NEBO = 'uniform vec3 uEye,uL,uZen,uHS,uHA;uniform float uFog,uDv;\n' +
    'vec3 tm(vec3 c){return sqrt(1.-exp(-c*1.55));}\n' +
    // nebo v smeri d brez sonca; hkrati barva daljave
    'vec3 sky(vec3 d){float c=dot(normalize(d.xy+1e-5),normalize(uL.xy))*.5+.5;float e=max(d.z+uDv,0.);vec3 h=mix(uHA,uHS,pow(c,3.2));vec3 b=mix(vec3(.02,.0,.02),vec3(0.),c)*smoothstep(0.,.10,e)*smoothstep(.34,.12,e)*3.;' +
    'vec3 s=mix(h,uZen,1.-exp(-e*mix(9.,7.2,c)))+b*length(uHA);float m=max(dot(d,uL),0.);return s+uHS*(pow(m,14.)*.13+pow(m,90.)*.36);}\n' +
    'vec3 haze(vec3 c,vec3 w){vec3 d=w-uEye;float l=length(d);d/=l;float m=max(dot(d,uL),0.);float a=1.-exp(-pow(l*uFog*(1.+.5*pow(m,4.)),1.6));vec3 g=sky(vec3(d.xy,max(d.z,.015-uDv)));return mix(c,g*.86,clamp(a,0.,1.));}\n';
  var VS_T = P + 'attribute vec2 a;uniform mat4 uM;uniform sampler2D uH;uniform vec4 uB;uniform vec3 uEye;uniform vec3 uC;varying vec2 v;varying vec3 w;\n' +
    // mreža je gostejša okoli točke uC.xy (uC.z = moč zgostitve)
    'float g(float s,float c){float k=s-c;float r=k<0.?c:1.-c;float q=abs(k)/r;return c+sign(k)*r*q*mix(1.,q*q*.92+.08,uC.z);}\n' +
    'void main(){v=vec2(g(a.x,uC.x),g(a.y,uC.y));float h=texture2D(uH,v).r;h=h*h*' + f(HMAX / 1000 * EX) + ';vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));vec2 e=p-uEye.xy;w=vec3(p,h-dot(e,e)*' + f(UKR) + ');gl_Position=uM*vec4(w,1.);}';
  var FS_T = P + NEBO + 'uniform sampler2D uT,uR,uH,uN;uniform float uMin,uMg,uOv,uTime;uniform vec2 uJt;uniform vec3 uAmb,uSun,uLs;varying vec2 v;varying vec3 w;\n' +
    'float rq(vec2 o){return texture2D(uR,clamp(v,.0012,.9988)*.5+o).r;}\n' +
    'float cas(float k){k*=255.;float d=max(k-180.,0.);return ' + f(T0) + '+k*.5+.05*d*d+step(254.,k)*900.;}\n' +
    'float ls(float a){return smoothstep(-.3,1.9,a);}\n' +
    'float dn(float x){x=x*2.-1.;return sign(x)*x*x*1.2;}\n' +
    'void main(){vec3 b=texture2D(uT,v).rgb;b*=b;float ql=length(w-uEye);\n' +
    'float dt=(texture2D(uN,w.xy*.11).r-.5)*.5+(texture2D(uN,w.xy*.43+.3).r-.5)*.8;float d2=(texture2D(uN,w.xy*1.7+.2).r-.5)+(texture2D(uN,w.xy*4.3+.7).r-.5)*.8;b*=max(.2,1.+dt*.55*exp(-ql*.020)+d2*1.3*exp(-ql*.07));\n' +
    'vec3 N=normalize(vec3(-dn(rq(vec2(0.)))*2.1,-dn(rq(vec2(.5,0.)))*2.1,1.));float ao=rq(vec2(0.,.5));\n' +
    'vec3 q=texture2D(uH,v).rgb;float mg=q.g;float mt=uMin+dt*.7,lit=0.,a=mt-cas(rq(vec2(.5)));' +
    // rob sence: primerjava po točkah čas-karte, zglajena s kvadratnim zlepkom 3 × 3 (interpolacija samega časa dela stopnice)
    'vec2 tx=clamp(v,.0012,.9988)*.5/uJt,tc=floor(tx)+.5,tf=tx-tc;for(int j=0;j<3;j++)for(int i=0;i<3;i++){vec2 o=vec2(float(i),float(j))-1.;vec2 wg=mix(.75-tf*tf,.5*(.5+o*tf)*(.5+o*tf),abs(o));lit+=wg.x*wg.y*ls(mt-cas(texture2D(uR,(tc+o)*uJt+.5).r));}float rb0=smoothstep(.75,1.,lit);\n' +
    'float nl=max(dot(N,uLs),0.);float rob=lit*exp(-max(a,0.)*.16)*rb0;\n' +
    'float o=clamp((ao-.5)*1.5+.5,0.,1.);vec3 am=uAmb*(.50+.62*N.z)*(.42+.95*o)*(1.+.55*max(dot(N,vec3(uL.xy,0.)),0.));am+=uHS*.055*max(dot(N,normalize(vec3(uL.xy,.35))),0.)*(1.-lit*.6);\n' +
    // senca: temnejša, hladna in manj nasičena; osončeno: topla svetloba tudi na ravnem, kjer sonce le oplazi tla
    'vec3 bs=mix(vec3(dot(b,vec3(.3,.5,.2))),b,.40)*vec3(.62,.86,1.32);vec3 bl=b*1.12+vec3(.012,.009,.004);\n' +
    'vec3 c=mix(bs*am*.80,bl*(am*1.25+uSun*(nl*1.05+.17)*(1.+.8*rob)),lit)+bl*uSun*vec3(1.,.72,.45)*rob*.30;\n' +
    // megla v kotlinah: risba, ki jo osvetli isti prvi žarek
    'float n1=texture2D(uN,w.xy*.021+vec2(uTime*.0009,uTime*.0004)).r,n2=texture2D(uN,w.xy*.083-vec2(uTime*.0013,0.)).r,n3=texture2D(uN,w.xy*.29+uTime*.001).r;float d=mg*uMg*smoothstep(.10,.62,n1*.62+n2*.38+mg*.30);d=clamp(d*1.12,0.,.95);\n' +
    'float rl=(n2-.5)*.55+(n3-.5)*.30;vec3 mc=mix(uAmb*vec3(.62,.74,.92)*(.80+rl*.7),uAmb*(1.15+rl*.8)+uSun*(.190+.11*rl+.13*rob),lit)+uHS*.010;c=mix(c,mc,d);\n' +
    // meja in soseščina
    'float sl=q.b;float rb=1.-smoothstep(.0,.42,abs(sl-.5));c=mix(mix(vec3(dot(c,vec3(.3,.5,.2))),c,.62)*.60,c,smoothstep(.35,.65,sl));c+=(uAmb*1.1+uSun*lit*.05)*rb*rb*uOv;\n' +
    'c=haze(c,w);vec2 ed=min(v,1.-v);float e=smoothstep(0.,.09,min(ed.x,ed.y));vec3 dd=normalize(w-uEye);c=mix(sky(vec3(dd.xy,max(dd.z,.015-uDv)))*.92,c,e);gl_FragColor=vec4(tm(c),1.);}';
  var VS_Q = 'attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,.9999,1.);}';
  var FS_S = P + NEBO + 'uniform vec3 uRi,uUp,uF,uSun,uVen;uniform vec2 uA;uniform float uTime,uZv,uR0;varying vec2 v;\n' +
    'float h(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}\n' +
    'void main(){vec3 d=normalize(uF+uRi*v.x*uA.x+uUp*v.y*uA.y);vec3 c=sky(d);\n' +
    'vec3 q=d*150.;vec3 i=floor(q);float r=h(i);if(r>.966&&d.z>.01){vec3 o=vec3(h(i+3.),h(i+7.),h(i+11.))*.6+.2;float s=length(q-i-o);float b=(r-.966)/.034;c+=mix(vec3(.75,.86,1.),vec3(1.,.88,.7),step(.8,o.z*1.25))*smoothstep(.20+.10*b,.0,s)*(.16+1.2*b*b*b)*(.75+.25*sin(uTime*(1.+4.*o.x)+o.y*40.))*uZv*smoothstep(.03,.22,d.z);}\n' +
    'float vm=distance(d,uVen);c+=vec3(1.,.96,.88)*(exp(-vm*vm*90000.)*3.+exp(-vm*vm*5200.)*.16)*min(1.,uZv*2.2);\n' +
    'float g=acos(clamp(dot(d,uL),-1.,1.));float disk=smoothstep(uR0*1.12,uR0*.9,g);vec3 zr=mix(uHS*2.4,uSun,.5);c+=zr*(exp(-g*g*900.)*.55+exp(-g*22.)*.22);c=mix(c,vec3(9.,5.6,2.9),disk);gl_FragColor=vec4(tm(c),1.);}';
  // lučke: x,y,z | velikost, minuta, naključno
  var VS_P = P + 'attribute vec3 a;attribute vec3 b;uniform mat4 uM;uniform vec3 uEye;uniform float uPx,uMin,uTime,uNoc;varying vec3 c;varying float vS;\n' +
    'void main(){vec2 e=a.xy-uEye.xy;vec4 p=uM*vec4(a.xy,a.z-dot(e,e)*' + f(UKR) + ',1.);float u=uMin-b.y;float on=1.-smoothstep(-.6,2.2,u);float bl=exp(-pow((u-.2)/1.1,2.));\n' +
    'vec3 k=mix(vec3(1.,.50,.15),vec3(1.,.80,.52),smoothstep(.35,.95,b.z));k=mix(k,vec3(1.,.66,.24),bl);c=k*(on*uNoc*(.86+.14*sin(uTime*(1.+2.*b.z)+b.z*60.))+bl*1.1);float s=b.x*(1.+1.4*bl);float z=s*uPx/p.w;gl_PointSize=clamp(z,1.8,90.);vS=clamp(z/1.8,0.,1.);gl_Position=on*uNoc+bl<.01?vec4(2.,2.,2.,1.):p;}';
  var FS_P = P + 'varying vec3 c;varying float vS;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float g=exp(-d*d*26.)*.95+exp(-d*d*5.)*.15*(1.-d);gl_FragColor=vec4(c*g*vS,1.);}';

  function prog(gl, vs, fs, bind) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (x) { var s = gl.createShader(x[0]); gl.shaderSource(s, x[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); });
    bind.forEach(function (n, i) { gl.bindAttribLocation(p, i, n); }); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (var i = 0; i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } p.u = u; return p;
  }
  function mul(a, b) { var o = new Float32Array(16); for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) { var s = 0; for (var k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
  function cnv(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function noiseTex() {                       // ponovljiv fraktalni šum 256 × 256
    var N = 256, o = new Float32Array(N * N), c = cnv(N, N), x = c.getContext('2d'), im = x.createImageData(N, N), lo = 9, hi = -9, i;
    for (var q = 0, per = 6, am = 1; q < 6; q++, per *= 2, am *= .55) for (var y = 0; y < N; y++) for (var k = 0; k < N; k++) {
      var fx = k / N * per, fy = y / N * per, ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy; tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty);
      var g = function (a, b) { return rnd(a % per + (b % per) * 57.3, q + 1); }; o[y * N + k] += am * mix(mix(g(ix, iy), g(ix + 1, iy), tx), mix(g(ix, iy + 1), g(ix + 1, iy + 1), tx), ty); }
    for (i = 0; i < N * N; i++) { lo = Math.min(lo, o[i]); hi = Math.max(hi, o[i]); }
    for (i = 0; i < N * N; i++) { var v = (o[i] - lo) / (hi - lo) * 255; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; } x.putImageData(im, 0, 0); return c;
  }
  function sij(st) { var c = cnv(256, 256), x = c.getContext('2d'), q = x.createRadialGradient(128, 128, 0, 128, 128, 128); st.forEach(function (s) { q.addColorStop(s[0], s[1]); }); x.fillStyle = q; x.fillRect(0, 0, 256, 256); return c; }

  /* ── prizor ── D: {kraji:[{ime,lat,lon,preb,med}]}, img: {barva, relief, visine}, luci: ArrayBuffer */
  function Prizor(glc, ovc, D, img, luci) {
    var o = { antialias: true, alpha: false, powerPreference: 'high-performance' }, gl = glc.getContext('webgl2', o) || glc.getContext('webgl', o); if (!gl) throw new Error('webgl'); if (!gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)) throw new Error('vtf');
    this.gl = gl; this.g2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext; this.glc = glc; this.ovc = ovc; this.D = D;
    this.pT = prog(gl, VS_T, FS_T, ['a']); this.pS = prog(gl, VS_Q, FS_S, ['a']); this.pP = prog(gl, VS_P, FS_P, ['a', 'b']);
    this.tT = this.tex(img.barva, true); this.tR = this.tex(img.relief, false); this.tH = this.tex(img.visine, false); this.tN = this.tex(noiseTex(), true, true);
    this.read(img); this.mesh(); this.lucke(luci);
    this.sp = { s: sij([[0, 'rgba(255,250,235,.95)'], [.08, 'rgba(255,225,160,.55)'], [.3, 'rgba(255,170,80,.16)'], [1, 'rgba(255,140,50,0)']]), g: sij([[0, 'rgba(255,190,110,.30)'], [.75, 'rgba(255,190,110,.12)'], [.86, 'rgba(255,170,90,.20)'], [1, 'rgba(255,150,70,0)']]) };
  }
  var Z = Prizor.prototype;
  Z.tex = function (src, mip, rep) {
    var gl = this.gl, t = gl.createTexture(), max = gl.getParameter(gl.MAX_TEXTURE_SIZE), g2 = this.g2, pot = function (n) { return g2 || (n & (n - 1)) === 0; }; gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    if (src.width > max || src.height > max) { var k = max / Math.max(src.width, src.height), c = cnv(Math.floor(src.width * k), Math.floor(src.height * k)); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height); src = c; }
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); var ok = pot(src.width) && pot(src.height), m = mip && ok;
    if (m) { gl.generateMipmap(gl.TEXTURE_2D); var e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameteri(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(e.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, m ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    var wr = rep && ok ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr); return t;
  };
  Z.read = function (img) {                   // višine in čas še za račun v brskalniku (napisi, »moja lokacija«)
    var c = cnv(img.visine.width, img.visine.height), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img.visine, 0, 0); var d = x.getImageData(0, 0, c.width, c.height), n = c.width * c.height, h = new Uint8Array(n), s = new Uint8Array(n), i; for (i = 0; i < n; i++) { h[i] = d.data[i * 4]; s[i] = d.data[i * 4 + 2]; } this.h = h; this.slo = s; this.hw = c.width; this.hh = c.height;
    var w = img.relief.width / 2, v = img.relief.height / 2; c = cnv(w, v); x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img.relief, w, v, w, v, 0, 0, w, v); d = x.getImageData(0, 0, w, v).data; var t = new Uint8Array(w * v); for (i = 0; i < t.length; i++) t[i] = d[i * 4]; this.ct = t; this.cw = w; this.ch = v;
  };
  Z.uv = function (lon, lat) { return [cl((lon - OKVIR[0]) / (OKVIR[2] - OKVIR[0]), 0, 1), cl((OKVIR[3] - lat) / (OKVIR[3] - OKVIR[1]), 0, 1)]; };
  Z.hz = function (x, y) {                    // višina terena v prizoru za točko prizora (bilinearno)
    var u = cl((x - B[0]) / (B[2] - B[0]), 0, 1) * (this.hw - 1), v = cl((B[3] - y) / (B[3] - B[1]), 0, 1) * (this.hh - 1), i = Math.min(this.hw - 2, Math.floor(u)), j = Math.min(this.hh - 2, Math.floor(v)), a = u - i, b = v - j, k = j * this.hw + i, h = this.h;
    var q = (mix(mix(h[k], h[k + 1], a), mix(h[k + this.hw], h[k + this.hw + 1], a), b)) / 255; return q * q * HMAX / 1000 * EX;
  };
  Z.vSloveniji = function (lon, lat) { var u = this.uv(lon, lat); return this.slo[Math.round(u[1] * (this.hh - 1)) * this.hw + Math.round(u[0] * (this.hw - 1))] > 110; };
  Z.casTocke = function (lon, lat) {          // minuta prvega žarka v okolici ~300 m okoli točke (mediana); null = do 14.05 ga ni
    var u = this.uv(lon, lat), i0 = Math.round(u[0] * (this.cw - 1)), j0 = Math.round(u[1] * (this.ch - 1)), r = this.cw > 1500 ? 2 : 1, a = []; for (var j = -r; j <= r; j++) for (var i = -r; i <= r; i++) a.push(this.ct[cl(j0 + j, 0, this.ch - 1) * this.cw + cl(i0 + i, 0, this.cw - 1)]);
    a.sort(function (p, q) { return p - q; }); var v = a[a.length >> 1]; return v >= 253 ? null : koda2min(v);
  };
  Z.mesh = function () {
    var gl = this.gl, big = this.g2 || gl.getExtension('OES_element_index_uint'), sm = typeof screen !== 'undefined' && Math.min(screen.width, screen.height) < 700, nx = big ? sm ? 420 : 640 : 250, ny = big ? sm ? 300 : 456 : 180, v = new Float32Array((nx + 1) * (ny + 1) * 2), I = new (big ? Uint32Array : Uint16Array)(nx * ny * 6), k = 0, i, j;
    for (j = 0; j <= ny; j++) for (i = 0; i <= nx; i++) { v[k++] = i / nx; v[k++] = j / ny; }
    for (k = 0, j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; I[k++] = a; I[k++] = b; I[k++] = a + 1; I[k++] = a + 1; I[k++] = b; I[k++] = b + 1; }
    this.bV = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); this.bI = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); this.nI = I.length; this.tI = big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
    this.bQ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  };
  Z.lucke = function (buf) {                  // zapis: x u16, y u16, čas u8, velikost u8
    var d = new DataView(buf), n = Math.floor(buf.byteLength / 6), o = new Float32Array(n * 6), gl = this.gl; for (var i = 0; i < n; i++) { var x = mix(B[0], B[2], d.getUint16(i * 6, true) / 65535), y = mix(B[3], B[1], d.getUint16(i * 6 + 2, true) / 65535), t = d.getUint8(i * 6 + 4), s = d.getUint8(i * 6 + 5) / 255; o.set([x, y, this.hz(x, y) + .10, .30 + .95 * s * s, t > 253 ? 5000 : koda2min(t), rnd(i, 4)], i * 6); }
    this.bP = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bP); gl.bufferData(gl.ARRAY_BUFFER, o, gl.STATIC_DRAW); this.nP = n;
  };

  /* kamera: {x, y, z?, az, p, d, fov} -- cilj, smer pogleda (° od severa), naklon (°), razdalja (km) */
  Z.camera = function (k, W, H) {
    var as = W / H, ty = Math.tan(k.fov * RD / 2), tx = ty * as, a = k.az * RD, p = k.p * RD, F = [Math.sin(a) * Math.cos(p), Math.cos(a) * Math.cos(p), Math.sin(p)], z0 = this.hz(k.x, k.y), e = [k.x - F[0] * k.d, k.y - F[1] * k.d, z0 - F[2] * k.d];
    var q = Math.pow(e[0] - k.x, 2) + Math.pow(e[1] - k.y, 2); e[2] -= q * UKR * .0; e[2] = Math.max(e[2], this.hz(e[0], e[1]) + 1.1);
    var R = norm(cross(F, [0, 0, 1])), U = cross(R, F), n = Math.max(.25, Math.min(2, k.d * .02)), fr = 900;
    var V = new Float32Array([R[0], U[0], -F[0], 0, R[1], U[1], -F[1], 0, R[2], U[2], -F[2], 0, -(R[0] * e[0] + R[1] * e[1] + R[2] * e[2]), -(U[0] * e[0] + U[1] * e[1] + U[2] * e[2]), F[0] * e[0] + F[1] * e[1] + F[2] * e[2], 1]);
    var Pm = new Float32Array([1 / tx, 0, 0, 0, 0, 1 / ty, 0, 0, 0, 0, -(fr + n) / (fr - n), -1, 0, 0, -2 * fr * n / (fr - n), 0]);
    return { M: mul(Pm, V), e: e, F: F, R: R, U: U, A: [tx, ty], px: H / (2 * ty), k: k };
  };
  Z.proj = function (c, x, y, z, W, H) { var a = x - c.e[0], b = y - c.e[1], M = c.M; z -= (a * a + b * b) * UKR; var q = M[3] * x + M[7] * y + M[11] * z + M[15]; return [((M[0] * x + M[4] * y + M[8] * z + M[12]) / q * .5 + .5) * W, (.5 - (M[1] * x + M[5] * y + M[9] * z + M[13]) / q * .5) * H, q]; };
  function smer(az, alt) { var a = az * RD, t = Math.tan(alt * RD) * EX; return norm([Math.sin(a), Math.cos(a), t]); }   // prizor je navpično raztegnjen, zato tudi sonce: vzide točno za pravim grebenom
  Z.vidno = function (c, x, y, z) {            // ali teren zakriva točko (za napise)
    var e = c.e, n = 26, d0 = x - e[0], d1 = y - e[1], d2 = z - e[2], q = d0 * d0 + d1 * d1; for (var i = 6; i < n; i++) { var t = i / n, X = e[0] + d0 * t, Y = e[1] + d1 * t; if (this.hz(X, Y) - q * t * t * UKR > e[2] + (d2 - q * UKR) * t + .25) return false; } return true;
  };
  Z.soncePros = function (c, L) { var e = c.e, m = 9; for (var s = 2; s < 190; s *= 1.09) { var X = e[0] + L[0] * s, Y = e[1] + L[1] * s; if (X < B[0] || X > B[2] || Y < B[1] || Y > B[3]) break; m = Math.min(m, (e[2] + L[2] * s - this.hz(X, Y) + s * s * UKR) / s); } return sst(-.012, .012, m + .004); };
  Z.bind = function (p, l) { var gl = this.gl; l.forEach(function (x, i) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x[1]); gl.uniform1i(p.u[x[0]], i); }); gl.activeTexture(gl.TEXTURE0); };

  /* s: {min, t (s), kam, w, h (točke zaslona), k (gostota), moj (kraj ali null), napisi (false: brez, 'moj': samo oznaka kraja), gs} */
  Z.render = function (s) {
    var gl = this.gl, W = s.w, H = s.h, c = this.camera(s.kam, W, H), u, S = sonce(s.min), pa = paleta(S.vid), L = smer(S.az, S.vid), gs = s.gs || 1, GW = Math.round(W * gs), GH = Math.round(H * gs), dal = sst(40, 190, s.kam.d); this.c = c; this.L = L; this.S = S;
    if (this.glc.width !== GW || this.glc.height !== GH) { this.glc.width = GW; this.glc.height = GH; } if (this.ovc.width !== W || this.ovc.height !== H) { this.ovc.width = W; this.ovc.height = H; }
    gl.viewport(0, 0, GW, GH); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.enableVertexAttribArray(0); gl.disableVertexAttribArray(1);
    var S0 = this, set = function (p) { u = p.u; gl.useProgram(p); var v3 = { uEye: c.e, uL: L, uZen: pa.zen, uHS: pa.hs, uHA: pa.ha, uAmb: pa.amb, uSun: pa.sun, uLs: smer(S.az, Math.max(S.vid, 0) * .8 + 5.5), uRi: c.R, uUp: c.U, uF: c.F, uVen: VEN(s.min), uC: s.kam.d < 90 ? [cl((s.kam.x - B[0]) / (B[2] - B[0]), .05, .95), cl((B[3] - s.kam.y) / (B[3] - B[1]), .05, .95), 1 - sst(30, 90, s.kam.d)] : [.5, .5, 0] }, v1 = { uDv: .27 * dal, uFog: mix(.0056, .00085, dal), uMin: s.min, uTime: s.t, uMg: .95 * (1 - sst(570, 700, s.min)), uOv: mix(.25, 1, dal), uZv: pa.zv, uR0: mix(.0105, .013, dal), uPx: c.px * gs * mix(.55, 1.15, dal), uNoc: 1 - sst(6, 16, S.vid) * .8 };
      for (var k in v3) if (u[k]) gl.uniform3fv(u[k], v3[k]); for (k in v1) if (u[k]) gl.uniform1f(u[k], v1[k]); if (u.uM) gl.uniformMatrix4fv(u.uM, false, c.M); if (u.uB) gl.uniform4fv(u.uB, B); if (u.uA) gl.uniform2fv(u.uA, c.A); if (u.uJt) gl.uniform2f(u.uJt, .5 / S0.cw, .5 / S0.ch); };
    set(this.pS); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST); set(this.pT); this.bind(this.pT, [['uH', this.tH], ['uT', this.tT], ['uR', this.tR], ['uN', this.tN]]); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.drawElements(gl.TRIANGLES, this.nI, this.tI, 0);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR); set(this.pP); gl.enableVertexAttribArray(1); gl.bindBuffer(gl.ARRAY_BUFFER, this.bP); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12); gl.drawArrays(gl.POINTS, 0, this.nP); gl.disableVertexAttribArray(1); gl.depthMask(true); gl.disable(gl.BLEND);
    this.over(s, c, L, S);
  };
  function VEN(m) { var a = (159.3 + (m - 450) * .256) * RD, h = (26.1 + (m - 450) * .04) * RD; return norm([Math.sin(a), Math.cos(a), Math.tan(h)]); }   // Venera (jutranjica) 1. 1. 2027, izračun ephem
  Z.over = function (s, c, L, S) {
    var x = this.ovc.getContext('2d'), W = s.w, H = s.h, k = s.k || 1; x.clearRect(0, 0, W, H); x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1;
    var g = x.createRadialGradient(W / 2, H * .5, Math.min(W, H) * .5, W / 2, H * .5, Math.hypot(W, H) * .62); g.addColorStop(0, 'rgba(3,6,18,0)'); g.addColorStop(1, 'rgba(3,6,18,.46)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    // blesk sonca v objektivu, samo kadar je sonce res vidno
    var z = L[0] * c.F[0] + L[1] * c.F[1] + L[2] * c.F[2]; if (z > .05) { var sx = ((L[0] * c.R[0] + L[1] * c.R[1] + L[2] * c.R[2]) / z / c.A[0] * .5 + .5) * W, sy = (.5 - (L[0] * c.U[0] + L[1] * c.U[1] + L[2] * c.U[2]) / z / c.A[1] * .5) * H;
      if (sx > -W * .3 && sx < W * 1.3 && sy > -H * .3 && sy < H * 1.2) { var v = this.soncePros(c, L); if (v > .01) { x.save(); x.globalCompositeOperation = 'lighter'; var R = Math.max(W, H) * .42; x.globalAlpha = v * .85; x.drawImage(this.sp.s, sx - R, sy - R, 2 * R, 2 * R); x.globalAlpha = v * .30; x.drawImage(this.sp.s, sx - R * 2.2, sy - R * .045, 4.4 * R, R * .09); var dx = W / 2 - sx, dy = H / 2 - sy; [[.55, .05], [.9, .028], [1.35, .075], [1.7, .04]].forEach(function (q) { var r = Math.max(W, H) * q[1]; x.globalAlpha = v * .34; x.drawImage(this.sp.g, sx + dx * q[0] - r, sy + dy * q[0] - r, 2 * r, 2 * r); }, this); x.restore(); } } }
    if (s.napisi !== false) this.labels(x, s, c, k);
  };
  Z.labels = function (x, s, c, k) {
    var W = s.w, H = s.h, box = [], S = this, L = [], fs = (W < 560 * k ? 12 : 13.5) * k * (s.pis || 1), dal = sst(60, 170, s.kam.d), max = W < 560 * k ? 15 : 34;
    this.D.kraji.forEach(function (q) {
      var me = q === s.moj; if (s.napisi === 'moj' && !me) return; var X = wx(q.lon), Y = wy(q.lat), h = S.hz(X, Y) + .1, p = S.proj(c, X, Y, h, W, H); if (p[2] < 1.5 || p[0] < 8 * k || p[0] > W - 8 * k || p[1] < 30 * k || p[1] > H - 10 * k) return;
      var a = me ? 1 : mix(sst(110, 30, p[2]), sst(3000, 9000, q.preb), dal), near = 0; if (!me) a = sst(.28, .62, a); if (a < .1) return;
      L.push({ q: q, x: p[0], y: p[1], a: Math.min(1, a + near), me: me, on: s.min >= q.med, w: (me ? 1e9 : 0) + (a + near) * 1e5 + q.preb * mix(1.2, 3, dal), X: X, Y: Y, h: h });
    });
    L.sort(function (a, b) { return b.w - a.w; }); x.textBaseline = 'middle'; x.lineJoin = 'round'; var n = 0;
    L.forEach(function (l) {
      if (n >= max && !l.me) return; var T = l.q.ime; x.font = (l.me ? '700 ' : '600 ') + fs * (l.me ? 1.25 : 1) + 'px Inter,system-ui,sans-serif'; var w = x.measureText(T).width, h = fs * 1.4, bx = l.x + 7 * k, by = l.y - fs * .9; if (bx + w > W - 6 * k) bx = l.x - 7 * k - w;
      if (!l.me && box.some(function (b) { return bx < b[2] + 7 * k && bx + w > b[0] - 7 * k && by - h / 2 < b[3] && by + h / 2 > b[1]; })) return; if (!l.me && !S.vidno(c, l.X, l.Y, l.h)) return; n++;
      box.push([bx, by - h / 2, bx + w, by + h / 2]); x.globalAlpha = l.a;
      if (l.me) { x.strokeStyle = l.on ? '#ffd766' : '#fff'; x.lineWidth = 2 * k; x.beginPath(); x.arc(l.x, l.y, (8 + 2.5 * Math.sin(s.t * 3)) * k, 0, 7); x.stroke(); by -= 9 * k; }
      x.fillStyle = l.on ? '#ffd766' : '#cfdcf2'; x.beginPath(); x.arc(l.x, l.y, (l.me ? 3.4 : 2.1) * k, 0, 7); x.fill();
      if (s.napisi === 'moj') { x.globalAlpha = 1; return; }
      x.strokeStyle = 'rgba(6,10,26,.62)'; x.lineWidth = 3 * k; x.strokeText(T, bx, by); x.fillStyle = l.on ? '#fff3cf' : '#c3d1ea'; x.fillText(T, bx, by); x.globalAlpha = 1;
    });
  };
  root.PrvoSoncePrizor = { Prizor: Prizor, wx: wx, wy: wy, OKVIR: OKVIR, HMAX: HMAX, T0: T0, sonce: sonce, koda2min: koda2min, B: B };
})(typeof window !== 'undefined' ? window : globalThis);
