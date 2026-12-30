"""Paints and packs the item icons of the AoTD mods (with their authors' permission): sheets like tools/pack.py makes them.

    python tools/aotd.py [item ids...]     a preview goes to build/preview/<item>.png

Same rule as animate.py: move what the icon already shows, add no new objects. Every loop is seamless.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from animate import ROOT,TAU,X,Y,smooth,bump,wave,box,blob,blur,flow,sample,light,gain,hue,L,specks
MODS='D:/Games/StarSector0985/mods/'
VAULTS=MODS+'AoTD- Vaults of Knowledge-6.0.1/graphics/icons/items/'; TOOLBOX=MODS+'zz AoTD - Theory of Toolbox-2.0.2/graphics/icons/items/'
def load(p): return np.asarray(Image.open(p+'.png').convert('RGBA')).astype(float)
def area(pts,soft=.8):
    im=Image.new('L',(320,320)); ImageDraw.Draw(im).polygon([(x*4,y*4) for x,y in pts],fill=255); return blur(np.asarray(im).reshape(80,4,80,4).mean((1,3))/255.,soft)
def line(x0,y0,x1,y1):
    """How far along the line each pixel is (px), and how far beside it."""
    dx,dy=x1-x0,y1-y0; l=np.hypot(dx,dy); return ((X+.5-x0)*dx+(Y+.5-y0)*dy)/l,((X+.5-x0)*-dy+(Y+.5-y0)*dx)/l,l
def spots(seed,where,steps,share=.5):
    """Single pixels that switch on and off, softly, each in its own rhythm: 0..1 for every pixel."""
    r=np.random.default_rng(seed); ij=np.argwhere(where); v=(r.random((len(ij),steps))<share).astype(float)
    def f(T):
        q=T*steps; a=int(q)%steps; u=smooth(.55,1,np.array(q-int(q))); o=np.zeros((80,80)); o[ij[:,0],ij[:,1]]=v[:,a]*(1-u)+v[:,(a+1)%steps]*u; return o
    return f
pink=lambda s:np.clip((np.minimum(s[...,0],s[...,2]+50)-s[...,1]-20)/70,0,1)*(s[...,3]>60)

def omega_processor(s):
    # The red lights deep in its eye wake one after another, the three small lamps on the spine answer.
    r,_,_=hue(s); eye=area([(33,33),(42,33),(42,44),(35,54),(27,54),(27,44)],.6)*smooth(8,34,r); d,_,l=line(39,35,30,52); gr=flow(3,7,0,0,churn=2)
    lamps=[(53,21),(51,24),(50,27)]
    def f(T):
        o=s.copy(); w=bump(d/l*.9-T,.2)+.5*bump(d/l*.9-T-.5,.13); k=.62+.95*w+.12*gr(T); gain(o,eye,k,(.8,1.2,1.1)); light(o,eye*np.clip(k-1,0,1),(110,45,60))
        for i,(x,y) in enumerate(lamps): b=bump(np.array(T-.12*i-.55),.12); o[y,x,:3]*=.5+.5*b; light(o,blob(x,y,1.2,1.),(70,75,150),.8*b)
        return o
    return f
def turing_engine(s):
    # The lights behind the red glass switch as if it were counting; the bright slit beside them breathes a little.
    cells=np.zeros((80,80),bool); cells[24:31,51:53]=True; cells[23:31,54:56]=(np.add.outer(np.arange(8),np.arange(2))%2==0); lum=L(s); on=spots(4,cells,16)
    dim=np.zeros((80,80),bool); dim[59:63,61:65]=(np.add.outer(np.arange(4),np.arange(4))%2==0); on2=spots(9,dim,8,.4)
    slit=box(29,18,31,31)*smooth(170,225,lum); halo=np.exp(-(((X-52)/6)**2+((Y-27)/7)**2))*area([(46,17),(58,14),(60,28),(55,38),(45,36)],1.)
    def f(T):
        o=s.copy(); a=on(T); c=cells.astype(float); dark=np.array([128,44,72.]); lit=np.array([255,236,226.])
        o[...,:3]=o[...,:3]*(1-c[...,None])+(dark*(1-a[...,None])+lit*a[...,None])*c[...,None]
        o[...,:3]+=on2(T)[...,None]*np.array([120,30,14.]); light(o,halo,(46,10,18),a.sum()/9-.6); light(o,blob(30,25,5,4.,1.8)*(1-slit),(26,8,10),wave(T,1)-.5); return o
    return f
def aotd_tenebrium(s):
    # The spark between the two halves flares: its core swells and its long rays grow and shrink.
    r,_,_=hue(s); cx,cy=40.5,41.5; d,side,_=line(cx,cy,55,20); R=np.hypot(X+.5-cx,Y+.5-cy); red=smooth(14,60,r)
    ray=np.exp(-(side/6.5)**2)*(R<30); near=np.exp(-(R/9.5)**2); m=np.clip(np.maximum(ray*np.maximum(red,(s[...,3]<235)*1.),near*red),0,1); m=blur(m,.6)
    p=np.concatenate([s[...,:3]*s[...,3:]/255,s[...,3:]],-1); rng=np.random.default_rng(2); ph=rng.uniform(0,TAU,(2,4))
    fl=lambda T,i:sum(np.sin(TAU*n*T+q)/z for n,q,z in zip((2,3,5,8),ph[i],(1,1.1,1.4,2.)))/1.8
    def f(T):
        o=p.copy(); a,b=fl(T,0),fl(T,1); g=1+.17*np.where(d>0,a,b); q=sample(p,cx-.5+(X+.5-cx)/g,cy-.5+(Y+.5-cy)/g); o=o*(1-m[...,None])+q*m[...,None]
        o[...,:3]*=255/np.maximum(o[...,3:],1e-3); k=1+.24*(a+b)/2; gain(o,np.maximum(m*red,near*red),k,(.7,1.2,1.)); light(o,np.exp(-(R/4.2)**2),(120,95,110),np.clip(.35+.55*(a+b)/2,0,1)); light(o,near*(s[...,3]>200),(40,4,22),.5+.5*(a+b)/2); return o
    return f
def aotd_shrouded_nanoforge(s):
    # A slow, heavy stream: down the shaft and out through the four arms.
    m=pink(s)*(X<54)*(Y>19)*(1-box(26,13,33,20)); mid=np.select([Y<40,Y<56,Y<65.5],[27.,50,61],70.); dist=np.where(X<25,mid-20+(25-X),Y-20+np.clip(X-33,0,30)*.6); lane=np.where(X<25,Y+100,X).astype(int)
    r=np.random.default_rng(6); off=r.random(300); spd=r.integers(3,6,300); fire=box(58,9,72,30)*smooth(12,60,hue(s)[0]); lick=flow(5,9,0,-16,churn=1)
    def f(T):
        o=s.copy(); w=bump(dist/40-2*T,.2); g=bump(dist/16-spd[lane]*T+off[lane],.15); k=.5+.72*w+.36*g; gain(o,m,k,(.7,1.3,1.)); light(o,m*np.clip(k-1,0,1),(70,60,95)); n=lick(T); gain(o,fire,1+.34*n,(.8,1,1)); return o
    return f
def aotd_shrouded_synchrotron(s):
    # Its three open ports pulse in turn, and something moves deep in the large one.
    m=pink(s); P=[(box(44,5,64,22)*m,0,(53,13)),(box(64,28,74,42)*m,.36,(69,35)),(box(20,60,34,71)*m,.68,(26,66))]; gr=flow(8,7,14,10,churn=1)
    def f(T):
        o=s.copy()
        for q,t,(x,y) in P:
            u=(T-t)%1; b=smooth(0,.10,np.array(u))*(1-smooth(.14,.5,np.array(u))); k=.66+.85*b+.3*gr(T)*(.4+b); gain(o,q,k,(.7,1.1,.9)); light(o,q*b,(80,50,85)); light(o,np.exp(-((X-x)**2+(Y-y)**2)/60)*(s[...,3]>200)*(1-q),(52,6,34),b*.6)
        return o
    return f
def aotd_atmospheric_driver(s):
    # Red light climbs from the tail through the ring and the eye up to the tip.
    r=smooth(26,95,hue(s)[0])*(s[...,3]>120); d,_,l=line(7,75,68,3); gr=flow(2,8,8,-8,churn=1)
    def f(T):
        o=s.copy(); w=bump(d/l*.8-T,.13)+.55*bump(d/l*.8-T-.45,.09); k=.72+1.0*w+.1*gr(T); gain(o,r,k,(.7,1.1,1.)); light(o,r*np.clip(k-1,0,1),(95,34,44)); return o
    return f
def aotd_shrouded_catalytic_core(s):
    # The melt behind the window runs down in strands, the gauge above it moves, a pulse goes around the red pipe.
    m=pink(s); win=area([(4,43),(33,42),(35,50),(32,60),(11,61),(6,52)],.5)*np.maximum(m,smooth(150,220,L(s))*(X>8)); r=np.random.default_rng(3); off=r.random(80); spd=r.integers(1,4,80); c=X.astype(int); sway=flow(4,14,3,18,churn=1)
    bars=box(52,17,65,29)*smooth(40,110,s[...,0]-s[...,1]); bi=np.clip(((X-52)//4.4).astype(int),0,2); pipe=box(57,36,64,66)*smooth(30,90,hue(s)[0]); low=box(48,67,59,74)*m; dots=[(21,20),(23,20),(25,20)]; strip=box(17,17,46,20)*m
    def f(T):
        o=s.copy(); k=.62+.75*bump((Y-42)/22-spd[c]*T+off[c],.23)+.26*sway(T); gain(o,win,k,(.7,1.15,1.)); light(o,win*np.clip(k-1,0,1),(70,48,70))
        lev=np.array([wave(T,1,.0)*.6+wave(T,3,.3)*.4,wave(T,2,.4)*.7+wave(T,3,.1)*.3,wave(T,1,.55)*.5+wave(T,2,.8)*.5])[bi]; top=28.5-11*(.25+.75*lev); h=smooth(-1.,1.,Y+.5-top); gain(o,bars,.3+.95*h,(.8,1,1))
        gain(o,pipe,.75+.95*bump((Y-36)/30-T,.14),(.7,1,1)); gain(o,low,.75+.4*wave(T,1,.2)); gain(o,strip,.8+.5*bump((X-17)/29-T-.3,.2),(.7,1,1))
        for i,(x,y) in enumerate(dots): q=box(x-1,y-1,x+1,y+2)*m; gain(o,q,.45+.8*bump(np.array(T*2-i/3.),.2))
        return o
    return f
def aotd_aquaorb(s):
    # Clouds and seas slowly drift over the globe; the hand holds still.
    m=area([(12,17),(19,11),(29,9),(39,11),(45,15),(48,22),(48.5,28),(45,32),(42,36),(37,42),(35,47),(33,53),(25,55),(16,52),(11,45),(8,35),(9,25)],1.3); cx,cy,R=29.,33.,25.; u,v=(X-cx)/R,(Y-cy)/R; z=np.sqrt(np.clip(1-u*u-v*v,0,1)); wx=flow(5,22,churn=1); wy=flow(9,22,churn=1); cl=flow(7,15,34,5,comps=12,churn=1)
    crisp=s.copy(); crisp[...,:3]+=.9*(s[...,:3]-np.stack([blur(s[...,c],1.1) for c in range(3)],-1))        # moving softens a picture, so start from a crisper one
    def f(T):
        o=np.zeros_like(s)
        for h in (0,.5):
            q=(T+h)%1; e=q-.5; o+=sample(crisp,X-8.5*z*e-.7*wx(T),Y-1.6*z*e-.7*wy(T))*(1-abs(2*q-1))
        o=s*(1-m[...,None])+o*m[...,None]; c=np.clip(cl(T)-.15,0,1.4)*m*z; light(o,c,(34,46,44)); o[...,3]=s[...,3]; return o
    return f

def advanced_components(s):
    # A bright line sweeps over the small screen, the blue lamps on the side light up in turn.
    scr=area([(14,28.5),(24.5,20.5),(31.5,28),(20,37)],.4); d,_,l=line(17.5,24.5,26,33); lum=L(s); lamp=smooth(105,190,lum)*area([(57,41),(65,34),(67,38),(59,45)],.5)*smooth(10,40,hue(s)[2]); num=np.clip((X-57.5)/2.05,0,4).astype(int); fl=flow(4,6,0,0,churn=2)
    def f(T):
        o=s.copy(); q=(d+3)/(l+6); w=bump(q-2*T,.10); tail=((2*T-q)%1); gain(o,scr,.72+.75*w+.38*(1-tail)+.12*fl(T),(.8,.9,1)); light(o,scr*w,(40,62,90))
        gain(o,lamp,.45+.95*bump(num/5.-2*T,.2),(1,1,.7)); return o
    return f
def purified_rare_metal(s):
    # The teal light of the case slowly brightens and dims, and with it the metal inside; the signs on its display change.
    t=np.clip((np.minimum(s[...,1],s[...,2])-s[...,0]-38)/70,0,1)*(s[...,3]>200); front=t*box(12,40,24,66); disp=t*box(46,23,63,37); lid=t*box(34,16,48,30); rod=area([(28,33),(38,28),(48,30),(56,34),(56,39),(46,46),(38,46),(30,42)],1.)*smooth(120,200,L(s)); sign=spots(3,(disp>.75)&(L(s)>125),6,.6); base=(disp>.75)&(L(s)>125)
    def f(T):
        o=s.copy(); b=wave(T,1,-.25); gain(o,front,.45+.85*b,(.8,1,1)); light(o,front*b,(20,50,50)); light(o,np.exp(-((X-18)**2+(Y-53)**2)/70)*(s[...,3]>200)*(1-front),(2,26,28),b); gain(o,lid,.85+.3*b); gain(o,rod,.94+.16*b); light(o,rod,(0,14,16),b); gain(o,disp,.85+.25*b); gain(o,base*1.,.5+.65*sign(T),(1,1,1)); return o
    return f
def research_databank(s):
    # Lines of text scroll up the green screen, the board below it works, the lamps climb and fall like a level meter.
    g=smooth(12,55,hue(s)[1]); scr=box(47,36,54,45); r=np.random.default_rng(5); rows=[(r.integers(0,3),r.integers(2,6)) for _ in range(12)]; tape=np.zeros((24,7))
    for i,(a,n) in enumerate(rows): tape[i*2,a:min(a+n,7)]=1
    low=box(46,51,54,61)*g; busy=flow(6,5,0,0,churn=3); top=box(60,22,71,30)*g; shim=flow(2,9,18,0,churn=1); red=box(58,46,62,50)*smooth(30,90,hue(s)[0]); lev=box(59,38,62,46)*smooth(6,40,hue(s)[1])
    def f(T):
        o=s.copy(); q=T*24; i=int(q); u=smooth(.4,1.,np.array(q-i)); t=lambda k:tape[(np.arange(8)+k)%24]; a=t(i)*(1-u)+t(i+1)*u; m=np.zeros((80,80)); m[36:44,47:54]=a
        dark=np.array([22,82,50.]); o[...,:3]=o[...,:3]*(1-scr[...,None])+(dark+m[...,None]*np.array([64,150,92.]))*scr[...,None]
        gain(o,low,.85+.5*busy(T),(1,1,1)); gain(o,top,1+.24*shim(T)); h=38.5+6.5*(1-(.35+.4*wave(T,2,.1)+.25*wave(T,5,.3))); gain(o,lev,.42+.75*smooth(-.8,.8,Y+.5-h)); b=np.array((2*T)%1); gain(o,red,.35+.75*smooth(0,.12,b)*(1-smooth(.5,.7,b)),(.7,1,1)); return o
    return f
def compound(s):
    # The pink mass in the middle wobbles in its shell.
    m=area([(29,35),(35,32),(45,32),(51,35),(54.5,42),(53,49),(47,54),(40,55.5),(33,54),(27,49),(25.5,42)],1.4); cx,cy=40.,44.; u,v=X+.5-cx,Y+.5-cy; R=np.hypot(u,v); a=np.arctan2(v,u); sheen=flow(5,16,6,-10,churn=1); core=m*smooth(200,250,s[...,0])*smooth(20,60,s[...,0]-s[...,1])
    def f(T):
        w=TAU*T; k=.10*np.sin(2*w)*np.cos(2*a)+.06*np.sin(3*w+1)*np.cos(3*a+.6)+.035*np.sin(w); q=sample(s,X-u*k-.9*np.sin(w)*m-.4*np.sin(3*w)*m,Y-v*k-.7*np.sin(2*w+.8)*m); o=s*(1-m[...,None])+q*m[...,None]; n=sheen(T); gain(o,m,1+.05*n,(1,1.6,1)); light(o,core,(0,22,6),np.clip(n,-.6,1)); return o
    return f
def wwlb_cerulean_vapors(s):
    # Pale vapor curls slowly upwards inside the three vials.
    V=[(17,56.5,23,23.5),(31.5,49.5,45,23.5),(37.5,63.,55.5,38.5)]; M=[]; r=np.random.default_rng(4)
    for i,(x0,y0,x1,y1) in enumerate(V):
        d,e,l=line(x0,y0,x1,y1); m=smooth(-.5,1.5,d)*(1-smooth(l-2,l+.5,d))*(1-smooth(2.4,4.2,np.abs(e))); C=[(k,n,r.uniform(-.9,.9),r.uniform(0,TAU),k**-.3) for k,n in ((1,1),(2,1),(3,2),(4,2),(5,3))]; M.append((m,d,e,C,r.uniform(0,TAU)))
    def f(T):
        o=s.copy()
        for m,d,e,C,p in M:
            sw=1.1*np.sin(TAU*(d/16-T)+p); n=sum(a*np.sin(TAU*(k*d/34-j*T)+c*(e-sw)+h) for k,j,c,h,a in C)/2.; st=np.exp(-((e-sw)/1.9)**2)
            gain(o,m,1+.20*n,(1,1,.7)); light(o,m*st*np.clip(n+.15,0,1.5),(52,66,58))
        return o
    return f
def domain_heavy_machinery(s):
    # A line runs down the blue screen, a few lamps on the open circuit boards come and go.
    scr=smooth(35,95,s[...,2]-s[...,0])*area([(31,27),(38.5,29),(37.5,40),(31,37)],.4); sat=s[...,:3].max(-1)-s[...,:3].min(-1); led=(sat>70)&(L(s)>75)&((box(64,20,70,40)+box(50,54,57,69))>0)&(s[...,3]>200); on=spots(7,led,8,.55)
    def f(T):
        o=s.copy(); y=(Y-27-.25*(X-31))/12; w=bump(y-2*T,.13); gain(o,scr,.85+.55*w); light(o,scr*w,(30,85,95)); gain(o,led*1.,.45+.75*on(T)); return o
    return f
def aotd_spaceframe_modules(s):
    # Its two red lamps slowly take turns.
    r=smooth(14,55,hue(s)[0]); P=[((60,15.5),0.),((15,41.5),.5)]
    def f(T):
        o=s.copy()
        for (x,y),t in P:
            u=np.array((T+t)%1); b=smooth(0,.16,u)*(1-smooth(.34,.6,u)); m=blob(x,y,3.2,1.)*r; gain(o,m,.55+1.05*b,(.6,1.2,1.2)); light(o,m*b,(80,14,6)); light(o,np.exp(-((X+.5-x)**2+(Y+.5-y)**2)/16)*(s[...,3]>150)*(1-m),(48,6,4),b)
        return o
    return f
def aotd_frontier_development_kit(s):
    # The red parts behind the two grilles glow up and cool down like embers.
    r=smooth(38,85,hue(s)[0])*np.maximum(area([(24,9),(50,16),(50,31),(44,27)],.6),area([(57,24),(71,40),(68,41),(57,37)],.6)); n1=flow(3,11,10,6,churn=1); n2=flow(8,5,0,0,churn=2)
    def f(T):
        o=s.copy(); k=.82+.42*n1(T)+.16*n2(T); gain(o,r,np.clip(k,.35,1.7),(.8,1.1,1.1)); light(o,r*np.clip(k-.85,0,1),(75,52,12)); return o
    return f

PLACES=dict(omega_processor=VAULTS+'hyperdimensional_processor',turing_engine=VAULTS+'turing_engine',aotd_tenebrium=VAULTS+'tenebrium',aotd_shrouded_nanoforge=VAULTS+'tenebrium_forge',aotd_shrouded_synchrotron=VAULTS+'tenebrium_synchotron',aotd_atmospheric_driver=VAULTS+'tenebrium_atmoshperic_driver',aotd_shrouded_catalytic_core=VAULTS+'tenebrium_catalytic',aotd_aquaorb=VAULTS+'aquaorb',
    advanced_components=VAULTS+'electronics',purified_rare_metal=VAULTS+'purified_transplutonics',research_databank=VAULTS+'research_databank',compound=VAULTS+'compound',wwlb_cerulean_vapors=VAULTS+'bludrugs',domain_heavy_machinery=VAULTS+'domain_heavy_machinery',
    aotd_spaceframe_modules=TOOLBOX+'aotd_spaceframe_modules',aotd_frontier_development_kit=TOOLBOX+'aotd_frontier_development_kit')
LENGTH=dict(aotd_aquaorb=192,aotd_shrouded_nanoforge=120,aotd_shrouded_synchrotron=120,turing_engine=120,purified_rare_metal=120,research_databank=144,compound=96,wwlb_cerulean_vapors=144,domain_heavy_machinery=120,aotd_spaceframe_modules=96,aotd_frontier_development_kit=144)
def main(names):
    os.makedirs(ROOT+'/build/preview',exist_ok=True)
    for n in names or PLACES:
        s=load(PLACES[n]); f=globals()[n](s.copy()); N=LENGTH.get(n,96); out=np.stack([np.clip(f(i/N)+.5,0,255).astype('uint8') for i in range(N)]); src=s.astype('uint8')
        near=(np.abs(out.astype(int)-src).max((0,3))<=3); out[:,near]=src[near]                    # changes nobody can see cost memory
        rows=max(10,-(-(N+1)//10)); sh=np.zeros((rows*80,800,4),'uint8')
        for i,a in enumerate(out): sh[i//10*80:i//10*80+80,i%10*80:i%10*80+80]=a
        sh[-80:,720:]=src; Image.fromarray(sh).save(f'{ROOT}/graphics/animated_items_renewed/{n}.d.png',optimize=True)
        show=lambda a:(lambda bg:(bg.alpha_composite(Image.fromarray(a)),bg.resize((480,480),0).convert('RGB'))[1])(Image.new('RGBA',(80,80),(8,24,34,255)))
        v=Image.new('RGB',(1920,480))
        for i,a in enumerate([src,out[N//10],out[N*3//8],out[N*7//10]]): v.paste(show(a),(480*i,0))
        v.save(f'{ROOT}/build/preview/{n}.png'); q=out[...,:3].astype(int)*(out[...,3:]>0); d=np.abs(np.roll(q,-1,0)-q).mean((1,2,3))
        print(f'{n:30s} {N} step mean {d.mean():.2f} max {d.max():.2f} loop {d[-1]:.2f}  moving px {int((~near).sum())}')
if __name__=='__main__': main(sys.argv[1:])
