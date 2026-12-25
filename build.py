"""data/weeks 의 가장 새 주로 dist/ 를 만든다.  SITE_URL=https://…/ python build.py [--no-og]"""
import datetime, json, os, pathlib, shutil, subprocess, sys, types
from bada import genrank, join, pages

ROOT = pathlib.Path(__file__).parent


def kst_today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()


def pre_render(cells, today):
    """첫 HTML 에 넣을 물때를 화면과 같은 코드(web/window.js)로 미리 셈한다.
    node 가 없거나 셈이 실패하면 None: 그때는 스크립트가 뜬 뒤에 화면이 그린다."""
    node = shutil.which('node')
    if not node or not cells: return None
    try:
        r = subprocess.run([node, str(ROOT / 'bada' / 'pre.mjs')], input=json.dumps({'today': today, 'beaches': cells}), capture_output=True, text=True, encoding='utf8', timeout=180)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired): return None


def build(weeks=None, out=None, site=None, og=True, today=None, status=None, pre=True):
    """status: fetch.py 가 남긴 상태(없으면 weeks 옆의 status.json 을 읽는다, False 면 쓰지 않는다). pre=False 면 물때를 미리 넣지 않는다."""
    weeks, out = pathlib.Path(weeks or ROOT / 'data' / 'weeks'), pathlib.Path(out or ROOT / 'dist')
    site = (site or os.environ.get('SITE_URL') or 'http://localhost:8045/').rstrip('/') + '/'
    if status is None:
        try: status = json.loads((weeks.parent / 'status.json').read_text('utf8'))
        except (OSError, ValueError): status = None
    files = sorted(weeks.glob('????-??-??.json')) if weeks.is_dir() else []
    shutil.rmtree(out, ignore_errors=True); (out / 'og').mkdir(parents=True)
    made, art = {}, []
    got = [json.loads(f.read_text('utf8')) for f in files[-genrank.KEEP:]]   # 화면에는 가장 새 주, 흐름에는 받아 둔 주 모두
    if got: week = got[-1]; rows, unknown = join.attach(week)
    else: week, rows, unknown = None, [], []
    x = types.SimpleNamespace(site=site, today=today or kst_today(), status=status or None, past=join.past(got) if rows else [], pre=None)
    if rows:
        if pre: x.pre = pre_render([pages.cell(b) for b in rows], x.today)
        first = next((b for b in rows if join.spring(b['tide']) >= pages.DEEP), rows[0])   # 첫 화면은 물때가 뚜렷한 곳 가운데 가장 많이 권한 해변
        made[''] = pages.beach(rows, first, week, unknown, x, home=True)
        art.append(('home', 'AI가 권한 바다, \n몇 시에 가야 물이 있을까', join.spring(first['tide'])))
        for b in rows:
            made[f'sea/{b["id"]}/'] = pages.beach(rows, b, week, [], x); art.append((b['id'], f'{b["name"]}\n물 들어오는 시간', join.spring(b['tide'])))
        for q in week['questions']:
            made[f'q/{q["slug"]}/'] = pages.question(rows, q, week, x); art.append((q['slug'], f'{pages.SHORT[q["slug"]]}, \n물때 봐야 하는 곳', 560))
        made['range/'] = pages.ranges(rows, week, x); art.append(('range', '같은 목록, \n다른 바다', 751))
    else:
        ports = {p['name']: p for p in join.load('stations.json')}
        table = [{**b, 'tide': ports[b['port']], 'said': []} for b in join.load('beaches.json')]
        if pre: x.pre = pre_render([pages.cell(table[0])], x.today)
        made[''] = pages.empty(table, x); art.append(('home', '바다가 있는 시간', 600))
    for path, html in made.items():
        d = out / path; d.mkdir(parents=True, exist_ok=True); (d / 'index.html').write_text(html, 'utf8')
    for f in [*(ROOT / 'web').iterdir(), *(ROOT / 'fonts').glob('*.woff2')]:
        if f.suffix != '.css': shutil.copy(f, out)          # 스타일은 쪽마다 첫 HTML 안에 넣었다
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {site}sitemap.xml\n', 'utf8')
    last = f'<lastmod>{week["week"]}</lastmod>' if week else ''
    (out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{site}{p}</loc>{last}</url>' for p in made) + '</urlset>', 'utf8')
    (out / '404.html').write_text(pages.lost(site), 'utf8')
    if og:
        from bada import card
        card.draw(art, out / 'og')
    print(f'{week["week"] + " 주" if week else "받은 자료 없음"}: 쪽 {len(made)}개, 해변 {len(rows)}곳, 받아 둔 주 {len(got)}개, 물때 미리 넣기 {"함" if x.pre else "안 함"}'
          + (f', 자리 모르는 이름 {len(unknown)}개: ' + ', '.join(u['name'] for u in unknown[:40]) if unknown else ''))
    return made


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); build(og='--no-og' not in sys.argv)
