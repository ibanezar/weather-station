"""Vprega za /bozicek/: iz 3D-modelov izriše sličice jelena in Božička v saneh (bozicek/jeleni.webp, sani.webp).

Enkratno, ročno (rabi pip install bpy numpy pillow, Python 3.13; Cycles na procesorju, okoli 2 s na sličico). Modeli so z grab3d.com
(CC0 1.0, narejeni s pomočjo umetne inteligence): reindeer.glb, sleigh.glb, santa_r.glb (z okostjem) v mapi MAPA. V repozitoriju jih ni.

    export MAPA=/pot/do/mape
    python3 tools/bozicek_vprega.py jelen $MAPA/d 0,1,2,3,4,5,6,7,8,9,10,11 12 170 32 > $MAPA/d.log
    python3 tools/bozicek_vprega.py sani  $MAPA/s 0,1,2,3,4,5 6 190 28 .10 -.12 1.06 > $MAPA/s.log
    python3 tools/bozicek_vprega.py zlozi        # iz korena; zapiše obe sliki in konstanti JEL/SANI v bozicek/prizor.js

Jelen v modelu nima okostja, zato galop računa pose() (utežen zasuk sklepov, 12 sličic). Po zlaganju poženi generate_bozicek_page.py (?v=)
in, če je na naslovnici božična pasica, tools/bozicek_pasica.mjs.
"""
import json, math, os, re, sys
KAJ = sys.argv.pop(1); W = os.path.join(os.environ["MAPA"], "")

if KAJ != 'zlozi':
    import bpy,bmesh,numpy as np
    from mathutils import Vector,Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    def load(f):
        a=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=W+f+'.glb');n=[o for o in bpy.data.objects if o not in a]
        for o in list(n):
            if o.name.startswith('Icosphere'): bpy.data.objects.remove(o);n.remove(o)
        return n
    def weld(me):
        if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
        b=bmesh.new();b.from_mesh(me);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5);b.to_mesh(me);b.free();me.shade_smooth()
    def mat(n,c,r,m,em=None):
        q=bpy.data.materials.new(n);q.use_nodes=True;p=q.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
        if em:p.inputs['Emission Color'].default_value=(*em,1);p.inputs['Emission Strength'].default_value=6
        return q
    def area(loc,at,size,e,c):
        l=bpy.data.lights.new('a','AREA');l.size=size;l.energy=e;l.color=c;o=bpy.data.objects.new('a',l);bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
    def setup(at,w,h,ppm,smp,az=14,el=11):
        s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=smp;s.cycles.use_denoising=True;s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.view_settings.look='None'
        s.render.resolution_x=w;s.render.resolution_y=h;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
        W0=bpy.data.worlds.new('w');s.world=W0;W0.use_nodes=True;b=W0.node_tree.nodes['Background'];b.inputs[0].default_value=(.50,.62,1,1);b.inputs[1].default_value=.55
        c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=max(w,h)/ppm;o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o
        a,e=math.radians(az),math.radians(el);d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)));at=Vector(at);o.location=at+d*12;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
        area(at+Vector((2.2,-4.5,3.2)),at,2.5,270,(1,.93,.82))        # topla glavna luč spredaj
        area(at+Vector((-2.5,4.2,4.2)),at,2.0,1500,(.55,.72,1))        # mesečina zadaj (rob)
        area(at+Vector((3.5,2.5,2.5)),at,1.5,420,(.65,.78,1))
        return s,o
    def px(s,cam,p):
        from bpy_extras.object_utils import world_to_camera_view as f
        v=f(s,cam,Vector(p));return [round(v.x*s.render.resolution_x,1),round((1-v.y)*s.render.resolution_y,1)]

