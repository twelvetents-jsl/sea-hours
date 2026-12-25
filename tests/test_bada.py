import json, pathlib, re, tempfile, unittest, contextlib, io
import build as B, fetch
from bada import genrank, join, pages
from tests.fake_api import Server, result
ROOT = pathlib.Path(__file__).parent.parent
still = lambda s: None

class Api(unittest.TestCase):
    def test_one_call_three_questions(self):
        with Server() as s, tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fetch.main({'GENRANK_API_KEY': 'k1', 'GENRANK_API_BASE': s.base}, pathlib.Path(t)), 0)
            self.assertEqual(len(s.log), 1); q, auth = s.log[0]
            self.assertEqual(auth, 'Bearer k1'); self.assertEqual(q['language'], ['ko']); self.assertEqual(len(q['slugs'][0].split(',')), 3)
            kept = next(pathlib.Path(t).glob('*.json')).read_text('utf8'); self.assertNotIn('response_text', kept); self.assertNotIn('Bearer', kept)
            self.assertEqual(fetch.main({'GENRANK_API_KEY': 'k1', 'GENRANK_API_BASE': s.base}, pathlib.Path(t)), 0)
    def test_retry_then_ok(self):
        with Server([429, 503]) as s: genrank.week('k', base=s.base, wait=still); self.assertEqual(len(s.log), 3)
    def test_stop_at_once(self):
        with Server([401]) as s:
            with self.assertRaisesRegex(genrank.Unavailable, '401'): genrank.week('k', base=s.base, wait=still)
            self.assertEqual(len(s.log), 1)
        with Server([429, 429], quota=True) as s:
            with self.assertRaises(genrank.Unavailable): genrank.week('k', base=s.base, wait=still)
            self.assertEqual(len(s.log), 1)
    def test_no_key(self):
        with contextlib.redirect_stderr(io.StringIO()): self.assertEqual(fetch.main({}, pathlib.Path('nowhere')), 2)
    def test_said_as_written(self):
        self.assertEqual(genrank.said('- **충남 대천해수욕장**: 서해안에서 가장 무난한 해변입니다.', '대천해수욕장'), '충남 대천해수욕장: 서해안에서 가장 무난한 해변입니다.')
        self.assertEqual(genrank.said('**노가리해변**은 바다 앞에 큰 송전탑이 보입니다.', '노가리해변'), '노가리해변은 바다 앞에 큰 송전탑이 보입니다.')
    def test_digest(self):
        d = genrank.digest(result(genrank.QUESTIONS[0])); self.assertEqual((d['answers'], d['tide']), (9, 1)); self.assertTrue(all(len(b['line']) <= 90 for b in d['beaches']))

class Data(unittest.TestCase):
    def test_tables(self):
        ports = {p['name'] for p in join.load('stations.json')}; bs = join.load('beaches.json')
        self.assertEqual(len({b['id'] for b in bs}), len(bs)); names = [genrank.plain(n) for b in bs for n in {genrank.plain(x) for x in [b['name'], *b['also']]}]
        self.assertEqual(len(names), len(set(names)), [n for n in names if names.count(n) > 1])
        for b in bs: self.assertIn(b['port'], ports); self.assertTrue(33 < b['lat'] < 38.7 and 125.9 < b['lon'] < 129.6, b); self.assertLessEqual(b['km'], 40)
    def test_attach(self):
        rows, unknown = join.attach({'questions': [genrank.digest(result(q)) for q in genrank.QUESTIONS]})
        self.assertEqual([u['name'] for u in unknown], ['없는해변']); h = next(b for b in rows if b['id'] == 'haeundae'); self.assertEqual(h['name'], '해운대해수욕장')
        self.assertGreater(join.spring(next(b for b in rows if b['id'] == 'eurwangni')['tide']), 40 * join.spring(next(b for b in rows if b['id'] == 'sokcho')['tide']) * .9)
    def test_one_answer_two_names(self):
        ans = lambda *names: {'model_id': 'm0', 'status': 'ok', 'response_text': '', 'entities': [{'id': n, 'slug': n, 'name': n} for n in names]}
        def n(*rs):
            rows, _ = join.attach({'questions': [genrank.digest({'question': {'slug': 'q', 'text': ''}, 'week_start': '2026-12-20', 'models': [], 'responses': list(rs)})]})
            return next(b for b in rows if b['id'] == 'daecheon')['said'][0]['n']
        self.assertEqual(n(ans('대천해수욕장', '대천')), 1); self.assertEqual(n(ans('대천해수욕장'), ans('대천')), 2)
        self.assertEqual(n(ans('대천해수욕장', '대천', '대천'), ans('대천'), ans('해운대해수욕장')), 2)
    def test_old_week_file(self):
        q = {'slug': 'q', 'answers': 3, 'beaches': [{'name': '대천해수욕장', 'n': 2, 'line': '', 'by': '', 'slug': 'a'}, {'name': '대천', 'n': 2, 'line': '', 'by': '', 'slug': 'b'}]}
        self.assertEqual(join.attach({'questions': [q]})[0][0]['said'][0]['n'], 3)

class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); w = pathlib.Path(cls.t.name) / 'w'; w.mkdir()
        (w / '2026-12-20.json').write_text(json.dumps({'week': '2026-12-20', 'questions': [genrank.digest(result(q)) for q in genrank.QUESTIONS]}, ensure_ascii=False), 'utf8')
        cls.out = pathlib.Path(cls.t.name) / 'o'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.made = B.build(w, cls.out, 'https://example.org/s', og=False); cls.none = B.build(pathlib.Path(cls.t.name) / 'x', pathlib.Path(cls.t.name) / 'e', 'https://example.org/', og=False)
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    def test_heads_are_unique(self):
        for r in (r'<title>(.*?)</title>', r'name="description" content="(.*?)"', r'og:image" content="(.*?)"', r'canonical" href="(.*?)"'):
            v = [re.search(r, x)[1] for x in self.made.values()]; self.assertEqual(len(set(v)), len(v), r)
        self.assertFalse([p for p, x in self.made.items() if 'noindex' in x])
    def test_first_html_has_content(self):
        x = re.sub(r'<script.*?</script>', '', self.made[''], flags=re.S)
        for s in ('협재해수욕장', '물때를 적은 답은 1개', 'genrank.com/ko-kr">GenRank.com', '12월 20일 주', 'ko-kr/q/travel-beaches-best-general'): self.assertIn(s, x)
        self.assertIn('물때를 따지지 않아도 됩니다', self.made['sea/sokcho/'])
    def test_links_exist(self):
        for p in self.made:
            f = self.out / p / 'index.html'
            for u in re.findall(r'(?:href|src)="([^"#]+)"', f.read_text('utf8')):
                if u.startswith('http'): continue
                t = (f.parent / u); t = t / 'index.html' if u.endswith('/') else t; self.assertTrue(t.exists(), f'{p} {u}')
    def test_empty(self): self.assertIn('AI가 권한 해변은 아직 없습니다', self.none['']); self.assertNotIn('AI가 권한 바다에', self.none[''])
    def test_no_key_leaks(self):
        for f in [*self.out.rglob('*.html'), *self.out.rglob('*.js'), *ROOT.glob('bada/*.py'), ROOT / 'fetch.py']: self.assertNotRegex(f.read_text('utf8'), r'Bearer [A-Za-z0-9_-]{12,}|gr_[A-Za-z0-9]{12,}')

if __name__ == '__main__': unittest.main()
