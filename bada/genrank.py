"""GenRank API v2 받기. 받은 답에서 해변 이름과 물때를 적었는지만 남긴다."""
import json, re, time, urllib.error, urllib.parse, urllib.request

BASE = 'https://www.genrank.com/api/v2'
SITE = 'https://www.genrank.com/ko-kr'
CATEGORY = 'places-travel-beaches'
QUESTIONS = ['travel-beaches-best-general', 'travel-beaches-best-general-2', 'beaches-families-ko']
TIDE = re.compile(r'물때|간조|만조|썰물|밀물|조수\s*간만|조석')
REASON = {400: '요청 값 오류', 401: '키 확인 필요', 403: '권한 없음', 404: '없는 질문', 429: '요청 한도 초과', 503: '점검 중'}


class Unavailable(Exception):
    pass


def call(path, key, base=BASE, wait=time.sleep, tries=4, missing_ok=False):
    req = urllib.request.Request(base + path, headers={'Authorization': 'Bearer ' + key, 'Accept': 'application/json', 'User-Agent': 'bada-time/1.0'})
    why = ''
    for n in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = json.load(r)
                if r.headers.get('X-RateLimit-Remaining') == '0':   # 이번 분에 쓸 수 있는 요청을 다 썼으면 다음 분까지 쉰다
                    left = int(r.headers.get('X-RateLimit-Reset') or 0) - time.time(); wait(min(61, max(1, left)))
                return body
        except urllib.error.HTTPError as e:
            if e.code == 404 and missing_ok: return None            # 그 주에 재지 않은 질문
            why = f'{e.code} {REASON.get(e.code, "응답 오류")}'
            try: code = json.load(e).get('code')
            except ValueError: code = None
            if code == 'QUOTA_EXCEEDED' or e.code not in (429, 500, 502, 503, 504):
                break
            after = e.headers.get('Retry-After') or ''
            wait(min(90, int(after) if after.isdigit() else n * 8))
        except OSError:
            why = '연결 실패'; wait(n * 4)
    raise Unavailable('GenRank 자료를 받지 못했습니다: ' + why)


def plain(name):
    return re.sub(r'[^0-9a-z가-힣]', '', re.sub(r'[(\[].*?[)\]]', '', name).lower())


SENT = re.compile(r'니다|어요|아요|해요|예요|에요|[가-힣]다[.\s]|[음함임됨][.\s]')   # 문장으로 끝맺은 줄


def tidy(line):
    """마크다운 표시를 걷어 낸 한 줄. 굵게 표시는 빈칸 없이 지운다. 「이름: 설명」이 「이름 : 설명」이 되지 않게"""
    line = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', line)
    return re.sub(r'\s+', ' ', re.sub(r'^\s*(?:[-•·]|\d+[.)])\s*', '', re.sub(r'[_#>|]+', ' ', re.sub(r'[*`]+', '', line)))).strip()


def from_name(line, k):
    """한 줄에 해변 여럿을 적었으면 이 이름이 든 문장부터 남긴다."""
    for m in re.finditer(r'\S.*?(?:[.!?](?=\s)|$)', line):
        if k in plain(m.group()): return line[m.start():]
    return line


def said(text, name, others=()):
    """답에서 이 해변을 말한 줄 하나, 적힌 그대로 90자까지.
    문장으로 된 줄이 먼저고, 그 줄에서는 이 이름이 든 문장부터 쓴다. 이름만 적은 제목 줄뿐이면 바로 아랫줄을 쓰되,
    그 줄에 다른 해변(others) 이름이 있으면 쓰지 않는다."""
    k = plain(name)
    if not k: return ''
    lines = [l for l in map(tidy, (text or '').splitlines()) if l]
    cut = lambda l: l if len(l) <= 90 else l[:89] + '…'
    full = lambda l: len(l) >= 45 or bool(SENT.search(l + ' '))
    named = [i for i, l in enumerate(lines) if k in plain(l)]
    for i in named:
        if len(lines[i]) > len(name) + 6 and full(lines[i]): return cut(from_name(lines[i], k))
    for i in named[:1]:
        below = lines[i + 1] if i + 1 < len(lines) else ''
        if below and full(below) and not any(plain(o) and plain(o) in plain(below) for o in others): return cut(below)
        if len(lines[i]) > len(name) + 6: return cut(lines[i])
    return ''


def digest(result):
    names = {m['model_id']: m['name'] for m in result.get('models', [])}
    answers = [r for r in result.get('responses', []) if r.get('status') != 'failed']
    found = {}
    for i, r in enumerate(answers):
        for e in r.get('entities', []):
            b = found.setdefault(e['id'], {'slug': e['slug'], 'name': e['name'], 'n': 0, 'who': [], 'line': '', 'by': ''})
            if i not in b['who']: b['who'].append(i); b['n'] += 1   # who: 이 이름을 적은 답의 번호. 같은 답은 한 번만 센다
            if not b['line']:
                b['line'] = said(r.get('response_text'), e['name'], [x['name'] for x in r.get('entities', []) if x['id'] != e['id']])
                b['by'] = names.get(r['model_id'], r['model_id']) if b['line'] else ''
    q = result['question']
    tw = [i for i, r in enumerate(answers) if TIDE.search(r.get('response_text') or '')]   # 물때를 적은 답의 번호
    return {'slug': q['slug'], 'text': q['text'], 'week': result['week_start'], 'answers': len(answers), 'tide': len(tw), 'tw': tw,
            'beaches': sorted(found.values(), key=lambda b: (-b['n'], b['name']))}


KEEP = 9      # 받아 두고 화면에 쓰는 주의 수(두 달쯤)
VERSION = 3   # 주 파일의 꼴. 2: 물때를 적은 답의 번호(tw)와 이름을 적은 답의 번호(who)가 있다. 3: 인용 줄은 문장으로 된 줄이 먼저, 그 해변 이름이 든 문장부터


def weeks_done(key, n=12, **kw):
    """측정이 끝난 주(일요일 날짜)를 새 것부터. 질문 몇 개만 잰 시험 실행은 뺀다."""
    runs = [r for r in call(f'/runs?language=ko&weeks={n}', key, **kw).get('runs', []) if r.get('status') == 'completed' and (r.get('scope') or 'national') == 'national']
    full = max((r.get('questions_total') or 0 for r in runs), default=0)
    return sorted({r['week_start'] for r in runs if (r.get('questions_total') or 0) * 2 >= full}, reverse=True)


def week(key, day, **kw):
    """그 주의 해변 질문 세 개. 그 주에 재지 않은 질문은 건너뛴다."""
    got = []
    for slug in QUESTIONS:
        r = call(f'/questions/{slug}/results?' + urllib.parse.urlencode({'language': 'ko', 'week': day}), key, missing_ok=True, **kw)
        if r and r.get('responses') and r.get('week_start') == day: got.append(digest(r))
    return {'week': day, 'v': VERSION, 'source': 'GenRank.com API v2 /runs, /questions/{slug}/results', 'questions': got}