if KAJ == 'jelen':
    A=sys.argv;out=A[1];fr=[int(i) for i in A[2].split(',')];N=int(A[3]);sc=float(A[4]);smp=int(A[5])
    o=[x for x in load('reindeer') if x.type=='MESH'][0];me=o.data;weld(me)
    P=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',P);P=P.reshape(-1,3).astype(float)
    ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    red=mat('usnje',(.42,.012,.018),.38,0);gold=mat('zlato',(1,.62,.16),.22,1)
    def band(pt,nr,width,off,sel,K=72,th=.012):
        nr=np.array(nr,float);nr/=np.linalg.norm(nr);u=np.array([1.,0,0]);v=np.cross(nr,u);q=P[sel];d=(q-pt)@nr;q=q[abs(d)<.02]-pt;an=np.arctan2(q@v,q@u);R=np.hypot(q@u,q@v);r=np.zeros(K)
        for i in range(K):
            t=2*math.pi*i/K-math.pi;w=abs((an-t+math.pi)%(2*math.pi)-math.pi)<2*math.pi/K;r[i]=np.percentile(R[w],97) if w.any() else np.nan
        bad=np.isnan(r);r[bad]=np.interp(np.flatnonzero(bad),np.flatnonzero(~bad),r[~bad],period=K)
        for _ in range(3): r=.25*np.roll(r,1)+.5*r+.25*np.roll(r,-1)
        V=[];F=[]
        for i in range(K):
            t=2*math.pi*i/K-math.pi;c=u*math.cos(t)+v*math.sin(t)
            for a,b in((-.5,-th),(-.5,off*.6),(-.36,off+.004),(.36,off+.004),(.5,off*.6),(.5,-th)): V.append(pt+c*(r[i]+b)+nr*a*width)
        for i in range(K):
            for j in range(5): a=i*6+j;b=((i+1)%K)*6+j;F.append((a,b,b+1,a+1))
        ctr=lambda t:pt+(u*math.cos(t)+v*math.sin(t))*(np.interp((t+math.pi)%(2*math.pi),np.arange(K)*2*math.pi/K,r,period=2*math.pi)+off)
        return V,F,ctr
    OB=[]
    def add(V,F,m):
        M=bpy.data.meshes.new('x');M.from_pydata([tuple(p) for p in V],[],F);M.materials.append(m);M.shade_smooth();x=bpy.data.objects.new('x',M);bpy.context.scene.collection.objects.link(x);OB.append((x,np.array(V,float)));return x
    def ball(c,r):
        M=bpy.data.meshes.new('b');b=bmesh.new();bmesh.ops.create_uvsphere(b,u_segments=16,v_segments=10,radius=r);b.to_mesh(M);b.free();V=np.array([tuple(v.co) for v in M.vertices])+c;F=[tuple(p.vertices) for p in M.polygons];bpy.data.meshes.remove(M);add(V,F,gold)
    tor=(P[:,2]>.46)&(P[:,1]>-.62)&(P[:,2]<1.22)
    V,F,c1=band(np.array([0,-.33,.84]),(0,-.80,.42),.062,.016,tor);add(V,F,red)
    for t in np.linspace(-math.pi,math.pi,17)[:-1]: ball(c1(t)+np.array([0,-.012,0]),.026)
    V,F,c2=band(np.array([0,.10,.80]),(0,1,.02),.050,.012,tor);add(V,F,red)
    for t in (math.pi*.0,math.pi):
        for d in(-.55,-.2,.2,.55): ball(c2(t+d),.020)
    def side(sx):                                                  # vlečni jermen ob boku
        L=[];ys=np.linspace(-.30,.80,26)
        for y in ys:
            z=.80+.05*ss(.2,.8,y);w=(abs(P[:,1]-y)<.03)&(abs(P[:,2]-z)<.03);X=(P[w,0]*sx).max() if w.any() else .1;L.append([y,z,X])
        L=np.array(L);x=L[:,2].copy()
        for _ in range(3): x[1:-1]=np.maximum(L[1:-1,2],.25*x[:-2]+.5*x[1:-1]+.25*x[2:])
        V=[];F=[]
        for (y,z,_),X in zip(L,x):
            for a,b in((-.018,-.01),(-.014,.012),(.014,.012),(.018,-.01)): V.append((sx*(X+b),y,z+a))
        for i in range(len(L)-1):
            for j in range(3): a=i*4+j;F.append((a,a+1,a+5,a+4))
        add(V,F,red)
    side(1);side(-1)
    nose=np.array([0,-.815,1.0]);k=np.argmin(P[:,1]+(P[:,2]>1.15)*9);nose=P[k].copy();nose[0]=0;print('smrcek',nose)
    def rot(Q,piv,a,w):                                            # a>0: naprej (proti -y); w: teža
        a=-a*w;y=Q[:,1]-piv[0];z=Q[:,2]-piv[1];c,s=np.cos(a),np.sin(a);R=Q.copy();R[:,1]=piv[0]+y*c-z*s;R[:,2]=piv[1]+y*s+z*c;return R
    def pose(Q0,ph):
        Q=Q0.copy();T=2*math.pi;x,y,z=Q0.T
        lf=(1-ss(.46,.80,z))*(1-ss(.02,.16,y))*ss(-.50,-.34,y);lf=np.where(z<.46,(y<.2)*1.,lf);lh=(1-ss(.50,.92,z))*ss(.18,.40,y);lh=np.where(z<.38,(y>=.2)*1.,(1-ss(.50,.92,z))*ss(.35,.48,y))
        for sd,df,dh in((1,0,0),(-1,.13,.10)):
            q=.0015+.05*ss(.47,.64,z);m=ss(-q,q,x*sd)
            p=ph+.56+df;u=.22+.70*math.sin(T*p);f=1.55*(.5+.5*math.cos(T*p))**1.6
            w=lf*m;K=np.zeros(len(Q))
            # od spodaj navzgor: kopito, koleno, rama (vsak sklep v mirujoči legi)
            g=(w>0)&(y<.2);S=Q0[g];R=Q[g];ww=w[g];zz=S[:,2]
            R=rot(R,(-.135,.085),-(.25+.7*f),1-ss(.06,.11,zz));R=rot(R,(-.13,.30),-f,1-ss(.25,.35,zz));R=rot(R,(-.14,.70),u,ww);Q[g]=R
            p=ph+dh;u=.04+.56*math.sin(T*p);f=1.15*(.5+.5*math.cos(T*p))**1.6
            w=lh*m;g=(w>0)&(y>=.2);S=Q0[g];R=Q[g];ww=w[g];zz=S[:,2]
            R=rot(R,(.56,.085),-(.15+.6*f),1-ss(.06,.11,zz));R=rot(R,(.62,.42),.45*f-.10,1-ss(.36,.48,zz));R=rot(R,(.45,.60),-f*.95,(1-ss(.50,.72,zz)));R=rot(R,(.42,.86),u,ww);Q[g]=R
        n=np.where(z>1.22,1,ss(.82,1.16,-y*.7+z*.7))*(y<.25)
        Q=rot(Q,(-.24,.92),.20+.055*math.sin(T*ph+.9),n);
        tl=ss(.72,.84,y)*(z>.6);Q=rot(Q,(.72,.93),-.35-.2*math.sin(T*ph),tl)   # rep navzgor
        Q=rot(Q,(.1,.8),-.085*math.sin(T*ph+.55),np.ones(len(Q)));Q[:,2]+=.035*math.sin(T*ph+1.2);return Q
    piv=bpy.data.objects.new('p',None);bpy.context.scene.collection.objects.link(piv);piv.rotation_euler=(0,0,math.pi/2)
    for x in [o]+[a for a,_ in OB]: x.parent=piv
    # okvir: 2,10 x 2,05 m
    w,h=int(round(2.34*sc)),int(round(2.06*sc));s,cam=setup((-.03,0,.86),w,h,sc,smp);info=[]
    for i in fr:
        ph=i/N;Q=pose(P,ph);me.vertices.foreach_set('co',Q.astype('f').ravel());me.update()
        for a,V in OB:a.data.vertices.foreach_set('co',pose(V,ph).astype('f').ravel());a.data.update()
        s.render.filepath=out+f'_{i:02d}.png';bpy.ops.render.render(write_still=True);n=pose(nose[None],ph)[0];bpy.context.view_layer.update()
        c=pose(np.array([[0,-.33,.80],[0,.80,.86]]),ph);info.append([i,px(s,cam,(0,0,.86)),px(s,cam,(-n[1],n[0],n[2])),px(s,cam,(-c[0,1],0,c[0,2])),px(s,cam,(-c[1,1],0,c[1,2]))])
    print('INFO',json.dumps([w,h,info]))

