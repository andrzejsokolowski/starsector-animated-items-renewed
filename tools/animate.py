"""Paints the animation frames of the items listed in ITEMS over the game's own 80x80 icons.

    python tools/animate.py [item ids...]     frames go to build/frames/<item>.npy, a preview to build/preview/<item>.png

Rule: move what the icon already shows (light, liquid, rotors), add no new objects. Every loop is seamless.
"""
import os, sys
import numpy as np
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS='D:/Games/StarSector0985/starsector-core/graphics/icons/cargo/'
N=96; TAU=2*np.pi
Y,X=np.mgrid[0:80,0:80].astype(float)
s1=lambda v:v*v*(3-2*v)
smooth=lambda a,b,v:s1(np.clip((v-a)/(b-a),0,1))
bump=lambda p,w:np.exp(-(((p+.5)%1-.5)/w)**2)              # a soft pulse each time p passes a whole number
wave=lambda T,n=1,ph=0.:.5+.5*np.sin(TAU*(n*T+ph))
def box(x0,y0,x1,y1): return ((X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)).astype(float)
def blob(cx,cy,r,soft=1.,asp=1.,tilt=0.):                    # soft ellipse, rx=r, ry=r*asp
    a=np.hypot(*local(cx,cy,asp,tilt)); return 1-smooth(r-soft,r+soft,a)
def local(cx,cy,asp=1.,tilt=0.):
    c,s=np.cos(tilt),np.sin(tilt); dx,dy=X-cx,Y-cy; return dx*c+dy*s,(-dx*s+dy*c)/asp
def load(n): return np.asarray(Image.open(ICONS+n+'.png').convert('RGBA')).astype(float)
def blur(a,r):
    n=int(3*r)+1; k=np.exp(-.5*(np.arange(-n,n+1)/r)**2); k/=k.sum()
    p=np.pad(a,n,mode='edge'); p=np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),0,p); return np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),1,p)
def flow(seed,scale,vx=0.,vy=0.,comps=9,churn=1):
    """Looping noise (about -1..1) that drifts by (vx,vy) px per loop and changes shape on the way."""
    r=np.random.default_rng(seed); an=r.uniform(0,TAU,comps); k=TAU/(scale*r.uniform(.7,1.5,comps)); kx,ky=k*np.cos(an),k*np.sin(an)
    n=np.round((kx*vx+ky*vy)/TAU)+r.integers(-churn,churn+1,comps); ph=r.uniform(0,TAU,comps)
    return lambda T:sum(np.sin(kx[i]*X+ky[i]*Y-TAU*n[i]*T+ph[i]) for i in range(comps))/np.sqrt(comps)*1.1
def sample(a,x,y):
    x=np.clip(x,0,78.999); y=np.clip(y,0,78.999); i=x.astype(int); j=y.astype(int); f=(x-i)[...,None]; g=(y-j)[...,None]
    return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
def warp(a,dx,dy):
    p=np.concatenate([a[...,:3]*a[...,3:]/255,a[...,3:]],-1); q=sample(p,X-dx,Y-dy); return np.concatenate([q[...,:3]*255/np.maximum(q[...,3:],1e-3),q[...,3:]],-1)
def light(o,m,col,amt=1.): o[...,:3]+=np.asarray(col,float)*(m*amt)[...,None]
def gain(o,m,k,fade=(1,1,1)):
    k=np.broadcast_to(np.asarray(k,float),(80,80)); lo=np.minimum(np.maximum(k,.02),1); hi=np.maximum(k,1)
    for c in range(3): o[...,c]*=1+m*(lo**fade[c]*hi-1)
def spin(o,src,cx,cy,r0,r1,T,turns=1,asp=1.,tilt=0.,soft=.7,keep=3.5,punch=1.):
    """Turns the painted detail between r0 and r1; the painted light stays where it is."""
    lum=src[...,:3].mean(-1); wt=(src[...,3]>150)+1e-3; bl=lambda v:blur(v*wt,keep)/blur(wt,keep)
    base=np.stack([bl(src[...,i]) for i in range(3)],-1); ratio=lum/np.maximum(bl(lum),8)   # detail as light and dark only, so colours never invert
    u,v=local(cx,cy,asp,tilt); r=np.hypot(u,v); a=np.arctan2(v,u)-TAU*turns*T; u2,v2=r*np.cos(a),r*np.sin(a)*asp
    c,s=np.cos(tilt),np.sin(tilt); d=sample(ratio[...,None],cx+u2*c-v2*s,cy+u2*s+v2*c)
    m=(smooth(r0-soft,r0+soft,r) if r0>0 else 1.)*(1-smooth(r1-soft,r1+soft,r)); m=m[...,None]
    o[...,:3]=o[...,:3]*(1-m)+base*np.clip(1+(d-1)*punch,.08,2.4)*m
def ang(cx,cy,asp=1.,tilt=0.):
    u,v=local(cx,cy,asp,tilt); return np.arctan2(v,u)/TAU,np.hypot(u,v)
def hue(s):                                                 # redness, greenness, blueness: how far a channel stands out
    R,G,B=s[...,0],s[...,1],s[...,2]; return R-(G+B)/2,G-(R+B)/2,B-(R+G)/2
L=lambda s:s[...,:3].mean(-1)
def specks(o,mask,pts,col,size=.55):
    for x,y,b in pts:
        m=np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/(2*size*size))*b*mask; o[...,:3]=o[...,:3]*(1-m[...,None])+np.asarray(col,float)*m[...,None]

def corrupted_nanoforge():
    s=load('nanoforge_corrupted'); r,g,b=hue(s); A=s[...,3]>150; lum=L(s)
    glow=np.clip((s[...,0]-np.minimum(s[...,1],s[...,2])*.75-45)/70,0,1)*A*(X<63)*(Y>16); glow*=1-box(0,64,13,80)
    dist=np.where(X<40,Y-18+np.clip(24-X,0,40)*.9,28+X-34)
    rng=np.random.default_rng(5); off=rng.random(200); spd=rng.integers(2,6,200); lane=np.where((X>=22)&(X<42)&(Y<58),X,100+Y).astype(int)
    jam=flow(8,17,0,30,churn=2)
    drop=[(.18,.030),(.235,.018),(.61,.040),(.68,.016)]
    def f(T):
        o=s.copy(); w=bump(dist/30-3*T,.17); gr=bump(dist/11-spd[lane]*T+off[lane],.14)
        fail=sum(np.exp(-((T-a)/d)**2) for a,d in drop); fail=np.clip(fail,0,1)
        k=.55+.60*w+.45*gr+.22*jam(T); k=k*(1-.62*fail)
        gain(o,glow,np.clip(k,.2,1.7),(.8,1.7,1.5)); light(o,glow*np.clip(k-1.05,0,1),(150,95,80))
        spark=np.exp(-((T-.255)/.012)**2)+np.exp(-((T-.70)/.012)**2)
        light(o,glow*np.exp(-((X-33)**2+(Y-44)**2)/260),(255,150,130),.55*spark); return o
    return s,f

def synchrotron():
    s=load('synchrotron_core'); r,g,b=hue(s); pink=np.clip((np.minimum(s[...,0],s[...,2]+40)-s[...,1]-14)/70,0,1)*(s[...,3]>200)
    E=[(40,23.5,7.5),(63,34,6.5),(42.5,47.5,11.5)]; M=[blob(x,y,rr+2.5,2.5) for x,y,rr in E]
    win=box(45,6,67,19)*np.clip((s[...,0]-s[...,1]-20)/60,0,1); leds=box(71,37,75,50)*np.clip(r/70,0,1)
    gold=np.clip((np.minimum(s[...,0],s[...,1])-s[...,2]-35)/60,0,1)*box(48,18,60,40)
    a,rad=ang(42.5,47.5)
    def f(T):
        o=s.copy(); spin(o,s,42.5,47.5,0,6.3,T,2,keep=6)
        for i,m in enumerate(M):
            p=bump(3*T-i/3,.16); core=blob(E[i][0],E[i][1],E[i][2]*.55,2)
            gain(o,m*np.clip(pink+core,0,1),.66+.55*p,(.25,1.7,.7)); light(o,m*pink,(150,60,110),.75*p)
        ring=bump((rad-6)/9-3*T,.16)*(rad>6)*M[2]; light(o,ring*(.35+pink),(140,90,125),.7)
        arc=bump(a-3*T,.09)*np.exp(-((rad-8.5)/1.8)**2); light(o,arc,(255,235,250),.8)
        k=.5+.9*bump(Y/7+4*T+X/40,.22); gain(o,win,k,(.8,1.2,.8)); light(o,win*np.clip(k-1,0,1),(160,40,120))
        light(o,gold*bump((Y-18)/22-3*T,.13),(120,110,60),.9)
        gain(o,leds,.35+1.1*bump((Y-37)/13-3*T,.22)); return o
    return s,f

def orbital_fusion_lamp():
    s=load('fusion_lamp'); r,g,b=hue(s); lamp=np.clip((s[...,0]-s[...,2]*.55-70)/60,0,1)*(Y<50)*(s[...,3]>60)
    lamp=np.maximum(lamp,(L(s)>200)*(Y<43.)); lamp=blur(lamp,.6)*(s[...,3]>60)
    hot=lamp*np.clip((L(s)-105)/90,0,1); deep=lamp*(1-np.clip((L(s)-60)/90,0,1)); inner=lamp*blur(hot,1.5)
    wx=flow(1,15,9,-3); wy=flow(2,13,-6,4); n1=flow(3,26,30,-11); n2=flow(4,13,-16,6,churn=2); ed=lamp*np.clip(1-hot,0,1)
    rim=np.clip(b/60,0,1)*(Y>24)
    halo=(s[...,3]<150)*(Y<30)
    def f(T):
        o=s.copy()
        n=n1(T)*.6+n2(T)*.45; br=.5*wave(T,1)+.5*wave(T,2,.2)
        o[...,1]-=hot*np.clip(-n,0,1)*34; o[...,2]-=hot*np.clip(-n,0,1)*62; light(o,hot*np.clip(n-.1,0,1),(40,45,60))
        k=.78+.34*br+.24*n1(T); gain(o,np.clip(ed+deep*.6,0,1),np.clip(k,.4,1.5)); light(o,ed*np.clip(k-.95,0,1),(110,60,25))
        light(o,rim,(20,25,45),br*.8-.3); o[...,3]*=1-halo*.55*(1-br); return o
    return s,f

