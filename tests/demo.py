#!/usr/bin/env python3
"""Writes a demo page with invented data: python3 tests/demo.py [en|de] out.html"""
import datetime as D, json, os, random, sys, tempfile, types

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'year-on-vinyl', 'scripts'))
import build as B

PROJECTS = [('pocket-garden', 'Swift', 'Plant care reminders that know the weather', 1, 9), ('tidepool', 'Rust', 'A tiny embedded key-value store', 2, 7),
            ('museum-of-bugs', 'TypeScript', 'A gallery of the best bugs we ever shipped', 4, 6), ('dotfiles', 'Shell', '', 1, 1),
            ('synth-kitchen', 'TypeScript', 'Cook sounds in the browser', 6, 8), ('night-train', 'Python', 'Sleeper train search across Europe', 8, 10),
            ('paper-planes', 'Swift', 'A game about folding and wind', 9, 5), ('recipe-diff', 'Go', 'Version control for grandma’s recipes', 10, 3),
            ('tiny-weather', 'Go', 'Weather in your prompt', 10, 2), ('loud-clock', 'Python', 'An alarm clock with opinions', 10, 1)]


def make(lang, out):
    rnd, src, year = random.Random(7), [], 2025
    for name, lng, desc, month, weight in PROJECTS:
        rows, day = [], D.date(year, month, 3)
        while day <= D.date(year, 12, 20):
            busy = .22 * weight * (1 + day.month / 5) * (1.6 if day.weekday() in (1, 5) else .7)
            for i in range(int(rnd.expovariate(1 / busy)) if rnd.random() < .55 or day == D.date(year, month, 3) else 0):
                h = rnd.choice([0, 1, 2, 23, 22, 3]) if name == 'night-train' and rnd.random() < .6 else rnd.choice([9, 10, 11, 14, 15, 16, 17, 20, 21, 22])
                t = D.datetime(day.year, day.month, day.day, h, rnd.randrange(60), rnd.randrange(60))
                rows.append([f'{name}-{len(rows)}', str(int(t.timestamp())), '', 'x', f'{name} change {len(rows)}'])
            day += D.timedelta(1)
        src.append(dict(key='demo/' + name, name=name, rows=rows, old=name == 'dotfiles', lang=lng))
    gh = dict(contrib=412, issues=231, closed=188, prs=164, merged=151,
              repos=[dict(nameWithOwner='demo/' + p[0], description=p[2], isPrivate=i % 3 > 0, primaryLanguage={'name': p[1]}) for i, p in enumerate(PROJECTS)])
    with tempfile.TemporaryDirectory() as home:
        words = ['continue'] * 5 + ['looks good', 'try again', 'are you done', 'please fix the test', 'thanks', 'why', 'add a dark mode to the settings page']
        start = D.datetime(year, 5, 2)
        with open(os.path.join(home, 'history.jsonl'), 'w', encoding='utf-8') as f:
            for i in range(1400):
                t = start + D.timedelta(days=rnd.randrange(230), hours=rnd.choice([9, 10, 11, 14, 15, 16, 16, 20, 21, 21, 22]), minutes=rnd.randrange(60))
                f.write(json.dumps(dict(display=rnd.choice(words), timestamp=t.timestamp() * 1000)) + '\n')
        u = lambda o: dict(inputTokens=9000, outputTokens=o, cacheReadInputTokens=o * 180, cacheCreationInputTokens=o * 6)
        with open(os.path.join(home, 'stats-cache.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(firstSessionDate=f'{year}-05-02T08:00:00Z', lastComputedDate=f'{year}-12-20', dailyActivity=[dict(date=f'{year}-05-02', toolCallCount=9000), dict(date=f'{year}-12-20', toolCallCount=12400)],
                           modelUsage={'claude-opus-4-1-20250805': u(6200000), 'claude-sonnet-4-5-20250929': u(9100000), 'claude-3-5-haiku-20241022': u(700000)}), f)
        a = types.SimpleNamespace(year=year, lang=lang, name='Robin', exclude=[], hide=[], hide_private=False, alias=[])
        data, _ = B.build(src, a, gh, home, D.date(year, 12, 20))
    B.render(data, out)
    return data


if __name__ == '__main__':
    make(sys.argv[1] if len(sys.argv) > 2 else 'en', sys.argv[-1])
