import datetime
import json
import os
import re
import sys
import urllib.request

USER = os.environ.get('STATS_USER', 'SplatchAFK')
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'stats.svg'
TOKEN = os.environ.get('GITHUB_TOKEN')


def get(url, js=True):
    h = {'User-Agent': 'profil-stats', 'Accept': 'application/vnd.github+json'}
    if TOKEN and 'api.github.com' in url:
        h['Authorization'] = 'Bearer ' + TOKEN
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        b = r.read().decode('utf-8')
    return json.loads(b) if js else b


u = get(f'https://api.github.com/users/{USER}')
repos = get(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner')
repos = [r for r in repos if not r['fork']]
etoiles = sum(r['stargazers_count'] for r in repos)
langues = {}
for r in repos:
    for k, v in get(r['languages_url']).items():
        langues[k] = langues.get(k, 0) + v
try:
    commits = get(f'https://api.github.com/search/commits?q=author:{USER}&per_page=1')['total_count']
except Exception:
    commits = None
try:
    prs = get(f'https://api.github.com/search/issues?q=author:{USER}+type:pr&per_page=1')['total_count']
except Exception:
    prs = None

html = get(f'https://github.com/users/{USER}/contributions', js=False)
dates = dict(re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-\d+-\d+)"', html))
dates = {v: k for k, v in dates.items()}
if not dates:
    for m in re.finditer(r'<td[^>]*>', html):
        t = m.group(0)
        a, b = re.search(r'data-date="([^"]+)"', t), re.search(r'id="([^"]+)"', t)
        if a and b:
            dates[b.group(1)] = a.group(1)
jours = {}
for cid, txt in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
    if cid in dates:
        m = re.match(r'(\d+) contribution', txt)
        jours[dates[cid]] = int(m.group(1)) if m else 0
total_an = sum(jours.values())
ordre = sorted(jours)
aujourd = datetime.date.today().isoformat()
serie, meilleure, cur = 0, 0, 0
for d in ordre:
    cur = cur + 1 if jours[d] > 0 else 0
    meilleure = max(meilleure, cur)
for d in reversed(ordre):
    if d > aujourd:
        continue
    if jours[d] > 0:
        serie += 1
    elif d == aujourd:
        continue
    else:
        break

W, H = 900, 250
SERIF = "Georgia,'Times New Roman',serif"
SANS = "'Segoe UI',Helvetica,Arial,sans-serif"
COUL = {'C': '#87CEEB', 'Shell': '#36c9e6', 'Python': '#c9b48d', 'Makefile': '#8fa9bc', 'Assembly': '#b4c2cc',
        'HTML': '#c0552f', 'JavaScript': '#e8c45a', 'CSS': '#6d8fb8', 'Rust': '#a06a48'}


def fmt(v):
    return '?' if v is None else f'{v:,}'.replace(',', ' ')


def cadre(x, y, w, h, titre):
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#0a0f17"/>',
         f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="none" stroke="#9fb6c6" stroke-width="2"/>',
         f'<rect x="{x + 6}" y="{y + 6}" width="{w - 12}" height="{h - 12}" fill="none" stroke="#1f2f3f" stroke-width="2"/>']
    for qx, qy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
        s.append(f'<path d="M{qx} {qy - 6}L{qx + 6} {qy}L{qx} {qy + 6}L{qx - 6} {qy}Z" fill="#d8e6ee"/>')
    s.append(f'<text x="{x + w / 2}" y="{y + 32}" text-anchor="middle" font-family="{SERIF}" font-size="15" letter-spacing="3" fill="#9fb6c6">{titre}</text>')
    s.append(f'<path d="M{x + w / 2 - 60} {y + 42}h120" stroke="#34495c" stroke-width="2"/>')
    return ''.join(s)


o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges">']
o.append(cadre(8, 8, 432, H - 30, 'CHRONIQUES'))
cases = [('Contributions (1 an)', fmt(total_an)), ('Série en cours', f'{serie} j'), ('Meilleure série', f'{meilleure} j'),
         ('Commits', fmt(commits)), ('Étoiles', fmt(etoiles)), ('Pull requests', fmt(prs))]
for i, (lib, val) in enumerate(cases):
    cx = 8 + 72 + (i % 3) * 144
    cy = 8 + 92 + (i // 3) * 70
    o.append(f'<text x="{cx}" y="{cy}" text-anchor="middle" font-family="{SERIF}" font-size="28" font-weight="bold" fill="#eef3f4">{val}</text>')
    o.append(f'<text x="{cx}" y="{cy + 22}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="#7f99ad">{lib}</text>')
o.append(cadre(460, 8, 432, H - 30, 'LANGAGES'))
tot = sum(langues.values()) or 1
top = sorted(langues.items(), key=lambda kv: -kv[1])[:5]
for i, (k, v) in enumerate(top):
    y = 8 + 72 + i * 30
    p = v / tot
    c = COUL.get(k, '#8fa9bc')
    o.append(f'<path d="M{486} {y - 6}l5 5l-5 5l-5 -5z" fill="{c}"/>')
    o.append(f'<text x="500" y="{y + 4}" font-family="{SANS}" font-size="13" font-weight="bold" fill="#eef3f4">{k}</text>')
    o.append(f'<rect x="610" y="{y - 5}" width="200" height="10" fill="#141d29"/>')
    o.append(f'<rect x="610" y="{y - 5}" width="{max(2, round(200 * p))}" height="10" fill="{c}"/>')
    o.append(f'<text x="866" y="{y + 4}" text-anchor="end" font-family="{SANS}" font-size="12" fill="#7f99ad">{p * 100:.1f} %</text>')
o.append(f'<text x="{W / 2}" y="{H - 6}" text-anchor="middle" font-family="{SANS}" font-size="9" fill="#34495c">mis à jour le {datetime.date.today().strftime("%d/%m/%Y")}</text>')
o.append('</svg>')
open(SORTIE, 'w', encoding='utf-8').write('\n'.join(o))
print('ok', total_an, serie, meilleure, commits, etoiles, prs, top)
