"""Paints the animation frames of colony building pictures over the game's own 190x95 pictures.

    python tools/buildings.py [building ids...]     sheets go to graphics/animated_items_renewed/buildings/<id>.png,
                                                    a preview to build/preview/<id>.png

Same rule as animate.py: move what the picture already shows, add no new objects. Every loop is seamless.
Sheet: ten cells a row, at least ten rows, frame 0 top left, the last cell holds the game's own picture.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PICTURES='D:/Games/StarSector0985/starsector-core/graphics/icons/industry/'
W,H,N=190,95,96; TAU=2*np.pi
Y,X=np.mgrid[0:H,0:W].astype(float)
def smooth(a,b,v): v=np.clip((v-a)/(b-a),0,1); return v*v*(3-2*v)
def load(n):
    """The game's picture; everything after it paints in its size (190x95, a few are 256x128)."""
    global W,H,X,Y
    a=np.asarray(Image.open(PICTURES+n+'.png').convert('RGB')).astype(float); H,W=a.shape[:2]; Y,X=np.mgrid[0:H,0:W].astype(float); return a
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
def bend(pts,soft=6.):
    """Like along(), for a curve: signed distance and position change smoothly everywhere, also inside a bend."""
    p=np.array(pts,float); k=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; t=np.linspace(0,k[-1],80); c=np.stack([np.interp(t,k,p[:,i]) for i in (0,1)],-1)
    for _ in range(60): c[1:-1]=(c[:-2]+2*c[1:-1]+c[2:])/4
    g=np.gradient(c,axis=0); g/=np.hypot(*g.T)[:,None]; q=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    dx=X[...,None]-c[:,0]; dy=Y[...,None]-c[:,1]; d2=dx*dx+dy*dy; w=np.exp(-(d2-d2.min(-1,keepdims=True))/(2*soft*soft)); w/=w.sum(-1,keepdims=True)
    tx,ty=(w*g[:,0]).sum(-1),(w*g[:,1]).sum(-1); n=np.hypot(tx,ty); side=(w*(dx*-g[:,1]+dy*g[:,0])).sum(-1); return side,(w*q).sum(-1),tx/n,ty/n
def sample(a,x,y):
    x=np.clip(x,0,W-1.001); y=np.clip(y,0,H-1.001); i=x.astype(int); j=y.astype(int); f=(x-i)[...,None]; g=(y-j)[...,None]
    return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
def local(a,n,q):
    """The q-th percentile of the n x n pixels around each pixel."""
    p=np.pad(a,n//2,mode='edge'); v=np.lib.stride_tricks.sliding_window_view(p,(n,n)); return np.percentile(v.reshape(H,W,-1),q,axis=-1)
def blur(a,r):
    n=int(3*r)+1; k=np.exp(-.5*(np.arange(-n,n+1)/r)**2); k/=k.sum(); p=np.pad(a,n,mode='edge')
    p=np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),0,p); return np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),1,p)
def dots(o,pts,col,mask=1.):
    """Small soft dots: (x, y, strength, size)."""
    for x,y,b,size in pts:
        x0,y0=int(x),int(y); Q=(slice(max(y0-3,0),max(y0+4,0)),slice(max(x0-3,0),max(x0+4,0)))
        m=np.exp(-((X[Q]+.5-x)**2+(Y[Q]+.5-y)**2)/(2*size*size))*b; m=(m*(mask if np.isscalar(mask) else mask[Q]))[...,None]; o[Q]=o[Q]*(1-m)+np.asarray(col,float)*m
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

def aquaculture():
    s=load('aquaculture'); lum=s.mean(-1)
    # Painted bubbles, taken out of the water so that they can rise: the bright cloud and the three faint strings.
    strings=[[(118,29),(114.5,22),(117,15),(121,8),(124,0)],[(66.5,57),(66,42),(66.5,28),(68,16)],[(125.5,60),(125,46),(126,34),(127.5,25)],[(5,33),(6.5,20),(8.5,8),(10,0)]]
    spread=[(1.2,7.5),(1.,1.5),(1.,1.8),(1.2,2.)]; where=np.zeros((H,W))
    for pts,(a,b) in zip(strings,spread):
        d,q=along(pts); L=q.max(); where=np.maximum(where,1-smooth(1,2.4,d-(a+(b-a)*q/L)))
    bg=np.stack([local(s[...,c],7,35) for c in range(3)],-1); bg=np.stack([blur(bg[...,c],1.) for c in range(3)],-1)
    spot=np.clip((lum-bg.mean(-1)-7)/12,0,1)*where*(s[...,2]>s[...,0]); clean=s*(1-spot[...,None])+bg*spot[...,None]
    # Lamps and the shoals of fish stay in place; the kelp swings more the higher it is.
    still=np.zeros((H,W))
    for x,y,rad in ((95,55,9),(21,55,4),(91,66,4),(2.5,42,3),(8,32.5,7),(120,58,4),(124,58,4),(123,64,4),(117,74,5),(145,69,4),(122,70,3),(182,59,4),(143,59,4),(147,59,4),(127.5,27,2.5)): still=np.maximum(still,1-smooth(rad*.6,rad*1.5,np.hypot(X-x,Y-y)))
    amp=2.3*(1-smooth(18,72,Y)); amp=amp*(1-still)
    ph=noise(5,60,churn=0,comps=5)(0.)
    r=np.random.default_rng(4); B=[]
    for k,(n,life,b,size) in enumerate(((46,.62,.95,.5),(7,.95,.26,.5),(7,.9,.26,.5),(6,.95,.24,.5))):
        for j in range(n): B.append((k,(j+r.uniform(0,.8 if k==0 else 1.6))/n,life,r.normal()*.62,b*r.uniform(.55 if k==0 else .3,1),size*r.uniform(.8,1.2),r.uniform(0,TAU)))
    P=[np.array(p,float) for p in strings]; C=[np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))] for p in P]
    def f(T):
        w=np.sin(TAU*T-Y/13+1.6*ph); w2=np.sin(TAU*2*T-Y/8+X/15+2*ph)
        o=sample(clean,X-amp*(w+.22*w2),Y-.25*amp*w2)
        pts=[]
        for k,t0,life,side,b,size,p0 in B:
            u=((T-t0)%1)/life
            if u>=1: continue
            q=u*C[k][-1]; x=np.interp(q,C[k],P[k][:,0])+side*(spread[k][0]+(spread[k][1]-spread[k][0])*u**1.3)+.5*np.sin(TAU*3*u+p0); y=np.interp(q,C[k],P[k][:,1])
            pts.append((x,y,b*smooth(0,.12,u)*(1-smooth(.8,1,u)),size))
        dots(o,pts,(205,235,255)); return o
    return s,f

def smoke(name,plumes,orbit=False,left=0):
    """Smoke drifts along each plume: (points from the chimney's mouth on, width at the mouth, how fast it widens)."""
    s=load(name); lum=s.mean(-1); base=np.stack([local(s[...,c],5,50) for c in range(3)],-1)
    solid=smooth(9,24,np.abs(lum-base.mean(-1)))*(1. if orbit else 0.); solid=np.minimum(1,blur(solid,.6)*1.6)
    if orbit: solid=np.maximum(solid,smooth(60,95,lum))
    M=[]; r=np.random.default_rng(len(plumes)+3)
    for i,(pts,w0,wide) in enumerate(plumes):
        side,q,gx,gy=bend(pts); w=w0+wide*q; side=side/w; m=(1-smooth(.4,1.25,np.abs(side)))*smooth(0,3 if orbit else 1.5,q)*(Y<pts[0][1])*(X>=left)*(1-solid); L=q.max()
        if orbit: m=m*(1-.75*q/L)
        comps=[]; loop=26. if orbit else 30.
        for j in range(9): k=(1,2,2,3,3,4,4,5,6)[j]; comps.append((k,r.uniform(-2.4,2.4),r.uniform(0,TAU),k**-.35))
        M.append((m,q,side,comps,loop,gx,gy,w))
    tot=np.clip(sum(m[0] for m in M),0,1); norm=np.maximum(sum(m[0] for m in M),1)
    def f(T):
        dens=np.zeros((H,W)); vx=np.zeros((H,W)); vy=np.zeros((H,W)); reach=np.zeros((H,W))
        for m,q,side,comps,loop,gx,gy,w in M:
            # Puffs move a whole pattern length a loop, so the end meets the start.
            n=sum(a*np.sin(TAU*k*(q/loop-T)+c*side+p) for k,c,p,a in comps)/2.6; dens+=m*n; vx+=m*gx; vy+=m*gy; reach+=m*np.minimum(q,9)
        dens/=norm; vx/=norm; vy/=norm; reach/=norm
        if orbit: return s+(dens*30*tot)[...,None]*np.array([.95,.95,1.05])
        o=np.zeros_like(s)
        for h in (0,.5):                                      # the painted smoke itself creeps along, two copies fading over each other
            u=(2*T+h)%1; o+=sample(s,X-vx*reach*(u-.5)*.9,Y-vy*reach*(u-.5)*.9)*(1-abs(2*u-1))
        return s*(1-tot[...,None])+o*tot[...,None]+(dens*tot)[...,None]*np.array([24,20,15.])*(.45+.55*smooth(15,55,lum))[...,None]
    return s,f
A=([(51.5,16.5),(49,11),(43,4),(37,-6)],2.,.42); B=([(142,28.5),(138,22),(130,14),(118,7),(100,-2)],2.,.32); C=([(155,25),(153,16),(148,6),(144,-5)],2.2,.36)
light_industry=lambda:smoke('light_industry',[A,B,C])
light_industry_low=lambda:smoke('light_industry_low',[A,([(154.5,26),(153,16),(148,6),(144,-5)],2.2,.36)])
light_industry_high=lambda:smoke('light_industry_high',[([(30.5,20),(29.5,11),(25,-3)],1.6,.36),([(41,20),(40,11),(35,-3)],1.6,.36),([(51.5,19),(50,10),(45,-3)],1.6,.36),B,([(154.5,25),(152,15),(147,5),(143,-4)],2.,.36),([(177,25),(172,15),(164,7),(155,-3)],2.,.36),([(189,22),(187,12),(180,3),(176,-4)],2.,.36)],left=21)
UP=lambda x,y,lean:([(x,y),(x+lean*.35,y-10),(x+lean,-6)],1.8,.5)
light_industry_orbital=lambda:smoke('light_industry_orbital',[UP(51.5,22,3),UP(141.5,29,4),UP(155,29,8)],True)
light_industry_orbital_low=lambda:smoke('light_industry_orbital_low',[UP(51.5,22,3),UP(155,29,8)],True)
light_industry_orbital_high=lambda:smoke('light_industry_orbital_high',[UP(32.5,22,1),UP(42,22,1),UP(51.5,22,3),UP(141.5,29,4),UP(155,29,8),UP(171,29,6)],True)

def high_command():
    s=load('high_command'); R,G,B_=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); cx,cy,rx,ry=81.,41.5,30.,30.5
    e=np.hypot((X+.5-cx)/rx,(Y+.5-cy)/ry); inside=1-smooth(.925,.96,e)
    # In front of the wires, or not part of them: planets, their rings, the dots, the two officers, the projector above.
    keep=np.zeros((H,W)); disc=lambda x,y,q:1-smooth(q-.6,q+.6,np.hypot(X+.5-x,Y+.5-y))
    for x,y,q in ((96.5,44.5,7.8),(85,37.5,3.6),(60,55,3.2),(67.5,48.5,4.4),(73,47,1.9),(87,44.5,1.6),(102,34.5,1.9),(89.5,64,1.9),(88.5,18.5,1.6),(86.5,23,1.7),(82.5,26.5,1.6),(75.5,25,1.6)): keep=np.maximum(keep,disc(x,y,q))
    keep=np.maximum(keep,np.exp(-((np.hypot(X+.5-67,Y+.5-47.5)-13.7)/1.)**4)*(G>1.5*R))                      # the green orbit
    a=np.deg2rad(-29); u=(X+.5-98)*np.cos(a)+(Y+.5-45)*np.sin(a); v=-(X+.5-98)*np.sin(a)+(Y+.5-45)*np.cos(a); keep=np.maximum(keep,(np.abs(np.hypot(u/20.5,v/4.)-1)<.33)*smooth(150,195,lum))   # the white planet's ring
    keep=np.maximum(keep,(Y<12.5)*1.); men=((X>=72)&(X<80)&(Y>=60))|((X>=68)&(X<85)&(Y>=69))|((X>=91)&(X<101)&(Y>=63.5)); keep=np.maximum(keep,men*1.)
    line=np.clip((lum-local(lum,7,25)-3)/9,0,1); bg=np.stack([blur(local(s[...,c],7,22),.8) for c in range(3)],-1)
    wipe=inside*(1-keep); clean=s*(1-wipe[...,None])+(s*(1-line[...,None])+bg*line[...,None])*wipe[...,None]
    # A see-through ball of wires, its axis leaning like the painted one: rings of latitude stay, the meridians turn.
    lean,tip=np.deg2rad(38),np.deg2rad(24); NM=9
    def project(lat,lon):
        x,y,z=np.cos(lat)*np.sin(lon),np.sin(lat)*np.ones_like(lon),np.cos(lat)*np.cos(lon)
        y,z=y*np.cos(tip)-z*np.sin(tip),y*np.sin(tip)+z*np.cos(tip); x,y=x*np.cos(lean)+y*np.sin(lean),-x*np.sin(lean)+y*np.cos(lean); return cx+x*rx*.955,cy-y*ry*.955,z
    SS=3
    def wires(paths):
        g=np.zeros((H*SS,W*SS))
        for x,y,z in paths:
            i=np.clip(np.floor(x*SS).astype(int),0,W*SS-1); j=np.clip(np.floor(y*SS).astype(int),0,H*SS-1); np.maximum.at(g,(j,i),.55+.45*z)
        k=np.pad(g,1); g=np.max([k[1:-1,1:-1],k[:-2,1:-1],k[1:-1,:-2],k[2:,1:-1],k[1:-1,2:]],0)      # wires one pixel wide
        return g.reshape(H,SS,W,SS).mean((1,3))*1.25
    t=np.linspace(0,TAU,900); lat=wires([project(np.full_like(t,np.deg2rad(q)),t) for q in (-45,0,45)]); th=np.linspace(-np.pi/2,np.pi/2,500)
    def f(T):
        g=np.maximum(lat*.85,wires([project(th,np.full_like(th,TAU*(i+T)/NM)) for i in range(NM)])); g=(np.clip(g,0,1)*wipe)[...,None]*.9
        return clean*(1-g)+np.array([158,204,118.])*g
    return s,f

