"""Predlog prizora za /kurenti/ (OSNUTEK): kurenti na reliefu Slovenije, pred njimi sneg, za njimi pomlad. DEM: Copernicus GLO-30, 12–17° E, 45–48° N, 900 točk na stopinjo (npy, m).

    v/bin/python tools/kurent_prizor.py izhod.png 1600 1000 30 1.0 2 dem.npy
"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kurent_lik.py')).read().split("if __name__")[0])
import time
from scipy import ndimage as nd
iz, W, H_, smp, gs, kor = sys.argv[1], *map(int, sys.argv[2:5]), float(sys.argv[5]), int(sys.argv[6]); t0 = time.time(); reset()
Q = 1 / 16.; KX, KY = 111.32 * math.cos(math.radians(46.2)), 111.32; XY = lambda lo, la: ((lo - 15) * KX * Q, (la - 46.1) * KY * Q); EX = 3.0
D = np.load(sys.argv[7])[360:2430]; D = nd.gaussian_filter(D, 1.1 * kor / 2)[::kor, ::kor]; ny, nx = D.shape; lo = 12 + np.arange(nx) * kor / 900; la = 48 - (360 + np.arange(ny) * kor) / 900; X, Y = np.meshgrid((lo - 15) * KX * Q, (la - 46.1) * KY * Q); Zt = np.maximum(D, 0) / 1000 * Q * EX
r = np.random.default_rng(3); sum_ = lambda sh, ns: sum(nd.zoom(r.standard_normal((n, int(n * 1.8))).astype('f4'), (sh[0] / n, sh[1] / int(n * 1.8)), order=2)[:sh[0], :sh[1]] * w for n, w in ns)
nz = sum_(D.shape, ((9, 1), (30, .5), (110, .3), (380, .2))); nz /= nz.std()
KJE = [('pernati', XY(15.02, 45.98), -34, dict(kD=(.17, -.30, .72), sD=(.20, -.16, .36), kL=(-.15, -.02, .54), sL=(-.19, .24, .26), kom=(.60, .02, 1.50), rok=(.74, -.06, 1.84), kij=(.38, .02, 1.), dvig=-.02, zv=.45, nag=.06)), ('rogati', XY(15.50, 46.07), -30, dict(kD=(.15, -.10, .50), sD=(.18, .24, .22), kL=(-.17, -.30, .72), sL=(-.18, -.16, .36), kom=(.52, -.16, 1.36), rok=(.70, -.42, 1.62), kij=(.15, -.35, 1), kom2=(-.46, -.02, 1.14), rok2=(-.52, -.34, 1.02), dvig=.02, zv=.5, nag=.02)), ('pernati', XY(15.98, 46.33), -36, dict(kD=(.16, -.26, .70), sD=(.2, -.02, .34), kL=(-.15, 0, .52), sL=(-.2, .28, .30), kom=(.56, .0, 1.56), rok=(.62, -.10, 1.94), kij=(.1, -.05, 1), dvig=-.08, nag=.10))]
fx = KJE[0][1][0] - 1.15; meja = X - fx - .22 * Y - .55 * nz * .55; pom = np.clip(meja / .9 + .5, 0, 1); pom = pom * pom * (3 - 2 * pom)   # 0 zima, 1 pomlad
vis = np.clip((D + nz * 90 - 1350 + 250 * 0) / 420, 0, 1); gx, gy = np.gradient(Zt, Y[:, 0], X[0]); strm = np.clip(np.hypot(gx, gy) / 1.6, 0, 1); goz = np.clip(.5 + .45 * sum_(D.shape, ((160, 1), (420, .8))) * .6 + (D - 350) / 700, 0, 1)
trava, gozd, sn, sk = [np.array(c, 'f4') for c in ((.24, .36, .07), (.05, .125, .045), (.90, .94, 1.), (.24, .24, .25))]
zel = trava * (1 - goz[..., None]) + gozd * goz[..., None]; zel = zel * (1 + .10 * nz[..., None]); s1 = vis[..., None]; zel = zel * (1 - s1) + sn * s1; zim = sn * (1 - .40 * strm[..., None]) + sk * .40 * strm[..., None]; zim = zim * (1 - .16 * (goz * (1 - vis))[..., None]); C = zim * (1 - pom[..., None]) + zel * pom[..., None]; rob = np.exp(-(meja / .16) ** 2)[..., None]; C = C * (1 - rob * .55) + np.array((.17, .11, .06)) * rob * .55
dal = np.clip((Y - 2) / 11, 0, .75)[..., None]; C = C * (1 - dal) + np.array((.55, .66, .82)) * dal
P = np.stack([X, Y, Zt], -1).astype('f4').reshape(-1, 3); i = np.arange(ny * nx).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); me = bpy.data.meshes.new('teren'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype('i4')); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, 'i4')); me.update(); me.shade_smooth()
a = me.color_attributes.new('barva', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.clip(C, 0, 1), np.ones(C.shape[:2] + (1,))], -1).astype('f4').ravel()); m = mat('teren', r=.85); v = m.node_tree.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'barva'; m.node_tree.links.new(v.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); me.materials.append(m); link(bpy.data.objects.new('teren', me)); print('teren', len(P), round(time.time() - t0, 1), flush=True)
zz = lambda x, y: Zt[np.clip(np.searchsorted(-Y[:, 0], -np.asarray(y)), 0, ny - 1), np.clip(np.searchsorted(X[0], x), 0, nx - 1)]
for n, (tip, (x, y), kot, po) in enumerate(KJE):
    pred = set(bpy.data.objects); kurent(tip, gs * (1 if n == 0 else .7), po, 7 + n); M = Matrix.Translation((x, y, float(zz(x, y)))) @ Matrix.Rotation(math.radians(kot), 4, 'Z')
    for o in bpy.data.objects:
        if o not in pred: o.matrix_world = M @ o.matrix_world
def drobci(ime, C_, R_, ms, kapa=False):       # veliko majhnih teles v eni mreži: dvojne piramide (sneg) ali čašice (cvetje)
    k = 6; w = np.arange(k) / k * 2 * np.pi; n = len(C_); z0, z1, rr = ((0, 1.5, .85) if kapa else (-1, 1, 1)); V = np.zeros((n, k + 2, 3)); V[:, :k] = np.stack([np.cos(w) * rr, np.sin(w) * rr, np.zeros(k) + (1.25 if kapa else 0)], -1); V[:, k] = (0, 0, z0); V[:, k + 1] = (0, 0, z1 if not kapa else .55); V = V * np.asarray(R_)[:, None, None] + C_[:, None]; f = [(j, (j + 1) % k, k) for j in range(k)] + [(j, (j + 1) % k, k + 1) for j in range(k)]; F = (np.array(f)[None] + np.arange(n)[:, None, None] * (k + 2)).reshape(-1, 3); me = bpy.data.meshes.new(ime); me.from_pydata(V.reshape(-1, 3).tolist(), [], F.tolist())
    for q in ms: me.materials.append(q)
    me.polygons.foreach_set('material_index', np.repeat(r.integers(0, len(ms), n), 2 * k).astype('i4')); me.shade_smooth() if not kapa else None; me.update(); link(bpy.data.objects.new(ime, me))
snm = mat('sneg', (.90, .95, 1), .5, sss=.3); S = []
for tip, (x, y), kot, po in KJE[:1]:
    n = 2600; a = r.normal(math.radians(195), .55, n); d = np.abs(r.normal(0, .75, n)) + .1; z = np.abs(r.normal(0, .26, n)) * np.exp(-d * .3); S.append(np.stack([x - .45 + np.cos(a) * d, y - .15 + np.sin(a) * d * .8, float(zz(x, y)) + z + .02], -1))
S = np.concatenate(S); drobci('sneg', S, r.gamma(1.6, .0045, len(S)), [snm])
n = 190000; x = r.uniform(-4, 11, n); y = r.uniform(-5.2, 3, n); g = np.interp(x, X[0], np.arange(nx)).astype(int); h = np.interp(-y, -Y[:, 0], np.arange(ny)).astype(int); ok = (pom[h, g] > .93) & (D[h, g] < 900) & (r.random(n) < np.clip(.30 + .35 * nz[h, g], .02, 1) ** 1.6); x, y, h, g = x[ok], y[ok], h[ok], g[ok]
drobci('cvet', np.stack([x, y, Zt[h, g] + .006], -1), r.uniform(.009, .021, len(x)), [mat('c%d' % i, c, .5, sheen=.3) for i, c in enumerate(((.95, .94, .90), (.36, .17, .56), (.93, .70, .10), (.95, .94, .90), (.55, .36, .72)))], True); print('cvetje', len(x))
s = bpy.context.scene; oder((0, 0, 0), W, H_, 100, smp, svet=.55)
for o in list(bpy.data.objects):
    if o.type == 'LIGHT': bpy.data.objects.remove(o)
c = s.camera; tar = Vector((KJE[0][1][0] + 1.28 * (W >= H_) + .55 * (W < H_), KJE[0][1][1] + .3, 1.02 if W >= H_ else 1.30)); c.data.lens = 40 if W >= H_ else 46; c.location = tar + Vector((-1.0, -6.7, .75)) * (1 if W >= H_ else 1.08); c.rotation_euler = (tar - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector((*KJE[0][1], 1.2)) - c.location).length; c.data.dof.aperture_fstop = 2.0
def son(az, el, e, col, kot): l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = col; l.angle = math.radians(kot); o = link(bpy.data.objects.new('s', l)); a, b = math.radians(az), math.radians(el); o.rotation_euler = Vector((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), -math.sin(b))).to_track_quat('-Z', 'Y').to_euler()
son(128, 26, 5.0, (1, .83, .62), 1.2); son(230, 34, .9, (.55, .72, 1), 12); son(20, 30, 1.6, (1, .78, .50), 4)
s.render.filepath = iz; print('zgrajeno', round(time.time() - t0, 1), flush=True); bpy.ops.render.render(write_still=True); print('izrisano', round(time.time() - t0, 1))
