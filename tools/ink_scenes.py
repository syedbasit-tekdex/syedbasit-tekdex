"""One-off: sculpts the intro's character, cat, truck and desk as 3D shapes, lights them, and inks them like the portrait.
Usage: python tools/ink_scenes.py man|cat|truck|desk|window|walk|home|snack|vend|bug|city|day   -> intro_<name>.png in the repo root, or slash [numbers] -> slash/<nn>.png. Needs opencv-python-headless and pillow."""
import sys, cv2, multiprocessing as mp, numpy as np
F=np.float32; V=lambda *a:np.array(a,F)
G=lambda a,s:cv2.GaussianBlur(np.asarray(a,F),(0,0),s)
ln=lambda a:np.sqrt((a*a).sum(-1))

# ---- distance shapes (p: n x 3, metres, y up, camera looks towards +z)
def ell(p,c,r): r=V(*r); q=p-V(*c); k=ln(q/r); return k*(k-1)/(ln(q/(r*r))+1e-6)
def cap(p,a,b,ra,rb):
    a,b=V(*a),V(*b); d=b-a; h=np.clip(((p-a)@d)/(d@d),0,1); return ln(p-a-h[:,None]*d)-(ra+(rb-ra)*h)
def box(p,c,s,r=0.):
    q=np.abs(p-V(*c))-V(*s)+r; return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def sm(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def cut(a,b): return np.maximum(a,-b)
def least(parts):                                   # [(distance, material)] -> nearest
    D=np.stack([d for d,_ in parts]); i=D.argmin(0); return D[i,np.arange(D.shape[1])],np.array([m for _,m in parts])[i]

HAIR,SKIN,CLOTH,DARK,GLASS,METAL,LAMP,SCREEN=range(8)
folds=lambda p,k=1.:.007*k*np.sin(p[:,1]*31+9*np.sin(p[:,0]*9+p[:,2]*7)+p[:,0]*14)+.004*k*np.sin(p[:,1]*17-p[:,0]*38+p[:,2]*20)

def head(p,c,tilt=0.):
    """Head facing +z: short hair in clumps swept to one side, ears, neck, and a face for the side view."""
    q=(p-V(*c))/1.1; co,si=np.cos(tilt),np.sin(tilt); q=np.stack([q[:,0]*co-q[:,1]*si,q[:,0]*si+q[:,1]*co,q[:,2]],-1)
    skull=sm(ell(q,(0,0,.01),(.078,.108,.098)),ell(q,(0,-.07,.04),(.058,.062,.066)),.03)
    f=np.stack([np.abs(q[:,0]),q[:,1],q[:,2]],-1)     # brow, sockets, nose, moustache, lips, chin, jaw
    skull=sm(skull,ell(q,(0,.02,.09),(.05,.014,.02)),.015); skull=np.maximum(skull,-ell(f,(.034,-.004,.108),(.021,.012,.016)))
    skull=sm(skull,cap(q,(0,.008,.1),(0,-.032,.121),.008,.0125),.01); skull=sm(skull,ell(q,(0,-.06,.1),(.026,.007,.013)),.006); skull=sm(skull,ell(q,(0,-.074,.098),(.022,.007,.012)),.005)
    skull=sm(skull,ell(q,(0,-.108,.082),(.026,.02,.022)),.018); skull=sm(skull,cap(f,(.058,-.06,.01),(.02,-.112,.07),.02,.016),.03)
    ears=np.minimum(ell(q,(-.083,-.018,.012),(.014,.031,.02)),ell(q,(.083,-.018,.012),(.014,.031,.02)))
    neck=cap(q,(0,-.22,.012),(0,-.07,.012),.062,.052)
    hair=ell(q,(0,.026,-.004),(.092,.108,.112)); hair=np.maximum(hair,-(q[:,1]+.066+.25*np.maximum(q[:,2],0)))
    R=np.random.default_rng(5)
    for i in range(54):                             # clumps
        a=R.uniform(0,2*np.pi); e=R.uniform(.05,1.35); n=V(np.cos(a)*np.cos(e),np.sin(e),np.sin(a)*np.cos(e)*1.0)
        b=V(0,.026,-.004)+n*V(.084,.1,.103); t=V(.75,-.75,-.1)+V(*R.normal(0,.3,3)); t-=n*(t@n); d=n*.2+t/np.linalg.norm(t); d/=np.linalg.norm(d)
        L=R.uniform(.05,.085)
        if n[2]>.4 and n[1]<.75: continue               # no clumps jutting over the brow
        hair=sm(hair,cap(q,b-d*.02,b+d*L,.021,.002),.01)
    hair=np.maximum(hair,-ell(q,(0,-.03,.125),(.082,.108,.085)))    # hairline: keep the face clear
    hair=hair-.002*np.sin(q[:,0]*150-q[:,1]*120+4*np.sin(q[:,1]*30))
    return [(hair*1.1,HAIR),(sm(skull,neck,.02)*1.1,SKIN),(ears*1.1,SKIN)]

def man(p):
    # weight on the left leg, right arm raised against the light
    P=[]
    hip=ell(p,(0,.93,0),(.165,.13,.125))
    L=sm(cap(p,(-.09,.9,0),(-.115,.5,.015),.092,.07),cap(p,(-.115,.5,.015),(-.13,.09,-.02),.07,.062),.04)
    Rr=sm(cap(p,(.09,.9,0),(.15,.5,.05),.092,.07),cap(p,(.15,.5,.05),(.2,.09,0),.07,.062),.04)
    P.append((sm(sm(L,Rr,.03),hip,.05)+folds(p,.9),DARK))
    P.append((np.minimum(sm(ell(p,(-.135,.045,.05),(.055,.05,.14)),box(p,(-.135,.015,.05),(.05,.018,.14),.015),.02),
                         sm(ell(p,(.215,.045,.07),(.055,.05,.14)),box(p,(.215,.015,.07),(.05,.018,.14),.015),.02)),METAL))
    t=sm(ell(p,(0,1.27,0),(.205,.225,.135)),ell(p,(0,1.05,0),(.185,.16,.135)),.1)
    t=sm(t,cap(p,(-.155,1.435,0),(.155,1.435,0),.072,.072),.09); t=sm(t,cap(p,(0,1.44,0),(0,1.53,.01),.085,.066),.05)
    arml=sm(cap(p,(-.195,1.42,0),(-.275,1.15,-.03),.078,.064),cap(p,(-.275,1.15,-.03),(-.27,.9,.06),.064,.05),.035)
    armr=sm(cap(p,(.195,1.42,0),(.415,1.36,.12),.078,.066),cap(p,(.415,1.36,.12),(.21,1.6,.25),.064,.05),.03)
    coat=sm(sm(t,arml,.045),armr,.05); hem=box(p,(0,.925,0),(.178,.032,.128),.03)
    P.append((sm(coat,hem,.02)+folds(p),CLOTH))
    q=p-V(0,1.475,-.085); hood=np.sqrt((np.sqrt((q[:,0]/1.25)**2+(q[:,1]*1.25+q[:,2]*.5)**2)-.075)**2+(q[:,2]*1.0)**2)-.042
    P.append((sm(hood,ell(p,(0,1.42,-.115),(.1,.085,.05)),.05)+folds(p,.7),CLOTH))
    P.append((sm(ell(p,(-.268,.835,.075),(.036,.052,.042)),cap(p,(-.262,.8,.085),(-.252,.755,.1),.022,.014),.02),SKIN))
    hand=ell(p,(.185,1.645,.26),(.045,.05,.022))
    for k in range(4): hand=sm(hand,cap(p,(.16+k*.017,1.67,.26),(.105+k*.019,1.725+k*.008,.26),.012,.008),.008)
    P.append((hand,SKIN))
    return least(P+head(p,(.004,1.70,.02),.06))

def walk(p,ph=None,pack=True,do=None):
    """Facing +z: one frame of a walk cycle, or standing when ph is None. do: "buy" reaches forward, "can" holds a drink."""
    P=[]; legs=[]
    for sd in(-1,1):
        f=0 if ph is None else ph+(sd>0)*np.pi; a=.05*sd if ph is None else .47*np.sin(f)+.06; k=.03 if ph is None else .12+.95*max(0,np.cos(f))**1.5
        kn=V(sd*.095,-.43*np.cos(a),.43*np.sin(a)); an=kn+V(sd*.01,-.42*np.cos(a-k),.42*np.sin(a-k)); legs.append((sd,a,k,kn,an))
    hy=.09-min(l[4][1] for l in legs); q=p-V(0,hy-.92,0); J=None; S=None
    for sd,a,k,kn,an in legs:
        h=V(sd*.085,hy,0); K=kn+V(0,hy,0); N=an+V(0,hy,0); g=sm(cap(p,h,K,.092,.068),cap(p,K,N,.07,.056),.04); J=g if J is None else sm(J,g,.02)
        w=min(0,(a-k)*.9)+max(0,a)*.35; to=N+V(sd*.012,-.045+.17*np.sin(w),.17*np.cos(w)); b=sm(cap(p,N+V(0,-.035,-.045),to,.05,.036),cap(p,N,N+V(0,-.03,0),.058,.055),.03); S=b if S is None else np.minimum(S,b)
    P.append((sm(J,ell(q,(0,.93,0),(.165,.13,.125)),.05)+folds(p,.9),DARK)); P.append((S,METAL))
    t=sm(ell(q,(0,1.27,0),(.2,.225,.135)),ell(q,(0,1.05,0),(.18,.16,.135)),.1); t=sm(t,cap(q,(-.15,1.435,0),(.15,1.435,0),.072,.072),.09); t=sm(t,cap(q,(0,1.44,0),(0,1.53,.015),.085,.07),.05)
    for sd,a,*_ in legs:
        b=.12 if ph is None else -a*.95+.03; o=.07 if ph is None else .035; e=V(sd*(.225+o),1.42-.27*np.cos(b),.27*np.sin(b)); c=b+.38
        if do and sd>0: b,c={"buy":(1.0,1.42),"can":(.2,1.85)}[do]; e=V(.235,1.42-.27*np.cos(b),.27*np.sin(b))
        w=e+V(sd*-.01,-.25*np.cos(c),.25*np.sin(c))
        t=sm(t,sm(cap(q,(sd*.19,1.42,0),e,.078,.064),cap(q,e,w,.064,.05),.035),.03); P.append((sm(ell(q,w+V(0,-.05*np.cos(c),.05*np.sin(c)),(.034,.05,.04)),cap(q,w,w+V(0,-.1*np.cos(c),.1*np.sin(c)),.03,.018),.02),SKIN))
    P.append((sm(t,box(q,(0,.925,0),(.175,.032,.128),.03),.02)+folds(q),CLOTH))
    if do=="can": P.append((np.maximum(np.sqrt((q[:,0]-.215)**2+(q[:,2]-.375)**2)-.036,np.abs(q[:,1]-1.29)-.07),SCREEN))
    if pack: P.append((np.minimum(sm(box(q,(0,1.2,-.215),(.15,.215,.085),.06),box(q,(0,1.1,-.3),(.11,.09,.04),.03),.02),np.minimum(cap(q,(-.115,1.47,-.07),(-.12,1.2,.05),.022,.02),cap(q,(.115,1.47,-.07),(.12,1.2,.05),.022,.02))),DARK))
    return least(P+head(q,(0,1.70,.035),0.))

# the hero's sword moves, one entry per drawing. h, c, hd: hip, chest, head (y, z). f: near and far foot (y, z). r, l: hands (x, y, z), l left out = both on the grip.
# ba: blade angle (0 forward, 90 up). pull: still in the sheath, drawn this far. sw: where this swing started, for the smear.
MOVES=[
 dict(h=(.70,-.04),c=(1.05,.20),hd=(1.35,.38),f=((.09,.30),(.09,-.72)),pull=0,yaw=20),                                              # 0 ready
 dict(h=(.70,.02),c=(1.04,.27),hd=(1.33,.47),f=((.09,.42),(.09,-.74)),pull=.42,yaw=30,w=.8),                                        # 1 draw
 dict(h=(.72,.05),c=(1.09,.30),hd=(1.39,.48),f=((.09,.52),(.09,-.80)),r=(-.12,1.12,.86),l=(.24,.80,.12),ba=14,yaw=-10,w=1.6,sw=dict(ba=-125,r=(.05,.75,.45))),
 dict(h=(.80,.05),c=(1.17,.20),hd=(1.48,.30),f=((.09,.50),(.09,-.70)),r=(-.25,1.62,.52),l=(.26,.86,.10),ba=98,yaw=-35,w=2.4,sw=dict(ba=5,r=(-.12,1.12,.86))),
 dict(h=(.84,-.05),c=(1.20,-.02),hd=(1.52,.08),f=((.09,.34),(.09,-.48)),r=(-.02,1.74,.02),ba=140,look=-.2,w=.4),                      # 4 overhead
 dict(h=(.74,.05),c=(1.09,.22),hd=(1.39,.40),f=((.09,.48),(.09,-.62)),r=(-.02,1.46,.66),ba=50,w=1.2,sw=dict(ba=138,r=(-.02,1.74,.05))),
 dict(h=(.56,.10),c=(.86,.36),hd=(1.12,.58),f=((.09,.62),(.09,-.80)),r=(0,.74,.80),ba=-24,look=.15,w=2.0,lift=.25,sw=dict(ba=95,r=(0,1.62,.45))),
 dict(h=(.62,-.05),c=(.94,.16),hd=(1.21,.36),f=((.09,.42),(.09,-.68)),r=(.10,.66,-.22),ba=192,yaw=35,w=.3),                          # 7 blade low behind
 dict(h=(.72,.06),c=(1.08,.24),hd=(1.38,.38),f=((.09,.46),(.09,-.62)),r=(0,.86,.72),ba=-12,w=1.1,sw=dict(ba=-150,r=(.05,.66,.0))),
 dict(h=(.90,.10),c=(1.26,.14),hd=(1.58,.14),f=((.09,.36),(.13,-.42)),r=(-.18,1.80,.40),l=(.42,1.12,-.22),ba=104,yaw=-30,look=-.3,w=2.0,lift=-.2,sw=dict(ba=-35,r=(0,.80,.72))),
 dict(h=(.64,0),c=(.98,.08),hd=(1.30,.16),f=((.09,.42),(.09,-.42)),r=(-.10,1.08,.66),l=(.42,1.10,-.25),ba=4,turn=75,w=.4,sw=dict(turn=-25)),           # 10 spin
 dict(h=(.62,0),c=(.96,.08),hd=(1.28,.16),f=((.09,.42),(.09,-.42)),r=(-.10,1.08,.66),l=(.42,1.10,-.25),ba=4,turn=200,w=1.2,sw=dict(turn=85)),
 dict(h=(.60,0),c=(.94,.10),hd=(1.25,.20),f=((.09,.46),(.09,-.50)),r=(-.10,1.05,.68),l=(.42,1.10,-.25),ba=4,turn=335,w=2.0,sw=dict(turn=215)),
 dict(h=(1.12,-.05),c=(1.46,.10),hd=(1.77,.22),f=((.80,.20),(.66,-.52)),r=(-.02,2.00,.12),ba=150,look=.1,w=.4,lift=.35,tail=(.05,-.45)),                # 13 leap
 dict(h=(1.04,0),c=(1.28,.30),hd=(1.50,.52),f=((.62,.30),(.86,-.72)),r=(0,1.02,.80),ba=-42,look=.25,w=1.3,lift=.5,tail=(.12,-.45),sw=dict(ba=130,r=(0,1.85,.3))),
 dict(h=(.54,-.12),c=(.84,.04),hd=(1.12,.20),f=((.09,.52),(.09,-.80)),r=(.30,.78,-.20),ba=176,yaw=50,w=.2),                          # 15 coil
 dict(h=(.60,.16),c=(.92,.44),hd=(1.19,.65),f=((.09,.80),(.09,-.90)),r=(-.28,1.18,.92),l=(.40,.98,-.10),ba=26,yaw=-30,w=1.5,sw=dict(ba=-165,r=(.1,.75,.25))),
 dict(h=(.93,0),c=(1.29,.02),hd=(1.63,.06),f=((.09,.18),(.09,-.20)),r=(-.22,.98,.42),l=(.24,1.0,.12),ba=-38,w=.6,lift=.3),            # 17 blade lowered
 dict(h=(.93,0),c=(1.23,.10),hd=(1.55,.22),f=((.09,.18),(.09,-.20)),pull=.30,yaw=48,look=.2,w=1.0,lift=.35),
 dict(h=(.93,0),c=(1.23,.10),hd=(1.55,.22),f=((.09,.18),(.09,-.20)),pull=.14,yaw=46,look=.25,w=1.4,lift=.4),
 dict(h=(.93,0),c=(1.23,.09),hd=(1.55,.20),f=((.09,.18),(.09,-.20)),pull=0,yaw=42,look=.3,w=1.8,lift=.45)]

def spin(p,a):
    a=np.deg2rad(a); c,s=np.cos(a),np.sin(a); return np.stack([p[...,0]*c-p[...,2]*s,p[...,1],p[...,0]*s+p[...,2]*c],-1)
def bend(a,b,l1,l2,pole):                            # two-bone limb: where the elbow or knee goes, and the end it can reach
    d=b-a; L=np.linalg.norm(d); d=d/L; L=min(L,(l1+l2)*.995); u=(l1*l1-l2*l2+L*L)/(2*L); n=pole-d*(pole@d); return a+d*u+n/np.linalg.norm(n)*np.sqrt(max(l1*l1-u*u,0)),a+d*L
def sword(m,**o):
    """Guard position, blade direction, the direction it curves to, blade length, right hand."""
    m={**m,**o}; h=m["h"]; s0=V(.21,h[0]+.04,h[1]+.14)
    if "pull" in m: d=V(.03,.10,-.80); d/=np.linalg.norm(d); g=s0-d*m["pull"]; return g,d,V(0,1,0),m["pull"],g-d*.15
    a=np.deg2rad(m["ba"]-28*np.sin(np.deg2rad(m.get("turn",0)))); d=V(0,np.sin(a),np.cos(a)); r=V(*m["r"]); return r+d*.15,d,V(0,np.cos(a),-np.sin(a)),1.02,r

def fighter(p,i):
    """The reborn hero, facing +z, in one drawing of MOVES."""
    m=MOVES[i]; P=[]; p=spin(p,m.get("turn",0)); h=V(0,*m["h"]); c=V(0,*m["c"]); hd=V(0,*m["hd"]); J=ell(p,h,(.165,.13,.14)); B=None
    for x,f in zip((.1,-.1),m["f"]):
        a=V(x*.9,*m["h"]); k,an=bend(a,V(x,*f),.42,.45,V(0,.25,1)); J=sm(J,sm(cap(p,a,k,.098,.074),cap(p,k,an,.074,.058),.04),.04)
        s=an-k; s/=np.linalg.norm(s); to=V(0,s[2],-s[1]) if an[1]>.2 else V(0,-.05,.99)      # toes point down in the air
        b=sm(cap(p,an+V(0,-.04,0)-to*.05,an+V(0,-.03,0)+to*.15,.05,.036),cap(p,an,an+V(0,-.03,0),.06,.056),.03); B=b if B is None else np.minimum(B,b)
    P+=[(J+folds(p,1.2),DARK),(B,METAL)]
    y=np.deg2rad(m.get("yaw",0)); ax=V(np.cos(y),0,-np.sin(y)); g,d,up,L,wr=sword(m)
    t=sm(cap(p,h+V(0,.1,.02),c,.155,.18),cap(p,c+V(0,.1,0)-ax*.14,c+V(0,.1,0)+ax*.14,.085,.085),.09); t=sm(t,cap(p,c+V(0,.12,0),hd-V(0,.13,.03),.085,.066),.05)
    s0=V(.21,h[1]+.04,h[2]+.14); s1=s0+V(.03,.10,-.80); wl=V(*m["l"]) if "l" in m else s0+V(.01,.01,-.05) if "pull" in m else wr-d*.11
    for sh,w,po in((c+V(0,.09,0)+ax*.19,wl,V(.6,-.6,-.6)),(c+V(0,.09,0)-ax*.19,wr,V(-.6,-.7,-.1))):
        e,w=bend(sh,w,.31,.30,po); t=sm(t,sm(cap(p,sh,e,.082,.066),cap(p,e,w,.066,.05),.035),.035); P.append((ell(p,w,(.045,.05,.052)),SKIN))
    dy,dz=m.get("tail",(-.24,-.50))
    for j in range(5):                              # coat tails, blown back
        x=-.14+.07*j; e=h+V(x*1.7,dy+.05*np.sin(j*2.1+m["w"]),dz-.07*np.cos(j*1.7)) if "w" in m else h+V(x*1.7,dy+.05*np.sin(j*2.1),dz-.07*np.cos(j*1.7)); k=h+V(x*1.3,-.06+(dy+.24)*.4,-.27); t=sm(t,sm(cap(p,h+V(x,.08,-.08),k,.055,.045),cap(p,k,e,.045,.012),.04),.05)
    P.append((t+folds(p,1.3),CLOTH)); P.append((cap(p,s0,s1,.028,.022),METAL))           # sheath
    q=p-g; u=q@d; P.append((cap(p,g-d*.30,g,.021,.022)+.004*np.sin(u*150),DARK)); P.append((np.maximum(np.abs(u)-.011,ln(q-u[:,None]*d)-.058),METAL))
    if L>.02:                                        # long blade with a slight curve
        k=np.clip(u/1.02,0,1); y=q@up-(0 if "pull" in m else .10)*k*k; x=q-u[:,None]*d; x=x-(x@up)[:,None]*up
        P.append((np.maximum(np.maximum(np.abs(y)-.026*np.sqrt(np.clip(1.02-u,0,.1)/.1),ln(x)-.008),np.maximum(-u,u-L))*.7,LAMP))
    n=hd-V(0,.16,.03); P.append((sm(cap(p,n+V(-.06,0,0),n+V(.06,0,0),.085,.085),cap(p,n+V(0,-.02,.04),n+V(0,.03,-.08),.08,.06),.04),SCREEN))
    for w,y0 in((m.get("w",0),.0),(1.4+m.get("w",0),-.07)):                 # scarf streaming behind
        z=np.clip((n[2]-.05-p[:,2])/.85,0,1); yy=n[1]+y0+(.05+m.get("lift",0))*z+.075*z*np.sin(z*7.5+w); xx=.05+.10*z*np.cos(z*5+w); P.append((np.maximum(np.maximum(np.abs(p[:,1]-yy)-(.055-.022*z),np.abs(p[:,0]-xx)-.012),np.maximum(p[:,2]-n[2]+.05,n[2]-.90+y0-p[:,2]))*.55,SCREEN))
    a=m.get("look",0); q=p-hd; co,si=np.cos(a),np.sin(a); q=np.stack([q[:,0],q[:,1]*co+q[:,2]*si,q[:,2]*co-q[:,1]*si],-1)      # look > 0: head down
    return least(P+head(q,(0,0,0),0.))

def smear(i,W,H,eye,at,zoom):
    """The crescent the blade leaves behind in drawing i, as screen points: tip path out, inner path back."""
    m=MOVES[i]; z=V(*at)-V(*eye); z/=np.linalg.norm(z); x=np.cross(V(0,1,0),z); x/=np.linalg.norm(x); y=np.cross(z,x); tip=[]; mid=[]
    for t in np.linspace(0,1,40):
        o={k:(tuple(np.array(v)*(1-t)+np.array(m[k])*t) if k=="r" else v*(1-t)+m[k]*t) for k,v in m["sw"].items()}
        g,d,up,L,_=sword(m,**o)
        for s,l in((L,tip),(L*(1-.78*t),mid)):
            q=spin(g+d*s+up*.10*(s/1.02)**2,-o.get("turn",0))-V(*eye); e=q@z; l.append((W/2+q@x/e*zoom*H/2,H/2-q@y/e*zoom*H/2))
    return tip,mid

def beetle(p):
    """One of the seven bugs, grown huge. Faces -z."""
    m=np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],-1); P=[]
    co,si=np.cos(.22),np.sin(.22); r=p-V(0,.86,.5); r=np.stack([np.abs(r[:,0]),r[:,1]*co-r[:,2]*si*-1,r[:,2]*co-r[:,1]*si],-1)
    shell=ell(r,(0,0,0),(.62,.46,.92)); shell=shell+.03*np.exp(-(r[:,0]/.022)**2)*(r[:,1]>0)+.010*np.sin(r[:,0]*46)*(r[:,1]>-.05)
    P.append((shell,METAL+4)); P.append((ell(p,(0,.66,.4),(.5,.36,.78)),DARK))
    th=ell(m,(0,.98,-.38),(.50,.36,.34)); th=sm(th,cap(m,(.38,1.05,-.42),(.60,1.24,-.62),.1,.012),.07)+.006*np.sin(p[:,0]*30+5*np.sin(p[:,2]*20)); P.append((th,METAL+4))
    hd=sm(ell(m,(0,.86,-.78),(.30,.22,.24)),cap(m,(.1,.96,-.84),(.26,1.05,-.92),.07,.05),.05); P.append((hd,METAL))
    P.append((ell(m,(.245,.93,-.93),(.085,.07,.07)),SCREEN))
    J=lambda *c,w=(.1,.085,.07,.012): sm(sm(cap(m,c[0],c[1],w[0],w[1]),cap(m,c[1],c[2],w[1],w[2]),.03),cap(m,c[2],c[3],w[2],w[3]),.03)
    jaw=J((.14,.78,-.95),(.46,.74,-1.14),(.50,.70,-1.46),(.12,.66,-1.74),w=(.085,.075,.055,.008)); jaw=sm(jaw,cap(m,(.48,.72,-1.34),(.24,.70,-1.36),.045,.006),.03); P.append((jaw,METAL))
    horn=J((0,1.02,-.86),(0,1.36,-1.06),(0,1.66,-1.06),(0,1.95,-.86),w=(.12,.085,.06,.012)); P.append((horn,METAL))
    for a,k,f in(((.38,.70,-.38),(.92,1.12,-.80),(1.14,.0,-1.12)),((.46,.66,.05),(1.10,1.12,.02),(1.40,.0,-.10)),((.46,.66,.5),(1.06,1.10,.86),(1.34,.0,1.24))):
        a,k,f=V(*a),V(*k),V(*f); l=sm(cap(m,a,k,.07,.05),cap(m,k,f,.05,.010),.03)
        for s in(.25,.5,.72): b=k+(f-k)*s; l=np.minimum(l,cap(m,b,b+V(.12,.07,0),.024,.004))
        P.append((l,METAL))
    return least(P)

