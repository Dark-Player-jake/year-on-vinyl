#!/usr/bin/env python3
"""Builds a year-in-code story page from local git history, GitHub (via gh) and Claude Code stats.

Everything is read locally. Only totals, project names and descriptions end up in the page.
Python 3.9+, standard library only.
"""
import argparse, collections as C, concurrent.futures as cf, datetime as D, html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {'node_modules', 'Library', 'vendor', 'venv', '__pycache__', 'site-packages', 'Pods', 'target', 'dist'}
AUTO = re.compile(r'^auto[- ]?(sync|save|commit|backup)|automati(c|scher?) (backup|backstop|commit|sync)|^vault backup', re.I)
EXT = {'js': 'JavaScript', 'mjs': 'JavaScript', 'jsx': 'JavaScript', 'ts': 'TypeScript', 'tsx': 'TypeScript', 'py': 'Python', 'swift': 'Swift',
       'rs': 'Rust', 'go': 'Go', 'php': 'PHP', 'java': 'Java', 'kt': 'Kotlin', 'cs': 'C#', 'cpp': 'C++', 'cc': 'C++', 'c': 'C', 'rb': 'Ruby',
       'lua': 'Lua', 'luau': 'Luau', 'dart': 'Dart', 'vue': 'Vue', 'svelte': 'Svelte', 'html': 'HTML', 'css': 'CSS', 'sh': 'Shell',
       'ex': 'Elixir', 'scala': 'Scala', 'r': 'R', 'jl': 'Julia', 'zig': 'Zig', 'hs': 'Haskell', 'tf': 'HCL', 'qml': 'QML', 'sql': 'SQL'}


def run(*a):
    try:
        p = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def find_repos(roots, depth):
    found = set()
    for root in roots:
        root = os.path.abspath(os.path.expanduser(root))
        for path, dirs, files in os.walk(root):
            if '.git' in dirs or '.git' in files:
                g = run('git', '-C', path, 'rev-parse', '--git-common-dir')
                if g:
                    found.add(os.path.realpath(os.path.join(path, g.strip())))
            level = path[len(root):].count(os.sep)
            dirs[:] = [] if level >= depth else [d for d in dirs if d not in SKIP and not d.startswith('.')]
    return sorted(found)


def read_repo(g, year, me):
    git = ('git', '--git-dir=' + g)
    url = (run(*git, 'config', '--get', 'remote.origin.url') or '').strip()
    m = re.search(r'([^/:]+/[^/]+?)(?:\.git)?/?$', url)
    slug = m[1] if m else None
    top = os.path.basename(os.path.dirname(g) if os.path.basename(g) == '.git' else re.sub(r'\.git$', '', g))
    log = run(*git, 'log', '--exclude=refs/stash', '--all', f'--since={year - 1}-12-30',
              '--format=%H%x1f%at%x1f%ae%x1f%P%x1f%an%x1f%s') or ''
    every = [p for p in (l.split('\x1f', 5) for l in log.splitlines()) if len(p) == 6]
    people = C.Counter((p[4].strip().lower(), p[2].lower()) for p in every)
    rows = [p[:4] + p[5:] for p in every if p[2].lower() in me]
    old = bool(rows) and any((run(*git, 'log', '--exclude=refs/stash', '--all', '-1', '--format=%H', '--fixed-strings', '--author=' + e,
                                  f'--until={year - 1}-12-31T23:59:59') or '').strip() for e in me)
    lang = ''
    if rows:
        exts = C.Counter(EXT.get(f.rsplit('.', 1)[-1].lower()) for f in (run(*git, 'ls-tree', '-r', '--name-only', 'HEAD') or '').splitlines() if '.' in f)
        exts.pop(None, None)
        lang = exts.most_common(1)[0][0] if exts else ''
    return dict(key=(slug or g).lower(), slug=slug, name=slug.split('/')[1] if slug else top, rows=rows, old=old, lang=lang, people=people)


