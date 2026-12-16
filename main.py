#!/usr/bin/env python3
"""Generate an animated "system status window" GitHub profile SVG with live stats.

Env vars (set by the GitHub Action):
  ACCESS_TOKEN  - a classic PAT with scopes: repo, read:user
  USER_NAME     - your GitHub login (github.repository_owner)
  UPTIME_SINCE  - optional YYYY-MM-DD; defaults to your account creation date
"""
import os, re, sys, json, time, datetime, base64, math
import requests
from dateutil.relativedelta import relativedelta

# ACCESS_TOKEN (PAT) first; the workflow's built-in token is the fallback when the PAT expires.
TOKENS = [t for t in (os.environ.get("ACCESS_TOKEN", "").strip(),
                      os.environ.get("FALLBACK_TOKEN", "").strip()) if t]
USERNAME     = os.environ.get("USER_NAME", "")
UPTIME_SINCE = os.environ.get("UPTIME_SINCE") or None

API        = "https://api.github.com/graphql"
HEADERS    = {"User-Agent": USERNAME or "profile-card"}
CACHE_FILE = "cache/loc.json"
TEMPLATE   = "template.svg"
ASCII_ART  = "ascii_art.txt"
OUTPUT     = "profile.svg"


def gql(query, variables=None, retries=6):
    if not TOKENS:
        raise SystemExit("No token: set the ACCESS_TOKEN secret (classic PAT, scopes repo + read:user).")
    HEADERS["Authorization"] = f"bearer {TOKENS[0]}"
    last = None
    for i in range(retries):
        r = requests.post(API, json={"query": query, "variables": variables or {}},
                          headers=HEADERS, timeout=30)
        if r.status_code == 200:
            data = r.json()
            if "errors" in data:
                blob = json.dumps(data["errors"]).lower()
                if any(t in blob for t in ("rate_limited", "rate limit", "timeout", "502", "503")):
                    last = data["errors"]; time.sleep(2 ** i); continue   # transient, retry
                raise RuntimeError(f"GraphQL error: {data['errors']}")
            return data["data"]
        # Bad credentials / permissions -> no point retrying
        if r.status_code == 401 and len(TOKENS) > 1:
            print("::warning::ACCESS_TOKEN rejected (expired?). Falling back to GITHUB_TOKEN; "
                  "private contributions won't count until you rotate the PAT.")
            TOKENS.pop(0)
            return gql(query, variables, retries)
        if r.status_code == 401 or (r.status_code == 403 and "rate limit" not in r.text.lower()):
            raise RuntimeError(
                f"Auth failed (HTTP {r.status_code}). The ACCESS_TOKEN GitHub received is "
                f"missing, expired, or lacks the 'repo' + 'read:user' scopes.\n{r.text[:200]}"
            )
        last = f"HTTP {r.status_code}: {r.text[:200]}"     # transient (5xx / secondary limit)
        time.sleep(2 ** i)
    raise RuntimeError(f"GraphQL failed after {retries} tries: {last}")


def user_overview():
    q = """
    query($login:String!){
      user(login:$login){
        id
        createdAt
        followers { totalCount }
        contrib: repositoriesContributedTo(
          includeUserRepositories:false,
          contributionTypes:[COMMIT, PULL_REQUEST, REPOSITORY]
        ){ totalCount }
        contributionsCollection { contributionCalendar { totalContributions
          weeks { contributionDays { date weekday contributionCount contributionLevel } } } }
      }
    }"""
    return gql(q, {"login": USERNAME})["user"]


def owned_repos():
    q = """
    query($login:String!, $cursor:String){
      user(login:$login){
        repositories(first:100, after:$cursor, ownerAffiliations:OWNER, isFork:false,
                     orderBy:{field:PUSHED_AT, direction:DESC}){
          totalCount
          pageInfo { hasNextPage endCursor }
          nodes {
            nameWithOwner
            stargazerCount
            defaultBranchRef { name target { oid } }
          }
        }
      }
    }"""
    repos, cursor, total = [], None, 0
    while True:
        page = gql(q, {"login": USERNAME, "cursor": cursor})["user"]["repositories"]
        total = page["totalCount"]
        repos.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return total, repos


