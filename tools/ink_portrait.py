"""One-off: portrait.webp -> portrait_ink.png (pen-and-ink hatching). Run from the repo root after changing the photo.
Needs: pip install opencv-python-headless pillow. Hair and eye regions are hand-placed for this photo; re-place them for a new one."""
import cv2, numpy as np
G=lambda a,s:cv2.GaussianBlur(np.asarray(a,np.float32),(0,0),s)
N=1290; im=cv2.imread("portrait.webp"); H,W=im.shape[:2]
# cut the figure out of the background
m=np.full((H,W),cv2.GC_PR_BGD,np.uint8)
cv2.ellipse(m,(705,560),(500,560),0,0,360,int(cv2.GC_PR_FGD),-1)
cv2.fillPoly(m,[np.array([[60,1439],[300,1270],[480,1130],[1000,1060],[1180,1220],[1439,1350],[1439,1439]])],int(cv2.GC_PR_FGD))
cv2.ellipse(m,(740,640),(330,480),0,0,360,int(cv2.GC_FGD),-1)
cv2.fillPoly(m,[np.array([[300,1439],[480,1250],[1000,1200],[1250,1439]])],int(cv2.GC_FGD))
m[:20]=0; m[:900,:200]=0; m[:900,1200:]=0; m[:1050,1250:]=0
cv2.grabCut(im,m,None,np.zeros((1,65)),np.zeros((1,65)),8,cv2.GC_INIT_WITH_MASK)
a=np.where((m==1)|(m==3),255,0).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(a); a=np.where(l==1+st[1:,4].argmax(),255,0).astype(np.uint8)
a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((9,9)))
a=cv2.GaussianBlur(a,(0,0),2.5)
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); g=cv2.bilateralFilter(g,9,25,9)
raw=cv2.resize(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(N,N),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
g=cv2.createCLAHE(2.4,(4,4)).apply(g).astype(np.float32)/255
g=cv2.resize(g,(N,N),interpolation=cv2.INTER_CUBIC); A=cv2.resize(a,(N,N),interpolation=cv2.INTER_CUBIC)
cv2.fillPoly(A,[np.array([[440,0],[700,0],[700,44],[610,58],[530,88],[440,110]])],0)
K=N/1440; hp=np.array([[200,0],[1240,0],[1240,655],[1090,655],[1056,610],[1040,500],[960,385],[860,305],[740,292],[625,322],[560,385],[520,480],[500,590],[508,680],[448,625],[425,690],[300,672],[250,690],[200,600]])*K
HM=np.zeros((N,N),np.uint8); cv2.fillPoly(HM,[hp.astype(np.int32)],255)
back=np.array([[340,870],[420,860],[470,1040],[420,1040]])*K; cv2.fillPoly(HM,[back.astype(np.int32)],255)
lo,hi=np.percentile(g[A>128],[2,96]); t=np.clip((g-lo)/(hi-lo),0,1)**.85
yy,xx=np.mgrid[0:N,0:N].astype(np.float32)
def flow(s1,s2,ang,w):                       # stroke direction: along the form, falling back to a pen angle
    b=G(t,s1); gx=cv2.Sobel(b,5,1,0); gy=cv2.Sobel(b,5,0,1)
    c=G(gx*gx-gy*gy,s2); s=G(2*gx*gy,s2); m=np.sqrt(c*c+s*s)+1e-9
    k=m/(m+w*np.median(m)); th=np.deg2rad(ang)*2
    c=-c/m*k+np.cos(th)*(1-k); s=-s/m*k+np.sin(th)*(1-k)
    o=np.arctan2(s,c)/2; return np.cos(o).astype(np.float32),np.sin(o).astype(np.float32)
def strokes(vx,vy,L,w,seed):                 # line integral convolution -> long tapered pen strokes, 0..1 uniform
    n=G(np.random.default_rng(seed).standard_normal((N,N)).astype(np.float32),w); acc=n.copy()
    for sg in(1,-1):
        X,Y=xx.copy(),yy.copy(); dx,dy=vx*sg,vy*sg
        for i in range(L):
            X+=dx*1.6; Y+=dy*1.6
            nx=cv2.remap(vx,X,Y,1,borderMode=1); ny=cv2.remap(vy,X,Y,1,borderMode=1)
            f=np.sign(nx*dx+ny*dy); f[f==0]=1; dx,dy=nx*f,ny*f
            acc+=cv2.remap(n,X,Y,1,borderMode=4)*(1-i/L)
    acc-=G(acc,14); acc/=np.sqrt(G(acc*acc,22))+1e-6
    return .5*(1+np.tanh(acc*.85))
form=flow(5,16,38,1.2); hair=flow(2.2,8,70,.12)
hm=G(HM/255.,5)
s1=strokes(*form,22,1.2,1); c,s=np.cos(1.05),np.sin(1.05)
s2=strokes(form[0]*c-form[1]*s,form[0]*s+form[1]*c,16,1.15,2)
s3=strokes(*hair,44,1.15,3)
T=G(t,2.2)
lay=lambda st,lo,hi:st>np.clip((T-lo)/(hi-lo),0,1)*1.0+.02
T=np.clip(T,0,1)**.86
s2_ok=np.ones((N,N),bool)
for ex,ey,rx,ry in((660,650,125,62),(965,640,100,52)):   # eyes: stretch local contrast so lids, iris and sclera stay readable
    z=np.clip(1.25-np.sqrt(((xx/K-ex)/rx)**2+((yy/K-ey)/ry)**2),0,.3)/.3; z=G(z,3)
    b=G(raw,1.5); l0,l1=np.percentile(b[z>.9],[7,80]); T=T*(1-z)+z*np.clip((b-l0)/(l1-l0),0,1)*.95; s2_ok&=z<.3
skin=(T<.13)|(lay(s1,.12,.80)&(T<.74))|(lay(s2,.06,.46)&(T<.42)&s2_ok)
hr=raw[(HM>0)&(A>128)]; q0,q1=np.percentile(hr,[35,98]); R=np.clip((G(raw,1.6)-q0)/(q1-q0),0,1)
hairink=s3>R**.8*.80-.04
ink=np.where(hm>.5,hairink,skin)
# contours: difference of gaussians, smoothed along the flow so they read as drawn lines
d=G(t,1.8)-1.0*G(t,5.5); e=d.copy(); X,Y=xx.copy(),yy.copy(); X2,Y2=xx.copy(),yy.copy(); fv=flow(2.5,4,38,.05)
for i in range(6):
    X+=cv2.remap(fv[0],X,Y,1)*1.0; Y+=cv2.remap(fv[1],X,Y,1)*1.0; e+=cv2.remap(d,X,Y,1,borderMode=1)
e/=7; ink|=e<-.028
ink&=~((e>.05)&(hm>.5)&(R>.12))                      # white strands
# drop specks
def clean(m,k):
    n,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),connectivity=8); return (st[:,4]>=k)[l]&m
