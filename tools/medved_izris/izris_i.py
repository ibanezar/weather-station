"""izris.py scena.blend izhod sonce|oblak W H vzorcev kaj(brez|medved|korak) kadri [x0 y0 x1 y1 (izrez 0-1)]"""
import bpy,math,sys,os
from mathutils import Vector,Euler
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'vir','');A=sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=A[0]);C=bpy.context.scene;st=A[2];W,H,sm=map(int,A[3:6])
r=C.render;r.engine='CYCLES';C.cycles.device='CPU';C.cycles.samples=sm;C.cycles.use_denoising=True;C.cycles.denoiser='OPENIMAGEDENOISE';C.cycles.max_bounces=6;C.cycles.transparent_max_bounces=12;C.cycles.use_adaptive_sampling=True;C.cycles.adaptive_threshold=.03
r.resolution_x=W;r.resolution_y=H;r.film_transparent=False;C.view_settings.view_transform='AgX';C.view_settings.look='AgX - Medium High Contrast';C.view_settings.exposure=.45 if st=='sonce' else .2;C.render.use_persistent_data=True
w=bpy.data.worlds.new('w');C.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;e=n.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(O+'ph/snow_field_puresky.hdr');mp=n.new('ShaderNodeMapping');tc=n.new('ShaderNodeTexCoord');l.new(tc.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],e.inputs[0]);bg=n['Background']
if st=='sonce':
    bg.inputs[0].default_value=(.20,.36,.72,1);bg.inputs[1].default_value=.62
    L=bpy.data.lights.new('s','SUN');L.energy=6.0;L.color=(1,.84,.62);L.angle=math.radians(.7);o=bpy.data.objects.new('s',L);C.collection.objects.link(o);o.rotation_euler=Vector((.90,.10,-.47)).to_track_quat('-Z','Y').to_euler()
else: bg.inputs[0].default_value=(.60,.66,.76,1);bg.inputs[1].default_value=.95
for m in bpy.data.materials:
    if m.node_tree and 'MEGLA' in m.node_tree.nodes: x=m.node_tree.nodes['MEGLA'];x.inputs[0].default_value=(.60,.75,.98,1) if st=='sonce' else (.66,.70,.77,1);x.inputs[1].default_value=.80 if st=='sonce' else .78
g=n.new('ShaderNodeNewGeometry');sx=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sx.inputs[0]);cr=n.new('ShaderNodeValToRGB');l.new(sx.outputs[2],cr.inputs[0]);E=cr.color_ramp.elements
if st=='sonce': E[0].color=(.60,.76,1,1);E[1].color=(.10,.24,.62,1);E[1].position=.62;E[0].position=.02
else: E[0].color=(.68,.72,.79,1);E[1].color=(.52,.57,.66,1);E[1].position=.7
l.new(cr.outputs[0],bg.inputs[0])
c=bpy.data.cameras.new('c');c.lens=37;co=bpy.data.objects.new('c',c);C.collection.objects.link(co);C.camera=co;co.location=(1.45,-6.4,2.0);co.rotation_euler=(Vector((.52,1.2,1.12))-co.location).to_track_quat('-Z','Y').to_euler();c.dof.use_dof=True;c.dof.aperture_fstop=5.6;c.dof.focus_distance=6.2

