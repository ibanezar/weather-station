/* Maketa doline za /brez-sonca/: relief 45 m, prave lege hiš in dan, ko se sonce vrne. Brez knjižnic (WebGL 1).
   Podatki: p/<i>_<j>.bin (tools/build_brez_sonca.py izvoz). Dan = dnevi od zimskega obrata (21. 12.), 0 = nikoli brez sonca.
   render(s) je določen samo s stanjem s: { dan, kam:{az,p,d,x,y}, w, h, moj:[x,y] | null }. */
(function (root) {
  'use strict';
  var TLO = .1, TLA = .07, NX = 170, NY = 174, BX = 256, BY = 261, M = 111195, POL = 4200, N = 193, NAD = 1.25;
  var sst = function (a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

  /* ── ploščice ── */
  var shramba = {};
  function slika(bajti) {
    return new Promise(function (ok, ne) {
      var u = URL.createObjectURL(new Blob([bajti], { type: 'image/webp' })), i = new Image();
      i.onload = function () { ok(i); URL.revokeObjectURL(u); }; i.onerror = ne; i.src = u;
    });
  }
  function ploscica(pot, i, j, v) {
    var k = i + '_' + j;
    return shramba[k] || (shramba[k] = fetch(pot + k + '.bin' + (v || '')).then(function (r) { if (!r.ok) throw r.status; return r.arrayBuffer(); }).then(function (b) {
      var h = new Uint32Array(b, 0, 3);
      return Promise.all([slika(new Uint8Array(b, 12, h[0])), slika(new Uint8Array(b, 12 + h[0], h[1]))]).then(function (s) {
        var c = document.createElement('canvas'); c.width = NX; c.height = NY; var x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(s[0], 0, 0);
        return { i: i, j: j, d: x.getImageData(0, 0, NX, NY).data, barva: s[1], hise: new Uint32Array(b, 12 + h[0] + h[1], h[2]) };
      });
    }).catch(function (e) { if (e !== 404) delete shramba[k]; return null; }));
  }
  function indeks(lat, lon) { return [Math.floor(lon / TLO + 1e-9), Math.floor(lat / TLA + 1e-9)]; }

  /* vrednosti v točki: višina (bilinearno) in dan vrnitve (najbližja točka) */
  function Polje(ps) { this.p = {}; ps.forEach(function (p) { if (p) this.p[p.i + '_' + p.j] = p; }, this); }
  Polje.prototype.t = function (gx, gy) {                      // celoštevilske točke mreže vseh ploščic: gx proti vzhodu, gy proti jugu (0 = severni rob j = 0 …)
    var i = Math.floor(gx / NX), r = Math.floor(gy / NY), p = this.p[i + '_' + (-r - 1)]; return p ? [p.d, 4 * ((gy - r * NY) * NX + gx - i * NX)] : null;
  };
  Polje.prototype.visina = function (lat, lon) {
    var x = lon / TLO * NX - .5, y = -lat / TLA * NY - .5, a = Math.floor(x), b = Math.floor(y), s = 0, w = 0;
    for (var k = 0; k < 4; k++) { var q = this.t(a + (k & 1), b + (k >> 1)), u = Math.abs(1 - (k & 1) - x + a) * Math.abs(1 - (k >> 1) - y + b); if (q) { s += u * (q[0][q[1]] * 256 + q[0][q[1] + 1]); w += u; } }
    return w ? s / w : null;
  };
  Polje.prototype.dan = function (lat, lon) { var q = this.t(Math.floor(lon / TLO * NX), Math.floor(-lat / TLA * NY)); return q ? q[0][q[1] + 2] : null; };   // +128 = gozd

  /* ── WebGL ── */
  var SVET = 'uniform vec3 uS;uniform float uD;uniform vec3 uOko;' +
    // dan: 0 = vedno sonce; sicer sonce od dneva v dalje. vrne (osončenost, sveže sonce zadnjih dni)
    'vec2 son(float v){if(v<.5)return vec2(1.,0.);float l=smoothstep(v-1.3,v+.3,uD);return vec2(l,l*(1.-smoothstep(1.,9.,uD-v)));}' +
    'vec3 tm(vec3 c){return pow(1.-exp(-c*1.5),vec3(.4545));}' +
    // senca: temna, modra, z ivjem; sonce: toplo
    'vec3 osv(vec3 b,vec3 n,vec2 s,float o,float ivje){float l=dot(b,vec3(.3,.5,.2));vec3 bs=mix(vec3(l),b,.28)*vec3(.50,.80,1.35)+ivje*vec3(.045,.075,.125);' +
    'vec3 sen=bs*(.17+.17*n.z)*(.35+.75*o)*vec3(.70,.95,1.45);' +
    'float nl=max(dot(n,uS),0.);vec3 son_=b*(vec3(2.75,2.15,1.45)*(nl*.95+.10)+vec3(.30,.36,.48)*(.45+.55*n.z))*(.45+.62*o);son_+=b*vec3(2.6,1.35,.35)*s.y*.62+vec3(.20,.09,.012)*s.y;' +
    'return mix(sen,son_,s.x);}';
  var VT = 'attribute vec3 aP;attribute vec4 aN;uniform mat4 uM;varying vec3 vP;varying vec3 vN;varying float vO;varying vec2 vU;' +
    'void main(){vP=aP;vN=aN.xyz*2.-1.;vO=aN.w;vU=aP.xy/' + (2 * POL).toFixed(1) + '+.5;gl_Position=uM*vec4(aP,1.);}';
  var FT = 'precision highp float;varying vec3 vP;varying vec3 vN;varying float vO;varying vec2 vU;uniform sampler2D uB,uR;' + SVET +
    'float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}' +
    'float no(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+1.),f.x),f.y);}' +
    'void main(){vec3 b=texture2D(uB,vec2(vU.x,1.-vU.y)).rgb;b*=b;vec4 r=texture2D(uR,vU);float v=r.r*255./2.;' +
    'float g=no(vP.xy*.045)*.6+no(vP.xy*.013)*.4,far=smoothstep(9000.,3000.,length(uOko-vP));b*=1.+(g-.5)*.34*far;b=mix(vec3(dot(b,vec3(.33))),b,.80)*vec3(1.05,1.,.98);vec3 n=normalize(vN);' +
    'vec2 s=son(v);vec3 c=osv(b,n,s,vO,g*(1.-s.x));' +
    // meja sence: tanka svetla črta tam, kjer sonce ravno prihaja
    'float m=v<.5?0.:exp(-pow((uD-v)*.85,2.));c+=vec3(1.5,.72,.16)*m*.55;gl_FragColor=vec4(tm(c),1.);}';
  // stene makete: plasti zemlje
  var FZ = 'precision highp float;varying vec3 vP;varying vec3 vN;varying float vO;varying vec2 vU;uniform vec3 uS;' +
    'void main(){float d=vO*1200.,k=sin(vP.x*.0016+vP.y*.0013)*26.;vec3 a=vec3(.105,.085,.075),b=vec3(.060,.058,.070);float p=smoothstep(.35,.65,fract((d+k)/170.));vec3 c=mix(a,b,p)*(.55+.45*max(dot(vN,vec3(.5,-.75,0.)),0.)+.2);c=mix(vec3(.10,.085,.055),c,smoothstep(8.,40.,d));c*=mix(1.,.35,smoothstep(200.,900.,d));gl_FragColor=vec4(pow(1.-exp(-c*1.5),vec3(.4545)),1.);}';
  // primerki: smreke in hiše. aI = x, y, z, dan; aJ = velikost, zasuk, odtenek, vrsta
  var VI = 'attribute vec3 aP;attribute vec3 aN;attribute float aC;attribute vec4 aI;attribute vec4 aJ;uniform mat4 uM;uniform float uV;varying vec3 vP;varying vec3 vN;varying float vC;varying vec2 vS;varying float vT;varying float vZ;' + SVET.replace('uniform vec3 uOko;', '') +
    'void main(){float c=cos(aJ.y),s=sin(aJ.y);mat2 R=mat2(c,s,-s,c);vec3 q=aP*vec3(aJ.x,aJ.x,aJ.x*(1.+aJ.w))*uV;q.xy=R*q.xy;vN=vec3(R*aN.xy,aN.z);vP=q+aI.xyz;vC=aC;vT=aJ.z;vZ=aP.z;vS=son(aI.w);gl_Position=uM*vec4(vP,1.);}';
  var FI = 'precision highp float;varying vec3 vP;varying vec3 vN;varying float vC;varying vec2 vS;varying float vT;varying float vZ;uniform float uH;' + SVET +
    'void main(){vec3 n=normalize(vN),b;float o=1.;if(uH<.5){b=mix(vec3(.055,.085,.045),vec3(.17,.125,.060),smoothstep(.55,.62,vT))*(.75+.6*fract(vT*7.3));o=.35+.65*vZ;}' +
    'else{b=vC<.5?vec3(.66,.60,.50):mix(vec3(.34,.115,.060),vec3(.20,.14,.12),step(.6,vT));}' +
    'vec3 c=osv(b,n,vS,o,uH<.5?.8*max(n.z,.2):.7);' +
    'if(uH>.5){float ok=vC<.5?1.:0.;c+=vec3(1.0,.50,.13)*ok*(1.-vS.x)*.34*step(.35,fract(vT*13.7));c+=vec3(1.4,.75,.2)*vS.y*.35;}' +
    'gl_FragColor=vec4(tm(c),1.);}';
  // žarek nad hišo brez sonca in blisk ob vrnitvi
  var VL = 'attribute vec4 aI;uniform mat4 uM;uniform float uD,uPx;varying vec4 vK;void main(){float v=aI.w,l=v<.5?1.:smoothstep(v-1.3,v+.3,uD),f=v<.5?0.:l*(1.-smoothstep(1.,12.,uD-v));' +
    'vK=mix(vec4(.45,.72,1.,.62),vec4(1.,.76,.26,f),l);gl_Position=uM*vec4(aI.xy,aI.z+22.,1.);float s=uPx*mix(1.,2.1,f)/gl_Position.w;gl_PointSize=clamp(s*26.,2.2,30.);if(vK.a<.02)gl_Position=vec4(2.,2.,2.,1.);}';
  var FL = 'precision mediump float;varying vec4 vK;void main(){float r=length(gl_PointCoord-.5)*2.,a=exp(-r*r*5.)*1.15*(1.-smoothstep(.8,1.,r));gl_FragColor=vec4(vK.rgb*a*vK.a,0.);}';
  // nebo z zimskim soncem na jugu
  var VN = 'attribute vec2 aP;varying vec2 vQ;void main(){vQ=aP;gl_Position=vec4(aP,.9999,1.);}';
  var FN = 'precision highp float;varying vec2 vQ;uniform vec3 uF,uX,uY,uS;uniform float uT;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}' +
    'void main(){vec3 d=normalize(uF+vQ.x*uX+vQ.y*uY);float s=max(dot(d,uS),0.),e=d.z;vec3 c=mix(vec3(.010,.017,.040),vec3(.022,.042,.105),smoothstep(-.95,-.15,e));c=mix(c,vec3(.008,.014,.040),smoothstep(-.1,.6,e));' +
    'c+=vec3(.62,.27,.085)*pow(s,2.6)*(.55+.45*uT)*smoothstep(-.80,-.10,e)*(1.-.5*smoothstep(.1,.7,e))+vec3(1.1,.62,.24)*pow(s,60.)*.5+vec3(4.,3.1,2.)*smoothstep(.99955,.99985,s);' +
    'c+=(h(gl_FragCoord.xy)-.5)*.004;gl_FragColor=vec4(pow(1.-exp(-c*1.5),vec3(.4545)),1.);}';

  function Maketa(platno, napisi) {
    var gl = this.gl = platno.getContext('webgl', { antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    if (!gl) throw new Error('WebGL');
    this.c = platno; this.o = napisi; this.x = napisi && napisi.getContext('2d');
    gl.getExtension('OES_element_index_uint'); this.inst = gl.getExtension('ANGLE_instanced_arrays'); gl.getExtension('OES_standard_derivatives');
    var S = this;
    function prog(v, f) {
      var p = gl.createProgram();
      [[gl.VERTEX_SHADER, 'precision highp float;' + v], [gl.FRAGMENT_SHADER, f]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, q[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); });
      gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      var u = {}, a = {}, i, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (i = 0; i < n; i++) { var q = gl.getActiveUniform(p, i).name; u[q] = gl.getUniformLocation(p, q); }
      n = gl.getProgramParameter(p, gl.ACTIVE_ATTRIBUTES); for (i = 0; i < n; i++) { q = gl.getActiveAttrib(p, i).name; a[q] = gl.getAttribLocation(p, q); }
      return { p: p, u: u, a: a };
    }
    this.pT = prog(VT, FT); this.pZ = prog(VT, FZ); this.pI = prog(VI, FI); this.pL = prog(VL, FL); this.pN = prog(VN, FN);
    this.buf = function (d, vrsta) { var b = gl.createBuffer(); gl.bindBuffer(vrsta || gl.ARRAY_BUFFER, b); gl.bufferData(vrsta || gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); return b; };
    this.bN = this.buf(new Float32Array([-1, -1, 3, -1, -1, 3]));
    // mreža terena
    var ix = new Uint32Array((N - 1) * (N - 1) * 6), k = 0;
    for (var y = 0; y < N - 1; y++) for (var x = 0; x < N - 1; x++) { var a = y * N + x; if ((x + y) & 1) { ix[k++] = a; ix[k++] = a + 1; ix[k++] = a + N; ix[k++] = a + 1; ix[k++] = a + N + 1; ix[k++] = a + N; } else { ix[k++] = a; ix[k++] = a + 1; ix[k++] = a + N + 1; ix[k++] = a; ix[k++] = a + N + 1; ix[k++] = a + N; } }
    this.bIx = this.buf(ix, gl.ELEMENT_ARRAY_BUFFER); this.nIx = k;
    this.smreka = this.telo(smreka()); this.hisa = this.telo(hisa());
    this.tB = gl.createTexture(); this.tR = gl.createTexture(); this.polje = null; this.kraji = [];
  }
  function trikotniki(T) {                                    // [[a, b, c, barva], …] → položaj, normala, barva
    var o = []; T.forEach(function (t) { var a = t[0], b = t[1], c = t[2], u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(n[0], n[1], n[2]) || 1; [a, b, c].forEach(function (p) { o.push(p[0], p[1], p[2], n[0] / l, n[1] / l, n[2] / l, t[3] || 0); }); });
    return new Float32Array(o);
  }
  function smreka() { var T = [], K = 5; [[.42, .05, .72], [.29, .42, 1]].forEach(function (q) { for (var i = 0; i < K; i++) { var a = i / K * 6.2832, b = (i + 1) / K * 6.2832; T.push([[Math.cos(a) * q[0], Math.sin(a) * q[0], q[1]], [Math.cos(b) * q[0], Math.sin(b) * q[0], q[1]], [0, 0, q[2]], 0]); } }); return trikotniki(T); }
  function hisa() {
    var a = .62, b = .42, h = .52, s = .92, r = .07, T = [], q = function (p, o, t, u, c) { T.push([p, o, t, c], [p, t, u, c]); };
    q([-a, -b, -.4], [a, -b, -.4], [a, -b, h], [-a, -b, h], 0); q([a, b, -.4], [-a, b, -.4], [-a, b, h], [a, b, h], 0); q([a, -b, -.4], [a, b, -.4], [a, b, h], [a, -b, h], 0); q([-a, b, -.4], [-a, -b, -.4], [-a, -b, h], [-a, b, h], 0);
    T.push([[a, -b, h], [a, b, h], [a, 0, s], 0], [[-a, b, h], [-a, -b, h], [-a, 0, s], 0]); a += r; b += r; h -= r * .9;
    q([-a, -b, h], [a, -b, h], [a, 0, s + .02], [-a, 0, s + .02], 1); q([a, b, h], [-a, b, h], [-a, 0, s + .02], [a, 0, s + .02], 1); return trikotniki(T);
  }
  Maketa.prototype.telo = function (d) { return { b: this.buf(d), n: d.length / 7 }; };

  /* naloži kvadrat 8,4 × 8,4 km okoli točke */
  Maketa.prototype.nalozi = function (pot, lat, lon, v) {
    var S = this, kx = M * Math.cos(lat * Math.PI / 180), a = indeks(lat - POL / M, lon - POL / kx), b = indeks(lat + POL / M, lon + POL / kx), q = [], st = S.stevec = (S.stevec || 0) + 1;
    for (var i = a[0]; i <= b[0]; i++) for (var j = a[1]; j <= b[1]; j++) q.push(ploscica(pot, i, j, v));
    return Promise.all(q).then(function (ps) { if (st !== S.stevec) return false; S.sestavi(ps.filter(Boolean), lat, lon, kx); return true; });
  };
  Maketa.prototype.sestavi = function (ps, lat, lon, kx) {
    var gl = this.gl, S = this, P = this.polje = new Polje(ps), z = new Float32Array(N * N), k = 2 * POL / (N - 1), x, y, i, mn = 1e9, mx = 0; this.lat = lat; this.lon = lon; this.kx = kx;
    for (y = 0; y < N; y++) for (x = 0; x < N; x++) { var h = P.visina(lat + (y * k - POL) / M, lon + (x * k - POL) / kx); z[y * N + x] = h === null ? NaN : h; if (h !== null) { mn = Math.min(mn, h); mx = Math.max(mx, h); } }
    for (i = 0; i < z.length; i++) if (z[i] !== z[i]) z[i] = mn;
    var dno = P.visina(lat, lon); this.dno = dno === null ? mn : dno; this.mx = mx;
    var Z = this.Z = function (X, Y) { var u = Math.min(N - 1.001, Math.max(0, (X + POL) / k)), w = Math.min(N - 1.001, Math.max(0, (Y + POL) / k)), a = u | 0, b = w | 0; u -= a; w -= b; var o = b * N + a; return ((z[o] * (1 - u) + z[o + 1] * u) * (1 - w) + (z[o + N] * (1 - u) + z[o + N + 1] * u) * w - S.dno) * NAD; };
    // odprtost neba (dve merili) in normale
    var g1 = zgladi(z, 3), g2 = zgladi(z, 11), T = new Float32Array(N * N * 3), O = new Uint8Array(N * N * 4), at = function (X, Y) { return z[Math.min(N - 1, Math.max(0, Y)) * N + Math.min(N - 1, Math.max(0, X))]; };
    for (y = 0; y < N; y++) for (x = 0; x < N; x++) {
      i = y * N + x; T[3 * i] = x * k - POL; T[3 * i + 1] = y * k - POL; T[3 * i + 2] = (z[i] - S.dno) * NAD;
      var nx = -(at(x + 1, y) - at(x - 1, y)) / (2 * k) * NAD, ny = -(at(x, y + 1) - at(x, y - 1)) / (2 * k) * NAD, l = Math.hypot(nx, ny, 1);
      O[4 * i] = (nx / l * .5 + .5) * 255; O[4 * i + 1] = (ny / l * .5 + .5) * 255; O[4 * i + 2] = (1 / l * .5 + .5) * 255; O[4 * i + 3] = 255 * Math.min(1, Math.max(0, .62 + (z[i] - g1[i]) / 90 + (z[i] - g2[i]) / 420));
    }
    var bris = S.stari || []; bris.forEach(function (b) { gl.deleteBuffer(b); });
    S.bP = S.buf(T); S.bO = S.buf(O);
    // stene
    var sp = (mn - S.dno) * NAD - 420, W = [], WN = [], WI = [], rob = function (n, f, no) { var o = W.length / 3; for (var i = 0; i < N; i++) { var p = f(i), zz = T[3 * p + 2]; W.push(T[3 * p], T[3 * p + 1], zz, T[3 * p], T[3 * p + 1], sp); WN.push(no[0], no[1], 128, 0, no[0], no[1], 128, Math.min(255, (zz - sp) / 1200 * 255)); if (i < N - 1) WI.push(o + 2 * i, o + 2 * i + 1, o + 2 * i + 2, o + 2 * i + 1, o + 2 * i + 3, o + 2 * i + 2); } };
    rob(0, function (i) { return i; }, [128, 0]); rob(1, function (i) { return (N - 1) * N + i; }, [128, 255]); rob(2, function (i) { return i * N; }, [0, 128]); rob(3, function (i) { return i * N + N - 1; }, [255, 128]);
    S.bW = S.buf(new Float32Array(W)); S.bWN = S.buf(new Uint8Array(WN)); S.bWI = S.buf(new Uint16Array(WI), gl.ELEMENT_ARRAY_BUFFER); S.nWI = WI.length; S.sp = sp;
    // barva tal
    var C = document.createElement('canvas'); C.width = C.height = 512; var c = C.getContext('2d'); c.imageSmoothingQuality = 'high'; c.fillStyle = '#6d6a4c'; c.fillRect(0, 0, 512, 512);
    var px = function (lo) { return ((lo - lon) * kx / (2 * POL) + .5) * 512; }, py = function (la) { return (.5 - (la - lat) * M / (2 * POL)) * 512; };
    ps.forEach(function (p) { var x0 = px(p.i * TLO), y0 = py((p.j + 1) * TLA), x1 = px((p.i + 1) * TLO), y1 = py(p.j * TLA); c.drawImage(p.barva, x0, y0, x1 - x0 + .6, y1 - y0 + .6); });
    tek(S.tB, C, 0); this.barvaC = C;
    // dan vrnitve: 256 × 256 (vrstica 0 je južna), v dvojnem merilu; bilinearno
    var D = new Uint8Array(256 * 256 * 4), q;
    for (y = 0; y < 256; y++) for (x = 0; x < 256; x++) { q = P.dan(lat + ((y + .5) / 256 - .5) * 2 * POL / M, lon + ((x + .5) / 256 - .5) * 2 * POL / kx) & 127; D[4 * (y * 256 + x)] = q * 2; D[4 * (y * 256 + x) + 3] = 255; }
    tek(S.tR, D, 256);
    function tek(t, d, n) {
      gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      if (n) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); else { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.generateMipmap(gl.TEXTURE_2D); }
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, n ? gl.LINEAR : gl.LINEAR_MIPMAP_LINEAR);
    }
    // hiše
    var H = [], J = [], HK = this.hise = [], rn = mulj(7);
    ps.forEach(function (p) { for (var i = 0; i < p.hise.length; i++) { var u = p.hise[i], X = ((p.i + ((u & 4095) + .5) / 4096) * TLO - lon) * kx, Y = ((p.j + 1 - ((u >>> 12 & 4095) + .5) / 4096) * TLA - lat) * M, d = u >>> 24; if (Math.abs(X) < POL - 25 && Math.abs(Y) < POL - 25) HK.push([X, Y, d]); } });
    HK.forEach(function (h) { var e = 30, gx = Z(h[0] + e, h[1]) - Z(h[0] - e, h[1]), gy = Z(h[0], h[1] + e) - Z(h[0], h[1] - e), r = Math.hypot(gx, gy) > 3 ? Math.atan2(gy, gx) + 1.5708 : Math.floor(rn() * 4) * .4; H.push(h[0], h[1], Z(h[0], h[1]), h[2]); J.push(17 + rn() * 7, r + (rn() - .5) * .3, rn(), rn() * .25); });
    S.bH = S.buf(new Float32Array(H)); S.bHJ = S.buf(new Float32Array(J)); S.nH = HK.length;
    // smreke: premešana mreža; kjer stoji hiša, jih ni
    var zas = {}; HK.forEach(function (h) { for (var a = -1; a < 2; a++) for (var b = -1; b < 2; b++) zas[(Math.round(h[0] / 24) + a) * 1000 + Math.round(h[1] / 24) + b] = 1; });
    var G = [], GJ = [], kor = S.redko ? 56 : 41; rn = mulj(3);
    for (y = -POL + 20; y < POL - 15; y += kor) for (x = -POL + 20; x < POL - 15; x += kor) {
      var X = x + (rn() - .5) * kor * .95, Y = y + (rn() - .5) * kor * .95, r1 = rn(), r2 = rn(), r3 = rn(), la = lat + Y / M, lo = lon + X / kx; if (Math.abs(X) > POL - 12 || Math.abs(Y) > POL - 12) continue; q = P.dan(la, lo);
      if (q === null || (q < 128 && r1 > .012) || zas[Math.round(X / 24) * 1000 + Math.round(Y / 24)]) continue;
      h = Z(X, Y); var nm = h / NAD + S.dno; if (nm > 1780 || (nm > 1550 && r1 < .5)) continue; G.push(X, Y, h - 2, q & 127); GJ.push((S.redko ? 42 : 34) * (.65 + .6 * r2), r3 * 6.28, r3 < sst(500, 1100, nm) * .55 + .28 ? r3 * .9 : .62 + .38 * r2, .15 + .35 * r2);
    }
    S.bG = S.buf(new Float32Array(G)); S.bGJ = S.buf(new Float32Array(GJ)); S.nG = G.length / 4;
    S.stari = [S.bP, S.bO, S.bW, S.bWN, S.bWI, S.bH, S.bHJ, S.bG, S.bGJ];
  };
  function mulj(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function zgladi(z, r) {                                      // drseče povprečje 2×
    var a = z, b; for (var k = 0; k < 2; k++) for (var o = 0; o < 2; o++) { b = new Float32Array(N * N); for (var j = 0; j < N; j++) { var s = 0, at = function (i) { i = Math.min(N - 1, Math.max(0, i)); return a[o ? i * N + j : j * N + i]; }, i; for (i = -r; i <= r; i++) s += at(i); for (i = 0; i < N; i++) { b[o ? i * N + j : j * N + i] = s / (2 * r + 1); s += at(i + r + 1) - at(i - r); } } a = b; } return a;
  }

  /* opoldanska višina sonca za dan po obratu */
  function soncniKot(dan, lat) { var d = -23.44 * Math.cos((dan) * 2 * Math.PI / 365.25); return 90 - lat + d; }

  Maketa.prototype.kamera = function (k, w, h) {
    var a = k.az * Math.PI / 180, p = k.p * Math.PI / 180, F = [Math.sin(a) * Math.cos(p), Math.cos(a) * Math.cos(p), Math.sin(p)], R = [Math.cos(a), -Math.sin(a), 0], U = [R[1] * F[2] - R[2] * F[1], R[2] * F[0] - R[0] * F[2], R[0] * F[1] - R[1] * F[0]];
    var c = [k.x || 0, k.y || 0, (k.z || 0) + (this.Z ? Math.max(0, this.Z(k.x || 0, k.y || 0)) : 0)], e = [c[0] - F[0] * k.d, c[1] - F[1] * k.d, c[2] - F[2] * k.d];
    if (this.Z && Math.abs(e[0]) < POL && Math.abs(e[1]) < POL) e[2] = Math.max(e[2], this.Z(e[0], e[1]) + 90);
    var t = Math.tan((k.fov || 30) * Math.PI / 360), as = w / h; if (as < 1) t *= Math.pow(1 / as, .55);
    var n = Math.max(20, k.d * .02), f = k.d + 16000, d = function (v) { return v[0] * e[0] + v[1] * e[1] + v[2] * e[2]; }, sx = 1 / (t * as), sy = 1 / t, A = (f + n) / (f - n), B = -2 * f * n / (f - n), oy = k.dvig || 0;
    return { M: [R[0] * sx, U[0] * sy + F[0] * oy, F[0] * A, F[0], R[1] * sx, U[1] * sy + F[1] * oy, F[1] * A, F[1], R[2] * sx, U[2] * sy + F[2] * oy, F[2] * A, F[2], -d(R) * sx, -d(U) * sy - d(F) * oy, -d(F) * A + B, -d(F)], e: e, F: F, X: R.map(function (v) { return v * t * as; }), Y: U.map(function (v) { return v * t; }), sy: sy, oy: oy };
  };
  Maketa.prototype.naZaslon = function (K, p, w, h) { var m = K.M, q = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return q <= 0 ? null : [(m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / q * w / 2 + w / 2, h / 2 - (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / q * h / 2, q]; };
  /* točka na terenu pod kazalcem → [x, y] v metrih */
  Maketa.prototype.zadetek = function (K, sx, sy, w, h) {
    var a = sx / w * 2 - 1, b = 1 - sy / h * 2 - K.oy, d = [0, 1, 2].map(function (i) { return K.F[i] + a * K.X[i] + b * K.Y[i]; }), t = 0, l = Math.hypot(d[0], d[1], d[2]);
    for (var i = 0; i < 1600; i++) { t += 18 / l; var X = K.e[0] + d[0] * t, Y = K.e[1] + d[1] * t; if (Math.abs(X) < POL && Math.abs(Y) < POL && K.e[2] + d[2] * t < this.Z(X, Y)) return [X, Y]; } return null;
  };

  Maketa.prototype.render = function (s) {
    var gl = this.gl, S = this, w = s.w, h = s.h, I = this.inst, pr = s.pr || 1; if (!this.bP) return null;
    var W = Math.round(w * pr), Hh = Math.round(h * pr); if (this.c.width !== W || this.c.height !== Hh) { this.c.width = W; this.c.height = Hh; }
    var K = this.K = this.kamera(s.kam, w, h), el = (soncniKot(s.dan, this.lat) + 6) * Math.PI / 180, uS = [-.42 * Math.cos(el), -.9075 * Math.cos(el), Math.sin(el)], uD = s.dan + .5;
    gl.viewport(0, 0, W, Hh); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
    var atr = function (p, ime, b, n, t, st, o, inst) { var l = p.a[ime]; if (l === undefined) return; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, t || gl.FLOAT, t === gl.UNSIGNED_BYTE, st || 0, o || 0); I.vertexAttribDivisorANGLE(l, inst ? 1 : 0); };
    var zac = function (p) { for (var i = 0; i < 8; i++) { gl.disableVertexAttribArray(i); I.vertexAttribDivisorANGLE(i, 0); } gl.useProgram(p.p); gl.uniformMatrix4fv(p.u.uM || null, false, K.M); gl.uniform3fv(p.u.uS || null, uS); gl.uniform1f(p.u.uD || null, uD); gl.uniform3fv(p.u.uOko || null, K.e); };
    // nebo
    gl.disable(gl.DEPTH_TEST); zac(this.pN); atr(this.pN, 'aP', this.bN, 2); var F = [0, 1, 2].map(function (i) { return K.F[i] - K.Y[i] * K.oy; }); gl.uniform3fv(this.pN.u.uF, F); gl.uniform3fv(this.pN.u.uX, K.X); gl.uniform3fv(this.pN.u.uY, K.Y); gl.uniform1f(this.pN.u.uT, sst(0, 80, s.dan)); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.DEPTH_TEST);
    // teren in stene
    zac(this.pT); atr(this.pT, 'aP', this.bP, 3); atr(this.pT, 'aN', this.bO, 4, gl.UNSIGNED_BYTE); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tB); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.tR); gl.uniform1i(this.pT.u.uB, 0); gl.uniform1i(this.pT.u.uR, 1); gl.activeTexture(gl.TEXTURE0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bIx); gl.drawElements(gl.TRIANGLES, this.nIx, gl.UNSIGNED_INT, 0);
    zac(this.pZ); atr(this.pZ, 'aP', this.bW, 3); atr(this.pZ, 'aN', this.bWN, 4, gl.UNSIGNED_BYTE); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.bWI); gl.drawElements(gl.TRIANGLES, this.nWI, gl.UNSIGNED_SHORT, 0);
    // smreke in hiše
    zac(this.pI); var P = this.pI;
    [[this.smreka, this.bG, this.bGJ, this.nG, 0], [this.hisa, this.bH, this.bHJ, this.nH, 1]].forEach(function (t) { if (!t[3]) return; atr(P, 'aP', t[0].b, 3, 0, 28, 0); atr(P, 'aN', t[0].b, 3, 0, 28, 12); atr(P, 'aC', t[0].b, 1, 0, 28, 24); atr(P, 'aI', t[1], 4, 0, 0, 0, 1); atr(P, 'aJ', t[2], 4, 0, 0, 0, 1); gl.uniform1f(P.u.uH, t[4]); gl.uniform1f(P.u.uV, t[4] ? 1.25 + .75 * sst(3500, 9000, s.kam.d) : 1); I.drawArraysInstancedANGLE(gl.TRIANGLES, 0, t[0].n, t[3]); });
    // lučke
    if (this.nH) { zac(this.pL); atr(this.pL, 'aI', this.bH, 4); gl.uniform1f(this.pL.u.uPx, Hh / 2 * K.sy); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.drawArrays(gl.POINTS, 0, this.nH); gl.depthMask(true); gl.disable(gl.BLEND); }
    if (this.x && s.napisi !== false) this.napis(s, K, w, h, pr);
    return K;
  };
  Maketa.prototype.napis = function (s, K, w, h, pr) {
    var o = this.o, x = this.x, S = this; if (o.width !== Math.round(w * pr) || o.height !== Math.round(h * pr)) { o.width = Math.round(w * pr); o.height = Math.round(h * pr); }
    x.setTransform(pr, 0, 0, pr, 0, 0); x.clearRect(0, 0, w, h); var vz = [], g = s.k || 1; x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.lineJoin = 'round';
    this.kraji.forEach(function (k) {                          // {ime, x, y, moj}
      if (Math.abs(k.x) > POL - 150 || Math.abs(k.y) > POL - 150) return; var z = S.Z(k.x, k.y), v = (k.moj ? 330 : 230), a = S.naZaslon(K, [k.x, k.y, z + 30], w, h), b = S.naZaslon(K, [k.x, k.y, z + v], w, h); if (!a || !b) return;
      var f = (k.moj ? 19 : 14) * g; x.font = (k.moj ? 700 : 600) + ' ' + f + 'px Inter,sans-serif'; var m = x.measureText(k.ime).width / 2 + 6, r = [b[0] - m, b[1] - f - 4, b[0] + m, b[1] + 6]; if (r[0] < 4 || r[2] > w - 4 || r[1] < (s.zgoraj || 0) || r[3] > h - (s.spodaj || 0)) return;
      if (vz.some(function (q) { return q[0] < r[2] && q[2] > r[0] && q[1] < r[3] && q[3] > r[1]; })) return; vz.push(r);
      x.strokeStyle = 'rgba(255,255,255,.55)'; x.lineWidth = 1.2 * g; x.beginPath(); x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1] + 5); x.stroke(); x.strokeStyle = 'rgba(8,14,34,.82)'; x.lineWidth = 4 * g; x.strokeText(k.ime, b[0], b[1]); x.fillStyle = k.moj ? '#ffd766' : '#fff'; x.fillText(k.ime, b[0], b[1]);
    });
    if (s.moj) { var z = this.Z(s.moj[0], s.moj[1]), a = this.naZaslon(K, [s.moj[0], s.moj[1], z], w, h); if (a) { x.fillStyle = '#ffd766'; x.strokeStyle = '#1a1230'; x.lineWidth = 2 * g; x.beginPath(); x.arc(a[0], a[1] - 22 * g, 9 * g, Math.PI * .86, Math.PI * .14); x.lineTo(a[0], a[1]); x.closePath(); x.fill(); x.stroke(); x.fillStyle = '#1a1230'; x.beginPath(); x.arc(a[0], a[1] - 22 * g, 3.4 * g, 0, 7); x.fill(); } }
  };
  root.Maketa = Maketa; root.MaketaOrodja = { ploscica: ploscica, indeks: indeks, Polje: Polje, soncniKot: soncniKot, POL: POL, M: M, NAD: NAD, sst: sst };
})(typeof window !== 'undefined' ? window : globalThis);
