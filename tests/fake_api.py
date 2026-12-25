"""시험용 흉내 응답. 답 글은 시험을 위해 지었고 배포 자료로 쓰지 않는다."""
import http.server, json, threading, urllib.parse
from bada.genrank import QUESTIONS
NAMES = [['협재해수욕장', '을왕리해수욕장', '경포해변', '해운대 해수욕장', '꽃지해수욕장', '함덕해수욕장', '광안리해수욕장', '대천해수욕장', '속초해수욕장', '안목해변', '정동진', '중문색달해변'],
         ['김녕해수욕장', '기지포해수욕장', '자작도해수욕장', '변산해수욕장', '방죽포해수욕장', '화진해수욕장', '운여해변', '구조라해수욕장', '신두리해수욕장', '없는해변'],
         ['협재해수욕장', '대천해수욕장', '함덕해수욕장', '왕산해수욕장', '제부도', '몽산포해수욕장', '낙산해수욕장', '다대포해수욕장']]
TEXT = ['국내 여름 휴가지 해변 추천해줘', '시험 질문: 사람 적은 해변', '시험 질문: 아이와 갈 해변']

def result(slug, week='2026-12-20'):
    i = QUESTIONS.index(slug); rs = []
    for k in range(10):
        mine = [n for j, n in enumerate(NAMES[i]) if (k * 5 + j * 3) % 11 < 9 - j * .5]
        rs.append({'model_id': f'm{k % 3}', 'week_start': week, 'status': 'failed' if k == 9 else 'ok', 'citations': [], 'response_text': '\n'.join(f'{j + 1}. **{n}**: 시험용 문장, 모래가 곱습니다.' for j, n in enumerate(mine)) + ('\n썰물 시간을 확인하세요.' if k == 2 and i == 0 else ''),
                   'entities': [{'id': n, 'slug': 'x-' + n, 'name': n, 'rank': j + 1} for j, n in enumerate(mine)]})
    return {'question': {'id': slug, 'slug': slug, 'text': TEXT[i], 'status': 'active', 'categories': []}, 'week_start': week, 'models': [{'model_id': f'm{n}', 'name': f'시험 모델 {n}'} for n in range(3)], 'responses': rs, 'entities': []}

def run(week, total=900, status='completed', scope='national'):
    return {'week_start': week, 'status': status, 'scope': scope, 'questions_total': total}

class Server:
    """/runs 와 /questions/<slug>/results 를 흉내 낸다.
    codes: 앞에서부터 차례로 돌려줄 실패 코드. weeks: 측정이 끝난 주. missing: 그 주에 재지 않은 질문. runs: /runs 응답을 통째로 줄 때."""
    def __init__(self, codes=(), quota=False, weeks=('2026-12-20',), missing=(), runs=None):
        codes, log = list(codes), []; self.log = log
        runs = [run(w) for w in weeks] if runs is None else runs
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(s):
                u = urllib.parse.urlparse(s.path); q = urllib.parse.parse_qs(u.query); part = u.path.strip('/').split('/'); log.append((u.path, q, s.headers['Authorization']))
                code = codes.pop(0) if codes else 200
                if code != 200: body = {'code': 'QUOTA_EXCEEDED' if quota else 'X'}
                elif part == ['runs']: body = {'runs': runs}
                elif len(part) == 3 and part[0] == 'questions' and part[2] == 'results' and part[1] in QUESTIONS and part[1] not in missing: body = result(part[1], q['week'][0])
                else: code, body = 404, {'code': 'NOT_FOUND'}
                s.send_response(code); s.send_header('Retry-After', '1'); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(json.dumps(body).encode())
            def log_message(s, *a): pass
        self.s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=self.s.serve_forever, daemon=True).start(); self.base = f'http://127.0.0.1:{self.s.server_port}'
    def __enter__(self): return self
    def __exit__(self, *a): self.s.shutdown(); self.s.server_close()
