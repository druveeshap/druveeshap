"""Builds stats.svg: live streak stats as a space/alien meme card.
Run by the GitHub workflow every day. Standard library only.

  python stats.py OUT.svg            (needs GITHUB_TOKEN and GH_USER env vars)
  python stats.py OUT.svg --demo     (sample numbers, for previewing)
"""
import base64, datetime as dt, json, os, random, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
DEMO = "--demo" in sys.argv
USER = os.environ.get("GH_USER", "druveeshap")
MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()


# ---------------------------------------------------------------- data
def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]

def fetch_days():
    created = gql("query($l:String!){user(login:$l){createdAt}}", {"l": USER})["user"]["createdAt"]
    start = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    days = {}
    q = """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
           contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    f = start
    while f < now:
        t = min(f + dt.timedelta(days=365), now)
        cal = gql(q, {"l": USER, "f": f.isoformat(), "t": t.isoformat()})["user"]["contributionsCollection"]["contributionCalendar"]
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
        f = t
    return start.date(), days

def crunch(start, days):
    today = dt.datetime.now(dt.timezone.utc).date()
    total = sum(days.values())
    d = today if days.get(today, 0) else today - dt.timedelta(days=1)
    cur = 0
    while days.get(d, 0) > 0:
        cur += 1; d -= dt.timedelta(days=1)
    best, best_end, run = 0, None, 0
    for day in sorted(days):
        run = run + 1 if days[day] > 0 else 0
        if run > best: best, best_end = run, day
    best_start = best_end - dt.timedelta(days=best - 1) if best_end else None
    active = [d for d, c in days.items() if c > 0]
    since_last = (today - max(active)).days if active else None
    return dict(total=total, since=start, cur=cur, best=best, best_start=best_start, best_end=best_end, since_last=since_last)

if DEMO:
    s = dict(total=263, since=dt.date(2025, 10, 1), cur=2, best=7,
             best_start=dt.date(2026, 2, 2), best_end=dt.date(2026, 2, 8), since_last=0)
else:
    s = crunch(*fetch_days())


# ---------------------------------------------------------------- jokes
def span(a, b):
    if not a: return "no data"
    if a == b: return f"{MON[a.month - 1]} {a.day}"
    if a.month == b.month: return f"{MON[a.month - 1]} {a.day}-{b.day}"
    return f"{MON[a.month - 1]} {a.day} - {MON[b.month - 1]} {b.day}"

def plural(n, w): return f"{n} {w}{'' if n == 1 else 's'}"

total_joke = ("warming up" if s["total"] < 100 else "grass: untouched" if s["total"] < 1000 else "grass is a myth")
cur = s["cur"]
cur_joke = ("streak.exe stopped responding" if cur == 0 else
            "fragile. don't perceive it" if cur < 3 else
            "building momentum (and tech debt)" if cur < 7 else
            "locked in. do not disturb" if cur < 30 else
            "this is a lifestyle now")
sl = s["since_last"]
last_val = "never" if sl is None else "today" if sl == 0 else "yesterday" if sl == 1 else f"{sl} days ago"
last_joke = ("the alien is waiting" if sl is None else
             "the alien approves" if sl <= 1 else
             "the alien is concerned" if sl < 7 else
             "the alien has left the chat")



# ---------------------------------------------------------------- svg
W, H = 1200, 420
GREEN, BG = "#00ff41", "#010803"
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
HEAVY = "'Arial Black','Segoe UI Black','Helvetica Neue',Arial,sans-serif"

def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

alien = base64.b64encode(open(os.path.join(HERE, "alien.webp"), "rb").read()).decode()
AW, AH = 418, 397
AX, AY = W - AW - 20, H - AH
BX = AX + AW / 2

random.seed(3)
stars = "".join(
    f'<circle cx="{random.randint(0, W)}" cy="{random.randint(0, H)}" r="{random.choice([.8, 1, 1.2, 1.6, 2])}" fill="#e6ffec" '
    f'class="tw" style="animation-delay:-{random.uniform(0, 3):.2f}s;animation-duration:{random.uniform(1.8, 3.6):.2f}s"/>'
    for _ in range(90))
shooting = "".join(
    f'<line class="shoot" style="animation-delay:{d}s" x1="0" y1="0" x2="70" y2="0" stroke="url(#trail)" stroke-width="2" '
    f'transform="translate({x} {y}) rotate(20)"/>' for x, y, d in [(120, 40, 1.5), (520, 20, 5.5), (300, 70, 9)])

TILES = [
    (f"{s['total']:,}", "contributions", f"since {MON[s['since'].month - 1]} {s['since'].year}. {total_joke}"),
    (str(cur), "day streak", cur_joke),
    (str(s["best"]), "best streak", f"{span(s['best_start'], s['best_end'])}. peak era"),
]
TX0, TW_ = 56, 232
tiles = []
for i, (num, label, joke) in enumerate(TILES):
    x = TX0 + i * TW_
    d = .4 + i * .25
    tiles.append(f'''<g class="up" style="animation-delay:{d:.2f}s">
    <text x="{x}" y="196" font-family="{HEAVY}" font-size="78" font-weight="900" fill="#eafff0" filter="url(#glow)">{esc(num)}</text>
    <text x="{x + 2}" y="228" font-family="{SANS}" font-size="15" font-weight="700" letter-spacing="3" fill="{GREEN}">{esc(label.upper())}</text>
    <text x="{x + 2}" y="254" font-family="{SANS}" font-size="15" font-style="italic" fill="#8fd3a1">{esc(joke)}</text>
  </g>''')
    if i:
        tiles.append(f'<rect x="{x - 22}" y="140" width="1" height="120" fill="{GREEN}" opacity=".2"/>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .tw {{ animation: tw ease-in-out infinite; }}
  @keyframes tw {{ 50% {{ opacity: .15; }} }}
  .up {{ opacity: 0; animation: up .8s cubic-bezier(.2,.9,.3,1.2) both; }}
  @keyframes up {{ from {{ opacity: 0; transform: translateY(24px); }} to {{ opacity: 1; transform: none; }} }}
  .ufo {{ animation: ufo 3.4s ease-in-out infinite; }}
  @keyframes ufo {{ 50% {{ transform: translate(8px, -6px); }} }}
  .beam {{ animation: beam 2.2s ease-in-out infinite; }}
  @keyframes beam {{ 50% {{ opacity: .35; }} }}
  .float {{ animation: float 4s ease-in-out infinite; }}
  @keyframes float {{ 50% {{ transform: translateY(-10px); }} }}
  .rise {{ opacity: 0; animation: rise 1.4s cubic-bezier(.2,.9,.3,1.1) .2s both; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(80px); }} to {{ opacity: 1; transform: none; }} }}
  .blink {{ animation: blink 1.2s steps(1) infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  .shoot {{ opacity: 0; animation: shoot 12s linear infinite; }}
  @keyframes shoot {{ 0% {{ opacity: 0; }} 1% {{ opacity: 1; }} 6% {{ opacity: 0; transform: translate(0,0); }} 100% {{ opacity: 0; }} }}
  .ping {{ transform-box: fill-box; transform-origin: center; animation: ping 1.8s ease-out infinite; }}
  @keyframes ping {{ from {{ transform: scale(.6); opacity: .9; }} to {{ transform: scale(2.4); opacity: 0; }} }}
</style>
<defs>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  <radialGradient id="sky" cx=".78" cy=".9" r=".9"><stop offset="0" stop-color="#0b2a14"/><stop offset=".55" stop-color="#03120a"/><stop offset="1" stop-color="{BG}"/></radialGradient>
  <linearGradient id="beamg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity=".5"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></linearGradient>
  <linearGradient id="trail" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6" result="b"/>
    <feFlood flood-color="{GREEN}" flood-opacity=".55"/><feComposite in2="b" operator="in"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#sky)"/>
  {stars}
  {shooting}

  <g class="up" style="animation-delay:.1s">
    <circle class="ping" cx="64" cy="70" r="5" fill="#ff2fd6"/><circle cx="64" cy="70" r="5" fill="#ff2fd6"/>
    <text x="80" y="76" font-family="{SANS}" font-size="15" font-weight="700" letter-spacing="3" fill="#ff2fd6">INCOMING TRANSMISSION</text>
    <text x="56" y="108" font-family="{SANS}" font-size="22" fill="#cfeedd">the aliens have been watching druveesha code.</text>
  </g>
  {"".join(tiles)}
  <g class="up" style="animation-delay:1.3s">
    <rect x="56" y="300" width="620" height="64" rx="32" fill="{GREEN}" fill-opacity=".07" stroke="{GREEN}" stroke-opacity=".35"/>
    <circle class="blink" cx="86" cy="332" r="6" fill="{GREEN}"/>
    <text x="104" y="338" font-family="{SANS}" font-size="18" fill="#cfeedd">last commit <tspan font-weight="700" fill="#fff">{esc(last_val)}</tspan>
      <tspan fill="#5aa86e">·</tspan> <tspan font-style="italic" fill="#8fd3a1">{esc(last_joke)}</tspan></text>
  </g>

  <g class="rise"><g class="float">
    <image x="{AX}" y="{AY}" width="{AW}" height="{AH}" href="data:image/webp;base64,{alien}" xlink:href="data:image/webp;base64,{alien}"/>
  </g></g>
  <g class="ufo">
    <polygon class="beam" points="{BX - 26},92 {BX + 26},92 {BX + 160},{H} {BX - 160},{H}" fill="url(#beamg)"/>
    <ellipse cx="{BX}" cy="74" rx="30" ry="20" fill="#0d2b16" stroke="{GREEN}" stroke-opacity=".7"/>
    <ellipse cx="{BX}" cy="88" rx="80" ry="16" fill="#0a1f10" stroke="{GREEN}" stroke-width="1.5"/>
    <circle class="blink" cx="{BX - 50}" cy="89" r="4" fill="{GREEN}"/>
    <circle class="blink" cx="{BX}" cy="92" r="4" fill="#ff2fd6" style="animation-delay:.4s"/>
    <circle class="blink" cx="{BX + 50}" cy="89" r="4" fill="{GREEN}" style="animation-delay:.8s"/>
  </g>
  <text x="58" y="{H - 22}" font-family="{SANS}" font-size="12" fill="#3f7a4f">status: abducted by side projects · updated {dt.date.today().isoformat()}</text>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{GREEN}" stroke-opacity=".35" stroke-width="2"/>
</svg>'''
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print("stats.svg written:", {k: str(v) for k, v in s.items()})