ink=clean(ink,26); ink=~clean(~ink,16)
# ragged flyaway strands, tapered, leaving the silhouette along the hair flow
rng=np.random.default_rng(11); cn=max(cv2.findContours(((A>128)&(HM>0)).astype(np.uint8),0,1)[0],key=len)[:,0]
ctr=np.array([640,420.]); fly=np.zeros((N,N),np.uint8)
for q in cn[rng.choice(len(cn),75,False)].astype(float):
    if q[1]>560 or (A[int(max(q[1]-6,0)):int(q[1]+7),int(max(q[0]-6,0)):int(q[0]+7)]>128).all(): continue
    n_=(q-ctr)/np.linalg.norm(q-ctr); tg=np.array([-n_[1],n_[0]])*(1 if q[0]>600 else -1)   # sweep down and out from the parting
    L=rng.uniform(55,125); p=q-n_*12-tg*14; w0=rng.uniform(7,13)
    for u in np.linspace(0,1,40):
        c_=p+(tg*(1-.1*u)+n_*(.12+.34*u))*L*u; cv2.circle(fly,(int(c_[0]*8),int(c_[1]*8)),max(3,int(w0*(1-u)**.8*4)),255,-1,cv2.LINE_8,3)
A=np.maximum(A,fly); ink|=fly>0
E=cv2.dilate(A,np.ones((13,13))); out=np.zeros((N,N,4),np.uint8); out[...,:3]=(0xf4,0xf4,0xf2); out[...,3]=np.where(E>128,255,0)
w=2+2*(np.sin(xx/37)+np.cos(yy/29))/2                        # outline weight varies like a brush
dt=cv2.distanceTransform((A>128).astype(np.uint8),cv2.DIST_L2,5)
out[(A>128)&(ink|(dt<w+2.2))]=(0x16,0x13,0x12,255)
from PIL import Image
Image.fromarray(out[...,[2,1,0,3]]).quantize(4,method=2).save("portrait_ink.png",optimize=True)
