"""Kurent (pernati in rogati) za /kurenti/ (OSNUTEK): lik je v celoti zgrajen v tej kodi, brez tujih 3D-modelov (Blender bpy, Cycles na procesorju).

Oprava po opisih Slovenskega etnografskega muzeja in Knjižnice Ivana Potrča Ptuj (Kamra): ovčji kožuh, veriga s petimi zvonci, ježevka v levi roki,
robčki, rdeče ali zelene dokolenke, usnjeno naličje z dolgim nosom, zobmi iz fižola, sirkovimi brki in rdečim jezikom. Ročno, enkratno:

    python3 -m venv v && v/bin/pip install bpy numpy pillow scipy      # Python 3.13
    v/bin/python tools/kurent_lik.py pernati izhod.png 1 540 720 24    # vrsta, izhod, gostota dlake, širina, višina, vzorcev
"""
import bpy, math, sys, json, numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
rng = np.random.default_rng(7); V3 = lambda *a: np.array(a, float); T = {}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o): bpy.context.scene.collection.objects.link(o); return o
def slikaj(ime, im):
    a = np.asarray(im.convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255; b = bpy.data.images.new(ime, im.width, im.height); b.pixels.foreach_set(a.ravel()); b.pack(); return b
def mat(ime, barva=(.5, .5, .5), r=.6, m=0., slika=None, bump=0., bsc=60., sheen=0., sss=0., dvo=False):
    q = bpy.data.materials.new(ime); q.use_nodes = True; n = q.node_tree.nodes; l = q.node_tree.links; p = n['Principled BSDF']
    p.inputs['Base Color'].default_value = (*barva, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = m
    if sheen: p.inputs['Sheen Weight'].default_value = sheen
    if sss: p.inputs['Subsurface Weight'].default_value = sss
    if slika: t = n.new('ShaderNodeTexImage'); t.image = slika; l.new(t.outputs['Color'], p.inputs['Base Color'])
    if bump: z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = bsc; z.inputs['Detail'].default_value = 6; b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .01; l.new(z.outputs[0], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
    return q
def mlas(ime, a, b, r=.45):              # dlaka: barva od korena (a) do konice (b), z razliko med prameni
    q = bpy.data.materials.new(ime); q.use_nodes = True; n = q.node_tree.nodes; l = q.node_tree.links; p = n['Principled BSDF']; h = n.new('ShaderNodeHairInfo'); c = n.new('ShaderNodeValToRGB')
    c.color_ramp.elements[0].color = (*a, 1); c.color_ramp.elements[1].color = (*b, 1); c.color_ramp.elements[1].position = .75; l.new(h.outputs['Intercept'], c.inputs[0])
    x = n.new('ShaderNodeHueSaturation'); mr = n.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .62; mr.inputs['To Max'].default_value = 1.18; l.new(h.outputs['Random'], mr.inputs[0]); l.new(mr.outputs[0], x.inputs['Value']); l.new(c.outputs[0], x.inputs['Color']); l.new(x.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = r; p.inputs['Sheen Weight'].default_value = .3; return q
def mreza(ime, P, m, zap=(False, False), glad=True, debel=0.):    # P: (nu, nv, 3) -> ploskev z UV
    nu, nv = P.shape[:2]; f = []; uv = []; iu = nu if zap[0] else nu - 1; iv = nv if zap[1] else nv - 1
    for i in range(iu):
        for j in range(iv): a, b = (i + 1) % nu, (j + 1) % nv; f.append((i * nv + j, a * nv + j, a * nv + b, i * nv + b)); uv += [(i / iu, j / iv), ((i + 1) / iu, j / iv), ((i + 1) / iu, (j + 1) / iv), (i / iu, (j + 1) / iv)]
    me = bpy.data.meshes.new(ime); me.from_pydata(P.reshape(-1, 3).tolist(), [], f); u = me.uv_layers.new(); u.data.foreach_set('uv', np.array(uv, np.float32).ravel()); me.materials.append(m); me.validate(); me.update()
    if glad: me.shade_smooth()
    o = link(bpy.data.objects.new(ime, me))
    if debel: d = o.modifiers.new('d', 'SOLIDIFY'); d.thickness = debel; d.offset = 0
    return o
def okvir(d):
    d = d / np.linalg.norm(d); a = V3(0, 0, 1) if abs(d[2]) < .9 else V3(0, 1, 0); x = np.cross(a, d); x /= np.linalg.norm(x); return x, np.cross(d, x), d
def krivulja(K, n):                       # Catmull-Rom skozi točke K
    K = np.asarray(K, float); K = np.vstack([2 * K[0] - K[1], K, 2 * K[-1] - K[-2]]); t = np.linspace(0, len(K) - 3 - 1e-6, n); i = t.astype(int); u = (t - i)[:, None]; a, b, c, d = K[i], K[i + 1], K[i + 2], K[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
def cev(K, R, n=28, k=24, sp=1., X0=None):          # cev po krivulji, polmer R (interpoliran), sp = sploščenost v drugi osi
    C = krivulja(K, n); r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(R)), R); D = np.gradient(C, axis=0); P = np.zeros((n, k, 3)); x = X0 if X0 is not None else okvir(D[0])[0]; w = np.linspace(0, 2 * np.pi, k, endpoint=False)
    for i in range(n): d = D[i] / np.linalg.norm(D[i]); x = x - d * (x @ d); x /= np.linalg.norm(x); y = np.cross(d, x); P[i] = C[i] + r[i] * (np.cos(w)[:, None] * x + sp * np.sin(w)[:, None] * y)
    return P
def elips(c, r, n=24, k=32, R=None):
    v = np.linspace(.02, np.pi - .02, n); u = np.linspace(0, 2 * np.pi, k, endpoint=False); P = np.stack([np.sin(v)[:, None] * np.cos(u), np.sin(v)[:, None] * np.sin(u), np.cos(v)[:, None] * np.ones(k)], -1) * np.array(r)
    if R is not None: P = P @ np.asarray(R).T
    return P + np.array(c)
def vzorec(P, n, zap=(False, True)):      # enakomerne točke in normale na mreži P
    nu, nv = P.shape[:2]; Q = np.concatenate([P, P[:, :1]], 1) if zap[1] else P; a, b, c, d = Q[:-1, :-1], Q[1:, :-1], Q[1:, 1:], Q[:-1, 1:]; N = np.cross(c - a, d - b); A = np.linalg.norm(N, axis=-1); N = N / (A[..., None] + 1e-12)
    i = rng.choice(A.size, n, p=A.ravel() / A.sum()); u, v = rng.random((2, n, 1)); f = lambda q: q.reshape(-1, 3)[i]; X = f(a) * (1 - u) * (1 - v) + f(b) * u * (1 - v) + f(c) * u * v + f(d) * (1 - u) * v; N = f(N); s = np.sign(np.einsum('ij,ij->i', N, X - P.reshape(-1, 3).mean(0))); return X, N * np.where(s == 0, 1, s)[:, None]
def dlaka(ime, X, N, L, m, tok=(0, 0, -1), dvig=.55, sop=.10, r=.0011, k=9, val=.018, kon=.15):   # prameni: koren X, normala N; padajo po toku in se spnejo v šope
    n = len(X); L = L * rng.uniform(.6, 1.12, n); tok = np.broadcast_to(np.asarray(tok, float), (n, 3)); tt = tok - N * np.einsum('ij,ij->i', tok, N)[:, None]; g = np.stack([np.sin(X @ V3(41, 13, 29)), np.sin(X @ V3(17, 37, -23) + 1), np.sin(X @ V3(-31, 19, 11) + 2)], -1)
    d = N * dvig + tt * .7 + g * .16 + rng.normal(0, sop, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; P = np.zeros((n, k, 3), np.float32); P[:, 0] = X; f = rng.random(n) * 6.28; kor = (L / (k - 1))[:, None]; b = np.cross(d, N + 1e-3)
    b /= np.linalg.norm(b, axis=1)[:, None] + 1e-9
    for i in range(1, k): d = d + tok * .26 + b * (np.sin(f + i * 1.25) * val * 9)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]; P[:, i] = P[:, i - 1] + d * kor
    q = np.floor(X / .035); kl = (q @ V3(73, 179, 283)).astype(np.int64); _, inv = np.unique(kl, return_inverse=True); c = np.stack([np.bincount(inv, P[:, -1, j]) for j in range(3)], -1) / np.bincount(inv)[:, None]    # šopi: konice proti skupnemu središču
    P += (np.linspace(0, 1, k)[None, :, None] ** 1.6) * .62 * (c[inv] - P[:, -1])[:, None]
    las(ime, P, r * rng.uniform(.7, 1.3, n)[:, None] * np.linspace(1, kon, k)[None], m); return P
def las(ime, P, R, m):
    h = bpy.data.hair_curves.new(ime); n, k = P.shape[:2]; h.add_curves([k] * n); h.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel()); a = h.attributes.get('radius') or h.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(R, np.float32).ravel()); h.materials.append(m); link(bpy.data.objects.new(ime, h))
def trak(ime, C, sir, m, nor=None, n=26, kon=1.):       # raven trak po krivulji
    C = krivulja(C, n); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; nor = V3(0, -1, 0) if nor is None else nor; s = np.cross(D, nor); s /= np.linalg.norm(s, axis=1)[:, None]; w = sir * np.interp(np.linspace(0, 1, n), [0, .8, 1], [1, 1, kon])[:, None] / 2
    u = np.linspace(-1, 1, 5); return mreza(ime, np.stack([C + s * w * a + nor * (1 - a * a) * sir * (.16 if ime == 'jezik' else .05) for a in u], 1), m, debel=.004 if ime == 'jezik' else .0009)
# ---- slike (vzorci)
def tek_oblicje(rog):
    W = 512; im = Image.new('RGB', (W, W), (150, 52, 28) if not rog else (120, 70, 40)); d = ImageDraw.Draw(im); a = np.asarray(im, float); a += rng.normal(0, 7, (W, W, 1)); im = Image.fromarray(a.clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    for s in (-1, 1):
        x = lambda q: 256 + s * q
        for k in range(5): d.line([(x(40 + k * 34), 40 - k * 2), (x(52 + k * 38), 116 + k * 10)], fill=[(240, 228, 200), (214, 40, 30), (240, 190, 40)][k % 3], width=11)
        d.ellipse([min(x(56), x(150)), 168, max(x(56), x(150)), 262], fill=(240, 226, 196)); d.ellipse([min(x(66), x(140)), 178, max(x(66), x(140)), 252], fill=(190, 26, 20))
        for k in range(6): d.ellipse([x(178) - 9 + s * (k % 2) * 16, 180 + k * 26 - 9, x(178) + 9 + s * (k % 2) * 16, 180 + k * 26 + 9], fill=(240, 226, 196))
        d.arc([min(x(20), x(210)), 300, max(x(20), x(210)), 470], 200 if s < 0 else 270, 270 if s < 0 else 340, fill=(240, 190, 40), width=10)
    d.ellipse([110, 366, 402, 476], fill=(22, 8, 8)); d.ellipse([110, 366, 402, 476], outline=(206, 30, 24), width=12); return slikaj('oblicje', im)
def tek_dokolenka(b):
    W, H = 256, 256; im = Image.new('RGB', (W, H), b); d = ImageDraw.Draw(im)
    for y in range(0, H, 64):
        for x in range(0, W, 32): d.polygon([(x + 16, y + 8), (x + 28, y + 26), (x + 16, y + 44), (x + 4, y + 26)], fill=(238, 230, 210))
        for x in range(0, W, 16): d.ellipse([x + 5, y + 50, x + 11, y + 56], fill=(238, 230, 210))
    a = np.asarray(im, float); x, y = np.meshgrid(np.arange(W), np.arange(H)); a *= (.80 + .20 * np.abs(np.sin(x * np.pi / 8 + np.abs((y % 8) - 4) * .5)))[..., None]; return slikaj('dokolenka', Image.fromarray(a.astype('uint8')))
def tek_robec(b, i):
    W = 256; im = Image.new('RGB', (W, W), (246, 243, 236)); d = ImageDraw.Draw(im); d.rectangle([10, 10, W - 11, W - 11], outline=b, width=10); d.rectangle([28, 28, W - 29, W - 29], outline=b, width=3)
    for x in range(44, W - 30, 34):
        for y in range(44, W - 30, 34):
            for q in range(5): a = q * 1.2566; d.ellipse([x + 6 * math.cos(a) - 3.4, y + 6 * math.sin(a) - 3.4, x + 6 * math.cos(a) + 3.4, y + 6 * math.sin(a) + 3.4], fill=b)
    return slikaj('robec%d' % i, im)
def tek_rog():
    H = 256; g = np.linspace(0, 1, H)[None, :, None]; a = np.array([224, 208, 172]) * (1 - g ** 3) + np.array([34, 28, 26]) * g ** 3; a = np.repeat(a, 64, 0) + rng.normal(0, 5, (64, H, 1)); return slikaj('rog', Image.fromarray(np.transpose(a.clip(0, 255), (1, 0, 2)).astype('uint8')[::-1]))
def kurent(tip='pernati', gost=1., poza=None, seme=7):
    global rng; rng = np.random.default_rng(seme); rog = tip == 'rogati'; Z = dict(dvig=.10, kD=(.17, -.30, .74), sD=(.20, -.10, .40), kL=(-.15, -.05, .56), sL=(-.20, .22, .26), kom=(.56, -.10, 1.52), rok=(.60, -.30, 1.88), kij=(.30, -.10, 1.), kom2=(-.50, -.12, 1.16), rok2=(-.66, -.36, 1.30), nag=.10, zv=.35); Z.update(poza or {}); g = lambda n: int(n * gost)
    v = lambda *a: V3(*a) + V3(0, 0, Z['dvig'])
    KOZ = mlas('kozuh', (.36, .25, .15) if not rog else (.10, .065, .04), (.90, .79, .61) if not rog else (.42, .29, .18)); KAP = mlas('kapa', (.36, .25, .15) if not rog else (.09, .06, .04), (.93, .83, .66) if not rog else (.36, .24, .15)); koza = mat('podlaga', (.30, .22, .15) if not rog else (.07, .045, .03), .9)
    CRN = mat('cevelj', (.012, .011, .012), .32, bump=.12, bsc=40); USN = mat('usnje', (.10, .045, .022), .5, bump=.2, bsc=60); LES = mat('les', (.30, .17, .08), .6, bump=.25, bsc=30); ZEL = mat('veriga', (.36, .35, .34), .34, 1., bump=.1); ZVO = [mat('zvonec%d' % i, c, .36, 1., bump=.22, bsc=22) for i, c in enumerate([(.42, .25, .10), (.52, .34, .13), (.33, .22, .13)])]
    # kožuh
    pr = np.array([[1.56, .13], [1.50, .23], [1.42, .305], [1.30, .335], [1.16, .325], [1.03, .30], [.96, .30], [.86, .345], [.74, .385], [.66, .40], [.62, .36], [.62, .10]]); zz = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, 12), pr[:, 0]); rr = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, 12), pr[:, 1]); w = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    T = np.stack([rr[:, None] * np.cos(w) * 1.06, rr[:, None] * np.sin(w) * .86, zz[:, None] * np.ones(48)], -1) + V3(0, 0, Z['dvig'])
    for K in (Z['kD'], Z['kL']):
        k = v(*K); d = T - k; m = np.exp(-((d[..., 0] / .16) ** 2 + (d[..., 2] / .20) ** 2)); y0 = -.36 - (k[1] + .02 - .0); 
        if k[1] < -.12: f = T[..., 1] < 0; T[..., 1] = np.where(f, np.minimum(T[..., 1], T[..., 1] * (1 - m) + (k[1] - .13) * m), T[..., 1])
    mreza('trup', T, koza, (False, True)); X, N = vzorec(T[:37], g(46000)); L = np.interp(X[:, 2] - Z['dvig'], [.62, .8, 1.0, 1.2, 1.5], [.17, .20, .17, .19, .17]); dlaka('kozuh', X, N, L, KOZ, dvig=.45)
    # rokava
    for s, R, H in ((1, Z['kom'], Z['rok']), (-1, Z['kom2'], Z['rok2'])):
        A = cev([v(s * .20, 0, 1.42), v(*(V3(s * .30, -.01, 1.42) * .5 + V3(*R) * .5)), v(*R), v(*(V3(*R) * .22 + V3(*H) * .78))], [.13, .125, .115, .078], 24, 24); mreza('rokav', A, koza, (False, True)); X, N = vzorec(A, g(13000)); d = V3(*H) - V3(*R); d /= np.linalg.norm(d); dlaka('rokav', X, N, np.full(len(X), .14), KOZ, tok=(d[0] * .45, d[1] * .45, -.7), dvig=.5)
        c = v(*H); x, y, d = okvir(d); mreza('dlan', elips(c, (.055, .05, .075), R=np.stack([x, y, d], 1)), USN, (False, True)); mreza('palec', cev([c + x * .03, c + x * .065 - y * .02 + d * .02, c + x * .055 - y * .05 + d * .05], [.02, .019, .014], 10, 12), USN, (False, True))
        if s == -1:
            for q in (-.034, -.011, .012, .034): mreza('prst', cev([c + y * q + d * .05, c + y * q * 1.3 + d * .10 - x * .008, c + y * q * 1.4 + d * .135 - x * .035], [.0165, .0155, .011], 10, 10), USN, (False, True))
    # noge
    dok = mat('dokolenka', r=.9, slika=tek_dokolenka((176, 26, 24) if not rog else (30, 104, 48)), bump=.3, bsc=90, sheen=.4); hl = mat('hlace', (.03, .028, .03), .9)
    dok.node_tree.nodes['Image Texture'].extension = 'REPEAT'; mp = dok.node_tree.nodes.new('ShaderNodeMapping'); tc = dok.node_tree.nodes.new('ShaderNodeTexCoord'); mp.inputs['Scale'].default_value = (2.2, 3, 1); dok.node_tree.links.new(tc.outputs['UV'], mp.inputs[0]); sx = dok.node_tree.nodes.new('ShaderNodeSeparateXYZ'); cx = dok.node_tree.nodes.new('ShaderNodeCombineXYZ'); dok.node_tree.links.new(mp.outputs[0], sx.inputs[0]); dok.node_tree.links.new(sx.outputs[0], cx.inputs[1]); dok.node_tree.links.new(sx.outputs[1], cx.inputs[0]); dok.node_tree.links.new(cx.outputs[0], dok.node_tree.nodes['Image Texture'].inputs[0])
    for s, K, S in ((1, Z['kD'], Z['sD']), (-1, Z['kL'], Z['sL'])):
        K, S = v(*K), v(*S); H = v(s * .13, 0, .86); mreza('stegno', cev([H, (H + K) / 2 + V3(0, -.02, 0), K, K * .8 + S * .2], [.11, .105, .09, .085], 20, 20), hl, (False, True)); mreza('dokolenka', cev([K * 1.02 - S * .02, K * .7 + S * .3 + V3(0, .02, 0), K * .35 + S * .65 + V3(0, .012, 0), S], [.088, .094, .078, .062], 30, 28), dok, (False, True))
        d = S - K; d /= np.linalg.norm(d); f = V3(0, -1, 0) - d * (V3(0, -1, 0) @ d); f /= np.linalg.norm(f); f = f * .93 + d * .36; f /= np.linalg.norm(f); y = np.cross(d, f); y /= np.linalg.norm(y); mreza('golenica', cev([S - d * .035, S - d * .0, S + d * .06], [.073, .069, .066], 10, 24), CRN, (False, True)); u = np.cross(f, y); u = u if u @ d > 0 else -u; Rm = np.stack([f, y, u], 1)
        mreza('cevelj', elips(S + d * .075 + f * .055, (.155, .062, .062), R=Rm), CRN, (False, True)); mreza('podplat', elips(S + d * .115 + f * .058, (.160, .064, .024), R=Rm), mat('podplat', (.05, .03, .02), .8), (False, True))
    # pas: veriga in pet zvoncev
    r1 = lambda a, k=1.: v(math.sin(a) * .352 * k, -math.cos(a) * .300 * k, 0)
    nc = 54
    for i in range(nc):
        a = i / nc * 2 * np.pi; c = r1(a) + V3(0, 0, .985); t = V3(math.cos(a), math.sin(a) * .85, 0); t /= np.linalg.norm(t); n = V3(math.sin(a), -math.cos(a), 0); e = V3(0, 0, 1) if i % 2 else n; q = np.linspace(0, 2 * np.pi, 15)[:-1]; C = c + np.outer(np.cos(q) * .028, t) + np.outer(np.sin(q) * .016, e); P = np.zeros((14, 8, 3)); D = np.roll(C, -1, 0) - np.roll(C, 1, 0)
        for j in range(14): x, y, _ = okvir(D[j]); P[j] = C[j] + .0052 * (np.outer(np.cos(np.linspace(0, 2 * np.pi, 9)[:-1]), x) + np.outer(np.sin(np.linspace(0, 2 * np.pi, 9)[:-1]), y))
        mreza('clen', P, ZEL, (True, True))
    for i, (a, vel) in enumerate(((-.62, 1.0), (.52, 1.12), (1.42, .95), (-1.62, 1.08), (3.0, 1.15))):
        ph = Z['zv'] * (.6 + .5 * math.sin(i * 2.1)); n = V3(math.sin(a), -math.cos(a), 0); t = V3(math.cos(a), math.sin(a), 0); dol = V3(0, 0, -1) * math.cos(ph) + n * math.sin(ph); ven = n * math.cos(ph) + V3(0, 0, 1) * math.sin(ph); c = r1(a, 1.10) + V3(0, 0, .975); h = np.array([0, .004, .012, .05, .11, .165, .178, .178, .172, .10]); wx = np.array([.004, .03, .043, .054, .068, .083, .089, .082, .078, .055]); wy = np.array([.003, .02, .029, .036, .046, .058, .064, .057, .053, .035]); q = np.linspace(0, 2 * np.pi, 41)[:-1]; se = lambda f: np.sign(f) * np.abs(f) ** .62
        P = np.stack([c + dol * (.035 + h[j] * vel) + vel * (np.outer(se(np.cos(q)) * wx[j], t) + np.outer(se(np.sin(q)) * wy[j], ven)) for j in range(10)]); mreza('zvonec', P, ZVO[i % 3], (False, True)); mreza('kembelj', elips(c + dol * (.035 + .185 * vel), (.017, .017, .022)), ZEL, (False, True)); mreza('usesce', cev([c + dol * .045 - t * .022, c + dol * .012 - t * .018, c + dol * .012 + t * .018, c + dol * .045 + t * .022], [.007] * 2, 14, 10), ZEL, (False, True))
        mreza('jermen', cev([c + dol * .018 - ven * .012, c - dol * .02, c + dol * .018 + ven * .012], [.010, .010], 12, 10, .5), USN, (False, True))
    # ježevka
    c = v(*Z['rok']); d = V3(*Z['kij']); d /= np.linalg.norm(d); mreza('ježevka', cev([c - d * .30, c, c + d * .30, c + d * .52], [.017, .020, .029, .034], 24, 18), LES, (False, True)); G = cev([c + d * .27, c + d * .40, c + d * .535, c + d * .56], [.034, .040, .042, .012], 24, 22); mreza('jezkozica', G, mat('jk', (.10, .07, .05), .9), (False, True)); X, N = vzorec(G, g(5200)); k = 4; Q = N * .85 + d * .35 + rng.normal(0, .22, N.shape); Q /= np.linalg.norm(Q, axis=1)[:, None]; las('bodice', X[:, None] + Q[:, None] * (np.linspace(0, 1, k)[None, :, None] * .036), .00125 * np.linspace(1, .35, k)[None] * np.ones((len(X), 1)), mlas('bodica', (.05, .035, .025), (.80, .70, .52), .35))
    # robčki
    BR = [(196, 28, 34), (30, 74, 160), (30, 122, 60), (214, 120, 20), (150, 40, 120)]
    def robec(c, i, L=.24, od=(0, 0, 0)):
        nu, nv = 40, 26; u = np.linspace(-1, 1, nu)[:, None]; q = np.linspace(0, 1, nv)[None]; f = i * 1.7; sir = .012 + .115 * q ** .75; x = u * sir; y = .028 * q ** .8 * np.sin(u * 6.3 + f) + .010 * np.sin(u * 13 + f); z = -q * L * (1 - .16 * np.abs(u) ** 1.5 * q); a = f * .5; P = np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + 0 * x], -1); P = P + (q[..., None] ** 1.5) * V3(*od); m = mat('robec%d' % i, r=.85, slika=tek_robec(BR[i % 5], i), sheen=.3); mreza('robec', P + c, m, debel=.0015); mreza('vozel', elips(c + V3(0, 0, .004), (.02, .018, .016), 10, 14), m, (False, True))
    for i in range(4): robec(c + d * (.235 - i * .028) + V3((-1) ** i * .022, -.03, 0), i, .25, (.05 * (i - 1.5), .02, 0))
    robec(r1(-.12, 1.16) + V3(0, 0, .99), 4, .22); robec(r1(-1.10, 1.14) + V3(0, 0, .985), 1, .21)
    glava(tip, rog, Z, g, v, KAP, koza, USN, seme)
