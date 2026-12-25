"""GENRANK_API_KEY=… python fetch.py  →  data/weeks/<주>.json"""
import json, os, pathlib, sys
from bada import genrank

def main(env=os.environ, folder=pathlib.Path(__file__).parent / 'data' / 'weeks'):
    key = env.get('GENRANK_API_KEY')
    if not key:
        print('GENRANK_API_KEY 가 없어 받지 않았습니다.', file=sys.stderr); return 2
    try: got = genrank.week(key, base=env.get('GENRANK_API_BASE') or genrank.BASE)
    except genrank.Unavailable as e:
        print(e, file=sys.stderr); return 1
    if not got: print('답이 담긴 질문이 없습니다.'); return 0
    path = folder / f"{got['week']}.json"
    if path.exists(): print(got['week'], '주는 이미 받았습니다.'); return 0
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(got, ensure_ascii=False, indent=1) + '\n', 'utf8')
    print(f"{got['week']} 주: 질문 {len(got['questions'])}개, 답 {sum(q['answers'] for q in got['questions'])}개")
    return 0

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    sys.exit(main())