def total_commits(created_at):
    q = """
    query($login:String!, $from:DateTime!, $to:DateTime!){
      user(login:$login){
        contributionsCollection(from:$from, to:$to){
          totalCommitContributions
          restrictedContributionsCount
        }
      }
    }"""
    start = datetime.datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    now   = datetime.datetime.now(datetime.timezone.utc)
    total, cur = 0, start
    while cur < now:
        nxt = min(cur + relativedelta(years=1), now)
        c = gql(q, {"login": USERNAME, "from": cur.isoformat(), "to": nxt.isoformat()})
        cc = c["user"]["contributionsCollection"]
        total += cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
        cur = nxt
    return total


def repo_loc(owner, name, branch, author_id):
    q = """
    query($owner:String!, $name:String!, $branch:String!, $id:ID!, $cursor:String){
      repository(owner:$owner, name:$name){
        object(expression:$branch){
          ... on Commit {
            history(first:100, author:{id:$id}, after:$cursor){
              pageInfo { hasNextPage endCursor }
              nodes { additions deletions }
            }
          }
        }
      }
    }"""
    add = dele = 0
    cursor = None
    while True:
        obj = gql(q, {"owner": owner, "name": name, "branch": branch,
                      "id": author_id, "cursor": cursor})["repository"]["object"]
        if not obj:
            break
        hist = obj["history"]
        for n in hist["nodes"]:
            add  += n["additions"]
            dele += n["deletions"]
        if not hist["pageInfo"]["hasNextPage"]:
            break
        cursor = hist["pageInfo"]["endCursor"]
    return add, dele


def lines_of_code(repos, author_id):
    try:
        cache = json.load(open(CACHE_FILE))
    except (FileNotFoundError, json.JSONDecodeError):
        cache = {}
    add = dele = 0
    for repo in repos:
        ref = repo.get("defaultBranchRef")
        if not ref or not ref.get("target"):      # empty repo
            continue
        key, head = repo["nameWithOwner"], ref["target"]["oid"]
        cached = cache.get(key)
        if cached and cached.get("oid") == head:   # unchanged -> reuse
            a, d = cached["add"], cached["del"]
        else:
            owner, name = key.split("/", 1)
            a, d = repo_loc(owner, name, ref["name"], author_id)
            cache[key] = {"oid": head, "add": a, "del": d}
        add += a; dele += d
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    json.dump(cache, open(CACHE_FILE, "w"), indent=1)
    return add, dele


def fmt_uptime(created_at):
    start = datetime.date.fromisoformat((UPTIME_SINCE or created_at[:10]))
    rd = relativedelta(datetime.date.today(), start)
    parts = []
    if rd.years:  parts.append(f"{rd.years} year"  + ("s" if rd.years  != 1 else ""))
    if rd.months: parts.append(f"{rd.months} month"+ ("s" if rd.months != 1 else ""))
    parts.append(f"{rd.days} day" + ("s" if rd.days != 1 else ""))
    return ", ".join(parts)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def runs(line, cls_of):
    """Split a line into <tspan class=..> runs of equal shade class."""
    out, cur, buf = [], None, ""
    for ch in line:
        c = cls_of(ch)
        if c != cur and buf:
            out.append(f'<tspan class="{cur}">{esc(buf)}</tspan>' if cur else esc(buf))
            buf = ""
        cur = c; buf += ch
    if buf:
        out.append(f'<tspan class="{cur}">{esc(buf)}</tspan>' if cur else esc(buf))
    return "".join(out)


# density ramp -> 6 hologram shade classes (h1 dim .. h6 bright)
# density ramp (sparse -> dense); index bucket -> 6 hologram shade classes h1..h6
RAMP = " .'`^,:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
SHADE = {c: f"h{1 + min(5, int((i / len(RAMP)) ** 0.7 * 6))}" for i, c in enumerate(RAMP) if c != " "}


