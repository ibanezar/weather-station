/* /medved/ — prizor: medved pred brlogom, izrisan dvakrat (v soncu in pod oblaki); razmerje med slikama določa vreme. Pod njim zimska karta, kjer relief meče sence samo tam, kjer sije sonce.
   WebGL brez knjižnic, čista funkcija stanja: stran, slika za deljenje in video rišejo isto. Slike in posnetke medveda naredi tools/medved_izris/ (enkratno, Blender). */
(function (root) {
  'use strict';
  var SW = 1600, SH = 2000, IZ = { x: 144, y: 1072, w: 1296, h: 656 };      // SW × SH: ozadje (točke); IZ: izrez posnetka medveda v njem
  var OKVIR = [12.9, 45.05, 17.1, 47.15], K = [13.28, 45.36, 16.72, 46.95];   // OKVIR: razpon slik iz /prvo-sonce/; K: prikazani del karte
  var VS = 'attribute vec2 a;varying vec2 v;void main(){v=a*.5+.5;gl_Position=vec4(a,0.,1.);}', P = 'precision highp float;varying vec2 v;';
  var SUM = 'float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float n1(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1.,0.)),f.x),mix(h1(i+vec2(0.,1.)),h1(i+vec2(1.,1.)),f.x),f.y);}float fb(vec2 p){return n1(p)*.55+n1(p*2.1+7.)*.29+n1(p*4.3+3.)*.16;}';
  var FS_M = P + SUM + 'uniform sampler2D uS,uO,uA,uB;uniform vec4 uV,uI;uniform float uSo,uT,uMa,uMix,uSn,uDih,uAs;' +
    'vec3 med(sampler2D t,vec2 q,float s){vec2 e=vec2(.0008,.0012);q=clamp(q,e,1.-e);vec3 a=texture2D(t,vec2(q.x,q.y*.5)).rgb,b=texture2D(t,vec2(q.x,.5+q.y*.5)).rgb;return mix(b,a,s);}' +
    'float kos(vec2 p,float g,float r){vec2 i=floor(p*g),f=fract(p*g)-.5;float k=h1(i);if(k>.42)return 0.;f-=(vec2(h1(i+3.1),h1(i+7.7))-.5)*.6;return smoothstep(r,r*.25,length(f))*(.45+.55*h1(i+1.7));}' +
    'void main(){vec2 u=vec2(mix(uV.x,uV.z,v.x),mix(uV.w,uV.y,v.y));float m=4.*uSo*(1.-uSo);float s=clamp(uSo+(fb(u*vec2(2.2,3.4)-vec2(uT*.055,uT*.01))-.5)*1.5*m,0.,1.);s=smoothstep(0.,1.,s);' +
    'vec3 c=mix(texture2D(uO,u).rgb,texture2D(uS,u).rgb,s);vec2 q=(u-uI.xy)/uI.zw;vec2 d=min(q,1.-q)*vec2(uI.z*1.25/uI.w,1.);float ma=smoothstep(.0,.045,min(d.x,d.y))*uMa;' +
    'if(ma>0.){vec3 b=med(uA,q,s);if(uMix>0.)b=mix(b,med(uB,q,s),uMix);c=mix(c,b,ma);}' +
    /* sapa pred gobcem, samo ko stoji */
    'if(uDih>0.){float f=fract(uT/3.1),r=.012+.055*f;vec2 g=(u-vec2(.452+.040*f,.684-.012*f))*vec2(1.,1.25);float a=exp(-dot(g,g)/(r*r))*smoothstep(0.,.10,f)*(1.-f)*(1.-f)*uDih*(.35+.9*fb(u*38.+vec2(-uT*.4,uT*.2)));c=mix(c,vec3(.93,.96,1.),a*.42);}' +
    /* iskrenje snega v soncu */
    'float l=dot(c,vec3(.3,.6,.1));vec2 z=u*vec2(520.,650.);vec2 zi=floor(z);float k=fract(sin(dot(mod(zi,97.),vec2(12.9898,78.233))+dot(floor(zi/97.),vec2(3.17,7.31)))*4375.545),k2=fract(k*571.3);float i=step(.9965,k)*pow(max(0.,sin(uT*(.5+k2)+k2*40.)),14.)*smoothstep(.62,.86,l)*s*smoothstep(.45,.62,u.y);vec2 o=fract(z)-.5;c+=i*exp(-dot(o,o)*22.)*.55;' +
    'if(uSn>0.){vec2 w=vec2(v.x*uAs,v.y);float a=0.;for(int j=0;j<4;j++){float q1=float(j),g=9.+q1*7.;a+=kos(w+vec2(sin(uT*.35+q1*2.+v.y*3.)*.03+uT*.018*(4.-q1),uT*(.17-.028*q1)),g,.10+.035*q1)*(.95-.16*q1);}c=mix(c,vec3(.97,.98,1.),clamp(a*uSn,0.,.92));}' +
    'gl_FragColor=vec4(c,1.);}';
  /* karta: relief.webp ima v zgornjih dveh četrtinah naklona vzhod–zahod in sever–jug; visine.webp: R višina, B Slovenija; barva.webp: gozd in voda */
  var FS_K = P + SUM + 'uniform sampler2D uR,uH,uT,uP;uniform vec4 uV;uniform float uT0;' +
    'void main(){vec2 u=vec2(mix(uV.x,uV.z,v.x),mix(uV.w,uV.y,v.y));vec2 r=clamp(u,.0012,.9988)*.5;vec2 g=vec2(texture2D(uR,r).r,texture2D(uR,r+vec2(.5,0.)).r)-.5;float h=texture2D(uH,u).r;h*=h;float sl=texture2D(uH,u).b;vec3 t=texture2D(uT,u).rgb;' +
    'vec3 n=normalize(vec3(g*vec2(-1.55,1.55),1.));float so=texture2D(uP,vec2(v.x,1.-v.y)).r;so=smoothstep(.36,.64,so+(fb(u*26.+uT0*.03)-.5)*.16);float voda=smoothstep(.02,.07,t.b-t.r),goz=smoothstep(.36,.20,dot(t,vec3(.3,.55,.15)))*(1.-voda);' +
    'float L=max(dot(n,normalize(vec3(-.80,.22,.52))),0.),M=max(dot(n,normalize(vec3(-.2,.3,1.))),0.);vec3 al=mix(vec3(.93,.95,.98),vec3(.44,.53,.52),goz*.62);al=mix(al,vec3(.32,.46,.60),voda);' +
    'vec3 a=al*(vec3(.40,.53,.80)+vec3(.86,.62,.20)*smoothstep(.02,.92,L));vec3 b=al*vec3(.60,.655,.74)*(.28+.80*M*M);vec3 c=mix(b,a,so);' +
    'float rb=1.-smoothstep(0.,.40,abs(sl-.5));vec3 z=mix(vec3(.60,.68,.80),vec3(.72,.79,.88),M);z=mix(z,vec3(.50,.62,.76),voda);c=mix(z,c,smoothstep(.4,.6,sl));c=mix(c,vec3(1.),rb*.75);gl_FragColor=vec4(c,1.);}';
  function prog(gl, fs) {
    var p = gl.createProgram(); [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, fs]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, q[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'senčilnik'); gl.attachShader(p, s); });
    gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('povezava'); return { p: p, u: {} };
  }
  function Osnova(cv, fs) {
    var gl = this.gl = cv.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('webgl'); this.cv = cv; this.pr = prog(gl, fs); this.T = {};
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.useProgram(this.pr.p);
  }
  Osnova.prototype.tex = function (ime, src, enota) {
    var gl = this.gl, t = this.T[ime]; gl.activeTexture(gl.TEXTURE0 + enota); if (!t) { t = this.T[ime] = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q[0], q[1]); }); } else gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); if (src) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(4)); this.set(ime, enota, true);
  };
  Osnova.prototype.set = function (ime, x, cel) { var gl = this.gl, u = this.pr.u; if (!(ime in u)) u[ime] = gl.getUniformLocation(this.pr.p, ime); if (cel) gl.uniform1i(u[ime], x); else if (typeof x === 'number') gl.uniform1f(u[ime], x); else gl.uniform4f(u[ime], x[0], x[1], x[2], x[3]); };
  Osnova.prototype.risi = function (w, h) { if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; } this.gl.viewport(0, 0, w, h); this.gl.drawArrays(this.gl.TRIANGLES, 0, 3); };
  /* kader v točkah ozadja: pokončno platno pokaže vse, ležeče odreže nebo in del snega; pr = 0…1 počasno približanje medvedu */
  function kader(as, pr) { var W = Math.min(SW, SH * as), H = W / as, z = 1 - .07 * (pr || 0), dno = Math.min(SH, 1716 + Math.max(0, H - 900) * .26), x = Math.max(0, Math.min(SW - W, 780 - W / 2)), y = Math.max(0, dno - H), fx = .46, fy = .72; return [x + W * (1 - z) * fx, y + H * (1 - z) * fy, x + W * (1 - z) * fx + W * z, y + H * (1 - z) * fy + H * z]; }
  function Prizor(cv, sl) { this.o = new Osnova(cv, FS_M); this.o.tex('uS', sl.sonce, 0); this.o.tex('uO', sl.oblak, 1); this.o.tex('uA', null, 2); this.o.tex('uB', null, 3); this.o.set('uI', [IZ.x / SW, IZ.y / SH, IZ.w / SW, IZ.h / SH]); }
  Prizor.prototype.slicica = function (a, b) { if (a) this.o.tex('uA', a, 2); if (b) this.o.tex('uB', b, 3); };
  /* s: {w, h, t, sonce 0…1, medved 0…1, mix 0…1, sneg 0…1, sapa 0…1, pr} */
  Prizor.prototype.render = function (s) { var o = this.o, k = kader(s.w / s.h, s.pr); o.set('uV', [k[0] / SW, k[1] / SH, k[2] / SW, k[3] / SH]); o.set('uSo', s.sonce); o.set('uT', s.t || 0); o.set('uMa', s.medved || 0); o.set('uMix', s.mix || 0); o.set('uSn', s.sneg || 0); o.set('uDih', s.sapa || 0); o.set('uAs', s.w / s.h); o.risi(s.w, s.h); };

  function uv(lon, lat) { return [(lon - OKVIR[0]) / (OKVIR[2] - OKVIR[0]), (OKVIR[3] - lat) / (OKVIR[3] - OKVIR[1])]; }
  var KAS = (K[2] - K[0]) * Math.cos(46.15 * Math.PI / 180) / (K[3] - K[1]);                                                    // razmerje širina : višina karte
  function Karta(cv, ov, kraji, sl) { this.o = new Osnova(cv, FS_K); this.ov = ov; this.kraji = kraji; this.ik = [sl.oblakIkona, sl.sonceIkona]; this.o.tex('uR', sl.relief, 0); this.o.tex('uH', sl.visine, 1); this.o.tex('uT', sl.barva, 2); var a = uv(K[0], K[3]), b = uv(K[2], K[1]); this.o.set('uV', [a[0], a[1], b[0], b[1]]); }
  Karta.prototype.xy = function (i) { var k = this.kraji[i]; return [(k[2] - K[0]) / (K[2] - K[0]), (K[3] - k[1]) / (K[3] - K[1])]; };
  /* polje senc: vrednost 0…1 za vsak kraj, vmes tehtano povprečje bližnjih krajev */
  Karta.prototype.nastavi = function (z) {
    this.z = z; var W = 138, H = Math.round(W / KAS), c = document.createElement('canvas'), x, d, L = this.kraji.map(function (_, i) { var p = this.xy(i); return [p[0] * W, p[1] * H]; }, this); c.width = W; c.height = H; x = c.getContext('2d'); d = x.createImageData(W, H);
    for (var j = 0, o = 0; j < H; j++) for (var i = 0; i < W; i++, o += 4) { var s = 0, w = 0; for (var k = 0; k < L.length; k++) { var a = L[k][0] - i - .5, b = L[k][1] - j - .5, q = 1 / Math.pow(a * a + b * b + 1.2, 2); s += q * z[k]; w += q; } d.data[o] = d.data[o + 1] = d.data[o + 2] = 255 * s / w; d.data[o + 3] = 255; }
    x.putImageData(d, 0, 0); this.o.tex('uP', c, 3);
  };
  /* kraji z medvedkom: največji, a ne preblizu drug drugemu (r v točkah platna) */
  Karta.prototype.izbor = function (w, h, r) { var S = this, L = [], red = this.kraji.map(function (k, i) { return i; }).filter(function (i) { return S.kraji[i][3] < 1300; }).sort(function (a, b) { return S.kraji[b][4] - S.kraji[a][4]; }); red.forEach(function (i) { var p = S.xy(i), x = p[0] * w, y = p[1] * h; if (L.every(function (q) { return Math.pow(q[1] - x, 2) + Math.pow((q[2] - y) * 1.35, 2) > r * r; })) L.push([i, x, y]); }); return L; };
  /* s: {w, h, k (gostota), t, moj, napisi} */
  Karta.prototype.render = function (s) {
    this.o.set('uT0', s.t || 0); this.o.risi(s.w, s.h); var c = this.ov, k = s.k || 1, S = this; if (c.width !== s.w || c.height !== s.h) { c.width = s.w; c.height = s.h; } var x = c.getContext('2d'); x.clearRect(0, 0, s.w, s.h); var v = s.vel || Math.max(36, Math.min(66, s.w / k / 15)), I = this.izbor(s.w, s.h, v * 1.62 * k), ima = {}, mp = s.moj >= 0 && this.xy(s.moj); if (mp) I = I.filter(function (q) { return Math.hypot(q[1] - mp[0] * s.w, (q[2] - mp[1] * s.h) * 1.2) > v * 1.7 * k; });
    I.forEach(function (q) { ima[q[0]] = 1; }); this.kraji.forEach(function (_, i) { if (ima[i]) return; var p = S.xy(i); x.beginPath(); x.arc(p[0] * s.w, p[1] * s.h, 2.1 * k, 0, 7); x.fillStyle = S.z[i] > .5 ? '#d98200' : '#53647f'; x.fill(); });
    x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.lineJoin = 'round'; I.sort(function (a, b) { return a[2] - b[2]; });
    var medo = function (X, Y, i, m) { var g = S.ik[S.z[i] > .5 ? 1 : 0], b = v * k * m * 1.5; x.drawImage(g, X - b * .19, Y - b * .46, b, b * g.height / g.width); };
    I.forEach(function (q) { if (q[0] !== s.moj) medo(q[1], q[2], q[0], 1); });
    if (s.napisi !== false) I.slice().sort(function (a, b) { return S.kraji[b[0]][4] - S.kraji[a[0]][4]; }).slice(0, s.w / k > 620 ? 40 : 9).forEach(function (q) { if (q[0] !== s.moj) napis(x, S.kraji[q[0]][0], q[1], q[2] + v * .34 * k, 600, 12 * k, k); });
    if (s.moj >= 0) { var p = this.xy(s.moj), X = p[0] * s.w, Y = p[1] * s.h; x.beginPath(); x.arc(X, Y, 5 * k, 0, 7); x.fillStyle = '#fff'; x.fill(); x.lineWidth = 3 * k; x.strokeStyle = '#12305f'; x.stroke(); medo(X, Y - 3 * k, s.moj, 1.75); var pw = 0; x.font = '700 ' + 17 * k + 'px Inter,system-ui,sans-serif'; pw = x.measureText(this.kraji[s.moj][0]).width / 2 + 6 * k; napis(x, this.kraji[s.moj][0], Math.max(pw, Math.min(s.w - pw, X)), Math.min(s.h - 6 * k, Y + v * .58 * k), 700, 17 * k, k * 1.3); }
  };
  function napis(x, t, X, Y, deb, px, k) { x.font = deb + ' ' + px + 'px Inter,system-ui,sans-serif'; x.lineWidth = 3.4 * k; x.strokeStyle = 'rgba(255,255,255,.92)'; x.strokeText(t, X, Y); x.fillStyle = '#10264a'; x.fillText(t, X, Y); }
  root.MedvedPrizor = { Prizor: Prizor, Karta: Karta, kader: kader, KAS: KAS, IZ: IZ, SW: SW, SH: SH, OKVIR: OKVIR };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.MedvedPrizor;
})(typeof window !== 'undefined' ? window : globalThis);