def coronal_portal():
    s=load('hypershunt_tap'); r,g,b=hue(s); lum=L(s); warm=np.clip((s[...,0]-s[...,2]*.85-30)/70,0,1)*(s[...,3]>150)
    cx,cy=43.5,41.; a,rad=ang(cx,cy); port=warm*blob(42,41,13.5,2.5,1.05); coil=box(20,13,41,34)*np.clip((lum-95)/70,0,1)*(X-Y*.5>8)
    edge=warm*np.clip((lum-120)/70,0,1)*(1-blob(42,41,13,2)); bolts=np.clip((lum-110)/70,0,1)*(box(9,3,28,26))*warm; steel=box(15,28,21,52)*np.clip((lum-120)/80,0,1)
    dc=np.hypot(X-cx,Y-cy); n=flow(6,9,0,0,churn=2)
    def f(T):
        o=s.copy(); ray=bump(rad/11+3*T+.10*np.sin(TAU*a*5),.17); st=bump(a*16+T*2+np.sin(rad*.5)*.1,.22)
        k=.60+.55*ray+.28*st+.16*n(T); gain(o,port,k); light(o,port*np.clip(k-.9,0,1),(120,85,70))
        core=blob(cx-1,cy-1,4,3.5); light(o,core*warm,(120,110,90),.35+.5*wave(T,3))
        p=bump(dc/24+3*T-.1,.15); light(o,coil*p,(190,120,100),.75); gain(o,coil,.72+.35*p)
        light(o,edge*bump(dc/24+3*T,.16),(130,95,45),.8); gain(o,edge,.8+.25*bump(dc/24+3*T,.2))
        light(o,bolts*bump(3*T+.35,.14),(130,110,60),.8); light(o,steel*bump(Y/26+3*T,.14),(60,80,130),.7); return o
    return s,f

def mantle_bore():
    """The cutter head is a funnel of nested rings whose centres move along the machine's tilted axis. All turn together."""
    s=load('terraforming_bore'); k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k; A=s[...,3]>200
    R=[0,10.2,12,17.2,23.4]; CX=[21.2,21.6,22.2,24.6,26.2]; CY=[54,53.6,53.4,52,51.6]
    def polar(x,y):
        rr=np.full(x.shape,10.)
        for _ in range(25): rr=.5*rr+.5*np.hypot(x-np.interp(rr,R,CX),y-np.interp(rr,R,CY))
        return rr,np.arctan2(y-np.interp(rr,R,CY),x-np.interp(rr,R,CX))
    rad,th=polar(x,y); r1,_=polar(X+.5,Y+.5)
    bands=[(0,9.4),(9.4,11.9),(11.9,17.2),(17.2,23.6)]; base=[]; up=lambda a:np.asarray(Image.fromarray(a.astype('float32')).resize((80*k,80*k),Image.BICUBIC))
    for a,b in bands:                                                                       # painted light and colour of each ring, without its teeth
        m=((r1>=a)&(r1<b)&A)+1e-4; base.append(np.stack([up(blur(s[...,c]*m,3.2)/blur(m,3.2)) for c in range(3)],-1))
    big=np.repeat(np.repeat(s[...,:3],k,0),k,1); rng=np.random.default_rng(6); vC=rng.uniform(.82,1.15,10); vD=rng.uniform(.8,1.18,5)
    head=1-smooth(23.,23.6,rad); step=lambda v,e:np.clip(v/e+.5,0,1); warm=np.clip((s[...,0]-s[...,2]-40)/70,0,1)*A
    def teeth(n,turn,skew,gap,r0,r1,var):
        """Blocks round a ring: dark gaps, a bright leading edge and a dark trailing one."""
        q=(th-turn+skew*(rad-r0))/TAU*n; i=np.floor(q); f=q-i; w=TAU/n*rad; e=.35/np.maximum(w,1); body=step(f-gap/2,e*2)*step(1-gap/2-f,e*2)
        rim=smooth(r0,r0+.8,rad)*(1-smooth(r1-.8,r1,rad)); lead=np.exp(-(((f-gap/2-.10)*w)/.75)**2); tail=np.exp(-(((1-gap/2-.08-f)*w)/.8)**2)
        return body*rim,lead,tail,var[(i.astype(int))%len(var)]
    def f(T):
        turn=TAU*T/2; out=big.copy()
        q=(th-turn+.21*rad)/TAU*4; f4=q-np.floor(q); blade=.20+1.25*smooth(.02,.16,f4)*(1-smooth(.50,.98,f4)); tip=np.exp(-(rad/1.9)**2)
        inner=base[0]*np.clip(blade+tip,0,1.6)[...,None]*1.12; out=np.where((rad<9.4)[...,None],inner,out)
        nt=((th-turn)/TAU*20)%1; ring=np.where(rad<10.1,.42,1.22-.28*np.exp(-((nt-.5)/.12)**2)); out=np.where(((rad>=9.4)&(rad<11.9))[...,None],base[1]*ring[...,None],out)
        for b,(n,skew,gap,var) in ((2,(20,.012,.30,vC)),(3,(10,-.02,.17,vD))):
            lo,hi=bands[b]; body,lead,tail,v=teeth(n,turn,skew,gap,lo,hi,var); g=.22+(1.02*v+.45*lead-.32*tail)*body
            out=np.where(((rad>=lo)&(rad<hi))[...,None],base[b]*g[...,None],out)
        out=big*(1-head[...,None])+out*head[...,None]; o=s.copy(); o[...,:3]=np.where((r1<24.2)[:,:,None],out.reshape(80,k,80,k,3).mean((1,3)),s[...,:3])
        light(o,warm*(r1>24)*bump(((X-24)*.8-(Y-54)*.6)/40-T*2,.18),(70,30,5),.55); return o
    return s,f

def catalytic_core():
    s=load('catalytic_core'); r,g,b=hue(s); melt=np.clip((s[...,0]-s[...,2]*.75-60)/70,0,1)*box(8,38,38,60); lum=L(s)
    cyan=np.clip((np.minimum(s[...,1],s[...,2])-s[...,0]-25)/70,0,1); scr=box(23,15,39,25); bar=cyan*box(40,22,60,25); tube=cyan*box(60,47,64,58)
    bulbs=[(36.2,40.5),(41,38.5),(47,39),(51.5,38.5)]; lamp=np.clip((np.minimum(s[...,1],s[...,2])-s[...,0]*.75-15)/60,0,1)*box(34,35,54,44)
    n1=flow(3,9,3,-14,churn=2); n2=flow(4,5,-2,-20,churn=2); dark=np.array([24.,38.,48.]); prof=[21,20,21,19.5,21,20.5,16.5,18,21.5,20,21,20.5,21.5,20,21]
    def f(T):
        o=s.copy(); n=.6*n1(T)+.5*n2(T); br=wave(T,2)
        gain(o,melt,np.clip(.86+.34*n+.12*br,.45,1.5),(.35,1.2,1.7)); light(o,melt*np.clip(n,0,1),(60,75,45),.9); light(o,melt*(lum<130),(70,22,0),.55*br)
        m=scr*cyan; o[...,:3]=o[...,:3]*(1-m[...,None])+(dark+(s[...,:3]-dark)*.35)*m[...,None]
        for x in range(24,38):
            h=prof[int((x-24+T*15*2)%15)]; col=np.clip(1-np.abs(Y-h)*.75,0,1)*(X==x); fill=((Y>h)&(Y<23))*(X==x)*.34
            m=np.clip(col+fill,0,1)*scr*(Y>16); o[...,:3]=o[...,:3]*(1-m[...,None])+np.array([105,240,255.])*m[...,None]
        gain(o,bar,.45+1.0*bump((X-40)/20-2*T,.24)); gain(o,tube,.45+1.0*bump((Y-47)/11+2*T,.24))
        for i,(x,y) in enumerate(bulbs):
            p=bump(2*T-i/4,.13); m=lamp*blob(x,y,2.6,1.3); gain(o,m,.45+.75*p); light(o,m,(90,150,165),.7*p)
        return o
    return s,f

def soil_nanites():
    s=load('soil_nanites'); lum=L(s); R,G,B=s[...,0],s[...,1],s[...,2]; goo=np.clip((np.minimum(G,R*1.3)-B-45)/70,0,1)*(Y<55)*(X>13)*(X<73)
    blue=np.clip((B-R-25)/60,0,1)*box(46,20,66,43); led=np.clip((G-np.maximum(R,B)-60)/80,0,1); noz=np.clip((lum-95)/70,0,1)*box(22,59,62,72); tube=box(30,26,38,43)*np.clip((lum-150)/70,0,1)
    n1=flow(2,17,5,-18); wx=flow(9,16,0,-10); wy=flow(10,16,6,-8); rng=np.random.default_rng(12)
    P=[(rng.uniform(16,72),rng.uniform(8,54),rng.uniform(.3,1),rng.uniform(3,7),rng.integers(1,4),rng.random(),rng.integers(2,5)) for _ in range(46)]
    inside=blur(goo,.8)*goo
    def f(T):
        d=warp(s,.45*wx(T),.45*wy(T)); m=(inside*.7)[...,None]; o=s.copy(); o[...,:3]=s[...,:3]*(1-m)+d[...,:3]*m
        k=.98+.10*n1(T); gain(o,goo,k); light(o,goo*np.clip(n1(T)-.2,0,1),(30,45,5),.9)
        pts=[]
        for x,y,b,a,nn,ph,bl in P:
            yy=(y-8-47*nn*T/ (1 if nn==1 else 1))%47+8 if nn==1 else y+a*.8*np.sin(TAU*(nn*T+ph))
            pts.append((x+a*np.sin(TAU*(T*(1 if nn==1 else nn-1)+ph)),yy,b*(.35+.65*wave(T,bl,ph))*smooth(8,12,yy)*(1-smooth(50,55,yy))))
        specks(o,goo,pts,(255,255,225),.62)
        light(o,tube*bump((Y-26)/17+2*T,.18),(40,50,90),.8); light(o,blue*bump((Y-20)/23+2*T,.2),(50,80,120),.55)
        gain(o,led,.35+.9*bump(2*T+X/16+Y/30,.25)); p=wave(T,2); gain(o,noz,.62+.55*p); light(o,noz,(30,75,60),.55*p); return o
    return s,f