def beat(seed,freqs):
    """An uneven looping flicker, about -1..1."""
    r=np.random.default_rng(seed); ph=r.uniform(0,TAU,len(freqs)); return lambda T:sum(np.sin(TAU*k*T+p) for k,p in zip(freqs,ph))/np.sqrt(len(freqs))
def lamps(s,places,rad=1.9):
    """Painted red lamps: (x, y, blinks a loop, when). Returns a painter that lets them slowly go out and come back."""
    red=smooth(25,80,s[...,0]-np.maximum(s[...,1],s[...,2])); M=[((1-smooth(rad-.7,rad+.7,np.hypot(X+.5-x,Y+.5-y)))*red,k,t) for x,y,k,t in places]
    def f(o,T):
        for m,k,t in M:
            u=(k*T+t)%1; on=smooth(.0,.12,u)*(1-smooth(.5,.72,u)); o*=(1-.78*m*(1-on))[...,None]
    return f

def heavy_industry():
    s=load('heavy_industry'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The two presses stay. Under them white-hot light runs down onto the workpiece, flickers where it lands and throws sparks.
    beams=[(57,79,41.5,66),(110,140,41.5,67)]; hits=[(75.5,65,8,1.),(117,64.5,6,.8),(136,66,7,1.)]
    M=[smooth(x0-1,x0+1,LX)*(1-smooth(x1-1,x1+1,LX))*smooth(y0-.5,y0+1,LY)*(1-smooth(y1-3,y1+3,LY))*smooth(45,120,R) for x0,x1,y0,y1 in beams]
    r=np.random.default_rng(3); C=[(k,m,r.uniform(0,TAU)+c*X,a) for k,m,c,a in ((1,3,.22,1),(2,5,-.35,.9),(3,7,.5,.6))]
    spill=[np.exp(-(((LX-x)/(w*1.7))**2+((LY-y)/(w*.9))**2))*smooth(60,150,R)*k for x,y,w,k in hits]; B_=[beat(i+5,(3,5,8,13)) for i in range(3)]
    S=[]
    for i in range(26):
        x,y,w,_=hits[i%3]; a=r.uniform(-2.9,-.25); v=r.uniform(14,30); S.append((x,y-.5,v*np.cos(a),v*np.sin(a),r.uniform(),r.uniform(.09,.16)))
    press=(LY<41.5)
    def f(T):
        n=sum(a*np.sin(TAU*(k*Y/26-m*T)+p) for k,m,p,a in C)/1.9; o=s.copy()
        for m in M: k=m*n; o*=np.stack([1+.12*k,1+.38*k,1+.38*k],-1); o+=(np.clip(k,0,2)*smooth(40,130,lum))[...,None]*np.array([40,34,34.])
        for m,b in zip(spill,B_): k=m*b(T); o[...,0]*=1+.1*k; o[...,1]*=1+.3*k; o[...,2]*=1+.3*k
        pts=[]
        for x,y,vx,vy,t0,life in S:
            u=((T-t0)%1)/life
            if u>=1: continue
            t=u*life*4
            for lag,b in ((0,1.),(.02,.6),(.04,.3)):
                q=max(t-lag,0); pts.append((x+vx*q,y+vy*q+32*q*q,b*(1-smooth(.55,1,u)),.5))
        dots(o,pts,(255,225,170)); return o
    return s,f

def fill(s,m,steps=900):
    """The picture with the masked part grown over from its edges."""
    o=s.copy(); w=m[...,None]
    for c in range(3): o[...,c][m>0]=np.median(s[...,c][blur(m*1.,1.5)*(m<=0)>.02])
    for _ in range(steps): p=np.pad(o,((1,1),(1,1),(0,0)),mode='edge'); o=np.where(w>0,(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])/4,s)
    return o

def puffs(o,T,P,SEC,cx,pad,y,k,lump,cols,K=1.,front=None):
    """Real smoke. Each puff (when 0..1, engine height, sideways, size, roll, life in s, phase) leaves the engine, slows down and stays
    in the air where it is; it curls, widens, thins out and rolls outwards on the pad. y, k: the flame that lights it. K: scale."""
    LX,LY=X+.5,Y+.5; HOT,MID,OLD=cols; live=sorted(((((T-p[0])%1)*SEC,p) for p in P),key=lambda v:-v[0])
    for age,(T0,y0,jx,big,out,life,ph) in live:
        if age>=life: continue
        u=age/life; run=(9.5*big)*(1-np.exp(-age/.32))*K; py=y0+3*K+run; over=max(py-(pad-1.2),0); py-=over; roll=over*out*(1-np.exp(-age/.5)); rad=((1.05+1.75*age**.62)*K+.10*over)*(.8+.25*big)
        curl=min(age,3.)*(.8*np.sin(py/(6.5*K)+TAU*3*T)+.5*np.sin(py/(3.4*K)-TAU*5*T+1.3)+.55*np.sin(TAU*2*T+ph))*K; px=cx+jx*(1+age)*K+roll+curl-1.0*age*K; py-=(1.1*K+.28*min(over,8))*age*(.65+.6*np.sin(ph))+.25*over*u
        a=.47*big*smooth(0,.06,age)*(1-u)**1.35/(1+(rad/(2.7*K))**1.25)*(1+.10*min(over,8))
        x0,x1,z0,z1=int(max(px-2*rad-1,0)),int(min(px+2*rad+2,W)),int(max(py-2*rad-1,0)),int(min(py+2*rad+2,H))
        if x0>=x1 or z0>=z1: continue
        Q=(slice(z0,z1),slice(x0,x1)); dx,dz=(LX[Q]-px)/rad,(LY[Q]-py)/rad; m=(1-smooth(.35,1.45,np.hypot(dx,dz)))*a*(1-smooth(pad+1,pad+4,LY[Q]))
        c=HOT*(1-smooth(0,.35,np.array(age)))+MID*smooth(0,.35,np.array(age)); c=c+(OLD-c)*smooth(.35,1.9,np.array(age)); m=m*(1+lump[Q]*min(age*1.6,.75))
        if front is not None: m=m*front[Q]
        fx,fy=cx-px,y+4*K-py; far=np.hypot(fx,fy)+1e-3; shine=k*np.exp(-(far/(15*K))**2); side=(dx*fx+dz*fy)/far      # the flame lights the side that faces it
        c=c*(1+.16*(-dz))[...,None]+np.array([120,80,38.])*(shine*(.75+.45*np.clip(side,-1,1)))[...,None]
        o[Q]=o[Q]*(1-m[...,None])+c*m[...,None]
def inside(pts,soft=.5):
    """1 inside the polygon, 0 outside."""
    im=Image.new('L',(W*4,H*4)); ImageDraw.Draw(im).polygon([(x*4,y*4) for x,y in pts],fill=255); m=np.asarray(im).reshape(H,4,W,4).mean((1,3))/255.; return blur(m,soft) if soft else m

def spaceport():
    s=load('spaceport'); lum=s.mean(-1); LX=X+.5; LY=Y+.5; cx,noz,pad=133.,12.,62.5
    # The ship on the right really flies: it climbs out of the picture, comes back down on its flame, stands on its pad and lifts off again.
    # Taken apart once: the sky without it, the round glow, the flame with its trail, the hull. Tower lamps blink.
    r=np.hypot(LX-cx,LY-15); towers=((LX<123)&(LY>42))|((LX>141)&(LY>42))
    away=(((r<25)|((np.abs(LX-132)<5+.14*(LY-12))&(LY>12)))&(LY<57)&~towers)*1.; sky=fill(s,away); A=s-sky
    q=np.arange(26); side=(np.abs(LX-cx)>4)&(LY<32); prof=np.stack([[np.median(A[...,c][side&(np.abs(r-k)<1)]) if (side&(np.abs(r-k)<1)).any() else 0 for k in q] for c in range(3)],-1); prof[:4]=np.maximum(prof[:4],prof[4]); prof=np.maximum.accumulate(np.maximum(prof,0)[::-1])[::-1]*(1-smooth(17,25,q))[:,None]
    def glow(y): d=np.hypot(LX-cx,LY-y); return np.stack([np.interp(d,q,prof[:,c],right=0) for c in range(3)],-1)
    hull=((np.abs(LX-133.5)<1.6)&(LY>3.9)&(LY<12))*1.; near=(np.abs(LX-132.6)<3.2+.12*np.clip(LY-14,0,60))*(LY>=11)*(LX>126.5)*(1-smooth(46,55,LY))
    trail=np.maximum(A-glow(15.),0)*blur(near*1.,.5)[...,None]*(1-hull[...,None]); body=s*hull[...,None]
    def move(a,dy):
        y=Y-dy; i=np.floor(y).astype(int); f=y-i; g=lambda j:np.where((j>=0)&(j<H)&True if a.ndim==2 else ((j>=0)&(j<H))[...,None],a[np.clip(j,0,H-1),X.astype(int)],0); f=f if a.ndim==2 else f[...,None]; return g(i)*(1-f)+g(i+1)*f
    C=((1,6,.0,1.),(2,13,2.,.8),(3,21,4.,.6)); b=beat(2,(17,29,41,53)); slow=beat(6,(3,5,8))
    L=lamps(s,[(8.7,22,3,0),(25,22,3,.5),(77.5,37.5,3,.25),(83.7,37.8,3,.25),(74.5,39.5,3,.25),(105.5,43.7,3,.7),(111,43.3,3,.7),(114,44.3,3,.1),(121,44,3,.1),(13.7,47.6,3,.6),(23,45,3,.6),(27.5,47.5,3,.9),(34.4,46.5,3,.9)])
    ground=((LY>56)&(LY<68)&(LX>122)&(LX<151))*smooth(20,70,lum)
    def height(T):
        if T>=.8 or T<.074: t=(T-.8)%1; return pad-1250*t*t
        if T<.16: return -33.
        if T<.48: u=(T-.16)/.32; return pad-95*(1-u)**2
        return pad
    # Real smoke: puffs leave the engine, slow down and then stay in the air where they are, curl, widen and thin out. On the pad they roll outwards.
    SEC=10.; rs=np.random.default_rng(12); PUFFS=[]; burning=lambda T:float(1-smooth(.47,.50,T)*(1-smooth(.765,.79,T)))
    for i in range(760):
        T0=(i+rs.uniform())/760
        if rs.uniform()<burning(T0) and height(T0)>-16: PUFFS.append((T0,height(T0),rs.normal()*.5,rs.uniform(.75,1.3),rs.choice((-1,1))*rs.uniform(.25,1.55),rs.uniform(3.,4.8),rs.uniform(0,TAU)))
    billow=noise(21,7,-6,-22,churn=3); fine=noise(22,3.6,-6,-26,churn=4); HOT,MID,OLD=np.array([255,196,96.]),np.array([150,108,70.]),np.array([80,69,64.])
    flame_=trail*(1-smooth(17,25,LY))[...,None]
    def f(T):
        y=height(T); dy=y-noz; e=float(1-smooth(.475,.51,T)*(1-smooth(.755,.80,T))); c=float(np.exp(-(max(pad-y,0)/16)**2))*e; k=e*(1+.09*b(T)+.05*slow(T))
        o=sky.copy(); o+=glow(y+3)*k*(1-.35*(LY>57))[...,None]
        n=sum(a*np.sin(TAU*(j*(Y-y)/34-m*T)+p) for j,m,p,a in C)/1.7; puffs(o,T,PUFFS,SEC,cx,pad,y,k,np.clip(billow(T)+.6*fine(T),-1.1,1.1),(HOT,MID,OLD)); t=move(flame_,dy); o+=t*(k*(1+.22*n*smooth(4,12,Y-y))*(1-smooth(pad-.5,pad+1.5,LY)))[...,None]
        # The flame spreads over the pad when it is close, and lights it.
        w=5+9*c; g=np.exp(-((LX-cx)/(.7*w))**2-((LY-pad+1)/2.)**2)*c*(1+.2*np.sin(LX*.9-TAU*9*T)+.1*b(T)); o+=g[...,None]*np.array([125,78,34.]); o*=(1+(.13*c-.16*(1-e))*ground)[...,None]
        h=move(hull,dy)[...,None]; lit=(1-smooth(4,30,np.abs(pad-y)))*np.array([128,112,112.])*(.75+.5*(LX<133.6))[...,None]
        o=o*(1-h)+(move(body,dy)+lit*h); L(o,T); return o
    return s,f

def gas_giant_mining():
    s=load('gas_giant_mining'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); K=W/190; LX=(X+.5)/K; LY=(Y+.5)/K           # places below are measured on a picture 190 wide
    # Gas streams up through the rings: out of the depth into the big one, on to the small one, and up out of the picture.
    pink=smooth(4,34,(R+B)/2-G)
    parts=[([(97.5,48),(98,36),(97,22)],3.2,6.2,1.),([(99,76),(99,69),(99,62)],8.5,3.,1.),([(92.5,6),(92,0),(91.5,-5)],4.5,5.,1.),([(98,96),(98,90),(98,84)],24,14,.8)]
    M=[]
    for i,(pts,w0,w1,k) in enumerate(parts):
        side,q,gx,gy=bend([(x*K,y*K) for x,y in pts],4*K); q=q/K; side=side/K; L=q.max(); w=w0+(w1-w0)*q/L; lo,hi=min(p[1] for p in pts),max(p[1] for p in pts)
        m=(1-smooth(.75,1.25,np.abs(side)/w))*pink*smooth(lo-1,lo+1,LY)*(1-smooth(hi-2,hi+1,LY)); M.append((m*k,q,side/w))
    n0=[(1,1,.8,1.),(2,2,-1.6,.9),(3,3,2.7,.8),(4,4,-3.4,.6),(5,5,4.2,.4)]; r=np.random.default_rng(7); PH=r.uniform(0,TAU,(4,5))
    rings=[((97,20.5),16,4.6),((101,75),36,5.4)]; blue=smooth(150,215,B)*smooth(-6,30,B-R); RM=[]
    for (x,y),a,b in rings: e=np.hypot((LX-x)/a,(LY-y)/b); RM.append(((1-smooth(1.05,1.3,e))*blue,np.arctan2((LY-y)/b,(LX-x)/a)))
    L=lamps(s,[(x*K,y*K,k,t) for x,y,k,t in [(68,20,2,0),(75.3,14.6,2,.15),(89.3,11.3,2,.3),(104.5,12.8,2,.45),(119,14,2,.6),(30.3,86,2,0),(39.7,83.9,2,.1),(49.4,94.7,2,.2),(60.9,90,2,.3),(94.5,83.3,2,.4),(93,87.8,2,.4),(129,91,2,.6),(155,83.2,2,.7),(170.8,84.7,2,.8)]],2.4)
    def f(T):
        o=s.copy()
        for i,(m,q,c) in enumerate(M):
            loop=24.; n=sum(a*np.sin(TAU*(k*q/loop-2*j*T)+w*c+PH[i,z]) for z,(k,j,w,a) in enumerate(n0))/1.7
            shift=1.1*n*m; o=o*(1-m[...,None])+sample(s,X+shift,Y+1.2*m*np.sin(TAU*2*T+PH[i,0]))*m[...,None]
            o*=(1+.26*m*n)[...,None]; o+=(m*np.clip(n,0,2)*18)[...,None]*np.array([1.,.72,1.])
        for m,a in RM: o*=(1+.13*m*np.sin(3*a-TAU*3*T))[...,None]
        L(o,T); return o
    return s,f