def photo_to_ascii(path, cols=76, rows=51, crop=(250, 40, 1210, 1188)):
    """One-off: python main.py --ascii portrait.webp  -> rewrites ascii_art.txt. render() calls it automatically.
    Blue-dominant background is masked out; subject gets equalized luminance + edge accents."""
    from PIL import Image, ImageOps, ImageFilter, ImageChops
    im = Image.open(path).convert("RGB").crop(crop)
    r, g, b = im.split()
    gray = ImageOps.grayscale(im)
    bg = ImageChops.subtract(b, r).point(lambda v: 255 if v > 18 else 0)          # blue sky/sea
    bg = ImageChops.multiply(bg, gray.point(lambda v: 255 if v > 70 else 0))      # but keep dark hair
    edges = gray.filter(ImageFilter.GaussianBlur(4)).filter(ImageFilter.FIND_EDGES)
    size = (cols, rows)
    local = ImageOps.autocontrast(gray.filter(ImageFilter.UnsharpMask(radius=40, percent=220, threshold=0)), cutoff=1)
    lum = local.filter(ImageFilter.UnsharpMask(radius=6, percent=120)).resize(size, Image.LANCZOS)
    edg = ImageOps.autocontrast(edges.resize(size, Image.BOX), cutoff=2)
    msk = bg.resize(size, Image.BOX)
    out = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            if msk.getpixel((x, y)) > 140:
                line += " "; continue
            d = 0.06 + 0.94 * (lum.getpixel((x, y)) / 255) ** 1.5 + 0.15 * edg.getpixel((x, y)) / 255
            line += RAMP[1 + min(len(RAMP) - 2, int(d * (len(RAMP) - 2)))]
        out.append(line.rstrip())
    open(ASCII_ART, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return "\n".join(out)


def portrait(x, y, lh):
    lines = open(ASCII_ART, encoding="utf-8").read().rstrip("\n").split("\n")
    return "".join(
        f'<tspan x="{x}" y="{y + i * lh}">{runs(ln, lambda c: SHADE.get(c)) or " "}</tspan>'
        for i, ln in enumerate(lines))


def crystal_frames(n=18, cols=31, rows=13, step=0.12):
    """Pre-render a rotating ASCII octahedron crystal with an orbiting ring.
    Octahedron + 24-point ring are both 90deg-periodic, so 18 frames over 90deg loop seamlessly."""
    ramp, S, tilt = ".:-=+*#%", 1.25, 0.34
    ch = 3.1 / rows; cw = ch * 0.6
    L = (-0.45, 0.65, 0.62); ln_ = math.sqrt(sum(a * a for a in L)); L = [a / ln_ for a in L]
    model = [(sx, sy / S, sz) for sx in (1, -1) for sy in (1, -1) for sz in (1, -1)]
    ct, st = math.cos(tilt), math.sin(tilt)

    def rot(p, th):                      # Ry(th) then Rx(tilt)
        x, y, z = p
        x, z = x * math.cos(th) + z * math.sin(th), -x * math.sin(th) + z * math.cos(th)
        return (x, y * ct - z * st, y * st + z * ct)

    frames = []
    for f in range(n):
        th = f * (math.pi / 2) / n
        N = [rot(m, th) for m in model]
        grid = [[(" ", None)] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                u, v = (c - cols / 2 + .5) * cw, -(r - rows / 2 + .5) * ch
                ups, lo, ok = [], -1e9, True
                for nx, ny, nz in N:
                    b = 1 - nx * u - ny * v
                    if nz > 1e-6:    ups.append((b / nz, (nx, ny, nz)))
                    elif nz < -1e-6: lo = max(lo, b / nz)
                    elif b < 0:      ok = False
                ups.sort(key=lambda t: t[0])
                if not ok or not ups or ups[0][0] < lo:
                    continue
                n_ = ups[0][1]; m = math.sqrt(sum(a * a for a in n_))
                shade = 0.12 + 0.88 * max(0, sum(a / m * l for a, l in zip(n_, L)))
                edge = len(ups) > 1 and ups[1][0] - ups[0][0] < 0.05
                k = len(ramp) - 1 if edge else min(len(ramp) - 2, int(shade * (len(ramp) - 1)))
                grid[r][c] = (ramp[k], "k3" if edge or k >= 6 else "k2" if k >= 3 else "k1")
        for i in range(24):              # orbit ring
            a = i * math.pi / 12 + th
            x, y, z = rot((1.8 * math.cos(a), 0, 1.8 * math.sin(a)), 0)
            c, r = int(round(x / cw + cols / 2 - .5)), int(round(-y / ch + rows / 2 - .5))
            if 0 <= c < cols and 0 <= r < rows:
                if z > 0:                 grid[r][c] = ("o", "ko")
                elif grid[r][c][0] == " ": grid[r][c] = (".", "k1")
        frames.append(grid)

    out = []
    for i, g in enumerate(frames):
        lines = "".join(
            f'<tspan x="0" dy="{0 if r == 0 else 1}em">'
            + runs("".join(ch_ for ch_, _ in row), lambda c, row=row, it=iter(row): next(it)[1])
            + "</tspan>" for r, row in enumerate(g))
        out.append(f'<text class="cf cf{i}" style="animation-delay:{i * step:.2f}s" '
                   f'xml:space="preserve">{lines}</text>')
    return "".join(out)


def level(xp):
    """Cumulative XP to reach level L is 50*L*(L-1). Returns (level, xp into level, xp span)."""
    lv = int((1 + math.sqrt(1 + xp / 12.5)) / 2)
    while 50 * (lv + 1) * lv <= xp: lv += 1          # float-rounding guard
    while 50 * lv * (lv - 1) > xp: lv -= 1
    base = 50 * lv * (lv - 1)
    return lv, xp - base, 100 * lv


# Adventurer guild ranks: (min level, letter, plate metal)
RANKS = [(0, "F", "COPPER"), (5, "E", "IRON"), (10, "D", "BRONZE"), (15, "C", "SILVER"), (25, "B", "GOLD"),
         (35, "A", "MITHRIL"), (50, "S", "ADAMANTITE"), (70, "SS", "ORICHALCUM"), (90, "SSS", "LEGEND")]
# Job advancement: (min level, job). LLM agents = summoned familiars.
JOBS = [(1, "Apprentice Summoner"), (10, "Summoner"), (20, "Golem Artificer"),
        (35, "Arcane Engineer"), (50, "Archsage of Code"),
        (70, "Grand Magus"), (90, "Overlord of Code")]


def tier(table, lv):
    """Current entry and the next one (or None) for a level-gated table."""
    i = max(i for i, t in enumerate(table) if lv >= t[0])
    return table[i], table[i + 1] if i + 1 < len(table) else None


def rank(lv):
    return tier(RANKS, lv)[0][1]


def rank_ladder(lv):
    cur = rank(lv)
    seen, out = True, []
    for _, letter, _ in RANKS:
        cls = "rk-now" if letter == cur else "rk-done" if seen else "rk-next"
        if letter == cur: seen = False
        out.append(f'<tspan class="{cls}" dx="9">{letter}</tspan>')
    return "".join(out)


def fonts_css():
    def face(fam, f, w):
        b64 = base64.b64encode(open(f"fonts/{f}", "rb").read()).decode()
        return f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:{w};}}"
    return (face("Chakra", "chakra-medium.woff2", 500) + face("Chakra", "chakra-bold.woff2", 700)
            + face("JBM", "jbmono.woff2", "100 800"))


