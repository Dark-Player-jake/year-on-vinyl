import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import demo
B = demo.B


class Real(unittest.TestCase):
    """Runs the command line against throwaway git repos."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, 'claude'); os.mkdir(self.home)
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.path.join(self.tmp, 'gitconfig'), GIT_CONFIG_NOSYSTEM='1', CLAUDE_CONFIG_DIR=self.home)
        with open(self.env['GIT_CONFIG_GLOBAL'], 'w') as f:
            f.write('[user]\n name = Ada\n email = ada@example.com\n')
        self.a = self.repo('alpha')
        for i in range(12):
            self.commit(self.a, f'2025-03-{i + 1:02}T10:00:00', f'work {i}')

    def git(self, path, *a, **env):
        return subprocess.run(['git', '-C', path, *a], check=True, capture_output=True, text=True, env={**self.env, **env}).stdout

    def repo(self, name):
        p = os.path.join(self.tmp, 'code', name); os.makedirs(p); self.git(p, 'init', '-q', '-b', 'main'); return p

    def commit(self, path, when, msg, who='ada@example.com', name='Ada'):
        self.git(path, 'commit', '-q', '--allow-empty', '-m', msg, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when, GIT_AUTHOR_EMAIL=who, GIT_AUTHOR_NAME=name)

    def build(self, *a, ok=True):
        out = os.path.join(self.tmp, 'o.html')
        p = subprocess.run([sys.executable, B.__file__, os.path.join(self.tmp, 'code'), '--year', '2025', '--no-github', '--out', out, *a], capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        if not ok:
            return p.stderr
        self.page = open(out, encoding='utf-8').read()
        return json.loads(re.search(r'^const D=(\{.*?\}),DE=', self.page, re.M)[1]), p.stdout

    def test_counts_only_own_real_commits_once(self):
        self.commit(self.a, '2025-04-01T10:00:00', 'foreign', 'bob@example.com', 'Bob')
        self.commit(self.a, '2025-04-01T11:00:00', 'Auto-sync (turn end)')
        self.commit(self.a, '2024-12-31T23:00:00', 'last year')
        subprocess.run(['git', 'clone', '-q', self.a, os.path.join(self.tmp, 'code', 'copy')], check=True, env=self.env)
        self.git(self.a, 'worktree', 'add', '-q', os.path.join(self.tmp, 'code', 'tree'))
        self.git(self.a, 'checkout', '-q', '-b', 'rebased', 'HEAD~5')
        self.commit(self.a, '2025-03-12T10:00:00', 'work 11')
        d, _ = self.build()
        self.assertEqual((d['total'], d['auto'], d['streak']['n']), (12, 1, 12))
        self.assertEqual(sum(p['n'] for p in d['projects']), 12)
        self.assertFalse([x for x in d['awards'] if x['k'] == 'new'], 'has commits from last year')

    def test_reports_second_address(self):
        self.commit(self.a, '2025-04-02T10:00:00', 'old job', 'ada@old.example')
        d, out = self.build()
        self.assertEqual(d['total'], 12); self.assertIn('ada@old.example (1 commits', out)
        self.assertEqual(self.build('--email', 'ada@old.example')[0]['total'], 13)

    def test_hidden_names_never_reach_the_page(self):
        b = self.repo('top-secret-client'); self.commit(b, '2025-05-01T10:00:00', 'x')
        d, _ = self.build('--hide', 'top-secret-client')
        self.assertNotIn('top-secret', self.page); self.assertEqual(d['total'], 13)
        self.build('--alias', 'top-secret-client=Shop'); self.assertNotIn('top-secret', self.page); self.assertIn('Shop', self.page)
        self.assertEqual(self.build('--exclude', 'top-secret-client')[0]['total'], 12)
        self.build('--hide-private'); self.assertNotIn('alpha', self.page)
        self.assertIn('No project with this name', self.build('--hide', 'typo', ok=False))

    def test_names_cannot_inject_markup(self):
        self.build('--name', '</title><script>x()</script>', '--alias', 'alpha=</script><img src=x>')
        self.assertNotIn('<script>x()', self.page); self.assertNotIn('<img', self.page)

    def test_private_details_stay_out(self):
        with open(os.path.join(self.home, 'history.jsonl'), 'w') as f:
            for _ in range(30):
                f.write(json.dumps(dict(display='my password is hunter2', timestamp=1750000000000)) + '\n' + json.dumps(dict(display='go on', timestamp=1750000000000)) + '\nbroken\n')
        d, _ = self.build()
        self.assertEqual(d['claude']['msgs'], [['go on', 30]]); self.assertEqual(d['claude']['prompts'], 60)
        for s in ('hunter2', 'ada@example.com', 'work 3', self.tmp):
            self.assertNotIn(s, self.page)
        self.assertNotIn('msgs', self.build('--no-messages')[0]['claude'])

    def test_no_commits_is_an_error(self):
        self.assertIn('No commits', self.build('--year', '2020', ok=False))


class Small(unittest.TestCase):
    def test_model_names(self):
        for k, v in {'claude-opus-4-1-20250805': 'Opus 4.1', 'claude-3-5-sonnet-20241022': 'Sonnet 3.5', 'claude-opus-5-5': 'Opus 5.5', 'claude-sonnet-4-20250514': 'Sonnet 4', 'other': 'other'}.items():
            self.assertEqual(B.model_name(k), v)

    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_every_card_renders(self):
        with tempfile.TemporaryDirectory() as t:
            for lang in ('en', 'de'):
                p = os.path.join(t, lang + '.html')
                d = demo.make(lang, p)
                self.assertEqual(sum(d['days'].values()), sum(x['n'] for x in d['projects']))
                r = subprocess.run(['node', os.path.join(HERE, 'page.cjs'), p], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr + r.stdout)


if __name__ == '__main__':
    unittest.main()
