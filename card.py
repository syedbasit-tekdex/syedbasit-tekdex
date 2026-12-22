"""The profile card: a manga page. build() turns raw stats into the finished SVG string."""
import base64, math, random

INK, PAP, COR = "#121316", "#f2f4f4", "#ff5a45"      # ink, paper, the one accent


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


def css():
    return "".join(f"@font-face{{font-family:{n};font-weight:{w};src:url(data:font/woff2;base64,{b64(f'fonts/{f}.woff2')}) format('woff2')}}"
                   for n, w, f in [("Dela", 400, "dela"), ("Bar", 600, "barlow-semibold"), ("Bar", 800, "barlow-extrabold")])


# Every element rests in its final state, so reduced motion shows the finished page.
# --t shifts the whole timeline (set it + pause to inspect a frame).
MOTION = """
.a,.cv *,.cv{animation-duration:.45s;animation-delay:calc(var(--d,0s) - var(--t,0s));animation-fill-mode:both;animation-timing-function:cubic-bezier(.16,1,.3,1)}
.snap{animation-name:snap}.slam{animation-name:slam;transform-origin:236px 300px}.burst{animation-name:burst;transform-origin:236px 235px}
.brush{animation-name:brush;animation-duration:.6s}.pop{animation-name:pop}.stamp{animation-name:stamp;animation-duration:.3s;animation-timing-function:cubic-bezier(.5,0,.9,.4);transform-origin:778px 122px}
.wipe{animation-name:wipe;animation-duration:.9s;transform-box:fill-box;transform-origin:0 50%}.grow{animation-name:grow;animation-duration:.6s;transform-box:fill-box;transform-origin:50% 100%}
.spin{transform-origin:236px 235px;animation:spin 160s linear infinite}
.bob{animation:bob 1.6s 5s ease-in-out infinite}.tw{animation:tw 9s calc(var(--d) - var(--t,0s)) steps(1) infinite}
.cv{opacity:0;animation-name:cover;animation-duration:1.7s;animation-timing-function:steps(1)}
.up{animation-name:up}.dn{animation-name:dn}.up,.dn{--d:.95s;animation-duration:.7s;animation-timing-function:cubic-bezier(.7,0,.84,0)}
.ln{stroke-dasharray:1;animation-name:ln;--d:.1s;animation-duration:.5s}.sl{animation-name:sl;--d:.65s;animation-duration:.4s}.zan{animation-name:zan;--d:.68s;animation-duration:.6s}
@keyframes cover{0%{opacity:1}100%{opacity:0}}
@keyframes up{to{transform:translate(70px,-640px)}}@keyframes dn{to{transform:translate(-70px,640px)}}
@keyframes ln{0%{stroke-dashoffset:1}99%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}
@keyframes sl{0%{opacity:0;transform:translateX(-860px)}30%{opacity:1;transform:none}100%{opacity:0}}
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
<clipPath id="cp"><path d="M18,0H620V200H544.5L508,450.5H18Z"/></clipPath>
</defs>
<rect width="860" height="896" fill="{PAP}"/>
<!-- main panel -->
{pan(P1)}<g clip-path="url(#c1)"><g class="a burst" style="--d:1.25s"><path class="spin" d="{speed(236,235,212,700,120)}" fill="{INK}"/></g></g>
<polygon points="{P1}" fill="none" stroke="{INK}" stroke-width="3.5"/>
<g clip-path="url(#cp)"><g class="a slam" style="--d:1.35s"><image href="data:image/png;base64,{img}" x="6" y="8" width="446" height="446"/></g></g>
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
<!-- cover: black page, coral line, slash, halves part. Invisible unless animating. -->
<g class="cv"><polygon class="up" points="-60,-60 920,-60 920,320 -60,576" fill="{INK}"/><polygon class="dn" points="-60,576 920,320 920,960 -60,960" fill="{INK}"/>
<path class="ln" d="M0,560 L860,336" stroke="{COR}" stroke-width="3" pathLength="1"/><path class="sl" d="M-20,565 L440,436 L880,331 L440,456Z" fill="{PAP}"/>
<text class="d zan" x="590" y="300" font-size="92" fill="{COR}" text-anchor="middle">ザンッ</text></g>
</svg>'''
