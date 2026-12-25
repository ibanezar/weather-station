"""Prizor brloga za /medved/: SDF teren s kupom in rovom, smreke, korenine, skale (Poly Haven, CC0). Raba: scena.py izhod.blend"""
import bpy,math,sys,os,numpy as np
from mathutils import Vector,Euler
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'vir','')
bpy.ops.wm.read_factory_settings(use_empty=True);C=bpy.context.scene;rng=np.random.default_rng(4)
# ── teren ──
h=.055;X,Y,Z=np.mgrid[-9:9:h,-6.5:9:h,-1.2:4.2:h].astype(np.float32)
def sum_(sc,a,sd): r=np.random.default_rng(sd);n=[max(2,int(s/sc)+3) for s in(18,15.5)];from scipy.ndimage import zoom;g=r.normal(size=n);q=zoom(g,(X.shape[0]/n[0],X.shape[1]/n[1]),order=3)[:X.shape[0],:X.shape[1]];return a*q
H=.10*np.sin(X[:,:,0]*.5+1)+.05*np.maximum(0,Y[:,:,0]-1)**1.35+sum_(1.7,.05,1)+sum_(.55,.012,2)
tla=Z-H[:,:,None]
def elip(c,r): q=np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2);return (q-1)*min(r)
def smin(a,b,k): t=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-t)+a*t-k*t*(1-t)
def kaps(p,q,r): p,q=np.array(p),np.array(q);d=q-p;t=np.clip(((X-p[0])*d[0]+(Y-p[1])*d[1]+(Z-p[2])*d[2])/(d@d),0,1);return np.sqrt((X-p[0]-t*d[0])**2+(Y-p[1]-t*d[1])**2+(Z-p[2]-t*d[2])**2)-r
kup=smin(elip((-2.1,3.1,.1),(3.0,2.2,2.25)),elip((-4.4,3.6,.0),(2.6,2.0,1.6)),.9)
f=smin(tla,kup+gaussian_filter(rng.normal(size=X.shape).astype(np.float32),6)*1.1,.7)
rov=np.minimum(kaps((-1.55,.6,.42),(-1.85,3.6,.35),.80),kaps((-1.55,.6,.70),(-1.85,3.6,.6),.62))
f=-smin(-f,rov,.16)
V,F,N,_=marching_cubes(f,0,spacing=(h,)*3);V+=(-9,-6.5,-1.2)
me=bpy.data.meshes.new('teren');me.from_pydata(V.tolist(),[],F[:,::-1].tolist());me.update();me.shade_smooth()
ob=bpy.data.objects.new('teren',me);C.collection.objects.link(ob)
# globina v rovu -> zemlja
def zunaj(v): p,q=np.array((-1.55,.6,.5)),np.array((-1.85,3.6,.45));d=q-p;t=((v-p)@d)/(d@d);r=np.linalg.norm(v-p-np.clip(t,0,1)[:,None]*d,axis=1);return np.clip((t-.10)/.12,0,1)*np.clip((1.05-r)/.12,0,1)
a=me.attributes.new('zemlja','FLOAT','POINT');a.data.foreach_set('value',zunaj(V).astype(np.float32))
def nov(ime): q=bpy.data.materials.new(ime);q.use_nodes=True;return q,q.node_tree.nodes,q.node_tree.links
q,n,l=nov('sneg');p=n['Principled BSDF'];p.inputs['Base Color'].default_value=(.86,.88,.92,1);p.inputs['Roughness'].default_value=.55;p.inputs['Subsurface Weight'].default_value=.0;p.inputs['Specular IOR Level'].default_value=.35
tc=n.new('ShaderNodeTexCoord')
def sum3(sc,st,di,pre=None):
    z=n.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=sc;z.inputs['Detail'].default_value=5;b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=di;l.new(tc.outputs['Object'],z.inputs['Vector']);l.new(z.outputs[0],b.inputs['Height'])
    if pre:l.new(pre.outputs[0],b.inputs['Normal'])
    return b
