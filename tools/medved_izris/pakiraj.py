"""pakiraj.py k izhod -- iz sličic (s_*, o_* z izrezi .json) in ozadij pok_* naredi slike in posnetke za /medved/.
Vsaka sličica posnetka ima zgoraj sončno, spodaj oblačno različico izreza IZ (isti kot v prizor.js); zunaj medvedovega izreza je ozadje."""
import sys,json,os,subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageFilter
K,O=sys.argv[1:3];X,Y,W,H=96,1072,1424,656;T=520
oz={s:Image.open(f'{K}/pok_{d}.png').convert('RGB') for s,d in(('s','sonce'),('o','oblak'))}
assert oz['s'].size==(1600,2000)
def zgladi(im):
    """Stik bližnjega in oddaljenega snega desno za brlogom je tanka svetla črta: premosti jo z vrednostma nad njo in pod njo."""
    a=np.asarray(im).astype('f4').copy();rng=np.random.default_rng(2)
    for x in range(828,1222):
        y=int(round(np.interp(x,[835,1000,1100,1212],[1059.5,1060.5,1063,1067.5])));A,B=y-8,y+8;t=np.linspace(0,1,B-A+1)[:,None]
        z=a[A-3:A+1,x].mean(0)*(1-t)+a[B:B+4,x].mean(0)*t+rng.normal(0,.8,(B-A+1,1));w=min(1,(x-827)/8,(1222-x)/8);a[A:B+1,x]=a[A:B+1,x]*(1-w)+z*w
    return Image.fromarray(a.clip(0,255).astype('uint8'))
oz={s:zgladi(i) for s,i in oz.items()}
for s,ime in(('s','sonce'),('o','oblak')):
    oz[s].save(f'{O}/{ime}.webp',quality=84,method=6);oz[s].resize((1000,1250),Image.LANCZOS).save(f'{O}/{ime}-m.webp',quality=80,method=6)
def slicica(s,n):
    b=json.load(open(f'{K}/{s}_{n:03d}.json'));f=Image.open(f'{K}/{s}_{n:03d}.png').convert('RGB');z=oz[s].copy();h,w=f.height,f.width
    r=np.minimum.reduce(np.broadcast_arrays(np.arange(w)[None,:]+1,w-np.arange(w)[None,:],np.arange(h)[:,None]+1,h-np.arange(h)[:,None])).astype('f4')
    X0,Y0=b[0],T+1200-b[3];o=np.asarray(z.crop((X0,Y0,X0+w,Y0+h))).astype('f4');d=np.abs(np.asarray(f).astype('f4')-o).max(2)      # razlika do ozadja: medved in senca velika, zastrt sneg majhna
    v=np.asarray(Image.fromarray((np.clip((d-14)/14,0,1)*255).astype('uint8')).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5))).astype('f4')/255
    g=lambda q:(lambda u:u*u*(3-2*u))(np.clip(q,0,1));m=g(r/18)*v+g(r/110)*(1-v);z.paste(f,(X0,Y0),Image.fromarray((m*255).astype('uint8')));return z.crop((X,Y,X+W,Y+H))
def par(n):
    c=Image.new('RGB',(W,2*H));c.paste(slicica('s',n),(0,0));c.paste(slicica('o',n),(0,H));return c
D=os.path.join(K,'par');os.makedirs(D,exist_ok=True)
imam=[n for n in range(160) if all(os.path.exists(f'{K}/{s}_{n:03d}.png') for s in 'so')];print('sličic',len(imam))
def shrani(n):
    f=f'{D}/{n:03d}.png'
    if not os.path.exists(f): par(n).save(f,compress_level=1)
with ThreadPoolExecutor(4) as e: list(e.map(shrani,imam))
par(120).save(f'{O}/medo.webp',quality=84,method=6)
def film(ime,L,fps,sirina,crf):
    t=open(f'{D}/{ime}.txt','w');[t.write(f"file '{n:03d}.png'\nduration {1/fps}\n") for n in L];t.close()
    subprocess.run(['ffmpeg','-v','error','-y','-r',str(fps),'-f','concat','-safe','0','-i',f'{D}/{ime}.txt','-r',str(fps),'-frames:v',str(len(L)),'-vf',f'scale={sirina}:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf',str(crf),'-g','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',f'{O}/{ime}.mp4'],check=True)
E1=[n for n in range(0,96) if n in set(imam)];M=[n for n in range(96,160,2) if n in set(imam)]
film('izhod',E1,len(E1)/4,W,24);film('mir',M,len(M)/2,W,23);film('umik',E1[::-1],len(E1)/4,W,24)