def github(year):
    login = (run('gh', 'api', 'user', '-q', '.login') or '').strip()
    if not login:
        return None
    repos = json.loads(run('gh', 'repo', 'list', '--limit', '1000', '--json',
                           'name,nameWithOwner,isPrivate,isFork,description,primaryLanguage,createdAt,pushedAt') or '[]')
    span = f'{year}-01-01..{year}-12-31'

    def count(q):
        v = run('gh', 'api', '-X', 'GET', 'search/issues', '-f', f'q=author:{login} {q}', '-q', '.total_count')
        return int(v) if v and v.strip().isdigit() else 0
    q = ('query($a:DateTime!,$b:DateTime!){viewer{contributionsCollection(from:$a,to:$b){contributionCalendar{totalContributions}}}}')
    contrib = run('gh', 'api', 'graphql', '-f', 'query=' + q, '-f', f'a={year}-01-01T00:00:00Z', '-f', f'b={year}-12-31T23:59:59Z',
                  '-q', '.data.viewer.contributionsCollection.contributionCalendar.totalContributions')
    return dict(login=login, repos=repos, contrib=int(contrib or 0), issues=count(f'is:issue created:{span}'), closed=count(f'is:issue closed:{span}'),
                prs=count(f'is:pr created:{span}'), merged=count(f'is:pr merged:{span}'))


def remote_commits(repo, login, year):
    out = run('gh', 'api', '--paginate', f'repos/{repo["nameWithOwner"]}/commits?author={login}&since={year - 1}-12-30T00:00:00Z&per_page=100',
              '-q', '.[]|[.sha,.commit.author.date,(.parents|length),(.commit.message|split("\\n")[0])]|@json') or ''
    rows = []
    for l in out.splitlines():
        sha, date, parents, subj = json.loads(l)
        t = D.datetime.fromisoformat(date.replace('Z', '+00:00')).timestamp()
        rows.append([sha, str(int(t)), '', ' '.join(['x'] * parents), subj])
    return dict(key=repo['nameWithOwner'].lower(), slug=repo['nameWithOwner'], name=repo['name'], rows=rows, old=repo['createdAt'][:4] < str(year), lang='')


def model_name(k):
    k = re.sub(r'^claude-|-\d{8}$|-latest$', '', re.sub(r'-\d{8}$', '', k))
    m = re.fullmatch(r'([a-z]+)-(\d+)(?:-(\d+))?', k)
    if m:
        return f'{m[1].title()} {m[2]}' + (f'.{m[3]}' if m[3] else '')
    m = re.fullmatch(r'(\d+)(?:-(\d+))?-([a-z]+)', k)
    return f'{m[3].title()} {m[1]}' + (f'.{m[2]}' if m[2] else '') if m else k