b=sum3(90,.35,.01,sum3(9,.4,.03));l.new(b.outputs[0],p.inputs['Normal'])
z=n.new('ShaderNodeBsdfPrincipled');z.inputs['Roughness'].default_value=.95;zz=n.new('ShaderNodeTexNoise');zz.inputs['Scale'].default_value=7;zz.inputs['Detail'].default_value=8;cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.012,.008,.005,1);cr.color_ramp.elements[1].color=(.085,.055,.035,1);l.new(zz.outputs[0],cr.inputs[0]);l.new(cr.outputs[0],z.inputs['Base Color']);zb=n.new('ShaderNodeBump');zb.inputs['Strength'].default_value=1;zb.inputs['Distance'].default_value=.06;l.new(zz.outputs[0],zb.inputs['Height']);l.new(zb.outputs[0],z.inputs['Normal'])
at=n.new('ShaderNodeAttribute');at.attribute_name='zemlja';mx=n.new('ShaderNodeMixShader');l.new(at.outputs['Fac'],mx.inputs[0]);l.new(p.outputs[0],mx.inputs[1]);l.new(z.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],n['Material Output'].inputs['Surface']);me.materials.append(q)
# ── sneg na tujih materialih: kjer ploskev gleda navzgor ──
def zasnezi(m,od,do,moc=1):
    if m.get('zs') or not m.use_nodes: return
    m['zs']=1;n=m.node_tree.nodes;l=m.node_tree.links;out=[x for x in n if x.type=='OUTPUT_MATERIAL' and x.is_active_output][0]
    if not out.inputs['Surface'].links: return
    s=out.inputs['Surface'].links[0].from_socket;g=n.new('ShaderNodeNewGeometry');x=n.new('ShaderNodeSeparateXYZ');l.new(g.outputs['Normal'],x.inputs[0]);nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;nz.inputs['Detail'].default_value=6;tc=n.new('ShaderNodeTexCoord');l.new(g.outputs['Position'],nz.inputs['Vector'])
    ad=n.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';l.new(nz.outputs[0],ad.inputs[0]);ad.inputs[1].default_value=.9;l.new(x.outputs[2],ad.inputs[2]);mr=n.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=od+.45;mr.inputs['From Max'].default_value=do+.45;mr.inputs['To Max'].default_value=moc;l.new(ad.outputs[0],mr.inputs[0])
    b=n.new('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.86,.88,.92,1);b.inputs['Roughness'].default_value=.6;w=n.new('ShaderNodeMixShader');l.new(mr.outputs[0],w.inputs[0]);l.new(s,w.inputs[1]);l.new(b.outputs[0],w.inputs[2])
    al=[y for y in n if y.type=='BSDF_PRINCIPLED' and y is not b and y.inputs['Alpha'].links]
    if al: l.new(al[0].inputs['Alpha'].links[0].from_socket,b.inputs['Alpha'])
    l.new(w.outputs[0],out.inputs['Surface']);megla(m)
def megla(m):
    n=m.node_tree.nodes;l=m.node_tree.links;out=[x for x in n if x.type=='OUTPUT_MATERIAL' and x.is_active_output][0];s=out.inputs['Surface'].links[0].from_socket
    c=n.new('ShaderNodeCameraData');r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=9;r.inputs['From Max'].default_value=62;r.inputs['To Max'].default_value=.86;r.interpolation_type='SMOOTHERSTEP';l.new(c.outputs['View Z Depth'],r.inputs[0]);e=n.new('ShaderNodeEmission');e.name='MEGLA';x=n.new('ShaderNodeMixShader')
    lp=n.new('ShaderNodeLightPath');k=n.new('ShaderNodeMath');k.operation='MULTIPLY';l.new(r.outputs[0],k.inputs[0]);l.new(lp.outputs['Is Camera Ray'],k.inputs[1])
    al=[y for y in n if y.type=='BSDF_PRINCIPLED' and y.inputs['Alpha'].links]
    if al: t=n.new('ShaderNodeBsdfTransparent');u=n.new('ShaderNodeMixShader');l.new(al[0].inputs['Alpha'].links[0].from_socket,u.inputs[0]);l.new(t.outputs[0],u.inputs[1]);l.new(e.outputs[0],u.inputs[2]);eo=u
    else: eo=e
    l.new(k.outputs[0],x.inputs[0]);l.new(s,x.inputs[1]);l.new(eo.outputs[0],x.inputs[2]);l.new(x.outputs[0],out.inputs['Surface'])
def uvozi(a,imena):
    with bpy.data.libraries.load(f'{O}ph/{a}/{a}.blend') as (x,y): y.objects=[i for i in x.objects if any(i==k or i.startswith(k) for k in imena)]
    return [o for o in y.objects if o]
def daj(o,loc,rot=(0,0,0),s=1,ime=None): d=o.copy();C.collection.objects.link(d);d.parent=None;d.location=loc;d.rotation_euler=Euler([math.radians(v) for v in rot]);d.scale=(s,)*3 if not hasattr(s,'__len__') else s;return d
def visina(x,y): i=int((x+9)/h);j=int((y+6.5)/h);i=min(max(i,0),X.shape[0]-1);j=min(max(j,0),X.shape[1]-1);k=np.where(f[i,j,:]<0)[0];return -1.2+h*(k.max() if len(k) else 0)
smr=uvozi('fir_tree_01',['fir_tree_01_a_LOD1','fir_tree_01_b_LOD1','fir_tree_01_c_LOD1','fir_tree_01_LOD1'])
print('smreke',[(o.name,[round(v,1) for v in o.dimensions],o.type,len(o.data.vertices) if o.data else 0) for o in smr])
for o in smr:
    for m in o.data.materials: zasnezi(m,.05,.55,.92)
sk=uvozi('rock_face_01',['rock_face_01'])+uvozi('boulder_01',['boulder_01_LOD0'])+uvozi('rock_moss_set_01',['rock_moss_set_01_rock0'])+uvozi('pine_roots',['pine_roots'])+uvozi('dead_tree_trunk_02',['dead_tree_trunk_02_LOD0'])
print('ostalo',[(o.name,[round(v,2) for v in o.dimensions]) for o in sk])
for o in sk:
    for m in o.data.materials: zasnezi(m,.35,.62,1)
S={o.name:o for o in sk}
import json
P=json.load(open(sys.argv[2]))
# ozadje: pobočje za robom terena
def zad(x,y): return -.05+.05*max(0,y-1)**1.35 if y<9 else .78+(y-9)*.05+.0012*(y-9)**2+1.1*math.sin(x*.09+.8)*min(1,(y-9)/12)
xs=np.linspace(-70,70,141);ys=np.concatenate([np.linspace(8.7,20,30),np.linspace(21,85,60)]);vv=[(x,y,zad(x,y)+.10*np.sin(x*.5+1)*(1-min(1,(y-8.7)/6))) for y in ys for x in xs];ff=[(j*141+i,j*141+i+1,(j+1)*141+i+1,(j+1)*141+i) for j in range(len(ys)-1) for i in range(140)]
for sx in(-1,1):
    b0=len(vv);xx=np.linspace(8.9,70,40)*sx;yy=np.linspace(-6.4,8.8,24);vv+=[(x,y,zad(x,y)+.10*np.sin(x*.5+1)) for y in yy for x in xx];ff+=[(b0+j*40+i,b0+j*40+i+1,b0+(j+1)*40+i+1,b0+(j+1)*40+i)[::sx] for j in range(23) for i in range(39)]
bm=bpy.data.meshes.new('zad');bm.from_pydata(vv,[],ff);bm.update();bm.shade_smooth();qz=q.copy();megla(qz);bm.materials.append(qz);C.collection.objects.link(bpy.data.objects.new('zad',bm))
sap=uvozi('fir_sapling_medium',['fir_sapling_medium_a_LOD1','fir_sapling_medium_b_LOD1','fir_sapling_medium_c_LOD1','fir_sapling_medium_d_LOD1'])
print('mlade',[(o.name,[round(v,2) for v in o.dimensions]) for o in sap])
for o in sap:
    for m in o.data.materials: zasnezi(m,.0,.5,.95)
r2=np.random.default_rng(11)
for k in range(P['gozd']):
    y=10+58*r2.random()**1.25;x=(r2.random()-.5)*(24+y*1.75)+1;daj(smr[k%len(smr)],(x,y,zad(x,y)-.25),(0,0,r2.random()*360),.36+.34*r2.random())
for i,x,y,sc,rr in P['mlade']: daj(sap[i%len(sap)],(x,y,(visina(x,y) if abs(x)<9 and y<9 else zad(x,y))-.06),(0,0,rr),sc)
for i,x,y,s,r in P['smreke']: daj(smr[i%len(smr)],(x,y,visina(x,y)-.1 if abs(x)<9 and y<9 else P.get('zz',1.0)+(y-9)*.13),(0,0,r),s)
for im,loc,rot,s in P['stvari']: daj(S[im],loc,rot,s)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
