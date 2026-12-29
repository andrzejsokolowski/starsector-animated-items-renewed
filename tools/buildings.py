"""Paints the animation frames of colony building pictures over the game's own 190x95 pictures.

    python tools/buildings.py [building ids...]     sheets go to graphics/animated_items_renewed/buildings/<id>.png,
                                                    a preview to build/preview/<id>.png

Same rule as animate.py: move what the picture already shows, add no new objects. Every loop is seamless.
Sheet: 10 x 10 cells, frame 0 top left, the last cell holds the game's own picture.
"""
import os, sys
import numpy as np
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PICTURES='D:/Games/StarSector0985/starsector-core/graphics/icons/industry/'
W,H,N=190,95,96; TAU=2*np.pi
Y,X=np.mgrid[0:H,0:W].astype(float)
def smooth(a,b,v): v=np.clip((v-a)/(b-a),0,1); return v*v*(3-2*v)
def load(n): return np.asarray(Image.open(PICTURES+n+'.png').convert('RGB')).astype(float)
def noise(seed,scale,vx=0.,vy=0.,comps=10,churn=1):
    """Looping noise (about -1..1) that drifts by (vx,vy) px a loop and changes shape on the way."""
    r=np.random.default_rng(seed); an=r.uniform(0,TAU,comps); k=TAU/(scale*r.uniform(.7,1.5,comps)); kx,ky=k*np.cos(an),k*np.sin(an)
    n=np.round((kx*vx+ky*vy)/TAU)+r.integers(-churn,churn+1,comps); ph=r.uniform(0,TAU,comps)
    return lambda T:sum(np.sin(kx[i]*X+ky[i]*Y-TAU*n[i]*T+ph[i]) for i in range(comps))/np.sqrt(comps)*1.1
def stream(seed,length,waves):
    """Looping noise along a line: moves `length` px a loop without changing shape."""
    r=np.random.default_rng(seed); ph=r.uniform(0,TAU,len(waves)); am=r.uniform(.6,1,len(waves)); am/=np.sqrt((am**2).sum()/2)
    return lambda s,T:sum(am[i]*np.sin(TAU*k*(s/length-T)+ph[i]) for i,k in enumerate(waves))/1.6
def along(pts):
    """Distance from a line of points, and how far along it each pixel is."""
    best=np.full((H,W),1e9); pos=np.zeros((H,W)); done=0.
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
        dx,dy=x1-x0,y1-y0; l=np.hypot(dx,dy); t=np.clip(((X-x0)*dx+(Y-y0)*dy)/l/l,0,1); d=np.hypot(X-x0-t*dx,Y-y0-t*dy)
        pos=np.where(d<best,done+t*l,pos); best=np.minimum(best,d); done+=l
    return best,pos
def sample(a,x,y):
    x=np.clip(x,0,W-1.001); y=np.clip(y,0,H-1.001); i=x.astype(int); j=y.astype(int); f=(x-i)[...,None]; g=(y-j)[...,None]
    return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
def heat(o,m,k):
    """Hotter (k>0) goes towards yellow, cooler (k<0) towards deep orange, as the painted metal does."""
    k=k*m; o[...,0]*=1+.18*k; o[...,1]*=1+.62*k; o[...,2]*=1+.35*k; o[...,2]+=60*np.clip(k-.25,0,1)

