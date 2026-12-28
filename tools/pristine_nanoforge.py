"""Pristine Nanoforge: nanites run through the vanilla 80x80 icon's circuits."""
import numpy as np, os
from PIL import Image, ImageDraw
BUILD=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'build')
for d in ('frames','preview'): os.makedirs(os.path.join(BUILD,d),exist_ok=True)
N=96; K=4
src=np.asarray(Image.open('D:/Games/StarSector0985/starsector-core/graphics/icons/cargo/nanoforge_pristine.png').convert('RGBA')).astype(float); R,G,B,A=[src[...,i] for i in range(4)]
Y,X=np.mgrid[0:80,0:80].astype(float)
# where the painted circuits glow, and how far along the stream each pixel is (px from the top of the shaft)
glow=np.clip((np.minimum(G,R*1.6)-B-12)/60,0,1)*(A>200)
def box(x0,y0,x1,y1): return (X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)
s=np.full((80,80),np.nan); lane=np.zeros((80,80),int)
def put(m,val,l):
    m=m&np.isnan(s); s[m]=val[m]; lane[m]=l[m].astype(int)
put(box(22,20,35,66),Y-20,X)
put(box(35,44,57,52),28+X-34,Y+100)
for y0,y1 in((22,35),(44,54),(56,65),(65,77)): put(box(7,y0,35,y1),(y0+y1)/2-20+np.abs(24-X),Y+100)
put(box(12,16,52,21),np.abs(X-28)*.8-14,Y*0+300)
glow=np.where(np.isnan(s),0,glow); s=np.nan_to_num(s)
rng=np.random.default_rng(3); off=rng.random(400); spd=rng.integers(4,7,400)
bump=lambda p,w: np.exp(-(((p+.5)%1-.5)/w)**2)
smooth=lambda a,b,t: (lambda u:u*u*(3-2*u))(np.clip((t-a)/(b-a),0,1))
LIGHTS=[(46,60),(46,56),(46,40),(46,36),(46,29),(46,25)]
out=[]
for f in range(N):
    T=f/N; o=src.copy()
    # stream: slow broad waves, with fine grains of nanites in every painted thread
    wave=bump(s/26-4*T,.2); grain=bump(s/13-spd[lane]*T+off[lane],.16)
    k=.60+.62*wave+.42*grain
    col=src[...,:3]*k[...,None]; hot=np.clip(k-1.05,0,1)
    col+=np.array([150,165,95.])*(hot*glow)[...,None]
    o[...,:3]=o[...,:3]*(1-glow[...,None])+np.clip(col,0,255)*glow[...,None]
    build=np.clip((T-.03)/.62,0,1)
    # status lights on the armour fill up, then go dark
    for n,(lx,ly) in enumerate(LIGHTS):
        lit=smooth(n/6,(n+.6)/6,build)*(1-smooth(.80,.90,T)); m=box(lx,ly,lx+3,ly+2)
        base=src[...,:3][m]; lum=base.mean(1,keepdims=True)/255
        o[...,:3][m]=np.clip(base*(.42*(1-lit))+lit*(lum*np.array([215,255,150])+np.array([25,40,0])),0,255)
    same=np.abs(o-src).max(-1,keepdims=True)<1; o=np.where(same,src,o); out.append(np.clip(o+.5,0,255).astype('uint8'))
def big(o,k=6):
    bg=Image.new('RGBA',(80,80),(8,24,34,255)); bg.alpha_composite(Image.fromarray(o)); return bg.resize((80*k,80*k),0).convert('RGB')
sheet=Image.new('RGB',(1920,960)); sheet.paste(big(src.astype('uint8')),(0,0))
for n,f in enumerate((8,18,30,44,64,75,83)): sheet.paste(big(out[f]),(480*((n+1)%4),480*((n+1)//4)))
sheet.save(BUILD+'/preview/pristine_nanoforge.png'); np.save(BUILD+'/frames/pristine_nanoforge.npy',np.stack(out))
d=[np.abs(out[(q+1)%N].astype(int)-out[q]).mean() for q in range(N)]; print('step mean',round(np.mean(d),2),'max',round(max(d),2),'loop',round(d[-1],2))
