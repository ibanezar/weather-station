/* /zimske-pocitnice/ — prizor: Slovenija se prelomi na vzhod in zahod, vsak kos lebdi s svojim vremenom, bolj sončen se dvigne (WebGL brez knjižnic, napisi na 2D platnu).
   Izris je deterministična funkcija stanja: isti `render(s)` poganja stran, sliko za deljenje in posnetek MP4. Relief in satelitska barva sta iz /prvo-sonce/ (tools/build_prvo_sonce.py),
   razdalje do robov in obrisa iz tools/build_pocitnice_plosci.py. Logika strani je v pocitnice.js. */
(function (root) {
  'use strict';
  var OKVIR = [12.9, 45.05, 17.1, 47.15], HMAX = 3800, EX = 2.9;               // OKVIR in HMAX sta ista kot v /prvo-sonce/prizor.js (test)
  var KX = 111.32 * Math.cos(46.1 * Math.PI / 180), KY = 111.32, LON = 14.85, LAT = 46.12, RD = Math.PI / 180, GW = 200, GH = 142;
  var B = [wx(OKVIR[0]), wy(OKVIR[1]), wx(OKVIR[2]), wy(OKVIR[3])], SRED = [[42, 22], [-42, -10]], BARVA = [[1.0, .50, .20], [.12, .78, .92]], CSS = ['#ffab66', '#5fe0f5'];
  function wx(lon) { return (lon - LON) * KX; }
  function wy(lat) { return (lat - LAT) * KY; }
  function mix(a, b, t) { return a + (b - a) * t; }
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function sst(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function rnd(i, s) { var x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); }
  function norm(v) { var l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function f(x) { return x.toFixed(6); }
  var L = norm([-.70, -.40, .44]), P = 'precision highp float;\n';             // sonce z jugozahoda
  // plošča: uC središče, uO premik (x, y, z), uN nagib
  var PL = 'uniform mat4 uM;uniform vec2 uC;uniform vec3 uO;uniform vec2 uN;uniform vec4 uB;vec3 pl(vec3 p){p.z+=dot(p.xy-uC,uN);return p+uO;}\n';
  var SK = 'uniform vec3 uL;vec3 nebo(vec3 d){float e=d.z;vec3 g=vec3(.50,.66,.86),z=vec3(.045,.16,.44),s=vec3(.50,.62,.80);vec3 c=mix(g,z,smoothstep(.0,.75,e));c=mix(c,s,smoothstep(.02,-.55,e));float m=max(dot(d,normalize(vec3(uL.xy,.30))),0.);return c+vec3(1.,.82,.5)*(pow(m,6.)*.22+pow(m,60.)*.3);}\n' +
    'vec3 tm(vec3 c){c=max(c,0.);return pow(clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.),vec3(.4545));}\n';
  // oblaki: gostota iz deleža sonca (1 = jasno); isti izraz za plasti in senco na tleh
  var OB = 'uniform sampler2D uW,uS,uZ;uniform float uT;\n' +
    'float obl(vec2 p,float so,float k){vec2 q=p+vec2(uT*1.1,uT*.25);float n=texture2D(uS,q*.0105).r*.62+texture2D(uS,q*.031+.37).r*.30+texture2D(uS,q*.095+vec2(uT*.004,.7)).r*.17;float th=mix(.24,.98,pow(so,.8))+k*k*.30;return smoothstep(th,th+.20,n);}\n';
  var VS_T = P + PL + 'attribute vec2 a;uniform sampler2D uH;varying vec2 v;varying vec3 w;void main(){v=a;float h=texture2D(uH,v).r;h=h*h*' + f(HMAX / 1000 * EX) + ';vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));w=vec3(p,h);gl_Position=uM*vec4(pl(w),1.);}';
  var FS_T = P + SK + OB + 'uniform sampler2D uTx,uR,uH;uniform float uSt,uZm;uniform vec3 uBa;varying vec2 v;varying vec3 w;\n' +
    'float rq(vec2 o){return texture2D(uR,clamp(v,.0012,.9988)*.5+o).r;}float dn(float x){x=x*2.-1.;return sign(x)*x*x*1.2;}\n' +
    'void main(){vec4 q=texture2D(uZ,v);float ds=(q.r-.5)*16.,dz=(q.g-.5)*16.*uSt;float rob=min(ds,dz);if(rob<0.)discard;\n' +
    'vec3 b=texture2D(uTx,v).rgb;b*=b;float lu=dot(b,vec3(.3,.55,.15)),voda=smoothstep(.02,.06,b.b-b.r);vec4 W=texture2D(uW,v);float so=W.r,sn=W.g;\n' +
    'float d1=(texture2D(uS,w.xy*.11).r-.5)*.5+(texture2D(uS,w.xy*.43+.3).r-.5)*.8,d2=(texture2D(uS,w.xy*1.7+.2).r-.5);\n' +
    'vec3 N=normalize(vec3(-dn(rq(vec2(0.)))*2.9,-dn(rq(vec2(.5,0.)))*2.9,1.));float ao=clamp((rq(vec2(0.,.5))-.5)*1.5+.5,0.,1.);\n' +
    'float goz=1.-smoothstep(.040,.095,lu+(d1+d2)*.03);vec3 tla=mix(mix(vec3(.118,.160,.060),vec3(.180,.160,.090),smoothstep(-.25,.35,d1+d2*.6)),vec3(.022,.055,.026),goz)*(1.+d1*.35+d2*.45);\n' +
    'vec3 sg=mix(vec3(.86,.92,1.),vec3(.36,.46,.58),goz*.55)*(1.+d2*.10);float vis=smoothstep(.85,1.55,w.z/' + f(EX) + '+d1*.25);float z=max(smoothstep(.34,.66,sn+d1*.35),vis);vec3 c=mix(mix(tla,sg,z),vec3(.03,.13,.22),voda);\n' +
    'float se=obl(w.xy+uL.xy/uL.z*9.,so,.25);float sv=so*so*(3.-2.*so);float nl=max(dot(N,uL),0.);float li=mix(.10,1.,sv)*(1.-.62*se);\n' +
    'vec3 am=mix(vec3(.30,.36,.46),vec3(.25,.37,.60),sv)*(.30+1.0*ao)*(.55+.45*N.z);c*=am+vec3(2.75,1.98,1.02)*(nl*nl*1.5+nl*.32)*li;\n' +
    'float e=exp(-rob*rob/.55);c=mix(c,uBa*1.15+.12,e*.80);c+=uBa*exp(-rob*rob/9.)*.16;c+=vec3(1.,.75,.35)*uZm*.06;gl_FragColor=vec4(tm(c),1.);}';
  var ROK = 'uniform vec3 uBa;vec3 skala(vec3 w,vec3 N,float g){float n=texture2D(uS,vec2(w.x+w.y*.7,w.z*2.6)*.030).r,m=texture2D(uS,vec2(w.x-w.y,w.z*1.3)*.012+.4).r;float pl=w.z*.62+n*2.4+m*3.;float s=smoothstep(.25,.75,abs(fract(pl*.42)-.5)*2.);vec3 c=mix(vec3(.225,.165,.120),vec3(.42,.335,.245),s);c=mix(c,vec3(.50,.45,.38),smoothstep(.72,.9,m)*.6);c*=.62+.75*n;float nl=max(dot(N,normalize(vec3(uL.xy,.35))),0.);c*=vec3(.26,.32,.44)+vec3(1.9,1.5,1.02)*nl;c*=mix(1.,.30,g);return c+uBa*.030*g;}\n';
  var VS_R = P + PL + 'attribute vec4 a;attribute vec2 b;varying vec3 w,n;varying float g;void main(){w=a.xyz;g=a.w;n=vec3(b,0.);gl_Position=uM*vec4(pl(w),1.);}';
  var FS_R = P + SK + 'uniform sampler2D uS;' + ROK + 'varying vec3 w,n;varying float g;void main(){vec3 c=skala(w,normalize(n+vec3((texture2D(uS,w.xz*.06).r-.5)*1.4,(texture2D(uS,w.yz*.06).r-.5)*1.4,0.)),g*.55);c=mix(c,uBa*1.35,1.-smoothstep(.0,.055,g));gl_FragColor=vec4(tm(c),1.);}';
  var SPOD = 'float sp(vec2 v){float d=texture2D(uZ,v).b*50.;float n=texture2D(uS,v*3.1).r,m=texture2D(uS,v*9.+.3).r;return -(6.+44.*(1.-exp(-d/19.))+(n-.5)*13.*min(d*.12,1.)+(m-.5)*7.*min(d*.2,1.));}\n';
  var VS_U = P + PL + 'attribute vec2 a;uniform sampler2D uZ,uS;varying vec2 v;varying vec3 w,n;' + SPOD + 'void main(){v=a;vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));w=vec3(p,sp(v));vec2 e=vec2(.006,0.);n=normalize(vec3(sp(v+e)-sp(v-e),-(sp(v+e.yx)-sp(v-e.yx)),-4.));gl_Position=uM*vec4(pl(w),1.);}';
  var FS_U = P + SK + 'uniform sampler2D uS,uZ;uniform float uSt;' + ROK + 'varying vec2 v;varying vec3 w,n;void main(){vec4 q=texture2D(uZ,v);if(min(q.r-.5,(q.g-.5)*uSt)<0.)discard;gl_FragColor=vec4(tm(skala(w,normalize(n),clamp(-w.z/52.,0.,1.))),1.);}';
  var VS_O = P + PL + 'attribute vec2 a;uniform float uV;varying vec2 v;varying vec3 w;void main(){v=a;vec2 p=vec2(mix(uB.x,uB.z,v.x),mix(uB.w,uB.y,v.y));w=vec3(p,uV);gl_Position=uM*vec4(pl(w),1.);}';
  var FS_O = P + SK + OB + 'uniform float uSt,uK;varying vec2 v;varying vec3 w;void main(){vec4 q=texture2D(uZ,v);float rob=min((q.r-.5),(q.g-.5)*uSt)*16.;float so=texture2D(uW,v).r;float n=texture2D(uS,w.xy*.03).r;float a=smoothstep(-2.5,5.5,rob+(n-.5)*7.);if(a<.01)discard;float k=abs(uK-.30)/.70;float o=obl(w.xy,so,k)*a;if(o<.01)discard;\n' +
    'float o2=obl(w.xy+uL.xy*5.,so,k);float te=1.-smoothstep(.15,.75,so);vec3 c=mix(mix(vec3(.40,.47,.60),vec3(.25,.30,.40),te),mix(vec3(1.25,1.18,1.08),vec3(.86,.90,.97),te),smoothstep(0.,.9,uK)*(1.-.38*o2)+.06);gl_FragColor=vec4(tm(c)*o,o)*.42;}';
  var VS_D = P + PL + 'attribute vec4 a;uniform sampler2D uW,uZ;uniform float uT,uPx,uSt;varying float al,sn;void main(){vec2 p=vec2(mix(uB.x,uB.z,a.x),mix(uB.w,uB.y,a.y));vec4 q=texture2D(uZ,a.xy),W=texture2D(uW,a.xy);sn=smoothstep(.45,.6,W.g);float hi=mix(1.5,.34,sn);float t=fract(a.z+uT*hi*(.8+.4*a.w));vec3 s=vec3(p+vec2(sin(uT*1.3+a.w*40.)*1.2*sn+t*2.*(1.-sn),0.),mix(11.,1.2,t));vec4 g=uM*vec4(pl(s),1.);al=smoothstep(.42,.75,W.b)*step(0.,min(q.r-.5,(q.g-.5)*uSt))*smoothstep(0.,.1,t);gl_PointSize=clamp(mix(2.6,1.5,sn)*(.6+.7*a.w)*uPx/g.w,1.5,26.);gl_Position=al<.02?vec4(2.,2.,2.,1.):g;}';
  var FS_D = P + 'varying float al,sn;void main(){vec2 q=gl_PointCoord*2.-1.;float r=(1.-smoothstep(.06,.13,abs(q.x)))*(1.-abs(q.y)),s=1.-smoothstep(.25,.8,length(q));float m=mix(r*.75,s*.95,sn)*al;gl_FragColor=vec4(mix(vec3(.72,.86,1.),vec3(1.),sn)*m,m);}';
  var FS_S = P + SK + 'uniform sampler2D uS;uniform vec3 uRi,uUp,uFw,uEye;uniform vec2 uA;uniform float uT;varying vec2 v;void main(){vec3 d=normalize(uFw+uRi*v.x*uA.x+uUp*v.y*uA.y);vec3 c=nebo(d);if(d.z<-.02){float t=(uEye.z+95.)/-d.z;vec2 p=uEye.xy+d.xy*t+vec2(uT*1.6,uT*.4);float n=texture2D(uS,p*.0021).r*.55+texture2D(uS,p*.0062+.3).r*.33+texture2D(uS,p*.019+.6).r*.16;float n2=texture2D(uS,(p+uL.xy*26.)*.0021).r*.55+texture2D(uS,(p+uL.xy*26.)*.0062+.3).r*.33;float o=smoothstep(.44,.86,n);vec3 m=mix(vec3(.022,.080,.215),mix(vec3(.085,.17,.36),vec3(.58,.56,.60),clamp(.42+(n-n2-.08)*4.6,0.,1.)),o);c=mix(m,c,smoothstep(-.10,-.02,d.z)+(1.-exp(-t/1300.))*.80*(1.-smoothstep(-.10,-.02,d.z)));}gl_FragColor=vec4(tm(c),1.);}';
  var VS_Q = 'attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,.9999,1.);}';
  function prog(gl, vs, fs, bind) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (x) { var s = gl.createShader(x[0]); gl.shaderSource(s, x[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + x[1].slice(0, 90)); gl.attachShader(p, s); });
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
  /* img: {barva, relief, visine, strani} (slike), kraji: [[ime, lat, lon, m, preb, stran]], rob: obrisa iz rob.json */
  function Prizor(glc, ovc, kraji, img, rob) {
    var o = { antialias: true, alpha: false, powerPreference: 'high-performance' }, gl = glc.getContext('webgl2', o) || glc.getContext('webgl', o); if (!gl) throw new Error('webgl'); if (!gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)) throw new Error('vtf');
    this.gl = gl; this.g2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext; this.glc = glc; this.ovc = ovc; this.kraji = kraji;
    this.pT = prog(gl, VS_T, FS_T, ['a']); this.pR = prog(gl, VS_R, FS_R, ['a', 'b']); this.pU = prog(gl, VS_U, FS_U, ['a']); this.pO = prog(gl, VS_O, FS_O, ['a']); this.pD = prog(gl, VS_D, FS_D, ['a']); this.pS = prog(gl, VS_Q, FS_S, ['a']);
    this.tT = this.tex(img.barva, true); this.tR = this.tex(img.relief, false); this.tH = this.tex(img.visine, false); this.tZ = this.tex(img.strani, false); this.tN = this.tex(noiseTex(), true, true);
    this.h = this.beri(img.visine, 0); this.stran = this.beri(img.strani, 1); this.mreza(); this.zid(rob); this.polje(); this.kaplje();
  }
  var Z = Prizor.prototype;
  Z.beri = function (im, k) { var c = cnv(im.width, im.height), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); var d = x.getImageData(0, 0, c.width, c.height).data, n = c.width * c.height, o = new Uint8Array(n); for (var i = 0; i < n; i++) o[i] = d[i * 4 + k]; return { d: o, w: c.width, h: c.height }; };
  Z.tex = function (src, mip, rep) {
    var gl = this.gl, t = gl.createTexture(), max = gl.getParameter(gl.MAX_TEXTURE_SIZE), g2 = this.g2, pot = function (n) { return g2 || (n & (n - 1)) === 0; }; gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    if (src.width > max || src.height > max) { var k = max / Math.max(src.width, src.height), c = cnv(Math.floor(src.width * k), Math.floor(src.height * k)); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height); src = c; }
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); var ok = pot(src.width) && pot(src.height), m = mip && ok;
    if (m) { gl.generateMipmap(gl.TEXTURE_2D); var e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameteri(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(e.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, m ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    var wr = rep && ok ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr); return t;
  };
  function vz(q, x, y) { var u = cl((x - B[0]) / (B[2] - B[0]), 0, 1) * (q.w - 1), v = cl((B[3] - y) / (B[3] - B[1]), 0, 1) * (q.h - 1), i = Math.min(q.w - 2, Math.floor(u)), j = Math.min(q.h - 2, Math.floor(v)), a = u - i, b = v - j, k = j * q.w + i, d = q.d; return mix(mix(d[k], d[k + 1], a), mix(d[k + q.w], d[k + q.w + 1], a), b) / 255; }
  Z.hz = function (x, y) { var q = vz(this.h, x, y); return q * q * HMAX / 1000 * EX; };
  Z.buf = function (d, t) { var gl = this.gl, b = gl.createBuffer(); t = t || gl.ARRAY_BUFFER; gl.bindBuffer(t, b); gl.bufferData(t, d, gl.STATIC_DRAW); return b; };
  Z.mreza = function () {                     // mreža samo čez Slovenijo
    var gl = this.gl, big = this.g2 || gl.getExtension('OES_element_index_uint'), sm = typeof screen !== 'undefined' && Math.min(screen.width, screen.height) < 700, S = this;
    var g = function (nx, ny) { var v = new Float32Array((nx + 1) * (ny + 1) * 2), I = new (big ? Uint32Array : Uint16Array)(nx * ny * 6), k = 0, i, j; for (j = 0; j <= ny; j++) for (i = 0; i <= nx; i++) { v[k++] = .10 + i / nx * .80; v[k++] = .10 + j / ny * .80; }
      for (k = 0, j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; I[k++] = a; I[k++] = b; I[k++] = a + 1; I[k++] = a + 1; I[k++] = b; I[k++] = b + 1; } return { v: S.buf(v), i: S.buf(I, gl.ELEMENT_ARRAY_BUFFER), n: I.length }; };
    this.tI = big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT; this.mT = big ? sm ? g(400, 286) : g(620, 444) : g(250, 180); this.mU = g(150, 108); this.bQ = this.buf(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); this.bO = this.buf(new Float32Array([.08, .08, .92, .08, .08, .92, .92, .92]));
  };
  Z.zid = function (rob) {                    // navpična stena po obrisu: 4 višinski pasovi z rahlo nazobčanostjo
    var S = this, PAS = [0, .055, .4, .72, 1]; this.zd = rob.map(function (r) { var n = r.length / 2, o = [], i, k; for (k = 0; k < 4; k++) for (i = 0; i <= n; i++) for (var e = 0; e < 2; e++) { var j = i % n, p = (j + n - 2) % n, q = (j + 2) % n, x = r[j * 2], y = r[j * 2 + 1], tx = r[q * 2] - r[p * 2], ty = r[q * 2 + 1] - r[p * 2 + 1], l = Math.hypot(tx, ty) || 1, nx = ty / l, ny = -tx / l, g = PAS[k + e], zt = S.hz(x - nx * .25, y - ny * .25), zz = mix(zt + .05, -6.6 - 2.4 * rnd(j, 3), g), od = g > .1 && g < 1 ? (rnd(j, k + e) - .62) * 1.5 : g >= 1 ? -2.2 : 0; if (!i && !e && k) o.push(o[o.length - 6], o[o.length - 5], o[o.length - 4], o[o.length - 3], o[o.length - 2], o[o.length - 1], x + nx * od, y + ny * od, zz, g, nx, ny); o.push(x + nx * od, y + ny * od, zz, g, nx, ny); } return { b: S.buf(new Float32Array(o)), n: o.length / 6 }; });
  };
  /* polje vremena: za vsako celico 6 najbližjih krajev ISTE strani (višina šteje kot razdalja) */
  Z.polje = function () {
    var i, j, k, S = this, G = GW * GH, K = this.kraji.map(function (o) { return [wx(o[2]), wy(o[1]), o[3], o[5]]; }); this.K = K; this.ix = new Uint16Array(G * 6); this.wt = new Float32Array(G * 6);
    for (j = 0; j < GH; j++) for (i = 0; i < GW; i++) {
      var X = mix(B[0], B[2], i / (GW - 1)), Y = mix(B[3], B[1], j / (GH - 1)), g = j * GW + i, bi = [], bw = []; if (X < -125 || X > 145 || Y < -90 || Y > 95) continue; var h = S.hz(X, Y) / EX * 1000, st = vz(S.stran, X, Y) > .5 ? 1 : 0;
      for (k = 0; k < K.length; k++) { if (K[k][3] !== st) continue; var dx = X - K[k][0], dy = Y - K[k][1], dz = (h - K[k][2]) * .02, e = 1 / (dx * dx + dy * dy + dz * dz + 30); if (bi.length === 6 && e <= bw[5]) continue; var p = bi.length < 6 ? bi.length : 5; while (p > 0 && bw[p - 1] < e) { bw[p] = bw[p - 1]; bi[p] = bi[p - 1]; p--; } bw[p] = e; bi[p] = k; }
      var su = 0; for (k = 0; k < 6; k++) su += bw[k]; for (k = 0; k < 6; k++) { S.ix[g * 6 + k] = bi[k]; S.wt[g * 6 + k] = bw[k] / su; } }
    this.zb = new Uint8Array(G * 4); this.tW = this.gl.createTexture(); this.nastavi(null);
  };
  /* vreme po krajih: [sonce 0–1, sneg na tleh 0–1, padavine 0–1] (Float32Array 292 × 3) */
  Z.nastavi = function (v) {
    var G = GW * GH, b = this.zb, gl = this.gl, ix = this.ix, wt = this.wt; for (var g = 0; g < G; g++) { var r = 0, s = 0, m = 0; if (!v) { r = 1; } else for (var k = g * 6, e = k + 6; k < e; k++) { var q = ix[k] * 3, w = wt[k]; r += v[q] * w; s += v[q + 1] * w; m += v[q + 2] * w; } q = g * 4; b[q] = r * 255; b[q + 1] = s * 255; b[q + 2] = m * 255; b[q + 3] = 255; }
    gl.bindTexture(gl.TEXTURE_2D, this.tW); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, GW, GH, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q, gl.LINEAR); }); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q, gl.CLAMP_TO_EDGE); });
  };
  Z.kaplje = function () { var n = 5200, o = new Float32Array(n * 4); for (var i = 0; i < n; i++) o.set([.16 + .70 * rnd(i, 1), .12 + .72 * rnd(i, 2), rnd(i, 3), rnd(i, 4)], i * 4); this.bD = this.buf(o); this.nD = n; };
  Z.kam = function (k, as) {
    var az = k.az * RD, p = k.p * RD, fw = [Math.sin(az) * Math.cos(p), Math.cos(az) * Math.cos(p), Math.sin(p)], c = [k.x || 0, k.y || 0, k.z || 0], e = [c[0] - fw[0] * k.d, c[1] - fw[1] * k.d, c[2] - fw[2] * k.d], ri = norm(cross(fw, [0, 0, 1])), up = cross(ri, fw), t = Math.tan(k.fov * RD / 2), n = 20, F = 3000;
    var V = [ri[0], up[0], -fw[0], 0, ri[1], up[1], -fw[1], 0, ri[2], up[2], -fw[2], 0, -(ri[0] * e[0] + ri[1] * e[1] + ri[2] * e[2]), -(up[0] * e[0] + up[1] * e[1] + up[2] * e[2]), fw[0] * e[0] + fw[1] * e[1] + fw[2] * e[2], 1], sh = k.sh || 0, Q = [1 / (t * as), 0, 0, 0, 0, 1 / t, 0, 0, 0, -sh, (F + n) / (n - F), -1, 0, 0, 2 * F * n / (n - F), 0];
    return { M: mul(Q, V), e: e, ri: ri, up: up, fw: [fw[0] - up[0] * sh * t, fw[1] - up[1] * sh * t, fw[2] - up[2] * sh * t], ax: t * as, ay: t };
  };
  /* privzeti pogled: obe plošči v okvirju pri vsaki obliki platna; pr 0–1 počasen obhod; vrh in dno = delež višine, ki ga zasedejo napisi */
  function pogled(as, pr, vrh, dno) { vrh = vrh || 0; dno = dno || 0; var pr0 = 1 - vrh - dno; var fov = 30, t = Math.tan(fov * RD / 2), pz = as < 1, d = pz ? Math.max(158 / (2 * t * as) + 46, 226 / (2 * t * pr0)) : Math.max(256 / (2 * t * as) + 58, 172 / (2 * t * pr0)); return { x: pz ? 9 : 14, y: 4, z: pz ? -4 : 0, az: mix(-9, 9, pr), p: pz ? -36 : -27, d: d, fov: fov, sh: dno - vrh }; }
  /* plošča stanja: raz 0–1 razmik, sklad 0–1 druga nad drugo (pokončno platno), dv [vzhod, zahod] dvig v km, nag nagib */
  function plosca(s, i, t) { var r = s.raz || 0, g = i ? -1 : 1, dv = (s.dv || [0, 0])[i], ni = r * .9 * Math.sin(t * .55 + i * 2.1); var z = (s.sklad || 0) * r; return { o: [g * 11 * r - z * (i ? -46 : 62), g * 3.2 * r + z * (i ? -66 : 62), dv + ni], n: [g * .035 * r * (1 + (dv > 0 ? .4 : 0)) + r * .006 * Math.sin(t * .4 + i), r * .010 * Math.cos(t * .33 + i * 1.7)] }; }
  Z.tocka = function (x, y, z, i) { var p = this.pls[i], c = SRED[i]; z += (x - c[0]) * p.n[0] + (y - c[1]) * p.n[1]; x += p.o[0]; y += p.o[1]; z += p.o[2]; var M = this.cam.M, w = M[3] * x + M[7] * y + M[11] * z + M[15]; return [(M[0] * x + M[4] * y + M[8] * z + M[12]) / w * .5 + .5, .5 - (M[1] * x + M[5] * y + M[9] * z + M[13]) / w * .5, w]; };
  /* s = {w, h, k (gostota točk), t, kam, raz, dv, zmaga (0/1/-1), kraji: [indeksi za napis], moj, tabla: [[vrstica1, vrstica2], …] nad ploščama, gs} */
  Z.render = function (s) {
    var gl = this.gl, W = Math.round(s.w * (s.gs || 1)), H = Math.round(s.h * (s.gs || 1)), t = s.t || 0, S = this; if (this.glc.width !== W || this.glc.height !== H) { this.glc.width = W; this.glc.height = H; }
    var C = this.cam = this.kam(s.kam, s.w / s.h); this.pls = [plosca(s, 0, t), plosca(s, 1, t)]; gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.CULL_FACE);
    var tx = function (u, n, tex) { if (u) { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(u, n); } };
    var zac = function (p, i) { var u = p.u; gl.useProgram(p); gl.uniform3fv(u.uL, L); if (u.uT) gl.uniform1f(u.uT, t); tx(u.uS, 0, S.tN); tx(u.uZ, 1, S.tZ); tx(u.uW, 2, S.tW); tx(u.uH, 3, S.tH); tx(u.uTx, 4, S.tT); tx(u.uR, 5, S.tR); if (i !== undefined) { var q = S.pls[i]; gl.uniformMatrix4fv(u.uM, false, C.M); gl.uniform2fv(u.uC, SRED[i]); gl.uniform3fv(u.uO, q.o); gl.uniform2fv(u.uN, q.n); if (u.uB) gl.uniform4fv(u.uB, B); if (u.uSt) gl.uniform1f(u.uSt, i ? 1 : -1); if (u.uBa) gl.uniform3fv(u.uBa, BARVA[i]); } return u; };
    var at = function (b, n, st) { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, n, gl.FLOAT, false, st || 0, 0); };
    gl.disableVertexAttribArray(1); var u = zac(this.pS); gl.uniform3fv(u.uRi, C.ri); gl.uniform3fv(u.uUp, C.up); gl.uniform3fv(u.uFw, C.fw); gl.uniform3fv(u.uEye, C.e); gl.uniform2f(u.uA, C.ax, C.ay); at(this.bQ, 2); gl.depthMask(false); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.depthMask(true);
    for (var i = 0; i < 2; i++) {
      u = zac(this.pU, i); at(this.mU.v, 2); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.mU.i); gl.drawElements(gl.TRIANGLES, this.mU.n, this.tI, 0);
      u = zac(this.pR, i); at(this.zd[i].b, 4, 24); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 24, 16); gl.drawArrays(gl.TRIANGLE_STRIP, 0, this.zd[i].n); gl.disableVertexAttribArray(1);
      u = zac(this.pT, i); gl.uniform1f(u.uZm, s.zmaga === i ? 1 : 0); at(this.mT.v, 2); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.mT.i); gl.drawElements(gl.TRIANGLES, this.mT.n, this.tI, 0);
    }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    var vr = this.pls[0].o[2] > this.pls[1].o[2] ? [1, 0] : [0, 1], NP = s.plasti || 12;
    if (s.vreme !== 0) vr.forEach(function (i) { u = zac(S.pD, i); gl.uniform1f(u.uPx, H / (2 * C.ay)); at(S.bD, 4); gl.drawArrays(gl.POINTS, 0, S.nD); u = zac(S.pO, i); at(S.bO, 2); for (var k = 0; k < NP; k++) { var q = k / (NP - 1); gl.uniform1f(u.uV, 9.5 + q * 5.2); gl.uniform1f(u.uK, q); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); } });
    gl.depthMask(true); if (this.ovc) this.napisi(s);
  };
  Z.napisi = function (s) {
    var c = this.ovc, k = s.k || 1, x = c.getContext('2d'), S = this; if (c.width !== s.w || c.height !== s.h) { c.width = s.w; c.height = s.h; } x.clearRect(0, 0, s.w, s.h); x.textAlign = 'center'; x.lineJoin = 'round'; var F = '"Space Grotesk",Inter,sans-serif', zas = [];
    var pis = function (t, X, Y, font, b, sir) { x.font = font; x.lineWidth = sir; x.strokeStyle = 'rgba(8,22,46,.86)'; x.strokeText(t, X, Y); x.fillStyle = b; x.fillText(t, X, Y); };
    var kr = (s.kraji || []).slice(); if (s.moj >= 0) kr.unshift(s.moj);
    kr.forEach(function (i, n) { var o = S.kraji[i], K = S.K[i], m = i === s.moj; if (n && m) return; var p = S.tocka(K[0], K[1], S.hz(K[0], K[1]) + .4, o[5]), X = p[0] * s.w, Y = p[1] * s.h, v = (m ? 17 : 12.5) * k; x.font = '600 ' + v + 'px Inter,sans-serif'; var w = x.measureText(o[0]).width, r = [X - w / 2 - 6 * k, Y - v * 1.9, X + w / 2 + 6 * k, Y + v * .5]; if (r[0] < 0 || r[2] > s.w || r[1] < s.h * (s.vrh || 0) || zas.some(function (q) { return r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]; })) { if (!m) return; } zas.push(r);
      x.beginPath(); x.arc(X, Y, (m ? 6 : 3) * k, 0, 7); x.fillStyle = m ? CSS[o[5]] : '#fff'; x.fill(); x.lineWidth = (m ? 2.4 : 1.4) * k; x.strokeStyle = m ? '#fff' : 'rgba(8,22,46,.8)'; x.stroke(); pis(o[0], X, Y - 9 * k - (m ? 3 * k : 0), (m ? '700 ' : '600 ') + v + 'px ' + (m ? F : 'Inter,sans-serif'), '#fff', 3.4 * k); });
    // števca ur sonca nad ploščama: s.stevec = [{v: '33,6', e: 'ure sonca', n: 'VZHOD', a: 0–1}, …]
    (s.stevec || []).forEach(function (q, i) { if (!q || !(q.a > 0)) return; var c0 = s.sklad > .5 ? [[-14, 66], [46, 44]][i] : [[52, 70], [-50, 40]][i], p = S.tocka(c0[0], c0[1], s.sklad > .5 ? i ? 0 : 7 : 20, i), X = cl(p[0] * s.w, 92 * k, s.w - 92 * k), Y = Math.max(p[1] * s.h, 84 * k), z = q.z ? 1.16 : 1; x.globalAlpha = q.a;
      pis(q.n, X, Y - 47 * k * z, '700 ' + 17 * k + 'px ' + F, CSS[i], 3.4 * k); pis(q.v, X, Y, '700 ' + 52 * k * z + 'px ' + F, '#fff', 7 * k); pis(q.e, X, Y + 19 * k, '600 ' + 13.5 * k + 'px Inter,sans-serif', '#e8f1ff', 3.6 * k); x.globalAlpha = 1; });
    x.textAlign = 'left';
  };
  root.PocitnicePrizor = { Prizor: Prizor, pogled: pogled, wx: wx, wy: wy, CSS: CSS, SRED: SRED, OKVIR: OKVIR, HMAX: HMAX };
})(typeof window !== 'undefined' ? window : globalThis);