def vend(p):
    P=[]; w=box(p,(0,1.32,-.36),(.42,.41,.13),.02); P.append((cut(box(p,(0,.94,0),(.52,.92,.36),.03),w),METAL)); P.append((box(p,(0,1.32,-.225),(.42,.41,.01)),SCREEN))
    for k,y in enumerate((.96,1.23,1.5)):
        P.append((box(p,(0,y,-.3),(.42,.012,.06)),DARK)); i=np.clip(np.round(p[:,0]/.135),-2,2); x=p[:,0]-i*.135
        can=np.maximum(np.sqrt(x*x+(p[:,2]+.3)**2)-.043,np.abs(p[:,1]-y-.105)-.088); band=np.abs(p[:,1]-y-.1)<.035
        P.append((np.where(band,can,9),CLOTH)); P.append((np.where(band,can+.001,can),DARK))
        P.append((box(np.stack([x,p[:,1],p[:,2]],-1),(0,y-.032,-.37),(.03,.012,.012)),LAMP))
    P.append((box(p,(-.08,.4,-.365),(.3,.1,.012),.01),DARK)); P.append((box(p,(.4,.62,-.365),(.055,.13,.012),.01),DARK)); P.append((box(p,(.4,.68,-.38),(.03,.02,.01)),LAMP))
    P.append((box(p,(0,.03,0),(.5,.04,.33)),DARK))
    return least(P)

