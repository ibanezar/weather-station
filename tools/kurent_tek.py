exec(open('/home/user/weather-station/tools/kurent_lik.py').read().split("if __name__")[0])
import time
NF, W, H = 10, 400, 440
def korak(p, rog):
    """Poskočen tek na mestu: noga v opori drsi nazaj, v zamahu se dvigne visoko; faza p v [0, 1)."""
    dv = .02 + .13 * abs(math.sin(2 * math.pi * p)) ** 1.2; Z = dict(dvig=dv, zv=.42 + .16 * math.sin(4 * math.pi * p + .6), nag=.07 + .05 * math.sin(4 * math.pi * p))
    for s, a, kk, ss in ((1, p, 'kD', 'sD'), (-1, (p + .5) % 1, 'kL', 'sL')):
        if a < .42: q = a / .42; y, z = -.27 + .54 * q, .15 + .05 * (1 - math.sin(math.pi * q))
        else: q = (a - .42) / .58; y, z = .27 - .54 * (q * q * (3 - 2 * q)), .20 + .30 * math.sin(math.pi * q) ** 1.1
        F = V3(s * .185, y, z + dv * .55 - dv); Hh = V3(s * .13, 0, .86); d = F - Hh; L = np.linalg.norm(d); l1, l2 = .37, .41
        if L > .77: F = Hh + d * .77 / L; d = F - Hh; L = .77
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); u = d / L; n = V3(0, -1, 0) - u * (V3(0, -1, 0) @ u); n /= np.linalg.norm(n); Z[kk], Z[ss] = tuple(Hh + u * x + n * h), tuple(F)
    w = math.sin(2 * math.pi * p); c = math.sin(4 * math.pi * p + .9)
    Z.update(kom=(.58, -.03 + .04 * w, 1.50 + .03 * c), rok=(.70 + .03 * c, -.14 + .07 * w, 1.84 + .05 * c), kij=(.24 + .16 * c, -.08 + .14 * w, 1.), kom2=(-.50, -.10 - .10 * w, 1.16 + .02 * c), rok2=(-.62, -.34 - .16 * w, 1.32 + .06 * c)); return Z
if __name__ == '__main__':
    os_ = __import__('os'); vz, gs, smp = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); t = time.time()
    for tip in ('pernati', 'rogati'):
        for sm, az in (('l', 40), ('d', -40)):
            for i in range(NF):
                f = f'{vz}/{tip}-{sm}-{i:02d}.png'
                if os_.path.exists(f) or (len(sys.argv) > 4 and i % int(sys.argv[4])): continue
                reset(); kurent(tip, gs, korak(i / NF, tip == 'rogati')); oder((0, .0, 1.40), W, H, H / 3.02, smp, az=az, el=11, svet=.62); at = Vector((0, 0, 1.40)); R = Matrix.Rotation(math.radians(az), 4, 'Z')
                for o in list(bpy.data.objects):
                    if o.type == 'LIGHT': bpy.data.objects.remove(o)
                for loc, size, en, col in (((2.9, -3.4, 2.7), 1.5, 380, (1, .90, .74)), ((-2.4, 3.2, 2.4), 1.4, 430, (.72, .84, 1)), ((2.8, 2.6, 1.8), 1.4, 380, (1, .78, .48))):
                    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = en; l.color = col; q = link(bpy.data.objects.new('a', l)); q.location = at + (R @ Vector(loc)); q.rotation_euler = (at - q.location).to_track_quat('-Z', 'Y').to_euler()
                s = bpy.context.scene; s.render.filepath = f; bpy.ops.render.render(write_still=True); print(f, round(time.time() - t, 1), flush=True)