def biofactory_embryo():
    s=load('biofactory_embryo'); r,g,b=hue(s); lum=L(s); tank=box(9,18,56,62); side=box(61,24,71,64)*np.clip(r/70,0,1); red=np.clip(r/80,0,1)*tank
    body=np.clip(blob(27,40,11,2.5,1.05)+blob(45,41,11.5,2.5,1.15)+blob(37,50,14,3,.7),0,1)*tank; led=box(17,64,29,67)*np.clip((lum-40)/50,0,1)
    n1=flow(5,12,3,-16); n2=flow(6,10,0,-24,churn=2); gl=np.clip((lum-150)/70,0,1)*tank
    rng=np.random.default_rng(3); BB=[(rng.uniform(12,17),rng.random(),rng.uniform(.4,.9),rng.integers(1,3)) for _ in range(5)]+[(rng.uniform(50,54),rng.random(),.7,1) for _ in range(2)]
    def beat(T): t=(2*T)%1; return np.exp(-((t-.12)/.055)**2)+.62*np.exp(-((t-.32)/.075)**2)
    def f(T):
        h=beat(T); k=.055*h; m=blur(body,1.2)
        sway=.8*np.sin(TAU*T); d=warp(s,(X-36)*k*m+sway*m*(Y-30)/22,(Y-41)*k*m+.5*np.cos(TAU*T)*m); o=s.copy(); mt=(tank*(1-gl*.9))[...,None]; o[...,:3]=s[...,:3]*(1-mt)+d[...,:3]*mt
        gain(o,red,.80+.10*n1(T)+.34*h); light(o,red*(1-m*.4),(48,14,6),h); light(o,body*np.exp(-((X-37)**2+(Y-40)**2)/75),(170,45,20),.55*h)
        pts=[(x+.7*np.sin(TAU*(2*T+p)),60-(38*((nn*T+p)%1)),b*np.sin(np.pi*((nn*T+p)%1))**.5) for x,p,b,nn in BB]; specks(o,tank,pts,(255,190,180),.7)
        q=n2(T); gain(o,side,.90+.28*q); light(o,side*np.clip(q,0,1),(55,60,10),.8)
        for i,x in enumerate((18.5,22.5,26.)): gain(o,led*box(x-2,63,x+2,68),.3+1.0*bump(2*T-i*.12,.13))
        return o
    return s,f

def plasma_dynamo():
    """Lightning jumps from the lamps on the hoop into the hub. Nothing turns."""
    s=load('plasma_dynamo'); al=s[...,3]; A=al>150; lum=L(s); a,rad=ang(40.,25.5,.66); core=(41.,28.3); k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k
    P=[(28.4,6.4),(40.8,5.2),(54.4,7.2),(63.4,11),(72.2,17),(74,27),(70.5,36),(57.5,42),(41,47),(28,46),(19.5,43),(7.5,33),(4,25),(17,8)]
    order=[1,7,12,4,9,0,5,10,2,11,6,13,3,8]; rng=np.random.default_rng(12); hits=[(i/len(order)+rng.uniform(-.012,.012),q,int(rng.integers(1<<30))) for i,q in enumerate(order)]
    hits+=[((i+.5)/7,order[(i*5+3)%14],int(rng.integers(1<<30))) for i in range(7)]
    bowl=(1-smooth(28,31,rad))*A; hub=blob(40.5,30.5,16,2,.6)*A; hole=blob(41,28.3,5.5,2,.6)*A; low=(rad>34)*(Y>38)*A; blue=np.clip((hue(s)[2]-22)/60,0,1)*low
    def bolt(p,q,seed,wild):
        r=np.random.default_rng(seed); p,q=np.array(p,float),np.array(q,float); pts=[p,q]; amp=wild
        for _ in range(4):
            new=[pts[0]]
            for u,v in zip(pts,pts[1:]): d=v-u; m=(u+v)/2+np.array([-d[1],d[0]])/max(np.hypot(*d),.1)*r.uniform(-amp,amp); new+=[m,v]
            pts=new; amp*=.56
        return pts
    def dist(pts):
        out=np.full(x.shape,1e9)
        for u,v in zip(pts,pts[1:]):
            d=v-u; t=np.clip(((x-u[0])*d[0]+(y-u[1])*d[1])/max(d@d,1e-6),0,1); out=np.minimum(out,(x-u[0]-t*d[0])**2+(y-u[1]-t*d[1])**2)
        return out
    down=lambda v:v.reshape(80,k,80,k).mean((1,3))
    def f(T):
        fr=int(round(T*N)); o=s.copy(); gain(o,bowl,.84); gain(o,hub,.92); white=0*X; glow=0*X; hit=0.
        for t0,q,seed in hits:
            n=(fr-int(round(t0*N)))%N                                                       # frames since this strike began
            lamp=P[q]; pre=np.exp(-((n-N if n>N/2 else n)/3.)**2) if (n>N-7 or n<9) else 0
            if pre: light(o,np.exp(-((X+.5-lamp[0])**2+(Y+.5-lamp[1])**2)/5.)*(al>60),(150,200,235),pre)
            if n>=9: continue
            pts=bolt(lamp,(core[0]+rng_at(seed)*3,core[1]+rng_at(seed+1)*1.2),seed+n//2,7.); reach=[.45,1][min(n,1)]; pts=pts[:max(2,int(round((len(pts)-1)*reach))+1)]
            power=[.8,1,1,.6,.95,.8,.5,.3,.13][n]; d2=dist(pts); white=np.maximum(white,down(np.exp(-d2/.10))*power); glow=np.maximum(glow,down(np.exp(-d2/1.1)+.20*np.exp(-d2/9))*power)
            if n in (1,3) and len(pts)>9:                                                   # a short side branch
                b=pts[6]; d2=dist(bolt(b,b+(pts[9]-b)*1.1+np.array([rng_at(seed+n)*5,rng_at(seed+n+3)*4]),seed+7,1.6)); white=np.maximum(white,down(np.exp(-d2/.07))*.6*power); glow=np.maximum(glow,down(np.exp(-d2/.9))*.5*power)
            if n>=1: hit=max(hit,power)
        light(o,bowl,(20,32,72),.42*hit); light(o,hub,(24,34,58),.45*hit); light(o,hole,(80,125,210),.12+.75*hit); light(o,blue,(35,55,170),.25+.45*hit)
        light(o,glow*A,(65,105,235),.9); m=np.clip(white*1.9,0,1)[...,None]; o[...,:3]=o[...,:3]*(1-m)+np.array([232,244,255.])*m
        return o
    return s,f
rng_at=lambda seed:np.random.default_rng(seed).uniform(-1,1)

def cryoarithmetic_engine():
    """Frost grows over the metal and thaws again, cold mist sinks off it. Nothing turns."""
    s=load('cryoarithmetic_engine'); b=hue(s)[2]; lum=L(s); al=s[...,3]; A=al>200; body=np.clip((al-170)/60,0,1); mist=1-body
    line=np.clip((np.minimum(s[...,1],s[...,2])-s[...,0]*.9-18)/50,0,1)*np.clip((lum-120)/60,0,1)*(al>150)
    rng=np.random.default_rng(9); edge=blur(1-body,2.2); fern=0*X                          # ice ferns: thin needles with side needles
    for _ in range(46):
        ys,xs=np.nonzero(A&(edge>.12)) if _<30 else np.nonzero(A); i=rng.integers(len(xs)); x0,y0=xs[i]+.5,ys[i]+.5; an=np.arctan2(40-y0,40-x0)+rng.uniform(-.9,.9); ln=rng.uniform(5,11)
        for a2,l2,off in [(an,ln,0.)]+[(an+sg*1.05,ln*(.5-.32*u),ln*u) for u in (.2,.4,.6,.8) for sg in (-1,1)]:
            px,py=x0+np.cos(an)*off,y0+np.sin(an)*off; d=np.array([np.cos(a2),np.sin(a2)]); t=np.clip((X+.5-px)*d[0]+(Y+.5-py)*d[1],0,l2); fern=np.maximum(fern,np.exp(-((X+.5-px-t*d[0])**2+(Y+.5-py-t*d[1])**2)/.30)*(1-.5*t/l2))
    rough=flow(5,9,0,0)(0)*.5+flow(6,4,0,0)(0)*.25; order=np.clip(.62-1.05*edge+.20*rough,0,1)     # when the frost arrives: from the outline inwards
    grain=rng.random((80,80)); n1=flow(2,17,5,20); n2=flow(7,9,-6,30,churn=2); near=blur(body,5.); sink=np.clip((Y-20)/50,0,1)
    fy,fx=np.nonzero(A&(fern>.55)); I=rng.choice(len(fx),18,replace=False); G=[(fx[i]+.5,fy[i]+.5,rng.random()) for i in I]
    snow=[(rng.uniform(8,74),rng.random(),rng.uniform(1.,3.),rng.uniform(.35,.8),rng.random()) for _ in range(16)]
    def f(T):
        o=s.copy(); grow=.12+.80*(.5-.5*np.cos(TAU*T)); fr=smooth(-.10,.14,grow-order)*body
        cover=np.clip(fr*(.30+.70*fern+.16*(grain-.5)),0,.9); ice=np.array([206,228,250.])*(.72+.42*np.clip(lum/200,0,1))[...,None]
        o[...,:3]=o[...,:3]*(1-cover[...,None])+ice*cover[...,None]; front=np.exp(-((grow-order)/.05)**2)*body; light(o,front,(35,60,80),.55)
        light(o,line,(40,70,95),.25+.45*wave(T,1,.25))
        q=np.clip(.45+.55*(.6*n1(T)+.5*n2(T)),0,1.3); fog=near*(.35+.65*sink)*q
        o[...,3]=np.where(body<1,np.maximum(al*body,np.clip(al*mist*.55+215*fog*mist,0,235)*mist+al*body),al); c=np.clip(fog*mist*1.4,0,1)[...,None]; o[...,:3]=o[...,:3]*(1-c)+np.array([168,198,226.])*c
        veil=np.clip(q-.62,0,1)*sink*body; light(o,veil,(70,88,105),.55)
        for x0,ph,sway,br,p2 in snow:                                                       # the painted specks of the halo, drifting down
            v=(T+ph)%1; x=x0+sway*np.sin(TAU*(T+p2)); y=6+v*70; m=np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/.45)*br*np.clip(near*2.2,0,1)*np.sin(np.pi*v); o[...,3]=np.maximum(o[...,3],m*255); o[...,:3]=o[...,:3]*(1-m[...,None])+np.array([225,240,255.])*m[...,None]
        for x,y,ph in G:
            p=bump(T-ph,.030); m=np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/.7)+.5*(np.exp(-((X+.5-x)/1.8)**2-((Y+.5-y)/.45)**2)+np.exp(-((X+.5-x)/.45)**2-((Y+.5-y)/1.8)**2)); light(o,m*A*fr,(150,180,205),p)
        return o
    return s,f

