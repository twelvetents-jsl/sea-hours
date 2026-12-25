"""답에 나온 해변 이름에 기준항을 붙인다."""
import json, pathlib
from .genrank import plain

DATA = pathlib.Path(__file__).parent.parent / 'data'
load = lambda n: json.loads((DATA / n).read_text('utf8'))

def spring(p):
    """사리 때 물 높이 차(cm): 2 × (M2 진폭 + S2 진폭)"""
    return round(2 * (p['M2'][0] + p['S2'][0]))

def neap(p):
    return round(2 * abs(p['M2'][0] - p['S2'][0]))

def attach(week, beaches=None, ports=None):
    beaches, ports = beaches or load('beaches.json'), {p['name']: p for p in (ports or load('stations.json'))}
    index = {plain(n): b for b in beaches for n in [b['name'], *b['also']]}
    out, unknown, who = {}, [], {}
    for q in week['questions']:
        for e in q['beaches']:
            b = index.get(plain(e['name']))
            if not b:
                if e['name'] not in [u['name'] for u in unknown]: unknown.append(e)
                continue
            row = out.setdefault(b['id'], {**b, 'tide': ports[b['port']], 'said': []})
            old = next((s for s in row['said'] if s['q'] == q['slug']), None)
            seen = who.setdefault((b['id'], q['slug']), set()); seen.update(e.get('who', ()))
            if old: old['n'] = len(seen) if 'who' in e else min(q['answers'], old['n'] + e['n'])   # 한 답이 같은 해변을 두 이름으로 적어도 한 번만 센다. 옛 주 파일(who 없음)은 더하고 답 수로 막는다
            else: row['said'].append({'q': q['slug'], 'n': e['n'], 'of': q['answers'], 'line': e['line'], 'by': e['by'], 'slug': e['slug']})
    rows = sorted(out.values(), key=lambda b: (-sum(s['n'] for s in b['said']), b['name']))
    return rows, unknown
