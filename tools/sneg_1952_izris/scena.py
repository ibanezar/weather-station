"""Prizor za /sneg-1952/: pročelje hiše zvečer, sneg na izbrani višini, človek ob vratih (Blender bpy, Cycles).
Raba: python scena.py MAPA_VIROV izhod.png W H vzorcev kaj sneg_m      kaj: hisa | odrasel | otrok | polozaj
  hisa     pročelje s snegom do sneg_m (< 0 = brez snega)          → sličice za splet
  odrasel, otrok   samo lik (prozorno ozadje), osvetljen s prizorom
  polozaj  .npy s položajem (x, y, z) hiše ob vsakem slikovnem elementu brez snega → izračun praga zakritosti (pakiraj.py)
Viri (CC0, niso v repozitoriju): Poly Haven (teksture) in Grab3D (fisherman-rigged, kid-in-snowsuit-rigged)."""
import bpy, math, sys, numpy as np
from mathutils import Vector
VIR, IZ, W, H, VZ, KAJ, SN = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6], float(sys.argv[7])
bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context.scene; rng = np.random.default_rng(52)
LIK = (1.20, -.72)                                                        # kje stoji človek (x, y)
SVET = []                                                                 # vse, kar je pri liku skrito kameri


def mat(ime, tex=None, sc=1, barva=(1, 1, 1), gr=.8, moc=1, sij=None, mix=0):
    m = bpy.data.materials.new(ime); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = gr; p.inputs["Base Color"].default_value = (*barva, 1)
    if sij: p.inputs["Emission Color"].default_value = (*sij[:3], 1); p.inputs["Emission Strength"].default_value = sij[3]
    if tex:
        tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (sc,) * 3 if not hasattr(sc, "__len__") else sc; l.new(tc.outputs["Object"], mp.inputs[0])
        def t(k, cs):
            i = n.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{VIR}/t/{tex}_{k}.jpg"); i.image.colorspace_settings.name = cs; i.projection = "BOX"; i.projection_blend = .15; l.new(mp.outputs[0], i.inputs[0]); return i
        d = t("d", "sRGB"); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; l.new(d.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*barva, 1); m2 = n.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs[0].default_value = mix; l.new(mx.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (*(v * .62 for v in barva), 1); l.new(m2.outputs[2], p.inputs["Base Color"])
        l.new(t("r", "Non-Color").outputs[0], p.inputs["Roughness"]); nm = n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = moc; l.new(t("n", "Non-Color").outputs[0], nm.inputs[1]); l.new(nm.outputs[0], p.inputs["Normal"])
    return m


def kvader(x0, x1, y0, y1, z0, z1, m, rob=.012, ime="k"):
    me = bpy.data.meshes.new(ime); v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = bpy.data.objects.new(ime, me); C.collection.objects.link(o); me.materials.append(m)
    if rob: b = o.modifiers.new("b", "BEVEL"); b.width = rob; b.segments = 3; me.shade_smooth(); o.modifiers.new("w", "WEIGHTED_NORMAL")
    SVET.append(o); return o


def valj(x, y, z, r, h, m, os="z", seg=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=seg, location=(x, y, z), rotation={"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[os]); o = bpy.context.object; o.data.materials.append(m); o.data.shade_smooth(); SVET.append(o); return o


omet = mat("omet", "white_plaster_rough_02", .45, (1, .86, .66), moc=.8, mix=.72); kamen = mat("kamen", "old_stone_wall_02", .55, (.86, .84, .82), moc=1.3); hrast = mat("hrast", "oak_wood_planks", (.9, .9, .9), (.62, .40, .24), moc=1); temen = mat("temen", "dark_wooden_planks", .7, (.80, .62, .46), moc=1)
zelen = mat("zelen", "dark_wooden_planks", 1.1, (.42, .74, .52), moc=.8); belo = mat("belo", barva=(.80, .78, .72), gr=.5); zelezo = mat("zelezo", barva=(.02, .02, .022), gr=.45); medenina = mat("med", barva=(.55, .38, .14), gr=.3); medenina.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
okno = mat("okno", barva=(.1, .05, .02), gr=.1, sij=(1, .46, .13, 1.15)); okno2 = mat("okno2", barva=(.03, .04, .07), gr=.06, sij=(.25, .33, .6, .05)); zarnica = mat("zar", sij=(1, .60, .26, 26)); zavesa = mat("zavesa", barva=(.9, .82, .7), gr=.9, sij=(1, .58, .24, .38)); rdec = mat("rdec", barva=(.62, .035, .03), gr=.55); tla = mat("tla", "old_stone_wall_02", .8, (.42, .40, .38), moc=1)

# ── pročelje (sprednja ploskev pri y = 0) z odprtinami ──
VRATA = (-.55, .55, 0, 2.08); OKNA = [(-2.95, -1.95, 1.02, 2.22, 1), (2.15, 3.15, 1.02, 2.22, 1), (-2.95, -1.95, 3.55, 4.75, 1), (-.5, .5, 3.55, 4.75, 0), (2.15, 3.15, 3.55, 4.75, 0), (-6.1, -5.1, 1.02, 2.22, 0), (-6.1, -5.1, 3.55, 4.75, 0), (5.4, 6.4, 1.02, 2.22, 0), (5.4, 6.4, 3.55, 4.75, 1)]
odp = [VRATA] + [o[:4] for o in OKNA]; xs = sorted({-9, 9, *[v for o in odp for v in o[:2]]}); zs = sorted({-.1, .62, 5.6, *[v for o in odp for v in o[2:]]})
for a, b in zip(xs, xs[1:]):
    for c, d in zip(zs, zs[1:]):
        if any(o[0] <= a and b <= o[1] and o[2] <= c and d <= o[3] for o in odp): continue
        z = kvader(a, b, 0, .5, c, d, omet, 0)
for a, b in ((-9, VRATA[0] - .17), (VRATA[1] + .17, 9)): kvader(a, b, -.07, .02, -.1, .60, kamen, .02)      # kamnit podstavek
for a, b, c, d in ((VRATA[0] - .17, VRATA[0], -.1, 2.10), (VRATA[1], VRATA[1] + .17, -.1, 2.10), (VRATA[0] - .19, VRATA[1] + .19, 2.08, 2.30)): kvader(a, b, -.10, .3, c, d, kamen, .02)   # portal
kvader(-.70, .70, -.42, .2, -.1, .12, kamen, .03)                             # prag
# vrata: okvir, dve krili z vložki, okence
kvader(-.55, .55, .16, .22, .12, 2.08, hrast, .004)
for x0, x1 in ((-.52, -.01), (.01, .52)):
    for c, d in ((.16, .30), (.86, .98), (1.94, 2.05)): kvader(x0, x1, .11, .17, c, d, hrast, .01)
    for a, b in ((x0, x0 + .10), (x1 - .10, x1)): kvader(a, b, .11, .17, .16, 2.05, hrast, .01)
    kvader(x0 + .14, x1 - .14, .13, .17, .36, .80, hrast, .025); kvader(x0 + .10, x1 - .10, .150, .165, .98, 1.94, okno, 0); kvader((x0 + x1) / 2 - .012, (x0 + x1) / 2 + .012, .125, .16, .98, 1.94, hrast, .004); kvader(x0 + .10, x1 - .10, .125, .16, 1.45, 1.475, hrast, .004)
valj(.075, .07, 1.06, .012, .12, medenina, "x"); valj(.03, .10, 1.06, .028, .02, medenina, "y")
# okna s polkni
for x0, x1, z0, z1, lit in OKNA:
    kvader(x0, x1, .20, .22, z0, z1, okno if lit else okno2, 0)
    for a, b, c, d in ((x0, x0 + .06, z0, z1), (x1 - .06, x1, z0, z1), (x0, x1, z0, z0 + .06), (x0, x1, z1 - .06, z1), ((x0 + x1) / 2 - .035, (x0 + x1) / 2 + .035, z0, z1), (x0, x1, z0 + .76, z0 + .80)): kvader(a, b, .12, .20, c, d, belo, .006)
    if lit:
        for a, b in ((x0 + .06, x0 + .24), (x1 - .24, x1 - .06)): kvader(a, b, .185, .195, z0 + .06, z1 - .06, zavesa, 0)
    kvader(x0 - .10, x1 + .10, -.10, .12, z0 - .07, z0, kamen, .012)
    for s, e in ((x0 - .56, x0 - .03), (x1 + .03, x1 + .56)):
        kvader(s, e, -.055, -.01, z0 + .0, z1, zelen, .006)
        for q in (z0 + .16, z1 - .26): kvader(s + .03, e - .03, -.080, -.05, q, q + .10, zelen, .006)
# nadstrešek nad vrati, svetilka, napušč s tramovi
kvader(-9, 9, -1.05, .1, 5.45, 5.52, temen, .01)
for x in np.arange(-8.6, 9, .92): kvader(x, x + .13, -1.0, .1, 5.27, 5.45, temen, .01)
valj(0, -.12, 2.86, .012, .26, zelezo, "y"); valj(0, -.25, 2.80, .010, .12, zelezo)
bpy.ops.mesh.primitive_cone_add(radius1=.17, radius2=.03, depth=.13, vertices=48, location=(0, -.25, 2.72)); o = bpy.context.object; o.data.materials.append(zelezo); o.data.shade_smooth(); SVET.append(o)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.042, location=(0, -.25, 2.64)); o = bpy.context.object; o.data.materials.append(zarnica); SVET.append(o)
# klop, drva, sani ob steni
for c in (-2.95, -2.0): kvader(c - .04, c + .04, -.52, -.14, -.05, .44, temen, .01)
kvader(-3.15, -1.80, -.56, -.12, .44, .50, temen, .012)
r2 = np.random.default_rng(3); konec = mat("konec", barva=(.66, .44, .24), gr=.8)
for i in range(13):
    for j in range(6):
        x = 1.98 + i * .125 + (j % 2) * .06; z = .06 + j * .108; r = .058 + r2.random() * .008; valj(x, -.30, z, r, .44, temen, "y", 12); valj(x, -.522, z, r * .88, .006, konec, "y", 12)
# merilna palica: razdelki po 10 cm, številke po 50 cm
PX, PY = -1.02, -.62; pal = mat("palica", barva=(.93, .91, .86), gr=.5); kvader(PX - .045, PX + .045, PY - .012, PY + .012, -.1, 3.05, pal, .003); crn = mat("crn", barva=(.03, .03, .03), gr=.6)
for i in range(1, 31):
    z = i * .1; po = i % 5 == 0; kvader(PX - .046, PX + (.046 if po else .005), PY - .0145, PY - .010, z - (.009 if po else .006), z + (.009 if po else .006), rdec if po else crn, 0)
for z in (50, 100, 150, 200, 250, 300):
    q = bpy.data.curves.new("t", "FONT"); q.body = str(z); q.size = .135; q.align_x = "RIGHT"; q.align_y = "CENTER"; q.extrude = .002; o = bpy.data.objects.new("t", q); o.location = (PX - .075, PY - .012, z / 100); o.rotation_euler = (math.pi / 2, 0, 0); C.collection.objects.link(o); q.materials.append(mat("st", barva=(1, .96, .88), gr=.6, sij=(1, .9, .75, .35))); SVET.append(o)

# ── sneg: ploskev z nežnimi grbinami, ob steni malo višja ──
def d_(X, Y):
    v = .030 * np.sin(X * 1.3 + .6) * np.cos(Y * .9) + .022 * np.sin(X * 2.9 + Y * 1.7) + .012 * np.sin(X * 6.1 - Y * 4.3 + 1)
    return v + .05 * np.exp(np.minimum(Y, 0) / .35) - .05 * np.exp(-((X - LIK[0]) ** 2 + (Y - LIK[1]) ** 2) / .09) - .03 * np.exp(-((X - PX) ** 2 + (Y - PY) ** 2) / .01)
sneg = mat("sneg", barva=(.88, .90, .94), gr=.55); n, l = sneg.node_tree.nodes, sneg.node_tree.links; tc = n.new("ShaderNodeTexCoord"); pr = None
for sc, st, di in ((7, .35, .05), (60, .35, .012), (320, .25, .003)):
    z = n.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = sc; z.inputs["Detail"].default_value = 4; l.new(tc.outputs["Object"], z.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = st; b.inputs["Distance"].default_value = di; l.new(z.outputs[0], b.inputs["Height"])
    if pr: l.new(pr.outputs[0], b.inputs["Normal"])
    pr = b
l.new(pr.outputs[0], n["Principled BSDF"].inputs["Normal"])
def mreza(ime, X, Y, Z, m):
    a, b = X.shape; me = bpy.data.meshes.new(ime); i = np.arange(a * b).reshape(a, b); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); me.from_pydata(np.c_[X.ravel(), Y.ravel(), Z.ravel()].tolist(), [], f.tolist()); me.shade_smooth(); o = bpy.data.objects.new(ime, me); C.collection.objects.link(o); me.materials.append(m); SVET.append(o); return o
if KAJ in ("odrasel", "otrok"): SN = .02            # lik osvetli odboj s snega ob nogah, zasuje ga stran
kvader(-14, 14, -16, .1, -.3, -.02, tla, 0)
if SN >= 0 and KAJ != "polozaj": X, Y = np.meshgrid(np.r_[np.linspace(-14, -5, 40), np.linspace(-4.9, 5, 420), np.linspace(5.1, 14, 40)], np.r_[np.linspace(-14, -5, 60), np.linspace(-4.95, .16, 320)], indexing="ij"); mreza("sneg", X, Y, SN + d_(X, Y), sneg)
def kapa(x0, x1, y0, y1, z, h):      # snežna kapa z zaobljenim robom
    X, Y = np.meshgrid(np.linspace(x0, x1, max(12, int((x1 - x0) / .012))), np.linspace(y0, y1, 26), indexing="ij"); e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y) + .02); k = np.sqrt(np.clip(1 - (1 - np.clip(e / (h * .8), 0, 1)) ** 2, 0, 1)); mreza("kapa", X, Y, z - .012 + h * k * (1 + .14 * np.sin(X * 7 + z) + .07 * np.sin(X * 17)), sneg)