def truck(p):
    x=np.abs(p[:,0]); m=np.stack([x,p[:,1],p[:,2]],-1); P=[]
    cab=box(p,(0,1.62,1.0),(1.12,1.08,.9),.13); s=(p[:,1]-1.65)*.24; cab=np.maximum(cab,.96*(.1+np.maximum(s,0)-p[:,2]))
    ws=box(np.stack([p[:,0],p[:,1],p[:,2]-np.maximum(s,0)],-1),(0,2.12,.1),(.96,.4,.055),.06)
    P.append((cut(cab,ws),CLOTH)); P.append((ws+.03,GLASS))
    P.append((box(p,(0,2.35,2.9),(1.3,1.35,1.2),.06),METAL))                                 # cargo box
    P.append((sm(box(p,(0,2.86,.75),(.86,.17,.34),.1),box(p,(0,2.75,.9),(.95,.05,.5),.04),.1),CLOTH))  # wind deflector
    gr=box(p,(0,1.3,.1),(.62,.2,.07),.03); P.append((gr+.012,DARK))
    for k in range(4): P.append((box(p,(0,1.16+k*.095,.055),(.6,.017,.03),.012),METAL))
    P.append((box(p,(0,.72,.02),(1.17,.2,.17),.07),METAL)); P.append((box(p,(0,.7,-.15),(.5,.075,.03),.02),DARK))
    P.append((box(p,(0,.92,-.12),(.27,.085,.03),.012),LAMP+10))                                # plate
    w=m-V(.83,1.17,.06); P.append((np.sqrt((np.sqrt(w[:,0]**2+w[:,1]**2)-.2)**2+w[:,2]**2)-.032,METAL)); P.append(((ln(w/V(1,1,.45))-.19)*.45,LAMP))
    P.append((ln((m-V(.86,.72,-.14))/V(1,.8,.6))-.085,LAMP))
    P.append((cap(m,(1.05,2.5,.35),(1.42,2.42,.12),.022,.022),DARK)); P.append((box(m,(1.44,2.12,.1),(.115,.27,.05),.05),METAL)); P.append((cap(m,(1.44,2.42,.12),(1.44,1.82,.12),.02,.02),DARK))
    P.append((cap(p,(-.7,1.76,-.02),(-.12,1.95,.1),.013,.01),DARK)); P.append((cap(p,(.1,1.76,-.02),(.68,1.95,.1),.013,.01),DARK))
    P.append((np.maximum(np.sqrt((p[:,1]-.4)**2+(p[:,2]-.8)**2)-.42,np.abs(x-.9)-.17)-.02,DARK))
    for k in (-.6,-.3,0,.3,.6): P.append((ell(p,(k,3.04,.55),(.06,.035,.05)),LAMP))
    return least(P)