def cryosanctum():
    s=load('cryosanctum'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Row upon row of sleepers: a slow wave of light runs down the hall through the tubes. In the big tank bubbles rise.
    tube=smooth(110,170,B)*smooth(50,100,B-R)*(LX<128); far=np.sqrt(np.clip((LX-12)/115,0,1)); up=(LY<32-0.0*LX)
    tank=smooth(146,148,LX)*(1-smooth(187.5,189,LX))*smooth(19,22,LY); wall=(LX<150)
    bright=np.exp(-((LX-154)/6)**2)*tank*(1-wall); wob=noise(3,22,0,-10,churn=1); wob2=noise(8,16,3,-8,churn=1); body=smooth(20,30,LY)*tank*smooth(151,155,LX)
    r=np.random.default_rng(5); P=[]
    for j in range(38):
        x=r.uniform(153,172) if j%3 else r.uniform(172,186); P.append((x,r.uniform(80,97),r.uniform(26,42),r.uniform(),r.uniform(.55,.95),r.uniform(.3,.75),r.uniform(.45,.75),r.uniform(0,TAU)))
    def f(T):
        w=np.sin(TAU*(1.3*far-T)+.0*Y); w=np.where(w>0,w,w*.8); o=s*(1+.2*tube*w)[...,None]; o+=(tube*np.clip(w,0,1)*26)[...,None]*np.array([1.,.35,.35])
        o*=(1+.09*body*wob(T)+.05*body*wob2(T))[...,None]
        pts=[]
        for x,y0,y1,t0,life,b,size,p in P:
            u=((T-t0)%1)/life
            if u<1: pts.append((x+.9*np.sin(TAU*3*u+p),y0+(y1-y0)*u,b*smooth(0,.12,u)*(1-smooth(.85,1,u)),size))
        dots(o,pts,(215,255,255),tank*(1-wall)); return o
    return s,f

def curve(pts,n=9):
    """A smooth line through the points."""
    p=np.array(pts,float); p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):
        for t in np.arange(n)/n: o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-2]])
