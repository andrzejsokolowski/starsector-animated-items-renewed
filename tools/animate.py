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

# ---- survey data: one tablet, five ways to survey. The better the class, the better the equipment.
GX,GY,GA,GB=42.6,39.,15.4,14.2                                # the planet on the screen
def tablet(n):
    s=load('survey_data%d'%n); det=40*36+15*9.3; dx,dy=X+.5-26.5,Y+.5-16.5; u=(dx*36+dy*15)/det; v=(dy*40-dx*9.3)/det     # along and down the screen, 0 to 1
    scr=smooth(0,.035,u)*smooth(0,.035,1-u)*smooth(0,.035,v)*smooth(0,.035,1-v)*(s[...,3]>200); g=np.hypot((X+.5-GX)/GA,(Y+.5-GY)/GB)
    fine=np.clip((L(s)-blur(L(s),2.)+3)/28,0,1)*scr; col=s[...,:3][(fine>.8)&(g<1.05)].mean(0); label=scr*box(12,42,24,54)
    return s,u,v,scr,g,fine,col,label
def bare(s,m):                                                # the screen without its fine bright lines
    a=s[...,:3].copy(); r=[(i,j) for i in(-2,-1,0,1,2) for j in(-2,-1,0,1,2)]; lo=np.min([np.roll(L(s),q,(0,1)) for q in r],0); k=np.exp(-np.stack([np.roll(L(s),q,(0,1)) for q in r])/9.)*1.
    c=sum(np.roll(a,q,(0,1))*k[i][...,None] for i,q in enumerate(r))/k.sum(0)[...,None]; return a*(1-m[...,None])+c*m[...,None]
def led(o,T,n=1,ph=0.): m=np.exp(-((X+.5-63.8)**2+(Y+.5-44.3)**2)/3.5)*(hue(o)[1]>25); gain(o,m,.35+.9*(((T*n+ph)%1)<.5))

