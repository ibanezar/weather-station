import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as G,zoom
N=900
def bez(p,n=30):
    t=np.linspace(0,1,n)[:,None];p=np.array(p,float)
    return ((1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]).tolist()
def poly(half):  # half: desna stran od vrha do dna; zrcali
    return half+[[1-x,y] for x,y in half[::-1]]
def mask(polys,S=4):
    im=Image.new('L',(N*S//2,)*2);d=ImageDraw.Draw(im);k=N*S//2
    for p,v in polys:d.polygon([(x*k,y*k) for x,y in p],fill=v)
    return np.asarray(im.resize((N,N),Image.LANCZOS)).astype(float)/255
tee=(bez([(.5,.155),(.56,.155),(.6,.13),(.615,.085)])+bez([(.615,.085),(.68,.1),(.74,.12),(.785,.15)])+bez([(.785,.15),(.84,.21),(.90,.32),(.945,.415)])
 +bez([(.945,.415),(.90,.45),(.85,.47),(.80,.485)])+bez([(.80,.485),(.78,.44),(.765,.41),(.75,.385)])+bez([(.75,.385),(.742,.55),(.748,.75),(.757,.935)])+bez([(.757,.935),(.68,.953),(.58,.957),(.5,.957)]))
rng=np.random.default_rng(4)
def noise(sx,sy,ang=0,seed=0):
    r=np.random.default_rng(seed);a=r.normal(size=(N*2,N*2));a=G(a,(sy,sx))
    if ang:
        im=Image.fromarray((a/a.std()).astype('f4'));a=np.asarray(im.rotate(ang,Image.BICUBIC))
    a=a[N//2:N//2+N,N//2:N//2+N];return a/a.std()
Y,X=np.mgrid[0:N,0:N]/N
def folds(seed,amp):
    f=0
    for i,(sx,sy,an,w) in enumerate([(13,90,14,1),(13,90,-16,1),(9,60,40,.55),(9,60,-42,.55),(40,40,0,1.1),(6,34,65,.25)]):
        n=noise(sx,sy,an,seed+i);f=f+w*np.where(i<4,np.exp(-(n*1.6)**2)*G(np.abs(noise(60,60,0,seed+20+i)),3),n*.45)
    return f*amp
def make(name,hp,seed,amp,seams,extra=None):
    m=mask(hp);d=edt(m>.5)/N
    h=.03*(1-np.exp(-d/.016))+folds(seed,amp)*(1-np.exp(-d/.03))
    # manj gub na prsih, da potisk ostane čitljiv
    pr=np.exp(-(((X-.5)/.2)**4+((Y-{'tee':.5,'hoodie':.46}.get(name,.62))/({'hoodie':.15}.get(name,.24)))**4)); h=h*(1-pr)+G(h,14)*pr*.75+h*pr*.25
    for s in seams(X,Y): h-=.0035*np.exp(-(s/.0022)**2)
    if extra is not None: h=extra(h,d)
    h=G(h,1.3);h[m<.5]=0
    h.astype('<f4').tofile(name+'.h');Image.fromarray((m*255).astype('u1')).save(name+'-m.png')
def dist(p):
    im=Image.new('L',(N,N),255);ImageDraw.Draw(im).line([(x*N,y*N) for x,y in p],fill=0,width=1);return edt(np.asarray(im)>0)/N
def ts(X,Y):
    r=bez([(.785,.15),(.755,.22),(.742,.31),(.75,.385)]);col=bez([(.5,.18),(.575,.18),(.618,.15),(.637,.093)]);hem=[(.24,.915),(.35,.934),(.5,.938),(.65,.934),(.76,.915)];cuf=[(.78,.465),(.93,.392)]
    mir=lambda q:[(1-a,b) for a,b in q]
    return [dist(q) for q in (r,mir(r),col,mir(col),hem,cuf,mir(cuf))]
make('tee',[(poly(tee),255)],10,.0024,ts)
bag=[(.18,.30)]+[(.82,.30)]+bez([(.82,.30),(.828,.5),(.826,.75),(.82,.95)])+bez([(.82,.95),(.6,.958),(.4,.958),(.18,.95)])+bez([(.18,.95),(.174,.75),(.172,.5),(.18,.30)])
def arc(w):return [(.5+(.17+w)*np.cos(t),.31-(.25+w)*np.sin(t)) for t in np.linspace(0,np.pi,60)]
make('tote',[(arc(.016),255),(arc(-.016),0),(bag,255)],40,.0021,lambda X,Y:[np.where((X>.17)&(X<.83),np.abs(Y-.335),1)])

# hoodie: trup z rokavi in kapuco, ena sama ploskev
mir=lambda q:[(1-a,b) for a,b in q]
hd=(bez([(.5,.03),(.585,.03),(.655,.07),(.662,.15)])+bez([(.662,.15),(.664,.19),(.65,.215),(.632,.235)])+bez([(.632,.235),(.69,.25),(.735,.265),(.765,.30)])
 +bez([(.765,.30),(.82,.42),(.865,.62),(.893,.835)])+[(.893,.835),(.805,.852)]+bez([(.805,.852),(.785,.70),(.76,.57),(.735,.47)])+bez([(.735,.47),(.742,.62),(.745,.78),(.738,.955)])+bez([(.738,.955),(.66,.965),(.58,.967),(.5,.967)]))
odp=bez([(.5,.068),(.565,.068),(.60,.11),(.592,.16)])+bez([(.592,.16),(.58,.215),(.54,.25),(.5,.285)])
def area(p):
    im=Image.new('L',(N,N),0);ImageDraw.Draw(im).polygon([(x*N,y*N) for x,y in p],fill=255);return np.asarray(im)>0
O=area(poly(odp));zep=[(.40,.635),(.60,.635),(.662,.745),(.662,.893),(.338,.893),(.338,.745)];ZP=area(zep)
def hx(h,d):
    r=edt(~O)/N;h=h+.007*np.exp(-((r-.014)/.013)**2)*(~O)          # rob kapuce
    h=np.where(O,h*.25-.004*(1-np.exp(-edt(O)/N/.02)),h)               # odprtina
    h=h+.0045*G(ZP.astype(float),2)                                    # žep
    rib=.0011*np.sin(X*2*np.pi*95);h=h+rib*(Y>.915)*(X>.25)*(X<.75)
    c=(Y>.775)*((X>.79)|(X<.21));u=np.where(X>.5,X,1-X);return h+c*.0011*np.sin((u-.145*(Y-.8))*2*np.pi*95)
def hs(X,Y):
    r=bez([(.765,.30),(.735,.35),(.728,.41),(.735,.47)]);nk=bez([(.5,.292),(.56,.27),(.61,.25),(.635,.232)]);cu=[(.79,.785),(.886,.768)]
    L=[r,mir(r),nk,mir(nk),cu,mir(cu),[(.25,.915),(.5,.922),(.75,.915)],zep+zep[:1]]
    e=edt(O)/N+edt(~O)/N;return [dist(q) for q in L]+[np.where(O,1,np.abs(e-.028))]
make('hoodie',[(poly(hd),255)],77,.0026,hs,hx)
im=Image.new('L',(N,N),0);im.paste(Image.fromarray((np.clip(G(O.astype(float),1.2),0,1)*255).astype('u1')));im.save('hoodie-o.png')
