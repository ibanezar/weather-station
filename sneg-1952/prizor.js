/* /sneg-1952/: hiša, merilna palica, človek in sneg. Čista funkcija stanja: render({w, h, cm, visina, t, pada}) nariše isto na strani, sliki za deljenje in v videu.
   Sličice hiše so izrisane pri višinah VIS (tools/sneg_1952_izris/), vmes rob snega določa prag.webp: višina snega, pri kateri sneg zakrije posamezno točko slike.
   KAM in LIKA zapiše tools/sneg_1952_izris/pakiraj.py. */
(function () {
  'use strict';
  var KAM = /*KAM*/{"d": 9.323322, "dz": -0.181882, "x": 1.558584, "xz": 0.0, "y": -3.549622, "yz": 1.902275, "vdol": -0.017644}/*KAM*/, LIKA = /*LIKA*/{"odrasel": {"o": [0.60375, 0.52063, 0.72562, 0.90023], "n": [0.66717, 0.88073]}, "otrok": {"o": [0.60437, 0.51463, 0.725, 0.90023], "n": [0.66717, 0.88073]}}/*LIKA*/;
  var VIS = [0, 10, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220, 240, 260, 280], OTROK = 140;       // pod 140 cm stoji pred hišo otrok
  /* navpična lega (delež višine slike) točke z metrov nad tlemi tam, kjer stoji človek, in njen vodoravni položaj */
  function lega(z) { var d = KAM.d + KAM.dz * z; return { x: .5 + (KAM.x + KAM.xz * z) / d, y: .5 - (KAM.y + KAM.yz * z) / d }; }
  function par(cm) { var i = 0; while (i < VIS.length - 2 && cm > VIS[i + 1]) i++; return { a: i, b: i + 1, m: Math.min(1, Math.max(0, (cm - VIS[i]) / (VIS[i + 1] - VIS[i]))) }; }
  /* izrez slike za oder w × h: cela višina ali cela širina, palica in človek ostaneta v kadru */
  function izrez(w, h) { var R = 1.2, r = w / h, cx = .468, cy = .54, sx = 1, sy = 1; if (r < R) sx = r / R; else sy = R / r; var x = Math.min(1 - sx, Math.max(0, cx - sx / 2)), y = Math.min(1 - sy, Math.max(0, cy - sy / 2)); return [x, y, x + sx, y + sy]; }
  var api = { VIS: VIS, OTROK: OTROK, KAM: KAM, LIKA: LIKA, lega: lega, par: par, izrez: izrez };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; if (typeof window === 'undefined') return;

  var VS = 'attribute vec2 a;varying vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}';
  var FS = 'precision highp float;varying vec2 v;uniform sampler2D uA,uB,uP,uL;uniform vec4 uV,uR,uE;uniform vec3 uH;uniform vec2 uN,uS;uniform float uT,uPa,uC;' +
    'float r2(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}' +
    'float sn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(r2(i),r2(i+vec2(1.,0.)),f.x),mix(r2(i+vec2(0.,1.)),r2(i+1.),f.x),f.y);}' +
    'float kos(vec2 p,float g,float r){vec2 q=p*g,i=floor(q),f=fract(q)-.5;float k=r2(i+g);vec2 o=(vec2(k,fract(k*57.3))-.5)*.62;return step(k,.62)*(1.-smoothstep(r*.25,r,length(f-o)));}' +
    'void main(){vec2 u=vec2(mix(uV.x,uV.z,v.x),mix(uV.y,uV.w,v.y));vec2 pr=texture2D(uP,u).rg;float t=(pr.r+(pr.g-.5)/255.)*320.-10.,h=uH.x;vec3 A=texture2D(uA,u).rgb,B=texture2D(uB,u).rgb,M=mix(A,B,uH.z>uH.y?(h-uH.y)/(uH.z-uH.y):0.);float m=(h-uH.y)/(uH.z-uH.y);' +
    'float z=t+(sn(u*vec2(90.,20.))-.5)*1.4;vec3 zid=mix(A,B,m*smoothstep(uH.z-1.,uH.z+2.,t)),sneg=mix(M,B,smoothstep(uH.y-7.,uH.y-2.,t));vec3 c=uH.y<1.?M:mix(sneg,zid,smoothstep(-1.1,1.1,z-h));float bs=(1.-smoothstep(-1.1,1.1,z-h))*(uH.y<1.?m:1.);c=mix(c,min(vec3(1.),pow(c,vec3(.80))*vec3(.985,1.02,1.085)),bs);' +
    // senca in vdolbina ob nogah, nato človek; pod snegom ostane komaj viden obris
    'vec2 q=(u-uR.xy)/(uR.zw-uR.xy);vec2 e=(u-uE.xy)/uE.zw;float vb=exp(-dot(e,e)*1.6)*smoothstep(-.9,.5,e.y);c*=1.-uC*.34*vb;' +
    'if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){vec4 l=texture2D(uL,q);float rob=uS.x+(sn(vec2(u.x*70.,3.))-.5)*.006+(sn(vec2(u.x*220.,7.))-.5)*.003;float nad=1.-smoothstep(-uS.y,uS.y,u.y-rob);float bl=smoothstep(-.030,0.,u.y-rob);vec3 L=l.rgb/max(l.a,.004);L=mix(L,L*vec3(.80,.86,1.)+vec3(.03,.04,.07),bl*.55);' +
    'c=mix(c,L,l.a*nad);float ob=l.a*(1.-nad);c=mix(c,c*vec3(.70,.77,.92),ob*uC*.62);}' +
    'if(uPa>0.){vec2 w=vec2(v.x*uN.x/uN.y,v.y);float a=0.;for(int j=0;j<5;j++){float k=float(j),g=26.-k*4.6;a+=kos(w+vec2(sin(uT*.5+k*2.1+v.y*2.6)*.022-uT*.035,-uT*(.16+.055*k)),g,.10+.035*k)*(.42+.11*k);}c=mix(c,vec3(.95,.97,1.),clamp(a*uPa,0.,.93));}' +
    'gl_FragColor=vec4(c,1.);}';
  function Prizor(cv) {
    var gl = this.gl = cv.getContext('webgl', { antialias: false, preserveDrawingBuffer: true, alpha: false }); if (!gl) throw new Error('WebGL'); this.cv = cv; this.T = {}; this.U = {};
    var p = gl.createProgram(); [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, q[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'senčilnik'); gl.attachShader(p, s); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('povezava'); gl.useProgram(p); this.p = p; gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); var a = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    var me = this; ['uA', 'uB', 'uP', 'uL'].forEach(function (n, i) { gl.uniform1i(me.u(n), i); });
  }
  Prizor.prototype.u = function (n) { return n in this.U ? this.U[n] : (this.U[n] = this.gl.getUniformLocation(this.p, n)); };
  /* k: indeks sličice hiše 0–15, 'prag', 'odrasel' ali 'otrok' */
  Prizor.prototype.dodaj = function (k, im) {
    var gl = this.gl, t = gl.createTexture(); gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, k === 'odrasel' || k === 'otrok'); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
    [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(function (q) { gl.texParameteri(gl.TEXTURE_2D, q[0], q[1]); }); this.T[k] = t;
  };
  Prizor.prototype.ima = function (cm) { var p = par(cm); return !!(this.T[p.a] && this.T[p.b]); };
  Prizor.prototype.render = function (s) {
    var gl = this.gl, me = this, cv = this.cv, p = par(s.cm), lik = s.visina < OTROK ? 'otrok' : 'odrasel', L = LIKA[lik], V = izrez(s.w, s.h); if (cv.width !== s.w || cv.height !== s.h) { cv.width = s.w; cv.height = s.h; } gl.viewport(0, 0, s.w, s.h);
    if (!this.T[p.b]) { var z = p.a; while (z > 0 && !this.T[z]) z--; p.a = p.b = z; } else if (!this.T[p.a]) p.a = p.b;
    [p.a, p.b, 'prag', lik].forEach(function (k, i) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, me.T[k] || null); });
    var f = s.visina / 175, n = lega(0), rob = lega(s.cm / 100 + KAM.vdol), R = [n.x + (L.o[0] - L.n[0]) * f, n.y + (L.o[1] - L.n[1]) * f, n.x + (L.o[2] - L.n[0]) * f, n.y + (L.o[3] - L.n[1]) * f];
    gl.uniform4fv(this.u('uV'), V); gl.uniform4fv(this.u('uR'), R); gl.uniform4f(this.u('uE'), rob.x, rob.y + .004, .062 * Math.min(1, f + .1), .017); gl.uniform3f(this.u('uH'), p.a === p.b ? VIS[p.a] : s.cm, VIS[p.a], p.a === p.b ? VIS[p.a] + 1 : VIS[p.b]); gl.uniform2f(this.u('uN'), s.w, s.h);
    gl.uniform2f(this.u('uS'), s.cm < .5 ? 2 : rob.y, .0016); gl.uniform1f(this.u('uT'), s.t || 0); gl.uniform1f(this.u('uPa'), s.pada || 0); gl.uniform1f(this.u('uC'), Math.min(1, s.cm / 8) * (s.cm > s.visina + 4 ? .55 : 1)); gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  api.Prizor = Prizor; window.SnegPrizor = api;
})();