if SN >= .02 and KAJ != "polozaj":
    for x0, x1, z0, z1, _ in OKNA: kapa(x0 - .11, x1 + .11, -.13, .12, z0, .10)
    kapa(-3.18, -1.77, -.59, -.05, .50, .17); kapa(1.90, 3.66, -.55, -.02, .66, .19); kapa(-.17, .17, -.40, -.10, 2.735, .07); kapa(-.78, .78, -.13, .02, 2.30, .08)

# ── lik ──
if KAJ in ("odrasel", "otrok"):
    pred = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{VIR}/m/{'fisherman' if KAJ == 'odrasel' else 'kid-in-snowsuit'}-rigged.glb"); nw = [o for o in bpy.data.objects if o not in pred]; arm = [o for o in nw if o.type == "ARMATURE"][0]
    for o in nw:
        if o.name.startswith("Icosphere"): o.hide_render = True
    arm.animation_data_clear()
    from mathutils import Quaternion
    def zavrti(k, os, st):       # vrtenje kosti v prostoru armature okoli osi v stopinjah
        p = arm.pose.bones[k]; bpy.context.view_layer.update(); M = p.matrix.copy(); R = Quaternion(Vector(os), math.radians(st)).to_matrix().to_4x4(); t = M.translation.copy(); M.translation = (0, 0, 0); N = R @ M; N.translation = t; p.matrix = N; bpy.context.view_layer.update()
    for p in arm.pose.bones: p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (1, 0, 0, 0)
    AR = Quaternion((arm.matrix_world.to_3x3().inverted() @ Vector((0, 1, 0))).normalized(), 0); os = tuple((arm.matrix_world.to_3x3().inverted() @ Vector((0, 1, 0))).normalized()); osx = tuple((arm.matrix_world.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()); osz = tuple((arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized())
    k = 26 if KAJ == "odrasel" else 20; zavrti("LeftArm", os, k); zavrti("RightArm", os, -k); zavrti("LeftForeArm", osx, -16); zavrti("RightForeArm", osx, -12); zavrti("neck", osx, -9); zavrti("Head", osz, 14)
    pv = bpy.data.objects.new("pv", None); C.collection.objects.link(pv); kor = arm
    while kor.parent: kor = kor.parent
    kor.parent = pv; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = [o for o in nw if o.type == "MESH" and not o.hide_render][0].evaluated_get(dg); q = np.array([me.matrix_world @ v.co for v in me.data.vertices]); print("LIK", q.min(0), q.max(0))
    f = 1.75 / (q[:, 2].max() - q[:, 2].min()); pv.scale = (f,) * 3; pv.rotation_euler = (0, 0, math.radians(-16)); pv.location = (LIK[0], LIK[1], -q[:, 2].min() * f)

# ── luč, nebo, kamera ──
w = bpy.data.worlds.new("w"); C.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.115, .20, .46, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .34
def luc(tip, loc, moc, barva, vel, cilj=None):
    L = bpy.data.lights.new("l", tip); L.energy = moc; L.color = barva; o = bpy.data.objects.new("l", L); C.collection.objects.link(o); o.location = loc
    if tip == "AREA": L.size = vel
    else: L.shadow_soft_size = vel
    if cilj: o.rotation_euler = (Vector(cilj) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
luc("POINT", (0, -.42, 2.52), 52, (1, .60, .28), .07); luc("AREA", (-6.5, -11, 9), 250, (.46, .62, 1), 6, (0, 0, 1)); luc("AREA", (5.5, -8, 4.5), 62, (1, .70, .42), 2.5, (1, -1, 1.2))
for x in (-2.45, 2.65): luc("AREA", (x, -.25, 1.62), 11, (1, .56, .24), .8, (x, -3, .6))
c = bpy.data.cameras.new("c"); c.lens = 58; c.sensor_width = 36; c.sensor_fit = "HORIZONTAL"; co = bpy.data.objects.new("c", c); C.collection.objects.link(co); C.camera = co; co.location = (.85, -9.6, 3.5); co.rotation_euler = (Vector((.18, 0, 1.72)) - co.location).to_track_quat("-Z", "Y").to_euler()
R = C.render; R.engine = "CYCLES"; C.cycles.device = "CPU"; C.cycles.samples = VZ; C.cycles.use_denoising = True; C.cycles.denoiser = "OPENIMAGEDENOISE"; C.cycles.max_bounces = 6; C.cycles.sample_clamp_indirect = 6; C.cycles.use_adaptive_sampling = True; R.resolution_x = W; R.resolution_y = H; C.view_settings.view_transform = "AgX"; C.view_settings.look = "AgX - Medium High Contrast"; C.view_settings.exposure = .42
if KAJ in ("odrasel", "otrok"):
    R.film_transparent = True
    for o in SVET: o.visible_camera = False
if KAJ == "polozaj":
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); M = co.matrix_world; fr = c.view_frame(scene=C); x0 = min(v.x for v in fr); x1 = max(v.x for v in fr); y0 = min(v.y for v in fr); y1 = max(v.y for v in fr); zz = fr[0].z; A = np.full((H, W, 3), np.nan, np.float32); o0 = M.translation
    for j in range(H):
        for i in range(W):
            v = (M.to_3x3() @ Vector((x0 + (i + .5) / W * (x1 - x0), y1 - (j + .5) / H * (y1 - y0), zz))).normalized(); ok, loc, *_ = C.ray_cast(dg, o0, v)
            A[j, i] = loc if ok else o0 + v * 60
    np.savez_compressed(IZ, p=A, kam=np.array(o0), M=np.array(M), okvir=(x0, x1, y0, y1, zz))
else:
    if IZ.endswith(".png"): R.image_settings.file_format = "PNG"; R.image_settings.color_mode = "RGBA" if R.film_transparent else "RGB"
    R.filepath = IZ; bpy.ops.render.render(write_still=True)