def claude(home, year, commits):
    """Aggregates only. No prompt text leaves this function except one short, frequently repeated message."""
    hp, wd, n, thanks, please, msgs, first = C.Counter(), C.Counter(), 0, 0, 0, C.Counter(), None
    try:
        lines = open(os.path.join(home, 'history.jsonl'), encoding='utf-8', errors='replace')
    except OSError:
        lines = []
    for l in lines:
        try:
            j = json.loads(l)
            t, s = D.datetime.fromtimestamp(j['timestamp'] / 1000), str(j.get('display') or '').strip().lower()
        except (ValueError, KeyError, TypeError):
            continue
        if t.year != year:
            continue
        n += 1; hp[t.hour] += 1; wd[t.isoweekday()] += 1
        first = min(first or t.date(), t.date())
        thanks += bool(re.search(r'\b(thanks|thank you|thx|danke|merci|gracias)\b', s))
        please += bool(re.search(r"\b(please|pls|bitte|s'il te plaît|por favor)\b", s))
        s = re.sub(r"[^\w' ]", '', s) if s[:1] != '/' else ''
        # Short letters-only messages; longer ones could contain something private
        if 2 <= len(s) <= 22 and not re.search(r'[\d_]', s):
            msgs[s.strip()] += 1
    r = {}
    if n >= 20:
        top = [m for m in msgs.most_common(5) if m[1] >= 5]
        r.update(prompts=n, hp=[hp[i] for i in range(24)], peak=hp.most_common(1)[0][0], day=wd.most_common(1)[0][0], thanks=thanks, please=please,
                 msgs=top, since=first.isoformat(), hc=[sum(c['h'] == i and c['d'] >= first.isoformat() for c in commits) for i in range(24)])
    try:
        st = json.load(open(os.path.join(home, 'stats-cache.json'), encoding='utf-8'))
        act = [a for a in st.get('dailyActivity', []) if a['date'][:4] == str(year)]
        if act:
            r.update(tools=sum(a.get('toolCallCount', 0) for a in act), sfrom=act[0]['date'], sto=act[-1]['date'])
        mu = st.get('modelUsage') or {}
        # modelUsage has no dates, so it only counts when all usage falls into this year
        if act and mu and str(st.get('firstSessionDate', ''))[:4] == str(year) and str(st.get('lastComputedDate', year))[:4] == str(year):
            out = C.Counter()
            for k, v in mu.items():
                out[model_name(k)] += v.get('outputTokens', 0)
            total = sum(v.get(k, 0) for v in mu.values() for k in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'))
            if sum(out.values()):
                r.update(out=sum(out.values()), total=total, cache=round(100 * sum(v.get('cacheReadInputTokens', 0) for v in mu.values()) / total),
                         models=[[k, round(100 * v / sum(out.values()))] for k, v in out.most_common(5) if v * 200 >= sum(out.values())])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return r or None


def awards(ps, commits):
    by = C.defaultdict(list)
    for c in commits:
        by[c['p']].append(c)
    won, res = set(), []

    def give(kind, score, least, text):
        best = max((p for p in ps if p['id'] not in won), key=lambda p: (score(p), p['n']), default=None)
        if best and score(best) >= least:
            won.add(best['id']); res.append(dict(k=kind, name=best['name'], **text(best)))
    share = lambda p, f: sum(map(f, by[p['id']])) / p['n'] if p['n'] >= 20 else 0
    peak = lambda p: C.Counter(c['d'] for c in by[p['id']]).most_common(1)[0]
    months = lambda p: len({c['d'][:7] for c in by[p['id']]})
    give('year', lambda p: p['n'], 1, lambda p: dict(n=p['n'], m=months(p)))
    give('new', lambda p: 0 if p['old'] else p['n'], 10, lambda p: dict(n=p['n'], d=p['first']))
    give('ever', months, 3, lambda p: dict(n=p['n'], m=months(p)))
    give('night', lambda p: share(p, lambda c: c['h'] < 5), .1, lambda p: dict(n=round(100 * share(p, lambda c: c['h'] < 5))))
    give('weekend', lambda p: share(p, lambda c: c['w'] > 5), .3, lambda p: dict(n=round(100 * share(p, lambda c: c['w'] > 5))))
    give('sprint', lambda p: peak(p)[1], 10, lambda p: dict(n=peak(p)[1], d=peak(p)[0]))
    return res


def build(sources, a, gh, home, today):
    """Turns raw commits into the data object of the page."""
    drop, hide = {x.lower() for x in a.exclude}, [x.lower() for x in a.hide]
    alias = dict(x.split('=', 1) for x in a.alias)
    info = {r['nameWithOwner'].lower(): r for r in (gh or {}).get('repos', [])}
    seen, twin, commits, merges, auto, projects = set(), set(), [], 0, 0, {}
    names = {s['name'].lower() for s in sources}
    unknown = [x for x in [*drop, *hide, *map(str.lower, alias)] if x not in names]
    if unknown:
        sys.exit('No project with this name: ' + ', '.join(unknown))
    for s in sources:
        if s['name'].lower() in drop:
            continue
        for sha, at, _, parents, subj in s['rows']:
            t = D.datetime.fromtimestamp(int(at))
            if t.year != a.year or t.date() > today or sha in seen:
                continue
            seen.add(sha)
            if len(parents.split()) > 1:
                merges += 1; continue
            if (at, subj) in twin:  # rebased or cherry-picked copy
                continue
            twin.add((at, subj))
            if AUTO.search(subj):
                auto += 1; continue
            commits.append(dict(p=s['key'], d=t.date().isoformat(), h=t.hour, w=t.isoweekday()))
        p = projects.setdefault(s['key'], dict(id=s['key'], raw=s['name'], old=False, lang=''))
        p['old'] |= s['old']; p['lang'] = p['lang'] or s['lang']
    if not commits:
        sys.exit(f'No commits by you found in {a.year}. Check the folders and add your commit address with --email.')
    lower = {k.lower(): v for k, v in alias.items()}
    ps = []
    for k, p in projects.items():
        ds = sorted(c['d'] for c in commits if c['p'] == k)
        if not ds:
            continue
        g = info.get(k, {})
        low = p['raw'].lower()
        secret = low in hide or a.hide_private and (g.get('isPrivate') or k not in info)
        p.update(n=len(ds), first=ds[0], last=ds[-1], private=bool(g.get('isPrivate', k not in info)), secret=secret and low not in lower,
                 desc='' if secret or low in lower else g.get('description') or '', lang=(g.get('primaryLanguage') or {}).get('name') or p['lang'])
        ps.append(p)
    ps.sort(key=lambda p: (-p['n'], p['raw']))
    i = 0
    for p in ps:
        i += p['secret']
        p['name'] = lower.get(p['raw'].lower()) or (f'{"Geheimprojekt" if a.lang == "de" else "Secret project"} {i}' if p['secret'] else p['raw'])
    days = C.Counter(c['d'] for c in commits)
    ds = sorted(map(D.date.fromisoformat, days))
    best = cur = (ds[0], 1)
    for x, y in zip(ds, ds[1:]):
        cur = (cur[0], cur[1] + 1) if (y - x).days == 1 else (y, 1)
        best = max(best, cur, key=lambda z: z[1])
    live = (today - (best[0] + D.timedelta(best[1] - 1))).days <= 1
    rec, rn = days.most_common(1)[0]
    hour, hn = C.Counter(c['h'] for c in commits if c['d'] == rec).most_common(1)[0]
    born = C.defaultdict(list)
    for p in ps:
        if not p['old']:
            born[p['first']].append(p['name'])
    nd = max(born, key=lambda d: len(born[d]), default=None)
    langs = C.Counter(p['lang'] for p in ps if p['lang'])
    # Race: running totals per week, everyone who was ever in the top seven
    weeks = [min(ds[0] + D.timedelta(7 * i), ds[-1]).isoformat() for i in range((ds[-1] - ds[0]).days // 7 + 2)]
    idx = {p['id']: C.Counter(c['d'] for c in commits if c['p'] == p['id']) for p in ps}
    cum = {k: [sum(n for d, n in v.items() if d <= w) for w in weeks] for k, v in idx.items()}
    keep = [p for p in ps if any(cum[p['id']][i] and sum(cum[q['id']][i] > cum[p['id']][i] for q in ps) < 7 for i in range(len(weeks)))][:16]
    wk = C.Counter(c['w'] for c in commits)
    mon = C.Counter(int(c['d'][5:7]) for c in commits)
    g = gh and dict(contrib=gh['contrib'], issues=gh['issues'], closed=gh['closed'], prs=gh['prs'], merged=gh['merged'],
                    repos=len(gh['repos']), priv=sum(r['isPrivate'] for r in gh['repos']))
    return dict(lang=a.lang, name=a.name, year=a.year, until=today.isoformat(), total=len(commits), auto=auto, merges=merges, days=days, active=len(days),
                months=[mon[m] for m in range(1, 13)], week=[wk[i] for i in range(1, 8)], streak=dict(n=best[1], d=best[0].isoformat(), live=live),
                rec=dict(d=rec, n=rn, h=hour, hn=hn), born=dict(d=nd, names=born[nd]) if nd and len(born[nd]) >= 3 else None,
                langs=langs.most_common(7), langn=len(langs), top=[[p['name'], p['n']] for p in ps[:7]],
                race=dict(weeks=weeks, names=[p['name'] for p in keep], cum=[cum[p['id']] for p in keep]), awards=awards(ps, commits), gh=g,
                claude=claude(home, a.year, commits) if home else None,
                projects=[{k: p[k] for k in ('name', 'desc', 'lang', 'n', 'first', 'last')} for p in ps]), ps


def render(data, out):
    t = open(os.path.join(HERE, '..', 'template.html'), encoding='utf-8').read()
    title = f'{data["name"]} {data["year"]}' if data['name'] else f'{"Mein Jahr" if data["lang"] == "de" else "My year in code"} {data["year"]}'
    js = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    vals = {'__TITLE__': html.escape(title), '__LANG__': data['lang'], '__DATA__': js}
    t = re.sub('|'.join(vals), lambda m: vals[m[0]], t)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(t)


def main(argv=None):
    now = D.date.today()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('folders', nargs='*', default=['.'], help='folders to search for git repos (default: current folder)')
    p.add_argument('--year', type=int, default=now.year if now.month > 1 else now.year - 1)
    p.add_argument('--lang', choices=['en', 'de'], default='en')
    p.add_argument('--name', default='', help='your name for the title')
    p.add_argument('--email', action='append', default=[], help='another address you commit with (repeatable)')
    p.add_argument('--exclude', action='append', default=[], metavar='PROJECT', help='leave a project out (repeatable)')
    p.add_argument('--hide', action='append', default=[], metavar='PROJECT', help='count a project but hide its name (repeatable)')
    p.add_argument('--hide-private', action='store_true', help='hide the names of all projects that are not public on your GitHub account')
    p.add_argument('--alias', action='append', default=[], metavar='PROJECT=NAME', help='show another name (repeatable)')
    p.add_argument('--no-messages', action='store_true', help='do not show your most repeated short prompts')
    p.add_argument('--no-github', action='store_true'); p.add_argument('--no-claude', action='store_true')
    p.add_argument('--depth', type=int, default=5); p.add_argument('--out')
    a = p.parse_args(argv)
    if any('=' not in x for x in a.alias):
        p.error('--alias needs PROJECT=NAME')
    for f in a.folders:
        if not os.path.isdir(os.path.expanduser(f)):
            p.error(f'folder not found: {f}')
    if run('git', '--version') is None:
        sys.exit('git was not found.')
    a.out = a.out or f'year-on-vinyl-{a.year}.html'
    gits = find_repos(a.folders, a.depth)
    gh = None if a.no_github else github(a.year)
    me = {e.lower() for e in a.email}
    for args in [('git', 'config', '--global', 'user.email')] + [('git', '--git-dir=' + g, 'config', 'user.email') for g in gits]:
        me.add((run(*args) or '').strip().lower())
    me.discard('')
    if gh:
        uid = (run('gh', 'api', 'user', '-q', '.id') or '').strip()
        me |= {f'{gh["login"]}@users.noreply.github.com'.lower(), f'{uid}+{gh["login"]}@users.noreply.github.com'.lower()}
    with cf.ThreadPoolExecutor(8) as ex:
        src = list(ex.map(lambda g: read_repo(g, a.year, me), gits))
        if gh:
            have = {s['key'] for s in src}
            rest = [r for r in gh['repos'] if r['nameWithOwner'].lower() not in have and (r['pushedAt'] or '')[:4] >= str(a.year)]
            src += ex.map(lambda r: remote_commits(r, gh['login'], a.year), rest)
    # Same author name, unknown address: probably an old or second address of the same person
    people = sum((s.get('people', C.Counter()) for s in src), C.Counter())
    mine = {n for n, e in people if e in me and n}
    others = C.Counter()
    for (n, e), k in people.items():
        if n in mine and e not in me:
            others[e] += k
    home = None if a.no_claude else os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')
    data, ps = build(src, a, gh, home, min(now, D.date(a.year, 12, 31)))
    if a.no_messages and data['claude']:
        data['claude'].pop('msgs', None)
    render(data, a.out)
    print(f'{data["total"]} commits, {len(ps)} projects, {data["active"]} active days in {a.year}')
    print(f'Left out: {data["auto"]} automatic commits, {data["merges"]} merges. GitHub: {"yes" if gh else "no"}. Claude Code: {"yes" if data["claude"] else "no data"}.')
    print('Addresses counted as you: ' + ', '.join(sorted(me)))
    for e, k in others.most_common(8):
        print(f'NOT COUNTED, same author name: {e} ({k} commits before removing duplicates). If this is you, add --email {e}')
    print('Projects as shown on the page (commits, visibility, name):')
    for x in ps:
        print(f'  {x["n"]:>6}  {"private" if x["private"] else "public "}  {x["raw"]}' + (f'  ->  {x["name"]}' if x['name'] != x['raw'] else ''))
    if data['claude'] and data['claude'].get('msgs'):
        print('Repeated prompts shown on the page: ' + ', '.join(m for m, _ in data['claude']['msgs']))
    print('Page: ' + os.path.abspath(a.out))


if __name__ == '__main__':
    main()
