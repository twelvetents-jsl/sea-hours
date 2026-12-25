import json, pathlib, re, shutil, tempfile, unittest, contextlib, io
import build as B, check, fetch
from bada import genrank, join, pages
from tests.fake_api import Server, result, run
ROOT = pathlib.Path(__file__).parent.parent
still = lambda s: None
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
hush = lambda: contextlib.redirect_stderr(io.StringIO())

class Api(unittest.TestCase):
    def test_new_weeks_only(self):
        with Server(weeks=['2026-12-13', '2026-12-20']) as s, tempfile.TemporaryDirectory() as t, quiet():
            env, folder = {'GENRANK_API_KEY': 'k1', 'GENRANK_API_BASE': s.base}, pathlib.Path(t) / 'weeks'
            self.assertEqual(fetch.main(env, folder), 0)
            self.assertEqual([p for p, _, _ in s.log].count('/runs'), 1); self.assertEqual(len(s.log), 1 + 2 * 3)   # /runs 한 번, 주마다 질문 셋
            path, q, auth = s.log[1]; self.assertEqual(auth, 'Bearer k1'); self.assertEqual(q['language'], ['ko']); self.assertEqual(q['week'], ['2026-12-13'])
            kept = (folder / '2026-12-20.json').read_text('utf8'); self.assertNotIn('response_text', kept); self.assertNotIn('Bearer', kept); self.assertEqual(json.loads(kept)['v'], genrank.VERSION)
            st = json.loads((pathlib.Path(t) / 'status.json').read_text('utf8')); self.assertTrue(st['ok']); self.assertEqual((st['latest'], st['new']), ('2026-12-20', ['2026-12-13', '2026-12-20']))
            self.assertEqual(fetch.main(env, folder), 0); self.assertEqual(len(s.log), 8)    # 다시 부르면 /runs 한 번뿐이다. 받은 주는 다시 받지 않는다
            self.assertEqual(json.loads((pathlib.Path(t) / 'status.json').read_text('utf8'))['new'], [])
    def test_old_shape_is_fetched_again(self):
        with Server() as s, tempfile.TemporaryDirectory() as t, quiet():
            folder = pathlib.Path(t) / 'weeks'; folder.mkdir(); (folder / '2026-12-20.json').write_text('{"week": "2026-12-20", "questions": []}', 'utf8')
            self.assertEqual(fetch.main({'GENRANK_API_KEY': 'k', 'GENRANK_API_BASE': s.base}, folder), 0); self.assertEqual(len(json.loads((folder / '2026-12-20.json').read_text('utf8'))['questions']), 3)
    def test_only_finished_full_runs(self):
        runs = [run('2026-12-27', status='running'), run('2026-12-20'), run('2026-12-13', total=3), run('2026-12-06', scope='regional'), run('2026-11-29')]
        with Server(runs=runs) as s: self.assertEqual(genrank.weeks_done('k', base=s.base, wait=still), ['2026-12-20', '2026-11-29'])
    def test_question_not_measured_that_week(self):
        with Server(missing=['beaches-families-ko']) as s:
            w = genrank.week('k', '2026-12-20', base=s.base, wait=still); self.assertEqual([q['slug'] for q in w['questions']], genrank.QUESTIONS[:2]); self.assertEqual(len(s.log), 3)
    def test_retry_then_ok(self):
        with Server([429, 503]) as s: genrank.weeks_done('k', base=s.base, wait=still); self.assertEqual(len(s.log), 3)
    def test_stop_at_once(self):
        with Server([401]) as s:
            with self.assertRaisesRegex(genrank.Unavailable, '401'): genrank.weeks_done('k', base=s.base, wait=still)
            self.assertEqual(len(s.log), 1)
        with Server([429, 429], quota=True) as s:
            with self.assertRaises(genrank.Unavailable): genrank.weeks_done('k', base=s.base, wait=still)
            self.assertEqual(len(s.log), 1)
    def test_failure_is_written_down(self):
        with Server([401]) as s, tempfile.TemporaryDirectory() as t, hush():
            self.assertEqual(fetch.main({'GENRANK_API_KEY': 'k', 'GENRANK_API_BASE': s.base}, pathlib.Path(t) / 'weeks'), 1)
            st = json.loads((pathlib.Path(t) / 'status.json').read_text('utf8')); self.assertFalse(st['ok']); self.assertIn('401', st['why']); self.assertIsNone(st['latest'])
    def test_no_key(self):
        with tempfile.TemporaryDirectory() as t, hush():
            self.assertEqual(fetch.main({}, pathlib.Path(t) / 'weeks'), 2); self.assertFalse(json.loads((pathlib.Path(t) / 'status.json').read_text('utf8'))['ok'])
    def test_quotes_are_in_the_answers(self):
        with Server() as s, tempfile.TemporaryDirectory() as t, quiet():
            folder = pathlib.Path(t) / 'weeks'; fetch.main({'GENRANK_API_KEY': 'k', 'GENRANK_API_BASE': s.base}, folder)
            seen, bad, _ = check.check('k', folder, base=s.base, wait=still); self.assertGreater(seen, 20); self.assertEqual(bad, 0)
            f = folder / '2026-12-20.json'; w = json.loads(f.read_text('utf8')); w['questions'][0]['beaches'][0]['line'] = '답에 없는 글'; f.write_text(json.dumps(w, ensure_ascii=False), 'utf8')
            seen2, bad2, missing = check.check('k', folder, base=s.base, wait=still); self.assertEqual((seen2, bad2), (seen, 1)); self.assertEqual(missing[0][:2], ['2026-12-20', genrank.QUESTIONS[0]])
    def test_said_as_written(self):
        self.assertEqual(genrank.said('- **충남 대천해수욕장**: 서해안에서 가장 무난한 해변입니다.', '대천해수욕장'), '충남 대천해수욕장: 서해안에서 가장 무난한 해변입니다.')
        self.assertEqual(genrank.said('**노가리해변**은 바다 앞에 큰 송전탑이 보입니다.', '노가리해변'), '노가리해변은 바다 앞에 큰 송전탑이 보입니다.')
    def test_said_prefers_a_sentence(self):
        t = '### 1. 강원 강릉 - 경포해변\n- 넓은 백사장과 솔숲이 이어집니다.\n### 2. 속초해변\n속초해변은 시내에서 가깝습니다.\n### 3. 낙산해수욕장\n- 속초해변보다 한적합니다.\n| 대천해수욕장 | 머드 축제 | 가족 여행 |'
        self.assertEqual(genrank.said(t, '경포해변', ['속초해변', '낙산해수욕장']), '넓은 백사장과 솔숲이 이어집니다.')      # 이름만 적은 제목 줄뿐이면 바로 아랫줄
        self.assertEqual(genrank.said(t, '속초해변', ['경포해변', '낙산해수욕장']), '속초해변은 시내에서 가깝습니다.')        # 문장으로 된 줄이 먼저
        self.assertEqual(genrank.said(t, '낙산해수욕장', ['경포해변', '속초해변']), '')                                 # 아랫줄에 다른 해변 이름이 있으면 쓰지 않는다
        self.assertEqual(genrank.said(t, '대천해수욕장'), '대천해수욕장 머드 축제 가족 여행')                                         # 문장이 없으면 이름이 든 줄 그대로; self.assertEqual(genrank.said(t, '없는해변'), ''); self.assertEqual(genrank.said(None, '경포해변'), '')
    def test_said_starts_at_its_own_sentence(self):
        two = '노가리해변은 송전탑이 보이는 곳이에요. 다른 후보로는 강원 원평해수욕장이 있습니다. 다만 한적함은 때에 따라 다릅니다.'
        self.assertEqual(genrank.said(two, '원평해수욕장'), '다른 후보로는 강원 원평해수욕장이 있습니다. 다만 한적함은 때에 따라 다릅니다.'); self.assertEqual(genrank.said(two, '노가리해변'), two)
        self.assertEqual(genrank.said('수온은 3.5도 낮습니다. 물이 맑은 곳은 김녕해수욕장입니다.', '김녕해수욕장'), '물이 맑은 곳은 김녕해수욕장입니다.')
    def test_digest(self):
        d = genrank.digest(result(genrank.QUESTIONS[0])); self.assertEqual((d['answers'], d['tide'], d['tw']), (9, 1, [2])); self.assertTrue(all(len(b['line']) <= 90 for b in d['beaches']))