def drone_replicator():
    s=load('combat_drone_replicator'); r,g,b=hue(s); lum=L(s); ch=box(39,5,60,58); fire=np.clip((r-18)/70,0,1)*ch; strip=np.clip((r-30)/60,0,1)*(X>=53)*(1-box(39,5,57.5,58))*(Y<62)
    base=np.clip((lum-85)/70,0,1)*box(32,55,60,68); W=[(41.7,40.6,.0),(47.5,47.8,.36),(43.,51.2,.70)]; led1=box(16,56,19,59); led2=box(19,56,23,59); n1=flow(3,9,0,-26,churn=2); n2=flow(8,5,2,-34,churn=2)
    red2=np.clip((r-12)/30,0,1)*box(18,26,22,58)
    rng=np.random.default_rng(6); SP=[(w,rng.uniform(-9,14),rng.uniform(-9,2),rng.uniform(0,.10)) for w in range(3) for _ in range(6)]
    bolts=np.clip((lum-190)/40,0,1)*ch*(s[...,2]>60)
    def arc(T,t0):                                            # a burst of welding: a few hard flashes
        t=(T-t0)%1; return (t<.26)*(.45+.55*(np.sin(t*TAU*31)*np.sin(t*TAU*19+1)>-.1))*smooth(0,.015,t)*(1-smooth(.22,.26,t))
    def f(T):
        o=s.copy(); n=.55*n1(T)+.55*n2(T); arcs=[arc(T,w[2]) for w in W]; tot=max(arcs)
        gain(o,fire,np.clip(.74+.34*n+.28*tot,.3,1.5),(.7,1.2,1.8)); light(o,fire*np.clip(n,0,1),(70,40,5),.8); gain(o,bolts,.55,(.1,.9,3.))
        for (x,y,_),v in zip(W,arcs):
            d2=(X+.5-x)**2+(Y+.5-y)**2; light(o,ch*np.exp(-d2/5.5),(255,250,235),1.0*v); light(o,ch*np.exp(-d2/75),(150,85,40),.62*v)
        for w,vx,vy,t0 in SP:
            t=(T-W[w][2]-t0)%1; life=.13
            if t<life: specks(o,ch*(s[...,3]>200),[(W[w][0]+vx*t/life*.8,W[w][1]+vy*t/life+9*(t/life)**2,1-t/life)],(255,225,120),.5)
        light(o,base,(75,120,85),.42*wave(T,2)+.35*tot-.15); k=bump(Y/27+3*T,.2); gain(o,strip,.7+.5*k); light(o,strip*k,(70,35,5)); gain(o,red2,.6+1.5*bump(Y/32+2*T,.2))
        gain(o,led1,.25+.85*(((T*4)%1)<.5)); gain(o,led2,.25+.95*(((T*2+.3)%1)<.6)); return o
    return s,f

def dealmaker_holosuite():
    s=load('holosuite'); r,g,b=hue(s); lum=L(s); al=s[...,3]; holo=box(13,25,67,63)*(1-smooth(0,3,Y-(63-np.abs(X-42)*.0)))*(al>200); holo*=(Y<61.5-np.clip(X-55,0,20)*.9)
    f1=np.clip((95-lum)/50,0,1)*box(26,34,33,57); f2=np.clip((95-lum)/50,0,1)*box(46,35,55,58); proj=np.clip((np.minimum(s[...,0],s[...,1])-s[...,2]-30)/60,0,1)*box(14,17,68,26)
    m1=blob(29.5,43,5.2,1.6,2.1); m2=blob(49.8,44.5,6.2,1.6,2.0); lamp=np.clip((np.minimum(s[...,1],s[...,2])-s[...,0]*.8-20)/50,0,1)*box(60,29,71,46); sky=box(14,25,38,46)*holo; n1=flow(3,14,20,0); fl=box(14,46,67,63)*holo; n2=flow(5,11,12,3); btn=np.clip((g-10)/40,0,1)*box(4,49,15,66)
    slats=box(3,10,18,18)*np.clip((s[...,0]-s[...,2]-25)/50,0,1)
    def f(T):
        dx=1.25*np.sin(TAU*T)*m1+1.25*np.sin(TAU*T+2.2)*m2; dy=-.7*np.clip(np.sin(TAU*2*T),0,1)*m1-.7*np.clip(np.sin(TAU*2*T+np.pi),0,1)*m2
        lean=np.clip((52-Y)/16,0,1); d=warp(s,dx*lean,dy*lean); o=s.copy(); m=(holo*np.clip(m1+m2,0,1))[...,None]; o[...,:3]=s[...,:3]*(1-m)+d[...,:3]*m
        sc=(Y-25)/38-2*T; band=bump(sc,.05); tail=np.clip(1-((sc)%1)*0-((-sc)%1)*3.2,0,1)
        gain(o,holo,.86+.05*np.sin(TAU*(Y/2+8*T))); light(o,holo*band,(70,95,105),.9); light(o,holo*tail,(12,28,30),.9)
        light(o,sky,(26,30,22),np.clip(n1(T),0,1)*.8); light(o,fl,(16,18,-26),np.clip(n2(T),0,1))
        glitch=((T>.44)&(T<.465))|((T>.90)&(T<.915))
        if glitch:
            row=((Y.astype(int)//3)%3==0)*2.; e=warp(o,row*holo,0*X); mm=holo[...,None]; o[...,:3]=o[...,:3]*(1-mm)+e[...,:3]*mm
        gain(o,proj,.76+.34*bump(X/27-2*T,.2)); light(o,proj*bump(X/27-2*T,.16),(35,40,70),.8)
        k=wave(T,2); gain(o,lamp,.62+.5*k); light(o,lamp,(40,70,75),.6*k); gain(o,btn,.7+.45*wave(T,2,.3)); gain(o,slats,.5+.9*bump(X/14-2*T,.2)); return o
    return s,f

def along(cost,seeds):
    """Shortest way in pixels from the seeds, where cost says how slow each pixel is: follows painted lines."""
    import heapq
    d=np.full((80,80),1e9); h=[]
    for x,y in seeds: d[y,x]=0; h.append((0.,x,y))
    while h:
        v,x,y=heapq.heappop(h)
        if v>d[y,x]: continue
        for i,j,l in ((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.41),(1,-1,1.41),(-1,1,1.41),(-1,-1,1.41)):
            a,b=x+i,y+j
            if 0<=a<80 and 0<=b<80:
                w=v+l*cost[b,a]
                if w<d[b,a]: d[b,a]=w; heapq.heappush(h,(w,a,b))
    return d

def alpha_core():
    s=load('ai_core_alpha'); lum=L(s); A=s[...,3]/255
    rad=np.hypot(X-41.5,Y-36); ball=(1-smooth(24.5,26,rad))*(1-blob(23,51,8.5,1.5)); halo=smooth(24,26.5,rad)*(A<.9)*(Y<64)*(1-box(48,50,80,80))*(1-box(0,57,80,80))
    fine=lum-blur(lum,2.2); line=np.clip((fine+4)/34,0,1)*ball                                  # the bright circuit lines
    chips=[(46,31),(45,48),(32,33)]; way=along(1+7*(1-line)**2,chips)
    chip=blob(47,30.5,6,3)+.8*blob(45.5,48,5,3)+.5*blob(32,33.5,4,2.5); chip=np.clip(chip,0,1)*ball
    r=np.random.default_rng(4); lane=blur(r.random((80,80)),3.2); lane=(lane-lane.mean())/lane.std()*.16
    # the cable: from the plug round to the fibres, then out to their tips
    cab=((lum*A>38)&(((Y>58)&(X<49))|((X>=47)&(Y>50)&(X+Y>112)))).astype(float); run=along(1+30*(1-cab),[(19,58)]); end=run[(X>=47)&(cab>0)].max(); run=run/end
    fib=cab*(X>=48)*np.clip((s[...,2]-s[...,0]*.6)/90,0,1); cord=cab*(X<49)*np.clip(lum/110,0,1)
    tips=[(64.3,54.7),(67.2,55),(73.7,55),(75.4,59.6),(69.8,64.8),(64.6,72)]; tip=sum(np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/7.) for x,y in tips); far=[run[int(y),int(x)] for x,y in tips]
    plug=blob(23,51,8,1.5)*np.clip((lum-95)/80,0,1)
    def f(T):
        o=s.copy(); beat=bump(2*T,.13); p=bump(way/30-2*T+lane,.105); q=bump(way/17-4*T+lane*2+.4,.10)
        gain(o,ball,.84+.10*wave(T,2,.25),(1.9,1.15,.55)); gain(o,line,.94+.12*beat)
        light(o,line*p,(95,150,105),1.0); light(o,line*q,(45,85,70),.55); light(o,ball*p,(6,22,46),.8)
        light(o,chip,(75,95,60),.85*beat); o[...,3]*=1+halo*(.30*beat-.22)
        c=bump(run*.9-2*T+.25,.055); light(o,cord*c,(60,95,120),1.05); light(o,fib*c,(120,140,120),1.1); light(o,plug,(90,75,45),.7*bump(2*T-.2,.10))
        gain(o,fib,.84)
        for (x,y),d in zip(tips,far):
            k=bump(d*.9-2*T+.25,.085); m=np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/7.); w=np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/16.)*(X>48)
            gain(o,np.clip(m*1.3,0,1),.66+.5*k,(1.8,.8,.7)); light(o,w,(80,160,170),.75*k); o[...,3]=np.maximum(o[...,3],np.where(X>48,w*k*150,0))
        return o
    return s,f

def cable(s,cab,start,split,tips,cord_col,fib_col,tip_col,tint):
    """Light that runs down an AI core's cable and out to the fibre tips, twice a loop."""
    lum=L(s); cab=cab.astype(float); run=along(1+30*(1-cab),[start]); run=run/run[(X>=split)&(cab>0)].max()
    fib=cab*(X>=split+1)*np.clip((s[...,:3].max(-1)-35)/90,0,1); cord=cab*(X<split+2)*np.clip(lum/110,0,1); far=[run[int(y),int(x)] for x,y in tips]
    def go(o,T):
        c=bump(run*.9-2*T+.25,.055); light(o,cord*c,cord_col,1.05); gain(o,fib,.84); light(o,fib*c,fib_col,1.1)
        for (x,y),d in zip(tips,far):
            k=bump(d*.9-2*T+.25,.085); r2=(X+.5-x)**2+(Y+.5-y)**2; w=np.exp(-r2/16.)*(X>split)
            gain(o,np.clip(np.exp(-r2/7.)*1.3,0,1),.66+.5*k,tint); light(o,w,tip_col,.75*k); o[...,3]=np.maximum(o[...,3],np.where(X>split,w*k*150,0))
    return go

