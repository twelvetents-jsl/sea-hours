"""GENRANK_API_KEY=… python fetch.py  →  data/weeks/<주>.json, data/status.json

측정이 끝난 주를 /runs 에서 확인하고, 아직 없는 주만 받는다. 이미 받은 주는 다시 부르지 않는다.
받았는지 못 받았는지는 data/status.json 에 적어 두고, 빌드가 그 내용을 화면에 알린다.
"""
import datetime, json, os, pathlib, sys
from bada import genrank

ROOT = pathlib.Path(__file__).parent


def today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()


def stale(path):
    """없거나 옛 꼴이면 다시 받는다."""
    try: return json.loads(path.read_text('utf8')).get('v', 1) < genrank.VERSION
    except (OSError, ValueError): return True


def main(env=os.environ, folder=ROOT / 'data' / 'weeks', status=None, wait=None):
    status = pathlib.Path(status or folder.parent / 'status.json'); kw = {'wait': wait} if wait else {}
    def note(ok, why='', new=()):
        have = sorted(p.stem for p in folder.glob('????-??-??.json')) if folder.is_dir() else []
        try:
            status.parent.mkdir(parents=True, exist_ok=True)
            status.write_text(json.dumps({'at': today(), 'ok': ok, 'why': why, 'new': list(new), 'latest': have[-1] if have else None}, ensure_ascii=False) + '\n', 'utf8', newline='\n')
        except OSError: pass
    key = env.get('GENRANK_API_KEY')
    if not key:
        print('GENRANK_API_KEY 가 없어 받지 않았습니다.', file=sys.stderr); note(False, '키가 없음'); return 2
    base, new = env.get('GENRANK_API_BASE') or genrank.BASE, []
    try:
        done = genrank.weeks_done(key, base=base, **kw)[:genrank.KEEP]
        for day in sorted(done):                                  # 옛 주부터. 중간에 끊겨도 받은 주는 남는다
            path = folder / f'{day}.json'
            if not stale(path): continue
            got = genrank.week(key, day, base=base, **kw)
            folder.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(got, ensure_ascii=False, indent=1) + '\n', 'utf8', newline='\n'); new.append(day)
            print(f"{day} 주: 질문 {len(got['questions'])}개, 답 {sum(q['answers'] for q in got['questions'])}개")
    except genrank.Unavailable as e:
        print(e, file=sys.stderr); note(False, str(e).split(': ', 1)[-1], new); return 1
    except (ValueError, KeyError, TypeError, AttributeError) as e:    # 응답이 JSON 이 아니거나 꼴이 달라졌다. 받아 둔 주는 그대로 둔다
        print(f'GenRank 응답을 읽지 못했습니다: {type(e).__name__}', file=sys.stderr); note(False, '응답을 읽지 못함', new); return 1
    if not new: print((done[0] + ' 주까지 이미 받았습니다.') if done else '측정이 끝난 주가 없습니다.')
    note(True, '', new); return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    sys.exit(main())
