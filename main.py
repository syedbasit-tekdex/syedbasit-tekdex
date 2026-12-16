#!/usr/bin/env python3
"""Generate an animated "system status window" GitHub profile SVG with live stats.

Env vars (set by the GitHub Action):
  ACCESS_TOKEN  - a classic PAT with scopes: repo, read:user
  USER_NAME     - your GitHub login (github.repository_owner)
  UPTIME_SINCE  - optional YYYY-MM-DD; defaults to your account creation date
"""
import os, sys, json, time, datetime, base64, math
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
SHADE = {".": "h1", ":": "h1", "-": "h2", "=": "h3", "+": "h3", "*": "h4", "#": "h5", "%": "h6", "@": "h6"}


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


def rank(lv):
    return next(r for t, r in ((50, "S"), (35, "A"), (20, "B"), (10, "C"), (5, "D"), (0, "E")) if lv >= t)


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


def render(s):
    """s: dict of raw numbers + uptime string -> writes OUTPUT."""
    xp = (s["commits"] * 10 + max(s["loc"], 0) // 10 + s["stars"] * 25
          + s["followers"] * 15 + s["repos"] * 20 + s["contrib"] * 30)
    lv, into, span = level(xp)
    values = {
        "{{FONTS}}":    fonts_css(),
        "{{PORTRAIT}}": portrait(44, 96, 8.6),
        "{{CRYSTAL}}":  crystal_frames(),
        "{{LV}}":       str(lv),
        "{{RANK}}":     rank(lv),
        "{{XP}}":       f"{into:,}",
        "{{XP_NEXT}}":  f"{span:,}",
        "{{XP_TOTAL}}": f"{xp:,}",
        "{{XP_FILL}}":  f"{max(4, round(372 * into / span))}",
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
    }
    svg = open(TEMPLATE, encoding="utf-8").read()
    for k, v in values.items():
        svg = svg.replace(k, v)
    assert "{{" not in svg, "unfilled placeholder in template"
    open(OUTPUT, "w", encoding="utf-8").write(svg)
    print("Wrote", OUTPUT, f"| LV {lv} {rank(lv)} xp {xp}", {k: s[k] for k in s})


def main():
    u = user_overview()
    repo_count, repos = owned_repos()
    add, dele = lines_of_code(repos, u["id"])
    render({
        "uptime": fmt_uptime(u["createdAt"]), "repos": repo_count,
        "contrib": u["contrib"]["totalCount"], "commits": total_commits(u["createdAt"]),
        "stars": sum(r["stargazerCount"] for r in repos), "followers": u["followers"]["totalCount"],
        "loc": add - dele, "add": add, "del": dele,
    })


if __name__ == "__main__":
    if "--test" in sys.argv:
        assert level(0) == (1, 0, 100) and level(99) == (1, 99, 100) and level(100) == (2, 0, 200)
        assert level(1813) == (6, 313, 600) and rank(6) == "D" and rank(50) == "S"
        assert all(level(x)[1] < level(x)[2] for x in range(0, 200000, 37))
        print("ok")
    elif "--preview" in sys.argv:   # render with sample numbers, no API calls
        render({"uptime": "4 months, 19 days", "repos": 1, "contrib": 3, "commits": 167,
                "stars": 0, "followers": 0, "loc": 331, "add": 506, "del": 175})
    else:
        main()
