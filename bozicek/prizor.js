/* /bozicek/ — prizor: nočni 3D let nad Slovenijo (WebGL brez knjižnic) in vektorska vprega na 2D platnu.
   Izris je deterministična funkcija stanja: isti `render(s)` poganja stran, sliko za deljenje in posnetek MP4.
   Podlaga: tools/build_bozicek_relief.py. Logika časa in vremena je v let.js. */
(function (root) {
  'use strict';
  var OKVIR = [12.5, 45.0, 17.5, 47.75];     // isti kot v build_bozicek_relief.py (test)
  var HMAX = 3800, EX = 2.6;                 // pretiravanje višin v prizoru
  var KX = 111.32 * Math.cos(46.375 * Math.PI / 180), KY = 111.32, LON = 15, LAT = 46.1;
  var ZF = 13, ZC = 9.2;                     // višina leta in oblakov v prizoru (km · pretiravanje)
  var LUNA = norm([.150, .97, .088]);
  function wx(lon) { return (lon - LON) * KX; }
  function wy(lat) { return (lat - LAT) * KY; }
  function norm(v) { var l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; }
  function mix(a, b, t) { return a + (b - a) * t; }
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function sst(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function rnd(i, s) { var x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); }

  /* ── senčilniki ── */
  var P = 'precision highp float;\n';
  var FOG = 'uniform vec3 uEye;uniform float uFog;\n' +
    'vec3 fogc(vec3 d){float m=max(dot(normalize(d),vec3(' + LUNA.map(f).join(',') + ')),0.);return vec3(.016,.036,.092)+vec3(.20,.24,.30)*pow(m,34.)*.62+vec3(.045,.066,.105)*pow(m,6.);}\n' +
    'vec3 haze(vec3 c,vec3 w){vec3 d=w-uEye;float l=length(d);float a=1.-exp(-pow(l*uFog,1.7));return mix(c,fogc(d),clamp(a,0.,1.));}\n';
  function f(x) { return x.toFixed(4); }
  var VS_T = P + 'attribute vec2 a;uniform mat4 uM;uniform sampler2D uH;uniform vec4 uB;uniform vec3 uEye;varying vec2 v;varying vec3 w;\n' +
    'void main(){v=a;float h=texture2D(uH,a).r;h=h*h*' + f(HMAX / 1000 * EX) + ';vec2 p=vec2(mix(uB.x,uB.z,a.x),mix(uB.w,uB.y,a.y));vec2 e=p-uEye.xy;w=vec3(p,h-dot(e,e)*.00016);gl_Position=uM*vec4(w,1.);}';
  var FS_T = P + FOG + 'uniform sampler2D uT,uG,uN;varying vec2 v;varying vec3 w;\n' +
    'void main(){vec3 c=texture2D(uT,v).rgb;float q=length(w-uEye);float dt=(texture2D(uN,w.xy*.041).r-.5)*.55+(texture2D(uN,w.xy*.137+.4).r-.5)*.75+(texture2D(uN,w.xy*.41+.2).r-.5)*.6;c*=1.+dt*.55*exp(-q*.011);c=c*c;c=c*mix(.62,1.75,smoothstep(.02,.42,c.b))*vec3(.70,.90,1.20);vec3 g=texture2D(uG,v).rgb;float l=dot(c,vec3(.3,.5,.2));\n' +
    'c+=g*vec3(1.,.50,.16)*(.055+4.2*l);\n' +
    'float e=smoothstep(0.,.20,min(min(v.x,1.-v.x),min(v.y,1.-v.y)));c=haze(c,w);c=mix(fogc(w-uEye),c,e);gl_FragColor=vec4(sqrt(c),1.);}';
  var VS_Q = 'attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,.9999,1.);}';
  var FS_S = P + FOG + 'uniform vec3 uR,uU,uF;uniform vec2 uA;uniform float uTime;uniform sampler2D uL;varying vec2 v;\n' +
    'float h(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}\n' +
    'void main(){vec3 d=normalize(uF+uR*v.x*uA.x+uU*v.y*uA.y);vec3 L=vec3(' + LUNA.map(f).join(',') + ');float m=max(dot(d,L),0.);\n' +
    'float up=max(d.z,0.);vec3 c=mix(vec3(.012,.028,.082),vec3(.0022,.0055,.021),smoothstep(0.,.36,up));c=mix(fogc(d),c,smoothstep(-.03,.15,d.z));\n' +
    'c+=vec3(.42,.52,.70)*pow(m,420.)*.42+vec3(.10,.15,.26)*pow(m,46.)*.60;\n' +
    'vec3 q=d*150.;vec3 i=floor(q);float r=h(i);if(r>.964&&d.z>.015){vec3 o=vec3(h(i+3.),h(i+7.),h(i+11.))*.6+.2;float s=length(q-i-o);float b=(r-.964)/.036;' +
    'float tw=.7+.3*sin(uTime*(1.+4.*o.x)+o.y*40.);c+=mix(vec3(.75,.86,1.),vec3(1.,.88,.7),step(.8,o.z*1.25))*smoothstep(.20+.10*b,.0,s)*(.20+1.3*b*b*b)*tw*smoothstep(.015,.12,d.z);}\n' +
    'vec2 lc=vec2(dot(L,uR),dot(L,uU))/dot(L,uF);vec2 k=(v*uA-lc)/.054;float R=length(k);\n' +
    'if(m>.9){vec3 t=texture2D(uL,vec2(.5+k.x*.5,.5-k.y*.5)).rgb;float al=smoothstep(1.,.965,R);c=mix(c,t*t*vec3(1.24,1.20,1.10),al);}\n' +
    'gl_FragColor=vec4(sqrt(c),1.);}';
  var VS_P = P + 'attribute vec3 a;attribute vec4 b;attribute vec3 k;uniform mat4 uM;uniform vec3 uEye;uniform float uPx,uMin,uFl,uTime,uDim;varying vec4 c;varying float vS;\n' +
    'void main(){vec2 e=a.xy-uEye.xy;vec4 p=uM*vec4(a.xy,a.z-dot(e,e)*.00016,1.);float on=smoothstep(0.,.35,uMin-b.y);float fl=on*exp(-max(uMin-b.y,0.)/uFl);\n' +
    'float tw=.82+.18*sin(uTime*(1.5+3.*b.z)+b.z*60.);vec3 warm=mix(mix(vec3(1.,.55,.17),vec3(1.,.78,.44),b.z),k,step(0.001,k.r+k.g+k.b));\n' +
    'c=vec4(mix(vec3(.30,.42,.62)*uDim,warm*(1.+1.8*fl),on),mix(.30,tw,on));float s=b.x*(mix(.62,1.,on)+1.5*fl);gl_PointSize=clamp(s*uPx/p.w,1.6,150.);vS=clamp((s*uPx/p.w)/1.6,0.,1.);gl_Position=p;}';
  var FS_P = P + 'varying vec4 c;varying float vS;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float g=exp(-d*d*30.)*.95+exp(-d*d*5.)*.17*(1.-d);gl_FragColor=vec4(c.rgb*g*c.a*vS,1.);}';
  var VS_C = P + 'attribute vec2 a;uniform mat4 uM;uniform vec4 uB;uniform float uZ;uniform vec3 uEye;varying vec2 v;varying vec3 w;void main(){v=a;vec2 p=vec2(mix(uB.x,uB.z,a.x),mix(uB.w,uB.y,a.y));vec2 e=p-uEye.xy;w=vec3(p,uZ-dot(e,e)*.00016);gl_Position=uM*vec4(w,1.);}';
  var FS_C = P + FOG + 'uniform sampler2D uN,uK,uG;uniform vec2 uO;uniform float uTh,uAl;uniform vec3 uS;varying vec2 v;varying vec3 w;\n' +
    'float n(vec2 p){return texture2D(uN,p*.0095+uO).r*.60+texture2D(uN,p*.027+uO*1.7+.3).r*.27+texture2D(uN,p*.071+uO*2.3+.7).r*.13;}\n' +
    'void main(){float k=texture2D(uK,v).r;float a=n(w.xy);float t=mix(.80,.44,k)+uTh;float d=smoothstep(t,t+.24,a);if(d<.004)discard;\n' +
    'float l=n(w.xy+vec2(1.6,4.2))-a;float s=clamp(.52-l*3.4,0.,1.);vec3 g=texture2D(uG,v).rgb;vec3 c=mix(vec3(.030,.058,.125),vec3(.30,.40,.56),s*s)+g*g*vec3(1.,.56,.24)*.30;\n' +
    'float r=length((w.xy-uS.xy)*vec2(1.,.8));float near=smoothstep(8.,46.,length(w-uEye));float e=smoothstep(0.,.10,min(min(v.x,1.-v.x),min(v.y,1.-v.y)));\n' +
    'c=haze(c,w);gl_FragColor=vec4(sqrt(c),d*uAl*near*e*mix(.45,1.,smoothstep(6.,34.,r)));}';

  function prog(gl, vs, fs, bind) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (x) {
      var s = gl.createShader(x[0]); gl.shaderSource(s, x[1]); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    });
    bind.forEach(function (n, i) { gl.bindAttribLocation(p, i, n); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (var i = 0; i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
    p.u = u; return p;
  }
  function mul(a, b) { var o = new Float32Array(16); for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) { var s = 0; for (var k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function cnv(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }

  /* ── pomožne teksture ── */
  function noiseTex() {                       // ponovljiv fraktalni šum 256 × 256
    var N = 256, o = new Float32Array(N * N), c = cnv(N, N), x = c.getContext('2d'), im = x.createImageData(N, N), lo = 9, hi = -9, i;
    for (var q = 0, per = 6, am = 1; q < 6; q++, per *= 2, am *= .55) {
      for (var y = 0; y < N; y++) for (var k = 0; k < N; k++) {
        var fx = k / N * per, fy = y / N * per, ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy;
        tx = tx * tx * tx * (tx * (tx * 6 - 15) + 10); ty = ty * ty * ty * (ty * (ty * 6 - 15) + 10);
        var g = function (a, b) { return rnd(((a % per) + per) % per + (((b % per) + per) % per) * 57.3, q + 1); };
        o[y * N + k] += am * mix(mix(g(ix, iy), g(ix + 1, iy), tx), mix(g(ix, iy + 1), g(ix + 1, iy + 1), tx), ty);
      }
    }
    for (i = 0; i < N * N; i++) { lo = Math.min(lo, o[i]); hi = Math.max(hi, o[i]); }
    for (i = 0; i < N * N; i++) { var v = (o[i] - lo) / (hi - lo) * 255; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; }
    x.putImageData(im, 0, 0); return c;
  }
  function moonTex(nc) {                      // polna luna: morja kot vsota pik z nazobčanim robom, Tycho z žarki
    var S = 512, c = cnv(S, S), x = c.getContext('2d'), im = x.createImageData(S, S), N = nc.getContext('2d').getImageData(0, 0, 256, 256).data, i, q;
    var MR = [[-.30, -.46, .27, .24, 1], [.17, -.40, .16, .15, 1], [.33, -.13, .21, .16, 1], [.60, -.27, .09, .12, 1], [-.60, -.12, .17, .38, .85], [-.17, .32, .20, .14, .75], [-.46, .37, .09, .09, .9], [.54, .09, .12, .17, .9], [.35, .23, .08, .08, .8], [-.05, -.78, .42, .045, .6], [-.20, -.04, .22, .11, .7], [-.38, .12, .18, .16, .6]];
    var px = function (a, b) { return N[((b & 255) * 256 + (a & 255)) * 4] / 255; }, nz = function (u, v, f) { u *= f; v *= f; var a = Math.floor(u), b = Math.floor(v); u -= a; v -= b; return mix(mix(px(a, b), px(a + 1, b), u), mix(px(a, b + 1), px(a + 1, b + 1), u), v); }, tx = -.10, ty = .68;
    for (var j = 0; j < S; j++) for (i = 0; i < S; i++) {
      var X = i / S * 2 - 1, Y = j / S * 2 - 1, R = Math.hypot(X, Y), n1 = nz(i, j, .42), n2 = nz(i + 90, j + 40, 1.3), n3 = nz(i + 11, j + 170, 3.1), w = 0, xx = X + (n1 - .5) * .16, yy = Y + (n2 - .5) * .13;
      for (q = 0; q < MR.length; q++) { var m = MR[q], dx = (xx - m[0]) / m[2], dy = (yy - m[1]) / m[3]; w += m[4] * Math.exp(-(dx * dx + dy * dy) * 1.05); }
      var M = sst(.26, .72, w + (n2 - .5) * .34) * (.72 + .28 * n1), L = .93 + (n3 - .5) * .13 + (n2 - .5) * .10, tt = Math.hypot(X - tx, Y - ty), an = Math.atan2(Y - ty, X - tx);
      L += Math.exp(-tt * 2.4) * .16 * Math.pow(Math.max(0, Math.sin(an * 5 + n1 * 5) * .5 + .5), 3) + Math.exp(-Math.pow(tt / .035, 2)) * .16; L *= 1 - .20 * Math.pow(Math.min(1, R), 6);
      var o = (j * S + i) * 4; im.data[o] = 255 * cl(mix(L, L * .62, M), 0, 1); im.data[o + 1] = 255 * cl(mix(L * .975, L * .625, M), 0, 1); im.data[o + 2] = 255 * cl(mix(L * .90, L * .645, M), 0, 1); im.data[o + 3] = 255;
    }
    x.putImageData(im, 0, 0); return c;
  }

  /* ── vprega: izrisani 3D-modeli (tools/bozicek_vprega.py), sličice v mreži ── */
  var ENM = 76, FR = 12;                       // enot risbe na meter; sličic galopa
  var JEL = { w: 398, h: 350, n: 12, st: 4, m: 170, a: [203.9, 175.2], ovr: [258.2, 187.8], zad: [69.6, 165.0], nos: [[332.8, 140.0], [333.8, 143.1], [334.3, 146.2], [334.2, 148.3], [333.6, 148.9], [332.4, 147.9], [331.0, 145.5], [329.7, 142.4], [329.0, 139.4], [329.2, 137.2], [330.1, 136.6], [331.4, 137.5]] }, SANI = { w: 551, h: 464, n: 6, st: 3, m: 190, a: [275.5, 306.6], roka: [351.8, 232.9], luc: [499.5, 218.4], vlek: [469.1, 371.8] };
  function Vprega(jel, sani) { this.k = 0; this.J = mips(jel); this.S = mips(sani); }
  function mips(im) { var o = [im], w = im.width, h = im.height; for (var i = 0; i < 2; i++) { w = Math.round(w / 2); h = Math.round(h / 2); var c = cnv(w, h), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(o[i], 0, 0, w, h); o.push(c); } return o; }
  Vprega.prototype.get = function (k) {        // pomanjšava na velikost zaslona se naredi enkrat, ne na vsako sličico
    k = Math.ceil(k * 12) / 12; if (k === this.k) return this; this.k = k;
    var red = function (M, O) { var z = ENM * k / O.m, m = z < .25 ? 2 : z < .5 ? 1 : 0, c = cnv(Math.max(1, Math.round(M[0].width * z)), Math.max(1, Math.round(M[0].height * z))), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(M[m], 0, 0, c.width, c.height); return c; };
    var j = red(this.J, JEL), d = cnv(j.width, j.height), x = d.getContext('2d'); x.drawImage(j, 0, 0); x.globalCompositeOperation = 'source-atop'; x.fillStyle = 'rgba(9,16,40,.40)'; x.fillRect(0, 0, d.width, d.height);   // drugi jelen v paru je v senci
    this.j = [j, d]; this.s = red(this.S, SANI); return this;
  };
  function slicica(x, c, O, i) {               // i-ta sličica; izhodišče je sidro modela, enote risbe
    var w = c.width / O.st, h = c.height / Math.ceil(O.n / O.st), e = ENM / O.m; x.drawImage(c, i % O.st * w, Math.floor(i / O.st) * h, w, h, -O.a[0] * e, -O.a[1] * e, O.w * e, O.h * e);
  }
  function tocka(O, p) { return [(p[0] - O.a[0]) * ENM / O.m, (p[1] - O.a[1]) * ENM / O.m]; }
  function glow(r, g, b) { var c = cnv(64, 64), x = c.getContext('2d'), q = x.createRadialGradient(32, 32, 0, 32, 32, 32), s = r + ',' + g + ',' + b; q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.14, 'rgba(' + s + ',.9)'); q.addColorStop(.4, 'rgba(' + s + ',.22)'); q.addColorStop(1, 'rgba(' + s + ',0)'); x.fillStyle = q; x.fillRect(0, 0, 64, 64); return c; }

  /* ── prizor ── */
  function Prizor(glc, ovc, D, img) {         // D: {kraji:[[ime,lat,lon,m,preb,min]], oblaki(min)->[[x,y,k]], pot(min)->[x,y]}
    var gl = null, o = { antialias: true, alpha: false, powerPreference: 'high-performance' }; gl = glc.getContext('webgl2', o) || glc.getContext('webgl', o); if (!gl) throw new Error('webgl');
    if (!gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)) throw new Error('vtf');
    this.gl = gl; this.g2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext; this.glc = glc; this.ovc = ovc; this.D = D; this.vpr = new Vprega(img.jeleni, img.sani);
    this.B = [wx(OKVIR[0]), wy(OKVIR[1]), wx(OKVIR[2]), wy(OKVIR[3])];
    this.pT = prog(gl, VS_T, FS_T, ['a']); this.pS = prog(gl, VS_Q, FS_S, ['a']); this.pP = prog(gl, VS_P, FS_P, ['a', 'b', 'k']); this.pC = prog(gl, VS_C, FS_C, ['a']);
    this.tT = this.tex(img.teren, true); this.tH = this.tex(img.visine); var nt = noiseTex(); this.tN = this.tex(nt, true, true); this.tL = this.tex(moonTex(nt), true);
    this.gc = cnv(512, 408); this.gx = this.gc.getContext('2d'); this.tG = this.tex(this.gc); this.gN = -1;
    this.kc = cnv(40, 32); this.tK = this.tex(this.kc); this.kM = -1;
    this.readH(img.visine); this.mesh(); this.towns();
    this.sp = { gold: glow(255, 206, 110), white: glow(200, 225, 255), red: glow(255, 60, 40) };
  }
  var Z = Prizor.prototype;
  Z.tex = function (src, mip, rep) {
    var gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    var max = gl.getParameter(gl.MAX_TEXTURE_SIZE), g2 = this.g2, pot = function (n) { return g2 || (n & (n - 1)) === 0; };
    if (typeof screen !== 'undefined' && Math.min(screen.width, screen.height) < 700) max = Math.min(max, 2048);   // telefon: manj pomnilnika
    if (mip && !pot(src.width) || src.width > max) { var c = cnv(Math.min(2048, max), g2 ? Math.round(Math.min(2048, max) * src.height / src.width) : Math.min(2048, max)), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(src, 0, 0, c.width, c.height); src = c; }
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src);
    var ok = pot(src.width) && pot(src.height);
    if (mip && ok) { gl.generateMipmap(gl.TEXTURE_2D); var e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameteri(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(e.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip && ok ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    var wr = rep && ok ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr); return t;
  };
  Z.readH = function (im) { var c = cnv(im.width, im.height), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); this.hd = x.getImageData(0, 0, c.width, c.height); };
  Z.hz = function (lon, lat) {                // višina terena v prizoru
    var d = this.hd, u = cl((lon - OKVIR[0]) / (OKVIR[2] - OKVIR[0]), 0, 1), v = cl((OKVIR[3] - lat) / (OKVIR[3] - OKVIR[1]), 0, 1), i = Math.round(v * (d.height - 1)) * d.width + Math.round(u * (d.width - 1)), h = d.data[i * 4] / 255;
    return h * h * HMAX / 1000 * EX;
  };
  Z.mesh = function () {
    var gl = this.gl, big = this.g2 || gl.getExtension('OES_element_index_uint'), nx = big ? 480 : 250, ny = big ? 384 : 200, v = new Float32Array((nx + 1) * (ny + 1) * 2), I = new (big ? Uint32Array : Uint16Array)(nx * ny * 6), k = 0, i, j;
    for (j = 0; j <= ny; j++) for (i = 0; i <= nx; i++) { v[k++] = i / nx; v[k++] = j / ny; }
    for (k = 0, j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; I[k++] = a; I[k++] = b; I[k++] = a + 1; I[k++] = a + 1; I[k++] = b; I[k++] = b + 1; }
    this.bV = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
    this.bI = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); this.nI = I.length; this.tI = big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
    var cx = 40, cy = 32, cvb = new Float32Array((cx + 1) * (cy + 1) * 2), cib = new Uint16Array(cx * cy * 6);   // oblaki so gladki: redka mreža zadošča
    for (k = 0, j = 0; j <= cy; j++) for (i = 0; i <= cx; i++) { cvb[k++] = i / cx; cvb[k++] = j / cy; }
    for (k = 0, j = 0; j < cy; j++) for (i = 0; i < cx; i++) { var m = j * (cx + 1) + i, n = m + cx + 1; cib[k++] = m; cib[k++] = n; cib[k++] = m + 1; cib[k++] = m + 1; cib[k++] = n; cib[k++] = n + 1; }
    this.cV = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.cV); gl.bufferData(gl.ARRAY_BUFFER, cvb, gl.STATIC_DRAW); this.cI = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.cI); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, cib, gl.STATIC_DRAW); this.nC = cib.length;
    this.bQ = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  };
  Z.towns = function () {                     // lučke: razporeditev okoli središča kraja je ponazoritev, število raste s prebivalci
    var o = [], self = this, BAR = [[1, .20, .16], [.25, 1, .42], [.35, .62, 1], [1, .92, .74]];
    this.D.kraji.forEach(function (k, q) {
      var p = k[4] || 250, n = Math.round(cl(5 + Math.pow(p, .52) * .62, 7, 430)), R = cl(.42 + Math.pow(p, .42) * .030, .5, 6.2);
      for (var i = 0; i < n; i++) {
        var a = rnd(i, q + 1) * 6.283, r = R * Math.pow(rnd(i, q + 2.5), .75) * (.45 + .85 * rnd(Math.floor(a * 1.6), q + 5)), la = k[1] + Math.sin(a) * r / KY, lo = k[2] + Math.cos(a) * r / KX;
        if (i === 0) { la = k[1]; lo = k[2]; }
        var c = i && rnd(i, q + 8) > .80 ? BAR[Math.floor(rnd(i, q + 9) * 4)] : [0, 0, 0];
        o.push(wx(lo), wy(la), self.hz(lo, la) + .12, (i ? .62 + .62 * Math.pow(rnd(i, q + 3), 3) : 1.5 + Math.min(1.6, Math.pow(p, .28) * .10)), k[5] + (i ? (r / R - .3) * .55 : -.05), rnd(i, q + 4), 0, c[0], c[1], c[2]);
      }
    });
    var gl = this.gl; this.bP = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bP); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(o), gl.STATIC_DRAW); this.nP = o.length / 10;
  };
  Z.glowMap = function (min) {                // topla svetloba že obiskanih krajev na terenu in oblakih
    var n = 0, K = this.D.kraji, x = this.gx, W = 512, H = 408, S = this; while (n < K.length && K[n][5] <= min) n++;
    if (n === this.gN) return; if (n < this.gN || this.gN < 0) { x.globalCompositeOperation = 'source-over'; x.fillStyle = '#000'; x.fillRect(0, 0, W, H); this.gN = 0; }
    x.globalCompositeOperation = 'lighter';
    for (var i = this.gN; i < n; i++) { var k = K[i], u = (k[2] - OKVIR[0]) / (OKVIR[2] - OKVIR[0]) * W, v = (OKVIR[3] - k[1]) / (OKVIR[3] - OKVIR[1]) * H, r = cl(3.2 + Math.pow(k[4] || 250, .36) * .20, 4, 23), g = x.createRadialGradient(u, v, 0, u, v, r), a = cl(.34 + Math.pow(k[4] || 250, .2) * .045, .4, .95);
      g.addColorStop(0, 'rgba(255,255,255,' + a + ')'); g.addColorStop(.35, 'rgba(255,255,255,' + a * .36 + ')'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(u - r, v - r, 2 * r, 2 * r); }
    this.gN = n; var gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, S.tG); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, this.gc);
  };
  Z.cloudMap = function (min) {               // oblačnost iz napovedi (0–1), vsakih 5 minut leta
    var m = Math.round(min / 5); if (m === this.kM) return; this.kM = m; var W = 40, H = 32, x = this.kc.getContext('2d'), im = x.createImageData(W, H), P = this.D.oblaki(m * 5);
    for (var j = 0; j < H; j++) for (var i = 0; i < W; i++) { var X = mix(this.B[0], this.B[2], (i + .5) / W), Y = mix(this.B[3], this.B[1], (j + .5) / H), s = 0, w = 0;
      for (var q = 0; q < P.length; q += 2) { var a = P[q][0] - X, b = P[q][1] - Y, d = 1 / Math.pow(a * a + b * b + 60, 1.6); s += d * P[q][2]; w += d; }
      var o = (j * W + i) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = 255 * s / w; im.data[o + 3] = 255; }
    x.putImageData(im, 0, 0); var gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, this.tK); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, this.kc);
  };
  Z.camera = function (s) {                   // s.ov: 0 od blizu … 1 vsa Slovenija
    var W = s.w, H = s.h, as = W / H, ov = sst(0, 1, s.ov), t = this.D.kam(s.min), dn = s.d || 104, port = cl((1.25 - as) / .65, 0, 1);
    var fv = mix(mix(40, 50, port), 38, ov) * Math.PI / 180, ty = Math.tan(fv / 2), tx = ty * as;
    var Do = Math.max(292 / (2 * tx), 214 / (2 * ty)) * 1.06, sw = Math.sin(s.t * .07) * .05;
    var dx_ = this.D.smer(s.min), lead = dx_ / Math.sqrt(dx_ * dx_ + .05) * dn * tx * mix(.37, .42, port);   // cela vprega v kadru tudi takoj po ovinku
    var eN = [t[0] + lead - dn * .10 + Math.sin(sw) * dn, t[1] - dn * mix(.98, 1.06, port), ZF + dn * mix(.205, .24, port)], fN = norm([.10 - sw * .9, 1, mix(-.150, -.185, port)]);
    var p = mix(1.02, 1.22, port), eO = [-4, wy(46.10) - Math.cos(p) * Do, Math.sin(p) * Do], po = p - .085 * port, fO = norm([0, Math.cos(po), -Math.sin(po)]);
    // prehod: oddaljevanje je enakomerno za oko, smer pogleda pa se popravi tako, da sani na zaslonu drsijo premo med obema legama (sicer uidejo iz kadra)
    var k = ov, q = Math.log(Do / dn), ke = (Math.exp(q * k) - 1) / (Math.exp(q) - 1), e = [mix(eN[0], eO[0], ke), mix(eN[1], eO[1], ke), mix(eN[2], eO[2], ke)], F, R, U, n = 1, fr = 1400;
    var os = function (f) { F = f; R = norm(cross(F, [0, 0, 1])); U = cross(R, F); }, kje = function (o) { var a = t[0] - o[0], b = t[1] - o[1], c = ZF - (a * a + b * b) * .00016 - o[2], z = a * F[0] + b * F[1] + c * F[2]; return [(a * R[0] + b * R[1]) / z, (a * U[0] + b * U[1] + c * U[2]) / z]; };
    os(fN); if (k > 0) {
      var sN = kje(eN), sO, c, i; os(fO); sO = kje(eO);
      if (k < 1) { os(norm([t[0] - e[0], t[1] - e[1], ZF - e[2]])); for (i = 0; i < 8; i++) { c = kje(e); var gx = c[0] - mix(sN[0], sO[0], k), gy = c[1] - mix(sN[1], sO[1], k); os(norm([F[0] + R[0] * gx + U[0] * gy, F[1] + R[1] * gx + U[1] * gy, F[2] + U[2] * gy])); } }
    }
    var V = new Float32Array([R[0], U[0], -F[0], 0, R[1], U[1], -F[1], 0, R[2], U[2], -F[2], 0, -(R[0] * e[0] + R[1] * e[1] + R[2] * e[2]), -(U[0] * e[0] + U[1] * e[1] + U[2] * e[2]), F[0] * e[0] + F[1] * e[1] + F[2] * e[2], 1]);
    var Pm = new Float32Array([1 / tx, 0, 0, 0, 0, 1 / ty, 0, 0, 0, 0, -(fr + n) / (fr - n), -1, 0, 0, -2 * fr * n / (fr - n), 0]);
    return { M: mul(Pm, V), e: e, F: F, R: R, U: U, A: [tx, ty], px: H / (2 * ty), ov: ov, fog: mix(.0050, .00105, ov) };
  };
  Z.proj = function (c, x, y, z, W, H) {
    var a = x - c.e[0], b = y - c.e[1], M = c.M; z -= (a * a + b * b) * .00016; var q = M[3] * x + M[7] * y + M[11] * z + M[15];
    return [((M[0] * x + M[4] * y + M[8] * z + M[12]) / q * .5 + .5) * W, (.5 - (M[1] * x + M[5] * y + M[9] * z + M[13]) / q * .5) * H, q];
  };
  Z.bind = function (p, l) { var gl = this.gl; l.forEach(function (x, i) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x[1]); gl.uniform1i(p.u[x[0]], i); }); gl.activeTexture(gl.TEXTURE0); };

  /* s: {min, t (s), v (minut leta na sekundo), ov, d, w, h (točke zaslona), k (gostota), moj (indeks), napisi} */
  Z.render = function (s) {
    var gl = this.gl, W = s.w, H = s.h, c = this.camera(s), B = this.B, u, i, p; this.c = c;
    var gs = s.gs || 1, GW = Math.round(W * gs), GH = Math.round(H * gs); if (this.glc.width !== GW || this.glc.height !== GH) { this.glc.width = GW; this.glc.height = GH; } if (this.ovc.width !== W || this.ovc.height !== H) { this.ovc.width = W; this.ovc.height = H; }
    this.glowMap(s.min); this.cloudMap(s.min);
    gl.viewport(0, 0, GW, GH); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.enableVertexAttribArray(0); gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2);
    var com = function (p) { u = p.u; gl.useProgram(p); if (u.uEye) gl.uniform3fv(u.uEye, c.e); if (u.uFog) gl.uniform1f(u.uFog, c.fog); if (u.uM) gl.uniformMatrix4fv(u.uM, false, c.M); if (u.uB) gl.uniform4fv(u.uB, B); if (u.uTime) gl.uniform1f(u.uTime, s.t); };
    com(this.pS); gl.uniform3fv(u.uR, c.R); gl.uniform3fv(u.uU, c.U); gl.uniform3fv(u.uF, c.F); gl.uniform2fv(u.uA, c.A); this.bind(this.pS, [['uL', this.tL]]);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bQ); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST); com(this.pT); this.bind(this.pT, [['uH', this.tH], ['uT', this.tT], ['uG', this.tG], ['uN', this.tN]]);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bV); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bI); gl.drawElements(gl.TRIANGLES, this.nI, this.tI, 0);
    gl.enable(gl.BLEND); gl.depthMask(false);
    // lučke
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR); com(this.pP); gl.uniform1f(u.uPx, c.px * gs * mix(1, 1.9, c.ov)); gl.uniform1f(u.uMin, s.min); gl.uniform1f(u.uFl, cl((s.v || .02) * 1.1, .25, 5)); gl.uniform1f(u.uDim, mix(1, .8, c.ov));
    gl.enableVertexAttribArray(1); gl.enableVertexAttribArray(2); gl.bindBuffer(gl.ARRAY_BUFFER, this.bP); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 40, 0); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 40, 12); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 40, 28);
    gl.drawArrays(gl.POINTS, 0, this.nP); gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2);
    // oblaki v štirih plasteh
    var P0 = this.D.pot(s.min); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE); com(this.pC); this.bind(this.pC, [['uN', this.tN], ['uK', this.tK], ['uG', this.tG]]);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.cV); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.cI); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.uniform2f(u.uO, s.t * .00035 + s.min * .0011, -s.min * .0016); gl.uniform3f(u.uS, P0[0], P0[1], ZF);
    for (i = 0; i < 4; i++) { gl.uniform1f(u.uZ, ZC - 1.1 + i * .62); gl.uniform1f(u.uTh, .02 + i * .052); gl.uniform1f(u.uAl, mix(.30, .13, c.ov)); gl.drawElements(gl.TRIANGLES, this.nC, gl.UNSIGNED_SHORT, 0); }
    gl.depthMask(true); gl.disable(gl.BLEND);
    this.over(s, c, P0);
  };
  Z.over = function (s, c, P0) {              // napisi, sled, vprega
    var x = this.ovc.getContext('2d'), W = s.w, H = s.h, k = s.k || 1, D = this.D, S = this, i, a, p; x.clearRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
    var g = x.createRadialGradient(W / 2, H * .5, Math.min(W, H) * .42, W / 2, H * .5, Math.hypot(W, H) * .60); g.addColorStop(0, 'rgba(2,5,14,0)'); g.addColorStop(1, 'rgba(2,5,14,.62)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    // sled: preletena pot
    var from = c.ov > .3 ? D.start : Math.max(D.start, s.min - 26), n = c.ov > .3 ? 780 : 120, z = ZF - 1.6; x.lineCap = 'round';
    x.lineCap = 'butt'; x.lineJoin = 'round'; var Q = [], G = c.ov > .3 ? 26 : 30;
    for (i = 0; i <= n; i++) { a = D.pot(mix(from, Math.max(from, s.min), i / n)); Q.push(this.proj(c, a[0], a[1], z, W, H)); }
    for (var q = 0; q < G; q++) { var i0 = Math.floor(q / G * n), i1 = Math.floor((q + 1) / G * n), e = (q + 1) / G, al = mix(Math.pow(e, 2.2) * .42, .30 + .55 * Math.pow(e, 7), c.ov); p = Q[i1]; if (p[2] < 3 || Q[i0][2] < 3) continue;
      [[5, .10], [1, 1]].forEach(function (h) { x.strokeStyle = 'rgba(255,205,112,' + (al * h[1]).toFixed(3) + ')'; x.lineWidth = Math.max(.8 * k, c.px / p[2] * mix(.30 * Math.pow(e, 1.5), .85, c.ov)) * h[0]; x.beginPath(); for (i = i0; i <= i1; i++) x.lineTo(Q[i][0], Q[i][1]); x.stroke(); }); }
    if (s.napisi !== false) this.labels(x, s, c, k);
    // velikost vprege: na vsej karti ostane vidna
    var as_ = W / H, pc = this.proj(c, P0[0], P0[1], ZF, W, H), un = mix(c.px / pc[2] * .088 * ((s.d || 104) / 104) * (as_ < 1 ? .82 : 1.2) * (s.vec || 1), Math.min(W, H) / 1650, c.ov), al0 = sst(D.start - 9, D.start - 6, s.min);
    x.globalAlpha = al0; this.team(x, s, c, Math.min(un, W / 960), W, H, P0); x.globalAlpha = 1;
  };
  Z.team = function (x, s, c, un, W, H, P0) {
    var D = this.D, S = this, t = s.t, tb = s.tb == null ? t : s.tb, i, sc = this.proj(c, P0[0], P0[1], ZF, W, H), kmu = sc[2] / c.px * un;   // km na enoto risbe
    // vsaka žival leži na (zglajeni) poti pred sanmi, zato se vprega v ovinku upogne
    var A = D.pot(s.min - .4), Bp = D.pot(s.min + .4), v = Math.hypot(Bp[0] - A[0], Bp[1] - A[1]) / .8 || 1;
    var at = function (u) { var q = D.pot(s.min + u * kmu / v), h = Math.sin(tb * 1.3 - u * .012) * 5 * un; var r = S.proj(c, q[0], q[1], ZF, W, H); return [r[0], r[1] + h]; };
    var rows = [[606, 2, 1], [482, 0, 0], [378, 0, 0], [274, 0, 0], [170, 0, 0]], pts = [], sl = at(0), q0;
    // širina na zaslonu ne sme biti krajša od risbe: ob vožnji proti severu ali jugu se vrsta raztegne vstran
    var dirx = D.smer(s.min), sx = dirx / Math.sqrt(dirx * dirx + .035), sg = sx < 0 ? -1 : 1, fb = Math.max(.55, Math.abs(sx));
    // obrat smeri traja .9 s ne glede na hitrost predvajanja: vprega zavije proti gledalcu, namesto da bi se v hipu prezrcalila; mirujoča slika (s.mir) je vedno od strani
    var dd_ = (D.smer(s.min + .02) - D.smer(s.min - .02)) / .04, ob = s.mir ? 1 : Math.abs(dirx) < 1e-9 ? 0 : sst(0, 1, Math.min(1, Math.abs(dirx) / (Math.abs(dd_) * Math.min(3, s.v || .02) * .45 + 1e-9))), fs = Math.max(.2, fb * ob) * sg;
    var off = [], lo = 0; for (i = 4; i >= 0; i--) { q0 = at(rows[i][0]); var dd = (q0[0] - sl[0]) * sg, mn = lo + (i === 4 ? 140 : 90) * un * fb; lo = Math.max(mn, Math.min(dd, lo + (mn - lo) * 1.24)); off[i] = lo * sg; }
    var lim = Math.max(.7, Math.min(1, ((sg > 0 ? W - sl[0] : sl[0]) - 122 * un * fb) / lo)); off = off.map(function (o) { return o * lim * ob; });   // Rudolf ne gre čez rob
    rows.forEach(function (r, n) { var q = at(r[0]), dx = off[n]; pts.push([sl[0] + dx, mix(q[1], sl[1] - r[0] * un * .035, .55) + (1 - ob) * r[0] * un * .22]); });
    var V = this.vpr.get(Math.max(.12, un)), ang = function (a, b) { return cl(Math.atan2(b[1] - a[1], (b[0] - a[0]) * sg), -.42, .42) * ob; };
    // mehak sij pod vprego
    if (s.tb == null) { x.save(); x.globalCompositeOperation = 'lighter'; var a0 = x.globalAlpha; x.globalAlpha = a0 * .15; var mid = pts[2], R = 430 * un; x.drawImage(this.sp.white, mid[0] - R, mid[1] - R * .52, 2 * R, R * 1.04); x.globalAlpha = a0 * .20; R = 170 * un; x.drawImage(this.sp.gold, sl[0] - R, sl[1] - R, 2 * R, 2 * R); x.restore(); }
    this.sparks(x, s, c, un, sl, sg, W, H);
    var sp = t * 1.45 * FR, an = [], fz = [], sa;
    for (i = 4; i >= 0; i--) { an[i] = ang(i === 4 ? sl : pts[i + 1], pts[i]); fz[i] = ((Math.floor(sp + i * 5) % FR) + FR) % FR; }
    sa = ang(sl, pts[4]) * .8 - .03 + Math.sin(tb * 1.9) * .02;
    var na = function (q, a, p) { var c = Math.cos(a), d = Math.sin(a); return [q[0] + (p[0] * c - p[1] * d) * un * fs, q[1] + (p[0] * d + p[1] * c) * un]; };   // točka modela na zaslonu
    var S0 = [sl[0], sl[1] + 4 * un], jel = function (i, far) { x.save(); x.translate(pts[i][0] + (far ? 18 * un * fs : 0), pts[i][1] - (far ? 14 * un : 0)); x.scale(fs * un, un); x.rotate(an[i]); slicica(x, V.j[far ? 1 : 0], JEL, far ? (fz[i] + 5) % FR : fz[i]); x.restore(); };
    var crta = function (p, w, c) { x.strokeStyle = c; x.lineWidth = Math.max(.6, w * un); x.beginPath(); p.forEach(function (q, n) { if (n) x.lineTo(q[0], q[1]); else x.moveTo(q[0], q[1]); }); x.stroke(); };
    var vl = [na(S0, sa, tocka(SANI, SANI.vlek))], uz = [na(S0, sa, tocka(SANI, SANI.roka))];
    for (i = 4; i >= 0; i--) { if (!rows[i][2]) jel(i, true); }
    for (i = 4; i >= 0; i--) { var o1 = na(pts[i], an[i], tocka(JEL, JEL.zad)), o2 = na(pts[i], an[i], tocka(JEL, JEL.ovr)); crta([vl[0], o1], 2.4, '#7d1420'); vl = [o1]; jel(i, false); uz.push(o2); }
    x.save(); x.translate(S0[0], S0[1]); x.scale(fs * un, un); x.rotate(sa); var mh = Math.floor(tb * 10) % 10; slicica(x, V.s, SANI, mh > 5 ? 10 - mh : mh); x.restore();
    crta(uz, 1.5, 'rgba(214,168,92,.9)');       // vajeti
    // rdeči nos in svetilka
    var no = na(pts[0], an[0], tocka(JEL, JEL.nos[fz[0]])), lu = na(S0, sa, tocka(SANI, SANI.luc)), rn = 4.6 * un, gn = x.createRadialGradient(no[0] - rn * .3, no[1] - rn * .4, 0, no[0], no[1], rn); gn.addColorStop(0, '#ffb3a6'); gn.addColorStop(.35, '#ff2f22'); gn.addColorStop(1, '#b3080c'); x.fillStyle = gn; x.beginPath(); x.arc(no[0], no[1], rn, 0, 7); x.fill();
    x.save(); x.globalCompositeOperation = 'lighter'; var pu = 1 + .18 * Math.sin(tb * 5.2), r2 = 40 * un * pu; x.drawImage(this.sp.red, no[0] - r2, no[1] - r2, 2 * r2, 2 * r2);
    r2 = 40 * un; x.drawImage(this.sp.gold, lu[0] - r2, lu[1] - r2, 2 * r2, 2 * r2); x.restore();
    var e0 = sl[0] - 110 * un * fs, e1 = pts[0][0] + 100 * un * fs; this.last = { x0: Math.min(e0, e1), x1: Math.max(e0, e1), y: sl[1], un: un };
  };
  Z.sparks = function (x, s, c, un, sl, sg, W, H) {      // iskrice: deterministične (starost iz časa), zato je posnetek enak strani
    var N = 230, L = 3.4, rate = N / L, n0 = Math.floor(s.t * rate), v = s.v || .017, D = this.D, a0 = x.globalAlpha; x.save(); x.globalCompositeOperation = 'lighter';
    for (var i = 0; i < N; i++) { var id = n0 - i, ag = s.t - id / rate; if (ag < 0 || ag > L) continue; var q = ag / L, m = s.min - ag * v, p = D.pot(m), r = this.proj(c, p[0], p[1], ZF, W, H), pn = this.proj(c, D.pot(s.min)[0], D.pot(s.min)[1], ZF, W, H);
      var X = sl[0] + (r[0] - pn[0]) - sg * (70 + ag * 120) * un + (rnd(id, 1) - .5) * (40 + 150 * q) * un, Y = sl[1] + (r[1] - pn[1]) + 20 * un + (rnd(id, 2) - .42) * (50 + 170 * q) * un + q * q * 90 * un;
      var z = (3 + 15 * Math.pow(rnd(id, 3), 4)) * un * (1 - q * .5) * (.7 + .3 * Math.sin(s.t * 14 + id)), z2 = Math.max(z, .9) * 2.6; x.globalAlpha = a0 * Math.pow(1 - q, 1.4) * .95; x.drawImage(rnd(id, 5) > .8 ? this.sp.white : this.sp.gold, X - z2, Y - z2, 2 * z2, 2 * z2); }
    x.restore();
  };
  Z.labels = function (x, s, c, k) {
    var K = this.D.kraji, W = s.w, H = s.h, box = [], S = this, ov = c.ov, L = [], fs = (W < 560 * k ? 12 : 13.5) * k * (s.pis || 1);
    K.forEach(function (q, i) {
      var me = i === s.moj, p = S.proj(c, wx(q[2]), wy(q[1]), S.hz(q[2], q[1]) + .2, W, H); if (p[2] < 6 || p[0] < 8 * k || p[0] > W - 8 * k || p[1] < 0 || p[1] > H) return;
      var on = q[5] <= s.min, dt = Math.abs(q[5] - s.min), big = Math.min(1, (q[4] || 300) / 9000), a = me ? 1 : mix(sst(230, 90, p[2]) * (big * .85 + (dt < 9 ? .55 * (1 - dt / 9) : 0)), ov > .5 ? ((q[4] > 24000 || q[0] === 'Novo mesto' || q[0] === 'Murska Sobota' || q[0] === 'Kredarica' || q[0] === 'Nova Gorica') && q[0] !== 'Velenje' ? .95 : 0) : 0, ov);
      if (a > .16) L.push({ n: q[0], x: p[0], y: p[1], a: Math.min(1, a), me: me, on: on, w: (me ? 1e9 : 0) + a * 1e6 + (q[4] || 0) });
    });
    L.sort(function (a, b) { return b.w - a.w; }); x.textBaseline = 'middle'; x.lineJoin = 'round';
    L.forEach(function (l) {
      x.font = (l.me ? '700 ' : '600 ') + fs * (l.me ? 1.2 : 1) + 'px Inter,system-ui,sans-serif'; var w = x.measureText(l.n).width, h = fs * 1.4, bx = l.x + 8 * k, by = l.y - (l.me ? 0 : fs * .9); if (bx + w > W - 6 * k) bx = l.x - 8 * k - w;
      if (!l.me && box.some(function (b) { return bx < b[2] + 6 * k && bx + w > b[0] - 6 * k && by - h / 2 < b[3] && by + h / 2 > b[1]; })) return;
      if (S.last && !l.me && ov < .5 && bx + w > S.last.x0 && bx < S.last.x1 && by > S.last.y - 105 * S.last.un && by < S.last.y + 72 * S.last.un) return;
      box.push([bx, by - h / 2, bx + w, by + h / 2]); x.globalAlpha = l.a * s.napA || l.a;
      if (l.me) { x.strokeStyle = '#ffd766'; x.lineWidth = 2 * k; var pu = 9 + 3 * Math.sin(s.t * 3); x.beginPath(); x.arc(l.x, l.y, pu * k, 0, 7); x.stroke(); x.fillStyle = '#ffd766'; x.beginPath(); x.arc(l.x, l.y, 3.4 * k, 0, 7); x.fill(); bx += 7 * k; }
      x.strokeStyle = 'rgba(3,8,20,.80)'; x.lineWidth = 3.2 * k; x.strokeText(l.n, bx, by); x.fillStyle = l.me ? '#ffe08a' : l.on ? '#fff1d2' : '#b4c6e2'; x.fillText(l.n, bx, by); x.globalAlpha = 1;
    });
  };
  root.BozicekPrizor = { Prizor: Prizor, wx: wx, wy: wy, OKVIR: OKVIR, HMAX: HMAX, Vprega: Vprega, slicica: slicica, tocka: tocka, JEL: JEL, SANI: SANI, ENM: ENM };
})(typeof window !== 'undefined' ? window : globalThis);