def refining():
    s=load('refining'); R,G,B=s[...,0],s[...,1],s[...,2]
    molten=smooth(120,190,G)*smooth(60,130,R-B); hot=smooth(150,220,R)*smooth(70,140,R-B)
    # Furnaces, small to large: the pool's middle and half size, how long a bubble's radius gets.
    P=[(31.5,55,9.5,4.8,1.1),(70,60,12.5,6.2,1.5),(133,68,18,8.5,2.1)]
    pool=[(1-smooth(.75,1.15,np.hypot((X-x)/w,(Y-y)/h)))*molten for x,y,w,h,_ in P]; pools=np.clip(sum(pool),0,1)
    glow=[np.exp(-(((X-x+w*.35)/(w*1.5))**2+((Y-y+h*.5)/(h*2.1))**2))*smooth(70,150,R)*smooth(50,110,R-B)*(1-molten) for x,y,w,h,_ in P]
    # The glowing gutters: down into each furnace, and out of it over the floor.
    IN=[[(60,27),(40,52)],[(112,15),(82,58)],[(184,15),(146,72)]]; OUT=[[(26,61),(13,74),(5,95)],[(61,68),(34,80),(18,95)],[(121,80),(54,90),(44,96)]]
    lines=[]
    for i,(p,q) in enumerate(zip(IN,OUT)):
        for pts,wide,L in ((p,(2.6,3.4,4.6)[i],(44,60,80)[i]),(q,(1.8,2.2,2.6)[i],(34,48,70)[i])):
            d,a=along(pts); lines.append(((1-smooth(wide*.7,wide*1.3,d))*hot*(1-pools),a,stream(20+len(lines),L,(3,4,5,7))))
    big=[noise(3+i,7+3*i,0,-3) for i in range(3)]; fine=noise(11,4.5,0,-5,churn=2); wx=noise(12,9,churn=2); wy=noise(13,9,churn=2); breath=[noise(30+i,400,churn=1,comps=4) for i in range(3)]
    r=np.random.default_rng(8); bubbles=[]
    for i,(x,y,w,h,size) in enumerate(P):
        for j in range((5,8,12)[i]):
            a=r.uniform(0,TAU); q=np.sqrt(r.uniform(0,.55)); bubbles.append((x+q*w*np.cos(a),y+1+q*h*np.sin(a),size*r.uniform(.7,1.1),r.uniform(),r.uniform(.12,.2),i))
    def f(T):
        o=s.copy(); q=sample(s,X-1.1*wx(T),Y-.8*wy(T)); o=o*(1-pools[...,None])+q*pools[...,None]
        for i in range(3):
            heat(o,pool[i],.34*big[i](T)+.16*fine(T)); o*=(1+.13*glow[i]*breath[i](T))[...,None]
        for m,a,st in lines: heat(o,m,.62*st(a,T))
        for x,y,size,t0,life,i in bubbles:
            u=((T-t0)%1)/life
            if u>=1: continue
            rad=size*(.35+.75*np.sqrt(u)); fade=smooth(0,.25,u)*(1-smooth(.86,1,u)); d=np.hypot(X-x,(Y-y+.8*u)/.8)
            dome=(1-smooth(rad-.5,rad+.5,d))*fade*pool[i]; rim=np.exp(-((d-rad-.35)/.55)**2)*fade*pool[i]
            o=o*(1-.45*rim[...,None])+np.array([150,30,0])*(.45*rim)[...,None]; o+=np.array([14,40,70])*dome[...,None]
        return o
    return s,f

BUILDINGS=dict(refining=refining)
if __name__=='__main__':
    for n in ('buildings',): os.makedirs(f'{ROOT}/graphics/animated_items_renewed/{n}',exist_ok=True)
    os.makedirs(f'{ROOT}/build/preview',exist_ok=True)
    for name in sys.argv[1:] or BUILDINGS:
        s,f=BUILDINGS[name](); a=np.stack([np.clip(f(i/N),0,255).round() for i in range(N)]).astype('uint8')
        sheet=np.zeros((10*H,10*W,3),'uint8')
        for i,c in enumerate(a): sheet[i//10*H:i//10*H+H,i%10*W:i%10*W+W]=c
        sheet[-H:,-W:]=s.astype('uint8'); p=f'{ROOT}/graphics/animated_items_renewed/buildings/{name}.png'; Image.fromarray(sheet).save(p,optimize=True)
        d=np.abs(np.diff(np.concatenate([a,a[:1]]).astype(int),axis=0)).mean((1,2,3))
        print(name,N,os.path.getsize(p)//1024,'KB, change a frame',d.mean().round(2),'most',d.max().round(2),'at the loop',d[-1].round(2))
        v=Image.new('RGB',(2*W*4,3*H*4))
        for i in range(6): v.paste(Image.fromarray(a[i*5]).resize((W*4,H*4),0),(i%2*W*4,i//2*H*4))
        v.save(f'{ROOT}/build/preview/{name}.png')
