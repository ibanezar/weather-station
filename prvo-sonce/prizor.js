/* /prvo-sonce/ — prizor: jutro 1. januarja nad pravo Slovenijo (WebGL brez knjižnic) in napisi na 2D platnu.
   Izris je deterministična funkcija stanja: isti `render(s)` poganja stran, sliko za deljenje in posnetek MP4.
   Videz je plakat v sitotisku: nekaj ploskih barv, pikčast raster, brez prelivov in sija; kaj je v senci in kaj na soncu, mora biti jasno na prvi pogled.
   Podlage: tools/build_prvo_sonce.py (relief, satelitska slika za sneg, minuta prvega žarka za vsako točko). Logika strani je v sonce.js. */
(function (root) {
  'use strict';
  var OKVIR = [12.9, 45.05, 17.1, 47.15], HMAX = 3800, EX = 2.2, T0 = 445;   // isti kot v build_prvo_sonce.py (test)
  var KX = 111.32 * Math.cos(46.1 * Math.PI / 180), KY = 111.32, LON = 14.85, LAT = 46.12, UKR = EX / (2 * 6371), RD = Math.PI / 180;
  var B = [wx(OKVIR[0]), wy(OKVIR[1]), wx(OKVIR[2]), wy(OKVIR[3])];
  function wx(lon) { return (lon - LON) * KX; }
  function wy(lat) { return (lat - LAT) * KY; }
  function mix(a, b, t) { return a + (b - a) * t; }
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

  /* ── senčilniki ── barve tiska: črnilo #0e183c, papir #fbf0d6, rumena, oranžna, rdeča */
  var P = 'precision highp float;\n';
  var NEBO = 'uniform vec3 uEye,uL;uniform float uFog,uDan,uPik;\n' +
    'float ra(vec2 p){float a=.52;p=mat2(cos(a),-sin(a),sin(a),cos(a))*p/uPik;return length(fract(p)-.5)*1.35;}\n' +   // pikčast raster
    'float zr(vec2 p){return (fract(sin(dot(p,vec2(12.98,78.23)))*43758.5)-.5)*.035;}\n' +                            // zrno papirja
    // nebo: krogi okoli sonca, zjutraj žareči, čez dan bledi
    'vec3 sky(vec3 d){float t=acos(clamp(dot(normalize(d),uL),-1.,1.))/.115,i=floor(t);vec3 k=mix(vec3(.055,.095,.235),vec3(.36,.58,.68),uDan);if(i>5.)return k;' +
    'vec3 a=i<1.?vec3(1.,.86,.42):i<2.?vec3(1.,.70,.16):i<3.?vec3(.98,.50,.13):i<4.?vec3(.90,.30,.15):i<5.?vec3(.66,.19,.18):vec3(.36,.14,.22);' +
    'vec3 b=i<1.?vec3(1.,.95,.76):i<2.?vec3(1.,.90,.60):i<3.?vec3(.97,.83,.52):i<4.?vec3(.80,.82,.68):i<5.?vec3(.62,.76,.74):vec3(.47,.67,.72);return mix(a,b,smoothstep(.25,.95,uDan));}\n';
  var VS_T = P + 'attribute vec2 a;uniform mat4 uM;uniform sampler2D uH;uniform vec4 uB;uniform vec3 uEye;uniform vec3 uC;varying vec2 v;varying vec3 w;\n' +
    // mreža je gostejša okoli točke uC.xy (uC.z = moč zgostitve)
    'float g(float s,float c){float k=s-c;float r=k<0.?c:1.-c;float q=abs(k)/r;return c+sign(k)*r*q*mix(1.,q*q*.92+.08,uC.z);}\n' +
    'void main(){v=vec2(g(a.x,uC.x),g(a.y,uC.y));float h=texture2D(uH,v).r;h=h*h*' + f(HMAX / 1000 * EX) + ';vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));vec2 e=p-uEye.xy;w=vec3(p,h-dot(e,e)*' + f(UKR) + ');gl_Position=uM*vec4(w,1.);}';
  var FS_T = P + NEBO + 'uniform sampler2D uT,uR,uH,uN;uniform float uMin,uMg,uOv,uTime;uniform vec2 uJt;varying vec2 v;varying vec3 w;\n' +
    'float rq(vec2 o){return texture2D(uR,clamp(v,.0012,.9988)*.5+o).r;}\n' +
    'float cas(float k){k*=255.;float d=max(k-180.,0.);return ' + f(T0) + '+k*.5+.05*d*d+step(254.,k)*900.;}\n' +
    'float ls(float a){return smoothstep(-.3,1.9,a);}\n' +
    'float dn(float x){x=x*2.-1.;return sign(x)*x*x*1.2;}\n' +
    'void main(){float ql=length(w-uEye),dl=smoothstep(60.,170.,ql);vec3 b=texture2D(uT,v).rgb;b*=b;float sn=smoothstep(.42,.72,dot(b,vec3(.34)));\n' +
    'vec3 N=normalize(vec3(-dn(rq(vec2(0.)))*2.1,-dn(rq(vec2(.5,0.)))*2.1,1.));float o=clamp((rq(vec2(0.,.5))-.5)*1.5+.5,0.,1.);vec3 q=texture2D(uH,v).rgb;float lit=0.,a=uMin-cas(rq(vec2(.5)));' +
    // rob sence: primerjava po točkah čas-karte, zglajena s kvadratnim zlepkom 3 × 3; od daleč je korak večji, da so ploskve mirne
    'vec2 tx=clamp(v,.0012,.9988)*.5/uJt,tc=floor(tx)+.5,tf=tx-tc;float ko=1.+2.2*smoothstep(60.,190.,ql);for(int j=0;j<3;j++)for(int i=0;i<3;i++){vec2 e=vec2(float(i),float(j))-1.;vec2 wg=mix(.75-tf*tf,.5*(.5+e*tf)*(.5+e*tf),abs(e));lit+=wg.x*wg.y*ls(uMin-cas(texture2D(uR,(tc+e*ko)*uJt+.5).r));}float lt=smoothstep(.42,.58,lit);\n' +
    // megla v kotlinah
    'float n1=texture2D(uN,w.xy*.021+vec2(uTime*.0009,uTime*.0004)).r,n2=texture2D(uN,w.xy*.083-vec2(uTime*.0013,0.)).r;float d=q.g*uMg*smoothstep(.10,.62,n1*.62+n2*.38+q.g*.30);d=clamp(d*1.12,0.,.95);\n' +
    // senca: štirje modri toni; sonce: papir, rumena in senčena pobočja; rdeč rob: posijalo je pred nekaj minutami
    'float h=ra(gl_FragCoord.xy),t=max(dot(N,normalize(vec3(-.55,.6,.55))),0.)*1.25-.12+(o-.5)*.5+dl*.10;vec3 sh=mix(mix(vec3(.055,.095,.235),vec3(.090,.165,.360),dl),vec3(.125,.235,.46),step(h,t*1.5-.15));sh=mix(sh,vec3(.24,.42,.62),step(h,(t-.72)*2.6)*(1.-dl));sh=mix(sh,vec3(.42,.60,.74),step(h,d*1.25-.18));\n' +
    'float u=dot(normalize(N*vec3(1.,1.,.55)),normalize(vec3(uL.xy,.42)))*.9+(o-.5)*.5+dl*.22,fr=lt*(1.-smoothstep(2.,9.,a));vec3 li=mix(mix(vec3(1.,.74,.20),vec3(.985,.925,.79),smoothstep(6.,34.,a)),vec3(1.,.985,.94),sn);li=mix(li,vec3(.93,.42,.15),step(h,(.34-u)*2.4));li=mix(li,vec3(.38,.16,.22),step(h,(.02-u)*2.6));li=mix(li,vec3(.90,.27,.13),fr*.95);li=mix(li,vec3(.985,.95,.86),step(h,d*1.2-.15)*(1.-fr));vec3 c=mix(sh,li,lt);\n' +
    // soseščina je umirjena, meja je v barvi papirja
    'c=mix(mix(mix(c,vec3(.24,.36,.52),.45),mix(vec3(.050,.085,.215),mix(vec3(.085,.140,.300),vec3(.42,.58,.66),uDan),lt),.35+.65*dl),c,smoothstep(.46,.54,q.b));c=mix(c,vec3(.98,.93,.80),(1.-smoothstep(.0,.30,abs(q.b-.5)))*uOv*.85);\n' +
    'vec3 g=normalize(w-uEye),s=sky(vec3(g.xy,max(g.z,.015)));c=mix(c,s,1.-exp(-pow(ql*uFog*.9,1.8)));vec2 e=min(v,1.-v);c=mix(s,c,smoothstep(0.,.05,min(e.x,e.y)));gl_FragColor=vec4(c+zr(gl_FragCoord.xy),1.);}';
  var VS_Q = 'attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,.9999,1.);}';
  var FS_S = P + NEBO + 'uniform vec3 uRi,uUp,uF;uniform vec2 uA;uniform float uR0;varying vec2 v;\n' +
    'void main(){vec3 d=normalize(uF+uRi*v.x*uA.x+uUp*v.y*uA.y);float g=acos(clamp(dot(d,uL),-1.,1.));gl_FragColor=vec4(mix(sky(d),vec3(1.,.97,.88),smoothstep(uR0*1.55,uR0*1.45,g))+zr(gl_FragCoord.xy),1.);}';
  // lučke krajev, tiskane pike: x,y,z | velikost, minuta, naključno
  var VS_P = P + 'attribute vec3 a;attribute vec3 b;uniform mat4 uM;uniform vec3 uEye;uniform float uPx,uMin,uNoc;varying float vS;\n' +
    'void main(){vec2 e=a.xy-uEye.xy;vec4 p=uM*vec4(a.xy,a.z-dot(e,e)*' + f(UKR) + ',1.);float on=(1.-smoothstep(-.6,2.2,uMin-b.y))*uNoc,z=b.x*uPx/p.w*.6;gl_PointSize=clamp(z,1.4,40.);vS=on*(.4+.6*clamp(z/1.4,0.,1.));gl_Position=vS<.24?vec4(2.,2.,2.,1.):p;}';
  var FS_P = P + 'void main(){if(length(gl_PointCoord-.5)>.5)discard;gl_FragColor=vec4(1.,.80,.30,1.);}';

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

  /* ── prizor ── D: {kraji:[{ime,lat,lon,preb,med}]}, img: {barva, relief, visine}, luci: ArrayBuffer */
  function Prizor(glc, ovc, D, img, luci) {
    var o = { antialias: true, alpha: false, powerPreference: 'high-performance' }, gl = glc.getContext('webgl2', o) || glc.getContext('webgl', o); if (!gl) throw new Error('webgl'); if (!gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)) throw new Error('vtf');
    this.gl = gl; this.g2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext; this.glc = glc; this.ovc = ovc; this.D = D;
    this.pT = prog(gl, VS_T, FS_T, ['a']); this.pS = prog(gl, VS_Q, FS_S, ['a']); this.pP = prog(gl, VS_P, FS_P, ['a', 'b']);
    this.tT = this.tex(img.barva, true); this.tR = this.tex(img.relief, false); this.tH = this.tex(img.visine, false); this.tN = this.tex(noiseTex(), true, true);
    this.read(img); this.mesh(); this.lucke(luci);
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
  Z.bind = function (p, l) { var gl = this.gl; l.forEach(function (x, i) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x[1]); gl.uniform1i(p.u[x[0]], i); }); gl.activeTexture(gl.TEXTURE0); };

  /* s: {min, t (s), kam, w, h (točke zaslona), k (gostota), moj (kraj ali null), napisi (false: brez, 'moj': samo oznaka kraja), gs} */
  Z.render = function (s) {
    var gl = this.gl, W = s.w, H = s.h, c = this.camera(s.kam, W, H), u, S = sonce(s.min), L = smer(S.az, S.vid), gs = s.gs || 1, GW = Math.round(W * gs), GH = Math.round(H * gs), dal = sst(40, 190, s.kam.d); this.c = c; this.L = L; this.S = S;
    if (this.glc.width !== GW || this.glc.height !== GH) { this.glc.width = GW; this.glc.height = GH; } if (this.ovc.width !== W || this.ovc.height !== H) { this.ovc.width = W; this.ovc.height = H; }
    gl.viewport(0, 0, GW, GH); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.enableVertexAttribArray(0); gl.disableVertexAttribArray(1);
    var S0 = this, set = function (p) { u = p.u; gl.useProgram(p); var v3 = { uEye: c.e, uL: L, uRi: c.R, uUp: c.U, uF: c.F, uC: s.kam.d < 90 ? [cl((s.kam.x - B[0]) / (B[2] - B[0]), .05, .95), cl((B[3] - s.kam.y) / (B[3] - B[1]), .05, .95), 1 - sst(30, 90, s.kam.d)] : [.5, .5, 0] }, v1 = { uDan: sst(0, 14, S.vid), uPik: Math.max(3, GH / 210), uFog: mix(.0056, .00085, dal), uMin: s.min, uTime: s.t, uMg: .95 * (1 - sst(570, 700, s.min)), uOv: mix(.25, 1, dal), uR0: mix(.0105, .013, dal), uPx: c.px * gs * mix(.55, 1.15, dal), uNoc: 1 - sst(6, 16, S.vid) * .8 };
      for (var k in v3) if (u[k]) gl.uniform3fv(u[k], v3[k]); for (k in v1) if (u[k]) gl.uniform1f(u[k], v1[k]); if (u.uM) gl.uniformMatrix4fv(u.uM, false, c.M); if (u.uB) gl.uniform4fv(u.uB, B); if (u.uA) gl.uniform2fv(u.uA, c.A); if (u.uJt) gl.uniform2f(u.uJt, .5 / S0.cw, .5 / S0.ch); };
    set(this.pS); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST); set(this.pT); this.bind(this.pT, [['uH', this.tH], ['uT', this.tT], ['uR', this.tR], ['uN', this.tN]]); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.drawElements(gl.TRIANGLES, this.nI, this.tI, 0);
    set(this.pP); gl.enableVertexAttribArray(1); gl.bindBuffer(gl.ARRAY_BUFFER, this.bP); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12); gl.drawArrays(gl.POINTS, 0, this.nP); gl.disableVertexAttribArray(1);
    this.over(s, c);
  };
  Z.over = function (s, c) { var x = this.ovc.getContext('2d'); x.clearRect(0, 0, s.w, s.h); x.globalAlpha = 1; if (s.napisi !== false) this.labels(x, s, c, s.k || 1); };
  Z.labels = function (x, s, c, k) {
    var W = s.w, H = s.h, box = [], S = this, L = [], fs = (W < 560 * k ? 12 : 13.5) * k * (s.pis || 1), dal = sst(60, 170, s.kam.d), max = W < 560 * k ? 15 : 34;
    this.D.kraji.forEach(function (q) {
      var me = q === s.moj; if (s.napisi === 'moj' && !me) return; var X = wx(q.lon), Y = wy(q.lat), h = S.hz(X, Y) + .1, p = S.proj(c, X, Y, h, W, H); if (p[2] < 1.5 || p[0] < 8 * k || p[0] > W - 8 * k || p[1] < 30 * k || p[1] > H - 10 * k) return;
      var a = me ? 1 : mix(sst(110, 30, p[2]), sst(3000, 9000, q.preb), dal); if (!me) a = sst(.28, .62, a); if (a < .5) return;
      L.push({ q: q, x: p[0], y: p[1], me: me, on: s.min >= q.med, w: (me ? 1e9 : 0) + a * 1e5 + q.preb * mix(1.2, 3, dal), X: X, Y: Y, h: h });
    });
    L.sort(function (a, b) { return b.w - a.w; }); x.textBaseline = 'middle'; x.lineJoin = 'round'; var n = 0;
    L.forEach(function (l) {
      if (n >= max && !l.me) return; var T = l.q.ime; x.font = (l.me ? '700 ' : '600 ') + fs * (l.me ? 1.25 : 1) + 'px Inter,system-ui,sans-serif'; var w = x.measureText(T).width, h = fs * 1.4, bx = l.x + 7 * k, by = l.y - fs * .9; if (bx + w > W - 6 * k) bx = l.x - 7 * k - w; if (l.me) by -= 9 * k;
      if (!l.me && box.some(function (b) { return bx < b[2] + 7 * k && bx + w > b[0] - 7 * k && by - h / 2 < b[3] && by + h / 2 > b[1]; })) return; if (!l.me && !S.vidno(c, l.X, l.Y, l.h)) return; n++;
      box.push([bx, by - h / 2, bx + w, by + h / 2]); var pod = l.on ? '#fbf0d6' : '#0e183c', nad = l.on ? '#0e183c' : '#fbf0d6', pika = l.on ? '#e2451f' : '#fbf0d6', krog = function (r, b) { x.fillStyle = b; x.beginPath(); x.arc(l.x, l.y, r * k, 0, 7); x.fill(); };
      if (l.me) { x.strokeStyle = pika; x.lineWidth = 3.5 * k; x.beginPath(); x.arc(l.x, l.y, (8 + 2.5 * Math.sin(s.t * 3)) * k, 0, 7); x.stroke(); }
      krog(l.me ? 6 : 4.2, pod); krog(l.me ? 3.4 : 2.1, pika); if (s.napisi === 'moj') return;
      x.strokeStyle = pod; x.lineWidth = 5.5 * k; x.strokeText(T, bx, by); x.fillStyle = nad; x.fillText(T, bx, by);
    });
  };
  root.PrvoSoncePrizor = { Prizor: Prizor, wx: wx, wy: wy, OKVIR: OKVIR, HMAX: HMAX, T0: T0, sonce: sonce, koda2min: koda2min, B: B };
})(typeof window !== 'undefined' ? window : globalThis);
