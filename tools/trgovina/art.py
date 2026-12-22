import sys,json,math,numpy as np
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
import build_meteorec_cover as B
A=B.load(sys.argv[1])
def smooth(z,w=5,wrap=False):
    return np.convolve(np.pad(z,w//2,'wrap' if wrap else 'edge'),np.ones(w)/w,'valid')
def persp(W,step,horizon,H,F,VE,back,d0,ratio,ymax):
    out=[];xs=np.arange(-20,W+21,step);d=d0
    while d<42000:
        s=(xs-W/2)*d/F;g=d-back
        z=smooth(B.sample(A,g*B.FWD[0]+s*B.RIGHT[0],g*B.FWD[1]+s*B.RIGHT[1]))
        y=horizon+F*(H-(z-366)*VE)/d
        out.append({'d':round(d),'y':y.round(1).tolist(),'z':z.round().tolist()});d*=ratio
    return {'W':W,'x0':-20,'step':step,'lines':out,'sy':horizon+F*H/back}
def pano(W,step,Hc,VE,k,horizon,ratio):
    xs=np.arange(0,W+step,step);th=xs/W*2*np.pi+math.radians(120);out=[];d=1500.
    while d<34000:
        z=B.sample(A,d*np.sin(th),d*np.cos(th));z=np.append(smooth(z[:-1],5,True),0);z[-1]=z[0]
        y=horizon+k*np.arctan((Hc-(z-366)*VE)/d)
        out.append({'d':round(d),'y':y.round(1).tolist(),'z':z.round().tolist()});d*=ratio
    return {'W':W,'x0':0,'step':step,'lines':out}
json.dump({'poster':persp(1000,2,560,2500,1750,1.7,9000,5600,1.0175,1400),
 'pano':pano(2400,2.5,1250,1.6,760,330,1.045)},open('art.json','w'))
p=json.load(open('art.json'))
for k,v in p.items():print(k,len(v['lines']),min(min(l['y']) for l in v['lines']),max(max(l['y']) for l in v['lines']),v.get('sy'))
