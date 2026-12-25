"""GENRANK_API_KEY=… python check.py  →  받아 둔 주의 인용 줄이 GenRank 답에 적힌 그대로인지 다시 본다.

저장소에는 답 전문을 두지 않는다. 그래서 대조할 때마다 주마다 질문 셋을 다시 부른다(아홉 주면 27번).
줄마다, 그 줄을 말했다고 적어 둔 모델의 답에 같은 글이 있는지 본다. 90자에서 자른 줄은 자른 데까지 본다.
"""
import json, os, pathlib, sys, urllib.parse
from bada import genrank

ROOT = pathlib.Path(__file__).parent


def lines_of(result):
    """모델 이름 → 그 모델의 답을 한 줄씩 다듬은 것(받을 때와 같은 다듬기)"""
    names, out = {m['model_id']: m['name'] for m in result.get('models', [])}, {}
    for r in result.get('responses', []):
        if r.get('status') == 'failed': continue
        out.setdefault(names.get(r['model_id'], r['model_id']), []).extend(l for l in map(genrank.tidy, (r.get('response_text') or '').splitlines()) if l)
    return out


def check(key, folder=None, base=genrank.BASE, **kw):
    """(본 줄 수, 답에 없는 줄 수, 없는 줄의 [주, 질문, 해변 이름, 모델])"""
    seen, missing = 0, []
    for f in sorted(pathlib.Path(folder or ROOT / 'data' / 'weeks').glob('????-??-??.json')):
        w = json.loads(f.read_text('utf8'))
        for q in w['questions']:
            r = genrank.call(f'/questions/{q["slug"]}/results?' + urllib.parse.urlencode({'language': 'ko', 'week': w['week']}), key, base=base, missing_ok=True, **kw)
            by = lines_of(r) if r and r.get('week_start') == w['week'] else {}
            for b in q['beaches']:
                if not b['line']: continue
                seen += 1; cut = b['line'][:-1] if b['line'].endswith('…') else b['line']
                if not any(cut in l for l in by.get(b['by'], [])): missing.append([w['week'], q['slug'], b['name'], b['by']])
    return seen, len(missing), missing


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    key = os.environ.get('GENRANK_API_KEY')
    if not key: sys.exit('GENRANK_API_KEY 가 없어 대조하지 않았습니다.')
    try: seen, bad, missing = check(key, base=os.environ.get('GENRANK_API_BASE') or genrank.BASE)
    except genrank.Unavailable as e: sys.exit(str(e))
    print(f'인용 {seen}줄 가운데 답에 그대로 있는 줄 {seen - bad}줄, 없는 줄 {bad}줄')
    for m in missing[:20]: print('  없는 줄:', *m)
    sys.exit(1 if bad else 0)