class Data(unittest.TestCase):
    def test_tables(self):
        ports = {p['name']: p for p in join.load('stations.json')}; bs = join.load('beaches.json')
        self.assertEqual(len({b['id'] for b in bs}), len(bs)); names = [genrank.plain(n) for b in bs for n in {genrank.plain(x) for x in [b['name'], *b['also']]}]
        self.assertEqual(len(names), len(set(names)), [n for n in names if names.count(n) > 1])
        for b in bs:
            self.assertIn(b['port'], ports); self.assertTrue(33 < b['lat'] < 38.7 and 125.9 < b['lon'] < 129.6, b)
            self.assertLessEqual(b['km'], 40 if join.spring(ports[b['port']]) >= 50 else 45, b)   # 물때를 따지는 바다는 기준항이 40km 안. 사리에도 50cm 안 되게 움직이는 동해는 기준항이 드물어 45km 까지 둔다
        same = {c: [b['name'] for b in v] for c, v in join.Names(bs).cores.items() if len(v) > 1}; self.assertFalse(same)   # 알맹이가 같은 해변이 둘이면 이름만으로는 가릴 수 없다
    def test_names(self):
        N = join.Names(join.load('beaches.json')); f = lambda n: (N.find(n) or {}).get('id')
        for name, want in [('대천해수욕장', 'daecheon'), ('충남 보령 대천 해변', 'daecheon'), ('강원도 강릉시 안목해수욕장', 'anmok'), ('안목해변(강릉)', 'anmok'), ('부산 송정해수욕장', 'songjeong'),
                           ('여수 개도 청석포해수욕장', 'cheongseokpo'), ('인천 왕산해변', 'wangsan'),
                           ('송정해수욕장', 'songjeong'), ('강릉 송정해변', 'songjeong-gangneung'), ('송정해변(강릉)', 'songjeong-gangneung'), ('강원 강릉시 송정해수욕장', 'songjeong-gangneung'),
                           ('동호해변', 'dongho'), ('고창 동호해수욕장', 'dongho'), ('양양 동호해변', 'dongho-yangyang'), ('부산 해운대 해변', 'haeundae'),
                           ('제주 대천해수욕장', None), ('제주 송정해변', None), ('없는해변', None), ('해운대 시장', None)]:
            self.assertEqual(f(name), want, name)
    def test_same_name_two_places(self):
        N = join.Names(join.load('beaches.json')); b = N.find('송정해수욕장'); f = lambda line, name='송정해수욕장', b=b: N.near(b, name, line)['id']
        self.assertEqual(f('강릉에서는 경포해변·강문해변·안목해변·정동진해수욕장·송정해수욕장을 추천해요.'), 'songjeong-gangneung')
        self.assertEqual(f('부산 지역에서는 광안리 해변이나 송정해수욕장 등 다양한 해변에서 가족 단위 활동을 즐길 수 있습니다.'), 'songjeong')
        for line in ['송정해수욕장: 해운대나 광안리에 비해 상대적으로 한적하며', '강릉보다 가까운 곳', '', None]: self.assertEqual(f(line), 'songjeong', line)   # 이름 앞에 지역 말이 없으면 그대로
        self.assertEqual(f('강릉 안목해변과 달리 부산 송정 해수욕장은 서핑으로 유명합니다.', '부산 송정 해수욕장'), 'songjeong')                              # 지역을 붙여 적은 이름은 건드리지 않는다
        self.assertEqual(f('부산에서는 송정해변', '송정해변(강릉)', N.find('송정해변(강릉)')), 'songjeong-gangneung')
        self.assertEqual(f('강릉보다 부산송정해수욕장이 가깝습니다.', '부산송정해수욕장'), 'songjeong')
        self.assertEqual(f('강릉에서는 송정해수욕장', '송정해수욕장 (부산)'), 'songjeong')
        self.assertEqual(N.near(N.find('대천해수욕장'), '대천해수욕장', '강릉에서는 대천해수욕장')['id'], 'daecheon')                                       # 이름이 한 곳뿐이면 그대로
        one = lambda n: {'questions': [{'slug': 'q', 'answers': 9, 'tide': 0, 'beaches': [{'name': '동호해변', 'n': n, 'who': list(range(n)), 'line': '한적한 해수욕장은 동해 한섬해변 , 양양 동호해변 , 고흥 남열해돋이해수욕장', 'by': 'm', 'slug': 's'}]}]}
        self.assertEqual([r['id'] for r in join.attach(one(1))[0]], ['dongho-yangyang']); self.assertEqual([r['id'] for r in join.attach(one(2))[0]], ['dongho'])   # 여러 답이 적었으면 한 줄로는 가를 수 없다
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
    def test_past(self):
        ans = lambda text, *names: {'model_id': 'm0', 'status': 'ok', 'response_text': text, 'entities': [{'id': n, 'slug': n, 'name': n} for n in names]}
        wk = lambda d, *rs: {'week': d, 'questions': [genrank.digest({'question': {'slug': 'q', 'text': ''}, 'week_start': d, 'models': [], 'responses': list(rs)})]}
        P = join.past([wk('2026-12-20', ans('물때를 보고 가세요', '을왕리해수욕장'), ans('모래가 곱습니다', '을왕리해수욕장', '속초해수욕장'), ans('조용합니다', '속초해수욕장')),
                       wk('2026-12-13', ans('썰물에 갯벌이 드러납니다', '속초해수욕장'))])
        self.assertEqual([p['week'] for p in P], ['2026-12-13', '2026-12-20'])                                   # 옛 주부터
        self.assertEqual([(p['answers'], p['tide'], p['need'], p['told']) for p in P], [(1, 1, 0, 0), (3, 1, 2, 1)])   # 을왕리를 권한 답 둘 가운데 하나만 물때를 적었다
        self.assertEqual(P[1]['ids'], {'eurwangni', 'sokcho'})