def gamma_core():
    s=load('ai_core_gamma'); r,g,b=hue(s); lum=L(s); A=s[...,3]>60; rad=np.hypot((X-36.3)/22,(Y-35)/20.5); disc=1-smooth(.86,.92,rad)
    lamps=[(36.6,37.2),(39.4,35.8),(42.2,33.8),(45.4,32.)]; lamp=[np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/4.) for x,y in lamps]
    red=np.clip((r-62)/60,0,1)*disc*(1-np.clip(sum(lamp),0,1)); way=along(1+7*(1-red)**2,[(41,35)])
    pale=np.clip((lum-120)/90,0,1)*disc*(1-np.clip(sum(lamp),0,1)); near=np.exp(-((X-41)**2+(Y-35)**2)/190)*disc
    go=cable(s,(lum*A>34)&(((Y>47)&(X<50)&(rad>1.06))|((X>=49)&(Y>43)&(X+Y>105))),(17,49),49,[(64.3,47.6),(67.2,47.8),(73.8,48),(75.3,52.5),(69.6,57.7),(64.4,65)],(125,80,70),(120,130,90),(165,150,110),(1.2,1.1,1.4))
    on=[(0,.0),(1,.07),(2,.14),(3,.21)]
    def f(T):
        o=s.copy(); tot=0
        for i,ph in on:
            k=np.clip(bump(2*T-ph,.10)+.55*bump(4*T-ph*1.5-.55,.05),0,1); tot=tot+k; gain(o,np.clip(lamp[i]*1.3,0,1),.50+.62*k,(.12,.75,2.2)); light(o,lamp[i],(70,90,90),.9*k)
        gain(o,red,.70+.12*wave(T,2)); light(o,red*bump(way/26-2*T+.1,.12),(150,75,40),1.1); light(o,near,(70,26,10),.30*tot); light(o,pale*near,(70,45,30),.35*tot); go(o,T); return o
    return s,f

def beta_core():
    s=load('ai_core_beta'); r,g,b=hue(s); lum=L(s); A=s[...,3]>60; body=(Y<59)*(1-box(0,51,29,80))
    big=(34.8,25.); small=(42.3,35.5); G=np.exp(-((X+.5-big[0])**2+(Y+.5-big[1])**2)/42.); H=np.exp(-((X+.5-small[0])**2+(Y+.5-small[1])**2)/15.)
    green=np.clip((g-14)/45,0,1)*body; wire=green*(1-np.clip(1.2*G+1.2*H,0,1)); way=along(1+7*(1-green)**2,[(34,24)])
    metal=np.clip((np.minimum(s[...,0],s[...,1])-s[...,2]-20)/60,0,1)*body; sheen=np.exp(-((X-34.8)**2+(Y-25)**2)/330)*A*(s[...,3]>200)
    go=cable(s,(lum*A>34)&(((X<29)&(Y>51)&(Y<62))|((X<43)&(Y>=60))|((X>=42)&(Y>52)&(X+Y>106))),(26,52),42,[(55.8,56.6),(59.2,56.8),(66,57),(67.5,61.4),(61.8,66.7),(56.4,74)],(115,95,55),(95,140,75),(130,165,105),(1.5,.9,1.3))
    n=flow(7,9,6,10,churn=2)
    def f(T):
        o=s.copy(); a=bump(2*T,.15); c=bump(2*T-.16,.12)
        gain(o,np.clip(G*1.4,0,1)*np.clip(green+(lum>190),0,1),.70+.36*a+.07*n(T),(2.4,.12,2.2)); light(o,G*(.35+green),(90,110,85),.75*a)
        gain(o,np.clip(H*1.4,0,1),.72+.36*c,(1.9,.12,2.2)); light(o,H,(85,95,80),.75*c)
        gain(o,wire,.80,(1.3,.8,1.2)); light(o,wire*bump(way/34-2*T+.02,.10),(95,140,60),1.15); light(o,wire*bump(way/20-4*T+.5,.08),(35,70,20),.7)
        light(o,sheen*metal,(22,52,14),.8*a); go(o,T); return o
    return s,f

def omega_core():
    s=load('ai_omega_core'); r,g,b=hue(s); lum=L(s); al=s[...,3]; solid=smooth(150,230,al)
    eye=[(blob(41.9,28.5,7.2,1.6),0.),(blob(21.6,39.4,2.6,1.2,2.4),.34),(blob(53.4,53.6,4.6,1.4,.75),.67)]
    grid=blob(40,49,9.5,3.5,1.25)*solid; pink=np.clip((np.minimum(s[...,0],s[...,2])-s[...,1]-25)/60,0,1)*solid
    fine=np.clip((lum-blur(lum,2.2)+4)/34,0,1)*solid; way=along(1+6*(1-fine)**2,[(42,36),(53,53),(22,40)])
    spikes=[(20,9,.0),(10,18,.35),(60,10,.6),(72,33,.15),(74,46,.8),(5,50,.5),(13,71,.25),(58,70,.7)]
    out=[(np.exp(-((X-x)**2+(Y-y)**2)/52.),np.arctan2(y-40,x-40),ph) for x,y,ph in spikes]; edge=smooth(24,31,np.hypot(X-40,Y-39))
    cell=np.random.default_rng(3).random((80,80)); cell2=np.random.default_rng(8).integers(2,6,(80,80)); n1=flow(2,30,24,-12); n2=flow(9,18,-14,10,churn=2)
    facet=np.clip((s[...,2]-90)/120,0,1)*solid
    def f(T):
        dx=0*X; dy=0*X; spark=0*X
        for m,a,ph in out:
            w=np.sin(TAU*(2*T+ph))*.75+np.sin(TAU*(3*T+ph*2))*.4; m=m*edge; dx=dx-np.sin(a)*w*m; dy=dy+np.cos(a)*w*m; spark=spark+m*bump(2*T-ph,.13)
        o=warp(s,dx,dy); blue=np.clip((o[...,2]-o[...,0])/90,0,1)*(o[...,3]>30); light(o,spark*blue,(80,130,90),1.0)
        n=n1(T)*.7+n2(T)*.4; gain(o,facet,1+.17*n,(1.3,1.2,.5)); light(o,facet*np.clip(n-.15,0,1),(22,20,30),.9)
        tw=(np.sin(TAU*(cell2*T+cell))>.72); light(o,grid*tw,(70,75,55),.75); gain(o,grid*(np.sin(TAU*(cell2*T+cell+.45))>.8),.72)
        light(o,fine*bump(way/24-2*T,.11),(80,85,70),.8); k=wave(T,1,.1); light(o,pink,(70,8,45),.8*bump((X+Y)/60-2*T,.18)); gain(o,pink,.94+.08*k)
        for m,ph in eye:
            p=bump(2*T-ph,.14); gain(o,m,.80+.26*p,(1.5,1.1,.5)); light(o,m,(75,90,60),.65*p)
        return o
    return s,f

def glint(name,pos,face,spots,face_col,spot_col,width=.085,amt=.95,base=.96):
    """Light passes over the painted faces once a loop. pos: when it reaches a pixel, 0 to 1."""
    s=load(name); A=(s[...,3]>200).astype(float)
    def f(T):
        o=s.copy(); at=-.2+T*1.4; w=np.exp(-((pos-at)/width)**2); gain(o,A,base+(1-base)*3.5*np.exp(-((pos-at+.05)/.17)**2)*A); light(o,face*w,face_col,amt)
        for x,y in spots:
            k=np.exp(-((at-pos[int(y),int(x)]-.02)/.045)**2); d=(X-x)**2+(Y-y)**2; light(o,A*np.exp(-d/1.3),spot_col,.9*k); light(o,A*np.exp(-d/9),np.asarray(spot_col)*.32,.6*k)
        return o
    return s,f
def rare_metals():
    s=load('raremetals'); lum=L(s); A=s[...,3]>200; pos=np.full((80,80),2.); C=[(38.7,10,12,55,17.5),(23.1,10,24,68,29.8),(54.4,10.2,25,68,31.)]
    for i,(cx,hw,y0,y1,lid) in enumerate(C):                                                 # a bright line that travels round each cylinder
        m=(np.abs(X+.5-cx)<=hw)&(Y>=y0)&(Y<=y1)&((X+.5-cx)**2/hw**2+((Y-lid)/6.2)**2<1.1)|(np.abs(X+.5-cx)<=hw)&(Y>lid)&(Y<=y1)
        if i==0: m=m&~((np.abs(X+.5-54.4)<=10.4)&(Y>30-5.5*np.sqrt(np.clip(1-((X+.5-54.4)/10.4)**2,0,1))))&~((np.abs(X+.5-23.1)<=10.2)&(Y>29-5.5*np.sqrt(np.clip(1-((X+.5-23.1)/10.2)**2,0,1))))
        turn=np.arcsin(np.clip((X+.5-cx)/hw,-1,1))/np.pi+.5; pos=np.where(m,[.22,.06,.38][i]+turn*.42-np.where(Y<lid+5,.03,0),pos)
    return glint('raremetals',pos,np.clip((lum-40)/110,0,1)*A,[(23,28),(38,17),(55,30)],(80,85,115),(235,240,255),width=.06,amt=1.,base=.94)

def supplies():
    """One lamp on the front blinks, slowly. Everything else stays still."""
    s=load('supplies'); lamp=np.clip(1.3*np.exp(-((X+.5-39.5)**2+(Y+.5-41.5)**2)/4.),0,1)*box(37,37,42,45)
    def f(T): o=s.copy(); gain(o,lamp,1-.62*smooth(-.35,.35,-np.cos(TAU*2*T))); return o
    return s,f

def fuel():
    """The two round buttons on the front light up in turn. Everything else stays still."""
    s=load('fuel'); disc=[blob(x-.5,y-.5,3.7,1.) for x,y in((36.8,42.2),(36.8,29.))]
    def f(T):
        o=s.copy()
        for i in (0,1): c=.5-.5*np.cos(TAU*(T-.5*i)); c=c**1.5; gain(o,disc[i],.80+.20*c); light(o,disc[i],(70,95,60),.95*c)
        return o
    return s,f

def over(o,m,col):                                           # paints light onto empty pixels too
    m=np.clip(m,0,1); a=o[...,3]/255; n=m+a*(1-m); q=np.maximum(n,1e-3)[...,None]
    o[...,:3]=(np.asarray(col,float)*m[...,None]+o[...,:3]*(a*(1-m))[...,None])/q; o[...,3]=n*255

def planetkiller():
    """The red nose glows and dims, slowly."""
    s=load('planetkiller'); r,_,_=hue(s); nose=smooth(44,62,X)*np.clip(r/45,0,1)*(s[...,3]>150); tip=nose*smooth(56,74,X)
    def f(T): o=s.copy(); k=.5-.5*np.cos(TAU*T); gain(o,nose,.50+.62*k,(.75,1.15,1.15)); light(o,tip,(60,14,8),k); return o
    return s,f