SKILLS = [["Python", "TypeScript", "JavaScript", "FastAPI"], ["Next.js", "Node.js", "SQL", "MongoDB"]]


def chips(x0=410, y0=342, cw=6.6):
    """Mono font -> exact widths: 0.6em advance at 11px."""
    out = []
    for r, row in enumerate(SKILLS):
        x = x0
        for s in row:
            w = len(s) * cw + 18
            y = y0 + r * 28
            out.append(f'<g class="chip"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="20"/>'
                       f'<text x="{x + 9:.1f}" y="{y + 14}">{esc(s)}</text></g>')
            x += w + 8
    return "".join(out)


LVL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def streaks(counts):
    """counts: daily list oldest->newest. -> (current, best). Today at 0 doesn't break the combo yet."""
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    cur, tail = 0, counts[:-1] if counts and not counts[-1] else counts
    for c in reversed(tail):
        if not c:
            break
        cur += 1
    return cur, best


FACES = {  # level -> (top, front, side)
    0: ("#132833", "#0d1d27", "#0a1720"), 1: ("#2a6a82", "#1d4f63", "#153b4a"),
    2: ("#46a6c8", "#2f86a6", "#22637b"), 3: ("#8fdcf2", "#5cc3e0", "#3c93ad"),
    4: ("#eafbff", "#bff0fb", "#86c6d6"), "x": ("#ffc2b8", "#ff6a55", "#b8402f"),
}


