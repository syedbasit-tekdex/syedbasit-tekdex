"""The profile card: a manga page. build() turns raw stats into the finished SVG string."""
import base64, math, random

INK, PAP, COR = "#121316", "#f2f4f4", "#ff5a45"      # ink, paper, the one accent


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


def css():
    return "".join(f"@font-face{{font-family:{n};font-weight:{w};src:url(data:font/woff2;base64,{b64(f'fonts/{f}.woff2')}) format('woff2')}}"
                   for n, w, f in [("Dela", 400, "dela"), ("Bar", 600, "barlow-semibold"), ("Bar", 800, "barlow-extrabold")])


# Every element rests in its final state, so reduced motion shows the finished page.
# --t shifts the whole timeline (set it + pause to inspect a frame). --c is when the film ends and the cuts start, --i when the page starts.
MOTION = """
svg{--c:30.5s;--i:34.45s}
.sc{opacity:0;animation:show var(--n) calc(var(--o,0s) + var(--d) - var(--t,0s))}
.m{animation-duration:var(--n);animation-delay:calc(var(--o,0s) + var(--d) - var(--t,0s));animation-fill-mode:both;animation-timing-function:cubic-bezier(.16,1,.3,1)}
.zoom{animation-name:zoom;transform-origin:571px 388px}.zoom,.far,.sun,.moon{animation-timing-function:linear}.far{animation-name:far}
.sun{animation-name:sun}.moon{animation-name:moon;animation-timing-function:ease-out}.go{animation-name:go;animation-timing-function:linear}.walk{animation:walk 1s steps(4) infinite}.turn{animation-name:turn;animation-timing-function:cubic-bezier(.5,0,.4,1);transform-origin:0 0}
.rise{animation:rise .5s linear infinite}.sway{animation-name:sway;animation-timing-function:linear}.rain{animation:rain var(--v) linear infinite}.pip{opacity:0;animation:pip .6s linear infinite}.gust{animation:gust 2.6s ease-in-out infinite alternate;transform-origin:430px 690px}.away{animation-name:away}.hang{animation-name:hang;animation-timing-function:cubic-bezier(.1,.7,.3,1)}.bolt{opacity:0;animation-name:bolt;animation-timing-function:linear}.truck{animation-name:truck;animation-timing-function:cubic-bezier(.6,0,.9,.35)}
.near{animation-name:near;animation-timing-function:ease-in}.push{animation-name:push;animation-timing-function:linear;transform-origin:560px 340px}.step{animation-name:step}.fade{animation-name:fade}.open{animation-name:open}
.cap{animation-name:cap;--n:.5s}.hit{animation-name:hit;animation-timing-function:linear}.lines{animation-name:lines}
.lidu{animation-name:lidu}.lidd{animation-name:lidd}.lidu,.lidd{animation-timing-function:cubic-bezier(.6,0,.2,1)}.look{animation-name:look;animation-timing-function:ease-out}
@keyframes show{from,to{opacity:1}}@keyframes zoom{0%{transform:none}35%{transform:scale(1.25);animation-timing-function:cubic-bezier(.6,0,.2,1)}75%{transform:translate(-141px,20px) scale(5)}100%{transform:translate(-141px,20px) scale(5.7)}}@keyframes far{from{transform:translate(60px,0)}to{transform:translate(-60px,0)}}
@keyframes sun{to{transform:translate(20px,130px)}}@keyframes moon{from{transform:translate(-20px,90px)}}@keyframes go{from{transform:translate(var(--a),0)}to{transform:translate(var(--b),0)}}@keyframes walk{to{transform:translate(-1200px,0)}}@keyframes turn{from{transform:rotate(var(--a))}to{transform:rotate(var(--b))}}
@keyframes rain{to{transform:translate(calc(var(--h)*-.25),var(--h))}}@keyframes pip{0%,17%{opacity:1}17.1%{opacity:0}}@keyframes gust{from{transform:skewX(3deg)}to{transform:skewX(-7deg)}}@keyframes away{to{opacity:0}}@keyframes hang{from{opacity:0;transform:translate(45px,-180px)}30%{opacity:1}}@keyframes bolt{0%{opacity:0}8%{opacity:1}30%{opacity:.8}100%{opacity:0}}@keyframes rise{to{transform:translate(0,-896px)}}@keyframes sway{from{transform:translate(70px,0)}}@keyframes truck{from{transform:scale(.2)}to{transform:scale(1.5)}}@keyframes near{from{transform:scale(.04)}to{transform:scale(.2)}}
@keyframes push{from{transform:scale(1.02)}to{transform:scale(1.1)}}@keyframes step{from{transform:translateX(-300px)}}@keyframes fade{from{opacity:0}}@keyframes open{from{transform:scaleY(0)}}
@keyframes cap{from{opacity:0;transform:translateX(var(--x,-46px))}}@keyframes lines{from{transform:scale(1.5)}}
@keyframes hit{0%{transform:scale(2.6)}14%{transform:translate(-16px,12px)}24%{transform:translate(14px,-10px)}34%{transform:translate(-9px,-7px)}44%{transform:translate(7px,6px)}56%{transform:none}100%{transform:scale(1.07)}}
@keyframes lidu{0%{transform:none}14%,20%{transform:translateY(-46px)}30%{transform:none}52%,100%{transform:translateY(-150px)}}
@keyframes lidd{0%{transform:none}14%,20%{transform:translateY(46px)}30%{transform:none}52%,100%{transform:translateY(150px)}}
@keyframes look{from{transform:scale(1.12)}to{transform:none}}
.cv,.cv *{--i:var(--c)}
.a,.cv *,.cv{animation-duration:var(--n,.45s);animation-delay:calc(var(--i) + var(--d,0s) - var(--t,0s));animation-fill-mode:both;animation-timing-function:cubic-bezier(.16,1,.3,1)}
.snap{animation-name:snap}.slam{animation-name:slam;transform-origin:236px 300px}.burst{animation-name:burst;transform-origin:236px 235px}
.brush{animation-name:brush;animation-duration:.6s}.pop{animation-name:pop}.stamp{animation-name:stamp;animation-duration:.3s;animation-timing-function:cubic-bezier(.5,0,.9,.4);transform-origin:778px 122px}
.wipe{animation-name:wipe;animation-duration:.9s;transform-box:fill-box;transform-origin:0 50%}.grow{animation-name:grow;animation-duration:.6s;transform-box:fill-box;transform-origin:50% 100%}
.spin{transform-origin:236px 235px;animation:spin 160s linear infinite}
.bob{animation:bob 1.6s calc(var(--i) + 5s) ease-in-out infinite}.tw{animation:tw 9s calc(var(--i) + var(--d) - var(--t,0s)) steps(1) infinite}
.cv,.now{opacity:0;animation-name:cover;animation-timing-function:steps(1)}.cv{--n:5.95s}
.quake{animation-name:quake;animation-timing-function:linear}.lens{animation-name:lens;--n:.4s}.fr{opacity:0;animation-name:cover;animation-timing-function:steps(1)}.ghost{opacity:0;animation-name:ghost;--n:.22s;animation-timing-function:linear}.drift{animation-name:drift;animation-timing-function:linear}
.dim{animation-name:fade;--n:.35s}.hush{opacity:0;animation-name:hush;--n:2.4s}.mem{animation-name:fade;--n:.12s}
.shard{animation-name:shard;--d:3.95s;--n:2s}.blink{opacity:0;animation-name:blink;--n:.25s;animation-timing-function:linear}.zan{animation-name:zan}
.blink,.ghost,.fr{animation-fill-mode:forwards}
@keyframes cover{0%{opacity:1}100%{opacity:0}}@keyframes blink{0%,45%{opacity:1}}
@keyframes quake{0%,100%{transform:none}20%{transform:translate(-14px,9px)}45%{transform:translate(11px,-8px)}70%{transform:translate(-6px,-4px)}}
@keyframes lens{0%{transform:scale(0,1)}30%{transform:none}100%{transform:scale(1,.13)}}
@keyframes ghost{from{opacity:.55}to{opacity:0;transform:translateX(-46px)}}@keyframes drift{from{transform:translateX(-34px)}to{transform:translateX(16px)}}
@keyframes hush{0%{opacity:0;transform:translateX(-50px)}18%{opacity:1;transform:none}80%{opacity:1;transform:none;animation-timing-function:cubic-bezier(.7,0,1,.5)}100%{opacity:1;transform:translateX(1100px)}}
@keyframes shard{0%{transform:none;animation-timing-function:cubic-bezier(.1,.9,.3,1)}14%{transform:translate(calc(var(--x)*.045),calc(var(--y)*.045)) rotate(calc(var(--r)*.05));animation-timing-function:linear}58%{transform:translate(calc(var(--x)*.085),calc(var(--y)*.085)) rotate(calc(var(--r)*.12));animation-timing-function:cubic-bezier(.6,0,.9,.6)}100%{transform:translate(var(--x),var(--y)) rotate(var(--r)) scale(1.9)}}
@keyframes zan{0%{opacity:0;transform:translate(-30px,8px)}20%,65%{opacity:1;transform:none}100%{opacity:0;transform:translate(40px,-60px)}}
@keyframes snap{from{opacity:0;transform:translateX(70px)}}@keyframes slam{from{opacity:0;transform:scale(1.35)}}
@keyframes burst{from{opacity:0;transform:scale(2)}}@keyframes brush{from{clip-path:inset(-10% 100% -10% -5%)}to{clip-path:inset(-10% -5% -10% -5%)}}
@keyframes pop{from{opacity:0;transform:scale(.4)}}@keyframes stamp{from{opacity:0;transform:scale(2.4)}}
@keyframes wipe{from{transform:scaleX(0)}}@keyframes grow{from{transform:scaleY(0)}}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes bob{50%{transform:translateY(-5px)}}@keyframes tw{0%{opacity:1}80%{opacity:.12}92%{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def T(x,y,s,t,c="",f=INK,a="start",e=""): return f'<text x="{x}" y="{y}" font-size="{s}" class="{c}" fill="{f}" text-anchor="{a}" {e}>{t}</text>'


def bar(x,y,w,h,p,fg,bd,at,k=.28):  # slanted, no track: outline + ink fill
    q=lambda x0,x1:f"{x0+h*k:.1f},{y} {x1+h*k:.1f},{y} {x1:.1f},{y+h} {x0:.1f},{y+h}"
    return f'<polygon points="{q(x,x+w*p)}" fill="{fg}" class="a wipe" style="--d:{at}s"/><polygon points="{q(x,x+w)}" fill="none" stroke="{bd}" stroke-width="2"/>'


def speed(cx,cy,r0,r1,n,seed=7):
    R=random.Random(seed); o=[]
    for i in range(n):
        a=2*math.pi*(i+R.random()*.8)/n; w=R.uniform(.003,.011); r=r0*R.uniform(.86,1.35)
        o.append(f"M{cx+r*math.cos(a):.0f},{cy+r*math.sin(a):.0f}L{cx+r1*math.cos(a-w):.0f},{cy+r1*math.sin(a-w):.0f}L{cx+r1*math.cos(a+w):.0f},{cy+r1*math.sin(a+w):.0f}Z")
    return "".join(o)


# one building per week, one lit window per active day
def city(cal,x0,base,w,hmax):
    wk=cal["weeks"]; st=w/len(wk); tot=[sum(x["contributionCount"] for x in k["contributionDays"]) for k in wk]
    top=max(tot) or 1; bi=tot.index(max(tot)); o=[]; mon=[]; lm=None
    for i,k in enumerate(wk):
        x=x0+i*st; bw=st-1.6; act=sum(1 for q in k["contributionDays"] if q["contributionCount"])
        need=math.ceil(act/2)*7+7; h=max(need,hmax*(tot[i]/top)**.5) if act else 3+i*7%4
        o.append(f'<g class="a grow" style="--d:{4.1 if i==bi else 2.8+i*.018:.2f}s">')
        f=COR if i==bi else INK; y=base-h
        o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{f}"/>')
        if act and i%3==1 and h>40: o.append(f'<path d="M{x+bw/2:.1f},{y:.1f}v-{7+i%5}" stroke="{f}" stroke-width="1.5"/>')
        if act and i%4==2: o.append(f'<rect x="{x+3:.1f}" y="{y-4:.1f}" width="{bw-7:.1f}" height="4" fill="{f}"/>')
        for n in range(act): o.append(f'<rect{" class=\'tw\' style=\'--d:%.1fs\'"%(6+i*1.7%11) if n==1 and i%5==0 else ""} x="{x+2.8+(n%2)*5.2:.1f}" y="{y+5+(n//2)*7:.1f}" width="3.2" height="4" fill="{PAP}"/>')
        o.append("</g>")
        m=k["contributionDays"][0]["date"][5:7]
        if m!=lm and i and i<len(wk)-1:
            mon.append(T(f"{x:.1f}",base+17,12,"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(m)-1],"b"))
        lm=m
    tx=x0+(len(wk)-.5)*st-.8
    return "".join(o),"".join(mon),(x0+(bi+.5)*st,base-hmax),tx,tot[bi]


def caption(x,y,w,t,d):  # narration box
    return f'<g class="m cap" style="--d:{d}s"><path d="M{x},{y}h{w}l-9,54h-{w-9}z" fill="{PAP}" stroke="{INK}" stroke-width="3"/>{T(x+20,y+36,26,t,"b")}</g>'


swarm=lambda bs: "".join(f'<use href="#iu" transform="translate({x} {y}) scale({k})"/>' for x,y,k in bs)

def plain(h,n=26):  # open ground with its horizon at h
    return f'<path d="M-80,{h}H940V960H-80z" fill="{INK}"/><path d="M-80,{h}H940" stroke="{PAP}" stroke-width="3"/><path d="{"".join(f"M{430+(k-n/2+.5)*46:.0f},{h+14+(k*7%5)*9}L{430+(k-n/2+.5)*250:.0f},960" for k in range(n))}" stroke="{PAP}" stroke-width="1.5" opacity=".4"/>'
far=lambda h,xs: [(x,h-95,.17) for x in xs]              # small bugs standing on the horizon


foes=lambda: swarm(far(370,(-60,80,330,450,580,710))+[(330,212,.72)])

# one cut per bug: a point it passes through, its angle, when it lands
CUTS=[(430,455,-16,.42),(470,330,27,.97),(300,500,-61,1.37),(640,430,66,1.64),(430,650,7,1.95),(430,215,-8,2.14),(450,440,-37,2.6)]
# how he makes each cut: where his feet are, scale (negative x faces left), then (drawing in slash/, when it appears), and when he is gone
SHOTS=[(295,690,1.25,[(1,.12),(2,.42),(3,.55)],.72),(570,690,-1.15,[(4,.72),(5,.9),(6,.97)],1.15),(330,720,1.2,[(7,1.15),(8,1.3),(9,1.37)],1.5),
       (440,690,1.25,[(10,1.5),(11,1.57),(12,1.64)],1.8),(330,700,1.25,[(13,1.8),(14,1.95)],2.05),(560,700,-1.15,[(8,2.05),(9,2.14)],2.25),(330,730,1.5,[(15,2.25),(16,2.6)],3.0)]
fig=lambda i,x,y,k: f'<use href="#f{i}" transform="translate({x} {y}) scale({k}) translate(-434 -684)"/>'      # x, y: the ground under his hips


# what the shards remember: image, scale, the spot to centre on, backdrop
OLD=[("it",.62,480,330,INK),("ic",.62,300,190,INK),("id",.62,500,230,INK),("iy",.62,800,330,COR),("iv",.72,210,230,PAP),("ia",.6,800,330,PAP),("im",.62,290,210,INK),("ih",1.05,150,200,COR)]


def shards():  # the frame, split along every cut
    ps=[[(-30,-30),(890,-30),(890,926),(-30,926)]]
    for cx,cy,g,_ in CUTS:
        nx,ny=-math.sin(math.radians(g)),math.cos(math.radians(g)); side=lambda p: (p[0]-cx)*nx+(p[1]-cy)*ny; new=[]
        for p in ps:
            for k in (1,-1):
                q=[]
                for u,v in zip(p,p[1:]+p[:1]):
                    a,b=side(u)*k,side(v)*k
                    if a>=0: q.append(u)
                    if a*b<0: q.append((u[0]+(v[0]-u[0])*a/(a-b),u[1]+(v[1]-u[1])*a/(a-b)))
                if len(q)>2: new.append(q)
        ps=new
    area=lambda p: abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
    return sorted(((area(p),p) for p in ps),key=lambda z:-z[0])


def cut():
    """Seven cuts, each with its own swing, a silence, the click of the sheath, then the frame falls apart into pieces of his old life."""
    def moves(x,y,k,fs,end):                     # one drawing after another; the last one lingers a moment as an afterimage
        o=""
        for (i,t),nx in zip(fs,[t for _,t in fs[1:]]+[end]): o=f'<g class="ghost" style="--d:{nx}s">{fig(i,x,y,k)}</g>'+o+f'<g class="fr" style="--d:{t}s;--n:{nx-t:.2f}s">{fig(i,x,y,k)}</g>'
        return o
    acts="".join(f'<g transform="translate({x} 0) scale({1 if k>0 else -1} 1)"><g class="drift" style="--d:{fs[0][1]}s;--n:{end-fs[0][1]:.2f}s">{moves(0,y,abs(k),fs,end)}</g></g>' for x,y,k,fs,end in SHOTS)
    lines=quakes=ends=""
    for i,(x,y,g,t) in enumerate(CUTS):
        f=COR if i==6 else PAP; h=34 if i==6 else 20
        lines+=f'<g transform="translate({x} {y}) rotate({g})"><g class="lens" style="--d:{t}s;transform-origin:{-760 if i%2 else 760}px 0"><path d="M-760,0Q0,{-h} 760,0Q0,{h} -760,0z" fill="{f}" stroke="{INK}" stroke-width="3"/></g></g>'
        quakes+=f'<g class="quake" style="--d:{t}s;--n:.16s">'; ends+="</g>"
    old=bits=""
    for i,(ar,p) in enumerate(shards()):
        cx,cy=(sum(q[k] for q in p)/len(p) for k in (0,1)); L=math.hypot(cx-430,cy-430) or 1; far_=760+300*(i%3)/2
        d="M"+"L".join(f"{a:.1f},{b:.1f}" for a,b in p)+"z"; old+=f'<clipPath id="s{i}"><path d="{d}"/></clipPath>'; m=""
        if ar>9000:
            h,k,fx,fy,bg=OLD[i%len(OLD)]
            eyes="".join(f'<path transform="translate({ex} 177) scale({sx} 1)" d="M-27,3Q-3,-25 25,-5Q8,23 -27,3z" fill="{COR}" stroke="{INK}" stroke-width="6"/><ellipse cx="{ex}" cy="177" rx="4.5" ry="11" fill="{INK}"/>' for ex,sx in ((211,-1),(347,1))) if h=="ic" else ""
            m=f'<g class="mem" style="--d:{4.15+i*7%10*.045:.2f}s"><path d="{d}" fill="{bg}"/><g transform="translate({cx-fx*k:.0f} {cy-fy*k:.0f}) scale({k})"><use href="#{h}"/>{eyes}</g></g>'
        bits+=(f'<g class="shard" style="--x:{(cx-430)/L*far_:.0f}px;--y:{(cy-430)/L*far_:.0f}px;--r:{(-1)**i*(30+i*13%50)}deg;transform-origin:{cx:.0f}px {cy:.0f}px">'
               f'<g clip-path="url(#s{i})"><use href="#cu"/>{m}</g><path d="{d}" fill="none" stroke="{COR if i%2 else INK}" stroke-width="5" stroke-linejoin="round"/></g>')
    word=lambda x,y,z,t,d,n,f,k: f'<text class="d zan" style="--d:{d}s;--n:{n}s" x="{x}" y="{y}" font-size="{z}" fill="{f}" stroke="{k}" stroke-width="14" paint-order="stroke" text-anchor="middle">{t}</text>'
    return (f'<defs>{old}<g id="cu"><path d="M-80,-80H940V960H-80z" fill="{INK}"/>{plain(370)}{foes()}</g></defs><g class="cv">{bits}'
            f'<g class="now" style="--n:3.95s">{quakes}<use href="#cu"/>{ends}<path class="dim" style="--d:2.95s" d="M0,0H860V896H0z" fill="{INK}" fill-opacity=".72"/>{lines}{acts}{word(600,250,130,"ザンッ",2.6,.6,COR,INK)}</g>'
            f'<g class="hush" style="--d:3.05s">{moves(430,740,1.15,[(17,3.05),(18,3.42),(19,3.68),(20,3.84),(0,4.93)],6)}</g><rect class="blink" width="860" height="896" fill="{PAP}"/><rect class="blink" style="--d:3.95s;--n:.16s" width="860" height="896" fill="{PAP}"/>{word(650,420,72,"カチン",3.84,.8,PAP,INK)}</g>')


def film():
    """The story before the page. Hidden unless animating. The drawings come from tools/ink_scenes.py."""
    R=random.Random(4)
    # rain in three depths (fine and slow far away, long and fast near the lens). Each sheet repeats every h px so it can loop
    def sheet(i,n,lo,hi,w,h,v,o=1,edge=""):
        d="".join(f"M{x},{y}l{-l/4-w:.1f},{l}h{2*w}z" for x,y,l in ((R.randint(-20,1150+h//4),R.randint(-h,0),R.randint(lo,hi)) for _ in range(n)))
        rows=range(-1,(690+hi)//h+2)
        return f'<path id="{i}" d="{d}" fill="{PAP}"{edge}/>', f'<g class="rain" style="--h:{h}px;--v:{v}s" opacity="{o}">'+"".join(f'<use href="#{i}" x="{-k*h/4+30:g}" y="{k*h}"/>' for k in rows)+"</g>"
    (d1,mist),(d2,mid),(d3,near)=sheet("r1",130,18,40,.6,240,.62,.7),sheet("r2",85,60,120,1.1,480,.5),sheet("r3",44,170,300,2.4,960,.42,1,f' stroke="{INK}" stroke-width="2"')
    gust=lambda x: f'<g class="gust">{x}</g>'
    back,rain=gust(mist),gust(mid+near)
    # where drops land: a crown, a bigger crown, a ripple, drawn one after another and out of step with the neighbours
    def splash(pts):
        P=("M0,-1v-9M-6,0q6,3 12,0","M-8,-1q-1,-6 -6,-9M8,-1q1,-6 6,-9M-18,-14v.1M17,-15v.1M1,-17v.1M-10,0q10,-4 20,0M-10,0q10,4 20,0","M-17,0q17,-7 34,0M-17,0q17,7 34,0M-7,0q7,3 14,0"); o=""
        for g in range(4):
            for j,d in enumerate(P):
                o+=f'<g class="pip" style="animation-delay:{(j*.1-g*.15)-.6:.2f}s">'+"".join(f'<path transform="translate({x:.0f} {y:.0f}) scale({k:.2f})" d="{d}"/>' for x,y,k in pts[g::4])+"</g>"
        return f'<g fill="none" stroke="{PAP}" stroke-width="2" stroke-linecap="round">{o}</g>'
    wet=[(R.uniform(470-(y-400)*2,470+(y-400)*2),y,(y-380)/240) for y in (R.uniform(440,688) for _ in range(44))]
    street=splash([(x,y,k) for x,y,k in [(R.randint(0,860),y,(y-540)/130) for y in (R.uniform(622,688) for _ in range(46))] if y<680-(x-560)*.433])+splash([(R.randint(78,292),R.randint(282,286),.55) for _ in range(12)]+[(R.randint(300,860),439,.6) for _ in range(20)])
    # the truck shot: the rain slows down until the drops hang in the air
    beads="".join(f'<path transform="translate({R.randint(0,860)} {R.randint(150,680)}) rotate(14) scale({k:.2f})" d="M0,-46C1,-16 4,-6 4,0A4,4 0 0 1 -4,0C-4,-6 -1,-16 0,-46z"/>' for k in sorted(R.choice((.3,.4,.5,.7,1,1.6)) for _ in range(110)))
    beads=f'<g fill="{PAP}" stroke="{INK}" stroke-width="2">{beads}</g>'
    slow=lambda d: f'<g class="m away" style="--d:{d+.25}s;--n:.45s">{rain}</g><g class="m hang" style="--d:{d+.2}s;--n:1.5s">{beads}</g>'
    bolt=f'<g class="m bolt" style="--d:.3s;--n:.75s"><path d="M0,0H860V896H0z" fill="{PAP}" opacity=".2"/><g fill="none" stroke="{PAP}" stroke-linejoin="bevel"><path stroke-width="5" d="M764,118L771,140L757,156L762,177L744,194"/><path stroke-width="3.4" d="M744,194L749,214L731,229L736,247L722,262L725,300"/><path stroke-width="2" d="M757,156L779,171L783,188L803,199L806,219L826,231L824,247M744,194L722,203L716,219L697,225L692,241L676,247M803,199L824,203L834,214M731,229L748,243L747,258"/></g></g>'
    # the one coral window: corners come from tools/ink_scenes.py city, widened by one pane
    window=f'<path d="M833,374.5L882,375.5V401.5L834,399.5z" fill="{COR}"/><use href="#iw" transform="translate(833.5 374.5) scale(.1032)"/><path d="M833,374.5L882,375.5V401.5L834,399.5z" fill="none" stroke="{INK}" stroke-width="1.5"/>'
    cloud=lambda x,y,k: f'<path transform="translate({x} {y}) scale({k})" d="M0,0q20,-7 60,-5q14,-17 44,-10q22,-20 50,-1q38,-5 52,11q40,-2 66,6q-70,7 -136,5q-80,4 -136,-6z" fill="{PAP}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
    lamp=f'<path d="{speed(-216,102,72,150,30,3)}{speed(216,102,72,150,30,5)}" fill="{PAP}"/><path d="{"".join(f"M{x-w},{y}q{w},-{h} {2*w},0q-{w},{h} -{2*w},0z" for x in (-216,216) for y,w,h in ((424,96,12),(456,70,11),(488,84,11),(522,52,10),(556,62,9),(592,34,8),(630,40,7)))}" fill="{PAP}"/>'
    def truck(cls,d,n): return f'<g transform="translate(470 400)"><g class="m {cls}" style="--d:{d}s;--n:{n}s"><use href="#it" x="-480" y="-470"/>{lamp}</g></g>'
    def cat(x,y,k,eye,anim=""):                      # eyes are drawn on top so they can open and change colour
        e="".join(f'<g transform="translate({ex} 177)"><path d="M-27,3Q-3,-25 25,-5Q8,23 -27,3z" transform="scale({sx} 1)" fill="{eye}" stroke="{INK}" stroke-width="6"/><ellipse rx="4.5" ry="11" fill="{INK}"/></g>' for ex,sx in ((211,-1),(347,1)))
        return f'<g transform="translate({x} {y}) scale({k})"><g{anim}><use href="#ic"/><path d="M272,219h22l-11,13z" fill="{PAP}" stroke="{INK}" stroke-width="4"/></g><g class="{"m open" if anim else ""}" style="--d:8.5s;--n:.7s;transform-origin:279px 177px">{e}</g></g>'
    bars=f'<path d="M0,0H860V130H0zM0,690H860V896H0z" fill="{INK}"/>'
    bg=f'<rect width="860" height="896" fill="{INK}"/>'
    road=f'<path d="M470,400L-400,760H1340z" fill="url(#h3)"/><path d="M470,400L-400,760M470,400L1340,760" stroke="{PAP}" stroke-width="3"/><path d="{speed(470,400,150,800,64,9)}" fill="{PAP}"/>'
    moment=lambda w,t,d,n: f'<g class="sc" style="--d:{d}s;--n:{n}s">{caption(44,104,w,t,d)}</g>'
    def stroll(a,b,d,n,flip="",who="ik"): return f'<g class="m go" style="--a:{a}px;--b:{b}px;--d:{d}s;--n:{n}s"><g transform="translate(0 302) {flip}scale(.79)"><g clip-path="url(#cw)"><use class="walk" href="#{who}"/></g></g></g>'
    walkway=f'<path d="M0,606H860V700H0z" fill="{PAP}" stroke="{INK}" stroke-width="4"/><path d="M0,668H860V700H0z" fill="url(#h1)"/><path d="M0,506H860V518H0zM0,560H860V566H0z{"".join(f"M{x},506h9v100h-9z" for x in range(30,860,133))}" fill="{PAP}" stroke="{INK}" stroke-width="3"/>'
    town=lambda i: f'<g transform="translate(0 130) scale(.6667)"><use href="#{i}"/></g>'
    room=lambda x="": f'<path d="M40,150H330V470H40z" fill="url(#h3)" stroke="{PAP}" stroke-width="3"/><circle cx="150" cy="250" r="52" fill="{PAP}"/>{x}<path d="M185,150V470M40,310H330" stroke="{INK}" stroke-width="12"/><path d="M179,150V304H40M191,150V304H330M179,470V316H40M191,470V316H330" stroke="{PAP}" stroke-width="2" fill="none"/>'
    hand=lambda a,b,w,l: f'<path class="m turn" style="--a:{a}deg;--b:{b}deg;--d:4.7s;--n:2.1s" d="M0,8V-{l}" stroke="{INK}" stroke-width="{w}"/>'
    clock=f'<g transform="translate(740 232)"><circle r="58" fill="{PAP}"/><circle r="50" fill="none" stroke="{INK}" stroke-width="3"/><path d="M0,-46V-37M46,0H37M0,46V37M-46,0H-37" stroke="{INK}" stroke-width="5"/>{hand(210,450,8,24)}{hand(0,2880,5,36)}<circle r="5" fill="{COR}"/></g>'
    bug=lambda t,d,n,f=INK: f'<g class="sc" style="--d:{d}s;--n:{n}s">{T(436,340,44,t,"b",f)}</g>'
    pose=lambda k,x,flip,d,n: f'<g class="sc" style="--d:{d}s;--n:{n}s"><g transform="translate({x} 302) scale({flip*.79} .79)"><g clip-path="url(#cw)"><use href="#is" x="{-300*k}"/></g></g></g>'
    wall=f'<path d="M0,440H860V610H0z" fill="{INK}" stroke="{PAP}" stroke-width="3"/><path d="M0,452H860M0,505H860M0,558H860{"".join(f"M{x+(j%2)*70},{452+j*53}v53" for j in range(3) for x in range(10,860,140))}" stroke="{PAP}" stroke-width="1.5" fill="none"/><path d="M0,452H860V505H0z" fill="url(#h3)" opacity=".5"/>'
    ground=f'<path d="M0,610H860V700H0z" fill="{INK}"/><path d="M0,610H860V700H0z" fill="url(#h3)"/><path d="M0,610H860" stroke="{PAP}" stroke-width="4"/>'
    snack=f'''<g class="sc" style="--d:0s;--n:4.3s">{bg}{back}{town("iy")}{wall}{ground}{street}<path d="M128,642L290,618L440,664L210,690z" fill="{COR}"/><path d="M176,648q60,-9 130,-3q-60,9 -130,3zM250,664q50,-8 112,-3q-50,9 -112,3zM196,676q40,-6 84,-2q-40,7 -84,2zM318,640q24,-5 52,-2q-24,6 -52,2z" fill="{INK}"/><use href="#iv" transform="translate(60 268) scale(.59)"/>
<g class="sc" style="--d:0s;--n:1.4s">{stroll(760,452,0,1.4,"scale(-1 1) ","is")}</g>{pose(4,452,-1,1.4,1.2)}<g class="sc" style="--d:1.95s;--n:.65s">{T(200,532,40,"clunk","b",PAP,"middle",f'stroke="{INK}" stroke-width="8" paint-order="stroke"')}</g>{pose(5,214,1,2.6,1.7)}
<g class="m fade" style="--d:3.3s;--n:.6s"><path d="M860,560V690H560z" fill="{PAP}"/></g>{cat(660,572,.14,PAP,' class="m fade" style="--d:2.5s;--n:.3s"')}{rain}{bars}{moment(328,"Vending machine. Perfect.",.3,2.2)}{moment(270,"Wait. Is that a cat?",2.8,1.5)}</g>'''
    # the goddess hands out cheats, the seven bugs turn up, and the scene freezes for the slash (cut() draws what gets sliced)
    aura="".join(f"M{x},{y+k*896}l{w},-{l}l{w},{l}z" for x,y,w,l in ((R.randint(0,860),R.randint(0,896),R.choice((1,1.5,2.5)),R.randint(90,260)) for _ in range(38)) for k in(0,1))
    def cheat(x,y,t,sub,d,f=PAP): return f'<g class="m cap" style="--x:{-260 if x<400 else 260}px;--d:{d}s"><path d="M{x+14},{y}h286l-14,92h-286z" fill="{f}" stroke="{INK}" stroke-width="5"/>{T(x+30,y+42,26,t,"d")}{T(x+25,y+72,20,sub)}</g>'
    stare="".join(f'<g transform="translate({x} 226) scale({k} 1.5)"><path d="M-27,3Q-3,-25 25,-5Q8,23 -27,3z" fill="{COR}"/><ellipse rx="3" ry="11" fill="{INK}"/></g>' for x,k in((330,-2),(530,2)))
    cheats=f'''<g class="sc" style="--d:0s;--n:3.2s">{bg}<path class="rise" d="{aura}" fill="{PAP}"/><g class="m open" style="--d:0s;--n:.5s;transform-origin:430px 226px">{stare}</g><use href="#im" transform="translate(262 330) scale(.6)"/>
{cheat(24,340,"Agent army","Works while you sleep.",.55)}{cheat(536,410,"Endless context","Never loses the plot.",1.0)}{cheat(24,520,"Edge AI","Big brain, tiny chip.",1.45)}{cheat(536,590,"One-hit kill","Works on any bug.",1.9,COR)}{caption(44,60,368,"Good taste. Have some cheats.",.1)}</g>'''
    standoff=f'''<g class="sc" style="--d:3.2s;--n:2.2s">{bg}{plain(370)}<g class="m sway" style="--d:3.2s;--n:2.2s">{foes()}</g><g class="sc" style="--d:3.2s;--n:1.8s">{fig(0,213,646,.94)}</g><g class="sc" style="--d:5s;--n:.4s">{fig(1,213,646,.94)}</g>{bars}{moment(352,"The seven bugs followed him.",3.3,1.15)}{moment(318,"Seven bugs. One breath.",4.45,.95)}</g>'''
    # his day: to work, home at sunset, through the door, then one bug fix that lasts until 3 AM
    return f'''<g class="sc" style="--d:0s;--n:1.7s"><rect width="860" height="896" fill="{PAP}"/><circle cx="300" cy="212" r="56" fill="{PAP}" stroke="{INK}" stroke-width="4"/><g class="m far" style="--d:0s;--n:1.7s">{cloud(70,250,.8)}{cloud(640,200,.9)}{cloud(330,300,.6)}</g>{town("ia")}{walkway}{stroll(20,600,0,1.7)}{bars}{caption(44,104,268,"9 AM. Off to work.",.15)}</g>
<g class="sc" style="--d:1.7s;--n:1.7s"><rect width="860" height="896" fill="{COR}"/><circle class="m sun" style="--d:1.7s;--n:1.7s" cx="300" cy="240" r="84" fill="{PAP}"/>{town("iy")}{walkway}{stroll(800,250,1.7,1.7,"scale(-1 1) ")}{bars}{caption(44,104,292,"7 PM. Heading home.",1.85)}</g>
<g class="sc" style="--d:3.4s;--n:1.3s">{bg}<path d="M0,606H860" stroke="{PAP}" stroke-width="3"/><g class="m wipe" style="--d:3.45s;--n:.5s"><path d="M330,196H566V606H330z" fill="{COR}"/><path d="M330,606H566L700,690H150z" fill="{COR}"/><path d="M430,606h30l24,84h-104z" fill="{INK}"/></g><path d="M318,606V184H578V606" fill="none" stroke="{PAP}" stroke-width="5"/><path d="M578,184L690,150V652L578,606z" fill="url(#h3)" stroke="{PAP}" stroke-width="3"/><circle cx="672" cy="408" r="8" fill="{PAP}"/><g class="m fade" style="--d:3.45s;--n:.4s"><use href="#ih" transform="translate(317 238) scale(.8)"/></g>{bars}{caption(44,104,212,"Home. Finally.",3.55)}</g>
<g class="sc" style="--d:4.7s;--n:2.2s">{bg}{room()}{clock}<use href="#id" transform="translate(0 130) scale(.7963)"/>{bug("1 bug",4.7,.75)}{bug("3 bugs",5.45,.65)}{bug("7 bugs",6.1,.8,COR)}{bars}{moment(258,"One quick bug fix.",4.8,1.05)}{moment(312,"Fixed one. Found seven.",5.85,1.05)}</g>
<g style="--o:6.9s"><g class="sc" style="--d:0s;--n:2.3s"><defs>{d1}{d2}{d3}<clipPath id="glass"><path d="M40,150H330V470H40z"/></clipPath></defs>{bg}<g class="m zoom" style="--d:0s;--n:2.3s"><g class="m moon" style="--d:0s;--n:1.2s"><circle cx="372" cy="262" r="92" fill="{PAP}"/><path d="M250,236q70,-9 128,0t120,-3q-60,14 -120,10t-128,-7zM232,292q60,-8 110,1t150,-2q-70,15 -150,11t-110,-10z" fill="{INK}"/></g>{bolt}{back}<g transform="translate(0 130) scale(.6667)"><use href="#iy"/>{window}</g></g>{rain}{bars}{caption(44,104,318,"3 AM. One last commit.",.2)}</g>
<g class="sc" style="--d:2.3s;--n:1.8s">{bg}{room(f'<g clip-path="url(#glass)">{mist}{mid}</g>')}
<g class="m push" style="--d:2.3s;--n:1.8s"><use href="#id" transform="translate(0 130) scale(.7963)"/>{T(436,322,30,"git push","b")}<path d="M436,340h140v14h-140z" fill="none" stroke="{INK}" stroke-width="3"/><path class="m wipe" style="--d:2.5s;--n:.8s" d="M436,340h140v14h-140z" fill="{COR}"/></g>{bars}{caption(44,104,338,"Pushed. Time for a snack.",2.6)}</g>
<g style="--o:11s">{snack}</g><g style="--o:11.2s"><g class="sc" style="--d:4.1s;--n:1.6s">{bg}{road}{back}{splash(wet)}{truck("near",4.1,1.6)}{cat(150,330,.5,PAP)}{rain}{bars}{caption(44,104,236,"A cat in the road.",4.25)}</g>
<g class="sc" style="--d:5.7s;--n:1.7s">{bg}{road}{back}<g class="m away" style="--d:5.95s;--n:.45s">{splash(wet)}</g>{truck("truck",5.7,1.7)}{cat(470,560,.2,PAP)}<g class="m step" style="--d:5.7s;--n:.45s"><use href="#im" transform="translate(180 236) scale(.56)"/><g class="m away" style="--d:5.95s;--n:.45s">{splash([(320,243,.7),(300,250,.6),(345,252,.6),(262,322,.8),(245,345,.7),(385,318,.7),(420,345,.7),(372,300,.6)])}</g></g>{slow(5.7)}{bars}{caption(44,104,420,"And a truck that wasn't stopping.",5.95)}</g>
<g class="sc" style="--d:7.4s;--n:.85s"><rect width="860" height="896" fill="{PAP}"/><g transform="translate(430 400)"><path class="m lines" style="--d:7.4s;--n:.6s" d="{speed(0,0,250,900,130,11)}" fill="{INK}"/>
<g class="m hit" style="--d:7.4s;--n:.85s"><text class="d" y="72" font-size="210" text-anchor="middle" fill="{COR}" stroke="{INK}" stroke-width="16" stroke-linejoin="round" paint-order="stroke" transform="rotate(-9)">ドンッ</text></g></g></g>
<g class="sc" style="--d:8.25s;--n:3.35s">{bg}<g class="m fade" style="--d:9.1s;--n:.8s"><path d="{speed(430,330,300,900,90,21)}" fill="{PAP}"/></g>
{cat(174,96,.84,COR,' class="m fade" style="--d:9.1s;--n:.8s"')}<use href="#im" transform="translate(96 568) scale(.21)"/><path d="M0,756H860" stroke="{PAP}" stroke-width="2"/>
{caption(44,60,300,"The cat was a goddess.",9.3)}{caption(420,786,372,"You saved me. Pick any power.",10.1)}</g>
<g class="sc" style="--d:11.6s;--n:2.3s">{bg}<g clip-path="url(#ce)"><rect y="270" width="860" height="290" fill="{PAP}"/><g class="m look" style="--d:11.6s;--n:2.3s;transform-origin:430px 415px"><use href="#me" transform="translate(-562 -373) scale(4) translate(-6 -8)"/></g></g>
<rect class="m lidu" style="--d:11.7s;--n:1.7s" y="264" width="860" height="151" fill="{INK}"/><rect class="m lidd" style="--d:11.7s;--n:1.7s" y="415" width="860" height="151" fill="{INK}"/>
{caption(44,180,186,"Easy choice.",11.8)}{caption(644,590,172,"AI agents.",12.6)}</g></g></g><g style="--o:25.1s">{cheats}{standoff}</g>'''


P1="16,46 566,46 508,452 16,452"; P2="580,46 844,46 844,232 553.4,232"; P3="551.4,246 844,246 844,452 522,452"
P4="16,466 844,466 844,728 16,728"; P5="16,742 494,742 474,880 16,880"; P6="508,742 844,742 844,880 488,880"
pan=lambda p,f=PAP:f'<polygon points="{p}" fill="{f}" stroke="{INK}" stroke-width="3.5"/>'


def build(cal, s, lv, into, span, rk, job, njob, vitals, best):
    """s: raw numbers (commits, loc, repos, contrib). rk/job: tier entries. njob: next job or None."""
    hp,hm,mp,mm=vitals
    base=700
    C,MO,(px,py),tx,bw=city(cal,36,base,788,132)
    rows=[("Commits",f'{s["commits"]:,}'),("Lines of code",f'{s["loc"]:,}'),("Own repos",s["repos"]),("Repos contributed to",s["contrib"])]
    img=b64("portrait_ink.png")
    cx=min(max(px-100,480),640); k=px-cx            # caption points at the best week while that is on the right
    tail=f'h-60l{k-105:.0f},{py-534:.0f}l-{k-81:.0f},-{py-534:.0f}h-85' if k>=60 else "h-169"
    callout=(f'<g class="a pop" style="--d:4.4s;transform-origin:{px:.0f}px {py:.0f}px"><path d="M{cx},480h176l-7,50{tail}z" fill="{PAP}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
             f'{T(cx+12,502,17,f"Best week: {bw}","b")}{T(cx+12,521,15,f"Longest streak: {best} days")}</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 896" width="860" height="896" role="img" aria-label="Syed Basit, AI Engineer. Level {lv}, rank {rk[1]}, {job[1]}.">
<style>{css()}{MOTION} text{{font-family:Bar,'Arial Narrow',sans-serif;font-weight:600}} .d{{font-family:Dela,Impact,sans-serif;font-weight:400}} .b{{font-weight:800}} .n{{font-variant-numeric:tabular-nums}}</style>
<defs>
<pattern id="h1" width="90" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-32)"><path d="M0,1.6L78,.6V2.6ZM40,4.6L90,3.9V5.1ZM0,3.9L30,4.6L0,5.1Z" fill="{INK}"/></pattern>
<pattern id="h2" width="70" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(24)"><path d="M0,2L60,1V3ZM30,5.5L70,4.9V6.1Z" fill="{INK}"/></pattern>
<linearGradient id="fg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff"/><stop offset=".75" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="fm"><rect x="0" y="466" width="860" height="262" fill="url(#fg)"/></mask>
<clipPath id="c1"><polygon points="{P1}"/></clipPath><clipPath id="c4"><polygon points="{P4}"/></clipPath>
<image id="me" href="data:image/png;base64,{img}" x="6" y="8" width="446" height="446"/>{"".join(f'<image id="{i}" href="data:image/png;base64,{b64(f"intro_{f}.png")}" width="{w}" height="{h}"/>' for i,f,w,h in (("im","man",560,900),("ic","cat",620,800),("it","truck",960,960),("id","desk",1080,704),("iy","city",1290,840),("ia","day",1290,840),("iw","window",470,260),("ik","walk",1200,480),("ih","home",300,480),("is","snack",1800,480),("iv","vend",420,640),("iu","bug",900,640)))}{"".join(f'<image id="f{i}" href="data:image/png;base64,{b64(f"slash/{i:02}.png")}" width="960" height="800"/>' for i in range(21))}
<clipPath id="cw"><rect width="300" height="480"/></clipPath><clipPath id="ce"><rect y="270" width="860" height="290"/></clipPath>
<pattern id="h3" width="90" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(-32)"><path d="M0,2L78,1.2V2.8ZM30,6.5L90,5.9V7.1Z" fill="{PAP}"/></pattern>
<clipPath id="cp"><path d="M18,0H620V200H544.5L508,450.5H18Z"/></clipPath>
</defs>
<rect width="860" height="896" fill="{PAP}"/>
<!-- main panel -->
{pan(P1)}<g clip-path="url(#c1)"><g class="a burst" style="--d:1.25s"><path class="spin" d="{speed(236,235,212,700,120)}" fill="{INK}"/></g></g>
<polygon points="{P1}" fill="none" stroke="{INK}" stroke-width="3.5"/>
<g clip-path="url(#cp)"><g class="a slam" style="--d:1.35s"><use href="#me"/></g></g>
<g class="a pop" style="--d:4.6s;transform-origin:384px 178px">
<path d="M390,66 h142 q14,0 12,14 l-9,66 q-2,14 -16,14 h-86 l-37,26 l9,-26 h-15 q-14,0 -14,-14 v-66 q0,-14 14,-14z" fill="{PAP}" stroke="{INK}" stroke-width="3"/>
{T(463,97,16,"I got reincarnated","b",INK,"middle")}{T(461,117,16,"as an engineer who","b",INK,"middle")}{T(459,137,16,"summons AI agents.","b",INK,"middle")}
</g>
<g class="a brush" style="--d:1.8s" stroke="{PAP}" stroke-width="10" stroke-linejoin="round" paint-order="stroke">{T(32,404,60,"SYED BASIT","d")}</g>
<g class="a brush" style="--d:2.05s"><polygon points="34,416 366,416 361,442 34,442" fill="{INK}"/>{T(44,435,17,"AI Engineer / Full-Stack Developer","b",PAP)}</g>
<g class="a snap" style="--d:2.1s">
{pan(P2,INK)}
{T(590,86,20,"LEVEL","b",PAP)}{T(576,176,84,lv,"d",PAP)}
{T(588,217,15,f"{into:,} / {span:,} XP","b n",PAP)}{bar(706,205,118,13,into/span,COR,PAP,2.9)}
<g class="a stamp" style="--d:2.75s"><g transform="translate(6 4) rotate(-9 772 118)"><rect x="722" y="68" width="100" height="100" fill="{COR}"/><rect x="728" y="74" width="88" height="88" fill="none" stroke="{INK}" stroke-width="2.5"/>
{T(772,136,{1:54,2:42,3:30}[len(rk[1])],rk[1],"d",INK,"middle")}{T(772,155,14 if len(rk[2])<8 else 11,rk[2].title()+" rank","b",INK,"middle")}</g></g></g>
<g class="a snap" style="--d:2.3s">
{pan(P3)}
{T(564,277,24,job[1],"d")}{T(562,296,14,f"Next job at level {njob[0]}: {njob[1]}" if njob else "Final job reached")}
{T(558,325,16,"HP","b")}{bar(584,312,150,14,hp/hm,INK,INK,3.0)}{T(828,325,15,f"{hp} / {hm}","b n",INK,"end")}
{T(555,349,16,"MP","b")}{bar(581,336,153,14,mp/mm,COR,INK,3.15)}{T(828,349,15,f"{mp} / {mm}","b n",INK,"end")}
{"".join(T(550-i*2.9,377+i*21,16,a)+T(828,377+i*21,18,b,"b n",INK,"end") for i,(a,b) in enumerate(rows))}
</g>
<g class="a snap" style="--d:2.5s">
{pan(P4)}<g clip-path="url(#c4)"><g mask="url(#fm)"><rect x="16" y="466" width="828" height="262" fill="url(#h1)"/><rect x="16" y="466" width="828" height="90" fill="url(#h2)"/></g><circle cx="452" cy="590" r="58" fill="{PAP}" stroke="{INK}" stroke-width="2.5"/></g>
{C}<path d="M16,{base}H844" stroke="{INK}" stroke-width="3"/>{MO}
<path d="M30,480h352l-9,66h-343z" fill="{PAP}" stroke="{INK}" stroke-width="3"/>
{T(42,511,25,f'{cal["totalContributions"]:,} quests cleared',"d")}{T(42,535,15,"GitHub contributions, one building per week")}
<g class="bob"><path d="M{tx:.1f},{base-20}l6,-9h-12z" fill="{COR}" stroke="{INK}" stroke-width="1.5"/>{T(832,base-34,14,"Now","b",INK,"end",f'stroke="{PAP}" stroke-width="5" paint-order="stroke"')}</g>
{callout}
<polygon points="{P4}" fill="none" stroke="{INK}" stroke-width="3.5"/>
</g>
<g class="a snap" style="--d:3.5s">
{pan(P5)}{T(34,776,21,"Active quests","d")}
{T(34,803,17,"LLM agents and fine-tuned models")}{T(34,825,17,"Edge AI on Jetson Nano and microcontrollers")}
{T(34,862,15,"Python, TypeScript, FastAPI, Next.js, Node.js, SQL, MongoDB","b")}
</g><g class="a snap" style="--d:3.65s">{pan(P6,INK)}{T(524,776,21,"Join my party","d",PAP)}
{T(521,806,17,"syedbasit@tekdexinc.com","b",PAP)}{T(518,830,17,"linkedin.com/in/syedbasitali","",PAP)}{T(515,854,17,"Discord: syedbasit","",PAP)}
</g>
<!-- cover: the last film frame, cut to pieces; they part to show the page. Invisible unless animating. -->
{cut()}
{film()}
</svg>'''
