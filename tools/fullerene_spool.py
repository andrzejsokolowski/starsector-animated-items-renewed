"""Fullerene Spool, winding: the vanilla 80x80 icon with a turning drum, hub and a thread being reeled in."""
import numpy as np, os
from PIL import Image, ImageDraw
BUILD=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'build')
for d in ('frames','preview'): os.makedirs(os.path.join(BUILD,d),exist_ok=True)
N=144; K=4; TURNS=2
src=np.asarray(Image.open('D:/Games/StarSector0985/starsector-core/graphics/icons/cargo/fullerene_spool.png').convert('RGBA')).astype(float)
def mask(poly,k=K):
    m=Image.new('L',(80*k,80*k)); ImageDraw.Draw(m).polygon([(x*k,y*k) for x,y in poly],fill=255); return np.asarray(m)/255.
DRUM=[(33,15),(36,14.5),(39,14),(44,14.5),(47,15.5),(48,17),(51,19),(53,18.5),(56,18),(59,20),(62,22),(65,26),(66,30),(66,35),(65,38),(64,41),(61,47),(59,50),(57,55),(55,51),(53,48),(51,44),(49,43),(47,42),(45,41),(44,40),(41,40),(40,41),(39,40),(38,39),(36,37),(31,36),(30,34),(28,33),(27,32),(26,31),(25,30),(22,30),(24,27),(28,20.5)]
HUB=[[(23,37),(25,38),(30,39.5),(33,42),(36,44.5),(38,45),(35,47.5),(34,50),(34,56),(28,53),(22,50),(21,49),(21,41)],
     [(41,46),(44,46),(49,50),(53,53),(53,57),(50,60),(46,62),(41,60),(37.5,58),(37,50),(39,48)],
     [(12,37),(20,37),(19,40),(18,42),(18,48),(12,45),(12,40)]]
dm=mask(DRUM); hm=np.clip(sum(mask(h) for h in HUB),0,1)
yy,xx=np.mgrid[0:80*K,0:80*K]; X=(xx+.5)/K; Y=(yy+.5)/K
p=np.array([.868,.496]); a=np.array([.496,-.868])
C0=np.array([38.5,43.]); C1=np.array([50.5,22.]); L=24.2; M=7.
def cyl(R0,R1,m):
    v=np.full(X.shape,.5)
    for _ in range(4):
        cx=C0[0]+(C1[0]-C0[0])*v; cy=C0[1]+(C1[1]-C0[1])*v; R=R0+(R1-R0)*v
        c=np.clip(((X-cx)*p[0]+(Y-cy)*p[1])/R,-1,1); th=np.arccos(c)
        t=(X-C0[0])*a[0]+(Y-C0[1])*a[1]; v=np.clip((t-m*np.sin(th))/L,-2,2)
    return th,v
th,v=cyl(21.8,20.6,M); hth,hv=cyl(23.,20.6,M)
# painted light kept; painted thread noise smoothed out along the axis
def samp(img,x,y):
    x=np.clip(x-.5,0,78.99); y=np.clip(y-.5,0,78.99); i=x.astype(int); j=y.astype(int); f=(x-i)[...,None]; g=(y-j)[...,None]
    return (img[j,i]*(1-f)+img[j,i+1]*f)*(1-g)+(img[j+1,i]*(1-f)+img[j+1,i+1]*f)*g
pm=np.asarray(Image.fromarray((dm*255).astype('uint8')).resize((80,80),Image.BOX))/255.
pmx=(pm>.95).astype(float)[...,None]
acc=np.zeros(X.shape+(3,)); w=np.zeros(X.shape+(1,))
for d in np.linspace(-4,4,9):
    m_=samp(pmx,X+a[0]*d,Y+a[1]*d); acc+=samp(src[...,:3]*pmx,X+a[0]*d,Y+a[1]*d); w+=m_