def cat(p):
    """Sitting cat, front view, tail curled round its paws."""
    m=np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],-1)
    b=sm(ell(p,(0,.13,.07),(.115,.135,.125)),ell(p,(0,.235,.0),(.078,.115,.08)),.06); b=sm(b,ell(m,(.085,.075,.03),(.05,.07,.085)),.03)
    leg=sm(cap(m,(.04,.2,-.03),(.037,.03,-.075),.034,.022),ell(m,(.038,.02,-.095),(.027,.02,.036)),.02); b=sm(b,leg,.02)
    b=sm(b,cap(p,(0,.27,-.005),(0,.33,-.02),.062,.055),.04)
    pts=[(.1,.05,.12),(.165,.035,.06),(.17,.03,-.03),(.115,.028,-.105),(.04,.027,-.14),(-.03,.03,-.145)]
    tail=cap(p,pts[0],pts[1],.03,.03)
    for k in range(1,5): tail=sm(tail,cap(p,pts[k],pts[k+1],.03-.002*k,.028-.002*k),.012)
    h=sm(ell(p,(0,.385,-.03),(.088,.074,.074)),ell(m,(.035,.362,-.065),(.042,.034,.038)),.03); h=sm(h,ell(m,(.017,.353,-.1),(.022,.017,.018)),.012)
    e=m-V(.054,.455,-.025); ear=sm(cap(m,(.05,.43,-.02),(.071,.497,-.012),.034,.004),cap(m,(.032,.44,-.02),(.066,.487,-.012),.026,.004),.012); ear=np.maximum(ear,np.abs(e[:,2])-.018)
    inn=cap(m,(.052,.44,-.045),(.067,.478,-.034),.014,.003)
    fur=.0022*np.sin(p[:,0]*170+5*np.sin(p[:,1]*40))*np.sin(p[:,1]*120+p[:,2]*90)
    ey=ln((m-V(.037,.393,-.091))/V(1,.8,.5))*.5-.0105
    return least([(sm(b,sm(h,ear,.012),.03)+fur,HAIR+1),(tail+fur,CLOTH),(inn,DARK),(ey,LAMP),(ell(p,(0,.366,-.116),(.008,.006,.006)),DARK)])

