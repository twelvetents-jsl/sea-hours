"""답에 나온 해변 이름에 기준항을 붙인다."""
import json, pathlib, re
from .genrank import plain

DATA = pathlib.Path(__file__).parent.parent / 'data'
load = lambda n: json.loads((DATA / n).read_text('utf8'))
TAIL = re.compile(r'(해수욕장|해변|해안|비치)$')
WIDE = {'강원도': '강원', '강원특별자치도': '강원', '경기도': '경기', '충청남도': '충남', '충청북도': '충북', '전라남도': '전남', '전남광주통합특별시': '전남', '전라북도': '전북', '전북특별자치도': '전북',
        '경상남도': '경남', '경상북도': '경북', '제주도': '제주', '제주특별자치도': '제주', '제주시': '제주'}

def spring(p):
    """사리 때 물 높이 차(cm): 2 × (M2 진폭 + S2 진폭)"""
    return round(2 * (p['M2'][0] + p['S2'][0]))

def neap(p):
    return round(2 * abs(p['M2'][0] - p['S2'][0]))

def core(name):
    """이름의 알맹이. 「대천해수욕장」과 「대천 해변」은 같은 알맹이다."""
    return TAIL.sub('', plain(name))

def place(word):
    """「강원도」→「강원」, 「태안군」→「태안」, 「부산광역시」→「부산」"""
    return WIDE.get(word) or re.sub(r'(광역시|특별시|시|군|구)$', '', word) or word


class Names:
    """답에 적힌 이름 → 해변. 표에 적어 둔 이름이 먼저고, 없으면 앞에 붙은 지역 말을 떼고 알맹이로 찾는다.
    지역 말이 그 해변의 지역과 어긋나거나(강릉 송정 ≠ 부산 송정) 알맹이가 같은 해변이 둘이면 잇지 않는다.
    이름이 같은 다른 지역의 해변은 표에 「강릉 송정해변」처럼 지역을 붙여 적고, 답의 지역 말을 앞에 붙여 그 이름을 찾는다.
    「여수 개도 청석포해수욕장」처럼 섬 이름이 끼면 섬 이름을 떼고 한 번 더 찾는다."""
    def __init__(self, beaches):
        self.exact = {plain(n): b for b in beaches for n in [b['name'], *b['also']]}
        self.cores, self.areas = {}, {place(w) for b in beaches for w in b['area'].split()}
        for b in beaches:
            for n in [b['name'], *b['also']]:
                if b not in self.cores.setdefault(core(n), []): self.cores[core(n)].append(b)
        self.twins = {}                                                                            # 알맹이 → 이름이 같은 다른 지역의 해변들. 송정: 부산 송정, 강릉 송정
        for b in beaches:
            w = b['name'].split(); c = core(''.join(w[1:])) if len(w) > 1 and place(w[0]) in self.areas else ''
            for o in self.cores.get(c, []) if c else []:
                if o is not b: self.twins.setdefault(c, [o]).append(b)
    def near(self, b, name, line):
        """답이 지역을 안 붙이고 「송정해수욕장」이라고만 적었는데 표에 그 이름이 두 곳이면, 인용한 줄에서 이름 앞에 마지막으로 나온 지역 말을 따른다.
        「강릉에서는 경포해변·안목해변·송정해수욕장을 추천해요」의 송정은 부산 송정이 아니다. 앞에 지역 말이 없으면 표에 지역 없이 적힌 쪽 그대로다.
        이름에 지역을 붙였거나 괄호로 적은 답은 find 가 이미 가렸으니 건드리지 않는다."""
        k = core(name); group = self.twins.get(k, ()); at = (line or '').find(k)
        if at < 1 or not any(x is b for x in group) or any(place(w) in self.areas for w in ' '.join(re.findall(r'[(\[](.*?)[)\]]', name)).split()): return b
        last = lambda x: max(line.rfind(place(a), 0, at) for a in x['area'].split())
        return max([b] + [x for x in group if x is not b], key=last)                               # 같으면(둘 다 없으면) 앞에 둔 b
    def find(self, name):
        said = [place(w) for w in ' '.join(re.findall(r'[(\[](.*?)[)\]]', name)).split()]          # 괄호 속에 적은 지역
        fits = lambda b: all(w in [place(a) for a in b['area'].split()] for w in said if w in self.areas)
        b = self.exact.get(plain(name))
        if b and fits(b): return b                                                                 # 「송정해변(강릉)」은 부산 송정이 아니다
        words = re.sub(r'[(\[].*?[)\]]', ' ', name).split()
        while len(words) > 1 and place(words[0]) in self.areas and core(''.join(words[1:])): said.append(place(words.pop(0)))   # 「부산 해운대 해변」의 해운대는 지역이면서 이름이다
        tries = [words] + ([words[1:]] if len(words) > 1 and words[0][-1] in '도섬' else []) + [[w] + words for w in said if w in self.areas]   # 이름이 같은 해변은 표에 「강릉 송정해변」처럼 지역을 붙여 적는다
        for t in tries:
            hits = [b for b in self.cores.get(core(''.join(t)), []) if fits(b)]
            if len(hits) == 1: return hits[0]
        return None