base=acc/np.maximum(w,.05); up=np.repeat(np.repeat(src,K,0),K,1)
base=np.where(w>.05,base,up[...,:3])
rng=np.random.default_rng(7); NC=9
nA=rng.random(16*10)**1.6; nB=rng.random(16*24)
def noise(tab,turns):   # along the thread's own length, in turns
    n=len(tab); f=(turns*(n//16))%n; i=f.astype(int)%n; g=f-np.floor(f); g=g*g*(3-2*g)
    return tab[i]*(1-g)+tab[(i+1)%n]*g
light=np.exp(-((th-2.25)/.32)**2)*1.0+np.exp(-((th-.62)/.4)**2)*.75+.28   # where the painted highlights sit
out=[]
def seg_dist(P,Q):
    d=Q-P; t=np.clip(((X-P[0])*d[0]+(Y-P[1])*d[1])/(d@d),0,1); return np.hypot(X-P[0]-t*d[0],Y-P[1]-t*d[1])
def bez(P,Q,B,n=14):
    ts=np.linspace(0,1,n); pts=[(1-t)**2*P+2*t*(1-t)*B+t*t*Q for t in ts]; return np.min([seg_dist(pts[i],pts[i+1]) for i in range(n-1)],axis=0)
STR=[(58,55),(62,55),(66,59.2),(64,60),(64,63),(61,62),(57,60),(57,57)]; sm=mask(STR)
for f in range(N):
    T=f/N; ang=2*np.pi*TURNS*T
    img=up.copy()
    # drum: coils of a helix, each with its own bright and dull stretches that travel round with the drum
    ph=((th-ang)/(2*np.pi))%1; h=v*NC+ph+3
    coil=np.floor(h); fr=h-coil; prof=np.sin(np.pi*fr)**.8
    n1=noise(nA,ph-coil+16); n2=noise(nB,ph-coil+16)
    pat=prof*(.35+.9*n1+.35*n2)
    col=base*(.42+.95*pat)[...,None]+np.array([26,58,190.])*(pat*light*.62)[...,None]
    # the thread being laid: moves up and down the drum, the last turns stay bright for a moment
    vc=.44-.42*np.cos(2*np.pi*T); dv=.42*2*np.pi*np.sin(2*np.pi*T)
    d=(v-(vc-dv*(th/(2*np.pi))/N*N/TURNS*.5))*L
    fresh=np.exp(-(d/.75)**2)*(.45+.55*light)
    col+=np.array([120,190,255.])*fresh[...,None]*.95
    img[...,:3]=img[...,:3]*(1-dm[...,None])+np.clip(col,0,255)*dm[...,None]
    # hub: steel lugs going round behind the cage
    q=((hth-ang)/(2*np.pi)*8)%1; lug=np.clip((.5-np.abs(q-.5)-.27)*14,0,1)
    edge=np.exp(-((q-.29)/.05)**2)
    hl=.30+.75*np.exp(-((hth-2.1)/.45)**2)+.55*np.exp(-((hth-.8)/.5)**2)
    steel=np.array([150,158,176.])*(hl*lug)[...,None]+np.array([210,220,240.])*(edge*hl*.7)[...,None]
    hc=img[...,:3]*(.62+.25*lug)[...,None]+steel*.62
    img[...,:3]=img[...,:3]*(1-hm[...,None])+np.clip(hc,0,255)*hm[...,None]
    # loose end: old strand out, new strand from the bundle to where the thread is being laid
    img[...,3]*=1-sm
    Q=np.array([57.6,54.])+(np.array([66.6,31.])-np.array([57.6,54.]))*vc; P=np.array([66.,62.5])
    sag=np.array([1.2+1.0*np.sin(4*np.pi*T),.6]); D=bez(P,Q,(P+Q)/2+sag)
    for wd,c,al in ((1.35,(22,18,52),.8),(.62,(165,190,255),1.)):
        k=np.clip((wd-D)*3,0,1)*al; A=img[...,3]/255; Ao=k+A*(1-k)
        img[...,:3]=(np.array(c,float)*k[...,None]+img[...,:3]*(A*(1-k))[...,None])/np.maximum(Ao,1e-6)[...,None]; img[...,3]=Ao*255
    glint=np.exp(-((X-Q[0])**2+(Y-Q[1])**2)/1.6); img[...,:3]=np.clip(img[...,:3]+np.array([150,190,255.])*glint[...,None],0,255)
    # down to 80x80 (premultiplied); untouched pixels stay exactly vanilla
    A=img[...,3:]/255; pr=np.concatenate([img[...,:3]*A,A],-1).reshape(80,K,80,K,4).mean((1,3))
    o=np.concatenate([pr[...,:3]/np.maximum(pr[...,3:],1e-6),pr[...,3:]*255],-1); sp=np.concatenate([src[...,:3]*src[...,3:]/255,src[...,3:]],-1); op=np.concatenate([o[...,:3]*o[...,3:]/255,o[...,3:]],-1)
    o=np.where(np.abs(op-sp).max(-1,keepdims=True)<1.,src,o); out.append(np.clip(o+.5*(o!=src),0,255).astype('uint8'))
def big(o,k=6):
    bg=Image.new('RGBA',(80,80),(8,24,34,255)); bg.alpha_composite(Image.fromarray(o)); return bg.resize((80*k,80*k),0).convert('RGB')
sheet=Image.new('RGB',(480*4,480*2)); 
sheet.paste(big(src.astype('uint8')),(0,0))
for i,f in enumerate((0,3,6,18,30,42,60)): sheet.paste(big(out[f]),(480*((i+1)%4),480*((i+1)//4)))
sheet.save(BUILD+'/preview/fullerene_spool.png'); np.save(BUILD+'/frames/fullerene_spool.npy',np.stack(out))
vis=np.zeros((80,80),bool)
for o in out: vis|=np.any(o!=src.astype('uint8'),-1)
print('pixels that ever change',vis.sum(),'loop jump',np.abs(out[-1].astype(int)-out[0]).mean(),'steps',*(round(np.abs(out[i+1].astype(int)-out[i]).mean(),2) for i in (0,1,70,141,142)))