def window(p): return desk(p,True)
def desk(p,side=False):
    # over the shoulder: seated, leaning in, monitor glowing
    P=[]; t=sm(ell(p,(-.32,.98,0),(.225,.27,.15)),ell(p,(-.32,.72,0),(.2,.2,.16)),.1)
    t=sm(t,cap(p,(-.485,1.17,.03),(-.155,1.17,.03),.078,.078),.09); t=sm(t,cap(p,(-.32,1.18,.03),(-.32,1.27,.07),.085,.066),.05)
    a=sm(cap(p,(-.52,1.15,.03),(-.63,.9,.12),.08,.066),cap(p,(-.63,.9,.12),(-.45,.83,.42),.064,.045),.03)
    b=sm(cap(p,(-.12,1.15,.03),(-.01,.9,.12),.08,.066),cap(p,(-.01,.9,.12),(-.2,.83,.42),.064,.045),.03)
    P.append((sm(sm(t,a,.045),b,.045)+folds(p),CLOTH))
    q=p-V(-.32,1.215,-.06); hood=np.sqrt((np.sqrt((q[:,0]/1.25)**2+(q[:,1]*1.25+q[:,2]*.5)**2)-.075)**2+q[:,2]**2)-.042
    P.append((sm(hood,ell(p,(-.32,1.16,-.1),(.1,.085,.05)),.05)+folds(p,.7),CLOTH))
    P+=head(p,(-.31,1.44,.09),-.05)
    P.append((box(p,(0,.77,.62),(1.6,.022,.42),.01),METAL)); P.append((box(p,(-.33,.8,.45),(.2,.012,.065),.008),DARK))
    P.append((box(p,(-.12,1.2,.86),(.47,.285,.022),.015),DARK)); P.append((box(p,(-.12,1.2,.833),(.45,.265,.008),.004),SCREEN))
    P.append((box(p,(-.12,.86,.88),(.035,.09,.02),.01),DARK)); P.append((box(p,(-.12,.797,.84),(.15,.008,.09),.006),DARK))
    mug=np.maximum(np.maximum(np.sqrt((p[:,0]-.5)**2+(p[:,2]-.5)**2)-.046,np.abs(p[:,1]-.845)-.055),-np.maximum(np.sqrt((p[:,0]-.5)**2+(p[:,2]-.5)**2)-.038,.81-p[:,1]))
    r=p-V(.556,.845,.5); P.append((np.minimum(mug,np.sqrt((np.sqrt(r[:,0]**2+r[:,1]**2)-.03)**2+r[:,2]**2)-.008),METAL))
    for k,(w,o) in enumerate(() if side else ((.15,0),(.135,.015),(.15,-.01))): P.append((box(p,(.86+o,.812+k*.04,.6),(w,.017,.11),.006),(METAL,CLOTH,DARK)[k]))
    P.append((cap(p,(-.95,.8,.75),(-.95,1.2,.72),.013,.013),METAL)); P.append((cap(p,(-.95,1.2,.72),(-.78,1.37,.62),.013,.013),METAL)); P.append((cap(p,(-.95,.795,.75),(-.95,.805,.75),.075,.075),DARK)); P.append((cap(p,(-.8,1.36,.63),(-.72,1.29,.58),.03,.075),CLOTH))
    ch=np.minimum(box(p,(-.32,.72,-.24),(.235,.3,.035),.05),cap(p,(-.32,.2,-.2),(-.32,.5,-.2),.03,.03)); P.append((ch,DARK))
    return least(P)

