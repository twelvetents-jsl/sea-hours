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


def call(path, key, base=BASE, wait=time.sleep, tries=4):
    req = urllib.request.Request(base + path, headers={'Authorization': 'Bearer ' + key, 'Accept': 'application/json', 'User-Agent': 'bada-time/1.0'})
    why = ''
    for n in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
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


def said(text, name):
    """답에서 해변 이름이 나온 첫 줄. 90자까지."""
    k = plain(name)
    for line in (text or '').splitlines():
        line = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', line)
        line = re.sub(r'\s+', ' ', re.sub(r'^\s*(?:[-•·]|\d+[.)])\s*', '', re.sub(r'[_#>|]+', ' ', re.sub(r'[*`]+', '', line)))).strip()   # 굵게 표시는 빈칸 없이 지운다. 「이름: 설명」이 「이름 : 설명」이 되지 않게
        if k and k in plain(line) and len(line) > len(name) + 6:
            return line if len(line) <= 90 else line[:89] + '…'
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
                b['line'] = said(r.get('response_text'), e['name'])
                b['by'] = names.get(r['model_id'], r['model_id']) if b['line'] else ''
    q = result['question']
    return {'slug': q['slug'], 'text': q['text'], 'week': result['week_start'], 'answers': len(answers),
            'tide': sum(bool(TIDE.search(r.get('response_text') or '')) for r in answers),
            'beaches': sorted(found.values(), key=lambda b: (-b['n'], b['name']))}


def week(key, **kw):
    body = call('/questions/results?' + urllib.parse.urlencode({'slugs': ','.join(QUESTIONS), 'language': 'ko'}), key, **kw)
    got = [digest(r) for r in body.get('results', []) if r.get('responses')]
    return {'week': max(g['week'] for g in got), 'source': 'GenRank.com API v2 /questions/results', 'questions': got} if got else None
