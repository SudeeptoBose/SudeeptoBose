"""Draws the last year of contributions as a street at night: every window is a day, every building a month.

Usage: GITHUB_TOKEN=... python3 city/build.py <login> <out.svg>
       python3 city/build.py --data days.json <out.svg>     days.json: [["2026-01-31", count, level 0-4], ...]
"""
import base64, datetime as dt, json, os, pathlib, random, sys, urllib.request

HERE = pathlib.Path(__file__).parent
W, H, LEFT, PITCH, TOP, ROW, GROUND = 1270, 480, 35, 22.64, 214, 28, 464
LEVELS = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
LIGHT = ['#241d27', '#b9793c', '#dd9a45', '#f6bf5b', '#ffe39a']
BLIND = [0, 11, 7, 3, 0]  # how far the blind is down: the busier the day, the more light gets out
WALLS = ['#4b3f4b', '#3f3a52', '#5a3f45', '#39444c', '#544656', '#4a3a3f']
SIGNS = ['#d63a20', '#f2bd3a', '#2f8f96', '#f07a9a', '#5b74e6', '#7fae6a']


def fetch(login):
    query = 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}}}}'
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': query, 'variables': {'l': login}}).encode(),
                                 {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Content-Type': 'application/json'})
    weeks = json.load(urllib.request.urlopen(req, timeout=60))['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return [[d['date'], d['contributionCount'], LEVELS[d['contributionLevel']]] for w in weeks for d in w['contributionDays']]


def rect(x, y, w, h, fill, more=''):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{more}/>'


def roof(kind, x, w, y):
    """Something on top of each building. y is the roof line."""
    c, steel = x + w / 2, '#6f606d'
    if kind == 0:  # water tank on legs
        return rect(c - 15, y - 12, 3, 12, steel) + rect(c + 12, y - 12, 3, 12, steel) + f'<path d="M{c-19:.1f} {y-12}v-22l6-6h26l6 6v22z" fill="#2c2530"/>' + rect(c - 19, y - 28, 38, 2, '#463b49')
    if kind == 1:  # aerial
        return rect(c, y - 44, 2, 44, steel) + ''.join(rect(c - k, y - 42 + i * 8, 2 * k + 2, 2, steel) for i, k in enumerate((14, 10, 6)))
    if kind == 2:  # washing left out
        cloth = ''.join(rect(c - 30 + i * 16, y - 24, 11, h, f) for i, (h, f) in enumerate(((14, '#8f3a30'), (11, '#8a7b86'), (15, '#3d5f78'), (10, '#8d7440'))))
        return rect(c - 36, y - 26, 2, 26, steel) + rect(c + 36, y - 26, 2, 26, steel) + rect(c - 36, y - 25, 72, 1.2, steel) + cloth
    if kind == 3:  # stair house
        return rect(c - 20, y - 24, 32, 24, '#352d39') + rect(c - 24, y - 27, 40, 4, steel) + rect(c - 12, y - 17, 10, 17, '#1d181f')
    # dish
    return rect(c, y - 14, 2, 14, steel) + f'<path d="M{c-13:.1f} {y-27}a17 17 0 0 0 23 17z" fill="#8a7b86"/>'


def draw(days):
    first = dt.date.fromisoformat(days[0][0])
    lead = (first.weekday() + 1) % 7  # weeks start on Sunday
    cells = [((i + lead) // 7, (i + lead) % 7, dt.date.fromisoformat(d), n, lv) for i, (d, n, lv) in enumerate(days)]
    months = {}
    for col, _, date, _, _ in cells:
        months.setdefault(col, date)
    blocks = []  # [month, first column, columns]: a building stands on the weeks that begin in its month
    for col in sorted(months):
        if blocks and blocks[-1][0] == months[col].month:
            blocks[-1][2] += 1
        else:
            blocks.append([months[col].month, col, 1])
    if len(blocks) > 1 and blocks[0][2] == 1:
        blocks[1][1:] = [blocks[0][1], blocks[1][2] + 1]; blocks.pop(0)
    if len(blocks) > 1 and blocks[-1][2] == 1:
        blocks[-2][2] += 1; blocks.pop()

    lit, rnd, o = sum(n > 0 for _, n, _ in days), random.Random(4), []
    for i in range(70):  # stars
        x, y = rnd.uniform(0, W), rnd.uniform(6, 190)
        if x < 680 and 20 < y < 142:  # not behind the words
            continue
        o.append(rect(x, y, *[rnd.choice((2, 2, 3))] * 2, '#eee1e4', f' opacity=".{rnd.randint(2, 6)}"' + (f' class="k" style="animation-delay:-{rnd.uniform(0, 5):.1f}s"' if i % 5 == 0 else '')))
    o.append('<path d="M1168 40l22-9 22 9 9 22-9 22-22 9-22-9-9-22z" fill="#eee1e4"/><path d="M1176 54l9-3 5 7-6 7-8-3zM1196 70l7-2 4 6-7 5z" fill="#d3c3ca"/>')
    for i in range(24):  # rooftops far away
        o.append(rect(i * 54 - 6, TOP - rnd.randint(8, 46), 56, 300, '#241d29'))
    for i, (month, col, n) in enumerate(blocks):
        x, w = LEFT + col * PITCH, n * PITCH
        y = TOP - 14 - (month * 5 % 4) * 6
        o.append(roof(0 if w < 80 else month % 5, x, w, y))
        o.append(rect(x + 1, y, w - 2, GROUND - y, WALLS[month % 6]) + rect(x - 1, y - 4, w + 2, 6, '#7a6876'))
        sy = TOP + 7 * ROW + 4
        o.append(rect(x + 1, sy, w - 2, GROUND - sy, '#1d181f') + rect(x + 5, sy + 2, w - 10, 26, SIGNS[month % 6]))
        name = dt.date(2000, month, 1).strftime('%b')
        o.append(f'<text x="{x+w/2:.1f}" y="{sy+22}" class="b" font-size="22" text-anchor="middle" fill="{"#3b0a16" if month % 6 in (1, 3, 5) else "#fff"}">{name}</text>')
        o.append(rect(x + 7, sy + 31, w - 14, 16, '#3a2f3a'))
    last = cells[-1][2]
    for col, row, date, n, lv in cells:
        x, y = LEFT + col * PITCH + (PITCH - 14) / 2, TOP + row * ROW + 1
        r = random.Random(date.toordinal())
        tip = f'<title>{date:%b} {date.day}: {n or "no"} contribution{"" if n == 1 else "s"}</title>'
        g = ''
        if lv >= 3:
            g += f'<rect x="{x-5}" y="{y-5}" width="24" height="29" fill="#ffcf70" opacity=".2"/>'
        g += rect(x, y, 14, 19, LIGHT[lv], ' class="f"' + f' style="animation-delay:-{r.uniform(0, 9):.1f}s"' if lv and r.random() < .3 else '')
        if BLIND[lv]:
            g += rect(x, y, 14, BLIND[lv], '#6b4527')
        if not lv and r.random() < .3:
            g += rect(x, y, 5, 19, '#312834')
        g += rect(x + 6.4, y, 1.2, 19, '#1d181f', ' opacity=".55"') + rect(x - 1, y + 19, 16, 2, '#7a6876' if lv else '#5d4f5d')
        if date == last:  # today: the TV is on in here
            g += rect(x, y, 14, 19, '#46c3cf', ' class="t"') + f'<rect x="{x-2.5}" y="{y-2.5}" width="19" height="24" fill="none" stroke="#d63a20" stroke-width="3"/>'
        o.append(f'<g>{tip}{g}</g>')
    o.append(rect(0, GROUND - 3, W, 3, '#7a6876') + rect(0, GROUND, W, H - GROUND, '#5a4c58'))
    font = lambda f: base64.b64encode((HERE / f).read_bytes()).decode()
    head = f'Lights on: {lit} day{"" if lit == 1 else "s"}'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{head} in the past year">
<style>@font-face{{font-family:B;src:url(data:font/woff2;base64,{font('bold.woff2')})}}@font-face{{font-family:T;src:url(data:font/woff2;base64,{font('text.woff2')})}}
.b{{font-family:B,Impact,sans-serif}}.s{{font-family:T,sans-serif}}
.k{{animation:k 5s infinite}}@keyframes k{{50%{{opacity:.05}}}}
.f{{animation:f 9s infinite steps(1)}}@keyframes f{{0%,100%{{opacity:1}}91%{{opacity:.55}}93%{{opacity:1}}95%{{opacity:.7}}96%{{opacity:1}}}}
.t{{animation:t 2.3s infinite steps(1)}}@keyframes t{{0%{{opacity:.9}}18%{{opacity:.5}}30%{{opacity:.8}}55%{{opacity:.6}}70%{{opacity:1}}88%{{opacity:.55}}}}
@media (prefers-reduced-motion:reduce){{.k,.f,.t{{animation:none}}}}</style>
<rect width="{W}" height="{H}" fill="#1d181f"/>
{''.join(o)}
<text x="{LEFT+10}" y="84" class="b" font-size="70" fill="#eee1e4" letter-spacing="-1">{head}</text>
<text x="{LEFT+12}" y="126" class="s" font-size="29" fill="#eee1e4">Every window is a day. If it’s dark, I was asleep.</text>
</svg>
'''


if __name__ == '__main__':
    if sys.argv[1] == '--data':
        days, out = json.load(open(sys.argv[2])), sys.argv[3]
    else:
        days, out = fetch(sys.argv[1]), sys.argv[2]
    pathlib.Path(out).write_text(draw(days))