# name: scene, size, camera, look-at, zoom, lights [(pos, power, falloff)], ambient
SC={"man":(man,(560,900),(0.05,1.2,-6),(.06,.9,0),6.0,[((-1.5,3.6,-2.6),.55,0),((-1.1,1.9,2.2),2.6,0),((1.3,1.7,2.2),2.6,0)],.04),
    "cat":(cat,(620,800),(0,.33,-1.7),(.02,.25,0),6.2,[((-1.6,1.8,-.7),.75,0),((.9,.6,1.2),2.4,0),((-.9,.5,1.2),2.0,0)],.02),
    "truck":(truck,(960,960),(0,.8,-7.5),(0,1.52,0),4.1,[((-4.5,6.5,-1.2),1.0,0),((3.5,3,-1.),.5,0)],.05),
    "desk":(desk,(1080,704),(.02,1.5,-1.75),(-.1,1.14,.4),3.3,[((-.12,1.2,.6),.42,1),((2.4,3.2,.6),.45,0),((-1.7,2.3,-.5),1.1,0)],.03),
    "window":(window,(470,260),(3.,1.3,-.35),(-.3,1.15,.36),6.9,[((.45,1.35,.75),1.0,1),((.6,3.2,-1.2),.35,0)],.03),
    "home":(walk,(300,480),(.25,1.25,6.),(0,.92,0),5.9,[((-1.2,2.2,-2.4),2.2,0),((1.2,2.2,-2.4),2.2,0)],.02)}
SC["vend"]=(vend,(420,640),(-2.6,1.45,-5.),(0,.93,0),5.4,[((1.5,3.2,-3.5),.5,0),((-3.,2.5,-1.),.35,0)],.04)
for k,a in enumerate([(k*np.pi/2+.35,False) for k in range(4)]+[(None,False,"buy"),(None,False,"can")]):
    SC[f"snack{k}"]=(lambda p,a=a:walk(p,*a),(300,480),(6.,1.25,.9),(0,.92,.02),5.9,[((2.6,1.9,3.2),.95,0),((1.5,3.,-3.),.45,0)],.05)
for k in range(4): SC[f"walk{k}"]=(lambda p,k=k:walk(p,k*np.pi/2+.35),(300,480),(6.,1.25,.9),(0,.92,.02),5.9,[((3.,4.,2.5),.95,0),((1.,2.,-3.),.25,0)],.12)

for k in range(len(MOVES)): SC[f"slash{k}"]=(lambda p,k=k:fighter(p,k),(960,800),(6.,1.48,1.35),(0,1.23,.20),3.465,[((3.2,3.6,2.6),1.,0),((1.,2.5,-3.),.35,0)],.06)
SC["bug"]=(beetle,(900,640),(3.1,2.5,-5.6),(.06,.84,-.2),4.75,[((-2.5,4.2,-1.2),1.0,0),((4.,2.5,2.5),.55,0)],.02)