def janus():
    """New lines of text scroll up the small screen."""
    s=load('janus_device'); r=np.random.default_rng(12); edge=13.2-(Y-7)*.42; tilt=(X-13)*.2; area=smooth(-.6,.4,X-edge)*(1-smooth(22.2,23.4,X+(Y-7)*.35))*smooth(5.6,6.6,Y-tilt)*(1-smooth(12.9,13.6,Y-tilt))
    dark=((L(s)<62)&(box(10,6,26,15)>0)).astype(float)+1e-6; back=np.stack([blur(s[...,c]*dark,1.6)/blur(dark,1.6) for c in range(3)],-1)
    text=[(0,5,6.5,8.5),(1,8,0,0),(0,3,4.5,9),(1,6,0,0),(0,8.5,0,0),(1,3.5,5,7),(0,6,7.5,9),(1,5,0,0)]; pitch=1.95
    def f(T):
        o=s.copy(); at=T*8; k=int(at); part=at-k; m=np.zeros((80,80)); up=smooth(0,.22,part)
        for j in range(-1,4):
            a0,a1,b0,b1=text[(k+j)%8]; y0=6.8+pitch*(j+1-up); x=X-(13.2-(y0-7)*.42); lim=99 if j<3 else 10*smooth(.25,.95,part); row=np.clip(1.05-np.abs(Y-tilt-y0),0,1)
            m+=row*(((x>=a0-.3)&(x<a1))|((x>=b0-.3)&(x<b1)))*(x<lim)
        o[...,:3]=o[...,:3]*(1-area[...,None])+back*area[...,None]; m=(np.clip(m,0,1)*area*.95)[...,None]; o[...,:3]=o[...,:3]*(1-m)+np.array([112,208,192.])*m; return o
    return s,f

def wormhole_anchor():
    """The pink ball pulses, then the three small eyes answer one after another."""
    s=load('wormhole_anchor'); r,g,b=hue(s); pink=np.clip((-g-25)/60,0,1); ball=blob(38.8,32.3,6.3,1.2); eyes=[(49.4,9.6),(55.3,51.6),(15.1,31.6)]; cup=blob(39,31,12,3)*(1-ball)
    spots=[np.clip(pink*blob(x,y,3.2,.8),0,1) for x,y in eyes]; rims=[blob(x,y,4.6,1.6)*(1-q) for (x,y),q in zip(eyes,spots)]
    def f(T):
        o=s.copy(); k=bump(T-.12,.13); gain(o,ball,.62+.48*k); light(o,ball*np.exp(-((X-38)**2+(Y-32)**2)/18),(60,110,50),k); light(o,cup,(120,25,105),.62*k)
        for i in (0,1,2): c=bump(T-.42-.15*i,.075); gain(o,spots[i],.45+.65*c); light(o,spots[i],(70,120,70),.9*c); light(o,rims[i],(75,5,65),.8*c)
        return o
    return s,f

def wormhole_scanner():
    """A charge builds up at the base, then a spark runs out along the gap between the blades."""
    s=load('wormhole_scanner'); r,g,b=hue(s); A=s[...,3]/255; pink=np.clip((-g-8)/45,0,1)*A; base=pink*box(42,60,56,74); core=pink*box(38,36,58,51); r=np.random.default_rng(6); J=r.uniform(-1,1,(16,2,7))
    P,Q=np.array([41.,37.5]),np.array([5.5,9.]); d=Q-P; ln=np.hypot(*d); e=d/ln; n=np.array([-e[1],e[0]]); u=(X-P[0])*e[0]+(Y-P[1])*e[1]; w=(X-P[0])*n[0]+(Y-P[1])*n[1]
    def arc(at,half,j):                                        # one jagged thread across the gap
        q=np.interp(w,np.linspace(-half,half,7),j*1.7); q=q*np.clip(1-(w/half)**2,0,1); return np.clip(1.15-np.abs(u-at-q),0,1)*(np.abs(w)<half+.6)
    def f(T):
        o=s.copy(); c=smooth(.02,.58,T)*(1-smooth(.62,.72,T)); gain(o,base,.45+.75*c); light(o,base,(70,60,70),c*(.8+.2*np.sin(TAU*T*14))); c2=smooth(.35,.62,T)*(1-smooth(.66,.80,T)); gain(o,core,.62+.45*c2); light(o,core,(50,60,50),c2)
        go=(T-.62)/.20
        if 0<go<1:
            at=ln*go**1.15; half=4.6; fade=min(1,go*8)*min(1,(1-go)*5); k=int(T*96)//2%16
            glow=np.exp(-((u-at)/3.2)**2-(w/3.4)**2)+.45*np.exp(-np.clip(at-u,0,99)/6)*np.exp(-(w/1.6)**2)*(u<at)*(u>0); over(o,glow*.85*fade,(255,120,250)); light(o,A*np.exp(-((u-at)/4.5)**2-(w/8)**2),(120,45,115),fade)
            over(o,arc(at,half,J[k,0])*fade,(255,235,255)); over(o,arc(at-3.5,half,J[k,1])*fade*.5,(255,165,250)); over(o,np.exp(-((u-at)**2+w**2)/4.5)*fade,(255,250,255))
        return o
    return s,f

def fragment_fabricator():
    """The light in the mouth flickers, as if something is being made inside."""
    s=load('fragment_fabricator'); lum=L(s); warm=(s[...,0]+s[...,1])/2-s[...,2]; m=box(13,24,44,52)*np.clip((lum-85)/90,0,1)*np.clip((warm+2)/14,0,1); m*=1-box(22,42,30,60)*(warm<12); deep=blob(28.5,37,8.5,3,1.1)*(lum<70)*box(18,28,38,48); near=blob(28.5,38,19,8,.9)*(1-m)*(1-deep)*(s[...,3]>150)
    r=np.random.default_rng(17); w=[(int(k),a,ph) for k,a,ph in zip((1,2,3,5,8,13),(.9,.9,.8,.6,.4,.22),r.uniform(0,TAU,6))]; v=lambda T:sum(a*np.sin(TAU*k*T+ph) for k,a,ph in w); q=np.array([v(i/96) for i in range(96)]); lo,hi=q.min(),q.max()
    def f(T): o=s.copy(); k=s1((v(T)-lo)/(hi-lo)); gain(o,m,.62+.44*k,(.9,.95,1.25)); light(o,m,(20,18,2),k); light(o,deep,(66,60,23),k**1.4); light(o,near,(17,15,5),k); return o
    return s,f

def threat_processing_unit():
    """Green light runs along the lines into the ring, the small lamps blink."""
    s=load('threat_processing_unit'); R,G,B=s[...,0],s[...,1],s[...,2]; lamps=[(32.5,11.5,2,1.6),(45,14.3,2.6,1.6),(58.3,31.6,2.6,1.8),(58.7,39.8,4.2,1.8),(11,46,2.6,1.6),(39.5,61.3,2.6,1.6)]
    green=np.clip((G-np.maximum(R*.98,B)-3)/22,0,1)*(s[...,3]>150); line=np.clip((G-B-25)/35,0,1)*(G>=R-6)*(s[...,3]>150); spots=[blob(x,y,a,.8,b/a)*green for x,y,a,b in lamps]; rest=np.clip(np.maximum(green,line)*(1-sum(spots)),0,1)
    d=np.hypot(X-39,Y-40); ring=rest*(1-smooth(17.5,19.5,d)); run=rest-ring; out=np.clip((d-18)/16,0,1.1)
    def f(T):
        o=s.copy(); p=bump(2*T+out*.62,.12); arrive=bump(2*T-.10,.16); gain(o,run,.55+.55*p); light(o,run,(55,110,50),p); gain(o,ring,.62+.42*arrive); light(o,ring,(35,75,40),.8*arrive)
        for i,q in enumerate(spots): c=smooth(.35,.65,wave(T,(2,1,2,1,2,1)[i],i*.37)); gain(o,q,.35+.72*c); light(o,q,(35,70,35),.8*c)
        return o
    return s,f

def shrouded_substrate():
    """The orb turns; the coils and the bright ring around it stay still."""
    s=load('shrouded_substrate'); k=3; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k; cx,cy,R=37.2,33.8,18.7; down=lambda w:w.reshape(80,k,80,k).mean((1,3))
    left=np.interp(y,[0,20,22,24,25,27,28,29,31,33,36,41,43,52],[21,22,23.5,25.5,27,30,33,35,36,38,39,39,38,38.5]); dx,dy=(x-cx)/R,(y-cy)/R; rr=np.hypot(dx,dy); area=down(np.clip((1-rr)*R*1.2,0,1)*np.clip(x-left,0,1))
    a=.52; u=dx*np.cos(a)+dy*np.sin(a); h=-dx*np.sin(a)+dy*np.cos(a); z=np.sqrt(np.clip(1-np.minimum(rr,.999)**2,0,1)); b=.30; lat=np.arcsin(np.clip(h*np.cos(b)-z*np.sin(b),-1,1)); lon=np.arctan2(u,z*np.cos(b)+h*np.sin(b))
    r=np.random.default_rng(23); W=[(2*int(r.integers(1,12)),r.uniform(4,22),r.uniform(0,TAU),r.uniform(0,TAU)) for _ in range(34)]; bias=np.interp(lat,[-1.6,-.95,-.5,-.15,.2],[1.6,.75,.10,-.75,-2.6])
    deep=np.array([172,12,46.])*smooth(-.25,.75,lat+.15*u)[...,None]; edge=1-.22*smooth(.8,1.,rr)
    def f(T):
        o=s.copy(); w=sum(np.sin(q*(lon-np.pi*T)+c1+1.2*np.sin(l*lat+c2))/(.8+.045*q) for q,l,c1,c2 in W)/3.2+bias; red=np.clip(w*4+.5,0,1)[...,None]; half=np.clip(w*2.2+1.5,0,1)[...,None]
        c=deep*(1-half)+half*np.array([58,0,4.]); c=c*(1-red)+red*np.array([255,4,6.]); c=np.stack([down(c[...,i]*edge) for i in range(3)],-1); m=area[...,None]; o[...,:3]=o[...,:3]*(1-m)+c*m; return o
    return s,f,144

