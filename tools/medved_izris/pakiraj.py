"""pakiraj.py k izhod -- iz sličic (s_*, o_* z izrezi .json) in ozadij pok_* naredi slike in posnetke za /medved/.
Vsaka sličica posnetka ima zgoraj sončno, spodaj oblačno različico izreza IZ (isti kot v prizor.js); zunaj medvedovega izreza je ozadje."""
import sys,json,os,subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
K,O=sys.argv[1:3];X,Y,W,H=144,1072,1296,656;T=520
oz={s:Image.open(f'{K}/pok_{d}.png').convert('RGB') for s,d in(('s','sonce'),('o','oblak'))}
assert oz['s'].size==(1600,2000)
for s,ime in(('s','sonce'),('o','oblak')):
    oz[s].save(f'{O}/{ime}.webp',quality=84,method=6);oz[s].resize((1000,1250),Image.LANCZOS).save(f'{O}/{ime}-m.webp',quality=80,method=6)
def slicica(s,n):
    b=json.load(open(f'{K}/{s}_{n:03d}.json'));f=Image.open(f'{K}/{s}_{n:03d}.png').convert('RGB');z=oz[s].copy();h,w=f.height,f.width
    m=np.minimum.reduce(np.broadcast_arrays(np.arange(w)[None,:]+1,w-np.arange(w)[None,:],np.arange(h)[:,None]+1,h-np.arange(h)[:,None]))/18.
    m=np.clip(m,0,1);z.paste(f,(b[0],T+1200-b[3]),Image.fromarray((m*m*(3-2*m)*255).astype('uint8')));return z.crop((X,Y,X+W,Y+H))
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