def dungeon_log(cal, ox=186, oy=600, step=11, w=8, dep=3, row=7, skew=3.5, hmax=34):
    """Contribution calendar -> oblique 3D pillar field. Sunday row at back, height ~ sqrt(count).
    Top-5 days are coral crits; a quest marker bobs over today."""
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    top = max(counts, default=0) or 1
    crit = {d["date"] for d in sorted(days, key=lambda d: -d["contributionCount"])[:5] if d["contributionCount"]}
    cells = []                                         # painter's order: back rows first, left to right
    for r in range(7):
        for i, wk in enumerate(cal["weeks"]):
            d = next((d for d in wk["contributionDays"] if d["weekday"] == r), None)
            if not d:
                continue
            c = d["contributionCount"]
            X, Y = ox + i * step + (6 - r) * skew, oy + r * row
            h = 1.5 if not c else 4 + (hmax - 4) * (c / top) ** 0.5
            t, f, sd = FACES["x" if d["date"] in crit else LVL.get(d["contributionLevel"], 0)]
            T = Y - h
            P = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            g = (f'<polygon fill="{sd}" points="{P([(X+w,T),(X+w+dep,T-dep),(X+w+dep,Y-dep),(X+w,Y)])}"/>'
                 f'<rect fill="{f}" x="{X:.1f}" y="{T:.1f}" width="{w}" height="{h:.1f}"/>'
                 f'<polygon fill="{t}" points="{P([(X,T),(X+dep,T-dep),(X+w+dep,T-dep),(X+w,T)])}"/>')
            cells.append(f'<g class="pl" style="--d:{2.0 + (i + 6 - r) * .02:.2f}s">{g}</g>')
            if d is days[-1]:
                mx, my = X + (w + dep) / 2, T - dep - 10
                marker = (f'<g class="qm"><path d="M{mx:.1f},{my - 7:.1f} l5,7 l-5,7 l-5,-7 z" fill="#ff6a55"/>'
                          f'<path d="M{mx:.1f},{my - 3:.1f} l2,3 l-2,3 l-2,-3 z" fill="#ffe1db"/></g>')
    months, last = [], -9
    for i, wk in enumerate(cal["weeks"][:-1]):
        m = wk["contributionDays"][0]["date"][:7]
        if i - last >= 3 and (not months or m != months[-1][1]):
            name = datetime.date.fromisoformat(m + "-01").strftime("%b").upper()
            months.append((f'<text x="{ox + i * step}" y="{oy + 6 * row + 14}" class="mo">{name}</text>', m))
            last = i
    cur, best = streaks(counts)
    return {
        "{{CAL}}": "".join(cells) + (marker if days else ""), "{{CAL_MONTHS}}": "".join(t for t, _ in months),
        "{{CAL_TOTAL}}": f'{cal["totalContributions"]:,}', "{{COMBO}}": f"{cur}d",
        "{{MAX_COMBO}}": f"{best}d", "{{BEST_DAY}}": str(max(counts, default=0)),
    }