MER=.86;GLAVA=1
if A[6]!='brez':
    from mathutils import Quaternion,Matrix
    a0=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=O+'medved/bear.glb');nw=[o for o in bpy.data.objects if o not in a0];arm=[o for o in nw if o.type=='ARMATURE'][0]
    for o in nw:
        if o.name.startswith('Icosphere'): o.hide_render=True;o.hide_viewport=True
    for o in nw:
        if o.type=='MESH':
            for m in o.data.materials:
                if not m or not m.node_tree: continue
                for z in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
                    i=z.inputs['Base Color']
                    if i.links: f0=i.links[0].from_socket;hs=m.node_tree.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.70;hs.inputs['Hue'].default_value=.512;hs.inputs['Value'].default_value=.92;m.node_tree.links.new(f0,hs.inputs['Color']);m.node_tree.links.new(hs.outputs[0],i)
    AD=arm.animation_data_create()
    for tr in list(AD.nla_tracks): tr.mute=True
    AK={a.name.split('.')[0]:a for a in bpy.data.actions};PB=arm.pose.bones;par=arm
    while par.parent: par=par.parent
    pv=bpy.data.objects.new('pv',None);C.collection.objects.link(pv);par.parent=pv;pv.scale=(MER,)*3
    def poza(ime,k):
        a=AK[ime];AD.action=a
        if a.slots: AD.action_slot=a.slots[0]
        C.frame_set(int(k),subframe=k%1);r={b.name:b.matrix_basis.decompose() for b in PB};AD.action=None;return r
    def nastavi(p):
        for b in PB: q=p[b.name];b.matrix_basis=Matrix.LocRotScale(*q)
    def mesaj(p,q,f): return {k:(p[k][0].lerp(q[k][0],f),p[k][1].slerp(q[k][1],f),p[k][2].lerp(q[k][2],f)) for k in p}
    TER=bpy.data.objects['teren']
    def tla(x,y):
        h,lo,*_=TER.ray_cast(Vector((x,y,.45 if y>.25 else 3)),Vector((0,0,-1)));return lo.z if h else 0
    ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
    # pot: iz rova po loku do mesta pred brlogom (kader 0-47 izhod, 48-79 zanka: gleda v sneg na svoji levi)
    P0,P1,P2=Vector((-1.86,3.0)),Vector((-1.55,-.3)),Vector((-.10,-1.75));KORAK=STEP=1.15*MER   # m na cikel hoje
    bz=lambda u:(1-u)**2*P0+2*u*(1-u)*P1+u*u*P2;UU=[i/400 for i in range(401)];DL=[0]
    for i in range(400): DL.append(DL[-1]+(bz(UU[i+1])-bz(UU[i])).length)
    def na(d): import bisect;i=min(400,bisect.bisect_left(DL,d));return UU[i]
    def kader(k):
        IZ=40;izh=min(k,IZ)/IZ;d=DL[-1]*(1-(1-izh)**1.35 if izh<1 else 1);u=na(d);p=bz(u);v=bz(min(1,u+.01))-bz(max(0,u-.01));faza=(d/KORAK*16)%16
        w=poza('walk',faza);m=ss(31,41,k);idl=poza('idle',((k-48)/32*48)%48 if k>=48 else (k-48+32)/32*48%48);q=mesaj(w,idl,m);nastavi(q)
        kot=math.degrees(math.atan2(v.x,-v.y));pv.location=(p.x,p.y,0);pv.rotation_euler=(0,0,math.radians(kot))
        fz=[tla(*(p+Vector((math.sin(math.radians(kot)),-math.cos(math.radians(kot))))*s)) for s in(-.75,0,.75)];pv.location.z=(fz[0]+fz[2])/2-.025
        pv.rotation_euler=Euler((math.atan2(fz[0]-fz[2],1.5),0,math.radians(kot)),'XYZ');bpy.context.view_layer.update()
        g=ss(37,47,k)*GLAVA
        if g:      # pogled proti senci: vrat in glava se obrneta v levo in navzdol (svetovne osi)
            for ime,yaw,pit in(('neck_01',13,7),('neck1',15,8),('head',17,9)):
                b=PB[ime];M=arm.matrix_world@b.matrix;c=M.translation.copy();fw=Vector((math.sin(math.radians(kot)),-math.cos(math.radians(kot)),0));lv=Vector((-fw.y,fw.x,0))
                R=Matrix.Translation(c)@(Matrix.Rotation(math.radians(yaw*g),4,'Z')@Matrix.Rotation(math.radians(pit*g),4,lv))@Matrix.Translation(-c);b.matrix=arm.matrix_world.inverted()@R@M;bpy.context.view_layer.update()
        C.frame_set(0) if 0 else None
B=A[8:12]
if len(B)==4: r.use_border=True;r.use_crop_to_border=True;r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=map(float,B)
r.image_settings.file_format='PNG'
KK=[0] if A[6]=='brez' else [float(v) for v in A[7].split(',')]
if A[6]=='korak':
    for ime in('frontToe.L','rearToe.L'):
        v=[]
        for i in range(16): nastavi(poza('walk',i));bpy.context.view_layer.update();q=arm.matrix_world@PB[ime].head;v.append((round(q.y/MER,3),round(q.z/MER,3)))
        print(ime,v)
    sys.exit()
import numpy as np,json
from bpy_extras.object_utils import world_to_camera_view as wcv
SD=Vector((.90,.10,-.47)).normalized()
def izrez():      # okvir medveda in njegove sence (delež slike), z robom
    dg=bpy.context.evaluated_depsgraph_get();T=[]
    for o in nw:
        if o.type!='MESH' or o.hide_render: continue
        e=o.evaluated_get(dg);m=e.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3)[::97];M=np.array(e.matrix_world);T.append(v@M[:3,:3].T+M[:3,3]);e.to_mesh_clear()
    v=np.concatenate(T);d=np.array(SD);g=v+d*((v[:,2:3]+.03)/-d[2])*(1 if st=='sonce' else .16);P=[wcv(C,co,Vector(q)) for q in np.concatenate([v,g])]
    x=[p.x for p in P];y=[p.y for p in P];return max(0,min(x)-.03),max(0,min(y)-.035),min(1,max(x)+.03),min(1,max(y)+.035)
IZ={}
if A[6]=='ikona':
    for o in bpy.data.objects:
        if o.type=='MESH' and o not in nw: o.hide_render=True
    r.film_transparent=True;r.image_settings.color_mode='RGBA';kader(60);p=pv.location;pv.rotation_euler=(0,0,math.radians(20));m=bpy.data.meshes.new('t');s=9;m.from_pydata([(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0)],[],[(0,1,2,3)]);f=bpy.data.objects.new('t',m);C.collection.objects.link(f);f.location=(p.x,p.y,p.z+.03);f.is_shadow_catcher=True
    c.dof.use_dof=False;c.lens=60;co.location=(p.x+.9,p.y-6.6,p.z+3.0);co.rotation_euler=(Vector((p.x+.62,p.y,p.z+.42))-co.location).to_track_quat('-Z','Y').to_euler();r.filepath=A[1];bpy.ops.render.render(write_still=True);sys.exit()
for k in KK:
    if A[6]!='brez':
        kader(k)
        if len(B)!=4:
            b=izrez();q=[round(b[0]*W/16)*16,round(b[1]*H/16)*16,round(b[2]*W/16)*16,round(b[3]*H/16)*16];r.use_border=r.use_crop_to_border=True
            r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=q[0]/W+1e-5,q[1]/H+1e-5,q[2]/W+1e-5,q[3]/H+1e-5;open((A[1]%round(k*2)).replace('.png','.json'),'w').write(json.dumps(q))
    f=A[1]%round(k*2) if '%' in A[1] else A[1]
    if '%' in A[1] and os.path.exists(f): continue
    r.filepath=f;bpy.ops.render.render(write_still=True)