class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); root = pathlib.Path(cls.t.name); w = root / 'w'; w.mkdir()
        for d, k in (('2026-12-06', 1), ('2026-12-13', 2), ('2026-12-20', 3)):                                   # 옛 주에는 질문이 적어, 셋째 질문의 해변은 이번 주에만 나온다
            (w / f'{d}.json').write_text(json.dumps({'week': d, 'v': genrank.VERSION, 'questions': [genrank.digest(result(q, d)) for q in genrank.QUESTIONS[:k]]}, ensure_ascii=False), 'utf8')
        (root / 'status.json').write_text(json.dumps({'at': '2026-12-25', 'ok': True, 'why': '', 'new': [], 'latest': '2026-12-20'}), 'utf8')
        cls.w, cls.root, cls.out = w, root, root / 'o'
        with quiet():
            cls.made = B.build(w, cls.out, 'https://example.org/s', og=False, today='2026-12-25'); cls.none = B.build(root / 'x' / 'weeks', root / 'e', 'https://example.org/', og=False, today='2026-12-25')
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    text = staticmethod(lambda x: re.sub(r'<script.*?</script>|<style.*?</style>', '', x, flags=re.S))
    def test_heads_are_unique(self):
        for r in (r'<title>(.*?)</title>', r'name="description" content="(.*?)"', r'og:image" content="(.*?)"', r'canonical" href="(.*?)"'):
            v = [re.search(r, x)[1] for x in self.made.values()]; self.assertEqual(len(set(v)), len(v), r)
        self.assertFalse([p for p, x in self.made.items() if 'noindex' in x]); self.assertIn('noindex', (self.out / '404.html').read_text('utf8'))
    def test_first_html_has_content(self):
        x = self.text(self.made[''])
        for s in ('협재해수욕장', '물때를 적은 답은 1개', 'genrank.com/ko-kr">GenRank.com', '12월 20일 주', 'ko-kr/q/travel-beaches-best-general', '출처: GenRank.com</a>'): self.assertIn(s, x)
        self.assertIn('물때를 따지지 않아도 됩니다', self.made['sea/sokcho/'])
    @unittest.skipUnless(shutil.which('node'), 'node 가 있어야 물때를 미리 넣는다')
    def test_tide_is_in_first_html(self):
        x = self.text(self.made['sea/eurwangni/'])
        self.assertRegex(x, r'<p id="when"><b>.+?</b>부터 <b>.+?</b>까지 물이 들어와 있습니다</p>'); self.assertRegex(x, r'<p id="why">12월 \d+일 .요일\. 가장 높은 때는')
        self.assertEqual(len(re.findall(r'<li><button type="button" data-day="2026-12-(?:2[5-9]|3[01])"', x)), 7); self.assertEqual(x.count('aria-current="date"'), 1)
        self.assertRegex(x, r'<input id="day" type="date" value="2026-12-\d\d">')
        self.assertIn('해 떠 있는 동안 <b>아무 때나</b> 갑니다', self.made['sea/sokcho/'])
        home = self.text(self.made['']); self.assertIn('<h2 id="sath">12월 26일 토요일에 간다면</h2>', home); self.assertEqual(len(re.findall(r'<li data-id="[a-z0-9-]+"><a href="sea/[a-z0-9-]+/\?d=2026-12-26">', home)), 10)
        self.assertIn('토요일 아무 때나', self.made['q/travel-beaches-best-general/'])
    def test_without_node_it_still_builds(self):
        with quiet(): made = B.build(self.w, self.root / 'n', 'https://example.org/s', og=False, today='2026-12-25', pre=False)
        x = self.text(made['sea/eurwangni/']); self.assertIn('<ol id="week"></ol>', x); self.assertIn('<p id="when">을왕리해수욕장의 바닷물은 사리에', x); self.assertNotIn('id="sat"', made[''])
    def test_weeks_together(self):
        home = self.text(self.made[''])
        self.assertIn('세 주 동안 AI 답 54개, <br>물때를 적은 답은 3개', home); self.assertEqual(len(re.findall(r'<li style="--a:[\d.]+;--t:[\d.]+">', home)), 3); self.assertIn('<b>1/27</b><span>12.20</span>', home)
        self.assertIn('이번 주에만 나온 해변은', home); self.assertIn('지난 세 주 가운데 이번 주에만 AI 답에 나왔습니다.', self.made['sea/wangsan/']); self.assertIn('지난 세 주 내내 AI 답에 나왔습니다.', self.made['sea/eurwangni/'])
        self.assertIn('지난 세 주 가운데 2주 동안 AI 답에 나왔습니다.', self.made['sea/gimnyeong/'])
    def test_status_is_shown(self):
        self.assertIn('GenRank 자료 확인 12월 25일: 정상', self.made['']); self.assertIn('GenRank 자료 확인 12월 25일: 정상', self.made['range/'])
        bad = {'at': '2026-12-26', 'ok': False, 'why': '429 요청 한도 초과', 'new': [], 'latest': '2026-12-20'}
        with quiet(): made = B.build(self.w, self.root / 'b', 'https://example.org/s', og=False, today='2026-12-26', status=bad); none = B.build(self.root / 'x' / 'weeks', self.root / 'b2', 'https://example.org/', og=False, today='2026-12-26', status=bad)
        self.assertIn('새 자료를 받지 못했습니다(429 요청 한도 초과). 12월 20일 주 자료로 엽니다.', made['']); self.assertIn('협재해수욕장', made['']); self.assertIn('받아 둔 자료가 없어 물때 셈만 엽니다.', none[''])
    def test_one_response_is_enough(self):
        for p, x in self.made.items():
            self.assertNotIn('rel="stylesheet"', x, p); self.assertIn('<style>', x, p); self.assertIn('name="viewport" content="width=device-width,initial-scale=1"', x, p)
        self.assertIn('url(../../hahmlet.woff2)', self.made['sea/sokcho/']); self.assertIn('url(hahmlet.woff2)', self.made['']); self.assertIn('id="slow" hidden', self.made['']); self.assertIn('<noscript>', self.made[''])
        self.assertIn('"@type": "Beach"', self.made['sea/sokcho/']); self.assertIn('"@type": "WebSite"', self.made[''])
    def test_links_exist(self):
        for out, made in ((self.out, self.made), (self.root / 'e', self.none)):
            for p in made:
                f = out / p / 'index.html'
                for u in re.findall(r'(?:href|src)="([^"#]+)"', f.read_text('utf8')):
                    if u.startswith('http'): continue
                    u = u.split('?')[0]; t = (f.parent / u); t = t / 'index.html' if u.endswith('/') else t; self.assertTrue(t.exists(), f'{p} {u}')
    def test_empty(self): self.assertIn('AI가 권한 해변은 아직 없습니다', self.none['']); self.assertNotIn('AI가 권한 바다에', self.none[''])
    def test_no_key_leaks(self):
        for f in [*self.out.rglob('*.html'), *self.out.rglob('*.js'), *ROOT.glob('bada/*.py'), *ROOT.glob('bada/*.mjs'), ROOT / 'fetch.py', ROOT / 'build.py', ROOT / 'check.py']: self.assertNotRegex(f.read_text('utf8'), r'Bearer [A-Za-z0-9_-]{12,}|gr_[A-Za-z0-9]{12,}')

if __name__ == '__main__': unittest.main()
