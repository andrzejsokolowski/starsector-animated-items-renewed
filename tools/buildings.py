"""Paints the animation frames of colony building pictures over the game's own 190x95 pictures.

    python tools/buildings.py [building ids...]     sheets go to graphics/animated_items_renewed/buildings/<id>.png,
                                                    a preview to build/preview/<id>.png

Same rule as animate.py: move what the picture already shows, add no new objects. Every loop is seamless.
Sheet: ten cells a row, at least ten rows, frame 0 top left, the last cell holds the game's own picture.
"""
import os, sys
import numpy as np
from PIL import Image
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

def spaceport():
    s=load('spaceport'); lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # The ship on the right climbs on its flame: the flame flickers, light and smoke run down its trail. Tower lamps blink.
    side,q,gx,gy=bend([(133,15),(133,30),(132,42),(131,54),(130,66)]); wide=1.6+.075*q; trail=np.exp(-(side/wide)**2)*smooth(0,2,q)*(1-smooth(40,51,q))*smooth(28,60,lum)
    glow=np.exp(-(((LX-133)/11)**2+((LY-14)/11)**2))*smooth(24,60,lum); flame=np.exp(-(((LX-133)/2.6)**2+((LY-14.5)/3.5)**2))*smooth(120,200,lum); hull=(LY<11.5)*(np.abs(LX-133.5)<2.5)
    wx=stream(9,30,(1,2,3)); C=((1,3,.5,0.,1.),(2,5,-.8,2.,.8),(3,8,1.1,4.,.6)); b=beat(2,(7,11,16,23)); slow=beat(6,(2,3,5))
    L=lamps(s,[(8.7,22,2,0),(25,22,2,.5),(77.5,37.5,2,.25),(83.7,37.8,2,.25),(74.5,39.5,2,.25),(105.5,43.7,2,.7),(111,43.3,2,.7),(114,44.3,2,.1),(121,44,2,.1),(13.7,47.6,2,.6),(23,45,2,.6),(27.5,47.5,2,.9),(34.4,46.5,2,.9)])
    warm=np.array([255,190,105.])
    def f(T):
        a=trail*(1-hull); d=.9*wx(q,2*T)*smooth(6,30,q); o=s*(1-a[...,None])+sample(s,X+d,Y)*a[...,None]
        n=sum(k*np.sin(TAU*(c*q/30-m*T)+v*side+p) for c,m,v,p,k in C)/1.6; z=a*smooth(3,9,q); o*=(1+.2*z*n)[...,None]; o+=(z*np.clip(n,0,2)*22)[...,None]*warm/255
        o*=(1+(.12*b(T)+.06*slow(T))*glow*(1-hull)+.1*flame*b(T))[...,None]
        L(o,T); return o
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

def patrol_hq():
    s=load('patrol_hq'); R,G,B=s[...,0],s[...,1],s[...,2]; lum=s.mean(-1); LX=X+.5; LY=Y+.5
    # Patrols leave in long curves: light runs along their trails to the engines. The open hangars glow, their lamps blink one by one.
    T_=[([(105,70.5),(80,70.5),(62,68),(50,64.5),(40,59)],1.),([(108,76),(80,76.5),(60,74),(44,70.5),(31,66)],1.),([(108,80),(85,82),(65,81),(50,78),(38,74.5)],.9),([(105,87),(85,88),(66,87),(50,84),(30,75.5)],.9),([(60,97),(48,92),(36,87),(26,83)],.9),
        ([(190,64),(184,70),(178,72.5),(172,73)],.9),([(190,69),(184,75),(176,78),(166,79.5)],.9),([(190,75),(184,79),(177,81),(169,81.5)],.8),([(190,80),(182,83),(172,85),(164,86)],.8)]
    M=[]
    for i,(pts,k) in enumerate(T_):
        d,a=along(pts); M.append((np.exp(-(d/1.7)**2)*smooth(10,45,lum)*k,a,stream(40+i,(60 if i<5 else 36),(1,2,3))))
    norm=np.maximum(sum(m[0] for m in M),1)
    door=smooth(120,190,R)*smooth(20,70,R-B)*(LX>66)*(LX<122)*(LY>11)*(LY<66); hot=np.maximum(door,smooth(200,245,lum)*(LX>84)*(LX<122)*(LY>11)*(LY<56)); halo=np.exp(-(((LX-82)/26)**2+((LY-42)/24)**2))*(LX<78)*smooth(14,40,R)*(1-hot)
    far=(LX-66)/52; g=beat(4,(1,2,3)); 
    L=lamps(s,[(69.4,6,3,.0),(66,18,3,.12),(67.5,22.8,3,.24),(70,34.2,3,.36),(69.5,44.5,3,.48),(77.3,67.3,3,.6),(110,68,3,.72)],1.7)
    def f(T):
        o=s.copy()
        for m,a,st in M: n=st(a,2*T); m=m/norm; up=np.clip(n,0,2); o*=(1+m*(.55*up+.14*np.minimum(n,0)))[...,None]; o+=(m*up*10*smooth(16,60,lum))[...,None]*(s/np.maximum(s.max(-1,keepdims=True),1))*2
        w=.6*np.sin(TAU*(1.1*far+2*T))+.5*g(T); o[...,1]*=1+.09*hot*w; o[...,2]*=1+.2*hot*w; o[...,0]*=1+.05*hot*w; o*=(1+.12*halo*g(T))[...,None]
        L(o,T); return o
    return s,f

# Frames in a loop: 24 a second.
LENGTH=dict(spaceport=144,gas_giant_mining=144,cryosanctum=144,patrol_hq=144,aquaculture=144,high_command=96,light_industry=144,light_industry_low=144,light_industry_high=144,light_industry_orbital=144,light_industry_orbital_low=144,light_industry_orbital_high=144)
BUILDINGS=dict(refining=refining,heavy_industry=heavy_industry,spaceport=spaceport,gas_giant_mining=gas_giant_mining,cryosanctum=cryosanctum,patrol_hq=patrol_hq,aquaculture=aquaculture,high_command=high_command,light_industry=light_industry,light_industry_low=light_industry_low,light_industry_high=light_industry_high,light_industry_orbital=light_industry_orbital,light_industry_orbital_low=light_industry_orbital_low,light_industry_orbital_high=light_industry_orbital_high)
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