def survey_data_1():
    """Class I: a weak signal. Static, torn lines, short dropouts."""
    s,u,v,scr,g,fine,col,label=tablet(1); r=np.random.default_rng(31); snow=r.random((96,80,80)); row=np.floor(v*19).astype(int); tear=[(10,5),(38,7),(44,3),(71,6)]
    shift=r.uniform(-1,1,(96,40)); num=np.clip((L(s)-105)/60,0,1)*label
    def f(T):
        k=int(round(T*N))%N; o=s.copy(); on=max([1. if a<=k<a+n else 0. for a,n in tear]); j=k//2
        dx=scr*on*np.where(np.abs(shift[j%96][np.clip(row,0,39)])>.45,shift[j%96][np.clip(row,0,39)]*3.6,0.); w=warp(s,dx,dx*.23); m=(scr*(warp(np.dstack([s[...,:3],scr*255]),dx,dx*.23)[...,3]>250))[...,None]; o[...,:3]=o[...,:3]*(1-m)+w[...,:3]*m
        weak=.5*bump(2*T-.3,.10)+.35*bump(3*T,.07); gain(o,scr*(1-.6*label),.94-.30*weak-.08*on+.05*np.sin(TAU*(v*9.5+3*T)))
        n=snow[k//3*3]; light(o,scr*(1-.6*label)*(n>.93-.05*on-.05*weak),(105,72,84),.30+.35*on+.30*weak); light(o,scr*bump(v-T*2,.05),(60,25,35),.8)
        light(o,num,(120,90,100),1.0*(((T*4)%1)<.5)-.15); led(o,T,4); return o
    return s,f

def survey_data_2():
    """Class II: a scan bar goes down the screen, the grid lights up behind it and fades."""
    s,u,v,scr,g,fine,col,label=tablet(2); num=np.clip((L(s)-110)/60,0,1)*label; inside=1-smooth(.96,1.04,g)
    def f(T):
        o=s.copy(); at=-.12+1.24*min(T/.72,1.); past=np.clip(at-v,0,9); fade=1-smooth(.80,1.,T); lit=(v<at)*np.exp(-past/.55)*fade
        gain(o,scr*fine*(1-label),.62+.5*lit+.30*(1-fade)); gain(o,scr*(1-fine),.90); light(o,fine*lit*(1-label),col*.38,1.)
        bar=np.exp(-((v-at)/.016)**2)*(T<.74); light(o,scr*bar,col*.75+30,1.); light(o,scr*np.where(v<at,np.exp(-past/.07),0)*(T<.74),col*.32,1.); light(o,inside*bar,col*.4,1.)
        light(o,num,(70,65,40),bump(T-.82,.07)+bump(T-.95,.05)); led(o,T,2); return o
    return s,f

def survey_data_3():
    """Class III: a radar beam goes round the planet, echoes light up where it passes."""
    s,u,v,scr,g,fine,col,label=tablet(3); a=np.arctan2((Y+.5-GY)/GB,(X+.5-GX)/GA)/TAU; inside=1-smooth(.97,1.05,g); num=np.clip((L(s)-110)/60,0,1)*label
    E=[(34.5,33,1.),(47.5,31.5,.8),(51.5,44,1.),(38,46.5,.9),(44.5,38,.7)]; pa=[np.arctan2((y-GY)/GB,(x-GX)/GA)/TAU for x,y,_ in E]
    def f(T):
        o=s.copy(); lag=(2*T-a)%1; beam=np.exp(-lag/.012)+np.exp(-(1-lag)/.006); tail=np.exp(-lag/.16)
        gain(o,inside,.74+.30*tail); light(o,inside*tail,col*.30,1.); light(o,inside*beam*smooth(0,.12,g),col*.65,1.); light(o,inside*fine*tail,col*.25,1.)
        for (x,y,b),q in zip(E,pa):
            d=(2*T-q)%1; k=np.exp(-d/.22)*b; r2=(X+.5-x)**2+(Y+.5-y)**2; light(o,np.exp(-r2/1.6),(215,255,215),k); light(o,np.exp(-((np.sqrt(r2)-9*d)/.8)**2)*inside*(d<.4),col*.45,1-d/.4)
        light(o,np.exp(-((X+.5-GX)**2+(Y+.5-GY)**2)/2.),col*.5,1.); light(o,num,(50,80,50),.5*wave(T,2)); led(o,T,2,.25); return o
    return s,f

def survey_data_4():
    """Class IV: a live model, the planet turns under the grid."""
    s,u,v,scr,g,fine,col,label=tablet(4); k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k; c,q=np.cos(.23),np.sin(.23); num=np.clip((L(s)-115)/60,0,1)*label
    dx,dy=(x-GX)/GA,(y-GY)/GB; p=dx*c+dy*q; h=-dx*q+dy*c; R=np.hypot(p,h); z=np.sqrt(np.clip(1-np.minimum(R,.999)**2,0,1)); b=.34
    lat=np.arcsin(np.clip(h*np.cos(b)-z*np.sin(b),-1,1)); lon=np.arctan2(p,z*np.cos(b)+h*np.sin(b))
    down=lambda w:w.reshape(80,k,80,k).mean((1,3)); diff=lambda w:np.hypot((np.roll(w,-1,1)-np.roll(w,1,1)+np.pi)%TAU-np.pi,(np.roll(w,-1,0)-np.roll(w,1,0)+np.pi)%TAU-np.pi)*k/2
    gn,gt=diff(lon),diff(lat); disc=down((R<.93).astype(float)); left=1-smooth(41,50,X); clean=bare(s,smooth(.02,.2,fine)*(g<.95)*(1-smooth(46,51,X)))
    def lines(w,gr,st,wd): d=np.abs((w/st+.5)%1-.5)*st/np.maximum(gr,1e-3); return np.clip((wd-d)*2.4+.5,0,1)
    par=lines(lat,gt,TAU/14,.42); hc=np.maximum(clean,0); r=np.random.default_rng(5); W=[(4*int(r.integers(1,4)),r.uniform(2,5),r.uniform(0,TAU),r.uniform(0,TAU)) for _ in range(7)]
    def f(T):
        o=s.copy(); turn=TAU/4*T; m=np.maximum(lines(lon-turn,gn,TAU/12,.45)*(np.abs(lat)<1.2),par); m=down(m*(R<.96)); land=sum(np.sin(kk*(lon-turn)+a1+np.sin(ll*lat+a2)*1.3) for kk,ll,a1,a2 in W)/2.2; land=down(np.clip(land,-1,1.3)*(R<.96))
        w=disc[...,None]; body=hc*(1+.30*land*(1-.35*left))[...,None]+(col*.20)[None,None]*np.clip(land,0,1)[...,None]*(1-left)[...,None]; m=m*(.20+.80*left)
        body=body*(1-.9*m[...,None])+np.minimum(col*1.12,255)*.9*m[...,None]; o[...,:3]=o[...,:3]*(1-w)+body*w
        light(o,num,(50,70,80),.5*wave(T,2)); led(o,T,3); return o
    return s,f,144

def survey_data_5():
    """Class V: the moon goes round the planet, survey points call in and the find runs down the line to the label."""
    s,u,v,scr,g,fine,col,label=tablet(5); num=np.clip((L(s)-120)/60,0,1)*label; mx,my=28.2,25.; hole=np.hypot(X+.5-mx,Y+.5-my); mc=s[...,:3][hole<2.4].mean(0); clean=s.copy()
    away=((hole>5.2)&(hole<9)&(g>1.1)&(scr>.9)&(L(s)<130)).astype(float)+1e-6; fill=np.stack([blur(s[...,c]*away,3.)/blur(away,3.) for c in range(3)],-1); q=(1-smooth(4.3,5.2,hole))*scr*(g>1.03); clean[...,:3]=s[...,:3]*(1-q[...,None])+fill*q[...,None]
    e=np.array([mx-40.8,my-38.]); A=np.hypot(*e); e=e/A; n=np.array([-e[1],e[0]]); P=[(33.5,34,.05),(50,34.5,.30),(37,46,.55),(48.5,46,.80)]; inside=1-smooth(.95,1.03,g)
    lead=box(22,40,29,45)*fine; k=4; yy,xx=np.mgrid[0:80*k,0:80*k]; x=(xx+.5)/k; y=(yy+.5)/k; down=lambda w:w.reshape(80,k,80,k).mean((1,3)); gh=np.hypot((x-GX)/GA,(y-GY)/GB)
    def f(T):
        o=clean.copy(); th=TAU*T; cx,cy=np.array([40.8,38.])+e*A*np.cos(th)+n*6.*np.sin(th); front=np.sin(th)>0; size=3.4*(1+.16*np.sin(th)); d=np.hypot(x-cx,y-cy)
        vis=np.ones_like(d) if front else (gh>1.03).astype(float); dark=down(np.clip((size+1.1-d)*3,0,1)*vis)*scr; m=down(np.clip((size-d)*3,0,1)*vis)*scr; sh=down(np.clip(.94+.035*((x-cx)*.9-(y-cy)*.4),.8,1.08))
        o[...,:3]*=(1-.45*dark)[...,None]; o[...,:3]=o[...,:3]*(1-m[...,None])+(mc*1.04*sh[...,None])*m[...,None]; keep=1-dark; light(o,m*fine,col*.22)
        for px,py,ph in P:
            a=(T-ph)%1; r2=(X+.5-px)**2+(Y+.5-py)**2
            if a<.24: light(o,np.exp(-((np.sqrt(r2)-30*a)/.85)**2)*inside*keep,(120,190,255),.9*(1-a/.24))
            light(o,np.exp(-r2/1.5)*keep,(200,230,255),np.exp(-a/.13)); light(o,lead,(120,140,160),.9*bump((X-22)/14+(a-.13)*6,.16)*(a<.35)); light(o,num,(110,100,110),.75*np.exp(-((a-.22)/.045)**2))
        led(o,T,3,.5); return o
    return s,f,144

def supplies():
    """The container checks its load: tray lights run along, the readout counts, the lock slides."""
    s=load('supplies'); lum=L(s); A=s[...,3]>200; cy=box(43,38,47,43)*np.clip((s[...,2]-s[...,0]-60)/60,0,1); trays=[box(10,42,18,48),box(27,46,34,52),box(43,49,51,56)]; dim=[b*np.clip((s[...,2]-55)/30,0,1)*np.clip((205-s[...,0])/25,0,1) for b in trays]
    lamp=np.exp(-((X+.5-39.5)**2+(Y+.5-41.5)**2)/5.); door=box(37,43,42,50)*np.clip((lum-120)/30,0,1); under=[box(10,41,18,51),box(27,45,35,55),box(43,48,52,59)]; r=np.random.default_rng(4); L1,L2=[r.uniform(.15,1,12) for _ in 'ab']
    red=box(19,31,27,40)*np.clip((s[...,0]-s[...,1]-60)/80,0,1); hold=s.copy(); hold[...,:3]=np.where((box(37,43,42,50)>0)[...,None],np.array([42,40,40.]),s[...,:3])
    def f(T):
        o=s.copy(); k=smooth(.60,.66,T)-smooth(.86,.93,T)                                # the lock goes down, then up again
        for i in range(3):
            on=smooth(.06+.16*i,.10+.16*i,T)-smooth(.90,.97,T); gain(o,dim[i],.62+.5*on); light(o,dim[i],(105,95,35),on); light(o,under[i]*A*(1-dim[i]),(50,42,12),.6*on)
        w=hold.copy(); yy=Y-3.*k; seen=box(37,43,42,50)*(yy>=43); j=np.clip(yy,0,78.99); src=sample(s[...,:3],X,j); w[...,:3]=np.where((seen>0)[...,None],src,w[...,:3]); b=box(37,43,42,50)[...,None]; o[...,:3]=o[...,:3]*(1-b)+w[...,:3]*b
        gain(o,np.clip(lamp*1.4,0,1),.70+.35*wave(T,3)*(1-k)+.35*k,(1,1,1)); light(o,lamp,(-110,40,-90),k); light(o,lamp*A,(60,60,60),.4*wave(T,3)*(1-k))
        q=int(T*12)%12
        for y0,tab in ((39,L1),(41,L2)):
            x1=43+4.2*tab[q]; bar=box(43,y0,48,y0+2)*np.clip((s[...,2]-s[...,0]-60)/60,0,1); gain(o,bar,.35+.75*np.clip(x1-X,0,1)); light(o,bar*np.clip(x1-X,0,1),(30,40,40),.7)
        return o
    return s,f

def fuel():
    """Fuel in the sight glass sways and bubbles; a charge climbs from there through the two ports to the cap."""
    s=load('fuel'); lum=L(s); A=s[...,3]>200; r,gr,b=hue(s); glass=box(43,52,53,64)*np.clip((r-45)/60,0,1); ports=[(36.8,42.2),(36.8,29.)]; pipe=box(44,20,51,48)*np.clip((lum-95)/60,0,1)*(r<70); cap=box(35,1,45,9)*A
    rg=np.random.default_rng(8); B=[(rg.uniform(45.,51.5),rg.random(),int(rg.integers(1,4))) for _ in range(8)]; ring=[np.exp(-((np.hypot(X+.5-x,Y+.5-y)-4.4)/.9)**2)*A for x,y in ports]; disc=[blob(x-.5,y-.5,3.7,1.)*A for x,y in ports]; n=flow(3,7,4,-14,churn=2)
    def f(T):
        o=s.copy(); top=55.6+.7*np.sin(TAU*2*T)+(X-48.5)*.30*np.sin(TAU*T)+.35*np.sin(TAU*(X/5-2*T)); wet=np.clip(Y+.5-top+.5,0,1); edge=np.exp(-((Y+.5-top)/.75)**2); c0=bump(2*T,.13)
        gain(o,glass,.42+.62*wet+.10*wet*n(T),(.8,1.4,1.4)); light(o,glass*wet,(75,34,14),.30+.55*c0+.25*np.clip(n(T),0,1)); light(o,glass*edge,(110,95,70),.9)
        for x,ph,m in B:
            v=(m*T+ph)%1; y=63-v*8.5; k=np.exp(-((X+.5-x-.5*np.sin(TAU*(v*2+ph)))**2+(Y+.5-y)**2)/.42)*np.sin(np.pi*v); light(o,k*glass*wet,(150,130,100),.95)
        for i in (0,1):
            c=bump(2*T-.16-.14*i,.11); gain(o,disc[i],.88+.10*c); light(o,disc[i],(70,95,60),.95*c); light(o,ring[i],(90,55,20),.8*c)
        light(o,pipe*bump((48-Y)/62-2*T+.05,.07),(110,75,55),1.); light(o,cap,(80,75,60),.8*bump(2*T-.46,.09)); light(o,A*np.exp(-((X-48)**2+(Y-58)**2)/110)*(1-glass),(60,8,0),.75*c0); return o
    return s,f

ITEMS=[survey_data_1,survey_data_2,survey_data_3,survey_data_4,survey_data_5,supplies,fuel,alpha_core,gamma_core,beta_core,omega_core,rare_metals,corrupted_nanoforge,synchrotron,orbital_fusion_lamp,coronal_portal,mantle_bore,catalytic_core,soil_nanites,biofactory_embryo,plasma_dynamo,cryoarithmetic_engine,drone_replicator,dealmaker_holosuite]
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