def render(name):
    f,(W,H),eye,at,zoom,lights,amb=SC[name]; eye,at=V(*eye),V(*at)
    z=at-eye; z/=np.linalg.norm(z); x=np.cross(V(0,1,0),z); x/=np.linalg.norm(x); y=np.cross(z,x)
    v,u=np.mgrid[0:H,0:W].astype(F); u=(u-W/2)/(H/2); v=-(v-H/2)/(H/2)
    d=(z*zoom+u[...,None]*x+v[...,None]*y).reshape(-1,3); d/=ln(d)[:,None]
    if name.startswith("slash"):                    # mostly empty frame: find the figure on a coarse grid, then trace only around it
        small=lambda d: [np.concatenate(a) for a in zip(*(shade((name,b)) for b in np.array_split(d,len(d)//2000+1)))]
        c=small(d.reshape(H,W,3)[::5,::5].reshape(-1,3))[1].reshape((H+4)//5,(W+4)//5); i=np.where(np.repeat(np.repeat(cv2.dilate(c,np.ones((5,5))),5,0),5,1)[:H,:W].ravel()>0)[0]; R=small(d[i])
        def full(k,z0): o=np.full((H*W,)+R[k].shape[1:],z0,F); o[i]=R[k]; return o.reshape((H,W)+R[k].shape[1:])
        n=full(2,0); return full(0,0),full(1,0),np.stack([n@x,-(n@y)],-1),full(3,-1),full(4,20)
    B=np.array_split(np.arange(len(d)),64); w=[(name,d[b]) for b in B]      # spread the rays over most of the cores
    with mp.Pool(max(1,mp.cpu_count()-4)) as pool: R=pool.map(shade,w,1)
    full=lambda k,z0:np.concatenate([q[k] for q in R]).reshape((H,W)+R[0][k].shape[1:])
    n=full(2,0); return full(0,0),full(1,0),np.stack([n@x,-(n@y)],-1),full(3,0),full(4,0)

def shade(job):
    name,d=job; f,_,eye,at,_,lights,amb=SC[name]; eye=V(*eye); far=ln(V(*at)-eye)+2.6
    t=np.full(len(d),.4,F); act=np.arange(len(d)); hit=np.zeros(len(d),bool)
    for _ in range(110):
        q=f(eye+d[act]*t[act,None])[0]; t[act]+=q*.8; h=q<.0012; hit[act[h]]=1; act=act[~h&(t[act]<far)]
        if not len(act): break
    i=np.where(hit)[0]
    if not len(i): z=np.zeros(len(d),F); return z,z,np.zeros((len(d),3),F),z-1,z+20
    p=eye+d[i]*t[i,None]; _,m=f(p); e=.0022
    n=sum(np.array(k,F)*f(p+e*V(*k))[0][:,None] for k in((1,-1,-1),(-1,-1,1),(-1,1,-1),(1,1,1))); n/=ln(n)[:,None]+1e-9
    ao=np.clip(1-sum(np.maximum(s-f(p+n*s)[0],0)*w for s,w in((.03,5),(.08,3),(.18,1.4))),.15,1)
    L=np.full(len(i),amb,F)
    for lp,pw,fall in lights:
        l=V(*lp)-p; r=ln(l); l/=r[:,None]; nd=np.maximum((n*l).sum(-1),0); sh=np.ones(len(i),F); s=np.full(len(i),.03,F)
        for _ in range(16): q=f(p+n*.012+l*s[:,None])[0]; sh=np.minimum(sh,np.clip(12*q/s,0,1)); s+=np.clip(q,.02,.4); sh[s>r]=sh[s>r]
        L+=nd*pw*sh/((r*1.35)**2 if fall else 1)
    L*=ao; alb=np.array([.45,1.,.95,.42,.12,1.05,9,9]+[1,1,.62]+[1]*7,F)[m]; T=np.clip(L*alb,0,1)
    T[(m==LAMP)|(m==SCREEN)|(m==LAMP+10)]=1
    if name=="truck": g=m==GLASS; T[g]=np.clip(.75*((p[g,0]*.8+p[g,1]*1.0)%1.15<.33),0,1)*.8
    def full(a,z0): o=np.full((len(d),)+a.shape[1:],z0,F); o[i]=a; return o
    return full(T,0),full(np.ones(len(i),F),0),full(n,0),full(m.astype(F),-1),full(t[i],20)

def city(day=False):
    """City from a rooftop, by night or in morning sun: boxes and tanks hit exactly, moon behind on the left. Prints the hero window's corners."""
    W,H=1290,840; R=np.random.default_rng(12); B=[]; C=[]                 # boxes (lo, hi, kind), cylinders (x, z, r, y0, y1)
    def add(x,z,w,d,h,kind=1): B.append((x-w/2,0.,z-d/2,x+w/2,h,z+d/2,kind))
    def roof(x,z,w,d,h):                                                   # parapet, plant room, tanks, masts
        for a,b,c,e in((x,z-d/2+.3,w,.6),(x-w/2+.3,z,.6,d),(x+w/2-.3,z,.6,d)): B.append((a-c/2,h,b-e/2,a+c/2,h+1.3,b+e/2,0))
        rx,rz=x+R.uniform(-.2,.2)*w,z+R.uniform(-.1,.2)*d; B.append((rx-w*.18,h,rz-d*.16,rx+w*.18,h+R.uniform(3,5.5),rz+d*.16,0))
        if R.random()<.6: C.append((x+R.uniform(-.32,.32)*w,z-d*.2,1.9,h+1.8,h+6)); 
        if R.random()<.55: mx=rx+R.uniform(-1,1); B.append((mx-.16,h,rz-.16,mx+.16,h+R.uniform(11,20),rz+.16,0))
    hero=(19.,62.,23.,20.,69.); add(*hero); x,z,w,d,h=hero; add(x+1,z+1,w*.62,d*.6,h+9); roof(x+1,z+1,w*.62,d*.6,h+9); roof(x,z,w,d,h)
    for zz,lo,hi in((48,18,34),(88,34,62),(122,44,84),(168,50,104),(225,60,122),(300,60,135)):   # blocks, leaving a street open
        x=-zz*.95-20
        while x<zz*.95+20:
            w=R.uniform(13,24)*(1+zz/420); d=R.uniform(14,20); h=R.uniform(lo,hi); cx=x+w/2; z=zz+R.uniform(-5,5)
            if not (abs(cx+7)<w/2+5) and not (zz<100 and cx+w/2>4 and cx-w/2<35):
                add(cx,z,w,d,h); 
                if zz<200: roof(cx,z,w,d,h)
                if R.random()<.4: add(cx,z,w*.6,d*.6,h+R.uniform(6,14))
            x+=w+R.uniform(1,5)
    B.append((-60,0,8,-9,27,24,0)); B.append((-60,27,23.2,-9,28.6,24,0)); B.append((-9.8,27,8,-9,28.6,24,0))              # our own rooftop
    for a in(-15.5,-20.5): B.append((a-1.7,27,19,a+1.7,29.6,21.6,3))
    C.append((-28,20,2.6,30,37)); 
    for a,b in((-30,18.4),(-26.2,18.4),(-30,21.6),(-26.2,21.6)): B.append((a-.18,27,b-.18,a+.18,30,b+.18,0))
    B.append((-900,-1,0,900,0,900,0))                                      # street, and what stands at its far end
    for x,z,w,h in((-36,330,26,66),(-12,390,22,48),(9,360,24,78),(-24,470,40,92),(16,480,40,60)): add(x,z,w,20,h)
    eye=V(-3,38,-8); at=V(1.5,43.5,62); zoom=1.62
    z=at-eye; z/=np.linalg.norm(z); x=np.cross(V(0,1,0),z); x/=np.linalg.norm(x); y=np.cross(z,x)
    v,u=np.mgrid[0:H,0:W].astype(F); u=(u-W/2)/(H/2); v=-(v-H/2)/(H/2); D=(z*zoom+u[...,None]*x+v[...,None]*y).reshape(-1,3); D/=ln(D)[:,None]
    def hit(o,D,shadow=False):
        n=len(D); best=np.full(n,1e9,F); ident=np.full(n,-1); N=np.zeros((n,3),F); inv=1/np.where(np.abs(D)<1e-6,1e-6,D)
        for i,b in enumerate(B):
            t0=(V(*b[:3])-o)*inv; t1=(V(*b[3:6])-o)*inv; lo=np.minimum(t0,t1); q=lo.max(-1); g=np.maximum(t0,t1).min(-1); k=(g>np.maximum(q,0))&(q>.02)&(q<best)
            if shadow: ident[k]=i; continue
            best[k]=q[k]; ident[k]=i; ax=lo[k].argmax(-1); nn=np.zeros((k.sum(),3),F); nn[np.arange(len(ax)),ax]=-np.sign(D[k][np.arange(len(ax)),ax]); N[k]=nn
        for i,(cx,cz,cr,y0,y1) in enumerate(C):
            ox,oz=(o[...,0]-cx),(o[...,2]-cz); a=D[:,0]**2+D[:,2]**2; bb=ox*D[:,0]+oz*D[:,2]; q=bb*bb-a*(ox*ox+oz*oz-cr*cr); tt=(-bb-np.sqrt(np.maximum(q,0)))/a
            yy=o[...,1]+tt*D[:,1]; k=(q>0)&(tt>.02)&(tt<best)&(yy>y0)&(yy<y1)
            if shadow: ident[k]=1; continue
            best[k]=tt[k]; ident[k]=1000+i; pp=o+tt[k,None]*D[k]; N[k]=np.stack([(pp[:,0]-cx)/cr,0*pp[:,0],(pp[:,2]-cz)/cr],-1)
        return best,ident,N
    t,I,N=hit(eye,D); A=I>=0; P=eye+t[:,None]*D; moon=V(.5,.62,-.6) if day else V(-.62,.42,.66); moon/=np.linalg.norm(moon)
    lit=np.maximum(N@moon,0); k=np.where(A&(lit>0))[0]; lit[k]*=hit(P[k]+N[k]*.05,np.repeat(moon[None],len(k),0),True)[1]<0
    T=.03+1.15*lit+.10*np.maximum(-N[:,0],0)+.42*np.exp(-np.maximum(P[:,1],0)/9)*(N[:,1]==0)+.25*(N[:,1]>.5)
    if day: T=.3+.95*lit+.15*(N[:,1]==0)*np.clip(P[:,1]/60,0,1)
    M=(100+I*4+np.abs(N).argmax(-1)).astype(F)
    # windows
    kind=np.array([b[6] for b in B]+[0]); wall=A&(I<1000)&(N[:,1]==0); wall[wall]=kind[I[wall]]==1
    i=np.where(wall)[0]; b=np.array([q[:6] for q in B],F)[I[i]]; side=np.abs(N[i,0])>.5; a=np.where(side,P[i,2]-b[:,2],P[i,0]-b[:,0]); L=np.where(side,b[:,5]-b[:,2],b[:,3]-b[:,0])
    far=t[i]>150; cw=np.where(far,3.4,2.5); m=np.maximum(np.round((L-1.6)/cw),1); cw=(L-1.6)/m; ca=np.floor((a-.8)/cw); fa=(a-.8)/cw-ca; hy=b[:,4]-1.8-P[i,1]; cy=np.floor(hy/3.3); fy=hy/3.3-cy
    win=(ca>=0)&(ca<m)&(fa>.2)&(fa<.8)&(fy>.22)&(fy<.76)&(hy>0); rnd=np.abs(np.sin(ca*12.9898+cy*78.233+I[i]*37.719+side*11.3)*43758.5453)%1
    hw=(I[i]==0)&~side&(ca==4)&(cy==6); near=(I[i]==0)&~side&(np.abs(ca-4)<=1)&(np.abs(cy-6)<=1)
    on=win&(rnd<np.where(t[i]<140,.13,.09))&~near&(not day); off=win&~on
    tone=.13+.26*((I[i]*.618)%1); front=~side&(N[i,2]<0); T[i[front]]+=(0 if day else 1)*tone[front]*(I[i[front]]!=0); T[i[off]]*=.12; M[i[off&(I[i]==0)]]+=.8    # the hero tower gets crisp window frames
    T[i[on]]=1; M[i[on]]=LAMP
    bandy=(fy>.92)&(hy>0)&(t[i]<110)&(I[i]!=0); T[i[bandy]]+=.3
    fog=np.clip((t-85)/330,0,.62); T=np.where(A&(M!=LAMP),T*(1-fog)+(.8 if day else .62)*fog,T)
    q=i[hw&win]; ys,xs=np.divmod(q,W); print("hero window, 0..1290 x 0..840:",[(int(xs[j]),int(ys[j])) for j in((xs+ys).argmin(),(ys-xs).argmin(),(xs+ys).argmax(),(xs-ys).argmin())])
    sh=lambda a:np.asarray(a,F).reshape((H,W)+a.shape[1:]); return sh(np.clip(T,0,1)*A),sh(A),sh(np.stack([N@x,-(N@y)],-1)),sh(np.where(A,M,-1)),np.zeros((H,W),F)

def ink(name):
    T,A,n2,M,Z=city(name=="day") if name in("city","day") else [np.concatenate(a,1) for a in zip(*(render(f"{name}{k}") for k in range({"snack":6}.get(name,4))))] if name in("walk","snack") else render(name); H,W=T.shape; yy,xx=np.mgrid[0:H,0:W].astype(F)
    # strokes wrap around the form; hair strokes run along it
    a0=np.deg2rad(34); vx=n2[...,0]*np.cos(a0)-n2[...,1]*np.sin(a0); vy=n2[...,0]*np.sin(a0)+n2[...,1]*np.cos(a0)
    h=(M==HAIR); vx=np.where(h,n2[...,0]*.9+.25,vx); vy=np.where(h,n2[...,1]*.9+.1,vy)
    c=G(vx*vx-vy*vy,7)+.10*np.cos(2*.6); s=G(2*vx*vy,7)+.10*np.sin(2*.6); o=np.arctan2(s,c)/2; fx,fy=np.cos(o).astype(F),np.sin(o).astype(F)
    def strokes(vx,vy,L,w,seed):
        n=G(np.random.default_rng(seed).standard_normal((H,W)).astype(F),w); acc=n.copy()
        for sg in(1,-1):
            X,Y=xx.copy(),yy.copy(); dx,dy=vx*sg,vy*sg
            for k in range(L):
                X+=dx*1.6; Y+=dy*1.6; nx=cv2.remap(vx,X,Y,1,borderMode=1); ny=cv2.remap(vy,X,Y,1,borderMode=1)
                g=np.sign(nx*dx+ny*dy); g[g==0]=1; dx,dy=nx*g,ny*g; acc+=cv2.remap(n,X,Y,1,borderMode=4)*(1-k/L)
        acc-=G(acc,14); acc/=np.sqrt(G(acc*acc,22))+1e-6; return .5*(1+np.tanh(acc*.85))
    s1=strokes(fx,fy,26,1.35,1); c1,s_=np.cos(1.05),np.sin(1.05); s2=strokes(fx*c1-fy*s_,fx*s_+fy*c1,18,1.25,2)
    t=G(T*A,1.2)/(G(A,1.2)+1e-3); lay=lambda st,lo,hi:st>np.clip((t-lo)/(hi-lo),0,1)+.02
    k=(t<.09)|(lay(s1,.05,.74)&(t<.7))|(lay(s2,.03,.4)&(t<.36))
    flat=np.isin(M,(LAMP,SCREEN,LAMP+10)); k&=~flat
    # drawn lines where materials, depth or creases change: ink on light, scratched white in the dark
    def jump(a,th): return (np.abs(cv2.Sobel(a,5,1,0))+np.abs(cv2.Sobel(a,5,0,1)))>th
    e=(jump(M,.5)|jump(Z,.22))&(A>0); cr=(np.abs(G(n2[...,0],1)-G(n2[...,0],4))+np.abs(G(n2[...,1],1)-G(n2[...,1],4)))>.34
    e=cv2.dilate(e.astype(np.uint8),np.ones((2,2)))>0; dark=G(k*1.,7)>.72
    k=np.where(e,~dark,k); k=np.where(cr&~e&~dark&(M!=HAIR)&~flat,True,k)
    def clean(b,q):
        n,l,st,_=cv2.connectedComponentsWithStats(b.astype(np.uint8),connectivity=8); return (st[:,4]>=q)[l]&b
    k=clean(k,14); k=~clean(~k,9)
    A=(A>0).astype(np.uint8); E=cv2.dilate(A,cv2.getStructuringElement(2,(7,7)))
    from PIL import Image
    if name in("window","home"):                                 # ink only: the lit window shows through
        o=np.zeros((H,W,4),np.uint8); o[(A>0)&k]=(0x12,0x13,0x16,255); return Image.fromarray(o).quantize(2,method=2).save(f"intro_{name}.png",optimize=True)
    out=np.zeros((H,W,4),np.uint8); i=int(name[5:]) if name[:5]=="slash" else 0
    if name[:5]=="slash" and "sw" in MOVES[i]:       # the swing's crescent, behind him: flat, outlined, with speed lines along it
        a,b=(np.array(q,F) for q in smear(i,W,H,*SC[name][2:5])); poly=[np.int32(np.concatenate([a,b[::-1]]))]
        cv2.fillPoly(out,poly,(0xff,0x5a,0x45,255) if i==16 else (0xf2,0xf4,0xf4,255)); cv2.polylines(out,poly,True,(0x12,0x13,0x16,255),3)
        for j,(q,t0) in enumerate(((.12,8),(.24,16),(.42,12),(.55,22),(.74,18),(.88,26))): cv2.polylines(out,[np.int32(a*(1-q)+b*q)[t0:40-j%3*3]],False,(0x12,0x13,0x16,255),2+j%2)
    out[E>0]=(0xf2,0xf4,0xf4,255); out[(A>0)&k]=(0x12,0x13,0x16,255)
    out[(A>0)&(cv2.distanceTransform(A,cv2.DIST_L2,5)<2.6)]=(0x12,0x13,0x16,255)
    if name in("vend","snack","bug") or name[:5]=="slash": out[(A>0)&(M==SCREEN)]=(0xff,0x5a,0x45,255)      # the machine's light, the can, the scarf, the bug's eyes
    Image.fromarray(out).quantize(5,method=2).save(f"slash/{i:02}.png" if name[:5]=="slash" else f"intro_{name}.png",optimize=True)

if __name__=="__main__":
    if sys.argv[1]!="slash": ink(sys.argv[1])
    else:                                            # all of the hero's sword drawings, or only the numbers given
        with mp.Pool(max(1,mp.cpu_count()-4)) as pool: pool.map(ink,[f"slash{k}" for k in map(int,sys.argv[2:] or range(len(MOVES)))],1)