def vitals(cal, lv, commits=0, loc=0):
    """Max HP/MP only ever grow: level + lifetime commits (HP) / thousand lines of code (MP).
    Current = rest floor + activity regen: HP never below 50%, MP never below 40%.
    HP regen = active days in last 30. MP regen = last 7 days vs. 2x your average week."""
    counts = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    hp_max = 100 + 20 * lv + commits // 10
    mp_max = 50 + 10 * lv + max(loc, 0) // 1000
    hp = round(hp_max * (.5 + .5 * sum(1 for c in counts[-30:] if c) / 30))
    avg_week = sum(counts) / max(1, len(counts) / 7)
    mp = round(mp_max * (.4 + .6 * min(1, sum(counts[-7:]) / max(1, 2 * avg_week))))
    return {"{{HP}}": f"{hp:,}", "{{HP_MAX}}": f"{hp_max:,}", "{{HP_FILL}}": str(round(120 * hp / hp_max)),
            "{{MP}}": f"{mp:,}", "{{MP_MAX}}": f"{mp_max:,}", "{{MP_FILL}}": str(round(110 * mp / mp_max))}


def sample_calendar():
    """Deterministic fake year for --preview (no API)."""
    start = datetime.date.today() - datetime.timedelta(days=364)
    start -= datetime.timedelta(days=(start.weekday() + 1) % 7)       # align to Sunday
    weeks, d, n = [], start, 0
    while d <= datetime.date.today():
        if not weeks or d.weekday() == 6:
            weeks.append({"contributionDays": []})
        c = (n * 37 % 11 > 5) * (n * 13 % 9) * (n > 120)
        lvl = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"][min(4, (c + 1) // 2)]
        weeks[-1]["contributionDays"].append({"date": d.isoformat(), "weekday": (d.weekday() + 1) % 7,
                                              "contributionCount": c, "contributionLevel": lvl})
        d, n = d + datetime.timedelta(days=1), n + 1
    return {"totalContributions": sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), "weeks": weeks}


PHOTO = "portrait.webp"


def render(s):
    if os.path.exists(PHOTO):          # regenerate the ASCII portrait from the photo every run
        photo_to_ascii(PHOTO)
    """s: dict of raw numbers + uptime string -> writes OUTPUT."""
    xp = (s["commits"] * 10 + max(s["loc"], 0) // 10 + s["stars"] * 25
          + s["followers"] * 15 + s["repos"] * 20 + s["contrib"] * 30
          + s["days"] * 5)                                   # daily login bonus: XP grows every day
    lv, into, span = level(xp)
    values = {
        "{{FONTS}}":    fonts_css(),
        "{{PORTRAIT}}": portrait(36, 80, 6.4),
        "{{CRYSTAL}}":  crystal_frames(),
        "{{LV}}":       str(lv),
        "{{RANK}}":     rank(lv),
        "{{METAL}}":    tier(RANKS, lv)[0][2],
        "{{LADDER}}":   rank_ladder(lv),
        "{{JOB}}":      tier(JOBS, lv)[0][1],
        "{{JOB_NEXT}}": (lambda n: f"LV {n[0]}: {n[1]}" if n else "max job")(tier(JOBS, lv)[1]),
        "{{XP}}":       f"{into:,}",
        "{{XP_NEXT}}":  f"{span:,}",
        "{{XP_TOTAL}}": f"{xp:,}",
        "{{XP_FILL}}":  f"{max(4, round(340 * into / span))}",
        "{{CHIPS}}":    chips(),
        "{{UPTIME}}":   s["uptime"],
        "{{REPOS}}":    f'{s["repos"]:,}',
        "{{CONTRIB}}":  f'{s["contrib"]:,}',
        "{{COMMITS}}":  f'{s["commits"]:,}',
        "{{STARS}}":    f'{s["stars"]:,}',
        "{{FOLLOWERS}}": f'{s["followers"]:,}',
        "{{LOC}}":      f'{s["loc"]:,}',
        "{{ADD}}":      f'{s["add"]:,}',
        "{{DEL}}":      f'{s["del"]:,}',
        **dungeon_log(s["cal"]),
        **vitals(s["cal"], lv, s["commits"], s["loc"]),
    }
    svg = open(TEMPLATE, encoding="utf-8").read()
    for k, v in values.items():
        svg = svg.replace(k, v)
    assert not re.search(r"\{\{[A-Z_]+\}\}", svg), "unfilled placeholder in template"
    open(OUTPUT, "w", encoding="utf-8").write(svg)
    # bust GitHub camo/browser cache: new svg -> new img URL in README
    u = USERNAME or "syedbasit-tekdex"
    v = __import__("hashlib").sha1(svg.encode()).hexdigest()[:10]
    readme = open("README.md", encoding="utf-8").read()
    open("README.md", "w", encoding="utf-8").write(re.sub(r'src="[^"]*profile\.svg[^"]*"',
        f'src="https://raw.githubusercontent.com/{u}/{u}/main/profile.svg?v={v}"', readme))
    print("Wrote", OUTPUT, f"| LV {lv} {rank(lv)} xp {xp}", {k: s[k] for k in s if k != "cal"})