def shrouded_thunderhead():
    """Lightning strikes in a new shape each time, the cloud above lights up with it."""
    s=load('shrouded_thunderhead'); inside=box(16,14,51,61)*(1-box(21,56,24,64))*(1-box(33,59,36,64)); low=inside*smooth(43,46,Y); hot=np.clip((s[...,0]-95)/60,0,1)*low; cool=((s[...,0]<95)*low)+1e-6
    back=np.stack([blur(s[...,c]*cool,1.8)/blur(cool,1.8) for c in range(3)],-1); calm=s.copy(); calm[...,:3]=s[...,:3]*(1-hot[...,None])+back*hot[...,None]; cloud=inside*(1-smooth(36,44,Y)); core=inside*np.exp(-((X-34.5)**2+(Y-39)**2)/40); r=np.random.default_rng(9)
    def bolt(x0,y0,x1,y1,wd,jag):
        n=8; px=np.linspace(x0,x1,n)+np.r_[0,r.uniform(-jag,jag,n-2),0]; py=np.linspace(y0,y1,n); d=np.full((80,80),99.)
        for i in range(n-1):
            ex,ey=px[i+1]-px[i],py[i+1]-py[i]; q=np.clip(((X+.5-px[i])*ex+(Y+.5-py[i])*ey)/(ex*ex+ey*ey),0,1); d=np.minimum(d,np.hypot(X+.5-px[i]-q*ex,Y+.5-py[i]-q*ey))
        return np.clip(wd-d,0,1),np.exp(-(d/2.2)**2)
    S=[]
    for main,side in (((18,60),((37,60),(44,54))),((40,61),((27,58),(47,52))),((28,61),((46,60),(20,52)))):
        m,g=bolt(34.3,41,*main,1.45,2.1); n=np.zeros((80,80))
        for e in side: a,b=bolt(35.5,43,*e,1.05,1.7); n=np.maximum(n,a); g=np.maximum(g,b*.6)
        S.append((m,n,g))
    def f(T):
        o=calm.copy(); tot=0
        for i,(m,n,g) in enumerate(S):
            p=(T-i/3)%1; v=smooth(0,.018,p)*np.exp(-np.clip(p-.018,0,9)/.12)*(1+.22*np.sin(TAU*p*21)*(p<.2))*smooth(.333,.25,p)
            tot+=v; light(o,g*inside,(120,8,70),.75*v); a=(np.clip(m+.75*n,0,1)*inside*np.clip(v*1.35,0,1))[...,None]; o[...,:3]=o[...,:3]*(1-a)+np.array([255,70,250.])*a; light(o,m*inside*smooth(56,42,Y),(60,130,40),.8*v)
        gain(o,cloud,.62+.50*tot,(1,1,1)); light(o,cloud*smooth(16,34,Y),(34,2,14),tot); gain(o,core,.80+.22*tot); return o
    return s,f

def shrouded_mantle():
    """The black tendrils sway in the red liquid."""
    s=load('shrouded_mantle'); W=blob(47.5,37.5,18.5,5.,1.); W*=smooth(32.5,37,X); a=(X-28)*.7071+(Y-18)*.7071; c=(X-28)*.7071-(Y-18)*.7071; reach=smooth(4,30,a)
    def f(T):
        v=2.5*np.sin(TAU*T-a*.10+c*.05)+.9*np.sin(TAU*2*T+a*.16-c*.17); l=.8*np.sin(TAU*T+c*.22+1); m=W*reach; w=warp(s,m*(v+l)*.7071,m*(-v+l)*.7071); return w
    return s,f,144

def shrouded_lens():
    """The two sparks twinkle in turn, the red swirl drifts around them."""
    s=load('shrouded_lens'); area=box(22,15,57,60)*smooth(21.5,24,X)*smooth(57,52,X)*smooth(15,18,Y)*smooth(60,56,Y); P=[(38.3,37.2),(45.6,49.3)]; lum=L(s); near=[np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/q) for (x,y),q in zip(P,(16,22))]; white=np.clip((s[...,1]-110)/90,0,1); spark=[np.clip(n*1.4,0,1)*white for n in near]
    u,v=X-39,Y-39; rad=np.hypot(u,v); th=np.arctan2(v,u); win=area*np.exp(-(rad/19)**6); rest=area*(1-np.clip(near[0]*1.5+near[1]*1.5,0,1)); n=flow(12,9,5,-6,churn=1)
    ray=[np.maximum(np.exp(-((X+.5-x)/.62)**2)*np.exp(-np.abs(Y+.5-y)/3.2),np.exp(-((Y+.5-y)/.62)**2)*np.exp(-np.abs(X+.5-x)/3.2)) for x,y in P]
    def f(T):
        g=win*(.13*np.sin(TAU*T+rad*.10)+.035*np.sin(TAU*2*T-rad*.25)); q=n(T); w=warp(s,-v*g+win*.5*q,u*g+win*.4*np.roll(q,17,0)); o=w; hold=np.clip(near[0]*1.6+near[1]*1.6,0,1)[...,None]; o[...,:3]=o[...,:3]*(1-hold)+s[...,:3]*hold; o[...,3]=s[...,3]
        gain(o,rest,.88+.20*np.sin(2*th-TAU*T+rad*.22))
        for i in (0,1): c=bump(T-.2-.5*i,.16); gain(o,spark[i],.50+.54*c,(.12,1.7,.7)); light(o,ray[i]*area,(200,150,190),.85*c); light(o,near[i]*area,(70,20,50),.6*c)
        return o
    return s,f,144

def heavy_machinery():
    """The drill bit goes down a little, works, and comes up again."""
    s=load('heavymachinery'); x0,x1,top=22,32,44
    def f(T):
        o=s.copy(); d=3.*(smooth(.12,.34,T)-smooth(.66,.88,T)); d+=.28*np.sin(TAU*T*24)*smooth(.34,.38,T)*smooth(.66,.62,T); src=np.maximum(Y-d,top); p=np.concatenate([s[...,:3]*s[...,3:]/255,s[...,3:]],-1); q=sample(p,X,np.where(Y<top,Y,src)); q=np.where((Y>=53+d)[...,None],0,q)
        under=np.concatenate([s[...,:3]*s[...,3:]/255,s[...,3:]],-1); under=np.where((Y<53)[...,None],0,under); c=q+under*(1-q[...,3:]/255); m=(X>=x0)&(X<x1)&(Y>=top)&(Y<58); c[...,:3]*=255/np.maximum(c[...,3:],1e-3); o=np.where(m[...,None],c,o); return o
    return s,f

def organics():
    """The green lamp on top of each cylinder goes black and lights up again, each at its own pace."""
    s=load('organics'); P=[(40.3,10.2,6.2,3.6,2,.10),(20.4,28.3,6.4,3.6,3,.02),(58.4,27.6,6.0,3.8,4,.17)]; M=[]
    for x,y,a,b,n,p in P:
        lamp=np.clip(((s[...,1]-s[...,2])-70)/60,0,1)*blob(x,y,a,.5,b/a); rim=np.exp(-((X-x)/7)**2-((Y-y-5)/3.6)**2)*(1-lamp); M.append((lamp,rim,n,p))
    def f(T):
        o=s.copy()
        for lamp,rim,n,p in M:
            q=(n*T+p)%1; v=smooth(.0,.05,q)*smooth(.62,.56,q); gain(o,lamp,.05+.97*v); gain(o,rim,.74+.26*v)
        return o
    return s,f,144

def organs():
    """The organ wobbles and beats in its red jar."""
    s=load('organs'); jar=box(29,12,55,53)*smooth(28.5,31,X)*smooth(55,52.5,X)*smooth(52,49,Y)*smooth(12,17,Y); streak=smooth(37.5,36,X)*smooth(35,38,Y); body=blob(43,35,14.5,5,1.22)*jar*(1-streak); r=s[...,0]; vein=body*np.clip((r-45)/60,0,1)*np.clip((150-r)/40,0,1); shine=np.exp(-((X-37)**2+(Y-15.5)**2)/14)
    def beat(T): t=(3*T)%1; return np.exp(-((t-.12)/.06)**2)+.6*np.exp(-((t-.34)/.08)**2)
    def f(T):
        h=beat(T); dy=Y-35; sway=1.5*np.sin(TAU*T)*(-dy/14); jelly=.95*np.sin(TAU*3*T-dy*.24)+.5*np.sin(TAU*2*T+dy*.4+1); k=.085*h
        d=warp(s,body*(sway+jelly+(X-43)*k),body*(.9*np.sin(TAU*2*T+(X-43)*.16)+dy*k*.8)); o=s.copy(); m=(jar*(1-streak)*(1-np.clip(shine*1.5,0,1)))[...,None]; o[...,:3]=s[...,:3]*(1-m)+d[...,:3]*m
        light(o,vein,(105,12,8),.25+.9*h); gain(o,jar*(1-body),.90+.10*h); return o
    return s,f,144

def drugs():
    """Light blobs rise, merge and sink in the pink liquid, like in a lava lamp."""
    s=load('recdrugs'); k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k; down=lambda w:w.reshape(80,k,80,k).mean((1,3)); rg=np.random.default_rng(12); al=s[...,3]>200; tubes=[]
    for (x0,y0,x1,y1,h0,h1),nb in zip(((29.7,19.,23.2,52.,4.7,4.6),(42.7,18.,40.5,53.,4.9,4.),(55.2,22.,57.2,51.,3.4,2.9)),(6,6,5)):
        c=lambda v,x0=x0,y0=y0,x1=x1,y1=y1:x0+(x1-x0)*(v-y0)/(y1-y0); w=lambda v,y0=y0,y1=y1,h0=h0,h1=h1:h0+(h1-h0)*(v-y0)/(y1-y0)
        area=((np.abs(X+.5-c(Y+.5))<w(Y+.5))&(Y>=y0)&(Y<y1-1)&al&(s[...,0]>150)).astype(float); q=[]
        rows=np.arange(80); tone=np.stack([np.interp(rows,[y0,y0+8,(y0+y1)/2,y1-6,y1],v) for v in ([225,255,255,255,255],[14,16,24,70,110],[72,130,195,235,245])],-1)
        side=1-.30*smooth(.45,1.,np.abs((X+.5-c(Y+.5))/w(Y+.5)))+.10*np.exp(-(((X+.5-c(Y+.5))/w(Y+.5)+.35)/.25)**2); base=tone[Y.astype(int)]*side[...,None]
        for i in range(nb): q.append((rg.uniform(1.75,2.75)*(h1/4)**.7,(i+rg.uniform(-.25,.25))/nb,rg.uniform(-.38,.38),rg.uniform(0,1),rg.uniform(.72,1.)))
        tubes.append((area,base,q,c,w,y0,y1))
    def f(T):
        o=s.copy()
        for area,base,q,c,w,y0,y1 in tubes:
            H=y1-y0; cu=(x-c(y))/w(y); F=np.exp(-(y1-1-y)/2.3)*1.7*(1+.25*np.sin(TAU*T+cu*2))+.55*np.exp(-(y-y0)/1.6)
            for r,p,u,p2,top in q:
                g=.5-.5*np.cos(TAU*(T+p)); g=s1(g); py=y1+1-g*top*(H-1); px=c(py)+(u+.22*np.sin(TAU*(T+p2)))*w(py); st=1+.35*abs(np.sin(TAU*(T+p))); F=F+(r*r)/(((x-px)*st**.5)**2+((y-py)/st)**2+.35)
            m=down(np.clip((F-1.)*2.2+.5,0,1)); core=down(np.clip((F-1.9)/2.6,0,1)); warm=smooth(y0,y1,Y); lava=np.stack([np.full((80,80),255.),130+70*warm+50*core,225+25*warm],-1); col=base*(1-m[...,None])+lava*m[...,None]; a=area[...,None]; o[...,:3]=o[...,:3]*(1-a)+col*a
        return o
    return s,f,144