elif KAJ == 'sani':
    A=sys.argv;out=A[1];fr=[int(i) for i in A[2].split(',')];N=int(A[3]);sc=float(A[4]);smp=int(A[5]);SX,SZ=float(A[6]),float(A[7]);SS=float(A[8]) if len(A)>8 else 1
    sl=[x for x in load('sleigh') if x.type=='MESH'][0];weld(sl.data);sl.rotation_mode='XYZ';sl.rotation_euler=(0,0,math.pi);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();H=[]
    for i in range(-11,12):
        x=i*.1;r=bpy.context.scene.ray_cast(dg,Vector((x,0.05,3)),Vector((0,0,-1)));H.append((round(x,1),round(r[1].z,2) if r[0] else None))
    print('VIS',H)
    os_=load('santa_r');ar=[o for o in os_ if o.type=='ARMATURE'][0];me=[o for o in os_ if o.type=='MESH'][0];weld(me.data)
    C=np.empty(len(me.data.vertices)*3,'f');me.data.vertices.foreach_get('co',C);C=C.reshape(-1,3);ax=int(np.argmax(np.ptp(C,axis=0)));zz=C[:,ax];print('OS',ax,zz.min(),zz.max())
    vg=me.vertex_groups.new(name='vidno');vg.add([int(i) for i in np.flatnonzero(zz>zz.min()+.27*np.ptp(zz))],1,'REPLACE');mm=me.modifiers.new('m','MASK');mm.vertex_group='vidno'
    ar.animation_data_clear();
    for a in list(bpy.data.actions):bpy.data.actions.remove(a)
    B=ar.pose.bones
    for b in B:b.matrix_basis=Matrix()
    bpy.context.view_layer.update()
    def rotb(b,R):
        M=B[b].matrix.copy();h=M.translation.copy();B[b].matrix=Matrix.Translation(h)@R.to_4x4()@Matrix.Translation(-h)@M;bpy.context.view_layer.update()
    def aim(b,c,d):
        v=B[c].matrix.translation-B[b].matrix.translation;rotb(b,v.rotation_difference(Vector(d)).to_matrix())
    rx=lambda g:Matrix.Rotation(math.radians(g),3,'X')
    for s_ in('Left','Right'): rotb(s_+'UpLeg',rx(-78));rotb(s_+'Leg',rx(66))
    rotb('Spine02',rx(4));rotb('Head',Matrix.Rotation(math.radians(-14),3,'Z')@rx(-3))
    aim('RightArm','RightForeArm',(-.32,-.42,-.85));aim('RightForeArm','RightHand',(.22,-1,.10))
    base={b.name:b.matrix_basis.copy() for b in B}
    hold=bpy.data.objects.new('h',None);bpy.context.scene.collection.objects.link(hold);hold.rotation_euler=(0,0,math.pi/2);hold.location=(SX,0,SZ);hold.scale=(SS,)*3;ar.parent=hold
    # svetilka na krivini sani
    gold=mat('zlato',(1,.62,.16),.22,1);gl=mat('luc',(1,.7,.3),.4,0,(1,.62,.22))
    p=bpy.data.lights.new('l','POINT');p.energy=14;p.color=(1,.66,.3);p.shadow_soft_size=.08;po=bpy.data.objects.new('l',p);bpy.context.scene.collection.objects.link(po);po.location=(1.20,-.12,1.12)
    def cyl(r1,r2,d,z,m):
        bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=r1,radius2=r2,depth=d,location=(1.215,0,z));bpy.context.object.data.materials.append(m)
    cyl(.040,.040,.11,1.13,gl);cyl(.055,.050,.022,1.066,gold);cyl(.064,.012,.055,1.210,gold);cyl(.006,.006,.12,1.29,gold)
    for t in range(4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.006,depth=.12,location=(1.215+.05*math.cos(t*math.pi/2+.6),.05*math.sin(t*math.pi/2+.6),1.13));bpy.context.object.data.materials.append(gold)
    w,h=int(round(2.9*sc)),int(round(2.44*sc));s,cam=setup((0,0,1.0),w,h,sc,smp);info=[]
    for i in fr:
        q=math.cos(math.pi*i/(N-1))
        for b in B:b.matrix_basis=base[b.name]
        bpy.context.view_layer.update()
        aim('LeftArm','LeftForeArm',(.62,-.42,.42));aim('LeftForeArm','LeftHand',(.10+.34*q,-.55+.10*q,.95));rotb('Spine01',rx(1.3*q))
        s.render.filepath=out+f'_{i:02d}.png';bpy.ops.render.render(write_still=True)
        info+=[[px(s,cam,ar.matrix_world@B['RightHand'].matrix.translation),px(s,cam,(1.215,0,1.13)),px(s,cam,(1.05,0,.30)),px(s,cam,(0,0,.6))]]
    print('INFO',json.dumps([w,h,info]))

