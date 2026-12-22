#!/usr/bin/env python3
"""Generate an animated manga-page GitHub profile SVG with live stats.

Env vars (set by the GitHub Action):
  ACCESS_TOKEN  - a classic PAT with scopes: repo, read:user
  USER_NAME     - your GitHub login (github.repository_owner)
  UPTIME_SINCE  - optional YYYY-MM-DD; defaults to your account creation date
"""
import os, re, sys, json, time, datetime, hashlib, math
import requests
from dateutil.relativedelta import relativedelta
import card

# ACCESS_TOKEN (PAT) first; the workflow's built-in token is the fallback when the PAT expires.
TOKENS = [t for t in (os.environ.get("ACCESS_TOKEN", "").strip(),
                      os.environ.get("FALLBACK_TOKEN", "").strip()) if t]
USERNAME     = os.environ.get("USER_NAME", "")
UPTIME_SINCE = os.environ.get("UPTIME_SINCE") or None

API        = "https://api.github.com/graphql"
HEADERS    = {"User-Agent": USERNAME or "profile-card"}
CACHE_FILE = "cache/loc.json"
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
# Job advancement: (min level, job). Isekai career path.
JOBS = [(1, "Truck-kun Victim"), (10, "Guild Rookie"), (20, "Magitech Engineer"),
        (35, "Cheat Skill Holder"), (50, "Summoned Hero"),
        (70, "Demon King Slayer"), (90, "Otherworld God")]


def tier(table, lv):
    """Current entry and the next one (or None) for a level-gated table."""
    i = max(i for i, t in enumerate(table) if lv >= t[0])
    return table[i], table[i + 1] if i + 1 < len(table) else None


def rank(lv):
    return tier(RANKS, lv)[0][1]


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
    return hp, hp_max, mp, mp_max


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


def render(s):
    """s: dict of raw numbers + calendar -> writes OUTPUT."""
    xp = (s["commits"] * 10 + max(s["loc"], 0) // 10 + s["stars"] * 25
          + s["followers"] * 15 + s["repos"] * 20 + s["contrib"] * 30
          + s["days"] * 5)                                   # daily login bonus: XP grows every day
    lv, into, span = level(xp)
    job, next_job = tier(JOBS, lv)
    counts = [d["contributionCount"] for w in s["cal"]["weeks"] for d in w["contributionDays"]]
    svg = card.build(s["cal"], s, lv, into, span, tier(RANKS, lv)[0], job, next_job,
                     vitals(s["cal"], lv, s["commits"], s["loc"]), streaks(counts)[1])
    open(OUTPUT, "w", encoding="utf-8").write(svg)
    # bust GitHub camo/browser cache: new svg -> new img URL in README
    u = USERNAME or "syedbasit-tekdex"
    v = hashlib.sha1(svg.encode()).hexdigest()[:10]
    readme = open("README.md", encoding="utf-8").read()
    open("README.md", "w", encoding="utf-8").write(re.sub(r'src="[^"]*profile\.svg[^"]*"',
        f'src="https://raw.githubusercontent.com/{u}/{u}/main/profile.svg?v={v}"', readme))
    print("Wrote", OUTPUT, f"| LV {lv} {rank(lv)} xp {xp}", {k: s[k] for k in s if k != "cal"})


def main():
    u = user_overview()
    repo_count, repos = owned_repos()
    add, dele = lines_of_code(repos, u["id"])
    render({
        "repos": repo_count,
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
        assert tier(JOBS, 16) == ((10, "Guild Rookie"), (20, "Magitech Engineer")) and tier(JOBS, 60)[1] == (70, "Demon King Slayer") and tier(JOBS, 95)[1] is None
        assert all(level(x)[1] < level(x)[2] for x in range(0, 200000, 37))
        assert streaks([1, 1, 0, 2, 3, 1]) == (3, 3) and streaks([2, 2, 0]) == (2, 2) and streaks([0, 0]) == (0, 0)
        assert streaks([1, 0, 1, 1, 1, 1, 0, 5]) == (1, 4)
        idle = {"weeks": [{"contributionDays": [{"contributionCount": 0}] * 7}] * 8}
        busy = {"weeks": [{"contributionDays": [{"contributionCount": 3}] * 7}] * 8}
        assert vitals(idle, 10) == (150, 300, 60, 150)                       # rest floor
        assert vitals(busy, 10)[:2] == (300, 300)
        assert vitals(busy, 10, 1000, 5000)[1] == 400 and vitals(busy, 10, 0, 5000)[3] == 155
        # every rank/job, plus an empty year, must yield well-formed SVG
        import xml.dom.minidom as x
        cal = sample_calendar()
        empty = {"totalContributions": 0, "weeks": [{"contributionDays": [dict(d, contributionCount=0) for d in w["contributionDays"]]} for w in cal["weeks"]]}
        for lv in [r[0] or 1 for r in RANKS]:
            for c in (cal, empty):
                x.parseString(card.build(c, dict(commits=9, loc=9, repos=9, contrib=9), lv, 5, 100 * lv,
                                         tier(RANKS, lv)[0], *tier(JOBS, lv), vitals(c, lv), 3))
        print("ok")
    elif "--preview" in sys.argv:   # render with sample numbers, no API calls
        render({"days": 250, "repos": 3, "contrib": 3, "commits": 1293,
                "stars": 0, "followers": 0, "loc": 2294, "add": 2580, "del": 286,
                "cal": sample_calendar()})
    else:
        main()