def hand_weapons():
    """Both barrels fire: three heavy shots from the upper one, a burst from the lower one."""
    s=load('heavyweapons'); A=s[...,3]/255; slide=box(66,16,80,27); fixed=s*(1-slide)[...,None]; tip=s*slide[...,None]
    shots=[('a',.06),('a',.19),('a',.32)]+[('b',.54+.062*i) for i in range(5)]
    def f(T):
        ka=kb=0; fl=[]
        for g,t0 in shots:
            p=((T-t0)%1)*N; e=np.exp(-p/(2.6 if g=='a' else 1.7))*(p<18)
            if g=='a': ka+=np.exp(-p/3.2)*(p<24)
            else: kb+=np.exp(-p/2.2)*(p<18)
            if p<7: fl.append((g,p,t0))
        w=smooth(42,31,Y); o=warp(fixed,-np.round(2*ka)*(w>.5)-np.round(kb)*(w>.5),0*w); b=warp(tip,-np.round(2*ka)-np.round(4*kb),np.round(kb)); b*=(X>=65)[...,None]; ab=b[...,3:]/255; ao=o[...,3:]/255; al=ab+ao*(1-ab); o[...,:3]=(b[...,:3]*ab+o[...,:3]*ao*(1-ab))/np.maximum(al,1e-3); o[...,3]=al[...,0]*255
        for g,p,t0 in fl:
            (x0,y0),ux,uy,ln,wd=((54.-np.round(2*ka),12.2),.968,-.25,21.,4.6) if g=='a' else ((77.6-np.round(4*kb),20.4+np.round(kb)),.95,-.31,9.,3.6)
            u=(X+.5-x0)*ux+(Y+.5-y0)*uy; v=-(X+.5-x0)*uy+(Y+.5-y0)*ux; e=np.exp(-p/(2.1 if g=='a' else 1.5)); L_=ln*(.75+.25*np.sin(t0*97+p)); q=np.clip(u/L_,0,1); half=wd*(np.sqrt(q+.04)*(1-q)**.8*1.75+.15)*(.55+.45*e)
            m=np.clip(half-np.abs(v)+.5,0,1)*(u>-.6)*(u<L_); star=np.exp(-(v/(wd*1.5))**2*2.2-np.abs(u-1.4)/1.1)
            glow=np.exp(-((u-3)**2+v*v)/(34 if g=='a' else 16)); mm=np.clip(m+.85*star,0,1)*np.clip(e*1.7,0,1); hot=np.clip(1.25-np.abs(v)/np.maximum(half,.4)*.8-q*.7,0,1)*e**.6
            col=np.stack([np.full((80,80),255.),130+125*np.clip(hot*1.5,0,1),25+215*np.clip(hot*1.5-.35,0,1)],-1); light(o,glow*A,(150,85,30),e); over(o,np.clip(glow*.42*e,0,1)*(1-A),(255,140,40)); over(o,mm,col)
            if g=='a' and .5<p<6:
                d=p*7.5; tr=np.exp(-(v/.75)**2)*smooth(d-9,d,u)*(u<d+1); over(o,tr*.9*(u>3),(255,225,150))
        return o
    return s,f

def lobster():
    """The pincers open and snap shut, one claw after the other."""
    s=load('lobster'); k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k
    def poly(P):
        ins=np.zeros_like(x,bool)
        for (ax,ay),(bx,by) in zip(P,P[1:]+P[:1]):
            c=(ay>y)!=(by>y); ins^=c&(x<(bx-ax)*(y-ay)/((by-ay) or 1e-9)+ax)
        return ins
    up=lambda a:np.repeat(np.repeat(a,k,0),k,1); big=up(np.concatenate([s[...,:3]*s[...,3:]/255,s[...,3:]],-1))
    left=(x<26)&(y>=48)
    claws=[(poly([(18,48),(25.5,48),(27,50),(26,62),(21,67),(18,67)]),(22.2,47.),-.62,left&(x<18),(13.,48.),.20,((18,48),(17.4,61)),(y>=48),(y<51)),
           (poly([(42.2,50),(41,47.8),(38,48),(36,50),(31,53),(28,58),(26,62),(28.6,64),(31.2,61.3),(33.2,58.8),(36.8,55.4),(40.6,51.8)]),(42.5,49.),.40,poly([(41.2,51.8),(36.8,55.4),(33.2,58.8),(31.2,61.3),(28.6,64),(26,62),(25,70),(49,71),(49,65),(47,60),(44.6,55.5),(42.6,51)]),(45.,58.),-.17,((41.6,51.2),(29.,63.4)),(x<42+(y-50)*.42),(x>38+(y-50)*.42))]
    claws[1]=claws[1][:3]+(claws[1][3]&~claws[1][0],)+claws[1][4:]
    def snap(T,a):
        p=(T-a)%1; return smooth(0,.13,p)*smooth(.185,.155,p)+.75*smooth(.22,.29,p)*smooth(.335,.31,p)
    def f(T):
        base=big.copy(); tops=[]
        def turn(lay,cx,cy,an,lim):
            c,z=np.cos(an),np.sin(an); dx,dy=x-cx,y-cy; ix=np.floor((cx+dx*c+dy*z)*k).astype(int); iy=np.floor((cy-dx*z+dy*c)*k).astype(int); ok=(ix>=0)&(iy>=0)&(ix<80*k)&(iy<80*k)&lim
            return lay[np.clip(iy,0,80*k-1),np.clip(ix,0,80*k-1)]*ok[...,None]
        def finger(px,py,qx,qy,an,hb,bend,lit):                  # the finger that comes out from behind the big one, in the claw's own blue
            c,z=np.cos(an),np.sin(an); ux,uy=qx-px,qy-py; ln=np.hypot(ux,uy); ux,uy=(ux*c-uy*z)/ln,(ux*z+uy*c)/ln; u=((x-px)*ux+(y-py)*uy)/ln; v=(-(x-px)*uy+(y-py)*ux)-bend*4*u*(1-u); w=np.clip(u,0,1)
            h=hb*np.sqrt(np.clip(1-w**1.7,0,1)); on=(u>-.12)&(u<1)&(np.abs(v)<h); ins=np.clip((h-np.abs(v)-.85)/.5,0,1)*(u<.93); k_=np.clip(.55+.5*lit*v/np.maximum(h,.3),0,1)[...,None]; col=(np.array([54,84,146.])*(1-k_)+np.array([140,178,238.])*k_)*(.62+.38*smooth(-.05,.35,u))[...,None]
            col=np.array([8,12,22.])*(1-ins[...,None])+col*ins[...,None]; return np.concatenate([col,np.full(x.shape+(1,),255.)],-1)*on[...,None]
        for (m,p1,a1,big_,p2,a2,((ax,ay),(bx,by)),lim,root),a,F in zip(claws,(.52,.04),((21.,46.,18.8,60.5,-.46,2.7,-.8,1.),(42.5,50.5,28.8,62.6,.50,2.9,.9,1.))):
            g=snap(T,a)
            if g<.01: continue
            n=np.hypot(bx-ax,by-ay); t=((x-ax)*(bx-ax)+(y-ay)*(by-ay))/n; dist=np.abs((x-ax)*(by-ay)-(y-ay)*(bx-ax))/n; edge=(dist<.75)&(t>0)&(t<n)&m
            body=big*big_[...,None]; body[edge]=(9,13,24,255);
            base=base*(~m)[...,None]; base=base*(~(big_&~root))[...,None]; tops+=[turn(big*m[...,None],*p1,0,lim)*(1-smooth(0,.25,g)),finger(*F[:4],F[4]*g,*F[5:])*lim[...,None]*smooth(0,.25,g),turn(body,*p2,a2*g,lim)]
        for q in tops: base=q+base*(1-q[...,3:]/255)
        o=base.reshape(80,k,80,k,4).mean((1,3)); o[...,:3]*=255/np.maximum(o[...,3:],1e-3); return o
    return s,f

ITEMS=[organics,organs,drugs,hand_weapons,lobster,shrouded_substrate,shrouded_thunderhead,shrouded_mantle,shrouded_lens,heavy_machinery,planetkiller,janus,wormhole_anchor,wormhole_scanner,fragment_fabricator,threat_processing_unit,supplies,fuel,alpha_core,gamma_core,beta_core,omega_core,rare_metals,corrupted_nanoforge,synchrotron,orbital_fusion_lamp,coronal_portal,mantle_bore,catalytic_core,soil_nanites,biofactory_embryo,plasma_dynamo,cryoarithmetic_engine,drone_replicator,dealmaker_holosuite]
def main(names):
    os.makedirs(ROOT+'/build/frames',exist_ok=True); os.makedirs(ROOT+'/build/preview',exist_ok=True)
    for fn in ITEMS:
        n=fn.__name__
        if names and n not in names: continue
        s,f,*n_=fn(); count=n_[0] if n_ else N; out=np.stack([np.clip(f(i/count)+.5,0,255).astype('uint8') for i in range(count)]); np.save(ROOT+f'/build/frames/{n}.npy',out)
        show=lambda a:(lambda bg:(bg.alpha_composite(Image.fromarray(a.astype('uint8'))),bg.resize((480,480),0).convert('RGB'))[1])(Image.new('RGBA',(80,80),(8,24,34,255)))
        sh=Image.new('RGB',(1920,480))
        for i,a in enumerate([s,out[4],out[28],out[60]]): sh.paste(show(a),(480*i,0))
        sh.save(ROOT+f'/build/preview/{n}.png'); q=out[...,:3].astype(int)*(out[...,3:]>0); d=np.abs(np.roll(q,-1,0)-q).mean((1,2,3))
        print(f'{n:24s} step mean {d.mean():.2f} max {d.max():.2f} loop {d[-1]:.2f}  changed px {int((np.abs(q-q[0]).max((0,3))>10).sum())}')
if __name__=='__main__': main(sys.argv[1:])