elif KAJ == 'zlozi':
    from PIL import Image
    Q=80
    inf=lambda f:json.loads([l for l in open(W+f) if l.startswith('INFO [')][-1][5:])
    def mreza(pre,n,st,out):
        a=[Image.open(f'{W}{pre}_{i:02d}.png').convert('RGBA') for i in range(n)];w,h=a[0].size;o=Image.new('RGBA',(w*st,h*-(-n//st)))
        for i,m in enumerate(a):
            bb=m.getbbox();assert bb[0]>0 and bb[1]>0 and bb[2]<w and bb[3]<h,('rob',pre,i,bb,(w,h));o.paste(m,(i%st*w,i//st*h))
        o.save(out,quality=Q,method=6,alpha_quality=85);print(out,o.size,os.path.getsize(out));return w,h
    w,h=mreza('d',12,4,'bozicek/jeleni.webp');d=inf('d.log')[2];av=lambda k:[round(sum(x[k][j] for x in d)/len(d),1) for j in(0,1)]
    J=f"w: {w}, h: {h}, n: 12, st: 4, m: 170, a: {d[0][1]}, ovr: {av(3)}, zad: {av(4)}, nos: {[x[2] for x in d]}"
    w,h=mreza('s',6,3,'bozicek/sani.webp');s=inf('s.log')[2]
    S=f"w: {w}, h: {h}, n: 6, st: 3, m: 190, a: {s[0][3]}, roka: {s[0][0]}, luc: {s[0][1]}, vlek: {s[0][2]}"
    p='bozicek/prizor.js';t=open(p,encoding='utf-8').read()
    t=re.sub(r"var JEL = \{.*?\}, SANI = \{.*?\};",lambda _:f"var JEL = {{ {J} }}, SANI = {{ {S} }};",t,flags=re.S);open(p,'w',encoding='utf-8').write(t);print(J[:200]);print(S)