def attach(week, beaches=None, ports=None):
    beaches, ports = beaches or load('beaches.json'), {p['name']: p for p in (ports or load('stations.json'))}
    names = Names(beaches)
    out, unknown, who = {}, [], {}
    for q in week['questions']:
        for e in q['beaches']:
            b = names.find(e['name'])
            if b and e['n'] == 1: b = names.near(b, e['name'], e.get('line'))                          # 한 답만 적었을 때만: 줄이 바로 그 답이다
            if not b:
                if e['name'] not in [u['name'] for u in unknown]: unknown.append(e)
                continue
            row = out.setdefault(b['id'], {**b, 'tide': ports[b['port']], 'said': []})
            old = next((s for s in row['said'] if s['q'] == q['slug']), None)
            seen = who.setdefault((b['id'], q['slug']), set()); seen.update(e.get('who', ()))
            if old: old['n'] = len(seen) if 'who' in e else min(q['answers'], old['n'] + e['n'])   # 한 답이 같은 해변을 두 이름으로 적어도 한 번만 센다. 옛 주 파일(who 없음)은 더하고 답 수로 막는다
            else: row['said'].append({'q': q['slug'], 'n': e['n'], 'of': q['answers'], 'line': e['line'], 'by': e['by'], 'slug': e['slug']})
            if old and not old['line'] and e['line']: old.update(line=e['line'], by=e['by'])
            row.setdefault('who', {}).setdefault(q['slug'], set()).update(e.get('who', ()))
    rows = sorted(out.values(), key=lambda b: (-sum(s['n'] for s in b['said']), b['name']))
    return rows, unknown


def past(weeks, beaches=None, ports=None, deep=200):
    """받아 둔 주들을 한데 본다(옛 주부터). 주마다 답 수, 물때를 적은 답 수, 권한 해변.
    need: 사리에 deep(cm) 넘게 오르내리는 해변을 권한 답 수, told: 그 답 가운데 물때를 적은 답 수."""
    out = []
    for w in sorted(weeks, key=lambda w: w['week']):
        rows, _ = attach(w, beaches, ports); tw = {q['slug']: set(q.get('tw', ())) for q in w['questions']}
        big = {}
        for b in rows:
            if spring(b['tide']) >= deep:
                for slug, who in b.get('who', {}).items(): big.setdefault(slug, set()).update(who)
        out.append({'week': w['week'], 'answers': sum(q['answers'] for q in w['questions']), 'tide': sum(q['tide'] for q in w['questions']),
                    'need': sum(len(v) for v in big.values()), 'told': sum(len(v & tw[s]) for s, v in big.items()), 'ids': {b['id'] for b in rows}})
    return out