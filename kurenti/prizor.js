/* /kurenti/ — prizor: kurenti tečejo s Ptuja po pravem reliefu Slovenije, pred njimi je sneg, za njimi stanje izbranega dne (WebGL brez knjižnic) in napisi na 2D platnu.
   Izris je deterministična funkcija stanja: isti `render(s)` poganja stran, sliko za deljenje in posnetek MP4. Relief in satelitska barva sta iz /prvo-sonce/ (tools/build_prvo_sonce.py),
   sličice kurentov iz tools/kurent_tek.py (3D-lik, zgrajen v kodi). Logika strani je v kurenti.js. */
(function (root) {
  'use strict';
  var OKVIR = [12.9, 45.05, 17.1, 47.15], HMAX = 3800, EX = 2.2, NK = 14;      // OKVIR, HMAX in EX so isti kot v /prvo-sonce/prizor.js (test)
  var KX = 111.32 * Math.cos(46.1 * Math.PI / 180), KY = 111.32, LON = 14.85, LAT = 46.12, UKR = EX / (2 * 6371), RD = Math.PI / 180;
  var B = [wx(OKVIR[0]), wy(OKVIR[1]), wx(OKVIR[2]), wy(OKVIR[3])], PTUJ = [wx(15.87), wy(46.42)], GW = 232, GH = 164;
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
  var L = norm([.60, -.62, .62]);                                              // sonce z jugovzhoda
  var P = 'precision highp float;\n';
  var NEBO = 'uniform vec3 uEye,uL;uniform float uFog,uTopl,uDal;\n' +
    'vec3 sky(vec3 d){float s=clamp(dot(normalize(d.xy+1e-5),normalize(vec2(1.,.28)))*.5+.5,0.,1.);float e=max(d.z,0.);vec3 h=mix(vec3(.46,.63,.87),vec3(.90,.66,.40),s*s*(.45+.55*uTopl));vec3 z=mix(vec3(.075,.17,.38),vec3(.13,.32,.55),s);vec3 c=mix(h,z,1.-exp(-e*4.6));return mix(c,mix(vec3(.050,.095,.175),vec3(.16,.155,.150),s*s*uTopl),uDal);}\n' +
    'vec3 haze(vec3 c,vec3 w){vec3 d=w-uEye;float l=length(d);d/=l;return mix(c,sky(vec3(d.xy,max(d.z,.0)))*.96,1.-exp(-pow(l*uFog,1.7)));}\n' +
    'vec3 tm(vec3 c){c=max(c,0.);return pow(clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.),vec3(.4545));}\n';
  // zima: r = zima za črto (0-1), g = čas prihoda kurentov; pred črto je zmeraj belo, s.vrni belino vrne na začetku novega teka
  var ZIMA = 'uniform sampler2D uZ,uN;uniform float uF,uVrni;\n' +
    'float sum(vec2 p){return (texture2D(uN,p*.013).r-.5)*.9+(texture2D(uN,p*.047+.3).r-.5)*.7;}\n' +
    'vec3 zima(vec2 uv,vec2 p){vec4 q=texture2D(uZ,uv);float n=sum(p);float za=uF*.784-q.g+n*.045;float o=smoothstep(-.005,.009,za);float s=smoothstep(.40,.60,q.r+n*.34);s=mix(s,1.,uVrni);return vec3(max(1.-o,s),za,o);}\n';
  var VS_T = P + 'attribute vec2 a;uniform mat4 uM;uniform sampler2D uH;uniform vec4 uB;uniform vec3 uEye;uniform vec3 uC;varying vec2 v;varying vec3 w;\n' +
    'float g(float s,float c){float k=s-c;float r=k<0.?c:1.-c;float q=abs(k)/r;return c+sign(k)*r*q*mix(1.,q*q*.92+.08,uC.z);}\n' +
    'void main(){v=vec2(g(a.x,uC.x),g(a.y,uC.y));float h=texture2D(uH,v).r;h=h*h*' + f(HMAX / 1000 * EX) + ';vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));vec2 e=p-uEye.xy;w=vec3(p,h-dot(e,e)*' + f(UKR) + ');gl_Position=uM*vec4(w,1.);}';
  var FS_T = P + NEBO + ZIMA + 'uniform sampler2D uT,uR,uH;uniform vec4 uS[' + NK + '];varying vec2 v;varying vec3 w;\n' +
    'float rq(vec2 o){return texture2D(uR,clamp(v,.0012,.9988)*.5+o).r;}\n' +
    'float dn(float x){x=x*2.-1.;return sign(x)*x*x*1.2;}\n' +
    'void main(){vec3 b=texture2D(uT,v).rgb;float ql=length(w-uEye);b*=b;float lu=dot(b,vec3(.3,.55,.15));float voda=smoothstep(.02,.06,b.b-b.r);float vis=smoothstep(.34,.60,lu);\n' +
    'float d1=(texture2D(uN,w.xy*.11).r-.5)*.5+(texture2D(uN,w.xy*.43+.3).r-.5)*.8,d2=(texture2D(uN,w.xy*1.7+.2).r-.5)+(texture2D(uN,w.xy*4.3+.7).r-.5)*.8;float dr=d1*.5+d2*1.1*exp(-ql*.02);\n' +
    'vec3 N=normalize(vec3(-dn(rq(vec2(0.)))*2.0,-dn(rq(vec2(.5,0.)))*2.0,1.));float ao=clamp((rq(vec2(0.,.5))-.5)*1.5+.5,0.,1.);\n' +
    'vec3 zz=zima(v,w.xy);float z=max(zz.x,vis);\n' +
    // pomlad: svetle njive postanejo travniki, gozd ostane temnejši
    'float goz=1.-smoothstep(.040,.095,lu+dr*.03);vec3 zel=mix(vec3(.110,.205,.046),vec3(.016,.066,.024),goz);zel=mix(zel,zel*vec3(1.28,1.12,.80),smoothstep(.05,.5,d1+.15));zel*=1.+dr*.55;\n' +
    'vec3 sn=mix(vec3(.56,.68,.90),vec3(.30,.41,.56),goz*.62*(1.-vis))*(1.+dr*.12);sn=mix(sn,vec3(.95,.97,1.),max(zz.z*.75,vis*.6)*(1.-goz*.4));\n' +
    'float rob=exp(-pow((zz.y-.006)/.014,2.))*(1.-vis);vec3 c0=mix(zel,sn,z);c0=mix(c0,vec3(.16,.115,.065)*(1.+dr),rob*.72*(1.-z*.4));c0=mix(c0,vec3(.045,.12,.19),voda);\n' +
    'float nl=max(dot(N,uL),0.);float to=max(zz.z,.0);vec3 am=mix(vec3(.17,.25,.43),vec3(.36,.40,.38),to)*(.45+.55*N.z)*(.25+1.15*ao);\n' +
    'float sen=1.;for(int i=0;i<' + NK + ';i++){vec4 s=uS[i];if(s.z>0.){vec2 e=w.xy-s.xy-vec2(-.12,.10)*s.z;e/=vec2(.34,.20)*s.z;sen*=1.-.62*s.w*exp(-dot(e,e)*1.5);}}\n' +
    'vec3 c=c0*(am+mix(vec3(.72,.86,1.08),vec3(1.95,1.62,1.08),to)*(nl*nl*1.5)*sen);c*=mix(1.,sen,.45);\n' +
    'c+=vec3(1.,.72,.30)*exp(-pow((zz.y-.012)/.020,2.))*.22*(1.-voda);\n' +
    // tujina je zadržana, meja je svetla črta
    'float sl=texture2D(uH,v).b;float rb=1.-smoothstep(0.,.42,abs(sl-.5));vec3 tu=mix(vec3(.30,.40,.56),vec3(.115,.165,.250),uDal)*(.35+.9*nl*ao+.25*ao)*mix(1.,.30,voda);tu=mix(tu,c,.30*(1.-uDal));c=mix(tu,c,smoothstep(.35,.65,sl));c+=vec3(.95,.86,.62)*rb*rb*mix(.10,.42,uDal);\n' +
    'c=haze(c,w);vec2 ed=min(v,1.-v);vec3 dd=normalize(w-uEye);c=mix(sky(vec3(dd.xy,max(dd.z,0.)))*.96,c,smoothstep(0.,.09,min(ed.x,ed.y)));gl_FragColor=vec4(tm(c),1.);}';
  var VS_Q = 'attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,.9999,1.);}';
  var FS_S = P + NEBO + 'uniform vec3 uRi,uUp,uFw;uniform vec2 uA;varying vec2 v;void main(){vec3 d=normalize(uFw+uRi*v.x*uA.x+uUp*v.y*uA.y);vec3 c=sky(d);float m=max(dot(d,normalize(vec3(.95,.55,.16))),0.);c+=vec3(1.,.74,.36)*(pow(m,26.)*.34+pow(m,240.)*.6)*uTopl;gl_FragColor=vec4(tm(c),1.);}';
  // cvetje: raste za črto, kjer ni zime
  var VS_C = P + ZIMA.replace(/uN,p/g, 'uN,p') + 'attribute vec3 a;attribute vec3 b;uniform mat4 uM;uniform vec3 uEye;uniform float uPx,uCv,uRed;varying vec3 c;varying float al;\n' +
    'void main(){vec2 e=a.xy-uEye.xy;vec4 p=uM*vec4(a.xy,a.z-dot(e,e)*' + f(UKR) + ',1.);vec3 z=zima(b.xy,a.xy);float r=smoothstep(.012,.075,z.y-.03*fract(b.z*7.))*(1.-smoothstep(.15,.5,z.x));float s=uCv*(.55+.75*fract(b.z*13.))*r*uPx/p.w;\n' +
    'float k=fract(b.z*31.);c=k<.40?vec3(.97,.96,.92):k<.66?vec3(.52,.30,.74):k<.84?vec3(.97,.78,.18):vec3(.80,.62,.90);al=smoothstep(.9,2.6,s)*step(fract(b.z*71.),uRed);gl_PointSize=clamp(s,1.,26.);gl_Position=al<=0.?vec4(2.,2.,2.,1.):p;}';
  var FS_C = P + 'varying vec3 c;varying float al;void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q),t=atan(q.y,q.x);float k=.62+.34*cos(t*5.);float m=1.-smoothstep(k-.12,k+.06,r);if(m<.02)discard;vec3 d=mix(vec3(1.,.82,.20),c,smoothstep(.16,.26,r));d*=.80+.28*r;gl_FragColor=vec4(d*m*al,m*al);}';
  // sneg, ki ga brcnejo kurenti
  var VS_D = P + 'attribute vec4 a;uniform mat4 uM;uniform vec3 uEye;uniform vec4 uG;uniform vec2 uSm;uniform float uPx,uTime,uMoc;varying float al;\n' +
    'void main(){float t=fract(uTime*(.8+.7*a.w)+a.x);vec2 n=vec2(-uSm.y,uSm.x);vec2 h=uSm*(.18+.62*a.y)+n*(a.z-.5)*.95;vec3 p=uG.xyz+uG.w*vec3(h*t+n*(a.x-.5)*.35,(.50*(.25+a.w)*t-.62*t*t));vec2 e=p.xy-uEye.xy;p.z=max(p.z,uG.z-.02*uG.w)-dot(e,e)*' + f(UKR) + ';vec4 q=uM*vec4(p,1.);' +
    'al=uMoc*(1.-t)*(.35+.65*a.w)*smoothstep(0.,.06,t);gl_PointSize=clamp(uG.w*(.010+.028*a.w*a.w)*uPx/q.w,1.2,34.);gl_Position=q;}';
  var FS_D = P + 'varying float al;void main(){float r=length(gl_PointCoord*2.-1.);float m=(1.-smoothstep(.35,1.,r))*al;gl_FragColor=vec4(vec3(.97,.985,1.)*m,m);}';
  // kurent: sličica, obrnjena h kameri, stoji na tleh
  var VS_K = P + 'attribute vec2 a;uniform mat4 uM;uniform vec3 uEye,uRi,uUp;uniform vec4 uG;uniform vec4 uCe;varying vec2 v;varying float d;void main(){vec2 q=vec2((a.x*.5)*' + f(400 / 440) + ',a.y*.5+.5-.052);vec3 u=normalize(mix(uUp,vec3(0.,0.,1.),.35));vec2 e=uG.xy-uEye.xy;vec3 p=uG.xyz+(uRi*q.x+u*q.y)*uG.w;p.z-=dot(e,e)*' + f(UKR) + ';v=uCe.xy+vec2(a.x*.5+.5,.5-a.y*.5)*uCe.zw;d=length(p-uEye);gl_Position=uM*vec4(p,1.);gl_Position.z-=uG.w*.28*' + '1.0' + '*.02;}';
  var FS_K = P + 'uniform sampler2D uK;uniform float uAl,uFog;varying vec2 v;varying float d;void main(){vec4 c=texture2D(uK,v);if(c.a<.02)discard;float h=(1.-exp(-pow(d*uFog,1.7)))*.7;c.rgb=mix(c.rgb*1.16,vec3(.74,.80,.88)*c.a,h);gl_FragColor=c*uAl;}';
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
  /* ── prizor ── img: {barva, relief, visine, kurenti} (slike), kraji: [{ime, lat, lon, m, preb}], dos: doseg po smereh iz leta.json */
  function Prizor(glc, ovc, kraji, img, dos) {
    var o = { antialias: true, alpha: false, powerPreference: 'high-performance' }, gl = glc.getContext('webgl2', o) || glc.getContext('webgl', o); if (!gl) throw new Error('webgl'); if (!gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)) throw new Error('vtf');
    this.gl = gl; this.g2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext; this.glc = glc; this.ovc = ovc; this.kraji = kraji; this.dos = dos;
    this.pT = prog(gl, VS_T, FS_T, ['a']); this.pS = prog(gl, VS_Q, FS_S, ['a']); this.pC = prog(gl, VS_C, FS_C, ['a', 'b']); this.pD = prog(gl, VS_D, FS_D, ['a']); this.pK = prog(gl, VS_K, FS_K, ['a']);
    this.tT = this.tex(img.barva, true); this.tR = this.tex(img.relief, false); this.tH = this.tex(img.visine, false); this.tN = this.tex(noiseTex(), true, true); this.tK = this.sprite(img.kurenti);
    this.read(img); this.mesh(); this.polje(); this.cvetje(); this.sneg();
  }
  var Z = Prizor.prototype;
  Z.sprite = function (src) {
    var gl = this.gl, t = gl.createTexture(), max = gl.getParameter(gl.MAX_TEXTURE_SIZE); if (Math.max(src.width, src.height) > max) { var k = max / Math.max(src.width, src.height), c = cnv(Math.floor(src.width * k), Math.floor(src.height * k)); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height); src = c; }
    gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); if (this.g2) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, this.g2 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t;
  };
  Z.read = function (img) { var c = cnv(img.visine.width, img.visine.height), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img.visine, 0, 0); var d = x.getImageData(0, 0, c.width, c.height), n = c.width * c.height, h = new Uint8Array(n), s = new Uint8Array(n); for (var i = 0; i < n; i++) { h[i] = d.data[i * 4]; s[i] = d.data[i * 4 + 2]; } this.h = h; this.slo = s; this.hw = c.width; this.hh = c.height; };
  Z.tex = function (src, mip, rep) {
    var gl = this.gl, t = gl.createTexture(), max = gl.getParameter(gl.MAX_TEXTURE_SIZE), g2 = this.g2, pot = function (n) { return g2 || (n & (n - 1)) === 0; }; gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    if (src.width > max || src.height > max) { var k = max / Math.max(src.width, src.height), c = cnv(Math.floor(src.width * k), Math.floor(src.height * k)); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height); src = c; }
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); var ok = pot(src.width) && pot(src.height), m = mip && ok;
    if (m) { gl.generateMipmap(gl.TEXTURE_2D); var e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameteri(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(e.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, m ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    var wr = rep && ok ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr); return t;
  };
  Z.uv = function (lon, lat) { return [cl((lon - OKVIR[0]) / (OKVIR[2] - OKVIR[0]), 0, 1), cl((OKVIR[3] - lat) / (OKVIR[3] - OKVIR[1]), 0, 1)]; };
  Z.hz = function (x, y) {                    // višina terena v prizoru za točko prizora (bilinearno)
    var u = cl((x - B[0]) / (B[2] - B[0]), 0, 1) * (this.hw - 1), v = cl((B[3] - y) / (B[3] - B[1]), 0, 1) * (this.hh - 1), i = Math.min(this.hw - 2, Math.floor(u)), j = Math.min(this.hh - 2, Math.floor(v)), a = u - i, b = v - j, k = j * this.hw + i, h = this.h;
    var q = (mix(mix(h[k], h[k + 1], a), mix(h[k + this.hw], h[k + this.hw + 1], a), b)) / 255; return q * q * HMAX / 1000 * EX;
  };
  Z.vSloveniji = function (lon, lat) { var u = this.uv(lon, lat); return this.slo[Math.round(u[1] * (this.hh - 1)) * this.hw + Math.round(u[0] * (this.hw - 1))] > 110; };
  Z.mesh = function () {
    var gl = this.gl, big = this.g2 || gl.getExtension('OES_element_index_uint'), sm = typeof screen !== 'undefined' && Math.min(screen.width, screen.height) < 700, nx = big ? sm ? 420 : 640 : 250, ny = big ? sm ? 300 : 456 : 180, v = new Float32Array((nx + 1) * (ny + 1) * 2), I = new (big ? Uint32Array : Uint16Array)(nx * ny * 6), k = 0, i, j;
    for (j = 0; j <= ny; j++) for (i = 0; i <= nx; i++) { v[k++] = i / nx; v[k++] = j / ny; }
    for (k = 0, j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; I[k++] = a; I[k++] = b; I[k++] = a + 1; I[k++] = a + 1; I[k++] = b; I[k++] = b + 1; }
    this.bV = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); this.bI = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); this.nI = I.length; this.tI = big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
    this.bQ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  };
  Z.jeSlo = function (x, y) { var i = Math.round((x - B[0]) / (B[2] - B[0]) * (this.hw - 1)), j = Math.round((B[3] - y) / (B[3] - B[1]) * (this.hh - 1)); return i >= 0 && j >= 0 && i < this.hw && j < this.hh && this.slo[j * this.hw + i] > 110; };
  function doseg(slo) {                        // slo(x, y) -> ali je točka v Sloveniji; doseg v km za 180 smeri od vzhoda (kliče ga tools/kurenti_podatki.mjs, izid je v leta.json)
    var N = 180, r = [], q = [], i, j, k; for (i = 0; i < N; i++) { var a = i / N * 2 * Math.PI, m = 0; for (k = 2; k < 270; k += 2) if (slo(PTUJ[0] + Math.cos(a) * k, PTUJ[1] + Math.sin(a) * k)) m = k; r[i] = Math.max(45, m); }
    for (i = 0; i < N; i++) { var v = 0, w = 0; for (j = -9; j <= 9; j++) { var u = Math.exp(-j * j / 34); v += u * Math.pow(r[(i + j + N) % N], 6); w += u; } q[i] = Math.round(Math.pow(v / w, 1 / 6) * 10.3) / 10; } return q;
  }
  /* črta kurentov: v vsaki smeri doseže mejo hkrati (f = 1). Doseg po smereh je iz obrisa Slovenije, zglajen in vsaj 45 km. */
  Z.polje = function () {
    var i, j, k, S = this;
    var gl = this.gl, G = GW * GH, K = this.kraji.map(function (o) { return [wx(o.lon), wy(o.lat), o.m]; }); this.ix = new Uint16Array(G * 6); this.wt = new Float32Array(G * 6); this.tau = new Uint8Array(G); this.K = K;
    for (j = 0; j < GH; j++) for (i = 0; i < GW; i++) {
      var X = mix(B[0], B[2], i / (GW - 1)), Y = mix(B[3], B[1], j / (GH - 1)), h = S.hz(X, Y) / EX * 1000, g = j * GW + i, bi = [], bw = []; S.tau[g] = Math.min(255, S.prihod(X, Y) * 200); if (X < -125 || X > 145 || Y < -90 || Y > 95) continue;
      for (k = 0; k < K.length; k++) { var dx = X - K[k][0], dy = Y - K[k][1], dz = (h - K[k][2]) * .055, e = 1 / (dx * dx + dy * dy + dz * dz + 6); if (bi.length === 6 && e <= bw[5]) continue; var p = bi.length < 6 ? bi.length : 5; while (p > 0 && bw[p - 1] < e) { bw[p] = bw[p - 1]; bi[p] = bi[p - 1]; p--; } bw[p] = e; bi[p] = k; }
      var su = 0; for (k = 0; k < 6; k++) { bw[k] *= bw[k]; su += bw[k]; } for (k = 0; k < 6; k++) { S.ix[g * 6 + k] = bi[k]; S.wt[g * 6 + k] = bw[k] / su; } }
    this.zb = new Uint8Array(G * 4); this.tZ = gl.createTexture(); this.nastavi(null);
  };
  function prihod(dos, x, y) { var a = Math.atan2(y - PTUJ[1], x - PTUJ[0]) / (2 * Math.PI) * 180, i, t; a = (a + 180) % 180; i = Math.floor(a); t = a - i; return Math.hypot(x - PTUJ[0], y - PTUJ[1]) / mix(dos[i % 180], dos[(i + 1) % 180], t); }
  Z.prihod = function (x, y) { return prihod(this.dos, x, y); };
  Z.nastavi = function (zime) {                // zime: po krajih 0/1 (null = povsod zima)
    var G = GW * GH, b = this.zb, gl = this.gl; for (var g = 0; g < G; g++) { var v = 0; if (!zime) v = 1; else for (var k = 0; k < 6; k++) v += zime[this.ix[g * 6 + k]] * this.wt[g * 6 + k]; b[g * 4] = v * 255; b[g * 4 + 1] = this.tau[g]; b[g * 4 + 2] = 0; b[g * 4 + 3] = 255; }
    gl.bindTexture(gl.TEXTURE_2D, this.tZ); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, GW, GH, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q, gl.LINEAR); }); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q, gl.CLAMP_TO_EDGE); }); this.zime = zime;
  };
  Z.cvetje = function () { var n = typeof screen !== 'undefined' && Math.min(screen.width, screen.height) < 700 ? 34000 : 70000, o = new Float32Array(n * 6), m = 0, gl = this.gl; for (var i = 0; m < n && i < n * 5; i++) { var x = mix(-118, 140, rnd(i, 1)), y = mix(-82, 86, rnd(i, 2)); if (!this.jeSlo(x, y)) continue; var z = this.hz(x, y); if (z > 1.1 * EX * (.5 + rnd(i, 3) * .6)) continue; o.set([x, y, z + .06, (x - B[0]) / (B[2] - B[0]), (B[3] - y) / (B[3] - B[1]), rnd(i, 5)], m * 6); m++; } this.bC = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bC); gl.bufferData(gl.ARRAY_BUFFER, o, gl.STATIC_DRAW); this.nC = m; };
  Z.sneg = function () { var n = 260, o = new Float32Array(n * 4), gl = this.gl; for (var i = 0; i < n * 4; i++) o[i] = rnd(i, 9); this.bD = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bD); gl.bufferData(gl.ARRAY_BUFFER, o, gl.STATIC_DRAW); this.nD = n; };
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
  Z.vidno = function (c, x, y, z) {            // ali teren zakriva točko (za napise)
    var e = c.e, n = 26, d0 = x - e[0], d1 = y - e[1], d2 = z - e[2], q = d0 * d0 + d1 * d1; for (var i = 6; i < n; i++) { var t = i / n, X = e[0] + d0 * t, Y = e[1] + d1 * t; if (this.hz(X, Y) - q * t * t * UKR > e[2] + (d2 - q * UKR) * t + .25) return false; } return true;
  };
  Z.bind = function (p, l) { var gl = this.gl; l.forEach(function (x, i) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x[1]); gl.uniform1i(p.u[x[0]], i); }); gl.activeTexture(gl.TEXTURE0); };

  /* skupine: smer s Ptuja (° od vzhoda, nasprotno urnemu kazalcu), vrsta (0 pernati, 1 rogati), zaostanek (km), odmik vstran (km), faza */
  var SKUPINE = [[196, 0, 0, 0, 0], [196, 1, 15, 13, .35], [196, 0, 24, -11, .7], [168, 1, 0, 0, .2], [168, 0, 16, 10, .6], [222, 0, 0, 0, .45], [222, 1, 15, -10, .85], [57, 1, 0, 0, .3], [57, 0, 14, -9, .75]];
  Z.kurenti = function (F, d) {               // lega in smer vseh kurentov, ko je črta pri F
    var S = this, v = mix(17, 40, sst(70, 330, d)); return SKUPINE.map(function (g, i) { var a = g[0] * RD, R = S.dos[Math.floor(g[0] / 2) % 180], k = cl(F, .02, 1.0) * R * .985 - g[2] * (v / 20) * cl(F * 5, .62, 1), n = g[3] * v / 20 * cl(F * 6, .85, 1), x = PTUJ[0] + Math.cos(a) * k - Math.sin(a) * n, y = PTUJ[1] + Math.sin(a) * k + Math.cos(a) * n; return { x: x, y: y, z: S.hz(x, y), sx: Math.cos(a), sy: Math.sin(a), rog: g[1], faza: g[4], v: v * (i ? .94 : 1), a: i < 3 ? 1 : sst(.12 + i * .008, .16 + i * .008, F), spredaj: g[2] < 1 }; });
  };
  /* s: {F (0–1, črta kurentov), vrni (0–1: belina se vrača), t (s), kam, w, h, k (gostota), gs, vrh in dno (pas brez napisov, px), moj (kraj ali null), napisi, tece (0–1: tek ali stoja), kur (0–1: vidnost), gost: en sam kurent {x, y, z, sx, sy, rog, faza, v}} */
  Z.render = function (s) {
    var gl = this.gl, W = s.w, H = s.h, c = this.camera(s.kam, W, H), u, gs = s.gs || 1, GWd = Math.round(W * gs), GHd = Math.round(H * gs), dal = sst(40, 250, s.kam.d), S0 = this, kv = s.kur === undefined ? 1 : s.kur, Ku = s.gost ? [s.gost] : kv > 0 ? this.kurenti(s.F, s.kam.d) : []; this.c = c;
    if (this.glc.width !== GWd || this.glc.height !== GHd) { this.glc.width = GWd; this.glc.height = GHd; } if (this.ovc.width !== W || this.ovc.height !== H) { this.ovc.width = W; this.ovc.height = H; }
    gl.viewport(0, 0, GWd, GHd); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.enableVertexAttribArray(0); gl.disableVertexAttribArray(1); var sen = new Float32Array(NK * 4); Ku.forEach(function (q, i) { sen.set([q.x, q.y, q.v, s.gost ? 1 : kv * q.a], i * 4); });
    var set = function (p) { u = p.u; gl.useProgram(p); var v3 = { uEye: c.e, uL: L, uRi: c.R, uUp: c.U, uFw: c.F, uC: s.kam.d < 130 ? [cl((s.kam.x - B[0]) / (B[2] - B[0]), .05, .95), cl((B[3] - s.kam.y) / (B[3] - B[1]), .05, .95), 1 - sst(40, 130, s.kam.d)] : [.5, .5, 0] }, v1 = { uFog: mix(.0040, .0006, dal), uTime: s.t, uF: s.F, uVrni: s.vrni || 0, uTopl: .35 + .65 * cl(s.F, 0, 1), uPx: c.px * gs, uDal: dal, uCv: mix(.62, 2.5, dal) * Math.max(1, s.kam.d / 270), uRed: mix(1, .017, sst(20, 130, s.kam.d)), uAl: kv };
      for (var k in v3) if (u[k]) gl.uniform3fv(u[k], v3[k]); for (k in v1) if (u[k]) gl.uniform1f(u[k], v1[k]); if (u.uM) gl.uniformMatrix4fv(u.uM, false, c.M); if (u.uB) gl.uniform4fv(u.uB, B); if (u.uA) gl.uniform2fv(u.uA, c.A); if (u['uS[0]']) gl.uniform4fv(u['uS[0]'], sen); };
    set(this.pS); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST); set(this.pT); this.bind(this.pT, [['uH', this.tH], ['uT', this.tT], ['uR', this.tR], ['uN', this.tN], ['uZ', this.tZ]]); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.drawElements(gl.TRIANGLES, this.nI, this.tI, 0);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    set(this.pC); this.bind(this.pC, [['uZ', this.tZ], ['uN', this.tN]]); gl.enableVertexAttribArray(1); gl.bindBuffer(gl.ARRAY_BUFFER, this.bC); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12); gl.drawArrays(gl.POINTS, 0, this.nC); gl.disableVertexAttribArray(1);
    var te = s.tece === undefined ? 1 : s.tece; Ku.map(function (q) { q.d = (q.x - c.e[0]) * c.F[0] + (q.y - c.e[1]) * c.F[1] + (q.z - c.e[2]) * c.F[2]; return q; }).sort(function (a, b) { return b.d - a.d; }).forEach(function (q) {
      if (!s.gost && q.a * kv < .01) return; set(S0.pK); gl.uniform1f(u.uAl, s.gost ? 1 : kv * q.a); S0.bind(S0.pK, [['uK', S0.tK]]); gl.disable(gl.CULL_FACE); var g = (q.rog ? 20 : 0) + (q.sx * c.R[0] + q.sy * c.R[1] < 0 ? 0 : 10), n = g + Math.floor(((s.t * 1.45 * te + q.faza) % 1 + 1) % 1 * 10), e = 1.2 / 400 / 8, e2 = 1.2 / 440 / 5; gl.uniform4f(u.uG, q.x, q.y, q.z - .012 * q.v, q.v); gl.uniform4f(u.uCe, n % 8 / 8 + e, Math.floor(n / 8) / 5 + e2, 1 / 8 - 2 * e, 1 / 5 - 2 * e2);
      gl.bindBuffer(gl.ARRAY_BUFFER, S0.bQ); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (q.spredaj && te > 0) { set(S0.pD); gl.uniform4f(u.uG, q.x + q.sx * q.v * .10, q.y + q.sy * q.v * .10, q.z, q.v); gl.uniform2f(u.uSm, q.sx, q.sy); gl.uniform1f(u.uMoc, s.gost ? 1 : te * kv * q.a * sst(1.0, .93, s.F) * sst(0, .03, s.F)); gl.bindBuffer(gl.ARRAY_BUFFER, S0.bD); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.POINTS, 0, S0.nD); }
    });
    gl.depthMask(true); gl.disable(gl.BLEND); this.Ku = Ku; this.over(s, c);
  };
  Z.over = function (s, c) { var x = this.ovc.getContext('2d'), W = s.w, H = s.h; x.clearRect(0, 0, W, H); x.globalAlpha = 1; if (s.napisi !== false) this.labels(x, s, c, s.k || 1); };
  Z.labels = function (x, s, c, k) {
    var W = s.w, H = s.h, box = [], S = this, L = [], fs = (W < 560 * k ? 12 : 13.5) * k * (s.pis || 1), dal = sst(60, 240, s.kam.d), max = W < 560 * k ? 13 : 30, M = s.k ? 1 : 1;
    (this.Ku || []).forEach(function (q) { var p = S.proj(c, q.x, q.y, q.z + q.v * .45, W, H), r = q.v * c.px / p[2]; if (p[2] > 0) box.push([p[0] - r * .30, p[1] - r * .42, p[0] + r * .30, p[1] + r * .46]); });
    this.kraji.forEach(function (q, i) {
      var me = i === s.moj; if (s.napisi === 'moj' && !me) return; var X = S.K[i][0], Y = S.K[i][1], h = S.hz(X, Y) + .1, p = S.proj(c, X, Y, h, W, H); if (p[2] < 1.5 || p[0] < 8 * k || p[0] > W - 8 * k || p[1] < (s.vrh || 30) * k || p[1] > H - (s.dno || 10) * k) return;
      var a = me ? 1 : mix(sst(150, 40, p[2]), sst(4000, 12000, q.preb), dal); if (!me) a = sst(.28, .62, a); if (a < .1) return; var za = s.F >= S.prihod(X, Y); L.push({ q: q, x: p[0], y: p[1], a: a, me: me, st: !za ? 0 : S.zime && S.zime[i] ? 1 : 2, w: (me ? 1e9 : 0) + a * 1e5 + q.preb * mix(1.2, 3, dal), X: X, Y: Y, h: h });
    });
    L.sort(function (a, b) { return b.w - a.w; }); x.textBaseline = 'middle'; x.textAlign = 'left'; x.lineJoin = 'round'; var n = 0, BA = ['#ffffff', '#8fc4ff', '#c9f27a'];
    L.forEach(function (l) {
      if (n >= max && !l.me) return; var T = l.q.ime; x.font = (l.me ? '700 ' : '600 ') + fs * (l.me ? 1.3 : 1) + 'px Inter,system-ui,sans-serif'; var w = x.measureText(T).width, h = fs * 1.4, bx = l.x + 7 * k, by = l.y - fs * .9; if (bx + w > W - 6 * k) bx = l.x - 7 * k - w;
      if (!l.me && box.some(function (b) { return bx < b[2] + 7 * k && bx + w > b[0] - 7 * k && by - h / 2 < b[3] && by + h / 2 > b[1]; })) return; if (!l.me && !S.vidno(c, l.X, l.Y, l.h)) return; n++; box.push([bx, by - h / 2, bx + w, by + h / 2]); x.globalAlpha = l.a;
      if (l.me) { x.strokeStyle = '#ffd766'; x.lineWidth = 2.4 * k; x.beginPath(); x.arc(l.x, l.y, (8 + 2.5 * Math.sin(s.t * 3)) * k, 0, 7); x.stroke(); by -= 9 * k; }
      x.fillStyle = BA[l.st]; x.strokeStyle = 'rgba(10,26,30,.75)'; x.lineWidth = 1.6 * k; x.beginPath(); x.arc(l.x, l.y, (l.me ? 4 : 2.8) * k, 0, 7); x.stroke(); x.fill(); if (s.napisi === 'moj') { x.globalAlpha = 1; return; }
      x.strokeStyle = 'rgba(8,24,30,.72)'; x.lineWidth = 3.4 * k; x.strokeText(T, bx, by); x.fillStyle = l.st === 2 ? '#f2ffd6' : '#fff'; x.fillText(T, bx, by); x.globalAlpha = 1;
    });
  };
  root.KurentiPrizor = { Prizor: Prizor, wx: wx, wy: wy, OKVIR: OKVIR, HMAX: HMAX, EX: EX, B: B, PTUJ: PTUJ, SKUPINE: SKUPINE, doseg: doseg, prihod: prihod };
})(typeof window !== 'undefined' ? window : globalThis);