def glava(tip, rog, Z, g, v, KAP, koza, USN, seme):
    hc = v(0, -.05, 1.80); na = Z['nag']; Rx = np.array([[1, 0, 0], [0, math.cos(na), -math.sin(na)], [0, math.sin(na), math.cos(na)]]); h = lambda *a: hc + Rx @ V3(*a)
    E = elips((0, .015, .02), (.185, .185, .25), 30, 40) @ Rx.T + hc; mreza('kapa', E, koza, (False, True)); X, N = vzorec(E, g(24000)); q = (X - hc) @ Rx; ok = ~((q[:, 1] < -.05) & (np.abs(q[:, 0]) < .165) & (q[:, 2] > -.22) & (q[:, 2] < .205)); X, N, q = X[ok], N[ok], q[ok]; dlaka('kapa', X, N, np.interp(q[:, 2], [-.2, 0, .15, .27], [.20, .17, .13, .12]), KAP, dvig=.62)
    # ovratnik iz krzna pod masko
    O = cev([v(-.17, -.02, 1.55), v(-.10, -.14, 1.51), v(0, -.18, 1.50), v(.10, -.14, 1.51), v(.17, -.02, 1.55)], [.05, .065, .07, .065, .05], 20, 16); X, N = vzorec(O, g(8000)); ok = np.abs(X[:, 0] - hc[0]) > .062; X, N = X[ok], N[ok]; dlaka('ovratnik', X, N, np.full(len(X), .15), KAP, dvig=.5)
    # usnjeno naličje
    u = np.linspace(-1, 1, 44); w = np.linspace(-1, 1, 48); U, W = np.meshgrid(u, w, indexing='ij'); xx = .160 * U * np.sqrt(1 - .30 * W ** 2); zz = -.03 + .190 * W; yy = -.170 * np.sqrt(np.clip(1 - .55 * U ** 2, 0, 1)) - .018 * (1 - W ** 2) - .02 * np.exp(-((W - .28) / .18) ** 2) * (1 - U ** 2); ob = mat('oblicje', r=.52, slika=tek_oblicje(rog), bump=.18, bsc=45)
    F = np.stack([xx, yy, zz], -1) @ Rx.T + hc; me = mreza('oblicje', F, ob, debel=.006)
    f = lambda x, z, o=0.: h(x, -.170 * math.sqrt(max(0, 1 - .55 * (x / .15) ** 2)) - .018 * (1 - ((z + .03) / .175) ** 2) - .02 * math.exp(-(((z + .03) / .175 - .28) / .18) ** 2) - o, z)
    RD = mat('rdec', (.55, .02, .015), .42, bump=.1); BE = mat('fizol', (.93, .88, .76), .28, sss=.2); CR = mat('luknja', (.004, .003, .003), .6)
    for s in (-1, 1):
        c = f(s * .066, .005, .004); mreza('oko', elips(c, (.026, .010, .024)), CR, (False, True)); q = np.linspace(0, 2 * np.pi, 27)[:-1]; C = c + np.outer(np.cos(q) * .031, Rx @ V3(1, -s * -.35, 0)) + np.outer(np.sin(q) * .029, Rx @ V3(0, 0, 1)); P = np.zeros((26, 10, 3)); D = np.roll(C, -1, 0) - np.roll(C, 1, 0)
        for j in range(26): x, y, _ = okvir(D[j]); P[j] = C[j] + .0078 * (np.outer(np.cos(np.linspace(0, 2 * np.pi, 11)[:-1]), x) + np.outer(np.sin(np.linspace(0, 2 * np.pi, 11)[:-1]), y))
        mreza('obroc', P, RD, (True, True)); mreza('zrklo', elips(c + Rx @ V3(0, -.004, 0), (.0075, .006, .0075)), mat('blesk', (.9, .75, .35), .1), (False, True))
    N_ = cev([f(0, .075, -.012), f(0, .035, .035), f(0, -.02, .085), f(0, -.075, .105), f(0, -.112, .085)], [.017, .030, .034, .036, .020], 30, 22, 1.0); im = Image.new('RGB', (64, 256), (150, 34, 20)); dd = ImageDraw.Draw(im)
    for k, b in zip(range(20, 256, 44), [(240, 228, 200), (240, 190, 40)] * 4): dd.rectangle([0, k, 64, k + 11], fill=b)
    mn = mat('nos', r=.45, slika=slikaj('nos', im.transpose(Image.ROTATE_90)), bump=.15, bsc=50); mreza('nos', N_, mn, (False, True)); mreza('konica', elips(f(0, -.108, .090), (.024, .024, .020)), RD, (False, True))
    for z0, sg, n in ((-.118, 1, 9), (-.158, -1, 7)):
        for i in range(n): a = (i / (n - 1) - .5) * 2; mreza('zob', elips(f(a * .068, z0 - .016 * a * a * sg, .010), (.0078, .008, .0125)), BE, (False, True))
    sir = mlas('sirek', (.62, .42, .16), (.86, .70, .36), .5)
    for s in (-1, 1):
        n = g(420); X = np.stack([f(s * .030, -.098, .012)] * n) + rng.normal(0, .0055, (n, 3)); D = V3(s * .93, -.34, -.14) + rng.normal(0, .125, (n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; q = np.linspace(0, 1, 7)[None, :, None]; L = rng.uniform(.13, .215, n)[:, None, None]; las('brki', X[:, None] + (D[:, None] * q + V3(0, 0, -.22) * q ** 2) * L, .0016 * np.linspace(1, .45, 7)[None] * np.ones((n, 1)), sir)
    J = [f(0, -.140, -.005), f(0, -.165, .035), f(0, -.23, .075), h(.01, -.345, -.36), h(.018, -.405, -.47), h(.012, -.435, -.55)]; trak('jezik', J, .078, RD, n=36, kon=.5)
    # trakovi in rože
    BA = [(.75, .02, .03), (.95, .62, .02), (.03, .20, .62), (.02, .42, .16), (.90, .88, .82), (.82, .10, .36)]; TR = [mat('trak%d' % i, b, .55, sheen=.3) for i, b in enumerate(BA)]
    def roza(c, n, i, r=.03):
        n = n / np.linalg.norm(n); x, y, n = okvir(n)
        for k in range(3):
            a = np.linspace(0, 2 * np.pi, 61)[:-1]; rr = r * (1 - k * .27) * (1 + .13 * np.sin(a * (7 - k) + k)); q = np.linspace(.05, 1, 6); P = np.stack([c + n * (k * .006 + .010 * t * t + .004 * np.sin(a * 11)[:, None] * t) + (t * rr)[:, None] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) for t in q], 1); mreza('cvet', P, TR[(i + (k == 2) * 1) % 6], (True, False), debel=.0012)
    if not rog:
        per = mlas('pero', (.80, .74, .64), (.97, .95, .90), .6); per2 = mlas('pero2', (.12, .07, .045), (.34, .22, .14), .5)
        for s in (-1, 1):
            for vr, (nn, dl, y0) in enumerate(((12, .50, .05), (9, .33, -.01))):
                for i in range(nn):
                    a = math.radians(-14 + i * (118 / (nn - 1))) ; c = h(s * .135, y0 + .02, .06 + i * .010); d = V3(s * math.cos(a), .10 * math.sin(i * 2.) + .10, math.sin(a)); d /= np.linalg.norm(d); L = dl * (.80 + .28 * math.sin(math.pi * (i + 1) / (nn + 1))) * rng.uniform(.94, 1.05); st = np.cross(d, V3(0, -1, 0)); st /= np.linalg.norm(st); no = np.cross(st, d); q = np.linspace(0, 1, 22)[:, None]; w = np.linspace(-1, 1, 9)[None]; sr = .043 * np.sin(np.pi * np.clip(q, 0, 1) ** .62) ** .55 * (1 - .15 * q) + .002; uk = no * 0
                    m_ = 150; t_ = np.linspace(.10, .985, m_); tt = np.concatenate([t_, t_]); sd = np.repeat([-1., 1.], m_); vr_ = rng.random(2 * m_); zarez = 1 - .45 * (np.sin(tt * 37 + i * 3 + sd) > .93); dl_ = (.052 * np.sin(np.pi * tt ** .72) ** .6 + .010) * zarez * (.94 + .1 * vr_); K0 = c + d * (tt * L)[:, None] - no * (.02 * tt ** 2 * L * 4)[:, None] + V3(0, 0, -.05) * (tt ** 2 * math.cos(a))[:, None]; Dr = st * (sd * .80)[:, None] + d * .62 + no * .10 + rng.normal(0, .035, (2 * m_, 3)); qq = np.linspace(0, 1, 5)[None, :, None]; Pb = K0[:, None] + Dr[:, None] * dl_[:, None, None] * qq + d * (.35 * dl_[:, None, None] * qq ** 2); las('pero', Pb, .00165 * np.array([1, 1, .9, .7, .3])[None] * np.ones((2 * m_, 1)), per if (i + vr) % 3 else per2); mreza('tul', cev([c, c + d * L * .5 - no * .02 * L, c + d * L * .97 - no * .08 * L + V3(0, 0, -.05 * math.cos(a))], [.0034, .0012], 12, 6), mat('tul', (.85, .78, .62), .5), (False, True))
            HK = [h(s * .070, -.03, .235), h(s * .100, -.05, .33), h(s * .135, -.04, .43), h(s * .120, -.02, .54), h(s * .075, -.02, .62)]; im = Image.new('RGB', (512, 32)); dd = ImageDraw.Draw(im)
            for k in range(32): dd.polygon([(k * 16, 0), (k * 16 + 16, 0), (k * 16 + 24, 32), (k * 16 + 8, 32)], fill=[(196, 24, 26), (242, 236, 220), (240, 176, 24), (20, 92, 160)][k % 4])
            mreza('rog', cev(HK, [.036, .032, .028, .022, .012], 40, 20), mat('ovoj', r=.6, slika=slikaj('ovoj', im)), (False, True)); K = krivulja(HK, 12)
            for i in range(13): c = K[4 + i % 8]; b = V3(s * rng.uniform(.06, .30), rng.uniform(.05, .32), 0); L = rng.uniform(.42, .78); trak('trak', [c, c + b * .55 + V3(0, 0, .03), c + b + V3(0, 0, -L * .35), c + b * 1.18 + V3(rng.normal(0, .02), rng.normal(0, .02), -L * .7), c + b * 1.12 + V3(rng.normal(0, .035), rng.normal(0, .03), -L)], .030, TR[i % 6], nor=V3(s * .3, -.95, .1))
            roza(K[-1] + V3(0, -.012, .01), V3(s * .2, -1, .5), 1 if s > 0 else 0, .042)
        for i in range(7): a = (i - 3) / 3; roza(h(a * .145, -.150 + .055 * a * a, .165 + .035 * (1 - a * a)), V3(a * .7, -1, .45), i, .036)
    else:
        rm = mat('rog', r=.28, slika=tek_rog(), bump=.10, bsc=30)
        rm.node_tree.nodes['Image Texture'].extension = 'EXTEND'; tc = rm.node_tree.nodes.new('ShaderNodeTexCoord'); sx = rm.node_tree.nodes.new('ShaderNodeSeparateXYZ'); cx = rm.node_tree.nodes.new('ShaderNodeCombineXYZ'); lk = rm.node_tree.links; lk.new(tc.outputs['UV'], sx.inputs[0]); lk.new(sx.outputs[0], cx.inputs[1]); lk.new(sx.outputs[1], cx.inputs[0]); lk.new(cx.outputs[0], rm.node_tree.nodes['Image Texture'].inputs[0])
        for s in (-1, 1):
            mreza('rog', cev([h(s * .085, -.01, .20), h(s * .19, -.03, .27), h(s * .31, -.06, .33), h(s * .375, -.09, .45), h(s * .345, -.13, .58)], [.047, .043, .035, .023, .005], 44, 26), rm, (False, True)); c = h(s * .165, -.01, .10); nu = np.linspace(0, 1, 16)[:, None]; w = np.linspace(-1, 1, 9)[None]; P = c + V3(s * .17, -.03, .02) * nu[..., None] + V3(0, -.35, .94) * ((.048 * np.sin(np.pi * nu ** .7) + .004) * w)[..., None] + V3(0, .025, 0) * (1 - w ** 2)[..., None]; mreza('uho', P, USN, debel=.006); X = P.reshape(-1, 3)[rng.integers(0, 144, g(2600))] + rng.normal(0, .004, (g(2600), 3)); dlaka('uho', X, np.tile(V3(0, .9, .4), (len(X), 1)), np.full(len(X), .055), KAP, tok=(s * .5, .1, -.6), dvig=.5)
        for i in range(5): a = (i - 2) / 2; roza(h(a * .115, -.150 + .04 * a * a, .172 + .03 * (1 - a * a)), V3(a * .6, -1, .45), i, .032)
def oder(at, w, h, ppm, smp, az=-14, el=6, sen=True, svet=.7, eksp=0.):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = smp; s.cycles.use_denoising = True; s.render.film_transparent = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = eksp; s.cycles.max_bounces = 6; s.render.resolution_x, s.render.resolution_y = w, h; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.threads_mode = 'AUTO'
    W0 = bpy.data.worlds.new('w'); s.world = W0; W0.use_nodes = True; b = W0.node_tree.nodes['Background']; b.inputs[0].default_value = (.55, .70, 1, 1); b.inputs[1].default_value = svet
    c = bpy.data.cameras.new('c'); c.type = 'PERSP'; c.lens = 85; c.sensor_width = 36; o = link(bpy.data.objects.new('c', c)); s.camera = o; a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); at = Vector(at); sir = max(w, h) / ppm; o.location = at + d * (sir * 85 / 36); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    def luc(loc, size, en, col): l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = en; l.color = col; q = link(bpy.data.objects.new('a', l)); q.location = at + Vector(loc); q.rotation_euler = (at - q.location).to_track_quat('-Z', 'Y').to_euler()
    luc((-2.6, -3.6, 2.6), 1.6, 330, (1, .90, .74)); luc((2.8, 3.0, 2.4), 1.4, 620, (1, .74, .42)); luc((-3.2, 2.4, 1.4), 1.6, 260, (.50, .70, 1))
if __name__ == '__main__':
    import time; tip, iz, gs, w, h, smp = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); t = time.time(); reset(); kurent(tip, gs); oder((0, 0, 1.36), w, h, h / 2.55, smp); print('zgrajeno', round(time.time() - t, 1), flush=True); bpy.context.scene.render.filepath = iz; bpy.ops.render.render(write_still=True); print('izrisano', round(time.time() - t, 1))