def main():
    u = user_overview()
    repo_count, repos = owned_repos()
    add, dele = lines_of_code(repos, u["id"])
    render({
        "uptime": fmt_uptime(u["createdAt"]), "repos": repo_count,
        "days": (datetime.date.today() - datetime.date.fromisoformat(UPTIME_SINCE or u["createdAt"][:10])).days,
        "contrib": u["contrib"]["totalCount"], "commits": total_commits(u["createdAt"]),
        "stars": sum(r["stargazerCount"] for r in repos), "followers": u["followers"]["totalCount"],
        "loc": add - dele, "add": add, "del": dele,
        "cal": u["contributionsCollection"]["contributionCalendar"],
    })


if __name__ == "__main__":
    if "--test" in sys.argv:
        assert level(0) == (1, 0, 100) and level(99) == (1, 99, 100) and level(100) == (2, 0, 200)
        assert level(1813) == (6, 313, 600) and rank(6) == "E" and rank(16) == "C" and rank(99) == "SSS"
        assert tier(JOBS, 16) == ((10, "Summoner"), (20, "Golem Artificer")) and tier(JOBS, 60)[1] == (70, "Grand Magus") and tier(JOBS, 95)[1] is None
        assert all(level(x)[1] < level(x)[2] for x in range(0, 200000, 37))
        assert streaks([1, 1, 0, 2, 3, 1]) == (3, 3) and streaks([2, 2, 0]) == (2, 2) and streaks([0, 0]) == (0, 0)
        assert streaks([1, 0, 1, 1, 1, 1, 0, 5]) == (1, 4)
        idle = {"weeks": [{"contributionDays": [{"contributionCount": 0}] * 7}] * 8}
        busy = {"weeks": [{"contributionDays": [{"contributionCount": 3}] * 7}] * 8}
        assert vitals(idle, 10)["{{HP}}"] == "150" and vitals(idle, 10)["{{MP}}"] == "60"     # rest floor
        assert vitals(busy, 10)["{{HP}}"] == "300" == vitals(busy, 10)["{{HP_MAX}}"]
        assert vitals(busy, 10, 1000, 5000)["{{HP_MAX}}"] == "400" and vitals(busy, 10, 0, 5000)["{{MP_MAX}}"] == "155"
        print("ok")
    elif "--ascii" in sys.argv:
        print(photo_to_ascii(sys.argv[sys.argv.index("--ascii") + 1]))
    elif "--preview" in sys.argv:   # render with sample numbers, no API calls
        render({"uptime": "8 months, 7 days", "days": 250, "repos": 3, "contrib": 3, "commits": 1293,
                "stars": 0, "followers": 0, "loc": 2294, "add": 2580, "del": 286,
                "cal": sample_calendar()})
    else:
        main()