def patrol_hq():
    s=load('patrol_hq'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Two patrols fly a circuit: in from the right, behind the station, out to the left, round, and home into the hangars.
    BLUE,GOLD,ORANGE,WHITE=(60,160,255),(255,178,28),(255,118,22),(150,200,255)
    # Each lane: colour, its way past the right gap and along the painted curve, the turn and the way home, engines of the first and second patrol.
    lanes=[(BLUE,[(200,57),(190,64),(182,69),(173,73),(158,77),(135,76),(108,69.5),(90,70),(75,69),(60,67.5),(48,64),(39,59),(31,51),(29,41),(36,32.5),(50,29),(66,27),(82,25)],(48,64),(173,73)),
      (GOLD,[(200,62),(190,69),(178,76),(167,79.5),(155,82),(135,79),(108,75),(80,76),(60,75),(44,71.5),(32.5,66.5),(23,62.5),(14,56),(9,46),(12,35),(24,28),(42,27),(62,25),(82,23)],(32.5,66.5),(167,79.5)),
      (WHITE,[(200,70),(190,75.5),(184,78.5),(176,81),(158,85),(135,85),(108,82),(90,84),(70,84.5),(54,81.5),(44,78),(35,73),(25,64),(22,53),(29,44.5),(43,42.5),(60,46),(82,51)],(44,78),(176,81)),
      (ORANGE,[(200,74),(190,78),(177,82.5),(169.5,84.5),(155,87),(135,87),(108,85.5),(90,88),(70,88),(55,85.5),(43,81),(32,76.5),(20,70),(9,60),(5,48),(11,38.5),(27,35),(48,40),(66,46.5),(82,52)],(32,76.5),(169.5,84.5)),
      (ORANGE,[(200,79),(190,82),(177,85.5),(165,87.5),(150,89),(135,89.5),(108,88.5),(88,90.5),(66,90),(52,86.5),(43,83),(33,78),(23,72),(15,61),(15,50),(24,43),(40,43),(60,49),(82,55)],(43,83),(177,85.5)),
      (BLUE,[(200,81),(190,84),(180,88),(170,89.5),(155,92),(135,97),(108,101),(80,102),(60,98),(46,92.5),(36,88),(27,83.5),(15,78),(5,68),(1,54),(4,41),(18,33.5),(40,36),(62,45),(82,53)],(27,83.5),(170,89.5))]
    clean=np.zeros((H,W)); left=(LX<112)&(LY>57); right=(LX>155)&(LY>61); TAIL=84.; ships=[]
    for n,(col,pts,a,b) in enumerate(lanes):
        c=curve(pts); d,q=along([tuple(v) for v in c]); k=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; at=lambda p:k[np.argmin(np.hypot(c[:,0]-p[0],c[:,1]-p[1]))]
        painted=(((d<3.6)|(np.hypot(LX-a[0],LY-a[1])<8)|(np.hypot(LX-b[0],LY-b[1])<6))&(left|right)&(LX>12)); clean=np.maximum(clean,painted*1.)
        home=k[np.argmin(np.abs(c[:,0]-76)+1e3*(k<k[-1]*.7))]; turn=at(min(pts,key=lambda v:v[0]))
        ships.append((d,q,k[-1]+TAIL,(at(a),at(b)),np.asarray(col,float),home,turn))
    # The station stays in front of them.
    edge=157-.29*(LY-60); right=(LX>edge+1)&(LY>60); station=((LX>113)&(LX<=edge+1))|((LX>113)&(LY<=60))|((LX>70)&(LX<=111)&(LY<59+.02*LX)&(lum>70)); station=station&~right; clean=clean*(1-((lum>90)&(LX>96)&(LX<113)&(LY<69)))
    sky=fill(s,clean); free=(1-blur(station*1.,.45))*np.where(LX<120,1-smooth(99,113,LX),1)
    def f(T):
        o=sky.copy()
        for d,q,Lp,start,col,home,turn in ships:
            for p0 in start:
                z=(p0+T*Lp)%Lp; e=q-z                         # e > 0 is ahead of the engine
                far=1-.42*smooth(turn-25,home,q); inside=1-smooth(home-3,home+5,q); m=free*inside
                w=far; hull=np.exp(-(d/(1.05*w))**2)*smooth(.5,2.5,e)*(1-smooth(7*w,13*w,e)); core=np.exp(-(d/(1.25*w))**2-(e/(2.6*w))**2); halo=np.exp(-(d*d+e*e)/(2*(3.6*w)**2)); trail=np.exp(-(d/(1.15*w))**2)*np.exp(np.minimum(e,0)/(23*w))*(e<=0)*smooth(-TAIL,-TAIL+24,e)
                o+=(m*(hull*.42*far))[...,None]*np.array([190,165,170.]); o+=(m*far)[...,None]*(col*(.62*trail+.17*halo)[...,None]+(col*.85+[45,45,30])*core[...,None])
        w=.6*np.sin(TAU*(1.1*(LX-66)/52+3*T))+.5*g(T); o[...,1]*=1+.09*hot*w; o[...,2]*=1+.2*hot*w; o[...,0]*=1+.05*hot*w; o*=(1+.12*halo_*g(T))[...,None]
        L(o,T); return o
    door=smooth(120,190,R)*smooth(20,70,R-B)*(LX>66)*(LX<122)*(LY>11)*(LY<66); hot=np.maximum(door,smooth(200,245,lum)*(LX>84)*(LX<122)*(LY>11)*(LY<56)); halo_=np.exp(-(((LX-82)/26)**2+((LY-42)/24)**2))*(LX<78)*smooth(14,40,R)*(1-hot)
    g=beat(4,(2,3,5)); L=lamps(s,[(69.4,6,5,.0),(66,18,5,.12),(67.5,22.8,5,.24),(70,34.2,5,.36),(69.5,44.5,5,.48),],1.7)
    return s,f

def megaport():
    s=load('megaport'); lum=s.mean(-1); LX=X+.5; LY=Y+.5; SEC=12.
    # Three of its ships fly in turn: the near one of the Spaceport and two farther ones, each to its own pad behind what stands in front.
    clear=np.maximum.reduce([inside([(88,-2),(140,-2),(152,12),(163,22),(160,29),(148,28),(139,28),(138.6,58),(120.8,58),(120.8,46),(116.5,36),(115.5,20),(109,16),(103,20),(102,30),(100,42),(98,33),(95.5,30),(92,33),(90.5,41),(88,41)],0)>.5,inside([(66,-2),(89,-2),(89,12),(74,12),(70,4)],0)>.5])
    away=clear&((np.hypot(LX-133,LY-15)<25)|((np.abs(LX-132)<5+.14*(LY-12))&(LY>12))|(np.hypot(LX-92,LY-2)<15)|((np.abs(LX-92)<3.5))|(np.hypot(LX-124,LY-28)<8)|((np.abs(LX-124.5)<3.5)&(LY>26)))&(LY<56.5)
    bright=blur((lum>62)*1.,.7)>.12; hole=fill(s,(away|bright)*1.); m_=blur(away*1.,.5)[...,None]*clear[...,None]     # the night behind them: the orange crane must not bleed in
    sky=s*(1-m_)+hole*m_; A=s-sky; cx,noz=133.,12.; q=np.arange(26); r=np.hypot(LX-cx,LY-15); side=(LX>cx+4)&(LY<27)&(LY>10)&clear
    prof=np.stack([[np.median(A[...,c][side&(np.abs(r-k)<1)]) if (side&(np.abs(r-k)<1)).any() else 0 for k in q] for c in range(3)],-1); prof[:4]=np.maximum(prof[:4],prof[4]); prof=np.maximum.accumulate(np.maximum(prof,0)[::-1])[::-1]*(1-smooth(17,25,q))[:,None]
    hull=((np.abs(LX-133.5)<1.6)&(LY>3.9)&(LY<12))*1.; near=(np.abs(LX-132.8)<3.4)*(LY>=11)*(1-smooth(17,25,LY)); body=np.concatenate([s*hull[...,None],hull[...,None]],-1)
    base=np.stack([np.interp(np.hypot(LX-cx,LY-15.),q,prof[:,c],right=0) for c in range(3)],-1); flame=np.maximum(A-base,0)*blur(near*1.,.5)[...,None]*(1-hull[...,None])
    COL=np.array([255,205,96.]),np.array([150,116,66.]),np.array([80,72,58.]); billow=noise(21,7,-6,-22,churn=3); fine=noise(22,3.6,-6,-26,churn=4); warm=smooth(20,70,lum)
    # Each ship: x, pad, scale, when in the round, in front of what it flies, strength of its light.
    tower=1-inside([(79,12),(88.5,12),(88.5,57),(79,57)],.3); front=blur(np.where(clear|(LY>=56.5)&(LX>120.8)&(LX<151),1.,0.),.35)
    ships=[(91.3,55.,.72,.62,.8),(124.2,55.5,.55,.27,.75),(133.,62.5,1.,0.,1.)]; F=[]
    for n,(x,pad,K,when,power) in enumerate(ships):
        height=lambda T,pad=pad,K=K:(pad-(pad+33*K)*((T-.8)%1/.274)**2) if (T>=.8 or T<.074) else -33.*K if T<.16 else pad-(pad+33*K)*(1-(T-.16)/.32)**2 if T<.48 else pad
        fire=lambda T:float(1-smooth(.475,.51,T)*(1-smooth(.755,.80,T))); rs=np.random.default_rng(30+n); P=[]
        for i in range(760):
            T0=(i+rs.uniform())/760
            if rs.uniform()<float(1-smooth(.47,.50,T0)*(1-smooth(.765,.79,T0))) and height(T0)>-16*K: P.append((T0,height(T0),rs.normal()*.5,rs.uniform(.75,1.3),rs.choice((-1,1))*rs.uniform(.25,1.55),rs.uniform(3.4,5.4),rs.uniform(0,TAU)))
        m=front*(smooth(76,90,LX) if n==0 else smooth(104,122,LX)); m=m*(tower if n==0 else 1)
        F.append((x,pad,K,when,power,height,fire,P,m,beat(2+n,(17,29,41,53)),beat(6+n,(3,5,8))))
    L=lamps(s,[(82.3,13.2,3,0),(74.7,20,3,.3),(25,22,3,.5),(77.5,37.5,3,.25),(83.7,37.8,3,.25),(74.5,39.5,3,.25),(140,31.8,4,.1),(147,31.5,4,.1),(147.3,39.5,4,.35),(147.3,46,4,.6),(157.3,23.7,3,.6),(162.4,23.6,3,.1),(32.5,44,3,.8),(37,44,3,.8)])
    def f(T0):
        o=sky.copy()
        for x,pad,K,when,power,height,fire,P,m,b,slow in F:
            T=(T0+when)%1; y=height(T); e=fire(T); c=float(np.exp(-(max(pad-y,0)/(16*K))**2))*e; k=e*(1+.09*b(T)+.05*slow(T))*power; M=m[...,None]
            d=np.hypot(LX-x,LY-y-3*K)/K; o+=np.stack([np.interp(d,q,prof[:,j],right=0) for j in range(3)],-1)*(k*(1-.35*(LY>pad-5.5)))[...,None]*np.maximum(M,.35*(lum>40)[...,None]*(LX>86)[...,None])
            puffs(o,T,P,SEC,x,pad,y,k,np.clip(billow(T0)+.6*fine(T0),-1.1,1.1),COL,K,m)
            u,v=cx-.5+(LX-x)/K,noz-.5+(LY-y)/K; ok=((v>=0)&(v<H-1)&(u>=0)&(u<W-1))[...,None]; o+=sample(flame,u,v)*ok*M*(k*(1-smooth(pad-.5,pad+1.5,LY)))[...,None]
            g=np.exp(-((LX-x)/(.7*K*(5+9*c)))**2-((LY-pad+1)/(2.*K))**2)*c*(1+.1*b(T)); o+=(g*m)[...,None]*np.array([125,84,36.])*power
            if K==1.: o*=(1+(.13*c-.16*(1-e))*((LY>56)&(LY<68)&(LX>122)&(LX<151))*warm)[...,None]
            h=sample(body,u,v)*ok*M; lit=(1-smooth(4*K,30*K,np.abs(pad-y)))*np.array([128,116,104.])*(.75+.5*(LX<x+.6))[...,None]; o=o*(1-h[...,3:])+h[...,:3]+lit*h[...,3:]
        L(o,T0); return o
    return s,f

def lights(o,places,T):
    """Work lamps that burn unevenly: (x, y, size, strength, beat)."""
    for x,y,size,k,b in places:
        x0,y0=int(x),int(y); n=int(size*3)+1; Q=(slice(max(y0-n,0),y0+n+1),slice(max(x0-n,0),x0+n+1)); m=(k*b(T)*np.exp(-((X[Q]+.5-x)**2+(Y[Q]+.5-y)**2)/(2*size*size)))[...,None]; m=np.where(m<0,m*(1-smooth(170,235,o[Q].min(-1)))[...,None],m)
        o[Q]*=1+m*np.where(m<0,np.array([.35,.9,1.5]),1.)          # a dimmer lamp turns warmer, not grey
def mine(name,places,drill):
    s=load(name); R=s[...,0]; lum=s.mean(-1); LX=X+.5; LY=Y+.5; SEC=8.; dusty=smooth(25,90,lum)*smooth(28,44,LY)
    haze=noise(5,20,34,-9,churn=1); thin=noise(6,9,42,-12,churn=2); LAMPS=[(x,y,z,k,beat(50+i,(3,7,11,17) if i%3 else (2,5,19,23))) for i,(x,y,z,k) in enumerate(places)]
    air=dusty*(1-smooth(200,245,lum)); warm=np.array([1.,.72,.42]); r=np.random.default_rng(17)
    motes=[(r.uniform(36,152),r.uniform(48,84),r.uniform(3,13),r.uniform(-12,-3),r.uniform(),r.uniform(.3,.6),r.uniform(.25,.6)) for _ in range(46)]
    if drill:
        # The bit is pulled up, waits, slams back into the rock and bores on: it turns, the rock sparks and throws dust.
        cx,low=104.6,82.; bit=inside([(102.2,45),(107,45),(107,79),(106.2,83.2),(103,83.2),(102.2,79)],0)>.4; rock=fill(s,((np.abs(LX-104.6)<3.6)&(LY>45)&(LY<84.5))*1.); alpha=blur(bit*1.,.3)*(LY>45)
        def lift(T):
            if T<.62: return .55*np.sin(TAU*24*T)*(1-smooth(.56,.62,T))
            if T<.80: return -15*float(smooth(.62,.78,T))
            if T<.86: return -15.
            return -15*(1-((T-.86)/.05)**2) if T<.91 else 1.4*np.exp(-(T-.91)/.02)
        press=lambda T:float(1-smooth(.60,.63,T)) if T<.7 else float(T>=.91); hit=lambda T:float(np.exp(-((T-.91)%1)/.05)) if (T-.91)%1<.5 else 0.
        P=[]
        for i in range(420):
            T0=(i+r.uniform())/420; w=(.42 if T0<.61 else 0)+(1. if .91<=T0<.95 else .42 if T0>=.95 else 0)
            if r.uniform()<w: g=1.5 if .91<=T0<.95 else 1.; P.append((T0,low-3.5,r.normal()*.7,r.uniform(.75,1.25),r.choice((-1,1))*r.uniform(.2,1.7)*g,r.uniform(1.6,3.2),r.uniform(0,TAU)))
        S=[]
        for i in range(120):
            T0=r.uniform(); g=.91<=T0<.93 or i<34
            if i<34: T0=.91+r.uniform(0,.012)
            if not (T0<.61 or T0>=.91): continue
            an=r.uniform(-2.95,-.2); v=r.uniform(16,34)*(1.35 if i<34 else 1); S.append((T0,cx+r.uniform(-1,1),v*np.cos(an),v*np.sin(an),r.uniform(.35,.8)))
        lump=noise(23,6,-8,-14,churn=4)
        COL=np.array([255,190,120.]),np.array([196,132,80.]),np.array([112,76,48.])
    def f(T):
        o=s.copy(); L_=haze(T)+.5*thin(T); o*=(1+.15*air*L_)[...,None]; o+=(air*np.clip(L_,0,2)*11)[...,None]*warm
        lights(o,LAMPS,T)
        if drill:
            d=lift(T); p=press(T); h=hit(T); yy=Y-d; gone=np.maximum(alpha,smooth(-.6,.6,1-np.abs(LX-104.6)+2.2)*(LY>45)*(LY<84.5)); o=o*(1-gone[...,None])+rock*gone[...,None]
            bt=sample(s*alpha[...,None],X,np.maximum(yy,46)); al=sample(alpha[...,None],X,np.maximum(yy,46)); tw=np.sin(TAU*((LY-d)/7.5-(LX-104.6)*.16-T*(40 if p>0 else 0)-(0 if p>0 else 0))); spin=1-.30*(.5+.5*tw)*smooth(-2.5,1.5,LX-104.6+1.5*tw)
            o=o*(1-al)+bt*(1-(1-spin)[...,None]*np.array([.75,1.05,1.35]))*(LY>45)[...,None]+o*al*(LY<=45)[...,None]
            glow=np.exp(-(((LX-cx)/13)**2+((LY-low+1)/7)**2)); o*=(1+glow*(.16*p*(1+.5*np.sin(TAU*31*T)*np.sin(TAU*7*T))+.75*h))[...,None]; o+=(np.exp(-(((LX-cx)/4)**2+((LY-low+.5)/2.2)**2))*(.5*p+1.1*h))[...,None]*np.array([190,110,45.])
            puffs(o,T,P,SEC,cx,low,low-4,.25*p+.6*h,np.clip(lump(T),-1,1),COL,.95)
            pts=[]
            for T0,x,vx,vy,life in S:
                t=((T-T0)%1)*SEC
                if t>=life: continue
                for lag,b in ((0,1.),(.025,.55),(.05,.25)):
                    z=max(t-lag,0); pts.append((x+vx*z,low-1+vy*z+34*z*z,b*(1-smooth(.5,1,t/life)),.5))
            dots(o,pts,(255,214,130),(LY<89)*1.)
        pts=[]
        for x,y,vx,vy,t0,life,b in motes:
            u=((T-t0)%1)/life
            if u<1: pts.append((x+vx*u+1.2*np.sin(TAU*2*u+t0*9),y+vy*u,b*smooth(0,.25,u)*(1-smooth(.6,1,u)),.45))
        dots(o,pts,(255,190,110),dusty); o*=np.minimum(1,255/np.maximum(o.max(-1),1))[...,None]; return o      # too bright an orange stays orange
    return s,f
FAR=[(43,63,1.6,.10),(55,60,2.6,.10),(63.3,62.8,2.2,.12),(95,60.5,1.3,.22),(77.6,47.6,1.,.3),(74.6,51.2,1.,.3),(80.6,49.6,.9,.3),(84.6,51.3,.9,.3)]; MEN=[(14.5,50.2,3.,.05),(37,50.2,3.,.05)]
mining=lambda:mine('mining',MEN+FAR+[(118,53.7,1.3,.3),(115.6,56,1.,.3),(113.5,59,1.,.3),(109,65.3,1.2,.3),(133,59.5,1.8,.22),(138.2,56.4,1.5,.3),(143.8,54.5,1.1,.3),(146.4,60.3,1.8,.25),(152.6,60.4,1.5,.3),(138,67,1.2,.25),(144,66.7,1.2,.25),(164,60,1.2,.3),(118.2,73,1.,.2),(3,65.5,1.5,.15)],True)
mining_low=lambda:mine('mining_low',MEN+FAR+[(131,60.3,1.8,.3),(117,56,1.3,.3),(109,65,1.4,.3),(140,57,1.5,.3),(148,53,1.5,.3)],False)

def farm(name):
    s=load(name); lum=s.mean(-1); LX=X+.5; LY=Y+.5; SL=.14; WAY=110.
    # The harvesters drive on over their field: ripe crop before them, stubble behind, and far behind the crop grows back before the next row comes.
    AT=[(134.,68.),(138.5,73.),(143.5,78.5),(136.,81.7),(140.,86.),(139.,91.)]; v=LY-SL*LX; vs=np.array([y-SL*x for x,y in AT]); lane=np.argmin(np.abs(v[...,None]-vs),-1); front=np.array([x for x,_ in AT])[lane]
    field=inside([(95.5,61.6),(131,66.2),(137.5,66.5),(146,68.6),(191,75.6),(191,96),(137.5,96),(134.8,93.6),(131,92.),(125,91.),(117,89.2),(110,87.4),(100,85.2),(80.6,79.4)],.35)
    fold=lambda a,n:(n-1)-np.abs((a%(2*n-2))-(n-1))
    ripe=s[(69+fold(Y,13)).astype(int),(99+fold(X,28)).astype(int)]; left=(1-smooth(127,131,LX))[...,None]; ripe=s*left+ripe*(1-left)
    x_=149+fold(X-149,24); y_=Y-SL*(X-x_); y_=np.maximum(np.where(y_>92,y_-9*np.ceil((y_-92)/9),y_),71.5+SL*(x_-149)); mown=sample(s,x_,y_); right=smooth(149,153,LX)[...,None]; mown=s*right+mown*(1-right)
    green,brown=np.median(s[72:86,100:126].reshape(-1,3),0),np.median(s[78:92,155:185].reshape(-1,3),0)
    cars=[]
    for x,y in AT:
        P=np.zeros((H,W)); near=(np.abs(LX-x-1)<6.2)&(np.abs(LY-y)<3.1); odd=smooth(38,80,np.minimum(np.abs(s-green).max(-1),np.abs(s-brown).max(-1))); P=near*odd; cars.append((np.concatenate([s*P[...,None],P[...,None]],-1),x,y))
    r=np.random.default_rng(9); n_=r.normal(size=(H,W+40)); spot=sum(n_[:,i:i+W]*np.exp(-((i-20)/9)**2) for i in range(40)); spot=spot/spot.std(); sprout=green*np.array([.70,.86,.60])   # it comes up in rows
    # Wind: soft bright waves run over the standing crops.
    crops=np.maximum.reduce([inside(p,.5) for p in ([(122,30.5),(190,30.5),(190,41),(112,41)],[(52,42),(78,42),(66,54),(42,51)],[(149,50.5),(187,51.5),(187,70),(145,65)],[(62,60),(87,60),(72,78),(50,76)])]); yellow=smooth(20,90,np.minimum(s[...,0],s[...,1])-s[...,2]); crops=crops*smooth(10,60,s[...,1]-s[...,2])
    g1,g2=noise(3,26,-70,16,churn=1),noise(4,11,-88,18,churn=2)
    dust=[(i%6,r.uniform(),r.uniform(1.,2.2),r.uniform(-1.2,1.2),r.uniform(.6,1.3)) for i in range(84)]
    def f(T):
        w=np.clip(.75*g1(T)+.45*g2(T),-1,1.3); p=(LX-(front-WAY*T))%WAY; q=p+3.5*spot                       # how far behind the last harvester
        a=.92*smooth(52,86,q)*(p<WAY); b=smooth(72,104,q); a=np.where(p>WAY-6,1,a); b=np.where(p>WAY-6,1,b); c=mown*(1-a[...,None])+(sprout*.8+mown*.2)*a[...,None]; c=c*(1-b[...,None])+ripe*b[...,None]
        ground=c*(1+.10*b*w)[...,None]; o=s*(1+.10*crops*w)[...,None]; o+=(crops*np.clip(w,0,1)*5)[...,None]*np.array([1.,1.,.2]); o=o*(1-field[...,None])+ground*field[...,None]
        for i,t0,life,side,size in dust:                         # chaff behind the machines
            t=((T-t0)%1)*10
            if t>=life: continue
            for k in (0,1):
                x=AT[i][0]-WAY*((T-t/10)%1)+k*WAY+4.5; y=AT[i][1]+SL*(x-AT[i][0])+side-.7*t
                if 78<x<194: dots(o,[(x+1.5*t,y,.34*smooth(0,.15,t)*(1-t/life),size*(.6+.5*t))],(226,214,140),field)
        for spr,x,y in cars:
            for k in (0,1):
                dx=-WAY*T+k*WAY
                if not -62<dx<62: continue
                h=sample(spr,X-dx,Y-SL*dx-.25*np.sin(TAU*(30*T)+x)); ok=((X-dx>=0)&(X-dx<W-1)&(Y-SL*dx>=0)&(Y-SL*dx<H-1))*smooth(.05,.6,blur(field,1.)); h=h*ok[...,None]; o=o*(1-h[...,3:])+h[...,:3]
        return o
    return s,f
farming,farming_low,farming_med,farming_high=[(lambda n=n:farm(n)) for n in ('farming','farming_low','farming_med','farming_high')]

def pulse(k,t,on=.45,soft=.14):
    """A lamp that comes on k times a loop, slowly: 0..1."""
    return lambda T:float(smooth(0,soft,np.array((k*T+t)%1))*(1-smooth(on,on+soft,np.array((k*T+t)%1))))
def glowing(o,m,k,col):
    """Light of colour col on the masked part: k is its strength."""
    o+=(m*k)[...,None]*np.asarray(col,float)

def waystation():
    s=load('waystation'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Ships come in from the right, pass behind the station and leave to the left. Each lane runs through its painted ships.
    GOLD,BLUE,ORANGE,WHITE=(255,200,30),(50,120,255),(255,150,30),(150,190,255)
    lanes=[(GOLD,1.25,[(215,62),(200,46),(190,37),(170,21.5),(150,10.5),(140,7.3),(129,5),(112,2.6),(94,3.2),(78,8),(62,16),(48,21.5),(34.5,27),(24,32),(6,42),(-14,54),(-34,66)],[(129,5),(34.5,27)]),
      (BLUE,.95,[(215,72),(200,55),(187,43),(170,29),(150,19),(140,16.4),(128,14.4),(108,11),(88,8),(70,7),(54,9.3),(42,14.5),(30.5,20.4),(20,24.8),(4,33),(-14,43),(-34,55)],[(140,16.4),(30.5,20.4)]),
      (ORANGE,1.,[(215,84),(198,62),(180,45),(158,30),(135,20),(112,15),(90,13),(72,14),(60,17.3),(46.5,23),(34,29.5),(18,38),(2,48),(-14,58),(-34,71)],[(46.5,23)]),
      (WHITE,.9,[(215,95),(198,72),(180,53),(158,36),(135,25),(112,20),(90,18),(72,19),(62,21.5),(48,26),(36,31.5),(20,41),(4,52),(-14,64),(-34,78)],[(48,26)])]
    st=inside([(59,-1),(63,-1),(66,3),(71,4),(77,15),(83,15),(83,19),(80,21),(86,20.5),(90.5,20.5),(90.5,11.5),(93.5,11.5),(93.5,22.5),(102,28),(113,22),(125,21.5),(130,25),(134,19.5),(137.5,19.5),(137.5,22),(131.5,28),(132,35),(119,46),(111,52),(112,60),(112,70),(60,70),(46,64),(46,58),(60,40),(66,33),(57,32.5),(57,30),(65,31),(63.5,18),(60,9)],0)>.5
    clean=np.zeros((H,W)); TAIL=80.; ships=[]
    for col,w,pts,at in lanes:
        c=curve(pts); d,q=along([tuple(v) for v in c]); k=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
        clean=np.maximum(clean,((d<3.4)|np.any([np.hypot(LX-a,LY-b)<9 for a,b in at],0))*1.); ships.append((np.asarray(col,float),w,d,q,k[-1],[k[np.argmin(np.hypot(c[:,0]-a,c[:,1]-b))] for a,b in at]))
    clean*=(~st)&(LY<48); clean*=1-((LX>150)&(LX<162)&(LY>28)&(LY<38)); sky=fill(s,np.maximum(clean,(blur(((lum>58)|st)*1.,.8)>.1)*(LY<52)*(LX>54)*(LX<142))); sky=s*(1-clean[...,None])+sky*clean[...,None]; free=1-blur(st*1.,.4)
    # The freighter's engine: the burn at the nozzle flickers and its light runs down the long trail.
    noz=(133.5,72.); b=beat(5,(7,11,17,29)); slow=beat(6,(2,3,5)); away=np.maximum(134.5-LX,0); mid=np.interp(LX,[0,60,110,134],[89.5,81.5,74,72.3]); band=1-smooth(4.6,7.4,np.abs(LY-mid)); trail=band*smooth(18,60,B-R)*(1-smooth(133,135.5,LX))*(1-smooth(150,200,R))*(1-inside([(79,60),(90,60),(116,60),(117,84),(114,96),(100,96),(82,92),(80,80)],.6)*(1-smooth(70,110,B)*(LX>113)))
    run=stream(31,84.,(2,3,5,7)); wob=noise(32,9,-60,6,churn=2); burn=np.exp(-(away/13)**2)*trail; L=lamps(s,[(137,50.6,3,0),(54.5,77.6,3,.35),(85,88.6,3,.7)])
    W1,W2=beat(8,(2,3)),beat(9,(2,5))
    def f(T):
        o=sky.copy()
        for col,w,d,q,Lp,at in ships:
            for p0 in at:
                e=(p0+T*Lp)%Lp-q                          # e > 0 is behind the engine
                core=np.exp(-(d/(1.25*w))**2-(e/(3.4*w))**2); halo=np.exp(-(d*d+e*e)/(2*(4.2*w)**2)); tr=np.exp(-(d/(1.05*w))**2)*np.exp(-np.maximum(e,0)/34)*(e>0)*(1-smooth(TAIL-25,TAIL,e)); hull=np.exp(-(d/(1.05*w))**2)*smooth(1.5,4,-e)*(1-smooth(8*w,15*w,-e))
                o+=(free*hull*.5)[...,None]*np.array([170,155,165.])+(free*(.55*tr+.18*halo))[...,None]*col+(free*core)[...,None]*(col*.9+[30,45,20])
        k=.10*b(T)+.05*slow(T); o*=(1+trail*(.17*run(away,T)+.08*wob(T))+burn*k*1.6)[...,None]; glowing(o,burn,.22*max(b(T)+.4,0),(70,120,150))
        lights(o,[(106.5,59.5,4.5,.10,W1),(86,68,4.5,.10,W2)],T); L(o,T); return o
    return s,f

def techmining():
    s=load('techmining'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5; SEC=8.
    # The cutting light flares unevenly, lights what stands around it and throws sparks; dust drifts through the headlights.
    cx,cy=73.,62.; far=np.hypot((LX-cx),(LY-cy)*1.15); near=np.exp(-(far/21)**2)*smooth(18,70,lum); wide=np.exp(-(far/46)**2)*smooth(14,60,lum)*(1-near); hot=smooth(150,240,lum)*np.exp(-(far/17)**2)
    b=beat(3,(5,9,16,23)); g=beat(4,(2,3,5)); fl=lambda T:.5*b(T)+.6*g(T)
    cone=inside([(133,34),(124,33),(98,33),(66,40),(62,54),(100,60),(134,52)],3.)*smooth(20,60,lum)*(1-smooth(190,235,lum)); d1=noise(7,15,-52,7,churn=2); d2=noise(8,6.5,-66,10,churn=3)
    L=lamps(s,[(5,34,2,.0),(23.5,39.5,2,.88),(40.4,39.5,2,.76),(61,41,2,.64),(95,42.5,2,.52),(6.5,82,2,.40)],3.6); head=beat(6,(3,4,7)); r=np.random.default_rng(12); S=[]
    for i in range(110):
        T0=(i+r.uniform())/110
        if r.uniform()<.35+.5*fl(T0): an=r.uniform(-2.9,-.25); v=r.uniform(20,44); S.append((T0,cx+r.uniform(-6,6),66+r.uniform(-2,2),v*np.cos(an),v*np.sin(an),r.uniform(.45,.95)))
    motes=[(r.uniform(70,126),r.uniform(38,54),r.uniform(-14,-5),r.uniform(-4,3),r.uniform(),r.uniform(.3,.6),r.uniform(.25,.5)) for _ in range(26)]
    panel=(1-inside([(63.5,57),(67,55.5),(80,55.5),(81.5,61),(78,66),(76,68),(76,84),(72,84),(72,68),(66,65)],.4))*(LY<90)      # they fly behind the lamp
    def f(T):
        o=s.copy(); k=fl(T); o*=(1+(.20*near*(1-hot)+.15*wide)*k)[...,None]; glowing(o,near*(1-hot),14*max(k,0)/14,(12,13,16)); 
        o*=(1+cone*(.17*d1(T)+.10*d2(T))+.05*cone*head(T))[...,None]
        dots(o,[(x+vx*u,y+vy*u,a*smooth(0,.25,u)*(1-smooth(.6,1,u)),.45) for x,y,vx,vy,t0,life,a in motes for u in [((T-t0)%1)/life] if u<1],(235,225,240),smooth(35,80,lum))
        pts=[]
        for T0,x,y,vx,vy,life in S:
            t=((T-T0)%1)*SEC
            if t<life:
                for lag,a in ((0,1.),(.03,.55),(.06,.25)): z=max(t-lag,0); pts.append((x+vx*z,y+vy*z+26*z*z,a*(1-smooth(.5,1,t/life)),.5))
        dots(o,pts,(255,226,168),panel); L(o,T); return o
    return s,f

def orbital_works():
    s=load('orbital_works'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5; SEC=12.
    # The small arm at the top left reaches for the ship, welds its side in three places and goes back. Sparks come only from where it welds.
    arm=inside([(24.6,.6),(30,.8),(33.4,3.8),(33.4,7.6),(44.6,7.6),(46,11),(48.5,12.8),(52.3,12.8),(52.3,16.3),(46,16.4),(43.4,15.4),(43,19.2),(41,21.4),(41.4,22.4),(45.4,23.6),(45.4,25.4),(42,25.4),(38.4,23.4),(34,22.6),(30.6,18.4),(28.8,17),(27.6,18.8),(22,17.4),(18.6,15),(18.6,12),(20.4,10.4),(18.6,10),(18.6,7.6),(20.4,6.4),(20.4,3.6),(24.6,3.4)],.3)
    body=np.concatenate([s*arm[...,None],arm[...,None]],-1); m=blur(arm,.5)>.05
    plate=inside([(34.5,24.5),(35.2,12.5),(44,9.6),(50.5,12.6),(52.3,24),(46.5,29.3)],.4); tan=(R-B>38)&(lum>70)&(plate>.5)&~m; hole=s.copy()      # what the arm hides: the gold plate and dark space
    near=np.stack([blur(s[...,c]*tan,5)/np.maximum(blur(tan*1.,5),1e-4) for c in range(3)],-1); dark=np.array([6,6,14.]); hole=np.where(m[...,None],near*plate[...,None]+dark*(1-plate[...,None]),s)
    KEY=[(0,0,0),(.05,0,0),(.15,4,6),(.30,4,6),(.345,3,3),(.39,7,3),(.54,7,3),(.585,6,0),(.63,9,0),(.77,9,0),(.90,0,0),(1.,0,0)]      # it stands on whole pixels while it welds: sharp
    def place(T):
        T%=1
        for (t0,a0,b0),(t1,a1,b1) in zip(KEY,KEY[1:]):
            if T<=t1: u=(T-t0)/(t1-t0); u=u*u*(3-2*u); return a0+(a1-a0)*u,b0+(b1-b0)*u
    arc=beat(20,(37,53,71)); slow=beat(21,(9,13,22)); up=lambda T,a,b:float(smooth(a,a+.012,np.array(T))*(1-smooth(b-.012,b,np.array(T))))
    def on(T): T%=1; return max(up(T,.155,.295),up(T,.395,.535),up(T,.635,.765))*(.80+.14*arc(T)+.10*slow(T))
    r=np.random.default_rng(5); SP=[]
    for i in range(150):
        T0=(i+r.uniform())/150
        if on(T0)>.3: an=np.deg2rad(r.uniform(75,175)); SP.append((T0,an,r.uniform(10,24),r.uniform(.16,.42)))      # down and back, away from the hull
    row=[(106,1),(111.5,7.7),(115.3,13.4),(128,29.2),(132.2,36.6),(137.3,45.2)]; run=[(x,y,2.2,.75,(lambda T,i=i:2*pulse(3,-i/7,.16,.12)(T)-.45)) for i,(x,y) in enumerate(row)]
    amber=[(x,y,1.3,.85,(lambda T,t=t:2*pulse(2,t,.5,.12)(T)-1.)) for x,y,t in [(49.5,4,0),(55.6,10.4,.1),(61.5,11.5,.2),(66.5,11.5,.3),(141.5,6.7,.5),(161,35.5,.65),(52,78.5,.55),(60,82.5,.65),(67.5,84.5,.75)]]
    jet=smooth(60,150,R-B)*(LX<37)*(LX>27)*(LY>74)*(LY<88); jb=beat(9,(5,11,17)); tip=(48.5,20.5); WELD=[(.155,.295,4,6),(.395,.535,7,3),(.635,.765,9,0)]
    def f(T):
        o=hole.copy(); lights(o,run+amber,T); o*=(1+.28*jet*jb(T))[...,None]; dx,dy=place(T); k=on(T)
        
        for t0,t1,wx,wy in WELD:                              # the welded spot glows orange and cools
            hot=float(smooth(t0+.02,t1,np.array(T))*(1-smooth(t1+.01,t1+.17,np.array(T)))); w=np.exp(-(np.hypot(LX-tip[0]-wx,LY-tip[1]-wy)/1.7)**2)*hot; o=o*(1-w[...,None])+np.array([255,120,25.])*w[...,None]
        h=sample(body,X-dx,Y-dy); o=o*(1-h[...,3:])+h[...,:3]
        if k>.01:
            x,y=tip[0]+dx,tip[1]+dy; d=np.hypot(LX-x,LY-y); lit=o.mean(-1); o*=1+(k*np.exp(-(d/11)**2)*(.35+.65*smooth(20,90,lit))*(1-smooth(150,230,lit)))[...,None]*np.array([.15,.45,.9]); o*=1-(min(k,1)*np.exp(-(d/6.5)**2)*smooth(110,220,lit))[...,None]*np.array([.62,.30,0]); glowing(o,np.exp(-(d/4)**2)*(1-smooth(120,220,lit)),k*.5,(70,140,255)); glowing(o,np.exp(-(d/1.7)**2),k*1.6,(230,240,255))
        pts=[]
        for T0,an,v,life in SP:
            t=((T-T0)%1)*SEC
            if t<life:
                x0,y0=place(T0)
                for lag,a in ((0,1.),(.03,.5),(.06,.22)): z=max(t-lag,0); pts.append((tip[0]+x0+v*z*np.cos(an),tip[1]+y0+v*z*np.sin(an),.85*a*(1-smooth(.4,1,t/life)),.45))
        dots(o,pts,(255,205,120)); return o
    return s,f

PINK=np.array([.62,1.45,.95])       # a dimmer pink lamp turns redder, not grey
def coil(pts,wide,seed,length,waves=(3,4,6)):
    """A hose: how much each pixel belongs to it, and the fuel that is pumped along."""
    d,q=along(pts); st=stream(seed,length,waves); return 1-smooth(wide*.75,wide*1.15,d),q,st
def fuel_production():
    s=load('fuel_production'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    pink=smooth(20,70,R-G)*smooth(-10,40,B-G); red=smooth(40,100,R-B)*smooth(30,90,R-G)
    ORBS=[(94.5,27.5,7,0),(104,26.5,7,.12),(111.5,33.5,11,.24),(145,33,14,.42)]; hoses=[coil([(145,-3),(150,12),(157,30),(161,48)],8.,61,30.),coil([(159,59),(150,66),(141,74)],8.,62,24.)]
    # The small arm: it turns at its shoulder, reaches down to the bench, works there and goes back.
    px,py=64.,6.5; arm=inside([(66,9),(70,8.5),(76,10),(80,17),(80.5,26),(77.5,29),(75.5,33),(81.5,38),(81.5,41.5),(71,42),(70.5,37.5),(66,34),(65.6,24),(70,18.5),(68,14),(65,12)],.35)*1.; body=np.concatenate([s*arm[...,None],arm[...,None]],-1); hole=fill(s,(blur(arm,.6)>.04)*1.)
    def reach(T):
        a=float(smooth(.05,.20,np.array(T))*(1-smooth(.62,.78,np.array(T)))); return a*(-6.5+1.1*np.sin(TAU*6*T)*float(smooth(.2,.25,np.array(T))*(1-smooth(.55,.6,np.array(T)))))
    amber=[(39.5,57,2.6,.55,pulse(2,0)),(53,53.6,2.6,.55,pulse(2,-.14)),(84.5,49.5,2.6,.55,pulse(2,-.28)),(108,49.4,4.5,.5,pulse(2,-.42))]; green=[(132.5,49,3.,.55,(lambda T:pulse(2,.1,.55)(T)-.75))]; b=beat(3,(5,9,14))
    lamp=np.exp(-(((LX-77.5)/4)**2+((LY-37.5)/3.5)**2)); win=np.exp(-(((LX-164)/6)**2+((LY-58)/4.5)**2))
    def f(T):
        o=s.copy(); a=np.deg2rad(reach(T)); lift=1.6*reach(T)/-6.5; o=o*(1-arm[...,None])+hole*arm[...,None]
        x,y=LX-px,LY-py-lift; h=sample(body,px+x*np.cos(a)+y*np.sin(a)-.5,py-x*np.sin(a)+y*np.cos(a)-.5); u,v=77.5-px,37.5-py; gx,gy=px+u*np.cos(a)-v*np.sin(a),py+u*np.sin(a)+v*np.cos(a)+lift; on=float(smooth(.17,.24,np.array(T))*(1-smooth(.56,.62,np.array(T))))
        o=o*(1-h[...,3:])+h[...,:3]; o*=(1-.45*(1-on)*np.exp(-(((LX-gx)/4.5)**2+((LY-gy)/4)**2)))[...,None]; glowing(o,np.exp(-(np.hypot(LX-gx,LY-gy)/6.5)**2),on*(.22+.10*b(T)),(20,190,50))
        for x,y,z,t in ORBS:
            k=np.sin(TAU*(2*T-t)); d=np.hypot(LX-x,LY-y); o*=1+(k*(.30*pink*np.exp(-(d/z)**2)+.13*np.exp(-(d/(2*z))**2)*smooth(6,30,R-G)))[...,None]*(PINK if k<0 else 1.)
        for m,q,st in hoses: w=st(q,T); o*=(1+.30*m*red*w)[...,None]; glowing(o,m*red,.20*np.clip(w,0,1.5),(120,60,40))
        lights(o,[(x,y,z,k,(lambda T,p=p:p(T)-.5)) for x,y,z,k,p in amber]+green,T); return o
    return s,f
def advanced_fuel_production():
    s=load('advanced_fuel_production'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    pink=smooth(20,80,R-G)*(LX<95)*(LY<52); ORBS=[(5,26.5,6,0),(12.5,28,8,.1),(27,29,9,.2),(41,28.5,7,.3),(48.5,26,6,.4)]; floor=smooth(25,90,R-G)*smooth(-15,30,B-G)*(LX<46)*(LY>66)*(LY>64+.62*(LX-8)); fl=stream(71,60.,(2,3,5))
    hoses=[coil([(171,-3),(161,10),(154,22)],8.,72,26.),coil([(164,28),(166,42),(168,56)],8.,73,26.),coil([(168,66),(160,78),(154,84)],8.,74,24.)]; metal=smooth(30,90,R-B)
    # The gripper slides out of its sleeve, holds the tank and slides back.
    rod=inside([(104.0,79.5),(107,77.3),(118,78),(126,78.6),(132,78.4),(132,86),(120,87),(108,87.4),(104.3,85)],.35); body=np.concatenate([s*rod[...,None],rod[...,None]],-1); hole=s.copy(); m_=inside([(102,77),(106,75),(118,75.5),(132,76),(132,90.5),(118,91.5),(105,91),(102,88)],0)>.5
    for i in range(W):
        j=np.where(m_[:,i])[0]
        if len(j): a,b=max(j[0]-1,0),min(j[-1]+1,H-1); hole[j,i]=s[a,i]+(s[b,i]-s[a,i])*((j-a)/(b-a))[:,None]
    out=lambda T:9.5*float(smooth(.08,.24,np.array(T))*(1-smooth(.62,.78,np.array(T))))
    L=lamps(s,[(17,20,2,0),(2.8,21.8,2,.2),(29.5,20.5,2,.4),(54.5,23.2,2,.6)]+[(30.5,68.4,3,.0),(40.5,70.6,3,.15),(50.5,73,3,.3),(63.5,75.8,3,.45)],2.2); g=[(147.3,36,3.,.55,(lambda T:pulse(3,0,.55)(T)-.75)),(163.7,90,1.8,.6,(lambda T:pulse(3,.5,.5)(T)-.75))]
    def f(T):
        d=out(T); u=X-d*(1-smooth(118,132,X)); o=hole.copy()*(m_&(LX<131))[...,None]+s*(~(m_&(LX<131)))[...,None]; h=sample(body,u,Y)*(LX<131)[...,None]; o=o*(1-h[...,3:])+h[...,:3]
        for x,y,z,t in ORBS: k=np.sin(TAU*(2*T-t)); r=np.hypot(LX-x,LY-y); o*=1+(k*(.28*pink*np.exp(-(r/z)**2)+.13*pink*np.exp(-(r/(2.2*z))**2)))[...,None]*(PINK if k<0 else 1.)
        w=fl(LX*.86+LY*.5,-T); o*=(1+.24*floor*w)[...,None]
        for m,q,st in hoses: w=st(q,T); o*=(1+.30*m*metal*w)[...,None]; glowing(o,m*metal,.14*np.clip(w,0,1.5),(120,70,35))
        lights(o,g,T); L(o,T); return o
    return s,f

def batteries(name,sky_):
    s=load(name); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The guns charge one after another: the red light at each base swells, burns, and sinks again.
    red=smooth(25,80,R-np.maximum(G,B))*smooth(-12,8,24-np.maximum(G,B)+.18*R)*(LY>66); GUNS=[((100,86),30,17,0.,1.),((137,76),20,8,.30,.9),((160,70.5),11,5,.55,.85)]
    def charge(T,t): u=(T-t)%1; return float(smooth(0,.36,np.array(u))*(1-smooth(.47,.72,np.array(u))))
    b=beat(3,(11,17,29)); part=[np.exp(-(((LX-x)/w)**2+((LY-y)/h)**2)**2) for (x,y),w,h,t,k in GUNS]; spread=[np.exp(-(((LX-x)/(w*1.15))**2+((LY-y+h*.3)/(h*1.5))**2)) for (x,y),w,h,t,k in GUNS]
    if sky_:
        gun=[[(37,34),(44,25),(45,21),(50,17),(58,19),(64,25.5),(70,26),(92,53),(93,66),(99,72),(97,80),(60,80),(50,70),(50,65),(56,62),(58,57)],[(104,47),(109,40),(113,36),(117,40),(120,42),(124,42),(136,59),(137,68),(130,72),(116,68)],[(140,57),(142,50),(145,49),(150,52),(159,62),(160,70),(148,68)],[(160,58),(162,53.5),(166,56),(166,61)],[(166,54),(170,52.5),(172,57),(173,61)]]
        front=np.maximum.reduce([inside(p,0)>.02 for p in gun]); front=blur(front*1.,.9)>.08; air=fill(s,front*1.,500); ground=inside([(-2,43),(8,44.2),(22,44.5),(38,49),(50,52),(60,54.5),(92,54.3),(108,55),(126,54),(144,57),(158,55),(168,51),(176,46),(192,40),(192,98),(-2,98)],0)>.5
        op=(1-blur(ground*1.,1.6))*(1-smooth(30,54,LY)*.55); see=np.where(front,0,1.)*(~ground); wx=lambda:None; lift=noise(8,26,-10,0,churn=1)
    else: L=lamps(s,[(163,28.7,3,0),(167.5,32.3,3,.3),(189,20.5,3,.6)],2.)
    YEL=[(4.4,69.4,2,.4,beat(21,(2,5,7))),(19.4,69.4,1.6,.4,beat(22,(3,4,7))),(31.3,69.4,1.6,.4,beat(23,(2,3,8))),(39.4,69.4,1.4,.4,beat(24,(3,5,6)))]+([(x,68.5,1.2,.4,beat(25+i,(2,3,5,7))) for i,x in enumerate((98.5,103,108.5,140.7))] if sky_ else [(98.5,68.5,1.2,.4,beat(25,(2,5))),(103,68.5,1.2,.4,beat(26,(3,4))),(169.5,83.5,1.5,.4,beat(27,(2,3))),(177.5,84.7,1.4,.4,beat(28,(3,5))),(185.5,73.3,1.4,.4,beat(29,(2,7)))])
    def f(T):
        o=s.copy()
        if sky_:                                              # clouds: two copies of the sky drift on and take over from each other
            a=0
            for h in (0.,.5):
                u=(T+h)%1; near=1.15-.75*smooth(0,52,LY); dx=-18*(u-.5)*near; a=a+sample(air,X-dx,Y+.8*lift(T)*near+1.5*(u-.5))*(.5-.5*np.cos(TAU*u))
            gap=op*see; o=o*(1-gap[...,None])+a*gap[...,None]
        for (g,w,h,t,k),m,sp in zip(GUNS,part,spread):
            c=charge(T,t); c=c*(1+.10*b(T)*c)*k; o*=(1+red*m*(1.5*c-.42))[...,None]; glowing(o,red*m,.55*c,(120,34,12)); o*=(1+sp*(1-red)*.45*c*np.array(1.))[...,None]; glowing(o,sp*(1-red)*smooth(50,72,LY)*((.35 if sky_ else 0)+.65*smooth(8,45,lum)),.32*c,(125,14,8))
        lights(o,YEL,T)
        if not sky_: L(o,T)
        return o
    return s,f
heavy_batteries=lambda:batteries('heavy_batteries',True)
heavy_batteries_orbital=lambda:batteries('heavy_batteries_orbital',False)

def wavy(v): return .5-.5*np.cos(TAU*v)
def planetary_shield():
    s=load('planetary_shield'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Ripples start where the light breaks through and run outwards over the shield's pattern, flattened like the shield itself.
    cx,cy=109.,46.; top=np.interp(LX,[0,40,90,130,160,190],[10.5,7,6,8.5,13,20.5]); low=np.interp(LX,[0,30,60,90,125,150,190],[56,52.5,50.5,51,54,57,68])
    shell=smooth(-3,4,LY-top)*(1-smooth(-2,2,LY-low)); r=np.hypot(LX-cx,(LY-cy)*1.55); red=smooth(8,70,R)*(1-smooth(90,200,np.minimum(G,B))); wob=noise(3,34,0,0,churn=1); fade=smooth(6,26,r)*(1-.45*smooth(60,125,r))
    core=smooth(110,235,np.minimum(G,B))*(LY<low+2); b=beat(4,(2,3,5)); edge=np.exp(-((LY-top-1.5)/2.6)**2)
    def f(T):
        o=s.copy(); ph=(r+1.3*wob(T))/44.; w=((ph-3*T)%1); ring=np.where(w>.5,smooth(.62,.93,w)*(1-smooth(.93,1.,w)),0.); k=shell*red*fade
        o*=(1-.07*k)[...,None]; o*=(1+.62*k*ring)[...,None]; glowing(o,k*ring,.38,(95,14,16)); glowing(o,edge*smooth(20,90,R)*ring*fade,.32,(110,14,24))
        glowing(o,(1-core)*np.exp(-(r/24)**2)*shell,.10*(1+b(T)),(150,90,95)); return o
    return s,f

def cryorevival():
    s=load('cryorevival'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The surgeon's arm: its head swings and dips while the forearm and the cable give way. Nothing around it moves.
    head=np.hypot(np.maximum(np.abs(LX-104.5)-6,0),np.maximum(np.abs(LY-26)-9,0)); w=1-smooth(0,11,head); w*=(1-smooth(111,115.4,LX)*smooth(17,21,LY))*smooth(80,93,LX)*(1-smooth(37,42,LY)); w=blur(w,.8)*(1-smooth(113.5,115.5,LX)*(LY>24))
    def go(T): return 2.6*np.sin(TAU*T)+1.5*np.sin(TAU*3*T+1.),2.2*np.sin(TAU*2*T+.6)+1.*np.sin(TAU*5*T)
    eye=np.exp(-(np.hypot(LX-108,LY-26.5)/2.)**2); eg=pulse(4,.1,.4)
    bars=smooth(90,170,B)*(LX>9.5)*(LX<15.5)*(LY<78.5); speak=np.hypot(LX-170.6,LY-11); sb=pulse(4,0,.35,.2); pod=np.exp(-(((LX-49)/9)**2+((LY-47)/13)**2))*smooth(60,150,lum); br=lambda T:np.sin(TAU*2*T)
    panel=inside([(171,38),(182,27),(186,25),(178,45),(172,52)],.5)*smooth(0,30,G-R); lampy=[(33.5,61.8,1.8,.5,(lambda T:2*pulse(2,.3,.5)(T)-1.2)),(186,94,2.,.5,(lambda T:2*pulse(2,.8,.5)(T)-1.2))]
    mist=noise(8,9,3,-16,churn=2); tank=inside([(97,45),(126,45),(126,60),(114,60),(108,55),(97,54)],.8); liquid=noise(12,10,14,3,churn=2)
    def f(T):
        dx,dy=go(T); o=s.copy(); o[...]=sample(s,X-dx*w,Y-dy*w); e=np.exp(-(np.hypot(LX-108-dx,LY-26.5-dy)/3.2)**2); k=eg(T); o*=(1-.5*(1-k)*np.exp(-(np.hypot(LX-108-dx,LY-26.5-dy)/1.6)**2))[...,None]; glowing(o,e,.36*k,(200,20,15))
        o*=(1+bars*(.42*np.maximum(np.cos(TAU*(LY/39.-2*T)),-1)-.18))[...,None]; q=sb(T); o*=(1+np.exp(-(speak/4.5)**2)*(.75*q-.38))[...,None]; glowing(o,np.exp(-(speak/7)**2),.22*q,(20,150,140))
        o*=(1+pod*(.10*br(T)+.10*mist(T)))[...,None]; o*=(1+tank*.10*liquid(T))[...,None]; o*=(1+panel*.22*np.sign(np.sin(TAU*(LY/5.-3*T)))*smooth(.2,.6,np.abs(np.sin(TAU*(LY/5.-3*T)))))[...,None]; lights(o,lampy,T); return o
    return s,f

def military(name,burn):
    s=load(name); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # A red beacon turns inside the dropship's hold; its engines warm up, run and cool down again.
    hold=inside([(103,55),(153,54),(155,62),(155,74),(147,80),(118,84),(108,80),(102,70)],1.2); red=smooth(20,90,R-G)*hold; around=np.exp(-(((LX-128)/36)**2+((LY-74)/17)**2))*smooth(10,60,R-B)*(1-hold)*(LX>88)
    ENG=[(100.5,24,4.6),(148,24.2,4.6),(109.6,27.6,2.7),(139.8,28,2.2),(156.6,27.2,2.7)]; pow_=lambda T:float(smooth(.12,.52,np.array(T))*(1-smooth(.74,.98,np.array(T)))); jit=beat(6,(17,23,31)); door=inside([(28,42),(69,38),(69,60),(28,60)],1.)*smooth(60,140,R-B); db=beat(5,(2,3,7)); swirl=noise(14,5,0,-9,churn=3)
    LAMPS=[(99.5,53,2.,.18,beat(21,(3,5,9))),(155,53,2.,.18,beat(22,(3,4,11))),(96,59.5,1.6,.18,beat(23,(2,7,9))),(160.5,58.5,1.6,.18,beat(24,(3,8,10)))]; pinks=[(157,13,4.5,.16,(lambda T:2*pulse(3,0,.4,.2)(T)-1.)),(168,13.5,4,.16,(lambda T:2*pulse(3,.5,.4,.2)(T)-1.)),(83.5,21.3,1.8,.5,(lambda T:2*pulse(2,.2,.5)(T)-1.3))]
    def f(T):
        o=s.copy(); a=TAU*4*T; c=np.cos(a); x=128+34*np.sin(a); face=np.clip(c,0,1); k=face*np.exp(-((LX-x)/17)**2)             # facing us it sweeps left to right, then shines on the back wall
        o*=(1+red*(-.34+1.0*k+.22*(1-face)))[...,None]; glowing(o,red*k,.5,(120,16,14)); o*=(1+around*(.55*k-.10))[...,None]
        p=pow_(T)
        for x0,y0,r0 in ENG:
            d=np.hypot(LX-x0,LY-y0); m=1-smooth(r0-1.4,r0+.4,d); q=p*(1+.07*jit(T)+.10*swirl(T)); glowing(o,m*(.55+.45*np.exp(-(d/(.6*r0))**2)),q*1.0,burn); glowing(o,np.exp(-(d/(1.8*r0))**2)*smooth(15,70,lum),.22*q,burn)
        o*=(1+door*.07*db(T))[...,None]; lights(o,LAMPS+pinks,T); return o
    return s,f
military_base=lambda:military('military_base',(255,140,50))
military_base_orbital=lambda:military('military_base_orbital',(90,160,255))

def lions_guard():
    s=load('lions_guard'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Three banners hang from the top. A slow draught bends them: the wave starts above and grows on its way down, its folds catch the light.
    BAN=[((139.2,135.5,142.2),(137,133.2,141.4),.0,72.5),((149.6,145.2,154),(149,143.2,154.4),.33,70.),((164,158.4,170.4),(165,157.6,173.4),.62,67.5)]
    def f(T):
        o=s.copy(); dx=np.zeros((H,W)); lit=np.zeros((H,W))
        for (c0,l0,r0),(c1,l1,r1),ph,end in BAN:
            v=np.clip(LY/end,0,1); l=l0+(l1-l0)*v; r=r0+(r1-r0)*v; m=smooth(-1.6,.2,LX-l)*(1-smooth(-.2,1.6,LX-r))*(1-smooth(end-1.2,end+.6,LY)); amp=.1+1.15*v**1.5; q=TAU*(v*.8-2*T+ph)
            dx+=m*amp*(np.sin(q)+.25*np.sin(TAU*(v*1.6-3*T+ph*2))); lit+=m*(.05+.10*v)*np.cos(q+1.1*(LX-l)/(r-l)*TAU*.5)
        o=sample(s,X-dx,Y); o*=(1+lit*(lum>18))[...,None];
        cy=inside([(179,80),(194,80),(194,95),(181,95)],.6); o*=(1+cy*smooth(60,160,B)*(-.14+.16*cb(T)+.07*np.sin(TAU*(LY/6.-4*T))))[...,None]; glowing(o,np.exp(-(np.hypot(LX-187,LY-86)/11)**2)*(1-cy),.10*(1+cb(T)),(40,120,120)); L(o,T); return o
    cb=beat(4,(3,5,8)); L=lamps(s,[(113.5,51.2,2,.0),(118,17.8,2,.25),(121,17,2,.25),(119.5,5.8,2,.5),(110.5,35.2,2,.75)],2.)
    return s,f

def spots(m):
    """Splits a mask into its separate spots (pixels that touch side by side): a list of index arrays."""
    m=m.copy(); out=[]
    for y,x in zip(*np.where(m)):
        if not m[y,x]: continue
        m[y,x]=False; st=[(y,x)]; got=[]
        while st:
            a,b=st.pop(); got.append((a,b))
            for c,d in ((a-1,b),(a+1,b),(a,b-1),(a,b+1)):
                if 0<=c<H and 0<=d<W and m[c,d]: m[c,d]=False; st.append((c,d))
        out.append(tuple(np.array(got).T))
    return out
def windows(s,m,seed,part,sec,edge=.45,most=6):
    """Lit windows: some of them go dark for a while and come back, each at its own time. m: where windows are."""
    lum=s.mean(-1); dark=np.stack([local(s[...,c],5,22) for c in range(3)],-1); r=np.random.default_rng(seed); items=[]
    for whole in spots(m):
        for i in range(0,len(whole[0]),most):                 # a long row of light is several cabins
            if r.uniform()<part: items.append(((whole[0][i:i+most],whole[1][i:i+most]),r.uniform(),r.uniform(.22,.6)))
    def f(o,T):
        for ix,t,l in items:
            u=((T-t)%1); e=edge/sec; off=float(smooth(0,e,np.array(u))*(1-smooth(l-e,l,np.array(u))))
            if off>0: o[ix]=o[ix]*(1-.88*off)+dark[ix]*.88*off
    return f

def ground_defenses():
    s=load('ground_defenses'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The radar dish really turns: a bowl in three dimensions, drawn small, on the painted mast.
    old=inside([(122.5,36.5),(128,36.5),(136,39),(136.5,42),(134.6,51),(128,53),(122,49)],0)>.05; sky=fill(s,old*1.); K=6; cx,cy,Rd,D=128.6,45.2,7.4,3.6; q,a=np.meshgrid(np.linspace(0,1,46),np.linspace(0,TAU,150)); q=q.ravel(); a=a.ravel(); tilt=np.deg2rad(24); L_=np.array([.62,-.62,.48])
    x0,y0,n,m=118,34,20,22                                    # the box the dish turns in
    def dish(ph):
        u=np.array([np.cos(ph)*np.cos(tilt),-np.sin(tilt),np.sin(ph)*np.cos(tilt)]); v=np.array([-np.sin(ph),0,np.cos(ph)]); w=np.cross(u,v); rad=Rd*q; P=u*(D*q**2-D*.35)[:,None]+v*(rad*np.cos(a))[:,None]+w*(rad*np.sin(a))[:,None]
        nr=u*Rd-(v*np.cos(a)[:,None]+w*np.sin(a)[:,None])*(2*D*q)[:,None]; nr/=np.linalg.norm(nr,axis=1)[:,None]; front=nr[:,2]>0; nn=np.where(front[:,None],nr,-nr); sh=np.clip(nn@L_,0,1); val=np.where(front,26+58*sh,30+78*sh); rimm=q>.95; val=np.where(rimm,val+52,val); col=val[:,None]*np.array([.96,.97,1.06])
        horn=np.linspace(0,1,40)[:,None]*u*(D*2.1); hc=np.where(np.linspace(0,1,40)[:,None]>.82,np.array([[150,150,158.]]),np.array([[62,63,70.]])); P=np.vstack([P,horn-u*D*.3]); col=np.vstack([col,hc]); size=np.r_[np.zeros(len(q)),np.ones(40)]
        im=np.zeros((m*K,n*K,4)); od=np.argsort(P[:,2]); px=((P[:,0]+cx-x0)*K).astype(int); py=((P[:,1]+cy-y0)*K).astype(int)
        for i in od:
            z=2 if size[i]==0 else 3; im[max(py[i]-z,0):py[i]+z,max(px[i]-z,0):px[i]+z,:3]=col[i]; im[max(py[i]-z,0):py[i]+z,max(px[i]-z,0):px[i]+z,3]=1
        im[...,:3]*=im[...,3:]; c=im.reshape(m,K,n,K,4).mean((1,3)); return c
    TURNS=2; F=144//TURNS; ALL=[dish(TAU*i/F) for i in range(F)]
    neck=((LX>=126)&(LX<130)&(LY>=51)&(LY<54)); sky[neck]=s[neck]
    scr=inside([(68,83),(78,86.5),(76,93.5),(66.5,90.5)],.35)*smooth(110,190,R); sp=((LX-68)*.3+(LY-84))/9.; b=beat(3,(5,9,14)); table=inside([(108,79),(110,76),(119,74.5),(120,70),(123,70),(125,75),(145,76.5),(145,79)],.5)*smooth(20,90,R-G); glow=np.exp(-(((LX-72)/17)**2+((LY-86)/11)**2))*smooth(8,60,R-B)*(1-scr); tp=pulse(3,.1,.4,.2)
    L=lamps(s,[(40.5,66.2,2,.0),(48.5,66.2,2,.3),(35.5,66.2,2,.6),(130.5,69.5,3,.1),(133.5,69.5,3,.45)],1.8); r=np.random.default_rng(3); stars=[(x,y,1.,.22,beat(60+i,(2+i%3,5+i%4))) for i,(x,y) in enumerate([(61.5,12),(75,16.5),(41.5,25.3),(124.5,26.8),(148.5,9),(68.5,9.2),(103.5,21),(177.5,28.5),(183.5,28)])]
    def f(T):
        o=sky.copy(); c=ALL[int(round(T*144))%F]; Q=(slice(y0,y0+m),slice(x0,x0+n)); o[Q]=o[Q]*(1-c[...,3:])+c[...,:3]
        line=np.exp(-(((sp-(T*4)%1*1.3+.15)/.13)**2)); o*=(1-scr*(.16-.05*b(T)))[...,None]; glowing(o,scr*line,.8,(60,120,110)); o*=(1+glow*(.10*b(T)))[...,None]; o*=(1+table*(.75*tp(T)-.30))[...,None]; lights(o,stars,T); L(o,T); return o
    return s,f

LEFT=[(1,59.5),(28.5,60),(27,95),(1,95)]; SLANT=[(36.5,59.5),(47,57),(36,92),(29.5,92.5)]
def commerce_(name,screens,seed):
    s=load(name); s0=s; R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The big screens change: every screen has its own programme of coloured pages, wiped in slowly. People in front stay dark.
    clerk=0. if name=='commerce_low' else inside([(78,56),(84,57),(87,64),(86,74),(76,74),(75,64)],.4); shade=np.clip(lum/np.maximum(local(lum,9,85),1),.84,1.08)      # the white coat is no screen
    TINT=np.array([[118,250,246],[140,250,200],[120,205,255],[178,190,255],[255,214,140]],float); bright=smooth(120,185,(G+B)/2)*smooth(-32,-4,B-R+18); r=np.random.default_rng(seed); SC=[]
    for i,(pts,kind) in enumerate(screens):
        m=inside(pts,.35)*(np.maximum(bright,smooth(150,180,lum)) if kind else bright)*(1-clerk); x0,y0=min(p[0] for p in pts),min(p[1] for p in pts); x1,y1=max(p[0] for p in pts),max(p[1] for p in pts); lean=(pts[-1][0]-pts[0][0])/max(pts[-1][1]-pts[0][1],1); u=LX-x0-(LY-y0)*lean; v=LY-y0; hgt=y1-y0; wid=max(pts[1][0]-pts[0][0],3); n=3; order=[0]+list(1+r.permutation(4)[:2]); t0=r.uniform(); pages=[]
        for j in range(n):
            t=TINT[order[j]]; pat=np.zeros((H,W)); k=(j+i+seed)%3
            if kind=='text' and j==0: pat=None
            elif k==0: pat=np.where((v%4<2)&(u>wid*.12)&(u<wid*(.45+.4*np.abs(np.sin(np.floor(v/4)*2.3+j+i)))),-.8,0.)
            elif k==1: pat=-.75*np.exp(-(np.hypot(u-wid*.5,(v-hgt*.42))/(min(wid,hgt)*.28))**4)+np.where((v>hgt*.78)&(v<hgt*.88)&(u>wid*.2)&(u<wid*.8),-.7,0)
            else: pat=np.where((u>wid*.1)&(u<wid*.9)&((u%4)<2.6)&(v>hgt*(.35+.4*np.abs(np.sin(np.floor(u/4)*1.9+j+i))))&(v<hgt*.9),-.75,0.)
            if pat is not None: pat=blur(pat,.55)
            glow_=np.exp(-(((u-wid*.5)/(wid*.62))**2+((v-hgt*.45)/(hgt*.55))**2)); pages.append((t,pat,glow_))
        SC.append((m,u,v,hgt,pages,t0,kind,(x0+x1)/2,(y0+y1)/2,max(wid,hgt),r.integers(3,5)))
    spill=smooth(14,60,lum)*(1-smooth(150,200,lum))
    def f(T):
        o=s0.copy(); base=s0.copy()
        for m,u,v,hgt,pages,t0,kind,cx,cy,big,spd in SC:
            p=((T+t0)%1)*len(pages); j=int(p); w=p-j; w=np.clip((w-.80)/.20,0,1); w=w*w*(3-2*w); a=[]; Z=[]
            for t,pat,gl in (pages[j],pages[(j+1)%len(pages)]):
                if pat is None: img=base; tint=t                 # the painted page with its rows of text
                else: deep=(t/255)**1.6*np.array([120,165,180.]); q=(-pat)[...,None]; pale=t*(1-.72*gl[...,None])+255*.72*gl[...,None]; img=(pale*(1-q)+deep*q)*shade[...,None]; tint=t
                a.append(img); Z.append(tint)
            edge=smooth(-.06,.06,(w*1.12-.06)-v/hgt)[...,None]; page=a[0]*(1-edge)+a[1]*edge; M=m[...,None]; o=o*(1-M)+page*M; o*=(1-M*.10*np.exp(-((v/hgt-(w*1.12-.06))/.05)**2)[...,None]*(0<w<1))
            tone=(Z[0]*(1-w)+Z[1]*w)/TINT[0]; reach=np.exp(-(np.hypot(LX-cx,LY-cy)/(big*.9))**2)*spill*(1-m)*.12; o*=1+reach[...,None]*(np.clip(tone,.8,1.8)-1)
        return o
    return s,f
_E=[(62.5,47),(81.5,47),(81,72),(62.5,72)]; _F=[(83.5,48),(95.5,46),(89,71),(80.5,71)]; _C=[(68.5,36),(84.5,36),(84.5,47),(68,47)]; _I=[(95.5,33),(118.5,33),(118.5,49),(95.5,49)]
commerce=lambda:commerce_('commerce',[(LEFT,'text'),(SLANT,'text'),(_C,''),([(87.5,37),(94,35),(90,47),(84.5,47)],''),(_E,''),(_F,''),([(104.5,22),(114.5,22),(114.5,31),(104.5,31)],''),(_I,'')],1)
commerce_low=lambda:commerce_('commerce_low',[(LEFT,'text'),(SLANT,'text'),(_E,''),(_F,''),(_I,'')],2)
commerce_high=lambda:commerce_('commerce_high',[(LEFT,'text'),(SLANT,'text'),([(20,43.5),(42,43.5),(40,59),(19.5,59)],''),([(47,42),(58,39),(50,57),(43.5,57)],''),([(64.5,26.5),(77.5,26.5),(77.5,37.5),(64.5,37.5)],''),([(80.5,26.5),(93.5,26.5),(93,38),(80.5,38)],''),(_C,''),(_E,''),(_F,''),([(101,16),(120,16),(117,32),(100,32)],''),(_I,'')],3)

def population_(name,crowd,people,seed,part):
    s=load(name); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5; mn=s.min(-1)
    # Windows in the towers go dark and come on again. Far down the crowd stirs: everybody shifts a little, on their own.
    lit=(lum-local(lum,7,30)>62)&(lum>118)&(LY<36)&(LX<181)&(B-R<52); front=np.zeros((H,W))
    for p in people: front=np.maximum(front,inside(p,0))
    lit&=front<.05; win=windows(s,lit,seed,part,10.)
    area=inside(crowd,1.6); r=np.random.default_rng(seed); cells=[]
    fx,fy=noise(seed+1,7,0,0,churn=3),noise(seed+2,8,0,0,churn=3); slow=noise(seed+3,30,18,0,churn=1)
    def f(T):
        g=area*(.55+.45*np.clip(slow(T),-1,1)); o=sample(s,X-1.05*g*fx(T),Y-.55*g*fy(T)); o=np.where((area>.004)[...,None],o,s); win(o,T); return o
    return s,f
MAN=[(74,20),(84,17.5),(91,24),(92,36),(86,40),(97,56),(68,58),(66,40),(71,30)]
population=lambda:population_('population',[(121,59),(180,59),(178,77),(171,82),(186,95),(121,95),(117,76)],[MAN,[(26,23),(38,22),(38,36),(26,36)],[(52,26),(62,26),(62,36),(52,36)],[(0,24),(5,24),(12,46),(0,46)]],11,.5)
population_low=lambda:population_('population_low',[(129,55),(162,54),(157,72),(152,83),(145,95),(127,95),(129,72)],[MAN],12,.6)
population_high=lambda:population_('population_high',[(114,53),(170,57),(168,75),(166,95),(127,95),(124,72),(113,64)],[MAN,[(26,21),(38,21),(38,36),(26,36)],[(38,32),(50,32),(50,40),(38,40)],[(52,25),(64,25),(64,36),(52,36)],[(63,22),(75,22),(75,36),(63,36)],[(0,24),(5,24),(12,46),(0,46)]],13,.42)

def station_(name,red,cyan,glows,seed,part,run=(),traffic=()):
    s=load(name); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5; warm=(R-B>70)|(np.minimum(G,B)-R>40)
    # Life aboard: cabins go dark and light up again, the red and blue marker lamps blink slowly, the hangar lights burn unevenly.
    lit=(lum-local(lum,7,35)>58)&(lum>105)&~warm; win=windows(s,lit,seed,part,10.,most=5); L=lamps(s,[(x+.5,y+.5,2+(i%2),(i*.37)%1) for i,(x,y) in enumerate(red)],1.9)
    CY=[(x+.5,y+.5,1.6,.6,(lambda T,i=i:2*pulse(3,-i*.17,.45,.16)(T)-1.15)) for i,(x,y) in enumerate(cyan)]; cm=[(np.exp(-(np.hypot(LX-x,LY-y)/2.4)**2)*smooth(15,70,np.minimum(G,B)-R),b) for x,y,_,_,b in CY]; GL=[(x,y,z,.24,beat(seed*10+i,(2,3+i%3,7+i%4))) for i,(x,y,z) in enumerate(glows)]
    RUN=[(x,y,1.3,.8,(lambda T,i=i,n=len(run):2.4*pulse(3,-i/n*.8,.16,.12)(T)-.8)) for i,(x,y) in enumerate(run)]
    ships=[]
    if traffic:
        sky=s.copy(); hole=np.zeros((H,W))
        for pts,_,_,_ in traffic: hole=np.maximum(hole,(inside(pts,.6)>.02)*1.)
        sky=s*(1-blur(hole,.4))[...,None]+np.array([2,2,5.])*blur(hole,.4)[...,None]; free=(blur((local(lum,3,80)>26)*(1-hole)*1.,.5)<.35)*1.; free=blur(free,.4)*(LY<31)
        for pts,(vx,vy),t0,span in traffic: a=inside(pts,.4); ships.append((np.concatenate([s*a[...,None],a[...,None]],-1),vx,vy,t0,span))
    def f(T):
        o=(sky if traffic else s).copy(); win(o,T)
        for body,vx,vy,t0,span in ships:
            u=((T+t0)%1-.5)*span; h=sample(body,X-vx*u,Y-vy*u)*free[...,None]; o=o*(1-h[...,3:])+h[...,:3]
        L(o,T)
        for m,b in cm: k=min(b(T),0); o*=(1+.75*m*k)[...,None]
        lights(o,GL+RUN,T); return o
    return s,f
orbital_station=lambda:station_('orbital_station',[(168,71),(173,79),(168,83),(138,64),(129,74),(116,80),(78,89),(98,92),(136,54),(21,5),(19,17)],[],[(61,25,5),(42,52.5,3),(42,64,2.5),(97,53,3.5),(91.5,60,2.5),(107.5,67,3.5),(135,90,7),(88,82,7),(115,6,2.5)],4,.40,run=[(150.5,87.5),(154,85.5),(157.5,84),(161,82),(163.5,80.5)])
battlestation=lambda:station_('battlestation',[(165,44),(171,41),(173,38),(162,52),(163,57),(178,57),(174,62),(178,66),(186,64),(183,69),(187,71),(138,62),(131,72),(121,67),(125,69),(113,72),(156,35)],[(10,44),(13,43),(75,35),(78,34),(71,39),(58,68),(59,72),(18,78),(20,76),(24,74),(33,88),(47,90)],[(76,43,4),(68,79.5,3),(75,62.5,2.5),(105,11.5,3),(98.5,22.5,3),(92.5,30,3),(156.5,73,5),(149,85,5),(134.5,47.5,5),(108,81,7),(160,91,4),(169,84,3)],5,.36)
star_fortress=lambda:station_('star_fortress',[(21,11),(2,32),(19,38),(2,41),(3,4),(9,0),(15,55),(9,76),(25,81),(21,88),(128,63),(140,66),(153,13),(155,31),(172,20),(173,24),(168,29),(166,38),(182,44),(187,47),(184,38),(176,13),(122,71),(113,80)],[(32,2),(74,44),(78,42),(71,43),(72,49),(12,71),(14,69),(66,81),(68,86),(68,77)],[(77,52,4),(98,12,3),(93.5,25,3),(88.5,34,3),(169,54,5),(166,60,5),(162,73.5,4),(161,81,6),(177,82,6),(182,67.5,3),(79,90.5,3),(44,20,3),(41,29,3),(39,39,3)],6,.34,
    traffic=[([(163.8,4.5),(167.6,4.5),(168.4,13),(166.5,15),(164,14.5),(163.6,9)],(.10,1.),.5,62.),([(184,1.5),(187.6,2),(187,8),(183.5,15.5),(178.6,15.5),(180,9)],(-.30,.95),.05,62.)])

# Frames in a loop: 24 a second.
LENGTH=dict(ground_defenses=144,commerce=288,commerce_low=288,commerce_high=288,population=240,population_low=240,population_high=240,orbital_station=240,battlestation=240,star_fortress=240,planetary_shield=192,cryorevival=240,military_base=192,military_base_orbital=192,lions_guard=192,waystation=240,techmining=192,orbital_works=288,fuel_production=216,advanced_fuel_production=216,heavy_batteries=192,heavy_batteries_orbital=192,megaport=288,mining=192,mining_low=192,farming=240,farming_low=240,farming_med=240,farming_high=240,spaceport=240,gas_giant_mining=144,cryosanctum=144,patrol_hq=264,aquaculture=144,high_command=96,light_industry=144,light_industry_low=144,light_industry_high=144,light_industry_orbital=144,light_industry_orbital_low=144,light_industry_orbital_high=144)
BUILDINGS=dict(ground_defenses=ground_defenses,commerce=commerce,commerce_low=commerce_low,commerce_high=commerce_high,population=population,population_low=population_low,population_high=population_high,orbital_station=orbital_station,battlestation=battlestation,star_fortress=star_fortress,planetary_shield=planetary_shield,cryorevival=cryorevival,military_base=military_base,military_base_orbital=military_base_orbital,lions_guard=lions_guard,waystation=waystation,techmining=techmining,orbital_works=orbital_works,fuel_production=fuel_production,advanced_fuel_production=advanced_fuel_production,heavy_batteries=heavy_batteries,heavy_batteries_orbital=heavy_batteries_orbital,megaport=megaport,mining=mining,mining_low=mining_low,farming=farming,farming_low=farming_low,farming_med=farming_med,farming_high=farming_high,refining=refining,heavy_industry=heavy_industry,spaceport=spaceport,gas_giant_mining=gas_giant_mining,cryosanctum=cryosanctum,patrol_hq=patrol_hq,aquaculture=aquaculture,high_command=high_command,light_industry=light_industry,light_industry_low=light_industry_low,light_industry_high=light_industry_high,light_industry_orbital=light_industry_orbital,light_industry_orbital_low=light_industry_orbital_low,light_industry_orbital_high=light_industry_orbital_high)
if __name__=='__main__':
    for n in ('buildings',): os.makedirs(f'{ROOT}/graphics/animated_items_renewed/{n}',exist_ok=True)
    os.makedirs(f'{ROOT}/build/preview',exist_ok=True)
    for name in sys.argv[1:] or BUILDINGS:
        n=LENGTH.get(name,N); s,f=BUILDINGS[name](); a=np.stack([np.clip(f(i/n),0,255).round() for i in range(n)]).astype('uint8'); src=s.astype('uint8')
        if name!='refining':                                  # changes nobody can see cost memory: back to the painted pixel
            a[:,np.abs(a.astype(int)-src).max((0,3))<=3]=0; a=np.where((a==0).all((0,3))[None,...,None],src,a)
        moving=(a!=src).any((0,3)); rows=max(10,-(-(n+1)//10)); sheet=np.zeros((rows*H,10*W,3),'uint8')
        for i,c in enumerate(a): sheet[i//10*H:i//10*H+H,i%10*W:i%10*W+W]=c
        sheet[-H:,-W:]=src; p=f'{ROOT}/graphics/animated_items_renewed/buildings/{name}.png'; Image.fromarray(sheet).save(p,optimize=True)
        d=np.abs(np.diff(np.concatenate([a,a[:1]]).astype(int),axis=0)).mean((1,2,3))
        print(name,n,os.path.getsize(p)//1024,'KB, moving pixels',round(100*moving.mean()),'% =',round(moving.sum()*4*n/1e6,1),'MB, change a frame',d.mean().round(2),'most',d.max().round(2),'at the loop',d[-1].round(2))
        v=Image.new('RGB',(2*W*4,2*H*4))
        for i in range(4): v.paste(Image.fromarray(a[i*7]).resize((W*4,H*4),0),(i%2*W*4,i//2*H*4))
        v.save(f'{ROOT}/build/preview/{name}.png')
